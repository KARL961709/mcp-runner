# -*- coding: utf-8 -*-
"""Genera la lamina HTML del Factor Macro. Todo numero sale de los artefactos."""
import json
import numpy as np
import pandas as pd
from scipy.stats import norm

P = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/TCNOBANK/ENTREGA_TCNB"
S = r"C:/Users/CARLOS/AppData/Local/Temp/claude/C--Users-CARLOS/e3d2ba34-0d7e-4ad9-bafb-cb35ca25c351/scratchpad"
mm = json.load(open(P + "/Resultados/json/macro_model.json"))
vr = json.load(open(P + "/Resultados/json/vasicek_rho.json"))
lm = json.load(open(P + "/Resultados/json/lambda_mle_binomial.json"))
lr = json.load(open(P + "/Resultados/json/lra.json"))
b = mm['betas_todos']
RHO = vr['rho_final']; SQR = np.sqrt(RHO); LAM = 1.0
BETA = mm['macro_beta']; MU = mm['macro_mu']
LRA = lr.get('lra_global', 0.0698338)

d = pd.read_csv(S + "/serie_macro.csv", dtype={'codmes': str})
obs = d.dropna(subset=['rd_obs'])
mac = pd.read_csv(P + "/Data/macro_tcnb.csv", dtype={'codmes': str})

# ---- escenarios: que le hace cada senda a la PD de un cliente parado en la LRA ----
# La cadena completa, en el orden del paso 06. OJO con las dos convenciones de ft:
# en la regresion ft POSITIVO es peor; el 06 lo invierte a la convencion Vasicek,
# donde positivo es mejor. Saltear la carga o la inversion voltea el signo del
# resultado y la lamina termina diciendo que mas inflacion baja la mora.
CARGA = b['ftm']; CENTRO = mm['ft_centro']
S1R = np.sqrt(1 - RHO); Z = norm.ppf(LRA)
FMEAN = -7.930319; CAP = (-0.725565, 0.270529)      # del log del paso 05


def cadena(infl):
    ftm = BETA * (infl - MU)                        # inflacion -> ciclo
    ftmac = CARGA * ftm - CENTRO                    # ciclo -> probit(RD), centrado
    F = (Z - S1R * ftmac) / SQR                     # inversion a convencion Vasicek
    Fc = float(np.clip(F - FMEAN, *CAP))            # centrado y tope antiextrapolacion
    tope = abs(Fc - CAP[0]) < 1e-9 or abs(Fc - CAP[1]) < 1e-9
    return Fc, float(norm.cdf((Z - SQR * LAM * Fc) / S1R)), tope


# validacion: la cadena tiene que reproducir ft_calendario.csv
_v = d[d.codmes == '202605'].iloc[0]
_ftm = BETA * (3.822182 - MU)
assert abs(_ftm - _v.macro) < 1e-5, 'ftm no reproduce el csv'
assert abs(CARGA * _ftm - CENTRO - _v.ft_GLOBAL) < 1e-5, 'ft no reproduce el csv'

ESC = []
for cm in ['202612', '202712', '202812']:
    row = mac[mac.codmes == cm]
    if row.empty:
        continue
    r = row.iloc[0]
    e = {'codmes': cm}
    for k, col in [('base', 'infl_BASE'), ('pes', 'infl_PESIMISTA'), ('opt', 'infl_OPTIMISTA')]:
        inf = float(r[col])
        Fc, pdp, tope = cadena(inf)
        e[k] = {'infl': inf, 'pd': pdp, 'bps': 1e4 * (pdp - LRA), 'tope': tope}
    ESC.append(e)

# ---- grafico ----
W, H = 780, 310
ML, MR, MT, MB = 46, 14, 16, 30
ymax = 0.19
xs = lambda i: ML + i * (W - ML - MR) / (len(d) - 1)
ys = lambda v: MT + (1 - v / ymax) * (H - MT - MB)
i_tra0 = d.index[d.codmes == '202307'][0]; i_tra1 = d.index[d.codmes == '202310'][0]
i_post = d.index[d.codmes == '202411'][0]
i_last_obs = d.index[d.codmes == '202506'][0]
line_fit = " ".join("%s%.1f,%.1f" % ("M" if i == 0 else "L", xs(i), ys(v))
                    for i, v in enumerate(d.rd_pred[:i_last_obs + 1]))
