# manifest_N1 — TC VC (Tarjeta de Crédito Visión Cliente)

Motor INSUMOS CALIBRACION · Fase 1 · **N1 inventario + provenance + incógnitas**
Objeto del build: **`disc_model_owner.ds_adm_tcbank_cal`** (auditar y validar honesto los 4 Recibidos).
Regla madre: declarado ≠ observado. Todo lo marcado `MEDIR` va contra el dato en N2 (aún no ejecutado).

## 0 · Inventario TOTAL (R1)
Recibidos de TC = **4 archivos `.sql`** (barrido completo de `Calibración/New/TC VC`, sin notebooks/docx/txt/py):
| archivo | líneas | rol |
|---|---|---|
| `01_Reproceso_tc_rd_m2.sql` | 4186 | construcción: población objetivo + RCC flags + waterfall dsc_flg_malo + pd_raw + flg_clean + target → `enr_admtcbk_1_v2` (L14), `enr_admtcbk_2_v2` (L3766) |
| `02_Reproceso_tc_rd_m2_tipcliente.sql` | 75 | driver `tipo_ingreso` → `enr_admtcbk_3_v2` |
| `03_Logica_nodos_vc.sql` | 474 | driver `nodo` → `enr_nodos_tcbank_vc` |
| `04_Reproceso_tc_rd_m2_nodos_vc.sql` | 115 | ensamblado → `enr_admtcbk_4_v2` → **`ds_adm_tcbank_cal`** |

Referencia metodológica madre: `Calibración/New/TCNOBANK/ENTREGA_TCNB/` (pipeline TC No Bank completo; `Data/infl_escenarios_mensual.csv` = sendas base/opt/pes). Plantilla ligera de inspección: PP `00_DECISIONES_INSPECCION.md`.

## 1 · Fuentes (tablas madre) — provenance `archivo:línea`
| fuente | rol | archivo:línea |
|---|---|---|
| `e_perm_aws.tng_altas_ssff_rsk` (+`d_perm_aws` 201901-202112) | altas TC SS.FF (excl IBK, `codempresa<>'00002'`) | 01:86-92 |
| `e_perm_aws.tng_altas_ibk_rsk` (+`d_perm_aws`) | altas TC IBK | 01:103-108 |
| `e_perm_aws.t_mst_ctarcc_rsk` | puente `key_value → sbs_value` (dedup fch_actualizacion DESC, tip_doc='1' tip_persona='1') | 01:159-165 |
| `e_perm_aws.t_fact_report_rcc_rsk` (+`d_perm_aws` 201701-201812) | RCC: saldo/mora/castigo/refin/reest/judicial/clasif TC | 01:272-274, 955-957 |
| `e_perm_aws.t_calendar_summary` | dim de meses (lcodmesmNN / ncodmesmNN) | 01:30 |
| `d_perm_aws.scr_vcadmbnk_final_hist_rsk` | **pd_raw** = `probabilidad` (MISMO score VC que PP, 202311-202608) | 01:3908 |
| `e_perm_aws.ds_rtd_rskvol_cas_ingr_ir` | `tipo_ingreso` (sit_lab) | 02:76 |
| (03) fuentes de nodos | `nodo` | 03 — **MEDIR/leer detalle (U3)** |

## 2 · Cadena de tablas
`enr_admtcbk_1_v2` (01:14 — población + RCC flags + dsc_flg_malo + rango_linea) → `enr_admtcbk_2_v2` (01:3766 — dedup por mora + score_vc[pd_raw] + flg_clean + target) → `enr_admtcbk_3_v2` (02 — +tipo_ingreso) → `enr_admtcbk_4_v2` (04 — +nodo) → `ds_adm_tcbank_cal` (04 — proyección final 23 cols).

