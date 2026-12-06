# -*- coding: utf-8 -*-
"""Lamina de grupos TCNOBANK: EC, Gini y los grupos de B y de C."""
import warnings
from string import Template

import numpy as np
import pandas as pd
from scipy.stats import beta as bd
from scipy.stats import norm
from sklearn.metrics import roc_auc_score

warnings.filterwarnings('ignore')
P = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/TCNOBANK/ENTREGA_TCNB"
S = r"C:/Users/CARLOS/AppData/Local/Temp/claude/C--Users-CARLOS/e3d2ba34-0d7e-4ad9-bafb-cb35ca25c351/scratchpad"
APT = [0.019, 0.046, 0.076, 0.094, 0.118]
NOM = ['G1', 'G2', 'G3', 'G4', 'G5', 'R']
COL = ['#0B6E4F', '#4C9F70', '#D4A017', '#E07B39', '#C1272D', '#6B6B6B']
CAND = [('D', [972, 962, 931, 892, 861], 'la que mas apetitos alcanza',
         'Unica que sobrevive la prueba estricta: 4 de 5 apetitos sobre los 8 meses, '
         'donde B cae a 2. G5 llega a 11.27% y el 11.8% entra en su IC. El costo es que '
         'R deja de separarse de G5 -11.35% contra 11.27%- con 10.5% de la cartera detras. '
         'Ajustada sobre los 8 meses, sin holdout.'),
        ('B', [972, 964, 938, 899, 768], 'la mas conservadora',
         'Ajustada sobre 6 meses y validada en 2, que es mas limpio. R separa de verdad: '
         '13.50% contra 10.48% de G5, con solo 3.6% de la cartera. Pero sobre los 8 meses '
         'juntos cae a 2 de 5 y G5 queda 132 bps corto.'),
        ('C', [960, 948, 882, 832, 775], 'descartada',
         'G5 clava el apetito puntual, pero para concentrar esa mora hay que mover las '
         'fronteras de arriba y se caen G1, G2 y G3. Ademas se cruza.')]
gini = lambda y, p: float(2 * roc_auc_score(y, p) - 1)
J = lambda dd, n: (float(bd.ppf(.025, dd + .5, n - dd + .5)), float(bd.ppf(.975, dd + .5, n - dd + .5)))

d = pd.read_parquet(P + "/Resultados/parquets/full_calibrated.parquet")
d['codmes'] = d.codmes.astype(str)
d['score'] = np.floor(1000 * (1 - d.pd_pit)).astype(int)
MAT = d[d.target_12m.notna() & d.codmes.between('202401', '202506')].copy()
# La ventana de EC y Gini se corta en 202401: los diez meses de 2023 corren a 16% de mora
# y arrastran el ancla. Los grupos siguen midiendose sobre el regimen 202411+, que es otra
# ventana y esta declarado en cada bloque.
TOD = d[d.target_12m.notna()].copy()
REG = MAT[MAT.codmes >= '202411'].copy()
MX = int(d.score.max())

SEGS = [('Global', MAT)] + [(k, MAT[MAT.nodo_final.astype(str) == k]) for k in ['N1', 'N2', 'N3']]
ban = lambda e: ('#0B6E4F', 'VERDE') if abs(e) < .15 else (
    ('#D4A017', 'AMBAR') if abs(e) < .40 else ('#C1272D', 'ROJO'))

EC_ROWS = ""
for lab, s in SEGS:
    rd = s.target_12m.mean()
    r, c = s.pd.mean() / rd - 1, s.pd_pit.mean() / rd - 1
    col, txt = ban(c)
    EC_ROWS += ('<tr><th>%s</th><td class="was">%+.1f%%</td><td class="is">%+.1f%%</td>'
                '<td><span class="dot" style="background:%s"></span></td></tr>'
                % (lab, 1e2 * r, 1e2 * c, col))

GI_ROWS = ""
for lab, s in SEGS:
    y = s.target_12m.values.astype(float)
    a, b = gini(y, s.pd.values), gini(y, s.pd_pit.values)
    GI_ROWS += ('<tr><th>%s</th><td class="num">%.4f</td><td class="num is">%.4f</td>'
                '<td class="num d">%+.4f</td></tr>' % (lab, a, b, b - a))

# descomposicion: de donde sale el movimiento del Gini
n1 = MAT[MAT.nodo_final.astype(str) == 'N1']
y1 = n1.target_12m.values.astype(float)
DEC = [('BetaCal', gini(y1, n1.pd_cal.values) - gini(y1, n1.pd.values)),
       ('corrimiento probit', gini(y1, n1.pd_ttc.values) - gini(y1, n1.pd_cal.values)),
       ('driver seg_arq_salud', gini(y1, n1.pd_ttc_adj.values) - gini(y1, n1.pd_ttc.values)),
       ('ft del mes', gini(y1, n1.pd_pit.values) - gini(y1, n1.pd_ttc_adj.values))]
