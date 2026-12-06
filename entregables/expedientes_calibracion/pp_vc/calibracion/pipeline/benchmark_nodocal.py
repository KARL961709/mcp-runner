# -*- coding: utf-8 -*-
"""Benchmark: calibrador POR NODO vs calibrador GENERAL (por sub_producto) + nivel.
Aisla si la FORMA del score cambia por nodo, OOT. Ambos disenos re-anclan delta a la LRA
del TRAIN por celda (nivel removido en los dos) y se evaluan en TEST -> la diferencia es
solo la forma del calibrador. lambda=0 (macro es comun a ambos, se cancela). Read-only."""
import os, sys, json
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import calibradores as C
DATA = os.path.join(ROOT, 'data'); OUT = os.path.join(ROOT, 'outputs')
RHO = 0.0332
TRAIN_FIN, TEST_INI, TEST_FIN = '202503', '202504', '202507'
MALOS_MIN_CAL = 100  # minimo de malos para fitear un calibrador PROPIO por celda (else fallback)
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
bench = json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json'))); CB = {sp: bench[sp]['chosen'] for sp in bench}

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str); df['y'] = df['target_12m'].astype(float)
df = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna()].copy()
df['p'] = df['pd_raw'].astype(float)
tr = df[df.codmes <= TRAIN_FIN]; te = df[(df.codmes >= TEST_INI) & (df.codmes <= TEST_FIN)]


def gini(p, y):
    npos, nneg = y.sum(), (1 - y).sum()
    if npos == 0 or nneg == 0:
        return np.nan
    r = pd.Series(p).rank().values
    auc = (r[y == 1].sum() - npos * (npos + 1) / 2) / (npos * nneg)
    return float(2 * auc - 1)


def anchor_delta(zc, lra):
    try: return brentq(lambda d: Phi((zc + d) / np.sqrt(1 - RHO)).mean() - lra, -8, 8)
    except Exception: return 0.0


def evaluate(sp):
    fam = CB[sp]; fit, ap = C.CALIBS[fam]
    g_tr = tr[tr.sub_producto == sp]; g_te = te[te.sub_producto == sp]
    # calibrador GENERAL (A)
    parA = fit(g_tr['p'].values, g_tr['y'].values)
    # calibradores POR CELDA ti x nodo (B) con fallback si malos<MIN
    cells = sorted(set(zip(g_tr['tipo_ingreso'], g_tr['nodo'])))
    parB = {}
    for ti, nd in cells:
        s = g_tr[(g_tr.tipo_ingreso == ti) & (g_tr.nodo == nd)]
        parB[(ti, nd)] = fit(s['p'].values, s['y'].values) if s['y'].sum() >= MALOS_MIN_CAL else parA
    # calibradores POR NODO solo (C), pooling ti -> mas data por calibrador
    parC = {}
    for nd in sorted(set(g_tr['nodo'])):
        s = g_tr[g_tr.nodo == nd]
        parC[nd] = fit(s['p'].values, s['y'].values) if s['y'].sum() >= MALOS_MIN_CAL else parA
    rows = []
    for ti, nd in cells:
        s_tr = g_tr[(g_tr.tipo_ingreso == ti) & (g_tr.nodo == nd)]
        s_te = g_te[(g_te.tipo_ingreso == ti) & (g_te.nodo == nd)]
        if len(s_te) < 50 or s_te['y'].sum() < 10:
            continue
        lra = float(s_tr['y'].mean()); rd_te = float(s_te['y'].mean())
        own = 'propio' if s_tr['y'].sum() >= MALOS_MIN_CAL else 'fallback'
        # A: general + delta anclado a lra train
        pcalA_tr = clp(ap(s_tr['p'].values, parA)); dA = anchor_delta(Phinv(pcalA_tr), lra)
        pdA = Phi((Phinv(clp(ap(s_te['p'].values, parA))) + dA) / np.sqrt(1 - RHO))
        # B: por celda ti x nodo + delta anclado a lra train
        pcalB_tr = clp(ap(s_tr['p'].values, parB[(ti, nd)])); dB = anchor_delta(Phinv(pcalB_tr), lra)
        pdB = Phi((Phinv(clp(ap(s_te['p'].values, parB[(ti, nd)]))) + dB) / np.sqrt(1 - RHO))
        # C: por nodo solo (pooling ti) + delta anclado a lra train
        pcalC_tr = clp(ap(s_tr['p'].values, parC[nd])); dC = anchor_delta(Phinv(pcalC_tr), lra)
        pdC = Phi((Phinv(clp(ap(s_te['p'].values, parC[nd]))) + dC) / np.sqrt(1 - RHO))
        s_nd = g_tr[g_tr.nodo == nd]; ownC = 'propio' if s_nd['y'].sum() >= MALOS_MIN_CAL else 'fallback'
        rows.append({'celda': '%s|%s' % (ti, nd), 'malos_tr': int(s_tr['y'].sum()), 'n_te': len(s_te),
                     'rd_te': rd_te, 'ecA': pdA.mean() / rd_te - 1, 'ecB': pdB.mean() / rd_te - 1, 'ecC': pdC.mean() / rd_te - 1,
                     'giniA': gini(pdA, s_te['y'].values), 'giniC': gini(pdC, s_te['y'].values), 'cal': own, 'calC': ownC})
    return pd.DataFrame(rows)


