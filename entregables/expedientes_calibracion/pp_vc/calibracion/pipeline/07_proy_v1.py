# -*- coding: utf-8 -*-
"""Proyeccion RD12 de las cohortes INMADURAS (metodo V1 de TCNOBANK, chain-ladder
por factor de desarrollo seleccionado por percentil). Pedido del usuario: los 6 meses
proximos inmaduros (PROY_MAX_MESES=6). IBK clean, pooled (coincide con el evolutivo).

V1 = rd_base * fact_autom, con:
  hist_rd  = rd_{mat}m de cohortes [VENTANA_INICIO, cm] (>0, excl COVID)
  hist_dev = rd_12m/rd_{mat}m de cohortes [VENTANA_INICIO, cm) maduras
  rng_p    = min(PERCENTRANK.INC(hist_rd, rd_base), CAP_RNG)
  q        = SUAV*(1-rng_p) + (1-SUAV)*rng_p        (SUAV=1 -> q = 1-rng_p)
  fact_autom = percentil(hist_dev, q*100)
Parametros = los de TCNOBANK (VENTANA 202401, DEV_START 3, MAX 6, SUAV 1, CAP 1, min 3).
"""
import os
import json
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(ROOT, 'outputs')
COVID = set(int(f'2020{m:02d}') for m in range(1, 13))
CIERRE, DATA_FIN = 202507, 202607          # ultima cohorte 12m madura / ultimo mes con dato
VENTANA_INICIO, DEV_START, MAX_MESES = 202401, 3, 6
SUAV, PCT_PRUEBA, CAP_RNG, MIN_COH = 1.0, 0.50, 1.0, 3


def dmes(c1, c2):
    return (c1 // 100 * 12 + c1 % 100) - (c2 // 100 * 12 + c2 % 100)


def percentrank_inc(arr, v):
    arr = np.asarray(arr, float)
    if len(arr) <= 1:
        return 1.0
    return float(np.sum(arr < v) / (len(arr) - 1))


df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
cl = df[(df.flg_clean == 1) & df.pd_raw.notna()].copy()
cl['ci'] = cl['codmes'].astype(int)

# triangulo de desarrollo: rd_1m..rd_12m por cohorte
rows = []
for cm, g in cl.groupby('ci'):
    fila = {'codmes': cm, 'n': len(g)}
    for h in range(1, 13):
        v = g['target_%02dm' % h].astype(float)
        ok = v.notna().sum()
        fila['rd_%d' % h] = float(v.sum() / ok) if ok > 0 else np.nan
    rows.append(fila)
met = pd.DataFrame(rows).set_index('codmes').sort_index()

# factores de desarrollo mediana f(mat->12) sobre maduras (<=CIERRE, excl COVID)
mature = met[(met.index <= CIERRE) & (~met.index.isin(COVID))]
dev = {}
for mat in range(1, 12):
    val = mature[(mature['rd_%d' % mat] > 0) & (mature['rd_12'] > 0)]
    if len(val) >= MIN_COH:
        dev[mat] = float((val['rd_12'] / val['rd_%d' % mat]).median())

pdm = pd.read_csv(os.path.join(OUT, 'csv', 'pd_forward_cohorte.csv'), dtype={'codmes': str}).set_index('codmes')['pd_modelo']

print("== Proyeccion V1 (chain-ladder percentil) -- %d meses inmaduros ==" % MAX_MESES)
print("  factores de desarrollo mediana f(mat->12): " + "  ".join("%dm:%.2f" % (m, dev[m]) for m in sorted(dev)))
print("\n  codmes  mat  RD_base  fact_V1  RD12_proy_V1  PD_modelo  cobertura")
proj = []
for cm in sorted(met.index):
    if cm <= CIERRE or dmes(cm, CIERRE) > MAX_MESES:
        continue
    mat = min(dmes(DATA_FIN, cm), 11)                 # max horizonte observable
    while mat >= 1 and (('rd_%d' % mat) not in met.columns or pd.isna(met.loc[cm, 'rd_%d' % mat]) or met.loc[cm, 'rd_%d' % mat] <= 0):
        mat -= 1
    if mat < DEV_START or mat not in dev:
        print("  %s  (mat=%d < %d, sin proyeccion)" % (cm, mat, DEV_START))
        continue
    col = 'rd_%d' % mat
    rd_base = float(met.loc[cm, col])
    ven = (met.index >= VENTANA_INICIO) & (~met.index.isin(COVID))
    hist_rd = met.loc[ven & (met.index <= cm), col].dropna()
    hist_rd = hist_rd[hist_rd > 0].values
    sub = met.loc[ven & (met.index < cm)]
    msk = (sub['rd_12'] > 0) & (sub[col] > 0)
    hist_dev = (sub.loc[msk, 'rd_12'] / sub.loc[msk, col]).values
    if len(hist_rd) == 0 or len(hist_dev) == 0:
        continue
    rng_p = min(percentrank_inc(hist_rd, rd_base), CAP_RNG)
    q = SUAV * (1 - rng_p) + (1 - SUAV) * rng_p
    fact = float(np.percentile(hist_dev, q * 100))
    v1 = rd_base * fact
    pdmod = float(pdm.get(str(cm), np.nan))
    proj.append({'codmes': str(cm), 'mat': mat, 'rd_base': rd_base, 'fact_v1': fact,
                 'rd12_proy_v1': v1, 'pd_modelo': pdmod, 'n': int(met.loc[cm, 'n'])})
    print("  %s   %2d  %6.2f%% %7.2f  %10.2f%%  %8.2f%%   %d cohortes"
          % (cm, mat, rd_base * 100, fact, v1 * 100, pdmod * 100 if not np.isnan(pdmod) else 0, len(hist_dev)))

covertura = [p['pd_modelo'] / p['rd12_proy_v1'] - 1 for p in proj if not np.isnan(p['pd_modelo'])]
print("\n  PD_modelo vs RD_proy_V1 (calce forward): media %+.1f%%  -> %s"
      % (np.mean(covertura) * 100, "modelo cubre la proyeccion" if np.mean(covertura) > -0.02 else "OJO: modelo por debajo"))
json.dump({'metodo': 'v1', 'cierre': CIERRE, 'data_fin': DATA_FIN, 'ventana_inicio': VENTANA_INICIO,
           'dev_factors': dev, 'proyecciones': proj}, open(os.path.join(OUT, 'json', 'proyeccion_v1.json'), 'w'), indent=2)
pd.DataFrame(proj).to_csv(os.path.join(OUT, 'csv', 'proyeccion_v1.csv'), index=False)
print("\nguardado -> proyeccion_v1.json + csv/proyeccion_v1.csv")
