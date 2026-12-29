# Componentes (HTML exacto)

Todos están definidos en `assets/ib.css`. No agregar estilos en línea salvo márgenes puntuales
(`style="margin-top:0"`) para ajustar la paginación. Ejemplo de uso real de cada uno:
`ejemplo/html/metodologia_score_directo_v3.html`.

## Estructura de página
| Componente | HTML | Uso |
|---|---|---|
| Portada | `<section class="portada">` … (copiar de la plantilla) | Única; va sin cabecera ni pie (`@page portada`). |
| Capítulo | `<section class="cap"><h2><span class="num">3</span>Título</h2>` | Empieza en página nueva y lleva línea verde bajo el título. |
| Sin salto | `<section>` sin `cap` | Control del documento + índice (comparten página). |
| Subtítulo | `<h3>Paso 1 · Nombre</h3>` | Verde, 11 pt. |
| Sub-subtítulo | `<h4>` | Tinta, 9.6 pt; en columnas con `style="margin-top:0"`. |
| Entrada | `<p class="lead">` | Primer párrafo del resumen ejecutivo. |
| Salto forzado | `<div class="salto"></div>` | Solo si la paginación lo exige. |
| Bloque indivisible | `<div class="evitar">` | Envuelve título de cuadro + cuadro, o figura + texto. |
| Sección compacta | `<section class="cap compacta">` | Texto a 8.8 pt para cerrar un capítulo en N páginas. |

## Cajas
```html
<div class="caja def"><div class="tit">Definición · Nivel R</div><p>…</p></div>     <!-- verde -->
<div class="caja ej"><div class="tit">Ejemplo · Paramonga (150202)</div><p>…</p>$$…$$</div>  <!-- azul -->
<div class="caja nota"><div class="tit">Dos particularidades del filtro</div><p>…</p></div>  <!-- ámbar -->
<div class="caja clave"><div class="tit">Decisión · Solo la vertiente del Pacífico</div><p>…</p></div>  <!-- tinta -->
```
Título de caja: `Tipo · contenido concreto`. El texto de `.ej` dentro de capítulos baja a 8.6 pt.

## Resumen numérico
```html
<div class="kpis">  <!-- exactamente 4 -->
  <div class="kpi"><div class="v">1,890</div><div class="l">distritos en la tabla (ubigeo INEI)</div></div>
</div>
<div class="pasos">  <!-- exactamente 5 -->
  <div class="paso"><div class="k">1</div><div class="t">Universo</div><div class="d">Una frase.</div></div>
</div>
```

## Fórmulas (KaTeX)
```html
<div class="formula"><div class="eq">\(\mathrm{score}_i=\mathrm{pac}_i\cdot(\mathit{sev}_i+\mathit{rec}_i)\)</div><div class="nro">(1)</div></div>
```
En línea: `\(x_i\)`. En bloque dentro de cajas: `$$…$$`. Numeración correlativa (1), (2)… en todo el documento.
Miles en KaTeX: `3{,}052`. Nombres de variables de varias letras con `\mathit{}` o `\mathrm{}`.

## Cuadros
```html
<p class="cap-t"><b>Cuadro 2.</b> Fuentes de datos</p>
<table>
  <thead><tr><th style="width:21%">Institución</th><th>Qué aporta</th><th class="n">Registros</th></tr></thead>
  <tbody>
    <tr><td><strong>INDECI</strong></td><td>…</td><td class="n">4,942</td></tr>
    <tr class="total"><td>Total</td><td></td><td class="n">…</td></tr>
  </tbody>
</table>
<p class="fuente">Nota o fuente del cuadro.</p>
```
- Columnas numéricas: `class="n"` en `th` y `td` (alineadas a la derecha, sin corte de línea).
- Anchos en % en la cabecera; la columna de texto largo sin ancho.
- Nivel R: `<span class="rbadge r4">R4</span>`.
- Cuadros del anexo: `Cuadro B1.`, `Cuadro B2.`

## Figuras
```html
<figure><img src="../figuras/x.png" alt="…"><figcaption><b>Figura 3.</b> Pie que se lee solo.</figcaption></figure>
<figure class="media">…</figure>   <!-- 78% del ancho -->
<figure class="chica">…</figure>   <!-- 62% del ancho -->
```
Mapa con texto al lado:
```html
<div class="dos mapa">   <!-- 1.15 : 0.85 -->
  <div><p>…</p></div>
  <figure style="margin-top:0"><img src="../figuras/mapa.png" alt="…"><figcaption>…</figcaption></figure>
</div>
```
Dos columnas iguales: `<div class="dos">`. Diagramas de flujo: SVG en línea con `font-family="Poppins"`,
`viewBox` y `width="100%"` (ver figura 1 del ejemplo).

## Chips y código
`<span class="chip v">verde</span>`, `<span class="chip a">azul</span>`, `<code>tabla.campo</code>`.
