# Reglas antiobservación

27 reglas preventivas, derivadas una a una de las 9 observaciones reales del caso de referencia
(`R-01`…`R-08`, `DQ`) y de los 5 puntos de mejora que Validación puso al mismo documento. Cada
regla trae **qué falló**, **cómo se detecta antes** y **qué escribir**. Nada aquí es doctrina: todo
sale de una observación que ya costó una ronda de respuestas.

## Cómo se usa

- En **P7**, antes de cerrar cada capítulo: se leen las reglas de las familias que ese capítulo
  toca y se comprueba una por una.
- En **P8**, después de `lint_doc.py`: el informe cubre 13 de las 27; las otras 14 las comprueba el
  redactor con la línea **Detecta** de cada bloque.
- Las plantillas de **Escribe** llevan `<huecos>`. Un hueco se llena con lo medido, con lo citado o
  con lo que el calibrador responda — **nunca con un valor propuesto por el skill y no confirmado**
  (regla cero del `SKILL.md`).
- Donde una regla pide un umbral que el Manual no fija, el bloque lo dice y manda preguntarlo con
  `AskUserQuestion` **exigiendo el origen de la respuesta**. Está prohibido atribuir al Manual una
  cifra que el Manual no da.
- Las citas `doc pág. NN` y `Manual C-XX, pág. NN` son las del caso de referencia. En un expediente
  nuevo **los grep se vuelven a correr sobre sus propios archivos** antes de dar una regla por
  pasada; las líneas de código que aquí se citan son las que declaró el validador, no reproducidas.

## Las tres causas raíz

Están medidas y citadas en `SKILL.md`, apartado «Las tres causas raíz, medidas»: la ausencia de
`C-01`…`C-16`, las decisiones fuera de caja `D-XX` y los 0 archivos `.py`/`.sql` nombrados. No se
repiten aquí. El dato que ordena el resto: **7 de las 9 observaciones salen de la primera**, así
que la Ficha Técnica es el control más barato del skill.

## Las siete familias

| # | Familia | Reglas | Cierra con | Autom. |
|---|---|---|---|---|
| 1 | Trazabilidad de cifras: mes, muestra y fuente de cada una | 5 | grep y diferencia de conjuntos | 4 de 5 |
| 2 | Criterios del Manual no aplicados ni declarados como divergencia | 5 | crosswalk de 16 filas | 5 de 5 (gate) |
| 3 | Fuentes sin identificar ni gobernar | 3 | cuadro de referencias y de tablas | 1 de 3 |
| 4 | Afirmaciones no verificadas contra el código o la entrega | 5 | diferencia texto ↔ código | 2 de 5 |
| 5 | Métricas sin fórmula ni banda de clasificación | 2 | recálculo desde el dato | 1 de 2 |
| 6 | Lo que el propio dato permitía medir y no se midió | 5 | cómputo adicional | 0 de 5 |
| 7 | Consistencia interna del texto | 2 | inventario de cifras repetidas | 1 de 2 |

Las familias 1, 4 y 7 se cierran con controles puramente mecánicos y suman 12 de las 27: son el
núcleo del linter. La familia 2 se cierra con la Ficha Técnica. Las familias 3, 5 y 6 exigen
cómputo —recalcular la métrica, abrir por cohorte, correr el escenario— y son las 10 restantes.

## Qué está automatizado y qué no

**13 automáticas, 14 manuales.** Automática quiere decir que `scripts/lint_doc.py` tiene un control
que salta sobre el modo de falla documentado; casi ninguno cierra la regla entera, y la columna
dice hasta dónde llega.

| Regla | Control en `lint_doc.py` | Sev. | Hasta dónde llega |
|---|---|---|---|
| R-01.1 | `c_criterios_manual` | FALLA | exige que `C-06` esté citado y resuelto en la ficha; no mide la mediana |
| R-01.2 | `c_criterios_manual` | FALLA | exige `C-12` con valor; no cuenta las filas del embudo |
| R-01.3 | `c_criterios_manual` + `c_decision_fuera_de_caja` | FALLA / AVISO | exige `C-15` y marca el lenguaje de elección fuera de caja; no lee el nivel de confianza |
| R-01.4 | — | — | manual: el cuadro de Referencias no se inspecciona |
| R-02.1 | `c_cifra_sin_mes` | AVISO | solo cerca de «vigente / del mes / al cierre»; una celda de cuadro sin esas palabras no la ve |
| R-02.2 | `c_publica_sin_respaldo` + `c_artefactos` | AVISO / FALLA | marca la afirmación de publicación sin archivo cerca; no compara contra el `SELECT` |
| R-02.4 | `c_artefactos` | FALLA | detecta el archivo nombrado y ausente del inventario; no ve la atribución a un documento no entregado |
| R-03.2 | `c_vagos` | AVISO | «dos etiquetas», «tres filtros» y 14 sustantivos más; no verifica que el nombre esté cerca |
| R-05 | `c_metricas_sin_formula` | FALLA | exige la fórmula a 11 métricas; no recalcula |
| R-07.1 | `c_criterios_manual` | FALLA | exige `C-13` con valor y, si diverge, motivo y efecto en la PD |
| R-07.2 | `c_criterios_manual` | FALLA | lo mismo; la correspondencia término a término es manual |
| PM-01.1 | `c_parametros_coherentes` | AVISO | solo magnitudes presentes en `cadena.json`; una métrica de cuadro queda fuera |
| PM-01.2 | `c_parametros_coherentes` | AVISO | ídem; detecta dos valores bajo la misma etiqueta |
| DQ | `c_gobernanza` | FALLA | lee los `FROM`/`JOIN` de los `.sql` del inventario y exige que la tabla no gobernada se nombre en el documento; no valida el plan de gobierno |

Las 14 manuales: `R-03.3`, `R-01.4`, `R-04`, `R-02.3`, `R-03.1`, `PM-02`, `R-08`, `R-01.5`,
`R-06`, `R-07.3`, `PM-04`, `PM-05`, `PM-03.1`, `PM-03.2`. No tienen control; su comprobación es la
que describe la línea **Detecta** de cada bloque y la corre el redactor.

Controles del linter que no nacen de una de las 27 y sostienen las tres causas raíz:
`c_registros` (toda `D-XX` y `L-XX` declarada se referencia y viceversa), `c_numeracion` (cuadros y
figuras sin huecos ni referencias rotas) y la rama `criterio resuelto pero no citado` de
`c_criterios_manual`.

**Hueco conocido:** el `SKILL.md` lista en P8 «etiquetas nombradas sin definir» entre las reglas
mecánicas y `lint_doc.py` todavía no la implementa. Hoy `R-03.1` se comprueba a mano con el grep de
su bloque. Si se implementa, se agrega aquí y se mueve la fila de arriba.

---

# Familia 1 · Trazabilidad de cifras (5)

### R-02.1 · Toda cifra que cambia con el mes se publica con su mes y con la serie completa en anexo

- **Falló** — el cuadro de parámetros desplegados publica el factor de ciclo `0.0332973095` con
  condición de aplicación «Las dos capas» y **sin mes**, cuando el factor cambia todos los meses
  con la inflación (0.0206 en may-2026, 0.0238 en jul-2026, 0.0333 en set-2026); quien lo tome como
  constante obtiene la PD media de la ventana de ajuste en 11.38% en vez de 9.28%, y la reciente en
  13.84% en vez de 12.05%. *(doc pág. 88, Cuadro 48)*
