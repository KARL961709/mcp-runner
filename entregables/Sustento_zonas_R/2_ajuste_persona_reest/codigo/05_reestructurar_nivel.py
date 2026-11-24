# -*- coding: utf-8 -*-
"""
05  Reestructurar el nivel R distrital segun la posicion de la persona y la precision del X,Y.

Regimenes (parametros.json -> regimenes):
  A  api_cli, prec_m <= 300   tramo de dist_ma_m                   ajuste -2..+1, piso R4 si dist_ma_m = 0
  B  censo                    zona de exp25 (ventana 29 celdas)    ajuste -1..+1
  C  api_cli, prec_m > 300    zona de exp50 (ventana 57 celdas)    ajuste -1..+1
  exp = fraccion de celdas Muy Alto de CENEPRED en la ventana centrada en la celda del punto.
  R_NIVEL_REEST = clip(R + ajuste, 1, 5); R0 (fuera de vertiente Pacifico) no se mueve.

Entradas: base_fen_r.parquet (fase 4), carpeta CENEPRED (mismas capas de la fase 3)
Salida:   mca_bd_reniec_xy_fen_reestructurado.parquet = entrada + flg_regimen, tramo_dist,
          zona_exp, exp25, exp50, R_NIVEL_REEST, R_LABEL_REEST, flg_reest
          (se carga como disc_model_owner.mca_bd_reniec_xy_r_reest)

Uso: python 05_reestructurar_nivel.py --base base_fen_r.parquet --cenepred CENEPRED --salida mca_bd_reniec_xy_fen_reestructurado.parquet [--cache cache]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from comun import capas_cenepred, celda_recortada, grilla, log, parametros

P = parametros()
RES = P['grilla']['res_m']
CRS = P['grilla']['crs_metrico']
CHUNK = P['grilla']['poligonos_por_lote']
VENTANAS = P['ventanas_celdas']
NMIN, NMAX = P['nivel_min'], P['nivel_max']


def reglas(P):
    """Traduce parametros.json a filtro / metrica / cortes / etiquetas / delta / piso."""
    R = {}
    for r in P['regimenes']:
        def filtro(d, r=r):
            m = d.flg_fuente == r['fuente']
            if 'prec_m_max' in r:
                m &= d.prec_m <= r['prec_m_max']
            if 'prec_m_mayor_a' in r:
                m &= d.prec_m > r['prec_m_mayor_a']
            return m
        piso = None
        if r['piso']:
            piso = (lambda d, v=r['piso']['si_dist_ma_m_igual_a']: d.dist_ma_m == v,
                    r['piso']['nivel_min'])
        R[r['nombre']] = dict(
            filtro=filtro, metrica=r['metrica'], columna=r['columna'],
            cortes=[np.inf if c is None else c for c in r['cortes']],
            labels=[t for t, _ in r['tramos']], delta=dict(r['tramos']), piso=piso)
    return R


REGLAS = reglas(P)


def mascara_muy_alto(capas, H, W, tr):
    """1 en las celdas cubiertas por algun poligono de valor Muy Alto (5) en cualquier capa."""
    import pyogrio
    from rasterio.features import rasterize
    ma = np.zeros((H, W), 'uint8')
    for path, campo, *_ in capas:
        n, leidos = pyogrio.read_info(path)['features'], 0
        while leidos < n:
            g = pyogrio.read_dataframe(path, columns=[campo], skip_features=leidos, max_features=CHUNK)
            if not len(g):
                break
            sel = g[campo].astype('int16').to_numpy() == P['cenepred']['valor_muy_alto']
            if sel.any():
                np.maximum(ma, rasterize(zip(g.geometry.values[sel], np.ones(sel.sum(), 'uint8')),
                                         out_shape=(H, W), transform=tr, fill=0, dtype='uint8'), out=ma)
            leidos += CHUNK
    return ma


def exposicion(ma, row, col):
    """exp25 / exp50: media movil de la mascara Muy Alto, leida en la celda de cada punto."""
    from scipy.ndimage import uniform_filter
    ma = ma.astype('float32')
    return {n: uniform_filter(ma, size=c, mode='constant')[row, col] for n, c in VENTANAS.items()}


def reestructurar(d):
    """d: r_label, flg_fuente, prec_m, dist_ma_m, exp25, exp50. Agrega las columnas de salida."""
    d = d.copy()
    d['rn'] = pd.to_numeric(d.r_label.str[1:], errors='coerce')
    d['flg_regimen'] = 'SIN_REGIMEN'
    d['tramo_dist'] = pd.Series(pd.NA, index=d.index, dtype=object)
    d['zona_exp'] = pd.Series(pd.NA, index=d.index, dtype=object)
    delta = pd.Series(np.nan, index=d.index)
    rest = pd.Series(np.nan, index=d.index)

    for nombre, R in REGLAS.items():
        m = R['filtro'](d)
        d.loc[m, 'flg_regimen'] = nombre
        tramo = pd.cut(d.loc[m, R['metrica']], R['cortes'], labels=R['labels'])
        d.loc[m, R['columna']] = tramo.astype(object)
        delta[m] = tramo.map(R['delta']).astype(float)
        r = (d.loc[m, 'rn'] + delta[m]).clip(NMIN, NMAX)
        if R['piso']:
            cond, minimo = R['piso']
            aplica = cond(d.loc[m]) & (d.loc[m, 'rn'] > 0)
            r[aplica] = r[aplica].clip(lower=minimo)
        rest[m] = r

    rest = rest.where(d.rn > 0, np.where(d.rn.notna(), 0, np.nan))   # R0 congelado
    d['R_NIVEL_REEST'] = rest
    d['R_LABEL_REEST'] = rest.map(lambda v: f'R{int(v)}' if pd.notna(v) else None)
    d['flg_reest'] = np.where(d.rn.notna() & rest.notna(), (rest != d.rn).astype(int), None)
    return d


def main(a):
    from pyproj import Transformer
    capas = capas_cenepred(a.cenepred, P)
    xmin, ymax, W, H, tr = grilla(capas, RES)
    f = Path(a.cache) / 'muyalto.npy' if a.cache else None
    if f and f.exists():
        ma = np.load(f)
    else:
        ma = mascara_muy_alto(capas, H, W, tr)
        if f:
            f.parent.mkdir(parents=True, exist_ok=True)
            np.save(f, ma)

    tabla = pq.read_table(a.base)
    d = tabla.select(['r_label', 'dist_ma_m', 'prec_m', 'flg_fuente',
                      'lon_final', 'lat_final']).to_pandas()
    X, Y = Transformer.from_crs('EPSG:4326', CRS, always_xy=True).transform(
        d.lon_final.values, d.lat_final.values)
    row, col = celda_recortada(X, Y, xmin, ymax, RES, W, H)
    for n, v in exposicion(ma, row, col).items():
        d[n] = v
    del ma

    d = reestructurar(d)
    assert (d.flg_regimen != 'SIN_REGIMEN').all(), 'hay filas sin regimen'
    assert (d.loc[d.rn == 0, 'R_NIVEL_REEST'] == 0).all(), 'se movio algun R0'

    cols = [('flg_regimen', pa.string()), ('tramo_dist', pa.string()), ('zona_exp', pa.string()),
            ('exp25', pa.float32()), ('exp50', pa.float32()),
            ('R_NIVEL_REEST', pa.float32()), ('R_LABEL_REEST', pa.string()), ('flg_reest', pa.int8())]
    out = tabla
    for c, tipo in cols:
        v = d[c]
        out = out.append_column(c, pa.array(v.astype(object).where(v.notna(), None)
                                             if tipo == pa.string() else v, type=tipo))
    pq.write_table(out, a.salida, compression='zstd', compression_level=3)
    mov = int((d.flg_reest == 1).sum())
    log('escrito %s  %s filas x %d columnas | reestructurados %s (%.2f %%)'
        % (a.salida, f'{out.num_rows:,}', out.num_columns, f'{mov:,}', 100 * mov / len(d)))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', required=True)
    ap.add_argument('--cenepred', required=True)
    ap.add_argument('--salida', required=True)
    ap.add_argument('--cache')
    main(ap.parse_args())
