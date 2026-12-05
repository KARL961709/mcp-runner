-- ============================================================================
-- h05. CELDAS de calibracion (sub_producto x tipo_ingreso x nodo), IBK,
--   ventana del fit (target_12m maduro). READ-ONLY.
--   n y malos por celda: clean del fit actual (flg_clean = 1), clean de la
--   implementacion actual (flg_clean <> 0, incluye el 99), clean nuevo,
--   dirty actual y dirty nuevo. Insumo para re-anclar los deltas.
-- ============================================================================
SELECT
  sub_producto,
  tipo_ingreso,
  nodo,
  sum(CASE WHEN flg_clean = 1 THEN 1 ELSE 0 END)                                AS n_clean_fit,
  sum(CASE WHEN flg_clean = 1 THEN CAST(target_12m AS INTEGER) ELSE 0 END)      AS malos_clean_fit,
  sum(CASE WHEN flg_clean <> 0 THEN 1 ELSE 0 END)                               AS n_clean_impl,
  sum(CASE WHEN flg_clean <> 0 THEN CAST(target_12m AS INTEGER) ELSE 0 END)     AS malos_clean_impl,
  sum(CASE WHEN flg_clean_nuevo = 1 THEN 1 ELSE 0 END)                          AS n_clean_nuevo,
  sum(CASE WHEN flg_clean_nuevo = 1 THEN CAST(target_12m AS INTEGER) ELSE 0 END) AS malos_clean_nuevo,
  sum(CASE WHEN flg_clean = 0 THEN 1 ELSE 0 END)                                AS n_dirty_actual,
  sum(CASE WHEN flg_clean = 0 THEN CAST(target_12m AS INTEGER) ELSE 0 END)      AS malos_dirty_actual,
  sum(CASE WHEN flg_clean_nuevo = 0 THEN 1 ELSE 0 END)                          AS n_dirty_nuevo,
  sum(CASE WHEN flg_clean_nuevo = 0 THEN CAST(target_12m AS INTEGER) ELSE 0 END) AS malos_dirty_nuevo,
  round(avg(CASE WHEN flg_clean = 1 THEN CAST(pd_raw AS DOUBLE) END), 6)        AS pd_raw_clean_fit,
  round(avg(CASE WHEN flg_clean_nuevo = 1 THEN CAST(pd_raw AS DOUBLE) END), 6)  AS pd_raw_clean_nuevo
FROM disc_model_owner.enr_ppvc_flghist_nuevo
WHERE target_12m IS NOT NULL
GROUP BY sub_producto, tipo_ingreso, nodo
ORDER BY sub_producto, tipo_ingreso, nodo
