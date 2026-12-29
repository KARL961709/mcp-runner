"""Imprime un documento metodológico HTML a PDF con Chrome y controla el formato.

Uso:
  python construir_pdf.py nuevo <carpeta_proyecto> [nombre]   crea html/ (plantilla, ib.css, fonts) y figuras/
  python construir_pdf.py pdf <archivo.html> [salida.pdf]      imprime y corre el control de calidad
  python construir_pdf.py qa <archivo.pdf> [--paginas N]       solo control de calidad
"""
import os, re, shutil, subprocess, sys
from collections import Counter

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROMES = [
    os.environ.get("CHROME", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]
FUENTES_OK = ("Poppins", "KaTeX", "Consolas")
CUERPO_PT = 9.4
ALTO_A4 = 841.89


def nuevo(carpeta, nombre="documento"):
    html = os.path.join(carpeta, "html")
    os.makedirs(os.path.join(carpeta, "figuras"), exist_ok=True)
    os.makedirs(html, exist_ok=True)
    destino = os.path.join(html, nombre + ".html")
    if os.path.exists(destino):
        sys.exit(f"Ya existe {destino}")
    shutil.copy(os.path.join(SKILL, "assets", "plantilla.html"), destino)
    shutil.copy(os.path.join(SKILL, "assets", "ib.css"), html)
    shutil.copytree(os.path.join(SKILL, "assets", "fonts"), os.path.join(html, "fonts"), dirs_exist_ok=True)
    print(f"Creado {destino}\nEditar {{{{...}}}} en el HTML y ENCABEZADO_IZQ / ENCABEZADO_DER / PIE_IZQ en ib.css")


def chrome():
    for c in CHROMES:
        if c and os.path.exists(c):
            return c
    sys.exit("No se encontró Chrome; definir la variable CHROME")


def imprimir(html, pdf=None):
    html = os.path.abspath(html)
    pdf = os.path.abspath(pdf or os.path.join(os.path.dirname(os.path.dirname(html)),
                                              os.path.splitext(os.path.basename(html))[0] + ".pdf"))
    css = os.path.join(os.path.dirname(html), "ib.css")
    pendientes = [m for m in re.findall(r"\{\{[^}]*\}\}", open(html, encoding="utf-8").read() + open(css, encoding="utf-8").read())]
    if pendientes:
        print(f"AVISO {len(pendientes)} marcadores sin llenar, p. ej. {pendientes[:3]}")
    url = "file:///" + html.replace("\\", "/")
    subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--virtual-time-budget=25000", "--run-all-compositor-stages-before-draw",
                    f"--print-to-pdf={pdf}", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    print(f"PDF: {pdf}")
    return pdf


def qa(pdf, paginas_max=None):
    import pymupdf
    doc = pymupdf.open(pdf)
    fallas = []
    n = doc.page_count
    print(f"Páginas: {n}")
    if paginas_max and n > paginas_max:
        fallas.append(f"{n} páginas > {paginas_max}")

    fuentes = set()
    for p in doc:
        for f in p.get_fonts():
            fuentes.add(f[3].split("+")[-1])
    print("Fuentes:", ", ".join(sorted(fuentes)))
    ajenos = {}
    for i, p in enumerate(doc, 1):
        for b in p.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                for s in l["spans"]:
                    if s["text"].strip() and not s["font"].startswith(FUENTES_OK):
                        ajenos.setdefault(s["text"].strip()[:20], set()).add(i)
    for txt, pags in ajenos.items():
        fallas.append(f"'{txt}' sale en fuente de reemplazo (pág. {sorted(pags)}): Poppins no tiene ese glifo, escribirlo en KaTeX")

    franjas = [d["rect"] for d in doc[0].get_drawings()
               if d["rect"].x0 < 1 and 20 < d["rect"].width < 30 and d["rect"].height > 700]
    if not franjas or abs(franjas[0].y1 - ALTO_A4) > 2:
        fallas.append("portada: la franja verde no llega al borde (página achicada por desborde)")
    else:
        print(f"Franja portada y1={franjas[0].y1:.1f} (ok)")

    tam = Counter()
    for p in list(doc)[1:]:
        for b in p.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                for s in l["spans"]:
                    if s["font"].startswith("Poppins") and 70 < s["bbox"][1] < ALTO_A4 - 60:
                        tam[round(s["size"], 1)] += len(s["text"])
    cuerpo = tam.most_common(1)[0][0] if tam else 0
    if sum(v for k, v in tam.items() if abs(k - cuerpo) < 0.2) < 1500:
        print(f"Tamaño de cuerpo: poco texto corrido para medirlo (moda {cuerpo} pt); vale el control de la franja")
    else:
        print(f"Tamaño de cuerpo: {cuerpo} pt")
        if abs(cuerpo - CUERPO_PT) > 0.15:
            fallas.append(f"cuerpo en {cuerpo} pt, debe ser {CUERPO_PT}: algo desborda el ancho y Chrome escaló la página")

    for i, p in enumerate(doc, 1):
        t = p.get_text()
        if i > 1 and len(t.strip()) < 40 and not p.get_images():
            fallas.append(f"página {i} casi vacía")
        for patron in (r"\\\(", r"\$\$", r"\\frac", r"\{\{"):
            if re.search(patron, t):
                fallas.append(f"página {i}: texto sin procesar ({patron.strip(chr(92))}) — KaTeX no corrió o marcador sin llenar")
                break

    hoja = os.path.splitext(pdf)[0] + "_miniaturas.png"
    miniaturas(doc, hoja)
    print(f"Miniaturas: {hoja}")
    if fallas:
        print("\nFALLAS:")
        for f in fallas:
            print("  -", f)
        return 1
    print("\nOK: formato conforme")
    return 0


def miniaturas(doc, salida, por_fila=6, ancho=260):
    import pymupdf
    imgs = [p.get_pixmap(matrix=pymupdf.Matrix(ancho / p.rect.width, ancho / p.rect.width)) for p in doc]
    alto = imgs[0].height
    filas = (len(imgs) + por_fila - 1) // por_fila
    lienzo = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, por_fila * (ancho + 10) + 10, filas * (alto + 10) + 10), False)
    lienzo.clear_with(200)
    for k, im in enumerate(imgs):
        im.set_origin(10 + (k % por_fila) * (ancho + 10), 10 + (k // por_fila) * (alto + 10))
        lienzo.copy(im, im.irect)
    lienzo.save(salida)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, arg = sys.argv[1], sys.argv[2]
    if cmd == "nuevo":
        nuevo(arg, sys.argv[3] if len(sys.argv) > 3 else "documento")
    elif cmd == "pdf":
        sys.exit(qa(imprimir(arg, sys.argv[3] if len(sys.argv) > 3 else None)))
    elif cmd == "qa":
        lim = int(sys.argv[sys.argv.index("--paginas") + 1]) if "--paginas" in sys.argv else None
        sys.exit(qa(arg, lim))
    else:
        sys.exit(__doc__)
