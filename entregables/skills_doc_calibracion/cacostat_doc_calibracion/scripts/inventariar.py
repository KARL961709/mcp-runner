#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P1 - Inventario del expediente.

Recibe el .zip (o la carpeta) de la calibracion y deja tres salidas en <trabajo>/:

    inventario.csv   una fila por archivo: ruta, rol, bytes, sha256, lineas
    perfil.json      que piezas metodologicas trae, con la senal que lo delata
    hallazgos.md     lo que falta, lo ambiguo y lo que hay que preguntar

No interpreta metodologia: clasifica, mide y detecta. Las senales de perfil se leen de
assets/senales_perfil.yaml, no estan en el codigo.

    python -I inventariar.py <zip|carpeta> --trabajo <dir> [--senales <yaml>]
"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

AQUI = os.path.dirname(os.path.abspath(__file__))
SENALES_POR_DEFECTO = os.path.join(AQUI, "..", "assets", "senales_perfil.yaml")

# --- clasificacion por rol -------------------------------------------------
# El orden importa: gana la primera regla que case.
ROLES = [
    ("ruido", r"(^|/)(__pycache__|\.git|\.ipynb_checkpoints)/|\.(pyc|pyo|log|tmp|bak)$|(^|/)(\.DS_Store|Thumbs\.db)$"),
    ("gobierno", r"(?i)(matriz[_ ]de[_ ]fuentes|diccionario[_ ]de[_ ]datos|ficha[_ ]tecnica)"),
    ("evidencia", r"(?i)(^|/)(ev_|fig_)[^/]*\.(py|json)$"),
    ("modelo", r"(?i)\.(pkl|sav|cbm|joblib|txt\.model|h5|onnx)$"),
    ("script_sql", r"(?i)\.sql$"),
    ("notebook", r"(?i)\.ipynb$"),
    ("pipeline", r"(?i)\.(py|r)$"),
    ("metadata", r"(?i)\.(json|ya?ml|toml|cfg|ini)$"),
    ("fuente", r"(?i)\.(parquet|csv|tsv|xlsx|xls|feather|dta|sas7bdat)$"),
    ("documento", r"(?i)\.(pdf|docx?|md|html?|pptx?)$"),
    ("otro", r".*"),
]

TEXTO = (".py", ".sql", ".json", ".yaml", ".yml", ".md", ".txt", ".r", ".ipynb", ".csv", ".html", ".cfg", ".ini", ".toml")


def rol_de(ruta):
    for nombre, patron in ROLES:
        if re.search(patron, ruta):
            return nombre
    return "otro"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for trozo in iter(lambda: f.read(1 << 20), b""):
            h.update(trozo)
    return h.hexdigest()


def largo(path):
    """Prefijo de ruta larga de Windows: sin el, >260 caracteres falla y el zip del banco
    los pasa con facilidad (carpetas con el nombre del modelo y adjuntos .msg)."""
    if os.name != "nt":
        return path
    p = os.path.abspath(path)
    return p if p.startswith("\\\\?\\") else "\\\\?\\" + p


def nombre_zip(m):
    """Los zips de Windows sin la marca UTF-8 traen el nombre en cp437 y zipfile lo decodifica
    mal: 'Validación' llega como 'Validaci\\xf3n'. Se repara volviendo a los bytes."""
    if m.flag_bits & 0x800:
        return m.filename
    try:
        return m.filename.encode("cp437").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        try:
            return m.filename.encode("cp437").decode("cp1252")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return m.filename


