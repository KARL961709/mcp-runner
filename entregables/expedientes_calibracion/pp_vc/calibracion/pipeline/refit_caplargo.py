# -*- coding: utf-8 -*-
"""RE-FIT de coeficientes con el CAP LARGO de 03_pit (201901-202505 ex-COVID),
para que scr_cal sea consistente con la calibracion oficial. MATURE_FIN=202505
(excluye 202506-07: maduros pero con drift de base-rate). Regenera todos los coef.
Verifica que el calce in-sample no se degrada (deltas se re-anclan a la LRA)."""
import os, sys, json, numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import calibradores as C
from reg import ols_hac, probit
Phi, Phinv = norm.cdf, norm.ppf; clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
J = json.load(open(os.path.join(ROOT, 'outputs/json/pit_transformation.json')))
RHO, LAM, BETA = J['rho'], J['lambda'], J['beta_panel']
CB = {sp: json.load(open(os.path.join(ROOT, 'outputs/json/benchmark_calib.json')))[sp]['chosen'] for sp in ['PP_CD', 'PP_FACIL']}
TCNB = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data'
Z1_INI, MATURE_FIN = '202311', '202507'   # incluir 202506-07 (maduros; sin cherry-pick)
COVID = set('2020%02d' % m for m in range(1, 13))
INFLA_EXCL = set([f'2022{m:02d}' for m in range(7, 13)] + [f'2023{m:02d}' for m in range(1, 7)])  # spike 2022H2-2023H1 (date-based, robusto)
CAP_EXCL = COVID | INFLA_EXCL             # el cap se calibra excluyendo spikes (COVID + hiper-inflacion 2022)
df = pd.read_parquet(os.path.join(ROOT, 'data/new_data/master_ppvc.parquet'))
df['codmes'] = df.codmes.astype(str); df['y'] = df.target_12m.astype(float); df['pr'] = df.pd_raw.astype(float)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
obs = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl']
proy = ipc[ipc.fuente != 'observado'].set_index('codmes')['infl']
ipc_full = obs.combine_first(proy).sort_index(); ma3 = ipc_full.rolling(3, min_periods=1).mean()
rd_mes = df[(df.flg_clean == 1) & df.y.notna()].groupby('codmes')['y'].mean()
rd_hist = rd_mes[(rd_mes.index >= '201901') & (rd_mes.index <= MATURE_FIN) & ~rd_mes.index.isin(CAP_EXCL)]
MU = float(ma3.loc[(ma3.index >= Z1_INI) & (ma3.index <= MATURE_FIN)].mean())
d_raw = BETA * (ma3 - MU)
LO, HI = np.nanpercentile(d_raw.reindex(rd_hist.index).values, [5, 95])   # <-- CAP LARGO (03_pit)
dser = d_raw.clip(LO, HI)
print('CAP LARGO (03_pit): [%.5f, %.5f]  mu=%.4f  (IPC cap ~%.2f%%)' % (LO, HI, MU, MU + HI / BETA))

fit = df[(df.flg_clean == 1) & df.pr.notna() & df.y.notna() & (df.codmes >= Z1_INI) & (df.codmes <= MATURE_FIN)].copy()
v3 = set(k for k, v in fit.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= 30)
vn = set(k for k, v in fit.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= 20)
def ak(r):
    k3 = (r.sub_producto, r.tipo_ingreso, r.nodo)
    return 't|%s|%s|%s' % k3 if k3 in v3 else ('n|%s|%s' % (r.sub_producto, r.nodo) if (r.sub_producto, r.nodo) in vn else 'p|%s' % r.sub_producto)
CAL = {}
for sp, g in fit.groupby('sub_producto'):
    f, ap = C.CALIBS[CB[sp]]; CAL[sp] = (CB[sp], ap, f(g.pr.values, g.y.values))
def zc_of(d):
    z = np.zeros(len(d))
    for sp, g in d.groupby('sub_producto'):
        _, ap, par = CAL[sp]; z[d.index.get_indexer(g.index)] = Phinv(clp(ap(g.pr.values, par)))
    return z
