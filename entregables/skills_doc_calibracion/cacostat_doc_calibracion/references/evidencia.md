# Evidencia reproducible

Contrato del paso **P6**. Qué se mide, quién lo mide, dónde queda y cómo se demuestra que se puede
volver a medir. Todo lo que este archivo propone como contrato o como partición **se pregunta al
calibrador con `AskUserQuestion` antes de escribir un solo módulo** (regla cero): aquí hay el
procedimiento y lo medido en las entregas de referencia, no una decisión tomada.

Las dos entregas que se citan a lo largo del archivo:

| Entrega | Qué es | Papel aquí |
|---|---|---|
| `ENTREGA_TCVC` (TC Visión Cliente) | 271 archivos, 99 páginas, 24 grupos de evidencia | **esqueleto y controles**: es la que trae `trazabilidad.py`, `frescura.py`, `revision_e2e.py` y los tres índices |
| `ENTREGA_REE_FINAL` (PP Reenganche) | 503 archivos, 78 páginas, 27 módulos `ev_*.py` | **capas extra**: `specs/`, `claves/*.tsv`, `anotado/`, `evidencia/banco/`, `ev_zip.json` |

## 1. El principio

**Una cifra sin script que la reproduzca es la observación más barata de todas.** No se discute si
el número es correcto: se discute que nadie puede comprobarlo, y eso se observa en un renglón.

La regla la escribe el propio núcleo de la entrega de referencia: «Toda cifra del documento sale de
un modulo ev_<grupo>.py que importa de aqui. La cadena se implementa UNA sola vez: ningun modulo la
vuelve a escribir» (`ev_core.py:2-6`).

De ahí la cadena de custodia, que se recorre en los dos sentidos:

| Eslabón | Artefacto | Regla |
|---|---|---|
| 1. Texto | `fragmentos/*.html` | no lleva cifras: lleva marcas `{{ev:g1.clean.n#miles}}` |
| 2. Marca | `herramientas/ensamblar.py` | resuelve grupo + ruta + formato; si la ruta no existe, **detiene el armado** |
| 3. Resultado | `evidencia/ev_<grupo>.json` | un archivo por grupo, cada bloque con `_meta` y el cierre con `_controles` |
| 4. Módulo | `ev_<grupo>.py` | lo escribe entero; importa el núcleo y no reescribe la cadena |
| 5. Dato | parquet de `Data/` o consulta de `Scripts/` | lectura directa, sin intermediario a mano |

**El texto no puede quedar con una cifra inventada.** Por qué: `ensamblar.py:48-66` lanza `Falla` y
aborta cuando un token no resuelve —incluso sugiere claves cercanas—, así que una cifra que dejó de
existir al recalcular la evidencia rompe el armado en vez de sobrevivir impresa.

Frontera: este bloque **documenta y reproduce**, no audita. Si la medición contradice al expediente,
el paso se detiene y se diagnostica con el calibrador; no se emite veredicto propio.

## 2. El árbol del bloque

`Pipeline/02_evidencia_documento/` (160 archivos en TC VC, la carpeta más poblada de esa entrega):

```
ev_core.py                  la cadena escrita UNA sola vez + ventanas + métricas + ctl()/cierra()
ev_nucleo_control.py        reproduce la cadena contra el expediente antes de medir nada
ev_g1.py .. ev_gN.py        un módulo por grupo de medición
evidencia/ev_g*.json        un resultado por grupo, con _meta y _controles
fig_*.py  figuras/*.png     una figura por script; ninguna cifra escrita dentro
fragmentos/MANIFIESTO.txt + *.html    el texto, con tokens en vez de cifras
herramientas/*.py           ensamblar, trazabilidad, frescura, revisión e2e, índices
```

Tamaños medidos en TC VC: `ev_core.py` 331 líneas, los módulos de grupo de 198 a 447, las 13
herramientas 1,937 líneas en total (`wc -l herramientas/*.py`). En REE el mismo patrón existe
inflado, de 50 a 1,741 líneas por módulo (`ev_g9.py`): un módulo de mil líneas ya no se revisa.

## 3. El contrato del bloque `_meta`

### 3.1 Lo que está medido, antes de proponer nada

