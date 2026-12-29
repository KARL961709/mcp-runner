-- s05 mora a 12 meses por puntaje de sequía, a un decimal, IBK y SS.FF.; esperada = la mora media de su producto y mes
SELECT ROUND(sd_sequia_puntaje, 1) AS puntaje,
       COUNT_IF(entidad = 'IBK') AS ibk_altas, SUM(IF(entidad = 'IBK', y_12m, 0)) AS ibk_malos,
       ROUND(100 * AVG(IF(entidad = 'IBK', CAST(y_12m AS double), NULL)), 2) AS ibk_mora_pct,
       ROUND(100 * AVG(IF(entidad = 'IBK', cmp_mora_mes, NULL)), 2) AS ibk_esperada_pct,
       COUNT_IF(entidad = 'SSFF') AS ssff_altas, SUM(IF(entidad = 'SSFF', y_12m, 0)) AS ssff_malos,
       ROUND(100 * AVG(IF(entidad = 'SSFF', CAST(y_12m AS double), NULL)), 2) AS ssff_mora_pct,
       ROUND(100 * AVG(IF(entidad = 'SSFF', cmp_mora_mes, NULL)), 2) AS ssff_esperada_pct
FROM disc_model_owner.t_fen_modelo_altas
WHERE usar = 1
GROUP BY 1
ORDER BY 1
