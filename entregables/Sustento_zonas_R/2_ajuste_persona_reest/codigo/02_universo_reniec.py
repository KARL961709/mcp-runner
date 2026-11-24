# -*- coding: utf-8 -*-
"""
02  Universo RENIEC con X,Y = API Cliente (fase 1) + Censo para el resto.

Entradas (extracciones del banco, disjuntas por key_value, todas con lon_final/lat_final):
  bd_reniec_api.parquet       2 020 852  personas RENIEC con X,Y de API Cliente           flg_fuente = 'api_cli'
  bd_censo_xmayor77.parquet   8 099 557  resto, X,Y de e_perm_aws.t_agg_censo_enrich_rsk  flg_fuente = 'censo'
  bd_censo_xmenor77.parquet   9 485 368  idem
  Las dos extracciones de censo son una particion por tamano de la misma consulta; el criterio
  "77" no quedo documentado en el builder (ver LEEME, PASOS SIN CODIGO CONSERVADO).
  En censo prec_m = 9999.99 significa precision desconocida (error tipico medido: 2.5 km).
Salida: universo_reniec_xy.parquet (solo personas con coordenada).

Uso: python 02_universo_reniec.py --entradas bd_reniec_api.parquet bd_censo_xmayor77.parquet bd_censo_xmenor77.parquet --salida universo_reniec_xy.parquet
"""
import argparse

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from comun import log


def construir(entradas, salida):
    partes = []
    for f in entradas:
        d = pq.read_table(f).to_pandas()
        log('%-40s %12s filas' % (f, f'{len(d):,}'))
        partes.append(d)
    u = pd.concat(partes, ignore_index=True)

    dup = int(u.key_value.duplicated().sum())
    assert dup == 0, 'hay %d key_value repetidos entre extracciones' % dup
    assert u.lon_final.notna().all() and u.lat_final.notna().all(), 'hay filas sin coordenada'

    for k, v in u.flg_fuente.value_counts().items():
        log('flg_fuente = %-8s %12s  %5.2f %%' % (k, f'{v:,}', 100 * v / len(u)))
    pq.write_table(pa.Table.from_pandas(u, preserve_index=False), salida,
                   compression='zstd', compression_level=3)
    log('escrito %s  %s filas' % (salida, f'{len(u):,}'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--entradas', nargs='+', required=True)
    ap.add_argument('--salida', required=True)
    a = ap.parse_args()
    construir(a.entradas, a.salida)
