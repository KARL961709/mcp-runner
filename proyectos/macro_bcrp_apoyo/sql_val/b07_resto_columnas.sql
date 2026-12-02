-- 07 resto de b01: columnas de metales despues de la posicion 2765, las de calibracion y las primeras de la tabla
select c.ordinal_position, c.column_name, c.data_type
from information_schema.columns c
where c.table_schema = 'e_perm_aws'
and c.table_name = 't_mst_bcrp_rsk'
and (c.ordinal_position <= 3
  or c.column_name in ('porc_ipc', 'mto_idx_precios_ipc_hc3r')
  or c.column_name like '%proy%'
  or c.column_name like '%apoyo%'
  or (c.ordinal_position > 2765 and (c.column_name like '%cobre%' or c.column_name like '%plata%' or c.column_name like '%oro%' or c.column_name like '%zinc%' or c.column_name like '%plomo%' or c.column_name like '%estano%')))
order by c.ordinal_position
