# -*- coding: utf-8 -*-
"""COMPARATIVO 2 paneles cruzado con la RD (2021-2027, parados en 202609).
 Panel 1  mora RD (MARCADOR) vs Inflacion: cruda + MA3 + PROYECCION BASE (tabla SETIEMBRE)
 Panel 2  mora RD (MARCADOR) vs IBK+ actividad (natural) cruda+MA3 + IBK+ corrido (t+10)
Mora = marcador coloreado (ssff ink + Interbank tenue). IBK+ sin invertir. IBK+ no se proyecta.
Hoy = 202609 (linea naranja a guiones). Inflacion sube a pico ~4.9% (IV26/I27) y normaliza a 2.5%."""
import os, json, csv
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
OBS_RD, OBS_IPC, OBS_IBK, TODAY = '202507', '202607', '202610', '202610'

# ---- RD ssff / ibk (marcadores) ----
rd_ssff, rd_ibk = {}, {}
for r in csv.DictReader(open(os.path.join(ROOT, 'outputs', 'csv', 'rd_series_ppvc.csv'))):
    c = r['codmes']
    if c in IDX and c <= OBS_RD:
        rd_ssff[c] = float(r['rd_ssff_clean']) * 100; rd_ibk[c] = float(r['rd_ibk_clean']) * 100
# ---- Inflacion cruda + MA3 + proyeccion BASE ----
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
anchor = [('202607', ipc_m['202607']), ('202608', 4.43), ('202611', 4.89), ('202702', 4.93),
          ('202705', 3.72), ('202708', 2.82), ('202711', 2.84), ('202712', 2.84)]
proj = {}
for (c1, v1), (c2, v2) in zip(anchor, anchor[1:]):
    i1, i2 = IDX[c1], IDX[c2]
    for i in range(i1, i2 + 1):
        proj[CM[i]] = v1 + (v2 - v1) * (i - i1) / (i2 - i1)
# ---- IBK+ cruda + MA3 + t+10 ----
J = json.load(open(os.path.join(ROOT, 'outputs', 'json', 'ibk_slide.json')))
ibk = {r['cm']: r['ibk_raw'] for r in J['serie'] if r['cm'] in IDX and r['cm'] <= OBS_IBK and r['ibk_raw'] is not None}
ibk_m = ma3(ibk)
ibk_lead10 = {CM[i]: ibk_m[CM[i + 10]] for i in range(N) if i + 10 < N and CM[i + 10] in ibk_m}

i_rd = IDX[max(rd_ssff, key=rd_ssff.get)]
i_ipc = IDX[max(ipc, key=ipc.get)]
i_ibk = IDX[min(ibk, key=ibk.get)]
i_l10 = IDX[min(ibk_lead10, key=ibk_lead10.get)]
i_prj = IDX[max(proj, key=proj.get)]
lead, lag = i_rd - i_ipc, i_ibk - i_rd
print('ventana', CM[0], CM[-1], 'N', N, '| pico mora', CM[i_rd], 'lead', lead, 'lag', lag,
      '| pico proy', CM[i_prj], round(proj[CM[i_prj]], 2))

# ---------- geometria ----------
W = 772; cx0, cx1 = 56, 712
def xi(i): return cx0 + i / (N - 1) * (cx1 - cx0)
RDLO, RDHI = 4.0, 18.0
def syL(v, yt, yb): return yb - (v - RDLO) / (RDHI - RDLO) * (yb - yt)
def syR(v, lo, hi, yt, yb): return yb - (v - lo) / (hi - lo) * (yb - yt)
def polyd(d, sc, cls):
    pts = ' '.join(f'{xi(i):.1f},{sc(d[c]):.1f}' for i, c in enumerate(CM) if c in d and d[c] is not None)
    return f'<polyline points="{pts}" class="{cls}"/>' if pts else ''
def dotsd(d, sc, cls, r=3.0):
    return ''.join(f'<circle cx="{xi(IDX[c]):.1f}" cy="{sc(v):.1f}" r="{r}" class="{cls}"/>' for c, v in d.items())