DEC_ROWS = "".join('<tr><th>%s</th><td class="num d">%+.4f</td></tr>' % x for x in DEC)


VENT = [('ajuste', '202411', '202504'), ('OOT', '202505', '202506'),
        ('las 8 juntas', '202411', '202506')]


def por_ventana(TH):
    """El mismo test sobre tres ventanas. Con mas meses el IC se angosta y el
    criterio se vuelve mas exigente: por eso un apetito puede pasar en la ventana
    de ajuste y caerse al juntar todo."""
    filas, res = "", []
    for lab, lo, hi in VENT:
        s = MAT[MAT.codmes.between(lo, hi)]
        gg = np.select([s.score.values >= TH[i] for i in range(5)], list(range(5)), 5)
        cel, ok = "", 0
        for gi in range(5):
            m = gg == gi
            n = int(m.sum())
            dd = int(s.target_12m.values[m].sum())
            a, b = J(dd, n)
            v = a <= APT[gi] <= b
            ok += v
            cel += ('<td class="num %s">%.2f%%</td>' % ('y' if v else 'n', 1e2 * dd / n))
        res.append(ok)
        filas += ('<tr><th>%s</th><td class="num">%s</td>%s<td class="num tot">%d/5</td></tr>'
                  % (lab, f"{len(s):,}", cel, ok))
    return filas, res


