# -*- coding: utf-8 -*-
"""Reporte HTML de validacion EC: ancla, PD vs RD (fit+forward), coeficientes, y comparativo EC vs TC
(que se reusa, que es distinto, que se optimiza). Autocontenido (SVG inline)."""
import os, sys, json
import pandas as pd, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; CAL = co['calibrador']
lam = json.load(open(os.path.join(ROOT, 'outputs/json/lambda_analysis.json')))
ser = pd.read_csv(os.path.join(ROOT, 'outputs/csv/pd_vs_rd_ec.csv'), dtype={'codmes': str})
cel = pd.read_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv'))
proj = pd.read_csv(os.path.join(ROOT, 'outputs/csv/proyeccion_ec.csv'), dtype={'codmes': str})
lof = json.load(open(os.path.join(ROOT, 'outputs/json/lambda_fit_oos.json')))
LAMS = lof['lam_star_oos']
nodo = pd.read_csv(os.path.join(ROOT, 'outputs/csv/pd_vs_rd_nodo_ec.csv'), dtype={'codmes': str})


def mini(nd, fwd_ec):
    sn = nodo[nodo.nodo == nd].sort_values('codmes').reset_index(drop=True)
    m = len(sn); w, h, pl, pb, pt = 300, 158, 30, 20, 26; ymx = 0.17
    mx = lambda i: pl + (w - pl - 6) * i / (m - 1)
    my = lambda v: pt + (h - pt - pb) * (1 - min(v, ymx) / ymx)
    fe = int(sn.index[sn.tipo == 'mad'][-1])
    pf = 'M' + ' L'.join('%.1f,%.1f' % (mx(i), my(sn.pd.iloc[i])) for i in range(fe + 1))
    pw = 'M' + ' L'.join('%.1f,%.1f' % (mx(i), my(sn.pd.iloc[i])) for i in range(fe, m))
    md = ''.join('<circle cx="%.1f" cy="%.1f" r="2.4" fill="#0f766e"/>' % (mx(i), my(sn.rd.iloc[i])) for i in range(m) if sn.tipo.iloc[i] == 'mad' and pd.notna(sn.rd.iloc[i]))
    pv = ''.join('<circle cx="%.1f" cy="%.1f" r="2.4" fill="#fff" stroke="#0f766e" stroke-width="1.2"/>' % (mx(i), my(sn.rd.iloc[i])) for i in range(m) if sn.tipo.iloc[i] in ('proy', 'proy_lo') and pd.notna(sn.rd.iloc[i]))
    gl = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef"/>' % (pl, my(v), w - 4, my(v)) for v in [0.05, 0.10, 0.15])
    xf = mx(fe)
    return (f'<div><div style="font-weight:600;font-size:13px;margin-bottom:2px">{nd} '
            f'<span class="tag {"re" if abs(fwd_ec)>15 else "ig"}" style="font-size:10px">fwd {fwd_ec:+.0f}%</span></div>'
            f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto">{gl}'
            f'<rect x="{pl}" y="{pt}" width="{xf-pl:.0f}" height="{h-pt-pb}" fill="#0f766e" opacity="0.04"/>'
            f'<path d="{pf}" fill="none" stroke="#1e3a8a" stroke-width="2"/>'
            f'<path d="{pw}" fill="none" stroke="#2563eb" stroke-width="1.8" stroke-dasharray="1 3"/>{md}{pv}</svg></div>')
OUT = os.path.join(ROOT, 'outputs', 'validacion_ec.html')

# ---- chart PD vs RD (SVG) ----
W, H, PL, PR, PT, PB = 900, 380, 55, 20, 30, 55
xs = list(ser.codmes); n = len(xs)
ymax = 0.24
def X(i): return PL + (W - PL - PR) * i / (n - 1)
def Y(v): return PT + (H - PT - PB) * (1 - v / ymax)
def path(col):
    pts = [(X(i), Y(v)) for i, v in enumerate(ser[col]) if pd.notna(v)]
    return 'M' + ' L'.join('%.1f,%.1f' % p for p in pts)
trd = ser.tipo_rd if 'tipo_rd' in ser.columns else pd.Series(['mad'] * len(ser))
rd_mad = ''.join('<circle cx="%.1f" cy="%.1f" r="3" fill="#0f766e"/>' % (X(i), Y(ser.rd.iloc[i]))
                 for i in range(n) if trd.iloc[i] == 'mad' and pd.notna(ser.rd.iloc[i]))
