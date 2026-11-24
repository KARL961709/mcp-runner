# -*- coding: utf-8 -*-
"""
01  Geocodificar las direcciones de API Cliente (texto -> X,Y).

Fuente: d_perm_aws.t_dmdireccion_apicliente (copia de E_DW_VIEWS.V_DMDIRECCION_APICLIENTE) con
        prioridad = 1 AND tipdoc = 1 AND direccion IS NOT NULL AND TRIM(direccion) <> ''
        (ver 01_extraer_api_cliente.sql)

Subcomandos, en orden:
  arcgis    limpia la direccion, deduplica por clave y geocodifica con ArcGIS (geopy).
            Entrada: parquet con departamento, provincia, distrito, ubigeo, direccion, manzana.
            Salida : parquet con lon/lat, nivel_xy, radio_km, precision_m.
  google    rescate con Google Geocoding de las filas estado_cascada = 'candidato_google'.
            La API key se lee de la variable de entorno indicada en parametros.json.
            Salida : cache SQLite con la respuesta cruda.
  fusionar  incorpora el rescate Google con control espacial (el punto debe caer en el
            distrito declarado) y solo con tipos ROOFTOP / RANGE_INTERPOLATED / GEOMETRIC_CENTER.
            Salida : parquet de cascada con lon_final, lat_final, nivel_final, radio_final.

Uso:
  python 01_geocodificar_api_cliente.py arcgis   --entrada tramo.parquet --salida tramo_geo.parquet --cache arcgis.sqlite
  python 01_geocodificar_api_cliente.py google   --cascada cascada.parquet --cache google.sqlite
  python 01_geocodificar_api_cliente.py fusionar --cascada cascada.parquet --cache google.sqlite --distritos peru_dist.geojson --salida cascada_final.parquet
"""
import argparse
import os
import re
import sqlite3
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from comun import log, norm, parametros

P = parametros()
G = P['geocodificacion']
PAIS = G['pais']

ABREVIATURAS = {
    r'\bAV\b': 'AVENIDA', r'\bAVDA\b': 'AVENIDA', r'\bCA\b': 'CALLE', r'\bJR\b': 'JIRON',
    r'\bPSJE\b': 'PASAJE', r'\bPSJ\b': 'PASAJE', r'\bPJ\b': 'PASAJE', r'\bPROLG?\b': 'PROLONGACION',
    r'\bURB\b': 'URBANIZACION', r'\bMZ\b': 'MANZANA', r'\bLT\b': 'LOTE', r'\bDPTO\b': 'DEPARTAMENTO',
    r'\bINT\b': 'INTERIOR', r'\bAA\s*HH\b': 'ASENTAMIENTO HUMANO', r'\bPP\s*JJ\b': 'PUEBLO JOVEN',
    r'\bCP\b': 'CENTRO POBLADO', r'\bNRO\b': '', r'\bNO\b': '', r'\bS/?N\b': '',
}
PATRONES_NO_UTILES = (
    r'\bX{2,}\b', r'\bZ{2,}\b', r'\bSIN\s+DIRECCION\b', r'\bNO\s+(ESPECIFICA|INDICA|REGISTRA)\b',
    r'\bNINGUN[AO]?\b', r'\bPENDIENTE\b', r'\bDESCONOCID[AO]\b', r'^[\d\s/-]*$',
)
PREFIJOS_NOMBRE = (r'^DEPARTAMENTO\s+DE\s+', r'^DEPTO\.?\s+', r'^PROVINCIA\s+DE\s+',
                   r'^PROV\.?\s+', r'^DISTRITO\s+DE\s+', r'^DIST\.?\s+')
ALIAS_DEPARTAMENTO = {'LIMA METROPOLITANA': 'LIMA',
                      'PROVINCIA CONSTITUCIONAL DEL CALLAO': 'CALLAO',
                      'PROV CONST DEL CALLAO': 'CALLAO'}
