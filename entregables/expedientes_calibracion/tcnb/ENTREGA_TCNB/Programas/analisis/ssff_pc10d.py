# -*- coding: utf-8 -*-
import warnings, numpy as np, pandas as pd
from scipy.stats import beta as bdist
warnings.filterwarnings('ignore')
APT=[.018,.047,.056,.078,.088,.128,.161,.188,.251,.335]
J=lambda dd,n:(float(bdist.ppf(.025,dd+.5,n-dd+.5)),float(bdist.ppf(.975,dd+.5,n-dd+.5)))
D=pd.read_pickle('_pob.pkl'); N=len(D); MX=int(D.score.max())
MESES=sorted(D.codmes.unique())
def asigna(sc,th):
    g=np.full(len(sc),len(th),dtype=int)
    for i in range(len(th)-1,-1,-1): g[sc>=th[i]]=i
    return g
def tabla(th,dat=D):
    g=asigna(dat.score.values,th); nb=len(th)+1; o=[]
    for b in range(nb):
        m=g==b; n=int(m.sum()); dd=int(dat.target_12m.values[m].sum())
        o.append((n,dd,dd/n if n else np.nan))
    return o,g
def cruces(th,dat=D):
    g=asigna(dat.score.values,th); nb=len(th)+1
    x=dat.assign(G=g)
    r=x.pivot_table(index='codmes',columns='G',values='target_12m',aggfunc='mean').reindex(columns=range(nb))
    fr=[0]*len(th)
    for cm in r.index:
        v=r.loc[cm].values
        for i in range(len(th)):
            if v[i]==v[i] and v[i+1]==v[i+1] and v[i]>=v[i+1]: fr[i]+=1
    return sum(fr),fr
TH=list(np.load('_th1.npy'))
APT2=list(APT)
print("="*104)
print("  PASO 2 · FUSION: se elimina la frontera mas inestable hasta que no quede ningun cruce")
print("="*104)
paso=0
while True:
    tot,fr=cruces(TH)
    if tot==0 or len(TH)<=3: break
    i=int(np.argmax(fr)); paso+=1
    print("  fusion %d: se quita la frontera bin %d | bin %d  (cruzaba %d de 18 meses)  -> quedan %d bines" % (
        paso,i+1,i+2,fr[i],len(TH)))
    # el apetito del bin fusionado: promedio ponderado por n de los dos
    o,_=tabla(TH); n1,n2=o[i][0],o[i+1][0]
    APT2[i]=(APT2[i]*n1+APT2[i+1]*n2)/(n1+n2); APT2.pop(i+1)
    TH.pop(i)
tot,fr=cruces(TH)
o,g=tabla(TH)
print()
print("  RESULTADO: %d bines, %d cruces sobre %d meses" % (len(TH)+1,tot,len(MESES)))
print()
print("    bin  puntaje       n      %N    apetito*   RD 12m     IC95              desvio")
SC_=sorted(set(D.score.values),reverse=True)
ok=0
for b in range(len(TH)+1):
    n,dd,rd=o[b]; a,c=J(dd,n)
    lo=TH[b] if b<len(TH) else 0
    hi=MX if b==0 else TH[b-1]-1
    ap=APT2[b] if b<len(APT2) else None
    v=bool(ap and a<=ap<=c); ok+=v
    print("    %2d   %4d-%-4d %8s  %5.1f%%   %s  %7.3f%%  [%6.3f%%,%7.3f%%]  %s %s" % (
        b+1,lo,hi,f"{n:,}",1e2*n/N,('%6.2f%%'%(1e2*ap)) if ap else '     -',1e2*rd,1e2*a,1e2*c,
        ('%+6.0f bps'%(1e4*(rd-ap))) if ap else '          ','ok' if v else ('x' if ap else '')))
print("    -> %d de %d   (*) el apetito del bin fusionado es el promedio ponderado de los originales" % (ok,len(APT2)))
np.save('_th2.npy',np.array(TH)); np.save('_apt2.npy',np.array(APT2))
