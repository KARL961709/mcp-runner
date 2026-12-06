# -*- coding: utf-8 -*-
"""UN grafico: el ciclo de las 5 entidades contra la inflacion del mes (lag 0),
con las tres sendas proyectadas del BCRP. Nada mas."""
import json
from string import Template

import numpy as np
import pandas as pd
from scipy.stats import norm

P = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/TCNOBANK/ENTREGA_TCNB"
S = r"C:/Users/CARLOS/AppData/Local/Temp/claude/C--Users-CARLOS/e3d2ba34-0d7e-4ad9-bafb-cb35ca25c351/scratchpad"
mm = json.load(open(P + "/Resultados/json/macro_model.json"))
BETA, MU = mm['macro_beta'], mm['macro_mu']

w = pd.read_csv(S + "/rd_ssff.csv", dtype={'codmes_mrm': str}).set_index('codmes_mrm')
zp = pd.DataFrame(norm.ppf(w.values), index=w.index, columns=w.columns)
ciclo = (zp - zp.mean()).mean(axis=1)                 # ciclo comun de las 5 entidades

mac = pd.read_csv(P + "/Data/macro_tcnb.csv", dtype={'codmes': str}).set_index('codmes')
FIN = '202712'
T = [c for c in mac.index if '201910' <= c <= FIN]
inf_o = mac.infl.reindex(T).astype(float)
esc = {k: (BETA * (mac[c].reindex(T).astype(float) - MU))
       for k, c in [('base', 'infl_BASE'), ('opt', 'infl_OPTIMISTA'), ('pes', 'infl_PESIMISTA')]}
mac_o = BETA * (inf_o - MU)
ciclo = ciclo.reindex(T)
proy = mac.fuente.reindex(T).fillna('').str.startswith('proy')
i_split = int(np.argmax(proy.values))                 # primer mes proyectado
i_cic = [i for i, t in enumerate(T) if ciclo.notna().iloc[i]]
i_obs = [i for i, t in enumerate(T) if mac_o.notna().iloc[i] and not proy.iloc[i]]
ok = ciclo.notna() & mac_o.notna()
R = float(np.corrcoef(ciclo[ok], mac_o[ok])[0, 1])

# ---- lienzo ----
W, H, ML, MR, MT, MB = 1000, 430, 92, 96, 30, 46
LO, HI = -0.44, 0.34
xs = lambda i: ML + i * (W - ML - MR) / (len(T) - 1)
ys = lambda v: MT + (1 - (v - LO) / (HI - LO)) * (H - MT - MB)
i2infl = lambda v: v / BETA + MU                       # eje derecho: la misma linea en % de inflacion

pth = lambda idx, ser: " ".join(
    "%s%.1f,%.1f" % ("M" if k == 0 else "L", xs(i), ys(ser.iloc[i])) for k, i in enumerate(idx))

i_pro = list(range(i_split - 1, len(T)))                # arranca en el ultimo observado: sin salto
banda = (" ".join("%s%.1f,%.1f" % ("M" if k == 0 else "L", xs(i), ys(esc['pes'].iloc[i]))
                  for k, i in enumerate(i_pro))
         + " " + " ".join("L%.1f,%.1f" % (xs(i), ys(esc['opt'].iloc[i]))
                          for i in reversed(i_pro)) + " Z")

gyl = "".join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (ML, ys(v), W - MR, ys(v))
              for v in [-0.4, -0.2, 0.0, 0.2])
gyL = "".join('<text x="%d" y="%.1f">%s</text>' % (ML - 12, ys(v) + 4,
              {0.2: 'peor', 0.0: 'normal', -0.2: 'mejor', -0.4: ''}[v]) for v in [0.2, 0.0, -0.2])
gyR = "".join('<text x="%d" y="%.1f">%.1f%%</text>' % (W - MR + 12, ys(v) + 4, i2infl(v))
              for v in [-0.4, -0.2, 0.0, 0.2])
gx = "".join('<text x="%.1f" y="%d">%s</text>' % (xs(i), H - 24, T[i][:4] + "." + T[i][4:])
             for i in range(0, len(T), 8))
lo_y, hi_y = ys(HI) + 2, ys(LO)

SUB = dict(
    W=W, H=H, ML=ML, MR=W - MR, MT=MT, MB=H - MB,
    GYL=gyl, GYLAB=gyL, GYR=gyR, GX=gx,
    CIC=pth(i_cic, ciclo), MACO=pth(i_obs, mac_o), MACP=pth(i_pro, esc['base']),
    BANDA=banda,
    XSPLIT="%.1f" % xs(i_split), XSPLIT2="%.1f" % (xs(i_split) + 7),
    XCICFIN="%.1f" % xs(i_cic[-1]), XCICFIN2="%.1f" % (xs(i_cic[-1]) - 7),
    YTOP="%.1f" % lo_y, YBOT="%.1f" % hi_y, YLAB="%d" % (MT + 13),
    R="%+.2f" % R, NMESES=int(ok.sum()),
    ZERO="%.1f" % ys(0.0),
)