def bracket(a, b, y, label, col):
    xa, xb = xi(a), xi(b); xm = (xa + xb) / 2
    return (f'<line x1="{xa:.1f}" y1="{y}" x2="{xb:.1f}" y2="{y}" stroke="{col}" stroke-width="1.4"/>'
            f'<line x1="{xa:.1f}" y1="{y}" x2="{xa:.1f}" y2="{y+5}" stroke="{col}" stroke-width="1.4"/>'
            f'<line x1="{xb:.1f}" y1="{y}" x2="{xb:.1f}" y2="{y+5}" stroke="{col}" stroke-width="1.4"/>'
            f'<text x="{xm:.1f}" y="{y-4}" class="brk" fill="{col}">{label}</text>')

def frame(yt, yb, rax, title, tcol):
    g = ''
    for v in range(4, 19, 2):
        g += f'<line x1="{cx0}" y1="{syL(v,yt,yb):.1f}" x2="{cx1}" y2="{syL(v,yt,yb):.1f}" class="gl"/><text x="{cx0-8}" y="{syL(v,yt,yb)+4:.1f}" class="ytl">{v}%</text>'
    lo, hi, ticks, suf = rax
    for v in ticks:
        g += f'<text x="{cx1+8}" y="{syR(v,lo,hi,yt,yb)+4:.1f}" class="ytr">{v}{suf}</text>'
    pm = f'<line x1="{xi(i_rd):.1f}" y1="{yt}" x2="{xi(i_rd):.1f}" y2="{yb}" class="pml"/>'
    td = f'<line x1="{xi(IDX[TODAY]):.1f}" y1="{yt}" x2="{xi(IDX[TODAY]):.1f}" y2="{yb}" class="tdl"/>'
    tl = f'<text x="{cx0}" y="{yt-8}" class="ptt"><tspan fill="{tcol}">&#9632;</tspan> <tspan fill="#191C20">{title}</tspan></text>'
    return g + pm + td + tl

# ----- Panel 1: mora vs inflacion + proyeccion -----
y1t, y1b = 30, 196
P1 = frame(y1t, y1b, (0, 10, [0, 2, 4, 6, 8, 10], '%'), 'Mora RD (marcador)  vs  Inflaci&oacute;n: cruda, MA3 y proyecci&oacute;n', '#05BE50')
P1 += polyd(ipc, lambda v: syR(v, 0, 10, y1t, y1b), 'cru')
P1 += polyd(proj, lambda v: syR(v, 0, 10, y1t, y1b), 'prj')
P1 += polyd(ipc_m, lambda v: syR(v, 0, 10, y1t, y1b), 'ma3')
P1 += dotsd(rd_ibk, lambda v: syL(v, y1t, y1b), 'obi', 2.2)
P1 += dotsd(rd_ssff, lambda v: syL(v, y1t, y1b), 'obs', 3.1)
P1 += f'<circle cx="{xi(i_ipc):.1f}" cy="{syR(ipc[CM[i_ipc]],0,10,y1t,y1b):.1f}" r="4" class="mk" style="fill:#05BE50"/>'
P1 += bracket(i_ipc, i_rd, y1t + 16, f'inflaci&oacute;n adelanta &#8776;{lead} m', '#067A38')
P1 += f'<text x="{xi(i_prj):.1f}" y="{syR(proj[CM[i_prj]],0,10,y1t,y1b)-9:.1f}" class="cal" fill="#067A38">pico proy. {proj[CM[i_prj]]:.1f}% &rarr; 2.5% en 2028</text>'
P1 = f'<rect x="{xi(IDX[TODAY]):.1f}" y="{y1t}" width="{cx1-xi(IDX[TODAY]):.1f}" height="{y1b-y1t:.1f}" class="imm"/>' + P1

