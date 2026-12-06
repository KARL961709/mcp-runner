# -*- coding: utf-8 -*-
"""Evolutivo historico de la version CALIBRADA POR NODO (iso N1/N3, Platt N2).
Mes a mes 202311->forward: PD por-nodo (azul) vs PD global actual (gris) vs RD madura+proy V1.
4 paneles (agregado + 3 nodos). Ademas backtest forward por nodo (antes/despues)."""
import os, glob, json, warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
import sys; sys.path.insert(0, '.'); sys.path.insert(0, 'src')
import calibradores as K
Phi, Phinv = norm.cdf, norm.ppf; clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open('outputs/json/coeficientes_finales.json')); g = co['globales']; LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']
ftm = pd.read_csv('outputs/csv/coef_ft_mes.csv', dtype={'codmes': str}).set_index('codmes')['ft']
paths = glob.glob('../Reproceso/ecvc_fit/*'); d = pd.concat([pd.read_parquet(p) for p in paths if os.path.isfile(p)], ignore_index=True); d['codmes'] = d.codmes.astype(str)
d = d[(d.flg_ibk == 1) & (d.flg_clean == 1) & d.pd_raw.notna()].copy(); d['pr'] = d.pd_raw.astype(float); d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
NODOS = ['NODO 1', 'NODO 2', 'NODO 3']; BEST = {'NODO 1': 'isotonica', 'NODO 2': 'platt', 'NODO 3': 'isotonica'}
fit = d[(d.codmes >= '202311') & (d.codmes <= '202507') & d.target_12m.notna()].copy(); fit['y'] = fit.target_12m.astype(float)


def zc(design):
    z = np.zeros(len(d))
    if design == 'global':
        fc, ac = K.CALIBS['platt']; par = fc(fit.pr.values, fit.y.values); z = Phinv(clp(ac(d.pr.values, par)))
    else:
        for nd in NODOS:
            fc, ac = K.CALIBS[BEST[nd]]; ftn = fit[fit.nodo == nd]; par = fc(ftn.pr.values, ftn.y.values); m = (d.nodo == nd).values; z[m] = Phinv(clp(ac(d.pr.values[m], par)))
    return z


def pdcal(design):
    d['zc'] = zc(design); fc = d[(d.codmes >= '202311') & (d.codmes <= '202507') & d.target_12m.notna()].copy(); fc['y'] = fc.target_12m.astype(float)
    dl = {}
    for k, s in fc.groupby(['tipo_ingreso', 'nodo']): dl[k] = brentq(lambda x: Phi((s.zc.values + x + LAM * s.ft.values) / SR).mean() - s.y.mean(), -9, 9, xtol=1e-9)
    return Phi((d.zc + np.array([dl.get((t, n), 0) for t, n in zip(d.tipo_ingreso, d.nodo)]) + LAM * d.ft) / SR)


d['pd_g'] = pdcal('global'); d['pd_n'] = pdcal('pernodo')
matw = fit; f6 = matw.target_12m.astype(float).mean() / matw.target_06m.astype(float).mean(); f9 = matw.target_12m.astype(float).mean() / matw.target_09m.astype(float).mean()
def o12(r):
    if pd.notna(r.target_12m): return float(r.target_12m)
    if pd.notna(r.target_09m): return float(r.target_09m) * f9
    if pd.notna(r.target_06m): return float(r.target_06m) * f6
    return np.nan
d['o12'] = d.apply(o12, axis=1)
# backtest forward por nodo (202508-510): global vs por-nodo
print('backtest forward 202508-202510 (PD/RD-obs-1):')
for lab, col in [('global', 'pd_g'), ('por-nodo', 'pd_n')]:
    line = '  %-9s|' % lab
    for nd in ['AGREGADO'] + NODOS:
        sub = d if nd == 'AGREGADO' else d[d.nodo == nd]; bt = sub[(sub.codmes >= '202508') & (sub.codmes <= '202510') & sub.o12.notna()]
        line += ' %s=%+.0f%%' % (nd.replace('NODO ', 'N'), (bt[col].mean() / bt.o12.mean() - 1) * 100)
    print(line)


def serie(sub):
    mat = sub[sub.codmes <= '202507']; curve = {m: float(mat['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}; fX = {m: (curve[12] / curve[m] if curve[m] > 0 else 1.0) for m in range(1, 13)}
    rows = []
    for c, gc in sub[sub.codmes >= '202311'].groupby('codmes'):
        r = dict(codmes=c, pg=float(gc.pd_g.mean()), pn=float(gc.pd_n.mean()))
        if gc.target_12m.notna().mean() > 0.5: r['rd'], r['tipo'] = float(gc.target_12m.astype(float).mean()), 'mad'
        else:
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)
            r['rd'], r['tipo'] = (min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.5), ('proy' if mm >= 9 else 'proy_lo')) if mm >= 6 else (np.nan, 'no')
        rows.append(r)
    return pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)


