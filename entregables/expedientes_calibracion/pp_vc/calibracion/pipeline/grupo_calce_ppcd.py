# -*- coding: utf-8 -*-
"""Calce pd_cal vs RD por GRUPO DE RIESGO (banda puntuacion) PP_CD. Cortes del usuario
(G1>=990 G2>=956 G3>=910 G4>=855 G5<855). Cadena desplegada: isotonica -> delta ancla
jerarquica (ti,nodo->nodo->prod) -> +lambda*ft -> Vasicek. Ventana madura 202311-202507. Read-only."""
import os, sys, json
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import calibradores as C
DATA = os.path.join(ROOT, 'data'); TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"; OUT = os.path.join(ROOT, 'outputs')
COVID = set(f'2020{m:02d}' for m in range(1, 13))
Z1_INI, MATURE_FIN = '202311', '202507'; RHO = 0.0332; LAM = 1.0; MALOS_MIN = 30; NODO_MIN = 20
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
CB = {s: json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json')))[s]['chosen'] for s in ['PP_FACIL', 'PP_CD']}
beta = float(json.load(open(os.path.join(OUT, 'json', 'ciclo_panel.json')))['clean']['beta_ma3'])


def grupo(pt):
    for th, g in [(990, 'G1'), (956, 'G2'), (910, 'G3'), (855, 'G4')]:
        if pt >= th:
            return g
    return 'G5'


df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str); df['y'] = df['target_12m'].astype(float)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc_ma3 = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl'].rolling(3, min_periods=1).mean()
mat0 = df[(df.flg_clean == 1) & df.y.notna()].groupby('codmes')['y'].mean()
rd_hist = mat0[(mat0.index >= '201901') & (mat0.index <= '202505') & ~mat0.index.isin(COVID)]
mu = float(ipc_ma3.loc[(ipc_ma3.index >= Z1_INI) & (ipc_ma3.index <= '202505')].mean())
d_raw = beta * (ipc_ma3 - mu)
lo, hi = np.nanpercentile(d_raw.reindex(rd_hist.index).values, [5, 95]); d_t = d_raw.clip(lo, hi)

sp = 'PP_CD'
fit, ap = C.CALIBS[CB[sp]]
z = df[(df.sub_producto == sp) & (df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() &
       (df.codmes >= Z1_INI) & (df.codmes <= MATURE_FIN)].copy()
z['p'] = z['pd_raw'].astype(float); z['ft'] = d_t.reindex(z['codmes']).values
print('PP_CD clean maduro: n=%d malos=%d  nodos=%s  calibrador=%s' % (len(z), int(z['y'].sum()), sorted(z['nodo'].dropna().unique()), CB[sp]))

# ancla jerarquica (ti,nodo)->(nodo)->(prod) por viabilidad
v3 = set(k for k, v in z.groupby(['tipo_ingreso', 'nodo'])['y'].sum().items() if v >= MALOS_MIN)
vn = set(k for k, v in z.groupby(['nodo'])['y'].sum().items() if v >= NODO_MIN)


def akey(r):
    if (r['tipo_ingreso'], r['nodo']) in v3:
        return ('tn', r['tipo_ingreso'], r['nodo'])
    if r['nodo'] in vn:
        return ('n', r['nodo'])
    return ('p',)


z['anchor'] = z.apply(akey, axis=1)


def pop_of(k):
    if k[0] == 'tn':
        return z[(z.tipo_ingreso == k[1]) & (z.nodo == k[2])]
    if k[0] == 'n':
        return z[z.nodo == k[1]]
    return z


lra = {k: float(pop_of(k)['y'].mean()) for k in z['anchor'].unique()}
z['pcal'] = clp(ap(z['p'].values, fit(z['p'].values, z['y'].values)))
z['zc'] = Phinv(z['pcal'].values)
dd = {}
for k, g in z.groupby('anchor'):
    zc, ft, tgt = g['zc'].values, g['ft'].values, lra[k]
    try: dd[k] = brentq(lambda d: Phi((zc + d + LAM * ft) / np.sqrt(1 - RHO)).mean() - tgt, -8, 8)
    except Exception: dd[k] = 0.0
z['pd'] = Phi((z['zc'].values + z['anchor'].map(dd).values + LAM * z['ft'].values) / np.sqrt(1 - RHO))
z['g'] = (1000 * (1 - z['pd'])).round().apply(grupo)
GORD = ['G1', 'G2', 'G3', 'G4', 'G5']

print('\n===== PP_CD : calce pd_cal vs RD por GRUPO (todos los nodos) =====')
print('  grupo    n      malos    pd_cal    RD       |EC|')
for g in GORD:
    s = z[z.g == g]
    if len(s) == 0:
        continue
    pdc, rd = float(s['pd'].mean()), float(s['y'].mean())
    ec = pdc / rd - 1 if rd > 0 else np.nan
    print('  %-5s %6d  %6d   %6.2f%%  %6.2f%%  %+6.1f%%' % (g, len(s), int(s['y'].sum()), pdc * 100, rd * 100, ec * 100))

print('\n===== PP_CD : por NODO x GRUPO (n>=50 y malos>=5) =====')
print('  nodo     g     n     malos   pd_cal    RD       |EC|')
for nd in sorted(z['nodo'].dropna().unique()):
    for g in GORD:
        s = z[(z.nodo == nd) & (z.g == g)]
        if len(s) < 50 or s['y'].sum() < 5:
            continue
        pdc, rd = float(s['pd'].mean()), float(s['y'].mean())
        print('  %-8s %-4s %6d  %5d   %6.2f%%  %6.2f%%  %+6.1f%%' % (nd, g, len(s), int(s['y'].sum()), pdc * 100, rd * 100, (pdc / rd - 1) * 100 if rd > 0 else np.nan))

z['q'] = z['codmes'].str[:4] + 'Q' + (((z['codmes'].str[4:].astype(int) - 1) // 3) + 1).astype(str)


def calce_por(key, titulo):
    print('\n===== PP_CD : calce pd_cal vs RD por %s =====' % titulo)
    print('  %-8s   n     malos   pd_cal    RD       |EC|   sem' % key)
    for k, s in z.groupby(key):
        pdc, rd = float(s['pd'].mean()), float(s['y'].mean())
        ec = (pdc / rd - 1) if rd > 0 else float('nan')
        sem = 'V' if abs(ec) <= .10 else ('A' if abs(ec) <= .25 else 'R')
        print('  %-8s %6d  %5d   %6.2f%%  %6.2f%%  %+6.1f%%   %s' % (k, len(s), int(s['y'].sum()), pdc * 100, rd * 100, ec * 100, sem))


calce_por('codmes', 'MES')
calce_por('q', 'TRIMESTRE')
