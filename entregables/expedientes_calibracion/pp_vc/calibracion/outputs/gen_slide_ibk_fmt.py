# -*- coding: utf-8 -*-
"""IBK+ en el FORMATO de la lamina de inflacion (Calibracion PP Resultados).
Mismo layout: VARIABLE + 3 sellos + estabilidad + chart. Sellos ROJOS (IBK+ no pasa)."""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, 'outputs', 'json', 'ibk_slide.json')))
SER = D['serie']; N = len(SER)
fwd0 = next(i for i, r in enumerate(SER) if r['cm'] > '202507')

# ---- chart ----
cx0, cy0, cx1, cy1 = 58, 28, 700, 398
rlo, rhi, ilo, ihi = 4.0, 18.0, -2.0, 10.0
def xi(i): return cx0 + i / (N - 1) * (cx1 - cx0)
def syr(v): return cy1 - (v - rlo) / (rhi - rlo) * (cy1 - cy0)
def syi(v): return cy1 - (v - ilo) / (ihi - ilo) * (cy1 - cy0)
nmax = max(r['n'] for r in SER if r['n'])
grid = ''
for v in range(4, 19, 2):
    grid += f'<line x1="{cx0}" y1="{syr(v):.1f}" x2="{cx1}" y2="{syr(v):.1f}" class="gl"/><text x="{cx0-10}" y="{syr(v)+4:.1f}" class="ytl">{v}%</text>'
for v in [0, 3, 6, 9]:
    grid += f'<text x="{cx1+10}" y="{syi(v)+4:.1f}" class="ytr">{v}</text>'
xt = ''
for i, r in enumerate(SER):
    if r['cm'][4:] == '01':
        xt += f'<line x1="{xi(i):.1f}" y1="{cy1}" x2="{xi(i):.1f}" y2="{cy1+5}" class="gl"/><text x="{xi(i):.1f}" y="{cy1+22}" class="xt">{r["cm"][:4]}</text>'
band = f'<rect x="{xi(fwd0):.1f}" y="{cy0}" width="{cx1-xi(fwd0):.1f}" height="{cy1-cy0}" class="fwd"/><line x1="{xi(fwd0):.1f}" y1="{cy0}" x2="{xi(fwd0):.1f}" y2="{cy1}" class="fwl"/><text x="{xi(fwd0)+8:.1f}" y="{cy0+16}" class="zn">proyecci&oacute;n &rarr;</text>'
vol = ''.join(f'<rect x="{xi(i)-3.5:.1f}" y="{cy1-(r["n"]/nmax*40):.1f}" width="7" height="{r["n"]/nmax*40:.1f}" class="vol"/>' for i, r in enumerate(SER) if r['n'])
fit = ' '.join(f'{xi(i):.1f},{syr(r["fit_ibk"]*100):.1f}' for i, r in enumerate(SER) if r['fit_ibk'])
cru = ' '.join(f'{xi(i):.1f},{syi(r["ibk_raw"]):.1f}' for i, r in enumerate(SER) if r['ibk_raw'] is not None)
dots = ''.join(f'<circle cx="{xi(i):.1f}" cy="{syr(r["rd_ibk"]*100):.1f}" r="3.6" class="obs"/>' for i, r in enumerate(SER) if r['rd_ibk'])
svg = f'''<svg viewBox="0 0 768 440" width="100%">{band}{grid}{xt}{vol}
<polyline points="{cru}" class="cru"/><polyline points="{fit}" class="fit"/>{dots}</svg>'''

def seal(ok):
    c = '#05BE50' if ok else '#B4453C'; mk = '&#10003;' if ok else '&#10007;'
    return f'<div class="seal" style="background:{c}">{mk}</div>'
def icard(num, label, desc, sub):
    return f'''<div class="icard">{seal(False)}<div class="num">{num}</div>
<div class="itx"><b>{label}</b> {desc}<div class="isub">{sub}</div></div></div>'''

EST = [('subida 2022', 3.15), ('baja 2023-24', 1.74), ('reciente 2025', 3.30)]
maxe = 3.5
bars = ''.join(f'<div class="eb"><span>{k}</span><div class="ebar"><div class="ebf" style="width:{v/maxe*100:.0f}%"></div></div><b>{v:.2f} pp</b></div>' for k, v in EST)

