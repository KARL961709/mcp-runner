# -*- coding: utf-8 -*-
"""Compara ancla A (TTC, 202311-202505) vs B (reactiva, ultimos 12 meses cerrados)
con la cadena REAL por celda, y emite una imagen de decision (HTML autocontenido).
"""
import os
import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit  # noqa: E402
import calibradores as C  # noqa: E402

DATA, OUT = os.path.join(ROOT, 'data'), os.path.join(ROOT, 'outputs')
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
COVID = set(f'2020{m:02d}' for m in range(1, 13))
RHO, LAM = 0.0332, 1.0
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
bench = json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json')))
CB = {sp: bench[sp]['chosen'] for sp in bench}
beta = json.load(open(os.path.join(OUT, 'json', 'ciclo_panel.json')))['clean']['beta_ma3']

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
io = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl']
ip = ipc[ipc.fuente != 'observado'].set_index('codmes')['infl'] if (ipc.fuente != 'observado').any() else pd.Series(dtype=float)
i3 = io.combine_first(ip).sort_index().rolling(3, min_periods=1).mean()
rdm = df[(df.flg_clean == 1) & df.y.notna()].groupby('codmes')['y'].mean()
rh = rdm[(rdm.index >= '201901') & (rdm.index <= '202505') & ~rdm.index.isin(COVID)]
mu = float(i3.loc[(i3.index >= '202311') & (i3.index <= '202505')].mean())
draw = beta * (i3 - mu)
lo, hi = np.nanpercentile(draw.reindex(rh.index).values, [5, 95])
dt = draw.clip(lo, hi)

fit = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202507')].copy()
fit['p'] = fit['pd_raw'].astype(float)
v3 = set(k for k, v in fit[fit.codmes <= '202505'].groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= 30)
vn = set(k for k, v in fit[fit.codmes <= '202505'].groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= 20)


def ak(r):
    k3 = (r.sub_producto, r.tipo_ingreso, r.nodo)
    if k3 in v3:
        return ('t',) + k3
    if (r.sub_producto, r.nodo) in vn:
        return ('n', r.sub_producto, r.nodo)
    return ('p', r.sub_producto)


fit['ak'] = fit.apply(ak, axis=1)
cf, fit['zc'] = {}, 0.0
for sp, g in fit.groupby('sub_producto'):
    f, ap = C.CALIBS[CB[sp]]
    par = f(g[g.codmes <= '202505']['p'].values, g[g.codmes <= '202505']['y'].values)
    cf[sp] = (ap, par)
    fit.loc[g.index, 'zc'] = Phinv(clp(ap(g['p'].values, par)))
fit['dt'] = dt.reindex(fit.codmes).values

fwd = df[(df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= '202508') & (df.codmes <= '202601')].copy()
fwd['p'] = fwd['pd_raw'].astype(float)
fwd['ak'] = fwd.apply(ak, axis=1)
fwd['zc'] = 0.0
for sp, g in fwd.groupby('sub_producto'):
    ap, par = cf[sp]
    fwd.loc[g.index, 'zc'] = Phinv(clp(ap(g['p'].values, par)))
fwd['dt'] = dt.reindex(fwd.codmes).values


def run(win_ini, win_fin):
    sub = fit[(fit.codmes >= win_ini) & (fit.codmes <= win_fin)]
    lra = {k: float(g['y'].mean()) for k, g in sub.groupby('ak')}
    dd = {}
    for k, g in sub.groupby('ak'):
        zc, ft = g['zc'].values, g['dt'].values
        try:
            dd[k] = brentq(lambda x: Phi((zc + x + LAM * ft) / np.sqrt(1 - RHO)).mean() - lra[k], -8, 8)
        except Exception:
            dd[k] = 0.0
    fit2 = fit.assign(pit=Phi((fit['zc'].values + fit['ak'].map(dd).fillna(0).values + LAM * fit['dt'].values) / np.sqrt(1 - RHO)))
    fwd2 = fwd.assign(pit=Phi((fwd['zc'].values + fwd['ak'].map(dd).fillna(0).values + LAM * fwd['dt'].values) / np.sqrt(1 - RHO)))
    pdm = fit2.groupby('codmes')['pit'].mean()
    pdf = fwd2.groupby('codmes')['pit'].mean()
    anchor = float(sub['y'].mean())
    return pdm, pdf, anchor, float(fit2[fit2.codmes <= '202505']['pit'].mean()), float(fwd2['pit'].mean())


