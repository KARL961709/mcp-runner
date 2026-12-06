# Lógica de nodos

Réplica de `nodos_tc_nb_f6`. Las 20 ramas salen del `CASE` de
`SCRIPT TC NO BANK - LOGICA NODOS`, líneas 3481–3503, marcado ahí como
**PROPUESTA GANADORA**.

El nodo es la **segmentación de la calibración**: cada uno tiene su BetaCal, su
corrimiento probit y su LRA. No es un grupo de riesgo — eso son G1…G5/R, que
salen de la puntuación.

---

## Cómo se construye, paso a paso

```
  11_po_key ──────────────── la población: (codmes_mrm, tip_doc, id_value, entidad)
      │
      ├─► 13_pasivos ─────── t_aws_360 [M-6,M-1] + AFP M-1  ─► flag_pasivos_afp_f
      ├─► 14_plin ────────── t_agg_..._plin [M-3,M-1]       ─► flg_plinero_u3m
      │                                                        flg_plin_f1
      │                                                        flg_plin_f2
      └─► 15_cta_sueldo ──── t_rsk_cta_sueldo  M-1           ─► flg_cs_v2
                │
                ▼
          16_nodo ────── LEFT JOIN de las tres + coalesce(...,0)
                │         luego el CASE de 20 ramas
                ▼
          nodo_final  ∈  {N1, N2, N3, SIN_ALCANCE}
                │
                ▼
          70_cal ─────── se ensambla en ds_adm_vcnbank_tc_cal
```

Cada paso es una tabla materializada, no un CTE. Trino **no materializa los
CTE: los inlinea**, así que un CTE referenciado tres veces se recomputa tres
veces. Con las ventanas de lookback que tienen estas fuentes, eso triplicaría
el escaneo.

La población entra por **INNER JOIN antes de cada ventana**, no después. Sin
eso, el `row_number` del arquetipo ordena 1 250 millones de filas de `t_inca_sa`
y Athena agota recursos.

---

## Las 5 banderas

Todas se leen **antes del mes de la decisión**. No hay look-ahead.

### 1 · `flag_pasivos_afp_f` — pasivos sostenidos, sin retiro AFP

Fuente: `e_perm_aws.t_aws_360_cliente_mes_d3`, ventana **[M‑6, M‑1]**
más `e_perm_aws.t_fact_edc_solicitud_retiro_afp_ibk`, anclado en **M‑1**.

```
saldo_mes    = max(saldo_fdp_tot_pasivo − saldo_fdp_tot_cts)   por cada mes
n_meses_900  = cuántos de los 6 meses tienen saldo > 900       (ESTRICTO)
retiro_afp   = 1 si hay solicitud de retiro con fecha ≤ M−1

flag_pasivos_afp_f = 1  ⟺  n_meses_900 = 6  Y  retiro_afp = 0
```

Exige los **seis** meses por encima de 900, no un promedio. El umbral es
estricto (`> 900`, no `>=`), como la línea 3047 del script original.

El pasivo se reconstruye como *pasivo total menos CTS* porque el script original
sumaba `saldo_fdp_tot_pas_sin_cts` de **datalab**, que no es fuente gobernada.
El 360 trae las dos piezas por separado.

El retiro AFP se ancla en M‑1 y no en M: un retiro hecho a mitad del mes de la
decisión no se conoce en campaña. El script original usa M, pero no se pensó
para campaña. Medido antes de cambiarlo: 115 registros de IBK sobre 103 656 y un
solo malo; las tres LRA se mueven menos de 0,03 pp contra un error de estimación
de 0,33.

### 2 · `flg_cs_v2` — cuenta sueldo

Fuente: `e_perm_aws.t_rsk_cta_sueldo`, anclado en **M‑1**.

```
flg_cs      = max(flg_cs_riesgos) del cliente en M−1
flg_cs_v2   = coalesce(flg_cs, 0)        ← el hueco se funde con el cero
```

La fuente lista a **todos** con flag 0/1 —medido: 4,43M unos contra 5,07M ceros
en 2024—, así que la ausencia de fila es **hueco**, no un cero. `flg_cs_v2`
replica la semántica del nodo, que funde las dos cosas. El eje real tiene tres
valores y viaja aparte en `flg_cs_estado` (`CS` / `NO_CS` / `SIN_DATO`), más
`ctrl_sin_cta_sueldo`.

