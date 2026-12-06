# -*- coding: utf-8 -*-
"""Grafico del factor macro ft (observado + proyectado) con el cap, y 202608 marcado."""
import os, json, numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TCNB = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data'
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))['globales']
BETA, MU, CAPHI, CAPLO = co['beta_panel'], co['mu_ipc'], co['cap_hi'], co['cap_lo']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
o = ipc[ipc.fuente == 'observado'][['codmes', 'infl']]
pj = ipc.dropna(subset=['infl_BASE']); pj = pj[pj.codmes > o.codmes.max()][['codmes', 'infl_BASE']].rename(columns={'infl_BASE': 'infl'})
full = pd.concat([o, pj]).drop_duplicates('codmes').sort_values('codmes').set_index('codmes')
ma3 = full['infl'].rolling(3, min_periods=1).mean()
OBS_MAX = o.codmes.max()
THR = MU + CAPHI / BETA   # umbral de IPC MA3 donde el cap deja de aplicar

months = [c for c in ma3.index if '202401' <= c <= '202912']
rows = []
for c in months:
    fr = BETA * (ma3[c] - MU)
    rows.append(dict(codmes=c, ipc=float(ma3[c]), ft=float(ftm.get(c, np.nan)), ft_raw=float(fr), obs=(c <= OBS_MAX)))
D = pd.DataFrame(rows)
print('THR IPC cap-release = %.3f%%  | 202608: ipc_ma3=%.3f%% ft=%.5f' % (THR, D[D.codmes=='202608'].ipc.iloc[0], D[D.codmes=='202608'].ft.iloc[0]))
N = len(D); i608 = D.index[D.codmes == '202608'][0]; iobs = D.index[D.codmes == OBS_MAX][0]

def sx(i, x0, x1): return x0 + i / (N - 1) * (x1 - x0)
def mk_panel(key, y, lo, hi, ticks, cap=None, capL=None, mu=None, thr=None, unit='', mark=None):
    W, H, ML, MR, MT, MB = 960, 250, 52, 16, 16, 34
    x0, x1, y0, y1 = ML, W - MR, MT, H - MB
    def sy(v): return y1 - (v - lo) / (hi - lo) * (y1 - y0)
    def xi(i): return sx(i, x0, x1)
    g = ''.join(f'<line x1="{x0}" y1="{sy(t):.1f}" x2="{x1}" y2="{sy(t):.1f}" class="grid"/><text x="{x0-7}" y="{sy(t)+3:.1f}" class="yt">{t:g}{unit}</text>' for t in ticks)
    band = f'<rect x="{xi(iobs):.1f}" y="{y0}" width="{x1-xi(iobs):.1f}" height="{y1-y0}" class="fwd"/>'
    xt = ''
    for i, c in enumerate(D.codmes):
        if c[4:] in ('01', '07') or i == N - 1:
            xt += f'<line x1="{xi(i):.1f}" y1="{y1}" x2="{xi(i):.1f}" y2="{y1+3}" class="grid"/><text x="{xi(i):.1f}" y="{y1+16}" class="xt">{c[:4]}·{c[4:]}</text>'
    ann = ''
    if cap is not None:
        ann += f'<line x1="{x0}" y1="{sy(cap):.1f}" x2="{x1}" y2="{sy(cap):.1f}" class="cap"/><text x="{x1-3}" y="{sy(cap)-5:.1f}" class="capl" text-anchor="end">cap P95 = {cap:.4f}</text>'
    if capL is not None:
        ann += f'<line x1="{x0}" y1="{sy(capL):.1f}" x2="{x1}" y2="{sy(capL):.1f}" class="cap"/>'
    if mu is not None:
        ann += f'<line x1="{x0}" y1="{sy(mu):.1f}" x2="{x1}" y2="{sy(mu):.1f}" class="mu"/><text x="{x1-3}" y="{sy(mu)-5:.1f}" class="mul" text-anchor="end">μ = {mu:.2f}%</text>'
    if thr is not None:
        ann += f'<line x1="{x0}" y1="{sy(thr):.1f}" x2="{x1}" y2="{sy(thr):.1f}" class="thr"/><text x="{x0+4}" y="{sy(thr)-5:.1f}" class="thrl">libera cap = {thr:.2f}%</text>'
    obs = D[D.obs]; prj = D[~D.obs]
    po = ' '.join(f'{xi(i):.1f},{sy(v):.1f}' for i, v in zip(obs.index, obs[key]))
    # conectar obs->proy
    link_i = [iobs, iobs + 1] if iobs + 1 < N else []
    lk = f'<polyline points="{xi(link_i[0]):.1f},{sy(D[key][link_i[0]]):.1f} {xi(link_i[1]):.1f},{sy(D[key][link_i[1]]):.1f}" class="ln proj"/>' if link_i else ''
    pp = ' '.join(f'{xi(i):.1f},{sy(v):.1f}' for i, v in zip(prj.index, prj[key]))
    lines = f'<polyline points="{po}" class="ln obs"/>{lk}<polyline points="{pp}" class="ln proj"/>'
    raw = ''
    if key == 'ft':
        rr = ' '.join(f'{xi(i):.1f},{sy(v):.1f}' for i, v in zip(D.index, D.ft_raw))
        raw = f'<polyline points="{rr}" class="ln raw"/>'
    dot = ''
    if mark is not None:
        v = D[key][i608]
        dot = (f'<line x1="{xi(i608):.1f}" y1="{y0}" x2="{xi(i608):.1f}" y2="{y1}" class="markv"/>'
               f'<circle cx="{xi(i608):.1f}" cy="{sy(v):.1f}" r="4.5" class="markd"/>'
               f'<text x="{xi(i608)+7:.1f}" y="{sy(v)-6:.1f}" class="markt">202608 · {v:{mark}}</text>')
    return f'<svg viewBox="0 0 {W} {H}" class="chart">{band}{g}{xt}{ann}{raw}{lines}{dot}</svg>'

