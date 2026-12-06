# -*- coding: utf-8 -*-
"""Overlay DIRTY (D1): la poblacion dirty (flg_clean=0) se califica como el modelo
CLEAN (mismo calibrador elegido por el benchmark) + un corrimiento de NIVEL (probit)
que la lleva a su RD. No calibracion por celda (dirty es delgado). PIT (ft, lambda)
igual que clean. Ventana asentada 202311-202505 (reparo #4). Parametros del JSON PIT.
"""
import os
import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import calibradores as C  # noqa: E402

DATA = os.path.join(ROOT, 'data')
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
OUT = os.path.join(ROOT, 'outputs')
Z1_INI, MATURE_FIN = '202311', '202505'
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)

pit_json = json.load(open(os.path.join(OUT, 'json', 'pit_transformation.json')))
bench = json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json')))
CALIB_BY_SP = {sp: bench[sp]['chosen'] for sp in bench}
beta, mu, (lo, hi) = pit_json['beta_panel'], pit_json['mu_ipc'], pit_json['cap']
RHO, LAM = pit_json['rho'], pit_json['lambda']

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)

ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc_obs = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl']
ipc_proy = ipc[ipc.fuente != 'observado'].set_index('codmes')['infl'] if (ipc.fuente != 'observado').any() else pd.Series(dtype=float)
ipc_ma3 = ipc_obs.combine_first(ipc_proy).sort_index().rolling(3, min_periods=1).mean()
d_t = (beta * (ipc_ma3 - mu)).clip(lo, hi)

base = df[df.pd_raw.notna() & df.y.notna() & (df.codmes >= Z1_INI) & (df.codmes <= MATURE_FIN)].copy()
base['p'] = base['pd_raw'].astype(float)
clean = base[base.flg_clean == 1]
dirty = base[base.flg_clean == 0]

print("== DIRTY overlay ==  calibrador=%s  lambda=%.2f  rho=%.4f" % (CALIB_BY_SP, LAM, RHO))
print("%-9s %7s %6s %8s %8s %9s %8s" % ("subprod", "n_dir", "malos", "RD_dir", "RD_cln", "delta", "calce"))
rows = {}
for sp in ['PP_FACIL', 'PP_CD']:
    cl, di = clean[clean.sub_producto == sp], dirty[dirty.sub_producto == sp]
    fit, ap = C.CALIBS[CALIB_BY_SP[sp]]
    par = fit(cl['p'].values, cl['y'].values)
    pce_di = ap(di['p'].values, par)
    rd_di, rd_cl = di['y'].mean(), cl['y'].mean()
    if len(di) >= 200:
        delta = Phinv(clp(rd_di)) - Phinv(clp(pce_di.mean()))
        src = 'propio'
    else:
        delta = rows['PP_FACIL']['delta']
        src = 'hereda PP_FACIL'
    pd_ttc_di = Phi(Phinv(clp(pce_di)) + delta)
    dd = d_t.reindex(di['codmes']).values
    pd_pit_di = Phi((Phinv(clp(pd_ttc_di)) + LAM * dd) / np.sqrt(1 - RHO))
    calce = pd_pit_di.mean() / rd_di - 1 if rd_di > 0 else np.nan
    rows[sp] = {'delta': float(delta), 'rd_dirty': float(rd_di), 'rd_clean': float(rd_cl),
                'n': int(len(di)), 'malos': int(di['y'].sum()), 'calce': float(calce), 'src': src}
    print("%-9s %7d %6d %7.2f%% %7.2f%% %+8.3f %7.1f%% (%s)"
          % (sp, len(di), int(di['y'].sum()), rd_di * 100, rd_cl * 100, delta, calce * 100, src))

print("\n  dirty vs clean: RD dirty = %.1fx la clean (PP_FACIL) -> el overlay sube el nivel."
      % (rows['PP_FACIL']['rd_dirty'] / rows['PP_FACIL']['rd_clean']))
print("  NOTA: PP_CD dirty tiene pocos obs -> hereda el nivel de PP_FACIL (documentado, va a MoC A).")
json.dump(rows, open(os.path.join(OUT, 'json', 'dirty_overlay.json'), 'w'), indent=2)
print("guardado -> outputs/json/dirty_overlay.json")
