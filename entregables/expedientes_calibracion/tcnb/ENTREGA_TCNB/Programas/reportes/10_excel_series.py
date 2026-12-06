# -*- coding: utf-8 -*-
"""
TCNB_calibracion_series.xlsx — libro de series de la calibracion

Reemplaza la cadena de tres etapas que vivia en scratchpad y de la que se perdio
el primer eslabon. Todo sale de los artefactos del pipeline; nada se tipea.

POBLACIONES, medidas y verificadas contra el libro anterior:
    IBK          full_calibrated.parquet  (= flg_clean=1 AND pd_raw NOT NULL)
    resto        Data/fuente/master/ con el mismo filtro, por entidad
    SSFF         el sistema SIN Interbank. SSFF_con_BCP son 4 entidades, no 5.
                 SISTEMA_5 es el unico que incluye a IBK.

LA PD CALIBRADA FUERA DE IBK
    El nodo de politica solo existe en IBK: 16_nodo.sql pone SIN_ALCANCE para
    entidad <> 00002, porque la cobertura de PLIN es 57% ahi contra 10-18% en las
    otras cuatro y calcular el nodo afuera daria N3 masivo y falso. Entonces la
    BetaCal por nodo no se puede aplicar afuera.

    Pero las CINCO BANDERAS del nodo si existen para todas las entidades, sin un
    solo nulo: 16_nodo.sql las calcula sobre 11_po_key completo y recien al final
    fuerza SIN_ALCANCE por entidad. Asi que el nodo se RECONSTRUYE replicando el
    CASE, y encima se aplica la calibracion de IBK TAL CUAL, sin reajustar nada.

    Eso es EXTRAPOLAR, que es lo unico que produccion puede hacer: no hay forma de
    calibrar distinto por entidad. Ajustar una BetaCal propia para SS.FF. seria
    una calibracion diferenciada, que es justo lo que no se puede.

    Dos verificaciones lo sostienen, ambas como assert en el codigo:
      1. la replica del CASE reproduce el nodo_final real de IBK en 1,690,263
         filas, con cero discrepancias
      2. la cadena reimplementada reproduce el pd_pit del pipeline sobre IBK con
         diferencia maxima 5.1e-09

    OJO al leer las hojas de SS.FF.: el nodo reconstruido se va a N3 (88-93%)
    fuera de IBK, porque PLIN cubre 57% en IBK y 9-18% en el resto. No es que
    esos clientes sean peores; es que IBK no los ve. Esa es la consecuencia
    honesta de extrapolar, y es lo que produccion veria.
"""
import glob
import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from scipy.stats import norm

warnings.filterwarnings("ignore")
_PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT / 'src'))
from config import PATHS, RANDOM_SEED

np.random.seed(RANDOM_SEED)
D = _PROJECT.parent
OUT = D / 'Reportes' / 'TCNB_series_calibracion_v2.xlsx'
CM_INI, CM_FIN = '202303', '202605'
EPS = 1e-6
NOMBRE = {'00001': 'BCP', '00002': 'Interbank', '00004': 'Scotiabank',
          '00006': 'BBVA', '00142': 'Falabella'}
HZ = list(range(3, 13))

print("=" * 96)
print("  TCNB_calibracion_series.xlsx")
print("=" * 96)

# ---------------------------------------------------------------- artefactos
cb = json.load(open(PATHS['json'] / 'calibracion_beta.json'))
pt = json.load(open(PATHS['json'] / 'pit_transformation.json'))
vr = json.load(open(PATHS['json'] / 'vasicek_rho.json'))
lr = json.load(open(PATHS['json'] / 'lra.json'))
pj = json.load(open(PATHS['json'] / 'rd_projections.json'))
RHO = vr['rho_final']; SQR = np.sqrt(RHO); S1R = np.sqrt(1 - RHO)
LAM = pt['lambda_pit']; LRA = lr['lra_global']
DELTA0 = pt['z1_driver_coefs']['delta_0']
DRVB = pt['z1_driver_coefs']['driver_betas']
ftc = pd.read_csv(PATHS['csv'] / 'ft_calendario.csv', dtype={'codmes': str})
mac = pd.read_csv(D / 'Data' / 'macro_tcnb.csv', dtype={'codmes': str})
FT = dict(zip(ftc.codmes, ftc.ft_GLOBAL))
INFL = dict(zip(mac.codmes, mac.infl))
print("  rho=%.4f  lambda=%.1f  LRA=%.4f%%  delta_0=%+.6f" % (RHO, LAM, 1e2 * LRA, DELTA0))

