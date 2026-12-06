# -*- coding: utf-8 -*-
"""Prueba: ¿el termino AR a lag 13 (el UNICO rezago de RD usable en produccion:
12m maduracion + ~1m reporte) reduce el error de la CADENA desplegada (que ya
ancla nivel via LRA)? OOT honesto, ultimos 6 meses asentados. macro vs macro+AR13."""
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
TCNB = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data'
COVID = set(f'2020{m:02d}' for m in range(1, 13))
RHO, LAM = 0.0332, 1.0
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
CB = {sp: json.load(open(os.path.join(ROOT, 'outputs/json/benchmark_calib.json')))[sp]['chosen'] for sp in ['PP_CD', 'PP_FACIL']}


def addm(c, k):
    t = (int(c) // 100) * 12 + (int(c) % 100) - 1 + k
    return '%04d%02d' % (t // 12, t % 12 + 1)


df = pd.read_parquet(os.path.join(ROOT, 'data/new_data/master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
i3 = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl'].rolling(3, min_periods=1).mean()
rdm = df[(df.flg_clean == 1) & df.y.notna()].groupby('codmes')['y'].mean()
zall = pd.Series(probit(rdm.values), index=rdm.index)
allm = sorted(df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202505')].codmes.unique())


def build_dt(train_max, ar13):
    rh = rdm[(rdm.index >= '201901') & (rdm.index <= train_max) & ~rdm.index.isin(COVID)]
    ipcv = i3.reindex(rh.index).values
    mu = float(i3.loc['202311':train_max].mean())
    if not ar13:
        b = ols_hac(probit(rh.values), ipcv)['beta']
        d = b[1] * (i3 - mu)
    else:
        z13 = np.array([zall.get(addm(c, -13), np.nan) for c in rh.index])
        ok = np.isfinite(ipcv) & np.isfinite(z13)
        b = ols_hac(probit(rh.values)[ok], np.column_stack([ipcv[ok], z13[ok]]))['beta']
        mz = float(np.mean(z13[ok]))
        z13f = pd.Series({c: zall.get(addm(c, -13), np.nan) for c in i3.index})
        d = b[1] * (i3 - mu) + b[2] * (z13f - mz)
    lo, hi = np.nanpercentile(d.reindex(rh.index).dropna().values, [5, 95])
    return d.clip(lo, hi)


def chain_oot(ar13):
    ecs = []
    for c in allm[-6:]:
        prev = allm[allm.index(c) - 1]
        dt = build_dt(prev, ar13)
        tr = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= prev)].copy()
        v3 = set(k for k, v in tr.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= 30)
        vn = set(k for k, v in tr.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= 20)

        def ak(r):
            k3 = (r.sub_producto, r.tipo_ingreso, r.nodo)
            return 't|%s|%s|%s' % k3 if k3 in v3 else ('n|%s|%s' % (r.sub_producto, r.nodo) if (r.sub_producto, r.nodo) in vn else 'p|%s' % r.sub_producto)
        cf = {}
        zc = np.zeros(len(tr))
        tr = tr.assign(ak=tr.apply(ak, axis=1))
        for sp, g in tr.groupby('sub_producto'):
            f, ap = C.CALIBS[CB[sp]]
            par = f(g.pd_raw.astype(float).values, g.y.values)
            cf[sp] = (ap, par)
            zc[tr.index.get_indexer(g.index)] = Phinv(clp(ap(g.pd_raw.astype(float).values, par)))
        tr = tr.assign(zc=zc, dt=dt.reindex(tr.codmes).values)
        lra = {k: float(g.y.mean()) for k, g in tr.groupby('ak')}
        dd = {}
        for k, g in tr.groupby('ak'):
            z_, ft = g.zc.values, g.dt.values
            try:
                dd[k] = brentq(lambda x: Phi((z_ + x + LAM * ft) / np.sqrt(1 - RHO)).mean() - lra[k], -8, 8)
            except Exception:
                dd[k] = 0.0
        te = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes == c)].copy()
        te = te.assign(ak=te.apply(ak, axis=1))
        zc2 = np.zeros(len(te))
        for sp, g in te.groupby('sub_producto'):
            ap, par = cf[sp]
            zc2[te.index.get_indexer(g.index)] = Phinv(clp(ap(g.pd_raw.astype(float).values, par)))
        pit = Phi((zc2 + te.ak.map(dd).fillna(0).values + LAM * dt.reindex(te.codmes).values) / np.sqrt(1 - RHO))
        ecs.append(abs(pit.mean() / te.y.mean() - 1))
    return float(np.mean(ecs))


print('=== CADENA desplegada: macro solo vs macro + AR13 (OOT honesto) ===')
print('  macro IPC (actual)     |EC| OOT = %.1f%%' % (chain_oot(False) * 100))
print('  macro IPC + AR13       |EC| OOT = %.1f%%' % (chain_oot(True) * 100))
print('  (AR13 = RD de hace 13m, unico rezago de RD disponible en produccion)')
