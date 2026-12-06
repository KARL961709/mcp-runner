# -*- coding: utf-8 -*-
"""Config PP VC — calibracion PD metodo TC No Bank.

Ventanas MEDIDAS sobre el parquet (inspeccion i01-i09), no heredadas.
Score = pd_raw (Vision Cliente). Target = target_12m. Segmento = sub_producto (P_FACIL/CD)
con tipo_ingreso x nodo adentro. Macro contemporanea (lag 0). Clean y dirty.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MASTER = ROOT / 'data' / 'new_data' / 'master_ppvc.parquet'
OUT = ROOT / 'outputs'
for _d in ('json', 'csv', 'parquets', 'charts'):
    (OUT / _d).mkdir(parents=True, exist_ok=True)

# --- Columnas ---
SCORE_COL = 'pd_raw'
TARGET_COL = 'target_12m'
TARGET_HORIZON = 12
SEG_PROD = 'sub_producto'          # P_FACIL / CD -> dos calibraciones
SEG_CELL = ['tipo_ingreso', 'nodo']  # segmento fino dentro de cada producto
SUBPRODUCTOS = ['PP_FACIL', 'PP_CD']

# --- Ventanas (MEDIDAS, i02) ---
SCORE_INI = '202311'   # primer mes con pd_raw
COHORTE_FIN = '202507'  # ultimo mes con target_12m calendario-maduro
# Ventana ASENTADA para ancla/fit/seleccion (00_madurez): 202506-07 son anada
# reciente de MENOR riesgo (RD baja tambien a 6m, incremento 11->12 normal -> NO
# censura de frontera) -> se EXCLUYEN del ancla; solo se monitorean como informativas.
MATURE_FIN = '202505'
Z2_INI = '202508'
Z2_FIN = '202607'
RD_HIST_INI = '201901'  # serie amplia (macro/rho)
RD_HIST_FIN = '202505'

# --- OOT del benchmark de calibradores (2 meses ASENTADOS, no la cola inmadura) ---
OOT_MESES = ['202504', '202505']
TRAIN_FIN = '202503'    # train = SCORE_INI..TRAIN_FIN
# Seleccion honesta: ademas ECE rolling (holdouts de 1 mes) para robustez.

# --- Exclusiones (i03/i08: COVID 2020 fuerte en SS.FF; pico inflacion 2022H2-2023H1) ---
COVID_EXCL = [f'2020{m:02d}' for m in range(1, 13)]
INFLA_EXCL = [f'2022{m:02d}' for m in range(7, 13)] + [f'2023{m:02d}' for m in range(1, 7)]
LRA_EXCL = COVID_EXCL + INFLA_EXCL   # se excluye solo de la LRA

# --- LRA (ancla) ---
# DESPLEGADA = MEDIA POOLED de la RD (tasa realizada Sum(malos)/Sum(n)) por celda-ancla,
# sobre la ventana asentada. Estandar, consistente con el monitoreo contra la RD
# efectiva; corrige el sesgo de la mediana (reparo #4). Se ANCLA la PD PIT desplegada
# (no la TTC) para absorber el factor Vasicek /sqrt(1-rho) -> PD desplegada insesgada.
# Anclaje JERARQUICO por viabilidad: (sp,ti,nodo) si malos>=MALOS_MIN, si no (sp,nodo)
# si malos>=NODO_MIN, si no (sp). El nodo es el eje de riesgo dominante en PP_CD.
MALOS_MIN = 30          # umbral de malos para celda fina (sp,ti,nodo)
NODO_MIN = 20           # umbral (menor) para el pool de nodo (sp,nodo)
# LRA_STD (estandarizada a mezcla): explorada como CONTRASTE (lra_rho.py), NO desplegada
# (daba nivel < pooled -> menos conservador). Retirada como opcion de despliegue.
LRA_STD = False

# --- Vasicek ---
RHO_FLOOR = 0.0332           # piso Basel IRB retail
EXCL_COVID_FOR_RHO = True

# --- Macro (IPC contemporaneo, sin rezago) ---
# Insumo = IPC var 12m, MA 3m TRAILING (promedio del trimestre t-2..t): suavizado
# contemporaneo, NO rezago. Medido mejor que mensual in-sample Y en OOT rolling
# (IBK -6%, SS.FF -24%); ademas calza con la senda forward (trimestral, BCRP).
MACRO_LAG = 0
MACRO_MA = 3            # ventana MA trailing del IPC
# beta DESPLEGADA = del PANEL SS.FF (ciclo two-way FE ~ IPC MA3m); identificada ENTRE
# entidades (no espuria en niveles de una sola serie). beta_panel ~= beta_ibk (contraste)
# -> el factor de IBK ES el sistemico (reparo #6). Un solo juego, extrapolado a SS.FF.
MACRO_BETA_PANEL = 0.0528   # ciclo_panel.json['clean']['beta_ma3'] (contraste IBK 0.0527)
PANEL_ENTIDADES = ['00001', '00002', '00004', '00006', '00142']
IBK_CODE = '00002'
# 00004 = ENTIDAD_FINANCIERA -> toda dirty (su clean es subconjunto sesgado).

# --- lambda (loading del factor sistemico) ---
# DESPLEGADO = 1.0 (overlay conservador, convencion TCNB). El MLE en Z1 sale ~0.36
# (mal identificado: IPC casi plano post-pico) y el forward Z2 sube con lambda ->
# lambda=1 es el mas conservador (ver tabla de sensibilidad en pit_transformation.json).
LAMBDA_DESPLEGADO = 1.0

# --- Benchmark de calibradores (regla UNICA, elegido en benchmark_calib.json) ---
CALIBRADORES = ['beta', 'platt', 'temperature', 'isotonica', 'isotonica_suave', 'bbq', 'binning']
# ELEGIDOS por la regla (reja q_maxEC<=0.25 & monotona -> min ECE_roll -> pref extrapola):
#   PP_FACIL -> beta   |   PP_CD -> isotonica  (beta REPRUEBA la reja de PP_CD, 44%).

# --- MoC (margen de conservadurismo, EBA/Basilea; 06_moc.py) ---
# Recargo trazable sobre la PD: MoC_C temporal (sub-pred. media adversa) + MoC_B error
# de estimacion (SE binomial por celda) + MoC_A deficiencias (a1 incertidumbre sistemica
# un-solo-ciclo, a2 estructural PP_CD). Floor: ninguna celda por debajo de su RD.
MOC_A2_PPCD = 0.03

# --- Scopes a calibrar ---
SCOPES = ['clean', 'dirty']   # flg_clean=1 / flg_clean=0

RANDOM_SEED = 202608
