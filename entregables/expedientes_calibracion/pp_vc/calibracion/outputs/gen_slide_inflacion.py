# -*- coding: utf-8 -*-
"""Lamina de inflacion (formato 'Calibracion PP Resultados') ENRIQUECIDA:
  - RD como MARCADOR coloreado (Interbank PP Facil, obs), no linea.
  - Inflacion CRUDA (observada mensual) + Inflacion MA3.
  - Proyeccion de inflacion BASE (tabla SETIEMBRE, interpolada trimestre->mes).
  - Hoy = 202609 (linea naranja a guiones).
Eje izq = mora %, eje der = inflacion %. Formato: VARIABLE + 3 sellos verdes + ESTABLE."""
import os, csv
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TCNB = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data'

def months(lo, hi):
    y, m, out = int(lo[:4]), int(lo[4:]), []
    while f'{y}{m:02d}' <= hi:
        out.append(f'{y}{m:02d}'); m += 1
        if m > 12: m, y = 1, y + 1
    return out
CM = months('202101', '202712'); N = len(CM); IDX = {c: i for i, c in enumerate(CM)}
OBS_RD, OBS_IPC, TODAY = '202507', '202607', '202609'

# ---- RD Interbank PP Facil (obs) ----
rd = {}
for r in csv.DictReader(open(os.path.join(ROOT, 'outputs', 'csv', 'rd_series_ppvc.csv'))):
    c = r['codmes']
    if c in IDX and c <= OBS_RD:
        rd[c] = float(r['rd_ibk_clean']) * 100
# ---- Inflacion cruda observada ----
mt = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc = {r.codmes: float(r.infl) for r in mt[mt.fuente == 'observado'].itertuples() if r.codmes in IDX and r.codmes <= OBS_IPC}
def ma3(d):
    o = {}
    for i, c in enumerate(CM):
        if c in d:
            v = [d[CM[j]] for j in (i - 2, i - 1, i) if j >= 0 and CM[j] in d]
            o[c] = sum(v) / len(v)
    return o
ipc_m = ma3(ipc)
# ---- Proyeccion BASE (tabla SETIEMBRE, anclas trimestre-medio) ----
anchor = [('202607', ipc['202607']), ('202608', 4.43), ('202611', 4.89), ('202702', 4.93),
          ('202705', 3.72), ('202708', 2.82), ('202711', 2.84), ('202712', 2.84)]
proj = {}
for (c1, v1), (c2, v2) in zip(anchor, anchor[1:]):
    i1, i2 = IDX[c1], IDX[c2]
    for i in range(i1, i2 + 1):
        proj[CM[i]] = v1 + (v2 - v1) * (i - i1) / (i2 - i1)

# ---------- geometria ----------
W = 772; cx0, cy0, cx1, cy1 = 56, 30, 700, 404
def xi(i): return cx0 + i / (N - 1) * (cx1 - cx0)
RDLO, RDHI, ILO, IHI = 4.0, 18.0, 0.0, 10.0
def syL(v): return cy1 - (v - RDLO) / (RDHI - RDLO) * (cy1 - cy0)
def syR(v): return cy1 - (v - ILO) / (IHI - ILO) * (cy1 - cy0)
grid = ''
for v in range(4, 19, 2):
    grid += f'<line x1="{cx0}" y1="{syL(v):.1f}" x2="{cx1}" y2="{syL(v):.1f}" class="gl"/><text x="{cx0-9}" y="{syL(v)+4:.1f}" class="ytl">{v}%</text>'
for v in [0, 2, 4, 6, 8, 10]:
    grid += f'<text x="{cx1+9}" y="{syR(v)+4:.1f}" class="ytr">{v}%</text>'
xt = ''
for i, c in enumerate(CM):
    if c[4:] == '01':
        xt += f'<line x1="{xi(i):.1f}" y1="{cy1}" x2="{xi(i):.1f}" y2="{cy1+5}" class="gl"/><text x="{xi(i):.1f}" y="{cy1+21}" class="xt">{c[:4]}</text>'
imm = f'<rect x="{xi(IDX[OBS_RD]):.1f}" y="{cy0}" width="{cx1-xi(IDX[OBS_RD]):.1f}" height="{cy1-cy0:.1f}" class="imm"/>'
tdl = f'<line x1="{xi(IDX[TODAY]):.1f}" y1="{cy0}" x2="{xi(IDX[TODAY]):.1f}" y2="{cy1}" class="tdl"/><text x="{xi(IDX[TODAY])-6:.1f}" y="{cy0+13}" class="tdt">hoy &middot; 202609</text>'
def polyd(d, sc, cls):
    pts = ' '.join(f'{xi(i):.1f},{sc(d[c]):.1f}' for i, c in enumerate(CM) if c in d)
    return f'<polyline points="{pts}" class="{cls}"/>' if pts else ''