- **Detecta** — clasifica cada fila del cuadro de parámetros en CONSTANTE o DEPENDIENTE DEL MES
  según la fórmula que la produce, y exige mes en la condición de aplicación de toda fila
  dependiente. Contraste mecánico: `grep -rn "0\.0332973095\|0\.0333" *.sql` — si el valor vive
  dentro de un `CASE`/mapa por mes, es serie y no constante. En el documento observado el nivel del
  nodo 3 sí llevaba su mes («mes 202505 o posterior») y el factor no: el hueco era del contenido de
  la celda, no de la estructura del cuadro.
- **Escribe** — «Factor de ciclo | `<valor>` | `<capas>`, mes `<aaaamm>`; cambia cada mes, serie
  completa en Anexo `<X>`», más una fila de advertencia: «Este parámetro NO es constante: usar el
  factor del mes de la cohorte. Usarlo fijo en todos los meses mueve la PD media de `<A>`% a `<B>`%
  en la ventana de ajuste y de `<C>`% a `<D>`% en los meses recientes.»
- **Control** — `c_cifra_sin_mes`, AVISO. Cubre la prosa, no la celda muda del cuadro: esa fila se
  revisa a mano.

### R-02.4 · Ninguna cifra se atribuye a una fuente que no viaje en la entrega

- **Falló** — el peso de dirty en producción, 47.96%, se atribuye a «la documentación de
  desarrollo», que no se entregó al validador; la cifra gobierna el agregado de producción
  —recomponiendo, la PD media pasa de 12.05% a 16.03%— y en el código está escrita a mano en
  `ev_g15.py:14`, sin trazabilidad. *(doc pág. 12 y L-26, pág. 86; Cuadro 54, pág. 93, la lista sin
  versión ni entrega)*
- **Detecta** — (1) `grep -noi "la documentacion de desarrollo\|segun la documentacion\|se declara
  en\|declarado para"` y confronta cada fuente contra el manifiesto del `.zip`; (2) para cada cifra
  sin archivo fuente, `grep -rn "47.96\|0.4796" .` sobre todo el código entregado y reporta archivo
  y línea; (3) regla dura: **cifra hardcodeada en código y sin archivo de origen = cifra sin
  sustento**.
- **Escribe** — «`<cifra>` | Origen: `<archivo>:<línea>` de la entrega / `<documento con código y
  versión>`, `<sección>` | Naturaleza: `<medido sobre N registros | valor declarado sin derivación
  en la entrega>` | Efecto si se adopta: `<A>`% → `<B>`%». Si la fuente no viaja: se adjunta, o se
  escribe «valor declarado, sin derivación reproducible en esta entrega; prevalece la cifra medida
  de `<sección>`» y se abre la limitación.
- **Control** — `c_artefactos`, FALLA, solo cuando la fuente se nombra como archivo y no está en
  `inventario.csv`. La atribución a un documento sin código ni versión es revisión manual.

### R-03.3 · Todo parámetro resuelto sobre una submuestra se publica con meses, cuentas y malos

- **Falló** — el nivel adicional de 0.2385 del nodo 3 en dirty se publica con su intervalo (0.23 a
  0.24) y con la frase «el nivel que ancla la capa en el último mes de la ventana lo incorpora», sin
  decir que ese único mes —julio de 2025— es toda la muestra, ni que se apoya en 1,126 cuentas y
  314 malos, aunque el parámetro aplica desde mayo de 2025 en adelante. *(doc pág. 60, §8.3 y D-17;
  pág. 88, Cuadro 48)*
- **Detecta** — por cada fila del cuadro de parámetros, exige tres campos de la muestra con que se
  resolvió: meses, cuentas y malos; compruébalos contra el script que lo resuelve (`grep -n
  "codmes" <script_del_ajuste>`: si el solve usa un único `codmes`, la muestra es un mes). Control
  cruzado: **si la condición de aplicación abarca más meses que la muestra de estimación, se
  declara**.
- **Escribe** — en el cuadro, columnas «Parámetro | Valor | Condición de aplicación | Muestra de
  estimación (meses / cuentas / malos) | Sec.». Ejemplo: «Nivel adicional por nodo | 0.2385035485 |
  capa dirty, NODO 3, mes 202505 o posterior | 1 mes (202507), 1,126 cuentas, 314 malos | 8.3». Y en
  la decisión: «se resuelve sobre el último mes de la ventana y no sobre los `<N>` meses del tramo,
  porque `<motivo>`; su intervalo con esa muestra es `<a, b>`».
- **Control** — manual.

### PM-01.1 · Si la misma magnitud aparece dos veces con distinto valor, el cuadro dice bajo qué supuesto se calcula cada una

- **Falló** — el error absoluto medio de dirty con carga 2.0 figura como 58.3 pb en un cuadro y como
  68.2 pb en el siguiente, sin decir que el primero re-ancla el nivel a esa carga (EC 0.00%) y el
  segundo lo mantiene fijo (EC −3.49%): son dos magnitudes distintas con el mismo nombre. *(doc
  pág. 63, Cuadro 31 y pág. 64, Cuadro 32)*
- **Detecta** — extrae todas las cifras con su rótulo (`grep -noE "[0-9]+[.,][0-9]+ ?(pb|pp|%)"`) y
  agrupa por la cuádrupla (métrica, capa, carga, ventana). **Toda cuádrupla con más de un valor
  distinto es un hallazgo.**
- **Escribe** — una columna de supuesto en el cuadro —«Nivel: re-anclado a la carga / fijo en el
  desplegado»— y la nota: «El valor de `<X>` pb del Cuadro `<A>` re-ancla el desplazamiento de nivel
  a cada carga; el de `<Y>` pb del Cuadro `<B>` mantiene el desplazamiento desplegado. No son
  comparables entre sí: el primero mide el potencial de la carga y el segundo el calce de la cadena
  tal como opera.»
- **Control** — `c_parametros_coherentes`, AVISO, solo para las magnitudes que estén en
  `cadena.json`. Una métrica que viva solo en los cuadros no la ve.

### PM-01.2 · Antes de cerrar, recalcula cada cifra repetida con los parámetros desplegados y deja sobrevivir una sola versión

- **Falló** — la PD media de clean figura como 8.31% en la caja de la decisión de la transformación
  macro y como 8.38% en el resto del documento; la primera se obtuvo con la pendiente del embudo
  (0.0411) y no con la desplegada (0.036977), y el texto no lo aclara. *(doc pág. 33, D-19, frente a
  págs. 30, 34 y 89)*
- **Detecta** — inventario de cifras repetidas: agrupa cada valor con su rótulo y señala los rótulos
  idénticos con valores distintos (`grep -noE "8\.3[0-9]%"` como forma general). Para cada PD
  publicada dentro de una caja de decisión, verifica con qué parámetro se calculó y compáralo contra
  el cuadro de parámetros desplegados: **si usa un parámetro que no está en ese cuadro, hay que
  decirlo**.
- **Escribe** — «la PD PIT media pasa de `<A>`% a `<B>`% (+`<d>` pp). Las dos cifras se evalúan con
  la pendiente `<p>` del embudo y no con la desplegada `<p0>`, de modo que el nivel de esta caja no
  coincide con el `<X>`% del resto del documento; lo comparable es la diferencia, no el nivel.»
- **Control** — `c_parametros_coherentes`, AVISO, con el mismo alcance de PM-01.1.

---

# Familia 2 · Criterios del Manual no aplicados ni declarados (5)

Las cinco salen de la misma ausencia: el documento no nombra un solo `C-XX`. El gate está en
`c_criterios_manual` y en `assets/ficha_tecnica.yaml`; lo que cada bloque añade es la medición que
la fila de la ficha necesita para no quedar vacía.

### R-01.1 · Mide el ancla también con la regla del Manual (mediana) y publica la brecha antes de defender tu convención

