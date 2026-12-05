-- ============================================================================
-- h03. MATRIZ flg_clean actual {1,0,99} x flg_clean nuevo {1,0}, IBK, por
--   sub_producto x ventana. n, malos, RD y pd_raw media. READ-ONLY.
--   ventana: 2_fit target_12m maduro | 3_reciente sin madurar
-- ============================================================================
SELECT
  sub_producto,
  CASE WHEN target_12m IS NOT NULL THEN '2_fit' ELSE '3_reciente' END AS ventana,
  flg_clean                                            AS flg_clean_actual,
  flg_clean_nuevo,
  count(*)                                             AS n,
  count(target_12m)                                    AS n_maduro,
  sum(CAST(target_12m AS INTEGER))                     AS n_malos,
  round(100.0 * avg(CAST(target_12m AS DOUBLE)), 4)    AS rd12,
  round(avg(CAST(pd_raw AS DOUBLE)), 6)                AS pd_raw_media
FROM disc_model_owner.enr_ppvc_flghist_nuevo
GROUP BY sub_producto, CASE WHEN target_12m IS NOT NULL THEN '2_fit' ELSE '3_reciente' END, flg_clean, flg_clean_nuevo
ORDER BY 1, 2, 3, 4
