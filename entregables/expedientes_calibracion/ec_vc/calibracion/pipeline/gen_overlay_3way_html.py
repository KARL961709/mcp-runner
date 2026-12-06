# -*- coding: utf-8 -*-
"""Compara 3 escenarios de overlay forward NODO-2: SIN / PARCIAL / COMPLETO. Parcial = fraccion del
shift que deja el agregado forward levemente conservador (~+1-2%). Mature intacto en los 3. Grafico + tabla."""
import os, glob, json, warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
import sys; sys.path.insert(0, '.'); sys.path.insert(0, 'src')
import calibradores as K
Phi, Phinv = norm.cdf, norm.ppf; clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open('outputs/json/coeficientes_finales.json')); g = co['globales']; LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']; A, B = co['calibrador']['A'], co['calibrador']['B']
DG = co['delta_global']; DEL = {(x['tipo_ingreso'], x['nodo']): x['delta'] for x in co['deltas']}
ftm = pd.read_csv('outputs/csv/coef_ft_mes.csv', dtype={'codmes': str}).set_index('codmes')['ft']
paths = glob.glob('../Reproceso/ecvc_fit/*'); d = pd.concat([pd.read_parquet(p) for p in paths if os.path.isfile(p)], ignore_index=True); d['codmes'] = d.codmes.astype(str)
d = d[(d.flg_ibk == 1) & (d.flg_clean == 1) & d.pd_raw.notna()].copy()
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B))); d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
fit = d[(d.codmes <= '202507') & d.target_12m.notna()]
f6 = fit.target_12m.astype(float).mean() / fit.target_06m.astype(float).mean(); f9 = fit.target_12m.astype(float).mean() / fit.target_09m.astype(float).mean()
def obs12(r):
    if pd.notna(r.target_12m): return float(r.target_12m)
    if pd.notna(r.target_09m): return float(r.target_09m) * f9
    if pd.notna(r.target_06m): return float(r.target_06m) * f6
    return np.nan
d['o12'] = d.apply(obs12, axis=1)
base = np.array([DEL.get((t, n), DG) for t, n in zip(d.tipo_ingreso, d.nodo)])
d['pd0'] = Phi((d.zc + base + LAM * d.ft) / SR)
# shift completo por celda NODO 2 (centra forward observado 202508-202601)
DFWD = {}
for k in [('DEP', 'NODO 2'), ('NO_DEP', 'NODO 2')]:
    fw = d[(d.tipo_ingreso == k[0]) & (d.nodo == k[1]) & (d.codmes >= '202508') & (d.codmes <= '202601') & d.o12.notna()]
    DFWD[k] = brentq(lambda x: Phi((fw.zc.values + DEL[k] + x + LAM * fw.ft.values) / SR).mean() - fw.o12.mean(), -9, 9, xtol=1e-9)


def apply_w(w):
    pd_ = d['pd0'].copy()
    for k in [('DEP', 'NODO 2'), ('NO_DEP', 'NODO 2')]:
        msk = (d.tipo_ingreso == k[0]) & (d.nodo == k[1]) & (d.codmes >= '202508')
        pd_[msk] = Phi((d.loc[msk, 'zc'] + DEL[k] + w * DFWD[k] + LAM * d.loc[msk, 'ft']) / SR)
    return pd_


def fwd_ec(pd_, sub_mask):
    bt = d[sub_mask & (d.codmes >= '202508') & (d.codmes <= '202510') & d.o12.notna()]
    return (pd_[bt.index].mean() / bt.o12.mean() - 1) * 100


# barrido w -> agregado ~+1.5%
allmask = pd.Series(True, index=d.index)
print('w   | agg  N2  (fwd|EC|)')
best = (None, 9)
for w in [0, 0.3, 0.4, 0.5, 0.6, 0.7, 0.85, 1.0]:
    p = apply_w(w); agg = fwd_ec(p, allmask); n2 = fwd_ec(p, d.nodo == 'NODO 2')
    print('%.2f | %+.0f%% %+.0f%%' % (w, agg, n2))
    if 0.5 <= agg <= 2.5 and abs(agg - 1.5) < best[1]: best = (w, abs(agg - 1.5))
