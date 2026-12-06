# -*- coding: utf-8 -*-
"""10 bines sobre SS.FF. sin BCP. Tres propuestas."""
import glob, json, os, sys, warnings
import numpy as np, pandas as pd
from scipy.stats import norm, beta as bdist
warnings.filterwarnings('ignore')
P = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/TCNOBANK/ENTREGA_TCNB"
ENT = ['00002','00004','00006','00142']
APT = [.018,.047,.056,.078,.088,.128,.161,.188,.251,.335]
NB = len(APT); EPS = 1e-9
CM_INI, CM_FIN = '202401', '202506'
J = lambda dd,n: (float(bdist.ppf(.025,dd+.5,n-dd+.5)), float(bdist.ppf(.975,dd+.5,n-dd+.5)))

cb = json.load(open(P+"/Resultados/json/calibracion_beta.json"))['segments']
pt = json.load(open(P+"/Resultados/json/pit_transformation.json"))
lr = json.load(open(P+"/Resultados/json/lra.json"))
RHO=pt['rho_global']; SQR=np.sqrt(RHO); S1R=np.sqrt(1-RHO); LAM=pt['lambda_pit']
D0=pt['z1_driver_coefs']['delta_0']; DRV=pt['z1_driver_coefs']['driver_betas']
# El F se DESPEJA del propio pipeline, no se recalcula: la constante de centrado
# solo esta publicada con 6 decimales en el log y ese redondeo mete 1e-4 en la PD.
_fc=pd.read_parquet(P+"/Resultados/parquets/full_calibrated.parquet")
_fc['codmes']=_fc.codmes.astype(str)
_fc=_fc.assign(F=(norm.ppf(np.clip(_fc.pd_ttc_adj,EPS,1-EPS))
                  -S1R*norm.ppf(np.clip(_fc.pd_pit,EPS,1-EPS)))/(SQR*LAM))
FV=_fc.groupby('codmes').F.median().to_dict()
print("  F despejado del pipeline: dispersion intra-mes maxima %.2e" % _fc.groupby('codmes').F.std().max())

R16=[((1,1,1,1,1),'N1'),((1,1,1,1,0),'N1'),((1,1,1,0,1),'N1'),((1,1,1,0,0),'N1'),
     ((1,0,1,1,1),'N1'),((1,0,1,1,0),'N1'),((1,0,1,0,1),'N2'),((1,0,1,0,0),'N1'),
     ((0,1,1,1,1),'N1'),((0,1,1,1,0),'N1'),((0,1,1,0,1),'N3'),((0,1,1,0,0),'N2'),
     ((0,0,1,1,1),'N3'),((0,0,1,1,0),'N2'),((0,0,1,0,1),'N3'),((0,0,1,0,0),'N3')]
def nodo(x):
    p,c=x.flag_pasivos_afp_f.values,x.flg_cs_v2.values
    pl,f1,f2=x.flg_plinero_u3m.values,x.flg_plin_f1.values,x.flg_plin_f2.values
    o=np.full(len(x),'',dtype=object)
    for (a,b,cc,d1,d2),l in R16: o[(p==a)&(c==b)&(pl==cc)&(f1==d1)&(f2==d2)]=l
    for (a,b),l in [((1,1),'N2'),((1,0),'N2'),((0,1),'N2'),((0,0),'N3')]:
        o[(p==a)&(c==b)&(pl==0)&(o=='')]=l
    return o
def cadena(x):
    p=np.clip(x.pd_raw.values,EPS,1-EPS); nd=x.nd.values; z=np.full(len(x),np.nan)
    for k,s in cb.items():
        m=nd==k
        if m.any():
            pc=1/(1+np.exp(-(s['m']+s['a']*np.log(p[m])-s['b']*np.log(1-p[m]))))
            z[m]=norm.ppf(np.clip(pc,EPS,1-EPS))+s['probit_delta']
    z=z+D0
    for k,b in DRV.items():
        col,val=k.split('=',1)
        if col in x.columns: z=z+b*(x[col].astype(str).values==val)
    return norm.cdf((z-SQR*LAM*x.codmes.map(FV).fillna(0).values)/S1R)

C=['codmes_mrm','entidad','flg_clean','pd_raw','target_12m','seg_arq_salud','nodo_final',
   'flag_pasivos_afp_f','flg_cs_v2','flg_plinero_u3m','flg_plin_f1','flg_plin_f2']
fs=sorted(glob.glob(os.path.join(P,"Data","fuente","master","*")))
M=pd.concat([pd.read_parquet(f,columns=C) for f in fs],ignore_index=True).rename(columns={'codmes_mrm':'codmes'})
M=M[M.entidad.isin(ENT)&(M.flg_clean==1)&M.pd_raw.notna()].copy()
M['nd']=nodo(M)
_i=M[M.entidad=='00002']
assert (_i.nd==_i.nodo_final).all(), 'la replica del nodo no reproduce IBK'
M['pd_pit']=cadena(M)
fc=pd.read_parquet(P+"/Resultados/parquets/full_calibrated.parquet"); fc['codmes']=fc.codmes.astype(str)
_a=M[M.entidad=='00002'].groupby('codmes').pd_pit.mean(); _b=fc.groupby('codmes').pd_pit.mean()
_dif=float((_a-_b).abs().max())
print("  validacion: la cadena reproduce el pd_pit del pipeline sobre IBK, max dif %.2e" % _dif)
assert _dif < 1e-8, 'la cadena NO reproduce el pipeline'
M['score']=np.floor(1000*(1-M.pd_pit)).astype(int)
D=M[M.codmes.between(CM_INI,CM_FIN)&M.target_12m.notna()].copy()
print("  poblacion: %s registros, %d meses, RD %.4f%%" % (f"{len(D):,}", D.codmes.nunique(), 1e2*D.target_12m.mean()))
print()
MX=int(D.score.max()); N=len(D)
cnt=np.bincount(D.score.values,minlength=MX+1).astype(float)
bad=np.bincount(D.score.values,weights=D.target_12m.values.astype(float),minlength=MX+1)
# posiciones candidatas: scores con masa, de mayor a menor
SC=np.array([s for s in range(MX,-1,-1) if cnt[s]>0])
CN=np.concatenate([[0],np.cumsum(cnt[SC])]); CB=np.concatenate([[0],np.cumsum(bad[SC])])
K=len(SC)
def stats(i,j):
    n=CN[j]-CN[i]; b=CB[j]-CB[i]
    return n, b, (b/n if n>0 else np.nan)
np.save(os.path.join(os.path.dirname(__file__),'_sc.npy'), SC)
D.to_pickle(os.path.join(os.path.dirname(__file__),'_pob.pkl'))
print("  scores con masa: %d   ·   guardado _pob.pkl para las etapas siguientes" % K)
