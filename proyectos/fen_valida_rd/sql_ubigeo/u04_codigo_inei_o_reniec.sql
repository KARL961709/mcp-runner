-- u04 los dos primeros digitos de ubigeofinal por departamento (Lima 15 = INEI, 14 = RENIEC)
WITH g AS (
  SELECT UPPER(TRIM(departamento)) AS departamento, substr(ubigeofinal, 1, 2) AS prefijo, COUNT(*) AS n
  FROM d_perm_aws.t_maestra_ubigeo
  GROUP BY 1, 2
),
o AS (
  SELECT departamento, prefijo, n, SUM(n) OVER (PARTITION BY departamento) AS total,
         ROW_NUMBER() OVER (PARTITION BY departamento ORDER BY n DESC, prefijo) AS rk
  FROM g
)
SELECT departamento, prefijo, n, ROUND(100.0 * n / total, 2) AS pct
FROM o WHERE rk = 1
ORDER BY n DESC
LIMIT 40
