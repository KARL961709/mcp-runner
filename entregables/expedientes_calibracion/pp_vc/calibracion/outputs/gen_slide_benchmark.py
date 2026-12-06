# -*- coding: utf-8 -*-
"""Lamina GERENCIAL del benchmark: Inflacion MA3 vs IBK+(t+10) MA3.
Reusa el GRAFICO COMPLETO del comparativo (2 paneles, 2021-2027, proyeccion, todas las series)
y agrega en la izquierda: indicadores HAC (t, R2, observable) + sentido economico + kill-shot."""
import os, json, csv, warnings
import pandas as pd, numpy as np
from scipy.stats import norm
import statsmodels.api as sm
warnings.filterwarnings('ignore')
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

rd_ssff, rd_ibk = {}, {}
for r in csv.DictReader(open(os.path.join(ROOT, 'outputs', 'csv', 'rd_series_ppvc.csv'))):
    c = r['codmes']
    if c in IDX and c <= OBS_RD:
        rd_ssff[c] = float(r['rd_ssff_clean']) * 100; rd_ibk[c] = float(r['rd_ibk_clean']) * 100
mt = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc = {r.codmes: float(r.infl) for r in mt[mt.fuente == 'observado'].itertuples() if r.codmes in IDX and r.codmes <= OBS_IPC}
def ma3(d):
    o = {}
    for i, c in enumerate(CM):
        if c in d:
            v = [d[CM[j]] for j in (i - 2, i - 1, i) if j >= 0 and CM[j] in d]; o[c] = sum(v) / len(v)
    return o
ipc_m = ma3(ipc)
anchor = [('202607', ipc_m['202607']), ('202608', 4.43), ('202611', 4.89), ('202702', 4.93),
          ('202705', 3.72), ('202708', 2.82), ('202711', 2.84), ('202712', 2.84)]
proj = {}
for (c1, v1), (c2, v2) in zip(anchor, anchor[1:]):
    i1, i2 = IDX[c1], IDX[c2]
    for i in range(i1, i2 + 1):
        proj[CM[i]] = v1 + (v2 - v1) * (i - i1) / (i2 - i1)
J = json.load(open(os.path.join(ROOT, 'outputs', 'json', 'ibk_slide.json')))
ibk = {r['cm']: r['ibk_raw'] for r in J['serie'] if r['cm'] in IDX and r['cm'] <= OBS_IBK and r['ibk_raw'] is not None}
ibk_m = ma3(ibk)
ibk_lead10 = {CM[i]: ibk_m[CM[i + 10]] for i in range(N) if i + 10 < N and CM[i + 10] in ibk_m}
i_rd = IDX[max(rd_ssff, key=rd_ssff.get)]; i_ipc = IDX[max(ipc, key=ipc.get)]
i_ibk = IDX[min(ibk, key=ibk.get)]; i_l10 = IDX[min(ibk_lead10, key=ibk_lead10.get)]
i_prj = IDX[max(proj, key=proj.get)]; lead, lag = i_rd - i_ipc, i_ibk - i_rd

# ---- HAC stats (ventana de ajuste 202201-202507) ----
Wf = [c for c in months('202201', '202507') if c in rd_ssff and c in ipc_m and c in ibk_m and c in ibk_lead10]
yv = np.array([norm.ppf(rd_ssff[c] / 100) for c in Wf])
def hac(xd):
    x = np.array([xd[c] for c in Wf]); X = sm.add_constant(x)
    o = sm.OLS(yv, X).fit(); h = sm.OLS(yv, X).fit(cov_type='HAC', cov_kwds={'maxlags': 12})
    return h.tvalues[1], o.rsquared
t_ipc, r2_ipc = hac(ipc_m); t_ibk, r2_ibk = hac(ibk_m); t_l10, r2_l10 = hac(ibk_lead10)
print('HAC  IPC t%.1f R2%.2f | IBKhoy t%.1f R2%.2f | IBK+10 t%.1f R2%.2f' % (t_ipc, r2_ipc, t_ibk, r2_ibk, t_l10, r2_l10))

