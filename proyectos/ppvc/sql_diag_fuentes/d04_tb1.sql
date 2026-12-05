-- ============================================================================
-- d04. FILAS, ARCHIVOS Y RANGO DE MESES de disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc_TB1
--   origen del enr_origenpp (01 del Recibido). READ-ONLY.
-- ============================================================================
SELECT
  'ENR_TB_ORIG_PP_RET_g6_vc_TB1'                 AS tabla,
  count(*)                  AS n,
  count(DISTINCT "$path")   AS n_archivos,
  min(codmes)                 AS codmes_min,
  max(codmes)                 AS codmes_max
FROM disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc_TB1
