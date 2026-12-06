-- =============================================================================================
-- DRIVER: nodos
-- =============================================================================================

DROP TABLE disc_model_owner.enr_admtcbk_4_v2;


CREATE TABLE disc_model_owner.enr_admtcbk_4_v2 AS
WITH universo AS (
    SELECT 
        a.*, 
        b.nodos_p1 AS nodo, 
        CASE WHEN b.nodos_p1 IS NOT NULL THEN 1 ELSE 0 END AS flg_nodo

    FROM disc_model_owner.enr_admtcbk_3_v2 a
    LEFT JOIN disc_model_owner.enr_nodos_tcbank_vc b
        ON a.codmes = b.codmes
       AND a.tip_doc = b.tipdoc
       AND a.key_value = b.key_value
    WHERE tip_doc = '1'
    AND NOT (a.codmes BETWEEN '202311' AND '202608' AND a.pd_raw IS NULL)
)
SELECT * 
FROM universo;



-- =============================================================================================
-- Tabla para calibración
-- =============================================================================================
DROP TABLE disc_model_owner.ds_adm_tcbank_cal;

CREATE TABLE disc_model_owner.ds_adm_tcbank_cal AS

SELECT
    codmes,
    tip_doc,
    key_value,
    cod_instit_financiera,
    flg_ibk,
    

    tipo_ingreso,
    nodo,
    pd_raw,
    flg_pd_raw,

    -- FLAG DE CALIBRACIÓN
    1 AS flg_calib,

    -- FLAG CLEAN
    flg_clean,

    -- Target calib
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
    
    -- -- target
    -- flg_target_tc_12m

FROM disc_model_owner.enr_admtcbk_4_v2;

-- ==============================================================================================

-- -- CUBO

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
-- FROM disc_model_owner.ds_adm_tcbank_cal
-- where flg_clean = 1
-- group by 1
-- order by 1

-- ==============================================================================================
-- CUBO 

-- SELECT 
--     codmes,
--     tipo_ingreso,
--     flg_ibk,
--     nodo,
--     COUNT(*) AS n,
--     SUM(target_12m) AS target_12m,
--     avg(pd_raw) AS pd_raw
-- FROM disc_model_owner.ds_adm_tcbank_cal
-- where flg_clean = 1
-- group by 1, 2, 3,4
-- order by 1



