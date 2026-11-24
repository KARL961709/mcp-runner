# -*- coding: utf-8 -*-
"""
Funciones compartidas por las fases 1 a 5: parametros, normalizacion de nombres,
grilla de 180 m sobre las capas CENEPRED y ubicacion de puntos en la grilla.
"""
import json
import re
import time
import unicodedata
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
_T0 = time.time()


def log(m):
    print('[%7.1fs] %s' % (time.time() - _T0, m), flush=True)


def parametros(ruta=None):
    with open(ruta or AQUI / 'parametros.json', encoding='utf-8') as f:
        return json.load(f)


def norm(s):
    """Mayusculas, sin tildes, sin puntuacion, espacios colapsados. Igual para ambas bases."""
    s = unicodedata.normalize('NFD', str(s or ''))
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r'[^A-Z0-9 ]', ' ', s.upper())).strip()


def capas_cenepred(dir_cenepred, P):
    return [(Path(dir_cenepred) / c['ruta'], c['campo_num'], c['campo_txt'],
             {int(k): v for k, v in c['esperado'].items()}) for c in P['cenepred']['capas']]


def grilla(capas, res):
    """Union de los bounds de ambas capas; celda exacta de `res` m, origen arriba-izquierda."""
    import pyogrio
    from rasterio.transform import from_origin
    bb = np.array([pyogrio.read_info(p)['total_bounds'] for p, *_ in capas])
    xmin, ymin, xmax, ymax = bb[:, 0].min(), bb[:, 1].min(), bb[:, 2].max(), bb[:, 3].max()
    W, H = int(np.ceil((xmax - xmin) / res)), int(np.ceil((ymax - ymin) / res))
    ymax = ymin + H * res
    return xmin, ymax, W, H, from_origin(xmin, ymax, res, res)


def celda_con_borde(X, Y, xmin, ymax, res, W, H):
    """Fila/columna de cada punto y marca `ok` de dentro de grilla (fase 3)."""
    col, row = np.floor((X - xmin) / res), np.floor((ymax - Y) / res)
    ok = np.isfinite(col) & np.isfinite(row)
    col = np.nan_to_num(col).astype('int64')
    row = np.nan_to_num(row).astype('int64')
    ok &= (col >= 0) & (col < W) & (row >= 0) & (row < H)
    return np.clip(row, 0, H - 1), np.clip(col, 0, W - 1), ok


def celda_recortada(X, Y, xmin, ymax, res, W, H):
    """Fila/columna recortadas al borde, sin marca de fuera de grilla (fase 5)."""
    col = np.clip(np.nan_to_num(np.floor((X - xmin) / res)).astype('int64'), 0, W - 1)
    row = np.clip(np.nan_to_num(np.floor((ymax - Y) / res)).astype('int64'), 0, H - 1)
    return row, col
