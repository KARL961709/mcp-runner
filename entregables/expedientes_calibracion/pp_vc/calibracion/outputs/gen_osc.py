# -*- coding: utf-8 -*-
"""Imagen del experimento de oscilacion: curva oscilacion-vs-OOT (sobreajuste) +
trayectorias PD bajo distintos lambda. Lee outputs/json/oscilacion.json."""
import os
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'outputs')
d = json.load(open(os.path.join(OUT, 'json', 'oscilacion.json')))
S = d['settings']
rd = d['rd']
base = d['paths']['base']
l2 = d['paths']['l2']
base_f = d['paths_fwd']['base']
l2_f = d['paths_fwd']['l2']
rd_proy = d['rd_proy']
meses = sorted(rd.keys())
pmes = sorted(rd_proy.keys())


# ---- Panel A: oscilacion (%) vs OOT |EC| ----
def panelA():
    w, h, pad = 470, 340, (24, 20, 54, 50)
    xmin, xmax, ymin, ymax = 90, 150, 4, 13
    xs = lambda v: pad[3] + (v - xmin) / (xmax - xmin) * (w - pad[3] - pad[1])
    ys = lambda v: h - pad[2] - (v - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    # zonas
    s.append(f'<rect x="{pad[3]}" y="{pad[0]}" width="{xs(101)-pad[3]:.1f}" height="{h-pad[0]-pad[2]}" fill="var(--okbg)"/>')
    s.append(f'<rect x="{xs(101):.1f}" y="{pad[0]}" width="{w-pad[1]-xs(101):.1f}" height="{h-pad[0]-pad[2]}" fill="var(--badbg)"/>')
    s.append(f'<text x="{(pad[3]+xs(101))/2:.1f}" y="{pad[0]+13}" text-anchor="middle" class="tk" fill="var(--ok)">defendible</text>')
    s.append(f'<text x="{(xs(101)+w-pad[1])/2:.1f}" y="{pad[0]+13}" text-anchor="middle" class="tk" fill="var(--r)">sobreajuste</text>')
    for gy in [4, 6, 8, 10, 12]:
        s.append(f'<line x1="{pad[3]}" y1="{ys(gy):.1f}" x2="{w-pad[1]}" y2="{ys(gy):.1f}" stroke="var(--grid)" stroke-width="1"/>')
        s.append(f'<text x="{pad[3]-6}" y="{ys(gy)+3:.1f}" text-anchor="end" class="tk">{gy}%</text>')
    for gx in [90, 100, 110, 120, 130, 140, 150]:
        s.append(f'<text x="{xs(gx):.1f}" y="{h-pad[2]+15:.1f}" text-anchor="middle" class="tk">{gx}%</text>')
    # linea techo sistemico (71%) -> fuera del rango x (90-150), lo notamos aparte
    pts = sorted([(p['sd_pct'] * 100, p['oot'] * 100, p) for p in S], key=lambda t: t[0])
    path = 'M ' + ' L '.join(f'{xs(x):.1f} {ys(y):.1f}' for x, y, _ in pts)
    s.append(f'<path d="{path}" fill="none" stroke="var(--muted)" stroke-width="1.5" stroke-dasharray="4 3"/>')
    for x, y, p in pts:
        col = 'var(--r)' if p['overfit'] else 'var(--ok)'
        s.append(f'<circle cx="{xs(x):.1f}" cy="{ys(y):.1f}" r="5" fill="{col}"/>')
    # etiquetas clave
    lab = {'BASE lam=1 cap[5,95]': ('BASE', 8, -8), 'sin cap lam=1.5': ('lam=1.5', 6, -8), 'sin cap lam=2': ('lam=2', -6, -8)}
    for x, y, p in pts:
        if p['lab'] in lab:
            t, dx, dy = lab[p['lab']]
            s.append(f'<text x="{xs(x)+dx:.1f}" y="{ys(y)+dy:.1f}" text-anchor="middle" class="lb" fill="var(--ink)">{t}</text>')
    s.append(f'<text x="{(pad[3]+w-pad[1])/2:.1f}" y="{h-14}" text-anchor="middle" class="ax">oscilación de la PD (% de la RD real) →</text>')
    s.append(f'<text x="14" y="{(pad[0]+h-pad[2])/2:.1f}" transform="rotate(-90 14 {(pad[0]+h-pad[2])/2:.1f})" text-anchor="middle" class="ax">← OOT |EC| (error fuera de muestra)</text>')
    s.append('</svg>')
    return '\n'.join(s)


# ---- Panel B: trayectorias PD (RD, base l=1, l=2) + PROYECCION V1 ----
def panelB():
    w, h, pad = 470, 340, (24, 16, 54, 44)
    ymin, ymax = 0.04, 0.10
    allm = meses + pmes
    n = len(allm)
    xs = [pad[3] + i / (n - 1) * (w - pad[3] - pad[1]) for i in range(n)]
    ys = lambda v: h - pad[2] - (v - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])
    hw = (xs[1] - xs[0]) / 2
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    for gy in [0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10]:
        s.append(f'<line x1="{pad[3]}" y1="{ys(gy):.1f}" x2="{w-pad[1]}" y2="{ys(gy):.1f}" stroke="var(--grid)" stroke-width="1"/>')
        s.append(f'<text x="{pad[3]-6}" y="{ys(gy)+3:.1f}" text-anchor="end" class="tk">{gy*100:.0f}</text>')
    pi = [i for i, m in enumerate(allm) if m in rd_proy]
    if pi:
        s.append(f'<rect x="{xs[pi[0]]-hw:.1f}" y="{pad[0]}" width="{w-pad[1]-(xs[pi[0]]-hw):.1f}" height="{h-pad[0]-pad[2]}" fill="var(--proy)"/>')
        s.append(f'<text x="{(xs[pi[0]]+xs[-1])/2:.1f}" y="{pad[0]+11}" text-anchor="middle" class="tk" fill="var(--muted)">proy V1</text>')
    ci = [i for i, m in enumerate(allm) if m in rd]

    def path(idxs, get):
        pts = [f'{xs[i]:.1f} {ys(get(allm[i])):.1f}' for i in idxs if get(allm[i]) is not None]
        return 'M ' + ' L '.join(pts)
    s.append(f'<path d="{path(ci, lambda m: rd.get(m))}" fill="none" stroke="var(--rd)" stroke-width="2.6"/>')
    s.append(f'<path d="{path([ci[-1]]+pi, lambda m: rd.get(m, rd_proy.get(m)))}" fill="none" stroke="var(--rd)" stroke-width="2.2" stroke-dasharray="5 4"/>')
    s.append(f'<path d="{path(list(range(n)), lambda m: base.get(m, base_f.get(m)))}" fill="none" stroke="var(--pd)" stroke-width="2.4"/>')
    s.append(f'<path d="{path(list(range(n)), lambda m: l2.get(m, l2_f.get(m)))}" fill="none" stroke="var(--warn)" stroke-width="2.2" stroke-dasharray="5 3"/>')
    for i in pi:
        s.append(f'<circle cx="{xs[i]:.1f}" cy="{ys(rd_proy[allm[i]]):.1f}" r="2.4" fill="var(--card)" stroke="var(--rd)" stroke-width="1.4"/>')
    for i in range(0, n, 4):
        s.append(f'<text x="{xs[i]:.1f}" y="{h-pad[2]+15:.1f}" text-anchor="middle" class="tk">{allm[i][2:]}</text>')
    s.append(f'<text x="{pad[3]}" y="14" class="tk" fill="var(--muted)">PD y RD (%)</text>')
    s.append('</svg>')
    return '\n'.join(s)


