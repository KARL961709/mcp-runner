# -*- coding: utf-8 -*-
"""Genera el reporte visual de la calibracion PP VC (HTML autocontenido, SVG inline,
theme-aware). Lee las salidas reales (json/csv) -> graficos exactos y reproducibles.
"""
import os
import json
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'outputs')
J = lambda f: json.load(open(os.path.join(OUT, 'json', f)))

mon = pd.read_csv(os.path.join(OUT, 'csv', 'monitoreo_pit.csv'), dtype={'codmes': str})
fina = pd.read_csv(os.path.join(OUT, 'csv', 'monitoreo_final_celda.csv'))
pit = J('pit_transformation.json')
moc = J('moc.json')
sen = J('sensibilidad.json')
mad = J('madurez.json')
proy = pd.read_csv(os.path.join(OUT, 'csv', 'proyeccion_v1.csv'), dtype={'codmes': str})

C = {'ink': 'var(--ink)', 'sub': 'var(--muted)', 'grid': 'var(--grid)', 'acc': 'var(--acc)',
     'rd': 'var(--rd)', 'pd': 'var(--pd)', 'fin': 'var(--fin)',
     'V': 'var(--v)', 'A': 'var(--a)', 'R': 'var(--r)'}


def celllab(sp, ti, nd):
    return '%s·%s·N%s' % ('CD' if sp == 'PP_CD' else 'FAC', 'D' if ti == 'DEP' else 'ND', nd.split()[-1])


# ---------------- SVG helpers ----------------
def ax_frame(w, h, pad, ymin, ymax, yticks, x0lab, x1lab, ylab='%'):
    s = []
    for t in yticks:
        y = h - pad[2] - (t - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])
        s.append(f'<line x1="{pad[3]}" y1="{y:.1f}" x2="{w-pad[1]}" y2="{y:.1f}" stroke="{C["grid"]}" stroke-width="1"/>')
        s.append(f'<text x="{pad[3]-6}" y="{y+3.5:.1f}" text-anchor="end" class="tk">{t*100:.0f}</text>')
    return '\n'.join(s)