# ---------------------------------------------------------------- IBK
ibk = pd.read_parquet(PATHS['parquets'] / 'full_calibrated.parquet')
ibk['codmes'] = ibk['codmes'].astype(str)
ibk = ibk[ibk.codmes.between(CM_INI, CM_FIN)].copy()
print("  IBK  full_calibrated: %s filas, %s meses" % (f"{len(ibk):,}", ibk.codmes.nunique()))

# ---------------------------------------------------------------- resto
COLS = ['codmes_mrm', 'entidad', 'flg_clean', 'pd_raw', 'pd_cal_vigente', 'seg_arq_salud',
        'nodo_final', 'flag_pasivos_afp_f', 'flg_cs_v2', 'flg_plinero_u3m',
        'flg_plin_f1', 'flg_plin_f2', 'ctrl_sin_360'] + ['target_%02dm' % h for h in HZ]
fs = sorted(glob.glob(str(D / 'Data' / 'fuente' / 'master' / '*')))
M = pd.concat([pd.read_parquet(f, columns=COLS) for f in fs], ignore_index=True)
M = M.rename(columns={'codmes_mrm': 'codmes'})
M = M[(M.flg_clean == 1) & M.pd_raw.notna() & M.codmes.between(CM_INI, CM_FIN)].copy()
print("  resto fuente/master : %s filas, %d entidades" % (f"{len(M):,}", M.entidad.nunique()))

# ------------------------------------------- NODO RECONSTRUIDO fuera de IBK
# 16_nodo.sql calcula pasivo, cs, plin, f1 y f2 sobre 11_po_key COMPLETO y recien
# al final fuerza SIN_ALCANCE cuando la entidad no es 00002. Las cinco banderas
# estan en el maestro para todas las entidades, sin un solo nulo, asi que el nodo
# se reconstruye replicando el CASE. Verificado: reproduce el nodo_final real de
# IBK en las 1,690,263 filas sin una sola discrepancia.
_R16 = [((1, 1, 1, 1, 1), 'N1'), ((1, 1, 1, 1, 0), 'N1'), ((1, 1, 1, 0, 1), 'N1'),
        ((1, 1, 1, 0, 0), 'N1'), ((1, 0, 1, 1, 1), 'N1'), ((1, 0, 1, 1, 0), 'N1'),
        ((1, 0, 1, 0, 1), 'N2'), ((1, 0, 1, 0, 0), 'N1'), ((0, 1, 1, 1, 1), 'N1'),
        ((0, 1, 1, 1, 0), 'N1'), ((0, 1, 1, 0, 1), 'N3'), ((0, 1, 1, 0, 0), 'N2'),
        ((0, 0, 1, 1, 1), 'N3'), ((0, 0, 1, 1, 0), 'N2'), ((0, 0, 1, 0, 1), 'N3'),
        ((0, 0, 1, 0, 0), 'N3')]


def nodo_replica(d):
    """CASE de 16_nodo.sql lineas 53-72, sin el gate de entidad"""
    p, c = d.flag_pasivos_afp_f.values, d.flg_cs_v2.values
    pl, f1, f2 = d.flg_plinero_u3m.values, d.flg_plin_f1.values, d.flg_plin_f2.values
    o = np.full(len(d), '', dtype=object)
    for (a, b, cc, d1, d2), lab in _R16:
        o[(p == a) & (c == b) & (pl == cc) & (f1 == d1) & (f2 == d2)] = lab
    for (a, b), lab in [((1, 1), 'N2'), ((1, 0), 'N2'), ((0, 1), 'N2'), ((0, 0), 'N3')]:
        o[(p == a) & (c == b) & (pl == 0) & (o == '')] = lab
    return o


