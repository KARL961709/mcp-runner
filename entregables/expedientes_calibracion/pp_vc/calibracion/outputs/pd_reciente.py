# -*- coding: utf-8 -*-
"""Evolutivo con la PD extendida al MES MAS RECIENTE scoreado (202607).
RD real -> 202507 (ultimo maduro). PD modelo -> 202607 (todo lo scoreado, macro observado).
V1 proyecta la RD de las inmaduras hasta donde hay >=3m observados (~202604).
Clean pooled (ambos productos), cadena desplegada nodo-aware."""
import os
import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import calibradores as C  # noqa: E402

DATA, OUT = os.path.join(ROOT, 'data'), os.path.join(ROOT, 'outputs')
TCNB = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data'
COVID = set(f'2020{m:02d}' for m in range(1, 13))
RHO, LAM = 0.0332, 1.0
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
CB = {sp: json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json')))[sp]['chosen'] for sp in ['PP_CD', 'PP_FACIL']}
beta = json.load(open(os.path.join(OUT, 'json', 'ciclo_panel.json')))['clean']['beta_ma3']

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
i3 = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl'].rolling(3, min_periods=1).mean()  # observado -> 202607
rdm = df[(df.flg_clean == 1) & df.y.notna()].groupby('codmes')['y'].mean()
rh = rdm[(rdm.index >= '201901') & (rdm.index <= '202505') & ~rdm.index.isin(COVID)]
mu = float(i3.loc[(i3.index >= '202311') & (i3.index <= '202505')].mean())
draw = beta * (i3 - mu)
lo, hi = np.nanpercentile(draw.reindex(rh.index).values, [5, 95])
dt = draw.clip(lo, hi)

cl = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() & (df.codmes >= '202311') & (df.codmes <= '202505')].copy()
cl['p'] = cl.pd_raw.astype(float)
v3 = set(k for k, v in cl.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= 30)
vn = set(k for k, v in cl.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= 20)


def ak(r):
    k3 = (r.sub_producto, r.tipo_ingreso, r.nodo)
    if k3 in v3:
        return 't|%s|%s|%s' % k3
    if (r.sub_producto, r.nodo) in vn:
        return 'n|%s|%s' % (r.sub_producto, r.nodo)
    return 'p|%s' % r.sub_producto


cf = {}
cl['zc'] = 0.0
for sp, g in cl.groupby('sub_producto'):
    f, ap = C.CALIBS[CB[sp]]
    par = f(g.p.values, g.y.values)
    cf[sp] = (ap, par)
    cl.loc[g.index, 'zc'] = Phinv(clp(ap(g.p.values, par)))
cl['ak'] = cl.apply(ak, axis=1)
cl['dt'] = dt.reindex(cl.codmes).values
lra = {k: float(g.y.mean()) for k, g in cl.groupby('ak')}
dd = {}
for k, g in cl.groupby('ak'):
    zc, ft = g.zc.values, g.dt.values
    dd[k] = brentq(lambda x: Phi((zc + x + LAM * ft) / np.sqrt(1 - RHO)).mean() - lra[k], -8, 8)

# PD clean para TODO lo scoreado (202311-202607)
allc = df[(df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= '202311') & (df.codmes <= '202607')].copy()
allc['ak'] = allc.apply(ak, axis=1)
zc = np.zeros(len(allc))
for sp, g in allc.groupby('sub_producto'):
    ap, par = cf[sp]
    zc[allc.index.get_indexer(g.index)] = Phinv(clp(ap(g.pd_raw.astype(float).values, par)))
allc['pit'] = Phi((zc + allc.ak.map(dd).fillna(0).values + LAM * dt.reindex(allc.codmes).values) / np.sqrt(1 - RHO))
pd_m = allc.groupby('codmes')['pit'].mean()
rd_m = allc[allc.y.notna() & (allc.codmes <= '202507')].groupby('codmes')['y'].mean()

# V1 hasta donde haya >=3m observados
cl2 = df[(df.flg_clean == 1) & df.pd_raw.notna()].copy()
cl2['ci'] = cl2.codmes.astype(int)
rows = []
for cm, g in cl2.groupby('ci'):
    fila = {'cm': cm}
    for hh in range(1, 13):
        v = g['target_%02dm' % hh].astype(float)
        ok = v.notna().sum()
        fila['rd_%d' % hh] = float(v.sum() / ok) if ok > 0 else np.nan
    rows.append(fila)
