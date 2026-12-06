-- Asignacion de grupo de riesgo sobre score_pit - TC No Bancarizado
-- Opcion 2, fusionando hasta que no cruce. Umbrales 976 | 932 | 883 | 819 | 739 | 701.
-- 7 grupos. Los 10 apetitos pedidos se cubren fusionando 3-5 en G3 y 6-7 en G4,
-- con el apetito de cada grupo fusionado como promedio ponderado por poblacion.
-- Apetito por grupo: 1.80 | 4.70 | 8.51 | 13.03 | 18.80 | 25.10 | 33.50.
-- Medido sobre SS.FF. sin BCP incluye IBK, 249,565 registros, 202401-202506:
--   6 de 7 apetitos dentro del IC95 Jeffreys, cero cruces en 108 comparaciones
--   mensuales, minimo 302 por grupo y mes. El unico fuera es G6: pide 25.10 y
--   la cartera da 23.895 con el IC cerrando en 24.77.
-- Sobre IBK sola la misma escala da 1 de 7 apetitos y 14 cruces de 108, con
--   minimo 18 por grupo y mes. La monotonia pooled se cumple en las dos.
-- No hay bucket R: el ultimo grupo G7 absorbe toda la cola, score 308 a 700.
SELECT
       codmes,
       id_hash,
       pd_pit,
       score_pit,
       CASE
         WHEN score_pit >= 976 THEN 'G1'
         WHEN score_pit >= 932 THEN 'G2'
         WHEN score_pit >= 883 THEN 'G3'
         WHEN score_pit >= 819 THEN 'G4'
         WHEN score_pit >= 739 THEN 'G5'
         WHEN score_pit >= 701 THEN 'G6'
         ELSE 'G7'
       END AS grupo_riesgo
  FROM (
       SELECT
              codmes,
              id_hash,
              pd_pit,
              CAST(FLOOR(1000 * (1 - pd_pit)) AS INTEGER) AS score_pit
         FROM {tabla_pd_final}
       )