REEMPLAZOS_ENCODING = {'\xac': 'N'}          # enie corrupta en origen
PATRON_COMBINANTES = '[\u0300-\u036f]'

TIPOS_MATCH_PRECISOS = ('PointAddress', 'StreetAddress', 'StreetAddressExt', 'BuildingName',
                        'Subaddress', 'house', 'building')
NIVELES_PRECISION = {
    'PointAddress': 'puerta', 'BuildingName': 'puerta', 'Subaddress': 'puerta', 'house': 'puerta',
    'building': 'puerta', 'StreetAddress': 'calle', 'StreetAddressExt': 'calle', 'StreetInt': 'calle',
    'road': 'calle', 'StreetName': 'via', 'Locality': 'localidad', 'POI': 'localidad',
    'PostalExt': 'localidad', 'suburb': 'localidad', 'neighbourhood': 'localidad',
}
ERRORES_TRANSITORIOS_ARCGIS = ('503', '502', '504', '429', 'timed out', 'timeout',
                               'Connection', 'Temporarily')
ERRORES_TRANSITORIOS_GOOGLE = ('OVER_QUERY_LIMIT', '429', 'Temporarily', 'Connection')


# ----------------------------------------------------------------------------- limpieza
def normalizar_texto(serie):
    return (serie.fillna('').str.normalize('NFKD')
            .str.replace(PATRON_COMBINANTES, '', regex=True).str.upper()
            .str.replace('#', ' ', regex=False)
            .str.replace(r'[^A-Z0-9/\s-]', ' ', regex=True)
            .str.replace(r'\s+', ' ', regex=True).str.strip())


def limpiar_direccion(direccion, manzana):
    texto = normalizar_texto(direccion)
    for patron, reemplazo in ABREVIATURAS.items():
        texto = texto.str.replace(patron, reemplazo, regex=True)
    texto = texto.str.replace(r'\s+', ' ', regex=True).str.strip()
    mz = normalizar_texto(manzana)
    agregar = mz.ne('') & ~texto.str.contains('MANZANA', regex=False)
    return texto.mask(agregar, texto + ' MANZANA ' + mz).str.strip()


def limpiar_nombre_geografico(serie):
    texto = serie.fillna('')
    for origen, destino in REEMPLAZOS_ENCODING.items():   # antes de normalizar
        texto = texto.str.replace(origen, destino, regex=False)
    texto = normalizar_texto(texto)
    for prefijo in PREFIJOS_NOMBRE:
        texto = texto.str.replace(prefijo, '', regex=True)
    return texto.str.strip().replace(ALIAS_DEPARTAMENTO)


def limpiar_ubigeo(serie):
    digitos = serie.fillna('').str.replace(r'\D', '', regex=True)
    ubigeo = digitos.str.zfill(6)
    valido = digitos.str.len().between(1, 6) & ubigeo.str[:2].between('01', '25')
    return ubigeo.where(valido, '')


def construir_clave(ubigeo, direccion):
    """ubigeo|tokens ordenados: misma direccion en distinto orden = misma clave."""
    tokens = direccion.str.split().map(lambda t: ' '.join(sorted(t)) if isinstance(t, list) else '')
    return ubigeo + '|' + tokens


def es_direccion_util(direccion):
    if len(direccion) < 8 or len(direccion.split()) < 2:
        return False
    return not any(re.search(p, direccion) for p in PATRONES_NO_UTILES)


def limpiar(df):
    df = df.copy()
    df['departamento_limpio'] = limpiar_nombre_geografico(df['departamento'])
    df['provincia_limpio'] = limpiar_nombre_geografico(df['provincia'])
    df['distrito_limpio'] = limpiar_nombre_geografico(df['distrito'])
    df['ubigeo_limpio'] = limpiar_ubigeo(df['ubigeo'])
    manzana = df['manzana'] if 'manzana' in df else pd.Series('', index=df.index)
    df['manzana_limpio'] = normalizar_texto(manzana)
    df['direccion_limpia'] = limpiar_direccion(df['direccion'], manzana)
    df['clave'] = construir_clave(df['ubigeo_limpio'], df['direccion_limpia'])
    df['direccion_util'] = df['direccion_limpia'].map(es_direccion_util)
    return df


