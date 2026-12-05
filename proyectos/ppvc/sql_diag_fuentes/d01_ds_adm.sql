-- ============================================================================
-- d01. FILAS, ARCHIVOS Y RANGO DE MESES de disc_model_owner.ds_adm_pp_cdpp_cal
--   insumo del fit (03 del Recibido). READ-ONLY.
-- ============================================================================
SELECT
  'ds_adm_pp_cdpp_cal'                 AS tabla,
  count(*)                  AS n,
  count(DISTINCT "$path")   AS n_archivos,
  min(CODMES)                 AS codmes_min,
  max(CODMES)                 AS codmes_max
FROM disc_model_owner.ds_adm_pp_cdpp_cal
