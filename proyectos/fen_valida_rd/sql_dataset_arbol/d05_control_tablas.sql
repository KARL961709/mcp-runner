-- d05 control: distritos, altas y malos de las tres tablas
SELECT 'x_distrito' AS tabla, COUNT(*) AS filas, COUNT(DISTINCT ubigeo) AS distritos, CAST(NULL AS bigint) AS altas, CAST(NULL AS bigint) AS malos FROM disc_model_owner.t_fen_arbol_ubigeo
UNION ALL
SELECT 'altas_limpias_con_distrito', COUNT(*), COUNT(DISTINCT ubigeo), COUNT(*), CAST(SUM(target_12m) AS bigint) FROM disc_model_owner.t_fen_arbol_altas WHERE flg_clean = 1 AND altitud IS NOT NULL
UNION ALL
SELECT 'distrito', COUNT(*), COUNT(DISTINCT ubigeo), CAST(SUM(altas) AS bigint), CAST(SUM(malos) AS bigint) FROM disc_model_owner.t_fen_arbol_distrito
UNION ALL
SELECT 'cuadre a01 ' || IF(flg_ibk = 1, 'ibk ', 'ssff ') || CASE WHEN codmes <= '202202' THEN 'a' WHEN codmes <= '202312' THEN 'b' ELSE 'c' END, COUNT(*), COUNT(DISTINCT ubigeo), COUNT(*), CAST(SUM(target_12m) AS bigint)
FROM disc_model_owner.t_fen_arbol_altas WHERE flg_clean = 1 GROUP BY 1
ORDER BY 1
