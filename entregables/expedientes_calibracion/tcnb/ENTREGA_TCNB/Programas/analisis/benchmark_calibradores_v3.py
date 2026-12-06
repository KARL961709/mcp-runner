# -*- coding: utf-8 -*-
"""
BENCHMARK DE CALIBRADORES v3 — TC No Bancarizado

Que agrega sobre v2
    1. Mas familias: temperature scaling, binning por histograma, spline logistico,
       y la variante de Beta con b forzado a 0 (que es a lo que degenera en N2/N3).
    2. INTERVALOS sobre las diferencias. En v2 Beta ganaba el ECE por 0.0003 contra
       la isotonica; sin IC eso no es un resultado, es ruido.
    3. Metrica de nivel separada de metrica de forma: la calibracion entregada fija
       el nivel con el ancla, asi que comparar calibradores por su EC mide otra cosa.

Particion TEMPORAL: train 202303-202410, test 202411-202506. Ajuste POR NODO.
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import KFold

warnings.filterwarnings("ignore")
_PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT / 'src'))
from config import (RANDOM_SEED, PATHS, TARGET_COL, SCORE_COL, SEG_COL, SEG_VALUES,
                    BREAK_CODMES)

rng = np.random.default_rng(RANDOM_SEED)
EPS = 1e-6
lg = lambda p: np.log(np.clip(p, EPS, 1 - EPS) / (1 - np.clip(p, EPS, 1 - EPS)))
gini = lambda y, p: float(2 * roc_auc_score(y, p) - 1)
brier = lambda y, p: float(np.mean((np.asarray(y, float) - p) ** 2))


def ece(y, p, k=10):
    q = pd.qcut(pd.Series(p).rank(method='first'), k, labels=False)
    d = pd.DataFrame({'y': np.asarray(y, float), 'p': p, 'q': q})
    g = d.groupby('q').agg(n=('y', 'size'), obs=('y', 'mean'), pre=('p', 'mean'))
    return float((g.n * (g.obs - g.pre).abs()).sum() / g.n.sum())


def slope(y, p):
    d = pd.DataFrame({'y': np.asarray(y, float), 'p': p})
    d['q'] = pd.qcut(d.p.rank(method='first'), 10, labels=False)
    g = d.groupby('q').agg(obs=('y', 'mean'), pre=('p', 'mean'))
    g = g[(g.obs > 0) & (g.obs < 1)]
    if len(g) < 4:
        return np.nan
    A = np.vstack([np.ones(len(g)), lg(g.pre.values)]).T
    return float(np.linalg.lstsq(A, lg(g.obs.values), rcond=None)[0][1])


def logloss(y, p):
    p = np.clip(p, EPS, 1 - EPS)
    y = np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


# ---------------- familias ----------------
def f_platt(p, y):
    m = LogisticRegression(solver='lbfgs', max_iter=3000).fit(lg(p).reshape(-1, 1), y)
    return lambda q: m.predict_proba(lg(q).reshape(-1, 1))[:, 1]


def f_temp(p, y):
    """temperature scaling: solo pendiente, sin intercepto. 1 parametro."""
    m = LogisticRegression(solver='lbfgs', max_iter=3000, fit_intercept=False)
    m.fit(lg(p).reshape(-1, 1), y)
    return lambda q: m.predict_proba(lg(q).reshape(-1, 1))[:, 1]


def f_beta(p, y):
    """Kull 2017 completo: 3 parametros (a, b, m)."""
    pc = np.clip(p, EPS, 1 - EPS)
    X = np.column_stack([np.log(pc), -np.log(1 - pc)])
    m = LogisticRegression(solver='lbfgs', max_iter=3000).fit(X, y)
    return lambda q: m.predict_proba(np.column_stack(
        [np.log(np.clip(q, EPS, 1 - EPS)), -np.log(1 - np.clip(q, EPS, 1 - EPS))]))[:, 1]


def f_beta_b0(p, y):
    """Beta con b=0, que es a lo que degenera en N2 y N3. 2 parametros."""
    pc = np.clip(p, EPS, 1 - EPS)
    m = LogisticRegression(solver='lbfgs', max_iter=3000).fit(np.log(pc).reshape(-1, 1), y)
    return lambda q: m.predict_proba(np.log(np.clip(q, EPS, 1 - EPS)).reshape(-1, 1))[:, 1]


def f_iso(p, y):
    m = IsotonicRegression(out_of_bounds='clip', y_min=EPS, y_max=1 - EPS).fit(p, y)
    return lambda q: m.predict(q)


def f_iso_cv(p, y, k=5):
    kf = KFold(n_splits=k, shuffle=True, random_state=RANDOM_SEED)
    ms = [IsotonicRegression(out_of_bounds='clip', y_min=EPS, y_max=1 - EPS).fit(p[tr], y[tr])
          for tr, _ in kf.split(p)]
    return lambda q: np.mean([m.predict(q) for m in ms], axis=0)


def f_bin(p, y, k=20):
    """binning por histograma de igual masa. No parametrico, mas grueso que la isotonica."""
    b = np.quantile(p, np.linspace(0, 1, k + 1))
    b[0] -= 1e-9; b[-1] += 1e-9
    idx = np.clip(np.digitize(p, b) - 1, 0, k - 1)
    tasa = np.array([y[idx == j].mean() if (idx == j).sum() > 0 else y.mean() for j in range(k)])
    tasa = np.clip(tasa, EPS, 1 - EPS)
    return lambda q: tasa[np.clip(np.digitize(q, b) - 1, 0, k - 1)]


def f_spline(p, y, k=5):
    """logistica sobre base de splines naturales en logit(p): mas flexible que Platt,
    mas suave que la isotonica."""
    x = lg(p)
    kn = np.quantile(x, np.linspace(0, 1, k + 2)[1:-1])

    def base(v):
        cols = [v]
        d = lambda t: np.maximum(v - t, 0) ** 3
        last = kn[-1]
        for t in kn[:-1]:
            cols.append((d(t) - d(last)) / (last - t) if last != t else np.zeros_like(v))
        return np.column_stack(cols)
    m = LogisticRegression(solver='lbfgs', max_iter=5000).fit(base(x), y)
    return lambda q: m.predict_proba(base(lg(q)))[:, 1]


CAL = [('raw', None, 0), ('temperature', f_temp, 1), ('platt', f_platt, 2),
       ('beta_b0', f_beta_b0, 2), ('betacal', f_beta, 3), ('spline', f_spline, 6),
       ('binning20', f_bin, 20), ('isotonica', f_iso, None), ('isotonica_cv', f_iso_cv, None)]

z1 = pd.read_parquet(PATHS['parquets'] / 'z1.parquet')
z1['codmes'] = z1['codmes'].astype(str)
z1 = z1[z1[TARGET_COL].notna() & z1[SCORE_COL].notna()].copy()
TR, TE = z1[z1.codmes < BREAK_CODMES], z1[z1.codmes >= BREAK_CODMES]
print("=" * 100)
print("  BENCHMARK v3 — particion temporal, ajuste por nodo")
print("=" * 100)
print("  train %s-%s  n=%s  mora %.4f%%   |   test %s-%s  n=%s  mora %.4f%%" % (
    TR.codmes.min(), TR.codmes.max(), f"{len(TR):,}", 1e2 * TR[TARGET_COL].mean(),
    TE.codmes.min(), TE.codmes.max(), f"{len(TE):,}", 1e2 * TE[TARGET_COL].mean()))
print()


def predice(fit):
    ptr, pte = np.zeros(len(TR)), np.zeros(len(TE))
    for seg in SEG_VALUES:
        mtr = (TR[SEG_COL] == seg).values
        mte = (TE[SEG_COL] == seg).values
        if mtr.sum() == 0:
            continue
        a, ya, b = TR.loc[mtr, SCORE_COL].values, TR.loc[mtr, TARGET_COL].values.astype(float), TE.loc[mte, SCORE_COL].values
        if fit is None:
            ptr[mtr], pte[mte] = a, b
        else:
            f = fit(a, ya)
            ptr[mtr], pte[mte] = f(a), f(b)
    return ptr, pte


P = {}
filas = []
for nom, fit, npar in CAL:
    ptr, pte = predice(fit)
    P[nom] = pte
    for et, sub, pr in [('train', TR, ptr), ('TEST', TE, pte)]:
        y = sub[TARGET_COL].values.astype(float)
        filas.append(dict(cal=nom, par=npar, etapa=et, gini=gini(y, pr), brier=brier(y, pr),
                          ece=ece(y, pr), logloss=logloss(y, pr), slope=slope(y, pr)))
R = pd.DataFrame(filas)
for et in ['train', 'TEST']:
    print("  %s" % et)
    print("    calibrador      par     Gini      Brier      ECE       logloss    slope")
    for _, x in R[R.etapa == et].iterrows():
        print("    %-14s %4s   %.4f   %.6f   %.5f   %.6f   %6.3f" % (
            x.cal, x.par if x.par == x.par else 'np', x.gini, x.brier, x.ece, x.logloss, x.slope))
    print()

# ---------------- IC sobre las diferencias contra betacal ----------------
yte = TE[TARGET_COL].values.astype(float)
n = len(yte)
B = 500
print("  DIFERENCIA CONTRA BETACAL EN EL TEST, con IC95 bootstrap (%d rep)" % B)
print("    calibrador      d.ECE      IC95                d.logloss   IC95              gana?")
base = P['betacal']
for nom, _, _ in CAL:
    if nom == 'betacal':
        continue
    d_e, d_l = [], []
    for _ in range(B):
        i = rng.integers(0, n, n)
        if yte[i].sum() < 10:
            continue
        d_e.append(ece(yte[i], P[nom][i]) - ece(yte[i], base[i]))
        d_l.append(logloss(yte[i], P[nom][i]) - logloss(yte[i], base[i]))
    le, he = np.percentile(d_e, [2.5, 97.5])
    ll, hl = np.percentile(d_l, [2.5, 97.5])
    v = 'BETACAL' if le > 0 else (nom.upper() if he < 0 else 'empate')
    print("    %-14s %+.5f  [%+.5f, %+.5f]   %+.6f  [%+.6f, %+.6f]   %s" % (
        nom, np.mean(d_e), le, he, np.mean(d_l), ll, hl, v))
print()
print("  (d > 0 significa que betacal es MEJOR. 'empate' = el IC95 cruza cero.)")

R.to_csv(PATHS['csv'] / 'benchmark_calibradores_v3.csv', index=False)
with open(PATHS['json'] / 'benchmark_calibradores_v3.json', 'w') as f:
    json.dump({'particion': 'temporal', 'train': [TR.codmes.min(), TR.codmes.max()],
               'test': [TE.codmes.min(), TE.codmes.max()], 'n_boot': B,
               'resultados': R.to_dict('records')}, f, indent=2)
print("  export: benchmark_calibradores_v3.csv/.json")
