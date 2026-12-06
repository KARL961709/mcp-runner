# -*- coding: utf-8 -*-
"""Compara calibracion SOLO NODO (3 celdas) vs ti x nodo (6 celdas, actual). Metricas: ancla global,
Gini (within-mes + pooled), forward por nodo (PD/RD-V1), y el gap DEP vs NO_DEP DENTRO de cada nodo
que el nodo-only NO ancla (lo que se pierde). Decide si mejora o empeora."""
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
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B))); d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
fit = d[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()].copy(); fit['y'] = fit.target_12m.astype(float)
mat0 = d[d.codmes <= C.MATURE_FIN]
curve = {m: float(mat0['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}
fXn = {}
for nd in ['NODO 1', 'NODO 2', 'NODO 3']:
    mn = d[(d.nodo == nd) & (d.codmes <= C.MATURE_FIN)]
    cv = {m: float(mn['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}
    fXn[nd] = {m: (cv[12] / cv[m] if cv[m] > 0 else 1.0) for m in range(1, 13)}


def solve(keys):
    gb = keys[0] if len(keys) == 1 else keys
    dl = {}
    for k, s in fit.groupby(gb):
        dl[k] = brentq(lambda x: Phi((s.zc.values + x + LAM * s.ft.values) / SR).mean() - s.y.mean(), -9, 9, xtol=1e-9)
    return dl


def apply(dl, keys):
    if keys == ['nodo']:
        return Phi((d.zc + d.nodo.map(dl).values + LAM * d.ft) / SR)
    return Phi((d.zc + np.array([dl[(t, n)] for t, n in zip(d.tipo_ingreso, d.nodo)]) + LAM * d.ft) / SR)


def within_gini(p):
    dd = d[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()].assign(p=p[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()])
    tot = wt = 0.0
    for _, s in dd.groupby('codmes'):
        y = s.target_12m.astype(float).values
        if 0 < y.sum() < len(y):
            tot += len(s) * K.gini(s.p.values, y); wt += len(s)
    return tot / wt


for keys, lab in [(['tipo_ingreso', 'nodo'], 'ti x nodo (6, ACTUAL)'), (['nodo'], 'SOLO nodo (3)')]:
    dl = solve(keys); d['pd'] = apply(dl, keys)
    fitp = d[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()]
    gpool = K.gini(fitp.pd.values, fitp.target_12m.astype(float).values)
    gwin = within_gini(d['pd'].values)
    # gap DEP vs NO_DEP dentro de cada nodo (lo que nodo-only no ancla)
    dnd = []
    for (t, n), s in fitp.groupby(['tipo_ingreso', 'nodo']):
        dnd.append(abs(s.pd.mean() / s.target_12m.astype(float).mean() - 1) * 100)
    # forward por nodo
    fwd = {}
    for nd in ['NODO 1', 'NODO 2', 'NODO 3']:
        sn = d[(d.nodo == nd) & (d.codmes >= '202508')]
        rows = []
        for c, gc in sn.groupby('codmes'):
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)
            if mm >= 9:
                rd = min(float(gc['target_%02dm' % mm].astype(float).mean()) * fXn[nd][mm], 0.5)
                rows.append(gc.pd.mean() / rd - 1)
        fwd[nd] = np.mean(rows) * 100 if rows else np.nan
    print('== %s ==' % lab)
    print('  global ancla=%.5f | Gini within-mes=%.4f pooled=%.4f | |EC| celda ti x nodo: media=%.1f%% max=%.1f%%' % (
        fitp.pd.mean(), gwin, gpool, np.mean(dnd), np.max(dnd)))
    print('  forward por nodo: N1=%+.1f%% N2=%+.1f%% N3=%+.1f%%\n' % (fwd['NODO 1'], fwd['NODO 2'], fwd['NODO 3']))