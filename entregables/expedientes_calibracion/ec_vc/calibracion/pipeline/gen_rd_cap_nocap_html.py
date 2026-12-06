# -*- coding: utf-8 -*-
"""RD (madura + proyectada V1) vs PD forward CAPEADA (actual) vs SIN CAPEAR. 4 paneles (agg + nodos).
Muestra como la PD forward baja sin capear (ft mas negativo en 2025) y por que hunde N1/N3."""
import os, glob, json, warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
import sys; sys.path.insert(0, '.'); sys.path.insert(0, 'src')
import calibradores as K
Phi, Phinv = norm.cdf, norm.ppf; clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open('outputs/json/coeficientes_finales.json')); g = co['globales']; LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']; A, B = co['calibrador']['A'], co['calibrador']['B']
gm = json.load(open('outputs/json/macro_rho.json')); beta, mu, CLO, CHI = gm['beta_panel'], gm['mu'], gm['cap_lo'], gm['cap_hi']
ftcap = pd.read_csv('outputs/csv/coef_ft_mes.csv', dtype={'codmes': str}).set_index('codmes')['ft']
mac = pd.read_csv('../../TCNOBANK/ENTREGA_TCNB/Data/macro_tcnb.csv', dtype={'codmes': str}); mac['infl'] = mac.infl.astype(float); mac = mac.sort_values('codmes')
mac['ma3'] = mac.infl.rolling(3, min_periods=1).mean(); ftraw = (beta * (mac.ma3 - mu)).values; ftraw = pd.Series(ftraw, index=mac.codmes)
paths = glob.glob('../Reproceso/ecvc_fit/*'); d = pd.concat([pd.read_parquet(p) for p in paths if os.path.isfile(p)], ignore_index=True); d['codmes'] = d.codmes.astype(str)
d = d[(d.flg_ibk == 1) & (d.flg_clean == 1) & d.pd_raw.notna()].copy()
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B)))
NODOS = ['NODO 1', 'NODO 2', 'NODO 3']; MAT = '202507'


def pdcal(ftser):
    ft = ftser.reindex(d.codmes).fillna(0).values
    mt = d[(d.codmes >= '202311') & (d.codmes <= MAT) & d.target_12m.notna()].copy(); mt['y'] = mt.target_12m.astype(float); mt['ft'] = ftser.reindex(mt.codmes).fillna(0).values
    dl = {}
    for k, s in mt.groupby(['tipo_ingreso', 'nodo']): dl[k] = brentq(lambda x: Phi((s.zc.values + x + LAM * s.ft.values) / SR).mean() - s.y.mean(), -9, 9, xtol=1e-9)
    return Phi((d.zc + np.array([dl[(t, n)] for t, n in zip(d.tipo_ingreso, d.nodo)]) + LAM * ft) / SR)


d['pd_cap'] = pdcal(ftcap); d['pd_unc'] = pdcal(ftraw)


