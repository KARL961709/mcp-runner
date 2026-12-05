-- ============================================================================
-- e03. FILAS, ARCHIVOS Y RANGO DE MESES de d_perm_aws.ENR_TB_ORIG_PP_RET_g6_vc_TB1
--   (mismo nombre que en disc_model_owner). TABLE_NOT_FOUND = no existe
--   con ese nombre en d_perm_aws. READ-ONLY.
-- ============================================================================
SELECT
  'd_perm_aws.ENR_TB_ORIG_PP_RET_g6_vc_TB1' AS tabla,
  count(*) AS n,
  count(DISTINCT "$path") AS n_archivos,
  min(codmes) AS codmes_min,
  max(codmes) AS codmes_max
FROM d_perm_aws.ENR_TB_ORIG_PP_RET_g6_vc_TB1
