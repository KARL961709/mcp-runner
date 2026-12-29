# Mapa de secciones del documento

Qué secciones existen, cuáles lleva **toda** calibración (núcleo) y cuáles se encienden solo si el
expediente trae la pieza (módulo). Es el archivo que decide la forma del documento; el flujo y las
tres reglas están en `SKILL.md`, las preguntas en `references/preguntas.md`.

**El mapa propone. El calibrador confirma.** Nada de lo que sigue enciende o apaga un capítulo por
sí solo: cada encendido y cada apagado se pregunta con `AskUserQuestion` y se registra en
`decisiones_del_calibrador.md` (regla cero de `SKILL.md`).

## Las dos fuentes y cómo se citan

| Fuente | Qué aporta | Cómo se cita aquí |
|---|---|---|
| Contrato de contenido del documento de referencia (100 ítems, 99 páginas, PD TC Visión Cliente v1.0) | qué debe contener cada sección y en qué página vive | `ref · <id>` |
| Medición de perfil sobre **siete** calibraciones reales | qué piezas trae cada expediente, con su cita | `med · <eje\|pieza>` |

Las siete medidas: **REE** (Comportamental PP Reenganche), **TCNB** (TC No Bank), **EC VC**,
**PP VC**, **TC VC**, **OBN** (Origen Bank BN) y **CBN** (Comportamental BN). Las dos últimas viajan
en una sola medición y sirven de prueba de generalización: OBN es la única que **no** es Vasicek
—sin rho, sin lambda, sin LRA y sin PD TTC— (`med · forma`, `med · rho`, `med · ancla_lra`,
`med · carga_ciclo`).

Ningún «x de 7» de este archivo es un umbral. Son la prueba de que el módulo es módulo: una pieza
que aparece en las siete no separa nada y por eso es núcleo. Nada se enciende por alcanzar un
conteo.

## Regla de conflicto: gana la medición

Donde la clasificación del contrato de contenido y la medición de los siete perfiles no coinciden,
**gana la medición**, y el reparto se corrige.

> **POR QUÉ** · el contrato clasificó el capítulo 4 (variable macro) y el 9 (ventana sin objetivo
> maduro) como condicionales, y la medición los encuentra en las **siete**: apagarlos por la
> clasificación heredada borraría dos capítulos enteros, que es el mismo falso negativo que
> `SKILL.md` prohíbe en la detección.

| Reparto | Núcleo | Módulo |
|---|---|---|
| Contrato de contenido | 53 | 47 |
| **Medición (vigente)** | **61** | **39** |

Las ocho promociones, con su medición: capítulo **4** y **4.1, 4.2, 4.3, 4.5, 4.6** —las siete
llevan término de ciclo con variable macro, propia o heredada (`med · macro`: «una» en REE, TCNB,
EC VC, PP VC y TC VC; «por_celda y varias a la vez» en OBN y CBN)— y capítulo **9** y **9.1**, porque
la ventana con score y sin objetivo maduro existe en las siete y lo que cambia es el tratamiento
(`med · ventana_inmadura`; en OBN «la cohorte sin target maduro simplemente no entra»).

No hay ninguna degradación en sentido contrario: lo que el contrato marca obligatorio sigue siendo
núcleo, a veces con el título generalizado.

## Tabla del NÚCLEO · 61 secciones

Títulos **genéricos**: ningún título del núcleo nombra producto, nodo, familia ni número del caso.
Cuando el título genérico difiere del que lleva el documento de referencia, el título final se
propone y **se pregunta**.

> **POR QUÉ** · el documento de referencia titula «Alcance: Tarjeta de Crédito Visión Cliente dentro
> de la familia» (`ref · 1.2`) y «El término adicional de nivel en el nodo 3» (`ref · 8.3`): títulos
> que no sirven a ninguna otra calibración y que obligan a reescribir el índice en cada producto.

### Bloques previos a la numeración