**Es la única bandera que no reproduce el csv recibido: 91,35%.** Las otras
cuatro dan 100,00%. Ver el cierre de este documento.

### 3, 4 y 5 · PLIN

Fuente: `e_perm_aws.t_agg_retail_user_trx_plin`, ventana **[M‑3, M‑1]**,
agregando **por mes** y contando después cuántos meses cumplen.

```
por cada mes de la ventana:
   n_trx_tot = suma de numero_trx
   n_trx_out = suma de numero_trx     donde tipo_transf = 'Enviadas'
   mto_out   = suma de monto_transf   donde tipo_transf = 'Enviadas'

flg_plinero_u3m = 1  ⟺  ≥ 1 mes con n_trx_tot > 0
flg_plin_f1     = 1  ⟺  ≥ 1 mes con n_trx_out > 0  Y  mto_out/n_trx_out >= 30
flg_plin_f2     = 1  ⟺  ≥ 1 mes con n_trx_out >= 20
```

`f1` es **monto promedio enviado ≥ 30**; `f2` es **volumen ≥ 20 transferencias
enviadas**. Los dos se miden *dentro de un mes*, no sobre el acumulado de los tres.

La llave es `cif_key = id_value` directo: `cif_key` es un hash de 64, no el CUC
numérico. La ventana u3m se midió contra el csv de nodos —da 57,03% en IBK clean
contra 56,7% del csv—; incluir M se va a 65,9%.

Existen las variantes estrictas (`> 30`, `> 20`) porque el pie del gráfico del
script decía «mayor» y la cabecera «mayor o igual». Viajan como control; el nodo
usa las de mayor-o-igual.

---

## Las 20 ramas

Orden de evaluación, con `pasivo` = `flag_pasivos_afp_f`, `cs` = `flg_cs_v2`,
`plin` = `flg_plinero_u3m`, `f1` = `flg_plin_f1`, `f2` = `flg_plin_f2`.

### Con PLIN (`plin = 1`) — 16 ramas

| pasivo | cs | f1 | f2 | nodo |
|---|---|---|---|---|
| 1 | 1 | 1 | 1 | **N1** |
| 1 | 1 | 1 | 0 | **N1** |
| 1 | 1 | 0 | 1 | **N1** |
| 1 | 1 | 0 | 0 | **N1** |
| 1 | 0 | 1 | 1 | **N1** |
| 1 | 0 | 1 | 0 | **N1** |
| 1 | 0 | 0 | 1 | **N2** |
| 1 | 0 | 0 | 0 | **N1** |
| 0 | 1 | 1 | 1 | **N1** |
| 0 | 1 | 1 | 0 | **N1** |
| 0 | 1 | 0 | 1 | **N3** |
| 0 | 1 | 0 | 0 | **N2** |
| 0 | 0 | 1 | 1 | **N3** |
| 0 | 0 | 1 | 0 | **N2** |
| 0 | 0 | 0 | 1 | **N3** |
| 0 | 0 | 0 | 0 | **N3** |

### Sin PLIN (`plin = 0`) — 4 ramas

`f1` y `f2` no se miran: sin transacciones no hay nada que medir.

| pasivo | cs | nodo |
|---|---|---|
| 1 | 1 | **N2** |
| 1 | 0 | **N2** |
| 0 | 1 | **N2** |
| 0 | 0 | **N3** |

La tabla **no es monótona** y por eso hay que copiarla, no deducirla. Dos
ejemplos que lo muestran:

- `pasivo=1, cs=0, plin=1, f1=0, f2=1` → **N2**, mientras que `f1=0, f2=0` → N1.
  Tener f2 y no f1 es *peor* que no tener ninguno.
- `pasivo=0, cs=1, plin=1, f1=0, f2=1` → **N3**, y `f1=0, f2=0` → N2. Lo mismo.

---

## La lógica de cruce

Cada fuente se une con una forma distinta de la llave, y ninguna es casual.
Copiarlas mal no da error: devuelve vacío o abre filas, en silencio.

### La llave base

`id_value` es un **hash de 64 caracteres**, no un CUC numérico. `tip_doc` viene
como `'1'` sin ceros a la izquierda. El grano de la población es
`(codmes_mrm, tip_doc, id_value)` y en el `ds_` final se le suma `entidad`.

### Los cinco cruces del nodo

