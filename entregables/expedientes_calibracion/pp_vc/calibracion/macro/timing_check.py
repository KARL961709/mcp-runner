# -*- coding: utf-8 -*-
"""Chequeos que pidio el usuario:
  1) timing de la macro: IPC contemporaneo (MA3m) vs MIRAR ADELANTE (lead 1 trim.,
     y promedio del horizonte 12m c+1..c+12, que es el que 'vive' la cohorte a 12m).
     Como la RD_c es el outcome a 12m, el regresor conceptualmente alineado es el
     forward-12m. Se compara R2/beta/t-HAC sobre la ventana ancha.
  2) dirty: puede identificar su PROPIO rho / lambda? (n, malos, meses, Var(probit)).
"""
import os
import sys
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit  # noqa: E402

DATA = os.path.join(ROOT, 'data')
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
COVID = set(f'2020{m:02d}' for m in range(1, 13))

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc_obs = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl'].sort_index()
ipc_ma3 = ipc_obs.rolling(3, min_periods=1).mean()


def add_m(cm, k):
    y, m = int(cm[:4]), int(cm[4:])
    m += k
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return '%04d%02d' % (y, m)


cl = df[(df.flg_clean == 1) & df.target_12m.notna()]
rd = cl.groupby('codmes')['target_12m'].mean()
rd = rd[(rd.index >= '201901') & (rd.index <= '202505') & ~rd.index.isin(COVID)]
idx = rd.index

# regresores de distinto timing
x_contemp = ipc_ma3.reindex(idx)                                   # actual (MA3m trailing)
x_lead3 = pd.Series({c: ipc_ma3.get(add_m(c, 3), np.nan) for c in idx})   # +1 trimestre
x_fwd12 = pd.Series({c: np.nanmean([ipc_obs.get(add_m(c, h), np.nan) for h in range(1, 13)]) for c in idx})  # horizonte 12m

print("== 1) Timing de la macro: probit(RD_c) ~ IPC  (ventana %s-%s, n=%d) ==" % (idx.min(), idx.max(), len(idx)))
print("  %-22s %7s %8s %8s   %s" % ("regresor", "R2", "beta", "t-HAC", "nota"))
z = probit(rd.values)
for name, x, nota in [('contemporaneo MA3m', x_contemp, 'el desplegado'),
                      ('lead +1 trimestre', x_lead3, 'mira 3m adelante'),
                      ('forward horizonte 12m', x_fwd12, 'promedio c+1..c+12 (alineado al target)')]:
    xv = x.reindex(idx).values.astype(float)
    ok = np.isfinite(xv)
    r = ols_hac(z[ok], xv[ok])
    print("  %-22s %7.3f %8.4f %8.2f   %s" % (name, r['r2'], r['beta'][1], r['t'][1], nota))
print("  corr(contemp, fwd12) = %.3f   corr(contemp, lead3) = %.3f"
      % (x_contemp.corr(x_fwd12), x_contemp.corr(x_lead3)))

# 2) dirty: identificabilidad de rho/lambda propios
print("\n== 2) Dirty: puede identificar rho/lambda PROPIOS? ==")
for tag, cond in [('clean', df.flg_clean == 1), ('dirty', df.flg_clean == 0)]:
    d = df[cond & df.target_12m.notna()]
    s = d.groupby('codmes')['target_12m'].agg(['size', 'mean'])
    s = s[(s.index >= '201901') & (s.index <= '202505') & ~s.index.isin(COVID) & (s['mean'] > 0) & (s['mean'] < 1)]
    zz = probit(s['mean'].values)
    v = float(np.var(zz, ddof=1))
    rho = v / (1 + v)
    print("  %-6s meses=%2d  malos_tot=%6d  n/mes(med)=%5.0f  Var(probit)=%.4f  rho_raw=%.4f"
          % (tag, len(s), int(d['target_12m'].sum()), s['size'].median(), v, rho))
print("  -> dirty: pocos meses/malos -> rho/lambda propios de ALTA varianza (no identificables);")
print("     se heredan de clean (mismo ciclo) y dirty solo lleva su NIVEL. Bias-varianza: heredar gana.")
