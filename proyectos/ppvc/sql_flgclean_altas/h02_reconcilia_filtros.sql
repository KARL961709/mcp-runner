-- ============================================================================
-- h02. RECONCILIACION y FILTROS por ventana x flg_clean actual. READ-ONLY.
--   n = n_llaves (grano). Fidelidad del recalculo: en flg_clean_actual = 0
--   n_dirty_nuevo debe ser casi n (solo escapa OTROS, target_pp nulo).
--   f_* = filas con cada filtro del historial prendido (se solapan).
--   ventana: 2_fit target_12m maduro | 3_reciente sin madurar
-- ============================================================================
SELECT
  CASE WHEN target_12m IS NOT NULL THEN '2_fit' ELSE '3_reciente' END AS ventana,
  flg_clean                                                          AS flg_clean_actual,
  count(*)                                                           AS n,
  count(DISTINCT concat(CAST(codmes AS VARCHAR), '|', key_value))    AS n_llaves,
  sum(CASE WHEN flg_clean_nuevo = 0 THEN 1 ELSE 0 END)               AS n_dirty_nuevo,
  sum(flg_sin_sbs)                                                   AS n_sin_sbs,
  sum(CASE WHEN edad IS NULL THEN 1 ELSE 0 END)                      AS n_edad_nula,
  sum(CASE WHEN n_nac > 1 THEN 1 ELSE 0 END)                         AS n_reniec_multiple,
  sum(CASE WHEN dm_pp_0m IS NULL THEN 1 ELSE 0 END)                  AS n_dm0_nulo,
  sum(CASE WHEN COALESCE(edad, -99999) < 21 OR COALESCE(edad, -99999) > 75 THEN 1 ELSE 0 END) AS f_edad,
  sum(CASE WHEN COALESCE(dm_pp_0m, -99999) > 0 THEN 1 ELSE 0 END)    AS f_atraso_0m,
  sum(flg_cast_0m)                                                   AS f_cast_0m,
  sum(flg_sld_ree_0m)                                                AS f_ree_0m,
  sum(flg_sld_ref_0m)                                                AS f_ref_0m,
  sum(flg_sld_jud_0m)                                                AS f_jud_0m,
  sum(flg_mayor_cpp_u1m)                                             AS f_cpp_u1m,
  sum(CASE WHEN flg_banc_u12m = 0 THEN 1 ELSE 0 END)                 AS f_no_banc_u12m,
  sum(flg_sld_jud_u24m)                                              AS f_jud_u24m,
  sum(flg_cast_u24m)                                                 AS f_cast_u24m,
  sum(flg_sld_ref_u6m)                                               AS f_ref_u6m,
  sum(flg_sld_ree_u6m)                                               AS f_ree_u6m
FROM disc_model_owner.enr_ppvc_flghist_nuevo
GROUP BY CASE WHEN target_12m IS NOT NULL THEN '2_fit' ELSE '3_reciente' END, flg_clean
ORDER BY 1, 2
