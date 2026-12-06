# -*- coding: utf-8 -*-
"""Dos metricas de calce que se confunden: EC pooled (promedio-tiempo, ~0 por anclaje)
vs |EC| mensual (tracking). Por celda vs agregado -> el agregado DIVERSIFICA el ruido."""
import os
import json
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'outputs')
cel = json.load(open(os.path.join(OUT, 'json', 'per_celda_facil.json')))
pp = json.load(open(os.path.join(OUT, 'json', 'per_producto.json')))['PP_FACIL']
CELLS = [('DEP', 'NODO 1'), ('DEP', 'NODO 2'), ('DEP', 'NODO 3'), ('NO_DEP', 'NODO 1'), ('NO_DEP', 'NODO 2'), ('NO_DEP', 'NODO 3')]


def metrics(rd, pd_):
    ms = [m for m in rd if m <= '202505']
    ecp = abs(np.mean([pd_[m] for m in ms]) / np.mean([rd[m] for m in ms]) - 1)
    ecm = np.mean([abs(pd_[m] / rd[m] - 1) for m in ms])
    return ecp, ecm


bars = []
for ti, nd in CELLS:
    c = cel['%s|%s' % (ti, nd)]
    p, m = metrics(c['rd'], c['pd'])
    bars.append(('%s·N%s' % ('D' if ti == 'DEP' else 'ND', nd[-1]), p, m, int(c['malos_tot'])))
p, m = metrics(pp['rd'], pp['pd'])
bars.append(('AGREG', p, m, pp['malos']))

w, h, pad = 780, 340, (24, 16, 60, 44)
ymax = 0.25
n = len(bars)
gw = (w - pad[3] - pad[1]) / n
ys = lambda v: h - pad[2] - min(v, ymax) / ymax * (h - pad[0] - pad[2])
S = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
for t in [0, 0.05, 0.10, 0.15, 0.20, 0.25]:
    S.append(f'<line x1="{pad[3]}" y1="{ys(t):.1f}" x2="{w-pad[1]}" y2="{ys(t):.1f}" stroke="var(--grid)" stroke-width="1"/>')
    S.append(f'<text x="{pad[3]-6}" y="{ys(t)+3:.1f}" text-anchor="end" class="tk">{t*100:.0f}%</text>')
S.append(f'<line x1="{pad[3]}" y1="{ys(0.10):.1f}" x2="{w-pad[1]}" y2="{ys(0.10):.1f}" stroke="var(--a)" stroke-width="1" stroke-dasharray="4 3" opacity="0.6"/>')
bw = gw / 3
for i, (lab, p, m, ml) in enumerate(bars):
    cx = pad[3] + i * gw + gw / 2
    agg = lab == 'AGREG'
    S.append(f'<rect x="{cx-bw-1:.1f}" y="{ys(p):.1f}" width="{bw:.1f}" height="{h-pad[2]-ys(p):.1f}" fill="var(--pool)" rx="1"/>')
    S.append(f'<rect x="{cx+1:.1f}" y="{ys(m):.1f}" width="{bw:.1f}" height="{h-pad[2]-ys(m):.1f}" fill="{"var(--acc)" if agg else "var(--mon)"}" rx="1"/>')
    S.append(f'<text x="{cx+1+bw/2:.1f}" y="{ys(m)-4:.1f}" text-anchor="middle" class="vv">{m*100:.0f}</text>')
    S.append(f'<text x="{cx:.1f}" y="{h-pad[2]+15:.1f}" text-anchor="middle" class="tk" font-weight="{700 if agg else 400}">{lab}</text>')
    S.append(f'<text x="{cx:.1f}" y="{h-pad[2]+27:.1f}" text-anchor="middle" class="tk2">{ml} malos</text>')
S.append('</svg>')
chart = '\n'.join(S)

html = f'''<title>Dos metricas de calce</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--pool:#8fb0c9;--mon:#c8781a;--a:#c67b18}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--pool:#5f83a0;--mon:#e0a13c;--a:#e0a13c}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--pool:#5f83a0;--mon:#e0a13c;--a:#e0a13c}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.55}}
.wrap{{max-width:900px;margin:0 auto;padding:40px 24px 60px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:29px;margin:0 0 6px}}
.lede{{color:var(--muted);font-size:15px;margin:0 0 20px;max-width:78ch}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}}
.chart{{width:100%;height:auto;display:block}}
.tk{{font-family:"IBM Plex Mono";font-size:10px;fill:var(--muted)}}.tk2{{font-family:"IBM Plex Mono";font-size:8.5px;fill:var(--muted)}}.vv{{font-family:"IBM Plex Mono";font-size:9.5px;fill:var(--ink)}}
.legend{{display:flex;gap:18px;margin-top:12px;font-size:12.5px;color:var(--muted)}}.legend span{{display:inline-flex;align-items:center;gap:7px}}.legend i{{width:13px;height:13px;border-radius:3px;display:inline-block}}
.note{{background:var(--card);border:1px solid var(--acc);border-left:4px solid var(--acc);border-radius:12px;padding:16px 20px;margin-top:20px;font-size:13.5px}}.note b{{color:var(--acc)}}
</style>
<div class="wrap">
<p class="eyebrow">PP_FACIL · por qué "parece menos ajustado"</p>
<h1>Dos métricas de calce que se confunden</h1>
<p class="lede">La tabla de celdas mostraba EC≈0 (eso es el <b>promedio en el tiempo</b>, 0 por construcción del anclaje).
El evolutivo muestra el <b>|EC| mensual</b> (tracking mes a mes). Son cosas distintas. Aquí, por celda y agregado, las dos:</p>
<div class="card">{chart}
<div class="legend"><span><i style="background:var(--pool)"></i>|EC| pooled (promedio-tiempo)</span><span><i style="background:var(--mon)"></i>|EC| mensual (celda)</span><span><i style="background:var(--acc)"></i>|EC| mensual (agregado)</span><span style="color:var(--a)">- - banda 10%</span></div></div>
<div class="note"><b>El agregado NO está peor ajustado — está mejor.</b> El |EC| pooled (azul) es ~0 en todas las celdas: cada una
calza en su nivel de largo plazo. El |EC| mensual (naranja) es <b>alto por celda</b> (7–22%, peor en las DEP delgadas por
ruido muestral) pero <b>cae a 6.5% en el agregado</b> (verde): el ruido mes-a-mes de las celdas <b>se diversifica</b> al sumar.
Lo que viste como "menos ajustado" fue comparar el EC-promedio-tiempo de las celdas (≈0) con el |EC|-mensual del agregado
(6.5%). Comparadas en la MISMA métrica, el agregado gana. El 6.5% restante es el ciclo temporal común (2024H2, reciente),
no un problema de segmentación.</div>
</div>'''
open(os.path.join(OUT, 'dos_metricas.html'), 'w', encoding='utf-8').write(html)
print('guardado -> outputs/dos_metricas.html')