| Id | Título genérico | Qué responde |
|---|---|---|
| PRE-1 | Control del documento | qué versión es, quién la hizo, sobre qué ventanas y poblaciones se fijó cada cosa, y si el documento puede cambiar la cadena |
| PRE-2 | Resumen ejecutivo | cuánto cierra la calibración y dónde no cierra |
| PRE-3 | Los N parámetros que se fijan sin que el dato ordene las alternativas | dónde el dato no decide y qué cuesta elegir distinto |
| PRE-4 | Cálculo de la PD publicada | cuál es la fórmula desplegada, cuántos términos tiene y dónde se fija cada uno |
| PRE-5 | Mapa de decisiones | cuántas decisiones hay, cuál es la alternativa de cada una y cuánto cuesta haberla descartado |

### Capítulos

| Nº | Título genérico | Qué responde |
|---|---|---|
| 1 | Introducción y alcance | — (capítulo) |
| 1.1 | Objetivo | qué cambia la calibración y qué deja intacto |
| 1.2 | Alcance: el producto dentro de su familia | qué entra y qué no entra al documento, y qué parte de la cadena se comparte con otros modelos |
| 1.3 | Uso de la PD calibrada y áreas usuarias | quién usa la PD, para qué, y en qué grano hay que cerrar |
| 1.4 | Segmentación: las N celdas de anclaje | por qué hace falta ese grano y no uno más grueso |
| 2 | Insumos y construcción de la base | — |
| 2.1 | Las N ventanas | por qué esos meses y no otros |
| 2.2 | Fuentes y linaje | de dónde sale cada fila y cada serie, y qué se puede rehacer sin depender de resultados intermedios |
| 2.3 | Universo y cascada de filtros | quién entra, quién sale y cuánto mueve cada exclusión el ancla |
| 2.4 | Granularidad, unicidad e incumplimiento | qué es una fila, qué es un malo y cómo se eligió la fila que sobrevivió |
| 2.5 | Foto de la PD cruda y de las poblaciones del ajuste | por qué hace falta tratar cada población por separado, antes de entrar al método |
| 3 | Marco metodológico | — |
| 3.1 | La forma funcional implementada | cuál es la ecuación y dónde se fija cada símbolo |
| 3.2 | El ancla del nivel y las ventanas de estimación | contra qué número se ancla, cómo se calcula ese número y por qué los parámetros no comparten ventana |
| 3.4 | Criterio de selección del calibrador | con qué regla exacta se eligió la curva, y qué parte de esa regla es convención |
| 3.5 | Desplazamiento de nivel y su orden de resolución | en qué orden se resolvieron los términos y qué consecuencia tiene ese orden sobre el calce |
| 3.6 | Métricas de calibración | cómo se mide el calce y con qué convención, de modo que ninguna cifra quede sin definición |
| 4 | Variable macro y factor de ciclo | — |
| 4.1 | Motivación y sustento de la selección | por qué esta variable y qué parte de ella defiende este documento |
| 4.2 | La variable, su origen y su transformación | cuál es exactamente la serie, de dónde sale y cómo se verifica que es esa |
| 4.3 | La variable y la transformación: qué sostiene a cada una | la transformación desplegada, ¿aguanta el contraste contra todas sus alternativas construibles, y cuánto mueve la PD elegir la mejor? |
| 4.5 | Centro de la variable | qué decide el centro y qué no decide |
| 4.6 | Del ajuste al factor: construcción y acotamiento | cómo se construye el factor y qué amplitud deja de recoger |
| 6 | Curva, nivel y margen | — |
| 6.1 | Los candidatos y la curva elegida | por qué esta curva y no otra, y cuánto depende esa elección de una convención |
| 6.2 | Forma de la curva, interpolación y límites | cómo se evalúa la curva, dónde se rompe y qué límites tiene la cadena |
| 6.3 | Anclaje del nivel por celda | qué valor toma el nivel de cada segmento, con qué residuo cierra y por qué ese grano |
| 6.4 | Margen de conservadurismo: \<calculado y aplicado \| calculado y no aplicado \| no calculado\> | ¿lleva margen la PD publicada, cuánto vale el margen calculado y por qué entra o no entra? |
| 7 | Validación del calce | — (el título se adapta a la población principal) |
| 7.3 | Niveles por población frente a la mora observada | cuál de las PD cierra contra la mora y cuánto dista la otra |
| 7.4 | Preservación del ordenamiento | ¿la calibración reordena o no, y a qué se debe cualquier cambio de Gini? |
| 7.5 | Trayectoria mensual del calce y bondad de ajuste | ¿cierra el calce mes a mes, en el grano en que se opera, y en todo el recorrido de la PD? |
| 9 | La ventana con score y sin objetivo maduro | — |
| 9.1 | Alcance de la ventana | sobre qué población publica la cadena sin poder medirse todavía, y qué se hace con ella |
| 10 | Seguimiento en producción | — |
| 10.1 | Métricas y periodicidad | qué se mira cada mes y contra qué valor de hoy |
| 10.2 | Estado mensual: el semáforo | en qué estado está cada mes y con qué regla exacta se decide |
| 10.4 | Indicadores complementarios | qué vigila cada indicador, con qué umbral o sin él, y qué sigue sin verse |
| 10.5 | Reglas de alerta | qué dispara una revisión y de dónde sale cada número que la dispara |
| 10.6 | Resultado sobre la ventana de ajuste | desde qué estado arranca el seguimiento |
| 11 | Sensibilidad | — (una subsección por decisión con palanca numérica; ver módulos) |
| 12 | Ejemplos trabajados | — |
| 12.1 | Un registro de la población principal | ¿puedo rehacer esta PD con una calculadora? |
| 12.3 | Lectura de las poblaciones y de la puntuación | qué distingue a un registro de otro y qué no |
| 13 | Limitaciones | — |
| 13.1 | Cómo se leen | qué es y qué no es una limitación en este documento |
| 13.2 | Cuadro de limitaciones | cuál es el perímetro completo de lo que la calibración no sostiene |
| 14 | Parámetros de la calibración | — |
| 14.1 | Cuadro de parámetros desplegados | cuáles son exactamente los números desplegados y cuándo aplica cada uno |
| 14.2 | Reproducción de los parámetros | ¿reproduce el documento, número por número, lo que la cadena despliega? |
| 14.3 | Dónde entra cada parámetro y qué columna lo recoge | con la tabla y este documento en la mano, cómo rehago una fila |
| 14.4 | Consultas que acompañan la entrega | con qué puede el validador comprobar cada afirmación por su cuenta |
| 15 | Glosario | qué quiere decir exactamente cada palabra cuando este documento la usa |
| 16 | Referencias | de dónde viene cada cosa que no se estimó aquí |
| A | Anexo A · Notación y fórmulas | qué significa cada símbolo y dónde está cada fórmula |
| B | Anexo B · Fuentes de datos y series | ¿puede otro equipo reconstruir el insumo desde cero? |

