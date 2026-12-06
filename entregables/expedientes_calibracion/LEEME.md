# Expedientes de calibracion para el skill calibracion_mlops (2026-12-05)

Aquí están los archivos de calibración de lo que ya se envió (TC VC, EC VC, PP Fácil, PP CD y TCNB), sin datos, y una ficha de partida por producto. Con esto el skill deja de pedir el expediente.

## Qué hay

| Carpeta | Contenido |
|---|---|
| `tc_vc/`, `ec_vc/`, `pp_vc/`, `tcnb/` | El proyecto de calibración: `.py`, `.sql`, `.json`, `.csv`, `.md` y `.txt` |
| `fichas/` | `ficha_partida_<producto>.yaml`: la plantilla del skill con los insumos de P0 ya llenos |
| `MANIFIESTO.csv` | Cada archivo con su sha256 y la entrada del zip de donde sale. El sha256 es de los bytes originales: con `core.autocrlf=true`, git puede cambiar los fines de línea al clonar, así que la comparación se hace ignorando el CR |

**Origen.** Todo sale, byte a byte, de los zips verificados de `entregables/calibracion_proyectos/` (`*_sin_datos_20261204.zip`; ver `VERIFICACION.md`). Esos zips ya no traen parquets, salidas de Athena ni archivos fila a fila.

Se comparó cada archivo con el proyecto actual en `Documents\2026\GDM\Calibración\New`:
- 447 son idénticos.
- 4 son los `MANIFIESTO_SIN_DATOS.md` de cada zip, que no existen en el proyecto.
- 1 era distinto: `tcnb/ENTREGA_TCNB/doc/LIMITACIONES.md`. El zip traía una versión anterior, así que se tomó la del disco (2026-10-19), que agrega la sección A2b sobre el origen del piso de ρ 0.0332. El `MANIFIESTO.csv` lo marca como "disco".

**Además se dejó fuera:**
- HTML, PNG, PDF, PPTX, XLSX y los zips anidados.
- `TCNOBANK/_antes_B1/`: versión anterior.
- `EC VC/Dashboard_calib_parquet/`: el dashboard.
- `ENTREGA_TCNB/Data/macro_bcrp_v2_diccionario.csv`: catálogo de series del BCRP, de 11 MB.

## Cómo se usa con el skill

En P0, paso 4, copia `fichas/ficha_partida_<producto>.yaml` a `<trabajo>/ficha.yaml` en lugar de `assets/ficha_plantilla.yaml`.

**Ya vienen llenos:**
- I01: template.
- I02: expediente.
- I03: definición de variables.
- I04: artefacto de la PD raw, solo en TCNB.

**El skill sigue preguntando, porque no se sabe o lo decide otro:**
- `cod_mes_freeze`, que responde el dueño en cada entrega.
- Los datos del dueño y el sandbox.
- La rama vigente.
- En los VC, el artefacto de la PD raw. El único candidato es la rama `vcbank` (Modelo Admision Vision Cliente Bank V3.0, `cboostVCBankV3.cbm`), y falta confirmar que es la de estos productos.

**Rutas.** Las fichas apuntan a `C:/Users/CARLOS/mcp-runner/...`. En otra PC hay que cambiar `ruta`.

## De dónde sale cada número

No hay documento metodológico formal como el de REE. El expediente son los archivos de salida, que tienen los números, y los `.py`, que muestran cómo salieron. Se buscaron las constantes de cada SQL desplegado en los archivos del proyecto; salen de estos:

| Producto | SQL desplegado | Archivos con los números | Scripts que los escriben |
|---|---|---|---|
| TC VC | `proyectos/tcvc/sql_deploy/a01_create.sql` (375 constantes) | `outputs/csv/coef_iso_tc.csv` (261), `coef_ft_mes.csv` (103), `celdas_coef.csv`, `outputs/json/coeficientes_finales.json`, `macro_rho.json` | `pipeline/02_macro_rho.py` → `02b_lambda.py` → `03_pit.py` → `04_dirty.py` → `06_moc.py` |
| EC VC | `proyectos/ecvc/sql_deploy/a01_create.sql` (116) | `outputs/csv/coef_ft_mes.csv` (103), `celdas_coef.csv`, `outputs/json/coeficientes_finales.json`, `macro_rho.json`, `overlay_nodo2.json` | `02_macro_rho.py` → `02b_lambda.py` → `03_pit.py` |
| PP Fácil y PP CD | `proyectos/ppvc/sql_altas/a01_create.sql` (163) | `outputs/csv/coef_ft_mes.csv` (103), `outputs/json/coeficientes_finales.json` (49), `outputs/csv/coef_iso_ppcd.csv` (44), `celdas_coef.csv` (11), `outputs/json/dirty_overlay.json` | `pipeline/refit_caplargo.py`, después `gen_scr_cal_ctas.py` |
| TCNB | `proyectos/tcnobank/sql_prod/02_gate/71_scr_cal.sql` (46) | `Resultados/json/lambda_mle_binomial.json` (22), `pd_final.json` (10), `calibracion_beta.json` (10), `Data/macro_tcnb.csv` | `Programas/pipeline/00` a `08`, que corre `Programas/Ejecutar.py` |

Las rutas de esta tabla son relativas a la carpeta `calibracion/` de cada producto (`ENTREGA_TCNB/` en TCNB). Los números entre paréntesis son cuántas constantes del SQL desplegado calzan con ese archivo.

## Lo que hay que saber antes de P1

1. **VC va con una rama por producto.** El skill no soporta varios productos por rama: el gate F27 lo detiene hasta que MLOps responda la pregunta D10. Por eso hay cuatro fichas VC: TC, EC, PP Fácil y PP CD.
2. **En PP hay dos scripts que escriben los mismos archivos.**
   - `coeficientes_finales.json`: lo escriben `refit_caplargo.py:81` y `valida_final.py:178`.
   - `coef_ft_mes.csv`: lo escriben `refit_caplargo.py:85` y `gen_scoring_sql.py:27`.

   Lo vigente salió de `refit_caplargo.py`. En el proyecto original los cuatro archivos tienen la misma hora (2026-09-01 02:35:02), y el json trae solo `globales` y `calibrador`, que es justo lo que escribe ese script.
3. **El dirty está anclado a la definición vieja.** Esto afecta al `dirty_overlay.json` de PP (0.07226) y al delta dirty de `04_dirty.py` en TC. El dirty nuevo es el de `flujo_calibracion_referencia/LEEME_PARA_IA.md` §5b: en PP, 8 filtros a m-2; en TC, sin GH ni convenio. El delta dirty se re-estima con ese flag.
4. **En EC, `overlay_nodo2.json` no lo escribe ninguno de los scripts numerados.** `gen_altas_ec_cal.py` lo lee. Hay que citarlo como archivo.
5. **En TCNB, `Resultados_LRA_HIST/` y `Resultados_LRA_REGIMEN/` son corridas alternativas.** Lo desplegado sale de `Resultados/`.
