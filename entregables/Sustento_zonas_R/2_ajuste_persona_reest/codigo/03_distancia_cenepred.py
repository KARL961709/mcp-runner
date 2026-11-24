# -*- coding: utf-8 -*-
"""
03  Distancia de cada persona a la zona Muy Alto (y Alto) de susceptibilidad CENEPRED.

Metodo: las capas de inundacion y movimiento de masas se rasterizan a 180 m (UTM 18S);
Unificado = MAX(clase inundacion, clase mov. masas), clase = valor CENEPRED - 1
(4 Muy Alto, 3 Alto, 2 Medio, 0 sin peligro). Se calcula una vez el campo de distancia
euclidiana y cada punto lee el valor de su celda. Sin gate Pacifico.

Entradas: universo_reniec_xy.parquet (fase 2), carpeta CENEPRED con
          mov_masas/susc_mmasa_pp.shp e inundacion/susc_inund_pp.shp
Salida:   base_fen_distancias.parquet = universo + dist_am_m, dist_ma_m,
          flg_ma_300, flg_ma_500, flg_ma_1000, FLG_ALTO

Uso: python 03_distancia_cenepred.py --universo universo_reniec_xy.parquet --cenepred CENEPRED --salida base_fen_distancias.parquet [--cache cache]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

from comun import capas_cenepred, celda_con_borde, grilla, log, parametros

P = parametros()
RES = P['grilla']['res_m']
CRS = P['grilla']['crs_metrico']
CHUNK = P['grilla']['poligonos_por_lote']
BANDAS = P['marcas']['bandas_muy_alto_m']
BANDA_ALTO = P['marcas']['banda_alto_m']
CLASE_MA = P['cenepred']['clase_muy_alto']
CLASE_ALTO = P['cenepred']['clase_alto']


def rasterizar_unificado(capas, H, W, tr):
    import pyogrio
    from rasterio.features import rasterize
    uni = np.zeros((H, W), 'uint8')
    for path, cnum, ctxt, esperado in capas:
        n = pyogrio.read_info(path)['features']
        leidos = 0
        while leidos < n:
            g = pyogrio.read_dataframe(path, columns=[cnum, ctxt],
                                       skip_features=leidos, max_features=CHUNK)
            if not len(g):
                break
            val = g[cnum].astype('int16').to_numpy()
            txt = g[ctxt].astype(str).str.strip().str.lower().to_numpy()
            # el valor numerico debe coincidir con su rotulo de texto
            if set(np.unique(val)) - set(esperado) or \
               any(((val == v) & (txt != t)).any() for v, t in esperado.items()):
                sys.exit('ABORTA: %s trae categorias inesperadas en %s/%s' % (path.name, cnum, ctxt))
            np.maximum(uni, rasterize(zip(g.geometry.values, (val - 1).astype('uint8')),
                                      out_shape=(H, W), transform=tr, fill=0, dtype='uint8'),
                       out=uni)
            leidos += CHUNK
        log('%s rasterizada' % path.name)
    return uni


def campos_distancia(uni):
    from scipy.ndimage import distance_transform_edt
    dist_ma = distance_transform_edt(uni != CLASE_MA, sampling=(RES, RES)).astype('float32')
    dist_am = distance_transform_edt(uni < CLASE_ALTO, sampling=(RES, RES)).astype('float32')
    return dist_ma, dist_am


def marcar(X, Y, dist_ma, dist_am, xmin, ymax, W, H):
    """Distancias y marcas por punto; fuera de grilla: distancia nula y marcas en 0."""
    ri, ci, ok = celda_con_borde(X, Y, xmin, ymax, RES, W, H)
    dm = np.where(ok, dist_ma[ri, ci], np.nan).astype('float32')
    da = np.where(ok, dist_am[ri, ci], np.nan).astype('float32')
    flags = [np.where(ok & (dm <= b), 1, 0).astype('int8') for b in BANDAS] + \
            [np.where(ok & (da <= BANDA_ALTO), 1, 0).astype('int8')]
    return da, dm, flags, ok


def main(a):
    from pyproj import Transformer
    capas = capas_cenepred(a.cenepred, P)
    xmin, ymax, W, H, tr = grilla(capas, RES)
    log('grilla %d x %d = %.1f M celdas de %.0f m' % (W, H, W * H / 1e6, RES))

    cache = Path(a.cache) if a.cache else None
    f_ma, f_am = (cache / 'dist_ma.npy', cache / 'dist_am.npy') if cache else (None, None)
    if cache and f_ma.exists() and f_am.exists():
        dist_ma, dist_am = np.load(f_ma), np.load(f_am)
    else:
        dist_ma, dist_am = campos_distancia(rasterizar_unificado(capas, H, W, tr))
        if cache:
            cache.mkdir(parents=True, exist_ok=True)
            np.save(f_ma, dist_ma)
            np.save(f_am, dist_am)

    pf = pq.ParquetFile(a.universo)
    cols_in = pf.schema_arrow.names
    nuevas = [('dist_am_m', pa.float32()), ('dist_ma_m', pa.float32())] + \
             [('flg_ma_%d' % b, pa.int8()) for b in BANDAS] + [('FLG_ALTO', pa.int8())]
    esquema = pa.schema(list(pf.schema_arrow) + [pa.field(n, t) for n, t in nuevas])
    tf = Transformer.from_crs('EPSG:4326', CRS, always_xy=True)
    n_tot = n_fuera = 0
    with pq.ParquetWriter(a.salida, esquema, compression='zstd', compression_level=3) as w:
        for i in range(pf.metadata.num_row_groups):
            t = pf.read_row_group(i, columns=cols_in)
            X, Y = tf.transform(t.column('lon_final').to_numpy(zero_copy_only=False),
                                t.column('lat_final').to_numpy(zero_copy_only=False))
            da, dm, flags, ok = marcar(X, Y, dist_ma, dist_am, xmin, ymax, W, H)
            w.write_table(pa.table([t.column(c) for c in cols_in] +
                                   [pa.array(da), pa.array(dm)] + [pa.array(f) for f in flags],
                                   schema=esquema))
            n_tot += len(dm)
            n_fuera += int((~ok).sum())
    log('escrito %s  %s filas  fuera de grilla %s' % (a.salida, f'{n_tot:,}', f'{n_fuera:,}'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--universo', required=True)
    ap.add_argument('--cenepred', required=True)
    ap.add_argument('--salida', required=True)
    ap.add_argument('--cache')
    main(ap.parse_args())