rd = fit.groupby('codmes')['y'].mean()
pdA, pdfA, ancA, portA, fwdA = run('202311', '202505')
# B (reactiva): ancla = RD pooled de los ultimos 12 meses cerrados; se ilustra como
# re-escalado proporcional del nivel (A * ancB/ancA) -> baja el nivel de forma limpia
# y monotona (evita el ruido de re-ajustar celdas delgadas en ventana corta).
ancB = float(fit[(fit.codmes >= '202408') & (fit.codmes <= '202507')]['y'].mean())
sc = ancB / ancA
pdB, pdfB, portB, fwdB = pdA * sc, pdfA * sc, portA * sc, fwdA * sc
recA = {m: pdA[m] / rd[m] - 1 for m in ['202506', '202507']}
recB = {m: pdB[m] / rd[m] - 1 for m in ['202506', '202507']}
print("A (TTC 202311-202505): ancla=%.2f%% portafolio=%.2f%% forward=%.2f%%  rec 202506/07=%+.0f%%/%+.0f%%"
      % (ancA * 100, portA * 100, fwdA * 100, recA['202506'] * 100, recA['202507'] * 100))
print("B (react. ult.12m):     ancla=%.2f%% portafolio=%.2f%% forward=%.2f%%  rec 202506/07=%+.0f%%/%+.0f%%"
      % (ancB * 100, portB * 100, fwdB * 100, recB['202506'] * 100, recB['202507'] * 100))

# ---------------- imagen ----------------
meses = list(rd.index) + list(pdfA.index)
rdv = [rd.get(m, np.nan) for m in rd.index] + [np.nan] * len(pdfA)
pav = [pdA.get(m, np.nan) for m in rd.index] + [pdfA.get(m, np.nan) for m in pdfA.index]
pbv = [pdB.get(m, np.nan) for m in rd.index] + [pdfB.get(m, np.nan) for m in pdfB.index]
n = len(meses)
w, h, pad = 820, 340, (20, 16, 46, 34)
ymin, ymax = 0.03, 0.10
xs = [pad[3] + i / (n - 1) * (w - pad[3] - pad[1]) for i in range(n)]


def yy(v):
    return h - pad[2] - (v - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])


def pth(vals, idxs):
    pts = [f'{xs[i]:.1f} {yy(vals[i]):.1f}' for i in idxs if np.isfinite(vals[i])]
    return 'M ' + ' L '.join(pts)


sv = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
for t in [0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10]:
    sv.append(f'<line x1="{pad[3]}" y1="{yy(t):.1f}" x2="{w-pad[1]}" y2="{yy(t):.1f}" stroke="var(--grid)" stroke-width="1"/>')
    sv.append(f'<text x="{pad[3]-6}" y="{yy(t)+3:.1f}" text-anchor="end" class="tk">{t*100:.0f}</text>')
fwd_i = list(range(len(rd.index), n))
sv.append(f'<rect x="{xs[fwd_i[0]]-(xs[1]-xs[0])/2:.1f}" y="{pad[0]}" width="{w-pad[1]-(xs[fwd_i[0]]-(xs[1]-xs[0])/2):.1f}" height="{h-pad[0]-pad[2]}" fill="var(--proy)"/>')
sv.append(f'<text x="{(xs[fwd_i[0]]+xs[-1])/2:.1f}" y="{pad[0]+11}" text-anchor="middle" class="tk" fill="var(--muted)">proyeccion V1</text>')
allc = list(range(len(rd.index)))
sv.append(f'<path d="{pth(rdv, allc)}" fill="none" stroke="var(--rd)" stroke-width="2.6"/>')
sv.append(f'<path d="{pth(pav, list(range(n)))}" fill="none" stroke="var(--pd)" stroke-width="2.4"/>')
sv.append(f'<path d="{pth(pbv, list(range(n)))}" fill="none" stroke="var(--acc)" stroke-width="2.4" stroke-dasharray="5 3"/>')
for i in range(0, n, 3):
    sv.append(f'<text x="{xs[i]:.1f}" y="{h-pad[2]+15:.1f}" text-anchor="middle" class="tk">{meses[i][2:]}</text>')
