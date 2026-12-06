# =============================================================================
# MoC — derivacion del margen de conservadurismo por nodo
# =============================================================================
# Categorias EBA/GL/2017/16. Se corre DESPUES de un flujo sin MoC y escribe
# Resultados/json/moc.json, que el paso 06 consume en la corrida siguiente.
# La dependencia es circular por naturaleza: la categoria C mide el desvio de la
# PD entregada contra la mora observada, y eso solo existe una vez calibrado.
# Por eso el MoC es de dos pasadas y NO una constante escrita a mano.
#
#   A  error de estimacion del ancla   bootstrap de la mediana mensual de la RD
#                                      estandarizada, percentil 75
#   B  incertidumbre de parametro      el coeficiente macro varia 2x entre mitades
#                                      de muestra; se toma el chico, que da menos
#                                      alivio ciclico
#   C  deficiencia de calibracion      SOLO donde la PD queda por DEBAJO de la mora
#                                      observada. Una celda que ya sobre-predice no
#                                      recibe margen por sobre-predecir: eso seria
#                                      contar como deficiencia lo que va del lado seguro
# =============================================================================
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

warnings.filterwarnings("ignore")
_PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT / 'src'))
from config import (RANDOM_SEED, PATHS, TARGET_COL, SCORE_COL, SEG_COL, SEG_VALUES,
                    LRA_STD_INI, LRA_STD_MIX_INI, LRA_STD_DECILES, LRA_STD_MIN_COB,
                    LRA_STD_EXCL, COHORTE_FIN, MOC_BOOT_PCTL, MOC_N_BOOT, MOC_CATEGORIAS)

rng = np.random.default_rng(RANDOM_SEED)
z = lambda v: norm.ppf(np.clip(np.asarray(v, float), 1e-9, 1 - 1e-9))

lra = json.load(open(PATHS['json'] / 'lra.json'))
std = lra.get('lra_standardized')
if not std:
    sys.exit("MoC: el paso 01 no estandarizo la LRA, no hay ancla sobre la que derivar el margen")
mm = json.load(open(PATHS['json'] / 'macro_model.json'))

ft = pd.read_csv(PATHS['csv'] / 'ft_calendario.csv')
ft['codmes'] = ft.codmes.astype(str)
B = mm['macro_beta']
CARGA = mm['betas_todos']['ftm']
h1, h2 = mm['macro_vs_ciclo']['mitades']
reg_ft = ft[(ft.codmes >= LRA_STD_MIX_INI) & (ft.codmes <= COHORTE_FIN)]
m_reg = reg_ft.macro.mean() / B                      # (macro - mu) medio del regimen
FA = CARGA * B * m_reg                               # alivio ciclico con el coef completo
FC = CARGA * min(abs(h1), abs(h2)) * np.sign(B) * m_reg   # con el coef chico

sc = pd.read_parquet(PATHS['parquets'] / 'rd_hist.parquet')
sc['codmes'] = sc.codmes.astype(str)
sc = sc[(sc.codmes >= LRA_STD_INI) & (sc.codmes <= COHORTE_FIN)
        & sc[SCORE_COL].notna() & (~sc.codmes.isin(LRA_STD_EXCL))].copy()
sc['dec'] = pd.qcut(sc[SCORE_COL], LRA_STD_DECILES, labels=False, duplicates='drop') + 1

pf = pd.read_parquet(PATHS['parquets'] / 'pd_final.parquet')
pf['codmes'] = pf.codmes.astype(str)
reg = pf[(pf.codmes >= LRA_STD_MIX_INI) & (pf.codmes <= COHORTE_FIN) & pf[TARGET_COL].notna()]


def moc_A(pobl, ancla):
    """error de estimacion: bootstrap de la mediana mensual estandarizada"""
    ref = pobl[pobl.codmes >= LRA_STD_MIX_INI]
    w = ref['dec'].value_counts(normalize=True).sort_index()
    v = []
    for _, x in pobl.groupby('codmes'):
        r = x.groupby('dec')[TARGET_COL].mean().reindex(w.index)
        cob = w[r.notna()].sum()
        if cob >= LRA_STD_MIN_COB:
            v.append(float((w * r).sum() / cob))
    if len(v) < 6:
        return 0.0, len(v)
    v = np.array(v)
    bs = np.array([np.median(rng.choice(v, len(v), replace=True)) for _ in range(MOC_N_BOOT)])
    return 1e4 * max(0.0, np.percentile(bs, MOC_BOOT_PCTL) - ancla), len(v)


