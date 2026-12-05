-- ============================================================================
-- d06. FILAS, ARCHIVOS Y RANGO DE MESES de disc_model_owner.enr_origenpp_nodos_vc
--   nodos que cruza el 03 del Recibido. READ-ONLY.
-- ============================================================================
SELECT
  'enr_origenpp_nodos_vc'                 AS tabla,
  count(*)                  AS n,
  count(DISTINCT "$path")   AS n_archivos,
  min(codmes)                 AS codmes_min,
  max(codmes)                 AS codmes_max
FROM disc_model_owner.enr_origenpp_nodos_vc