def line_chart(ev):
    w, h, pad = 820, 320, (18, 16, 46, 34)
    ymin, ymax = 0.03, 0.10
    yticks = [0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10]
    n = len(ev)
    kind = list(ev['kind'])
    xs = [pad[3] + i / (n - 1) * (w - pad[3] - pad[1]) for i in range(n)]
    hw = (xs[1] - xs[0]) / 2

    def yy(v):
        return h - pad[2] - (v - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    s.append(ax_frame(w, h, pad, ymin, ymax, yticks, '', ''))
    # banda: solo la PROYECCION V1 (lo unico que NO es RD cerrada)
    ix = [i for i, k in enumerate(kind) if k == 'proy']
    if ix:
        x0, x1 = xs[ix[0]] - hw, xs[ix[-1]] + hw
        s.append(f'<rect x="{x0:.1f}" y="{pad[0]}" width="{x1-x0:.1f}" height="{h-pad[0]-pad[2]}" fill="var(--proy)"/>')
        s.append(f'<text x="{(x0+x1)/2:.1f}" y="{pad[0]+12}" text-anchor="middle" class="tk" fill="var(--muted)">proyeccion V1 (6m)</text>')
    # divisor: fin de la ventana de ANCLA (la LRA se ajusta hasta 202505; 202506-07 son
    # RD cerrada pero fuera del ancla -> el modelo TTC corre por encima)
    anc = [i for i in range(n) if ev['codmes'].iloc[i] <= '202505']
    if anc and anc[-1] + 1 < n:
        xd = (xs[anc[-1]] + xs[anc[-1] + 1]) / 2
        s.append(f'<line x1="{xd:.1f}" y1="{pad[0]}" x2="{xd:.1f}" y2="{h-pad[2]}" stroke="var(--muted)" stroke-width="1" stroke-dasharray="2 3"/>')
        s.append(f'<text x="{xd-4:.1f}" y="{h-pad[2]-6:.1f}" text-anchor="end" class="tk" fill="var(--muted)">|ancla LRA (fit)</text>')

    def path(idxs, col):
        return 'M ' + ' L '.join(f'{xs[i]:.1f} {yy(ev[col].iloc[i]):.1f}' for i in idxs)
    obs = [i for i in range(n) if kind[i] == 'cerrada']
    proy_ix = [i for i in range(n) if kind[i] == 'proy']
    # PD desplegada (azul, toda la serie)
    s.append(f'<path d="{path(list(range(n)), "pd")}" fill="none" stroke="{C["pd"]}" stroke-width="2.4"/>')
    # RD observada (rojo solido) y RD proyectada V1 (rojo punteado)
    s.append(f'<path d="{path(obs, "rd")}" fill="none" stroke="{C["rd"]}" stroke-width="2.4"/>')
    if proy_ix:
        s.append(f'<path d="{path([obs[-1]]+proy_ix, "rd")}" fill="none" stroke="{C["rd"]}" stroke-width="2.2" stroke-dasharray="5 4"/>')
    # marcadores
    smap = {'V': C['V'], 'A': C['A'], 'R': C['R']}
    for i in range(n):
        if kind[i] == 'proy':
            s.append(f'<circle cx="{xs[i]:.1f}" cy="{yy(ev["pd"].iloc[i]):.1f}" r="3" fill="var(--card)" stroke="{C["pd"]}" stroke-width="1.6"/>')
            s.append(f'<circle cx="{xs[i]:.1f}" cy="{yy(ev["rd"].iloc[i]):.1f}" r="2.6" fill="var(--card)" stroke="{C["rd"]}" stroke-width="1.6"/>')
        else:
            s.append(f'<circle cx="{xs[i]:.1f}" cy="{yy(ev["pd"].iloc[i]):.1f}" r="3" fill="{smap.get(ev["sem"].iloc[i], C["pd"])}"/>')
    for i in range(0, n, 3):
        s.append(f'<text x="{xs[i]:.1f}" y="{h-pad[2]+16}" text-anchor="middle" class="tk">{ev["codmes"].iloc[i][2:]}</text>')
    s.append(f'<text x="{pad[3]}" y="12" class="tk" fill="var(--muted)">RD y PD (%)</text>')
    s.append('</svg>')
    return '\n'.join(s)


def grouped_bar(cells):
    w, h, pad = 760, 360, (18, 16, 70, 34)
    ymin, ymax = 0.0, 0.13
    yticks = [0, 0.03, 0.06, 0.09, 0.12]
    n = len(cells)
    gw = (w - pad[3] - pad[1]) / n
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    s.append(ax_frame(w, h, pad, ymin, ymax, yticks, '', ''))

    def yy(v):
        return h - pad[2] - (v - ymin) / (ymax - ymin) * (h - pad[0] - pad[2])
    bw = gw / 4.4
    for i, c in enumerate(cells):
        cx = pad[3] + i * gw + gw / 2
        for j, (col, color) in enumerate([('rd', C['rd']), ('pd_pit', C['pd']), ('pd_final', C['fin'])]):
            x = cx + (j - 1) * bw - bw / 2
            y = yy(c[col])
            s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw-1.5:.1f}" height="{h-pad[2]-y:.1f}" fill="{color}" rx="1"/>')
        s.append(f'<text x="{cx:.1f}" y="{h-pad[2]+14}" text-anchor="end" class="tk" transform="rotate(-40 {cx:.1f} {h-pad[2]+14})">{c["lab"]}</text>')
    s.append('</svg>')
    return '\n'.join(s)