def serie(sub):
    mat = sub[sub.codmes <= MAT]; curve = {m: float(mat['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}; fX = {m: (curve[12] / curve[m] if curve[m] > 0 else 1.0) for m in range(1, 13)}
    rows = []
    for c, gc in sub[sub.codmes >= '202311'].groupby('codmes'):
        r = dict(codmes=c, cap=float(gc.pd_cap.mean()), unc=float(gc.pd_unc.mean()))
        if gc.target_12m.notna().mean() > 0.5: r['rd'], r['tipo'] = float(gc.target_12m.astype(float).mean()), 'mad'
        else:
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)
            r['rd'], r['tipo'] = (min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.5), ('proy' if mm >= 9 else 'proy_lo')) if mm >= 6 else (np.nan, 'no')
        rows.append(r)
    return pd.DataFrame(rows).sort_values('codmes').reset_index(drop=True)


def chart(sub, big=False):
    s = serie(sub); m = len(s); w = 920 if big else 300; h = 300 if big else 178; pl, pb, pt = 44, 22, 14; ymx = 0.16
    xs = list(s.codmes); mx = lambda i: pl + (w - pl - 8) * i / (m - 1); my = lambda v: pt + (h - pt - pb) * (1 - min(v, ymx) / ymx)
    fe = int(s.index[s.tipo == 'mad'][-1]); xf = mx(fe)
    def pth(col, lo, hi): return 'M' + ' L'.join('%.1f,%.1f' % (mx(i), my(s[col].iloc[i])) for i in range(lo, hi + 1) if pd.notna(s[col].iloc[i]))
    md = ''.join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#0f766e"/>' % (mx(i), my(s.rd.iloc[i]), 2.8 if big else 2.1) for i in range(m) if s.tipo.iloc[i] == 'mad' and pd.notna(s.rd.iloc[i]))
    pvi = [i for i in range(m) if s.tipo.iloc[i] in ('proy', 'proy_lo') and pd.notna(s.rd.iloc[i])]
    pv = ''.join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fff" stroke="#0f766e" stroke-width="1.3"/>' % (mx(i), my(s.rd.iloc[i]), 2.8 if big else 2.1) for i in pvi)
    grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef2f7"/><text x="%d" y="%.1f" class="ax">%d%%</text>' % (pl, my(v), w - 4, my(v), pl - 6, my(v) + 3, v * 100) for v in [0.05, 0.10, 0.15])
    xl = ''.join('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (mx(i), h - 7, xs[i][2:4] + "'" + xs[i][4:6]) for i in range(0, m, 4 if big else 6))
    return (f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto">{grid}'
            f'<rect x="{pl}" y="{pt}" width="{xf-pl:.0f}" height="{h-pt-pb}" fill="#0f766e" opacity="0.04"/><line x1="{xf:.1f}" y1="{pt}" x2="{xf:.1f}" y2="{h-pb}" stroke="#cbd5e1" stroke-dasharray="3 3"/>'
            f'<path d="{pth("cap",0,fe)}" fill="none" stroke="#d97706" stroke-width="{2.4 if big else 2}"/><path d="{pth("cap",fe,m-1)}" fill="none" stroke="#d97706" stroke-width="2" stroke-dasharray="1 3"/>'
            f'<path d="{pth("unc",0,m-1)}" fill="none" stroke="#7c3aed" stroke-width="1.7" stroke-dasharray="5 3"/>{md}{pv}{xl}</svg>')


AG = chart(d, True); N = {nd: chart(d[d.nodo == nd]) for nd in NODOS}
lg = ('<div class="lg"><span><i class="l" style="border-color:#d97706"></i>PD CAPEADA (actual)</span>'
      '<span><i class="l" style="border-color:#7c3aed;border-top-style:dashed"></i>PD SIN CAPEAR</span>'
      '<span><i class="d" style="background:#0f766e"></i>RD madura</span><span><i class="o"></i>RD proyectada V1</span></div>')
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RD y proyecciones: cap vs sin cap</title><style>
:root{{--bg:#f6f7f9;--pnl:#fff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:1000px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:20px;margin:0 0 3px}}.sub{{color:var(--mut);margin:0 0 14px;max-width:82ch}}
.panel{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:16px;margin:12px 0}}h2{{font-size:13px;margin:0 0 8px;color:#334155;text-transform:uppercase;letter-spacing:.04em}}
.three{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}}@media(max-width:680px){{.three{{grid-template-columns:1fr}}}}
.ax{{fill:#94a3b8;font-size:9px;font-variant-numeric:tabular-nums}}.t{{font-weight:650;font-size:13px;margin-bottom:2px}}
.lg{{display:flex;gap:16px;font-size:11.5px;color:var(--mut);flex-wrap:wrap;margin-top:8px}}
.lg i.l{{display:inline-block;width:18px;height:0;border-top-width:2.6px;border-top-style:solid;vertical-align:middle;margin-right:5px}}
.lg i.d{{display:inline-block;width:9px;height:9px;border-radius:50%;background:#0f766e;vertical-align:middle;margin-right:5px}}
.lg i.o{{display:inline-block;width:9px;height:9px;border-radius:50%;background:#fff;border:1.3px solid #0f766e;vertical-align:middle;margin-right:5px}}
.note{{font-size:12.5px;color:#475569;margin-top:8px}}.note b{{color:var(--ink)}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; RD y proyecciones: PD capeada vs sin capear</h1>
<p class="sub">RD observada (puntos) vs PD forward del modelo en dos versiones: <b style="color:#d97706">capeada</b> (la desplegada) y <b style="color:#7c3aed">sin capear</b> (ft_raw). Sin capear el ft es m&aacute;s negativo en 2025 &rarr; la PD forward baja para todos por igual.</p>
<div class="panel"><h2>Agregado</h2>{AG}{lg}
<p class="note">Sin capear (morado) la PD forward queda <b>por debajo</b> de la capeada (naranja): el agregado pasa de +6% a +2% vs la RD proyectada. Mejor al agregado, pero es un corrimiento <b>global</b>.</p></div>
<div class="panel"><h2>Por nodo</h2><div class="three">
<div><div class="t">NODO 1</div>{N['NODO 1']}</div>
<div><div class="t">NODO 2</div>{N['NODO 2']}</div>
<div><div class="t">NODO 3</div>{N['NODO 3']}</div>
</div>{lg}
<p class="note">Sin capear baja a los tres por igual: <b>N2</b> mejora (+31&rarr;+25%) pero <b>N1</b> (&minus;4&rarr;&minus;8%) y <b>N3</b> (&minus;10&rarr;&minus;14%) se <b>hunden</b> m&aacute;s bajo la RD. Por eso descapear no sirve: mueve a todos, cuando solo N2 est&aacute; mal. El overlay (solo N2) es lo correcto.</p></div>
</div></body></html>'''
open('outputs/rd_cap_nocap_ec.html', 'w', encoding='utf-8').write(html)
print('-> outputs/rd_cap_nocap_ec.html')
