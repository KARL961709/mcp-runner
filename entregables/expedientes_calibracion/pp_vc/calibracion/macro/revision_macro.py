# -*- coding: utf-8 -*-
"""Revision de la macro: (1) consistencia del efecto IPC contemporaneo,
(2) cuanto mejora el ajuste mes a mes (MAE en bps) vs un modelo sin macro (plano).
Dentro de muestra y OOT. Metodo TC No Bank.
"""
import os
import sys
import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit  # noqa: E402

DATA = os.path.join(ROOT, 'data')
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
OUT = os.path.join(ROOT, 'outputs')
COVID = set(f'2020{m:02d}' for m in range(1, 13))

S = pd.read_csv(os.path.join(OUT, 'csv', 'rd_series_ppvc.csv'), dtype={'codmes': str})
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc = ipc[ipc.fuente == 'observado'][['codmes', 'infl']]
M = S.merge(ipc, on='codmes', how='inner')
M = M[~M['codmes'].isin(COVID)].sort_values('codmes').reset_index(drop=True)


def mae_bps(view, train_mask=None):
    rd = M[view].values
    x = M['infl'].values
    z = probit(rd)
    if train_mask is None:
        train_mask = np.ones(len(M), bool)
    b = ols_hac(z[train_mask], x[train_mask])['beta']
    pred_macro = norm.cdf(b[0] + b[1] * x)
    pred_flat = np.full(len(M), rd[train_mask].mean())
    return pred_macro, pred_flat, rd, b


REG = {'subida 21-22': ('202101', '202212'),
       'bajada 23-24': ('202301', '202412'),
       'reciente 24-25': ('202401', '202507')}

VIEWS = ['rd_ssff_clean', 'rd_ibk_clean', 'rd_ibk_cd']

print("=" * 74)
print("  (2) AJUSTE MES A MES: MAE |PD - RD| en bps  (menor = mejor)")
print("=" * 74)
print("%-16s %12s %12s %10s" % ("vista", "sin macro", "con macro", "mejora"))
for v in VIEWS:
    pm, pf, rd, b = mae_bps(v)
    e_macro = np.mean(np.abs(pm - rd)) * 1e4
    e_flat = np.mean(np.abs(pf - rd)) * 1e4
    print("%-16s %10.1f   %10.1f   %7.0f%%" % (v, e_flat, e_macro, 100 * (1 - e_macro / e_flat)))

print("\n  --- OOT (fit <=202412, evalua 202501-202507) ---")
tr = (M['codmes'] <= '202412').values
te = (M['codmes'] >= '202501').values
print("%-16s %12s %12s %10s" % ("vista", "sin macro", "con macro", "mejora"))
for v in VIEWS:
    pm, pf, rd, b = mae_bps(v, tr)
    e_macro = np.mean(np.abs(pm[te] - rd[te])) * 1e4
    e_flat = np.mean(np.abs(pf[te] - rd[te])) * 1e4
    print("%-16s %10.1f   %10.1f   %7.0f%%" % (v, e_flat, e_macro, 100 * (1 - e_macro / e_flat)))

print("\n  --- OOT ROBUSTO: prediccion mes a mes con ventana EXPANSIVA ---")
print("      (cada mes t se predice SOLO con datos <= t-1; test 202301-202507)")
print("%-16s %12s %12s %10s" % ("vista", "sin macro", "con macro", "mejora"))
test_meses = [c for c in M['codmes'].values if '202301' <= c <= '202507']
for v in VIEWS:
    rd = M[v].values
    x = M['infl'].values
    z = probit(rd)
    e_m, e_f = [], []
    for c in test_meses:
        i = list(M['codmes']).index(c)
        past = np.arange(len(M)) < i          # solo <= t-1
        if past.sum() < 24:
            continue
        b = ols_hac(z[past], x[past])['beta']
        pm = norm.cdf(b[0] + b[1] * x[i])
        pf = rd[past].mean()
        e_m.append(abs(pm - rd[i]))
        e_f.append(abs(pf - rd[i]))
    e_m, e_f = np.mean(e_m) * 1e4, np.mean(e_f) * 1e4
    print("%-16s %10.1f   %10.1f   %7.0f%%" % (v, e_f, e_m, 100 * (1 - e_m / e_f)))

print("\n" + "=" * 74)
print("  (1) CONSISTENCIA del efecto (beta del IPC, siempre deberia ser > 0)")
print("=" * 74)
for v in VIEWS:
    z = probit(M[v].values)
    x = M['infl'].values
    print("\n  %s:" % v)
    # split-half
    h = len(M) // 2
    b1 = ols_hac(z[:h], x[:h])['beta'][1]
    b2 = ols_hac(z[h:], x[h:])['beta'][1]
    print("    split-half:  1a mitad beta=%+.4f   2a mitad beta=%+.4f" % (b1, b2))
    # por regimen
    for name, (a, bb) in REG.items():
        m = (M['codmes'] >= a) & (M['codmes'] <= bb)
        if m.sum() >= 10:
            r = ols_hac(z[m.values], x[m.values])
            print("    %-16s beta=%+.4f  R2=%.3f  n=%d" % (name, r['beta'][1], r['r2'], r['n']))
    # rolling 36m sign stability
    W = 36
    betas = []
    for i in range(len(M) - W + 1):
        r = ols_hac(z[i:i + W], x[i:i + W])
        betas.append(r['beta'][1])
    betas = np.array(betas)
    print("    rolling 36m: %d ventanas, signo(+) estable en %.0f%%, beta[min,max]=[%+.4f,%+.4f]"
          % (len(betas), 100 * np.mean(betas > 0), betas.min(), betas.max()))