| Entrega | Bloques | Con `_meta` | Forma |
|---|---|---|---|
| TC VC | 176 | 148 | contrato **fijo de 4 claves**: `poblacion`, `ventana`, `agregacion`, `n` (148/148 cada una); `meses` en 8 bloques, `malos` y `origen_tasa_produccion` en 1 |
| REE | 292 | 215 | **~150 claves distintas**: `poblacion` 180, `agregacion` 177, `ventana` 139, `fuente` 63, `nota` 62, `regla` 20, `que` 18, `determinismo` 3; el resto de un solo uso |

Dos hechos que mandan sobre cualquier propuesta:

- `que`, `fuente` y `determinismo` **no existen en TC VC**: `grep '"fuente"'` y `grep 'determinis'`
  sobre sus 24 JSON = 0 hits. No se puede escribir que el contrato de referencia los trae.
- **Nadie valida el contrato hoy**: `grep '_meta'` sobre las 13 herramientas de TC VC = 0 hits. Se
  sostiene por disciplina del autor de cada módulo, no por control.

### 3.2 El contrato que el skill propone, campo por campo

Es una **propuesta de alcance**, más estricta que las dos entregas, y por eso es la primera pregunta
de P6. No se escribe ningún módulo hasta que el calibrador confirme el juego de campos.

| Campo | Qué dice | Cuándo | Por qué |
|---|---|---|---|
| `que` | la cifra en una frase, con el criterio del Manual si lo hay | siempre | un bloque sin enunciado obliga al validador a deducirlo del nombre de la clave |
| `poblacion` | el filtro exacto, en los términos del dato | siempre | es el primer grado de libertad con que dos personas honestas sacan números distintos |
| `ventana` | `AAAAMM-AAAAMM` y los meses excluidos | siempre | el segundo grado de libertad |
| `agregacion` | por cuentas / media de medias / por mes, y la fórmula | siempre | el tercero: la misma población y ventana dan dos cifras según cómo se agregue |
| `n` | el conteo sobre el que se calculó | siempre | **es el testigo**: si el `n` no coincide, el filtro no es el mismo aunque la fórmula sí |
| `fuente` | `archivo:línea` del script y del dato que se leyó | siempre | ancla la cifra a su artefacto (R2 del skill) |
| `determinismo` | «sin muestreo ni semillas», o la semilla y el generador | si hay o podría haber aleatoriedad | sin eso, una cifra de bootstrap no se puede repetir |
| `limitacion` | qué vuelve frágil a esta cifra y en qué dirección | si la hay | una limitación declarada en el `_meta` viaja con la cifra, no se pierde al copiarla |

Ejemplo real del contrato corto, literal (`evidencia/ev_g1.json`, bloque `clean`, escrito en
`ev_g1.py:57-64`):

```json
{"_meta": {"poblacion": "clean del ajuste", "ventana": "202311-202507",
           "agregacion": "conteo de filas; RD por cuentas", "n": 230744},
 "n": 230744, "malos": 19325, "rd": 0.08375082342336096, "meses": 21}
```

Ejemplo real del contrato largo, el mejor del expediente REE (`doc_v2/evidencia/ev_manualg.json`,
`_meta` de cabecera): `que` = «garantias de la seccion 6 del Manual de Desarrollo de Calibracion de
PD: preservacion (C-14) y monotonicidad (6.3), medidas sobre la cadena V2.0»; `poblacion` = «POB_ANCLA
(flg_clean = 1, pd y target_12m no nulos)»; `ventana` = «Z1 202401-202509 (21 meses)»; `agregacion` =
«por cuentas-mes; pooled y por celda (DEP / NO DEP); nada mes a mes»; `fuente` = «ev_core.py (frame P
de la cadena V2.0, ya asertada)»; `deterministico` = «bootstrap con numpy.random.default_rng y
semillas fijas 20261201 / 20261202»; `privacidad` = «solo agregados: conteos, tasas y estadisticos».

