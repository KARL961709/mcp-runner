-- d02 una fila por alta: Y = target_12m, X de distrito conocidas antes del alta, sin documento del cliente
CREATE TABLE disc_model_owner.t_fen_arbol_altas
WITH (format = 'PARQUET', write_compression = 'SNAPPY', external_location = '<S3_DATOS>/altas/') AS
WITH a AS (
  SELECT CAST(codmes AS varchar) AS codmes, key_value, CAST(flg_ibk AS integer) AS flg_ibk, CAST(flg_clean AS integer) AS flg_clean, COALESCE(CAST(sub_producto AS varchar), 'PP') AS producto, CAST(tipo_ingreso AS varchar) AS tipo_ingreso, CAST(nodo AS varchar) AS nodo, ROUND(CAST(pd_raw AS double), 4) AS pd_raw, CAST(target_06m AS integer) AS target_06m, CAST(target_12m AS integer) AS target_12m
  FROM d_perm_aws.altas_adm_pp_cdpp_cal
  WHERE target_12m IS NOT NULL AND CAST(flg_clean AS integer) IN (0, 1) AND CAST(codmes AS varchar) BETWEEN '202001' AND '202507'
  UNION ALL
  SELECT CAST(codmes AS varchar) AS codmes, key_value, CAST(flg_ibk AS integer) AS flg_ibk, CAST(flg_clean AS integer) AS flg_clean, 'TC' AS producto, CAST(tipo_ingreso AS varchar) AS tipo_ingreso, CAST(nodo AS varchar) AS nodo, ROUND(CAST(pd_raw AS double), 4) AS pd_raw, CAST(target_06m AS integer) AS target_06m, CAST(target_12m AS integer) AS target_12m
  FROM disc_model_owner.altas_adm_tcbank_cal
  WHERE target_12m IS NOT NULL AND CAST(flg_clean AS integer) IN (0, 1) AND CAST(codmes AS varchar) BETWEEN '202001' AND '202507'
  UNION ALL
  SELECT CAST(codmes AS varchar) AS codmes, key_value, CAST(flg_ibk AS integer) AS flg_ibk, CAST(flg_clean AS integer) AS flg_clean, 'EC' AS producto, CAST(tipo_ingreso AS varchar) AS tipo_ingreso, CAST(nodo AS varchar) AS nodo, ROUND(CAST(pd_raw AS double), 4) AS pd_raw, CAST(target_06m AS integer) AS target_06m, CAST(target_12m AS integer) AS target_12m
  FROM disc_model_owner.altas_ec_cal
  WHERE target_12m IS NOT NULL AND CAST(flg_clean AS integer) IN (0, 1) AND CAST(codmes AS varchar) BETWEEN '202001' AND '202507'
),
u AS (
  SELECT CAST(codmes AS varchar) AS codmes, coddoc AS key_value, MIN_BY(ubigeofinal, CAST(p_codmes AS varchar) || CAST(ubigeofinal AS varchar)) AS ubigeo
  FROM e_perm_aws.t_ubigeo_hist
  WHERE p_codmes BETWEEN '201912' AND '202512' AND coddoc IN (SELECT key_value FROM a)
  GROUP BY 1, 2
)
SELECT a.codmes, CASE WHEN a.codmes <= '202201' THEN 'train' WHEN a.codmes <= '202402' THEN 'yaku' ELSE 'post' END AS periodo,
       a.flg_ibk, a.producto, a.flg_clean, a.tipo_ingreso, a.nodo, a.pd_raw, a.target_12m,
       CAST(abs(mod(from_big_endian_64(xxhash64(to_utf8(a.key_value))), 100)) AS integer) AS grupo_cv,
       u.ubigeo,
       IF(a.codmes >= '202403', greatest(x.graves_2017, x.graves_2023), x.graves_2017) AS graves_previo,
       IF(a.codmes >= '202403', greatest(x.afectadas_2017, x.afectadas_2023), x.afectadas_2017) AS afectadas_previo,
       IF(a.codmes >= '202403', (x.nino_1983 + x.nino_1998 + x.nino_2017 + x.nino_2023) / 4, (x.nino_1983 + x.nino_1998 + x.nino_2017) / 3) AS recurrencia_previa,
       IF(a.codmes >= '202403', x.r_propuesta, x.r_sin23) AS cmp_r_propuesta, x.r_vigente AS cmp_r_actual,
       a.target_06m AS aux_target_06m, IF(date_diff('month', date_parse(a.codmes, '%Y%m'), date_parse('202302', '%Y%m')) BETWEEN 1 AND 12, 1, 0) + IF(date_diff('month', date_parse(a.codmes, '%Y%m'), date_parse('202303', '%Y%m')) BETWEEN 1 AND 12, 1, 0) + IF(date_diff('month', date_parse(a.codmes, '%Y%m'), date_parse('202304', '%Y%m')) BETWEEN 1 AND 12, 1, 0) + IF(date_diff('month', date_parse(a.codmes, '%Y%m'), date_parse('202305', '%Y%m')) BETWEEN 1 AND 12, 1, 0) + IF(date_diff('month', date_parse(a.codmes, '%Y%m'), date_parse('202311', '%Y%m')) BETWEEN 1 AND 12, 1, 0) + IF(date_diff('month', date_parse(a.codmes, '%Y%m'), date_parse('202312', '%Y%m')) BETWEEN 1 AND 12, 1, 0) + IF(date_diff('month', date_parse(a.codmes, '%Y%m'), date_parse('202401', '%Y%m')) BETWEEN 1 AND 12, 1, 0) + IF(date_diff('month', date_parse(a.codmes, '%Y%m'), date_parse('202402', '%Y%m')) BETWEEN 1 AND 12, 1, 0) AS aux_meses_nino,
       x.graves_2017,
       x.afectadas_2017,
       x.nino_1983,
       x.nino_1998,
       x.nino_2017,
       x.exposicion_lluvia,
       x.susceptibilidad_sequia,
       x.cultivo_hasta_2019,
       x.lluvia_1983_2017,
       x.pacifico,
       x.viv_ocupadas_2017,
       x.altitud,
       x.dist_mar,
       x.dist_rio,
       x.pendiente,
       x.desnivel,
       x.area_aguas_arriba
FROM a
LEFT JOIN u ON a.codmes = u.codmes AND a.key_value = u.key_value
LEFT JOIN disc_model_owner.t_fen_arbol_ubigeo x ON u.ubigeo = x.ubigeo
