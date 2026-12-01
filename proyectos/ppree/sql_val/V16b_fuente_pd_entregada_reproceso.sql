-- ============================================================================
-- V16b. DE DONDE SALE prob_modelo DE LA TABLA ENTREGADA (2 de 2). READ-ONLY.
--   Candidata: el reproceso con el que se calibro el V1.0,
--   disc_riesgos.t_b39918_scr_stockpp_itc_reen_reprocesov4, en el MISMO mes
--   (desfase 0) y en el mes SIGUIENTE (desfase 1, la foto posterior al desembolso).
--   Si empata en desfase 1, la entregada usa la PD post-desembolso del V1.0.
-- ============================================================================
WITH a AS (
  SELECT CAST(cod_mes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(prob_modelo AS DOUBLE)) AS p
  FROM d_perm_aws.t_agg_comppree_rsk_v2
  WHERE CAST(cod_mes AS VARCHAR) IN ('202401', '202501', '202509')
  GROUP BY CAST(cod_mes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
),
s AS (
  SELECT CAST(codmes AS VARCHAR) AS cm, CAST(cod_tip_doc AS VARCHAR) AS td,
         CAST(key_value AS VARCHAR) AS kv, AVG(CAST(pd_comppp_reen_itc AS DOUBLE)) AS p
  FROM disc_riesgos.t_b39918_scr_stockpp_itc_reen_reprocesov4
  WHERE CAST(codmes AS VARCHAR) IN ('202401', '202402', '202501', '202502', '202509', '202510')
    AND pd_comppp_reen_itc IS NOT NULL
  GROUP BY CAST(codmes AS VARCHAR), CAST(cod_tip_doc AS VARCHAR), CAST(key_value AS VARCHAR)
),
x AS (
  SELECT a.cm, 0 AS desfase, a.p AS pa, s.p AS ps
  FROM a LEFT JOIN s ON s.cm = a.cm AND s.td = a.td AND s.kv = a.kv
  UNION ALL
  SELECT a.cm, 1 AS desfase, a.p AS pa, s.p AS ps
  FROM a LEFT JOIN s
    ON s.cm = DATE_FORMAT(DATE_ADD('month', 1, DATE_PARSE(a.cm, '%Y%m')), '%Y%m')
   AND s.td = a.td AND s.kv = a.kv
)
SELECT cm AS cod_mes, desfase,
       COUNT(*) AS n_entregada,
       COUNT(ps) AS n_cruzan,
       SUM(CASE WHEN abs(pa - ps) < 1e-12 THEN 1 ELSE 0 END) AS n_identicas,
       MAX(abs(pa - ps)) AS dif_max
FROM x
GROUP BY cm, desfase
ORDER BY 1, 2
