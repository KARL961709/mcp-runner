# Fuente TCNB — datos madre de la calibracion

Bajado de Athena el **2026-08-13 10:51**. Movido aca desde `Downloads/TCNB` para que no haya
que volver a buscarlo.

## LA TRAMPA, leer antes de usar

`Data/master_tcnb_v1.parquet` **tiene solo IBK** (`entidad = 00002`, 1,690,263 filas). Ese filtro
lo aplica el script que arma el parquet, NO el SQL. La fuente de esta carpeta tiene **25 entidades**.
Si necesitas el sistema financiero, la RD del resto o cualquier comparativo entre bancos, sale de
`fuente/master/`, no del parquet.

## Que hay

| carpeta | archivos | filas | columnas |
|---|---|---|---|
| `master/` | 4 | 13,520,090 | 96 |
| `clean/` | 4 | 564,073 | 96 |
| `dirty/` | 4 | 622,783 | 96 |
| `macro/` | 4 | 1,891,085 | 96 |
| `macro_serie/` | 1 | 88 | 15 |

Ventana **201902 a 202605**, 88 meses. Parquet sin extension (nombre de query de Athena);
se leen con `pq.read_table(ruta)` igual.

## Entidades

En alcance las 5 que `f_entidades` deja pasar (`f_entidades = 0`):

| codigo | filas | flg_clean = 1 |
|---|---|---|
| `00001` | 2,116,621 | 668,664 |
| `00002` **IBK** | 1,690,263 | 401,950 |
| `00004` | 755,277 | 66,117 |
| `00006` | 2,020,087 | 514,709 |
| `00142` | 1,810,909 | 321,151 |

Las otras 20 entidades quedan en `flg_clean = 99` (fuera de alcance).

## macro_serie — la fuente macro de la calibracion

88 meses x 15 columnas. **Cubre las 5 entidades**, no solo IBK.

Serie: `n_universo` `n_clean` `n_clean_macro` `rd_12m_clean` `rd_06m_clean` `rd_03m_clean`
`rd_12m_macro` `pd_raw_clean`

Macro, **6 variables ya curadas por el build**:

```
rat_ipc                    90.596 a  120.212
rat_pbi                   102.980 a  213.246
rat_tasa_desempleo          4.977 a   16.532
rat_tasa_referencia         0.250 a    7.750
rat_expect_inflacion        1.400 a    5.350
rat_term_intercambio       99.310 a  199.791
```

Usar estas y no barrer el pool BCRP de 37,527 columnas: con 71 meses utiles, 6 candidatos dan
p-valores legibles y 37,527 dan ganadores de loteria (medido: el mejor caia en el percentil 37
de su propio nulo).

## Como se lee

```python
import glob, pandas as pd, pyarrow.parquet as pq
F = 'ENTREGA_TCNB/Data/fuente'
d = pd.concat([pq.read_table(x).to_pandas() for x in sorted(glob.glob(F+'/master/*'))])
ms = pq.read_table(sorted(glob.glob(F+'/macro_serie/*'))[0]).to_pandas()
```

## Derivados que ya se construyeron desde aca

| archivo | que es |
|---|---|
| `Data/rd_sistema_entidad.csv` | RD 12m por codmes x entidad, clean maduro |
| `Data/rd_ibk_vs_sistema.csv` | IBK contra las otras 4 agregadas, 77 meses |

Queda en `Downloads/TCNB/_duplicado_1047` una copia identica fila por fila de la misma corrida
(4 minutos antes). Se puede borrar.