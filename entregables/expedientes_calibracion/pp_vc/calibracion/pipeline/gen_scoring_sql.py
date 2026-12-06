# -*- coding: utf-8 -*-
"""Genera el scoreo Athena: SQL autocontenido (globales+beta+celdas embebidos)
+ 2 CSV de apoyo (isotonica PP_CD binneada, ft por mes obs+proy) listos para cargar."""
import os, sys, json, numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import calibradores as C
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
cel = pd.read_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv'))
g = co['globales']; fac = co['calibrador']['PP_FACIL']; iso = co['calibrador']['PP_CD']
TCNB = r'C:\Users\CARLOS\Documental\..'  # no usado
# --- 1) isotonica PP_CD binneada (p_bin -> pd_cal), 1000 bins ---
xu = np.array(iso['x_umbral']); yu = np.array(iso['y_valor'])
segs = [(0.0, float(xu[0]), float(yu[0]), float(yu[0]))]                 # clip inferior (flat = y_min)
for i in range(len(xu) - 1):
    segs.append((float(xu[i]), float(xu[i + 1]), float(yu[i]), float(yu[i + 1])))  # interp lineal
segs.append((float(xu[-1]), 1.0000001, float(yu[-1]), float(yu[-1])))   # clip superior (flat = y_max)
pd.DataFrame(segs, columns=['x_lo', 'x_hi', 'y_lo', 'y_hi']).to_csv(
    os.path.join(ROOT, 'outputs/csv/coef_iso_ppcd.csv'), index=False)
# --- 2) ft por mes (observado + proyeccion BASE), MA3 continuo, capeado ---
macro = pd.read_csv(r'C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data\macro_tcnb.csv', dtype={'codmes': str})
obs = macro[macro.fuente == 'observado'][['codmes', 'infl']]
proj = macro.dropna(subset=['infl_BASE']); proj = proj[proj.codmes > obs.codmes.max()][['codmes', 'infl_BASE']].rename(columns={'infl_BASE': 'infl'})
full = pd.concat([obs, proj]).drop_duplicates('codmes').sort_values('codmes').set_index('codmes')
ma3 = full['infl'].rolling(3, min_periods=1).mean()
ft = (g['beta_panel'] * (ma3 - g['mu_ipc'])).clip(g['cap_lo'], g['cap_hi'])
pd.DataFrame({'codmes': ft.index, 'ft': ft.values}).to_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), index=False)
# --- 3) SQL ---
cells_sql = ',\n'.join("    ('%s', %.6f)" % (r.ak, r.delta) for _, r in cel.iterrows())
sql = f"""-- =====================================================================
-- SCOREO PD PP VC (PIT) EN ATHENA  |  metodo TC No Bank
-- Requiere engine Trino/Presto (Athena v2/v3): normal_cdf, inverse_normal_cdf
-- Coeficientes desplegados embebidos. Tablas de apoyo (crear una vez):
--   coef_iso_ppcd (x_lo,x_hi,y_lo,y_hi double)   <- outputs/csv/coef_iso_ppcd.csv  (segmentos isotonica, interp lineal)
--   coef_ft_mes   (codmes varchar, ft double)    <- outputs/csv/coef_ft_mes.csv
-- Globales: rho={g['rho']}  lambda={g['lambda']}  sqrt(1-rho)={g['sqrt_1_rho']:.6f}
--           beta={g['beta_panel']:.6f}  mu={g['mu_ipc']:.4f}  eps={g['eps']}
-- =====================================================================
WITH base AS (
  SELECT codmes, key_value, sub_producto, tipo_ingreso, nodo,
         greatest(least(CAST(pd_raw AS double), 1-1e-6), 1e-6) AS p
  FROM disc_model_owner.ds_adm_pp_cdpp_cal
  WHERE flg_calib = 1 AND pd_raw IS NOT NULL
),
coef_celda(ak, delta) AS (VALUES
{cells_sql}
),
cal AS (   -- paso 1: calibrador -> prob calibrada
  SELECT b.*,
    CASE WHEN b.sub_producto='PP_FACIL'
           THEN 1.0/(1.0 + exp(-({fac['m']:.6f} + {fac['a']:.6f}*ln(b.p) - {fac['b']:.6f}*ln(1-b.p))))
         WHEN b.sub_producto='PP_CD'                       -- interp lineal en el segmento (= sklearn isotonic)
           THEN iso.y_lo + (iso.y_hi-iso.y_lo)*(b.p-iso.x_lo)/(iso.x_hi-iso.x_lo)
    END AS pcal
  FROM base b
  LEFT JOIN coef_iso_ppcd iso ON b.sub_producto='PP_CD' AND b.p >= iso.x_lo AND b.p < iso.x_hi
),
sc AS (    -- paso 2-3-4: ancla de celda (jerarquia t->n->p) + ft del mes
  SELECT c.*,
    COALESCE(dt.delta, dn.delta, dp.delta, 0.0) AS delta,
    COALESCE(ft.ft, 0.0) AS ft
  FROM cal c
  LEFT JOIN coef_celda dt ON dt.ak = 't|'||c.sub_producto||'|'||c.tipo_ingreso||'|'||c.nodo
  LEFT JOIN coef_celda dn ON dn.ak = 'n|'||c.sub_producto||'|'||c.nodo
  LEFT JOIN coef_celda dp ON dp.ak = 'p|'||c.sub_producto
  LEFT JOIN coef_ft_mes ft ON ft.codmes = c.codmes
)
scored AS (   -- paso 5: probit inverso + Vasicek PIT -> pd_pit
  SELECT c.codmes, c.key_value, c.sub_producto, c.tipo_ingreso, c.nodo, c.pcal,
    normal_cdf(0, 1,
      ( inverse_normal_cdf(0, 1, greatest(least(c.pcal,1-1e-6),1e-6))
        + c.delta + {g['lambda']} * c.ft ) / {g['sqrt_1_rho']:.6f}
    ) AS pd_pit
  FROM sc c
)
SELECT
  codmes, key_value, sub_producto,
  tipo_ingreso, nodo,                                                 -- nodos drivers
  CASE WHEN sub_producto='PP_FACIL' THEN pd_pit END                 AS prob_modelo_ppfacil,
  CASE WHEN sub_producto='PP_CD'    THEN pd_pit END                 AS prob_modelo_ppcd,
  CASE WHEN sub_producto='PP_FACIL' THEN round(1000.0*(1-pd_pit))   END AS puntuacion_modelo_ppfacil,
  CASE WHEN sub_producto='PP_CD'    THEN round(1000.0*(1-pd_pit))   END AS puntuacion_modelo_ppcd
FROM scored
-- puntuacion = 1000*(1-prob)  (pd=0 -> 1000, pd=1 -> 0). Quitar round() si se quiere continua.
-- MoC opcional: derivar prob/puntuacion del PD POST-MoC (sumar overlay a pd_pit antes de estos CASE).
"""
open(os.path.join(ROOT, 'outputs/scoring_athena.sql'), 'w', encoding='utf-8').write(sql)
print('OK -> outputs/scoring_athena.sql')
print('OK -> outputs/csv/coef_iso_ppcd.csv (%d segmentos, interp lineal)' % len(segs))
print('OK -> outputs/csv/coef_ft_mes.csv (%d meses: %s -> %s)' % (len(ft), ft.index.min(), ft.index.max()))
print('\n--- primeras lineas del SQL ---')
print('\n'.join(sql.splitlines()[:40]))
