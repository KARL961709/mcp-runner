# -*- coding: utf-8 -*-
"""Evolutivo POR PRODUCTO (PP_FACIL y PP_CD por separado), con proyeccion V1.
El pooled esta dominado por PP_FACIL (~90%); PP_CD es delgado y ruidoso."""
import os
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'outputs')
R = json.load(open(os.path.join(OUT, 'json', 'per_producto.json')))
GINI = {'PP_FACIL': 0.371, 'PP_CD': 0.310}
MOC = {'PP_FACIL': '7–11%', 'PP_CD': '15–27%'}
YR = {'PP_FACIL': (0.03, 0.12), 'PP_CD': (0.0, 0.10)}


def chart(sp):
    d = R[sp]
    rd, pd_c, pd_f, rp = d['rd'], d['pd'], d['pd_fwd'], d['rd_proy']
    meses = sorted(rd.keys())
    pmes = sorted(rp.keys())
    allm = meses + pmes
    w, h, pad = 900, 300, (20, 16, 42, 40)
    ymin, ymax = YR[sp]
    n = len(allm)
    xs = [pad[3] + i / (n - 1) * (w - pad[3] - pad[1]) for i in range(n)]
    hw = (xs[1] - xs[0]) / 2
    ys = lambda v: h - pad[2] - (v - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])
    yt = [ymin + (ymax - ymin) * k / 5 for k in range(6)]
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    for t in yt:
        s.append(f'<line x1="{pad[3]}" y1="{ys(t):.1f}" x2="{w-pad[1]}" y2="{ys(t):.1f}" stroke="var(--grid)" stroke-width="1"/>')
        s.append(f'<text x="{pad[3]-6}" y="{ys(t)+3:.1f}" text-anchor="end" class="tk">{t*100:.0f}</text>')
    pi = [i for i, m in enumerate(allm) if m in rp]
    if pi:
        s.append(f'<rect x="{xs[pi[0]]-hw:.1f}" y="{pad[0]}" width="{w-pad[1]-(xs[pi[0]]-hw):.1f}" height="{h-pad[0]-pad[2]}" fill="var(--proy)"/>')
        s.append(f'<text x="{(xs[pi[0]]+xs[-1])/2:.1f}" y="{pad[0]+11}" text-anchor="middle" class="tk" fill="var(--muted)">proyeccion V1</text>')
    ci = [i for i, m in enumerate(allm) if m in rd]

    def path(idxs, get):
        pts = [f'{xs[i]:.1f} {ys(get(allm[i])):.1f}' for i in idxs if get(allm[i]) is not None]
        return 'M ' + ' L '.join(pts)
    s.append(f'<path d="{path(ci, lambda m: rd.get(m))}" fill="none" stroke="var(--rd)" stroke-width="2.4"/>')
    s.append(f'<path d="{path([ci[-1]]+pi, lambda m: rd.get(m, rp.get(m)))}" fill="none" stroke="var(--rd)" stroke-width="2.1" stroke-dasharray="5 4"/>')
    s.append(f'<path d="{path(list(range(n)), lambda m: pd_c.get(m, pd_f.get(m)))}" fill="none" stroke="var(--pd)" stroke-width="2.4"/>')
    for i in ci:
        s.append(f'<circle cx="{xs[i]:.1f}" cy="{ys(rd[allm[i]]):.1f}" r="2" fill="var(--rd)"/>')
    for i in pi:
        s.append(f'<circle cx="{xs[i]:.1f}" cy="{ys(rp[allm[i]]):.1f}" r="2.4" fill="var(--card)" stroke="var(--rd)" stroke-width="1.4"/>')
    for i in range(0, n, 3):
        s.append(f'<text x="{xs[i]:.1f}" y="{h-pad[2]+14:.1f}" text-anchor="middle" class="tk">{allm[i][2:]}</text>')
    s.append('</svg>')
    return '\n'.join(s)


