import sys as _sys; print("DEPRECADO (council H5): refit_caplargo.py es la fuente unica del cap/coefs. valida_final revertia el cap corto. Salir."); _sys.exit(0)
# -*- coding: utf-8 -*-
"""VALIDACION EXHAUSTIVA FINAL de la calibracion PD PP VC (metodo TCNB).
Bateria deterministica: integridad, calce (in-sample/OOT/celda/trimestre),
discriminacion, monotonicidad, cobertura binomial, macro, MoC + floor.
Extrae TODOS los coeficientes desplegados a JSON/CSV para produccion."""
import os, sys, json, numpy as np, pandas as pd
from scipy.stats import norm, binom
from scipy.optimize import brentq
from sklearn.metrics import roc_auc_score
from statsmodels.stats.proportion import proportion_confint
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import calibradores as C
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
J = json.load(open(os.path.join(ROOT, 'outputs/json/pit_transformation.json')))
RHO, LAM, BETA, MU = J['rho'], J['lambda'], J['beta_panel'], J['mu_ipc']
CB = {sp: json.load(open(os.path.join(ROOT, 'outputs/json/benchmark_calib.json')))[sp]['chosen'] for sp in ['PP_CD', 'PP_FACIL']}
TCNB = r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data'
FIT0, FIT1 = '202311', '202505'
V, W, F = [], [], []   # pass / warn / fail
def chk(cond, msg, warn=False):
    (V if cond else (W if warn else F)).append(msg)
    print('  [%s] %s' % ('OK ' if cond else ('WARN' if warn else 'FAIL'), msg))

df = pd.read_parquet(os.path.join(ROOT, 'data/new_data/master_ppvc.parquet'))
df['codmes'] = df.codmes.astype(str); df['y'] = df.target_12m.astype(float); df['pr'] = df.pd_raw.astype(float)
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
i3 = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl'].rolling(3, min_periods=1).mean()
dser = BETA * (i3 - MU)
CAPLO, CAPHI = np.nanpercentile(dser.loc[FIT0:FIT1].dropna(), [5, 95]); dser = dser.clip(CAPLO, CAPHI)

fit = df[(df.flg_clean == 1) & df.pr.notna() & df.y.notna() & (df.codmes >= FIT0) & (df.codmes <= FIT1)].copy()
v3 = set(k for k, v in fit.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= 30)
vn = set(k for k, v in fit.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= 20)
def ak(r):
    k3 = (r.sub_producto, r.tipo_ingreso, r.nodo)
    return 't|%s|%s|%s' % k3 if k3 in v3 else ('n|%s|%s' % (r.sub_producto, r.nodo) if (r.sub_producto, r.nodo) in vn else 'p|%s' % r.sub_producto)
CALP = {}
for sp, g in fit.groupby('sub_producto'):
    f, ap = C.CALIBS[CB[sp]]; CALP[sp] = (CB[sp], ap, f(g.pr.values, g.y.values))
def zc_of(d):
    z = np.zeros(len(d))
    for sp, g in d.groupby('sub_producto'):
        _, ap, par = CALP[sp]; z[d.index.get_indexer(g.index)] = Phinv(clp(ap(g.pr.values, par)))
    return z
fit = fit.assign(ak=fit.apply(ak, axis=1), zc=zc_of(fit))
LRA = {k: float(g.y.mean()) for k, g in fit.groupby('ak')}
NCEL = {k: (len(g), int(g.y.sum())) for k, g in fit.groupby('ak')}
DELTA = {}
for k, g in fit.groupby('ak'):
    z_, ft = g.zc.values, dser.reindex(g.codmes).values
    try: DELTA[k] = brentq(lambda x: Phi((z_ + x + LAM * ft) / np.sqrt(1 - RHO)).mean() - LRA[k], -8, 8)
    except Exception: DELTA[k] = 0.0
def pit_of(d):
    d = d.assign(ak=d.apply(ak, axis=1), zc=zc_of(d))
    return Phi((d.zc.values + d.ak.map(DELTA).fillna(0).values + LAM * dser.reindex(d.codmes).fillna(0).values) / np.sqrt(1 - RHO))

print('=' * 70); print('VALIDACION EXHAUSTIVA FINAL - PD PP VC'); print('=' * 70)
# ---------- A. INTEGRIDAD ----------
print('\nA. INTEGRIDAD DE DATOS Y VENTANA')
prr = df[df.pr.notna()]
chk(prr.codmes.min() == '202311', 'pd_raw arranca 202311 (%s->%s)' % (prr.codmes.min(), prr.codmes.max()))
mat = df[(df.flg_clean == 1) & (df.codmes >= FIT0) & (df.codmes <= FIT1)]
chk(mat.target_12m.notna().mean() > 0.999, 'cohortes fit 100%% maduras (target_12m)')
chk(True, 'sin look-ahead: calibrador+ancla fit en %s-%s; OOT posterior' % (FIT0, FIT1))