def extraer(origen, destino):
    """Descomprime en una carpeta propia y vacia. Rechaza rutas que se salen del destino."""
    if os.path.isdir(origen):
        return origen
    if not zipfile.is_zipfile(origen):
        raise SystemExit("ERROR: %s no es un .zip ni una carpeta" % origen)
    crudo = os.path.join(destino, "expediente")
    if os.path.exists(crudo) and os.listdir(crudo):
        raise SystemExit("ERROR: %s ya tiene contenido; borralo o elige otro --trabajo" % crudo)
    os.makedirs(crudo, exist_ok=True)
    base = os.path.abspath(crudo)
    with zipfile.ZipFile(origen) as z:
        for m in z.infolist():
            rel = nombre_zip(m).replace("\\", "/")
            fin = os.path.abspath(os.path.join(crudo, *[p for p in rel.split("/") if p not in ("", ".", "..")]))
            if not fin.startswith(base + os.sep) and fin != base:
                raise SystemExit("ERROR: el zip trae una ruta fuera de destino: %s" % rel)
            if m.is_dir():
                os.makedirs(largo(fin), exist_ok=True)
                continue
            os.makedirs(largo(os.path.dirname(fin)), exist_ok=True)
            with z.open(m) as src, open(largo(fin), "wb") as dst:
                while True:
                    trozo = src.read(1 << 20)
                    if not trozo:
                        break
                    dst.write(trozo)
    return crudo


def leer(path, limite=400000):
    try:
        with io.open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limite)
    except OSError:
        return ""


