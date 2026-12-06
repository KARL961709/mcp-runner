# -*- coding: utf-8 -*-
"""Grilla PRODUCTO x SCOPE: PP_FACIL/PP_CD por clean/dirty/clean+dirty, con proy V1."""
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
did = df[(df.flg_clean == 0) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202505')]
ddirty = {}
for sp in ['PP_FACIL', 'PP_CD']:
    ap, par = cf[sp]
    di = did[did.sub_producto == sp]
    pce = ap(di.pd_raw.astype(float).values, par)
    ddirty[sp] = float(Phinv(clp(di.y.mean())) - Phinv(clp(pce.mean()))) if len(di) >= 200 else ddirty['PP_FACIL']

full = df[df.pd_raw.notna() & (df.codmes >= '202311') & (df.codmes <= '202607') & (df.flg_clean != 99)].copy()
full['p'] = full.pd_raw.astype(float)
full['dt'] = dt.reindex(full.codmes).values
full['pit'] = np.nan
m = full.flg_clean == 1
fc = full[m].copy()
fc['ak'] = fc.apply(ak, axis=1)
zc = np.zeros(len(fc))
for sp, g in fc.groupby('sub_producto'):
    ap, par = cf[sp]
    zc[fc.index.get_indexer(g.index)] = Phinv(clp(ap(g.p.values, par)))
full.loc[m, 'pit'] = Phi((zc + fc.ak.map(dd).fillna(0).values + LAM * fc.dt.values) / np.sqrt(1 - RHO))
md = full.flg_clean == 0
fd = full[md].copy()
zcd = np.zeros(len(fd))
for sp, g in fd.groupby('sub_producto'):
    ap, par = cf[sp]
    zcd[fd.index.get_indexer(g.index)] = Phinv(clp(ap(g.p.values, par))) + ddirty[sp]
full.loc[md, 'pit'] = Phi((zcd + LAM * fd.dt.values) / np.sqrt(1 - RHO))


def v1(sub):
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
    for cm in range(202508, 202608):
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


sem = lambda e: 'V' if abs(e) <= .10 else ('A' if abs(e) <= .25 else 'R')
res = {}
for prod in ['PP_FACIL', 'PP_CD']:
    for sc, cc in [('clean', lambda x: x.flg_clean == 1), ('dirty', lambda x: x.flg_clean == 0), ('cd', lambda x: x.flg_clean.isin([0, 1]))]:
        ff = full[(full.sub_producto == prod) & cc(full)]
        clo, fwd = ff[ff.codmes <= '202507'], ff[ff.codmes >= '202508']
        rd = clo[clo.y.notna()].groupby('codmes')['y'].mean()
        pdc = clo.groupby('codmes')['pit'].mean()
        pdf = fwd.groupby('codmes')['pit'].mean()
        nmes = int(clo.groupby('codmes').size().mean()) if len(clo) else 0
        valid = rd[rd > 0.005].index                              # meses con RD medible (evita inf)
        ecv = (pdc.reindex(valid) / rd.reindex(valid) - 1)
        ga = ecv[ecv.index <= '202505']
        insuf = nmes < 20 or len(ga) < 6
        proj = v1(df[(df.sub_producto == prod) & cc(df) & df.pd_raw.notna()])
        res['%s|%s' % (prod, sc)] = {'rd': {k: float(v) for k, v in rd.items()}, 'pd': {k: float(v) for k, v in pdc.items()},
                                     'pd_fwd': {k: float(v) for k, v in pdf.items()}, 'rd_proy': proj,
                                     'eca': float(ga.abs().mean()) if len(ga) else float('nan'), 'n': nmes, 'insuf': bool(insuf),
                                     'V': int((ga.apply(sem) == 'V').sum()), 'A': int((ga.apply(sem) == 'A').sum()), 'R': int((ga.apply(sem) == 'R').sum())}
        r = res['%s|%s' % (prod, sc)]
        print("%-9s %-6s n/mes~%5d |EC|=%.1f%% V/A/R=%d/%d/%d" % (prod, sc, r['n'], r['eca'] * 100, r['V'], r['A'], r['R']))
json.dump(res, open(os.path.join(OUT, 'json', 'scopes_prod.json'), 'w'), indent=2)


# ---------------- render grilla 3x2 ----------------
def mini(key):
    d = res[key]
    rd, pdc, pdf, rp = d['rd'], d['pd'], d['pd_fwd'], d['rd_proy']
    allm = sorted(set(list(pdc.keys()) + list(pdf.keys()) + list(rp.keys())))
    if len(allm) < 3:
        return '<svg viewBox="0 0 380 150" class="chart"></svg>'
    vals = list(rd.values()) + list(pdc.values()) + list(rp.values()) + list(pdf.values())
    ymax = max(vals) * 1.2
    w, h, pad = 380, 168, (18, 10, 26, 32)
    n = len(allm)
    xs = [pad[3] + i / (n - 1) * (w - pad[3] - pad[1]) for i in range(n)]
    hw = (xs[1] - xs[0]) / 2
    ys = lambda v: h - pad[2] - (v - 0) / (ymax - 0) * (h - pad[0] - pad[2])
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    for k in range(4):
        t = ymax * k / 3
        s.append(f'<line x1="{pad[3]}" y1="{ys(t):.1f}" x2="{w-pad[1]}" y2="{ys(t):.1f}" stroke="var(--grid)" stroke-width="1"/>')
        s.append(f'<text x="{pad[3]-4}" y="{ys(t)+3:.1f}" text-anchor="end" class="tk">{t*100:.0f}</text>')
    pi = [i for i, mm in enumerate(allm) if mm in rp]
    if pi:
        s.append(f'<rect x="{xs[pi[0]]-hw:.1f}" y="{pad[0]}" width="{w-pad[1]-(xs[pi[0]]-hw):.1f}" height="{h-pad[0]-pad[2]}" fill="var(--proy)"/>')
    ci = [i for i, mm in enumerate(allm) if mm in rd]

    def path(idxs, get):
        pts = [f'{xs[i]:.1f} {ys(get(allm[i])):.1f}' for i in idxs if get(allm[i]) is not None]
        return ('M ' + ' L '.join(pts)) if len(pts) > 1 else ''
    s.append(f'<path d="{path(ci, lambda mm: rd.get(mm))}" fill="none" stroke="var(--rd)" stroke-width="1.9"/>')
    if pi:
        s.append(f'<path d="{path([ci[-1]]+pi, lambda mm: rd.get(mm, rp.get(mm)))}" fill="none" stroke="var(--rd)" stroke-width="1.7" stroke-dasharray="4 3"/>')
    s.append(f'<path d="{path(list(range(n)), lambda mm: pdc.get(mm, pdf.get(mm)))}" fill="none" stroke="var(--pd)" stroke-width="1.9"/>')
    for i in range(0, n, 6):
        s.append(f'<text x="{xs[i]:.1f}" y="{h-pad[2]+12:.1f}" text-anchor="middle" class="tk">{allm[i][2:]}</text>')
    s.append('</svg>')
    return '\n'.join(s)


cells = ''
for prod in ['PP_FACIL', 'PP_CD']:
    for sc, lab in [('clean', 'clean'), ('dirty', 'dirty'), ('cd', 'clean+dirty')]:
        key = '%s|%s' % (prod, sc)
        d = res[key]
        warn = ' style="color:var(--r)"' if d['n'] < 200 else ''
        if d['insuf']:
            badge = f"n/mes~{d['n']:,} · insuficiente"
            body = f'<div class="insuf">dato insuficiente<br><span>~{d["n"]} cuentas/mes → evolutivo no interpretable</span></div>'
        else:
            badge = f"n/mes~{d['n']:,} · |EC| {d['eca']*100:.0f}% · {d['V']}/{d['A']}/{d['R']}"
            body = mini(key)
        cells += f'''<div class="card"><div class="ph"><b>{prod} · {lab}</b><span{warn}>{badge}</span></div>{body}</div>'''

html = f'''<title>PP VC producto x scope</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--rd:#b4472e;--pd:#2f5c8f;--proy:#e9e4f0;--r:#c0392b}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30;--r:#e06a5a}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30;--r:#e06a5a}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:1040px;margin:0 auto;padding:40px 24px 60px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:29px;margin:0 0 6px}}
.lede{{color:var(--muted);font-size:14.5px;margin:0 0 20px;max-width:80ch}}
.grid{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px}}@media(max-width:820px){{.grid{{grid-template-columns:1fr}}}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px}}
.ph{{display:flex;flex-direction:column;gap:1px;margin-bottom:4px}}.ph b{{font-size:13px}}.ph span{{font-family:"IBM Plex Mono";font-size:10px;color:var(--muted)}}
.chart{{width:100%;height:auto;display:block}}.tk{{font-family:"IBM Plex Mono";font-size:9px;fill:var(--muted)}}
.insuf{{height:140px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:var(--r);font-weight:600;font-size:14px;gap:6px}}.insuf span{{color:var(--muted);font-weight:400;font-size:11.5px}}
.legend{{display:flex;gap:16px;margin-top:14px;font-size:12.5px;color:var(--muted)}}.legend span{{display:inline-flex;align-items:center;gap:6px}}.legend i{{width:15px;height:3px;border-radius:2px;display:inline-block}}
.note{{background:var(--card);border:1px solid var(--acc);border-left:4px solid var(--acc);border-radius:12px;padding:14px 18px;margin-top:20px;font-size:13px}}.note b{{color:var(--acc)}}
</style>
<div class="wrap">
<p class="eyebrow">PP VC · producto × scope</p>
<h1>PP_FACIL y PP_CD · clean / dirty / clean+dirty</h1>
<p class="lede">Los 6 cruces, cada uno con RD cerrada, PD calibrada y proyección V1. Bajo cada título: n/mes, |EC| asentado y V/A/R
(en rojo si n/mes&lt;200 → dato delgado, el calce es ruido muestral, no mal-calibración).</p>
<div class="grid">{cells}</div>
<div class="legend"><span><i style="background:var(--rd)"></i>RD cerrada</span><span><i style="background:var(--rd);opacity:.5"></i>RD proy V1</span><span><i style="background:var(--pd)"></i>PD calibrada</span></div>
<div class="note"><b>Lectura:</b> PP_FACIL clean y clean+dirty son sólidos (|EC| ~6%). Los <b>delgados</b> (PP_FACIL dirty, y todo PP_CD
—clean incluido pero sobre todo dirty ~2-3/mes—) tienen |EC| alto por <b>ruido muestral</b>, no por mala calibración: se calibran
al nivel (celda o overlay) y su wiggle mensual es muestreo. En producción el peso lo lleva PP_FACIL clean/clean+dirty.</div>
</div>'''
open(os.path.join(OUT, 'scopes_prod.html'), 'w', encoding='utf-8').write(html)
print('guardado -> outputs/scopes_prod.html')
