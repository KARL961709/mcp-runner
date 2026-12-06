# -*- coding: utf-8 -*-
"""Prueba un lambda PROPIO de NODO 2. (1) barrido lambda_N2: gaps por tramo + |EC| full + OOS rolling.
(2) OOS rolling one-step para hallar el lambda_N2 optimo. (3) detrend de NODO 2 (su caida es macro o
idiosincratica). Decide si un lambda por nodo funciona Y tiene sustento."""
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
gg = co['globales']; SR = gg['sqrt_1_rho']; A, B = co['calibrador']['A'], co['calibrador']['B']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']
mac = pd.read_csv(str(C.MACRO_IPC_SRC), dtype={'codmes': str}); mac['ma3'] = mac.infl.rolling(3, min_periods=1).mean()
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True); df['codmes'] = df.codmes.astype(str)
d = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= C.SCORE_INI) & (df.nodo == 'NODO 2')].copy()
d['zc'] = Phinv(clp(K.sig(A * K.logit(d.pd_raw.astype(float).values) + B))); d['ft'] = ftm.reindex(d.codmes).fillna(0.0).values
mat0 = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & (df.codmes >= C.SCORE_INI)]
curve = {m: float(mat0[mat0.codmes <= C.MATURE_FIN]['target_%02dm' % m].astype(float).mean()) for m in range(1, 13)}
fX = {m: (curve[12] / curve[m] if curve[m] > 0 else 1.0) for m in range(1, 13)}


def deltas(tr, lam):
    o = {}
    for k, s in tr.groupby(['tipo_ingreso', 'nodo']):
        o[k] = brentq(lambda x: Phi((s.zc.values + x + lam * s.ft.values) / SR).mean() - s.target_12m.astype(float).mean(), -9, 9, xtol=1e-9)
    return o


def pit(sub, dl, lam):
    return Phi((sub.zc.values + np.array([dl[(t, n)] for t, n in zip(sub.tipo_ingreso, sub.nodo)]) + lam * sub.ft.values) / SR)


fitm = d[(d.codmes <= C.MATURE_FIN) & d.target_12m.notna()]
print('=== barrido lambda_N2 (delta re-anclada full en cada lambda) ===')
print('%6s %10s %12s %11s %10s' % ('lam_N2', 'early23', 'recent_obs', 'fwd_V1', '|EC|full'))
for lam in [1.0, 2.0, 2.75, 4.0, 6.0, 8.0]:
    dl = deltas(fitm, lam); d['pd'] = pit(d, dl, lam)
    def g(sub):
        o = sub[sub.target_12m.notna()]; return (o.pd.mean() / o.target_12m.astype(float).mean() - 1) * 100
    early = g(d[(d.codmes >= '202311') & (d.codmes <= '202405')])
    rec = g(d[(d.codmes >= '202412') & (d.codmes <= C.MATURE_FIN)])
    fw = d[d.codmes >= '202508'].groupby('codmes').apply(lambda gc: pd.Series({'pd': gc.pd.mean(), 'rd': (min(float(gc['target_%02dm' % max((m for m in range(1,13) if gc['target_%02dm'%m].notna().mean()>0.5),default=0)].astype(float).mean())*fX[max((m for m in range(1,13) if gc['target_%02dm'%m].notna().mean()>0.5),default=9)],0.5) if max((m for m in range(1,13) if gc['target_%02dm'%m].notna().mean()>0.5),default=0)>=9 else np.nan)})).dropna()
    fwec = ((fw.pd/fw.rd-1)*100).mean()
    ecf = np.mean([abs(s.pd.mean()/s.target_12m.astype(float).mean()-1) for _,s in fitm.assign(pd=d.loc[fitm.index,'pd']).groupby('codmes')])*100
    mk = '  <-- actual' if abs(lam-2.75)<0.01 else ''
    print('%6.2f %+9.1f%% %+11.1f%% %+10.1f%% %9.1f%%%s'%(lam,early,rec,fwec,ecf,mk))

# OOS rolling one-step para NODO 2
meses=sorted(fitm.codmes.unique()); ho=[m for m in meses if m>='202412']
print('\n=== OOS rolling NODO 2 (min forward|EC|) ===')
best=(None,9e9)
for lam in [round(x,2) for x in np.arange(1,8.01,0.5)]:
    er=[]
    for m in ho:
        tr=fitm[fitm.codmes<m]; te=fitm[fitm.codmes==m]
        if len(tr)<3000: continue
        dl=deltas(tr,lam); p=pit(te,dl,lam).mean(); er.append(abs(p/te.target_12m.astype(float).mean()-1))
    e=np.mean(er)*100
    if e<best[1]: best=(lam,e)
    if lam in (2.75,4.0,5.0,6.0): print('  lam_N2=%.1f  OOS|EC|=%.2f%%'%(lam,e))
print('  >>> lambda_N2* OOS = %.2f (OOS|EC|=%.2f%%) | global=2.75'%best)

# detrend NODO 2
rd=fitm.groupby('codmes').target_12m.mean(); m=pd.DataFrame({'rd':rd.astype(float)}).join(mac.set_index('codmes')['ma3']).dropna()
z=Phinv(clp(m.rd.values)); t=np.arange(len(m))
def r2(y,X):
    X=np.column_stack([np.ones(len(y))]+X); b=np.linalg.lstsq(X,y,rcond=None)[0]; return 1-((y-X@b)**2).sum()/((y-y.mean())**2).sum()
print('\n=== detrend NODO 2: ft aporta sobre tendencia = %.3f (si ~0, la caida es TENDENCIA no macro) ==='%(r2(z,[m.ma3.values,t])-r2(z,[t])))