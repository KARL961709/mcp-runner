# -*- coding: utf-8 -*-
"""
DIRTY EN LOS PUNTOS DE CORTE — TC No Bancarizado

Pregunta: si al dirty le aplicamos la calibracion aprendida en clean y con eso
reoptimizamos los cortes, llegamos al apetito de G5?

RESPUESTA: NO. Va al reves.

    poblacion   n         pd_raw     pd_pit     RD 12m     EC
    clean       143,298   10.8223%    9.3096%   10.7780%    -9.3%
    dirty        12,372   15.1063%   13.6492%    9.4306%   +52.2%

El dirty no es mas riesgoso: esta SOBREESTIMADO. El modelo le pone 13.65% de PD y
muere al 9.43%. El 47.5% de esa poblacion cae en G5 -contra 14.8% del clean- pero
con RD 7.50% en vez de 10.48%, asi que DILUYE la mora del grupo.

    G5 en el ajuste     solo clean 10.5532% (-125 bps, ALCANZADO)
                        clean+dirty 9.7662% (-203 bps, NO)
    G5 pooled 8 meses   solo clean 10.4775%  ->  clean+dirty 9.8707%   -61 bps

Solo dirty no tiene solucion factible: 1,218 registros maduros en el ajuste no
alcanzan para seis grupos con minimo de 3% y sin cruces mensuales.

LO QUE SI DEJA EL EJERCICIO
    Los filtros honestos sacan exactamente a los clientes que el modelo puntua
    peor: EC +52.2% global y +104.8% dentro de G5. Esa es la evidencia de que la
    exclusion hace lo que tiene que hacer. Si el dirty tuviera un EC parecido al
    del clean, los filtros estarian tirando poblacion buena.

    Y refuerza el techo de G5: no llega a 11.8% ni sumando la poblacion que el
    modelo cree peor. El limite no es a que clientes mires.

La cadena no reajusta un solo coeficiente: salen de calibracion_beta.json y
pit_transformation.json. Verificado que sobre clean reproduce el pd_pit del
pipeline con dif. maxima 2.4e-09 por mes.
"""
"""
DIRTY EN LOS PUNTOS DE CORTE — TC No Bancarizado

Pregunta: si al dirty le aplicamos la calibracion aprendida en clean y con eso
reoptimizamos los cortes, llegamos al apetito de G5?

RESPUESTA: NO. Va al reves.

    poblacion   n         pd_raw     pd_pit     RD 12m     EC
    clean       143,298   10.8223%    9.3096%   10.7780%    -9.3%
    dirty        12,372   15.1063%   13.6492%    9.4306%   +52.2%

El dirty no es mas riesgoso: esta SOBREESTIMADO. El modelo le pone 13.65% de PD y
muere al 9.43%. El 47.5% de esa poblacion cae en G5 -contra 14.8% del clean- pero
con RD 7.50% en vez de 10.48%, asi que DILUYE la mora del grupo.

    G5 en el ajuste     solo clean 10.5532% (-125 bps, ALCANZADO)
                        clean+dirty 9.7662% (-203 bps, NO)
    G5 pooled 8 meses   solo clean 10.4775%  ->  clean+dirty 9.8707%   -61 bps

Solo dirty no tiene solucion factible: 1,218 registros maduros en el ajuste no
alcanzan para seis grupos con minimo de 3% y sin cruces mensuales.

LO QUE SI DEJA EL EJERCICIO
    Los filtros honestos sacan exactamente a los clientes que el modelo puntua
    peor: EC +52.2% global y +104.8% dentro de G5. Esa es la evidencia de que la
    exclusion hace lo que tiene que hacer. Si el dirty tuviera un EC parecido al
    del clean, los filtros estarian tirando poblacion buena.

    Y refuerza el techo de G5: no llega a 11.8% ni sumando la poblacion que el
    modelo cree peor. El limite no es a que clientes mires.

La cadena no reajusta un solo coeficiente: salen de calibracion_beta.json y
pit_transformation.json. Verificado que sobre clean reproduce el pd_pit del
pipeline con dif. maxima 2.4e-09 por mes.
"""

import glob
import json
import os
import warnings
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import beta as bd
from scipy.stats import norm

warnings.filterwarnings('ignore')
P = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/TCNOBANK/ENTREGA_TCNB"
APT = [0.019, 0.046, 0.076, 0.094, 0.118]
NOM = ['G1', 'G2', 'G3', 'G4', 'G5', 'R']
EPS = 1e-6
J = lambda d, n: (float(bd.ppf(.025, d + .5, n - d + .5)), float(bd.ppf(.975, d + .5, n - d + .5)))

