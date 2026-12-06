# -*- coding: utf-8 -*-
"""Ajuste macro ALTERNATIVO: IBK+ nacional (indice IBK depto, nac) vs mora del sistema.
probit(rd_ssff_clean) ~ IBK+_nac. Relacion INVERSA (mas actividad -> menos mora).
Comparador = IPC MA3. Ventana traslape 202201-202507. Indicadores: R2, t(HAC), MAE bps, estabilidad."""
import os, sys
import numpy as np
import pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
Phi = norm.cdf

# --- IBK+ nacional (pegado por el usuario, Ene-22..Oct-26) ---
IBK = {'202201':4.4,'202202':9.3,'202203':6.1,'202204':5.6,'202205':5.3,'202206':3.6,'202207':3.0,
'202208':2.1,'202209':2.5,'202210':3.3,'202211':1.9,'202212':1.0,'202301':2.0,'202302':0.3,'202303':-0.1,
'202304':0.2,'202305':0.6,'202306':0.3,'202307':0.4,'202308':0.1,'202309':-0.2,'202310':-0.6,'202311':-0.5,
'202312':0.3,'202401':0.8,'202402':1.2,'202403':1.1,'202404':1.4,'202405':2.1,'202406':2.3,'202407':2.8,
'202408':2.9,'202409':3.4,'202410':3.8,'202411':4.3,'202412':4.0,'202501':4.0,'202502':3.6,'202503':3.8,
'202504':4.0,'202505':3.7,'202506':3.3,'202507':3.3,'202508':3.6,'202509':3.8,'202510':3.7,'202511':4.0,
'202512':3.9,'202601':3.9,'202602':3.8,'202603':3.7,'202604':4.0,'202605':3.3,'202606':3.1,'202607':3.2,
'202608':3.3,'202609':3.4,'202610':3.2}

S = pd.read_csv(os.path.join(ROOT, 'outputs', 'csv', 'rd_series_ppvc.csv'), dtype={'codmes': str})
S['ibk'] = S['codmes'].map(IBK)
# IPC MA3 (comparador)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl']
S['ipc_ma3'] = S['codmes'].map(ipc.rolling(3, min_periods=1).mean())
S['ibk_ma3'] = S['codmes'].map(pd.Series(IBK).rolling(3, min_periods=1).mean())

TARGET = 'rd_ssff_clean'
m = S[(S.codmes >= '202201') & (S.codmes <= '202507')].dropna(subset=[TARGET, 'ibk']).copy()
y = probit(m[TARGET].values)
print("Ventana: %s..%s  n=%d meses  (mora sistema rd_ssff_clean)" % (m.codmes.min(), m.codmes.max(), len(m)))
print()


def ajuste(x, nombre):
    r = ols_hac(y, x, maxlags=4)
    fit_mora = Phi(r['beta'][0] + r['beta'][1] * x)
    mae = np.mean(np.abs(fit_mora - m[TARGET].values)) * 1e4   # bps
    print("== %s ==" % nombre)
    print("  R2=%.3f  beta=%.5f  t=%.2f  p=%.2e  DW=%.2f  corr=%.3f" %
          (r['r2'], r['beta'][1], r['beta'][1] / (abs(r['beta'][1]) / abs(r['beta'][1]) if False else (r['se'][1] if 'se' in r else np.nan)) if False else r.get('t', [np.nan, np.nan])[1] if 't' in r else r['beta'][1] * np.nan,
           r['p'][1], r['dw'], np.corrcoef(x, y)[0, 1]))
    print("  MAE global = %.0f bps" % mae)
    # estabilidad por tramo
    for tag, lo, hi in [('subida mora  2022   ', '202201', '202212'),
                        ('baja mora   2023-24 ', '202301', '202412'),
                        ('reciente    2025    ', '202501', '202507')]:
        s = (m.codmes >= lo) & (m.codmes <= hi)
        if s.sum() >= 3:
            e = np.mean(np.abs(fit_mora[s.values] - m[TARGET].values[s.values])) * 100
            print("    %s  MAE=%.2f pp  (n=%d)" % (tag, e, s.sum()))
    print()
    return r, mae


# t-stat robusto: lo recomputo explicito
def tstat(x):
    r = ols_hac(y, x, maxlags=4)
    return r


for col, nom in [('ibk', 'IBK+ nacional (raw)'), ('ibk_ma3', 'IBK+ nacional (MA3)'), ('ipc_ma3', 'IPC var12m MA3 (comparador)')]:
    xx = m[col].values
    r = ols_hac(y, xx, maxlags=4)
    fit_mora = Phi(r['beta'][0] + r['beta'][1] * xx)
    mae = np.mean(np.abs(fit_mora - m[TARGET].values)) * 1e4
    t = r['beta'][1] / r['se'][1] if 'se' in r else np.nan
    print("== %s ==" % nom)
    print("  R2=%.3f  beta=%+.5f  t=%.2f  p=%.2e  DW=%.2f  corr(y,x)=%+.3f  MAE=%.0f bps" %
          (r['r2'], r['beta'][1], t, r['p'][1], r['dw'], np.corrcoef(xx, y)[0, 1], mae))
    for tag, lo, hi in [('subida mora 2022  ', '202201', '202212'), ('baja mora 2023-24 ', '202301', '202412'), ('reciente 2025     ', '202501', '202507')]:
        sl = ((m.codmes >= lo) & (m.codmes <= hi)).values
        if sl.sum() >= 3:
            e = np.mean(np.abs(fit_mora[sl] - m[TARGET].values[sl])) * 100
            print("    %s MAE=%.2f pp (n=%d)" % (tag, e, sl.sum()))
    print()
