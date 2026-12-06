# -*- coding: utf-8 -*-
"""Construye las series de RD mensuales de PP VC (todas las vistas) y hace un
primer test macro: probit(RD_t) ~ IPC_t contemporaneo (lag 0), por vista.
Ventana amplia 201901-202507 excl COVID 2020. Metodo TC No Bank.

Vistas:
  ibk_clean, ibk_cd        (del parquet IBK individual)
  ssff_clean, ssff_cd      (junto = RD ponderada de las 5 entidades)
  por entidad              (para el ciclo/panel)
"""
import os
import sys
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # calibracion/
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit  # noqa: E402
DATA = os.path.join(ROOT, 'data')
TCNB_DATA = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
OUT = os.path.join(ROOT, 'outputs', 'csv')
os.makedirs(OUT, exist_ok=True)

COVID = set(f'2020{m:02d}' for m in range(1, 13))
ENT = ['01', '02', '04', '06', '142']

# --- IBK desde el parquet individual ---
df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
mat = df[df['target_12m'].notna()].copy()
mat['t'] = mat['target_12m'].astype(float)


def rd_by_codmes(d, mask):
    g = d[mask].groupby('codmes')['t'].agg(['size', 'mean']).rename(columns={'size': 'n', 'mean': 'rd'})
    return g


ibk_clean = rd_by_codmes(mat, mat['flg_clean'] == 1)
ibk_cd = rd_by_codmes(mat, mat['flg_clean'].isin([0, 1]))

# --- SS.FF junto (ponderada) desde los paneles ---
cd = pd.read_csv(os.path.join(DATA, 'ssff_panel_cd.csv'), dtype={'codmes': str})
cl = pd.read_csv(os.path.join(DATA, 'ssff_panel_clean.csv'), dtype={'codmes': str})


def junto(panel):
    num = sum(panel[f'n_{e}'] * panel[f'rd_{e}'] / 100.0 for e in ENT)
    den = sum(panel[f'n_{e}'] for e in ENT)
    out = pd.DataFrame({'codmes': panel['codmes'], 'n': den, 'rd': (num / den)})
    return out.set_index('codmes')


ssff_cd = junto(cd)
ssff_clean = junto(cl)

# --- serie maestra de RD (todas las vistas) ---
S = pd.DataFrame(index=sorted(set(ibk_cd.index) | set(ssff_cd.index)))
S['rd_ibk_clean'] = ibk_clean['rd']
S['rd_ibk_cd'] = ibk_cd['rd']
S['rd_ssff_clean'] = ssff_clean['rd']
S['rd_ssff_cd'] = ssff_cd['rd']
S['n_ibk'] = ibk_cd['n']
S['n_ssff'] = ssff_cd['n']
S = S.reset_index().rename(columns={'index': 'codmes'})
S = S[(S['codmes'] >= '201901') & (S['codmes'] <= '202507')].sort_values('codmes').reset_index(drop=True)
S.to_csv(os.path.join(OUT, 'rd_series_ppvc.csv'), index=False)
print("rd_series_ppvc.csv:", S.shape, S['codmes'].iloc[0], "..", S['codmes'].iloc[-1])

# --- IPC contemporaneo (infl = var 12m) desde macro_tcnb.csv ---
macro = pd.read_csv(os.path.join(TCNB_DATA, 'macro_tcnb.csv'), dtype={'codmes': str})
macro = macro[macro['fuente'] == 'observado'][['codmes', 'infl']]
print("IPC observado:", macro['codmes'].min(), "..", macro['codmes'].max())

M = S.merge(macro, on='codmes', how='inner')
M = M[~M['codmes'].isin(COVID)].reset_index(drop=True)
# IPC trimestral (promedio movil 3m) para la exploracion
M['infl_q'] = M['infl'].rolling(3, min_periods=1).mean()
print("\nmerge RD x IPC (excl COVID):", len(M), "meses", M['codmes'].iloc[0], "..", M['codmes'].iloc[-1])


def probit_fit(y_rd, x):
    r = ols_hac(probit(y_rd), np.asarray(x, float), maxlags=4)
    return r['r2'], r['beta'][1], r['p'][1], r['n']


print("\n== probit(RD_t) ~ IPC_t contemporaneo (lag 0), HAC ==")
print("%-16s %6s %8s %9s %6s" % ("vista", "R2", "beta", "p", "n"))
for v in ['rd_ssff_cd', 'rd_ssff_clean', 'rd_ibk_cd', 'rd_ibk_clean']:
    r2, b, p, n = probit_fit(M[v].values, M['infl'].values)
    print("%-16s %6.3f %8.4f %9.2e %6d" % (v, r2, b, p, n))

print("\n== mismo con IPC TRIMESTRAL (prom 3m) ==")
print("%-16s %6s %8s %9s %6s" % ("vista", "R2", "beta", "p", "n"))
for v in ['rd_ssff_cd', 'rd_ssff_clean', 'rd_ibk_cd', 'rd_ibk_clean']:
    r2, b, p, n = probit_fit(M[v].values, M['infl_q'].values)
    print("%-16s %6.3f %8.4f %9.2e %6d" % (v, r2, b, p, n))
