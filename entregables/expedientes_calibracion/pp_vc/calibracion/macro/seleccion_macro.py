# -*- coding: utf-8 -*-
"""Seleccion de la variable macro (metodo TC No Bank, funnel F1-F8) restringida a
LAG 0 (contemporaneo, sin rezagos). Sobre la serie SS.FF clean (mejor vista) y
contraste con las otras. Champion por calce OOT + estabilidad de regimen.

statsmodels bloqueado -> OLS/HAC propios (src/reg.py). ADF/Granger se omiten en
esta pasada (F5 cointegracion se aproxima por R2+HAC+DW; se puede anadir ADF numpy).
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

# --- RD series (de build_rd_series) ---
S = pd.read_csv(os.path.join(OUT, 'csv', 'rd_series_ppvc.csv'), dtype={'codmes': str})

# --- macro BCRP (codmes + 37527 features) ---
macro = pd.read_parquet(os.path.join(TCNB, 'macro_bcrp_v2.parquet'))
if 'codmes' not in macro.columns:
    macro = macro.reset_index()
macro['codmes'] = macro['codmes'].astype(float).astype(int).astype(str)
cols_lag0 = [c for c in macro.columns if c.endswith('_lag0')]
print("macro: %d cols totales, %d a lag0" % (macro.shape[1], len(cols_lag0)))

# --- diccionario (para etiquetar) ---
try:
    dic = pd.read_csv(os.path.join(TCNB, 'macro_bcrp_v2_diccionario.csv'), encoding='latin1')
    dic = dic.set_index('columna')
except Exception as e:
    print("dic:", e); dic = None

TARGET = 'rd_ssff_clean'   # mejor vista (R2=0.79)
M = S[['codmes', TARGET]].merge(macro[['codmes'] + cols_lag0], on='codmes', how='inner')
M = M[~M['codmes'].isin(COVID)].sort_values('codmes').reset_index(drop=True)
y = probit(M[TARGET].values)
print("target=%s  n=%d meses  %s..%s\n" % (TARGET, len(M), M['codmes'].iloc[0], M['codmes'].iloc[-1]))

# holdouts (numpy)
tr = (M['codmes'] <= '202412').values
te = (M['codmes'] >= '202501').values
reciente = (M['codmes'] >= '202401').values
rd_obs = M[TARGET].values


def _r2(ym, xm):
    if ym.size < 12 or np.std(xm) == 0:
        return np.nan
    return ols_hac(ym, xm, maxlags=4)['r2']


def evalua(x):
    x = np.asarray(x, float)
    ok = np.isfinite(y) & np.isfinite(x)
    if ok.sum() < 40 or np.std(x[ok]) == 0:
        return None
    try:
        full = ols_hac(y[ok], x[ok], maxlags=4)
        m_tr, m_te, m_rec = ok & tr, ok & te, ok & reciente
        if m_tr.sum() >= 24 and m_te.sum() >= 3 and np.std(x[m_tr]) > 0:
            b = ols_hac(y[m_tr], x[m_tr], maxlags=4)['beta']
            pred = norm.cdf(b[0] + b[1] * x[m_te])
            oot = float(np.mean(np.abs(pred - rd_obs[m_te])) * 1e4)
        else:
            oot = np.nan
        r2_rec = _r2(y[m_rec], x[m_rec])
    except np.linalg.LinAlgError:
        return None
    return dict(r2=full['r2'], beta=full['beta'][1], p=full['p'][1], dw=full['dw'],
                n=full['n'], oot_mae_bps=oot, r2_reciente=r2_rec)


rows = []
for c in cols_lag0:
    r = evalua(M[c].values)
    if r is None:
        continue
    r['col'] = c
    if dic is not None and c in dic.index:
        r['ticker'] = dic.loc[c, 'ticker']
        r['transf'] = dic.loc[c, 'transformacion']
        r['familia'] = str(dic.loc[c, 'familia_macro'])
        r['nombre'] = str(dic.loc[c, 'nombre'])
    rows.append(r)

R = pd.DataFrame(rows)
print("candidatas evaluadas:", len(R))

# Funnel: signo + (inflacion esperada +), R2>=0.25, HACp<0.05, regimen R2>=0.45
R['fam_l'] = R['familia'].str.lower().fillna('')
infl_mask = R['fam_l'].str.contains('inflaci') | R['fam_l'].str.contains('precio')
paso = R[(R['r2'] >= 0.25) & (R['p'] < 0.05) & (R['r2_reciente'] >= 0.45)].copy()
print("pasan R2>=.25 & p<.05 & R2_reciente>=.45:", len(paso))

R.to_csv(os.path.join(OUT, 'csv', 'macro_candidatas_lag0.csv'), index=False)

print("\n== TOP 12 por calce OOT (entre los que pasan el funnel) ==")
cols_show = ['ticker', 'transf', 'r2', 'beta', 'p', 'r2_reciente', 'oot_mae_bps', 'nombre']
top = paso.sort_values('oot_mae_bps').head(12)
with pd.option_context('display.width', 200, 'display.max_colwidth', 42):
    print(top[cols_show].to_string(index=False))

print("\n== FAMILIA INFLACION a lag0 (var12), top por OOT ==")
infl = R[infl_mask & (R['transf'] == 'var12')].sort_values('oot_mae_bps')
with pd.option_context('display.width', 200, 'display.max_colwidth', 42):
    print(infl[cols_show].head(12).to_string(index=False))
