# -*- coding: utf-8 -*-
"""Fase 2 EC (IBK-only): NO hay panel -> la MACRO se REUTILIZA de TC (senda ft sistemica + beta + mu + cap).
Aqui solo se re-estima rho del MoM de EC IBK (idiosincratico: ex-COVID, ex-COVID+INFLA, y detrendeado por ft),
floor Basel. Escribe macro_rho.json (lambda placeholder -> lo fija 02b) + copia coef_ft_mes.csv de TC."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import config_ecvc as C
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)

# ---- RD series EC IBK (del propio fit; no hay panel) ----
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
df['codmes'] = df.codmes.astype(str)
cln = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.target_12m.notna()
         & (df.codmes >= C.RD_HIST_INI) & (df.codmes <= C.RD_HIST_FIN)]
ibk = cln.groupby('codmes').agg(n=('target_12m', 'size'), malos=('target_12m', 'sum'))
ibk['dr'] = ibk.malos / ibk.n
print('RD EC IBK: %d meses %s..%s | media ex COVID/INFLA=%.4f' % (
    len(ibk), ibk.index.min(), ibk.index.max(), ibk[~ibk.index.isin(C.LRA_EXCL)].dr.mean()))

# ---- macro REUSADA de TC ----
tg = json.load(open(str(C.TC_MACRO_RHO)))
beta, mu, cap_lo, cap_hi = tg['beta_panel'], tg['mu'], tg['cap_lo'], tg['cap_hi']
ftm = pd.read_csv(str(C.TC_FT_SRC), dtype={'codmes': str}).set_index('codmes')['ft']
print('macro TC reusada: beta=%.5f mu=%.4f cap=[%.4f,%.4f] | ft %d meses' % (beta, mu, cap_lo, cap_hi, len(ftm)))


# ---- rho MoM (3 variantes) ----
def rho_mom(serie):
    g = Phinv(clp(serie.values)); V = np.var(g, ddof=1); return V / (1 + V)


rho_covid = rho_mom(ibk[~ibk.index.isin(C.COVID_EXCL)].dr)             # ex-COVID (como TC)
rho_both = rho_mom(ibk[~ibk.index.isin(C.LRA_EXCL)].dr)                # ex-COVID+INFLA (idiosincratico)
# ft-detrend: residual g_t - lambda_ref*ft_t (lambda_ref=2 de TC como referencia)
sub = ibk[~ibk.index.isin(C.COVID_EXCL)].copy()
sub['ft'] = ftm.reindex(sub.index).fillna(0.0).values
res = Phinv(clp(sub.dr.values)) - 2.0 * sub.ft.values
Vd = np.var(res, ddof=1); rho_detr = Vd / (1 + Vd)
print('\nrho_raw MoM EC IBK: ex-COVID=%.4f | ex-COVID+INFLA=%.4f | ft-detrend(lam=2)=%.4f | piso=%.4f' % (
    rho_covid, rho_both, rho_detr, C.RHO_FLOOR))
# el idiosincratico defendible = min(ex-both, ft-detrend); floor Basel
rho_raw = min(rho_both, rho_detr)
rho = max(rho_raw, C.RHO_FLOOR)
print('rho_raw idiosincratico=%.4f | rho DESPLEGADO=%.4f' % (rho_raw, rho))

# ---- guardar (lambda placeholder = None -> lo fija 02b) ----
g = dict(rho=round(rho, 6), rho_raw=round(rho_raw, 6), rho_ex_covid=round(rho_covid, 6),
         rho_ex_both=round(rho_both, 6), rho_detrend=round(rho_detr, 6),
         lambda_desplegado=None, beta_panel=round(beta, 6), mu=round(mu, 6),
         cap_lo=round(cap_lo, 6), cap_hi=round(cap_hi, 6), sqrt_1_rho=round(float(np.sqrt(1 - rho)), 6),
         macro_reusada_de='TC')
json.dump(g, open(os.path.join(ROOT, 'outputs/json/macro_rho.json'), 'w'), indent=1)
mac_out = pd.DataFrame({'codmes': ftm.index, 'ft': ftm.values})
mac_out.to_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), index=False)
ibk.reset_index().to_csv(os.path.join(ROOT, 'outputs/csv/rd_ibk_serie.csv'), index=False)
print('\n-> macro_rho.json (rho EC, macro TC) + coef_ft_mes.csv (ft TC) + rd_ibk_serie.csv')
print('globales:', {k: g[k] for k in ['rho', 'rho_raw', 'beta_panel', 'mu', 'cap_lo', 'cap_hi', 'sqrt_1_rho']})