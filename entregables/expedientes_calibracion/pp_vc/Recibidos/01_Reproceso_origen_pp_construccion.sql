-- ###############################################################################
-- #  REPROCESO RD - MODELO ORIGEN PP (PRESTAMO PERSONAL)
-- #  VERSION: SOLO CONSTRUCCION DE TABLAS
-- #  ---------------------------------------------------------------------------
-- #  Copia de Reproceso_origen_pp.sql que conserva UNICAMENTE los DROP/CREATE
-- #  TABLE. Se retiraron todos los SELECT de validacion, control de duplicados
-- #  y el analisis de cobertura (Seccion 2). El codigo de construccion es
-- #  identico al original (extraido textualmente, sin cambios).
-- #  Motor: AWS Athena / Presto.  Esquema destino: disc_model_owner.
-- #  16 tablas construidas, encadenadas en el orden en que aparecen abajo.
-- ###############################################################################
--
--
-- ===============================================================================
--  A) FUENTES EXTERNAS  (esquemas distintos de disc_model_owner)
--     Se indica en que tabla(s) construida(s) se utiliza cada una.
-- ===============================================================================
--
--  --- ESQUEMA  e_perm_aws  -----------------------------------------------------
--
--   1. e_perm_aws.t_fact_rsk_desembolsos_pp
--        Rol : Desembolsos PP productivos (tip_doc='1'), info desde 202401.
--        Uso : [01] disc_model_owner.enr_ret_base_desembolsos_pp
--
--   2. e_perm_aws.t_mst_ctaibk_rsk
--        Rol : Maestro de cuentas IBK. Asigna key_value real desde cod_cuc.
--        Uso : [02] disc_model_owner.enr_ret_base_desembolsos_pp2
--
--   3. e_perm_aws.t_mst_ctarcc_rsk
--        Rol : Maestro RCC. Asigna sbs_value (dedup por fch_actualizacion, tip_doc='1').
--        Uso : [03] disc_model_owner.enr_ret_base_desembolsos_pp2_
--
--   4. e_perm_aws.wrk_gdp_rcc_ppe
--        Rol : Inferencia desembolsos PP SSFF (reemplaza a T_GDP_RCC_PPE), codmes>=202101.
--              Aporta subproducto y, para SSFF (codempresa<>'00002'), las altas.
--        Uso : [05] disc_model_owner.enr_ret_base_desembolsos_pp3 ; [06] disc_model_owner.enr_ALTAS_ORIG_PP_RET
--
--   5. e_perm_aws.t_fact_report_rcc_rsk
--        Rol : Foto mensual RCC (saldos, condicion/mora, cuentas contables), codmes>=201901.
--        Uso : [07] disc_model_owner.enr_altas_origen_pp_2_retx_ (saldo PP/GH y mora, nivel key_value)
--              [09] disc_model_owner.enr_altas_origen_pp_4_retx_ (castigos/refin/reest/judicial, nivel SBS)
--
--   6. e_perm_aws.t_mst_reniec_rsk
--        Rol : RENIEC. Aporta la edad del cliente.
--        Uso : [10] disc_model_owner.enr_altas_origen_pp_5_retx_
--
--   7. e_perm_aws.TBL_RCC_PER_ALLSF_MDL
--        Rol : Clasificacion del deudor SBS (pct_clasif_per/dud/def), cruce en codmes+1.
--        Uso : [14] disc_model_owner.enr_altas_origen_pp_8_retx
--
--   8. e_perm_aws.scr_origenapp1_rsk
--        Rol : Score modelo Origen PP REENTRENADO (B), datos desde 202303.
--              Aporta score, pd_ree = (1000-puntuacion)/1000 y variables WOE.
--        Uso : [15] disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc_TB1
--
--   9. e_perm_aws.scr_origenapp_rsk
--        Rol : Score modelo Origen PP ORIGINAL (C). Aporta pd = (1000-puntuacion)/1000.
--        Uso : [15] disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc_TB1
--
--  10. e_perm_aws.ds_rtd_rskvol_cas_ingr_ir
--        Rol : Tipo de ingreso (DEP / NO DEP). Base del CTE sitlab_new.
--        Uso : [16] disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc
--
--  11. e_perm_aws.t_rsk_cta_sueldo
--        Rol : Cuenta sueldo (driver de tipo de ingreso).
--        Uso : [16] disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc
--
--   (*) e_perm_aws.t_rsk_base_desembolsos_pp    [HISTORICA / COMENTADA - NO activa]
--        Fuente IBK original de desembolsos (<=202212). Aparece SOLO dentro de un
--        bloque comentado en [01]; fue reemplazada por disc_monitorian.t_mrm_mongest_
--        altas_pp_marcas (201901-202312) + e_perm_aws.t_fact_rsk_desembolsos_pp
--        (>=202401). Se conserva comentada como referencia; NO se ejecuta.
--
--  --- ESQUEMA  d_perm_aws  -----------------------------------------------------
--
--  12. d_perm_aws.t_rsk_rcc_pp_desembolsos_c
--        Rol : Desembolsos RCC PP historicos, 201901-202012 (tipo_desembolso_fin).
--        Uso : [05] disc_model_owner.enr_ret_base_desembolsos_pp3 ; [06] disc_model_owner.enr_ALTAS_ORIG_PP_RET
--
--  13. d_perm_aws.t_fact_report_rcc_rsk
--        Rol : Foto historica RCC, 201701-201812 (union con la fuente e_perm_aws).
--        Uso : [07] disc_model_owner.enr_altas_origen_pp_2_retx_ ; [09] disc_model_owner.enr_altas_origen_pp_4_retx_
--
--  14. d_perm_aws.scr_vcadmbnk_final_hist_rsk
--        Rol : PD Vision Cliente admision banco, info 202311-202608.
--        Uso : [15] disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc_TB1
--
--  --- ESQUEMA  disc_monitorian  ------------------------------------------------
--
--  15. disc_monitorian.t_mrm_mongest_altas_pp_marcas
--        Rol : Altas PP de monitoreo (marcas flg_swap/flg_cima, subproducto), 201901-202312.
--        Uso : [01] disc_model_owner.enr_ret_base_desembolsos_pp
--
--
-- ===============================================================================
--  B) TABLAS CONSTRUIDAS  (todas en disc_model_owner) - orden de ejecucion
--     [nn] = numero de paso ; <- indica insumos (pasos previos y/o fuentes externas)
-- ===============================================================================
--
--  [01] enr_ret_base_desembolsos_pp    <- disc_monitorian.t_mrm_mongest_altas_pp_marcas,
--                                          e_perm_aws.t_fact_rsk_desembolsos_pp
--  [02] enr_ret_base_desembolsos_pp2   <- [01] + e_perm_aws.t_mst_ctaibk_rsk
--  [03] enr_ret_base_desembolsos_pp2_  <- [02] + e_perm_aws.t_mst_ctarcc_rsk
--  [04] enr_ret_base_desembolsos_pp2__ <- [03]                       (marca duplicados)
--  [05] enr_ret_base_desembolsos_pp3   <- [04] + e_perm_aws.wrk_gdp_rcc_ppe,
--                                          d_perm_aws.t_rsk_rcc_pp_desembolsos_c
--  [06] enr_ALTAS_ORIG_PP_RET          <- [05] + e_perm_aws.wrk_gdp_rcc_ppe,
--                                          d_perm_aws.t_rsk_rcc_pp_desembolsos_c   (UNIVERSO ALTAS)
--  [07] enr_altas_origen_pp_2_retx_    <- e_perm_aws.t_fact_report_rcc_rsk,
--                                          d_perm_aws.t_fact_report_rcc_rsk        (RCC base)
--  [08] enr_altas_origen_pp_3_retx_    <- [06] + [07]                (saldos ventana + DM/mes)
--  [09] enr_altas_origen_pp_4_retx_    <- [06] + e_perm_aws.t_fact_report_rcc_rsk,
--                                          d_perm_aws.t_fact_report_rcc_rsk        (cast/ref/ree/jud)
--  [10] enr_altas_origen_pp_5_retx_    <- [06] + [08] + [09] + e_perm_aws.t_mst_reniec_rsk
--  [11] enr_altas_origen_pp_5_retx__   <- [10]                      (dedup ROW_NUMBER)
--  [12] enr_altas_origen_pp_6_retx_    <- [11]                      (perf/continuidad/reenganche)
--  [13] enr_altas_origen_pp_7_retx_v   <- [12]                      (target_pp 1m-12m)
--  [14] enr_altas_origen_pp_8_retx     <- [13] + e_perm_aws.TBL_RCC_PER_ALLSF_MDL (repro inferido)
--  [15] ENR_TB_ORIG_PP_RET_g6_vc_TB1   <- [14] + e_perm_aws.scr_origenapp1_rsk,
--                                          e_perm_aws.scr_origenapp_rsk,
--                                          d_perm_aws.scr_vcadmbnk_final_hist_rsk  (score+dsc_flg_malo+WOE)
--  [16] ENR_TB_ORIG_PP_RET_g6_vc       <- [15] + e_perm_aws.ds_rtd_rskvol_cas_ingr_ir,
--                                          e_perm_aws.t_rsk_cta_sueldo             (PO FINAL)
--
-- ===============================================================================
--  NOTA: cada DROP TABLE + CREATE TABLE es un statement independiente de Athena;
--        ejecutar en el orden [01]..[16]. El codigo interno no fue modificado.
-- ===============================================================================


-- # ==============================================================================
-- # 3. POBLACIÓN IBK: Agrupar desembolsos + Asignar key_value + sbs_value
-- # ==============================================================================
-- # Paso 3.1: Agrupar desembolsos IBK (hasta 2022.12 fuente original,
-- #           desde 2023.01 fuente monitoreo)
-- # ==============================================================================
DROP TABLE disc_model_owner.enr_ret_base_desembolsos_pp
CREATE TABLE disc_model_owner.enr_ret_base_desembolsos_pp AS
-- SELECT
--     codmes_desembolso AS codmes,
--     SUM(desembolso) AS desembolso,
--     cif_key AS cod_cuc,
--     tipdoc AS tipdoc,
--     '00002' AS codempresa,
--     0 AS flg_swap,
--     0 AS flg_cima,
--     '' AS subproducto_
-- FROM e_perm_aws.t_rsk_base_desembolsos_pp
-- WHERE codmes_desembolso <= '202212'  -- 201801 - 202503
-- GROUP BY codmes_desembolso, cif_key, tipdoc

-- UNION

SELECT
    codmes_desembolso AS codmes,
    SUM(desembolso) AS desembolso,
    CASE
        WHEN LENGTH(cif_key) = 10 THEN CONCAT('', cif_key)
        WHEN LENGTH(cif_key) = 9  THEN CONCAT('0', cif_key)
        WHEN LENGTH(cif_key) = 8  THEN CONCAT('00', cif_key)
        WHEN LENGTH(cif_key) = 7  THEN CONCAT('000', cif_key)
        WHEN LENGTH(cif_key) = 6  THEN CONCAT('0000', cif_key)
        WHEN LENGTH(cif_key) = 5  THEN CONCAT('00000', cif_key)
        WHEN LENGTH(cif_key) = 4  THEN CONCAT('000000', cif_key)
        WHEN LENGTH(cif_key) = 3  THEN CONCAT('0000000', cif_key)
        WHEN LENGTH(cif_key) = 2  THEN CONCAT('00000000', cif_key)
        WHEN LENGTH(cif_key) = 1  THEN CONCAT('000000000', cif_key)
        ELSE CONCAT('00', cif_key)
    END AS cod_cuc,
    '1' AS tipdoc,
    '00002' AS codempresa,
    flg_swap,
    flg_cima,
    subproducto AS subproducto_
FROM disc_monitorian.t_mrm_mongest_altas_pp_marcas
WHERE codmes_desembolso >= '201901' and codmes_desembolso <= '202312' -- 201901 - 202603
GROUP BY codmes_desembolso, cif_key, flg_swap, flg_cima, subproducto

UNION ALL
-- Tabla productiva info desde 202401
SELECT
    cod_mes AS codmes,
    SUM(mto_desembolso) AS desembolso,
    cod_cif_key AS cod_cuc,
    tip_doc AS tipdoc,
    '00002' AS codempresa,
     CAST(flg_swap AS int) AS flg_swap,
    CAST(flg_cima AS int) AS flg_cima,

    CASE
        WHEN desc_producto_agrupado IN ('PRÉSTAMO PERSONA', 'Préstamo Persona')
            THEN '5.P FACIL'
        WHEN desc_producto_agrupado = 'CD'
            THEN '2.CD'
        ELSE desc_producto_agrupado
    END AS subproducto_

FROM e_perm_aws.t_fact_rsk_desembolsos_pp

WHERE cod_mes >= '202401' 
and tip_doc = '1'
GROUP BY    1, 3, 4, 5, 6, 7, 8

-- # --- 3.2 Asignar key_value real ---
DROP TABLE disc_model_owner.enr_ret_base_desembolsos_pp2
CREATE TABLE disc_model_owner.enr_ret_base_desembolsos_pp2 AS
SELECT a.*, b.key_value
FROM disc_model_owner.enr_ret_base_desembolsos_pp a
LEFT JOIN e_perm_aws.t_mst_ctaibk_rsk b
    ON a.cod_cuc = b.cod_cuc

-- # --- 3.3 Asignar sbs_value ---
DROP TABLE disc_model_owner.enr_ret_base_desembolsos_pp2_
CREATE TABLE disc_model_owner.enr_ret_base_desembolsos_pp2_ AS

SELECT
    a.*,
    b.sbs_value
FROM disc_model_owner.enr_ret_base_desembolsos_pp2 a

LEFT JOIN (
    SELECT
        sbs_value,
        key_value
    FROM (
        SELECT
            sbs_value,
            key_value,
            ROW_NUMBER() OVER (
                PARTITION BY tip_doc, key_value
                ORDER BY fch_actualizacion DESC
            ) AS rn_b
        FROM e_perm_aws.t_mst_ctarcc_rsk
        WHERE 1=1
          AND tip_doc = '1'
          AND tip_persona = '1'
          AND key_value IS NOT NULL
    )
    WHERE rn_b = 1
      AND sbs_value IS NOT NULL
) b
    ON a.key_value = b.key_value;

-- # --- 3.4 Marcar duplicados por producto en altas IBK ---
DROP TABLE disc_model_owner.enr_ret_base_desembolsos_pp2__
CREATE TABLE disc_model_owner.enr_ret_base_desembolsos_pp2__ AS
SELECT *,
    CASE WHEN ROW_NUMBER() OVER (
        PARTITION BY codmes, key_value ORDER BY codmes
    ) > 1 THEN 1 ELSE 0 END AS flg_duplicado
FROM disc_model_owner.enr_ret_base_desembolsos_pp2_

-- # --- 3.5 Cruzar con tabla monitoreo para subproducto ---
DROP TABLE disc_model_owner.enr_ret_base_desembolsos_pp3
CREATE TABLE disc_model_owner.enr_ret_base_desembolsos_pp3 AS
SELECT a.*, b.subproducto,
    CASE WHEN b.key_value IS NULL THEN 0 ELSE 1 END AS flg_monit
FROM (SELECT * FROM disc_model_owner.enr_ret_base_desembolsos_pp2__ WHERE flg_duplicado = 0) a
LEFT JOIN (
    SELECT codmes, tip_doc,	key_value, sbs_value, codempresa, subproducto, desembolso
    FROM e_perm_aws.wrk_gdp_rcc_ppe WHERE CAST(codmes AS INT) >= 202101
    union all
    SELECT codmes_desembolso as codmes, tip_doc, key_value, sbs_value, codempresa, tipo_desembolso_fin as subproducto, desembolso
    FROM d_perm_aws.t_rsk_rcc_pp_desembolsos_c WHERE CAST(codmes_desembolso AS INT) BETWEEN 201901 and 202012

    ) b
    ON a.codmes = b.codmes
    AND a.key_value = b.key_value
    AND b.codempresa = '00002'

-- # ==============================================================================
-- # 4. UNIFICACIÓN: SSFF + IBK → Universo Altas PP
-- # ==============================================================================

-- BASE INICIAL

DROP TABLE disc_model_owner.enr_ALTAS_ORIG_PP_RET
CREATE TABLE disc_model_owner.enr_ALTAS_ORIG_PP_RET AS
-- Fuente SSFF (todas las entidades excepto IBK)
SELECT 
    codmes, 
    '1' AS tip_doc, 
    key_value, 
    sbs_value, 
    codempresa, 
    subproducto, 
    desembolso,
    '' AS subproducto_, 
    0 AS flg_swap, 
    0 AS flg_cima
FROM e_perm_aws.wrk_gdp_rcc_ppe -- INFO DESDE 202101 - 202606 -- ultimo rcc 
WHERE codempresa <> '00002' AND CAST(codmes AS INT) >= 202101

