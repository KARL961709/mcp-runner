#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""P9 - Depuracion del codigo que viaja en la entrega.

Quita el ruido de comentario y NADA MAS. Depurar no es reescribir: si lo depurado hace algo
distinto del original, no se entrega.

La comprobacion no depende de correr el pipeline, que necesitaria la data. Se comprueba
EQUIVALENCIA ESTATICA, que es mas fuerte que una corrida porque no depende del caso de prueba:

    .py   el arbol sintactico (AST) del depurado es identico al del original. Los comentarios no
          estan en el AST, asi que quitarlos no lo mueve; cualquier otro cambio si.
    .sql  el statement sin comentarios y con los espacios normalizados es identico. Lo unico que
          puede cambiar es el comentario.

Si el calibrador ademas puede correr las dos versiones sobre la misma data, el sha256 de las dos
salidas se compara aparte: eso es `--salidas orig.csv depurado.csv`.

    python -I depurar.py --origen <dir> --salida <dir> [--aplicar]

Sin --aplicar solo informa: no escribe nada. Que se conserva y que se quita lo confirma el
calibrador (regla cero): este script propone y verifica, no decide.
"""
import argparse
import ast
import difflib
import hashlib
import io
import os
import re
import sys
import tokenize

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Cabecera de seccion que SI se conserva en SQL: "-- === 3. UNIVERSO ==="
CABECERA_SQL = re.compile(r"^\s*--\s*=+\s*\d+[.)]?\s+.+?=*\s*$")
# Lo que nunca debe viajar en la entrega.
# Los marcadores en ingles van en MAYUSCULA y son exactos; en minuscula "todo" es una palabra
# corriente del castellano y marcarla entrena al calibrador a ignorar el aviso.
# Los castellanos solo cuentan cuando introducen una nota: "Ojo:", "Revisar (", "pendiente:".
RUIDO_EN = re.compile(r"\b(TODO|FIXME|HACK|XXX|WIP)\b")
RUIDO_ES = re.compile(r"\b(ojo|revisar|pendiente|duda|provisional|borrar|por confirmar)\s*[:(\u2014-]", re.I)


def ruido(linea):
    return bool(RUIDO_EN.search(linea) or RUIDO_ES.search(linea))


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def largo(p):
    if os.name != "nt":
        return p
    p = os.path.abspath(p)
    return p if p.startswith("\\\\?\\") else "\\\\?\\" + p


# --------------------------------------------------------------------- SQL

def sql_sin_comentarios(s):
    """Quita -- y /* */ respetando literales entre comillas, y normaliza espacios."""
    fuera, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c == "'":
            j = i + 1
            while j < n:
                if s[j] == "'" and (j + 1 >= n or s[j + 1] != "'"):
                    break
                j += 2 if (s[j] == "'" and j + 1 < n and s[j + 1] == "'") else 1
            fuera.append(s[i:j + 1])
            i = j + 1
        elif c == '"':
            j = s.find('"', i + 1)
            j = n - 1 if j < 0 else j
            fuera.append(s[i:j + 1])
            i = j + 1
        elif s.startswith("--", i):
            j = s.find("\n", i)
            i = n if j < 0 else j
        elif s.startswith("/*", i):
            j = s.find("*/", i + 2)
            i = n if j < 0 else j + 2
        else:
            fuera.append(c)
            i += 1
    return re.sub(r"\s+", " ", "".join(fuera)).strip()


def depurar_sql(s):
    salida = []
    for linea in s.splitlines():
        if CABECERA_SQL.match(linea):
            salida.append(linea.rstrip())
            continue
        # comentario de linea completa: fuera
        if linea.lstrip().startswith("--"):
            continue
        # comentario al final de una linea con codigo: fuera, cuidando los literales
        corte, dentro, j = None, None, 0
        while j < len(linea):
            ch = linea[j]
            if dentro:
                if ch == dentro:
                    dentro = None
            elif ch in "'\"":
                dentro = ch
            elif linea.startswith("--", j):
                corte = j
                break
            j += 1
        salida.append((linea[:corte] if corte is not None else linea).rstrip())
    # bloques /* */ completos
    txt = re.sub(r"/\*.*?\*/", "", "\n".join(salida), flags=re.S)
    # como mucho una linea en blanco seguida
    return re.sub(r"\n{3,}", "\n\n", txt).strip() + "\n"


# ------------------------------------------------------------------ Python

def depurar_py(s):
    """Quita comentarios con tokenize (seguro ante # dentro de cadenas). Conserva docstrings."""
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(s).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return None
    limpios = [t for t in toks if t.type != tokenize.COMMENT]
    try:
        txt = tokenize.untokenize(limpios)
    except (ValueError, IndexError):
        return None
    txt = "\n".join(l.rstrip() for l in txt.splitlines())
    return re.sub(r"\n{3,}", "\n\n", txt).strip() + "\n"


def equivalentes_py(a, b):
    try:
        return ast.dump(ast.parse(a)) == ast.dump(ast.parse(b))
    except SyntaxError:
        return False


# --------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--origen", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--aplicar", action="store_true")
    a = ap.parse_args()

    filas, problemas = [], []
    for dirpath, _, nombres in os.walk(largo(a.origen)):
        for n in nombres:
            ext = n.lower().rsplit(".", 1)[-1]
            if ext not in ("py", "sql"):
                continue
            full = os.path.join(dirpath, n)
            rel = os.path.relpath(full, largo(a.origen)).replace("\\", "/")
            if "__pycache__" in rel:
                continue
            orig = io.open(full, encoding="utf-8", errors="replace").read()

            if ext == "py":
                dep = depurar_py(orig)
                if dep is None:
                    problemas.append((rel, "no parsea: se entrega sin depurar"))
                    continue
                equiv = equivalentes_py(orig, dep)
                prueba = "AST identico" if equiv else "AST DISTINTO"
            else:
                dep = depurar_sql(orig)
                equiv = sql_sin_comentarios(orig) == sql_sin_comentarios(dep)
                prueba = "statement identico" if equiv else "STATEMENT DISTINTO"

            quedan = [l for l in dep.splitlines() if ruido(l)]
            quitadas = len(orig.splitlines()) - len(dep.splitlines())
            filas.append({"ruta": rel, "ext": ext, "equiv": equiv, "prueba": prueba,
                          "lineas_menos": quitadas, "ruido": quedan,
                          "sha_orig": sha(orig), "sha_dep": sha(dep), "dep": dep,
                          "orig": orig})
            if not equiv:
                problemas.append((rel, prueba))
            if quedan:
                problemas.append((rel, "queda ruido: " + " / ".join(q.strip()[:60] for q in quedan[:3])))

    print("%-58s %-6s %-20s %s" % ("archivo", "menos", "prueba", "ruido"))
    for f in sorted(filas, key=lambda x: x["ruta"]):
        print("%-58s %-6d %-20s %s" % (f["ruta"][-58:], f["lineas_menos"], f["prueba"],
                                       len(f["ruido"]) or ""))

    no_equiv = [f for f in filas if not f["equiv"]]
    print("\n%d archivos, %d lineas de comentario quitadas, %d sin equivalencia"
          % (len(filas), sum(f["lineas_menos"] for f in filas), len(no_equiv)))

    for f in no_equiv:
        print("\n--- %s: %s. Diferencia:" % (f["ruta"], f["prueba"]))
        d = difflib.unified_diff(f["orig"].splitlines(), f["dep"].splitlines(),
                                 "original", "depurado", lineterm="", n=1)
        for i, l in enumerate(d):
            if i > 40:
                print("    ...")
                break
            print("    " + l)

    if not a.aplicar:
        print("\nInforme solamente. Para escribir: --aplicar")
        return

    if no_equiv:
        print("\nNO SE ESCRIBE NADA: %d archivo(s) sin equivalencia probada. Depurar no puede "
              "cambiar lo que el codigo hace." % len(no_equiv))
        sys.exit(1)

    manifiesto = ["ruta;sha256_original;sha256_depurado;lineas_menos;prueba"]
    for f in filas:
        destino = os.path.join(a.salida, f["ruta"])
        os.makedirs(largo(os.path.dirname(destino)), exist_ok=True)
        io.open(largo(destino), "w", encoding="utf-8", newline="\n").write(f["dep"])
        manifiesto.append("%s;%s;%s;%d;%s" % (f["ruta"], f["sha_orig"], f["sha_dep"],
                                              f["lineas_menos"], f["prueba"]))
    os.makedirs(largo(a.salida), exist_ok=True)
    io.open(largo(os.path.join(a.salida, "MANIFIESTO_DEPURACION.csv")), "w",
            encoding="utf-8", newline="").write("\n".join(manifiesto) + "\n")
    print("\nEscritos %d archivos en %s, con MANIFIESTO_DEPURACION.csv" % (len(filas), a.salida))

    if problemas:
        print("\nRevisar con el calibrador antes de enviar:")
        for rel, q in problemas:
            print("  - %s: %s" % (rel, q))


if __name__ == "__main__":
    main()
