# -*- coding: utf-8 -*-
"""Cadena PIT (metodo TC No Bank), IBK clean -- version corregida (reparos MRM):
  pd_raw -> calibrador(sub_producto, LEIDO del benchmark) -> corrimiento probit a la
  LRA (MEDIA de RD mensual) de la celda-ancla -> Vasicek PIT(ft, rho) -> lambda.

Correcciones vs la version validada:
  #1 calibrador leido de benchmark_calib.json ('chosen'), no hardcode.
  #2 anclaje jerarquico por VIABILIDAD (malos>=30): (sp,ti,nodo) -> (sp,nodo) -> (sp).
     El nodo es el eje de riesgo dominante en PP_CD (~4x) -> una celda-nodo delgada
     cae a (sp,nodo), NO a (sp,ti) (que mezclaria nodos y sobre/sub-prediria).
  #4 LRA = MEDIA POOLED de la RD (tasa realizada real Sum(malos)/Sum(n), estandar y
     consistente con el monitoreo contra la RD efectiva; corrige el sesgo de la mediana
     y el residuo anti-conservador de la media-mensual) sobre la ventana ASENTADA
     202311-202505 (00_madurez); la cola 202506-07 solo se monitorea.
  #6 beta del PANEL SS.FF (ciclo_panel.json, MA3m), con IBK como contraste.
  #5 tabla de sensibilidad de lambda (0 / MLE / 1) con |EC| y PD media (proxy ECL).
Persiste monitoreo POR CELDA (ancla y fina) + parquet por cuenta para el overlay MoC.
"""
import os
import sys
import json
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq, minimize_scalar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit  # noqa: E402
import calibradores as C  # noqa: E402

DATA = os.path.join(ROOT, 'data')
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
OUT = os.path.join(ROOT, 'outputs')
COVID = set(f'2020{m:02d}' for m in range(1, 13))
Z1_INI, MATURE_FIN, Z1_FIN = '202311', '202505', '202507'
RHO = 0.0332
MALOS_MIN = 30      # umbral de malos para anclar una celda FINA (sp,ti,nodo)
NODO_MIN = 20       # umbral (menor) para el pool de NODO -- segmento mas agregado
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)


def sem(ec):
    a = abs(ec)
    return 'V' if a <= .10 else ('A' if a <= .25 else 'R')


bench = json.load(open(os.path.join(OUT, 'json', 'benchmark_calib.json')))
CALIB_BY_SP = {sp: bench[sp]['chosen'] for sp in bench}
cyc = json.load(open(os.path.join(OUT, 'json', 'ciclo_panel.json')))
beta_panel = float(cyc['clean']['beta_ma3'])

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
df['y'] = df['target_12m'].astype(float)

# ---------- ft macro (d_t): beta*(IPC_MA3m - mu) ----------
# path DESPLEGADO = observado + senda proy (para el impacto forward Z2); beta/mu/cap
# se estiman SOLO sobre observado (via rd_hist e Z1).
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc_obs = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl']
ipc_proy = ipc[ipc.fuente != 'observado'].set_index('codmes')['infl'] if (ipc.fuente != 'observado').any() else pd.Series(dtype=float)
ipc_full = ipc_obs.combine_first(ipc_proy).sort_index()
ipc_ma3 = ipc_full.rolling(3, min_periods=1).mean()
mat = df[(df.flg_clean == 1) & df.y.notna()]
rd_mes = mat.groupby('codmes')['y'].mean()
rd_hist = rd_mes[(rd_mes.index >= '201901') & (rd_mes.index <= MATURE_FIN) & ~rd_mes.index.isin(COVID)]
xh = ipc_ma3.reindex(rd_hist.index).values
beta_ibk = ols_hac(probit(rd_hist.values), xh)['beta'][1]
beta = beta_panel
mu = float(ipc_ma3.loc[(ipc_ma3.index >= Z1_INI) & (ipc_ma3.index <= MATURE_FIN)].mean())
d_raw = beta * (ipc_ma3 - mu)
lo, hi = np.nanpercentile(d_raw.reindex(rd_hist.index).values, [5, 95])
d_t = d_raw.clip(lo, hi)
print("calibrador (benchmark): %s" % CALIB_BY_SP)
print("ft: beta_panel=%.4f (IBK contraste=%.4f)  mu=%.3f  cap=[%.3f, %.3f]" % (beta, beta_ibk, mu, lo, hi))

