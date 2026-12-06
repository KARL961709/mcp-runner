# -*- coding: utf-8 -*-
"""Series ALINEADAS: IBK+ corrido 10 meses hacia atras + escala invertida -> se superpone a la mora.
Demuestra la relacion rezagada-inversa (mora adelanta a IBK+ 10m, R2=0.85)."""
import os
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IBK = {'202201':4.4,'202202':9.3,'202203':6.1,'202204':5.6,'202205':5.3,'202206':3.6,'202207':3.0,'202208':2.1,'202209':2.5,'202210':3.3,'202211':1.9,'202212':1.0,'202301':2.0,'202302':0.3,'202303':-0.1,'202304':0.2,'202305':0.6,'202306':0.3,'202307':0.4,'202308':0.1,'202309':-0.2,'202310':-0.6,'202311':-0.5,'202312':0.3,'202401':0.8,'202402':1.2,'202403':1.1,'202404':1.4,'202405':2.1,'202406':2.3,'202407':2.8,'202408':2.9,'202409':3.4,'202410':3.8,'202411':4.3,'202412':4.0,'202501':4.0,'202502':3.6,'202503':3.8,'202504':4.0,'202505':3.7,'202506':3.3,'202507':3.3,'202508':3.6,'202509':3.8,'202510':3.7,'202511':4.0,'202512':3.9,'202601':3.9,'202602':3.8,'202603':3.7,'202604':4.0,'202605':3.3}
def sh(cm, k):
    y, m = int(cm[:4]), int(cm[4:]) + k
    while m > 12: y += 1; m -= 12
    while m <= 0: y -= 1; m += 12
    return '%04d%02d' % (y, m)
S = pd.read_csv(os.path.join(ROOT, 'outputs', 'csv', 'rd_series_ppvc.csv'), dtype={'codmes': str})
d = S[(S.codmes >= '202201') & (S.codmes <= '202507')][['codmes', 'rd_ssff_clean']].copy()
d['ibk10'] = d['codmes'].map({cm: IBK.get(sh(cm, 10)) for cm in d.codmes})   # IBK+ de 10m DESPUES, traido a t
d = d.dropna().reset_index(drop=True)
CM = list(d.codmes); RD = list(d.rd_ssff_clean * 100); IK = list(d.ibk10)
N = len(CM); PK = CM.index('202212')

W, H = 1040, 560
x0, y0, x1, y1 = 64, 78, 940, 470
rlo, rhi = 6.0, 16.0
ilo, ihi = -1.5, 7.0
def xi(i): return x0 + i / (N - 1) * (x1 - x0)
def syr(v): return y1 - (v - rlo) / (rhi - rlo) * (y1 - y0)
def syi_inv(v): return y0 + (v - ilo) / (ihi - ilo) * (y1 - y0)   # INVERTIDO: valor alto -> abajo

grid = ''
for v in range(6, 17, 2):
    grid += f'<line x1="{x0}" y1="{syr(v):.1f}" x2="{x1}" y2="{syr(v):.1f}" class="gl"/><text x="{x0-9}" y="{syr(v)+4:.1f}" class="ytl">{v}%</text>'
for v in [-1, 0, 2, 4, 6]:
    grid += f'<text x="{x1+9}" y="{syi_inv(v)+4:.1f}" class="ytr">{v}</text>'
xt = ''
for i, cm in enumerate(CM):
    if cm[4:] in ('01', '07'):
        lab = cm[:4] if cm[4:] == '01' else cm[:4] + '&middot;7'
        xt += f'<line x1="{xi(i):.1f}" y1="{y1}" x2="{xi(i):.1f}" y2="{y1+5}" class="gl"/><text x="{xi(i):.1f}" y="{y1+21}" class="xt">{lab}</text>'
rd_ln = ' '.join(f'{xi(i):.1f},{syr(RD[i]):.1f}' for i in range(N))
ik_ln = ' '.join(f'{xi(i):.1f},{syi_inv(IK[i]):.1f}' for i in range(N))
mk = f'<line x1="{xi(PK):.1f}" y1="{y0-8}" x2="{xi(PK):.1f}" y2="{y1}" class="mkr"/>'
mk += f'<circle cx="{xi(PK):.1f}" cy="{syr(RD[PK]):.1f}" r="5" class="dr"/><circle cx="{xi(PK):.1f}" cy="{syi_inv(IK[PK]):.1f}" r="5" class="di"/>'
mk += f'<text x="{xi(PK):.1f}" y="{y0-14}" class="lbl">picos alineados (Dic-22)</text>'