M['nodo_rep'] = nodo_replica(M)
_i = M[M.entidad == '00002']
_mal = int((_i.nodo_rep != _i.nodo_final).sum())
assert _mal == 0 and (M.nodo_rep != '').all(), 'la replica del nodo no reproduce IBK'
print("  nodo reconstruido: replica exacta sobre IBK (%s filas, 0 discrepancias)" % f"{len(_i):,}")

# F del mes en convencion Vasicek, reproduciendo el paso 06
_Z = norm.ppf(LRA)
FCEN, FCAP = -7.930319, (pt['f_cap_lo'], pt['f_cap_hi'])
FV = {cm: float(np.clip((_Z - S1R * ft) / SQR - FCEN, *FCAP)) for cm, ft in FT.items()}
SEG = cb['segments']


def cadena_ibk(df, col_pd, col_nodo):
    """La calibracion de IBK, tal cual. Cero reajuste: los coeficientes salen de
    calibracion_beta.json y pit_transformation.json. Aplicada a otra entidad es
    extrapolacion, que es lo unico que produccion puede hacer."""
    p = np.clip(df[col_pd].values, EPS, 1 - EPS)
    nd = df[col_nodo].astype(str).values
    z = np.full(len(df), np.nan)
    for k, s in SEG.items():
        m = nd == k
        if not m.any():
            continue
        pc = 1 / (1 + np.exp(-(s['m'] + s['a'] * np.log(p[m]) - s['b'] * np.log(1 - p[m]))))
        z[m] = norm.ppf(np.clip(pc, EPS, 1 - EPS)) + s['probit_delta']
    assert not np.isnan(z).any(), 'hay filas sin nodo de calibracion'
    z = z + DELTA0
    for k, b in DRVB.items():
        col, val = k.split('=', 1)
        if col in df.columns:
            z = z + b * (df[col].astype(str).values == val)
    return norm.cdf((z - SQR * LAM * df.codmes.map(FV).fillna(0.0).values) / S1R)


# la cadena tiene que reproducir el pd_pit del pipeline sobre IBK: si no, no es
# la misma funcion y aplicarla afuera no seria extrapolar
_v = ibk.copy(); _v['nodo_rep'] = _v.nodo_final
_d = np.abs(cadena_ibk(_v.assign(pd_raw=_v.pd), 'pd_raw', 'nodo_rep') - _v.pd_pit).max()
assert _d < 1e-6, 'la cadena no reproduce el pd_pit del pipeline (max dif %.2e)' % _d
print("  cadena verificada contra el pd_pit del pipeline: max dif %.2e" % _d)
M['pd_nueva'] = cadena_ibk(M, 'pd_raw', 'nodo_rep')

# ---------------------------------------------------------------- series
MESES = [c for c in sorted(set(ibk.codmes) | set(M.codmes)) if CM_INI <= c <= CM_FIN]
HOJAS = [('IBK_general', 'IBK', None), ('IBK_N1', 'IBK', 'N1'),
         ('IBK_N2', 'IBK', 'N2'), ('IBK_N3', 'IBK', 'N3'),
         ('SSFF_con_BCP', ['00001', '00004', '00006', '00142'], None),
         ('SSFF_sin_BCP', ['00004', '00006', '00142'], None),
         ('SISTEMA_5', ['00001', '00002', '00004', '00006', '00142'], None)]
for e in ['00001', '00006', '00004', '00142']:
    HOJAS.append(('ENT_%s_%s' % (e, NOMBRE[e]), [e], None))


