# -*- coding: utf-8 -*-
"""Reconstruye Data/macro_tcnb.csv desde el IPC oficial del BCRP.

POR QUE EXISTE
    macro_tcnb.csv entraba al pipeline como insumo SIN codigo generador: siete
    scripts lo leen y ninguno lo escribia. Eso dejaba sin trazar el dato que
    gobierna el factor sistemico de toda la calibracion. Este archivo cierra eso.

QUE SERIE ES
    PN38705PM del BCRP - Indice de precios al consumidor de Lima Metropolitana.
    Identificada por coincidencia EXACTA de valores contra el archivo heredado en
    sus meses recientes, no por el nombre. Base Dic.2021 = 100.

    infl = variacion interanual:  (IPC_t / IPC_(t-12) - 1) * 100
    Verificado contra el archivo heredado: reproduce su columna infl con 1.8e-15
    en los meses donde los dos vintages coinciden.

EL VINTAGE IMPORTA
    Consultado el 2026-08-14, el BCRP tenia REVISADOS 41 de los 52 meses que
    solapaban con el extracto heredado, desde 202201, con diferencias de hasta
    0.518 en nivel. Es rebase mas revision: los cocientes no son constantes, asi
    que la variacion interanual TAMBIEN cambia (hasta +0.396 pp en 202406).
    Por eso el archivo viejo se conserva al lado con su fecha de corte en el
    nombre en vez de sobrescribirse: dos vintages distintos no son un error de
    uno de los dos, y hay que poder reproducir el que se uso.

EL EMPALME NO SE RESUELVE ACA
    Este script deja los meses proyectados con la senda BASE cruda de relleno.
    La mensualizacion de verdad la hace 00c_mensualiza_senda.py, que corre
    despues: desagrega el trimestral del BCRP respetando su valor exacto, y de
    paso resuelve el empalme metiendo los meses ya observados dentro de la
    restriccion trimestral. Hubo antes un re-anclaje con decaimiento aca mismo:
    se quito porque apuntaba en direccion contraria a la restriccion trimestral
    y tenia un parametro -el horizonte de 6 meses- que nadie podia medir.

LO QUE ESTE SCRIPT NO HACE
    No re-estima la senda. De donde sale la proyeccion trimestral no esta
    trazado: no hay script que la genere ni fuente citada en el archivo.

USO
    python Programas/analisis/00b_refresca_macro_bcrp.py <tsv_bcrp>
    donde <tsv_bcrp> es codmes<TAB>ipc, una linea por mes, bajado de
    https://estadisticas.bcrp.gob.pe/estadisticas/series/api/PN38705PM/json/<ini>/<fin>/ing
"""
import os
import shutil
import sys

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(RAIZ, 'Data')
DEST = os.path.join(DATA, 'macro_tcnb.csv')
TSV = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, 'bcrp_ipc_PN38705PM.tsv')

nue = pd.read_csv(TSV, sep='\t', names=['codmes', 'ipc'], dtype={'codmes': str})
nue = nue.drop_duplicates('codmes').sort_values('codmes').set_index('codmes')
vie = pd.read_csv(DEST, dtype={'codmes': str}).set_index('codmes')
print("  BCRP  : %s..%s  (%d meses)" % (nue.index.min(), nue.index.max(), len(nue)))
print("  actual: %s..%s  (%d meses, %d con ipc)"
      % (vie.index.min(), vie.index.max(), len(vie), vie.ipc.notna().sum()))

com = [k for k in vie.index if k in nue.index and pd.notna(vie.ipc.get(k))]
dif = np.array([vie.ipc[k] - nue.ipc[k] for k in com])
rev = int((np.abs(dif) > 1e-6).sum())
print("  traslape %d meses  ·  REVISADOS %d  ·  dif max %.6f  ·  media %+.6f"
      % (len(com), rev, np.abs(dif).max(), dif.mean()))

# eje mensual continuo: sin esto, un hueco desalinea el shift(12) y la variacion
# interanual sale contra el mes equivocado sin dar error
ini = min(vie.index.min(), nue.index.min())
eje = pd.period_range(ini, vie.index.max(), freq='M').strftime('%Y%m')
o = pd.DataFrame(index=eje)
o['ipc'] = nue.ipc.reindex(eje)
o['infl'] = 100 * (o.ipc / o.ipc.shift(12) - 1)
ult = str(nue.index.max())
o['fuente'] = np.where(o.index <= ult, 'observado', vie.fuente.reindex(eje).fillna('proy BASE'))
# en los meses observados los tres escenarios son el dato; hacia adelante se
# copian del archivo previo, que es lo unico disponible (ver cabecera)
for c in ['infl_BASE', 'infl_PESIMISTA', 'infl_OPTIMISTA']:
    o[c] = np.where(o.index <= ult, o.infl, vie[c].reindex(eje))
# infl es la columna que lee el paso 03 (MACRO_COL). Donde no hay IPC observado
# toma la senda BASE: la metodologia proyecta hacia adelante y el archivo
# heredado ya lo hacia asi. Calcularla SOLO desde el IPC la dejaba nula desde el
# primer mes proyectado, y el gate del paso 03 no habria levantado hasta que
# alguien extendiera la ventana -- un bug que espera.
# Donde no hay IPC observado, infl toma la senda BASE CRUDA como relleno. El
# empalme y la mensualizacion de verdad los hace 00c_mensualiza_senda.py, que
# corre despues y reescribe estos meses respetando el valor trimestral del BCRP.
# Aca solo se garantiza que la columna no quede nula: el paso 03 la lee y su
# gate no levanta hasta que la ventana llegue a un mes nulo.
o['infl'] = o.infl.fillna(pd.Series(o.infl_BASE.values, index=o.index))
o['macro_proy'] = (o.index > ult).astype(int)
o = o.loc[o.index >= vie.index.min()]
o.index.name = 'codmes'

bak = DEST.replace('.csv', '_vintage_%s.csv' % str(vie[vie.ipc.notna()].index.max()))
if not os.path.exists(bak):
    shutil.copy2(DEST, bak)
    print("  respaldo del vintage anterior: %s" % os.path.basename(bak))
o.reset_index().to_csv(DEST, index=False)

cmp_ = pd.DataFrame({'vieja': vie.infl.reindex(o.index), 'nueva': o.infl}).dropna()
cmp_['d'] = cmp_.nueva - cmp_.vieja
print()
print("  escrito: macro_tcnb.csv  %s..%s  (%d meses, %d observados)"
      % (o.index.min(), o.index.max(), len(o), int((o.fuente == 'observado').sum())))
print("  meses observados NUEVOS: %s" % ", ".join(
    k for k in o.index[o.fuente == 'observado'] if pd.isna(vie.ipc.get(k))))
print("  cambio en la inflacion: media %+.3f pp  ·  min %+.3f  ·  max %+.3f  ·  |d|>0.10 en %d de %d"
      % (cmp_.d.mean(), cmp_.d.min(), cmp_.d.max(), int((cmp_.d.abs() > .10).sum()), len(cmp_)))
assert o.loc[o.fuente == 'observado', 'ipc'].notna().all(), 'un mes observado quedo sin ipc'
assert o.infl.isna().sum() == 0,     'infl quedo nula en %d meses. El paso 03 lee esta columna y su gate solo '     'levanta cuando la ventana llega hasta ahi: revisar el fillna de la senda '     'BASE' % o.infl.isna().sum()
assert o.index.is_monotonic_increasing and not o.index.duplicated().any(), 'eje roto'
print("  OK: todo mes observado tiene ipc, eje continuo y sin duplicados")