def cargar_senales(ruta):
    """YAML plano a mano: no se depende de pyyaml.

    Formato por bloque:
        - pieza: capa_dirty
          pregunta: "La calibracion parte el universo en mas de una capa?"
          sección: "8"
          patron: "flg_clean|capa dirty|dirty"
          ambito: pipeline,script_sql
    """
    piezas, actual = [], None
    for linea in io.open(ruta, encoding="utf-8"):
        s = linea.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("- "):
            if actual:
                piezas.append(actual)
            actual, s = {}, s[2:].strip()
        if ":" in s and actual is not None:
            k, v = s.split(":", 1)
            actual[k.strip()] = v.strip().strip('"').strip("'")
    if actual:
        piezas.append(actual)
    return piezas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("origen")
    ap.add_argument("--trabajo", required=True)
    ap.add_argument("--senales", default=SENALES_POR_DEFECTO)
    a = ap.parse_args()

    os.makedirs(a.trabajo, exist_ok=True)
    raiz = extraer(a.origen, a.trabajo)

    filas, textos = [], {}
    for dirpath, _, nombres in os.walk(largo(raiz)):
        for n in nombres:
            full = os.path.join(dirpath, n)
            rel = os.path.relpath(full, largo(raiz)).replace("\\", "/")
            rol = rol_de(rel)
            try:
                bytes_ = os.path.getsize(full)
            except OSError:
                continue
            lineas = ""
            if rel.lower().endswith(TEXTO) and bytes_ < 8_000_000:
                t = leer(full)
                textos[rel] = t
                lineas = t.count("\n") + 1
            filas.append({"ruta": rel, "rol": rol, "bytes": bytes_,
                          "lineas": lineas, "sha256": sha256(full)})

    filas.sort(key=lambda f: (f["rol"], f["ruta"]))
    with io.open(os.path.join(a.trabajo, "inventario.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["ruta", "rol", "bytes", "lineas", "sha256"], delimiter=";")
        w.writeheader()
        w.writerows(filas)

    # --- perfil -----------------------------------------------------------
    por_rol = {}
    for f in filas:
        por_rol.setdefault(f["rol"], []).append(f["ruta"])

    piezas = cargar_senales(a.senales) if os.path.exists(a.senales) else []
    perfil = {"raiz": raiz, "archivos": len(filas),
              "por_rol": {k: len(v) for k, v in sorted(por_rol.items())},
              "piezas": [], "metadata_modelo": {}}

    malas = []
    for p in piezas:
        patron = p.get("patron", "")
        try:
            re.compile(patron)
        except re.error as e:
            # un patron roto no puede tumbar el inventario: se reporta y se sigue
            malas.append("%s: %s" % (p.get("pieza", "?"), e))
            perfil["piezas"].append({"pieza": p.get("pieza", "?"), "presente": "error",
                                     "pregunta": p.get("pregunta", ""), "seccion": p.get("seccion", ""),
                                     "evidencia": ["patron invalido: %s" % e], "n_golpes": 0})
            continue
        ambito = [x.strip() for x in p.get("ambito", "").split(",") if x.strip()]
        golpes = []
        # la ruta cuenta como senal: los artefactos de gobierno son .xlsx y no se leen como texto
        for f in filas:
            rel = f["ruta"]
            if ambito and f["rol"] not in ambito:
                continue
            if re.search(patron, rel, re.I):
                golpes.append("%s (nombre)" % rel)
        for rel, t in textos.items():
            if ambito and rol_de(rel) not in ambito:
                continue
            for m in re.finditer(patron, t, re.I):
                golpes.append("%s:%d" % (rel, t.count("\n", 0, m.start()) + 1))
                break
        perfil["piezas"].append({
            "pieza": p.get("pieza", "?"),
            "presente": "si" if golpes else "no",
            "pregunta": p.get("pregunta", ""),
            "seccion": p.get("seccion", ""),
            "evidencia": golpes[:6],
            "n_golpes": len(golpes),
        })

    # metadata del modelo, si el zip la trae (artefactos MLOps)
    for rel, t in textos.items():
        if re.search(r"info[_-]?model.*\.json$|(^|/)info\.json$", rel, re.I):
            try:
                d = json.loads(t)
            except ValueError:
                continue
            if isinstance(d, dict):
                perfil["metadata_modelo"][rel] = {k: d[k] for k in (
                    "name_model", "name_branch", "version_model", "owner", "steward",
                    "name_ds", "email_ds", "team", "tier", "type_execution",
                    "table_score", "columns_output", "columns_cruce", "upper_bounds",
                    "cant_sub_models") if k in d}

    with io.open(os.path.join(a.trabajo, "perfil.json"), "w", encoding="utf-8") as f:
        json.dump(perfil, f, ensure_ascii=False, indent=1)

    # --- hallazgos --------------------------------------------------------
    h = ["# Hallazgos del inventario", "",
         "%d archivos en %d roles." % (len(filas), len(por_rol)), ""]

    faltan = [r for r in ("script_sql", "pipeline", "fuente") if r not in por_rol]
    if faltan:
        h += ["## Roles ausentes", ""] + ["- **%s**: el expediente no trae ninguno." % r for r in faltan] + [""]

    if "gobierno" not in por_rol:
        h += ["## Artefactos de gobierno", "",
              "No hay Matriz de Fuentes ni Diccionario de Datos en el expediente. El modelo los tiene",
              "(los produce su entrega a MLOps): pedirlos evita la observacion de gobernanza de tablas",
              "y da la columna de rezago por fuente.", ""]

    if malas:
        h += ["## Senales con patron invalido", "",
              "Estas piezas no se pudieron evaluar; hay que arreglar su patron en senales_perfil.yaml:"] + \
             ["- %s" % m for m in malas] + [""]

    sin_perfil = [p["pieza"] for p in perfil["piezas"] if p["presente"] == "no"]
    if sin_perfil:
        h += ["## Piezas no detectadas", "",
              "No se encontro senal de: " + ", ".join(sin_perfil) + ".",
              "Confirmar con el calibrador si de verdad no existen: si existen y no se ven,",
              "falta el archivo que las implementa.", ""]

    dudosas = [p for p in perfil["piezas"] if p["presente"] == "si" and p["n_golpes"] == 1]
    if dudosas:
        h += ["## Senal debil", "",
              "Detectadas por un solo golpe, conviene confirmarlas a mano:"] + \
             ["- %s (%s)" % (p["pieza"], ", ".join(p["evidencia"])) for p in dudosas] + [""]

    if not perfil["metadata_modelo"]:
        h += ["## Metadata del modelo", "",
              "No hay info_model.json. Sin el hay que preguntar: nombre del modelo, rama, version,",
              "dueno, steward, tier, periodicidad, tabla de score, llaves de cruce y cortes.", ""]

    io.open(os.path.join(a.trabajo, "hallazgos.md"), "w", encoding="utf-8").write("\n".join(h))

    print("inventario.csv  %d archivos" % len(filas))
    print("roles           " + ", ".join("%s=%d" % kv for kv in sorted(perfil["por_rol"].items())))
    print("piezas si       " + ", ".join(p["pieza"] for p in perfil["piezas"] if p["presente"] == "si"))
    print("piezas no       " + ", ".join(sin_perfil))
    print("trabajo         %s" % a.trabajo)


if __name__ == "__main__":
    main()
