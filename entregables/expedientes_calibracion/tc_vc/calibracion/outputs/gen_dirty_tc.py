# -*- coding: utf-8 -*-
"""Vista DIRTY (flg_clean=0): PD calibrada desplegada vs RD, global y por nodo, con proyeccion
forward V1 (maduracion propia del dirty). Single model, isotonica, lambda=2, overlay dirty plano."""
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

paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
ibk = df[(df.flg_ibk == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
ibk['pr'] = ibk.pd_raw.astype(float)
f, ap = K.CALIBS[CH]
fitm = ibk[(ibk.flg_clean == 1) & (ibk.codmes <= C.MATURE_FIN) & ibk.target_12m.notna()]  # isotonica del clean (desplegada)
par = f(fitm.pr.values, fitm.target_12m.astype(float).values)
ibk['zc'] = Phinv(clp(ap(ibk.pr.values, par)))
ibk['ft'] = ftm.reindex(ibk.codmes).fillna(0.0).values
ibk['pd'] = Phi((ibk.zc + DIRTY + LAM * ibk.ft) / SR)   # overlay dirty plano (desplegado)
ibk['ymat'] = ibk.target_12m.astype(float)

D = ibk[ibk.flg_clean == 0].copy()   # solo dirty
# maduracion V1 PROPIA del dirty (los malos del dirty realizan mas rapido)
matd = D[D.codmes <= C.MATURE_FIN]
curve = {m: matd['target_%02dm' % m].astype(float).mean() for m in range(1, 13)}
fX = {m: curve[12] / curve[m] if curve[m] > 0 else 1.0 for m in range(1, 13)}


def serie(sub):
    rows = []
    for c, gc in sub.groupby('codmes'):
        r = dict(codmes=c, pd=float(gc.pd.mean()), n=int(len(gc)))
        if gc.ymat.notna().mean() > 0.5:
            r['rd'] = float(gc.ymat.mean()); r['tipo'] = 'mad'
        else:
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=1)
            if mm < 6:            # <6m: factor de maduracion del dirty >2.2x -> proyeccion sin sentido
                r['rd'] = np.nan; r['tipo'] = 'proy'
            else:
                r['rd'] = min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.30)
                r['tipo'] = 'proy' if mm >= 9 else 'proy_lo'   # 6-8m = baja confianza (factor 1.4-2.2x)
        rows.append(r)
    return pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)


INI = '202401'
glob_d = serie(D[D.codmes >= INI])
nod = {nd: serie(D[(D.nodo == nd) & (D.codmes >= INI)]) for nd in ['NODO 1', 'NODO 2', 'NODO 3']}
# EC pooled (fit maduro) por nodo, para las notas
ecn = {}
for nd in ['NODO 1', 'NODO 2', 'NODO 3']:
    s = D[(D.nodo == nd) & (D.codmes >= C.SCORE_INI) & (D.codmes <= C.MATURE_FIN) & D.ymat.notna()]
    ecn[nd] = (100 * (s.pd.mean() / s.ymat.mean() - 1), s.ymat.mean())

W, H, ML, MR, MT, MB = 960, 340, 52, 18, 20, 44
x0, x1, y0, y1 = ML, W - MR, MT, H - MB


