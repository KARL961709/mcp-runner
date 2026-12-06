# -*- coding: utf-8 -*-
"""Lamina EJECUTIVA del factor macro. Tres bloques, un grafico y tres numeros cada uno.
Todo sale de los artefactos; nada tipeado a mano."""
import json
from string import Template

import numpy as np
import pandas as pd
from scipy.stats import norm

P = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/TCNOBANK/ENTREGA_TCNB"
S = r"C:/Users/CARLOS/AppData/Local/Temp/claude/C--Users-CARLOS/e3d2ba34-0d7e-4ad9-bafb-cb35ca25c351/scratchpad"
mm = json.load(open(P + "/Resultados/json/macro_model.json"))
lr = json.load(open(P + "/Resultados/json/lra.json"))
LRA = lr['lra_global']
BETA, MU = mm['macro_beta'], mm['macro_mu']

w = pd.read_csv(S + "/rd_ssff.csv", dtype={'codmes_mrm': str}).set_index('codmes_mrm')
pc = pd.read_csv(S + "/panel_ciclo.csv", dtype={0: str}, index_col=0)
pc.index = pc.index.astype(str)
fw = pd.read_csv(S + "/escenarios_fwd.csv", dtype={'codmes': str})
E = list(w.columns)
NOMBRE = {'00001': 'BCP', '00002': 'Interbank', '00004': 'Scotiabank',
          '00006': 'BBVA', '00142': 'Falabella'}
T = list(w.index)

# --- bloque 1: a cada banco se le resta su propio nivel; queda el ciclo ---
zp = np.log(w / (1 - w)).apply(norm.ppf(w).mean) if False else pd.DataFrame(
    norm.ppf(w.values), index=w.index, columns=w.columns)
dev = zp - zp.mean()                      # desvio de cada banco contra SU PROPIO nivel
ciclo = dev.mean(axis=1)                  # el ciclo comun = lo que comparten

# --- bloque 2: ese ciclo contra la inflacion ---
ftm = pc.ftm.reindex(T).astype(float)
ok = ciclo.notna() & ftm.notna()
R = float(np.corrcoef(ciclo[ok], ftm[ok])[0, 1])
h = int(ok.sum()) // 2
R1 = float(np.corrcoef(ciclo[ok][:h], ftm[ok][:h])[0, 1])
R2 = float(np.corrcoef(ciclo[ok][h:], ftm[ok][h:])[0, 1])

# --- graficos ---
def frame(w_, h_, ml=44, mr=12, mt=14, mb=26):
    return dict(W=w_, H=h_, ML=ml, MR=mr, MT=mt, MB=mb)


def mkx(F, n):
    return lambda i: F['ML'] + i * (F['W'] - F['ML'] - F['MR']) / max(n - 1, 1)


def mky(F, lo, hi):
    return lambda v: F['MT'] + (1 - (v - lo) / (hi - lo)) * (F['H'] - F['MT'] - F['MB'])


def path(xs, ys, vals, i0=0):
    return " ".join("%s%.1f,%.1f" % ("M" if k == 0 else "L", xs(i0 + k), ys(v))
                    for k, v in enumerate(vals))


def ticks_x(F, xs, labels, step, i0=0):
    """AAAA.MM y no solo el anio: con paso de 10 meses el anio se repite y el eje miente"""
    return "".join('<text x="%.1f" y="%d">%s</text>' % (
        xs(i), F['H'] - 8, labels[i][:4] + "." + labels[i][4:])
        for i in range(i0, len(labels), step))


# ---------- G1: los cinco bancos, desvio contra su propio nivel ----------
F1 = frame(720, 250)
x1 = mkx(F1, len(T)); y1 = mky(F1, -0.85, 0.85)
g1_lines = "".join('<path class="ent" d="%s"/>' % path(x1, y1, dev[e].values) for e in E)
g1_cycle = '<path class="cyc" d="%s"/>' % path(x1, y1, ciclo.values)
g1_zero = '<line class="zero" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (
    F1['ML'], y1(0), F1['W'] - F1['MR'], y1(0))
g1_gy = "".join('<text x="%d" y="%.1f">%s</text>' % (F1['ML'] - 8, y1(v) + 3.5,
                {0.6: 'peor', 0.0: 'su nivel', -0.6: 'mejor'}[v])
                for v in [0.6, 0.0, -0.6])
g1_gx = ticks_x(F1, x1, T, 12)

# ---------- G2: el ciclo contra la inflacion ----------
F2 = frame(720, 230)
Tv = [t for t in T if ok.get(t, False)]
iv = [T.index(t) for t in Tv]
x2 = mkx(F2, len(T)); y2 = mky(F2, -0.55, 0.55)
g2_c = '<path class="cyc" d="%s"/>' % " ".join(
    "%s%.1f,%.1f" % ("M" if k == 0 else "L", x2(i), y2(ciclo.iloc[i]))
    for k, i in enumerate(iv))
g2_m = '<path class="mac" d="%s"/>' % " ".join(
    "%s%.1f,%.1f" % ("M" if k == 0 else "L", x2(i), y2(ftm.iloc[i]))
    for k, i in enumerate(iv))
g2_zero = '<line class="zero" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (
    F2['ML'], y2(0), F2['W'] - F2['MR'], y2(0))
g2_split = ('<line class="split" x1="%.1f" y1="%d" x2="%.1f" y2="%.1f"/>'
            '<text class="blab" x="%.1f" y="%d" text-anchor="middle">mitad de la muestra</text>' % (
                x2(iv[h]), F2['MT'], x2(iv[h]), F2['H'] - F2['MB'],
                x2(iv[h]), F2['MT'] + 10))
