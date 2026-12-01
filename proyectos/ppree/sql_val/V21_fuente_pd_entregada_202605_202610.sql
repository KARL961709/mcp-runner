-- ============================================================================
-- V21. DE DONDE SALE LA PD DE LA TABLA ENTREGADA EN 202605-202610, cuando reen v4
--   ya no tiene dato. READ-ONLY, un statement, agregado. Mismo mes (desfase 0).
--   v5 se cruza solo por key_value (cod_tip_doc no verificado en esa tabla)
-- ============================================================================
WITH a AS (
  SELECT CAST(cod_mes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(prob_modelo AS DOUBLE)) AS p
  FROM d_perm_aws.t_agg_comppree_rsk_v2
  WHERE CAST(cod_mes AS VARCHAR) IN ('202605', '202606', '202607', '202608', '202609', '202610')
  GROUP BY CAST(cod_mes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
),
r AS (
  SELECT 'reen v4' AS fuente, CAST(codmes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(pd_comppp_reen_itc AS DOUBLE)) AS p
  FROM disc_riesgos.t_b39918_scr_stockpp_itc_reen_reprocesov4
  WHERE CAST(codmes AS VARCHAR) IN ('202605', '202606', '202607', '202608', '202609', '202610')
    AND pd_comppp_reen_itc IS NOT NULL
  GROUP BY CAST(codmes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
  UNION ALL
  SELECT 'stock v4' AS fuente, CAST(codmes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(pd_comppp_reen_itc AS DOUBLE)) AS p
  FROM disc_riesgos.t_b39918_scr_stockpp_itc_reprocesov4
  WHERE CAST(codmes AS VARCHAR) IN ('202605', '202606', '202607', '202608', '202609', '202610')
    AND pd_comppp_reen_itc IS NOT NULL
  GROUP BY CAST(codmes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
  UNION ALL
  SELECT 'v5' AS fuente, CAST(codmes AS VARCHAR) AS cm, 'X' AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(pd_comppp_reen_itc AS DOUBLE)) AS p
  FROM disc_riesgos.t_b39918_scr_stockpp_itc_reprocesov5
  WHERE CAST(codmes AS VARCHAR) IN ('202605', '202606', '202607', '202608', '202609', '202610')
    AND pd_comppp_reen_itc IS NOT NULL
  GROUP BY CAST(codmes AS VARCHAR), CAST(key_value AS VARCHAR)
  UNION ALL
  SELECT 'scr 2023_202610' AS fuente, CAST(cod_mes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(prob_modelo AS DOUBLE)) AS p
  FROM disc_model_owner.scr_stk_ree_pp_cal_2023_202610
  WHERE CAST(cod_mes AS VARCHAR) IN ('202605', '202606', '202607', '202608', '202609', '202610')
    AND prob_modelo IS NOT NULL
  GROUP BY CAST(cod_mes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
  UNION ALL
  SELECT 'scr 202611_v2' AS fuente, CAST(cod_mes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(prob_modelo AS DOUBLE)) AS p
  FROM disc_model_owner.scr_stk_ree_pp_cal_202611_v2
  WHERE CAST(cod_mes AS VARCHAR) IN ('202605', '202606', '202607', '202608', '202609', '202610')
    AND prob_modelo IS NOT NULL
  GROUP BY CAST(cod_mes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
),
f AS (
  SELECT fuente FROM (VALUES 'reen v4', 'stock v4', 'v5', 'scr 2023_202610', 'scr 202611_v2') AS t(fuente)
),
ax AS (
  SELECT f.fuente, a.cm, CASE WHEN f.fuente = 'v5' THEN 'X' ELSE a.td END AS td, a.kv, a.p FROM a CROSS JOIN f
),
x AS (
  SELECT ax.fuente, ax.cm, ax.p AS pa, r.p AS pr
  FROM ax
  LEFT JOIN r ON r.fuente = ax.fuente AND r.cm = ax.cm AND r.td = ax.td AND r.kv = ax.kv
)
SELECT fuente, cm AS cod_mes,
       COUNT(*) AS n_entregada, COUNT(pr) AS n_cruzan,
       SUM(CASE WHEN pr IS NOT NULL AND abs(pa - pr) < 1e-7 THEN 1 ELSE 0 END) AS n_iguales_7dec,
       ROUND(AVG(CASE WHEN pr IS NOT NULL THEN pa END), 6) AS media_entregada_en_cruce,
       ROUND(AVG(pr), 6) AS media_fuente,
       ROUND(MAX(abs(pa - pr)), 6) AS dif_max
FROM x
GROUP BY fuente, cm
ORDER BY 2, 1
