# Limitaciones — Calibración PD de admisión, TC No Bancarizado

Registro de limitaciones del modelo de calibración. Cada una lleva **magnitud medida**,
no adjetivo: una limitación sin número no se puede priorizar ni cerrar.

Reproducible con `python Programas/analisis/valida_e2e.py`, que escribe
`Resultados/json/validacion_e2e.json`. Última corrida: **21 OK · 6 reparo · 3 nota**.

Estados: **ABIERTA** (requiere firma) · **DECLARADA** (es una propiedad, se documenta y no se
arregla) · **CERRADA**.

---

## A · Marco y método

### A1 · λ = 1 es una restricción que muerde, no una estimación — ABIERTA
El marco Vasicek exige λ ∈ (0,1] y el pipeline aplica λ = 1. El MLE pide bastante más, y el
IC95 excluye 1 **en las tres ventanas**, incluso corrigiendo la SE por sobredispersión:

| ventana | n | λ | IC95 corregido |
|---|---|---|---|
| completa 202303–202506 | 28 | 2,60 | [1,72 – 3,47] |
| pre-quiebre 202303–202410 | 20 | 2,61 | [1,91 – 3,31] |
| post-quiebre 202411–202506 | 8 | 2,05 | [1,18 – 2,92] |

Aplicar λ = 2,6 equivaldría a un ρ efectivo de 22,4% contra el 4,1% de referencia Basilea
para retail revolvente: no es admisible. **Consecuencia real: el ajuste PIT es sistemáticamente
más débil que la sensibilidad al ciclo que muestra el dato.**

*Evidencia:* `valida_e2e.py` bloque C. La varianza mensual observada de la RD es 18× la
binomial, así que la SE de `lambda_mle_binomial.json` está subestimada ×7,4.

**Firma pendiente:** declarar λ = 1 como restricción del marco. Y corregir
`lambda_mle_binomial.json`, que hoy publica IC95 [2,479 – 2,713] con una SE que asume
independencia entre deudores — justo lo que el modelo de factor niega. Quien abra ese archivo
sin contexto va a leer «modelo mal especificado».

### A2 · ρ usa el piso, no el valor medido — DECLARADA
Medido por momentos sobre 71 meses: **0,0244**. Piso aplicado: **0,0332**, `floor_applied = true`.
El piso **liga**: es el ρ que efectivamente corre, no una salvaguarda inerte.

### A2b · El piso de ρ no es regulatorio, y viene de otro producto — ABIERTA
`config.py:286` lo declara como `RHO_FLOOR = 0.0332` bajo el rótulo
`# --- Basel IRB retail rho floor ---`, y los gráficos lo etiquetan *«Floor Basel retail»*. Eso
induce a leerlo como una restricción normativa. **No lo es.**

**De dónde sale realmente.** La derivación no está en este producto: está en
`Comportamental BN - Validación/outputs/DICCIONARIO_COEFICIENTES.md`, que lo clasifica como
*«ELECCION verificada … piso de seguridad»* y lo deriva como *«R(PD) IRB 'other retail' Basilea a
PD~10-13%»*. Verificado: la curva de otros minoristas de Basilea
—`R = 0,03·w(PD) + 0,16·(1−w(PD))`, con `w(PD) = (1−e^(−35·PD))/(1−e^(−35))`— vale **0,0332
exactamente en PD = 10,584%**. La aritmética cuadra; la banda «~10-13%» no fija el número
(10% da 0,0339 · 13% da 0,0314) y nada documenta por qué ese punto.

**La banda «~10-13%» no sale de Basilea.** Verificado contra el texto del BIS (Marco de Basilea,
CRE31, versión en vigor 2023-01-01): las tres funciones minoristas son **31.14** hipotecario
residencial, **31.15** QRRE y **31.16** otros minoristas, y 31.16 aplica su fórmula a *todas* las
exposiciones minoristas no incumplidas, **sin ningún corte por PD**. La fórmula es continua en PD
sobre (0,1); no existe en la norma una banda de 10-13% ni nada parecido.

