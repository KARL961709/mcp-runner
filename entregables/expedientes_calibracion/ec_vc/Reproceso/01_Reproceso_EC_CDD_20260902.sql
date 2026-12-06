-- # ==============================================================================
-- # REPROCESO EC_CDD  ·  ORIGEN PP (Prestamo Personal) - REENTRENO
-- # Solo queries de CREACION de tablas (los SELECT de diagnostico fueron removidos)
-- # Fecha: 2026-09-02
-- # ==============================================================================
-- #
-- # ------------------------------------------------------------------------------
-- # ------------------------------------------------------------------------------
-- # CAMBIO EN ESTA VERSION: se agrega la columna dsc_flg_malo_12m en el paso
-- #   disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_5 (clasificacion en cascada,
-- #   homologada con el reproceso de Origen PP). El paso 12 se reestructura en dos
-- #   CTEs (datos_con_duplicado -> datos_con_targets) para que la cascada pueda leer
-- #   target_12m. Los pasos 13-14 arrastran la nueva columna via SELECT *.
-- #
-- # A) FUENTES EXTERNAS (insumos de entrada, NO se crean en este script)
-- # ------------------------------------------------------------------------------
-- #  esquema.tabla                                            | Rol / contenido                                  | Consumida por
-- #  ---------------------------------------------------------|--------------------------------------------------|------------------------------------------
-- #  d_perm_aws.t_agg_hgi_gi_desemb_cd_tmp                    | Desembolsos CD  - historico 202101-202601        | disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS
-- #  d_perm_aws.t_agg_hgi_gi_desemb_ec_repro_tmp             | Desembolsos EC Repro - historico 202101-202601   | disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS
-- #  disc_model_owner.t_agg_hgi_gi_desemb_cd_tmp             | Desembolsos CD  - periodos nuevos 202602-202608  | disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS
-- #  disc_model_owner.t_agg_hgi_gi_desemb_ec_repro_tmp      | Desembolsos EC Repro - periodos nuevos 202602-08 | disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS
-- #  e_perm_aws.t_mst_ctaibk_rsk                             | Maestro cuentas IBK  -> key_value (por cod_cuc)  | disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_2
-- #  e_perm_aws.t_mst_ctarcc_rsk                             | Maestro cuentas RCC  -> sbs_value / cod_sbs      | disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_3
-- #  e_perm_aws.t_fact_report_rcc_rsk                       | Reporte RCC (mora, saldos, clasificacion)        | disc_model_owner.ENR_T_RCC_BASE_CS
-- #                                                          |                                                  | disc_model_owner.ENR_T_RCC_FLAGS_HIST_CS
-- #                                                          |                                                  | disc_model_owner.ENR_T_RCC_MORA_1_6_CS
-- #                                                          |                                                  | disc_model_owner.ENR_T_RCC_MORA_7_12_CS
-- #                                                          |                                                  | disc_model_owner.ENR_T_RCC_COMPLETA_CS
-- #                                                          |                                                  | disc_model_owner.ENR_T_RCC_SALDOS_MENSUALES_CS
-- #  e_perm_aws.t_mst_reniec_rsk                            | RENIEC -> edad                                   | disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_4
-- #  e_perm_aws.tbl_rcc_per_allsf_mdl                       | RCC persona all-SF (bancarizacion sist. financ.) | disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_4
-- #  e_perm_aws.scr_origenapp1_rsk                          | Score Origen App -> puntuacion (PD reentrenada)  | disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_6
-- #  e_perm_aws.ds_rtd_rskvol_cas_ingr_ir                   | Situacion laboral -> tipo ingreso (DEP/NO DEP)   | disc_model_owner.EC_CDD_CS_7
-- #
-- # ------------------------------------------------------------------------------
-- # B) TABLAS INTERMEDIAS/FINALES CREADAS EN ESTE SCRIPT (en orden de dependencia)
-- # ------------------------------------------------------------------------------
-- #   1. disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS        (dedup desembolsos CD + EC Repro)
-- #   2. disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_2      (+ key_value)
-- #   3. disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_3      (+ sbs_value)
-- #   4. disc_model_owner.ENR_T_RCC_BASE_CS                        (base RCC)
-- #   5. disc_model_owner.ENR_T_RCC_FLAGS_HIST_CS                  (flags historicos y en origen)
-- #   6. disc_model_owner.ENR_T_RCC_MORA_1_6_CS                    (mora futura meses 1-6)
-- #   7. disc_model_owner.ENR_T_RCC_MORA_7_12_CS                   (mora futura meses 7-12)
-- #   8. disc_model_owner.ENR_T_RCC_COMPLETA_CS                    (flags consolidados)
-- #   9. disc_model_owner.ENR_T_RCC_SALDOS_MENSUALES_CS            (saldos PP mensuales + flags PT1)
-- #  10. disc_model_owner.ENR_T_FLAGS_DERIVADOS_CS                 (flags temporales PT2)
-- #  11. disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_4      (consolidacion + edad + bancarizacion)
-- #  12. disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_5      (targets 1-12m + flags modelamiento/calibracion)
-- #  13. disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_6      (+ puntuacion / PD reentrenada)
-- #  14. disc_model_owner.EC_CDD_CS_7                              (+ tipo ingreso DEP/NO DEP)  ->  PO / tabla final
-- # ==============================================================================


-- # ==============================================================================
-- # 3. DEDUPLICACION
-- # ==============================================================================

DROP TABLE disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS
CREATE TABLE disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS AS
WITH union_periodos AS (
    -- ===================== TABLA CD - HISTÓRICO (ca_periodo_desemb) =====================
    SELECT
        ca_periodo_desemb as periodo,
        ca_cod_unic_cli,
        ca_tipo_prod,
        -- SUM(CAST(nd_mto_dsmb AS DOUBLE)) as monto_desembolsado
        SUM(CAST(NULLIF(CAST(nd_mto_dsmb AS VARCHAR), '') AS DOUBLE)) as monto_desembolsado
    FROM (
        -- d_perm_aws: periodos historicos 202101-202601
        SELECT
            CAST(ca_periodo_desemb AS VARCHAR) AS ca_periodo_desemb,
            CAST(ca_cod_unic_cli AS VARCHAR) AS ca_cod_unic_cli,
            CAST(ca_tipo_prod AS VARCHAR) AS ca_tipo_prod,
            CAST(nd_mto_dsmb AS VARCHAR) AS nd_mto_dsmb,
            CAST(ne_estado AS VARCHAR) AS ne_estado
        FROM d_perm_aws.t_agg_hgi_gi_desemb_cd_tmp
        WHERE CAST(ca_periodo_desemb AS INT) BETWEEN 202101 AND 202601
        UNION ALL
        -- disc_model_owner: periodos nuevos 202602-202605
        SELECT
            CAST(ca_periodo_desemb AS VARCHAR) AS ca_periodo_desemb,
            CAST(ca_cod_unic_cli AS VARCHAR) AS ca_cod_unic_cli,
            CAST(ca_tipo_prod AS VARCHAR) AS ca_tipo_prod,
            CAST(nd_mto_dsmb AS VARCHAR) AS nd_mto_dsmb,
            CAST(ne_estado AS VARCHAR) AS ne_estado
        FROM disc_model_owner.t_agg_hgi_gi_desemb_cd_tmp
        WHERE CAST(ca_periodo_desemb AS INT) BETWEEN 202602 AND 202608
    )
    WHERE ca_periodo_desemb >= '202101'
        -- AND CAST(CAST(ne_estado AS DOUBLE) AS INT) <> 3
        AND CAST(CAST(NULLIF(CAST(ne_estado AS VARCHAR), '') AS DOUBLE) AS INT) <> 3
    GROUP BY ca_periodo_desemb, ca_cod_unic_cli, ca_tipo_prod

    UNION ALL

    -- ===================== TABLA EC REPRO - HISTÓRICO (ca_periodo_desemb) =====================
    SELECT
        ca_periodo_desemb as periodo,
        ca_cod_unic_cli,
        ca_tipo_prod,
        -- SUM(CAST(nd_mto_dsmb AS DOUBLE)) as monto_desembolsado
        SUM(CAST(NULLIF(CAST(nd_mto_dsmb AS VARCHAR), '') AS DOUBLE)) as monto_desembolsado
    FROM (
        -- d_perm_aws: periodos historicos 202101-202601
        SELECT
            CAST(ca_periodo_desemb AS VARCHAR) AS ca_periodo_desemb,
            CAST(ca_cod_unic_cli AS VARCHAR) AS ca_cod_unic_cli,
            CAST(ca_tipo_prod AS VARCHAR) AS ca_tipo_prod,
            CAST(nd_mto_dsmb AS VARCHAR) AS nd_mto_dsmb,
            CAST(ne_estado AS VARCHAR) AS ne_estado
        FROM d_perm_aws.t_agg_hgi_gi_desemb_ec_repro_tmp
        WHERE CAST(ca_periodo_desemb AS INT) BETWEEN 202101 AND 202601
        UNION ALL
        -- disc_model_owner: periodos nuevos 202602-202605
        SELECT
            CAST(ca_periodo_desemb AS VARCHAR) AS ca_periodo_desemb,
            CAST(ca_cod_unic_cli AS VARCHAR) AS ca_cod_unic_cli,
            CAST(ca_tipo_prod AS VARCHAR) AS ca_tipo_prod,
            CAST(nd_mto_dsmb AS VARCHAR) AS nd_mto_dsmb,
            CAST(ne_estado AS VARCHAR) AS ne_estado
        FROM disc_model_owner.t_agg_hgi_gi_desemb_ec_repro_tmp
        WHERE CAST(ca_periodo_desemb AS INT) BETWEEN 202602 AND 202608
    )
    WHERE ca_periodo_desemb >= '202101'
        -- AND CAST(CAST(ne_estado AS DOUBLE) AS INT) <> 3
        AND CAST(CAST(NULLIF(CAST(ne_estado AS VARCHAR), '') AS DOUBLE) AS INT) <> 3
    GROUP BY ca_periodo_desemb, ca_cod_unic_cli, ca_tipo_prod
)
SELECT
    periodo as ca_periodo_desemb,
    ca_cod_unic_cli,
    ca_tipo_prod,
    monto_desembolsado