# ----------------------------------------------------------------------------- ArcGIS
_HILO = threading.local()


def abrir_cache_arcgis(ruta):
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ruta, check_same_thread=False)
    con.execute('PRAGMA journal_mode = WAL')
    con.execute('CREATE TABLE IF NOT EXISTS geocode (clave TEXT, backend TEXT, longitud REAL, '
                'latitud REAL, precision TEXT, calidad REAL, tipo_match TEXT, '
                'direccion_resuelta TEXT, estado TEXT, PRIMARY KEY (clave, backend))')
    con.commit()
    return con


def consultar_arcgis(consulta):
    from geopy.geocoders import ArcGIS
    if getattr(_HILO, 'geocoder', None) is None:
        _HILO.geocoder = ArcGIS(timeout=30)
    A = G['arcgis']
    for intento in range(A['reintentos']):
        try:
            return _HILO.geocoder.geocode(consulta, exactly_one=True,
                                          out_fields='Addr_type,Score,Match_addr'), None
        except Exception as e:
            if not any(m in str(e) for m in ERRORES_TRANSITORIOS_ARCGIS) or intento == A['reintentos'] - 1:
                return None, e
            time.sleep(A['espera_base_s'] * (2 ** intento))
    return None, None


def geocodificar_arcgis(r):
    consulta = (f"{r['direccion_limpia']}, {r['distrito_limpio']}, "
                f"{r['provincia_limpio']}, {r['departamento_limpio']}, {PAIS}")
    ub, err = consultar_arcgis(consulta)
    if err is not None:
        return (r['clave'], None, None, None, None, None, None, f'ERROR: {err}')
    if ub is None:
        return (r['clave'], None, None, None, None, None, None, 'SIN_COINCIDENCIA')
    crudo = ub.raw or {}
    atr = crudo.get('attributes') or {}
    return (r['clave'], ub.longitude, ub.latitude, None,
            crudo.get('score'), atr.get('Addr_type'), ub.address, 'OK')


def paso_arcgis(df, cache):
    A = G['arcgis']
    unicos = df[df['direccion_util']].drop_duplicates(subset='clave')
    con = abrir_cache_arcgis(cache)
    hechas = {f[0] for f in con.execute(
        "SELECT clave FROM geocode WHERE backend = 'arcgis' AND estado NOT LIKE 'ERROR%'")}
    pend = unicos[~unicos['clave'].isin(hechas)].to_dict(orient='records')
    log('direcciones unicas %s | en cache %s | pendientes %s'
        % (f'{len(unicos):,}', f'{len(unicos) - len(pend):,}', f'{len(pend):,}'))
    n = 0
    with ThreadPoolExecutor(max_workers=A['hilos']) as ex:
        for res in ex.map(geocodificar_arcgis, pend):
            con.execute('INSERT OR REPLACE INTO geocode (clave, backend, longitud, latitud, precision, '
                        'calidad, tipo_match, direccion_resuelta, estado) VALUES (?,?,?,?,?,?,?,?,?)',
                        (res[0], 'arcgis') + res[1:])
            n += 1
            if n % A['guardar_cada'] == 0:
                con.commit()
    con.commit()
    con.close()


