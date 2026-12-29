# Control de calidad y trampas conocidas

`scripts/construir_pdf.py pdf` imprime con Chrome headless
(`--headless=new --no-pdf-header-footer --virtual-time-budget=25000 --print-to-pdf`) y controla:

| Control | Qué detecta | Causa típica → arreglo |
|---|---|---|
| Franja de la portada termina en y≈841 pt | Página achicada | Ver "escala" abajo |
| Cuerpo = 9.4 pt | Página achicada | Ver "escala" abajo |
| Glifos en fuente de reemplazo | Δ, →, ≈, ≤ en texto plano caen en Arial/Times | Escribirlos en KaTeX: `\(\Delta\)`, `\(\Rightarrow\)`, `\(\le\)` |
| Texto `\(`, `$$`, `\frac` visible | KaTeX no corrió | Sin internet, o error de sintaxis (`throwOnError:true` corta todo): revisar consola |
| `{{` visible | Marcador sin llenar | Llenarlo |
| Página casi vacía | Página en blanco | Contenido que llena justo la hoja; recortar o bajar un margen |

## Escala (la trampa principal)
Si **cualquier** elemento es más ancho que el área imprimible, Chrome achica *todo el documento*
(se vio 0.959) y el cuerpo deja de medir 9.4 pt. Culpables encontrados:
- SVG decorativo con `right` negativo (olas de la portada).
- Cuadro con muchas columnas `class="n"` (`nowrap`) dentro de media columna `.dos`.
- Fórmula KaTeX larga: partirla en dos líneas (`\begin{aligned}`) o bajar a `\small`.
- Grillas: usar siempre `minmax(0,1fr)` (ya está en `.dos`); `1fr` solo deja crecer al contenido.
- `<code>` largo sin espacios: `overflow-wrap:anywhere` ya está; no quitarlo.
Para encontrar al culpable: abrir el HTML en Chrome y en consola
`[...document.querySelectorAll('*')].filter(e=>e.getBoundingClientRect().right>document.documentElement.clientWidth+1)`.

## Paginación
- `break-inside: avoid` ya está en cajas, cuadros, filas, figuras, KPIs y pasos.
- Título de cuadro huérfano al pie de página: envolver `cap-t` + `table` en `<div class="evitar">`.
- Capítulo que debe caber en N páginas: `section class="cap compacta"`, recortar texto, y solo al final
  ajustar márgenes puntuales.
- Mirar siempre `_miniaturas.png`: los controles no ven huecos grandes ni figuras empujadas.

## Fuentes
- Poppins se carga con `url("fonts/…")` relativo a `ib.css`. `local("Poppins")` NO funciona en headless.
- La carpeta `fonts/` debe estar junto a `ib.css` (la crea `construir_pdf.py nuevo`).
- Las fuentes KaTeX_* y Consolas (`<code>`) son esperadas.

## Fechas y contenido
- La fecha es la de creación que indique el usuario, en los tres lugares (portada, control, pie del CSS).
  Buscar con `grep -i "nov\|dic\|202[0-9]"` que no quede otra fecha.
- No mencionar documentos internos no compartidos.
- Toda cifra del texto debe salir del dato; si se cambia el dato, regenerar figuras y cuadros.
