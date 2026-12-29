-- g02 mora por ubigeo, SSFF: malos, esperados por producto y mes, y esperados con la misma PD (en decimos). A = altas de 2020, B = 202101-202201, C = 202208-202310, D = 202403-202507. Sin claves de cliente; distritos con menos de 10 altas van sumados por provincia
WITH a AS (
  SELECT ubigeo, y_12m,
         CASE WHEN codmes <= '202012' THEN 'A' WHEN codmes <= '202201' THEN 'B' WHEN codmes BETWEEN '202208' AND '202310' THEN 'C' WHEN codmes >= '202403' THEN 'D' END AS periodo,
         COUNT(*) OVER (PARTITION BY ubigeo) AS altas_distrito,
         AVG(CAST(y_12m AS double)) OVER (PARTITION BY producto, codmes) AS e_mes,
         AVG(CAST(y_12m AS double)) OVER (PARTITION BY producto, codmes, ROUND(cli_pd, 2)) AS e_pd
  FROM disc_model_owner.t_fen_modelo_altas
  WHERE usar = 1 AND entidad = 'SSFF'
),
g AS (
  SELECT IF(altas_distrito < 10, substr(ubigeo, 1, 4) || '00', ubigeo) AS ubigeo, periodo,
         SUM(y_12m) AS malos, CAST(ROUND(10 * SUM(e_mes)) AS bigint) AS e_mes, CAST(ROUND(10 * SUM(e_pd)) AS bigint) AS e_pd
  FROM a
  WHERE periodo IS NOT NULL
  GROUP BY 1, 2
),
d AS (
  SELECT ubigeo, array_join(array_agg(periodo || CAST(malos AS varchar) || ',' || CAST(e_mes AS varchar) || ',' || CAST(e_pd AS varchar) ORDER BY periodo), '') AS dato
  FROM g
  GROUP BY 1
),
t AS (
  SELECT ubigeo, dato, NTILE(95) OVER (ORDER BY ubigeo) AS linea
  FROM d
)
SELECT linea, array_join(array_agg(ubigeo || dato ORDER BY ubigeo), ' ') AS datos
FROM t
GROUP BY 1
ORDER BY 1
