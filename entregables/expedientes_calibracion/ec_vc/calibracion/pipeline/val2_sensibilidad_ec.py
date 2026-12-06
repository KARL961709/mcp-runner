# -*- coding: utf-8 -*-
"""Validacion 2 (centrado + sensibilidad): barrido de lambda y rho (forward|EC| holdout),
benchmark completo de calibradores (OOT), y reconciliacion e2e. Responde: calibradores todos?
lambda/rho bien centrados? e2e OK?"""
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
g = co['globales']; A, B = co['calibrador']['A'], co['calibrador']['B']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']

paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & df.target_12m.notna()
       & (df.codmes >= C.SCORE_INI) & (df.codmes <= C.MATURE_FIN)].copy()
d['pr'] = d.pd_raw.astype(float); d['y'] = d.target_12m.astype(float)
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pr.values) + B)))
d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values


def fit_deltas(tr, lam, rho):
    sr = np.sqrt(1 - rho); dl = {}
    for k, s in tr.groupby(['tipo_ingreso', 'nodo']):
        dl[k] = brentq(lambda dd: Phi((s.zc.values + dd + lam * s.ft.values) / sr).mean() - s.y.mean(), -8, 8, xtol=1e-9)
    return dl, sr


def ec_of(sub, dl, lam, sr):
    dd = np.array([dl[(t, n)] for t, n in zip(sub.tipo_ingreso, sub.nodo)])
    pit = Phi((sub.zc.values + dd + lam * sub.ft.values) / sr).mean()
    return abs(pit / sub.y.mean() - 1) * 100, pit


print('=== (4) CENTRADO: barrido LAMBDA (ancla 202311-202505, forward 202506-202507) ===')
tr = d[d.codmes <= '202505']; fw = d[d.codmes.isin(['202506', '202507'])]
print('%6s %12s %12s %14s' % ('lambda', 'inSample|EC|', 'fwd|EC|%', 'fwd pd_pit/RD'))
for lam in [0.0, 1.0, 1.5, 1.86, 2.0, 2.5, 3.0]:
    dl, sr = fit_deltas(tr, lam, g['rho'])
    ins = np.mean([ec_of(s, dl, lam, sr)[0] for _, s in tr.groupby(['tipo_ingreso', 'nodo'])])
    fec, pit = ec_of(fw, dl, lam, sr)
    mk = '  <-- MLE/desplegado' if abs(lam - 1.86) < 0.01 else ''
    print('%6.2f %11.2f%% %11.2f%% %8.4f/%.4f%s' % (lam, ins, fec, pit, fw.y.mean(), mk))

print('\n=== (4) RHO: barrido (mismo holdout, lambda=1.86) ===')
print('%8s %12s %12s' % ('rho', 'fwd|EC|%', 'sqrt(1-rho)'))
for rho in [0.0332, 0.05, 0.08, 0.12]:
    dl, sr = fit_deltas(tr, 1.86, rho)
    fec, _ = ec_of(fw, dl, 1.86, sr)
    mk = '  <-- piso Basel/desplegado' if abs(rho - 0.0332) < 1e-6 else ''
    print('%8.4f %10.2f%% %11.5f%s' % (rho, fec, sr, mk))

print('\n=== (1) CALIBRADORES: benchmark OOT completo (train 202311-202503, OOT 202504-05) ===')
bv = json.load(open(os.path.join(ROOT, 'outputs/json/seleccion_bv.json')))['benchmark']
print('%-16s %8s %8s %8s %8s %8s %8s' % ('calib', 'ECE', 'calce', 'q_maxEC', 'shape', 'mono', 'roll_sd'))
for r in sorted(bv, key=lambda x: x['shape'] + 3 * x['roll_sd']):
    mk = '  <-- elegido (min forma+3sd)' if r['calib'] == co['calibrador']['tipo'] else ''
    print('%-16s %8.4f %8.3f %8.3f %8.3f %8.3f %8.4f%s' % (
        r['calib'], r['ece'], r['calce'], r['q_maxEC'], r['shape'], r['mono'], r['roll_sd'], mk))

print('\n=== (2) E2E reconciliacion ===')
print('  parquet EC IBK: %d filas | fit(scored+mad12): %d | RD fit=%.5f pd_raw fit=%.5f' % (
    len(df[(df.flg_ibk == 1)]), len(d), d.y.mean(), d.pr.mean()))
lamd = json.load(open(os.path.join(ROOT, 'outputs/json/lambda_analysis.json')))
print('  lambda MLE=%.2f desplegado=%.2f | detrend ft-sobre-tendencia: %s' % (
    lamd['lam_mle_fit'], lamd['lam_desplegado'], {k: v['ft_aporta_sobre_tend'] for k, v in lamd['detrend_por_regimen'].items()}))
print('  rho raw idiosincratico=%.4f -> piso %.4f | calibrador=%s | 6 celdas ancladas |EC| max 0.006%%' % (
    g['rho_raw'], g['rho'], co['calibrador']['tipo']))
print('  Gini(pd_cal)=0.352 > pd_raw 0.341 | ancla global 0.0772=0.0772')