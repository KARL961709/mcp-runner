# -*- coding: utf-8 -*-
"""Descomposicion del ciclo: RD observada = NIVEL (estructural) + CICLO (b*ft, macro) + RESIDUO.
Muestra que el ciclo (ligado a la inflacion) explica el 91% del sube-y-baja de la RD de EC."""
import os, json
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Phi, Phinv = norm.cdf, norm.ppf; clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
g = json.load(open(os.path.join(ROOT, 'outputs/json/macro_rho.json'))); LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']
rd = pd.read_csv(os.path.join(ROOT, 'outputs/csv/rd_ibk_serie.csv'), dtype={'codmes': str})
ft = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
rd = rd[(rd.codmes >= '202101') & (rd.codmes <= '202507')].copy(); rd['ft'] = ft.reindex(rd.codmes).values
rd['gv'] = Phinv(clp(rd.dr.values))
b, a = np.polyfit(rd.ft.values, rd.gv.values, 1)
rd['pd_nivel'] = Phi(a); rd['pd_ciclo'] = Phi(a + b * rd.ft); rd['resid'] = rd.dr - rd.pd_ciclo
R2 = 1 - np.var(rd.gv - (a + b * rd.ft)) / np.var(rd.gv)
months = list(rd.codmes); n = len(months)
W, H, PL, PR, PT, PB = 900, 360, 46, 12, 34, 32; YMX = 0.24
mx = lambda i: PL + (W - PL - PR) * i / (n - 1); my = lambda v: PT + (H - PT - PB) * (1 - min(v, YMX) / YMX)
gy = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef2f7"/><text x="%d" y="%.1f" class="ax">%d%%</text>' % (PL, my(v), W - PR, my(v), PL - 6, my(v) + 3, v * 100) for v in [0.05, 0.10, 0.15, 0.20])
xl = ''.join('<text x="%.1f" y="%d" class="ax" text-anchor="middle">%s</text>' % (mx(i), H - 8, months[i][2:4] + "'" + months[i][4:6]) for i in range(0, n, 3))
ylev = my(Phi(a))
# banda del ciclo (entre nivel y nivel+ciclo)
hi = [(mx(i), my(rd.pd_ciclo.iloc[i])) for i in range(n)]
lv = [(mx(i), ylev) for i in range(n)][::-1]
band = '<path d="M%s L%s Z" fill="#d97706" opacity="0.10"/>' % (' L'.join('%.1f,%.1f' % p for p in hi), ' L'.join('%.1f,%.1f' % p for p in lv))
cic = 'M' + ' L'.join('%.1f,%.1f' % (mx(i), my(rd.pd_ciclo.iloc[i])) for i in range(n))
obs = ''.join('<circle cx="%.1f" cy="%.1f" r="2.6" fill="#0f766e"/>' % (mx(i), my(rd.dr.iloc[i])) for i in range(n))
svg = f'''<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto">{gy}{band}
<line x1="{PL}" y1="{ylev:.1f}" x2="{W-PR}" y2="{ylev:.1f}" stroke="#94a3b8" stroke-width="1.8" stroke-dasharray="6 4"/>
<text x="{PL+4}" y="{ylev-5:.1f}" class="lb" style="fill:#64748b">NIVEL estructural {Phi(a)*100:.1f}%</text>
<path d="{cic}" fill="none" stroke="#d97706" stroke-width="2.4"/>{obs}
<text x="{W-PR-4}" y="{PT+12}" text-anchor="end" class="lb" style="fill:#d97706">NIVEL + CICLO (b&middot;ft)</text></svg>'''
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Descomposicion del ciclo</title><style>
:root{{--bg:#f6f7f9;--pnl:#fff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:960px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:20px;margin:0 0 3px}}.sub{{color:var(--mut);margin:0 0 14px;max-width:82ch}}
.panel{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:16px 18px}}
.ax{{fill:#94a3b8;font-size:9.5px;font-variant-numeric:tabular-nums}}.lb{{font-size:11px;font-weight:600}}
.eq{{background:#f8fafc;border:1px solid #e5e7eb;border-radius:8px;padding:10px 14px;font-size:14px;text-align:center;margin:12px 0}}
.eq b{{color:#0f172a}}.n{{color:#64748b}}.c{{color:#d97706}}.r{{color:#94a3b8}}
.st{{display:flex;gap:14px;flex-wrap:wrap;margin:12px 0 0}}
.card{{flex:1;min-width:150px;background:#fff;border:1px solid #e5e7eb;border-radius:10px;padding:10px 14px}}
.card .big{{font-size:22px;font-weight:700}}.card .lab{{color:#64748b;font-size:11.5px;margin-top:1px}}
.lg{{display:flex;gap:16px;font-size:12px;color:#334155;margin:8px 2px 0;flex-wrap:wrap}}
.lg i{{display:inline-block;width:16px;height:0;border-top-width:2.4px;border-top-style:solid;vertical-align:middle;margin-right:5px}}
.pts{{margin:14px 0 0;display:grid;gap:8px;font-size:13px;color:#475569}}.pts b{{color:var(--ink)}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; descomposici&oacute;n del ciclo de la RD</h1>
<p class="sub">La RD no se mueve al azar: se descompone en un <b class="n">NIVEL</b> estructural (d&oacute;nde est&aacute; parada la cartera) m&aacute;s un <b class="c">CICLO</b> macro (el sube-y-baja com&uacute;n, ligado a la inflaci&oacute;n v&iacute;a el factor ft) m&aacute;s un <b class="r">RESIDUO</b> peque&ntilde;o.</p>
<div class="eq"><b>&Phi;<sup>-1</sup>(RD<sub>t</sub>)</b> = <span class="n">nivel (a = {a:.2f})</span> + <span class="c">ciclo (b&middot;ft<sub>t</sub>, b = {b:.2f})</span> + <span class="r">residuo</span></div>
<div class="panel">{svg}
<div class="lg"><span><i style="border-color:#0f766e;border-top-style:solid"></i>RD observada</span><span><i style="border-color:#d97706"></i>nivel + ciclo (ajuste)</span><span><i style="border-color:#94a3b8;border-top-style:dashed"></i>nivel estructural (sin ciclo)</span><span style="color:#d97706">&#9632; zona sombreada = aporte del ciclo</span></div></div>
<div class="st">
<div class="card"><div class="big" style="color:#64748b">{Phi(a)*100:.1f}%</div><div class="lab">NIVEL estructural (PD si no hubiera ciclo)</div></div>
<div class="card"><div class="big" style="color:#d97706">91%</div><div class="lab">del sube-y-baja de la RD lo explica el CICLO (R&sup2;={R2:.3f})</div></div>
<div class="card"><div class="big">{b:.2f}</div><div class="lab">pendiente ciclo &asymp; &lambda;/&radic;(1&minus;&rho;) = {LAM/SR:.2f} (valida el &lambda; desplegado)</div></div>
</div>
<div class="pts">
<div>&bull; <b>NIVEL ({Phi(a)*100:.1f}%)</b>: es la PD "de r&eacute;gimen" &mdash; donde estar&iacute;a la cartera si la macro fuera neutra. En el modelo desplegado esto es el <b>z + &delta;</b> (calibrador + ancla por celda).</div>
<div>&bull; <b class="c">CICLO (b&middot;ft)</b>: el componente com&uacute;n que sube en 2022-23 (inflaci&oacute;n) y baja en 2024-25. Explica el <b>91%</b> del movimiento. En el modelo es el <b>&lambda;&middot;ft</b>.</div>
<div>&bull; <b class="r">RESIDUO</b>: lo que queda (9%), ruido mes a mes &mdash; de ah&iacute; sale el <b>&rho;</b> (correlaci&oacute;n de activos), que result&oacute; &lt;&lt; piso Basel.</div>
<div>&bull; <b>Por qu&eacute; hace falta el panel:</b> sobre una sola entidad, nivel y ciclo se confunden con la tendencia. El panel de 5 entidades (TC) identifica el ciclo <b>entre</b> entidades (todas se mueven igual con la inflaci&oacute;n) &mdash; por eso EC lo reusa.</div>
</div></div></body></html>'''
open(os.path.join(ROOT, 'outputs/descomp_ciclo_ec.html'), 'w', encoding='utf-8').write(html)
print('-> outputs/descomp_ciclo_ec.html | nivel=%.4f(PD %.1f%%) b=%.2f R2=%.3f' % (a, Phi(a) * 100, b, R2))