- **Falló** — el documento defiende la agregación por cuentas (8.38% en clean) comparándola solo
  contra la media de las tasas mensuales (8.47%), cuando la alternativa que el Manual fija como LRA
  es la mediana mensual, que vale 7.82% en clean y 10.92% en DEP|NODO 3 contra 12.86% desplegado: la
  alternativa real nunca se calculó. *(doc pág. 22, caja «Qué convención de agregación reproduce el
  ancla desplegada»; Manual, Definición 5.1 y C-06, pág. 12)*
- **Detecta** — (1) `grep -noE "C-0[1-9]|C-1[0-6]"` sobre el texto: 0 hits en 99 páginas fue el
  hallazgo que ordenó todo; (2) por cada ancla publicada, computa las **tres** convenciones sobre la
  misma ventana —`sum(malos)/sum(cuentas)`, `mean(rd_mensual)`, `median(rd_mensual)`— y exige que el
  texto nombre las tres, no dos; (3) `grep -c "mediana"` en el párrafo del ancla: si es 0 y el
  Manual pide mediana, falta.
- **Escribe** — caja `DECISIÓN D-XX` con elegido / descartado con cifra / por qué / efecto, más la
  línea fija: «Criterio del Manual `<C-XX, pág. NN>`: `<regla>`. Valor por la regla del Manual:
  `<X>`%. Valor desplegado: `<Y>`%. Divergencia: `<Z>` pp, dirección `<más|menos>` prudente. Motivo:
  `<reproducibilidad del parámetro desplegado / residuo de anclaje 0.0 contra W>`. Efecto en la PD:
  `<V>` pp.»
- **Control** — `c_criterios_manual`, FALLA si `C-06` no está citado o su fila está sin valor. La
  medición de las tres convenciones es manual (va en `ev_*.py`, P6).

### R-01.2 · Publica la cascada de filtros completa, con una fila por filtro, incluidas las «no aplicado» y su motivo

- **Falló** — el embudo publica 7 pasos —F0, F2, F3, F3b, F7, F7b, F8— y omite F4 (Granger), F5
  (cointegración) y F6 (buenos/malos) de la cascada F1–F8 del Manual sin decir que no se corrieron;
  sobre esa cascada incompleta el documento afirma que «ninguno de los filtros del marco de
  referencia rechaza la variable desplegada». Corridos, con Interbank sola la variable no pasa F4 ni
  F5. *(doc págs. 33-36, Cuadros 17 y 18; Manual, Cuadro 4 y C-12, pág. 17)*
- **Detecta** — (1) `grep -oE "^F[0-9]+b?" | sort -u` da el conjunto publicado; compáralo contra el
  del marco citado; (2) `grep -ci "granger\|cointegra\|buenos vs\|estacionari"`: 0 hits en el
  documento observado; (3) regla dura: **si el documento afirma «ningún filtro rechaza», el número
  de filas del cuadro de filtros iguala al número de filtros del marco citado**.
- **Escribe** — el cuadro lleva una fila por filtro del marco, con columnas «Filtro | Qué exige |
  Criterio | Quedan | Salen | Estado». Para el no aplicado: «F4 Granger | que el pasado de la macro
  anticipe la RD | `<umbral del marco>` | – | – | NO APLICADO: `<motivo>`; corrido ex post sobre
  `<muestra>` da `<resultado>` y `<pasa|no pasa>`». Y en la caja de cierre: «Sostiene que ninguno de
  los `<N>` filtros APLICADOS la rechaza; los `<M>` no aplicados se declaran en el cuadro.»
- **Matiz a favor** — el documento sí declaraba un rechazo (`L-27`: bajo la partición por mitades la
  variable no pasa F8). No ocultaba rechazos: ocultó que tres filtros no se corrieron, y una fila
  «no aplicado» en el mismo cuadro lo habría evitado.
- **Control** — `c_criterios_manual`, FALLA si `C-12` no está citado o sin valor. El conteo de filas
  contra el marco es manual.

### R-01.3 · Todo nivel de confianza, umbral o tolerancia se publica con su origen; si difiere del Manual, se declara como divergencia con su efecto

- **Falló** — la banda de Vasicek se define al 80% de confianza sin una línea que diga de dónde sale
  ese 80%, cuando el Manual fija la banda P5–P95 (90%); la caja explica en detalle por qué usa ρ del
  residuo (0.06% en clean, 0.19% en dirty) pero no por qué usa 80%. Con el nivel del Manual, seis
  meses fuera del ajuste pasan de verde a ámbar. *(doc pág. 26, caja «Definición · Banda de
  Vasicek»; Manual C-15, pág. 20)*
- **Detecta** — lista con `grep -noE "[0-9]{1,3}([.,][0-9]+)? ?%|0[.,][0-9]+"` las cifras de **toda
  caja de definición y todo cuadro de umbrales**, y verifica que cada una tenga a menos de dos
  líneas la palabra origen, criterio, lineamiento, Manual o medido. El propio documento ya lo hacía
  bien en su Cuadro 41 («Alerta | Umbral | Origen del umbral»): la misma columna se aplica a las
  definiciones.
- **Escribe** — «La banda es el intervalo central al `<N>`% de esa distribución. Origen del nivel:
  `<Manual C-XX, pág. NN>` / `<convención propia, declarada aquí>`. Divergencia respecto del Manual:
  `<sí/no>`; con el nivel del Manual la banda mide `<X>` pp en lugar de `<Y>` pp y deja fuera `<a>`
  de `<b>` meses en lugar de `<c>` de `<b>`.»
- **Segunda divergencia de la misma caja** — ρ del residuo en vez del método de momentos que pide el
  Manual. Se registra en la fila `C-10` de la ficha (ρ se estima, no se elige).
- **Control** — `c_criterios_manual`, FALLA sobre `C-15`, y `c_decision_fuera_de_caja`, AVISO: esta
  banda vivía en una caja de definición, que es el segundo patrón de la causa raíz 2.

### R-07.1 · Si un parámetro sale del dominio que fija el Manual, dilo en el mismo renglón en que lo publicas

- **Falló** — la carga de ciclo desplegada es 2.0 en clean y 1.0 en dirty, y el Manual fija el
  dominio de λ en (0, 1], donde 1 significa trasladar todo el efecto del ciclo a la PD; el documento
  justifica el 2.0 por su menor error absoluto medio (27.3 pb contra 27.6 y 41.7) y nunca explica
  por qué el valor puede superar 1. *(doc pág. 53, §7.1, Cuadro 26 y pág. 55, D-15; Manual C-13,
  pág. 18; `grep -c "C-13"` = 0)*
- **Detecta** — cuadro de dominios: por cada parámetro desplegado, escribe al lado el dominio o
  rango que el Manual le fija y marca DENTRO / FUERA mecánicamente (2.0 contra (0, 1] = FUERA).
- **Escribe** — «Carga de ciclo, capa clean | 2.0 | Dominio del Manual (C-13, pág. 18): (0, 1] |
  FUERA del dominio | Por qué: en la forma implementada la carga NO multiplica a √ρ (ver R-07.2), de
  modo que absorbe ese factor; la carga equivalente en la parametrización del Manual es
  `2.0 / √0.0332 ≈ 11.0`. Alternativa dentro del dominio (1.0): error absoluto medio `<X>` pb contra
  `<Y>`, EC fuera de muestra `<a>`% contra `<b>`%, PD actual `<A>`% contra `<B>`%.»
- **Control** — `c_criterios_manual`, FALLA sobre `C-13`: fila sin valor detiene, y `diverge: si`
  sin motivo ni `efecto_pd` también. El cuadro de dominios es manual.

### R-07.2 · Escribe la ecuación desplegada al lado de la canónica del Manual y declara término por término lo que falta o sobra

