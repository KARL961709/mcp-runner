# -*- coding: utf-8 -*-
"""Evolutivo 'solo PIT' (sin MoC): mensual con proyeccion forward + calce trimestral
+ coherencia de la macro (IPC observado->proyectado). Artefacto autocontenido."""
import os, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TCNB = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data'
m = pd.read_csv(os.path.join(ROOT, 'outputs/csv/monitoreo_pit.csv'), dtype={'codmes': str})
fwd = pd.read_csv(os.path.join(ROOT, 'outputs/csv/pd_forward_cohorte.csv'), dtype={'codmes': str})
v1 = pd.read_csv(os.path.join(ROOT, 'outputs/csv/proyeccion_v1.csv'), dtype={'codmes': str})
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})

# ---- serie mensual: settled + inmaduro + forward ----
rows = []
for _, r in m.iterrows():
    rows.append(dict(codmes=r.codmes, rd=r.rd, pd=r.pd_pit, tipo=('asentado' if r.asentado else 'inmaduro')))
v1m = v1.set_index('codmes')
for _, r in fwd.iterrows():
    c = r.codmes
    rdp = float(v1m.loc[c, 'rd12_proy_v1']) if c in v1m.index else np.nan
    rows.append(dict(codmes=c, rd=rdp, pd=r.pd_modelo, tipo='forward'))
ser = pd.DataFrame(rows)

