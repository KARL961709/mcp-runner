# Las diecinueve dudas que siempre aparecen

No son hipótesis. Salen de medir **siete calibraciones reales del equipo** —TC VC, EC VC, PP VC,
TC No Bank, Reenganche, Origen Bank BN y Comportamental BN— y encontrar que en cada una de estas
cosas **no hay un método común**, de modo que **no hay nada que el skill pueda dar por supuesto**.

Cada una es una pregunta obligatoria de P5. La evidencia medida va con la pregunta: es lo que
convence al calibrador de que la pregunta no es trámite.

> Donde abajo dice «no hay criterio», la respuesta del skill **nunca** es inventar uno. Se pregunta
> y se exige el origen de la respuesta. Regla cero.

---

## U01 · El ancla de nivel: cinco métodos incompatibles

Media agrupada por cuentas (TC VC, EC VC, PP VC) · media simple de las tasas mensuales (REE) ·
mediana de las mensuales en probit (Comportamental BN) · mediana reponderada por decil de score a
la mezcla del régimen vigente, que se aparta **466 pb** de la cruda (TC No Bank) · sin tasa de
largo plazo, anclada a los 10 meses recientes en 8 buckets (Origen Bank BN). La ventana diverge
tanto como el método.

**Se pregunta** la agregación y la ventana. **Y además se detecta cuál está implementada y se
contrasta con la declarada**: en PP VC las etiquetas del JSON están invertidas —la llave `lra`
guarda la media de mensuales y `rd_pool` la agrupada, y es esta última la que usa la cadena—.

## U02 · La carga de ciclo: en 6 de 6 el valor desplegado no coincide con su propio estimador

2.0 contra MLE 2.179 (TC VC) · 2.75 desplegado, 1.86 en el script, 2.0 en el tablero (EC VC) · 1.0
por una regla, con el MLE citado como 0.33, 0.36 y 0.68 en tres documentos (PP VC) · 1.0 contra un
MLE de 2.7659 que rechaza λ=1 con p=4.6e-182 (TC No Bank) · 1.00 con MLE de −0.373, fuera del
dominio admisible (REE) · 1.0 con MLE>1 no adoptado (Comportamental BN).

**Se pregunta** cuál entró a producción y, si λ cambió después de resolver los desplazamientos de
nivel, **si se volvió a correr el anclaje**: los deltas solo valen para el λ con el que se
resolvieron.

## U03 · El piso de ρ = 0.0332

Rotulado «piso Basilea IRB retail» en cuatro calibraciones —y hasta en 10 archivos de una sola—
**sin derivación ni cita normativa**, y no corresponde a ningún coeficiente del IRB retail (0.04
QRRE, 0.03–0.16 other retail). En las cuatro liga, así que el ρ desplegado es convención, no
medición. Las dos del Banco de la Nación hacen lo contrario: evalúan la función regulatoria en la
tasa de la celda y su piso no liga.

**Se pregunta** la fuente real. Mientras no la haya, **se documenta como elección, no como regla**.

## U04 · La forma funcional no entra en el vocabulario

Seis son Vasicek —con dos convenciones de signo distintas para el término macro— y una no lo es:
logit aditivo con residuo de árboles más un Platt sobre buckets. Dos son macro por celda **y**
varias a la vez. En una, ρ, λ y la PD sin macro sencillamente no aplican.

**Se transcribe la ecuación del SQL**, no se elige plantilla. Y hace falta distinguir «no aplica»
de «no determinado»: no son lo mismo.

## U05 · El margen de conservadurismo: cinco estados y uno roto

Aplicado y auditable (Comportamental BN) · aplicado pero invisible en el artefacto, solo deducible
por aritmética (TC No Bank) · calculado y no aplicado (TC VC, PP VC) · cuantificado y rechazado por
decisión escrita (REE) · inexistente (EC VC, Origen Bank BN). El roto: PP VC declara que el recargo
de ~8% «se aplica aguas abajo en el motor ECL» y **en el expediente no existe ese artefacto**.

**Se pregunta** quién lo aplica, dónde, y si existe el artefacto que lo aplica.

## U06 · El mes congelado de la macro

TC VC declara un factor único de 0.0332973095 —el de 202609— mientras el SQL hace `LEFT JOIN` por
`codmes` y aplica el del mes de cada fila: no congela nada. REE sí congela y mide lo que cuesta el
rezago (+0.178 pp). Las otras cinco no tienen palanca: la senda va escrita literal hasta 202912.
`cod_mes_freeze` está en `null` en las cinco fichas que existen.

**Se pregunta siempre** y, si el expediente lo trae, se contrasta contra el SQL.

## U07 · Dos ganadores del calibrador en el mismo zip

En TC VC, EC VC y PP VC conviven **dos archivos de selección con reglas distintas y ganadores
distintos** (beta contra isotónica). En TC VC ningún candidato pasa la reja declarada, así que el
ganador sale de un respaldo.

**Se lee cuál consume el paso que fija la curva**, no cuál es más nuevo. Y se pregunta qué regla se
escribe en el documento: la declarada o la que se aplicó.

## U08 · Qué publica la cadena

TC VC declara en portada que publica PD PIT y PD TTC, y el SQL entregado escribe una sola columna ·
EC VC la calcula y no la despliega · REE sí la publica · TC No Bank no entrega ninguna. Y la
definición no es única: Φ(z) frente a Φ(z/√(1−ρ)) difieren materialmente con ρ = 0.0332.

