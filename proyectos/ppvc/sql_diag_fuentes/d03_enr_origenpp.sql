-- ============================================================================
-- d03. FILAS, ARCHIVOS Y RANGO DE MESES de disc_model_owner.enr_origenpp
--   origen del enr_origenp_2 (01 del Recibido). READ-ONLY.
-- ============================================================================
SELECT
  'enr_origenpp'                 AS tabla,
  count(*)                  AS n,
  count(DISTINCT "$path")   AS n_archivos,
  min(codmes)                 AS codmes_min,
  max(codmes)                 AS codmes_max
FROM disc_model_owner.enr_origenpp