FROM union_periodos


-- # ==============================================================================
-- # 3.3 EXTRAYENDO KEY_VALUE - LEFT JOIN
-- # ==============================================================================

DROP TABLE IF EXISTS disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_2

CREATE TABLE disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_2 AS
SELECT
    a.*,
    '00002' AS cod_instit_financiera,
    '1' AS tip_doc,
    b.key_value
FROM disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS a
LEFT JOIN e_perm_aws.t_mst_ctaibk_rsk b
    ON a.ca_cod_unic_cli = b.cod_cuc


-- # ==============================================================================
-- # 4. CREANDO TABLA PRINCIPAL CON SBS_VALUE - CON DUPLICIDAD
-- # ==============================================================================

DROP TABLE disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_3

CREATE TABLE disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_3 AS
SELECT
    CAST(a.ca_periodo_desemb AS VARCHAR) AS codmes,
    --DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(ca_periodo_desemb, '%Y%m')), '%Y%m') as codmes_origen,
    CAST(a.ca_periodo_desemb AS VARCHAR) as codmes_origen,
    a.ca_cod_unic_cli,
    a.ca_tipo_prod,
    a.key_Value,
    a.tip_doc,
    a.cod_instit_financiera,
    b.sbs_value
FROM disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_2 a
LEFT JOIN (
    SELECT
        tip_doc,
        key_value,
        sbs_value,
        cod_sbs,
        ROW_NUMBER() OVER (
            PARTITION BY tip_doc, key_value
            ORDER BY fch_actualizacion DESC
        ) AS rn_b
    FROM e_perm_aws.t_mst_ctarcc_rsk
    WHERE tip_doc = '1'
        AND tip_persona = '1'
        AND key_value IS NOT NULL
) b
    ON a.key_value = b.key_value
    AND a.tip_doc = b.tip_doc
    AND b.rn_b = 1