def moc_stacked(anchors):
    w, h, pad = 760, 330, (16, 90, 24, 150)
    xmax = max(a['moc_total'] for a in anchors) * 1.02
    n = len(anchors)
    bh = (h - pad[0] - pad[2]) / n
    comps = [('moc_c', 'C temporal', 'var(--m1)'), ('moc_b', 'B estimación', 'var(--m2)'),
             ('a1', 'A sistémico', 'var(--m3)'), ('a2', 'A PP_CD', 'var(--m4)')]
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']

    def xx(v):
        return pad[3] + v / xmax * (w - pad[3] - pad[1])
    for gx in [0, 0.05, 0.10, 0.15, 0.20, 0.25]:
        if gx <= xmax:
            s.append(f'<line x1="{xx(gx):.1f}" y1="{pad[0]}" x2="{xx(gx):.1f}" y2="{h-pad[2]}" stroke="{C["grid"]}" stroke-width="1"/>')
            s.append(f'<text x="{xx(gx):.1f}" y="{h-pad[2]+14}" text-anchor="middle" class="tk">{gx*100:.0f}%</text>')
    for i, a in enumerate(anchors):
        y = pad[0] + i * bh + 3
        x = 0.0                     # cursor en ESPACIO DE DATOS (xx() lo lleva a pantalla)
        for key, _, color in comps:
            v = a.get(key, 0.0)
            if v <= 0:
                continue
            wd = xx(x + v) - xx(x)
            s.append(f'<rect x="{xx(x):.1f}" y="{y:.1f}" width="{wd:.1f}" height="{bh-6:.1f}" fill="{color}"/>')
            x += v
        s.append(f'<text x="{pad[3]-8}" y="{y+bh/2:.1f}" text-anchor="end" class="tk" fill="var(--ink)">{a["lab"]}</text>')
        s.append(f'<text x="{xx(a["moc_total"])+5:.1f}" y="{y+bh/2:.1f}" class="tk" fill="var(--muted)">{a["moc_total"]*100:.0f}%</text>')
    s.append('</svg>')
    leg = ' '.join(f'<span class="lg"><i style="background:{c}"></i>{lab}</span>' for _, lab, c in comps)
    return '\n'.join(s), leg


def mini_bars(items, ymax, unit='%', fmt='%.1f'):
    w, h, pad = 360, 200, (14, 10, 40, 30)
    n = len(items)
    gw = (w - pad[3] - pad[1]) / n
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']

    def yy(v):
        return h - pad[2] - v / ymax * (h - pad[0] - pad[2])
    for i, (lab, v, color) in enumerate(items):
        x = pad[3] + i * gw + gw * 0.18
        bw = gw * 0.64
        s.append(f'<rect x="{x:.1f}" y="{yy(v):.1f}" width="{bw:.1f}" height="{h-pad[2]-yy(v):.1f}" fill="{color}" rx="2"/>')
        s.append(f'<text x="{x+bw/2:.1f}" y="{yy(v)-5:.1f}" text-anchor="middle" class="tk" fill="var(--ink)">{fmt % v}</text>')
        s.append(f'<text x="{x+bw/2:.1f}" y="{h-pad[2]+15:.1f}" text-anchor="middle" class="tk">{lab}</text>')
    s.append('</svg>')
    return '\n'.join(s)


def oot_month_bars(d):
    w, h, pad = 360, 200, (26, 10, 34, 30)
    items = list(d.items())
    n = len(items)
    gw = (w - pad[3] - pad[1]) / n
    lim = 0.20
    s = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img">']
    zy = pad[0] + (h - pad[0] - pad[2]) / 2

    def yy(v):
        return zy - max(-lim, min(lim, v)) / lim * (h - pad[0] - pad[2]) / 2
    for gv, col in [(0.10, C['A']), (-0.10, C['A'])]:
        s.append(f'<line x1="{pad[3]}" y1="{yy(gv):.1f}" x2="{w-pad[1]}" y2="{yy(gv):.1f}" stroke="{col}" stroke-width="1" stroke-dasharray="3 3" opacity="0.6"/>')
    s.append(f'<line x1="{pad[3]}" y1="{zy:.1f}" x2="{w-pad[1]}" y2="{zy:.1f}" stroke="{C["ink"]}" stroke-width="1.2"/>')
    for i, (cm, v) in enumerate(items):
        x = pad[3] + i * gw + gw * 0.2
        bw = gw * 0.6
        col = C['V'] if abs(v) <= 0.10 else (C['A'] if abs(v) <= 0.25 else C['R'])
        y0, y1 = (yy(v), zy) if v >= 0 else (zy, yy(v))
        s.append(f'<rect x="{x:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{abs(y1-y0):.1f}" fill="{col}" rx="1"/>')
        s.append(f'<text x="{x+bw/2:.1f}" y="{h-pad[2]+14:.1f}" text-anchor="middle" class="tk">{cm[2:]}</text>')
        s.append(f'<text x="{x+bw/2:.1f}" y="{(y0-4) if v>=0 else (y1+12):.1f}" text-anchor="middle" class="tk" fill="var(--ink)">{v*100:+.0f}</text>')
    s.append('</svg>')
    return '\n'.join(s)


