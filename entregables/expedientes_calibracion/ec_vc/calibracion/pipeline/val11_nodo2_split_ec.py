# -*- coding: utf-8 -*-
"""Volumen por nodo, y parte NODO 2 en 3 sub-buckets por pd_raw (con ti) para ver si el desvio forward
esta localizado o es todo el nodo, y si segmentar mas ayuda al forward agregado de NODO 2."""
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
d['pr'] = d.pd_raw.astype(float)
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pr.values) + B))); d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
fit = d[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()]


def fX_of(sub):
    cv = {m: float(sub[sub.codmes <= C.MATURE_FIN]['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}
    return {m: (cv[12] / cv[m] if cv[m] > 0 else 1.0) for m in range(1, 13)}


def fwd_ec(sub, fX):
    rows = []
    for c, gc in sub[sub.codmes >= '202508'].groupby('codmes'):
        mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)
        if mm >= 9:
            rd = min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.5)
            rows.append(gc.pd.mean() / rd - 1)
    return np.mean(rows) * 100 if rows else np.nan


# --- volumen por nodo ---
print('=== VOLUMEN por nodo (fit 202311-202507) ===')
vt = fit.nodo.value_counts(); N = vt.sum()
for nd in ['NODO 1', 'NODO 2', 'NODO 3']:
    print('  %-8s n=%7d  %.1f%%' % (nd, vt[nd], 100 * vt[nd] / N))
print('  NODO 2 vs NODO 1: %.2fx | NODO 2 vs NODO 3: %.2fx' % (vt['NODO 2'] / vt['NODO 1'], vt['NODO 2'] / vt['NODO 3']))

# --- NODO 2 partido en 3 por pd_raw (con ti) ---
n2 = d[d.nodo == 'NODO 2'].copy()
q = n2[(n2.codmes <= C.MATURE_FIN) & n2.target_12m.notna()].pr.quantile([1/3, 2/3]).values
n2['sub'] = np.where(n2.pr <= q[0], '2a_bajo', np.where(n2.pr <= q[1], '2b_medio', '2c_alto'))


def anchor(grp):
    tr = n2[(n2.codmes <= C.MATURE_FIN) & n2.target_12m.notna()]; dl = {}
    for k, s in tr.groupby(grp):
        dl[k] = brentq(lambda x: Phi((s.zc.values + x + LAM * s.ft.values) / SR).mean() - s.target_12m.astype(float).mean(), -9, 9, xtol=1e-9)
    kf = (lambda r: tuple(r[c] for c in grp))
    n2['pd'] = Phi((n2.zc + n2.apply(lambda r: dl[kf(r)], axis=1).values + LAM * n2.ft) / SR)


print('\n=== NODO 2 partido en 3 sub-buckets por pd_raw (cortes %.4f, %.4f), anclado ti x sub ===' % (q[0], q[1]))
anchor(['tipo_ingreso', 'sub'])
print('  sub-bucket | n fit |  %vol N2 | RD fit | forward PD/RD-V1')
n2fit = n2[(n2.codmes <= C.MATURE_FIN) & n2.target_12m.notna()]
for sub in ['2a_bajo', '2b_medio', '2c_alto']:
    ss = n2[n2['sub'] == sub]; ff = ss[(ss.codmes <= C.MATURE_FIN) & ss.target_12m.notna()]
    print('  %-9s | %6d | %5.1f%% | %.4f | %+.1f%%' % (sub, len(ff), 100 * len(ff) / len(n2fit),
          ff.target_12m.astype(float).mean(), fwd_ec(ss, fX_of(ss))))

anchor(['tipo_ingreso', 'nodo']); cur = fwd_ec(n2, fX_of(n2))
anchor(['tipo_ingreso', 'sub']); spl = fwd_ec(n2, fX_of(n2))
print('\n=== NODO 2 forward AGREGADO: actual (ti x nodo) %+.1f%% -> partido en 3 (ti x sub) %+.1f%% ===' % (cur, spl))