line_ext = " ".join("%s%.1f,%.1f" % ("M" if i == 0 else "L", xs(i_last_obs + i), ys(v))
                    for i, v in enumerate(d.rd_pred[i_last_obs:]))
dots = "".join('<circle cx="%.1f" cy="%.1f" r="3.1"/>' % (xs(i), ys(v))
               for i, v in zip(obs.index, obs.rd_obs))
gy = "".join(
    '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f"/><text x="%d" y="%.1f">%d%%</text>'
    % (ML, ys(v / 100), W - MR, ys(v / 100), ML - 8, ys(v / 100) + 3.5, v)
    for v in [0, 5, 10, 15])
gx = "".join('<text x="%.1f" y="%d">%s</text>' % (xs(i), H - 10, d.codmes[i][:4] + "." + d.codmes[i][4:])
             for i in range(0, len(d), 6))

def pct(x, n=2):
    return ("%." + str(n) + "f%%") % (100 * x)


CARDS = [
    ("Ajuste del modelo", "%.4f" % mm['r2'], "R&sup2; sobre probit(RD), %d meses" % mm['n_meses_fit']),
    ("Aporte de la macro", "+%.3f" % mm['macro_vs_ciclo']['dr2'],
     "&Delta;R&sup2; en el panel de 5 entidades"),
    ("Error de seguimiento", "%.0f bps" % (1e4 * mm['mae_rd']), "MAE contra la RD observada"),
]
PARAMS = [
    ("&beta;", "%.4f" % BETA, "inflaci&oacute;n &rarr; ciclo", "panel, p = %.1e" % mm['macro_vs_ciclo']['pval']),
    ("carga", "%+.4f" % b['ftm'], "ciclo &rarr; probit(RD)", "p = %.2e" % mm['pvalues']['ftm']),
    ("&rho;", "%.4f" % RHO, "correlaci&oacute;n de activos", "piso; el panel midi&oacute; %.4f" % vr['rho_raw']),
    ("&radic;&rho;", "%.4f" % SQR, "transmisi&oacute;n al probit", "se aplica en el Vasicek"),
    ("&lambda;", "%.1f" % LAM, "sensibilidad al ciclo", "TOPE: el MLE pide %.3f" % lm['lambda_mle']),
]

ESC_ROWS = ""
for e in ESC:
    ESC_ROWS += ('<tr><th scope="row">%s</th>' % (e['codmes'][:4] + "&middot;" + e['codmes'][4:]))
    for k in ['opt', 'base', 'pes']:
        v = e[k]
        ESC_ROWS += ('<td><b>%.3f%%</b><i>infl %.2f%% &nbsp;&middot;&nbsp; %+.0f bps</i></td>'
                     % (100 * v['pd'], v['infl'], v['bps']))
    ESC_ROWS += "</tr>"

CORR = [
    ("Rezago de 5 meses y media m&oacute;vil de 6",
     "Contempor&aacute;nea, lag 0, sin media m&oacute;vil",
     "Los rezagos &minus;1, &minus;3 y &minus;6 cambian de signo entre mitades de muestra. Los leads mejoran el panel pero empeoran IBK de forma mon&oacute;tona: el MAE fuera de muestra pasa de 69.6 a 116.6 bps entre k=0 y k=4."),
    ("Modelo probit univariado",
     "Probit multivariado de cinco t&eacute;rminos",
     "probit(RD) = a + d&#8321;&middot;transit + d&#8322;&middot;post + b&middot;probit(PD) + carga&middot;ft. El factor de PD pesa 1.3265 y los dos escalones est&aacute;n fechados por volumen."),
    ("&beta;&#8321; = +0.66", "carga = +0.7284 &nbsp;&middot;&nbsp; &beta; = 0.0601",
     "Son dos par&aacute;metros distintos y la l&aacute;mina anterior los fund&iacute;a en uno: &beta; liga inflaci&oacute;n con el ciclo, la carga liga el ciclo con la mora."),
    ("R&sup2; 60% sobre 64 meses", "R&sup2; 0.9650 sobre 28 meses",
     "Sin la macro el mismo modelo da 0.8148. El &Delta;R&sup2; que se reporta como aporte macro, +0.333, se mide en el panel de 71 meses, no ac&aacute;."),
    ("MAE 100 bps", "MAE 53 bps", "Reconstruido desde los coeficientes publicados: 54.6 bps."),
    ("19k candidatas &rarr; 42 sobreviven &rarr; 1 elecci&oacute;n",
     "Identificaci&oacute;n en panel de 5 entidades",
     "ESTE ES EL GRAVE. El barrido F1&ndash;F8 que produce esa cascada corri&oacute; sobre <b>otro producto</b> (su json dice universo &laquo;Reenganche IBK&raquo;), su embudo deja <b>0 sobrevivientes</b> y su ranking sale vac&iacute;o. Si alguien pide ver las 42, no hay nada que mostrar."),
    ("&rho; = 0.038 &nbsp;&middot;&nbsp; &radic;&rho; = 0.19", "&rho; = 0.0332 &nbsp;&middot;&nbsp; &radic;&rho; = 0.1822",
     "Y el 0.0332 es un piso heredado del producto anterior: el panel midi&oacute; 0.0244."),
    ("&lambda; = 1.0, &laquo;est&aacute;ndar&raquo;", "&lambda; = 1.0, y es un TOPE",
     "El MLE binomial pide 2.596 con IC95 [2.479, 2.713] y rechaza &lambda;=1 con p&asymp;10&#8315;&sup1;&#8309;&#8311;. El marco Vasicek solo admite &lambda; &isin; (0,1], as&iacute; que se topea. El modelo reacciona al ciclo MENOS de lo que el dato pide."),
]
CORR_ROWS = "".join(
    '<tr><td class="was">%s</td><td class="is">%s</td><td class="why">%s</td></tr>' % c for c in CORR)


