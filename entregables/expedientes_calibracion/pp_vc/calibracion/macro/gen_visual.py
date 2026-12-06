# -*- coding: utf-8 -*-
"""Genera la visualizacion (HTML autocontenido) de por que la macro contemporanea
es superior: RD evolutiva IBK (real vs plana vs macro), co-movimiento con IPC,
marea de entidades y engranaje del mecanismo. Datos embebidos."""
import os
import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit  # noqa: E402

DATA = os.path.join(ROOT, 'data')
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
OUT = os.path.join(ROOT, 'outputs')
COVID = set(f'2020{m:02d}' for m in range(1, 13))

def month_list(ini, fin):
    y, m, out = int(ini[:4]), int(ini[4:]), []
    while True:
        cm = "%d%02d" % (y, m); out.append(cm)
        if cm == fin:
            break
        m += 1
        if m > 12:
            m, y = 1, y + 1
    return out

meses = month_list('201901', '202607')   # hasta el ultimo mes con IPC/ciclo observado
CIERRE = '202507'                          # ultimo mes con target 12m cerrado

# IBK clean RD (maduro, <= CIERRE) desde el parquet
dfp = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
dfp['codmes'] = dfp['codmes'].astype(str)
matp = dfp[dfp['target_12m'].notna()]
rd_ibk = matp[matp['flg_clean'] == 1].groupby('codmes')['target_12m'].mean()

# SS.FF clean junto (<= CIERRE) desde el panel
cl = pd.read_csv(os.path.join(DATA, 'ssff_panel_clean.csv'), dtype={'codmes': str}).set_index('codmes')
ENT5 = ['01', '02', '04', '06', '142']
rd_ssff = sum(cl[f'n_{e}'] * cl[f'rd_{e}'] / 100.0 for e in ENT5) / sum(cl[f'n_{e}'] for e in ENT5)

# IPC observado (hasta 202607)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl']

S = pd.DataFrame(index=meses)
S['rd_ibk'] = rd_ibk.reindex(meses)
S['rd_ssff'] = rd_ssff.reindex(meses)
S['ipc'] = ipc.reindex(meses)
# IPC MA 3m trailing (promedio del trimestre t-2..t): suavizado CONTEMPORANEO, no rezago.
S['ipc_ma3'] = S['ipc'].rolling(3, min_periods=1).mean()

mes_arr = np.array(meses)
nocovid = ~np.isin(mes_arr, list(COVID))
mfit = (mes_arr <= CIERRE) & nocovid & S['rd_ibk'].notna().values & S['ipc_ma3'].notna().values
b = ols_hac(probit(S['rd_ibk'].values[mfit]), S['ipc_ma3'].values[mfit])['beta']
pd_macro = norm.cdf(b[0] + b[1] * S['ipc_ma3'].values)    # se extiende hasta 202607
pd_flat = float(np.nanmean(S['rd_ibk'].values[mfit]))


def col(series, sc=100.0, d=3):
    return [None if pd.isna(v) else round(float(v) * sc, d) for v in series]


data = {
    'meses': meses,
    'rd_ibk': col(S['rd_ibk']),
    'rd_ssff': col(S['rd_ssff']),
    'pd_macro': col(pd_macro),
    'pd_flat': round(pd_flat * 100, 3),
    'ipc': col(S['ipc'], sc=1.0),
    'ent': {e: [None if pd.isna(cl[f'rd_{e}'].get(m, np.nan)) else round(float(cl[f'rd_{e}'].get(m, np.nan)), 3)
                for m in meses] for e in ['01', '02', '06']},
    'covid': [bool(m in COVID) for m in meses],
    'cierre': meses.index(CIERRE),
    'stats': {'err_flat': 350, 'err_macro': 146, 'mejora': 58, 'signo': 100,
              'r2_ciclo': 78, 'beta': round(float(b[1]), 4)},
}
DJ = json.dumps(data, ensure_ascii=False)

