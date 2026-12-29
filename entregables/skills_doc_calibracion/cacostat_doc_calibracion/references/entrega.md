# La entrega: árbol, índices y depuración

El PDF no es la entrega: es uno de los cuatro archivos de `Documentación/`. La entrega es la
carpeta que el validador descomprime, y lo que decide si observa o no es que **cada cifra del
documento se pueda rehacer desde esa carpeta sin pedir nada más**.

Todo lo medido aquí sale de dos entregas reales:
`...\Documents\2026\GDM\Calibración\New\TC VC\ENTREGA_TCVC` (271 archivos, 156 MB, 5 carpetas de
primer nivel) y `...\ENTREGA_REE_FINAL` (503 archivos, 137 MB, 7 carpetas). **Las rutas relativas
de este archivo son de TC VC** salvo que diga REE.

## Por qué el esqueleto es el de TC VC

Cinco diferencias medidas entre las dos entregas:

| | TC VC | REE |
|---|---|---|
| Archivos con ruta local de la máquina | 2 de 204 (uno es el propio verificador, que lleva el patrón escrito) | 27 de 333 |
| Controles de cierre (`trazabilidad`, `revision_e2e`, `frescura`, `indice_entrega`) | los cuatro | 0 hits cada uno |
| Índices | los tres CSV | 0 hits de `indice*` y de `*inventario*` |
| Contrato `_meta` | 148 de 176 bloques, 4 claves fijas | 215 de 292 bloques, ~150 claves distintas |
| SQL depurado con control | `limpiar_sql.py` + `cabeceras_sql.py` | sus defectos quedan registrados en `ev_zip.json` |

**La primera fila no es cosmética.** En REE `doc_v2/ev_core.py:30` y `:37` apuntan a dos carpetas
de `Downloads`, así que el motor de evidencia no importa si esas carpetas no están en la máquina:
la entrega REE **no se puede rehacer desde el zip**. Es el fallo que el árbol de abajo evita.

Lo que REE sí aporta y entra como capa opcional: `specs/spec_g*.json` (plan por sección),
`specs/il/` (documento de referencia transcrito), `specs/claves/*.tsv` (índice plano de rutas de
evidencia para `grep`), `specs/anotado/*.txt` (texto visible con cada token como «valor|ruta»),
`evidencia/banco/lote_*.txt` (lo que solo se mide en el banco) y `ev_zip.json` (acta del zip
recibido). El árbol propuesto es **esqueleto y controles de TC VC más esas capas de REE**; se
muestra y se confirma en P9, no se da por puesto.

## 1 · El árbol

```
ENTREGA_<PRODUCTO>/
  CONTENIDO_Y_EJECUCION.txt                OBLIGATORIO · único archivo suelto de la raíz
  Data/                                    OBLIGATORIA
    <prod>_fit/                              OBLIGATORIA
    <prod>_panel/ + panel_<prod>.parquet     CONDICIONAL
    macro_*.csv                              OBLIGATORIA
    bcrp/                                    CONDICIONAL
    familia/<otro producto>/                  CONDICIONAL
  Scripts/                                 OBLIGATORIA
    01_insumo/                               OBLIGATORIA
    02_export/                               OBLIGATORIA
    03_control_insumo/                       CONDICIONAL
    04_despliegue/                           OBLIGATORIA
    05_control_despliegue/                   CONDICIONAL
  Pipeline/                                OBLIGATORIA
    01_calibracion/                          OBLIGATORIA
      config_<prod>.py · pipeline/ · src/ · outputs/json/ · outputs/csv/
    02_evidencia_documento/                  OBLIGATORIA
      ev_core.py · ev_nucleo_control.py · ev_g1.py … ev_gN.py
      evidencia/ev_g*.json                     OBLIGATORIA
      evidencia/banco/lote_*.txt               CONDICIONAL
      fig_*.py + figuras/*.png                 OBLIGATORIAS
      fragmentos/MANIFIESTO.txt + *.html       OBLIGATORIA
      herramientas/*.py                        OBLIGATORIA
      html/ (doc.html + ib.css + fonts/)       OBLIGATORIA
      specs/fecha.json                         OBLIGATORIO
      specs/spec_g*.json                       CONDICIONAL
      specs/claves/*.tsv · specs/anotado/*.txt CONDICIONALES
      specs/il/                                CONDICIONAL
  Documentación/                           OBLIGATORIA · con tilde
      doc_<prod>_v<X>_<Y>.pdf
      indice_archivos.csv · indice_consultas.csv · indice_secciones.csv
  config/                                  CONDICIONAL
  Respuesta_Validacion/                    CONDICIONAL · posterior a la entrega
```

