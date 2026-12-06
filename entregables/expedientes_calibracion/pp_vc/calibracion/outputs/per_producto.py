# -*- coding: utf-8 -*-
"""Series por PRODUCTO (PP_FACIL y PP_CD) por separado: RD cerrada + PD desplegada +
proyeccion V1, para no mostrar solo el pooled (dominado por PP_FACIL). Cadena real."""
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
RHO, LAM = 0.0332, 1.0
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
bench = json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json')))
CB = {sp: bench[sp]['chosen'] for sp in bench}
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

fitw = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202505')].copy()
fitw['p'] = fitw['pd_raw'].astype(float)
v3 = set(k for k, v in fitw.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= 30)
vn = set(k for k, v in fitw.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= 20)


def ak(r):
    k3 = (r.sub_producto, r.tipo_ingreso, r.nodo)
    if k3 in v3:
        return ('t',) + k3
    if (r.sub_producto, r.nodo) in vn:
        return ('n', r.sub_producto, r.nodo)
    return ('p', r.sub_producto)


fitw['ak'] = fitw.apply(ak, axis=1)
cf, fitw['zc'] = {}, 0.0
for sp, g in fitw.groupby('sub_producto'):
    f, ap = C.CALIBS[CB[sp]]
    par = f(g['p'].values, g['y'].values)
    cf[sp] = (ap, par)
    fitw.loc[g.index, 'zc'] = Phinv(clp(ap(g['p'].values, par)))
fitw['dt'] = dt.reindex(fitw.codmes).values
lra = {}
for k in fitw.ak.unique():
    if k[0] == 't':
        gg = fitw[(fitw.sub_producto == k[1]) & (fitw.tipo_ingreso == k[2]) & (fitw.nodo == k[3])]
    elif k[0] == 'n':
        gg = fitw[(fitw.sub_producto == k[1]) & (fitw.nodo == k[2])]
    else:
        gg = fitw[fitw.sub_producto == k[1]]
    lra[k] = float(gg.y.mean())
dd = {}
for k, g in fitw.groupby('ak'):
    zc, ft = g.zc.values, g.dt.values
    try:
        dd[k] = brentq(lambda x: Phi((zc + x + LAM * ft) / np.sqrt(1 - RHO)).mean() - lra[k], -8, 8)
    except Exception:
        dd[k] = 0.0


def apply_pit(sub):
    sub = sub.copy()
    sub['ak'] = sub.apply(ak, axis=1)
    zc = np.zeros(len(sub))
    for sp, g in sub.groupby('sub_producto'):
        ap, par = cf[sp]
        zc[sub.index.get_indexer(g.index)] = Phinv(clp(ap(g['pd_raw'].astype(float).values, par)))
    dl = sub['ak'].map(dd).fillna(0).values
    dtt = dt.reindex(sub.codmes).values
    return Phi((zc + dl + LAM * dtt) / np.sqrt(1 - RHO))


clsd = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202507')].copy()
clsd['pit'] = apply_pit(clsd)
fwd = df[(df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= '202508') & (df.codmes <= '202601')].copy()
fwd['pit'] = apply_pit(fwd)


# ---- V1 por producto ----
def v1_proy(sp):
    d = df[(df.flg_clean == 1) & df.pd_raw.notna() & (df.sub_producto == sp)].copy()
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
    dev = {m: float((mat[(mat['rd_%d' % m] > 0) & (mat['rd_12'] > 0)]['rd_12'] / mat[(mat['rd_%d' % m] > 0) & (mat['rd_12'] > 0)]['rd_%d' % m]).median())
           for m in range(1, 12) if ((mat['rd_%d' % m] > 0) & (mat['rd_12'] > 0)).sum() >= 3}
    out = {}
    for cm in range(202508, 202602):
        h = min((2026 * 12 + 7) - (cm // 100 * 12 + cm % 100), 11)   # meses observables de cm a 202607
        while h >= 1 and (('rd_%d' % h) not in met.columns or cm not in met.index or pd.isna(met.loc[cm, 'rd_%d' % h]) or met.loc[cm, 'rd_%d' % h] <= 0):
            h -= 1
        if h < 3 or h not in dev or cm not in met.index:
            continue
        col = 'rd_%d' % h
        rb = float(met.loc[cm, col])
        ven = (met.index >= 202401) & (~met.index.isin([int(x) for x in COVID]))
        hr = met.loc[ven & (met.index <= cm), col].dropna()
        hr = hr[hr > 0].values
        sub = met.loc[ven & (met.index < cm)]
        hd = (sub.loc[(sub['rd_12'] > 0) & (sub[col] > 0), 'rd_12'] / sub.loc[(sub['rd_12'] > 0) & (sub[col] > 0), col]).values
        if len(hr) == 0 or len(hd) == 0:
            continue
        rng = float(np.sum(hr < rb) / (len(hr) - 1)) if len(hr) > 1 else 1.0
        fac = float(np.percentile(hd, (1 - rng) * 100))
        out[str(cm)] = rb * fac
    return out


res = {}
for sp in ['PP_FACIL', 'PP_CD']:
    cc = clsd[clsd.sub_producto == sp]
    ff = fwd[fwd.sub_producto == sp]
    rd = cc.groupby('codmes')['y'].mean()
    pd_c = cc.groupby('codmes')['pit'].mean()
    pd_f = ff.groupby('codmes')['pit'].mean()
    res[sp] = {'rd': {k: float(v) for k, v in rd.items()},
               'pd': {k: float(v) for k, v in pd_c.items()},
               'pd_fwd': {k: float(v) for k, v in pd_f.items()},
               'rd_proy': v1_proy(sp),
               'n': int(len(cc[cc.codmes <= '202505'])), 'malos': int(cc[cc.codmes <= '202505']['y'].sum()),
               'calib': CB[sp]}
    ec = (pd_c.reindex(rd.index) / rd - 1)
    ecs = ec[ec.index <= '202505']
    sem = lambda e: 'V' if abs(e) <= .10 else ('A' if abs(e) <= .25 else 'R')
    vc = ecs.apply(sem)
    print("%-9s calib=%-9s n=%d malos=%d  |EC|asent=%.1f%%  V/A/R=%d/%d/%d"
          % (sp, CB[sp], res[sp]['n'], res[sp]['malos'], ecs.abs().mean() * 100,
             (vc == 'V').sum(), (vc == 'A').sum(), (vc == 'R').sum()))

json.dump(res, open(os.path.join(OUT, 'json', 'per_producto.json'), 'w'), indent=2)
print("guardado -> outputs/json/per_producto.json")
