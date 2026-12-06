# -*- coding: utf-8 -*-
"""Factor macro compuesto (marco SAE, FEN2026) para PP VC, con disciplina estadistica:
  1) extrae las variables PROYECTABLES (obs+proy Base/Opt/Pes) del Formato Proyeccion
  2) filtro por variable: signo economico correcto + significancia HAC incremental al IPC
  3) compuesto = suma estandarizada (signo economico) de las SOBREVIVIENTES  (1 loading)
  4) OOT rolling honesto: IPC solo vs IPC+compuesto  -> se acepta solo si baja el error OOT
Construible para produccion: todas las variables tienen senda proyectada en el marco.
"""
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\PP VC\calibracion\src')
from reg import ols_hac, probit  # noqa: E402

FEN = r'C:\Users\CARLOS\Downloads\FEN2026\FEN2026\Formato Proyección (Junio - 2026).xlsx'
PPVC = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\PP VC\calibracion'
TCNB = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data'
COVID = set(f'2020{m:02d}' for m in range(1, 13))

# ---- 1) variables SAE (observado) -> mensual ----
raw = pd.read_excel(FEN, sheet_name='Proyeccion SAE - Base', header=None)
names = [str(x) for x in raw.iloc[3].tolist()]


def findcol(sub, excl=None):
    for i, n in enumerate(names):
        nl = n.lower()
        if sub in nl and (excl is None or excl not in nl):
            return i
    return None


VARS = {  # variable -> (col, transform, signo economico esperado)
    'pbi_real': (findcol('pbi real'), 'g', -1),
    'di_real': (findcol('demanda interna'), 'g', -1),
    'sal_formal': (findcol('formal real', excl='informal'), 'g', -1),
    'sal_informal': (findcol('informal real'), 'g', -1),
    'desempleo': (findcol('desempleo'), 'n', +1),
    'renta_pc': (findcol('per c'), 'g', -1),
    'empleo_formal': (findcol('empleo formal'), 'g', -1),
}
dfx = raw.iloc[5:, :].copy()
dfx['fecha'] = pd.to_datetime(dfx[1], errors='coerce')
dfx = dfx.dropna(subset=['fecha'])
q = pd.DataFrame({'fecha': dfx['fecha'].values})
for v, (c, tr, sg) in VARS.items():
    if c is None:
        print('  OJO: no encontre columna para', v)
        continue
    q[v] = pd.to_numeric(dfx[c].values, errors='coerce')
q = q.set_index('fecha').resample('MS').interpolate('linear')
mac = pd.DataFrame(index=q.index)
for v, (c, tr, sg) in VARS.items():
    if c is None:
        continue
    mac[v] = (q[v].pct_change(12) * 100) if tr == 'g' else (q[v] * 1.0)
mac.index = mac.index.strftime('%Y%m')

# ---- RD PP VC (clean IBK) + IPC ----
df = pd.read_parquet(os.path.join(PPVC, 'data', 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)
rd = df[(df.flg_clean == 1) & df.y.notna()].groupby('codmes')['y'].mean()
rd = rd[(rd.index >= '201901') & (rd.index <= '202507') & ~rd.index.isin(COVID)]
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
i3 = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl'].rolling(3, min_periods=1).mean()
idx = rd.index
z = probit(rd.values)
xipc = i3.reindex(idx).values

# ---- 2) filtro por variable: signo + significancia HAC incremental al IPC ----
print("== Filtro por variable (probit(RD) ~ IPC + var, ventana %s-%s, n=%d) ==" % (idx.min(), idx.max(), len(idx)))
print("  %-14s %8s %7s %8s %6s %s" % ("variable", "coef", "t-HAC", "signo_ok", "sig", "veredicto"))
surv = []
for v, (c, tr, sg) in VARS.items():
    if c is None:
        continue
    xv = mac[v].reindex(idx).values.astype(float)
    ok = np.isfinite(xv) & np.isfinite(xipc)
    X = np.column_stack([xipc[ok], xv[ok]])
    r = ols_hac(z[ok], X)
    coef, t = r['beta'][2], r['t'][2]
    signo_ok = (np.sign(coef) == sg)
    sig = abs(t) >= 1.6
    keep = signo_ok and sig
    print("  %-14s %+8.4f %7.2f %8s %6s %s" % (v, coef, t, 'si' if signo_ok else 'NO', 'si' if sig else 'no',
                                               'SOBREVIVE' if keep else ('signo malo' if not signo_ok else 'no signif.')))
    if keep:
        surv.append((v, sg))

# ---- 3) compuesto = suma estandarizada (signo economico) de sobrevivientes ----
print("\n== Compuesto SAE (sobrevivientes: %s) ==" % ([s[0] for s in surv] or 'NINGUNA'))
if not surv:
    print("  Ninguna variable pasa el filtro (signo correcto + significancia). El IPC solo es el mejor factor defendible.")
    sys.exit(0)
comp = np.zeros(len(idx))
for v, sg in surv:
    xv = mac[v].reindex(idx).values.astype(float)
    mu, sd = np.nanmean(xv), np.nanstd(xv)
    comp += sg * (xv - mu) / sd
comp = comp / len(surv)
rc = ols_hac(z, np.column_stack([xipc, comp]))
print("  probit(RD) ~ IPC + compuesto:  R2=%.3f  coef_comp=%+.4f t=%.2f  (IPC solo R2=%.3f)"
      % (rc['r2'], rc['beta'][2], rc['t'][2], ols_hac(z, xipc)['r2']))

# ---- 4) OOT rolling honesto (expanding, predice probit(RD)_c con <=c-1) ----
meses = sorted(idx)
test = [m for m in meses if m >= '202401']   # holdouts point-in-time


zser = pd.Series(z, index=idx)


def oot(cols):
    err = []
    for c in test:
        tr = [m for m in meses if m < c]
        if len(tr) < 24:
            continue
        Xtr = np.column_stack([np.ones(len(tr))] + [pd.Series(col, index=idx).reindex(tr).values for col in cols])
        ytr = zser.reindex(tr).values
        m = np.isfinite(ytr) & np.all(np.isfinite(Xtr), axis=1)
        if m.sum() < 20:
            continue
        b, *_ = np.linalg.lstsq(Xtr[m], ytr[m], rcond=None)
        xc = np.array([1.0] + [float(pd.Series(col, index=idx).loc[c]) for col in cols])
        if not np.all(np.isfinite(xc)) or not np.isfinite(zser.loc[c]):
            continue
        err.append(abs(zser.loc[c] - xc @ b))
    return (float(np.mean(err)), len(err)) if err else (np.nan, 0)


e_ipc, n1 = oot([xipc])
e_both, n2 = oot([xipc, comp])
print("\n== OOT rolling point-in-time (MAE de probit(RD), holdouts %s+) ==" % test[0])
print("  IPC solo       : MAE=%.4f  (n=%d)" % (e_ipc, n1))
print("  IPC + compuesto: MAE=%.4f  (n=%d)   -> %s" % (e_both, n2,
      "MEJORA %.0f%%" % ((1 - e_both / e_ipc) * 100) if e_both < e_ipc else "NO mejora (%.0f%% peor)" % ((e_both / e_ipc - 1) * 100)))
print("\n  VEREDICTO: %s" % ("el compuesto SAE aporta fuera de muestra -> vale construirlo para produccion"
      if e_both < e_ipc * 0.98 else "el compuesto NO baja el OOT -> IPC solo se mantiene (bias-varianza)"))
