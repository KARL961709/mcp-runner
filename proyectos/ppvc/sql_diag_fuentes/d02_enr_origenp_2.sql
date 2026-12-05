-- ============================================================================
-- d02. FILAS, ARCHIVOS Y RANGO DE MESES de disc_model_owner.enr_origenp_2
--   origen del ds_adm (03 del Recibido, + nodos). READ-ONLY.
-- ============================================================================
SELECT
  'enr_origenp_2'                 AS tabla,
  count(*)                  AS n,
  count(DISTINCT "$path")   AS n_archivos,
  min(codmes)                 AS codmes_min,
  max(codmes)                 AS codmes_max
FROM disc_model_owner.enr_origenp_2
