# -*- coding: utf-8 -*-
"""Evolutivo AGREGADO de PP_FACIL (las 6 celdas combinadas), con proyeccion V1."""
import os
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'outputs')
d = json.load(open(os.path.join(OUT, 'json', 'per_producto.json')))['PP_FACIL']
rd, pdc, pdf, rp = d['rd'], d['pd'], d['pd_fwd'], d['rd_proy']
meses = sorted(rd.keys())
pmes = sorted(rp.keys())
allm = meses + pmes

sem = lambda e: 'V' if abs(e) <= .10 else ('A' if abs(e) <= .25 else 'R')
ecm = {m: pdc[m] / rd[m] - 1 for m in meses}
asent = [m for m in meses if m <= '202505']
ecs = [abs(ecm[m]) for m in asent]
vc = [sem(ecm[m]) for m in asent]
import statistics
eca = statistics.mean(ecs) * 100
V, A, Rr = vc.count('V'), vc.count('A'), vc.count('R')

w, h, pad = 860, 340, (20, 16, 44, 40)
ymin, ymax = 0.04, 0.12
yt = [0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11, 0.12]
n = len(allm)
xs = [pad[3] + i / (n - 1) * (w - pad[3] - pad[1]) for i in range(n)]
hw = (xs[1] - xs[0]) / 2
ys = lambda v: h - pad[2] - (v - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])
S = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
for t in yt:
    S.append(f'<line x1="{pad[3]}" y1="{ys(t):.1f}" x2="{w-pad[1]}" y2="{ys(t):.1f}" stroke="var(--grid)" stroke-width="1"/>')
    S.append(f'<text x="{pad[3]-6}" y="{ys(t)+3:.1f}" text-anchor="end" class="tk">{t*100:.0f}</text>')
pi = [i for i, m in enumerate(allm) if m in rp]
S.append(f'<rect x="{xs[pi[0]]-hw:.1f}" y="{pad[0]}" width="{w-pad[1]-(xs[pi[0]]-hw):.1f}" height="{h-pad[0]-pad[2]}" fill="var(--proy)"/>')
S.append(f'<text x="{(xs[pi[0]]+xs[-1])/2:.1f}" y="{pad[0]+12}" text-anchor="middle" class="tk" fill="var(--muted)">proyeccion V1 (6m)</text>')
ai = [i for i, m in enumerate(allm) if m <= '202505']
xd = (xs[ai[-1]] + xs[ai[-1] + 1]) / 2
S.append(f'<line x1="{xd:.1f}" y1="{pad[0]}" x2="{xd:.1f}" y2="{h-pad[2]}" stroke="var(--muted)" stroke-width="1" stroke-dasharray="2 3"/>')
S.append(f'<text x="{xd-4:.1f}" y="{h-pad[2]-6:.1f}" text-anchor="end" class="tk" fill="var(--muted)">|ancla LRA (fit)</text>')
ci = [i for i, m in enumerate(allm) if m in rd]


def path(idxs, get):
    return 'M ' + ' L '.join(f'{xs[i]:.1f} {ys(get(allm[i])):.1f}' for i in idxs if get(allm[i]) is not None)


S.append(f'<path d="{path(ci, lambda m: rd.get(m))}" fill="none" stroke="var(--rd)" stroke-width="2.4"/>')
S.append(f'<path d="{path([ci[-1]]+pi, lambda m: rd.get(m, rp.get(m)))}" fill="none" stroke="var(--rd)" stroke-width="2.2" stroke-dasharray="5 4"/>')
S.append(f'<path d="{path(list(range(n)), lambda m: pdc.get(m, pdf.get(m)))}" fill="none" stroke="var(--pd)" stroke-width="2.4"/>')
smap = {'V': 'var(--v)', 'A': 'var(--a)', 'R': 'var(--r)'}
for i, m in enumerate(allm):
    if m in rd:
        S.append(f'<circle cx="{xs[i]:.1f}" cy="{ys(pdc[m]):.1f}" r="3" fill="{smap[sem(ecm[m])]}"/>')
    else:
        S.append(f'<circle cx="{xs[i]:.1f}" cy="{ys(pdf[m]):.1f}" r="3" fill="var(--card)" stroke="var(--pd)" stroke-width="1.5"/>')
        S.append(f'<circle cx="{xs[i]:.1f}" cy="{ys(rp[m]):.1f}" r="2.4" fill="var(--card)" stroke="var(--rd)" stroke-width="1.4"/>')
