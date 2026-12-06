# PP VC — Decisiones de calibración (inspección de `ds_adm_pp_cdpp_cal`)

Fuente: battery `proyectos/ppvc/sql_val/i01–i09` corrida en el banco. Método = TC No Bank.

## 0 · Integridad (i01, i07) — OK

- Tabla existe, 24 columnas (contrato confirmado; `pd_raw` es `real`, `sub_producto`/`nodo` `varchar(8)`, `tipo_ingreso` `varchar(6)`).
- **21,493,933 filas · 0 duplicados** por (codmes,tip_doc,key_value).
- Identidad `flg_clean`: 99=16,302,353 · 1=4,100,612 · 0=1,090,968 → **suma exacta**. Dominio limpio (0 raros en flg_clean/flg_calib).

## 1 · Ventana (i02, i03) — CONFIRMADA

| Hito | Valor |
|---|---|
| Score `pd_raw` disponible | **202311 – 202607** |
| Target 12m maduro | **201901 – 202507** |
| **Z1 (fit)** = scoreado + maduro | **202311 – 202507** (21 cohortes) |
| **Z2** (scoreado, inmaduro) | 202508 – 202607 |
| **RD histórica** (macro/panel, amplia) | **201901 – 202507** (~78 meses, desde 2019) |
| **OOT benchmark calibradores** | 202506 – 202507 (2 meses) · train 202311–202505 |

El insumo arranca en **201901** (no 2018). Nota: el volumen NO-IBK explota en 2025-26 pero **todo en scope-out (99)**; al excluir 99 (lo que hacemos) la serie SS.FF queda estable. IBK es estable en todo el rango (~3.5k–13k/mes).

## 2 · Régimen y exclusiones (i03, i08, i09)

- **RD IBK clean en la ventana de fit** (202311→202507): 8.6% → declina suave a **5.3%**. Sin escalón brusco dentro del fit (a diferencia de TCNB 202411). Deriva descendente ~9%→5.3%, con dip en 202506-07. Media ~7.3%, régimen vigente ~5.3%.
- **COVID 2020**: distorsión fuerte en SS.FF — entidad 00001 llega a **RD 40.9%** (202006) y 00004 a **47.5%** (202010). IBK casi no se afecta (volumen 2020 mínimo). → **excluir 2020** de rho/macro/panel (COVID_EXCL).
- **Pico inflación 2022H2–2023H1**: SS.FF junto sube a ~16% (el máximo cíclico). Es **señal** para la macro → se conserva para macro; se evalúa excluirlo solo de la LRA (como TCNB).
- El fit (202311+) cae **después** del pico → está en la fase descendente.

## 3 · Clean / Dirty (i04, i05)

Universo IBK (scoreado, para fit):

| sub_producto | clean (n_score) | dirty (n_score) |
|---|---|---|
| PP_FACIL | **137,382** | 3,477 |
| PP_CD | **16,060** | **75** |

- **CLEAN es sólido** (PP_FACIL 137k, PP_CD 16k). Calibración primaria completa.
- **DIRTY es delgado**: PP_FACIL 3,477 (calibrable con cuidado), **PP_CD dirty = 75 (inviable por celda)**.
- **Decisión (D1):** clean = cadena completa por celda. **Dirty = overlay de nivel** (mido ratio RD_dirty/RD_clean y aplico un corrimiento probit sobre la PD clean), NO calibración por celda — la data no alcanza para BetaCal por celda en dirty. PP_CD dirty hereda el overlay de PP_FACIL.

## 4 · Segmento tipo_ingreso × nodo (i05, i06) — JUSTIFICADO

Celdas clean IBK scoreadas+maduras (n / malos / RD):

- **PP_FACIL — 6 celdas sanas** (DEP/NO_DEP × NODO 1/2/3): malos 342–2,476, RD 3.9%–10.6%. Grano tipo_ingreso × nodo **viable completo**.
- **PP_CD — solo NODO 1 y 2** (el arbol de nodos de CD no define NODO 3): 4 celdas; DEP·NODO1 = **4 malos** (inviable), DEP·NODO2 = 32 (al filo), NO_DEP OK (27 y 209 malos).

**Desajuste pd_raw vs RD (i06)** — ambos ejes cargan señal:
- por tipo_ingreso: DEP +86% · NO_DEP +35% (rango 51 pts)
- por nodo: NODO1 +79% · NODO2 +59% · NODO3 +22% (rango 57 pts, **monótono en riesgo**)
- cruzado: +19% (NO_DEP·N3) a +135% (DEP·N1) — rango 116 pts
- El score **sobre-predice** (pd_raw ~10-12% vs RD ~5-9%): modelo conservador. DEP es más bajo-riesgo y más sobre-predicho → segmentar por tipo_ingreso lo corrige.

**Decisión (D2):**
- **PP_FACIL:** BetaCal/segmento por **tipo_ingreso × nodo** (6 celdas) o tipo_ingreso primario + nodo driver — lo dirime el benchmark de calibradores.
- **PP_CD:** BetaCal por **tipo_ingreso** (2 celdas: DEP ~1,550 / NO_DEP ~6,972) + **nodo como driver aditivo**; celdas DEP delgadas → **shrinkage a PP_FACIL** (como hizo la copia con `MIN_CELL_SIZE`).

## 5 · Macro (i08, i09)

- **El ciclo se ve en SS.FF junto**, no en IBK sola: SS.FF sube a ~16% (pico 2023) y declina a ~9-10% (2025); IBK es más plano. Confirma identificar el ciclo en **panel SS.FF con FE de entidad**.
- **Vistas construidas** (i08/i09): SS.FF junto (cd y clean), IBK (cd y clean), y por entidad separada. Se evalúa **clean vs clean+dirty** y **junto vs separado** para el champion.
- **Excluir 2020** (spike 00001/00004). Vigilar 00004 (muy ruidosa/alta) — incluir con FE o ponderar.
- IPC contemporáneo **lag 0**; explorar trimestral y componente-ciclo. Champion por calce OOT.

## 6 · Extracción del parquet (como el master de TCNB)

`proyectos/ppvc/sql_prod/01_export/90_px_cal.sql` = **IBK, ventana amplia 201901+,
clean+dirty (sin 99), sin key_value** (~514k filas). Replica la extracción de TCNB
(master IBK, todos los meses). La ventana NO es un WHERE: `flg_clean`, `pd_raw` y los
12 targets viajan como columnas y el pipeline parte internamente:
- **rd_hist / LRA / ρ / macro → 201901+** (usan target; `pd_raw` puede ser NULL).
- **Calibración (modelo) → 202311+** (donde `pd_raw` NO es NULL). La pd no existe
  antes de 202311 — por eso el master es amplio pero el fit del modelo es corto.
- **Proyecciones → target_01m..11m** (cohortes inmaduras, chain-ladder).

**Target del modelo = `target_12m`**; `target_01m..11m` para proyección.
**Series SS.FF junto/separado** (panel del ciclo) = de la inspección agregada (i08/i09),
no de este detalle IBK.

**Abiertas a confirmar:** D1 (dirty como overlay de nivel) y D2 (PP_CD shrinkage a PP_FACIL).
