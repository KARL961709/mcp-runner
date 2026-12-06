# =============================================================================
# 01 — RD histórica mensual + LRA (Reenganche)
# =============================================================================
# RD 12m mensual (serie larga), LRA global y por celda de cada driver.
# LRA: mediana excluyendo COVID + spike inflacionario (ECB par. 236(d)).
# =============================================================================

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

warnings.filterwarnings("ignore", category=FutureWarning)

_PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT / 'src'))

from config import (
    RANDOM_SEED, PATHS, TARGET_COL, SCORE_COL, SUBPRODUCTO_FILTER,
    COHORTE_FIN, SEG_COL, SEG_VALUES, DRIVER_COLS,
    COVID_EXCL_MONTHS, LRA_EXCL_MONTHS, LRA_METHOD,
    LRA_STANDARDIZE, LRA_STD_INI, LRA_STD_MIX_INI, LRA_STD_DECILES,
    LRA_STD_MIN_COB, LRA_STD_EXCL,
)

np.random.seed(RANDOM_SEED)
_agg = 'median' if LRA_METHOD == 'median' else 'mean'


def _lra(s):
    return s.median() if _agg == 'median' else s.mean()


df_rd = pd.read_parquet(PATHS['parquets'] / 'rd_hist.parquet')
df_rd['codmes'] = df_rd['codmes'].astype(str)
df_rd_maduro = df_rd[df_rd['codmes'] <= COHORTE_FIN].copy()

# RD mensual global
rd_mes = df_rd_maduro.groupby('codmes').agg(
    n=(TARGET_COL, 'count'),
    defaults=(TARGET_COL, 'sum'),
).reset_index()
rd_mes['rd'] = rd_mes['defaults'] / rd_mes['n']
rd_mes = rd_mes.sort_values('codmes').reset_index(drop=True)
rd_mes['is_covid'] = rd_mes['codmes'].isin(COVID_EXCL_MONTHS)
rd_mes['y'] = norm.ppf(np.clip(rd_mes['rd'], 1e-6, 1 - 1e-6))

# LRA global (variantes de exclusion para referencia)
rd_lra_excl = rd_mes[~rd_mes['codmes'].isin(LRA_EXCL_MONTHS)].copy()
rd_no_covid = rd_mes[~rd_mes['is_covid']].copy()
lra_global = _lra(rd_lra_excl['rd'])
lra_global_all = _lra(rd_mes['rd'])
lra_global_mean = rd_lra_excl['rd'].mean()
lra_global_no_covid_only = _lra(rd_no_covid['rd'])

print(f"01 RD historica {SUBPRODUCTO_FILTER} | meses={len(rd_mes)} | "
      f"LRA global ({_agg}, excl COVID+spike)={lra_global*100:.4f}% | "
      f"meses excluidos={len(rd_mes)-len(rd_lra_excl)}")

# LRA por celda de driver
lra_by_driver = {}
for drv in DRIVER_COLS:
    if drv not in df_rd_maduro.columns:
        continue
    rd_drv = df_rd_maduro.groupby(['codmes', drv]).agg(
        n=(TARGET_COL, 'count'),
        defaults=(TARGET_COL, 'sum'),
    ).reset_index()
    rd_drv['rd'] = rd_drv['defaults'] / rd_drv['n']
    rd_drv['is_lra_excl'] = rd_drv['codmes'].isin(LRA_EXCL_MONTHS)
    lra_drv = {}
    for val in sorted(df_rd_maduro[drv].dropna().unique(), key=str):
        rd_val = rd_drv[(rd_drv[drv] == val) & (~rd_drv['is_lra_excl'])]
        if len(rd_val) == 0:
            continue
        lra_drv[str(val)] = {
            'lra': float(_lra(rd_val['rd'])),
            'n_meses': int(len(rd_val)),
            'n_obs_total': int(rd_val['n'].sum()),
        }
    lra_by_driver[drv] = lra_drv

# LRA por segmento primario
lra_by_seg = {}
for seg in SEG_VALUES:
    rd_seg = df_rd_maduro[df_rd_maduro[SEG_COL] == seg]
    rd_seg_mes = rd_seg.groupby('codmes').agg(
        n=(TARGET_COL, 'count'),
        defaults=(TARGET_COL, 'sum'),
    ).reset_index()
    rd_seg_mes['rd'] = rd_seg_mes['defaults'] / rd_seg_mes['n']
    rd_seg_mes_nc = rd_seg_mes[~rd_seg_mes['codmes'].isin(LRA_EXCL_MONTHS)]
    lra_by_seg[seg] = float(_lra(rd_seg_mes_nc['rd']))