Y el caso en que el `_meta` carga además el criterio y su dominio (`ev_manualc.json`, bloque
`c13_lambda_mle`): `criterio` cita `C-13` literal, `dominio_explorado` dice «[-1.00, 3.00] con paso
0.01 (…) Se explora por debajo de 0 y por encima de 1 A PROPOSITO», e `intervalo` nombra el umbral
con su distribución. **Ese bloque es el modelo a seguir cuando la cifra responde a un criterio del
Manual**: el criterio va citado dentro del `_meta`, no sólo en la prosa.

### 3.3 Reglas duras del `_meta`

1. **Ningún bloque con cifras sale sin `_meta`.** Por qué: en TC VC quedaron 28 bloques de 176 sin
   él, y son exactamente los que un validador no puede rehacer sin preguntar.
2. **El `_meta` se escribe en el módulo, nunca a mano en el JSON.** Por qué: `ev_zip.json` de REE es
   un artefacto redactado a mano dentro de una carpeta cuyo lema es que ninguna cifra se escribe a
   mano —`grep 'ev_zip' --include=*.py` sobre `doc_v2` = 0 hits—; el skill propone convertirlo en
   `ev_zip.py` y lo pregunta.
3. **Toda clave nueva se justifica o no entra.** Por qué: REE llegó a ~150 claves distintas, la
   mayoría de un solo uso, y un contrato con 150 formas no es un contrato.
4. **El contrato se controla por script.** El skill propone añadir `herramientas/contrato.py` que
   recorra los JSON y exija los campos confirmados en todo bloque con cifras, y lo pregunta, porque
   hoy ese control no existe en ninguna de las dos entregas.
5. **Donde el Manual no fija el umbral, el `_meta` dice de dónde sale.** Nunca «según el Manual» algo
   que el Manual no dice; el origen lo da el calibrador y queda citado (ver `references/preguntas.md`,
   pregunta 15).

## 4. La cadena se escribe una sola vez

`ev_core.py` es el único archivo donde vive la cadena. Todo lo demás hace `import ev_core as C`.

Orden interno medido en TC VC:

| Pieza | Líneas | Qué fija |
|---|---|---|
| Rutas | `:19-26` | `BASE/RAIZ/DATA/CAD/EVID/FIGS` **derivadas del propio archivo**, nunca absolutas |
| Ventanas con nombre | `:32-47` | `FIT_INI/FIT_FIN`, `Z2`, `HIST`, `EXCL_COVID`, `EXCL_INFLA` y el diccionario `VENTANAS` |
| Celdas y entidades | `:49-` | la partición, una sola vez |
| Parámetros desplegados | `:58-80` | `PAR = json.load(coeficientes_finales.json)`: rho, beta, mu, cap, lambda, delta por celda, LRA, MoC |
| Lectores de dato | `:90-125` | `ajuste()`, `panel()`, `poblacion()`, `scoreada_sin_madurez()` |
| La cadena | `:128-161` | curva, factor, desplazamiento, cadena |
| Métricas | — | EC y sus tres agregaciones, IC de Jeffreys, banda de Vasicek, rho, Hosmer-Lemeshow, Gini |
| Autocontrol | `:300-331` | `ctl()`, `controles()`, `cierra()` |

**Los parámetros desplegados se cargan del JSON del pipeline, no se teclean.** Por qué: si el
calibrador recalibra y cambia un coeficiente, la evidencia tiene que moverse con él; un número
tecleado en el módulo publica el valor viejo sin que nada lo delate.

**Las ventanas van como constantes con nombre y con su comentario de una línea** (`ev_core.py:33`:
`FIT_INI, FIT_FIN = '202311', '202507'  # ventana de ajuste: score disponible y objetivo maduro`).
Por qué: una ventana repetida en 24 módulos se corrige en 23.

**La única segunda escritura legítima de la cadena es la que existe para ser comparada.** `ev_g2.py`
define `pasos()` —«la cadena tal como la escribe el documento, compuesta con las piezas del
núcleo»— y la contrasta fila a fila con `C.cadena()`; el resultado se publica como cifra:
`reproduccion = {max_dif_clean: 0.0, max_dif_dirty: 0.0}` sobre n 253,544. Cero exacto, no «del
orden de».