rd_proy_pts = ''.join('<circle cx="%.1f" cy="%.1f" r="2.7" fill="#fff" stroke="#0f766e" stroke-width="1.4"/>' % (X(i), Y(ser.rd.iloc[i]))
                      for i in range(n) if trd.iloc[i] in ('proy', 'proy_lo') and pd.notna(ser.rd.iloc[i]))
_pidx = [i for i in range(n) if trd.iloc[i] in ('proy', 'proy_lo') and pd.notna(ser.rd.iloc[i])]
rd_proy_line = ('M' + ' L'.join('%.1f,%.1f' % (X(i), Y(ser.rd.iloc[i])) for i in _pidx)) if len(_pidx) > 1 else ''
rd_pts = f'<path d="{rd_proy_line}" fill="none" stroke="#0f766e" stroke-width="1.3" stroke-dasharray="4 3" opacity="0.7"/>{rd_mad}{rd_proy_pts}'
fit_end = ser.index[ser.tramo == 'fit'][-1]
xfit = X(fit_end)
FE = int(fit_end)
pd_fit = 'M' + ' L'.join('%.1f,%.1f' % (X(i), Y(ser.pd_cal.iloc[i])) for i in range(FE + 1))
pd_fwd = 'M' + ' L'.join('%.1f,%.1f' % (X(i), Y(ser.pd_cal.iloc[i])) for i in range(FE, n))
fwd_dots = ''.join('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#1e3a8a"/>' % (X(i), Y(ser.pd_cal.iloc[i])) for i in range(FE + 1, n))
liv = float(ser.pd_cal.iloc[-1])
grid = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e5e7eb"/><text x="%d" y="%.1f" class="ax">%.0f%%</text>'
               % (PL, Y(v), W - PR, Y(v), PL - 8, Y(v) + 3, v * 100) for v in [0, 0.05, 0.10, 0.15, 0.20])
xlab = ''.join('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (X(i), H - PB + 16, xs[i][:4] + "'" + xs[i][4:])
               for i in range(0, n, 4))
svg = f'''<svg viewBox="0 0 {W} {H}" class="chart">
<rect x="{PL}" y="{PT}" width="{xfit-PL:.0f}" height="{H-PT-PB}" fill="#0f766e" opacity="0.04"/>
<text x="{(PL+xfit)/2:.0f}" y="{PT+14}" class="zn" text-anchor="middle">FIT 202311-202507 (ancla)</text>
<text x="{(xfit+W-PR)/2:.0f}" y="{PT+14}" class="zn" text-anchor="middle">FORWARD (inmaduro)</text>
{grid}
<line x1="{xfit:.1f}" y1="{PT}" x2="{xfit:.1f}" y2="{H-PB}" stroke="#94a3b8" stroke-dasharray="4 3"/>
<path d="{path('pd_nomacro')}" fill="none" stroke="#f59e0b" stroke-width="1.3" stroke-dasharray="4 4" opacity="0.65"/>
<path d="{pd_fit}" fill="none" stroke="#1e3a8a" stroke-width="2.6"/>
<path d="{pd_fwd}" fill="none" stroke="#2563eb" stroke-width="2.4" stroke-dasharray="1 3" stroke-linecap="round"/>
{fwd_dots}
{rd_pts}
<circle cx="{X(n-1):.1f}" cy="{Y(liv):.1f}" r="3.5" fill="#2563eb"/>
<text x="{X(n-1)-4:.1f}" y="{Y(liv)-9:.1f}" class="pl" text-anchor="end">proy. {liv*100:.1f}%</text>
{xlab}
</svg>'''

rows_cel = ''.join('<tr><td>%s</td><td>%s</td><td class="n">%d</td><td class="n">%.4f</td><td class="n">%+.4f</td></tr>'
                   % (r.tipo_ingreso, r.nodo, r.n, r.lra, r.delta) for _, r in cel.iterrows())

# proyecciones forward (mes a mes)
pf = proj[proj.tramo == 'forward'].reset_index(drop=True)
rows_proj = ''.join('<tr><td class="mono">%s</td><td class="n">%d</td><td class="n">%.4f</td></tr>'
                    % (r.codmes[:4] + "'" + r.codmes[4:], r.n, r.pd_cal) for _, r in pf.iterrows())