### De qué condición depende cada carpeta condicional

| Carpeta | Se enciende si | Qué alimenta |
|---|---|---|
| `Data/<prod>_panel/` | la calibración estima la pendiente macro o ρ sobre un panel multi-entidad | grupos de correlación de activos y de panel de entidades (`g5`, `g7` en TC VC) |
| `Data/bcrp/` | el documento publica el embudo de selección de la variable macro | la sección del embudo (4.4 en TC VC); `preparar_catalogo_macro.py` rearma el catálogo sin depender de otra carpeta |
| `Data/familia/` | el documento contrasta con otros productos de la familia | el cuadro de correspondencia (`g17`) y los anexos de familia |
| `Scripts/03_control_insumo/` y `05_control_despliegue/` | siempre que existan los controles corridos | son **las consultas que el validador corre**: 13 + 7 de 30 en TC VC |
| `evidencia/banco/lote_*.txt` | hay mediciones que solo existen en producción | el grupo que las publica; el `_meta` declara la frontera de privacidad |
| `specs/spec_g*.json`, `specs/il/` | hay un documento de referencia contra el que cada sección declara su `status` | el plan por sección (`il_id`, `status`, `numbers[key,desc,source,recipe]`) |
| `specs/claves/`, `specs/anotado/` | se quiere la lectura del auditor sin abrir el PDF | contestar una observación señalando la ruta en vez de rehacer el cálculo |
| `config/` | la calibración tiene bitácora gobernada de acuerdos y parámetros | `ACUERDOS.md`, `LEDGER_PARAMETROS.md`, `MoC_<...>.md`, `caso_filtros.yaml` |
| `Respuesta_Validacion/` | ya llegó el informe de validación | no es parte de la entrega: en TC VC `grep` sobre `indice_archivos.csv` da 0 hits |

Lo condicional **no se apaga por detección**: una pieza no detectada se pregunta (SKILL.md, P2).
Un falso negativo borra una carpeta entera y con ella un capítulo.

### Tres reglas físicas del árbol

**Nada se lee fuera de la raíz.** `ev_core.py:19-26` deriva `BASE/RAIZ/DATA/CAD/EVID/FIGS` del
propio archivo, nunca absolutas, y `trazabilidad.py:82-105` corre el control «ningún módulo lee
fuera de la raíz de la entrega», con su lista `FUENTES` vacía a propósito: «si vuelve a tener una
entrada, es que algo se lee desde fuera de la carpeta». *Por qué:* es exactamente lo que rompe a
REE, cuyo `ev_core.py` apunta a `Downloads`.

**`Data/` son extractos, no la base.** Agregados o anonimizados, nunca el maestro con
identificadores: el `<prod>_fit` de TC VC son 9 parquets, 1,929,972 filas × 22 columnas, una fila
por alta y sin identificador de cliente; el panel viaja ya agregado a entidad × mes × capa con `n`
y malos. *Por qué:* es lo que permite publicar mora por entidad sin exponer cartera.

**La tilde de `Documentación/` es una trampa real.** `indice_entrega.py:104-105` normaliza
`chr(243)→chr(111)` antes de casar la ruta contra su tabla `ROLES`, que escribe `Documentacion`
sin tilde (`:88`). *Por qué:* sin esa normalización la carpeta del PDF queda rotulada «raiz de la
entrega» en el inventario, que es el primer archivo que el validador abre.

### Lo que no viaja