def chart(series_list, ylo, yhi, ref, ticks):
    N = len(ref); xi = lambda i: x0 + i / (N - 1) * (x1 - x0)
    sy = lambda v: y1 - (v - ylo) / (yhi - ylo) * (y1 - y0)
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" class="grid"/><text x="%d" y="%.1f" class="yt">%d%%</text>' % (x0, sy(v), x1, sy(v), x0 - 7, sy(v) + 3, v * 100) for v in ticks)
    xt = ''.join('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" class="grid"/><text x="%.1f" y="%d" class="xt">%s.%s</text>' % (xi(i), y1, xi(i), y1 + 4, xi(i), y1 + 17, c[:4], c[4:]) for i, c in enumerate(ref) if c[4:] in ('01', '07'))
    fwd0 = next((i for i, c in enumerate(ref) if c >= '202508'), None)
    band = '' if fwd0 is None else '<rect x="%.1f" y="%d" width="%.1f" height="%d" class="fwd"/><text x="%.1f" y="%d" class="zone">forward</text>' % (xi(fwd0), y0, x1 - xi(fwd0), y1 - y0, xi(fwd0) + 6, y0 + 12)
    parts = band + grid + xt
    for s, cls in series_list:
        idx = {c: i for i, c in enumerate(ref)}
        pdln = ' '.join('%.1f,%.1f' % (xi(idx[r.codmes]), sy(r.pd)) for _, r in s.iterrows())
        parts += '<polyline points="%s" class="pdl %s"/>' % (pdln, cls)
        mad = s[s.tipo == 'mad']
        pro = s[s.tipo.isin(['proy', 'proy_lo']) & s.rd.notna()].sort_values('codmes')
        prolo = s[(s.tipo == 'proy_lo') & s.rd.notna()]
        parts += ''.join('<circle cx="%.1f" cy="%.1f" r="2.8" class="rdd %s"/>' % (xi(idx[r.codmes]), sy(r.rd), cls) for _, r in mad.iterrows())
        if len(pro):
            proln = ' '.join('%.1f,%.1f' % (xi(idx[r.codmes]), sy(r.rd)) for _, r in pro.iterrows())
            parts += '<polyline points="%s" class="rdp %s"/>' % (proln, cls)
        parts += ''.join('<circle cx="%.1f" cy="%.1f" r="3.2" class="rdlo %s"/>' % (xi(idx[r.codmes]), sy(r.rd), cls) for _, r in prolo.iterrows())
    return '<svg viewBox="0 0 %d %d" class="chart">%s</svg>' % (W, H, parts)


ref = sorted(D[D.codmes >= INI].codmes.unique())
svg_g = chart([(glob_d, 'cDty')], 0.06, 0.32, ref, [0.06, 0.12, 0.18, 0.24, 0.30])
svg_n = chart([(nod['NODO 1'], 'cN1'), (nod['NODO 2'], 'cN2'), (nod['NODO 3'], 'cN3')], 0.02, 0.34, ref, [0.02, 0.10, 0.18, 0.26, 0.34])

