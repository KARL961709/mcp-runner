# -*- coding: utf-8 -*-
"""Evolutivo POR CELDA de PP_FACIL (ti x nodo, 6 celdas): RD vs PD mensual + proy V1
+ badge de data (malos/mes). Responde: aguanta cada celda a nivel mensual? hay data?"""
import os
import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import calibradores as C  # noqa: E402

DATA, OUT = os.path.join(ROOT, 'data'), os.path.join(ROOT, 'outputs')
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
COVID = set(f'2020{m:02d}' for m in range(1, 13))
RHO, LAM = 0.0332, 1.0
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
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

fw = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.sub_producto == 'PP_FACIL') & (df.codmes >= '202311') & (df.codmes <= '202505')].copy()
fw['p'] = fw['pd_raw'].astype(float)
f, ap = C.CALIBS['beta']
par = f(fw['p'].values, fw['y'].values)
fw['ak'] = fw.tipo_ingreso + '|' + fw.nodo
fw['zc'] = Phinv(clp(ap(fw['p'].values, par)))
fw['dt'] = dt.reindex(fw.codmes).values
lra = {k: float(g.y.mean()) for k, g in fw.groupby('ak')}
dd = {}
for k, g in fw.groupby('ak'):
    z, ft = g.zc.values, g.dt.values
    dd[k] = brentq(lambda x: Phi((z + x + LAM * ft) / np.sqrt(1 - RHO)).mean() - lra[k], -8, 8)


def pit_of(sub):
    zc = Phinv(clp(ap(sub['pd_raw'].astype(float).values, par)))
    dl = (sub.tipo_ingreso + '|' + sub.nodo).map(dd).fillna(0).values
    return Phi((zc + dl + LAM * dt.reindex(sub.codmes).values) / np.sqrt(1 - RHO))


clsd = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.sub_producto == 'PP_FACIL') & (df.codmes >= '202311') & (df.codmes <= '202507')].copy()
clsd['pit'] = pit_of(clsd)
fwd = df[(df.flg_clean == 1) & df.pd_raw.notna() & (df.sub_producto == 'PP_FACIL') & (df.codmes >= '202508') & (df.codmes <= '202601')].copy()
fwd['pit'] = pit_of(fwd)


