# -*- coding: utf-8 -*-
"""
PUNTOS DE CORTE sobre score_pit — TC No Bancarizado

Metodologia replicada de Hipotecario/pipeline/17c_escenarios_score_pit.py, con
dos diferencias declaradas:
  1. La estabilidad se evalua MENSUAL, no trimestral.
  2. Seis grupos (G1..G5 + R) en vez de cinco, porque R es "else" y no lleva apetito.

score_pit = floor(1000 * (1 - PD_PIT)).  Score ALTO = riesgo BAJO.
Grupos por umbrales descendentes: G1 = score >= th1 (el mejor) ... R = score < th5.

Busqueda exhaustiva con arrays acumulados. Restricciones:
  - minimo MIN_PCT de la poblacion por grupo
  - RD estrictamente creciente de G1 a R (si se cruza, la escala no ordena)

Costo (los mismos pesos del hipotecario):
  |PD_g - apetito_g| * 10   +   |RD_g - apetito_g| * 5   +   |PD_g - RD_g| * 5

Criterio de aceptacion: APETITO DENTRO DEL IC95 DE JEFFREYS DE LA RD OBSERVADA.
No basta que la PD promedio del grupo de cerca del apetito: lo que se compromete
es riesgo realizado, y el IC dice si el dato puede sostener ese numero.
"""
import json
import sys
import warnings
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta as beta_dist

warnings.filterwarnings("ignore")
_PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT / 'src'))
from config import RANDOM_SEED, PATHS, TARGET_COL, SEG_COL, BREAK_CODMES

np.random.seed(RANDOM_SEED)
APT = [0.019, 0.046, 0.076, 0.094, 0.118]          # G1..G5. R no lleva apetito.
NOM = ['G1', 'G2', 'G3', 'G4', 'G5', 'R']
MIN_PCT = 0.03
NG = len(NOM)

f = pd.read_parquet(PATHS['parquets'] / 'pd_final.parquet')
f['codmes'] = f['codmes'].astype(str)
z1 = f[(f.codmes <= '202506') & f[TARGET_COL].notna() & f.pd_pit.notna()].copy()
z2 = f[(f.codmes > '202506') & f.pd_pit.notna()].copy()
for d in (z1, z2):
    d['score'] = np.floor(1000 * (1 - d.pd_pit)).astype(int)


def jeffreys(d, n):
    if n == 0:
        return np.nan, np.nan
    return (float(beta_dist.ppf(.025, d + .5, n - d + .5)),
            float(beta_dist.ppf(.975, d + .5, n - d + .5)))


def asigna(score, ths):
    """ths descendente. G1 = score >= ths[0] ... R = score < ths[-1]"""
    g = np.full(len(score), NG - 1, dtype=int)
    for i, t in enumerate(ths):
        g[score >= t] = i
        if i > 0:
            pass
    # reasignar correctamente: el primero que cumple manda
    g = np.full(len(score), NG - 1, dtype=int)
    for i in range(len(ths) - 1, -1, -1):
        g[score >= ths[i]] = i
    return g


