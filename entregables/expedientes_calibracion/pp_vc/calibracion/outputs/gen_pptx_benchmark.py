# -*- coding: utf-8 -*-
"""Replica EDITABLE (PPTX) de la lamina benchmark: header + 2 tablas nativas +
2 graficos NATIVOS de doble eje (Excel incrustado). Mora en marcadores, macro en lineas
(proyeccion y t+10 punteadas). Motor enr-ppt-editable + python-pptx para el doble eje."""
import os, sys, json, csv, warnings
from copy import deepcopy
import pandas as pd, numpy as np
from scipy.stats import norm
import statsmodels.api as sm
warnings.filterwarnings('ignore')

SKILL = r"C:\Users\CARLOS\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\local-agent-mode-sessions\skills-plugin\47605a77-e2ab-4661-9efe-85d048cc6bab\ba2b094c-6faa-46ff-b8b7-d2b5dca44b1a\skills\enr-ppt-editable\scripts"
sys.path.insert(0, SKILL)
from deck import Deck
from pptx.util import Inches, Pt
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE, XL_TICK_MARK
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TCNB = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data'
OUT = os.path.join(ROOT, 'outputs', 'calibracion_pp_benchmark.pptx')

# ---------------- datos (igual que la lamina HTML) ----------------
def months(lo, hi):
    y, m, o = int(lo[:4]), int(lo[4:]), []
    while f'{y}{m:02d}' <= hi:
        o.append(f'{y}{m:02d}'); m += 1
        if m > 12: m, y = 1, y + 1
    return o
CM = months('202101', '202712'); N = len(CM); IDX = {c: i for i, c in enumerate(CM)}
OBS_RD, OBS_IPC, OBS_IBK = '202507', '202607', '202610'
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
            v = [d[CM[j]] for j in (i-2, i-1, i) if j >= 0 and CM[j] in d]; o[c] = sum(v)/len(v)
    return o
ipc_m = ma3(ipc)
anchor = [('202607', ipc_m['202607']), ('202608', 4.43), ('202611', 4.89), ('202702', 4.93),
          ('202705', 3.72), ('202708', 2.82), ('202711', 2.84), ('202712', 2.84)]
proj = {}
for (c1, v1), (c2, v2) in zip(anchor, anchor[1:]):
    i1, i2 = IDX[c1], IDX[c2]
    for i in range(i1, i2 + 1): proj[CM[i]] = v1 + (v2 - v1) * (i - i1) / (i2 - i1)
J = json.load(open(os.path.join(ROOT, 'outputs', 'json', 'ibk_slide.json')))
ibk = {r['cm']: r['ibk_raw'] for r in J['serie'] if r['cm'] in IDX and r['cm'] <= OBS_IBK and r['ibk_raw'] is not None}
ibk_m = ma3(ibk)
ibk_l10 = {CM[i]: ibk_m[CM[i+10]] for i in range(N) if i+10 < N and CM[i+10] in ibk_m}
# HAC
Wf = [c for c in months('202201', '202507') if c in rd_ssff and c in ipc_m and c in ibk_m and c in ibk_l10]
yv = np.array([norm.ppf(rd_ssff[c] / 100) for c in Wf])
def hac(xd):
    x = np.array([xd[c] for c in Wf]); X = sm.add_constant(x)
    o = sm.OLS(yv, X).fit(); h = sm.OLS(yv, X).fit(cov_type='HAC', cov_kwds={'maxlags': 12})
    return h.tvalues[1], o.rsquared
t_ipc, r2_ipc = hac(ipc_m); t_ibk, r2_ibk = hac(ibk_m); t_l10, r2_l10 = hac(ibk_l10)
def arr(d): return [d.get(c) for c in CM]
cats = [c[:4] if c[4:] == '01' else '' for c in CM]

# ---------------- helpers de grafico ----------------
GREEN = RGBColor(0x05, 0xBE, 0x50); GREEN_F = RGBColor(0x9F, 0xDD, 0xB8)
BLUE = RGBColor(0x00, 0x39, 0xA6); CEL = RGBColor(0x64, 0xB4, 0xE6); CEL_F = RGBColor(0xAE, 0xD6, 0xF0)
INK = RGBColor(0x19, 0x1C, 0x20); GREY = RGBColor(0x9A, 0xA1, 0xA7); BORD = RGBColor(0xE2, 0xE5, 0xE3)

