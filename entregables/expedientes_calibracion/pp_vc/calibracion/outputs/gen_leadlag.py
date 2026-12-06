# -*- coding: utf-8 -*-
"""Grafico lead-lag: la mora (RD) adelanta a la actividad (IBK+) ~10 meses.
Pico mora Dic-2022 -> fondo IBK+ Oct-2023. Doble eje."""
import os
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IBK = {'202201':4.4,'202202':9.3,'202203':6.1,'202204':5.6,'202205':5.3,'202206':3.6,'202207':3.0,'202208':2.1,'202209':2.5,'202210':3.3,'202211':1.9,'202212':1.0,'202301':2.0,'202302':0.3,'202303':-0.1,'202304':0.2,'202305':0.6,'202306':0.3,'202307':0.4,'202308':0.1,'202309':-0.2,'202310':-0.6,'202311':-0.5,'202312':0.3,'202401':0.8,'202402':1.2,'202403':1.1,'202404':1.4,'202405':2.1,'202406':2.3,'202407':2.8,'202408':2.9,'202409':3.4,'202410':3.8,'202411':4.3,'202412':4.0,'202501':4.0,'202502':3.6,'202503':3.8,'202504':4.0,'202505':3.7,'202506':3.3,'202507':3.3}
S = pd.read_csv(os.path.join(ROOT, 'outputs', 'csv', 'rd_series_ppvc.csv'), dtype={'codmes': str})
d = S[(S.codmes >= '202201') & (S.codmes <= '202507')][['codmes', 'rd_ssff_clean']].copy()
d['ibk'] = d['codmes'].map(IBK)
d = d.dropna().reset_index(drop=True)
CM = list(d.codmes); RD = list(d.rd_ssff_clean * 100); IK = list(d.ibk)
N = len(CM)
PK = CM.index('202212')   # pico mora
TR = CM.index('202310')   # fondo ibk

W, H = 1040, 560
x0, y0, x1, y1 = 64, 70, 940, 470
rlo, rhi = 6.0, 16.0        # eje izq RD
ilo, ihi = -2.0, 10.0       # eje der IBK+
def xi(i): return x0 + i / (N - 1) * (x1 - x0)
def syr(v): return y1 - (v - rlo) / (rhi - rlo) * (y1 - y0)
def syi(v): return y1 - (v - ilo) / (ihi - ilo) * (y1 - y0)

grid = ''
for v in range(6, 17, 2):
    grid += f'<line x1="{x0}" y1="{syr(v):.1f}" x2="{x1}" y2="{syr(v):.1f}" class="gl"/><text x="{x0-9}" y="{syr(v)+4:.1f}" class="ytl">{v}%</text>'
for v in [-2, 0, 2, 4, 6, 8, 10]:
    grid += f'<text x="{x1+9}" y="{syi(v)+4:.1f}" class="ytr">{v}</text>'
xt = ''
for i, cm in enumerate(CM):
    if cm[4:] in ('01', '07'):
        lab = cm[:4] if cm[4:] == '01' else cm[:4] + '&middot;7'
        xt += f'<line x1="{xi(i):.1f}" y1="{y1}" x2="{xi(i):.1f}" y2="{y1+5}" class="gl"/><text x="{xi(i):.1f}" y="{y1+21}" class="xt">{lab}</text>'
rd_ln = ' '.join(f'{xi(i):.1f},{syr(RD[i]):.1f}' for i in range(N))
ik_ln = ' '.join(f'{xi(i):.1f},{syi(IK[i]):.1f}' for i in range(N))
# marcadores pico/fondo
mk = f'<line x1="{xi(PK):.1f}" y1="{y0-6}" x2="{xi(PK):.1f}" y2="{y1}" class="mkr"/><line x1="{xi(TR):.1f}" y1="{y0-6}" x2="{xi(TR):.1f}" y2="{y1}" class="mki"/>'
mk += f'<circle cx="{xi(PK):.1f}" cy="{syr(RD[PK]):.1f}" r="5" class="dr"/><circle cx="{xi(TR):.1f}" cy="{syi(IK[TR]):.1f}" r="5" class="di"/>'
mk += f'<text x="{xi(PK):.1f}" y="{y0-12}" class="lblr">pico mora Dic-22</text>'
mk += f'<text x="{xi(TR):.1f}" y="{y0-12}" class="lbli">fondo IBK+ Oct-23</text>'
# flecha 10 meses
ya = y0 + 28
mk += f'<line x1="{xi(PK):.1f}" y1="{ya}" x2="{xi(TR):.1f}" y2="{ya}" class="arr"/>'
mk += f'<path d="M{xi(PK)+1:.1f},{ya-4} L{xi(PK)+7:.1f},{ya} L{xi(PK)+1:.1f},{ya+4} Z" class="arrh"/><path d="M{xi(TR)-1:.1f},{ya-4} L{xi(TR)-7:.1f},{ya} L{xi(TR)-1:.1f},{ya+4} Z" class="arrh"/>'
mk += f'<rect x="{(xi(PK)+xi(TR))/2-44:.1f}" y="{ya-12}" width="88" height="22" rx="11" class="gap"/><text x="{(xi(PK)+xi(TR))/2:.1f}" y="{ya+4:.1f}" class="gapt">10 meses</text>'