fit = fit.assign(ak=fit.apply(ak, axis=1), zc=zc_of(fit))
LRA = {k: float(g.y.mean()) for k, g in fit.groupby('ak')}
NC = {k: (len(g), int(g.y.sum())) for k, g in fit.groupby('ak')}
def solve(z_, ft, lra):
    try: return brentq(lambda x: Phi((z_ + x + LAM * ft) / np.sqrt(1 - RHO)).mean() - lra, -8, 8)
    except Exception: return 0.0
DELTA = {k: solve(g.zc.values, dser.reindex(g.codmes).values, LRA[k]) for k, g in fit.groupby('ak')}
# p-level (fallback) por producto
for sp in ['PP_FACIL', 'PP_CD']:
    g = fit[fit.sub_producto == sp]; DELTA['p|%s' % sp] = solve(g.zc.values, dser.reindex(g.codmes).values, float(g.y.mean()))
    NC['p|%s' % sp] = (len(g), int(g.y.sum())); LRA['p|%s' % sp] = float(g.y.mean())
# dirty overlay (probit shift, sin celda) por producto
clean, dirty = fit, df[(df.flg_clean == 0) & df.pr.notna() & df.y.notna() & (df.codmes >= Z1_INI) & (df.codmes <= MATURE_FIN)].copy()
dO = {}
for sp in ['PP_FACIL', 'PP_CD']:
    di = dirty[dirty.sub_producto == sp]
    if len(di) >= 100:
        _, ap, par = CAL[sp]; pce = clp(ap(di.pr.values, par)); rd_di = float(di.y.mean())
        dO[sp] = float(Phinv(clp(rd_di)) - Phinv(clp(pce.mean())))
    else:
        dO[sp] = dO['PP_FACIL']
DIRTY = dO['PP_FACIL']
# in-sample calce
fit['pit'] = Phi((fit.zc.values + fit.ak.map(DELTA).fillna(0).values + LAM * dser.reindex(fit.codmes).values) / np.sqrt(1 - RHO))
ecm = (fit.groupby('codmes').apply(lambda g: g.pit.mean() / g.y.mean() - 1))
print('in-sample: LRA pooled=%.4f  PIT pooled=%.4f  |EC|mensual=%.1f%%  signo=%+.2f%%' % (fit.y.mean(), fit.pit.mean(), ecm.abs().mean() * 100, ecm.mean() * 100))

# ---- escribir coefs ----
coef = {'globales': {'rho': RHO, 'lambda': LAM, 'beta_panel': BETA, 'mu_ipc': MU, 'cap_lo': float(LO), 'cap_hi': float(HI), 'eps': 1e-6, 'sqrt_1_rho': float(np.sqrt(1 - RHO))}, 'calibrador': {}}
_, _, fp = CAL['PP_FACIL']; coef['calibrador']['PP_FACIL'] = {'tipo': 'beta', 'a': float(fp[0]), 'b': float(fp[1]), 'm': float(fp[2])}
_, _, ir = CAL['PP_CD']; coef['calibrador']['PP_CD'] = {'tipo': 'isotonica', 'x_umbral': [float(x) for x in ir.X_thresholds_], 'y_valor': [float(y) for y in ir.y_thresholds_]}
json.dump(coef, open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json'), 'w'), indent=1)
pd.DataFrame([{'ak': k, 'nivel': k.split('|')[0], 'n': NC[k][0], 'malos': NC[k][1], 'lra': LRA[k], 'delta': DELTA[k]} for k in sorted(DELTA)]).to_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv'), index=False)
json.dump({sp: {'delta': dO[sp]} for sp in dO}, open(os.path.join(ROOT, 'outputs/json/dirty_overlay.json'), 'w'), indent=1)
# coef_ft (obs + proy) con cap largo
pd.DataFrame({'codmes': dser.index, 'ft': dser.values}).dropna().to_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), index=False)
print('dirty delta=%.6f  | p|PP_FACIL=%.5f  p|PP_CD=%.5f' % (DIRTY, DELTA['p|PP_FACIL'], DELTA['p|PP_CD']))
print('ft 202607=%.5f  202608=%.5f  (antes topados a 0.0728)' % (dser.get('202607'), dser.get('202608')))
print('coefs regenerados con cap largo -> coeficientes_finales.json, celdas_coef.csv, dirty_overlay.json, coef_ft_mes.csv')
