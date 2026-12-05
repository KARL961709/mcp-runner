-- ============================================================================
-- f01. RECONCILIACION ds_adm_pp_cdpp_cal vs ENR_TB_ORIG_PP_RET_g6_vc_TB1
--   (tip_doc '1', duplicado 1), por ventana x flg_ibk. READ-ONLY.
--   Debe salir: n = n_llaves (cruce 1 a 1), n_sin_tb1 = 0 y n_flg_distinto = 0
--   (flg_clean del ds = el que da el CASE de dsc_flg_malo_12m de TB1).
--   Nulos de los campos de la regla nueva (edad nula cae en dirty).
--   ventana: 1_pre sin pd_raw | 2_fit pd_raw y target_12m maduro | 3_reciente
-- ============================================================================
WITH t AS (
  SELECT
    CAST(codmes AS VARCHAR) AS codmes_v,
    tip_doc,
    id_value,
    edad,
    dm_pp_0m,
    flg_banc_u12m,
    flg_mayor_cpp_u1m,
    CASE
      WHEN dsc_flg_malo_12m IN ('BUENO', 'MALO', 'INDETERMINADO', 'INSUFICIENTE',
                                'REENGANCHE', 'REPRO_INFERIDO', 'CONTINUO') THEN 1
      WHEN dsc_flg_malo_12m IN ('GARANTIA_HIPOTECARIA', 'SALDO_PP') THEN 99
      ELSE 0
    END AS flg_clean_tb1
  FROM disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc_TB1
  WHERE tip_doc = '1'
    AND duplicado = 1
),
b AS (
  SELECT
    d.CODMES AS codmes,
    d.key_value,
    d.flg_ibk,
    d.flg_clean,
    t.id_value AS id_tb1,
    t.flg_clean_tb1,
    t.edad,
    t.dm_pp_0m,
    t.flg_banc_u12m,
    t.flg_mayor_cpp_u1m,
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
  ventana,
  flg_ibk,
  count(*)                                                                         AS n,
  count(DISTINCT concat(codmes, '|', key_value))                                   AS n_llaves,
  sum(CASE WHEN id_tb1 IS NULL THEN 1 ELSE 0 END)                                  AS n_sin_tb1,
  sum(CASE WHEN id_tb1 IS NOT NULL AND flg_clean_tb1 <> flg_clean THEN 1 ELSE 0 END) AS n_flg_distinto,
  sum(CASE WHEN id_tb1 IS NOT NULL AND edad IS NULL THEN 1 ELSE 0 END)              AS n_edad_nula,
  sum(CASE WHEN id_tb1 IS NOT NULL AND dm_pp_0m IS NULL THEN 1 ELSE 0 END)          AS n_dm0_nulo,
  sum(CASE WHEN id_tb1 IS NOT NULL AND flg_banc_u12m IS NULL THEN 1 ELSE 0 END)     AS n_banc_nulo,
  sum(CASE WHEN id_tb1 IS NOT NULL AND flg_mayor_cpp_u1m IS NULL THEN 1 ELSE 0 END) AS n_cpp_nulo
FROM b
GROUP BY ventana, flg_ibk
ORDER BY ventana, flg_ibk
