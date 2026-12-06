# -*- coding: utf-8 -*-
"""Revision: IPC mensual vs MA 3 meses (trailing, promedio del trimestre t-2..t).
Compara in-sample R2, OOT rolling mes a mes (MAE bps) y consistencia, sobre
IBK clean (lo que se despliega) y SS.FF clean (el ciclo). El MA trailing es
suavizado CONTEMPORANEO (usa t, t-1, t-2, todos <=t), no un rezago.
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
M = S.merge(ipc, on='codmes', how='inner').sort_values('codmes').reset_index(drop=True)
M['infl_ma3'] = M['infl'].rolling(3, min_periods=1).mean()   # trailing: t-2,t-1,t
M = M[~M['codmes'].isin(COVID)].reset_index(drop=True)


def insample_r2(view, xcol):
    z = probit(M[view].values); x = M[xcol].values
    ok = np.isfinite(z) & np.isfinite(x)
    return ols_hac(z[ok], x[ok])['r2']


def rolling_oot(view, xcol, ini='202301', fin='202507'):
    rd = M[view].values; x = M[xcol].values; z = probit(rd)
    test = [c for c in M['codmes'].values if ini <= c <= fin]
    e_m = []
    for c in test:
        i = list(M['codmes']).index(c)
        past = np.arange(len(M)) < i
        if past.sum() < 24:
            continue
        b = ols_hac(z[past], x[past])['beta']
        e_m.append(abs(norm.cdf(b[0] + b[1] * x[i]) - rd[i]))
    return np.mean(e_m) * 1e4


def splithalf(view, xcol):
    z = probit(M[view].values); x = M[xcol].values
    h = len(M) // 2
    return ols_hac(z[:h], x[:h])['beta'][1], ols_hac(z[h:], x[h:])['beta'][1]


print("=" * 70)
print("  MENSUAL  vs  MA 3 meses (trailing)  -- IPC contemporaneo")
print("=" * 70)
for view in ['rd_ibk_clean', 'rd_ssff_clean']:
    print("\n  %s:" % view)
    r2_m = insample_r2(view, 'infl'); r2_q = insample_r2(view, 'infl_ma3')
    oot_m = rolling_oot(view, 'infl'); oot_q = rolling_oot(view, 'infl_ma3')
    b1m, b2m = splithalf(view, 'infl'); b1q, b2q = splithalf(view, 'infl_ma3')
    print("                       mensual     MA3m")
    print("    R2 in-sample       %.3f       %.3f" % (r2_m, r2_q))
    print("    OOT rolling (bps)  %6.1f      %6.1f     (mejora MA3m: %+.0f%%)"
          % (oot_m, oot_q, 100 * (1 - oot_q / oot_m)))
    print("    split-half beta    %+.4f/%+.4f  %+.4f/%+.4f" % (b1m, b2m, b1q, b2q))
