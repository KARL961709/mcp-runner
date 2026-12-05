-- ============================================================================
-- h07. SENAL de cada filtro por sub_producto x codmes sobre TODAS las altas,
--   IBK. READ-ONLY. a_* = filas con el filtro prendido (se solapan).
--   n_incoherente = flg_clean_nuevo distinto de la suma de filtros (debe ser 0).
--   n_sin_sbs, n_edad_nula, n_dm0_nulo = cobertura de fuentes por mes.
-- ============================================================================
WITH b AS (
  SELECT
    sub_producto,
    codmes,
    flg_clean,
    flg_clean_nuevo,
    flg_sin_sbs,
    edad,
    dm_pp_0m,
    CASE WHEN COALESCE(edad, -99999) < 21 OR COALESCE(edad, -99999) > 75 THEN 1 ELSE 0 END AS f_edad,
    CASE WHEN COALESCE(dm_pp_0m, -99999) > 0 THEN 1 ELSE 0 END AS f_atraso_0m,
    flg_cast_0m AS f_cast_0m,
    flg_sld_ree_0m AS f_ree_0m,
    flg_sld_ref_0m AS f_ref_0m,
    flg_sld_jud_0m AS f_jud_0m,
    flg_mayor_cpp_u1m AS f_cpp_u1m,
    CASE WHEN flg_banc_u12m = 0 THEN 1 ELSE 0 END AS f_no_banc_u12m,
    flg_sld_jud_u24m AS f_jud_u24m,
    flg_cast_u24m AS f_cast_u24m,
    flg_sld_ref_u6m AS f_ref_u6m,
    flg_sld_ree_u6m AS f_ree_u6m
  FROM disc_model_owner.enr_ppvc_flghist_nuevo
)
SELECT
  sub_producto,
  codmes,
  count(*)                                                AS n,
  sum(flg_sin_sbs)                                        AS n_sin_sbs,
  sum(CASE WHEN edad IS NULL THEN 1 ELSE 0 END)           AS n_edad_nula,
  sum(CASE WHEN dm_pp_0m IS NULL THEN 1 ELSE 0 END)       AS n_dm0_nulo,
  sum(CASE WHEN (f_edad + f_atraso_0m + f_cast_0m + f_ree_0m + f_ref_0m + f_jud_0m + f_cpp_u1m + f_no_banc_u12m + f_jud_u24m + f_cast_u24m + f_ref_u6m + f_ree_u6m > 0 AND flg_clean_nuevo = 1)
             OR (f_edad + f_atraso_0m + f_cast_0m + f_ree_0m + f_ref_0m + f_jud_0m + f_cpp_u1m + f_no_banc_u12m + f_jud_u24m + f_cast_u24m + f_ref_u6m + f_ree_u6m = 0 AND flg_clean_nuevo = 0) THEN 1 ELSE 0 END) AS n_incoherente,
  sum(f_edad) AS a_edad,
  sum(f_atraso_0m) AS a_atraso_0m,
  sum(f_cast_0m) AS a_cast_0m,
  sum(f_ree_0m) AS a_ree_0m,
  sum(f_ref_0m) AS a_ref_0m,
  sum(f_jud_0m) AS a_jud_0m,
  sum(f_cpp_u1m) AS a_cpp_u1m,
  sum(f_no_banc_u12m) AS a_no_banc_u12m,
  sum(f_jud_u24m) AS a_jud_u24m,
  sum(f_cast_u24m) AS a_cast_u24m,
  sum(f_ref_u6m) AS a_ref_u6m,
  sum(f_ree_u6m) AS a_ree_u6m
FROM b
GROUP BY sub_producto, codmes
ORDER BY sub_producto, codmes
