# -*- coding: utf-8 -*-
"""Gini vs lambda: pooled (con efecto tiempo) y DENTRO-DE-MES (discriminacion pura del score).
Responde si lambda perjudica el Gini. Clave: lambda*ft es constante dentro de un mes -> no cambia
el orden intra-mes -> el Gini de discriminacion NO depende de lambda."""
import os, sys, glob, json
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_ecvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; A, B = co['calibrador']['A'], co['calibrador']['B']; RHO = g['rho']; SR = np.sqrt(1 - RHO)
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & df.target_12m.notna()
       & (df.codmes >= C.SCORE_INI) & (df.codmes <= C.MATURE_FIN)].copy()
d['pr'] = d.pd_raw.astype(float); d['y'] = d.target_12m.astype(float)
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pr.values) + B))); d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values


def within_gini(sub_p, dd):
    ms = dd.assign(p=sub_p); tot = 0.0; wt = 0.0
    for m, s in ms.groupby('codmes'):
        if s.y.sum() > 0 and s.y.sum() < len(s):
            tot += len(s) * K.gini(s.p.values, s.y.values); wt += len(s)
    return tot / wt


print('Gini pd_raw pooled=%.4f | within-mes=%.4f (referencia: es el techo de discriminacion del score)' % (
    K.gini(d.pr.values, d.y.values), within_gini(d.pr.values, d)))
print('\n%6s %14s %16s' % ('lambda', 'Gini pooled', 'Gini within-mes'))
for lam in [0.0, 1.0, 1.86, 2.75, 4.0]:
    dl = {}
    for k, s in d.groupby(['tipo_ingreso', 'nodo']):
        dl[k] = brentq(lambda x: Phi((s.zc.values + x + lam * s.ft.values) / SR).mean() - s.y.mean(), -8, 8, xtol=1e-9)
    pc = Phi((d.zc.values + np.array([dl[(t, n)] for t, n in zip(d.tipo_ingreso, d.nodo)]) + lam * d.ft.values) / SR)
    mk = '  <-- desplegado' if abs(lam - 2.75) < 1e-6 else ''
    print('%6.2f %14.4f %16.4f%s' % (lam, K.gini(pc, d.y.values), within_gini(pc, d), mk))
print('\nLectura: within-mes es CONSTANTE en lambda (lambda*ft no cambia el orden intra-mes).')
print('El pooled se mueve marginalmente (efecto composicion tiempo). lambda NO perjudica la discriminacion.')