# ----- Panel 2: mora vs IBK+ (+ t+10) -----
y2t, y2b = 262, 428
P2 = frame(y2t, y2b, (-2, 10, [0, 4, 8], ''), 'Mora RD (marcador)  vs  IBK+ actividad (natural)  +  IBK+ corrido (t+10)', '#0039A6')
P2 += polyd(ibk, lambda v: syR(v, -2, 10, y2t, y2b), 'ibc')
P2 += polyd(ibk_lead10, lambda v: syR(v, -2, 10, y2t, y2b), 'ibl')
P2 += polyd(ibk_m, lambda v: syR(v, -2, 10, y2t, y2b), 'ibm')
P2 += dotsd(rd_ibk, lambda v: syL(v, y2t, y2b), 'obi', 2.2)
P2 += dotsd(rd_ssff, lambda v: syL(v, y2t, y2b), 'obs', 3.1)
P2 += f'<circle cx="{xi(i_ibk):.1f}" cy="{syR(ibk[CM[i_ibk]],-2,10,y2t,y2b):.1f}" r="4" class="mk" style="fill:#0039A6"/>'
P2 += f'<circle cx="{xi(i_l10):.1f}" cy="{syR(ibk_lead10[CM[i_l10]],-2,10,y2t,y2b):.1f}" r="3.8" class="mk" style="fill:#64B4E6"/>'
P2 += bracket(i_rd, i_ibk, y2t + 16, f'IBK+ reacciona &#8776;{lag} m despu&eacute;s', '#0039A6')

# eje x + hoy
yb2 = 428
xax = ''
for i, c in enumerate(CM):
    if c[4:] == '01':
        xax += f'<line x1="{xi(i):.1f}" y1="{yb2}" x2="{xi(i):.1f}" y2="{yb2+5}" class="gl"/><text x="{xi(i):.1f}" y="{yb2+20}" class="xt">{c[:4]}</text>'

svg = f'''<svg viewBox="0 0 {W} 460" width="100%">{P1}{P2}{xax}
<line x1="{xi(i_rd):.1f}" y1="196" x2="{xi(i_rd):.1f}" y2="262" class="pml"/>
<text x="{xi(i_rd):.1f}" y="226" class="pm">pico mora Dic-22</text>
<text x="{xi(IDX[TODAY])-6:.1f}" y="24" class="tdt">hoy &middot; 202610</text>
<text x="{xi(IDX["202610"]):.1f}" y="40" class="zn">proyecci&oacute;n &rarr;</text></svg>'''

def card(ok, name, chips, desc):
    cc = ''.join(f'<span class="chip">{c}</span>' for c in chips)
    seal = f'<div class="seal {"sg" if ok else "sr"}">{"&#10003;" if ok else "&#10007;"}</div>'
    return f'''<div class="cc {"win" if ok else "lose"}">{seal}
<div class="cb"><div class="cn">{name}</div><div class="chips">{cc}</div><div class="cd">{desc}</div></div></div>'''