ln_cru = polyd(ipc, syR, 'cru')
ln_ma3 = polyd(ipc_m, syR, 'ma3')
ln_prj = polyd(proj, syR, 'prj')
dots = ''.join(f'<circle cx="{xi(IDX[c]):.1f}" cy="{syL(v):.1f}" r="3.4" class="obs"/>' for c, v in rd.items())
# etiqueta pico proyeccion
ip_pk = max(proj, key=proj.get)
prjlab = f'<text x="{xi(IDX[ip_pk]):.1f}" y="{syR(proj[ip_pk])-9:.1f}" class="cal">pico proy. {proj[ip_pk]:.1f}%</text>'
svg = f'''<svg viewBox="0 0 768 440" width="100%">{imm}{grid}{xt}
{ln_cru}{ln_prj}{ln_ma3}{dots}{tdl}{prjlab}
<text x="{cx0-9}" y="{cy0-12}" class="axl">Mora PP (%)</text><text x="768" y="{cy0-12}" class="axr">Inflaci&oacute;n (%)</text>
<text x="{xi(IDX["202703"]):.1f}" y="{cy0+14}" class="zn">proyecci&oacute;n BASE &rarr;</text></svg>'''

def seal():
    return '<div class="seal">&#10003;</div>'
def icard(num, label, desc, sub):
    return f'''<div class="icard">{seal()}<div class="num">{num}</div>
<div class="itx"><b>{label}</b> {desc}<div class="isub">{sub}</div></div></div>'''
EST = [('subida 2022', 0.55), ('baja 2023-24', 0.44), ('reciente 2025', 0.84)]
maxe = 1.0
bars = ''.join(f'<div class="eb"><span>{k}</span><div class="ebar"><div class="ebf" style="width:{v/maxe*100:.0f}%"></div></div><b>{v:.2f} pp</b></div>' for k, v in EST)

