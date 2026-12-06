-- Asignacion de grupo de riesgo sobre puntuacion_cal - TC No Bancarizado
-- OPCION 2, FUSIONANDO HASTA QUE NO CRUCE. 7 grupos.
-- Umbrales 976 | 932 | 883 | 819 | 739 | 701.
-- Apetito por grupo: 1.80 | 4.70 | 8.51 | 13.03 | 18.80 | 25.10 | 33.50.
-- Los 10 apetitos pedidos se cubren fusionando los apetitos 3-5 en G3 y 6-7 en
-- G4. El apetito de un grupo fusionado es el promedio ponderado por poblacion.
-- Medido 202401-202506:
--   SS.FF. sin BCP incluye IBK (249,565 reg): 6 de 7 apetitos en el IC95
--     Jeffreys, CERO cruces en 108 comparaciones mensuales, minimo 302 por
--     grupo y mes. El unico fuera es G6: pide 25.10 y la cartera da 23.895.
--   Solo IBK (59,083 reg): 1 de 7 apetitos y 14 cruces de 108, minimo 18 por
--     grupo y mes. La monotonia del pooled se cumple en las dos poblaciones.
-- puntuacion_cal es el score de PRODUCCION. inference.py lo calcula con round:
--   puntuacion_cal = round(1000 * (1 - prob_modelo_cal))
-- mientras el pipeline de calibracion usa floor. Los dos difieren en 1 punto en
-- la mitad de los registros y reasignan 1.0% de la poblacion, pero se midieron las
-- dos convenciones y NINGUN grupo cambia de veredicto sobre el apetito, asi que
-- estos umbrales sirven igual con round o con floor.
-- No hay bucket R: el ultimo grupo G7 absorbe la cola, puntuacion_cal 308 a 700.
SELECT
       codmes,
       id_hash,
       prob_modelo_cal,
       puntuacion_cal,
       CASE
         WHEN puntuacion_cal >= 976 THEN 'G1'
         WHEN puntuacion_cal >= 932 THEN 'G2'
         WHEN puntuacion_cal >= 883 THEN 'G3'
         WHEN puntuacion_cal >= 819 THEN 'G4'
         WHEN puntuacion_cal >= 739 THEN 'G5'
         WHEN puntuacion_cal >= 701 THEN 'G6'
         ELSE 'G7'
       END AS grupo_riesgo
  FROM {tabla_score}
