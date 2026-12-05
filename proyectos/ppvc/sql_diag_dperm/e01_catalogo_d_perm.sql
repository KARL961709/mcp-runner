-- ============================================================================
-- e01. CATALOGO de d_perm_aws: tablas con nombres de la cadena PP VC
--   (ds / altas / origen PP / cdpp). Solo nombres. READ-ONLY.
-- ============================================================================
SELECT table_name, table_type
FROM information_schema.tables
WHERE table_schema = 'd_perm_aws'
  AND ( table_name LIKE '%cdpp%'
     OR table_name LIKE '%origenp%'
     OR table_name LIKE '%orig_pp%'
     OR table_name LIKE '%origen_pp%'
     OR table_name LIKE '%adm_pp%'
     OR table_name LIKE '%ppvc%'
     OR table_name LIKE '%pp_vc%' )
ORDER BY table_name
