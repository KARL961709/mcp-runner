-- ============================================================================
-- f04. SERIE MENSUAL del dirty, IBK con pd_raw, por codmes x sub_producto:
--   flg_clean actual (0 y 99) vs flg_clean nuevo (0). READ-ONLY.
--   Con la regla actual el dirty cae en los meses con menos de 6 meses
--   observados (INSUFICIENTE va antes que u24m/u6m). Con la nueva no debe
--   depender de la madurez del mes.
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
    d.CODMES AS codmes,
    d.sub_producto,
    d.flg_clean,
    t.flg_clean_nuevo
  FROM disc_model_owner.ds_adm_pp_cdpp_cal d
  LEFT JOIN t
    ON  t.codmes_v = d.CODMES
    AND t.tip_doc  = d.tip_doc
    AND t.id_value = d.key_value
  WHERE d.flg_ibk = 1
    AND d.flg_pd_raw = 1
)
SELECT
  sub_producto,
  codmes,
  count(*)                                                                   AS n,
  sum(CASE WHEN flg_clean = 0 THEN 1 ELSE 0 END)                             AS n_dirty_actual,
  sum(CASE WHEN flg_clean = 99 THEN 1 ELSE 0 END)                            AS n_99_actual,
  sum(CASE WHEN flg_clean_nuevo = 0 THEN 1 ELSE 0 END)                       AS n_dirty_nuevo,
  sum(CASE WHEN flg_clean_nuevo IS NULL THEN 1 ELSE 0 END)                   AS n_sin_tb1,
  round(100.0 * avg(CASE WHEN flg_clean = 0 THEN 1.0 ELSE 0.0 END), 3)       AS pct_dirty_actual,
  round(100.0 * avg(CASE WHEN flg_clean_nuevo = 0 THEN 1.0 ELSE 0.0 END), 3) AS pct_dirty_nuevo
FROM b
GROUP BY sub_producto, codmes
ORDER BY sub_producto, codmes
