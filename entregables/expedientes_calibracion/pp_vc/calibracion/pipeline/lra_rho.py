# -*- coding: utf-8 -*-
"""LRA por celda (cruda + estandarizada a mezcla reciente) y rho Vasicek (MoM +
piso Basel). Metodo TC No Bank. IBK clean, Z1 = 202311-202507 (scoreado+maduro).
"""
import os
import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit  # noqa: E402

DATA = os.path.join(ROOT, 'data')
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
OUT = os.path.join(ROOT, 'outputs')
COVID = set(f'2020{m:02d}' for m in range(1, 13))
Z1_INI, Z1_FIN = '202311', '202507'
MATURE_FIN = '202505'       # ancla LRA solo sobre cohortes ASENTADAS (00_madurez); 202506-07 = anada reciente no asentada
MIX_INI = '202411'          # mezcla de referencia = regimen vigente
RHO_FLOOR = 0.0332

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['t'] = df['target_12m'].astype('float')

# --- Z1: IBK clean, scoreado + maduro + ASENTADO (ancla LRA) ---
z1 = df[(df.flg_clean == 1) & (df.pd_raw.notna()) & (df.t.notna()) &
        (df.codmes >= Z1_INI) & (df.codmes <= MATURE_FIN)].copy()
print("Z1 clean (asentado):", len(z1), "filas  %s-%s" % (Z1_INI, MATURE_FIN))


def lra_crude(d):
    """LRA = MEDIA POOLED de la RD (tasa realizada Sum(malos)/Sum(n), estandar; reparo #4).
    Devuelve (pooled, media_mensual-info)."""
    g = d.groupby('codmes')['t'].mean()
    return float(d['t'].mean()), float(g.mean())


def lra_std(d, deciles=10, min_cob=0.90):
    """RD estandarizada a la mezcla de deciles de pd_raw del regimen vigente."""
    d = d.copy()
    try:
        d['dec'] = pd.qcut(d['pd_raw'], deciles, labels=False, duplicates='drop')
    except ValueError:
        return np.nan
    ref = d[d['codmes'] >= MIX_INI]
    if len(ref) < 100:
        return np.nan
    w = ref['dec'].value_counts(normalize=True)
    monthly = []
    for cm, g in d.groupby('codmes'):
        rd_dec = g.groupby('dec')['t'].mean()
        cob = float(w.reindex(rd_dec.index).sum())
        if cob >= min_cob:
            monthly.append(float((w.reindex(rd_dec.index) * rd_dec).sum() / cob))
    return float(np.median(monthly)) if monthly else np.nan


print("\n== LRA por celda (sub_producto x tipo_ingreso x nodo) = MEDIA RD mensual ==")
print("%-9s %-7s %-7s %7s %6s %8s %8s" % ("subprod", "tiping", "nodo", "n", "malos", "LRA_med", "RD_pool"))
lra_cells = {}
for (sp, ti, nd), g in z1.groupby(['sub_producto', 'tipo_ingreso', 'nodo']):
    mean_m, pool = lra_crude(g)
    malos = int(g['t'].sum())
    flag = "  <-- pocos malos" if malos < 30 else ""
    print("%-9s %-7s %-7s %7d %6d %7.2f%% %7.2f%%%s" % (sp, ti, nd, len(g), malos, mean_m * 100, pool * 100, flag))
    lra_cells["%s|%s|%s" % (sp, ti, nd)] = {'n': len(g), 'malos': malos, 'lra': mean_m, 'rd_pool': pool}

print("\n== LRA por sub_producto: media-mensual (desplegada) vs estandarizada a mezcla %s+ (info) ==" % MIX_INI)
print("%-9s %7s %9s %9s %9s" % ("subprod", "n", "LRA_med", "LRA_std", "delta_bps"))
lra_sp = {}
for sp, g in z1.groupby('sub_producto'):
    mean_m, pool = lra_crude(g)
    std = lra_std(g)
    print("%-9s %7d %8.2f%% %8.2f%% %+9.0f" % (sp, len(g), mean_m * 100, std * 100, (std - mean_m) * 1e4))
    lra_sp[sp] = {'lra': mean_m, 'lra_std': std, 'rd_pool': pool, 'n': len(g)}

# --- rho Vasicek (MoM) sobre la serie RD IBK clean, madura, excl COVID ---
mat = df[(df.flg_clean == 1) & (df.t.notna())].copy()
rd_mes = mat.groupby('codmes')['t'].agg(['size', 'mean']).rename(columns={'size': 'n', 'mean': 'rd'})
rd_mes = rd_mes[(rd_mes.index >= '201901') & (rd_mes.index <= Z1_FIN)]
rd_mes = rd_mes[~rd_mes.index.isin(COVID)]
z = probit(rd_mes['rd'].values)


def rho_mom(zv):
    v = float(np.var(zv, ddof=1))
    return v / (1 + v), v


rho_raw, var_raw = rho_mom(z)
# rho sobre el residuo despues de la macro (IPC MA3m) -- cuanto explica la macro
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl']
ipc_ma3 = ipc.rolling(3, min_periods=1).mean()
x = ipc_ma3.reindex(rd_mes.index).values
ok = np.isfinite(x)
res = z[ok] - ols_hac(z[ok], x[ok])['beta'] @ np.vstack([np.ones(ok.sum()), x[ok]])
rho_res, var_res = rho_mom(res)

rho_final = max(rho_raw, RHO_FLOOR)
print("\n== rho Vasicek (metodo de momentos), IBK clean, excl COVID, %d meses ==" % len(z))
print("  Var(probit RD) raw        = %.5f  -> rho_raw   = %.5f" % (var_raw, rho_raw))
print("  Var(residuo tras macro)   = %.5f  -> rho_resid = %.5f  (la macro explica %.0f%% de la var)"
      % (var_res, rho_res, 100 * (1 - var_res / var_raw)))
print("  piso Basel IRB retail     = %.4f" % RHO_FLOOR)
print("  --> rho_final = max(rho_raw, piso) = %.5f  %s" % (rho_final, "(ata el piso)" if rho_final == RHO_FLOOR else "(ata rho_raw)"))

os.makedirs(os.path.join(OUT, 'json'), exist_ok=True)
json.dump({'lra_cells': lra_cells, 'lra_sub_producto': lra_sp,
           'rho': {'raw': rho_raw, 'resid_post_macro': rho_res, 'floor': RHO_FLOOR, 'final': rho_final,
                   'var_raw': var_raw, 'n_meses': len(z)}},
          open(os.path.join(OUT, 'json', 'lra_rho.json'), 'w'), indent=2)
print("\nguardado -> outputs/json/lra_rho.json")