def stat(sp):
    d = R[sp]
    ec = None
    # |EC| asentado ya impreso; recomputo simple desde rd/pd
    import statistics
    ecs = [abs(d['pd'][m] / d['rd'][m] - 1) for m in d['rd'] if m <= '202505']
    ecm = statistics.mean(ecs) * 100
    return (f'<div class="stat"><b>{d["calib"]}</b><span>calibrador</span></div>'
            f'<div class="stat"><b>{d["n"]:,}</b><span>cuentas · {d["malos"]} malos</span></div>'
            f'<div class="stat"><b>{GINI[sp]:.2f}</b><span>Gini (discriminación)</span></div>'
            f'<div class="stat"><b>{ecm:.0f}%</b><span>|EC| mensual asentado</span></div>'
            f'<div class="stat"><b>{MOC[sp]}</b><span>MoC total</span></div>')


html = f'''<title>PP VC por producto</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--rd:#b4472e;--pd:#2f5c8f;--proy:#e9e4f0}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:1000px;margin:0 auto;padding:40px 24px 64px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:31px;margin:0 0 6px}}
.lede{{color:var(--muted);font-size:15px;margin:0 0 26px;max-width:76ch}}
h2{{font-family:"Spectral",serif;font-weight:600;font-size:21px;margin:26px 0 2px}}
.sub{{color:var(--muted);font-size:13px;margin:0 0 12px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}}
.chart{{width:100%;height:auto;display:block}}.tk{{font-family:"IBM Plex Mono";font-size:10px;fill:var(--muted)}}
.legend{{display:flex;flex-wrap:wrap;gap:16px;margin-top:10px;font-size:12.5px;color:var(--muted)}}
.legend span{{display:inline-flex;align-items:center;gap:7px}}.legend i{{width:16px;height:3px;border-radius:2px;display:inline-block}}
.strip{{display:flex;gap:10px;margin:10px 0 4px;flex-wrap:wrap}}
.stat{{flex:1;min-width:120px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px}}
.stat b{{font-family:"Spectral";font-size:19px;display:block}}.stat span{{color:var(--muted);font-size:11.5px}}
.note{{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:12px;padding:14px 18px;margin-top:22px;font-size:13.5px}}
.note b{{color:var(--acc)}}
</style>
<div class="wrap">
<p class="eyebrow">PP VC · por producto</p>
<h1>PP_FACIL vs PP_CD — cada uno por separado</h1>
<p class="lede">El evolutivo pooled está dominado por <b>PP_FACIL (~90% del libro)</b>. Aquí cada producto con su propia
RD cerrada, PD desplegada y proyección V1. PP_CD es delgado (254 malos) → su RD mensual es ruidosa; su calce
mensual alto (28.7%) es sobre todo varianza muestral, por eso lleva el MoC grande.</p>

<h2>PP_FACIL</h2>
<p class="sub">calibrador beta · 68.865 cuentas · Gini 0.37 · el libro grande y estable</p>
<div class="strip">{stat('PP_FACIL')}</div>
<div class="card">{chart('PP_FACIL')}
<div class="legend"><span><i style="background:var(--rd)"></i>RD cerrada</span><span><i style="background:var(--rd);opacity:.5"></i>RD proy V1</span><span><i style="background:var(--pd)"></i>PD calibrada</span></div></div>

<h2>PP_CD</h2>
<p class="sub">calibrador isotónica · 7.686 cuentas · Gini 0.31 · delgado y ruidoso</p>
<div class="strip">{stat('PP_CD')}</div>
<div class="card">{chart('PP_CD')}
<div class="legend"><span><i style="background:var(--rd)"></i>RD cerrada</span><span><i style="background:var(--rd);opacity:.5"></i>RD proy V1</span><span><i style="background:var(--pd)"></i>PD calibrada</span></div></div>

<div class="note"><b>Lectura:</b> PP_FACIL calza bien (|EC| 6.5%, la RD mensual es estable con 5.539 malos). PP_CD oscila fuerte
porque cada mes tiene ~12 malos → la RD salta por muestreo, no por mala calibración (a nivel de celda pooled quedó en EC≈0).
Esa incertidumbre es la que captura el MoC_B de PP_CD (15–27%). No se arregla calibrando distinto — es dato delgado;
la vía real sería más volumen o un score con más Gini.</div>
</div>'''
open(os.path.join(OUT, 'per_producto.html'), 'w', encoding='utf-8').write(html)
print("guardado -> outputs/per_producto.html")
