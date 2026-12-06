# -*- coding: utf-8 -*-
"""Un solo Excel, una sola hoja, todo en columnas. Listo para seleccionar y graficar.

Autocontenido: arma las series desde los parquets fuente, sin depender de csv
intermedios. Correr con REE_OUTDIR apuntando a Resultados/, como el resto del
pipeline."""
import glob
import json
import os
from datetime import date

import pyarrow.parquet as pq

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from scipy.stats import norm

P = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/TCNOBANK/ENTREGA_TCNB"
OUT = P + "/Resultados/factor_macro_simple.xlsx"
mm = json.load(open(P + "/Resultados/json/macro_model.json"))
BETA, MU = mm['macro_beta'], mm['macro_mu']

mac = pd.read_csv(P + "/Data/macro_tcnb.csv", dtype={'codmes': str}).set_index('codmes')
# SIN piso de n: van todos los meses. El piso de 100 altas por entidad que habia
# antes abria huecos en 202004-202006 y 202008-202009 -- meses COVID donde los
# bancos casi no colocaron (IBK: 15 altas en abril 2020). Un hueco en la serie se
# lee como error de dato, asi que van todos y el n viaja al lado para juzgar la
# precision de cada fila.
COVID = ['2020%02d' % m for m in range(1, 13)]
E5 = ['00001', '00002', '00004', '00006', '00142']
_fs = sorted(glob.glob(os.path.join(P, "Data", "fuente", "macro", "*")))
_d = pd.concat([pq.read_table(f, columns=['entidad', 'codmes_mrm', 'target_12m',
                                          'flg_clean_macro']).to_pandas() for f in _fs],
               ignore_index=True)
_d['codmes_mrm'] = _d.codmes_mrm.astype(str)
_d = _d[(_d.flg_clean_macro == 1) & _d.target_12m.notna() & _d.entidad.isin(E5)]
rd = _d.groupby('codmes_mrm').agg(n_ssff=('target_12m', 'size'), d_ssff=('target_12m', 'sum'))
_i = _d[_d.entidad == '00002'].groupby('codmes_mrm').agg(n_ibk=('target_12m', 'size'),
                                                         d_ibk=('target_12m', 'sum'))
rd = rd.join(_i, how='outer')
rd['rd_ssff'] = rd.d_ssff / rd.n_ssff
rd['rd_ibk'] = rd.d_ibk / rd.n_ibk
# ciclo: a cada banco se le resta su propio nivel en escala probit
_pv = _d.pivot_table(index='codmes_mrm', columns='entidad', values='target_12m',
                     aggfunc='mean').reindex(columns=E5)
_zp = pd.DataFrame(norm.ppf(_pv.clip(1e-6, 1 - 1e-6).values), index=_pv.index, columns=E5)
rd['ciclo5'] = (_zp - _zp.mean()).mean(axis=1)
rd = rd.sort_index()
ciclo5 = rd.ciclo5
rd.to_csv(P + "/Resultados/csv/rd_ibk_ssff.csv")

T = [c for c in mac.index if '201902' <= c <= '202712']
_pr = [c for c in T if str(mac.loc[c].fuente).startswith('proy')]
ULT_OBS, PRIM_PROY = T[T.index(_pr[0]) - 1], _pr[0]

HDR = ['codmes', 'fecha', 'Ciclo macro', 'Ciclo 5 bancos', 'Inflacion observada',
       'Proy base', 'Proy optimista', 'Proy pesimista', 'RD IBK', 'RD SS.FF.',
       'n IBK', 'n SS.FF.', 'COVID', 'origen']
NOTA_COL = [
    '', '',
    'beta x (inflacion - mu). Es la inflacion llevada a unidades de ciclo.',
    'Lo que comparten los 5 bancos, medido con efectos fijos de entidad y de tiempo.',
    'Variacion interanual del IPC Lima, mes 0: el MISMO mes que la mora.',
    'Senda BCRP, escenario base. Arranca en ' + ULT_OBS + ' para empalmar con la observada.',
    'Senda BCRP, escenario optimista.',
    'Senda BCRP, escenario pesimista.',
    'Mora a 12 meses de Interbank (entidad 00002), altas del corte limpio.',
    'Mora a 12 meses de las 5 entidades juntas (BCP, IBK, Scotiabank, BBVA, Falabella).',
    'Altas de IBK del mes. Con n chico la RD es ruidosa: en 202004 son 15 casos.',
    'Altas de las 5 entidades del mes.',
    'SI = mes de 2020. El pipeline excluye todo 2020 de la LRA y de rho, y las cifras '
    'publicadas de correlacion tambien lo excluyen. Se dejan en la tabla para que la serie '
    'no tenga huecos, pero conviene marcarlos en el grafico.',
    'De donde sale la inflacion de esa fila.',
]

wb = Workbook(); ws = wb.active; ws.title = 'Datos'
ws['A1'] = 'Factor macro TC No Bancarizado — serie mensual'
ws['A1'].font = Font(name='Arial', size=14, bold=True, color='05603A')
ws['A2'] = ('Todo en esta hoja. Para graficar: seleccionar la columna B (fecha) y las series que '
            'se quieran, e insertar un grafico de lineas.')
ws['A2'].font = Font(name='Arial', size=10, italic=True, color='666666')
ws['A3'] = ('El ciclo y la inflacion en unidades de ciclo (C y D) comparten escala. Las RD (I y J) '
            'estan en % y necesitan eje secundario.')
ws['A3'].font = Font(name='Arial', size=10, italic=True, color='666666')

