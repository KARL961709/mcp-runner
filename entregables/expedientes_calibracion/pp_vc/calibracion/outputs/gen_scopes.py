# -*- coding: utf-8 -*-
"""Evolutivo mensual por SCOPE: clean / dirty / clean+dirty, con proyeccion V1."""
import os
import json
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'outputs')
D = json.load(open(os.path.join(OUT, 'json', 'scopes.json')))
R = D['res']
META = {'clean': ('Clean (flg_clean=1)', 'la cartera modelable — lo desplegado'),
        'dirty': ('Dirty (flg_clean=0)', 'gatillo de filtro; delgada (~112/mes) y ruidosa → overlay de nivel'),
        'cd': ('Clean + Dirty (scope calibrable)', 'la union; ~clean porque dirty es 2.7% del volumen')}


def chart(key):
    d = R[key]
    rd, pdc, pdf, rp = d['rd'], d['pd'], d['pd_fwd'], d['rd_proy']
    meses = sorted(rd.keys())
    pmes = sorted(rp.keys())
    allm = sorted(set(list(pdc.keys()) + pmes))
    vals = list(rd.values()) + list(pdc.values()) + list(rp.values()) + list(pdf.values())
    ymax = max(vals) * 1.18
    ymin = 0.0
    w, h, pad = 840, 210, (22, 14, 30, 40)
    n = len(allm)
    xs = [pad[3] + i / (n - 1) * (w - pad[3] - pad[1]) for i in range(n)]
    hw = (xs[1] - xs[0]) / 2
    ys = lambda v: h - pad[2] - (v - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    for k in range(5):
        t = ymin + (ymax - ymin) * k / 4
        s.append(f'<line x1="{pad[3]}" y1="{ys(t):.1f}" x2="{w-pad[1]}" y2="{ys(t):.1f}" stroke="var(--grid)" stroke-width="1"/>')
        s.append(f'<text x="{pad[3]-5}" y="{ys(t)+3:.1f}" text-anchor="end" class="tk">{t*100:.0f}</text>')
    pi = [i for i, m in enumerate(allm) if m in rp]
    if pi:
        s.append(f'<rect x="{xs[pi[0]]-hw:.1f}" y="{pad[0]}" width="{w-pad[1]-(xs[pi[0]]-hw):.1f}" height="{h-pad[0]-pad[2]}" fill="var(--proy)"/>')
        s.append(f'<text x="{(xs[pi[0]]+xs[-1])/2:.1f}" y="{pad[0]+11}" text-anchor="middle" class="tk" fill="var(--muted)">proyeccion V1</text>')
    ci = [i for i, m in enumerate(allm) if m in rd]

    def path(idxs, get):
        pts = [f'{xs[i]:.1f} {ys(get(allm[i])):.1f}' for i in idxs if get(allm[i]) is not None]
        return 'M ' + ' L '.join(pts) if len(pts) > 1 else ''
    s.append(f'<path d="{path(ci, lambda m: rd.get(m))}" fill="none" stroke="var(--rd)" stroke-width="2.2"/>')
    if pi:
        s.append(f'<path d="{path([ci[-1]]+pi, lambda m: rd.get(m, rp.get(m)))}" fill="none" stroke="var(--rd)" stroke-width="2" stroke-dasharray="5 4"/>')
    s.append(f'<path d="{path(list(range(n)), lambda m: pdc.get(m, pdf.get(m)))}" fill="none" stroke="var(--pd)" stroke-width="2.2"/>')
    for i in range(0, n, 3):
        s.append(f'<text x="{xs[i]:.1f}" y="{h-pad[2]+13:.1f}" text-anchor="middle" class="tk">{allm[i][2:]}</text>')
    s.append('</svg>')
    return '\n'.join(s)


panels = ''
for k in ['clean', 'dirty', 'cd']:
    d = R[k]
    t, sub = META[k]
    panels += f'''<section>
  <div class="hd"><h2>{t}</h2><div class="badge">n/mes ~{d['n']:,} · |EC| {d['eca']*100:.1f}% · {d['V']}V/{d['A']}A/{d['R']}R</div></div>
  <p class="sub">{sub}</p>
  <div class="card">{chart(k)}
  <div class="legend"><span><i style="background:var(--rd)"></i>RD cerrada</span><span><i style="background:var(--rd);opacity:.5"></i>RD proy V1</span><span><i style="background:var(--pd)"></i>PD calibrada</span></div></div>
</section>'''

html = f'''<title>PP VC scopes</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--rd:#b4472e;--pd:#2f5c8f;--proy:#e9e4f0}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:940px;margin:0 auto;padding:40px 24px 60px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:30px;margin:0 0 6px}}
.lede{{color:var(--muted);font-size:15px;margin:0 0 8px;max-width:80ch}}
section{{margin-top:26px}}
.hd{{display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap}}
h2{{font-family:"Spectral",serif;font-weight:600;font-size:20px;margin:0}}
.badge{{font-family:"IBM Plex Mono";font-size:11.5px;color:var(--muted)}}
.sub{{color:var(--muted);font-size:12.5px;margin:2px 0 10px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}}
.chart{{width:100%;height:auto;display:block}}.tk{{font-family:"IBM Plex Mono";font-size:9.5px;fill:var(--muted)}}
.legend{{display:flex;gap:16px;margin-top:8px;font-size:12px;color:var(--muted)}}.legend span{{display:inline-flex;align-items:center;gap:6px}}.legend i{{width:15px;height:3px;border-radius:2px;display:inline-block}}
.note{{background:var(--card);border:1px solid var(--acc);border-left:4px solid var(--acc);border-radius:12px;padding:14px 18px;margin-top:22px;font-size:13.5px}}.note b{{color:var(--acc)}}
</style>
<div class="wrap">
<p class="eyebrow">PP VC · evolutivo por scope</p>
<h1>Clean · Dirty · Clean+Dirty</h1>
<p class="lede">El evolutivo que veníamos mirando era <b>clean</b>. Aquí los tres scopes, cada uno con RD cerrada, PD calibrada y proyección V1.
Dirty = flg_clean=0 (gatilla un filtro honesto: atraso/refin/castigo en origen); clean+dirty = scope calibrable (excluye el 99 scope-out).</p>
{panels}
<div class="note"><b>Lectura:</b> <b>clean</b> es lo desplegado (RD ~7.4%, calza bien). <b>Dirty</b> tiene RD ~1.7× (12.3%) y es
<b>delgada y ruidosa</b> (~112/mes → |EC| 27.9% es muestreo, como PP_CD): se calibra con overlay de nivel, no por celda.
<b>Clean+Dirty ≈ clean</b> (dirty es 2.7% del volumen) — RD sube solo a 7.5% y el calce queda 6.7%. En producción se reporta el
scope que pida el uso (provisión = clean+dirty; modelo = clean).</div>
</div>'''
open(os.path.join(OUT, 'scopes.html'), 'w', encoding='utf-8').write(html)
print('guardado -> outputs/scopes.html')