### Núcleo sin insumo: hueco declarado, nunca módulo apagado

Si una sección del núcleo no tiene con qué llenarse, **no se apaga**: se escribe lo que hay, se
declara el hueco y se pregunta qué hacer con él (medirlo, pedirlo o `L-XX`).

> **POR QUÉ** · el capítulo 10 no tiene insumo en 2 de las 7 —EC VC «NO hay seguimiento de
> producción definido: ninguna métrica con umbral, ninguna regla de disparo, ninguna periodicidad» y
> OBN «el paquete NO define métricas ni umbrales de producción» (`med · seguimiento`)—, y en PP VC
> solo hay semáforo retrospectivo del fit. Apagar el capítulo ocultaría justo la ausencia que
> Validación busca.

Lo mismo aplica a 14.2 cuando la evidencia no es reproducible: en OBN «no hay forma de reproducir
los números publicados» porque los dos `.sav` del CatBoost no viajan en el paquete
(`med · evidencia_reproducible`). Eso es una limitación del expediente, no una sección que sobra.

## Tabla de MÓDULOS · 39 secciones

Un módulo apagado **no se menciona**: no se escribe «no aplica», simplemente no está (`SKILL.md`,
P2). El conteo «x de 7» cuenta solo los `si` de la medición; los `parcial` se detallan abajo.

