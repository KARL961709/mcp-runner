# -*- coding: utf-8 -*-
"""Calce pd_cal vs RD por GRUPO DE RIESGO (banda de puntuacion) x NODO, para PP_FACIL.
Compara calibrador GENERAL (A) vs POR NODO (C). Cadena desplegada (calib -> delta ancla
(ti,nodo) -> +lambda*ft -> Vasicek), puntuacion = 1000*(1-pd_pit), banda G del usuario.
Ventana madura 202311-202507 (RD = target_12m real). Read-only."""
import os, sys, json
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import probit
import calibradores as C
DATA = os.path.join(ROOT, 'data'); TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"; OUT = os.path.join(ROOT, 'outputs')
COVID = set(f'2020{m:02d}' for m in range(1, 13))
Z1_INI, MATURE_FIN = '202311', '202507'; RHO = 0.0332; LAM = 1.0; MALOS_MIN_CAL = 100
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
CB = {sp: json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json')))[sp]['chosen'] for sp in ['PP_FACIL', 'PP_CD']}
beta = float(json.load(open(os.path.join(OUT, 'json', 'ciclo_panel.json')))['clean']['beta_ma3'])


def grupo(pt):
    for th, g in [(993, 'G1'), (972, 'G2'), (959, 'G3'), (921, 'G4'), (884, 'G5'), (850, 'G6')]:
        if pt >= th:
            return g
    return 'GR'


df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str); df['y'] = df['target_12m'].astype(float)
# macro ft
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc_full = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl']
ipc_ma3 = ipc_full.rolling(3, min_periods=1).mean()
mat0 = df[(df.flg_clean == 1) & df.y.notna()].groupby('codmes')['y'].mean()
rd_hist = mat0[(mat0.index >= '201901') & (mat0.index <= '202505') & ~mat0.index.isin(COVID)]
mu = float(ipc_ma3.loc[(ipc_ma3.index >= Z1_INI) & (ipc_ma3.index <= '202505')].mean())
d_raw = beta * (ipc_ma3 - mu)
lo, hi = np.nanpercentile(d_raw.reindex(rd_hist.index).values, [5, 95]); d_t = d_raw.clip(lo, hi)