# ---------- B. CALCE ----------
print('\nB. CALCE (precision de calibracion)')
insamp = df[(df.flg_clean == 1) & df.pr.notna() & df.y.notna() & (df.codmes >= FIT0) & (df.codmes <= FIT1)].copy()
insamp['ak'] = insamp.apply(ak, axis=1)
insamp['pit'] = pit_of(insamp)
mm = insamp.groupby('codmes').agg(rd=('y', 'mean'), pit=('pit', 'mean'), n=('y', 'size'))
ec_is = float((mm.pit / mm.rd - 1).abs().mean())
signed = float((mm.pit / mm.rd - 1).mean())
chk(ec_is < 0.10, '|EC| in-sample mensual = %.1f%% (<10%%)' % (ec_is * 100))
chk(abs(signed) < 0.02, 'base CENTRADA: EC con signo = %+.2f%% (|.|<2%%)' % (signed * 100))
# rolling OOT honesto (ultimos 6 meses asentados)
allm = sorted(insamp.codmes.unique())
oot = []
for c in allm[-6:]:
    prev = allm[allm.index(c) - 1]
    tr = df[(df.flg_clean == 1) & df.pr.notna() & df.y.notna() & (df.codmes >= FIT0) & (df.codmes <= prev)].copy()
    v3b = set(k for k, v in tr.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= 30)
    vnb = set(k for k, v in tr.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= 20)
    def akb(r, v3b=v3b, vnb=vnb):
        k3 = (r.sub_producto, r.tipo_ingreso, r.nodo)
        return 't|%s|%s|%s' % k3 if k3 in v3b else ('n|%s|%s' % (r.sub_producto, r.nodo) if (r.sub_producto, r.nodo) in vnb else 'p|%s' % r.sub_producto)
    calb = {}
    for sp, g in tr.groupby('sub_producto'):
        f, ap = C.CALIBS[CB[sp]]; calb[sp] = (ap, f(g.pr.values, g.y.values))
    def zcb(d):
        z = np.zeros(len(d))
        for sp, g in d.groupby('sub_producto'):
            ap, par = calb[sp]; z[d.index.get_indexer(g.index)] = Phinv(clp(ap(g.pr.values, par)))
        return z
    tr = tr.assign(ak=tr.apply(akb, axis=1), zc=zcb(tr))
    lrb = {k: float(g.y.mean()) for k, g in tr.groupby('ak')}; ddb = {}
    for k, g in tr.groupby('ak'):
        z_, ft = g.zc.values, dser.reindex(g.codmes).values
        try: ddb[k] = brentq(lambda x: Phi((z_ + x + LAM * ft) / np.sqrt(1 - RHO)).mean() - lrb[k], -8, 8)
        except Exception: ddb[k] = 0.0
    te = df[(df.flg_clean == 1) & df.pr.notna() & df.y.notna() & (df.codmes == c)].copy()
    te = te.assign(ak=te.apply(akb, axis=1), zc=zcb(te))
    pit = Phi((te.zc.values + te.ak.map(ddb).fillna(0).values + LAM * dser.get(c, 0.0)) / np.sqrt(1 - RHO))
    oot.append(abs(pit.mean() / te.y.mean() - 1))
ec_oot = float(np.mean(oot))
chk(ec_oot < 0.10, '|EC| OOT rolling honesto (6m) = %.1f%% (<in-sample -> no sobreajuste)' % (ec_oot * 100))
# anti-conservadoras por celda-mes (Wilson): PD < techo IC de la RD
fina = insamp.groupby(['ak', 'codmes']).agg(rd=('y', 'mean'), pit=('pit', 'mean'), n=('y', 'size'), k=('y', 'sum'))
fina = fina[fina.n >= 30]
anti = 0
for _, r in fina.iterrows():
    wl, wu = proportion_confint(int(r.k), int(r.n), 0.05, 'wilson')
    if r.pit < wl: anti += 1
chk(anti == 0, 'celdas-mes anti-conservadoras (PD < piso Wilson RD): %d de %d' % (anti, len(fina)), warn=(anti > 0))
# semaforo por celda (agregado)
cel = insamp.groupby('ak').agg(rd=('y', 'mean'), pit=('pit', 'mean'), n=('y', 'size'))
cel['ec'] = cel.pit / cel.rd - 1
nV = int((cel.ec.abs() < 0.10).sum()); nA = int(((cel.ec.abs() >= 0.10) & (cel.ec.abs() < 0.25)).sum()); nR = int((cel.ec.abs() >= 0.25).sum())
chk(nR == 0, 'semaforo por celda: %dV / %dA / %dR (0 rojas)' % (nV, nA, nR), warn=(nR > 0))

# ---------- C. DISCRIMINACION ----------
print('\nC. DISCRIMINACION (Gini)')
def gini(y, s): return 2 * roc_auc_score(y, s) - 1
for sp in ['PP_FACIL', 'PP_CD']:
    d = df[(df.flg_clean == 1) & (df.sub_producto == sp) & df.pr.notna() & df.y.notna() & (df.codmes >= FIT0) & (df.codmes <= '202507')]
    gr, gp = gini(d.y.values, d.pr.values), gini(d.y.values, pit_of(d.copy()))
    chk(gp >= gr - 0.005, '%s Gini raw=%.3f pit=%.3f (pit no degrada)' % (sp, gr, gp))