### A · Módulos con señal en `assets/senales_perfil.yaml`

| Módulo | Secciones | Pieza que lo enciende | Pregunta de perfil | Presente en (de 7) |
|---|---|---|---|---|
| Segunda capa por elegibilidad de modelamiento | 1.5, 8, 8.1, 8.2, 12.2 | `capa_dirty` | ¿El universo se parte en más de una capa (elegible / no elegible para modelamiento)? | **3 de 7** — PP VC, TC VC, OBN |
| Pendiente del ciclo estimada con panel de entidades | 5, 5.1–5.9 | `panel_de_entidades` | ¿La sensibilidad al ciclo se estima con un panel de entidades? | **3 de 7** — TCNB, PP VC, TC VC |
| Embudo de selección sobre catálogo de series | 4.4 | `embudo_macro` | ¿Se eligió la variable macro con un barrido sobre un catálogo de series? | **no medido como pieza** — ver dudas |
| Senda proyectada de la variable macro | 4.7, 11.6 | `macro_proyectada` | ¿El factor de ciclo consume meses proyectados? | **4 de 7** — TCNB, EC VC, PP VC, TC VC |
| Proyector de madurez | 9.2, 9.3, 9.4 | `proyector_de_madurez` | ¿Hay tramo con score publicado y objetivo aún inmaduro? | **6 de 7** — todas menos OBN |
| Término adicional de nivel por régimen | 8.3, 8.4 | `ajuste_por_regimen` | ¿Hay un ajuste de nivel que se activa a partir de cierta fecha o régimen? | **2 de 7** — EC VC, TC VC |
| Término adicional de nivel por segmento | 8.3, 8.4, 8.7 | `ajuste_por_segmento` | ¿Hay un término de nivel adicional para un segmento concreto? | **4 de 7** — TCNB, EC VC, PP VC, TC VC |
| Correlación de activos | 3.3, 11.1 | `correlacion_activos` | ¿La forma funcional lleva correlación de activos (Vasicek) o es afín? | **6 de 7** — todas menos OBN |
| Efecto de aplicar el margen | 11.7 | `margen_de_conservadurismo` | ¿Se calculó un margen de conservadurismo? ¿Se aplicó? | **3 de 7** — REE, PP VC, TC VC (calculado y no aplicado) |
| Correspondencia con la familia | C, D | `varios_submodelos`, `contraste_de_familia` | ¿La calibración cubre más de un producto o submodelo? / ¿Hay otros productos calibrados con los que contrastar? | **1 de 7** por submodelos (PP VC); **3 de 7** por familia — TC VC, EC VC, PP VC |

Matices medidos, por módulo:

- **`capa_dirty`** — además de los 3 `si`, hay 2 `parcial` que **se preguntan uno por uno**: REE tiene
  tres buckets de `flg_clean` pero el dirty son 59 filas (0.045% del master) y TCNB tiene tres
  buckets con 1,268,032 filas fuera de alcance (`med · capas`). Un dirty de 59 filas puede no
  sostener un capítulo de 8 secciones: eso lo decide el calibrador. EC VC y CBN son `no`: EC VC
  escribe `flg_clean` como constante 1 y en CBN el grep de `dirty|flg_clean|flag_clean` sobre todo
  el paquete da 0 coincidencias.
- **`capa_dirty` con carga de ciclo propia** → **8.5, 8.6**: solo si la segunda capa lleva su propia
  carga. Medido **1 de 7**: TC VC es la única con dos lambdas, clean 2.0 y dirty 1.0
  (`med · carga_ciclo`).
- **8.7 (doble conteo nivel ↔ sensibilidad)** → **1 de 7**, la misma TC VC, porque es la única donde
  coexisten el término adicional por nodo y régimen y una carga reducida sobre la misma población.
