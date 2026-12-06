# -*- coding: utf-8 -*-
"""Regresion OLS con errores HAC (Newey-West) en numpy puro.
statsmodels esta bloqueado por App Control en el equipo del banco; esto lo evita.
"""
import numpy as np
from scipy.stats import t as _t, norm as _norm


def ols_hac(y, X, maxlags=4):
    """OLS de y ~ [1, X]. X puede ser 1D o 2D (varias columnas).
    Devuelve dict: beta (incl const), r2, r2_adj, se_hac, t, p, n, resid, dw.
    """
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    if X.ndim == 1:
        X = X[:, None]
    ok = np.isfinite(y) & np.all(np.isfinite(X), axis=1)
    y = y[ok]
    X = X[ok]
    n = len(y)
    Xd = np.column_stack([np.ones(n), X])
    k = Xd.shape[1]
    XtX_inv = np.linalg.inv(Xd.T @ Xd)
    beta = XtX_inv @ (Xd.T @ y)
    resid = y - Xd @ beta
    ss_res = float((resid ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else np.nan
    r2_adj = 1 - (1 - r2) * (n - 1) / (n - k) if n > k else np.nan
    # Newey-West HAC
    Xr = Xd * resid[:, None]
    S = Xr.T @ Xr
    for L in range(1, maxlags + 1):
        w = 1 - L / (maxlags + 1)
        G = Xr[L:].T @ Xr[:-L]
        S += w * (G + G.T)
    cov = XtX_inv @ S @ XtX_inv
    se = np.sqrt(np.diag(cov))
    tstat = beta / se
    pval = 2 * (1 - _t.cdf(np.abs(tstat), df=max(n - k, 1)))
    dw = float(((np.diff(resid)) ** 2).sum() / ss_res) if ss_res > 0 else np.nan
    return dict(beta=beta, r2=r2, r2_adj=r2_adj, se=se, t=tstat, p=pval,
                n=n, resid=resid, dw=dw)


def probit(p):
    return _norm.ppf(np.clip(p, 1e-6, 1 - 1e-6))