## 3 · Población objetivo + ancla T0
- Universo = **altas TC** (IBK ∪ SS.FF), 201901+, grano `(codmes, tip_doc, key_value, cod_instit_financiera)`.
- **Ancla T0 = M-2**: la alta se observa en `p_codmes = t.lcodmesm02` (01:91,108) → el RCC del alta es el de **M-2** (rezago RCC horneado, "rd_m2").
- Flags ORIGEN (castigo/judicial/refin/reest en origen) evaluados en **lcodmesm04** (M-2 respecto del alta ya rezagada) → honesto, sin look-ahead (01:1-8 cabecera).
- Filtro final del build (04:20-21): `tip_doc='1'` **AND NOT (codmes BETWEEN 202311 AND 202608 AND pd_raw IS NULL)** → dentro de la ventana de score, solo filas con pd_raw.

## 4 · Waterfall `dsc_flg_malo` → `flg_clean` (CASO — PROPUESTA, MEDIR en N2/N3)
Buckets por mes `cc_default_desc_60_X` (01:585-664), horizonte 12m = `dsc_flg_malo_12m`:
| bucket | origen | ventana | CASO propuesto |
|---|---|---|---|
| `1.UNCASHED` | `missing_X = X` (tarjeta emitida, nunca usada) | forward [T0+1,T0+12] | **CASO1 (forward)** pero → clean |
| `3.INSUFICIENTE` | `missing_X > umbral` (pocos meses observables) | forward | **CASO1 (forward)** → clean |
| `4.INDETERMINADO` | `cc_indeterminado_60_X = 1` | forward | **CASO1 (forward)** → clean |
| `BUENO/MALO` | default (mora>60 / evento) | forward | target, → clean |
| dirty (castigo/refin/reest/judicial ORIGEN, clasif>CPP…) | RCC status | **M-4 (backward)** | **CASO2 (honesto, ya rezagado)** |

**`flg_clean` (01:3917) = 1 si dsc_flg_malo_12m IN (INDETERMINADO, INSUFICIENTE, BUENO, MALO, UNCASHED); 0 si no. BINARIO — sin 99.**

**HALLAZGO CENTRAL A AUDITAR (H1):** los buckets que DEFINEN clean (UNCASHED/INSUFICIENTE/INDETERMINADO) se derivan del **forward 12m** (`missing`, `cc_indeterminado`). Igual que PP. Como TODOS son clean, la partición clean/dirty la determinan de facto las marcas dirty **backward (M-4)** → clean/dirty ES honesto en el eje de exclusión. **Pero G6 (linaje) exige probar que `flg_clean` no cambia al nulificar columnas de codmes+k** (masking): si al quitar el forward el conteo de clean se mueve, hay contaminación. → **MEDIR en N2 (E5/G6)**.

**HALLAZGO H2 (scope-out / 99):** TC arma `flg_clean` BINARIO (sin 99) y `flg_calib=1` fijo (04). El motor exige CASO3 (estructural: garantía/entidad/sub-producto/rango de línea) → 99. TC tiene `rango_linea_alta` (01:1693) pero **no** lo usa como exclusión visible. → **MEDIR (E3/E4): ¿existe algún filtro estructural que debería ser 99 y hoy cae en dirty?** Si no existe, el binario es correcto (a diferencia de PP que sí tenía GH/SALDO→99).

## 5 · Target (01:3914-4024+)
`target_Xm = 1` si `max_dm_Xm > 60 OR cast_Xm>0 OR sld_ref_Xm>0 OR sld_ree_Xm>0 OR sld_jud_Xm>0`, con **corte de madurez** (`codmes <= 202606` para 01m, −1 mes por horizonte) → inmaduro = **NULL** (correcto, no 0). Familia forward [T0+1,T0+N]. **MEDIR:** monotonía no decreciente y que la frontera de madurez case con `max_codmes_dato` (G10).

## 6 · pd_raw
`pd_raw = scr_vcadmbnk_final_hist_rsk.probabilidad` (01:3905-3911), join `codmes / tip_doc=cod_tip_doc / key_value`. `flg_pd_raw = pd_raw IS NOT NULL`. **MISMO** score que PP. Ventana 202311-202608.