cb = json.load(open(P + "/Resultados/json/calibracion_beta.json"))['segments']
pt = json.load(open(P + "/Resultados/json/pit_transformation.json"))
lr = json.load(open(P + "/Resultados/json/lra.json"))
RHO = 0.0332; SQR = np.sqrt(RHO); S1R = np.sqrt(1 - RHO); LAM = pt['lambda_pit']
D0 = pt['z1_driver_coefs']['delta_0']; DRV = pt['z1_driver_coefs']['driver_betas']
ftc = pd.read_csv(P + "/Resultados/csv/ft_calendario.csv", dtype={'codmes': str})
Z = norm.ppf(lr['lra_global'])
FV = {cm: float(np.clip((Z - S1R * f) / SQR + 7.930319, pt['f_cap_lo'], pt['f_cap_hi']))
      for cm, f in zip(ftc.codmes, ftc.ft_GLOBAL)}


def cadena(df):
    """la calibracion aprendida en CLEAN, sin reajustar un solo coeficiente"""
    p = np.clip(df.pd_raw.values, EPS, 1 - EPS)
    nd = df.nodo_final.astype(str).values
    z = np.full(len(df), np.nan)
    for k, s in cb.items():
        m = nd == k
        if not m.any():
            continue
        pc = 1 / (1 + np.exp(-(s['m'] + s['a'] * np.log(p[m]) - s['b'] * np.log(1 - p[m]))))
        z[m] = norm.ppf(np.clip(pc, EPS, 1 - EPS)) + s['probit_delta']
    z = z + D0
    for k, b in DRV.items():
        col, val = k.split('=', 1)
        if col in df.columns:
            z = z + b * (df[col].astype(str).values == val)
    return norm.cdf((z - SQR * LAM * df.codmes.map(FV).fillna(0).values) / S1R)


C = ['codmes_mrm', 'entidad', 'flg_clean', 'pd_raw', 'target_12m', 'nodo_final', 'seg_arq_salud']
fs = sorted(glob.glob(os.path.join(P, "Data", "fuente", "master", "*")))
M = pd.concat([pd.read_parquet(f, columns=C) for f in fs], ignore_index=True).rename(
    columns={'codmes_mrm': 'codmes'})
M = M[(M.entidad == '00002') & M.pd_raw.notna() & M.codmes.between('202303', '202605')
      & M.flg_clean.isin([0, 1])].copy()
M['pd_pit'] = cadena(M)

# validacion: sobre clean tiene que reproducir el pd_pit del pipeline
fc = pd.read_parquet(P + "/Resultados/parquets/full_calibrated.parquet")
fc['codmes'] = fc.codmes.astype(str)
a = M[M.flg_clean == 1].groupby('codmes').pd_pit.mean()
b = fc.groupby('codmes').pd_pit.mean()
dif = float((a - b).abs().max())
print("  la cadena sobre clean reproduce el pipeline: max dif por mes %.2e  %s" % (
    dif, "OK" if dif < 1e-8 else "REVISAR"))
M['score'] = np.floor(1000 * (1 - M.pd_pit)).astype(int)
print()
print("  PD CALIBRADA con los coefs de clean, aplicada a cada poblacion")
print("  poblacion   n         pd_raw     pd_pit     RD 12m    EC")
for f, lab in [(1, 'clean'), (0, 'dirty')]:
    s = M[M.flg_clean == f]
    m = s[s.target_12m.notna()]
    print("  %-10s %8s  %8.4f%%  %8.4f%%  %8.4f%%  %+7.1f%%" % (
        lab, f"{len(s):,}", 1e2 * s.pd_raw.mean(), 1e2 * s.pd_pit.mean(),
        1e2 * m.target_12m.mean(), 1e2 * (m.pd_pit.mean() / m.target_12m.mean() - 1)))

# --------------------------------------------------- optimizacion de los cortes
FIT_I, FIT_F, OOT_I, OOT_F = '202411', '202504', '202505', '202506'
MX = int(M.score.max())