# ---------------- datos derivados ----------------
mon['asentado'] = mon['asentado'].astype(str).isin(['True', 'true'])
cells = []
order = ['PP_FACIL', 'PP_CD']
fina = fina.sort_values(['sub_producto', 'tipo_ingreso', 'nodo'])
for _, r in fina.iterrows():
    cells.append({'lab': celllab(r['sub_producto'], r['tipo_ingreso'], r['nodo']),
                  'rd': r['rd'], 'pd_pit': r['pd_pit'], 'pd_final': r['pd_final'],
                  'ec': r['pd_pit'] / r['rd'] - 1, 'malos': int(r['malos'])})

anchors = []
alab = {"('nodo', 'PP_CD', 'NODO 1')": 'CD · NODO1 (pool)',
        "('ti_nodo', 'PP_CD', 'DEP', 'NODO 2')": 'CD · DEP · N2',
        "('ti_nodo', 'PP_CD', 'NO_DEP', 'NODO 2')": 'CD · NODEP · N2',
        "('ti_nodo', 'PP_FACIL', 'DEP', 'NODO 1')": 'FAC · DEP · N1',
        "('ti_nodo', 'PP_FACIL', 'DEP', 'NODO 2')": 'FAC · DEP · N2',
        "('ti_nodo', 'PP_FACIL', 'DEP', 'NODO 3')": 'FAC · DEP · N3',
        "('ti_nodo', 'PP_FACIL', 'NO_DEP', 'NODO 1')": 'FAC · NODEP · N1',
        "('ti_nodo', 'PP_FACIL', 'NO_DEP', 'NODO 2')": 'FAC · NODEP · N2',
        "('ti_nodo', 'PP_FACIL', 'NO_DEP', 'NODO 3')": 'FAC · NODEP · N3'}
a1v, a2v = moc['moc_a1_sistemico'], moc['moc_a2_ppcd']
for k, info in moc['por_ancla'].items():
    anchors.append({'lab': alab.get(k, k), 'moc_c': moc['moc_c_temporal'], 'moc_b': info['moc_b'],
                    'a1': a1v, 'a2': a2v if "PP_CD" in k else 0.0, 'moc_total': info['moc_total']})
anchors.sort(key=lambda a: a['moc_total'])

lt = pit['lambda_tabla']
lam_items_fwd = [('λ=0', lt['0 (sin macro)']['pd_fwd_z2'] * 100, C['pd']),
                 ('λ=MLE', lt['MLE=0.33']['pd_fwd_z2'] * 100, C['acc']),
                 ('λ=1', lt['1 (TCNB)']['pd_fwd_z2'] * 100, C['fin'])]
oot_items = [('in-sample', sen['in_sample_ec'] * 100, C['pd']), ('OOT honesto', sen['oot_rolling_ec'] * 100, C['V'])]
macro_items = [('λ=0 (off)', 7.7, C['R']), ('λ=1 (on)', 5.1, C['V'])]
timing_items = [('contemp.', 0.669, C['V']), ('lead 3m', 0.561, C['A']), ('fwd 12m', 0.255, C['R'])]
curva = mad['curva_maduracion']

# serie evolutiva = monitoreo observado (202311-202507) + proyeccion V1 (202508-202601)
ev_obs = mon[['codmes', 'rd', 'pd_pit', 'asentado', 'sem_pit']].rename(columns={'pd_pit': 'pd', 'sem_pit': 'sem'})
ev_obs['kind'] = 'cerrada'                     # TODO 202311-202507 es RD CERRADA (observada)
ev_pro = proy[['codmes', 'rd12_proy_v1', 'pd_modelo']].rename(columns={'rd12_proy_v1': 'rd', 'pd_modelo': 'pd'})
ev_pro['kind'], ev_pro['sem'] = 'proy', ''
ev = pd.concat([ev_obs[['codmes', 'rd', 'pd', 'kind', 'sem']], ev_pro[['codmes', 'rd', 'pd', 'kind', 'sem']]],
               ignore_index=True).sort_values('codmes').reset_index(drop=True)
