---
name: cacostat_doc_calibracion
description: >-
  Lleva al calibrador de Model Risk Management desde el .zip de una calibracion de PD —pipeline,
  scripts del insumo y archivos fuente— hasta el documento metodologico en PDF con el formato
  Interbank (HTML a PDF, NO LaTeX; maqueta cacostat_formato_doc_metodologico) y el zip de entrega
  con el codigo depurado, la Ficha Tecnica C-01..C-16 del Manual, la evidencia reproducible y los
  indices. Sirve a CUALQUIER modelo PD —admision o comportamental, con o sin capa dirty, con o sin
  panel de entidades, macro propia o heredada—: el documento es un nucleo mas modulos que se
  encienden segun lo que el expediente traiga. Empieza preguntando quien calibra, perfila el
  expediente, propone un plan con estimado de tiempo y lista las dudas antes de redactar. Usala
  SIEMPRE que se diga: tengo el zip de la calibracion, arma la documentacion / el documento
  metodologico de esta calibracion, documenta la calibracion de <producto>, preparar la entrega
  para Validacion, que me falta para que no me observen, revisar la documentacion antes de
  enviarla, armar la Ficha Tecnica o el expediente de calibracion PD — aunque no se nombre el skill.
---

# Documentación metodológica de una calibración PD

El objetivo no es escribir 99 páginas: es que Validación no tenga qué observar. Las dos cosas no
son lo mismo. El documento de referencia tenía 99 páginas, 20 decisiones y 31 limitaciones, y
recibió 9 observaciones — todas evitables, y **7 de las 9 por una sola ausencia**.

## Las tres causas raíz, medidas

Sobre el documento observado, con `grep` sobre las 99 páginas:

1. **`C-01`…`C-16` → 0 apariciones. «ficha» → 0. «Manual de Desarrollo» → 0.** El Manual exige en
   su §5.4 que cada proyecto documente el valor adoptado para cada criterio *con el mismo
   identificador C-XX* en su Ficha Técnica. Esa ausencia genera por sí sola 7 de las 9
   observaciones: la mediana es C-06, la cascada macro es C-12, la banda es C-15, el dominio de la
   carga y la forma canónica son C-13, el Gini es la §6.1 y la caída del ordenamiento es C-02.
2. **Las tres decisiones observadas por «sin sustento» son exactamente las tres que no estaban en
   una caja `DECISIÓN D-XX`** — vivían en cajas de definición o de comentario. Las 20 que sí
   estaban en caja D-XX no recibieron ni una observación de sustento.
3. **El documento nombra 0 archivos `.sql` y 0 `.py`.** Ninguna afirmación estaba anclada al
   artefacto que la implementa, y de ahí salen las cuatro discrepancias texto-entrega y el error
   de cálculo de una métrica publicada.

De ahí las tres reglas que gobiernan todo lo demás.

## Regla cero: nada arbitrario

**El skill no decide. Pregunta y espera la confirmación.** Es la regla que manda sobre todas las
demás: ante cualquier elección, se usa `AskUserQuestion` y se sigue lo que el calibrador responda.

Qué cuenta como decisión, y por tanto se pregunta siempre:

- Qué capítulos lleva el documento y cuáles no.
- Qué pieza del perfil está presente cuando la señal es débil o nula.
- Qué valor adopta cada criterio `C-XX`, y si diverge, con qué motivo.
- Todo umbral, corte, nivel de confianza, ventana, piso o tope.
- Cómo se resuelve una discrepancia entre el código y la prosa del expediente.
- Qué entra y qué queda fuera del alcance del documento.
- Cada duda `U1…Un`, antes de convertirse en supuesto.

**No es decisión** —y por eso no se pregunta— lo que ya tiene fuente: lo que fija el Manual con su
criterio citado, lo que fija el formato del documento, y lo que el expediente ya resolvió y se lee
con su `archivo:línea`. Ahí no se elige: se cita. Citar no es arbitrario; **elegir en silencio sí**.

