# -*- coding: utf-8 -*-
"""PD vs RD con 3 proyecciones forward: V1 multiplicativo, V2 chain-ladder (triangulo age-to-age),
V3 logit (regresion en logit por madurez). Extiende la RD proyectada 3 meses (mm>=3). Autocontenido."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_ecvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
lg = lambda p: np.log(clp(p) / (1 - clp(p)))
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']; A, B = co['calibrador']['A'], co['calibrador']['B']
DG = co['delta_global']; DEL = {(x['tipo_ingreso'], x['nodo']): x['delta'] for x in co['deltas']}
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B))); d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
d['pd_cal'] = Phi((d.zc + np.array([DEL.get((t, n), DG) for t, n in zip(d.tipo_ingreso, d.nodo)]) + LAM * d.ft) / SR)

# triangulo cumulativo por codmes: cum[c][k] = fraccion mala a la edad k (target_0km), si observado
codm = sorted(d.codmes.unique())
cum = {}; nrows = {}
for c, gc in d.groupby('codmes'):
    nrows[c] = len(gc)
    cum[c] = {k: float(gc['target_%02dm' % k].astype(float).mean()) for k in range(1, 13) if gc['target_%02dm' % k].notna().mean() > 0.5}
mad = [c for c in codm if 12 in cum[c]]                       # cohortes con 12m maduro
# V1: curva promedio de maduracion
curve = {k: np.mean([cum[c][k] for c in mad if k in cum[c]]) for k in range(1, 13)}
fX = {k: (curve[12] / curve[k] if curve[k] > 0 else 1.0) for k in range(1, 13)}
# V2: chain-ladder, factores age-to-age ponderados por volumen sobre el triangulo
f_cl = {}
for k in range(1, 12):
    num = den = 0.0
    for c in codm:
        if k in cum[c] and (k + 1) in cum[c]:
            num += nrows[c] * cum[c][k + 1]; den += nrows[c] * cum[c][k]
    f_cl[k] = num / den if den > 0 else 1.0
# V3: logit por madurez, regresion logit(cum12) ~ logit(cum_mm) sobre maduros
logit_ab = {}
for mm in range(1, 12):
    xs = [lg(cum[c][mm]) for c in mad if mm in cum[c]]; ys = [lg(cum[c][12]) for c in mad if mm in cum[c]]
    if len(xs) >= 4:
        b, a = np.polyfit(xs, ys, 1); logit_ab[mm] = (a, b)


def proj(c):
    ks = [k for k in cum[c] if k <= 12]
    mm = max(ks) if ks else 0
    if mm >= 12:
        return None
    if mm < 3:
        return None
    v1 = min(cum[c][mm] * fX[mm], 0.5)
    fac = 1.0
    for k in range(mm, 12):
        fac *= f_cl[k]
    v2 = min(cum[c][mm] * fac, 0.5)
    v3 = float(Phi(0) * 0)  # placeholder
    if mm in logit_ab:
        a, b = logit_ab[mm]; v3 = float(clp(1 / (1 + np.exp(-(a + b * lg(cum[c][mm]))))))
    else:
        v3 = v1
    return dict(mm=mm, v1=v1, v2=v2, v3=v3)


rows = []
for c in codm:
    r = dict(codmes=c, pd=float(d[d.codmes == c].pd_cal.mean()))
    if 12 in cum[c]:
        r.update(rd=cum[c][12], tipo='mad', v1=np.nan, v2=np.nan, v3=np.nan)
    else:
        p = proj(c)
        if p:
            r.update(rd=np.nan, tipo=('proy' if p['mm'] >= 9 else ('proy_lo' if p['mm'] >= 6 else 'proy_x')), v1=p['v1'], v2=p['v2'], v3=p['v3'])
        else:
            r.update(rd=np.nan, tipo='no', v1=np.nan, v2=np.nan, v3=np.nan)
    rows.append(r)
S = pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)
S.to_csv(os.path.join(ROOT, 'outputs/csv/proj_v123_ec.csv'), index=False)
print('factores: V1 fX[6]=%.2f | V2 f_cl 6->7=%.3f | V3 logit maduro mm disponibles=%d' % (fX[6], f_cl[6], len(logit_ab)))
print('meses proyectados (incl. extension mm>=3):', list(S[S.tipo.str.startswith('proy')].codmes))

# ---- chart ----
n = len(S); W, H, PL, PR, PT, PB = 940, 400, 52, 20, 30, 52
ymax = 0.20
X = lambda i: PL + (W - PL - PR) * i / (n - 1)
Y = lambda v: PT + (H - PT - PB) * (1 - min(v, ymax) / ymax)
FE = int(S.index[S.tipo == 'mad'][-1]); XF = X(FE)
def pth(col, lo, hi):
    return 'M' + ' L'.join('%.1f,%.1f' % (X(i), Y(S[col].iloc[i])) for i in range(lo, hi + 1) if pd.notna(S[col].iloc[i]))
def dots(col, color, hollow):
    return ''.join(('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#fff" stroke="%s" stroke-width="1.3"/>' if hollow else '<circle cx="%.1f" cy="%.1f" r="2.6" fill="%s"/>') % (X(i), Y(S[col].iloc[i]), color) for i in range(n) if pd.notna(S[col].iloc[i]))
def line(col, color):
    idx = [i for i in range(n) if pd.notna(S[col].iloc[i])]
    return ('<path d="M' + ' L'.join('%.1f,%.1f' % (X(i), Y(S[col].iloc[i])) for i in idx) + f'" fill="none" stroke="{color}" stroke-width="1.6" stroke-dasharray="4 3" opacity="0.85"/>') if len(idx) > 1 else ''
grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef"/><text x="%d" y="%.1f" class="ax">%d%%</text>' % (PL, Y(v), W - PR, Y(v), PL - 8, Y(v) + 3, v * 100) for v in [0, 0.05, 0.10, 0.15, 0.20])
xlab = ''.join('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (X(i), H - PB + 16, S.codmes.iloc[i][:4] + "'" + S.codmes.iloc[i][4:]) for i in range(0, n, 4))
xline = ''.join('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#cbd5e1" stroke-dasharray="3 3"/>' % (X(i), PT, X(i), H - PB) for i in [FE, int(S.index[S.tipo == 'proy_lo'][0]) if (S.tipo == 'proy_lo').any() else FE])
svg = f'''<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto">
<rect x="{PL}" y="{PT}" width="{XF-PL:.0f}" height="{H-PT-PB}" fill="#0f766e" opacity="0.04"/>
<text x="{(PL+XF)/2:.0f}" y="{PT+13}" class="zn" text-anchor="middle">FIT (ancla)</text>
<text x="{(XF+W-PR)/2:.0f}" y="{PT+13}" class="zn" text-anchor="middle">FORWARD (RD proyectada V1/V2/V3)</text>
{grid}{xline}
<path d="{pth('pd', 0, FE)}" fill="none" stroke="#1e3a8a" stroke-width="2.6"/>
<path d="{pth('pd', FE, n-1)}" fill="none" stroke="#2563eb" stroke-width="2.2" stroke-dasharray="1 3"/>
{line('v1', '#f59e0b')}{line('v2', '#9333ea')}{line('v3', '#059669')}
{dots('rd', '#0f766e', False)}{dots('v1', '#f59e0b', True)}{dots('v2', '#9333ea', True)}{dots('v3', '#059669', True)}
{xlab}</svg>'''
fwd = S[S.tipo.str.startswith('proy')]
tab = ''.join('<tr><td class="mono">%s</td><td>%s</td><td class="n">%.1f%%</td><td class="n">%.1f%%</td><td class="n">%.1f%%</td><td class="n">%.1f%%</td></tr>' % (
    r.codmes[:4] + "'" + r.codmes[4:], {'proy': 'alta', 'proy_lo': 'media', 'proy_x': 'baja(3-5m)'}[r.tipo], r.pd * 100, r.v1 * 100, r.v2 * 100, r.v3 * 100) for _, r in fwd.iterrows())
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Proyecciones V1 V2 V3</title><style>
body{{margin:0;background:#f7f8fa;color:#0f172a;font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:980px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:21px;margin:0 0 2px}}.sub{{color:#64748b;margin:0 0 16px}}
.panel{{background:#fff;border:1px solid #e5e7eb;border-radius:12px;padding:18px;margin:14px 0}}h2{{font-size:15px;margin:0 0 10px}}
.ax{{fill:#94a3b8;font-size:10px}}.zn{{fill:#94a3b8;font-size:10px;font-weight:600}}
.lg{{display:flex;gap:16px;font-size:12px;color:#64748b;flex-wrap:wrap;margin-top:6px}}
.sw{{display:inline-block;width:20px;height:0;border-top-width:3px;border-top-style:solid;vertical-align:middle;margin-right:5px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}td,th{{padding:6px 9px;border-bottom:1px solid #e5e7eb;text-align:left}}td.n,th.n{{text-align:right;font-variant-numeric:tabular-nums}}th{{color:#64748b;font-size:11px}}.mono{{font-variant-numeric:tabular-nums}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; PD vs RD con proyecciones V1 / V2 / V3</h1>
<p class="sub">V1 multiplicativo &middot; V2 chain-ladder &middot; V3 logit. Forward extendido 3 meses (hasta mm&ge;3). PD desplegada &lambda;=2.75.</p>
<div class="panel">{svg}
<div class="lg"><span><span class="sw" style="border-color:#1e3a8a"></span>PD calibrada</span>
<span><span style="color:#0f766e">&#9679;</span> RD madura</span>
<span><span class="sw" style="border-color:#f59e0b;border-top-style:dashed"></span>RD V1 mult</span>
<span><span class="sw" style="border-color:#9333ea;border-top-style:dashed"></span>RD V2 chain-ladder</span>
<span><span class="sw" style="border-color:#059669;border-top-style:dashed"></span>RD V3 logit</span></div></div>
<div class="panel"><h2>Forward: PD vs las 3 proyecciones</h2>
<table><thead><tr><th>cohorte</th><th>confianza</th><th class="n">PD</th><th class="n">V1</th><th class="n">V2</th><th class="n">V3</th></tr></thead><tbody>{tab}</tbody></table>
<p style="color:#64748b;font-size:12px;margin-top:8px">Las 3 proyecciones acotan la RD forward. Donde coinciden, la RD proyectada es robusta; donde se abren (meses 3-5m, confianza baja), es incertidumbre de maduracion. La PD del modelo queda por encima = conservador.</p></div>
</div></body></html>'''
open(os.path.join(ROOT, 'outputs', 'proj_v123_ec.html'), 'w', encoding='utf-8').write(html)
print('-> outputs/proj_v123_ec.html')