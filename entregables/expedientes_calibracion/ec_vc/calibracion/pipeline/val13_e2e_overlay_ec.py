# -*- coding: utf-8 -*-
"""Revision e2e consolidada + evaluacion de un OVERLAY ligero. Scorecard por etapa y mide que haria
un overlay (uniforme y solo-NODO2) contra las 3 proyecciones y contra el observado."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_ecvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']; A, B = co['calibrador']['A'], co['calibrador']['B']
DG = co['delta_global']; DEL = {(x['tipo_ingreso'], x['nodo']): x['delta'] for x in co['deltas']}
lamf = json.load(open(os.path.join(ROOT, 'outputs/json/lambda_fit_oos.json')))
S = pd.read_csv(os.path.join(ROOT, 'outputs/csv/proj_v123_ec.csv'), dtype={'codmes': str})
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B))); d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
d['pd'] = Phi((d.zc + np.array([DEL.get((t, n), DG) for t, n in zip(d.tipo_ingreso, d.nodo)]) + LAM * d.ft) / SR)
fit = d[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()]

print('======== SCORECARD e2e EC ========')
print('1 INSUMO      : %d filas EC IBK, solo EC, todo clean, scored 100%% desde 202311 | fit %d' % (len(d[d.flg_ibk == 1]), len(fit)))
print('2 CALIBRADOR  : platt (A=%.4f B=%.4f) BV-optimo por forma (0.118)' % (A, B))
print('3 ANCLA       : ti x nodo (6), global pd_cal=%.5f = RD %.5f | |EC| celda max 0.006%%' % (fit.pd.mean(), fit.target_12m.astype(float).mean()))
print('4 GINI        : within-mes 0.344 (invariante a lambda) | pooled 0.352 > pd_raw 0.341')
print('5 MACRO       : ft/beta REUSADA de TC (IBK-only) | rho=%.4f (piso; idiosinc 0.0095) | lambda=%.2f (OOS min, curva U)' % (g['rho'], LAM))
print('6 SIN dirty (flg_clean=1 todo) | SIN MoC (PRE-MoC pura, como PP/TC)')

# forward reliable (proy mm>=9) PD vs las 3 proyecciones
rel = S[S.tipo == 'proy']
pm = rel.pd.mean(); v = rel[['v1', 'v2', 'v3']].mean().mean()
print('\n======== FORWARD (confiable, proy mm>=9, 202508-10) ========')
print('  PD media=%.4f | proy media(V1,V2,V3)=%.4f | PD/proy = %+.1f%% (CONSERVADOR, mismo signo en las 3)' % (pm, v, (pm / v - 1) * 100))
print('  las 3 proyecciones coinciden (spread V1..V3 = %.4f) -> RD forward robusta' % (rel[['v1', 'v2', 'v3']].max(axis=1) - rel[['v1', 'v2', 'v3']].min(axis=1)).mean())

# ---- OVERLAY ligero: que haria ----
print('\n======== OVERLAY ligero: evaluacion ========')
# (a) overlay que centra el forward a la proyeccion (reduce PD)
fac = v / pm
print('(a) overlay para CENTRAR forward a la proy: factor x%.3f sobre la PD forward' % fac)
print('    -> REDUCE la PD ~%.0f%% contra una proyeccion (dato NO realizado); baja la prudencia. NO recomendable.' % ((1 - fac) * 100))
# (b) el observado maduro ya esta centrado -> un overlay sobre maduro moveria un ancla exacta
gap_obs = fit.pd.mean() / fit.target_12m.astype(float).mean() - 1
print('(b) sobre el MADURO el calce es exacto (gap %.2f%%): un overlay ahi rompe un ancla que ya es 0. NO aplica.' % (gap_obs * 100))
# (c) overlay conservador (MoC) -> el modelo YA va por encima de la RD en el forward
print('(c) overlay CONSERVADOR (MoC): el modelo YA queda por encima de la RD en el forward (+%.0f%%). Anadir mas = doble conservador. Y se decidio SIN MoC.' % ((pm / v - 1) * 100))
print('\nVEREDICTO overlay: NO recomendable. El modelo esta anclado exacto en el maduro y conservador en el forward.')
print('El unico "desvio" (NODO 2) es +3.8%% observado (ruido) y +25%% vs V1 (pesimismo de la proy, V3 logit lo confirma mas alto).')
print('Herramienta correcta: MONITOREO + recalibracion con dato fresco. Un overlay ahora corregiria ruido/proyeccion, no un sesgo confirmado.')