sp = 'PP_FACIL'
fit, ap = C.CALIBS[CB[sp]]
z = df[(df.sub_producto == sp) & (df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() &
       (df.codmes >= Z1_INI) & (df.codmes <= MATURE_FIN)].copy()
z['p'] = z['pd_raw'].astype(float); z['ft'] = d_t.reindex(z['codmes']).values


def deltas_for(zc_col, lra_by):
    dd = {}
    for k, g in z.groupby(['tipo_ingreso', 'nodo']):
        zc, ft, tgt = g[zc_col].values, g['ft'].values, lra_by[k]
        try: dd[k] = brentq(lambda d: Phi((zc + d + LAM * ft) / np.sqrt(1 - RHO)).mean() - tgt, -8, 8)
        except Exception: dd[k] = 0.0
    return dd


lra_by = {k: float(g['y'].mean()) for k, g in z.groupby(['tipo_ingreso', 'nodo'])}
# A: calibrador general
parA = fit(z['p'].values, z['y'].values)
z['zcA'] = Phinv(clp(ap(z['p'].values, parA)))
ddA = deltas_for('zcA', lra_by)
z['pdA'] = Phi((z['zcA'].values + z.set_index(['tipo_ingreso', 'nodo']).index.map(ddA).values + LAM * z['ft'].values) / np.sqrt(1 - RHO))
# C: calibrador por nodo (fallback si malos<MIN)
parC = {}
for nd, g in z.groupby('nodo'):
    parC[nd] = fit(g['p'].values, g['y'].values) if g['y'].sum() >= MALOS_MIN_CAL else parA
z['zcC'] = 0.0
for nd, g in z.groupby('nodo'):
    z.loc[g.index, 'zcC'] = Phinv(clp(ap(g['p'].values, parC[nd])))
ddC = deltas_for('zcC', lra_by)
z['pdC'] = Phi((z['zcC'].values + z.set_index(['tipo_ingreso', 'nodo']).index.map(ddC).values + LAM * z['ft'].values) / np.sqrt(1 - RHO))

z['gA'] = (1000 * (1 - z['pdA'])).round().apply(grupo)
z['gC'] = (1000 * (1 - z['pdC'])).round().apply(grupo)
GORD = ['G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'GR']


def tabla(design, gcol, pcol):
    print('\n===== %s : calce pd_cal vs RD por NODO x GRUPO =====' % design)
    rows = []
    for nd in sorted(z['nodo'].unique()):
        for g in GORD:
            s = z[(z.nodo == nd) & (z[gcol] == g)]
            if len(s) < 50 or s['y'].sum() < 5:
                continue
            pd_c, rd = float(s[pcol].mean()), float(s['y'].mean())
            rows.append({'nodo': nd, 'g': g, 'n': len(s), 'malos': int(s['y'].sum()), 'pd': pd_c, 'rd': rd, 'ec': pd_c / rd - 1})
    r = pd.DataFrame(rows)
    for nd in sorted(r['nodo'].unique()):
        for _, x in r[r.nodo == nd].iterrows():
            print('  %-8s %-3s  n=%6d malos=%5d  pd=%6.2f%%  rd=%6.2f%%  |EC|=%+6.1f%%' % (
                x.nodo, x.g, x.n, x.malos, x.pd * 100, x.rd * 100, x.ec * 100))
    wec = (r['malos'] * r['ec'].abs()).sum() / r['malos'].sum()
    print('  --> |EC| ponderado por malos (nodo x grupo) = %.2f%%   (%d celdas)' % (wec * 100, len(r)))
    return wec


wA = tabla('A  GENERAL', 'gA', 'pdA')
wC = tabla('C  POR NODO', 'gC', 'pdC')
print('\n==================== RESUMEN (cada uno con SU banda) ====================')
print('  |EC| ponderado (nodo x grupo):  A general = %.2f%%   C por-nodo = %.2f%%   -> mejor: %s' % (
    wA * 100, wC * 100, 'C (por nodo)' if wC < wA else 'A (general)'))

# ---- BANDA UNICA (= gA, la misma para ambos): gap |PD - RD| en pp, general vs por-nodo ----
print('\n===== BANDA UNICA (=gA, misma para ambos) : gap |PD - RD| en pp =====')
print('  nodo     g   malos    RD      pd_A     pd_C    |gap|A   |gap|C   mejor')
ru = []
for nd in sorted(z['nodo'].unique()):
    for g in GORD:
        s = z[(z.nodo == nd) & (z.gA == g)]
        if len(s) < 50 or s['y'].sum() < 5:
            continue
        rd, pA, pC = float(s['y'].mean()), float(s['pdA'].mean()), float(s['pdC'].mean())
        gA, gC = abs(pA - rd), abs(pC - rd)
        ru.append({'malos': int(s['y'].sum()), 'gA': gA, 'gC': gC})
        print('  %-8s %-3s %5d  %6.2f%%  %6.2f%%  %6.2f%%  %5.2fpp  %5.2fpp  %s' % (
            nd, g, int(s['y'].sum()), rd * 100, pA * 100, pC * 100, gA * 100, gC * 100, 'C' if gC < gA else 'A'))
ru = pd.DataFrame(ru)
wgA = (ru.malos * ru.gA).sum() / ru.malos.sum(); wgC = (ru.malos * ru.gC).sum() / ru.malos.sum()
print('  --> |gap| ponderado por malos:  A general = %.3f pp   C por-nodo = %.3f pp   -> menor: %s' % (
    wgA * 100, wgC * 100, 'C (por nodo)' if wgC < wgA else 'A (general)'))
