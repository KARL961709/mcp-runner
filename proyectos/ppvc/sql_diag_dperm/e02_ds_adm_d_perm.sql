-- ============================================================================
-- e02. FILAS, ARCHIVOS Y RANGO DE MESES de d_perm_aws.ds_adm_pp_cdpp_cal
--   (mismo nombre que en disc_model_owner). TABLE_NOT_FOUND = no existe
--   con ese nombre en d_perm_aws. READ-ONLY.
-- ============================================================================
SELECT
  'd_perm_aws.ds_adm_pp_cdpp_cal' AS tabla,
  count(*) AS n,
  count(DISTINCT "$path") AS n_archivos,
  min(CODMES) AS codmes_min,
  max(CODMES) AS codmes_max
FROM d_perm_aws.ds_adm_pp_cdpp_cal