def _numfmt(ax_el, code):
    for e in ax_el.xpath('./c:numFmt'): ax_el.remove(e)
    nf = ax_el.makeelement(qn('c:numFmt'), {'formatCode': code, 'sourceLinked': '0'})
    ax_el.xpath('./c:axPos')[0].addnext(nf)

def move_to_secondary(chart, n_primary, sec_min=None, sec_max=None, sec_fmt=None, sec_title=None):
    cs = chart._chartSpace
    plotArea = cs.xpath('./c:chart/c:plotArea')[0]
    lineChart = plotArea.xpath('./c:lineChart')[0]
    sers = lineChart.xpath('./c:ser')
    catAx = plotArea.xpath('./c:catAx')[0]; valAx = plotArea.xpath('./c:valAx')[0]
    sec_cat, sec_val = '600000001', '600000002'
    new_lc = deepcopy(lineChart)
    for s in new_lc.xpath('./c:ser'): new_lc.remove(s)
    moved = sers[n_primary:]
    for s in moved: lineChart.remove(s)
    first_axid = new_lc.xpath('./c:axId')[0]
    for s in moved: first_axid.addprevious(s)
    na = new_lc.xpath('./c:axId'); na[0].set('val', sec_cat); na[1].set('val', sec_val)
    sval = deepcopy(valAx)
    sval.xpath('./c:axId')[0].set('val', sec_val)
    sval.xpath('./c:crossAx')[0].set('val', sec_cat)
    sval.xpath('./c:axPos')[0].set('val', 'r')
    for cr in sval.xpath('./c:crosses'): sval.remove(cr)
    sval.xpath('./c:crossAx')[0].addnext(sval.makeelement(qn('c:crosses'), {'val': 'max'}))
    sc = sval.xpath('./c:scaling')[0]
    ol = sc.xpath('./c:orientation')
    if ol:
        orient = ol[0]
    else:
        orient = sc.makeelement(qn('c:orientation'), {'val': 'minMax'}); sc.insert(0, orient)
    for t in ('c:max', 'c:min'):
        for e in sc.xpath('./' + t): sc.remove(e)
    anc = orient
    if sec_max is not None:
        mx = sc.makeelement(qn('c:max'), {'val': str(sec_max)}); anc.addnext(mx); anc = mx
    if sec_min is not None:
        anc.addnext(sc.makeelement(qn('c:min'), {'val': str(sec_min)}))
    if sec_fmt: _numfmt(sval, sec_fmt)
    if sec_title is not None:
        tt = sval.xpath('./c:title//a:t')
        if tt: tt[0].text = sec_title
    scat = deepcopy(catAx)
    scat.xpath('./c:axId')[0].set('val', sec_cat)
    scat.xpath('./c:crossAx')[0].set('val', sec_val)
    scat.xpath('./c:delete')[0].set('val', '1')
    plotArea.append(new_lc); plotArea.append(sval); plotArea.append(scat)

def set_manual_plot(chart, px, py, pw, ph):
    plotArea = chart._chartSpace.xpath('./c:chart/c:plotArea')[0]
    for e in plotArea.xpath('./c:layout'): plotArea.remove(e)
    lay = plotArea.makeelement(qn('c:layout'), {})
    ml = lay.makeelement(qn('c:manualLayout'), {})
    ml.append(ml.makeelement(qn('c:layoutTarget'), {'val': 'inner'}))
    ml.append(ml.makeelement(qn('c:xMode'), {'val': 'edge'})); ml.append(ml.makeelement(qn('c:yMode'), {'val': 'edge'}))
    ml.append(ml.makeelement(qn('c:x'), {'val': str(px)})); ml.append(ml.makeelement(qn('c:y'), {'val': str(py)}))
    ml.append(ml.makeelement(qn('c:w'), {'val': str(pw)})); ml.append(ml.makeelement(qn('c:h'), {'val': str(ph)}))
    lay.append(ml); plotArea.insert(0, lay)

def style_mora(s, col, size):
    s.format.line.fill.background()
    s.marker.style = XL_MARKER_STYLE.CIRCLE; s.marker.size = size
    s.marker.format.fill.solid(); s.marker.format.fill.fore_color.rgb = col
    s.marker.format.line.fill.background()

def style_line(s, col, w, dash=False, faint=False):
    s.format.line.color.rgb = col; s.format.line.width = Pt(w)
    s.marker.style = XL_MARKER_STYLE.NONE
    if dash: s.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH

