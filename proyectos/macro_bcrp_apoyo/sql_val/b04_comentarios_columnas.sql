-- 04 comentario (serie bcrp de origen) de las columnas de metales e ipc de e_perm_aws.t_mst_bcrp_rsk
select c.ordinal_position, c.column_name, c.data_type, c.comment
from information_schema.columns c
where c.table_schema = 'e_perm_aws'
and c.table_name = 't_mst_bcrp_rsk'
and (c.column_name like '%cobre%'
  or c.column_name like '%plata%'
  or c.column_name like '%oro%'
  or c.column_name like '%zinc%'
  or c.column_name like '%plomo%'
  or c.column_name like '%estano%'
  or c.column_name like '%ipc%')
order by c.ordinal_position
