-- 01 crea disc_model_owner.t_mst_bcrp_rsk: espejo de e_perm_aws.t_mst_bcrp_rsk hasta 202609 (preliminar, la proyeccion pasa a mto_cobre_ica_tm_f en p02, su historia hasta 202609 queda igual)
CREATE TABLE disc_model_owner.t_mst_bcrp_rsk
WITH (format = 'PARQUET', write_compression = 'SNAPPY') AS
select *
from e_perm_aws.t_mst_bcrp_rsk
where cast(cod_mes as varchar) <= '202609'
