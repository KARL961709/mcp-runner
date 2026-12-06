# -*- coding: utf-8 -*-
"""Fase 3b (quirurgica): selecciona calibrador Y MATURE_FIN por BIAS-VARIANZA.
A) Benchmark calibradores: train/OOT + rolling leave-1-month-out; metricas por QUINTIL,
   separando NIVEL (calce, lo re-nivela el ancla) de FORMA (shape_maxEC, lo que el ancla NO arregla)
   y VARIANZA (std del ECE rolling). Regla: monotono -> min (shape + varianza).
B) Sensibilidad MATURE_FIN (202505/06/07 = 2/1/0 meses cerrados menos): tendencia RD reciente,
   nivel LRA, y FORWARD |EC| (anclar en 202311..mf, predecir mf+1..202507) -> bias-varianza del nivel."""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import config_tcvc as C, calibradores as K
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
g = json.load(open(os.path.join(ROOT, 'outputs/json/macro_rho.json')))
RHO, LAM, SR = g['rho'], g['lambda_desplegado'], g['sqrt_1_rho']
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str}).set_index('codmes')['ft']

paths = [p for p in glob.glob(os.path.join(str(C.MASTER), '**', '*'), recursive=True) if os.path.isfile(p)]
df = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
df['codmes'] = df.codmes.astype(str)
cl = df[(df.flg_ibk == 1) & (df.flg_clean == 1) & df.pd_raw.notna() & df.target_12m.notna()
        & (df.codmes >= C.SCORE_INI) & (df.codmes <= C.COHORTE_FIN)].copy()
cl['pr'] = cl.pd_raw.astype(float); cl['y'] = cl.target_12m.astype(float)


def qbins(p, y, B=5):
    e = np.quantile(p, np.linspace(0, 1, B + 1)); e[0], e[-1] = -np.inf, np.inf
    idx = np.digitize(p, e[1:-1]); out = []
    for j in range(B):
        m = idx == j
        if m.sum():
            out.append((p[m].mean(), y[m].mean(), m.sum()))
    return out


def shape_and_level(pc, pr, y):
    lvl = pc.mean() / y.mean() if y.mean() > 0 else np.nan          # calce (nivel)
    qb = qbins(pr, y); qbp = qbins_pc(pr, pc, y)
    qmax = max(abs(pcm / ym - 1) for (pcm, ym, _) in qbp if ym > 0)  # q_maxEC crudo
    shp = max(abs((pcm / lvl) / ym - 1) for (pcm, ym, _) in qbp if ym > 0)  # forma (nivel removido)
    return lvl, qmax, shp


def qbins_pc(pr, pc, y, B=5):
    e = np.quantile(pr, np.linspace(0, 1, B + 1)); e[0], e[-1] = -np.inf, np.inf
    idx = np.digitize(pr, e[1:-1]); out = []
    for j in range(B):
        m = idx == j
        if m.sum():
            out.append((pc[m].mean(), y[m].mean(), m.sum()))
    return out


def mono_viol(par, ap):
    gg = np.linspace(0.003, 0.9, 200); v = ap(gg, par)
    return float((np.diff(v) < -1e-9).mean())


# ---------- A) BENCHMARK CALIBRADORES ----------
tr = cl[cl.codmes <= C.TRAIN_FIN]; oot = cl[cl.codmes.isin(C.OOT_MESES)]
meses = sorted(cl[cl.codmes <= '202505'].codmes.unique())
print('A) BENCHMARK | train %d | OOT %d | rolling %d meses' % (len(tr), len(oot), len(meses)))
print('%-16s %7s %7s %8s %8s %8s %8s %8s' % ('calib', 'ECE', 'calce', 'q_maxEC', 'shape', 'mono', 'roll_mu', 'roll_sd'))
rows = []
for name in C.CALIBRADORES:
    f, ap = K.CALIBS[name]
    par = f(tr.pr.values, tr.y.values)
    pc = clp(ap(oot.pr.values, par))
    lvl, qmax, shp = shape_and_level(pc, oot.pr.values, oot.y.values)
    mono = mono_viol(par, ap)
    gini = K.gini(pc, oot.y.values)
    # rolling leave-1-month-out (varianza)
    eces = []
    for m in meses:
        trm = cl[(cl.codmes <= '202505') & (cl.codmes != m)]
        tem = cl[cl.codmes == m]
        pm = clp(ap(tem.pr.values, f(trm.pr.values, trm.y.values)))
        eces.append(K.ece(pm, tem.y.values))
    rm, rs = np.mean(eces), np.std(eces)
    rows.append(dict(calib=name, ece=K.ece(pc, oot.y.values), calce=lvl, q_maxEC=qmax, shape=shp,
                     mono=mono, roll_mu=rm, roll_sd=rs, gini=gini))
    print('%-16s %7.4f %7.3f %8.3f %8.3f %8.3f %8.4f %8.4f' % (name, K.ece(pc, oot.y.values), lvl, qmax, shp, mono, rm, rs))
