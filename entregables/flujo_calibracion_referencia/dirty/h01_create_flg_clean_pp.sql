-- ============================================================================
-- h01. CREATE disc_model_owner.enr_ppvc_flghist_nuevo: altas PP IBK con pd_raw de
--   d_perm_aws.altas_adm_pp_cdpp_cal + las 12 banderas del historial
--   recalculadas desde las fuentes con la logica del Recibido 01:
--   sbs_value (3.3), atraso PP origen misma entidad (5-6), cast/ref/ree/jud/
--   bancarizado por sbs_value (7), edad RENIEC (8), CPP u1m (11). Rezago m-2.
--   + flg_clean_nuevo binario. Grano = fila de altas. Sin MSCK: CTAS simple.
-- ============================================================================
CREATE TABLE disc_model_owner.enr_ppvc_flghist_nuevo
WITH (format = 'PARQUET', write_compression = 'SNAPPY') AS
WITH
pob AS (
  SELECT
    CAST(a.codmes AS INTEGER) AS codmes,
    a.tip_doc,
    a.key_value,
    a.cod_instit_financiera,
    a.sub_producto,
    a.tipo_ingreso,
    a.nodo,
    a.flg_clean,
    a.target_12m,
    a.pd_raw,
    CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR), '%Y%m') - INTERVAL '2' MONTH, '%Y%m') AS INTEGER) AS m02,
    CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR), '%Y%m') - INTERVAL '7' MONTH, '%Y%m') AS INTEGER) AS m07,
    CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR), '%Y%m') - INTERVAL '13' MONTH, '%Y%m') AS INTEGER) AS m13,
    CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR), '%Y%m') - INTERVAL '25' MONTH, '%Y%m') AS INTEGER) AS m25
  FROM d_perm_aws.altas_adm_pp_cdpp_cal a
  WHERE a.flg_ibk = 1
    AND a.flg_pd_raw = 1
),
sbs AS (
  SELECT sbs_value, key_value
  FROM (
    SELECT
      sbs_value,
      key_value,
      ROW_NUMBER() OVER (PARTITION BY tip_doc, key_value ORDER BY fch_actualizacion DESC) AS rn_b
    FROM e_perm_aws.t_mst_ctarcc_rsk
    WHERE tip_doc = '1'
      AND tip_persona = '1'
      AND key_value IS NOT NULL
      AND key_value IN (SELECT key_value FROM pob)
  )
  WHERE rn_b = 1
    AND sbs_value IS NOT NULL
),
pobs AS (
  SELECT p.*, s.sbs_value
  FROM pob p
  LEFT JOIN sbs s
    ON p.key_value = s.key_value
),
rcc AS (
  SELECT
    CAST(codmes AS INTEGER) AS rmes,
    tip_doc,
    key_value,
    sbs_value,
    cod_instit_financiera,
    cod_cuenta_rcc,
    saldo,
    condicion,
    cod_clasificacion_deudor,
    tipo_credito
  FROM e_perm_aws.t_fact_report_rcc_rsk
  WHERE CAST(codmes AS INTEGER) >= 201901
),
rw AS (
  SELECT
    p.codmes,
    p.key_value,
    SUM(CASE WHEN r.rmes BETWEEN p.m25 AND p.m02 AND SUBSTR(r.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(r.cod_cuenta_rcc, 4, 3) IN ('302', '925') THEN r.saldo END) AS cast_u24m,
    SUM(CASE WHEN r.rmes = p.m02 AND SUBSTR(r.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(r.cod_cuenta_rcc, 4, 3) IN ('302', '925') THEN r.saldo END) AS cast_0m,
    SUM(CASE WHEN r.rmes BETWEEN p.m07 AND p.m02 AND ((SUBSTR(r.cod_cuenta_rcc, 1, 2) IN ('14') AND SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('4')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('1405', '1406') AND SUBSTR(r.cod_cuenta_rcc, 7, 2) IN ('19'))) AND r.cod_clasificacion_deudor <> '8' THEN r.saldo END) AS sld_ref_u6m,
    SUM(CASE WHEN r.rmes = p.m02 AND ((SUBSTR(r.cod_cuenta_rcc, 1, 2) IN ('14') AND SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('4')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('1405', '1406') AND SUBSTR(r.cod_cuenta_rcc, 7, 2) IN ('19'))) AND r.cod_clasificacion_deudor <> '8' THEN r.saldo END) AS sld_ref_0m,
    SUM(CASE WHEN r.rmes BETWEEN p.m07 AND p.m02 AND ((SUBSTR(r.cod_cuenta_rcc, 1, 2) IN ('14') AND SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('3')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('1405', '1406') AND SUBSTR(r.cod_cuenta_rcc, 7, 2) IN ('22'))) AND r.cod_clasificacion_deudor <> '8' THEN r.saldo END) AS sld_ree_u6m,
    SUM(CASE WHEN r.rmes = p.m02 AND ((SUBSTR(r.cod_cuenta_rcc, 1, 2) IN ('14') AND SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('3')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('1405', '1406') AND SUBSTR(r.cod_cuenta_rcc, 7, 2) IN ('22'))) AND r.cod_clasificacion_deudor <> '8' THEN r.saldo END) AS sld_ree_0m,
    SUM(CASE WHEN r.rmes BETWEEN p.m25 AND p.m02 AND SUBSTR(r.cod_cuenta_rcc, 1, 2) IN ('14') AND SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('6') AND r.cod_clasificacion_deudor <> '8' THEN r.saldo END) AS sld_jud_u24m,
    SUM(CASE WHEN r.rmes = p.m02 AND SUBSTR(r.cod_cuenta_rcc, 1, 2) IN ('14') AND SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('6') AND r.cod_clasificacion_deudor <> '8' THEN r.saldo END) AS sld_jud_0m,
    SUM(CASE WHEN r.rmes BETWEEN p.m13 AND p.m02 AND ((SUBSTR(r.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(r.cod_cuenta_rcc, 4, 3) IN ('923')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(r.cod_cuenta_rcc, 4, 3) LIKE ('720506')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) = '14' AND SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('1', '3', '4', '5', '6')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(r.cod_cuenta_rcc, 4, 3) IN ('302', '925'))) THEN r.saldo END) AS sld_bank_u12m,
    MAX(CASE WHEN r.rmes = p.m02
              AND r.key_value = p.key_value
              AND CAST(r.cod_instit_financiera AS INTEGER) = CAST(p.cod_instit_financiera AS INTEGER)
              AND SUBSTR(r.cod_cuenta_rcc, 1, 10) IN (
                '1411030603', '1414030603', '1415030603', '1416030603', '1411031906', '1414031906', '1415031906', '1416031906',
                '1421030603', '1424030603', '1425030603', '1426030603', '1421031906', '1424031906', '1425031906', '1426031906',
                '1431030603', '1434030603', '1435030603', '1436030603', '1431031906', '1434031906', '1435031906', '1436031906',
                '1411030614', '1414030614', '1415030614', '1416030614', '1411030615', '1414030615', '1415030615', '1416030615',
                '1421030614', '1424030614', '1425030614', '1426030614', '1421030615', '1424030615', '1425030615', '1426030615',
                '1431030614', '1434030614', '1435030614', '1436030614', '1431030615', '1434030615', '1435030615', '1436030615',
                '1411030616', '1414030616', '1415030616', '1416030616', '1411039902', '1414039902', '1415039902', '1416039902',
                '1421030616', '1424030616', '1425030616', '1426030616', '1421039902', '1424039902', '1425039902', '1426039902',
                '1431030616', '1434030616', '1435030616', '1436030616', '1431039902', '1434039902', '1435039902', '1436039902',
                '1411031999', '1414031999', '1415031999', '1416031999', '1411030303', '1414030303', '1415030303', '1416030303',
                '1421031999', '1424031999', '1425031999', '1426031999', '1421030303', '1424030303', '1425030303', '1426030303',
                '1431031999', '1434031999', '1435031999', '1436031999', '1431030303', '1434030303', '1435030303', '1436030303')
              AND r.tipo_credito IN ('11', '12')
              AND r.cod_clasificacion_deudor <> '8'
             THEN r.condicion END) AS dm_pp_0m
  FROM pobs p
  JOIN rcc r
    ON  r.tip_doc = p.tip_doc
    AND r.sbs_value = p.sbs_value
    AND r.rmes BETWEEN p.m25 AND p.m02
  GROUP BY p.codmes, p.key_value
),
ed AS (
  SELECT
    tip_doc,
    key_value,
    max(year(fec_nacimiento) * 100 + month(fec_nacimiento)) AS periodo_nac,
    count(DISTINCT year(fec_nacimiento) * 100 + month(fec_nacimiento)) AS n_nac
  FROM e_perm_aws.t_mst_reniec_rsk
  WHERE key_value IN (SELECT key_value FROM pob)
  GROUP BY tip_doc, key_value
),
cp AS (
  SELECT
    p.codmes,
    p.key_value,
    MAX(CASE WHEN l.pct_clasif_def_m01 > 0 OR l.pct_clasif_dud_m01 > 0 OR l.pct_clasif_per_m01 > 0 THEN 1 ELSE 0 END) AS cpp
  FROM pob p
  JOIN e_perm_aws.TBL_RCC_PER_ALLSF_MDL l
    ON  CAST(l.codmes AS INTEGER) = p.m02
    AND p.key_value = l.key_value
    AND p.tip_doc = TRIM(l.tip_doc)
  GROUP BY p.codmes, p.key_value
),
fl AS (
  SELECT
    p.codmes,
    p.tip_doc,
    p.key_value,
    p.sub_producto,
    p.tipo_ingreso,
    p.nodo,
    p.flg_clean,
    p.target_12m,
    p.pd_raw,
    CASE WHEN p.sbs_value IS NULL THEN 1 ELSE 0 END AS flg_sin_sbs,
    e.n_nac,
    CASE WHEN e.periodo_nac IS NOT NULL
      THEN CAST((CAST(p.codmes / 100 AS INTEGER) * 12 + p.codmes % 100
                 - (CAST(e.periodo_nac / 100 AS INTEGER) * 12 + e.periodo_nac % 100)) * 1.0 / 12 AS INTEGER)
      ELSE NULL END AS edad,
    w.dm_pp_0m,
    CASE WHEN w.cast_0m > 0 THEN 1 ELSE 0 END       AS flg_cast_0m,
    CASE WHEN w.sld_ree_0m > 0 THEN 1 ELSE 0 END    AS flg_sld_ree_0m,
    CASE WHEN w.sld_ref_0m > 0 THEN 1 ELSE 0 END    AS flg_sld_ref_0m,
    CASE WHEN w.sld_jud_0m > 0 THEN 1 ELSE 0 END    AS flg_sld_jud_0m,
    COALESCE(c.cpp, 0)                              AS flg_mayor_cpp_u1m,
    CASE WHEN w.sld_bank_u12m > 0 THEN 1 ELSE 0 END AS flg_banc_u12m,
    CASE WHEN w.sld_jud_u24m > 0 THEN 1 ELSE 0 END  AS flg_sld_jud_u24m,
    CASE WHEN w.cast_u24m > 0 THEN 1 ELSE 0 END     AS flg_cast_u24m,
    CASE WHEN w.sld_ref_u6m > 0 THEN 1 ELSE 0 END   AS flg_sld_ref_u6m,
    CASE WHEN w.sld_ree_u6m > 0 THEN 1 ELSE 0 END   AS flg_sld_ree_u6m
  FROM pobs p
  LEFT JOIN rw w
    ON  w.codmes = p.codmes
    AND w.key_value = p.key_value
  LEFT JOIN ed e
    ON  e.tip_doc = p.tip_doc
    AND e.key_value = p.key_value
  LEFT JOIN cp c
    ON  c.codmes = p.codmes
    AND c.key_value = p.key_value
)
SELECT
  fl.*,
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
FROM fl
