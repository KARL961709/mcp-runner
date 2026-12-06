# -*- coding: utf-8 -*-
"""Compara el anclaje de PP_FACIL: por NODO vs por DEP/NO_DEP vs ti x nodo (actual).
Recomputa el calce de las 6 celdas finas bajo cada estrategia y lo grafica."""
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
i3 = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl'].rolling(3, min_periods=1).mean()
rdm = df[(df.flg_clean == 1) & df.y.notna()].groupby('codmes')['y'].mean()
rh = rdm[(rdm.index >= '201901') & (rdm.index <= '202505') & ~rdm.index.isin(COVID)]
mu = float(i3.loc[(i3.index >= '202311') & (i3.index <= '202505')].mean())
draw = beta * (i3 - mu)
lo, hi = np.nanpercentile(draw.reindex(rh.index).values, [5, 95])
dt = draw.clip(lo, hi)

fa = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.sub_producto == 'PP_FACIL') &
        (df.codmes >= '202311') & (df.codmes <= '202505')].copy()
fa['p'] = fa['pd_raw'].astype(float)
f, ap = C.CALIBS['beta']
par = f(fa['p'].values, fa['y'].values)
fa['zc'] = Phinv(clp(ap(fa['p'].values, par)))
fa['dt'] = dt.reindex(fa.codmes).values
ORDER = [('DEP', 'NODO 1'), ('DEP', 'NODO 2'), ('DEP', 'NODO 3'), ('NO_DEP', 'NODO 1'), ('NO_DEP', 'NODO 2'), ('NO_DEP', 'NODO 3')]


def run(name):
    if name == 'NODO':
        fa['ak'] = fa.nodo
    elif name == 'TI':
        fa['ak'] = fa.tipo_ingreso
    else:
        fa['ak'] = fa.tipo_ingreso + '|' + fa.nodo
    lra = {k: float(g.y.mean()) for k, g in fa.groupby('ak')}
    dd = {}
    for k, g in fa.groupby('ak'):
        z, ft = g.zc.values, g.dt.values
        try:
            dd[k] = brentq(lambda x: Phi((z + x + LAM * ft) / np.sqrt(1 - RHO)).mean() - lra[k], -8, 8)
        except Exception:
            dd[k] = 0.0
    fa['pit'] = Phi((fa.zc.values + fa.ak.map(dd).values + LAM * fa.dt.values) / np.sqrt(1 - RHO))
    fine = fa.groupby(['tipo_ingreso', 'nodo']).apply(lambda g: pd.Series({'malos': int(g.y.sum()), 'rd': g.y.mean(), 'pit': g.pit.mean()}), include_groups=False)
    fine['ec'] = fine.pit / fine.rd - 1
    cells = [{'lab': '%s·N%s' % ('D' if ti == 'DEP' else 'ND', nd[-1]), 'ec': float(fine.loc[(ti, nd), 'ec']),
              'malos': int(fine.loc[(ti, nd), 'malos'])} for ti, nd in ORDER]
    wm = float((fine.ec.abs() * fine.malos).sum() / fine.malos.sum())
    anti = int((fine.ec < -0.10).sum())
    return {'cells': cells, 'wm': wm, 'anti': anti, 'na': len(dd)}


R = {n: run(n) for n in ['NODO', 'TI', 'FULL']}
for n in R:
    print(n, 'wm=%.1f%% anti=%d na=%d' % (R[n]['wm'] * 100, R[n]['anti'], R[n]['na']))


