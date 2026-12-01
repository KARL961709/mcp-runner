-- ============================================================================
-- V16a. DE DONDE SALE prob_modelo DE LA TABLA ENTREGADA (1 de 2). READ-ONLY.
--   Candidata: disc_model_owner.scr_stk_ree_pp_cal_2023_202610, la que el insumo
--   de la calibracion lee en cod_mes = codmes_mrm (foto previa al desembolso).
--   Identidad fila a fila en cuatro meses de control, mismo cod_mes.
--   n_identicas = n_entregada -> la entregada sale de esa tabla con esa ancla.
--   Las dos fuentes se agregan por llave antes del join: un duplicado inflaria pares.
-- ============================================================================
WITH a AS (
  SELECT CAST(cod_mes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(prob_modelo AS DOUBLE)) AS p
  FROM d_perm_aws.t_agg_comppree_rsk_v2
  WHERE CAST(cod_mes AS VARCHAR) IN ('202401', '202501', '202509', '202610')
  GROUP BY CAST(cod_mes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
),
s AS (
  SELECT CAST(cod_mes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(prob_modelo AS DOUBLE)) AS p
  FROM disc_model_owner.scr_stk_ree_pp_cal_2023_202610
  WHERE CAST(cod_mes AS VARCHAR) IN ('202401', '202501', '202509', '202610')
  GROUP BY CAST(cod_mes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
)
SELECT a.cm AS cod_mes,
       COUNT(*) AS n_entregada,
       COUNT(s.p) AS n_cruzan,
       SUM(CASE WHEN abs(a.p - s.p) < 1e-12 THEN 1 ELSE 0 END) AS n_identicas,
       MAX(abs(a.p - s.p)) AS dif_max
FROM a
LEFT JOIN s ON s.cm = a.cm AND s.td = a.td AND s.kv = a.kv
GROUP BY a.cm
ORDER BY 1
