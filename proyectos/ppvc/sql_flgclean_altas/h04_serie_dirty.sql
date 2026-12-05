-- ============================================================================
-- h04. SERIE MENSUAL del dirty, IBK, por sub_producto x codmes: flg_clean
--   actual (0 y 99) vs flg_clean nuevo (0). READ-ONLY.
--   El dirty actual cae en los meses con menos de 6 meses observados. El
--   nuevo no debe depender de la madurez del mes.
-- ============================================================================
SELECT
  sub_producto,
  codmes,
  count(*)                                                                   AS n,
  sum(CASE WHEN flg_clean = 0 THEN 1 ELSE 0 END)                             AS n_dirty_actual,
  sum(CASE WHEN flg_clean = 99 THEN 1 ELSE 0 END)                            AS n_99_actual,
  sum(CASE WHEN flg_clean_nuevo = 0 THEN 1 ELSE 0 END)                       AS n_dirty_nuevo,
  round(100.0 * avg(CASE WHEN flg_clean = 0 THEN 1.0 ELSE 0.0 END), 3)       AS pct_dirty_actual,
  round(100.0 * avg(CASE WHEN flg_clean_nuevo = 0 THEN 1.0 ELSE 0.0 END), 3) AS pct_dirty_nuevo
FROM disc_model_owner.enr_ppvc_flghist_nuevo
GROUP BY sub_producto, codmes
ORDER BY sub_producto, codmes
