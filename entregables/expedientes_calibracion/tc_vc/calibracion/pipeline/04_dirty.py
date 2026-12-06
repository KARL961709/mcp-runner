# -*- coding: utf-8 -*-
"""Fase 6: overlay dirty. Aplica el calibrador beta clean a la poblacion dirty (flg_clean=0 IBK),
+ un overlay probit unico anclado a la LRA dirty (mean(pd_pit_dirty)=LRA_dirty). H2: la dirty
incluye estructurales (GH/convenio/edad/swaps/fraude) -> se documenta."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_tcvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)

co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; RHO, LAM, SR = g['rho'], g['lambda_desplegado'], g['sqrt_1_rho']
CH = co['calibrador']['tipo']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']

paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
df['codmes'] = df.codmes.astype(str)
# re-fit del calibrador clean (identico a 03) para aplicarlo a dirty
cl = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & df.target_12m.notna()
        & (df.codmes >= C.SCORE_INI) & (df.codmes <= C.MATURE_FIN)]
f, ap = K.CALIBS[CH]
par = f(cl.pd_raw.astype(float).values, cl.target_12m.astype(float).values)
dty = df[(df.flg_ibk == 1) & (df.flg_clean == 0) & df.pd_raw.notna() & df.target_12m.notna()
         & (df.codmes >= C.SCORE_INI) & (df.codmes <= C.MATURE_FIN)].copy()
dty['pr'] = dty.pd_raw.astype(float); dty['y'] = dty.target_12m.astype(float)
dty['ft'] = ftm.reindex(dty.codmes).fillna(0.0).values
dty['zc'] = Phinv(clp(ap(dty.pr.values, par)))

lra_d = dty.y.mean()
def f(d):
    return Phi((dty.zc.values + d + LAM * dty.ft.values) / SR).mean() - lra_d
delta_d = brentq(f, -5, 5, xtol=1e-10)
dty['pd_pit'] = Phi((dty.zc + delta_d + LAM * dty.ft) / SR)
print('DIRTY IBK: n=%d | RD(LRA_dirty)=%.5f | pd_raw medio=%.5f | overlay delta=%.5f' % (
    len(dty), lra_d, dty.pr.mean(), delta_d))
print('pd_pit dirty medio=%.5f (=LRA_dirty) | Gini=%.4f' % (dty.pd_pit.mean(), K.gini(dty.pd_pit.values, dty.y.values)))
# contraste clean vs dirty
clean_rd = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.target_12m.notna()
              & (df.codmes >= C.SCORE_INI) & (df.codmes <= C.MATURE_FIN)].target_12m.mean()
print('contraste: RD clean=%.4f vs RD dirty=%.4f (ratio %.2fx) -> el dirty es mas riesgoso' % (
    clean_rd, lra_d, lra_d / clean_rd))
co['dirty'] = dict(delta=round(delta_d, 8), lra_dirty=round(float(lra_d), 6), n=int(len(dty)))
json.dump(co, open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json'), 'w'), indent=1)
print('-> overlay dirty guardado en coeficientes_finales.json')
