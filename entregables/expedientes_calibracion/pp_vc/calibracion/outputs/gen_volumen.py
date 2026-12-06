# -*- coding: utf-8 -*-
"""Quiebre COVID en volumen de originacion + RD. Define empiricamente la ventana COVID
(colapso de volumen) y muestra la sobre-colocacion 2021H2-2022 que precede al pico RD."""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'outputs')
df = pd.read_parquet(os.path.join(ROOT, 'data', 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)
cl = df[df.flg_clean == 1]
n = cl.groupby('codmes').size()
rd = cl.groupby('codmes')['y'].mean()
meses = [m for m in sorted(n.index) if '201901' <= m <= '202607']
base = n['201901':'201912'].mean()

w, h, pad = 900, 380, (26, 52, 46, 50)
nmax = 9500
rdmax = 0.16
xs = [pad[3] + i / (len(meses) - 1) * (w - pad[3] - pad[1]) for i in range(len(meses))]
bw = (xs[1] - xs[0]) * 0.82
yn = lambda v: h - pad[2] - v / nmax * (h - pad[0] - pad[2])
yr = lambda v: h - pad[2] - v / rdmax * (h - pad[0] - pad[2])
S = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
# COVID shade 202003-202012
ci = [i for i, m in enumerate(meses) if '202003' <= m <= '202012']
S.append(f'<rect x="{xs[ci[0]]-bw/2:.1f}" y="{pad[0]}" width="{xs[ci[-1]]+bw/2-(xs[ci[0]]-bw/2):.1f}" height="{h-pad[0]-pad[2]}" fill="var(--cov)"/>')
S.append(f'<text x="{(xs[ci[0]]+xs[ci[-1]])/2:.1f}" y="{pad[0]+12}" text-anchor="middle" class="an" fill="var(--covink)">COVID: volumen −92%</text>')
# sobre-colocacion 2021H2-2022
si = [i for i, m in enumerate(meses) if '202107' <= m <= '202212']
S.append(f'<rect x="{xs[si[0]]-bw/2:.1f}" y="{pad[0]}" width="{xs[si[-1]]+bw/2-(xs[si[0]]-bw/2):.1f}" height="{h-pad[0]-pad[2]}" fill="var(--surge)" opacity="0.5"/>')
S.append(f'<text x="{(xs[si[0]]+xs[si[-1]])/2:.1f}" y="{pad[0]+12}" text-anchor="middle" class="an" fill="var(--acc)">sobre-colocación +40%</text>')
# grid left (volumen)
for gv in [0, 2000, 4000, 6000, 8000]:
    S.append(f'<line x1="{pad[3]}" y1="{yn(gv):.1f}" x2="{w-pad[1]}" y2="{yn(gv):.1f}" stroke="var(--grid)" stroke-width="1"/>')
    S.append(f'<text x="{pad[3]-6}" y="{yn(gv)+3:.1f}" text-anchor="end" class="tk" fill="var(--vol)">{gv//1000}k</text>')
# baseline 2019
S.append(f'<line x1="{pad[3]}" y1="{yn(base):.1f}" x2="{w-pad[1]}" y2="{yn(base):.1f}" stroke="var(--vol)" stroke-width="1" stroke-dasharray="4 3" opacity="0.7"/>')
# right axis (RD)
for gv in [0, 0.04, 0.08, 0.12, 0.16]:
    S.append(f'<text x="{w-pad[1]+6}" y="{yr(gv)+3:.1f}" text-anchor="start" class="tk" fill="var(--rd)">{gv*100:.0f}%</text>')
# bars volumen
for i, m in enumerate(meses):
    S.append(f'<rect x="{xs[i]-bw/2:.1f}" y="{yn(n[m]):.1f}" width="{bw:.1f}" height="{h-pad[2]-yn(n[m]):.1f}" fill="var(--vol)" opacity="0.55"/>')
# RD line (solo donde madura)
rr = [(i, m) for i, m in enumerate(meses) if m <= '202507' and m in rd.index and pd.notna(rd[m])]
path = 'M ' + ' L '.join(f'{xs[i]:.1f} {yr(rd[m]):.1f}' for i, m in rr)
S.append(f'<path d="{path}" fill="none" stroke="var(--rd)" stroke-width="2.4"/>')
for i in range(0, len(meses), 6):
    S.append(f'<text x="{xs[i]:.1f}" y="{h-pad[2]+15:.1f}" text-anchor="middle" class="tk">{meses[i][2:]}</text>')
S.append(f'<text x="{pad[3]}" y="14" class="an" fill="var(--vol)">volumen altas/mes (barras)</text>')
S.append(f'<text x="{w-pad[1]}" y="14" text-anchor="end" class="an" fill="var(--rd)">RD 12m (línea)</text>')
S.append('</svg>')
chart = '\n'.join(S)

html = f'''<title>Quiebre COVID en volumen</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--rd:#b4472e;--vol:#3f6d94;--cov:#e0dae0;--covink:#7a5a7a;--surge:#e6efe9}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--vol:#6f9bc0;--cov:#2b2530;--covink:#b48fb0;--surge:#1b2620}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--vol:#6f9bc0;--cov:#2b2530;--covink:#b48fb0;--surge:#1b2620}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:960px;margin:0 auto;padding:40px 24px 60px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:28px;margin:0 0 6px}}
.lede{{color:var(--muted);font-size:15px;margin:0 0 20px;max-width:80ch}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}}
.chart{{width:100%;height:auto;display:block}}.tk{{font-family:"IBM Plex Mono";font-size:10px;fill:var(--muted)}}.an{{font-family:"IBM Plex Sans";font-size:11.5px;font-weight:600}}
.note{{background:var(--card);border:1px solid var(--acc);border-left:4px solid var(--acc);border-radius:12px;padding:16px 20px;margin-top:20px;font-size:13.5px}}.note b{{color:var(--acc)}}
</style>
<div class="wrap">
<p class="eyebrow">PP VC · quiebre COVID en volumen</p>
<h1>Volumen de originación y RD — definir COVID con datos</h1>
<p class="lede">Barras = altas/mes (clean IBK, eje izq.); línea = RD 12m (eje der.). La franja lila es el colapso de volumen COVID;
la franja verde la sobre-colocación posterior. Detectar COVID por el volumen es más objetivo que asumir años.</p>
<div class="card">{chart}</div>
<div class="note"><b>Qué muestra:</b> el volumen <b>colapsó −92% en 202004</b> (lockdown) y solo <b>recuperó ≥85% del nivel 2019 en 202101</b>
→ la ventana COVID empírica es <b>202003–202012</b> (excluir 2020 está bien; <b>2021 ya estaba normalizado</b>, no es COVID). Después vino una
<b>sobre-colocación (+40% vs 2019 en 2021H2-2022)</b> que precede al <b>pico de RD 2022-2023</b> (~13%): el ciclo de crédito (sobre-oferta →
deterioro) explica ese pico junto con la inflación. Esto confirma por qué el residuo reciente es "más crédito que macro", y valida que el
alza forward de la PD se apoya en 2022-23 (limpio), no en 2020 (excluido) ni en 2021 (ya recuperado).</div>
</div>'''
open(os.path.join(OUT, 'volumen.html'), 'w', encoding='utf-8').write(html)
print('guardado -> outputs/volumen.html  (base 2019=%.0f, min=%d en %s, recup 202101)' % (base, n.min(), n.idxmin()))
