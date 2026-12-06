# -*- coding: utf-8 -*-
"""Cuantifica la sobre/sub-estimacion forward (PD vs RD-V1) separando confiable (proy, mm>=9)
de ruidoso (proy_lo, 6-8m), y arma la serie PD vs RD-V1 POR NODO (fX propio de cada nodo)."""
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
DG = co['delta_global']; DEL = {(d['tipo_ingreso'], d['nodo']): d['delta'] for d in co['deltas']}
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI)].copy()
d['pcal'] = clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B))
d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
d['delta'] = [DEL.get((t, n), DG) for t, n in zip(d.tipo_ingreso, d.nodo)]
d['pd_cal'] = Phi((Phinv(d.pcal) + d.delta + LAM * d.ft) / SR)


def serie(sub):
    mat = sub[sub.codmes <= C.MATURE_FIN]
    curve = {m: float(mat['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}
    fX = {m: (curve[12] / curve[m] if curve[m] > 0 else 1.0) for m in range(1, 13)}
    rows = []
    for c, gc in sub.groupby('codmes'):
        r = dict(codmes=c, pd=float(gc.pd_cal.mean()))
        if gc.target_12m.notna().mean() > 0.5:
            r['rd'], r['tipo'] = float(gc.target_12m.astype(float).mean()), 'mad'
        else:
            mm = max((m for m in range(1, 13) if gc['target_%02dm' % m].notna().mean() > 0.5), default=0)
            if mm < 6:
                r['rd'], r['tipo'] = np.nan, 'no'
            else:
                r['rd'] = min(float(gc['target_%02dm' % mm].astype(float).mean()) * fX[mm], 0.5)
                r['tipo'] = 'proy' if mm >= 9 else 'proy_lo'
        rows.append(r)
    return pd.DataFrame(rows).sort_values('codmes')


print('=== SOBRE/SUB-ESTIMACION forward (PD vs RD-V1), GLOBAL ===')
S = serie(d)
for tp in ['proy', 'proy_lo']:
    s = S[(S.tipo == tp) & S.rd.notna()]
    if len(s):
        rel = (s.pd / s.rd - 1) * 100
        print('  %-8s (%d meses %s..%s): PD/RD-V1 medio = %+.1f%%  [%s]' % (
            tp, len(s), s.codmes.min(), s.codmes.max(), rel.mean(),
            'CONFIABLE mm>=9' if tp == 'proy' else 'RUIDOSO mm 6-8, fX amplifica'))
print('  -> los <6m (202607-08) no se proyectan')

print('\n=== POR NODO (PD vs RD-V1) ===')
allrows = []
for nd in sorted(d.nodo.dropna().unique()):
    sn = serie(d[d.nodo == nd])
    sn['nodo'] = nd
    allrows.append(sn)
    fit = sn[sn.tipo == 'mad']
    prc = sn[(sn.tipo == 'proy') & sn.rd.notna()]
    ecfit = (fit.pd / fit.rd - 1).abs().mean() * 100 if len(fit) else np.nan
    ecpr = (prc.pd / prc.rd - 1).mean() * 100 if len(prc) else np.nan
    print('  %-8s | fit |EC| medio=%.1f%% | forward confiable PD/RD-V1=%+.1f%% | pd forward fin=%.4f' % (
        nd, ecfit, ecpr, sn.pd.iloc[-1]))
pd.concat(allrows).to_csv(os.path.join(ROOT, 'outputs/csv/pd_vs_rd_nodo_ec.csv'), index=False)
print('\n-> pd_vs_rd_nodo_ec.csv')