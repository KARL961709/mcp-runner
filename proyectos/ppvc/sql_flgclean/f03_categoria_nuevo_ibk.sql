-- ============================================================================
-- f03. CATEGORIA dsc_flg_malo_12m x flg_clean actual x flg_clean nuevo, IBK
--   (PP_FACIL + PP_CD), ventanas 2_fit y 3_reciente. READ-ONLY.
--   Muestra que categorias cambian de lado con la regla nueva (las que
--   miran adelante y tapaban filtros del historial, GH y SALDO_PP).
--   ventana: 2_fit pd_raw y target_12m maduro | 3_reciente pd_raw sin madurar
-- ============================================================================
WITH t AS (
  SELECT
    CAST(codmes AS VARCHAR) AS codmes_v,
    tip_doc,
    id_value,
    dsc_flg_malo_12m,
    CASE
      WHEN COALESCE(edad, -99999) < 21 OR COALESCE(edad, -99999) > 75
        OR COALESCE(dm_pp_0m, -99999)          > 0
        OR COALESCE(flg_cast_0m, -99999)       = 1
        OR COALESCE(flg_sld_ree_0m, -99999)    = 1
        OR COALESCE(flg_sld_ref_0m, -99999)    = 1
        OR COALESCE(flg_sld_jud_0m, -99999)    = 1
        OR COALESCE(flg_mayor_cpp_u1m, -99999) = 1
        OR COALESCE(flg_banc_u12m, -99999)     = 0
        OR COALESCE(flg_sld_jud_u24m, -99999)  = 1
        OR COALESCE(flg_cast_u24m, -99999)     = 1
        OR COALESCE(flg_sld_ref_u6m, -99999)   = 1
        OR COALESCE(flg_sld_ree_u6m, -99999)   = 1
      THEN 0 ELSE 1
    END AS flg_clean_nuevo
  FROM disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc_TB1
  WHERE tip_doc = '1'
    AND duplicado = 1
),
b AS (
  SELECT
    d.flg_clean,
    d.target_12m,
    t.dsc_flg_malo_12m,
    t.flg_clean_nuevo,
    CASE
      WHEN d.target_12m IS NOT NULL THEN '2_fit'
      ELSE '3_reciente'
    END AS ventana
  FROM disc_model_owner.ds_adm_pp_cdpp_cal d
  LEFT JOIN t
    ON  t.codmes_v = d.CODMES
    AND t.tip_doc  = d.tip_doc
    AND t.id_value = d.key_value
  WHERE d.flg_ibk = 1
    AND d.flg_pd_raw = 1
)
SELECT
  ventana,
  flg_clean                                            AS flg_clean_actual,
  dsc_flg_malo_12m,
  flg_clean_nuevo,
  count(*)                                             AS n,
  count(target_12m)                                    AS n_maduro,
  sum(CAST(target_12m AS INTEGER))                     AS n_malos,
  round(100.0 * avg(CAST(target_12m AS DOUBLE)), 4)    AS rd12
FROM b
GROUP BY ventana, flg_clean, dsc_flg_malo_12m, flg_clean_nuevo
ORDER BY ventana, flg_clean, dsc_flg_malo_12m, flg_clean_nuevo
