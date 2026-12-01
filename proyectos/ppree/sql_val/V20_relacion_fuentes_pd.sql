-- ============================================================================
-- V20. DE DONDE SALE LA PD DE LA CALIBRACION. READ-ONLY, un statement, agregado.
--   1 scr_stk_ree_pp_cal_2023_202610 (fuente del ajuste) contra reen v4, stock v4
--     y v5 con desfase -1, 0 y +1 en 202402, 202501 y 202509
--   2 la misma contra scr_stk_ree_pp_cal_202611_v2 en 202610 y 202611
--   v5 se cruza solo por key_value (cod_tip_doc no verificado en esa tabla)
-- ============================================================================
WITH s AS (
  SELECT CAST(cod_mes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(prob_modelo AS DOUBLE)) AS p
  FROM disc_model_owner.scr_stk_ree_pp_cal_2023_202610
  WHERE CAST(cod_mes AS VARCHAR) IN ('202402', '202501', '202509', '202610', '202611')
    AND prob_modelo IS NOT NULL
  GROUP BY CAST(cod_mes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
),
r AS (
  SELECT 'reen v4' AS fuente, CAST(codmes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(pd_comppp_reen_itc AS DOUBLE)) AS p
  FROM disc_riesgos.t_b39918_scr_stockpp_itc_reen_reprocesov4
  WHERE CAST(codmes AS VARCHAR) IN ('202401', '202402', '202403', '202412', '202501', '202502', '202508', '202509', '202510')
    AND pd_comppp_reen_itc IS NOT NULL
  GROUP BY CAST(codmes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
  UNION ALL
  SELECT 'stock v4' AS fuente, CAST(codmes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(pd_comppp_reen_itc AS DOUBLE)) AS p
  FROM disc_riesgos.t_b39918_scr_stockpp_itc_reprocesov4
  WHERE CAST(codmes AS VARCHAR) IN ('202401', '202402', '202403', '202412', '202501', '202502', '202508', '202509', '202510')
    AND pd_comppp_reen_itc IS NOT NULL
  GROUP BY CAST(codmes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
  UNION ALL
  SELECT 'v5' AS fuente, CAST(codmes AS VARCHAR) AS cm, 'X' AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(pd_comppp_reen_itc AS DOUBLE)) AS p
  FROM disc_riesgos.t_b39918_scr_stockpp_itc_reprocesov5
  WHERE CAST(codmes AS VARCHAR) IN ('202401', '202402', '202403', '202412', '202501', '202502', '202508', '202509', '202510')
    AND pd_comppp_reen_itc IS NOT NULL
  GROUP BY CAST(codmes AS VARCHAR), CAST(key_value AS VARCHAR)
  UNION ALL
  SELECT 'scr 202611_v2' AS fuente, CAST(cod_mes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(prob_modelo AS DOUBLE)) AS p
  FROM disc_model_owner.scr_stk_ree_pp_cal_202611_v2
  WHERE CAST(cod_mes AS VARCHAR) IN ('202610', '202611')
    AND prob_modelo IS NOT NULL
  GROUP BY CAST(cod_mes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
),
f AS (
  SELECT fuente FROM (VALUES 'reen v4', 'stock v4', 'v5', 'scr 202611_v2') AS t(fuente)
),
d AS (
  SELECT k FROM (VALUES -1, 0, 1) AS t(k)
),
sx AS (
  SELECT f.fuente, d.k, s.cm, CASE WHEN f.fuente = 'v5' THEN 'X' ELSE s.td END AS td, s.kv, s.p,
         DATE_FORMAT(DATE_ADD('month', d.k, DATE_PARSE(s.cm, '%Y%m')), '%Y%m') AS cm_obj
  FROM s CROSS JOIN d CROSS JOIN f
  WHERE (f.fuente <> 'scr 202611_v2' AND s.cm IN ('202402', '202501', '202509'))
     OR (f.fuente = 'scr 202611_v2' AND s.cm IN ('202610', '202611') AND d.k = 0)
),
x AS (
  SELECT sx.fuente, sx.cm, sx.k AS desfase, sx.p AS ps, r.p AS pr
  FROM sx
  LEFT JOIN r ON r.fuente = sx.fuente AND r.cm = sx.cm_obj AND r.td = sx.td AND r.kv = sx.kv
)
SELECT fuente, cm AS cod_mes_calib, desfase,
       COUNT(*) AS n_calib, COUNT(pr) AS n_cruzan,
       SUM(CASE WHEN pr IS NOT NULL AND abs(ps - pr) < 1e-7 THEN 1 ELSE 0 END) AS n_iguales_7dec,
       ROUND(AVG(CASE WHEN pr IS NOT NULL THEN ps END), 6) AS media_calib_en_cruce,
       ROUND(AVG(pr), 6) AS media_fuente,
       ROUND(AVG(pr) / NULLIF(AVG(CASE WHEN pr IS NOT NULL THEN ps END), 0), 4) AS cociente,
       ROUND(approx_percentile(abs(ps - pr), 0.5), 8) AS dif_mediana,
       ROUND(MAX(abs(ps - pr)), 6) AS dif_max
FROM x
GROUP BY fuente, cm, desfase
ORDER BY 1, 2, 3
