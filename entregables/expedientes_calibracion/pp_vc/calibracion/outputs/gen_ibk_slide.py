# -*- coding: utf-8 -*-
"""Lamina comparativa Inflacion vs IBK+ (estilo Interbank, revision de la lamina de inflacion).
IBK+ con trato justo: MA3 + signo invertido. Honesta: muestra que IBK+ no explica la mora."""
import os, json
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, 'outputs', 'json', 'ibk_slide.json')))
F = D['fit']; SER = D['serie']
ipc, ikm, ikr = F['ipc_ma3'], F['ibk_ma3'], F['ibk_raw']

# --- chart geometry ---
W, H = 1280, 720
HS = 412
cx0, cy0, cx1, cy1 = 50, 26, 706, 372
N = len(SER)
fwd0 = next(i for i, r in enumerate(SER) if r['cm'] > '202507')
ylo, yhi = 0.04, 0.18
rylo, ryhi = -2.0, 12.0
def xi(i): return cx0 + i / (N - 1) * (cx1 - cx0)
def sy(v): return cy1 - (v - ylo) / (yhi - ylo) * (cy1 - cy0)
def ry(v): return cy1 - (v - rylo) / (ryhi - rylo) * (cy1 - cy0)
nmax = max(r['n'] for r in SER if r['n'])

grid = ''
for v in [0.04, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18]:
    grid += f'<line x1="{cx0}" y1="{sy(v):.1f}" x2="{cx1}" y2="{sy(v):.1f}" class="gl"/><text x="{cx0-10}" y="{sy(v)+4:.1f}" class="yt">{v*100:.0f}%</text>'
rax = ''.join(f'<text x="{cx1+10}" y="{ry(v)+4:.1f}" class="rt">{v:.0f}%</text>' for v in [0, 3, 6, 9, 12])
rax += f'<text x="{cx1+8}" y="{cy0-9}" class="rlab">IPC / IBK+</text>'
xt = ''
for i, r in enumerate(SER):
    if r['cm'][4:] == '01':
        xt += f'<line x1="{xi(i):.1f}" y1="{cy1}" x2="{xi(i):.1f}" y2="{cy1+5}" class="gl"/><text x="{xi(i):.1f}" y="{cy1+22}" class="xt">{r["cm"][:4]}</text>'
band = f'<rect x="{xi(fwd0):.1f}" y="{cy0}" width="{cx1-xi(fwd0):.1f}" height="{cy1-cy0}" class="fwd"/><text x="{xi(fwd0)+8:.1f}" y="{cy0+16}" class="zn">mora no madura &#8594;</text>'
vol = ''.join(f'<rect x="{xi(i)-3:.1f}" y="{cy1-(r["n"]/nmax*34):.1f}" width="6" height="{r["n"]/nmax*34:.1f}" class="vol"/>' for i, r in enumerate(SER) if r['n'])
def poly(key, cls):
    pts = ' '.join(f'{xi(i):.1f},{sy(r[key]):.1f}' for i, r in enumerate(SER) if r[key])
    return f'<polyline points="{pts}" class="{cls}"/>'
def polyr(key, cls):
    pts = ' '.join(f'{xi(i):.1f},{ry(r[key]):.1f}' for i, r in enumerate(SER) if r.get(key) is not None)
    return f'<polyline points="{pts}" class="{cls}"/>'
dots = ''.join(f'<circle cx="{xi(i):.1f}" cy="{sy(r["rd_sys"]):.1f}" r="3.2" class="obs"/>' for i, r in enumerate(SER) if r['rd_sys'])
dots_ibk = ''.join(f'<circle cx="{xi(i):.1f}" cy="{sy(r["rd_ibk"]):.1f}" r="2.6" class="obsi"/>' for i, r in enumerate(SER) if r['rd_ibk'])
svg = f'''<svg viewBox="0 0 776 {HS}" width="100%" style="overflow:visible">{band}{grid}{rax}{xt}{vol}
{polyr('ipc_raw','ci')}{polyr('ibk_raw','cb')}{polyr('ibk_ma3v','li')}{poly('fit_ipc','lp')}{dots_ibk}{dots}</svg>'''


