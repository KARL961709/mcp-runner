# -*- coding: utf-8 -*-
"""Existe una escala que no cruce NI en SS.FF. sin BCP NI en IBK sola?

Doble restriccion: cero cruces mensuales en las dos poblaciones, IC95 disjuntos
entre bines contiguos en las dos, y un minimo de poblacion en las dos.
"""
import warnings

import numpy as np
import pandas as pd
from scipy.stats import beta as bdist

warnings.filterwarnings('ignore')
J = lambda dd, n: (float(bdist.ppf(.025, dd + .5, n - dd + .5)),
                   float(bdist.ppf(.975, dd + .5, n - dd + .5)))
S = (r"C:/Users/CARLOS/AppData/Local/Temp/claude/C--Users-CARLOS/"
     r"e3d2ba34-0d7e-4ad9-bafb-cb35ca25c351/scratchpad")
FULL = pd.read_pickle(S + '/_pob.pkl')
IBK = FULL[FULL.entidad == '00002'].copy()
MES = sorted(FULL.codmes.unique())
NM = len(MES)
MX = int(FULL.score.max())
MIN_PCT = 0.04
MIN_MES = 60          # clientes por bin y mes en IBK: por debajo, la RD mensual es ruido


def acum(d):
    cnt = np.bincount(d.score.values, minlength=MX + 1).astype(float)
    bad = np.bincount(d.score.values, weights=d.target_12m.values.astype(float),
                      minlength=MX + 1)
    return cnt, bad


SCall = np.array([s for s in range(MX, -1, -1)])
cF, bF = acum(FULL); cI, bI = acum(IBK)
SC = np.array([s for s in range(MX, -1, -1) if cF[s] > 0])
K = len(SC)
CNF = np.concatenate([[0.], np.cumsum(cF[SC])]); CBF = np.concatenate([[0.], np.cumsum(bF[SC])])
CNI = np.concatenate([[0.], np.cumsum(cI[SC])]); CBI = np.concatenate([[0.], np.cumsum(bI[SC])])
MF = np.zeros((NM, K + 1)); DF = np.zeros((NM, K + 1))
MI = np.zeros((NM, K + 1)); DI = np.zeros((NM, K + 1))
for t, cm in enumerate(MES):
    x = FULL[FULL.codmes == cm]; y = IBK[IBK.codmes == cm]
    for src, CN_, CB_ in ((x, MF, DF), (y, MI, DI)):
        c = np.bincount(src.score.values, minlength=MX + 1).astype(float)
        b = np.bincount(src.score.values, weights=src.target_12m.values.astype(float),
                        minlength=MX + 1)
        CN_[t, 1:] = np.cumsum(c[SC]); CB_[t, 1:] = np.cumsum(b[SC])

G = sorted(set([0] + [int(np.searchsorted(CNF, q * len(FULL)))
                      for q in np.linspace(.004, .996, 100)] + [K]))
NG = len(G)
NF, NI = len(FULL), len(IBK)
_c = {}


def tam_ok(i, j):
    nf = CNF[G[j]] - CNF[G[i]]; ni = CNI[G[j]] - CNI[G[i]]
    if nf < MIN_PCT * NF or ni < MIN_PCT * NI:
        return False
    for t in range(NM):                      # y en IBK, mes a mes
        if MI[t, G[j]] - MI[t, G[i]] < MIN_MES:
            return False
    return True


def ci(i, j, CN_, CB_):
    k = (i, j, id(CN_))
    if k not in _c:
        n = CN_[G[j]] - CN_[G[i]]; b = CB_[G[j]] - CB_[G[i]]
        _c[k] = J(int(round(b)), int(round(n)))
    return _c[k]


def gap(i, j, k):
    """separacion valida en LAS DOS poblaciones y sin cruces en ninguna"""
    g = []
    for CN_, CB_ in ((CNF, CBF), (CNI, CBI)):
        a1, b1 = ci(i, j, CN_, CB_); a2, b2 = ci(j, k, CN_, CB_)
        if b1 >= a2:
            return None
        g.append(a2 - b1)
    for Mx, Dx in ((MF, DF), (MI, DI)):
        for t in range(NM):
            n1 = Mx[t, G[j]] - Mx[t, G[i]]; d1 = Dx[t, G[j]] - Dx[t, G[i]]
            n2 = Mx[t, G[k]] - Mx[t, G[j]]; d2 = Dx[t, G[k]] - Dx[t, G[j]]
            if n1 <= 0 or n2 <= 0:
                continue
            if d1 / n1 >= d2 / n2:
                return None
    return min(g)


