---
name: cacostat_formato_doc_metodologico
description: Formato de documento metodológico Interbank (HTML a PDF, no LaTeX). Produce documentos metodológicos en PDF con el formato exacto de Model Risk Management de Interbank (portada oscura con franja verde, Poppins, cabecera y pie con numeración, cajas Definición/Ejemplo/Nota/Decisión, cuadros con cabecera tinta, fórmulas KaTeX numeradas, paleta R0–R5), el mismo del documento "Score directo FEN v3". Úsala cuando se pida un documento metodológico, nota técnica o sustento para auditoría/validación en PDF "con el formato Interbank" o "como el del score directo", aunque no se nombre la skill. Escribe HTML A4 y lo imprime con Chrome headless; no usa LaTeX.
---

# Documento metodológico · formato Interbank

La referencia exacta es `ejemplo/metodologia_score_directo_v3.pdf` (26 páginas) y su fuente
`ejemplo/html/`. Todo documento nuevo debe verse igual: misma hoja de estilos, mismas fuentes, mismos
componentes. Solo cambian el contenido y las tres cadenas de cabecera/pie.

Colores, tipos de letra, tamaños y medidas exactas de cada elemento: `references/formato.md`.

## Flujo

1. **Crear el proyecto**
   `python scripts/construir_pdf.py nuevo <carpeta> <nombre>`
   Deja `<carpeta>/html/<nombre>.html` (copia de `assets/plantilla.html`), `html/ib.css`, `html/fonts/`
   y `<carpeta>/figuras/`. Las imágenes se referencian como `../figuras/x.png`.
2. **Cabecera y pie** en `html/ib.css`: reemplazar `{{ENCABEZADO_IZQ}}` (p. ej. "Score directo FEN v3 —
   Documento metodológico"), `{{ENCABEZADO_DER}}` ("Model Risk Management · Interbank") y `{{PIE_IZQ}}`
   ("Uso interno · Versión 1.0 · junio 2026"). No tocar nada más del CSS.
3. **Contenido**: llenar cada `{{...}}` de la plantilla; borrar o duplicar secciones según haga falta.
   Componentes y su HTML exacto: `references/componentes.md`. Orden y redacción: `references/estructura.md`.
4. **Figuras** (si hay): matplotlib con Poppins y las paletas de `references/figuras.md`.
5. **Imprimir y controlar**
   `python scripts/construir_pdf.py pdf <carpeta>/html/<nombre>.html`
   Genera `<carpeta>/<nombre>.pdf` y `<nombre>_miniaturas.png`. Debe terminar en `OK: formato conforme`.
   Ante cualquier FALLA, ver `references/qa_y_trampas.md`. Revisar siempre la hoja de miniaturas
   (páginas en blanco, títulos huérfanos, cuadros partidos).

## Reglas fijas

- Desarrollador: **Model Risk Management / Carlos Acosta**. Clasificación: **Uso interno**.
- Fecha = fecha de creación del documento que indique el usuario, no la de hoy. La misma en la portada
  (`3 de junio de 2026`), el control del documento (`03-jun-2026`) y el pie (`junio 2026`).
- Niveles R siempre con la paleta oficial (`rbadge r0`…`r5`): `#e2e8ee #ffe2a8 #ffbf6b #fb8c3c #ed5a25 #b81e16`.
- Cifras: solo las que salen del dato o del código; nunca redondear a mano ni inventar.
- No citar documentos internos que no se van a compartir (p. ej. el de trazabilidad).
- Fuentes de datos: tabla resumen en el capítulo de fuentes; enlaces, archivo, hoja y campos en el Anexo B.
- Requisitos: Chrome (o Edge), internet (KaTeX 0.16.11 desde jsDelivr), Python con `pymupdf`.
