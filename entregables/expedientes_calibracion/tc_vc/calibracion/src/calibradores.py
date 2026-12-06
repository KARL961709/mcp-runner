# -*- coding: utf-8 -*-
"""Familias de calibradores + metricas. Todo scipy/sklearn (sin statsmodels).
Mapean prob cruda p -> prob calibrada. fit_* devuelve params; apply_* aplica.
"""
import numpy as np
from scipy.optimize import minimize, minimize_scalar
from scipy.special import betaln
from sklearn.isotonic import IsotonicRegression

EPS = 1e-6


def _c(p):
    return np.clip(np.asarray(p, float), EPS, 1 - EPS)


def logit(p):
    p = _c(p)
    return np.log(p / (1 - p))


def sig(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


def _nll(y, pc):
    pc = _c(pc)
    return -np.mean(y * np.log(pc) + (1 - y) * np.log(1 - pc))


# ---- BetaCal (Kull 2017), a,b >= 0 (monotona) ----
def fit_beta(p, y):
    lp, l1 = np.log(_c(p)), np.log(_c(1 - p))

    def obj(par):
        a, b, m = par
        return _nll(y, sig(m + abs(a) * lp - abs(b) * l1))
    r = minimize(obj, [1.0, 1.0, 0.0], method='Nelder-Mead',
                 options={'maxiter': 4000, 'xatol': 1e-6, 'fatol': 1e-9})
    a, b, m = r.x
    return (abs(a), abs(b), m)


def ap_beta(p, par):
    a, b, m = par
    return sig(m + a * np.log(_c(p)) - b * np.log(_c(1 - p)))


# ---- Platt ----
def fit_platt(p, y):
    z = logit(p)
    r = minimize(lambda par: _nll(y, sig(par[0] * z + par[1])), [1.0, 0.0], method='Nelder-Mead')
    return tuple(r.x)


def ap_platt(p, par):
    return sig(par[0] * logit(p) + par[1])


# ---- Temperature scaling ----
def fit_temp(p, y):
    z = logit(p)
    r = minimize_scalar(lambda T: _nll(y, sig(z / max(T, 1e-3))), bounds=(0.05, 20), method='bounded')
    return float(r.x)


def ap_temp(p, T):
    return sig(logit(p) / T)


# ---- Isotonica ----
def fit_iso(p, y):
    ir = IsotonicRegression(out_of_bounds='clip', y_min=0, y_max=1)
    ir.fit(np.asarray(p, float), np.asarray(y, float))
    return ir


def ap_iso(p, ir):
    return np.clip(ir.predict(np.asarray(p, float)), EPS, 1 - EPS)


# ---- Isotonica suavizada (iso + MA sobre la escalera, re-monotoniza) ----
def fit_iso_smooth(p, y, k=25):
    ir = fit_iso(p, y)
    grid = np.linspace(min(p), max(p), 200)
    v = ir.predict(grid)
    ker = np.ones(k) / k
    vs = np.convolve(np.pad(v, k // 2, mode='edge'), ker, mode='same')[k // 2:k // 2 + len(v)]
    vs = np.maximum.accumulate(vs)   # re-monotoniza
    return (grid, np.clip(vs, EPS, 1 - EPS))


def ap_iso_smooth(p, par):
    grid, vs = par
    return np.interp(np.asarray(p, float), grid, vs)


# ---- Histogram binning (quantiles, posterior Beta(1,1)) ----
def _bins(p, y, B, a=1.0, b=1.0):
    e = np.quantile(p, np.linspace(0, 1, B + 1))
    e[0], e[-1] = -np.inf, np.inf
    idx = np.digitize(p, e[1:-1])
    rate = np.zeros(B)
    for j in range(B):
        m = idx == j
        n, k = m.sum(), y[m].sum()
        rate[j] = (k + a) / (n + a + b)
    return e, rate


def fit_binning(p, y, B=12):
    return _bins(np.asarray(p, float), np.asarray(y, float), B)


def ap_binning(p, par):
    e, rate = par
    return rate[np.digitize(np.asarray(p, float), e[1:-1])]


# ---- BBQ: Bayesian model averaging sobre varias grillas de quantiles ----
def fit_bbq(p, y, Bs=(5, 8, 12, 18, 25), a=1.0, b=1.0):
    p, y = np.asarray(p, float), np.asarray(y, float)
    models, scores = [], []
    for B in Bs:
        e = np.quantile(p, np.linspace(0, 1, B + 1))
        e[0], e[-1] = -np.inf, np.inf
        idx = np.digitize(p, e[1:-1])
        rate = np.zeros(B)
        lml = 0.0
        for j in range(B):
            m = idx == j
            n, k = m.sum(), y[m].sum()
            rate[j] = (k + a) / (n + a + b)
            if n > 0:
                lml += betaln(k + a, n - k + b) - betaln(a, b)
        models.append((e, rate))
        scores.append(lml)
    s = np.array(scores)
    w = np.exp(s - s.max())
    w /= w.sum()
    return (models, w)


def ap_bbq(p, par):
    models, w = par
    p = np.asarray(p, float)
    out = np.zeros_like(p)
    for (e, rate), wi in zip(models, w):
        out += wi * rate[np.digitize(p, e[1:-1])]
    return out


CALIBS = {
    'beta': (fit_beta, ap_beta),
    'platt': (fit_platt, ap_platt),
    'temperature': (fit_temp, ap_temp),
    'isotonica': (fit_iso, ap_iso),
    'isotonica_suave': (fit_iso_smooth, ap_iso_smooth),
    'bbq': (fit_bbq, ap_bbq),
    'binning': (fit_binning, ap_binning),
}


# ---- metricas ----
def ece(p, y, B=10):
    p = np.asarray(p, float)
    e = np.quantile(p, np.linspace(0, 1, B + 1))
    e[0], e[-1] = -np.inf, np.inf
    idx = np.digitize(p, e[1:-1])
    N = len(p)
    tot = 0.0
    for j in range(B):
        m = idx == j
        if m.sum():
            tot += m.sum() / N * abs(p[m].mean() - y[m].mean())
    return tot


def brier(p, y):
    return float(np.mean((np.asarray(p, float) - y) ** 2))


def calce(p, y):
    my = np.mean(y)
    return abs(np.mean(p) / my - 1) if my > 0 else np.nan


def gini(p, y):
    o = np.argsort(p)
    ys = np.asarray(y, float)[o]
    n1 = ys.sum()
    n0 = len(ys) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    rank = np.arange(1, len(ys) + 1)
    auc = (rank[ys == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
    return 2 * auc - 1