def build_chart(sl, x, y, w, h, prim, sec, sec_min, sec_max, sec_fmt, title, sec_title):
    cd = CategoryChartData(); cd.categories = cats
    for nm, vals, _ in prim + sec:
        cd.add_series(nm, tuple(vals), 'General')
    gf = sl.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.font.name = 'Poppins'; ch.font.size = Pt(8); ch.font.color.rgb = GREY
    allser = list(ch.series)
    for i, (nm, vals, st) in enumerate(prim + sec):
        s = allser[i]
        st(s)
    # eje primario (mora %) — configurar ANTES de crear el secundario (1 solo valAx)
    va = ch.value_axis; va.minimum_scale = 4; va.maximum_scale = 18
    va.tick_labels.number_format = '0"%"'; va.tick_labels.number_format_is_linked = False
    va.tick_labels.font.size = Pt(8); va.tick_labels.font.color.rgb = GREY
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = BORD; va.major_gridlines.format.line.width = Pt(0.5)
    va.format.line.color.rgb = BORD; va.major_tick_mark = XL_TICK_MARK.NONE
    va.has_title = True; va.axis_title.text_frame.text = 'Mora %'
    va.axis_title.text_frame.paragraphs[0].runs[0].font.size = Pt(8)
    va.axis_title.text_frame.paragraphs[0].runs[0].font.color.rgb = GREY
    va.axis_title.text_frame.paragraphs[0].runs[0].font.bold = True
    ca = ch.category_axis; ca.has_major_gridlines = False; ca.format.line.color.rgb = BORD
    ca.tick_labels.font.size = Pt(8); ca.tick_labels.font.color.rgb = GREY; ca.major_tick_mark = XL_TICK_MARK.NONE
    # ahora sí: mover la macro al eje secundario (derecha)
    move_to_secondary(ch, len(prim), sec_min=sec_min, sec_max=sec_max, sec_fmt=sec_fmt, sec_title=sec_title)
    set_manual_plot(ch, 0.085, 0.05, 0.85, 0.70)
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False; ch.legend.font.size = Pt(7.5); ch.legend.font.color.rgb = GREY
    return ch

# ---------------- deck ----------------
d = Deck(footer_title="Calibración PD · PP Visión Cliente", footer_sub="Comité de Riesgos", rule=True)
s = d.slide()
y = s.header(eyebrow="Modelo Adm VC · benchmark de macro",
             title="Inflación MA3 vs IBK+ (t+10)·MA3 — ¿driver o eco?",
             lead=[("Mismo cruce con la ", {}), ("RD —default forward 12m—", {"bold": True, "color": "accent_dark"}),
                   (" (2021–hoy + proy.); la macro entra ", {}), ("contemporánea (lag0)", {"bold": True}), (".", {})],
             y=0.44)

LX, LW = 0.67, 4.12
CX, CW = 5.05, 7.6
top = y + 0.06

# --- tabla indicadores ---
yi = top
s.text(LX, yi, LW, 0.22, "Indicadores · probit(RD fwd-12m) ~ X[t] lag0 · HAC", style="eyebrow")
th = s.table(LX, yi + 0.26, LW,
             headers=["Candidata", "t HAC", "R²", "obs t", ""],
             rows=[["Inflación MA3", "+%.1f" % t_ipc, "%.0f%%" % (r2_ipc*100), "Sí", "✓"],
                   ["IBK+ (t+10) MA3", "%.1f" % t_l10, "%.0f%%" % (r2_l10*100), "No", "⚠"],
                   ["IBK+ hoy MA3", "%.1f" % t_ibk, "%.0f%%" % (r2_ibk*100), "Sí", "✗"]],
             col_widths=[1.9, 0.8, 0.7, 0.7, 0.5], row_h=0.36, head_h=0.3,
             align=["left", "center", "center", "center", "center"])
tbl = list(s.sl.shapes)[-1].table
TINT = {0: 'F6FCF8', 1: 'FCF8F3', 2: 'FBF6F5'}; TCOL = {0: '067A38', 1: 'C77D2E', 2: 'B4453C'}
for ri in range(3):
    for ci in range(5):
        cell = tbl.cell(ri+1, ci)
        cell.fill.solid(); cell.fill.fore_color.rgb = RGBColor.from_string(TINT[ri])
        if ci in (1, 4):
            for p in cell.text_frame.paragraphs:
                for run in p.runs:
                    run.font.color.rgb = RGBColor.from_string(TCOL[ri]); run.font.bold = True

