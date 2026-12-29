## x_: variables conocidas antes del alta
| Columna | Que mide | Cambia en mar-2024 | Fuente |
|---|---|---|---|
| `x_pct_graves` | Viviendas destruidas e inhabitables entre viviendas ocupadas, %, el mayor de los eventos ya ocurridos | si | INDECI y SINPAD; Censos 2017 y 2025 |
| `x_pct_afectadas` | Viviendas afectadas entre viviendas ocupadas, %, tope 100 | si | INDECI y SINPAD; Censos 2017 y 2025 |
| `x_ninos_golpeado` | Proporcion de Ninos ya ocurridos que danaron el distrito (1983, 1998, 2017; se suma 2023-24) | si | DesInventar, INDECI, SINPAD |
| `x_golpeado_ultimos` | Dano en 2017; desde mar-2024, promedio de 2017 y 2023-24 | si | INDECI y SINPAD |
| `x_lluvia_anomala` | Exceso de lluvia promedio en los Ninos ya ocurridos, en desviaciones | si | Lluvia por distrito; 67 distritos con mediana de su provincia |
| `x_sequia_frecuencia` | Proporcion de periodos jul-jun con sequia registrada (2003 a jun-2019; desde mar-2024, a jun-2023) | si | INDECI y SINPAD |
| `x_sequia_cultivo` | Cultivo destruido entre superficie agricola, %, el mayor periodo de los mismos rangos | si | INDECI y SINPAD; MIDAGRI 2024 |
| `x_defensas_km` | Kilometros de defensa riberena inventariados | si | ANA |
| `x_flg_lluvia` | 1 si algun Nino ya ocurrido dano el distrito | si | DesInventar, INDECI, SINPAD |
| `x_flg_graves` | 1 si tuvo viviendas destruidas o inhabitables en un evento ya ocurrido | si | INDECI y SINPAD |
| `x_flg_sequia` | 1 si tuvo sequia registrada en los periodos ya cerrados | si | INDECI y SINPAD |
| `x_flg_sequia_cultivo` | 1 si la sequia destruyo cultivo en esos periodos | si | INDECI y SINPAD |
| `x_flg_sequia_tras_nino` | 1 si tuvo sequia en jul-2017 a jun-2018, despues de El Nino 2017 | no | INDECI y SINPAD |
| `x_altitud` | Altitud de los centros poblados, m | no | Relieve y rios |
| `x_pendiente` | Pendiente media en los centros poblados | no | Relieve y rios |
| `x_desnivel` | Desnivel del distrito, m | no | Relieve y rios |
| `x_dist_mar_km` | Distancia al mar, km | no | Relieve y rios |
| `x_dist_rio_km` | Distancia mediana de los centros poblados al rio, km | no | Relieve y rios |
| `x_pct_ccpp_rio_500m` | Proporcion de centros poblados a 500 m o menos de un rio | no | Relieve y rios |
| `x_pct_ccpp_rio_1km` | Proporcion de centros poblados a 1 km o menos de un rio | no | Relieve y rios |
| `x_area_aguas_arriba` | Area de cuenca aguas arriba, en logaritmo | no | Relieve y rios |
| `x_pacifico` | 1 si el distrito esta en la vertiente del Pacifico | no | ANA |
| `x_viviendas` | Viviendas ocupadas | no | Censo 2017 |
| `x_pea` | Personas ocupadas | no | Censo 2017; 31 distritos con su dato del Censo 2025 |
| `x_empleo_agro` | Empleo en agricultura y pesca, % de los ocupados | no | Censo 2017; 31 distritos con su dato del Censo 2025 |
| `x_empleo_comercio` | Empleo en comercio, % de los ocupados | no | Censo 2017; 31 distritos con su dato del Censo 2025 |
| `x_empleo_construccion` | Empleo en construccion, % de los ocupados | no | Censo 2017; 31 distritos con su dato del Censo 2025 |
| `x_empleo_servicios` | Empleo en servicios, % de los ocupados | no | Censo 2017; 31 distritos con su dato del Censo 2025 |
| `x_viv_pared_noble` | Viviendas con paredes de material noble, % | no | Censo 2017; 17 distritos nuevos con el dato de su distrito de origen |
| `x_viv_piso_tierra` | Viviendas con piso de tierra, % | no | Censo 2017; 17 distritos nuevos con el dato de su distrito de origen |
| `x_viv_agua_red` | Viviendas con agua de red en la vivienda, % | no | Censo 2017; 17 distritos nuevos con el dato de su distrito de origen |
| `x_viv_desague_red` | Viviendas con desague a la red publica, % | no | Censo 2017; 17 distritos nuevos con el dato de su distrito de origen |
| `x_viv_luz` | Viviendas con alumbrado electrico, % | no | Censo 2017; 17 distritos nuevos con el dato de su distrito de origen |