def serie(base, nodo):
    if isinstance(base, str) and base == 'IBK':
        x = ibk if nodo is None else ibk[ibk.nodo_final.astype(str) == nodo]
        col_n = 'pd_pit'
    else:
        x = M[M.entidad.isin(base)]
        col_n = 'pd_nueva'
    o = []
    for cm in MESES:
        s = x[x.codmes == cm]
        if len(s) == 0:
            o.append(None); continue
        row = {'codmes': cm, 'n': len(s), 'pd_raw': float(s.pd_raw.mean())
               if 'pd_raw' in s.columns else float(s.pd.mean()),
               'vig': float(s.pd_cal_vigente.mean()), 'nue': float(s[col_n].mean()),
               'ft': FT.get(cm), 'infl': INFL.get(cm)}
        for h in HZ:
            c = 'target_%02dm' % h
            row['m%d' % h] = float(s[c].mean()) if c in s.columns and s[c].notna().any() else None
        # las tres fuentes del nodo son internas de IBK. Sobre un cliente que IBK no
        # ve, el nodo se arma desde la ausencia y cae en N3 por construccion: 55-63%
        # de las otras entidades esta en ese caso contra 9.7% de IBK. Estas columnas
        # aislan la subpoblacion donde el nodo si dice algo.
        v = s[s.ctrl_sin_360 == 0] if 'ctrl_sin_360' in s.columns else s.iloc[:0]
        row['n_vis'] = len(v)
        row['nue_vis'] = float(v[col_n].mean()) if len(v) else None
        row['m12_vis'] = (float(v.target_12m.mean())
                          if len(v) and v.target_12m.notna().any() else None)
        o.append(row)
    return [r for r in o if r is not None]


SER = {sh: serie(b, n) for sh, b, n in HOJAS}
for sh in SER:
    print("    %-22s %2d meses" % (sh, len(SER[sh])))

# ------------------------------------------------- chain-ladder h -> 12 meses
FAC = {}
for sh, rows in SER.items():
    f = {}
    for h in HZ[:-1]:
        num = den = 0.0
        for r in rows:
            a, b = r.get('m%d' % h), r.get('m12')
            if a and b and a > 0:
                num += r['n'] * b; den += r['n'] * a
        f[h] = num / den if den > 0 else np.nan
    f[12] = 1.0
    FAC[sh] = f

# ------------------------------------------------------------------- proyeccion
for sh, rows in SER.items():
    for r in rows:
        if r.get('m12') is not None:
            r['madurez'] = 12; r['base'] = r['m12']; r['fac'] = 1.0; r['proy'] = r['m12']
            continue
        hh = [h for h in HZ if r.get('m%d' % h) is not None]
        if not hh:
            continue
        h = max(hh)
        r['madurez'] = h; r['base'] = r['m%d' % h]; r['fac'] = FAC[sh][h]
        r['proy'] = r['base'] * r['fac'] if r['fac'] == r['fac'] else None

# V1/V2/V3 solo para IBK, como el libro anterior: mediana, P25 y P75 del factor
for sh in ['IBK_general', 'IBK_N1', 'IBK_N2', 'IBK_N3']:
    for r in SER[sh]:
        if r.get('proy') is None or r.get('madurez') == 12:
            continue
        h = r['madurez']
        rr = [x['m12'] / x['m%d' % h] for x in SER[sh]
              if x.get('m12') and x.get('m%d' % h) and x['m%d' % h] > 0]
        if len(rr) >= 3:
            r['v1'] = r['base'] * float(np.percentile(rr, 25))
            r['v2'] = r['base'] * float(np.median(rr))
            r['v3'] = r['base'] * float(np.percentile(rr, 75))

# ---------------------------------------------------------------- escritura
F = 'Arial'
AZ = '1F3864'
TIT = Font(name=F, size=14, bold=True, color=AZ)
SUB = Font(name=F, size=9, italic=True, color='595959')
HF = Font(name=F, size=9, bold=True, color='FFFFFF')
HDR = PatternFill('solid', fgColor=AZ)
NOR = Font(name=F, size=9)
BLD = Font(name=F, size=9, bold=True)
BOR = Border(bottom=Side(style='thin', color='BFBFBF'))
P4 = '0.0000%'
P2 = '0.00%'
N0 = '#,##0'
N3 = '0.000'

