-- ============================================================================
-- f05. CELDAS de calibracion (sub_producto x tipo_ingreso x nodo), IBK,
--   ventana del fit (pd_raw y target_12m maduro). READ-ONLY.
--   n y malos por celda para: clean del fit actual (flg_clean = 1), clean
--   de la implementacion actual (flg_clean <> 0, incluye el 99), clean
--   nuevo, dirty actual y dirty nuevo. Insumo para re-anclar los deltas.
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
    d.sub_producto,
    d.tipo_ingreso,
    d.nodo,
    CAST(d.pd_raw AS DOUBLE)       AS pd_raw,
    d.flg_clean,
    CAST(d.target_12m AS INTEGER)  AS y,
    t.flg_clean_nuevo
  FROM disc_model_owner.ds_adm_pp_cdpp_cal d
  LEFT JOIN t
    ON  t.codmes_v = d.CODMES
    AND t.tip_doc  = d.tip_doc
    AND t.id_value = d.key_value
  WHERE d.flg_ibk = 1
    AND d.flg_pd_raw = 1
    AND d.target_12m IS NOT NULL
)
SELECT
  sub_producto,
  tipo_ingreso,
  nodo,
  sum(CASE WHEN flg_clean = 1 THEN 1 ELSE 0 END)                AS n_clean_fit,
  sum(CASE WHEN flg_clean = 1 THEN y ELSE 0 END)                AS malos_clean_fit,
  sum(CASE WHEN flg_clean <> 0 THEN 1 ELSE 0 END)               AS n_clean_impl,
  sum(CASE WHEN flg_clean <> 0 THEN y ELSE 0 END)               AS malos_clean_impl,
  sum(CASE WHEN flg_clean_nuevo = 1 THEN 1 ELSE 0 END)          AS n_clean_nuevo,
  sum(CASE WHEN flg_clean_nuevo = 1 THEN y ELSE 0 END)          AS malos_clean_nuevo,
  sum(CASE WHEN flg_clean = 0 THEN 1 ELSE 0 END)                AS n_dirty_actual,
  sum(CASE WHEN flg_clean = 0 THEN y ELSE 0 END)                AS malos_dirty_actual,
  sum(CASE WHEN flg_clean_nuevo = 0 THEN 1 ELSE 0 END)          AS n_dirty_nuevo,
  sum(CASE WHEN flg_clean_nuevo = 0 THEN y ELSE 0 END)          AS malos_dirty_nuevo,
  round(avg(CASE WHEN flg_clean = 1 THEN pd_raw END), 6)        AS pd_raw_clean_fit,
  round(avg(CASE WHEN flg_clean_nuevo = 1 THEN pd_raw END), 6)  AS pd_raw_clean_nuevo
FROM b
GROUP BY sub_producto, tipo_ingreso, nodo
ORDER BY sub_producto, tipo_ingreso, nodo
