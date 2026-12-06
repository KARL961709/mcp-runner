# -*- coding: utf-8 -*-
"""La escala OPTIMA por separacion: no la de mas bines, la de bines correctos.

Para cada numero de bines K se busca la particion que maximiza la separacion mas
debil entre contiguos, sujeta a: IC95 disjuntos, cero cruces mensuales y un
minimo de poblacion por bin que los haga operables. Despues se mira donde la
curva se quiebra: agregar un bin mas empieza a costar separacion de golpe.
"""
import warnings

import numpy as np
import pandas as pd
from scipy.stats import beta as bdist

warnings.filterwarnings('ignore')
S = (r"C:/Users/CARLOS/AppData/Local/Temp/claude/C--Users-CARLOS/"
     r"e3d2ba34-0d7e-4ad9-bafb-cb35ca25c351/scratchpad")
J = lambda dd, n: (float(bdist.ppf(.025, dd + .5, n - dd + .5)),
                   float(bdist.ppf(.975, dd + .5, n - dd + .5)))
D = pd.read_pickle(S + '/_pob.pkl')
N = len(D)
MX = int(D.score.max())
MES = sorted(D.codmes.unique())
NM = len(MES)
MIN_PCT = 0.04            # un bin por debajo de 4% no es operable

cnt = np.bincount(D.score.values, minlength=MX + 1).astype(float)
bad = np.bincount(D.score.values, weights=D.target_12m.values.astype(float), minlength=MX + 1)
SC = np.array([s for s in range(MX, -1, -1) if cnt[s] > 0])
K = len(SC)
CN = np.concatenate([[0.], np.cumsum(cnt[SC])])
CB = np.concatenate([[0.], np.cumsum(bad[SC])])
CNm = np.zeros((NM, K + 1)); CBm = np.zeros((NM, K + 1))
for t, cm in enumerate(MES):
    x = D[D.codmes == cm]
    c = np.bincount(x.score.values, minlength=MX + 1).astype(float)
    b = np.bincount(x.score.values, weights=x.target_12m.values.astype(float), minlength=MX + 1)
    CNm[t, 1:] = np.cumsum(c[SC]); CBm[t, 1:] = np.cumsum(b[SC])

G = sorted(set([0] + [int(np.searchsorted(CN, q * N)) for q in np.linspace(.004, .996, 110)] + [K]))
NG = len(G)
MINN = MIN_PCT * N
_ci = {}


def rdi(i, j):
    n = CN[G[j]] - CN[G[i]]; b = CB[G[j]] - CB[G[i]]
    return n, b, (b / n if n > 0 else np.nan)


def ci(i, j):
    if (i, j) not in _ci:
        n, b, _ = rdi(i, j); _ci[(i, j)] = J(int(round(b)), int(round(n)))
    return _ci[(i, j)]


def gap(i, j, k):
    """separacion entre [i,j) y [j,k): None si se tocan los IC o si cruzan algun mes"""
    a1, b1 = ci(i, j); a2, b2 = ci(j, k)
    if b1 >= a2:
        return None
    for t in range(NM):
        n1 = CNm[t, G[j]] - CNm[t, G[i]]; d1 = CBm[t, G[j]] - CBm[t, G[i]]
        n2 = CNm[t, G[k]] - CNm[t, G[j]]; d2 = CBm[t, G[k]] - CBm[t, G[j]]
        if n1 <= 0 or n2 <= 0:
            continue
        if d1 / n1 >= d2 / n2:
            return None
    return a2 - b1


def resuelve(NB):
    """maximiza la separacion MINIMA entre contiguos con exactamente NB bines"""
    NEG = -1.0
    dp = np.full((NB + 1, NG, NG), NEG); nx = np.full((NB + 1, NG, NG), -1, dtype=int)
    for i in range(NG):
        for j in range(i + 1, NG):
            if rdi(i, j)[0] >= MINN and G[j] == K:
                dp[1, i, j] = 1e9
    for b in range(2, NB + 1):
        for i in range(NG - 1, -1, -1):
            for j in range(i + 1, NG):
                if rdi(i, j)[0] < MINN:
                    continue
                bb, bk = NEG, -1
                for k in range(j + 1, NG):
                    if dp[b - 1, j, k] <= NEG or rdi(j, k)[0] < MINN:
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


print("=" * 96)
print("  FRONTERA DE SEPARACION  ·  SS.FF. sin BCP  ·  minimo %.0f%% por bin" % (1e2 * MIN_PCT))
print("=" * 96)
print("  bines   separacion minima   umbrales")
RES = {}
for NB in range(4, 13):
    r = resuelve(NB)
    if r is None:
        print("   %2d      sin solucion factible" % NB); continue
    v, cuts = r
    RES[NB] = (v, cuts)
    TH = [int(SC[c - 1]) for c in cuts[1:-1]]
    print("   %2d       %6.3f pp          %s" % (NB, 1e2 * v, " | ".join(map(str, TH))))
print()
ks = sorted(RES)
print("  cuanto cuesta cada bin adicional")
for a, b in zip(ks, ks[1:]):
    d = 1e2 * (RES[a][0] - RES[b][0])
    print("    %2d -> %2d bines:  la separacion minima cae %5.3f pp%s" % (
        a, b, d, "   <-- quiebre" if d > 0.5 else ""))
KOPT = None
for a, b in zip(ks, ks[1:]):
    if 1e2 * (RES[a][0] - RES[b][0]) > 0.5:
        KOPT = a; break
if KOPT is None:
    KOPT = ks[-1]
v, cuts = RES[KOPT]
TH = [int(SC[c - 1]) for c in cuts[1:-1]]
print()
print("=" * 96)
print("  OPTIMA: %d bines   ·   separacion minima %.3f pp" % (KOPT, 1e2 * v))
print("  umbrales: %s" % " | ".join(map(str, TH)))
print("=" * 96)
print("    bin  puntaje       n      %N     RD 12m     IC95              salto")
prev = None
for b in range(len(cuts) - 1):
    p, q = cuts[b], cuts[b + 1]
    n = CN[q] - CN[p]; dd = CB[q] - CB[p]; r = dd / n
    a, c = J(int(round(dd)), int(round(n)))
    print("    %2d   %4d-%-4d %8s  %5.1f%%   %7.3f%%  [%6.3f%%,%7.3f%%]  %s" % (
        b + 1, SC[q - 1], SC[p], f"{int(n):,}", 1e2 * n / N, 1e2 * r, 1e2 * a, 1e2 * c,
        ("%+6.2f pp" % (1e2 * (r - prev))) if prev is not None else "     -"))
    prev = r
np.save(S + '/_th5.npy', np.array(TH))
print()
print("  guardado _th5.npy")