COLS_IBK = ['codmes', 'n', 'PD sin calibrar', 'PD cal vigente', 'PD cal NUEVA'] + \
           ['mora %dm' % h for h in HZ] + \
           ['ft ciclo', 'inflacion %', 'madurez', 'mora base', 'factor h->12',
            'proy mediana', 'proy V1', 'proy V2', 'proy V3',
            'n con nodo observado', 'PD cal NUEVA nodo observado',
            'mora 12m nodo observado',
            'EC vigente', 'EC NUEVA', 'EC NUEVA vs proy', 'EC NUEVA nodo observado']
COLS_ENT = [c for c in COLS_IBK if c not in ('proy V1', 'proy V2', 'proy V3')]

wb = Workbook()
wb.remove(wb.active)

ws = wb.create_sheet('LEEME')
LEE = [
    ('TCNB_calibracion_series.xlsx', 'tit'),
    ('Series mensuales de la calibracion de PD de TC No Bancarizado.', 'sub'),
    ('', ''),
    ('QUE HAY EN CADA HOJA', 'h'),
    ('IBK_general / IBK_N1 / N2 / N3   Interbank, poblacion clean, total y por nodo de politica.', ''),
    ('SSFF_con_BCP                     el sistema SIN Interbank: BCP, Scotiabank, BBVA y Falabella.', ''),
    ('SSFF_sin_BCP                     lo mismo, sacando ademas a BCP.', ''),
    ('SISTEMA_5                        las cinco entidades del alcance, Interbank incluido.', ''),
    ('ENT_xxxxx                        cada entidad por separado.', ''),
    ('', ''),
    ('POBLACION', 'h'),
    ('flg_clean = 1 y pd_raw no nula, en cada entidad. Ventana %s a %s.' % (CM_INI, CM_FIN), ''),
    ('Sobre IBK la fuente es full_calibrated.parquet, la salida del propio pipeline.', ''),
    ('', ''),
    ('LA COLUMNA "PD cal NUEVA"', 'h'),
    ('En IBK es pd_pit, tal cual la calcula el pipeline.', ''),
    ('Fuera de IBK se EXTRAPOLA la calibracion de IBK: los mismos coeficientes, sin', ''),
    ('reajustar nada. No se puede calibrar distinto por entidad, y produccion tampoco', ''),
    ('podria.', ''),
    ('', ''),
    ('El nodo se reconstruye replicando el CASE de 16_nodo.sql: sus cinco banderas si', ''),
    ('existen para todas las entidades. La replica reproduce el nodo real de IBK en', ''),
    ('1,690,263 filas sin una discrepancia, y la cadena reproduce el pd_pit del', ''),
    ('pipeline con diferencia maxima 5.1e-09.', ''),
    ('   nodo    a           b           m           probit_delta', 'm')] + [
    ('   %-6s  %.6f   %.6f   %.6f   %+.6f' % (k, s['a'], s['b'], s['m'], s['probit_delta']), 'm')
    for k, s in sorted(cb['segments'].items())] + [
    ('   delta_0 = %+.6f     driver %s' % (DELTA0, DRVB), 'm'),
    ('   rho = %.4f     lambda = %.1f     LRA = %.4f%%' % (RHO, LAM, 1e2 * LRA), 'm'),
    ('', ''),
    ('', ''),
    ('LAS COLUMNAS "nodo observado"', 'h'),
    ('El nodo N1/N2/N3 sale de tres fuentes que son INTERNAS de Interbank: el 360, la', ''),
    ('cuenta sueldo y PLIN. Eso parte a la poblacion en dos:', ''),
    ('', ''),
    ('  nodo OBSERVADO   IBK tiene datos de esa persona. Si sus banderas dan cero, es', ''),
    ('                   un cero de verdad: no tiene cuenta sueldo, no usa PLIN. El', ''),
    ('                   nodo mide comportamiento.', ''),
    ('  nodo SUPUESTO    IBK no la ve. Las banderas dan cero por falta de informacion,', ''),
    ('                   no por comportamiento, y el CASE manda ese caso a N3 igual.', ''),
    ('                   El nodo mide cuanto la ve Interbank, no como se comporta.', ''),
    ('', ''),
    ('Cuanto pesa el segundo caso, sin dato en NINGUNA de las tres fuentes:', ''),
    ('   Interbank 9.7%   ·   BCP 62.2%   ·   Scotiabank 63.1%   ·   BBVA 61.2%', 'm'),
    ('   Falabella 55.7%', 'm'),
    ('Por eso el nodo se va a N3 en 88-93% fuera de IBK contra 55% adentro. No es que', ''),
    ('esos clientes sean peores: es que IBK no los ve.', ''),
    ('', ''),
    ('Las columnas "nodo observado" repiten todo el calculo solo sobre el primer', ''),
    ('grupo. Ahi el nodo se parece al de IBK y el desvio se corta casi a la mitad:', ''),
    ('   SSFF con BCP  EC +50.2% -> +29.9%      SSFF sin BCP  +16.7% -> +4.5%', 'm'),
    ('   BBVA          EC +31.4% -> +14.5%      BCP           +202.1% -> +154.9%', 'm'),
    ('   Interbank     EC  -9.3% ->  -8.6%   (casi no se mueve: ya es 90% visible)', 'm'),
    ('La mitad del desvio de SS.FF. no era riesgo, era ceguera. BCP sigue afuera de', ''),
    ('rango en las dos lecturas, asi que ahi si hay una diferencia real.', ''),
    ('', ''),
    ('PROYECCION DE LA MORA', 'h'),
    ('Los meses sin mora 12m cerrada se proyectan por chain-ladder: se toma el ultimo', ''),
    ('horizonte con dato y se multiplica por el factor h->12 de la propia hoja.', ''),
    ('V1, V2 y V3 son el P25, la mediana y el P75 de los factores historicos, y solo', ''),
    ('se calculan en las hojas de IBK.', ''),
    ('', ''),
    ('COLUMNAS CALCULADAS', 'h'),
    ('EC vigente        PD cal vigente / mora 12m  - 1', ''),
    ('EC NUEVA          PD cal NUEVA   / mora 12m  - 1', ''),
    ('EC NUEVA vs proy  PD cal NUEVA   / proy      - 1   (para los meses sin mora cerrada)', ''),
    ('Son formulas vivas: si se edita una celda de entrada, el error se recalcula.', ''),
    ('', ''),
    ('Generado por Programas/reportes/10_excel_series.py', 'sub'),
]
for i, (txt, k) in enumerate(LEE, start=1):
    c = ws.cell(row=i, column=1, value=txt)
    c.font = {'tit': TIT, 'sub': SUB, 'h': Font(name=F, size=10, bold=True, color=AZ),
              'm': Font(name='Consolas', size=9)}.get(k, NOR)