def card(tag, titulo, sub, r2, r2b, tt, pp, mae, est, sel):
    cls = 'win' if sel else 'lose'
    chk = '&#10003;' if sel else '&#10007;'
    estrows = ''.join(f'<div class="eb"><span>{k}</span><b>{v:.2f} pp</b></div>' for k, v in est.items())
    r2txt = f'{r2*100:.0f}%' + (f' <small>(raw {r2b*100:.0f}%)</small>' if r2b is not None else '')
    sig = 'p &lt; 0.001' if pp < 0.001 else f'p = {pp:.2f} &middot; <b>no signif.</b>'
    return f'''<div class="card {cls}">
<div class="ct"><span class="ico">{chk}</span><div><div class="elig">{tag}</div><div class="cn">{titulo}</div><div class="cs">{sub}</div></div></div>
<div class="mrow"><div class="met"><div class="mv">{r2txt}</div><div class="ml">R&#178; explicacion</div></div>
<div class="met"><div class="mv">{tt:+.1f}</div><div class="ml">t-Student &middot; {sig}</div></div>
<div class="met"><div class="mv">{mae:.0f} bps</div><div class="ml">error medio (MAE)</div></div></div>
<div class="est"><div class="esth">calce por tramo del ciclo</div>{estrows}</div></div>'''


