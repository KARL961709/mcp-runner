# Proyectos de calibracion PD sin datos: verificacion (2026-12-04)

Cuatro zips armados desde `Documents\2026\GDM\Calibración\New`: los mismos proyectos sin la data fila a fila. Cada zip trae su `MANIFIESTO_SIN_DATOS.md` con lo que se dejo fuera, archivo por archivo y con su motivo.

| Zip | sha256 | Incluidos | Excluidos | Peso |
|---|---|---|---|---|
| `PP_VC_sin_datos_20261204.zip` | `3e9760402d5cb21f7d06d0089ed0956d5db61e4aadf519022b0ffdc0ea797ccc` | 136 | 11 | 2.4 MB |
| `EC_VC_sin_datos_20261204.zip` | `0f07754fa91bedd1b7105a1fe75a3ef44fe302abdf38404a8abe54b47cede465` | 146 | 148 | 13.1 MB |
| `TC_VC_sin_datos_20261204.zip` | `092c3ff58b68e2dc7be90f7ffd0f592851f0a8bbac3927d16beceaf99001b326` | 41 | 19 | 0.1 MB |
| `TCNOBANK_sin_datos_20261204.zip` | `4969282959f5bfde7e3127730a76f588ef31e33c07dba66498775de08a428920` | 427 | 69 | 28.4 MB |

## Que se dejo fuera

- Parquet, npy y las salidas de Athena (archivos sin extension con nombre `AAAAMMDD_HHMMSS_..._<uuid>`).
- `.git`, `__pycache__`, `.pyc` y los temporales de Office (`~$`).
- Los dos archivos de nodos de TCNB (`nodos_recibido.tsv`, `nodos.csv`): fila a fila, con KEY_VALUE y TIP_DOC de 18,664 clientes.
- Tres zips anidados con data:
  - `PP VC/Recibidos/cal.zip`: 5 salidas de Athena en parquet.
  - `TC VC/tcvc_fit.zip`: 9 parquet del fit.
  - `EC VC/Dashboard_calib_parquet/...zip`: copia del dashboard con `data_input.parquet`.
- Las copias viejas de EC y PP que venian dentro de `TC VC.zip`. De ese zip solo entra `TC VC/`.

## Lo que se verifico

1. **Integridad.** Cada archivo incluido es el mismo, byte a byte, que su entrada en el zip original.
2. **Igual al proyecto en disco.** Todos los `.json`, `.csv`, `.sql` y `.py` son identicos a las carpetas actuales del proyecto. Distintos: 0.
   - PP: 99 archivos.
   - EC: 88 archivos.
   - TC: 33 archivos.
   - TCNB: 221 archivos.
3. **Sin dato de cliente.** Se escanearon los zips finales, incluidos los dos zips anidados que se quedan dentro de TCNB (`03.Scripts&Objetos.zip` y el repo de artefactos de MLOps):
   - `key_value`, `tip_doc` y `cif_key` aparecen solo como nombres de columna, en SQL, codigo y diccionarios.
   - Los numeros de 8 digitos sueltos son fechas, tamanos en bytes del manifiesto o conteos mensuales de filas (`Trazabilidad_de_Campos_TC_NB.xlsx`, unos 22 a 25 millones por mes). Ninguno es un DNI.
   - Las tablas de los notebooks son importancia de variables, SHAP y metricas.
   - Los HTML de Plotly traen solo agregados; el arreglo mas largo tiene 33 elementos.
   - Los `.pkl` del repo de MLOps son arboles de decision de 1.8 KB y el `.cbm` es el modelo CatBoost: modelos, no filas.