# --- LRA estandarizada a la mezcla de score actual ---------------------------
# La LRA cruda describe una cartera que ya no existe. De la caida de RD entre el
# regimen previo y el vigente, el 60% es MEZCLA (la PD ya la captura sola) y el
# 40% es riesgo a score constante. Anclar a la cruda deshace la mejora de
# admision. Se estandariza cada poblacion a SU PROPIA mezcla actual de deciles:
# usar la mezcla global sobre un nodo le impone una composicion que no tiene, y
# ahi el orden N1<N2<N3 se invierte.
lra_std = None
if LRA_STANDARDIZE and SCORE_COL in df_rd_maduro.columns:
    sc = df_rd_maduro[df_rd_maduro[SCORE_COL].notna()
                      & (df_rd_maduro['codmes'] >= LRA_STD_INI)
                      & (~df_rd_maduro['codmes'].isin(LRA_STD_EXCL))].copy()
    sc['dec'] = pd.qcut(sc[SCORE_COL], LRA_STD_DECILES, labels=False, duplicates='drop') + 1

    def _std(pobl):
        """mediana mensual de la RD estandarizada a la mezcla ACTUAL de esa poblacion"""
        ref = pobl[pobl['codmes'] >= LRA_STD_MIX_INI]
        if len(ref) == 0:
            return None, 0
        w = ref['dec'].value_counts(normalize=True).sort_index()
        vals = []
        for _, x in pobl.groupby('codmes'):
            r = x.groupby('dec')[TARGET_COL].mean().reindex(w.index)
            cob = w[r.notna()].sum()
            if cob >= LRA_STD_MIN_COB:
                vals.append(float((w * r).sum() / cob))
        return (float(np.median(vals)), len(vals)) if vals else (None, 0)

    g_std, g_n = _std(sc)
    seg_std = {}
    for seg in SEG_VALUES:
        v, k = _std(sc[sc[SEG_COL] == seg])
        if v is not None:
            seg_std[seg] = {'lra': v, 'n_meses': k}
    if g_std is not None:
        mix = sc[sc['codmes'] >= LRA_STD_MIX_INI][SEG_COL].value_counts(normalize=True)
        agg = sum(seg_std[s]['lra'] * mix.get(s, 0) for s in seg_std)
        lra_std = {'global': g_std, 'n_meses': g_n, 'by_segment': seg_std,
                   'ventana': [LRA_STD_INI, COHORTE_FIN], 'excluidos': LRA_STD_EXCL,
                   'mix_ref_desde': LRA_STD_MIX_INI,
                   'coherencia_bps': float(1e4 * (agg - g_std)),
                   'lra_cruda_reemplazada': float(lra_global)}
        print(f"   LRA estandarizada a la mezcla de {LRA_STD_MIX_INI}+: "
              f"{g_std*100:.4f}% sobre {g_n} meses "
              f"(cruda {lra_global*100:.4f}%, delta {1e4*(g_std-lra_global):+.0f} bps)")
        print(f"     por nodo: " + "  ".join(f"{s} {seg_std[s]['lra']*100:.4f}%" for s in seg_std)
              + f"   coherencia nodos<->global {1e4*(agg-g_std):+.1f} bps")
        lra_global = g_std
        lra_by_seg = {s: seg_std[s]['lra'] for s in seg_std}
        # Y TAMBIEN lra_by_driver, que es lo que lee el paso 06. Sin esta linea
        # el 01 publica las estandarizadas en lra_global y lra_by_segment, el
        # paso 04 ancla contra ellas, y el 06 calibra contra las CRUDAS que
        # quedaron en lra_by_driver. Medido: targets efectivos de nodo corridos
        # -149 / -181 / -102 bps respecto del ancla que la entrega documenta, y
        # las crudas ni siquiera comparten ventana entre nodos (24 / 41 / 53 meses).
        for _v, _c in lra_by_driver.get(SEG_COL, {}).items():
            if _v in seg_std:
                _c['lra_cruda'] = _c['lra']
                _c['lra'] = seg_std[_v]['lra']
                _c['n_meses_cruda'] = _c['n_meses']
                _c['n_meses'] = seg_std[_v]['n_meses']
        print(f"     lra_by_driver[{SEG_COL}] reemplazado por las estandarizadas "
              f"(es lo que consume el paso 06)")

rd_mes.to_csv(PATHS['csv'] / 'rd_mensual.csv', index=False)
lra_output = {
    'product': SUBPRODUCTO_FILTER,
    'lra_method': LRA_METHOD,
    'lra_standardized': lra_std,
    'lra_global': float(lra_global),
    'lra_global_mean': float(lra_global_mean),
    'lra_global_excl_covid_only': float(lra_global_no_covid_only),
    'lra_global_incl_all': float(lra_global_all),
    'n_meses': int(len(rd_lra_excl)),
    'codmes_range': [rd_lra_excl['codmes'].iloc[0], rd_lra_excl['codmes'].iloc[-1]],
    'exclusions': {
        'covid': COVID_EXCL_MONTHS,
        'inflation_spike': [m for m in LRA_EXCL_MONTHS if m not in COVID_EXCL_MONTHS],
        'total_months_excluded': len(LRA_EXCL_MONTHS),
    },
    'lra_by_segment': lra_by_seg,
    'lra_by_driver': lra_by_driver,
}
with open(PATHS['json'] / 'lra.json', 'w') as f:
    json.dump(lra_output, f, indent=2, default=str)
print("  export: rd_mensual.csv, lra.json")
