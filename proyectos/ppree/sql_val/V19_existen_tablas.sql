-- ============================================================================
-- V19. EXISTENCIA de las tablas que leen V12 y V15-V18. READ-ONLY, metadatos.
--   Va en el mismo lote para que, si otra consulta falla por una tabla purgada,
--   la causa quede a la vista en la misma vuelta.
-- ============================================================================
WITH t AS (
  SELECT tabla FROM (VALUES
    'd_perm_aws.t_agg_comppree_rsk_v2',
    'd_perm_aws.ds_stk_ree_pp_cal_v2',
    'e_perm_aws.t_agg_comppree_rsk',
    'disc_model_owner.scr_stk_ree_pp_cal_2023_202610',
    'disc_model_owner.scr_stk_ree_pp_cal_202611_v2',
    'disc_model_owner.ds_stk_ree_pp_cal',
    'disc_riesgos.t_b39918_scr_stockpp_itc_reen_reprocesov4',
    'disc_riesgos.t_b39918_scr_stockpp_itc_reprocesov4',
    'disc_riesgos.t_b39918_scr_stockpp_itc_reprocesov5',
    'e_perm_aws.t_fact_rsk_desembolsos_pp',
    'd_perm_aws.t_mrm_mongest_altas_pp_marcas_maa_tmp',
    'e_perm_aws.t_mst_bcrp_rsk',
    'e_perm_aws.ds_rtd_rskvol_cas_ingr_ir'
  ) AS v(tabla)
),
i AS (
  SELECT CONCAT(table_schema, '.', table_name) AS tabla
  FROM information_schema.tables
  WHERE table_schema IN ('d_perm_aws', 'disc_model_owner', 'disc_riesgos', 'e_perm_aws')
)
SELECT t.tabla, CASE WHEN i.tabla IS NULL THEN 'NO EXISTE' ELSE 'existe' END AS estado
FROM t LEFT JOIN i ON i.tabla = t.tabla
ORDER BY 1