def bloque(k, TH, rol, nota):
    g = np.select([REG.score.values >= TH[i] for i in range(5)], list(range(5)), 5)
    R2 = REG.assign(G=[NOM[i] for i in g])
    filas, ok = "", 0
    for gi, nm in enumerate(NOM):
        m = g == gi
        n = int(m.sum())
        lo = TH[gi] if gi < 5 else 0
        hi = MX if gi == 0 else TH[gi - 1] - 1
        dd = int(REG.target_12m.values[m].sum())
        rd = dd / n
        a, b = J(dd, n)
        ap = APT[gi] if gi < 5 else None
        v = bool(ap and a <= ap <= b)
        ok += v
        pc = float(REG.pd_pit.values[m].mean())
        ecg = pc / rd - 1
        cl = 'ok' if abs(ecg) < .15 else ('no' if abs(ecg) > .40 else '')
        filas += ('<tr style="--c:%s"><th>%s</th><td class="num">%d&ndash;%d</td>'
                  '<td class="num">%s</td><td class="num">%.1f%%</td>'
                  '<td class="num big">%.2f%%</td><td class="num">%.2f%%</td>'
                  '<td class="num %s">%+.0f%%</td>'
                  '<td class="num">%s</td><td>%s</td></tr>' % (
                      COL[gi], nm, lo, hi, f"{n:,}", 1e2 * n / len(REG), 1e2 * rd,
                      1e2 * pc, cl, 1e2 * ecg,
                      ('%.2f%%' % (1e2 * ap)) if ap else '&ndash;',
                      ('<span class="ok">&#10003;</span>' if v else
                       ('<span class="no">&times;</span>' if ap else ''))))
    rdm = R2.pivot_table(index='codmes', columns='G', values='target_12m',
                         aggfunc='mean').reindex(columns=NOM)
    mix = pd.crosstab(R2.codmes, R2.G, normalize='index').reindex(columns=NOM).fillna(0)
    ms = list(rdm.index)
    cr = 0
    for cm in ms:
        v = [z for z in rdm.loc[cm].values[:5] if z == z]
        cr += sum(1 for i in range(len(v) - 1) if v[i] >= v[i + 1])
    # --- svg de la RD mensual ---
    W, H, ML, MB, MT = 560, 210, 40, 24, 12
    ymax = max(0.20, float(np.nanmax(rdm.values)) * 1.12)
    xs = lambda i: ML + i * (W - ML - 8) / (len(ms) - 1)
    ys = lambda v: MT + (1 - v / ymax) * (H - MT - MB)
    lines = ""
    for gi, nm in enumerate(NOM):
        pts = [(i, rdm[nm].iloc[i]) for i in range(len(ms)) if rdm[nm].iloc[i] == rdm[nm].iloc[i]]
        if not pts:
            continue
        dpath = " ".join("%s%.1f,%.1f" % ("M" if j == 0 else "L", xs(i), ys(v))
                         for j, (i, v) in enumerate(pts))
        lines += '<path d="%s" fill="none" stroke="%s" stroke-width="2.1" %s/>' % (
            dpath, COL[gi], 'stroke-dasharray="4 3" opacity=".62"' if nm == 'R' else '')
        lines += "".join('<circle cx="%.1f" cy="%.1f" r="2.4" fill="%s"/>' % (xs(i), ys(v), COL[gi])
                         for i, v in pts)
    grid = "".join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="var(--line)"/>'
                   '<text x="%d" y="%.1f" class="ax">%d%%</text>'
                   % (ML, ys(t / 100), W - 8, ys(t / 100), ML - 6, ys(t / 100) + 3.5, t)
                   for t in [0, 5, 10, 15])
    apl = "".join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width=".8" '
                  'stroke-dasharray="2 3" opacity=".55"/>' % (ML, ys(APT[i]), W - 8, ys(APT[i]), COL[i])
                  for i in range(5))
    xlab = "".join('<text x="%.1f" y="%d" class="ax mid">%s</text>'
                   % (xs(i), H - 8, ms[i][2:4] + "." + ms[i][4:]) for i in range(len(ms)))
    # --- svg de la composicion ---
    H2 = 150
    bw = (W - ML - 8) / len(ms) * .68
    bars = ""
    for i, cm in enumerate(ms):
        acc = 0.0
        x = ML + (i + .5) * (W - ML - 8) / len(ms) - bw / 2
        for gi, nm in enumerate(NOM):
            v = mix.loc[cm, nm]
            if v <= 0:
                continue
            h = v * (H2 - 26)
            bars += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (
                x, 12 + (H2 - 26) - acc - h, bw, h, COL[gi])
            if v > .07:
                bars += ('<text x="%.1f" y="%.1f" class="inb">%.0f%%</text>'
                         % (x + bw / 2, 12 + (H2 - 26) - acc - h / 2 + 3, 1e2 * v))
            acc += h
    xlab2 = "".join('<text x="%.1f" y="%d" class="ax mid">%s</text>'
                    % (ML + (i + .5) * (W - ML - 8) / len(ms), H2 - 4,
                       ms[i][2:4] + "." + ms[i][4:]) for i in range(len(ms)))
    vfil, vres = por_ventana(TH)
    return Template("""
<section class="cand">
  <div class="chead">
    <h2>Grupos &middot; candidata $K <span class="rol">$ROL</span></h2>
    <p class="th">$THS</p>
    <p class="sub">$NOTA &middot; $CR cruces mensuales entre G1 y G5 sobre los 8 meses</p>
  </div>
  <div class="cbody">
    <div class="tw"><table class="grp">
      <thead><tr><th>Grupo</th><th>Puntaje</th><th>n</th><th>% N</th><th>RD 12m</th>
      <th>PD cal</th><th>EC</th><th>Apetito</th><th></th></tr></thead>
      <tbody>$FILAS</tbody>
    </table></div>
    <div class="charts">
      <figure><figcaption>El mismo test sobre tres ventanas &middot; verde = el apetito cae dentro
      del IC95</figcaption>
        <table class="vent">
          <thead><tr><th>Ventana</th><th>n</th><th>G1</th><th>G2</th><th>G3</th><th>G4</th>
          <th>G5</th><th></th></tr></thead><tbody>$VFIL</tbody></table></figure>
      <figure><figcaption>RD 12m observada por grupo &middot; punteado = apetito</figcaption>
        <svg viewBox="0 0 $W $H" role="img" aria-label="RD mensual por grupo">
          $GRID$APL$LINES<g>$XLAB</g></svg></figure>
      <figure><figcaption>Composici&oacute;n de la cartera, % de altas del mes</figcaption>
        <svg viewBox="0 0 $W $H2" role="img" aria-label="composicion mensual">
          $BARS<g>$XLAB2</g></svg></figure>
    </div>
  </div>
</section>""").substitute(
        K=k, ROL=rol, NOTA=nota, OK=ok, CR=cr,
        THS=' &nbsp;|&nbsp; '.join(map(str, TH)), FILAS=filas,
        W=W, H=H, H2=H2, GRID=grid, APL=apl, LINES=lines, XLAB=xlab, BARS=bars, XLAB2=xlab2,
        VFIL=vfil)


BLOQUES = "".join(bloque(*c) for c in CAND)
_ss = pd.read_pickle(S + '/_pob.pkl')
_NS = f"{len(_ss):,}"
_RDS = '%.2f%%' % (100 * _ss.target_12m.mean())

# ---------------------------------------------------------------- opcion final
# UNA sola PD: la del pipeline. Lo que se agrega no es una correccion, es la
# descomposicion de por que PD y RD divergen en el regimen.
TH_F = [972, 962, 931, 892, 861]
_MAT = MAT.copy()
_MAT['G'] = np.select([_MAT.score.values >= TH_F[i] for i in range(5)], list(range(5)), 5)
_R = _MAT[_MAT.codmes >= '202411']
_A = _MAT[_MAT.codmes < '202411']

