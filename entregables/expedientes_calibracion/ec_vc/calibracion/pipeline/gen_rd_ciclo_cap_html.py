# -*- coding: utf-8 -*-
"""ft CAPEADO vs SIN CAPEAR (ft_raw = beta*(ma3-mu)). Muestra cuanto recorta el cap en los extremos
(2022-23 inflacion alta, 2025 baja). RD historica de fondo. Observado solido / proyeccion dashed."""
import os, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
g = json.load(open(os.path.join(ROOT, 'outputs/json/macro_rho.json'))); beta, mu, CLO, CHI = g['beta_panel'], g['mu'], g['cap_lo'], g['cap_hi']
rd = pd.read_csv(os.path.join(ROOT, 'outputs/csv/rd_ibk_serie.csv'), dtype={'codmes': str})
mac = pd.read_csv(os.path.join(ROOT, '../../TCNOBANK/ENTREGA_TCNB/Data/macro_tcnb.csv'), dtype={'codmes': str}); mac['infl'] = mac.infl.astype(float)
mac = mac.sort_values('codmes').reset_index(drop=True)
mac['ma3'] = mac.infl.rolling(3, min_periods=1).mean()
mac['ft_raw'] = beta * (mac.ma3 - mu)
mac['ft_cap'] = mac.ft_raw.clip(CLO, CHI)
esc = pd.read_csv(os.path.join(ROOT, 'outputs/csv/_ft_escenarios.csv'), dtype={'codmes': str}).set_index('codmes')
mac = mac.set_index('codmes')
mac['ft_pes'] = mac['ft_cap'] + (esc['PESIMISTA'] - esc['BASE']).reindex(mac.index).fillna(0.0)
mac['ft_opt'] = mac['ft_cap'] + (esc['OPTIMISTA'] - esc['BASE']).reindex(mac.index).fillna(0.0)
mac = mac.reset_index()
FANFROM = '202609'
HOY = '202608'; X0, X1 = '202101', '202812'
d = mac[(mac.codmes >= X0) & (mac.codmes <= X1)].reset_index(drop=True)
months = list(d.codmes); n = len(months); idx = {m: i for i, m in enumerate(months)}
rawmax = d.ft_raw.max(); rawmin = d.ft_raw.min()
W, H, PL, PR, PT, PB = 960, 400, 52, 60, 42, 34; RDMX, FTLO, FTHI = 0.22, -0.10, 0.20
mx = lambda i: PL + (W - PL - PR) * i / (n - 1)
myR = lambda v: PT + (H - PT - PB) * (1 - v / RDMX)
myF = lambda v: PT + (H - PT - PB) * (1 - (v - FTLO) / (FTHI - FTLO))
HX = idx[HOY]
gy = ''.join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef2f7"/><text x="%d" y="%.1f" class="axl">%d%%</text>' % (PL, myR(v), W - PR, myR(v), PL - 8, myR(v) + 3, v * 100) for v in [0.05, 0.10, 0.15, 0.20])
gyr = ''.join('<text x="%d" y="%.1f" class="axr">%+.2f</text>' % (W - PR + 8, myF(v) + 3, v) for v in [-0.05, 0.0, 0.05, 0.10, 0.15])
xl = ''.join('<text x="%.1f" y="%d" class="axl" text-anchor="middle">%s</text>' % (mx(i), H - 8, months[i][2:4] + "'" + months[i][4:6]) for i in range(0, n, 4))
# lineas de cap
capln = ('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#dc2626" stroke-width="1" stroke-dasharray="2 3" opacity="0.6"/><text x="%d" y="%.1f" class="capl">cap +%.3f</text>'
         % (PL, myF(CHI), W - PR, myF(CHI), PL + 4, myF(CHI) - 3, CHI)) + \
        ('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#dc2626" stroke-width="1" stroke-dasharray="2 3" opacity="0.6"/><text x="%d" y="%.1f" class="capl">cap %.3f</text>'
         % (PL, myF(CLO), W - PR, myF(CLO), PL + 4, myF(CLO) + 10, CLO))
# banda del recorte (entre ft_raw y ft_cap, donde difieren)
trim_hi = [(mx(i), myF(d.ft_raw.iloc[i])) for i in range(n)]
trim_lo = [(mx(i), myF(d.ft_cap.iloc[i])) for i in range(n)][::-1]
trim = '<path d="M%s L%s Z" fill="#dc2626" opacity="0.08"/>' % (' L'.join('%.1f,%.1f' % p for p in trim_hi), ' L'.join('%.1f,%.1f' % p for p in trim_lo))
def line(col, colname, dash, wd, lo, hi):
    pts = [(mx(i), myF(d[colname].iloc[i])) for i in range(lo, hi + 1)]
    return '<path d="M%s" fill="none" stroke="%s" stroke-width="%s" %s/>' % (' L'.join('%.1f,%.1f' % p for p in pts), col, wd, ('stroke-dasharray="%s"' % dash if dash else ''))
