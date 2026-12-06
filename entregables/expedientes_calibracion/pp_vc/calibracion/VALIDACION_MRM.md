# PP VC — Acta de validación MRM (orquestación multi-agente)

Validación adversarial independiente: 6 dimensiones + síntesis. 7 agentes, 0 errores.
Fuente: `~/.claude/.../workflows/wf_a3a2f259-985/journal.jsonl`.

## Veredicto global: **NO LISTO para producción** (marco salvable, no rediseño)

| Dimensión | Veredicto |
|---|---|
| Reproducibilidad y matemática | OK con reparos |
| Calce y monotonía | OK con reparos |
| Look-ahead / honestidad temporal | OK con reparos |
| Macro (lag0/MA3m/ciclo) | OK con reparos |
| **Elección del calibrador** | **FALLA** |
| Negocio / regulatorio (SBS/Basilea) | OK con reparos (no a producción) |

## Por qué NO listo (raíz)

El titular verde (**15V/6A/0R, |EC| 8.5%**) es **pooled mensual** y **oculta sub-predicción anti-conservadora** en segmentos materiales. A grano fino: **6V / 2A / 2R**. Un agregado in-sample verde que enmascara sesgo anti-conservador, + 1 dimensión en FALLA, + **cero MoC**, no es una PD regulatoria lista.

## Hallazgos críticos

1. **Anti-conservador oculto por pooling** (raíz): PP_CD NO_DEP NODO2 EC −20.9% (5,040 obs), PP_FACIL DEP NODO1 −12.8% (8,810 obs), quintil top PP_FACIL −16.9% (~15.4k). La tabla por celda se imprime pero **no se persiste** (solo el pooled).
2. **Calibrador PP_CD (BBQ) — FALLA**: elegido sobre ruido muestral (13–96 malos); la isotónica gana ECE, es monótona y ajusta mejor Q1. BBQ = histograma de 5 bins (883 cuentas de cola → una sola PD; no extrapola). → isotónica o beta.
3. **Sin MoC** pese a deficiencias (λ, cola inmadura, PP_CD nodo, dirty 54 obs, LRA mediana) — exigido SBS/Basilea.
4. **Calce 100% in-sample + cohorte de cierre inmadura** (202507 censurada → su sobre-predicción es artefacto, no "modelo caliente"); no hay OOT madurado del encadenamiento.
5. **LRA anclada a MEDIANA, monitoreada contra MEDIA** → sesgo anti-conservador ~−13 bps. + `LRA_STD`/`SHRINK_K` declarados pero **no usados** (doc≠código).
6. **λ=1 impuesto** sobre MLE 0.68, sin cuantificar y no siempre conservador (en la senda benigna λ=1 da PD menor).
7. **β macro débilmente identificada** (firma espuria en niveles IBK; un solo ciclo). Atenuante fuerte: el **ciclo del panel SÍ sobrevive diferencias** (β_panel 0.0508) y **ρ desplegado no depende de la macro** → anclar β en el panel.

## Reparos de firma (checklist para producción)

1. **Persistir y cerrar el semáforo por celda/banda**; escalar (floor/overlay) las celdas anti-conservadoras; etiquetar "0 rojo" como pooled.
2. **Corregir el calibrador PP_CD** (BBQ→isotónica/beta); **una** regla de selección explícita e igual en ambos productos; trazar la elección al benchmark (no hardcode).
3. **Cuantificar y aplicar MoC** (A/B/C) sobre los segmentos afectados.
4. **Alinear ancla y monitoreo al mismo estadístico** (LRA→media, o ajustar el sesgo de la mediana); implementar LRA_STD/shrinkage o retirarlos del doc.
5. **Definir ventana madura**: excluir 1–2 cohortes de cola / completion factor; etiquetar el 8.5% como in-sample; añadir test de rachas/CUSUM + binomial por segmento; backtest OOT del PIT cuando maduren 202508+.
6. **Sustentar/re-estimar λ**: tabla de impacto PD/ECL con λ∈{0.68,1.0}; tratar λ=1 como overlay documentado.
7. **Re-anclar/validar β en el panel SS.FF**; reportar DW y diferencias; recalcular todo OOT rolling **point-in-time** (`codmes<=c-12`); corregir la trazabilidad del "−56%".

## Fortalezas confirmadas (el marco es sólido)

- **Reproducibilidad bit-a-bit** (re-corrido: JSON/CSV idénticos).
- **Matemática nuclear correcta** (HAC, ρ MoM, Vasicek PIT con signo correcto, BetaCal/BBQ bien implementados, PD∈[0,1]).
- **Monotonía y sentido económico** con el dato (DEP<NO_DEP, nodo monótono; el ranking se preserva).
- **Honestidad temporal** de los parámetros desplegados (madurez limpia, MA3m trailing, senda proyectada no entra al fit, μ centrado en Z1).
- **Aporte macro a baja frecuencia genuino** (ciclo panel sobrevive diferencias, placebo AR(1) p=0.005); ρ robusto e independiente de la macro.
- La mayoría de los defectos **ya estaban declarados** como limitaciones → correcciones acotadas.

---

## CORRECCIONES APLICADAS (cierre del veredicto)

| # | Reparo | Qué se hizo | Resultado |
|---|---|---|---|
| 1 | Calibrador PP_CD | Regla única, trazable (`benchmark_calib.py`): reja max\|EC\|/quintil ≤0.25 & monótona → min ECE rolling → pref. extrapola. La cadena lee `chosen` (no hardcode) | PP_CD **BBQ→Isotónica**; PP_FACIL Beta. Beta reprueba la reja de PP_CD (44%) |
| 2 | Anti-conservadurismo por celda | Anclaje **jerárquico nodo-aware** (PP_CD por nodo, eje dominante) + monitoreo por celda persistido + **floor** ≥ RD | **0 celdas anti-conservadoras** (el −20.9% desapareció en la raíz) |
| 3 | MoC | `06_moc.py` EBA/Basilea: MoC_C temporal + MoC_B estimación + MoC_A (sistémico + PP_CD) | +8.3% sobre PD (7.57%→8.20%); 0 anti-cons tras MoC |
| 4 | LRA media + cola inmadura | LRA = **media pooled** (no mediana); ventana **asentada 202311–202505** (`00_madurez`); se ancla la **PD PIT desplegada** | Celdas viables EC≈0%; sin sesgo de mediana ni del `/√(1−ρ)` |
| 5 | λ sensibilidad | Tabla λ∈{0, MLE, 1} re-anclada: \|EC\| in-window + **impacto forward Z2** | λ=1 = overlay conservador (forward +1.8% vs λ=0); documentado |
| 6 | β en panel + OOT PIT | β desplegada = **panel SS.FF** (0.0528, MA3m) ≈ IBK (0.0527); OOT **rolling point-in-time** sin look-ahead | OOT honesto **5.1%** (antes 16.4% contaminado); macro aporta (λ0 7.7% vs λ1 5.1%) |
| 7 | doc↔código | `LRA_STD` retirada (contraste, no desplegada); ventanas/umbrales/β en `config_ppvc.py`; calibrador trazado al benchmark | Config = código |

**Estado tras correcciones:** 0 celdas anti-conservadoras (in-sample y post-MoC); OOT honesto 5.1% mejor que in-sample; macro con aporte demostrado sin look-ahead; MoC cuantificado y trazable; parámetros temporalmente honestos. Pendiente de firma: revisión del MoC (nivel de los componentes judiciales a1/a2) y confirmación de la cola reciente en el próximo cierre.