UNION
-- AGREGAR NUEVA FUENTE DE DESEMBOLSOS SSFF 201901-202012
SELECT 
    codmes_desembolso AS codmes, 
    '1' AS tip_doc, 
    key_value, 
    sbs_value, 
    codempresa, 
    tipo_desembolso_fin AS subproducto, 
    desembolso,
    '' AS subproducto_, 
    0 AS flg_swap, 
    0 AS flg_cima
FROM d_perm_aws.t_rsk_rcc_pp_desembolsos_c 
WHERE codempresa <> '00002' 
  AND CAST(codmes_desembolso AS INT) BETWEEN 201901 AND 202012


UNION


-- Fuente IBK (solo IBK con sinceración)
SELECT codmes, '1' AS tip_doc, key_value, sbs_value, codempresa, subproducto, desembolso,
    subproducto_, flg_swap, flg_cima
FROM disc_model_owner.enr_ret_base_desembolsos_pp3 -- INFO 201801 - 202603
WHERE codempresa = '00002' AND CAST(codmes AS INT) >= 201901

-- # ==============================================================================
-- # 5. CONSTRUCCIÓN RCC BASE: Saldos PP, Garantía Hipotecaria, Días de Mora
-- # ==============================================================================
-- # Fuente: e_perm_aws.t_fact_report_rcc_rsk
-- # Drivers de cruce: key_value, tip_doc, cod_instit_financiera, sbs_value
-- # ==============================================================================

DROP TABLE disc_model_owner.enr_altas_origen_pp_2_retx_
CREATE TABLE disc_model_owner.enr_altas_origen_pp_2_retx_ AS
SELECT
    CAST(b.codmes AS INT) AS codmes,
    b.key_value, b.tip_doc, b.cod_instit_financiera, b.sbs_value,

    -- Saldo Garantía Hipotecaria
    SUM(CASE WHEN SUBSTR(b.COD_CUENTA_RCC,1,4) IN ('8414','8424','8434')
        THEN b.saldo ELSE NULL END) AS SLDGH,

    -- Saldo PP (cuentas específicas de préstamos personales)
    SUM(CASE WHEN SUBSTR(b.cod_cuenta_rcc,1,10) IN
    ('1411030603','1414030603','1415030603','1416030603','1411031906','1414031906','1415031906','1416031906',
     '1421030603','1424030603','1425030603','1426030603','1421031906','1424031906','1425031906','1426031906',
     '1431030603','1434030603','1435030603','1436030603','1431031906','1434031906','1435031906','1436031906',
     '1411030614','1414030614','1415030614','1416030614','1411030615','1414030615','1415030615','1416030615',
     '1421030614','1424030614','1425030614','1426030614','1421030615','1424030615','1425030615','1426030615',
     '1431030614','1434030614','1435030614','1436030614','1431030615','1434030615','1435030615','1436030615',
     '1411030616','1414030616','1415030616','1416030616','1411039902','1414039902','1415039902','1416039902',
     '1421030616','1424030616','1425030616','1426030616','1421039902','1424039902','1425039902','1426039902',
     '1431030616','1434030616','1435030616','1436030616','1431039902','1434039902','1435039902','1436039902',
     '1411031999','1414031999','1415031999','1416031999','1411030303','1414030303','1415030303','1416030303',
     '1421031999','1424031999','1425031999','1426031999','1421030303','1424030303','1425030303','1426030303',
     '1431031999','1434031999','1435031999','1436031999','1431030303','1434030303','1435030303','1436030303')
       AND b.tipo_credito IN ('11','12') AND b.cod_clasificacion_deudor <> '8'
    THEN b.SALDO ELSE NULL END) AS SLDPP,

    -- Máximo días de mora PP
    MAX(CASE WHEN SUBSTR(b.cod_cuenta_rcc,1,10) IN
    ('1411030603','1414030603','1415030603','1416030603','1411031906','1414031906','1415031906','1416031906',
     '1421030603','1424030603','1425030603','1426030603','1421031906','1424031906','1425031906','1426031906',
     '1431030603','1434030603','1435030603','1436030603','1431031906','1434031906','1435031906','1436031906',
     '1411030614','1414030614','1415030614','1416030614','1411030615','1414030615','1415030615','1416030615',
     '1421030614','1424030614','1425030614','1426030614','1421030615','1424030615','1425030615','1426030615',
     '1431030614','1434030614','1435030614','1436030614','1431030615','1434030615','1435030615','1436030615',
     '1411030616','1414030616','1415030616','1416030616','1411039902','1414039902','1415039902','1416039902',
     '1421030616','1424030616','1425030616','1426030616','1421039902','1424039902','1425039902','1426039902',
     '1431030616','1434030616','1435030616','1436030616','1431039902','1434039902','1435039902','1436039902',
     '1411031999','1414031999','1415031999','1416031999','1411030303','1414030303','1415030303','1416030303',
     '1421031999','1424031999','1425031999','1426031999','1421030303','1424030303','1425030303','1426030303',
     '1431031999','1434031999','1435031999','1436031999','1431030303','1434030303','1435030303','1436030303')
    AND b.tipo_credito IN ('11','12') AND b.cod_clasificacion_deudor <> '8'
    THEN b.CONDICION ELSE NULL END) AS DM_PP,

    tip_doc AS tip_doc2
FROM (
    SELECT * FROM e_perm_aws.t_fact_report_rcc_rsk WHERE cast(codmes as integer)>=201901  
    UNION ALL 
    SELECT * FROM d_perm_aws.t_fact_report_rcc_rsk WHERE CAST(codmes AS integer) BETWEEN 201701 AND 201812    
    
    ) b
GROUP BY codmes, key_value, tip_doc, cod_instit_financiera, sbs_value -- vista nivel insti financiera

-- # ==============================================================================
-- # 6. TABLA 3: Desembolsos PP + Saldos PP en ventanas + DM por mes
-- # ==============================================================================
-- # Cruce: Universo ALTAS x RCC Base
-- # Genera: saldo_pp_u2m..u6m, sld_pp_0m..12m, dm_pp_0m..12m, max_dm_pp_12m
-- # ==============================================================================

DROP TABLE disc_model_owner.enr_altas_origen_pp_3_retx_
CREATE TABLE disc_model_owner.enr_altas_origen_pp_3_retx_ AS
SELECT
    a.codmes, a.key_value, a.tip_doc, a.cod_instit_financiera, a.sbs_value, a.subproducto,

    -- Saldos PP en ventanas previas (últimos 2-6 meses)
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '3' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN SLDPP ELSE NULL END) AS saldo_pp_u2m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '7' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN SLDPP ELSE NULL END) AS saldo_pp_u6m,

    -- Saldo GH y PP en el origen (mes 0)
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT)
        THEN SLDGH ELSE NULL END) AS sld_gh_0m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '0' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT)
        THEN SLDPP ELSE NULL END) AS sld_pp_0m,

    -- Saldos PP futuros (mes 1 al 12)
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_1m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '2' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_2m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '3' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_3m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '4' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_4m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '5' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_5m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '6' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_6m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '7' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_7m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '8' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_8m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '9' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_9m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '10' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_10m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '11' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_11m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '12' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN SLDPP ELSE NULL END) AS sld_pp_12m,

    -- Días de mora PP por mes (0 a 12)
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_0m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_1m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '2' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_2m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '3' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_3m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '4' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_4m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '5' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_5m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '6' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_6m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '7' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_7m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '8' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_8m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '9' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_9m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '10' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_10m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '11' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_11m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '12' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT) THEN DM_PP ELSE NULL END) AS dm_pp_12m,

    -- Máximo DM en los siguientes 12 meses
    MAX(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '12' MONTH,'%Y%m') AS INT)
        THEN DM_PP ELSE NULL END) AS max_dm_pp_12m,

    a.tip_doc AS tip_doc2
FROM (
    SELECT CAST(a.codmes AS INTEGER) AS codmes, a.tip_doc, a.key_value,
           a.codempresa AS cod_instit_financiera, a.subproducto, a.sbs_value
    FROM (SELECT * FROM disc_model_owner.enr_ALTAS_ORIG_PP_RET
          WHERE codmes >= '201901'
          AND codempresa IN ('00001','00002','00004','00006','00142')) a
) a
LEFT JOIN disc_model_owner.enr_altas_origen_pp_2_retx_ b
    ON a.key_value = b.key_value
    AND a.tip_doc = b.tip_doc
    AND CAST(a.cod_instit_financiera AS INT) = CAST(b.cod_instit_financiera AS INT)
    AND a.sbs_value = b.sbs_value
GROUP BY a.codmes, a.key_value, a.tip_doc, a.cod_instit_financiera, a.sbs_value, a.subproducto

-- # ==============================================================================
-- # 7. TABLA 4: Saldos RCC a nivel SBS - Castigos, Refinanciados, Reestructurados,
-- #    Judiciales, Bancarizados + Default en foto (DM SF e IBK)
-- # ==============================================================================
-- # Cruce: Universo ALTAS x RCC a nivel SBS (tip_doc, sbs_value)
-- # Genera: cast_u24m..12m, sld_ref_u6m..12m, sld_ree_u6m..12m, sld_jud_u24m..12m,
-- #         sld_bank_u12m, dm_sf_0m, dm_ibk_0m
-- # ==============================================================================

DROP TABLE disc_model_owner.enr_altas_origen_pp_4_retx_
CREATE TABLE disc_model_owner.enr_altas_origen_pp_4_retx_ AS
SELECT
    a.codmes,
    a.tip_doc,
    a.sbs_value,
    a.subproducto,

    -- Saldos castigados acumulados u24m
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '25' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_u24m,

    -- Saldos castigados mensuales (0m a 12m)
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT)
        THEN monto_cast ELSE NULL END) AS cast_0m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_1m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_2m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '3' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_3m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '4' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_4m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '5' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_5m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '6' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_6m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '7' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_7m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '8' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_8m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '9' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_9m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '10' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_10m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '11' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_11m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '12' MONTH,'%Y%m') AS INT)
        THEN monto_cast ELSE NULL END) AS cast_12m,

    -- Saldos refinanciados ultimos meses (u1m a u6m)
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_u1m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '3' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_u2m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '4' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_u3m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '5' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_u4m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '6' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_u5m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '7' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_u6m,

    -- Saldos refinanciados futuros (0m a 12m)
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_0m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_1m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_2m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '3' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_3m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '4' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_4m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '5' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_5m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '6' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_6m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '7' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_7m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '8' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_8m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '9' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_9m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '10' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_10m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '11' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_11m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '12' MONTH,'%Y%m') AS INT)
        THEN sld_ref ELSE NULL END) AS sld_ref_12m,

    -- Saldos reestructurados ultimos meses (u1m a u6m)
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_u1m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '3' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_u2m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '4' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_u3m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '5' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_u4m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '6' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_u5m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '7' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_u6m,

    -- Saldos reestructurados futuros (0m a 12m)
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_0m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_1m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_2m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '3' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_3m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '4' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_4m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '5' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_5m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '6' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_6m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '7' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_7m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '8' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_8m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '9' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_9m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '10' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_10m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '11' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_11m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '12' MONTH,'%Y%m') AS INT)
        THEN sld_ree ELSE NULL END) AS sld_ree_12m,

    -- Saldo judicial u24m + futuros (0m a 12m)
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '25' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_u24m,
    SUM(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_0m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_1m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_2m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '3' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_3m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '4' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_4m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '5' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_5m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '6' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_6m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '7' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_7m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '8' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_8m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '9' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_9m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '10' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_10m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '11' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_11m,
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '1' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '12' MONTH,'%Y%m') AS INT)
        THEN sld_jud ELSE NULL END) AS sld_jud_12m,

    -- Saldo bancarizado u12m
    SUM(CASE WHEN CAST(b.codmes AS INT) BETWEEN
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '13' MONTH,'%Y%m') AS INT) AND
        CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m') AS INT)
        THEN sld_bank ELSE NULL END) AS sld_bank_u12m,

    -- Default en foto | SSFF & IBK
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '0' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT)
        THEN dm_sf ELSE NULL END) AS dm_sf_0m,
    MAX(CASE WHEN CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') + INTERVAL '0' MONTH,'%Y%m') AS INT) = CAST(b.codmes AS INT)
        THEN dm_ibk ELSE NULL END) AS dm_ibk_0m,

    a.tip_doc AS tip_doc2
