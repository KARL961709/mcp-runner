-- 02 pasa a disc_model_owner.t_mst_bcrp_rsk.porc_ipc_proy la proyeccion de porc_ipc de e_perm_aws.t_mst_bcrp_rsk posterior a 202609 (la que leen los f_t)
INSERT INTO disc_model_owner.t_mst_bcrp_rsk (cod_mes, porc_ipc_proy, mto_idx_precios_ipc_hc3r)
select o.cod_mes, o.porc_ipc, o.mto_idx_precios_ipc_hc3r
from e_perm_aws.t_mst_bcrp_rsk o
cross join (
  select count(*) as n_despues_corte
  from disc_model_owner.t_mst_bcrp_rsk
  where cast(cod_mes as varchar) > '202609'
) d
where cast(o.cod_mes as varchar) > '202609'
and cast(case when d.n_despues_corte = 0 then '1' else 'ERROR_MESES_DESPUES_DE_202609_YA_EXISTEN' end as integer) = 1
