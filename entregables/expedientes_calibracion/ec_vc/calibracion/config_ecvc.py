# -*- coding: utf-8 -*-
"""Config EC VC (Efectivo Credito Vision Cliente) - calibracion PD metodo TC No Bank.
SINGLE MODEL sobre sub_producto='EC' (CDD/CDA fuera por decision usuario). Espejo de TC.

DIFERENCIAS vs TC:
  - Poblacion IBK-only (no hay SS.FF) -> NO hay panel: la MACRO (ft, beta) se REUTILIZA de TC
    (factor sistemico = misma inflacion). rho se estima del MoM de EC IBK; lambda sobre EC IBK.
  - flg_clean=1 para todos (logica honesta comentada en el Recibido) -> SIN dirty. LRA incondicional.
  - Ventana RD-hist arranca 202101 (desembolsos EC), no 201901.
Fit MEDIDO (exploratorias i00-i08 + parquet): 796,878 filas EC IBK; fit 202311-202507 = 185,085;
RD12 global 0.0772; pd_raw 0.1230; 6 celdas ti x nodo monotonas (min DEP N3 = 3,148).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# parquet del fit (EC IBK row-level, sub_producto='EC') bajado por mcp-runner -Bajar
MASTER = ROOT.parent / 'Reproceso' / 'ecvc_fit'
PANEL = None                          # EC es IBK-only: no hay panel multi-entidad
OUT = ROOT / 'outputs'
for _d in ('json', 'csv', 'parquets', 'charts'):
    (OUT / _d).mkdir(parents=True, exist_ok=True)

# --- Columnas ---
SCORE_COL = 'pd_raw'
TARGET_COL = 'target_12m'
TARGET_HORIZON = 12
SEG_PROD = None                       # SINGLE MODEL (ya filtrado a sub_producto='EC')
SEG_CELL = ['tipo_ingreso', 'nodo']   # 6 celdas DEP/NO_DEP x NODO 1/2/3
MODELO = 'EC'

# --- Poblacion fit: flg_calib=1 hardcodeado inutil -> filtro manual ---
# clean = flg_ibk=1 AND flg_clean=1 AND pd_raw NOT NULL AND target_12m NOT NULL  (flg_clean=1 es todos)
IBK_CODE = '00002'

# --- Ventanas (MEDIDAS, i00/i06 + parquet) ---
SCORE_INI = '202311'    # primer mes con pd_raw (0 antes; medido)
COHORTE_FIN = '202507'  # ultimo mes con target_12m maduro (NULL desde 202508; medido i06)
MATURE_FIN = '202507'   # 202506-07 SI van al ancla (cerrados/maduros)
Z2_INI = '202508'
Z2_FIN = '202608'
RD_HIST_INI = '202101'  # serie amplia para rho/lambda/LRA-cruda (desembolsos EC arrancan 202101, ~55 meses)
RD_HIST_FIN = '202507'

# --- OOT benchmark calibrador (2 meses asentados) ---
OOT_MESES = ['202504', '202505']
TRAIN_FIN = '202503'    # train = SCORE_INI..TRAIN_FIN

# --- Exclusiones (COVID; pico inflacion 2022H2-2023H1) — solo de LRA-hist/macro/rho ---
COVID_EXCL = [f'2020{m:02d}' for m in range(1, 13)]
INFLA_EXCL = [f'2022{m:02d}' for m in range(7, 13)] + [f'2023{m:02d}' for m in range(1, 7)]
LRA_EXCL = COVID_EXCL + INFLA_EXCL

# --- LRA (ancla) = MEDIA POOLED de RD por celda, jerarquia (ti,nodo)->(nodo)->global ---
MALOS_MIN = 30
NODO_MIN = 20

# --- Vasicek ---
RHO_FLOOR = 0.0332          # piso Basel IRB retail
EXCL_COVID_FOR_RHO = True

# --- Macro REUTILIZADA de TC (EC es IBK-only, no se puede estimar panel aqui) ---
# ft = senda sistemica ya estimada en TC (coef_ft_mes.csv); beta de TC (macro_rho.json).
# rho se re-estima sobre EC IBK MoM; lambda se re-estima sobre EC IBK (MLE + detrend).
MACRO_LAG = 0
MACRO_MA = 3
TC_CAL = ROOT.parent.parent / 'TC VC' / 'calibracion'
TC_FT_SRC = TC_CAL / 'outputs' / 'csv' / 'coef_ft_mes.csv'      # senda ft sistemica (reuso)
TC_MACRO_RHO = TC_CAL / 'outputs' / 'json' / 'macro_rho.json'   # beta_panel, mu, cap (reuso)
MACRO_IPC_SRC = ROOT.parent.parent / 'TCNOBANK' / 'ENTREGA_TCNB' / 'Data' / 'macro_tcnb.csv'
MACRO_SENDAS_SRC = ROOT.parent.parent / 'TCNOBANK' / 'ENTREGA_TCNB' / 'Data' / 'infl_escenarios_mensual.csv'

# --- lambda: se estima sobre EC IBK (no se hereda el 2.0 de TC) ---
LAMBDA_DESPLEGADO = None   # lo fija 02b_lambda sobre EC

# --- Benchmark de calibradores (regla: reja q_maxEC<=0.25 & monotona -> min ECE_roll) ---
CALIBRADORES = ['beta', 'platt', 'temperature', 'isotonica', 'isotonica_suave', 'bbq', 'binning']

# --- Scopes: SOLO clean (flg_clean=1 todos; sin dirty) ---
SCOPES = ['clean']

# --- SIN MoC (como PP/TC final) ---
RANDOM_SEED = 202608