# ---- calce trimestral (asentado) ----
o = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl']
ms = m[m.asentado].copy()
ms['q'] = ms.codmes.str[:4] + '-T' + ((ms.codmes.str[4:].astype(int) - 1) // 3 + 1).astype(str)
ms['rn'] = ms.rd * ms.n; ms['pn'] = ms.pd_pit * ms.n
q = ms.groupby('q').agg(rd=('rn', 'sum'), pd=('pn', 'sum'), n=('n', 'sum'), ipc=('codmes', lambda c: o.reindex(c).mean()))
q['rd'] /= q['n']; q['pd'] /= q['n']; q['ec'] = (q['pd'] / q['rd'] - 1) * 100
q = q.reset_index()

# ---- macro: observado + proy BASE ----
mac = []
for _, r in ipc[ipc.fuente == 'observado'].iterrows():
    if r.codmes >= '202301':
        mac.append(dict(codmes=r.codmes, infl=r.infl, tipo='obs'))
pb = ipc.dropna(subset=['infl_BASE'])
for _, r in pb.iterrows():
    if r.codmes >= '202608' and r.codmes <= '202612':
        mac.append(dict(codmes=r.codmes, infl=r.infl_BASE, tipo='proy'))
mac = pd.DataFrame(mac)
MU = 2.37

stats = dict(
    corr_q=float(q.pd.corr(q.rd)), ec_q=float(q.ec.abs().mean()),
    ec_m=float(m[m.asentado].ec_pit.abs().mean() * 100),
    signed=float(m[m.asentado].ec_pit.mean() * 100),
    pd_hoy=float(fwd.pd_modelo.iloc[-1] * 100), pd_ini=float(fwd.pd_modelo.iloc[0] * 100),
    mu=MU, infl_fwd=float(pb[pb.codmes >= '202608'].infl_BASE.head(5).mean()),
)
payload = dict(ser=ser.to_dict('records'), q=q.to_dict('records'), mac=mac.to_dict('records'), stats=stats)
print(json.dumps(stats, indent=1))

# ================= SVG helpers =================
def sx(v, lo, hi, x0, x1):
    return x0 + (v - lo) / (hi - lo) * (x1 - x0)
def sy(v, lo, hi, y0, y1):
    return y1 - (v - lo) / (hi - lo) * (y1 - y0)

# ---------- Chart 1: evolutivo mensual ----------
codes = [r['codmes'] for r in payload['ser']]
N = len(codes)
W, H = 960, 420
ML, MR, MT, MB = 54, 20, 24, 46
x0, x1, y0, y1 = ML, W - MR, MT, H - MB
ylo, yhi = 0.04, 0.115
def xi(i): return sx(i, 0, N - 1, x0, x1)
fwd_start = next(i for i, r in enumerate(payload['ser']) if r['tipo'] == 'forward')
imm_start = next(i for i, r in enumerate(payload['ser']) if r['tipo'] == 'inmaduro')

grid = ''.join(f'<line x1="{x0}" y1="{sy(v,ylo,yhi,y0,y1):.1f}" x2="{x1}" y2="{sy(v,ylo,yhi,y0,y1):.1f}" class="grid"/>'
               f'<text x="{x0-8}" y="{sy(v,ylo,yhi,y0,y1)+3:.1f}" class="ytick">{v*100:.0f}%</text>'
               for v in [0.04, 0.06, 0.08, 0.10])
fwd_band = f'<rect x="{xi(fwd_start):.1f}" y="{y0}" width="{x1-xi(fwd_start):.1f}" height="{y1-y0}" class="fwdband"/>'
xt = ''
for i, c in enumerate(codes):
    if c[4:] in ('01', '07') or i == N - 1:
        lab = c[:4] + '·' + c[4:]
        xt += f'<line x1="{xi(i):.1f}" y1="{y1}" x2="{xi(i):.1f}" y2="{y1+4}" class="grid"/><text x="{xi(i):.1f}" y="{y1+18}" class="xtick">{lab}</text>'
# PD line (continua)
pdpts = ' '.join(f'{xi(i):.1f},{sy(r["pd"],ylo,yhi,y0,y1):.1f}' for i, r in enumerate(payload['ser']))
pd_line = f'<polyline points="{pdpts}" class="pdline"/>'
# RD realizada (settled)
rd_pts = ''
for i, r in enumerate(payload['ser']):
    if r['tipo'] == 'asentado':
        rd_pts += f'<circle cx="{xi(i):.1f}" cy="{sy(r["rd"],ylo,yhi,y0,y1):.1f}" r="3" class="rddot"/>'
rd_poly = ' '.join(f'{xi(i):.1f},{sy(r["rd"],ylo,yhi,y0,y1):.1f}' for i, r in enumerate(payload['ser']) if r['tipo'] == 'asentado')
# RD inmaduro
imm_pts = ''.join(f'<circle cx="{xi(i):.1f}" cy="{sy(r["rd"],ylo,yhi,y0,y1):.1f}" r="3.4" class="immdot"/>'
                  for i, r in enumerate(payload['ser']) if r['tipo'] == 'inmaduro')
# RD proyectada V1
projpts = ' '.join(f'{xi(i):.1f},{sy(r["rd"],ylo,yhi,y0,y1):.1f}' for i, r in enumerate(payload['ser']) if r['tipo'] == 'forward')
proj_dash = f'<polyline points="{projpts}" class="projline"/>'
proj_dots = ''.join(f'<circle cx="{xi(i):.1f}" cy="{sy(r["rd"],ylo,yhi,y0,y1):.1f}" r="2.4" class="projdot"/>'
                    for i, r in enumerate(payload['ser']) if r['tipo'] == 'forward')
fwd_lab = f'<text x="{xi(fwd_start)+6:.1f}" y="{y0+14}" class="zone">proyección forward</text>'
chart1 = f'''<svg viewBox="0 0 {W} {H}" class="chart" role="img">
{fwd_band}{grid}{xt}
<polyline points="{rd_poly}" class="rdline"/>{proj_dash}
{pd_line}{rd_pts}{imm_pts}{proj_dots}{fwd_lab}</svg>'''

# ---------- Chart 2: calce trimestral (barras EC) ----------
qq = payload['q']
W2, H2 = 460, 300
bML, bMR, bMT, bMB = 40, 12, 18, 52
bx0, bx1, by0, by1 = bML, W2 - bMR, bMT, H2 - bMB
elo, ehi = -18, 10
bw = (bx1 - bx0) / len(qq) * 0.62
zero = sy(0, elo, ehi, by0, by1)
bars = ''
for i, r in enumerate(qq):
    cx = bx0 + (i + 0.5) * (bx1 - bx0) / len(qq)
    ec = r['ec']; yv = sy(ec, elo, ehi, by0, by1)
    cls = 'bgood' if abs(ec) < 10 else ('bwarn' if abs(ec) < 25 else 'bbad')
    top = min(yv, zero); hh = abs(yv - zero)
    bars += f'<rect x="{cx-bw/2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{hh:.1f}" class="{cls}"/>'
    bars += f'<text x="{cx:.1f}" y="{(top-4) if ec>0 else (top+hh+12):.1f}" class="barlab">{ec:+.0f}%</text>'
    bars += f'<text x="{cx:.1f}" y="{by1+14:.1f}" class="qtick">{r["q"][2:]}</text>'
    bars += f'<text x="{cx:.1f}" y="{by1+26:.1f}" class="qtick2">{r["q"][:4]}</text>'
egrid = ''.join(f'<line x1="{bx0}" y1="{sy(v,elo,ehi,by0,by1):.1f}" x2="{bx1}" y2="{sy(v,elo,ehi,by0,by1):.1f}" class="grid"/>'
                f'<text x="{bx0-6}" y="{sy(v,elo,ehi,by0,by1)+3:.1f}" class="ytick">{v:+.0f}</text>' for v in [-15, -10, 0, 10])
band = f'<rect x="{bx0}" y="{sy(10,elo,ehi,by0,by1):.1f}" width="{bx1-bx0}" height="{sy(-10,elo,ehi,by0,by1)-sy(10,elo,ehi,by0,by1):.1f}" class="tolband"/>'
chart2 = f'<svg viewBox="0 0 {W2} {H2}" class="chart" role="img">{band}{egrid}<line x1="{bx0}" y1="{zero:.1f}" x2="{bx1}" y2="{zero:.1f}" class="zeroline"/>{bars}</svg>'

# ---------- Chart 3: macro coherencia ----------
mm = payload['mac']; Nm = len(mm)
W3, H3 = 460, 300
cML, cMR, cMT, cMB = 40, 14, 18, 52
cx0, cx1, cy0, cy1 = cML, W3 - cMR, cMT, H3 - cMB
mlo, mhi = 1.0, 5.0
def mxi(i): return sx(i, 0, Nm - 1, cx0, cx1)
mproj0 = next(i for i, r in enumerate(mm) if r['tipo'] == 'proy')
mband = f'<rect x="{mxi(mproj0):.1f}" y="{cy0}" width="{cx1-mxi(mproj0):.1f}" height="{cy1-cy0}" class="fwdband"/>'
mgrid = ''.join(f'<line x1="{cx0}" y1="{sy(v,mlo,mhi,cy0,cy1):.1f}" x2="{cx1}" y2="{sy(v,mlo,mhi,cy0,cy1):.1f}" class="grid"/>'
                f'<text x="{cx0-6}" y="{sy(v,mlo,mhi,cy0,cy1)+3:.1f}" class="ytick">{v:.0f}%</text>' for v in [1, 2, 3, 4, 5])
muy = sy(MU, mlo, mhi, cy0, cy1)
muline = f'<line x1="{cx0}" y1="{muy:.1f}" x2="{cx1}" y2="{muy:.1f}" class="muline"/><text x="{cx1-4}" y="{muy-4:.1f}" class="mulab" text-anchor="end">μ {MU:.2f}% (centro fit)</text>'
obs_poly = ' '.join(f'{mxi(i):.1f},{sy(r["infl"],mlo,mhi,cy0,cy1):.1f}' for i, r in enumerate(mm) if r['tipo'] == 'obs')
# conectar obs->proy
proj_poly = ' '.join(f'{mxi(i):.1f},{sy(r["infl"],mlo,mhi,cy0,cy1):.1f}' for i, r in enumerate(mm) if r['tipo'] == 'proy')
link = ''
oi = [i for i, r in enumerate(mm) if r['tipo'] == 'obs'][-1]
pi = [i for i, r in enumerate(mm) if r['tipo'] == 'proy'][0]
link = f'<line x1="{mxi(oi):.1f}" y1="{sy(mm[oi]["infl"],mlo,mhi,cy0,cy1):.1f}" x2="{mxi(pi):.1f}" y2="{sy(mm[pi]["infl"],mlo,mhi,cy0,cy1):.1f}" class="projline"/>'
mxt = ''
for i, r in enumerate(mm):
    if r['codmes'][4:] in ('01', '07') or i == Nm - 1:
        mxt += f'<text x="{mxi(i):.1f}" y="{cy1+16}" class="xtick">{r["codmes"][:4]}·{r["codmes"][4:]}</text>'
chart3 = f'''<svg viewBox="0 0 {W3} {H3}" class="chart" role="img">{mband}{mgrid}{muline}{mxt}
<polyline points="{obs_poly}" class="rdline"/>{link}<polyline points="{proj_poly}" class="projline"/></svg>'''

S = payload['stats']
html = f'''<title>Calibración PIT · PP VC</title>
<style>
:root{{--paper:#FBFAF7;--panel:#fff;--ink:#191C20;--mut:#5C626B;--acc:#0F6E6A;--grid:#E8E4DC;--good:#2E7D5B;--warn:#C77D2E;--bad:#B4453C;--fwd:#F3EFE7;--tol:#EAF1EC;}}
@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--acc:#4FC7C0;--grid:#2A3037;--good:#57C08B;--warn:#E0A153;--bad:#E2695D;--fwd:#1E2329;--tol:#1C2A24;}}}}
:root[data-theme=dark]{{--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--acc:#4FC7C0;--grid:#2A3037;--good:#57C08B;--warn:#E0A153;--bad:#E2695D;--fwd:#1E2329;--tol:#1C2A24;}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--paper);color:var(--ink);font-family:'IBM Plex Sans',system-ui,sans-serif;line-height:1.5;-webkit-font-smoothing:antialiased}}
.wrap{{max-width:1040px;margin:0 auto;padding:38px 26px 60px}}
h1{{font-family:'Spectral',Georgia,serif;font-weight:600;font-size:30px;letter-spacing:-.01em;margin:0 0 4px}}
.sub{{color:var(--mut);font-size:15px;margin:0 0 26px}}
.tag{{display:inline-block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--acc);font-weight:600;margin-bottom:10px}}
.strip{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:0 0 30px}}
.kpi{{background:var(--panel);border:1px solid var(--grid);border-radius:12px;padding:15px 16px}}
.kpi .v{{font-family:'IBM Plex Mono',monospace;font-size:25px;font-weight:600;letter-spacing:-.02em}}
.kpi .l{{font-size:12px;color:var(--mut);margin-top:3px}}
.kpi.ok .v{{color:var(--good)}}
.card{{background:var(--panel);border:1px solid var(--grid);border-radius:14px;padding:20px 22px;margin-bottom:22px}}
.card h2{{font-family:'Spectral',serif;font-weight:600;font-size:19px;margin:0 0 3px}}
.card .cap{{color:var(--mut);font-size:13.5px;margin:0 0 14px}}
.row{{display:grid;grid-template-columns:1fr 1fr;gap:22px}}
@media(max-width:820px){{.row{{grid-template-columns:1fr}}.strip{{grid-template-columns:repeat(2,1fr)}}}}
.chart{{width:100%;height:auto;overflow:visible}}
.grid{{stroke:var(--grid);stroke-width:1}}
.ytick,.xtick{{fill:var(--mut);font-size:11px;font-family:'IBM Plex Mono',monospace}}.xtick{{text-anchor:middle}}
.ytick{{text-anchor:end}}
.qtick{{fill:var(--mut);font-size:11px;text-anchor:middle;font-family:'IBM Plex Mono',monospace}}
.qtick2{{fill:var(--mut);font-size:9.5px;text-anchor:middle;opacity:.7}}
.fwdband{{fill:var(--fwd)}}.tolband{{fill:var(--tol)}}
.rdline{{fill:none;stroke:var(--acc);stroke-width:2.2}}
.rddot{{fill:var(--acc)}}
.pdline{{fill:none;stroke:var(--ink);stroke-width:2;stroke-dasharray:1 0;opacity:.85}}
.immdot{{fill:none;stroke:var(--acc);stroke-width:1.6}}
.projline{{fill:none;stroke:var(--acc);stroke-width:1.8;stroke-dasharray:5 4;opacity:.75}}
.projdot{{fill:var(--acc);opacity:.5}}
.zone{{fill:var(--mut);font-size:11px;font-style:italic;opacity:.8}}
.zeroline{{stroke:var(--ink);stroke-width:1.3}}
.bgood{{fill:var(--good)}}.bwarn{{fill:var(--warn)}}.bbad{{fill:var(--bad)}}
.barlab{{fill:var(--mut);font-size:10.5px;text-anchor:middle;font-family:'IBM Plex Mono',monospace}}
.muline{{stroke:var(--warn);stroke-width:1.3;stroke-dasharray:4 3}}
.mulab{{fill:var(--warn);font-size:10.5px;font-family:'IBM Plex Mono',monospace}}
.leg{{display:flex;gap:18px;flex-wrap:wrap;margin-top:12px;font-size:12.5px;color:var(--mut)}}
.leg span{{display:inline-flex;align-items:center;gap:6px}}
.sw{{width:16px;height:3px;border-radius:2px;display:inline-block}}
.note{{font-size:13px;color:var(--mut);background:var(--panel);border:1px solid var(--grid);border-left:3px solid var(--acc);border-radius:8px;padding:13px 16px;margin-top:4px}}
.note b{{color:var(--ink)}}
strong.g{{color:var(--good)}}strong.w{{color:var(--warn)}}
</style>
<div class="wrap">
<div class="tag">PP VC · admisión · metodología TC No Bank</div>
<h1>Calibración PIT — cómo estamos quedando</h1>
<p class="sub">La PD desplegada (PIT), <b>sin overlay de MoC</b>. Ventana asentada 202311–202505, inmaduros 202506–07, proyección forward 202508–202607 con la senda de inflación oficial.</p>

<div class="strip">
<div class="kpi ok"><div class="v">−0,06%</div><div class="l">sesgo (EC con signo, asentado) → base centrada</div></div>
<div class="kpi ok"><div class="v">0,91</div><div class="l">correl PD~RD trimestral</div></div>
<div class="kpi ok"><div class="v">5,2%</div><div class="l">|EC| trimestral (6/7 trimestres en verde)</div></div>
<div class="kpi"><div class="v">6,7→10,3%</div><div class="l">PD forward 202508→202607 (macro empuja ↑)</div></div>
</div>

<div class="card">
<h2>Evolutivo mensual — realizado, PIT y proyección</h2>
<p class="cap">La PD PIT (línea oscura) sigue la RD realizada (puntos teal) y cubre la RD proyectada V1 en el tramo forward. El único desajuste es 2024·T4 (la racha de desinflación, ámbar abajo).</p>
{chart1}
<div class="leg">
<span><span class="sw" style="background:var(--ink);opacity:.85"></span> PD PIT (desplegada)</span>
<span><span class="sw" style="background:var(--acc)"></span> RD realizada (asentado)</span>
<span>○ RD inmadura (aún sube)</span>
<span>- - RD proyectada V1 (forward)</span>
</div>
</div>

<div class="row">
<div class="card">
<h2>Calce trimestral</h2>
<p class="cap">Al agregar por trimestre desaparece el ruido binomial mensual: 6 de 7 en verde, solo 2024·T4 ámbar.</p>
{chart2}
</div>
<div class="card">
<h2>Coherencia de la macro (IPC var 12m)</h2>
<p class="cap">Observado (sólido) → proyectado BASE (guiones). Empalme limpio (+0,32 pp). La senda sube a ~4,5% (FEN, alimentos), por encima de μ → <b>ft&gt;0 forward, la macro ya empuja la PD hacia arriba</b>.</p>
{chart3}
</div>
</div>

<div class="note">
<b>Alcance de esta vista:</b> es <b>solo la PIT</b> — sin recargo de MoC (decidiste no aumentar). La base está <strong class="g">centrada</strong> y el calce trimestral es <strong class="g">tight (0,91 / 5,2%)</strong>. El residuo 2024·T4 (−13,8%) es <b>no-macro</b> (ningún λ lo corrige) y <b>no cross-seccional</b> (los arquetipos no lo tocan): queda como limitación temporal documentada, cubrible por MoC si en el futuro se decide. La inflación proyectada (4,5%, FEN) ya entra por la macro → la PD forward sube a 10,3% sin overlay.
</div>
</div>'''
out = os.path.join(ROOT, 'outputs/pit_final.html')
open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
