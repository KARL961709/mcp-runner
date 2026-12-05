-- ============================================================================
-- f02. MATRIZ flg_clean actual {1,0,99} x flg_clean nuevo {1,0} por grupo
--   (PP_FACIL / PP_CD de IBK, SSFF = resto de entidades) x ventana. READ-ONLY.
--   Regla nueva (binaria, para MLOps): 0 si cumple CUALQUIER filtro del
--   historial (edad, atraso/castigo/ree/ref/jud de origen, CPP u1m,
--   bancarizado u12m, jud/cast u24m, ref/ree u6m), 1 en todo lo demas.
--   flg_clean_nuevo nulo = sin fila en TB1 (ver f01).
--   ventana: 1_pre sin pd_raw | 2_fit pd_raw y target_12m maduro | 3_reciente
-- ============================================================================
WITH t AS (
  SELECT
    CAST(codmes AS VARCHAR) AS codmes_v,
    tip_doc,
    id_value,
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
    CASE WHEN d.flg_ibk = 1 THEN d.sub_producto ELSE 'SSFF' END AS grupo,
    d.pd_raw,
    d.flg_clean,
    d.target_12m,
    t.flg_clean_nuevo,
    CASE
      WHEN d.flg_pd_raw = 0 THEN '1_pre'
      WHEN d.target_12m IS NOT NULL THEN '2_fit'
      ELSE '3_reciente'
    END AS ventana
  FROM disc_model_owner.ds_adm_pp_cdpp_cal d
  LEFT JOIN t
    ON  t.codmes_v = d.CODMES
    AND t.tip_doc  = d.tip_doc
    AND t.id_value = d.key_value
)
SELECT
  grupo,
  ventana,
  flg_clean                                            AS flg_clean_actual,
  flg_clean_nuevo,
  count(*)                                             AS n,
  count(target_12m)                                    AS n_maduro,
  sum(CAST(target_12m AS INTEGER))                     AS n_malos,
  round(100.0 * avg(CAST(target_12m AS DOUBLE)), 4)    AS rd12,
  round(avg(CAST(pd_raw AS DOUBLE)), 6)                AS pd_raw_media
FROM b
GROUP BY grupo, ventana, flg_clean, flg_clean_nuevo
ORDER BY grupo, ventana, flg_clean, flg_clean_nuevo
