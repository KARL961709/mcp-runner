# Instalación — documentación de calibraciones PD

Dos skills, y hacen falta los dos. El primero prepara el contenido y la evidencia; el segundo
maqueta el PDF. Por separado el flujo se queda a medias: la evidencia sale, el documento no.

## Qué hacer

Copiar las dos carpetas a la carpeta de skills, dejando cada una con su nombre:

```
~/.claude/skills/cacostat_doc_calibracion/
~/.claude/skills/cacostat_formato_doc_metodologico/
```

En Windows eso es `C:\Users\<usuario>\.claude\skills\`. No hay que registrar nada más: Claude Code
lee las carpetas de ahí al iniciar sesión.

Se invoca con `/cacostat_doc_calibracion`, o diciendo «tengo el zip de la calibración» o «arma la
documentación de esta calibración».

## Qué hace cada uno

| | |
|---|---|
| `cacostat_doc_calibracion` | lee el `.zip` de la calibración, lo perfila, decide con el calibrador qué capítulos lleva el documento, arma la Ficha Técnica, monta la evidencia reproducible, redacta y pasa el linter |
| `cacostat_formato_doc_metodologico` | convierte ese HTML en el PDF con el formato Interbank: plantilla, hoja de estilos, fuentes Poppins, cabecera y pie, y el control de calidad de la impresión |

## Requisitos de la máquina

- **Python** con `pymupdf` (`pip install pymupdf`).
- **Chrome o Edge** instalados: la impresión es Chrome headless, no LaTeX.
- **Internet** al imprimir: las fórmulas se renderizan con KaTeX desde jsDelivr.

## La carpeta `ejemplo/`

El skill de formato trae, si tu copia la incluye, una carpeta `ejemplo/` con el PDF de referencia
del score directo y sus figuras: 5.7 MB. **No es una dependencia** — `construir_pdf.py` no la lee y
la impresion funciona sin ella; es la referencia visual de como debe verse el documento.

En la copia que viaja por el repo no va, para mantener la lista blanca angosta y porque es un
entregable interno real. Por eso el `SKILL.md` del skill de formato menciona
`ejemplo/metodologia_score_directo_v3.pdf` como su referencia exacta y esa ruta puede no existir.
Si la necesitas, pidela internamente.

## Si algo falla

- **«El documento final no se genera»** — falta el segundo skill, o falta Chrome.
- **«Fuente de reemplazo (ArialMT)»** en el control de calidad — hay un carácter fuera de Poppins
  en el HTML; normalmente una entidad HTML de un símbolo. Se reemplaza por su palabra.
- **«cuerpo en 8.3 pt, debe ser 9.4»** — si el documento es casi todo tabla, es falso positivo: la
  hoja declara los cuadros en 8.3 pt. El indicador real de que no hubo escalado es la franja de la
  portada.