# ---------- Z1 asentado (fit) por celda ----------
z1 = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() &
        (df.codmes >= Z1_INI) & (df.codmes <= MATURE_FIN)].copy()
z1['p'] = z1['pd_raw'].astype(float)

# grano de anclaje jerarquico por viabilidad (malos>=MALOS_MIN)
v3 = set(k for k, v in z1.groupby(['sub_producto', 'tipo_ingreso', 'nodo'])['y'].sum().items() if v >= MALOS_MIN)
vn = set(k for k, v in z1.groupby(['sub_producto', 'nodo'])['y'].sum().items() if v >= NODO_MIN)


def anchor_key(r):
    k3 = (r['sub_producto'], r['tipo_ingreso'], r['nodo'])
    if k3 in v3:
        return ('ti_nodo', r['sub_producto'], r['tipo_ingreso'], r['nodo'])
    if (r['sub_producto'], r['nodo']) in vn:
        return ('nodo', r['sub_producto'], r['nodo'])
    return ('prod', r['sub_producto'])


z1['anchor'] = z1.apply(anchor_key, axis=1)


def lra_mean_of(g):
    return float(g['y'].mean())          # media POOLED = tasa de default realizada (LRA estandar)


def pop_of(k):
    if k[0] == 'ti_nodo':
        return z1[(z1.sub_producto == k[1]) & (z1.tipo_ingreso == k[2]) & (z1.nodo == k[3])]
    if k[0] == 'nodo':
        return z1[(z1.sub_producto == k[1]) & (z1.nodo == k[2])]
    return z1[z1.sub_producto == k[1]]


lra = {}
for k in z1['anchor'].unique():
    g = pop_of(k)
    lra[k] = {'lra': lra_mean_of(g), 'malos': int(g['y'].sum()), 'n': len(g)}
print("\nanclas (%d):" % len(lra))
for k in sorted(lra, key=lambda x: (x[1], x)):
    print("  %-42s LRA=%6.2f%%  malos=%d  n=%d" % (str(k), lra[k]['lra'] * 100, lra[k]['malos'], lra[k]['n']))

# ---------- calibrador por sub_producto ----------
calib_fit = {}
z1['pd_cal'] = 0.0
for sp, g in z1.groupby('sub_producto'):
    fit, ap = C.CALIBS[CALIB_BY_SP[sp]]
    par = fit(g['p'].values, g['y'].values)
    calib_fit[sp] = (ap, par)
    z1.loc[g.index, 'pd_cal'] = ap(g['p'].values, par)

# ---------- Vasicek PIT: se ANCLA la PD PIT DESPLEGADA (no la TTC intermedia) ----------
# El factor /sqrt(1-rho) baja la PD aun con ft=0; anclar pd_ttc dejaria un sesgo
# anti-conservador ~-4%. Se resuelve delta por ancla para que media(pd_pit sobre la
# ventana asentada, al lambda desplegado) = LRA -> PD desplegada INSESGADA vs realizada.
z1['dt'] = d_t.reindex(z1['codmes']).values
z1['zc'] = Phinv(clp(z1['pd_cal'].values))
grp = z1.groupby('codmes')
D, N = grp['y'].sum(), grp['y'].count()


def solve_deltas(lam):
    dd = {}
    for k, g in z1.groupby('anchor'):
        zc, ft, target = g['zc'].values, g['dt'].values, lra[k]['lra']
        try:
            dd[k] = brentq(lambda d: Phi((zc + d + lam * ft) / np.sqrt(1 - RHO)).mean() - target, -8, 8)
        except Exception:
            dd[k] = 0.0
    return dd


def pit_with(lam, dd):
    dl = z1['anchor'].map(dd).values
    return Phi((z1['zc'].values + dl + lam * z1['dt'].values) / np.sqrt(1 - RHO))


def negll(lam):
    dd = solve_deltas(lam)
    pm = pd.Series(pit_with(lam, dd), index=z1.index).groupby(z1['codmes']).mean().reindex(D.index).clip(1e-6, 1 - 1e-6)
    return -np.sum(D.values * np.log(pm.values) + (N.values - D.values) * np.log(1 - pm.values))


lam_mle = float(minimize_scalar(negll, bounds=(0.0, 3.0), method='bounded').x)


def monthly_ec(pit):
    t = pd.DataFrame({'cm': z1['codmes'].values, 'y': z1['y'].values, 'pit': pit})
    g = t.groupby('cm').agg(rd=('y', 'mean'), pit=('pit', 'mean'))
    return g['pit'] / g['rd'] - 1