# cuanto del desalce de cada grupo es de calibracion y cuanto no.
# Se corrige nivel y pendiente -lo unico que una capa monotona puede tocar- y se
# mira que sobrevive. Lo que queda es seleccion dentro de la banda o score corrido.
from scipy.optimize import brentq
_F = _MAT[_MAT.codmes.between('202411', '202504')]
_zf = norm.ppf(np.clip(_F.pd_pit.values, 1e-9, 1 - 1e-9))
_yf = _F.target_12m.values.astype(float)


def _pend(be):
    al = brentq(lambda a: norm.cdf(a + be * _zf).mean() - _yf.mean(), -5, 5)
    pp = norm.cdf(al + be * _zf)
    q = pd.qcut(pd.Series(pp).rank(method='first'), 10, labels=False)
    tt = pd.DataFrame({'p': pp, 'y': _yf, 'q': q}).groupby('q').agg(
        pd=('p', 'mean'), rd=('y', 'mean'))
    tt = tt[(tt.rd > 0) & (tt.rd < 1)]
    A = np.vstack([np.ones(len(tt)), norm.ppf(tt.pd)]).T
    return np.linalg.lstsq(A, norm.ppf(tt.rd), rcond=None)[0][1]


_B2 = brentq(lambda b: _pend(b) - 1., .3, 1.6)
_A2 = brentq(lambda a: norm.cdf(a + _B2 * _zf).mean() - _yf.mean(), -5, 5)
_gr = _R.G.values
_yr = _R.target_12m.values
_p0 = _R.pd_pit.values
_p2 = norm.cdf(_A2 + _B2 * norm.ppf(np.clip(_p0, 1e-9, 1 - 1e-9)))

FIN_ROWS = ""
_tc = _tr = 0.0
for _k in range(6):
    _m = _gr == _k
    _rd = _yr[_m].mean()
    _pa = _p0[_m].mean()
    _e0 = _pa - _rd
    _e2 = _p2[_m].mean() - _rd
    _cal = _e0 - _e2                       # lo que nivel+pendiente explican
    _tc += int(_m.sum()) * abs(_cal)
    _tr += int(_m.sum()) * abs(_e2)
    _ec = _pa / _rd - 1
    _cl = 'ok' if abs(_ec) < .15 else ('no' if abs(_ec) > .40 else '')
    # cuanto cambio la mora de esa misma banda entre regimenes
    _ma = _A.G.values == _k
    _sel = (_A.target_12m.values[_ma].mean() - _rd) if _ma.any() else float('nan')
    FIN_ROWS += ('<tr style="--c:%s"><th>%s</th><td class="num">%s</td>'
                 '<td class="num">%.1f%%</td><td class="num big">%.3f%%</td>'
                 '<td class="num is">%.3f%%</td><td class="num %s">%+.1f%%</td>'
                 '<td class="num sub2">%+.0f</td><td class="num sub2">%+.0f</td></tr>' % (
                     COL[_k], NOM[_k], f"{int(_m.sum()):,}", 1e2 * _m.mean(), 1e2 * _rd,
                     1e2 * _pa, _cl, 1e2 * _ec, 1e4 * _cal, 1e4 * _sel))
PCT_CAL = 1e2 * _tc / (_tc + _tr)


# --- las mismas series que llevan las candidatas, para la seccion final ---
_R2 = _R.assign(G=[NOM[i] for i in _gr])
_rdm = _R2.pivot_table(index='codmes', columns='G', values='target_12m',
                       aggfunc='mean').reindex(columns=NOM)
_mix = pd.crosstab(_R2.codmes, _R2.G, normalize='index').reindex(columns=NOM).fillna(0)
_ms = list(_rdm.index)
CR_F = 0
for _cm in _ms:
    _v = [z for z in _rdm.loc[_cm].values[:5] if z == z]
    CR_F += sum(1 for i in range(len(_v) - 1) if _v[i] >= _v[i + 1])
_W, _H, _ML, _MB, _MT = 560, 210, 40, 24, 12
_ymax = max(0.20, float(np.nanmax(_rdm.values)) * 1.12)
_xs = lambda i: _ML + i * (_W - _ML - 8) / (len(_ms) - 1)
_ys = lambda v: _MT + (1 - v / _ymax) * (_H - _MT - _MB)
_lines = ""
for _gi, _nm in enumerate(NOM):
    _pts = [(i, _rdm[_nm].iloc[i]) for i in range(len(_ms))
            if _rdm[_nm].iloc[i] == _rdm[_nm].iloc[i]]
    if not _pts:
        continue
    _dp = " ".join("%s%.1f,%.1f" % ("M" if j == 0 else "L", _xs(i), _ys(v))
                   for j, (i, v) in enumerate(_pts))
    _lines += '<path d="%s" fill="none" stroke="%s" stroke-width="2.1" %s/>' % (
        _dp, COL[_gi], 'stroke-dasharray="4 3" opacity=".62"' if _nm == 'R' else '')
    _lines += "".join('<circle cx="%.1f" cy="%.1f" r="2.4" fill="%s"/>' % (_xs(i), _ys(v), COL[_gi])
                      for i, v in _pts)
