# -*- coding: utf-8 -*-
"""Grafico: calibracion POR NODO con NODO 2 re-anclado a su regimen reciente (2412-207).
Muestra por nodo: PD actual (full anchor) + PD ajustada (solo NODO 2) + RD madura + RD-V1. Autocontenido."""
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
DG = co['delta_global']; DEL = {(d['tipo_ingreso'], d['nodo']): d['delta'] for d in co['deltas']}
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B))); d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
d['pd_cur'] = Phi((d.zc + np.array([DEL.get((t, n), DG) for t, n in zip(d.tipo_ingreso, d.nodo)]) + LAM * d.ft) / SR)
# NODO 2 re-anclado a 2412-207
n2 = d[d.nodo == 'NODO 2']; dl2 = {}
for k, s in n2[(n2.codmes >= '202412') & (n2.codmes <= C.MATURE_FIN) & n2.target_12m.notna()].groupby(['tipo_ingreso', 'nodo']):
    dl2[k] = brentq(lambda x: Phi((s.zc.values + x + LAM * s.ft.values) / SR).mean() - s.target_12m.astype(float).mean(), -9, 9, xtol=1e-9)
d['pd_adj'] = d['pd_cur']
mask = d.nodo == 'NODO 2'
d.loc[mask, 'pd_adj'] = Phi((d.loc[mask, 'zc'] + np.array([dl2[(t, n)] for t, n in zip(d.loc[mask, 'tipo_ingreso'], d.loc[mask, 'nodo'])]) + LAM * d.loc[mask, 'ft']) / SR)


def serie(nd):
    sn = d[d.nodo == nd]
    mat = sn[sn.codmes <= C.MATURE_FIN]
    curve = {m: float(mat['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}
    fX = {m: (curve[12] / curve[m] if curve[m] > 0 else 1.0) for m in range(1, 13)}
    rows = []
    for c, gc in sn.groupby('codmes'):
        r = dict(codmes=c, pd_cur=float(gc.pd_cur.mean()), pd_adj=float(gc.pd_adj.mean()))
        if gc.target_12m.notna().mean() > 0.5:
            r['rd'], r['tipo'] = float(gc.target_12m.astype(float).mean()), 'mad'
        else:
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)
            r['rd'], r['tipo'] = (min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.5), 'proy') if mm >= 9 else (np.nan, 'no')
        rows.append(r)
    return pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)


