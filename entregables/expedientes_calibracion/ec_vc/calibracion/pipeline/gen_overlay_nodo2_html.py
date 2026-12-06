# -*- coding: utf-8 -*-
"""Antes/despues: overlay NODO-2-only. Re-ancla la delta de NODO 2 a su regimen reciente OBSERVADO
(202412-202601, 12m maduro + corto escalado), NODO 1/3 intactos. Grafico general + nodos + impacto."""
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
# target 12m-equiv OBSERVADO (para re-anclar NODO 2 a su regimen reciente)
def obs12(row):
    if pd.notna(row.target_12m): return float(row.target_12m)
    if pd.notna(row.target_09m): return float(row.target_09m) * f9
    if pd.notna(row.target_06m): return float(row.target_06m) * f6
    return np.nan
d['o12'] = d.apply(obs12, axis=1)
# BEFORE
d['pd_b'] = Phi((d.zc + np.array([DEL.get((t, n), DG) for t, n in zip(d.tipo_ingreso, d.nodo)]) + LAM * d.ft) / SR)
# AFTER: overlay SOLO-FORWARD para NODO 2 (mature INTACTO -> ancla exacta). Shift por celda que
# centra el forward 202508+ sobre el observado reciente; se extrapola a 202602+.
d['pd_a'] = d['pd_b'].copy(); DFWD = {}
for k in [('DEP', 'NODO 2'), ('NO_DEP', 'NODO 2')]:
    fw = d[(d.tipo_ingreso == k[0]) & (d.nodo == k[1]) & (d.codmes >= '202508') & (d.codmes <= '202601') & d.o12.notna()]
    DFWD[k] = brentq(lambda x: Phi((fw.zc.values + DEL[k] + x + LAM * fw.ft.values) / SR).mean() - fw.o12.mean(), -9, 9, xtol=1e-9)
    msk = (d.tipo_ingreso == k[0]) & (d.nodo == k[1]) & (d.codmes >= '202508')
    d.loc[msk, 'pd_a'] = Phi((d.loc[msk, 'zc'] + DEL[k] + DFWD[k] + LAM * d.loc[msk, 'ft']) / SR)
print('overlay forward NODO 2 (shift): DEP %+.4f | NO_DEP %+.4f' % (DFWD[('DEP','NODO 2')], DFWD[('NO_DEP','NODO 2')]))

# validacion: forward backtest (202508-510) antes/despues por nodo + ancla maduro
for lab, col in [('ANTES', 'pd_b'), ('DESPUES', 'pd_a')]:
    line = '  %-8s |' % lab
    for nd in ['AGREGADO', 'NODO 1', 'NODO 2', 'NODO 3']:
        sub = d if nd == 'AGREGADO' else d[d.nodo == nd]
        bt = sub[(sub.codmes >= '202508') & (sub.codmes <= '202510')]
        e = (bt[col].mean() / bt.o12.mean() - 1) * 100
        line += ' %s=%+.0f%%' % (nd.replace('NODO ', 'N'), e)
    # ancla maduro
    m = d[(d.codmes >= '202311') & (d.codmes <= '202507') & d.target_12m.notna()]
    line += ' | ancla-maduro=%.4f' % m[col].mean()
    print(line)


def serie(sub):
    mat = sub[sub.codmes <= '202507']; curve = {m: float(mat['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}; fX = {m: (curve[12] / curve[m] if curve[m] > 0 else 1.0) for m in range(1, 13)}
    rows = []
    for c, gc in sub[sub.codmes >= '202311'].groupby('codmes'):
        r = dict(codmes=c, pb=float(gc.pd_b.mean()), pa=float(gc.pd_a.mean()))
        if gc.target_12m.notna().mean() > 0.5: r['rd'], r['tipo'] = float(gc.target_12m.astype(float).mean()), 'mad'
        else:
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)
            r['rd'], r['tipo'] = (min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.5), ('proy' if mm >= 9 else 'proy_lo')) if mm >= 6 else (np.nan, 'no')
        rows.append(r)
    return pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)


