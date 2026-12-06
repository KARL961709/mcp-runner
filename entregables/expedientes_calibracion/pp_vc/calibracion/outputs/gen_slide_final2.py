# -*- coding: utf-8 -*-
"""Slide gerencial FINAL con grafico de evidencia: mora + IBK+ (crudas y MA3),
rezago 10m (mora adelanta, IBK+ reacciona). + comparacion + decision."""
import os
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IBK = {'202201':4.4,'202202':9.3,'202203':6.1,'202204':5.6,'202205':5.3,'202206':3.6,'202207':3.0,'202208':2.1,'202209':2.5,'202210':3.3,'202211':1.9,'202212':1.0,'202301':2.0,'202302':0.3,'202303':-0.1,'202304':0.2,'202305':0.6,'202306':0.3,'202307':0.4,'202308':0.1,'202309':-0.2,'202310':-0.6,'202311':-0.5,'202312':0.3,'202401':0.8,'202402':1.2,'202403':1.1,'202404':1.4,'202405':2.1,'202406':2.3,'202407':2.8,'202408':2.9,'202409':3.4,'202410':3.8,'202411':4.3,'202412':4.0,'202501':4.0,'202502':3.6,'202503':3.8,'202504':4.0,'202505':3.7,'202506':3.3,'202507':3.3}
S = pd.read_csv(os.path.join(ROOT, 'outputs', 'csv', 'rd_series_ppvc.csv'), dtype={'codmes': str}).sort_values('codmes')
d = S[(S.codmes >= '202201') & (S.codmes <= '202507')][['codmes', 'rd_ssff_clean']].copy()
d['ibk'] = d['codmes'].map(IBK)
d['rd'] = d['rd_ssff_clean'] * 100
d['rd_ma3'] = d['rd'].rolling(3, min_periods=1).mean()
d['ibk_ma3'] = d['ibk'].rolling(3, min_periods=1).mean()
d = d.dropna().reset_index(drop=True)
CM = list(d.codmes); N = len(CM); PK = CM.index('202212'); TR = CM.index('202310')

# ---- chart geometry (coord propio) ----
cx0, cy0, cx1, cy1 = 54, 54, 1118, 372
HS = 410
rlo, rhi, ilo, ihi = 6.0, 16.0, -2.0, 10.0
def xi(i): return cx0 + i / (N - 1) * (cx1 - cx0)
def syr(v): return cy1 - (v - rlo) / (rhi - rlo) * (cy1 - cy0)
def syi(v): return cy1 - (v - ilo) / (ihi - ilo) * (cy1 - cy0)
grid = ''
for v in range(6, 17, 2):
    grid += f'<line x1="{cx0}" y1="{syr(v):.1f}" x2="{cx1}" y2="{syr(v):.1f}" class="gl"/><text x="{cx0-9}" y="{syr(v)+4:.1f}" class="ytl">{v}%</text>'
for v in [-2, 0, 2, 4, 6, 8, 10]:
    grid += f'<text x="{cx1+9}" y="{syi(v)+4:.1f}" class="ytr">{v}</text>'
xt = ''
for i, cm in enumerate(CM):
    if cm[4:] == '01' or (cm[4:] == '07'):
        lab = cm[:4] if cm[4:] == '01' else cm[:4] + '&middot;7'
        xt += f'<line x1="{xi(i):.1f}" y1="{cy1}" x2="{xi(i):.1f}" y2="{cy1+5}" class="gl"/><text x="{xi(i):.1f}" y="{cy1+21}" class="xt">{lab}</text>'
def pl(col, cls):
    return f'<polyline points="{" ".join(f"{xi(i):.1f},{col(i):.1f}" for i in range(N))}" class="{cls}"/>'