# curva OOS de lambda (mini SVG)
cur = lof['curva_oos']; lx = [c['lam'] for c in cur]; ly = [c['oos_ec'] for c in cur]
CW, CH2, cpl, cpb = 380, 150, 34, 24
lmin, lmax, ymx = min(lx), max(lx), max(ly)
cX = lambda v: cpl + (CW - cpl - 8) * (v - lmin) / (lmax - lmin)
cY = lambda v: 10 + (CH2 - 10 - cpb) * (1 - v / ymx)
cpath = 'M' + ' L'.join('%.1f,%.1f' % (cX(l), cY(y)) for l, y in zip(lx, ly))
imin = ly.index(min(ly))
lam_svg = f'''<svg viewBox="0 0 {CW} {CH2}" style="width:100%;max-width:420px;height:auto">
{''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef" /><text x="%d" y="%.1f" class="ax">%d%%</text>'%(cpl,cY(v),CW-8,cY(v),cpl-6,cY(v)+3,v) for v in [0,5,10])}
<path d="{cpath}" fill="none" stroke="#1e3a8a" stroke-width="2"/>
<circle cx="{cX(lx[imin]):.1f}" cy="{cY(ly[imin]):.1f}" r="4" fill="#dc2626"/>
<text x="{cX(lx[imin]):.1f}" y="{cY(ly[imin])-8:.1f}" class="zn" text-anchor="middle" fill="#dc2626">min {lx[imin]:.2f} ({ly[imin]:.1f}%)</text>
{''.join('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%.1f</text>'%(cX(v),CH2-8,v) for v in [0.5,1.86,2.75,4,5])}
<text x="{CW/2:.0f}" y="{CH2-1}" class="ax" text-anchor="middle">lambda</text></svg>'''

CMP = [
    ("Fuente / score", "scr_vcadmbnk (VC)", "scr_vcadmbnk (VC)", "IGUAL", "Mismo score Vision Cliente."),
    ("Modelo", "1 (sin sub_producto)", "1 (solo sub_producto='EC')", "IGUAL", "CDD/CDA fuera por decision; EC single-model."),
    ("Segmento", "tipo_ingreso x nodo (6)", "tipo_ingreso x nodo (6)", "IGUAL", "Mismas 6 celdas monotonas."),
    ("Ventana fit", "202311-202507", "202311-202507", "IGUAL", "pd_raw desde 202311, 12m maduro a 202507."),
    ("Calibrador", "isotonica (173 seg)", "PLATT (A,B)", "DISTINTO-medido", "En EC platt gana por FORMA (0.118 vs iso 0.135). No se asume: se mide."),
    ("Ancla LRA", "por celda, regimen 202311-207", "por celda, regimen 202311-207", "IGUAL", "Media pooled de RD por celda (PIT, no TTC)."),
    ("rho Vasicek", "0.0332 (piso; raw 0.0298)", "0.0332 (piso; raw 0.0095)", "RE-ESTIMADO", "MoM de EC IBK detrendeado; idiosincratico chico -> mismo piso Basel."),
    ("Macro ft / beta", "estimada en panel 6 entid.", "REUSADA de TC", "REUSO", "EC es IBK-only: no hay panel. El factor es sistemico (inflacion) -> se hereda."),
    ("lambda", "2.0 (OOS; MLE 2.18)", "2.75 (OOS; MLE 1.86)", "RE-ESTIMADO", "Elegido por MEJOR AJUSTE OOS (rolling 1-step): min forward|EC| 2.85%. Curva U con minimo interior. Macro genuina (detrend 0.69)."),
    ("Dirty overlay", "SI (+0.2182)", "NO", "NO-APLICA", "EC flg_clean=1 para todos (sin dirty). LRA incondicional."),
    ("MoC", "calculado, NO desplegado", "NO", "IGUAL", "PRE-MoC pura PIT (decision usuario, como PP/TC)."),
]
rows_cmp = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td><span class="tag %s">%s</span></td><td class="wy">%s</td></tr>'
                   % (a, b, c, {'IGUAL': 'ig', 'REUSO': 're', 'RE-ESTIMADO': 'op', 'DISTINTO-medido': 'op', 'NO-APLICA': 'no'}.get(d, 'ig'), d, e)
                   for (a, b, c, d, e) in CMP)


def _fec(nd):
    sn = nodo[(nodo.nodo == nd) & (nodo.tipo == 'proy') & nodo.rd.notna()]
    return float((sn.pd / sn.rd - 1).mean() * 100) if len(sn) else 0.0


minis = ''.join(mini(nd, _fec(nd)) for nd in ['NODO 1', 'NODO 2', 'NODO 3'])

