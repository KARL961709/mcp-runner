# -*- coding: utf-8 -*-
"""Dos paneles: (A) Distribucion de cada nodo por banda (fila=100%) -> se solapan, sesgo suave.
(B) RD por nodo x banda -> el nodo separa poco DENTRO de una banda (~1-2pp), el score manda."""
import os, json
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(os.path.join(ROOT, 'outputs/json/_dist_rd_nodo.json')))
DIST, RD = J['DIST'], J['RD']
BANDS = ['G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7', 'Rech']; NODOS = ['NODO 1', 'NODO 2', 'NODO 3']
COL = {'NODO 1': '#2563eb', 'NODO 2': '#0d9488', 'NODO 3': '#e11d48'}
BANDCOL = ['#059669', '#10b981', '#84cc16', '#eab308', '#f59e0b', '#f97316', '#ef4444', '#b91c1c']
nn = lambda x: (x is not None and not (isinstance(x, float) and np.isnan(x)))


def linechart(grd, ymax, measure):
    w, h, pl, pr, pt, pb = 600, 250, 40, 14, 14, 30
    n = len(BANDS); mx = lambda i: pl + (w - pl - pr) * i / (n - 1); my = lambda v: pt + (h - pt - pb) * (1 - min(v, ymax) / ymax)
    ticks = [t for t in ([10, 20, 30, 40] if ymax > 25 else [5, 10, 15, 20]) if t <= ymax]
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef2f7"/><text x="%d" y="%.1f" class="ax">%d%%</text>' % (pl, my(t), w - pr, my(t), pl - 6, my(t) + 3, t) for t in ticks)
    xl = ''.join('<text x="%.1f" y="%d" text-anchor="middle" style="fill:%s;font-size:10px;font-weight:600">%s</text>' % (mx(i), h - 9, BANDCOL[i], BANDS[i]) for i in range(n))
    body = ''
    for nd in NODOS:
        pts = [(mx(i), my(grd[nd][b])) for i, b in enumerate(BANDS) if nn(grd[nd][b])]
        body += '<path d="M%s" fill="none" stroke="%s" stroke-width="2.4" stroke-linejoin="round"/>' % (' L'.join('%.1f,%.1f' % p for p in pts), COL[nd])
        body += ''.join('<circle cx="%.1f" cy="%.1f" r="2.7" fill="%s"/>' % (x, y, COL[nd]) for x, y in pts)
    return '<svg viewBox="0 0 %d %d" style="width:100%%;height:auto">%s%s%s</svg>' % (w, h, grid, body, xl)


def table(grd, fmt):
    hd = ''.join('<th>%s</th>' % b for b in BANDS)
    rows = ''
    for nd in NODOS:
        cells = ''.join('<td>%s</td>' % (fmt(grd[nd][b]) if nn(grd[nd][b]) else '&ndash;') for b in BANDS)
        rows += '<tr><th class="rh"><i style="background:%s"></i>%s</th>%s</tr>' % (COL[nd], nd, cells)
    return '<table><thead><tr><th></th>%s</tr></thead><tbody>%s</tbody></table>' % (hd, rows)


leg = '<div class="lg">' + ''.join('<span><i style="background:%s"></i>%s</span>' % (COL[nd], nd) for nd in NODOS) + '</div>'
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nodo vs banda de score</title><style>
:root{{--bg:#f6f7f9;--pnl:#fff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:920px;margin:0 auto;padding:26px 20px 52px}}h1{{font-size:21px;margin:0 0 3px;letter-spacing:-.01em}}
.sub{{color:var(--mut);margin:0 0 18px;max-width:76ch}}
.panel{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:18px;margin:14px 0}}
h2{{font-size:15px;margin:0 0 2px}}.q{{color:var(--mut);font-size:12.5px;margin:0 0 10px}}
.ax{{fill:#94a3b8;font-size:10px;font-variant-numeric:tabular-nums}}
.lg{{display:flex;gap:16px;font-size:12px;color:#334155;margin:8px 2px 2px}}.lg i,.rh i{{display:inline-block;width:10px;height:10px;border-radius:50%;vertical-align:middle;margin-right:5px}}
table{{border-collapse:collapse;width:100%;margin-top:12px;font-size:12px;font-variant-numeric:tabular-nums}}
th,td{{padding:5px 6px;text-align:right;border-bottom:1px solid #f1f5f9}}thead th{{color:#94a3b8;font-weight:600;font-size:11px}}
.rh{{text-align:left;font-weight:600;white-space:nowrap}}td{{color:#334155}}
.takeaway{{background:#f8fafc;border-left:3px solid #cbd5e1;border-radius:0 8px 8px 0;padding:10px 14px;margin-top:12px;font-size:13px;color:#334155}}
.takeaway b{{color:var(--ink)}}
.hl{{background:#fef3c7;padding:0 3px;border-radius:3px}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; &iquest;qu&eacute; hace el nodo frente a la banda de score?</h1>
<p class="sub">Dos preguntas: (A) &iquest;los nodos son rangos de score distintos, o se solapan? (B) dentro de una misma banda, &iquest;el nodo separa el riesgo? Poblaci&oacute;n madura 202311&ndash;202507.</p>

<div class="panel"><h2>A &middot; Distribuci&oacute;n de cada nodo por banda</h2>
<p class="q">Cada l&iacute;nea es un nodo; suma 100% a lo largo de las bandas. Si fueran rangos de score, no se tocar&iacute;an.</p>
{linechart(DIST, 42, 'dist')}{leg}
{table(DIST, lambda v: '%.1f' % v)}
<div class="takeaway">Los tres nodos <b>abarcan TODAS las bandas</b>, con <b>moda en G3</b> los tres &mdash; se solapan much&iacute;simo, <b>no son rangos de score</b>. Solo hay un sesgo suave: <b>NODO 1</b> pesa m&aacute;s en G1&ndash;G2 (bajo riesgo), <b>NODO 3</b> m&aacute;s en G6&ndash;Rech (alto). Por eso <span class="hl">N2 &asymp; N3 en RD marginal</span> (8.7% vs 9.4%): tienen mezclas de score parecidas.</div></div>

<div class="panel"><h2>B &middot; RD por nodo &times; banda</h2>
<p class="q">Fijada la banda (mismo score), &iquest;cambia la RD entre nodos? Eso es lo que el nodo aporta <i>de m&aacute;s</i>.</p>
{linechart(RD, 22, 'rd')}{leg}
{table(RD, lambda v: '%.1f' % v)}
<div class="takeaway">Dentro de una misma banda las tres l&iacute;neas van <b>pegadas (~1&ndash;2 pp)</b>: el nodo separa el riesgo <b>poco</b> &mdash; el que manda es la <b>banda de score</b> (la RD sube de ~1% en G1 a ~15&ndash;21% en Rech). La &uacute;nica brecha ancha es en <b>Rechazo</b> (<span class="hl">N2/N3 &asymp;20&ndash;21% vs N1 15%</span>, ~5&ndash;6 pp). Traducci&oacute;n: el score es el driver primario; el nodo es un ajuste fino de 2&ordm; orden &mdash; justo lo que la calibraci&oacute;n por nodo afina.</div></div>
</div></body></html>'''
open(os.path.join(ROOT, 'outputs/dist_rd_nodo_ec.html'), 'w', encoding='utf-8').write(html)
print('-> outputs/dist_rd_nodo_ec.html')