## x2_: publicadas despues de parte de las altas (segunda prueba)
| Columna | Que mide | Cambia en mar-2024 | Fuente |
|---|---|---|---|
| `x2_exposicion_lluvia` | Exposicion a inundacion y movimiento en masa, 0 a 1 | no | CENEPRED 2026 |
| `x2_susceptibilidad_sequia` | Susceptibilidad a sequia, 0 a 1 | no | CENEPRED 2026 |
| `x2_inundacion_2023` | Poblacion en zonas de inundacion alta o muy alta, 0 a 1 | no | CENEPRED 2023 |
| `x2_masa_2023` | Poblacion en zonas de movimiento en masa alto o muy alto, 0 a 1 | no | CENEPRED 2023 |
| `x2_ccpp_alto_2026` | Centros poblados con susceptibilidad alta o muy alta, 0 a 1 | no | CENEPRED 2026 |
| `x2_poblacion_alta_2026` | Poblacion con susceptibilidad alta o muy alta, 0 a 1 | no | CENEPRED 2026 |
| `x2_puntos_criticos` | Puntos criticos de rio identificados entre 2016 y 2022 | no | ANA |
| `x2_viviendas_punto_critico` | Viviendas expuestas en esos puntos criticos | no | ANA |
| `x2_empleo_agro` | Empleo en agricultura, % de los ocupados | no | Censo 2025 |
| `x2_empleo_pesca` | Empleo en pesca, % de los ocupados | no | Censo 2025 |
| `x2_empleo_mineria` | Empleo en mineria, % de los ocupados | no | Censo Economico 2022 y Censo 2025 |
| `x2_empleo_manufactura` | Empleo en manufactura, % de los ocupados | no | Censo 2025 |
| `x2_empleo_comercio` | Empleo en comercio, % de los ocupados | no | Censo 2025 |
| `x2_empleo_construccion` | Empleo en construccion, % de los ocupados | no | Censo 2025 |
| `x2_empleo_servicios` | Empleo en servicios, % de los ocupados | no | Censo 2025 |

## cmp_: nivel R para comparar
| Columna | Que mide | Cambia en mar-2024 | Fuente |
|---|---|---|---|
| `cmp_r_propuesta` | Nivel R propuesto; antes de mar-2024, calculado sin el dano de 2023-24 | si | Score directo |
| `cmp_r_actual` | Nivel R actual, ya incluye 2023-24 | no | Score directo |