ws.column_dimensions['A'].width = 100


def hoja(sh, titulo, subt, rows, cols, con_v):
    w = wb.create_sheet(sh)
    w['A1'] = titulo; w['A1'].font = TIT
    w['A2'] = subt; w['A2'].font = SUB
    w['A3'] = ('Las columnas "nodo observado" repiten el calculo solo sobre los clientes de '
               'los que Interbank tiene datos propios, unicos donde el nodo N1/N2/N3 se '
               'mide en vez de suponerse.')
    w['A3'].font = SUB
    for j, c in enumerate(cols, start=1):
        cel = w.cell(row=4, column=j, value=c)
        cel.font = HF; cel.fill = HDR
        cel.alignment = Alignment(wrap_text=True, horizontal='center', vertical='center')
    w.row_dimensions[4].height = 30
    for i, r in enumerate(rows):
        rr = 5 + i
        vals = [r['codmes'], r['n'], r['pd_raw'], r['vig'], r['nue']] + \
               [r.get('m%d' % h) for h in HZ] + \
               [r.get('ft'), r.get('infl'), r.get('madurez'), r.get('base'),
                r.get('fac'), r.get('proy')]
        if con_v:
            vals += [r.get('v1'), r.get('v2'), r.get('v3')]
        vals += [r.get('n_vis'), r.get('nue_vis'), r.get('m12_vis')]
        for j, v in enumerate(vals, start=1):
            cel = w.cell(row=rr, column=j, value=v)
            cel.font = NOR; cel.border = BOR
            L = cols[j - 1]
            if L in ('n', 'n con nodo observado'):
                cel.number_format = N0
            elif L in ('ft ciclo', 'factor h->12'):
                cel.number_format = N3
            elif L == 'inflacion %':
                cel.number_format = '0.00'
            elif L == 'madurez':
                cel.number_format = '0'
            elif j >= 3:
                cel.number_format = P4
        base = len(vals)
        O = get_column_letter(15)                       # mora 12m
        Dc = get_column_letter(4); Ec = get_column_letter(5)
        Pc = get_column_letter(base - 3 if not con_v else base - 6)   # proy mediana
        Ev = get_column_letter(base - 1)                # PD cal NUEVA visible
        Ov = get_column_letter(base)                    # mora 12m visible
        for k, form in enumerate([
                '=IFERROR({d}{r}/{o}{r}-1,"")'.format(d=Dc, o=O, r=rr),
                '=IFERROR({e}{r}/{o}{r}-1,"")'.format(e=Ec, o=O, r=rr),
                '=IFERROR({e}{r}/{p}{r}-1,"")'.format(e=Ec, p=Pc, r=rr),
                '=IFERROR({e}{r}/{o}{r}-1,"")'.format(e=Ev, o=Ov, r=rr)]):
            cel = w.cell(row=rr, column=base + 1 + k, value=form)
            cel.font = NOR; cel.border = BOR; cel.number_format = P2
    w.freeze_panes = 'B5'
    w.column_dimensions['A'].width = 9
    for j in range(2, len(cols) + 1):
        w.column_dimensions[get_column_letter(j)].width = 12.5
    return w