out = {'metodo': 'EBA/GL/2017/16 categorias A/B/C', 'categorias_aplicadas': list(MOC_CATEGORIAS), 'pctl_bootstrap': MOC_BOOT_PCTL,
       'n_boot': MOC_N_BOOT, 'ventana_ref': LRA_STD_MIX_INI, 'by_segment': {}}
print("MoC — derivacion por nodo   (A error de estimacion · B parametro · C celda adversa)")
print("  nodo   LRA        A      B      C     MoC   | PD sin MoC   EC        PD con MoC   EC")
tot_n = tot_m = 0
for nd in SEG_VALUES:
    a0 = std['by_segment'][nd]['lra']
    A, nmes = moc_A(sc[sc[SEG_COL] == nd], a0)
    Bb = max(0.0, 1e4 * (norm.cdf(z(a0) + FC) - norm.cdf(z(a0) + FA)))
    x = reg[reg[SEG_COL] == nd]
    rd = x[TARGET_COL].mean()
    # La base es la PD que el pipeline ENTREGA, no una formula agregada. La
    # aproximacion Phi(probit(ancla)+ft) omite el factor 1/sqrt(1-rho) de la
    # cadena Vasicek y subestima la PD ~17%, lo que inflaba C y hacia que el
    # margen empujara a rojo celdas que ya sobre-predecian.
    p0 = float(x['pd_pit'].mean())
    C = 1e4 * max(0.0, rd - p0)
    # SOLO se aplican las categorias declaradas. A y B se derivan y se publican
    # siempre, pero por defecto NO se suman: el MoC cubre el riesgo de SUBestimar,
    # y una celda cuya PD ya esta por encima de la mora observada no tiene esa
    # deficiencia. Cargarle error de estimacion encima la empuja a rojo por
    # sobre-conservadurismo, que es un defecto distinto y no se arregla con margen.
    m = sum(v for k, v in (('A', A), ('B', Bb), ('C', C)) if k in MOC_CATEGORIAS)
    p1 = p0 * (1 + m / 1e4 / a0)          # el shift del ancla se propaga proporcional
    out['by_segment'][nd] = {'lra': a0, 'moc_bps': float(m), 'A_bps': float(A),
                             'B_bps': float(Bb), 'C_bps': float(C),
                             'n_meses_boot': int(nmes), 'n_reg': int(len(x)),
                             'rd_reg': float(rd), 'pd_sin_moc': float(p0),
                             'pd_con_moc': float(p1)}
    tot_n += len(x); tot_m += len(x) * m
    print("  %s  %.4f%%  %+5.0f  %+5.0f  %+5.0f  %5.0f   | %7.4f%%  %+7.2f%%   %7.4f%%  %+7.2f%%"
          % (nd, 1e2 * a0, A, Bb, C, m, 1e2 * p0, 1e2 * (p0 / rd - 1), 1e2 * p1, 1e2 * (p1 / rd - 1)))

a0g = std['global']
Ag, ng = moc_A(sc, a0g)
Bg = max(0.0, 1e4 * (norm.cdf(z(a0g) + FC) - norm.cdf(z(a0g) + FA)))
rdg = reg[TARGET_COL].mean()
p0g = float(reg['pd_pit'].mean())
Cg = 1e4 * max(0.0, rdg - p0g)
_mg = sum(v for k, v in (('A', Ag), ('B', Bg), ('C', Cg)) if k in MOC_CATEGORIAS)
out['global'] = {'lra': a0g, 'moc_bps': float(_mg), 'A_bps': float(Ag),
                 'B_bps': float(Bg), 'C_bps': float(Cg), 'n_meses_boot': int(ng)}
out['moc_ponderado_bps'] = float(tot_m / tot_n) if tot_n else 0.0
print("  GLOBAL %.4f%%  %+5.0f  %+5.0f  %+5.0f  %5.0f" % (1e2 * a0g, Ag, Bg, Cg, _mg))
print("  MoC ponderado por exposicion: %.0f bps" % out['moc_ponderado_bps'])

with open(PATHS['json'] / 'moc.json', 'w') as f:
    json.dump(out, f, indent=2)
print("  export: moc.json  — el paso 06 lo consume en la corrida siguiente")
