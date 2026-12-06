# -*- coding: utf-8 -*-
"""Explicador simple: por que la banda G no es equi-riesgo entre nodos y la celda si.
Heatmap nodo x banda coloreado por RD + diagonal iso-riesgo resaltada."""
import os, json
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RD = json.load(open(os.path.join(ROOT, 'outputs/json/_dist_rd_nodo.json')))['RD']
BANDS = ['G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7', 'Rech']; NODOS = ['NODO 1', 'NODO 2', 'NODO 3']
SUB = {'NODO 1': 'con inmueble', 'NODO 2': 'mixto', 'NODO 3': 'sin inmueble'}


def color(rd):
    # verde (bajo) -> amarillo -> rojo (alto), tinte claro, texto oscuro legible
    t = min(max(rd, 0), 21) / 21.0; h = 130 * (1 - t)  # 130=verde -> 0=rojo, pasa por amarillo
    return 'hsl(%d,72%%,86%%)' % h


ISO = {('NODO 1', 'G5'), ('NODO 2', 'G4'), ('NODO 3', 'G4')}  # ~7.7-8.1%: mismo riesgo, distinta banda+nodo
th = ''.join('<th>%s</th>' % b for b in BANDS)
rows = ''
for nd in NODOS:
    cells = ''
    for b in BANDS:
        v = RD[nd][b]; iso = 'iso' if (nd, b) in ISO else ''
        cells += '<td class="%s" style="background:%s">%.1f</td>' % (iso, color(v), v)
    rows += '<tr><th class="rh">%s<span>%s</span></th>%s</tr>' % (nd, SUB[nd], cells)
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Banda vs celda equi-riesgo</title><style>
:root{{--bg:#f6f7f9;--pnl:#fff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:800px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:20px;margin:0 0 3px}}.sub{{color:var(--mut);margin:0 0 18px;max-width:70ch}}
.panel{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:18px}}
table{{border-collapse:separate;border-spacing:3px;width:100%;font-variant-numeric:tabular-nums}}
th,td{{padding:7px 4px;text-align:center;font-size:12.5px;border-radius:5px}}
thead th{{color:#94a3b8;font-weight:600;font-size:11px;background:transparent}}
.rh{{text-align:left;white-space:nowrap;font-weight:650;padding-right:10px}}.rh span{{display:block;font-weight:400;font-size:10.5px;color:var(--mut)}}
td{{color:#334155;font-weight:600}}td.iso{{outline:2.5px solid #1d4ed8;outline-offset:-2px;color:#1e3a8a}}
.cap{{font-size:12px;color:#64748b;margin-top:6px}}
.pts{{margin:16px 0 0;display:grid;gap:10px}}
.pt{{display:flex;gap:10px;align-items:flex-start;font-size:13px}}.pt .n{{flex:none;width:22px;height:22px;border-radius:50%;background:#eef2ff;color:#1d4ed8;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:12px}}
.pt b{{color:var(--ink)}}
.k{{background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:6px 10px;font-size:12.5px;color:#1e3a8a;display:inline-block;margin-top:4px}}
</style></head><body><div class="wrap">
<h1>&iquest;Por qu&eacute; la banda G no se vuelve equi-riesgo, y la celda s&iacute;?</h1>
<p class="sub">Cada casilla es la RD real (%) de esa banda de score &times; nodo. El color = riesgo (verde bajo &rarr; rojo alto). Poblaci&oacute;n madura 202311&ndash;202507.</p>
<div class="panel">
<table><thead><tr><th></th>{th}</tr></thead><tbody>{rows}</tbody></table>
<p class="cap">Recuadro azul = tres casillas con <b>~mismo riesgo</b> (7.7&ndash;8.1%) en <b>bandas y nodos distintos</b>.</p>
<div class="pts">
<div class="pt"><span class="n">1</span><div>Mira una <b>COLUMNA</b> (una misma banda G, ej. G3): <b>no es de un solo color</b> &mdash; sube de verde (N1) a naranja (N3). La <b>banda sola NO es equi-riesgo</b>, porque mezcla nodos (personas distintas: con y sin inmueble).</div></div>
<div class="pt"><span class="n">2</span><div>Mira una <b>CASILLA</b> (banda &times; nodo): esa <b>s&iacute;</b> es equi-riesgo por dentro, y al calibrar por nodo su <b>PD = su RD</b>. La casilla &mdash; no la banda &mdash; es el grupo homog&eacute;neo.</div></div>
<div class="pt"><span class="n">3</span><div>El riesgo igual corre en <b>DIAGONAL</b> (recuadros azules): <span class="k">(G5, con inmueble) &asymp; (G4, sin inmueble) &asymp; 7.7&ndash;8.1%</span>. Una banda peor se <b>compensa</b> con mejor nodo. Por eso el n&uacute;mero honesto es la <b>PD</b> (que lee la casilla), no la banda.</div></div>
</div>
<p class="cap" style="margin-top:14px"><b>Conclusi&oacute;n:</b> calibrar por nodo no iguala las bandas &mdash; no debe. Hace que la <b>PD</b> sea equi-riesgo: PD igual = riesgo real igual, vengas de la casilla que vengas. La banda G nunca ser&aacute; equi-riesgo entre nodos porque el nodo (inmueble/conducta) es riesgo real que el score no ve.</p>
</div></div></body></html>'''
open(os.path.join(ROOT, 'outputs/equiriesgo_ec.html'), 'w', encoding='utf-8').write(html)
print('-> outputs/equiriesgo_ec.html')
