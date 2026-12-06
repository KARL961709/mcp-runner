# -*- coding: utf-8 -*-
"""Intra-banda por nodo: RD observada vs PD global (actual) vs PD por-nodo (mejor calibrador/nodo).
3 paneles G1..Rech. Muestra que calibrar por nodo alinea la PD con la RD DENTRO de cada banda."""
import os, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(os.path.join(ROOT, 'outputs/json/_intra_nodo.json')))
RD, PG, PN = J['RD'], J['PG'], J['PN']
BANDS = ['G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7', 'Rech']; NODOS = ['NODO 1', 'NODO 2', 'NODO 3']
BEST = {'NODO 1': 'isotónica', 'NODO 2': 'Platt', 'NODO 3': 'isotónica'}
nn = lambda x: (x is not None and not (isinstance(x, float) and np.isnan(x)))


def ec(grd, nd):
    v = [abs(grd[nd][b] / RD[nd][b] - 1) for b in BANDS if nn(RD[nd][b]) and RD[nd][b] > 0 and nn(grd[nd][b])]
    return np.mean(v) * 100


def chart(nd):
    w, h, pl, pr, pt, pb, ymx = 330, 232, 36, 12, 16, 30, 0.24
    n = len(BANDS); mx = lambda i: pl + (w - pl - pr) * i / (n - 1); my = lambda v: pt + (h - pt - pb) * (1 - min(v, ymx) / ymx)
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef2f7"/><text x="%d" y="%.1f" class="ax">%d%%</text>' % (pl, my(v), w - pr, my(v), pl - 6, my(v) + 3, v * 100) for v in [0.05, 0.10, 0.15, 0.20])
    xl = ''.join('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (mx(i), h - 10, BANDS[i]) for i in range(n))

    def line(grd, col, dash, wd):
        pts = [(mx(i), my(grd[nd][b] / 100)) for i, b in enumerate(BANDS) if nn(grd[nd][b])]
        if len(pts) < 2: return ''
        return '<path d="M%s" fill="none" stroke="%s" stroke-width="%s" %s stroke-linejoin="round"/>' % (' L'.join('%.1f,%.1f' % p for p in pts), col, wd, ('stroke-dasharray="5 4"' if dash else ''))
    rd = ''.join('<circle cx="%.1f" cy="%.1f" r="3.4" fill="#0f766e"/>' % (mx(i), my(RD[nd][b] / 100)) for i, b in enumerate(BANDS) if nn(RD[nd][b]))
    pnd = ''.join('<circle cx="%.1f" cy="%.1f" r="2.2" fill="#1d4ed8"/>' % (mx(i), my(PN[nd][b] / 100)) for i, b in enumerate(BANDS) if nn(PN[nd][b]))
    return ('<svg viewBox="0 0 %d %d" style="width:100%%;height:auto">%s%s%s%s%s%s</svg>'
            % (w, h, grid, line(PG, '#94a3b8', True, '1.7'), line(PN, '#1d4ed8', False, '2.2'), rd, pnd, xl))


cards = ''
for nd in NODOS:
    eg, en = ec(PG, nd), ec(PN, nd)
    cards += ('<div class="card"><div class="ch"><div class="t">%s</div>'
              '<div class="tag">calibra con <b>%s</b></div></div>%s'
              '<div class="ecrow"><span class="eco">global %.1f%%</span><span class="arw">&rarr;</span>'
              '<span class="ecn">por-nodo %.1f%%</span></div></div>' % (nd, BEST[nd], chart(nd), eg, en))
lg = ('<div class="lg"><span><i class="d" style="background:#0f766e"></i>RD observada (target)</span>'
      '<span><i class="l" style="border-color:#94a3b8;border-top-style:dashed"></i>PD actual (Platt global)</span>'
      '<span><i class="l" style="border-color:#1d4ed8"></i>PD calibrada por nodo</span></div>')
egm = np.mean([ec(PG, nd) for nd in NODOS]); enm = np.mean([ec(PN, nd) for nd in NODOS])
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Calce intra-banda por nodo</title><style>
:root{{--bg:#f6f7f9;--pnl:#ffffff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 -apple-system,Segoe UI,Roboto,Helvetica,sans-serif}}
.wrap{{max-width:1040px;margin:0 auto;padding:26px 20px 52px}}
h1{{font-size:21px;margin:0 0 3px;letter-spacing:-.01em}}.sub{{color:var(--mut);margin:0 0 18px;max-width:70ch}}
.hero{{display:flex;gap:26px;align-items:baseline;background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:14px 18px;margin:0 0 16px}}
.hero .big{{font-size:26px;font-weight:700;font-variant-numeric:tabular-nums}}.hero .big b{{color:#1d4ed8}}.hero .lab{{color:var(--mut);font-size:12px}}
.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}@media(max-width:760px){{.grid{{grid-template-columns:1fr}}}}
.card{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:12px 12px 6px}}
.ch{{display:flex;justify-content:space-between;align-items:baseline;margin:0 2px 2px}}.t{{font-weight:650;font-size:14px}}
.tag{{font-size:11px;color:var(--mut)}}.tag b{{color:#1d4ed8}}
.ax{{fill:#94a3b8;font-size:9.5px;font-variant-numeric:tabular-nums}}
.ecrow{{display:flex;gap:8px;align-items:center;justify-content:center;font-size:12px;font-variant-numeric:tabular-nums;padding:2px 0 6px}}
.eco{{color:#94a3b8}}.arw{{color:#cbd5e1}}.ecn{{color:#1d4ed8;font-weight:650}}
.lg{{display:flex;gap:18px;flex-wrap:wrap;font-size:12px;color:var(--mut);margin:16px 2px 0}}
.lg i.d{{display:inline-block;width:9px;height:9px;border-radius:50%;vertical-align:middle;margin-right:5px}}
.lg i.l{{display:inline-block;width:18px;height:0;border-top-width:2.4px;border-top-style:solid;vertical-align:middle;margin-right:5px}}
.note{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:14px 18px;margin:16px 0 0;font-size:13px;color:#334155}}
.note b{{color:var(--ink)}}.note ul{{margin:8px 0 0;padding-left:18px}}.note li{{margin:3px 0}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; calce intra-banda por nodo</h1>
<p class="sub">Dentro de cada banda de score (G1&hellip;Rechazo), &iquest;la PD calibrada sigue al riesgo propio de cada nodo? Los puntos verdes son la RD observada (madura 202311&ndash;202507); la l&iacute;nea azul es la PD si calibramos <b>por nodo</b> (mejor calibrador de cada uno), la gris punteada es la PD actual (Platt global).</p>
<div class="hero"><div><div class="big">{egm:.1f}% &rarr; <b>{enm:.1f}%</b></div><div class="lab">error de calce intra-banda medio (global &rarr; por-nodo)</div></div>
<div><div class="big">0.351</div><div class="lab">Gini &mdash; sin cambio (mismo ordenamiento)</div></div></div>
<div class="grid">{cards}</div>{lg}
<div class="note"><b>C&oacute;mo leerlo.</b> La l&iacute;nea azul (por-nodo) se pega a los puntos verdes m&aacute;s que la gris: dentro de una misma banda, cada nodo tiene su nivel de riesgo y el calibrador por nodo lo captura. El calibrador &oacute;ptimo difiere: <b>isot&oacute;nica</b> en NODO 1 y 3, <b>Platt</b> en NODO 2 (el resto &mdash; beta, temperature, bbq, binning &mdash; empeoran).
<ul><li>Valida&nbsp;OOS (leave-1-mes-out): la mejora se sostiene fuera de muestra, no es sobre-ajuste.</li>
<li>El <b>Gini no cambia</b> (0.351): mejora el <i>nivel</i> de PD dentro de la banda, no el ordenamiento. Las celdas ti&times;nodo ya anclaban exactas &mdash; esto es calce fino.</li>
<li>Costo: mezcla familias por nodo (isot&oacute;nica/Platt) &mdash; alternativa m&aacute;s defendible ante MRM = <b>Platt-por-nodo</b> uniforme (arregla N2, deja N1/N3 casi igual).</li></ul></div>
</div></body></html>'''
open(os.path.join(ROOT, 'outputs/intra_nodo_ec.html'), 'w', encoding='utf-8').write(html)
print('-> outputs/intra_nodo_ec.html')
