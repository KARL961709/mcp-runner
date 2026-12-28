-- d04 control: altas, malos y vacios por entidad, producto, periodo y flg_clean
SELECT flg_ibk, producto, flg_clean, periodo, MIN(codmes) AS desde, MAX(codmes) AS hasta, COUNT(*) AS altas, SUM(target_12m) AS malos,
       ROUND(100.0 * COUNT_IF(altitud IS NULL) / COUNT(*), 1) AS pct_sin_distrito,
       ROUND(100.0 * COUNT_IF(pd_raw IS NULL) / COUNT(*), 1) AS pct_sin_pd,
       ROUND(100.0 * COUNT_IF(nodo IS NULL) / COUNT(*), 1) AS pct_sin_nodo,
       ROUND(100.0 * COUNT_IF(tipo_ingreso IS NULL) / COUNT(*), 1) AS pct_sin_tipo_ingreso
FROM disc_model_owner.t_fen_arbol_altas
GROUP BY 1, 2, 3, 4
ORDER BY 1, 2, 3, 4
