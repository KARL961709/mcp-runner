# -*- coding: utf-8 -*-
"""D1: driver tipo_ingreso desde la logica maestra (03: e_perm_aws.ds_rtd_rskvol_cas_ingr_ir,
sit_lab, ROW_NUMBER por p_fecinformacion DESC -> rn=1, sin duplicados). Universo scr_vcadmbnk
(codmes 202311-202608). Particionada por codmes, chunked por trimestre (no muere). + dedup check."""
import os
RUN = r'C:\Users\CARLOS\mcp-runner\proyectos\ppvc\sql_drv'
TBL = 'disc_model_owner.drv_income_ppvc'
SRC = 'e_perm_aws.ds_rtd_rskvol_cas_ingr_ir'
# trimestres (codmes varchar 'YYYYMM'); BETWEEN lexico sirve
Q = [('202311', '202312'), ('202401', '202403'), ('202404', '202406'), ('202407', '202409'),
     ('202410', '202412'), ('202501', '202503'), ('202504', '202506'), ('202507', '202509'),
     ('202510', '202512'), ('202601', '202603'), ('202604', '202606'), ('202607', '202608')]

def q(lo, hi):
    return f"""WITH rk AS (
  SELECT CAST(tip_doc AS varchar) AS tip_doc,
         SUBSTR(subject_id, 3) AS key_value,
         periodo AS codmes, fuente, sit_lab,
         ROW_NUMBER() OVER (
           PARTITION BY SUBSTR(subject_id, 3), periodo, CAST(tip_doc AS varchar)
           ORDER BY p_fecinformacion DESC) AS rn
  FROM {SRC}
  WHERE CAST(numcarga AS integer) = 1
    AND periodo BETWEEN '{lo}' AND '{hi}'
)
SELECT tip_doc, key_value,
  CASE WHEN sit_lab = 'DEPENDIENTE' AND fuente NOT IN ('INFERIDO', 'EXPERIAN', 'SUSALUD', 'INFERIDO_IND_MVP')
       THEN 'DEP' ELSE 'NO_DEP' END AS trf_tipo_ingreso,
  codmes
FROM rk
WHERE rn = 1"""

os.makedirs(RUN, exist_ok=True)
open(os.path.join(RUN, 'd1_00_drop.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"-- d1_00. DROP drv_income_ppvc. Vaciar <S3_DATOS>/drv_income/ antes de re-crear (DROP no limpia S3).\nDROP TABLE IF EXISTS {TBL}")
for i, (lo, hi) in enumerate(Q):
    if i == 0:
        txt = f"""-- ============================================================================
-- d1_01. CREATE drv_income_ppvc (particion codmes) - trimestre {lo}-{hi}. Logica 03 (sit_lab).
-- ============================================================================
CREATE TABLE {TBL}
WITH (format = 'PARQUET', write_compression = 'SNAPPY', partitioned_by = ARRAY['codmes'],
      external_location = '<S3_DATOS>/drv_income/') AS
{q(lo, hi)}"""
        open(os.path.join(RUN, 'd1_01_%s.sql' % lo), 'w', encoding='utf-8', newline='\n').write(txt)
    else:
        txt = f"""-- ============================================================================
-- d1_{i+1:02d}. INSERT trimestre {lo}-{hi} en drv_income_ppvc.
-- ============================================================================
INSERT INTO {TBL}
{q(lo, hi)}"""
        open(os.path.join(RUN, 'd1_%02d_%s.sql' % (i + 1, lo)), 'w', encoding='utf-8', newline='\n').write(txt)
# dedup check (debe dar 0)
open(os.path.join(RUN, 'd1_99_dedup_check.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- ============================================================================
-- d1_99. DEDUP CHECK: 0 filas = sin duplicados por (codmes, tip_doc, key_value).
-- ============================================================================
SELECT codmes, tip_doc, key_value, COUNT(*) AS n
FROM {TBL}
GROUP BY codmes, tip_doc, key_value
HAVING COUNT(*) > 1
LIMIT 20""")
qq = q('202311', '202312')
assert ';' not in qq and qq.count('(') == qq.count(')')
print('OK D1: drop + %d tramos trimestrales + dedup_check en sql_drv' % len(Q))
print('forma OK: sin ; , parentesis %d' % qq.count('('))
