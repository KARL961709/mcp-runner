-- =============================================================================================
-- disc_model_owner.enr_altas_monitoreo_calibracion_admtcbk_pre
-- VARIANTE: SIN woe_* ; familias 1..12 ordenadas ; flg_*_03m calculados ;
--          *_ORIGEN (CASTIGO/JUDICIAL/REFINANCIADO/REESTRUCTURADO/MALOS) evaluados con el RCC de
--          2 MESES ANTES del alta (lcodmesm04 = info disponible al originar), no en el mes del alta.
--          Se crean montos/mora _om2 (ventana de mora ampliada a lcodmesm04). flg_cstg/rfnc/jdcl_00m
--          y flg_malo_orig siguen en _0m (mes del alta).
-- =============================================================================================

-- CREATE TABLE disc_model_owner.enr_admtcbk_1_v2_copy 
-- as select * from disc_model_owner.enr_admtcbk_1_v2

DROP TABLE disc_model_owner.enr_admtcbk_1_v2
CREATE TABLE disc_model_owner.enr_admtcbk_1_v2

AS	

-- INSERT INTO disc_model_owner.enr_admtcbk_1_v2 
	
WITH tmp_dim_meses AS (
	select  
		y.codmes, 
        y.calendar_date,
        y.rnk, 
        Row_Number() Over(ORDER BY y.codmes) as num_mes
	from (
		select  date_format(date_parse(a.calendar_date,'%Y-%m-%d'),'%Y%m') codmes,
                date_parse(a.calendar_date,'%Y-%m-%d') calendar_date,
                Row_Number() Over(ORDER BY a.calendar_date DESC) rnk
		from e_perm_aws.t_calendar_summary a
        -- AQUI MODIFICAR EL MES A PROCESAR
        WHERE a.calendar_date <= DATE_FORMAT(date_parse('201903','%Y%m'),'%Y-%m-%d') -- > En el output este periodo es codmes
            and substr(a.calendar_date,9,2) = '01'
	) as y
	where rnk <= 12
), tmp_dim_tiempo as (
	select Y.codmes,
		year(calendar_date) anioactual,
		date_format(date_add('month', 0, Y.calendar_date),'%Y%m') as lcodmesm00,
		date_format(date_add('month', -1, Y.calendar_date),'%Y%m') as lcodmesm01,
		date_format(date_add('month', -2, Y.calendar_date),'%Y%m') as lcodmesm02,
		date_format(date_add('month', -3, Y.calendar_date),'%Y%m') as lcodmesm03,
		date_format(date_add('month', -4, Y.calendar_date),'%Y%m') as lcodmesm04,
		date_format(date_add('month', -5, Y.calendar_date),'%Y%m') as lcodmesm05,
		date_format(date_add('month', -6, Y.calendar_date),'%Y%m') as lcodmesm06,
		date_format(date_add('month', -7, Y.calendar_date),'%Y%m') as lcodmesm07,
		date_format(date_add('month', -8, Y.calendar_date),'%Y%m') as lcodmesm08,
		date_format(date_add('month', -9, Y.calendar_date),'%Y%m') as lcodmesm09,
		date_format(date_add('month', -10, Y.calendar_date),'%Y%m') as lcodmesm10,
		date_format(date_add('month', -11, Y.calendar_date),'%Y%m') as lcodmesm11,
		date_format(date_add('month', -12, Y.calendar_date),'%Y%m') as lcodmesm12,
		date_format(date_add('month', -13, Y.calendar_date),'%Y%m') as lcodmesm13,
		date_format(date_add('month', -14, Y.calendar_date),'%Y%m') as lcodmesm14,
		date_format(date_add('month', -15, Y.calendar_date),'%Y%m') as lcodmesm15,
        date_format(date_add('month', -23, Y.calendar_date),'%Y%m') as lcodmesm23,
		date_format(date_add('month', -25, Y.calendar_date),'%Y%m') as lcodmesm25,
		date_format(date_add('month', -27, Y.calendar_date),'%Y%m') as lcodmesm27,
		date_format(date_add('month', 1, Y.calendar_date),'%Y%m') as ncodmesm01,
		date_format(date_add('month', 2, Y.calendar_date),'%Y%m') as ncodmesm02,
		date_format(date_add('month', 3, Y.calendar_date),'%Y%m') as ncodmesm03,
		date_format(date_add('month', 4, Y.calendar_date),'%Y%m') as ncodmesm04,
		date_format(date_add('month', 5, Y.calendar_date),'%Y%m') as ncodmesm05,
		date_format(date_add('month', 6, Y.calendar_date),'%Y%m') as ncodmesm06,
		date_format(date_add('month', 7, Y.calendar_date),'%Y%m') as ncodmesm07,
		date_format(date_add('month', 8, Y.calendar_date),'%Y%m') as ncodmesm08,
		date_format(date_add('month', 9, Y.calendar_date),'%Y%m') as ncodmesm09,
		date_format(date_add('month', 10, Y.calendar_date),'%Y%m') as ncodmesm10,
		date_format(date_add('month', 11, Y.calendar_date),'%Y%m') as ncodmesm11,
		date_format(date_add('month', 12, Y.calendar_date),'%Y%m') as ncodmesm12
	from tmp_dim_meses Y
	where Y.rnk = 1

-- -------------------------------------------------------------------------------    
-- BASE INICIAL
-- -------------------------------------------------------------------------------    
), tmp_altas_ssff AS (
    SELECT
        a.codmes,
        LTRIM(RTRIM(tipdoc)) AS tipdoc,
        key_value AS key_value,
        '0000000000' AS codunicocli,
        codsbs AS codsbs,
        LTRIM(RTRIM(codempresa)) AS codempresa,
        TRY_CAST(linea_alta AS DOUBLE) AS linea_alta
    FROM (
        SELECT * FROM e_perm_aws.tng_altas_ssff_rsk WHERE CAST(CODMES AS INT) >= 202201 -- INFO 202201-202602
        UNION ALL
        SELECT * FROM D_PERM_AWS.TNG_ALTAS_SSFF_RSK  WHERE CAST(CODMES AS INT) BETWEEN 201901 AND 202112
        ) a
    INNER JOIN tmp_dim_tiempo t on 1=1
    WHERE a.p_codmes = t.lcodmesm02
    AND LTRIM(RTRIM(codempresa)) <> '00002'
), tmp_altas_ibk AS (
    SELECT
        a.codmes,
        LTRIM(RTRIM(ca_tip_doc)) AS tipdoc,
         key_value AS key_value,
        codunicocli,
        codsbs,
        '00002' AS codempresa,
        TRY_CAST(desembolso AS DOUBLE) AS linea_alta
     FROM (
        SELECT * FROM e_perm_aws.tng_altas_ibk_rsk WHERE CAST(CODMES AS INT) >= 202201 -- INFO 202201- 202603
        UNION ALL
        SELECT * FROM D_PERM_AWS.TNG_ALTAS_IBK_RSK WHERE CAST(CODMES AS INT) BETWEEN 201901 AND 202112
        ) a  
    INNER JOIN tmp_dim_tiempo t on 1=1
    where a.p_codmes = t.lcodmesm02
), tmp_altas_tc_ibk_ssff_0 AS (
    SELECT codmes,
            tipdoc,
            key_value,
            codunicocli,
            codsbs,
            codempresa,
            linea_alta
    FROM  tmp_altas_ibk
    UNION ALL
    SELECT codmes,
            tipdoc,
            key_value,
            codunicocli,
            codsbs,
            codempresa,
            linea_alta
    FROM  tmp_altas_ssff
-- -------------------------------------------------------------------------------    
), tmp_altas_tc_ibk_ssff AS (
    SELECT codmes, 
           tipdoc, 
           key_value, 
           codempresa, 
           SUM(linea_alta) as linea_alta
    FROM tmp_altas_tc_ibk_ssff_0 
    GROUP BY codmes, tipdoc, key_value, codempresa
), TBD_ALTAS_SSFF_IBK_SBS AS (
    SELECT DISTINCT
        a.codmes, 
        a.tipdoc as tip_doc, 
        a.key_value,
         RTRIM(LTRIM(a.codempresa)) as cod_instit_financiera,
        b.sbs_value,
        sum(a.linea_alta) as linea_alta
    FROM tmp_altas_tc_ibk_ssff_0 a
    LEFT JOIN (
        -- t_mst_ctarcc_rsk tiene duplicados: se conserva 1 fila por (tip_doc, key_value), la MAS RECIENTE
        -- (fch_actualizacion DESC), filtrando tip_doc='1' y tip_persona='1' (persona natural).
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
    ) b
    ON a.key_value = b.key_value
        AND a.tip_doc = b.tip_doc
    WHERE b.sbs_value IS NOT NULL
    group by 1,2,3,4,5
), tmp_altas_tc_ibk_ssff_sbs AS (
    SELECT 
        b.codmes,
        b.key_value,
        b.tip_doc,
         RTRIM(LTRIM(b.cod_instit_financiera)) as cod_instit_financiera,
        b.sbs_value,
        MAX(
            CASE 
                WHEN 
                    (
                        SUBSTR(cod_cuenta_rcc,4,7) = '1030201' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5030201' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030201' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '1030202' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5030202' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030202' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '1030209' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5030209' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030209' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '10304' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '40304' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '50304' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '60304' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '40302' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5031902' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030209' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '1030203' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5030203' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030203' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '1030613' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '4030613' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5030613' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030613' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '10308' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '40308' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '50308' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '60308' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5031908' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6031908' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5031998' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6031998' 
                        AND b.tipo_credito in ('11','12')
                        AND SUBSTR(cod_cuenta_rcc,1,2) = '14'
                    )
                    OR 
                    (
                        SUBSTR(cod_cuenta_rcc,1,2) = '81' 
                        AND SUBSTR(cod_cuenta_rcc,4,3)='923'
                    )
                THEN b.condicion 
                ELSE NULL 
            END) AS dm_tc, 
        SUM(
            CASE 
                WHEN 
                    (
                        SUBSTR(cod_cuenta_rcc,4,7) = '1030201' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5030201' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030201' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '1030202' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5030202' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030202' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '1030209' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5030209' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030209' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '10304' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '40304' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '50304' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '60304' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '40302' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5031902' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030209' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '1030203' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5030203' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030203' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '1030613' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '4030613' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5030613' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6030613' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '10308' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '40308' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '50308' OR
                        SUBSTR(cod_cuenta_rcc,4,5) = '60308' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5031908' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6031908' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '5031998' OR
                        SUBSTR(cod_cuenta_rcc,4,7) = '6031998' 
                        AND b.tipo_credito in ('11','12')
                        AND SUBSTR(cod_cuenta_rcc,1,2) = '14'
                    )
                    OR 
                    (
                        SUBSTR(cod_cuenta_rcc,1,2) = '81' 
                        AND SUBSTR(cod_cuenta_rcc,4,3)='923'
                    )
                THEN b.saldo 
                ELSE NULL 
            END) AS saldo_tc, 
        b.codmes AS p_codmes
    FROM (
        SELECT * FROM e_perm_aws.t_fact_report_rcc_rsk WHERE cast(codmes as integer)>=201901  
        UNION ALL 
        SELECT * FROM d_perm_aws.t_fact_report_rcc_rsk WHERE CAST(codmes AS integer) BETWEEN 201701 AND 201812
    ) b 
    INNER JOIN tmp_altas_tc_ibk_ssff a
    ON b.tip_doc =a.tipdoc and b.key_value = a.key_value
    INNER JOIN tmp_dim_tiempo t on 1=1
    WHERE b.p_codmes between t.lcodmesm04 AND t.ncodmesm10
    GROUP BY b.codmes, b.key_value, b.tip_doc, b.cod_instit_financiera, b.sbs_value
), tmp_altas_origentc_saldos_dm_SSFF_IBK AS (
    SELECT  
        a.codmes,
        a.key_value,
        a.tip_doc,
        a.cod_instit_financiera,
        MAX(CASE WHEN t.lcodmesm02 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_0m,
        MAX(CASE WHEN t.lcodmesm04 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        MAX(CASE WHEN t.lcodmesm01 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_1m,
        MAX(CASE WHEN t.lcodmesm00 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_2m,
        MAX(CASE WHEN t.ncodmesm01 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_3m,
        MAX(CASE WHEN t.ncodmesm02 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_4m,
        MAX(CASE WHEN t.ncodmesm03 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_5m,
        MAX(CASE WHEN t.ncodmesm04 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_6m,
        MAX(CASE WHEN t.ncodmesm05 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_7m,
        MAX(CASE WHEN t.ncodmesm06 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_8m,
        MAX(CASE WHEN t.ncodmesm07 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_9m,
        MAX(CASE WHEN t.ncodmesm08 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_10m,
        MAX(CASE WHEN t.ncodmesm09 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_11m,
        MAX(CASE WHEN t.ncodmesm10 = b.codmes THEN dm_tc ELSE NULL END) AS dm_tc_12m,
        MAX(CASE WHEN b.codmes BETWEEN t.lcodmesm01 AND t.lcodmesm01 THEN dm_tc ELSE NULL END) AS max_dm_tc_1m,   -- NUEVO
        MAX(CASE WHEN b.codmes BETWEEN t.lcodmesm01 AND t.lcodmesm00 THEN dm_tc ELSE NULL END) AS max_dm_tc_2m,   -- NUEVO
         
		 MAX(
            CASE 
                WHEN b.codmes BETWEEN 
                     t.lcodmesm01 AND 
                    t.ncodmesm01
                THEN dm_tc 
                ELSE NULL 
            END) AS max_dm_tc_3m,
			
		MAX(
            CASE 
                WHEN b.codmes BETWEEN 
                     t.lcodmesm01 AND 
                    t.ncodmesm02
                THEN dm_tc 
            ELSE NULL 
            END) AS max_dm_tc_4m,
		
		MAX(
            CASE 
                WHEN b.codmes BETWEEN 
                     t.lcodmesm01 AND 
                    t.ncodmesm03
                THEN dm_tc 
            ELSE NULL 
            END) AS max_dm_tc_5m,
			
        MAX(
            CASE 
                WHEN b.codmes BETWEEN 
                     t.lcodmesm01 AND 
                    t.ncodmesm04
                THEN dm_tc 
            ELSE NULL 
            END) AS max_dm_tc_6m,
			
        MAX(
            CASE 
                WHEN b.codmes BETWEEN 
                     t.lcodmesm01 AND 
                    t.ncodmesm05
                THEN dm_tc 
            ELSE NULL 
            END) AS max_dm_tc_7m,	
			
        MAX(
            CASE 
                WHEN b.codmes BETWEEN 
                     t.lcodmesm01 AND 
                    t.ncodmesm06
                THEN dm_tc 
            ELSE NULL 
            END) AS max_dm_tc_8m,			
			
        MAX(
            CASE 
                WHEN b.codmes BETWEEN 
                     t.lcodmesm01 AND 
                    t.ncodmesm07
                THEN dm_tc 
                ELSE NULL 
                END) AS max_dm_tc_9m,
				
        MAX(
            CASE 
                WHEN b.codmes BETWEEN 
                     t.lcodmesm01 AND 
                    t.ncodmesm08
                THEN dm_tc 
                ELSE NULL 
            END) AS max_dm_tc_10m,				
				
        MAX(
            CASE 
                WHEN b.codmes BETWEEN 
                     t.lcodmesm01 AND 
                    t.ncodmesm09
                THEN dm_tc 
                ELSE NULL 
            END) AS max_dm_tc_11m,	
				
        MAX(
            CASE 
                WHEN b.codmes BETWEEN 
                     t.lcodmesm01 AND 
                    t.ncodmesm10
                THEN dm_tc 
                ELSE NULL 
            END) AS max_dm_tc_12m,
			
			
        SUM(CASE WHEN t.lcodmesm02 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_0m,              
        SUM(CASE WHEN t.lcodmesm01 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_1m,
        SUM(CASE WHEN t.lcodmesm00 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_2m,
        SUM(CASE WHEN t.ncodmesm01 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_3m,
        SUM(CASE WHEN t.ncodmesm02 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_4m,
        SUM(CASE WHEN t.ncodmesm03 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_5m,
        SUM(CASE WHEN t.ncodmesm04 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_6m,
        SUM(CASE WHEN t.ncodmesm05 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_7m,
        SUM(CASE WHEN t.ncodmesm06 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_8m,
        SUM(CASE WHEN t.ncodmesm07 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_9m,
        SUM(CASE WHEN t.ncodmesm08 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_10m,
        SUM(CASE WHEN t.ncodmesm09 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_11m,
        SUM(CASE WHEN t.ncodmesm10 = b.codmes THEN saldo_tc ELSE NULL END) AS saldo_tc_12m
     FROM TBD_ALTAS_SSFF_IBK_SBS a
    LEFT JOIN tmp_altas_tc_ibk_ssff_sbs b
    ON a.key_value=b.key_value 
        AND a.tip_doc=b.tip_doc 
        AND a.cod_instit_financiera = b.cod_instit_financiera
        AND a.sbs_value = b.sbs_value
    INNER JOIN tmp_dim_tiempo t on 1=1
    GROUP BY a.codmes, a.key_value, a.tip_doc, a.cod_instit_financiera
), tmp_table_altas_origentc_2024_dmooo11 AS (
    SELECT 
        c.codmes,
        c.key_value,
        c.tip_doc,
        c.cod_instit_financiera,
        c.dm_tc_0m,
        c.dm_tc_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        c.dm_tc_1m,
        c.dm_tc_2m,
        c.dm_tc_3m,
        c.dm_tc_4m,
        c.dm_tc_5m,
        c.dm_tc_6m,
        c.dm_tc_7m,
        c.dm_tc_8m,
        c.dm_tc_9m,
        c.dm_tc_10m,
        c.dm_tc_11m,
        c.dm_tc_12m,
        c.max_dm_tc_1m,   -- NUEVO
        c.max_dm_tc_2m,   -- NUEVO
        c.max_dm_tc_3m,
        c.max_dm_tc_4m,   -- NUEVO
        c.max_dm_tc_5m,   -- NUEVO
        c.max_dm_tc_6m,
        c.max_dm_tc_7m,
        c.max_dm_tc_8m,
        c.max_dm_tc_9m,
        c.max_dm_tc_10m,
        c.max_dm_tc_11m,
        c.max_dm_tc_12m,
        c.saldo_tc_0m,              
        c.saldo_tc_1m,
        c.saldo_tc_2m,
        c.saldo_tc_3m,
        c.saldo_tc_4m,
        c.saldo_tc_5m,
        c.saldo_tc_6m,
        c.saldo_tc_7m,
        c.saldo_tc_8m,
        c.saldo_tc_9m,
        c.saldo_tc_10m,
        c.saldo_tc_11m,
        c.saldo_tc_12m, 
        c.missing_1,   -- NUEVO
        c.missing_2,   -- NUEVO
        c.missing_3,   -- NUEVO
        c.missing_4,   -- NUEVO
        c.missing_5,   -- NUEVO
        c.missing_6,
        c.missing_7,
        c.missing_8,
        c.missing_9,
        c.missing_10,
        c.missing_11,
        c.missing,
        c.cc_indeterminado_60_1,   -- NUEVO
        c.cc_indeterminado_60_2,   -- NUEVO
        c.cc_indeterminado_60_3,   -- NUEVO
        c.cc_indeterminado_60_4,   -- NUEVO
        c.cc_indeterminado_60_5,   -- NUEVO
        c.cc_indeterminado_60_6,
        c.cc_indeterminado_60_7,
        c.cc_indeterminado_60_8,
        c.cc_indeterminado_60_9,
        c.cc_indeterminado_60_10,
        c.cc_indeterminado_60_11,
        c.cc_indeterminado_60_12,
        c.tm60_1,   -- NUEVO
        c.tm60_2,   -- NUEVO
        c.tm60_3,   -- NUEVO
        c.tm60_4,   -- NUEVO
        c.tm60_5,   -- NUEVO
        c.tm60_6,
        c.tm60_7,
        c.tm60_8,
        c.tm60_9,
        c.tm60_10,
        c.tm60_11,
        c.tm60_12,
		
        CASE 
            WHEN c.missing_1 = 1 THEN -1
            WHEN tm60_1 = 1 THEN 1
            WHEN cc_indeterminado_60_1 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_1,   -- NUEVO
        CASE 
            WHEN c.missing_2 = 2 THEN -1
            WHEN tm60_2 = 1 THEN 1
            WHEN c.missing_2 > 1 THEN -1 
            WHEN cc_indeterminado_60_2 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_2,   -- NUEVO
        CASE 
            WHEN c.missing_3 = 3 THEN -1
            WHEN tm60_3 = 1 THEN 1
            WHEN c.missing_3 > 1 THEN -1 
            WHEN cc_indeterminado_60_3 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_3,   -- NUEVO
        CASE 
            WHEN c.missing_4 = 4 THEN -1
            WHEN tm60_4 = 1 THEN 1
            WHEN c.missing_4 > 2 THEN -1 
            WHEN cc_indeterminado_60_4 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_4,   -- NUEVO
        CASE 
            WHEN c.missing_5 = 5 THEN -1
            WHEN tm60_5 = 1 THEN 1
            WHEN c.missing_5 > 2 THEN -1 
            WHEN cc_indeterminado_60_5 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_5,   -- NUEVO
        CASE 
            WHEN c.missing_6 = 6 THEN -1
            WHEN tm60_6 = 1 THEN 1
            WHEN c.missing_6 > 3 THEN -1 
            WHEN cc_indeterminado_60_6 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_6,
        CASE 
            WHEN c.missing_7 = 7 THEN -1
            WHEN tm60_7 = 1 THEN 1
            WHEN c.missing_7 > 3 THEN -1 
            WHEN cc_indeterminado_60_7 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_7,
        CASE 
            WHEN c.missing_8 = 8 THEN -1
            WHEN tm60_8 = 1 THEN 1
            WHEN c.missing_8 > 4 THEN -1 
            WHEN cc_indeterminado_60_8 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_8,
        CASE 
            WHEN c.missing_9 = 9 THEN -1
            WHEN tm60_9 = 1 THEN 1
            WHEN c.missing_9 > 4 THEN -1 
            WHEN cc_indeterminado_60_9 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_9,
        CASE 
            WHEN c.missing_10 = 10 THEN -1
            WHEN tm60_10 = 1 THEN 1
            WHEN c.missing_10 > 5 THEN -1 
            WHEN cc_indeterminado_60_10 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_10,
        CASE 
            WHEN c.missing_11 = 11 THEN -1
            WHEN tm60_11 = 1 THEN 1
            WHEN c.missing_11 > 5 THEN -1 
            WHEN cc_indeterminado_60_11 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_11,
        CASE 
            WHEN c.missing = 12 THEN -1
            WHEN tm60_12 = 1 THEN 1
            WHEN c.missing > 6 THEN -1 
            WHEN cc_indeterminado_60_12 = 1 THEN -1
            ELSE 0 
        END AS flg_cc_default_desc_60_12,
			
						
			
        CASE 
            WHEN c.missing_1 = 1 THEN '1.UNCASHED'
            WHEN tm60_1 = 1 THEN '2.MALO'
            WHEN cc_indeterminado_60_1 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_1,   -- NUEVO
        CASE 
            WHEN c.missing_2 = 2 THEN '1.UNCASHED'
            WHEN tm60_2 = 1 THEN '2.MALO'
            WHEN c.missing_2 > 1 THEN '3.INSUFICIENTE' 
            WHEN cc_indeterminado_60_2 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_2,   -- NUEVO
        CASE 
            WHEN c.missing_3 = 3 THEN '1.UNCASHED'
            WHEN tm60_3 = 1 THEN '2.MALO'
            WHEN c.missing_3 > 1 THEN '3.INSUFICIENTE' 
            WHEN cc_indeterminado_60_3 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_3,   -- NUEVO
        CASE 
            WHEN c.missing_4 = 4 THEN '1.UNCASHED'
            WHEN tm60_4 = 1 THEN '2.MALO'
            WHEN c.missing_4 > 2 THEN '3.INSUFICIENTE' 
            WHEN cc_indeterminado_60_4 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_4,   -- NUEVO
        CASE 
            WHEN c.missing_5 = 5 THEN '1.UNCASHED'
            WHEN tm60_5 = 1 THEN '2.MALO'
            WHEN c.missing_5 > 2 THEN '3.INSUFICIENTE' 
            WHEN cc_indeterminado_60_5 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_5,   -- NUEVO
        CASE 
            WHEN c.missing_6 = 6 THEN '1.UNCASHED'
            WHEN tm60_6 = 1 THEN '2.MALO'
            WHEN c.missing_6 > 3 THEN '3.INSUFICIENTE' 
            WHEN cc_indeterminado_60_6 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_6,
        CASE 
            WHEN c.missing_7 = 7 THEN '1.UNCASHED'
            WHEN tm60_7 = 1 THEN '2.MALO'
            WHEN c.missing_7 > 3 THEN '3.INSUFICIENTE' 
            WHEN cc_indeterminado_60_7 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_7,
        CASE 
            WHEN c.missing_8 = 8 THEN '1.UNCASHED'
            WHEN tm60_8 = 1 THEN '2.MALO'
            WHEN c.missing_8 > 4 THEN '3.INSUFICIENTE' 
            WHEN cc_indeterminado_60_8 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_8,
        CASE 
            WHEN c.missing_9 = 9 THEN '1.UNCASHED'
            WHEN tm60_9 = 1 THEN '2.MALO'
            WHEN c.missing_9 > 4 THEN '3.INSUFICIENTE' 
            WHEN cc_indeterminado_60_9 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_9,
        CASE 
            WHEN c.missing_10 = 10 THEN '1.UNCASHED'
            WHEN tm60_10 = 1 THEN '2.MALO'
            WHEN c.missing_10 > 5 THEN '3.INSUFICIENTE' 
            WHEN cc_indeterminado_60_10 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_10,
        CASE 
            WHEN c.missing_11 = 11 THEN '1.UNCASHED'
            WHEN tm60_11 = 1 THEN '2.MALO'
            WHEN c.missing_11 > 5 THEN '3.INSUFICIENTE' 
            WHEN cc_indeterminado_60_11 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_11,
        CASE 
            WHEN c.missing = 12 THEN '1.UNCASHED'
            WHEN tm60_12 = 1 THEN '2.MALO'
            WHEN c.missing > 6 THEN '3.INSUFICIENTE' 
            WHEN cc_indeterminado_60_12 = 1 THEN '4.INDETERMINADO' 
            ELSE '5.BUENO' 
        END AS cc_default_desc_60_12

    FROM (
        SELECT  
            b.codmes,
            b.key_value,
            b.tip_doc,
            b.cod_instit_financiera,
            b.dm_tc_0m,
            b.dm_tc_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
            b.dm_tc_1m,
            b.dm_tc_2m,
            b.dm_tc_3m,
            b.dm_tc_4m,
            b.dm_tc_5m,
            b.dm_tc_6m,
            b.dm_tc_7m,
            b.dm_tc_8m,
            b.dm_tc_9m,
            b.dm_tc_10m,
            b.dm_tc_11m,
            b.dm_tc_12m,
            b.max_dm_tc_1m,   -- NUEVO
            b.max_dm_tc_2m,   -- NUEVO
            b.max_dm_tc_3m,
            b.max_dm_tc_4m,   -- NUEVO
            b.max_dm_tc_5m,   -- NUEVO
            b.max_dm_tc_6m,
            b.max_dm_tc_7m,
            b.max_dm_tc_8m,
            b.max_dm_tc_9m,
            b.max_dm_tc_10m,
            b.max_dm_tc_11m,
            b.max_dm_tc_12m,
            b.saldo_tc_0m,              
            b.saldo_tc_1m,
            b.saldo_tc_2m,
            b.saldo_tc_3m,
            b.saldo_tc_4m,
            b.saldo_tc_5m,
            b.saldo_tc_6m,
            b.saldo_tc_7m,
            b.saldo_tc_8m,
            b.saldo_tc_9m,
            b.saldo_tc_10m,
            b.saldo_tc_11m,
            b.saldo_tc_12m, 
            b.missing_1,   -- NUEVO
            b.missing_2,   -- NUEVO
            b.missing_3,   -- NUEVO
            b.missing_4,   -- NUEVO
            b.missing_5,   -- NUEVO
            b.missing_6,
            b.missing_7,
            b.missing_8,
            b.missing_9,
            b.missing_10,
            b.missing_11,
            b.missing,
            CASE WHEN max_dm_tc_1m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_1,   -- NUEVO
            CASE WHEN max_dm_tc_2m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_2,   -- NUEVO
            CASE WHEN max_dm_tc_3m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_3,   -- NUEVO
            CASE WHEN max_dm_tc_4m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_4,   -- NUEVO
            CASE WHEN max_dm_tc_5m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_5,   -- NUEVO
            CASE WHEN max_dm_tc_6m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_6,
            CASE WHEN max_dm_tc_7m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_7,
            CASE WHEN max_dm_tc_8m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_8,
            CASE WHEN max_dm_tc_9m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_9,
            CASE WHEN max_dm_tc_10m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_10,
            CASE WHEN max_dm_tc_11m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_11,
            CASE WHEN max_dm_tc_12m BETWEEN 9 AND 60 THEN 1 ELSE 0 END AS cc_indeterminado_60_12,
            
            CASE WHEN max_dm_tc_1m > 60 THEN 1 ELSE 0 END AS tm60_1,   -- NUEVO
            CASE WHEN max_dm_tc_2m > 60 THEN 1 ELSE 0 END AS tm60_2,   -- NUEVO
            CASE WHEN max_dm_tc_3m > 60 THEN 1 ELSE 0 END AS tm60_3,   -- NUEVO
            CASE WHEN max_dm_tc_4m > 60 THEN 1 ELSE 0 END AS tm60_4,   -- NUEVO
            CASE WHEN max_dm_tc_5m > 60 THEN 1 ELSE 0 END AS tm60_5,   -- NUEVO
            CASE WHEN max_dm_tc_6m > 60 THEN 1 ELSE 0 END AS tm60_6,
            CASE WHEN max_dm_tc_7m > 60 THEN 1 ELSE 0 END AS tm60_7,
            CASE WHEN max_dm_tc_8m > 60 THEN 1 ELSE 0 END AS tm60_8,
            CASE WHEN max_dm_tc_9m > 60 THEN 1 ELSE 0 END AS tm60_9,
            CASE WHEN max_dm_tc_10m > 60 THEN 1 ELSE 0 END AS tm60_10,
            CASE WHEN max_dm_tc_11m > 60 THEN 1 ELSE 0 END AS tm60_11,
            CASE WHEN max_dm_tc_12m > 60 THEN 1 ELSE 0 END AS tm60_12
        FROM (
            SELECT 
                a.codmes,
                a.key_value,
                a.tip_doc,
                a.cod_instit_financiera,
                a.dm_tc_0m,
                a.dm_tc_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
                a.dm_tc_1m,
                a.dm_tc_2m,
                a.dm_tc_3m,
                a.dm_tc_4m,
                a.dm_tc_5m,
                a.dm_tc_6m,
                a.dm_tc_7m,
                a.dm_tc_8m,
                a.dm_tc_9m,
                a.dm_tc_10m,
                a.dm_tc_11m,
                a.dm_tc_12m,
                a.max_dm_tc_1m,   -- NUEVO
                a.max_dm_tc_2m,   -- NUEVO
                a.max_dm_tc_3m,
                a.max_dm_tc_4m,
                a.max_dm_tc_5m,
                a.max_dm_tc_6m,
                a.max_dm_tc_7m,
                a.max_dm_tc_8m,
                a.max_dm_tc_9m,
                a.max_dm_tc_10m,
                a.max_dm_tc_11m,
                a.max_dm_tc_12m,
                a.saldo_tc_0m,              
                a.saldo_tc_1m,
                a.saldo_tc_2m,
                a.saldo_tc_3m,
                a.saldo_tc_4m,
                a.saldo_tc_5m,
                a.saldo_tc_6m,
                a.saldo_tc_7m,
                a.saldo_tc_8m,
                a.saldo_tc_9m,
                a.saldo_tc_10m,
                a.saldo_tc_11m,
                a.saldo_tc_12m, 
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END)),0) AS missing_1,   -- NUEVO
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_2m IS NULL THEN 1 ELSE 0 END)),0) AS missing_2,   -- NUEVO
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_2m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_3m IS NULL THEN 1 ELSE 0 END)),0) AS missing_3,   -- NUEVO
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_2m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_3m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_4m IS NULL THEN 1 ELSE 0 END)),0) AS missing_4,   -- NUEVO
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_2m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_3m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_4m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_5m IS NULL THEN 1 ELSE 0 END)),0) AS missing_5,   -- NUEVO
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_2m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_3m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_4m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_5m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_6m IS NULL THEN 1 ELSE 0 END)),0) AS missing_6,
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_2m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_3m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_4m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_5m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_6m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_7m IS NULL THEN 1 ELSE 0 END)),0) AS missing_7,
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_2m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_3m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_4m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_5m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_6m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_7m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_8m IS NULL THEN 1 ELSE 0 END)),0) AS missing_8,
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_2m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_3m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_4m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_5m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_6m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_7m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_8m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_9m IS NULL THEN 1 ELSE 0 END)),0) AS missing_9,
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_2m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_3m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_4m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_5m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_6m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_7m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_8m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_9m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_10m IS NULL THEN 1 ELSE 0 END)),0) AS missing_10,
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_2m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_3m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_4m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_5m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_6m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_7m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_8m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_9m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_10m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_11m IS NULL THEN 1 ELSE 0 END)),0) AS missing_11,
                COALESCE((
                    (CASE WHEN saldo_tc_1m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_2m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_3m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_4m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_5m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_6m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_7m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_8m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_9m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_10m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_11m IS NULL THEN 1 ELSE 0 END) +
                    (CASE WHEN saldo_tc_12m IS NULL THEN 1 ELSE 0 END)),0) AS missing
            FROM tmp_altas_origentc_saldos_dm_SSFF_IBK a
            ) b
        ) c
), tmp_rcc_flg as (
    SELECT 
            b.codmes, 
            b.tip_doc, 
            b.sbs_value,
            MAX(CASE WHEN b.cod_clasificacion_deudor IN ('2','3','4') THEN 1 ELSE 0 END) AS flg_mayor_cpp,
            SUM(CASE WHEN SUBSTR(b.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(b.cod_cuenta_rcc, 4, 3) IN ('302', '925') THEN  B.SALDO ELSE NULL END) AS monto_cast,
            SUM(CASE 
                    WHEN ((SUBSTR(b.cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(b.cod_cuenta_rcc,4,1) IN ('4')) OR 
                        (SUBSTR(b.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(b.cod_cuenta_rcc, 4, 1) IN ('1405', '1406') AND SUBSTR(b.cod_cuenta_rcc, 7, 2) in ('19')) )
                    AND b.cod_clasificacion_deudor <> '8'
                    THEN  B.saldo ELSE NULL END ) AS sld_ref,
            SUM(CASE 
                    WHEN 
                        (
                            (SUBSTR(b.cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(b.cod_cuenta_rcc,4,1) IN ('3')) 
                            OR (SUBSTR(b.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(b.cod_cuenta_rcc, 4, 1) IN ('1405', '1406') 
                            AND SUBSTR(b.cod_cuenta_rcc, 7, 2) in ('22'))
                        )
                        AND b.cod_clasificacion_deudor <> '8'
                    THEN  B.saldo 
                    ELSE NULL 
                END) AS sld_ree,
            SUM(CASE 
                    WHEN SUBSTR(b.cod_cuenta_rcc,1,2) IN ('14') AND SUBSTR(b.cod_cuenta_rcc,4,1) IN ('6')
                        AND b.cod_clasificacion_deudor <> '8'
                    THEN  B.saldo 
                    ELSE NULL 
                END) AS sld_jud,
            SUM( 
                CASE 
                    WHEN
                        (
                            (
                                (SUBSTR(b.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(b.cod_cuenta_rcc, 4, 3) in ('923')) or 
                                (SUBSTR(b.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(b.cod_cuenta_rcc, 4, 3) like ('720506')) or
                                (SUBSTR(b.cod_cuenta_rcc, 1, 2) = '14' AND SUBSTR(b.cod_cuenta_rcc, 4, 1) in ('1', '3', '4', '5', '6')) or 
                                (SUBSTR(b.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(b.cod_cuenta_rcc, 4, 3) in ('302', '925'))
                            ) 
                            AND b.tipo_credito in ('11','12','13')
                        ) 
                        OR
                        (
                            (
                                (SUBSTR(b.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(b.cod_cuenta_rcc, 4, 3) in ('302', '925'))
                            ) 
                            AND b.tipo_credito in ('99')
                        )
                     THEN b.saldo 
                    ELSE NULL 
                END) AS sld_bank,
            MAX(CASE 
                    WHEN SUBSTR(b.cod_cuenta_rcc,1,2) IN ('14') 
                        AND SUBSTR(b.cod_cuenta_rcc,4,1) IN ('1','3','4','5','6') 
                        AND b.cod_clasificacion_deudor <> '8'
                    THEN  B.CONDICION 
                    ELSE NULL 
                END) AS dm_sf,
            MAX(CASE 
                    WHEN SUBSTR(b.cod_cuenta_rcc,1,2) IN ('14') 
                        AND SUBSTR(b.cod_cuenta_rcc,4,1) IN ('1','3','4','5','6') 
                        AND b.cod_clasificacion_deudor <> '8' AND b.cod_instit_financiera='00002'
                    THEN B.CONDICION 
                    ELSE NULL 
                END) AS dm_ibk,
            b.codmes AS p_codmes
        FROM (
            SELECT * FROM e_perm_aws.t_fact_report_rcc_rsk WHERE cast(codmes as integer)>=201901  
            UNION ALL 
            SELECT * FROM d_perm_aws.t_fact_report_rcc_rsk WHERE CAST(codmes AS integer) BETWEEN 201701 AND 201812
        ) b 
        INNER JOIN TBD_ALTAS_SSFF_IBK_SBS a ON a.tip_doc=b.tip_doc and a.sbs_value=b.sbs_value
        INNER JOIN tmp_dim_tiempo t on 1=1
        WHERE b.p_codmes between t.lcodmesm27 AND t.ncodmesm10
        GROUP BY 1, 2, 3
), tmp_table_altas_origentc_2024_dm2 AS (
    SELECT 
        a.codmes, 
        a.tip_doc, 
        a.key_value,
        a.cod_instit_financiera,
        MAX(
            CASE 
                WHEN b.codmes = t.lcodmesm04 
                    AND b.flg_mayor_cpp = 1
                THEN 1 
                ELSE 0 
            END) AS flg_mayor_cpp_m1,
			
        SUM(CASE WHEN 
                    t.lcodmesm02 = b.codmes 
                    THEN monto_cast 
                    ELSE NULL 
                END) AS cast_0m, 
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm09 AND t.lcodmesm04
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_u6m,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm12 AND t.lcodmesm04
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_u9m,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm15 AND t.lcodmesm04
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_u12m,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                        t.lcodmesm27 AND t.lcodmesm04
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_u24m,

        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.lcodmesm01
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_1m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.lcodmesm00
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_2m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm01
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_3m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm02
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_4m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm03
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_5m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm04
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_6m,  

        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm05
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_7m,  

        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm06
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_8m, 
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm07
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_9m,
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm08
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_10m,			
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm09
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_11m,						
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm10
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_12m,
        
        SUM(CASE WHEN 
                        t.lcodmesm02 = b.codmes 
                    THEN sld_ref ELSE NULL END) AS sld_ref_0m, 
        
        SUM(CASE WHEN b.codmes BETWEEN 
                                t.lcodmesm09 AND t.lcodmesm04
                    THEN sld_ref ELSE NULL END) AS sld_ref_u6m,

        SUM(CASE WHEN b.codmes BETWEEN 
                                t.lcodmesm12 AND t.lcodmesm04
                    THEN sld_ref ELSE NULL END) AS sld_ref_u9m,
        SUM(CASE WHEN b.codmes BETWEEN 
                                t.lcodmesm15 AND t.lcodmesm04
                THEN sld_ref ELSE NULL END) AS sld_ref_u12m,
        
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.lcodmesm01
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_1m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.lcodmesm00
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_2m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm01
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_3m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm02
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_4m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm03
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_5m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm04
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_6m,
			
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm05
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_7m,			
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm06
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_8m,			
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm07
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_9m,  

        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm08
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_10m,  

        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm09
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_11m,  

        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm10
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_12m,
        
        SUM(CASE WHEN 
                    t.lcodmesm02 = b.codmes 
                    THEN sld_ree 
                    ELSE NULL 
                END) AS sld_ree_0m, 
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm06 AND t.lcodmesm04
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_u3m,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm06 AND t.lcodmesm04
                THEN monto_cast 
                ELSE NULL 
            END) AS cast_u3m,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm06 AND t.lcodmesm04
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_u3m,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm06 AND t.lcodmesm04
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_u3m,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm09 AND t.lcodmesm04
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_u6m,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm12 AND t.lcodmesm04
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_u9m,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm15 AND t.lcodmesm04
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_u12m,
        
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.lcodmesm01
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_1m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.lcodmesm00
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_2m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm01
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_3m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm02
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_4m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm03
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_5m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm04
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_6m,    


        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm05
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_7m, 

        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm06
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_8m, 
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm07
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_9m, 

        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm08
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_10m, 

        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm09
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_11m, 

        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm10
                THEN sld_ree 
                ELSE NULL 
            END) AS sld_ree_12m,
        
        SUM(CASE WHEN 
                t.lcodmesm02 = b.codmes 
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_0m,
        SUM(CASE WHEN t.lcodmesm04 = b.codmes THEN monto_cast ELSE NULL END) AS cast_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        SUM(CASE WHEN t.lcodmesm04 = b.codmes THEN sld_ref    ELSE NULL END) AS sld_ref_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        SUM(CASE WHEN t.lcodmesm04 = b.codmes THEN sld_ree    ELSE NULL END) AS sld_ree_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        SUM(CASE WHEN t.lcodmesm04 = b.codmes THEN sld_jud    ELSE NULL END) AS sld_jud_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04) 
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm09 AND t.lcodmesm04
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_u6m,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm12 AND t.lcodmesm04
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_u9m,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm15 AND t.lcodmesm04
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_u12m,			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm27 AND t.lcodmesm04
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_u24m,
            
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.lcodmesm01
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_1m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.lcodmesm00
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_2m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm01
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_3m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm02
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_4m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm03
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_5m,   -- NUEVO (mes 1-5 completado)
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm04
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_6m,
			
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm05
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_7m,			
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm06
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_8m,			
			
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm07
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_9m,
			
			
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm08
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_10m,		


        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm09
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_11m,			

        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm01 AND t.ncodmesm10
                THEN sld_jud 
                ELSE NULL 
            END) AS sld_jud_12m,
      
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    t.lcodmesm15 AND t.lcodmesm04
                THEN sld_bank 
                ELSE NULL 
            END) AS sld_bank_u12m,
        a.codmes as p_codmes
    FROM TBD_ALTAS_SSFF_IBK_SBS a
    INNER JOIN tmp_dim_tiempo t on 1=1
    LEFT JOIN tmp_rcc_flg b  
    ON a.tip_doc = b.tip_doc AND a.sbs_value = b.sbs_value
    GROUP BY 1, 2, 3, 4
), 



tmp_flg_garant_hip_convenio AS (
    SELECT 
        a.codmes, 
        a.tip_doc, 
        a.key_value,
        MAX(CASE WHEN c.cons_salgarhip > 0 THEN 1 ELSE 0 END) AS flg_garant_hip, 
        MAX(CASE WHEN c.cons_salprestnorevconv>0 or c.cons_salprestrevconv>0 or c.cons_salpresconvob>0 THEN 1 ELSE 0 END) AS flg_convenio 
    FROM TBD_ALTAS_SSFF_IBK_SBS a
    INNER JOIN tmp_dim_tiempo t ON 1=1   -- NUEVO: trae lcodmesm04 (= alta-2) para aplicar el desfase de 2 meses
    LEFT JOIN e_perm_aws.t_consolidado_rsk c  -- 201701-202607
    ON a.sbs_value = c.sbs_value AND t.lcodmesm04 = c.cons_periodo   -- MODIFICADO: desfase de 2 meses. Antes: a.codmes (mes de alta). Ahora: lcodmesm04 = alta-2.
    GROUP BY 1,2,3
), tmp_edad as (
    select distinct a.tip_doc, 
                    a.key_value, 
                    year(cast(a.fec_nacimiento as date))*100+month(cast(a.fec_nacimiento as date)) periodo_nac 
    from e_perm_aws.t_mst_reniec_rsk a
    inner join tmp_altas_tc_ibk_ssff b 
    on a.tip_doc = b.tipdoc  and a.key_value = b.key_value
), tmp_fraude as (
    select 
            a.tip_doc, 
            a.key_value, 
            a.my_rank 
    from ( select   tip_doc,
                    key_value,
                    rank() over (partition by tip_doc, key_value  order by id_tabla desc) as my_rank
            from e_perm_aws.t_mst_fraude_rsk ) a -- 202106-202603
    inner join tmp_altas_tc_ibk_ssff b 
    on a.tip_doc = b.tipdoc and a.key_value = b.key_value
    where a.my_rank=1
), table_altas_origentc_2024_dmooo3 AS (
    SELECT 
        a.codmes, 
        a.tip_doc, 
        a.key_value, 
        a.cod_instit_financiera, 
        a.linea_alta,
        a.edad,
        CASE WHEN a.edad BETWEEN 21 AND 75 THEN 1 ELSE 0 END AS flg_edad, 
        a.dm_tc_0m, 
        a.dm_tc_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        CASE WHEN a.dm_tc_0m>0 THEN 1 ELSE 0 END AS flg_malos_origen,
        CASE WHEN a.dm_tc_om2>0 THEN 1 ELSE 0 END AS flg_malos_origen_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        a.dm_tc_1m, 
        a.dm_tc_2m, 
        a.dm_tc_3m, 
        a.dm_tc_4m, 
        a.dm_tc_5m, 
        a.dm_tc_6m, 
        a.dm_tc_7m, 
        a.dm_tc_8m, 
        a.dm_tc_9m, 
        a.dm_tc_10m, 
        a.dm_tc_11m, 
        a.dm_tc_12m,
		
		a.tm60_1,   -- NUEVO
		a.tm60_2,   -- NUEVO
		a.tm60_3,   -- NUEVO
		a.tm60_4,   -- NUEVO
		a.tm60_5,   -- NUEVO
		a.tm60_6,
		a.tm60_7,
		a.tm60_8,
		a.tm60_9,
		a.tm60_10,
		a.tm60_11,
		a.tm60_12,
		
        a.max_dm_tc_1m,   -- NUEVO
        a.max_dm_tc_2m,   -- NUEVO
        a.max_dm_tc_3m,
        a.max_dm_tc_4m,   -- NUEVO
        a.max_dm_tc_5m,   -- NUEVO
        a.max_dm_tc_6m,
        a.max_dm_tc_7m,
        a.max_dm_tc_8m,
        a.max_dm_tc_9m,
        a.max_dm_tc_10m,
        a.max_dm_tc_11m,
        a.max_dm_tc_12m,
		
        a.cc_default_desc_60_1,   -- NUEVO
        a.cc_default_desc_60_2,   -- NUEVO
        a.cc_default_desc_60_3,   -- NUEVO
        a.cc_default_desc_60_4,   -- NUEVO
        a.cc_default_desc_60_5,   -- NUEVO
        a.cc_default_desc_60_6,
        a.cc_default_desc_60_7,
        a.cc_default_desc_60_8,
        a.cc_default_desc_60_9,
        a.cc_default_desc_60_10,
        a.cc_default_desc_60_11,
        a.cc_default_desc_60_12,
        
		a.flg_cc_default_desc_60_1,   -- NUEVO
		a.flg_cc_default_desc_60_2,   -- NUEVO
		a.flg_cc_default_desc_60_3,   -- NUEVO
		a.flg_cc_default_desc_60_4,   -- NUEVO
		a.flg_cc_default_desc_60_5,   -- NUEVO
		a.flg_cc_default_desc_60_6,
		a.flg_cc_default_desc_60_7,
		a.flg_cc_default_desc_60_8,
		a.flg_cc_default_desc_60_9,
		a.flg_cc_default_desc_60_10,
		a.flg_cc_default_desc_60_11,
		a.flg_cc_default_desc_60_12,
		
        CASE WHEN b.cast_0m>0 THEN 1 ELSE 0 END flg_cast_0m,
        CASE WHEN b.cast_om2>0    THEN 1 ELSE 0 END flg_cast_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        CASE WHEN b.cast_u6m>0 THEN 1 ELSE 0 END flg_cast_u6m,
        CASE WHEN b.cast_u9m>0 THEN 1 ELSE 0 END flg_cast_u9m,
        CASE WHEN b.cast_u12m>0 THEN 1 ELSE 0 END flg_cast_u12m,
        CASE WHEN b.cast_u24m>0 THEN 1 ELSE 0 END flg_cast_u24m,
        CASE WHEN b.sld_ref_0m>0 THEN 1 ELSE 0 END flg_sld_ref_0m,
        CASE WHEN b.sld_ref_om2>0 THEN 1 ELSE 0 END flg_sld_ref_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        CASE WHEN b.sld_ref_u6m>0 THEN 1 ELSE 0 END flg_sld_ref_u6m, 
        CASE WHEN b.sld_ref_u9m>0 THEN 1 ELSE 0 END flg_sld_ref_u9m, 
        CASE WHEN b.sld_ref_u12m>0 THEN 1 ELSE 0 END flg_sld_ref_u12m, 
        CASE WHEN b.sld_ree_0m>0 THEN 1 ELSE 0 END flg_sld_ree_0m,
        CASE WHEN b.sld_ree_om2>0 THEN 1 ELSE 0 END flg_sld_ree_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        CASE WHEN b.sld_ree_u6m>0 THEN 1 ELSE 0 END flg_sld_ree_u6m,
        CASE WHEN b.sld_jud_0m>0 THEN 1 ELSE 0 END flg_sld_jud_0m,
        CASE WHEN b.sld_jud_om2>0 THEN 1 ELSE 0 END flg_sld_jud_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        CASE WHEN b.sld_jud_u6m>0 THEN 1 ELSE 0 END flg_sld_jud_u6m,
        CASE WHEN b.cast_u3m>0 THEN 1 ELSE 0 END flg_cast_u3m,
        CASE WHEN b.sld_ref_u3m>0 THEN 1 ELSE 0 END flg_sld_ref_u3m,
        CASE WHEN b.sld_jud_u3m>0 THEN 1 ELSE 0 END flg_sld_jud_u3m,
        CASE WHEN b.sld_jud_u9m>0 THEN 1 ELSE 0 END flg_sld_jud_u9m,
        CASE WHEN b.sld_jud_u12m>0 THEN 1 ELSE 0 END flg_sld_jud_u12m,
        CASE WHEN b.sld_jud_u24m>0 THEN 1 ELSE 0 END flg_sld_jud_u24m,  
        CASE WHEN b.sld_bank_u12m>0 THEN 1 ELSE 0 END flg_banc_u12m, 
        c.flg_garant_hip,
        c.flg_convenio, 
        CASE WHEN d.key_value IS NOT NULL THEN 1 ELSE 0 END AS flg_fraude,
        e.nombre_instit_financiera,
        e.nombre_tipo_inst_financiera,
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_1 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_1m,   -- NUEVO
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_2 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_2m,   -- NUEVO
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_3 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_3m,   -- NUEVO
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_4 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_4m,   -- NUEVO
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_5 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_5m,   -- NUEVO
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_6 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_6m,
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_7 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_7m,
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_8 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_8m,
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_9 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_9m,
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_10 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_10m,
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_11 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_11m,
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.flg_cc_default_desc_60_12 DESC, a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_12m,
        CASE 
            WHEN nombre_instit_financiera IN ('B B V A BANCO CONTINENTAL', 'FINANCIERA UNO (OESCHLE)', 'BANCO INTERNACIONAL DEL PERÚ', 'BANCO FALABELLA PERÚ S A', 'BANCO DE CREDITO DEL PERÚ', 'SCOTIABANK PERU S A A')
            THEN ROW_NUMBER() OVER (
                    PARTITION BY a.codmes, a.tip_doc, a.key_value 
                    ORDER BY a.cod_instit_financiera ASC, a.linea_alta DESC
                 )
            ELSE -99999
        END AS prelacion_0m,
        b.flg_mayor_cpp_m1 AS flg_mayor_cpp_m1,
        CASE 
            WHEN nombre_instit_financiera IN 
                ('B B V A BANCO CONTINENTAL','FINANCIERA UNO (OESCHLE)','BANCO INTERNACIONAL DEL PERÚ',
                    'BANCO FALABELLA PERÚ S A','BANCO DE CREDITO DEL PERÚ','SCOTIABANK PERU S A A')
            THEN 1 
            ELSE 0 
        END AS flg_entidades, 
        CASE 
            WHEN a.linea_alta < 700 THEN '[-INF,700>'
            WHEN a.linea_alta >= 700 AND a.linea_alta < 100000 THEN '[700- 100K>'
            WHEN a.linea_alta >= 100000 THEN '[100K,+INF>' 
            ELSE 'SIN LINEA'     
        END AS rango_linea_alta,

        CASE 
            WHEN a.cc_default_desc_60_1='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_1 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_1='5.BUENO' THEN 0
        END AS target_60_1,   -- NUEVO
        CASE 
            WHEN a.cc_default_desc_60_2='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_2 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_2='5.BUENO' THEN 0
        END AS target_60_2,   -- NUEVO
        CASE 
            WHEN a.cc_default_desc_60_3='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_3 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_3='5.BUENO' THEN 0
        END AS target_60_3,   -- NUEVO
        CASE 
            WHEN a.cc_default_desc_60_4='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_4 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_4='5.BUENO' THEN 0
        END AS target_60_4,   -- NUEVO
        CASE 
            WHEN a.cc_default_desc_60_5='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_5 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_5='5.BUENO' THEN 0
        END AS target_60_5,   -- NUEVO
        CASE 
            WHEN b.cast_6m>0 OR b.sld_ref_6m>0 OR b.sld_ree_6m>0 OR b.sld_jud_6m>0 THEN 1 
            WHEN a.cc_default_desc_60_6='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_6 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_6='5.BUENO' THEN 0
        END AS target_60_6,
        CASE 
            WHEN b.cast_7m>0 OR b.sld_ref_7m>0 OR b.sld_ree_7m>0 OR b.sld_jud_7m>0 THEN 1 
            WHEN a.cc_default_desc_60_7='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_7 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_7='5.BUENO' THEN 0
        END AS target_60_7,
        CASE 
            WHEN b.cast_8m>0 OR b.sld_ref_8m>0 OR b.sld_ree_8m>0 OR b.sld_jud_8m>0 THEN 1 
            WHEN a.cc_default_desc_60_8='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_8 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_8='5.BUENO' THEN 0
        END AS target_60_8,
        CASE 
            WHEN b.cast_9m>0 OR b.sld_ref_9m>0 OR b.sld_ree_9m>0 OR b.sld_jud_9m>0 THEN 1 
            WHEN a.cc_default_desc_60_9='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_9 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_9='5.BUENO' THEN 0
        END AS target_60_9,
        CASE 
            WHEN b.cast_10m>0 OR b.sld_ref_10m>0 OR b.sld_ree_10m>0 OR b.sld_jud_10m>0 THEN 1 
            WHEN a.cc_default_desc_60_10='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_10 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_10='5.BUENO' THEN 0
        END AS target_60_10,
        CASE 
            WHEN b.cast_11m>0 OR b.sld_ref_11m>0 OR b.sld_ree_11m>0 OR b.sld_jud_11m>0 THEN 1 
            WHEN a.cc_default_desc_60_11='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_11 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_11='5.BUENO' THEN 0
        END AS target_60_11,
        CASE 
            WHEN b.cast_12m>0 OR b.sld_ref_12m>0 OR b.sld_ree_12m>0 OR b.sld_jud_12m>0 THEN 1 
            WHEN a.cc_default_desc_60_12='2.MALO' THEN 1
            WHEN a.cc_default_desc_60_12 IN ('1.UNCASHED', '3.INSUFICIENTE', '4.INDETERMINADO') THEN -1
            WHEN a.cc_default_desc_60_12='5.BUENO' THEN 0
        END AS target_60_12,
        a.saldo_tc_0m,
        a.saldo_tc_1m,
        a.saldo_tc_2m,
        a.saldo_tc_3m,
        a.saldo_tc_4m,
        a.saldo_tc_5m,
        a.saldo_tc_6m,
        a.saldo_tc_7m,
        a.saldo_tc_8m,
        a.saldo_tc_9m,
        a.saldo_tc_10m,
        a.saldo_tc_11m,
        a.saldo_tc_12m,
        b.cast_0m,
        b.cast_1m,
        b.cast_2m,
        b.cast_3m,
        b.cast_4m,
        b.cast_5m,
        b.cast_6m,
        b.cast_7m,
        b.cast_8m,
        b.cast_9m,
        b.cast_10m,
        b.cast_11m,
        b.cast_12m,
        b.sld_ref_0m,
        b.sld_ref_1m,
        b.sld_ref_2m,
        b.sld_ref_3m,
        b.sld_ref_4m,
        b.sld_ref_5m,
        b.sld_ref_6m,
        b.sld_ref_7m,
        b.sld_ref_8m,
        b.sld_ref_9m,
        b.sld_ref_10m,
        b.sld_ref_11m,
        b.sld_ref_12m,
        b.sld_ree_0m,
        b.sld_ree_1m,
        b.sld_ree_2m,
        b.sld_ree_3m,
        b.sld_ree_4m,
        b.sld_ree_5m,
        b.sld_ree_6m,
        b.sld_ree_7m,
        b.sld_ree_8m,
        b.sld_ree_9m,
        b.sld_ree_10m,
        b.sld_ree_11m,
        b.sld_ree_12m,
        b.sld_jud_0m,
        b.sld_jud_1m,
        b.sld_jud_2m,
        b.sld_jud_3m,
        b.sld_jud_4m,
        b.sld_jud_5m,
        b.sld_jud_6m,
        b.sld_jud_7m,
        b.sld_jud_8m,
        b.sld_jud_9m,
        b.sld_jud_10m,
        b.sld_jud_11m,
        b.sld_jud_12m,
        a.codmes p_codmes
    FROM (
        SELECT 
            a.codmes, 
            a.tip_doc, 
            a.key_value, 
            a.cod_instit_financiera,  
            a.linea_alta,
            CASE 
                WHEN c.periodo_nac IS NOT NULL 
                THEN CAST(((CAST(a.CODMES AS INT)/100)*12+ cast(a.CODMES as INT)%100 - (CAST(c.periodo_NAC/100 AS INT)*12+c.periodo_nac%100))*1.0/12 AS INT) 
                ELSE NULL 
            END AS edad,
            b.dm_tc_0m, 
            b.dm_tc_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
            b.dm_tc_1m, 
            b.dm_tc_2m, 
            b.dm_tc_3m, 
            b.dm_tc_4m, 
            b.dm_tc_5m, 
            b.dm_tc_6m, 
            b.dm_tc_7m, 
            b.dm_tc_8m, 
            b.dm_tc_9m, 
            b.dm_tc_10m, 
            b.dm_tc_11m, 
            b.dm_tc_12m,
			
			b.tm60_1,   -- NUEVO
			b.tm60_2,   -- NUEVO
			b.tm60_3,   -- NUEVO
			b.tm60_4,   -- NUEVO
			b.tm60_5,   -- NUEVO
			b.tm60_6,
			b.tm60_7,
			b.tm60_8,
			b.tm60_9,
			b.tm60_10,
			b.tm60_11,
			b.tm60_12,
			
            b.max_dm_tc_1m,   -- NUEVO
            b.max_dm_tc_2m,   -- NUEVO
            b.max_dm_tc_3m,
            b.max_dm_tc_4m,   -- NUEVO
            b.max_dm_tc_5m,   -- NUEVO
            b.max_dm_tc_6m,
            b.max_dm_tc_7m,
            b.max_dm_tc_8m,
            b.max_dm_tc_9m,
            b.max_dm_tc_10m,
            b.max_dm_tc_11m,
            b.max_dm_tc_12m,
			
            b.cc_default_desc_60_1,   -- NUEVO
            b.cc_default_desc_60_2,   -- NUEVO
            b.cc_default_desc_60_3,   -- NUEVO
            b.cc_default_desc_60_4,   -- NUEVO
            b.cc_default_desc_60_5,   -- NUEVO
            b.cc_default_desc_60_6,
            b.cc_default_desc_60_7,
            b.cc_default_desc_60_8,
            b.cc_default_desc_60_9,
            b.cc_default_desc_60_10,
            b.cc_default_desc_60_11,
            b.cc_default_desc_60_12,
			
            b.flg_cc_default_desc_60_1,   -- NUEVO
            b.flg_cc_default_desc_60_2,   -- NUEVO
            b.flg_cc_default_desc_60_3,   -- NUEVO
            b.flg_cc_default_desc_60_4,   -- NUEVO
            b.flg_cc_default_desc_60_5,   -- NUEVO
            b.flg_cc_default_desc_60_6,
            b.flg_cc_default_desc_60_7,
            b.flg_cc_default_desc_60_8,
            b.flg_cc_default_desc_60_9,
            b.flg_cc_default_desc_60_10,
            b.flg_cc_default_desc_60_11,
            b.flg_cc_default_desc_60_12,
            b.saldo_tc_0m,
            b.saldo_tc_1m,
            b.saldo_tc_2m,
            b.saldo_tc_3m,
            b.saldo_tc_4m,
            b.saldo_tc_5m,
            b.saldo_tc_6m,
            b.saldo_tc_7m,
            b.saldo_tc_8m,
            b.saldo_tc_9m,
            b.saldo_tc_10m,
            b.saldo_tc_11m,
            b.saldo_tc_12m
        FROM (
            SELECT 
                a.codmes, 
                a.tipdoc AS tip_doc, 
                a.key_value,
                a.codempresa AS cod_instit_financiera,
                a.linea_alta
            FROM tmp_altas_tc_ibk_ssff a
            ) a 
        LEFT JOIN tmp_table_altas_origentc_2024_dmooo11 b
        ON a.key_value = b.key_value 
            AND a.tip_doc = b.tip_doc 
            AND a.cod_instit_financiera = b.cod_instit_financiera 
            AND a.codmes = b.codmes
        LEFT JOIN tmp_edad c 
        ON a.tip_doc = c.tip_doc 
        AND a.key_value = c.key_value
    ) a
    LEFT JOIN tmp_table_altas_origentc_2024_dm2 b 
    ON a.tip_doc = b.tip_doc 
        AND a.key_value = b.key_value 
        AND a.codmes = b.codmes 
        AND a.cod_instit_financiera = b.cod_instit_financiera
    LEFT JOIN tmp_flg_garant_hip_convenio c 
    ON a.tip_doc=c.tip_doc 
        AND a.key_value=c.key_value 
        AND a.codmes = c.codmes 
    LEFT JOIN tmp_fraude d
    ON a.tip_doc=d.tip_doc 
        AND a.key_value=d.key_value
    LEFT JOIN e_perm_aws.t_dim_inst_fin_rsk e	
    ON a.cod_instit_financiera = e.cod_instit_financiera 
), tmp_swap_ibk AS (
    SELECT
        CAST(a.periodo AS VARCHAR) AS codmes,
        COALESCE(LTRIM(RTRIM(b.tip_doc)), '-1') as tip_doc,
        b.key_value AS key_value,
        '00002' AS cod_instit_financiera,
        1 AS flg_swap
    FROM e_perm_aws.t_cob_facilidades_ejecutadas a	 -- 202201-202604
    LEFT JOIN e_perm_aws.t_mst_ctaibk_rsk b 
    ON a.codunicocli = b.cod_cuc
    WHERE   a.estado_facilidad = 'EJECUTADO'
            AND a.facilidad = 'SWAP'
), tmp_swap_inferido AS (
    SELECT
        a.codmes ,
        b.tip_doc,
        b.key_value,
        a.codempresa AS cod_instit_financiera,
        1 as flg_swap
    FROM (
        SELECT codmes, tip_doc, key_value,sbs_value,codempresa,subproducto FROM e_perm_aws.wrk_gdp_rcc_ppe WHERE CAST(CODMES AS INT) >= 202101-- 202101-202602
        union all 
        SELECT codmes_desembolso as codmes, tip_doc, key_value,sbs_value, codempresa, tipo_desembolso_fin as subproducto 
        FROM d_perm_aws.t_rsk_rcc_pp_desembolsos_c WHERE CAST(codmes_desembolso AS INT) between 201901 and 202012
        )a	
    LEFT JOIN TBD_ALTAS_SSFF_IBK_SBS b
    ON a.sbs_value = b.sbs_value
    INNER JOIN tmp_dim_tiempo t on 1=1
    WHERE a.codmes between t.lcodmesm14 AND t.ncodmesm10
            AND subproducto='SWAP'
), tmp_swaps AS (
    SELECT  codmes,
            tip_doc,
            key_value,
            flg_swap
    FROM tmp_swap_ibk
    WHERE codmes >= '202301'
    UNION ALL
    SELECT  codmes,
            tip_doc,
            key_value,
            flg_swap
    FROM tmp_swap_inferido
    WHERE codmes BETWEEN '201901' AND '202212'	
    UNION ALL
    SELECT  codmes,
            tip_doc,
            key_value,
            flg_swap
    FROM tmp_swap_inferido
    WHERE codmes >= '202301'
        AND cod_instit_financiera <> '00002'
), tmp_flg_swap AS (
    SELECT
        codmes,
        tip_doc,
        key_value,
        MAX(flg_swap) AS flg_swap
    FROM tmp_swaps a
    GROUP BY codmes, key_value, tip_doc
), tmp_swap as (
    select  a.codmes, 
            a.key_value, 
            a.tip_doc
    , max( case when b.codmes between t.lcodmesm01 and t.ncodmesm10 then flg_swap else 0 end) as flg_swap_p12m
	, max( case when b.codmes between t.lcodmesm01 and t.ncodmesm09 then flg_swap else 0 end) as flg_swap_p11m
	, max( case when b.codmes between t.lcodmesm01 and t.ncodmesm08 then flg_swap else 0 end) as flg_swap_p10m
    , max( case when b.codmes between t.lcodmesm01 and t.ncodmesm07 then flg_swap else 0 end) as flg_swap_p9m
	, max( case when b.codmes between t.lcodmesm01 and t.ncodmesm06 then flg_swap else 0 end) as flg_swap_p8m
	, max( case when b.codmes between t.lcodmesm01 and t.ncodmesm05 then flg_swap else 0 end) as flg_swap_p7m
    , max( case when b.codmes between t.lcodmesm01 and t.ncodmesm04 then flg_swap else 0 end) as flg_swap_p6m
    , max( case when b.codmes between t.lcodmesm15 and t.lcodmesm04 then flg_swap else 0 end) as flg_swap_u12m   -- MODIFICADO: desfase de 2 meses respecto al alta. Antes: lcodmesm14..lcodmesm03 (alta-12..alta-1). Ahora: lcodmesm15..lcodmesm04 (alta-13..alta-2), 12 meses cerrando en alta-2.
    from table_altas_origentc_2024_dmooo3 a
    inner join tmp_flg_swap b on a.tip_doc = b.tip_doc and a.key_value = b.key_value
    INNER JOIN tmp_dim_tiempo t on 1=1
    group by a.codmes, a.key_value, a.tip_doc
), TBD_PRE_FINAL_PO_FILTROS_0 as (
    SELECT 
        c.flg_swap_p12m,
		c.flg_swap_p11m,
		c.flg_swap_p10m,
        c.flg_swap_p9m,
		c.flg_swap_p8m,
		c.flg_swap_p7m,
        c.flg_swap_p6m,
        c.flg_swap_u12m,
        a.codmes, 
        a.tip_doc, 
        a.key_value, 
        a.cod_instit_financiera, 
        a.linea_alta,
        a.edad,
        a.flg_edad, 
        a.dm_tc_0m, 
        a.dm_tc_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        a.flg_malos_origen,
        a.flg_malos_origen_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        a.dm_tc_1m, 
        a.dm_tc_2m, 
        a.dm_tc_3m, 
        a.dm_tc_4m, 
        a.dm_tc_5m, 
        a.dm_tc_6m, 
        a.dm_tc_7m, 
        a.dm_tc_8m, 
        a.dm_tc_9m, 
        a.dm_tc_10m, 
        a.dm_tc_11m, 
        a.dm_tc_12m,
		
		a.tm60_1,   -- NUEVO
		a.tm60_2,   -- NUEVO
		a.tm60_3,   -- NUEVO
		a.tm60_4,   -- NUEVO
		a.tm60_5,   -- NUEVO
		a.tm60_6,
		a.tm60_7,
		a.tm60_8,
		a.tm60_9,
		a.tm60_10,
		a.tm60_11,
		a.tm60_12,
				
        a.max_dm_tc_1m,   -- NUEVO
        a.max_dm_tc_2m,   -- NUEVO
        a.max_dm_tc_3m,
        a.max_dm_tc_4m,   -- NUEVO
        a.max_dm_tc_5m,   -- NUEVO
        a.max_dm_tc_6m,
        a.max_dm_tc_7m,
        a.max_dm_tc_8m,
        a.max_dm_tc_9m,
        a.max_dm_tc_10m,
        a.max_dm_tc_11m,
        a.max_dm_tc_12m,
        		
		a.cc_default_desc_60_1,   -- NUEVO
		a.cc_default_desc_60_2,   -- NUEVO
		a.cc_default_desc_60_3,   -- NUEVO
		a.cc_default_desc_60_4,   -- NUEVO
		a.cc_default_desc_60_5,   -- NUEVO
		a.cc_default_desc_60_6,
		a.cc_default_desc_60_7,
		a.cc_default_desc_60_8,
		a.cc_default_desc_60_9,
		a.cc_default_desc_60_10,
		a.cc_default_desc_60_11,
		a.cc_default_desc_60_12,
        
		a.flg_cc_default_desc_60_1,   -- NUEVO
		a.flg_cc_default_desc_60_2,   -- NUEVO
		a.flg_cc_default_desc_60_3,   -- NUEVO
		a.flg_cc_default_desc_60_4,   -- NUEVO
		a.flg_cc_default_desc_60_5,   -- NUEVO
		a.flg_cc_default_desc_60_6,
		a.flg_cc_default_desc_60_7,
		a.flg_cc_default_desc_60_8,
		a.flg_cc_default_desc_60_9,
		a.flg_cc_default_desc_60_10,
		a.flg_cc_default_desc_60_11,
		a.flg_cc_default_desc_60_12,
        
		a.flg_cast_0m,
		a.flg_cast_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        a.flg_cast_u6m,
        a.flg_cast_u9m,
        a.flg_cast_u12m,
        a.flg_cast_u24m,
        a.flg_sld_ref_0m,
        a.flg_sld_ref_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        a.flg_sld_ref_u6m, 
        a.flg_sld_ref_u9m, 
        a.flg_sld_ref_u12m, 
        a.flg_sld_ree_0m,
        a.flg_sld_ree_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        a.flg_sld_ree_u6m,
        a.flg_sld_jud_0m,
        a.flg_sld_jud_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
        a.flg_sld_jud_u6m,
        a.flg_cast_u3m,
        a.flg_sld_ref_u3m,
        a.flg_sld_jud_u3m,
        a.flg_sld_jud_u9m,
        a.flg_sld_jud_u12m,
        a.flg_sld_jud_u24m,  
        a.flg_banc_u12m, 
        a.flg_garant_hip,
        a.flg_convenio, 
        a.flg_fraude,
        a.nombre_instit_financiera,
        a.nombre_tipo_inst_financiera,
        a.prelacion_0m,
        a.prelacion_1m,   -- NUEVO
        a.prelacion_2m,   -- NUEVO
        a.prelacion_3m,   -- NUEVO
        a.prelacion_4m,   -- NUEVO
        a.prelacion_5m,   -- NUEVO
        a.prelacion_6m,
        a.prelacion_7m,
        a.prelacion_8m,
        a.prelacion_9m,
        a.prelacion_10m,
        a.prelacion_11m,
        a.prelacion_12m,
        a.flg_mayor_cpp_m1,
        a.flg_entidades, 
        a.rango_linea_alta,
        a.target_60_1,   -- NUEVO
        a.target_60_2,   -- NUEVO
        a.target_60_3,   -- NUEVO
        a.target_60_4,   -- NUEVO
        a.target_60_5,   -- NUEVO
        a.target_60_6,
        a.target_60_7,
        a.target_60_8,
        a.target_60_9,
        a.target_60_10,
        a.target_60_11,
        a.target_60_12,
        a.saldo_tc_0m,
        a.saldo_tc_1m,
        a.saldo_tc_2m,
        a.saldo_tc_3m,
        a.saldo_tc_4m,
        a.saldo_tc_5m,
        a.saldo_tc_6m,
        a.saldo_tc_7m,
        a.saldo_tc_8m,
        a.saldo_tc_9m,
        a.saldo_tc_10m,
        a.saldo_tc_11m,
        a.saldo_tc_12m,
        a.cast_0m,
        a.cast_1m,
        a.cast_2m,
        a.cast_3m,
        a.cast_4m,
        a.cast_5m,
        a.cast_6m,
        a.cast_7m,
        a.cast_8m,
        a.cast_9m,
        a.cast_10m,
        a.cast_11m,
        a.cast_12m,
        a.sld_ref_0m,
        a.sld_ref_1m,
        a.sld_ref_2m,
        a.sld_ref_3m,
        a.sld_ref_4m,
        a.sld_ref_5m,
        a.sld_ref_6m,
        a.sld_ref_7m,
        a.sld_ref_8m,
        a.sld_ref_9m,
        a.sld_ref_10m,
        a.sld_ref_11m,
        a.sld_ref_12m,
        a.sld_ree_0m,
        a.sld_ree_1m,
        a.sld_ree_2m,
        a.sld_ree_3m,
        a.sld_ree_4m,
        a.sld_ree_5m,
        a.sld_ree_6m,
        a.sld_ree_7m,
        a.sld_ree_8m,
        a.sld_ree_9m,
        a.sld_ree_10m,
        a.sld_ree_11m,
        a.sld_ree_12m,
        a.sld_jud_0m,
        a.sld_jud_1m,
        a.sld_jud_2m,
        a.sld_jud_3m,
        a.sld_jud_4m,
        a.sld_jud_5m,
        a.sld_jud_6m,
        a.sld_jud_7m,
        a.sld_jud_8m,
        a.sld_jud_9m,
        a.sld_jud_10m,
        a.sld_jud_11m,
        a.sld_jud_12m,
        a.p_codmes
    FROM table_altas_origentc_2024_dmooo3 a
    LEFT JOIN tmp_swap c
    ON a.codmes = c.codmes
        AND a.tip_doc = c.tip_doc
        AND a.key_value = c.key_value
), tmp_repro_ibk AS (
    SELECT
        CAST(a.periodo AS VARCHAR) AS codmes,
        COALESCE(LTRIM(RTRIM(b.tip_doc)), '-1') as tip_doc,
        b.key_value AS key_value,
        '00002' AS cod_instit_financiera,
        1 AS flg_repro
    FROM e_perm_aws.t_cob_facilidades_ejecutadas a
    LEFT JOIN e_perm_aws.t_mst_ctaibk_rsk b 
    ON a.codunicocli = b.cod_cuc
    WHERE a.estado_facilidad = 'EJECUTADO'
            AND a.facilidad = 'REPROGRAMACION'
            AND a.tipo_facilidad IN ('LLUVIAS', 'UNILATERAL_LLUVIAS', 'SOCIAL')
), tmp_rcc_dm_u1m as (
    select  a.codmes,
            a.key_value,
            a.tip_doc,
            a.cod_instit_financiera,
            a.sbs_value,
        max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-1' month,'%Y%m')) =  b.codmes then b.dm_tc else null end) as dm_tc_u1m,
        max(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+0' month,'%Y%m')) =  b.codmes then b.dm_tc else null end) as dm_tc_0m,
        sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '-1' month,'%Y%m')) = b.codmes  then b.saldo_tc else null end) as saldo_tc_u1m,
        sum(case when (date_format(cast(date_parse(a.codmes,'%Y%m') as date) + interval '+0' month,'%Y%m')) = b.codmes  then b.saldo_tc else null end) as saldo_tc_0m
    from tmp_altas_tc_ibk_ssff_sbs a
    left join tmp_altas_tc_ibk_ssff_sbs b 
    on a.key_value = b.key_value 
        and a.tip_doc = b.tip_doc 
        and a.cod_instit_financiera = b.cod_instit_financiera
        and a.sbs_value = b.sbs_value
    where a.sbs_value is not null
    group by a.codmes, a.key_value, a.tip_doc, a.cod_instit_financiera ,a.sbs_value
), tmp_gm_repinf_tabla_2_rev AS (
    SELECT
        codmes,
        key_value,
        tip_doc,
        cod_instit_financiera,
        sbs_value,
        dm_tc_0m AS dm,
        dm_tc_u1m AS dm_mesant,
        saldo_tc_0m AS saldo,
        saldo_tc_u1m AS saldo_mesant,
        CASE WHEN saldo_tc_u1m > 0 THEN (saldo_tc_0m / saldo_tc_u1m) ELSE 0 END var_saldo,
        CASE WHEN dm_tc_u1m > 0 AND dm_tc_0m = 0 THEN 1 ELSE 0 END flg_dm_vig
    FROM tmp_rcc_dm_u1m 
), tmp_ubigeo_1 AS (
    SELECT
        b.codmes,
        b.tipdoc AS tip_doc,
        coddoc AS key_value,
        departamento,
        MAX(provincia) AS provincia,
        MAX(distrito) AS distrito,
        MAX(ubigeofinal) AS ubigeofinal
    FROM e_perm_aws.t_ubigeo_hist b --202001-202604
    INNER JOIN tmp_altas_tc_ibk_ssff a
    ON b.tipdoc =a.tipdoc and b.coddoc = a.key_value
     INNER JOIN tmp_dim_tiempo t on 1=1
    WHERE b.p_codmes between t.lcodmesm01 AND t.ncodmesm10
    AND
    (
        (departamento='AMAZONAS' AND provincia='BAGUA' AND distrito='ARAMANGO') OR
        (departamento='AMAZONAS' AND provincia='BAGUA' AND distrito='BAGUA') OR
        (departamento='AMAZONAS' AND provincia='BAGUA' AND distrito='LA PECA') OR
        (departamento='AMAZONAS' AND provincia='CONDORCANQUI' AND distrito='NIEVA') OR
        (departamento='AMAZONAS' AND provincia='CONDORCANQUI' AND distrito='RIO SANTIAGO') OR
        (departamento='AMAZONAS' AND provincia='UTCUBAMBA' AND distrito='BAGUA GRANDE') OR
        (departamento='ANCASH' AND provincia='ANTONIO RAYMONDI' AND distrito='CHINGAS') OR
        (departamento='ANCASH' AND provincia='BOLOGNESI' AND distrito='HUALLANCA') OR
        (departamento='ANCASH' AND provincia='BOLOGNESI' AND distrito='HUAYLLACAYAN') OR
        (departamento='ANCASH' AND provincia='CARHUAZ' AND distrito='YUNGAR') OR
        (departamento='ANCASH' AND provincia='CASMA' AND distrito='CASMA') OR
        (departamento='ANCASH' AND provincia='HUARAZ' AND distrito='HUARAZ') OR
        (departamento='ANCASH' AND provincia='HUARAZ' AND distrito='INDEPENDENCIA') OR
        (departamento='ANCASH' AND provincia='HUARAZ' AND distrito='PARIACOTO') OR
        (departamento='ANCASH' AND provincia='HUARAZ' AND distrito='TARICA') OR
        (departamento='ANCASH' AND provincia='HUARI' AND distrito='CHAVIN DE HUANTAR') OR
        (departamento='ANCASH' AND provincia='HUARI' AND distrito='HUARI') OR
        (departamento='ANCASH' AND provincia='HUARI' AND distrito='PONTO') OR
        (departamento='ANCASH' AND provincia='HUARI' AND distrito='RAPAYAN') OR
        (departamento='ANCASH' AND provincia='HUARI' AND distrito='SAN MARCOS') OR
        (departamento='ANCASH' AND provincia='HUARMEY' AND distrito='HUARMEY') OR
        (departamento='ANCASH' AND provincia='MARISCAL LUZURIAGA' AND distrito='MUSGA') OR
        (departamento='ANCASH' AND provincia='SANTA' AND distrito='CHIMBOTE') OR
        (departamento='ANCASH' AND provincia='SANTA' AND distrito='COISHCO') OR
        (departamento='ANCASH' AND provincia='SANTA' AND distrito='SANTA') OR
        (departamento='APURIMAC' AND provincia='ABANCAY' AND distrito='ABANCAY') OR
        (departamento='APURIMAC' AND provincia='ABANCAY' AND distrito='CURAHUASI') OR
        (departamento='APURIMAC' AND provincia='ABANCAY' AND distrito='TAMBURCO') OR
        (departamento='APURIMAC' AND provincia='ANDAHUAYLAS' AND distrito='ANDAHUAYLAS') OR
        (departamento='APURIMAC' AND provincia='ANDAHUAYLAS' AND distrito='SAN JERONIMO') OR
        (departamento='APURIMAC' AND provincia='AYMARAES' AND distrito='CHALHUANCA') OR
        (departamento='APURIMAC' AND provincia='CHINCHEROS' AND distrito='ANCO HUALLO') OR
        (departamento='APURIMAC' AND provincia='COTABAMBAS' AND distrito='CHALLHUAHUACHO') OR
        (departamento='APURIMAC' AND provincia='COTABAMBAS' AND distrito='COTABAMBAS') OR
        (departamento='APURIMAC' AND provincia='COTABAMBAS' AND distrito='COYLLURQUI') OR
        (departamento='APURIMAC' AND provincia='COTABAMBAS' AND distrito='HAQUIRA') OR
        (departamento='APURIMAC' AND provincia='COTABAMBAS' AND distrito='MARA') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='ALTO SELVA ALEGRE') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='AREQUIPA') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='CAYMA') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='CERRO COLORADO') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='CHARACATO') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='JACOBO HUNTER') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='JOSE LUIS BUSTAMANTE') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='LA JOYA') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='MARIANO MELGAR') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='MIRAFLORES') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='MOLLEBAYA') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='PAUCARPATA') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='SABANDIA') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='SACHACA') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='SOCABAYA') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='TIABAYA') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='UCHUMAYO') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='YANAHUARA') OR
        (departamento='AREQUIPA' AND provincia='AREQUIPA' AND distrito='YURA') OR
        (departamento='AREQUIPA' AND provincia='CAMANA' AND distrito='CAMANA') OR
        (departamento='AREQUIPA' AND provincia='CAMANA' AND distrito='NICOLAS DE PIEROLA') OR
        (departamento='AREQUIPA' AND provincia='CAMANA' AND distrito='SAMUEL PASTOR') OR
        (departamento='AREQUIPA' AND provincia='CARAVELI' AND distrito='ACARI') OR
        (departamento='AREQUIPA' AND provincia='CARAVELI' AND distrito='CARAVELI') OR
        (departamento='AREQUIPA' AND provincia='CARAVELI' AND distrito='LOMAS') OR
        (departamento='AREQUIPA' AND provincia='CASTILLA' AND distrito='APLAO') OR
        (departamento='AREQUIPA' AND provincia='CAYLLOMA' AND distrito='CABANACONDE') OR
        (departamento='AREQUIPA' AND provincia='CAYLLOMA' AND distrito='MAJES') OR
        (departamento='AREQUIPA' AND provincia='CONDESUYOS' AND distrito='RIO GRANDE') OR
        (departamento='AREQUIPA' AND provincia='ISLAY' AND distrito='COCACHACRA') OR
        (departamento='AREQUIPA' AND provincia='ISLAY' AND distrito='ISLAY') OR
        (departamento='AREQUIPA' AND provincia='ISLAY' AND distrito='MOLLENDO') OR
        (departamento='CAJAMARCA' AND provincia='CAJABAMBA' AND distrito='CACHACHI') OR
        (departamento='CAJAMARCA' AND provincia='CAJABAMBA' AND distrito='CAJABAMBA') OR
        (departamento='CAJAMARCA' AND provincia='CAJAMARCA' AND distrito='CAJAMARCA') OR
        (departamento='CAJAMARCA' AND provincia='CAJAMARCA' AND distrito='JESUS') OR
        (departamento='CAJAMARCA' AND provincia='CAJAMARCA' AND distrito='MAGDALENA') OR
        (departamento='CAJAMARCA' AND provincia='CAJAMARCA' AND distrito='NAMORA') OR
        (departamento='CAJAMARCA' AND provincia='CELENDIN' AND distrito='HUASMIN') OR
        (departamento='CAJAMARCA' AND provincia='CELENDIN' AND distrito='SUCRE') OR
        (departamento='CAJAMARCA' AND provincia='CHOTA' AND distrito='CHADIN') OR
        (departamento='CAJAMARCA' AND provincia='CHOTA' AND distrito='CHOTA') OR
        (departamento='CAJAMARCA' AND provincia='CONTUMAZA' AND distrito='YONAN') OR
        (departamento='CAJAMARCA' AND provincia='CUTERVO' AND distrito='CUTERVO') OR
        (departamento='CAJAMARCA' AND provincia='HUALGAYOC' AND distrito='BAMBAMARCA') OR
        (departamento='CAJAMARCA' AND provincia='HUALGAYOC' AND distrito='HUALGAYOC') OR
        (departamento='CAJAMARCA' AND provincia='JAEN' AND distrito='BELLAVISTA') OR
        (departamento='CAJAMARCA' AND provincia='JAEN' AND distrito='HUABAL') OR
        (departamento='CAJAMARCA' AND provincia='JAEN' AND distrito='JAEN') OR
        (departamento='CAJAMARCA' AND provincia='JAEN' AND distrito='LAS PIRIAS') OR
        (departamento='CAJAMARCA' AND provincia='SAN IGNACIO' AND distrito='CHIRINOS') OR
        (departamento='CAJAMARCA' AND provincia='SAN IGNACIO' AND distrito='HUARANGO') OR
        (departamento='CAJAMARCA' AND provincia='SAN IGNACIO' AND distrito='SAN IGNACIO') OR
        (departamento='CAJAMARCA' AND provincia='SAN MARCOS' AND distrito='PEDRO GALVEZ') OR
        (departamento='CAJAMARCA' AND provincia='SANTA CRUZ' AND distrito='SANTA CRUZ') OR
        (departamento='CUSCO' AND provincia='ANTA' AND distrito='ZURITE') OR
        (departamento='CUSCO' AND provincia='CALCA' AND distrito='CALCA') OR
        (departamento='CUSCO' AND provincia='CALCA' AND distrito='COYA') OR
        (departamento='CUSCO' AND provincia='CALCA' AND distrito='TARAY') OR
        (departamento='CUSCO' AND provincia='CANAS' AND distrito='LANGUI') OR
        (departamento='CUSCO' AND provincia='CANCHIS' AND distrito='SAN PEDRO') OR
        (departamento='CUSCO' AND provincia='CANCHIS' AND distrito='SICUANI') OR
        (departamento='CUSCO' AND provincia='CHUMBIVILCAS' AND distrito='SANTO TOMAS') OR
        (departamento='CUSCO' AND provincia='CUSCO' AND distrito='CUSCO') OR
        (departamento='CUSCO' AND provincia='CUSCO' AND distrito='POROY') OR
        (departamento='CUSCO' AND provincia='CUSCO' AND distrito='SAN JERONIMO') OR
        (departamento='CUSCO' AND provincia='CUSCO' AND distrito='SAN SEBASTIAN') OR
        (departamento='CUSCO' AND provincia='CUSCO' AND distrito='SANTIAGO') OR
        (departamento='CUSCO' AND provincia='CUSCO' AND distrito='SAYLLA') OR
        (departamento='CUSCO' AND provincia='CUSCO' AND distrito='WANCHAQ') OR
        (departamento='CUSCO' AND provincia='ESPINAR' AND distrito='ESPINAR') OR
        (departamento='CUSCO' AND provincia='ESPINAR' AND distrito='PALLPATA') OR
        (departamento='CUSCO' AND provincia='LA CONVENCION' AND distrito='ECHARATE') OR
        (departamento='CUSCO' AND provincia='LA CONVENCION' AND distrito='PICHARI') OR
        (departamento='CUSCO' AND provincia='LA CONVENCION' AND distrito='SANTA ANA') OR
        (departamento='CUSCO' AND provincia='QUISPICANCHI' AND distrito='CUSIPATA') OR
        (departamento='CUSCO' AND provincia='QUISPICANCHI' AND distrito='LUCRE') OR
        (departamento='CUSCO' AND provincia='URUBAMBA' AND distrito='HUAYLLABAMBA') OR
        (departamento='CUSCO' AND provincia='URUBAMBA' AND distrito='MACHUPICCHU') OR
        (departamento='CUSCO' AND provincia='URUBAMBA' AND distrito='MARAS') OR
        (departamento='CUSCO' AND provincia='URUBAMBA' AND distrito='URUBAMBA') OR
        (departamento='HUANCAVELICA' AND provincia='ANGARAES' AND distrito='LIRCAY') OR
        (departamento='HUANCAVELICA' AND provincia='HUANCAVELICA' AND distrito='ACOBAMBILLA') OR
        (departamento='HUANCAVELICA' AND provincia='HUANCAVELICA' AND distrito='ACORIA') OR
        (departamento='HUANCAVELICA' AND provincia='TAYACAJA' AND distrito='COLCABAMBA') OR
        (departamento='HUANCAVELICA' AND provincia='TAYACAJA' AND distrito='SAN MARCOS DE ROCCHA') OR
        (departamento='ICA' AND provincia='CHINCHA' AND distrito='ALTO LARAN') OR
        (departamento='ICA' AND provincia='CHINCHA' AND distrito='CHINCHA ALTA') OR
        (departamento='ICA' AND provincia='CHINCHA' AND distrito='CHINCHA BAJA') OR
        (departamento='ICA' AND provincia='CHINCHA' AND distrito='EL CARMEN') OR
        (departamento='ICA' AND provincia='CHINCHA' AND distrito='PUEBLO NUEVO') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='ICA') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='LOS AQUIJES') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='OCUCAJE') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='PACHACUTEC') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='PARCONA') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='PUEBLO NUEVO') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='SALAS') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='SAN JOSE DE LOS MOLI') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='SAN JUAN BAUTISTA') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='SANTIAGO') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='SUBTANJALLA') OR
        (departamento='ICA' AND provincia='ICA' AND distrito='TATE') OR
        (departamento='ICA' AND provincia='NAZCA' AND distrito='NAZCA') OR
        (departamento='ICA' AND provincia='PALPA' AND distrito='PALPA') OR
        (departamento='ICA' AND provincia='PISCO' AND distrito='HUMAY') OR
        (departamento='ICA' AND provincia='PISCO' AND distrito='INDEPENDENCIA') OR
        (departamento='ICA' AND provincia='PISCO' AND distrito='SAN ANDRES') OR
        (departamento='JUNIN' AND provincia='YAULI' AND distrito='MOROCOCHA') OR
        (departamento='LA LIBERTAD' AND provincia='ASCOPE' AND distrito='ASCOPE') OR
        (departamento='LA LIBERTAD' AND provincia='ASCOPE' AND distrito='CASA GRANDE') OR
        (departamento='LA LIBERTAD' AND provincia='ASCOPE' AND distrito='CHICAMA') OR
        (departamento='LA LIBERTAD' AND provincia='ASCOPE' AND distrito='CHOCOPE') OR
        (departamento='LA LIBERTAD' AND provincia='ASCOPE' AND distrito='MAGDALENA DE CAO') OR
        (departamento='LA LIBERTAD' AND provincia='ASCOPE' AND distrito='PAIJAN') OR
        (departamento='LA LIBERTAD' AND provincia='ASCOPE' AND distrito='SANTIAGO DE CAO') OR
        (departamento='LA LIBERTAD' AND provincia='CHEPEN' AND distrito='CHEPEN') OR
        (departamento='LA LIBERTAD' AND provincia='CHEPEN' AND distrito='PUEBLO NUEVO') OR
        (departamento='LA LIBERTAD' AND provincia='JULCAN' AND distrito='CARABAMBA') OR
        (departamento='LA LIBERTAD' AND provincia='JULCAN' AND distrito='JULCAN') OR
        (departamento='LA LIBERTAD' AND provincia='OTUZCO' AND distrito='USQUIL') OR
        (departamento='LA LIBERTAD' AND provincia='PACASMAYO' AND distrito='GUADALUPE') OR
        (departamento='LA LIBERTAD' AND provincia='PACASMAYO' AND distrito='PACASMAYO') OR
        (departamento='LA LIBERTAD' AND provincia='PACASMAYO' AND distrito='SAN JOSE') OR
        (departamento='LA LIBERTAD' AND provincia='PACASMAYO' AND distrito='SAN PEDRO DE LLOC') OR
        (departamento='LA LIBERTAD' AND provincia='PATAZ' AND distrito='PARCOY') OR
        (departamento='LA LIBERTAD' AND provincia='PATAZ' AND distrito='TAYABAMBA') OR
        (departamento='LA LIBERTAD' AND provincia='SANCHEZ CARRION' AND distrito='CHUGAY') OR
        (departamento='LA LIBERTAD' AND provincia='SANCHEZ CARRION' AND distrito='HUAMACHUCO') OR
        (departamento='LA LIBERTAD' AND provincia='TRUJILLO' AND distrito='EL PORVENIR') OR
        (departamento='LA LIBERTAD' AND provincia='TRUJILLO' AND distrito='FLORENCIA DE MORA') OR
        (departamento='LA LIBERTAD' AND provincia='TRUJILLO' AND distrito='HUANCHACO') OR
        (departamento='LA LIBERTAD' AND provincia='TRUJILLO' AND distrito='LA ESPERANZA') OR
        (departamento='LA LIBERTAD' AND provincia='TRUJILLO' AND distrito='LAREDO') OR
        (departamento='LA LIBERTAD' AND provincia='TRUJILLO' AND distrito='MOCHE') OR
        (departamento='LA LIBERTAD' AND provincia='TRUJILLO' AND distrito='POROTO') OR
        (departamento='LA LIBERTAD' AND provincia='TRUJILLO' AND distrito='SALAVERRY') OR
        (departamento='LA LIBERTAD' AND provincia='TRUJILLO' AND distrito='SIMBAL') OR
        (departamento='LA LIBERTAD' AND provincia='TRUJILLO' AND distrito='TRUJILLO') OR
        (departamento='LA LIBERTAD' AND provincia='TRUJILLO' AND distrito='VICTOR LARCO HERRERA') OR
        (departamento='LA LIBERTAD' AND provincia='VIRU' AND distrito='CHAO') OR
        (departamento='LA LIBERTAD' AND provincia='VIRU' AND distrito='GUADALUPITO') OR
        (departamento='LA LIBERTAD' AND provincia='VIRU' AND distrito='VIRU')  
    )
    GROUP BY 1,2,3,4
), tmp_ubigeo_2 AS (
    SELECT
        b.codmes,
        b.tipdoc AS tip_doc,
        coddoc AS key_value,
        departamento,
        MAX(provincia) AS provincia,
        MAX(distrito) AS distrito,
        MAX(ubigeofinal) AS ubigeofinal
    FROM e_perm_aws.t_ubigeo_hist b
    INNER JOIN tmp_altas_tc_ibk_ssff a
    ON b.tipdoc = a.tipdoc and b.coddoc = a.key_value
     INNER JOIN tmp_dim_tiempo t on 1=1
    WHERE b.p_codmes between t.lcodmesm01 AND t.ncodmesm10
        AND
        (
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='CAYALTI') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='CHICLAYO') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='CHONGOYAPE') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='ETEN') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='ETEN PUERTO') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='JOSE LEONARDO ORTIZ') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='LA VICTORIA') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='MONSEFU') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='PATAPO') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='PICSI') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='PIMENTEL') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='POMALCA') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='PUCALA') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='REQUE') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='SANTA ROSA') OR
            (departamento='LAMBAYEQUE' AND provincia='CHICLAYO' AND distrito='TUMAN') OR
            (departamento='LAMBAYEQUE' AND provincia='FERREQAFE' AND distrito='PUEBLO NUEVO') OR
            (departamento='LAMBAYEQUE' AND provincia='LAMBAYEQUE' AND distrito='JAYANCA') OR
            (departamento='LAMBAYEQUE' AND provincia='LAMBAYEQUE' AND distrito='LAMBAYEQUE') OR
            (departamento='LAMBAYEQUE' AND provincia='LAMBAYEQUE' AND distrito='MOCHUMI') OR
            (departamento='LAMBAYEQUE' AND provincia='LAMBAYEQUE' AND distrito='MORROPE') OR
            (departamento='LAMBAYEQUE' AND provincia='LAMBAYEQUE' AND distrito='MOTUPE') OR
            (departamento='LAMBAYEQUE' AND provincia='LAMBAYEQUE' AND distrito='OLMOS') OR
            (departamento='LAMBAYEQUE' AND provincia='LAMBAYEQUE' AND distrito='PACORA') OR
            (departamento='LAMBAYEQUE' AND provincia='LAMBAYEQUE' AND distrito='SALAS') OR
            (departamento='LAMBAYEQUE' AND provincia='LAMBAYEQUE' AND distrito='SAN JOSE') OR
            (departamento='LAMBAYEQUE' AND provincia='LAMBAYEQUE' AND distrito='TUCUME') OR
            (departamento='LIMA' AND provincia='BARRANCA' AND distrito='BARRANCA') OR
            (departamento='LIMA' AND provincia='BARRANCA' AND distrito='PARAMONGA') OR
            (departamento='LIMA' AND provincia='BARRANCA' AND distrito='PATIVILCA') OR
            (departamento='LIMA' AND provincia='BARRANCA' AND distrito='SUPE') OR
            (departamento='LIMA' AND provincia='BARRANCA' AND distrito='SUPE PUERTO') OR
            (departamento='LIMA' AND provincia='HUARAL' AND distrito='ATAVILLOS BAJO') OR
            (departamento='LIMA' AND provincia='HUARAL' AND distrito='AUCALLAMA') OR
            (departamento='LIMA' AND provincia='HUARAL' AND distrito='CHANCAY') OR
            (departamento='LIMA' AND provincia='HUARAL' AND distrito='HUARAL') OR
            (departamento='LIMA' AND provincia='HUARAL' AND distrito='SAN MIGUEL DE ACOS') OR
            (departamento='LIMA' AND provincia='HUAROCHIRI' AND distrito='ANTIOQUIA') OR
            (departamento='LIMA' AND provincia='HUAROCHIRI' AND distrito='CALLAHUANCA') OR
            (departamento='LIMA' AND provincia='HUAROCHIRI' AND distrito='CHICLA') OR
            (departamento='LIMA' AND provincia='HUAROCHIRI' AND distrito='HUAROCHIRI') OR
            (departamento='LIMA' AND provincia='HUAROCHIRI' AND distrito='RICARDO PALMA') OR
            (departamento='LIMA' AND provincia='HUAROCHIRI' AND distrito='SAN ANTONIO') OR
            (departamento='LIMA' AND provincia='HUAROCHIRI' AND distrito='SAN MATEO') OR
            (departamento='LIMA' AND provincia='HUAROCHIRI' AND distrito='SANTA EULALIA') OR
            (departamento='LIMA' AND provincia='HUAROCHIRI' AND distrito='SURCO') OR
            (departamento='LIMA' AND provincia='HUAURA' AND distrito='CALETA DE CARQUIN') OR
            (departamento='LIMA' AND provincia='HUAURA' AND distrito='CHECRAS') OR
            (departamento='LIMA' AND provincia='HUAURA' AND distrito='HUACHO') OR
            (departamento='LIMA' AND provincia='HUAURA' AND distrito='HUALMAY') OR
            (departamento='LIMA' AND provincia='HUAURA' AND distrito='SANTA MARIA') OR
            (departamento='LIMA' AND provincia='HUAURA' AND distrito='SAYAN') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='ANCON') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='ATE') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='CARABAYLLO') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='CHACLACAYO') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='CHORRILLOS') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='CIENEGUILLA') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='COMAS') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='EL AGUSTINO') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='INDEPENDENCIA') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='LA MOLINA') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='LA VICTORIA') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='LOS OLIVOS') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='LURIGANCHO') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='LURIN') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='PACHACAMAC') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='PUCUSANA') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='PUENTE PIEDRA') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='PUNTA HERMOSA') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='PUNTA NEGRA') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='RIMAC') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='SAN BARTOLO') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='SAN JUAN DE LURIGANC') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='SAN JUAN DE MIRAFLOR') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='SAN MARTIN DE PORRES') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='SANTA ANITA') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='VILLA EL SALVADOR') OR
            (departamento='LIMA' AND provincia='LIMA' AND distrito='VILLA MARIA DEL TRIU') OR
            (departamento='LIMA' AND provincia='YAUYOS' AND distrito='HUANCAYA') OR
            (departamento='LIMA' AND provincia='YAUYOS' AND distrito='MIRAFLORES') OR
            (departamento='LIMA' AND provincia='YAUYOS' AND distrito='SAN JOAQUIN') OR
            (departamento='LIMA' AND provincia='YAUYOS' AND distrito='TOMAS') OR
            (departamento='MADRE DE DIOS' AND provincia='MANU' AND distrito='MADRE DE DIOS') OR
            (departamento='MADRE DE DIOS' AND provincia='TAMBOPATA' AND distrito='INAMBARI') OR
            (departamento='MADRE DE DIOS' AND provincia='TAMBOPATA' AND distrito='LAS PIEDRAS') OR
            (departamento='MADRE DE DIOS' AND provincia='TAMBOPATA' AND distrito='TAMBOPATA') OR
            (departamento='MOQUEGUA' AND provincia='ILO' AND distrito='ILO') OR
            (departamento='MOQUEGUA' AND provincia='ILO' AND distrito='PACOCHA') OR
            (departamento='MOQUEGUA' AND provincia='MARISCAL NIETO' AND distrito='CARUMAS') OR
            (departamento='MOQUEGUA' AND provincia='MARISCAL NIETO' AND distrito='MOQUEGUA') OR
            (departamento='MOQUEGUA' AND provincia='MARISCAL NIETO' AND distrito='SAMEGUA') OR
            (departamento='PIURA' AND provincia='AYABACA' AND distrito='AYABACA') OR
            (departamento='PIURA' AND provincia='AYABACA' AND distrito='PACAIPAMPA') OR
            (departamento='PIURA' AND provincia='AYABACA' AND distrito='SAPILLICA') OR
            (departamento='PIURA' AND provincia='HUANCABAMBA' AND distrito='HUANCABAMBA') OR
            (departamento='PIURA' AND provincia='MORROPON' AND distrito='CHALACO') OR
            (departamento='PIURA' AND provincia='MORROPON' AND distrito='CHULUCANAS') OR
            (departamento='PIURA' AND provincia='MORROPON' AND distrito='MORROPON') OR
            (departamento='PIURA' AND provincia='MORROPON' AND distrito='SALITRAL') OR
            (departamento='PIURA' AND provincia='MORROPON' AND distrito='SANTA CATALINA DE MO') OR
            (departamento='PIURA' AND provincia='PAITA' AND distrito='COLAN') OR
            (departamento='PIURA' AND provincia='PAITA' AND distrito='LA HUACA') OR
            (departamento='PIURA' AND provincia='PAITA' AND distrito='PAITA') OR
            (departamento='PIURA' AND provincia='PIURA' AND distrito='26 DE OCTUBRE') OR
            (departamento='PIURA' AND provincia='PIURA' AND distrito='CASTILLA') OR
            (departamento='PIURA' AND provincia='PIURA' AND distrito='CATACAOS') OR
            (departamento='PIURA' AND provincia='PIURA' AND distrito='CURA MORI') OR
            (departamento='PIURA' AND provincia='PIURA' AND distrito='EL TALLAN') OR
            (departamento='PIURA' AND provincia='PIURA' AND distrito='LA ARENA') OR
            (departamento='PIURA' AND provincia='PIURA' AND distrito='LA UNION') OR
            (departamento='PIURA' AND provincia='PIURA' AND distrito='PIURA') OR
            (departamento='PIURA' AND provincia='PIURA' AND distrito='TAMBO GRANDE') OR
            (departamento='PIURA' AND provincia='PIURA' AND distrito='VEINTISEIS DE OCTUBR') OR
            (departamento='PIURA' AND provincia='SECHURA' AND distrito='BELLAVISTA DE LA UNI') OR
            (departamento='PIURA' AND provincia='SECHURA' AND distrito='SECHURA') OR
            (departamento='PIURA' AND provincia='SECHURA' AND distrito='VICE') OR
            (departamento='PIURA' AND provincia='SULLANA' AND distrito='BELLAVISTA') OR
            (departamento='PIURA' AND provincia='SULLANA' AND distrito='IGNACIO ESCUDERO') OR
            (departamento='PIURA' AND provincia='SULLANA' AND distrito='LANCONES') OR
            (departamento='PIURA' AND provincia='SULLANA' AND distrito='MARCAVELICA') OR
            (departamento='PIURA' AND provincia='SULLANA' AND distrito='MIGUEL CHECA') OR
            (departamento='PIURA' AND provincia='SULLANA' AND distrito='QUERECOTILLO') OR
            (departamento='PIURA' AND provincia='SULLANA' AND distrito='SALITRAL') OR
            (departamento='PIURA' AND provincia='SULLANA' AND distrito='SULLANA') OR
            (departamento='PIURA' AND provincia='TALARA' AND distrito='EL ALTO') OR
            (departamento='PIURA' AND provincia='TALARA' AND distrito='LA BREA') OR
            (departamento='PIURA' AND provincia='TALARA' AND distrito='LOBITOS') OR
            (departamento='PIURA' AND provincia='TALARA' AND distrito='LOS ORGANOS') OR
            (departamento='PIURA' AND provincia='TALARA' AND distrito='MANCORA') OR
            (departamento='PUNO' AND provincia='AZANGARO' AND distrito='ACHAYA') OR
            (departamento='PUNO' AND provincia='AZANGARO' AND distrito='ARAPA') OR
            (departamento='PUNO' AND provincia='AZANGARO' AND distrito='AZANGARO') OR
            (departamento='PUNO' AND provincia='AZANGARO' AND distrito='CHUPA') OR
            (departamento='PUNO' AND provincia='AZANGARO' AND distrito='JOSE DOMINGO CHOQUEH') OR
            (departamento='PUNO' AND provincia='AZANGARO' AND distrito='SANTIAGO DE PUPUJA') OR
            (departamento='PUNO' AND provincia='CHUCUITO' AND distrito='JULI') OR
            (departamento='PUNO' AND provincia='EL COLLAO' AND distrito='ILAVE') OR
            (departamento='PUNO' AND provincia='HUANCANE' AND distrito='COJATA') OR
            (departamento='PUNO' AND provincia='HUANCANE' AND distrito='VILQUE CHICO') OR
            (departamento='PUNO' AND provincia='LAMPA' AND distrito='PARATIA') OR
            (departamento='PUNO' AND provincia='LAMPA' AND distrito='PUCARA') OR
            (departamento='PUNO' AND provincia='MELGAR' AND distrito='AYAVIRI') OR
            (departamento='PUNO' AND provincia='MELGAR' AND distrito='CUPI') OR
            (departamento='PUNO' AND provincia='PUNO' AND distrito='ACORA') OR
            (departamento='PUNO' AND provincia='PUNO' AND distrito='CHUCUITO') OR
            (departamento='PUNO' AND provincia='PUNO' AND distrito='PUNO') OR
            (departamento='PUNO' AND provincia='PUNO' AND distrito='VILQUE') OR
            (departamento='PUNO' AND provincia='SAN ROMAN' AND distrito='CABANA') OR
            (departamento='PUNO' AND provincia='SAN ROMAN' AND distrito='JULIACA') OR
            (departamento='PUNO' AND provincia='SAN ROMAN' AND distrito='SAN MIGUEL') OR
            (departamento='TACNA' AND provincia='JORGE BASADRE' AND distrito='ITE') OR
            (departamento='TACNA' AND provincia='JORGE BASADRE' AND distrito='LOCUMBA') OR
            (departamento='TACNA' AND provincia='TACNA' AND distrito='ALTO DE LA ALIANZA') OR
            (departamento='TACNA' AND provincia='TACNA' AND distrito='CALANA') OR
            (departamento='TACNA' AND provincia='TACNA' AND distrito='CIUDAD NUEVA') OR
            (departamento='TACNA' AND provincia='TACNA' AND distrito='CORONEL GREGORIO ALB') OR
            (departamento='TACNA' AND provincia='TACNA' AND distrito='LA YARADA LOS PALOS') OR
            (departamento='TACNA' AND provincia='TACNA' AND distrito='POCOLLAY') OR
            (departamento='TACNA' AND provincia='TACNA' AND distrito='SAMA') OR
            (departamento='TACNA' AND provincia='TACNA' AND distrito='TACNA') OR
            (departamento='TACNA' AND provincia='TARATA' AND distrito='TARATA') OR
            (departamento='TUMBES' AND provincia='CONTRALMIRANTE VILLA' AND distrito='ZORRITOS') OR
            (departamento='TUMBES' AND provincia='TUMBES' AND distrito='CORRALES') OR
            (departamento='TUMBES' AND provincia='TUMBES' AND distrito='LA CRUZ') OR
            (departamento='TUMBES' AND provincia='TUMBES' AND distrito='PAMPAS DE HOSPITAL') OR
            (departamento='TUMBES' AND provincia='ZARUMILLA' AND distrito='AGUAS VERDES') OR
            (departamento='TUMBES' AND provincia='ZARUMILLA' AND distrito='ZARUMILLA')
        )
        GROUP BY 1,2,3,4
), tmp_ubigeofinal_hst AS (
    SELECT  
        codmes, 
        tip_doc, 
        key_value, 
        ubigeofinal
    FROM tmp_ubigeo_1
    UNION ALL
    SELECT 
        codmes, 
        tip_doc, 
        key_value, 
        ubigeofinal
    FROM tmp_ubigeo_2
), tmp_pre_flg_nov as (
    select codmes, 
            tip_doc, 
            sbs_value,
            max(case when b.cod_clasificacion_deudor in ('0','1') then 1 else 0 end) as flg_norm_cpp,
            sum(case when ((substr(b.cod_cuenta_rcc,1,2) in ('14') and substr(b.cod_cuenta_rcc,4,1) in ('4')) or 
                    (substr(b.cod_cuenta_rcc, 1, 2) || '0' || substr(b.cod_cuenta_rcc, 4, 1) in ('1405', '1406') and 
                        substr(b.cod_cuenta_rcc, 7, 2) in ('19')) 
                    )
                    and b.cod_clasificacion_deudor <> '8'
                    then b.saldo 
                    else null 
                    end) as sld_ref,
            codmes as p_codmes
    from e_perm_aws.t_fact_report_rcc_rsk b 
    where (b.p_codmes between '202204' and '202211')
            and tipo_credito in ('11','12','13')
    group by codmes, tip_doc, sbs_value
), tmp_gm_repinf_tabla_3_rev AS (
    SELECT 
        a.codmes,
        a.key_value,
        a.tip_doc,
        a.cod_instit_financiera,
        a.sbs_value,
        MAX(a.dm) AS dm,
        MAX(a.dm_mesant) AS dm_mesant,
        MAX(a.saldo) AS saldo,
        MAX(a.saldo_mesant) AS saldo_mesant,
        MAX(a.var_saldo) AS var_saldo,
        MAX(CASE 
                WHEN b.codmes = '202211'
                    AND b.flg_norm_cpp = 1
                THEN 1 
                ELSE 0 
            END) AS flg_nov22,
        SUM(CASE 
                WHEN b.codmes BETWEEN 
                    DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '6' MONTH, '%Y%m')  AND 
                    DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR),'%Y%m') - INTERVAL '1' MONTH, '%Y%m')  
                THEN sld_ref 
                ELSE NULL 
            END) AS sld_ref_u6m,
        MAX(CASE 
                WHEN c.ubigeofinal IS NOT NULL
                THEN 1 
                ELSE 0
            END) AS flg_ubigeo,
        a.codmes p_codmes
    FROM tmp_gm_repinf_tabla_2_rev a
    LEFT JOIN tmp_pre_flg_nov b
    ON  a.tip_doc=b.tip_doc 
        AND a.sbs_value=b.sbs_value           
    LEFT JOIN tmp_ubigeofinal_hst c
    ON  a.tip_doc=c.tip_doc 
        AND a.key_value=c.key_value
        AND a.codmes=c.codmes      
    GROUP BY 1,2,3,4,5
), tmp_bd_reproinferido_ssff AS (
    SELECT 
        codmes,
        key_value,
        tip_doc,
        cod_instit_financiera,
        sbs_value,
        dm,
        dm_mesant,
        saldo,
        saldo_mesant,
        var_saldo,
        flg_nov22,
        flg_ubigeo,
        sld_ref_u6m
    FROM tmp_gm_repinf_tabla_3_rev
    WHERE flg_nov22=1 
        AND flg_ubigeo=1 
        AND var_saldo>=0.9 
        AND var_saldo<=1.1 
        AND (sld_ref_u6m is NULL) 
        AND dm_mesant>0 AND dm=0
), tmp_repro_inferido_ssff_hst AS (
    SELECT
        codmes,
        a.tip_doc AS tip_doc,
        a.key_value AS key_value,
        a.cod_instit_financiera AS cod_instit_financiera,
        1 AS flg_repro
    FROM tmp_bd_reproinferido_ssff a
), tmp_repros_hist AS (
    SELECT
        codmes,
        tip_doc,
        key_value,
        flg_repro
    FROM tmp_repro_ibk
    WHERE codmes >= '202301'
    UNION ALL
    SELECT
        codmes,
        tip_doc,
        key_value,
        flg_repro
    FROM tmp_repro_inferido_ssff_hst
    WHERE codmes BETWEEN '202101' AND '202212'
    UNION ALL
    SELECT
        codmes,
        tip_doc, 
        key_value,
        flg_repro
    FROM tmp_repro_inferido_ssff_hst
    WHERE codmes >= '202301'
        AND cod_instit_financiera <> '00002'
)
, tmp_flgs_repro_0 AS (
    SELECT
        b.codmes,
        b.tip_doc,
        b.key_value,
        MAX(b.flg_repro) AS flg_repro
    FROM tmp_repros_hist b
     INNER JOIN tmp_dim_tiempo t on 1=1
    WHERE b.codmes between t.lcodmesm02 AND t.ncodmesm10
    GROUP BY b.codmes, b.key_value, b.tip_doc 
), tmp_flgs_repro as (
    select  a.codmes,
            a.tip_doc, 
            a.key_value
    , max(case when b.codmes between (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+1' month,'%Y%m'))  and (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+6' month,'%Y%m'))  
            then coalesce(b.flg_repro,0)
            else null end) as flg_repro_p6m
			
	, max(case when b.codmes between (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+1' month,'%Y%m'))  and (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+7' month,'%Y%m'))  
            then coalesce(b.flg_repro,0)
            else null end) as flg_repro_p7m		
			
	, max(case when b.codmes between (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+1' month,'%Y%m'))  and (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+8' month,'%Y%m'))  
            then coalesce(b.flg_repro,0)
            else null end) as flg_repro_p8m		
			
    , max(case when b.codmes between (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+1' month,'%Y%m'))  and (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+9' month,'%Y%m'))  
            then coalesce(b.flg_repro,0)
            else null end) as flg_repro_p9m
			
	, max(case when b.codmes between (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+1' month,'%Y%m'))  and (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+10' month,'%Y%m'))  
            then coalesce(b.flg_repro,0)
            else null end) as flg_repro_p10m		

	, max(case when b.codmes between (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+1' month,'%Y%m'))  and (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+11' month,'%Y%m'))  
            then coalesce(b.flg_repro,0)
            else null end) as flg_repro_p11m						
			
    , max(case when b.codmes between (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+1' month,'%Y%m'))  and (date_format(cast(date_parse(cast(a.codmes as varchar),'%Y%m') as date) + interval '+12' month,'%Y%m'))  
            then coalesce(b.flg_repro,0)
            else null end) as flg_repro_p12m
    from TBD_PRE_FINAL_PO_FILTROS_0 a
    left join tmp_flgs_repro_0 b 
    on a.tip_doc = b.tip_doc and a.key_value = b.key_value
    group by a.codmes, a.key_value, a.tip_doc
), TBD_PRE_FINAL_PO_FILTROS AS (
    SELECT 
            a.flg_swap_p12m,
			a.flg_swap_p11m,
			a.flg_swap_p10m,
            a.flg_swap_p9m,
			a.flg_swap_p8m,
			a.flg_swap_p7m,
            a.flg_swap_p6m,
            a.flg_swap_u12m,
            a.codmes, 
            a.tip_doc, 
            a.key_value, 
            a.cod_instit_financiera, 
            a.linea_alta,
            a.edad,
            a.flg_edad, 
            a.dm_tc_0m, 
            a.dm_tc_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
            a.flg_malos_origen,
            a.flg_malos_origen_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
            a.dm_tc_1m, 
            a.dm_tc_2m, 
            a.dm_tc_3m, 
            a.dm_tc_4m, 
            a.dm_tc_5m, 
            a.dm_tc_6m, 
            a.dm_tc_7m, 
            a.dm_tc_8m, 
            a.dm_tc_9m, 
            a.dm_tc_10m, 
            a.dm_tc_11m, 
            a.dm_tc_12m,
            a.max_dm_tc_1m,   -- NUEVO
            a.max_dm_tc_2m,   -- NUEVO
            a.max_dm_tc_3m,
            a.max_dm_tc_4m,   -- NUEVO
            a.max_dm_tc_5m,   -- NUEVO
            a.max_dm_tc_6m,
            a.max_dm_tc_7m,
            a.max_dm_tc_8m,
            a.max_dm_tc_9m,
            a.max_dm_tc_10m,
            a.max_dm_tc_11m,
            a.max_dm_tc_12m,
			
            a.cc_default_desc_60_1,   -- NUEVO
            a.cc_default_desc_60_2,   -- NUEVO
            a.cc_default_desc_60_3,   -- NUEVO
            a.cc_default_desc_60_4,   -- NUEVO
            a.cc_default_desc_60_5,   -- NUEVO
            a.cc_default_desc_60_6,
            a.cc_default_desc_60_7,
            a.cc_default_desc_60_8,
            a.cc_default_desc_60_9,
            a.cc_default_desc_60_10,
            a.cc_default_desc_60_11,
            a.cc_default_desc_60_12,
			
            a.flg_cc_default_desc_60_1,   -- NUEVO
            a.flg_cc_default_desc_60_2,   -- NUEVO
            a.flg_cc_default_desc_60_3,   -- NUEVO
            a.flg_cc_default_desc_60_4,   -- NUEVO
            a.flg_cc_default_desc_60_5,   -- NUEVO
            a.flg_cc_default_desc_60_6,
            a.flg_cc_default_desc_60_7,
            a.flg_cc_default_desc_60_8,
            a.flg_cc_default_desc_60_9,
            a.flg_cc_default_desc_60_10,
            a.flg_cc_default_desc_60_11,
            a.flg_cc_default_desc_60_12,
            
			a.flg_cast_0m,
			a.flg_cast_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
            a.flg_cast_u6m,
            a.flg_cast_u9m,
            a.flg_cast_u12m,
            a.flg_cast_u24m,
            a.flg_sld_ref_0m,
            a.flg_sld_ref_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
            a.flg_sld_ref_u6m, 
            a.flg_sld_ref_u9m, 
            a.flg_sld_ref_u12m, 
            a.flg_sld_ree_0m,
            a.flg_sld_ree_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
            a.flg_sld_ree_u6m,
            a.flg_sld_jud_0m,
            a.flg_sld_jud_om2,   -- NUEVO (*_ORIGEN con RCC de 2 meses ANTES del alta: lcodmesm04)
            a.flg_sld_jud_u6m,
            a.flg_cast_u3m,
            a.flg_sld_ref_u3m,
            a.flg_sld_jud_u3m,
            a.flg_sld_jud_u9m,
            a.flg_sld_jud_u12m,
            a.flg_sld_jud_u24m,  
            a.flg_banc_u12m, 
            a.flg_garant_hip,
            a.flg_convenio, 
            a.flg_fraude,
			
            a.prelacion_0m,
            a.prelacion_1m,   -- NUEVO
            a.prelacion_2m,   -- NUEVO
            a.prelacion_3m,   -- NUEVO
            a.prelacion_4m,   -- NUEVO
            a.prelacion_5m,   -- NUEVO
            a.prelacion_6m,
            a.prelacion_7m,
            a.prelacion_8m,
            a.prelacion_9m,
            a.prelacion_10m,
            a.prelacion_11m,
            a.prelacion_12m,
            a.nombre_instit_financiera,
            a.nombre_tipo_inst_financiera,
            a.flg_mayor_cpp_m1,
            a.flg_entidades, 
            a.rango_linea_alta,
			
			a.tm60_1,   -- NUEVO
			a.tm60_2,   -- NUEVO
			a.tm60_3,   -- NUEVO
			a.tm60_4,   -- NUEVO
			a.tm60_5,   -- NUEVO
			a.tm60_6,
			a.tm60_7,
			a.tm60_8,
			a.tm60_9,
			a.tm60_10,
			a.tm60_11,
			a.tm60_12,
			
            a.target_60_1,   -- NUEVO
            a.target_60_2,   -- NUEVO
            a.target_60_3,   -- NUEVO
            a.target_60_4,   -- NUEVO
            a.target_60_5,   -- NUEVO
            a.target_60_6,
            a.target_60_7,
            a.target_60_8,
            a.target_60_9,
            a.target_60_10,
            a.target_60_11,
            a.target_60_12,
            a.saldo_tc_0m,
            a.saldo_tc_1m,
            a.saldo_tc_2m,
            a.saldo_tc_3m,
            a.saldo_tc_4m,
            a.saldo_tc_5m,
            a.saldo_tc_6m,
            a.saldo_tc_7m,
            a.saldo_tc_8m,
            a.saldo_tc_9m,
            a.saldo_tc_10m,
            a.saldo_tc_11m,
            a.saldo_tc_12m,
            a.cast_0m,
            a.cast_1m,
            a.cast_2m,
            a.cast_3m,
            a.cast_4m,
            a.cast_5m,
            a.cast_6m,
            a.cast_7m,
            a.cast_8m,
            a.cast_9m,
            a.cast_10m,
            a.cast_11m,
            a.cast_12m,
            a.sld_ref_0m,
            a.sld_ref_1m,
            a.sld_ref_2m,
            a.sld_ref_3m,
            a.sld_ref_4m,
            a.sld_ref_5m,
            a.sld_ref_6m,
            a.sld_ref_7m,
            a.sld_ref_8m,
            a.sld_ref_9m,
            a.sld_ref_10m,
            a.sld_ref_11m,
            a.sld_ref_12m,
            a.sld_ree_0m,
            a.sld_ree_1m,
            a.sld_ree_2m,
            a.sld_ree_3m,
            a.sld_ree_4m,
            a.sld_ree_5m,
            a.sld_ree_6m,
            a.sld_ree_7m,
            a.sld_ree_8m,
            a.sld_ree_9m,
            a.sld_ree_10m,
            a.sld_ree_11m,
            a.sld_ree_12m,
            a.sld_jud_0m,
            a.sld_jud_1m,
            a.sld_jud_2m,
            a.sld_jud_3m,
            a.sld_jud_4m,
            a.sld_jud_5m,
            a.sld_jud_6m,
            a.sld_jud_7m,
            a.sld_jud_8m,
            a.sld_jud_9m,
            a.sld_jud_10m,
            a.sld_jud_11m,
            a.sld_jud_12m,
            a.p_codmes,
            b.flg_repro_p6m,
			b.flg_repro_p7m,
			b.flg_repro_p8m,
            b.flg_repro_p9m,
			b.flg_repro_p10m,
			b.flg_repro_p11m,
            b.flg_repro_p12m
    FROM TBD_PRE_FINAL_PO_FILTROS_0 a
    LEFT JOIN tmp_flgs_repro b
    ON a.codmes = b.codmes
        AND a.tip_doc = b.tip_doc
        AND a.key_value = b.key_value
), TBD_SCORE AS (
    SELECT 
        a.codmes,              
        SUBSTR(a.tip_doc,1,1) AS tip_doc,             
        a.key_value ,          
        a.puntuacion,
        a.fecinformacion      
    from e_perm_aws.scr_admtcbank1_rsk a -- 202301-202608
     INNER JOIN tmp_dim_tiempo t on 1=1
    WHERE a.codmes = t.lcodmesm02
), TB1 AS (
    SELECT 
        DATE_FORMAT(DATE_PARSE(A.codmes,'%Y%m') + INTERVAL '2' MONTH, '%Y%m') AS codmes, 
        A.codmes as codmes_scr, 
        A.codmes as codmes_mrm, 
        A.tip_doc,
        A.key_value as id_value,
        B.puntuacion as score, 
        'global' as segmento,
        A.dm_tc_0m as nro_dm_m00,
        A.dm_tc_1m as nro_dm_m01,
        A.dm_tc_2m as nro_dm_m02,
        A.dm_tc_3m as nro_dm_m03,
        A.dm_tc_4m as nro_dm_m04,
        A.dm_tc_5m as nro_dm_m05,
        A.dm_tc_6m as nro_dm_m06,
        A.dm_tc_7m as nro_dm_m07,
        A.dm_tc_8m as nro_dm_m08,
        A.dm_tc_9m as nro_dm_m09,
        A.dm_tc_10m as nro_dm_m10,
        A.dm_tc_11m as nro_dm_m11,
        A.dm_tc_12m as nro_dm_m12,
        -- max de dias de mora por ventana (00m..12m)
        A.dm_tc_0m       as max_dm_00m,
        A.max_dm_tc_1m   as max_dm_01m,   -- NUEVO
        A.max_dm_tc_2m   as max_dm_02m,   -- NUEVO
        A.max_dm_tc_3m   as max_dm_03m,
        A.max_dm_tc_4m   as max_dm_04m,   -- NUEVO
        A.max_dm_tc_5m   as max_dm_05m,   -- NUEVO
        A.max_dm_tc_6m   as max_dm_06m,
        A.max_dm_tc_7m   as max_dm_07m,
        A.max_dm_tc_8m   as max_dm_08m,
        A.max_dm_tc_9m   as max_dm_09m,
        A.max_dm_tc_10m  as max_dm_10m,
        A.max_dm_tc_11m  as max_dm_11m,
        A.max_dm_tc_12m  as max_dm_12m,
		
        -- flag mora > 60 dias por ventana (1..12)
        A.tm60_1,   -- NUEVO
        A.tm60_2,   -- NUEVO
        A.tm60_3,   -- NUEVO
        A.tm60_4,   -- NUEVO
        A.tm60_5,   -- NUEVO
        A.tm60_6,
        A.tm60_7,
        A.tm60_8,
        A.tm60_9,
        A.tm60_10,
        A.tm60_11,
        A.tm60_12,
		
        -- target 60 (1/0/-1) por ventana (1..12)
        A.target_60_1,   -- NUEVO
        A.target_60_2,   -- NUEVO
        A.target_60_3,   -- NUEVO
        A.target_60_4,   -- NUEVO
        A.target_60_5,   -- NUEVO
        A.target_60_6,
        A.target_60_7,
        A.target_60_8,
        A.target_60_9,
        A.target_60_10,
        A.target_60_11,
        A.target_60_12,
		
		flg_malos_origen as flg_malo_orig,
        flg_sld_ref_0m,
        flg_sld_ref_u3m,
        flg_sld_ref_u6m,
        flg_sld_ref_u9m,
        flg_sld_ref_u12m,
        flg_cast_0m,
        flg_cast_u3m,
        flg_cast_u6m,
        flg_cast_u9m,
        flg_cast_u12m,
        flg_sld_jud_0m,
        flg_sld_jud_u3m,
        flg_sld_jud_u6m,
        flg_sld_jud_u9m,
        flg_sld_jud_u12m,
        -- descriptivo de flag malo por ventana (01m..05m; 06m..12m siguen abajo)
        -- dsc_flg_malo_01m (NUEVO)
        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD'
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO'
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE'
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_1 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_1 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_1 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.target_60_1, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_1, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_01m,
        -- dsc_flg_malo_02m (NUEVO)
        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD'
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO'
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE'
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_2 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_2 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_2 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.target_60_2, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_2, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_02m,
        -- dsc_flg_malo_03m (antes CAST(null))
        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD'
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO'
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE'
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_3 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_3 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_3 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.target_60_3, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_3, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_03m,
        -- dsc_flg_malo_04m (NUEVO)
        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD'
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO'
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE'
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_4 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_4 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_4 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.target_60_4, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_4, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_04m,
        -- dsc_flg_malo_05m (NUEVO)
        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD'
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTIA HIPOTECARIA Y CONVENIO'
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE'
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_5 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_5 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_5 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.target_60_5, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_5, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_05m,
		
		
        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD'
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTÍA HIPOTECARIA Y CONVENIO' 
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE'
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_6 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_6 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_6 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.flg_swap_p6m, -99999) = 1 THEN 'SWAPS_P12M'
            WHEN COALESCE(A.flg_repro_p6m, -99999) = 1 THEN 'REPROGRAMADO_P12M'
            WHEN COALESCE(A.target_60_6, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_6, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_06m,
		
		
		
        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD'
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTÍA HIPOTECARIA Y CONVENIO' 
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE'
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_7 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_7 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_7 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.flg_swap_p7m, -99999) = 1 THEN 'SWAPS_P12M'
            WHEN COALESCE(A.flg_repro_p7m, -99999) = 1 THEN 'REPROGRAMADO_P12M'
            WHEN COALESCE(A.target_60_7, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_7, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_07m,

        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD'
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTÍA HIPOTECARIA Y CONVENIO' 
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE'
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_8 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_8 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_8 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.flg_swap_p8m, -99999) = 1 THEN 'SWAPS_P12M'
            WHEN COALESCE(A.flg_repro_p8m, -99999) = 1 THEN 'REPROGRAMADO_P12M'
            WHEN COALESCE(A.target_60_8, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_8, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_08m,		
		
        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD'
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTÍA HIPOTECARIA Y CONVENIO' 
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE'
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_9 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_9 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_9 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.flg_swap_p9m, -99999) = 1 THEN 'SWAPS_P12M'
            WHEN COALESCE(A.flg_repro_p9m, -99999) = 1 THEN 'REPROGRAMADO_P12M'
            WHEN COALESCE(A.target_60_9, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_9, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_09m,
		
		
        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD'
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTÍA HIPOTECARIA Y CONVENIO' 
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE'
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_10 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_10 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_10 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.flg_swap_p10m, -99999) = 1 THEN 'SWAPS_P12M'
            WHEN COALESCE(A.flg_repro_p10m, -99999) = 1 THEN 'REPROGRAMADO_P12M'
            WHEN COALESCE(A.target_60_10, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_10, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_10m,		
		
		
		
        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD'
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTÍA HIPOTECARIA Y CONVENIO' 
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE'
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_11 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_11 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_11 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.flg_swap_p11m, -99999) = 1 THEN 'SWAPS_P12M'
            WHEN COALESCE(A.flg_repro_p11m, -99999) = 1 THEN 'REPROGRAMADO_P12M'
            WHEN COALESCE(A.target_60_11, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_11, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_11m,
		
        CASE
            WHEN COALESCE(A.flg_edad, -99999) = 0 THEN 'FLAG_EDAD' -- revisar si va en 99 o dirty
            WHEN COALESCE(A.flg_banc_u12m, -99999) = 0 THEN 'BANCARIZADO'
            WHEN COALESCE(A.flg_cast_om2, -99999) = 1 THEN 'CASTIGO_ORIGEN'
            WHEN COALESCE(A.flg_sld_jud_om2, -99999) = 1 THEN 'JUDICIAL_ORIGEN'
            WHEN COALESCE(A.flg_sld_ref_om2, -99999) = 1 THEN 'REFINANCIADO_ORIGEN'
            WHEN COALESCE(A.flg_sld_ree_om2, -99999) = 1 THEN 'REESTRUCTURADO_ORIGEN'
            WHEN COALESCE(A.flg_malos_origen_om2, -99999) = 1 THEN 'MALOS_ORIGEN'
            WHEN COALESCE(A.flg_cast_u24m, -99999) = 1 THEN 'CASTIGADO_U24M'
            WHEN COALESCE(A.flg_sld_jud_u24m, -99999) = 1 THEN 'JUDICIALES_U24M'
            WHEN COALESCE(A.flg_sld_ref_u6m, -99999) = 1 THEN 'REFINANCIADOS_U6M'
            WHEN COALESCE(A.flg_mayor_cpp_m1, -99999) = 1 THEN 'CLASIFICACION_MAYOR_CPP'
            WHEN COALESCE(A.flg_convenio, -99999) = 1 OR COALESCE(A.flg_garant_hip, -99999) = 1 THEN 'GARANTÍA HIPOTECARIA Y CONVENIO' -- revisar si va en 99 o dirty
            WHEN COALESCE(A.flg_fraude, -99999) = 1 THEN 'FRAUDE' -- revisar si va en 99 o dirty
            WHEN COALESCE(A.flg_entidades, -99999) = 0 THEN 'ENTIDADES'
            WHEN COALESCE(A.flg_swap_u12m, -99999) = 1 THEN 'SWAPS_U12M'
            WHEN cc_default_desc_60_12 = '1.UNCASHED' THEN 'UNCASHED'
            WHEN cc_default_desc_60_12 = '3.INSUFICIENTE' THEN 'INSUFICIENTE'
            WHEN cc_default_desc_60_12 = '4.INDETERMINADO' THEN 'INDETERMINADO'
            WHEN COALESCE(A.flg_swap_p12m, -99999) = 1 THEN 'SWAPS_P12M'
            WHEN COALESCE(A.flg_repro_p12m, -99999) = 1 THEN 'REPROGRAMADO_P12M'
            WHEN COALESCE(A.target_60_12, -99999) = 0 THEN 'BUENO'
            WHEN COALESCE(A.target_60_12, -99999) = 1 THEN 'MALO' ELSE 'OTROS'
        END AS dsc_flg_malo_12m,
		
        A.cod_instit_financiera,
        A.edad,
        A.linea_alta,
        -- prelacion por ventana (0m,1m..12m)
        A.prelacion_0m,
        A.prelacion_1m,   -- NUEVO
        A.prelacion_2m,   -- NUEVO
        A.prelacion_3m,   -- NUEVO
        A.prelacion_4m,   -- NUEVO
        A.prelacion_5m,   -- NUEVO
        A.prelacion_6m,
        A.prelacion_7m,
        A.prelacion_8m,
        A.prelacion_9m,
        A.prelacion_10m,
        A.prelacion_11m,
        A.prelacion_12m,
        A.saldo_tc_0m,
        A.saldo_tc_1m,
        A.saldo_tc_2m,
        A.saldo_tc_3m,
        A.saldo_tc_4m,
        A.saldo_tc_5m,
        A.saldo_tc_6m,
        A.saldo_tc_7m,
        A.saldo_tc_8m,
        A.saldo_tc_9m,
        A.saldo_tc_10m,
        A.saldo_tc_11m,
        A.saldo_tc_12m,
        A.cast_0m,
        A.cast_1m,
        A.cast_2m,
        A.cast_3m,
        A.cast_4m,
        A.cast_5m,
        A.cast_6m,
        A.cast_7m,
        A.cast_8m,
        A.cast_9m,
        A.cast_10m,
        A.cast_11m,
        A.cast_12m,
        A.sld_ref_0m,
        A.sld_ref_1m,
        A.sld_ref_2m,
        A.sld_ref_3m,
        A.sld_ref_4m,
        A.sld_ref_5m,
        A.sld_ref_6m,
        A.sld_ref_7m,
        A.sld_ref_8m,
        A.sld_ref_9m,
        A.sld_ref_10m,
        A.sld_ref_11m,
        A.sld_ref_12m,
        A.sld_ree_0m,
        A.sld_ree_1m,
        A.sld_ree_2m,
        A.sld_ree_3m,
        A.sld_ree_4m,
        A.sld_ree_5m,
        A.sld_ree_6m,
        A.sld_ree_7m,
        A.sld_ree_8m,
        A.sld_ree_9m,
        A.sld_ree_10m,
        A.sld_ree_11m,
        A.sld_ree_12m,
        A.sld_jud_0m,
        A.sld_jud_1m,
        A.sld_jud_2m,
        A.sld_jud_3m,
        A.sld_jud_4m,
        A.sld_jud_5m,
        A.sld_jud_6m,
        A.sld_jud_7m,
        A.sld_jud_8m,
        A.sld_jud_9m,
        A.sld_jud_10m,
        A.sld_jud_11m,
        A.sld_jud_12m
    FROM TBD_PRE_FINAL_PO_FILTROS A
        LEFT JOIN TBD_SCORE B 
        ON CAST(A.codmes AS varchar) = B.codmes
        AND A.key_value = B.key_value
        AND A.tip_doc = B.tip_doc
)
SELECT 
        M.codmes, 
        M.codmes_scr, 
        M.codmes_mrm, 
        M.tip_doc,
        M.id_value,
        cast(M.score as int) as score, 
        M.segmento,
        M.nro_dm_m00,
        M.nro_dm_m01,
        M.nro_dm_m02,
        M.nro_dm_m03,
        M.nro_dm_m04,
        M.nro_dm_m05,
        M.nro_dm_m06,
        M.nro_dm_m07,
        M.nro_dm_m08,
        M.nro_dm_m09,
        M.nro_dm_m10,
        M.nro_dm_m11,
        M.nro_dm_m12,
        M.max_dm_00m,
        M.max_dm_01m,
        M.max_dm_02m,
        M.max_dm_03m,
        M.max_dm_04m,
        M.max_dm_05m,
        M.max_dm_06m,
        M.max_dm_07m,
        M.max_dm_08m,
        M.max_dm_09m,
        M.max_dm_10m,
        M.max_dm_11m,
        M.max_dm_12m,
		
        M.tm60_1,
        M.tm60_2,
        M.tm60_3,
        M.tm60_4,
        M.tm60_5,
        M.tm60_6,
        M.tm60_7,
        M.tm60_8,
        M.tm60_9,
        M.tm60_10,
        M.tm60_11,
        M.tm60_12,
		
        M.target_60_1,
        M.target_60_2,
        M.target_60_3,
        M.target_60_4,
        M.target_60_5,
        M.target_60_6,
        M.target_60_7,
        M.target_60_8,
        M.target_60_9,
        M.target_60_10,
        M.target_60_11,
        M.target_60_12,
		
		
        M.flg_malo_orig,
        M.flg_sld_ref_0m,
        M.flg_sld_ref_u3m,
        M.flg_sld_ref_u6m,
        M.flg_sld_ref_u9m,
        M.flg_sld_ref_u12m,
        M.flg_cast_0m,
        M.flg_cast_u3m,
        M.flg_cast_u6m,
        M.flg_cast_u9m,
        M.flg_cast_u12m,
        M.flg_sld_jud_0m,
        M.flg_sld_jud_u3m,
        M.flg_sld_jud_u6m,
        M.flg_sld_jud_u9m,
        M.flg_sld_jud_u12m,
        M.dsc_flg_malo_01m,
        M.dsc_flg_malo_02m,
        M.dsc_flg_malo_03m,
        M.dsc_flg_malo_04m,
        M.dsc_flg_malo_05m,
        M.dsc_flg_malo_06m,
        M.dsc_flg_malo_07m,
        M.dsc_flg_malo_08m,
        M.dsc_flg_malo_09m,
        M.dsc_flg_malo_10m,
        M.dsc_flg_malo_11m,
        M.dsc_flg_malo_12m,
        M.cod_instit_financiera,
        M.edad,
        M.linea_alta,
        M.prelacion_0m as prelacion_0m,
        M.prelacion_1m as prelacion_1m,
        M.prelacion_2m as prelacion_2m,
        M.prelacion_3m as prelacion_3m,
        M.prelacion_4m as prelacion_4m,
        M.prelacion_5m as prelacion_5m,
        M.prelacion_6m as prelacion_6m,
        M.prelacion_7m as prelacion_7m,
        M.prelacion_8m as prelacion_8m,
        M.prelacion_9m as prelacion_9m,
        M.prelacion_10m as prelacion_10m,
        M.prelacion_11m as prelacion_11m,
        M.prelacion_12m as prelacion_12m,
	CASE
		WHEN M.dsc_flg_malo_12m IN (
			'UNCASHED',
			'INSUFICIENTE',
			'INDETERMINADO',
			'SWAPS_P12M',
			'REPROGRAMADO_P12M',
			'BUENO',
			'MALO'
		) AND (score IS NOT NULL) AND prelacion_0m = 1 THEN 1 ELSE 0
	END AS flg_est,
	CASE
		WHEN (
		(M.dsc_flg_malo_12m IN (
			'BUENO',
			'MALO'
		)
		AND prelacion_12m = 1
		)
		OR 
		(M.dsc_flg_malo_09m IN (
			'BUENO',
			'MALO'
		)
		AND prelacion_9m = 1
		) 
		OR
		(M.dsc_flg_malo_06m IN (
			'BUENO',
			'MALO'
		)
		AND prelacion_6m = 1
		) 
		)
		AND (score IS NOT NULL) THEN 1 ELSE 0
	END AS flg_per,
	
	M.saldo_tc_0m,
	M.saldo_tc_1m,
	M.saldo_tc_2m,
	M.saldo_tc_3m,
	M.saldo_tc_4m,
	M.saldo_tc_5m,
	M.saldo_tc_6m,
	M.saldo_tc_7m,
	M.saldo_tc_8m,
	M.saldo_tc_9m,
	M.saldo_tc_10m,
	M.saldo_tc_11m,
	M.saldo_tc_12m,
	M.cast_0m,
	M.cast_1m,
	M.cast_2m,
	M.cast_3m,
	M.cast_4m,
	M.cast_5m,
	M.cast_6m,
	M.cast_7m,
	M.cast_8m,
	M.cast_9m,
	M.cast_10m,
	M.cast_11m,
	M.cast_12m,
	M.sld_ref_0m,
	M.sld_ref_1m,
	M.sld_ref_2m,
	M.sld_ref_3m,
	M.sld_ref_4m,
	M.sld_ref_5m,
	M.sld_ref_6m,
	M.sld_ref_7m,
	M.sld_ref_8m,
	M.sld_ref_9m,
	M.sld_ref_10m,
	M.sld_ref_11m,
	M.sld_ref_12m,
	M.sld_ree_0m,
	M.sld_ree_1m,
	M.sld_ree_2m,
	M.sld_ree_3m,
	M.sld_ree_4m,
	M.sld_ree_5m,
	M.sld_ree_6m,
	M.sld_ree_7m,
	M.sld_ree_8m,
	M.sld_ree_9m,
	M.sld_ree_10m,
	M.sld_ree_11m,
	M.sld_ree_12m,
	M.sld_jud_0m,
	M.sld_jud_1m,
	M.sld_jud_2m,
	M.sld_jud_3m,
	M.sld_jud_4m,
	M.sld_jud_5m,
	M.sld_jud_6m,
	M.sld_jud_7m,
	M.sld_jud_8m,
	M.sld_jud_9m,
	M.sld_jud_10m,
	M.sld_jud_11m,
	M.sld_jud_12m,
    (localtimestamp - interval '5' hour) as fch_creacion,
	M.codmes as p_codmes