pA = mk_panel('ipc', D.ipc, 1.0, 5.2, [1, 2, 3, 4, 5], mu=MU, unit='%', mark='.2f')
pB = mk_panel('ft', D.ft, -0.06, 0.35, [0, 0.1, 0.2, CAPHI], cap=CAPHI, mark='.5f')
ft608 = D.ft[i608]; ipc608 = D.ipc[i608]
html = f'''<title>Factor macro · PP VC</title>
<style>
:root{{--paper:#FBFAF7;--panel:#fff;--ink:#191C20;--mut:#5C626B;--acc:#0F6E6A;--grid:#E8E4DC;--fwd:#F3EFE7;--cap:#B4453C;--mu:#C77D2E;--thr:#8a8f98;--raw:#9db7b5;}}
@media(prefers-color-scheme:dark){{:root:not([data-theme=light]){{--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--acc:#4FC7C0;--grid:#2A3037;--fwd:#1E2329;--cap:#E2695D;--mu:#E0A153;--thr:#727880;--raw:#3f5b59;}}}}
:root[data-theme=dark]{{--paper:#131619;--panel:#1A1E22;--ink:#E7E9EC;--mut:#98A0A8;--acc:#4FC7C0;--grid:#2A3037;--fwd:#1E2329;--cap:#E2695D;--mu:#E0A153;--thr:#727880;--raw:#3f5b59;}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font-family:'IBM Plex Sans',system-ui,sans-serif;line-height:1.5}}
.wrap{{max-width:1020px;margin:0 auto;padding:34px 24px 54px}}
h1{{font-family:'Spectral',Georgia,serif;font-weight:600;font-size:27px;margin:0 0 3px;letter-spacing:-.01em}}
.sub{{color:var(--mut);font-size:14.5px;margin:0 0 22px}}
.tag{{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--acc);font-weight:600;margin-bottom:9px}}
.big{{background:var(--panel);border:1px solid var(--grid);border-left:3px solid var(--acc);border-radius:10px;padding:15px 18px;margin:0 0 22px;display:flex;gap:26px;align-items:baseline;flex-wrap:wrap}}
.big .v{{font-family:'IBM Plex Mono',monospace;font-size:30px;font-weight:600;color:var(--acc)}}
.big .l{{font-size:13.5px;color:var(--mut)}}.big b{{color:var(--ink)}}
.card{{background:var(--panel);border:1px solid var(--grid);border-radius:12px;padding:16px 18px 8px;margin-bottom:18px}}
.card h2{{font-family:'Spectral',serif;font-size:16.5px;font-weight:600;margin:0 0 2px}}
.card .cap{{color:var(--mut);font-size:12.5px;margin:0 0 8px}}
.chart{{width:100%;height:auto;overflow:visible}}
.grid{{stroke:var(--grid);stroke-width:1}}.yt,.xt{{fill:var(--mut);font-size:10.5px;font-family:'IBM Plex Mono',monospace}}.yt{{text-anchor:end}}.xt{{text-anchor:middle}}
.fwd{{fill:var(--fwd)}}
.ln{{fill:none;stroke-width:2.2}}.ln.obs{{stroke:var(--acc)}}.ln.proj{{stroke:var(--acc);stroke-dasharray:5 4;opacity:.8}}.ln.raw{{stroke:var(--raw);stroke-width:1.4;stroke-dasharray:2 3}}
.cap{{stroke:var(--cap);stroke-width:1.3;stroke-dasharray:5 3}}.capl{{fill:var(--cap);font-size:10.5px;font-family:'IBM Plex Mono',monospace}}
.mu{{stroke:var(--mu);stroke-width:1.2;stroke-dasharray:4 3}}.mul{{fill:var(--mu);font-size:10.5px;font-family:'IBM Plex Mono',monospace}}
.thr{{stroke:var(--thr);stroke-width:1;stroke-dasharray:2 3}}.thrl{{fill:var(--thr);font-size:10px;font-family:'IBM Plex Mono',monospace}}
.markv{{stroke:var(--ink);stroke-width:1;stroke-dasharray:2 2;opacity:.5}}.markd{{fill:var(--ink)}}.markt{{fill:var(--ink);font-size:11px;font-weight:600;font-family:'IBM Plex Mono',monospace}}
.leg{{display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:var(--mut);margin-top:6px}}
.leg span{{display:inline-flex;align-items:center;gap:6px}}.sw{{width:15px;height:3px;border-radius:2px;display:inline-block}}
.note{{font-size:13px;color:var(--mut);margin-top:6px}}.note b{{color:var(--ink)}}
</style>
<div class="wrap">
<div class="tag">PP VC · factor macro (IPC contemporáneo, MA3)</div>
<h1>¿Qué macro toma 202608?</h1>
<p class="sub">Un solo factor (IPC). <code>ft = β·(IPC_MA3 − μ)</code>, capeada en [{CAPLO:.3f}, {CAPHI:.3f}] (P05/P95 de la historia 201901+).</p>
<div class="big"><div><div class="v">ft = {ft608:.5f}</div><div class="l">valor macro para <b>202608</b> (IPC MA3 ≈ {ipc608:.2f}%, proyección BASE)</div></div>
<div><div class="l"><b>NO topada</b> — el cap ({CAPHI:.3f}) equivale a IPC {THR:.1f}%, muy por encima del ~4% actual. El ft usa la señal real de inflación.</div></div></div>

<div class="card">
<h2>IPC var 12m (media móvil 3m) — el insumo</h2>
<p class="cap">Observado (sólido) → proyectado BASE (guiones). La zona sombreada es forward.</p>
{pA}
<div class="leg"><span><span class="sw" style="background:var(--acc)"></span>IPC MA3 observado</span><span>- - proyectado BASE</span><span><span class="sw" style="background:var(--mu)"></span>μ (centro fit) 2,42%</span><span>cap del ft ≈ IPC {THR:.1f}% (fuera de escala)</span></div>
</div>

<div class="card">
<h2>Factor macro ft — lo que entra a la PD</h2>
<p class="cap">ft observado (sólido) → proyectado (guiones). El cap {CAPHI:.3f} está muy por encima → NO clipea el rango actual.</p>
{pB}
<div class="leg"><span><span class="sw" style="background:var(--acc)"></span>ft usado (obs)</span><span>- - ft usado (proy)</span><span><span class="sw" style="background:var(--cap)"></span>cap 0,324 (= IPC 8,56%)</span></div>
</div>

<div class="note"><b>Lectura:</b> con el cap correcto (P05/P95 de la historia larga 201901+ = <b>[{CAPLO:.3f}, {CAPHI:.3f}]</b>, ≈ IPC 8,56%), la <code>ft</code> se mueve libre con la inflación — <b>el FEN de ~4% NO se clipea</b>. Para <b>202608</b> la macro toma <b>ft = {ft608:.5f}</b> (IPC MA3 ≈ 4,1%), sea por IPC observado (INEI publica agosto ~1-sep) o por la senda proyectada. Solo se toparía si la inflación superara 8,56% (FEN extremo). El tramo forward (sombreado) recién se usa cuando entren cohortes 202608+.</div>
</div>'''
out = os.path.join(ROOT, 'outputs/macro_ft.html'); open(out, 'w', encoding='utf-8').write(html)
print('written', out, len(html))