CSS = """<style>
:root{--paper:#FBFAF7;--panel:#fff;--ink:#191C20;--mut:#5C626B;--grid:#E8E4DC;--fwd:#F3EFE7;--dty:#B4453C;--n1:#4C9A6B;--n2:#D19A2E;--n3:#B4453C;}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--grid:#2A3037;--fwd:#1E2329;--dty:#E2695D;--n1:#6FCf90;--n2:#E0B24E;--n3:#E2695D;}}
:root[data-theme=dark]{--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--grid:#2A3037;--fwd:#1E2329;--dty:#E2695D;--n1:#6FCf90;--n2:#E0B24E;--n3:#E2695D;}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font-family:'IBM Plex Sans',system-ui,sans-serif}
.wrap{max-width:1020px;margin:0 auto;padding:32px 24px 52px}h1{font-family:'Spectral',Georgia,serif;font-weight:600;font-size:25px;margin:0 0 3px}h2{font-family:'Spectral',Georgia,serif;font-weight:600;font-size:18px;margin:24px 0 3px}
.sub{color:var(--mut);font-size:13.5px;margin:0 0 14px}.tag{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--dty);font-weight:600;margin-bottom:8px}
.card{background:var(--panel);border:1px solid var(--grid);border-radius:14px;padding:16px 20px 8px;margin-bottom:8px}.chart{width:100%;height:auto;overflow:visible}
.grid{stroke:var(--grid);stroke-width:1}.yt,.xt{fill:var(--mut);font-size:11px;font-family:'IBM Plex Mono',monospace}.yt{text-anchor:end}.xt{text-anchor:middle}
.fwd{fill:var(--fwd)}.zone{fill:var(--mut);font-size:11px;font-style:italic;opacity:.8}
.pdl{fill:none;stroke-width:2.3}.rdp{fill:none;stroke-width:1.6;stroke-dasharray:5 4;opacity:.8}
.cDty{stroke:var(--dty)}.cDty.rdd{fill:var(--dty)}
.cN1{stroke:var(--n1)}.cN1.rdd{fill:var(--n1)}.cN2{stroke:var(--n2)}.cN2.rdd{fill:var(--n2)}.cN3{stroke:var(--n3)}.cN3.rdd{fill:var(--n3)}
.rdd{stroke:none}
.rdlo{fill:var(--paper);stroke-width:1.6}.cN1.rdlo{stroke:var(--n1)}.cN2.rdlo{stroke:var(--n2)}.cN3.rdlo{stroke:var(--n3)}.cDty.rdlo{stroke:var(--dty)}
.leg{display:flex;gap:18px;flex-wrap:wrap;font-size:12.5px;color:var(--mut);margin-top:10px}.leg span{display:inline-flex;align-items:center;gap:6px}.sw{width:16px;height:3px;border-radius:2px;display:inline-block}
.note{font-size:12.5px;color:var(--mut);margin-top:10px}.note b{color:var(--ink)}
</style>"""
body = (
    '<div class="wrap"><div class="tag">TC VC - IBK - DIRTY (flg_clean=0) - isotonica lambda=2 - overlay plano +%.3f - PRE-MoC</div>'
    '<h1>Calibracion del DIRTY: PD vs RD</h1>'
    '<p class="sub">Linea = PD calibrada desplegada. Puntos llenos = RD madura. Punteado = RD proyectada V1. Circulos huecos = proyeccion de BAJA confianza (cohorte 6-8m; el dirty madura empinado, factor 1.4-2.2x). Franja = forward. Cohortes &lt;6m no se proyectan.</p>'
    '<h2>1. Dirty global</h2><div class="card">%s'
    '<div class="leg"><span><span class="sw" style="background:var(--dty)"></span>dirty (flg_clean=0)</span></div>'
    '<div class="note"><b>Lectura:</b> en agregado la PD calibrada va pegada a la RD del dirty (~14%%, 1.7x el clean); el overlay de nivel (+%.3f) ancla la media a la LRA_dirty. Forward sube con la macro y el score.</div></div>'
    '<h2>2. Dirty por nodo</h2><div class="card">%s'
    '<div class="leg"><span><span class="sw" style="background:var(--n1)"></span>NODO 1</span>'
    '<span><span class="sw" style="background:var(--n2)"></span>NODO 2</span>'
    '<span><span class="sw" style="background:var(--n3)"></span>NODO 3</span></div>'
    '<div class="note"><b>Lectura (overlay plano):</b> '
    'NODO 2 calza (EC %+.1f%%). NODO 1 corre <b>caliente</b> (EC %+.1f%%): la linea va sobre los puntos -> lo arregla el overlay por nodo. '
    'NODO 3 (EC %+.1f%% en ventana) tiene el <b>salto reciente</b> 202504-07 (RD 11%%->28%%): la linea queda por debajo de los puntos, y no es macro ni nivel -> monitoreo. '
    'El score ya lo sigue (pd_raw sube), por eso el forward de NODO 3 gira hacia arriba.</div></div>'
    '</div>') % (DIRTY, svg_g, DIRTY, svg_n, ecn['NODO 2'][0], ecn['NODO 1'][0], ecn['NODO 3'][0])
html = '<title>Dirty TC VC PD vs RD</title>' + CSS + body
out = os.path.join(ROOT, 'outputs/dirty_tc.html'); open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
print('EC pooled dirty por nodo:', {k: round(v[0], 1) for k, v in ecn.items()})
print('meses: global %d | ref %d (%s..%s)' % (len(glob_d), len(ref), ref[0], ref[-1]))