- **`panel_de_entidades`** — OBN es `parcial` y **cuenta como no**: la columna de entidad existe y hay
  un Top-4, pero «solo se usa como filtro de población», no como dimensión del fit. Es el falso
  positivo que la propia medición manda evitar.
- **`macro_proyectada`** — REE es `parcial` por una vía indirecta: la estimación usa solo inflación
  observada, pero la tabla fuente «carga también la senda proyectada» y la campaña corre con el
  factor congelado de 202609 (`med · proyeccion_macro`). OBN y CBN son `no` y lo son por diseño:
  «solo macro OBSERVADA con rezagos fijos … para garantizar disponibilidad al momento de ejecución».
- **`proyector_de_madurez`** — el único `no` es OBN: «la cohorte sin target maduro simplemente no
  entra». Por eso 9 y 9.1 son núcleo y 9.2–9.4 son módulo: la ventana existe siempre, el proyector no.
- **`margen_de_conservadurismo`** — 11.7 responde «qué pasaría con el calce si el margen se aplicara»
  y por tanto solo existe donde el margen está **calculado y no aplicado**. TCNB y CBN lo aplican
  (CBN: «MoC aditivo en probit … PASIVERO 0.0 / NATURAL 0.0 / JURÍDICA +0.0431»), y EC VC y OBN no lo
  tienen ni calculado. El cuadro del margen en **6.4 sigue siendo núcleo en las 7**: toda calibración
  declara si la PD publicada lo incorpora o no, y lo condicional es el título.
- **Familia (C, D)** — `contraste_de_familia` no se midió como pieza. Lo medido es `n_submodelos`: TC
  VC «comparte el pd_raw con los otros tres productos de la familia Visión Cliente», EC VC y PP VC
  están en la misma familia, y PP VC es la única con dos submodelos en un expediente. Si el modelo es
  único, el contrato manda sustituir C por una sección que declare que ningún parámetro se hereda.

### B · Módulos sin señal: se preguntan directos

Estos módulos no tienen pieza en `senales_perfil.yaml`. **No se detectan: se preguntan**, con la
evidencia del expediente a la vista, y la respuesta se registra como cualquier otra.

| Módulo | Secciones | Condición del contrato | Qué se pregunta | Presente en (de 7) |
|---|---|---|---|---|
| Carga de ciclo escalar | 7.1, 7.2, 11.3 | la cadena lleva una carga de ciclo | ¿la cadena tiene un parámetro escalar de carga del factor, o la carga es implícita? | **6 de 7** — todas menos OBN, donde «NO EXISTE lambda … la carga es implícita en el CatBoost del residuo» (`med · carga_ciclo`) |
| Pendiente del ciclo como decisión | 11.2 | existe la decisión de la pendiente | ¿la pendiente es un número con alternativas, o un modelo no paramétrico? | **6 de 7** — en OBN la sensibilidad «es un modelo de árboles no paramétrico» (`med · origen_pendiente`) |
| Nivel y stress del factor | 11.4, 11.5 | hay término de ciclo, con acotamiento para 11.5 | ¿el factor tiene recorrido y cap declarados, y cuáles? | **6 de 7** para el factor escalar; el valor del cap está medido en REE, EC VC, TC VC y CBN, y en TCNB y PP VC el cap se declara pero su valor no está en esta medición: **se pide** |
| Reconciliación de la serie histórica de mora | 2.6 | la serie que alimenta parámetros se puede construir por dos caminos independientes | ¿hay dos caminos para la serie de mora, y coinciden? | **no medido** — ningún eje de perfil lo cubre |
| Estado por el eje operativo | 10.3 | el eje con el que se opera la cartera difiere del grano en que se resuelve el nivel | ¿en qué grano se arman las campañas y coincide con el de anclaje? | **2 de 7** derivado de `med · n_celdas` — EC VC y TC VC anclan en tipo_ingreso × nodo y se operan por nodo; TCNB ancla en el propio nodo. Se confirma, no se da por medido |
| Ejemplo de la segunda población | 12.2 | existe una segunda población con nivel propio | ¿qué registro ilustra el caso con más términos? | **2 de 7** — PP VC (overlay dirty +0.07225977674877537) y TC VC (desplazamiento dirty 0.1840689848) (`med · ajuste_nivel`) |