Cómo se pregunta: en rondas de hasta cuatro preguntas, agrupadas por lo que desbloquean, con las
opciones reales y lo que cada una implica, y **la recomendación primero cuando la haya, dicha como
recomendación y no como hecho consumado**. Si el calibrador responde otra cosa, manda su respuesta.
Catálogo de preguntas por paso: `references/preguntas.md`.

Y **cuestiona lo que falta**: en cada paso, antes de redactar, el skill dice qué haría falta y no
está, con qué se rompe si el supuesto es otro. Un hueco señalado es barato; un hueco rellenado a
ojo es la observación de la que nace todo lo demás.

## La extensión no es la meta

El documento de referencia tiene 99 páginas, y eso es un dato, no un objetivo ni un techo. La
extensión sale de los módulos que el expediente enciende: una calibración con una sola capa, sin
panel y con macro heredada ocupa bastante menos, y está completa igual. **Lo que no se negocia es
el estilo y el formato** —la estructura de cada capítulo, las cajas, los cuadros numerados, la
tipografía y la plantilla— porque eso es lo que hace reconocible al documento y lo fija
`cacostat_formato_doc_metodologico`. Ni se recorta un apartado que el perfil exige para quedar
corto, ni se rellena uno que el perfil apagó para quedar largo.

## Las tres reglas

> **R1 · Todo lo que pudo elegirse distinto va en caja `DECISIÓN D-XX`**, con elegido / descartado
> con cifra / por qué / efecto en la PD. Nunca en una caja de definición. Si no sabes cuál es la
> alternativa, no es una definición: es una decisión que no investigaste.
>
> **R2 · Toda afirmación se ancla a su artefacto**, con `archivo:línea`. Si el documento dice que
> algo se publica, se calcula o se excluye, el renglón nombra el `.py` o el `.sql` que lo hace. Lo
> que no se puede anclar, no se afirma.
>
> **R3 · Todo criterio del Manual se responde, se cumpla o no.** Los 16 van en la Ficha Técnica con
> valor adoptado, evidencia y, si diverge, la divergencia declarada con su efecto. Un criterio sin
> fila es una observación servida.

**Ningún umbral se inventa.** El Manual no da cortes del error de calibración, ni el piso de ruido
del shift, ni el floor de ρ por clase de exposición, ni un mínimo de meses de historia. Donde no
los da, el skill **pregunta y exige el origen de la respuesta**; nunca escribe «según el Manual»
algo que el Manual no dice. Qué fija el Manual y qué deja abierto: `references/criterios_manual.md`.

## Genérico, no plantilla

El documento es **un núcleo más módulos**. El núcleo lo lleva toda calibración; cada módulo se
enciende solo si el expediente trae la pieza que lo justifica — capa dirty, panel de entidades,
embudo macro, senda proyectada, proyector de madurez, ajuste por régimen, margen de
conservadurismo. Un comportamental no tiene lo mismo que una admisión, y una calibración del Banco
de la Nación no tiene lo mismo que una de la familia Visión Cliente.

La detección la hace `scripts/inventariar.py` con las señales de `assets/senales_perfil.yaml`.
**La detección propone, no decide**: una señal débil (un solo golpe) se confirma a mano y una pieza
no detectada se pregunta, porque un falso negativo borra un capítulo entero.

Mapa de secciones, cuáles son núcleo y de qué condición depende cada módulo:
`references/estructura.md`.

## El flujo

Cada paso termina en una **ronda de preguntas** y no avanza sin respuesta. Lo que el calibrador
confirma queda escrito con su nombre y la fecha en `decisiones_del_calibrador.md`, que es la
bitácora de todo lo que se preguntó y lo que se respondió.