- **Falló** — la ecuación canónica del Manual es `Φ⁻¹(PD_TTC) + √ρ·λ·f_t`, todo sobre `√(1−ρ)`; la
  cadena desplegada suma `λ·f_t` **sin el factor √ρ** y el documento solo dice que `√(1−ρ)` vale
  0.9833, sin declarar la omisión. Con ρ = 3.32%, `√ρ` = 0.182, de modo que las cargas desplegadas
  2.0 y 1.0 equivalen a cerca de 11.0 y 5.5 en la parametrización del Manual. *(doc pág. 22, §3.1 y
  pág. 6, ecuaciones (1)-(3); Manual, ecuación (4), pág. 14 y §5.3.4, pág. 17)*
- **Detecta** — tabla de correspondencia término a término entre la ecuación del documento y la del
  Manual, una fila por símbolo, con columna «presente en la cadena: sí/no». Control numérico de
  respaldo: **reproduce la PD desplegada con las dos formas y mira cuál coincide bit a bit**; en el
  caso de referencia coincidió la que omite `√ρ`.
- **Escribe** — caja «Correspondencia con la forma canónica»: «Canónica (Manual, ec. (4), pág. 14):
  `Φ((Φ⁻¹(PD_TTC) + √ρ·λ·f_t)/√(1−ρ))`. Desplegada (ec. `<n>`): `<escribirla completa>`.
  Diferencias: (i) el término `√ρ` NO aparece; la carga desplegada lo absorbe, de modo que
  `λ_desplegada = √ρ·λ_canónica` y la λ canónica equivalente es `<11.0>` en clean y `<5.5>` en
  dirty; (ii) `<otras>`. Consecuencia para la lectura: la carga desplegada no es comparable con la
  de otros productos que sí lleven ese término.»
- **Control** — `c_criterios_manual`, FALLA sobre `C-13`. La tabla término a término y la
  reproducción bit a bit son manuales.

---

# Familia 3 · Fuentes sin identificar ni gobernar (3)

### R-01.4 · Nombra cada fuente con código, versión y fecha; si no los tiene, dilo así y di quién la custodia

- **Falló** — el documento invoca «la metodología de referencia» en 6 lugares como la autoridad de
  umbrales, correlación, variable y transformación, y su cuadro de Referencias la lista sin autor,
  código, versión ni fecha; igual la «Documentación de desarrollo de esta calibración», que además
  no se entregó. **0 de 4 filas** del cuadro llevaban identificador, frente a la serie macro, que sí
  lleva el código `PN38705PM`. *(doc pág. 93, Cuadro 54; contraste en pág. 28, Cuadro 13)*
- **Detecta** — (1) `grep -noi "referencia\|metodologia de\|documentacion de desarrollo\|lineamiento\|manual"`
  y confronta cada hit contra el cuadro de Referencias; (2) sobre ese cuadro, verifica que cada fila
  tenga al menos uno de {código, versión, fecha, URL, repositorio}; (3) marca toda fila cuya fuente
  no viaje en el `.zip`.
- **Escribe** — cuadro de Referencias con columnas «Fuente | Identificador (código/versión/fecha) |
  Qué sostiene | Sec. | Viaja en la entrega». Ejemplo: «Manual de Desarrollo de Calibración – PD,
  Documento Metodológico V1.0, `<fecha>` | Mediana para la LRA (C-06), cascada F1–F8 (C-12), dominio
  de λ (C-13), banda P5–P95 (C-15) | 3.2, 4.4, 7.1, 3.6 | sí, carpeta `/referencias`».
- **Control** — manual.

### R-04 · De toda serie proyectada declara quién la elabora, quién la aprueba, cada cuánto se reemplaza por el dato real y cuántos meses proyectados entran en la cifra vigente

- **Falló** — el documento identifica la fuente del dato observado (INEI, código `PN38705PM`) y
  dedica una sección entera a las dos sendas de proyección, pero no dice quién elabora ni quién
  aprueba la proyección —en el archivo solo figura la marca «proy BASE»— ni cada cuánto se reemplaza
  por el observado; 41 de los 131 meses son proyectados y 2 de los 3 meses que promedia el factor
  vigente (ago y set de 2026) lo son. **La observación es de gobierno, no de método**: la sección
  4.7, D-08 y L-15 ya declaraban las dos sendas y ya medían la diferencia máxima del factor en
  0.0108 en 202702. *(doc pág. 28 y págs. 38-40)*
- **Detecta** — (1) `grep -ci "quien\|elabora\|aprueba\|responsable\|actualiza\|periodicidad"` en la
  sección de la serie proyectada: 0 hits sobre ese objeto en 99 páginas; (2) desde el csv, por cada
  cifra que consuma la serie, cuenta cuántos de sus meses llevan marca de proyectado y publica ese
  conteo junto a la cifra; (3) regla: la fila de una serie en el anexo de fuentes necesita
  institución, código, responsable y cadencia — **si falta uno, la fila está incompleta**.
- **Escribe** — «Serie `<nombre>` | Observado: `<institución>`, código `<cod>`, publica
  `<cadencia>` | Proyectado: elabora `<área/equipo>`, aprueba `<instancia>`, corte `<aaaamm>`, se
  reemplaza por el observado `<cadencia>` | Meses observados `<N>` / proyectados `<M>` | Meses
  proyectados dentro de la cifra vigente: `<k>` de `<n>`». Se mantiene además la medición de la
  senda alternativa que el documento ya traía.
- **Control** — manual. Quién elabora y quién aprueba **se preguntan**: no se deducen del archivo.

### DQ · Marca en el inventario de tablas si cada base es gobernada; para las que no lo sean, entrega el plan de gobierno con responsable y fecha

- **Falló** — cinco fuentes están fuera del esquema gobernado —`d_perm_aws.tng_altas_ssff_rsk`,
  `tng_altas_ibk_rsk`, `t_rsk_rcc_pp_desembolsos_c`, `t_fact_report_rcc_rsk` y
  `scr_vcadmbnk_final_hist_rsk`, incluida la que entrega la PD cruda del score— y el documento, que
  **sí las inventariaba** con su base y con cuántas consultas las leen, no las etiqueta como no
  gobernadas ni acompaña plan de gobierno: 0 menciones de gobierno en 99 páginas. Faltaba una sola
  columna. *(doc pág. 15, Cuadro 7 y pág. 96, Cuadro 58)*
- **Detecta** — `grep -oiE "\b(d_perm_aws|e_perm_aws|disc_[a-z_]+)\.[a-z_0-9]+" *.sql | sort -u` y
  marca como NO GOBERNADA toda tabla cuyo esquema no esté en la lista blanca. **Trampa medida:** los
  `UNION ALL` que mezclan el mismo nombre en dos bases por tramo de meses (`e_perm_aws` ≥ 202201
  `UNION ALL` `d_perm_aws` 201901-202112) — el grep sobre el nombre de tabla no basta, hay que leer
  el esquema de cada `FROM`.
- **Escribe** — el cuadro de tablas lleva dos columnas más: «Base | Tabla | Consultas que la leen |
  Gobernada (sí/no) | Meses que aporta | Plan: tabla gobernada equivalente, responsable, fecha».
  Ejemplo: «d_perm_aws | tng_altas_ssff_rsk | 1 | NO | 201901-202112 (tramo histórico; desde 202201
  lee la gobernada e_perm_aws) | equivalente `<x>`, responsable `<área>`, fecha `<aaaa-mm>`». Y una
  frase de alcance: «`<N>` de `<M>` tablas están fuera del esquema gobernado y aportan solo el tramo
  `<periodo>`; su efecto sobre el ancla es `<...>`.»
