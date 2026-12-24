-- y00 columnas que usan y01 a y04
SELECT table_schema, table_name, column_name, data_type
FROM information_schema.columns
WHERE ((table_schema = 'd_perm_aws' AND table_name = 'altas_adm_pp_cdpp_cal')
    OR (table_schema = 'disc_model_owner' AND table_name = 'altas_adm_tcbank_cal'))
  AND (column_name LIKE 'target_%' OR column_name IN ('codmes', 'key_value', 'tipo_ingreso', 'flg_ibk', 'flg_clean'))
ORDER BY 1, 2, 3
