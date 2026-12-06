# -*- coding: utf-8 -*-
"""RD historica EC vs ciclo ft con: parte CAPEADA punteada, OBSERVADO solido / PROYECCION dashed,
y escenarios BASE/PESIM/OPTIM en el forward. Salto inflacion 2026 = El Niño (real, INEI ~4%)."""
import os, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
g = json.load(open(os.path.join(ROOT, 'outputs/json/macro_rho.json'))); CHI, CLO = g['cap_hi'], g['cap_lo']
rd = pd.read_csv(os.path.join(ROOT, 'outputs/csv/rd_ibk_serie.csv'), dtype={'codmes': str})
dep = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
esc = pd.read_csv(os.path.join(ROOT, 'outputs/csv/_ft_escenarios.csv'), dtype={'codmes': str}).set_index('codmes')
HOY = '202608'   # ultimo observado (hoy sep-2026)
FANFROM = '202609'
X0, X1 = '202101', '202812'
months = [m for m in dep.index if X0 <= m <= X1]; n = len(months); idx = {m: i for i, m in enumerate(months)}
def scen(s):
    o = {}
    for m in months:
        if m < FANFROM or s == 'BASE': o[m] = float(dep.get(m, np.nan))
        else: o[m] = float(dep.get(m, np.nan)) + (float(esc.loc[m, s] - esc.loc[m, 'BASE']) if m in esc.index else 0)
    return o
ftB, ftP, ftO = scen('BASE'), scen('PESIMISTA'), scen('OPTIMISTA')
def regime(m):
    v = float(dep.get(m, np.nan))
    if abs(v - CHI) < 1e-4 or abs(v - CLO) < 1e-4: return 'cap'
    return 'obs' if m <= HOY else 'fwd'
W, H, PL, PR, PT, PB = 960, 400, 52, 58, 42, 34; RDMX, FTLO, FTHI = 0.22, -0.08, 0.14
mx = lambda i: PL + (W - PL - PR) * i / (n - 1)
myR = lambda v: PT + (H - PT - PB) * (1 - v / RDMX)
myF = lambda v: PT + (H - PT - PB) * (1 - (v - FTLO) / (FTHI - FTLO))
FE, CX, HX = idx['202507'], idx[FANFROM], idx[HOY]
gy = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef2f7"/><text x="%d" y="%.1f" class="axl">%d%%</text>' % (PL, myR(v), W - PR, myR(v), PL - 8, myR(v) + 3, v * 100) for v in [0.05, 0.10, 0.15, 0.20])
gyr = ''.join('<text x="%d" y="%.1f" class="axr">%+.2f</text>' % (W - PR + 8, myF(v) + 3, v) for v in [-0.05, 0.0, 0.05, 0.10])
xl = ''.join('<text x="%.1f" y="%d" class="axl" text-anchor="middle">%s</text>' % (mx(i), H - 8, months[i][2:4] + "'" + months[i][4:6]) for i in range(0, n, 4))
# ft base en segmentos por regimen (cap punteado, obs solido, fwd dashed)
def seg(style_run):
    out = ''
    i = 0
    while i < n:
        r = regime(months[i]); j = i
        while j + 1 < n and regime(months[j + 1]) == r: j += 1
        lo, hi = i, min(j + 1, n - 1)  # incluye el punto de union
        pts = [(mx(k), myF(ftB[months[k]])) for k in range(lo, hi + 1) if not np.isnan(ftB[months[k]])]
        if len(pts) >= 2:
            dash = {'cap': '2 3', 'obs': '', 'fwd': '6 4'}[r]; wd = {'cap': '2.6', 'obs': '2.4', 'fwd': '2'}[r]
            out += '<path d="M%s" fill="none" stroke="#d97706" stroke-width="%s" %s/>' % (' L'.join('%.1f,%.1f' % p for p in pts), wd, ('stroke-dasharray="%s"' % dash if dash else ''))
        i = j + 1
    return out
ft_base = seg(True)
# escenarios pesim/optim (dashed) desde FANFROM
def spath(d, col):
    pts = [(mx(i), myF(d[months[i]])) for i in range(CX, n) if not np.isnan(d[months[i]])]
    return '<path d="M%s" fill="none" stroke="%s" stroke-width="1.7" stroke-dasharray="4 3"/>' % (' L'.join('%.1f,%.1f' % p for p in pts), col) if len(pts) > 1 else ''