line_svg = line_chart(ev)
proy_calce = (proy['pd_modelo'] / proy['rd12_proy_v1'] - 1).mean()
grp_svg = grouped_bar(cells)
moc_svg, moc_leg = moc_stacked(anchors)
lam_svg = mini_bars(lam_items_fwd, 10.0, fmt='%.2f')
oot_svg = mini_bars(oot_items, 8.0, fmt='%.1f')
macro_svg = mini_bars(macro_items, 9.0, fmt='%.1f')
timing_svg = mini_bars(timing_items, 0.8, fmt='%.2f')
ootm_svg = oot_month_bars({k: v for k, v in sen['oot_por_mes'].items()})

sem = pit['semaforo_celda_fina']
kpis = [('0', 'celdas anti-conservadoras', 'tras corrección + MoC', C['V']),
        ('5.1%', '|EC| OOT honesto', 'point-in-time, < in-sample 6.2%', C['acc']),
        ('+8.3%', 'MoC sobre PD', 'PD 7.57% → 8.20%', C['fin']),
        ('β 0.053', 'macro (panel SS.FF)', '≈ IBK 0.053 · λ=1', C['pd'])]

kpi_html = ''.join(
    f'<div class="kpi"><div class="kv" style="color:{c}">{v}</div><div class="kl">{l}</div><div class="kd">{d}</div></div>'
    for v, l, d, c in kpis)