_grid = "".join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="var(--line)"/>'
                '<text x="%d" y="%.1f" class="ax">%d%%</text>'
                % (_ML, _ys(q / 100), _W - 8, _ys(q / 100), _ML - 6, _ys(q / 100) + 3.5, q)
                for q in [0, 5, 10, 15])
_apl = "".join('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width=".8" '
               'stroke-dasharray="2 3" opacity=".55"/>'
               % (_ML, _ys(APT[i]), _W - 8, _ys(APT[i]), COL[i]) for i in range(5))
_xlab = "".join('<text x="%.1f" y="%d" class="ax mid">%s</text>'
                % (_xs(i), _H - 8, _ms[i][2:4] + "." + _ms[i][4:]) for i in range(len(_ms)))
_H2 = 150
_bw = (_W - _ML - 8) / len(_ms) * .68
_bars = ""
for _i, _cm in enumerate(_ms):
    _acc = 0.0
    _x = _ML + (_i + .5) * (_W - _ML - 8) / len(_ms) - _bw / 2
    for _gi, _nm in enumerate(NOM):
        _v = _mix.loc[_cm, _nm]
        if _v <= 0:
            continue
        _h = _v * (_H2 - 26)
        _bars += '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (
            _x, 12 + (_H2 - 26) - _acc - _h, _bw, _h, COL[_gi])
        if _v > .07:
            _bars += ('<text x="%.1f" y="%.1f" class="inb">%.0f%%</text>'
                      % (_x + _bw / 2, 12 + (_H2 - 26) - _acc - _h / 2 + 3, 1e2 * _v))
        _acc += _h
_xlab2 = "".join('<text x="%.1f" y="%d" class="ax mid">%s</text>'
                 % (_ML + (i + .5) * (_W - _ML - 8) / len(_ms), _H2 - 4,
                    _ms[i][2:4] + "." + _ms[i][4:]) for i in range(len(_ms)))
GRAF_F = ('<figure><figcaption>RD 12m observada por grupo &middot; punteado = apetito</figcaption>'
          '<svg viewBox="0 0 %d %d" role="img" aria-label="RD mensual por grupo">%s%s%s'
          '<g>%s</g></svg></figure>'
          '<figure><figcaption>Composici&oacute;n de la cartera, %% de altas del mes</figcaption>'
          '<svg viewBox="0 0 %d %d" role="img" aria-label="composicion mensual">%s'
          '<g>%s</g></svg></figure>') % (_W, _H, _grid, _apl, _lines, _xlab,
                                         _W, _H2, _bars, _xlab2)

FINAL = Template("""
<h2 style="margin-top:40px">Opci&oacute;n final</h2>
<p class="lede" style="margin-bottom:16px">Los grupos de <b>D</b> sobre la PD calibrada del
pipeline. <b>Hay una sola PD</b> y no se toca: la que sale de BetaCal por nodo &rarr; corrimiento al
ancla &rarr; driver &rarr; Vasicek PIT. Donde PD y RD no calzan, la lamina lo explica en vez de
corregirlo.</p>

<section class="cand">
  <div class="chead">
    <h2>D <span class="rol">recomendada</span></h2>
    <p class="th">$THF</p>
    <p class="sub">4 de 5 apetitos sobre los 8 meses &middot; $CRF cruces entre G1 y G5 &middot;
    PD del pipeline, sin modificar</p>
  </div>
  <div class="cbody">
    <div class="tw" style="padding:16px 20px">
      <table class="grp">
        <thead><tr><th>Grupo</th><th>n</th><th>% N</th><th>RD 12m</th><th>PD calibrada</th>
        <th>EC</th><th>de calibraci&oacute;n</th><th>cambio de la banda</th></tr></thead>
        <tbody>$FIN</tbody>
      </table>
      <p style="font-size:12px;color:var(--slate);margin-top:10px">Las dos &uacute;ltimas
      columnas, en bps, parten el desvio. <b>De calibraci&oacute;n</b> es lo que se corregir&iacute;a
      anclando nivel y pendiente &mdash; lo &uacute;nico que una capa mon&oacute;tona puede tocar.
      <b>Cambio de la banda</b> es cu&aacute;nto se movi&oacute; la mora de ese mismo tramo de score
      entre los dos reg&iacute;menes.</p>
    </div>
    <div class="charts">
      $GRAFF
      <div class="note" style="margin:0">Sobre los seis grupos, solo el <b>$PCTCAL%</b> del desvio
      lo puede arreglar una capa de calibraci&oacute;n. El resto sobrevive a corregir nivel y
      pendiente, porque no es un problema de escala:
      <ul style="margin:9px 0 0 0;padding-left:18px;line-height:1.6">
        <li><b>Arriba</b> &mdash; G1 y G2 conservaron su volumen y su mora <b>subi&oacute;</b>
        (+26% y +40%). El score se corri&oacute;: mismo tramo, m&aacute;s default.</li>
        <li><b>Abajo</b> &mdash; G5 y R perdieron 63% y 78% del volumen y su mora
        <b>cay&oacute;</b>. Solo entra lo mejor de la banda; la PD describe la banda entera.</li>
      </ul></div>
      <div class="note" style="margin:0"><b>Por eso la PD no se corrige.</b> Un parche ajustado a
      las medias observadas de 8 meses es recalibrar sin metodolog&iacute;a ni validaci&oacute;n, y
      congela dentro de la PD un artefacto de la pol&iacute;tica de admisi&oacute;n vigente. El
      d&iacute;a que el corte se abra, esa PD queda mal justo donde m&aacute;s importa.</div>
    </div>
  </div>
</section>
""").substitute(THF=' &nbsp;|&nbsp; '.join(map(str, TH_F)), FIN=FIN_ROWS,
                PCTCAL='%.0f' % PCT_CAL, GRAFF=GRAF_F, CRF=str(CR_F))

