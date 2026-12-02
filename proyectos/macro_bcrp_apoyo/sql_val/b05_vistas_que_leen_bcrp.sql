-- 05 vistas que leen t_mst_bcrp_rsk: si mencionan el campo nuevo mto_idx_precios_ipc o las columnas que leen los f_t
select v.table_schema, v.table_name, length(v.view_definition) as largo,
regexp_like(lower(v.view_definition), 'mto_idx_precios_ipc($|[^_a-z0-9])') as menciona_campo_nuevo,
strpos(lower(v.view_definition), 'porc_ipc') > 0 as menciona_porc_ipc,
strpos(lower(v.view_definition), 'mto_idx_precios_ipc_hc3r') > 0 as menciona_idx_ipc_hc3r,
strpos(v.view_definition, '*') > 0 as tiene_asterisco
from information_schema.views v
where lower(v.view_definition) like '%t_mst_bcrp_rsk%'
order by 4 desc, 1, 2