| Pieza | Motivo | Origen |
|---|---|---|
| `__pycache__`, `_logs/` | TC VC los excluye por código | `indice_entrega.py:121`, `revision_e2e.py:50` |
| El maestro con identificadores | puerta de privacidad que aborta ante `key_value`, `cod_cli`, `id_value` | REE `unir_evidencia.py:17-19` |
| Los CSV crudos del banco | «solo agregados; los CSV no salen del banco» | `_meta` de `ev_banco.json` |
| `outputs/sql/` regenerado | no está en `indice_archivos.csv` (solo `outputs/csv` 6 filas y `outputs/json` 5) | **propuesta**: se entrega lo que la cadena consume y publica, no lo que regenera para comparar — se pregunta |
| `_revision/`, `*.bak` | en REE conviven con lo entregable sin distinción | **propuesta**: se pregunta si se borran al empaquetar o se conservan fuera del inventario |

La regla de `outputs/sql/` hay que fijarla explícitamente: **el control de inventario de
`revision_e2e.py` falla si alguien corre el generador después de armar el índice y antes del zip.**

## 2 · Los tres índices

Viven los tres en `Documentación/`, separador `;`, codificación `utf-8-sig`. Los escribe
`herramientas/indice_entrega.py` en su `__main__` (`:147-152`). Aviso medido: su docstring (`:2`)
dice «Genera los dos indices» y documenta solo dos — `indice_archivos` se añadió después y nunca
entró al docstring. Si la plantilla del skill lo corrige, se dice que se corrigió.

| Archivo | Columnas exactas | Filas en TC VC | Pregunta del validador que responde |
|---|---|---|---|
| `indice_archivos.csv` | `carpeta;archivo;rol;kb;sha256` | 249 | ¿qué me mandaron exactamente, para qué sirve cada archivo, y es el mismo archivo que dicen? |
| `indice_consultas.csv` | `orden;bloque;rol;archivo;lineas` | 30 | ¿qué puedo correr yo mismo para rehacer cada medición, y en qué orden? |
| `indice_secciones.csv` | `orden;seccion;titulo;fragmento;grupos;figuras;tablas` | 100 | ¿de dónde sale cada sección del documento y de qué medición toma sus cifras? |

### `indice_archivos.csv` — la huella

Lo escribe `archivos()` (`indice_entrega.py:116-131`): `os.walk` de la raíz excluyendo
`__pycache__` y `_logs` y saltando los `.pyc`, un `sha256` del binario completo por archivo
truncado a 16 hexadecimales (`h[:16]`), tamaño en KB con un decimal, y el rol por `rol_de()`
(`:104-113`): primero por prefijo de nombre (`ev_` → «medicion en que se apoya el documento»,
`fig_` → «script que dibuja una figura»), después por prefijo de ruta, con 15 reglas ordenadas de
más específica a menos; lo que no casa cae en «raiz de la entrega».

Reparto medido: 29 carpetas y 17 roles; los tres mayores, medición (50), script de figura (31) y
figura del documento (31). **El `sha256` truncado basta para detectar sustitución y es corto para
citarlo**; no se alarga sin motivo.

### `indice_consultas.csv` — el mapa ejecutable

Lo escribe `consultas()` (`:68-77`), y la pieza importante es de dónde saca el rol y el orden: **no
de la carpeta `Scripts/` ni de una lista escrita a mano, sino de
`evidencia/ev_g18.json['consultas']['detalle']`** (una entrada por consulta) y
`['consultas']['filas']` (una por bloque). Solo `lineas` se cuenta abriendo el archivo real en
`Scripts/<bloque>/<archivo>`.

*Por qué así:* el índice es una proyección del grupo de medición que se lee de los archivos
entregados, de modo que si se agrega o se quita una consulta, el cuadro del documento cambia solo.
Reparto medido: 4 / 4 / 13 / 2 / 7 consultas por bloque, 5,154 líneas en total (4,583 en
`01_insumo`).

### `indice_secciones.csv` — el puente sección ↔ fragmento ↔ grupo