-- # ==============================================================================
-- # 5.1 CREAR TABLA BASE CON DATOS RCC BÁSICOS
-- # ==============================================================================
DROP TABLE disc_model_owner.ENR_T_RCC_BASE_CS
CREATE TABLE disc_model_owner.ENR_T_RCC_BASE_CS AS
SELECT 
    a.codmes,
    a.codmes_origen,
    a.key_value,
    a.sbs_value,
    a.tip_doc,
    a.cod_instit_financiera,

    -- Saldo Garantía Hipotecaria
    SUM(CASE WHEN SUBSTR(b.cod_cuenta_rcc,1,4) IN ('8414','8424','8434') 
            AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo ELSE 0 END) as sld_gh_0m,

    -- Saldo EC/CD en origen (USANDO CUENTAS TC)
    SUM(CASE 
        -- TC Vigente
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        -- TC Refinanciado
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        -- TC Vencido
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        -- TC Judicial
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        -- NUEVOS 2021
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = a.codmes_origen THEN b.saldo

        ELSE 0 
    END) AS sld_eccd_0m,

    -- Días de mora EC/CDD en origen (USANDO CUENTAS TC)
    MAX(CASE 
        -- TC Vigente
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        -- TC Refinanciado
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        -- TC Vencido
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        -- TC Judicial
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        -- NUEVOS 2021
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998' AND b.cod_clasificacion_deudor <> '8' AND b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') THEN b.condicion
        ELSE 0 
    END) AS dm_eccd_0m,

    -- Saldo EC/CD últimos 6 meses para flag alta (USANDO CUENTAS TC)
    SUM(CASE 
        -- TC Vigente
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        -- TC Refinanciado
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        -- TC Vencido
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        -- TC Judicial
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        WHEN b.tipo_credito IN ('11','12') AND SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' AND b.cod_clasificacion_deudor <> '8' 
            AND b.codmes BETWEEN 
                DATE_FORMAT(DATE_ADD('month', -6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
                DATE_FORMAT(DATE_ADD('month', -1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            THEN b.saldo
        ELSE 0 
    END) AS saldo_eccd_u6m

FROM disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_3 a
LEFT JOIN e_perm_aws.t_fact_report_rcc_rsk b
    ON a.key_value = b.key_value
    AND a.sbs_value = b.sbs_value
    AND a.cod_instit_financiera = b.cod_instit_financiera
-- WHERE b.codmes >= '202101' AND b.codmes <= '202602'
GROUP BY a.codmes, a.codmes_origen, a.key_value, a.sbs_value, a.tip_doc, a.cod_instit_financiera


-- # ==============================================================================
-- # 5.2 CREAR TABLA DE FLAGS HISTÓRICOS Y EN ORIGEN
-- # ==============================================================================

DROP TABLE Disc_model_owner.ENR_T_RCC_FLAGS_HIST_CS
CREATE TABLE disc_model_owner.ENR_T_RCC_FLAGS_HIST_CS AS
WITH RCC_Flags_Detail AS (
    SELECT 
        codmes,
        tip_doc,
        sbs_value,
        cod_instit_financiera,

        -- Castigos
        SUM(CASE WHEN SUBSTR(cod_cuenta_rcc, 1, 2) = '81' 
            AND SUBSTR(cod_cuenta_rcc, 4, 3) IN ('302', '925') 
            THEN saldo ELSE 0 END) as monto_cast,

        -- Refinanciados
        SUM(CASE WHEN ((SUBSTR(cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(cod_cuenta_rcc,4,1) IN ('4')) OR
            (SUBSTR(cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(cod_cuenta_rcc, 4, 1) IN ('1405', '1406') 
             AND SUBSTR(cod_cuenta_rcc, 7, 2) IN ('19'))) AND cod_clasificacion_deudor <> '8'
            THEN saldo ELSE 0 END) AS sld_ref,

        -- Reestructurados
        SUM(CASE WHEN ((SUBSTR(cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(cod_cuenta_rcc,4,1) IN ('3')) OR
            (SUBSTR(cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(cod_cuenta_rcc, 4, 1) IN ('1405', '1406') 
             AND SUBSTR(cod_cuenta_rcc, 7, 2) IN ('22'))) AND cod_clasificacion_deudor <> '8'
            THEN saldo ELSE 0 END) AS sld_ree,

        -- Judiciales
        SUM(CASE WHEN SUBSTR(cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(cod_cuenta_rcc,4,1) IN ('6')
            AND cod_clasificacion_deudor <> '8'
            THEN saldo ELSE 0 END) AS sld_jud,

        -- Bancarizado
        SUM(CASE WHEN 
            (SUBSTR(cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(cod_cuenta_rcc, 4, 3) IN ('923')) OR
            (SUBSTR(cod_cuenta_rcc, 1, 2) = '14' AND SUBSTR(cod_cuenta_rcc, 4, 1) IN ('1', '3', '4', '5', '6')) OR
            (SUBSTR(cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(cod_cuenta_rcc, 4, 3) IN ('302', '925'))
            THEN saldo ELSE 0 END) AS sld_bank

    FROM e_perm_aws.t_fact_report_rcc_rsk
    -- WHERE codmes >= '202101' AND codmes <= '202602'
    GROUP BY codmes, tip_doc, sbs_value, cod_instit_financiera
)
SELECT 
    a.*,

    -- FLAG ALTA PP
    CASE WHEN a.saldo_eccd_u6m > 0 THEN 0 ELSE 1 END as flg_alta_eccd,

    -- Flags en origen
    CASE WHEN a.sld_gh_0m > 0 THEN 1 ELSE 0 END as flg_gh_0m,
    MAX(CASE WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND b.monto_cast > 0 THEN 1 ELSE 0 END) as flg_cast_0m,
    MAX(CASE WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND b.sld_ref > 0 THEN 1 ELSE 0 END) as flg_sld_ref_0m,
    MAX(CASE WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND b.sld_ree > 0 THEN 1 ELSE 0 END) as flg_sld_ree_0m,
    MAX(CASE WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND b.sld_jud > 0 THEN 1 ELSE 0 END) as flg_sld_jud_0m,
    
    -- Flags históricos
    MAX(CASE WHEN b.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', -7, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.sld_ref > 0 THEN 1 ELSE 0 END) as flg_sld_ref_u6m,

    MAX(CASE WHEN b.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', -7, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.sld_ree > 0 THEN 1 ELSE 0 END) as flg_sld_ree_u6m,

    MAX(CASE WHEN b.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', -25, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.sld_jud > 0 THEN 1 ELSE 0 END) as flg_sld_jud_u24m,

    MAX(CASE WHEN b.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', -25, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.monto_cast > 0 THEN 1 ELSE 0 END) as flg_cast_u24m,

    MAX(CASE WHEN b.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', -13, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', -2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.sld_bank > 0 THEN 1 ELSE 0 END) as flg_banc_u12m

FROM disc_model_owner.ENR_T_RCC_BASE_CS a
LEFT JOIN RCC_Flags_Detail b
    ON a.sbs_value = b.sbs_value
    AND a.tip_doc = b.tip_doc
GROUP BY a.codmes, a.codmes_origen, a.key_value, a.sbs_value, a.tip_doc, a.cod_instit_financiera,
         a.sld_gh_0m, a.sld_eccd_0m, a.dm_eccd_0m, a.saldo_eccd_u6m

-- aqui me quede 20261606 17:01
-- # ==============================================================================
-- # 5.3 CALCULAR DÍAS DE MORA FUTUROS (MESES 1-6) - CORREGIDO ACUMULATIVO
-- # ==============================================================================
DROP TABLE disc_model_owner.ENR_T_RCC_MORA_1_6_CS
CREATE TABLE disc_model_owner.ENR_T_RCC_MORA_1_6_CS AS
SELECT 
    a.*,

    -- Días de mora PP ACUMULATIVOS para meses 1-6 (USANDO CUENTAS TC)
    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_1m,

    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_2m,

    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 3, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_3m,

    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 4, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902'OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_4m,

    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 5, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_5m,

    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_6m

FROM disc_model_owner.ENR_T_RCC_FLAGS_HIST_CS a
LEFT JOIN e_perm_aws.t_fact_report_rcc_rsk b
    ON a.key_value = b.key_value
    AND a.sbs_value = b.sbs_value
    AND a.cod_instit_financiera = b.cod_instit_financiera
-- WHERE b.codmes >= '202101' AND b.codmes <= '202602'
GROUP BY a.codmes, a.codmes_origen, a.key_value, a.sbs_value, a.tip_doc, a.cod_instit_financiera,
         a.sld_gh_0m, a.sld_eccd_0m, a.dm_eccd_0m, a.saldo_eccd_u6m, a.flg_alta_eccd, a.flg_gh_0m,
         a.flg_cast_0m, a.flg_sld_ref_0m, a.flg_sld_ree_0m, a.flg_sld_jud_0m,
         a.flg_sld_ref_u6m, a.flg_sld_ree_u6m, a.flg_sld_jud_u24m, a.flg_cast_u24m, a.flg_banc_u12m

-- AQUI ME QUEDE 20260617         

-- # ==============================================================================
-- # 5.4 CALCULAR DÍAS DE MORA FUTUROS (MESES 7-12)
-- # ==============================================================================
DROP TABLE disc_model_owner.ENR_T_RCC_MORA_7_12_CS
CREATE TABLE disc_model_owner.ENR_T_RCC_MORA_7_12_CS AS
SELECT 
    a.*,

    -- Días de mora PP para meses 7-12 (USANDO CUENTAS TC)
    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 7, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_7m,

    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 8, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902'OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_8m,

    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 9, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_9m,

    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 10, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902'OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_10m,

    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 11, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_11m,

    MAX(CASE 
        WHEN b.codmes BETWEEN 
            DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
            DATE_FORMAT(DATE_ADD('month', 12, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND b.tipo_credito IN ('11','12') 
        AND b.cod_clasificacion_deudor <> '8'
        AND (
            -- TC Vigente
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
            -- TC Refinanciado
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
            -- TC Vencido
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
            -- TC Judicial
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
            -- NUEVOS 2021
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
            SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
            SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
        )
        THEN b.condicion 
        ELSE NULL 
    END) as max_dm_eccd_12m

FROM disc_model_owner.ENR_T_RCC_MORA_1_6_CS a
LEFT JOIN e_perm_aws.t_fact_report_rcc_rsk b
    ON a.key_value = b.key_value
    AND a.sbs_value = b.sbs_value
    AND a.cod_instit_financiera = b.cod_instit_financiera
-- WHERE b.codmes >= '202101' AND b.codmes <= '202602'
GROUP BY a.codmes, a.codmes_origen, a.key_value, a.sbs_value, a.tip_doc, a.cod_instit_financiera,
         a.sld_gh_0m, a.sld_eccd_0m, a.dm_eccd_0m, a.saldo_eccd_u6m, a.flg_alta_eccd, a.flg_gh_0m,
         a.flg_cast_0m, a.flg_sld_ref_0m, a.flg_sld_ree_0m, a.flg_sld_jud_0m,
         a.flg_sld_ref_u6m, a.flg_sld_ree_u6m, a.flg_sld_jud_u24m, a.flg_cast_u24m, a.flg_banc_u12m,
         a.max_dm_eccd_1m, a.max_dm_eccd_2m, a.max_dm_eccd_3m, a.max_dm_eccd_4m, a.max_dm_eccd_5m, a.max_dm_eccd_6m


-- # ==============================================================================
-- # 5.5 CREAR TABLA FINAL CON TODOS LOS FLAGS
-- # ==============================================================================
DROP TABLE disc_model_owner.ENR_T_RCC_COMPLETA_CS 
CREATE TABLE disc_model_owner.ENR_T_RCC_COMPLETA_CS 
WITH (
    format = 'PARQUET',
    parquet_compression = 'SNAPPY'
) AS
WITH RCC_Flags_Futures AS (
    SELECT 
        codmes,
        tip_doc,
        sbs_value,

        -- Máximos para cada mes individual (para flags futuros)
        MAX(CASE WHEN SUBSTR(cod_cuenta_rcc, 1, 2) = '81' 
            AND SUBSTR(cod_cuenta_rcc, 4, 3) IN ('302', '925') 
            THEN 1 ELSE 0 END) as tiene_cast,

        MAX(CASE WHEN ((SUBSTR(cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(cod_cuenta_rcc,4,1) IN ('4')) OR
            (SUBSTR(cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(cod_cuenta_rcc, 4, 1) IN ('1405', '1406') 
             AND SUBSTR(cod_cuenta_rcc, 7, 2) IN ('19'))) AND cod_clasificacion_deudor <> '8'
            THEN 1 ELSE 0 END) AS tiene_ref,

        MAX(CASE WHEN ((SUBSTR(cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(cod_cuenta_rcc,4,1) IN ('3')) OR
            (SUBSTR(cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(cod_cuenta_rcc, 4, 1) IN ('1405', '1406') 
             AND SUBSTR(cod_cuenta_rcc, 7, 2) IN ('22'))) AND cod_clasificacion_deudor <> '8'
            THEN 1 ELSE 0 END) AS tiene_ree,

        MAX(CASE WHEN SUBSTR(cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(cod_cuenta_rcc,4,1) IN ('6')
            AND cod_clasificacion_deudor <> '8'
            THEN 1 ELSE 0 END) AS tiene_jud

    FROM e_perm_aws.t_fact_report_rcc_rsk
    -- WHERE codmes >= '202101' AND codmes <= '202602'
    GROUP BY codmes, tip_doc, sbs_value
)
SELECT 
    a.codmes,
    a.codmes_origen,
    a.key_value,
    a.sbs_value,
    a.tip_doc,
    a.cod_instit_financiera,
    a.sld_gh_0m,
    a.sld_eccd_0m,
    a.dm_eccd_0m,
    a.flg_alta_eccd,

    -- CORRECCIÓN: Días de mora deben ser ACUMULATIVOS
    COALESCE(a.max_dm_eccd_1m, 0) as max_dm_eccd_1m,
    COALESCE(a.max_dm_eccd_2m, 0) as max_dm_eccd_2m,
    COALESCE(a.max_dm_eccd_3m, 0) as max_dm_eccd_3m,
    COALESCE(a.max_dm_eccd_4m, 0) as max_dm_eccd_4m,
    COALESCE(a.max_dm_eccd_5m, 0) as max_dm_eccd_5m,
    COALESCE(a.max_dm_eccd_6m, 0) as max_dm_eccd_6m,
    COALESCE(a.max_dm_eccd_7m, 0) as max_dm_eccd_7m,
    COALESCE(a.max_dm_eccd_8m, 0) as max_dm_eccd_8m,
    COALESCE(a.max_dm_eccd_9m, 0) as max_dm_eccd_9m,
    COALESCE(a.max_dm_eccd_10m, 0) as max_dm_eccd_10m,
    COALESCE(a.max_dm_eccd_11m, 0) as max_dm_eccd_11m,
    COALESCE(a.max_dm_eccd_12m, 0) as max_dm_eccd_12m,

    a.flg_gh_0m,
    a.flg_cast_0m,
    a.flg_sld_ref_0m,
    a.flg_sld_ree_0m,
    a.flg_sld_jud_0m,
    a.flg_sld_ref_u6m,
    a.flg_sld_ree_u6m,
    a.flg_sld_jud_u24m,
    a.flg_cast_u24m,
    a.flg_banc_u12m,

    -- FLAGS CASTIGOS FUTUROS (acumulativos por ventana)
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_1m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_2m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 3, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_3m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 4, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_4m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 5, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_5m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_6m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 7, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_7m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 8, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_8m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 9, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_9m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 10, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_10m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 11, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_11m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 12, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_cast = 1 THEN 1 ELSE 0 END) as flg_cast_12m,

    -- FLAGS REFINANCIADOS FUTUROS
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_1m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_2m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 3, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_3m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 4, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_4m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 5, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_5m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_6m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 7, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_7m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 8, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_8m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 9, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_9m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 10, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_10m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 11, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_11m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 12, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ref = 1 THEN 1 ELSE 0 END) as flg_sld_ref_12m,

    -- FLAGS REESTRUCTURADOS FUTUROS
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_1m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_2m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 3, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_3m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 4, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_4m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 5, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_5m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_6m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 7, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_7m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 8, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_8m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 9, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_9m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 10, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_10m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 11, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_11m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 12, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_ree = 1 THEN 1 ELSE 0 END) as flg_sld_ree_12m,

    -- FLAGS JUDICIALES FUTUROS
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_1m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_2m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 3, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_3m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 4, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_4m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 5, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_5m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_6m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 7, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_7m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 8, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_8m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 9, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_9m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 10, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_10m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 11, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_11m,
    MAX(CASE WHEN f1.codmes BETWEEN 
        DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m') AND
        DATE_FORMAT(DATE_ADD('month', 12, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
        AND f1.tiene_jud = 1 THEN 1 ELSE 0 END) as flg_sld_jud_12m

FROM disc_model_owner.ENR_T_RCC_MORA_7_12_CS a
LEFT JOIN RCC_Flags_Futures f1
    ON a.sbs_value = f1.sbs_value
    AND a.tip_doc = f1.tip_doc
GROUP BY 
    a.codmes, a.codmes_origen, a.key_value, a.sbs_value, a.tip_doc, a.cod_instit_financiera,
    a.sld_gh_0m, a.sld_eccd_0m, a.dm_eccd_0m, a.saldo_eccd_u6m, a.flg_alta_eccd, a.flg_gh_0m,
    a.flg_cast_0m, a.flg_sld_ref_0m, a.flg_sld_ree_0m, a.flg_sld_jud_0m,
    a.flg_sld_ref_u6m, a.flg_sld_ree_u6m, a.flg_sld_jud_u24m, a.flg_cast_u24m, a.flg_banc_u12m,
    a.max_dm_eccd_1m, a.max_dm_eccd_2m, a.max_dm_eccd_3m, a.max_dm_eccd_4m, a.max_dm_eccd_5m, a.max_dm_eccd_6m,
    a.max_dm_eccd_7m, a.max_dm_eccd_8m, a.max_dm_eccd_9m, a.max_dm_eccd_10m, a.max_dm_eccd_11m, a.max_dm_eccd_12m


-- # ==============================================================================
-- # 6. CALCULAR SALDOS PP MENSUALES Y FLAGS TEMPORARALES PT1
-- # ==============================================================================
DROP TABLE disc_model_owner.ENR_T_RCC_SALDOS_MENSUALES_CS
CREATE TABLE disc_model_owner.ENR_T_RCC_SALDOS_MENSUALES_CS AS
WITH Saldos_PP AS (
    SELECT 
        a.codmes,
        a.codmes_origen,
        a.key_value,
        a.sbs_value,

        -- Saldos EC/CD del mes 1 al 12 (USANDO CUENTAS TC)
        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902'OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_1m,

        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 2, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_2m,

        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 3, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_3m,

        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 4, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_4m,

        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 5, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_5m,

        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 6, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_6m,

        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 7, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_7m,

        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 8, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_8m,

        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 9, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_9m,

        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 10, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_10m,

        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 11, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_11m,

        SUM(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 12, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.saldo ELSE 0 
        END) as sld_eccd_12m,

        -- Días de mora en mes 12 (USANDO CUENTAS TC)
        MAX(CASE 
            WHEN b.codmes = DATE_FORMAT(DATE_ADD('month', 12, DATE_PARSE(a.codmes_origen, '%Y%m')), '%Y%m')
            AND b.tipo_credito IN ('11','12') 
            AND b.cod_clasificacion_deudor <> '8'
            AND (
                -- TC Vigente
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10304' OR
                -- TC Refinanciado
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40304' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40302' OR
                -- TC Vencido
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031902' OR
                -- TC Judicial
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030201' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030202' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030209' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60304' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031902' OR
                -- NUEVOS 2021
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030203' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '1030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '4030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6030613' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '10308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '40308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '50308' OR
                SUBSTR(b.cod_cuenta_rcc,4,5) = '60308' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031908' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '5031998' OR
                SUBSTR(b.cod_cuenta_rcc,4,7) = '6031998'
            )
            THEN b.condicion ELSE 0 
        END) as dm_eccd_12m

    FROM disc_model_owner.ENR_T_RCC_COMPLETA_CS a
    LEFT JOIN e_perm_aws.t_fact_report_rcc_rsk b
        ON a.key_value = b.key_value
        AND a.sbs_value = b.sbs_value
        AND a.cod_instit_financiera = b.cod_instit_financiera 
    GROUP BY a.codmes, a.codmes_origen, a.key_value, a.sbs_value
)
SELECT 
    *,

    -- PERFORMANCE: contar meses con saldo > 0
    (CASE WHEN sld_eccd_1m > 0 THEN 1 ELSE 0 END +
     CASE WHEN sld_eccd_2m > 0 THEN 1 ELSE 0 END +
     CASE WHEN sld_eccd_3m > 0 THEN 1 ELSE 0 END +
     CASE WHEN sld_eccd_4m > 0 THEN 1 ELSE 0 END +
     CASE WHEN sld_eccd_5m > 0 THEN 1 ELSE 0 END +
     CASE WHEN sld_eccd_6m > 0 THEN 1 ELSE 0 END +
     CASE WHEN sld_eccd_7m > 0 THEN 1 ELSE 0 END +
     CASE WHEN sld_eccd_8m > 0 THEN 1 ELSE 0 END +
     CASE WHEN sld_eccd_9m > 0 THEN 1 ELSE 0 END +
     CASE WHEN sld_eccd_10m > 0 THEN 1 ELSE 0 END +
     CASE WHEN sld_eccd_11m > 0 THEN 1 ELSE 0 END +
     CASE WHEN sld_eccd_12m > 0 THEN 1 ELSE 0 END
    ) as performance,

    -- N_MESES_CONT: meses continuos con saldo (CORREGIDO HASTA 12 MESES)
    CASE 
        WHEN sld_eccd_1m > 0 AND sld_eccd_2m > 0 AND sld_eccd_3m > 0 AND sld_eccd_4m > 0 AND sld_eccd_5m > 0 AND sld_eccd_6m > 0 
             AND sld_eccd_7m > 0 AND sld_eccd_8m > 0 AND sld_eccd_9m > 0 AND sld_eccd_10m > 0 AND sld_eccd_11m > 0 AND sld_eccd_12m > 0 THEN 12
        WHEN sld_eccd_1m > 0 AND sld_eccd_2m > 0 AND sld_eccd_3m > 0 AND sld_eccd_4m > 0 AND sld_eccd_5m > 0 AND sld_eccd_6m > 0 
             AND sld_eccd_7m > 0 AND sld_eccd_8m > 0 AND sld_eccd_9m > 0 AND sld_eccd_10m > 0 AND sld_eccd_11m > 0 AND COALESCE(sld_eccd_12m,0) = 0 THEN 11
        WHEN sld_eccd_1m > 0 AND sld_eccd_2m > 0 AND sld_eccd_3m > 0 AND sld_eccd_4m > 0 AND sld_eccd_5m > 0 AND sld_eccd_6m > 0 
             AND sld_eccd_7m > 0 AND sld_eccd_8m > 0 AND sld_eccd_9m > 0 AND sld_eccd_10m > 0 AND COALESCE(sld_eccd_11m,0) = 0 THEN 10
        WHEN sld_eccd_1m > 0 AND sld_eccd_2m > 0 AND sld_eccd_3m > 0 AND sld_eccd_4m > 0 AND sld_eccd_5m > 0 AND sld_eccd_6m > 0 
             AND sld_eccd_7m > 0 AND sld_eccd_8m > 0 AND sld_eccd_9m > 0 AND COALESCE(sld_eccd_10m,0) = 0 THEN 9
        WHEN sld_eccd_1m > 0 AND sld_eccd_2m > 0 AND sld_eccd_3m > 0 AND sld_eccd_4m > 0 AND sld_eccd_5m > 0 AND sld_eccd_6m > 0 
             AND sld_eccd_7m > 0 AND sld_eccd_8m > 0 AND COALESCE(sld_eccd_9m,0) = 0 THEN 8
        WHEN sld_eccd_1m > 0 AND sld_eccd_2m > 0 AND sld_eccd_3m > 0 AND sld_eccd_4m > 0 AND sld_eccd_5m > 0 AND sld_eccd_6m > 0 
             AND sld_eccd_7m > 0 AND COALESCE(sld_eccd_8m,0) = 0 THEN 7
        WHEN sld_eccd_1m > 0 AND sld_eccd_2m > 0 AND sld_eccd_3m > 0 AND sld_eccd_4m > 0 AND sld_eccd_5m > 0 AND sld_eccd_6m > 0 
             AND COALESCE(sld_eccd_7m,0) = 0 THEN 6
        WHEN sld_eccd_1m > 0 AND sld_eccd_2m > 0 AND sld_eccd_3m > 0 AND sld_eccd_4m > 0 AND sld_eccd_5m > 0 
             AND COALESCE(sld_eccd_6m,0) = 0 THEN 5
        WHEN sld_eccd_1m > 0 AND sld_eccd_2m > 0 AND sld_eccd_3m > 0 AND sld_eccd_4m > 0 
             AND COALESCE(sld_eccd_5m,0) = 0 THEN 4
        WHEN sld_eccd_1m > 0 AND sld_eccd_2m > 0 AND sld_eccd_3m > 0 
             AND COALESCE(sld_eccd_4m,0) = 0 THEN 3
        WHEN sld_eccd_1m > 0 AND sld_eccd_2m > 0 
             AND COALESCE(sld_eccd_3m,0) = 0 THEN 2
        WHEN sld_eccd_1m > 0 
             AND COALESCE(sld_eccd_2m,0) = 0 THEN 1
        ELSE 0
    END as n_meses_cont,

    -- FLAGS PARA REPRO INFERIDO
    CASE WHEN (sld_eccd_7m - sld_eccd_6m) > 10 THEN 1 ELSE 0 END as I_1,
    CASE WHEN (sld_eccd_8m - sld_eccd_7m) > 10 THEN 1 ELSE 0 END as I_2,
    CASE WHEN (sld_eccd_9m - sld_eccd_8m) > 10 THEN 1 ELSE 0 END as I_3,
    CASE WHEN (sld_eccd_10m - sld_eccd_9m) > 10 THEN 1 ELSE 0 END as I_4,
    CASE WHEN (sld_eccd_11m - sld_eccd_10m) > 10 THEN 1 ELSE 0 END as I_5,
    CASE WHEN (sld_eccd_12m - sld_eccd_11m) > 10 THEN 1 ELSE 0 END as I_6,

    CASE WHEN ABS(sld_eccd_7m - sld_eccd_6m) <= 10 AND (sld_eccd_7m + sld_eccd_6m) > 0 THEN 1 ELSE 0 END as M_1,
    CASE WHEN ABS(sld_eccd_8m - sld_eccd_7m) <= 10 AND (sld_eccd_8m + sld_eccd_7m) > 0 THEN 1 ELSE 0 END as M_2,
    CASE WHEN ABS(sld_eccd_9m - sld_eccd_8m) <= 10 AND (sld_eccd_9m + sld_eccd_8m) > 0 THEN 1 ELSE 0 END as M_3,
    CASE WHEN ABS(sld_eccd_10m - sld_eccd_9m) <= 10 AND (sld_eccd_10m + sld_eccd_9m) > 0 THEN 1 ELSE 0 END as M_4,
    CASE WHEN ABS(sld_eccd_11m - sld_eccd_10m) <= 10 AND (sld_eccd_11m + sld_eccd_10m) > 0 THEN 1 ELSE 0 END as M_5,
    CASE WHEN ABS(sld_eccd_12m - sld_eccd_11m) <= 10 AND (sld_eccd_12m + sld_eccd_11m) > 0 THEN 1 ELSE 0 END as M_6,

    CASE WHEN (sld_eccd_7m - sld_eccd_6m) < -10 THEN 1 ELSE 0 END as R_1,
    CASE WHEN (sld_eccd_8m - sld_eccd_7m) < -10 THEN 1 ELSE 0 END as R_2,
    CASE WHEN (sld_eccd_9m - sld_eccd_8m) < -10 THEN 1 ELSE 0 END as R_3,
    CASE WHEN (sld_eccd_10m - sld_eccd_9m) < -10 THEN 1 ELSE 0 END as R_4,
    CASE WHEN (sld_eccd_11m - sld_eccd_10m) < -10 THEN 1 ELSE 0 END as R_5,
    CASE WHEN (sld_eccd_12m - sld_eccd_11m) < -10 THEN 1 ELSE 0 END as R_6,

    CASE WHEN (sld_eccd_7m + sld_eccd_6m) = 0 THEN 1 ELSE 0 END as M0_1,
    CASE WHEN (sld_eccd_8m + sld_eccd_7m) = 0 THEN 1 ELSE 0 END as M0_2,
    CASE WHEN (sld_eccd_9m + sld_eccd_8m) = 0 THEN 1 ELSE 0 END as M0_3,
    CASE WHEN (sld_eccd_10m + sld_eccd_9m) = 0 THEN 1 ELSE 0 END as M0_4,
    CASE WHEN (sld_eccd_11m + sld_eccd_10m) = 0 THEN 1 ELSE 0 END as M0_5,
    CASE WHEN (sld_eccd_12m + sld_eccd_11m) = 0 THEN 1 ELSE 0 END as M0_6

FROM Saldos_PP


-- # ==============================================================================
-- # 7. CALCULAR FLAGS TEMPORALES PT2
-- # ==============================================================================
DROP TABLE disc_model_owner.ENR_T_FLAGS_DERIVADOS_CS
CREATE TABLE disc_model_owner.ENR_T_FLAGS_DERIVADOS_CS AS
SELECT 
    a.*,
    -- Saldos mensuales de la tabla b
    b.sld_eccd_1m,
    b.sld_eccd_2m,
    b.sld_eccd_3m,
    b.sld_eccd_4m,
    b.sld_eccd_5m,
    b.sld_eccd_6m,
    b.sld_eccd_7m,
    b.sld_eccd_8m,
    b.sld_eccd_9m,
    b.sld_eccd_10m,
    b.sld_eccd_11m,
    b.sld_eccd_12m,
    COALESCE(b.performance, 0) as performance,
    COALESCE(b.n_meses_cont, 0) as n_meses_cont,

    -- FLAG CONTINUO
    CASE WHEN COALESCE(b.n_meses_cont, 0) >= 6 THEN 1 ELSE 0 END as flag_continuo,

    -- FLAG REENGANCHE (usando sld_eccd_0m de tabla a)
    CASE 
        WHEN b.n_meses_cont = 12 AND 
            (b.sld_eccd_1m > a.sld_eccd_0m * 1.10 OR b.sld_eccd_2m > b.sld_eccd_1m * 1.10 OR 
             b.sld_eccd_3m > b.sld_eccd_2m * 1.10 OR b.sld_eccd_4m > b.sld_eccd_3m * 1.10 OR 
             b.sld_eccd_5m > b.sld_eccd_4m * 1.10 OR b.sld_eccd_6m > b.sld_eccd_5m * 1.10 OR 
             b.sld_eccd_7m > b.sld_eccd_6m * 1.10 OR b.sld_eccd_8m > b.sld_eccd_7m * 1.10 OR 
             b.sld_eccd_9m > b.sld_eccd_8m * 1.10 OR b.sld_eccd_10m > b.sld_eccd_9m * 1.10 OR 
             b.sld_eccd_11m > b.sld_eccd_10m * 1.10 OR b.sld_eccd_12m > b.sld_eccd_11m * 1.10) THEN 1
        WHEN b.n_meses_cont = 11 AND 
            (b.sld_eccd_1m > a.sld_eccd_0m * 1.10 OR b.sld_eccd_2m > b.sld_eccd_1m * 1.10 OR 
             b.sld_eccd_3m > b.sld_eccd_2m * 1.10 OR b.sld_eccd_4m > b.sld_eccd_3m * 1.10 OR 
             b.sld_eccd_5m > b.sld_eccd_4m * 1.10 OR b.sld_eccd_6m > b.sld_eccd_5m * 1.10 OR 
             b.sld_eccd_7m > b.sld_eccd_6m * 1.10 OR b.sld_eccd_8m > b.sld_eccd_7m * 1.10 OR 
             b.sld_eccd_9m > b.sld_eccd_8m * 1.10 OR b.sld_eccd_10m > b.sld_eccd_9m * 1.10 OR 
             b.sld_eccd_11m > b.sld_eccd_10m * 1.10) THEN 1
        WHEN b.n_meses_cont = 10 AND 
            (b.sld_eccd_1m > a.sld_eccd_0m * 1.10 OR b.sld_eccd_2m > b.sld_eccd_1m * 1.10 OR 
             b.sld_eccd_3m > b.sld_eccd_2m * 1.10 OR b.sld_eccd_4m > b.sld_eccd_3m * 1.10 OR 
             b.sld_eccd_5m > b.sld_eccd_4m * 1.10 OR b.sld_eccd_6m > b.sld_eccd_5m * 1.10 OR 
             b.sld_eccd_7m > b.sld_eccd_6m * 1.10 OR b.sld_eccd_8m > b.sld_eccd_7m * 1.10 OR 
             b.sld_eccd_9m > b.sld_eccd_8m * 1.10 OR b.sld_eccd_10m > b.sld_eccd_9m * 1.10) THEN 1
        WHEN b.n_meses_cont = 9 AND 
            (b.sld_eccd_1m > a.sld_eccd_0m * 1.10 OR b.sld_eccd_2m > b.sld_eccd_1m * 1.10 OR 
             b.sld_eccd_3m > b.sld_eccd_2m * 1.10 OR b.sld_eccd_4m > b.sld_eccd_3m * 1.10 OR 
             b.sld_eccd_5m > b.sld_eccd_4m * 1.10 OR b.sld_eccd_6m > b.sld_eccd_5m * 1.10 OR 
             b.sld_eccd_7m > b.sld_eccd_6m * 1.10 OR b.sld_eccd_8m > b.sld_eccd_7m * 1.10 OR 
             b.sld_eccd_9m > b.sld_eccd_8m * 1.10) THEN 1
        WHEN b.n_meses_cont = 8 AND 
            (b.sld_eccd_1m > a.sld_eccd_0m * 1.10 OR b.sld_eccd_2m > b.sld_eccd_1m * 1.10 OR 
             b.sld_eccd_3m > b.sld_eccd_2m * 1.10 OR b.sld_eccd_4m > b.sld_eccd_3m * 1.10 OR 
             b.sld_eccd_5m > b.sld_eccd_4m * 1.10 OR b.sld_eccd_6m > b.sld_eccd_5m * 1.10 OR 
             b.sld_eccd_7m > b.sld_eccd_6m * 1.10 OR b.sld_eccd_8m > b.sld_eccd_7m * 1.10) THEN 1
        WHEN b.n_meses_cont = 7 AND 
            (b.sld_eccd_1m > a.sld_eccd_0m * 1.10 OR b.sld_eccd_2m > b.sld_eccd_1m * 1.10 OR 
             b.sld_eccd_3m > b.sld_eccd_2m * 1.10 OR b.sld_eccd_4m > b.sld_eccd_3m * 1.10 OR 
             b.sld_eccd_5m > b.sld_eccd_4m * 1.10 OR b.sld_eccd_6m > b.sld_eccd_5m * 1.10 OR 
             b.sld_eccd_7m > b.sld_eccd_6m * 1.10) THEN 1
        WHEN b.n_meses_cont = 6 AND 
            (b.sld_eccd_1m > a.sld_eccd_0m * 1.10 OR b.sld_eccd_2m > b.sld_eccd_1m * 1.10 OR 
             b.sld_eccd_3m > b.sld_eccd_2m * 1.10 OR b.sld_eccd_4m > b.sld_eccd_3m * 1.10 OR 
             b.sld_eccd_5m > b.sld_eccd_4m * 1.10 OR b.sld_eccd_6m > b.sld_eccd_5m * 1.10) THEN 1
        ELSE 0 
    END as flag_reenganche,

    -- FLAG INDETERMINADO
    CASE WHEN a.max_dm_eccd_12m BETWEEN 30 AND 60 THEN 1 ELSE 0 END as flg_indeterminado,

    -- FLAG REPRO INFERIDO (lógica exacta del SQL original)
    CASE  
        WHEN b.dm_eccd_12m > 30 THEN 0
        WHEN b.R_1 + b.R_2 + b.R_3 + b.R_4 + b.R_5 + b.R_6 +
             b.I_1 + b.I_2 + b.I_3 + b.I_4 + b.I_5 + b.I_6 +
             b.M0_1 + b.M0_2 + b.M0_3 + b.M0_4 + b.M0_5 + b.M0_6 = 6 THEN 0
        WHEN (b.M_2 + b.M_3 + b.M_4 + b.M_5 + b.M_6 = 5 AND b.R_1 = 1) OR 
             (b.M_3 + b.M_4 + b.M_5 + b.M_6 = 4 AND b.R_2 = 1) OR 
             (b.M_4 + b.M_5 + b.M_6 = 3 AND b.R_3 = 1) OR 
             (b.M_5 + b.M_6 = 2 AND b.R_4 = 1) OR 
             (b.M_6 = 1 AND b.R_5 = 1 AND b.dm_eccd_12m <= 0) THEN 1
        WHEN (b.M_1 + b.M_2 + b.M_3) = 3 OR (b.M_2 + b.M_3 + b.M_4) = 3 OR 
             (b.M_3 + b.M_4 + b.M_5) = 3 OR (b.M_4 + b.M_5 + b.M_6) = 3 THEN 1
        WHEN (b.M_1 + b.M_2) = 2 OR (b.M_2 + b.M_3) = 2 OR (b.M_3 + b.M_4) = 2 OR 
             (b.M_4 + b.M_5) = 2 OR (b.M_5 + b.M_6) = 2 THEN 0
        WHEN b.M_1 > 0 THEN 1
        WHEN (b.M_1 + b.M_2 + b.M_3 + b.M_4 + b.M_5 + b.M_6) > 0 THEN 0
        ELSE 0 
    END as flg_repro_inferido_ssff,

    -- FLAG REPRO INFERIDO NUEVO
    CASE 
        WHEN b.dm_eccd_12m BETWEEN 0 AND 30 AND
        (CASE  
            WHEN b.dm_eccd_12m > 30 THEN 0
            WHEN b.R_1 + b.R_2 + b.R_3 + b.R_4 + b.R_5 + b.R_6 +
                 b.I_1 + b.I_2 + b.I_3 + b.I_4 + b.I_5 + b.I_6 +
                 b.M0_1 + b.M0_2 + b.M0_3 + b.M0_4 + b.M0_5 + b.M0_6 = 6 THEN 0
            WHEN (b.M_2 + b.M_3 + b.M_4 + b.M_5 + b.M_6 = 5 AND b.R_1 = 1) OR 
                 (b.M_3 + b.M_4 + b.M_5 + b.M_6 = 4 AND b.R_2 = 1) OR 
                 (b.M_4 + b.M_5 + b.M_6 = 3 AND b.R_3 = 1) OR 
                 (b.M_5 + b.M_6 = 2 AND b.R_4 = 1) OR 
                 (b.M_6 = 1 AND b.R_5 = 1 AND b.dm_eccd_12m <= 0) THEN 1
            WHEN (b.M_1 + b.M_2 + b.M_3) = 3 OR (b.M_2 + b.M_3 + b.M_4) = 3 OR 
                 (b.M_3 + b.M_4 + b.M_5) = 3 OR (b.M_4 + b.M_5 + b.M_6) = 3 THEN 1
            WHEN (b.M_1 + b.M_2) = 2 OR (b.M_2 + b.M_3) = 2 OR (b.M_3 + b.M_4) = 2 OR 
                 (b.M_4 + b.M_5) = 2 OR (b.M_5 + b.M_6) = 2 THEN 0
            WHEN b.M_1 > 0 THEN 1
            WHEN (b.M_1 + b.M_2 + b.M_3 + b.M_4 + b.M_5 + b.M_6) > 0 THEN 0
            ELSE 0 
        END) = 1
        THEN 1 ELSE 0 
    END as flg_repro_infe_nuevo

FROM disc_model_owner.ENR_T_RCC_COMPLETA_CS a
LEFT JOIN disc_model_owner.ENR_T_RCC_SALDOS_MENSUALES_CS b
    ON a.codmes = b.codmes
    AND a.key_value = b.key_value
    AND a.sbs_value = b.sbs_value


-- # ==============================================================================
-- # 8. CONSOLIDAR DATOS FINALES
-- # ==============================================================================
DROP TABLE disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_4
CREATE TABLE disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_4 AS
WITH Datos_RENIEC AS (
    SELECT 
        tip_doc,
        key_value,
        (YEAR(fec_nacimiento)*100 + MONTH(fec_nacimiento)) as periodo_nac
    FROM e_perm_aws.t_mst_reniec_rsk
),
Clasificacion_SBS AS (
    SELECT 
        codmes,
        key_value,
        tip_doc,
        pct_clasif_per_m01,
        pct_clasif_dud_m01,
        pct_clasif_def_m01
    FROM e_perm_aws.TBL_RCC_PER_ALLSF_MDL
)
SELECT 
    -- Datos base de T_ALTAS_PP_IBK_CS
    a.codmes,
    a.tip_doc,
    a.ca_tipo_prod,
    a.cod_instit_financiera,
    a.key_value,
    a.sbs_value,

    -- Datos RCC básicos de T_FLAGS_DERIVADOS_CS
    COALESCE(b.sld_gh_0m, 0) as sld_gh_0m,
    COALESCE(b.sld_eccd_0m, 0) as sld_eccd_0m,
    COALESCE(b.dm_eccd_0m, 0) as dm_eccd_0m,
    COALESCE(b.max_dm_eccd_1m, 0) as max_dm_eccd_1m,
    COALESCE(b.max_dm_eccd_2m, 0) as max_dm_eccd_2m,
    COALESCE(b.max_dm_eccd_3m, 0) as max_dm_eccd_3m,
    COALESCE(b.max_dm_eccd_4m, 0) as max_dm_eccd_4m,
    COALESCE(b.max_dm_eccd_5m, 0) as max_dm_eccd_5m,
    COALESCE(b.max_dm_eccd_6m, 0) as max_dm_eccd_6m,
    COALESCE(b.max_dm_eccd_7m, 0) as max_dm_eccd_7m,
    COALESCE(b.max_dm_eccd_8m, 0) as max_dm_eccd_8m,
    COALESCE(b.max_dm_eccd_9m, 0) as max_dm_eccd_9m,
    COALESCE(b.max_dm_eccd_10m, 0) as max_dm_eccd_10m,
    COALESCE(b.max_dm_eccd_11m, 0) as max_dm_eccd_11m,
    COALESCE(b.max_dm_eccd_12m, 0) as max_dm_eccd_12m,
    COALESCE(b.flg_alta_eccd, 1) as flg_alta_eccd,
    COALESCE(b.flg_gh_0m, 0) as flg_gh_0m,

    -- Flags de castigos
    COALESCE(b.flg_cast_0m, 0) as flg_cast_0m,
    COALESCE(b.flg_cast_1m, 0) as flg_cast_1m,
    COALESCE(b.flg_cast_2m, 0) as flg_cast_2m,
    COALESCE(b.flg_cast_3m, 0) as flg_cast_3m,
    COALESCE(b.flg_cast_4m, 0) as flg_cast_4m,
    COALESCE(b.flg_cast_5m, 0) as flg_cast_5m,
    COALESCE(b.flg_cast_6m, 0) as flg_cast_6m,
    COALESCE(b.flg_cast_7m, 0) as flg_cast_7m,
    COALESCE(b.flg_cast_8m, 0) as flg_cast_8m,
    COALESCE(b.flg_cast_9m, 0) as flg_cast_9m,
    COALESCE(b.flg_cast_10m, 0) as flg_cast_10m,
    COALESCE(b.flg_cast_11m, 0) as flg_cast_11m,
    COALESCE(b.flg_cast_12m, 0) as flg_cast_12m,
    COALESCE(b.flg_cast_u24m, 0) as flg_cast_u24m,

    -- Flags de refinanciados
    COALESCE(b.flg_sld_ref_0m, 0) as flg_sld_ref_0m,
    COALESCE(b.flg_sld_ref_1m, 0) as flg_sld_ref_1m,
    COALESCE(b.flg_sld_ref_2m, 0) as flg_sld_ref_2m,
    COALESCE(b.flg_sld_ref_3m, 0) as flg_sld_ref_3m,
    COALESCE(b.flg_sld_ref_4m, 0) as flg_sld_ref_4m,
    COALESCE(b.flg_sld_ref_5m, 0) as flg_sld_ref_5m,
    COALESCE(b.flg_sld_ref_6m, 0) as flg_sld_ref_6m,
    COALESCE(b.flg_sld_ref_7m, 0) as flg_sld_ref_7m,
    COALESCE(b.flg_sld_ref_8m, 0) as flg_sld_ref_8m,
    COALESCE(b.flg_sld_ref_9m, 0) as flg_sld_ref_9m,
    COALESCE(b.flg_sld_ref_10m, 0) as flg_sld_ref_10m,
    COALESCE(b.flg_sld_ref_11m, 0) as flg_sld_ref_11m,
    COALESCE(b.flg_sld_ref_12m, 0) as flg_sld_ref_12m,
    COALESCE(b.flg_sld_ref_u6m, 0) as flg_sld_ref_u6m,

    -- Flags de reestructurados
    COALESCE(b.flg_sld_ree_0m, 0) as flg_sld_ree_0m,
    COALESCE(b.flg_sld_ree_1m, 0) as flg_sld_ree_1m,
    COALESCE(b.flg_sld_ree_2m, 0) as flg_sld_ree_2m,
    COALESCE(b.flg_sld_ree_3m, 0) as flg_sld_ree_3m,
    COALESCE(b.flg_sld_ree_4m, 0) as flg_sld_ree_4m,
    COALESCE(b.flg_sld_ree_5m, 0) as flg_sld_ree_5m,
    COALESCE(b.flg_sld_ree_6m, 0) as flg_sld_ree_6m,
    COALESCE(b.flg_sld_ree_7m, 0) as flg_sld_ree_7m,
    COALESCE(b.flg_sld_ree_8m, 0) as flg_sld_ree_8m,
    COALESCE(b.flg_sld_ree_9m, 0) as flg_sld_ree_9m,
    COALESCE(b.flg_sld_ree_10m, 0) as flg_sld_ree_10m,
    COALESCE(b.flg_sld_ree_11m, 0) as flg_sld_ree_11m,
    COALESCE(b.flg_sld_ree_12m, 0) as flg_sld_ree_12m,
    COALESCE(b.flg_sld_ree_u6m, 0) as flg_sld_ree_u6m,

    -- Flags de judiciales
    COALESCE(b.flg_sld_jud_0m, 0) as flg_sld_jud_0m,
    COALESCE(b.flg_sld_jud_1m, 0) as flg_sld_jud_1m,
    COALESCE(b.flg_sld_jud_2m, 0) as flg_sld_jud_2m,
    COALESCE(b.flg_sld_jud_3m, 0) as flg_sld_jud_3m,
    COALESCE(b.flg_sld_jud_4m, 0) as flg_sld_jud_4m,
    COALESCE(b.flg_sld_jud_5m, 0) as flg_sld_jud_5m,
    COALESCE(b.flg_sld_jud_6m, 0) as flg_sld_jud_6m,
    COALESCE(b.flg_sld_jud_7m, 0) as flg_sld_jud_7m,
    COALESCE(b.flg_sld_jud_8m, 0) as flg_sld_jud_8m,
    COALESCE(b.flg_sld_jud_9m, 0) as flg_sld_jud_9m,
    COALESCE(b.flg_sld_jud_10m, 0) as flg_sld_jud_10m,
    COALESCE(b.flg_sld_jud_11m, 0) as flg_sld_jud_11m,
    COALESCE(b.flg_sld_jud_12m, 0) as flg_sld_jud_12m,
    COALESCE(b.flg_sld_jud_u24m, 0) as flg_sld_jud_u24m,

    -- Otros flags
    COALESCE(b.flg_banc_u12m, 1) as flg_banc_u12m,
    COALESCE(b.performance, 0) as performance,
    COALESCE(b.flag_continuo, 0) as flag_continuo,
    COALESCE(b.flag_reenganche, 0) as flag_reenganche,
    COALESCE(b.flg_indeterminado, 0) as flg_indeterminado,
    COALESCE(b.flg_repro_inferido_ssff, 0) as flg_repro_inferido_ssff,
    COALESCE(b.flg_repro_infe_nuevo, 0) as flg_repro_infe_nuevo,

    -- Saldos mensuales PP
    COALESCE(b.sld_eccd_1m, 0) as sld_eccd_1m,
    COALESCE(b.sld_eccd_2m, 0) as sld_eccd_2m,
    COALESCE(b.sld_eccd_3m, 0) as sld_eccd_3m,
    COALESCE(b.sld_eccd_4m, 0) as sld_eccd_4m,
    COALESCE(b.sld_eccd_5m, 0) as sld_eccd_5m,
    COALESCE(b.sld_eccd_6m, 0) as sld_eccd_6m,
    COALESCE(b.sld_eccd_7m, 0) as sld_eccd_7m,
    COALESCE(b.sld_eccd_8m, 0) as sld_eccd_8m,
    COALESCE(b.sld_eccd_9m, 0) as sld_eccd_9m,
    COALESCE(b.sld_eccd_10m, 0) as sld_eccd_10m,
    COALESCE(b.sld_eccd_11m, 0) as sld_eccd_11m,
    COALESCE(b.sld_eccd_12m, 0) as sld_eccd_12m,

    -- N meses continuos
    COALESCE(b.n_meses_cont, 0) as n_meses_cont,

    -- Edad calculada desde RENIEC
    CASE 
        WHEN r.periodo_nac IS NOT NULL 
        THEN CAST((CAST(a.codmes AS INT)/100*12 + CAST(a.codmes AS INT)%100 - 
                   (r.periodo_nac/100*12 + r.periodo_nac%100))*1.0/12 AS INT)
        ELSE NULL
    END as edad,

    -- Clasificación SBS del mes siguiente
    CASE 
        WHEN c.pct_clasif_def_m01 > 0 OR c.pct_clasif_dud_m01 > 0 OR c.pct_clasif_per_m01 > 0 
        THEN 1 ELSE 0 
    END as flg_mayor_cpp_u1m,

    -- Porcentajes de clasificación (para análisis adicional si es necesario)
    COALESCE(c.pct_clasif_per_m01, 0) as pct_clasif_per_m01,
    COALESCE(c.pct_clasif_dud_m01, 0) as pct_clasif_dud_m01,
    COALESCE(c.pct_clasif_def_m01, 0) as pct_clasif_def_m01

FROM disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_3 a
LEFT JOIN disc_model_owner.ENR_T_FLAGS_DERIVADOS_CS b
    ON a.codmes = b.codmes
    AND a.key_value = b.key_value
    AND a.sbs_value = b.sbs_value
    AND a.cod_instit_financiera = b.cod_instit_financiera
LEFT JOIN Datos_RENIEC r
    ON a.tip_doc = r.tip_doc 
    AND a.key_value = r.key_value
LEFT JOIN Clasificacion_SBS c
    ON DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(b.codmes_origen, '%Y%m')), '%Y%m') = c.codmes
    AND a.key_value = c.key_value 
    AND a.tip_doc = TRIM(c.tip_doc)
WHERE a.codmes >= '202101'


-- # ==============================================================================
-- # 9. APLICAR FILTROS DE MODELAMIENTO Y CALIBRACIÓN FINALES
-- # ==============================================================================
DROP TABLE disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_5
CREATE TABLE disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_5 AS
WITH base AS (
    SELECT 
        *
    FROM disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_4 -- Notiene duplicados
),
datos_con_targets AS (
SELECT 
    *,
    -- TARGETS MENSUALES (para análisis detallado)
    -- Cada target se calcula solo si el codmes tiene la ventana de N meses completa
    -- TARGET 01M
    CASE
        WHEN codmes <= '202606' THEN
            CASE 
                WHEN max_dm_eccd_1m > 60 
                OR flg_cast_1m = 1 
                OR flg_sld_jud_1m = 1 
                OR flg_sld_ref_1m = 1 
                OR flg_sld_ree_1m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_01m,

    -- TARGET 02M
    CASE
        WHEN codmes <= '202605' THEN
            CASE 
                WHEN max_dm_eccd_2m > 60 
                OR flg_cast_2m = 1 
                OR flg_sld_jud_2m = 1 
                OR flg_sld_ref_2m = 1 
                OR flg_sld_ree_2m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_02m,

    -- TARGET 03M
    CASE
        WHEN codmes <= '202604' THEN
            CASE 
                WHEN max_dm_eccd_3m > 60 
                OR flg_cast_3m = 1 
                OR flg_sld_jud_3m = 1 
                OR flg_sld_ref_3m = 1 
                OR flg_sld_ree_3m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_03m,

    -- TARGET 04M
    CASE
        WHEN codmes <= '202603' THEN
            CASE 
                WHEN max_dm_eccd_4m > 60 
                OR flg_cast_4m = 1 
                OR flg_sld_jud_4m = 1 
                OR flg_sld_ref_4m = 1 
                OR flg_sld_ree_4m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_04m,

    -- TARGET 05M
    CASE
        WHEN codmes <= '202602' THEN
            CASE 
                WHEN max_dm_eccd_5m > 60 
                OR flg_cast_5m = 1 
                OR flg_sld_jud_5m = 1 
                OR flg_sld_ref_5m = 1 
                OR flg_sld_ree_5m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_05m,

    -- TARGET 06M
    CASE
        WHEN codmes <= '202601' THEN
            CASE 
                WHEN max_dm_eccd_6m > 60 
                OR flg_cast_6m = 1 
                OR flg_sld_jud_6m = 1 
                OR flg_sld_ref_6m = 1 
                OR flg_sld_ree_6m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_06m,

    -- TARGET 07M
    CASE
        WHEN codmes <= '202512' THEN
            CASE 
                WHEN max_dm_eccd_7m > 60 
                OR flg_cast_7m = 1 
                OR flg_sld_jud_7m = 1 
                OR flg_sld_ref_7m = 1 
                OR flg_sld_ree_7m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_07m,

    -- TARGET 08M
    CASE
        WHEN codmes <= '202511' THEN
            CASE 
                WHEN max_dm_eccd_8m > 60 
                OR flg_cast_8m = 1 
                OR flg_sld_jud_8m = 1 
                OR flg_sld_ref_8m = 1 
                OR flg_sld_ree_8m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_08m,

    -- TARGET 09M
    CASE
        WHEN codmes <= '202510' THEN
            CASE 
                WHEN max_dm_eccd_9m > 60 
                OR flg_cast_9m = 1 
                OR flg_sld_jud_9m = 1 
                OR flg_sld_ref_9m = 1 
                OR flg_sld_ree_9m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_09m,

    -- TARGET 10M
    CASE
        WHEN codmes <= '202509' THEN
            CASE 
                WHEN max_dm_eccd_10m > 60 
                OR flg_cast_10m = 1 
                OR flg_sld_jud_10m = 1 
                OR flg_sld_ref_10m = 1 
                OR flg_sld_ree_10m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_10m,

    -- TARGET 11M
    CASE
        WHEN codmes <= '202508' THEN
            CASE
                WHEN max_dm_eccd_11m > 60 
                OR flg_cast_11m = 1 
                OR flg_sld_jud_11m = 1 
                OR flg_sld_ref_11m = 1 
                OR flg_sld_ree_11m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_11m,

    -- TARGET 12M
    CASE
        WHEN codmes <= '202507' THEN
            CASE
                WHEN max_dm_eccd_12m > 60 
                OR flg_cast_12m = 1 
                OR flg_sld_jud_12m = 1 
                OR flg_sld_ref_12m = 1 
                OR flg_sld_ree_12m = 1 
                THEN 1 ELSE 0 
            END
        ELSE NULL
    END AS target_12m,



    -- -- FLAG DE MODELAMIENTO
    -- CASE 
    --     WHEN duplicado = 1
    --     AND flg_gh_0m = 0
    --     AND edad BETWEEN 21 AND 75
    --     AND sld_eccd_0m BETWEEN 3000 AND 250000
    --     AND flg_sld_ref_0m = 0
    --     AND flg_sld_ree_0m = 0
    --     AND flg_sld_jud_0m = 0
    --     AND flg_cast_0m = 0
    --     AND dm_eccd_0m = 0
    --     AND flg_mayor_cpp_u1m = 0
    --     AND flg_banc_u12m = 1
    --     AND performance >= 6
    --     AND flg_cast_u24m = 0
    --     AND flg_sld_jud_u24m = 0
    --     AND flg_sld_ref_u6m = 0
    --     AND flg_sld_ree_u6m = 0
    --     AND flag_reenganche = 0
    --     AND flg_indeterminado = 0
    --     AND flag_continuo = 1
    --     AND flg_repro_infe_nuevo = 0
    --     AND cod_instit_financiera <> '00004'  -- Excluir Scotiabank
    --     THEN 1 ELSE 0 
    -- END as flg_modelamiento,

        -- FLAG DE CALIBRACION
    -- CASE 
    --     WHEN duplicado = 1
    --     THEN 1 ELSE 0 
    -- END as flg_calibracion
    1 as flg_calib,
    1 as flg_clean

FROM base
)

SELECT
    *
FROM datos_con_targets


-- # ==============================================================================
-- # 10.1 EXTRAYENDO PD VC
-- # ==============================================================================
DROP TABLE disc_model_owner.enr_ec_cdd
CREATE TABLE disc_model_owner.enr_ec_cdd AS
SELECT
    a.*,
    a.ca_tipo_prod AS sub_producto,
    D.probabilidad AS pd_raw,
    case when d.key_value is not null then 1 else 0 end as flg_pd_raw

FROM disc_model_owner.ENR_ORIGEN_PP_REENTRENO_EC_CDD_CS_5 a

-- PD VISION CLIENTE    
LEFT JOIN d_perm_aws.scr_vcadmbnk_final_hist_rsk D -- Info: 202311 - 202608.
        ON CAST(A.codmes AS varchar) = CAST(D.codmes AS varchar)
        AND CAST(A.tip_doc AS varchar) = CAST(D.cod_tip_doc AS varchar)
        AND A.key_value = D.key_value