## sd_: score directo y sus partes
| Columna | Que mide | Cambia en mar-2024 | Fuente |
|---|---|---|---|
| `sd_lluvia_severidad` | Lluvia, severidad: viviendas graves, 0 a 1 | si | Score directo |
| `sd_lluvia_recurrencia` | Lluvia, recurrencia: Ninos que lo danaron, 0 a 1 | si | Score directo |
| `sd_lluvia_fragilidad` | Lluvia, fragilidad: dano en los Ninos mas recientes, 0 a 1 | si | Score directo |
| `sd_lluvia_exposicion` | Lluvia, exposicion, 0 a 1 | no | CENEPRED 2026 |
| `sd_lluvia_puntaje` | Lluvia, suma de las cuatro partes | si | Score directo |
| `sd_lluvia_nivel_por_puntaje` | Lluvia, nivel antes de minimos y topes | si | Score directo |
| `sd_lluvia_flg_tope` | 1 si quedo en R3 por no tener dano suficiente | si | Score directo |
| `sd_lluvia_r` | Lluvia, nivel R | si | Score directo |
| `sd_sequia_severidad` | Sequia, severidad: cultivo destruido, 0 a 1 | si | Score directo |
| `sd_sequia_recurrencia` | Sequia, recurrencia: periodos con sequia, 0 a 1 | si | Score directo |
| `sd_sequia_fragilidad` | Sequia, fragilidad: sequia despues de El Nino, 0 a 1 | si | Score directo |
| `sd_sequia_exposicion` | Sequia, susceptibilidad, 0 a 1 | no | CENEPRED 2026 |
| `sd_sequia_puntaje` | Sequia, suma de las cuatro partes | si | Score directo |
| `sd_sequia_r` | Sequia, nivel R | si | Score directo |
| `sd_sequia_periodos` | Periodos jul-jun con sequia registrada | si | INDECI y SINPAD |
| `sd_sequia_pct_cultivo` | Cultivo destruido entre superficie agricola, % | si | INDECI y SINPAD; MIDAGRI 2024 |
| `sd_flg_manda_lluvia` | 1 si el R final sale de lluvia; si empatan, tambien sequia vale 1 | si | Score directo |
| `sd_flg_manda_sequia` | 1 si el R final sale de sequia; si empatan, tambien lluvia vale 1 | si | Score directo |
| `sd_graves_2017` | Viviendas graves en El Nino 2017, % | no | INDECI y SINPAD |
| `sd_afectadas_2017` | Viviendas afectadas en El Nino 2017, %, sin tope | no | INDECI y SINPAD |
| `sd_graves_2023` | Viviendas graves en El Nino 2023-24, % | no | INDECI y SINPAD |
| `sd_afectadas_2023` | Viviendas afectadas en El Nino 2023-24, %, sin tope | no | INDECI y SINPAD |
| `sd_flg_nino_1983` | 1 si El Nino 1983 dano el distrito | no | DesInventar |
| `sd_flg_nino_1998` | 1 si El Nino 1998 dano el distrito | no | DesInventar |
| `sd_flg_nino_2017` | 1 si El Nino 2017 dano el distrito | no | INDECI y SINPAD |
| `sd_flg_nino_2023` | 1 si El Nino 2023-24 dano el distrito | no | INDECI y SINPAD |
| `sd_flg_sequia_2017` | 1 si tuvo sequia de jul-2017 a jun-2018 | no | INDECI y SINPAD |
| `sd_flg_sequia_2023` | 1 si tuvo sequia de jul-2023 a jun-2024 | no | INDECI y SINPAD |
| `sd_flg_sequia_2024` | 1 si tuvo sequia de jul-2024 a jun-2025 | no | INDECI y SINPAD |
| `sd_viviendas_ocupadas` | Viviendas ocupadas, divisor de lluvia | no | Censo 2025 |
| `sd_ha_agricola` | Superficie agricola, hectareas, divisor de sequia | no | MIDAGRI 2024 |
| `sd_vivo_r` | R vivo al 27-dic-2026 | no | SINPAD y COEN |
| `sd_vivo_r_lluvia` | R vivo de lluvia | no | SINPAD y COEN |
| `sd_vivo_r_sequia` | R vivo de sequia | no | SINPAD y COEN |
| `sd_vivo_pct_graves` | Viviendas graves desde oct-2026, % | no | SINPAD y COEN |
| `sd_vivo_pct_afectadas` | Viviendas afectadas desde oct-2026, % | no | SINPAD y COEN |