Lo escribe `secciones()` (`:39-65`): recorre los fragmentos en el orden del `MANIFIESTO`, parte
cada uno por encabezado con `r'<h([23])>(.*?)</h\1>'` (`:49`), separa número de título con
`r'^((?:\d+\.?)+|[A-D])\s+(.*)$'` (`:52`), y para el cuerpo de cada sección cuenta `<figure>` y
`<table>` y extrae los grupos con `re.findall(r'\{\{ev:(g\d+)\.', cuerpo)`, traducidos por el
diccionario `GRUPOS` (24 entradas con el nombre legible). Sumas medidas: 31 figuras y 63 tablas,
que casan con lo contado en los fragmentos.

**Es lo que permite ir de un párrafo al script que lo calcula sin preguntar.** Por eso de los tres
es el que más barato evita la observación de trazabilidad.

Aviso medido y no resuelto: el patrón no admite atributos, así que cualquier encabezado con
atributo queda fuera del índice **en silencio**. En TC VC ocurre una vez, con
`<h3 style="margin-top:0">Contenido</h3>` en `fragmentos/01_control.html:29`, y por eso el índice
tiene 100 filas y no 101. Se pregunta si es exclusión deliberada del título del índice —y entonces
va declarada como excepción, igual que las 14 de `trazabilidad.py`— o defecto a corregir.

### Cuándo se generan y qué los cierra

Se generan **al final**, después de ensamblar y de imprimir el PDF: el inventario cubre la carpeta
entera en las dos direcciones y el PDF es un archivo de la carpeta. El orden literal de ejecución
de las herramientas está en `CONTENIDO_Y_EJECUCION.txt`, paso 3.

Los cierra `revision_e2e.py` (125 líneas, 11 controles, `sys.exit(1)` si alguno falla):
archivos de la carpeta que no están en el inventario y filas del inventario que ya no están en la
carpeta (`:83-97`, los dos controles simétricos), y cada consulta del inventario existe en su
carpeta (`:62-66`).

## 3 · La depuración del código que viaja

**Limpiar es quitar ruido de comentario, nunca cambiar lo que el código hace.**

| Artefacto | Se conserva | Se quita |
|---|---|---|
| `.sql` | una sola cabecera de sección numerada `-- === N. TÍTULO ===` y el SQL | leyendas de placeholders, racional inline, notas de validación, cualquier otro comentario |
| `.sql` de `02_export` y `04_despliegue` | el marcador literal `<S3_DATOS>` que el área reemplaza | la leyenda que lo explica: eso va en `CONTENIDO_Y_EJECUCION.txt`, paso 1 |
| `.py` | docstring de contrato arriba, de una frase, que dice qué hace el módulo | racional inline, `TODO`, dudas, código muerto |
| cualquiera | — | rutas de la máquina donde se construyó |

Forma medida de la cabecera en TC VC: `-- 01. Construye la tabla de altas…`, y declara además
cuántos enunciados trae el archivo (`Scripts/01_insumo/01_Reproceso_tc_rd_m2.sql:1-6`). El
invariante es **una sola cabecera numerada y ningún otro comentario**; si la línea de «trae N
enunciados» se conserva, se conserva porque el calibrador lo confirma, no por omisión.

### El control es duro

Lo depurado **se corre y su salida coincide bit a bit por `sha256` con la del original, o no se
entrega.** No hay versión intermedia: o se corrige la depuración, o se entrega el original, y cuál
de las dos lo responde el calibrador (`references/preguntas.md`, pregunta 24).

Es el mismo patrón de la rama depurada de `calibracion_mlops`, **paso P11**, con
`cm_entrega.py depurar` y `cm_entrega.py verificar` y sus gates `D03` y `E01-E04` (cada query,
`inference.py`, `utils.py` y modelo de la depurada es el mismo, por `sha256`, que el que corrió).
**Remítete a ese paso en vez de reinventar el procedimiento**; aquí solo cambia el objeto:
`Scripts/` y `Pipeline/` en vez de la rama.

Para el SQL ya existen las dos herramientas que hacen la prueba: `limpiar_sql.py` (115 líneas) y
`cabeceras_sql.py` (141 líneas), que **comparan el SQL ejecutable antes y después y no escriben el
archivo si difiere en un solo carácter**.