def resuelve(NB):
    NEG = -1.0
    dp = np.full((NB + 1, NG, NG), NEG); nx = np.full((NB + 1, NG, NG), -1, dtype=int)
    for i in range(NG):
        for j in range(i + 1, NG):
            if tam_ok(i, j) and G[j] == K:
                dp[1, i, j] = 1e9
    for b in range(2, NB + 1):
        for i in range(NG - 1, -1, -1):
            for j in range(i + 1, NG):
                if not tam_ok(i, j):
                    continue
                bb, bk = NEG, -1
                for k in range(j + 1, NG):
                    if dp[b - 1, j, k] <= NEG or not tam_ok(j, k):
                        continue
                    gg = gap(i, j, k)
                    if gg is None:
                        continue
                    v = min(gg, dp[b - 1, j, k])
                    if v > bb:
                        bb, bk = v, k
                if bb > NEG:
                    dp[b, i, j] = bb; nx[b, i, j] = bk
    cand = [(dp[NB, 0, j], j) for j in range(1, NG) if dp[NB, 0, j] > NEG]
    if not cand:
        return None
    v, j = max(cand)
    i, b, cuts = 0, NB, [G[0], G[j]]
    while nx[b, i, j] != -1:
        i, j, b = j, nx[b, i, j], b - 1
        cuts.append(G[j])
    return v, cuts


def cruces(th, d):
    nb = len(th) + 1
    g = np.full(len(d), nb - 1, dtype=int)
    for i in range(len(th) - 1, -1, -1):
        g[d.score.values >= th[i]] = i
    x = d.assign(G=g)
    r = x.pivot_table(index='codmes', columns='G', values='target_12m',
                      aggfunc='mean').reindex(columns=range(nb))
    t = 0
    for cm in r.index:
        v = r.loc[cm].values
        t += sum(1 for i in range(nb - 1)
                 if v[i] == v[i] and v[i + 1] == v[i + 1] and v[i] >= v[i + 1])
    return t


print("=" * 96)
print("  ESCALAS QUE NO CRUZAN NI EN SS.FF. SIN BCP NI EN IBK")
print("  min %.0f%% de cada poblacion, min %d clientes por bin y mes en IBK" % (
    1e2 * MIN_PCT, MIN_MES))
print("=" * 96)
print("  bines   sep. minima   cruces SSFF   cruces IBK   umbrales")
MEJOR = None
for NB in range(3, 11):
    r = resuelve(NB)
    if r is None:
        print("   %2d      sin solucion factible" % NB)
        continue
    v, cuts = r
    TH = [int(SC[c - 1]) for c in cuts[1:-1]]
    a, b = cruces(TH, FULL), cruces(TH, IBK)
    print("   %2d      %6.3f pp        %2d           %2d        %s" % (
        NB, 1e2 * v, a, b, " | ".join(map(str, TH))))
    if a == 0 and b == 0:
        MEJOR = (NB, v, TH)
print()
if MEJOR is None:
    print("  NO EXISTE ninguna escala que cumpla las dos condiciones con estas restricciones.")
else:
    NB, v, TH = MEJOR
    print("=" * 96)
    print("  LA MAS FINA QUE CUMPLE LAS DOS: %d bines   ·   separacion minima %.3f pp" % (
        NB, 1e2 * v))
    print("  umbrales: %s" % " | ".join(map(str, TH)))
    print("=" * 96)
    for lab, d in (('SS.FF. sin BCP', FULL), ('IBK sola', IBK)):
        g = np.full(len(d), NB - 1, dtype=int)
        for i in range(len(TH) - 1, -1, -1):
            g[d.score.values >= TH[i]] = i
        print()
        print("  %s   n=%s" % (lab, f"{len(d):,}"))
        print("    bin  puntaje       n      %N     RD 12m     IC95              n min/mes")
        for b2 in range(NB):
            m = g == b2
            n = int(m.sum()); dd = int(d.target_12m.values[m].sum())
            a2, c2 = J(dd, n)
            nmes = int(d.assign(G=g)[m].groupby('codmes').size().min())
            print("    %2d   %4d-%-4d %8s  %5.1f%%   %7.3f%%  [%6.3f%%,%7.3f%%]   %5d" % (
                b2 + 1, TH[b2] if b2 < len(TH) else 0,
                MX if b2 == 0 else TH[b2 - 1] - 1, f"{n:,}", 1e2 * n / len(d),
                1e2 * dd / n, 1e2 * a2, 1e2 * c2, nmes))
    np.save(S + '/_th6.npy', np.array(TH))
    print()
    print("  guardado _th6.npy")