La banda es una **descripción escrita a posteriori** en el diccionario del producto de origen,
para decir dónde cae el 0,0332 sobre la curva. Describe, no prescribe — y describe con holgura:
la curva vale 0,0339 en PD 10% y 0,0314 en PD 13%, o sea la banda abarca 25 bps de correlación.

**Lo único que Basilea sí llama «floor» en minoristas es un piso de PD, en puntos básicos:** 0,10%
para QRRE revolvers y 0,05% para el resto de minoristas (CRR III art. 163 lo replica igual). Es un
piso sobre el **insumo PD**, no sobre la correlación, y está tres órdenes de magnitud lejos de
«10-13%».

> **Hipótesis sobre el origen del error, no verificada:** el mínimo asintótico de la curva de otros
> minoristas es **0,03** (3% de correlación) y el piso de PD de Basilea II era **0,03%** (3 puntos
> básicos). Dos objetos distintos que se escriben casi igual. No hay evidencia de que ésa fuera la
> confusión; se anota porque explicaría el rótulo «floor».

**Por qué no es un piso regulatorio, en tres puntos.**

1. El mínimo real de esa curva es **0,030** (asintótico, PD→1). 0,0332 no es el mínimo de nada:
   es la curva evaluada en un punto elegido.
2. El propio diccionario de origen lo llama **elección** y **salvaguarda**, no requerimiento.
3. La **SBS no aplica IRB**: Perú está en método estándar, donde no hay correlación de activos
   exigida para calibrar una PD. La fórmula de Basilea entra como referencia —legítimo— pero no
   como norma vinculante.

**Y la clase de exposición no es la que corresponde.** Una tarjeta de crédito revolvente es el
caso típico de **minorista revolvente elegible (QRRE)**, cuya correlación en Basilea es **0,04
fija**, no la curva de otros minoristas. Si se quiere anclar en Basilea, el número de referencia
para este producto es 0,04 —sujeto a los criterios de elegibilidad— y no 0,0332.

**Dato que lo subraya:** el propio pipeline ya calcula el número auto-consistente y no lo usa.
`pit_transformation.json` guarda `rho_basel_ref = 0,041284`, que es exactamente esa misma curva
evaluada en el ancla LRA de **este** producto (6,98%).

**El salto entre productos es el punto de fondo.** En el Comportamental BN el piso **no ligaba**
—los tres segmentos midieron 0,0752 / 0,0372 / 0,0361, todos por encima, y el diccionario lo dice
textual: *«el floor Basilea 0.0332 NO liga: es salvaguarda, no el valor usado»*—. Acá sí liga. Un
número diseñado como red de seguridad inerte en un producto es el parámetro operativo en otro, y
cruzó sin que nadie re-derivara su validez para esta cartera.

**Impacto medido** sobre la cadena `PD_PIT = Φ((z − √ρ·λ·F)/√(1−ρ))`, a una PD de 7,5%:

| ρ | origen | PD_PIT con F = −0,5 / 0 / +0,5 | rango |
|---|---|---|---|
| 0,0244 | medido por momentos | 8,405% · 7,250% · 6,221% | 2,18 pp |
| **0,0332** | **el piso, vigente** | 8,513% · 7,159% · 5,977% | **2,54 pp** |
| 0,0400 | QRRE Basilea | 8,579% · 7,089% · 5,806% | 2,77 pp |
| 0,0413 | otros minoristas al ancla | 8,590% · 7,075% · 5,775% | 2,82 pp |

El piso hace el modelo **más cíclico** que el dato medido, lo cual es conservador en amplitud.
Pero también sube `1/√(1−ρ)`, o sea la **dispersión** — y la sobre-dispersión es justamente el
problema abierto de este producto ([B1]). En ese eje el piso empuja en la dirección equivocada, y
subirlo a 0,04 o 0,0413 lo empujaría más.

