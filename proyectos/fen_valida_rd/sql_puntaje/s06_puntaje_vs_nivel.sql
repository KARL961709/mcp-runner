-- s06 Gini de la mora a 12 meses: puntaje contra nivel R, comparando altas de la misma entidad, producto y mes
WITH l AS (
  SELECT a.entidad, a.producto, a.periodo, a.codmes, a.y_12m, m.medida,
         CASE m.medida WHEN 'll_puntaje' THEN ROUND(a.sd_lluvia_puntaje, 3) WHEN 'll_r' THEN CAST(a.sd_lluvia_r AS double)
                       WHEN 'sq_puntaje' THEN ROUND(a.sd_sequia_puntaje, 3) WHEN 'sq_r' THEN CAST(a.sd_sequia_r AS double)
                       ELSE CAST(a.cmp_r_propuesta AS double) END AS valor
  FROM disc_model_owner.t_fen_modelo_altas a
  CROSS JOIN UNNEST(ARRAY['ll_puntaje', 'll_r', 'sq_puntaje', 'sq_r', 'r_final']) AS m(medida)
  WHERE a.usar = 1
),
g AS (
  SELECT entidad, producto, periodo, codmes, medida, valor, CAST(SUM(y_12m) AS double) AS malos, CAST(SUM(1 - y_12m) AS double) AS buenos
  FROM l
  GROUP BY 1, 2, 3, 4, 5, 6
),
p AS (
  SELECT entidad, producto, periodo, medida, malos, buenos,
         SUM(buenos) OVER (PARTITION BY entidad, producto, codmes, medida ORDER BY valor ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) - buenos / 2 AS buenos_debajo,
         SUM(buenos) OVER (PARTITION BY entidad, producto, codmes, medida) AS buenos_mes
  FROM g
),
r AS (
  SELECT entidad, producto, periodo, medida, SUM(malos + buenos) AS altas, SUM(malos) AS malos,
         ROUND(100 * (2 * SUM(malos * buenos_debajo) / NULLIF(SUM(malos * buenos_mes), 0) - 1), 2) AS gini
  FROM p
  GROUP BY 1, 2, 3, 4
)
SELECT entidad, producto, periodo, CAST(MAX(altas) AS bigint) AS altas, CAST(MAX(malos) AS bigint) AS malos,
       MAX(IF(medida = 'll_puntaje', gini)) AS gini_puntaje_lluvia, MAX(IF(medida = 'll_r', gini)) AS gini_r_lluvia,
       MAX(IF(medida = 'sq_puntaje', gini)) AS gini_puntaje_sequia, MAX(IF(medida = 'sq_r', gini)) AS gini_r_sequia,
       MAX(IF(medida = 'r_final', gini)) AS gini_r_final
FROM r
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3