def v1_cell(ti, nd):
    d = df[(df.flg_clean == 1) & df.pd_raw.notna() & (df.sub_producto == 'PP_FACIL') & (df.tipo_ingreso == ti) & (df.nodo == nd)].copy()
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
        h = min((2026 * 12 + 7) - (cm // 100 * 12 + cm % 100), 11)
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
        out[str(cm)] = rb * float(np.percentile(hd, (1 - rng) * 100))
    return out


CELLS = [('DEP', 'NODO 1'), ('DEP', 'NODO 2'), ('DEP', 'NODO 3'), ('NO_DEP', 'NODO 1'), ('NO_DEP', 'NODO 2'), ('NO_DEP', 'NODO 3')]
res = {}
for ti, nd in CELLS:
    cc = clsd[(clsd.tipo_ingreso == ti) & (clsd.nodo == nd)]
    ff = fwd[(fwd.tipo_ingreso == ti) & (fwd.nodo == nd)]
    rd = cc.groupby('codmes')['y'].mean()
    pdc = cc.groupby('codmes')['pit'].mean()
    pdf = ff.groupby('codmes')['pit'].mean()
    mpm = cc[cc.codmes <= '202505'].groupby('codmes')['y'].sum()
    key = '%s|%s' % (ti, nd)
    res[key] = {'rd': {k: float(v) for k, v in rd.items()}, 'pd': {k: float(v) for k, v in pdc.items()},
                'pd_fwd': {k: float(v) for k, v in pdf.items()}, 'rd_proy': v1_cell(ti, nd),
                'malos_mes_med': float(mpm.median()), 'malos_mes_min': float(mpm.min()), 'malos_tot': int(mpm.sum())}
    print('%-7s %-7s malos/mes med=%.0f min=%.0f tot=%d' % (ti, nd, mpm.median(), mpm.min(), mpm.sum()))
json.dump(res, open(os.path.join(OUT, 'json', 'per_celda_facil.json'), 'w'), indent=2)


# ---------------- render 6 paneles ----------------
def mini(key, lab):
    d = res[key]
    rd, pdc, pdf, rp = d['rd'], d['pd'], d['pd_fwd'], d['rd_proy']
    meses = sorted(rd.keys())
    pmes = sorted(rp.keys())
    allm = meses + pmes
    vals = list(rd.values()) + list(pdc.values()) + list(rp.values())
    ymax = max(vals) * 1.25
    ymin = 0.0
    w, h, pad = 300, 190, (26, 12, 30, 34)
    n = len(allm)
    xs = [pad[3] + i / (n - 1) * (w - pad[3] - pad[1]) for i in range(n)]
    hw = (xs[1] - xs[0]) / 2
    ys = lambda v: h - pad[2] - (v - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    for k in range(4):
        t = ymin + (ymax - ymin) * k / 3
        s.append(f'<line x1="{pad[3]}" y1="{ys(t):.1f}" x2="{w-pad[1]}" y2="{ys(t):.1f}" stroke="var(--grid)" stroke-width="1"/>')
        s.append(f'<text x="{pad[3]-5}" y="{ys(t)+3:.1f}" text-anchor="end" class="tk">{t*100:.0f}</text>')
    pi = [i for i, m in enumerate(allm) if m in rp]
    if pi:
        s.append(f'<rect x="{xs[pi[0]]-hw:.1f}" y="{pad[0]}" width="{w-pad[1]-(xs[pi[0]]-hw):.1f}" height="{h-pad[0]-pad[2]}" fill="var(--proy)"/>')
    ci = [i for i, m in enumerate(allm) if m in rd]

    def path(idxs, get):
        pts = [f'{xs[i]:.1f} {ys(get(allm[i])):.1f}' for i in idxs if get(allm[i]) is not None]
        return 'M ' + ' L '.join(pts)
    s.append(f'<path d="{path(ci, lambda m: rd.get(m))}" fill="none" stroke="var(--rd)" stroke-width="2"/>')
    if pi:
        s.append(f'<path d="{path([ci[-1]]+pi, lambda m: rd.get(m, rp.get(m)))}" fill="none" stroke="var(--rd)" stroke-width="1.8" stroke-dasharray="4 3"/>')
    s.append(f'<path d="{path(list(range(n)), lambda m: pdc.get(m, pdf.get(m)))}" fill="none" stroke="var(--pd)" stroke-width="2"/>')
    for i in range(0, n, 6):
        s.append(f'<text x="{xs[i]:.1f}" y="{h-pad[2]+13:.1f}" text-anchor="middle" class="tk">{allm[i][2:]}</text>')
    s.append(f'<text x="{pad[3]}" y="12" class="hd">{lab}</text>')
    s.append(f'<text x="{pad[3]}" y="23" class="sub2">{d["malos_tot"]} malos · {d["malos_mes_med"]:.0f}/mes (min {d["malos_mes_min"]:.0f})</text>')
    s.append('</svg>')
    return '\n'.join(s)


panels = ''.join(f'<div class="card">{mini("%s|%s" % (ti, nd), "%s · %s" % ("DEP" if ti == "DEP" else "NO_DEP", nd))}</div>' for ti, nd in CELLS)
html = f'''<title>PP_FACIL evolutivo por celda</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--rd:#b4472e;--pd:#2f5c8f;--proy:#e9e4f0}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:1000px;margin:0 auto;padding:40px 24px 60px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:30px;margin:0 0 6px}}
.lede{{color:var(--muted);font-size:15px;margin:0 0 22px;max-width:78ch}}
.grid{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px}}@media(max-width:760px){{.grid{{grid-template-columns:1fr}}}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px}}
.chart{{width:100%;height:auto;display:block}}
.tk{{font-family:"IBM Plex Mono";font-size:9px;fill:var(--muted)}}.hd{{font-family:"IBM Plex Sans";font-size:12px;font-weight:600;fill:var(--ink)}}.sub2{{font-family:"IBM Plex Mono";font-size:9px;fill:var(--muted)}}
.legend{{display:flex;gap:16px;margin:14px 0 0;font-size:12.5px;color:var(--muted)}}.legend span{{display:inline-flex;align-items:center;gap:7px}}.legend i{{width:16px;height:3px;border-radius:2px;display:inline-block}}
.note{{background:var(--card);border:1px solid var(--acc);border-left:4px solid var(--acc);border-radius:12px;padding:14px 18px;margin-top:20px;font-size:13.5px}}.note b{{color:var(--acc)}}
</style>
<div class="wrap">
<p class="eyebrow">PP_FACIL · ti × nodo · evolutivo por celda</p>
<h1>Las 6 celdas en el tiempo — ¿aguantan?</h1>
<p class="lede">Es la segmentación desplegada (ti×nodo). Cada panel: RD cerrada (roja), PD calibrada (azul) y proyección V1 (franja).
Bajo cada título, la data de la celda: malos totales y malos/mes (mediana y mínimo). RD (rojo) · PD (azul).</p>
<div class="grid">{panels}</div>
<div class="legend"><span><i style="background:var(--rd)"></i>RD cerrada</span><span><i style="background:var(--rd);opacity:.5"></i>RD proy V1</span><span><i style="background:var(--pd)"></i>PD calibrada</span></div>
<div class="note"><b>Data suficiente:</b> las 6 celdas tienen 309–2333 malos (15–110/mes), muy por encima del piso de ~30 para calibrar.
Las NO_DEP (más volumen) son suaves; las DEP (menos) oscilan algo más pero siguen estables — ninguna es como PP_CD (~12/mes).
La PD (azul) sigue el nivel de cada celda y se mueve poco con el macro; la RD wiggle es varianza mensual. Suficiente y adecuada para ti×nodo.</div>
</div>'''
open(os.path.join(OUT, 'per_celda_facil.html'), 'w', encoding='utf-8').write(html)
print("guardado -> outputs/per_celda_facil.html")