*Por qué el control es duro:* REE entregó su SQL sin pasar por esa limpieza y dejó registrados sus
propios defectos en `doc_v2/evidencia/ev_zip.json` — `archivos_con_dos_sentencias: 9` y
`cabecera_50_pd_contradice_codigo: true`. **Una cabecera que contradice el código es peor que no
tener cabecera**: el validador la lee como declaración del autor.

Para las rutas locales el control ya está escrito: es el séptimo de `revision_e2e.py` (`:99-122`),
con el patrón `LOCAL` sobre `.py .sql .txt .html .json .csv .md`, excluyéndose a sí mismo porque
lleva el patrón escrito. Aplicado a REE da 27 archivos; a TC VC, 2.

### Qué se conserva lo confirma el calibrador

Un comentario que explica una decisión de negocio **puede valer más dentro del código que fuera**.
Caso real: `Pipeline/01_calibracion/config_tcvc.py:6-7` cita la decisión por su código —
«Decision A02 (ACUERDOS): flg_clean SE QUEDA como esta (UNCASHED es forward-desconocible en prod
→ scope-out seria look-ahead)». Ese comentario no es ruido: es el ancla del código a la bitácora.

Así que la depuración **se propone archivo por archivo y se pregunta** (P9, pregunta 23): qué
comentario sale y cuál se queda. Lo que nunca se pregunta es si se verifica el `sha256`: eso no es
una elección.

## 4 · El zip complementario

El zip acompaña al PDF y lleva **la carpeta `ENTREGA_<PRODUCTO>/` tal como quedó**, con el código
ya depurado y verificado. Nada más y nada menos.

| Lleva | Estado |
|---|---|
| `CONTENIDO_Y_EJECUCION.txt` con sus cuatro apartados | obligatorio |
| `Data/`, `Scripts/`, `Pipeline/`, `Documentación/` según el árbol de arriba | obligatorio |
| Los tres índices y el PDF, en `Documentación/` | obligatorio |
| La Ficha Técnica `C-01…C-16` con una fila por criterio | obligatoria por `R3`; **dónde vive no tiene fuente** — ninguna de las dos entregas medidas la tiene, y esa ausencia es la causa raíz de 7 de las 9 observaciones. Se propone `Documentación/ficha_tecnica_<prod>.yaml`, junto a los índices, y se pregunta |
| `decisiones_del_calibrador.md` y `dudas.md` del expediente | **propuesta**: en `config/`, que es donde REE guarda la bitácora gobernada. Se pregunta si viajan o se quedan en el trabajo |

| No lleva | Por qué |
|---|---|
| `__pycache__`, `_logs/`, `_revision/`, `*.bak` | bitácora de trabajo; TC VC excluye las dos primeras por código |
| `outputs/sql/` regenerado | se entrega lo que la cadena consume y publica (propuesta, se pregunta) |
| El maestro con identificadores y cualquier CSV crudo del banco | frontera de privacidad |
| `Respuesta_Validacion/` | es posterior a la entrega |
| Rutas, credenciales o nombres de máquina | control 7 de `revision_e2e.py` |

El zip **se arma después de que `revision_e2e.py` dé verde**, no antes: los dos controles de
inventario comparan la carpeta contra el CSV en ambas direcciones, y cualquier archivo creado
entre el índice y el zip los rompe.

## 5 · Comprobación final antes de enviar

