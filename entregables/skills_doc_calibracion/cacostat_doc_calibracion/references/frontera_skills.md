# Frontera con los otros skills

Este skill es un **redactor-auditor de expediente**: entra un `.zip` con pipeline, scripts del
insumo y fuentes, y sale un PDF con el formato Interbank más su trazabilidad. Todo lo demás ya
tiene dueño. Este archivo dice dónde termina cada uno, qué se le pide, qué se le entrega y cómo se
lo invoca.

La regla de conducta en toda la frontera es la misma: **lo que es de otro skill se cita, no se
reimplementa**; y cuando el calibrador pide algo que es de otro skill, se deriva y se detiene.

## Tabla de frontera

| Skill | Empieza / termina | Qué le pide o le entrega este skill |
|---|---|---|
| `cacostat_formato_doc_metodologico` | Empieza con el contenido ya decidido; termina en el PDF impreso más la hoja de miniaturas con `OK: formato conforme` | Le pide el esqueleto (`nuevo`) antes de redactar una línea, y la impresión más el control (`pdf`) al cerrar. Le entrega el HTML lleno. No define colores, tipografías, tamaños ni componentes |
| `cacostat_insumos_cal` | Empieza en los `recibidos/` del producto; termina en la tabla `_cal` y sus 3 parquets con el gate G22 verde | Le pide, por lectura, su expediente firmado de `config/`. Le entrega nada. Si el `.zip` no lo trae, declara la ausencia probada, abre una limitación y deriva |
| `calibracion_mlops` | Empieza con el expediente de calibración cerrado; termina en la rama depurada, el `t_user_parametros_cal_YYYYMM.txt` y el borrador del correo | Le pide, por lectura, la ficha firmada, los XLSX de Gobierno y el resultado del banco. Le entrega el documento metodológico, que es insumo suyo citado por cuadro |
| `validate` | Empieza con los JSON y parquet de salida del pipeline; termina en un reporte PASS/FAIL por check | Le entrega el inventario de cifras del documento más los outputs; recibe el PASS/FAIL. No construye su propio verificador matemático |
| `cacostat_orquest` | Empieza en su Paso 0, la auditoría del proceso; termina en el diseño (DAG, FSM, gates) y el scaffold | Se invocó **una sola vez, al construir este skill**. En la corrida del calibrador no se invoca |
| `chart` | Empieza con los datos listos; termina en PNG + PDF monocromáticos a dpi 320 | No se invoca para el PDF Interbank. Solo si el calibrador pide además una versión para publicación externa |
| **este** | Empieza en el `.zip`; termina en el PDF conforme más el zip de entrega | — |

Dos cosas que ningún otro skill hace y que por eso son de este: el **registro codificado**
`D-XX` / `L-XX` / `U1…Un`, y la **Ficha Técnica** `C-01…C-16` del Manual.

## El contrato de invocación de `cacostat_formato_doc_metodologico`

Es el que más se usa: **dos veces por versión del documento y solo dos**.

### 1 · Crear el proyecto, antes de redactar

```
python cacostat_formato_doc_metodologico/scripts/construir_pdf.py nuevo <carpeta> <nombre>
```

Deja `<carpeta>/html/<nombre>.html` (copia de `cacostat_formato_doc_metodologico/assets/plantilla.html`), `html/ib.css`,
`html/fonts/` y `<carpeta>/figuras/`. Las imágenes se referencian siempre como
`../figuras/x.png` (`cacostat_formato_doc_metodologico/SKILL.md:17-19`;
`cacostat_formato_doc_metodologico/scripts/construir_pdf.py:23-33`).

**Se corre antes de escribir una sola línea.** Por qué: el comando se niega a sobreescribir y
aborta con `Ya existe <destino>` (`construir_pdf.py:28-29`), así que un HTML redactado fuera del
esqueleto hay que volver a pegarlo dentro a mano.