**Nota sobre los ρ por nodo.** N1 0,0545 · N2 0,0373 · N3 0,0401 quedan todos sobre el piso, pero
**no son comparables con el global**: se estiman sobre 29, 53 y 65 meses contra los 71 del global.
No se puede concluir de ahí que el global esté subestimado.

**El 4to decimal no es reproducible, y no importa.** No es la curva evaluada en el ancla de
ningún producto: ni las del origen —PASIVERO 10,765% → 0,0330 · NATURAL 16,727% → 0,0304 ·
JURIDICA 15,817% → 0,0305— ni la de éste (6,98% → 0,0413). La PD que generó el 0,0332 exacto no
quedó registrada en ninguna parte. Pero la materialidad está en otro dígito:

| cambio | mueve el rango del ciclo | lectura |
|---|---|---|
| 0,0330 → 0,0332 (el 4to decimal) | 0,7 bps | intrazable e **inmaterial** |
| 0,0332 → 0,0400 (QRRE, el 2do) | 23,7 bps | **ahí está la decisión** |

La discusión no es si el número está bien tipeado —lo está, y viaja íntegro de `config.py:286` a
`vasicek_rho.json`—. Es si la clase de exposición correcta da 0,033 o 0,040.

**Lo que hay que resolver antes de firmar:** o se re-deriva el piso para esta cartera y esta clase
de exposición, o se baja a decir lo que es —una salvaguarda elegida— y se saca el rótulo *«Basel
retail floor»* del código y de los gráficos, que es lo que lo hace leer como norma.

### A3 · El 36% de los meses del factor macro están topeados — DECLARADA
14 de 39 meses pegan contra el cap del percentil 95 (coincide con lo declarado en
`pit_transformation.json`). Los 6 meses de **202508 a 202601 están clavados en el techo**
+0,2705 y 202605 cae a −0,2798: el tramo proyectado no tiene variación propia, es una meseta
seguida de un salto. Toda lectura del factor macro hacia adelante debe decirlo.

---

## B · Ancla, ventana y población

### B1 · El quiebre de régimen de 202411 no está explicado — ABIERTA
La RD del clean cae de ~9–11% a ~5–6% y se queda ahí. Por año: 2022 15,84% · 2023 14,22% ·
2024 9,98% · 2025 5,47%. Afecta directamente a la LRA: sobre la ventana completa el nivel
queda muy por encima del régimen actual, y por eso se usa la LRA **estandarizada** (6,98%) en
lugar de la cruda de 53 meses (11,64%) — una brecha de 4,66 pp.

*Evidencia:* `src/config.py` pendiente 2; `lra.json`.

**Firma pendiente:** restringir o no el ajuste al post-escalón es una decisión, no un default.

### B2 · Solo 8 meses de régimen vigente — DECLARADA
La ventana 202411–202506 tiene 20 348 registros maduros. Todo lo que se concluya sobre el
régimen actual descansa sobre eso, y por eso los IC de Jeffreys son anchos (ver D1).

### B3 · El target se mide por entidad, no por cliente — ABIERTA
El nuestro se mide en la entidad del alta; Visión Cliente lo mide a nivel cliente. Medido
sobre 1,65M registros en las 5 entidades: la brecha es **+0,64 a +0,80 pp**, y en el régimen
post-escalón de IBK vale **+0,72 pp = +13,1% relativo**. Si la calibración se compara contra
Visión Cliente, el ancla se mueve.

*Evidencia:* `src/config.py` pendiente 3.

### B4 · Corte de edad sin resolver — ABIERTA
El script recibido ejecuta `between 21 and 50`; el resumen firmado dice 21–75 y el build
implementa eso. La franja 51–75 está en discusión.

*Evidencia:* `src/config.py` pendiente 4.

---

## C · Segmentación y drivers

