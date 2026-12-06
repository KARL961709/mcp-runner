# -*- coding: utf-8 -*-
"""Benchmark + SELECCION de calibrador (reparo MRM #1). Regla UNICA e igual para
ambos sub_productos, trazable (la cadena lee 'chosen' de este JSON, no hardcode).

Ventana MADURA (202311-202505): la cola 202506-07 es una anada reciente NO asentada
(ver 00_madurez) -> NO se usa para elegir calibrador. OOT de nivel = 202504-05 (2m
asentados) + ECE rolling (holdouts de 1 mes) para robustez. Reja por banda de riesgo
= max|EC| por quintil (in-window). Metricas: ECE/Brier/calce/Gini + monotonia.

REGLA (lexicografica, documentada):
  1) reja: max|EC| por quintil <= 0.25 (cada banda calibrada al menos a ambar) Y
     PD calibrada monotona no-decreciente en el score;
  2) entre los que pasan: min ECE rolling (nivel, robusto al holdout);
  3) empate ECE (<=0.002): preferir familia que extrapola/suave sobre binning
     (beta > platt > isotonica_suave > isotonica > temperature > binning > bbq).
  Si nadie pasa la reja -> el de menor max|EC| por quintil (best-effort, se marca).
"""
import os
import sys
import json
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import calibradores as C  # noqa: E402

DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(ROOT, 'outputs')
Z1_INI, MATURE_FIN = '202311', '202505'          # ventana asentada (00_madurez)
TRAIN_FIN, OOT = '202503', ['202504', '202505']   # OOT de nivel = 2m asentados
ROLL = ['202502', '202503', '202504', '202505']   # holdouts de 1m (ECE rolling)
GATE_Q, ECE_TOL = 0.25, 0.002
PREF = ['beta', 'platt', 'isotonica_suave', 'isotonica', 'temperature', 'binning', 'bbq']

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)
z1 = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() &
        (df.codmes >= Z1_INI) & (df.codmes <= MATURE_FIN)].copy()
z1['p'] = z1['pd_raw'].astype(float)


def quintil_maxec(pc, y, q):
    ecs = []
    for ql in [1, 2, 3, 4, 5]:
        m = q == ql
        rd = y[m].mean()
        ecs.append((pc[m].mean() / rd - 1) if rd > 0 else np.nan)
    mono = all(np.nanmean(pc[q == a]) <= np.nanmean(pc[q == b]) + 1e-9
               for a, b in zip([1, 2, 3, 4], [2, 3, 4, 5]))
    return ecs, float(np.nanmax(np.abs(ecs))), mono


def roll_ece(g, name):
    fit, ap = C.CALIBS[name]
    es = []
    for m in ROLL:
        tr = g[g.codmes < m]
        te = g[g.codmes == m]
        if len(te) < 50 or te['y'].sum() < 3:
            continue
        try:
            es.append(C.ece(ap(te['p'].values, fit(tr['p'].values, tr['y'].values)), te['y'].values))
        except Exception:
            pass
    return float(np.mean(es)) if es else np.nan


def select(rows, quint, mono):
    cand = [n for n in rows if quint.get(n, 9) <= GATE_Q and mono.get(n, False)
            and np.isfinite(rows[n]['ece_roll'])]
    best_effort = False
    if not cand:
        best_effort = True
        cand = [n for n in rows if np.isfinite(quint.get(n, np.nan))]
        return min(cand, key=lambda n: quint[n]), best_effort
    best = min(rows[n]['ece_roll'] for n in cand)
    tie = [n for n in cand if rows[n]['ece_roll'] <= best + ECE_TOL]
    return min(tie, key=lambda n: PREF.index(n) if n in PREF else 99), best_effort


winners = {}
for sp, g in z1.groupby('sub_producto'):
    tr = g[g.codmes <= TRAIN_FIN]
    te = g[g.codmes.isin(OOT)]
    ptr, ytr, pte, yte = tr['p'].values, tr['y'].values, te['p'].values, te['y'].values
    q = pd.qcut(pd.Series(g['p'].values).rank(method='first'), 5, labels=[1, 2, 3, 4, 5]).astype(int).values
    print("\n" + "=" * 78)
    print("  %s   train n=%d (malos %d)   OOT n=%d (malos %d)   [madura %s-%s]"
          % (sp, len(tr), int(ytr.sum()), len(te), int(yte.sum()), Z1_INI, MATURE_FIN))
    print("=" * 78)
    print("  %-16s %8s %8s %9s %7s %8s %6s %6s" % ("calibrador", "ECE_oot", "ECE_roll", "calce", "Gini", "q_max|EC|", "mono", "reja"))
    rows, quint, mono = {}, {}, {}
    # raw baseline
    ecs_raw, qmx_raw, _ = quintil_maxec(g['p'].values, g['y'].values, q)
    print("  %-16s %8.4f %8s %8.1f%% %7.3f %7.0f%% %6s %6s"
          % ('raw (sin cal)', C.ece(pte, yte), '-', C.calce(pte, yte) * 100, C.gini(pte, yte), qmx_raw * 100, '-', '-'))
    for name, (fit, ap) in C.CALIBS.items():
        try:
            par = fit(ptr, ytr)
            pc = ap(pte, par)
            pc_all = ap(g['p'].values, par)
            ecs, qmx, mn = quintil_maxec(pc_all, g['y'].values, q)
            rows[name] = {'ece_oot': float(C.ece(pc, yte)), 'ece_roll': roll_ece(g, name),
                          'brier': float(C.brier(pc, yte)), 'calce': float(C.calce(pc, yte)),
                          'gini': float(C.gini(pc, yte)), 'quintil_maxEC': float(qmx),
                          'quintil_ec': [round(float(e), 3) if np.isfinite(e) else None for e in ecs]}
            quint[name], mono[name] = qmx, mn
            passa = 'si' if (qmx <= GATE_Q and mn) else 'NO'
            print("  %-16s %8.4f %8.4f %8.1f%% %7.3f %7.0f%% %6s %6s"
                  % (name, rows[name]['ece_oot'], rows[name]['ece_roll'], rows[name]['calce'] * 100,
                     rows[name]['gini'], qmx * 100, 'si' if mn else 'no', passa))
        except Exception as e:
            rows[name] = {'error': str(e)[:40]}
    chosen, best_effort = select({k: v for k, v in rows.items() if 'ece_roll' in v}, quint, mono)
    winners[sp] = {'chosen': chosen, 'best_effort_sin_reja': best_effort,
                   'regla': 'reja q_maxEC<=%.2f & monotona -> min ECE_roll -> pref extrapola' % GATE_Q,
                   'metrics': rows}
    print("  --> ELEGIDO (regla): %s%s" % (chosen.upper(), '  [best-effort, nadie pasa la reja]' if best_effort else ''))

os.makedirs(os.path.join(OUT, 'json'), exist_ok=True)
json.dump(winners, open(os.path.join(OUT, 'json', 'benchmark_calib.json'), 'w'), indent=2)
print("\nCALIB_BY_SP =", {sp: winners[sp]['chosen'] for sp in winners})
print("guardado -> outputs/json/benchmark_calib.json  (la cadena lee 'chosen')")