> **POR QUÉ** se preguntan en vez de detectarse · `SKILL.md` ya fija que la detección propone y no
> decide, y que un falso negativo borra un capítulo entero. Donde además **no hay señal**, inventar
> una regla de detección sería inventar un criterio: se pregunta.

### C · Piezas que no encienden módulo: gobiernan contenido del núcleo

Aparecen en `senales_perfil.yaml` apuntando a secciones que la medición encuentra en las siete. No
apagan nada; deciden **qué dice** la sección, y su ausencia es un hueco declarado.

| Pieza | Sección del núcleo | Presente en (de 7) | Qué decide |
|---|---|---|---|
| `celdas_multiples` | 1.4, 6.3 | **7 de 7** | el número de celdas y la regla de asignación, nunca si la sección existe |
| `macro_propia` | 4.1–4.3, 4.5, 4.6 | **4 de 7** (REE, TCNB, OBN, CBN); TC VC parcial; EC VC y PP VC heredan | si el capítulo defiende una estimación propia o cita la fuente de la que se hereda |
| `benchmark_de_calibradores` | 6.1 | **6 de 7** — todas menos OBN | si 6.1 lleva cuadro de candidatos o solo la curva elegida con su regla |
| `banda_de_vasicek` | 3.6, 10.2 | **3 de 7** (REE, TC VC, CBN) | si el calce se juzga contra una banda de azar o solo contra cortes |
| `semaforo_seguimiento` | 10, 10.1–10.6 | **4 de 7** (REE, TCNB, TC VC, CBN) | qué cortes y qué acciones se documentan; la ausencia va como hueco, no apaga el capítulo |
| `evidencia_reproducible` | 14.2 | **3 de 7** `si`, 4 `parcial`, 0 `no` | qué parte de las cifras se puede volver a correr |
| `matriz_de_fuentes` | 2.2, B | **5 de 7** | si el linaje se cita o se reconstruye |
| `diccionario_de_datos` | 2.2, 15, B | **1 de 7** `si` (CBN), 4 `parcial`, 2 `no` | si las etiquetas del glosario tienen definición de origen |
| `ficha_tecnica` | — (no es sección del documento) | **0 de 7** completas; 3 `parcial`, 4 `no` | nada del documento: alimenta `assets/ficha_tecnica.yaml` |

## Estructura interna de todo capítulo y de todo anexo

Es **fija** y no se negocia: verificada en los 16 capítulos y los 4 anexos del documento de
referencia. La maquetación la impone `cacostat_formato_doc_metodologico`.

1. **Título.** Genérico, sin producto ni número del caso.
2. **Frase de propósito en cursiva**, inmediatamente debajo del título. Una sola, declarativa: dice
   qué establece el capítulo.
3. **Cuerpo**, con cuadros y figuras **numerados** y referidos en el texto por su número.
4. **Párrafo de cierre** que enuncia lo que quedó establecido, no lo que se va a hacer después.

Reglas que gobiernan el cuerpo:

