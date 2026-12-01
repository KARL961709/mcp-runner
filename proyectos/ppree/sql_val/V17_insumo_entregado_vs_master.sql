-- ============================================================================
-- V17. EL INSUMO ENTREGADO ES EL MASTER DE CALIBRACION? READ-ONLY, agregado.
--   d_perm_aws.ds_stk_ree_pp_cal_v2 es el stock completo con sus flags. Con la regla
--   de perimetro del export del master,
--     (codmes 201901-202312 Y flg_scope_ree = 1) O (codmes >= 202401 Y flg_ree_v4 = 1),
--   y el mismo corte 202609, debe reproducir por ano y flg_clean los conteos y las
--   sumas de pd_raw y del target del master local (130,372 filas). Si coinciden, la
--   tabla entregada es exactamente el insumo sobre el que se calibro.
-- ============================================================================
WITH b AS (
  SELECT SUBSTR(CAST(codmes_mrm AS VARCHAR), 1, 4) AS anio,
         CAST(flg_clean AS INTEGER) AS flg_clean,
         CAST(pd_raw AS DOUBLE) AS pd_raw,
         CAST(target_12m_60 AS INTEGER) AS y
  FROM d_perm_aws.ds_stk_ree_pp_cal_v2
  WHERE CAST(codmes_mrm AS VARCHAR) <= '202609'
    AND ((CAST(codmes_mrm AS VARCHAR) BETWEEN '201901' AND '202312' AND flg_scope_ree = 1)
      OR (CAST(codmes_mrm AS VARCHAR) >= '202401' AND flg_ree_v4 = 1))
)
SELECT anio, flg_clean, COUNT(*) AS n, COUNT(pd_raw) AS n_pd, ROUND(SUM(pd_raw), 6) AS sum_pd,
       COUNT(y) AS n_y, SUM(y) AS sum_y
FROM b
GROUP BY anio, flg_clean
UNION ALL
SELECT 'TOTAL', CAST(NULL AS INTEGER), COUNT(*), COUNT(pd_raw), ROUND(SUM(pd_raw), 6), COUNT(y), SUM(y)
FROM b
ORDER BY 1, 2
