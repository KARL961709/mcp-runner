# Calibración PD de admisión — TC No Bancarizado (TCNB)

Entrega del modelo de calibración de la PD de admisión de tarjeta de crédito a no
bancarizados, Interbank (entidad `00002`). Convierte la probabilidad cruda del modelo
`vcnbank` en una PD calibrada *point-in-time* y en un score con puntos de corte por grupo de
riesgo.

**Antes de usar cualquier número de acá, leer [LIMITACIONES.md](LIMITACIONES.md).**
Seis reparos siguen abiertos y tres requieren firma antes de producción.

---

## Qué calcula

```
pd_raw  →  BetaCal(nodo)  →  corrimiento probit(nodo)  →  delta_0 + driver  →  Vasicek PIT(F)
        →  prob_modelo_cal  →  puntuacion_cal = floor(1000 · (1 − prob_modelo_cal))
```

| pieza | qué hace | dónde vive |
|---|---|---|
| **BetaCal** (Kull 2017) | `logit(p_cal) = m + a·log(p) − b·log(1−p)`, uno por nodo. Corrige la forma | `calibracion_beta.json` |
| **corrimiento probit** | cierra el nivel de cada nodo contra su LRA. Error residual 1e−17 | `calibracion_beta.json` |
| **delta_0 + driver** | corrimiento de nivel: `+0,1824` a todos, `−0,0350` al arquetipo de salud C | `pit_transformation.json` |
| **Vasicek PIT** | `PD_PIT = Φ((Φ⁻¹(PD_TTC) − √ρ·λ·F) / √(1−ρ))` con ρ = 0,0332 y λ = 1 | `pit_transformation.json` |
| **F del mes** | factor sistémico en convención Vasicek, centrado y topeado | `ft_calendario.csv` |

La segmentación es el **nodo de política N1/N2/N3**, no el arquetipo. Se eligió con medición:
el desajuste del modelo tiene un rango de 120 puntos por nodo contra 48 por arquetipo, porque
4 de las 26 variables del score ya son consumo en salud y farmacia —el score ya precia el
arquetipo— mientras que cuenta sueldo y PLIN, los dos insumos distintivos del nodo, no
aparecen en el modelo. El arquetipo entra solo como driver candidato y el selector del paso 06
decide con su propio criterio.

---

## Cómo se corre

```
cd Programas
python Ejecutar.py                 # flujo completo
python Ejecutar.py --sin-reportes  # solo la cadena, sin generar los Excel
python Ejecutar.py --hasta 08      # corta después del paso indicado
```

La cadena son 12 pasos: carga y partición → RD histórica y LRA → ρ → selección macro F1–F8 →
modelo macro y ft → BetaCal → λ por MLE → transformación PIT → monitoreo → tabla final de PD →
proyección de cohortes inmaduras → gráficos.

`pipeline/` y `reportes/` están separados a propósito: **un cambio en un Excel no puede alterar
un coeficiente**, y el flujo corre completo con `--sin-reportes`.

### Validación

```
python Programas/analisis/valida_e2e.py
```

No re-ejecuta el pipeline: valida los artefactos ya escritos y exporta
`Resultados/json/validacion_e2e.json`. Cada chequeo reporta magnitud, no veredicto. Última
corrida: **21 OK · 6 reparo · 3 nota**.

---

## Estructura

```
Data/               master_tcnb_v2.parquet (1 690 263 filas, 88 meses)
                    macro_bcrp_v2.parquet  (tickers BCRP verificados)
Programas/src/      config, calibration, vasicek, monitoring, metrics
Programas/pipeline/ los 12 pasos de la cadena
Programas/analisis/ selección macro, benchmarks de calibrador, puntos de corte, láminas
Programas/reportes/ generadores de Excel
Programas/sql/      la cadena que construye el maestro en Athena (no se corre acá)
Resultados/         json · csv · parquets · charts (45 png)
Reportes/           los Excel entregables
doc/                este README y LIMITACIONES.md
```

### Las tres corridas de LRA

`Resultados/` es la corrida vigente, con la **LRA estandarizada de 6,98%**.
`Resultados_LRA_HIST/` y `Resultados_LRA_REGIMEN/` son análisis de sensibilidad al ancla
—histórica cruda de 53 meses (11,64%) y de régimen (5,64%)—. **No son entregables**: existen
porque el ancla se probó de tres formas y las tres dejan la pendiente de calibración en
0,77–0,85. El ancla mueve el nivel, no la apertura. Ver [LIMITACIONES.md](LIMITACIONES.md) D3.

---

## Artefactos que deciden algo

| archivo | qué fija |
|---|---|
| `calibracion_beta.json` | los 9 coeficientes BetaCal y los 3 corrimientos probit |
| `pit_transformation.json` | ρ, λ, delta_0, el driver, los caps de F |
| `lra.json` | el ancla: global 6,98%, y por nodo |
| `ft_calendario.csv` | los 39 valores mensuales de F |
| `puntos_corte_final.json` | la opción elegida (**B**: 972 \| 964 \| 938 \| 899 \| 768), los apetitos y el criterio |
| `moc.json` | el margen de conservadurismo EBA/GL/2017/16 |
| `validacion_e2e.json` | el estado de la validación |

Los demás JSON son evidencia de lo que se probó y descartó: `benchmark_calibradores*.json`
(betacal vs Platt vs isotónica vs binning), `lambda_mle_binomial.json`,
`macro_selection_f1_f8.json`, `puntos_corte_*.json`.

---

## Producción

El scoreo de toda la base **no corre acá**: la red del banco bloquea AWS desde equipos
externos. El SQL viaja por el repo `mcp-runner` y se ejecuta en la máquina que sí tiene acceso.

| archivo | qué hace |
|---|---|
| `proyectos/tcnobank/sql_prod/00_reset/r023_drop_71_scr_cal.sql` | drop |
| `proyectos/tcnobank/sql_prod/02_gate/71_scr_cal.sql` | construye `scr_adm_vcnbank_tc_cal` |
| `proyectos/tcnobank/sql_val_scr/` | la QA, 4 queries read-only |

El build se corre **de a uno** con `-Only` (el `catch` del runner no corta el lote: un fallo
genera errores en cascada y la causa raíz es siempre el primero). La QA sí va por lote.

La tabla lleva **una fila por cada fila del `ds_`**: donde hay `pd_raw` sale score, donde no
sale NULL con `motivo_sin_score`, para que un join no pierda llaves en silencio. De las 13,5M
filas, 1 539 693 tienen `pd_raw` y las 1 539 693 salen con score; las otras llevan
`falla_sin_score = 1` porque nunca fueron scoreadas por el modelo en producción.

Fuera de IBK esto es **extrapolación**, que es lo único que producción puede hacer. Ver
[LIMITACIONES.md](LIMITACIONES.md) C3.

---

## Inconsistencias cosméticas conocidas

- La cabecera de `Ejecutar.py` heredó el título del pipeline de origen (PP Reenganche) y
  nombra `master_tcnb_v1.parquet`, mientras `config.py` usa `v2`. No afecta el cálculo —la ruta
  sale de `config.py`— pero confunde al leerlo.
- Las variables de entorno se llaman `REE_*` por la misma herencia. Es deuda cosmética
  declarada en `config.py`: renombrarlas obligaría a tocar los 12 pasos, que es justo lo que la
  adaptación evita.
- El docstring de `_rescale_lras` dice que ancla en `tipo_ingreso_dep`; el código ancla en
  `SEG_COL`, que en TCNB es `nodo_final`.
