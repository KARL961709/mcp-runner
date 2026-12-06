# -*- coding: utf-8 -*-
"""EMBUDO REAL sobre el pool BCRP, para TC No Bancarizado.

El script macro_selection_f1_f8.py nunca se adapto: su cabecera dice
"Reenganche IBK" y su json sale con 0 sobrevivientes y ranking vacio. Aca se
corre el embudo contra el objetivo correcto de ESTE producto, que es el ciclo
comun del panel de 5 entidades, y se cuenta cuantas caen en cada paso.

Al final va el test que decide si el ganador del barrido significa algo:
permutacion por desplazamiento circular. Desplazar la serie objetivo rompe la
relacion temporal pero conserva autocorrelacion y tendencia, asi que el maximo
del nulo dice cuanto se consigue POR AZAR barriendo 37 mil columnas.
"""
import json

import numpy as np
import pandas as pd
from scipy.stats import norm, spearmanr

P = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/TCNOBANK/ENTREGA_TCNB"
S = r"C:/Users/CARLOS/AppData/Local/Temp/claude/C--Users-CARLOS/e3d2ba34-0d7e-4ad9-bafb-cb35ca25c351/scratchpad"
rng = np.random.default_rng(202608)

# ---- objetivo: el ciclo comun del panel ----
w = pd.read_csv(S + "/rd_ssff.csv", dtype={'codmes_mrm': str}).set_index('codmes_mrm')
zp = pd.DataFrame(norm.ppf(w.values), index=w.index, columns=w.columns)
ciclo = (zp - zp.mean()).mean(axis=1)

pool = pd.read_parquet(P + "/Data/macro_bcrp_v2.parquet")
pool['codmes'] = pool.codmes.astype(str)
pool = pool.set_index('codmes')
T = [t for t in ciclo.index if t in pool.index]
y = ciclo.loc[T].values
X = pool.loc[T]
N0 = X.shape[1]
print("=" * 78)
print("  EMBUDO SOBRE EL POOL BCRP  ·  objetivo = ciclo comun de las 5 entidades")
print("=" * 78)
print("  meses de solape: %d  (%s a %s)" % (len(T), T[0], T[-1]))
print()
FUN = []


def paso(nombre, mask, detalle):
    n = int(mask.sum())
    FUN.append({'paso': nombre, 'quedan': n, 'detalle': detalle})
    print("  %-34s quedan %6s   %s" % (nombre, f"{n:,}", detalle))
    return n


print("  %-34s quedan %6s   %s" % ('F0  pool completo', f"{N0:,}",
                                   'series BCRP x transformacion x rezago 0..6'))
FUN.append({'paso': 'F0  pool completo', 'quedan': N0,
            'detalle': 'series BCRP x transformacion x rezago 0..6'})

V = X.values.astype(float)
# ---- F2 disponibilidad ----
n_ok = (~np.isnan(V)).sum(axis=0)
sd = np.nanstd(V, axis=0)
m2 = (n_ok >= 0.90 * len(T)) & (sd > 1e-9)
paso('F2  disponibilidad', m2, '>=90% de meses con dato y varianza no nula')

# ---- F3 correlacion y signo ----
Vc = np.where(np.isnan(V), np.nanmean(V, axis=0), V)
yz = (y - y.mean()) / y.std()
Xz = (Vc - Vc.mean(axis=0)) / np.where(sd > 1e-9, sd, 1)
r = (Xz * yz[:, None]).mean(axis=0)
m3 = m2 & (np.abs(r) >= 0.45)
paso('F3  correlacion |r| >= 0.45', m3, 'contra el ciclo, Pearson')

idx3 = np.where(m3)[0]
rs = np.array([spearmanr(Vc[:, j], y).statistic for j in idx3])
m3b = np.zeros(N0, bool)
m3b[idx3[np.abs(rs) >= 0.40]] = True
paso('F3b Spearman |rs| >= 0.40', m3b, 'la relacion no depende de la forma')

