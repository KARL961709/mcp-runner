# -*- coding: utf-8 -*-
"""NODO 2 a fondo: gap SIGNED PD vs RD por nodo en (a) ventana completa [anclada, ~0],
(b) reciente MADURA OBSERVADA 202412-202507, (c) forward V1. Y la tendencia de la RD por nodo.
Decide si el desvio de NODO 2 es REAL (observado) -> ajustable, o artefacto de la proyeccion V1."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_ecvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']; A, B = co['calibrador']['A'], co['calibrador']['B']
DG = co['delta_global']; DEL = {(d['tipo_ingreso'], d['nodo']): d['delta'] for d in co['deltas']}
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B)))
d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
d['pd'] = Phi((d.zc + np.array([DEL.get((t, n), DG) for t, n in zip(d.tipo_ingreso, d.nodo)]) + LAM * d.ft) / SR)

print('=== gap SIGNED PD/RD-1 por nodo ===')
print('%-8s %14s %20s %14s' % ('nodo', 'completa(ancla)', 'reciente MADURA obs', 'n reciente'))
for nd in ['NODO 1', 'NODO 2', 'NODO 3']:
    dn = d[d.nodo == nd]
    full = dn[(dn.codmes <= C.MATURE_FIN) & dn.target_12m.notna()]
    rec = dn[(dn.codmes >= '202412') & (dn.codmes <= C.MATURE_FIN) & dn.target_12m.notna()]
    gf = full.pd.mean() / full.target_12m.astype(float).mean() - 1
    gr = rec.pd.mean() / rec.target_12m.astype(float).mean() - 1
    print('%-8s %+13.1f%% %+19.1f%% %14d' % (nd, gf * 100, gr * 100, len(rec)))

print('\n=== NODO 2: PD vs RD OBSERVADA mes a mes (reciente maduro) ===')
n2 = d[(d.nodo == 'NODO 2') & (d.codmes >= '202410') & (d.codmes <= C.MATURE_FIN) & d.target_12m.notna()]
for c, gc in n2.groupby('codmes'):
    pdm, rdm = gc.pd.mean(), gc.target_12m.astype(float).mean()
    print('  %s  PD=%.4f  RD_obs=%.4f  gap=%+.1f%%  n=%d' % (c, pdm, rdm, (pdm / rdm - 1) * 100, len(gc)))

print('\n=== tendencia RD OBSERVADA por nodo (slope Phinv(RD) vs t, fit window) ===')
for nd in ['NODO 1', 'NODO 2', 'NODO 3']:
    s = d[(d.nodo == nd) & (d.codmes <= C.MATURE_FIN) & d.target_12m.notna()].groupby('codmes').target_12m.mean()
    z = Phinv(clp(s.values)); t = np.arange(len(z))
    slope = np.polyfit(t, z, 1)[0]
    print('  %-8s slope=%+.4f/mes  (RD %s..%s: %.4f -> %.4f)' % (nd, slope, s.index[0], s.index[-1], s.iloc[0], s.iloc[-1]))