def chart(sub, big=False):
    s = serie(sub); m = len(s); w = 920 if big else 300; h = 300 if big else 175; pl, pb, pt = 44, 22, 16; ymx = 0.20
    xs = list(s.codmes); mx = lambda i: pl + (w - pl - 8) * i / (m - 1); my = lambda v: pt + (h - pt - pb) * (1 - min(v, ymx) / ymx)
    fe = int(s.index[s.tipo == 'mad'][-1]); xf = mx(fe)
    def pth(col, lo, hi): return 'M' + ' L'.join('%.1f,%.1f' % (mx(i), my(s[col].iloc[i])) for i in range(lo, hi + 1) if pd.notna(s[col].iloc[i]))
    md = ''.join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#0f766e"/>' % (mx(i), my(s.rd.iloc[i]), 2.6 if big else 2.1) for i in range(m) if s.tipo.iloc[i] == 'mad' and pd.notna(s.rd.iloc[i]))
    pvi = [i for i in range(m) if s.tipo.iloc[i] in ('proy', 'proy_lo') and pd.notna(s.rd.iloc[i])]
    pv = ''.join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fff" stroke="#0f766e" stroke-width="1.2"/>' % (mx(i), my(s.rd.iloc[i]), 2.6 if big else 2.1) for i in pvi)
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef"/><text x="%d" y="%.1f" class="ax">%d%%</text>' % (pl, my(v), w - 4, my(v), pl - 6, my(v) + 3, v * 100) for v in [0.05, 0.10, 0.15])
    xl = ''.join('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (mx(i), h - 7, xs[i][2:4] + "'" + xs[i][4:6]) for i in range(0, m, 4 if big else 6))
    return (f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto">{grid}'
            f'<rect x="{pl}" y="{pt}" width="{xf-pl:.0f}" height="{h-pt-pb}" fill="#0f766e" opacity="0.04"/><line x1="{xf:.1f}" y1="{pt}" x2="{xf:.1f}" y2="{h-pb}" stroke="#cbd5e1" stroke-dasharray="3 3"/>'
            f'<path d="{pth("pb",0,m-1)}" fill="none" stroke="#94a3b8" stroke-width="1.6" stroke-dasharray="5 3"/>'
            f'<path d="{pth("pa",0,fe)}" fill="none" stroke="#1e3a8a" stroke-width="{2.4 if big else 2}"/><path d="{pth("pa",fe,m-1)}" fill="none" stroke="#2563eb" stroke-width="2" stroke-dasharray="1 3"/>{md}{pv}{xl}</svg>')


AG = chart(d, True); N = {nd: chart(d[d.nodo == nd]) for nd in ['NODO 1', 'NODO 2', 'NODO 3']}
lg = ('<div class="lg"><span><span class="sw" style="border-color:#94a3b8;border-top-style:dashed"></span>PD ANTES</span>'
      '<span><span class="sw" style="border-color:#1e3a8a"></span>PD DESPUES (overlay N2)</span>'
      '<span><span style="color:#0f766e">&#9679;</span> RD madura</span><span><span style="color:#0f766e">&#9711;</span> RD proyectada V1</span></div>')
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Overlay NODO 2</title><style>
body{{margin:0;background:#f7f8fa;color:#0f172a;font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:960px;margin:0 auto;padding:24px 20px 46px}}h1{{font-size:20px;margin:0 0 2px}}.sub{{color:#64748b;margin:0 0 14px}}
.panel{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:16px;margin:12px 0}}h2{{font-size:14px;margin:0 0 8px}}
.three{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}@media(max-width:640px){{.three{{grid-template-columns:1fr}}}}
.ax{{fill:#94a3b8;font-size:9px}}.t{{font-weight:600;font-size:13px;margin-bottom:2px}}.lg{{display:flex;gap:14px;font-size:11px;color:#64748b;flex-wrap:wrap;margin-top:6px}}
.sw{{display:inline-block;width:18px;height:0;border-top-width:3px;border-top-style:solid;vertical-align:middle;margin-right:4px}}
.tag{{font-size:11px;font-weight:600;padding:2px 7px;border-radius:6px}}.ok{{background:#dcfce7;color:#166534}}.wn{{background:#fef3c7;color:#92400e}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; overlay NODO-2-only: antes vs despues</h1>
<p class="sub">Re-ancla la delta de NODO 2 a su regimen reciente observado (202412-202601). NODO 1 y 3 INTACTOS. Gris = PD antes; azul = PD despues.</p>
<div class="panel"><h2>AGREGADO</h2>{AG}{lg}</div>
<div class="panel"><h2>Por nodo</h2><div class="three">
<div><div class="t">NODO 1 <span class="tag ok">sin cambio</span></div>{N['NODO 1']}</div>
<div><div class="t">NODO 2 <span class="tag wn">corregido</span></div>{N['NODO 2']}</div>
<div><div class="t">NODO 3 <span class="tag ok">sin cambio</span></div>{N['NODO 3']}</div>
</div>{lg}
<p style="color:#64748b;font-size:12px;margin-top:8px">Solo NODO 2 cambia (azul baja del gris a trackear la RD proyectada). NODO 1 y 3 quedan idénticos (gris=azul). El agregado baja levemente, arrastrado por NODO 2.</p></div>
</div></body></html>'''
open('outputs/overlay_nodo2_ec.html', 'w', encoding='utf-8').write(html)
print('-> outputs/overlay_nodo2_ec.html')