### C1 · La categoría nula del arquetipo no tiene ancla y está confundida con el calendario — ABIERTA
`lra_by_driver['seg_arq_salud']` tiene **6 celdas** (A–F). Hay **25 349 filas de Z1 (24,5%)**
con arquetipo nulo y sin ancla LRA. El RMSE y el max_gap que decidieron incluir el driver
recorren solo las celdas con ancla: **esas filas nunca se evaluaron**, y son las de RD más alta
(15,28% contra 5–13% del resto).

`seg_arq_salud` no existe antes de 202307, así que la nula coincide exactamente con los cuatro
primeros meses de la ventana. **No se separa con más datos.**

**Firma pendiente:** o se acorta el ajuste a 202307+ y se pierde ese 24,5%, o se declara que la
categoría nula es un efecto de calendario y no un segmento.

### C2 · El driver corrige la celda más grande, no la desalineada — DECLARADA
`DUMMY_REF = {'seg_arq_salud': 'C'}` mapea **un único** valor por driver y la indicadora se arma
como `columna == 'C'`. El comentario del `config.py` dice por qué es C: *"C es la celda más
grande de Z1"*. O sea, la celda se eligió por **tamaño**, no por brecha, y el optimizador nunca
la eligió: recibe cuál corregir y sólo estima cuánto.

Medido re-optimizando el objetivo del paso 06 celda por celda, sobre la ventana de anclaje
202411+ (20.348 filas, **100% maduras**), con `delta_0` re-ajustado en cada escenario:

| indicadora en | δ₀ | β | RMSE vs ancla | peor celda | RMSE vs mora obs. |
|---|---|---|---|---|---|
| (sin driver)  | 0,17440 | —        | 86,6 | 194,3 | 76,2 |
| A             | 0,18092 | −0,06589 | 83,9 | 185,2 | 85,0 |
| B             | 0,18788 | −0,11971 | 75,2 | 175,4 | 83,0 |
| **C (vigente)** | **0,18271** | **−0,03656** | **85,2** | **182,7** | **74,1** |
| D             | 0,17738 | −0,02961 | 85,5 | 190,2 | 71,0 |
| E             | 0,17328 | +0,00621 | 86,6 | 195,9 | 76,1 |
| F             | 0,13679 | +0,13565 | 49,7 |  86,3 | 75,3 |
| B..F (5 dummies) | 0,11225 | varios | 34,0 | 47,1 | 84,0 |

En bps. La celda desalineada es **F** (−194,3 bps sin driver); C está a −8,6. Por eso el driver
sobre C es **casi inerte contra el ancla**: baja el RMSE de 86,6 a 85,2, y la peor celda de
194,3 a 182,7 — sigue al triple de la tolerancia de ±50 bps que el propio paso imprime.

Los coeficientes publicados están levemente sub-convergidos: re-arrancando el optimizador desde
ellos converge al mismo óptimo con diferencia 1,5e-09, y el óptimo es δ₀ = 0,18271485 /
β = −0,03656291 contra los desplegados 0,18236761 / −0,03501742. No se re-ancla: los
coeficientes ya se aprendieron.

### C2b · El eje está sustentado; la comparación entre candidatos se cerró post-hoc — DECLARADA
**De dónde viene.** Todo el sustento documental del arquetipo es una línea de
`Recibidos/Consideraciones/tablas.txt`:

> *"Probar este driver adicional — `e_perm_aws.t_inca_sa` (usar rezago -2 si o si) (encontrar
> clusters etc para ver si es válido añadirlo como driver)"*

O sea: el propietario pidió **probarlo**, dejando la validez explícitamente abierta. El rezago −2
se respetó (`30_drivers.sql`, `cod_mes = M-2`).

**Lo que sí está sustentado.** El selector del paso 06 corrió y disparó sin ambigüedad: sobre
`pd_ttc`, todo Z1, el arquetipo da **RMSE ponderado 81,4 bps** contra el umbral de 30 y
**max_gap 166,7** contra la tolerancia de 50. No queda al filo, así que la advertencia de
`config.py:296` —el umbral de 30 bps se heredó del pipeline original y no se re-derivó para este
producto— no muerde aquí. Como referencia, el **nodo**, que es el eje primario ya aceptado, da
109,5 / 131,0 con el mismo criterio: el arquetipo no está peor anclado que él.

