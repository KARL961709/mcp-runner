# -*- coding: utf-8 -*-
"""Bloque de SS.FF. sin BCP con el mismo tratamiento que las candidatas de IBK:
tabla a la izquierda, RD mensual y composicion de cartera a la derecha."""
import warnings

import numpy as np
import pandas as pd
from scipy.stats import beta as bdist

warnings.filterwarnings('ignore')
J = lambda dd, n: (float(bdist.ppf(.025, dd + .5, n - dd + .5)),
                   float(bdist.ppf(.975, dd + .5, n - dd + .5)))
S = (r"C:/Users/CARLOS/AppData/Local/Temp/claude/C--Users-CARLOS/"
     r"e3d2ba34-0d7e-4ad9-bafb-cb35ca25c351/scratchpad")
D = pd.read_pickle(S + '/_pob.pkl')
N = len(D)
MX = int(D.score.max())
APT10 = [1.8, 4.7, 5.6, 7.8, 8.8, 12.8, 16.1, 18.8, 25.1, 33.5]


def rampa(n):
    """verde -> ambar -> rojo: el mismo lenguaje cromatico de los grupos de IBK"""
    A = [(11, 110, 79), (76, 159, 112), (212, 160, 23),
         (224, 123, 57), (193, 39, 45), (120, 20, 30)]
    o = []
    for i in range(n):
        t = i / max(1, n - 1) * (len(A) - 1)
        k = min(int(t), len(A) - 2)
        f = t - k
        o.append('#%02X%02X%02X' % tuple(
            round(A[k][j] + (A[k + 1][j] - A[k][j]) * f) for j in range(3)))
    return o


def asigna(sc, th):
    g = np.full(len(sc), len(th), dtype=int)
    for i in range(len(th) - 1, -1, -1):
        g[sc >= th[i]] = i
    return g


def svgs(th, COL):
    nb = len(th) + 1
    x = D.assign(G=asigna(D.score.values, th))
    rdm = x.pivot_table(index='codmes', columns='G', values='target_12m',
                        aggfunc='mean').reindex(columns=range(nb))
    mix = pd.crosstab(x.codmes, x.G, normalize='index').reindex(columns=range(nb)).fillna(0)
    ms = list(rdm.index)
    nm = len(ms)
    W, H, ML, MB, MT = 560, 230, 42, 26, 12
    ymax = float(np.nanmax(rdm.values)) * 1.10
    xs = lambda i: ML + i * (W - ML - 8) / (nm - 1)
    ys = lambda v: MT + (1 - v / ymax) * (H - MT - MB)
    ln = ""
    for b in range(nb):
        pts = [(i, rdm[b].iloc[i]) for i in range(nm) if rdm[b].iloc[i] == rdm[b].iloc[i]]
        if not pts:
            continue
        ln += '<path d="%s" fill="none" stroke="%s" stroke-width="1.9"/>' % (
            " ".join("%s%.1f,%.1f" % ("M" if j == 0 else "L", xs(i), ys(v))
                     for j, (i, v) in enumerate(pts)), COL[b])
        ln += "".join('<circle cx="%.1f" cy="%.1f" r="1.9" fill="%s"/>' % (xs(i), ys(v), COL[b])
                      for i, v in pts)
    paso = 10 if ymax > .35 else 5
    gr = "".join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="var(--line)"/>'
                 '<text x="%d" y="%.1f" class="ax">%d%%</text>'
                 % (ML, ys(t / 100.), W - 8, ys(t / 100.), ML - 6, ys(t / 100.) + 3.5, t)
                 for t in range(0, int(1e2 * ymax) + 1, paso))
    xl = "".join('<text x="%.1f" y="%d" class="ax mid">%s</text>'
                 % (xs(i), H - 9, ms[i][2:4] + "." + ms[i][4:]) for i in range(0, nm, 2))
    s1 = ('<svg viewBox="0 0 %d %d" role="img" aria-label="RD mensual por bin">'
          '%s%s<g>%s</g></svg>' % (W, H, gr, ln, xl))
    H2 = 170
    bw = (W - ML - 8) / nm * .7
    bars = ""
    for i, cm in enumerate(ms):
        acc = 0.
        x0 = ML + (i + .5) * (W - ML - 8) / nm - bw / 2
        for b in range(nb):
            v = mix.loc[cm, b]
            if v <= 0:
                continue
            h = v * (H2 - 28)
            bars += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (
                x0, 12 + (H2 - 28) - acc - h, bw, h, COL[b])
            if v > .11:
                bars += ('<text x="%.1f" y="%.1f" class="inb">%.0f%%</text>'
                         % (x0 + bw / 2, 12 + (H2 - 28) - acc - h / 2 + 3, 1e2 * v))
            acc += h
    xl2 = "".join('<text x="%.1f" y="%d" class="ax mid">%s</text>'
                  % (ML + (i + .5) * (W - ML - 8) / nm, H2 - 4, ms[i][2:4] + "." + ms[i][4:])
                  for i in range(0, nm, 2))
    s2 = ('<svg viewBox="0 0 %d %d" role="img" aria-label="composicion mensual">'
          '%s<g>%s</g></svg>' % (W, H2, bars, xl2))
    cr = 0
    for cm in ms:
        v = rdm.loc[cm].values
        cr += sum(1 for i in range(nb - 1)
                  if v[i] == v[i] and v[i + 1] == v[i + 1] and v[i] >= v[i + 1])
    return s1, s2, cr, nm


