# -*- coding: utf-8 -*-
"""
PUNTOS DE CORTE v2 — TC No Bancarizado

Que cambia sobre v1
  1. VENTANA DE AJUSTE 202411-202504 y OOT 202505-202506. En v1 no habia OOT:
     los umbrales se elegian y se evaluaban sobre el mismo dato.
  2. La monotonia se exige MES A MES, no solo en el agregado. En v1 la restriccion
     era sobre la RD del pooled y salian 11 cruces mensuales sobre 8 meses: una
     escala que ordena en promedio pero se cruza en la mitad de los meses no ordena.
  3. Refinamiento local sobre la grilla entera, no sobre candidatos adelgazados.

score_pit = floor(1000 * (1 - PD_PIT)). Score alto = riesgo bajo.
Criterio de aceptacion: apetito dentro del IC95 de Jeffreys de la RD observada.
"""
import json
import sys
import warnings
from itertools import combinations, product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta as bd

warnings.filterwarnings("ignore")
_PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT / 'src'))
from config import RANDOM_SEED, PATHS, TARGET_COL

np.random.seed(RANDOM_SEED)
APT = [0.019, 0.046, 0.076, 0.094, 0.118]
NOM = ['G1', 'G2', 'G3', 'G4', 'G5', 'R']
NG, MINP = 6, 0.03
FIT_INI, FIT_FIN = '202411', '202504'
OOT_INI, OOT_FIN = '202505', '202506'
W_G5 = 20.0            # prioridad de G5, como pidio el usuario
W_CRUCE = 0.05         # penalizacion por cruce mensual

f = pd.read_parquet(PATHS['parquets'] / 'pd_final.parquet')
f['codmes'] = f['codmes'].astype(str)
f = f[f.pd_pit.notna()].copy()
f['score'] = np.floor(1000 * (1 - f.pd_pit)).astype(int)
FIT = f[f.codmes.between(FIT_INI, FIT_FIN) & f[TARGET_COL].notna()]
OOT = f[f.codmes.between(OOT_INI, OOT_FIN) & f[TARGET_COL].notna()]
Z2 = f[f.codmes > '202506']
MX = int(f.score.max())


def acum(x):
    """arrays acumulados por score para stats O(1) de cualquier rango"""
    sc = x.score.values
    c = np.bincount(sc, minlength=MX + 1).astype(float)
    d = np.bincount(sc, weights=x[TARGET_COL].values.astype(float), minlength=MX + 1)
    p = np.bincount(sc, weights=x.pd_pit.values, minlength=MX + 1)
    return np.cumsum(c), np.cumsum(d), np.cumsum(p)


AC_FIT = acum(FIT)
AC_MES = {cm: acum(x) for cm, x in FIT.groupby('codmes')}
MESES = sorted(AC_MES)


def rng(ac, a, b):
    cc, cd, cp = ac
    n = cc[b] - (cc[a - 1] if a > 0 else 0)
    return n, cd[b] - (cd[a - 1] if a > 0 else 0), cp[b] - (cp[a - 1] if a > 0 else 0)


def evalua(th, N):
    """devuelve (stats agregadas, n_cruces mensuales) o None si viola restricciones"""
    bnd = [MX + 1] + list(th) + [0]
    o = []
    for gi in range(NG):
        a, b = bnd[gi + 1], bnd[gi] - 1
        if b < a:
            return None
        n, d, p = rng(AC_FIT, a, min(b, MX))
        if n < MINP * N:
            return None
        o.append((n, d, d / n, p / n))
    if not all(o[i][2] < o[i + 1][2] for i in range(NG - 1)):
        return None
    cr = 0
    for cm in MESES:
        ac = AC_MES[cm]
        rr = []
        for gi in range(NG):
            a, b = bnd[gi + 1], bnd[gi] - 1
            n, d, _ = rng(ac, a, min(b, MX))
            rr.append(d / n if n > 0 else np.nan)
        v = [z for z in rr if z == z]
        cr += sum(1 for i in range(len(v) - 1) if v[i] >= v[i + 1])
    return o, cr


