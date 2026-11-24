# -*- coding: utf-8 -*-
"""
04  Asignar el nivel R distrital (score directo v3) a cada persona.

El ubigeo de RENIEC no es el de INEI (Callao 24 vs 07 y corrimiento de Cusco a Tumbes),
por eso no se cruza por codigo sino en cascada, cada nodo solo sobre lo no resuelto:
  N1  departamento + provincia + distrito normalizados
  N2  departamento + distrito normalizados
  N3  ubigeo INEI del poligono distrital que contiene el X,Y (point-in-polygon)
Ademas se deja el cruce puramente geometrico (r_label_geo) para control de concordancia.

Entradas: base_fen_distancias.parquet (fase 3) con ubigeo_reniec, departamento_reniec,
          provincia_reniec, distrito_reniec (domicilio de e_perm_aws.t_mst_reniec_rsk;
          si no los trae, --domicilio con key_value + esos campos)
          grado_elnino_ubigeo_v3.csv: export de disc_model_owner.grado_elnino_ubigeo_v3 (1 890 distritos,
          columnas de _v3_create.sql; no es grado_fen_v3.csv)
          Riesgo_MMasa_Distritos.shp (CENEPRED, campo UBIGEO en formato INEI)
Salida:   base_fen_r.parquet = entrada + llaves normalizadas, ubigeo_formato_inei,
          r_label_geo, r_nivel_geo, flg_nodo, ubigeo_inei_nodo, r_label, r_nivel,
          patron_evento, flg_concordancia

Uso: python 04_score_directo_ubigeo.py --base base_fen_distancias.parquet --catalogo grado_elnino_ubigeo_v3.csv --distritos Riesgo_MMasa_Distritos.shp --salida base_fen_r.parquet [--domicilio domicilio_reniec.parquet]
"""
import argparse

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from comun import log, norm

TRAE = ['cod_ubigeo', 'r_nivel', 'r_label', 'patron_evento']
LLAVES_N1 = ['departamento_norm', 'provincia_norm', 'distrito_norm']
LLAVES_N2 = ['departamento_norm', 'distrito_norm']


def preparar_catalogo(cat):
    cat = cat.copy()
    cat['departamento_norm'] = cat.departamento.map(norm)
    cat['provincia_norm'] = cat.provincia.map(norm)
    cat['distrito_norm'] = cat.distrito.map(norm)
    cat['r_nivel'] = pd.to_numeric(cat.r_nivel)
    # '000000' (San Antonio, Moquegua) no tiene codigo INEI: cruza solo por nombre
    cat_ine = cat[cat.cod_ubigeo != '000000'].drop_duplicates('cod_ubigeo').set_index('cod_ubigeo')
    return cat, cat_ine[['r_nivel', 'r_label', 'patron_evento']]


def ubigeo_por_xy(d, ruta_distritos):
    import geopandas as gpd
    dist = gpd.read_file(ruta_distritos, columns=['UBIGEO']).to_crs('EPSG:4326')
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(d.lon_final, d.lat_final), crs='EPSG:4326')
    sj = gpd.sjoin(pts, dist, how='left', predicate='within')
    sj = sj[~sj.index.duplicated(keep='first')].reindex(d.index)
    return sj.UBIGEO.values


def cascada(d, cat, cat_ine):
    """d trae *_norm y ubigeo_formato_inei. Devuelve (res, flg_nodo, geo)."""
    geo = d[['ubigeo_formato_inei']].join(cat_ine, on='ubigeo_formato_inei')
    res = pd.DataFrame(index=d.index, columns=TRAE, dtype=object)
    flg = pd.Series('SIN_CRUCE', index=d.index)

    for llaves, etiqueta in [(LLAVES_N1, 'N1'), (LLAVES_N2, 'N2')]:
        pend = flg == 'SIN_CRUCE'
        if not pend.any():
            continue
        t = cat.drop_duplicates(llaves).set_index(llaves)[TRAE]
        j = d.loc[pend, llaves].join(t, on=llaves)
        idx = j.index[j.cod_ubigeo.notna()]
        res.loc[idx, TRAE] = j.loc[idx, TRAE].values
        flg.loc[idx] = etiqueta

    pend = (flg == 'SIN_CRUCE') & geo.r_label.notna()
    res.loc[pend, 'cod_ubigeo'] = d.loc[pend, 'ubigeo_formato_inei']
    res.loc[pend, 'r_nivel'] = pd.to_numeric(geo.loc[pend, 'r_nivel'], errors='coerce').astype('Float32')
    res.loc[pend, 'r_label'] = geo.loc[pend, 'r_label']
    res.loc[pend, 'patron_evento'] = geo.loc[pend, 'patron_evento'].values
    flg.loc[pend] = 'N3'
    return res, flg, geo


def main(a):
    cat, cat_ine = preparar_catalogo(pd.read_csv(a.catalogo, dtype=str))
    d = pq.read_table(a.base).to_pandas()
    if a.domicilio:
        dom = pq.read_table(a.domicilio, columns=['key_value', 'ubigeo_reniec', 'departamento_reniec',
                                                  'provincia_reniec', 'distrito_reniec']).to_pandas()
        d = d.merge(dom, on='key_value', how='left')
    orig = [c for c in d.columns if c not in ('r_nivel', 'r_label', 'patron_evento')]

    d['ubigeo_formato_reniec'] = d.ubigeo_reniec
    d['departamento_norm'] = d.departamento_reniec.map(norm)
    d['provincia_norm'] = d.provincia_reniec.map(norm)
    d['distrito_norm'] = d.distrito_reniec.map(norm)
    d['ubigeo_formato_inei'] = ubigeo_por_xy(d, a.distritos)

    res, flg, geo = cascada(d, cat, cat_ine)

    out = d[orig].copy()
    for c in ['ubigeo_formato_reniec', 'departamento_norm', 'provincia_norm', 'distrito_norm',
              'ubigeo_formato_inei']:
        out[c] = d[c]
    out['r_label_geo'] = geo.r_label.values
    out['r_nivel_geo'] = pd.to_numeric(geo.r_nivel, errors='coerce').astype('Float32').values
    out['flg_nodo'] = flg.values
    out['ubigeo_inei_nodo'] = res.cod_ubigeo
    out['r_label'] = res.r_label
    out['r_nivel'] = pd.to_numeric(res.r_nivel, errors='coerce').astype('Float32')
    out['patron_evento'] = res.patron_evento
    amb = out.ubigeo_inei_nodo.notna() & out.ubigeo_formato_inei.notna()
    out['flg_concordancia'] = np.where(amb, out.ubigeo_inei_nodo == out.ubigeo_formato_inei,
                                       -1).astype('int8')

    for k, v in out.flg_nodo.value_counts().items():
        log('%-10s %12s  %6.2f %%' % (k, f'{v:,}', 100 * v / len(out)))
    pq.write_table(pa.Table.from_pandas(out, preserve_index=False), a.salida,
                   compression='zstd', compression_level=3)
    log('escrito %s  %s filas x %d columnas' % (a.salida, f'{len(out):,}', out.shape[1]))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', required=True)
    ap.add_argument('--catalogo', required=True)
    ap.add_argument('--distritos', required=True)
    ap.add_argument('--salida', required=True)
    ap.add_argument('--domicilio')
    main(ap.parse_args())
