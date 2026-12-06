# ACUERDOS — TC VC · motor INSUMOS CALIBRACION (append-only, R7)

Formato: `ID · fecha · tipo(A decisión / H hecho) · estado · decisión/hecho · evidencia · supersede`.
Máquinas de estado: A = VIGENTE→SUPERADO (otra decisión firmada) · H = MEDIDO→REFUTADO (solo otra medición).

| ID | fecha | tipo | estado | decisión / hecho | evidencia | supersede |
|---|---|---|---|---|---|---|
| A01 | 2026-09-01 | A | VIGENTE | Aplicar motor Fase 1 a TC VC para construir/validar honesto `ds_adm_tcbank_cal`, replicando el fit de PP | user | — |
| P02 | 2026-09-01 | H | LEIDO | `pd_raw = d_perm_aws.scr_vcadmbnk_final_hist_rsk.probabilidad` (mismo score VC que PP), join codmes/tip_doc=cod_tip_doc/key_value | 01:3905-3911 | — |
| P03 | 2026-09-01 | H | LEIDO | TC = UN modelo (sin sub_producto); output `ds_adm_tcbank_cal` 23 cols | 04 | — |
| P04 | 2026-09-01 | H | LEIDO | Ancla T0 = M-2 (`p_codmes = lcodmesm02`); ORIGEN dirty a M-4 (lcodmesm04) → rezago RCC honesto | 01:91,108,1-8 | — |
| P05 | 2026-09-01 | H | LEIDO | `flg_clean` BINARIO 1/0 (clean = UNCASHED/INSUFICIENTE/INDETERMINADO/BUENO/MALO); `flg_calib=1` fijo | 01:3917, 04 | — |
| P06 | 2026-09-01 | H | LEIDO | `tipo_ingreso` (02) idéntico a PP; `nodo` (03) backward (maestros + quintil pd_raw), sin forward | 02, 03:26 | — |
| H1 | 2026-09-01 | H | MEDIDO | Composición clean IBK c/pd (430k): BUENO 51% MALO 5% INSUFICIENTE 25% UNCASHED 13% INDETERMINADO 6% → 44% forward (i09) | i09_waterfall_mix | — |
| H2 | 2026-09-01 | H | MEDIDO | flg_clean sin 99 (dominio {0,1}, i02); estructurales GARANTÍA HIPOTECARIA Y CONVENIO 78.9k / FLAG_EDAD 7.3k / SWAPS 10k / FRAUDE en DIRTY | i02, i09 | — |
| H3 | 2026-09-01 | H | MEDIDO | Dedup fan-out 2.3% (310.320/13.4M grains), orden por max_dm_12m..01m DESC = FUTURO → look-ahead menor unidireccional | i10_dedup_fanout | — |
| N2 | 2026-09-01 | H | MEDIDO | Ventana fit 202311-202507 (~231k IBK); 6 celdas monótonas (DEP/NO_DEP × N1/2/3); target monótono+madurez ok; dedup 0; panel 6-7 entidades; pd sobre-predice | i01/i03/i05/i06/i07/i08 | — |
| A02 | 2026-09-01 | A | VIGENTE | **flg_clean SE QUEDA COMO ESTÁ (no scope-out UNCASHED).** En producción no se sabe si será UNCASHED (label forward) → sacarla sería look-ahead. clean/dirty lo fija el backward; UNCASHED es clean-BUENO por su target. LRA = PD incondicional población aprobada IBK (EAD~0 cubre la exposición) | user 2026-09-01 | — |
| A03 | 2026-09-01 | A | VIGENTE | Población fit = flg_ibk=1 AND flg_clean=1 AND pd_raw NOT NULL AND target_12m NOT NULL (flg_calib=1 hardcodeado, inútil) | i04 | — |
| A04 | 2026-09-01 | A | VIGENTE | H2 (estructurales en dirty) y H3 (dedup futuro) = limitaciones DOCUMENTADAS para MRM/MoC; no se rehace la tabla | H2,H3 | — |

Próximo: fit local (espejo PP, single-model) sobre el parquet `tcvc_fit` con la población A03; documentar H2/H3 en la validación MRM.