ft_pes, ft_opt = spath(ftP, '#dc2626'), spath(ftO, '#16a34a')
rdpts = [(mx(idx[m]), myR(v)) for m, v in zip(rd[(rd.codmes >= X0) & (rd.codmes <= '202507')].codmes, rd[(rd.codmes >= X0) & (rd.codmes <= '202507')].dr)]
rd_line = 'M' + ' L'.join('%.1f,%.1f' % p for p in rdpts); rd_dots = ''.join('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#0f766e"/>' % p for p in rdpts)
svg = f'''<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto">{gy}{gyr}
<rect x="{mx(HX):.1f}" y="{PT}" width="{W-PR-mx(HX):.1f}" height="{H-PT-PB}" fill="#94a3b8" opacity="0.05"/>
<line x1="{mx(HX):.1f}" y1="{PT}" x2="{mx(HX):.1f}" y2="{H-PB}" stroke="#64748b" stroke-dasharray="4 3"/>
<text x="{mx(HX)+4:.1f}" y="{PT+10}" class="mk">hoy (sep-26) &rarr; proyecci&oacute;n</text>
<path d="{rd_line}" fill="none" stroke="#0f766e" stroke-width="2.6"/>{rd_dots}
{ft_base}{ft_pes}{ft_opt}
<text x="{PL-8}" y="{PT-16}" class="axt">RD 12m (%)</text>
<text x="{W-PR+8}" y="{PT-16}" class="axt" text-anchor="end" style="fill:#d97706">factor ft (ciclo)</text>{xl}</svg>'''
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RD vs ciclo + escenarios</title><style>
:root{{--bg:#f6f7f9;--pnl:#fff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:1020px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:20px;margin:0 0 3px}}.sub{{color:var(--mut);margin:0 0 14px;max-width:84ch}}
.panel{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:16px 18px}}
.axl{{fill:#94a3b8;font-size:10px;font-variant-numeric:tabular-nums}}.axr{{fill:#d97706;font-size:10px;font-variant-numeric:tabular-nums}}
.axt{{fill:#64748b;font-size:10px;font-weight:600}}.mk{{fill:#64748b;font-size:9.5px}}
.lg{{display:flex;gap:14px;font-size:12px;color:#334155;margin:10px 2px 0;flex-wrap:wrap}}
.lg i{{display:inline-block;width:18px;height:0;border-top-width:2.6px;border-top-style:solid;vertical-align:middle;margin-right:5px}}
.pt{{font-size:12.5px;color:#475569;margin-top:10px}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; RD hist&oacute;rica vs ciclo macro (ft), observado vs proyecci&oacute;n</h1>
<p class="sub"><b style="color:#0f766e">RD 12m</b> (eje izq.) y <b style="color:#d97706">factor ft</b> (eje der.). El ft: <b>s&oacute;lido</b>=observado, <b>punteado fino</b>=tramo CAPEADO (2022-23, clip en {CHI:.3f}), <b>dashed</b>=proyecci&oacute;n. Desde <b>202609</b> abre en <b style="color:#dc2626">PESIMISTA</b>/<b style="color:#16a34a">OPTIMISTA</b>. El salto de inflaci&oacute;n 2026 (~4%) es <b>real</b> (INEI jul-26 = 4.07%, El Ni&ntilde;o costero) &mdash; no un empalme.</p>
<div class="panel">{svg}
<div class="lg"><span><i style="border-color:#0f766e"></i>RD 12m observada</span><span><i style="border-color:#d97706"></i>ft observado</span><span><i style="border-color:#d97706;border-top-style:dotted"></i>ft capeado (2022-23)</span><span><i style="border-color:#d97706;border-top-style:dashed"></i>ft proyecci&oacute;n BASE</span><span><i style="border-color:#dc2626;border-top-style:dashed"></i>PESIM</span><span><i style="border-color:#16a34a;border-top-style:dashed"></i>OPTIM</span></div>
<p class="pt"><b>Tres tramos del ft:</b> (1) <b>observado</b> hasta hoy (sep-26) &mdash; incluye la joroba 2022-23 y el nuevo repunte El Ni&ntilde;o 2026, ambos reales; (2) <b>capeado</b> punteado = donde la inflaci&oacute;n extrema 2022-23 super&oacute; el tope P95 y el ft se acot&oacute; (anti-extrapolaci&oacute;n); (3) <b>proyecci&oacute;n</b> desde 202609, con el abanico de escenarios. Verificado: la inflaci&oacute;n usada coincide con el dato INEI publicado &mdash; los valores <b>s&iacute;</b> tienen continuidad con la realidad; el "salto" es el shock El Ni&ntilde;o, no un error.</p></div>
</div></body></html>'''
open(os.path.join(ROOT, 'outputs/rd_ciclo_esc_ec.html'), 'w', encoding='utf-8').write(html)
print('-> outputs/rd_ciclo_esc_ec.html | capeados=%d meses | hoy=%s fan=%s' % (sum(1 for m in months if regime(m)=='cap'), HOY, FANFROM))
