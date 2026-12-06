# -*- coding: utf-8 -*-
"""Validacion EC: reproduce la cadena PIT (platt) sobre EC IBK scored, ancla por celda,
proyeccion forward (Z2), descomposicion macro (con/sin lambda*ft), Gini, y serie PD vs RD por codmes.
Guarda pd_vs_rd_ec.csv para el grafico."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_ecvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; RHO, LAM, SR = g['rho'], g['lambda_desplegado'], g['sqrt_1_rho']
A, B = co['calibrador']['A'], co['calibrador']['B']
DGLOB = co['delta_global']
DEL = {(d['tipo_ingreso'], d['nodo']): d['delta'] for d in co['deltas']}
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']

paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
d['pr'] = d.pd_raw.astype(float)
d['pcal'] = clp(K.sig(A * K.logit(d.pr.values) + B))          # platt inline (mismo que SQL)
d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
d['delta'] = [DEL.get((t, n), DGLOB) for t, n in zip(d.tipo_ingreso, d.nodo)]
d['pd_cal'] = Phi((Phinv(d.pcal) + d.delta + LAM * d.ft) / SR)
d['pd_nomacro'] = Phi((Phinv(d.pcal) + d.delta) / SR)         # sin lambda*ft (para descomponer macro)

fit = d[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()].copy(); fit['y'] = fit.target_12m.astype(float)
print('== ANCLA (fit 202311-202507) ==')
print('  global pd_cal=%.5f  RD=%.5f  |EC|=%.3f%%  Gini(pd_cal)=%.4f  Gini(pd_raw)=%.4f' % (
    fit.pd_cal.mean(), fit.y.mean(), abs(fit.pd_cal.mean() / fit.y.mean() - 1) * 100,
    K.gini(fit.pd_cal.values, fit.y.values), K.gini(fit.pr.values, fit.y.values)))
ec = [abs(s.pd_cal.mean() / s.y.mean() - 1) * 100 for _, s in fit.groupby(['tipo_ingreso', 'nodo']) if s.y.mean() > 0]
print('  |EC| celda: media=%.3f%%  max=%.3f%%' % (np.mean(ec), np.max(ec)))

# serie PD vs RD por codmes (fit + forward). RD forward = PROYECTADA V1 (igual que TC/PP):
# factor multiplicativo de maduracion fX[mm]=curve[12]/curve[mm] sobre cohortes maduros.
ser = d.groupby('codmes').agg(n=('pd_cal', 'size'), pd_cal=('pd_cal', 'mean'), pd_nomacro=('pd_nomacro', 'mean')).reset_index()
mat = d[d.codmes <= C.MATURE_FIN]
curve = {m: float(mat['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}
fX = {m: (curve[12] / curve[m] if curve[m] > 0 else 1.0) for m in range(1, 13)}


def rd_v1(gc):
    if gc.target_12m.notna().mean() > 0.5:
        return float(gc.target_12m.astype(float).mean()), 'mad'
    mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)
    if mm < 6:                                   # <6m: el factor de maduracion es enorme -> NO se proyecta
        return np.nan, 'no'
    return min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.5), ('proy' if mm >= 9 else 'proy_lo')


rv = {c: rd_v1(gc) for c, gc in d.groupby('codmes')}
ser['rd'] = ser.codmes.map(lambda c: rv[c][0]).values
ser['tipo_rd'] = ser.codmes.map(lambda c: rv[c][1]).values
ser['tramo'] = np.where(ser.codmes <= C.MATURE_FIN, 'fit', 'forward')
ser.to_csv(os.path.join(ROOT, 'outputs/csv/pd_vs_rd_ec.csv'), index=False)
print('\nfactores maduracion V1 (fX): 6m=%.2f 9m=%.2f 11m=%.2f' % (fX[6], fX[9], fX[11]))
print('\n== FORWARD (Z2 202508-202608, inmaduro) ==')
fwd = ser[ser.tramo == 'forward']
print('  meses=%d | pd_cal %.4f -> %.4f | macro lift medio=%.4f pp' % (
    len(fwd), fwd.pd_cal.iloc[0], fwd.pd_cal.iloc[-1], (fwd.pd_cal - fwd.pd_nomacro).mean() * 100))
for _, r in fwd.iterrows():
    print('    %s pd_cal=%.4f (sin macro %.4f, +%.3fpp)' % (r.codmes, r.pd_cal, r.pd_nomacro, (r.pd_cal - r.pd_nomacro) * 100))
print('\n-> pd_vs_rd_ec.csv (%d meses)' % len(ser))