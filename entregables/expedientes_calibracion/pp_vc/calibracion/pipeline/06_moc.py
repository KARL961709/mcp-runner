# -*- coding: utf-8 -*-
"""Margen de Conservadurismo (MoC) + floor anti-conservador (reparos MRM #2 y #3).
Marco EBA/Basilea: MoC = suma de componentes trazables, aplicado como recargo sobre
la PD desplegada (pd_pit). Insesgada + margen -> PD final conservadora en toda celda.

Componentes (relativos, sobre PD), por celda-ancla:
  MoC_C  limitacion TEMPORAL del modelo: sub-prediccion media en meses adversos
         = mean_t max(0, -EC_t) sobre la ventana asentada (el modelo no sigue el
         repunte de RD 2024H2 que el IPC no capta). DATA-DRIVEN, general.
  MoC_B  error de ESTIMACION (estadistico): SE binomial de la LRA de la celda,
         relativo = sqrt(p(1-p)/n)/p. DATA-DRIVEN, por celda.
  MoC_A  deficiencias IDENTIFICADAS (Cat. A, documentadas):
         a1 incertidumbre del factor sistemico (un solo ciclo) = rango forward de
            la PD entre lambda=0 y 1 (de la tabla de sensibilidad). General.
         a2 estructural PP_CD (isotonica no-parametrica + nodo agrupado + pocos malos):
            recargo documentado, solo PP_CD.
Floor: si tras el MoC una celda queda por DEBAJO de su RD realizada, se sube a la RD.
"""
import os
import json
import numpy as np
import pandas as pd
from scipy.stats import norm
from scipy.optimize import brentq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'outputs')
Phi, Phinv = norm.cdf, norm.ppf
clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
Z_B = 1.0          # cuantiles de SE para MoC_B (1 sigma)
A2_PPCD = 0.03     # MoC_A a2: recargo estructural documentado PP_CD (isotonica+nodo+malos)


def sem(ec):
    a = abs(ec)
    return 'V' if a <= .10 else ('A' if a <= .25 else 'R')


cu = pd.read_parquet(os.path.join(OUT, 'parquets', 'pd_pit_cuentas.parquet'))
pit = json.load(open(os.path.join(OUT, 'json', 'pit_transformation.json')))
mon = pd.read_csv(os.path.join(OUT, 'csv', 'monitoreo_pit.csv'), dtype={'codmes': str})
lra = pit['lra']            # dict str(anchor) -> {lra, malos, n}
lt = pit['lambda_tabla']

# ---- MoC_C: sub-prediccion media en la ventana asentada ----
m_set = mon[mon['asentado'] == True]  # noqa: E712
moc_c = float(np.mean(np.maximum(0.0, -m_set['ec_pit'].values)))

# ---- MoC_A a1: incertidumbre del factor sistemico (rango forward lambda 0->1) ----
key1 = [k for k in lt if lt[k]['lambda'] == 1.0][0]
key0 = [k for k in lt if lt[k]['lambda'] == 0.0][0]
a1 = float(lt[key1]['pd_fwd_z2'] / lt[key0]['pd_fwd_z2'] - 1)

print("== MoC (recargo relativo sobre PD, por componente) ==")
print("  MoC_C (temporal, sub-pred. media adversa) = %.2f%%   [general]" % (moc_c * 100))
print("  MoC_A a1 (incertidumbre sistemica, l 0->1)= %.2f%%   [general]" % (a1 * 100))
print("  MoC_A a2 (estructural PP_CD)              = %.2f%%   [solo PP_CD]" % (A2_PPCD * 100))
print("\n== MoC total y floor por celda-ancla ==")
print("  %-42s %7s %7s %8s %9s %8s" % ("ancla", "MoC_B", "MoC_tot", "LRA", "PD_final", "floor?"))

