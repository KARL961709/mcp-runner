-- 03 t_mst_bcrp_rsk por entorno y si la copia ya existe en disc_model_owner
select table_schema, count(*) as n_columnas
from information_schema.columns
where table_name = 't_mst_bcrp_rsk'
and table_schema in ('e_perm_aws', 'd_perm_aws', 'a_perm_aws', 'disc_model_owner')
group by 1
order by 1
