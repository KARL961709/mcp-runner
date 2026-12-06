# -*- coding: utf-8 -*-
"""Los DOS cuadros lado a lado: PD Platt general vs PD calibrada por nodo, contra la RD.
Marca las 5 casillas que la general desvia (naranja) y como quedan con por-nodo (verde)."""
import os, json
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(os.path.join(ROOT, 'outputs/json/_intra_nodo.json')))
RD, PG, PN = J['RD'], J['PG'], J['PN']
BANDS = ['G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7', 'Rech']; NODOS = ['NODO 1', 'NODO 2', 'NODO 3']
SUB = {'NODO 1': 'con inmueble', 'NODO 2': 'mixto', 'NODO 3': 'sin inmueble'}
nn = lambda x: (x is not None and not (isinstance(x, float) and np.isnan(x)))
OFF = {('NODO 1', 'Rech'), ('NODO 2', 'G1'), ('NODO 3', 'G1'), ('NODO 3', 'G2'), ('NODO 3', 'Rech')}


def color(v):
    t = min(max(v, 0), 21) / 21.0; return 'hsl(%d,72%%,86%%)' % (130 * (1 - t))


def grid(P, mark):
    th = ''.join('<th>%s</th>' % b for b in BANDS); rows = ''
    for nd in NODOS:
        cells = ''
        for b in BANDS:
            v = P[nd][b]; rd = RD[nd][b]
            if not nn(v): cells += '<td>&ndash;</td>'; continue
            cls = mark if (nd, b) in OFF else ''
            badge = ('<span class="dl">%+.1f</span>' % (v - rd)) if (nd, b) in OFF else ''
            cells += '<td class="%s" style="background:%s"><span class="pd">%.1f</span><span class="rd">RD %.1f</span>%s</td>' % (cls, color(v), v, rd, badge)
        rows += '<tr><th class="rh">%s<span>%s</span></th>%s</tr>' % (nd, SUB[nd], cells)
    return '<table><thead><tr><th></th>%s</tr></thead><tbody>%s</tbody></table>' % (th, rows)


mdg = np.mean([abs(PG[n][b] - RD[n][b]) for n in NODOS for b in BANDS if nn(RD[n][b])])
mdn = np.mean([abs(PN[n][b] - RD[n][b]) for n in NODOS for b in BANDS if nn(RD[n][b])])
mxg = np.max([abs(PG[n][b] - RD[n][b]) for n in NODOS for b in BANDS if nn(RD[n][b])])
mxn = np.max([abs(PN[n][b] - RD[n][b]) for n in NODOS for b in BANDS if nn(RD[n][b])])
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>General vs por nodo</title><style>
:root{{--bg:#f6f7f9;--pnl:#fff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:860px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:20px;margin:0 0 3px}}.sub{{color:var(--mut);margin:0 0 16px;max-width:74ch}}
.cmp{{display:flex;gap:14px;margin:0 0 16px;flex-wrap:wrap}}
.stat{{background:var(--pnl);border:1px solid var(--bd);border-radius:10px;padding:10px 16px;flex:1;min-width:200px}}
.stat .big{{font-size:22px;font-weight:700;font-variant-numeric:tabular-nums}}.stat .lab{{color:var(--mut);font-size:11.5px;margin-top:1px}}
.stat.a .big{{color:#b45309}}.stat.b .big{{color:#15803d}}
.panel{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:16px 18px;margin:12px 0}}
h2{{font-size:14px;margin:0 0 3px}}.h2s{{color:var(--mut);font-size:12px;margin:0 0 10px}}
table{{border-collapse:separate;border-spacing:3px;width:100%;font-variant-numeric:tabular-nums}}
th,td{{padding:6px 4px;text-align:center;border-radius:5px;position:relative}}
thead th{{color:#94a3b8;font-weight:600;font-size:11px;background:transparent}}
.rh{{text-align:left;white-space:nowrap;font-weight:650;padding-right:8px}}.rh span{{display:block;font-weight:400;font-size:10px;color:var(--mut)}}
td .pd{{display:block;font-size:12.5px;font-weight:700;color:#0f172a}}td .rd{{display:block;font-size:9px;color:#475569;opacity:.72;margin-top:1px}}
td.off{{outline:2.5px dashed #d97706;outline-offset:-2px}}td.fix{{outline:2.5px solid #16a34a;outline-offset:-2px}}
td .dl{{position:absolute;top:1px;right:2px;font-size:8px;font-weight:700}}td.off .dl{{color:#b45309}}td.fix .dl{{color:#15803d}}
.cap{{font-size:11.5px;color:#64748b;margin-top:8px}}
.leg{{display:flex;gap:16px;font-size:11.5px;color:#475569;margin-top:6px}}.leg i{{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:middle;margin-right:4px}}
</style></head><body><div class="wrap">
<h1>Los dos cuadros, lado a lado</h1>
<p class="sub">Misma PD por casilla (banda&times;nodo), con la <b>RD</b> real debajo. Arriba la <b>Platt general</b>, abajo la <b>calibrada por nodo</b>. Marcadas: las 5 casillas donde la general se desv&iacute;a (bordes) y c&oacute;mo quedan al calibrar por nodo.</p>
<div class="cmp">
<div class="stat a"><div class="big">{mdg:.2f} pp</div><div class="lab">Platt general &mdash; desv&iacute;o medio PD vs RD (m&aacute;x {mxg:.1f} pp)</div></div>
<div class="stat b"><div class="big">{mdn:.2f} pp</div><div class="lab">Calibrada por nodo &mdash; desv&iacute;o medio PD vs RD (m&aacute;x {mxn:.1f} pp)</div></div>
</div>
<div class="panel"><h2>A &middot; Platt GENERAL <span style="color:#b45309;font-weight:600">(sin calibrar por nodo)</span></h2>
<p class="h2s">Una sola curva pd_raw&rarr;riesgo para los tres nodos + &delta; de nivel por celda.</p>
{grid(PG, 'off')}
<div class="leg"><span><i style="background:#fff;outline:2px dashed #d97706;outline-offset:-2px"></i>casilla desviada (n&uacute;m = brecha pp)</span></div></div>
<div class="panel"><h2>B &middot; Calibrada POR NODO</h2>
<p class="h2s">Cada nodo con su propia forma (isot&oacute;nica N1/N3, Platt N2).</p>
{grid(PN, 'fix')}
<div class="leg"><span><i style="background:#fff;outline:2px solid #16a34a;outline-offset:-2px"></i>misma casilla, ya cerrada</span></div></div>
<p class="cap"><b>Lectura:</b> las dos versiones son casi el mismo cuadro (el &delta; por celda ancla el nivel en ambas). La &uacute;nica diferencia son las <b>5 casillas de bandas extremas</b> (sobre todo <b>N1-Rechazo: +2.9pp &rarr; casi 0</b>): la general las desv&iacute;a unos pp, por-nodo las cierra. Afinado fino del intra &mdash; el Gini no cambia.</p>
</div></body></html>'''
open(os.path.join(ROOT, 'outputs/equiriesgo_2cuadros_ec.html'), 'w', encoding='utf-8').write(html)
print('-> outputs/equiriesgo_2cuadros_ec.html')
