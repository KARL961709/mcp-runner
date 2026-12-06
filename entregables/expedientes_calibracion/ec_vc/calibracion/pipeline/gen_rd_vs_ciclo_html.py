# -*- coding: utf-8 -*-
"""RD historica EC IBK (55m) vs el factor macro ft (ciclo, reusado de TC). Doble eje.
Muestra el co-movimiento (corr 0.95) = la senal macro genuina que legitima la capa macro."""
import os
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rd = pd.read_csv(os.path.join(ROOT, 'outputs/csv/rd_ibk_serie.csv'), dtype={'codmes': str})
ft = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str})
X0, X1 = '202101', '202612'
ft = ft[(ft.codmes >= X0) & (ft.codmes <= X1)].sort_values('codmes').reset_index(drop=True)
rd = rd[(rd.codmes >= X0) & (rd.codmes <= '202507')].sort_values('codmes')
corr = np.corrcoef(rd.merge(ft, on='codmes').dr, rd.merge(ft, on='codmes').ft)[0, 1]
months = list(ft.codmes); n = len(months); idx = {m: i for i, m in enumerate(months)}
W, H, PL, PR, PT, PB = 940, 400, 52, 56, 40, 34
RDMX = 0.22; FTLO, FTHI = -0.08, 0.14
mx = lambda i: PL + (W - PL - PR) * i / (n - 1)
myR = lambda v: PT + (H - PT - PB) * (1 - v / RDMX)
myF = lambda v: PT + (H - PT - PB) * (1 - (v - FTLO) / (FTHI - FTLO))
FE = idx['202507']  # fin RD madura
# grids + ejes
gy = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef2f7"/><text x="%d" y="%.1f" class="axl">%d%%</text>' % (PL, myR(v), W - PR, myR(v), PL - 8, myR(v) + 3, v * 100) for v in [0.05, 0.10, 0.15, 0.20])
gyr = ''.join('<text x="%d" y="%.1f" class="axr">%+.2f</text>' % (W - PR + 8, myF(v) + 3, v) for v in [-0.05, 0.0, 0.05, 0.10])
xl = ''.join('<text x="%.1f" y="%d" class="axl" text-anchor="middle">%s</text>' % (mx(i), H - 8, months[i][2:4] + "'" + months[i][4:6]) for i in range(0, n, 4))
# ft (solido hasta 202507, dashed forward) - amber
def path(pts): return 'M' + ' L'.join('%.1f,%.1f' % p for p in pts)
ftpts = [(mx(i), myF(ft.ft.iloc[i])) for i in range(n)]
ft_s = path(ftpts[:FE + 1]); ft_f = path(ftpts[FE:])
# rd - teal (solo madura)
rdpts = [(mx(idx[m]), myR(v)) for m, v in zip(rd.codmes, rd.dr)]
rd_line = path(rdpts); rd_dots = ''.join('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#0f766e"/>' % p for p in rdpts)
# marcas: pico, valle, forward
def vline(m, txt, dy):
    i = idx[m]; return '<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#cbd5e1" stroke-dasharray="3 3"/><text x="%.1f" y="%d" class="mk" text-anchor="middle">%s</text>' % (mx(i), PT, mx(i), H - PB, mx(i), PT + dy, txt)
