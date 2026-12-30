-- h00 control: altas y malos por entidad, producto y periodo, para cuadrar lo pegado
SELECT entidad, producto, COALESCE(CASE WHEN codmes <= '202201' THEN '1' WHEN codmes BETWEEN '202208' AND '202310' THEN '2' WHEN codmes >= '202403' THEN '3' END, 'no se usa') AS periodo, COUNT(*) AS altas, SUM(y_12m) AS malos, COUNT(DISTINCT ubigeo) AS ubigeos
FROM disc_model_owner.t_fen_modelo_altas
WHERE usar = 1
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3