rd_raw = pl(lambda i: syr(d.rd[i]), 'rdr'); rd_m = pl(lambda i: syr(d.rd_ma3[i]), 'rdm')
ik_raw = pl(lambda i: syi(d.ibk[i]), 'ikr'); ik_m = pl(lambda i: syi(d.ibk_ma3[i]), 'ikm')
mk = f'<line x1="{xi(PK):.1f}" y1="{cy0-4}" x2="{xi(PK):.1f}" y2="{cy1}" class="mkr"/><line x1="{xi(TR):.1f}" y1="{cy0-4}" x2="{xi(TR):.1f}" y2="{cy1}" class="mki"/>'
mk += f'<circle cx="{xi(PK):.1f}" cy="{syr(d.rd_ma3[PK]):.1f}" r="5" class="dr"/><circle cx="{xi(TR):.1f}" cy="{syi(d.ibk_ma3[TR]):.1f}" r="5" class="di"/>'
mk += f'<text x="{xi(PK):.1f}" y="{cy0-9}" class="lblr">pico mora Dic-22</text><text x="{xi(TR):.1f}" y="{cy0-9}" class="lbli">fondo IBK+ Oct-23</text>'
ya = cy0 + 20
mk += f'<line x1="{xi(PK):.1f}" y1="{ya}" x2="{xi(TR):.1f}" y2="{ya}" class="arr"/><path d="M{xi(PK)+1:.1f},{ya-4} L{xi(PK)+7:.1f},{ya} L{xi(PK)+1:.1f},{ya+4} Z" class="arrh"/><path d="M{xi(TR)-1:.1f},{ya-4} L{xi(TR)-7:.1f},{ya} L{xi(TR)-1:.1f},{ya+4} Z" class="arrh"/>'
mk += f'<rect x="{(xi(PK)+xi(TR))/2-52:.1f}" y="{ya-12}" width="104" height="22" rx="11" class="gap"/><text x="{(xi(PK)+xi(TR))/2:.1f}" y="{ya+4:.1f}" class="gapt">rezago 10 meses</text>'
svg = f'''<svg viewBox="0 0 {cx1+56} {HS}" width="100%">{grid}{xt}
{rd_raw}{ik_raw}{rd_m}{ik_m}{mk}
<text x="{cx0-9}" y="{cy0-30}" class="axl">Mora RD (%)</text><text x="{cx1+56}" y="{cy0-30}" class="axr">IBK+ actividad</text></svg>'''

