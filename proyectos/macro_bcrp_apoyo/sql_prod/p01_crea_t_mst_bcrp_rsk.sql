-- 01 crea disc_model_owner.t_mst_bcrp_rsk con la estructura de e_perm_aws.t_mst_bcrp_rsk (mismas columnas, tipos y orden), sin filas
CREATE TABLE disc_model_owner.t_mst_bcrp_rsk
WITH (format = 'PARQUET', write_compression = 'SNAPPY') AS
select *
from e_perm_aws.t_mst_bcrp_rsk
where 1 = 0
