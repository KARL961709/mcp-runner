# -*- coding: utf-8 -*-
"""2 laminas: (1) PD desplegada vs RD (+forward). (2) Descomposicion: PD sin-macro vs con-macro
(lambda=2) -> muestra que la subida de 202606 es del SCORE, no de la macro. Single model, isotonica."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_tcvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']
CH = co['calibrador']['tipo']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
dl = {(d['tipo_ingreso'], d['nodo']): d['delta'] for d in co['deltas']}; DG = co['delta_global']

paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
d['pr'] = d.pd_raw.astype(float)
f, ap = K.CALIBS[CH]
fitm = d[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()]
par = f(fitm.pr.values, fitm.target_12m.astype(float).values)
d['zc'] = Phinv(clp(ap(d.pr.values, par)))
d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
d['delta'] = [dl.get((t, n), DG) for t, n in zip(d.tipo_ingreso, d.nodo)]
d['pd'] = Phi((d.zc + d.delta + LAM * d.ft) / SR)
d['pdnm'] = Phi((d.zc + d.delta) / SR)

mat = d[(d.codmes <= C.MATURE_FIN)]
curve = {m: mat['target_%02dm' % m].astype(float).mean() for m in range(1, 13)}
fX = {m: curve[12] / curve[m] if curve[m] > 0 else 1.0 for m in range(1, 13)}
rows = []
for c, gc in d.groupby('codmes'):
    r = dict(codmes=c, pd=float(gc.pd.mean()), pdnm=float(gc.pdnm.mean()), pdraw=float(gc.pr.mean()), ft=float(gc.ft.mean()))
    if gc.target_12m.notna().mean() > 0.5:
        r['rd'] = float(gc.target_12m.astype(float).mean()); r['tipo'] = 'mad'
    else:
        mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=1)
        r['rd'] = min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.5); r['tipo'] = 'proy'
    rows.append(r)
S = pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)
ecmad = (S[(S.tipo == 'mad') & (S.codmes >= '202401')].pd / S[(S.tipo == 'mad') & (S.codmes >= '202401')].rd - 1)
EC = ecmad.abs().mean() * 100
print('EC madura=%.1f%%' % EC)

W, H, ML, MR, MT, MB = 960, 400, 52, 18, 22, 46
x0, x1, y0, y1 = ML, W - MR, MT, H - MB
ylo, yhi = 0.04, 0.14


def chart(sub, series, fwd_from=None, marker=None):
    N = len(sub)
    xi = lambda i: x0 + i / (N - 1) * (x1 - x0)
    sy = lambda v: y1 - (v - ylo) / (yhi - ylo) * (y1 - y0)
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="grid"/><text x="%d" y="%.1f" class="yt">%d%%</text>' % (x0, sy(v), x1, sy(v), x0 - 7, sy(v) + 3, v * 100) for v in [0.04, 0.06, 0.08, 0.10, 0.12, 0.14])
    xt = ''.join('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="grid"/><text x="%.1f" y="%d" class="xt">%s.%s</text>' % (xi(i), y1, xi(i), y1 + 4, xi(i), y1 + 18, c[:4], c[4:]) for i, c in enumerate(sub.codmes) if c[4:] in ('01', '07'))
    band = ''
    if fwd_from is not None and fwd_from < N:
        band = '<rect x="%.1f" y="%d" width="%.1f" height="%d" class="fwd"/><text x="%.1f" y="%d" class="zone">forward</text>' % (xi(fwd_from), y0, x1 - xi(fwd_from), y1 - y0, xi(fwd_from) + 6, y0 + 13)
    mk = ''
    if marker is not None and marker in list(sub.codmes):
        mi = list(sub.codmes).index(marker)
        mk = '<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="mk"/><text x="%.1f" y="%d" class="mklab">salto del score</text>' % (xi(mi), y0, xi(mi), y1, xi(mi) + 4, y0 + 26)
    polys = ''
    for col, cls, dots in series:
        pts = ' '.join('%.1f,%.1f' % (xi(i), sy(r[col])) for i, (_, r) in enumerate(sub.iterrows()))
        polys += '<polyline points="%s" class="%s"/>' % (pts, cls)
        if dots:
            polys += ''.join('<circle cx="%.1f" cy="%.1f" r="3" class="%sdot"/>' % (xi(i), sy(r[col]), dots) for i, (_, r) in enumerate(sub.iterrows()))
    return '<svg viewBox="0 0 %d %d" class="chart">%s%s%s%s%s</svg>' % (W, H, band, grid, xt, mk, polys)


# lamina 1: PD vs RD (202401+)
s1 = S[S.codmes >= '202401'].reset_index(drop=True)
fwd1 = int(s1.index[s1.tipo == 'proy'][0]) if (s1.tipo == 'proy').any() else None
mad = s1[s1.tipo == 'mad']; pro = s1[s1.tipo == 'proy']
xi1 = lambda i: x0 + i / (len(s1) - 1) * (x1 - x0)
sy1 = lambda v: y1 - (v - ylo) / (yhi - ylo) * (y1 - y0)
rdln = ' '.join('%.1f,%.1f' % (xi1(i), sy1(r.rd)) for i, r in mad.iterrows())
prln = ' '.join('%.1f,%.1f' % (xi1(i), sy1(r.rd)) for i, r in pro.iterrows())
rddot = ''.join('<circle cx="%.1f" cy="%.1f" r="3.2" class="rddot"/>' % (xi1(i), sy1(r.rd)) for i, r in mad.iterrows())
svg1 = chart(s1, [('pd', 'pdline', None)], fwd_from=fwd1).replace('</svg>',
        '<polyline points="%s" class="rdline"/><polyline points="%s" class="proline"/>%s</svg>' % (rdln, prln, rddot))

# lamina 2: descomposicion (202412+), pdnm vs pd, marker 202606
s2 = S[S.codmes >= '202412'].reset_index(drop=True)
fwd2 = int(s2.index[s2.tipo == 'proy'][0]) if (s2.tipo == 'proy').any() else None
svg2 = chart(s2, [('pdnm', 'nmline', None), ('pd', 'pdline', None)], fwd_from=fwd2, marker='202606')

CSS = """<style>
:root{--paper:#FBFAF7;--panel:#fff;--ink:#191C20;--mut:#5C626B;--acc:#0F6E6A;--rd:#C77D2E;--grid:#E8E4DC;--fwd:#F3EFE7;--hl:#B4453C;--nm:#9A8CB8;}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--acc:#4FC7C0;--rd:#E0A153;--grid:#2A3037;--fwd:#1E2329;--hl:#E2695D;--nm:#B5A7D6;}}
:root[data-theme=dark]{--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--acc:#4FC7C0;--rd:#E0A153;--grid:#2A3037;--fwd:#1E2329;--hl:#E2695D;--nm:#B5A7D6;}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font-family:'IBM Plex Sans',system-ui,sans-serif}
.wrap{max-width:1020px;margin:0 auto;padding:34px 24px 52px}h1{font-family:'Spectral',Georgia,serif;font-weight:600;font-size:26px;margin:0 0 3px}h2{font-family:'Spectral',Georgia,serif;font-weight:600;font-size:19px;margin:26px 0 3px}
.sub{color:var(--mut);font-size:14px;margin:0 0 16px}.tag{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--acc);font-weight:600;margin-bottom:9px}
.card{background:var(--panel);border:1px solid var(--grid);border-radius:14px;padding:16px 20px 8px;margin-bottom:8px}.chart{width:100%;height:auto;overflow:visible}
.grid{stroke:var(--grid);stroke-width:1}.yt,.xt{fill:var(--mut);font-size:11px;font-family:'IBM Plex Mono',monospace}.yt{text-anchor:end}.xt{text-anchor:middle}
.fwd{fill:var(--fwd)}.zone{fill:var(--mut);font-size:11px;font-style:italic;opacity:.8}
.rdline{fill:none;stroke:var(--rd);stroke-width:2.2}.rddot{fill:var(--rd)}.proline{fill:none;stroke:var(--rd);stroke-width:1.8;stroke-dasharray:5 4;opacity:.8}
.pdline{fill:none;stroke:var(--acc);stroke-width:2.4}.nmline{fill:none;stroke:var(--nm);stroke-width:2.2;stroke-dasharray:4 3}
.mk{stroke:var(--hl);stroke-width:1.3;stroke-dasharray:3 3;opacity:.8}.mklab{fill:var(--hl);font-size:11px;font-weight:600}
.leg{display:flex;gap:18px;flex-wrap:wrap;font-size:12.5px;color:var(--mut);margin-top:10px}.leg span{display:inline-flex;align-items:center;gap:6px}.sw{width:16px;height:3px;border-radius:2px;display:inline-block}
.note{font-size:12.5px;color:var(--mut);margin-top:12px}.note b{color:var(--ink)}
</style>"""
body = (
    '<div class="wrap"><div class="tag">TC VC - clean IBK - single model (isotonica, lambda=2)</div>'
    '<h1>PD desplegada vs RD - TC VC</h1>'
    '<p class="sub">PD calibrada (ancla LRA + macro lambda=2) vs RD realizada; forward = RD proyectada V1. EC madura %.1f%%. Macro validada (aporta 0.44 sobre la tendencia en el historico); rango lambda defendible 1.33-2.18, lambda=2 = extremo de calibracion.</p>'
    '<div class="card">%s'
    '<div class="leg"><span><span class="sw" style="background:var(--acc)"></span>PD desplegada</span>'
    '<span><span class="sw" style="background:var(--rd)"></span>RD realizada (madura)</span>'
    '<span>- - RD proyectada V1</span></div></div>'
    '<h2>Descomposicion: la subida de 202606 es SCORE, no macro</h2>'
    '<p class="sub">PD con macro (desplegada) vs PD sin macro (solo score + celdas). La brecha entre las dos = aporte macro.</p>'
    '<div class="card">%s'
    '<div class="leg"><span><span class="sw" style="background:var(--acc)"></span>PD con macro (lambda=2)</span>'
    '<span><span class="sw" style="background:var(--nm)"></span>PD sin macro (score + celdas)</span></div>'
    '<div class="note"><b>Lectura:</b> en 202606 AMBAS lineas saltan juntas (~9%%->12.6%%) porque el <b>pd_raw del score salta +28%%</b> (posible re-version del scr_vcadmbnk). La brecha macro es <b>delgada (~1 pt)</b>: la macro solo mece el nivel con el ciclo (baja 2025, sube leve 2026). <b>La subida forward es del score, no del modelo inflando por lambda.</b></div>'
    '</div></div>') % (EC, svg1, svg2)
html = '<title>PD vs RD TC VC</title>' + CSS + body
out = os.path.join(ROOT, 'outputs/pdrd_tc.html'); open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
