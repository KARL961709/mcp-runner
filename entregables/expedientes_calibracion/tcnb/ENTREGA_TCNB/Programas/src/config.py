"""Config — Calibración PD Admisión TC No Bancarizado (TCNB).

Adaptado del pipeline de Comportamental PP Reenganche. La cadena de cálculo
(pipeline/, src/ salvo este archivo) NO se modifica: todo lo que cambia entre
productos vive acá.

PRODUCTO. Admisión de tarjeta de crédito a no bancarizados, IBK (entidad 00002).
  Población: altas de TC del RCC sin saldo en tarjeta, préstamo personal ni
  línea de consumo en los 12 meses previos [M-13, M-2]. NO sale de un código de
  producto: se reconstruye del RCC. Ver 10_po.sql y 21_rcc_flags.sql.

SCORE. `pd` = e_perm_aws.scr_vcnbank_rsk.prob_model, el CatBoost vcnbank de 26
  variables. Medido sobre el maestro: disponible 202303–202605 (39 meses).

MAESTRO. `Data/master_tcnb_v1.parquet`, derivado de disc_model_owner.
  ds_adm_vcnbank_tc_cal, filtrado a entidad 00002 y con dos columnas renombradas
  al contrato del pipeline: codmes_mrm -> codmes, pd_raw -> pd.
  1,690,263 filas, 88 meses (201902–202605).

VENTANAS, todas MEDIDAS sobre el maestro (no heredadas de REE):
    pd disponible        202303..202605   39 meses
    target_12m cerrado   201902..202506   77 meses
    Z1 fit (clean)       202303..202506   28 meses, n = 103,656
    Z2 sin target        202507..202605   11 meses, n =  39,642

SEGMENTACIÓN = nodo de política N1/N2/N3, no arquetipo. Medido sobre Z1 clean
  post-escalón (202412–202506, n=17,535), cuánto se pasa la probabilidad del
  modelo respecto de la mora observada:
      por nodo        N1 +159%   N2 +73%   N3 +39%     rango 120 puntos
      por arquetipo   C  +86% ... F +37%               rango  48 puntos
  El mecanismo está en las variables: 4 de las 26 del modelo son consumo en
  salud y farmacia, y la afiliación ESSALUD/SIS se construyó y la selección la
  descartó — el score ya precia el arquetipo. Cuenta sueldo y PLIN, los dos
  insumos distintivos del nodo, no aparecen ni en las 26 ni en el script de
  variables recibido. Por eso el desajuste es desigual por nodo y casi parejo
  por arquetipo.
  El arquetipo queda como CANDIDATE_DRIVER: que el selector del paso 06 decida
  con su propio criterio si aporta sobre el nodo, en vez de decidirlo acá.

PENDIENTES QUE ESTE CONFIG NO RESUELVE Y NO DEBE APARENTAR RESOLVER:
  1. MACRO. El champion de REE (IPC Lima YoY) NO se hereda: se eligió para otro
     producto y otra población. MACRO_CHAMPION_VARS queda con un centinela que
     hace fallar el paso 03 a propósito. Flujo: correr analisis/
     macro_selection_f1_f8.py, leer Resultados/json, fijar el champion acá con
     su evidencia, recién entonces correr 03.
  2. ESCALÓN DE RÉGIMEN EN 202411. La RD del clean cae de ~9-11% a ~5-6% y se
     queda ahí. Medido por año: 2022 15.84%, 2023 14.22%, 2024 9.98%,
     2025 5.47%. No está explicado. Afecta directamente la LRA: sobre la
     ventana completa da un nivel muy por encima del régimen actual. Decidir si
     el fit se restringe al post-escalón ES UNA FIRMA PENDIENTE, no un default.
  3. TARGET POR ENTIDAD vs POR CLIENTE. El nuestro se mide en la entidad del
     alta; Visión Cliente lo mide a nivel cliente. Medido sobre 1.65M registros
     en las 5 entidades: la brecha es +0.64 a +0.80 pp, y en el régimen
     post-escalón de IBK vale +0.72 pp = +13.1% RELATIVO. Si la calibración se
     compara contra Visión Cliente, el ancla se mueve.
  4. CORTE DE EDAD. El script recibido ejecuta `between 21 and 50`; el resumen
     firmado dice 21-75 y el build implementa eso. Sin resolver, la población
     de la franja 51-75 está en discusión.
"""
import os
from pathlib import Path