def asignar_xy_arcgis(df, cache):
    A = G['arcgis']
    con = abrir_cache_arcgis(cache)
    c = pd.read_sql("SELECT clave, longitud, latitud, calidad, tipo_match FROM geocode "
                    "WHERE backend = 'arcgis' AND estado = 'OK'", con)
    con.close()
    c = c.rename(columns={'longitud': 'geopy_lon', 'latitud': 'geopy_lat',
                          'calidad': 'geopy_score', 'tipo_match': 'geopy_tipo'})
    df = df.merge(c, on='clave', how='left')
    df['longitud'], df['latitud'] = df['geopy_lon'], df['geopy_lat']
    df['fuente_xy'] = np.where(df['geopy_lat'].notna(), 'geopy_direccion', '')
    df['nivel_xy'] = df['geopy_tipo'].map(NIVELES_PRECISION).fillna('desconocido')
    df.loc[df['geopy_lat'].isna(), 'nivel_xy'] = 'sin_ubicacion'
    # match tipo puerta sin tipo preciso o con score < minimo se degrada a calle
    degradar = df['nivel_xy'].eq('puerta') & ~(
        df['geopy_tipo'].isin(TIPOS_MATCH_PRECISOS)
        & df['geopy_score'].fillna(0).ge(A['score_minimo_puerta']))
    df.loc[degradar, 'nivel_xy'] = 'calle'
    df['radio_km'] = df['nivel_xy'].map(A['radio_km_por_nivel'])
    df['precision_m'] = (df['radio_km'] * 1000).round(0)
    return df


def cmd_arcgis(a):
    df = limpiar(pd.read_parquet(a.entrada))
    log('filas %s' % f'{len(df):,}')
    paso_arcgis(df, a.cache)
    df = asignar_xy_arcgis(df, a.cache)
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(a.salida, index=False)
    log('escrito %s | con X,Y %.2f %%' % (a.salida, 100 * df['latitud'].notna().mean()))


# ----------------------------------------------------------------------------- Google
def cmd_google(a):
    from geopy.geocoders import GoogleV3
    Gg = G['google']
    key = os.environ.get(Gg['variable_entorno_api_key'], '').strip()
    if not key:
        sys.exit('Falta la variable de entorno %s' % Gg['variable_entorno_api_key'])
    geo = GoogleV3(api_key=key, timeout=30)

    con = sqlite3.connect(a.cache)
    con.execute('PRAGMA journal_mode=WAL')
    con.execute('CREATE TABLE IF NOT EXISTS g (clave TEXT PRIMARY KEY, lon REAL, lat REAL, '
                'ltype TEXT, estado TEXT)')
    con.commit()

    def consultar(q):
        for t in range(Gg['reintentos']):
            try:
                return geo.geocode(q), None
            except Exception as e:
                m = str(e)
                if (t < Gg['reintentos'] - 1 and any(x in m for x in ERRORES_TRANSITORIOS_GOOGLE)) \
                        or 'timed out' in m.lower():
                    time.sleep(Gg['espera_base_s'] * (2 ** t))
                    continue
                return None, m[:50]
        return None, 'retries'

    def una(r):
        q = (f"{r['direccion_limpia']}, {r['distrito_limpio']}, {r['provincia_limpio']}, "
             f"{r['departamento_limpio']}, {PAIS}")
        loc, err = consultar(q)
        if err is not None:
            return (r['clave'], None, None, None, 'error')
        if loc is None:
            return (r['clave'], None, None, None, 'none')
        raw = loc.raw or {}
        return (r['clave'], loc.longitude, loc.latitude,
                raw.get('geometry', {}).get('location_type'), 'ok')

    df = pd.read_parquet(a.cascada, columns=['clave', 'direccion_limpia', 'distrito_limpio',
                                             'provincia_limpio', 'departamento_limpio', 'estado_cascada'])
    cand = df[df['estado_cascada'] == 'candidato_google']
    hechas = {x[0] for x in con.execute('SELECT clave FROM g')}
    pend = cand[~cand['clave'].isin(hechas)].to_dict('records')
    log('candidatos %s | en cache %s | pendientes %s'
        % (f'{len(cand):,}', f'{len(hechas):,}', f'{len(pend):,}'))
    with ThreadPoolExecutor(max_workers=Gg['hilos']) as ex:
        for i in range(0, len(pend), Gg['lote']):
            for res in ex.map(una, pend[i:i + Gg['lote']]):
                con.execute('INSERT OR REPLACE INTO g VALUES (?,?,?,?,?)', res)
            con.commit()
    con.close()


