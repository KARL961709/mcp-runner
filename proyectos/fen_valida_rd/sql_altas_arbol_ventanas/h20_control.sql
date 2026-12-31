-- h20 control: altas y malos por entidad, producto y periodo, para cuadrar lo pegado
SELECT entidad, producto, COALESCE(CASE WHEN codmes BETWEEN '202202' AND '202207' THEN '4' WHEN codmes BETWEEN '202208' AND '202301' THEN '5' WHEN codmes BETWEEN '202302' AND '202310' THEN '6' WHEN codmes BETWEEN '202311' AND '202402' THEN '7' END, '1 o 3') AS periodo, COUNT(*) AS altas, SUM(y_12m) AS malos, COUNT(DISTINCT ubigeo) AS ubigeos
FROM disc_model_owner.t_fen_modelo_altas
WHERE usar = 1
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3