def bloque(th, apt, titulo, rol, nota):
    nb = len(th) + 1
    COL = rampa(nb)
    g = asigna(D.score.values, th)
    filas, ok, na = "", 0, 0
    for b in range(nb):
        m = g == b
        n = int(m.sum())
        dd = int(D.target_12m.values[m].sum())
        rd = dd / n
        a, c = J(dd, n)
        ap = (apt[b] / 100. if apt and b < len(apt) else None)
        if ap:
            na += 1
        v = bool(ap and a <= ap <= c)
        ok += v
        pc = float(D.pd_pit.values[m].mean())
        ecg = pc / rd - 1
        cl = 'ok' if abs(ecg) < .15 else ('no' if abs(ecg) > .40 else '')
        filas += ('<tr style="--c:%s"><th>%d</th><td class="num">%d&ndash;%d</td>'
                  '<td class="num">%s</td><td class="num">%.1f%%</td>'
                  '<td class="num">%s</td><td class="num big">%.2f%%</td>'
                  '<td class="num is">%.2f%%</td><td class="num %s">%+.0f%%</td>'
                  '<td class="num ci">[%.2f, %.2f]</td><td>%s</td></tr>') % (
            COL[b], b + 1, th[b] if b < len(th) else 0, MX if b == 0 else th[b - 1] - 1,
            f"{n:,}", 1e2 * n / N, ('%.2f%%' % (100 * ap)) if ap else '&ndash;',
            1e2 * rd, 1e2 * pc, cl, 1e2 * ecg, 1e2 * a, 1e2 * c,
            ('<span class="ok">&#10003;</span>' if v else '<span class="no">&times;</span>')
            if ap else '')
    s1, s2, cr, nm = svgs(th, COL)
    est = ('%d de %d apetitos dentro del IC95' % (ok, na)) if na else 'sin apetito objetivo'
    cru = (('<b class="ok">cero cruces</b> en %d meses' % nm) if cr == 0
           else ('<b class="no">%d cruces</b> en %d meses' % (cr, nm)))
    return ('<section class="cand"><div class="chead">'
            '<h2>%s <span class="rol">%s</span></h2>'
            '<p class="th">%d bines</p><p class="sub">%s &middot; %s &middot; %s</p></div>'
            '<div class="cbody"><div class="tw"><table class="grp">'
            '<thead><tr><th>bin</th><th>Puntaje</th><th>n</th><th>%% N</th><th>Apetito</th>'
            '<th>RD 12m</th><th>PD cal</th><th>EC</th><th>IC95</th><th></th></tr></thead>'
            '<tbody>%s</tbody></table></div><div class="charts">'
            '<figure><figcaption>RD 12m observada por bin &middot; %d meses</figcaption>%s</figure>'
            '<figure><figcaption>Composici&oacute;n de la cartera, %% de altas del mes'
            '</figcaption>%s</figure></div></div></section>') % (
        titulo, rol, nb, nota, est, cru, filas, nm, s1, s2)