## si_: score indirecto y sus partes
| Columna | Que mide | Cambia en mar-2024 | Fuente |
|---|---|---|---|
| `si_aporte_agro` | Aporte de agro a la variacion del distrito, puntos (empleo x -3.7 %) | no | APOYO dic-2026 y Censo 2025 |
| `si_aporte_pesca` | Aporte de pesca a la variacion del distrito, puntos (empleo x -37.5 %) | no | APOYO dic-2026 y Censo 2025 |
| `si_aporte_mineria` | Aporte de mineria a la variacion del distrito, puntos (empleo x -1.0 %) | no | APOYO dic-2026 y Censo 2025 |
| `si_aporte_manufactura` | Aporte de manufactura a la variacion del distrito, puntos (empleo x -2.7 %) | no | APOYO dic-2026 y Censo 2025 |
| `si_aporte_comercio` | Aporte de comercio a la variacion del distrito, puntos (empleo x +6.2 %) | no | APOYO dic-2026 y Censo 2025 |
| `si_aporte_construccion` | Aporte de construccion a la variacion del distrito, puntos (empleo x +8.6 %) | no | APOYO dic-2026 y Censo 2025 |
| `si_aporte_servicios` | Aporte de servicios a la variacion del distrito, puntos (empleo x +3.7 %) | no | APOYO dic-2026 y Censo 2025 |
| `si_variacion_propuesta` | Variacion de la economia del distrito, 3T26-2T27 contra 2T25-1T26, % | no | APOYO dic-2026 y Censo 2025 |
| `si_variacion_actual` | La misma variacion en el score actual, % | no | Score indirecto actual |
| `si_flg_cae` | 1 si la economia del distrito cae | no | APOYO dic-2026 y Censo 2025 |
| `si_estres_propuesta` | Score indirecto propuesto, 0 a 100 | no | APOYO dic-2026 y Censo 2025 |
| `si_estres_actual` | Score indirecto actual, 0 a 100 | no | Score indirecto actual |
| `si_ocupados` | Personas ocupadas | no | Censo 2025 |

## ib_: recuperacion IBK+ y sus partes
| Columna | Que mide | Cambia en mar-2024 | Fuente |
|---|---|---|---|
| `ib_flg_serie_propia` | 1 si su departamento tiene serie propia (Callao usa la de Lima) | no | Indice IBK+; departamentos sin serie, nacional; Callao, Lima |
| `ib_ritmo_antes_yaku` | Ritmo de crecimiento ago-2022 a ene-2023, % | no | Indice IBK+; departamentos sin serie, nacional; Callao, Lima |
| `ib_ritmo_minimo_yaku` | Trimestre mas bajo del ritmo en Yaku, % | no | Indice IBK+; departamentos sin serie, nacional; Callao, Lima |
| `ib_meses_recuperacion` | Meses que tardo en volver a su ritmo previo | no | Indice IBK+; departamentos sin serie, nacional; Callao, Lima |
| `ib_ritmo_abr_set_2026` | Ritmo abr a set-2026, % | no | Indice IBK+; departamentos sin serie, nacional; Callao, Lima |
| `ib_ritmo_reciente` | Ritmo nov-2026 a ene-2027, con enero proyectado, % | no | Indice IBK+; departamentos sin serie, nacional; Callao, Lima |
| `ib_rapidez` | Rapidez: 8 entre los meses que tardo, tope 1 | no | Indice IBK+; departamentos sin serie, nacional; Callao, Lima |
| `ib_conserva` | Parte del ritmo que conserva, 0 a 1 | no | Indice IBK+; departamentos sin serie, nacional; Callao, Lima |
| `ib_ratio` | Ratio IBK+ propuesto: rapidez por conserva | no | Indice IBK+; departamentos sin serie, nacional; Callao, Lima |
| `ib_meses_bajando` | Meses que lleva bajando el ritmo | no | Indice IBK+; departamentos sin serie, nacional; Callao, Lima |
| `ib_meses_por_recuperar` | Meses que faltarian para recuperarse | no | Indice IBK+; departamentos sin serie, nacional; Callao, Lima |
| `ib_ratio_actual` | Ratio de recuperacion actual | no | IBK+ actual |

## es_: estres conjunto
| Columna | Que mide | Cambia en mar-2024 | Fuente |
|---|---|---|---|
| `es_estres_propuesta` | Estres conjunto con el R propuesto, 0 a 100 | no | Mitad directo y mitad indirecto, menos hasta 70 % por IBK+ |
| `es_estres_vivo` | Estres conjunto con el R vivo, 0 a 100 | no | Mitad directo y mitad indirecto, menos hasta 70 % por IBK+ |
| `es_estres_actual` | Estres conjunto actual, 0 a 100 | no | Mitad directo y mitad indirecto, menos hasta 70 % por IBK+ |