def costo(o, cr):
    c = 0.0
    for gi in range(NG):
        w = W_G5 if gi == 4 else 1.0
        if gi < len(APT):
            c += w * (abs(o[gi][3] - APT[gi]) * 10 + abs(o[gi][2] - APT[gi]) * 5)
        c += abs(o[gi][3] - o[gi][2]) * 5
    return c + W_CRUCE * cr


J = lambda d, n: (float(bd.ppf(.025, d + .5, n - d + .5)), float(bd.ppf(.975, d + .5, n - d + .5)))
N = len(FIT)
print("=" * 104)
print("  PUNTOS DE CORTE v2 — ajuste %s-%s (n=%s) · OOT %s-%s (n=%s)" % (
    FIT_INI, FIT_FIN, f"{len(FIT):,}", OOT_INI, OOT_FIN, f"{len(OOT):,}"))
print("=" * 104)
print("  monotonia exigida MES A MES sobre los %d meses del ajuste" % len(MESES))
print("  prioridad G5 x%.0f  ·  penalizacion por cruce %.2f" % (W_G5, W_CRUCE))

# ---- etapa 1: busqueda gruesa ----
sc = FIT.score.values
lo, hi = int(np.percentile(sc, .5)), int(np.percentile(sc, 99.5))
cands = [c for c in sorted(set(sc[(sc >= lo) & (sc <= hi)])) if lo < c < hi]
cands = cands[::max(1, len(cands) // 55)]
best, nval, sincr = None, 0, 0
for combo in combinations(cands, NG - 1):
    th = sorted(combo, reverse=True)
    r = evalua(th, N)
    if r is None:
        continue
    o, cr = r
    nval += 1
    sincr += cr == 0
    c = costo(o, cr)
    if best is None or c < best[0]:
        best = (c, th, o, cr)
print("\n  etapa 1: %s combinaciones validas, %s de ellas SIN cruces mensuales" % (
    f"{nval:,}", f"{sincr:,}"))
if best is None:
    sys.exit("  sin solucion factible")
print("  mejor gruesa  %s   costo %.5f   cruces %d" % (' | '.join(map(str, best[1])), best[0], best[3]))

# ---- etapa 2: refinamiento local en grilla entera ----
B = best[1]
best2 = best
for dlt in product(range(-7, 8), repeat=5):
    th = [B[i] + dlt[i] for i in range(5)]
    if not all(th[i] > th[i + 1] for i in range(4)):
        continue
    r = evalua(th, N)
    if r is None:
        continue
    o, cr = r
    c = costo(o, cr)
    if c < best2[0]:
        best2 = (c, th, o, cr)
C, TH, O, CR = best2
print("  etapa 2: refinado  %s   costo %.5f   cruces mensuales %d de %d posibles" % (
    ' | '.join(map(str, TH)), C, CR, 5 * len(MESES)))


def reporte(x, lab, con_rd=True):
    bnd = [MX + 1] + list(TH) + [0]
    g = np.full(len(x), NG - 1, dtype=int)
    for i in range(len(TH) - 1, -1, -1):
        g[x.score.values >= TH[i]] = i
    print("\n  %s   N=%s" % (lab, f"{len(x):,}"))
    print("    G      n      %N     apetito   RD obs    IC95                    desvio     veredicto")
    ok = 0
    out = []
    for gi, nm in enumerate(NOM):
        m = g == gi
        n = int(m.sum())
        if n == 0:
            print("    %-4s      0" % nm); continue
        pdm = float(x.pd_pit.values[m].mean())
        ap = APT[gi] if gi < len(APT) else np.nan
        if con_rd:
            d = int(x[TARGET_COL].values[m].sum()); rd = d / n; l, h = J(d, n)
            v = 'ALCANZADO' if (ap == ap and l <= ap <= h) else ('NO' if ap == ap else '-')
            ok += v == 'ALCANZADO'
            print("    %-4s %6s  %5.1f%%  %s  %7.4f%%  [%6.4f%%, %7.4f%%]  %s   %s" % (
                nm, f"{n:,}", 1e2 * m.mean(), ('%6.2f%%' % (1e2 * ap)) if ap == ap else '     -',
                1e2 * rd, 1e2 * l, 1e2 * h,
                ('%+6.0f bps' % (1e4 * (rd - ap))) if ap == ap else '          ', v))
            out.append({'G': nm, 'n': n, 'pct': n / len(x), 'pd': pdm, 'rd': rd,
                        'apt': None if ap != ap else ap, 'ci_lo': l, 'ci_hi': h, 'ver': v})
        else:
            print("    %-4s %6s  %5.1f%%  %s  %7.4f%%  (PD, sin mora madura)" % (
                nm, f"{n:,}", 1e2 * m.mean(), ('%6.2f%%' % (1e2 * ap)) if ap == ap else '     -', 1e2 * pdm))
            out.append({'G': nm, 'n': n, 'pct': n / len(x), 'pd': pdm})
    if con_rd:
        print("    -> %d de 5 apetitos dentro del IC" % ok)
    return ok, out


ok_fit, o_fit = reporte(FIT, 'AJUSTE %s-%s' % (FIT_INI, FIT_FIN))
ok_oot, o_oot = reporte(OOT, 'OOT %s-%s  (no visto por el optimizador)' % (OOT_INI, OOT_FIN))
_, o_z2 = reporte(Z2, 'Z2 %s-202605  (aplicacion)' % '202507', con_rd=False)

print("\n  CRUCES MENSUALES, ajuste y OOT")
allm = f[f.codmes.between(FIT_INI, OOT_FIN) & f[TARGET_COL].notna()].copy()
g = np.full(len(allm), NG - 1, dtype=int)
for i in range(len(TH) - 1, -1, -1):
    g[allm.score.values >= TH[i]] = i
allm['G'] = [NOM[i] for i in g]
r = allm.pivot_table(index='codmes', columns='G', values=TARGET_COL, aggfunc='mean').reindex(columns=NOM)
print("    codmes   " + "  ".join("%7s" % n for n in NOM) + "   cruces   tramo")
tf = to = 0
for cm in r.index:
    v = [z for z in r.loc[cm].values if z == z]
    cr = sum(1 for i in range(len(v) - 1) if v[i] >= v[i + 1])
    tr = 'ajuste' if cm <= FIT_FIN else 'OOT'
    if tr == 'ajuste':
        tf += cr
    else:
        to += cr
    print("    %s   " % cm + "  ".join(("%6.2f%%" % (1e2 * z)) if z == z else "    n/d" for z in r.loc[cm].values)
          + "     %d     %s" % (cr, tr))
print("    cruces: %d en el ajuste (%d meses), %d en el OOT (%d meses)" % (
    tf, len(MESES), to, len(r) - len(MESES)))

json.dump({'ventana_ajuste': [FIT_INI, FIT_FIN], 'oot': [OOT_INI, OOT_FIN],
           'umbrales': [int(t) for t in TH], 'apetitos': APT,
           'monotonia': 'mensual', 'w_g5': W_G5, 'w_cruce': W_CRUCE,
           'cruces_ajuste': int(tf), 'cruces_oot': int(to),
           'apetitos_ok_ajuste': int(ok_fit), 'apetitos_ok_oot': int(ok_oot),
           'grupos_ajuste': o_fit, 'grupos_oot': o_oot, 'grupos_z2': o_z2},
          open(PATHS['json'] / 'puntos_corte_v2.json', 'w'), indent=2, default=float)
print("\n  export: puntos_corte_v2.json")
