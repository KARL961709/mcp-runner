# -*- coding: utf-8 -*-
"""Cadena desplegada con macro de 2 FACTORES (IPC + salario formal real) vs 1 (IPC).
Comprueba como queda: calce mensual, meses ambar 2024H2, |EC| asentado, OOT honesto."""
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

FEN = r'C:\Users\CARLOS\Downloads\FEN2026\FEN2026\Formato Proyección (Junio - 2026).xlsx'
TCNB = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data'
OUT = os.path.join(ROOT, 'outputs')
COVID = set(f'2020{m:02d}' for m in range(1, 13))
RHO, LAM = 0.0332, 1.0
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
bench = json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json')))
CB = {sp: bench[sp]['chosen'] for sp in bench}

# ---- salario formal real (crecimiento yoy), mensual, del marco SAE ----
raw = pd.read_excel(FEN, sheet_name='Proyeccion SAE - Base', header=None)
names = [str(x) for x in raw.iloc[3].tolist()]
csal = next(i for i, n in enumerate(names) if 'formal real' in n.lower() and 'informal' not in n.lower())
d = raw.iloc[5:, :].copy()
d['fecha'] = pd.to_datetime(d[1], errors='coerce')
d = d.dropna(subset=['fecha'])
s = pd.Series(pd.to_numeric(d[csal].values, errors='coerce'), index=d['fecha']).resample('MS').interpolate('linear')
sal = (s.pct_change(12) * 100)
sal.index = sal.index.strftime('%Y%m')

df = pd.read_parquet(os.path.join(ROOT, 'data', 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
i3 = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl'].rolling(3, min_periods=1).mean()
rdm = df[(df.flg_clean == 1) & df.y.notna()].groupby('codmes')['y'].mean()
rh = rdm[(rdm.index >= '201901') & (rdm.index <= '202505') & ~rdm.index.isin(COVID)]
zrh = probit(rh.values)
xi = i3.reindex(rh.index).values
xs = sal.reindex(rh.index).values
ok = np.isfinite(xi) & np.isfinite(xs)
mu_i = float(i3.loc[(i3.index >= '202311') & (i3.index <= '202505')].mean())
mu_s = float(sal.loc[(sal.index >= '202311') & (sal.index <= '202505')].mean())


def build_dt(mode):
    if mode == 'IPC':
        b = ols_hac(zrh[ok], xi[ok])['beta']
        raw_d = b[1] * (i3 - mu_i)
        info = 'b_ipc=%.4f' % b[1]
    else:
        b = ols_hac(zrh[ok], np.column_stack([xi[ok], xs[ok]]))['beta']
        raw_d = b[1] * (i3 - mu_i) + b[2] * (sal.reindex(i3.index) - mu_s)
        info = 'b_ipc=%.4f b_sal=%.4f' % (b[1], b[2])
    lo, hi = np.nanpercentile(raw_d.reindex(rh.index).values, [5, 95])
    return raw_d.clip(lo, hi), info


def fit_monitor(d_t, train_fin='202505'):
    z1 = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= train_fin)].copy()
    z1['p'] = z1.pd_raw.astype(float)
    v3 = set(k for k, v in z1.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= 30)
    vn = set(k for k, v in z1.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= 20)

    def ak(r):
        k3 = (r.sub_producto, r.tipo_ingreso, r.nodo)
        if k3 in v3:
            return 't|%s|%s|%s' % k3
        if (r.sub_producto, r.nodo) in vn:
            return 'n|%s|%s' % (r.sub_producto, r.nodo)
        return 'p|%s' % r.sub_producto
    cf = {}
    z1['zc'] = 0.0
    for sp, g in z1.groupby('sub_producto'):
        f, ap = C.CALIBS[CB[sp]]
        par = f(g.p.values, g.y.values)
        cf[sp] = (ap, par)
        z1.loc[g.index, 'zc'] = Phinv(clp(ap(g.p.values, par)))
    z1['ak'] = z1.apply(ak, axis=1)
    z1['dt'] = d_t.reindex(z1.codmes).values
    lra = {k: float(g.y.mean()) for k, g in z1.groupby('ak')}
    dd = {}
    for k, g in z1.groupby('ak'):
        zc, ft = g.zc.values, g.dt.values
        try:
            dd[k] = brentq(lambda x: Phi((zc + x + LAM * ft) / np.sqrt(1 - RHO)).mean() - lra[k], -8, 8)
        except Exception:
            dd[k] = 0.0
    zf = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202507')].copy()
    zf['p'] = zf.pd_raw.astype(float)
    zf['ak'] = zf.apply(ak, axis=1)
    zf['zc'] = 0.0
    for sp, g in zf.groupby('sub_producto'):
        ap, par = cf[sp]
        zf.loc[g.index, 'zc'] = Phinv(clp(ap(g.p.values, par)))
    zf['dt'] = d_t.reindex(zf.codmes).values
    zf['pit'] = Phi((zf.zc.values + zf.ak.map(dd).fillna(0).values + LAM * zf.dt.values) / np.sqrt(1 - RHO))
    g = zf.groupby('codmes').agg(rd=('y', 'mean'), pit=('pit', 'mean'))
    g['ec'] = g.pit / g.rd - 1
    return g


