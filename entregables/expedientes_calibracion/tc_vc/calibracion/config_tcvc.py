# -*- coding: utf-8 -*-
"""Config TC VC (TC Bank) — calibracion PD metodo TC No Bank. SINGLE MODEL (sin sub_producto).

Ventanas MEDIDAS sobre el parquet (N2 i01-i11), no heredadas. Score = pd_raw (Vision Cliente,
mismo que PP). Target = target_12m. Segmento = tipo_ingreso x nodo (6 celdas monotonas medidas).
Decision A02 (ACUERDOS): flg_clean SE QUEDA como esta (UNCASHED es forward-desconocible en prod ->
scope-out seria look-ahead). Poblacion fit A03. H2/H3 = limitaciones documentadas.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# parquet del fit (IBK 2019+, clean+dirty, + dsc_flg_malo_12m) bajado por mcp-runner -Bajar
MASTER = ROOT.parent / 'tcvc_fit' / 'tcvc_fit'
# panel entidad x mes x flg_clean (para ciclo/rho + macro) -> se baja con e02
PANEL = ROOT.parent / 'tcvc_panel'
OUT = ROOT / 'outputs'
for _d in ('json', 'csv', 'parquets', 'charts'):
    (OUT / _d).mkdir(parents=True, exist_ok=True)

# --- Columnas ---
SCORE_COL = 'pd_raw'
TARGET_COL = 'target_12m'
TARGET_HORIZON = 12
SEG_PROD = None                       # SINGLE MODEL (TC no tiene sub_producto)
SEG_CELL = ['tipo_ingreso', 'nodo']   # segmento fino: 6 celdas DEP/NO_DEP x NODO 1/2/3
MODELO = 'TC'

# --- Poblacion fit (A03): flg_calib=1 hardcodeado es inutil -> filtro manual ---
# clean = flg_ibk=1 AND flg_clean=1 AND pd_raw NOT NULL AND target_12m NOT NULL
IBK_CODE = '00002'

# --- Ventanas (MEDIDAS, i01) ---
SCORE_INI = '202311'    # primer mes con pd_raw (0 antes; medido)
COHORTE_FIN = '202507'  # ultimo mes con target_12m maduro (NULL desde 202508; medido i08)
MATURE_FIN = '202507'   # 202506-07 SI van al ancla (estan cerrados/maduros, decision usuario).
# La sobre-prediccion reciente NO es centrado/rho/drift: es lambda (macro sub-cargada). MLE=2.18, OOS-robusto (R2=0.71).
Z2_INI = '202508'
Z2_FIN = '202607'
RD_HIST_INI = '201901'  # serie amplia para macro/rho/LRA-cruda (historico largo, ~78 meses)
RD_HIST_FIN = '202507'

# --- OOT benchmark calibrador (2 meses asentados) ---
OOT_MESES = ['202504', '202505']
TRAIN_FIN = '202503'    # train = SCORE_INI..TRAIN_FIN

# --- Exclusiones (COVID 2020 fuerte; pico inflacion 2022H2-2023H1) — solo de LRA/macro ---
COVID_EXCL = [f'2020{m:02d}' for m in range(1, 13)]
INFLA_EXCL = [f'2022{m:02d}' for m in range(7, 13)] + [f'2023{m:02d}' for m in range(1, 7)]
LRA_EXCL = COVID_EXCL + INFLA_EXCL

# --- LRA (ancla) = MEDIA POOLED de RD por celda-ancla, jerarquia (ti,nodo)->(nodo)->global ---
MALOS_MIN = 30          # umbral malos celda fina (ti,nodo)
NODO_MIN = 20           # umbral pool de nodo

# --- Vasicek ---
RHO_FLOOR = 0.0332          # piso Basel IRB retail
EXCL_COVID_FOR_RHO = True

# --- Macro (IPC contemporaneo MA3 trailing, sin rezago) — reuso insumo de PP ---
MACRO_LAG = 0
MACRO_MA = 3
# beta se RE-ESTIMA sobre el panel TC (ciclo two-way FE); PANEL_ENTIDADES = las con clean-maduro (i07)
PANEL_ENTIDADES = ['00002', '00006', '00142', '00145', '00001', '00004']
MACRO_IPC_SRC = ROOT.parent.parent / 'TCNOBANK' / 'ENTREGA_TCNB' / 'Data' / 'macro_tcnb.csv'
MACRO_SENDAS_SRC = ROOT.parent.parent / 'TCNOBANK' / 'ENTREGA_TCNB' / 'Data' / 'infl_escenarios_mensual.csv'

# --- lambda (loading del factor sistemico) ---
LAMBDA_DESPLEGADO = 2.0   # MLE=2.18 (OOS-robusto, R2 macro 0.71); PP usaba 1.0 pq su macro era debil (MLE<1). Aca es fuerte.

# --- Benchmark de calibradores (regla unica: reja q_maxEC<=0.25 & monotona -> min ECE_roll) ---
CALIBRADORES = ['beta', 'platt', 'temperature', 'isotonica', 'isotonica_suave', 'bbq', 'binning']

# --- MoC (EBA/Basilea) ---
# MoC_C temporal + MoC_B binomial por celda + MoC_A (a1 sistemico un-ciclo). Floor: celda >= su RD.

# --- Scopes ---
SCOPES = ['clean', 'dirty']   # flg_clean=1 / flg_clean=0

RANDOM_SEED = 202608
