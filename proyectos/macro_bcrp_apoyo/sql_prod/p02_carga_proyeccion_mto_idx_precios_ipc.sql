-- 02 pasa a disc_model_owner.t_mst_bcrp_rsk.mto_idx_precios_ipc la proyeccion de porc_ipc de e_perm_aws.t_mst_bcrp_rsk posterior a 202609 (la que leen los f_t)
INSERT INTO disc_model_owner.t_mst_bcrp_rsk (cod_mes, mto_idx_precios_ipc, mto_idx_precios_ipc_hc3r)
select o.cod_mes, o.porc_ipc, o.mto_idx_precios_ipc_hc3r
from e_perm_aws.t_mst_bcrp_rsk o
cross join (
  select count(case when cast(cod_mes as varchar) > '202112' then mto_idx_precios_ipc end) as n_campo_origen
  from e_perm_aws.t_mst_bcrp_rsk
) g
cross join (
  select count(*) as n_despues_corte
  from disc_model_owner.t_mst_bcrp_rsk
  where cast(cod_mes as varchar) > '202609'
) d
where cast(o.cod_mes as varchar) > '202609'
and cast(case when g.n_campo_origen = 0 then '1' else 'ERROR_CAMPO_MTO_IDX_PRECIOS_IPC_CON_DATOS_DESPUES_DE_202112' end as integer) = 1
and cast(case when d.n_despues_corte = 0 then '1' else 'ERROR_MESES_DESPUES_DE_202609_YA_EXISTEN' end as integer) = 1