fwd_shade = '<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="#f59e0b" opacity="0.05"/>' % (mx(FE), PT, W - PR - mx(FE), H - PT - PB)
svg = f'''<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto">{gy}{gyr}{fwd_shade}
<line x1="{mx(FE):.1f}" y1="{PT}" x2="{mx(FE):.1f}" y2="{H-PB}" stroke="#94a3b8" stroke-dasharray="4 3"/>
<text x="{mx(FE)+4:.1f}" y="{PT+10}" class="mk">fin RD madura (202507) &rarr; forward</text>
<path d="{ft_s}" fill="none" stroke="#d97706" stroke-width="2.2"/>
<path d="{ft_f}" fill="none" stroke="#d97706" stroke-width="2" stroke-dasharray="2 3"/>
<path d="{rd_line}" fill="none" stroke="#0f766e" stroke-width="2.6"/>{rd_dots}
<text x="{PL-8}" y="{PT-14}" class="axt">RD 12m (%)</text>
<text x="{W-PR+8}" y="{PT-14}" class="axt" text-anchor="end" style="fill:#d97706">factor ft (ciclo)</text>{xl}</svg>'''
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RD vs ciclo macro</title><style>
:root{{--bg:#f6f7f9;--pnl:#fff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:1000px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:20px;margin:0 0 3px}}.sub{{color:var(--mut);margin:0 0 14px;max-width:80ch}}
.panel{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:16px 18px}}
.axl{{fill:#94a3b8;font-size:10px;font-variant-numeric:tabular-nums}}.axr{{fill:#d97706;font-size:10px;font-variant-numeric:tabular-nums}}
.axt{{fill:#64748b;font-size:10px;font-weight:600}}.mk{{fill:#94a3b8;font-size:9.5px}}
.lg{{display:flex;gap:18px;font-size:12.5px;color:#334155;margin:10px 2px 0;flex-wrap:wrap}}
.lg i{{display:inline-block;width:18px;height:0;border-top-width:2.6px;border-top-style:solid;vertical-align:middle;margin-right:5px}}
.corr{{display:inline-block;background:#ecfdf5;border:1px solid #a7f3d0;color:#065f46;border-radius:8px;padding:4px 12px;font-weight:700;font-size:15px;margin-left:6px}}
.pts{{margin:14px 0 0;display:grid;gap:9px}}.pt{{display:flex;gap:10px;font-size:13px}}.pt .n{{flex:none;width:22px;height:22px;border-radius:50%;background:#eef2ff;color:#1d4ed8;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:12px}}
.pt b{{color:var(--ink)}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; RD hist&oacute;rica vs el ciclo macro (factor ft)</h1>
<p class="sub"><b style="color:#0f766e">RD 12m</b> de EC IBK (55 meses, eje izq.) contra el <b style="color:#d97706">factor ft</b> (la inflaci&oacute;n nacional identificada como riesgo sist&eacute;mico en el panel de TC, eje der.). Correlaci&oacute;n en los 55 meses: <span class="corr">{corr:.2f}</span></p>
<div class="panel">{svg}
<div class="lg"><span><i style="border-color:#0f766e"></i>RD 12m EC IBK (observada)</span><span><i style="border-color:#d97706"></i>factor ft &mdash; ciclo (s&oacute;lido=hist&oacute;rico, punteado=forward)</span></div>
<div class="pts">
<div class="pt"><span class="n">1</span><div><b>Suben juntos (2021&rarr;2022-23):</b> la inflaci&oacute;n dispara ft al tope (+0.13) y la RD lo sigue hasta el <b>pico 20.9% (mar-2023)</b>, con el rezago natural del target a 12m.</div></div>
<div class="pt"><span class="n">2</span><div><b>Bajan juntos (2024-25):</b> ft se vuelve <b>negativo</b> y la RD cae a ~7%. El mismo ciclo, en reversa.</div></div>
<div class="pt"><span class="n">3</span><div><b>Forward 2026 (zona sombreada):</b> ft vuelve a subir &rarr; es lo que <b>rampa la PD del modelo hacia adelante</b> (&times; &lambda;=2.75). La RD a&uacute;n no madura ah&iacute;.</div></div>
</div>
<p style="color:#64748b;font-size:12px;margin-top:12px"><b>Por qu&eacute; importa:</b> este co-movimiento (corr 0.95) es la prueba de que la macro es <b>genuina</b>, no un artefacto de tendencia. Sobre 55 meses el detrend da <b>ft aporta 0.69</b> sobre la tendencia; sobre solo la ventana scoreada (21m) da 0.0 &mdash; por eso la RD hist&oacute;rica es indispensable para legitimar la capa macro, aunque el λ desplegado (2.75) se elija por OOS.</p>
</div></div></body></html>'''
open(os.path.join(ROOT, 'outputs/rd_vs_ciclo_ec.html'), 'w', encoding='utf-8').write(html)
print('-> outputs/rd_vs_ciclo_ec.html | corr=%.3f | RD %d meses | ft %d meses' % (corr, len(rd), n))
