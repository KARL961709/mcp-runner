# -*- coding: utf-8 -*-
"""Evolutivo PD vs RD de PP_FACIL clean+dirty (calibracion final: cap 0.236, MATURE_FIN=202507).
RD realizada (madura) + RD proyectada V1 (forward) + PD desplegada (forward dashed)."""
import os, sys, json, numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import calibradores as C
Phi, Phinv = norm.cdf, norm.ppf; clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
g = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json'))); G = g['globales']; fac = g['calibrador']['PP_FACIL']
DIRTY = json.load(open(os.path.join(ROOT, 'outputs/json/dirty_overlay.json')))['PP_FACIL']['delta']
cel = pd.read_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv')); DELTA = dict(zip(cel.ak, cel.delta))
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
CB = {sp: json.load(open(os.path.join(ROOT, 'outputs/json/benchmark_calib.json')))[sp]['chosen'] for sp in ['PP_CD', 'PP_FACIL']}
df = pd.read_parquet(os.path.join(ROOT, 'data/new_data/master_ppvc.parquet'))
df['codmes'] = df.codmes.astype(str); df['pr'] = df.pd_raw.astype(float)
# PP_FACIL clean+dirty (flg_calib=1)
d = df[(df.sub_producto == 'PP_FACIL') & (df.flg_calib == 1) & df.pr.notna()].copy()
# calibrador FACIL (beta) fiteado 202311-202507 clean
fitc = d[(d.flg_clean == 1) & d.target_12m.notna() & (d.codmes >= '202311') & (d.codmes <= '202507')]
f, ap = C.CALIBS[CB['PP_FACIL']]; par = f(fitc.pr.values, fitc.target_12m.astype(float).values)
def cellh(r):
    if r.flg_clean == 0: return DIRTY
    for k in ['t|PP_FACIL|%s|%s' % (r.tipo_ingreso, r.nodo), 'n|PP_FACIL|%s' % r.nodo, 'p|PP_FACIL']:
        if k in DELTA: return DELTA[k]
    return 0.0
d['pcal'] = clp(ap(d.pr.values, par))
d['delta'] = d.apply(cellh, axis=1)
d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
d['pd'] = Phi((Phinv(d.pcal.values) + d.delta.values + G['lambda'] * d.ft.values) / np.sqrt(1 - G['rho']))
# maduracion: curva media target_Xm sobre cohortes maduras (<=202507)
TCOLS = ['target_%02dm' % m for m in range(1, 13)]
mat = d[(d.codmes >= '202311') & (d.codmes <= '202507')]
curve = {m: mat['target_%02dm' % m].mean() for m in range(1, 13)}
fX = {m: curve[12] / curve[m] if curve[m] > 0 else 1.0 for m in range(1, 13)}
rows = []
for c, gc in d.groupby('codmes'):
    if c < '202311': continue
    pd_m = float(gc.pd.mean()); n = len(gc)
    if gc.target_12m.notna().mean() > 0.5:   # maduro
        rows.append(dict(codmes=c, pd=pd_m, rd=float(gc.target_12m.mean()), tipo='mad', n=n))
    else:                                     # inmaduro -> V1
        mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=1)
        proj = float(gc['target_%02dm' % mm].mean()) * fX[mm]
        rows.append(dict(codmes=c, pd=pd_m, rd=min(proj, 0.5), tipo='proy', n=n))
S = pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)
ecmad = (S[S.tipo == 'mad'].pd / S[S.tipo == 'mad'].rd - 1)
print('meses:', len(S), ' madura:', (S.tipo == 'mad').sum(), ' |EC| madura=%.1f%%' % (ecmad.abs().mean() * 100))

# ---------- SVG ----------
N = len(S); W, H = 960, 430; ML, MR, MT, MB = 52, 18, 22, 46
x0, x1, y0, y1 = ML, W - MR, MT, H - MB
ylo, yhi = 0.04, 0.14
def xi(i): return x0 + i / (N - 1) * (x1 - x0)
def sy(v): return y1 - (v - ylo) / (yhi - ylo) * (y1 - y0)
fwd0 = int(S.index[S.tipo == 'proy'][0]) if (S.tipo == 'proy').any() else N
grid = ''.join(f'<line x1="{x0}" y1="{sy(v):.1f}" x2="{x1}" y2="{sy(v):.1f}" class="grid"/><text x="{x0-7}" y="{sy(v)+3:.1f}" class="yt">{v*100:.0f}%</text>' for v in [0.04, 0.06, 0.08, 0.10, 0.12, 0.14])
band = f'<rect x="{xi(fwd0):.1f}" y="{y0}" width="{x1-xi(fwd0):.1f}" height="{y1-y0}" class="fwd"/><text x="{xi(fwd0)+6:.1f}" y="{y0+13}" class="zone">proyeccion forward</text>'
xt = ''
for i, c in enumerate(S.codmes):
    if c[4:] in ('01', '07') or i == N - 1:
        xt += f'<line x1="{xi(i):.1f}" y1="{y1}" x2="{xi(i):.1f}" y2="{y1+4}" class="grid"/><text x="{xi(i):.1f}" y="{y1+18}" class="xt">{c[:4]}·{c[4:]}</text>'
