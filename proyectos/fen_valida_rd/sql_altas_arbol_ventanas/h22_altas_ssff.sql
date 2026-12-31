-- h22 altas y malos por ubigeo, SS.FF., todos los productos. 4 = 202202 a 202207, 5 = 202208 a 202301, 6 = 202302 a 202310, 7 = 202311 a 202402. Sin claves de cliente; ubigeos con menos de 10 altas van sumados por provincia
WITH a AS (
  SELECT ubigeo, y_12m, CASE WHEN codmes BETWEEN '202202' AND '202207' THEN '4' WHEN codmes BETWEEN '202208' AND '202301' THEN '5' WHEN codmes BETWEEN '202302' AND '202310' THEN '6' WHEN codmes BETWEEN '202311' AND '202402' THEN '7' END AS periodo,
         COUNT(*) OVER (PARTITION BY ubigeo) AS altas_ubigeo
  FROM disc_model_owner.t_fen_modelo_altas
  WHERE usar = 1 AND entidad = 'SSFF'
),
g AS (
  SELECT IF(altas_ubigeo < 10, substr(ubigeo, 1, 4) || '00', ubigeo) AS ubigeo, periodo, COUNT(*) AS altas, SUM(y_12m) AS malos
  FROM a
  WHERE periodo IS NOT NULL
  GROUP BY 1, 2
),
d AS (
  SELECT ubigeo, array_join(array_agg(periodo || ':' || CAST(altas AS varchar) || ',' || CAST(malos AS varchar) ORDER BY periodo), ';') AS dato
  FROM g
  GROUP BY 1
),
t AS (
  SELECT ubigeo, dato, NTILE(95) OVER (ORDER BY ubigeo) AS linea
  FROM d
)
SELECT linea, array_join(array_agg(ubigeo || '=' || dato ORDER BY ubigeo), ' ') AS datos
FROM t
GROUP BY 1
ORDER BY 1
