# -*- coding: utf-8 -*-
"""Componente ciclico del panel SS.FF (metodo TC No Bank).
Estima el ciclo comun = efectos de tiempo de un panel two-way FE
  probit(RD_e,t) = a + FE_entidad_e + FE_tiempo_t
El FE_tiempo centrado = el ciclo. Luego se relaciona con el IPC contemporaneo.
Valida: (1) hay ciclo comun (varianza explicada por FE_tiempo), (2) el IPC lo explica.

Se corre para clean (i10) y clean+dirty (i09). WLS por n. Excl COVID, n>=150.
"""
import os
import sys
import json
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit  # noqa: E402

DATA = os.path.join(ROOT, 'data')
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
OUT = os.path.join(ROOT, 'outputs')
COVID = set(f'2020{m:02d}' for m in range(1, 13))
ENT = ['01', '02', '04', '06', '142']
PANEL_MIN_N = 150
MIN_ENT_MES = 3   # >=3 entidades con n>=150 para que el FE de tiempo sea 'comun'


def long_panel(path):
    p = pd.read_csv(path, dtype={'codmes': str})
    rows = []
    for _, r in p.iterrows():
        if r['codmes'] in COVID:
            continue
        for e in ENT:
            n, rd = r[f'n_{e}'], r[f'rd_{e}'] / 100.0
            if n >= PANEL_MIN_N and 0 < rd < 1:
                rows.append((e, r['codmes'], n, rd))
    d = pd.DataFrame(rows, columns=['ent', 'codmes', 'n', 'rd'])
    # >=MIN_ENT_MES entidades por mes
    cnt = d.groupby('codmes')['ent'].transform('size')
    return d[cnt >= MIN_ENT_MES].reset_index(drop=True)


def ciclo(d):
    d = d.sort_values(['codmes', 'ent']).reset_index(drop=True)
    z = probit(d['rd'].values)
    ents = sorted(d['ent'].unique())
    mess = sorted(d['codmes'].unique())
    # design: const + entidad(drop base) + tiempo(drop base)
    cols = []
    names = []
    cols.append(np.ones(len(d))); names.append('const')
    for e in ents[1:]:
        cols.append((d['ent'] == e).values.astype(float)); names.append('e_' + e)
    for m in mess[1:]:
        cols.append((d['codmes'] == m).values.astype(float)); names.append('t_' + m)
    X = np.column_stack(cols)
    w = np.sqrt(d['n'].values)
    Xw = X * w[:, None]; zw = z * w
    beta, *_ = np.linalg.lstsq(Xw, zw, rcond=None)
    fit = X @ beta
    r2_full = 1 - ((z - fit) ** 2 * d['n'].values).sum() / (((z - np.average(z, weights=d['n'])) ** 2) * d['n'].values).sum()
    # efectos de tiempo (base=0), centrados
    tvals = {mess[0]: 0.0}
    for m, b in zip(mess[1:], beta[1 + len(ents) - 1:]):
        tvals[m] = b
    cyc = pd.Series(tvals).sort_index()
    cyc = cyc - cyc.mean()
    # varianza del ciclo vs varianza total explicada
    return cyc, r2_full, len(d), len(mess), len(ents)


# IPC: contemporaneo Y MA3m trailing (el MA3m es el que DESPLIEGA la cadena PIT ->
# la beta que se ancla al panel debe medirse sobre el MISMO regresor MA3m).
macro = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
macro = macro[macro['fuente'] == 'observado'][['codmes', 'infl']].set_index('codmes')['infl']
macro_ma3 = macro.rolling(3, min_periods=1).mean()

out = {}
for tag, fn in [('clean', 'ssff_panel_clean.csv'), ('clean+dirty', 'ssff_panel_cd.csv')]:
    d = long_panel(os.path.join(DATA, fn))
    cyc, r2f, nobs, T, E = ciclo(d)
    df = pd.DataFrame({'ciclo': cyc})
    df['infl'] = macro.reindex(df.index)
    df['infl_ma3'] = macro_ma3.reindex(df.index)
    df = df.dropna()
    r = ols_hac(df['ciclo'].values, df['infl'].values, maxlags=4)
    r_ma = ols_hac(df['ciclo'].values, df['infl_ma3'].values, maxlags=4)
    reciente = df.index >= '202401'
    r_rec = ols_hac(df['ciclo'][reciente].values, df['infl_ma3'][reciente].values, maxlags=4)
    print("== PANEL %s ==" % tag)
    print("  obs=%d  meses=%d  entidades=%d  R2(two-way FE)=%.3f" % (nobs, T, E, r2f))
    print("  amplitud ciclo: sd=%.3f  rango=[%.3f, %.3f]" % (cyc.std(), cyc.min(), cyc.max()))
    print("  ciclo ~ IPC contemporaneo:  R2=%.3f  beta=%.4f  p=%.2e" % (r['r2'], r['beta'][1], r['p'][1]))
    print("  ciclo ~ IPC MA3m (DESPLIEGUE): R2=%.3f  beta=%.4f  p=%.2e  (reciente R2=%.3f)"
          % (r_ma['r2'], r_ma['beta'][1], r_ma['p'][1], r_rec['r2']))
    df.to_csv(os.path.join(OUT, 'csv', 'ciclo_panel_%s.csv' % tag.replace('+', '_')), index_label='codmes')
    out[tag.replace('+', '_')] = {'beta_contemp': float(r['beta'][1]), 'beta_ma3': float(r_ma['beta'][1]),
                                  'r2_contemp': float(r['r2']), 'r2_ma3': float(r_ma['r2']),
                                  'p_ma3': float(r_ma['p'][1]), 'sd_ciclo': float(cyc.std()),
                                  'obs': int(nobs), 'meses': int(T), 'entidades': int(E)}
    print()

os.makedirs(os.path.join(OUT, 'json'), exist_ok=True)
json.dump(out, open(os.path.join(OUT, 'json', 'ciclo_panel.json'), 'w'), indent=2)
print("guardado -> outputs/json/ciclo_panel.json  (beta_ma3 = la que ancla la cadena)")