pdln = ' '.join(f'{xi(i):.1f},{sy(r.pd):.1f}' for i, r in S.iterrows())
mad = S[S.tipo == 'mad']; pro = S[S.tipo == 'proy']
rdmad = ''.join(f'<circle cx="{xi(i):.1f}" cy="{sy(r.rd):.1f}" r="3.2" class="rddot"/>' for i, r in mad.iterrows())
rdmadln = ' '.join(f'{xi(i):.1f},{sy(r.rd):.1f}' for i, r in mad.iterrows())
rdpro = ''.join(f'<circle cx="{xi(i):.1f}" cy="{sy(r.rd):.1f}" r="2.6" class="prodot"/>' for i, r in pro.iterrows())
rdproln = ' '.join(f'{xi(i):.1f},{sy(r.rd):.1f}' for i, r in pro.iterrows())
# marcar 202506-07 (incluidos ahora)
mk = ''
for c in ['202506', '202507']:
    if c in list(S.codmes):
        i = list(S.codmes).index(c); r = S.iloc[i]
        mk += f'<circle cx="{xi(i):.1f}" cy="{sy(r.rd):.1f}" r="5.2" class="hl"/>'
svg = f'''<svg viewBox="0 0 {W} {H}" class="chart">{band}{grid}{xt}
<polyline points="{rdmadln}" class="rdline"/><polyline points="{rdproln}" class="proline"/>
<polyline points="{pdln}" class="pdline"/>{rdmad}{rdpro}{mk}</svg>'''

pd_now = S[S.codmes == '202607'].pd.iloc[0]
html = f'''<title>PD vs RD · PP FACIL</title>
<style>
:root{{--paper:#FBFAF7;--panel:#fff;--ink:#191C20;--mut:#5C626B;--acc:#0F6E6A;--rd:#C77D2E;--grid:#E8E4DC;--fwd:#F3EFE7;--hl:#B4453C;}}
@media(prefers-color-scheme:dark){{:root:not([data-theme=light]){{--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--acc:#4FC7C0;--rd:#E0A153;--grid:#2A3037;--fwd:#1E2329;--hl:#E2695D;}}}}
:root[data-theme=dark]{{--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--acc:#4FC7C0;--rd:#E0A153;--grid:#2A3037;--fwd:#1E2329;--hl:#E2695D;}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font-family:'IBM Plex Sans',system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:1020px;margin:0 auto;padding:34px 24px 52px}}
h1{{font-family:'Spectral',Georgia,serif;font-weight:600;font-size:28px;margin:0 0 3px;letter-spacing:-.01em}}
.sub{{color:var(--mut);font-size:14.5px;margin:0 0 20px}}
.tag{{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--acc);font-weight:600;margin-bottom:9px}}
.card{{background:var(--panel);border:1px solid var(--grid);border-radius:14px;padding:18px 20px 10px}}
.chart{{width:100%;height:auto;overflow:visible}}
.grid{{stroke:var(--grid);stroke-width:1}}.yt,.xt{{fill:var(--mut);font-size:11px;font-family:'IBM Plex Mono',monospace}}.yt{{text-anchor:end}}.xt{{text-anchor:middle}}
.fwd{{fill:var(--fwd)}}.zone{{fill:var(--mut);font-size:11px;font-style:italic;opacity:.8}}
.rdline{{fill:none;stroke:var(--rd);stroke-width:2.2}}.rddot{{fill:var(--rd)}}
.proline{{fill:none;stroke:var(--rd);stroke-width:1.8;stroke-dasharray:5 4;opacity:.8}}.prodot{{fill:var(--rd);opacity:.55}}
.pdline{{fill:none;stroke:var(--acc);stroke-width:2.4}}
.hl{{fill:none;stroke:var(--hl);stroke-width:1.8}}
.leg{{display:flex;gap:18px;flex-wrap:wrap;font-size:12.5px;color:var(--mut);margin-top:12px}}
.leg span{{display:inline-flex;align-items:center;gap:6px}}.sw{{width:16px;height:3px;border-radius:2px;display:inline-block}}
.note{{font-size:13px;color:var(--mut);margin-top:14px}}.note b{{color:var(--ink)}}
</style>
<div class="wrap">
<div class="tag">PP VC · PP_FACIL · clean + dirty</div>
<h1>PD vs RD — PP FACIL</h1>
<p class="sub">Calibracion final (cap 0,236 ex-spike, incluye 202506-07). PD desplegada vs RD realizada; forward = RD proyectada V1.</p>
<div class="card">
{svg}
<div class="leg">
<span><span class="sw" style="background:var(--acc)"></span>PD desplegada (modelo)</span>
<span><span class="sw" style="background:var(--rd)"></span>RD realizada (madura)</span>
<span>- - RD proyectada V1 (forward)</span>
<span><span class="sw" style="border:1.5px solid var(--hl);background:transparent;width:11px;height:11px;border-radius:50%"></span>202506-07 (incluidos)</span>
</div>
<div class="note"><b>Lectura:</b> PD y RD pegadas en el tramo maduro (|EC| madura ~{ecmad.abs().mean()*100:.0f}%); el bache <b>2024·T4</b> (RD sobre PD) y la <b>sobre-prediccion reciente</b> 202506-07 (RD bajo PD, circulos rojos) son los dos desajustes conocidos que van a MoC/monitoreo. Forward: la PD sube a {pd_now*100:.1f}% (202607) por la macro FEN; la RD proyectada V1 revierte al alza (incierta).</div>
</div>
</div>'''
out = os.path.join(ROOT, 'outputs/pdrd_facil.html'); open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