def ece_shape(pred, y, score, K=5):
    """ECE por tramos de score (fiabilidad intra); nivel ya removido -> mide SOLO forma."""
    try:
        q = pd.qcut(score, K, duplicates='drop', labels=False)
    except Exception:
        return np.nan
    d = pd.DataFrame({'q': q, 'pred': pred, 'y': y}).groupby('q').agg(pr=('pred', 'mean'), ac=('y', 'mean'), n=('y', 'size'))
    return float((d['n'] * (d['pr'] - d['ac']).abs()).sum() / len(y))


def intra(sp):
    fam = CB[sp]; fit, ap = C.CALIBS[fam]
    g_tr = tr[tr.sub_producto == sp]; g_te = te[te.sub_producto == sp]
    parA = fit(g_tr['p'].values, g_tr['y'].values)
    print('\n----- INTRA-NODO (ECE de forma, nivel anclado en test para ambos) %s -----' % sp)
    print('  nodo       n_te  malos_te   ECE_A(gral)  ECE_C(x-nodo)')
    for nd in sorted(set(g_te['nodo'])):
        s_tr_nd = g_tr[g_tr.nodo == nd]; s_te_nd = g_te[g_te.nodo == nd]
        if len(s_te_nd) < 200 or s_te_nd['y'].sum() < 25:
            continue
        parC = fit(s_tr_nd['p'].values, s_tr_nd['y'].values) if s_tr_nd['y'].sum() >= MALOS_MIN_CAL else parA
        lte = float(s_te_nd['y'].mean()); sc = s_te_nd['p'].values; y = s_te_nd['y'].values
        pcA = clp(ap(sc, parA)); dA = anchor_delta(Phinv(pcA), lte); predA = Phi((Phinv(pcA) + dA) / np.sqrt(1 - RHO))
        pcC = clp(ap(sc, parC)); dC = anchor_delta(Phinv(pcC), lte); predC = Phi((Phinv(pcC) + dC) / np.sqrt(1 - RHO))
        print('  %-9s %5d  %6d    %8.3f%%    %8.3f%%' % (nd, len(s_te_nd), int(y.sum()),
              ece_shape(predA, y, sc) * 100, ece_shape(predC, y, sc) * 100))


for sp in ['PP_FACIL', 'PP_CD']:
    r = evaluate(sp)
    print('\n===== %s  (train<=%s, test %s-%s, MIN malos calibrador=%d) =====' % (sp, TRAIN_FIN, TEST_INI, TEST_FIN, MALOS_MIN_CAL))
    if len(r) == 0:
        print('  sin celdas evaluables (test delgado)'); continue
    print('  celda                 malos_tr  n_te   RD_te   |EC|A(gral)  |EC|B(ti x nodo)  |EC|C(nodo)  calC')
    for _, x in r.iterrows():
        print('  %-20s %7d  %5d  %6.2f%%  %+7.1f%%    %+7.1f%%       %+7.1f%%    %s' % (
            x.celda, x.malos_tr, x.n_te, x.rd_te * 100, x.ecA * 100, x.ecB * 100, x.ecC * 100, x.calC))
    print('  ------ POOLED |EC| (media abs) ------  A(general)=%.2f%%   B(ti x nodo)=%.2f%%   C(nodo solo)=%.2f%%' % (
        r.ecA.abs().mean() * 100, r.ecB.abs().mean() * 100, r.ecC.abs().mean() * 100))
    print('  Gini medio test:  A=%.3f   C(nodo)=%.3f' % (r.giniA.mean(), r.giniC.mean()))
    intra(sp)
