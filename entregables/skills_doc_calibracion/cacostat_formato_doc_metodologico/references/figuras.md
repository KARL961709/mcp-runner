# Figuras (matplotlib)

## Tipografía y colores
```python
import os
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

FONTS = r"C:\Users\CARLOS\Downloads\cacostat_formato_doc_metodologico\assets\fonts"
for f in ("Poppins-Regular.ttf", "Poppins-Medium.ttf", "Poppins-SemiBold.ttf", "Poppins-Bold.ttf"):
    fm.fontManager.addfont(os.path.join(FONTS, f))
plt.rcParams.update({"font.family": "Poppins", "font.size": 8, "text.color": "#0F191E",
                     "axes.spines.top": False, "axes.spines.right": False})

TINTA, VERDE, VERDE_T, AZUL = "#0F191E", "#05BE50", "#067A38", "#0039A6"
GRIS_NP = "#D9DADB"                     # fuera de alcance / no aplica
PAL_R = ["#e2e8ee", "#ffe2a8", "#ffbf6b", "#fb8c3c", "#ed5a25", "#b81e16"]   # R0..R5 oficial
PAL_N = ["#fff4dc", "#ffd58f", "#fb9a4b", "#e5532a", "#b81e16"]              # conteos 1..5
```
Secuencial continuo: `LinearSegmentedColormap.from_list("c", ["#fff7e8", "#ffbf6b", "#ed5a25", "#b81e16"])`.

## Tamaño
- `figsize` ≈ ancho impreso real en pulgadas: página completa 6.9 in (174 mm), `.media` 5.4 in,
  `.chica` 4.3 in, columna de `.dos mapa` ~3.9 in. Así `font.size` 8 se imprime a ~8 pt y nunca
  baja de 6 pt.
- Mapas de página: `figsize=(6.2, 7.6)`; dos paneles horizontales: `(7.6, 3.6)`.
- `dpi=200`, `facecolor="white"`, `bbox_inches="tight", pad_inches=0.05`.

## Glifos
Poppins no tiene Δ ni →: en matplotlib usar `r"$\Delta$"` y `r"$\rightarrow$"` (mathtext), no el
carácter Unicode, o se imprime en DejaVu.

## Mapas
- Límites distritales con borde blanco fino (`linewidth=0.15, edgecolor="white"`), sin ejes.
- Leyenda R con los seis colores en orden R0→R5 y el conteo por nivel.
- Puntos ilustrativos (no clientes) con nombre ficticio; nunca datos personales.