import numpy as np

RANDOM_SEED = 202608
np.random.seed(RANDOM_SEED)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / 'src'

# Rutas: se conservan los nombres de variable de entorno del pipeline original
# (REE_*) para no tocar Ejecutar.py ni los 11 pasos. Es deuda cosmética, no
# funcional, y renombrarlas obligaría a editar la cadena — que es justo lo que
# esta adaptación evita.
DATA_DIR = Path(os.environ['REE_DATA_DIR']).resolve() if os.environ.get('REE_DATA_DIR') \
    else PROJECT_ROOT.parent / 'Data'
NEW_DATA_DIR = DATA_DIR / 'new_data'
_MASTER_NAME = os.environ.get('REE_MASTER', 'master_tcnb_v2.parquet')
MASTER_PARQUET = (NEW_DATA_DIR / _MASTER_NAME) if (NEW_DATA_DIR / _MASTER_NAME).exists() \
    else (DATA_DIR / _MASTER_NAME)
# parquet reconstruido con tickers BCRP verificados. El heredado tenia el mapeo
# nombre->ticker corrido y no debe usarse. Ver analisis/00_construye_macro_bcrp.py
MACRO_PARQUET = DATA_DIR / 'macro_bcrp_v2.parquet'

_OUTDIR = os.environ.get('REE_OUTDIR', 'outputs')
_OUT_BASE = Path(_OUTDIR).resolve() if Path(_OUTDIR).is_absolute() else PROJECT_ROOT / _OUTDIR
PATHS = {
    'parquets': _OUT_BASE / 'parquets',
    'json': _OUT_BASE / 'json',
    'csv': _OUT_BASE / 'csv',
    'charts': _OUT_BASE / 'charts',
}

# --- Columnas clave ---
TARGET_COL = 'target_12m'
SCORE_COL = 'pd'
TARGET_HORIZON = 12
# Etiqueta, no filtro: el pipeline la usa en prints y metadata de los JSON.
SUBPRODUCTO_FILTER = 'TC No Bancarizado'

# --- Población calibrable ---
#   99  fuera de alcance: bancarizado, otra entidad, alta sin línea de crédito.
#       Otra población, nunca entra.
#   1   clean — pasa los 13 filtros honestos
#   0   dirty — dispara al menos uno
# Medido en 202504-202506 sobre el no bancarizado: clean 92.64%, dirty 7.31%,
# sin línea 0.05%. Cierra al 100.00%.
CLEAN_MODE = os.environ.get('REE_CLEAN_MODE', 'clean')


def filtro_poblacion(df):
    """Máscara de la población calibrable. Levanta si el maestro no trae
    flg_clean: sin esto un maestro viejo pasaría entero y en silencio."""
    if 'flg_clean' not in df.columns:
        raise KeyError(
            "El maestro no trae 'flg_clean'. Apunta MASTER_PARQUET al maestro "
            "de TCNB (master_tcnb_v1.parquet) o define REE_MASTER."
        )
    if CLEAN_MODE == 'clean':
        return df['flg_clean'] == 1
    if CLEAN_MODE == 'con_dirty':
        return df['flg_clean'] != 99
    raise ValueError(f"REE_CLEAN_MODE invalido: {CLEAN_MODE!r} (clean|con_dirty)")


# --- Ventanas temporales ---
# DOS FRONTERAS DISTINTAS:
#   COHORTE_FIN  madurez. Última cohorte con target_12m cerrado. Acota fit, LRA,
#                rho y macro.
#   RD_HIST_FIN  dato. Último mes con filas. Acota el centrado de F, el
#                chain-ladder y el rango de reportes.
SCORE_INI = '202303'
COHORTE_INI = '202303'
COHORTE_FIN = os.environ.get('REE_COHORTE_FIN', '202506')
Z2_INI = os.environ.get('REE_Z2_INI', '202507')
Z2_FIN = '202605'
RD_HIST_INI = '201902'
RD_HIST_FIN = '202605'