sem = lambda e: 'V' if abs(e) <= .10 else ('A' if abs(e) <= .25 else 'R')
res = {}
for mode in ['IPC', 'IPC+SAL']:
    d_t, info = build_dt(mode)
    g = fit_monitor(d_t)
    ga = g[g.index <= '202505']
    res[mode] = {'g': g, 'info': info, 'eca': ga.ec.abs().mean(),
                 'V': int((ga.ec.apply(sem) == 'V').sum()), 'A': int((ga.ec.apply(sem) == 'A').sum()), 'R': int((ga.ec.apply(sem) == 'R').sum())}
    print("== %s (%s) ==  |EC| asentado=%.1f%%  V/A/R=%d/%d/%d" % (mode, info, res[mode]['eca'] * 100, res[mode]['V'], res[mode]['A'], res[mode]['R']))

print("\n== meses ambar 2024H2 + reciente: EC IPC vs IPC+SAL ==")
print("  mes      RD      EC_IPC     EC_IPC+SAL")
for cm in ['202409', '202410', '202411', '202412', '202503', '202506', '202507']:
    a, b = res['IPC']['g'], res['IPC+SAL']['g']
    print("  %s  %5.2f%%   %+6.0f%%    %+6.0f%%" % (cm, a.loc[cm, 'rd'] * 100, a.loc[cm, 'ec'] * 100, b.loc[cm, 'ec'] * 100))

# ---- OOT rolling honesto a nivel de cadena (fit<=c-1), A vs B ----
print("\n== OOT rolling point-in-time (|EC| chain, ultimos 6 meses asentados) ==")
meses = sorted(df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202505')].codmes.unique())
for mode in ['IPC', 'IPC+SAL']:
    ecs = []
    for c in meses[-6:]:
        # re-estimar beta y d_t con RD_hist <= mes previo, fit cadena <= c-1, predecir c
        prev = meses[meses.index(c) - 1]
        rhc = rdm[(rdm.index >= '201901') & (rdm.index <= prev) & ~rdm.index.isin(COVID)]
        zc_ = probit(rhc.values)
        xic, xsc = i3.reindex(rhc.index).values, sal.reindex(rhc.index).values
        okc = np.isfinite(xic) & np.isfinite(xsc)
        if mode == 'IPC':
            bb = ols_hac(zc_[okc], xic[okc])['beta']
            dtc = (bb[1] * (i3 - mu_i))
        else:
            bb = ols_hac(zc_[okc], np.column_stack([xic[okc], xsc[okc]]))['beta']
            dtc = (bb[1] * (i3 - mu_i) + bb[2] * (sal.reindex(i3.index) - mu_s))
        lo, hi = np.nanpercentile(dtc.reindex(rhc.index).values, [5, 95])
        dtc = dtc.clip(lo, hi)
        gc = fit_monitor(dtc, train_fin=prev)
        if c in gc.index:
            ecs.append(abs(gc.loc[c, 'ec']))
    print("  %-8s OOT |EC|=%.1f%%  (n=%d)" % (mode, np.mean(ecs) * 100, len(ecs)))

json.dump({m: {'g': {k: [float(res[m]['g'].loc[k, 'rd']), float(res[m]['g'].loc[k, 'pit']), float(res[m]['g'].loc[k, 'ec'])] for k in res[m]['g'].index},
               'eca': res[m]['eca'], 'V': res[m]['V'], 'A': res[m]['A'], 'R': res[m]['R'], 'info': res[m]['info']} for m in res},
          open(os.path.join(OUT, 'json', 'dosfactores.json'), 'w'), indent=2)
print("\nguardado -> outputs/json/dosfactores.json")