# ================= GRAFICO (identico al comparativo) =================
Wd = 772; cx0, cx1 = 56, 712
def xi(i): return cx0 + i / (N - 1) * (cx1 - cx0)
RDLO, RDHI = 4.0, 18.0
def syL(v, yt, yb): return yb - (v - RDLO) / (RDHI - RDLO) * (yb - yt)
def syR(v, lo, hi, yt, yb): return yb - (v - lo) / (hi - lo) * (yb - yt)
def polyd(d, sc, cls):
    pts = ' '.join(f'{xi(i):.1f},{sc(d[c]):.1f}' for i, c in enumerate(CM) if c in d and d[c] is not None)
    return f'<polyline points="{pts}" class="{cls}"/>' if pts else ''
def dotsd(d, sc, cls, r=3.0):
    return ''.join(f'<circle cx="{xi(IDX[c]):.1f}" cy="{sc(v):.1f}" r="{r}" class="{cls}"/>' for c, v in d.items())
def bracket(a, b, yy, label, col):
    xa, xb = xi(a), xi(b); xm = (xa + xb) / 2
    return (f'<line x1="{xa:.1f}" y1="{yy}" x2="{xb:.1f}" y2="{yy}" stroke="{col}" stroke-width="1.4"/>'
            f'<line x1="{xa:.1f}" y1="{yy}" x2="{xa:.1f}" y2="{yy+5}" stroke="{col}" stroke-width="1.4"/>'
            f'<line x1="{xb:.1f}" y1="{yy}" x2="{xb:.1f}" y2="{yy+5}" stroke="{col}" stroke-width="1.4"/>'
            f'<text x="{xm:.1f}" y="{yy-4}" class="brk" fill="{col}">{label}</text>')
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
y1t, y1b = 30, 196
P1 = frame(y1t, y1b, (0, 10, [0, 2, 4, 6, 8, 10], '%'), 'Inflaci&oacute;n: cruda, MA3 y proyecci&oacute;n BASE APOYO  vs  mora', '#05BE50')
P1 += polyd(ipc, lambda v: syR(v, 0, 10, y1t, y1b), 'cru')
P1 += polyd(proj, lambda v: syR(v, 0, 10, y1t, y1b), 'prj')
P1 += polyd(ipc_m, lambda v: syR(v, 0, 10, y1t, y1b), 'ma3')
P1 += dotsd(rd_ibk, lambda v: syL(v, y1t, y1b), 'obi', 2.2)
P1 += dotsd(rd_ssff, lambda v: syL(v, y1t, y1b), 'obs', 3.1)
P1 += f'<circle cx="{xi(i_ipc):.1f}" cy="{syR(ipc[CM[i_ipc]],0,10,y1t,y1b):.1f}" r="4" class="mk" style="fill:#05BE50"/>'
P1 += bracket(i_ipc, i_rd, y1t + 16, f'inflaci&oacute;n adelanta &#8776;{lead} m', '#067A38')
P1 += f'<text x="{xi(i_prj):.1f}" y="{syR(proj[CM[i_prj]],0,10,y1t,y1b)-9:.1f}" class="cal" fill="#067A38">pico proy. {proj[CM[i_prj]]:.1f}% &rarr; 2.5% en 2028</text>'
P1 = f'<rect x="{xi(IDX[TODAY]):.1f}" y="{y1t}" width="{cx1-xi(IDX[TODAY]):.1f}" height="{y1b-y1t:.1f}" class="imm"/>' + P1
y2t, y2b = 262, 428
P2 = frame(y2t, y2b, (-2, 10, [0, 4, 8], ''), 'IBK+ actividad (natural): cruda, MA3  +  IBK+ corrido (t+10) MA3  vs  mora', '#0039A6')
P2 += polyd(ibk, lambda v: syR(v, -2, 10, y2t, y2b), 'ibc')
P2 += polyd(ibk_lead10, lambda v: syR(v, -2, 10, y2t, y2b), 'ibl')
P2 += polyd(ibk_m, lambda v: syR(v, -2, 10, y2t, y2b), 'ibm')
P2 += dotsd(rd_ibk, lambda v: syL(v, y2t, y2b), 'obi', 2.2)
P2 += dotsd(rd_ssff, lambda v: syL(v, y2t, y2b), 'obs', 3.1)
P2 += f'<circle cx="{xi(i_ibk):.1f}" cy="{syR(ibk[CM[i_ibk]],-2,10,y2t,y2b):.1f}" r="4" class="mk" style="fill:#0039A6"/>'
P2 += f'<circle cx="{xi(i_l10):.1f}" cy="{syR(ibk_lead10[CM[i_l10]],-2,10,y2t,y2b):.1f}" r="3.8" class="mk" style="fill:#64B4E6"/>'
P2 += bracket(i_rd, i_ibk, y2t + 16, f'IBK+ reacciona &#8776;{lag} m despu&eacute;s (espejo)', '#0039A6')
yb2 = 428
xax = ''
for i, c in enumerate(CM):
    if c[4:] == '01':
        xax += f'<line x1="{xi(i):.1f}" y1="{yb2}" x2="{xi(i):.1f}" y2="{yb2+5}" class="gl"/><text x="{xi(i):.1f}" y="{yb2+20}" class="xt">{c[:4]}</text>'