**Lo que no está sustentado, y son tres cosas.**

1. **La "selección secuencial greedy" tiene un solo candidato.** `CANDIDATE_DRIVERS =
   ['seg_arq_salud']`. Es una compuerta de pase/no-pase sobre un eje ya elegido, no una selección
   entre alternativas. Y `30_drivers.sql` trae **cuatro** columnas de `t_inca_sa`: tres se
   descartaron antes de que el selector existiera, sin medición registrada — `lra_by_driver` ni
   siquiera les calculó ancla. Medidas ahora, ventana 202411+, cohortes maduras, con el **nivel
   global descontado** (lo que un `delta_0` no puede arreglar):

   | variable de `t_inca_sa` | celdas | apertura RD | RMSEw centrado | peor celda |
   |---|---|---|---|---|
   | **`seg_arq_salud`** (el elegido) | 6 | 1,88× | **43,1** | 66,8 |
   | `var_cuali_far_rubrofrec_9m_v3` | 4 | 2,05× | 42,2 | **148,4** |
   | `flg_hosp_12m` | 2 | 1,27× | 30,6 | 90,1 |
   | `region_12m_prio` | 4 | 1,82× | 14,2 | 22,1 |

   El arquetipo gana por RMSE, pero empata con el rubro de farmacia (42,2 vs 43,1) y **pierde por
   peor celda**, que es el otro criterio que el propio paso usa: `PROD_GENERICO_ADM` queda a
   −148 bps. Con `n` = 954 esa celda es ruidosa, pero el punto es que nadie la midió antes de
   descartarla. `region_12m_prio` no habría pasado ningún umbral: el score ya la absorbe.

2. **La compuerta dispara por F y el coeficiente actúa sobre C.** El `max_gap` de 166,7 que
   admite el eje **es la celda F**. `DUMMY_REF` corrige C, elegida por tamaño. La evidencia que
   admite el eje y el parámetro que actúa sobre él apuntan a celdas distintas. Ver [C2].

3. **El selector y el ajuste no miran la misma población.** El selector recorre todo Z1 sin
   filtrar la ventana de anclaje; la optimización sí la filtra. El mismo estadístico da 81,4 bps
   sobre Z1 y 248,1 sobre la ventana. No invalida la decisión —la compuerta dispara en las dos—
   pero el número que se imprime como sustento no es el de la población donde se ajusta.

**Estado.** El punto 1 queda **cerrado por la tabla de arriba**: la comparación existe y confirma
la elección. Se declara la debilidad de su naturaleza: es una medición **post-hoc**, hecha después
de que los coeficientes se aprendieron, no una comparación pre-declarada. Confirma en vez de
contradecir, así que no obliga a re-anclar nada. Los puntos 2 y 3 siguen abiertos y se tratan en
[C2] y [C4].

### C3 · Fuera de IBK la calibración es extrapolación — DECLARADA
No hay forma de calibrar distinto por entidad: en producción no se puede diferenciar. Es
defendible porque la regla y las cuatro fuentes del nodo son gobernadas y se leen igual para
todos, con el mismo rezago. Lo que cambia es la **cobertura**: entre 55% y 63% de los clientes
de otras entidades no aparecen en ninguna de las tres fuentes de comportamiento, así que a
ellos el nodo se les arma desde la ausencia y caen en N3.

Se reporta, no se corrige: `ctrl_nodo_n_fuentes` y `ctrl_nodo_observado` viajan en la tabla
`scr_`.

### C4 · El ancla y la mora del régimen no coinciden sobre el eje del arquetipo — ABIERTA
Es la razón de fondo por la que apuntar el driver a la celda desalineada **no** es una mejora, y
es la misma sobre-dispersión de [B1] leída sobre este eje.