osc_base = next(p['sd_pct'] for p in S if p['lab'].startswith('BASE')) * 100
html = f'''<title>Oscilación de la PD</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Spectral:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{--bg:#f6f5f2;--card:#fffffe;--ink:#1c2333;--muted:#5d6577;--line:#e4e1da;--grid:#eceae4;--acc:#0f766e;--rd:#b4472e;--pd:#2f5c8f;--warn:#c8781a;--ok:#16855c;--r:#c0392b;--okbg:#e8f2ec;--badbg:#f7e9e6;--proy:#e9e4f0}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--warn:#e0a13c;--ok:#3fbd84;--r:#e06a5a;--okbg:#1a2620;--badbg:#2a1f1d;--proy:#241f30}}}}
:root[data-theme="dark"]{{--bg:#14161c;--card:#1c1f27;--ink:#e9ecf2;--muted:#9aa2b2;--line:#2b2f3a;--grid:#252932;--acc:#3fb6a8;--rd:#e07a5f;--pd:#7aa5d6;--warn:#e0a13c;--ok:#3fbd84;--r:#e06a5a;--okbg:#1a2620;--badbg:#2a1f1d;--proy:#241f30}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:1000px;margin:0 auto;padding:40px 24px 64px}}
.eyebrow{{font-family:"IBM Plex Mono";font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:31px;margin:0 0 6px;letter-spacing:-.01em}}
.lede{{color:var(--muted);font-size:15px;margin:0 0 24px;max-width:74ch}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:18px}}@media(max-width:760px){{.grid{{grid-template-columns:1fr}}}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px 20px}}
.card h3{{margin:0 0 2px;font-size:15px;font-weight:600}}.card p{{margin:0 0 10px;color:var(--muted);font-size:12.5px}}
.chart{{width:100%;height:auto;display:block}}
.tk{{font-family:"IBM Plex Mono";font-size:10px;fill:var(--muted)}}.lb{{font-family:"IBM Plex Sans";font-size:11px;font-weight:600}}.ax{{font-family:"IBM Plex Sans";font-size:11px;fill:var(--muted)}}
.legend{{display:flex;flex-wrap:wrap;gap:16px;margin-top:10px;font-size:12.5px;color:var(--muted)}}
.legend span{{display:inline-flex;align-items:center;gap:7px}}.legend i{{width:16px;height:3px;border-radius:2px;display:inline-block}}
.strip{{display:flex;gap:10px;margin:20px 0 0;flex-wrap:wrap}}
.stat{{flex:1;min-width:150px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}}
.stat b{{font-family:"Spectral";font-size:22px;display:block}}.stat span{{color:var(--muted);font-size:12px}}
.verdict{{background:var(--card);border:1px solid var(--ok);border-left:4px solid var(--ok);border-radius:12px;padding:16px 20px;margin-top:20px}}
.verdict b{{color:var(--ok)}}
</style>
<div class="wrap">
<p class="eyebrow">PP VC · ¿le falta oscilación?</p>
<h1>Cuánta oscilación agregar (y por qué no más)</h1>
<p class="lede">La PD ya oscila al <b>{osc_base:.0f}%</b> de la amplitud de la RD. Forzar más (subiendo λ) sí la hace oscilar,
pero <b>rompe el error fuera de muestra</b>: estaría persiguiendo el ~30% de la RD que es ruido idiosincrático, no ciclo.</p>
<div class="grid">
  <div class="card"><h3>A · Oscilación vs error OOT</h3><p>Cada punto = un ajuste. Más a la derecha = más oscilación. El OOT (eje Y) es el que manda: sube en pico al forzar oscilación.</p>{panelA()}</div>
  <div class="card"><h3>B · Trayectorias de la PD (+ proyección V1)</h3><p>λ=2 (naranja) oscila más y baja más en lo reciente, pero se desvía de la RD en el resto → el OOT lo castiga. La franja proy V1 son las 6 cohortes inmaduras.</p>{panelB()}
  <div class="legend"><span><i style="background:var(--rd)"></i>RD real</span><span><i style="background:var(--rd);opacity:.5"></i>RD proy V1</span><span><i style="background:var(--pd)"></i>PD base (λ=1)</span><span><i style="background:var(--warn)"></i>PD λ=2</span></div></div>
</div>
<div class="strip">
  <div class="stat"><b style="color:var(--ok)">{d['sd_sys']/d['sd_rd']*100:.0f}%</b><span>del swing es sistémico (IPC) → seguible</span></div>
  <div class="stat"><b style="color:var(--r)">{d['sd_idio']/d['sd_rd']*100:.0f}%</b><span>es idiosincrático (ruido) → NO seguir</span></div>
  <div class="stat"><b>{osc_base:.0f}%</b><span>oscila hoy la PD (ya cerca del máximo útil)</span></div>
  <div class="stat"><b style="color:var(--r)">×2.5</b><span>sube el OOT al ir de λ=1 a λ=2</span></div>
</div>
<div class="verdict"><b>Lo mejor: mantener λ=1 (la oscilación actual ya es la óptima OOT).</b> Tweak libre opcional: relajar el cap a [1,99]
(OOT 5.1→5.0%). Para MÁS oscilación defendible, el único camino es un <b>factor sistémico más rico</b> (2ª macro proyectable
o ciclo del panel), acotado al techo del ~71%. Subir λ o ρ para "verla oscilar" es sobreajuste: mejora la foto, empeora el modelo.</div>
</div>'''
open(os.path.join(OUT, 'oscilacion.html'), 'w', encoding='utf-8').write(html)
print("guardado -> outputs/oscilacion.html")