# PD forward (Z2 202508-202607): donde lambda SI mueve el nivel (ft != 0 en la senda).
# Se calibra con el MISMO calibrador y se aplica el MISMO delta que en Z1 (consistente).
z2 = df[(df.flg_clean == 1) & df.pd_raw.notna() & (df.codmes >= '202508') & (df.codmes <= '202607')].copy()
z2['anchor'] = z2.apply(anchor_key, axis=1)
z2['pd_cal'] = 0.0
for sp, g in z2.groupby('sub_producto'):
    ap, par = calib_fit[sp]
    z2.loc[g.index, 'pd_cal'] = ap(g['pd_raw'].astype(float).values, par)
z2['zc'] = Phinv(clp(z2['pd_cal'].values))
z2['dt'] = d_t.reindex(z2['codmes']).values


def fwd_pd(lam, dd):
    dl = z2['anchor'].map(dd).fillna(0.0).values
    return Phi((z2['zc'].values + dl + lam * z2['dt'].values) / np.sqrt(1 - RHO)).mean()


print("\n== Sensibilidad lambda (reparo #5) -- cada lambda RE-ANCLADO a la LRA ==")
print("  lambda          |EC|med(asent)  V/A/R    PD_media_Z1   PD_fwd_Z2   (impacto forward)")
lam_tab = {}
for tag, lm in [('0 (sin macro)', 0.0), ('MLE=%.2f' % lam_mle, lam_mle), ('1 (TCNB)', 1.0)]:
    dd = solve_deltas(lm)
    pit = pit_with(lm, dd)
    ec = monthly_ec(pit)
    s = ec.apply(sem)
    pdz1, pdz2 = float(pit.mean()), float(fwd_pd(lm, dd))
    lam_tab[tag] = {'lambda': float(lm), 'ec_abs_mean': float(ec.abs().mean()),
                    'V': int((s == 'V').sum()), 'A': int((s == 'A').sum()), 'R': int((s == 'R').sum()),
                    'pd_media_z1': pdz1, 'pd_fwd_z2': pdz2}
    print("  %-14s %9.1f%%     %d/%d/%d   %9.3f%%   %9.3f%%"
          % (tag, ec.abs().mean() * 100, (s == 'V').sum(), (s == 'A').sum(), (s == 'R').sum(), pdz1 * 100, pdz2 * 100))

ec0 = monthly_ec(pit_with(0.0, solve_deltas(0.0))).abs().mean()
ec_mle = monthly_ec(pit_with(lam_mle, solve_deltas(lam_mle))).abs().mean()
if lam_mle >= 0.5 and ec_mle <= ec0:
    lam, lam_src = lam_mle, 'MLE (identificado, mejora |EC| vs sin-macro)'
else:
    lam, lam_src = 1.0, 'fijado 1 (overlay conservador; MLE=%.2f<0.5 por IPC casi plano en Z1)' % lam_mle
deltas = solve_deltas(lam)
z1['delta'] = z1['anchor'].map(deltas).values
z1['pd_ttc'] = Phi((z1['zc'].values + z1['delta'].values) / np.sqrt(1 - RHO))   # PD neutral-ciclo (ft=0)
z1['pd_pit'] = pit_with(lam, deltas)
# PD forward desplegada por cohorte inmadura (para la proyeccion V1, 07)
z2['pd_pit'] = Phi((z2['zc'].values + z2['anchor'].map(deltas).fillna(0.0).values + lam * z2['dt'].values) / np.sqrt(1 - RHO))
z2.groupby('codmes')['pd_pit'].mean().rename('pd_modelo').to_csv(os.path.join(OUT, 'csv', 'pd_forward_cohorte.csv'))
print("  --> lambda DESPLEGADO = %.3f  [%s]" % (lam, lam_src))

# ---------- monitoreo pooled mensual (full, cola informativa) ----------
zf = df[(df.flg_clean == 1) & df.pd_raw.notna() & df.y.notna() &
        (df.codmes >= Z1_INI) & (df.codmes <= Z1_FIN)].copy()
zf['anchor'] = zf.apply(anchor_key, axis=1)
zf['pd_cal'] = 0.0
for sp, g in zf.groupby('sub_producto'):
    ap, par = calib_fit[sp]
    zf.loc[g.index, 'pd_cal'] = ap(g['pd_raw'].astype(float).values, par)
