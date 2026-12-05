-- ============================================================================
-- d08. CATALOGO: tablas de disc_model_owner de la cadena PP VC (por si se
--   reconstruyeron con otro nombre). Solo nombres. READ-ONLY.
-- ============================================================================
SELECT table_name, table_type
FROM information_schema.tables
WHERE table_schema = 'disc_model_owner'
  AND ( table_name LIKE '%origenp%'
     OR table_name LIKE '%orig_pp%'
     OR table_name LIKE '%origen_pp%'
     OR table_name LIKE '%pp_cdpp%' )
ORDER BY table_name