html = f'''<meta charset="utf-8"><title>Driver PD - evidencia</title>
<style>
*{{margin:0;box-sizing:border-box;font-family:'Segoe UI',system-ui,Arial,sans-serif}}
body{{background:#eef1f2}} .slide{{width:1280px;height:720px;background:#fff;padding:26px 40px 20px;color:#0F191E;overflow:hidden}}
.eye{{font-size:12.5px;font-weight:700;letter-spacing:.13em;color:#6b7680;text-transform:uppercase}} .eye b{{color:#05BE50}}
h1{{font-size:28px;font-weight:800;margin:3px 0 2px}} h1 .g{{color:#05BE50}}
.sub{{font-size:13.5px;color:#5C626B;margin-bottom:8px}}
.chart{{border:1px solid #E6EAEC;border-radius:12px;padding:8px 14px 2px;margin-bottom:10px}}
.gl{{stroke:#EEF0F1;stroke-width:1}} .ytl{{fill:#C77D2E;font-size:11px;text-anchor:end;font-weight:600}} .ytr{{fill:#0039A6;font-size:11px;text-anchor:start;font-weight:600}}
.xt{{fill:#9aa1a7;font-size:11px;text-anchor:middle}} .axl{{fill:#C77D2E;font-size:11.5px;font-weight:700;text-anchor:start}} .axr{{fill:#0039A6;font-size:11.5px;font-weight:700;text-anchor:end}}
.rdm{{fill:none;stroke:#C77D2E;stroke-width:3}} .rdr{{fill:none;stroke:#C77D2E;stroke-width:1.2;opacity:.33}}
.ikm{{fill:none;stroke:#0039A6;stroke-width:3}} .ikr{{fill:none;stroke:#0039A6;stroke-width:1.2;opacity:.33}}
.mkr{{stroke:#C77D2E;stroke-width:1.2;stroke-dasharray:3 3;opacity:.7}} .mki{{stroke:#0039A6;stroke-width:1.2;stroke-dasharray:3 3;opacity:.7}}
.dr{{fill:#C77D2E}} .di{{fill:#0039A6}} .lblr{{fill:#C77D2E;font-size:11px;font-weight:700;text-anchor:middle}} .lbli{{fill:#0039A6;font-size:11px;font-weight:700;text-anchor:middle}}
.arr{{stroke:#0F191E;stroke-width:1.3}} .arrh{{fill:#0F191E}} .gap{{fill:#0F191E}} .gapt{{fill:#fff;font-size:11.5px;font-weight:800;text-anchor:middle}}
.leg{{display:flex;gap:20px;font-size:12px;color:#5C626B;margin:6px 0 0;padding-left:2px;flex-wrap:wrap}} .leg span{{display:inline-flex;align-items:center;gap:7px}}
.sw{{width:20px;height:3px;border-radius:2px;display:inline-block}} .swf{{width:20px;height:2px;border-radius:2px;display:inline-block;opacity:.4}}
.row{{display:grid;grid-template-columns:1.1fr 1.1fr 1.8fr;gap:12px;margin-bottom:10px}}
.cc{{border-radius:11px;padding:10px 14px;border:1.5px solid #E6EAEC}}
.win{{background:#F1FBF4;border-color:#9fe3b7}} .lose{{background:#FAF6F5;border-color:#e7cdc9}} .wy{{background:#F6F8F9}}
.bd{{font-size:10.5px;font-weight:800;letter-spacing:.06em;padding:2px 9px;border-radius:12px;color:#fff;display:inline-block;margin-bottom:5px}}
.win .bd{{background:#05BE50}} .lose .bd{{background:#B4453C}}
.big{{font-size:30px;font-weight:800;line-height:1}} .win .big{{color:#067A38}} .lose .big{{color:#B4453C}}
.cl{{font-size:12px;color:#3a4147;margin-top:3px;line-height:1.3}} .cl b{{color:#0F191E}}
.wyt{{font-size:10.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#067A38;margin-bottom:5px}}
.wi{{display:flex;gap:8px;font-size:12px;color:#3a4147;line-height:1.3;padding:1.5px 0}} .wi b{{color:#0F191E}} .wn{{color:#05BE50;font-weight:800}}
.dec{{background:#0F191E;color:#fff;border-radius:12px;padding:12px 20px;display:flex;align-items:center;gap:14px}}
.dtag{{font-size:11px;font-weight:800;letter-spacing:.1em;background:#05BE50;color:#06240f;padding:4px 11px;border-radius:7px;flex:0 0 auto}}
.dtx{{font-size:14px;line-height:1.35}} .dtx b{{color:#4fe08a}}
</style>
<div class="slide">
<div class="eye"><b>&#9632;</b> &nbsp;Modelo Adm VC &middot; Selecci&oacute;n del driver macro</div>
<h1>El driver de la PD es la <span class="g">inflaci&oacute;n</span> &mdash; IBK+ <b>reacciona</b> a la mora, no la anticipa</h1>
<div class="sub">Las series lo evidencian: la mora golpea primero (pico Dic-22) y la actividad IBK+ toca fondo <b>10 meses despu&eacute;s</b> (Oct-23). Series crudas (tenue) y MA3 (gruesa).</div>
<div class="chart">{svg}
<div class="leg">
<span><span class="sw" style="background:#C77D2E"></span>Mora RD &middot; MA3</span>
<span><span class="swf" style="background:#C77D2E"></span>Mora RD &middot; cruda</span>
<span><span class="sw" style="background:#0039A6"></span>IBK+ &middot; MA3</span>
<span><span class="swf" style="background:#0039A6"></span>IBK+ &middot; cruda</span>
<span style="color:#9aa1a7">eje izq. = mora &middot; eje der. = IBK+</span>
</div></div>
<div class="row">
<div class="cc win"><span class="bd">&#10003; DRIVER</span><div class="big">93%</div><div class="cl"><b>Inflaci&oacute;n</b> explica la mora &middot; la <b>adelanta</b> y persiste</div></div>
<div class="cc lose"><span class="bd">&#10007; NO DRIVER</span><div class="big">5%</div><div class="cl"><b>IBK+</b> como driver &middot; no signif. &middot; <b>reacciona</b> 10m despu&eacute;s</div></div>
<div class="cc wy"><div class="wyt">Por qu&eacute; (econ&oacute;mico)</div>
<div class="wi"><span class="wn">1</span><span>La <b>RD es forward 12m</b> &rarr; el driver debe <b>anticipar</b>, no coincidir.</span></div>
<div class="wi"><span class="wn">2</span><span><b>Inflaci&oacute;n persiste</b> (0.86) y est&aacute; disponible al originar &rarr; predice la ventana.</span></div>
<div class="wi"><span class="wn">3</span><span>IBK+ <b>no persiste</b> (0.47) y es coincidente &rarr; solo se conoce despu&eacute;s.</span></div>
</div></div>
<div class="dec"><span class="dtag">DECISI&Oacute;N</span><div class="dtx"><b>Driver de la PD = Inflaci&oacute;n</b> (IPC var12m, MA3). &nbsp;IBK+ = <b>se&ntilde;al de recuperaci&oacute;n</b> en el overlay FEN, no driver. &nbsp;Cada uno en su rol.</div></div>
</div>'''
out = os.path.join(ROOT, 'outputs', 'slide_driver_final.html')
open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