| fuente | se une por | ventana |
|---|---|---|
| `t_aws_360_cliente_mes_d3` | `key_value` + `CAST(cod_tipo_documento AS VARCHAR)` | `CAST(codmes AS VARCHAR)` BETWEEN M‑6 y M‑1 |
| `t_fact_edc_solicitud_retiro_afp_ibk` | `CAST(key_value)` + `CAST(cod_tip_doc)` | fecha derivada de `ts_solicitud`, filtrada ≤ M‑1 |
| `t_agg_retail_user_trx_plin` | **solo** `CAST(cif_key AS VARCHAR)` | `p_codmes` BETWEEN M‑3 y M‑1 |
| `t_rsk_cta_sueldo` | `CAST(key_value)` + **`CAST(CAST(tipdoc AS INTEGER) AS VARCHAR)`** | `CAST(codmes AS VARCHAR)` = M‑1 |
| `t_mst_inter_ibk_base_cliente` → `t_inca_sa` | dos saltos: `tip_doc`+`key_value` → `inter_party_id` = `party_id` | `cod_mes` = M‑2 |

Tres detalles que ya costaron y no se pueden simplificar:

**PLIN no lleva `tip_doc`.** Se une solo por `cif_key`, porque esa tabla no trae
tipo de documento. Agregarle un `tip_doc` al `ON` deja el join vacío.

**Cuenta sueldo lleva doble cast: `CAST(CAST(tipdoc AS INTEGER) AS VARCHAR)`.**
Su `tipdoc` viene como `'01'` y el nuestro es `'1'`. Sin la normalización el join
no falla — devuelve cero filas y todo el mundo sale `SIN_DATO`, o sea `flg_cs_v2 = 0`.

**El arquetipo es un cruce de dos saltos.** `t_inca_sa` no conoce el documento:
se indexa por `party_id`. Hay que pasar primero por
`t_mst_inter_ibk_base_cliente` para traducir `(tip_doc, id_value)` a
`inter_party_id`, y ese mapa se desempata con
`ROW_NUMBER() ORDER BY inter_load_date DESC, inter_party_id ASC` porque una
persona puede tener varios. `RANK()` no sirve: los empates reciben todos el 1.

### El ensamblado

`16_nodo` une las tres fuentes contra `11_po_key` con **LEFT JOIN** por
`(codmes_mrm, tip_doc, id_value)`, y cada bandera sale con `coalesce(..., 0)`.
Eso es lo que convierte «no aparece en la fuente» en «no tiene el atributo»:

```
coalesce(a.flag_pasivos_afp_f, 0)   AS pasivo
coalesce(c.flg_cs_v2, 0)            AS cs
CASE WHEN coalesce(p.cant_trx_u3m, 0) >= 1 THEN 1 ELSE 0 END   AS plin
```

Es deliberado y es lo que replica el nodo original, pero es también la razón por
la que el nodo se arma **desde la ausencia** en poblaciones donde IBK no tiene
cobertura. `ctrl_sin_360`, `ctrl_sin_cta_sueldo` y `ctrl_sin_plin` viajan al lado
para poder distinguir un 0 medido de un 0 por ausencia.

### Cruzar las tablas finales

| desde → hacia | llave |
|---|---|
| `ds_adm_vcnbank_tc_cal` ↔ `scr_adm_vcnbank_tc_cal` | `tip_doc` + `id_value` + **`entidad`** + `codmes_mrm` |
| `ds_adm_vcnbank_tc_cal` ↔ `scr_univ_vcnbank_tc_cal` | `tip_doc` + `id_value` + `codmes_mrm` = `p_codmes` |

**Las cuatro columnas del primero van siempre.** El grano del `ds_` incluye
`entidad`: una persona con altas en dos entidades el mismo mes aparece dos veces.
Omitirla abre filas sin dar error, solo infla los promedios.

El segundo **siempre abre**, y no tiene arreglo: `scr_univ` no tiene `entidad`
porque `scr_vcnbank_rsk` no la trae —es una lista de personas, no de relaciones
crédito-entidad—. Sirve para enriquecer el `ds_` con el score del universo, no
para contar ni promediar desde el lado del universo.

`sql_val_scr/06_cruce_grano.sql` mide las dos cosas y muestra cuánto abre el
segundo.

## Alcance