| | Paso | Deja | Se pregunta |
|---|---|---|---|
| **P0** | Quién calibra y qué entra | `plan.md` con el estimado | datos del calibrador; el plan y el alcance |
| **P1** | Inventario del expediente | `inventario.csv`, `perfil.json`, `hallazgos.md` | qué falta y si se pide o se declara ausente |
| **P2** | Confirmación del perfil | `perfil_confirmado.json` | cada pieza dudosa; qué capítulos van |
| **P3** | Lectura de la cadena | `cadena.json` | cada discrepancia código ↔ prosa |
| **P4** | Ficha Técnica C-01…C-16 | `ficha_tecnica.yaml` | el valor de cada criterio y sus divergencias |
| **P5** | Dudas | `dudas.md` (U1…Un) | todas; es el paso que existe para eso |
| **P6** | Evidencia reproducible | `ev_*.py` → `evidencia/*.json` | población, ventana y agregación de cada cifra |
| **P7** | Redacción | `html/doc.html` | lo que falte al cerrar cada capítulo |
| **P8** | Controles | `lint.txt` | qué hacer con cada falla y cada aviso |
| **P9** | Depuración y entrega | `ENTREGA_<PROD>/` + `.zip` | qué se depura y qué se conserva |

### P0 · Quién calibra y qué entra

Pregunta primero, en un solo turno: **nombre y correo del calibrador**, producto, versión del
documento y fecha. Nada más: el resto se lee.

Corre `inventariar.py` y **muestra lo que leyó para que lo confirme**, no lo preguntes. De
`info_model.json` salen nombre del modelo, rama, versión, dueño, steward, tier, periodicidad, tabla
de score, llaves de cruce y cortes. Del `target.sql` sale la definición del objetivo, que la
calibración hereda del modelo (Manual §4.2) y no redefine.

Luego presenta el **plan** —qué capítulos van, cuáles se encienden por el perfil, cuáles no y por
qué— y el **estimado de tiempo** de `references/plan_y_tiempos.md`. El plan se acuerda antes de
redactar una línea.

### P1 · Inventario

```
python -I scripts/inventariar.py <zip|carpeta> --trabajo <dir>
```

Descomprime en carpeta propia y vacía, clasifica cada archivo por rol, mide sha256 y líneas, y
detecta las piezas del perfil. Soporta rutas de más de 260 caracteres y nombres en cp437, que es lo
que traen los zips del banco.

**Si no vienen la Matriz de Fuentes y el Diccionario de Datos, pídelos.** El modelo ya los tiene —
los produce su entrega a MLOps — y traen la columna de rezago por fuente (`M`, `M-1`, `M-2`,
`M-13 al M-1`). Sin ellos llegan la observación de gobernanza de tablas, la de la fuente de la
proyección y la de las etiquetas sin definir. Las tres salen gratis con dos archivos que ya existen.

### P2 · Confirmación del perfil

Una `AskUserQuestion` por pieza no detectada o con señal débil, con la pregunta que trae la propia
señal y la evidencia que la disparó, para que el calibrador juzgue sobre el dato y no de memoria.
**La detección nunca apaga un capítulo por sí sola**: un falso negativo borraría un capítulo entero,
así que lo que no se ve se pregunta.

El resultado fija qué capítulos existen. Un módulo apagado **no se menciona**: no se escribe «no
aplica», simplemente no está, y la Ficha Técnica recoge el porqué cuando el criterio lo exige.

### P3 · Lectura de la cadena

Extrae del código, no de la prosa, cada término de la cadena desplegada con su `archivo:línea`:
entrada, curva, nivel por celda, ciclo, escala y publicación. Deja `cadena.json`. **Este paso manda
sobre cualquier documento previo**: si el `.md` del proyecto y el `.py` difieren, gana el `.py`, y
la diferencia se anota como duda.

### P4 · Ficha Técnica

`assets/ficha_tecnica.yaml` trae las 16 filas. Cada una: valor adoptado, evidencia con cita,
y `divergencia` cuando el valor se aparta del criterio, con su efecto en la PD. **Una fila sin
valor detiene el paso**: es exactamente lo que el validador va a buscar primero.

### P5 · Dudas