def busca(sc, tg, pd_, min_pct=MIN_PCT, n_cand=60):
    N = len(sc)
    mx = int(sc.max())
    cnt = np.bincount(sc, minlength=mx + 1).astype(float)
    ds = np.bincount(sc, weights=tg, minlength=mx + 1)
    ps = np.bincount(sc, weights=pd_, minlength=mx + 1)
    ccnt, cds, cps = np.cumsum(cnt), np.cumsum(ds), np.cumsum(ps)

    def rng(a, b):
        n = ccnt[b] - (ccnt[a - 1] if a > 0 else 0)
        return n, cds[b] - (cds[a - 1] if a > 0 else 0), cps[b] - (cps[a - 1] if a > 0 else 0)

    lo, hi = int(np.percentile(sc, 0.5)), int(np.percentile(sc, 99.5))
    u = sorted(set(sc[(sc >= lo) & (sc <= hi)]))
    cands = [c for c in u if lo < c < hi]
    if len(cands) > n_cand:
        cands = cands[::max(1, len(cands) // n_cand)]
    min_n = min_pct * N
    best, bc, nval = None, np.inf, 0
    for combo in combinations(cands, NG - 1):
        th = sorted(combo, reverse=True)                 # descendente: G1 el mas alto
        bnd = [mx + 1] + th + [0]
        ns, rds, pds = [], [], []
        ok = True
        for gi in range(NG):
            a, b = bnd[gi + 1], bnd[gi] - 1
            if b < a:
                ok = False; break
            n, d, p = rng(a, min(b, mx))
            if n < min_n:
                ok = False; break
            ns.append(n); rds.append(d / n); pds.append(p / n)
        if not ok:
            continue
        if not all(rds[i] < rds[i + 1] for i in range(NG - 1)):
            continue
        nval += 1
        cost = 0.0
        for gi in range(NG):
            if gi < len(APT):
                cost += abs(pds[gi] - APT[gi]) * 10 + abs(rds[gi] - APT[gi]) * 5
            cost += abs(pds[gi] - rds[gi]) * 5
        if cost < bc:
            bc, best = cost, th
    return best, bc, nval


def reporte(x, ths, lab, con_rd=True):
    g = asigna(x.score.values, ths)
    print("\n  %s   N=%s" % (lab, f"{len(x):,}"))
    print("    G     n        %N      PD med     RD obs    apetito    IC95 de la RD        Apt en IC   PD en IC")
    ok_a = ok_p = 0
    filas = []
    for gi, nm in enumerate(NOM):
        m = g == gi
        if m.sum() == 0:
            print("    %-4s      0     0.0%%" % nm); filas.append(None); continue
        n = int(m.sum()); pdm = float(x.pd_pit.values[m].mean())
        if con_rd:
            dd = int(x[TARGET_COL].values[m].sum()); rd = dd / n
            lo, hi = jeffreys(dd, n)
        else:
            dd, rd, lo, hi = 0, np.nan, np.nan, np.nan
        ap = APT[gi] if gi < len(APT) else np.nan
        ai = ('OK' if (lo <= ap <= hi) else 'X') if (con_rd and ap == ap) else '-'
        pi = ('OK' if (lo <= pdm <= hi) else 'X') if con_rd else '-'
        ok_a += ai == 'OK'; ok_p += pi == 'OK'
        print("    %-4s %8s  %5.1f%%  %7.4f%%  %s  %s  %s  %8s   %8s" % (
            nm, f"{n:,}", 1e2 * m.mean(), 1e2 * pdm,
            ('%7.4f%%' % (1e2 * rd)) if rd == rd else '    n/d',
            ('%7.4f%%' % (1e2 * ap)) if ap == ap else '      -',
            ('[%6.4f%%, %6.4f%%]' % (1e2 * lo, 1e2 * hi)) if lo == lo else '                  ',
            ai, pi))
        filas.append({'G': nm, 'n': n, 'pct': float(m.mean()), 'pd': pdm, 'rd': rd,
                      'apt': ap, 'ci_lo': lo, 'ci_hi': hi, 'apt_in_ci': ai, 'pd_in_ci': pi})
    if con_rd:
        print("    -> apetitos dentro del IC: %d de %d    PD dentro del IC: %d de %d" % (
            ok_a, len(APT), ok_p, NG))
    return filas


print("=" * 104)
print("  PUNTOS DE CORTE sobre score_pit = floor(1000*(1-PD_PIT))")
print("=" * 104)
print("  apetitos  " + "  ".join("%s %.1f%%" % (NOM[i], 1e2 * APT[i]) for i in range(len(APT))) + "   R = else")
print("  minimo %.0f%% de poblacion por grupo, RD estrictamente creciente" % (1e2 * MIN_PCT))

REG = z1[z1.codmes >= BREAK_CODMES]
for lab, base in [('REGIMEN %s-202506' % BREAK_CODMES, REG), ('Z1 COMPLETO 202303-202506', z1)]:
    print("\n" + "=" * 104)
    print("  AJUSTANDO SOBRE %s" % lab)
    ths, cost, nval = busca(base.score.values, base[TARGET_COL].values.astype(float),
                            base.pd_pit.values)
    if ths is None:
        print("  sin solucion factible")
        continue
    print("  combinaciones validas %s   costo %.5f" % (f"{nval:,}", cost))
    print("  UMBRALES  G1 >= %d | G2 >= %d | G3 >= %d | G4 >= %d | G5 >= %d | R < %d" % tuple(ths + [ths[-1]]))
    print("  PD equivalente  " + " | ".join("%.4f%%" % (1e2 * (1 - t / 1000)) for t in ths))
    reporte(base, ths, 'ajuste sobre ' + lab)
    reporte(z1, ths, 'Z1 completo con esos umbrales')
    reporte(z2, ths, 'Z2 (aplicacion, sin mora madura)', con_rd=False)
    # ---- estabilidad MENSUAL ----
    print("\n  ESTABILIDAD MENSUAL — %N por grupo")
    g = asigna(z1.score.values, ths)
    z1c = z1.copy(); z1c['G'] = [NOM[i] for i in g]
    p = pd.crosstab(z1c.codmes, z1c.G, normalize='index').reindex(columns=NOM).fillna(0)
    print("    codmes   " + "  ".join("%6s" % n for n in NOM) + "     n")
    for cm in p.index:
        print("    %s   " % cm + "  ".join("%5.1f%%" % (1e2 * p.loc[cm, n]) for n in NOM)
              + "   %6d" % (z1c.codmes == cm).sum())
    print("    sd del %N   " + "  ".join("%5.1f pp" % (1e2 * p[n].std()) for n in NOM))
    print("\n  ESTABILIDAD MENSUAL — RD observada por grupo")
    r = z1c.pivot_table(index='codmes', columns='G', values=TARGET_COL, aggfunc='mean').reindex(columns=NOM)
    print("    codmes   " + "  ".join("%7s" % n for n in NOM) + "   cruces")
    for cm in r.index:
        v = r.loc[cm].values
        vv = [x for x in v if x == x]
        cr = sum(1 for i in range(len(vv) - 1) if vv[i] >= vv[i + 1])
        print("    %s   " % cm + "  ".join(("%6.2f%%" % (1e2 * x)) if x == x else "    n/d" for x in v)
              + "   %d" % cr)
    tot = 0
    for cm in r.index:
        vv = [x for x in r.loc[cm].values if x == x]
        tot += sum(1 for i in range(len(vv) - 1) if vv[i] >= vv[i + 1])
    print("    cruces de RD en total: %d sobre %d meses" % (tot, len(r)))
    out = {'ventana_ajuste': lab, 'umbrales': [int(t) for t in ths], 'apetitos': APT, 'costo': cost,
           'n_combinaciones_validas': nval,
           'cruces_rd_mensuales': int(tot), 'meses': int(len(r))}
    with open(PATHS['json'] / ('puntos_corte_%s.json' % ('regimen' if 'REGIMEN' in lab else 'z1')), 'w') as fh:
        json.dump(out, fh, indent=2)
print("\n  export: puntos_corte_regimen.json, puntos_corte_z1.json")