- **Control** — `c_gobernanza`, FALLA: lee los `FROM`/`JOIN` de cada `.sql` del inventario y exige
  que toda tabla fuera de `e_perm_aws` se nombre en el documento. **La lista blanca de esquemas y el
  plan de gobierno no son del linter**: el equivalente gobernado, el responsable y la fecha se
  preguntan.

---

# Familia 4 · Afirmaciones no verificadas contra el código o la entrega (5)

### R-02.2 · Toda salida que el documento declare publicada aparece en el inventario de columnas de la consulta entregada

- **Falló** — el documento afirma en tres páginas que la cadena publica la PD TTC junto a la PD PIT,
  pero su propio cuadro de columnas lista solo dos salidas —PD PIT y Puntuación— y la consulta
  entregada (`a01_create.sql`) no calcula la PD TTC: la prosa contradice al cuadro cuatro líneas más
  arriba, en la misma página. *(doc pág. 90, Cuadro 50, contra la frase de la misma página y las
  declaraciones de las págs. 6 y 12)*
- **Detecta** — diferencia de conjuntos, dos grep: (1) `grep -noi "se publica\|publica ademas\|se
  entrega\|las areas usuarias reciben"` y anota el objeto de cada frase; (2) extrae del SQL la lista
  de columnas del `SELECT` final de la tabla desplegada; (3) **todo objeto declarado y ausente del
  `SELECT` es una observación**.
- **Escribe** — el cuadro de columnas es la fuente de verdad y la prosa se escribe desde él: «La
  tabla `<nombre>` publica `<N>` columnas de salida: `<lista exacta del SELECT>`. La PD TTC `<se
  calcula / no se calcula>` en esta consulta; `<si no: se obtiene evaluando la ecuación (2) con el
  factor en cero, y no se persiste>`.» Si el objeto debe publicarse, se entrega en el mismo bloque la
  consulta que lo produce.
- **Control** — `c_publica_sin_respaldo`, AVISO (afirmación de publicación sin archivo cerca) y
  `c_artefactos`, FALLA (archivo nombrado e inexistente). La diferencia contra el `SELECT` es manual.

### R-02.3 · Si dos partes del documento muestran distinto alcance del mismo método, declara que es el mismo método y por qué difieren

- **Falló** — la sección de proyección dice que el proyector alcanza 6 de los 12 meses en clean y 3
  en dirty, y la figura del capítulo de dirty muestra 6, sin una frase que diga que es el mismo
  proyector con dos alcances por el resguardo de madurez ni cuál gobierna; el lector concluye que
  hay dos métodos. Los dos alcances **ya estaban** en el documento: faltó la frase. *(doc pág. 68
  frente a la Figura 27, pág. 65)*
- **Detecta** — inventario de alcances: `grep -noE "[0-9]+ de (los )?[0-9]+ meses|proyecta [0-9]+
  meses|alcanza [0-9]+"`, agrupa por objeto proyectado y exige que cada objeto tenga un solo número
  o una frase que reconcilie los dos; cruza ese número con el conteo real de meses proyectados en el
  parquet o la figura de salida.
- **Escribe** — «El proyector es uno solo (ecuación `<n>`, sección `<s>`). Su alcance depende de la
  madurez mínima y del resguardo `<nombre>`: alcanza `<a>` de `<N>` meses en la capa clean y `<b>` en
  la dirty. La figura `<F>` muestra el alcance de la capa `<X>`; el cuadro `<C>`, el de la capa
  `<Y>`. Prevalece `<cuál>` para `<qué lectura>`, y la diferencia de alcance no es una diferencia de
  método.»
- **Control** — manual.

### R-03.1 · Toda etiqueta que decida población se define en un cuadro, en su orden de aplicación y con el texto de la condición del código

- **Falló** — el cuadro de buckets de origen lista las 20 etiquetas que deciden quién es clean y
  quién dirty, con registros, participación y mora, y **no define ninguna de las 15 de exclusión**;
  el nombre engaña —`BANCARIZADO` marca a quien NO tuvo deuda en 12 meses, lo contrario de lo que
  sugiere— de modo que con el documento solo no se pueden reconstruir los grupos. *(doc pág. 17,
  Cuadro 10; `grep -c "BANCARIZADO"` = 1, `SWAPS_P12M` = 1, `CASTIGO_ORIGEN` = 1, todas como rótulo
  de su fila; código: `01_Reproceso_tc_rd_m2.sql`)*
- **Detecta** — (1) extrae del SQL los literales de la cascada (`grep -oE "'[A-Z_0-9]+'"` sobre el
  `CASE` que asigna el bucket) y compáralos con los rótulos del cuadro; (2) **regla dura: toda
  etiqueta con exactamente 1 mención en el documento está sin definir** —esa mención es su propio
  rótulo—.
- **Escribe** — cuadro con columnas «Orden | Etiqueta | Definición en una línea (la condición del
  código en castellano) | Ventana que usa | Capa | Registros | Mora». Ejemplo: «18 | BANCARIZADO |
  cliente SIN deuda registrada en los 12 meses previos al alta (el nombre no describe la condición)
  | m-12 a m-1 | dirty | 87 | 8.05%». **El orden es el de aplicación de la cascada, no el de
  tamaño.**
- **Control** — manual, y es el hueco conocido del linter: el `SKILL.md` promete este control en P8
  y `lint_doc.py` todavía no lo trae.

### R-03.2 · Nunca digas «dos etiquetas» o «una causa»: nómbralas, con sus registros y su mora

- **Falló** — el documento declara que dos etiquetas de exclusión se construyen con información de
  los doce meses posteriores al alta, cuantifica su alcance (37,369 registros, 6,210 en la ventana,
  mora 23.53%, efecto en el ancla 8.38% → 8.77%) y **no las nombra**; el validador tuvo que
  deducirlas por sus cantidades (`REPROGRAMADO_P12M` y `SWAPS_P12M`). *(doc pág. 18 y pág. 13;
  contraste correcto en pág. 60, §8.4, donde la causa sí se nombra)*
- **Detecta** — `grep -noE "\b(dos|tres|cuatro|cinco|una sola|un solo) (etiquetas?|causas?|filtros?|marcas?|tablas?|variables?)\b"`
  y exige que cada hit tenga a menos de dos líneas el nombre literal de cada objeto contado.
- **Escribe** — «Dos etiquetas se construyen con información de m+1 a m+12: `<ETIQUETA_A>` (`<n_a>`
  registros, mora `<x_a>`%) y `<ETIQUETA_B>` (`<n_b>`, `<x_b>`%). Ocupan las posiciones `<p_a>` y
  `<p_b>` de la cascada, después del último filtro que decide pertenencia a clean (posición `<p>`).
  Si no se excluyeran, el ancla de clean sería `<Y>`% en lugar de `<X>`% (L-`<nn>`).»
- **Control** — `c_vagos`, AVISO, con 16 sustantivos contados. No verifica que el nombre esté cerca:
  eso lo cierra el redactor.

### PM-02 · Si el código reclasifica valores de una variable, publica la regla con sus literales y qué pasa con el valor ausente

- **Falló** — el código reclasifica como no dependientes a los dependientes cuya fuente de ingreso
  es `INFERIDO`, `INFERIDO_IND_MVP`, `EXPERIAN` o `SUSALUD`, y deja también como no dependiente a
  quien no tiene información; el documento solo nombra la tabla de la que sale el tipo de ingreso y
  no dice nada de la regla, de modo que el eje de segmentación no se puede reconstruir. *(doc pág.
  15, Cuadro 7; `grep -ci "inferido\|experian\|susalud"` = 0; código:
  `02_Reproceso_tc_rd_m2_tipcliente.sql:41-47` y `:57-59`)*