html = f'''<meta charset="utf-8"><title>Calibracion PP - IBK+</title>
<style>
*{{margin:0;box-sizing:border-box;font-family:'Segoe UI',system-ui,Arial,sans-serif}}
body{{background:#fff}} .slide{{width:1280px;height:720px;background:#fff;padding:30px 42px;color:#191C20;position:relative;overflow:hidden}}
.eye{{font-size:15px;font-weight:800;letter-spacing:.22em;color:#9aa1a7;text-transform:uppercase}} .eye b{{color:#05BE50}}
h1{{font-size:46px;font-weight:800;letter-spacing:-.01em;margin:4px 0 0}} h1 .g{{color:#05BE50}}
.tsub{{font-size:14px;color:#6b7680;margin:2px 0 14px}}
.grid{{display:grid;grid-template-columns:440px 1fr;gap:26px}}
.vcard{{border:2px solid #e3cbc7;border-radius:16px;padding:16px 18px;margin-bottom:14px;background:#fff}}
.vlab{{font-size:12px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:#B4453C}}
.vname{{font-size:23px;font-weight:800;margin:3px 0 6px}}
.vdesc{{font-size:13px;color:#5C626B;line-height:1.4;margin-bottom:11px}}
.tags{{display:flex;gap:9px}} .tag{{font-size:12.5px;font-weight:700;color:#B4453C;background:#FAF0EE;border-radius:9px;padding:6px 12px}}
.icard{{display:flex;align-items:center;gap:14px;background:#F5F7F8;border-radius:14px;padding:13px 16px;margin-bottom:11px}}
.seal{{width:48px;height:48px;border-radius:50%;color:#fff;font-size:24px;font-weight:800;display:flex;align-items:center;justify-content:center;flex:0 0 auto;box-shadow:0 0 0 4px rgba(180,69,60,.14)}}
.num{{font-size:35px;font-weight:800;color:#191C20;width:96px;flex:0 0 auto;line-height:1}}
.itx{{font-size:13px;color:#3a4147;line-height:1.35}} .itx b{{color:#191C20;font-weight:800}}
.isub{{font-size:11px;color:#9aa1a7;margin-top:4px}}
.esth{{font-size:13px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#B4453C;margin:2px 0 8px}}
.eb{{display:flex;align-items:center;gap:9px;font-size:12.5px;color:#3a4147;margin-bottom:5px}} .eb span{{width:92px;flex:0 0 auto}} .eb b{{width:52px;text-align:right;flex:0 0 auto;font-variant-numeric:tabular-nums}}
.ebar{{flex:1;height:9px;background:#EEF0F1;border-radius:5px;overflow:hidden}} .ebf{{height:100%;background:#d08a83;border-radius:5px}}
.gl{{stroke:#E8EAEB;stroke-width:1}} .ytl{{fill:#5C626B;font-size:13px;text-anchor:end}} .ytr{{fill:#9aa1a7;font-size:13px;text-anchor:start}}
.xt{{fill:#9aa1a7;font-size:13px;text-anchor:middle}} .fwd{{fill:#F6F7F8}} .fwl{{stroke:#cfd4d7;stroke-width:1;stroke-dasharray:3 3}} .zn{{fill:#aab0b5;font-size:12px;font-style:italic}}
.vol{{fill:#EDEFF0}}
.fit{{fill:none;stroke:#B4453C;stroke-width:3.5}}
.cru{{fill:none;stroke:#5C626B;stroke-width:1.6;stroke-dasharray:2 3}}
.obs{{fill:#c2c8cd}}
.leg{{display:flex;gap:26px;font-size:13.5px;color:#5C626B;margin-top:4px;padding-left:6px;flex-wrap:wrap}} .leg span{{display:inline-flex;align-items:center;gap:8px}}
.sw{{width:22px;height:4px;border-radius:2px;display:inline-block}} .dt{{width:10px;height:10px;border-radius:50%;background:#c2c8cd;display:inline-block}} .swd{{width:20px;height:0;border-top:2px dotted #5C626B;display:inline-block}}
.note{{font-size:13px;color:#3a4147;line-height:1.5;background:#FAF6F5;border-left:3px solid #B4453C;padding:11px 15px;border-radius:0 9px 9px 0;margin-top:12px}} .note b{{color:#191C20}}
</style>
<div class="slide">
<div class="eye"><b>&#9632;</b> &nbsp;Modelo Adm VC</div>
<h1><span class="g">Calibraci&oacute;n PP</span> &nbsp;Resultados</h1>
<div class="tsub">Variable <b>alternativa</b> evaluada: IBK+ (actividad) &mdash; &iquest;puede reemplazar a la inflaci&oacute;n?</div>
<div class="grid">
<div>
<div class="vcard">
<div class="vlab">Variable evaluada</div>
<div class="vname">IBK+ &mdash; actividad (nac.)</div>
<div class="vdesc">&Iacute;ndice de actividad IBK nacional, MA3, sentido natural. Probada contra la mora como alternativa a la inflaci&oacute;n.</div>
<div class="tags"><div class="tag">candidata directa</div><div class="tag">descartada &mdash; no driver</div></div>
</div>
{icard('5%','Explicaci&oacute;n baja:','IBK+ explica solo 5 de cada 100 puntos del movimiento de la mora.','R&#178; como driver &middot; sistema &middot; 2022&ndash;2025')}
{icard('&minus;0.9','Sin causalidad:','basta 2 para ser confiable; aqu&iacute; es &minus;0.9.','significancia &middot; t-Student &middot; p = 0.39')}
{icard('&plusmn;2.4 pp','Error alto','al estimar la mora, <b>4&times;</b> el de la inflaci&oacute;n.','error medio &middot; MAE = 239 bps')}
<div class="esth">Inestable en todo el ciclo &mdash;</div>
{bars}
</div>
<div>
<div style="border:1px solid #EEF0F1;border-radius:12px;padding:8px 14px 4px">{svg}
<div class="leg">
<span><span class="sw" style="background:#B4453C"></span>Mora "explicada" por IBK+</span>
<span><span class="dt"></span>Mora Interbank PP F&aacute;cil (obs.)</span>
<span><span class="swd"></span>IBK+ actividad (cruda)</span>
</div></div>
<div class="note"><b>Lectura:</b> la l&iacute;nea de IBK+ queda <b>plana</b> &mdash; ignora el ciclo de la mora (R&#178; 5% vs 87% de la inflaci&oacute;n). IBK+ <b>reacciona</b> a la mora (10m despu&eacute;s), no la anticipa &rarr; es se&ntilde;al de <b>recuperaci&oacute;n</b> (overlay FEN), no driver de PD.</div>
</div>
</div>
</div>'''
out = os.path.join(ROOT, 'outputs', 'calibracion_pp_ibk.html')
open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
