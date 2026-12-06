# =============================================================================
# 03 - Factor sistemico ft   (REESCRITO para TC No Bancarizado)
# =============================================================================
# POR QUE NO ES EL 03 ORIGINAL
#   El paso original ajusta probit(RD_ibk) ~ macro sobre una sola entidad. Sobre
#   este producto eso no identifica nada: IBK mezcla ciclo con su propia politica
#   de admision, y toda regresion en niveles sale espuria. Medido: la expectativa
#   de inflacion correlaciona +0.60 con la RD de IBK en niveles y el ajuste
#   completo da positivo, pero las DOS MITADES dan negativo. Es tendencia contra
#   tendencia.
#
# COMO SE IDENTIFICA EL CICLO
#   Panel de las 5 entidades del alcance con efectos fijos de entidad y efectos
#   de tiempo. Lo que mueve a las cinco a la vez es ciclo; lo idiosincratico de
#   cada banco cae al residuo por construccion. 355 celdas, 71 meses, 1.63M
#   registros. Los efectos de tiempo SON el ciclo comun.
#
#   Que esto era necesario quedo probado por descarte: el mismo panel con el
#   factor de PD adentro se recorta a 28 meses (pd_raw arranca en 202303) y ahi
#   la macro da p=0.08 y dR2=0.03. Con los 71 meses da p=3.5e-11 y dR2=0.333.
#
# LA VARIABLE
#   Inflacion = variacion interanual del IPC, CONTEMPORANEA (lag 0).
#     - Los rezagos se caen: -1, -3 y -6 cambian de signo entre mitades.
#     - Los leads mejoran algo el panel pero empeoran IBK de forma monotona:
#       el MAE fuera de muestra pasa de 69.6 a 116.6 bps entre k=0 y k=4, y la
#       carga trepa de 0.73 a 2.07 (el regresor se vuelve peor proxy).
#     - Cuando el panel y IBK discrepan manda IBK, que es lo que se calibra.
#   Se eligio inflacion sobre expectativa de inflacion (correlacionan 0.970):
#   empatan fuera de muestra (69.6 vs 68.4 bps) y la inflacion gana dentro
#   (53.0 vs 60.8), pero sobre todo TIENE PROYECCION POR ESCENARIO hasta 2029.
#
#   Se descarto el desempleo pese a ganar por p-valor en toda prueba ingenua:
#   signo invertido, y en el panel largo cambia de signo entre mitades. Capturaba
#   la reaccion de admision de los bancos, no riesgo: el volumen admitido explica
#   la mora con +0.408 (p=1.8e-19). Su reversion a la media fue testeada como
#   posible mecanismo del signo y REFUTADA (r=+0.13, p=0.23).
#
# LOS DOS ESCALONES, FECHADOS POR VOLUMEN
#   transit 202307-202310  apreton sistemico: IBK -7.8pp y vol -49%, pero el
#                          resto tambien cae (-2.7pp, vol -33%). Transitorio: el
#                          volumen se recupera y la RD vuelve a 12.9%.
#   post    202411         idiosincratico puro: IBK corta 38% de volumen mientras
#                          el mercado crece 36%, las RD van en direcciones
#                          opuestas, y el Gini de IBK cae 0.544 -> 0.375 sin que
#                          el del resto se mueva (0.44 -> 0.43).
#
# LO QUE ESTO CUESTA
#   Nada en proyeccion: la inflacion es contemporanea y macro_tcnb.csv ya trae
#   observado + despeje + escenarios. Si aun asi falta un mes, el paso LEVANTA.
# =============================================================================
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import norm
from statsmodels.stats.stattools import durbin_watson
from statsmodels.tsa.stattools import adfuller

warnings.filterwarnings("ignore")
_PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT / 'src'))
from config import (RANDOM_SEED, PATHS, SUBPRODUCTO_FILTER, TARGET_COL, SCORE_COL,
                    MACRO_COL, MACRO_LAG, MACRO_BETA, MACRO_SERIE, PANEL_RD,
                    PANEL_ENTIDADES, PANEL_MIN_N, BREAK_CODMES, BREAK_TRANSIT,
                    REGIME_WINDOWS, COVID_EXCL_MONTHS, IBK_CODE)