# ================= embudo, permutacion, regimenes y parametros =================
import math
emb = json.load(open(S + "/embudo.json"))
pm = emb['permutacion']
POOL = emb['funnel'][0]['quedan']

# El embudo cierra en 1, y ese ultimo paso NO es estadistico: es tener senda
# proyectada publicada. Sin eso el modelo no puede correr para el mes siguiente.
PASOS = [(f["paso"].split()[0], f["quedan"], f["detalle"]) for f in emb['funnel']]
PASOS.append(('F9', 1, 'unica con senda proyectada publicada por el BCRP, y fijada a priori'))
_mx = math.log10(POOL)
FUN = ""
for i, (tag, n, det) in enumerate(PASOS):
    pctw = max(4.0, 100 * math.log10(max(n, 1.05)) / _mx)
    cls = 'win' if n == 1 else ('kill' if i and n < PASOS[i-1][1] * 0.5 else '')
    # La barra va en LOGARITMO porque si no 676 sobre 37,527 es invisible. Por eso
    # al lado va el porcentaje real: sin el, la barra al 62% se lee como "sobrevivio
    # el 62%" cuando sobrevivio el 1.8%.
    FUN += ('<div class="fs %s"><span class="tag">%s</span><div class="bar">'
            '<div class="fill" style="width:%.1f%%"></div>'
            '<div class="txt"><span class="n">%s<u>%s</u></span>'
            '<span class="d">%s</span></div>'
            '</div></div>' % (cls, tag, pctw, f"{n:,}",
                              '' if i == 0 else
                              ('1 de cada %s' % f"{POOL:,}" if n == 1
                               else '%.1f%% del pool' % (100 * n / POOL)), det))

# regimenes: se recalculan aca para que la tabla no dependa de un pegado a mano
_zz = pd.DataFrame(norm.ppf(w.values), index=w.index, columns=w.columns)
_cic = (_zz - _zz.mean()).mean(axis=1)
_inf = mac.infl.reindex(_cic.index).astype(float)
_ok = _cic.notna() & _inf.notna()
_c, _i = _cic[_ok], _inf[_ok]; _T = list(_c.index)
REGS = [('Completo', _T[0], _T[-1]), ('Subida de inflaci&oacute;n', '202101', '202212'),
        ('Baja de inflaci&oacute;n', '202301', _T[-1]), ('Reciente 24 meses', _T[-24], _T[-1])]
REGROWS = ""
for nom, a, b in REGS:
    s = [t for t in _T if a <= t <= b]
    rr = float(np.corrcoef(_i.loc[s], _c.loc[s])[0, 1])
    low = ' low' if abs(rr) < 0.5 else ''
    REGROWS += ('<tr><td>%s</td><td class="n">%d</td><td class="v">%+.2f</td>'
                '<td><span class="rbar%s" style="width:%.0fpx"></span></td></tr>'
                % (nom, len(s), rr, low, 150 * abs(rr)))
SDF = "%.3f" % _c.std()
SDR = "%.3f" % _c.loc[[t for t in _T if t >= _T[-24]]].std()

lm = json.load(open(P + "/Resultados/json/lambda_mle_binomial.json"))
vr = json.load(open(P + "/Resultados/json/vasicek_rho.json"))
SUB.update(
    POOL=f"{POOL:,}", NSERIES=f"{POOL // 21:,}", FUNNEL=FUN,
    NBARR=f"{emb['funnel'][1]['quedan']:,}", NMESESP=str(emb['n_meses']),
    NPERM=str(pm['n']),
    RBEST="%.2f" % pm['r_obs'], RNULL="%.2f" % pm['r_null_medio'],
    RCHAMP="%.2f" % float(np.corrcoef(_i, _c)[0, 1]),
    REGIMEN=REGROWS, SDFULL=SDF, SDREC=SDR,
    BETA="%.4f" % BETA, CARGA="%+.4f" % mm['betas_todos']['ftm'],
    RHO="%.4f" % vr['rho_final'], RHORAW="%.4f" % vr['rho_raw'],
    LAM="1.0", LAMMLE="%.2f" % lm['lambda_mle'],
    R2="%.4f" % mm['r2'], DR2="+%.3f" % mm['macro_vs_ciclo']['dr2'],
    MAE="%.0f bps" % (1e4 * mm['mae_rd']), NFIT=str(mm['n_meses_fit']),
)

open(S + "/grafico_ciclo.html", "w", encoding="utf-8").write(
    Template(open(S + "/tpl_gr.html", encoding="utf-8").read()).substitute(SUB))
print("escrito grafico_ciclo.html")
print("  meses de ciclo: %d (%s a %s)" % (len(i_cic), T[i_cic[0]], T[i_cic[-1]]))
print("  observado hasta %s, proyectado desde %s hasta %s" % (T[i_split-1], T[i_split], T[-1]))
print("  r = %+.3f sobre %d meses" % (R, ok.sum()))
print("  eje derecho: %.1f%% a %.1f%% de inflacion" % (i2infl(LO), i2infl(HI)))
