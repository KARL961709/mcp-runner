-- ============================================================================
-- h09. COBERTURA de TBL_RCC_PER_ALLSF_MDL a m-2 para las altas IBK, por
--   sub_producto x codmes. READ-ONLY. Mismo cruce que h01 (codmes = m-2,
--   key_value, tip_doc con TRIM). n_con_allsf_m02 = altas con fila en ALLSF.
-- ============================================================================
WITH
pob AS (
  SELECT
    CAST(a.codmes AS INTEGER) AS codmes,
    a.sub_producto,
    a.tip_doc,
    a.key_value,
    CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR), '%Y%m') - INTERVAL '2' MONTH, '%Y%m') AS INTEGER) AS m02
  FROM d_perm_aws.altas_adm_pp_cdpp_cal a
  WHERE a.flg_ibk = 1
    AND a.flg_pd_raw = 1
),
al AS (
  SELECT
    CAST(l.codmes AS INTEGER) AS lmes,
    l.key_value,
    TRIM(l.tip_doc) AS td,
    MAX(CASE WHEN l.pct_clasif_def_m01 > 0 OR l.pct_clasif_dud_m01 > 0 OR l.pct_clasif_per_m01 > 0 THEN 1 ELSE 0 END) AS cpp
  FROM e_perm_aws.TBL_RCC_PER_ALLSF_MDL l
  WHERE l.key_value IN (SELECT key_value FROM pob)
    AND CAST(l.codmes AS INTEGER) BETWEEN (SELECT min(m02) FROM pob) AND (SELECT max(m02) FROM pob)
  GROUP BY CAST(l.codmes AS INTEGER), l.key_value, TRIM(l.tip_doc)
)
SELECT
  p.sub_producto,
  p.codmes,
  count(*)                 AS n,
  count(al.lmes)           AS n_con_allsf_m02,
  sum(COALESCE(al.cpp, 0)) AS n_cpp
FROM pob p
LEFT JOIN al
  ON  al.lmes = p.m02
  AND al.key_value = p.key_value
  AND al.td = p.tip_doc
GROUP BY p.sub_producto, p.codmes
ORDER BY p.sub_producto, p.codmes
