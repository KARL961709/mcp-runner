# -*- coding: utf-8 -*-
"""Reconstruye el parquet de variables macro con tickers BCRP VERIFICADOS.

POR QUE EXISTE ESTE ARCHIVO
    El parquet heredado (macro_feature_engineering_expanded.parquet) tenia el
    mapeo nombre -> ticker CORRIDO. Verificado contra el diccionario oficial:
        Emision_primaria    -> PN00002MM = Activos Externos Netos de Corto Plazo (millones US$)
        Circulante          -> PN00003MM = Activos Externos Netos de CP, Activos (millones US$)
        Produccion_comercio -> PN01803AM = Produccion agropecuaria, Pecuario, PORCINO (miles de t)
    O sea ninguna de las tres era lo que su nombre decia. El sintoma que lo
    delato: Circulante > Emision_primaria en todos los meses, imposible bajo la
    definicion del BCRP (emision = circulante + encaje).

COMO SE EVITA QUE VUELVA A PASAR
    1. La columna SE LLAMA por su ticker, no por un nombre a mano.
    2. Sale un diccionario al lado, con la definicion oficial de cada columna.
    3. Ningun nombre humano entra al pipeline: la trazabilidad es el ticker.

FUENTE
    bcrp_e2ea_rsk.csv       784,789 filas  codmes / ticker / valor  201001-202605
    bcrp_e2ea_rsk_dicc.csv  4,228 tickers con nombre, definicion, unidad, familia
    Ambos ya descargados y validados contra la API del BCRP (columna validado_api).

QUE SE EXCLUYE Y POR QUE
    Las familias que el propio sistema financiero determina: credito, banca,
    morosidad, dolarizacion, tasas de colocacion. Para un modelo de admision, una
    macro que el banco ayuda a mover no es un factor sistemico: es un espejo.
"""
import os, re, sys
from pathlib import Path
import numpy as np
import pandas as pd

FUENTE = Path(r'C:/Users/CARLOS/Documents/2026/GDM/Calibración/Comportamental BN - Validación/data')
SALIDA = Path(__file__).resolve().parent.parent.parent / 'Data'
INI, FIN = '201801', '202605'

FAM_OK = ['Actividad / PBI', 'Produccion sectorial', 'Inflacion / precios',
          'Inflacion subyacente', 'Empleo / ingresos', 'Expectativas / confianza',
          'Expectativas de inflacion', 'Sector externo / comercio', 'Tipo de cambio',
          'Commodities', 'Fiscal / sector publico', 'Reservas internacionales',
          'Inversion / consumo', 'Riesgo pais / mercado capitales', 'Pensiones (SPP)']

def norm(s):
    """quita acentos para comparar familias sin depender del encoding del csv"""
    return (str(s).replace('Ã©', 'e').replace('Ã³', 'o').replace('Ã­', 'i')
            .replace('Ã¡', 'a').replace('Ãº', 'u').replace('Ã±', 'n')
            .replace('Ã­', 'i').replace('Â', ''))

dic = pd.read_csv(FUENTE / 'bcrp_e2ea_rsk_dicc.csv', encoding='latin-1')
dat = pd.read_csv(FUENTE / 'bcrp_e2ea_rsk.csv', encoding='latin-1')
dat['codmes'] = dat.codmes.astype(str)
dic['fam'] = dic.familia_macro.map(norm)
print('fuente: %d filas, %d tickers, %s a %s' % (len(dat), dat.ticker.nunique(),
                                                 dat.codmes.min(), dat.codmes.max()))

sel = dic[dic.fam.isin(FAM_OK)].copy()
d = dat[(dat.codmes >= INI) & (dat.codmes <= FIN) & dat.ticker.isin(sel.ticker)]
cob = d.groupby('ticker').codmes.nunique()
vivos = cob[cob >= 80].index                      # cobertura casi completa del tramo
sel = sel[sel.ticker.isin(vivos)]
print('familias exogenas: %d tickers, con cobertura >= 80 meses: %d' % (
    dic.fam.isin(FAM_OK).sum(), len(sel)))

w = (d[d.ticker.isin(vivos)]
     .pivot_table(index='codmes', columns='ticker', values='valor', aggfunc='last')
     .sort_index())
# calendario completo: un hueco de mes debe ser NaN, no un salto silencioso
cal = pd.period_range(pd.Period(INI, 'M'), pd.Period(FIN, 'M'), freq='M').strftime('%Y%m')
w = w.reindex(cal)
print('panel: %d meses x %d series   huecos: %d' % (w.shape[0], w.shape[1], int(w.isna().sum().sum())))

out = {'codmes': w.index.values}
meta = []
for tk in w.columns:
    s = w[tk]
    base = {'niv': s, 'var12': s.pct_change(12) * 100, 'dev12': s - s.rolling(12).mean()}
    for tf, serie in base.items():
        for lg in range(0, 7):
            col = '%s_%s_lag%d' % (tk, tf, lg)
            out[col] = serie.shift(lg).values
            meta.append((col, tk, tf, lg))
mac = pd.DataFrame(out)
md = pd.DataFrame(meta, columns=['columna', 'ticker', 'transformacion', 'lag'])
md = md.merge(dic[['ticker', 'nombre', 'definicion', 'unidad', 'familia_macro', 'fuente']],
              on='ticker', how='left')
md['transformacion_desc'] = md.transformacion.map({
    'niv': 'nivel de la serie',
    'var12': 'variacion porcentual interanual',
    'dev12': 'desvio respecto de su media movil de 12 meses'})

SALIDA.mkdir(parents=True, exist_ok=True)
mac.to_parquet(SALIDA / 'macro_bcrp_v2.parquet', index=False, compression='snappy')
md.to_csv(SALIDA / 'macro_bcrp_v2_diccionario.csv', index=False, encoding='utf-8')
print('escrito: macro_bcrp_v2.parquet   %d meses x %d columnas   %.1f MB' % (
    len(mac), mac.shape[1] - 1, os.path.getsize(SALIDA / 'macro_bcrp_v2.parquet') / 1e6))
print('escrito: macro_bcrp_v2_diccionario.csv  %d filas' % len(md))
print()
print('control: toda columna resuelve a un ticker con definicion oficial')
print('  columnas: %d   con definicion: %d   sin definicion: %d' % (
    len(md), md.definicion.notna().sum(), md.definicion.isna().sum()))
