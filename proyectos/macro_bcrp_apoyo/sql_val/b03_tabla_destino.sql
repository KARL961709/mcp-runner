-- 03 tablas t_mst_bcrp_rsk existentes por esquema (la copia no debe existir aun en disc_model_owner)
select table_schema, table_name, table_type
from information_schema.tables
where table_name like 't_mst_bcrp%'
order by table_schema, table_name