| Regla | POR QUÉ, en una línea |
|---|---|
| Cada decisión vive en **una** caja `DECISIÓN D-XX`, en **una** sección; los demás capítulos la nombran por su código | las tres decisiones observadas por «sin sustento» son exactamente las tres que no estaban en caja D-XX; las 20 que sí estaban no recibieron ninguna (`SKILL.md`) |
| Toda afirmación nombra su `.py` o `.sql` con `archivo:línea` | el documento observado nombra 0 archivos `.sql` y 0 `.py`, y de ahí salen las cuatro discrepancias texto-entrega (`SKILL.md`) |
| Toda limitación va numerada `L-XX` con hecho medido, efecto y mitigación | una limitación sin cota es una observación que se escribe sola |
| Cuadros, figuras y ecuaciones numerados **sin saltos ni duplicados** | el Anexo A exige que toda ecuación numerada del cuerpo figure en su cuadro, y un salto deja un símbolo huérfano (`ref · A`) |
| Todo símbolo del cuerpo está en el cuadro de notación del Anexo A, con dónde se fija su valor | misma regla de consistencia del Anexo A |
| Toda sección con una afirmación sobre el insumo tiene un control en 14.4 que la sostiene | 14.4 mapea qué verifica cada control y **contra qué sección**, de modo que ninguna afirmación quede sin comprobación propia (`ref · 14.4`) |
| Ninguna consulta de control devuelve identificadores de cliente: solo conteos, tasas o magnitudes agregadas | lo exige el pie del primer cuadro de 14.4 (`ref · 14.4`) |
| Un módulo apagado no se menciona; la Ficha Técnica recoge el porqué cuando el criterio lo exige | escribir «no aplica» 40 veces convierte el documento en un formulario y delata el módulo que sí faltaba (`SKILL.md`, P2) |

## Orden de los bloques previos a la numeración

Van en este orden, antes del capítulo 1. Los cinco son núcleo.

| Orden | Bloque | Contenido mínimo |
|---|---|---|
| 1 | **Control del documento** | tabla de versiones (versión, fecha, elaborado por, descripción) + tabla de «Elemento fijado por este documento», con cada ventana, su rango de meses, su número de meses y su población, y qué PD se publican + párrafo de **Alcance del documento** que declara si describe la cadena tal como opera o si modifica parámetros desplegados |
| 2 | **Resumen ejecutivo** | cuánto cierra la calibración y dónde no cierra |
| 3 | **Los N parámetros que se fijan sin que el dato ordene las alternativas** | un cuadro con esos N parámetros y lo que cuesta elegir distinto; el documento de referencia tiene **tres** y el número se adapta al caso |
| 4 | **Cálculo de la PD publicada** | la fórmula desplegada, cuántos términos tiene y dónde se fija cada uno |
| 5 | **Mapa de decisiones** | una fila por decisión `D-XX` con su alternativa y el costo de haberla descartado |

Dos cosas que el contrato deja abiertas y **se preguntan** antes de maquetar:

- **La convención de identificadores.** Los cinco bloques no tienen número en el documento de
  referencia; `PRE-1…PRE-5` es la convención del contrato, no del documento. Alternativas reales:
  `0.1…0.5` o el nombre literal.
- **Portada e índice de contenido.** No son filas del índice del documento de referencia y por tanto
  **no tienen contrato de contenido**. Si el skill los genera, hacen falta dos ítems más: portada con
  sus campos de cabecera —desarrollador, versión y fecha, modelo, destinatario, fuentes,
  clasificación— e índice de contenido. Se pregunta si entran y con qué campos.

> **POR QUÉ** · el contrato midió que el índice tiene exactamente 5 filas sin número y que ninguna es
> «portada interior»; dar por hecho que la portada ya está descrita dejaría el documento sin los seis
> campos de cabecera.

## Extensión

Las 99 páginas del documento de referencia son un **dato, no una meta ni un techo**. La extensión
sale de los módulos encendidos: una calibración de una sola capa, sin panel y con macro heredada
ocupa bastante menos y está completa igual.

Inventario medido del documento de referencia, para calibrar expectativa y nunca para perseguirlo:

| Artefacto | Medido |
|---|---|
| Páginas | 99 |
| Secciones del índice | 100 = 5 bloques previos + 16 capítulos + 75 subsecciones + 4 anexos |
| Cuadros numerados | **60** (1 a 60, sin saltos ni duplicados) |
| Tablas en el índice | 63 = 60 numeradas + 3 sin número de Cuadro (2 en Control del documento, 1 en el bloque de los tres parámetros) |
| Figuras | 31 |
| Ecuaciones numeradas | 8 |
| Cajas `DECISIÓN D-01…D-20` | 20, una por decisión, cada una en su sección única |
| Cajas `DEFINICIÓN` | 3 |
| Cajas de nota o alcance | 10 |
| Limitaciones `L-01…L-31` | 31 |
| Referencias cruzadas de sección | 61 |