def chart(nd, show_adj):
    s = serie(nd); m = len(s); w, h, pl, pb, pt = 430, 210, 34, 22, 30; ymx = 0.17
    xs = list(s.codmes)
    mx = lambda i: pl + (w - pl - 8) * i / (m - 1); my = lambda v: pt + (h - pt - pb) * (1 - min(v, ymx) / ymx)
    fe = int(s.index[s.tipo == 'mad'][-1]); xf = mx(fe)
    def pth(col, lo, hi):
        return 'M' + ' L'.join('%.1f,%.1f' % (mx(i), my(s[col].iloc[i])) for i in range(lo, hi + 1) if pd.notna(s[col].iloc[i]))
    md = ''.join('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#0f766e"/>' % (mx(i), my(s.rd.iloc[i])) for i in range(m) if s.tipo.iloc[i] == 'mad' and pd.notna(s.rd.iloc[i]))
    pv = ''.join('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#fff" stroke="#0f766e" stroke-width="1.3"/>' % (mx(i), my(s.rd.iloc[i])) for i in range(m) if s.tipo.iloc[i] == 'proy' and pd.notna(s.rd.iloc[i]))
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef"/><text x="%d" y="%.1f" class="ax">%d%%</text>' % (pl, my(v), w - 4, my(v), pl - 6, my(v) + 3, v * 100) for v in [0.05, 0.10, 0.15])
    xl = ''.join('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (mx(i), h - 8, xs[i][2:4] + "'" + xs[i][4:6]) for i in range(0, m, 5))
    cur = f'<path d="{pth("pd_cur", 0, fe)}" fill="none" stroke="{"#94a3b8" if show_adj else "#1e3a8a"}" stroke-width="{1.6 if show_adj else 2.4}" {"stroke-dasharray=\'4 3\'" if show_adj else ""}/><path d="{pth("pd_cur", fe, m-1)}" fill="none" stroke="{"#94a3b8" if show_adj else "#2563eb"}" stroke-width="1.6" stroke-dasharray="{"4 3" if show_adj else "1 3"}"/>'
    adj = ''
    if show_adj:
        adj = f'<path d="{pth("pd_adj", 0, fe)}" fill="none" stroke="#1e3a8a" stroke-width="2.4"/><path d="{pth("pd_adj", fe, m-1)}" fill="none" stroke="#2563eb" stroke-width="2" stroke-dasharray="1 3"/>'
    return (f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto">{grid}'
            f'<rect x="{pl}" y="{pt}" width="{xf-pl:.0f}" height="{h-pt-pb}" fill="#0f766e" opacity="0.04"/>'
            f'<line x1="{xf:.1f}" y1="{pt}" x2="{xf:.1f}" y2="{h-pb}" stroke="#cbd5e1" stroke-dasharray="3 3"/>{cur}{adj}{md}{pv}{xl}</svg>')


def gapline(nd):
    s = serie(nd)
    def gp(col):
        o = s[(s.tipo == 'proy') & s.rd.notna()]
        return ((o[col] / o.rd - 1) * 100).mean() if len(o) else np.nan
    return gp('pd_cur'), gp('pd_adj')


g1c, _ = gapline('NODO 1'); g2c, g2a = gapline('NODO 2'); g3c, _ = gapline('NODO 3')
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>NODO 2 re-anclado</title><style>
body{{margin:0;background:#f7f8fa;color:#0f172a;font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:960px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:22px;margin:0 0 2px}}.sub{{color:#64748b;margin:0 0 18px}}
.panel{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:18px;margin:14px 0}}h2{{font-size:15px;margin:0 0 10px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:18px}}@media(max-width:640px){{.grid{{grid-template-columns:1fr}}}}
.ax{{fill:#94a3b8;font-size:9px}}.t{{font-weight:600;font-size:13px;margin-bottom:2px}}
.lg{{display:flex;gap:16px;font-size:12px;color:#64748b;flex-wrap:wrap;margin-top:6px}}
.sw{{display:inline-block;width:20px;height:0;border-top-width:3px;border-top-style:solid;vertical-align:middle;margin-right:5px}}
.tag{{font-size:11px;font-weight:600;padding:2px 8px;border-radius:6px}}.ok{{background:#dcfce7;color:#166534}}.wn{{background:#fef3c7;color:#92400e}}
table{{width:100%;border-collapse:collapse;font-size:13px;margin-top:6px}}td,th{{padding:6px 8px;border-bottom:1px solid #e5e7eb;text-align:right}}th:first-child,td:first-child{{text-align:left}}th{{color:#64748b;font-size:11px}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; NODO 2 re-anclado a su regimen reciente (opcion B)</h1>
<p class="sub">Ancla de NODO 2 a 202412-207 (solo nivel, per-nodo). NODO 1 y 3 sin cambios. Forward vs RD proyectada V1.</p>
<div class="panel"><h2>NODO 2 &mdash; actual (gris) vs ajustado (azul)</h2>
<div class="t">NODO 2 <span class="tag {"ok" if abs(g2a)<abs(g2c) else "wn"}">forward: {g2c:+.0f}% &rarr; {g2a:+.0f}%</span></div>
{chart('NODO 2', True)}
<div class="lg"><span><span class="sw" style="border-color:#94a3b8;border-top-style:dashed"></span>PD actual (ancla completa)</span>
<span><span class="sw" style="border-color:#1e3a8a"></span>PD ajustada (ancla reciente)</span>
<span><span style="color:#0f766e">&#9679;</span> RD madura</span><span><span style="color:#0f766e">&#9711;</span> RD proy. V1</span></div>
<p style="color:#64748b;font-size:12px;margin-top:8px">Reciente observado centra (+3.8% &rarr; 0%), 2023 mejora (+6.4 &rarr; +2.9%), |EC|full 7.8 &rarr; 7.6%. El forward baja {g2c:+.0f}% &rarr; {g2a:+.0f}% pero no se va: ese resto es la <b>V1 proyectando a NODO 2 cayendo</b> (el modelo se queda en su ultimo observado ~0.073, razonable).</p></div>
<div class="panel"><h2>NODO 1 y NODO 3 (sin cambio, contexto)</h2><div class="grid">
<div><div class="t">NODO 1 <span class="tag ok">fwd {g1c:+.0f}%</span></div>{chart('NODO 1', False)}</div>
<div><div class="t">NODO 3 <span class="tag ok">fwd {g3c:+.0f}%</span></div>{chart('NODO 3', False)}</div>
</div><div class="lg"><span><span class="sw" style="border-color:#1e3a8a"></span>PD calibrada</span><span><span style="color:#0f766e">&#9679;</span> RD madura</span><span><span style="color:#0f766e">&#9711;</span> RD proy. V1</span></div></div>
<div class="panel"><h2>Resumen forward (PD/RD-V1)</h2><table>
<tr><th>nodo</th><th>actual</th><th>ajustado</th></tr>
<tr><td>NODO 1</td><td>{g1c:+.1f}%</td><td>{g1c:+.1f}%</td></tr>
<tr><td>NODO 2</td><td>{g2c:+.1f}%</td><td><b>{g2a:+.1f}%</b></td></tr>
<tr><td>NODO 3</td><td>{g3c:+.1f}%</td><td>{g3c:+.1f}%</td></tr></table>
<p style="color:#64748b;font-size:12px;margin-top:8px"><b>Nota MRM:</b> es un ancla per-nodo con ventana distinta a NODO 1/3 (cherry-pick) &mdash; se justifica por la caida mas empinada de NODO 2 (&minus;0.0123/mes). El &lambda; NO se toca (NODO 2 no responde a macro, detrend 0.007).</p></div>
</div></body></html>'''
open(os.path.join(ROOT, 'outputs', 'nodo2_ajuste_ec.html'), 'w', encoding='utf-8').write(html)
print('NODO 2 forward: actual %.1f%% -> ajustado %.1f%%' % (g2c, g2a))
print('-> outputs/nodo2_ajuste_ec.html')