def chart(sub, big=False):
    s = serie(sub); m = len(s); w = 920 if big else 300; h = 300 if big else 178; pl, pb, pt = 44, 22, 14; ymx = 0.20
    xs = list(s.codmes); mx = lambda i: pl + (w - pl - 8) * i / (m - 1); my = lambda v: pt + (h - pt - pb) * (1 - min(v, ymx) / ymx)
    fe = int(s.index[s.tipo == 'mad'][-1]); xf = mx(fe)
    def pth(col, lo, hi): return 'M' + ' L'.join('%.1f,%.1f' % (mx(i), my(s[col].iloc[i])) for i in range(lo, hi + 1) if pd.notna(s[col].iloc[i]))
    md = ''.join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#0f766e"/>' % (mx(i), my(s.rd.iloc[i]), 2.8 if big else 2.1) for i in range(m) if s.tipo.iloc[i] == 'mad' and pd.notna(s.rd.iloc[i]))
    pvi = [i for i in range(m) if s.tipo.iloc[i] in ('proy', 'proy_lo') and pd.notna(s.rd.iloc[i])]
    pv = ''.join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fff" stroke="#0f766e" stroke-width="1.3"/>' % (mx(i), my(s.rd.iloc[i]), 2.8 if big else 2.1) for i in pvi)
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef2f7"/><text x="%d" y="%.1f" class="ax">%d%%</text>' % (pl, my(v), w - 4, my(v), pl - 6, my(v) + 3, v * 100) for v in ([0.05, 0.10, 0.15, 0.20] if big else [0.05, 0.10, 0.15]))
    xl = ''.join('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (mx(i), h - 7, xs[i][2:4] + "'" + xs[i][4:6]) for i in range(0, m, 4 if big else 6))
    return (f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto">{grid}'
            f'<rect x="{pl}" y="{pt}" width="{xf-pl:.0f}" height="{h-pt-pb}" fill="#0f766e" opacity="0.04"/><line x1="{xf:.1f}" y1="{pt}" x2="{xf:.1f}" y2="{h-pb}" stroke="#cbd5e1" stroke-dasharray="3 3"/>'
            f'<path d="{pth("pg",0,m-1)}" fill="none" stroke="#94a3b8" stroke-width="1.6" stroke-dasharray="5 4"/>'
            f'<path d="{pth("pn",0,fe)}" fill="none" stroke="#1d4ed8" stroke-width="{2.6 if big else 2}"/><path d="{pth("pn",fe,m-1)}" fill="none" stroke="#3b82f6" stroke-width="2" stroke-dasharray="1 3"/>{md}{pv}{xl}</svg>')


AG = chart(d, True); N = {nd: chart(d[d.nodo == nd]) for nd in NODOS}
lg = ('<div class="lg"><span><i class="l" style="border-color:#1d4ed8"></i>PD calibrada por nodo</span>'
      '<span><i class="l" style="border-color:#94a3b8;border-top-style:dashed"></i>PD global (actual)</span>'
      '<span><i class="d" style="background:#0f766e"></i>RD madura</span>'
      '<span><i class="o"></i>RD proyectada V1</span></div>')
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Evolutivo PD por nodo</title><style>
:root{{--bg:#f6f7f9;--pnl:#fff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:1000px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:21px;margin:0 0 3px;letter-spacing:-.01em}}.sub{{color:var(--mut);margin:0 0 16px;max-width:74ch}}
.panel{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:16px;margin:12px 0}}h2{{font-size:13px;margin:0 0 8px;color:#334155;text-transform:uppercase;letter-spacing:.04em}}
.three{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}@media(max-width:680px){{.three{{grid-template-columns:1fr}}}}
.ax{{fill:#94a3b8;font-size:9px;font-variant-numeric:tabular-nums}}.t{{font-weight:650;font-size:13px;margin-bottom:2px}}
.lg{{display:flex;gap:16px;font-size:11.5px;color:var(--mut);flex-wrap:wrap;margin-top:8px}}
.lg i.l{{display:inline-block;width:18px;height:0;border-top-width:2.6px;border-top-style:solid;vertical-align:middle;margin-right:5px}}
.lg i.d{{display:inline-block;width:9px;height:9px;border-radius:50%;background:#0f766e;vertical-align:middle;margin-right:5px}}
.lg i.o{{display:inline-block;width:9px;height:9px;border-radius:50%;background:#fff;border:1.3px solid #0f766e;vertical-align:middle;margin-right:5px}}
.tag{{font-size:11px;font-weight:600;padding:2px 7px;border-radius:6px}}.ok{{background:#dcfce7;color:#166534}}.wn{{background:#fef3c7;color:#92400e}}
.note{{font-size:12.5px;color:#475569;margin-top:8px}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; evolutivo hist&oacute;rico: PD calibrada por nodo</h1>
<p class="sub">Mes a mes (202311 &rarr; forward). L&iacute;nea <b style="color:#1d4ed8">azul</b> = PD si calibramos <b>por nodo</b> (isot&oacute;nica en N1/N3, Platt en N2); <b style="color:#94a3b8">gris punteada</b> = PD global actual. Puntos verdes = RD madura, huecos = RD proyectada V1. La franja sombreada y la l&iacute;nea vertical marcan el fin de la ventana madura (202507).</p>
<div class="panel"><h2>Agregado</h2>{AG}{lg}
<p class="note">Al nivel agregado las dos versiones casi se superponen (mismo ancla, mismo &lambda;, misma ft): calibrar por nodo <b>no mueve el total</b>, redistribuye <i>dentro</i> de cada nodo/banda. La diferencia se ve en los paneles por nodo.</p></div>
<div class="panel"><h2>Por nodo</h2><div class="three">
<div><div class="t">NODO 1</div>{N['NODO 1']}</div>
<div><div class="t">NODO 2</div>{N['NODO 2']}</div>
<div><div class="t">NODO 3</div>{N['NODO 3']}</div>
</div>{lg}
<p class="note">Donde la azul se despega de la gris es donde la calibraci&oacute;n por nodo corrige el nivel para seguir mejor a la RD de ese nodo. El <b>forward</b> (punteado) hereda el mismo ramp de ft&times;&lambda; en ambas versiones &mdash; el sesgo forward de NODO 2 es un tema aparte (overlay), ortogonal a esta capa intra.</p></div>
</div></body></html>'''
open('outputs/evolutivo_nodo_ec.html', 'w', encoding='utf-8').write(html)
print('-> outputs/evolutivo_nodo_ec.html')
