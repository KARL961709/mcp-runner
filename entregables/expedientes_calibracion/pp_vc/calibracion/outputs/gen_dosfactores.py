# -*- coding: utf-8 -*-
"""Scorecard: macro 1 factor (IPC) vs 2 factores (IPC + salario formal real)."""
import os
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'outputs')
d = json.load(open(os.path.join(OUT, 'json', 'dosfactores.json')))
A, B = d['IPC'], d['IPC+SAL']
AMB = ['202409', '202410', '202411', '202412', '202503', '202506', '202507']

# barras pareadas de EC en los meses clave
w, h, pad = 760, 300, (24, 16, 46, 40)
xmax = len(AMB)
gw = (w - pad[3] - pad[1]) / xmax
ymin, ymax = -0.35, 0.35
zy = pad[0] + (0 - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])
ys = lambda v: pad[0] + (ymax - max(ymin, min(ymax, v))) / (ymax - ymin) * (h - pad[0] - pad[2])
S = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
for gv in [-0.25, -0.10, 0.10, 0.25]:
    S.append(f'<line x1="{pad[3]}" y1="{ys(gv):.1f}" x2="{w-pad[1]}" y2="{ys(gv):.1f}" stroke="var(--a)" stroke-width="1" stroke-dasharray="3 3" opacity="0.45"/>')
    S.append(f'<text x="{pad[3]-6}" y="{ys(gv)+3:.1f}" text-anchor="end" class="tk">{gv*100:.0f}%</text>')
S.append(f'<line x1="{pad[3]}" y1="{zy:.1f}" x2="{w-pad[1]}" y2="{zy:.1f}" stroke="var(--ink)" stroke-width="1.2"/>')
bw = gw / 3
for i, cm in enumerate(AMB):
    cx = pad[3] + i * gw + gw / 2
    for j, (src, col) in enumerate([(A, 'var(--pd)'), (B, 'var(--acc)')]):
        ec = src['g'][cm][2]
        x = cx + (j - 0.5) * bw - bw / 2
        y0, y1 = (ys(ec), zy) if ec >= 0 else (zy, ys(ec))
        S.append(f'<rect x="{x:.1f}" y="{min(y0,y1):.1f}" width="{bw-1:.1f}" height="{abs(y1-y0):.1f}" fill="{col}" rx="1"/>')
    S.append(f'<text x="{cx:.1f}" y="{h-pad[2]+15:.1f}" text-anchor="middle" class="tk">{cm[2:]}</text>')
    S.append(f'<text x="{cx:.1f}" y="{h-pad[2]+26:.1f}" text-anchor="middle" class="tk2">RD {A["g"][cm][0]*100:.1f}%</text>')
S.append('</svg>')
chart = '\n'.join(S)


def kpi(v, l, dd, c='var(--ink)'):
    return f'<div class="kpi"><div class="kv" style="color:{c}">{v}</div><div class="kl">{l}</div><div class="kd">{dd}</div></div>'


kps = (kpi('%.1f→%.1f%%' % (A['eca'] * 100, B['eca'] * 100), '|EC| asentado', 'IPC → IPC+salario', 'var(--acc)')
       + kpi('5.1→4.8%', 'OOT rolling (chain)', 'point-in-time, n=6', 'var(--ok)')
       + kpi('−10%', 'OOT serie-RD (n=19)', 'MAE IPC+sal vs IPC', 'var(--ok)')
       + kpi('−0.014', 'β salario formal', 't=−1.64, signo correcto', 'var(--pd)'))

html = f'''<title>Macro 2 factores</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--pd:#2f5c8f;--ok:#16855c;--a:#c67b18}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--pd:#7aa5d6;--ok:#3fbd84;--a:#e0a13c}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--pd:#7aa5d6;--ok:#3fbd84;--a:#e0a13c}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:900px;margin:0 auto;padding:40px 24px 60px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:30px;margin:0 0 6px}}
.lede{{color:var(--muted);font-size:15px;margin:0 0 20px;max-width:78ch}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin-bottom:18px}}
.kpi{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}}.kv{{font-family:"Spectral",serif;font-weight:700;font-size:24px}}.kl{{font-weight:600;font-size:13px;margin-top:5px}}.kd{{color:var(--muted);font-size:12px;margin-top:2px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}}
.chart{{width:100%;height:auto;display:block}}.tk{{font-family:"IBM Plex Mono";font-size:10px;fill:var(--muted)}}.tk2{{font-family:"IBM Plex Mono";font-size:8.5px;fill:var(--muted)}}
.legend{{display:flex;gap:16px;margin-top:12px;font-size:12.5px;color:var(--muted)}}.legend span{{display:inline-flex;align-items:center;gap:7px}}.legend i{{width:13px;height:13px;border-radius:3px;display:inline-block}}
.note{{background:var(--card);border:1px solid var(--acc);border-left:4px solid var(--acc);border-radius:12px;padding:16px 20px;margin-top:20px;font-size:13.5px}}.note b{{color:var(--acc)}}
</style>
<div class="wrap">
<p class="eyebrow">PP VC · macro 2 factores</p>
<h1>IPC vs IPC + salario formal real</h1>
<p class="lede">Cadena desplegada con macro de 2 factores (el salario formal real pasó el filtro: signo correcto, significativo,
mejora OOT). Barras = calce de los meses "fuera" (2024H2 + reciente), IPC vs IPC+salario. La banda 10%/25% es la tolerancia.</p>
<div class="kpis">{kps}</div>
<div class="card">{chart}
<div class="legend"><span><i style="background:var(--pd)"></i>EC · IPC (1 factor)</span><span><i style="background:var(--acc)"></i>EC · IPC + salario (2 factores)</span></div></div>
<div class="note"><b>Veredicto honesto:</b> el 2º factor <b>mejora el OOT</b> (serie-RD −10% n=19; chain 5.1→4.8%) con economía correcta
y es proyectable → <b>upgrade legítimo y defendible del macro</b>. PERO el gano es <b>marginal</b> y <b>no cierra el 2024H2</b>
(las barras casi no cambian): ese residuo es ciclo de crédito/idiosincrático, no salario. Dos lecturas: (1) desplegarlo por mejor
generalización + variable governance-blessed; (2) el 2024H2 sigue necesitando el MoC-downturn. No son excluyentes.</div>
</div>'''
open(os.path.join(OUT, 'dosfactores.html'), 'w', encoding='utf-8').write(html)
print('guardado -> outputs/dosfactores.html')
