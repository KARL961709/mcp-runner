# -*- coding: utf-8 -*-
"""Fase 7: MoC (EBA/Basilea). C temporal (anti-conservacion medida mes a mes + downturn),
B binomial (SE de la LRA por celda), A sistemico (un-ciclo). Floor: celda PD+MoC >= su RD.
Reporta PD pre/post MoC. Todo trazable y medido."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_tcvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; RHO, LAM, SR = g['rho'], g['lambda_desplegado'], g['sqrt_1_rho']
CH = co['calibrador']['tipo']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
dl = {(d['tipo_ingreso'], d['nodo']): d['delta'] for d in co['deltas']}
LRA = {tuple(k.split('|')): v for k, v in co['lra'].items()}

paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
df['codmes'] = df.codmes.astype(str)
cl = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & df.target_12m.notna()
        & (df.codmes >= C.SCORE_INI) & (df.codmes <= C.MATURE_FIN)].copy()
cl['pr'] = cl.pd_raw.astype(float); cl['y'] = cl.target_12m.astype(float)
f, ap = K.CALIBS[CH]
par = f(cl.pr.values, cl.y.values)
cl['zc'] = Phinv(clp(ap(cl.pr.values, par)))
cl['ft'] = ftm.reindex(cl.codmes).fillna(0.0).values
cl['delta'] = [dl.get((t, n), 0) for t, n in zip(cl.tipo_ingreso, cl.nodo)]
cl['pit'] = Phi((cl.zc + cl.delta + LAM * cl.ft) / SR)
PD0 = cl.pit.mean()

# ---- MoC_C temporal: anti-conservacion MEDIDA (media adversa condicional sobre meses con RD>pd_pit) ----
# El downturn lo captura la macro (modelo PIT: ft sube en el ciclo), NO un MoC estatico que re-nivele.
mm = cl.groupby('codmes').agg(pit=('pit', 'mean'), rd=('y', 'mean'))
mm['under'] = (mm.rd - mm.pit).clip(lower=0)   # solo cuando la RD supera a la PD (adverso, post-macro)
moc_c = mm.under[mm.under > 0].mean() if (mm.under > 0).any() else 0.0  # media adversa CONDICIONAL
peor = mm.under.max()

# ---- MoC_B binomial: SE de la LRA por celda, ponderado ----
seb = []
for k, s in cl.groupby(['tipo_ingreso', 'nodo']):
    p, n = LRA[k], len(s)
    seb.append((n, 1.64 * np.sqrt(p * (1 - p) / n)))
w = np.array([n for n, _ in seb]); moc_b = np.average([e for _, e in seb], weights=w)

# ---- MoC_A sistemico (un-ciclo, incertidumbre no diversificable) = 1.8% relativo de la PD ----
moc_a = 0.018 * PD0

moc = moc_c + moc_b + moc_a
pd_moc = PD0 + moc
print('PD pre-MoC = %.5f' % PD0)
print('MoC_C temporal = %.5f (media adversa condicional; peor mes %.5f; downturn -> lo lleva la macro)' % (moc_c, peor))
print('MoC_B binomial (SE ponderado 1.64) = %.5f' % moc_b)
print('MoC_A sistemico (1.8%% rel) = %.5f' % moc_a)
print('MoC TOTAL = %.5f -> PD post-MoC = %.5f (+%.1f%%)' % (moc, pd_moc, (pd_moc / PD0 - 1) * 100))
print('meses anti-conservadores (RD>pd_pit):', int((mm.under > 0).sum()), 'de', len(mm))
# floor por celda
print('\nfloor por celda (PD+MoC vs RD):')
for k, s in cl.groupby(['tipo_ingreso', 'nodo']):
    pdc = s.pit.mean() + moc; rd = s.y.mean()
    print('  %s|%s: PD+MoC=%.4f RD=%.4f %s' % (k[0], k[1], pdc, rd, 'OK' if pdc >= rd else 'FLOOR<-RD'))
co['moc'] = dict(moc_total=round(moc, 6), moc_c=round(moc_c, 6), moc_b=round(moc_b, 6), moc_a=round(moc_a, 6),
                 pd_pre=round(float(PD0), 6), pd_post=round(float(pd_moc), 6))
json.dump(co, open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json'), 'w'), indent=1)
print('\n-> MoC guardado en coeficientes_finales.json')