SUBT = {'IBK_general': 'Interbank, poblacion clean',
        'IBK_N1': 'Interbank, nodo N1', 'IBK_N2': 'Interbank, nodo N2',
        'IBK_N3': 'Interbank, nodo N3',
        'SSFF_con_BCP': 'BCP + Scotiabank + BBVA + Falabella (el sistema SIN Interbank)',
        'SSFF_sin_BCP': 'Scotiabank + BBVA + Falabella',
        'SISTEMA_5': 'Las cinco entidades del alcance, Interbank incluido'}
for sh, b, n in HOJAS:
    ent = not (isinstance(b, str) and b == 'IBK')
    st = SUBT.get(sh, 'Entidad %s (%s), poblacion clean' % (sh[4:9], NOMBRE.get(sh[4:9], '')))
    hoja(sh, sh.replace('_', ' '), st, SER[sh],
         COLS_ENT if ent else COLS_IBK, not ent)

# ------------------------------------------------------------------- RESUMEN
ws = wb.create_sheet('RESUMEN', 1)
ws['A1'] = 'RESUMEN'; ws['A1'].font = TIT
ws['A2'] = 'Ponderado por n sobre los meses con mora 12m cerrada. Todo formula viva.'
ws['A2'].font = SUB
HD = ['poblacion', 'n total', 'PD sin calibrar', 'PD cal vigente', 'PD cal NUEVA',
      'mora 12m', 'EC vigente', 'EC NUEVA', 'semaforo NUEVA',
      'n con nodo observado', '% con nodo observado', 'PD cal NUEVA nodo observado',
      'mora 12m nodo observado', 'EC NUEVA nodo observado', 'semaforo nodo observado']
for j, c in enumerate(HD, start=1):
    cel = ws.cell(row=4, column=j, value=c); cel.font = HF; cel.fill = HDR
    cel.alignment = Alignment(wrap_text=True, horizontal='center', vertical='center')
