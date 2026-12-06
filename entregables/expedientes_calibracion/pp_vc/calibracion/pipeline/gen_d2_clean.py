# -*- coding: utf-8 -*-
"""D2: driver flg_clean desde la logica maestra 01 (waterfall dsc_flg_malo_12m -> flg_clean).
PRACTICO: solo las marcas dirty que SI cambian flg_clean y generalizan al universo scoreado,
todas leidas en M-2 (una sola foto RCC) de e_perm_aws.t_fact_report_rcc_rsk:
  atraso PP (dm_pp>0), castigo, refin, reest, judicial, clasif def/dud/perdida.
Se descartan: buckets forward (todos clean), scope-out de alta (GH/SALDO_PP), entidad/dup (de alta).
Universo = scr_vcadmbnk (384M, codmes 202311-202608). Particionada por codmes, chunked por trimestre.
Rezago M-2 identico al maestro (dm_pp_0m L424 usa - INTERVAL '2' MONTH). + valida vs maestro + dedup.
Windows u24m/u6m y bancarizado quedan como Tier-2/3: se agregan SOLO si la validacion no cierra."""
import os
RUN = r'C:\Users\CARLOS\mcp-runner\proyectos\ppvc\sql_clean'
TBL = 'disc_model_owner.drv_clean_ppvc'
VC = 'd_perm_aws.scr_vcadmbnk_final_hist_rsk'
DS = 'disc_model_owner.ds_adm_pp_cdpp_cal'
RCC = 'e_perm_aws.t_fact_report_rcc_rsk'
# lista de cuentas PP (SUBSTR(cod_cuenta_rcc,1,10)) copiada verbatim del maestro 01 L339-351
PP = ("'1411030603','1414030603','1415030603','1416030603','1411031906','1414031906','1415031906','1416031906',"
      "'1421030603','1424030603','1425030603','1426030603','1421031906','1424031906','1425031906','1426031906',"
      "'1431030603','1434030603','1435030603','1436030603','1431031906','1434031906','1435031906','1436031906',"
      "'1411030614','1414030614','1415030614','1416030614','1411030615','1414030615','1415030615','1416030615',"
      "'1421030614','1424030614','1425030614','1426030614','1421030615','1424030615','1425030615','1426030615',"
      "'1431030614','1434030614','1435030614','1436030614','1431030615','1434030615','1435030615','1436030615',"
      "'1411030616','1414030616','1415030616','1416030616','1411039902','1414039902','1415039902','1416039902',"
      "'1421030616','1424030616','1425030616','1426030616','1421039902','1424039902','1425039902','1426039902',"
      "'1431030616','1434030616','1435030616','1436030616','1431039902','1434039902','1435039902','1436039902',"
      "'1411031999','1414031999','1415031999','1416031999','1411030303','1414030303','1415030303','1416030303',"
      "'1421031999','1424031999','1425031999','1426031999','1421030303','1424030303','1425030303','1426030303',"
      "'1431031999','1434031999','1435031999','1436031999','1431030303','1434030303','1435030303','1436030303'")
# trimestres (mismos que D1)
Q = [('202311', '202312'), ('202401', '202403'), ('202404', '202406'), ('202407', '202409'),
     ('202410', '202412'), ('202501', '202503'), ('202504', '202506'), ('202507', '202509'),
     ('202510', '202512'), ('202601', '202603'), ('202604', '202606'), ('202607', '202608')]


def shift2(cm):
    y, m = int(cm[:4]), int(cm[4:]) - 2
    if m <= 0:
        y, m = y - 1, m + 12
    return '%04d%02d' % (y, m)


