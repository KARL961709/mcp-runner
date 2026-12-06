# -*- coding: utf-8 -*-
"""Lambda (loading del ft sistemico REUSADO de TC) estimado sobre EC IBK. Sin panel (EC IBK-only):
MLE Bernoulli re-anclado por celda + test de detrend por regimen (macro real vs co-movimiento con tendencia).
Decide lambda_EC (no se hereda el 2.0 de TC) y lo escribe en macro_rho.json."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq, minimize_scalar
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_ecvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
g = json.load(open(os.path.join(ROOT, 'outputs/json/macro_rho.json')))
RHO, SR = g['rho'], g['sqrt_1_rho']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
mac = pd.read_csv(str(C.MACRO_IPC_SRC), dtype={'codmes': str}); mac['ma3'] = mac.infl.rolling(C.MACRO_MA, min_periods=1).mean()

paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & df.target_12m.notna()
       & (df.codmes >= C.SCORE_INI) & (df.codmes <= C.MATURE_FIN)].copy()
d['pr'] = d.pd_raw.astype(float); d['y'] = d.target_12m.astype(float)
f, ap = K.CALIBS['isotonica']
par = f(d.pr.values, d.y.values); d['zc'] = Phinv(clp(ap(d.pr.values, par))); d['ft'] = ftm.reindex(d.codmes).fillna(0).values


def negll(lam):
    dl = {}
    for k, s in d.groupby(['tipo_ingreso', 'nodo']):
        dl[k] = brentq(lambda dd: Phi((s.zc.values + dd + lam * s.ft.values) / SR).mean() - s.y.mean(), -8, 8, xtol=1e-9)
    p = clp(Phi((d.zc.values + np.array([dl[(t, n)] for t, n in zip(d.tipo_ingreso, d.nodo)]) + lam * d.ft.values) / SR))
    return -np.mean(d.y.values * np.log(p) + (1 - d.y.values) * np.log(1 - p))


lam_mle = minimize_scalar(negll, bounds=(0, 6), method='bounded').x

# detrend por regimen sobre EC IBK
rd = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.target_12m.notna()].groupby('codmes').target_12m.mean()
m = pd.DataFrame({'rd': rd.astype(float)}).join(mac.set_index('codmes')['ma3']).dropna()
m['z'] = Phinv(clp(m.rd.values)); m['t'] = np.arange(len(m))


def r2(y, X):
    X = np.column_stack([np.ones(len(y))] + X); b = np.linalg.lstsq(X, y, rcond=None)[0]
    return 1 - ((y - X @ b) ** 2).sum() / ((y - y.mean()) ** 2).sum()


regs = {}
for lab, ini, fin in [('fit', C.SCORE_INI, C.MATURE_FIN), ('inflacion_2022_2023', '202201', '202312'), ('full', C.RD_HIST_INI, C.MATURE_FIN)]:
    s = m[(m.index >= ini) & (m.index <= fin)]
    if len(s) < 4:
        continue
    ap_over = r2(s.z.values, [s.ma3.values, s.t.values]) - r2(s.z.values, [s.t.values])
    regs[lab] = {'n': len(s), 'r2_ft': round(r2(s.z.values, [s.ma3.values]), 3), 'r2_tend': round(r2(s.z.values, [s.t.values]), 3), 'ft_aporta_sobre_tend': round(ap_over, 3)}

# lambda desplegado: MLE acotado a un rango sensato (EC IBK-only, sin panel que lo respalde -> conservador)
lam_dep = round(float(np.clip(lam_mle, 0.0, 3.0)), 2)
out = {'lam_mle_fit': round(float(lam_mle), 3), 'lam_desplegado': lam_dep, 'detrend_por_regimen': regs,
       'nota': 'EC IBK-only: no hay lam_panel (sin panel). ft REUSADO de TC. lambda = MLE sobre EC IBK.'}
json.dump(out, open(os.path.join(ROOT, 'outputs/json/lambda_analysis.json'), 'w'), indent=1)
# escribir lambda en macro_rho.json
g['lambda_desplegado'] = lam_dep
json.dump(g, open(os.path.join(ROOT, 'outputs/json/macro_rho.json'), 'w'), indent=1)
print('lambda MLE EC IBK=%.2f | desplegado=%.2f (TC=2.0)' % (lam_mle, lam_dep))
print('detrend (ft aporta sobre tendencia):', {k: v['ft_aporta_sobre_tend'] for k, v in regs.items()})
print('-> lambda_analysis.json + macro_rho.json actualizado')