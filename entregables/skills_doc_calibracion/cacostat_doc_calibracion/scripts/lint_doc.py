#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P8 - Controles mecanicos del documento metodologico.

Cada control sale de una observacion real de validacion. El control no opina: compara el texto
contra el expediente y contra si mismo, y falla. Catalogo y procedencia de cada regla:
references/reglas_antiobs.md

    python -I lint_doc.py --doc <html|txt> --trabajo <dir> [--estricto]

Severidades
    FALLA   no sale a Validacion
    AVISO   revisar y decidir; puede ser legitimo
    OK      control pasado

Salida: lint.txt en <trabajo> y codigo 1 si hay FALLA (siempre con --estricto, tambien con AVISO).
"""
import argparse
import csv
import io
import json
import os
import re
import sys
import unicodedata

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ESQUEMAS_GOBERNADOS = ("e_perm_aws",)
# catalogos del motor: no son fuentes de dato y no van al inventario de fuentes
ESQUEMAS_SISTEMA = ("information_schema", "sys", "pg_catalog")

MAGNITUDES_METRICA = ("gini", "auc", "ks", "psi", "roc", "brier", "error de calibracion",
                      "tasa de acierto", "log-loss", "hosmer")

MARCA_FORMULA = ("se define", "se calcula", "formula", "formulada", r"\\frac", "2 * auc", "2*auc",
                 "2 · auc", "2·auc", "2 x auc", "2 × auc", "2 auc", "cociente", "razon entre",
                 "media de las", "suma de", "area bajo", "es igual a")

VAGOS = r"\b(dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)\s+(etiquetas?|filtros?|variables?|reglas?|marcas?|tablas?|productos?|carteras?|celdas?|entidades?|episodios?|fuentes?|criterios?|capas?|segmentos?|nodos?)\b"

ELECCION = r"(se (elig|opt|descart|fij|prefir|adopt|resolv)\w*|en (lugar|vez) de|frente a (?:la |el |los |las )?alternativ|se descarta|se prefiere)"


def sin_tildes(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def texto_de(path):
    crudo = io.open(path, encoding="utf-8", errors="replace").read()
    if path.lower().endswith((".html", ".htm")):
        crudo = re.sub(r"(?is)<(script|style).*?</\1>", " ", crudo)
        crudo = re.sub(r"(?s)<[^>]+>", " ", crudo)
        for a, b in (("&nbsp;", " "), ("&amp;", "&"), ("&mdash;", "—"), ("&ndash;", "–"),
                     ("&aacute;", "á"), ("&eacute;", "é"), ("&iacute;", "í"), ("&oacute;", "ó"),
                     ("&uacute;", "ú"), ("&ntilde;", "ñ"), ("&Aacute;", "Á"), ("&Eacute;", "É"),
                     ("&Iacute;", "Í"), ("&Oacute;", "Ó"), ("&Uacute;", "Ú"), ("&Ntilde;", "Ñ"),
                     ("&deg;", "°"), ("&middot;", "·"), ("&laquo;", "«"), ("&raquo;", "»"),
                     ("&minus;", "−"), ("&quot;", '"')):
            crudo = crudo.replace(a, b)
        crudo = re.sub(r"&#?\w+;", " ", crudo)
    return crudo


def lineas_de(t):
    return t.split("\n")


def contexto(t, pos, ancho=90):
    i, j = max(0, pos - ancho // 2), min(len(t), pos + ancho // 2)
    return re.sub(r"\s+", " ", t[i:j]).strip()


def nlinea(t, pos):
    return t.count("\n", 0, pos) + 1


class Reporte(object):
    def __init__(self):
        self.filas = []

    def add(self, sev, regla, control, detalle):
        self.filas.append((sev, regla, control, detalle))

    def falla(self, *a):
        self.add("FALLA", *a)

    def aviso(self, *a):
        self.add("AVISO", *a)

    def ok(self, *a):
        self.add("OK", *a)


# --------------------------------------------------------------------------- controles

def c_criterios_manual(t, trabajo, r):
    """R-01 — el documento responde los criterios del Manual y los nombra por su identificador."""
    citados = sorted(set(re.findall(r"\bC-(?:0[1-9]|1[0-6])\b", t)))
    if not citados:
        r.falla("R-01", "criterios del Manual citados",
                "0 apariciones de C-01..C-16 en el documento. Esa sola ausencia genero 7 de las 9 "
                "observaciones del caso de referencia.")
    else:
        r.ok("R-01", "criterios del Manual citados", "%d de 16 citados: %s" % (len(citados), ", ".join(citados)))

    ficha = os.path.join(trabajo, "ficha_tecnica.yaml")
    if not os.path.exists(ficha):
        r.falla("R-01", "Ficha Tecnica", "no existe ficha_tecnica.yaml en el trabajo")
        return
    y = io.open(ficha, encoding="utf-8").read()
    bloques = re.split(r"\n  - id: ", y)[1:]
    vacios, sin_div = [], []
    for b in bloques:
        ident = b.split("\n")[0].strip()
        val = re.search(r"\n    valor:\s*(.*)", b)
        if not val or val.group(1).strip() in ("null", "", "~"):
            vacios.append(ident)
        dv = re.search(r"\n    diverge:\s*(.*)", b)
        if dv and dv.group(1).strip() == "si":
            mot = re.search(r"\n    motivo:\s*(.*)", b)
            efe = re.search(r"\n    efecto_pd:\s*(.*)", b)
            if (not mot or mot.group(1).strip() in ("null", "")) or (not efe or efe.group(1).strip() in ("null", "")):
                sin_div.append(ident)
    if vacios:
        r.falla("R-01", "Ficha Tecnica completa", "sin valor adoptado: " + ", ".join(vacios))
    else:
        r.ok("R-01", "Ficha Tecnica completa", "%d filas con valor" % len(bloques))
    if sin_div:
        r.falla("R-01", "divergencias sustentadas", "diverge=si sin motivo o sin efecto_pd: " + ", ".join(sin_div))

    no_citados = [b.split("\n")[0].strip() for b in bloques
                  if re.match(r"C-\d\d$", b.split("\n")[0].strip())
                  and b.split("\n")[0].strip() not in citados]
    if no_citados:
        r.aviso("R-01", "criterio resuelto pero no citado",
                "estan en la ficha y el documento nunca los nombra: " + ", ".join(no_citados))


def c_artefactos(t, trabajo, r):
    """R-02 — toda afirmacion anclada a su artefacto; y el artefacto existe."""
    nombrados = set(re.findall(r"[\w\-/\\.]+\.(?:py|sql|json|csv|parquet|yaml|ipynb)\b", t))
    if not nombrados:
        r.falla("R-02", "artefactos nombrados",
                "el documento no nombra ni un archivo del expediente: ninguna afirmacion esta "
                "anclada al codigo que la implementa")
        return
    r.ok("R-02", "artefactos nombrados", "%d archivos citados" % len(nombrados))

    inv = os.path.join(trabajo, "inventario.csv")
    if not os.path.exists(inv):
        r.aviso("R-02", "artefactos existen", "no hay inventario.csv, no se puede comprobar")
        return
    reales = set()
    with io.open(inv, encoding="utf-8") as f:
        for fila in csv.DictReader(f, delimiter=";"):
            reales.add(fila["ruta"])
            reales.add(os.path.basename(fila["ruta"]))
    fantasmas = sorted(n for n in nombrados if n not in reales and os.path.basename(n) not in reales)
    if fantasmas:
        r.falla("R-02", "artefactos existen",
                "nombrados en el documento y ausentes del expediente: " + ", ".join(fantasmas[:12]))
    else:
        r.ok("R-02", "artefactos existen", "todos los nombrados estan en el inventario")


def c_publica_sin_respaldo(t, r):
    """R-02.2 — si el documento dice que algo se publica, dice donde."""
    malos = []
    for m in re.finditer(r"se (publica|expone|entrega|escribe|deja) ", t, re.I):
        v = t[max(0, m.start() - 200):m.start() + 400]
        if not re.search(r"\.(py|sql|json|csv|parquet)\b", v):
            malos.append("L%d: %s" % (nlinea(t, m.start()), contexto(t, m.start())))
    if malos:
        r.aviso("R-02.2", "publicacion sin artefacto",
                "%d afirmaciones de publicacion sin un archivo cerca:\n      " % len(malos)
                + "\n      ".join(malos[:8]))
    else:
        r.ok("R-02.2", "publicacion sin artefacto", "todas respaldadas")


def c_cifra_sin_mes(t, r):
    """R-02.1 — toda cifra que cambia con el mes se publica con su mes."""
    MES = r"(20\d{4}|\b(ene|feb|mar|abr|may|jun|jul|ago|set|sep|oct|nov|dic)\w*[\.\- ]*(de )?20\d\d)"
    malos = []
    for m in re.finditer(r"\b(vigente|del mes|de este mes|al cierre)\b", t, re.I):
        v = t[max(0, m.start() - 260):m.start() + 260]
        if re.search(r"\d+[.,]\d+|\d+\s?%", v) and not re.search(MES, v, re.I):
            malos.append("L%d: %s" % (nlinea(t, m.start()), contexto(t, m.start())))
    if malos:
        r.aviso("R-02.1", "cifra vigente sin mes",
                "%d cifras presentadas como vigentes sin el mes al que pertenecen:\n      " % len(malos)
                + "\n      ".join(malos[:8]))
    else:
        r.ok("R-02.1", "cifra vigente sin mes", "ninguna")


def c_decision_fuera_de_caja(t, r):
    """R-01 — lo que pudo elegirse distinto va en caja DECISION D-XX, no en una de definicion."""
    cajas = [(m.start(), m.end()) for m in re.finditer(r"DECISI[OÓ]N\s+D-\d\d", t, re.I)]
    fuera = []
    for m in re.finditer(ELECCION, t, re.I):
        p = m.start()
        # dentro de caja: entre el titulo de una D-XX y 2500 caracteres despues
        if any(a <= p <= a + 2500 for a, _ in cajas):
            continue
        if re.match(r"en (lugar|vez) de", m.group(0), re.I) and \
           re.search(r"[\d%]\s*$", t[max(0, p - 12):p]) and re.search(r"^\s*[\d-]", t[m.end():m.end() + 12]):
            continue
        fuera.append("L%d: %s" % (nlinea(t, p), contexto(t, p)))
    if fuera:
        r.aviso("R-01", "eleccion fuera de caja D-XX",
                "%d pasajes con lenguaje de eleccion fuera de una caja DECISION. En el caso de "
                "referencia, las tres decisiones observadas por «sin sustento» fueron exactamente "
                "las tres que no estaban en caja:\n      " % len(fuera) + "\n      ".join(fuera[:10]))
    else:
        r.ok("R-01", "eleccion fuera de caja D-XX", "ninguna")


def c_vagos(t, r):
    """R-03.2 — nunca «dos etiquetas» sin nombrarlas."""
    malos = ["L%d: %s" % (nlinea(t, m.start()), contexto(t, m.start()))
             for m in re.finditer(VAGOS, t, re.I)]
    if malos:
        r.aviso("R-03.2", "cantidad sin nombres",
                "%d referencias contadas sin nombrar sus elementos:\n      " % len(malos)
                + "\n      ".join(malos[:10]))
    else:
        r.ok("R-03.2", "cantidad sin nombres", "ninguna")


def c_metricas_sin_formula(t, r):
    """R-05 — toda metrica publicada lleva su formula escrita en el documento."""
    plano = sin_tildes(t).lower()
    faltan = []
    for met in MAGNITUDES_METRICA:
        pos = [m.start() for m in re.finditer(re.escape(sin_tildes(met)), plano)]
        if not pos:
            continue
        if not any(any(mk.lower() in plano[max(0, p - 300):p + 300] for mk in MARCA_FORMULA) for p in pos):
            faltan.append("%s (%d menciones, ninguna con su definicion cerca)" % (met, len(pos)))
    if faltan:
        r.falla("R-05", "metrica sin formula", "; ".join(faltan))
    else:
        r.ok("R-05", "metrica sin formula", "las publicadas llevan su definicion")


def c_registros(t, r):
    """Integridad del registro: toda D-XX y L-XX declarada se referencia, y viceversa."""
    for pref, nombre in (("D", "decisiones"), ("L", "limitaciones")):
        decl = set(re.findall(r"(?:DECISI[OÓ]N|LIMITACI[OÓ]N)\s+(%s-\d\d)" % pref, t, re.I))
        if pref == "D":
            decl |= set(re.findall(r"(D-\d\d)\s*[·\u2022]", t))
            decl |= set(re.findall(r"^\s*(D-\d\d)\s*$", t, re.M))
        if pref == "L":
            # declarada: "L-07 · texto" en prosa, o sola en su celda del cuadro de limitaciones
            decl |= set(re.findall(r"(L-\d\d)\s*[·\u2022]", t))
            decl |= set(re.findall(r"^\s*(L-\d\d)\s*$", t, re.M))
        usad = set(re.findall(r"\(%s-\d\d\)|\b%s-\d\d\b" % (pref, pref), t))
        usad = set(re.findall(r"\b(%s-\d\d)\b" % pref, t))
        if not decl:
            r.aviso("estructura", "registro de %s" % nombre, "no se detecto ninguna declarada")
            continue
        huerfanas = sorted(usad - decl)
        solo_decl = sorted(d for d in decl if len(re.findall(r"\b%s\b" % d, t)) < 2)
        if huerfanas:
            r.falla("estructura", "registro de %s" % nombre,
                    "referenciadas y nunca declaradas: " + ", ".join(huerfanas))
        if solo_decl:
            r.aviso("estructura", "registro de %s" % nombre,
                    "declaradas y nunca referenciadas desde el cuerpo: " + ", ".join(solo_decl))
        if not huerfanas and not solo_decl:
            r.ok("estructura", "registro de %s" % nombre, "%d, todas declaradas y referenciadas" % len(decl))


def c_numeracion(t, r):
    """Cuadros y figuras: sin huecos y sin referencias a los que no existen."""
    for etiqueta in ("Cuadro", "Figura"):
        leyendas = sorted({int(n) for n in re.findall(r"%s\s+(\d+)\s*\." % etiqueta, t)})
        refs = sorted({int(n) for n in re.findall(r"%s\s+(\d+)" % etiqueta, t)})
        if not leyendas:
            continue
        huecos = [n for n in range(1, max(leyendas) + 1) if n not in leyendas]
        rotas = [n for n in refs if n not in leyendas]
        if huecos:
            r.falla("estructura", "numeracion de %ss" % etiqueta.lower(),
                    "faltan: " + ", ".join(str(n) for n in huecos))
        if rotas:
            r.falla("estructura", "referencia a %s inexistente" % etiqueta.lower(),
                    ", ".join("%s %d" % (etiqueta, n) for n in rotas))
        if not huecos and not rotas:
            r.ok("estructura", "numeracion de %ss" % etiqueta.lower(), "1..%d sin huecos" % max(leyendas))


def c_parametros_coherentes(t, trabajo, r):
    """PM-01 — la misma magnitud no puede aparecer con dos valores distintos."""
    cad = os.path.join(trabajo, "cadena.json")
    if not os.path.exists(cad):
        r.aviso("PM-01", "parametros coherentes", "no hay cadena.json, no se puede comprobar")
        return
    try:
        d = json.load(io.open(cad, encoding="utf-8"))
    except ValueError:
        r.aviso("PM-01", "parametros coherentes", "cadena.json no parsea")
        return
    params = d.get("parametros", d if isinstance(d, dict) else {})
    choques = []
    for nombre, info in params.items():
        etiq = info.get("etiqueta", nombre) if isinstance(info, dict) else nombre
        vistos = set()
        for m in re.finditer(re.escape(etiq), t, re.I):
            v = t[m.end():m.end() + 160]
            n = re.search(r"(-?\d+[.,]\d+)", v)
            if n:
                vistos.add(n.group(1).replace(",", "."))
        if len(vistos) > 1:
            choques.append("%s: %s" % (etiq, ", ".join(sorted(vistos))))
    if choques:
        r.aviso("PM-01", "parametros coherentes",
                "la misma magnitud con mas de un valor:\n      " + "\n      ".join(choques[:10]))
    else:
        r.ok("PM-01", "parametros coherentes", "sin choques detectados")


def c_gobernanza(t, trabajo, r):
    """DQ — toda tabla fuera del esquema gobernado aparece en el documento con su rol."""
    inv = os.path.join(trabajo, "inventario.csv")
    raiz = None
    perfil = os.path.join(trabajo, "perfil.json")
    if os.path.exists(perfil):
        try:
            raiz = json.load(io.open(perfil, encoding="utf-8")).get("raiz")
        except ValueError:
            pass
    if not (os.path.exists(inv) and raiz):
        r.aviso("DQ", "gobernanza de tablas", "falta inventario.csv o perfil.json")
        return
    tablas = set()
    with io.open(inv, encoding="utf-8") as f:
        for fila in csv.DictReader(f, delimiter=";"):
            if fila["rol"] != "script_sql":
                continue
            p = os.path.join(raiz, fila["ruta"])
            if os.name == "nt":
                p = "\\\\?\\" + os.path.abspath(p)
            try:
                s = io.open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for m in re.finditer(r"\b(?:from|join)\s+([a-z0-9_]+)\.([a-z0-9_]+)", s, re.I):
                tablas.add((m.group(1).lower(), m.group(2).lower()))
    fuera = sorted({"%s.%s" % (e, tb) for e, tb in tablas
                    if e not in ESQUEMAS_GOBERNADOS and e not in ESQUEMAS_SISTEMA})
    if not fuera:
        r.ok("DQ", "gobernanza de tablas", "todas las lecturas en esquema gobernado")
        return
    plano = t.lower()
    mudas = [x for x in fuera if x.split(".")[1] not in plano]
    if mudas:
        r.falla("DQ", "gobernanza de tablas",
                "%d tablas fuera de %s que el documento no declara: %s"
                % (len(mudas), "/".join(ESQUEMAS_GOBERNADOS), ", ".join(mudas[:10])))
    else:
        r.ok("DQ", "gobernanza de tablas",
             "%d tablas fuera del esquema gobernado, todas declaradas en el documento" % len(fuera))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", required=True)
    ap.add_argument("--trabajo", required=True)
    ap.add_argument("--estricto", action="store_true")
    a = ap.parse_args()

    t = texto_de(a.doc)
    r = Reporte()

    c_criterios_manual(t, a.trabajo, r)
    c_artefactos(t, a.trabajo, r)
    c_publica_sin_respaldo(t, r)
    c_cifra_sin_mes(t, r)
    c_decision_fuera_de_caja(t, r)
    c_vagos(t, r)
    c_metricas_sin_formula(t, r)
    c_registros(t, r)
    c_numeracion(t, r)
    c_parametros_coherentes(t, a.trabajo, r)
    c_gobernanza(t, a.trabajo, r)

    orden = {"FALLA": 0, "AVISO": 1, "OK": 2}
    r.filas.sort(key=lambda f: (orden[f[0]], f[1]))
    salida = ["CONTROLES DEL DOCUMENTO METODOLOGICO", "documento: %s" % a.doc, ""]
    for sev, regla, control, det in r.filas:
        salida.append("[%-5s] %-8s %s" % (sev, regla, control))
        salida.append("        %s" % det)
    nf = sum(1 for f in r.filas if f[0] == "FALLA")
    na = sum(1 for f in r.filas if f[0] == "AVISO")
    salida += ["", "%d FALLA, %d AVISO, %d OK" % (nf, na, sum(1 for f in r.filas if f[0] == "OK"))]
    txt = "\n".join(salida)
    io.open(os.path.join(a.trabajo, "lint.txt"), "w", encoding="utf-8").write(txt)
    print(txt)
    sys.exit(1 if (nf or (a.estricto and na)) else 0)


if __name__ == "__main__":
    main()