| celda | ancla re-escalada | mora observada 202411+ |
|---|---|---|
| A |  4,315% | 4,108% |
| B |  4,777% | 4,208% |
| C |  6,633% | 4,572% |
| D |  7,402% | 5,593% |
| E |  8,945% | 7,241% |
| F | 10,574% | 7,740% |

El ancla abre 2,45× entre A y F. El régimen vigente abre 1,88×. Ese es todo el problema: la
indicadora sobre F cierra la brecha contra el ancla (RMSE 86,6 → 49,7) pero **rompe** el ajuste
contra la mora en esa misma celda (+1,8 → +137,6 bps), y con las cinco indicadoras el ancla
queda dentro de tolerancia (peor celda 47,1) al costo del peor ajuste a la mora de todos los
escenarios (84,0). Perseguir el ancla más fuerte empeora la realidad medida.

Consecuencia para la decisión: **el driver sobre C no se quita y no se mueve**. No porque haga
mucho —hace poco— sino porque es la única de las siete configuraciones que mejora las dos
métricas a la vez, aunque sea marginalmente (ancla 86,6 → 85,2, mora 76,2 → 74,1). Mover la
indicadora a F o abrirla a cinco es optimizar contra un ancla que el régimen ya no valida.

El arquetipo **sí** ordena riesgo: la mora observada es monótona A < B < C < D < E < F. Pero el
score ya la ordena igual (`pd_raw` va de 6,32% a 10,52% en el mismo orden, correlación 0,93 por
celda), así que el arquetipo no agrega separación — agrega, si acaso, nivel por celda. El Gini
se mueve +0,00162 y cambia de grupo el 3,31% de la base.

### C5 · No hay argumento de admisibilidad para el uso de datos de salud — ABIERTA
Las cuatro variables de `t_inca_sa` son comportamiento en salud: arquetipo, rubro de farmacia
(genérico / marca / nutricional), atención en clínica. Ningún documento de la entrega argumenta
su admisibilidad en un modelo de PD de **admisión**.

Se pidió por escrito (`Recibidos/Consideraciones/tablas.txt`) y se usó como se pidió, con el
rezago exigido. Pero el expediente no contiene el argumento, y es la primera pregunta que
levanta un eje construido sobre conducta sanitaria en una decisión de otorgamiento. No es un
hueco de medición: no se cierra con datos.

---

## D · Grupos y apetito

### D1 · El criterio de aceptación no sobrevive al OOT — ABIERTA
La opción B se eligió con el criterio «apetito dentro del IC95 de Jeffreys de la RD observada».
Se cumple en 4 de 5 grupos en la ventana de ajuste y en **2 de 5** al sumar los dos meses OOT
—no porque la RD cambie, sino porque más datos angostan el intervalo:

| G | apetito | RD ajuste | IC95 ajuste | RD +OOT | IC95 +OOT | |
|---|---|---|---|---|---|---|
| G1 | 1,9% | 1,90% | [1,58 – 2,28] | 1,87% | [1,58 – 2,20] | dentro |
| G2 | 4,6% | 4,61% | [3,64 – 5,75] | 4,63% | [3,76 – 5,63] | dentro |
| G3 | 7,6% | 6,19% | [5,40 – 7,06] | 6,14% | [5,44 – 6,91] | **fuera siempre, 69 bps** |
| G4 | 9,4% | 8,45% | [7,39 – 9,61] | 8,23% | [7,31 – 9,23] | **se cae, 17 bps** |
| G5 | 11,8% | 10,55% | [9,35 – 11,85] | 10,48% | [9,42 – 11,62] | **se cae, 18 bps** |

La nota de `puntos_corte_final.json` —«11,8% dentro del IC de G5»— es cierta en ajuste y falsa
en ajuste+OOT.

**Firma pendiente:** mover el apetito de G3, o declarar que el criterio se evalúa solo en la
ventana de ajuste. G4 y G5 se caen por menos de 20 bps, que es discutible; G3 nunca cumplió.