_ok = d.dropna(subset=['rd_obs'])
_SUB = {
    'W': W, 'H': H, 'MT': MT, 'MT2': MT + 12,
    'TX': '%.1f' % xs(i_tra0), 'TW': '%.1f' % (xs(i_tra1) - xs(i_tra0)),
    'BH': '%.1f' % (H - MT - MB), 'BY': H - MB,
    'PX': '%.1f' % xs(i_post), 'PXL': '%.1f' % (xs(i_post) + 5), 'TXL': '%.1f' % (xs(i_tra0) + 4),
    'GY': gy, 'GX': gx, 'FIT': line_fit, 'EXT': line_ext, 'DOTS': dots,
    'PARAMS': "".join(
        '<div class="pcard"><span class="sym">%s</span><span class="val">%s</span>'
        '<b>%s</b><small>%s</small></div>' % q for q in PARAMS),
    'CARDS': "".join(
        '<div class="card"><h3>%s</h3><span class="num big">%s</span><small>%s</small></div>' % q
        for q in CARDS),
    'ESC': ESC_ROWS, 'CORR': CORR_ROWS,
    'NMESES': mm['panel']['n_meses'], 'NCELDAS': mm['panel']['n_celdas'],
    'BETA': '%.4f' % BETA, 'MU': '%.4f' % MU, 'SQR': '%.4f' % SQR,
    'LAM': '%.1f' % LAM, 'S1R': '%.4f' % np.sqrt(1 - RHO),
    'LRAP': pct(LRA), 'NFIT': mm['n_meses_fit'], 'FIT0': '202303', 'FIT1': '202506',
    'PROY0': '202606', 'PROY1': '202912', 'OBSFIN': '202605',
    'MAEREC': '%.1f' % (1e4 * (_ok.rd_pred - _ok.rd_obs).abs().mean()),
    'MAEDEC': '%.1f' % (1e4 * mm['mae_rd']),
}