**Se pregunta** si MLOps la exige y **con cuál de las dos definiciones**.

## U09 · El look-ahead liberado a propósito frente al que quedó

Origen Bank BN lo clasifica filtro por filtro y lo firma · TC VC lo declara, lo cuantifica y decide
dejarlo (el ancla sería 8.77% en vez de 8.38%) · Comportamental BN define el universo calibrable
con una marca que mira la ventana futura y lo describe sin calificarlo · PP VC clasifica como
limpio por insuficiencia **antes** de evaluar las marcas de historial, y la tasa de capa sucia se
desploma de ~3% a 0.25–0.48% justo donde eso empieza a dominar, sin aparecer en ninguno de sus
cuatro `.md`.

**Por cada filtro liberado se pregunta si la liberación fue decidida**, y se exige el efecto medido
sobre el ancla. La intención no se infiere.

## U10 · Dos calibraciones en el mismo zip

La entrega de REE contiene la v1 ejecutable (BetaCal por celda, macro MA6 rezago 5, mediana de 54
meses, margen de 47.5 pb) y la v2 documentada (Platt común, MA3 rezago 0, media de 21 meses, sin
margen). Quien abra el config creerá que la calibración es la vieja.

Regla de desempate propuesta: **manda el juego de parámetros que el artefacto desplegado
reproduce**. Si no se puede determinar, **el skill se detiene y pregunta**.

## U11 · La convención de agregación del error de calibración

Agregar antes de dividir (declarado solo en TC VC y REE) frente a promediar errores mensuales
frente a media de medias. Y hasta el signo cambia: (RD−PD)/PD contra PD/RD−1.

**Se pregunta una vez y se aplica en todo el documento**, rotulando cualquier cuadro que use otra.

## U12 · La materialidad mínima de la capa sucia

No hay criterio. En REE son 59 filas (0.045%), una sola en la ventana, con un delta de +0.407 e
IC95 [−0.450, +1.205] —indistinguible de cero—. En TC VC son 37,606 cuentas con mora 14.391%.

**El skill no fija el umbral.** Pregunta a partir de qué peso la capa pasa de «declarar y medir» a
«estimar un desplazamiento propio», y exige el origen de la respuesta. Sin esa respuesta, el
capítulo de la capa queda a juicio del redactor, y eso se dice.

## U13 · Identidad de la rama y del artefacto del score

En las cinco fichas que existen están en `null` la rama, el código de producto, la versión, el tipo
de cambio y las llaves. **El artefacto que produce la PD cruda no viaja en ninguna de las siete
entregas**, y en cuatro queda como candidato anotado. Sin eso no cierra la trazabilidad
score → calibración.

Solo lo responde el dueño del modelo o MLOps: se pregunta a ellos, no al calibrador.

## U14 · La definición de incumplimiento frente a la regulatoria

Ninguna de las siete demuestra que su objetivo coincida con la definición de default del regulador
ni con la de producción. El umbral tampoco es el mismo: **60 días en cuatro y 90 en dos**, y la
séptima lo tiene mal copiado.

Es requisito de firma y está abierto en todas. Hace falta el documento de definición de default del
banco y la reconciliación de la tasa.

## U15 · El responsable y la periodicidad del seguimiento

REE deja el responsable literalmente «POR DESIGNAR» y todo el bloque en estado PROPUESTO · TC No
Bank declara su multiplicador de bandas PROVISIONAL · EC VC y Origen Bank BN no definen seguimiento.

**No se inventa** ni el responsable, ni la frecuencia, ni el disparador de recalibración.

## U16 · El origen de los cortes de apetito

En PP VC se llaman «cortes del usuario» y no tienen sustento en la entrega; en REE cambiaron
después de escrito el documento.

**Se pregunta** si los cortes son parte de la calibración —y entonces un cambio obliga a reemitir
el documento— o un parámetro de Estrategias aguas abajo.

## U17 · Quién aprobó un ajuste que el propio análisis desaconseja

En EC VC el script de revisión concluye por escrito «VEREDICTO overlay: NO recomendable», mientras
la cabecera del CTAS desplegado afirma que corrige un sesgo de +30%, y el JSON que fija el ajuste
**no lo escribe ningún script del expediente**.

El skill no elige entre las dos versiones: **pide el acta o la decisión firmada**.

## U18 · Derivaciones que ningún zip contiene

El componente sistémico del margen fijado en 1.8% relativo sin derivación · el objetivo de +1.5% y
la banda [0.5%, 2.5%] que eligen el peso de un overlay · la admisibilidad del uso de datos de salud
en un modelo de **admisión**, pedida por escrito y usada, con el argumento ausente y marcado «no se
cierra con datos» · el peso real en producción de la celda residual, que en dos entregas no publica
ningún control.

Son preguntas al calibrador o al propietario, no al zip.

## U19 · Si el insumo fila a fila viaja

En una entrega el parquet de entrada figura como **excluido en su propio manifiesto**, de modo que
ningún script corre. En otra, el núcleo de evidencia apunta a dos rutas fuera de la entrega.

**La prueba de insumos ausentes se corre antes de redactar**, y se dice con claridad qué parte del
documento no se va a poder verificar. Redactar sobre cifras que no se pueden recalcular es cómo se
llega a publicar una métrica mal calculada.