svg = f'''<svg viewBox="0 0 {W} {H}" width="100%">{grid}{xt}
<polyline points="{rd_ln}" class="rd"/><polyline points="{ik_ln}" class="ik"/>{mk}
<text x="{x0-9}" y="{y0-30}" class="axl" style="text-anchor:start">Mora RD (%)</text>
<text x="{x1+9}" y="{y0-30}" class="axr">IBK+ (actividad)</text></svg>'''

html = f'''<meta charset="utf-8"><title>Lead-lag mora vs IBK+</title>
<style>
*{{margin:0;box-sizing:border-box;font-family:'Segoe UI',system-ui,Arial,sans-serif}}
body{{background:#fff}} .wrap{{width:{W}px;padding:26px 30px}}
.eye{{font-size:12px;font-weight:700;letter-spacing:.12em;color:#6b7680;text-transform:uppercase}} .eye b{{color:#05BE50}}
h1{{font-size:25px;font-weight:800;color:#0F191E;margin:3px 0 2px}} h1 .b{{color:#0039A6}} h1 .r{{color:#C77D2E}}
.sub{{font-size:13.5px;color:#5C626B;margin-bottom:6px}}
.gl{{stroke:#EEF0F1;stroke-width:1}} .ytl{{fill:#C77D2E;font-size:12px;text-anchor:end;font-weight:600}} .ytr{{fill:#0039A6;font-size:12px;text-anchor:start;font-weight:600}}
.xt{{fill:#8a9299;font-size:12px;text-anchor:middle}} .axl{{fill:#C77D2E;font-size:12px;font-weight:700}} .axr{{fill:#0039A6;font-size:12px;font-weight:700;text-anchor:start}}
.rd{{fill:none;stroke:#C77D2E;stroke-width:3}} .ik{{fill:none;stroke:#0039A6;stroke-width:3}}
.mkr{{stroke:#C77D2E;stroke-width:1.3;stroke-dasharray:3 3;opacity:.7}} .mki{{stroke:#0039A6;stroke-width:1.3;stroke-dasharray:3 3;opacity:.7}}
.dr{{fill:#C77D2E}} .di{{fill:#0039A6}}
.lblr{{fill:#C77D2E;font-size:11.5px;font-weight:700;text-anchor:middle}} .lbli{{fill:#0039A6;font-size:11.5px;font-weight:700;text-anchor:middle}}
.arr{{stroke:#0F191E;stroke-width:1.4}} .arrh{{fill:#0F191E}}
.gap{{fill:#0F191E}} .gapt{{fill:#fff;font-size:12px;font-weight:800;text-anchor:middle}}
.leg{{display:flex;gap:22px;font-size:13px;color:#5C626B;margin-top:10px;padding-left:4px}}
.leg span{{display:inline-flex;align-items:center;gap:7px}} .sw{{width:20px;height:3px;border-radius:2px;display:inline-block}}
.note{{font-size:12px;color:#5C626B;margin-top:10px;line-height:1.5;background:#F6F8F9;border-left:3px solid #0039A6;padding:9px 13px;border-radius:0 8px 8px 0}}
.note b{{color:#0F191E}}
</style>
<div class="wrap">
<div class="eye"><b>&#9632;</b> &nbsp;Modelo Adm VC &middot; diagn&oacute;stico causal</div>
<h1>La actividad (<span class="b">IBK+</span>) reacciona <span class="r">DESPU&Eacute;S</span> de la mora, no antes</h1>
<div class="sub">La <b>mora (RD)</b> llega primero; la <b>actividad (IBK+)</b> toca fondo ~10 meses despu&eacute;s &rarr; IBK+ es indicador <b>rezagado</b>, no adelantado.</div>
{svg}
<div class="leg">
<span><span class="sw" style="background:#C77D2E"></span>Mora del sistema RD (eje izq.)</span>
<span><span class="sw" style="background:#0039A6"></span>IBK+ nacional &middot; actividad (eje der.)</span>
</div>
<div class="note"><b>Lectura:</b> pico de mora <b>Dic-2022 (15.4%)</b> &rarr; fondo de IBK+ <b>Oct-2023 (&minus;0.6)</b>, <b>10 meses</b> despu&eacute;s. La regresi&oacute;n lo confirma: <b>IBK+[t] ~ mora[t&minus;10]</b> da <b>R&#178;=0.85</b> (signo negativo). Cadena: inflaci&oacute;n &rarr; mora (+6m) &rarr; actividad (+10m). Por eso IBK+ <b>no puede ser driver</b> de la PD &mdash; reacciona al ciclo de cr&eacute;dito, no lo anticipa &mdash; y su rol correcto es se&ntilde;al de <b>recuperaci&oacute;n</b> en el overlay FEN.</div>
</div>'''
out = os.path.join(ROOT, 'outputs', 'leadlag_mora_ibk.html')
open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