from string import Template
HTML = Template("""<title>TC No Bancarizado &middot; Factor Macro</title>
<style>
:root{
  --ink:#0D1714; --body:#2C3A34; --slate:#5C6E66; --faint:#8A9A92;
  --paper:#FFFFFF; --surface:#F3F8F5; --sunk:#E9F1EC; --line:#D7E3DC;
  --green:#00A65A; --deep:#05603A; --wash:#E3F3EA;
  --bad:#B42318; --bad-bg:#FEF3F2; --warn:#B45309;
  --mono:ui-monospace,"Cascadia Mono","SF Mono",Menlo,Consolas,monospace;
  --sans:-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,Roboto,sans-serif;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --ink:#EAF3EE; --body:#C3D2CB; --slate:#94A69E; --faint:#6E827A;
  --paper:#0B1310; --surface:#111C17; --sunk:#16241E; --line:#25352D;
  --green:#3CC97F; --deep:#7FDCA9; --wash:#132A20;
  --bad:#F97066; --bad-bg:#2A1412; --warn:#E8A33D;
}}
:root[data-theme="dark"]{
  --ink:#EAF3EE; --body:#C3D2CB; --slate:#94A69E; --faint:#6E827A;
  --paper:#0B1310; --surface:#111C17; --sunk:#16241E; --line:#25352D;
  --green:#3CC97F; --deep:#7FDCA9; --wash:#132A20;
  --bad:#F97066; --bad-bg:#2A1412; --warn:#E8A33D;
}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--body);
     font-family:var(--sans);font-size:15px;line-height:1.55;
     -webkit-font-smoothing:antialiased}
.wrap{max-width:1180px;margin:0 auto;padding:36px 26px 72px}
h1{font-size:clamp(26px,3.4vw,38px);line-height:1.1;margin:0;color:var(--deep);
   font-weight:700;letter-spacing:-.022em;text-wrap:balance}
h1 span{color:var(--faint);font-weight:400}
h2{font-size:19px;margin:0;color:var(--ink);font-weight:650;letter-spacing:-.012em;text-wrap:balance}
h3{font-size:12px;margin:0;color:var(--slate);font-weight:700;
   letter-spacing:.1em;text-transform:uppercase}
p{margin:0}
.lede{font-size:16.5px;color:var(--slate);max-width:66ch;margin-top:10px}
header{border-bottom:2px solid var(--deep);padding-bottom:18px;margin-bottom:30px}
.grid{display:grid;gap:22px}
.cols{grid-template-columns:minmax(260px,320px) 1fr}
@media(max-width:900px){.cols{grid-template-columns:1fr}}
.card{background:var(--surface);border:1px solid var(--line);border-radius:3px;padding:18px 20px}
.card.plain{background:var(--paper)}
.stack{display:flex;flex-direction:column;gap:22px}
.row{display:flex;flex-direction:column;gap:9px}
.num{font-family:var(--mono);font-variant-numeric:tabular-nums;color:var(--ink)}
.big{font-size:30px;font-weight:600;letter-spacing:-.03em;line-height:1;color:var(--deep)}
.cards3{display:grid;grid-template-columns:repeat(auto-fit,minmax(168px,1fr));gap:14px}
.cards3 .card{display:flex;flex-direction:column;gap:6px}
.cards3 small{color:var(--slate);font-size:12.5px;line-height:1.4}
table{border-collapse:collapse;width:100%;font-size:14px}
.params th,.params td{text-align:left;padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:baseline}
.params tr:last-child td,.params tr:last-child th{border-bottom:0}
.params th{width:64px;font-family:var(--mono);font-size:16px;color:var(--deep);font-weight:600}
.params .v{font-family:var(--mono);font-variant-numeric:tabular-nums;color:var(--ink);
           font-weight:600;white-space:nowrap}
.params .n{color:var(--slate);font-size:12.5px;display:block;line-height:1.35}
.prow{display:grid;grid-template-columns:repeat(auto-fit,minmax(178px,1fr));
      gap:14px}
.pcard{background:var(--surface);border:1px solid var(--line);border-radius:3px;
       padding:15px 17px;display:flex;flex-direction:column;gap:3px}
.pcard .sym{font-family:var(--sans);font-size:20px;color:var(--deep);font-weight:600;line-height:1.2}
.pcard .val{font-family:var(--mono);font-variant-numeric:tabular-nums;font-size:21px;
            color:var(--ink);font-weight:600;letter-spacing:-.02em;line-height:1.25}
.pcard b{color:var(--body);font-size:13px;font-weight:600;margin-top:4px}
.pcard small{color:var(--slate);font-size:12px;line-height:1.4;font-family:var(--mono)}
.chart{background:var(--paper);border:1px solid var(--line);border-radius:3px;padding:14px 10px 6px;overflow-x:auto}
svg{display:block;width:100%;height:auto;min-width:600px}
.gl line{stroke:var(--line);stroke-width:1}
.gl text{fill:var(--faint);font-family:var(--mono);font-size:10px;text-anchor:end}
.gx text{fill:var(--faint);font-family:var(--mono);font-size:9.5px;text-anchor:middle}
.fit{fill:none;stroke:var(--green);stroke-width:2.4;stroke-linejoin:round;stroke-linecap:round}
.ext{fill:none;stroke:var(--green);stroke-width:2.4;stroke-dasharray:5 4;opacity:.62}
.pts circle{fill:var(--ink)}
.band{fill:var(--wash)}
.mark{stroke:var(--slate);stroke-width:1;stroke-dasharray:3 3}
.blab{fill:var(--slate);font-size:10.5px;font-family:var(--mono)}
.key{display:flex;gap:20px;flex-wrap:wrap;padding:10px 4px 2px;font-size:12.5px;color:var(--slate)}
.key i{display:inline-block;vertical-align:middle;margin-right:7px}
.k-d{width:9px;height:9px;border-radius:50%;background:var(--ink)}
.k-l{width:20px;height:3px;background:var(--green);border-radius:2px}
.k-x{width:20px;height:3px;background:repeating-linear-gradient(90deg,var(--green) 0 5px,transparent 5px 9px)}
.k-b{width:13px;height:11px;background:var(--wash);border:1px solid var(--line)}
.gear{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:0;
      border:1px solid var(--line);border-radius:3px;overflow:hidden}
.step{padding:17px 19px;background:var(--surface);border-right:1px solid var(--line);
      display:flex;flex-direction:column;gap:7px}
.step:last-child{border-right:0;background:var(--wash)}
@media(max-width:820px){.step{border-right:0;border-bottom:1px solid var(--line)}
  .step:last-child{border-bottom:0}}
.step .cad{font-family:var(--mono);font-size:10.5px;letter-spacing:.09em;text-transform:uppercase;
           color:var(--green);font-weight:700}
.step b{color:var(--ink);font-size:14.5px;font-weight:650}
.step .f{font-family:var(--mono);font-size:13px;color:var(--deep);
         background:var(--paper);border:1px solid var(--line);border-radius:2px;
         padding:6px 8px;overflow-x:auto;white-space:nowrap}
.step small{color:var(--slate);font-size:12.5px;line-height:1.45}
.esc{width:100%;font-size:14px}
.esc th,.esc td{padding:11px 12px;border-bottom:1px solid var(--line);text-align:left}
.esc thead th{font-size:11.5px;letter-spacing:.09em;text-transform:uppercase;color:var(--slate);
              font-weight:700;border-bottom:1.5px solid var(--line)}
.esc tbody th{font-family:var(--mono);color:var(--slate);font-weight:600;width:88px}
.esc td b{font-family:var(--mono);font-variant-numeric:tabular-nums;color:var(--ink);
          font-size:16px;font-weight:600;display:block}
.esc td i{font-style:normal;font-family:var(--mono);font-size:12px;color:var(--slate)}
.esc tbody tr:last-child th,.esc tbody tr:last-child td{border-bottom:0}
.warn{border-left:3px solid var(--bad);background:var(--bad-bg);padding:16px 20px;border-radius:0 3px 3px 0}
.warn h3{color:var(--bad)}
.corr{width:100%;font-size:13.5px;margin-top:6px}
.corr th,.corr td{padding:11px 13px;border-bottom:1px solid var(--line);
                  text-align:left;vertical-align:top}
.corr thead th{font-size:11.5px;letter-spacing:.09em;text-transform:uppercase;
               color:var(--slate);font-weight:700}
.corr .was{color:var(--bad);text-decoration:line-through;text-decoration-thickness:1px;
           width:24%;font-family:var(--mono);font-size:12.5px}
.corr .is{color:var(--deep);font-weight:600;width:26%;font-family:var(--mono);font-size:12.5px}
.corr .why{color:var(--slate);line-height:1.5}
.corr tr:last-child td{border-bottom:0}
.tw{overflow-x:auto}
footer{margin-top:14px;padding-top:16px;border-top:1px solid var(--line);
       color:var(--faint);font-size:12.5px;font-family:var(--mono);line-height:1.7}
a{color:var(--green)}
:focus-visible{outline:2px solid var(--green);outline-offset:2px}
</style>

<div class="wrap">
<header>
  <h1>TC No Bancarizado <span>&middot; Factor Macro</span></h1>
  <p class="lede">La inflaci&oacute;n contempor&aacute;nea explica el movimiento de la mora. El ciclo se
  identifica en un panel de cinco entidades, no en IBK sola, y se transmite a la PD del mes por el
  Vasicek de un factor.</p>
</header>

<div class="grid cols">
  <div class="stack">
    <div class="card">
      <h3>La variable</h3>
      <p style="margin-top:9px"><b style="color:var(--ink);font-size:17px">Inflaci&oacute;n &middot; IPC Lima</b></p>
      <p style="color:var(--slate);font-size:13.5px;margin-top:5px">Variaci&oacute;n interanual (12m),
      <b style="color:var(--ink)">contempor&aacute;nea</b>. Sin rezago y sin media m&oacute;vil.
      A m&aacute;s inflaci&oacute;n, mayor mora.</p>
      <p style="color:var(--slate);font-size:13px;margin-top:11px;padding-top:11px;border-top:1px solid var(--line)">
      Se eligi&oacute; sobre la <b style="color:var(--ink)">expectativa</b> de inflaci&oacute;n, con la que
      correlaciona 0.970: empatan fuera de muestra (69.6 contra 68.4 bps), la inflaci&oacute;n gana dentro
      (53.0 contra 60.8) y sobre todo <b style="color:var(--ink)">tiene proyecci&oacute;n por escenario
      hasta 2029</b>.</p>
    </div>

    <div class="card">
      <h3>C&oacute;mo se identifica el ciclo</h3>
      <p style="color:var(--slate);font-size:13.5px;margin-top:9px">Panel de las
      <b style="color:var(--ink)">5 entidades</b> del alcance con efectos fijos de entidad y de tiempo:
      ${NMESES} meses, ${NCELDAS} celdas. Lo que mueve a las cinco a la vez es ciclo; lo propio de cada
      banco cae al residuo por construcci&oacute;n.</p>
      <p style="color:var(--slate);font-size:13px;margin-top:11px;padding-top:11px;border-top:1px solid var(--line)">
      Sobre IBK sola no se identifica nada: la regresi&oacute;n en niveles da positiva y las
      <b style="color:var(--ink)">dos mitades dan negativas</b>. Era tendencia contra tendencia.</p>
    </div>

  </div>

  <div class="stack">
    <h2>La inflaci&oacute;n explica el movimiento de la mora</h2>
    <div class="chart">
      <svg viewBox="0 0 ${W} ${H}" role="img"
           aria-label="RD observada contra RD predicha por el modelo macro, 202303 a 202605">
        <rect class="band" x="${TX}" y="${MT}" width="${TW}" height="${BH}"/>
        <g class="gl">${GY}</g>
        <line class="mark" x1="${PX}" y1="${MT}" x2="${PX}" y2="${BY}"/>
        <text class="blab" x="${PXL}" y="${MT2}">202411 &middot; corte de pol&iacute;tica</text>
        <text class="blab" x="${TXL}" y="${MT2}">apret&oacute;n</text>
        <path class="fit" d="${FIT}"/>
        <path class="ext" d="${EXT}"/>
        <g class="pts">${DOTS}</g>
        <g class="gx">${GX}</g>
      </svg>
      <div class="key">
        <span><i class="k-d"></i>RD 12m observada</span>
        <span><i class="k-l"></i>RD predicha &middot; ventana de ajuste</span>
        <span><i class="k-x"></i>predicha sin mora madura a&uacute;n</span>
        <span><i class="k-b"></i>escal&oacute;n transitorio 202307&ndash;202310</span>
      </div>
    </div>
    <div class="cards3">${CARDS}</div>
  </div>
</div>

<h2 style="margin-top:38px">Los cinco par&aacute;metros</h2>
<p class="lede" style="margin-bottom:14px">Ninguno es libre: cada uno se estim&oacute; en su propio
paso y qued&oacute; fijo. Dos llevan una nota que conviene decir en voz alta antes de que la pregunten.</p>
<div class="prow">${PARAMS}</div>

<h2 style="margin-top:38px">C&oacute;mo engrana la proyecci&oacute;n trimestral con la PD mensual</h2>
<p class="lede" style="margin-bottom:16px">El BCRP publica la senda de inflaci&oacute;n por trimestre y la
PD se calcula todos los meses. La cadena que une las dos cadencias tiene cuatro pasos y ning&uacute;n
par&aacute;metro libre: una vez fijados &beta;, &rho; y &lambda;, la senda macro determina el
desplazamiento.</p>
<div class="gear">
  <div class="step">
    <span class="cad">Trimestral &middot; BCRP</span>
    <b>Senda de inflaci&oacute;n</b>
    <small>Reporte de Inflaci&oacute;n, tres escenarios. En la serie viven como
    <span style="font-family:var(--mono)">proy BASE</span> desde ${PROY0} hasta ${PROY1}.</small>
  </div>
  <div class="step">
    <span class="cad">Mensual</span>
    <b>Se lleva a mes</b>
    <small>Los meses entre publicaciones se completan. El &uacute;ltimo IPC observado es ${OBSFIN};
    202602 no ten&iacute;a dato y entr&oacute; como despeje del trimestre.</small>
  </div>
  <div class="step">
    <span class="cad">Ciclo</span>
    <b>La inflaci&oacute;n se vuelve ft</b>
    <div class="f">ft = ${BETA} &times; (infl &minus; ${MU})</div>
    <small>&mu; es la inflaci&oacute;n media del panel. Cuando la inflaci&oacute;n est&aacute; en su media,
    ft = 0 y la PD no se mueve.</small>
  </div>
  <div class="step">
    <span class="cad">PD del mes</span>
    <b>ft desplaza la PD</b>
    <div class="f">F = (z_LRA &minus; ${S1R} &times; ft) &divide; ${SQR}</div>
    <div class="f">PD_PIT = &Phi;( (&Phi;&#8315;&sup1;(PD_TTC) &minus; ${SQR} &times; ${LAM} &times; F) &divide; ${S1R} )</div>
    <small>La primera l&iacute;nea invierte el signo: en la regresi&oacute;n ft positivo es
    <b>peor</b>, en el Vasicek F positivo es <b>mejor</b>. Despu&eacute;s F se centra en cero sobre la
    ventana de la LRA y se topea a [&minus;0.726, +0.271], el P5&ndash;P95, para no extrapolar.</small>
  </div>
</div>

<h2 style="margin-top:34px">Qu&eacute; le hace cada escenario a la PD</h2>
<p class="lede" style="margin-bottom:14px">Desplazamiento sobre un cliente parado en la LRA de la cartera
(${LRAP}). El signo es el que corresponde: m&aacute;s inflaci&oacute;n, m&aacute;s mora.</p>
<div class="tw"><table class="esc">
  <thead><tr><th>Horizonte</th><th>Optimista</th><th>Base</th><th>Pesimista</th></tr></thead>
  <tbody>${ESC}</tbody>
</table></div>

<div class="warn" style="margin-top:44px">
  <h3>Correcciones respecto de la l&aacute;mina anterior &middot; uso interno, no va al comit&eacute;</h3>
  <p style="margin-top:8px;font-size:13.5px;color:var(--body)">La versi&oacute;n previa de esta l&aacute;mina
  qued&oacute; de una generaci&oacute;n anterior del pipeline. Ocho valores cambian, y el &uacute;ltimo bloque
  no es un n&uacute;mero sino una historia de selecci&oacute;n que no ocurri&oacute;.</p>
  <div class="tw"><table class="corr">
    <thead><tr><th>Dec&iacute;a</th><th>Es</th><th>Por qu&eacute;</th></tr></thead>
    <tbody>${CORR}</tbody>
  </table></div>
</div>

<footer>
Fuentes &middot; macro_model.json &middot; vasicek_rho.json &middot; lambda_mle_binomial.json &middot;
lra.json &middot; ft_calendario.csv &middot; rd_mensual.csv &middot; macro_tcnb.csv<br>
Ventana de ajuste ${FIT0}&ndash;${FIT1} (${NFIT} meses) &middot; ciclo identificado sobre ${NMESES} meses de panel &middot;
serie predicha reconstruida desde los coeficientes publicados, MAE ${MAEREC} bps contra ${MAEDEC} declarados
</footer>
</div>
""").substitute(_SUB)

open(S + "/lamina_factor_macro.html", "w", encoding="utf-8").write(HTML)
print("escrito: lamina_factor_macro.html  (%d KB)" % (len(HTML) // 1024))
print()
print("escenarios sobre LRA = %s" % pct(LRA))
for e in ESC:
    print("  %s   opt %.2f%% (%+.0f bps)   base %.2f%% (%+.0f bps)   pes %.2f%% (%+.0f bps)" % (
        e['codmes'], e['opt']['infl'], e['opt']['bps'], e['base']['infl'], e['base']['bps'],
        e['pes']['infl'], e['pes']['bps']))