**Ningún módulo lee fuera de la raíz de la entrega.** Por qué: `doc_v2/ev_core.py:30` y `:37` de REE
apuntan a `C:\Users\...\Downloads\...`, de modo que su motor de evidencia no importa si esas dos
carpetas no están en la máquina: **la entrega REE no se puede rehacer desde el zip**. En TC VC el
mismo barrido da 2 archivos de 204 (uno es el propio verificador, que lleva el patrón escrito).

## 5. El control previo: antes de medir, se reproduce

`ev_nucleo_control.py` (113 líneas) es el **primer script que se corre y el único que puede detener
el paso**. No mide nada del documento: comprueba que el núcleo reproduce el expediente desplegado.
Si no reproduce, **no se mide: se diagnostica** y se abre la duda `U` correspondiente.

Lo que asserta en TC VC, con el valor esperado y su fuente escritos en la llamada:

| Control | Esperado | Fuente declarada |
|---|---|---|
| `clean n` | 230744 | medido en el ajuste |
| `clean RD` | `C.MOC['pd_pre']`, tol 1e-6 | `moc.pd_pre` del expediente |
| `dirty n` / `dirty RD` | `PAR['dirty']['n']` / `C.LRA_DIRTY` | expediente |
| `PD clean reproduce el ancla` | `C.MOC['pd_pre']`, tol 5e-5 | cadena del SQL desplegado |
| `ancla <celda>` (×6) | `C.LRA_CELDA[k]`, tol 1e-4 | `lra` del expediente |
| `rho por momentos` | `C.RHO_MEDIDO`, tol 1e-5 | `rho_raw` del expediente |
| `centro mu`, `pendiente del panel` | `C.MU`, `C.BETA_PANEL` | expediente |
| las dos series de mora coinciden en `n` y en `malos` | 0 | agregado contra registros |

Reglas del control previo:

1. **`ctl()` registra y no interrumpe** (`ev_core.py:300-311`). Por qué: una `assert` en el primer
   control esconde los otros veinte; el objetivo es el parte completo de qué reproduce y qué no.
2. **Cada control nombra la fuente de su valor esperado**, quinto argumento de `ctl()`. Un esperado
   sin fuente es un número inventado con disfraz de control.
3. **La tolerancia también tiene origen.** Si el expediente no la fija, se pregunta y se cita la
   respuesta; no se escribe una tolerancia redonda porque «pasa».
4. **`cierra()` escribe el JSON con el bloque `_controles`** de forma fija `{total, fallan, detalle}`,
   y `detalle` lista sólo los que fallan: un JSON sano termina con `"detalle": []`.
5. **El recuento de controles es una cifra del documento, no una afirmación.** En TC VC: 717
   controles en 24 grupos, 0 fallan, y el reparto lo publica el grupo 18 leyendo los 24 JSON.

## 6. Un grupo por capítulo

### 6.1 Cómo se reparten

La unidad es **un bloque de medición**, y el mapa grupo ↔ sección se publica en
`Documentación/indice_secciones.csv`, columna `grupos` (en plural: una sección puede tomar cifras de
varios grupos, y los extrae `indice_entrega.py` con `re.findall(r'\{\{ev:(g\d+)\.', cuerpo)`).

En REE el reparto es literalmente por capítulo (`ev_g1..ev_g9`, más `ev_core`, `ev_banco`,
`ev_aperturas`, `ev_manualc`, `ev_manualg` y otros temáticos). En TC VC son 24 grupos para 16
capítulos y 4 anexos. **El skill propone el reparto a partir del mapa de capítulos de P2 y lo
pregunta**; no lo fija por su cuenta.

Catálogo medido de TC VC (`herramientas/indice_entrega.py`, diccionario `GRUPOS`, 24 entradas), que
sirve como punto de partida para proponer el reparto y se confirma con el calibrador:

| Grupo | Mide |
|---|---|
| g1 | poblaciones, ventanas y celdas |
| g2 | reproducción de la cadena desplegada |
| g3 | selección y forma del calibrador |
| g4 | anclaje por celda |
| g5 | correlación de activos |
| g6 | variable macro, factor y series |
| g7 | panel de entidades |
| g8 | centro y acotamiento del factor |
| g9 | carga de ciclo de la capa clean |
| g10 | sensibilidad al ciclo de las dos capas |
| g11 | mecanismo del episodio del nodo 3 |
| g12 | carga de ciclo de la capa dirty |
| g13 | calce y discriminación |
| g14 | margen de conservadurismo |
| g15 | ventana con score y sin objetivo maduro |
| g16 | trazabilidad del insumo |
| g17 | parámetros de la familia |
| g18 | consultas de la entrega y estado |
| g19 | estado mensual y semáforo |
| g20 | embudos de población y de macro |
| g21 | catálogo macro y embudo de la variable |
| g22 | trazabilidad de las fuentes |
| g23 | calce y estado por nodo |
| g24 | proyector de madurez |

Los módulos que **se miden a sí mismos** son parte del reparto, no un extra: g18 publica el
inventario de las consultas y el estado de los controles; g22 dice «de que tabla madre sale cada
pieza del insumo, leido de las consultas entregadas (…) de modo que ningun numero de esta seccion
esta escrito a mano» (`ev_g22.py:2`).

### 6.2 Cómo se nombran

| Elemento | Nombre | Regla |
|---|---|---|
| Módulo | `ev_g<N>.py` | el prefijo `ev_` lo explota el inventario: rotula «medición en que se apoya el documento» antes de mirar la carpeta (`indice_entrega.py:98-113`) |
| Resultado | `evidencia/ev_g<N>.json` | mismo sufijo que el módulo, sin excepción |
| Figura | `fig_g<N>_<asunto>.py` → `figuras/<mismo>.png` | una figura por script, y ninguna cifra escrita dentro |
| Token | `{{ev:g<N>.<ruta>#<formato>}}` | el primer segmento nombra el archivo, el resto la ruta dentro de él |
| Grupo temático extra | `ev_<nombre>.py` | sólo con nombre legible (`ev_banco`, `ev_manualc`), nunca sufijo de parche |

**Nada de sufijos de parche.** Por qué: REE terminó con `ev_g4x`, `ev_g5x`, `ev_g7m`, `ev_g8x`,
`ev_v1v2`, `ev_v1v2z2`; nadie puede decir de memoria qué mide `g8x` ni qué sección lo usa, y REE no
tiene índice de secciones para averiguarlo (`find -iname "indice*"` sobre toda la entrega = 0 hits).

### 6.3 Cabecera física uniforme

Todos los módulos de TC VC comparten seis convenciones (`ev_g1.py:1-14` y los 23 restantes):

1. `# -*- coding: utf-8 -*-`.
2. Docstring de **una frase** que dice qué mide el grupo. Ejemplo literal, `ev_g13.py:2`: «Calce y
   discriminacion de la cadena desplegada: EC por poblacion, celda, ventana y mes, bondad de ajuste
   por tramos, Gini y banda de Vasicek».
3. `sys.path.insert(0, str(Path(__file__).resolve().parent))` con el comentario «el nucleo vive
   junto al modulo».
4. `import ev_core as C`.
5. `sys.stdout.reconfigure(encoding='utf-8')`.
6. Cierre con `C.cierra('<grupo>', bloque)`, siempre la última línea ejecutable.

### 6.4 Frescura: la trampa que ningún otro control ve

Varios grupos leen el JSON de otros. Si uno se regenera después, el que lo lee publica cifras viejas
**y nada lo delata**: el armado resuelve todas sus marcas, el verificador no encuentra fallas y el
PDF sale bien.

`herramientas/frescura.py` (68 líneas) aplica la regla del `make`: un resultado es fresco si es más
nuevo que su script y más nuevo que todos los resultados de los que depende. Las dependencias **no
se declaran a mano**: se leen del código con `re.findall(r'ev_(g[0-9]+)\.json', codigo)`, con un
caso especial para el módulo que los barre todos (`EVID.glob`).

Por qué existe: «Asi fue como el cuadro de controles llego a declarar 532 controles en 18 grupos
cuando ya eran 19 grupos, omitiendo uno entero en silencio» (`frescura.py:2-13`). REE no tiene
equivalente (`find -name 'frescura*'` = 0 hits).

## 7. La traza de una cifra, de punta a punta