# --- Exclusión COVID ---
# 2020 tiene dato en TCNB: 14,596 altas maduras del clean, RD 8.76% contra
# 14.21% en 2019 y 13.08% en 2021. Se excluye por no representativo, igual que
# en el pipeline original.
COVID_EXCL_MONTHS = [f'2020{m:02d}' for m in range(1, 13)]
EXCL_COVID_FOR_RHO = True

# --- Exclusión spike inflacionario, solo para LRA ---
# Criterio nacional, no del producto: IPC Lima anual > 6% (2x el techo de la
# meta BCRP). IPC > 6% entre 202112 y 202306; el impacto en RD llega rezagado
# ~12m. Se excluye SOLO de la LRA, no de rho ni de macro.
INFLATION_EXCL_MONTHS = [f'2022{m:02d}' for m in range(7, 13)] + \
                        [f'2023{m:02d}' for m in range(1, 7)]
LRA_EXCL_MONTHS = COVID_EXCL_MONTHS + INFLATION_EXCL_MONTHS

# --- Segmentación ---
SEG_COL = 'nodo_final'
SEG_VALUES = ['N1', 'N2', 'N3']

# --- Drivers adicionales ---
# El arquetipo de salud entra como CANDIDATO, no como decisión tomada: el
# selector del paso 06 mide si aporta sobre el nodo por RMSE ponderado y por
# tolerancia de celda. Si no supera ninguno de los dos, queda fuera con
# evidencia del propio pipeline en vez de por argumento.
CANDIDATE_DRIVERS = ['seg_arq_salud']
DUMMY_REF = {'seg_arq_salud': 'C'}          # C es la celda más grande de Z1
DRIVER_COLS = [SEG_COL, 'seg_arq_salud']

# --- Factor sistemico: ciclo comun del panel de 5 entidades + amplificacion de PD ---
# Ver la cabecera de pipeline/03_macro_ft.py para la evidencia completa.
#   ft_t                     = MACRO_BETA * (inflacion_t - media)
#   probit(RD_ibk,t)         = a + d1*transit_t + d2*post_t + b*probit(PD_t) + carga*ft_t
#
# El ciclo NO se identifica sobre IBK: un solo banco mezcla ciclo con su propia
# politica de admision, y ahi toda regresion en niveles sale espuria (mitades de
# signo opuesto). Se identifica en un panel de las 5 entidades con efectos fijos
# de entidad: lo que mueve a las cinco a la vez es ciclo, lo idiosincratico cae
# al residuo. 355 celdas, 71 meses, 1.63M registros.
MACRO_COL = 'infl'              # variacion interanual del IPC, contemporanea
MACRO_LAG = 0
MACRO_BETA = 0.0711             # panel: p=2.6e-15, dR2=+0.518, mitades +0.0663/+0.0418
# El 0.0601 anterior salia del IPC con corte 202605. El BCRP rebaso el indice a
# Dic.2021=100 y reviso 41 meses desde 202201, y sobre el dato refrescado el
# mismo panel estima 0.0711. Se actualiza porque el comentario de arriba ES la
# evidencia del numero: dejarlo en 0.0601 seria firmar una medicion que ya no da.
# La PD del propio modelo absorbe lo idiosincratico de cada banco (captura 69% en
# IBK, 109% en 00006), por eso entra al lado del ciclo y no en su lugar.
BREAK_TRANSIT = ('202307', '202310')   # apreton sistemico: IBK -7.8pp, resto -2.7pp
BREAK_CODMES = '202411'                # cambio de politica de IBK: -38% volumen
                                       # mientras el mercado crecia +36%, y el Gini
                                       # de IBK cae 0.544 -> 0.375 sin que el resto
                                       # se mueva. Fechado por corte de volumen.
MACRO_SERIE = DATA_DIR / 'macro_tcnb.csv'        # observado + despeje + proyeccion
PANEL_RD = DATA_DIR / 'panel_rd_entidad.csv'     # RD por codmes x entidad, 5 entidades
PANEL_ENTIDADES = ['00001', '00002', '00004', '00006', '00142']
PANEL_MIN_N = 150               # celda con menos filas no entra al panel
MACRO_SPEC = 'PROBIT'
MACRO_CHAMPION_VARS = [f'{MACRO_COL}_lag{MACRO_LAG}' if MACRO_LAG else MACRO_COL]
MACRO_BETAS = None

