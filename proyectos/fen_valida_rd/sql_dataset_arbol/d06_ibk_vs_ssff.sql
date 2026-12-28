-- d06 Interbank y resto del sistema: mora 12m y mora real / esperada por tramo de cada variable, clientes limpios
WITH a AS (
  SELECT *, CAST(target_12m AS double) AS y, AVG(CAST(target_12m AS double)) OVER (PARTITION BY flg_ibk, producto, codmes) AS esp
  FROM disc_model_owner.t_fen_arbol_altas
  WHERE flg_clean = 1
)
SELECT z.variable, z.tramo, COUNT_IF(flg_ibk = 1) AS altas_ibk, COUNT_IF(flg_ibk = 0) AS altas_ssff,
       ROUND(100 * SUM(IF(flg_ibk = 1 AND periodo = 'train', y, 0)) / NULLIF(SUM(IF(flg_ibk = 1 AND periodo = 'train', 1, 0)), 0), 2) AS mora_ibk_train, ROUND(SUM(IF(flg_ibk = 1 AND periodo = 'train', y, 0)) / NULLIF(SUM(IF(flg_ibk = 1 AND periodo = 'train', esp, 0)), 0), 3) AS vs_esperado_ibk_train,
       ROUND(100 * SUM(IF(flg_ibk = 1 AND periodo = 'yaku', y, 0)) / NULLIF(SUM(IF(flg_ibk = 1 AND periodo = 'yaku', 1, 0)), 0), 2) AS mora_ibk_yaku, ROUND(SUM(IF(flg_ibk = 1 AND periodo = 'yaku', y, 0)) / NULLIF(SUM(IF(flg_ibk = 1 AND periodo = 'yaku', esp, 0)), 0), 3) AS vs_esperado_ibk_yaku,
       ROUND(100 * SUM(IF(flg_ibk = 1 AND periodo = 'post', y, 0)) / NULLIF(SUM(IF(flg_ibk = 1 AND periodo = 'post', 1, 0)), 0), 2) AS mora_ibk_post, ROUND(SUM(IF(flg_ibk = 1 AND periodo = 'post', y, 0)) / NULLIF(SUM(IF(flg_ibk = 1 AND periodo = 'post', esp, 0)), 0), 3) AS vs_esperado_ibk_post,
       ROUND(100 * SUM(IF(flg_ibk = 0 AND periodo = 'train', y, 0)) / NULLIF(SUM(IF(flg_ibk = 0 AND periodo = 'train', 1, 0)), 0), 2) AS mora_ssff_train, ROUND(SUM(IF(flg_ibk = 0 AND periodo = 'train', y, 0)) / NULLIF(SUM(IF(flg_ibk = 0 AND periodo = 'train', esp, 0)), 0), 3) AS vs_esperado_ssff_train,
       ROUND(100 * SUM(IF(flg_ibk = 0 AND periodo = 'yaku', y, 0)) / NULLIF(SUM(IF(flg_ibk = 0 AND periodo = 'yaku', 1, 0)), 0), 2) AS mora_ssff_yaku, ROUND(SUM(IF(flg_ibk = 0 AND periodo = 'yaku', y, 0)) / NULLIF(SUM(IF(flg_ibk = 0 AND periodo = 'yaku', esp, 0)), 0), 3) AS vs_esperado_ssff_yaku,
       ROUND(100 * SUM(IF(flg_ibk = 0 AND periodo = 'post', y, 0)) / NULLIF(SUM(IF(flg_ibk = 0 AND periodo = 'post', 1, 0)), 0), 2) AS mora_ssff_post, ROUND(SUM(IF(flg_ibk = 0 AND periodo = 'post', y, 0)) / NULLIF(SUM(IF(flg_ibk = 0 AND periodo = 'post', esp, 0)), 0), 3) AS vs_esperado_ssff_post
FROM a CROSS JOIN UNNEST(
  ARRAY['1 R propuesta', '2 R actual', '3 viviendas graves antes %', '4 Ninos que lo golpearon %', '5 exposicion a lluvia', '6 susceptibilidad a sequia', '7 vertiente', '8 altitud m'],
  ARRAY[
    CAST(cmp_r_propuesta AS varchar),
    CAST(cmp_r_actual AS varchar),
    CASE WHEN graves_previo = 0 THEN 'a 0' WHEN graves_previo <= 0.5 THEN 'b 0 a 0.5' WHEN graves_previo <= 1 THEN 'c 0.5 a 1' WHEN graves_previo <= 2.5 THEN 'd 1 a 2.5' ELSE 'e mas de 2.5' END,
    CASE WHEN recurrencia_previa = 0 THEN 'a 0' WHEN recurrencia_previa <= 0.5 THEN 'b hasta 50' WHEN recurrencia_previa < 1 THEN 'c 51 a 99' ELSE 'd 100' END,
    CASE WHEN exposicion_lluvia <= 0.25 THEN 'a hasta 0.25' WHEN exposicion_lluvia <= 0.5 THEN 'b 0.26 a 0.50' WHEN exposicion_lluvia <= 0.75 THEN 'c 0.51 a 0.75' ELSE 'd mas de 0.75' END,
    CASE WHEN susceptibilidad_sequia <= 0.25 THEN 'a hasta 0.25' WHEN susceptibilidad_sequia <= 0.5 THEN 'b 0.26 a 0.50' WHEN susceptibilidad_sequia <= 0.75 THEN 'c 0.51 a 0.75' ELSE 'd mas de 0.75' END,
    IF(pacifico = 1, 'Pacifico', 'otra'),
    CASE WHEN altitud < 500 THEN 'a menos de 500' WHEN altitud < 2500 THEN 'b 500 a 2499' ELSE 'c 2500 a mas' END]
) AS z(variable, tramo)
WHERE altitud IS NOT NULL
GROUP BY 1, 2
ORDER BY 1, 2