`16_nodo.sql` cierra el `CASE` con `SIN_ALCANCE` fuera de la entidad `00002`.
La razón está anotada ahí: `cif_key` es la identidad de cliente de IBK y la
cobertura de PLIN es 57% ahí contra 10–18% en las otras cuatro entidades.
Calcular el nodo fuera de IBK daría **N3 masivo y falso**, porque la ausencia de
dato no es ausencia de comportamiento.

Las cinco banderas **sí** existen para las 25 entidades, con `coalesce` a 0. Por
eso las dos tablas `scr_` reconstruyen el `CASE` completo en vez de leer
`nodo_final`: fuera de IBK esa columna dice `SIN_ALCANCE`.

Cuánto pesa esa ceguera, medido:

| población | N3 | sin ninguna de las 3 fuentes |
|---|---|---|
| IBK (altas) | 58,1% | 10,4% |
| resto SS.FF. (altas) | 89,7% | 55,8% |
| población objetivo completa | **97,65%** | **81,5%** |

Por eso viajan `ctrl_nodo_n_fuentes` (0–3) y `ctrl_nodo_observado` (0/1): el
nodo construido desde la ausencia se puede identificar y no se lee igual.

---

## Verificación contra lo recibido

**Las 20 ramas: 100%.** Aplicando este `CASE` a las banderas del propio
`Recibidos2/nodos.csv`, reproduce su `NODO_FINAL` en **18 664 de 18 664**, sin
una sola fila sin rama. Distribución 23,22 / 26,98 / 49,80 contra el ancla
23,2 / 27,0 / 49,8.

**Nuestras banderas contra las del csv**, sobre las 16 651 filas que cruzan:

| bandera | coincide |
|---|---|
| `FLAG_PASIVOS_AFP_F` | 100,00% |
| **`FLG_CS_V2`** | **91,35%** |
| `FLG_PLINERO_U3M` | 100,00% |
| `FLG_PLIN_F1` | 100,00% |
| `FLG_PLIN_F2` | 100,00% |

### Matriz de coincidencia 1 a 1 del nodo

Filas = nuestro `nodo_final`. Columnas = `NODO_FINAL` del csv. n = 16 651.

| | N1 | N2 | N3 | total nuestro | acierto |
|---|---|---|---|---|---|
| **N1** | **3 267** | 110 | 242 | 3 619 | **90,27%** |
| **N2** | 159 | **4 309** | 90 | 4 558 | **94,54%** |
| **N3** | 378 | 128 | **7 968** | 8 474 | **94,03%** |
| **total csv** | 3 804 | 4 547 | 8 300 | 16 651 | |
| **cobertura** | 85,88% | 94,77% | 96,00% | | **93,35%** |

La diagonal suma **15 544 de 16 651 = 93,35%**.

N1 es el más castigado: acertamos 90,27% de los que llamamos N1, y solo
recuperamos 85,88% de los que el csv llama N1. Le asignamos **menos N1**
(3 619 contra 3 804) y **más N3** (8 474 contra 8 300), que es exactamente lo
que produce sub-asignar cuenta sueldo.

### La causa, aislada

Partiendo la muestra por si `flg_cs_v2` coincide o no:

| | n | nodo coincide |
|---|---|---|
| cuenta sueldo **coincide** | 15 210 | **15 210 = 100,00%** |
| cuenta sueldo **difiere** | 1 441 | 334 = 23,18% |

**Donde la bandera coincide, el nodo coincide en el 100,00% de los casos.**
Las 1 107 discrepancias del nodo están todas dentro de las 1 441 filas donde
cuenta sueldo difiere. No hay una sola discrepancia atribuible a otra cosa: ni
a las ramas, ni al pasivo, ni a PLIN.

Cerrar ese 8,65% es una línea en `15_cta_sueldo.sql`, pero requiere saber cómo
el script original resolvía la ausencia de fila en `t_rsk_cta_sueldo`. Queda
como pendiente.

Aparte: 2 013 filas del csv (10,8%) no cruzan al maestro. Las 2 013 son por
`codmes` distinto —el `id_hash` existe en todas—, o sea altas que el csv reporta
en un mes que nuestra población objetivo excluye por `f_banc_u12m` o
`f_sin_linea`.

---

# Anexo · el script del cruce

Vive en `Programas/analisis/match_nodos.py` y reproduce todos los números de
este documento. Es local: no necesita Athena.

