-- 01 crea disc_model_owner.t_mst_bcrp_rsk: espejo de e_perm_aws.t_mst_bcrp_rsk hasta 202609 (preliminar, campo nuevo porc_ipc_proy (no existe en el origen, va al final), la proyeccion entra en p02)
CREATE TABLE disc_model_owner.t_mst_bcrp_rsk
WITH (format = 'PARQUET', write_compression = 'SNAPPY') AS
select *, cast(null as decimal(32,16)) as porc_ipc_proy
from e_perm_aws.t_mst_bcrp_rsk
where cast(cod_mes as varchar) <= '202609'
and cast(case when (select count(*) from information_schema.columns where table_schema = 'e_perm_aws' and table_name = 't_mst_bcrp_rsk' and column_name = 'porc_ipc_proy') = 0 then '1' else 'ERROR_PORC_IPC_PROY_YA_EXISTE_EN_EL_ORIGEN' end as integer) = 1