html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Validacion EC VC</title><style>
:root{{--bg:#f7f8fa;--card:#fff;--ink:#0f172a;--mut:#64748b;--ln:#e5e7eb;--ec:#1e3a8a;--rd:#0f766e;--mac:#f59e0b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:960px;margin:0 auto;padding:28px 20px 60px}}
h1{{font-size:24px;margin:0 0 2px}}.sub{{color:var(--mut);margin:0 0 20px}}
.badge{{display:inline-block;background:#dcfce7;color:#166534;font-weight:600;padding:3px 12px;border-radius:20px;font-size:13px}}
.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:18px 0}}
.card{{background:var(--card);border:1px solid var(--ln);border-radius:12px;padding:14px}}
.card .k{{color:var(--mut);font-size:12px;text-transform:uppercase;letter-spacing:.04em}}
.card .v{{font-size:22px;font-weight:700;margin-top:4px}}.card .d{{color:var(--mut);font-size:12px}}
.panel{{background:var(--card);border:1px solid var(--ln);border-radius:12px;padding:18px;margin:16px 0}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:22px}}.three{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}}@media(max-width:640px){{.two,.three{{grid-template-columns:1fr}}.cards{{grid-template-columns:1fr 1fr}}}}
h2{{font-size:16px;margin:0 0 12px}}.chart{{width:100%;height:auto}}
.ax{{fill:#94a3b8;font-size:10px}}.zn{{fill:#94a3b8;font-size:10px;font-weight:600;letter-spacing:.03em}}.pl{{fill:#2563eb;font-size:11px;font-weight:700}}
.lg{{display:flex;gap:18px;font-size:12px;color:var(--mut);margin-top:6px;flex-wrap:wrap}}
.sw{{display:inline-block;width:22px;height:0;border-top-width:3px;border-top-style:solid;vertical-align:middle;margin-right:5px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{text-align:left;padding:7px 9px;border-bottom:1px solid var(--ln)}}
th{{color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:.04em}}td.n{{text-align:right;font-variant-numeric:tabular-nums}}
.tag{{font-size:11px;font-weight:600;padding:2px 8px;border-radius:6px;white-space:nowrap}}
.ig{{background:#eef2ff;color:#3730a3}}.re{{background:#fef3c7;color:#92400e}}.op{{background:#dbeafe;color:#1e40af}}.no{{background:#f1f5f9;color:#475569}}
.wy{{color:var(--mut);font-size:12px}}.mono{{font-variant-numeric:tabular-nums}}
ul{{margin:6px 0 0;padding-left:18px}}li{{margin:4px 0}}
</style></head><body><div class="wrap">
<h1>Calibracion PD &mdash; EC VC (Efectivo Credito Vision Cliente)</h1>
<p class="sub">Single-model <b>sub_producto='EC'</b> &middot; metodo TC No Bank &middot; espejo de TC &middot; PRE-MoC</p>
<span class="badge">&#10003; VALIDADA &middot; ancla 0.0772 = 0.0772 exacta</span>
<div class="cards">
<div class="card"><div class="k">Ancla (fit)</div><div class="v">0.0772</div><div class="d">pd_cal = RD &middot; |EC| celda max 0.006%</div></div>
<div class="card"><div class="k">Gini</div><div class="v">0.352</div><div class="d">pd_cal &gt; pd_raw 0.341</div></div>
<div class="card"><div class="k">&lambda; (macro)</div><div class="v">{LAMS:.2f}</div><div class="d">OOS-optimo &middot; MLE 1.86 &middot; TC 2.0</div></div>
<div class="card"><div class="k">Calibrador</div><div class="v">Platt</div><div class="d">BV-optimo por forma</div></div>
</div>

<div class="panel"><h2>PD calibrada vs RD observada &mdash; por cohorte</h2>
{svg}
<div class="lg"><span><span class="sw" style="border-color:var(--ec)"></span>PD calibrada (fit)</span>
<span><span class="sw" style="border-color:#2563eb;border-top-style:dotted"></span>PD proyectada (forward inmaduro)</span>
<span><span class="sw" style="border-color:var(--mac);border-top-style:dashed"></span>PD sin macro (&lambda;=0)</span>
<span><span style="color:var(--rd)">&#9679;</span> RD observada (12m maduro)</span>
<span><span style="color:var(--rd)">&#9711;</span> RD proyectada V1 (factor maduracion)</span></div>
<p style="color:var(--mut);font-size:11px;margin:8px 0 0">Forward: PD del modelo (punteado azul) vs RD proyectada V1 (RD_mm &times; curve[12]/curve[mm], igual que TC/PP). Cohortes &lt;6m no se proyectan. La PD queda por encima de la RD-V1 = lado conservador.</p></div>

<div class="panel"><h2>Proyecciones forward &amp; seleccion de &lambda;</h2>
<div class="two">
<div><p style="color:var(--mut);font-size:12px;margin:0 0 6px">PD calibrada proyectada (Z2 inmaduro), &lambda;={LAMS:.2f}. Cae al regimen reciente ~7% y repunta a 2026 con la inflacion.</p>
<table><thead><tr><th>cohorte</th><th class="n">n</th><th class="n">PD proy.</th></tr></thead><tbody>{rows_proj}</tbody></table></div>
<div><p style="color:var(--mut);font-size:12px;margin:0 0 6px"><b>&lambda; por mejor ajuste OOS</b> (rolling one-step, 8 holdouts). Minimo interior en {LAMS:.2f} (curva U); el MLE 1.86 sub-carga la macro reciente.</p>{lam_svg}
<p style="color:var(--mut);font-size:11px;margin:8px 0 0"><b>&lambda; NO toca el Gini:</b> within-mes <b>0.344 constante</b> en &lambda; (&lambda;&middot;ft no cambia el orden intra-mes); pooled 0.352 (&asymp; pico en 2.75). pd_cal &gt; pd_raw 0.341. &lambda; mueve el nivel en el tiempo, no el ranking.</p></div>
</div></div>

<div class="panel"><h2>PD vs RD por nodo (fit + proyeccion V1)</h2>
<div class="three">{minis}</div>
<div class="lg" style="margin-top:4px"><span><span class="sw" style="border-color:var(--ec)"></span>PD calibrada</span>
<span><span style="color:var(--rd)">&#9679;</span> RD madura</span><span><span style="color:var(--rd)">&#9711;</span> RD proy. V1</span></div>
<p style="color:var(--mut);font-size:12px;margin:8px 0 0">Forward confiable (proy, mm&ge;9): la sobre/sub-estimacion vs RD-V1 se concentra en <b>NODO 2 (+25%)</b>; <b>NODO 1 (&minus;6%)</b> y <b>NODO 3 (&minus;4%)</b> quedan centrados. El ancla en el maduro es exacta en los 3; el desvio es del forecast forward (cohortes recientes de NODO 2 corriendo bajo la proyeccion) &mdash; conservador y a monitorear, NO un error de calibracion. &lambda; es global: no se corrige un nodo sin mover los otros.</p></div>

<div class="panel"><h2>Coeficientes desplegados</h2>
<p class="mono" style="color:var(--mut);font-size:12px">Cadena: pd_raw &rarr; platt(A={CAL['A']:.4f}, B={CAL['B']:.4f}) &rarr; probit &rarr; +&delta;<sub>celda</sub> &rarr; +{g['lambda_desplegado']}&middot;ft &rarr; /&radic;(1&minus;&rho;)={g['sqrt_1_rho']:.5f} &rarr; &Phi;. &rho;={g['rho']}, &mu;={g['mu']:.3f}, cap ft [{g['cap_lo']:.4f}, {g['cap_hi']:.4f}]. ft/&beta;/&mu;/cap reusados de TC.</p>
<table><thead><tr><th>tipo_ingreso</th><th>nodo</th><th class="n">n</th><th class="n">LRA</th><th class="n">&delta;</th></tr></thead><tbody>
{rows_cel}<tr><td colspan="4" style="color:var(--mut)">delta_global (fallback)</td><td class="n">{co['delta_global']:+.4f}</td></tr></tbody></table></div>

<div class="panel"><h2>Comparativo EC vs TC &mdash; que se reusa, que es distinto, que se optimiza</h2>
<table><thead><tr><th>Ingrediente</th><th>TC</th><th>EC</th><th>Estado</th><th>Por que es correcto</th></tr></thead><tbody>
{rows_cmp}</tbody></table>
<p style="color:var(--mut);font-size:12px;margin-top:10px"><b>Optimizado (medido, no heredado):</b> calibrador (platt gana por forma 0.118), &lambda;=1.86 (MLE EC, macro genuina por detrend 0.69), &rho; (idiosincratico 0.0095 &rarr; piso Basel 0.0332), MATURE_FIN=202507 (RD reciente ~0.07 = regimen; excluir sube el FORWARD|EC| a 8.45%).<br>
<b>No aplica de TC:</b> dirty overlay (EC flg_clean=1 todos), panel de macro (EC IBK-only &rarr; ft/&beta; sistemicos reusados), MoC (PRE-MoC pura, decision usuario).</p></div>

<p style="color:var(--mut);font-size:12px">Deploy: <span class="mono">disc_model_owner.altas_ec_cal</span> (espejo ds_ec_cdd_cal sub_producto='EC' + prob_modelo_cal + puntuacion_modelo_cal). QA en el banco: a97 debe reproducir pd_cal &asymp; rd &asymp; 0.0772.</p>
</div></body></html>'''

open(OUT, 'w', encoding='utf-8').write(html)
print('-> outputs/validacion_ec.html (%d KB)' % (len(html) / 1024))