# ----------------------------------------------------------------------------- fusion
def cmd_fusionar(a):
    import geopandas as gpd
    acept = G['google']['tipos_aceptados']
    df = pd.read_parquet(a.cascada)
    con = sqlite3.connect(a.cache)
    g = pd.read_sql('SELECT clave, lon, lat, ltype FROM g', con)
    con.close()
    g = g[g['lon'].notna()].copy()

    idx = df.index[df['estado_cascada'] == 'candidato_google']
    cand = df.loc[idx, ['clave', 'ubigeo_limpio', 'distrito_limpio']].merge(
        g.rename(columns={'lon': 'glon', 'lat': 'glat'}), on='clave', how='left')
    cand.index = idx
    has = cand['glon'].notna()

    # control espacial: el punto debe caer en el distrito declarado (por codigo o por nombre)
    pts = gpd.GeoDataFrame(cand[has].copy(), crs='EPSG:4326',
                           geometry=gpd.points_from_xy(cand.loc[has, 'glon'], cand.loc[has, 'glat']))
    dist = gpd.read_file(a.distritos)[['IDDIST', 'NOMBDIST', 'geometry']].to_crs('EPSG:4326')
    dist['ndist'] = dist['NOMBDIST'].map(norm)
    j = gpd.sjoin(pts, dist[['IDDIST', 'ndist', 'geometry']], how='left', predicate='within')
    j = j[~j.index.duplicated(keep='first')]
    okd = ((j['IDDIST'].astype(str) == j['ubigeo_limpio'].astype(str))
           | (j['ndist'] == j['distrito_limpio'].map(norm)))
    cand['ok_dist'] = False
    cand.loc[okd.index, 'ok_dist'] = okd.values

    is_none = ~has
    is_out = has & ~cand['ok_dist']
    is_resc = has & cand['ok_dist'] & cand['ltype'].isin(list(acept))
    is_noimp = has & cand['ok_dist'] & ~cand['ltype'].isin(list(acept))   # APPROXIMATE: centroide

    df.loc[idx[is_none.values], 'estado_cascada'] = 'google_none'
    df.loc[idx[is_out.values], 'estado_cascada'] = 'google_fuera_distrito'
    df.loc[idx[is_noimp.values], 'estado_cascada'] = 'google_sin_mejora'
    ri = idx[is_resc.values]
    df.loc[ri, 'estado_cascada'] = 'google_rescatado'
    df.loc[ri, 'fuente_xy_final'] = 'google'
    df.loc[ri, 'lon_final'] = cand.loc[is_resc, 'glon'].values
    df.loc[ri, 'lat_final'] = cand.loc[is_resc, 'glat'].values
    df.loc[ri, 'nivel_final'] = cand.loc[is_resc, 'ltype'].map(lambda t: acept[t][0]).values
    df.loc[ri, 'radio_final'] = cand.loc[is_resc, 'ltype'].map(lambda t: acept[t][1]).values

    df.to_parquet(a.salida, index=False)
    log('escrito %s' % a.salida)
    print(df['estado_cascada'].value_counts().to_string())


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('arcgis'); s.add_argument('--entrada', required=True)
    s.add_argument('--salida', required=True); s.add_argument('--cache', required=True)
    s = sp.add_parser('google'); s.add_argument('--cascada', required=True)
    s.add_argument('--cache', required=True)
    s = sp.add_parser('fusionar'); s.add_argument('--cascada', required=True)
    s.add_argument('--cache', required=True); s.add_argument('--distritos', required=True)
    s.add_argument('--salida', required=True)
    a = ap.parse_args()
    {'arcgis': cmd_arcgis, 'google': cmd_google, 'fusionar': cmd_fusionar}[a.cmd](a)