def optimiza(base, etiqueta, gap=0.03, minp=0.03):
    FIT = base[base.codmes.between(FIT_I, FIT_F) & base.target_12m.notna()]
    OOT = base[base.codmes.between(OOT_I, OOT_F) & base.target_12m.notna()]
    N = len(FIT)
    ac = lambda x: (np.cumsum(np.bincount(x.score.values, minlength=MX + 1).astype(float)),
                    np.cumsum(np.bincount(x.score.values,
                                          weights=x.target_12m.values.astype(float),
                                          minlength=MX + 1)))
    AF = ac(FIT); AM = {cm: ac(x) for cm, x in FIT.groupby('codmes')}

    def rg(a_, x, y):
        cc, cd = a_
        return cc[y] - (cc[x - 1] if x > 0 else 0), cd[y] - (cd[x - 1] if x > 0 else 0)

    def ev(th):
        if not all(th[i] > th[i + 1] for i in range(4)) or th[4] < 1 or th[0] > MX:
            return None
        bd_ = [MX + 1] + list(th) + [0]
        o = []
        for gi in range(6):
            x, y = bd_[gi + 1], bd_[gi] - 1
            if y < x:
                return None
            n, d = rg(AF, x, min(y, MX))
            if n < minp * N:
                return None
            o.append((n, d, d / n))
        if not all(o[i][2] < o[i + 1][2] for i in range(5)):
            return None
        if o[5][2] - o[4][2] < gap:
            return None
        for cm in AM:
            v = []
            for gi in range(5):
                x, y = bd_[gi + 1], bd_[gi] - 1
                n, d = rg(AM[cm], x, min(y, MX))
                if n > 0:
                    v.append(d / n)
            if any(v[i] >= v[i + 1] for i in range(len(v) - 1)):
                return None
        return o

    sc = FIT.score.values
    lo, hi = int(np.percentile(sc, .5)), int(np.percentile(sc, 99.5))
    cd_ = [c for c in sorted(set(sc[(sc >= lo) & (sc <= hi)])) if lo < c < hi]
    GRID = cd_[::max(1, len(cd_) // 55)]
    cost = lambda o: 6 * abs(o[4][2] - APT[4]) + sum(abs(o[gi][2] - APT[gi]) for gi in range(4))
    pool = [(sorted(c, reverse=True), o) for c in combinations(GRID, 5)
            if (o := ev(sorted(c, reverse=True))) is not None]
    if not pool:
        print("\n  %s: SIN SOLUCION FACTIBLE" % etiqueta)
        return None
    pool.sort(key=lambda p: cost(p[1]))
    mejor = None
    for t0, o0 in pool[:30]:
        th, best = list(t0), o0
        for _ in range(25):
            mv = False
            for k in range(5):
                for dl in range(-18, 19):
                    if dl == 0:
                        continue
                    t2 = list(th); t2[k] += dl
                    o2 = ev(t2)
                    if o2 is not None and cost(o2) < cost(best):
                        th, best, mv = t2, o2, True
            if not mv:
                break
        if mejor is None or cost(best) < cost(mejor[1]):
            mejor = (th, best)
    th, o = mejor
    print()
    print("=" * 96)
    print("  %s   n_fit=%s  ·  %s combinaciones factibles" % (etiqueta, f"{N:,}", f"{len(pool):,}"))
    print("  UMBRALES  %s" % ' | '.join(map(str, th)))
    print("=" * 96)
    print("    G      n      %N     apetito   RD obs     IC95                    desvio   ")
    ok = 0
    for gi, nm in enumerate(NOM):
        n, d, rd = o[gi]
        l, h = J(d, n)
        ap = APT[gi] if gi < 5 else np.nan
        v = ap == ap and l <= ap <= h
        ok += v
        print("    %-4s %6d  %5.1f%%  %s  %8.4f%%  [%6.4f%%,%7.4f%%]  %s  %s" % (
            nm, n, 1e2 * n / N, ('%6.2f%%' % (1e2 * ap)) if ap == ap else '     -',
            1e2 * rd, 1e2 * l, 1e2 * h,
            ('%+6.0f bps' % (1e4 * (rd - ap))) if ap == ap else '          ',
            ('ALCANZADO' if v else 'NO') if ap == ap else '-'))
    print("    -> %d de 5 en el ajuste" % ok)
    g = np.select([OOT.score.values >= th[i] for i in range(5)], list(range(5)), 5)
    ok2 = 0
    for gi in range(5):
        m = g == gi; n = int(m.sum())
        if n < 15:
            continue
        d = int(OOT.target_12m.values[m].sum()); l, h = J(d, n)
        ok2 += l <= APT[gi] <= h
    print("    -> %d de 5 en OOT (n=%s)" % (ok2, f"{len(OOT):,}"))
    # pooled
    AL = base[base.codmes.between(FIT_I, OOT_F) & base.target_12m.notna()]
    g = np.select([AL.score.values >= th[i] for i in range(5)], list(range(5)), 5)
    ok3 = 0
    for gi in range(5):
        m = g == gi; n = int(m.sum()); d = int(AL.target_12m.values[m].sum())
        l, h = J(d, n)
        ok3 += l <= APT[gi] <= h
    m5 = g == 4
    d5 = int(AL.target_12m.values[m5].sum()); n5 = int(m5.sum()); l5, h5 = J(d5, n5)
    print("    -> %d de 5 con las 8 juntas (n=%s)" % (ok3, f"{len(AL):,}"))
    print("       G5 pooled: n=%d  RD %.4f%%  IC [%.4f%%, %.4f%%]  11.8%% adentro: %s" % (
        n5, 1e2 * d5 / n5, 1e2 * l5, 1e2 * h5, "SI" if l5 <= .118 <= h5 else "NO"))
    return th, o, ok, ok2, ok3


optimiza(M[M.flg_clean == 1], 'SOLO CLEAN (lo que ya teniamos)')
optimiza(M, 'CLEAN + DIRTY')
optimiza(M[M.flg_clean == 0], 'SOLO DIRTY')