# --- Filtro de régimen macro (F9) ---
REGIME_R2_MIN = float(os.environ.get('REE_REGIME_R2_MIN', '0.45'))
# Los cierres derivan de COHORTE_FIN para que un holdout no evalúe el gate
# sobre meses que no debe ver. Los arranques son fijos: marcan regímenes.
# 'reciente' arranca en 202401 y NO en 202411 a propósito: el escalón de 202411
# deja solo 8 meses cerrados, muy pocos para un gate de R2. El escalón se
# atiende como decisión de ventana de fit (pendiente 2 del encabezado), no
# metiéndolo acá como si fuera un régimen medido.
REGIME_WINDOWS = {
    'full':     ('201902', COHORTE_FIN),
    'subida':   ('202101', '202212'),
    'bajada':   ('202301', '202412'),
    'reciente': ('202401', COHORTE_FIN),
}

# --- Partial adjustment factor PIT ---
# lambda = 1 CON SUSTENTO, no como default heredado. Reestimado por MLE binomial
# sobre la ventana donde el ancla esta definida (LRA_STD_MIX_INI en adelante):
#     todo Z1 2303-2506         lambda_MLE = 1.3376   sesgo 117 -> 94 bps
#     ventana de anclaje 2411+  lambda_MLE = 0.9847   sesgo  26 -> 27 bps
#     mitades de la ventana     0.8477 / 1.0848       cruzan el 1
# En la ventana correcta el MLE es 0.9847, sus dos mitades cruzan el 1, y lambda=1
# da MENOS sesgo que el propio MLE (26 contra 27 bps). El 1.3376 sobre todo Z1 es
# el estimador compensando la inconsistencia de composicion del tramo previo, no
# una persistencia real del ciclo.
LAMBDA_PIT = 1.0

# --- Margen de conservadurismo (MoC), EBA/GL/2017/16 ---
# NO es una constante escrita a mano: lo deriva analisis/moc_derivacion.py y el
# paso 06 lo consume de Resultados/json/moc.json. Es de dos pasadas porque la
# categoria C mide el desvio de la PD entregada, que solo existe una vez calibrado.
MOC_ENABLED = os.environ.get('REE_MOC', '1') == '1'
MOC_BOOT_PCTL = 75              # percentil del bootstrap para el error de estimacion
MOC_N_BOOT = 3000
# Categorias que se SUMAN a la PD entregada. A y B se derivan y publican siempre,
# pero no se aplican: medido, las tres celdas ya entregan PD por encima de la mora
# observada (N1 +34.3%, N2 -4.7%, N3 +12.8% sin margen), asi que no hay riesgo de
# subestimacion que cubrir. Sumar A y B empujaria N1 a +52.6% y N3 a +28.6%, que es
# sobre-conservadurismo y se corrige con el modelo, no con margen.
MOC_CATEGORIAS = tuple(os.environ.get('REE_MOC_CAT', 'C').split(','))

# --- Ventana de centrado del factor sistémico F (Dömötör & Illés 2025, eq 9) ---
# eq(9) pide sum f_t = 0 sobre la ventana en que se calculó la LRA, para que la
# PD PIT sea neutral exactamente ahí. Se usa la de la LRA.
F_CENTER_INI = os.environ.get('REE_F_CENTER_INI', RD_HIST_INI)
F_CENTER_FIN = os.environ.get('REE_F_CENTER_FIN', COHORTE_FIN)
F_CENTER_EXCL = os.environ.get('REE_F_CENTER_EXCL', 'lra')


def f_center_meses(codmeses):
    """Meses que entran al centrado de F. Un solo lugar, consumido por 05 y 06."""
    ex = {'lra': set(LRA_EXCL_MONTHS),
          'covid': set(COVID_EXCL_MONTHS),
          'none': set()}[F_CENTER_EXCL]
    return [cm for cm in codmeses
            if F_CENTER_INI <= str(cm) <= F_CENTER_FIN and str(cm) not in ex]