np.random.seed(RANDOM_SEED)
z = lambda x: norm.ppf(np.clip(np.asarray(x, float), 1e-6, 1 - 1e-6))

z1 = pd.read_parquet(PATHS['parquets'] / 'z1.parquet')
z2 = pd.read_parquet(PATHS['parquets'] / 'z2.parquet')
for d in (z1, z2):
    d['codmes'] = d['codmes'].astype(str)

# --- macro: observado, despeje y proyeccion, en un solo archivo versionado -----
mac = pd.read_csv(MACRO_SERIE)
mac['codmes'] = mac.codmes.astype(str)
serie = mac.set_index('codmes')[MACRO_COL]
if MACRO_LAG:
    serie = serie.shift(MACRO_LAG)

# --- ciclo comun: panel de 5 entidades con efectos fijos ----------------------
pan = pd.read_csv(PANEL_RD, dtype={'entidad': str})
pan['codmes'] = pan.codmes.astype(str)
pan = pan[(pan.entidad.isin(PANEL_ENTIDADES)) & (pan.n >= PANEL_MIN_N)]
completos = pan.groupby('codmes').entidad.nunique()
meses_pan = sorted(completos[completos == len(PANEL_ENTIDADES)].index)
pan = pan[pan.codmes.isin(meses_pan)].copy()
pan['y'] = z(pan.rd)
Xe = pd.get_dummies(pan.entidad, prefix='e', drop_first=True).astype(float)
Xt = pd.get_dummies(pan.codmes, prefix='m', drop_first=True).astype(float)
mp = sm.OLS(pan.y, sm.add_constant(pd.concat([Xe, Xt], axis=1))).fit()
ciclo = pd.Series({meses_pan[0]: 0.0})
for c in Xt.columns:
    ciclo[c[2:]] = mp.params[c]
ciclo = ciclo.sort_index()
ciclo = ciclo - ciclo.mean()

# --- la macro contra ese ciclo, con control de tendencia y curvatura ----------
cc = pd.DataFrame({'codmes': ciclo.index, 'ciclo': ciclo.values})
cc['macro'] = serie.reindex(cc.codmes).values
cc = cc.dropna(subset=['macro']).reset_index(drop=True)
tt = np.arange(len(cc), dtype=float)
cc['t'] = (tt - tt.mean()) / tt.std()
cc['t2'] = cc.t ** 2
mm = sm.OLS(cc.ciclo, sm.add_constant(cc[['t', 't2', 'macro']])).fit()
m0 = sm.OLS(cc.ciclo, sm.add_constant(cc[['t', 't2']])).fit()
h = len(cc) // 2
b1 = sm.OLS(cc[:h].ciclo, sm.add_constant(cc[:h][['t', 't2', 'macro']])).fit().params['macro']
b2 = sm.OLS(cc[h:].ciclo, sm.add_constant(cc[h:][['t', 't2', 'macro']])).fit().params['macro']

MU = float(cc.macro.mean())
ft_macro = MACRO_BETA * (serie - MU)          # el ft macro, para TODO el calendario

# --- la ecuacion de IBK: escalones, factor de PD y carga sobre el ciclo -------
g = (z1.groupby('codmes')
        .agg(n=(SCORE_COL, 'size'), pd_m=(SCORE_COL, 'mean'), rd=(TARGET_COL, 'mean'))
        .reset_index())
g = g[~g.codmes.isin(COVID_EXCL_MONTHS)].reset_index(drop=True)
g['zr'] = z(g.rd)
g['zp'] = z(g.pd_m)
g['tra'] = g.codmes.between(*BREAK_TRANSIT).astype(int)
g['post'] = (g.codmes >= BREAK_CODMES).astype(int)
g['ftm'] = ft_macro.reindex(g.codmes).values

falt = g[g.ftm.isna()].codmes.tolist()
if falt:
    raise AssertionError(
        f"GATE 03: {len(falt)} cohortes del ajuste sin macro: {falt[:6]}. "
        f"{MACRO_SERIE.name} cubre {serie.dropna().index.min()}..{serie.dropna().index.max()}.")

