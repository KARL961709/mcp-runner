-- ============================================================================
-- h06. CAMBIOS de clase por sub_producto x codmes, IBK. READ-ONLY.
--   n_0a1 = dirty actual que la regla nueva deja clean (debe ser 0 en todo mes).
--   n_1a0 / n_99a0 = clean / 99 actual que pasan a dirty.
--   c_* = de esos cambios, filas con cada filtro prendido (se solapan).
--   c_un_filtro = cambios con un solo filtro prendido.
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
  count(*)                                                                    AS n,
  sum(CASE WHEN flg_clean = 0 THEN 1 ELSE 0 END)                              AS n_dirty_actual,
  sum(CASE WHEN flg_clean = 0 AND flg_clean_nuevo = 1 THEN 1 ELSE 0 END)      AS n_0a1,
  sum(CASE WHEN flg_clean = 1 AND flg_clean_nuevo = 0 THEN 1 ELSE 0 END)      AS n_1a0,
  sum(CASE WHEN flg_clean = 99 AND flg_clean_nuevo = 0 THEN 1 ELSE 0 END)     AS n_99a0,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 AND f_edad + f_atraso_0m + f_cast_0m + f_ree_0m + f_ref_0m + f_jud_0m + f_cpp_u1m + f_no_banc_u12m + f_jud_u24m + f_cast_u24m + f_ref_u6m + f_ree_u6m = 1 THEN 1 ELSE 0 END) AS c_un_filtro,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_edad ELSE 0 END) AS c_edad,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_atraso_0m ELSE 0 END) AS c_atraso_0m,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_cast_0m ELSE 0 END) AS c_cast_0m,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_ree_0m ELSE 0 END) AS c_ree_0m,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_ref_0m ELSE 0 END) AS c_ref_0m,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_jud_0m ELSE 0 END) AS c_jud_0m,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_cpp_u1m ELSE 0 END) AS c_cpp_u1m,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_no_banc_u12m ELSE 0 END) AS c_no_banc_u12m,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_jud_u24m ELSE 0 END) AS c_jud_u24m,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_cast_u24m ELSE 0 END) AS c_cast_u24m,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_ref_u6m ELSE 0 END) AS c_ref_u6m,
  sum(CASE WHEN flg_clean <> 0 AND flg_clean_nuevo = 0 THEN f_ree_u6m ELSE 0 END) AS c_ree_u6m
FROM b
GROUP BY sub_producto, codmes
ORDER BY sub_producto, codmes
