# -*- coding: utf-8 -*-
"""Fase 3: cadena PIT. beta(pd_raw)->pcal ; shift probit delta por celda anclado a la LRA
(mean(pd_pit celda)=LRA sobre ventana fit) ; pd_pit = Phi((Phinv(pcal)+delta+lambda*ft)/sqrt(1-rho)).
Valida pd_pit vs LRA/RD por celda + Gini."""
import os, sys, json
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_ecvc as C, calibradores as K, glob
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)

g = json.load(open(os.path.join(ROOT, 'outputs/json/macro_rho.json')))
RHO, LAM, SR = g['rho'], g['lambda_desplegado'], g['sqrt_1_rho']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
cel = pd.read_csv(os.path.join(ROOT, 'outputs/csv/lra_celdas.csv'))
LRA = {(r.tipo_ingreso, r.nodo): r.lra for _, r in cel.iterrows()}

# ---- carga + poblacion fit ----
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
df['codmes'] = df.codmes.astype(str)
fit = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & df.target_12m.notna()
         & (df.codmes >= C.SCORE_INI) & (df.codmes <= C.MATURE_FIN)].copy()
fit['pr'] = fit.pd_raw.astype(float); fit['y'] = fit.target_12m.astype(float)
fit['ft'] = ftm.reindex(fit.codmes).fillna(0.0).values

# ---- calibrador BV-optimo (de seleccion_bv.json) fit sobre clean fit ----
CH = json.load(open(os.path.join(ROOT, 'outputs/json/seleccion_bv.json')))['calibrador_bv']
f, ap = K.CALIBS[CH]
par = f(fit.pr.values, fit.y.values)
fit['pcal'] = clp(ap(fit.pr.values, par))
print('calibrador BV = %s' % CH)
CALINFO = {'tipo': CH}
if CH == 'isotonica':
    ir = par
    xt, yt = np.asarray(ir.X_thresholds_, float), np.asarray(ir.y_thresholds_, float)
    seg = [(1e-6, float(xt[0]), float(yt[0]), float(yt[0]))]
    for i in range(len(xt) - 1):
        seg.append((float(xt[i]), float(xt[i + 1]), float(yt[i]), float(yt[i + 1])))
    seg.append((float(xt[-1]), 1.0, float(yt[-1]), float(yt[-1])))
    pd.DataFrame(seg, columns=['x_lo', 'x_hi', 'y_lo', 'y_hi']).to_csv(os.path.join(ROOT, 'outputs/csv/coef_iso_tc.csv'), index=False)
    CALINFO['n_segmentos'] = len(seg)
    print('  isotonica serializada:', len(seg), 'segmentos -> coef_iso_tc.csv')
elif CH == 'beta':
    CALINFO.update(a=par[0], b=par[1], m=par[2])
    print('  beta (a,b,m):', tuple(round(x, 5) for x in par))
elif CH == 'platt':
    CALINFO.update(A=float(par[0]), B=float(par[1]))
    print('  platt (A,B):', tuple(round(x, 6) for x in par))

# ---- delta por celda: mean(pd_pit)=LRA ----
fit['zc'] = Phinv(fit.pcal)
deltas = {}
for k, sub in fit.groupby(['tipo_ingreso', 'nodo']):
    lra = LRA[k]
    def f(d):
        return Phi((sub.zc.values + d + LAM * sub.ft.values) / SR).mean() - lra
    deltas[k] = brentq(f, -5, 5, xtol=1e-10)
fit['delta'] = [deltas[k] for k in zip(fit.tipo_ingreso, fit.nodo)]
fit['pd_pit'] = Phi((fit.zc + fit.delta + LAM * fit.ft) / SR)
# delta GLOBAL (fallback deploy para (ti,nodo) fuera de las 6 celdas): ancla global LRA
GLOB = fit.y.mean()
delta_glob = brentq(lambda d: Phi((fit.zc.values + d + LAM * fit.ft.values) / SR).mean() - GLOB, -5, 5, xtol=1e-10)

# ---- validacion por celda ----
print('\ncelda: LRA  pd_pit(medio)  RD  |EC%|  delta')
rows = []
for k, sub in fit.groupby(['tipo_ingreso', 'nodo']):
    lra, pit, rd = LRA[k], sub.pd_pit.mean(), sub.y.mean()
    ec = abs(pit / rd - 1) * 100 if rd > 0 else np.nan
    rows.append(dict(tipo_ingreso=k[0], nodo=k[1], n=len(sub), lra=round(lra, 5),
                     pd_pit=round(pit, 5), rd=round(rd, 5), ec_pct=round(ec, 2), delta=round(deltas[k], 5)))
vc = pd.DataFrame(rows); print(vc.to_string(index=False))
print('\nGLOBAL: pd_pit medio=%.5f  RD=%.5f  |EC| celda media=%.2f%%  Gini(pd_pit)=%.4f  Gini(pd_raw)=%.4f' % (
    fit.pd_pit.mean(), fit.y.mean(), vc.ec_pct.mean(), K.gini(fit.pd_pit.values, fit.y.values), K.gini(fit.pr.values, fit.y.values)))

# ---- guardar coefs desplegados ----
dd = [dict(tipo_ingreso=k[0], nodo=k[1], delta=round(v, 8)) for k, v in deltas.items()]
json.dump({'globales': g, 'calibrador': CALINFO, 'deltas': dd, 'delta_global': round(delta_glob, 8),
           'lra': {f'{k[0]}|{k[1]}': round(LRA[k], 6) for k in deltas}},
          open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json'), 'w'), indent=1)
print('delta_global (fallback) = %.5f' % delta_glob)
vc.to_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv'), index=False)
print('\n-> coeficientes_finales.json + celdas_coef.csv')
