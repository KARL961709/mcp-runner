# -*- coding: utf-8 -*-
"""Mismo cuadro que el de RD pero con PD calibrada (por nodo). Cada casilla: PD grande + RD chica.
Muestra que la PD reproduce el riesgo real por casilla -> PD equi-riesgo."""
import os, json
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(os.path.join(ROOT, 'outputs/json/_intra_nodo.json')))
RD, PG, PN = J['RD'], J['PG'], J['PN']
BANDS = ['G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7', 'Rech']; NODOS = ['NODO 1', 'NODO 2', 'NODO 3']
SUB = {'NODO 1': 'con inmueble', 'NODO 2': 'mixto', 'NODO 3': 'sin inmueble'}
nn = lambda x: (x is not None and not (isinstance(x, float) and np.isnan(x)))
PD = PN  # headline = PD calibrada por nodo (la mas ajustada); ver nota sobre global


def color(v):
    t = min(max(v, 0), 21) / 21.0; h = 130 * (1 - t)
    return 'hsl(%d,72%%,86%%)' % h


ISO = {('NODO 1', 'G5'), ('NODO 2', 'G4'), ('NODO 3', 'G4')}
mdg = np.mean([abs(PG[n][b] - RD[n][b]) for n in NODOS for b in BANDS if nn(RD[n][b])])
mdn = np.mean([abs(PN[n][b] - RD[n][b]) for n in NODOS for b in BANDS if nn(RD[n][b])])
th = ''.join('<th>%s</th>' % b for b in BANDS)
rows = ''
for nd in NODOS:
    cells = ''
    for b in BANDS:
        v = PD[nd][b]; rd = RD[nd][b]; iso = 'iso' if (nd, b) in ISO else ''
        cells += ('<td class="%s" style="background:%s"><span class="pd">%.1f</span>'
                  '<span class="rd">RD %.1f</span></td>' % (iso, color(v), v, rd)) if nn(v) else '<td>&ndash;</td>'
    rows += '<tr><th class="rh">%s<span>%s</span></th>%s</tr>' % (nd, SUB[nd], cells)
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PD calibrada por casilla</title><style>
:root{{--bg:#f6f7f9;--pnl:#fff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:820px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:20px;margin:0 0 3px}}.sub{{color:var(--mut);margin:0 0 18px;max-width:72ch}}
.panel{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:18px}}
table{{border-collapse:separate;border-spacing:3px;width:100%;font-variant-numeric:tabular-nums}}
th,td{{padding:6px 4px;text-align:center;border-radius:5px}}
thead th{{color:#94a3b8;font-weight:600;font-size:11px;background:transparent}}
.rh{{text-align:left;white-space:nowrap;font-weight:650;padding-right:10px}}.rh span{{display:block;font-weight:400;font-size:10.5px;color:var(--mut)}}
td .pd{{display:block;font-size:13px;font-weight:700;color:#0f172a}}td .rd{{display:block;font-size:9.5px;color:#475569;opacity:.75;margin-top:1px}}
td.iso{{outline:2.5px solid #1d4ed8;outline-offset:-2px}}
.cap{{font-size:12px;color:#64748b;margin-top:8px}}
.pts{{margin:16px 0 0;display:grid;gap:10px}}
.pt{{display:flex;gap:10px;align-items:flex-start;font-size:13px}}.pt .n{{flex:none;width:22px;height:22px;border-radius:50%;background:#eef2ff;color:#1d4ed8;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:12px}}
.pt b{{color:var(--ink)}}
.k{{background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:6px 10px;font-size:12.5px;color:#1e3a8a;display:inline-block;margin-top:4px}}
</style></head><body><div class="wrap">
<h1>El mismo cuadro, pero con la PD calibrada</h1>
<p class="sub">N&uacute;mero grande = <b>PD calibrada</b> (por nodo) de esa casilla; debajo, en chico, la <b>RD</b> real. Mismo color = riesgo (verde bajo &rarr; rojo alto). Comparalo con el cuadro de RD: es <b>casi id&eacute;ntico</b>.</p>
<div class="panel">
<table><thead><tr><th></th>{th}</tr></thead><tbody>{rows}</tbody></table>
<p class="cap">Recuadro azul = casillas iso-riesgo (~8%) en bandas/nodos distintos. Desv&iacute;o medio PD vs RD: <b>{mdn:.2f} pp</b> (por-nodo) &middot; {mdg:.2f} pp (global actual).</p>
<div class="pts">
<div class="pt"><span class="n">1</span><div>En cada casilla la <b>PD (grande) &asymp; RD (chica)</b>: la calibraci&oacute;n hace que la PD <b>reproduzca el riesgo real</b> de cada banda&times;nodo. <b>Eso es equi-riesgo en la PD</b> &mdash; PD igual = riesgo real igual.</div></div>
<div class="pt"><span class="n">2</span><div>La <b>columna</b> (una banda G) sigue <b>sin ser de un solo color</b> &mdash; y est&aacute; bien: la PD dice la verdad, que un G3 con inmueble (verde) es menos riesgoso que un G3 sin inmueble (naranja). La PD <b>no borra</b> el nodo, lo <b>refleja</b>.</div></div>
<div class="pt"><span class="n">3</span><div>El riesgo igual corre en <b>diagonal</b>: <span class="k">PD(G5, con inmueble) &asymp; PD(G4, sin inmueble) &asymp; ~8%</span>. La PD lee la <b>casilla</b> (banda + nodo), no la banda sola. Por eso el n&uacute;mero honesto para decidir es la PD.</div></div>
</div>
<p class="cap" style="margin-top:14px"><b>En simple:</b> el cuadro de PD es el reflejo del de RD. La PD no vuelve equi-riesgo a la banda G (imposible: mezcla personas distintas) &mdash; vuelve equi-riesgo a <b>la PD misma</b>, que ya combina score + nodo. Eso es exactamente lo que tu modelo entrega.</p>
</div></div></body></html>'''
open(os.path.join(ROOT, 'outputs/equiriesgo_pd_ec.html'), 'w', encoding='utf-8').write(html)
print('-> outputs/equiriesgo_pd_ec.html  (desvio medio PD-RD: por-nodo %.2fpp | global %.2fpp)' % (mdn, mdg))
