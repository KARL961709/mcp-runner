-- ============================================================================
-- d05. FILAS, ARCHIVOS Y RANGO DE MESES de disc_model_owner.ENR_altas_origen_pp_8_retx
--   origen de TB1 (01 del Recibido). READ-ONLY.
-- ============================================================================
SELECT
  'ENR_altas_origen_pp_8_retx'                 AS tabla,
  count(*)                  AS n,
  count(DISTINCT "$path")   AS n_archivos,
  min(codmes)                 AS codmes_min,
  max(codmes)                 AS codmes_max
FROM disc_model_owner.ENR_altas_origen_pp_8_retx