def q(lo, hi):
    lo_r, hi_r = shift2(lo), shift2(hi)
    return f"""WITH rcc AS (
  SELECT CAST(codmes AS integer) AS rcc_codmes, key_value, TRY_CAST(tip_doc AS integer) AS tipd,
    MAX(CASE WHEN SUBSTR(cod_cuenta_rcc, 1, 10) IN ({PP})
             AND tipo_credito IN ('11', '12') AND cod_clasificacion_deudor <> '8' THEN condicion END) AS dm_pp,
    SUM(CASE WHEN SUBSTR(cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(cod_cuenta_rcc, 4, 3) IN ('302', '925') THEN saldo END) AS cast_0m,
    SUM(CASE WHEN ((SUBSTR(cod_cuenta_rcc, 1, 2) = '14' AND SUBSTR(cod_cuenta_rcc, 4, 1) = '4') OR
                   (SUBSTR(cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(cod_cuenta_rcc, 4, 1) IN ('1405', '1406') AND SUBSTR(cod_cuenta_rcc, 7, 2) = '19'))
             AND cod_clasificacion_deudor <> '8' THEN saldo END) AS ref_0m,
    SUM(CASE WHEN ((SUBSTR(cod_cuenta_rcc, 1, 2) = '14' AND SUBSTR(cod_cuenta_rcc, 4, 1) = '3') OR
                   (SUBSTR(cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(cod_cuenta_rcc, 4, 1) IN ('1405', '1406') AND SUBSTR(cod_cuenta_rcc, 7, 2) = '22'))
             AND cod_clasificacion_deudor <> '8' THEN saldo END) AS ree_0m,
    SUM(CASE WHEN SUBSTR(cod_cuenta_rcc, 1, 2) = '14' AND SUBSTR(cod_cuenta_rcc, 4, 1) = '6'
             AND cod_clasificacion_deudor <> '8' THEN saldo END) AS jud_0m,
    MAX(CASE WHEN cod_clasificacion_deudor IN ('2', '3', '4') THEN 1 ELSE 0 END) AS clasif_cpp
  FROM {RCC}
  WHERE CAST(codmes AS integer) BETWEEN {lo_r} AND {hi_r}
  GROUP BY CAST(codmes AS integer), key_value, TRY_CAST(tip_doc AS integer)
),
base AS (
  SELECT key_value, cod_tip_doc, TRY_CAST(cod_tip_doc AS integer) AS tipd,
         CAST(DATE_FORMAT(DATE_PARSE(CAST(codmes AS varchar), '%Y%m') - INTERVAL '2' MONTH, '%Y%m') AS integer) AS rcc_codmes,
         codmes
  FROM {VC}
  WHERE codmes BETWEEN '{lo}' AND '{hi}' AND probabilidad IS NOT NULL
)
SELECT b.cod_tip_doc AS tip_doc, b.key_value,
  CASE WHEN COALESCE(r.dm_pp, 0) > 0 THEN 1 ELSE 0 END AS flg_atraso,
  CASE WHEN COALESCE(r.cast_0m, 0) > 0 THEN 1 ELSE 0 END AS flg_cast,
  CASE WHEN COALESCE(r.ref_0m, 0) > 0 THEN 1 ELSE 0 END AS flg_ref,
  CASE WHEN COALESCE(r.ree_0m, 0) > 0 THEN 1 ELSE 0 END AS flg_ree,
  CASE WHEN COALESCE(r.jud_0m, 0) > 0 THEN 1 ELSE 0 END AS flg_jud,
  COALESCE(r.clasif_cpp, 0) AS flg_clasif,
  CASE WHEN COALESCE(r.dm_pp, 0) > 0 OR COALESCE(r.cast_0m, 0) > 0 OR COALESCE(r.ref_0m, 0) > 0
            OR COALESCE(r.ree_0m, 0) > 0 OR COALESCE(r.jud_0m, 0) > 0 OR COALESCE(r.clasif_cpp, 0) = 1
       THEN 0 ELSE 1 END AS flg_clean,
  CASE WHEN r.key_value IS NULL THEN 0 ELSE 1 END AS flg_rcc_hit,
  b.codmes AS codmes
FROM base b
LEFT JOIN rcc r ON b.rcc_codmes = r.rcc_codmes AND b.key_value = r.key_value AND b.tipd = r.tipd"""


