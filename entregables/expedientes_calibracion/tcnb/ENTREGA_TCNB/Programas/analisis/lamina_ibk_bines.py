# -*- coding: utf-8 -*-
"""Cada escala de SS.FF., vista sobre IBK sola: un bloque por opcion con su
tabla, su curva de RD mensual y su composicion de cartera."""
import warnings

import numpy as np
import pandas as pd
from scipy.stats import beta as bdist

warnings.filterwarnings('ignore')
J = lambda dd, n: (float(bdist.ppf(.025, dd + .5, n - dd + .5)),
                   float(bdist.ppf(.975, dd + .5, n - dd + .5)))
S = (r"C:/Users/CARLOS/AppData/Local/Temp/claude/C--Users-CARLOS/"
     r"e3d2ba34-0d7e-4ad9-bafb-cb35ca25c351/scratchpad")
FULL = pd.read_pickle(S + '/_pob.pkl')
IBK = FULL[FULL.entidad == '00002'].copy()
N = len(IBK)
MX = int(FULL.score.max())
APT10 = [1.8, 4.7, 5.6, 7.8, 8.8, 12.8, 16.1, 18.8, 25.1, 33.5]


def rampa(n):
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


def svgs(th, COL, dat):
    nb = len(th) + 1
    x = dat.assign(G=asigna(dat.score.values, th))
    rdm = x.pivot_table(index='codmes', columns='G', values='target_12m',
                        aggfunc='mean').reindex(columns=range(nb))
    mix = pd.crosstab(x.codmes, x.G, normalize='index').reindex(columns=range(nb)).fillna(0)
    ms = list(rdm.index); nm = len(ms)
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
    s1 = ('<svg viewBox="0 0 %d %d" role="img" aria-label="RD mensual por bin en IBK">'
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
    s2 = ('<svg viewBox="0 0 %d %d" role="img" aria-label="composicion mensual en IBK">'
          '%s<g>%s</g></svg>' % (W, H2, bars, xl2))
    cr = 0
    for cm in ms:
        v = rdm.loc[cm].values
        cr += sum(1 for i in range(nb - 1)
                  if v[i] == v[i] and v[i + 1] == v[i + 1] and v[i] >= v[i + 1])
    return s1, s2, cr, nm


def bloque(th, apt, titulo, rol, nota):
    """la MISMA escala, aplicada solo a IBK"""
    nb = len(th) + 1
    COL = rampa(nb)
    g = asigna(IBK.score.values, th)
    gF = asigna(FULL.score.values, th)
    filas, ok, na, vacios = "", 0, 0, 0
    for b in range(nb):
        m = g == b
        n = int(m.sum())
        if n == 0:
            vacios += 1
            filas += ('<tr style="--c:%s"><th>%d</th><td class="num">%d&ndash;%d</td>'
                      '<td class="num">0</td><td class="num">0.0%%</td><td class="num">%s</td>'
                      '<td class="num" colspan="5">sin poblaci&oacute;n en IBK</td></tr>') % (
                COL[b], b + 1, th[b] if b < len(th) else 0, MX if b == 0 else th[b - 1] - 1,
                ('%.2f%%' % apt[b]) if apt and b < len(apt) else '&ndash;')
            continue
        dd = int(IBK.target_12m.values[m].sum())
        rd = dd / n
        a, c = J(dd, n)
        pf = float(FULL.target_12m.values[gF == b].mean())
        ap = (apt[b] / 100. if apt and b < len(apt) else None)
        if ap:
            na += 1
        v = bool(ap and a <= ap <= c)
        ok += v
        pc = float(IBK.pd_pit.values[m].mean())
        ecg = pc / rd - 1
        cl = 'ok' if abs(ecg) < .15 else ('no' if abs(ecg) > .40 else '')
        filas += ('<tr style="--c:%s"><th>%d</th><td class="num">%d&ndash;%d</td>'
                  '<td class="num">%s</td><td class="num">%.1f%%</td>'
                  '<td class="num">%s</td><td class="num big">%.2f%%</td>'
                  '<td class="num is">%.2f%%</td><td class="num %s">%+.0f%%</td>'
                  '<td class="num ci">[%.2f, %.2f]</td><td class="num sub2">%.2f%%</td>'
                  '<td>%s</td></tr>') % (
            COL[b], b + 1, th[b] if b < len(th) else 0, MX if b == 0 else th[b - 1] - 1,
            f"{n:,}", 1e2 * n / N, ('%.2f%%' % (100 * ap)) if ap else '&ndash;',
            1e2 * rd, 1e2 * pc, cl, 1e2 * ecg, 1e2 * a, 1e2 * c, 1e2 * pf,
            ('<span class="ok">&#10003;</span>' if v else '<span class="no">&times;</span>')
            if ap else '')
    s1, s2, cr, nm = svgs(th, COL, IBK)
    est = ('%d de %d apetitos' % (ok, na)) if na else 'sin apetito objetivo'
    cru = (('<b class="ok">cero cruces</b> en %d meses' % nm) if cr == 0
           else ('<b class="no">%d cruces</b> en %d meses' % (cr, nm)))
    vac = ('' if not vacios else
           ' &middot; <b class="no">%d bin(es) sin poblaci&oacute;n en IBK</b>' % vacios)
    return ('<section class="cand"><div class="chead">'
            '<h2>%s <span class="rol">%s</span></h2>'
            '<p class="th">%d bines &middot; solo Interbank</p>'
            '<p class="sub">%s &middot; %s &middot; %s%s</p></div>'
            '<div class="cbody"><div class="tw"><table class="grp">'
            '<thead><tr><th>bin</th><th>Puntaje</th><th>n IBK</th><th>%% N</th><th>Apetito</th>'
            '<th>RD 12m IBK</th><th>PD cal</th><th>EC</th><th>IC95</th>'
            '<th>RD SS.FF.</th><th></th></tr></thead>'
            '<tbody>%s</tbody></table></div><div class="charts">'
            '<figure><figcaption>RD 12m por bin en IBK &middot; %d meses</figcaption>%s</figure>'
            '<figure><figcaption>Composici&oacute;n de la cartera de IBK, %% de altas del mes'
            '</figcaption>%s</figure></div></div></section>') % (
        titulo, rol, nb, nota, est, cru, vac, filas, nm, s1, s2)


TH1 = list(np.load(S + '/_th1.npy'))
TH2 = list(np.load(S + '/_th2.npy'))
APT2 = list(np.load(S + '/_apt2.npy') * 100)
TH4 = list(np.load(S + '/_th4.npy'))
TH5 = [988, 953, 929, 890, 863, 818, 783, 738, 690]
THM = [976, 932, 891, 813]
APM = [1.8, 4.7, 8.51, 13.03, 23.44]   # optima por separacion, min 4%
np.save(S + '/_th5.npy', np.array(TH5))

BLOQ = (
    '<h2 style="margin:44px 0 6px">Las mismas escalas, vistas sobre Interbank</h2>'
    '<p class="lede" style="margin-bottom:18px">Los cortes se definen sobre SS.FF. sin BCP, pero '
    'la cartera que se origina es la de IBK. Cada bloque aplica la <b>misma</b> escala solo a '
    'Interbank: %s registros maduros sobre 202401&ndash;202506, RD %.2f%%. La ultima columna '
    'repite la RD del bin sobre SS.FF. completo, para ver si IBK corre por encima o por debajo '
    'del sistema en ese tramo.</p>' % (f"{N:,}", 1e2 * IBK.target_12m.mean())
    + bloque(THM, APM, '0 &middot; apetito en SS.FF., grupos correctos en IBK', 'LA ELEGIDA',
             'La misma escala vista sobre IBK: los grupos ordenan y solo cruzan 2 veces sobre 72 comparaciones, las dos en 202504. El apetito no cae en el IC de IBK porque IBK corre distinto -mejor en el bin 1, peor del 2 al 5-, y eso no lo arregla ningun corte')
    + bloque(TH5, None, 'A &middot; optima por separacion', 'recomendada',
             'Diez bines con separacion minima de 2.02 pp entre contiguos, minimo 4% de la '
             'poblacion cada uno, IC95 disjuntos y sin cruces. No es la que mas bines tiene: es '
             'la que mas bines tiene con separacion holgada sobre el ruido muestral')
    + bloque(TH1, APT10, 'B &middot; los 10 apetitos pedidos', 'los valores pedidos',
             'La escala que clava ocho de los diez apetitos sobre SS.FF., aplicada a IBK')
    + bloque(TH2, APT2, 'C &middot; fusionada hasta no cruzar', 'estable',
             'Siete bines, la que sobrevive el criterio de no cruzarse sobre SS.FF.')
    + bloque(TH4, None, 'D &middot; los 10 que el libro sostiene', 'alternativa',
             'Diez bines con IC disjuntos pero minimo de 1.5%, mas finos en la cola'))

open(S + '/_ibk.html', 'w', encoding='utf-8').write(BLOQ)
print("bloque IBK: %d KB   ·   n IBK %s   ·   RD %.4f%%" % (
    len(BLOQ) // 1024, f"{N:,}", 1e2 * IBK.target_12m.mean()))
for lab, th in [('A optima', TH5), ('B pedidos', TH1), ('C fusionada', TH2), ('D sostiene', TH4)]:
    g = asigna(IBK.score.values, th)
    vac = sum(1 for b in range(len(th) + 1) if (g == b).sum() == 0)
    chi = sum(1 for b in range(len(th) + 1) if 0 < (g == b).sum() < .01 * N)
    print("    %-12s %2d bines   sin poblacion: %d   bajo 1%% de IBK: %d" % (
        lab, len(th) + 1, vac, chi))
