-- ============================================================================
-- V18. LOS 698 CLIENTES DE CELDA DISTINTA EN 202611. READ-ONLY, agregado.
--   La tabla entregada t_agg_comppree_rsk_v2 trae 21,227 DEP y
--   disc_model_owner.scr_stk_ree_pp_cal_202611_v2 trae 21,925, sobre el mismo total
--   de 147,740. Mismo total no prueba misma poblacion: esto cruza por cliente y
--   arma la tabla 2x2 de celda, mas si la pd del score es la misma en las dos.
--   AUSENTE = el cliente esta en una tabla y no en la otra.
-- ============================================================================
WITH a AS (
  SELECT CAST(cod_tip_doc AS VARCHAR) AS td, CAST(key_value AS VARCHAR) AS kv,
         MAX(UPPER(TRIM(COALESCE(trf_tipo_ingreso, '')))) AS celda,
         AVG(CAST(prob_modelo AS DOUBLE)) AS p
  FROM d_perm_aws.t_agg_comppree_rsk_v2
  WHERE CAST(cod_mes AS VARCHAR) = '202611'
  GROUP BY CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
),
b AS (
  SELECT CAST(cod_tip_doc AS VARCHAR) AS td, CAST(key_value AS VARCHAR) AS kv,
         MAX(UPPER(TRIM(COALESCE(woe_trf_tipo_ingreso_dep, '')))) AS celda,
         AVG(CAST(prob_modelo AS DOUBLE)) AS p
  FROM disc_model_owner.scr_stk_ree_pp_cal_202611_v2
  WHERE CAST(cod_mes AS VARCHAR) = '202611'
  GROUP BY CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
),
j AS (
  SELECT COALESCE(a.celda, 'AUSENTE') AS celda_entregada,
         COALESCE(b.celda, 'AUSENTE') AS celda_v2,
         a.p AS pa, b.p AS pb
  FROM a FULL OUTER JOIN b ON a.td = b.td AND a.kv = b.kv
)
SELECT celda_entregada, celda_v2, COUNT(*) AS n,
       SUM(CASE WHEN pa IS NOT NULL AND pb IS NOT NULL AND abs(pa - pb) < 1e-12 THEN 1 ELSE 0 END) AS n_pd_identica,
       MAX(abs(pa - pb)) AS dif_max_pd
FROM j
GROUP BY celda_entregada, celda_v2
ORDER BY 1, 2
