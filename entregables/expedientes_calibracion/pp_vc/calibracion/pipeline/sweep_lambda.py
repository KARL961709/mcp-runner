# -*- coding: utf-8 -*-
"""Barrido de lambda EXTENDIDO a >1 (read-only, NO escribe coefs). Replica exacto el motor
de 03_pit.py (mismo z1/z2, cada lambda RE-ANCLADO a la LRA) y agrega lambda in {1.3,1.5,2.0}.
Objetivo: responder si SUBIR lambda mejora aqui (como en TC) o empeora (MLE local < 1)."""
import os, sys, json
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq, minimize_scalar
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit
import calibradores as C
DATA = os.path.join(ROOT, 'data'); TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"; OUT = os.path.join(ROOT, 'outputs')
COVID = set(f'2020{m:02d}' for m in range(1, 13))
Z1_INI, MATURE_FIN = '202311', '202505'
RHO = 0.0332; MALOS_MIN = 30; NODO_MIN = 20
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
sem = lambda ec: 'V' if abs(ec) <= .10 else ('A' if abs(ec) <= .25 else 'R')

bench = json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json'))); CALIB_BY_SP = {sp: bench[sp]['chosen'] for sp in bench}
beta_panel = float(json.load(open(os.path.join(OUT, 'json', 'ciclo_panel.json')))['clean']['beta_ma3'])
df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet')); df['codmes'] = df['codmes'].astype(str); df['y'] = df['target_12m'].astype(float)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc_full = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl'].combine_first(
    ipc[ipc.fuente != 'observado'].set_index('codmes')['infl'] if (ipc.fuente != 'observado').any() else pd.Series(dtype=float)).sort_index()
ipc_ma3 = ipc_full.rolling(3, min_periods=1).mean()
mat = df[(df.flg_clean == 1) & df.y.notna()]; rd_mes = mat.groupby('codmes')['y'].mean()
rd_hist = rd_mes[(rd_mes.index >= '201901') & (rd_mes.index <= MATURE_FIN) & ~rd_mes.index.isin(COVID)]
beta = beta_panel
mu = float(ipc_ma3.loc[(ipc_ma3.index >= Z1_INI) & (ipc_ma3.index <= MATURE_FIN)].mean())
d_raw = beta * (ipc_ma3 - mu)
lo, hi = np.nanpercentile(d_raw.reindex(rd_hist.index).values, [5, 95]); d_t = d_raw.clip(lo, hi)

z1 = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= Z1_INI) & (df.codmes <= MATURE_FIN)].copy()
z1['p'] = z1['pd_raw'].astype(float)
v3 = set(k for k, v in z1.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= MALOS_MIN)
vn = set(k for k, v in z1.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= NODO_MIN)
def anchor_key(r):
    if (r['sub_producto'], r['tipo_ingreso'], r['nodo']) in v3: return ('ti_nodo', r['sub_producto'], r['tipo_ingreso'], r['nodo'])
    if (r['sub_producto'], r['nodo']) in vn: return ('nodo', r['sub_producto'], r['nodo'])
    return ('prod', r['sub_producto'])
z1['anchor'] = z1.apply(anchor_key, axis=1)
def pop_of(k):
    if k[0] == 'ti_nodo': return z1[(z1.sub_producto == k[1]) & (z1.tipo_ingreso == k[2]) & (z1.nodo == k[3])]
    if k[0] == 'nodo': return z1[(z1.sub_producto == k[1]) & (z1.nodo == k[2])]
    return z1[z1.sub_producto == k[1]]
lra = {k: {'lra': float(pop_of(k)['y'].mean())} for k in z1['anchor'].unique()}
calib_fit = {}; z1['pd_cal'] = 0.0
for sp, g in z1.groupby('sub_producto'):
    fit, ap = C.CALIBS[CALIB_BY_SP[sp]]; par = fit(g['p'].values, g['y'].values); calib_fit[sp] = (ap, par)
    z1.loc[g.index, 'pd_cal'] = ap(g['p'].values, par)
z1['dt'] = d_t.reindex(z1['codmes']).values; z1['zc'] = Phinv(clp(z1['pd_cal'].values))
grp = z1.groupby('codmes'); D, N = grp['y'].sum(), grp['y'].count()
def solve_deltas(lam):
    dd = {}
    for k, g in z1.groupby('anchor'):
        zc, ft, target = g['zc'].values, g['dt'].values, lra[k]['lra']
        try: dd[k] = brentq(lambda d: Phi((zc + d + lam * ft) / np.sqrt(1 - RHO)).mean() - target, -8, 8)
        except Exception: dd[k] = 0.0
    return dd
def pit_with(lam, dd): return Phi((z1['zc'].values + z1['anchor'].map(dd).values + lam * z1['dt'].values) / np.sqrt(1 - RHO))
def negll(lam):
    pm = pd.Series(pit_with(lam, solve_deltas(lam)), index=z1.index).groupby(z1['codmes']).mean().reindex(D.index).clip(1e-6, 1 - 1e-6)
    return -np.sum(D.values * np.log(pm.values) + (N.values - D.values) * np.log(1 - pm.values))
lam_mle = float(minimize_scalar(negll, bounds=(0.0, 3.0), method='bounded').x)
def monthly_ec(pit):
    t = pd.DataFrame({'cm': z1['codmes'].values, 'y': z1['y'].values, 'pit': pit}).groupby('cm').agg(rd=('y', 'mean'), pit=('pit', 'mean'))
    return t['pit'] / t['rd'] - 1
z2 = df[(df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= '202508') & (df.codmes <= '202607')].copy()
z2['anchor'] = z2.apply(anchor_key, axis=1); z2['pd_cal'] = 0.0
for sp, g in z2.groupby('sub_producto'):
    ap, par = calib_fit[sp]; z2.loc[g.index, 'pd_cal'] = ap(g['pd_raw'].astype(float).values, par)
z2['zc'] = Phinv(clp(z2['pd_cal'].values)); z2['dt'] = d_t.reindex(z2['codmes']).values
def fwd_pd(lam, dd): return Phi((z2['zc'].values + z2['anchor'].map(dd).fillna(0.0).values + lam * z2['dt'].values) / np.sqrt(1 - RHO)).mean()

print("MLE lambda (Z1) = %.4f   mu=%.3f  cap=[%.3f,%.3f]  beta=%.4f" % (lam_mle, mu, lo, hi, beta))
print("\n  lambda        |EC|med(asent)  V/A/R    PD_Z1      PD_fwd_Z2")
base_ec = None
for tag, lm in [('0 (sin macro)', 0.0), ('MLE=%.2f' % lam_mle, lam_mle), ('0.68', 0.68), ('1 (TCNB)', 1.0), ('1.3', 1.3), ('1.5', 1.5), ('2.0', 2.0)]:
    dd = solve_deltas(lm); pit = pit_with(lm, dd); ec = monthly_ec(pit); s = ec.apply(sem)
    if lm == 0.0: base_ec = ec.abs().mean()
    print("  %-13s %9.2f%%      %d/%d/%d   %8.3f%%  %8.3f%%" % (tag, ec.abs().mean() * 100, (s == 'V').sum(), (s == 'A').sum(), (s == 'R').sum(), pit.mean() * 100, fwd_pd(lm, dd) * 100))