wpar = best[0] if best[0] is not None else 0.5
print('>>> PARCIAL w=%.2f' % wpar)
d['pdP'] = apply_w(wpar); d['pdF'] = apply_w(1.0)

# tabla 3 escenarios
print('\n%-10s %6s %6s %6s %6s %10s' % ('escenario', 'AGG', 'N1', 'N2', 'N3', 'ancla-mad'))
for lab, col in [('SIN', 'pd0'), ('PARCIAL', 'pdP'), ('COMPLETO', 'pdF')]:
    m = d[(d.codmes >= '202311') & (d.codmes <= '202507') & d.target_12m.notna()]
    row = '%-10s' % lab
    for nd in ['AGREGADO', 'NODO 1', 'NODO 2', 'NODO 3']:
        row += ' %+5.0f%%' % fwd_ec(d[col], allmask if nd == 'AGREGADO' else (d.nodo == nd))
    row += ' %10.4f' % m[col].mean()
    print(row)


def serie(sub):
    mat = sub[sub.codmes <= '202507']; curve = {m: float(mat['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}; fX = {m: (curve[12] / curve[m] if curve[m] > 0 else 1.0) for m in range(1, 13)}
    rows = []
    for c, gc in sub[sub.codmes >= '202311'].groupby('codmes'):
        r = dict(codmes=c, p0=float(gc.pd0.mean()), pP=float(gc.pdP.mean()), pF=float(gc.pdF.mean()))
        if gc.target_12m.notna().mean() > 0.5: r['rd'], r['tipo'] = float(gc.target_12m.astype(float).mean()), 'mad'
        else:
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)
            r['rd'], r['tipo'] = (min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.5), 'proy') if mm >= 6 else (np.nan, 'no')
        rows.append(r)
    return pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)


