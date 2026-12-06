# -*- coding: utf-8 -*-
"""Fase 2: RD series (IBK + panel sistema), macro (infl MA3, mu), rho Vasicek (MoM vs piso Basel),
beta del ciclo (panel entity-FE ~ infl_MA3), ft base + cap. Insumos: panel_tcvc.parquet + macro_tcnb.csv."""
import os, sys, json
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import config_tcvc as C
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)

# ---- panel + macro ----
pan = pd.read_parquet(os.path.join(ROOT, 'data/panel_tcvc.parquet'))
pan['codmes'] = pan.codmes.astype(str)
mac = pd.read_csv(str(C.MACRO_IPC_SRC), dtype={'codmes': str})
mac['ma3'] = mac.infl.rolling(C.MACRO_MA, min_periods=1).mean()
mu = mac[(mac.codmes >= C.RD_HIST_INI) & (mac.codmes <= C.RD_HIST_FIN)
         & (~mac.codmes.isin(C.LRA_EXCL))].ma3.mean()
print('macro: %d meses | mu(infl MA3, ex COVID/INFLA)=%.4f' % (len(mac), mu))

# ---- RD series ----
clean = pan[pan.flg_clean == 1].copy()
ibk = clean[clean.cod_instit_financiera == C.IBK_CODE].groupby('codmes').agg(n=('n', 'sum'), malos=('malos', 'sum'))
ibk['dr'] = ibk.malos / ibk.n
sysrd = clean[clean.cod_instit_financiera.isin(C.PANEL_ENTIDADES)].groupby('codmes').agg(n=('n', 'sum'), malos=('malos', 'sum'))
sysrd['dr'] = sysrd.malos / sysrd.n
print('RD IBK: %d meses, media ex-excl=%.4f | RD sistema(%d ent): media=%.4f' % (
    len(ibk), ibk[~ibk.index.isin(C.LRA_EXCL)].dr.mean(), len(C.PANEL_ENTIDADES),
    sysrd[~sysrd.index.isin(C.LRA_EXCL)].dr.mean()))

# ---- rho Vasicek (MoM): rho = V/(1+V), V=Var(Phinv(DR_t)) sobre IBK ex-COVID ----
g_ibk = Phinv(clp(ibk[~ibk.index.isin(C.COVID_EXCL)].dr.values))
V = np.var(g_ibk, ddof=1)
rho_raw = V / (1 + V)
rho = max(rho_raw, C.RHO_FLOOR)
print('\nrho_raw (MoM IBK ex-COVID)=%.4f | piso Basel=%.4f | rho DESPLEGADO=%.4f' % (rho_raw, C.RHO_FLOOR, rho))

# ---- beta del ciclo: panel entity-FE, g_it = a_i + beta*(ma3_t - mu) ----
pm = clean[clean.cod_instit_financiera.isin(C.PANEL_ENTIDADES) & (~clean.codmes.isin(C.LRA_EXCL))].copy()
pm = pm.merge(mac[['codmes', 'ma3']], on='codmes', how='inner')
pm['g'] = Phinv(clp(pm.malos / pm.n))
pm['x'] = pm.ma3 - mu
pm['g_dm'] = pm.g - pm.groupby('cod_instit_financiera').g.transform('mean')
pm['x_dm'] = pm.x - pm.groupby('cod_instit_financiera').x.transform('mean')
beta = float(np.sum(pm.g_dm * pm.x_dm) / np.sum(pm.x_dm ** 2))
# beta IBK sola (contraste)
gi = pm[pm.cod_instit_financiera == C.IBK_CODE]
beta_ibk = float(np.sum((gi.g - gi.g.mean()) * (gi.x - gi.x.mean())) / np.sum((gi.x - gi.x.mean()) ** 2))
print('beta ciclo (panel entity-FE)=%.5f | beta IBK sola=%.5f (PP panel 0.0528)' % (beta, beta_ibk))

# ---- ft = clip(beta*(ma3-mu), cap). cap = P05/P95 sobre ventana ex COVID/INFLA ----
mac['ft_raw'] = beta * (mac.ma3 - mu)
win = mac[(mac.codmes >= C.RD_HIST_INI) & (mac.codmes <= C.RD_HIST_FIN) & (~mac.codmes.isin(C.LRA_EXCL))]
cap_lo, cap_hi = np.percentile(win.ft_raw, 5), np.percentile(win.ft_raw, 95)
mac['ft'] = mac.ft_raw.clip(cap_lo, cap_hi)
print('cap ft = [%.4f, %.4f] (P05/P95 ex COVID/INFLA)' % (cap_lo, cap_hi))
for m in ['202311', '202505', '202507', '202606', '202607', '202608']:
    r = mac[mac.codmes == m]
    if len(r):
        print('  ft[%s] = %.4f' % (m, r.ft.iloc[0]))

# ---- guardar ----
g = dict(rho=round(rho, 6), rho_raw=round(rho_raw, 6), lambda_desplegado=C.LAMBDA_DESPLEGADO,
         beta_panel=round(beta, 6), beta_ibk=round(beta_ibk, 6), mu=round(float(mu), 6),
         cap_lo=round(float(cap_lo), 6), cap_hi=round(float(cap_hi), 6), sqrt_1_rho=round(float(np.sqrt(1 - rho)), 6))
json.dump(g, open(os.path.join(ROOT, 'outputs/json/macro_rho.json'), 'w'), indent=1)
mac[['codmes', 'infl', 'ma3', 'ft']].to_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), index=False)
ibk.reset_index().to_csv(os.path.join(ROOT, 'outputs/csv/rd_ibk_serie.csv'), index=False)
print('\n-> macro_rho.json + coef_ft_mes.csv + rd_ibk_serie.csv | globales:', g)
