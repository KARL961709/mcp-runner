# -*- coding: utf-8 -*-
"""APETITO SOBRE SS.FF., GRUPOS CORRECTOS EN IBK.

Objetivo:  maximizar cuantos apetitos caen dentro del IC95 sobre SS.FF.
Restriccion: en IBK la escala tiene que ordenar y NO cruzarse en ningun mes.
             Tambien se exige no cruzarse en SS.FF., minimo de tamano en las dos
             y monotonia del pooled en las dos.

Un bin puede cubrir varios apetitos contiguos: su objetivo es el promedio
ponderado por la poblacion de SS.FF., que es donde se definio la escalera.
"""
import sys
import warnings

import numpy as np
import pandas as pd
from scipy.stats import beta as bdist

warnings.filterwarnings('ignore')
sys.setrecursionlimit(20000)
J = lambda dd, n: (float(bdist.ppf(.025, dd + .5, n - dd + .5)),
                   float(bdist.ppf(.975, dd + .5, n - dd + .5)))
S = (r"C:/Users/CARLOS/AppData/Local/Temp/claude/C--Users-CARLOS/"
     r"e3d2ba34-0d7e-4ad9-bafb-cb35ca25c351/scratchpad")
FULL = pd.read_pickle(S + '/_pob.pkl')
IBK = FULL[FULL.entidad == '00002'].copy()
MX = int(FULL.score.max())
MES = sorted(FULL.codmes.unique()); NM = len(MES)
APT = [1.8, 4.7, 5.6, 7.8, 8.8, 12.8, 16.1, 18.8, 25.1, 33.5]
NA = len(APT)
MIN_PCT = 0.02
MIN_MES_IBK = 40          # por debajo de esto la RD mensual de IBK es ruido puro


def cum(d):
    c = np.bincount(d.score.values, minlength=MX + 1).astype(float)
    b = np.bincount(d.score.values, weights=d.target_12m.values.astype(float), minlength=MX + 1)
    return c, b


SC = np.array([s for s in range(MX, -1, -1)]); K = len(SC)
cF, bF = cum(FULL); cI, bI = cum(IBK)
CNF = np.concatenate([[0.], np.cumsum(cF[SC])]); CBF = np.concatenate([[0.], np.cumsum(bF[SC])])
CNI = np.concatenate([[0.], np.cumsum(cI[SC])]); CBI = np.concatenate([[0.], np.cumsum(bI[SC])])
MFn = np.zeros((NM, K + 1)); MFd = np.zeros((NM, K + 1))
MIn = np.zeros((NM, K + 1)); MId = np.zeros((NM, K + 1))
for t, cm in enumerate(MES):
    for src, Cn, Cd in ((FULL[FULL.codmes == cm], MFn, MFd), (IBK[IBK.codmes == cm], MIn, MId)):
        c = np.bincount(src.score.values, minlength=MX + 1).astype(float)
        b = np.bincount(src.score.values, weights=src.target_12m.values.astype(float),
                        minlength=MX + 1)
        Cn[t, 1:] = np.cumsum(c[SC]); Cd[t, 1:] = np.cumsum(b[SC])
NF, NI = len(FULL), len(IBK)
G = sorted(set([0] + [int(np.searchsorted(CNF, q * NF)) for q in np.linspace(.004, .996, 120)] + [K]))
NG = len(G)

TH1 = list(np.load(S + '/_th1.npy'))
g1 = np.full(len(FULL), NA - 1, dtype=int)
for t in range(len(TH1) - 1, -1, -1):
    g1[FULL.score.values >= TH1[t]] = t
W = np.array([max(1, int((g1 == b).sum())) for b in range(NA)], dtype=float)

_d = {}


def datos(i, j):
    if (i, j) in _d:
        return _d[(i, j)]
    nf = CNF[G[j]] - CNF[G[i]]; ni = CNI[G[j]] - CNI[G[i]]
    r = None
    if nf >= MIN_PCT * NF and ni >= MIN_PCT * NI:
        if all(MIn[t, G[j]] - MIn[t, G[i]] >= MIN_MES_IBK for t in range(NM)):
            df = CBF[G[j]] - CBF[G[i]]; di = CBI[G[j]] - CBI[G[i]]
            r = dict(nf=nf, ni=ni, df=df, di=di, rf=df / nf, ri=di / ni,
                     cif=J(int(round(df)), int(round(nf))))
    _d[(i, j)] = r
    return r


_f = {}


TOL = 0        # cruces mensuales tolerados por frontera EN IBK


