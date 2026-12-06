# -*- coding: utf-8 -*-
"""Experimento: cuanta OSCILACION agregar y como. Prueba palancas defendibles
(cap del factor macro + lambda) y mide, bajo OOT rolling point-in-time honesto:
  - |EC| OOT (bias-varianza: baja = mejor)
  - sd de la PD (probit) = oscilacion  (RD real sd=0.080; techo sistemico 0.057)
  - calce de los 2 meses recientes (202506-07)
El 'mejor' = el que MINIMIZA el OOT (no el que mas oscila).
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

DATA, OUT = os.path.join(ROOT, 'data'), os.path.join(ROOT, 'outputs')
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
COVID = set(f'2020{m:02d}' for m in range(1, 13))
RHO = 0.0332
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
bench = json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json')))
CB = {sp: bench[sp]['chosen'] for sp in bench}
beta = json.load(open(os.path.join(OUT, 'json', 'ciclo_panel.json')))['clean']['beta_ma3']

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
i3 = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl'].rolling(3, min_periods=1).mean()
rdm = df[(df.flg_clean == 1) & df.y.notna()].groupby('codmes')['y'].mean()

base = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202505')].copy()
base['p'] = base['pd_raw'].astype(float)
meses = sorted(base.codmes.unique())


def ft_of(train_max, cap):
    rh = rdm[(rdm.index >= '201901') & (rdm.index <= train_max) & ~rdm.index.isin(COVID)]
    b = ols_hac(probit(rh.values), i3.reindex(rh.index).values)['beta'][1]
    mu = float(i3.loc[(i3.index >= '202311') & (i3.index <= train_max)].mean())
    d = b * (i3 - mu)
    if cap is None:
        return d
    lo, hi = np.nanpercentile(d.reindex(rh.index).values, cap)
    return d.clip(lo, hi)


def akey(r, v3, vn):
    k3 = (r.sub_producto, r.tipo_ingreso, r.nodo)
    if k3 in v3:
        return ('t',) + k3
    if (r.sub_producto, r.nodo) in vn:
        return ('n', r.sub_producto, r.nodo)
    return ('p', r.sub_producto)


def fit_apply(tr, obs, lam, cap, train_max):
    dt = ft_of(train_max, cap)
    v3 = set(k for k, v in tr.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= 30)
    vn = set(k for k, v in tr.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= 20)
    cal = {}
    for sp, g in tr.groupby('sub_producto'):
        f, ap = C.CALIBS[CB[sp]]
        cal[sp] = (ap, f(g['p'].values, g['y'].values))
    tr = tr.assign(ak=tr.apply(lambda r: akey(r, v3, vn), axis=1))
    zc = np.zeros(len(tr))
    for sp, g in tr.groupby('sub_producto'):
        ap, par = cal[sp]
        zc[tr.index.get_indexer(g.index)] = Phinv(clp(ap(g['p'].values, par)))
    tr = tr.assign(zc=zc, dt=dt.reindex(tr.codmes).values)
    lra = {k: float(g['y'].mean()) for k, g in tr.groupby('ak')}
    dd = {}
    for k, g in tr.groupby('ak'):
        z, ft = g['zc'].values, g['dt'].values
        try:
            dd[k] = brentq(lambda x: Phi((z + x + lam * ft) / np.sqrt(1 - RHO)).mean() - lra[k], -8, 8)
        except Exception:
            dd[k] = 0.0
    ak2 = obs.apply(lambda r: akey(r, v3, vn), axis=1)
    zc2 = np.zeros(len(obs))
    for sp, g in obs.groupby('sub_producto'):
        ap, par = cal[sp]
        zc2[obs.index.get_indexer(g.index)] = Phinv(clp(ap(g['p'].values, par)))
    dl = ak2.map(dd).fillna(0).values
    dd2 = dt.reindex(obs.codmes).values
    return Phi((zc2 + dl + lam * dd2) / np.sqrt(1 - RHO))


fwd = df[(df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= '202508') & (df.codmes <= '202601')].copy()
fwd['p'] = fwd['pd_raw'].astype(float)


def evalset(lam, cap):
    oot = {}
    for c in meses[-6:]:
        tr, te = base[base.codmes < c], base[base.codmes == c]
        oot[c] = float(fit_apply(tr, te, lam, cap, meses[meses.index(c) - 1]).mean() / te['y'].mean() - 1)
    oo = pd.Series(oot)
    full = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202507')].copy()
    full['p'] = full['pd_raw'].astype(float)
    pit = fit_apply(base, full, lam, cap, '202505')
    t = pd.DataFrame({'cm': full.codmes.values, 'y': full.y.values, 'pit': pit})
    g = t.groupby('cm').agg(rd=('y', 'mean'), pit=('pit', 'mean'))
    pf = fit_apply(base, fwd, lam, cap, '202505')                 # PD forward (Z2 inmaduro)
    gf = pd.DataFrame({'cm': fwd.codmes.values, 'pit': pf}).groupby('cm')['pit'].mean()
    sd_pd = probit(g['pit'].values).std(ddof=1)
    rec = {m: g.loc[m, 'pit'] / g.loc[m, 'rd'] - 1 for m in ['202506', '202507']}
    return oo.abs().mean(), sd_pd, rec, g, gf


rdser = df[(df.flg_clean == 1) & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202507')].groupby('codmes')['y'].mean()
sd_rd = probit(rdser.values).std(ddof=1)
# descomposicion sistemico/idiosincratico
zr = probit(rdser.values)
x = i3.reindex(rdser.index).values
r = ols_hac(zr, x)
fitv = r['beta'][0] + r['beta'][1] * x
sd_sys, sd_idio = fitv.std(ddof=1), (zr - fitv).std(ddof=1)
print("sd RD (probit) = %.3f  |  sistemico(IPC) = %.3f  |  idiosincratico = %.3f" % (sd_rd, sd_sys, sd_idio))

SET = [(1.0, [5, 95], 'BASE lam=1 cap[5,95]'), (1.0, [1, 99], 'cap[1,99] lam=1'),
       (1.0, None, 'sin cap lam=1'), (1.5, None, 'sin cap lam=1.5'), (2.0, None, 'sin cap lam=2')]
PLOT = {'BASE lam=1 cap[5,95]': 'base', 'sin cap lam=2': 'l2'}    # trayectorias a graficar
settings, paths, paths_fwd = [], {}, {}
print("\n  setting                    OOT|EC|   sd_PD (osc.)   202506   202507")
for lam, cap, lab in SET:
    ec, sd, rec, g, gf = evalset(lam, cap)
    settings.append({'lab': lab, 'lam': lam, 'oot': ec, 'sd_pd': sd, 'sd_pct': sd / sd_rd,
                     'rec06': rec['202506'], 'rec07': rec['202507'], 'overfit': bool(ec > 0.06)})
    if lab in PLOT:
        paths[PLOT[lab]] = {cm: float(g.loc[cm, 'pit']) for cm in g.index}
        paths_fwd[PLOT[lab]] = {cm: float(gf.loc[cm]) for cm in gf.index}
    print("  %-26s %6.1f%%    %.3f (%3.0f%%)   %+5.0f%%   %+5.0f%%"
          % (lab, ec * 100, sd, 100 * sd / sd_rd, rec['202506'] * 100, rec['202507'] * 100))

# RD proyectada V1 (proyeccion_v1.csv) para el forward del panel de trayectorias
pv = pd.read_csv(os.path.join(OUT, 'csv', 'proyeccion_v1.csv'), dtype={'codmes': str})
rd_proy = {r['codmes']: float(r['rd12_proy_v1']) for _, r in pv.iterrows()}

json.dump({'sd_rd': float(sd_rd), 'sd_sys': float(sd_sys), 'sd_idio': float(sd_idio),
           'settings': settings, 'paths': paths, 'paths_fwd': paths_fwd,
           'rd': {cm: float(v) for cm, v in rdser.items()}, 'rd_proy': rd_proy},
          open(os.path.join(OUT, 'json', 'oscilacion.json'), 'w'), indent=2)
print("\nguardado -> outputs/json/oscilacion.json")
