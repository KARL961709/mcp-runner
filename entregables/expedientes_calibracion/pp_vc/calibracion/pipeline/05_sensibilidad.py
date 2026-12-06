# -*- coding: utf-8 -*-
"""Rigor / sensibilidad de la calibracion PP VC -- version corregida (reparos MRM).
Cadena = la desplegada (calibrador del benchmark, anclaje nodo-aware, LRA pooled,
ancla sobre la PD PIT, beta panel/IBK). Ejercicios:
  1) IN-SAMPLE vs OOT ROLLING POINT-IN-TIME (fit SOLO con <=c-1 -> sin look-ahead).
  2) macro ON (lambda=1) vs OFF (lambda=0) bajo el OOT honesto: aporta la macro?
  3) bias-varianza del grano (pooled / nodo-aware): calce OOT.
  4) leave-last-K-out: estabilidad de beta y LRA.
Ventana asentada 202311-202505 (cola 202506-07 excluida, 00_madurez).
"""
import os
import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit  # noqa: E402
import calibradores as C  # noqa: E402

DATA = os.path.join(ROOT, 'data')
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
OUT = os.path.join(ROOT, 'outputs')
COVID = set(f'2020{m:02d}' for m in range(1, 13))
Z1_INI, MATURE_FIN, RHO = '202311', '202505', 0.0332
MALOS_MIN, NODO_MIN = 30, 20
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
bench = json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json')))
CALIB_BY_SP = {sp: bench[sp]['chosen'] for sp in bench}

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc_ma3 = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl'].rolling(3, min_periods=1).mean()
mat = df[(df.flg_clean == 1) & df.y.notna()]
rd_all = mat.groupby('codmes')['y'].mean()

base = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() &
          (df.codmes >= Z1_INI) & (df.codmes <= MATURE_FIN)].copy()
base['p'] = base['pd_raw'].astype(float)


def akey(r, grain, v3, vn):
    if grain == 'pooled':
        return ('prod', r['sub_producto'])
    k3 = (r['sub_producto'], r['tipo_ingreso'], r['nodo'])
    if k3 in v3:
        return ('ti_nodo',) + k3
    if (r['sub_producto'], r['nodo']) in vn:
        return ('nodo', r['sub_producto'], r['nodo'])
    return ('prod', r['sub_producto'])


def build_ft(train_max):
    rh = rd_all[(rd_all.index >= '201901') & (rd_all.index <= train_max) & ~rd_all.index.isin(COVID)]
    x = ipc_ma3.reindex(rh.index).values
    b = ols_hac(probit(rh.values), x)['beta'][1]
    mu = float(ipc_ma3.loc[(ipc_ma3.index >= Z1_INI) & (ipc_ma3.index <= train_max)].mean())
    d = b * (ipc_ma3 - mu)
    lo, hi = np.nanpercentile(d.reindex(rh.index).values, [5, 95])
    return d.clip(lo, hi), b


def fit_chain(tr, lam, grain, train_max):
    d_t, beta = build_ft(train_max)
    calib = {}
    for sp, g in tr.groupby('sub_producto'):
        fit, ap = C.CALIBS[CALIB_BY_SP[sp]]
        calib[sp] = (ap, fit(g['p'].values, g['y'].values))
    v3 = set(k for k, v in tr.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= MALOS_MIN)
    vn = set(k for k, v in tr.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= NODO_MIN)
    tr = tr.assign(ak=tr.apply(lambda r: akey(r, grain, v3, vn), axis=1))
    # zc = probit del score calibrado, por sub_producto
    zc = np.zeros(len(tr))
    for sp, g in tr.groupby('sub_producto'):
        ap, par = calib[sp]
        zc[tr.index.get_indexer(g.index)] = Phinv(clp(ap(g['p'].values, par)))
    tr = tr.assign(zc=zc, dt=d_t.reindex(tr['codmes']).values)
    lra = {k: float(g['y'].mean()) for k, g in tr.groupby('ak')}
    delta = {}
    for k, g in tr.groupby('ak'):
        z, ft = g['zc'].values, g['dt'].values
        try:
            delta[k] = brentq(lambda d: Phi((z + d + lam * ft) / np.sqrt(1 - RHO)).mean() - lra[k], -8, 8)
        except Exception:
            delta[k] = 0.0
    return {'calib': calib, 'delta': delta, 'd_t': d_t, 'lam': lam, 'grain': grain, 'v3': v3, 'vn': vn, 'beta': beta, 'lra': lra}


def apply_chain(par, obs):
    ak = obs.apply(lambda r: akey(r, par['grain'], par['v3'], par['vn']), axis=1)
    zc = np.zeros(len(obs))
    for sp, g in obs.groupby('sub_producto'):
        ap, cp = par['calib'][sp]
        zc[obs.index.get_indexer(g.index)] = Phinv(clp(ap(g['p'].values, cp)))
    dl = ak.map(par['delta']).fillna(0.0).values
    dd = par['d_t'].reindex(obs['codmes']).values
    return Phi((zc + dl + par['lam'] * dd) / np.sqrt(1 - RHO))