X = ['tra', 'post', 'zp', 'ftm']
mod = sm.OLS(g.zr, sm.add_constant(g[X])).fit()
sin_macro = sm.OLS(g.zr, sm.add_constant(g[['tra', 'post', 'zp']])).fit()
dw = durbin_watson(mod.resid)
adf_p = adfuller(mod.resid)[1]
rd_fit = norm.cdf(mod.fittedvalues)
mae = float(np.abs(rd_fit - g.rd).mean())
CARGA = float(mod.params['ftm'])
B_PD = float(mod.params['zp'])

# --- ft para el calendario completo, con UNA SOLA constante de centrado -------
# La parte ciclica es b*zp + carga*ftm. El nivel queda en la constante y los
# escalones. El centrado se calcula UNA VEZ sobre la ventana de ajuste y se resta
# igual en Z1 y en Z2: si Z2 se centrara con su propia media, su ft quedaria
# fuera de la escala de Z1 y el cap anti-extrapolacion lo taparia en silencio.
def arma(df):
    o = (df.groupby('codmes')
           .agg(n=(SCORE_COL, 'size'), pd_m=(SCORE_COL, 'mean')).reset_index())
    o['zp'] = z(o.pd_m)
    o['ftm'] = ft_macro.reindex(o.codmes).values
    o['tra'] = o.codmes.between(*BREAK_TRANSIT).astype(int)
    o['post'] = (o.codmes >= BREAK_CODMES).astype(int)
    # SOLO el ciclo. zp queda como CONTROL en la estimacion de la carga (sin el,
    # la carga sale sesgada por variable omitida) pero NO se exporta al ft: el
    # score ya entra individualmente en pd_ttc_adj via BetaCal, y meterlo tambien
    # como media mensual lo cuenta dos veces. Medido: el TTC del regimen ya baja
    # -32.4% por composicion, y el ft lo bajaba otros -0.206 probit, dejando la
    # PD entregada 45% por debajo de la mora observada.
    o['ft_bruto'] = CARGA * o.ftm
    return o

gz = arma(z1)
hz = arma(z2)
CENTRO = float(gz.loc[gz.codmes.isin(g.codmes), 'ft_bruto'].mean())
for o in (gz, hz):
    o['ft_GLOBAL'] = o.ft_bruto - CENTRO
    o['rd_pred_GLOBAL'] = norm.cdf(mod.params['const'] + mod.params['tra'] * o.tra
                                   + mod.params['post'] * o.post + o.ft_bruto)

falt_z2 = hz[hz.ftm.isna()].codmes.tolist()
if falt_z2:
    raise AssertionError(
        f"GATE 03: {len(falt_z2)} de {len(hz)} cohortes de Z2 sin macro: {falt_z2}. "
        f"El paso 06 las dejaria en NaN y el flujo saldria 0 sin avisar.")

ft_cal = pd.concat([gz[['codmes', 'ft_GLOBAL', 'rd_pred_GLOBAL', 'zp', 'ftm', 'tra', 'post']],
                    hz[['codmes', 'ft_GLOBAL', 'rd_pred_GLOBAL', 'zp', 'ftm', 'tra', 'post']]],
                   ignore_index=True).sort_values('codmes')
ft_cal = ft_cal.rename(columns={'ftm': 'macro'})

reg_r2 = {}
for w, (a, b) in REGIME_WINDOWS.items():
    x = g[(g.codmes >= a) & (g.codmes <= b)]
    reg_r2[w] = float(sm.OLS(x.zr, sm.add_constant(x[X])).fit().rsquared) if len(x) > 8 else None

print(f"03 Factor {SUBPRODUCTO_FILTER} | panel {len(PANEL_ENTIDADES)}x{len(meses_pan)} meses "
      f"({len(pan)} celdas) | ciclo sd={ciclo.std():.4f}")
print(f"  macro vs ciclo comun: b={mm.params['macro']:+.5f} (p={mm.pvalues['macro']:.2e}) "
      f"dR2={mm.rsquared - m0.rsquared:+.3f}  mitades {b1:+.4f} / {b2:+.4f}")