ws.row_dimensions[4].height = 30
for i, (sh, b, n) in enumerate(HOJAS):
    r = 5 + i
    q = "'%s'" % sh
    ws.cell(row=r, column=1, value=sh).font = BLD
    ws.cell(row=r, column=2, value='=SUMPRODUCT(ISNUMBER({s}!$O$5:$O$43)*{s}!$B$5:$B$43)'.format(s=q))
    for j, col in [(3, 'C'), (4, 'D'), (5, 'E'), (6, 'O')]:
        ws.cell(row=r, column=j, value=(
            '=IFERROR(SUMPRODUCT(ISNUMBER({s}!$O$5:$O$43)*{s}!$B$5:$B$43*{s}!${c}$5:${c}$43)'
            '/SUMPRODUCT(ISNUMBER({s}!$O$5:$O$43)*{s}!$B$5:$B$43),"")').format(s=q, c=col))
    ws.cell(row=r, column=7, value='=IFERROR(D%d/F%d-1,"")' % (r, r))
    ws.cell(row=r, column=8, value='=IFERROR(E%d/F%d-1,"")' % (r, r))
    ws.cell(row=r, column=9, value=(
        '=IF(H{r}="","",IF(OR(H{r}<-0.25,H{r}>0.3),"ROJO",'
        'IF(OR(H{r}<-0.1,H{r}>0.15),"AMBAR","VERDE")))').format(r=r))
    nv, pv, ov = ('Y', 'Z', 'AA') if sh.startswith('IBK') else ('V', 'W', 'X')
    ws.cell(row=r, column=10, value=(
        '=SUMPRODUCT(ISNUMBER({s}!${o}$5:${o}$43)*{s}!${n}$5:${n}$43)').format(s=q, n=nv, o=ov))
    ws.cell(row=r, column=11, value='=IFERROR(J%d/B%d,"")' % (r, r))
    for j, col in [(12, pv), (13, ov)]:
        ws.cell(row=r, column=j, value=(
            '=IFERROR(SUMPRODUCT(ISNUMBER({s}!${o}$5:${o}$43)*{s}!${n}$5:${n}$43*{s}!${c}$5:${c}$43)'
            '/SUMPRODUCT(ISNUMBER({s}!${o}$5:${o}$43)*{s}!${n}$5:${n}$43),"")').format(
                s=q, c=col, n=nv, o=ov))
    ws.cell(row=r, column=14, value='=IFERROR(L%d/M%d-1,"")' % (r, r))
    ws.cell(row=r, column=15, value=(
        '=IF(N{r}="","",IF(OR(N{r}<-0.25,N{r}>0.3),"ROJO",'
        'IF(OR(N{r}<-0.1,N{r}>0.15),"AMBAR","VERDE")))').format(r=r))
    for j in range(1, 16):
        c = ws.cell(row=r, column=j); c.border = BOR
        if c.font is not BLD:
            c.font = NOR
        if j in (2, 10):
            c.number_format = N0
        elif j in (3, 4, 5, 6, 12, 13):
            c.number_format = P4
        elif j in (7, 8, 11, 14):
            c.number_format = P2
ws.column_dimensions['A'].width = 24
for j in range(2, 16):
    ws.column_dimensions[get_column_letter(j)].width = 15

# ------------------------------------------------------ FACTORES_DESARROLLO
ws = wb.create_sheet('FACTORES_DESARROLLO', 2)
ws['A1'] = 'FACTORES DE DESARROLLO  h -> 12 meses'; ws['A1'].font = TIT
ws['A2'] = 'Chain-ladder ponderado por n. Deben decrecer con el horizonte.'
ws['A2'].font = SUB
for j, h in enumerate(['poblacion'] + ['%dm' % h for h in HZ], start=1):
    cel = ws.cell(row=4, column=j, value=h); cel.font = HF; cel.fill = HDR
    cel.alignment = Alignment(horizontal='center')
for i, (sh, b, n) in enumerate(HOJAS):
    r = 5 + i
    ws.cell(row=r, column=1, value=sh).font = BLD
    for j, h in enumerate(HZ, start=2):
        c = ws.cell(row=r, column=j, value=FAC[sh][h])
        c.font = NOR; c.number_format = N3; c.border = BOR
ws.column_dimensions['A'].width = 24
for j in range(2, 12):
    ws.column_dimensions[get_column_letter(j)].width = 9

wb._sheets = [wb['LEEME'], wb['RESUMEN'], wb['FACTORES_DESARROLLO']] + \
             [wb[s] for s, _, _ in HOJAS]
OUT.parent.mkdir(exist_ok=True)
wb.save(OUT)
print()
print("  escrito: %s" % OUT)
print("  hojas: %d" % len(wb.sheetnames))
