-- 03 t_mst_bcrp_rsk en cada esquema visible: columnas por entorno (d, a, e) y si la copia ya existe en disc_model_owner
select c.table_schema, c.table_name, count(*) as n_columnas,
sum(case when c.column_name in ('porc_ipc', 'mto_idx_precios_ipc_hc3r') then 1 else 0 end) as n_usadas_calibracion
from information_schema.columns c
where c.table_name like 't_mst_bcrp%'
group by 1, 2
order by 1, 2