def panel(name, lab):
    d = R[name]
    w, h, pad = 300, 250, (34, 14, 18, 54)
    xlim = 1.15
    n = len(d['cells'])
    bh = (h - pad[0] - pad[2]) / n
    zx = pad[3] + (0 - (-xlim)) / (2 * xlim) * (w - pad[3] - pad[1])
    xx = lambda v: pad[3] + (max(-xlim, min(xlim, v)) - (-xlim)) / (2 * xlim) * (w - pad[3] - pad[1])
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    for gv in [-0.10, 0.10]:
        s.append(f'<line x1="{xx(gv):.1f}" y1="{pad[0]}" x2="{xx(gv):.1f}" y2="{h-pad[2]}" stroke="var(--a)" stroke-width="1" stroke-dasharray="3 3" opacity="0.55"/>')
    s.append(f'<line x1="{zx:.1f}" y1="{pad[0]}" x2="{zx:.1f}" y2="{h-pad[2]}" stroke="var(--ink)" stroke-width="1.2"/>')
    for i, c in enumerate(d['cells']):
        y = pad[0] + i * bh + 2
        anti = c['ec'] < -0.10
        col = 'var(--r)' if anti else ('var(--ok)' if abs(c['ec']) <= 0.10 else 'var(--a)')
        x0, x1 = (xx(0), xx(c['ec'])) if c['ec'] >= 0 else (xx(c['ec']), xx(0))
        s.append(f'<rect x="{x0:.1f}" y="{y:.1f}" width="{max(1,x1-x0):.1f}" height="{bh-5:.1f}" fill="{col}" rx="1"/>')
        s.append(f'<text x="{pad[3]-6}" y="{y+bh/2:.1f}" text-anchor="end" class="lb">{c["lab"]}</text>')
        tx = x1 + 3 if c['ec'] >= 0 else x0 - 3
        an = 'start' if c['ec'] >= 0 else 'end'
        s.append(f'<text x="{tx:.1f}" y="{y+bh/2:.1f}" text-anchor="{an}" class="vv" fill="var(--ink)">{c["ec"]*100:+.0f}%</text>')
    tcol = 'var(--ok)' if d['anti'] == 0 else 'var(--r)'
    s.append(f'<text x="{pad[3]}" y="14" class="hd">{lab}</text>')
    s.append(f'<text x="{pad[3]}" y="27" class="sub2">|EC| {d["wm"]*100:.1f}%  ·  <tspan fill="{tcol}">{d["anti"]} anti-cons</tspan></text>')
    s.append('</svg>')
    return '\n'.join(s)


html = f'''<title>PP_FACIL: nodo vs dep/no_dep</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--ok:#16855c;--a:#c67b18;--r:#c0392b}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--ok:#3fbd84;--a:#e0a13c;--r:#e06a5a}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--ok:#3fbd84;--a:#e0a13c;--r:#e06a5a}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:1000px;margin:0 auto;padding:40px 24px 60px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:30px;margin:0 0 6px}}
.lede{{color:var(--muted);font-size:15px;margin:0 0 24px;max-width:76ch}}
.grid{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:16px}}@media(max-width:760px){{.grid{{grid-template-columns:1fr}}}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}}
.chart{{width:100%;height:auto;display:block}}
.lb{{font-family:"IBM Plex Mono";font-size:10.5px;fill:var(--muted)}}.vv{{font-family:"IBM Plex Mono";font-size:10px}}
.hd{{font-family:"IBM Plex Sans";font-size:13px;font-weight:600;fill:var(--ink)}}.sub2{{font-family:"IBM Plex Mono";font-size:10.5px;fill:var(--muted)}}
.verdict{{background:var(--card);border:1px solid var(--ok);border-left:4px solid var(--ok);border-radius:12px;padding:16px 20px;margin-top:22px;font-size:13.5px}}
.verdict b{{color:var(--ok)}}
</style>
<div class="wrap">
<p class="eyebrow">PP_FACIL · anclaje</p>
<h1>Por nodo vs por DEP/NO_DEP vs los dos</h1>
<p class="lede">Sí lo probé. Calce de las 6 celdas finas de PP_FACIL bajo cada estrategia de anclaje (misma cadena y calibrador beta;
solo cambia cómo se agrupan las anclas). Verde = calza (|EC|≤10%), <b style="color:var(--r)">rojo = anti-conservador</b> (PD por debajo de la RD).</p>
<div class="grid">
  <div class="card">{panel('NODO', 'por NODO (3 anclas)')}</div>
  <div class="card">{panel('TI', 'por DEP/NO_DEP (2 anclas)')}</div>
  <div class="card">{panel('FULL', 'ti × nodo — actual (6 anclas)')}</div>
</div>
<div class="verdict"><b>Para PP_FACIL gana ti×nodo (los dos ejes).</b> Por nodo solo deja NO_DEP·N1 en <b style="color:var(--r)">−13% anti-conservador</b>
(agrupa el DEP menos riesgoso con el NO_DEP más riesgoso). Por DEP/NO_DEP deja DEP·N3 en −19%. Ambos ejes son informativos
y hay datos de sobra (309–2333 malos/celda) → se necesitan los dos. (Al revés que en PP_CD, donde nodo bastaba por ser delgado).
El anclaje NO arregla los meses ámbar: eso es temporal, no de segmentación.</div>
</div>'''
open(os.path.join(OUT, 'estrategia_ppfacil.html'), 'w', encoding='utf-8').write(html)
print("guardado -> outputs/estrategia_ppfacil.html")