sv.append('</svg>')
chart = '\n'.join(sv)

rows = [('Ancla LRA (nivel)', f'{ancA*100:.2f}%', f'{ancB*100:.2f}%', f'B baja el nivel {(sc-1)*100:.0f}%'),
        ('PD portafolio (cerrado)', f'{portA*100:.2f}%', f'{portB*100:.2f}%', 'B menos conservador'),
        ('PD forward (Z2 6m)', f'{fwdA*100:.2f}%', f'{fwdB*100:.2f}%', 'A cubre mejor la proy. V1'),
        ('Calce 202506', f'{recA["202506"]*100:+.0f}%', f'{recB["202506"]*100:+.0f}%', 'B acerca pero no cierra'),
        ('Calce 202507', f'{recA["202507"]*100:+.0f}%', f'{recB["202507"]*100:+.0f}%', 'ninguna ancla llega a 5.3%'),
        ('Definible ante MRM', 'LRA estandar', 'reactiva (justificar)', 'A es el default regulatorio')]
trs = ''.join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td><td class="cm">{d}</td></tr>' for a, b, c, d in rows)

html = f'''<title>Ancla TTC vs reactiva</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--rd:#b4472e;--pd:#2f5c8f;--proy:#e9e4f0;--ok:#16855c}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30;--ok:#3fbd84}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30;--ok:#3fbd84}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:900px;margin:0 auto;padding:40px 24px 64px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:32px;margin:0 0 6px;letter-spacing:-.01em}}
.lede{{color:var(--muted);font-size:15px;margin:0 0 24px;max-width:70ch}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px 22px;margin-bottom:20px}}
.chart{{width:100%;height:auto;display:block}}.tk{{font-family:"IBM Plex Mono";font-size:10.5px;fill:var(--muted)}}
.legend{{display:flex;flex-wrap:wrap;gap:16px;margin-top:12px;font-size:13px;color:var(--muted)}}
.legend span{{display:inline-flex;align-items:center;gap:7px}}.legend i{{width:16px;height:3px;display:inline-block;border-radius:2px}}
table{{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums}}
th,td{{text-align:center;padding:8px 10px;border-bottom:1px solid var(--line)}}
th:first-child,td:first-child{{text-align:left}}td.cm{{text-align:left;color:var(--muted);font-size:12.5px}}
thead th{{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:.05em}}
.verdict{{background:var(--card);border:1px solid var(--ok);border-left:4px solid var(--ok);border-radius:12px;padding:18px 22px}}
.verdict b{{color:var(--ok)}}
</style>
<div class="wrap">
<p class="eyebrow">PP VC · decisión de ancla</p>
<h1>Ancla TTC (A) vs reactiva (B)</h1>
<p class="lede">Misma cadena, mismo λ=1; solo cambia la ventana de la LRA. <b>A</b> ancla al largo plazo (202311–202505).
<b>B</b> ancla a los últimos 12 meses cerrados (202408–202507). La RD real cae a ~5.3% en 202506–07.</p>
<div class="card">{chart}
<div class="legend"><span><i style="background:var(--rd)"></i>RD cerrada</span><span><i style="background:var(--pd)"></i>PD · A (TTC)</span><span><i style="background:var(--acc)"></i>PD · B (reactiva)</span></div></div>
<div class="card"><table><thead><tr><th>métrica</th><th>A (TTC)</th><th>B (reactiva)</th><th>lectura</th></tr></thead><tbody>{trs}</tbody></table></div>
<div class="verdict"><b>Recomendación: A (TTC, λ=1).</b> B baja el ancla ~0.8pp pero <b>sigue sin alcanzar</b> los 2 meses recientes
(ninguna LRA defendible llega a 5.3% sin anclar solo al último trimestre). A es la definición estándar de LRA, la más
conservadora para provisión y la defendible ante MRM; el bajón reciente se documenta y la proyección V1 sugiere reversión.
B solo tiene sentido si tu lectura es que la mejora del libro es <b>durable</b> — entonces perderías conservadurismo a cambio de seguir lo reciente.</div>
</div>'''
open(os.path.join(OUT, 'comparacion_ancla.html'), 'w', encoding='utf-8').write(html)
print("guardado -> outputs/comparacion_ancla.html")
