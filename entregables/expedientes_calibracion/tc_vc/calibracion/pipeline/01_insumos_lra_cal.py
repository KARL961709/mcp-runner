# -*- coding: utf-8 -*-
"""Fase 1+3 (no necesita panel): carga parquet, poblacion fit A03, RD historica IBK,
LRA-cruda por celda (jerarquia ti,nodo->nodo->global) y BENCHMARK de calibrador (single model)
vs OOT. Regla: reja q_maxEC<=0.25 & monotono -> min ECE."""
import os, sys, glob, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_tcvc as C
import calibradores as K

# ---- carga ----
paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
df['codmes'] = df.codmes.astype(str)
df['pr'] = df.pd_raw.astype(float)
df['y'] = df.target_12m.astype('float64')
print('parquet:', df.shape, '| codmes', df.codmes.min(), '->', df.codmes.max())

# ---- RD historica IBK (clean, 2019+) -> insumo macro/LRA-cruda ----
cln = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.y.notna()]
rdh = cln.groupby('codmes').agg(n=('y', 'size'), malos=('y', 'sum')).reset_index()
rdh['rd'] = rdh.malos / rdh.n
rdh.to_csv(os.path.join(ROOT, 'outputs/csv/rd_hist_ibk.csv'), index=False)
print('\nRD historica IBK clean: %d meses %s..%s | RD media(ex COVID/INFLA)=%.4f' % (
    len(rdh), rdh.codmes.min(), rdh.codmes.max(),
    rdh[~rdh.codmes.isin(C.LRA_EXCL)].rd.mean()))

# ---- poblacion FIT (A03) + ventana ancla ----
fit = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pr.notna() & df.y.notna()
         & (df.codmes >= C.SCORE_INI) & (df.codmes <= C.MATURE_FIN)].copy()
print('\nFIT (A03, %s..%s): %d filas | RD=%.4f pd_raw=%.4f' % (
    C.SCORE_INI, C.MATURE_FIN, len(fit), fit.y.mean(), fit.pr.mean()))

# ---- LRA-cruda por celda (jerarquia ti,nodo -> nodo -> global) ----
GLOB = fit.y.mean()
gf = fit.groupby(['tipo_ingreso', 'nodo']).agg(n=('y', 'size'), malos=('y', 'sum')).reset_index()
gn = fit.groupby('nodo').agg(n=('y', 'size'), malos=('y', 'sum'))
gn['rd'] = gn.malos / gn.n
rows = []
for _, r in gf.iterrows():
    if r.malos >= C.MALOS_MIN:
        lra, niv = r.malos / r.n, 't'
    elif r.nodo in gn.index and gn.loc[r.nodo, 'malos'] >= C.NODO_MIN:
        lra, niv = gn.loc[r.nodo, 'rd'], 'n'
    else:
        lra, niv = GLOB, 'g'
    rows.append(dict(tipo_ingreso=r.tipo_ingreso, nodo=r.nodo, n=int(r.n), malos=int(r.malos),
                     rd_celda=round(r.malos / r.n, 5), nivel=niv, lra=round(lra, 5)))
cel = pd.DataFrame(rows)
cel.to_csv(os.path.join(ROOT, 'outputs/csv/lra_celdas.csv'), index=False)
print('\nLRA-cruda por celda (jerarquia):')
print(cel.to_string(index=False))

# ---- BENCHMARK calibrador (single model) train vs OOT ----
tr = fit[fit.codmes <= C.TRAIN_FIN]
oot = fit[fit.codmes.isin(C.OOT_MESES)]
print('\nBenchmark calibrador | train %s..%s (%d) | OOT %s (%d)' % (
    C.SCORE_INI, C.TRAIN_FIN, len(tr), '+'.join(C.OOT_MESES), len(oot)))


def q_maxec(p, y, B=10):
    e = np.quantile(p, np.linspace(0, 1, B + 1)); e[0], e[-1] = -np.inf, np.inf
    idx = np.digitize(p, e[1:-1]); mx = 0.0
    for j in range(B):
        m = idx == j
        if m.sum() and y[m].mean() > 0:
            mx = max(mx, abs(p[m].mean() / y[m].mean() - 1))
    return mx


def mono_viol(par, ap):
    g = np.linspace(0.002, 0.9, 200); v = ap(g, par)
    d = np.diff(v); return float((d < -1e-9).mean())


res = []
for name in C.CALIBRADORES:
    f, ap = K.CALIBS[name]
    par = f(tr.pr.values, tr.y.values)
    pc = np.clip(ap(oot.pr.values, par), K.EPS, 1 - K.EPS)
    res.append(dict(calib=name, ece=round(K.ece(pc, oot.y.values), 5),
                    calce=round(K.calce(pc, oot.y.values), 4),
                    q_maxEC=round(q_maxec(pc, oot.y.values), 3),
                    mono_viol=round(mono_viol(par, ap), 3),
                    gini=round(K.gini(pc, oot.y.values), 4)))
rb = pd.DataFrame(res).sort_values('ece')
# regla: reja q_maxEC<=0.25 & monotono -> min ECE
ok = rb[(rb.q_maxEC <= 0.25) & (rb.mono_viol <= 0.001)]
chosen = (ok.iloc[0].calib if len(ok) else rb.iloc[0].calib)
rb['elegible'] = ((rb.q_maxEC <= 0.25) & (rb.mono_viol <= 0.001)).map({True: 'si', False: '-'})
print(rb.to_string(index=False))
print('\n>>> CALIBRADOR ELEGIDO (single model): %s' % chosen)
json.dump({'chosen': chosen, 'gini_pd_raw_oot': round(K.gini(oot.pr.values, oot.y.values), 4),
           'ranking': res}, open(os.path.join(ROOT, 'outputs/json/benchmark_calib.json'), 'w'), indent=1)
print('gini pd_raw OOT (referencia rank):', round(K.gini(oot.pr.values, oot.y.values), 4))