## 7 · Drivers
- `tipo_ingreso` (02): sit_lab de `ds_rtd_rskvol_cas_ingr_ir`, ROW_NUMBER por p_fecinformacion DESC, DEP si DEPENDIENTE-no-inferido else NO_DEP. **IDÉNTICO a PP** (medido, 02 completo).
- `nodo` (03): `enr_nodos_tcbank_vc`. Fuentes (03): `t_sunarp_inmueble` (inmuebles), `t_maestra_profesiones`, `t_agg_retail_user_trx_plin` (PLIN 202301-202608), `ds_rtd_rskvol_cas_ingr_ir` (renta), `t_mst_ctarcc_rsk` (sbs) + **quintiles del `pd_raw`** (`score_vc_new_v2 = 1000*(1-pd_raw)`, 03:26). **Backward/honesto** (score de admisión + maestros estáticos + trx contemporáneas; sin forward). Dedup por `pd_raw DESC` (03:19, no futuro). U3 RESUELTO. **U8:** los guiones guía [G1] "Prueba de Variables", [G2] "CONSTRUCCION NODOS FINALES" (03:4-5) NO están en la carpeta — la implementación (bins/árbol) sí vive en 03; medir que los bins reproduzcan la referencia.

## 8 · Diferencias vs PP (para replicar el fit)
1. **UN solo modelo** (sin sub_producto) → un calibrador, una `puntuacion`.
2. **flg_clean binario 1/0** (H2: verificar que no falte 99).
3. Bucket **UNCASHED** extra en clean (tarjeta sin usar, riesgo ~0 — puede mover la LRA; tratarlo explícito en el fit).
4. Población = altas TC (IBK ∪ SS.FF) con `linea_alta`; segmento deployado = `tipo_ingreso × nodo` (linea NO entra al grano final, solo al dedup).
5. Target por evento de TC (mora>60 ∨ cast/ref/ree/jud) con la MISMA familia que PP.

## 9 · Registro de incógnitas U1..Un (R1)
| id | incógnita | qué se rompe si es falso | estado |
|---|---|---|---|
| U1 | `condicion`/`max_dm` = días de atraso (sin diccionario) | todo el target y la mora ORIGEN | **MEDIR** (E0 dominio) |
| U2 | `flg_clean` no depende de forward (masking G6) | look-ahead en la partición clean/dirty | **MEDIR** (E5/G6) |
| U3 | nodos (03) = mismo ETL que PP/TCNB, sin futuro | driver `nodo` contaminado | **LEER 03 + MEDIR** |
| U4 | no hay filtro estructural (CASO3) omitido → binario correcto | 99 fundido en dirty (como el 98 de A23) | **MEDIR** (E3/E4) |
| U5 | `key_value/tip_doc` casan entre altas, RCC, VC score y sit_lab | joins muertos → población/pd_raw perdidos | **MEDIR** (E0 formato 2 lados, R8) |
| U6 | ventana real de cada fuente (declarado ≠ meses con filas) | tramos/bordes mal (A6) | **MEDIR** (E1 contando filas) |
| U7 | dedup por mora (01:3879-3894, ORDER max_dm_12m..01m DESC) usa FUTURO | desvío R11: el desempate mira el forward | **AUDITAR (H3)** |

**H3 (dedup con futuro):** el dedup de `enr_admtcbk_2_v2` (01:3879) ordena por `max_dm_12m..max_dm_01m DESC` — **variables forward**. Si hay >1 fila por `(codmes,id_value,tip_doc,cod_instit)`, elige la de peor mora futura → **desvío look-ahead en el dedup** (R11/CASO3 ⚠). Igual que el patrón que el motor marca (A30). → cuantificar fan-out y su `delta_lra` en N2.

## Estado
N1 en borrador. Pendiente para cerrar N1 (R1 crítico `completo=true`): leer `03` (U3), y perfilar bytes (`n_mojibake=0`). Luego N2 (E0–E8 vía mcp-runner, agregado) cierra G14/G15/G16 y habilita N3 (CASO).