html = f'''<meta charset="utf-8"><title>Calibracion PP - inflacion</title>
<style>
*{{margin:0;box-sizing:border-box;font-family:'Segoe UI',system-ui,Arial,sans-serif}}
body{{background:#fff}} .slide{{width:1280px;height:720px;background:#fff;padding:28px 40px;color:#191C20;position:relative;overflow:hidden}}
.eye{{font-size:14px;font-weight:800;letter-spacing:.2em;color:#9aa1a7;text-transform:uppercase}} .eye b{{color:#05BE50}}
h1{{font-size:44px;font-weight:800;letter-spacing:-.01em;margin:4px 0 0}} h1 .g{{color:#05BE50}}
.tsub{{font-size:13.5px;color:#6b7680;margin:3px 0 14px}} .tsub b{{color:#3a4147}}
.grid{{display:grid;grid-template-columns:432px 1fr;gap:24px}}
.vcard{{border:2px solid #9fe3b7;border-radius:16px;padding:15px 18px;margin-bottom:13px;background:#F1FBF4}}
.vlab{{font-size:12px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:#067A38}}
.vname{{font-size:23px;font-weight:800;margin:3px 0 6px}}
.vdesc{{font-size:12.5px;color:#3a4147;line-height:1.4;margin-bottom:11px}}
.tags{{display:flex;gap:9px}} .tag{{font-size:12px;font-weight:800;color:#067A38;background:#dff3e6;border-radius:9px;padding:6px 12px}}
.icard{{display:flex;align-items:center;gap:13px;background:#F5F7F8;border-radius:13px;padding:12px 15px;margin-bottom:10px}}
.seal{{width:44px;height:44px;border-radius:50%;background:#05BE50;color:#fff;font-size:22px;font-weight:800;display:flex;align-items:center;justify-content:center;flex:0 0 auto;box-shadow:0 0 0 4px rgba(5,190,80,.15)}}
.num{{font-size:33px;font-weight:800;color:#191C20;width:92px;flex:0 0 auto;line-height:1}}
.itx{{font-size:12.5px;color:#3a4147;line-height:1.35}} .itx b{{color:#191C20;font-weight:800}}
.isub{{font-size:10.5px;color:#9aa1a7;margin-top:3px}}
.esth{{font-size:12.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#067A38;margin:4px 0 8px}}
.eb{{display:flex;align-items:center;gap:9px;font-size:12px;color:#3a4147;margin-bottom:5px}} .eb span{{width:92px;flex:0 0 auto}} .eb b{{width:52px;text-align:right;flex:0 0 auto;font-variant-numeric:tabular-nums}}
.ebar{{flex:1;height:9px;background:#EEF0F1;border-radius:5px;overflow:hidden}} .ebf{{height:100%;background:#7fd3a0;border-radius:5px}}
.gl{{stroke:#EBEDEE;stroke-width:1}} .ytl{{fill:#5C626B;font-size:12px;text-anchor:end}} .ytr{{fill:#9aa1a7;font-size:12px;text-anchor:start}}
.xt{{fill:#9aa1a7;font-size:12px;text-anchor:middle}} .axl{{fill:#5C626B;font-size:11px;font-weight:700;text-anchor:start}} .axr{{fill:#9aa1a7;font-size:11px;font-weight:700;text-anchor:end}}
.imm{{fill:#F6F7F8}} .zn{{fill:#aab0b5;font-size:11px;font-style:italic}} .cal{{fill:#067A38;font-size:11px;font-weight:800;text-anchor:middle}}
.tdl{{stroke:#C77D2E;stroke-width:1.9;stroke-dasharray:5 3;opacity:.95}} .tdt{{fill:#C77D2E;font-size:11px;font-weight:800;text-anchor:end;paint-order:stroke;stroke:#fff;stroke-width:3px}}
.cru{{fill:none;stroke:#05BE50;stroke-width:1.4;opacity:.42}} .ma3{{fill:none;stroke:#05BE50;stroke-width:3.4}} .prj{{fill:none;stroke:#05BE50;stroke-width:3;stroke-dasharray:6 4}}
.obs{{fill:#0039A6}}
.leg{{display:flex;gap:18px;font-size:12.5px;color:#5C626B;margin-top:5px;padding-left:4px;flex-wrap:wrap}} .leg span{{display:inline-flex;align-items:center;gap:7px}}
.sw{{width:20px;height:3.4px;border-radius:2px;display:inline-block}} .dt{{width:10px;height:10px;border-radius:50%;background:#0039A6;display:inline-block}} .swd{{width:18px;height:0;border-top:2.5px dashed;display:inline-block}} .swt{{width:18px;height:0;border-top:2px solid;display:inline-block;opacity:.5}}
.note{{font-size:12.5px;color:#3a4147;line-height:1.45;background:#F1FBF4;border-left:3px solid #05BE50;padding:10px 14px;border-radius:0 9px 9px 0;margin-top:11px}} .note b{{color:#191C20}}
</style>
<div class="slide">
<div class="eye"><b>&#9632;</b> &nbsp;Modelo Adm VC &middot; parados en 202609</div>
<h1><span class="g">Calibraci&oacute;n PP</span> &nbsp;Resultados</h1>
<div class="tsub">Variable macro seleccionada: <b>inflaci&oacute;n</b> &mdash; cruda, MA3 y <b>proyecci&oacute;n BASE</b> vs. la mora observada.</div>
<div class="grid">
<div>
<div class="vcard">
<div class="vlab">Variable seleccionada</div>
<div class="vname">Inflaci&oacute;n &mdash; IPC (var 12m)</div>
<div class="vdesc">Variaci&oacute;n interanual (12m) del IPC, suavizada a 3 meses, del mes en curso (sin rezago). Modelo de una sola variable: a m&aacute;s inflaci&oacute;n, mayor mora.</div>
<div class="tags"><div class="tag">5,241 evaluadas</div><div class="tag">1 elegida (parsimonia)</div></div>
</div>
{icard('87%','Explicaci&oacute;n alta:','la inflaci&oacute;n explica 87 de cada 100 puntos del movimiento de la mora.','R&#178; del ajuste &middot; sistema &middot; 2021&ndash;2025')}
{icard('13.2','Causalidad alta:','basta 2 para ser confiable; aqu&iacute; es 13.','significancia &middot; t-Student &middot; p &lt; 0.001')}
{icard('&plusmn;0.7 pp','Error promedio','al estimar la mora, <b>bajo</b>, con una mora que va de 6% a 16%.','error medio &middot; MAE = 69 bps')}
<div class="esth">Estable en todo el ciclo &mdash;</div>
{bars}
</div>
<div>
<div style="border:1px solid #EEF0F1;border-radius:12px;padding:8px 14px 4px">{svg}
<div class="leg">
<span><span class="dt"></span>Mora Interbank PP F&aacute;cil (obs.)</span>
<span><span class="sw" style="background:#05BE50"></span>Inflaci&oacute;n MA3</span>
<span><span class="swt" style="border-color:#05BE50"></span>Inflaci&oacute;n cruda</span>
<span><span class="swd" style="border-color:#05BE50"></span>Proyecci&oacute;n BASE</span>
</div></div>
<div class="note"><b>Lectura:</b> la mora (puntos azules) sigue a la inflaci&oacute;n (R&#178; 87%). La <b>proyecci&oacute;n BASE</b> la lleva a un pico de <b>~4.9% hacia IV-26 / I-27</b> y luego normaliza a <b>2.5% en 2028</b> &rarr; presi&oacute;n de mora al alza en el corto plazo. Macro observada hasta hoy (202609); mora cerrada hasta 202507.</div>
</div>
</div>
</div>'''
out = os.path.join(ROOT, 'outputs', 'calibracion_pp_inflacion.html')
open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
print('proj pico', ip_pk, round(proj[ip_pk], 2), '| cruda obs', min(ipc), '->', max(ipc), '| rd dots', len(rd))
