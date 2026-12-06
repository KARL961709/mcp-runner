# -*- coding: utf-8 -*-
"""La lamina original, misma maqueta, con los numeros del pipeline actual.

El grafico es el de SERIE LARGA: ciclo comun de las 5 entidades contra la
inflacion contemporanea, con las tres sendas proyectadas del BCRP.
"""
import json
from string import Template

import numpy as np
import pandas as pd
from scipy.stats import norm

P = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/TCNOBANK/ENTREGA_TCNB"
S = r"C:/Users/CARLOS/AppData/Local/Temp/claude/C--Users-CARLOS/e3d2ba34-0d7e-4ad9-bafb-cb35ca25c351/scratchpad"
mm = json.load(open(P + "/Resultados/json/macro_model.json"))
vr = json.load(open(P + "/Resultados/json/vasicek_rho.json"))
lm = json.load(open(P + "/Resultados/json/lambda_mle_binomial.json"))
emb = json.load(open(S + "/embudo.json"))
RHO = vr['rho_final']; SQR = np.sqrt(RHO); S1R = np.sqrt(1 - RHO)
BETA, MU = mm['macro_beta'], mm['macro_mu']

# ---- ciclo comun de las 5 entidades ----
w = pd.read_csv(S + "/rd_ssff.csv", dtype={'codmes_mrm': str}).set_index('codmes_mrm')
zz = pd.DataFrame(norm.ppf(w.values), index=w.index, columns=w.columns)
ciclo = (zz - zz.mean()).mean(axis=1)

mac = pd.read_csv(P + "/Data/macro_tcnb.csv", dtype={'codmes': str}).set_index('codmes')
FIN = '202712'
T = [c for c in mac.index if '201910' <= c <= FIN]
inf_o = mac.infl.reindex(T).astype(float)
mac_o = BETA * (inf_o - MU)
esc = {k: BETA * (mac[c].reindex(T).astype(float) - MU)
       for k, c in [('base', 'infl_BASE'), ('opt', 'infl_OPTIMISTA'), ('pes', 'infl_PESIMISTA')]}
ciclo = ciclo.reindex(T)
proy = mac.fuente.reindex(T).fillna('').str.startswith('proy')
i_split = int(np.argmax(proy.values))
i_cic = [i for i in range(len(T)) if ciclo.notna().iloc[i]]
i_obs = [i for i in range(len(T)) if mac_o.notna().iloc[i] and not proy.iloc[i]]
ok = ciclo.notna() & mac_o.notna()
R = float(np.corrcoef(ciclo[ok], mac_o[ok])[0, 1])

# ---- lienzo del grafico ----
W, H, ML, MR, MT, MB = 860, 330, 74, 78, 26, 40
LO, HI = -0.44, 0.34
xs = lambda i: ML + i * (W - ML - MR) / (len(T) - 1)
ys = lambda v: MT + (1 - (v - LO) / (HI - LO)) * (H - MT - MB)
i2infl = lambda v: v / BETA + MU
pth = lambda idx, ser: " ".join(
    "%s%.1f,%.1f" % ("M" if k == 0 else "L", xs(i), ys(ser.iloc[i])) for k, i in enumerate(idx))
i_pro = list(range(i_split - 1, len(T)))
banda = (" ".join("%s%.1f,%.1f" % ("M" if k == 0 else "L", xs(i), ys(esc['pes'].iloc[i]))
                  for k, i in enumerate(i_pro))
         + " " + " ".join("L%.1f,%.1f" % (xs(i), ys(esc['opt'].iloc[i]))
                          for i in reversed(i_pro)) + " Z")

# ---- regimenes ----
inf2 = mac.infl.reindex(ciclo.index).astype(float)
ok2 = ciclo.notna() & inf2.notna()
c_, i_ = ciclo[ok2], inf2[ok2]; TT = list(c_.index)
REG = ""
for nom, a, b in [('Completo', TT[0], TT[-1]), ('Subida infl.', '202101', '202212'),
                  ('Baja infl.', '202301', TT[-1]), ('Reciente 24m', TT[-24], TT[-1])]:
    s = [t for t in TT if a <= t <= b]
    r = float(np.corrcoef(i_.loc[s], c_.loc[s])[0, 1])
    REG += ('<div class="r"><span>%s</span><div class="track">'
            '<div class="fill%s" style="width:%.0f%%"></div>'
            '<span class="v">%+.2f</span></div></div>'
            % (nom, ' low' if abs(r) < .5 else '', 100 * abs(r), r))

HTML = Template(open(S + "/tpl_slide.html", encoding="utf-8").read()).substitute(
    W=W, H=H, MT=MT, MTL=MT + 12, MB=H - MB, ML=ML, MR=W - MR,
    ZERO="%.1f" % ys(0.0),
    GYL="".join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (ML, ys(v), W - MR, ys(v))
                for v in [-0.4, -0.2, 0.0, 0.2]),
    GYLAB="".join('<text x="%d" y="%.1f">%s</text>' % (ML - 10, ys(v) + 4, lab)
                  for v, lab in [(0.2, 'peor'), (0.0, 'normal'), (-0.2, 'mejor')]),
    GYR="".join('<text x="%d" y="%.1f">%.1f%%</text>' % (W - MR + 10, ys(v) + 4, i2infl(v))
                for v in [-0.4, -0.2, 0.0, 0.2]),
    GX="".join('<text x="%.1f" y="%d">%s</text>' % (xs(i), H - 20,
               T[i][:4] + "." + T[i][4:]) for i in range(0, len(T), 9)),
    CIC=pth(i_cic, ciclo), MACO=pth(i_obs, mac_o), MACP=pth(i_pro, esc['base']), BANDA=banda,
    XSPLIT="%.1f" % xs(i_split), XSPLIT2="%.1f" % (xs(i_split) + 6),
    XCICFIN="%.1f" % xs(i_cic[-1]), XCICFIN2="%.1f" % (xs(i_cic[-1]) - 6),
    R="%+.2f" % R, NMESES=str(int(ok.sum())),
    POOL=f"{emb['funnel'][0]['quedan']:,}", SOBREVIVEN=f"{emb['sobreviven']:,}",
    CARGA="%+.4f" % mm['betas_todos']['ftm'],
    R2="%.4f" % mm['r2'], NFIT=str(mm['n_meses_fit']),
    DR2="+%.3f" % mm['macro_vs_ciclo']['dr2'], MAE="%.0f bps" % (1e4 * mm['mae_rd']),
    REGIMEN=REG, SDF="%.3f" % c_.std(),
    SDR="%.3f" % c_.loc[[t for t in TT if t >= TT[-24]]].std(),
    RHO="%.4f" % RHO, RHORAW="%.4f" % vr['rho_raw'], LAMMLE="%.2f" % lm['lambda_mle'],
    SQR="%.4f" % SQR, S1R="%.4f" % S1R, BETA="%.4f" % BETA, MU="%.4f" % MU,
    OBSFIN=T[i_split - 1], CICFIN=T[i_cic[-1]], PROYFIN=T[-1],
)
open(S + "/slide_factor_macro.html", "w", encoding="utf-8").write(HTML)
print("escrito slide_factor_macro.html (%d KB)" % (len(HTML) // 1024))
print("  ciclo %s a %s  ·  inflacion obs hasta %s  ·  proyectado %s a %s" % (
    T[i_cic[0]], T[i_cic[-1]], T[i_split - 1], T[i_split], T[-1]))
print("  r = %+.3f sobre %d meses" % (R, ok.sum()))
