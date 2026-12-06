# -*- coding: utf-8 -*-
"""Selecciona lambda por MEJOR AJUSTE OOS: rolling one-step-ahead (ancla expandiendo 202311..m-1,
predice m) sobre grilla fina; ademas holdout-bloque 202506-07. Guarda la curva y el argmin,
re-ancla los deltas al lambda elegido, y calcula las PROYECCIONES forward (202508-202608)."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_ecvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; A, B = co['calibrador']['A'], co['calibrador']['B']; RHO = g['rho']; SR = np.sqrt(1 - RHO)
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']

paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
sc = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
sc['zc'] = Phinv(clp(K.sig(A * K.logit(sc.pd_raw.astype(float).values) + B)))
sc['ft'] = ftm.reindex(sc.codmes).fillna(0.0).values
fit = sc[(sc.codmes <= C.MATURE_FIN) & sc.target_12m.notna()].copy(); fit['y'] = fit.target_12m.astype(float)


def deltas_at(tr, lam):
    dl = {}
    for k, s in tr.groupby(['tipo_ingreso', 'nodo']):
        dl[k] = brentq(lambda dd: Phi((s.zc.values + dd + lam * s.ft.values) / SR).mean() - s.y.mean(), -8, 8, xtol=1e-9)
    return dl


def pit(sub, dl, lam):
    dd = np.array([dl.get((t, n), np.nan) for t, n in zip(sub.tipo_ingreso, sub.nodo)])
    return Phi((sub.zc.values + dd + lam * sub.ft.values) / SR)


# ---- rolling one-step-ahead (expanding) sobre meses recientes ----
meses = sorted(fit.codmes.unique())
holdouts = [m for m in meses if m >= '202412']          # 8 meses de prueba OOS
grid = [round(x, 2) for x in np.arange(0.5, 5.01, 0.25)]
curve = []
for lam in grid:
    errs = []
    for m in holdouts:
        tr = fit[fit.codmes < m]
        te = fit[fit.codmes == m]
        if len(tr) < 5000 or te.empty:
            continue
        dl = deltas_at(tr, lam)
        p = pit(te, dl, lam).mean()
        errs.append(abs(p / te.y.mean() - 1))
    curve.append((lam, float(np.mean(errs)) * 100))
cur = pd.DataFrame(curve, columns=['lam', 'oos_ec'])
lam_star = float(cur.loc[cur.oos_ec.idxmin(), 'lam'])
print('=== lambda por mejor ajuste OOS (rolling one-step, %d holdouts %s..%s) ===' % (len(holdouts), holdouts[0], holdouts[-1]))
for _, r in cur.iterrows():
    mk = '  <== MIN' if abs(r.lam - lam_star) < 1e-6 else ('  (MLE)' if abs(r.lam - 1.86) < 0.13 and abs(r.lam - round(r.lam)) > 0.2 else '')
    print('  lambda=%.2f  OOS|EC| medio=%.2f%%%s' % (r.lam, r.oos_ec, mk))
print('\n>>> lambda* (min OOS) = %.2f | MLE=1.86 | actual desplegado=%.2f' % (lam_star, g['lambda_desplegado']))

# ---- proyecciones forward al lambda* (re-ancla en fit completo) ----
dl_star = deltas_at(fit, lam_star)
sc['pd_cal'] = pit(sc, dl_star, lam_star)
rd = sc[sc.target_12m.notna()].groupby('codmes').target_12m.apply(lambda s: s.astype(float).mean())
proj = sc.groupby('codmes').agg(n=('pd_cal', 'size'), pd_cal=('pd_cal', 'mean')).reset_index()
proj['rd'] = proj.codmes.map(rd).values
proj['tramo'] = np.where(proj.codmes <= C.MATURE_FIN, 'fit', 'forward')
print('\n=== PROYECCIONES forward (lambda*=%.2f) ===' % lam_star)
for _, r in proj[proj.tramo == 'forward'].iterrows():
    print('  %s  pd_cal=%.4f  (n=%d)' % (r.codmes, r.pd_cal, r.n))
json.dump({'lam_star_oos': lam_star, 'lam_mle': 1.86, 'curva_oos': cur.round(3).to_dict('records')},
          open(os.path.join(ROOT, 'outputs/json/lambda_fit_oos.json'), 'w'), indent=1)
proj.to_csv(os.path.join(ROOT, 'outputs/csv/proyeccion_ec.csv'), index=False)
print('\n-> lambda_fit_oos.json + proyeccion_ec.csv')