# -*- coding: utf-8 -*-
"""Evolutivo mensual por SCOPE: clean (flg_clean=1), dirty (flg_clean=0), clean+dirty.
Clean = cadena desplegada (nodo-aware). Dirty = calibrador clean + overlay de nivel
(sub_producto). clean+dirty = union. Cada uno con RD, PD y proyeccion V1."""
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
TCNB = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data'
COVID = set(f'2020{m:02d}' for m in range(1, 13))
RHO, LAM = 0.0332, 1.0
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
CB = {sp: json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json')))[sp]['chosen'] for sp in ['PP_CD', 'PP_FACIL']}
beta = json.load(open(os.path.join(OUT, 'json', 'ciclo_panel.json')))['clean']['beta_ma3']

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
io = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl']
ip = ipc[ipc.fuente != 'observado'].set_index('codmes')['infl'] if (ipc.fuente != 'observado').any() else pd.Series(dtype=float)
i3 = io.combine_first(ip).sort_index().rolling(3, min_periods=1).mean()
rdm = df[(df.flg_clean == 1) & df.y.notna()].groupby('codmes')['y'].mean()
rh = rdm[(rdm.index >= '201901') & (rdm.index <= '202505') & ~rdm.index.isin(COVID)]
mu = float(i3.loc[(i3.index >= '202311') & (i3.index <= '202505')].mean())
draw = beta * (i3 - mu)
lo, hi = np.nanpercentile(draw.reindex(rh.index).values, [5, 95])
dt = draw.clip(lo, hi)

# ---- CLEAN: cadena desplegada (nodo-aware) ----
cl = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202505')].copy()
cl['p'] = cl.pd_raw.astype(float)
v3 = set(k for k, v in cl.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= 30)
vn = set(k for k, v in cl.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= 20)


def ak(r):
    k3 = (r.sub_producto, r.tipo_ingreso, r.nodo)
    if k3 in v3:
        return 't|%s|%s|%s' % k3
    if (r.sub_producto, r.nodo) in vn:
        return 'n|%s|%s' % (r.sub_producto, r.nodo)
    return 'p|%s' % r.sub_producto


cf = {}
cl['zc'] = 0.0
for sp, g in cl.groupby('sub_producto'):
    f, ap = C.CALIBS[CB[sp]]
    par = f(g.p.values, g.y.values)
    cf[sp] = (ap, par)
    cl.loc[g.index, 'zc'] = Phinv(clp(ap(g.p.values, par)))
cl['ak'] = cl.apply(ak, axis=1)
cl['dt'] = dt.reindex(cl.codmes).values
lra = {k: float(g.y.mean()) for k, g in cl.groupby('ak')}
dd = {}
for k, g in cl.groupby('ak'):
    zc, ft = g.zc.values, g.dt.values
    try:
        dd[k] = brentq(lambda x: Phi((zc + x + LAM * ft) / np.sqrt(1 - RHO)).mean() - lra[k], -8, 8)
    except Exception:
        dd[k] = 0.0

# ---- DIRTY: overlay de nivel por sub_producto ----
cld = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202505')]
did = df[(df.flg_clean == 0) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202505')]
ddirty = {}
for sp in ['PP_FACIL', 'PP_CD']:
    ap, par = cf[sp]
    di = did[did.sub_producto == sp]
    pce = ap(di.pd_raw.astype(float).values, par)
    rd_di = di.y.mean()
    if len(di) >= 200:
        ddirty[sp] = float(Phinv(clp(rd_di)) - Phinv(clp(pce.mean())))
    else:
        ddirty[sp] = ddirty['PP_FACIL']

# ---- aplicar a TODO (202311-202601, incl forward) por scope ----
full = df[df.pd_raw.notna() & (df.codmes >= '202311') & (df.codmes <= '202601') & (df.flg_clean != 99)].copy()
full['p'] = full.pd_raw.astype(float)
full['dt'] = dt.reindex(full.codmes).values
full['pit'] = np.nan
# clean accounts
m = full.flg_clean == 1
fc = full[m].copy()
fc['ak'] = fc.apply(ak, axis=1)
zc = np.zeros(len(fc))
for sp, g in fc.groupby('sub_producto'):
    ap, par = cf[sp]
    zc[fc.index.get_indexer(g.index)] = Phinv(clp(ap(g.p.values, par)))
full.loc[m, 'pit'] = Phi((zc + fc.ak.map(dd).fillna(0).values + LAM * fc.dt.values) / np.sqrt(1 - RHO))
# dirty accounts
md = full.flg_clean == 0
fd = full[md].copy()
zcd = np.zeros(len(fd))
for sp, g in fd.groupby('sub_producto'):
    ap, par = cf[sp]
    zcd[fd.index.get_indexer(g.index)] = Phinv(clp(ap(g.p.values, par))) + ddirty[sp]
full.loc[md, 'pit'] = Phi((zcd + LAM * fd.dt.values) / np.sqrt(1 - RHO))


def maturity_v1(sub):
    d = sub.copy()
    d['ci'] = d.codmes.astype(int)
    rows = []
    for cm, g in d.groupby('ci'):
        fila = {'cm': cm}
        for hh in range(1, 13):
            v = g['target_%02dm' % hh].astype(float)
            ok = v.notna().sum()
            fila['rd_%d' % hh] = float(v.sum() / ok) if ok > 0 else np.nan
        rows.append(fila)
    met = pd.DataFrame(rows).set_index('cm').sort_index()
    mat = met[(met.index <= 202507) & (~met.index.isin([int(x) for x in COVID]))]
    dev = {mm: float((mat[(mat['rd_%d' % mm] > 0) & (mat['rd_12'] > 0)]['rd_12'] / mat[(mat['rd_%d' % mm] > 0) & (mat['rd_12'] > 0)]['rd_%d' % mm]).median())
           for mm in range(1, 12) if ((mat['rd_%d' % mm] > 0) & (mat['rd_12'] > 0)).sum() >= 3}
    out = {}
    for cm in range(202508, 202602):
        hh = min((2026 * 12 + 7) - (cm // 100 * 12 + cm % 100), 11)
        while hh >= 1 and (('rd_%d' % hh) not in met.columns or cm not in met.index or pd.isna(met.loc[cm, 'rd_%d' % hh]) or met.loc[cm, 'rd_%d' % hh] <= 0):
            hh -= 1
        if hh < 3 or hh not in dev or cm not in met.index:
            continue
        col = 'rd_%d' % hh
        rb = float(met.loc[cm, col])
        ven = (met.index >= 202401) & (~met.index.isin([int(x) for x in COVID]))
        hr = met.loc[ven & (met.index <= cm), col].dropna()
        hr = hr[hr > 0].values
        s2 = met.loc[ven & (met.index < cm)]
        hd = (s2.loc[(s2['rd_12'] > 0) & (s2[col] > 0), 'rd_12'] / s2.loc[(s2['rd_12'] > 0) & (s2[col] > 0), col]).values
        if len(hr) == 0 or len(hd) == 0:
            continue
        rng = float(np.sum(hr < rb) / (len(hr) - 1)) if len(hr) > 1 else 1.0
        out[str(cm)] = rb * float(np.percentile(hd, (1 - rng) * 100))
    return out


SC = {'clean': df.flg_clean == 1, 'dirty': df.flg_clean == 0, 'cd': df.flg_clean != 99}
res = {}
sem = lambda e: 'V' if abs(e) <= .10 else ('A' if abs(e) <= .25 else 'R')
for name, cond in SC.items():
    ff = full[full.flg_clean.isin([0, 1]) if name == 'cd' else (full.flg_clean == (1 if name == 'clean' else 0))]
    clo = ff[ff.codmes <= '202507']
    fwd = ff[ff.codmes >= '202508']
    rd = clo[clo.y.notna()].groupby('codmes')['y'].mean()
    pdc = clo.groupby('codmes')['pit'].mean()
    pdf = fwd.groupby('codmes')['pit'].mean()
    ec = (pdc.reindex(rd.index) / rd - 1)
    ga = ec[ec.index <= '202505']
    v1 = maturity_v1(df[cond & df.pd_raw.notna()])
    res[name] = {'rd': {k: float(v) for k, v in rd.items()}, 'pd': {k: float(v) for k, v in pdc.items()},
                 'pd_fwd': {k: float(v) for k, v in pdf.items()}, 'rd_proy': v1,
                 'eca': float(ga.abs().mean()), 'n': int(clo.groupby('codmes').size().mean()),
                 'V': int((ga.apply(sem) == 'V').sum()), 'A': int((ga.apply(sem) == 'A').sum()), 'R': int((ga.apply(sem) == 'R').sum())}
    print("%-6s  n/mes~%5d  |EC|asent=%.1f%%  V/A/R=%d/%d/%d  RD_media=%.2f%%"
          % (name, res[name]['n'], res[name]['eca'] * 100, res[name]['V'], res[name]['A'], res[name]['R'], np.mean(list(res[name]['rd'].values())) * 100))
json.dump({'res': res, 'dirty_delta': ddirty}, open(os.path.join(OUT, 'json', 'scopes.json'), 'w'), indent=2)
print('guardado -> outputs/json/scopes.json')
