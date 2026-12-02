-- 01 columnas de e_perm_aws.t_mst_bcrp_rsk ligadas al ipc o a proyecciones (candidatas a columna libre)
select c.ordinal_position, c.column_name, c.data_type, t.n_columnas
from information_schema.columns c
cross join (
  select count(*) as n_columnas
  from information_schema.columns
  where table_schema = 'e_perm_aws' and table_name = 't_mst_bcrp_rsk'
) t
where c.table_schema = 'e_perm_aws'
and c.table_name = 't_mst_bcrp_rsk'
and (c.ordinal_position <= 3
  or c.column_name like '%ipc%'
  or c.column_name like '%infl%'
  or c.column_name like '%proy%'
  or c.column_name like '%apoyo%'
  or c.column_name like '%denton%'
  or c.column_name like '%senda%'
  or c.column_name like '%flg%'
  or c.column_name like '%fec%'
  or c.column_name like '%carga%')
order by c.ordinal_position
