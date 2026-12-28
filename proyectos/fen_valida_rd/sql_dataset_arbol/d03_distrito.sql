-- d03 una fila por distrito, entidad, producto y periodo, clientes limpios: altas, malos, malos esperados y las X
CREATE TABLE disc_model_owner.t_fen_arbol_distrito
WITH (format = 'PARQUET', write_compression = 'SNAPPY', external_location = '<S3_DATOS>/distrito/') AS
WITH a AS (
  SELECT ubigeo, flg_ibk, producto, periodo, target_12m, AVG(CAST(target_12m AS double)) OVER (PARTITION BY flg_ibk, producto, codmes) AS esp
  FROM disc_model_owner.t_fen_arbol_altas
  WHERE flg_clean = 1
),
g AS (
  SELECT ubigeo, flg_ibk, producto, periodo, COUNT(*) AS altas, SUM(target_12m) AS malos, SUM(esp) AS malos_esperados
  FROM a
  GROUP BY 1, 2, 3, 4
)
SELECT g.ubigeo, g.flg_ibk, g.producto, g.periodo, g.altas, g.malos, g.malos_esperados,
       IF(g.periodo = 'post', greatest(x.graves_2017, x.graves_2023), x.graves_2017) AS graves_previo,
       IF(g.periodo = 'post', greatest(x.afectadas_2017, x.afectadas_2023), x.afectadas_2017) AS afectadas_previo,
       IF(g.periodo = 'post', (x.nino_1983 + x.nino_1998 + x.nino_2017 + x.nino_2023) / 4, (x.nino_1983 + x.nino_1998 + x.nino_2017) / 3) AS recurrencia_previa,
       IF(g.periodo = 'post', x.r_propuesta, x.r_sin23) AS cmp_r_propuesta, x.r_vigente AS cmp_r_actual,
       x.graves_2017,
       x.afectadas_2017,
       x.nino_1983,
       x.nino_1998,
       x.nino_2017,
       x.exposicion_lluvia,
       x.susceptibilidad_sequia,
       x.cultivo_hasta_2019,
       x.lluvia_1983_2017,
       x.pacifico,
       x.viv_ocupadas_2017,
       x.altitud,
       x.dist_mar,
       x.dist_rio,
       x.pendiente,
       x.desnivel,
       x.area_aguas_arriba
FROM g JOIN disc_model_owner.t_fen_arbol_ubigeo x ON g.ubigeo = x.ubigeo