# ---- F7 robustez temporal: mismo signo y magnitud comparable en las mitades ----
h = len(T) // 2
idx = np.where(m3b)[0]
ra = np.array([np.corrcoef(Vc[:h, j], y[:h])[0, 1] for j in idx])
rb = np.array([np.corrcoef(Vc[h:, j], y[h:])[0, 1] for j in idx])
keep = (np.sign(ra) == np.sign(rb))
m7 = np.zeros(N0, bool); m7[idx[keep]] = True
paso('F7  mismo signo en las 2 mitades', m7, 'una relacion de un solo tramo no proyecta')

idx = np.where(m7)[0]
ra = np.array([np.corrcoef(Vc[:h, j], y[:h])[0, 1] for j in idx])
rb = np.array([np.corrcoef(Vc[h:, j], y[h:])[0, 1] for j in idx])
razon = np.abs(ra) / np.maximum(np.abs(rb), 1e-9)
keep = (razon >= 0.33) & (razon <= 3.0)
m7b = np.zeros(N0, bool); m7b[idx[keep]] = True
paso('F7b razon entre mitades en [0.33, 3]', m7b, 'solo el signo deja pasar 20x de diferencia')

# ---- F8 estabilidad de regimen ----
REG = {'subida': ('202101', '202212'), 'bajada': ('202301', T[-1])}
idx = np.where(m7b)[0]
keep = np.ones(len(idx), bool)
for a, b in REG.values():
    s = [k for k, t in enumerate(T) if a <= t <= b]
    rr = np.array([np.corrcoef(Vc[s, j], y[s])[0, 1] for j in idx])
    keep &= (rr ** 2 >= 0.45)
m8 = np.zeros(N0, bool); m8[idx[keep]] = True
paso('F8  R2 >= 0.45 en subida Y bajada', m8, 'el gate decisivo del framework')

sob = list(X.columns[m8])
print()
print("  SOBREVIVEN: %s" % f"{len(sob):,}")
best = None
if sob:
    rr = {c: float(np.corrcoef(Vc[:, list(X.columns).index(c)], y)[0, 1]) for c in sob}
    top = sorted(rr.items(), key=lambda kv: -abs(kv[1]))[:8]
    for c, v in top:
        print("    %-34s r = %+.4f" % (c, v))
    best = abs(top[0][1])

# ---- el test que decide si eso significa algo ----
print()
print("=" * 78)
print("  TEST DE PERMUTACION POR DESPLAZAMIENTO CIRCULAR")
print("=" * 78)
NP_ = 300
maxnull = []
for _ in range(NP_):
    k = int(rng.integers(3, len(T) - 3))
    ysh = np.roll(y, k)
    yzs = (ysh - ysh.mean()) / ysh.std()
    rn = np.abs((Xz[:, m2] * yzs[:, None]).mean(axis=0))
    maxnull.append(np.nanmax(rn))
maxnull = np.array(maxnull)
robs = float(np.nanmax(np.abs(r[m2])))
pv = float((maxnull >= robs).mean())
print("  mejor |r| observado barriendo %s columnas : %.4f" % (f"{int(m2.sum()):,}", robs))
print("  mejor |r| que da el AZAR (media de %d desplazamientos): %.4f" % (NP_, maxnull.mean()))
print("  percentil del observado dentro del nulo: %.0f     p = %.3f" % (
    1e2 * (maxnull < robs).mean(), pv))
print()
if pv > 0.10:
    print("  -> El ganador del barrido NO se distingue del azar. Barrer 37 mil columnas")
    print("     contra 60 meses encuentra correlaciones altas aunque no haya relacion.")
    print("     Por eso el champion NO sale del barrido: sale de elegir UNA variable")
    print("     por economia y validarla en el panel.")
json.dump({'objetivo': 'ciclo comun panel 5 entidades', 'n_meses': len(T),
           'funnel': FUN, 'sobreviven': len(sob), 'top': sob[:20],
           'permutacion': {'n': NP_, 'r_obs': robs, 'r_null_medio': float(maxnull.mean()),
                           'percentil': float(1e2 * (maxnull < robs).mean()), 'p': pv}},
          open(S + "/embudo.json", "w"), indent=2)
print("\n  -> embudo.json")
