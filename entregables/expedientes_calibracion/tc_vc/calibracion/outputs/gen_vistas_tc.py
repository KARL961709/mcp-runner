# -*- coding: utf-8 -*-
"""Vistas: (1) clean vs dirty (PD calibrada + RD + proy), (2) por nodo (PD vs RD NODO 1/2/3),
(3) celdas ti x nodo cross-section. Single model, isotonica, lambda=2."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_tcvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']; CH = co['calibrador']['tipo']
DIRTY = co['dirty']['delta']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
dl = {(d['tipo_ingreso'], d['nodo']): d['delta'] for d in co['deltas']}; DG = co['delta_global']

paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
df['codmes'] = df.codmes.astype(str)
ibk = df[(df.flg_ibk == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
ibk['pr'] = ibk.pd_raw.astype(float)
f, ap = K.CALIBS[CH]
fitm = ibk[(ibk.flg_clean == 1) & (ibk.codmes <= C.MATURE_FIN) & ibk.target_12m.notna()]
par = f(fitm.pr.values, fitm.target_12m.astype(float).values)
ibk['zc'] = Phinv(clp(ap(ibk.pr.values, par)))
ibk['ft'] = ftm.reindex(ibk.codmes).fillna(0.0).values
ibk['delta'] = np.where(ibk.flg_clean == 0, DIRTY, [dl.get((t, n), DG) for t, n in zip(ibk.tipo_ingreso, ibk.nodo)])
ibk['pd'] = Phi((ibk.zc + ibk.delta + LAM * ibk.ft) / SR)
ibk['ymat'] = ibk.target_12m.astype(float)

# maduracion V1 (clean, para proyeccion)
mat = ibk[(ibk.flg_clean == 1) & (ibk.codmes <= C.MATURE_FIN)]
curve = {m: mat['target_%02dm' % m].astype(float).mean() for m in range(1, 13)}
fX = {m: curve[12] / curve[m] if curve[m] > 0 else 1.0 for m in range(1, 13)}


def serie(sub):
    rows = []
    for c, gc in sub.groupby('codmes'):
        r = dict(codmes=c, pd=float(gc.pd.mean()))
        if gc.ymat.notna().mean() > 0.5:
            r['rd'] = float(gc.ymat.mean()); r['tipo'] = 'mad'
        else:
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=1)
            r['rd'] = min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.6); r['tipo'] = 'proy'
        rows.append(r)
    return pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)


clean = serie(ibk[(ibk.flg_clean == 1) & (ibk.codmes >= '202401')])
dirty = serie(ibk[(ibk.flg_clean == 0) & (ibk.codmes >= '202401')])
nodos = {nd: serie(ibk[(ibk.flg_clean == 1) & (ibk.nodo == nd) & (ibk.codmes >= '202401')]) for nd in ['NODO 1', 'NODO 2', 'NODO 3']}

W, H, ML, MR, MT, MB = 960, 360, 52, 18, 20, 44
x0, x1, y0, y1 = ML, W - MR, MT, H - MB


def chart(series_list, ylo, yhi, codmes_ref, ticks):
    N = len(codmes_ref)
    xi = lambda i: x0 + i / (N - 1) * (x1 - x0)
    sy = lambda v: y1 - (v - ylo) / (yhi - ylo) * (y1 - y0)
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="grid"/><text x="%d" y="%.1f" class="yt">%d%%</text>' % (x0, sy(v), x1, sy(v), x0 - 7, sy(v) + 3, v * 100) for v in ticks)
    xt = ''.join('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="grid"/><text x="%.1f" y="%d" class="xt">%s.%s</text>' % (xi(i), y1, xi(i), y1 + 4, xi(i), y1 + 17, c[:4], c[4:]) for i, c in enumerate(codmes_ref) if c[4:] in ('01', '07'))
    fwd0 = next((i for i, c in enumerate(codmes_ref) if c >= '202508'), None)
    band = '' if fwd0 is None else '<rect x="%.1f" y="%d" width="%.1f" height="%d" class="fwd"/><text x="%.1f" y="%d" class="zone">forward</text>' % (xi(fwd0), y0, x1 - xi(fwd0), y1 - y0, xi(fwd0) + 6, y0 + 12)
    parts = band + grid + xt
    for s, cls in series_list:
        idx = {c: i for i, c in enumerate(codmes_ref)}
        pdln = ' '.join('%.1f,%.1f' % (xi(idx[r.codmes]), sy(r.pd)) for _, r in s.iterrows())
        parts += '<polyline points="%s" class="pdl %s"/>' % (pdln, cls)
        mad = s[s.tipo == 'mad']; pro = s[s.tipo == 'proy']
        parts += ''.join('<circle cx="%.1f" cy="%.1f" r="2.8" class="rdd %s"/>' % (xi(idx[r.codmes]), sy(r.rd), cls) for _, r in mad.iterrows())
        if len(pro):
            proln = ' '.join('%.1f,%.1f' % (xi(idx[r.codmes]), sy(r.rd)) for _, r in pro.iterrows())
            parts += '<polyline points="%s" class="rdp %s"/>' % (proln, cls)
    return '<svg viewBox="0 0 %d %d" class="chart">%s</svg>' % (W, H, parts)


ref = sorted(ibk[ibk.codmes >= '202401'].codmes.unique())
svg_cd = chart([(clean, 'cCln'), (dirty, 'cDty')], 0.04, 0.22, ref, [0.04, 0.08, 0.12, 0.16, 0.20])
svg_nd = chart([(nodos['NODO 1'], 'cN1'), (nodos['NODO 2'], 'cN2'), (nodos['NODO 3'], 'cN3')], 0.02, 0.18, ref, [0.02, 0.06, 0.10, 0.14, 0.18])
# celdas cross-section (LRA vs PD vs RD, madura fit)
cel = pd.read_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv'))
celrows = ''.join('<tr><td>%s | %s</td><td>%d</td><td>%.2f%%</td><td>%.2f%%</td><td>%.2f%%</td></tr>' % (
    r.tipo_ingreso, r.nodo, r.n, r.lra * 100, r.pd_pit * 100, r.rd * 100) for _, r in cel.iterrows())

CSS = """<style>
:root{--paper:#FBFAF7;--panel:#fff;--ink:#191C20;--mut:#5C626B;--grid:#E8E4DC;--fwd:#F3EFE7;--cln:#0F6E6A;--dty:#B4453C;--n1:#4C9A6B;--n2:#D19A2E;--n3:#B4453C;}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--grid:#2A3037;--fwd:#1E2329;--cln:#4FC7C0;--dty:#E2695D;--n1:#6FCf90;--n2:#E0B24E;--n3:#E2695D;}}
:root[data-theme=dark]{--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--grid:#2A3037;--fwd:#1E2329;--cln:#4FC7C0;--dty:#E2695D;--n1:#6FCf90;--n2:#E0B24E;--n3:#E2695D;}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font-family:'IBM Plex Sans',system-ui,sans-serif}
.wrap{max-width:1020px;margin:0 auto;padding:32px 24px 52px}h1{font-family:'Spectral',Georgia,serif;font-weight:600;font-size:25px;margin:0 0 3px}h2{font-family:'Spectral',Georgia,serif;font-weight:600;font-size:18px;margin:24px 0 3px}
.sub{color:var(--mut);font-size:13.5px;margin:0 0 14px}.tag{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--cln);font-weight:600;margin-bottom:8px}
.card{background:var(--panel);border:1px solid var(--grid);border-radius:14px;padding:16px 20px 8px;margin-bottom:8px}.chart{width:100%;height:auto;overflow:visible}
.grid{stroke:var(--grid);stroke-width:1}.yt,.xt{fill:var(--mut);font-size:11px;font-family:'IBM Plex Mono',monospace}.yt{text-anchor:end}.xt{text-anchor:middle}
.fwd{fill:var(--fwd)}.zone{fill:var(--mut);font-size:11px;font-style:italic;opacity:.8}
.pdl{fill:none;stroke-width:2.3}.rdp{fill:none;stroke-width:1.6;stroke-dasharray:5 4;opacity:.8}
.cCln{stroke:var(--cln)}.cCln.rdd{fill:var(--cln)}.cDty{stroke:var(--dty)}.cDty.rdd{fill:var(--dty)}
.cN1{stroke:var(--n1)}.cN1.rdd{fill:var(--n1)}.cN2{stroke:var(--n2)}.cN2.rdd{fill:var(--n2)}.cN3{stroke:var(--n3)}.cN3.rdd{fill:var(--n3)}
.rdd{stroke:none}
.leg{display:flex;gap:18px;flex-wrap:wrap;font-size:12.5px;color:var(--mut);margin-top:10px}.leg span{display:inline-flex;align-items:center;gap:6px}.sw{width:16px;height:3px;border-radius:2px;display:inline-block}
.note{font-size:12.5px;color:var(--mut);margin-top:10px}.note b{color:var(--ink)}
table{width:100%;border-collapse:collapse;font-size:12.5px;margin-top:6px}th,td{text-align:right;padding:5px 8px;border-bottom:1px solid var(--grid)}th{color:var(--mut);font-weight:600}td:first-child,th:first-child{text-align:left}
</style>"""
body = (
    '<div class="wrap"><div class="tag">TC VC - IBK - single model (isotonica, lambda=2) - PRE-MoC</div>'
    '<h1>Vistas de calibracion: clean/dirty y por nodo</h1>'
    '<p class="sub">Lineas = PD calibrada (desplegada). Puntos = RD realizada (madura). Punteado = RD proyectada V1 (forward).</p>'
    '<h2>1. Clean vs Dirty</h2><div class="card">%s'
    '<div class="leg"><span><span class="sw" style="background:var(--cln)"></span>clean (flg_clean=1)</span>'
    '<span><span class="sw" style="background:var(--dty)"></span>dirty (flg_clean=0, +overlay)</span></div>'
    '<div class="note"><b>Lectura:</b> el dirty corre ~1.7x mas alto que el clean (RD 14%% vs 8%%); ambos con la PD calibrada pegada a su RD. El overlay dirty (+%.3f) es de nivel (no por celda).</div></div>'
    '<h2>2. Por nodo (clean)</h2><div class="card">%s'
    '<div class="leg"><span><span class="sw" style="background:var(--n1)"></span>NODO 1 (bajo)</span>'
    '<span><span class="sw" style="background:var(--n2)"></span>NODO 2 (medio)</span>'
    '<span><span class="sw" style="background:var(--n3)"></span>NODO 3 (alto)</span></div>'
    '<div class="note"><b>Lectura:</b> los 3 nodos separan monotono (NODO 1 ~4%% -> NODO 3 ~12-17%%) y la PD calibrada sigue a cada RD. Es el eje de riesgo del modelo.</div></div>'
    '<h2>3. Celdas ti x nodo (fit maduro)</h2><div class="card">'
    '<table><tr><th>celda</th><th>n</th><th>LRA</th><th>PD calibrada</th><th>RD</th></tr>%s</table>'
    '<div class="note">Ancla exacta: PD calibrada == LRA == RD por celda (metodo TC No Bank).</div></div>'
    '</div>') % (svg_cd, DIRTY, svg_nd, celrows)
html = '<title>Vistas TC VC clean-dirty-nodo</title>' + CSS + body
out = os.path.join(ROOT, 'outputs/vistas_tc.html'); open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html), '| clean %d dirty %d meses' % (len(clean), len(dirty)))
