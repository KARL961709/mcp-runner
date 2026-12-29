-- g00 control: altas, malos, cobertura de PD y distritos por entidad, producto y periodo
WITH a AS (
  SELECT entidad, producto, ubigeo, y_12m, cli_pd,
         CASE WHEN codmes <= '202012' THEN 'A' WHEN codmes <= '202201' THEN 'B' WHEN codmes BETWEEN '202208' AND '202310' THEN 'C' WHEN codmes >= '202403' THEN 'D' ELSE 'no se usa' END AS periodo
  FROM disc_model_owner.t_fen_modelo_altas
  WHERE usar = 1
)
SELECT entidad, producto, periodo, COUNT(*) AS altas, SUM(y_12m) AS malos, COUNT(cli_pd) AS con_pd, COUNT(DISTINCT ubigeo) AS distritos, ROUND(AVG(CAST(cli_pd AS double)), 4) AS pd_media
FROM a
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3