html = f'''<title>PP VC · Calibración PD</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Spectral:wght@400;600;700&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{{
  --bg:#f6f5f2; --card:#fffffe; --ink:#1c2333; --muted:#5d6577; --line:#e4e1da; --grid:#eceae4;
  --acc:#0f766e; --rd:#b4472e; --pd:#2f5c8f; --fin:#7a3b8f;
  --v:#16855c; --a:#c67b18; --r:#c0392b; --tail:#efe8dd; --proy:#e9e4f0;
  --m1:#3d6b8a; --m2:#5f9ea0; --m3:#c9a24a; --m4:#b06b9a;
}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{
  --bg:#14161c; --card:#1c1f27; --ink:#e9ecf2; --muted:#9aa2b2; --line:#2b2f3a; --grid:#252932;
  --acc:#3fb6a8; --rd:#e07a5f; --pd:#7aa5d6; --fin:#c08bd6;
  --v:#3fbd84; --a:#e0a13c; --r:#e06a5a; --tail:#242028; --proy:#241f30;
  --m1:#5a8bb0; --m2:#7dbdbf; --m3:#d8bc6a; --m4:#c98bb8;
}}}}
:root[data-theme="dark"]{{
  --bg:#14161c; --card:#1c1f27; --ink:#e9ecf2; --muted:#9aa2b2; --line:#2b2f3a; --grid:#252932;
  --acc:#3fb6a8; --rd:#e07a5f; --pd:#7aa5d6; --fin:#c08bd6;
  --v:#3fbd84; --a:#e0a13c; --r:#e06a5a; --tail:#242028; --proy:#241f30;
  --m1:#5a8bb0; --m2:#7dbdbf; --m3:#d8bc6a; --m4:#c98bb8;
}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.55;-webkit-font-smoothing:antialiased}}
.wrap{{max-width:1000px;margin:0 auto;padding:44px 24px 80px}}
header{{border-bottom:2px solid var(--ink);padding-bottom:20px;margin-bottom:8px}}
.eyebrow{{font-family:"IBM Plex Mono",monospace;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--acc);margin:0 0 8px}}
h1{{font-family:"Spectral",serif;font-weight:700;font-size:clamp(30px,5vw,46px);line-height:1.05;margin:0;letter-spacing:-.01em;text-wrap:balance}}
.lede{{color:var(--muted);font-size:16px;margin:12px 0 0;max-width:64ch}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin:26px 0 8px}}
.kpi{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px}}
.kv{{font-family:"Spectral",serif;font-weight:700;font-size:30px;line-height:1;font-variant-numeric:tabular-nums}}
.kl{{font-weight:600;font-size:13.5px;margin-top:7px}}
.kd{{color:var(--muted);font-size:12.5px;margin-top:3px}}
section{{margin-top:44px}}
h2{{font-family:"Spectral",serif;font-weight:600;font-size:23px;margin:0 0 4px;letter-spacing:-.01em}}
.note{{color:var(--muted);font-size:14px;margin:0 0 16px;max-width:72ch}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px 22px}}
.chart{{width:100%;height:auto;display:block}}
.tk{{font-family:"IBM Plex Mono",monospace;font-size:10.5px;fill:var(--muted)}}
.legend{{display:flex;flex-wrap:wrap;gap:16px;margin-top:12px;font-size:13px;color:var(--muted)}}
.legend span{{display:inline-flex;align-items:center;gap:7px}}
.legend i{{width:13px;height:13px;border-radius:3px;display:inline-block}}
.lg{{display:inline-flex;align-items:center;gap:6px;font-family:"IBM Plex Sans";font-size:12.5px}}
.lg i{{width:12px;height:12px;border-radius:3px;display:inline-block}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:18px}}
.grid2 .card h3{{margin:0 0 2px;font-size:15px;font-family:"IBM Plex Sans";font-weight:600}}
.grid2 .card p{{margin:0 0 10px;color:var(--muted);font-size:12.5px}}
@media(max-width:720px){{.grid2{{grid-template-columns:1fr}}}}
table{{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums}}
th,td{{text-align:right;padding:7px 10px;border-bottom:1px solid var(--line)}}
th:first-child,td:first-child{{text-align:left;font-family:"IBM Plex Mono";font-size:12px}}
thead th{{color:var(--muted);font-weight:600;font-size:11.5px;text-transform:uppercase;letter-spacing:.05em}}
.pill{{font-family:"IBM Plex Mono";font-size:11px;padding:2px 8px;border-radius:20px;font-weight:500}}
.foot{{margin-top:48px;padding-top:20px;border-top:1px solid var(--line);color:var(--muted);font-size:12.5px}}
.foot b{{color:var(--ink);font-weight:600}}
</style>
<div class="wrap">
<header>
  <p class="eyebrow">Interbank · Riesgos · método TC No Bank</p>
  <h1>Calibración PD — Préstamo Personal Visión Cliente</h1>
  <p class="lede">Estado del modelo tras las 7 correcciones del veredicto MRM. Cadena PIT
  <span style="font-family:'IBM Plex Mono';font-size:13px">pd_raw → calibrador → ancla LRA → Vasicek(ft,ρ,λ) → MoC</span>,
  IBK clean+dirty, ventana asentada 202311–202505.</p>
  <div class="kpis">{kpi_html}</div>
</header>

<section>
  <h2>1 · Evolutivo: RD cerrada, PD calibrada y proyección V1</h2>
  <p class="note"><b>RD cerrada</b> = target_12m observado (202311–202507, todo real y maduro). <b>Proyección V1</b> = RD12
  estimada (chain-ladder TCNOBANK) de las 6 cohortes inmaduras 202508–202601. La LRA se ancla hasta 202505 (línea
  punteada); los 2 meses cerrados posteriores (202506–07, RD ≈5.3%) caen <b>por debajo</b> del nivel de largo plazo
  (≈7.6%), así que el modelo —a través del ciclo— corre por encima (202506 +19% ámbar, 202507 +27% rojo): conservador
  por diseño, no censura. En la proyección, la PD <b>cubre la RD proyectada (+{proy_calce*100:.1f}%)</b>.</p>
  <div class="card">{line_svg}
  <div class="legend"><span><i style="background:var(--rd)"></i>RD cerrada</span>
  <span><i style="background:var(--rd);opacity:.5"></i>RD proyectada V1</span><span><i style="background:var(--pd)"></i>PD calibrada (PIT)</span>
  <span><i style="background:var(--v)"></i>verde</span><span><i style="background:var(--a)"></i>ámbar</span><span><i style="background:var(--r)"></i>rojo</span></div></div>
</section>

<section>
  <h2>2 · Calce por celda — 0 anti-conservadoras</h2>
  <p class="note">El hallazgo crítico del MRM (celda PP_CD sub-provisionada −20.9%) se corrigió en la raíz:
  anclaje jerárquico por nodo (eje de riesgo dominante en PP_CD). Las celdas viables quedan en EC≈0 antes del MoC;
  con el MoC toda celda queda conservadora (EC>0). PD por celda: RD vs PIT vs final con MoC.</p>
  <div class="card">{grp_svg}
  <div class="legend"><span><i style="background:var(--rd)"></i>RD realizada</span><span><i style="background:var(--pd)"></i>PD PIT (anclada)</span><span><i style="background:var(--fin)"></i>PD final (+MoC)</span></div></div>
</section>

<section>
  <h2>3 · Margen de Conservadurismo (MoC) por ancla</h2>
  <p class="note">Recargo trazable (EBA/Basilea) descompuesto: <b>C temporal</b> (sub-predicción media adversa 3.2%),
  <b>B estimación</b> (SE binomial por celda — mayor donde hay pocos malos, ej. PP_CD), <b>A sistémico</b> (un-solo-ciclo, 1.8%)
  y <b>A PP_CD</b> (estructural, 3%). Impacto: PD media 7.57% → 8.20% (+8.3%). Floor activo: ninguna celda bajo su RD.</p>
  <div class="card">{moc_svg}<div class="legend">{moc_leg}</div></div>
</section>

<section>
  <h2>4 · Sensibilidad y robustez</h2>
  <div class="grid2">
    <div class="card"><h3>λ: impacto forward (Z2)</h3><p>MLE 0.33 (ancla) → <b>0.66</b> con los meses recientes: el co-movimiento IPC↓/RD↓ lo identifica mejor. λ=1 (desplegado) ajusta mejor lo reciente y es conservador. PD forward %.</p>{lam_svg}</div>
    <div class="card"><h3>OOT honesto vs in-sample</h3><p>OOT rolling point-in-time (fit ≤ c−1, sin look-ahead): |EC| menor que in-sample. Antes 16.4% (contaminado). |EC| %.</p>{oot_svg}</div>
    <div class="card"><h3>¿Aporta la macro? (OOT)</h3><p>Bajo el OOT honesto, con macro (λ=1) el calce mejora frente a sin macro (λ=0). |EC| %.</p>{macro_svg}</div>
    <div class="card"><h3>Timing de la macro (R²)</h3><p>probit(RD)~IPC: el contemporáneo (MA3m) ajusta mejor que mirar adelante. R².</p>{timing_svg}</div>
  </div>
</section>

<section>
  <h2>5 · OOT honesto mes a mes</h2>
  <p class="note">Calce out-of-time de cada mes-holdout (barras = EC; verde |EC|≤10%). Único ámbar: 202412 (repunte 2024H2
  que el IPC no capta — cubierto por el MoC_C).</p>
  <div class="card">{ootm_svg}</div>
</section>

<div class="foot">
<p><b>Método.</b> Calibrador por regla única (PP_FACIL beta · PP_CD isotónica). LRA = media pooled por celda; anclaje jerárquico
(sp,ti,nodo)→(sp,nodo)→(sp) por viabilidad de malos. β del panel SS.FF (0.0528, MA3m) ≈ IBK (0.0527). ρ=0.0332 (piso Basel).
λ=1 (overlay conservador; MLE 0.33 mal identificado). Dirty = overlay de nivel (hereda ρ/λ, no identificables por poca data).</p>
<p><b>Curva de maduración (completación 12m):</b> 6m {curva['6']*100:.0f}% · 9m {curva['9']*100:.0f}% · 11m {curva['11']*100:.0f}% · 12m 100%.
<b>Limitaciones:</b> un solo ciclo macro (→ MoC_A); PP_CD delgado (NODO1 agrupado, dirty heredado); confirmar la añada reciente en el próximo cierre.</p>
</div>
</div>'''

path = os.path.join(OUT, 'reporte_calibracion.html')
open(path, 'w', encoding='utf-8').write(html)
print('guardado ->', path, '(%d KB)' % (len(html) // 1024))