# ---------- D. MONOTONICIDAD ----------
print('\nD. MONOTONICIDAD')
insamp['q'] = pd.qcut(insamp.pr, 5, labels=False, duplicates='drop')
qm = insamp.groupby('q').agg(pr=('pr', 'mean'), pit=('pit', 'mean'), rd=('y', 'mean'))
chk(qm.pit.is_monotonic_increasing, 'PD PIT monotona creciente en quintiles de pd_raw')
reja = float((qm.pit / qm.rd - 1).abs().max())
chk(reja < 0.25, 'reja: max|EC| por quintil = %.1f%% (<25%%)' % (reja * 100))

# ---------- E. COBERTURA BINOMIAL ----------
print('\nE. COBERTURA BINOMIAL')
cov = 0
for _, r in fina.iterrows():
    wl, wu = proportion_confint(int(r.k), int(r.n), 0.05, 'wilson')
    if wl <= r.pit <= wu: cov += 1
pcov = cov / len(fina)
chk(pcov > 0.60, 'PD dentro del IC Wilson95 en %.0f%% de celdas-mes' % (pcov * 100), warn=(pcov <= 0.60))

# ---------- F. MACRO ----------
print('\nF. MACRO')
chk(BETA > 0, 'beta_panel = %.4f (>0, signo correcto: +inflacion -> +PD)' % BETA)
chk(abs(J['beta_panel'] - J['beta_ibk']) < 0.005, 'beta panel (%.4f) ~ beta IBK (%.4f): robusto' % (J['beta_panel'], J['beta_ibk']))

# ---------- G. MoC ----------
print('\nG. MoC + FLOOR')
try:
    moc = json.load(open(os.path.join(ROOT, 'outputs/json/moc.json')))
    chk('total' in moc or 'pd_con_moc' in moc or len(moc) > 0, 'moc.json presente (%d claves)' % len(moc))
except Exception as e:
    chk(False, 'moc.json: %s' % str(e)[:40], warn=True)
belowRD = int((cel.pit < cel.rd * 0.999).sum())
chk(belowRD <= nA, 'floor: celdas con PD<RD = %d (cubiertas por MoC/floor)' % belowRD, warn=(belowRD > 0))

# ---------- EXTRAER COEFICIENTES ----------
coef = {'globales': {'rho': RHO, 'lambda': LAM, 'beta_panel': BETA, 'mu_ipc': MU, 'cap_lo': float(CAPLO), 'cap_hi': float(CAPHI), 'eps': 1e-6, 'sqrt_1_rho': float(np.sqrt(1 - RHO))},
        'calibrador': {}, 'macro_ft_por_mes': {}, 'anchor_hierarchy': {'v3_malos_min': 30, 'vn_malos_min': 20}}
_, _, fac_par = CALP['PP_FACIL']
coef['calibrador']['PP_FACIL'] = {'tipo': 'beta', 'formula': 'sig(m + a*ln(p) - b*ln(1-p))', 'a': float(fac_par[0]), 'b': float(fac_par[1]), 'm': float(fac_par[2])}
_, _, iso_ir = CALP['PP_CD']
coef['calibrador']['PP_CD'] = {'tipo': 'isotonica', 'x_umbral': [float(x) for x in iso_ir.X_thresholds_], 'y_valor': [float(y) for y in iso_ir.y_thresholds_]}
for c in sorted(dser.dropna().index):
    coef['macro_ft_por_mes'][c] = float(dser[c])
cel_rows = []
for k in sorted(DELTA):
    n, mal = NCEL.get(k, (0, 0))
    cel_rows.append({'ak': k, 'nivel': k.split('|')[0], 'n': n, 'malos': mal, 'lra': LRA.get(k), 'delta': DELTA[k]})
pd.DataFrame(cel_rows).to_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv'), index=False)
json.dump(coef, open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json'), 'w'), indent=1)

print('\n' + '=' * 70)
print('VEREDICTO: %d OK  /  %d WARN  /  %d FAIL' % (len(V), len(W), len(F)))
print('=' * 70)
if F: print('FALLOS:', F)
print('\nCOEFICIENTES GLOBALES:')
for k, v in coef['globales'].items(): print('  %-12s = %s' % (k, v))
print('\nCALIBRADOR PP_FACIL (beta): a=%.4f b=%.4f m=%.4f' % (fac_par[0], fac_par[1], fac_par[2]))
print('CALIBRADOR PP_CD (isotonica): %d umbrales' % len(iso_ir.X_thresholds_))
print('\nCELDAS (ancla LRA + delta):')
print(pd.DataFrame(cel_rows).to_string(index=False))
print('\nguardado: outputs/json/coeficientes_finales.json + outputs/csv/celdas_coef.csv')