FROM TB1 M ;




-- =============================================================================================
-- Sin duplicados: max_dm_12m (peor mora acumulada a 12m)
-- =============================================================================================


CREATE TABLE disc_model_owner.enr_admtcbk_2_v2 AS
WITH 
BASE AS (
SELECT
    codmes_mrm as codmes, -- Mes de alta
    tip_doc,
    id_value as key_value,
    -- score,
    -- segmento,
 
    max_dm_00m,
    max_dm_01m,
    max_dm_02m,
    max_dm_03m,
    max_dm_04m,
    max_dm_05m,
    max_dm_06m,
    max_dm_07m,
    max_dm_08m,
    max_dm_09m,
    max_dm_10m,
    max_dm_11m,
    max_dm_12m,

    saldo_tc_1m,
	saldo_tc_2m,
	saldo_tc_3m,
	saldo_tc_4m,
	saldo_tc_5m,
	saldo_tc_6m,
	saldo_tc_7m,
	saldo_tc_8m,
	saldo_tc_9m,
	saldo_tc_10m,
	saldo_tc_11m,
	saldo_tc_12m,
    
	cast_1m,
	cast_2m,
	cast_3m,
	cast_4m,
	cast_5m,
	cast_6m,
	cast_7m,
	cast_8m,
	cast_9m,
	cast_10m,
	cast_11m,
	cast_12m,

	sld_ref_1m,
	sld_ref_2m,
	sld_ref_3m,
	sld_ref_4m,
	sld_ref_5m,
	sld_ref_6m,
	sld_ref_7m,
	sld_ref_8m,
	sld_ref_9m,
	sld_ref_10m,
	sld_ref_11m,
	sld_ref_12m,

	sld_ree_1m,
	sld_ree_2m,
	sld_ree_3m,
	sld_ree_4m,
	sld_ree_5m,
	sld_ree_6m,
	sld_ree_7m,
	sld_ree_8m,
	sld_ree_9m,
	sld_ree_10m,
	sld_ree_11m,
	sld_ree_12m,

	sld_jud_1m,
	sld_jud_2m,
	sld_jud_3m,
	sld_jud_4m,
	sld_jud_5m,
	sld_jud_6m,
	sld_jud_7m,
	sld_jud_8m,
	sld_jud_9m,
	sld_jud_10m,
	sld_jud_11m,
	sld_jud_12m,
  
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

    cod_instit_financiera,
    -- edad,
    -- linea_alta,
    
    -- flg_est,
    -- flg_per,
    fch_creacion
    -- p_codmes
FROM (
    SELECT
        p.*,
        ROW_NUMBER() OVER (
            PARTITION BY p.codmes_mrm, p.id_value, p.tip_doc, p.cod_instit_financiera
            ORDER BY
                    COALESCE(p.max_dm_12m, -1) DESC,
                    COALESCE(p.max_dm_11m, -1) DESC,
                    COALESCE(p.max_dm_10m, -1) DESC,
                    COALESCE(p.max_dm_09m, -1) DESC,
                    COALESCE(p.max_dm_08m, -1) DESC,
                    COALESCE(p.max_dm_07m, -1) DESC,
                    COALESCE(p.max_dm_06m, -1) DESC,
                    COALESCE(p.max_dm_05m, -1) DESC,
                    COALESCE(p.max_dm_04m, -1) DESC,
                    COALESCE(p.max_dm_03m, -1) DESC,
                    COALESCE(p.max_dm_02m, -1) DESC,
                    COALESCE(p.max_dm_01m, -1) DESC
       ) AS rn
    FROM disc_model_owner.enr_admtcbk_1_v2 p
    WHERE p.tip_doc = '1'
) t
WHERE t.rn = 1
),
score_vc AS (
    SELECT
        A.*,
        CASE WHEN A.cod_instit_financiera = '00002' THEN 1 ELSE 0 END AS flg_ibk, 

        B.probabilidad AS pd_raw,
        CASE WHEN B.probabilidad IS NOT NULL THEN 1 ELSE 0 END AS flg_pd_raw
    FROM base A
    LEFT JOIN d_perm_aws.scr_vcadmbnk_final_hist_rsk B -- Info: 202311 - 202608.
        ON A.codmes = B.codmes
        AND A.tip_doc = B.cod_tip_doc
        AND A.key_value = B.key_value
    
),
targets as (
    SELECT
        *,
    CASE WHEN dsc_flg_malo_12m IN (
                    'INDETERMINADO', 
                    'INSUFICIENTE',  
                    'BUENO',         
                    'MALO',         
                    'UNCASHED'
                ) THEN 1 ELSE 0 END AS flg_clean,

        -- TARGET 01M
    CASE
        WHEN codmes <= '202606' THEN
            CASE
                
                WHEN max_dm_01m > 60
                  OR cast_1m    > 0
                  OR sld_ref_1m > 0
                  OR sld_ree_1m > 0
                  OR sld_jud_1m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_01m,

    -- TARGET 02M
    CASE
        WHEN codmes <= '202605' THEN
            CASE
                
                WHEN max_dm_02m > 60
                  OR cast_2m    > 0
                  OR sld_ref_2m > 0
                  OR sld_ree_2m > 0
                  OR sld_jud_2m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_02m,

    -- TARGET 03M
    CASE
        WHEN codmes <= '202604' THEN
            CASE
                
                WHEN max_dm_03m > 60
                  OR cast_3m    > 0
                  OR sld_ref_3m > 0
                  OR sld_ree_3m > 0
                  OR sld_jud_3m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_03m,

    -- TARGET 04M
    CASE
        WHEN codmes <= '202603' THEN
            CASE
                
                WHEN max_dm_04m > 60
                  OR cast_4m    > 0
                  OR sld_ref_4m > 0
                  OR sld_ree_4m > 0
                  OR sld_jud_4m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_04m,

    -- TARGET 05M
    CASE
        WHEN codmes <= '202602' THEN
            CASE
                
                WHEN max_dm_05m > 60
                  OR cast_5m    > 0
                  OR sld_ref_5m > 0
                  OR sld_ree_5m > 0
                  OR sld_jud_5m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_05m,

    -- TARGET 06M
    CASE
        WHEN codmes <= '202601' THEN
            CASE
                
                WHEN max_dm_06m > 60
                  OR cast_6m    > 0
                  OR sld_ref_6m > 0
                  OR sld_ree_6m > 0
                  OR sld_jud_6m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_06m,

    -- TARGET 07M
    CASE
        WHEN codmes <= '202512' THEN
            CASE
                
                WHEN max_dm_07m > 60
                  OR cast_7m    > 0
                  OR sld_ref_7m > 0
                  OR sld_ree_7m > 0
                  OR sld_jud_7m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_07m,

    -- TARGET 08M
    CASE
        WHEN codmes <= '202511' THEN
            CASE
                
                WHEN max_dm_08m > 60
                  OR cast_8m    > 0
                  OR sld_ref_8m > 0
                  OR sld_ree_8m > 0
                  OR sld_jud_8m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_08m,

    -- TARGET 09M
    CASE
        WHEN codmes <= '202510' THEN
            CASE
                
                WHEN max_dm_09m > 60
                  OR cast_9m    > 0
                  OR sld_ref_9m > 0
                  OR sld_ree_9m > 0
                  OR sld_jud_9m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_09m,

    -- TARGET 10M
    CASE
        WHEN codmes <= '202509' THEN
            CASE
                
                WHEN max_dm_10m > 60
                  OR cast_10m    > 0
                  OR sld_ref_10m > 0
                  OR sld_ree_10m > 0
                  OR sld_jud_10m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_10m,

    -- TARGET 11M
    CASE
        WHEN codmes <= '202508' THEN
            CASE
                
                WHEN max_dm_11m > 60
                  OR cast_11m    > 0
                  OR sld_ref_11m > 0
                  OR sld_ree_11m > 0
                  OR sld_jud_11m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_11m,

    -- TARGET 12M
    CASE
        WHEN codmes <= '202507' THEN
            CASE
                
                WHEN max_dm_12m > 60
                  OR cast_12m    > 0
                  OR sld_ref_12m > 0
                  OR sld_ree_12m > 0
                  OR sld_jud_12m > 0
                THEN 1
                ELSE 0
            END
        ELSE NULL
    END AS target_12m

    -- -- Target a 12M para todos
    -- CASE
    --     WHEN codmes <= '202507' THEN
    --         CASE
    --             WHEN max_dm_12m > 60
    --               OR cast_12m  > 0
    --               OR sld_jud_12m > 0
    --               OR sld_ref_12m > 0
    --               OR sld_ree_12m > 0
    --             THEN 1
    --             ELSE 0
    --         END
    --     ELSE NULL
    -- END AS flg_target_tc_12m
    FROM score_vc
)
SELECT 
*
FROM targets;



