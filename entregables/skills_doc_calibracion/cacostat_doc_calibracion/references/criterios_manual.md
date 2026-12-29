# Criterios del Manual: qué fija y qué deja abierto

Fuente: **Manual de Desarrollo de Calibración de PD V1.0** (jul. 2026, Carlos Ñaupari Lavalle, 22
páginas). Las páginas que se citan aquí son las impresas del PDF.

Este archivo se usa de dos maneras, y conviene no mezclarlas:

- **Lo que el Manual fija** se aplica y se cita con su identificador y su página. No se pregunta.
- **Lo que el Manual no fija** se pregunta con `AskUserQuestion` y se exige el origen de la
  respuesta. Está prohibido escribir «según el Manual» un valor que el Manual no da. La lista
  cerrada de esos huecos está en [Lo que el Manual no fija](#lo-que-el-manual-no-fija).

El catálogo cierra en 16. Verificado sobre el volcado completo: `grep /C-1[6-9]/` da 2 apariciones
—el enunciado del catálogo y el propio recuadro C-16— y `grep /C-2\d/` da 0.

---

## El reparto: catálogo y Ficha Técnica (§5.4, pág. 17)

La §5.4 «Decisiones metodológicas: catálogo y trazabilidad» reparte el trabajo en una frase, y es
la frase que gobierna todo este archivo:

> «El manual fija el criterio general, transversal a todos los productos; cada proyecto documenta
> el valor adoptado para cada criterio —y la evidencia que lo sustenta— en su Ficha Técnica
> (Sección 1), referenciada por el mismo identificador C-XX», de modo que «el catálogo dice qué
> decidir y con qué criterio, y la Ficha Técnica qué se decidió en el producto; cada divergencia
> respecto de la baseline queda trazable y defendible».

Cada decisión se fija en un recuadro con el patrón **hecho + alternativa descartada + criterio**,
numerado C-01 a C-16. El catálogo se enumera a sí mismo como «segmentación, nivel de la LRA,
calibrador y su benchmark, shift, estimación de rho, variable macro y ft, lambda, preservación del
ranking, jueces de significancia y umbrales».

La Ficha Técnica es entregable del desarrollo junto con el Acta de conformidad (§1.6, pág. 5) y la
produce la actividad 4, Calibración (§1.4, pág. 5). Aparece 3 veces en todo el Manual.

**Las 16 filas se llenan en `assets/ficha_tecnica.yaml`**, que trae el contrato de campos —valor
adoptado, evidencia, divergencia, motivo, efecto en la PD, sección— y las reglas de llenado. Este
archivo no lo repite: dice qué exige cada criterio y cómo se acredita en el documento.

### Por qué esta sección manda sobre las demás

Sobre el documento de referencia de 99 páginas, con `grep`: **`C-01`…`C-16` → 0 apariciones;
«ficha» → 0; «Manual de Desarrollo» → 0.** Esa única ausencia generó **7 de las 9 observaciones**.
Cada observación tenía ya su criterio en el catálogo, y ninguna lo nombraba:

| Observación recibida | Criterio que la cubría |
|---|---|
| La mediana de la LRA, sin sustento | `C-06` |
| La cascada macro, sin trazar | `C-12` |
| La banda de significancia | `C-15` |
| El dominio de la carga del ciclo | `C-13` |
| La forma canónica de la ecuación PIT | `C-13` |
| El Gini, mal calculado y sin fórmula | `C-14` / §6.1 |
| La caída del ordenamiento, no descartada | `C-02` |

Las otras dos salen de las otras dos causas raíz del SKILL: decisiones fuera de caja `D-XX` y
afirmaciones sin artefacto.

---

## Tabla maestra C-01…C-16

| id | Título | Qué exige | Qué acredita el documento |
|---|---|---|---|
| `C-01` | Calibración general vs. por driver de negocio | Un driver segmenta sólo si discrimina riesgo **y** es material a la vez; si no, general | Cuadro de drivers postulados × discrimina × es material × se adopta, y la frase de cierre general/segmentada |
| `C-02` | Descalibración (nivel) vs. deterioro (discriminación) | Dos rutas excluyentes: el nivel se recalibra, el ordenamiento no | Cuál de los dos problemas tiene el modelo y por qué el otro queda descartado, con EC y Gini lado a lado |
| `C-03` | La calibración no es la respuesta por defecto | Ninguna desviación gatilla calibración sin diagnóstico de causa raíz previo | El gatillo sustentado y los seis controles de §3.6 con cifra, más la conclusión explícita |
| `C-04` | Liberación de filtros futuros | Se liberan los filtros futuros para medir la RD como producción; qué filtro, con la tabla de caída y acuerdo con negocio | La tabla de caída de filtros, la clasificación futuro/no futuro y el volumen y la RD antes y después |
| `C-05` | Plataforma baseline obligatoria (TTC → PIT) | Toda calibración implementa la cadena; cada pieza con alternativa se elige por benchmark | Los cinco eslabones en orden, con el parámetro de cada uno y de dónde salió |
| `C-06` | Mediana (no media) para la LRA | La LRA es la mediana de las RD mensuales de la ventana, no la media | Mediana vs. media sobre la misma ventana, y la divergencia declarada frente al estándar ECB |
| `C-07` | Exclusiones temporales asimétricas | Los no representativos salen de toda la estimación; los de estrés salen sólo de la LRA y se retienen en el macro | Cuadro episodio × ventana × clase × excluido de la LRA × excluido del macro |
| `C-08` | Selección del calibrador (Platt vs. Beta) | Se prueban los dos y se adopta por dominancia en las cuatro métricas, dentro y fuera de muestra | El benchmark 2 × 4 completo, la regla de decisión aplicada y el conteo de métricas ganadas |
| `C-09` | Shift condicional al gap | El shift se aplica por segmento y sólo si el gap supera el piso de ruido de su estimación | Por segmento: gap, piso de ruido, veredicto, delta con su signo y PD tras el shift |
| `C-10` | ρ se estima, no se elige; floor condicional | ρ por método de momentos; el floor de Basilea de la clase sólo si el estimado queda debajo | T, media y varianza muestral, ρ estimado, floor y cuál se implementó |
| `C-11` | ft es la salida ajustada, no la variable cruda | ft es el probit de la RD sobre la macro, centrado en media 0 y capeado a P5/P95 | β0, β1 y su signo, la serie de ft, media ≈ 0 y los meses recortados por el cap |
| `C-12` | Variable macro por cascada F1–F8 y estabilidad por régimen | Cascada completa con F8 como gate duro; la elegida es la #1 robusta por régimen y reproducible | El embudo con el conteo por paso, el signo esperado a priori y el desempate entre sobrevivientes |
| `C-13` | Valor de λ: estimado por MLE y decidido por producto | λ por MLE binomial, implementado en (0, 1]; λ = 1 es la opción conservadora | λ del MLE, λ implementado y, si difieren, el diagnóstico de contaminación |
| `C-14` | Invarianza del ranking bajo la transformación | El Gini de la PD calibrada ≥ el de la PD raw, pooled y por segmento, no mes a mes | Los dos Gini con la fórmula escrita, el veredicto «≥» y el modo de cálculo declarado |
| `C-15` | Juez único de significancia: la banda de Vasicek | Un único juez para toda cartera: banda P5–P95 con ρ por método de momentos | PD, RD, P5, P95 y veredicto dentro/fuera por periodo, y el semáforo cruzado del Cuadro 5 |
| `C-16` | Umbrales del EC: prudenciales, asimétricos y provisionales | Cortes asimétricos, más estrictos con la subestimación, por sustento empírico, y provisionales | Los cortes con su origen, la asimetría medida y la declaración de provisionalidad |

A esto se suma la **monotonicidad de §6.3**, que el Manual exige sin darle identificador: ver
[Monotonicidad](#monotonicidad-63-la-garantía-sin-identificador).

---

## Lo que el Manual no fija

Es la sección que decide si el documento aguanta una pregunta de Validación. En los cinco puntos de
abajo el Manual nombra el concepto y **no da el número**. Ninguno se escribe sin preguntarlo, y
ninguna respuesta se acepta sin su origen.

**Por qué:** las 7 observaciones del caso de referencia no vinieron de cifras mal calculadas, sino
de cifras sin procedencia declarada; una cifra atribuida al Manual que el Manual no da es la misma
observación, agravada.

| Hueco | Ausencia probada sobre el volcado | Qué se pregunta | Qué origen se exige a la respuesta |
|---|---|---|---|
| Cortes del error de calibración (`C-16`) | `grep` de porcentajes sobre las 1 109 líneas: 1 solo hit, y es el «5 % por cola» de la banda. El Cuadro 5 nombra las tres bandas sin cortes | Qué cortes se adoptan y de dónde salen: sustento empírico del propio producto, o el documento de referencia del que se heredan | El cálculo sobre la serie del producto con su ventana, o el apartado y cuadro del documento del que se toman. En los dos casos, la provisionalidad de `C-16` declarada en el documento |
| Piso de ruido del gap para el shift (`C-09`) | El Manual dice dos veces «el umbral se define por producto» y lo llama «el piso de ruido de su estimación», sin valor ni fórmula | Cómo se calcula ese piso: error estándar de qué —¿de la LRA, de la PD?—, sobre qué n, y con qué magnitud resultante | La fórmula escrita y el `archivo:línea` que la implementa. Sin eso el veredicto aplica/no aplica no es auditable, y el veredicto es lo que `C-09` acredita |
| Floor de ρ por clase de exposición (`C-10`) | «el floor de Basilea correspondiente a la clase de exposición», sin valor numérico ni tabla de clases; `grep /0[,.]\d{2,}/` confirma que no hay cifras de floor | Cuál es la clase de exposición de la cartera, qué floor le corresponde y de qué norma sale | **Recomendación primero:** que el calibrador declare clase + floor + fuente normativa, en vez de que el skill cargue los valores IRB conocidos, porque eso sería atribuir al Manual algo que no dice. La respuesta va con el artículo o párrafo de la norma |
| Mínimo de meses de historia (§7, pág. 20) | «suficientes periodos para observar varios ciclos económicos (fases de subida y de bajada)», sin número de meses ni de ciclos | Cuántos meses de RD hay, qué fases de ciclo cubren y si el ajuste PIT queda identificado sobre eso | No hay gate numérico que citar. Se exige que el documento declare los meses y las fases, y que el veredicto PIT/TTC se justifique sobre esa declaración, no sobre un umbral inventado |
| Cláusula ECB invocada en `C-06` | El Manual invoca «su cláusula de correcciones metodológicas para superar sesgos» sin número de párrafo ni sección; la bibliografía sólo trae «[2] European Central Bank (2024). ECB Guide to Internal Models» (pág. 21) | Si la cita se deja tal cual la trae el Manual, o si se ubica el párrafo exacto en la guía ECB | El apartado y párrafo verificados en la guía, o la cita literal del Manual con su página. **Nunca un número de párrafo reconstruido**: si Validación lo pide y no está, se dice que el Manual no lo da |

Dos huecos más, de procedimiento y no de cifra, que también se preguntan:

- **Una decisión metodológica número 17.** El Manual cierra en C-16 y no da regla de numeración ni
  lugar para una decisión que el catálogo no cubra —por ejemplo el tratamiento de un segmento sin
  masa, o un ajuste de nivel no previsto—. `assets/ficha_tecnica.yaml` propone el bloque
  `decisiones_del_producto`, numerado `P-01`, `P-02`…, separado del catálogo; se propone y se
  pregunta, no se da por adoptado.
- **La monotonicidad de §6.3, sin identificador.** Se propone tratarla como obligación documental
  equivalente a un `C-XX`, porque es criterio de aceptación de la Sección 6, y se pregunta si entra
  a la ficha como garantía adicional o queda sólo en el capítulo. Mismo caso, en menor grado, con
  los seis controles de §3.6, que sí cuelgan de `C-03`.

### Lo que el Manual no pide

Ausencias probadas sobre el volcado completo: `grep /[Aa]nexo/` = 0, `/sensibilidad/` = 0,
`/MoC|margen de conservadurismo/` = 0, `/backtest/` = 0, `/p-valor|p-value/` = 0.

Consecuencia operativa: si el expediente trae análisis de sensibilidad, margen de conservadurismo,
backtest, p-valores o anexos, **su exigencia no viene de este Manual**. No se justifican con una
cita del Manual; se justifican con el expediente, con el documento de referencia del producto o con
la observación de Validación que los pidió. El documento de referencia de 99 páginas tiene 4
anexos, y este Manual ninguno.

---

## Los 16, uno por uno

Cada bloque dice qué exige el criterio, qué tiene que escribir el documento, con qué cifra se mide
y qué pasa si se diverge. **El valor adoptado y su evidencia no van aquí: van a la fila `C-XX` de
`assets/ficha_tecnica.yaml`**, y el documento la nombra en el apartado donde la resuelve.

### `C-01` · Calibración general vs. por driver de negocio

- **Qué exige.** Un driver postulado por negocio se adopta para segmentar sólo si cumple las dos
  condiciones a la vez: discrimina riesgo y es material. En caso contrario, calibración general, y
  la decisión se registra en el Acta de conformidad.
- **Qué escribir.** Por cada driver postulado, la analítica que responde las dos preguntas
  textuales del Manual, «¿discrimina riesgo? y ¿es material?», más una frase de cierre que declare
  si la calibración es general o segmentada, con constancia de que quedó en el Acta. El cuadro que
  no puede faltar: drivers postulados × veredicto.
- **Cómo se mide.** Discriminación: RD y Gini por celda del driver. Materialidad: volumen y masa
  por celda. La alternativa descartada va con cifra: la sobre-segmentación, es decir el n por celda
  que quedaría al segmentar por cada driver sin evidencia.
- **Si se diverge.** No segmentar es cumplimiento, no omisión: el criterio mismo dice «en caso
  contrario, calibración general». Segmentar sin las dos condiciones sí es divergencia.

*Recuadro `C-01`, pág. 5; contexto §1.5; Acta de conformidad §1.6.*

### `C-02` · Descalibración (nivel) vs. deterioro (discriminación)

- **Qué exige.** Separar dos rutas excluyentes: la descalibración es problema de **nivel** y se
  corrige recalibrando; el deterioro es caída del Gini, problema de **ordenamiento**, y no se
  recalibra: activa la evaluación de redesarrollo.
- **Qué escribir.** Una afirmación explícita de cuál de los dos problemas tiene el modelo y por qué
  el otro queda descartado, apoyada en la definición operativa: «Desvío material entre PD y RD
  (problema de nivel), cuando no se explica por ruido estadístico» (Def. 2.6). Sin esa frase, el
  documento no acredita que la calibración sea la respuesta.
- **Cómo se mide.** Dos cifras lado a lado en el mismo cuadro: el desvío de nivel —EC del periodo y
  posición de la RD respecto de la banda de Vasicek, §6.2— y la estabilidad de la discriminación
  —Gini del periodo contra el de desarrollo o monitoreo, sin caída significativa—. La calibración
  queda justificada sólo si el primero es material y el segundo está estable.
- **Si se diverge.** Si el Gini sí cayó de forma significativa, el Manual no admite recalibrar:
  «corresponde evaluar reconstrucción o redesarrollo». No se documenta como excepción: se cierra la
  ruta de calibración.

**Por qué importa:** «la caída del ordenamiento, no descartada» fue una de las 7 observaciones.

*Recuadro `C-02`, pág. 7; Definiciones 2.6 y 2.7; §3.5; principio P3, pág. 7.*

### `C-03` · La calibración no es la respuesta por defecto ante una desviación

- **Qué exige.** Ninguna desviación gatilla calibración por sí sola: «toda recomendación de
  recalibración exige un diagnóstico de causa raíz previo que descarte deterioro y causa
  estructural». Formaliza P1 («La calibración no es una acción automática») y P2 («Una alerta
  aislada no es evidencia suficiente»).
- **Qué escribir.** El gatillo identificado y sustentado, y al cierre del diagnóstico la frase que
  exige el punto 6 de §3.6: «El análisis concluye explícitamente que la recalibración es la acción
  más adecuada». Esa frase es la que no puede faltar.
- **Cómo se mide.** Los seis controles mínimos de §3.6, cada uno con su cifra: (1) materialidad y
  significancia —el EC supera el umbral **y** la RD cae fuera de la banda—; (2) persistencia del
  desvío en los últimos periodos, no un pico aislado; (3) discriminación estable; (4) estabilidad
  poblacional; (5) ausencia de causa estructural —regulatoria, de originación o de negocio—;
  (6) conclusión sustentada.
- **Si se diverge.** Cada control tiene su desvío nombrado: si falla (3), redesarrollo; si falla (4)
  o (5), causa estructural; si la alerta no es sostenida o es ruido low-default, «corresponde
  observación», no recalibración. Recalibrar ante cualquier semáforo en rojo es la alternativa
  descartada.

*Recuadro `C-03`, pág. 8; principios rectores §3.1, pág. 7; requisitos de evidencia §3.6, pág. 9.*

### `C-04` · Liberación de filtros futuros en calibración

- **Qué exige.** En calibración se liberan los filtros futuros —el Manual los nombra uno a uno:
  malo en origen, insuficiente, indeterminado— «para reflejar el portafolio real y medir la RD como
  producción; qué filtro liberar se sustenta en la tabla de caída de filtros y se acuerda con
  negocio». Filtro futuro (Def. 4.1): exclusión de modelamiento que usa información posterior al
  mes de observación para decidir si un cliente entra en la muestra.
- **Qué escribir.** La tabla de caída de filtros —«qué clientes quedan fuera por cada filtro y por
  qué»—, la clasificación de cada filtro en futuro / no futuro, y la frase sobre los no futuros:
  «Los filtros no futuros (exclusiones estructurales) se mantienen o se revisan conjuntamente con
  el negocio». Más la justificación de fondo: el modelamiento busca una muestra limpia, la
  calibración necesita reflejar el portafolio real y medir la RD como la mide producción.
- **Cómo se mide.** Volumen y composición del target antes y después de la liberación, filtro por
  filtro. Las cifras que acreditan: volumen recuperado por filtro liberado y RD resultante frente a
  la RD de la población filtrada.
- **Si se diverge.** Calibrar sobre la misma población filtrada del modelamiento es la alternativa
  descartada. Si un filtro futuro no se libera, el sustento obligado es la tabla de caída más el
  acuerdo con negocio cerrado en el Acta de conformidad.

Clasificar filtros no es de este skill: el veredicto de honestidad del insumo lo produce
`cacostat_insumos_cal`, y aquí se describe lo que ese expediente ya resolvió, con su cita.

*Recuadro `C-04`, pág. 10; Def. 4.1 y ejemplos, pág. 10; §4.4; §4.5.*

### `C-05` · Plataforma baseline obligatoria (cadena TTC → PIT)

- **Qué exige.** «Toda calibración implementa la cadena baseline; cada pieza que admita
  alternativas se elige por benchmark (5.2.2) y cada divergencia se documenta (5.4).» La cadena, en
  el orden de la Figura 2: PD raw (sólo ordena) → calibrador (forma la curva TTC) → shift (nivel a
  la LRA) → Vasicek (ρ, λ, ft: ciclo) → PD PIT.
- **Qué escribir.** Los cinco eslabones en ese orden y, por cada uno, si se aplicó, con qué
  parámetro y de dónde salió el valor. Más las dos frases marco de §5: «Las fórmulas y decisiones
  son transversales; los parámetros se re-estiman sobre los datos de cada producto —no se
  hardcodean—» y la estructura en dos capas, TTC para anclar al largo plazo y PIT para respirar con
  el ciclo, con la Sección 6 como tercera capa de validación y monitoreo.
- **Cómo se mide.** El mismo caso trazado de punta a punta con cifras: PD raw → PD TTC calibrada →
  PD TTC tras shift → PD PIT, exhibiendo cada parámetro intermedio (A/B o c/a/b; delta; ρ; λ; ft) y
  comprobando que el encadenamiento reproduce la PD final publicada.
- **Si se diverge.** La divergencia no está prohibida, está condicionada: se elige por benchmark y
  se documenta. Una metodología ad-hoc por modelo, sin referencia común, es la alternativa
  descartada.

La prohibición de hardcodear aparece **una sola vez** en todo el Manual (`grep /hardcod/` = 1 hit),
así que es fácil pasarla por alto: cada parámetro va con su método y su ventana de estimación.

*Recuadro `C-05`, pág. 11; Figura 2, pág. 10; §5 intro, pág. 10; §5.4, pág. 17.*

### `C-06` · Mediana (no media) para la LRA

- **Qué exige.** La LRA se calcula como la **mediana** de las RD mensuales sobre la ventana
  histórica, no la media; «por segmento si las LRA difieren materialmente; excluyendo periodos no
  representativos» (Def. 5.1).
- **Qué escribir.** Que usa mediana y por qué —«aun tras excluir episodios extremos quedan outliers
  residuales»— y, sobre todo, la divergencia frente al estándar externo, de frente y con la frase
  del Manual: la mediana es «una desviación conservadora respecto del average con que la ECB define
  el cálculo de la LRA, admisible bajo su cláusula de correcciones metodológicas para superar
  sesgos».
- **Cómo se mide.** La LRA calculada de las dos maneras sobre la misma ventana —mediana vs. media
  aritmética, que es la alternativa descartada— para que la cifra muestre cuál es la conservadora; y
  la LRA por segmento cuando se segmenta, con la evidencia de que las LRA difieren materialmente.
- **Si se diverge.** Este criterio **es el patrón de divergencia del Manual** y conviene replicarlo
  tal cual: nombrar el estándar externo (ECB, referencia [2], pág. 21), nombrar la desviación
  (mediana en vez de average) y nombrar la cláusula que la admite. El Manual no da el número de
  párrafo de esa cláusula: ver [Lo que el Manual no fija](#lo-que-el-manual-no-fija).

**Por qué importa:** «la mediana, sin sustento» fue la primera de las 7 observaciones, y el sustento
estaba escrito en el propio Manual.

*Recuadro `C-06`, pág. 11; §5.2.1; referencia [2] ECB 2024, pág. 21.*

### `C-07` · Exclusiones temporales asimétricas

- **Qué exige.** Exclusión **asimétrica** de periodos atípicos, con dos clases y dos destinos: «los
  no representativos del ciclo se excluyen de toda la estimación (LRA y modelo macro); los
  episodios de estrés cíclico extremo se excluyen sólo de la LRA —para no sesgar el nivel de largo
  plazo— pero se retienen en el modelo macro, que los necesita como señal de ciclo».
- **Qué escribir.** «Los episodios concretos y sus ventanas se documentan por producto.» El cuadro
  que no puede faltar: episodio × ventana (mes inicio–mes fin) × clase (no representativo / estrés
  cíclico extremo) × excluido de la LRA (sí/no) × excluido del modelo macro (sí/no), con el motivo
  de cada clasificación.
- **Cómo se mide.** La LRA con y sin cada episodio —cuánto movería el nivel de largo plazo
  retenerlo— y el modelo macro estimado con y sin los episodios de estrés. La cifra que acredita la
  asimetría es que **el mismo episodio aparece excluido en una estimación y retenido en la otra**.
- **Si se diverge.** Usar toda la historia sin depurar es la alternativa descartada. Excluir un
  episodio de estrés también del macro, o retener un periodo no representativo en la LRA, es
  divergencia.

Se articula con `C-13`: los episodios atípicos retenidos en la ventana del MLE son los que pueden
contaminar λ.

*Recuadro `C-07`, pág. 11.*

### `C-08` · Selección del calibrador (Platt vs. Beta)

- **Qué exige.** Probar los **dos** calibradores paramétricos y adoptar el de mejor desempeño «por
  dominancia —mejor o igual en todas las métricas— de calibración y generalización, evaluadas
  dentro y fuera de muestra (OOT)»; ante desempeño comparable, el más simple (Platt). Platt:
  logit(p) = A·logit(s) + B (ec. 1). Beta (Kull 2017, referencia [5]): logit(p) = c + a·ln(s) −
  b·ln(1−s) (ec. 2). Los dos se estiman por MLE, por segmento.
- **Qué escribir.** El cuadro de benchmark con las cuatro métricas del Cuadro 3 para los dos
  candidatos —ECE, peor quintil, ECE OOT y Brier OOT—, la regla de decisión aplicada, y las dos
  frases de encuadre: «Platt es el caso restringido a = b de Beta» y «Ambos son paramétricos y
  proyectables, requisito de la transformación PIT, que necesita un mapeo TTC suave y extrapolable
  a los periodos de proyección».
- **Cómo se mide.** Tabla 2 calibradores × 4 métricas con el conteo de en cuántas gana cada uno;
  dominancia es ganar o empatar en las cuatro. El ECE se mide como lo define el Cuadro 3: se agrupan
  las operaciones por nivel de PD predicha en quintiles y se promedia el desvío PD–RD, ponderando
  por el tamaño de cada grupo. Si nadie domina, el criterio pasa a ser cualitativo: parsimonia y
  auditabilidad.
- **Si se diverge.** Fijar el calibrador por defecto, o elegir por una sola métrica, es la
  alternativa descartada. Adoptar Beta con desempeño comparable obliga a sustentar por qué no primó
  la parsimonia.

*Recuadro `C-08`, pág. 12; §5.2.2 y Cuadro 3, pág. 12; referencia [5] Kull et al. 2017.*

### `C-09` · Shift condicional al gap

- **Qué exige.** El probit shift PD_nueva = Φ(Φ⁻¹(PD) + delta) (ec. 3) se aplica por segmento y
  **sólo si el gap es material**: «solo si el gap (= PDcal − LRA) es material, es decir, supera el
  piso de ruido de su estimación (el umbral se define por producto)». En otro caso, sin shift.
- **Qué escribir.** Por segmento: el gap, el piso de ruido con el que se compara, el veredicto
  aplica/no aplica y el delta adoptado con su signo. Más las dos reglas explícitas del Manual: la
  de signo —«gap negativo (PD por debajo de la LRA) → delta positivo (sube)»— y la de destino —«El
  destino es la LRA, no la RD reciente»—. Y que el shift ajusta nivel sin romper el ranking ni
  salir de [0,1], que es para lo que se suma en escala probit.
- **Cómo se mide.** Cuadro por segmento con PDcal, LRA, gap, umbral, veredicto, delta y PD tras el
  shift. **La cifra que acredita el criterio es gap vs. umbral, no el valor de delta.**
- **Si se diverge.** Aplicar el shift siempre es la alternativa descartada, y la no aplicación es
  resultado previsto, no omisión. El valor del umbral es decisión por producto y el Manual lo dice
  dos veces; no da ni el valor ni la fórmula del piso de ruido: ver
  [Lo que el Manual no fija](#lo-que-el-manual-no-fija).

*Recuadro `C-09`, pág. 13; §5.2.3, pág. 12.*

### `C-10` · ρ se estima (no se elige); floor condicional

- **Qué exige.** ρ se estima por método de momentos leyendo el vaivén mensual de las RD, en tres
  pasos: media y varianza muestral de las RD mensuales (ec. 5); la varianza que predice Vasicek,
  s² = Φ₂(a, a; ρ) − x̄² con a = Φ⁻¹(x̄) (ec. 6); y despejar ρ por búsqueda de raíz, con la
  linealización ρ ≈ s²/φ(a)² para ρ pequeño (ec. 7). «Se aplica el floor de Basilea correspondiente
  a la clase de exposición solo si el estimado cae por debajo.»
- **Qué escribir.** El ρ estimado con sus insumos (T meses, x̄, s²), el floor de la clase de
  exposición, la comparación estimado vs. floor y cuál se implementó. Más la lectura de nivel que
  exige el Manual: ρ «es más bajo cuando el default responde sobre todo a la situación individual
  del deudor, y más alto cuando pesa más un factor común», y la dirección «más vaivén (s² mayor) →
  mayor ρ».
- **Cómo se mide.** Cuatro cifras en una línea —T, x̄, s², ρ estimado— más ρ estimado vs. floor.
  **Control de consistencia interna:** el mismo ρ debe reaparecer en la banda de Vasicek de §6.2,
  donde «se estima por método de momentos, igual que en la capa PIT». Si la capa PIT y el juez de
  significancia no comparten ρ, el documento se contradice a sí mismo.
- **Si se diverge.** Fijar ρ a un valor de política o al floor por defecto es la alternativa
  descartada. El floor es el único caso en que el Manual admite no usar el estimado, y sólo si el
  estimado queda por debajo, lo que obliga a **mostrar el estimado aunque no se use**. El Manual no
  da el valor del floor ni la tabla de clases: ver
  [Lo que el Manual no fija](#lo-que-el-manual-no-fija).

*Recuadro `C-10`, pág. 14; §5.3.2, págs. 13-14; consistencia con §6.2, pág. 18.*

### `C-11` · ft es la salida ajustada (centrada y capeada), no la variable cruda

- **Qué exige.** «ft no es la variable macro cruda: es la salida ajustada de un modelo macro. Se
  ajusta un probit de la RD sobre la variable macro X, y ft es su valor ajustado, centrado (media 0)
  y capeado a P5/P95 (anti-extrapolación)»: Φ⁻¹(RD_t) = β0 + β1·X_t ⇒ ft = β0 + β1·X_t centrado y
  capeado (ec. 8).
- **Qué escribir.** β0, β1 y su signo, la serie de ft, y las dos frases que justifican cada
  tratamiento: el centrado «para que el factor de ciclo no introduzca sesgo de nivel y el promedio
  de largo plazo de la PIT reproduzca la TTC», y el capeo P5/P95 como anti-extrapolación. Más la
  convención de lectura: ft > 0 adverso, ft = 0 neutro, ft < 0 favorable.
- **Cómo se mide.** Dos controles con cifra: media de ft ≈ 0 sobre la ventana de estimación, que
  acredita el centrado; y los valores P5 y P95 con el número de meses recortados por el cap, que
  acredita el capeo. Más la prueba de cordura de la cadena —con ft > 0 la PD sube y con ft < 0
  baja— y la propiedad del modelo de un factor: «el promedio de largo plazo de la PD PIT reproduce
  la PD TTC: el ancla es el promedio del ciclo, no el mes neutro».
- **Si se diverge.** Inyectar la variable macro cruda a Vasicek es la alternativa descartada. El
  Manual no prevé variante alguna aquí; cualquier otro tratamiento de ft es divergencia.

*Recuadro `C-11`, pág. 15; ec. 8 y glosa, págs. 14-15; pruebas de cordura §5.3.1, pág. 13.*

### `C-12` · Variable macro por cascada F1–F8 y estabilidad por régimen

- **Qué exige.** «Cascada F1–F8 con gate duro de estabilidad por régimen (F8); la variable elegida
  es la #1 robusta por régimen, reproducible y no manual.» El detalle de los ocho filtros y del
  lugar del juicio de mecanismo está en [El embudo macro F1–F8](#el-embudo-macro-f1f8).
- **Qué escribir.** El embudo con el conteo de candidatas que entra y sobrevive a cada paso; el
  signo esperado fijado a priori desde la teoría; el paso final sobre las sobrevivientes; y la nota
  de estacionariedad: «la que importa es la de los residuos de la relación macro–RD (la valida F5);
  un test sobre el nivel de la variable macro por sí solo no es concluyente y se usa solo como
  diagnóstico».
- **Cómo se mide.** Tabla candidatas × F1…F8 con veredicto por celda y supervivientes por paso. Para
  la elegida, su ajuste en los periodos recientes y por fase del ciclo —subida, bajada, reciente—,
  que es lo que F8 exige probar. Las candidatas parten de «un amplio conjunto de transformaciones
  candidatas (rezagos, diferencias y medias móviles de indicadores como inflación, actividad,
  empleo o tasas)».
- **Si se diverge.** Elegir por correlación simple, o quedarse con el nivel del índice, es la
  alternativa descartada. Si ningún indicador sobrevive, la salida está prevista: la calibración se
  queda en TTC y esa decisión se documenta.

**Por qué importa:** «la cascada macro, sin trazar» fue una de las 7 observaciones. No basta decir
que ningún filtro rechazó la variable: hay que decir cuáles se corrieron, con las filas «no
aplicado» y su razón.

*Recuadro `C-12`, pág. 16; §5.3.3 y Figura 3, pág. 15; Cuadro 4, pág. 16; salida TTC §5.3, pág. 13.*

### `C-13` · Valor de λ: estimado por MLE y decidido por producto

- **Qué exige.** «lambda se estima por MLE binomial y su valor implementado se fija por producto en
  (0, 1], con criterio (diagnóstico de contaminación; lambda = 1 full PIT como opción
  conservadora)». Semántica fijada por el Manual: «lambda = 0 es mute (la PD ignora el ciclo: TTC
  puro); lambda = 1 es volumen pleno (full PIT). Por eso lambda no es una probabilidad, sino una
  intensidad».
- **Qué escribir.** El λ del MLE, el λ implementado y, si difieren, el diagnóstico de contaminación
  y el camino adoptado, con las opciones que el Manual nombra: «re-estimarlo excluyendo esos
  episodios, o fijar lambda = 1 (full PIT) como opción canónica y conservadora. La elección se
  documenta».
- **Cómo se mide.** El λ estimado con y sin los episodios atípicos de la ventana —esa diferencia es
  la cifra que prueba la contaminación—, la verificación de que el implementado está en (0, 1], y el
  efecto del λ implementado sobre la PD PIT vía el término de ciclo √ρ·λ·ft.
- **Si se diverge.** Implementar el λ irrestricto a ciegas, o fijar λ por política sin estimarlo, es
  la alternativa descartada. La divergencia admitida tiene nombre y techo: λ = 1 full PIT es la
  opción conservadora explícitamente autorizada; cualquier otro apartamiento del MLE exige el
  diagnóstico previo.

**Por qué importa:** `C-13` cubría **dos** de las 7 observaciones —el dominio de la carga del ciclo y
la forma canónica de la ecuación—. Si λ cae fuera de (0, 1], se dice en el mismo renglón en que se
publica, y la ecuación desplegada va al lado de la canónica del Manual, término por término.

*Recuadro `C-13`, pág. 17; §5.3.4, págs. 16-17.*

### `C-14` · Invarianza del ranking bajo la transformación

- **Qué exige.** «La transformación preserva el ranking (Vasicek monótona) y no degrada la
  discriminación.» La verificación concreta: «el Gini = 2 · AUC − 1 de la PD calibrada debe ser ≥ el
  de la PD raw, calculado pooled (y por segmento), no mes a mes».
- **Qué escribir.** El Gini de la PD raw y el de la PD calibrada con el veredicto «≥» y —esta es la
  frase que no puede faltar— cómo se calculó: «pooled (y por segmento), no mes a mes». **El modo de
  cálculo es parte del criterio: un Gini mes a mes no acredita `C-14`.** Con su fundamento: la
  transformación PIT es estrictamente monótona en la PD TTC, de modo que preserva el orden de los
  deudores, y con un factor de ciclo bien temporizado puede incluso mejorarla.
- **Cómo se mide.** Dos Gini pooled —raw vs. calibrada— y su diferencia, más el desglose por
  segmento. Una mejora del Gini también es resultado esperado y admisible: el control es de
  no-degradación, no de igualdad exacta. La fórmula va escrita en el documento, no sólo en el
  código, y la cifra se recalcula con ella antes de publicar.
- **Si se diverge.** «Si el Gini cae, no es problema de calibración → ruta de deterioro (Sección
  3).» No se documenta como excepción: se cierra la ruta, coherente con `C-02` y P3. Aceptar una
  calibración que degrade el Gini a cambio de nivel es la alternativa descartada.

**Por qué importa:** el Gini fue la observación con error de cálculo en el documento de referencia,
y la §6.1 es el apartado que lo cubría.

*Recuadro `C-14`, pág. 17 (cruza a la 18); §6.1, pág. 17.*

### `C-15` · Juez único de significancia: la banda de Vasicek

- **Qué exige.** «Un único juez para toda cartera —la banda de Vasicek P5–P95 con rho por método de
  momentos—, evaluado sobre la serie que se diagnostica; el EC fija el color base y la banda lo
  atenúa si la RD cae dentro. El rojo exige desvío grande y significativo.» Borde:
  DR(α) = Φ((Φ⁻¹(PD) + √ρ·Φ⁻¹(α))/√(1−ρ)) (ec. 10), aplicada de forma bilateral, 5 % por cola, como
  criterio prudencial.
- **Qué escribir.** Periodo a periodo: PD, RD, los bordes P5 y P95 y el veredicto dentro/fuera. La
  regla de lectura —«Si la RD cae dentro de la banda, el desvío es compatible con la variabilidad
  del ciclo y no es significativo; si cae fuera, lo es»—. El semáforo cruzado: el EC fija el color
  base y, si el desvío no es significativo, el color se atenúa un nivel, con lógica conservadora
  «Y». Y el Cuadro 5 completo con sus seis celdas: Calibrado → verde/verde; Ligeramente
  descalibrado → verde/ámbar; Descalibrado → ámbar/rojo.
- **Cómo se mide.** La serie completa PD / RD / P5 / P95 con el conteo de periodos fuera de banda, y
  el color resultante de cruzar banda de EC × significancia. Control de ancho: con ρ → 0 la banda
  colapsa sobre la PD; a mayor ρ, más ancha. **El ρ debe ser el mismo de la capa PIT** (`C-10`).
- **Si se diverge.** No se admite elegir el juez según el régimen de defaults de cada cartera —una
  clasificación que puede cambiar de un cierre a otro y rompe la comparabilidad entre modelos— ni
  semaforizar sólo por la magnitud del EC. **Clave para la defensa:** ser low-default no cambia el
  juez. El Glosario define low-default como «Cartera con pocos incumplimientos (mediana de defaults
  < 100); en monitoreo activa el override a frecuencia trimestral. No altera el criterio de
  significancia».

**Por qué importa:** la banda fue una de las 7 observaciones, y el argumento low-default que suele
ofrecerse como defensa está expresamente cerrado en el Glosario.

*Recuadro `C-15`, pág. 19; §6.2, págs. 18-19; ec. 10; Cuadro 5, pág. 19; Glosario, pág. 20.*

### `C-16` · Umbrales del EC: prudenciales, asimétricos y provisionales

- **Qué exige.** «Cortes asimétricos (más estrictos con la subestimación), por sustento empírico;
  provisionales —su fijación definitiva la certifican Monitoreo y Validación y la adopta
  gobierno—», porque «los cortes son una política de tolerancia, no un óptimo de datos». La
  asimetría viene de P4: «Se tolera menos la subestimación del riesgo (RD > PD) que la
  sobreestimación».
- **Qué escribir.** Los cortes usados con su sustento empírico, la frase de asimetría —«Las bandas
  de tolerancia del EC son asimétricas: se tolera más la sobreestimación que la subestimación
  (prudencia)»— y la frase de provisionalidad, que aparece dos veces en el Manual y conviene citar
  textual: «Los umbrales del EC son provisionales; su fijación definitiva debe certificarse por
  Monitoreo y Validación y adoptarse por gobierno» (§7). **Sin la declaración de provisionalidad el
  documento se atribuye una decisión que no le corresponde.**
- **Cómo se mide.** EC = (RD − PD)/PD por periodo (ec. 9), con el signo leído según el Manual —EC > 0
  subestima, EC < 0 sobreestima—, y los cortes aplicados a esa serie mostrando numéricamente que el
  corte del lado de la subestimación es más estrecho que el de la sobreestimación.
- **Si se diverge.** Umbrales simétricos o derivados automáticamente es la alternativa descartada.
  El Manual **no fija valor numérico alguno de corte**: el valor es del proyecto, con su origen. Ver
  [Lo que el Manual no fija](#lo-que-el-manual-no-fija).

*Recuadro `C-16`, pág. 19; EC ec. 9, pág. 18; Cuadro 5, pág. 19; P4, pág. 7; §7, pág. 20.*

---

## Monotonicidad (§6.3): la garantía sin identificador

La Sección 6 enuncia tres garantías —preservación, significancia y monitoreo— y la monotonicidad es
la que no recibió recuadro. **El Manual la exige igual**, y la enumeración del catálogo de §5.4 no
la menciona: lista «segmentación, nivel de la LRA, calibrador y su benchmark, shift, estimación de
rho, variable macro y ft, lambda, preservación del ranking, jueces de significancia y umbrales».

- **Qué exige.** «La calibración debe pegar el nivel a lo largo de todo el espectro de riesgo, no
  solo en promedio (eso lo mide el EC, 6.2). Se verifica con el reliability: se agrupan las
  operaciones por quintil de PD predicha y, en cada tramo, se compara la PD con la RD observada. La
  calibración es correcta si los puntos caen sobre la diagonal (PD ≈ RD, sin sesgo por nivel de
  riesgo) y son monótonos (a mayor PD predicha, mayor RD observada).»
- **Qué escribir.** El reliability diagram y la frase que dice para qué está: «Así se atrapa el
  sesgo por nivel que un EC promedio cercano a cero puede esconder —p. ej. sobreestimar el riesgo
  bajo y subestimar el alto—». Sin esa frase, el lector puede creer que el EC promedio basta, que es
  justamente lo que el Manual niega.
- **Cómo se mide.** Cuadro de 5 quintiles con PD, RD y n por tramo, el chequeo de monotonía de la RD
  a lo largo de los quintiles, y la lectura de la figura según el Manual: por encima de la diagonal
  el modelo subestima, por debajo sobreestima.
- **Si se diverge.** No hay criterio `C-XX` que invocar. Es criterio de aceptación de la Sección 6 y
  se documenta igual; si la RD no es monótona por tramo, eso es un hallazgo del capítulo, no una
  divergencia de catálogo.

Dónde va en la ficha: `assets/ficha_tecnica.yaml` la contempla en `garantias_adicionales` con el
mismo contrato de campos. Es una propuesta del skill, no una decisión: se pregunta si entra a la
ficha o queda sólo en el capítulo.

*§6.3, pág. 19; Figura 4, pág. 20; encuadre de las tres garantías §6, pág. 17; ausencia en el
catálogo, §5.4.*

---

## El embudo macro F1–F8

Es el aparato de `C-12`. El Manual lo describe en el texto de §5.3.3, en la Figura 3 (ambos pág. 15)
y en el Cuadro 4 (pág. 16).

| Filtro | Qué exige | Qué descarta |
|---|---|---|
| **F1** relevancia económica | Que la variable pertenezca a una familia con mecanismo teórico y tenga su signo esperado | Variables sin sentido económico; fija la dirección que la relación debe tener |
| **F2** disponibilidad | Histórico suficiente, pocos faltantes | Series que no alcanzan la ventana de estimación |
| **F3** correlación con el signo esperado | Correlación con la RD en la dirección fijada en F1 | «Es la mayor caída del embudo» |
| **F4** Granger | Que lidere al default, no que coincida | «Descarta variables que coinciden pero no adelantan» |
| **F5** cointegración | Residuos estacionarios de la relación macro–RD | «Descarta relaciones espurias, que parecen fuertes solo porque ambas series tienen tendencia» |
| **F6** buenos vs. malos | Que separe periodos de alta y baja RD | Variables que no distinguen los periodos malos de los buenos |
| **F7** robustez del signo | Que el signo se sostenga en sub-periodos | Relaciones que cambian de signo según el tramo |
| **F8** estabilidad por régimen | Ajuste por fase del ciclo: subida, bajada, reciente | El Manual lo rotula dos veces: «es el gate decisivo» y «Es el filtro que decide» |

### El juicio de mecanismo económico está en los dos extremos

No en uno. Documentarlo en un solo extremo deja la mitad del criterio sin acreditar.

1. **A la entrada, antes de la cascada**, como signo esperado fijado a priori desde la teoría: «la
   inflación empuja la mora hacia arriba (signo +); la actividad la baja (signo −)». Eso es lo que
   F1 formaliza, y es lo que después hace significativo el veredicto de F3: sin signo a priori, F3
   es una correlación cualquiera.
2. **A la salida, en el paso final**, como desempate entre las sobrevivientes: «Los filtros F1–F8 no
   dejan una sola variable, sino un conjunto de candidatas robustas. Entre ellas se elige la que
   mejor se comporta y más sentido tiene: se prueba su desempeño en los periodos más recientes (que
   la relación con la RD se sostenga en los datos nuevos, no solo en el histórico con que se estimó)
   y se evalúa la coherencia económica de su signo, su rezago y su lectura del ciclo. La variable
   elegida es la que define ft».

El paso final es **posterior** a F1–F8 y **no sustituye** la cascada: desempata entre supervivientes
por dos ejes, desempeño reciente y coherencia económica. En el volcado del PDF ese párrafo aparece
impreso antes de la Figura 3 y del Cuadro 4; se lee como lógicamente posterior porque su propio
texto dice «Los filtros F1–F8 no dejan una sola variable».

### Nota de estacionariedad

La que importa es la de los **residuos** de la relación macro–RD, que la valida F5. Un test sobre el
nivel de la variable macro por sí solo no es concluyente y se usa sólo como diagnóstico. Publicar un
ADF sobre el nivel como si fuera el requisito es documentar otro criterio.

### La salida del embudo: si ninguna sobrevive, TTC

Está en §5.3 (pág. 13), antes de la cascada en el texto impreso: si ningún indicador supera la
selección —«ninguno acompaña de forma confiable a la RD»— «no hay ciclo que seguir y forzar un PIT
solo agregaría ruido: la calibración se queda en TTC. (...) La decisión (PIT o TTC) se documenta».

Dos consecuencias para el documento:

- Quedarse en TTC **no es una laguna del capítulo macro**: es un resultado del criterio, y se
  escribe como tal, con el embudo que lo produjo.
- La decisión PIT/TTC se documenta en los dos sentidos. También cuando sí hay PIT: el documento dice
  por qué hay ciclo que seguir.

Se articula con §7 (pág. 20): el ajuste PIT «solo queda identificado si la historia de RD abarca
suficientes periodos para observar varios ciclos económicos (fases de subida y de bajada)». El
Manual no da el número de periodos; ver [Lo que el Manual no fija](#lo-que-el-manual-no-fija).

---

## Los roles del Cuadro 2 (pág. 4)

| Sigla | Equipo | Rol en el desarrollo | Qué le pido |
|---|---|---|---|
| **MO** | Model Owner (calibrador) | «Ejecuta la calibración; dueño técnico del ajuste de PD» | — (rol ejecutor) |
| **DS** | Data Science | «Desarrolla el modelo que ordena el riesgo; no calibra» | «Modelo, PD original y lógicas de construcción» |
| **DE** | Data Engineers | «Proveen las fuentes y disponibilizan las tablas» | «Tabla fuente actualizada al mes más reciente» |
| **Estrategia** | Equipo usuario de la calibración | «Usa la calibración; define el apetito y la visión de negocio» | «Alinear población, filtros, target y drivers; fijar el apetito» |

**Quién verifica: el Cuadro 2 no asigna rol de verificador.** Ausencia probada: `grep /verifica/`
sobre el cuadro = 0 apariciones. El verbo se asigna al MO **fuera** del cuadro, en §1.4 actividad 1
—«Recepción y verificación de los scripts de PO, target, dataset y PD original. Verificar la tabla
fuente actualizada al mes más reciente»— y en §4.1: «el Model Owner no los construye, los recibe y
verifica».

Validación tampoco es fila del Cuadro 2: aparece como puerta de entrada y como revalidación del
resultado (§3.3 y §3.4, pág. 8).

### Para qué sirven al documentar

Delimitan de quién es cada cosa cuando una observación pide algo que no es del calibrador. Tres usos
concretos:

- **Lo que el MO acredita es la verificación, no la construcción.** Los scripts de PO y target, el
  dataset y la PD original se construyen en el desarrollo del modelo (DS y DE). Ante una observación
  sobre cómo se construyó el target, el documento responde con la recepción y la verificación —qué
  se recibió, de qué equipo, con qué mes de corte, y qué contraste se corrió—, no con un diseño que
  no le pertenece. «Del lado de la calibración la población no se reconstruye: se revisa —lógicas,
  volumen y tabla de RD—».
- **La tabla fuente al mes más reciente es exigencia a DE.** Es literalmente el «Qué le pido» de su
  fila. Si no está actualizada, es un pedido pendiente con destinatario, no una limitación del
  documento.
- **El apetito y la alineación de población, filtros, target y drivers son de Estrategia**, y se
  cierran en el Acta de conformidad. Lo que el Manual manda al Acta: la segmentación por driver
  (`C-01`), qué filtro liberar y el volumen y target resultantes (`C-04`). Lo que va a la Ficha
  Técnica: los 16 valores adoptados con su evidencia. Lo que no está en una ni en otra «no existe
  para las áreas que vienen después».

Dos escenarios que el Manual distingue y que conviene declarar en el documento (§1.4 actividad 1):
**A**, modelo en producción, la tabla fuente ya existe con sus lógicas; **B**, recién desarrollado,
aún no existe esa tabla y DS y DE comparten las lógicas y fuentes para construirla, con la PD ya
scoreada al periodo más reciente.

*Cuadro 2, pág. 4; §1.3 y §1.4, pág. 5; §4.1, pág. 9; §3.3 y §3.4, pág. 8.*

---

## Límite de esta fuente

- El digesto de los 16 criterios se construyó sobre una extracción de texto **sin layout**: los
  Cuadros 2, 3, 4 y 5 perdieron su estructura de filas y columnas, y las celdas salieron como líneas
  consecutivas. La atribución celda a celda de los Cuadros 2 y 5 está reconstruida por orden de
  lectura, no leída de una grilla. **Si hay que citar una celda de forma literal y exacta, se
  re-extrae el PDF con layout preservado** antes de publicarla.
- Las páginas de este archivo son las impresas. En el volcado, página impresa = marca `[[PAG n]]`
  menos 1, comprobado contra el folio al pie en dos puntos del documento.
- Si el expediente trae un apartado que este Manual no pide —sensibilidad, MoC, backtest, p-valores,
  anexos— su origen es otro, y se busca en el documento de referencia del producto o en las
  observaciones de Validación, no aquí.