Procedimiento de siete pasos. Se corre **al menos una vez por entrega, sobre una cifra que el
documento repita en varios sitios**, y queda escrito en el documento. Ejemplo recorrido y reproducido
en TC VC: las **230,744** cuentas de la capa clean de la ventana de ajuste, que el documento imprime
en seis sitios distintos.

| Paso | Qué se abre | Qué se comprueba | En el ejemplo |
|---|---|---|---|
| 1. El texto | el fragmento HTML | que **no hay cifra, hay token** | `fragmentos/c01.html:144`: «{{ev:g1.clean.n#miles}} cuentas»; la misma cifra en `01_control.html:17`, `03_resumen.html:21` y `c01.html:121` |
| 2. El token | `herramientas/ensamblar.py` | que la marca resuelve y el formato es el declarado | `g1` nombra el archivo, `clean.n` la ruta, `#miles` el formato `{:,.0f}`; si no resuelve, `busca()` lanza `Falla` y el armado se detiene |
| 3. El JSON | `evidencia/ev_g1.json` | que el bloque trae `_meta` completo y la cifra | `clean`: `_meta` con población, ventana, agregación y `n` 230744; `n` 230744, `malos` 19325, `rd` 0.08375082342336096 |
| 4. El módulo | `ev_g1.py` | qué líneas arman el bloque | `:13` hace `cl = C.poblacion(d, 'clean')`; `:57-64` arma el bloque con `len(cl)`, `int(cl.target_12m.sum())` y `float(cl.target_12m.mean())` |
| 5. La población | `ev_core.py` | el filtro exacto y la ventana | `:111-119`: `flg_ibk==1 AND flg_clean==1 AND pd_raw.notna() AND target_12m.notna()` y `codmes` entre `FIT_INI`/`FIT_FIN` = `'202311'`/`'202507'` (`:33`) |
| 6. El dato | `ev_core.py:96-100` | qué archivos se leyeron y cuántas filas | `ajuste()` lee con glob recursivo los 9 parquets de `Data/tcvc_fit/`: 1,929,972 filas × 22 columnas |
| 7. La consulta | `Scripts/` | qué SQL escribió esos archivos | `02_export/e01_export_ibk_fit.sql:3-8` (`CREATE TABLE … AS SELECT 22 columnas FROM disc_model_owner.ds_adm_tcbank_cal WHERE flg_ibk = 1`), y la tabla madre en `01_insumo/04_Reproceso_tc_rd_m2_nodos_vc.sql:28` |

**Cierre de la traza**: se reejecutan los pasos 5-6 con un script independiente y se comparan los
tres valores. En el ejemplo dieron `n = 230744`, `malos = 19325`, `rd = 0.08375082342336096` —los
tres idénticos al JSON, el último hasta el dígito 17—. La cadena cierra.

### 7.1 Los cinco tramos que lo controlan para todas las cifras

El rastreo manual no basta: `herramientas/trazabilidad.py` (178 líneas) lo comprueba para todas.
Sus tramos, como los enuncia su docstring (`:2-14`):

1. **texto → marca**: ninguna cifra del texto está escrita a mano, todas entran por marca.
2. **marca → medición**: toda marca resuelve contra un archivo de resultados de un grupo.
3. **medición → módulo**: todo archivo de resultados lo escribe un módulo que viaja en la entrega.
4. **módulo → dato**: todo módulo lee del extracto, del panel o de otro resultado, y nada más.
5. **cifras dentro de una figura**: «Como son imagen, el verificador de redaccion no las ve». Se
   resuelve parseando cada `fig_*.py` con `ast` y buscando literales numéricos en las llamadas que
   dibujan (`set_title`, `text`, `annotate`, `legend`, …), con un patrón neutro que deja pasar años,
   `codmes` y constantes de formato, y **14 excepciones declaradas una a una con su razón** en el
   diccionario `PERMITIDAS`.

Más el control que cierra la caja: la lista `FUENTES` está **vacía a propósito** y el comentario lo
explica —si vuelve a tener una entrada, es que algo se lee desde fuera de la carpeta—, y el control
«ningún módulo lee fuera de la raíz» busca `RAIZ.parents` en el código. Medido en la corrida
entregada: 3,076 marcas, 2,178 distintas, 24 grupos.

**Toda excepción va declarada con su razón, nunca como efecto de un patrón.** Por qué:
`indice_entrega.py:49` usa `r'<h([23])>(.*?)</h\1>'`, que no admite atributos, y por eso
`<h3 style="margin-top:0">Contenido</h3>` quedó fuera del índice en silencio: 100 filas y no 101.

### 7.2 Qué hacer con una cifra que no se puede trazar

Tres salidas, y la elige el calibrador (`references/preguntas.md`, pregunta 18): **medirla de nuevo**
con su módulo, **citarla por el archivo del expediente donde vive** declarando que no se recalcula, o
**sacarla del documento**. No hay una cuarta.

## 8. Reproducibilidad

| Regla | Cómo se cumple | Por qué |
|---|---|---|
| **Sin red** | todo sale de `Data/`, del panel o de otro JSON; lo que vino de una API viaja volcado a CSV en `Data/` con su diccionario y su catálogo | una cifra que depende de que un servicio responda hoy no se puede reproducir mañana |
| **Sin rutas absolutas** | rutas derivadas de `Path(__file__)` (`ev_core.py:19-26`) | con dos rutas a `Downloads`, la entrega REE no se puede rehacer desde el zip |
| **Sin aleatoriedad sin semilla** | `_meta.determinismo` declara «sin muestreo ni semillas: todo es conteo y cuantiles exactos», o la semilla y el generador | dos corridas con números distintos son dos documentos distintos |
| **Semillas fijas y declaradas** | ejemplos reales: «semilla 202610 (config_ree.RANDOM_SEED), generador nuevo por cada placebo» (`ev_g4x`) y «bootstrap con numpy.random.default_rng y semillas fijas 20261201 / 20261202» (`ev_manualg.json`) | una semilla que vive sólo en el código no acompaña a la cifra cuando la copian |
| **Frescura** | `frescura.py` sobre las dependencias leídas del código | el incidente de los 532 controles del §6.4 |
| **Autocontención** | barrido con el patrón de `revision_e2e.py:102` (`[A-Za-z]:[\/]{1,2}(?:Users\|Documents\|Temp)\|/Users/\|/home/\|mcp-runner\|AppData`) | TC VC: 2 archivos de 204. REE: 27 de 333 |
| **Orden de ejecución declarado** | `CONTENIDO_Y_EJECUCION.txt` en la raíz, con el orden y el apartado de reproducción verificada | el validador corre, no adivina |

### 8.1 Lo que sólo se puede medir en el banco

Patrón de REE, recomendado cuando parte de la evidencia no corre en la estación de trabajo. Las
consultas se corren en el banco y vuelven como **lote fechado y crudo**:
`evidencia/banco/lote_20261130_2041.txt`, con cabecera «LOTE ATHENA 2026-11-30 20:41 / 7/7 ok
base=disc_model_owner», una línea por consulta con estado, filas y segundos, y el volcado CSV de
cada una bajo su título.

Lo consume `ev_banco.py` (298 líneas), que declara el contrato en su docstring: lee el lote «tal como
volvio: solo agregados» y escribe `ev_banco.json`; **ninguna cifra se escribe a mano**. Y lo verifica:
`:65` aborta con «el lote debe traer 7 consultas ok; trae %d». El `_meta` deja constancia de la
frontera: «lote del banco 2026-11-30 20:41 (mcp-runner): solo agregados; los CSV no salen del banco».

### 8.2 El acta de recepción del zip

La primera medición del skill es sobre el propio expediente recibido. REE la publica como
`ev_zip.json` (1,714 bytes) con seis bloques: `identidad_master` (130,372 filas, 130,372 llaves
únicas, 130,372 cruzan, `solo_zip` 0, `solo_master` 0, 44 columnas comparadas, 0 con diferencias),
`fuente_pd`, `marca_reenganche`, `ventanas_sql`, `perimetro` y —lo que casi nadie escribe— `DEFECTOS`
(«archivos_con_dos_sentencias» 9, «cabecera_50_pd_contradice_codigo» true,
«cruce_pd_sin_proteccion_duplicados» true).

**Los defectos del expediente se publican como cifra, no se omiten.** Un defecto declarado es una
limitación `L-XX`; un defecto callado que Validación encuentra es una observación.

## 9. Privacidad

1. **Sólo agregados.** Conteos, tasas y estadísticos. Ningún identificador de cuenta ni de cliente
   sale en un JSON, ni siquiera dentro de un ejemplo.
2. **Puerta por script, no por criterio.** `unir_evidencia.py:17-19` recorre cada JSON y aborta con
   `PRIVACIDAD: %s en %s` si encuentra `key_value`, `cod_cli` o `id_value`. Se corre antes de armar;
   ninguna cifra llega al documento sin pasar por ahí.
3. **El extracto que viaja va a grano cuenta-mes y sin identificadores** (`Data/<prod>_fit/`).
4. **Una fila real se publica por sus escalas, nunca por su llave.** El ejemplo paso a paso de
   `ev_g2.json` (`ejemplo_clean` / `ejemplo_dirty`) toma la mediana por PD del subconjunto y muestra
   celda, `pd_raw`, tramo de la isotónica, probit, delta, término de ciclo, `pd_ttc` y `pd_pit`: el
   validador la rehace con una calculadora y no hay nadie identificable en ella.
5. **La frontera queda escrita en el `_meta`**, con el campo `privacidad` o dentro de `fuente`, como
   en el lote del banco del §8.1. Lo que no se declara, el validador lo pregunta.
6. **El verificador de fragmentos también busca rastros internos**: `verificar_fragmento.py:2-19`
   trata como error `key_value`, `cod_cli`, `id_value`, rutas `C:\`, `.py` y hashes dentro del texto.

## 10. Controles de cierre del bloque

Ninguno es opcional, y **ninguna falla crítica sale a Validación** (P8 del skill).

| Control | Exige | Si falla |
|---|---|---|
| `ev_nucleo_control.py` | que el núcleo reproduzca el expediente | se detiene P6 y se diagnostica con el calibrador |
| `_controles` de cada JSON | `fallan = 0` en los N grupos | se corrige el módulo o se abre duda `U` |
| `contrato.py` (propuesto) | `_meta` completo en todo bloque con cifras | se completa el `_meta` |
| `frescura.py` | cada resultado más nuevo que su script y que sus dependencias | se reejecuta en orden |
| `trazabilidad.py` | los cinco tramos + las cifras dentro de figuras | se ancla la cifra o se quita |
| `revision_e2e.py` | 11 controles de carpeta y documento, con `sys.exit(1)` | se corrige antes de empaquetar |
| barrido de rutas locales | 0 archivos con ruta de máquina, salvo excepción declarada | se parametriza la ruta |
| puerta de privacidad | 0 apariciones de identificadores | se corta ahí: no se arma |

## 11. Lo que se pregunta en P6

Además de las preguntas 17 y 18 de `references/preguntas.md` —población, ventana y agregación de cada
grupo, y qué hacer con una cifra que no se puede reproducir—, el paso abre cuatro preguntas de
alcance que **no tienen fuente y por tanto no se deciden**:

1. **El juego de campos del `_meta`** (§3.2): el contrato propuesto de siete campos es más estricto
   que el de ambas entregas de referencia. Se muestra lo medido y se pregunta.
2. **Si se añade `contrato.py`** o el contrato queda como convención documentada, sabiendo que hoy
   `grep '_meta'` sobre las herramientas da 0 hits.
3. **El reparto de grupos y su mapa a capítulos** (§6.1), partiendo del catálogo propuesto.
4. **Si el acta del zip se escribe como `ev_zip.py`** —con su `_meta` y sus controles, como cualquier
   otra medición— o se deja como acta manual.

Y una que cambia el primer gate: **qué trae realmente el zip del calibrador**. En REE el zip recibido
contenía sólo la cadena SQL del insumo («cadena SQL del insumo entregada por el usuario el 2026-11-30
(sql.zip)»), no el pipeline ni los archivos fuente. Si falta una de las tres piezas, se pide, y
mientras tanto se declara qué no se pudo medir.