rb = pd.DataFrame(rows)
elig = rb[(rb.mono <= 0.001)].copy()
elig['score_bv'] = elig['shape'] + elig['roll_sd'] * 3   # forma (bias) + 3x varianza
chosen = elig.sort_values('score_bv').iloc[0]['calib']
print('\n>>> CALIBRADOR BV-OPTIMO = %s  (monotono, min forma+3*varianza; el NIVEL lo re-nivela el ancla)' % chosen)

# ---------- B) SENSIBILIDAD MATURE_FIN ----------
print('\nB) SENSIBILIDAD MATURE_FIN (meses cerrados menos)')
rd_mes = cl.groupby('codmes').y.mean()
print('RD IBK clean reciente:', {m: round(rd_mes[m], 4) for m in ['202412', '202503', '202504', '202505', '202506', '202507'] if m in rd_mes})
f, ap = K.CALIBS[chosen]
for mf in ['202505', '202506', '202507']:
    fit = cl[cl.codmes <= mf].copy()
    par = f(fit.pr.values, fit.y.values)
    fit['zc'] = Phinv(clp(ap(fit.pr.values, par)))
    fit['ft'] = ftm.reindex(fit.codmes).fillna(0.0).values
    lra_g = fit.y.mean()
    # ancla por celda + delta
    dl = {}
    for k, s in fit.groupby(['tipo_ingreso', 'nodo']):
        dl[k] = brentq(lambda d: Phi((s.zc.values + d + LAM * s.ft.values) / SR).mean() - s.y.mean(), -5, 5, xtol=1e-9)
    # in-sample |EC| celda + FORWARD |EC| (meses mf+1..202507)
    def pit(sub):
        z = Phinv(clp(ap(sub.pr.values, par))); dd = np.array([dl.get((t, n), 0) for t, n in zip(sub.tipo_ingreso, sub.nodo)])
        ftv = ftm.reindex(sub.codmes).fillna(0.0).values
        return Phi((z + dd + LAM * ftv) / SR)
    fit['pit'] = pit(fit)
    ins = np.mean([abs(s.pit.mean() / s.y.mean() - 1) for _, s in fit.groupby(['tipo_ingreso', 'nodo']) if s.y.mean() > 0]) * 100
    fwd_m = [m for m in rd_mes.index if m > mf and m <= '202507']
    if fwd_m:
        fw = cl[cl.codmes.isin(fwd_m)].copy(); fw['pit'] = pit(fw)
        fec = abs(fw.pit.mean() / fw.y.mean() - 1) * 100
    else:
        fec = np.nan
    print('  MATURE_FIN=%s | LRA_global=%.4f | inSample|EC|celda=%.2f%% | FORWARD|EC|(%s)=%s' % (
        mf, lra_g, ins, ','.join(fwd_m) if fwd_m else '-', ('%.2f%%' % fec) if not np.isnan(fec) else 'n/a'))
print('\nregla: MATURE_FIN mas alto si FORWARD|EC| de los meses excluidos es ALTO (el reciente es regimen, no ruido);')
print('       mas bajo si esos meses son anomalos vs la tendencia (excluir baja varianza sin sesgo).')
json.dump({'calibrador_bv': chosen, 'benchmark': rb.round(5).to_dict('records')},
          open(os.path.join(ROOT, 'outputs/json/seleccion_bv.json'), 'w'), indent=1)
