-- ============================================================================
-- V13. ESTRUCTURA DE LAS DOS TABLAS ENTREGADAS. READ-ONLY, un statement, agregado.
--
--   LAS TABLAS
--     d_perm_aws.ds_stk_ree_pp_cal_v2      insumo de calibracion, version 2
--     d_perm_aws.t_agg_comppree_rsk_v2     tabla scoreada del modelo, version 2
--
--   POR QUE ESTA QUERY EXISTE. Ninguna de las dos se construye desde este repo:
--   un grep de mcp-runner las devuelve SOLO como texto en la exploracion de
--   escfen_ree, y ahi la referencia es a la hermana SIN sufijo
--   (e_perm_aws.t_agg_comppree_rsk) y con el schema marcado TENTATIVO, porque e01
--   nunca volvio. O sea que vienen del camino de produccion / MLOps
--   (ree_scoring/71, cppibkren en SageMaker), no de la fabrica.
--   Consecuencia: desde aca NO SE PUEDE SABER que calibracion llevan. Puede ser
--   V2-MEJOR (Platt COMUN), V2-ACTUAL (Platt por celda) o todavia la cadena V1
--   (BetaCal + Vasicek con rho 0.0380301160). Las tres producen un
--   prob_modelo_cal con la misma pinta y niveles parecidos.
--
--   LO QUE SI SE PUEDE: identificar la cadena midiendola, igual que se hizo con
--   scr_stk_ree_pp_cal_202611_v2 (resulto ser V1, probado a 5e-10). Para eso hace
--   falta reproducir la cadena desde la pd cruda, y para eso hace falta saber
--   COMO SE LLAMAN las columnas. Referenciar una columna que quizas no existe
--   hace fallar la query entera, asi que primero se piden los nombres y despues
--   se escribe el test de identidad. Dos pasos, no uno.
--
--   BLOQUES
--     E1  las columnas de cada tabla, en una fila, con su tipo
--     E2  presencia de las columnas que el test de identidad necesita
--     E3  conteo de filas (no necesita nombres de columna)
-- ============================================================================
WITH col AS (
  SELECT table_name, column_name, data_type, ordinal_position
  FROM information_schema.columns
  WHERE table_schema = 'd_perm_aws'
    AND table_name IN ('ds_stk_ree_pp_cal_v2', 't_agg_comppree_rsk_v2')
),
lst AS (
  SELECT table_name,
         COUNT(*) AS n_col,
         array_join(array_agg(CONCAT(column_name, ' ', data_type)
                              ORDER BY ordinal_position), ' | ') AS lista
  FROM col
  GROUP BY table_name
),
esp AS (
  SELECT t.table_name, c.esperada,
         MAX(CASE WHEN col.column_name = c.esperada THEN 1 ELSE 0 END) AS hay
  FROM (SELECT DISTINCT table_name FROM col) t
  CROSS JOIN UNNEST(ARRAY['pd_raw', 'prob_modelo', 'prob_modelo_cal', 'puntuacion_cal',
                          'trf_tipo_ingreso_dep', 'tipo_ingreso_dep', 'trf_f_t',
                          'codmes', 'cod_mes', 'codmes_mrm', 'codmes_scr',
                          'key_value', 'cod_tip_doc', 'tip_doc', 'id_value',
                          'flg_clean', 'flg_calib']) AS c(esperada)
  LEFT JOIN col ON col.table_name = t.table_name
  GROUP BY t.table_name, c.esperada
),
tabs AS (
  SELECT DISTINCT table_name FROM col
),
pres AS (
  SELECT table_name, array_join(array_agg(esperada ORDER BY esperada), ' | ') AS lista
  FROM esp
  WHERE hay = 1
  GROUP BY table_name
),
aus AS (
  SELECT table_name, array_join(array_agg(esperada ORDER BY esperada), ' | ') AS lista
  FROM esp
  WHERE hay = 0
  GROUP BY table_name
),
n1 AS (SELECT COUNT(*) AS n FROM d_perm_aws.ds_stk_ree_pp_cal_v2),
n2 AS (SELECT COUNT(*) AS n FROM d_perm_aws.t_agg_comppree_rsk_v2)
SELECT CONCAT('E1 ', l.table_name) AS bloque,
       CAST(l.n_col AS VARCHAR) AS n,
       l.lista AS detalle
FROM lst l
UNION ALL
SELECT CONCAT('E2 presentes  ', t.table_name), '',
       COALESCE(p.lista, 'ninguna de las esperadas')
FROM tabs t
LEFT JOIN pres p ON p.table_name = t.table_name
UNION ALL
SELECT CONCAT('E2 ausentes   ', t.table_name), '',
       COALESCE(a.lista, 'ninguna falta')
FROM tabs t
LEFT JOIN aus a ON a.table_name = t.table_name
UNION ALL
SELECT 'E3 ds_stk_ree_pp_cal_v2 filas', CAST(n1.n AS VARCHAR), ''
FROM n1
UNION ALL
SELECT 'E3 t_agg_comppree_rsk_v2 filas', CAST(n2.n AS VARCHAR), ''
FROM n2
ORDER BY 1