def frontera(i, j, k):
    """ordena en las dos; cero cruces en SS.FF. y a lo sumo TOL en IBK"""
    key = (i, j, k)
    if key in _f:
        return _f[key]
    a, b = datos(i, j), datos(j, k)
    ok = False
    if a is not None and b is not None and a['rf'] < b['rf'] and a['ri'] < b['ri']:
        ok = True
        for Cn, Cd, lim in ((MFn, MFd, 0), (MIn, MId, TOL)):
            c = 0
            for t in range(NM):
                n1 = Cn[t, G[j]] - Cn[t, G[i]]; d1 = Cd[t, G[j]] - Cd[t, G[i]]
                n2 = Cn[t, G[k]] - Cn[t, G[j]]; d2 = Cd[t, G[k]] - Cd[t, G[j]]
                if n1 <= 0 or n2 <= 0:
                    continue
                if d1 / n1 >= d2 / n2:
                    c += 1
                    if c > lim:
                        ok = False; break
            if not ok:
                break
    _f[key] = ok
    return ok


memo = {}


def resolver(a, i, prev):
    """cubre los apetitos a..NA-1 desde la posicion i; prev = inicio del bin anterior"""
    if a == NA:
        return (0, 0.0, []) if G[i] == K else None
    key = (a, i, prev)
    if key in memo:
        return memo[key]
    mejor = None
    for c in range(a + 1, NA + 1):
        for j in range(i + 1, NG):
            d = datos(i, j)
            if d is None:
                continue
            if prev is not None and not frontera(prev, i, j):
                continue
            ap = float(np.average(APT[a:c], weights=W[a:c])) / 100.
            ok = d['cif'][0] <= ap <= d['cif'][1]
            dev = abs(ap / d['rf'] - 1)
            sub = resolver(c, j, i)
            if sub is None:
                continue
            cand = (sub[0] + (1 if ok else 0), sub[1] + dev,
                    [(a, c, i, j, ap, ok, dev)] + sub[2])
            if mejor is None or (cand[0], -cand[1]) > (mejor[0], -mejor[1]):
                mejor = cand
    memo[key] = mejor
    return mejor


print("=" * 104)
print("  APETITO SOBRE SS.FF., GRUPOS SIN CRUCE EN IBK")
print("  min %.0f%% de cada poblacion  ·  min %d clientes por bin y mes en IBK" % (
    1e2 * MIN_PCT, MIN_MES_IBK))
print("=" * 104)
r = None
if r is None:
    print("  Sin solucion factible con estas restricciones.")
else:
    nok, dev, tr = r
    TH = [int(SC[G[t[3]] - 1]) for t in tr[:-1]]
    print("  -> %d bines   ·   %d apetitos dentro del IC95 de SS.FF." % (len(tr), nok))
    print("  umbrales: %s" % " | ".join(map(str, TH)))
    print()
    print("   bin  apet.orig  puntaje      apetito |  SS.FF. n       RD      desvio    |  IBK n      RD")
    for k, (a, c, i, j, ap, ok, dv) in enumerate(tr):
        d = datos(i, j)
        et = ("%d" % (a + 1)) if c - a == 1 else ("%d-%d" % (a + 1, c))
        print("   %2d   %-9s %4d-%-4d  %6.2f%% | %8s %7.3f%%  %+7.1f%% %s | %6s %7.3f%%" % (
            k + 1, et, int(SC[G[j] - 1]), int(SC[G[i]]), 1e2 * ap,
            f"{int(d['nf']):,}", 1e2 * d['rf'], 1e2 * (ap / d['rf'] - 1), 'ok' if ok else ' x',
            f"{int(d['ni']):,}", 1e2 * d['ri']))

    def cruces(th, dat):
        nb = len(th) + 1
        g = np.full(len(dat), nb - 1, dtype=int)
        for t in range(len(th) - 1, -1, -1):
            g[dat.score.values >= th[t]] = t
        x = dat.assign(G=g)
        p = x.pivot_table(index='codmes', columns='G', values='target_12m',
                          aggfunc='mean').reindex(columns=range(nb))
        return sum(sum(1 for q in range(nb - 1)
                       if p.loc[cm].values[q] == p.loc[cm].values[q]
                       and p.loc[cm].values[q + 1] == p.loc[cm].values[q + 1]
                       and p.loc[cm].values[q] >= p.loc[cm].values[q + 1]) for cm in p.index)
    print()
    print("   cruces mensuales sobre %d meses:  SS.FF. %d   ·   IBK %d" % (
        NM, cruces(TH, FULL), cruces(TH, IBK)))
    np.save(S + '/_thA.npy', np.array(TH))
    np.save(S + '/_aptA.npy', np.array([1e2 * t[4] for t in tr]))
    print("   guardado _thA.npy y _aptA.npy")