for i in range(0, n, 3):
    S.append(f'<text x="{xs[i]:.1f}" y="{h-pad[2]+15:.1f}" text-anchor="middle" class="tk">{allm[i][2:]}</text>')
S.append(f'<text x="{pad[3]}" y="13" class="tk" fill="var(--muted)">RD y PD (%)</text>')
S.append('</svg>')
chart = '\n'.join(S)

kpis = [(f'{eca:.1f}%', '|EC| mensual asentado', 'media 202311-202505'),
        (f'{V}/{A}/{Rr}', 'semaforo V/A/R', 'de 19 meses asentados'),
        (f'{d["n"]:,}', 'cuentas · %d malos' % d['malos'], 'clean, ventana asentada'),
        ('0.37', 'Gini', 'discriminacion (AUC 0.69)')]
kp = ''.join(f'<div class="kpi"><div class="kv">{v}</div><div class="kl">{l}</div><div class="kd">{dd}</div></div>' for v, l, dd in kpis)

html = f'''<title>PP_FACIL agregado</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--rd:#b4472e;--pd:#2f5c8f;--v:#16855c;--a:#c67b18;--r:#c0392b;--proy:#e9e4f0}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--v:#3fbd84;--a:#e0a13c;--r:#e06a5a;--proy:#241f30}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--v:#3fbd84;--a:#e0a13c;--r:#e06a5a;--proy:#241f30}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:960px;margin:0 auto;padding:40px 24px 60px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:30px;margin:0 0 6px}}
.lede{{color:var(--muted);font-size:15px;margin:0 0 20px;max-width:78ch}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin-bottom:18px}}
.kpi{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}}
.kv{{font-family:"Spectral",serif;font-weight:700;font-size:26px;font-variant-numeric:tabular-nums}}.kl{{font-weight:600;font-size:13px;margin-top:5px}}.kd{{color:var(--muted);font-size:12px;margin-top:2px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}}
.chart{{width:100%;height:auto;display:block}}.tk{{font-family:"IBM Plex Mono";font-size:10px;fill:var(--muted)}}
.legend{{display:flex;flex-wrap:wrap;gap:16px;margin-top:12px;font-size:12.5px;color:var(--muted)}}.legend span{{display:inline-flex;align-items:center;gap:7px}}.legend i{{width:16px;height:3px;border-radius:2px;display:inline-block}}.legend i.d{{width:11px;height:11px;border-radius:50%}}
.note{{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:12px;padding:14px 18px;margin-top:20px;font-size:13.5px}}.note b{{color:var(--acc)}}
</style>
<div class="wrap">
<p class="eyebrow">PP VC · PP_FACIL agregado</p>
<h1>PP_FACIL — evolutivo agregado</h1>
<p class="lede">Las 6 celdas ti×nodo combinadas en una sola serie de PP_FACIL (no el pooled del reporte, que además mezcla PP_CD).
RD cerrada, PD calibrada y proyección V1. Puntos por semáforo de calce.</p>
<div class="kpis">{kp}</div>
<div class="card">{chart}
<div class="legend"><span><i style="background:var(--rd)"></i>RD cerrada</span><span><i style="background:var(--rd);opacity:.5"></i>RD proy V1</span><span><i style="background:var(--pd)"></i>PD calibrada</span><span><i class="d" style="background:var(--v)"></i>V</span><span><i class="d" style="background:var(--a)"></i>A</span></div></div>
<div class="note"><b>Lectura:</b> a nivel agregado PP_FACIL calza bien en la ventana asentada (|EC| {eca:.1f}%, {V}V/{A}A/{Rr}R de 19 meses).
Los ámbar son el 2024H2 (RD subió, sub-predicción) y el borde reciente; el 202506–07 cerrado queda por encima (conservador, TTC) y
la proyección V1 sube de vuelta hacia ~8-9%. La PD sigue el ciclo suave; el resto del wiggle mensual es varianza (no se persigue).</div>
</div>'''
open(os.path.join(OUT, 'facil_agregado.html'), 'w', encoding='utf-8').write(html)
print('|EC| asent=%.1f%%  V/A/R=%d/%d/%d  (PP_FACIL agregado)' % (eca, V, A, Rr))
print('guardado -> outputs/facil_agregado.html')
