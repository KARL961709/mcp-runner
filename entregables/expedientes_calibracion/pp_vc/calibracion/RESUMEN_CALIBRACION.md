# PP VC — Resumen de calibración PD (método TC No Bank) · versión post-MRM

Estado: cadena completa clean + dirty + MoC, con las 7 correcciones del veredicto MRM
aplicadas (ver `VALIDACION_MRM.md`). Reproducible de punta a punta.

## Datos y ventana
- Master IBK: `data/new_data/master_ppvc.parquet` (514,114 filas, 201901–202607, clean+dirty, sin 99, sin key_value). Score = `pd_raw` (Visión Cliente). Target = `target_12m`.
- **Ventana ASENTADA de fit/ancla/selección = 202311–202505** (19 cohortes). La cola **202506–07 se excluye del ancla**: es añada reciente de menor riesgo (RD baja también a 6m, incremento 11→12 normal ⇒ NO censura de frontera), solo se monitorea (`00_madurez.py`).
- RD-hist/macro/ρ = 201901–202505 (excl. COVID). OOT del benchmark = **202504–202505** (2 meses asentados) + ECE rolling.
- Panel SS.FF (5 entidades) para el ciclo: `data/ssff_panel_{cd,clean}.csv`.

## Segmentación y anclaje (jerárquico por viabilidad)
`(sub_producto, tipo_ingreso, nodo)` si malos≥30; si no `(sub_producto, nodo)` si malos≥20; si no `(sub_producto)`.
- **PP_FACIL**: 6 celdas finas por nodo (309–2333 malos).
- **PP_CD**: NODO 2 por tipo_ingreso (DEP 31 / NO_DEP 195 malos); **NODO 1 agrupado a nivel nodo** (28 malos) — el nodo es el eje de riesgo dominante (~4×), no tipo_ingreso.

## Cadena PIT
`pd_raw → calibrador(sub_producto) → corrimiento probit a la LRA de la celda-ancla → Vasicek PIT(ft, ρ, λ)`, **anclando la PD PIT desplegada** (no la TTC intermedia) para absorber el factor `/√(1−ρ)` ⇒ PD insesgada vs. RD realizada.

1. **Calibrador — regla única y trazable** (`benchmark_calib.py`, reja max|EC| por quintil ≤ 0.25 & monótona → min ECE rolling → preferencia extrapola):
   - **PP_FACIL → BetaCal** (reja 5%, ECE_roll 0.012).
   - **PP_CD → Isotónica** (beta REPRUEBA la reja de PP_CD: 44% max|EC| por quintil; isotónica 15%). `benchmark_calib.json` guarda `chosen`; la cadena lo lee (no hardcode).
2. **LRA = media POOLED** de la RD por celda-ancla (tasa realizada, estándar). `lra_rho.json`.
3. **ρ = 0.0332** (piso Basel IRB; ρ_raw MoM 0.0284 < piso). La macro explica 66% de la varianza; ρ desplegado NO depende de la macro.
4. **ft (macro)** = `β·(IPC_MA3m − μ)`, **β = 0.0528 del PANEL SS.FF** (MA3m; contraste IBK 0.0527), μ centrado en la ventana asentada, cap P05/P95. IPC contemporáneo MA3m trailing.
5. **λ = 1.0** desplegado (overlay conservador). MLE(Z1) ≈ 0.36 (mal identificado: IPC plano post-pico). Tabla de sensibilidad: λ no cambia el nivel in-window (todo anclado a LRA); en el **forward Z2 λ=1 es el más conservador** (+1.8% vs λ=0). `pit_transformation.json['lambda_tabla']`.
6. **Dirty** = cadena clean + corrimiento de nivel (`04_dirty.py`). PP_FACIL calce −2.7%; PP_CD (50 obs) hereda el nivel de PP_FACIL (documentado → MoC A).
7. **MoC** (`06_moc.py`, EBA/Basilea): recargo trazable = MoC_C temporal (sub-predicción media adversa 3.2%) + MoC_B error de estimación (SE binomial por celda) + MoC_A (a1 incertidumbre sistémica 1.8% + a2 estructural PP_CD 3%). **Floor**: ninguna celda por debajo de su RD.

## Resultados
- **Monitoreo por celda (post-MoC): 0 anti-conservadoras** (objetivo cumplido). Las celdas viables quedaban en EC≈0% antes del MoC; tras MoC todas conservadoras (+7% a +12% en PP_FACIL). PP_CD NODO 1 (inmaterial, 4–24 malos) queda muy-conservador por el MoC_B.
- **Pooled asentado**: |EC| 6.2%, 15V/4A/0R (los 4 ámbar = clúster temporal 2024H2, cubierto por MoC_C).
- **OOT rolling point-in-time (honesto, sin look-ahead)**: |EC| **5.1%** (5V/1A) — mejor que in-sample. La macro aporta: λ=0 → 7.7% vs λ=1 → 5.1%. Grano nodo-aware > pooled (5.1% vs 5.7%). β/LRA estables leave-k-out.
- **Impacto ECL (proxy PD media)**: 7.57% → **8.20%** con MoC (+8.3%).

## Archivos
- `config_ppvc.py`, `src/{reg,calibradores}.py`
- `pipeline/{00_madurez, benchmark_calib, lra_rho, 03_pit, 04_dirty, 05_sensibilidad, 06_moc}.py`
- `macro/{build_rd_series, seleccion_macro, ciclo_panel, revision_macro, review_ma, gen_visual}.py`
- `outputs/json/{madurez, benchmark_calib, lra_rho, ciclo_panel, pit_transformation, dirty_overlay, moc, sensibilidad}.json`
- `outputs/csv/{monitoreo_pit, monitoreo_celda_fina, monitoreo_final_celda}.csv`
- `outputs/parquets/{pd_pit_cuentas, pd_final_cuentas}.parquet`
- `VALIDACION_MRM.md` (acta + correcciones), `outputs/visual_macro.html` (artifact macro).

## Limitaciones vigentes (a vigilar)
1. **Un solo ciclo macro** identifica β/λ → MoC_A a1 lo cubre; re-validar con más ciclos.
2. **PP_CD delgado** (NODO 1 agrupado, dirty 50 obs heredado) → MoC alto ahí; vigilar.
3. **Cola 202506–07** (añada reciente): confirmar en el próximo cierre si el menor riesgo persiste (¿re-anclar?).
4. Senda IPC forward heredada de TCNB → refrescar con Reporte de Inflación en producción.
5. Isotónica (PP_CD) extrapola como constante fuera del rango de score observado → vigilar scores nuevos.
