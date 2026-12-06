# -*- coding: utf-8 -*-
"""Evalua si un REAJUSTE (anclar a ventana reciente en vez de la completa) tiene sustento:
por ventana de ancla mide LRA, forward|PD/RD-V1| global y por nodo, y la ESTABILIDAD de la RD
reciente (regimen vs ruido). El reajuste tiene sustento SOLO si el regimen reciente es estable."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_ecvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']; A, B = co['calibrador']['A'], co['calibrador']['B']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B)))
d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values

# estabilidad RD reciente (regimen vs ruido)
rdm = d[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()].groupby('codmes').target_12m.mean()
rec = rdm[rdm.index >= '202401']
print('RD IBK madura por mes 2024-2025: media=%.4f  std=%.4f  CV=%.1f%%  (min %.4f max %.4f)' % (
    rec.mean(), rec.std(), 100 * rec.std() / rec.mean(), rec.min(), rec.max()))
print('  -> regimen estable si CV bajo; ruidoso si alto\n')

# maduracion V1 (global, para el forward)
mat0 = d[d.codmes <= C.MATURE_FIN]
curve = {m: float(mat0['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}
fX = {m: (curve[12] / curve[m] if curve[m] > 0 else 1.0) for m in range(1, 13)}


def rdv1(gc):
    if gc.target_12m.notna().mean() > 0.5:
        return float(gc.target_12m.astype(float).mean())
    mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)
    return min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.5) if mm >= 9 else np.nan


def evalua(win_ini):
    tr = d[(d.codmes >= win_ini) & (d.codmes <= C.MATURE_FIN) & d.target_12m.notna()].copy()
    tr['y'] = tr.target_12m.astype(float)
    dl = {}
    for k, s in tr.groupby(['tipo_ingreso', 'nodo']):
        dl[k] = brentq(lambda x: Phi((s.zc.values + x + LAM * s.ft.values) / SR).mean() - s.y.mean(), -8, 8, xtol=1e-9)
    d['pd'] = Phi((d.zc + np.array([dl.get((t, n), 0) for t, n in zip(d.tipo_ingreso, d.nodo)]) + LAM * d.ft) / SR)
    fw = d[(d.codmes >= '202508')].groupby('codmes').apply(lambda gc: pd.Series({'pd': gc.pd.mean(), 'rd': rdv1(gc)})).dropna()
    gec = ((fw.pd / fw.rd - 1) * 100).mean()
    necs = {}
    for nd in ['NODO 1', 'NODO 2', 'NODO 3']:
        dn = d[d.nodo == nd]
        fn = dn[dn.codmes >= '202508'].groupby('codmes').apply(lambda gc: pd.Series({'pd': gc.pd.mean(), 'rd': rdv1(gc)})).dropna()
        necs[nd] = ((fn.pd / fn.rd - 1) * 100).mean()
    return tr.y.mean(), gec, necs


print('%-22s %8s %10s %9s %9s %9s' % ('ancla', 'LRA', 'fwd|EC|glob', 'N1', 'N2', 'N3'))
for lab, ini in [('COMPLETA 202311-207', C.SCORE_INI), ('reciente 202401-207', '202401'), ('reciente 202410-207', '202410')]:
    lra, gec, necs = evalua(ini)
    print('%-22s %8.4f %+9.1f%% %+8.1f%% %+8.1f%% %+8.1f%%' % (lab, lra, gec, necs['NODO 1'], necs['NODO 2'], necs['NODO 3']))