HTML = Template("""<title>TC No Bancarizado &middot; Grupos de riesgo</title>
<style>
:root{
  --ink:#0D1714; --body:#2C3A34; --slate:#5C6E66; --faint:#8A9A92;
  --paper:#FFFFFF; --surface:#F3F8F5; --line:#D7E3DC;
  --green:#00A65A; --deep:#05603A; --wash:#E3F3EA; --bad:#B42318;
  --mono:ui-monospace,"Cascadia Mono","SF Mono",Menlo,Consolas,monospace;
  --sans:-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,Roboto,sans-serif;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --ink:#EAF3EE; --body:#C3D2CB; --slate:#94A69E; --faint:#6E827A;
  --paper:#0B1310; --surface:#111C17; --line:#25352D;
  --green:#3CC97F; --deep:#7FDCA9; --wash:#132A20; --bad:#F97066;
}}
:root[data-theme="dark"]{
  --ink:#EAF3EE; --body:#C3D2CB; --slate:#94A69E; --faint:#6E827A;
  --paper:#0B1310; --surface:#111C17; --line:#25352D;
  --green:#3CC97F; --deep:#7FDCA9; --wash:#132A20; --bad:#F97066;
}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--body);font-family:var(--sans);
     font-size:15px;line-height:1.55;-webkit-font-smoothing:antialiased}
.wrap{max-width:1240px;margin:0 auto;padding:36px 26px 72px}
h1{font-size:clamp(25px,3.2vw,36px);margin:0;color:var(--deep);font-weight:700;
   letter-spacing:-.022em;line-height:1.1}
h1 span{color:var(--faint);font-weight:400}
h2{font-size:18px;margin:0;color:var(--ink);font-weight:650;letter-spacing:-.012em}
h3{font-size:11.5px;margin:0;color:var(--slate);font-weight:700;letter-spacing:.1em;
   text-transform:uppercase}
p{margin:0}
.lede{font-size:16px;color:var(--slate);max-width:70ch;margin-top:10px}
header{border-bottom:2px solid var(--deep);padding-bottom:18px;margin-bottom:26px}
.top{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-bottom:34px}
@media(max-width:840px){.top{grid-template-columns:1fr}}
.card{background:var(--surface);border:1px solid var(--line);border-radius:3px;padding:18px 20px}
.card > h3{margin-bottom:12px}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:right;padding:8px 9px;border-bottom:1px solid var(--line)}
thead th{font-size:11px;letter-spacing:.07em;text-transform:uppercase;color:var(--slate);
         font-weight:700;border-bottom:1.5px solid var(--line)}
tbody th{text-align:left;font-weight:650;color:var(--ink)}
tbody tr:last-child th,tbody tr:last-child td{border-bottom:0}
.num,.was,.is,.d{font-family:var(--mono);font-variant-numeric:tabular-nums}
.was{color:var(--faint)}
.is{color:var(--ink);font-weight:650}
.d{color:var(--slate);font-size:12.5px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%}
.note{margin-top:14px;padding:13px 15px;background:var(--wash);border-left:3px solid var(--green);
      font-size:13.5px;color:var(--body);border-radius:0 2px 2px 0}
.note b{color:var(--ink)}
.dec{margin-top:12px}
.dec table{font-size:13px}
.dec tbody th{font-weight:500;color:var(--body)}
.cand{border:1px solid var(--line);border-radius:3px;overflow:hidden;margin-bottom:26px}
.chead{background:var(--deep);color:#fff;padding:15px 20px}
.chead h2{color:#fff}
.chead .rol{font-size:11px;letter-spacing:.09em;text-transform:uppercase;font-weight:700;
            background:rgba(255,255,255,.16);padding:3px 9px;border-radius:2px;margin-left:9px;
            vertical-align:middle}
.chead .th{font-family:var(--mono);font-size:16px;margin-top:7px;color:#EAF3EE}
.chead .sub{font-size:12.5px;color:#BFDCCD;margin-top:4px}
.cbody{display:grid;grid-template-columns:minmax(360px,1fr) minmax(400px,1.15fr);
       gap:0;background:var(--paper)}
@media(max-width:980px){.cbody{grid-template-columns:1fr}}
.cbody > .tw{padding:16px 20px;overflow-x:auto}
.charts{padding:14px 18px;border-left:1px solid var(--line);display:flex;
        flex-direction:column;gap:12px}
@media(max-width:980px){.charts{border-left:0;border-top:1px solid var(--line)}}
figure{margin:0}
figcaption{font-size:11.5px;color:var(--slate);margin-bottom:4px}
svg{display:block;width:100%;height:auto}
.ax{fill:var(--faint);font-family:var(--mono);font-size:9px;text-anchor:end}
.mid{text-anchor:middle}
.inb{fill:#fff;font-family:var(--mono);font-size:8.5px;text-anchor:middle;font-weight:600}
table.grp tbody th{border-left:4px solid var(--c);padding-left:9px}
table.grp .big{font-weight:650;color:var(--ink)}
.prop{border:1px solid var(--line);border-radius:3px;margin-bottom:18px;overflow:hidden}
.phead{background:var(--surface);padding:14px 18px;border-bottom:1px solid var(--line)}
.phead h3{color:var(--deep);font-size:14px;letter-spacing:.04em;margin-bottom:5px}
.phead p{font-size:13px;color:var(--slate);max-width:82ch}
.phead .pstat{margin-top:7px;font-family:var(--mono);font-size:12px;color:var(--ink)}
.prop .tw{padding:12px 16px;overflow-x:auto}
table.grp2{font-size:13px}
table.grp2 th,table.grp2 td{padding:6px 9px}
table.grp2 tbody th{width:34px;color:var(--slate);font-weight:600}
table.grp2 .ci{color:var(--faint);font-size:11.5px}
table.grp2 .big{color:var(--ink);font-weight:650}
table.grp2 .ok{color:var(--green)}
table.grp2 .no{color:var(--bad)}
.cmp{background:var(--wash);border-left:3px solid var(--green);padding:16px 20px;
     border-radius:0 3px 3px 0;margin-bottom:26px}
.cmp h3{color:var(--deep);margin-bottom:10px}
.cmp p{font-size:13.5px;margin-top:12px;max-width:86ch}
table.lad{font-size:13px;width:auto}
table.lad th{text-align:left;color:var(--slate);font-weight:600;padding-right:14px;
             font-size:12px;border:0}
table.lad td{padding:4px 9px;border:0;font-family:var(--mono)}
table.lad .is{color:var(--ink);font-weight:650}
table.lad .no{color:var(--bad);font-weight:650}
.ok{color:var(--green);font-weight:700}
table.grp .ok{color:var(--green);font-weight:650}
table.grp .no{color:var(--bad);font-weight:650}
table.vent{font-size:12.5px}
table.vent th,table.vent td{padding:6px 7px}
table.vent tbody th{text-align:left;font-weight:500;color:var(--body);font-size:12px}
table.vent .y{color:var(--green);font-weight:650}
table.vent .n{color:var(--bad)}
table.vent .tot{font-weight:700;color:var(--ink)}
tr.win{background:var(--wash)}
tr.win th{font-weight:700;color:var(--deep)}
table.grp .fr{font-size:11px;color:var(--slate)}
table.grp .sub2{color:var(--faint);font-size:12px}
.no{color:var(--bad);font-weight:700}
footer{margin-top:8px;padding-top:16px;border-top:1px solid var(--line);color:var(--faint);
       font-size:12.5px;font-family:var(--mono);line-height:1.7}
:focus-visible{outline:2px solid var(--green);outline-offset:2px}
</style>

<div class="wrap">
<header>
  <h1>TC No Bancarizado <span>&middot; Grupos de riesgo</span></h1>
  <p class="lede">La calibracioacute;n corrige el nivel sin tocar el orden. Sobre esa PD se cortan
  los grupos. La l&aacute;mina tiene dos partes: arriba <b>Interbank</b> con cinco grados m&aacute;s
  rechazo, donde ninguna escala cumple los cinco apetitos &mdash;el pelda&ntilde;o que se pide entre
  G2 y G3, de +3.00 pp, el libro entrega +1.85 pp, y el techo medido de G5 es ~10.9%&mdash;; abajo
  <b>SS.FF. sin BCP</b> con cuatro escalas de diez bines. Cada bloque declara su ventana: el error
  de calibraci&oacute;n y el Gini van sobre 202401&ndash;202506, los grupos de IBK sobre el
  r&eacute;gimen 202411&ndash;202506, y los bines de SS.FF. sobre 202401&ndash;202506.</p>
</header>

<div class="top">
  <div class="card">
    <h3>Error de calibraci&oacute;n &middot; PD contra RD</h3>
    <table>
      <thead><tr><th>Segmento</th><th>EC original</th><th>EC calibrado</th><th></th></tr></thead>
      <tbody>$EC</tbody>
    </table>
    <div class="note">El global <b>escond&iacute;a</b> el problema: la PD cruda se pasaba
    <b>+3.0%</b> en agregado, pero por nodo iba de <b>+50.4%</b> en N1 a <b>&minus;9.2%</b> en N3.
    Calibrar por nodo es lo que cierra esa dispersi&oacute;n, no el nivel promedio.</div>
  </div>

  <div class="card">
    <h3>Poder discriminante &middot; Gini raw contra PIT</h3>
    <table>
      <thead><tr><th>Segmento</th><th>Gini original</th><th>Gini calibrado</th><th>&Delta;</th></tr></thead>
      <tbody>$GI</tbody>
    </table>
    <div class="note">La calibraci&oacute;n <b>no toca el orden</b>. Descompuesto sobre N1, paso
    por paso:
      <div class="dec"><table><tbody>$DEC</tbody></table></div>
    La BetaCal aporta <b>exactamente cero</b>, como corresponde a una transformaci&oacute;n
    mon&oacute;tona. Lo poco que se mueve viene del driver y del ft, que al poner a todos los meses
    en el mismo ciclo los vuelve comparables entre s&iacute;.</div>
  </div>
</div>

$FINAL
<h2 style="margin-top:8px">Las tres escalas evaluadas</h2>
$BLOQUES

<h2 style="margin:44px 0 6px">SS.FF. sin BCP &middot; escalas de 10 bines</h2>
<p class="lede" style="margin-bottom:18px">Otra poblaci&oacute;n y otra pregunta: Interbank,
Scotiabank, BBVA y Falabella &mdash;el sistema sin BCP&mdash;, $NSSFF registros maduros sobre
202401&ndash;202506 con RD $RDSSFF. La PD sale de extrapolar la calibraci&oacute;n de IBK sin
reajustar un coeficiente; verificado que reproduce el pd_pit del pipeline sobre IBK con
diferencia 2.8e-17. Los apetitos objetivo son
1.8 &middot; 4.7 &middot; 5.6 &middot; 7.8 &middot; 8.8 &middot; 12.8 &middot; 16.1 &middot;
18.8 &middot; 25.1 &middot; 33.5.</p>
$SSFF

$IBK

<div class="note" style="margin-bottom:26px">Por qu&eacute; el mismo umbral da distinto seg&uacute;n
la ventana: el criterio es que el apetito caiga dentro del <b>IC95 de la RD observada</b>, y ese
intervalo se angosta cuando hay m&aacute;s meses. En B, el IC de G5 mide 2.50 pp sobre el ajuste y
2.20 pp al juntar los ocho meses; el 11.8% entraba por <b>5 puntos b&aacute;sicos</b> y con la
ventana completa queda afuera. El estimador puntual casi no se mueve &mdash; 10.55%, 10.21%, 10.48%
&mdash; lo que cambia es cu&aacute;nto exige la prueba. <b>La lectura honesta es que el apetito de
11.8% para G5 no se alcanza</b>: pasaba solo mientras el intervalo era ancho.</div>

<footer>
Ventana de EC y Gini $W1&ndash;$W2, n = $N1F &middot; grupos y series sobre el r&eacute;gimen
$W3&ndash;$W4, n = $N2F<br>
EC = Avg(PD) / Avg(RD) &minus; 1 &middot; Gini = 2&middot;AUC &minus; 1 &middot; apetito alcanzado =
cae dentro del IC95 de Jeffreys de la RD observada<br>
Umbrales de sem&aacute;foro: |EC| &lt; 15% verde &middot; &lt; 40% &aacute;mbar &middot; el resto rojo
</footer>
</div>
""").substitute(EC=EC_ROWS, GI=GI_ROWS, DEC=DEC_ROWS, BLOQUES=BLOQUES, FINAL=FINAL,
                W1=MAT.codmes.min(), W2=MAT.codmes.max(), N1F=f"{len(MAT):,}",
                SSFF=open(S + '/_ssff.html', encoding='utf-8').read(),
                IBK=open(S + '/_ibk.html', encoding='utf-8').read(),
                NSSFF=_NS, RDSSFF=_RDS,
                W3=REG.codmes.min(), W4=REG.codmes.max(), N2F=f"{len(REG):,}")
open(S + "/lamina_grupos.html", "w", encoding="utf-8").write(HTML)
print("escrito: lamina_grupos.html (%d KB)" % (len(HTML) // 1024))
