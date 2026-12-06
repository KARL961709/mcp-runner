# -*- coding: utf-8 -*-
"""
PUNTOS DE CORTE FINALES — TC No Bancarizado

Cierra la serie puntos_de_corte.py (v1) -> puntos_de_corte_v2.py -> este.
Fija la solucion B como entregable y deja C documentada como alternativa
EVALUADA Y DESCARTADA, con sus numeros, para que no se vuelva a proponer sin
saber lo que cuesta.

-------------------------------------------------------------------------------
QUE SE OPTIMIZA
-------------------------------------------------------------------------------
Variable de corte:  score_pit = floor(1000 * (1 - pd_pit)).  Score alto = riesgo bajo.
Grupos por umbrales descendentes: G1 = score >= th1 (el mejor) ... R = score < th5.
Apetitos: G1 1.9%  G2 4.6%  G3 7.6%  G4 9.4%  G5 11.8%.  R es "else", no lleva apetito.

Ventana de ajuste 202411-202504 (6 meses) y OOT 202505-202506 (2 meses). El corte
en 202411 es BREAK_CODMES: el cambio de politica de IBK que corta el volumen -38%.
Antes de esa fecha la RD corre a otro nivel y los umbrales no serian del regimen
vigente.

CRITERIO DE ACEPTACION: el apetito cae dentro del IC95 de Jeffreys de la RD
OBSERVADA del grupo. No es que la PD media se acerque al apetito: lo que se
compromete es riesgo realizado, y el IC dice si el dato sostiene ese numero.

-------------------------------------------------------------------------------
RESTRICCIONES, Y POR QUE CADA UNA
-------------------------------------------------------------------------------
1. MONOTONIA MENSUAL entre G1..G5, no solo en el pooled.
   Una escala que ordena en promedio pero se cruza la mitad de los meses no
   ordena. v1 daba 11 cruces sobre 8 meses porque solo miraba el agregado.

2. SEPARACION R - G5 >= 3 pp en el pooled.
   Sin esta restriccion el optimizador encuentra soluciones con R en 11.29% y G5
   en 11.25%: cuatro puntos basicos. Ahi el ultimo corte no parte riesgo, y no
   hay como responder por que se rechaza a un cliente cuya mora es la misma que
   la del peor grado aceptado. R queda EXCLUIDO de la monotonia mensual (es
   rechazo, no un grado con apetito) pero se le exige separacion en el nivel.

3. Minimo 3% de la poblacion por grupo.

-------------------------------------------------------------------------------
EL TECHO DE G5: MEDIDO, NO SUPUESTO
-------------------------------------------------------------------------------
G5 no llega a 11.8% de RD puntual con cero cruces. Maximizando G5 directo
(ascenso por coordenadas desde 40 arranques del pool grueso):

    restriccion                        RD12 max de G5    apetitos fit
    0 cruces, gap R-G5 >= 3 pp            10.7006%           1 de 5
    0 cruces, gap R-G5 >= 2 pp            10.8635%           1 de 5
    0 cruces, gap R-G5 >= 1 pp            10.8911%           1 de 5
    0 cruces, sin gap                     11.2802%           2 de 5
    2 cruces, sin gap                     11.8343%           2 de 5

Y achicar G5 tampoco lo sube: con tope al tamano de G5 en 16/12/9/7/5/4% de la
poblacion, el maximo se queda plano en ~10.9% y por debajo de 4% no hay solucion.
Concentrar riesgo sube la varianza mensual del grupo y rompe el no-cruce antes de
pagar en nivel.

CAUSA. G4 tiene que quedar debajo de G5 en CADA mes y su apetito es 9.40%.
Con G4 en ~8.5% y G5 en ~10.9% la brecha es 2.4 pp, y el error estandar mensual
de cada uno corre entre 1.5 y 2.5 pp. La escalera de apetitos tiene G4->G5 a
2.4 pp y G3->G4 a 1.8 pp: son saltos mas chicos que el ruido muestral mensual del
producto. Ese es el origen, no el optimizador.

-------------------------------------------------------------------------------
B contra C
-------------------------------------------------------------------------------
B  972 | 964 | 938 | 899 | 768   G5 10.5512%  IC95 [9.35%, 11.85%]  <- 11.8 ADENTRO
   cero cruces G1..G5 en los 8 meses (ajuste y OOT). 4/5 apetitos fit, 5/5 OOT.

C  960 | 948 | 882 | 832 | 775   G5 11.8343%  IC95 [9.24%, 14.86%]
   pega el puntual (+3 bps) pero cuesta 3 cruces (2 en ajuste, 1 en OOT) y baja a
   2/5 apetitos en el ajuste: para concentrar esa mora hay que mover las fronteras
   de arriba y se caen G2, G3 y G4.

SE ELIGE B. El criterio de aceptacion es el IC, y B lo cumple en G5 con la escala
ordenando todos los meses. C queda como sustento de que el 11.8% puntual se
alcanza y de lo que cuesta.
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta as bd

warnings.filterwarnings("ignore")
_PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT / 'src'))
from config import RANDOM_SEED, PATHS, TARGET_COL, BREAK_CODMES

np.random.seed(RANDOM_SEED)
APT = [0.019, 0.046, 0.076, 0.094, 0.118]
NOM = ['G1', 'G2', 'G3', 'G4', 'G5', 'R']
NG = 6
FIT_INI, FIT_FIN = BREAK_CODMES, '202504'
OOT_INI, OOT_FIN = '202505', '202506'
GAP_R_G5 = 0.03
MIN_PCT = 0.03

ELEGIDA = 'B'
CAND = {
    'B': {'th': [972, 964, 938, 899, 768],
          'rol': 'ELEGIDA',
          'nota': 'cero cruces G1..G5 en ajuste y OOT; R separa 3 pp; 11.8% dentro del IC de G5'},
    'C': {'th': [960, 948, 882, 832, 775],
          'rol': 'evaluada y descartada',
          'nota': 'G5 puntual en el apetito (+3 bps) a cambio de 3 cruces y 2/5 apetitos en el ajuste'},
}

f = pd.read_parquet(PATHS['parquets'] / 'pd_final.parquet')
f['codmes'] = f['codmes'].astype(str)
f = f[f.pd_pit.notna()].copy()
f['score'] = np.floor(1000 * (1 - f.pd_pit)).astype(int)
FIT = f[f.codmes.between(FIT_INI, FIT_FIN) & f[TARGET_COL].notna()]
OOT = f[f.codmes.between(OOT_INI, OOT_FIN) & f[TARGET_COL].notna()]
Z2 = f[f.codmes > OOT_FIN]
MESES_FIT = sorted(FIT.codmes.unique())

J = lambda d, n: (float(bd.ppf(.025, d + .5, n - d + .5)), float(bd.ppf(.975, d + .5, n - d + .5)))
asigna = lambda s, th: np.select([s >= th[i] for i in range(5)], list(range(5)), NG - 1)


def bloque(x, th, lab, con_rd=True):
    g = asigna(x.score.values, th)
    print("\n  %s   N=%s" % (lab, f"{len(x):,}"))
    hdr = "RD obs    IC95                    desvio     veredicto" if con_rd else "PD media"
    print("    G      n      %%N     apetito   %s" % hdr)
    ok, filas = 0, []
    for gi, nm in enumerate(NOM):
        m = g == gi
        n = int(m.sum())
        if n == 0:
            continue
        pdm = float(x.pd_pit.values[m].mean())
        ap = APT[gi] if gi < len(APT) else np.nan
        aps = ('%6.2f%%' % (1e2 * ap)) if ap == ap else '     -'
        if not con_rd:
            print("    %-4s %6s  %5.1f%%  %s  %7.4f%%" % (nm, f"{n:,}", 1e2 * m.mean(), aps, 1e2 * pdm))
            filas.append({'G': nm, 'n': n, 'pct': n / len(x), 'pd': pdm})
            continue
        d = int(x[TARGET_COL].values[m].sum())
        rd = d / n
        lo, hi = J(d, n)
        v = 'ALCANZADO' if (ap == ap and lo <= ap <= hi) else ('NO' if ap == ap else '-')
        ok += v == 'ALCANZADO'
        print("    %-4s %6s  %5.1f%%  %s  %7.4f%%  [%6.4f%%, %7.4f%%]  %s   %s" % (
            nm, f"{n:,}", 1e2 * m.mean(), aps, 1e2 * rd, 1e2 * lo, 1e2 * hi,
            ('%+6.0f bps' % (1e4 * (rd - ap))) if ap == ap else '          ', v))
        filas.append({'G': nm, 'n': n, 'pct': n / len(x), 'pd': pdm, 'rd': rd,
                      'apt': None if ap != ap else ap, 'ci_lo': lo, 'ci_hi': hi, 'ver': v})
    if con_rd:
        print("    -> %d de 5 apetitos dentro del IC" % ok)
    return ok, filas


def mensual(th):
    al = f[f.codmes.between(FIT_INI, OOT_FIN) & f[TARGET_COL].notna()].copy()
    al['G'] = [NOM[i] for i in asigna(al.score.values, th)]
    r = al.pivot_table(index='codmes', columns='G', values=TARGET_COL, aggfunc='mean').reindex(columns=NOM)
    print("\n  RD MENSUAL")
    print("    codmes   " + "  ".join("%7s" % n for n in NOM) + "   G1..G5   los 6   tramo")
    cf = co = 0
    for cm in r.index:
        v5 = [z for z in r.loc[cm].values[:5] if z == z]
        v6 = [z for z in r.loc[cm].values if z == z]
        c5 = sum(1 for i in range(len(v5) - 1) if v5[i] >= v5[i + 1])
        c6 = sum(1 for i in range(len(v6) - 1) if v6[i] >= v6[i + 1])
        if cm <= FIT_FIN:
            cf += c5
        else:
            co += c5
        print("    %s   " % cm + "  ".join(("%6.2f%%" % (1e2 * z)) if z == z else "    n/d"
                                           for z in r.loc[cm].values)
              + "      %d       %d     %s" % (c5, c6, 'ajuste' if cm <= FIT_FIN else 'OOT'))
    print("    cruces G1..G5: %d en el ajuste, %d en el OOT" % (cf, co))
    return cf, co


def sql_case(th, col='score_pit'):
    return ("CASE\n"
            + "".join("       WHEN %s >= %d THEN '%s'\n" % (col, th[i], NOM[i]) for i in range(5))
            + "       ELSE 'R'\n"
            + "     END")


print("=" * 108)
print("  PUNTOS DE CORTE FINALES — score_pit = floor(1000 * (1 - pd_pit))")
print("=" * 108)
print("  ajuste %s-%s  n=%s (%d meses)  ·  OOT %s-%s  n=%s" % (
    FIT_INI, FIT_FIN, f"{len(FIT):,}", len(MESES_FIT), OOT_INI, OOT_FIN, f"{len(OOT):,}"))
print("  RD global de la ventana de ajuste: %.4f%%" % (1e2 * FIT[TARGET_COL].mean()))
print("  restricciones: monotonia MENSUAL G1..G5 · gap R-G5 >= %.0f pp · min %.0f%% por grupo" % (
    1e2 * GAP_R_G5, 1e2 * MIN_PCT))
print("  apetitos  " + "  ".join("%s %.1f%%" % (NOM[i], 1e2 * APT[i]) for i in range(5)) + "   R = else")

OUT = {'ventana_ajuste': [FIT_INI, FIT_FIN], 'oot': [OOT_INI, OOT_FIN],
       'apetitos': APT, 'gap_r_g5': GAP_R_G5, 'min_pct': MIN_PCT,
       'monotonia': 'mensual, G1..G5 (R excluido de la monotonia, con gap de nivel)',
       'criterio': 'apetito dentro del IC95 de Jeffreys de la RD observada',
       'elegida': ELEGIDA, 'candidatas': {}}

for k in ['B', 'C']:
    th = CAND[k]['th']
    print("\n" + "=" * 108)
    print("  CANDIDATA %s — %s     UMBRALES  %s" % (k, CAND[k]['rol'], ' | '.join(map(str, th))))
    print("  %s" % CAND[k]['nota'])
    print("  PD_PIT equivalente  " + " | ".join("<= %.1f%%" % (1e2 * (1 - t / 1000)) for t in th))
    print("=" * 108)
    ok_f, fil_f = bloque(FIT, th, 'AJUSTE %s-%s' % (FIT_INI, FIT_FIN))
    ok_o, fil_o = bloque(OOT, th, 'OOT %s-%s  (no visto por el optimizador)' % (OOT_INI, OOT_FIN))
    _, fil_z = bloque(Z2, th, 'Z2 %s-%s  (aplicacion, sin mora madura)' % (
        Z2.codmes.min(), Z2.codmes.max()), con_rd=False)
    cf, co = mensual(th)
    OUT['candidatas'][k] = {
        'rol': CAND[k]['rol'], 'nota': CAND[k]['nota'], 'umbrales': [int(t) for t in th],
        'pd_pit_equivalente': [round(1 - t / 1000, 4) for t in th],
        'cruces_g1g5_ajuste': int(cf), 'cruces_g1g5_oot': int(co),
        'apetitos_ok_ajuste': int(ok_f), 'apetitos_ok_oot': int(ok_o),
        'grupos_ajuste': fil_f, 'grupos_oot': fil_o, 'grupos_z2': fil_z,
        'sql_case': sql_case(th)}

TH = CAND[ELEGIDA]['th']
print("\n" + "=" * 108)
print("  ASIGNACION DE GRUPO — candidata %s (la que va a produccion)" % ELEGIDA)
print("=" * 108)
print("  score_pit = FLOOR(1000 * (1 - pd_pit))")
print()
print("     " + sql_case(TH))
print()
print("  Equivalente sobre pd_pit, sin construir el score (identico: FLOOR(x) >= n <=> x >= n)")
print("     " + "CASE\n"
      + "".join("       WHEN pd_pit <= %.3f THEN '%s'\n" % (1 - TH[i] / 1000, NOM[i]) for i in range(5))
      + "       ELSE 'R'\n     END")
print()
print("  Preferir la forma sobre score_pit en produccion: es entera y no arrastra")
print("  el redondeo del flotante en la frontera.")

with open(PATHS['json'] / 'puntos_corte_final.json', 'w') as fh:
    json.dump(OUT, fh, indent=2, default=float)

# El score se calcula en una subconsulta: Athena no deja referenciar el alias del
# propio SELECT dentro del CASE, y repetir el FLOOR cinco veces invita a que una
# copia quede desincronizada. Cabecera ASCII y sin ';' por el gate G0 del puente.
SQL = ("-- Asignacion de grupo de riesgo sobre score_pit - TC No Bancarizado\n"
       "-- Candidata %s (elegida). Umbrales %s.\n"
       "-- Ajuste %s-%s, OOT %s-%s.\n"
       "-- Restricciones: monotonia mensual G1..G5, gap R-G5 >= %.0f pp, min %.0f%% por grupo.\n"
       "-- Evidencia: analisis/puntos_de_corte_final.py, Resultados/json/puntos_corte_final.json\n"
       "SELECT\n"
       "       codmes,\n"
       "       id_hash,\n"
       "       pd_pit,\n"
       "       score_pit,\n"
       "       %s AS grupo_riesgo\n"
       "  FROM (\n"
       "       SELECT\n"
       "              codmes,\n"
       "              id_hash,\n"
       "              pd_pit,\n"
       "              CAST(FLOOR(1000 * (1 - pd_pit)) AS INTEGER) AS score_pit\n"
       "         FROM {tabla_pd_final}\n"
       "       )\n" % (
           ELEGIDA, ' | '.join(map(str, TH)), FIT_INI, FIT_FIN, OOT_INI, OOT_FIN,
           1e2 * GAP_R_G5, 1e2 * MIN_PCT, sql_case(TH).replace('\n', '\n  ')))
assert SQL.isascii(), 'el SQL tiene bytes no ASCII: rompe G0'
assert ';' not in SQL, 'el SQL tiene ; : Athena no corre varios statements'
sqlf = _PROJECT / 'sql' / 'grupo_score_pit.sql'
sqlf.write_text(SQL, encoding='utf-8')
print("\n  export: Resultados/json/puntos_corte_final.json")
print("  export: Programas/sql/grupo_score_pit.sql   (ASCII, sin ';', 1 statement)")
