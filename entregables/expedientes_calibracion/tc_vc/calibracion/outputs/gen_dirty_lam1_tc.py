# -*- coding: utf-8 -*-
"""Vista DIRTY con lambda_dirty=1 (propuesta) vs lambda=2 (desplegado). Global + por nodo, RD proy V1.
El clean NO cambia (sigue lambda=2). Solo la rama dirty baja su carga macro; delta_dirty re-anclado."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_tcvc as C
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; SR = g['sqrt_1_rho']; DIRTY2 = co['dirty']['delta']
iso = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_iso_tc.csv')).sort_values('x_lo').reset_index(drop=True)
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
def isot(p):
    p = clp(p.astype(float)); xl=iso.x_lo.values;xh=iso.x_hi.values;yl=iso.y_lo.values;yh=iso.y_hi.values
    j = np.clip(np.searchsorted(xl, p, side='right') - 1, 0, len(xl) - 1); w = np.where(xh[j] > xl[j], (p - xl[j]) / (xh[j] - xl[j]), 0.0)
    return clp(yl[j] + (yh[j] - yl[j]) * w)
ibk = df[(df.flg_ibk == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
ibk['ft'] = ftm.reindex(ibk.codmes).fillna(0.0).values; ibk['z'] = Phinv(isot(ibk.pd_raw.values))
D = ibk[ibk.flg_clean == 0].copy()
# re-anclar delta_dirty a lambda=1 sobre el maduro (mature EC=0)
mat = D[(D.codmes <= C.MATURE_FIN) & D.target_12m.notna()].copy(); mat['y'] = mat.target_12m.astype(float)
DIRTY1 = brentq(lambda s: Phi((mat.z.values + s + 1.0 * mat.ft.values) / SR).mean() - mat.y.mean(), -3, 3)
ibk['pd2'] = Phi((ibk.z + DIRTY2 + 2.0 * ibk.ft) / SR)   # desplegado
ibk['pd1'] = Phi((ibk.z + DIRTY1 + 1.0 * ibk.ft) / SR)   # propuesta
D = ibk[ibk.flg_clean == 0].copy()
matd = D[D.codmes <= C.MATURE_FIN]; curve = {m: matd['target_%02dm' % m].astype(float).mean() for m in range(1, 13)}; fX = {m: curve[12] / curve[m] for m in range(1, 13)}

def serie(sub, pdc):
    rows = []
    for c, gc in sub.groupby('codmes'):
        r = dict(codmes=c, pd=float(gc[pdc].mean()))
        if gc.target_12m.notna().mean() > 0.5:
            r['rd'] = float(gc.target_12m.astype(float).mean()); r['tipo'] = 'mad'
        else:
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=1)
            if mm < 6: r['rd'] = np.nan; r['tipo'] = 'proy'
            else: r['rd'] = min(gc['target_%02dm' % mm].astype(float).mean() * fX[mm], 0.30); r['tipo'] = 'proy' if mm >= 9 else 'proy_lo'
        rows.append(r)
    return pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)

INI = '202401'
g2 = serie(D[D.codmes >= INI], 'pd2'); g1 = serie(D[D.codmes >= INI], 'pd1')
nod1 = {n: serie(D[(D.nodo == n) & (D.codmes >= INI)], 'pd1') for n in ['NODO 1', 'NODO 2', 'NODO 3']}
# EC forward-fiable por nodo, antes/despues
def ecfwd(pdc):
    o = {}
    for n in ['NODO 1', 'NODO 2', 'NODO 3']:
        s = D[(D.nodo == n) & (D.codmes >= '202508') & (D.codmes <= '202510')]
        ecs = []
        for c, gc in s.groupby('codmes'):
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=1)
            if mm >= 9:
                rd = gc['target_%02dm' % mm].astype(float).mean() * fX[mm]; ecs.append(100 * (gc[pdc].mean() / rd - 1))
        o[n] = np.mean(ecs)
    return o
e2, e1 = ecfwd('pd2'), ecfwd('pd1')

W, H, ML, MR, MT, MB = 960, 340, 52, 18, 20, 44
x0, x1, y0, y1 = ML, W - MR, MT, H - MB
def chart(series_list, ylo, yhi, ref, ticks, refline=None):
    N = len(ref); xi = lambda i: x0 + i / (N - 1) * (x1 - x0); sy = lambda v: y1 - (v - ylo) / (yhi - ylo) * (y1 - y0)
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="grid"/><text x="%d" y="%.1f" class="yt">%d%%</text>' % (x0, sy(v), x1, sy(v), x0 - 7, sy(v) + 3, v * 100) for v in ticks)
    xt = ''.join('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="grid"/><text x="%.1f" y="%d" class="xt">%s.%s</text>' % (xi(i), y1, xi(i), y1 + 4, xi(i), y1 + 17, c[:4], c[4:]) for i, c in enumerate(ref) if c[4:] in ('01', '07'))
    fwd0 = next((i for i, c in enumerate(ref) if c >= '202508'), None)
    band = '' if fwd0 is None else '<rect x="%.1f" y="%d" width="%.1f" height="%d" class="fwd"/><text x="%.1f" y="%d" class="zone">forward</text>' % (xi(fwd0), y0, x1 - xi(fwd0), y1 - y0, xi(fwd0) + 6, y0 + 12)
    parts = band + grid + xt
    idx = {c: i for i, c in enumerate(ref)}
    if refline is not None:
        parts += '<polyline points="%s" class="pdref"/>' % ' '.join('%.1f,%.1f' % (xi(idx[r.codmes]), sy(r.pd)) for _, r in refline.iterrows())
    for s, cls in series_list:
        parts += '<polyline points="%s" class="pdl %s"/>' % (' '.join('%.1f,%.1f' % (xi(idx[r.codmes]), sy(r.pd)) for _, r in s.iterrows()), cls)
        mad = s[s.tipo == 'mad']; pro = s[s.tipo.isin(['proy', 'proy_lo']) & s.rd.notna()].sort_values('codmes'); prolo = s[(s.tipo == 'proy_lo') & s.rd.notna()]
        parts += ''.join('<circle cx="%.1f" cy="%.1f" r="2.8" class="rdd %s"/>' % (xi(idx[r.codmes]), sy(r.rd), cls) for _, r in mad.iterrows())
        if len(pro): parts += '<polyline points="%s" class="rdp %s"/>' % (' '.join('%.1f,%.1f' % (xi(idx[r.codmes]), sy(r.rd)) for _, r in pro.iterrows()), cls)
        parts += ''.join('<circle cx="%.1f" cy="%.1f" r="3.2" class="rdlo %s"/>' % (xi(idx[r.codmes]), sy(r.rd), cls) for _, r in prolo.iterrows())
    return '<svg viewBox="0 0 %d %d" class="chart">%s</svg>' % (W, H, parts)

ref = sorted(D[D.codmes >= INI].codmes.unique())
svg_g = chart([(g1, 'cDty')], 0.06, 0.32, ref, [0.06, 0.12, 0.18, 0.24, 0.30], refline=g2)
svg_n = chart([(nod1['NODO 1'], 'cN1'), (nod1['NODO 2'], 'cN2'), (nod1['NODO 3'], 'cN3')], 0.02, 0.34, ref, [0.02, 0.10, 0.18, 0.26, 0.34])

CSS = """<style>
:root{--paper:#FBFAF7;--panel:#fff;--ink:#191C20;--mut:#5C626B;--grid:#E8E4DC;--fwd:#F3EFE7;--dty:#B4453C;--ref:#9AA0A6;--n1:#4C9A6B;--n2:#D19A2E;--n3:#B4453C;}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--grid:#2A3037;--fwd:#1E2329;--dty:#E2695D;--ref:#6B7178;--n1:#6FCf90;--n2:#E0B24E;--n3:#E2695D;}}
:root[data-theme=dark]{--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--grid:#2A3037;--fwd:#1E2329;--dty:#E2695D;--ref:#6B7178;--n1:#6FCf90;--n2:#E0B24E;--n3:#E2695D;}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font-family:'IBM Plex Sans',system-ui,sans-serif}
.wrap{max-width:1020px;margin:0 auto;padding:32px 24px 52px}h1{font-family:'Spectral',Georgia,serif;font-weight:600;font-size:25px;margin:0 0 3px}h2{font-family:'Spectral',Georgia,serif;font-weight:600;font-size:18px;margin:24px 0 3px}
.sub{color:var(--mut);font-size:13.5px;margin:0 0 14px}.tag{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--dty);font-weight:600;margin-bottom:8px}
.card{background:var(--panel);border:1px solid var(--grid);border-radius:14px;padding:16px 20px 8px;margin-bottom:8px}.chart{width:100%;height:auto;overflow:visible}
.grid{stroke:var(--grid);stroke-width:1}.yt,.xt{fill:var(--mut);font-size:11px;font-family:'IBM Plex Mono',monospace}.yt{text-anchor:end}.xt{text-anchor:middle}
.fwd{fill:var(--fwd)}.zone{fill:var(--mut);font-size:11px;font-style:italic;opacity:.8}
.pdl{fill:none;stroke-width:2.3}.pdref{fill:none;stroke:var(--ref);stroke-width:1.6;stroke-dasharray:2 3;opacity:.85}.rdp{fill:none;stroke-width:1.6;stroke-dasharray:5 4;opacity:.8}
.cDty{stroke:var(--dty)}.cDty.rdd{fill:var(--dty)}.cN1{stroke:var(--n1)}.cN1.rdd{fill:var(--n1)}.cN2{stroke:var(--n2)}.cN2.rdd{fill:var(--n2)}.cN3{stroke:var(--n3)}.cN3.rdd{fill:var(--n3)}
.rdd{stroke:none}.rdlo{fill:var(--paper);stroke-width:1.6}.cN1.rdlo{stroke:var(--n1)}.cN2.rdlo{stroke:var(--n2)}.cN3.rdlo{stroke:var(--n3)}.cDty.rdlo{stroke:var(--dty)}
.leg{display:flex;gap:18px;flex-wrap:wrap;font-size:12.5px;color:var(--mut);margin-top:10px}.leg span{display:inline-flex;align-items:center;gap:6px}.sw{width:16px;height:3px;border-radius:2px;display:inline-block}
.note{font-size:12.5px;color:var(--mut);margin-top:10px}.note b{color:var(--ink)}
</style>"""
body = (
    '<div class="wrap"><div class="tag">TC VC - IBK - DIRTY - PROPUESTA lambda_dirty=1 (clean sigue en 2) - delta_dirty re-anclado %.4f</div>'
    '<h1>Dirty con &lambda;_dirty = 1 (propuesta) vs desplegado</h1>'
    '<p class="sub">Linea roja gruesa = PD propuesta (&lambda;_dirty=1). Linea gris punteada = PD desplegada (&lambda;=2). Puntos = RD madura. Punteado rojo = RD proyectada. El mature queda igual (anclado); cambia el forward.</p>'
    '<h2>1. Dirty global &mdash; propuesta vs desplegado</h2><div class="card">%s'
    '<div class="leg"><span><span class="sw" style="background:var(--dty)"></span>PD &lambda;_dirty=1 (propuesta)</span>'
    '<span><span class="sw" style="background:var(--ref)"></span>PD &lambda;=2 (desplegado)</span></div>'
    '<div class="note"><b>Lectura:</b> la linea roja (propuesta) va un poco por ENCIMA de la gris en el forward &mdash; se acerca a la RD. El mature no se mueve (ambas ancladas). Forward-fiable global: &minus;22.6%% &rarr; &minus;19.2%%.</div></div>'
    '<h2>2. Dirty por nodo (&lambda;_dirty=1)</h2><div class="card">%s'
    '<div class="leg"><span><span class="sw" style="background:var(--n1)"></span>NODO 1</span><span><span class="sw" style="background:var(--n2)"></span>NODO 2</span><span><span class="sw" style="background:var(--n3)"></span>NODO 3</span></div>'
    '<div class="note"><b>Forward-fiable (2508-10), antes &rarr; despues:</b> '
    'NODO 1 %+.0f%% &rarr; %+.0f%% &middot; <b>NODO 2 %+.0f%% &rarr; %+.0f%%</b> (casi cerrado) &middot; NODO 3 %+.0f%% &rarr; %+.0f%% (parcial; el resto es regimen &rarr; monitoreo). '
    'El clean no se toca.</div></div>'
    '</div>') % (DIRTY1, svg_g, svg_n, e2['NODO 1'], e1['NODO 1'], e2['NODO 2'], e1['NODO 2'], e2['NODO 3'], e1['NODO 3'])
html = '<title>Dirty lambda_dirty=1 TC VC</title>' + CSS + body
out = os.path.join(ROOT, 'outputs/dirty_lam1_tc.html'); open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html)); print('DIRTY1(lam=1)=%.4f DIRTY2(lam=2)=%.4f'%(DIRTY1, DIRTY2))
print('forward EC nodo antes(l2):', {k: round(v, 1) for k, v in e2.items()}); print('forward EC nodo despues(l1):', {k: round(v, 1) for k, v in e1.items()})