FROM
(
    SELECT CAST(a.codmes AS INTEGER) AS codmes, a.tip_doc, a.key_value, a.sbs_value,
           a.codempresa AS cod_instit_financiera, a.subproducto, a.desembolso,
           a.subproducto_, a.flg_swap, a.flg_cima
    FROM (SELECT * FROM disc_model_owner.enr_ALTAS_ORIG_PP_RET
          WHERE codmes >= '201901' AND codempresa IN ('00001','00002','00004','00006','00142')) a
) a
LEFT JOIN (
    SELECT codmes, tip_doc, sbs_value,
        SUM(CASE WHEN SUBSTR(b.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(b.cod_cuenta_rcc, 4, 3) IN ('302', '925')
            THEN B.SALDO ELSE NULL END) AS monto_cast,
        SUM(CASE WHEN ((SUBSTR(b.cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(b.cod_cuenta_rcc,4,1) IN ('4')) OR
            (SUBSTR(b.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(b.cod_cuenta_rcc, 4, 1) IN ('1405', '1406') AND SUBSTR(b.cod_cuenta_rcc, 7, 2) IN ('19')))
            AND b.cod_clasificacion_deudor <> '8'
            THEN B.saldo ELSE NULL END) AS sld_ref,
        SUM(CASE WHEN ((SUBSTR(b.cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(b.cod_cuenta_rcc,4,1) IN ('3')) OR
            (SUBSTR(b.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(b.cod_cuenta_rcc, 4, 1) IN ('1405', '1406') AND SUBSTR(b.cod_cuenta_rcc, 7, 2) IN ('22')))
            AND b.cod_clasificacion_deudor <> '8'
            THEN B.saldo ELSE NULL END) AS sld_ree,
        SUM(CASE WHEN SUBSTR(b.cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(b.cod_cuenta_rcc,4,1) IN ('6')
            AND b.cod_clasificacion_deudor <> '8'
            THEN B.saldo ELSE NULL END) AS sld_jud,
        SUM(CASE WHEN
            (SUBSTR(b.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(b.cod_cuenta_rcc, 4, 3) IN ('923')) OR
            (SUBSTR(b.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(b.cod_cuenta_rcc, 4, 3) LIKE ('720506')) OR
            (SUBSTR(b.cod_cuenta_rcc, 1, 2) = '14' AND SUBSTR(b.cod_cuenta_rcc, 4, 1) IN ('1', '3', '4', '5', '6')) OR
            (SUBSTR(b.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(b.cod_cuenta_rcc, 4, 3) IN ('302', '925'))
            THEN B.saldo ELSE NULL END) AS sld_bank,
        MAX(CASE WHEN SUBSTR(b.cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(b.cod_cuenta_rcc,4,1) IN ('1','3','4','5','6')
            AND b.cod_clasificacion_deudor <> '8'
            THEN B.CONDICION ELSE NULL END) AS dm_sf,
        MAX(CASE WHEN SUBSTR(b.cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(b.cod_cuenta_rcc,4,1) IN ('1','3','4','5','6')
            AND b.cod_clasificacion_deudor <> '8' AND cod_instit_financiera = '00002'
            THEN B.CONDICION ELSE NULL END) AS dm_ibk
    FROM (

    SELECT * FROM e_perm_aws.t_fact_report_rcc_rsk WHERE cast(codmes as integer)>=201901  
    UNION ALL 
    SELECT * FROM d_perm_aws.t_fact_report_rcc_rsk WHERE CAST(codmes AS integer) BETWEEN 201701 AND 201812    
    
    ) b
    GROUP BY codmes, tip_doc, sbs_value
) b ON a.tip_doc = b.tip_doc AND a.sbs_value = b.sbs_value
GROUP BY a.codmes, a.tip_doc, a.sbs_value, a.subproducto

-- # ==============================================================================
-- # 8. TABLA 5: FLGs + Edad + Filtro gestion
-- # ==============================================================================
-- # Join: Universo ALTAS (ALTAS_ORIG_PP_RET) x Tabla3 (saldos/DM)
-- #        x RENIEC (edad) x Tabla4 (castigos/ref/ree/jud/bank)
-- # Genera: filtro_gest, edad, flg_alta_pp, flg_gh_0m, flg_cast_*, flg_sld_ref_*,
-- #          flg_sld_ree_*, flg_sld_jud_*, flg_banc_u12m, dm_sf_0m, dm_ibk_0m
-- # Luego: control de duplicados con ROW_NUMBER
-- # ==============================================================================

-- # --- 8.1 Crear Tabla 5 base --- 
DROP TABLE disc_model_owner.enr_altas_origen_pp_5_retx_
CREATE TABLE disc_model_owner.enr_altas_origen_pp_5_retx_ AS
SELECT
    a.codmes, a.tip_doc, a.key_value, a.sbs_value, a.cod_instit_financiera,
    a.subproducto, a.desembolso, a.subproducto_, a.flg_swap, a.flg_cima,
    CASE WHEN flg_swap=0 AND flg_cima=0 THEN 1 ELSE 0 END AS filtro_gest,
    CASE WHEN c.periodo_nac IS NOT NULL
        THEN CAST((CAST(a.CODMES/100 AS INT)*12+a.CODMES%100 - (CAST(c.periodo_NAC/100 AS INT)*12+c.periodo_nac%100))*1.0/12 AS INT)
        ELSE NULL END AS edad,
    CASE WHEN b.saldo_pp_u6m>0 THEN 0 ELSE 1 END AS flg_alta_pp,
    CASE WHEN b.sld_gh_0m>0 THEN 1 ELSE 0 END AS flg_gh_0m,
    b.sld_pp_0m, b.sld_pp_1m, b.sld_pp_2m, b.sld_pp_3m, b.sld_pp_4m, b.sld_pp_5m,
    b.sld_pp_6m, b.sld_pp_7m, b.sld_pp_8m, b.sld_pp_9m, b.sld_pp_10m, b.sld_pp_11m, b.sld_pp_12m,
    b.dm_pp_0m, b.dm_pp_1m, b.dm_pp_2m, b.dm_pp_3m, b.dm_pp_4m, b.dm_pp_5m,
    b.dm_pp_6m, b.dm_pp_7m, b.dm_pp_8m, b.dm_pp_9m, b.dm_pp_10m, b.dm_pp_11m, b.dm_pp_12m,
    b.max_dm_pp_12m,
    CASE WHEN b2.cast_u24m>0 THEN 1 ELSE 0 END AS flg_cast_u24m,
    CASE WHEN b2.cast_0m>0 THEN 1 ELSE 0 END AS flg_cast_0m,
    CASE WHEN b2.cast_1m>0 THEN 1 ELSE 0 END AS flg_cast_1m,
    CASE WHEN b2.cast_2m>0 THEN 1 ELSE 0 END AS flg_cast_2m,
    CASE WHEN b2.cast_3m>0 THEN 1 ELSE 0 END AS flg_cast_3m,
    CASE WHEN b2.cast_4m>0 THEN 1 ELSE 0 END AS flg_cast_4m,
    CASE WHEN b2.cast_5m>0 THEN 1 ELSE 0 END AS flg_cast_5m,
    CASE WHEN b2.cast_6m>0 THEN 1 ELSE 0 END AS flg_cast_6m,
    CASE WHEN b2.cast_7m>0 THEN 1 ELSE 0 END AS flg_cast_7m,
    CASE WHEN b2.cast_8m>0 THEN 1 ELSE 0 END AS flg_cast_8m,
    CASE WHEN b2.cast_9m>0 THEN 1 ELSE 0 END AS flg_cast_9m,
    CASE WHEN b2.cast_10m>0 THEN 1 ELSE 0 END AS flg_cast_10m,
    CASE WHEN b2.cast_11m>0 THEN 1 ELSE 0 END AS flg_cast_11m,
    CASE WHEN b2.cast_12m>0 THEN 1 ELSE 0 END AS flg_cast_12m,
    CASE WHEN b2.sld_ref_u1m>0 THEN 1 ELSE 0 END AS flg_sld_ref_u1m,
    CASE WHEN b2.sld_ref_u2m>0 THEN 1 ELSE 0 END AS flg_sld_ref_u2m,
    CASE WHEN b2.sld_ref_u3m>0 THEN 1 ELSE 0 END AS flg_sld_ref_u3m,
    CASE WHEN b2.sld_ref_u4m>0 THEN 1 ELSE 0 END AS flg_sld_ref_u4m,
    CASE WHEN b2.sld_ref_u5m>0 THEN 1 ELSE 0 END AS flg_sld_ref_u5m,
    CASE WHEN b2.sld_ref_u6m>0 THEN 1 ELSE 0 END AS flg_sld_ref_u6m,
    CASE WHEN b2.sld_ref_0m>0 THEN 1 ELSE 0 END AS flg_sld_ref_0m,
    CASE WHEN b2.sld_ref_1m>0 THEN 1 ELSE 0 END AS flg_sld_ref_1m,
    CASE WHEN b2.sld_ref_2m>0 THEN 1 ELSE 0 END AS flg_sld_ref_2m,
    CASE WHEN b2.sld_ref_3m>0 THEN 1 ELSE 0 END AS flg_sld_ref_3m,
    CASE WHEN b2.sld_ref_4m>0 THEN 1 ELSE 0 END AS flg_sld_ref_4m,
    CASE WHEN b2.sld_ref_5m>0 THEN 1 ELSE 0 END AS flg_sld_ref_5m,
    CASE WHEN b2.sld_ref_6m>0 THEN 1 ELSE 0 END AS flg_sld_ref_6m,
    CASE WHEN b2.sld_ref_7m>0 THEN 1 ELSE 0 END AS flg_sld_ref_7m,
    CASE WHEN b2.sld_ref_8m>0 THEN 1 ELSE 0 END AS flg_sld_ref_8m,
    CASE WHEN b2.sld_ref_9m>0 THEN 1 ELSE 0 END AS flg_sld_ref_9m,
    CASE WHEN b2.sld_ref_10m>0 THEN 1 ELSE 0 END AS flg_sld_ref_10m,
    CASE WHEN b2.sld_ref_11m>0 THEN 1 ELSE 0 END AS flg_sld_ref_11m,
    CASE WHEN b2.sld_ref_12m>0 THEN 1 ELSE 0 END AS flg_sld_ref_12m,
    CASE WHEN b2.sld_ree_u1m>0 THEN 1 ELSE 0 END AS flg_sld_ree_u1m,
    CASE WHEN b2.sld_ree_u2m>0 THEN 1 ELSE 0 END AS flg_sld_ree_u2m,
    CASE WHEN b2.sld_ree_u3m>0 THEN 1 ELSE 0 END AS flg_sld_ree_u3m,
    CASE WHEN b2.sld_ree_u4m>0 THEN 1 ELSE 0 END AS flg_sld_ree_u4m,
    CASE WHEN b2.sld_ree_u5m>0 THEN 1 ELSE 0 END AS flg_sld_ree_u5m,
    CASE WHEN b2.sld_ree_u6m>0 THEN 1 ELSE 0 END AS flg_sld_ree_u6m,
    CASE WHEN b2.sld_ree_0m>0 THEN 1 ELSE 0 END AS flg_sld_ree_0m,
    CASE WHEN b2.sld_ree_1m>0 THEN 1 ELSE 0 END AS flg_sld_ree_1m,
    CASE WHEN b2.sld_ree_2m>0 THEN 1 ELSE 0 END AS flg_sld_ree_2m,
    CASE WHEN b2.sld_ree_3m>0 THEN 1 ELSE 0 END AS flg_sld_ree_3m,
    CASE WHEN b2.sld_ree_4m>0 THEN 1 ELSE 0 END AS flg_sld_ree_4m,
    CASE WHEN b2.sld_ree_5m>0 THEN 1 ELSE 0 END AS flg_sld_ree_5m,
    CASE WHEN b2.sld_ree_6m>0 THEN 1 ELSE 0 END AS flg_sld_ree_6m,
    CASE WHEN b2.sld_ree_7m>0 THEN 1 ELSE 0 END AS flg_sld_ree_7m,
    CASE WHEN b2.sld_ree_8m>0 THEN 1 ELSE 0 END AS flg_sld_ree_8m,
    CASE WHEN b2.sld_ree_9m>0 THEN 1 ELSE 0 END AS flg_sld_ree_9m,
    CASE WHEN b2.sld_ree_10m>0 THEN 1 ELSE 0 END AS flg_sld_ree_10m,
    CASE WHEN b2.sld_ree_11m>0 THEN 1 ELSE 0 END AS flg_sld_ree_11m,
    CASE WHEN b2.sld_ree_12m>0 THEN 1 ELSE 0 END AS flg_sld_ree_12m,
    CASE WHEN b2.sld_jud_u24m>0 THEN 1 ELSE 0 END AS flg_sld_jud_u24m,
    CASE WHEN b2.sld_jud_0m>0 THEN 1 ELSE 0 END AS flg_sld_jud_0m,
    CASE WHEN b2.sld_jud_1m>0 THEN 1 ELSE 0 END AS flg_sld_jud_1m,
    CASE WHEN b2.sld_jud_2m>0 THEN 1 ELSE 0 END AS flg_sld_jud_2m,
    CASE WHEN b2.sld_jud_3m>0 THEN 1 ELSE 0 END AS flg_sld_jud_3m,
    CASE WHEN b2.sld_jud_4m>0 THEN 1 ELSE 0 END AS flg_sld_jud_4m,
    CASE WHEN b2.sld_jud_5m>0 THEN 1 ELSE 0 END AS flg_sld_jud_5m,
    CASE WHEN b2.sld_jud_6m>0 THEN 1 ELSE 0 END AS flg_sld_jud_6m,
    CASE WHEN b2.sld_jud_7m>0 THEN 1 ELSE 0 END AS flg_sld_jud_7m,
    CASE WHEN b2.sld_jud_8m>0 THEN 1 ELSE 0 END AS flg_sld_jud_8m,
    CASE WHEN b2.sld_jud_9m>0 THEN 1 ELSE 0 END AS flg_sld_jud_9m,
    CASE WHEN b2.sld_jud_10m>0 THEN 1 ELSE 0 END AS flg_sld_jud_10m,
    CASE WHEN b2.sld_jud_11m>0 THEN 1 ELSE 0 END AS flg_sld_jud_11m,
    CASE WHEN b2.sld_jud_12m>0 THEN 1 ELSE 0 END AS flg_sld_jud_12m,
    CASE WHEN b2.sld_bank_u12m>0 THEN 1 ELSE 0 END AS flg_banc_u12m,
    b2.dm_sf_0m,
    b2.dm_ibk_0m,
    a.tip_doc AS tip_doc2
FROM (
    SELECT CAST(a.codmes AS INTEGER) AS codmes, a.tip_doc, a.key_value, a.sbs_value,
           a.codempresa AS cod_instit_financiera, a.subproducto, a.desembolso,
           a.subproducto_, a.flg_swap, a.flg_cima
    FROM (SELECT * FROM disc_model_owner.enr_ALTAS_ORIG_PP_RET
          WHERE codmes>='201901' AND codempresa IN ('00001','00002','00004','00006','00142')) a
) a
LEFT JOIN disc_model_owner.enr_altas_origen_pp_3_retx_ b
    ON a.key_value=b.key_value AND a.tip_doc=b.tip_doc
    AND a.cod_instit_financiera=b.cod_instit_financiera
    AND a.sbs_value=b.sbs_value AND a.codmes=b.codmes
LEFT JOIN (
    SELECT tip_doc, key_value,
        (year(fec_nacimiento)*100+month(fec_nacimiento)) AS periodo_nac
    FROM e_perm_aws.t_mst_reniec_rsk
) c ON a.tip_doc=c.tip_doc AND a.key_value=c.key_value
LEFT JOIN disc_model_owner.enr_altas_origen_pp_4_retx_ b2
    ON a.tip_doc=b2.tip_doc AND a.sbs_value=b2.sbs_value AND a.codmes=b2.codmes

-- # --- 8.2 Control de duplicados ---
DROP TABLE disc_model_owner.enr_altas_origen_pp_5_retx__
CREATE TABLE disc_model_owner.enr_altas_origen_pp_5_retx__ AS
SELECT *,
    CASE WHEN ROW_NUMBER() OVER (
        PARTITION BY codmes, key_value, sbs_value, cod_instit_financiera
        ORDER BY codmes, key_value, sbs_value
    ) > 1 THEN 1 ELSE 0 END AS flg_duplicado
FROM disc_model_owner.enr_altas_origen_pp_5_retx_

-- aqui me quede enrique

-- # ==============================================================================
-- # 9. TABLA 6: Performance, Continuidad, Reenganche, Indeterminado
-- # ==============================================================================
-- # Input: Tabla 5 sin duplicados (altas_origen_pp_5_retx__ WHERE flg_duplicado=0)
-- # Genera: flag_Xm (sld>0), n_meses_cont (meses consecutivos con saldo),
-- #          max_dm_pp corregido, performance, flag_continuo, flag_reenganche,
-- #          flg_indeterminado
-- # ==============================================================================

DROP TABLE disc_model_owner.enr_altas_origen_pp_6_retx_
CREATE TABLE disc_model_owner.enr_altas_origen_pp_6_retx_ AS
SELECT *,
    -- Performance: suma de flags mensuales (meses con saldo > 0)
    flag_1m + flag_2m + flag_3m + flag_4m + flag_5m + flag_6m
    + flag_7m + flag_8m + flag_9m + flag_10m + flag_11m + flag_12m AS performance,

    -- Flag continuo: al menos 6 meses consecutivos con saldo
    CASE WHEN n_meses_cont >= 6 THEN 1 ELSE 0 END AS flag_continuo,
    CASE WHEN n_meses_cont >= 4 THEN 1 ELSE 0 END AS flag_continuo_4m,
    CASE WHEN n_meses_cont >= 2 THEN 1 ELSE 0 END AS flag_continuo_2m,
    CASE WHEN n_meses_cont >= 1 THEN 1 ELSE 0 END AS flag_continuo_1m,

    -- Flag reenganche: saldo PP crece >10% en algun par consecutivo dentro de la ventana de continuidad
    CASE
        WHEN n_meses_cont = 12 AND
            (sld_pp_1m > sld_pp_0m * 1.10 OR sld_pp_2m > sld_pp_1m * 1.10 OR sld_pp_3m > sld_pp_2m * 1.10
             OR sld_pp_4m > sld_pp_3m * 1.10 OR sld_pp_5m > sld_pp_4m * 1.10 OR sld_pp_6m > sld_pp_5m * 1.10
             OR sld_pp_7m > sld_pp_6m * 1.10 OR sld_pp_8m > sld_pp_7m * 1.10 OR sld_pp_9m > sld_pp_8m * 1.10
             OR sld_pp_10m > sld_pp_9m * 1.10 OR sld_pp_11m > sld_pp_10m * 1.10 OR sld_pp_12m > sld_pp_11m * 1.10) THEN 1
        WHEN n_meses_cont = 11 AND
            (sld_pp_1m > sld_pp_0m * 1.10 OR sld_pp_2m > sld_pp_1m * 1.10 OR sld_pp_3m > sld_pp_2m * 1.10
             OR sld_pp_4m > sld_pp_3m * 1.10 OR sld_pp_5m > sld_pp_4m * 1.10 OR sld_pp_6m > sld_pp_5m * 1.10
             OR sld_pp_7m > sld_pp_6m * 1.10 OR sld_pp_8m > sld_pp_7m * 1.10 OR sld_pp_9m > sld_pp_8m * 1.10
             OR sld_pp_10m > sld_pp_9m * 1.10 OR sld_pp_11m > sld_pp_10m * 1.10) THEN 1
        WHEN n_meses_cont = 10 AND
            (sld_pp_1m > sld_pp_0m * 1.10 OR sld_pp_2m > sld_pp_1m * 1.10 OR sld_pp_3m > sld_pp_2m * 1.10
             OR sld_pp_4m > sld_pp_3m * 1.10 OR sld_pp_5m > sld_pp_4m * 1.10 OR sld_pp_6m > sld_pp_5m * 1.10
             OR sld_pp_7m > sld_pp_6m * 1.10 OR sld_pp_8m > sld_pp_7m * 1.10 OR sld_pp_9m > sld_pp_8m * 1.10
             OR sld_pp_10m > sld_pp_9m * 1.10) THEN 1
        WHEN n_meses_cont = 9 AND
            (sld_pp_1m > sld_pp_0m * 1.10 OR sld_pp_2m > sld_pp_1m * 1.10 OR sld_pp_3m > sld_pp_2m * 1.10
             OR sld_pp_4m > sld_pp_3m * 1.10 OR sld_pp_5m > sld_pp_4m * 1.10 OR sld_pp_6m > sld_pp_5m * 1.10
             OR sld_pp_7m > sld_pp_6m * 1.10 OR sld_pp_8m > sld_pp_7m * 1.10 OR sld_pp_9m > sld_pp_8m * 1.10) THEN 1
        WHEN n_meses_cont = 8 AND
            (sld_pp_1m > sld_pp_0m * 1.10 OR sld_pp_2m > sld_pp_1m * 1.10 OR sld_pp_3m > sld_pp_2m * 1.10
             OR sld_pp_4m > sld_pp_3m * 1.10 OR sld_pp_5m > sld_pp_4m * 1.10 OR sld_pp_6m > sld_pp_5m * 1.10
             OR sld_pp_7m > sld_pp_6m * 1.10 OR sld_pp_8m > sld_pp_7m * 1.10) THEN 1
        WHEN n_meses_cont = 7 AND
            (sld_pp_1m > sld_pp_0m * 1.10 OR sld_pp_2m > sld_pp_1m * 1.10 OR sld_pp_3m > sld_pp_2m * 1.10
             OR sld_pp_4m > sld_pp_3m * 1.10 OR sld_pp_5m > sld_pp_4m * 1.10 OR sld_pp_6m > sld_pp_5m * 1.10
             OR sld_pp_7m > sld_pp_6m * 1.10) THEN 1
        WHEN n_meses_cont = 6 AND
            (sld_pp_1m > sld_pp_0m * 1.10 OR sld_pp_2m > sld_pp_1m * 1.10 OR sld_pp_3m > sld_pp_2m * 1.10
             OR sld_pp_4m > sld_pp_3m * 1.10 OR sld_pp_5m > sld_pp_4m * 1.10 OR sld_pp_6m > sld_pp_5m * 1.10) THEN 1
        WHEN n_meses_cont = 5 AND
            (sld_pp_1m > sld_pp_0m * 1.10 OR sld_pp_2m > sld_pp_1m * 1.10 OR sld_pp_3m > sld_pp_2m * 1.10
             OR sld_pp_4m > sld_pp_3m * 1.10 OR sld_pp_5m > sld_pp_4m * 1.10) THEN 1
        WHEN n_meses_cont = 4 AND
            (sld_pp_1m > sld_pp_0m * 1.10 OR sld_pp_2m > sld_pp_1m * 1.10 OR sld_pp_3m > sld_pp_2m * 1.10
             OR sld_pp_4m > sld_pp_3m * 1.10) THEN 1
        WHEN n_meses_cont = 3 AND
            (sld_pp_1m > sld_pp_0m * 1.10 OR sld_pp_2m > sld_pp_1m * 1.10 OR sld_pp_3m > sld_pp_2m * 1.10) THEN 1
        WHEN n_meses_cont = 2 AND
            (sld_pp_1m > sld_pp_0m * 1.10 OR sld_pp_2m > sld_pp_1m * 1.10) THEN 1
        WHEN n_meses_cont = 1 AND
            (sld_pp_1m > sld_pp_0m * 1.10) THEN 1
        ELSE 0
    END AS flag_reenganche,

    -- Flag indeterminado: max DM en 12m entre 30 y 60
    CASE WHEN max_dm_pp_12m BETWEEN 30 AND 60 THEN 1 ELSE 0 END AS flg_indeterminado

,   tip_doc AS tip_doc2

FROM (
    SELECT
        codmes, tip_doc, key_value, sbs_value, cod_instit_financiera,
        subproducto, desembolso, subproducto_, flg_swap, flg_cima,
        filtro_gest, edad, flg_alta_pp, flg_gh_0m,
        sld_pp_0m, sld_pp_1m, sld_pp_2m, sld_pp_3m, sld_pp_4m, sld_pp_5m,
        sld_pp_6m, sld_pp_7m, sld_pp_8m, sld_pp_9m, sld_pp_10m, sld_pp_11m, sld_pp_12m,
        dm_pp_0m, dm_pp_1m, dm_pp_2m, dm_pp_3m, dm_pp_4m, dm_pp_5m,
        dm_pp_6m, dm_pp_7m, dm_pp_8m, dm_pp_9m, dm_pp_10m, dm_pp_11m, dm_pp_12m,
        -- max_dm_pp_12m excluido: se recalcula abajo con GREATEST
        flg_cast_u24m,
        flg_cast_0m, flg_cast_1m, flg_cast_2m, flg_cast_3m, flg_cast_4m, flg_cast_5m,
        flg_cast_6m, flg_cast_7m, flg_cast_8m, flg_cast_9m, flg_cast_10m, flg_cast_11m, flg_cast_12m,
        flg_sld_ref_u1m, flg_sld_ref_u2m, flg_sld_ref_u3m, flg_sld_ref_u4m, flg_sld_ref_u5m, flg_sld_ref_u6m,
        flg_sld_ref_0m, flg_sld_ref_1m, flg_sld_ref_2m, flg_sld_ref_3m, flg_sld_ref_4m, flg_sld_ref_5m,
        flg_sld_ref_6m, flg_sld_ref_7m, flg_sld_ref_8m, flg_sld_ref_9m, flg_sld_ref_10m, flg_sld_ref_11m, flg_sld_ref_12m,
        flg_sld_ree_u1m, flg_sld_ree_u2m, flg_sld_ree_u3m, flg_sld_ree_u4m, flg_sld_ree_u5m, flg_sld_ree_u6m,
        flg_sld_ree_0m, flg_sld_ree_1m, flg_sld_ree_2m, flg_sld_ree_3m, flg_sld_ree_4m, flg_sld_ree_5m,
        flg_sld_ree_6m, flg_sld_ree_7m, flg_sld_ree_8m, flg_sld_ree_9m, flg_sld_ree_10m, flg_sld_ree_11m, flg_sld_ree_12m,
        flg_sld_jud_u24m,
        flg_sld_jud_0m, flg_sld_jud_1m, flg_sld_jud_2m, flg_sld_jud_3m, flg_sld_jud_4m, flg_sld_jud_5m,
        flg_sld_jud_6m, flg_sld_jud_7m, flg_sld_jud_8m, flg_sld_jud_9m, flg_sld_jud_10m, flg_sld_jud_11m, flg_sld_jud_12m,
        flg_banc_u12m,
        dm_sf_0m, dm_ibk_0m,
        -- max_dm_pp_12m y tip_doc2 excluidos: se recalculan/re-agregan en SELECT exterior
        -- Flags mensuales: 1 si saldo PP > 0 en ese mes
        CASE WHEN sld_pp_1m > 0 THEN 1 ELSE 0 END AS flag_1m,
        CASE WHEN sld_pp_2m > 0 THEN 1 ELSE 0 END AS flag_2m,
        CASE WHEN sld_pp_3m > 0 THEN 1 ELSE 0 END AS flag_3m,
        CASE WHEN sld_pp_4m > 0 THEN 1 ELSE 0 END AS flag_4m,
        CASE WHEN sld_pp_5m > 0 THEN 1 ELSE 0 END AS flag_5m,
        CASE WHEN sld_pp_6m > 0 THEN 1 ELSE 0 END AS flag_6m,
        CASE WHEN sld_pp_7m > 0 THEN 1 ELSE 0 END AS flag_7m,
        CASE WHEN sld_pp_8m > 0 THEN 1 ELSE 0 END AS flag_8m,
        CASE WHEN sld_pp_9m > 0 THEN 1 ELSE 0 END AS flag_9m,
        CASE WHEN sld_pp_10m > 0 THEN 1 ELSE 0 END AS flag_10m,
        CASE WHEN sld_pp_11m > 0 THEN 1 ELSE 0 END AS flag_11m,
        CASE WHEN sld_pp_12m > 0 THEN 1 ELSE 0 END AS flag_12m,

        -- Meses consecutivos con saldo PP > 0 (desde mes 1 en adelante)
        CASE
            WHEN sld_pp_1m > 0 AND sld_pp_2m > 0 AND sld_pp_3m > 0 AND sld_pp_4m > 0
                 AND sld_pp_5m > 0 AND sld_pp_6m > 0 AND sld_pp_7m > 0 AND sld_pp_8m > 0
                 AND sld_pp_9m > 0 AND sld_pp_10m > 0 AND sld_pp_11m > 0 AND sld_pp_12m > 0 THEN 12
            WHEN sld_pp_1m > 0 AND sld_pp_2m > 0 AND sld_pp_3m > 0 AND sld_pp_4m > 0
                 AND sld_pp_5m > 0 AND sld_pp_6m > 0 AND sld_pp_7m > 0 AND sld_pp_8m > 0
                 AND sld_pp_9m > 0 AND sld_pp_10m > 0 AND sld_pp_11m > 0 THEN 11
            WHEN sld_pp_1m > 0 AND sld_pp_2m > 0 AND sld_pp_3m > 0 AND sld_pp_4m > 0
                 AND sld_pp_5m > 0 AND sld_pp_6m > 0 AND sld_pp_7m > 0 AND sld_pp_8m > 0
                 AND sld_pp_9m > 0 AND sld_pp_10m > 0 THEN 10
            WHEN sld_pp_1m > 0 AND sld_pp_2m > 0 AND sld_pp_3m > 0 AND sld_pp_4m > 0
                 AND sld_pp_5m > 0 AND sld_pp_6m > 0 AND sld_pp_7m > 0 AND sld_pp_8m > 0
                 AND sld_pp_9m > 0 THEN 9
            WHEN sld_pp_1m > 0 AND sld_pp_2m > 0 AND sld_pp_3m > 0 AND sld_pp_4m > 0
                 AND sld_pp_5m > 0 AND sld_pp_6m > 0 AND sld_pp_7m > 0 AND sld_pp_8m > 0 THEN 8
            WHEN sld_pp_1m > 0 AND sld_pp_2m > 0 AND sld_pp_3m > 0 AND sld_pp_4m > 0
                 AND sld_pp_5m > 0 AND sld_pp_6m > 0 AND sld_pp_7m > 0 THEN 7
            WHEN sld_pp_1m > 0 AND sld_pp_2m > 0 AND sld_pp_3m > 0 AND sld_pp_4m > 0
                 AND sld_pp_5m > 0 AND sld_pp_6m > 0 THEN 6
            WHEN sld_pp_1m > 0 AND sld_pp_2m > 0 AND sld_pp_3m > 0 AND sld_pp_4m > 0
                 AND sld_pp_5m > 0 THEN 5
            WHEN sld_pp_1m > 0 AND sld_pp_2m > 0 AND sld_pp_3m > 0 AND sld_pp_4m > 0 THEN 4
            WHEN sld_pp_1m > 0 AND sld_pp_2m > 0 AND sld_pp_3m > 0 THEN 3
            WHEN sld_pp_1m > 0 AND sld_pp_2m > 0 THEN 2
            WHEN sld_pp_1m > 0 THEN 1
            ELSE 0
        END AS n_meses_cont,

        -- Correccion max_dm_pp con GREATEST para ventanas acumuladas
        GREATEST(COALESCE(dm_pp_1m,0)) AS max_dm_pp_1m,
        GREATEST(COALESCE(dm_pp_1m,0), COALESCE(dm_pp_2m,0)) AS max_dm_pp_2m,
        GREATEST(COALESCE(dm_pp_1m,0), COALESCE(dm_pp_2m,0), COALESCE(dm_pp_3m,0)) AS max_dm_pp_3m,
        GREATEST(COALESCE(dm_pp_1m,0), COALESCE(dm_pp_2m,0), COALESCE(dm_pp_3m,0), COALESCE(dm_pp_4m,0)) AS max_dm_pp_4m,
        GREATEST(COALESCE(dm_pp_1m,0), COALESCE(dm_pp_2m,0), COALESCE(dm_pp_3m,0), COALESCE(dm_pp_4m,0),
                 COALESCE(dm_pp_5m,0)) AS max_dm_pp_5m,
        GREATEST(COALESCE(dm_pp_1m,0), COALESCE(dm_pp_2m,0), COALESCE(dm_pp_3m,0), COALESCE(dm_pp_4m,0),
                 COALESCE(dm_pp_5m,0), COALESCE(dm_pp_6m,0)) AS max_dm_pp_6m,
        GREATEST(COALESCE(dm_pp_1m,0), COALESCE(dm_pp_2m,0), COALESCE(dm_pp_3m,0), COALESCE(dm_pp_4m,0),
                 COALESCE(dm_pp_5m,0), COALESCE(dm_pp_6m,0), COALESCE(dm_pp_7m,0)) AS max_dm_pp_7m,
        GREATEST(COALESCE(dm_pp_1m,0), COALESCE(dm_pp_2m,0), COALESCE(dm_pp_3m,0), COALESCE(dm_pp_4m,0),
                 COALESCE(dm_pp_5m,0), COALESCE(dm_pp_6m,0), COALESCE(dm_pp_7m,0), COALESCE(dm_pp_8m,0)) AS max_dm_pp_8m,
        GREATEST(COALESCE(dm_pp_1m,0), COALESCE(dm_pp_2m,0), COALESCE(dm_pp_3m,0), COALESCE(dm_pp_4m,0),
                 COALESCE(dm_pp_5m,0), COALESCE(dm_pp_6m,0), COALESCE(dm_pp_7m,0), COALESCE(dm_pp_8m,0),
                 COALESCE(dm_pp_9m,0)) AS max_dm_pp_9m,
        GREATEST(COALESCE(dm_pp_1m,0), COALESCE(dm_pp_2m,0), COALESCE(dm_pp_3m,0), COALESCE(dm_pp_4m,0),
                 COALESCE(dm_pp_5m,0), COALESCE(dm_pp_6m,0), COALESCE(dm_pp_7m,0), COALESCE(dm_pp_8m,0),
                 COALESCE(dm_pp_9m,0), COALESCE(dm_pp_10m,0)) AS max_dm_pp_10m,
        GREATEST(COALESCE(dm_pp_1m,0), COALESCE(dm_pp_2m,0), COALESCE(dm_pp_3m,0), COALESCE(dm_pp_4m,0),
                 COALESCE(dm_pp_5m,0), COALESCE(dm_pp_6m,0), COALESCE(dm_pp_7m,0), COALESCE(dm_pp_8m,0),
                 COALESCE(dm_pp_9m,0), COALESCE(dm_pp_10m,0), COALESCE(dm_pp_11m,0)) AS max_dm_pp_11m,
        GREATEST(COALESCE(dm_pp_1m,0), COALESCE(dm_pp_2m,0), COALESCE(dm_pp_3m,0), COALESCE(dm_pp_4m,0),
                 COALESCE(dm_pp_5m,0), COALESCE(dm_pp_6m,0), COALESCE(dm_pp_7m,0), COALESCE(dm_pp_8m,0),
                 COALESCE(dm_pp_9m,0), COALESCE(dm_pp_10m,0), COALESCE(dm_pp_11m,0), COALESCE(dm_pp_12m,0)) AS max_dm_pp_12m
    FROM disc_model_owner.enr_altas_origen_pp_5_retx__
    WHERE flg_duplicado = 0
) sub

-- # ==============================================================================
-- # 10. TABLA 7: Target PP (1m-12m) + ROW_NUMBER duplicado
-- # ==============================================================================
-- # Input: Tabla 6 (altas_origen_pp_6_retx_)
-- # Genera: target_pp_Xm = 1 si max_dm_pp_Xm>60 OR castigo OR judicial OR
-- #          refinanciado OR reestructurado en ese mes. Tambien agrega
-- #          ROW_NUMBER (duplicado) para priorizar por performance, entidad, saldo.
-- # Output: altas_origen_pp_7_retx_v
-- # ==============================================================================

DROP TABLE disc_model_owner.enr_altas_origen_pp_7_retx_v
CREATE TABLE disc_model_owner.enr_altas_origen_pp_7_retx_v AS
SELECT

    b.codmes,
    b.tip_doc,
    b.key_value,
    b.sbs_value,
    b.cod_instit_financiera,
    b.subproducto,
    b.desembolso,
    b.subproducto_,
    b.flg_swap,
    b.flg_cima,
    b.filtro_gest,

    b.edad,
    b.flg_alta_pp,
    b.flg_gh_0m,
    b.sld_pp_0m,
    b.sld_pp_1m,
    b.sld_pp_2m,
    b.sld_pp_3m,
    b.sld_pp_4m,
    b.sld_pp_5m,
    b.sld_pp_6m,
    b.sld_pp_7m,
    b.sld_pp_8m,
    b.sld_pp_9m,
    b.sld_pp_10m,
    b.sld_pp_11m,
    b.sld_pp_12m,

    b.dm_pp_0m,
    b.dm_pp_1m,
    b.dm_pp_2m,
    b.dm_pp_3m,
    b.dm_pp_4m,
    b.dm_pp_5m,
    b.dm_pp_6m,
    b.dm_pp_7m,
    b.dm_pp_8m,
    b.dm_pp_9m,
    b.dm_pp_10m,
    b.dm_pp_11m,
    b.dm_pp_12m,

    b.max_dm_pp_12m,
    b.max_dm_pp_11m,
    b.max_dm_pp_10m,
    b.max_dm_pp_9m,
    b.max_dm_pp_8m,
    b.max_dm_pp_7m,
    b.max_dm_pp_6m,
    b.max_dm_pp_5m,
    b.max_dm_pp_4m,
    b.max_dm_pp_3m,
    b.max_dm_pp_2m,
    b.max_dm_pp_1m,

    b.flg_cast_u24m,
    b.flg_cast_0m,
    b.flg_cast_1m,
    b.flg_cast_2m,
    b.flg_cast_3m,
    b.flg_cast_4m,
    b.flg_cast_5m,
    b.flg_cast_6m,
    b.flg_cast_7m,
    b.flg_cast_8m,
    b.flg_cast_9m,
    b.flg_cast_10m,
    b.flg_cast_11m,
    b.flg_cast_12m,

    b.flg_sld_ref_u6m,
    b.flg_sld_ref_u5m,
    b.flg_sld_ref_u4m,
    b.flg_sld_ref_u3m,
    b.flg_sld_ref_u2m,
    b.flg_sld_ref_u1m,

    b.flg_sld_ref_0m,
    b.flg_sld_ref_1m,
    b.flg_sld_ref_2m,
    b.flg_sld_ref_3m,
    b.flg_sld_ref_4m,
    b.flg_sld_ref_5m,
    b.flg_sld_ref_6m,
    b.flg_sld_ref_7m,
    b.flg_sld_ref_8m,
    b.flg_sld_ref_9m,
    b.flg_sld_ref_10m,
    b.flg_sld_ref_11m,
    b.flg_sld_ref_12m,

    b.flg_sld_ree_u6m,
    b.flg_sld_ree_u5m,
    b.flg_sld_ree_u4m,
    b.flg_sld_ree_u3m,
    b.flg_sld_ree_u2m,
    b.flg_sld_ree_u1m,

    b.flg_sld_ree_0m,
    b.flg_sld_ree_1m,
    b.flg_sld_ree_2m,
    b.flg_sld_ree_3m,
    b.flg_sld_ree_4m,
    b.flg_sld_ree_5m,
    b.flg_sld_ree_6m,
    b.flg_sld_ree_7m,
    b.flg_sld_ree_8m,
    b.flg_sld_ree_9m,
    b.flg_sld_ree_10m,
    b.flg_sld_ree_11m,
    b.flg_sld_ree_12m,

    b.flg_sld_jud_u24m,
    b.flg_sld_jud_0m,
    b.flg_sld_jud_1m,
    b.flg_sld_jud_2m,
    b.flg_sld_jud_3m,
    b.flg_sld_jud_4m,
    b.flg_sld_jud_5m,
    b.flg_sld_jud_6m,
    b.flg_sld_jud_7m,
    b.flg_sld_jud_8m,
    b.flg_sld_jud_9m,
    b.flg_sld_jud_10m,
    b.flg_sld_jud_11m,
    b.flg_sld_jud_12m,

    b.flg_banc_u12m,
    b.dm_sf_0m,
    b.dm_ibk_0m,

    b.flag_1m,
    b.flag_2m,
    b.flag_3m,
    b.flag_4m,
    b.flag_5m,
    b.flag_6m,
    b.flag_7m,
    b.flag_8m,
    b.flag_9m,
    b.flag_10m,
    b.flag_11m,
    b.flag_12m,
    b.n_meses_cont,
    b.performance,
    b.flag_continuo,

    b.flag_continuo_4m,
    b.flag_continuo_2m,
    b.flag_continuo_1m,

    b.flag_reenganche,
    b.flg_indeterminado,

    b.target_pp_1m,
    b.target_pp_2m,
    b.target_pp_3m,
    b.target_pp_4m,
    b.target_pp_5m,
    b.target_pp_6m,
    b.target_pp_7m,
    b.target_pp_8m,
    b.target_pp_9m,
    b.target_pp_10m,
    b.target_pp_11m,
    b.target_pp_12m,

    ROW_NUMBER() OVER (PARTITION BY b.codmes, b.tip_doc, b.key_value ORDER BY performance DESC, cod_instit_financiera ASC, sld_pp_0m DESC) duplicado

FROM

(SELECT

    a.codmes,
    a.tip_doc,
    a.key_value,
    a.sbs_value,
    a.cod_instit_financiera,
    a.subproducto,
    a.desembolso,
    a.subproducto_,
    a.flg_swap,
    a.flg_cima,
    a.filtro_gest,

    a.edad,
    a.flg_alta_pp,
    a.flg_gh_0m,
    a.sld_pp_0m,
    a.sld_pp_1m,
    a.sld_pp_2m,
    a.sld_pp_3m,
    a.sld_pp_4m,
    a.sld_pp_5m,
    a.sld_pp_6m,
    a.sld_pp_7m,
    a.sld_pp_8m,
    a.sld_pp_9m,
    a.sld_pp_10m,
    a.sld_pp_11m,
    a.sld_pp_12m,
    a.dm_pp_0m,
    a.dm_pp_1m,
    a.dm_pp_2m,
    a.dm_pp_3m,
    a.dm_pp_4m,
    a.dm_pp_5m,
    a.dm_pp_6m,
    a.dm_pp_7m,
    a.dm_pp_8m,
    a.dm_pp_9m,
    a.dm_pp_10m,
    a.dm_pp_11m,
    a.dm_pp_12m,

    a.max_dm_pp_12m,
    a.max_dm_pp_11m,
    a.max_dm_pp_10m,
    a.max_dm_pp_9m,
    a.max_dm_pp_8m,
    a.max_dm_pp_7m,
    a.max_dm_pp_6m,
    a.max_dm_pp_5m,
    a.max_dm_pp_4m,
    a.max_dm_pp_3m,
    a.max_dm_pp_2m,
    a.max_dm_pp_1m,

    a.flg_cast_u24m,
    a.flg_cast_0m,
    a.flg_cast_1m,
    a.flg_cast_2m,
    a.flg_cast_3m,
    a.flg_cast_4m,
    a.flg_cast_5m,
    a.flg_cast_6m,
    a.flg_cast_7m,
    a.flg_cast_8m,
    a.flg_cast_9m,
    a.flg_cast_10m,
    a.flg_cast_11m,
    a.flg_cast_12m,

    a.flg_sld_ref_u6m,
    a.flg_sld_ref_u5m,
    a.flg_sld_ref_u4m,
    a.flg_sld_ref_u3m,
    a.flg_sld_ref_u2m,
    a.flg_sld_ref_u1m,

    a.flg_sld_ref_0m,
    a.flg_sld_ref_1m,
    a.flg_sld_ref_2m,
    a.flg_sld_ref_3m,
    a.flg_sld_ref_4m,
    a.flg_sld_ref_5m,
    a.flg_sld_ref_6m,
    a.flg_sld_ref_7m,
    a.flg_sld_ref_8m,
    a.flg_sld_ref_9m,
    a.flg_sld_ref_10m,
    a.flg_sld_ref_11m,
    a.flg_sld_ref_12m,

    a.flg_sld_ree_u6m,
    a.flg_sld_ree_u5m,
    a.flg_sld_ree_u4m,
    a.flg_sld_ree_u3m,
    a.flg_sld_ree_u2m,
    a.flg_sld_ree_u1m,

    a.flg_sld_ree_0m,
    a.flg_sld_ree_1m,
    a.flg_sld_ree_2m,
    a.flg_sld_ree_3m,
    a.flg_sld_ree_4m,
    a.flg_sld_ree_5m,
    a.flg_sld_ree_6m,
    a.flg_sld_ree_7m,
    a.flg_sld_ree_8m,
    a.flg_sld_ree_9m,
    a.flg_sld_ree_10m,
    a.flg_sld_ree_11m,
    a.flg_sld_ree_12m,

    a.flg_sld_jud_u24m,
    a.flg_sld_jud_0m,
    a.flg_sld_jud_1m,
    a.flg_sld_jud_2m,
    a.flg_sld_jud_3m,
    a.flg_sld_jud_4m,
    a.flg_sld_jud_5m,
    a.flg_sld_jud_6m,
    a.flg_sld_jud_7m,
    a.flg_sld_jud_8m,
    a.flg_sld_jud_9m,
    a.flg_sld_jud_10m,
    a.flg_sld_jud_11m,
    a.flg_sld_jud_12m,

    a.flg_banc_u12m,
    a.dm_sf_0m,
    a.dm_ibk_0m,

    a.flag_1m,
    a.flag_2m,
    a.flag_3m,
    a.flag_4m,
    a.flag_5m,
    a.flag_6m,
    a.flag_7m,
    a.flag_8m,
    a.flag_9m,
    a.flag_10m,
    a.flag_11m,
    a.flag_12m,

    a.n_meses_cont,
    a.performance,
    a.flag_continuo,

    a.flag_continuo_4m,
    a.flag_continuo_2m,
    a.flag_continuo_1m,

    a.flag_reenganche,
    a.flg_indeterminado,

    CASE WHEN a.max_dm_pp_1m>60 OR a.flg_cast_1m=1 OR a.flg_sld_jud_1m=1 OR a.flg_sld_ref_1m=1 OR a.flg_sld_ree_1m=1
    THEN 1 ELSE 0 END AS target_pp_1m,

    CASE WHEN a.max_dm_pp_2m>60 OR a.flg_cast_2m=1 OR a.flg_sld_jud_2m=1 OR a.flg_sld_ref_2m=1 OR a.flg_sld_ree_2m=1
    THEN 1 ELSE 0 END AS target_pp_2m,

    CASE WHEN a.max_dm_pp_3m>60 OR a.flg_cast_3m=1 OR a.flg_sld_jud_3m=1 OR a.flg_sld_ref_3m=1 OR a.flg_sld_ree_3m=1
    THEN 1 ELSE 0 END AS target_pp_3m,

    CASE WHEN a.max_dm_pp_4m>60 OR a.flg_cast_4m=1 OR a.flg_sld_jud_4m=1 OR a.flg_sld_ref_4m=1 OR a.flg_sld_ree_4m=1
    THEN 1 ELSE 0 END AS target_pp_4m,

    CASE WHEN a.max_dm_pp_5m>60 OR a.flg_cast_5m=1 OR a.flg_sld_jud_5m=1 OR a.flg_sld_ref_5m=1 OR a.flg_sld_ree_5m=1
    THEN 1 ELSE 0 END AS target_pp_5m,

    CASE WHEN a.max_dm_pp_6m>60 OR a.flg_cast_6m=1 OR a.flg_sld_jud_6m=1 OR a.flg_sld_ref_6m=1 OR a.flg_sld_ree_6m=1
    THEN 1 ELSE 0 END AS target_pp_6m,

    CASE WHEN a.max_dm_pp_7m>60 OR a.flg_cast_7m=1 OR a.flg_sld_jud_7m=1 OR a.flg_sld_ref_7m=1 OR a.flg_sld_ree_7m=1
    THEN 1 ELSE 0 END AS target_pp_7m,

    CASE WHEN a.max_dm_pp_8m>60 OR a.flg_cast_8m=1 OR a.flg_sld_jud_8m=1 OR a.flg_sld_ref_8m=1 OR a.flg_sld_ree_8m=1
    THEN 1 ELSE 0 END AS target_pp_8m,

    CASE WHEN a.max_dm_pp_9m>60 OR a.flg_cast_9m=1 OR a.flg_sld_jud_9m=1 OR a.flg_sld_ref_9m=1 OR a.flg_sld_ree_9m=1
    THEN 1 ELSE 0 END AS target_pp_9m,

    CASE WHEN a.max_dm_pp_10m>60 OR a.flg_cast_10m=1 OR a.flg_sld_jud_10m=1 OR a.flg_sld_ref_10m=1 OR a.flg_sld_ree_10m=1
    THEN 1 ELSE 0 END AS target_pp_10m,

    CASE WHEN a.max_dm_pp_11m>60 OR a.flg_cast_11m=1 OR a.flg_sld_jud_11m=1 OR a.flg_sld_ref_11m=1 OR a.flg_sld_ree_11m=1
    THEN 1 ELSE 0 END AS target_pp_11m,

    CASE WHEN a.max_dm_pp_12m>60 OR a.flg_cast_12m=1 OR a.flg_sld_jud_12m=1 OR a.flg_sld_ref_12m=1 OR a.flg_sld_ree_12m=1
    THEN 1 ELSE 0 END AS target_pp_12m

FROM disc_model_owner.enr_altas_origen_pp_6_retx_ a
) b

-- # ==============================================================================
-- # 11. TABLA 8: Repro inferido (I/M/R/M0 + clasificacion SBS + flags repro)
-- # ==============================================================================
-- # Input: Tabla 7 (altas_origen_pp_7_retx_v)
-- # Join: e_perm_aws.TBL_RCC_PER_ALLSF_MDL (clasificacion deudor SBS)
-- # Nivel mas interno: calcula I_1..I_6, M_1..M_6, R_1..R_6, M0_1..M0_6
-- #   comparando variaciones de saldo PP entre meses consecutivos (7vs6, 8vs7, ..., 12vs11)
-- #   y trae pct_clasif_per/dud/def_m01 del cruce con TBL_RCC_PER_ALLSF_MDL
-- # Nivel medio: calcula flg_repro_inferido_ssff (logica cascada basada en patrones I/M/R/M0)
-- #   y flg_mayor_cpp_u1m (si hay clasificacion deficiente/dudoso/perdida)
-- # Nivel externo: calcula flg_repro_infe_nuevo (repro inferido AND dm_pp_12m entre 0 y 30)
-- # Output: altas_origen_pp_8_retx
-- # ==============================================================================

DROP TABLE disc_model_owner.enr_altas_origen_pp_8_retx
CREATE TABLE disc_model_owner.enr_altas_origen_pp_8_retx AS
    SELECT

        codmes,
        tip_doc,
        key_value,
        sbs_value,
        cod_instit_financiera,
        subproducto,
        desembolso,
        subproducto_,
        flg_swap,
        flg_cima,
        filtro_gest

    ,   edad
    ,   flg_alta_pp

    ,   flg_gh_0m

    ,   sld_pp_0m
    ,   sld_pp_1m
    ,   sld_pp_2m
    ,   sld_pp_3m
    ,   sld_pp_4m
    ,   sld_pp_5m
    ,   sld_pp_6m
    ,   sld_pp_7m
    ,   sld_pp_8m
    ,   sld_pp_9m
    ,   sld_pp_10m
    ,   sld_pp_11m
    ,   sld_pp_12m

    ,   dm_pp_0m
    ,   dm_pp_1m
    ,   dm_pp_2m
    ,   dm_pp_3m
    ,   dm_pp_4m
    ,   dm_pp_5m
    ,   dm_pp_6m
    ,   dm_pp_7m
    ,   dm_pp_8m
    ,   dm_pp_9m
    ,   dm_pp_10m
    ,   dm_pp_11m
    ,   dm_pp_12m

    ,   max_dm_pp_12m
    ,   max_dm_pp_11m
    ,   max_dm_pp_10m
    ,   max_dm_pp_9m
    ,   max_dm_pp_8m
    ,   max_dm_pp_7m
    ,   max_dm_pp_6m
    ,   max_dm_pp_5m
    ,   max_dm_pp_4m
    ,   max_dm_pp_3m
    ,   max_dm_pp_2m
    ,   max_dm_pp_1m

    ,   flg_cast_u24m
    ,   flg_cast_0m
    ,   flg_cast_1m
    ,   flg_cast_2m
    ,   flg_cast_3m
    ,   flg_cast_4m
    ,   flg_cast_5m
    ,   flg_cast_6m
    ,   flg_cast_7m
    ,   flg_cast_8m
    ,   flg_cast_9m
    ,   flg_cast_10m
    ,   flg_cast_11m
    ,   flg_cast_12m

    ,   flg_sld_ref_u6m
    ,   flg_sld_ref_u5m
    ,   flg_sld_ref_u4m
    ,   flg_sld_ref_u3m
    ,   flg_sld_ref_u2m
    ,   flg_sld_ref_u1m

    ,   flg_sld_ref_0m
    ,   flg_sld_ref_1m
    ,   flg_sld_ref_2m
    ,   flg_sld_ref_3m
    ,   flg_sld_ref_4m
    ,   flg_sld_ref_5m
    ,   flg_sld_ref_6m
    ,   flg_sld_ref_7m
    ,   flg_sld_ref_8m
    ,   flg_sld_ref_9m
    ,   flg_sld_ref_10m
    ,   flg_sld_ref_11m
    ,   flg_sld_ref_12m

    ,   flg_sld_ree_u6m
    ,   flg_sld_ree_u5m
    ,   flg_sld_ree_u4m
    ,   flg_sld_ree_u3m
    ,   flg_sld_ree_u2m
    ,   flg_sld_ree_u1m

    ,   flg_sld_ree_0m
    ,   flg_sld_ree_1m
    ,   flg_sld_ree_2m
    ,   flg_sld_ree_3m
    ,   flg_sld_ree_4m
    ,   flg_sld_ree_5m
    ,   flg_sld_ree_6m
    ,   flg_sld_ree_7m
    ,   flg_sld_ree_8m
    ,   flg_sld_ree_9m
    ,   flg_sld_ree_10m
    ,   flg_sld_ree_11m
    ,   flg_sld_ree_12m

    ,   flg_sld_jud_u24m
    ,   flg_sld_jud_0m
    ,   flg_sld_jud_1m
    ,   flg_sld_jud_2m
    ,   flg_sld_jud_3m
    ,   flg_sld_jud_4m
    ,   flg_sld_jud_5m
    ,   flg_sld_jud_6m
    ,   flg_sld_jud_7m
    ,   flg_sld_jud_8m
    ,   flg_sld_jud_9m
    ,   flg_sld_jud_10m
    ,   flg_sld_jud_11m
    ,   flg_sld_jud_12m

    ,   flg_banc_u12m
    ,   dm_sf_0m
    ,   dm_ibk_0m

    ,   flag_1m
    ,   flag_2m
    ,   flag_3m
    ,   flag_4m
    ,   flag_5m
    ,   flag_6m
    ,   flag_7m
    ,   flag_8m
    ,   flag_9m
    ,   flag_10m
    ,   flag_11m
    ,   flag_12m

    ,   n_meses_cont
    ,   performance

    ,   flag_continuo

    ,   flag_continuo_4m
    ,   flag_continuo_2m
    ,   flag_continuo_1m

    ,   flag_reenganche
    ,   flg_indeterminado

    ,   target_pp_1m
    ,   target_pp_2m
    ,   target_pp_3m
    ,   target_pp_4m
    ,   target_pp_5m
    ,   target_pp_6m
    ,   target_pp_7m
    ,   target_pp_8m
    ,   target_pp_9m
    ,   target_pp_10m
    ,   target_pp_11m
    ,   target_pp_12m

    ,   duplicado

    ,   I_1
    ,   I_2
    ,   I_3
    ,   I_4
    ,   I_5
    ,   I_6
    ,   M_1
    ,   M_2
    ,   M_3
    ,   M_4
    ,   M_5
    ,   M_6
    ,   R_1
    ,   R_2
    ,   R_3
    ,   R_4
    ,   R_5
    ,   R_6
    ,   M0_1
    ,   M0_2
    ,   M0_3
    ,   M0_4
    ,   M0_5
    ,   M0_6
    ,   pct_clasif_per_m01
    ,   pct_clasif_dud_m01
    ,   pct_clasif_def_m01
    ,   flg_repro_inferido_ssff
    ,   flg_mayor_cpp_u1m
    ,   CASE WHEN flg_repro_inferido_ssff=1 AND dm_pp_12m BETWEEN 0 AND 30 THEN 1 ELSE 0 END AS flg_repro_infe_nuevo

    FROM
    (
        SELECT

            B.codmes,
            B.tip_doc,
            B.key_value,
            B.sbs_value,
            B.cod_instit_financiera,
            B.subproducto,
            B.desembolso,
            B.subproducto_,
            B.flg_swap,
            B.flg_cima,
            B.filtro_gest

        ,   B.edad
        ,   B.flg_alta_pp

        ,   B.flg_gh_0m
        ,   B.sld_pp_0m
        ,   B.sld_pp_1m
        ,   B.sld_pp_2m
        ,   B.sld_pp_3m
        ,   B.sld_pp_4m
        ,   B.sld_pp_5m
        ,   B.sld_pp_6m
        ,   B.sld_pp_7m
        ,   B.sld_pp_8m
        ,   B.sld_pp_9m
        ,   B.sld_pp_10m
        ,   B.sld_pp_11m
        ,   B.sld_pp_12m
        ,   B.dm_pp_0m
        ,   B.dm_pp_1m
        ,   B.dm_pp_2m
        ,   B.dm_pp_3m
        ,   B.dm_pp_4m
        ,   B.dm_pp_5m
        ,   B.dm_pp_6m
        ,   B.dm_pp_7m
        ,   B.dm_pp_8m
        ,   B.dm_pp_9m
        ,   B.dm_pp_10m
        ,   B.dm_pp_11m
        ,   B.dm_pp_12m

        ,   B.max_dm_pp_12m
        ,   B.max_dm_pp_11m
        ,   B.max_dm_pp_10m
        ,   B.max_dm_pp_9m
        ,   B.max_dm_pp_8m
        ,   B.max_dm_pp_7m
        ,   B.max_dm_pp_6m
        ,   B.max_dm_pp_5m
        ,   B.max_dm_pp_4m
        ,   B.max_dm_pp_3m
        ,   B.max_dm_pp_2m
        ,   B.max_dm_pp_1m

        ,   B.flg_cast_u24m
        ,   B.flg_cast_0m
        ,   B.flg_cast_1m
        ,   B.flg_cast_2m
        ,   B.flg_cast_3m
        ,   B.flg_cast_4m
        ,   B.flg_cast_5m
        ,   B.flg_cast_6m
        ,   B.flg_cast_7m
        ,   B.flg_cast_8m
        ,   B.flg_cast_9m
        ,   B.flg_cast_10m
        ,   B.flg_cast_11m
        ,   B.flg_cast_12m

        ,   B.flg_sld_ref_u6m
        ,   B.flg_sld_ref_u5m
        ,   B.flg_sld_ref_u4m
        ,   B.flg_sld_ref_u3m
        ,   B.flg_sld_ref_u2m
        ,   B.flg_sld_ref_u1m

        ,   B.flg_sld_ref_0m
        ,   B.flg_sld_ref_1m
        ,   B.flg_sld_ref_2m
        ,   B.flg_sld_ref_3m
        ,   B.flg_sld_ref_4m
        ,   B.flg_sld_ref_5m
        ,   B.flg_sld_ref_6m
        ,   B.flg_sld_ref_7m
        ,   B.flg_sld_ref_8m
        ,   B.flg_sld_ref_9m
        ,   B.flg_sld_ref_10m
        ,   B.flg_sld_ref_11m
        ,   B.flg_sld_ref_12m

        ,   B.flg_sld_ree_u6m
        ,   B.flg_sld_ree_u5m
        ,   B.flg_sld_ree_u4m
        ,   B.flg_sld_ree_u3m
        ,   B.flg_sld_ree_u2m
        ,   B.flg_sld_ree_u1m

        ,   B.flg_sld_ree_0m
        ,   B.flg_sld_ree_1m
        ,   B.flg_sld_ree_2m
        ,   B.flg_sld_ree_3m
        ,   B.flg_sld_ree_4m
        ,   B.flg_sld_ree_5m
        ,   B.flg_sld_ree_6m
        ,   B.flg_sld_ree_7m
        ,   B.flg_sld_ree_8m
        ,   B.flg_sld_ree_9m
        ,   B.flg_sld_ree_10m
        ,   B.flg_sld_ree_11m
        ,   B.flg_sld_ree_12m

        ,   B.flg_sld_jud_u24m
        ,   B.flg_sld_jud_0m
        ,   B.flg_sld_jud_1m
        ,   B.flg_sld_jud_2m
        ,   B.flg_sld_jud_3m
        ,   B.flg_sld_jud_4m
        ,   B.flg_sld_jud_5m
        ,   B.flg_sld_jud_6m
        ,   B.flg_sld_jud_7m
        ,   B.flg_sld_jud_8m
        ,   B.flg_sld_jud_9m
        ,   B.flg_sld_jud_10m
        ,   B.flg_sld_jud_11m
        ,   B.flg_sld_jud_12m

        ,   B.flg_banc_u12m
        ,   B.dm_sf_0m
        ,   B.dm_ibk_0m

        ,   B.flag_1m
        ,   B.flag_2m
        ,   B.flag_3m
        ,   B.flag_4m
        ,   B.flag_5m
        ,   B.flag_6m
        ,   B.flag_7m
        ,   B.flag_8m
        ,   B.flag_9m
        ,   B.flag_10m
        ,   B.flag_11m
        ,   B.flag_12m

        ,   B.n_meses_cont
        ,   B.performance
        ,   B.flag_continuo

        ,   B.flag_continuo_4m
        ,   B.flag_continuo_2m
        ,   B.flag_continuo_1m

        ,   B.flag_reenganche
        ,   B.flg_indeterminado

        ,   B.target_pp_1m
        ,   B.target_pp_2m
        ,   B.target_pp_3m
        ,   B.target_pp_4m
        ,   B.target_pp_5m
        ,   B.target_pp_6m
        ,   B.target_pp_7m
        ,   B.target_pp_8m
        ,   B.target_pp_9m
        ,   B.target_pp_10m
        ,   B.target_pp_11m
        ,   B.target_pp_12m
        ,   B.duplicado

        ,   B.I_1
        ,   B.I_2
        ,   B.I_3
        ,   B.I_4
        ,   B.I_5
        ,   B.I_6
        ,   B.M_1
        ,   B.M_2
        ,   B.M_3
        ,   B.M_4
        ,   B.M_5
        ,   B.M_6
        ,   B.R_1
        ,   B.R_2
        ,   B.R_3
        ,   B.R_4
        ,   B.R_5
        ,   B.R_6
        ,   B.M0_1
        ,   B.M0_2
        ,   B.M0_3
        ,   B.M0_4
        ,   B.M0_5
        ,   B.M0_6
        ,   B.pct_clasif_per_m01
        ,   B.pct_clasif_dud_m01
        ,   B.pct_clasif_def_m01
        ,   CASE
                WHEN dm_pp_12m>30 THEN 0
                WHEN R_1+R_2+R_3+R_4+R_5+R_6+
                I_1+I_2+I_3+I_4+I_5+I_6+
                M0_1+M0_2+M0_3+M0_4+M0_5+M0_6=6 THEN 0
                WHEN (M_2+M_3+M_4+M_5+M_6=5 AND R_1=1) OR
                (M_3+M_4+M_5+M_6=4 AND R_2=1) OR
                (M_4+M_5+M_6=3 AND R_3=1) OR
                (M_5+M_6=2 AND R_4=1) OR
                (M_6=1 AND R_5=1 AND dm_pp_12m<=0) THEN 1
                WHEN (M_1+M_2+M_3)=3 OR (M_2+M_3+M_4)=3 OR (M_3+M_4+M_5)=3 OR (M_4+M_5+M_6)=3 THEN 1
                WHEN (M_1+M_2)=2 OR (M_2+M_3)=2 OR (M_3+M_4)=2 OR (M_4+M_5)=2 OR (M_5+M_6)=2 THEN 0
                WHEN (M_1)>0 THEN 1
                WHEN (M_1+M_2+M_3+M_4+M_5+M_6)>0 THEN 0
                ELSE 0 END AS flg_repro_inferido_ssff
        ,   CASE WHEN pct_clasif_def_m01>0 OR pct_clasif_dud_m01>0 OR pct_clasif_per_m01>0 THEN 1 ELSE 0 END AS flg_mayor_cpp_u1m
        FROM
        (
            SELECT

                a.codmes,
                a.tip_doc,
                a.key_value,
                a.sbs_value,
                a.cod_instit_financiera,
                a.subproducto,
                a.desembolso,
                a.subproducto_,
                a.flg_swap,
                a.flg_cima,
                a.filtro_gest

            ,   a.edad
            ,   a.flg_alta_pp

            ,   a.flg_gh_0m
            ,   a.sld_pp_0m
            ,   a.sld_pp_1m
            ,   a.sld_pp_2m
            ,   a.sld_pp_3m
            ,   a.sld_pp_4m
            ,   a.sld_pp_5m
            ,   a.sld_pp_6m
            ,   a.sld_pp_7m
            ,   a.sld_pp_8m
            ,   a.sld_pp_9m
            ,   a.sld_pp_10m
            ,   a.sld_pp_11m
            ,   a.sld_pp_12m
            ,   a.dm_pp_0m
            ,   a.dm_pp_1m
            ,   a.dm_pp_2m
            ,   a.dm_pp_3m
            ,   a.dm_pp_4m
            ,   a.dm_pp_5m
            ,   a.dm_pp_6m
            ,   a.dm_pp_7m
            ,   a.dm_pp_8m
            ,   a.dm_pp_9m
            ,   a.dm_pp_10m
            ,   a.dm_pp_11m
            ,   a.dm_pp_12m

            ,   a.max_dm_pp_12m
            ,   a.max_dm_pp_11m
            ,   a.max_dm_pp_10m
            ,   a.max_dm_pp_9m
            ,   a.max_dm_pp_8m
            ,   a.max_dm_pp_7m
            ,   a.max_dm_pp_6m
            ,   a.max_dm_pp_5m
            ,   a.max_dm_pp_4m
            ,   a.max_dm_pp_3m
            ,   a.max_dm_pp_2m
            ,   a.max_dm_pp_1m

            ,   a.flg_cast_u24m
            ,   a.flg_cast_0m
            ,   a.flg_cast_1m
            ,   a.flg_cast_2m
            ,   a.flg_cast_3m
            ,   a.flg_cast_4m
            ,   a.flg_cast_5m
            ,   a.flg_cast_6m
            ,   a.flg_cast_7m
            ,   a.flg_cast_8m
            ,   a.flg_cast_9m
            ,   a.flg_cast_10m
            ,   a.flg_cast_11m
            ,   a.flg_cast_12m

            ,   a.flg_sld_ref_u6m
            ,   a.flg_sld_ref_u5m
            ,   a.flg_sld_ref_u4m
            ,   a.flg_sld_ref_u3m
            ,   a.flg_sld_ref_u2m
            ,   a.flg_sld_ref_u1m

            ,   a.flg_sld_ref_0m
            ,   a.flg_sld_ref_1m
            ,   a.flg_sld_ref_2m
            ,   a.flg_sld_ref_3m
            ,   a.flg_sld_ref_4m
            ,   a.flg_sld_ref_5m
            ,   a.flg_sld_ref_6m
            ,   a.flg_sld_ref_7m
            ,   a.flg_sld_ref_8m
            ,   a.flg_sld_ref_9m
            ,   a.flg_sld_ref_10m
            ,   a.flg_sld_ref_11m
            ,   a.flg_sld_ref_12m

            ,   a.flg_sld_ree_u6m
            ,   a.flg_sld_ree_u5m
            ,   a.flg_sld_ree_u4m
            ,   a.flg_sld_ree_u3m
            ,   a.flg_sld_ree_u2m
            ,   a.flg_sld_ree_u1m

            ,   a.flg_sld_ree_0m
            ,   a.flg_sld_ree_1m
            ,   a.flg_sld_ree_2m
            ,   a.flg_sld_ree_3m
            ,   a.flg_sld_ree_4m
            ,   a.flg_sld_ree_5m
            ,   a.flg_sld_ree_6m
            ,   a.flg_sld_ree_7m
            ,   a.flg_sld_ree_8m
            ,   a.flg_sld_ree_9m
            ,   a.flg_sld_ree_10m
            ,   a.flg_sld_ree_11m
            ,   a.flg_sld_ree_12m

            ,   a.flg_sld_jud_u24m
            ,   a.flg_sld_jud_0m
            ,   a.flg_sld_jud_1m
            ,   a.flg_sld_jud_2m
            ,   a.flg_sld_jud_3m
            ,   a.flg_sld_jud_4m
            ,   a.flg_sld_jud_5m
            ,   a.flg_sld_jud_6m
            ,   a.flg_sld_jud_7m
            ,   a.flg_sld_jud_8m
            ,   a.flg_sld_jud_9m
            ,   a.flg_sld_jud_10m
            ,   a.flg_sld_jud_11m
            ,   a.flg_sld_jud_12m

            ,   a.flg_banc_u12m
            ,   a.dm_sf_0m
            ,   a.dm_ibk_0m

            ,   a.flag_1m
            ,   a.flag_2m
            ,   a.flag_3m
            ,   a.flag_4m
            ,   a.flag_5m
            ,   a.flag_6m
            ,   a.flag_7m
            ,   a.flag_8m
            ,   a.flag_9m
            ,   a.flag_10m
            ,   a.flag_11m
            ,   a.flag_12m

            ,   a.n_meses_cont
            ,   a.performance
            ,   a.flag_continuo

            ,   a.flag_continuo_4m
            ,   a.flag_continuo_2m
            ,   a.flag_continuo_1m

            ,   a.flag_reenganche
            ,   a.flg_indeterminado

            ,   a.target_pp_1m
            ,   a.target_pp_2m
            ,   a.target_pp_3m
            ,   a.target_pp_4m
            ,   a.target_pp_5m
            ,   a.target_pp_6m
            ,   a.target_pp_7m
            ,   a.target_pp_8m
            ,   a.target_pp_9m
            ,   a.target_pp_10m
            ,   a.target_pp_11m
            ,   a.target_pp_12m

            ,   a.duplicado

            ,   CASE WHEN (a.sld_pp_7m - a.sld_pp_6m)>10 THEN 1 ELSE 0 END AS I_1
            ,   CASE WHEN (a.sld_pp_8m - a.sld_pp_7m)>10 THEN 1 ELSE 0 END AS I_2
            ,   CASE WHEN (a.sld_pp_9m - a.sld_pp_8m)>10 THEN 1 ELSE 0 END AS I_3
            ,   CASE WHEN (a.sld_pp_10m - a.sld_pp_9m)>10 THEN 1 ELSE 0 END AS I_4
            ,   CASE WHEN (a.sld_pp_11m - a.sld_pp_10m)>10 THEN 1 ELSE 0 END AS I_5
            ,   CASE WHEN (a.sld_pp_12m - a.sld_pp_11m)>10 THEN 1 ELSE 0 END AS I_6

            ,   CASE WHEN ABS(a.sld_pp_7m - a.sld_pp_6m)<=10 AND (a.sld_pp_7m+a.sld_pp_6m)>0 THEN 1 ELSE 0 END AS M_1
            ,   CASE WHEN ABS(a.sld_pp_8m - a.sld_pp_7m)<=10 AND (a.sld_pp_8m+a.sld_pp_7m)>0 THEN 1 ELSE 0 END AS M_2
            ,   CASE WHEN ABS(a.sld_pp_9m - a.sld_pp_8m)<=10 AND (a.sld_pp_9m+a.sld_pp_8m)>0 THEN 1 ELSE 0 END AS M_3
            ,   CASE WHEN ABS(a.sld_pp_10m - a.sld_pp_9m)<=10 AND (a.sld_pp_10m+a.sld_pp_9m)>0 THEN 1 ELSE 0 END AS M_4
            ,   CASE WHEN ABS(a.sld_pp_11m - a.sld_pp_10m)<=10 AND (a.sld_pp_11m+a.sld_pp_10m)>0 THEN 1 ELSE 0 END AS M_5
            ,   CASE WHEN ABS(a.sld_pp_12m - a.sld_pp_11m)<=10 AND (a.sld_pp_12m+a.sld_pp_11m)>0 THEN 1 ELSE 0 END AS M_6

            ,   CASE WHEN (a.sld_pp_7m - a.sld_pp_6m)<-10 THEN 1 ELSE 0 END AS R_1
            ,   CASE WHEN (a.sld_pp_8m - a.sld_pp_7m)<-10 THEN 1 ELSE 0 END AS R_2
            ,   CASE WHEN (a.sld_pp_9m - a.sld_pp_8m)<-10 THEN 1 ELSE 0 END AS R_3
            ,   CASE WHEN (a.sld_pp_10m - a.sld_pp_9m)<-10 THEN 1 ELSE 0 END AS R_4
            ,   CASE WHEN (a.sld_pp_11m - a.sld_pp_10m)<-10 THEN 1 ELSE 0 END AS R_5
            ,   CASE WHEN (a.sld_pp_12m - a.sld_pp_11m)<-10 THEN 1 ELSE 0 END AS R_6

            ,   CASE WHEN (a.sld_pp_7m + a.sld_pp_6m)=0 THEN 1 ELSE 0 END AS M0_1
            ,   CASE WHEN (a.sld_pp_8m + a.sld_pp_7m)=0 THEN 1 ELSE 0 END AS M0_2
            ,   CASE WHEN (a.sld_pp_9m + a.sld_pp_8m)=0 THEN 1 ELSE 0 END AS M0_3
            ,   CASE WHEN (a.sld_pp_10m + a.sld_pp_9m)=0 THEN 1 ELSE 0 END AS M0_4
            ,   CASE WHEN (a.sld_pp_11m + a.sld_pp_10m)=0 THEN 1 ELSE 0 END AS M0_5
            ,   CASE WHEN (a.sld_pp_12m + a.sld_pp_11m)=0 THEN 1 ELSE 0 END AS M0_6

            ,   l.pct_clasif_per_m01
            ,   l.pct_clasif_dud_m01
            ,   l.pct_clasif_def_m01

            FROM disc_model_owner.enr_altas_origen_pp_7_retx_v a
            LEFT JOIN e_perm_aws.TBL_RCC_PER_ALLSF_MDL l
                ON CAST(l.codmes AS INT) = CAST((DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '2' MONTH,'%Y%m')) AS INT)
            AND a.key_value = l.key_value AND a.tip_doc=TRIM(l.tip_doc)
        )B
    )

-- # ==============================================================================
-- # 12. TB1_RET: Score + tipo_cliente (dsc_flg_malo) + WOE variables
-- # ==============================================================================
-- # Tabla consolidada principal. Junta altas_origen_pp_8_retx con:
-- #   - e_perm_aws.scr_origenapp1_rsk (B - modelo reentrenado, datos desde 202303)
-- #     para obtener score, pd_ree = (1000 - puntuacion) / 1000, y variables WOE
-- #   - e_perm_aws.scr_origenapp_rsk (C - modelo original)
-- #     para obtener pd = (1000 - puntuacion) / 1000
-- # Se genera la clasificacion tipo_cliente (dsc_flg_malo_01m..12m) como
-- # cascada de CASE que determina el motivo de exclusion o si es BUENO/MALO.
-- # Segmento fijo: 'global'
-- # Output: disc_model_owner.TB_ORIG_PP_RET_g6_vc_TB1
-- # ==============================================================================

DROP TABLE disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc_TB1
CREATE TABLE disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc_TB1 AS
SELECT
    A.codmes
,   A.tip_doc
,   A.key_value AS id_value
,   A.sbs_value
,   A.cod_instit_financiera
,   A.subproducto
,   A.desembolso
,   A.subproducto_
,   A.flg_swap
,   A.flg_cima
,   A.filtro_gest
,   'global' AS segmento

,   B.puntuacion AS score
,   (1000.00 - B.puntuacion) / 1000.00 AS pd_ree
,   (1000.00 - C.puntuacion) / 1000.00 AS pd

    /* ---------- Flags desde tabla 8 ---------- */
,   A.flg_gh_0m

,   A.flg_cast_0m
,   A.flg_cast_1m
,   A.flg_cast_2m
,   A.flg_cast_3m
,   A.flg_cast_4m
,   A.flg_cast_5m
,   A.flg_cast_6m
,   A.flg_cast_7m
,   A.flg_cast_8m
,   A.flg_cast_9m
,   A.flg_cast_10m
,   A.flg_cast_11m
,   A.flg_cast_12m

,   A.flg_sld_ree_0m
,   A.flg_sld_ree_1m
,   A.flg_sld_ree_2m
,   A.flg_sld_ree_3m
,   A.flg_sld_ree_4m
,   A.flg_sld_ree_5m
,   A.flg_sld_ree_6m
,   A.flg_sld_ree_7m
,   A.flg_sld_ree_8m
,   A.flg_sld_ree_9m
,   A.flg_sld_ree_10m
,   A.flg_sld_ree_11m
,   A.flg_sld_ree_12m

,   A.flg_sld_ref_0m
,   A.flg_sld_ref_1m
,   A.flg_sld_ref_2m
,   A.flg_sld_ref_3m
,   A.flg_sld_ref_4m
,   A.flg_sld_ref_5m
,   A.flg_sld_ref_6m
,   A.flg_sld_ref_7m
,   A.flg_sld_ref_8m
,   A.flg_sld_ref_9m
,   A.flg_sld_ref_10m
,   A.flg_sld_ref_11m
,   A.flg_sld_ref_12m

,   A.flg_sld_jud_0m
,   A.flg_sld_jud_1m
,   A.flg_sld_jud_2m
,   A.flg_sld_jud_3m
,   A.flg_sld_jud_4m
,   A.flg_sld_jud_5m
,   A.flg_sld_jud_6m
,   A.flg_sld_jud_7m
,   A.flg_sld_jud_8m
,   A.flg_sld_jud_9m
,   A.flg_sld_jud_10m
,   A.flg_sld_jud_11m
,   A.flg_sld_jud_12m

,   A.flg_mayor_cpp_u1m
,   A.flg_banc_u12m
,   A.flg_sld_jud_u24m
,   A.flg_cast_u24m

,   A.flg_sld_ref_u6m
,   A.flg_sld_ref_u5m
,   A.flg_sld_ref_u4m
,   A.flg_sld_ref_u3m
,   A.flg_sld_ref_u2m
,   A.flg_sld_ref_u1m

,   A.flg_sld_ree_u6m
,   A.flg_sld_ree_u5m
,   A.flg_sld_ree_u4m
,   A.flg_sld_ree_u3m
,   A.flg_sld_ree_u2m
,   A.flg_sld_ree_u1m

,   A.flag_reenganche
,   A.flg_indeterminado
,   A.flag_continuo
,   A.flag_continuo_4m
,   A.flag_continuo_2m
,   A.flag_continuo_1m
,   A.flg_repro_infe_nuevo
,   A.flg_alta_pp

    /* ---------- Targets ---------- */
,   A.target_pp_1m  AS flg_target_pp_1m
,   A.target_pp_2m  AS flg_target_pp_2m
,   A.target_pp_3m  AS flg_target_pp_3m
,   A.target_pp_4m  AS flg_target_pp_4m
,   A.target_pp_5m  AS flg_target_pp_5m
,   A.target_pp_6m  AS flg_target_pp_6m
,   A.target_pp_7m  AS flg_target_pp_7m
,   A.target_pp_8m  AS flg_target_pp_8m
,   A.target_pp_9m  AS flg_target_pp_9m
,   A.target_pp_10m AS flg_target_pp_10m
,   A.target_pp_11m AS flg_target_pp_11m
,   A.target_pp_12m AS flg_target_pp_12m

    /* ================================================================
       dsc_flg_malo_01m  (mes 1 - sin INSUFICIENTE, sin CONTINUO)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_1m, -99999)          = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_1m, -99999)          = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_01m

    /* ================================================================
       dsc_flg_malo_02m  (mes 2 - sin INSUFICIENTE, con CONTINUO_1m)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.flag_continuo_1m, -99999)      = 0 THEN 'CONTINUO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_2m, -99999)          = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_2m, -99999)          = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_02m

    /* ================================================================
       dsc_flg_malo_03m  (mes 3 - INSUFICIENTE perf<3, CONTINUO_1m)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.performance, -99999)           < 3 THEN 'INSUFICIENTE'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.flag_continuo_1m, -99999)      = 0 THEN 'CONTINUO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_3m, -99999)          = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_3m, -99999)          = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_03m

    /* ================================================================
       dsc_flg_malo_04m  (mes 4 - INSUFICIENTE perf<3, CONTINUO_2m)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.performance, -99999)           < 3 THEN 'INSUFICIENTE'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.flag_continuo_2m, -99999)      = 0 THEN 'CONTINUO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_4m, -99999)          = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_4m, -99999)          = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_04m

    /* ================================================================
       dsc_flg_malo_05m  (mes 5 - INSUFICIENTE perf<3, CONTINUO_2m)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.performance, -99999)           < 3 THEN 'INSUFICIENTE'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.flag_continuo_2m, -99999)      = 0 THEN 'CONTINUO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_5m, -99999)          = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_5m, -99999)          = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_05m

    /* ================================================================
       dsc_flg_malo_06m  (mes 6 - INSUFICIENTE perf<3, CONTINUO_2m)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.performance, -99999)           < 3 THEN 'INSUFICIENTE'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.flag_continuo_2m, -99999)      = 0 THEN 'CONTINUO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_6m, -99999)          = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_6m, -99999)          = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_06m

    /* ================================================================
       dsc_flg_malo_07m  (mes 7 - INSUFICIENTE perf<6, CONTINUO_4m)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.performance, -99999)           < 6 THEN 'INSUFICIENTE'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.flag_continuo_4m, -99999)      = 0 THEN 'CONTINUO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_7m, -99999)          = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_7m, -99999)          = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_07m

    /* ================================================================
       dsc_flg_malo_08m  (mes 8 - INSUFICIENTE perf<6, CONTINUO_4m)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.performance, -99999)           < 6 THEN 'INSUFICIENTE'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.flag_continuo_4m, -99999)      = 0 THEN 'CONTINUO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_8m, -99999)          = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_8m, -99999)          = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_08m

    /* ================================================================
       dsc_flg_malo_09m  (mes 9 - INSUFICIENTE perf<6, CONTINUO_4m)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.performance, -99999)           < 6 THEN 'INSUFICIENTE'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.flag_continuo_4m, -99999)      = 0 THEN 'CONTINUO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_9m, -99999)          = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_9m, -99999)          = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_09m

    /* ================================================================
       dsc_flg_malo_10m  (mes 10 - INSUFICIENTE perf<6, CONTINUO flag_continuo)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.performance, -99999)           < 6 THEN 'INSUFICIENTE'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.flag_continuo, -99999)         = 0 THEN 'CONTINUO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_10m, -99999)         = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_10m, -99999)         = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_10m

    /* ================================================================
       dsc_flg_malo_11m  (mes 11 - INSUFICIENTE perf<6, CONTINUO flag_continuo)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.performance, -99999)           < 6 THEN 'INSUFICIENTE'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.flag_continuo, -99999)         = 0 THEN 'CONTINUO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_11m, -99999)         = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_11m, -99999)         = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_11m

    /* ================================================================
       dsc_flg_malo_12m  (mes 12 - INSUFICIENTE perf<6, CONTINUO flag_continuo)
       ================================================================ */
,   CASE
        WHEN COALESCE(A.flg_gh_0m, -99999)           = 1 THEN 'GARANTIA_HIPOTECARIA'
        WHEN COALESCE(A.edad, -99999) < 21 OR COALESCE(A.edad, -99999) > 75 THEN 'FLAG_EDAD'
        WHEN COALESCE(A.sld_pp_0m, -99999) < 3000 OR COALESCE(A.sld_pp_0m, -99999) > 250000 THEN 'SALDO_PP'
        WHEN COALESCE(A.dm_pp_0m, -99999)             > 0 THEN 'ATRASO_ORIGEN'
        WHEN COALESCE(A.flg_cast_0m, -99999)          = 1 THEN 'CASTIGO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ree_0m, -99999)       = 1 THEN 'REESTRUCTURADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_ref_0m, -99999)       = 1 THEN 'REFINANCIADO_ORIGEN'
        WHEN COALESCE(A.flg_sld_jud_0m, -99999)       = 1 THEN 'JUDICIAL_ORIGEN'
        WHEN COALESCE(A.flg_mayor_cpp_u1m, -99999)    = 1 THEN 'CLASIFICACION_MAYOR_CPP'
        WHEN COALESCE(A.flg_banc_u12m, -99999)        = 0 THEN 'BANCARIZADO'
        WHEN COALESCE(A.performance, -99999)           < 6 THEN 'INSUFICIENTE'
        WHEN COALESCE(A.flg_sld_jud_u24m, -99999)     = 1 THEN 'JUDICIALES_U24M'
        WHEN COALESCE(A.flg_cast_u24m, -99999)        = 1 THEN 'CASTIGADO_U24M'
        WHEN COALESCE(A.flg_sld_ref_u6m, -99999)      = 1 THEN 'REFINANCIADOS_U6M'
        WHEN COALESCE(A.flg_sld_ree_u6m, -99999)      = 1 THEN 'REESTRUCTURADOS_U6M'
        WHEN COALESCE(A.flag_reenganche, -99999)       = 1 THEN 'REENGANCHE'
        WHEN COALESCE(A.flg_indeterminado, -99999)     = 1 THEN 'INDETERMINADO'
        WHEN COALESCE(A.flag_continuo, -99999)         = 0 THEN 'CONTINUO'
        WHEN COALESCE(A.cod_instit_financiera, '-99999') = '00004' THEN 'ENTIDAD_FINANCIERA'
        WHEN COALESCE(A.duplicado, -99999)             > 1 THEN 'DUPLICADO'
        WHEN COALESCE(A.flg_repro_infe_nuevo, -99999) = 1 THEN 'REPRO_INFERIDO'
        WHEN COALESCE(A.target_pp_12m, -99999)         = 0 THEN 'BUENO'
        WHEN COALESCE(A.target_pp_12m, -99999)         = 1 THEN 'MALO'
        ELSE 'OTROS'
    END AS dsc_flg_malo_12m

--     /* ---------- Variables WOE desde score reentrenado (tabla B: scr_origenapp1_rsk) ---------- */
--     /* --- INT --- */
-- ,   CAST(B.woe_segmentacion_gdp AS INT) AS woe_segmentacion_gdp
-- ,   CAST(B.woe_ant_essalud AS INT) AS woe_ant_essalud
-- ,   CAST(B.woe_antig_profesional AS INT) AS woe_antig_profesional
-- ,   CAST(B.woe_num_inmuebles AS INT) AS woe_num_inmuebles
-- ,   CAST(B.woe_cta_decre_total_12m AS INT) AS woe_cta_decre_total_12m
-- ,   CAST(B.woe_lvl_edu_poten_open AS INT) AS woe_lvl_edu_poten_open
-- ,   CAST(B.woe_nro_titulo_prof AS INT) AS woe_nro_titulo_prof
-- ,   CAST(B.woe_region_cat AS INT) AS woe_region_cat
-- ,   CAST(B.woe_max_dmribk06m AS INT) AS woe_max_dmribk06m
-- ,   CAST(B.woe_genero AS INT) AS woe_genero
--     /* --- DOUBLE --- */
-- ,   CAST(B.woe_prm_usotc_ssff12m AS DOUBLE) AS woe_prm_usotc_ssff12m
-- ,   CAST(B.woe_prm_ddatelc12m_2 AS DOUBLE) AS woe_prm_ddatelc12m_2
-- ,   CAST(B.woe_rat_nroentidm01m24 AS DOUBLE) AS woe_rat_nroentidm01m24
-- ,   CAST(B.woe_ratio_saldo_rt_t1_t12 AS DOUBLE) AS woe_ratio_saldo_rt_t1_t12
-- ,   CAST(B.woe_ant_ult_prod_allsf AS DOUBLE) AS woe_ant_ult_prod_allsf
-- ,   CAST(B.woe_min_sldtotfinpr12m AS DOUBLE) AS woe_min_sldtotfinpr12m
-- ,   CAST(B.woe_prm_datraso24m AS DOUBLE) AS woe_prm_datraso24m
-- ,   CAST(B.woe_desv_datraso_rd_u1a AS DOUBLE) AS woe_desv_datraso_rd_u1a
-- ,   CAST(B.woe_max_slddispefpnj_u3m AS DOUBLE) AS woe_max_slddispefpnj_u3m
-- ,   CAST(B.woe_beta_sldp_u1a AS DOUBLE) AS woe_beta_sldp_u1a
-- ,   CAST(B.woe_mdn_dcr_sld_tc_6m AS DOUBLE) AS woe_mdn_dcr_sld_tc_6m
-- ,   CAST(B.woe_beta_sldtctot_u1a AS DOUBLE) AS woe_beta_sldtctot_u1a
-- ,   CAST(B.woe_prom_salvig_pp_rccsf_06m AS DOUBLE) AS woe_prom_salvig_pp_rccsf_06m
-- ,   CAST(B.woe_min_sld_prm_pas_safp_6m AS DOUBLE) AS woe_min_sld_prm_pas_safp_6m
-- ,   CAST(B.woe_prm_ratdispefpnj_u1a AS DOUBLE) AS woe_prm_ratdispefpnj_u1a
-- ,   CAST(B.woe_prm_pctsldentprinc24m AS DOUBLE) AS woe_prm_pctsldentprinc24m
-- ,   CAST(B.woe_mdn_dec_sld_tt_3i_12m AS DOUBLE) AS woe_mdn_dec_sld_tt_3i_12m
-- ,   CAST(B.woe_rat_sld_prm_6m_12m AS DOUBLE) AS woe_rat_sld_prm_6m_12m
-- ,   CAST(B.woe_cre_salvig_tc_rccsf_m12 AS DOUBLE) AS woe_cre_salvig_tc_rccsf_m12
-- ,   CAST(B.woe_dsv_entidadesdistrdlineatc_u1a AS DOUBLE) AS woe_dsv_entidadesdistrdlineatc_u1a
-- ,   CAST(B.woe_saldo_prom_tot_activo AS DOUBLE) AS woe_saldo_prom_tot_activo
--     /* --- STRING (VARCHAR) --- */
-- ,   B.woe_id_far_estab_frec_3m
-- ,   B.woe_min_rubro_grifos_pos_12m
-- ,   B.woe_mnt_far_ticket_prm_cat_6m
-- ,   B.woe_id_spsa_idestab_frec_3m
-- ,   B.woe_prm_rubro_resta_pos_6m
-- ,   B.woe_max_rubro_grifos_pos_12m
-- ,   B.woe_max_mto_far_marca_cat_6m

    /* ---------- Columnas adicionales desde A ---------- */
,   A.edad
,   A.performance
,   A.duplicado

,   A.dm_pp_0m
,   A.dm_pp_1m
,   A.dm_pp_2m
,   A.dm_pp_3m
,   A.dm_pp_4m
,   A.dm_pp_5m
,   A.dm_pp_6m
,   A.dm_pp_7m
,   A.dm_pp_8m
,   A.dm_pp_9m
,   A.dm_pp_10m
,   A.dm_pp_11m
,   A.dm_pp_12m

,   A.max_dm_pp_1m
,   A.max_dm_pp_2m
,   A.max_dm_pp_3m
,   A.max_dm_pp_4m
,   A.max_dm_pp_5m
,   A.max_dm_pp_6m
,   A.max_dm_pp_7m
,   A.max_dm_pp_8m
,   A.max_dm_pp_9m
,   A.max_dm_pp_10m
,   A.max_dm_pp_11m
,   A.max_dm_pp_12m

,   CAST(A.sld_pp_0m  AS DOUBLE) AS sld_pp_0m
,   CAST(A.sld_pp_1m  AS DOUBLE) AS sld_pp_1m
,   CAST(A.sld_pp_2m  AS DOUBLE) AS sld_pp_2m
,   CAST(A.sld_pp_3m  AS DOUBLE) AS sld_pp_3m
,   CAST(A.sld_pp_4m  AS DOUBLE) AS sld_pp_4m
,   CAST(A.sld_pp_5m  AS DOUBLE) AS sld_pp_5m
,   CAST(A.sld_pp_6m  AS DOUBLE) AS sld_pp_6m
,   CAST(A.sld_pp_7m  AS DOUBLE) AS sld_pp_7m
,   CAST(A.sld_pp_8m  AS DOUBLE) AS sld_pp_8m
,   CAST(A.sld_pp_9m  AS DOUBLE) AS sld_pp_9m
,   CAST(A.sld_pp_10m AS DOUBLE) AS sld_pp_10m
,   CAST(A.sld_pp_11m AS DOUBLE) AS sld_pp_11m
,   CAST(A.sld_pp_12m AS DOUBLE) AS sld_pp_12m
, D.probabilidad AS pd_vc_raw
FROM disc_model_owner.ENR_altas_origen_pp_8_retx A
LEFT JOIN e_perm_aws.scr_origenapp1_rsk B
    ON  CAST(A.codmes AS INT) = CAST(B.cod_mes AS INT) -- tabla B usa cod_mes, no codmes
    AND A.key_value = B.key_value
    AND CAST(COALESCE(NULLIF(A.tip_doc, ''), '99') AS integer) = CAST(B.cod_tip_doc AS integer) -- tabla B usa cod_tip_doc, no tip_doc
LEFT JOIN e_perm_aws.scr_origenapp_rsk C
    ON  CAST(A.codmes AS INT) = CAST(C.codmes AS INT)
    AND A.key_value = C.key_value
    AND CAST(COALESCE(NULLIF(A.tip_doc, ''), '99') AS integer) = CAST(C.tip_doc AS integer)

-- PD VISION CLIENTE    
LEFT JOIN d_perm_aws.scr_vcadmbnk_final_hist_rsk D -- Info: 202311 - 202608.
        ON CAST(A.codmes AS INT) = CAST(D.codmes AS INT)
        AND CAST(COALESCE(NULLIF(A.tip_doc, ''), '99') AS integer) = CAST(COALESCE(NULLIF(D.cod_tip_doc, ''), '99') AS integer)
        AND A.key_value = D.key_value

-- # ==============================================================================
-- # 13. PO FINAL: 
-- # ==============================================================================
DROP TABLE disc_model_owner.enr_origenpp;
CREATE TABLE disc_model_owner.enr_origenpp AS
SELECT
    codmes,
    tip_doc,
    id_value,
    sbs_value,
    cod_instit_financiera,
    
    -- Flags y Clasificaciones de Producto
    CASE WHEN cod_instit_financiera = '00002' THEN 1 ELSE 0 END AS flg_ibk,
    CASE 
        WHEN subproducto_ = '5.P FACIL' THEN 'PP_FACIL'
        WHEN subproducto_ = '2.CD'      THEN 'PP_CD'
    END AS sub_producto,

    -- Saldos PP (1M - 12M)
    sld_pp_1m,
    sld_pp_2m,
    sld_pp_3m,
    sld_pp_4m,
    sld_pp_5m,
    sld_pp_6m,
    sld_pp_7m,
    sld_pp_8m,
    sld_pp_9m,
    sld_pp_10m,
    sld_pp_11m,
    sld_pp_12m,

    -- Flags Estado Malo (01M - 12M)
    dsc_flg_malo_01m,
    dsc_flg_malo_02m,
    dsc_flg_malo_03m,
    dsc_flg_malo_04m,
    dsc_flg_malo_05m,
    dsc_flg_malo_06m,
    dsc_flg_malo_07m,
    dsc_flg_malo_08m,
    dsc_flg_malo_09m,
    dsc_flg_malo_10m,
    dsc_flg_malo_11m,
    dsc_flg_malo_12m,

    CASE WHEN dsc_flg_malo_12m NOT IN (
            'GARANTIA_HIPOTECARIA', 'SALDO_PP'
        ) THEN 1 
        ELSE 0 
    END AS flg_calib,

    CASE 
        -- Marca Clean
        WHEN dsc_flg_malo_12m IN (
            'BUENO', 'MALO', 'INDETERMINADO',
            'INSUFICIENTE', 'REENGANCHE',
            'REPRO_INFERIDO', 'CONTINUO'
        ) THEN 1 
        
        -- Fuera del Alcance
        WHEN dsc_flg_malo_12m IN (
            'GARANTIA_HIPOTECARIA', 'SALDO_PP'
        ) THEN 99
        
        -- Marca Dirty
        ELSE 0 

    END AS flg_clean,

-- TARGET 01M
    CASE
        WHEN codmes <= 202606 THEN
            CASE
                
                WHEN max_dm_pp_1m > 60
                  OR flg_cast_1m = 1
                  OR flg_sld_jud_1m = 1
                  OR flg_sld_ref_1m = 1
                  OR flg_sld_ree_1m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_01m,

    -- TARGET 02M
    CASE
        WHEN codmes <= 202605 THEN
            CASE
                
                WHEN max_dm_pp_2m > 60
                  OR flg_cast_2m = 1
                  OR flg_sld_jud_2m = 1
                  OR flg_sld_ref_2m = 1
                  OR flg_sld_ree_2m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_02m,

    -- TARGET 03M
    CASE
        WHEN codmes <= 202604 THEN
            CASE
                
                WHEN max_dm_pp_3m > 60
                  OR flg_cast_3m = 1
                  OR flg_sld_jud_3m = 1
                  OR flg_sld_ref_3m = 1
                  OR flg_sld_ree_3m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_03m,

    -- TARGET 04M
    CASE
        WHEN codmes <= 202603 THEN
            CASE
                
                WHEN max_dm_pp_4m > 60
                  OR flg_cast_4m = 1
                  OR flg_sld_jud_4m = 1
                  OR flg_sld_ref_4m = 1
                  OR flg_sld_ree_4m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_04m,

    -- TARGET 05M
    CASE
        WHEN codmes <= 202602 THEN
            CASE
                
                WHEN max_dm_pp_5m > 60
                  OR flg_cast_5m = 1
                  OR flg_sld_jud_5m = 1
                  OR flg_sld_ref_5m = 1
                  OR flg_sld_ree_5m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_05m,

    -- TARGET 06M
    CASE
        WHEN codmes <= 202601 THEN
            CASE
                
                WHEN max_dm_pp_6m > 60
                  OR flg_cast_6m = 1
                  OR flg_sld_jud_6m = 1
                  OR flg_sld_ref_6m = 1
                  OR flg_sld_ree_6m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_06m,

    -- TARGET 07M
    CASE
        WHEN codmes <= 202512 THEN
            CASE
                
                WHEN max_dm_pp_7m > 60
                  OR flg_cast_7m = 1
                  OR flg_sld_jud_7m = 1
                  OR flg_sld_ref_7m = 1
                  OR flg_sld_ree_7m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_07m,

    -- TARGET 08M
    CASE
        WHEN codmes <= 202511 THEN
            CASE
                
                WHEN max_dm_pp_8m > 60
                  OR flg_cast_8m = 1
                  OR flg_sld_jud_8m = 1
                  OR flg_sld_ref_8m = 1
                  OR flg_sld_ree_8m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_08m,

    -- TARGET 09M
    CASE
        WHEN codmes <= 202510 THEN
            CASE
                
                WHEN max_dm_pp_9m > 60
                  OR flg_cast_9m = 1
                  OR flg_sld_jud_9m = 1
                  OR flg_sld_ref_9m = 1
                  OR flg_sld_ree_9m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_09m,

    -- TARGET 10M
    CASE
        WHEN codmes <= 202509 THEN
            CASE
                
                WHEN max_dm_pp_10m > 60
                  OR flg_cast_10m = 1
                  OR flg_sld_jud_10m = 1
                  OR flg_sld_ref_10m = 1
                  OR flg_sld_ree_10m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_10m,

    -- TARGET 11M
    CASE
        WHEN codmes <= 202508 THEN
            CASE
                
                WHEN max_dm_pp_11m > 60
                  OR flg_cast_11m = 1
                  OR flg_sld_jud_11m = 1
                  OR flg_sld_ref_11m = 1
                  OR flg_sld_ree_11m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_11m,

    -- TARGET 12M
    CASE
        WHEN codmes <= 202507 THEN
            CASE
                
                WHEN max_dm_pp_12m > 60
                  OR flg_cast_12m = 1
                  OR flg_sld_jud_12m = 1
                  OR flg_sld_ref_12m = 1
                  OR flg_sld_ree_12m = 1
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_12m,

    flg_cast_12m,
    flg_sld_ree_12m,
    flg_sld_ref_12m,
    flg_sld_jud_12m,
    max_dm_pp_12m,

    -- -- Target a 12M para todos


    -- CASE
    --     WHEN codmes <= 202507 THEN
    --         CASE
    --             WHEN max_dm_pp_12m > 60
    --               OR flg_cast_12m = 1
    --               OR flg_sld_jud_12m = 1
    --               OR flg_sld_ref_12m = 1
    --               OR flg_sld_ree_12m = 1
    --             THEN 1
    --             ELSE 0
    --         END
    --     ELSE NULL
    -- END AS flg_target_pp_12m,


    -- Métrica PD VC
    pd_vc_raw as pd_raw,
    CASE WHEN pd_vc_raw IS NOT NULL THEN 1 ELSE 0 END AS flg_pd_raw

FROM disc_model_owner.ENR_TB_ORIG_PP_RET_g6_vc_TB1 
WHERE codmes BETWEEN 201901 AND 202607
  AND tip_doc = '1'
  AND duplicado = 1
  AND (
        (cod_instit_financiera = '00002' AND subproducto_ IN ('5.P FACIL', '2.CD'))
        OR cod_instit_financiera <> '00002'
      )
  AND cast(flg_cima AS int) = 0
  AND cast(flg_swap AS int) = 0;



-- -- ==============================================================================================
-- -- CUBO 
-- SELECT 
--     codmes,
--     CASE dsc_flg_malo_12m
--         WHEN 'GARANTIA_HIPOTECARIA'      THEN '01_GARANTIA_HIPOTECARIA'
--         WHEN 'FLAG_EDAD'                 THEN '02_FLAG_EDAD'
--         WHEN 'SALDO_PP'                  THEN '03_SALDO_PP'
--         WHEN 'ATRASO_ORIGEN'             THEN '04_ATRASO_ORIGEN'
--         WHEN 'CASTIGO_ORIGEN'            THEN '05_CASTIGO_ORIGEN'
--         WHEN 'REESTRUCTURADO_ORIGEN'     THEN '06_REESTRUCTURADO_ORIGEN'
--         WHEN 'REFINANCIADO_ORIGEN'       THEN '07_REFINANCIADO_ORIGEN'
--         WHEN 'JUDICIAL_ORIGEN'           THEN '08_JUDICIAL_ORIGEN'
--         WHEN 'CLASIFICACION_MAYOR_CPP'  THEN '09_CLASIFICACION_MAYOR_CPP'
--         WHEN 'BANCARIZADO'               THEN '10_BANCARIZADO'
--         WHEN 'INSUFICIENTE'              THEN '11_INSUFICIENTE'
--         WHEN 'JUDICIALES_U24M'           THEN '12_JUDICIALES_U24M'
--         WHEN 'CASTIGADO_U24M'            THEN '13_CASTIGADO_U24M'
--         WHEN 'REFINANCIADOS_U6M'         THEN '14_REFINANCIADOS_U6M'
--         WHEN 'REESTRUCTURADOS_U6M'       THEN '15_REESTRUCTURADOS_U6M'
--         WHEN 'REENGANCHE'                THEN '16_REENGANCHE'
--         WHEN 'INDETERMINADO'             THEN '17_INDETERMINADO'
--         WHEN 'CONTINUO'                  THEN '18_CONTINUO'
--         WHEN 'ENTIDAD_FINANCIERA'        THEN '19_ENTIDAD_FINANCIERA'
--         WHEN 'DUPLICADO'                 THEN '20_DUPLICADO'
--         WHEN 'REPRO_INFERIDO'            THEN '21_REPRO_INFERIDO'
--         WHEN 'BUENO'                     THEN '22_BUENO'
--         WHEN 'MALO'                      THEN '23_MALO'
--         WHEN 'OTROS'                     THEN '24_OTROS'
--     END AS dsc_flg_malo_12m,
--     sub_producto,
--     flg_clean,
--     flg_pd_raw,
--     flg_ibk,
--     COUNT(*) AS n,
--     SUM(target_12m) AS target_12m,
--     SUM(flg_target_pp_12m) AS target_12m_v2,
--     AVG(pd_raw) AS pd_raw
-- FROM disc_model_owner.enr_origenpp
-- GROUP BY 1, 2, 3, 4, 5, 6
-- ORDER BY 1;


-- -- CUBO

-- SELECT 
--     codmes,
--     COUNT(*) AS n,
--     AVG(target_12m) AS target_12m,
--     AVG(flg_target_pp_12m) AS target_12m_v2,
--     AVG(pd_raw) AS pd_raw
-- FROM disc_model_owner.enr_origenpp
-- where 1=1
--   AND flg_clean = 1
--   AND flg_ibk = 1
-- --   AND flg_pd_raw = 1
-- group by 1
-- order by 1