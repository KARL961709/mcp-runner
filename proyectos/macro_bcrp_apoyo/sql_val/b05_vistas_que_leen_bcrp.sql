-- 05 vistas que leen t_mst_bcrp_rsk y si mencionan metales o las columnas de ipc
select v.table_schema, v.table_name, length(v.view_definition) as largo,
strpos(lower(v.view_definition), 'cobre') > 0 as menciona_cobre,
strpos(lower(v.view_definition), 'plata') > 0 as menciona_plata,
strpos(lower(v.view_definition), 'oro') > 0 as menciona_oro,
strpos(lower(v.view_definition), 'zinc') > 0 as menciona_zinc,
strpos(lower(v.view_definition), 'plomo') > 0 as menciona_plomo,
strpos(lower(v.view_definition), 'estano') > 0 as menciona_estano,
strpos(lower(v.view_definition), 'porc_ipc') > 0 as menciona_porc_ipc,
strpos(lower(v.view_definition), 'mto_idx_precios_ipc_hc3r') > 0 as menciona_idx_ipc,
strpos(v.view_definition, '*') > 0 as tiene_asterisco
from information_schema.views v
where lower(v.view_definition) like '%t_mst_bcrp_rsk%'
order by 1, 2
