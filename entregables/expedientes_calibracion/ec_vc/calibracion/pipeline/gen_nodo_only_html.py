# -*- coding: utf-8 -*-
"""Grafico: calibracion SOLO nodo (3) vs ti x nodo (6). Por nodo se ven casi iguales (ambos anclan
el nodo); la diferencia real esta en las CELDAS DEP/NO_DEP. Muestra 3 paneles por nodo + barras |EC| por celda."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_ecvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']; A, B = co['calibrador']['A'], co['calibrador']['B']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B))); d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
fit = d[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()].copy(); fit['y'] = fit.target_12m.astype(float)


def solve(gb):
    o = {}
    for k, s in fit.groupby(gb):
        o[k] = brentq(lambda x: Phi((s.zc.values + x + LAM * s.ft.values) / SR).mean() - s.y.mean(), -9, 9, xtol=1e-9)
    return o


dl6 = solve(['tipo_ingreso', 'nodo']); dl3 = solve('nodo')
d['pd6'] = Phi((d.zc + np.array([dl6[(t, n)] for t, n in zip(d.tipo_ingreso, d.nodo)]) + LAM * d.ft) / SR)
d['pd3'] = Phi((d.zc + d.nodo.map(dl3).values + LAM * d.ft) / SR)
fXn = {}
for nd in ['NODO 1', 'NODO 2', 'NODO 3']:
    mn = d[(d.nodo == nd) & (d.codmes <= C.MATURE_FIN)]
    cv = {m: float(mn['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}
    fXn[nd] = {m: (cv[12] / cv[m] if cv[m] > 0 else 1.0) for m in range(1, 13)}


def serie(nd):
    sn = d[d.nodo == nd]; rows = []
    for c, gc in sn.groupby('codmes'):
        r = dict(codmes=c, pd6=float(gc.pd6.mean()), pd3=float(gc.pd3.mean()))
        if gc.target_12m.notna().mean() > 0.5:
            r['rd'], r['tipo'] = float(gc.target_12m.astype(float).mean()), 'mad'
        else:
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)
            r['rd'], r['tipo'] = (min(float(gc['target_%02dm' % mm].astype(float).mean()) * fXn[nd][mm], 0.5), 'proy') if mm >= 9 else (np.nan, 'no')
        rows.append(r)
    return pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)


def chart(nd):
    s = serie(nd); m = len(s); w, h, pl, pb, pt = 300, 175, 30, 20, 24; ymx = 0.17
    xs = list(s.codmes); mx = lambda i: pl + (w - pl - 6) * i / (m - 1); my = lambda v: pt + (h - pt - pb) * (1 - min(v, ymx) / ymx)
    fe = int(s.index[s.tipo == 'mad'][-1]); xf = mx(fe)
    def pth(col, lo, hi):
        return 'M' + ' L'.join('%.1f,%.1f' % (mx(i), my(s[col].iloc[i])) for i in range(lo, hi + 1) if pd.notna(s[col].iloc[i]))
    md = ''.join('<circle cx="%.1f" cy="%.1f" r="2.3" fill="#0f766e"/>' % (mx(i), my(s.rd.iloc[i])) for i in range(m) if s.tipo.iloc[i] == 'mad' and pd.notna(s.rd.iloc[i]))
    pv = ''.join('<circle cx="%.1f" cy="%.1f" r="2.3" fill="#fff" stroke="#0f766e" stroke-width="1.2"/>' % (mx(i), my(s.rd.iloc[i])) for i in range(m) if s.tipo.iloc[i] == 'proy' and pd.notna(s.rd.iloc[i]))
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef"/>' % (pl, my(v), w - 4, my(v)) for v in [0.05, 0.10, 0.15])
    xl = ''.join('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (mx(i), h - 7, xs[i][2:4] + "'" + xs[i][4:6]) for i in range(0, m, 6))
    return (f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto">{grid}'
            f'<rect x="{pl}" y="{pt}" width="{xf-pl:.0f}" height="{h-pt-pb}" fill="#0f766e" opacity="0.04"/>'
            f'<path d="{pth("pd6",0,m-1)}" fill="none" stroke="#1e3a8a" stroke-width="2.3"/>'
            f'<path d="{pth("pd3",0,m-1)}" fill="none" stroke="#f59e0b" stroke-width="1.6" stroke-dasharray="4 3"/>{md}{pv}{xl}</svg>')


# |EC| por celda bajo nodo-only vs ti x nodo
fp = d[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()]
cellrows = []
for (t, n), s in fp.groupby(['tipo_ingreso', 'nodo']):
    rd = s.target_12m.astype(float).mean()
    ec6 = abs(s.pd6.mean() / rd - 1) * 100
    ec3 = abs(s.pd3.mean() / rd - 1) * 100
    cellrows.append((f'{t}|{n}', rd, ec6, ec3))
maxec = max(r[3] for r in cellrows)
bars = ''
for lab, rd, ec6, ec3 in cellrows:
    w3 = ec3 / 20 * 100; w6 = ec6 / 20 * 100
    bars += (f'<div style="margin:5px 0"><div style="font-size:11px;color:#475569">{lab} (RD {rd*100:.1f}%)</div>'
             f'<div style="display:flex;align-items:center;gap:6px"><div style="height:9px;width:{w3:.0f}%;background:#dc2626;border-radius:2px"></div>'
             f'<span style="font-size:11px;color:#dc2626">nodo-only {ec3:.1f}%</span></div>'
             f'<div style="display:flex;align-items:center;gap:6px"><div style="height:9px;width:{max(w6,0.5):.0f}%;background:#16a34a;border-radius:2px"></div>'
             f'<span style="font-size:11px;color:#16a34a">ti x nodo {ec6:.1f}%</span></div></div>')

html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nodo-only vs ti x nodo</title><style>
body{{margin:0;background:#f7f8fa;color:#0f172a;font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:960px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:21px;margin:0 0 2px}}.sub{{color:#64748b;margin:0 0 16px}}
.panel{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:18px;margin:14px 0}}h2{{font-size:15px;margin:0 0 10px}}
.three{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}.two{{display:grid;grid-template-columns:1.1fr .9fr;gap:20px}}@media(max-width:640px){{.three,.two{{grid-template-columns:1fr}}}}
.ax{{fill:#94a3b8;font-size:9px}}.t{{font-weight:600;font-size:13px;margin-bottom:2px}}
.lg{{display:flex;gap:16px;font-size:12px;color:#64748b;flex-wrap:wrap;margin-top:6px}}
.sw{{display:inline-block;width:20px;height:0;border-top-width:3px;border-top-style:solid;vertical-align:middle;margin-right:5px}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; calibracion SOLO nodo vs ti &times; nodo</h1>
<p class="sub">Por nodo casi coinciden (ambos anclan el nodo). La diferencia real esta en las celdas DEP/NO_DEP.</p>
<div class="panel"><h2>Por nodo &mdash; ti&times;nodo (azul) vs solo-nodo (naranja)</h2>
<div class="three">
<div><div class="t">NODO 1</div>{chart('NODO 1')}</div>
<div><div class="t">NODO 2</div>{chart('NODO 2')}</div>
<div><div class="t">NODO 3</div>{chart('NODO 3')}</div></div>
<div class="lg"><span><span class="sw" style="border-color:#1e3a8a"></span>ti&times;nodo (6)</span>
<span><span class="sw" style="border-color:#f59e0b;border-top-style:dashed"></span>solo nodo (3)</span>
<span><span style="color:#0f766e">&#9679;</span> RD madura</span><span><span style="color:#0f766e">&#9711;</span> RD proy. V1</span></div>
<p style="color:#64748b;font-size:12px;margin-top:8px">Las dos lineas casi se pisan: al agregar por nodo, ambos calibradores anclan el mismo nivel de nodo. <b>Por eso "en nodos" nodo-only parece igual</b> &mdash; y no arregla NODO 2 (su desvio no es de segmentacion).</p></div>
<div class="panel"><h2>Donde se rompe: |EC| por CELDA (ti &times; nodo)</h2>
<div class="two"><div>{bars}</div>
<div style="color:#64748b;font-size:13px"><b>El costo escondido:</b> solo-nodo pone un mismo &delta; a DEP y NO_DEP dentro del nodo, pero tienen RD distinta &rarr; cada celda se descalibra (barras rojas, hasta {maxec:.0f}%). ti&times;nodo las ancla exactas (verde ~0). <br><br>Ademas el Gini baja (within-mes 0.3439 &rarr; 0.3419) porque se pierde la separacion DEP/NO_DEP.<br><br><b>Conclusion:</b> nodo-only se ve bien "en nodos" pero descalibra las celdas y no mejora NODO 2. Se mantiene ti&times;nodo.</div></div></div>
</div></body></html>'''
open(os.path.join(ROOT, 'outputs', 'nodo_only_ec.html'), 'w', encoding='utf-8').write(html)
print('|EC| celda max nodo-only=%.1f%% | ti x nodo=0%%' % maxec)
print('-> outputs/nodo_only_ec.html')