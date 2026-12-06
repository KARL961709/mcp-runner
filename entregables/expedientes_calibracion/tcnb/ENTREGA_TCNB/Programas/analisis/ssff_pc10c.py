# -*- coding: utf-8 -*-
import warnings, numpy as np, pandas as pd
from scipy.stats import beta as bdist
warnings.filterwarnings('ignore')
APT=[.018,.047,.056,.078,.088,.128,.161,.188,.251,.335]
J=lambda dd,n:(float(bdist.ppf(.025,dd+.5,n-dd+.5)),float(bdist.ppf(.975,dd+.5,n-dd+.5)))
D=pd.read_pickle('_pob.pkl'); N=len(D); MX=int(D.score.max())
cnt=np.bincount(D.score.values,minlength=MX+1).astype(float)
bad=np.bincount(D.score.values,weights=D.target_12m.values.astype(float),minlength=MX+1)
SC=np.array([s for s in range(MX,-1,-1) if cnt[s]>0])
CN=np.concatenate([[0.],np.cumsum(cnt[SC])]); CB=np.concatenate([[0.],np.cumsum(bad[SC])])
cut=np.load('_cut1.npy')
TH=[int(SC[c-1]) for c in cut[1:-1]]
def asigna(sc,th):
    g=np.full(len(sc),len(th),dtype=int)
    for i in range(len(th)-1,-1,-1): g[sc>=th[i]]=i
    return g
def cruces(th,dat):
    g=asigna(dat.score.values,th); nb=len(th)+1
    x=dat.assign(G=g)
    r=x.pivot_table(index='codmes',columns='G',values='target_12m',aggfunc='mean').reindex(columns=range(nb))
    n=x.pivot_table(index='codmes',columns='G',values='target_12m',aggfunc='size').reindex(columns=range(nb))
    tot=0; det=[]
    for cm in r.index:
        v=r.loc[cm].values; c=0
        for i in range(nb-1):
            if v[i]==v[i] and v[i+1]==v[i+1] and v[i]>=v[i+1]: c+=1
        tot+=c; det.append((cm,c))
    return tot,det,r,n
tot,det,r,nmes=cruces(TH,D)
print("="*104)
print("  PASO 2 · CRUCES MENSUALES DE LA PROPUESTA 1")
print("="*104)
print("  total de cruces: %d sobre %d meses y %d fronteras = %d comparaciones" % (
    tot,len(det),len(TH),len(det)*len(TH)))
print()
print("  n por bin y mes (los chicos son los que rompen)")
print("    codmes " + " ".join("%6d"%(b+1) for b in range(len(TH)+1)))
for cm in nmes.index:
    print("    %s " % cm + " ".join("%6.0f"%z if z==z else "   n/d" for z in nmes.loc[cm].values))
print()
print("  cruces por frontera (cuantos de los %d meses se da vuelta)" % len(det))
fr=[0]*len(TH)
for cm in r.index:
    v=r.loc[cm].values
    for i in range(len(TH)):
        if v[i]==v[i] and v[i+1]==v[i+1] and v[i]>=v[i+1]: fr[i]+=1
for i in range(len(TH)):
    nb1=int(nmes[i].mean()); nb2=int(nmes[i+1].mean())
    print("    bin %2d | bin %2d   se cruza %2d de %d meses   (n medio %5d y %5d)%s" % (
        i+1,i+2,fr[i],len(det),nb1,nb2,"   <-- inestable" if fr[i]>=3 else ""))
np.save('_th1.npy',np.array(TH))