ft_raw_l = line('#94a3b8', 'ft_raw', '5 3', '1.8', 0, n - 1)
ft_cap_obs = line('#d97706', 'ft_cap', '', '2.6', 0, HX)
ft_cap_fwd = line('#d97706', 'ft_cap', '6 4', '2', HX, n - 1)
CX = idx[FANFROM]
ft_pes = line('#dc2626', 'ft_pes', '4 3', '1.7', CX, n - 1)
ft_opt = line('#16a34a', 'ft_opt', '4 3', '1.7', CX, n - 1)
rdd = rd[(rd.codmes >= X0) & (rd.codmes <= '202507')]
rdpts = [(mx(idx[m]), myR(v)) for m, v in zip(rdd.codmes, rdd.dr) if m in idx]
rd_line = 'M' + ' L'.join('%.1f,%.1f' % p for p in rdpts); rd_dots = ''.join('<circle cx="%.1f" cy="%.1f" r="2.4" fill="#0f766e"/>' % p for p in rdpts)
svg = f'''<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto">{gy}{gyr}{capln}{trim}
<line x1="{mx(HX):.1f}" y1="{PT}" x2="{mx(HX):.1f}" y2="{H-PB}" stroke="#64748b" stroke-dasharray="4 3"/>
<text x="{mx(HX)+4:.1f}" y="{PT+10}" class="mk">hoy &rarr;</text>
<path d="{rd_line}" fill="none" stroke="#0f766e" stroke-width="2.2" opacity="0.85"/>{rd_dots}
{ft_raw_l}{ft_cap_obs}{ft_cap_fwd}{ft_pes}{ft_opt}
<text x="{PL-8}" y="{PT-16}" class="axt">RD 12m (%)</text>
<text x="{W-PR+8}" y="{PT-16}" class="axt" text-anchor="end" style="fill:#d97706">factor ft</text>{xl}</svg>'''
html = f'''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ft capeado vs sin capear</title><style>
:root{{--bg:#f6f7f9;--pnl:#fff;--bd:#e5e7eb;--ink:#0f172a;--mut:#64748b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:1020px;margin:0 auto;padding:26px 20px 50px}}h1{{font-size:20px;margin:0 0 3px}}.sub{{color:var(--mut);margin:0 0 14px;max-width:84ch}}
.panel{{background:var(--pnl);border:1px solid var(--bd);border-radius:12px;padding:16px 18px}}
.axl{{fill:#94a3b8;font-size:10px;font-variant-numeric:tabular-nums}}.axr{{fill:#d97706;font-size:10px;font-variant-numeric:tabular-nums}}
.axt{{fill:#64748b;font-size:10px;font-weight:600}}.mk{{fill:#64748b;font-size:9.5px}}.capl{{fill:#dc2626;font-size:9px;opacity:.8}}
.lg{{display:flex;gap:16px;font-size:12px;color:#334155;margin:10px 2px 0;flex-wrap:wrap}}
.lg i{{display:inline-block;width:18px;height:0;border-top-width:2.6px;border-top-style:solid;vertical-align:middle;margin-right:5px}}
.pt{{font-size:12.5px;color:#475569;margin-top:10px}}.pt b{{color:var(--ink)}}
</style></head><body><div class="wrap">
<h1>EC VC &mdash; factor ft: CAPEADO vs SIN CAPEAR</h1>
<p class="sub">El <b style="color:#d97706">ft capeado</b> (lo que usa el modelo) vs el <b style="color:#94a3b8">ft_raw sin capear</b> = &beta;&middot;(ma3&minus;&mu;) antes del recorte. La <b style="color:#dc2626">zona roja</b> es lo que el cap recorta. Cap = P05/P95 de tiempos normales ([{CLO:.3f}, {CHI:.3f}]).</p>
<div class="panel">{svg}
<div class="lg"><span><i style="border-color:#0f766e"></i>RD 12m (fondo)</span><span><i style="border-color:#d97706"></i>ft CAPEADO (modelo)</span><span><i style="border-color:#94a3b8;border-top-style:dashed"></i>ft SIN CAPEAR (ft_raw)</span><span><i style="border-color:#dc2626;border-top-style:dashed"></i>PESIM</span><span><i style="border-color:#16a34a;border-top-style:dashed"></i>OPTIM</span><span style="color:#dc2626">&#9632; recorte del cap</span></div>
<p class="pt"><b>Qu&eacute; se ve:</b> en <b>2022-23</b> el ft_raw sin capear se dispara hasta <b>+{rawmax:.3f}</b> (inflaci&oacute;n ~8-9%), pero el cap lo frena en <b>+{CHI:.3f}</b> &mdash; ese pico extremo (shock &uacute;nico) no se extrapola. En <b>2025</b> el ft_raw baja a <b>{rawmin:.3f}</b> y el cap lo sostiene en {CLO:.3f}. En el <b>resto</b> (incl. el repunte El Ni&ntilde;o 2026) el ft_raw <b>no toca el cap</b> &rarr; capeado = sin capear. Desde <b>202609</b> el forward abre en <b style="color:#dc2626">PESIMISTA</b>/<b style="color:#16a34a">OPTIMISTA</b> &mdash; ambos <b>muy por debajo del cap</b> (~+0.05), as&iacute; que los escenarios entran completos, sin recorte.</p></div>
</div></body></html>'''
open(os.path.join(ROOT, 'outputs/rd_ciclo_cap_ec.html'), 'w', encoding='utf-8').write(html)
print('-> outputs/rd_ciclo_cap_ec.html | ft_raw max=%.3f min=%.3f | cap [%.3f,%.3f]' % (rawmax, rawmin, CLO, CHI))