**La carpeta `fonts/` viaja con `ib.css`.** Por qué: Poppins se carga con `url("fonts/…")` relativo
al CSS y `local("Poppins")` no funciona en headless; si alguien mueve el HTML sin la carpeta, todo
el PDF sale en fuente de reemplazo (`cacostat_formato_doc_metodologico/references/qa_y_trampas.md:33-36`).

### 2 · Los tres marcadores de cabecera y pie

No están en el HTML sino en `html/ib.css`, y se reemplazan a mano
(`cacostat_formato_doc_metodologico/SKILL.md:20-22`; `assets/ib.css:22-25`):

| Marcador | Qué lleva |
|---|---|
| `{{ENCABEZADO_IZQ}}` | título corto del documento, p. ej. "Score directo FEN v3 · Documento metodológico" |
| `{{ENCABEZADO_DER}}` | "Model Risk Management · Interbank" |
| `{{PIE_IZQ}}` | "Uso interno · Versión 1.0 · junio 2026" |

El pie derecho `n / total` ya lo resuelve el CSS (`cacostat_formato_doc_metodologico/references/formato.md:12`). **No se toca nada
más del CSS**, ni para el registro `D-XX`, ni para un cuadro que no entra.

El texto exacto de los tres se **propone** al calibrador con la versión y la fecha que él dio en
P0, y se confirma: la fecha es la de creación que indique el usuario, no la de hoy, y va igual en
portada, control del documento y pie (`cacostat_formato_doc_metodologico/SKILL.md:33-35`).

### 3 · Redactar dentro del esqueleto

El HTML se llena con los componentes de `cacostat_formato_doc_metodologico/references/componentes.md` y el orden de
`references/estructura.md`, duplicando o borrando secciones según haga falta
(`cacostat_formato_doc_metodologico/SKILL.md:23`). Dos cantidades son fijas y no admiten variante:
`kpis` exactamente 4 y `pasos` exactamente 5 (`cacostat_formato_doc_metodologico/references/componentes.md:31,34`).