- **Detecta** — por cada variable de segmentación, `grep -oE "'[A-Z_]+'"` sobre el `CASE` que la
  deriva y cuenta cada literal en el documento. Segundo control, el del valor ausente: busca el
  `ELSE` / `COALESCE` / `IS NULL` de esa derivación y verifica que el documento diga **a qué
  categoría cae el nulo**.
- **Escribe** — «Tipo de ingreso: sale de `<tabla>`. Se trata como dependiente solo si
  `<condición>`; los registros con fuente `<LISTA EXACTA DE LITERALES>` se tratan como no
  dependientes porque `<motivo>`, y los registros sin información también (`<n>` registros, `<x>`%
  del universo). Cota del efecto: si todos los no dependientes se trataran como dependientes, la PD
  actual de clean pasaría de `<A>`% a `<B>`%. La regla depende de los literales de la fuente: si
  `<tabla>` cambia el nombre de una categoría, `<qué pasa y quién lo detecta>`.»
- **Control** — manual. *(En el caso de referencia el validador confirmó que la regla es prudente y
  que su efecto máximo es −0.47 pp: documentarla habría cerrado la observación sin cambiar nada.)*

---

# Familia 5 · Métricas sin fórmula ni banda de clasificación (2)

### R-05 · Toda métrica publicada lleva su fórmula explícita y se recalcula con esa fórmula desde el dato antes de publicarla

- **Falló** — el Gini se publica en cuatro lugares y **está mal calculado**: al código le falta
  dividir entre la proporción de buenos, de modo que lo publicado es el Gini real multiplicado por
  (1 − mora): 40.77% en vez de 44.50% en clean y 29.62% en vez de 34.60% en dirty. El propio
  repositorio tenía la fórmula correcta en otro archivo. El cuadro de métricas daba definición
  operativa computable a las otras 8 métricas y al Gini solo una frase, y las 8 ecuaciones numeradas
  no lo incluían. *(doc pág. 27, Cuadro 12; pág. 56, §7.4; Cuadro 56, pág. 94; `ev_core.py:269-274`
  contra `calibradores.py:188-197`; Manual §6.1, pág. 18, y C-14)*
- **Detecta** — (1) `grep -c "AUC"` = 0 y el Gini ausente del cuadro de ecuaciones numeradas: métrica
  sin fórmula; (2) si la misma métrica se implementa en dos archivos del repositorio, `diff` de las
  dos implementaciones y, si difieren, recalcula con ambas; (3) **prueba de cordura de un minuto:
  publicado / real = (1 − mora) es la firma exacta de este error** — verifica que ese cociente sea
  1.00 y no 1 − RD.
- **Escribe** — en el cuadro de métricas, la columna «Definición operativa» contiene la fórmula, no
  una descripción: «Coeficiente de Gini | `2·AUC − 1`, con `AUC = P(PD_malo > PD_bueno) + 0.5·P(empate)`;
  pooled y por segmento, no mes a mes | Proporción | Implementada en `<archivo>:<líneas>` | Origen:
  Manual de Desarrollo, §6.1, pág. 18».
- **Control** — `c_metricas_sin_formula`, FALLA: exige una marca de fórmula a menos de 300
  caracteres de cada mención de gini, auc, ks, psi, roc, brier, error de calibración, tasa de
  acierto, log-loss y hosmer. **No recalcula**: el recálculo es de P6. *(El error no movía ninguna
  PD y la conclusión del documento se mantuvo; aun así costó una observación.)*

### R-08 · Publica el Gini por cohorte con su margen de error, clasifícalo contra los umbrales de Monitoreo y ponlo entre las métricas de seguimiento

- **Falló** — el Gini se publica como un único valor agregado de los 21 meses y el documento no
  advierte que cae: de 46.6% en 2024T1 a 40.3% en 2025T2, 6.3 puntos con margen de 3.9 a 8.8, lo que
  lo mueve de Satisfactorio a Aceptable en los umbrales de Monitoreo; la caída viene del score, no
  de la calibración (la PD de entrada ya cae de 46.1% a 39.6%), y el Gini no figura entre las
  métricas, indicadores ni alertas del seguimiento. *(doc págs. 71, 75 y 76, Cuadros 36, 40 y 41;
  pág. 56, §7.4; `grep -ci "trimestre"` = 0, `grep -ci "monitoreo\|satisfactorio\|aceptable"` = 0;
  Manual C-02/P3, pág. 8)*
- **Detecta** — (1) los dos grep de arriba; (2) `grep "Gini"` contra las filas de los cuadros de
  métricas, indicadores y alertas de seguimiento: 0 apariciones en los tres; (3) control barato:
  calcula el Gini por trimestre de alta, antes y después de calibrar, con su intervalo por DeLong o
  bootstrap, y compara el primer trimestre contra el último.
- **Escribe** — cuadro «Ordenamiento por cohorte»: «Trimestre | Cuentas | Gini de la PD del score |
  Gini de la PD final | Margen ± | Cambio contra el primer trimestre | Clasificación (umbrales de
  Monitoreo, `<tarjeta>`)»; debajo: «La caída de `<X>` puntos entre `<t1>` y `<t2>` `<excede / no
  excede>` el margen de error. Origen: `<score / calibración>`, porque la PD de entrada `<también
  cae / no cae>`. Ruta que corresponde: `<Manual C-02/P3, pág. 8: la caída de Gini no se corrige
  recalibrando>`.» Y el Gini se agrega como fila del cuadro de métricas de seguimiento, con umbral y
  origen.
- **Umbrales** — las bandas de clasificación (Satisfactorio desde 45%, Aceptable de 35% a 45%)
  vienen del documento de Monitoreo, que **no se verificó** contra su fuente al armar este catálogo.
  Se preguntan con su origen antes de escribirlas; no se atribuyen al Manual de Desarrollo.
- **Control** — manual.

---

# Familia 6 · Lo que el propio dato permitía medir y no se midió (5)

Ninguna tiene control mecánico: las cinco exigen cómputo. Cada una se propone al calibrador con lo
que costaría medirla, y es él quien decide si se mide, se pide o se declara como limitación.

### R-01.5 · Antes de sostener una relación macro estimada en panel, pruébala en la cartera propia y publica el quiebre si lo hay

- **Falló** — la pendiente del ciclo se estima sobre un panel de 6 entidades y el documento no prueba
  la estabilidad de esa relación en la cartera propia: con casi la misma inflación (2.17% antes de
  jul-2022 contra 1.92% desde jul-2023) la mora de Interbank cae de 13.64% a 7.62%, un quiebre que
  una prueba de Chow detecta con F = 41.7 y p < 0.001, y del que el documento no dice nada. *(doc
  págs. 33-36 y 46, D-10: pendiente del panel 0.0370 y propia 0.0491, descartada; `grep -ci
  "quiebre\|ruptura\|cambio de regimen\|chow\|202307"` = 0)*
- **Detecta** — (1) el grep de arriba; (2) control numérico barato: agrupa los meses por tramos de la
  variable macro y, dentro del tramo de valores comparables, compara la mora media antes y después
  de cada candidato de corte — **si dos tramos con la misma macro dan moras que difieren más que su
  margen de error, hay quiebre**; (3) re-estima la pendiente solo con la entidad propia y por
  subperiodo.
- **Escribe** — subsección «Consistencia de la relación en la cartera propia»: «Con la variable en el
  rango `<a, b>` la mora propia fue `<X>`% en `<n1>` meses de `<periodo 1>` y `<Y>`% en `<n2>` meses
  de `<periodo 2>`. Prueba de quiebre en `<mes>`: F = `<f>`, p = `<p>`. Separado el quiebre, la
  pendiente propia es `<s>` contra `<s_panel>` desplegada. Causa candidata del quiebre: `<...>`. Se
  reestima con la cartera propia cuando la ventana alcance `<N>` meses.»