os.makedirs(RUN, exist_ok=True)
open(os.path.join(RUN, 'd2_00_drop.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"-- d2_00. DROP drv_clean_ppvc. Vaciar <S3_DATOS>/drv_clean/ antes de re-crear (DROP no limpia S3).\nDROP TABLE IF EXISTS {TBL}")
for i, (lo, hi) in enumerate(Q):
    if i == 0:
        txt = f"""-- ============================================================================
-- d2_01. CREATE drv_clean_ppvc (particion codmes) - trimestre {lo}-{hi}. RCC M-2 = {shift2(lo)}-{shift2(hi)}.
--        flg_clean = 0 si atraso/castigo/refin/reest/judicial/clasif malo en M-2, 1 si no.
-- ============================================================================
CREATE TABLE {TBL}
WITH (format = 'PARQUET', write_compression = 'SNAPPY', partitioned_by = ARRAY['codmes'],
      external_location = '<S3_DATOS>/drv_clean/') AS
{q(lo, hi)}"""
        open(os.path.join(RUN, 'd2_01_%s.sql' % lo), 'w', encoding='utf-8', newline='\n').write(txt)
    else:
        txt = f"""-- ============================================================================
-- d2_{i+1:02d}. INSERT trimestre {lo}-{hi} (RCC M-2 = {shift2(lo)}-{shift2(hi)}) en drv_clean_ppvc.
-- ============================================================================
INSERT INTO {TBL}
{q(lo, hi)}"""
        open(os.path.join(RUN, 'd2_%02d_%s.sql' % (i + 1, lo)), 'w', encoding='utf-8', newline='\n').write(txt)

# d2_97: tasa clean + cobertura RCC por codmes (barato)
open(os.path.join(RUN, 'd2_97_tasas.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- d2_97. Tasa clean y cobertura RCC (hit en M-2) por codmes.
SELECT codmes, COUNT(*) AS n,
  ROUND(AVG(CAST(flg_clean AS double)), 4) AS clean_rate,
  ROUND(AVG(CAST(flg_rcc_hit AS double)), 4) AS rcc_hit_rate,
  ROUND(AVG(CAST(flg_atraso AS double)), 4) AS r_atraso,
  ROUND(AVG(CAST(flg_clasif AS double)), 4) AS r_clasif
FROM {TBL}
GROUP BY codmes
ORDER BY codmes""")

# d2_98: acuerdo vs flg_clean del maestro (ds_adm) en el traslape (altas)
open(os.path.join(RUN, 'd2_98_acuerdo.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- d2_98. Matriz de confusion mi flg_clean vs maestro (ds_adm). master 0/1/99 x mine 0/1.
--        Acuerdo clean/dirty = diag / total(master in 0,1). Ver como cae el 99 (scope-out) en mine.
SELECT d.flg_clean AS master, m.flg_clean AS mine, COUNT(*) AS n
FROM {TBL} m
JOIN {DS} d
  ON CAST(m.codmes AS integer) = CAST(d.codmes AS integer)
 AND m.key_value = d.key_value
 AND TRY_CAST(m.tip_doc AS integer) = TRY_CAST(d.tip_doc AS integer)
GROUP BY d.flg_clean, m.flg_clean
ORDER BY 1, 2""")

# d2_99: dedup (debe dar 0)
open(os.path.join(RUN, 'd2_99_dedup_check.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- d2_99. DEDUP CHECK: 0 filas = sin duplicados por (codmes, tip_doc, key_value).
SELECT codmes, tip_doc, key_value, COUNT(*) AS n
FROM {TBL}
GROUP BY codmes, tip_doc, key_value
HAVING COUNT(*) > 1
LIMIT 20""")

qq = q('202311', '202312')
assert ';' not in qq, 'semicolon'
assert qq.count('(') == qq.count(')'), 'parens %d vs %d' % (qq.count('('), qq.count(')'))
assert qq.isascii(), 'no-ascii'
print('OK D2: drop + %d tramos trimestrales + d2_97 tasas + d2_98 acuerdo + d2_99 dedup en sql_clean' % len(Q))
print('forma OK: sin ; , parentesis %d , ascii=%s' % (qq.count('('), qq.isascii()))
print('ejemplo shift M-2: 202311->%s , 202608->%s' % (shift2('202311'), shift2('202608')))
