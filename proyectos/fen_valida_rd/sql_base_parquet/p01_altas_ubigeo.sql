-- p01 base de altas con cliente y ubigeo final, en parquet: una fila por alta, particionada por entidad
CREATE TABLE disc_model_owner.t_fen_modelo_altas_parquet
WITH (format = 'PARQUET', write_compression = 'SNAPPY', partitioned_by = ARRAY['entidad'], external_location = '<S3_DATOS>/parquet/') AS
SELECT c.id_alta, c.tip_doc, c.key_value, c.ubigeo AS ubigeo_final, c.resultado_cruce, c.varios_ubigeos,
       c.codmes, c.producto, c.cod_entidad, c.y_12m, c.target_06m, c.flg_clean, a.usar, a.periodo,
       c.tipo_ingreso, c.nodo, c.pd_raw,
       a.sd_lluvia_severidad, a.sd_lluvia_recurrencia, a.sd_lluvia_fragilidad, a.sd_lluvia_exposicion, a.sd_lluvia_r,
       a.sd_sequia_severidad, a.sd_sequia_recurrencia, a.sd_sequia_fragilidad, a.sd_sequia_exposicion, a.sd_sequia_r,
       a.cmp_r_propuesta, a.cmp_r_actual,
       c.entidad
FROM disc_model_owner.t_fen_modelo_cruce c
JOIN disc_model_owner.t_fen_modelo_altas a ON c.id_alta = a.id_alta
