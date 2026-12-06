# -*- coding: utf-8 -*-
"""Mismo cuadro con la PD de la PLATT GENERAL (global, sin calibrar por nodo).
Cada casilla: PD global grande + RD chica; marca donde la general se desvia (esquinas)."""
import os, json
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(os.path.join(ROOT, 'outputs/json/_intra_nodo.json')))
RD, PG, PN = J['RD'], J['PG'], J['PN']
BANDS = ['G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7', 'Rech']; NODOS = ['NODO 1', 'NODO 2', 'NODO 3']
SUB = {'NODO 1': 'con inmueble', 'NODO 2': 'mixto', 'NODO 3': 'sin inmueble'}
nn = lambda x: (x is not None and not (isinstance(x, float) and np.isnan(x)))


def color(v):
    t = min(max(v, 0), 21) / 21.0; h = 130 * (1 - t)
    return 'hsl(%d,72%%,86%%)' % h


# flag: donde la general se desvia notable de la RD (rel>=12% o abs>=1pp)
def off(pd, rd):
    return nn(pd) and nn(rd) and rd > 0 and (abs(pd / rd - 1) >= 0.12 or abs(pd - rd) >= 1.0)


flagged = [(n, b) for n in NODOS for b in BANDS if off(PG[n][b], RD[n][b])]
mdg = np.mean([abs(PG[n][b] - RD[n][b]) for n in NODOS for b in BANDS if nn(RD[n][b])])
mdn = np.mean([abs(PN[n][b] - RD[n][b]) for n in NODOS for b in BANDS if nn(RD[n][b])])
th = ''.join('<th>%s</th>' % b for b in BANDS)
rows = ''
for nd in NODOS:
    cells = ''
    for b in BANDS:
        v = PG[nd][b]; rd = RD[nd][b]
        if not nn(v): cells += '<td>&ndash;</td>'; continue
        fl = off(v, rd); dpp = v - rd
        badge = ('<span class="dl">%+.1f</span>' % dpp) if fl else ''
        cells += ('<td class="%s" style="background:%s"><span class="pd">%.1f</span>'
                  '<span class="rd">RD %.1f</span>%s</td>' % ('off' if fl else '', color(v), v, rd, badge))
    rows += '<tr><th class="rh">%s<span>%s</span></th>%s</tr>' % (nd, SUB[nd], cells)
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PD Platt general por casilla</title><style>
:root{{--bg:#f6f7f9;--pnl:#fff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:820px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:20px;margin:0 0 3px}}.sub{{color:var(--mut);margin:0 0 18px;max-width:74ch}}
.panel{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:18px}}
table{{border-collapse:separate;border-spacing:3px;width:100%;font-variant-numeric:tabular-nums}}
th,td{{padding:6px 4px;text-align:center;border-radius:5px;position:relative}}
thead th{{color:#94a3b8;font-weight:600;font-size:11px;background:transparent}}
.rh{{text-align:left;white-space:nowrap;font-weight:650;padding-right:10px}}.rh span{{display:block;font-weight:400;font-size:10.5px;color:var(--mut)}}
td .pd{{display:block;font-size:13px;font-weight:700;color:#0f172a}}td .rd{{display:block;font-size:9.5px;color:#475569;opacity:.75;margin-top:1px}}
td.off{{outline:2.5px dashed #d97706;outline-offset:-2px}}
td .dl{{position:absolute;top:1px;right:2px;font-size:8.5px;font-weight:700;color:#b45309}}
.cap{{font-size:12px;color:#64748b;margin-top:8px}}
.pts{{margin:16px 0 0;display:grid;gap:10px}}
.pt{{display:flex;gap:10px;align-items:flex-start;font-size:13px}}.pt .n{{flex:none;width:22px;height:22px;border-radius:50%;background:#fef3c7;color:#b45309;font-weight:700;display:flex;align-items:center;justify-content:center;font-size:12px}}
.pt b{{color:var(--ink)}}
</style></head><body><div class="wrap">
<h1>El mismo cuadro, pero con la Platt GENERAL (sin calibrar por nodo)</h1>
<p class="sub">N&uacute;mero grande = <b>PD de la Platt global</b> (una sola forma para los tres nodos + &delta; de nivel por celda); debajo, la <b>RD</b> real. Borde <b style="color:#d97706">naranja punteado</b> = casillas donde la general <b>se desv&iacute;a</b> de la RD (&ge;12% relativo &oacute; &ge;1pp); el n&uacute;mero chico arriba es la brecha en pp.</p>
<div class="panel">
<table><thead><tr><th></th>{th}</tr></thead><tbody>{rows}</tbody></table>
<p class="cap">Desv&iacute;o medio PD vs RD: <b>{mdg:.2f} pp</b> (Platt general) &middot; {mdn:.2f} pp (calibrada por nodo). Casillas marcadas: <b>{len(flagged)}</b> de 24.</p>
<div class="pts">
<div class="pt"><span class="n">1</span><div>La Platt general <b>tambi&eacute;n queda bastante calibrada</b>: el <b>&delta; por celda</b> (ti&times;nodo) ancla el <b>nivel</b>, as&iacute; que la mayor&iacute;a de casillas siguen PD&asymp;RD. No es que la general est&eacute; "mal".</div></div>
<div class="pt"><span class="n">2</span><div>La diferencia es la <b>forma</b>: la general usa <b>una sola curva</b> pd_raw&rarr;riesgo para los tres nodos. Donde la forma real del nodo difiere &mdash; las casillas <b style="color:#d97706">naranjas</b> (t&iacute;picamente bandas extremas de N1 y N3) &mdash; la PD se despega de la RD unos pocos pp.</div></div>
<div class="pt"><span class="n">3</span><div>Calibrar por nodo le da a cada nodo <b>su propia forma</b> &rarr; esas casillas naranjas se cierran. El desv&iacute;o medio baja de <b>{mdg:.2f}</b> a <b>{mdn:.2f} pp</b>. Es un <b>afinado fino</b>, no un arreglo de algo roto: el ordenamiento (Gini) no cambia.</div></div>
</div>
<p class="cap" style="margin-top:14px"><b>En simple:</b> la Platt general ya te deja el cuadro casi igual al de RD; calibrar por nodo solo aprieta las esquinas donde la forma de un nodo se aparta de la forma promedio.</p>
</div></div></body></html>'''
open(os.path.join(ROOT, 'outputs/equiriesgo_pd_global_ec.html'), 'w', encoding='utf-8').write(html)
print('-> outputs/equiriesgo_pd_global_ec.html | flagged=%d %s | med global %.2f vs nodo %.2f' % (len(flagged), flagged, mdg, mdn))