### D2 · El apetito de G5 tiene techo estructural — DECLARADA
11,8% no se alcanza de forma puntual en ninguna configuración con curvas que no se crucen:
techo medido ≈ 10,9%. La razón es estructural — el salto de apetito G4→G5 es de 2,4 pp
mientras el error estándar mensual de la RD por grupo es de 1,5 a 2,5 pp, o sea que los
escalones de la escalera son más chicos que el ruido.

### D3 · La mayor parte de la desalineación entre grupos no es corregible por calibración — DECLARADA
El Gini del score cayó de 0,5419 a 0,3830 en el quiebre de 202411 (IBK cortó 38% del volumen
mientras el mercado crecía 36%; el Gini cayó solo en IBK). Restricción de rango explica ~0,04
y la selección el resto: donde el volumen quedó intacto (G1–G3) el Gini cayó solo 0,027.

Medido: **solo ~17% del desalineamiento entre grupos se cierra con calibración** (178 → 148 bps
al corregir nivel y pendiente). Y una corrección por grupo es matemáticamente incompatible con
la monotonía para bandas contiguas de score.

Ya descartado con medición: cambiar de calibrador (betacal/Platt/isotónica/binning empatan,
bootstrap IC95 cruza cero), mover λ, mover el ancla LRA (tres probadas, dejan la pendiente en
0,77–0,85: el ancla mueve el nivel, no la apertura) y sumar la población dirty (sobreestimada,
EC +52%, diluye).

---

## E · Gobierno y auditabilidad

### E1 · No consta si el MoC se aplicó en la corrida entregada — ABIERTA
El MoC sigue EBA/GL/2017/16 con la categoría C sola: **N2 +21,8 bps**, N1 y N3 en cero,
ponderado 5,95 bps. `MOC_ENABLED` viene en 1 y el paso 06 tiene el código que lo suma al ancla,
pero **`pit_transformation.json` no trae ningún campo `moc_*`** y los artefactos no alcanzan
para deducirlo.

Impacto acotado: el MoC global es 0 bps por construcción, así que el nivel global no se mueve;
solo cambia la posición relativa de N2.

**Firma pendiente:** que el paso 06 escriba `moc_aplicado` en su JSON. Es una línea, y sin ella
la corrida no es auditable en un punto que el regulador sí mira.

### E2 · La tabla `scr_` todavía no está construida — ABIERTA
El SQL de producción quedó verificado estáticamente: parsea con dialecto Athena, sus 20
columnas existen en el CTAS del `ds_`, los 9 coeficientes BetaCal + 3 corrimientos probit +
delta_0 + driver + 39 valores de F son idénticos a los JSON (dif máx 4,5e−11), las 20 ramas del
nodo reproducen `nodo_final` sin discrepancias y la monotonía se verificó sobre 234
combinaciones × 4 000 puntos.

Falta lo que solo se puede cerrar corriendo: reconciliación de filas, cobertura por entidad y
réplica del nodo sobre las 13,5M filas. Correr `proyectos/tcnobank/sql_val_scr`.

---

## Lo que la calibración **sí** garantiza

Verificado con medición, no por construcción:

- La cadena `pd_raw → BetaCal(nodo) → corrimiento probit → delta_0 + driver → Vasicek PIT`
  reproduce el parquet con diferencia máxima **5,1e−09** sobre 143 298 filas.
- La BetaCal es **monótona** en los tres nodos (a ≥ 0, b ≥ 0) y el corrimiento probit cierra el
  nivel a la LRA de cada nodo con error de 1e−17.
- `flg_clean` reconcilia (99 + 1 + 0 = 1 690 263) y no existe el bucket 98.
- Los umbrales de la opción B son estrictamente decrecientes, **cero cruces mensuales** en
  G1–G5 sobre los 8 meses, todo grupo con ≥ 3% del volumen y R separado de G5 en **+3,02 pp**.
- El score está acotado a [293, 998] y es monótono en `pd_raw` fijando nodo, mes y driver.