print(f"  IBK: meses_fit={len(g)} | R2={mod.rsquared:.4f} | DW={dw:.3f} "
      f"| ADF_resid p={adf_p:.4f} | MAE={1e4*mae:.1f} bps")
print(f"  factor PD b={B_PD:.3f} (p={mod.pvalues['zp']:.2e})   "
      f"carga sobre el ciclo={CARGA:+.4f} (p={mod.pvalues['ftm']:.2e})   "
      f"escalones tra={mod.params['tra']:+.4f} post={mod.params['post']:+.4f}")
print(f"  aporte de la macro sobre el modelo sin ella: dR2 {mod.rsquared - sin_macro.rsquared:+.4f}  "
      f"dAIC {mod.aic - sin_macro.aic:+.1f}")
print(f"  ft centrado con UNA constante ({CENTRO:+.4f}) | Z1 media {gz.ft_GLOBAL.mean():+.5f} "
      f"| Z2 media {hz.ft_GLOBAL.mean():+.5f} | Z2 cohortes sin macro: 0")

ft_cal.to_csv(PATHS['csv'] / 'ft_calendario.csv', index=False)
out = {
    'product': SUBPRODUCTO_FILTER,
    'especificacion': 'ft = beta*(inflacion - mu); probit(RD_ibk) = a + d1*transit + d2*post + b*probit(PD) + carga*ft',
    'identificacion_ciclo': f'panel {len(PANEL_ENTIDADES)} entidades, efectos fijos de entidad y de tiempo',
    'panel': {'entidades': PANEL_ENTIDADES, 'n_meses': len(meses_pan), 'n_celdas': int(len(pan)),
              'ciclo_sd': float(ciclo.std()), 'ciclo_rango': [float(ciclo.min()), float(ciclo.max())]},
    # contrato del paso 08 y del reporte 09: lista de variables del champion
    'champion_variables': [f'{MACRO_COL}_lag{MACRO_LAG}' if MACRO_LAG else MACRO_COL],
    'champion_spec': 'ciclo comun del panel + factor PD + dos escalones',
    'macro_col': MACRO_COL, 'macro_lag': MACRO_LAG, 'macro_beta': MACRO_BETA,
    'macro_mu': MU,
    'macro_vs_ciclo': {'beta': float(mm.params['macro']), 'pval': float(mm.pvalues['macro']),
                       'dr2': float(mm.rsquared - m0.rsquared),
                       'mitades': [float(b1), float(b2)],
                       'razon_mitades': float(b2 / b1) if b1 else None},
    'break_transit': list(BREAK_TRANSIT), 'break_codmes': BREAK_CODMES,
    'betas_estimated': [float(CARGA)],
    'betas_todos': {k: float(v) for k, v in mod.params.items()},
    'pvalues': {k: float(v) for k, v in mod.pvalues.items()},
    'r2': float(mod.rsquared), 'r2_adj': float(mod.rsquared_adj),
    'r2_sin_macro': float(sin_macro.rsquared),
    'dw': float(dw), 'adf_resid_pval': float(adf_p), 'mae_rd': mae,
    'n_meses_fit': int(len(g)), 'ft_n_meses': int(len(ft_cal)),
    'ft_range': [float(ft_cal.ft_GLOBAL.min()), float(ft_cal.ft_GLOBAL.max())],
    'ft_centro': CENTRO,
    'ft_source': 'ciclo_comun_panel_5_entidades_mas_factor_pd',
    'regime_filter': {'windows': {k: list(v) for k, v in REGIME_WINDOWS.items()},
                      'r2_by_regime': reg_r2},
    'z2_sin_macro': [],
    'inference': {'note': f'DW={dw:.2f}. p-valores inflados por el solape de 11 de 12 meses '
                          f'entre cohortes: la magnitud confiable es dR2, no el p.'},
}
with open(PATHS['json'] / 'macro_model.json', 'w') as f:
    json.dump(out, f, indent=2)
print("  export: ft_calendario.csv, macro_model.json")