TH1 = list(np.load(S + '/_th1.npy'))
TH2 = list(np.load(S + '/_th2.npy'))
APT2 = list(np.load(S + '/_apt2.npy') * 100)
TH3 = list(np.load(S + '/_th3.npy'))
TH4 = list(np.load(S + '/_th4.npy'))
g4 = asigna(D.score.values, TH4)
SUG = [round(1e2 * D.target_12m.values[g4 == b].mean(), 1) for b in range(len(TH4) + 1)]

THM = [976, 932, 891, 813]
APM = [1.8, 4.7, 8.51, 13.03, 23.44]

BLOQ = (
    bloque(THM, APM, '0 &middot; apetito en SS.FF., grupos correctos en IBK', 'LA ELEGIDA',
           'El apetito se busca sobre SS.FF., que es donde se definio la escalera, y la restriccion es que los grupos ordenen en IBK. Es el codo de la frontera: con cero cruces en IBK la escala cae a 3 bines, y con 6 los cruces saltan de 2 a 8')
    + bloque(TH1, APT10, '1 &middot; los 10 apetitos pedidos', 'optimo global',
           'Programacion dinamica sobre el desvio relativo. Clava ocho de los diez, pero para '
           'meter 4.7 junto a 5.6 y 16.1 entre 12.8 y 18.8 fabrica bines de 1.3%, 2.2% y 1.5% '
           'de la cartera: esos son los que se dan vuelta')
    + bloque(TH2, APT2, '2 &middot; fusionando hasta que no cruce', 'estable',
             'Se elimina la frontera mas inestable y se repite hasta que la escala ordena todos '
             'los meses. El apetito de un bin fusionado es el promedio ponderado de los que lo '
             'componen')
    + bloque(TH4, None, '3 &middot; los 10 que el libro si sostiene', 'recomendada',
             'IC95 disjuntos entre contiguos y sin cruzarse ningun mes, maximizando la separacion '
             'mas debil, que queda en 2.31 pp. Los apetitos salen del dato, no se imponen')
    + bloque(TH3, None, '4 &middot; el maximo que la cartera aguanta', 'techo',
             'Mismo criterio sin fijar el numero de bines: el score tiene poder de sobra, la '
             'restriccion son los valores pedidos'))

CMP = ('<div class="cmp"><h3>Por que los diez pedidos no entran</h3><div class="tw">'
       '<table class="lad"><tbody><tr><th>pedidos</th>'
       + ''.join('<td class="num">%.1f</td>' % x for x in APT10) + '</tr>'
       '<tr><th>lo que da</th>'
       + ''.join('<td class="num is">%.1f</td>' % x for x in SUG) + '</tr>'
       '<tr><th>diferencia</th>'
       + ''.join('<td class="num %s">%+.1f</td>' % (
           'no' if abs(SUG[k] - APT10[k]) > 2 else '', SUG[k] - APT10[k]) for k in range(10))
       + '</tr></tbody></table></div>'
       '<p>La escalera pedida esta <b>comprimida</b>. Del quinto escalon en adelante corre 3 a 6 '
       'puntos por debajo de lo que la cartera separa sola, y arriba tiene dos peldanos casi '
       'pegados &mdash;4.7 y 5.6, que difieren 0.9 pp&mdash; donde el score no tiene masa para '
       'partir. Se pueden alcanzar, pero solo fabricando bines que se dan vuelta un tercio de '
       'los meses.</p></div>')

open(S + '/_ssff.html', 'w', encoding='utf-8').write(BLOQ + CMP)
print("bloque con graficos: %d KB   ·   4 propuestas" % (len(BLOQ + CMP) // 1024))
