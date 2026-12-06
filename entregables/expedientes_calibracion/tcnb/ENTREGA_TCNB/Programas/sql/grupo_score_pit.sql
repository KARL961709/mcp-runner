-- Asignacion de grupo de riesgo sobre score_pit - TC No Bancarizado
-- Candidata B (elegida). Umbrales 972 | 964 | 938 | 899 | 768.
-- Ajuste 202411-202504, OOT 202505-202506.
-- Restricciones: monotonia mensual G1..G5, gap R-G5 >= 3 pp, min 3% por grupo.
-- Evidencia: analisis/puntos_de_corte_final.py, Resultados/json/puntos_corte_final.json
SELECT
       codmes,
       id_hash,
       pd_pit,
       score_pit,
       CASE
         WHEN score_pit >= 972 THEN 'G1'
         WHEN score_pit >= 964 THEN 'G2'
         WHEN score_pit >= 938 THEN 'G3'
         WHEN score_pit >= 899 THEN 'G4'
         WHEN score_pit >= 768 THEN 'G5'
         ELSE 'R'
       END AS grupo_riesgo
  FROM (
       SELECT
              codmes,
              id_hash,
              pd_pit,
              CAST(FLOOR(1000 * (1 - pd_pit)) AS INTEGER) AS score_pit
         FROM {tabla_pd_final}
       )
