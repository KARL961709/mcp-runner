-- 01 columnas de e_perm_aws.t_mst_bcrp_rsk candidatas a columna libre: metales, ipc y proyecciones
select c.ordinal_position, c.column_name, c.data_type,
case
  when c.column_name in ('porc_ipc', 'mto_idx_precios_ipc_hc3r') then 'USADA_CALIBRACION'
  when c.column_name like '%cobre%' or c.column_name like '%plata%' or c.column_name like '%oro%'
    or c.column_name like '%zinc%' or c.column_name like '%plomo%' or c.column_name like '%estano%' then 'METAL'
  when c.column_name like '%ipc%' or c.column_name like '%infl%' then 'IPC'
  else 'OTRA'
end as grupo,
t.n_columnas
from information_schema.columns c
cross join (
  select count(*) as n_columnas
  from information_schema.columns
  where table_schema = 'e_perm_aws' and table_name = 't_mst_bcrp_rsk'
) t
where c.table_schema = 'e_perm_aws'
and c.table_name = 't_mst_bcrp_rsk'
and (c.ordinal_position <= 3
  or c.column_name like '%cobre%'
  or c.column_name like '%plata%'
  or c.column_name like '%oro%'
  or c.column_name like '%zinc%'
  or c.column_name like '%plomo%'
  or c.column_name like '%estano%'
  or c.column_name like '%ipc%'
  or c.column_name like '%infl%'
  or c.column_name like '%proy%'
  or c.column_name like '%apoyo%')
order by 4, c.ordinal_position
