-- p02 control del parquet: filas, altas que se usan, malos, clientes y ubigeos por entidad y producto
SELECT entidad, producto, COUNT(*) AS filas, COUNT(DISTINCT id_alta) AS altas_unicas, SUM(usar) AS usar, SUM(IF(usar = 1, y_12m, 0)) AS malos,
       COUNT(DISTINCT tip_doc || '-' || key_value) AS clientes, COUNT(DISTINCT ubigeo_final) AS ubigeos, COUNT_IF(ubigeo_final IS NULL) AS sin_ubigeo
FROM disc_model_owner.t_fen_modelo_altas_parquet
GROUP BY 1, 2
ORDER BY 1, 2
