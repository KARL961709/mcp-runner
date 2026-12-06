# -*- coding: utf-8 -*-
"""Re-calibracion con nodo por SCORE-TERTIL (nodo_cal = tertil de pd_raw) en vez del composite.
Compara general (agregado, Gini, |EC|) + forward por grupo vs observado-corto, y guarda coefs nuevos."""
import os, glob, json, warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
import sys; sys.path.insert(0, '.'); sys.path.insert(0, 'src')
import calibradores as K
Phi, Phinv = norm.cdf, norm.ppf; clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
co = json.load(open('outputs/json/coeficientes_finales.json')); g = co['globales']; LAM, SR = g['lambda_desplegado'], g['sqrt_1_rho']; A, B = co['calibrador']['A'], co['calibrador']['B']
ftm = pd.read_csv('outputs/csv/coef_ft_mes.csv', dtype={'codmes': str}).set_index('codmes')['ft']
paths = glob.glob('../Reproceso/ecvc_fit/*'); d = pd.concat([pd.read_parquet(p) for p in paths if os.path.isfile(p)], ignore_index=True); d['codmes'] = d.codmes.astype(str)
d = d[(d.flg_ibk == 1) & (d.flg_clean == 1) & d.pd_raw.notna()].copy()
d['pr'] = d.pd_raw.astype(float); d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pr.values) + B))); d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
fit = d[(d.codmes >= '202311') & (d.codmes <= '202507') & d.target_12m.notna()].copy(); fit['y'] = fit.target_12m.astype(float)
q1, q2 = fit.pr.quantile([1/3, 2/3]).values
lab_ter = lambda pr: np.where(pr <= q1, 'A1', np.where(pr <= q2, 'A2', 'A3'))
for df in (d, fit): df['nodo_cal'] = lab_ter(df.pr.values)
f9 = fit.target_12m.astype(float).mean() / fit.target_09m.astype(float).mean()


def calib(nodocol):
    dl = {}
    for k, s in fit.groupby(['tipo_ingreso', nodocol]):
        dl[k] = brentq(lambda x: Phi((s.zc.values + x + LAM * s.ft.values) / SR).mean() - s.y.mean(), -9, 9, xtol=1e-9)
    gg = fit.y.mean(); dglob = brentq(lambda x: Phi((fit.zc.values + x + LAM * fit.ft.values) / SR).mean() - gg, -9, 9, xtol=1e-9)
    d['pd'] = Phi((d.zc + np.array([dl.get((t, n), dglob) for t, n in zip(d.tipo_ingreso, d[nodocol])]) + LAM * d.ft) / SR)
    fitp = d[(d.codmes >= '202311') & (d.codmes <= '202507') & d.target_12m.notna()]
    ecc = np.mean([abs(s.pd.mean() / s.target_12m.astype(float).mean() - 1) for _, s in fitp.groupby(['tipo_ingreso', nodocol])]) * 100
    gini = K.gini(fitp.pd.values, fitp.target_12m.astype(float).values)
    # recientes maduros observados (202412-207): |EC| agregado
    rec = d[(d.codmes >= '202412') & (d.codmes <= '202507') & d.target_12m.notna()]
    ec_rec = abs(rec.pd.mean() / rec.target_12m.astype(float).mean() - 1) * 100
    # forward vs 12m-equiv observado-corto (202508-202601) agregado + por grupo
    fw = d[(d.codmes >= '202508') & (d.codmes <= '202601')].copy()
    fw['o12'] = np.where(fw.target_12m.notna(), fw.target_12m.astype(float), np.where(fw.target_09m.notna(), fw.target_09m.astype(float) * f9, np.nan))
    fw = fw[fw.o12.notna()]
    ag = (fw.pd.mean() / fw.o12.mean() - 1) * 100
    byg = {n: round((s.pd.mean() / s.o12.mean() - 1) * 100, 1) for n, s in fw.groupby(nodocol)}
    return dict(anchor=fitp.pd.mean(), rd=fitp.target_12m.astype(float).mean(), ecc=ecc, gini=gini, ec_rec=ec_rec, fwd_ag=ag, fwd_grp=byg, dl=dl, dglob=dglob)


print('=== ANTES (nodo composite) vs DESPUES (nodo score-tertil) ===')
for lab, col in [('ANTES  nodo', 'nodo'), ('DESPUES nodocal', 'nodo_cal')]:
    r = calib(col)
    print('  %-16s | ancla=%.5f=RD %.5f | Gini=%.4f | |EC|celda=%.3f%% | reciente-mad |EC|=%.1f%% | FWD agregado=%+.1f%% | por grupo %s' % (
        lab, r['anchor'], r['rd'], r['gini'], r['ecc'], r['ec_rec'], r['fwd_ag'], r['fwd_grp']))

# guardar coefs nodocal
r = calib('nodo_cal')
dd = [dict(tipo_ingreso=k[0], nodo=k[1], delta=round(v, 8)) for k, v in r['dl'].items()]
cel = pd.DataFrame([dict(tipo_ingreso=k[0], nodo=k[1], n=int((fit.tipo_ingreso.eq(k[0]) & fit.nodo_cal.eq(k[1])).sum()),
                         lra=round(fit[(fit.tipo_ingreso == k[0]) & (fit.nodo_cal == k[1])].y.mean(), 5), delta=round(v, 8)) for k, v in r['dl'].items()])
cel.to_csv('outputs/csv/celdas_coef_nodocal.csv', index=False)
json.dump({'globales': g, 'calibrador': co['calibrador'], 'deltas': dd, 'delta_global': round(r['dglob'], 8),
           'nodo_cal': {'tipo': 'pd_raw_tertil', 'q1': round(float(q1), 8), 'q2': round(float(q2), 8)}},
          open('outputs/json/coeficientes_finales_nodocal.json', 'w'), indent=1)
print('\ncortes tertil pd_raw: q1=%.5f q2=%.5f' % (q1, q2))
print('-> coeficientes_finales_nodocal.json + celdas_coef_nodocal.csv')