# el eje arranca donde arranca la serie: etiquetar desde el mes 0 pondria marcas
# a la izquierda de donde hay linea
g2_gx = ticks_x(F2, x2, T, 12, i0=iv[0])

# ---------- G3: sendas de PD por escenario ----------
F3 = frame(720, 250, ml=52)
f3 = fw.dropna(subset=['base_pd']).reset_index(drop=True)
n3 = len(f3)
x3 = mkx(F3, n3); y3 = mky(F3, 0.055, 0.085)
i_split = int(f3.index[f3.fuente.str.startswith('proy')][0])
band = (" ".join("%s%.1f,%.1f" % ("M" if k == 0 else "L", x3(k), y3(v))
                 for k, v in enumerate(f3.pes_pd))
        + " " + " ".join("L%.1f,%.1f" % (x3(k), y3(v))
                         for k, v in reversed(list(enumerate(f3.opt_pd)))) + " Z")
g3_band = '<path class="fan" d="%s"/>' % band
g3_base = '<path class="cyc" d="%s"/>' % path(x3, y3, f3.base_pd.values)
g3_lra = ('<line class="lra" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>'
          '<text class="lralab" x="%d" y="%.1f">LRA %.2f%%</text>' % (
              F3['ML'], y3(LRA), F3['W'] - F3['MR'], y3(LRA),
              F3['ML'] + 6, y3(LRA) - 6, 1e2 * LRA))
g3_split = ('<line class="split" x1="%.1f" y1="%d" x2="%.1f" y2="%.1f"/>'
            '<text class="blab" x="%.1f" y="%d">proyectado</text>' % (
                x3(i_split), F3['MT'], x3(i_split), F3['H'] - F3['MB'],
                x3(i_split) + 5, F3['MT'] + 11))
g3_gy = "".join('<text x="%d" y="%.1f">%.1f%%</text>' % (F3['ML'] - 8, y3(v / 100) + 3.5, v)
                for v in [6.0, 6.5, 7.0, 7.5, 8.0])
g3_gyl = "".join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (
    F3['ML'], y3(v / 100), F3['W'] - F3['MR'], y3(v / 100)) for v in [6.0, 6.5, 7.0, 7.5, 8.0])
g3_gx = "".join('<text x="%.1f" y="%d">%s</text>' % (x3(k), F3['H'] - 8,
                f3.codmes[k][:4] + "." + f3.codmes[k][4:])
                for k in range(0, n3, 3))

LEY = "".join(
    '<span><i style="background:%s"></i>%s</span>' % (c, n)
    for c, n in [('var(--slate)', 'cada banco'), ('var(--green)', 'lo que comparten: el ciclo')])

r_dic26 = f3[f3.codmes == '202612'].iloc[0]
r_hoy = f3[f3.codmes == '202605'].iloc[0]

TPL = Template(open(S + "/tpl_ejecutiva.html", encoding="utf-8").read())
HTML = TPL.substitute(
    G1L=g1_lines, G1C=g1_cycle, G1Z=g1_zero, G1GY=g1_gy, G1GX=g1_gx,
    W1=F1['W'], H1=F1['H'],
    G2C=g2_c, G2M=g2_m, G2Z=g2_zero, G2S=g2_split, G2GX=g2_gx, W2=F2['W'], H2=F2['H'],
    G3B=g3_band, G3L=g3_base, G3LRA=g3_lra, G3S=g3_split, G3GY=g3_gy, G3GYL=g3_gyl,
    G3GX=g3_gx, W3=F3['W'], H3=F3['H'],
    NBANCOS=len(E), NMESES=int(ok.sum()), NPANEL=mm['panel']['n_meses'],
    R="%+.2f" % R, R1="%+.2f" % R1, R2="%+.2f" % R2,
    LRA="%.2f%%" % (1e2 * LRA),
    PDHOY="%.2f%%" % (1e2 * r_hoy.base_pd), INFHOY="%.1f%%" % r_hoy.base_infl,
    PDDIC="%.2f%%" % (1e2 * r_dic26.base_pd), INFDIC="%.1f%%" % r_dic26.base_infl,
    DELTA="%+.0f" % (1e4 * (r_dic26.base_pd - r_hoy.base_pd)),
    RANGO="%.2f%% a %.2f%%" % (1e2 * r_dic26.opt_pd, 1e2 * r_dic26.pes_pd),
    ANCHO="%.0f" % (1e4 * (r_dic26.pes_pd - r_dic26.opt_pd)),
    LEY=LEY,
    BANCOS=" &middot; ".join(NOMBRE[e] for e in E),
)
open(S + "/lamina_ejecutiva.html", "w", encoding="utf-8").write(HTML)
print("escrito lamina_ejecutiva.html (%d KB)" % (len(HTML) // 1024))
print("  ciclo ~ inflacion  r=%+.3f   mitades %+.3f / %+.3f   sobre %d meses" % (R, R1, R2, ok.sum()))
print("  PD hoy %.3f%% (infl %.2f%%)  ->  dic-26 %.3f%% (infl %.2f%%)   %+.0f bps" % (
    1e2 * r_hoy.base_pd, r_hoy.base_infl, 1e2 * r_dic26.base_pd, r_dic26.base_infl,
    1e4 * (r_dic26.base_pd - r_hoy.base_pd)))
