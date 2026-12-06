# -*- coding: utf-8 -*-
"""Diagnostico de MADUREZ de cohortes (reparo MRM #4/#5).
Identifica que cohortes recientes tienen target_12m censurado (bajo-reporte RCC)
y estima un factor de completacion. IBK clean. Decide el corte de ventana madura
que usaran la LRA y el fit. Metodo: la RD a 6m (bien observada aun para la cola)
predice la RD_12 via la curva de maduracion tipica de cohortes de referencia.
"""
import os
import json
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
OUT = os.path.join(ROOT, 'outputs')
Z1_INI, Z1_FIN = '202311', '202507'
REF_FIN = '202503'   # cohortes con 12m holgado (C+12 <= 202603, lejos del corte 202607)

df = pd.read_parquet(os.path.join(DATA, 'new_data', 'master_ppvc.parquet'))
df['codmes'] = df['codmes'].astype(str)
cl = df[(df.flg_clean == 1) & df.pd_raw.notna() &
        (df.codmes >= Z1_INI) & (df.codmes <= Z1_FIN)].copy()

H = [3, 6, 9, 11, 12]
rdt = pd.DataFrame({h: cl.groupby('codmes')['target_%02dm' % h].mean() for h in H})
rdt['n'] = cl.groupby('codmes').size()

ref = rdt[rdt.index <= REF_FIN]
curve = {h: float((ref[h] / ref[12]).median()) for h in H}
print("== Curva de maduracion (RD_h / RD_12, mediana cohortes %s..%s, n=%d) ==" % (Z1_INI, REF_FIN, len(ref)))
for h in H:
    print("  h=%2dm : %.3f" % (h, curve[h]))

# banda 'asentada' = mediana +/- MAD robusto sobre cohortes de referencia
band_lo = float(ref[12].median() - 1.4826 * (ref[12] - ref[12].median()).abs().median())
print("\n== Cola: RD a 6m / 11m / 12m + regla de asentamiento ==")
print("  (no asentada = RD12 bajo la banda de referencia (%.2f%%) Y RD06 tambien baja," % (band_lo * 100))
print("   o el mes 12 cae en la frontera de extraccion 202607)")
print("  codmes     n    RD06    RD11    RD12    incr_11->12  asentada?")
rows = {}
rd06_ref = float(ref[6].median())
for cm in rdt.index[-7:]:
    r = rdt.loc[cm]
    incr = r[12] / r[11] - 1 if r[11] > 0 else np.nan          # censura de frontera => ~0
    mes12 = str(int(cm) + 5)                                    # C + 12 meses (aprox calendario)
    frontera = int(cm) >= 202506                               # 12m termina en 202606/202607
    bajo = (r[12] < band_lo) and (r[6] < 0.85 * rd06_ref)      # nivel bajo confirmado a 6m
    asentada = not (frontera or bajo)
    rows[cm] = {'n': int(r['n']), 'rd06': float(r[6]), 'rd11': float(r[11]), 'rd12': float(r[12]),
                'incr_11_12': float(incr), 'asentada': bool(asentada)}
    print("  %s %6d %7.2f%% %6.2f%% %6.2f%% %9.1f%%      %s"
          % (cm, r['n'], r[6] * 100, r[11] * 100, r[12] * 100, incr * 100, 'si' if asentada else 'NO'))

no_asentadas = [cm for cm in sorted(rdt.index) if not rows.get(cm, {}).get('asentada', True)]
mature_fin = sorted([cm for cm in rdt.index if rows.get(cm, {}).get('asentada', True)])[-1]
print("\n  cohortes NO asentadas (cola): %s" % (no_asentadas or 'ninguna'))
print("  --> VENTANA MADURA para LRA/fit/seleccion: %s .. %s" % (Z1_INI, mature_fin))
print("  (la cola se reporta informativa; no ancla la LRA ni elige calibrador)")

os.makedirs(os.path.join(OUT, 'json'), exist_ok=True)
json.dump({'curva_maduracion': curve, 'ref_fin': REF_FIN, 'cola': rows,
           'no_asentadas': no_asentadas, 'mature_ini': Z1_INI, 'mature_fin': mature_fin,
           'banda_lo_ref': band_lo},
          open(os.path.join(OUT, 'json', 'madurez.json'), 'w'), indent=2)
print("\nguardado -> outputs/json/madurez.json")