Numeradas `U1…Un`, cada una con **qué se rompe si la respuesta es otra**. Se resuelven como
`CITADA` (está en el expediente), `MEDIDA` (se comprobó contra el dato) o `RESPONDIDA` (la contestó
el calibrador, con su nombre y fecha). **Bloquean** las que tocan objetivo, ventana, llaves o
población; las demás siguen y viajan al documento como limitación `L-XX`.

### P6 · Evidencia

Una cifra sin script que la reproduzca es la observación más barata de todas. Un módulo `ev_*.py`
por grupo de medición, un JSON por módulo con su bloque `_meta` —qué, población, ventana,
agregación, fuente, determinismo— y un control que **reproduce la cadena contra el expediente antes
de medir nada**. Contrato completo: `references/evidencia.md`.

### P7 · Redacción

Estructura fija de cada capítulo: título, una frase de propósito en cursiva debajo, cuerpo con
cuadros y figuras numerados, y un párrafo de cierre que enuncia lo que quedó establecido. Cada
decisión se documenta **una sola vez**, en su caja D-XX, y los demás capítulos la nombran por su
código. Las limitaciones van numeradas `L-XX` con hecho medido, efecto y mitigación.

Al cerrar cada capítulo, antes de pasar al siguiente, el skill **dice qué le falta a ese capítulo**
—la cifra que no pudo medir, la alternativa que no pudo descartar, la fuente que no pudo nombrar—
y pregunta qué hacer con cada hueco: medirlo, pedirlo, o declararlo como limitación `L-XX`. No se
rellena ninguno por cuenta propia. Un capítulo con un hueco declarado es defendible; con un hueco
tapado, no.

La maquetación **no es de este skill**: el HTML se escribe dentro del esqueleto que crea
`cacostat_formato_doc_metodologico` y es ese skill el que imprime y controla el formato.

### P8 · Controles

```
python -I scripts/lint_doc.py --doc <html|txt> --trabajo <dir>
```

Las reglas mecánicas: cifras sin mes, afirmaciones sin artefacto, métricas sin fórmula, decisiones
fuera de caja D-XX, cifras repetidas con distinto valor, etiquetas nombradas sin definir, criterios
del Manual sin fila. Las 27 reglas y de qué observación real sale cada una:
`references/reglas_antiobs.md`. **Ninguna falla crítica sale a Validación.**

### P9 · Depuración y entrega

El código del zip de entrega va **depurado**: en SQL solo la cabecera numerada `-- === N. TÍTULO ===`
y el SQL; en Python, docstring de contrato y nada de racional inline, `TODO`, dudas ni código
muerto. **Limpiar es quitar ruido de comentario, nunca cambiar lo que el código hace.** El control
es duro: lo depurado se corre y su salida tiene que coincidir **bit a bit por sha256** con la del
original, o no se entrega. Igual que la rama depurada de `calibracion_mlops`.

Árbol de la entrega, los tres índices y cómo se generan: `references/entrega.md`.

## Frontera con los otros skills

| Hace | Skill |
|---|---|
| Maqueta e imprime el PDF, controla el formato | `cacostat_formato_doc_metodologico` |
| Construye la tabla de insumos `_cal` y clasifica filtros | `cacostat_insumos_cal` |
| Entrega a MLOps: rama, pkl, parámetros, gobierno | `calibracion_mlops` |
| Recalcula métricas y compara contra lo reportado | `validate` |
| **Documenta lo que el expediente ya hizo** | **este** |

Este skill **documenta, no audita**: describe lo que el script hace con su cita, y cuando falta el
artefacto firmado abre una limitación. No vuelve a clasificar filtros ni emite veredicto de
honestidad del insumo; para eso deriva a `cacostat_insumos_cal` y se detiene. Detalle y
solapamientos resueltos: `references/frontera_skills.md`.

Las figuras que entran al PDF siguen `cacostat_formato_doc_metodologico/references/figuras.md` **del skill de formato** (Poppins,
paleta oficial). El skill `chart` es estilo paper monocromático y no se usa aquí.