HTML = r"""<title>La mora y su termometro</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Spectral:ital,wght@0,400;0,600;1,400&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root{
  --paper:#f6f7f9; --panel:#ffffff; --ink:#161b22; --muted:#5c6672;
  --line:#e4e8ee; --grid:#eef1f5;
  --rd:#1b2430;          /* mora real  */
  --macro:#0f8a7e;       /* PD con macro (sigue) */
  --flat:#a0a9b6;        /* PD plana (falla) */
  --ipc:#c1852b;         /* IPC / termometro */
  --e1:#7aa6c4; --e2:#0f8a7e; --e6:#b0678f;
  --pos:#0f8a7e; --neg:#b23a48;
  --accent:#0f8a7e;
}
:root:not([data-theme="light"]){ }
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --paper:#0e1216; --panel:#151b22; --ink:#e8ecf1; --muted:#96a1af;
    --line:#232c36; --grid:#1b232c;
    --rd:#e8ecf1; --macro:#3fbfae; --flat:#5f6b78; --ipc:#e0a94a;
    --e1:#8fb8d6; --e2:#3fbfae; --e6:#cf83a9;
    --pos:#3fbfae; --neg:#e0687a; --accent:#3fbfae;
  }
}
:root[data-theme="dark"]{
  --paper:#0e1216; --panel:#151b22; --ink:#e8ecf1; --muted:#96a1af;
  --line:#232c36; --grid:#1b232c;
  --rd:#e8ecf1; --macro:#3fbfae; --flat:#5f6b78; --ipc:#e0a94a;
  --e1:#8fb8d6; --e2:#3fbfae; --e6:#cf83a9;
  --pos:#3fbfae; --neg:#e0687a; --accent:#3fbfae;
}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);
  font-family:"IBM Plex Sans",system-ui,sans-serif;line-height:1.55;
  -webkit-font-smoothing:antialiased}
.wrap{max-width:960px;margin:0 auto;padding:56px 24px 80px}
.eyebrow{font-family:"IBM Plex Mono",monospace;font-size:.72rem;letter-spacing:.18em;
  text-transform:uppercase;color:var(--macro);margin:0 0 14px}
h1{font-family:"Spectral",Georgia,serif;font-weight:600;font-size:clamp(2rem,4.6vw,3.1rem);
  line-height:1.08;letter-spacing:-.01em;margin:0 0 18px;text-wrap:balance}
h1 em{font-style:italic;color:var(--macro)}
.lede{font-size:1.12rem;color:var(--muted);max-width:60ch;margin:0 0 8px}
h2{font-family:"Spectral",Georgia,serif;font-weight:600;font-size:1.5rem;
  letter-spacing:-.01em;margin:0 0 6px;text-wrap:balance}
.sub{color:var(--muted);font-size:.96rem;margin:0 0 20px;max-width:64ch}
section{margin-top:64px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:14px;
  padding:22px 22px 16px;box-shadow:0 1px 2px rgba(20,27,34,.04)}
.chart-head{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px;margin-bottom:6px}
.legend{display:flex;gap:18px;flex-wrap:wrap;font-size:.82rem;color:var(--muted);
  font-family:"IBM Plex Mono",monospace}
.legend span{display:inline-flex;align-items:center;gap:7px}
.swatch{width:22px;height:0;border-top-width:3px;border-top-style:solid;display:inline-block;border-radius:2px}
.swatch.dash{border-top-style:dashed}
svg{display:block;width:100%;height:auto;overflow:visible}
.ax{font-family:"IBM Plex Mono",monospace;font-size:11px;fill:var(--muted)}
.gl{stroke:var(--grid);stroke-width:1}
.note{font-family:"IBM Plex Mono",monospace;font-size:.78rem;fill:var(--muted)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;margin-top:20px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px}
.card .big{font-family:"Spectral",serif;font-size:2.3rem;font-weight:600;line-height:1;
  font-variant-numeric:tabular-nums}
.card .big.pos{color:var(--pos)}
.card .lab{font-size:.82rem;color:var(--muted);margin-top:8px}
.gears{display:grid;grid-template-columns:repeat(4,1fr);gap:0;align-items:stretch;margin-top:8px}
.gear{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 15px;position:relative}
.gear .n{font-family:"IBM Plex Mono",monospace;font-size:.7rem;color:var(--macro);letter-spacing:.1em}
.gear .t{font-weight:600;margin:8px 0 4px;font-size:1rem}
.gear .d{font-size:.85rem;color:var(--muted)}
.flowrow{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.arrow{color:var(--macro);font-size:1.3rem;flex:0 0 auto}
.foot{margin-top:60px;padding-top:20px;border-top:1px solid var(--line);
  font-size:.82rem;color:var(--muted);font-family:"IBM Plex Mono",monospace}
@media(max-width:620px){.gears{grid-template-columns:1fr}.flowrow{flex-direction:column;align-items:stretch}.arrow{transform:rotate(90deg);align-self:center}}
</style>

<div class="wrap">
  <p class="eyebrow">PP VC &middot; calibracion PD &middot; factor sistemico</p>
  <h1>La PD con macro <em>sigue</em> la mora.<br>La PD plana no la ve.</h1>
  <p class="lede">Cada mes, la tasa de incumplimiento (RD) de la cartera sube y baja con el ciclo. Un modelo con inflacion <strong>contemporanea</strong> la persigue; uno de nivel plano se queda en el promedio y falla justo cuando el ciclo se mueve.</p>

  <section>
    <div class="chart-head">
      <div><h2>RD evolutiva &mdash; Interbank, cartera clean</h2>
      <p class="sub">Mora observada a 12 meses vs. la PD del modelo, con y sin el factor macro (IPC del trimestre). 2019&ndash;2026; el tramo sombreado (desde 202508) esta <strong>en maduracion</strong> &mdash; aun sin RD cerrada, pero el ciclo ya se calcula.</p></div>
    </div>
    <div class="panel">
      <div class="legend">
        <span><i class="swatch" style="border-color:var(--rd)"></i>RD real (cierra 202507)</span>
        <span><i class="swatch dash" style="border-color:var(--flat)"></i>PD plana (sin macro)</span>
        <span><i class="swatch" style="border-color:var(--macro)"></i>PD &mdash; solo componente macro</span>
      </div>
      <svg id="hero" viewBox="0 0 920 380" role="img" aria-label="RD evolutiva IBK"></svg>
      <p style="font-size:.84rem;color:var(--muted);margin:12px 4px 0;line-height:1.5">
        La linea teal es <strong>solo el factor macro</strong> (aisla el ciclo: explica el 78% del movimiento sistemico). No es la PD final &mdash; <strong>faltan los otros pasos de la cadena</strong>: BetaCal calibra la forma del score, el corrimiento probit ancla el nivel a la LRA de cada segmento, y los drivers ajustan por celda. Con esos pasos la PD calza el nivel y el orden fino; la macro aporta el movimiento mes a mes.</p>
    </div>
    <div class="cards">
      <div class="card"><div class="big">350<span style="font-size:1rem"> bps</span></div><div class="lab">error mensual <strong>sin</strong> macro (OOT)</div></div>
      <div class="card"><div class="big pos">146<span style="font-size:1rem"> bps</span></div><div class="lab">error mensual <strong>con</strong> macro (OOT)</div></div>
      <div class="card"><div class="big pos">&minus;58%</div><div class="lab">menos error, fuera de muestra</div></div>
      <div class="card"><div class="big">100%</div><div class="lab">signo del efecto estable</div></div>
    </div>
  </section>

  <section>
    <h2>Por que contemporaneo: la mora y su termometro</h2>
    <p class="sub">El ciclo de mora (aqui el comun del sistema, cartera clean) y el IPC interanual se mueven <strong>al mismo tiempo</strong>. La inflacion es el termometro en vivo del mismo estres &mdash; no hay que mirar la de hace 6 meses.</p>
    <div class="panel">
      <div class="legend">
        <span><i class="swatch" style="border-color:var(--rd)"></i>RD sistema (clean)</span>
        <span><i class="swatch" style="border-color:var(--ipc)"></i>IPC interanual</span>
      </div>
      <svg id="como" viewBox="0 0 920 300" role="img" aria-label="RD vs IPC"></svg>
    </div>
  </section>

  <section>
    <h2>La marea, no el remo</h2>
    <p class="sub">El ciclo es <strong>sistemico</strong>: cuando a los bancos les sube la mora <strong>a la vez</strong>, es la economia (la marea). Por eso el factor aprendido en Interbank se <strong>extrapola</strong> al sistema &mdash; es el mismo ciclo (&beta; de IBK &asymp; &beta; del sistema). El movimiento propio de un banco es su remo: ruido idiosincratico que la macro no captura.</p>
    <div class="panel">
      <div class="legend">
        <span><i class="swatch" style="border-color:var(--e1)"></i>Banco A</span>
        <span><i class="swatch" style="border-color:var(--e2)"></i>Interbank</span>
        <span><i class="swatch" style="border-color:var(--e6)"></i>Banco C</span>
      </div>
      <svg id="marea" viewBox="0 0 920 260" role="img" aria-label="RD por entidad"></svg>
    </div>
  </section>

  <section>
    <h2>Como engrana todo</h2>
    <p class="sub">El mecanismo, de la inflacion a la PD de cada mes.</p>
    <div class="flowrow">
      <div class="gear" style="flex:1"><div class="n">01</div><div class="t">IPC del trimestre</div><div class="d">Inflacion interanual, promedio del trimestre actual (MA 3m) &mdash; contemporaneo, sin rezago.</div></div>
      <div class="arrow">&rarr;</div>
      <div class="gear" style="flex:1"><div class="n">02</div><div class="t">Ciclo comun</div><div class="d">El estres que mueve al mercado a la vez &mdash; se aprende en IBK y se extrapola al sistema.</div></div>
      <div class="arrow">&rarr;</div>
      <div class="gear" style="flex:1"><div class="n">03</div><div class="t">Factor f&#8348;</div><div class="d">&beta;&middot;(IPC &minus; media), centrado y capado.</div></div>
      <div class="arrow">&rarr;</div>
      <div class="gear" style="flex:1"><div class="n">04</div><div class="t">PD PIT del mes</div><div class="d">Vasicek desplaza la PD de todos por el f&#8348; del mes.</div></div>
    </div>
  </section>

  <p class="foot">Metodo TC No Bank &middot; IPC contemporaneo (lag 0) &middot; ciclo panel SS.FF cartera clean &middot; error mensual = MAE |PD&minus;RD| en OOT rolling (2023&ndash;2025).</p>
</div>

<script>
const DATA = __DATA__;
(function(){
  const yr = m => m.slice(0,4), first = {};
  DATA.meses.forEach((m,i)=>{ if(!(yr(m) in first)) first[yr(m)]=i; });

  function scaleY(vals, pad=0.08){
    const v = vals.filter(x=>x!=null && isFinite(x));
    let lo=Math.min(...v), hi=Math.max(...v); const d=(hi-lo)||1;
    lo-=d*pad; hi+=d*pad; return {lo,hi};
  }
  function path(vals, X, Y){
    let d="", pen=false;
    vals.forEach((v,i)=>{ if(v==null||!isFinite(v)){pen=false;return;}
      d += (pen?"L":"M")+X(i).toFixed(1)+" "+Y(v).toFixed(1)+" "; pen=true; });
    return d.trim();
  }
  function draw(id, opts){
    const svg=document.getElementById(id); const W=svg.viewBox.baseVal.width, H=svg.viewBox.baseVal.height;
    const mL=44,mR=opts.mR||14,mT=12,mB=26; const n=DATA.meses.length;
    const X=i=> mL + i*(W-mL-mR)/(n-1);
    const NS="http://www.w3.org/2000/svg";
    const add=(t,a)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);svg.appendChild(e);return e;};
    const yl=opts.yleft, sy=scaleY(yl.all);
    const Y=v=> mT + (1-(v-sy.lo)/(sy.hi-sy.lo))*(H-mT-mB);
    // banda 'en maduracion' (desde el cierre)
    if(opts.cierre!=null){ const xc=X(opts.cierre);
      add("rect",{x:xc,y:mT,width:Math.max(0,(W-mR)-xc),height:H-mT-mB,fill:css("--ink"),opacity:.06});
      add("line",{x1:xc,x2:xc,y1:mT,y2:H-mB,stroke:css("--muted"),"stroke-width":1,"stroke-dasharray":"3 3",opacity:.55});
      const e=add("text",{x:xc+5,y:mT+13,class:"note"}); e.textContent="en maduracion";
    }
    // grid + y labels
    const ticks=opts.ticks||5;
    for(let t=0;t<=ticks;t++){const val=sy.lo+(sy.hi-sy.lo)*t/ticks; const y=Y(val);
      add("line",{x1:mL,x2:W-mR,y1:y,y2:y,class:"gl"});
      const e=add("text",{x:mL-8,y:y+3,class:"ax","text-anchor":"end"}); e.textContent=val.toFixed(opts.ydec??0)+(opts.ysuf||"");}
    // year ticks
    Object.keys(first).forEach(y=>{const i=first[y];const xx=X(i);
      const e=add("text",{x:xx,y:H-8,class:"ax","text-anchor":"middle"}); e.textContent="'"+y.slice(2);});
    // right axis (optional)
    if(opts.yright){const sr=scaleY(opts.yright.all); const YR=v=>mT+(1-(v-sr.lo)/(sr.hi-sr.lo))*(H-mT-mB);
      for(let t=0;t<=ticks;t++){const val=sr.lo+(sr.hi-sr.lo)*t/ticks;const y=YR(val);
        const e=add("text",{x:W-mR+6,y:y+3,class:"ax","text-anchor":"start",fill:opts.yright.color}); e.textContent=val.toFixed(1);}
      opts.yright.series.forEach(s=>{add("path",{d:path(s.data,X,YR),fill:"none",stroke:s.color,"stroke-width":s.w||2,"stroke-dasharray":s.dash||"","opacity":s.op||1});});
    }
    // left series
    yl.series.forEach(s=>{
      if(s.flat!=null){const y=Y(s.flat);add("line",{x1:mL,x2:W-mR,y1:y,y2:y,stroke:s.color,"stroke-width":s.w||2,"stroke-dasharray":s.dash||"6 5"});return;}
      add("path",{d:path(s.data,X,Y),fill:"none",stroke:s.color,"stroke-width":s.w||2,"stroke-dasharray":s.dash||"","stroke-linejoin":"round","opacity":s.op||1});
      if(s.dots){s.data.forEach((v,i)=>{if(v!=null&&isFinite(v))add("circle",{cx:X(i),cy:Y(v),r:1.6,fill:s.color,opacity:.5});});}
    });
  }

  const css=k=>getComputedStyle(document.documentElement).getPropertyValue(k).trim();
  // HERO
  draw("hero",{ydec:0,ysuf:"%",ticks:5,mR:14,cierre:DATA.cierre,
    yleft:{all:DATA.rd_ibk.concat(DATA.pd_macro,[DATA.pd_flat]),
      series:[
        {flat:DATA.pd_flat,color:css("--flat"),w:2,dash:"6 5"},
        {data:DATA.pd_macro,color:css("--macro"),w:2.6},
        {data:DATA.rd_ibk,color:css("--rd"),w:1.6,dots:true,op:.9},
      ]}});
  // COMO: RD ssff (left) + IPC (right)
  draw("como",{ydec:0,ysuf:"%",ticks:4,mR:34,
    yleft:{all:DATA.rd_ssff,series:[{data:DATA.rd_ssff,color:css("--rd"),w:2.4}]},
    yright:{all:DATA.ipc,color:css("--ipc"),series:[{data:DATA.ipc,color:css("--ipc"),w:2,dash:"1 0"}]}});
  // MAREA
  draw("marea",{ydec:0,ysuf:"%",ticks:4,mR:14,
    yleft:{all:DATA.ent["01"].concat(DATA.ent["02"],DATA.ent["06"]),
      series:[
        {data:DATA.ent["01"],color:css("--e1"),w:1.8,op:.9},
        {data:DATA.ent["02"],color:css("--e2"),w:2.4},
        {data:DATA.ent["06"],color:css("--e6"),w:1.8,op:.9},
      ]}});
})();
</script>
"""

out_html = os.path.join(OUT, 'visual_macro.html')
with open(out_html, 'w', encoding='utf-8') as f:
    f.write(HTML.replace('__DATA__', DJ))
print("HTML escrito:", out_html)
print("beta=%.4f  pd_flat=%.2f%%" % (b[1], pd_flat * 100))