svg = f'''<svg viewBox="0 0 {Wd} 460" width="100%">{P1}{P2}{xax}
<line x1="{xi(i_rd):.1f}" y1="196" x2="{xi(i_rd):.1f}" y2="262" class="pml"/>
<text x="{xi(i_rd):.1f}" y="226" class="pm">pico mora Dic-22</text>
<text x="{xi(IDX[TODAY])-6:.1f}" y="24" class="tdt">hoy &middot; 202610</text>
<text x="{xi(IDX["202610"]):.1f}" y="40" class="zn">proyecci&oacute;n &rarr;</text></svg>'''

# ================= columna izquierda: indicadores + economia =================
def irow(nm, sub, t, r2, obs, verd, cls):
    return f'''<tr class="{cls}"><td class="bn"><b>{nm}</b><span>{sub}</span></td><td class="tc">{t}</td><td class="tc">{r2}</td><td class="tc ob">{obs}</td><td class="vb">{verd}</td></tr>'''

html = f'''<meta charset="utf-8"><title>Benchmark - Inflacion vs IBK+(t+10)</title>
<style>
*{{margin:0;box-sizing:border-box;font-family:'Segoe UI',system-ui,Arial,sans-serif}}
body{{background:#fff}} .slide{{width:1280px;height:720px;background:#fff;padding:24px 34px;color:#191C20;overflow:hidden}}
.eye{{font-size:12.5px;font-weight:800;letter-spacing:.2em;color:#9aa1a7;text-transform:uppercase}} .eye b{{color:#05BE50}}
h1{{font-size:31px;font-weight:800;letter-spacing:-.01em;margin:3px 0 0}} h1 .g{{color:#05BE50}}
.tsub{{font-size:12.5px;color:#6b7680;margin:2px 0 11px}} .tsub b{{color:#3a4147}}
.grid{{display:grid;grid-template-columns:406px 1fr;gap:20px}}
.hd{{font-size:11px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#9aa1a7;margin:0 0 6px}}
table.ind{{width:100%;border-collapse:collapse;margin-bottom:11px}}
table.ind th{{font-size:9.5px;font-weight:800;color:#9aa1a7;text-transform:uppercase;padding:3px 4px;text-align:center;border-bottom:1.5px solid #EEF0F1}}
table.ind th.l{{text-align:left}} table.ind td{{padding:6px 4px;font-size:12px;border-bottom:1px solid #F2F3F3}}
.bn b{{display:block;font-size:12.5px;font-weight:800}} .bn span{{font-size:9.5px;color:#9aa1a7}}
.tc{{text-align:center;font-variant-numeric:tabular-nums;font-weight:700}} .ob{{font-weight:800}}
.vb{{text-align:center;font-size:16px}}
tr.win .tc{{color:#067A38}} tr.lose .tc{{color:#B4453C}} tr.warn .tc{{color:#C77D2E}}
tr.win{{background:#F6FCF8}} tr.lose{{background:#FBF6F5}} tr.warn{{background:#FCF8F3}}
table.econ{{width:100%;border-collapse:collapse;margin-bottom:10px}} .econ td,.econ th{{border:1px solid #EEF0F1;padding:6px 8px;font-size:11.5px;vertical-align:top;line-height:1.3}}
.econ th{{background:#F5F7F8;font-size:10px}} .econ th.dr{{color:#067A38}} .econ th.ec{{color:#0039A6}}
.econ .rl{{font-weight:800;color:#5C626B;font-size:9.5px;text-transform:uppercase;width:62px;background:#FAFBFB}}
.econ .d b{{color:#067A38}} .econ .e b{{color:#0039A6}}
.kill{{background:#0F191E;color:#fff;border-radius:10px;padding:11px 14px;display:flex;align-items:center;gap:13px}}
.kill .big{{font-size:24px;font-weight:800;line-height:1;flex:0 0 auto}} .kill .big .g{{color:#38d87e}} .kill .big .r{{color:#e8857c}}
.kill .tx{{font-size:11px;line-height:1.35;color:#c9d1d6}} .kill .tx b{{color:#fff}}
.fn{{font-size:10px;color:#9aa1a7;line-height:1.45;margin-top:6px;padding-top:9px;border-top:1px solid #F1F2F3}}
.ch{{border:1px solid #EEF0F1;border-radius:12px;padding:5px 11px 2px}}
.leg{{display:flex;gap:11px;font-size:10.5px;color:#5C626B;margin-top:4px;padding-left:4px;flex-wrap:wrap}} .leg span{{display:inline-flex;align-items:center;gap:5px}}
.sw{{width:16px;height:3px;border-radius:2px;display:inline-block}} .swd{{width:15px;height:0;border-top:2.5px dashed;display:inline-block}} .dt{{width:8px;height:8px;border-radius:50%;display:inline-block}}
.gl{{stroke:#EBEDEE;stroke-width:1}} .ytl{{fill:#5C626B;font-size:11px;text-anchor:end}} .ytr{{fill:#9aa1a7;font-size:11px;text-anchor:start}}
.xt{{fill:#9aa1a7;font-size:11px;text-anchor:middle}} .ptt{{font-size:12px;font-weight:800}}
.imm{{fill:#F6F7F8}} .pml{{stroke:#9aa1a7;stroke-width:1.2;stroke-dasharray:4 3;opacity:.6}} .pm{{fill:#6b7680;font-size:11px;font-weight:800;text-anchor:middle;paint-order:stroke;stroke:#fff;stroke-width:3px}}
.tdl{{stroke:#C77D2E;stroke-width:1.9;stroke-dasharray:5 3;opacity:.95}} .tdt{{fill:#C77D2E;font-size:11px;font-weight:800;text-anchor:end;paint-order:stroke;stroke:#fff;stroke-width:3px}}
.zn{{fill:#b0b6ba;font-size:10.5px;font-style:italic}} .brk{{font-size:11px;font-weight:800;text-anchor:middle}} .cal{{font-size:10.5px;font-weight:800;text-anchor:middle}}
.obs{{fill:#191C20}} .obi{{fill:#9aa1a7;opacity:.55}} .mk{{stroke:#fff;stroke-width:1.5}}
.cru{{fill:none;stroke:#05BE50;stroke-width:1.4;opacity:.4}} .ma3{{fill:none;stroke:#05BE50;stroke-width:3.2}} .prj{{fill:none;stroke:#05BE50;stroke-width:2.8;stroke-dasharray:6 4}}
.ibm{{fill:none;stroke:#0039A6;stroke-width:3}} .ibc{{fill:none;stroke:#0039A6;stroke-width:1.2;opacity:.33}} .ibl{{fill:none;stroke:#64B4E6;stroke-width:2.6;stroke-dasharray:6 4}}
</style>
<div class="slide">
<div class="eye"><b>&#9632;</b> &nbsp;Modelo Adm VC &middot; benchmark de macro</div>
<h1><span class="g">Inflaci&oacute;n MA3</span> &nbsp;vs&nbsp; IBK+ (t+10) &middot; MA3 &mdash; &iquest;driver o eco?</h1>
<div class="tsub">Mismo cruce con la RD (2021&ndash;hoy + proyecci&oacute;n). A la derecha el gr&aacute;fico; a la izquierda los indicadores y el sentido econ&oacute;mico.</div>
<div class="grid">
<div>
<div class="hd">Indicadores &middot; probit(RD) ~ X &middot; HAC &middot; fwd-12m &middot; 2022&ndash;25</div>
<table class="ind">
<tr><th class="l">Candidata</th><th>t HAC</th><th>R&#178;</th><th>obs. a t</th><th></th></tr>
{irow('Inflaci&oacute;n MA3','IPC var12m [t]','+%.1f'%t_ipc,'%.0f%%'%(r2_ipc*100),'S&iacute;','&#10003;','win')}
{irow('IBK+ (t+10) MA3','actividad futuro','%.1f'%t_l10,'%.0f%%'%(r2_l10*100),'No','&#9888;','warn')}
{irow('IBK+ hoy MA3','actividad [t]','%.1f'%t_ibk,'%.0f%%'%(r2_ibk*100),'S&iacute;','&#10007;','lose')}
</table>
<div class="hd">Sentido econ&oacute;mico</div>
<table class="econ">
<tr><th></th><th class="dr">INFLACI&Oacute;N</th><th class="ec">IBK+</th></tr>
<tr><td class="rl">Naturaleza</td><td class="d">shock <b>ex&oacute;geno</b> a la capacidad de pago</td><td class="e">actividad <b>end&oacute;gena</b> al ciclo</td></tr>
<tr><td class="rl">vs mora</td><td class="d">la <b>antecede</b> (~6m)</td><td class="e">la <b>sigue</b>/espeja (~10m)</td></tr>
<tr><td class="rl">Rol</td><td class="d"><b>driver PD</b></td><td class="e"><b>recuperaci&oacute;n</b> (overlay FEN)</td></tr>
</table>
<div class="fn">Fuente: RD ssff (sistema), IPC BCRP, IBK+ nac. &middot; ajuste 202201&ndash;202507 (n=43) &middot; proy. BASE APOYO (set-2026) &middot; t con Newey-West HAC (maxlags 12, solape MA(11) de la RD fwd-12m).</div>
</div>
<div>
<div class="ch">{svg}
<div class="leg">
<span><span class="dt" style="background:#191C20"></span>Mora RD ssff</span>
<span><span class="dt" style="background:#9aa1a7"></span>Mora Interbank</span>
<span><span class="sw" style="background:#05BE50"></span>Inflaci&oacute;n MA3</span>
<span><span class="swd" style="border-color:#05BE50"></span>Proy. BASE APOYO</span>
<span><span class="sw" style="background:#0039A6"></span>IBK+ MA3</span>
<span><span class="swd" style="border-color:#64B4E6"></span>IBK+ (t+10) &middot; MA3</span>
</div></div>
</div>
</div>
</div>'''
out = os.path.join(ROOT, 'outputs', 'calibracion_pp_benchmark.html')
open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
