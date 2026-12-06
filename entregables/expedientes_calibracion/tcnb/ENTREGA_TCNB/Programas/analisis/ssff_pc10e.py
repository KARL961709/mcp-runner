# -*- coding: utf-8 -*-
"""PASO 3: la escala con el MAXIMO de bines que son estadisticamente distintos
entre si y no se cruzan en ningun mes."""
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
# grilla de posiciones candidatas por cuantil de poblacion
G=sorted(set([0]+[int(np.searchsorted(CN,q*N)) for q in np.linspace(.004,.996,90)]+[K]))
NG=len(G); MINN=.008*N
def bin_ok(i,j):
    n=CN[G[j]]-CN[G[i]]
    return n>=MINN
def rd(i,j):
    n=CN[G[j]]-CN[G[i]]; b=CB[G[j]]-CB[G[i]]
    return n,b,(b/n if n>0 else np.nan)
def ci(i,j):
    n,b,r=rd(i,j); return J(int(round(b)),int(round(n)))
def frontera(i,j,k):
    """bins [i,j) y [j,k): separados estadisticamente y sin cruzarse ningun mes"""
    a1,b1=ci(i,j); a2,b2=ci(j,k)
    if not (b1 < a2): return False
    for t in range(NM):
        n1=CNm[t,G[j]]-CNm[t,G[i]]; d1=CBm[t,G[j]]-CBm[t,G[i]]
        n2=CNm[t,G[k]]-CNm[t,G[j]]; d2=CBm[t,G[k]]-CBm[t,G[j]]
        if n1<=0 or n2<=0: continue
        if d1/n1 >= d2/n2: return False
    return True
NEG=-10**9
best=np.full((NG,NG),NEG); nxt=np.full((NG,NG),-1,dtype=int)
for i in range(NG-1,-1,-1):
    for j in range(NG-1,i,-1):
        if not bin_ok(i,j): continue
        if G[j]==K: best[i,j]=1; nxt[i,j]=-1; continue
        b=NEG; bk=-1
        for k in range(j+1,NG):
            if not bin_ok(j,k): continue
            if best[j,k]<=NEG: continue
            if not frontera(i,j,k): continue
            if 1+best[j,k]>b: b,bk=1+best[j,k],k
        if b>NEG: best[i,j]=b; nxt[i,j]=bk
bi=max(((0,j) for j in range(1,NG) if best[0,j]>NEG), key=lambda p: best[p[0],p[1]], default=None)
print("="*104)
print("  PASO 3 · MAXIMO DE BINES ESTADISTICAMENTE DISTINTOS Y SIN CRUCES")
print("="*104)
print("  criterio: el IC95 de cada bin NO se toca con el del siguiente, y la RD ordena")
print("  en los %d meses. Minimo %.1f%% de la poblacion por bin." % (NM,1e2*MINN/N))
if bi is None:
    print("  sin solucion")
else:
    i,j=bi; cuts=[G[i],G[j]]
    while nxt[i,j]!=-1:
        i,j=j,nxt[i,j]; cuts.append(G[j])
    print("  -> %d bines" % best[bi])
    print()
    print("    bin  puntaje       n      %N     RD 12m     IC95               salto vs anterior")
    prev=None
    for b in range(len(cuts)-1):
        p,q=cuts[b],cuts[b+1]
        n=CN[q]-CN[p]; dd=CB[q]-CB[p]; r=dd/n; a,c=J(int(round(dd)),int(round(n)))
        print("    %2d   %4d-%-4d %8s  %5.1f%%   %7.3f%%  [%6.3f%%,%7.3f%%]   %s" % (
            b+1,SC[q-1],SC[p],f"{int(n):,}",1e2*n/N,1e2*r,1e2*a,1e2*c,
            ("%+6.2f pp" % (1e2*(r-prev))) if prev is not None else "     -"))
        prev=r
    TH=[int(SC[c-1]) for c in cuts[1:-1]]
    print()
    print("    umbrales: %s" % " | ".join(map(str,TH)))
    np.save('_th3.npy',np.array(TH))
