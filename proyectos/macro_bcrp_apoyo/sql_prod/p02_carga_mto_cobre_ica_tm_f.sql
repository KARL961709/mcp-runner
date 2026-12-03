-- 02 llena disc_model_owner.t_mst_bcrp_rsk.mto_cobre_ica_tm_f: ipc var% mensual real hasta 202609 y proyeccion apoyo despues (la senda de porc_ipc de e_perm_aws.t_mst_bcrp_rsk que leen los f_t)
INSERT INTO disc_model_owner.t_mst_bcrp_rsk (cod_mes, mto_cobre_ica_tm_f)
select o.cod_mes, o.porc_ipc
from e_perm_aws.t_mst_bcrp_rsk o
cross join (
  select count(*) as n_copia
  from disc_model_owner.t_mst_bcrp_rsk
) d
where o.porc_ipc is not null
and cast(case when d.n_copia = 0 then '1' else 'ERROR_LA_COPIA_YA_TIENE_FILAS' end as integer) = 1