# ---- por ancla: MoC_B, MoC total, re-shift probit, floor ----
shift = {}
moc_by_anchor = {}
for k, info in sorted(lra.items()):
    n, p = info['n'], info['lra']
    moc_b = Z_B * np.sqrt(max(p, 1e-6) * (1 - p) / max(n, 1)) / max(p, 1e-6)
    a2 = A2_PPCD if "'PP_CD'" in k else 0.0
    moc_tot = moc_c + moc_b + a1 + a2
    g = cu[cu['anchor'] == k]
    zc = Phinv(clp(g['pd_pit'].values))
    rd_cell = float(g['y'].mean())
    target = p * (1 + moc_tot)
    floored = False
    if target < rd_cell:               # floor anti-conservador: nunca por debajo de la RD
        target, floored = rd_cell, True
    try:
        s = brentq(lambda d: Phi(zc + d).mean() - target, -8, 8)
    except Exception:
        s = 0.0
    shift[k] = s
    moc_by_anchor[k] = {'moc_b': float(moc_b), 'moc_total': float(moc_tot), 'lra': p,
                        'pd_final': float(Phi(zc + s).mean()), 'floored': floored, 'n': n}
    print("  %-42s %6.1f%% %6.1f%% %7.2f%% %8.2f%% %8s"
          % (k, moc_b * 100, moc_tot * 100, p * 100, Phi(zc + s).mean() * 100, 'SI' if floored else 'no'))

# ---- PD final por cuenta ----
cu['s'] = cu['anchor'].map(shift).fillna(0.0)
cu['pd_final'] = Phi(Phinv(clp(cu['pd_pit'].values)) + cu['s'].values)
cu['pd_moc_add'] = cu['pd_final'] - cu['pd_pit']

# ---- monitoreo FINAL por celda fina (con MoC) ----
fina = cu.groupby(['sub_producto', 'tipo_ingreso', 'nodo']).apply(
    lambda g: pd.Series({'n': len(g), 'malos': int(g['y'].sum()), 'rd': g['y'].mean(),
                         'pd_pit': g['pd_pit'].mean(), 'pd_final': g['pd_final'].mean()}), include_groups=False)
fina['ec_final'] = fina['pd_final'] / fina['rd'] - 1


def status_final(ec):
    if ec < -0.001:
        return 'ANTI-CONS'          # PD por debajo de la RD -> inaceptable
    if ec <= 0.25:
        return 'conserv-ok'         # margen sano
    return 'muy-conserv'            # margen amplio (celdas delgadas, error de estimacion)


fina['status'] = fina['ec_final'].apply(status_final)
print("\n== Monitoreo FINAL por celda fina (post-MoC; EC>0 = conservador, lente direccional) ==")
with pd.option_context('display.width', 170):
    print(fina.assign(rd=(fina.rd * 100).round(2), pd_pit=(fina.pd_pit * 100).round(2),
                      pd_final=(fina.pd_final * 100).round(2), ec_final=(fina.ec_final * 100).round(1)).to_string())
anticons = int((fina['ec_final'] < -0.001).sum())
print("  anti-conservadoras (EC_final<0): %d  (objetivo 0)  |  muy-conserv (>+25%%, celdas delgadas PP_CD): %d"
      % (anticons, int((fina['status'] == 'muy-conserv').sum())))

# ---- impacto ECL (proxy = PD media) ----
pd_pit_m, pd_fin_m = cu['pd_pit'].mean(), cu['pd_final'].mean()
print("\n== Impacto (proxy ECL = PD media Z1 asentado) ==")
print("  PD media  pit=%.3f%%  ->  final=%.3f%%   (recargo MoC efectivo = %+.1f%%)"
      % (pd_pit_m * 100, pd_fin_m * 100, (pd_fin_m / pd_pit_m - 1) * 100))

os.makedirs(os.path.join(OUT, 'parquets'), exist_ok=True)
cu.to_parquet(os.path.join(OUT, 'parquets', 'pd_final_cuentas.parquet'))
fina.reset_index().to_csv(os.path.join(OUT, 'csv', 'monitoreo_final_celda.csv'), index=False)
json.dump({'moc_c_temporal': moc_c, 'moc_a1_sistemico': a1, 'moc_a2_ppcd': A2_PPCD, 'z_moc_b': Z_B,
           'por_ancla': moc_by_anchor, 'shift_probit': {k: float(v) for k, v in shift.items()},
           'pd_media_pit': float(pd_pit_m), 'pd_media_final': float(pd_fin_m),
           'recargo_efectivo': float(pd_fin_m / pd_pit_m - 1),
           'celdas_anticons_tras_moc': anticons},
          open(os.path.join(OUT, 'json', 'moc.json'), 'w'), indent=2)
print("\nguardado -> moc.json + parquets/pd_final_cuentas.parquet + csv/monitoreo_final_celda.csv")