# --- nota "cómo leer" (en simple) ---
yn = yi + 0.26 + th + 0.09
nh = s.note(LX, yn, LW, "Cómo leer — R²: cuánto de la mora explica (más alto = más). "
                        "t HAC: qué tan confiable (|t| ≥ 2 = no es casualidad); el signo da la dirección.")

# --- tabla sentido economico ---
ye = yn + nh + 0.14
s.text(LX, ye, LW, 0.22, "Sentido económico", style="eyebrow")
eh = s.table(LX, ye + 0.26, LW,
             headers=["", "INFLACIÓN", "IBK+"],
             rows=[["Naturaleza", "shock exógeno a la capacidad de pago", "actividad endógena al ciclo"],
                   ["Timing (lag0)", "la RD es forward 12m + inflación persiste (0.86) → ya anticipa la ventana", "contemporánea no explica; solo a futuro (t+10) = eco"],
                   ["Rol", "driver de la PD", "recuperación (overlay FEN)"]],
             col_widths=[0.95, 1.65, 1.5], row_h=0.56, head_h=0.3,
             align=["left", "left", "left"])
etbl = list(s.sl.shapes)[-1].table
etbl.cell(0, 1).text_frame.paragraphs[0].runs[0].font.color.rgb = RGBColor.from_string('067A38')
etbl.cell(0, 2).text_frame.paragraphs[0].runs[0].font.color.rgb = RGBColor.from_string('0039A6')
for ri in range(1, 4):
    etbl.cell(ri, 0).text_frame.paragraphs[0].runs[0].font.bold = True
    etbl.cell(ri, 0).text_frame.paragraphs[0].runs[0].font.color.rgb = RGBColor.from_string('5C626B')

# --- nota fuente ---
yf = ye + 0.26 + eh + 0.2
s.note(LX, yf, LW, "Fuente: RD ssff (sistema), IPC BCRP, IBK+ nac. · ajuste 202201–202507 (n=43) · "
                   "proy. BASE APOYO (set-2026) · t con Newey-West HAC (maxlags 12, solape MA(11) de la RD fwd-12m).")

# --- grafico panel 1: inflacion ---
s.text(CX, top, CW, 0.24, [[("■ ", {"color": "accent", "bold": True}),
      ("Inflación (cruda · MA3 · proyección BASE APOYO) vs mora — contemporánea (lag0); proy. 4.9% → 2.5% (2028)",
       {"bold": True, "color": "ink"})]], style="item_title", size=10.5)
build_chart(s.sl, CX, top + 0.46, CW, 2.05,
            prim=[("Mora ssff", arr(rd_ssff), lambda s: style_mora(s, INK, 4)),
                  ("Mora Interbank", arr(rd_ibk), lambda s: style_mora(s, GREY, 3))],
            sec=[("Inflación cruda", arr(ipc), lambda s: style_line(s, GREEN_F, 1.25)),
                 ("Inflación MA3", arr(ipc_m), lambda s: style_line(s, GREEN, 2.75)),
                 ("Proy. BASE APOYO", arr(proj), lambda s: style_line(s, GREEN, 2.5, dash=True))],
            sec_min=0, sec_max=10, sec_fmt='0"%"', title="", sec_title="Inflación %")

# --- grafico panel 2: IBK+ ---
p2 = top + 0.46 + 2.05 + 0.14
s.text(CX, p2, CW, 0.24, [[("■ ", {"color": "005F1E", "bold": True}),
      ("IBK+ actividad natural (cruda · MA3 · t+10) vs mora — reacciona ~10m después (espejo = look-ahead)",
       {"bold": True, "color": "ink"})]], style="item_title", size=10.5)
build_chart(s.sl, CX, p2 + 0.46, CW, 2.05,
            prim=[("Mora ssff", arr(rd_ssff), lambda s: style_mora(s, INK, 4)),
                  ("Mora Interbank", arr(rd_ibk), lambda s: style_mora(s, GREY, 3))],
            sec=[("IBK+ cruda", arr(ibk), lambda s: style_line(s, CEL_F, 1.25)),
                 ("IBK+ MA3", arr(ibk_m), lambda s: style_line(s, BLUE, 2.75)),
                 ("IBK+ (t+10)·MA3", arr(ibk_l10), lambda s: style_line(s, CEL, 2.5, dash=True))],
            sec_min=-2, sec_max=10, sec_fmt='0', title="", sec_title="IBK+ índice")

d.save(OUT)
print('saved', OUT)
print('HAC', round(t_ipc, 1), round(t_l10, 1), round(t_ibk, 1))