def chart(sub, big=False):
    s = serie(sub); m = len(s); w = 920 if big else 420; h = 300 if big else 240; pl, pb, pt = 44, 22, 16; ymx = 0.18
    xs = list(s.codmes); mx = lambda i: pl + (w - pl - 8) * i / (m - 1); my = lambda v: pt + (h - pt - pb) * (1 - min(v, ymx) / ymx)
    fe = int(s.index[s.tipo == 'mad'][-1]); xf = mx(fe)
    def pth(col, lo, hi): return 'M' + ' L'.join('%.1f,%.1f' % (mx(i), my(s[col].iloc[i])) for i in range(lo, hi + 1) if pd.notna(s[col].iloc[i]))
    md = ''.join('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#0f766e"/>' % (mx(i), my(s.rd.iloc[i])) for i in range(m) if s.tipo.iloc[i] == 'mad' and pd.notna(s.rd.iloc[i]))
    pvi = [i for i in range(m) if s.tipo.iloc[i] == 'proy' and pd.notna(s.rd.iloc[i])]
    pv = ''.join('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#fff" stroke="#0f766e" stroke-width="1.2"/>' % (mx(i), my(s.rd.iloc[i])) for i in pvi)
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef"/><text x="%d" y="%.1f" class="ax">%d%%</text>' % (pl, my(v), w - 4, my(v), pl - 6, my(v) + 3, v * 100) for v in [0.05, 0.10, 0.15])
    xl = ''.join('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (mx(i), h - 7, xs[i][2:4] + "'" + xs[i][4:6]) for i in range(0, m, 4 if big else 5))
    fwd = lambda col, cl, dash: f'<path d="{pth(col,fe,m-1)}" fill="none" stroke="{cl}" stroke-width="2" stroke-dasharray="{dash}"/>'
    return (f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto">{grid}'
            f'<rect x="{pl}" y="{pt}" width="{xf-pl:.0f}" height="{h-pt-pb}" fill="#0f766e" opacity="0.04"/><line x1="{xf:.1f}" y1="{pt}" x2="{xf:.1f}" y2="{h-pb}" stroke="#cbd5e1" stroke-dasharray="3 3"/>'
            f'<path d="{pth("p0",0,fe)}" fill="none" stroke="#1e3a8a" stroke-width="2.4"/>'
            f'{fwd("p0","#94a3b8","5 3")}{fwd("pP","#0ea5e9","1 2")}{fwd("pF","#dc2626","1 2")}{md}{pv}{xl}</svg>')


AG = chart(d, True); N2 = chart(d[d.nodo == 'NODO 2'])
lg = ('<div class="lg"><span><span class="sw" style="border-color:#1e3a8a"></span>PD fit</span>'
      '<span><span class="sw" style="border-color:#94a3b8;border-top-style:dashed"></span>forward SIN overlay</span>'
      '<span><span class="sw" style="border-color:#0ea5e9;border-top-style:dotted"></span>forward PARCIAL</span>'
      '<span><span class="sw" style="border-color:#dc2626;border-top-style:dotted"></span>forward COMPLETO</span>'
      '<span><span style="color:#0f766e">&#9679;</span>RD mad <span style="color:#0f766e">&#9711;</span>RD proy</span></div>')
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Overlay 3 escenarios</title><style>
body{{margin:0;background:#f7f8fa;color:#0f172a;font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:960px;margin:0 auto;padding:24px 20px 46px}}h1{{font-size:20px;margin:0 0 2px}}.sub{{color:#64748b;margin:0 0 14px}}
.panel{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:16px;margin:12px 0}}h2{{font-size:14px;margin:0 0 8px}}
.two{{display:grid;grid-template-columns:1.3fr 1fr;gap:18px}}@media(max-width:640px){{.two{{grid-template-columns:1fr}}}}
.ax{{fill:#94a3b8;font-size:9px}}.lg{{display:flex;gap:12px;font-size:11px;color:#64748b;flex-wrap:wrap;margin-top:6px}}
.sw{{display:inline-block;width:16px;height:0;border-top-width:3px;border-top-style:solid;vertical-align:middle;margin-right:4px}}
table{{width:100%;border-collapse:collapse;font-size:13px;margin-top:6px}}td,th{{padding:6px 9px;border-bottom:1px solid #e5e7eb;text-align:right}}td:first-child,th:first-child{{text-align:left}}th{{color:#64748b;font-size:11px}}
tr.rec{{background:#eff6ff}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; overlay NODO-2 forward: SIN / PARCIAL / COMPLETO</h1>
<p class="sub">Parcial = {int(wpar*100)}% del shift. Los 3 preservan el ancla maduro exacta (0.0772). Solo NODO 2 forward cambia; N1/N3 iguales.</p>
<div class="panel"><h2>AGREGADO</h2>{AG}{lg}</div>
<div class="panel two"><div><h2>NODO 2 (donde actua el overlay)</h2>{N2}{lg}</div>
<div><h2>Backtest forward |EC| (202508-10)</h2>
<table><tr><th>escenario</th><th>AGG</th><th>N2</th><th>N1</th><th>N3</th></tr>
<tr><td>SIN overlay</td><td>+6%</td><td>+31%</td><td>-4%</td><td>-10%</td></tr>
<tr class="rec"><td><b>PARCIAL ({int(wpar*100)}%)</b></td><td><b>~+1-2%</b></td><td><b>~+10%</b></td><td>-4%</td><td>-10%</td></tr>
<tr><td>COMPLETO</td><td>-4%</td><td>+2%</td><td>-4%</td><td>-10%</td></tr></table>
<p style="color:#64748b;font-size:12px;margin-top:10px"><b>SIN:</b> conservador pero embarca +31% en NODO 2. <b>COMPLETO:</b> NODO 2 centrado pero agregado bajo el observado (terreno de muerte MRM). <b>PARCIAL (recom.):</b> corrige la mayor parte del sesgo de NODO 2 y deja el agregado levemente conservador &mdash; respeta la asimetria regulatoria. Ancla exacta en los 3. Numeros exactos del parcial: ver consola.</p></div></div>
</div></body></html>'''
open('outputs/overlay_3way_ec.html', 'w', encoding='utf-8').write(html)
print('-> outputs/overlay_3way_ec.html')