4. **Lo desplegado sale de estos parametros.** Cada constante numerica del SQL desplegado, sin comentarios, se busco en los json y csv del proyecto, a la precision con la que el SQL la imprime. No se uso ninguna tolerancia inventada.

   | Modelo | SQL desplegado (mcp-runner) | Calzan | No calzan y por que |
   |---|---|---|---|
   | EC VC | `proyectos/ecvc/sql_deploy/a01_create.sql` (236b5e7) | 116 de 116 | ninguna |
   | TC VC | `proyectos/tcvc/sql_deploy/a01_create.sql` (94fbbf5) | 374 de 375 | `1e-6`: es el recorte tecnico de la isotonica, no un parametro |
   | PP VC | `proyectos/ppvc/sql_altas/a01_create.sql` (04ddf97) | 162 de 163 | `b` de la Beta: el SQL dice `2.5746e-11` y el proyecto `2.574593e-11` (notacion cientifica con 5 cifras; en la practica es 0) |
   | TCNB | `proyectos/tcnobank/sql_prod/02_gate/71_scr_cal.sql` y `03_univ/80_scr_univ_t01..t07.sql` (0f3f8ef) | todas | ninguna (detalle abajo) |
   | Universo VC 2610 | `proyectos/score_2606/sql_prod/u02_scored_2610.sql` | 341 de 343 | el recorte `1e-6` y la misma `b` de la Beta |

   - **TCNB:** el F de cada mes de 202303 a 202608 se reproduce con la cadena del proyecto (`ftm = 0.0711*(infl - 4.0938...)`, el `ft_GLOBAL` y el F clipeado) mas `Data/macro_tcnb.csv`, con error maximo de 5e-11. Las dos constantes restantes, 0.1822 y 0.9833, son sqrt(rho) y sqrt(1-rho), con rho = 0.0332.
   - **Universo VC 2610:** el ft congelado `0.0332973095` es el de 202609 en `coef_ft_mes.csv` de TC, redondeado a 10 decimales. El ft de PP, `0.1002652693`, tambien calza.
5. **Puntos de corte TCNB.** Lo desplegado usa la opcion B: `972 | 964 | 938 | 899 | 768`.
   - Coincide con lo elegido en `Resultados/json/puntos_corte_final.json` y con `Programas/sql/grupo_score_pit.sql`.
   - La tabla desplegada no lleva el grupo: se quito en el commit 6fdf8ed. Lo calculan al vuelo, con esos cortes, las QA `sql_val_univ/02_migracion_grupos.sql`, `03_por_mes.sql` y `sql_val_scr/05_cruce_ds.sql`.

## Observaciones (no cambian lo desplegado)

- **Dirty incompleto (2026-12-05): hay que considerar más filtros para determinar el dirty.**
  - **Universo VC 2610:** el dirty de PP (`u01_dirty_2610.sql`, `flg_dirty_pp`) usa solo la clasificación mayor a CPP. Un cliente con castigo, judicial, refinanciado o sin bancarización recibe el delta clean.
  - **Proyecto PP:** su `flg_clean` sale de la cascada del Recibido, donde las categorías que miran después del alta (INSUFICIENTE y otras) tapan a los dirty del historial.
  - **TC:** todavía marca como dirty a garantía hipotecaria y convenio.
  - La regla completa (8 filtros a m-2 en PP) y la re-estimación del delta dirty están en `entregables/flujo_calibracion_referencia/LEEME_PARA_IA.md` §5b.
  - Los zips no se tocaron: siguen siendo la copia byte a byte de lo desplegado.

- **CSV de cortes desactualizado.** `TCNOBANK/ENTREGA_TCNB/Reportes/puntos_corte_final.csv` dice `969 | 933 | 909 | 897 | 873`. Es una salida anterior (19:31) al json elegido (21:35) del mismo dia. No es lo desplegado.
- **Alternativa de 7 grupos no desplegada.** `Programas/sql/grupo_score_pit_fusionado.sql` tiene los cortes `976 | 932 | 883 | 819 | 739 | 701`. No aparece en ningun SQL de produccion ni de QA.
- **Comentario desactualizado.** La cabecera de `80_scr_univ_t0x.sql` todavia dice que el grupo viaja en `grupo_cal`, pero desde 6fdf8ed ya no.
- **Deltas por celda redondeados.** En TC y EC el SQL lleva los deltas a 5 decimales: hasta 5e-6 en el probit.
- **Correo interno.** El repo de artefactos de MLOps, anidado en TCNB, trae un correo interno de aprobacion (`DAVC_S34818`) con 3 direcciones @intercorp.com.pe. No es dato de cliente. Se dejo tal cual para no romper la copia byte a byte.
- **ft con senda vieja.** Segun un registro del 2026-11-04, el ft de 202609 en adelante que traen estos proyectos y el universo 2610 sale de la senda de inflacion de julio y subestima frente a la serie gobernada `t_mst_bcrp_rsk`. Para TC y EC con freeze: 0.033297 contra 0.037016. El rebuild quedo pendiente de decision.
- **Sin acceso al banco.** Desde esta PC no se leen las tablas de produccion. Las validaciones en el banco (a97) son registros previos:
  - TC: pd_cal 0.08375.
  - EC: pd_cal = rd = 0.0772 (2026-09-04).
  - PP: 0.07792 en PP_FACIL y 0.03192 en PP_CD.
