-- Asignacion de grupo de riesgo sobre puntuacion_cal - TC No Bancarizado
-- OPCION 1, LOS 10 APETITOS PEDIDOS. 10 grupos.
-- Umbrales 976 | 932 | 929 | 924 | 883 | 825 | 819 | 739 | 701.
-- Apetito por grupo: 1.80 | 4.70 | 5.60 | 7.80 | 8.80 | 12.80 | 16.10 | 18.80 | 25.10 | 33.50.
-- Medido 202401-202506:
--   SS.FF. sin BCP incluye IBK (249,565 reg): 8 de 10 apetitos en el IC95
--     Jeffreys, 17 cruces de 162 comparaciones mensuales (10.5%), minimo 104
--     por grupo y mes. Fuera quedan G3 (-16.5%) y G9 (+5.0%).
--   Solo IBK (59,083 reg): 3 de 10 apetitos y 46 cruces de 162 (28.4%), con
--     minimo 4 por grupo y mes. La monotonia del pooled se cumple en las dos.
--   OJO G3 (929-931), G4 (924-928) y G7 (819-824) son tramos de 3 a 6 puntos de
--     score: 1.3%, 2.2% y 1.5% de la poblacion. En IBK caen a 25, 42 y 4 casos
--     por mes, donde una RD mensual ya no separa senal de ruido.
-- puntuacion_cal es el score de PRODUCCION. inference.py lo calcula con round:
--   puntuacion_cal = round(1000 * (1 - prob_modelo_cal))
-- mientras el pipeline de calibracion usa floor. Los dos difieren en 1 punto en
-- la mitad de los registros y reasignan 1.6% de la poblacion, pero se midieron las
-- dos convenciones y NINGUN grupo cambia de veredicto sobre el apetito, asi que
-- estos umbrales sirven igual con round o con floor.
-- No hay bucket R: el ultimo grupo G10 absorbe la cola, puntuacion_cal 308 a 700.
SELECT
       codmes,
       id_hash,
       prob_modelo_cal,
       puntuacion_cal,
       CASE
         WHEN puntuacion_cal >= 976 THEN 'G1'
         WHEN puntuacion_cal >= 932 THEN 'G2'
         WHEN puntuacion_cal >= 929 THEN 'G3'
         WHEN puntuacion_cal >= 924 THEN 'G4'
         WHEN puntuacion_cal >= 883 THEN 'G5'
         WHEN puntuacion_cal >= 825 THEN 'G6'
         WHEN puntuacion_cal >= 819 THEN 'G7'
         WHEN puntuacion_cal >= 739 THEN 'G8'
         WHEN puntuacion_cal >= 701 THEN 'G9'
         ELSE 'G10'
       END AS grupo_riesgo
  FROM {tabla_score}