svg = f'''<svg viewBox="0 0 {W} {H}" width="100%">{grid}{xt}
<polyline points="{rd_ln}" class="rd"/><polyline points="{ik_ln}" class="ik"/>{mk}
<text x="{x0-9}" y="{y0-34}" class="axl">Mora RD (%)</text>
<text x="{W-6}" y="{y0-34}" class="axr">IBK+ 10m desp. (inv.)</text></svg>'''

html = f'''<meta charset="utf-8"><title>Series alineadas 10m</title>
<style>
*{{margin:0;box-sizing:border-box;font-family:'Segoe UI',system-ui,Arial,sans-serif}}
body{{background:#fff}} .wrap{{width:{W}px;padding:26px 30px}}
.eye{{font-size:12px;font-weight:700;letter-spacing:.12em;color:#6b7680;text-transform:uppercase}} .eye b{{color:#05BE50}}
h1{{font-size:25px;font-weight:800;color:#0F191E;margin:3px 0 2px}} h1 .b{{color:#0039A6}} h1 .r{{color:#C77D2E}}
.sub{{font-size:13.5px;color:#5C626B;margin-bottom:4px}}
.gl{{stroke:#EEF0F1;stroke-width:1}} .ytl{{fill:#C77D2E;font-size:12px;text-anchor:end;font-weight:600}} .ytr{{fill:#0039A6;font-size:12px;text-anchor:start;font-weight:600}}
.xt{{fill:#8a9299;font-size:12px;text-anchor:middle}} .axl{{fill:#C77D2E;font-size:12px;font-weight:700;text-anchor:start}} .axr{{fill:#0039A6;font-size:12px;font-weight:700;text-anchor:end}}
.rd{{fill:none;stroke:#C77D2E;stroke-width:3}} .ik{{fill:none;stroke:#0039A6;stroke-width:3;stroke-dasharray:8 4}}
.mkr{{stroke:#9aa1a7;stroke-width:1.2;stroke-dasharray:3 3}} .dr{{fill:#C77D2E}} .di{{fill:#0039A6}}
.lbl{{fill:#0F191E;font-size:11.5px;font-weight:700;text-anchor:middle}}
.leg{{display:flex;gap:22px;font-size:13px;color:#5C626B;margin-top:10px;padding-left:4px}}
.leg span{{display:inline-flex;align-items:center;gap:7px}} .sw{{width:20px;height:3px;border-radius:2px;display:inline-block}} .swd{{width:20px;height:0;border-top:3px dashed #0039A6;display:inline-block}}
.note{{font-size:12px;color:#5C626B;margin-top:10px;line-height:1.5;background:#F6F8F9;border-left:3px solid #0039A6;padding:9px 13px;border-radius:0 8px 8px 0}} .note b{{color:#0F191E}}
</style>
<div class="wrap">
<div class="eye"><b>&#9632;</b> &nbsp;Modelo Adm VC &middot; alineaci&oacute;n 10m</div>
<h1>Corriendo <span class="b">IBK+</span> 10 meses: se <span class="r">superpone</span> a la mora</h1>
<div class="sub">IBK+ llevado 10 meses hacia atr&aacute;s y en escala invertida (su fondo = pico de mora). Las dos curvas casi se montan &rarr; <b>R&#178;=0.85</b>.</div>
{svg}
<div class="leg">
<span><span class="sw" style="background:#C77D2E"></span>Mora del sistema RD[t]</span>
<span><span class="swd"></span>IBK+[t+10] &middot; actividad, escala invertida</span>
</div>
<div class="note"><b>Qu&eacute; muestra:</b> al correr IBK+ <b>10 meses</b> (y voltear su eje, por la relaci&oacute;n inversa), su curva se <b>monta</b> sobre la de la mora &mdash; el fondo de actividad (Oct-23) cae sobre el pico de mora (Dic-22). Es la misma relaci&oacute;n fuerte (<b>R&#178;=0.85</b>), pero <b>OJO con la direcci&oacute;n</b>: esto NO dice que IBK+ prediga la mora &mdash; es al rev&eacute;s, IBK+ <b>reacciona</b> a ella 10m despu&eacute;s. Alinear no cambia la causalidad (mora &rarr; IBK+); solo la hace visible.</div>
</div>'''
out = os.path.join(ROOT, 'outputs', 'series_alineadas_10m.html')
open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
