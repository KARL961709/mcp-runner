# -*- coding: utf-8 -*-
import warnings, numpy as np, pandas as pd
from scipy.stats import beta as bdist
warnings.filterwarnings('ignore')
APT=[.018,.047,.056,.078,.088,.128,.161,.188,.251,.335]; NB=len(APT)
J=lambda dd,n:(float(bdist.ppf(.025,dd+.5,n-dd+.5)),float(bdist.ppf(.975,dd+.5,n-dd+.5)))
D=pd.read_pickle('_pob.pkl'); N=len(D); MX=int(D.score.max())
cnt=np.bincount(D.score.values,minlength=MX+1).astype(float)
bad=np.bincount(D.score.values,weights=D.target_12m.values.astype(float),minlength=MX+1)
SC=np.array([s for s in range(MX,-1,-1) if cnt[s]>0])
CN=np.concatenate([[0.],np.cumsum(cnt[SC])]); CB=np.concatenate([[0.],np.cumsum(bad[SC])])
K=len(SC); MINN=int(.01*N)
def st(i,j):
    n=CN[j]-CN[i]; b=CB[j]-CB[i]
    return n,b,(b/n if n>0 else np.nan)

# ---------------- DP: minimizar desvio RELATIVO contra los 10 apetitos ----------------
INF=1e18
dp=np.full((NB+1,K+1),INF); back=np.zeros((NB+1,K+1),dtype=int)
dp[NB,K]=0.
for b in range(NB-1,-1,-1):
    for i in range(K):
        best=INF; bj=-1
        for j in range(i+1,K+1):
            n,bb,rd=st(i,j)
            if n<MINN: continue
            if dp[b+1,j]>=INF: continue
            c=dp[b+1,j]+(n/N)*abs(rd-APT[b])/APT[b]
            if c<best: best,bj=c,j
        dp[b,i]=best; back[b,i]=bj
cut=[0]; i=0
for b in range(NB):
    i=back[b,i]; cut.append(i)
TH1=[int(SC[c-1]) for c in cut[1:-1]]      # umbrales = ultimo score de cada bin salvo el ultimo
def reporte(cutpos, titulo, apt=APT):
    print("="*104); print("  %s" % titulo); print("="*104)
    print("    bin  puntaje        n      %N     apetito   RD 12m     IC95              desvio")
    ok=0; rds=[]
    for b in range(len(cutpos)-1):
        i,j=cutpos[b],cutpos[b+1]
        n,bb,rd=st(i,j); a,c=J(int(bb),int(n)); rds.append(rd)
        ap=apt[b] if b<len(apt) else None
        v=bool(ap and a<=ap<=c); ok+=v
        print("    %2d   %4d-%-4d %8s  %5.1f%%   %s  %7.3f%%  [%6.3f%%,%7.3f%%]  %s %s" % (
            b+1, SC[j-1], SC[i], f"{int(n):,}", 1e2*n/N,
            ('%6.2f%%'%(1e2*ap)) if ap else '     -', 1e2*rd, 1e2*a, 1e2*c,
            ('%+6.0f bps'%(1e4*(rd-ap))) if ap else '          ', 'ok' if v else ('x' if ap else '')))
    print("    -> %d de %d apetitos dentro del IC95   ·   RD monotona: %s" % (
        ok, len(apt), all(rds[k]<rds[k+1] for k in range(len(rds)-1))))
    return rds
rds1=reporte(cut, "PROPUESTA 1 · los 10 bines pedidos, optimo global por programacion dinamica")
np.save('_cut1.npy', np.array(cut))
