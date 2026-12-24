-- u03 filas, personas y ubigeofinal valido por mes
SELECT CAST(codmes AS varchar) AS codmes, COUNT(*) AS filas, APPROX_DISTINCT(coddoc) AS personas,
       ROUND(100.0 * COUNT_IF(REGEXP_LIKE(ubigeofinal, '^[0-9]{6}$')) / COUNT(*), 2) AS pct_valido,
       APPROX_DISTINCT(ubigeofinal) AS ubigeos
FROM e_perm_aws.t_ubigeo_hist
GROUP BY 1
ORDER BY 1 DESC
LIMIT 90