zf['delta'] = zf['anchor'].map(deltas).fillna(0.0)
zf['dt'] = d_t.reindex(zf['codmes']).values
zf['pd_pit'] = Phi((Phinv(clp(zf['pd_cal'].values)) + zf['delta'].values + lam * zf['dt'].values) / np.sqrt(1 - RHO))

mon = pd.DataFrame({'rd': zf.groupby('codmes')['y'].mean(), 'n': zf.groupby('codmes')['y'].count(),
                    'pd_pit': zf.groupby('codmes')['pd_pit'].mean()})
mon['ec_pit'] = mon['pd_pit'] / mon['rd'] - 1
mon['sem_pit'] = mon['ec_pit'].apply(sem)
mon['asentado'] = [c <= MATURE_FIN for c in mon.index]
m_set = mon[mon['asentado']]
print("\n== Calce mensual pooled ==")
print("  ASENTADO (%s-%s): |EC|=%.1f%%  V/A/R=%d/%d/%d"
      % (Z1_INI, MATURE_FIN, m_set['ec_pit'].abs().mean() * 100,
         (m_set['sem_pit'] == 'V').sum(), (m_set['sem_pit'] == 'A').sum(), (m_set['sem_pit'] == 'R').sum()))
print("  cola informativa 202506-07: EC=%s (anada reciente de menor riesgo, no asentada)"
      % ["%+.0f%%" % (mon.loc[c, 'ec_pit'] * 100) for c in mon.index if c > MATURE_FIN])

# ---------- monitoreo POR CELDA (reparo #2) ----------
def cell_table(dfx, keys):
    t = dfx.groupby(keys).apply(lambda g: pd.Series(
        {'n': len(g), 'malos': int(g['y'].sum()), 'rd': g['y'].mean(), 'pd_pit': g['pd_pit'].mean()}),
        include_groups=False)
    t['ec'] = t['pd_pit'] / t['rd'] - 1
    t['sem'] = t['ec'].apply(sem)
    return t


fina = cell_table(z1, ['sub_producto', 'tipo_ingreso', 'nodo'])
print("\n== Calce por CELDA FINA (asentado) ==")
with pd.option_context('display.width', 160):
    print(fina.assign(rd=(fina.rd * 100).round(2), pd_pit=(fina.pd_pit * 100).round(2), ec=(fina.ec * 100).round(1)).to_string())
nfV, nfA, nfR = int((fina['sem'] == 'V').sum()), int((fina['sem'] == 'A').sum()), int((fina['sem'] == 'R').sum())
anticons = int((fina['ec'] < -0.10).sum())
print("  celdas finas: V=%d A=%d R=%d  |  anti-conservadoras (EC<-10%%): %d" % (nfV, nfA, nfR, anticons))

# ---------- persistencia ----------
os.makedirs(os.path.join(OUT, 'parquets'), exist_ok=True)
mon.to_csv(os.path.join(OUT, 'csv', 'monitoreo_pit.csv'))
fina.reset_index().to_csv(os.path.join(OUT, 'csv', 'monitoreo_celda_fina.csv'), index=False)
z1[['codmes', 'sub_producto', 'tipo_ingreso', 'nodo', 'pd_ttc', 'pd_pit', 'y']].assign(
    anchor=z1['anchor'].astype(str)).to_parquet(os.path.join(OUT, 'parquets', 'pd_pit_cuentas.parquet'))
json.dump({'rho': RHO, 'lambda': lam, 'lambda_src': lam_src, 'lambda_mle_z1': lam_mle, 'lambda_tabla': lam_tab,
           'beta_panel': beta, 'beta_ibk': float(beta_ibk), 'mu_ipc': mu, 'cap': [float(lo), float(hi)],
           'calibrador_por_subproducto': CALIB_BY_SP, 'malos_min_nodo': MALOS_MIN,
           'ec_pit_asentado': float(m_set['ec_pit'].abs().mean()),
           'lra': {str(k): v for k, v in lra.items()},
           'semaforo_pooled_asentado': {'V': int((m_set['sem_pit'] == 'V').sum()), 'A': int((m_set['sem_pit'] == 'A').sum()), 'R': int((m_set['sem_pit'] == 'R').sum())},
           'semaforo_celda_fina': {'V': nfV, 'A': nfA, 'R': nfR, 'anticons_<-10': anticons}},
          open(os.path.join(OUT, 'json', 'pit_transformation.json'), 'w'), indent=2)
print("\nguardado -> pit_transformation.json + monitoreo_{pit,celda_fina}.csv + parquets/pd_pit_cuentas.parquet")