**Si hay que declarar un conteo, el número defendible es 60 cuadros numerados / 63 tablas / 31
figuras.** El contexto del proyecto dice 58 cuadros; la medición sobre el volcado da 60, con Cuadro 1
en la página 4 y Cuadro 60 en la 99.

> **POR QUÉ** · publicar 58 donde el documento tiene 60 es una cifra sin reproducción, y el documento
> observado ya recibió un error de cálculo de una métrica publicada por exactamente eso.

Dos prohibiciones simétricas (`SKILL.md`, «La extensión no es la meta»): **ni se recorta una sección
del núcleo para quedar corto, ni se rellena un módulo apagado para quedar largo.**

## Cuando la calibración necesita una sección que este mapa no tiene

Pasa, y está medido: OBN no es Vasicek, no tiene rho, ni lambda, ni LRA, ni PD TTC, y su calibrador
es un `CatBoostRegressor` sobre el residuo. Con el mapa tal cual, su capítulo 11 queda **vacío** —las
siete subsecciones de sensibilidad dependen de rho, de la pendiente, de la carga, del recorrido del
factor, del cap, de la senda o del margen— y 3.2 pide un ancla de largo plazo que no existe: el nivel
se ancla «a la RD observada de los 10 meses MÁS RECIENTES disponibles».

Procedimiento, en este orden:

1. **Comprobar primero que no es una sección existente con otro nombre.** 3.2 generalizada («el ancla
   del nivel») cubre el ancla de ventana reciente de OBN sin sección nueva.
2. **Redactar el contrato de la sección nueva antes de escribirla**, con las mismas cuatro columnas
   que usa este mapa: número propuesto, título genérico, qué responde en una línea, y qué cuadros y
   figuras lleva. Sin contrato no se escribe.
3. **Numerarla al final de su capítulo**, nunca intercalada, para no correr la numeración de las
   secciones que ya están citadas en el texto y en los controles.
4. **Preguntar con `AskUserQuestion`**: si va, con qué título y con qué contrato. Se propone; no se
   añade por cuenta propia.
5. **Registrar la respuesta** en `decisiones_del_calibrador.md`, y si la sección existe porque el
   expediente trae algo que el perfil no nombra, **decirlo en las dudas de la entrega**.
6. **Si la pieza que la enciende no está en `assets/senales_perfil.yaml`, reportarlo** junto con la
   entrega. Ese archivo no se edita durante la redacción de un documento: una señal nueva cambia el
   perfil de todas las calibraciones y eso se decide fuera del caso.

Lo que **nunca** se hace: dejar el capítulo vacío sin decirlo, rellenarlo con una subsección que no
responde nada, o escribir que el Manual pide algo que el Manual no pide. Un capítulo con un hueco
declarado es defendible; con un hueco tapado, no.

Secciones nuevas que la medición ya anticipa, para que no se improvisen caso por caso —**ninguna
está aprobada; las cuatro se proponen y se preguntan**:

| Caso medido | Lo que el mapa no cubre |
|---|---|
| Calibrador no paramétrico (OBN: CatBoost sobre el residuo) | cómo se defiende la sensibilidad cuando no hay parámetro escalar, y qué significa la reproducibilidad cuando los parámetros viven en un binario que no viaja |
| Ancla en ventana reciente en vez de largo plazo (OBN) | 3.2 lo cubre generalizada; lo que falta es el contraste contra el ancla de ciclo que el resto sí tiene |
| Población del sistema financiero en vez del libro propio (OBN: IBK es ~1% de los desembolsos) | ninguna sección pregunta sobre qué libro se calibra |
| Tabla desplegada que extrapola fuera del perímetro de estimación (CBN: `flg_extrapolado=1`, PD «utilizable para monitoreo/pre-aprobación pero NUNCA para provisiones») | ninguna sección declara el alcance de uso por marca de extrapolación |