met = pd.DataFrame(rows).set_index('cm').sort_index()
mat = met[(met.index <= 202507) & (~met.index.isin([int(x) for x in COVID]))]
dev = {mm: float((mat[(mat['rd_%d' % mm] > 0) & (mat['rd_12'] > 0)]['rd_12'] / mat[(mat['rd_%d' % mm] > 0) & (mat['rd_12'] > 0)]['rd_%d' % mm]).median())
       for mm in range(1, 12) if ((mat['rd_%d' % mm] > 0) & (mat['rd_12'] > 0)).sum() >= 3}
rp = {}
for cm in range(202508, 202608):
    hh = min((2026 * 12 + 7) - (cm // 100 * 12 + cm % 100), 11)
    while hh >= 1 and (('rd_%d' % hh) not in met.columns or cm not in met.index or pd.isna(met.loc[cm, 'rd_%d' % hh]) or met.loc[cm, 'rd_%d' % hh] <= 0):
        hh -= 1
    if hh < 3 or hh not in dev or cm not in met.index:
        continue
    col = 'rd_%d' % hh
    rb = float(met.loc[cm, col])
    ven = (met.index >= 202401) & (~met.index.isin([int(x) for x in COVID]))
    hr = met.loc[ven & (met.index <= cm), col].dropna()
    hr = hr[hr > 0].values
    s2 = met.loc[ven & (met.index < cm)]
    hd = (s2.loc[(s2['rd_12'] > 0) & (s2[col] > 0), 'rd_12'] / s2.loc[(s2['rd_12'] > 0) & (s2[col] > 0), col]).values
    if len(hr) and len(hd):
        rng = float(np.sum(hr < rb) / (len(hr) - 1)) if len(hr) > 1 else 1.0
        rp[str(cm)] = rb * float(np.percentile(hd, (1 - rng) * 100))

print("PD mas reciente: %s = %.2f%%   (RD real hasta %s; V1 hasta %s)"
      % (pd_m.index.max(), pd_m.iloc[-1] * 100, rd_m.index.max(), max(rp.keys())))
allm = sorted(pd_m.index)
rdd = {k: float(v) for k, v in rd_m.items()}
pdd = {k: float(v) for k, v in pd_m.items()}

# ---- render ----
w, h, pad = 900, 330, (22, 16, 46, 42)
ymin, ymax = 0.03, 0.12
n = len(allm)
xs = [pad[3] + i / (n - 1) * (w - pad[3] - pad[1]) for i in range(n)]
hw = (xs[1] - xs[0]) / 2
ys = lambda v: h - pad[2] - (v - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])
S = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
for t in [0.03, 0.05, 0.07, 0.09, 0.11]:
    S.append(f'<line x1="{pad[3]}" y1="{ys(t):.1f}" x2="{w-pad[1]}" y2="{ys(t):.1f}" stroke="var(--grid)" stroke-width="1"/>')
    S.append(f'<text x="{pad[3]-6}" y="{ys(t)+3:.1f}" text-anchor="end" class="tk">{t*100:.0f}</text>')
# bandas: proy V1 (donde hay rp) y "PD sin RD ni proy" (mas alla)
imm = [i for i, mm in enumerate(allm) if mm > '202507']
pjs = [i for i, mm in enumerate(allm) if mm in rp]
if imm:
    S.append(f'<rect x="{xs[imm[0]]-hw:.1f}" y="{pad[0]}" width="{w-pad[1]-(xs[imm[0]]-hw):.1f}" height="{h-pad[0]-pad[2]}" fill="var(--proy)"/>')
    S.append(f'<text x="{xs[imm[0]]+4:.1f}" y="{pad[0]+11}" class="tk" fill="var(--muted)">inmaduro: PD del modelo (RD por realizar)</text>')
ci = [i for i, mm in enumerate(allm) if mm in rdd]


def path(idxs, get):
    pts = [f'{xs[i]:.1f} {ys(get(allm[i])):.1f}' for i in idxs if get(allm[i]) is not None]
    return 'M ' + ' L '.join(pts)


S.append(f'<path d="{path(ci, lambda m: rdd.get(m))}" fill="none" stroke="var(--rd)" stroke-width="2.4"/>')
if pjs:
    S.append(f'<path d="{path([ci[-1]]+pjs, lambda m: rdd.get(m, rp.get(m)))}" fill="none" stroke="var(--rd)" stroke-width="2.1" stroke-dasharray="5 4"/>')
S.append(f'<path d="{path(list(range(n)), lambda m: pdd.get(m))}" fill="none" stroke="var(--pd)" stroke-width="2.4"/>')
S.append(f'<circle cx="{xs[-1]:.1f}" cy="{ys(pdd[allm[-1]]):.1f}" r="4" fill="var(--pd)"/>')
S.append(f'<text x="{xs[-1]:.1f}" y="{ys(pdd[allm[-1]])-8:.1f}" text-anchor="end" class="lb" fill="var(--pd)">PD {allm[-1][2:]}={pdd[allm[-1]]*100:.1f}%</text>')
for i in range(0, n, 3):
    S.append(f'<text x="{xs[i]:.1f}" y="{h-pad[2]+15:.1f}" text-anchor="middle" class="tk">{allm[i][2:]}</text>')
S.append('</svg>')
chart = '\n'.join(S)

html = f'''<title>PD al mes reciente</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--rd:#b4472e;--pd:#2f5c8f;--proy:#e9e4f0}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--proy:#241f30}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:960px;margin:0 auto;padding:40px 24px 60px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:29px;margin:0 0 6px}}
.lede{{color:var(--muted);font-size:15px;margin:0 0 20px;max-width:80ch}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}}
.chart{{width:100%;height:auto;display:block}}.tk{{font-family:"IBM Plex Mono";font-size:10px;fill:var(--muted)}}.lb{{font-family:"IBM Plex Sans";font-size:12px;font-weight:600}}
.legend{{display:flex;gap:16px;margin-top:12px;font-size:12.5px;color:var(--muted)}}.legend span{{display:inline-flex;align-items:center;gap:7px}}.legend i{{width:16px;height:3px;border-radius:2px;display:inline-block}}
.note{{background:var(--card);border:1px solid var(--acc);border-left:4px solid var(--acc);border-radius:12px;padding:14px 18px;margin-top:20px;font-size:13.5px}}.note b{{color:var(--acc)}}
</style>
<div class="wrap">
<p class="eyebrow">PP VC · PD al mes más reciente</p>
<h1>PD del libro actual (hasta 202607)</h1>
<p class="lede">La PD (salida del modelo) no necesita target maduro: se computa para <b>toda cohorte scoreada</b>, hasta el mes más
reciente (202607) con macro observado. La RD realizada solo llega a 202507 (maduro); la proyección V1 estima la RD de las
inmaduras donde hay ≥3 meses observados; y la PD sigue hasta 202607 = la PD del stock más fresco.</p>
<div class="card">{chart}
<div class="legend"><span><i style="background:var(--rd)"></i>RD realizada (→202507)</span><span><i style="background:var(--rd);opacity:.5"></i>RD proy V1</span><span><i style="background:var(--pd)"></i>PD modelo (→202607)</span></div></div>
<div class="note"><b>Por qué la PD reciente sube a {pdd[allm[-1]]*100:.1f}%:</b> es el modelo PIT reaccionando al <b>repunte inflacionario</b> —
IPC_ma3 pasó de 1.5% (2025) a <b>4.0% (202606-07)</b>, por encima de μ (2.42%) → el factor macro sube la PD; y el score del libro
reciente también subió (pd_raw 10.4%→12.6%). No es un error: una PD forward-looking <b>no espera a que los defaults ocurran</b>, se
adelanta al deterioro macro. Por eso queda arriba de la RD realizada (5.3%, que fue bajo inflación baja) y de la V1 (8%, basada en
mora temprana previa al repunte). <b>Uso en producción:</b> ésta es la PD del stock vigente; en 202608+ entra la senda IPC proyectada (Base/Opt/Pes).</div>
</div>'''
open(os.path.join(OUT, 'pd_reciente.html'), 'w', encoding='utf-8').write(html)
print('guardado -> outputs/pd_reciente.html')