# --- Cap anti-extrapolación F_centered ---
F_CAP_QUANTILE = 0.95

# --- LRA method ---
LRA_METHOD = 'median'

# --- LRA estandarizada a la mezcla de score actual ---
# La LRA cruda de 11.64% describe una cartera que ya no existe. Medido: de la
# caida de 7.11 pp de la RD entre pre y post 202411, el 60% es MEZCLA (el decil
# 10 paso de 11.5% a 4.8% de la composicion) y el 40% es riesgo a score constante.
# El 60% ya lo captura la PD sola, asi que anclar a la LRA cruda DESHACE la mejora
# de admision que el banco consiguio.
# La ventana arranca en 202303 porque el score no existe antes: los 49 meses
# previos no son comparables en la dimension que decide.
# Resultado: 6.9834% global, N1 4.0286 / N2 5.3107 / N3 9.1833, con coherencia
# nodos<->global de 0.9 bps (contra 129.6 bps de la construccion cruda).
LRA_STANDARDIZE = os.environ.get('REE_LRA_STD', '1') == '1'
LRA_STD_INI = os.environ.get('REE_LRA_STD_INI', '202303')   # primer mes con score
# REE_LRA_STD_INI existe para poder CONTRASTAR la LRA sobre el regimen contra la
# LRA sobre toda la ventana con score. El default no cambia. Ver el analisis en
# analisis/lra_ventana.py: la mora se parte en 202411 (12.03% antes, 5.66% despues)
# y de que ventana salga el ancla decide si la PD sobreestima o subestima hoy.
LRA_STD_MIX_INI = BREAK_CODMES          # mezcla de referencia = regimen vigente
LRA_STD_DECILES = 10
LRA_STD_MIN_COB = 0.90                  # mes con menos cobertura de deciles no entra
LRA_STD_EXCL = [f'2023{m:02d}' for m in range(7, 11)]   # el apreton transitorio

# --- Basel IRB retail rho floor ---
RHO_FLOOR = 0.0332
RHO_SCALING = 'constant'
PIT_METHOD = 'vasicek_individual'

# --- Umbral level check BetaCal (probit delta shift) ---
LEVEL_CHECK_THRESHOLD = float(os.environ.get('REE_LEVEL_CHECK', '0.0'))

# --- Restricción de monotonicidad en BetaCal (Kull a>=0, b>=0) ---
BETACAL_MONOTONE = os.environ.get('REE_BETACAL_MONOTONE', '1') == '1'

# --- Umbral materialidad selección de driver (bps) ---
# Heredado del pipeline original. Se deriva de 1.5 x SE mediana de celda; con
# los N de TCNB (Z1 clean n=103,656 en 28 meses, celdas de nodo 3,900-8,800 en
# el régimen post-escalón) el orden de magnitud es comparable, pero el número
# NO se re-derivó sobre este producto. Si el selector queda al filo, hay que
# re-derivarlo antes de firmar.
DRIVER_RMSE_THRESHOLD = 30.0
DRIVER_GAP_TOLERANCIA_BPS = float(os.environ.get('REE_DRIVER_GAP_TOL', '50'))

# --- Proyección de RD (chain-ladder) ---
PROY_METODO = os.environ.get('REE_PROY_METODO', 'v1')
# Arranque de la ventana de cohortes para hist_rd / hist_dev. 202401 replica el
# criterio del pipeline original: el arranque del régimen que REGIME_WINDOWS
# ['reciente'] ya declara. Con el escalón de 202411 sin resolver este parámetro
# queda bajo la misma revisión.
PROY_VENTANA_INICIO = int(os.environ.get('REE_PROY_VENTANA_INICIO', '202401'))
PROY_DEV_START = int(os.environ.get('REE_PROY_DEV_START', '3'))
PROY_MAX_MESES_ADELANTE = int(os.environ.get('REE_PROY_MAX_MESES', '6'))
PROY_SUAVIZAMIENTO = 1.0
PROY_PERCENTIL_PRUEBA = 0.50
PROY_CAP_RNG = 1.0

# --- Chain-ladder: mínimo cohortes para factor de desarrollo ---
MIN_COHORTS_DEV_FACTOR = 3

# --- Entidades ---
IBK_CODE = '00002'
