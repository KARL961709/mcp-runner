-- =============================================================================================
-- DRIVER: TIPO_CLIENTE
-- =============================================================================================


DROP TABLE disc_model_owner.enr_admtcbk_3_v2;
CREATE TABLE disc_model_owner.enr_admtcbk_3_v2 AS

WITH
altas_monitoreo as (
    
    SELECT 
    *  
    FROM disc_model_owner.enr_admtcbk_2_v2 -- info desde 201901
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
     INNER JOIN altas_monitoreo d on a.periodo = d.codmes and SUBSTR(a.subject_id, 3) = d.key_value -- clave para reducir tiempo de ejecucion
    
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
    b.fuente,
    b.sit_lab,
    CASE 
        WHEN a.codmes < '202201' THEN NULL
        WHEN b.tipo_ingreso = 'DEPENDIENTE' THEN 'DEP' ELSE 'NO_DEP' END AS tipo_ingreso

FROM altas_monitoreo AS a

LEFT JOIN sit_lab_vf AS b
    ON a.codmes = b.codmes
    AND a.tip_doc = b.tip_doc
    AND a.key_value = b.key_value
;


-- =============================================================================================
-- Verificacion duplicados
-- =============================================================================================
-- SELECT codmes, key_value, tip_doc, cod_instit_financiera, COUNT(*) AS n
-- FROM disc_model_owner.enr_admtcbk_3
-- GROUP BY 1,2,3,4 HAVING COUNT(*) > 1;