-- ============================================================================
-- d07. FILAS, ARCHIVOS Y RANGO DE MESES de disc_model_owner.altas_adm_pp_cdpp_cal
--   tabla DESPLEGADA (CTAS de sql_altas sobre el ds_adm). READ-ONLY.
-- ============================================================================
SELECT
  'altas_adm_pp_cdpp_cal'                 AS tabla,
  count(*)                  AS n,
  count(DISTINCT "$path")   AS n_archivos,
  min(codmes)                 AS codmes_min,
  max(codmes)                 AS codmes_max
FROM disc_model_owner.altas_adm_pp_cdpp_cal
