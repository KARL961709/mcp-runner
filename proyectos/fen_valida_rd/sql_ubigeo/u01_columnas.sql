-- u01 columnas de las dos tablas de ubigeo
SELECT table_schema, table_name, ordinal_position, column_name, data_type
FROM information_schema.columns
WHERE (table_schema = 'd_perm_aws' AND table_name = 't_maestra_ubigeo')
   OR (table_schema = 'e_perm_aws' AND table_name = 't_ubigeo_hist')
ORDER BY 1, 2, 3