html = f'''<meta charset="utf-8"><title>Calibracion PP - Inflacion vs IBK+</title>
<style>
*{{margin:0;box-sizing:border-box;font-family:'Segoe UI',system-ui,Arial,sans-serif}}
body{{background:#fff}}
.slide{{width:{W}px;height:{H}px;background:#fff;position:relative;padding:26px 40px 20px;color:#0F191E;overflow:hidden}}
.eye{{font-size:13px;font-weight:700;letter-spacing:.14em;color:#6b7680;text-transform:uppercase}}
.eye b{{color:#05BE50}}
h1{{font-size:31px;font-weight:800;margin:2px 0 2px}}
h1 .g{{color:#05BE50}}
.sub{{font-size:13px;color:#5C626B;margin-bottom:11px}}
.grid{{display:grid;grid-template-columns:462px 1fr;gap:26px}}
.card{{border-radius:14px;padding:12px 16px;margin-bottom:9px;border:1.5px solid #E6EAEC}}
.card.win{{background:#F1FBF4;border-color:#9fe3b7}}
.card.lose{{background:#FAF6F5;border-color:#e7cdc9}}
.ct{{display:flex;gap:10px;align-items:flex-start;margin-bottom:10px}}
.ico{{width:26px;height:26px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:15px;font-weight:800;color:#fff;flex:0 0 auto}}
.win .ico{{background:#05BE50}} .lose .ico{{background:#B4453C}}
.elig{{font-size:10px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;color:#067A38}}
.lose .elig{{color:#B4453C}}
.cn{{font-size:19px;font-weight:800;line-height:1.15}}
.cs{{font-size:11.5px;color:#5C626B;margin-top:2px;max-width:400px}}
.mrow{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:10px}}
.met{{background:#fff;border:1px solid #E6EAEC;border-radius:9px;padding:7px 9px}}
.mv{{font-size:21px;font-weight:800;color:#0F191E}} .mv small{{font-size:11px;font-weight:600;color:#8a9299}}
.ml{{font-size:10px;color:#6b7680;margin-top:1px;line-height:1.2}}
.est{{background:#fff;border:1px solid #E6EAEC;border-radius:9px;padding:7px 10px}}
.esth{{font-size:10px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#8a9299;margin-bottom:4px}}
.eb{{display:flex;justify-content:space-between;font-size:12px;padding:1.5px 0}} .eb b{{font-variant-numeric:tabular-nums}}
.chart{{background:#fff;border:1px solid #E6EAEC;border-radius:14px;padding:12px 14px 8px}}
.gl{{stroke:#EDEFF0;stroke-width:1}} .yt{{fill:#8a9299;font-size:12px;text-anchor:end}} .xt{{fill:#8a9299;font-size:12px;text-anchor:middle}}
.fwd{{fill:#F4F6F7}} .zn{{fill:#aab0b5;font-size:11px;font-style:italic}}
.vol{{fill:#EDEFF0}}
.lp{{fill:none;stroke:#05BE50;stroke-width:3}}
.li{{fill:none;stroke:#B4453C;stroke-width:2.2;stroke-dasharray:7 4}}
.obs{{fill:#0F191E}} .obsi{{fill:#c2c8cd}}
.rt{{fill:#9aa1a7;font-size:11px;text-anchor:start}} .rlab{{fill:#aab0b5;font-size:9.5px;text-anchor:start}}
.ci{{fill:none;stroke:#5C626B;stroke-width:1.6;stroke-dasharray:2 3}}
.cb{{fill:none;stroke:#B4453C;stroke-width:1.4;stroke-dasharray:2 3;opacity:.65}}
.leg{{display:flex;gap:20px;flex-wrap:wrap;font-size:12.5px;color:#5C626B;margin-top:6px;padding-left:4px}}
.leg span{{display:inline-flex;align-items:center;gap:7px}}
.sw{{width:20px;height:3px;border-radius:2px;display:inline-block}} .dot{{width:9px;height:9px;border-radius:50%;background:#0F191E;display:inline-block}}
.swd{{width:18px;height:0;border-top:2px dotted;display:inline-block}}
.verd{{margin-top:10px;background:#0F191E;color:#fff;border-radius:11px;padding:11px 15px;font-size:13px;line-height:1.4}}
.verd b{{color:#4fe08a}}
.note{{font-size:10.5px;color:#9aa1a7;margin-top:7px}}
</style>
<div class="slide">
<div class="eye"><b>&#9632;</b> &nbsp;Modelo Adm VC</div>
<h1>Calibraci&oacute;n PP &mdash; <span class="g">Inflaci&oacute;n</span> vs IBK+</h1>
<div class="sub">&#191;Explica IBK+ la mora como la inflaci&oacute;n? Prueba justa: IBK+ en <b>MA3</b>, sentido natural. Ventana com&uacute;n 2022&ndash;2025, mora del sistema. (relaci&oacute;n econ&oacute;mica esperada: +actividad &#8594; &minus;mora)</div>
<div class="grid">
<div>
{card('variable seleccionada','Inflaci&oacute;n &mdash; IPC (var 12m)','Variaci&oacute;n interanual, suavizada 3m, contempor&aacute;nea.', ipc['r2'], None, ipc['t'], ipc['p'], ipc['mae'], ipc['est'], True)}
{card('probada &mdash; no ajusta','IBK+ nacional (MA3)','&Iacute;ndice de actividad IBK; relaci&oacute;n inversa con la mora. Tratado igual que la inflaci&oacute;n.', ikm['r2'], ikr['r2'], ikm['t'], ikm['p'], ikm['mae'], ikm['est'], False)}
<div class="verd"><b>Veredicto:</b> IBK+ explica ~{ikr['r2']*100:.0f}% de la mora vs <b>{ipc['r2']*100:.0f}%</b> de la inflaci&oacute;n, y <b>no es significativo</b> (t={ikm['t']:+.1f}). Su rol es el componente de <b>recuperaci&oacute;n del overlay FEN</b>, no el driver macro de la PD.</div>
</div>
<div>
<div class="chart">{svg}
<div class="leg">
<span><span class="dot"></span>Mora sistema SS.FF (obs.)</span>
<span><span class="dot" style="background:#c2c8cd"></span>Mora IBK PP F&aacute;cil (obs.)</span>
<span><span class="sw" style="background:#05BE50"></span>Mora ~ inflaci&oacute;n (eje izq.)</span>
<span><span class="swd" style="border-color:#B4453C;border-top-style:dashed"></span>IBK+ nac MA3 (eje der.)</span>
<span><span class="swd" style="border-color:#5C626B"></span>IPC var12m cruda (eje der.)</span>
<span><span class="swd" style="border-color:#B4453C"></span>IBK+ nac cruda (eje der.)</span>
</div></div>
<div class="note">Ajuste probit(mora) ~ X, HAC. IBK+ MA3 R&#178;={ikm['r2']*100:.1f}% (raw {ikr['r2']*100:.1f}%), p={ikm['p']:.2f}; IPC MA3 R&#178;={ipc['r2']*100:.1f}%, p&lt;0.001. n={D['n']} meses (202201&ndash;202507). <b>Probado raw y MA3 &times; rezago 0&ndash;12:</b> con signo correcto (lag 0&ndash;1) nunca es significativo (R&#178;&le;5%); donde s&iacute; lo es (lag &ge;6) el signo se <b>invierte</b> a positivo (espurio &mdash; el shock de inflaci&oacute;n 2022 mueve a ambos; el MA3 lo agrava). Ning&uacute;n spec es signo-correcto Y significativo.</div>
</div>
</div>
</div>'''
out = os.path.join(ROOT, 'outputs', 'ibk_vs_inflacion.html')
open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html), 'bytes')