- **A favor** — en el caso de referencia, la pendiente solo-IBK tras separar el quiebre dio 0.033
  contra 0.0370 desplegada: medirlo habría respaldado el parámetro.
- **Control** — manual.

### R-06 · Si identificas un subgrupo que domina un salto de nivel, mide su PD y su mora por separado, su peso mes a mes, y decide explícitamente si lleva nivel propio

- **Falló** — el documento identifica castigo en origen como la única causa del salto del nodo 3 en
  dirty (930 cuentas, mora 66.2%, participación de 1.62% a 25.58%) pero nunca mide su PD propia ni su
  peso en los meses recientes: todos los dirty comparten un único ajuste de nivel y dentro conviven
  dos grupos opuestos —castigo en origen con mora 66.24% contra PD 28.88%, y el resto con mora
  13.08% contra PD 14.51%—. En el ajuste los errores se compensaban porque el grupo era 2.47% de
  dirty; hoy es 29.1% (42% del nodo 3, 61% en jun-2026), y la alerta de seguimiento solo mira el peso
  total de dirty, con tope 32.77%, **que es el valor ya alcanzado**. El diagnóstico estaba hecho;
  faltó la conclusión y la vigilancia. *(doc pág. 60, §8.3, §8.4, D-17 y Cuadro 29; pág. 76, Cuadro
  41; pág. 17, Cuadro 10, fila `CASTIGO_ORIGEN`)*
- **Detecta** — tabla obligatoria antes de cerrar cada nivel: por cada causa de exclusión, «cuentas |
  malos | mora | PD media | EC = (RD − PD)/PD | peso en la capa», en la ventana de ajuste **y** en
  los meses recientes. Se levanta observación si (a) algún EC supera el rojo del lineamiento, o (b)
  el peso reciente de una causa es más de 3 veces el de la ventana de ajuste. Aquí la primera fila
  da EC +129% y el peso pasa de 2.47% a 29.1%.
- **Escribe** — «El nivel de la capa se resuelve `<global / por grupo>`. Causas con EC fuera del
  rango calibrado: `<lista con sus cifras>`. Decisión: `<nivel propio para <grupo> | mantener nivel
  único>`, porque `<...>`. Si se mantiene: con niveles separados la PD reciente de la capa pasa de
  `<A>`% a `<B>`% y el Gini de `<g1>`% a `<g2>`% (queda en L-`<nn>`), y el seguimiento vigila el peso
  de `<grupo>` con umbral `<u>`, origen `<...>`.»
- **Umbrales** — el «rojo del lineamiento» y el factor 3 del criterio (b) **no los fija el Manual**.
  Se preguntan con su origen; el factor 3 sin fuente se usa solo como alerta de redacción, nunca
  escrito en el documento como criterio.
- **Control** — manual.

### R-07.3 · Declara en la limitación el tramo de ciclo en que el parámetro fue probado, no solo que no está identificado

- **Falló** — la limitación L-17 declara que la carga no está identificada dentro de la ventana
  (factor y tendencia correlacionan −0.91) pero no dice lo que importa para usarla: que los 21 meses
  de ajuste y los 14 de prueba son todos de mora en descenso, de modo que la carga 2.0 **nunca se
  probó con la economía empeorando**; en otros periodos el resultado cambia (con inflación al alza,
  1.33 falla menos que 2.0). *(doc pág. 86, L-17 y pág. 54, §7.2, Cuadro 27; `grep` de L-17 por
  "descenso|al alza|direccion|solo se probo" = 0)*
- **Detecta** — por cada parámetro de ciclo, describe la ventana de prueba con tres números —signo de
  la variación de la mora, rango de la variable macro, número de cambios de dirección— y comprueba
  que la limitación correspondiente mencione los tres. Control de respaldo: repite el ejercicio en el
  periodo histórico de signo contrario y publica el resultado.
- **Escribe** — «L-`<nn>` | Hecho medido: la carga se ajustó y se probó sobre `<n>` meses en los que
  la mora `<bajó>` de forma continua y la variable macro recorrió `<a>`% a `<b>`% en una sola
  dirección; `<k>` cambios de dirección. | Impacto: el acierto relativo de `<λ_1>` contra `<λ_2>` no
  está probado con la economía en sentido contrario; en el periodo histórico `<p>`, de signo opuesto,
  falla menos `<λ_2>` (`<x>` puntos contra `<y>`). | Mitigación: se revisa en el primer cierre con
  `<m>` meses de mora al alza.»
- **A favor** — el validador confirmó que 2.0 acierta más que 1.0 dentro y fuera de la ventana: la
  observación era de alcance de la prueba, no del valor.
- **Control** — manual.

### PM-04 · Ordena los candidatos también por acierto en meses que el ajuste no vio, no solo por ajuste en muestra

- **Falló** — el documento compara las 16 formas de usar la variable macro y las ordena por ajuste
  interno en muestra, declarando con razón que ese ajuste no ordena la elección; lo que no muestra es
  cuál acierta más fuera de muestra. Medido, 14 de las 15 alternativas aciertan más, y promediar 3
  meses con 1 de rezago falla 0.20 puntos por mes contra 0.37 de la usada, además de depender menos
  de inflación proyectada. *(doc págs. 30-33, Cuadro 15, columna «Ajuste interno, en muestra» y
  D-19; `grep -ci "fuera de muestra\|out-of-sample\|validacion cruzada\|rolling"` = 0)*
- **Detecta** — el grep de arriba sobre el capítulo del benchmark, y el control mecánico: **si un
  cuadro de comparación tiene una columna «en muestra» y ninguna de predicción un paso adelante,
  falta la mitad del contraste**.
- **Escribe** — al cuadro de candidatos se le agregan las columnas de fuera de muestra: «Forma |
  Ajuste en muestra | EC fuera de muestra | Error medio por mes (pp) | PD actual | Prueba de
  diferencia contra la usada (estadístico, p) | Acierta más que la usada». Y en el cierre: «`<k>` de
  `<n>` alternativas aciertan más fuera de muestra; la desplegada queda en el puesto `<r>` por error
  y en el puesto `<q>` de `<n>` por nivel de PD, de mayor a menor, de modo que la elección `<es|no
  es>` la prudente del catálogo.»
- **A favor** — la transformación desplegada daba la 2.ª PD más alta de 16: la prueba habría
  confirmado la elección por prudencia.
- **Control** — manual.

### PM-05 · Al estrés de la variable macro agrega un escenario de mora alta sin la macro y uno que combine los riesgos ya declarados

- **Falló** — la prueba de estrés mueve solo el factor de ciclo, con siete valores, y la cadena
  responde acotada por su propio tope; el documento no muestra qué pasa si la mora sube por otra
  causa —en 2019 la mora de clean fue 14.82% con inflación de 2.15%, y en 18 de 58 meses la mora
  superó la PD máxima que el modelo puede entregar, 14.15%, descontando el azar— ni qué pasa si
  varios riesgos ya declarados ocurren juntos: combinando inflación alta, nivel propio para castigo
  previo y el peso de dirty en su tope, la PD de la cartera pasa de 13.84% a 21.13%. *(doc págs.
  78-79, §11.5 y Cuadro 44, y L-26, pág. 86; `grep -ci "combinad\|conjunto\|simultane"` = 0)*