for j, (h, n) in enumerate(zip(HDR, NOTA_COL), start=1):
    c = ws.cell(5, j, h)
    c.font = Font(name='Arial', size=10, bold=True, color='FFFFFF')
    c.fill = PatternFill('solid', fgColor='05603A')
    c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center')
    if n:
        ws.cell(6, j, n).font = Font(name='Arial', size=8, italic=True, color='888888')
        ws.cell(6, j).alignment = Alignment(wrap_text=True, vertical='top')
ws.row_dimensions[5].height = 30
ws.row_dimensions[6].height = 46

AR = Font(name='Arial', size=10)
r0 = 7
for i, cm in enumerate(T):
    r = r0 + i
    q = mac.loc[cm]
    fuente = str(q.fuente) if isinstance(q.fuente, str) else ''
    obs = not fuente.startswith('proy')
    ws.cell(r, 1, cm).font = AR
    c = ws.cell(r, 2, date(int(cm[:4]), int(cm[4:]), 1)); c.number_format = 'mmm-yy'; c.font = AR
    # C: ciclo macro = beta*(infl - mu). Para meses proyectados usa el escenario base.
    inf = q.infl if pd.notna(q.infl) else (q.infl_BASE if pd.notna(q.infl_BASE) else np.nan)
    if pd.notna(inf):
        c = ws.cell(r, 3, round(float(BETA * (inf - MU)), 6)); c.number_format = '0.0000'; c.font = AR
    if cm in ciclo5.index and pd.notna(ciclo5[cm]):
        c = ws.cell(r, 4, round(float(ciclo5[cm]), 6)); c.number_format = '0.0000'; c.font = AR
    if obs and pd.notna(q.infl):
        c = ws.cell(r, 5, round(float(q.infl), 4)); c.number_format = '0.00'; c.font = AR
    # F,G,H: las tres sendas, empalmadas en el ultimo mes observado
    if (not obs) or cm == ULT_OBS:
        for k, col in [(6, 'infl_BASE'), (7, 'infl_OPTIMISTA'), (8, 'infl_PESIMISTA')]:
            v = q.infl if cm == ULT_OBS else q[col]
            if pd.notna(v):
                c = ws.cell(r, k, round(float(v), 4)); c.number_format = '0.00'; c.font = AR
    if cm in rd.index:
        for k, col in [(9, 'rd_ibk'), (10, 'rd_ssff')]:
            if pd.notna(rd.loc[cm, col]):
                c = ws.cell(r, k, round(float(rd.loc[cm, col]), 6))
                c.number_format = '0.00%'; c.font = AR
        for k, col in [(11, 'n_ibk'), (12, 'n_ssff')]:
            if pd.notna(rd.loc[cm, col]):
                c = ws.cell(r, k, int(rd.loc[cm, col])); c.number_format = '#,##0'
                # n chico en rojo: la RD de esa fila descansa en pocos casos
                c.font = Font(name='Arial', size=10,
                              color='C00000' if rd.loc[cm, col] < 100 else '000000')
    if cm in COVID:
        c = ws.cell(r, 13, 'SI')
        c.font = Font(name='Arial', size=9, bold=True, color='B45309')
    ws.cell(r, 14, fuente).font = Font(name='Arial', size=9, color='888888')

for col, wd in zip('ABCDEFGHIJKLMN', [9, 9, 12, 13, 13, 11, 12, 12, 10, 11, 9, 10, 7, 15]):
    ws.column_dimensions[col].width = wd
ws.freeze_panes = 'C7'
ws.auto_filter.ref = "A5:N%d" % (r0 + len(T) - 1)

# Pie: los parametros y las fronteras, en la misma hoja
p = r0 + len(T) + 2
ws.cell(p, 1, 'Parametros y fronteras').font = Font(name='Arial', size=11, bold=True, color='05603A')
PIE = [
    ('beta', '%.4f' % BETA, 'lleva la inflacion a unidades de ciclo'),
    ('mu', '%.4f' % MU, 'inflacion media; con infl = mu el ciclo vale 0'),
    ('carga', '%+.4f' % mm['betas_todos']['ftm'], 'lleva el ciclo al probit de la mora'),
    ('rho', '0.0332', 'correlacion de activos (piso; el panel midio 0.0244)'),
    ('lambda', '1.0', 'sensibilidad (tope: el MLE pide 2.60)'),
    ('', '', ''),
    ('RD hasta', '202506', 'el target necesita 12 meses de maduracion'),
    ('Meses COVID', '2020 completo', 'el pipeline los excluye de LRA y rho; aca van marcados'),
    ('r ciclo~inflacion', '+0.90', 'excluyendo 2020, que es el criterio del pipeline'),
    ('   sin excluir nada', '+0.80', 'en el confinamiento mora e inflacion se desacoplan'),
    ('Inflacion observada hasta', ULT_OBS, ''),
    ('Proyeccion BCRP desde', PRIM_PROY, 'tres escenarios'),
]
for i, (a, b, c_) in enumerate(PIE):
    ws.cell(p + 1 + i, 1, a).font = Font(name='Arial', size=9, bold=bool(a))
    ws.cell(p + 1 + i, 2, b).font = Font(name='Arial', size=9, color='0000FF')
    ws.cell(p + 1 + i, 3, c_).font = Font(name='Arial', size=9, italic=True, color='888888')
wb.save(OUT)
print("escrito: %s" % OUT)
print("  1 hoja, %d filas de datos, %d columnas" % (len(T), len(HDR)))
print("  RD: %s a 202506   ·  inflacion obs hasta %s  ·  proyeccion %s a %s" % (
    rd.index.min(), ULT_OBS, PRIM_PROY, T[-1]))