**Los parches del HTML se escriben con `Write` o `Edit`, nunca con heredoc de Bash.** Por qué: el
heredoc convierte `\\` en `\` y rompe en silencio `\(`, `\frac` y `\mathrm{}`, y el daño reaparece
varios pasos después como la falla "texto sin procesar"
(`calibracion_mlops/references/trampas.md:38-46`).

**Δ, →, ≈ y ≤ se escriben en KaTeX desde la primera redacción**, como `\(\Delta\)`,
`\(\Rightarrow\)`, `\(\le\)`. Por qué: Poppins no tiene esos glifos y caen en Arial/Times; ya pasó
y se entregó así — la memoria del usuario registra "Δ/→ en Arial pendientes en el PDF entregado"
(`cacostat_formato_doc_metodologico/references/qa_y_trampas.md:10`). Prevenirlo al redactar cuesta nada; detectarlo al imprimir
obliga a reescribir cuadros enteros de sensibilidad.

### 4 · Imprimir y controlar

```
python cacostat_formato_doc_metodologico/scripts/construir_pdf.py pdf <carpeta>/html/<nombre>.html
python cacostat_formato_doc_metodologico/scripts/construir_pdf.py qa <archivo.pdf> [--paginas N]
```

`pdf` imprime con Chrome (`--headless=new --disable-gpu --no-pdf-header-footer
--virtual-time-budget=25000 --run-all-compositor-stages-before-draw --print-to-pdf`) y encadena el
control; `qa` controla sin reimprimir (`construir_pdf.py:52-54`, `:146-149`). Devuelve código 1 si
hay FALLA. Produce `<nombre>.pdf` y `<nombre>_miniaturas.png`, hoja de contactos de 6 páginas por
fila a 260 px de ancho (`construir_pdf.py:126-136`).

**Toda FALLA es bloqueante y siempre se mira la hoja de miniaturas**, porque los controles no ven
huecos grandes, títulos huérfanos ni cuadros partidos
(`cacostat_formato_doc_metodologico/SKILL.md:29-30`; `cacostat_formato_doc_metodologico/references/qa_y_trampas.md:31`).

### Qué significa cada falla

| Mensaje | Qué pasó de verdad | Qué se hace |
|---|---|---|
| `N páginas > N` | solo con `--paginas`: el documento excede el tope pedido (`construir_pdf.py:65-66`) | el tope lo pone quien lo pidió; si no hay tope pedido, no se corre con `--paginas` |
| `'<texto>' sale en fuente de reemplazo (pág. [...])` | ese texto se imprimió en Arial/Times: Poppins no tiene el glifo (`construir_pdf.py:78-81`) | reescribirlo en KaTeX; en matplotlib, mathtext (`r"$\Delta$"`), no el carácter |
| `portada: la franja verde no llega al borde` | algún elemento es más ancho que el área imprimible y Chrome achicó **todo** el documento; se midió 0.959 (`construir_pdf.py:83-86`; `qa_y_trampas.md:15-17`) | buscar el culpable con la consola de Chrome, no recortar texto a ciegas |
| `cuerpo en X pt, debe ser 9.4` | misma causa, medida sobre el texto corrido (`construir_pdf.py:95-103`) | ver el falso positivo de abajo antes de tocar nada |
| `página N casi vacía` | página en blanco: menos de 40 caracteres y sin imágenes (`construir_pdf.py:106-108`) | contenido que llena justo la hoja; recortar o envolver en `evitar` |
| `página N: texto sin procesar` (`\(`, `$$`, `\frac`, `{{`) | KaTeX no corrió, o quedó un marcador sin llenar (`construir_pdf.py:109-111`) | distinguir las dos causas en la consola de Chrome: sin internet, o error de sintaxis que con `throwOnError:true` corta todo el documento |

El culpable del escalado se busca abriendo el HTML en Chrome y corriendo en consola
`[...document.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().right>document.documentElement.clientWidth+1)`
(`cacostat_formato_doc_metodologico/references/qa_y_trampas.md:22-24`). Los dos culpables más frecuentes son justo los que abundan en
una calibración: **cuadro con muchas columnas `class="n"`** (son `nowrap`) dentro de media columna
`.dos`, y **fórmula KaTeX larga** — Vasicek, probit, Platt (`qa_y_trampas.md:15-21`).

### El falso positivo conocido del control de cuerpo

El control mide la **moda** del tamaño de los spans Poppins de todas las páginas menos la portada
(`construir_pdf.py:92-103`). La hoja de formato declara las celdas de cuadro en Regular **8.3 pt** y
el cuerpo en **9.4 pt** (`cacostat_formato_doc_metodologico/references/formato.md:37,52`). En un capítulo o anexo que es casi todo
cuadro, la moda es la celda: el control reporta `cuerpo en 8.3 pt, debe ser 9.4` sin que nada se
haya escalado.

Cómo se distingue, en este orden:

1. **La franja de portada es el indicador real.** Si el control imprimió
   `Franja portada y1=… (ok)` —es decir, la franja llega al borde dentro de 2 pt de 841.89— **no
   hubo escalado** y la falla de cuerpo es el falso positivo (`construir_pdf.py:83-86`, `:20`).
2. La aritmética acompaña: con el factor 0.959 medido, un cuerpo de 9.4 pt caería a ~9.0 pt
   (9.4 × 0.959), no a 8.3 — 8.3 es un tamaño declarado por la hoja, no un cuerpo encogido.
3. Confirmar con la consola de Chrome que ningún elemento desborda el ancho.

Hay un segundo mensaje, hermano del anterior y que **no es falla**: cuando la masa de texto al
tamaño modal no llega a 1500 caracteres, el control no mide e imprime `Tamaño de cuerpo: poco texto
corrido para medirlo (moda X pt); vale el control de la franja` (`construir_pdf.py:97-99`).
**No es confirmación de formato**: solo dice que queda vigente el control de la franja. Pasa en los
anexos de métricas, que son casi todo cuadro.

**Ni el umbral de 1500 caracteres ni la tolerancia de 0.15 pt se tocan.** Por qué: el origen de
ambos es el propio script (`construir_pdf.py:98`, `:102`), y mover un criterio para que un control
pase es exactamente la prohibición que `calibracion_mlops` hace explícita con su tope de 3 intentos
por gate (`calibracion_mlops/SKILL.md:44-50`). Si la falla es el falso positivo, se descarta **con
la evidencia a la vista** —la línea de la franja y el resultado de la consola— y el descarte se
consulta al calibrador y queda escrito en `decisiones_del_calibrador.md`; no se descarta en
silencio.

### Un aviso que este skill trata como bloqueante

Antes de imprimir, el script cuenta los `{{…}}` pendientes del HTML **más los del CSS** y emite un
`AVISO` que no bloquea (`construir_pdf.py:48-50`); después, sobre el PDF, un `{{` visible sí es
falla (`construir_pdf.py:109-111`). Son dos controles distintos sobre lo mismo: se puede imprimir
un PDF con marcadores sin llenar y enterarse solo por el aviso, si el marcador quedó donde no se
renderiza —por ejemplo los tres del CSS. **En el gate de este skill el aviso bloquea**, y se
reporta con los marcadores que nombra.

### Requisitos de entorno, comprobados en P0

| Requisito | Dónde se busca | Qué pasa si falta |
|---|---|---|
| Chrome o Edge | `%CHROME%`, `C:\Program Files\Google\Chrome\Application\chrome.exe`, la variante de 32 bits, `msedge.exe` | aborta con "No se encontró Chrome; definir la variable CHROME" (`construir_pdf.py:12-17,36-40`) |
| `pymupdf` | import del control de calidad | no hay control de calidad (`construir_pdf.py:60`) |
| Internet (KaTeX 0.16.11 desde jsDelivr) | `assets/plantilla.html:6-9` | el PDF se imprime con `\(` y `$$` como texto plano; no hay copia local en `assets/` |
| Fuentes de matplotlib para las figuras | `cacostat_formato_doc_metodologico/references/figuras.md:9` apunta a una ruta de `Downloads` externa al skill | las figuras salen en DejaVu y **ningún control lo nota**, porque entran al PDF como imagen |

Se comprueban al inicio y no al final. Por qué: `calibracion_mlops` ya paga esa comprobación por
adelantado con `cm_insumos.py` (`calibracion_mlops/SKILL.md:126-139`), y descubrir al imprimir que
no hay Chrome tira el cierre de la sesión.

La ruta de fuentes de `Downloads` es una copia suelta. Se **propone** al calibrador usar
`<skill>/assets/fonts` y verificar los `.ttf` antes de generar figuras, y se le pregunta si hay
alguna razón para que apunte a `Downloads`; no se cambia por cuenta propia.

## Los cinco solapamientos y su resolución

### 1 · Ruteo: tres skills reclaman "documento metodológico"

`doc` (`skills\doc\SKILL.md:3`) y el plugin `enr-documento-metodologico`
(`...\enr-documento-metodologico\SKILL.md:4-6`) son **LaTeX**, y el segundo además trae cajas de
decisión `C-XX`, que es el vocabulario de este skill. `cacostat_formato_doc_metodologico` es
**HTML a PDF, no LaTeX** (`SKILL.md:3`). Si el calibrador pide "el documento metodológico" a secas,
el router puede llevarlo a LaTeX y el formato ya no es el de MRM.

Cómo se evita, las cuatro a la vez:

1. La `description` de este skill dice el formato y el vocablo que lo separa: **HTML a PDF, NO
   LaTeX**, el del "Score directo FEN v3".
2. Nombra a `cacostat_formato_doc_metodologico` como el skill que maqueta, dentro de la propia
   `description`.
3. Dispara por el **insumo** —"tengo el zip de la calibración", "documenta la calibración de
   `<producto>`"— y no solo por el entregable, que es la frase en disputa.
4. Al abrir, antes de crear el proyecto, se **confirma con el calibrador** que el destino es el PDF
   Interbank y no un `.tex`. Una línea; si responde `.tex`, este skill no es el suyo y se le deriva
   al que corresponda.

### 2 · Registro de decisiones y limitaciones: es contenido nuevo

El registro codificado `D-01…D-XX` y `L-01…L-XX` **no existe en el skill de formato**: `grep` de
`D-0|L-0|D-1|L-1|D-2|L-3` sobre todos sus `.md`, `.html`, assets, references y ejemplo da **0
hits**. Lo único emparentado es la caja clave titulada "Decisión · …"
(`cacostat_formato_doc_metodologico/references/componentes.md:25`) y un cuadro Supuesto / Efecto / Mitigación
(`references/estructura.md:19`; `assets/plantilla.html:192-195`).

Resolución: el registro es **de este skill**, y se construye con los componentes que ya existen —la
caja clave para cada `D-XX` en su capítulo, más un cuadro de registro en anexo— **sin tocar
`ib.css` y sin agregar componentes**, que `componentes.md:3` prohíbe salvo márgenes puntuales.

Por qué importa tanto: en el documento observado, las tres decisiones que recibieron "sin sustento"
son exactamente las tres que no estaban en caja `DECISIÓN D-XX`, y las 20 que sí estaban no
recibieron ninguna.

### 3 · Alcance: la plantilla es el esqueleto mínimo, no la tabla de contenidos

La plantilla trae 6 capítulos y 2 anexos (`assets/plantilla.html:49-59`) y el ejemplo imprime 26
páginas (`cacostat_formato_doc_metodologico/SKILL.md:8`). El caso de referencia de una calibración
PD tiene 16 capítulos y 4 anexos.

Resolución: el mapa de capítulos de una calibración PD es de este skill y vive en
`references/estructura.md` **de este skill**; los capítulos extra se arman **duplicando** secciones
de la plantilla, como su propio `SKILL.md:23` autoriza, nunca inventando componentes. Qué capítulos
van y cuáles no se pregunta en P2; la plantilla no los decide.

Dos cosas sin medir a esa escala, que se le dicen al calibrador antes de prometerle tiempos: la
hoja de miniaturas a 6 por fila daría 17 filas para 99 páginas, y no se sabe si los 25 s de
`--virtual-time-budget` alcanzan con ~100 páginas, decenas de fórmulas y 31 figuras
(`construir_pdf.py:52-54`, `:126-136`).

### 4 · El límite con `cacostat_insumos_cal`: documentar, no reauditar

Si el `.zip` trae los scripts que construyen la tabla de insumos, la tentación es reauditar filtros
y look-ahead. Eso es N1–N7 de `cacostat_insumos_cal` y **no es de este skill**.

| Este skill sí | Este skill no |
|---|---|
| Describe lo que el script hace, con cita `archivo:línea` | Clasifica filtros en CASO1 / CASO2 / CASO3 |
| Cita la clasificación ya firmada en `caso_filtros.signed.yaml` | Re-deriva `flg_clean` ni `flg_calib` |
| Cita el `funnel.md` y el `manifest_N1.md` como fuente del capítulo de insumos | Emite veredicto de honestidad del insumo |
| Convierte cada `A` VIGENTE de `ACUERDOS.md` en candidata a `D-XX`, y cada `U` cerrada como ASUMIDA-FIRMADA en candidata a `L-XX` | Reabre una decisión ya firmada |
| Declara la **ausencia probada** del artefacto y abre una `L-XX` | Suple la auditoría que falta |

**Si el calibrador pide la auditoría del insumo, se deriva a `cacostat_insumos_cal` y se detiene.**
Por qué: el método y los 22 gates no están siquiera en ese skill, viven en la biblioteca externa
`C:\Users\CARLOS\Documents\2026\GDM\_motor_insumos_cal\`, con la instrucción de "consultar al
ejecutar, no memorizar" (`cacostat_insumos_cal/SKILL.md:24-27`); auditar de memoria es inventar.

La ausencia se prueba, no se afirma: patrón, `n_hits` y `n_archivos` sobre la raíz completa, sin
`| head` ni `LIMIT` (`cacostat_insumos_cal/SKILL.md:57-58`).

Dos reglas de ese skill se heredan tal cual porque son de documentación, no de SQL:

- **`n_mojibake = 0`** en cada recibido y cada derivado; el archivo que lo tenga va a cuarentena y
  **no se cita ni se copia un literal de él** (`SKILL.md:56-57`).
- **La prueba de ausencia con patrón y conteo** en lugar de una impresión parcial.

Y una trampa semántica que el documento tiene que resolver diciéndolo: `flg_clean` tiene **tres**
buckets en el motor de insumos —99 estructural, 1 clean, 0 dirty, y "el 98 NO EXISTE"
(`cacostat_insumos_cal/SKILL.md:185-192`)— y **dos** en la estructura de MLOps, donde un `'99'` se
marca como heredado (`calibracion_mlops/references/trampas.md:33`). El documento se lee en los dos
mundos. Qué semántica usa cada cuadro se **pregunta** y se declara con su cita; si no, el validador
verá una inconsistencia que no existe. Por qué el 98 no vuelve: fundía dos ejes y costó reescribir
toda la QA.

### 5 · Estilo de figuras: se resuelve por destino

Ver la sección siguiente. No es cuestión de gusto.

## Figuras

Hay **dos estilos incompatibles** y cada uno tiene su destino:

| | PDF Interbank | Paper externo |
|---|---|---|
| Manda | `cacostat_formato_doc_metodologico/references/figuras.md` **del skill de formato** | `chart` |
| Tipografía | Poppins | serif STIXGeneral |
| Color | paleta oficial, niveles R `#e2e8ee` … `#b81e16` | todo negro; se diferencia por `linestyle` y hatching |
| Medidas | `figsize` = ancho impreso real, dpi 200 | `figsize` 8.2 × 4.8, dpi 320 |

**Toda figura que entra al PDF sigue `cacostat_formato_doc_metodologico/references/figuras.md` del skill de formato.** `chart` **no
se usa aquí**: solo si el calibrador pide además una versión monocromática para una publicación
externa, y en ese caso se genera aparte, nunca sustituyendo la del documento. Mezclar los dos
estilos dentro de un mismo PDF es visible en la hoja de miniaturas y no lo detecta ningún control.

De `chart` sí se heredan tres reglas de conducta, independientes del estilo
(`chart/SKILL.md:169-172`):

- **Nada arbitrario**: no se elige `figsize`, tamaño de marcador ni texto de label que no esté en la
  referencia; si no está, se pregunta.
- **Feedback continuo**: se muestra la figura al calibrador antes de seguir generando más.
- **Referencia = ley**: si el calibrador da una figura de referencia, se replica ese estilo y se lee
  el código que la generó.

Tres reglas de figuras del usuario viven hoy solo en su memoria, no en ningún `SKILL.md`: sin
grillas y pulidos; series con PCHIP, nunca media móvil; ningún texto superpuesto al plot
(`feedback-graficos-sin-grilla-suavizado.md`); y la proyección siempre presente en todo gráfico de
serie temporal de calibración (`feedback-graficos-proyeccion.md`). Chocan con el theme de `chart`,
que activa la grilla del eje Y. **Se pregunta antes de generar la primera figura** si aplican
también a las del documento metodológico, y la respuesta se registra; no se dan por vigentes ni por
derogadas por cuenta propia.

## Qué de `calibracion_mlops` entra al documento

Ese skill produce cuatro documentos en P3, pero son de **gobierno de datos** —diccionario de datos
y matriz de fuentes en XLSX, con sus hojas y cabeceras especificadas, lineamientos L137, L138,
L140, L141 y L143 (`calibracion_mlops/SKILL.md:237`;
`calibracion_mlops/references/lineamientos_mlops.md:228-234`)—. **Ninguno de los cuatro es el documento
metodológico**: el documento metodológico es, al revés, insumo de ese skill, que se lo pasa a sus
subagentes como fuente de solo lectura (`calibracion_mlops/references/agentes.md:47,97`).

| Artefacto | Entra como | A qué capítulo |
|---|---|---|
| Diccionario de datos (XLSX) | sí, citado | fuentes: campos y definición de etiquetas |
| Matriz de fuentes (XLSX) | sí, citado | fuentes: tabla, partición, frecuencia y **rezago por fuente** (`M`, `M-1`, `M-2`, `M-13 al M-1`) |
| `ficha.yaml` firmada | sí, citado | implementación: cada número con su cita, y el analista que firmó |
| `comparar_resueltas.yaml` | sí, citado | decisiones: cada falla de comparación con su `por_que` y su fuente |
| `banco/resultado_<rama>.json` | sí, citado | pruebas: la corrida en el banco |
| `p6/P6_pruebas_locales_*` y `p6/P6b_mutaciones_*` | sí, citado | pruebas locales y mutaciones |
| `t_user_parametros_cal_YYYYMM.txt` | sí, citado | gobierno: versión, `cod_mes_freeze` y ajustes de nivel |
| `variantes_equivalentes.yaml` | sí, citado | decisiones: la variante elegida y la equivalente descartada |
| `objeto_calibracion.pkl` | **no** se cita como texto | es binario: se cita el criterio que lo acredita, no su contenido |
| La rama depurada `depurada/<rama>/` | **no** entra al documento | va al zip de entrega, no al PDF |
| El borrador del correo a MLOps | **no** | es del otro skill |

Los **tres criterios de aceptación** de ese skill son material directo del capítulo de
implementación y pruebas (`calibracion_mlops/SKILL.md:24-27`): la cadena reproduce el expediente
bit a bit; pruebas locales y validadores sin ninguna falla; y en el banco coincide con una
referencia independiente con diferencia de 1e-12 o menos en todas las filas.

Cuatro métodos de ese skill se heredan, como método y no como dependencia:

- Los **cuatro estados de gate** `OK` / `ALERTA` / `TERCEROS` / `FALLA`, con tope de 3 intentos y
  prohibición de cambiar el criterio para que pase (`SKILL.md:44-50`).
- **Nada se completa solo**: lo que la ficha tiene en `null` se pregunta; no se inventan fuentes,
  coeficientes, reglas ni meses (`SKILL.md:51-52`).
- **Umbrales con origen**: todo umbral o tolerancia cita lineamiento, expediente o decisión del
  team; sin origen **no bloquea, queda en ALERTA** (`SKILL.md:53-54`).
- La **doble lectura con juez determinista**: un extractor independiente en contexto aislado más un
  script que compara, en vez de releer dos veces lo mismo (`SKILL.md:418-437`). Si se usa, hereda su
  requisito operativo: los subagentes se instalan en `~/.claude/agents/`, se verifican por `sha256`
  y **solo se cargan al iniciar la sesión** (`SKILL.md:120-123`).

Y una trampa de lectura que vale por sí sola: **la versión equivocada del expediente**. En REE, la
cabecera del `ESPECIFICACION.json` y dos SQL eran la versión intermedia descartada, y el síntoma
fue que la cadena "casi" cuadraba (`calibracion_mlops/references/trampas.md:10`). Si el documento cita la versión
equivocada, la observación de Validación está asegurada.

## Lo que este archivo no resuelve

Tres cosas quedan abiertas y se **preguntan**, no se suponen:

1. **El listado de las 9 observaciones** que recibió el documento de PD TC Visión Cliente no está
   en ningún skill (`grep` de "observación" y "recomendación" sobre los seis: 0 hits como registro).
   Sin él no se puede convertir cada observación en un test determinista permanente del gate, que es
   el mecanismo —el ratchet de `cacostat_orquest/SKILL.md:175-180`— con el que el documento deja de
   recibirlas. Es el insumo más importante que falta.
2. **La ruta de fuentes de matplotlib** en `figuras.md:9`, que apunta a `Downloads`.
3. **Las tres reglas de figuras** del usuario y si aplican al documento metodológico.
