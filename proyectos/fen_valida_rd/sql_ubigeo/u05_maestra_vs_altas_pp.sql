-- u05 cobertura sobre altas PP IBK del mismo mes y coincidencia con RENIEC
WITH a AS (
  SELECT CAST(codmes AS varchar) AS codmes, key_value, COUNT(*) AS n
  FROM d_perm_aws.altas_adm_pp_cdpp_cal
  WHERE flg_ibk = 1 AND flg_clean IN (0, 1)
  GROUP BY 1, 2
),
m AS (
  SELECT CAST(u.codmes AS varchar) AS codmes, u.coddoc AS key_value, MAX(u.ubigeofinal) AS ubigeofinal, COUNT(DISTINCT u.ubigeofinal) AS distintos
  FROM d_perm_aws.t_maestra_ubigeo u
  WHERE u.coddoc IN (SELECT key_value FROM a) AND REGEXP_LIKE(u.ubigeofinal, '^[0-9]{6}$')
  GROUP BY 1, 2
)
SELECT substr(a.codmes, 1, 4) AS anio, SUM(a.n) AS altas,
       ROUND(100.0 * SUM(CASE WHEN m.key_value IS NOT NULL THEN a.n ELSE 0 END) / SUM(a.n), 2) AS pct_con_ubigeo,
       ROUND(100.0 * SUM(CASE WHEN m.distintos > 1 THEN a.n ELSE 0 END) / SUM(a.n), 2) AS pct_mas_de_uno,
       ROUND(100.0 * SUM(CASE WHEN r.key_value IS NOT NULL THEN a.n ELSE 0 END) / SUM(a.n), 2) AS pct_con_reniec,
       SUM(CASE WHEN m.key_value IS NOT NULL AND r.key_value IS NOT NULL THEN a.n ELSE 0 END) AS altas_en_ambas,
       ROUND(100.0 * SUM(CASE WHEN m.ubigeofinal = r.ubigeo_formato_inei THEN a.n ELSE 0 END) / NULLIF(SUM(CASE WHEN m.key_value IS NOT NULL AND r.key_value IS NOT NULL THEN a.n ELSE 0 END), 0), 2) AS pct_igual_codigo_inei,
       ROUND(100.0 * SUM(CASE WHEN m.ubigeofinal = r.ubigeo_reniec THEN a.n ELSE 0 END) / NULLIF(SUM(CASE WHEN m.key_value IS NOT NULL AND r.key_value IS NOT NULL THEN a.n ELSE 0 END), 0), 2) AS pct_igual_codigo_reniec
FROM a
LEFT JOIN m ON a.codmes = m.codmes AND a.key_value = m.key_value
LEFT JOIN disc_model_owner.mca_bd_reniec_xy_r_reest r ON a.key_value = r.key_value
GROUP BY 1
ORDER BY 1