```
python Programas/analisis/match_nodos.py
```

Salida de la corrida del 2026-08-14:

```
  csv 18,664 filas (202410..202504)  ·  cruzan al maestro 16,651  ·  no cruzan 2,013

  1. las 20 ramas sobre las banderas DEL CSV: 18,664 de 18,664 = 100.0000%  ·  sin rama 0

  2. las banderas, nuestra contra la del csv
     flag_pasivos_afp_f     16,651 de 16,651   100.00%
     flg_cs_v2              15,210 de 16,651    91.35%
     flg_plinero_u3m        16,651 de 16,651   100.00%
     flg_plin_f1            16,651 de 16,651   100.00%
     flg_plin_f2            16,651 de 16,651   100.00%

  3. matriz 1 a 1   filas = nuestro   columnas = csv
                   N1        N2        N3       total   acierto
     N1         3,267       110       242       3,619    90.27%
     N2           159     4,309        90       4,558    94.54%
     N3           378       128     7,968       8,474    94.03%
     total      3,804     4,547     8,300      16,651
     cobert    85.88%    94.77%    96.00%
     DIAGONAL 15,544 de 16,651 = 93.35%

  4. la causa: partiendo por si cuenta sueldo coincide
     cs coincide  n=15,210   nodo coincide 15,210 = 100.00%
     cs DIFIERE   n= 1,441   nodo coincide    334 =  23.18%
```

## El puente de la llave

El csv trae `KEY_VALUE`, que es el `id_value` —un hash de 64—. El maestro **no
lo trae**: el export lo reemplaza por `id_hash = md5(tip_doc|id_value|entidad)`.
Por eso la unión recalcula ese md5 desde el csv.

**La entidad va como `'00002'`, con ceros.** Medido: con `'00002'` cruzan las
18 664; con `'2'` cruzan **cero** y no da error. Es la misma clase de trampa que
el doble cast de `tipdoc` en cuenta sueldo.

## El código