| # | Qué se comprueba | Con qué | Si falla |
|---|---|---|---|
| 1 | Un solo archivo suelto en la raíz, y es `CONTENIDO_Y_EJECUCION.txt` con sus cuatro apartados (CONTENIDO, ORDEN DE EJECUCION, REPRODUCCION VERIFICADA, REQUISITOS) | lectura | no se envía: es lo único que el validador lee antes de abrir nada |
| 2 | `Documentación/` tiene el PDF y los tres índices, y nada más | lectura | se completa |
| 3 | Los 11 controles de cierre en verde | `revision_e2e.py` (`sys.exit(1)`) | se corrige; ninguna falla crítica sale a Validación |
| 4 | Ninguna cifra del texto escrita a mano; toda marca resuelve; todo resultado lo escribe un módulo que viaja; ningún módulo lee fuera de la raíz; ninguna cifra suelta dentro de una figura | `trazabilidad.py` (5 tramos + el de las figuras, con sus excepciones declaradas una a una) | se corrige |
| 5 | Todo resultado es más nuevo que su script y que los resultados de los que depende, con las dependencias leídas del código y no declaradas a mano | `frescura.py`, la regla del `make` de toda la vida | se recalcula el grupo. *Por qué:* así fue como el cuadro de controles llegó a declarar 532 controles en 18 grupos cuando ya eran 19, omitiendo uno entero en silencio — el armado resolvió todas sus marcas, el verificador no encontró fallas y el PDF salió bien |
| 6 | Cada `ev_<grupo>.json` cierra con `_controles {total, fallan, detalle}` y `detalle` vacío; la suma se publica como cifra del documento | `cierra()` + el grupo que lee los JSON (en TC VC: 717 controles en 24 grupos, 0 fallan) | se corrige el control que falla, no el umbral |
| 7 | Todo bloque con cifras lleva `_meta` completo | **hoy ninguna herramienta lo comprueba**: `grep '_meta'` sobre las 13 herramientas de TC VC da 0 hits. Es convención de autor | se pregunta si el skill añade el control y con qué contrato de claves |
| 8 | Cero rutas de la máquina en `.py .sql .txt .html .json .csv .md` | control 7 de `revision_e2e.py` | se quita la ruta y se vuelve a derivar del propio archivo |
| 9 | SQL depurado: una cabecera numerada por archivo y ningún otro comentario, con el SQL ejecutable idéntico antes y después | `limpiar_sql.py`, `cabeceras_sql.py` | no se escribe el archivo |
| 10 | Pipeline depurado reproduce sus resultados bit a bit por `sha256` | el patrón de `calibracion_mlops` P11 | o se corrige la depuración, o se entrega el original (se pregunta) |
| 11 | El PDF entregado es el que se imprimió | control 9: cada `<h2>` del HTML armado aparece en el texto del PDF, con `pymupdf` | se reimprime |
| 12 | Cada `D-xx` y cada `L-xx` está definida y citada al menos una vez fuera de su fila | controles 2 a 5 | se cita o se quita |
| 13 | Toda figura usada existe en `figuras/` y toda figura en disco se usa | controles 6 y 7 | se borra la huérfana |
| 14 | Ningún elemento más ancho que el área imprimible | `ancho_cuadros.py`, y en REE `buscar_desborde.py` | se corrige: un solo elemento ancho hace que el navegador achique **todo** el documento al imprimir |
| 15 | Ningún identificador en los JSON ni en `Data/`; del banco, solo agregados | puerta de privacidad de REE `unir_evidencia.py:17-19`; `_meta` del lote | se detiene y se limpia |
| 16 | La Ficha Técnica tiene las 16 filas con valor adoptado, evidencia y divergencia declarada | `assets/ficha_tecnica.yaml` | una fila sin valor detiene la entrega: es lo primero que el validador busca |
| 17 | El inventario cubre la carpeta entera en las dos direcciones, y el zip se arma **después** | controles 10 y 11 | se regenera el índice y se rearma el zip |

## Lo que este archivo deja abierto

Se pregunta con `AskUserQuestion` en P9, con el origen exigido en la respuesta:

1. Si `outputs/sql/` regenerado viaja o no, y la regla general que lo gobierna.
2. Si `_revision/` y los `.bak` se borran al empaquetar o se conservan fuera del inventario.
3. Dónde vive la Ficha Técnica dentro del árbol, y si `decisiones_del_calibrador.md` y `dudas.md`
   viajan en la entrega.
4. Qué contrato de claves exige el `_meta`, y si el skill añade la herramienta que lo comprueba —
   hoy no existe en ninguna de las dos entregas.
5. Si el encabezado con atributo excluido del `indice_secciones.csv` es excepción declarada o
   defecto a corregir en la plantilla.
6. Qué comentario del código se conserva por explicar una decisión de negocio, archivo por archivo.
