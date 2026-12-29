#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Autoprueba del linter contra el caso de referencia.

El documento observado es el mejor banco de pruebas que hay: sabemos exactamente que le
encontro Validacion. Si el linter se corre sobre el y NO devuelve las cuatro fallas de causa
raiz, el linter esta roto y hay que arreglarlo antes de confiar en un PASS sobre otro documento.

    python -I autoprueba.py --doc <volcado del documento de referencia> --trabajo <dir del inventario>

Un control que nunca ha fallado no es un control: es una decoracion.
"""
import argparse
import io
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

AQUI = os.path.dirname(os.path.abspath(__file__))

# Causa raiz -> control que tiene que FALLAR sobre el documento de referencia.
# Cada una genero observaciones reales; estan en references/reglas_antiobs.md
ESPERADAS = {
    "criterios del Manual citados": "0 apariciones de C-01..C-16; origen de 7 de las 9 observaciones",
    "Ficha Tecnica": "la entrega no lleva la Ficha que exige el Manual en su 5.4",
    "artefactos nombrados": "0 archivos .py o .sql nombrados; origen de las discrepancias texto-entrega",
    "metrica sin formula": "el Gini se publica 5 veces y nunca se define; su calculo estaba mal",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", required=True)
    ap.add_argument("--trabajo", required=True)
    a = ap.parse_args()

    subprocess.run([sys.executable, "-I", os.path.join(AQUI, "lint_doc.py"),
                    "--doc", a.doc, "--trabajo", a.trabajo],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    informe = os.path.join(a.trabajo, "lint.txt")
    if not os.path.exists(informe):
        print("FALLA: el linter no dejo lint.txt")
        sys.exit(1)
    txt = io.open(informe, encoding="utf-8").read()
    fallan = set(re.findall(r"^\[FALLA\]\s+\S+\s+(.+)$", txt, re.M))

    malas = []
    for control, porque in ESPERADAS.items():
        estado = "detecta" if control in fallan else "NO DETECTA"
        print("%-12s %-32s %s" % (estado, control, porque))
        if control not in fallan:
            malas.append(control)

    extra = sorted(fallan - set(ESPERADAS))
    if extra:
        print("\nfallas adicionales (revisar si son reales o falsos positivos):")
        for e in extra:
            print("  - %s" % e)

    if malas:
        print("\nLINTER ROTO: %d control(es) dejaron pasar su causa raiz." % len(malas))
        sys.exit(1)
    print("\nLinter sano: las 4 causas raiz se detectan.")


if __name__ == "__main__":
    main()