-- =============================================================================================
-- Verificacion: la tabla resultante NO debe tener duplicados (debe devolver 0 filas)
-- =============================================================================================
-- SELECT codmes, key_value, tip_doc, cod_instit_financiera, COUNT(*) AS n
-- FROM disc_model_owner.enr_admtcbk_2_v2
-- GROUP BY 1,2,3,4 HAVING COUNT(*) > 1;

-- -- ==============================================================================================
-- -- CUBO 

-- SELECT 
--     codmes,
--     CASE dsc_flg_malo_12m
--         WHEN 'FLAG_EDAD'                        THEN '01_FLAG_EDAD'
--         WHEN 'BANCARIZADO'                      THEN '02_BANCARIZADO'
--         WHEN 'CASTIGO_ORIGEN'                   THEN '03_CASTIGO_ORIGEN'
--         WHEN 'JUDICIAL_ORIGEN'                  THEN '04_JUDICIAL_ORIGEN'
--         WHEN 'REFINANCIADO_ORIGEN'              THEN '05_REFINANCIADO_ORIGEN'
--         WHEN 'REESTRUCTURADO_ORIGEN'            THEN '06_REESTRUCTURADO_ORIGEN'
--         WHEN 'MALOS_ORIGEN'                     THEN '07_MALOS_ORIGEN'
--         WHEN 'CASTIGADO_U24M'                   THEN '08_CASTIGADO_U24M'
--         WHEN 'JUDICIALES_U24M'                  THEN '09_JUDICIALES_U24M'
--         WHEN 'REFINANCIADOS_U6M'                THEN '10_REFINANCIADOS_U6M'
--         WHEN 'CLASIFICACION_MAYOR_CPP'          THEN '11_CLASIFICACION_MAYOR_CPP'
--         WHEN 'GARANTÍA HIPOTECARIA Y CONVENIO'  THEN '12_GARANTÍA HIPOTECARIA Y CONVENIO'
--         WHEN 'FRAUDE'                           THEN '13_FRAUDE'
--         WHEN 'ENTIDADES'                        THEN '14_ENTIDADES'
--         WHEN 'SWAPS_U12M'                       THEN '15_SWAPS_U12M'
--         WHEN 'UNCASHED'                         THEN '16_UNCASHED'
--         WHEN 'INSUFICIENTE'                     THEN '17_INSUFICIENTE'
--         WHEN 'INDETERMINADO'                    THEN '18_INDETERMINADO'
--         WHEN 'SWAPS_P12M'                       THEN '19_SWAPS_P12M'
--         WHEN 'REPROGRAMADO_P12M'                THEN '20_REPROGRAMADO_P12M'
--         WHEN 'BUENO'                            THEN '21_BUENO'
--         WHEN 'MALO'                             THEN '22_MALO'
--         ELSE '23_OTROS'
--     END AS dsc_flg_malo_12m,
--     flg_clean,
--     flg_ibk,
--     flg_pd_raw,
--     -- nodo,
--     COUNT(*) AS n,
--     SUM(target_12m) AS target_12m,
--     SUM(flg_target_tc_12m) AS target_12m_v2,
--     AVG(pd_raw) AS pd_raw
-- FROM disc_model_owner.enr_admtcbk_2_v2
-- group by 1, 2, 3, 4,5
-- order by 1
