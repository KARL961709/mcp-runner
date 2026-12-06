# -*- coding: utf-8 -*-
"""
BENCHMARK DE CALIBRADORES — TC No Bancarizado

Por que existe este archivo
    benchmark_calibradores.py (heredado de Reenganche) nunca corria: no esta en
    Ejecutar.py y ademas itera sobre tipo_ingreso_dep, columna que no existe en
    este maestro. O sea que la eleccion de BetaCal nunca se contrasto contra nada.

Que compara
    raw          el score sin calibrar, como piso
    platt        regresion logistica sobre logit(p)          (Platt 1999)
    betacal      Beta calibration                            (Kull et al. 2017)
    isotonica    regresion isotonica, no parametrica         (Zadrozny & Elkan 2002)
    isotonica_cv isotonica con 5 folds, para ver cuanto sobreajusta

Como se compara
    Particion TEMPORAL, no aleatoria: train 202303-202410, test 202411-202506.
    Una particion aleatoria mezclaria cohortes del mismo mes en train y test y
    haria ver a todos los calibradores mejor de lo que son.
    Se ajusta POR NODO, igual que el pipeline.

Metricas
    Gini      discriminacion. Un calibrador monotono NO la puede cambiar; si se
              mueve, el calibrador rompio el orden.
    Brier     error cuadratico medio. Baja con discriminacion Y con calibracion.
    ECE       error de calibracion esperado, 10 bins de igual masa.
    slope     pendiente de la recta logit(obs) ~ logit(pred). 1.0 = perfecto.
    EC        PD media / mora observada - 1, que es la metrica del semaforo.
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
from sklearn.model_selection import KFold

warnings.filterwarnings("ignore")
_PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT / 'src'))
from config import (RANDOM_SEED, PATHS, TARGET_COL, SCORE_COL, SEG_COL, SEG_VALUES,
                    BREAK_CODMES, COHORTE_FIN, COHORTE_INI)

np.random.seed(RANDOM_SEED)
EPS = 1e-6
lg = lambda p: np.log(np.clip(p, EPS, 1 - EPS) / (1 - np.clip(p, EPS, 1 - EPS)))


def gini(y, p):
    o = np.argsort(-p)
    y = np.asarray(y)[o]
    c = np.cumsum(y) / y.sum()
    return float(2 * (np.trapezoid(c, dx=1.0 / len(y)) - 0.5))


def brier(y, p):
    return float(np.mean((np.asarray(y, float) - p) ** 2))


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


def fit_platt(p, y):
    m = LogisticRegression(solver='lbfgs', max_iter=2000)
    m.fit(lg(p).reshape(-1, 1), y)
    return lambda q: m.predict_proba(lg(q).reshape(-1, 1))[:, 1]


def fit_betacal(p, y):
    """Kull 2017: logit(p_cal) = a*log(p) - b*log(1-p) + c"""
    pc = np.clip(p, EPS, 1 - EPS)
    X = np.column_stack([np.log(pc), -np.log(1 - pc)])
    m = LogisticRegression(solver='lbfgs', max_iter=2000)
    m.fit(X, y)

    def f(q):
        qc = np.clip(q, EPS, 1 - EPS)
        return m.predict_proba(np.column_stack([np.log(qc), -np.log(1 - qc)]))[:, 1]
    return f


def fit_iso(p, y):
    m = IsotonicRegression(out_of_bounds='clip', y_min=EPS, y_max=1 - EPS)
    m.fit(p, y)
    return lambda q: m.predict(q)


def fit_iso_cv(p, y, k=5):
    """isotonica promediada sobre k folds: mide cuanto de su ventaja es sobreajuste"""
    kf = KFold(n_splits=k, shuffle=True, random_state=RANDOM_SEED)
    ms = []
    for tr, _ in kf.split(p):
        m = IsotonicRegression(out_of_bounds='clip', y_min=EPS, y_max=1 - EPS)
        m.fit(p[tr], y[tr])
        ms.append(m)
    return lambda q: np.mean([m.predict(q) for m in ms], axis=0)


CAL = {'raw': None, 'platt': fit_platt, 'betacal': fit_betacal,
       'isotonica': fit_iso, 'isotonica_cv': fit_iso_cv}

z1 = pd.read_parquet(PATHS['parquets'] / 'z1.parquet')
z1['codmes'] = z1['codmes'].astype(str)
z1 = z1[z1[TARGET_COL].notna() & z1[SCORE_COL].notna()].copy()
TR = z1[z1.codmes < BREAK_CODMES]
TE = z1[z1.codmes >= BREAK_CODMES]
print("=" * 92)
print("  BENCHMARK DE CALIBRADORES — particion TEMPORAL")
print("=" * 92)
print("  train %s-%s  n=%s  mora %.4f%%" % (TR.codmes.min(), TR.codmes.max(),
      f"{len(TR):,}", 1e2 * TR[TARGET_COL].mean()))
print("  test  %s-%s  n=%s  mora %.4f%%" % (TE.codmes.min(), TE.codmes.max(),
      f"{len(TE):,}", 1e2 * TE[TARGET_COL].mean()))
print()

filas = []
for nombre, fit in CAL.items():
    pred_tr = np.zeros(len(TR))
    pred_te = np.zeros(len(TE))
    for seg in SEG_VALUES:
        mtr = (TR[SEG_COL] == seg).values
        mte = (TE[SEG_COL] == seg).values
        if mtr.sum() == 0:
            continue
        p_tr = TR.loc[mtr, SCORE_COL].values
        y_tr = TR.loc[mtr, TARGET_COL].values.astype(float)
        p_te = TE.loc[mte, SCORE_COL].values
        if fit is None:
            pred_tr[mtr] = p_tr
            pred_te[mte] = p_te
        else:
            f = fit(p_tr, y_tr)
            pred_tr[mtr] = f(p_tr)
            pred_te[mte] = f(p_te)
    for et, sub, pr in [('train', TR, pred_tr), ('TEST', TE, pred_te)]:
        y = sub[TARGET_COL].values.astype(float)
        filas.append(dict(cal=nombre, etapa=et, n=len(sub), gini=gini(y, pr),
                          brier=brier(y, pr), ece=ece(y, pr), slope=slope(y, pr),
                          pd_media=float(pr.mean()), rd=float(y.mean()),
                          ec=float(pr.mean() / y.mean() - 1)))
R = pd.DataFrame(filas)
for et in ['train', 'TEST']:
    print("  %s" % et)
    print("    calibrador      Gini      Brier       ECE      slope     PD media    mora      EC")
    for _, x in R[R.etapa == et].iterrows():
        print("    %-14s %.4f   %.6f   %.5f   %6.3f   %7.4f%%  %7.4f%%  %+7.2f%%" % (
            x.cal, x.gini, x.brier, x.ece, x.slope, 1e2 * x.pd_media, 1e2 * x.rd, 1e2 * x.ec))
    print()

t = R[R.etapa == 'TEST'].set_index('cal')
print("  LECTURA (todo sobre el TEST, que es el regimen vigente)")
g0 = t.loc['raw', 'gini']
print("    discriminacion: %s" % (
    "ningun calibrador la movio, los cinco preservan el orden"
    if (t.gini - g0).abs().max() < 1e-6 else
    "OJO: algun calibrador cambio el Gini, ver la tabla"))
mejor_ece = t.ece.idxmin()
mejor_br = t.brier.idxmin()
mejor_ec = t.ec.abs().idxmin()
print("    mejor ECE:   %-13s (%.5f)   betacal %.5f" % (mejor_ece, t.ece.min(), t.loc['betacal', 'ece']))
print("    mejor Brier: %-13s (%.6f)  betacal %.6f" % (mejor_br, t.brier.min(), t.loc['betacal', 'brier']))
print("    mejor |EC|:  %-13s (%+.2f%%)  betacal %+.2f%%" % (mejor_ec, 1e2 * t.loc[mejor_ec, 'ec'],
                                                            1e2 * t.loc['betacal', 'ec']))
d_iso = R[(R.cal == 'isotonica')].set_index('etapa')
print("    isotonica: ECE train %.5f -> test %.5f  (sobreajuste %+.5f)" % (
    d_iso.loc['train', 'ece'], d_iso.loc['TEST', 'ece'], d_iso.loc['TEST', 'ece'] - d_iso.loc['train', 'ece']))
d_bc = R[(R.cal == 'betacal')].set_index('etapa')
print("    betacal:   ECE train %.5f -> test %.5f  (sobreajuste %+.5f)" % (
    d_bc.loc['train', 'ece'], d_bc.loc['TEST', 'ece'], d_bc.loc['TEST', 'ece'] - d_bc.loc['train', 'ece']))
print()
print("  NOTA: este benchmark mide la FORMA del calibrador, no el nivel. El nivel de la")
print("  entrega lo fija el ancla estandarizada, que ninguno de estos cinco incorpora.")

R.to_csv(PATHS['csv'] / 'benchmark_calibradores.csv', index=False)
out = {'particion': 'temporal', 'train': [TR.codmes.min(), TR.codmes.max()],
       'test': [TE.codmes.min(), TE.codmes.max()],
       'resultados': R.to_dict('records'),
       'gini_invariante': bool((t.gini - g0).abs().max() < 1e-6),
       'mejor_ece_test': mejor_ece, 'mejor_brier_test': mejor_br, 'mejor_ec_test': mejor_ec}
with open(PATHS['json'] / 'benchmark_calibradores.json', 'w') as f:
    json.dump(out, f, indent=2)
print("  export: benchmark_calibradores.csv, benchmark_calibradores.json")
