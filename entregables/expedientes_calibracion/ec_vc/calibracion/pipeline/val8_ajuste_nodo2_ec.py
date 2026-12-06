# -*- coding: utf-8 -*-
"""Prueba re-anclar la delta de NODO 2 a ventana reciente. Muestra antes/despues por tramo:
historico 2023, reciente observado 202412-207, forward V1. Y el |EC| full-window (que el ancla
completa minimiza por construccion). Decide si el ajuste mejora NETO o solo mueve el error."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_ecvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
gg = co['globales']; LAM, SR = gg['lambda_desplegado'], gg['sqrt_1_rho']; A, B = co['calibrador']['A'], co['calibrador']['B']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B)))
d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
n2 = d[d.nodo == 'NODO 2'].copy()
mat0 = d[d.codmes <= C.MATURE_FIN]
curve = {m: float(mat0['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}
fX = {m: (curve[12] / curve[m] if curve[m] > 0 else 1.0) for m in range(1, 13)}


def solve_delta(win_ini):
    out = {}
    for k, s in n2[(n2.codmes >= win_ini) & (n2.codmes <= C.MATURE_FIN) & n2.target_12m.notna()].groupby(['tipo_ingreso', 'nodo']):
        y = s.target_12m.astype(float).values
        out[k] = brentq(lambda x: Phi((s.zc.values + x + LAM * s.ft.values) / SR).mean() - y.mean(), -8, 8, xtol=1e-9)
    return out


def gaps(delt, lab):
    n2['pd'] = Phi((n2.zc + np.array([delt[(t, nd)] for t, nd in zip(n2.tipo_ingreso, n2.nodo)]) + LAM * n2.ft) / SR)
    def g(sub):
        o = sub[sub.target_12m.notna()]
        return (o.pd.mean() / o.target_12m.astype(float).mean() - 1) * 100 if len(o) else np.nan
    early = g(n2[(n2.codmes >= '202311') & (n2.codmes <= '202405')])
    recent = g(n2[(n2.codmes >= '202412') & (n2.codmes <= C.MATURE_FIN)])
    # forward V1 proy (mm>=9)
    fw = n2[n2.codmes >= '202508'].groupby('codmes').apply(
        lambda gc: pd.Series({'pd': gc.pd.mean(),
                              'rd': (min(float(gc['target_%02dm' % max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)].astype(float).mean()) * fX[max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=9)], 0.5) if max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0) >= 9 else np.nan)})).dropna()
    fwec = ((fw.pd / fw.rd - 1) * 100).mean()
    # |EC| full-window (mensual)
    mm = n2[(n2.codmes <= C.MATURE_FIN) & n2.target_12m.notna()]
    ecfull = np.mean([abs(s.pd.mean() / s.target_12m.astype(float).mean() - 1) for _, s in mm.groupby('codmes')]) * 100
    print('%-16s | delta DEP=%+.4f NODEP=%+.4f | early=%+.1f%% recent_obs=%+.1f%% fwdV1=%+.1f%% | |EC|full=%.1f%%' % (
        lab, delt[('DEP', 'NODO 2')], delt[('NO_DEP', 'NODO 2')], early, recent, fwec, ecfull))


print('NODO 2 - antes/despues de re-anclar delta:\n')
gaps(solve_delta(C.SCORE_INI), 'ACTUAL (full)')
gaps(solve_delta('202401'), 'reciente 2401')
gaps(solve_delta('202410'), 'reciente 2410')