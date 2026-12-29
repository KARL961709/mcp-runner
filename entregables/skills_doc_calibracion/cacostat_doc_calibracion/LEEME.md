# cacostat_doc_calibracion

Del `.zip` de una calibración de PD al documento metodológico, sin observaciones de documentación.
Construido el 2026-12-28 a partir de las 9 observaciones que Validación puso al documento de
TC Visión Cliente, y medido sobre **siete calibraciones reales**: TC VC, EC VC, PP VC, TC No Bank,
Reenganche, Origen Bank BN y Comportamental BN.

## Instalación

Copiar la carpeta completa a `~/.claude/skills/cacostat_doc_calibracion`. Se invoca con
`/cacostat_doc_calibracion` o diciendo «tengo el zip de la calibración».

### Hace falta un segundo skill

Este skill **prepara el contenido y la evidencia; no maqueta**. El HTML y el PDF los produce
`cacostat_formato_doc_metodologico`, que trae la plantilla, la hoja de estilos, las fuentes
Poppins y el control de calidad de la impresión. Sin él, el flujo llega hasta P7 y se detiene:
la evidencia queda lista y el documento final no se genera.

Copiar también esa carpeta a `~/.claude/skills/cacostat_formato_doc_metodologico`. Viene en el
mismo paquete.

**Requisitos de la máquina:** Python con `pymupdf`, y Chrome o Edge instalado (la impresión es
Chrome headless). El documento usa KaTeX desde jsDelivr, así que hace falta internet al imprimir.

## Qué hay

| | |
|---|---|
| `SKILL.md` | la espina: regla cero, las tres reglas y los diez pasos P0–P9 |
| `references/estructura.md` | el mapa de secciones: 61 núcleo / 39 módulo, con el «x de 7» de cada módulo |
| `references/criterios_manual.md` | los 16 criterios C-XX como obligaciones, y los 5 huecos que el Manual no fija |
| `references/reglas_antiobs.md` | las 27 reglas preventivas por familia: 13 automáticas, 14 manuales |
| `references/dudas_tipicas.md` | las 19 inconsistencias medidas entre las siete calibraciones |
| `references/evidencia.md` | el contrato de los `ev_*.py` y sus JSON |
| `references/entrega.md` | árbol, índices y depuración |
| `references/preguntas.md` | el catálogo de 24 preguntas por paso |
| `references/plan_y_tiempos.md` | cómo se arma el plan y el estimado |
| `references/frontera_skills.md` | qué hace este skill y qué hacen los otros |
| `scripts/inventariar.py` | lee el zip, lo clasifica y lo perfila |
| `scripts/lint_doc.py` | los controles mecánicos sobre el documento |
| `scripts/autoprueba.py` | regresión del linter contra el caso de referencia |
| `scripts/depurar.py` | limpia el código y prueba que hace lo mismo |
| `assets/senales_perfil.yaml` | las 26 piezas y cómo se detecta cada una |
| `assets/ficha_tecnica.yaml` | la Ficha Técnica C-01…C-16 que exige el Manual |
| `assets/rendimientos.yaml` | vacío a propósito: los tiempos los pone el calibrador |

## Las dos reglas que lo gobiernan

**Nada arbitrario.** Ningún umbral, corte ni tope sin origen citado. Donde el Manual no da cifra,
se pregunta y se exige el origen de la respuesta.

**El skill no decide.** Toda elección va por `AskUserQuestion` y espera confirmación. Lo que ya
tiene fuente —Manual, formato, expediente— no se pregunta: se cita.

## Comprobado

- `inventariar.py` sobre la entrega del TC VC detecta 22 de 26 piezas, y las 4 ausentes son
  exactamente Matriz de Fuentes, Diccionario de Datos, Ficha Técnica y varios submodelos.
- `lint_doc.py` sobre el documento observado devuelve las 4 causas raíz y encuentra por su cuenta
  dos observaciones literales del validador.
- `depurar.py` sobre el proyecto del TC VC: 21 archivos, 412 líneas de comentario fuera, 0 sin
  equivalencia probada.

No lleva datos: ni parquets, ni clientes, ni saldos.
