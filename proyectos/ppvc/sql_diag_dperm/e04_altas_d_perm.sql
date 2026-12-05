-- ============================================================================
-- e04. FILAS, ARCHIVOS Y RANGO DE MESES de d_perm_aws.altas_adm_pp_cdpp_cal
--   (mismo nombre que en disc_model_owner). TABLE_NOT_FOUND = no existe
--   con ese nombre en d_perm_aws. READ-ONLY.
-- ============================================================================
SELECT
  'd_perm_aws.altas_adm_pp_cdpp_cal' AS tabla,
  count(*) AS n,
  count(DISTINCT "$path") AS n_archivos,
  min(codmes) AS codmes_min,
  max(codmes) AS codmes_max
FROM d_perm_aws.altas_adm_pp_cdpp_cal
