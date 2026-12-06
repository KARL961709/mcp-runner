# -*- coding: utf-8 -*-
"""Los 10 bines que el libro SI sostiene: exactamente 10, distintos entre si,
sin cruces, maximizando la separacion mas debil."""
import warnings, numpy as np, pandas as pd
from scipy.stats import beta as bdist
warnings.filterwarnings('ignore')
J=lambda dd,n:(float(bdist.ppf(.025,dd+.5,n-dd+.5)),float(bdist.ppf(.975,dd+.5,n-dd+.5)))
D=pd.read_pickle('_pob.pkl'); N=len(D); MX=int(D.score.max())
MES=sorted(D.codmes.unique()); NM=len(MES)
cnt=np.bincount(D.score.values,minlength=MX+1).astype(float)
bad=np.bincount(D.score.values,weights=D.target_12m.values.astype(float),minlength=MX+1)
SC=np.array([s for s in range(MX,-1,-1) if cnt[s]>0]); K=len(SC)
CN=np.concatenate([[0.],np.cumsum(cnt[SC])]); CB=np.concatenate([[0.],np.cumsum(bad[SC])])
CNm=np.zeros((NM,K+1)); CBm=np.zeros((NM,K+1))
for t,cm in enumerate(MES):
    x=D[D.codmes==cm]
    c=np.bincount(x.score.values,minlength=MX+1).astype(float)
    b=np.bincount(x.score.values,weights=x.target_12m.values.astype(float),minlength=MX+1)
    CNm[t,1:]=np.cumsum(c[SC]); CBm[t,1:]=np.cumsum(b[SC])
G=sorted(set([0]+[int(np.searchsorted(CN,q*N)) for q in np.linspace(.004,.996,90)]+[K]))
NG=len(G); MINN=.015*N; NB=10
def rdi(i,j):
    n=CN[G[j]]-CN[G[i]]; b=CB[G[j]]-CB[G[i]]
    return n,b,(b/n if n>0 else np.nan)
CIC={}
def ci(i,j):
    if (i,j) not in CIC:
        n,b,_=rdi(i,j); CIC[(i,j)]=J(int(round(b)),int(round(n)))
    return CIC[(i,j)]
def gap(i,j,k):
    a1,b1=ci(i,j); a2,b2=ci(j,k)
    if b1>=a2: return None
    for t in range(NM):
        n1=CNm[t,G[j]]-CNm[t,G[i]]; d1=CBm[t,G[j]]-CBm[t,G[i]]
        n2=CNm[t,G[k]]-CNm[t,G[j]]; d2=CBm[t,G[k]]-CBm[t,G[j]]
        if n1<=0 or n2<=0: continue
        if d1/n1>=d2/n2: return None
    return a2-b1
NEG=-1.0
# dp[b][i][j] = mejor separacion minima usando b bines mas, con el actual en [i,j)
dp=np.full((NB+1,NG,NG),NEG); nx=np.full((NB+1,NG,NG),-1,dtype=int)
for i in range(NG):
    for j in range(i+1,NG):
        if rdi(i,j)[0]>=MINN and G[j]==K: dp[1,i,j]=1e9
for b in range(2,NB+1):
    for i in range(NG-1,-1,-1):
        for j in range(i+1,NG):
            if rdi(i,j)[0]<MINN: continue
            bb=NEG; bk=-1
            for k in range(j+1,NG):
                if dp[b-1,j,k]<=NEG: continue
                if rdi(j,k)[0]<MINN: continue
                gg=gap(i,j,k)
                if gg is None: continue
                v=min(gg,dp[b-1,j,k])
                if v>bb: bb,bk=v,k
            if bb>NEG: dp[b,i,j]=bb; nx[b,i,j]=bk
cand=[(dp[NB,0,j],j) for j in range(1,NG) if dp[NB,0,j]>NEG]
print("="*104)
print("  LOS 10 BINES QUE EL LIBRO SI SOSTIENE")
print("  exactamente 10 · IC95 disjuntos · sin cruces en los %d meses · min %.1f%% por bin" % (NM,1e2*MINN/N))
print("="*104)
if not cand:
    print("  sin solucion con esas restricciones")
else:
    v,j=max(cand); i=0; cuts=[G[0],G[j]]; b=NB
    while nx[b,i,j]!=-1:
        i,j,b=j,nx[b,i,j],b-1; cuts.append(G[j])
    print("  separacion mas debil entre bines contiguos: %.3f pp" % (1e2*v))
    print()
    print("    bin  puntaje       n      %N     RD 12m     IC95              APETITO SUGERIDO")
    prev=None; sug=[]
    for b2 in range(len(cuts)-1):
        p,q=cuts[b2],cuts[b2+1]
        n=CN[q]-CN[p]; dd=CB[q]-CB[p]; r=dd/n; a,c=J(int(round(dd)),int(round(n)))
        sug.append(round(1e2*r,1))
        print("    %2d   %4d-%-4d %8s  %5.1f%%   %7.3f%%  [%6.3f%%,%7.3f%%]      %5.1f%%" % (
            b2+1,SC[q-1],SC[p],f"{int(n):,}",1e2*n/N,1e2*r,1e2*a,1e2*c,1e2*r))
        prev=r
    TH=[int(SC[c-1]) for c in cuts[1:-1]]
    print()
    print("    umbrales: %s" % " | ".join(map(str,TH)))
    print()
    print("    apetitos pedidos  : " + "  ".join("%5.1f"%x for x in [1.8,4.7,5.6,7.8,8.8,12.8,16.1,18.8,25.1,33.5]))
    print("    apetitos que da   : " + "  ".join("%5.1f"%x for x in sug))
    print("    diferencia        : " + "  ".join("%+5.1f"%(sug[k]-[1.8,4.7,5.6,7.8,8.8,12.8,16.1,18.8,25.1,33.5][k]) for k in range(10)))
    np.save('_th4.npy',np.array(TH))
