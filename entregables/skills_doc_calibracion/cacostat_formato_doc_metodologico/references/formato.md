# Ficha de formato (valores exactos de `assets/ib.css`)

## Página
| Elemento | Valor |
|---|---|
| Tamaño | A4 vertical (210 × 297 mm) |
| Márgenes | superior 22 mm · derecho 18 mm · inferior 20 mm · izquierdo 18 mm (ancho útil 174 mm) |
| Portada | sin márgenes, sin cabecera ni pie |
| Cabecera izquierda | título corto del documento · Poppins Medium 7.5 pt · `#878C8F` |
| Cabecera derecha | "Model Risk Management · Interbank" · Poppins Medium 7.5 pt · `#067A38` |
| Pie izquierdo | "Uso interno · Versión 1.0 · mes año" · Poppins Regular 7 pt · `#878C8F` |
| Pie derecho | "n / total" · Poppins Medium 7.5 pt · `#878C8F` |

## Colores
| Token | Hex | Uso |
|---|---|---|
| verde | `#05BE50` | identidad: franja de portada, número de capítulo, línea bajo h2, borde de KPI y de caja Definición |
| verde texto | `#067A38` | texto verde legible: h3, "Cuadro n." / "Figura n.", títulos de caja Definición, cabecera derecha |
| verde claro | `#E6F8EE` | fondo caja Definición, chip verde |
| tinta | `#0F191E` | texto, cabecera de cuadros, caja Decisión, fondo de portada |
| gris 1 | `#ECEDED` | fondo de pasos, `code`, separador del índice |
| gris 2 | `#D9DADB` | bordes de cuadros, KPIs y fórmulas |
| gris 3 | `#878C8F` | cabecera/pie, notas de fuente, número de fórmula |
| gris texto | `#4A5257` | lead, pies de figura, títulos de cuadro, etiquetas KPI |
| azul | `#0039A6` | caja Ejemplo (borde y título), enlaces, chip azul |
| azul claro | `#EAF0FA` | fondo caja Ejemplo |
| ámbar | `#B7791F` / `#FBF3E4` | caja Nota (borde y título / fondo) |
| fila par | `#F7F8F8` | cebra de cuadros |
| portada | degradado 160°: `#0F191E` → `#13262c` → `#0b3a24` | fondo; texto blanco, subtítulo `#D5DCDF`, área `#B9C2C6` |

Niveles R (oficial, mapa_fen_v3): R0 `#e2e8ee` · R1 `#ffe2a8` · R2 `#ffbf6b` · R3 `#fb8c3c` ·
R4 `#ed5a25` (texto blanco) · R5 `#b81e16` (texto blanco).

## Tipografía (Poppins, OFL 1.1, archivos en `assets/fonts/`)
| Elemento | Peso | Tamaño / interlineado | Color |
|---|---|---|---|
| Cuerpo `p`, `li` | Regular 400 | 9.4 pt / 1.58, justificado | tinta |
| Lead | Regular | 10.4 pt / 1.55 | gris texto |
| h1 portada | Bold 700 | 30 pt / 1.12 | blanco |
| Subtítulo portada | Regular | 12.5 pt / 1.45 | `#D5DCDF` |
| "DOCUMENTO METODOLÓGICO" | SemiBold 600 | 9 pt, mayúsculas, espaciado 3 px | verde |
| "Interbank" portada | Bold | 15 pt | blanco |
| Ficha portada: etiqueta / valor | SemiBold 7 pt mayúsc. / Regular 8.6 pt | — | verde / `#E6EBED` |
| h2 capítulo | Bold | 15 pt / 1.2 | tinta (número en verde) |
| h3 | SemiBold | 11 pt / 1.3 | verde texto |
| h4 | SemiBold | 9.6 pt | tinta |
| Índice | Regular | 10 pt (número SemiBold verde texto) | tinta |
| Título de caja | SemiBold | 7.6 pt, mayúsculas, espaciado 1.4 px | según caja |
| Texto en caja Ejemplo | Regular | 8.6 pt / 1.5 | tinta |
| KPI valor / etiqueta | Bold 16 pt / Regular 7.6 pt | — | tinta / gris texto |
| Paso: número / título / texto | Bold 13 pt / SemiBold 8 pt / Regular 7.2 pt | — | verde / tinta / gris texto |
| Cuadro: cabecera / celdas | SemiBold 7.8 pt / Regular 8.3 pt / 1.4 | — | blanco sobre tinta / tinta |
| Título de cuadro ("Cuadro n.") | SemiBold 7.8 pt | — | gris texto ("Cuadro n." en verde texto) |
| Nota de fuente | Regular 7.2 pt | — | gris 3 |
| Pie de figura | Regular 7.8 pt / 1.45 | — | gris texto ("Figura n." en verde texto) |
| Fórmula | KaTeX 10.5 pt, número 8 pt | — | tinta / gris 3 |
| `code` | Consolas 8.3 pt, fondo gris 1 | — | tinta |
| Sección compacta | 8.8 pt / 1.5 | — | tinta |

## Medidas de componentes
- Cajas: radio 6 px, relleno 3.5 × 4.5 mm, borde izquierdo 4 px, margen vertical 4 mm.
- h2 de capítulo: línea inferior verde 2.5 px, 2.5 mm debajo del texto.
- KPIs: 4 columnas, separación 3 mm, borde superior verde 3 px.
- Pasos: 5 columnas, separación 2 mm, radio 5 px.
- Figuras: ancho completo, `.media` 78 %, `.chica` 62 %; radio 4 px.
- Dos columnas: separación 5 mm; `.dos.mapa` 1.15 : 0.85.
- Portada: franja verde de 9 mm a la izquierda; bloque de título a 92 mm del borde superior; ficha a
  26 mm del borde inferior, 2 columnas, línea superior blanca al 18 %.