```python
# -*- coding: utf-8 -*-
"""Match 1 a 1 del nodo contra el csv recibido.

Cruza Recibidos2/nodos.csv con el maestro y compara, fila por fila, las cinco
banderas y el nodo final. Todo local: no necesita Athena.

EL PUENTE DE LA LLAVE
    El csv trae KEY_VALUE, que es el id_value -un hash de 64-. El maestro no lo
    trae: el export lo reemplaza por id_hash = md5(tip_doc|id_value|entidad).
    Asi que la union se hace recalculando ese md5 desde el csv. La entidad va
    como '00002' con ceros: con '2' el cruce da CERO filas y no avisa.

Correr:  python Programas/analisis/match_nodos.py
"""
import hashlib
import os

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CSV = os.path.join(os.path.dirname(RAIZ), 'Recibidos2', 'nodos.csv')
MAE = os.path.join(RAIZ, 'Data', 'master_tcnb_v2.parquet')

d = pd.read_csv(CSV, sep=';', dtype=str)
m = pd.read_parquet(MAE)
m['codmes'] = m.codmes.astype(str)
md5 = lambda s: hashlib.md5(s.encode()).hexdigest().upper()
d['id_hash'] = [md5('%s|%s|%s' % (a, b, '00002')) for a, b in zip(d.TIP_DOC, d.KEY_VALUE)]
j = d.merge(m, on='id_hash', suffixes=('_csv', ''))
j = j[j.codmes == j.CODMES].copy()
print("  csv %s filas (%s..%s)  ·  cruzan al maestro %s  ·  no cruzan %s"
      % (f"{len(d):,}", d.CODMES.min(), d.CODMES.max(), f"{len(j):,}", f"{len(d) - len(j):,}"))

# --- 1. las 20 ramas, aplicadas a las banderas DEL CSV -----------------------
# separa la logica del insumo: si esto no da 100%, el CASE esta mal copiado
R16 = [((1,1,1,1,1),'N1'),((1,1,1,1,0),'N1'),((1,1,1,0,1),'N1'),((1,1,1,0,0),'N1'),
       ((1,0,1,1,1),'N1'),((1,0,1,1,0),'N1'),((1,0,1,0,1),'N2'),((1,0,1,0,0),'N1'),
       ((0,1,1,1,1),'N1'),((0,1,1,1,0),'N1'),((0,1,1,0,1),'N3'),((0,1,1,0,0),'N2'),
       ((0,0,1,1,1),'N3'),((0,0,1,1,0),'N2'),((0,0,1,0,1),'N3'),((0,0,1,0,0),'N3')]
R4 = [((1,1),'N2'), ((1,0),'N2'), ((0,1),'N2'), ((0,0),'N3')]
ent = lambda s: pd.to_numeric(s, errors='coerce').fillna(0).astype(int).values
# FLG_PLINERO_U3M viene categorico: '00.NO_PLIN' y variantes son el cero
plin = lambda s: np.where(s.astype(str).str.startswith('00.'), 0, 1)


def nodo(pa, cs, pl, f1, f2):
    r = np.full(len(pa), '', dtype=object)
    for (a, b, c, x, y), l in R16:
        r = np.where((r == '') & (pa == a) & (cs == b) & (pl == c) & (f1 == x) & (f2 == y), l, r)
    for (a, b), l in R4:
        r = np.where((r == '') & (pa == a) & (cs == b) & (pl == 0), l, r)
    return r


c = nodo(ent(d.FLAG_PASIVOS_AFP_F), ent(d.FLG_CS_V2), plin(d.FLG_PLINERO_U3M),
         ent(d.FLG_PLIN_F1), ent(d.FLG_PLIN_F2))
ok = c == d.NODO_FINAL.values
print()
print("  1. las 20 ramas sobre las banderas DEL CSV: %s de %s = %.4f%%  ·  sin rama %d"
      % (f"{ok.sum():,}", f"{len(d):,}", 1e2 * ok.mean(), int((c == '').sum())))

# --- 2. las banderas: las nuestras contra las del csv ------------------------
PAR = [('flag_pasivos_afp_f', ent(j.FLAG_PASIVOS_AFP_F)),
       ('flg_cs_v2',          ent(j.FLG_CS_V2)),
       ('flg_plinero_u3m',    plin(j.FLG_PLINERO_U3M)),
       ('flg_plin_f1',        ent(j.FLG_PLIN_F1)),
       ('flg_plin_f2',        ent(j.FLG_PLIN_F2))]
print()
print("  2. las banderas, nuestra contra la del csv")
for col, v in PAR:
    b = j[col].astype(int).values == v
    print("     %-20s %8s de %s   %6.2f%%" % (col, f"{b.sum():,}", f"{len(j):,}", 1e2 * b.mean()))

# --- 3. la matriz 1 a 1 ------------------------------------------------------
x = pd.crosstab(j.nodo_final, j.NODO_FINAL).reindex(index=['N1','N2','N3'], columns=['N1','N2','N3'],
                                                    fill_value=0)
n = len(j)
diag = sum(x.loc[k, k] for k in ['N1','N2','N3'])
print()
print("  3. matriz 1 a 1   filas = nuestro   columnas = csv")
print("     %-6s %9s %9s %9s %11s %9s" % ("", "N1", "N2", "N3", "total", "acierto"))
for k in ['N1','N2','N3']:
    t = x.loc[k].sum()
    print("     %-6s %9s %9s %9s %11s %8.2f%%"
          % (k, *[f"{x.loc[k,q]:,}" for q in ['N1','N2','N3']], f"{t:,}", 1e2 * x.loc[k,k] / t))
print("     %-6s %9s %9s %9s %11s" % ("total", *[f"{x[q].sum():,}" for q in ['N1','N2','N3']], f"{n:,}"))
print("     %-6s %8.2f%% %8.2f%% %8.2f%%" % ("cobert", *[1e2*x.loc[q,q]/x[q].sum() for q in ['N1','N2','N3']]))
print("     DIAGONAL %s de %s = %.2f%%" % (f"{diag:,}", f"{n:,}", 1e2 * diag / n))

# --- 4. aislar la causa -----------------------------------------------------
print()
print("  4. la causa: partiendo por si cuenta sueldo coincide")
cs = j.flg_cs_v2.astype(int).values == ent(j.FLG_CS_V2)
for lab, msk in [("cs coincide", cs), ("cs DIFIERE ", ~cs)]:
    s = j[msk]
    b = (s.nodo_final == s.NODO_FINAL)
    print("     %s  n=%6s   nodo coincide %6s = %6.2f%%"
          % (lab, f"{len(s):,}", f"{b.sum():,}", 1e2 * b.mean() if len(s) else 0))
```
