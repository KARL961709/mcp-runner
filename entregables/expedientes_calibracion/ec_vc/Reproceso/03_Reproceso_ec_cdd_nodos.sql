-- =============================================================================================
-- DRIVER: nodos
-- =============================================================================================

DROP TABLE disc_model_owner.enr_ec_cdd_2;


CREATE TABLE disc_model_owner.enr_ec_cdd_2 AS
WITH universo AS (
    SELECT 
        a.*, 
        b.nodos_p1 AS nodo, 
        CASE WHEN b.nodos_p1 IS NOT NULL THEN 1 ELSE 0 END AS flg_nodo

    FROM disc_model_owner.enr_ec_cdd a
    LEFT JOIN disc_model_owner.enr_ec_cdd_nodos_vc b
        ON CAST(a.codmes AS VARCHAR) = b.codmes
       AND a.tip_doc = b.tipdoc
       AND a.key_value = b.key_value
    WHERE a.tip_doc = '1'
      AND NOT (a.codmes BETWEEN '202311' AND '202608' AND a.pd_raw IS NULL)
)
SELECT * 
FROM universo;


-- =============================================================================================
-- Tabla final para calibracion
-- =============================================================================================

DROP TABLE disc_model_owner.ds_ec_cdd_cal;
CREATE TABLE disc_model_owner.ds_ec_cdd_cal AS
WITH 
UNIVERSO AS (
    SELECT
        CAST(codmes AS VARCHAR) AS CODMES,
        CAST(tip_doc AS VARCHAR) AS tip_doc,
        key_value,
        cod_instit_financiera,
        case when cod_instit_financiera = '00002' then 1 else 0 end as flg_ibk,
        sub_producto,
        nodo,
        pd_raw,
        flg_pd_raw,
        flg_calib,
        flg_clean,
        target_01m,
        target_02m,
        target_03m,
        target_04m,
        target_05m,
        target_06m,
        target_07m,
        target_08m,
        target_09m,
        target_10m,
        target_11m,
        target_12m
    FROM disc_model_owner.enr_ec_cdd_2
    where sub_producto in ('CDD', 'EC')
),
sitlab_rank AS (
    SELECT
        CAST(a.tip_doc AS VARCHAR) AS tip_doc,
        SUBSTR(a.subject_id, 3) AS key_value,
        a.periodo AS codmes,
        a.fuente,
        a.sit_lab,
        a.p_fecinformacion,
        ROW_NUMBER() OVER (
            PARTITION BY SUBSTR(a.subject_id, 3), a.periodo, CAST(a.tip_doc AS VARCHAR)
            ORDER BY a.p_fecinformacion DESC
        ) AS rn
    FROM e_perm_aws.ds_rtd_rskvol_cas_ingr_ir a
    INNER JOIN UNIVERSO d 
    on a.periodo = d.codmes and SUBSTR(a.subject_id, 3) = d.key_value -- clave para reducir tiempo de ejecucion
    
    WHERE CAST(a.periodo AS INT) >= 202201
        AND CAST(a.numcarga AS INT) = 1
),
sit_lab_vf AS (
    SELECT 
        tip_doc,
        key_value,
        codmes,
        fuente,
        sit_lab,
        CASE
            WHEN sit_lab = 'DEPENDIENTE' AND fuente NOT IN ('INFERIDO', 'EXPERIAN','SUSALUD','INFERIDO_IND_MVP') 
                THEN 'DEPENDIENTE'
            WHEN sit_lab = 'DEPENDIENTE' AND fuente IN ('INFERIDO', 'EXPERIAN','SUSALUD','INFERIDO_IND_MVP') 
                THEN 'MIXTO'
            WHEN sit_lab = 'MIXTO' 
                THEN 'MIXTO'
            ELSE 'INDEPENDIENTE'
        END AS tipo_ingreso
    FROM sitlab_rank
    WHERE rn = 1
)

SELECT
    a.*,
    -- b.fuente,
    -- b.sit_lab,
    CASE 
        WHEN a.codmes < '202201' THEN NULL
        WHEN b.tipo_ingreso = 'DEPENDIENTE' THEN 'DEP' ELSE 'NO_DEP' END AS tipo_ingreso

FROM UNIVERSO AS a

LEFT JOIN sit_lab_vf AS b
    ON a.codmes = b.codmes
    AND a.tip_doc = b.tip_doc
    AND a.key_value = b.key_value
;



-- -- ==============================================================================================

-- -- -- CUBO

-- SELECT 
--     codmes,
--     COUNT(*) AS n,
--     AVG(target_01m) AS target_01m,
--     AVG(target_02m) AS target_02m,
--     AVG(target_03m) AS target_03m,
--     AVG(target_04m) AS target_04m,
--     AVG(target_05m) AS target_05m,
--     AVG(target_06m) AS target_06m,
--     AVG(target_07m) AS target_07m,
--     AVG(target_08m) AS target_08m,
--     AVG(target_09m) AS target_09m,
--     AVG(target_10m) AS target_10m,
--     AVG(target_11m) AS target_11m,
--     AVG(target_12m) AS target_12m,
--     avg(pd_raw) AS pd_raw
-- FROM disc_model_owner.ds_ec_cdd_cal
-- where 1=1
--   AND flg_clean = 1
--   AND flg_ibk = 1
-- group by 1
-- order by 1


-- -- ==============================================================================================
-- -- CUBO 
-- SELECT 
--     codmes,
--     flg_ibk,
--     sub_producto,
--     nodo,
--     COUNT(*) AS n,
--     SUM(target_12m) AS target_12m,
--     AVG(pd_raw) AS pd_raw
-- FROM disc_model_owner.ds_ec_cdd_cal
-- where flg_clean = 1
-- group by 1, 2, 3, 4
-- order by 1