- **Detecta** — (1) el grep de arriba en el capítulo de sensibilidad: todo escenario de una sola
  palanca; (2) lista las limitaciones que declaran un efecto cuantificado por separado y verifica que
  exista **al menos un escenario que las encienda a la vez**; (3) compara la PD máxima que la cadena
  puede entregar contra el máximo histórico de la mora de la misma población — si la historia lo
  supera, hace falta el escenario sin macro.
- **Escribe** — dos filas nuevas en el cuadro de escenarios. «Mora alta sin inflación: en `<periodo>`
  la mora de la capa fue `<X>`% con la variable macro en `<y>`%, cuando la PD máxima que la cadena
  entrega es `<Z>`%; en `<k>` de `<n>` meses la mora superó `<Z>`% descontando el azar. La cadena no
  cubre ese escenario por construcción (`<limitación>`).» «Escenario combinado: `<palanca 1>` +
  `<palanca 2>` + `<palanca 3>`, cada una ya declarada en `<L-xx>`; PD de la cartera `<A>`% → `<B>`%,
  es decir `<a>` → `<b>` malos por cada 1,000 altas.»
- **Control** — manual. Qué palancas entran al escenario combinado y en qué magnitud **se pregunta**:
  un escenario inventado es peor que ninguno.

---

# Familia 7 · Consistencia interna del texto (2)

### PM-03.1 · Toda cifra de recuento que se repita se cuenta una vez y se escribe igual en todas partes

- **Falló** — la caja de la decisión de la variable del ciclo dice que el resultado es el mismo que
  sostienen «las otras tres carteras de la familia», mientras el resto del documento dice
  correctamente que son 2 de 4 los productos que usan una macro: una sola frase contradice a las
  demás, y es la que cierra la decisión. *(doc pág. 36, D-20, frente a pág. 28, §4.1, pág. 46, D-10 y
  pág. 99: «2 de 4» en 4 lugares, «otras tres carteras» en 1)*
- **Detecta** — `grep -noE "\b(otras? (dos|tres|cuatro)|[0-9]+ de [0-9]+|los (cuatro|4) productos)\b"`,
  agrupa por objeto contado y **exige un solo valor por objeto**.
- **Escribe** — fija el recuento una sola vez en un cuadro de la familia —«Productos de la familia: 4.
  Con término de ciclo: 2. Que comparten esta variable: 2»— y en toda otra mención escribe el número
  con la misma forma y una referencia a esa sección: «el mismo resultado que sostiene el otro producto
  de la familia que lleva término de ciclo (2 de 4, `<sección>`)».
- **Control** — manual.

### PM-03.2 · Al resumir una cifra en una caja de decisión o en una limitación, copia el estadístico exacto, no lo aproximes a un solo número

- **Falló** — la sección mide que la correlación máxima que el propio barrido alcanza por azar
  «promedia 0.80 y llega a 0.88», y tanto la caja de la decisión como la limitación lo resumen como
  «hasta 0.80» y «por debajo de 0.80»: el resumen convierte una media en un máximo y pierde el máximo
  real. *(doc pág. 34 frente a pág. 36, D-20 y L-27, pág. 87)*
- **Detecta** — por cada cifra citada en una caja de decisión o en una limitación, grep del valor en
  el cuerpo y compara el calificativo que la acompaña (media / mediana / máximo / percentil / rango).
  **Regla dura: una caja no puede usar «hasta» ni «como máximo» sobre un valor que el cuerpo califica
  como promedio.**
- **Escribe** — la misma frase, copiada del cuerpo a la caja: «una permutación que conserva la
  estructura temporal de la serie alcanza por azar correlaciones que promedian `<0.80>` y llegan a
  `<0.88>`: `<716>` de las `<748>` sobrevivientes quedan por debajo de ese promedio».
- **Control** — manual. `c_parametros_coherentes` solo ve magnitudes de `cadena.json`, no
  calificativos.

---

## La autoprueba

```
python -I scripts/autoprueba.py --doc <volcado del documento observado> --trabajo <dir del inventario>
```

Corre `lint_doc.py` contra el documento de referencia y exige que **cuatro controles den FALLA**:

| Control que debe fallar | Causa raíz |
|---|---|
| `criterios del Manual citados` | 0 apariciones de `C-01`…`C-16`; origen de 7 de las 9 observaciones |
| `Ficha Tecnica` | la entrega no lleva la Ficha que exige el Manual en su §5.4 |
| `artefactos nombrados` | 0 archivos `.py` o `.sql` nombrados; origen de las discrepancias texto-entrega |
| `metrica sin formula` | el Gini se publica cuatro veces y nunca se define; su cálculo estaba mal |

Son cuatro controles para tres causas raíz: la primera tiene dos caras —no citar los criterios y no
llevar la Ficha— y cada una se comprueba por separado.

Por qué importa esta regresión:

- **El documento observado es el único banco de pruebas etiquetado que existe.** Sabemos exactamente
  qué le encontró Validación, así que es el único texto sobre el que un PASS o un FALLA se puede
  juzgar. Sobre un documento nuevo, un PASS no distingue «está bien» de «el control no mira».
- **Un control que nunca ha fallado no es un control: es una decoración.** Las expresiones regulares
  de `lint_doc.py` son frágiles por construcción —tildes, entidades HTML, cajas partidas en dos
  líneas— y un retoque inocente puede dejar un control mudo sin cambiar su nombre en el informe.
- **Es la red del propio skill.** Lo que el linter deja pasar lo tiene que ver el redactor a mano, y
  la mitad del catálogo ya depende de eso. Si además el linter se degrada en silencio, el documento
  sale con las mismas nueve observaciones y nadie se entera hasta la respuesta de Validación.

Dos reglas de mantenimiento:

1. La autoprueba corre **antes** de confiar en un PASS sobre cualquier documento, no después.
2. `ESPERADAS` hace coincidencia exacta con el nombre del control tal como sale en `lint.txt`. Si se
   renombra un control en `lint_doc.py`, se actualiza `ESPERADAS` en el mismo cambio, o la autoprueba
   dirá `NO DETECTA` sobre un control sano.

Las fallas adicionales que la autoprueba imprime no son ruido: se revisan una a una y se decide si
son reales o falsos positivos del control. Si un falso positivo se repite, se afina el control y se
dice que se afinó (P8, pregunta 22 de `references/preguntas.md`).

## Lo que este catálogo no deja verificado

Tres huecos del propio digesto. Se declaran aquí para que nadie los cite como si estuvieran
comprobados:

| Hueco | Consecuencia operativa |
|---|---|
| Las notas de las figuras no se pudieron leer: en la extracción de texto solo queda el pie | ningún control sobre notas de figura es mecánico; se revisan mirando la figura |
| El Manual de Validación y el documento de Lineamientos no estaban disponibles | las cifras que vienen de ellos —umbrales de Monitoreo de R-08, rojo del lineamiento de R-06— **se preguntan con su origen**; no se escriben como «según el Manual» |
| Los archivos de código no estaban: las líneas citadas son las que declaró el validador | cada grep de detección se vuelve a correr sobre el `.zip` real antes de dar una regla por pasada |

## Lo que el validador confirmó a favor del modelo

Seis hallazgos salieron a favor, y documentarlos habría cerrado su observación sin cambiar nada del
modelo: la pendiente solo-IBK tras separar el quiebre (0.033 contra 0.0370 desplegada), el error del
Gini que no mueve ninguna PD, la carga 2.0 que acierta más que 1.0 dentro y fuera de la ventana, la
transformación desplegada que da la 2.ª PD más alta de 16, la regla de inferidos con efecto máximo
de −0.47 pp, y la senda alternativa de inflación que casi no mueve la PD actual.

**La medición que falta no es neutra: se presume en contra.** Por eso cada regla de la familia 6
termina en una pregunta al calibrador y no en un silencio.