html = f'''<meta charset="utf-8"><title>Calibracion PP - comparativo RD</title>
<style>
*{{margin:0;box-sizing:border-box;font-family:'Segoe UI',system-ui,Arial,sans-serif}}
body{{background:#fff}} .slide{{width:1280px;height:720px;background:#fff;padding:26px 38px;color:#191C20;overflow:hidden}}
.eye{{font-size:13px;font-weight:800;letter-spacing:.2em;color:#9aa1a7;text-transform:uppercase}} .eye b{{color:#05BE50}}
h1{{font-size:38px;font-weight:800;letter-spacing:-.01em;margin:3px 0 0}} h1 .g{{color:#05BE50}}
.tsub{{font-size:13px;color:#6b7680;margin:3px 0 12px}} .tsub b{{color:#3a4147}}
.grid{{display:grid;grid-template-columns:398px 1fr;gap:22px}}
.hd{{font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#9aa1a7;margin-bottom:8px}}
.cc{{display:flex;gap:12px;border:2px solid;border-radius:14px;padding:13px 14px;margin-bottom:11px}}
.win{{background:#F1FBF4;border-color:#9fe3b7}} .lose{{background:#FAF6F5;border-color:#e3cbc7}}
.seal{{width:40px;height:40px;border-radius:50%;color:#fff;font-size:20px;font-weight:800;display:flex;align-items:center;justify-content:center;flex:0 0 auto}}
.sg{{background:#05BE50;box-shadow:0 0 0 4px rgba(5,190,80,.15)}} .sr{{background:#B4453C;box-shadow:0 0 0 4px rgba(180,69,60,.14)}}
.cb{{flex:1}} .cn{{font-size:16px;font-weight:800;margin-bottom:6px}}
.chips{{display:flex;gap:6px;margin-bottom:6px;flex-wrap:wrap}} .chip{{font-size:11.5px;font-weight:800;border-radius:7px;padding:3px 8px}}
.win .chip{{color:#067A38;background:#dff3e6}} .lose .chip{{color:#B4453C;background:#f4e3e1}}
.cd{{font-size:12px;color:#3a4147;line-height:1.4}} .cd b{{color:#191C20}}
.why{{background:#F5F7F8;border-radius:12px;padding:11px 14px;margin-top:2px}}
.wh{{font-size:10.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#067A38;margin-bottom:6px}}
.wi{{display:flex;gap:8px;font-size:11.5px;color:#3a4147;line-height:1.35;padding:2px 0}} .wi b{{color:#191C20}} .wn{{color:#05BE50;font-weight:800;flex:0 0 auto}}
.gl{{stroke:#EBEDEE;stroke-width:1}} .ytl{{fill:#5C626B;font-size:11px;text-anchor:end}} .ytr{{fill:#9aa1a7;font-size:11px;text-anchor:start}}
.xt{{fill:#9aa1a7;font-size:11px;text-anchor:middle}} .ptt{{font-size:12.5px;font-weight:800}}
.imm{{fill:#F6F7F8}} .pml{{stroke:#9aa1a7;stroke-width:1.2;stroke-dasharray:4 3;opacity:.6}} .pm{{fill:#6b7680;font-size:11px;font-weight:800;text-anchor:middle;paint-order:stroke;stroke:#fff;stroke-width:3px}}
.tdl{{stroke:#C77D2E;stroke-width:1.9;stroke-dasharray:5 3;opacity:.95}} .tdt{{fill:#C77D2E;font-size:11px;font-weight:800;text-anchor:end;paint-order:stroke;stroke:#fff;stroke-width:3px}}
.zn{{fill:#b0b6ba;font-size:10.5px;font-style:italic}} .brk{{font-size:11px;font-weight:800;text-anchor:middle}} .cal{{font-size:10.5px;font-weight:800;text-anchor:middle}}
.noibk{{fill:#b0b6ba;font-size:11px;font-style:italic;text-anchor:middle}}
.obs{{fill:#191C20}} .obi{{fill:#9aa1a7;opacity:.55}} .mk{{stroke:#fff;stroke-width:1.5}}
.cru{{fill:none;stroke:#05BE50;stroke-width:1.4;opacity:.4}} .ma3{{fill:none;stroke:#05BE50;stroke-width:3.2}} .prj{{fill:none;stroke:#05BE50;stroke-width:2.8;stroke-dasharray:6 4}}
.ibm{{fill:none;stroke:#0039A6;stroke-width:3}} .ibc{{fill:none;stroke:#0039A6;stroke-width:1.2;opacity:.33}}
.ibl{{fill:none;stroke:#64B4E6;stroke-width:2.6;stroke-dasharray:6 4}}
.leg{{display:flex;gap:13px;font-size:11px;color:#5C626B;margin-top:5px;padding-left:4px;flex-wrap:wrap}} .leg span{{display:inline-flex;align-items:center;gap:6px}}
.sw{{width:17px;height:3px;border-radius:2px;display:inline-block}} .dt{{width:9px;height:9px;border-radius:50%;display:inline-block}} .swd{{width:16px;height:0;border-top:2.5px dashed;display:inline-block}}
.note{{font-size:12px;color:#3a4147;line-height:1.4;background:#F1FBF4;border-left:3px solid #05BE50;padding:9px 13px;border-radius:0 9px 9px 0;margin-top:8px}} .note b{{color:#191C20}}
</style>
<div class="slide">
<div class="eye"><b>&#9632;</b> &nbsp;Modelo Adm VC &middot; selecci&oacute;n de macro &middot; parados en 202610</div>
<h1><span class="g">Calibraci&oacute;n PP</span> &mdash; inflaci&oacute;n (con proyecci&oacute;n) vs IBK+</h1>
<div class="tsub">Cruce con la <b>RD</b> (marcador): la inflaci&oacute;n <b>adelanta</b> la mora y <b>proyecta al alza</b>; IBK+ (natural) la <b>sigue</b>. Mora cerrada hasta 202507; macro observada a hoy.</div>
<div class="grid">
<div>
<div class="hd">Driver vs reacci&oacute;n</div>
{card(True,'Inflaci&oacute;n &mdash; IPC var 12m',['R&#178; 93%','adelanta &#8776;'+str(lead)+'m','proy. &#8599;'],'Pica <b>antes</b> que la mora y la explica. La <b>proyecci&oacute;n BASE</b> sube a <b>~4.9%</b> (IV-26/I-27) y normaliza a 2.5% en 2028 &rarr; presi&oacute;n de mora al alza.')}
{card(False,'IBK+ &mdash; actividad (nac.)',['R&#178; 5%','reacciona &#8776;'+str(lag)+'m','no proyecta'],'Toca fondo <b>~'+str(lag)+'m despu&eacute;s</b> del pico de mora (sin invertir). Al <b>correrlo t+10</b> su fondo calza con el pico &rarr; <b>reacciona</b>, no anticipa; es recuperaci&oacute;n (overlay FEN).')}
<div class="why"><div class="wh">Por qu&eacute; &mdash; la RD es forward 12m</div>
<div class="wi"><span class="wn">&#8250;</span><span>El driver debe <b>anticipar</b> la ventana de default; por eso importa su <b>proyecci&oacute;n</b>.</span></div>
<div class="wi"><span class="wn">&#8250;</span><span>Inflaci&oacute;n persiste y se proyecta; IBK+ no persiste, reacciona y no se proyecta.</span></div>
</div>
</div>
<div>
<div style="border:1px solid #EEF0F1;border-radius:12px;padding:6px 12px 2px">{svg}
<div class="leg">
<span><span class="dt" style="background:#191C20"></span>Mora RD ssff (obs.)</span>
<span><span class="dt" style="background:#9aa1a7"></span>Mora Interbank</span>
<span><span class="sw" style="background:#05BE50"></span>Inflaci&oacute;n MA3</span>
<span><span class="swd" style="border-color:#05BE50"></span>Proyecci&oacute;n BASE APOYO</span>
<span><span class="sw" style="background:#0039A6"></span>IBK+ MA3</span>
<span><span class="swd" style="border-color:#64B4E6"></span>IBK+ (t+10) &middot; MA3</span>
</div></div>
<div class="note"><b>Lectura:</b> la mora (puntos) <b style="color:#067A38">sigue a la inflaci&oacute;n, que adelanta ~{lead}m</b>; su <b>proyecci&oacute;n BASE (APOYO)</b> sube a ~4.9% (IV-26/I-27) &rarr; presi&oacute;n al alza. <b style="color:#0039A6">IBK+ toca fondo ~{lag}m despu&eacute;s</b>; corrido t+10 calza con el pico &rarr; <b>reacciona, no anticipa</b>. Inflaci&oacute;n = driver (se proyecta); IBK+ = recuperaci&oacute;n.</div>
</div>
</div>
</div>'''
out = os.path.join(ROOT, 'outputs', 'calibracion_pp_comparativo.html')
open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