def calce_meses(obs, pit):
    t = pd.DataFrame({'cm': obs['codmes'].values, 'y': obs['y'].values, 'pit': pit})
    g = t.groupby('cm').agg(rd=('y', 'mean'), pit=('pit', 'mean'))
    ec = g['pit'] / g['rd'] - 1
    return ec


sem = lambda e: 'V' if abs(e) <= .10 else ('A' if abs(e) <= .25 else 'R')
meses = sorted(base['codmes'].unique())

print("=" * 74)
print("  1) IN-SAMPLE vs OOT ROLLING POINT-IN-TIME (fit <= c-1, sin look-ahead)")
print("=" * 74)
par_is = fit_chain(base, 1.0, 'full', MATURE_FIN)
ec_is = calce_meses(base, apply_chain(par_is, base))
print("  IN-SAMPLE:           |EC|=%.1f%%  V/A/R=%d/%d/%d"
      % (ec_is.abs().mean() * 100, (ec_is.apply(sem) == 'V').sum(), (ec_is.apply(sem) == 'A').sum(), (ec_is.apply(sem) == 'R').sum()))
oot_ec = {}
for c in meses[-6:]:                       # ultimos 6 meses asentados como holdout 1-a-1
    tr = base[base['codmes'] < c]
    te = base[base['codmes'] == c]
    if te['y'].sum() < 5 or len(tr) < 5000:
        continue
    prevmax = meses[meses.index(c) - 1]
    p = fit_chain(tr, 1.0, 'full', prevmax)
    oot_ec[c] = float(apply_chain(p, te).mean() / te['y'].mean() - 1)
oo = pd.Series(oot_ec)
print("  OOT rolling (%d meses): |EC|=%.1f%%  V/A/R=%d/%d/%d"
      % (len(oo), oo.abs().mean() * 100, (oo.apply(sem) == 'V').sum(), (oo.apply(sem) == 'A').sum(), (oo.apply(sem) == 'R').sum()))
print("   EC OOT por mes: " + "  ".join("%s:%+.0f%%" % (c[-2:], e * 100) for c, e in oo.items()))

print("\n" + "=" * 74)
print("  2) MACRO ON (lambda=1) vs OFF (lambda=0) bajo OOT rolling honesto")
print("=" * 74)
for lam in [0.0, 1.0]:
    ecs = {}
    for c in meses[-6:]:
        tr, te = base[base['codmes'] < c], base[base['codmes'] == c]
        if te['y'].sum() < 5 or len(tr) < 5000:
            continue
        p = fit_chain(tr, lam, 'full', meses[meses.index(c) - 1])
        ecs[c] = float(apply_chain(p, te).mean() / te['y'].mean() - 1)
    e = pd.Series(ecs)
    print("  lambda=%.0f  OOT |EC|=%.1f%%  V/A/R=%d/%d/%d"
          % (lam, e.abs().mean() * 100, (e.apply(sem) == 'V').sum(), (e.apply(sem) == 'A').sum(), (e.apply(sem) == 'R').sum()))

print("\n" + "=" * 74)
print("  3) BIAS-VARIANZA del grano: OOT rolling |EC|")
print("=" * 74)
for grain in ['pooled', 'full']:
    ecs = {}
    for c in meses[-6:]:
        tr, te = base[base['codmes'] < c], base[base['codmes'] == c]
        if te['y'].sum() < 5 or len(tr) < 5000:
            continue
        p = fit_chain(tr, 1.0, grain, meses[meses.index(c) - 1])
        ecs[c] = float(apply_chain(p, te).mean() / te['y'].mean() - 1)
    e = pd.Series(ecs)
    ncell = len(set(base.apply(lambda r: akey(r, grain, par_is['v3'], par_is['vn']), axis=1)))
    print("  grano=%-7s celdas=%2d  OOT |EC|=%.1f%%  V/A/R=%d/%d/%d"
          % (grain, ncell, e.abs().mean() * 100, (e.apply(sem) == 'V').sum(), (e.apply(sem) == 'A').sum(), (e.apply(sem) == 'R').sum()))

print("\n" + "=" * 74)
print("  4) LEAVE-LAST-K-OUT: estabilidad de beta y LRA (PP_FACIL)")
print("=" * 74)
for k in [0, 1, 2, 3]:
    tmax = meses[-(k + 1)]
    p = fit_chain(base[base['codmes'] <= tmax], 1.0, 'full', tmax)
    lra_pf = np.mean([v for kk, v in p['lra'].items() if 'PP_FACIL' in kk])
    print("  quita %d ult.: train<=%s  beta=%.4f  LRA_PPF_media=%.2f%%" % (k, tmax, p['beta'], lra_pf * 100))

json.dump({'in_sample_ec': float(ec_is.abs().mean()), 'oot_rolling_ec': float(oo.abs().mean()),
           'oot_por_mes': {c: float(e) for c, e in oo.items()}},
          open(os.path.join(OUT, 'json', 'sensibilidad.json'), 'w'), indent=2)
print("\nguardado -> outputs/json/sensibilidad.json")
