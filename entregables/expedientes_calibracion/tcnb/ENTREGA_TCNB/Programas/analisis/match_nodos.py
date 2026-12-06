# -*- coding: utf-8 -*-
"""Match 1 a 1 del nodo contra el csv recibido.

Cruza Recibidos2/nodos.csv con el maestro y compara, fila por fila, las cinco
banderas y el nodo final. Todo local: no necesita Athena.

EL PUENTE DE LA LLAVE
    El csv trae KEY_VALUE, que es el id_value -un hash de 64-. El maestro no lo
    trae: el export lo reemplaza por id_hash = md5(tip_doc|id_value|entidad).
    Asi que la union se hace recalculando ese md5 desde el csv. La entidad va
    como '00002' con ceros: con '2' el cruce da CERO filas y no avisa.

Correr:  python Programas/analisis/match_nodos.py
"""
import hashlib
import os

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CSV = os.path.join(os.path.dirname(RAIZ), 'Recibidos2', 'nodos.csv')
MAE = os.path.join(RAIZ, 'Data', 'master_tcnb_v2.parquet')

d = pd.read_csv(CSV, sep=';', dtype=str)
m = pd.read_parquet(MAE)
m['codmes'] = m.codmes.astype(str)
md5 = lambda s: hashlib.md5(s.encode()).hexdigest().upper()
d['id_hash'] = [md5('%s|%s|%s' % (a, b, '00002')) for a, b in zip(d.TIP_DOC, d.KEY_VALUE)]
j = d.merge(m, on='id_hash', suffixes=('_csv', ''))
j = j[j.codmes == j.CODMES].copy()
print("  csv %s filas (%s..%s)  ·  cruzan al maestro %s  ·  no cruzan %s"
      % (f"{len(d):,}", d.CODMES.min(), d.CODMES.max(), f"{len(j):,}", f"{len(d) - len(j):,}"))

# --- 1. las 20 ramas, aplicadas a las banderas DEL CSV -----------------------
# separa la logica del insumo: si esto no da 100%, el CASE esta mal copiado
R16 = [((1,1,1,1,1),'N1'),((1,1,1,1,0),'N1'),((1,1,1,0,1),'N1'),((1,1,1,0,0),'N1'),
       ((1,0,1,1,1),'N1'),((1,0,1,1,0),'N1'),((1,0,1,0,1),'N2'),((1,0,1,0,0),'N1'),
       ((0,1,1,1,1),'N1'),((0,1,1,1,0),'N1'),((0,1,1,0,1),'N3'),((0,1,1,0,0),'N2'),
       ((0,0,1,1,1),'N3'),((0,0,1,1,0),'N2'),((0,0,1,0,1),'N3'),((0,0,1,0,0),'N3')]
R4 = [((1,1),'N2'), ((1,0),'N2'), ((0,1),'N2'), ((0,0),'N3')]
ent = lambda s: pd.to_numeric(s, errors='coerce').fillna(0).astype(int).values
# FLG_PLINERO_U3M viene categorico: '00.NO_PLIN' y variantes son el cero
plin = lambda s: np.where(s.astype(str).str.startswith('00.'), 0, 1)


def nodo(pa, cs, pl, f1, f2):
    r = np.full(len(pa), '', dtype=object)
    for (a, b, c, x, y), l in R16:
        r = np.where((r == '') & (pa == a) & (cs == b) & (pl == c) & (f1 == x) & (f2 == y), l, r)
    for (a, b), l in R4:
        r = np.where((r == '') & (pa == a) & (cs == b) & (pl == 0), l, r)
    return r


c = nodo(ent(d.FLAG_PASIVOS_AFP_F), ent(d.FLG_CS_V2), plin(d.FLG_PLINERO_U3M),
         ent(d.FLG_PLIN_F1), ent(d.FLG_PLIN_F2))
ok = c == d.NODO_FINAL.values
print()
print("  1. las 20 ramas sobre las banderas DEL CSV: %s de %s = %.4f%%  ·  sin rama %d"
      % (f"{ok.sum():,}", f"{len(d):,}", 1e2 * ok.mean(), int((c == '').sum())))

# --- 2. las banderas: las nuestras contra las del csv ------------------------
PAR = [('flag_pasivos_afp_f', ent(j.FLAG_PASIVOS_AFP_F)),
       ('flg_cs_v2',          ent(j.FLG_CS_V2)),
       ('flg_plinero_u3m',    plin(j.FLG_PLINERO_U3M)),
       ('flg_plin_f1',        ent(j.FLG_PLIN_F1)),
       ('flg_plin_f2',        ent(j.FLG_PLIN_F2))]
print()
print("  2. las banderas, nuestra contra la del csv")
for col, v in PAR:
    b = j[col].astype(int).values == v
    print("     %-20s %8s de %s   %6.2f%%" % (col, f"{b.sum():,}", f"{len(j):,}", 1e2 * b.mean()))

# --- 3. la matriz 1 a 1 ------------------------------------------------------
x = pd.crosstab(j.nodo_final, j.NODO_FINAL).reindex(index=['N1','N2','N3'], columns=['N1','N2','N3'],
                                                    fill_value=0)
n = len(j)
diag = sum(x.loc[k, k] for k in ['N1','N2','N3'])
print()
print("  3. matriz 1 a 1   filas = nuestro   columnas = csv")
print("     %-6s %9s %9s %9s %11s %9s" % ("", "N1", "N2", "N3", "total", "acierto"))
for k in ['N1','N2','N3']:
    t = x.loc[k].sum()
    print("     %-6s %9s %9s %9s %11s %8.2f%%"
          % (k, *[f"{x.loc[k,q]:,}" for q in ['N1','N2','N3']], f"{t:,}", 1e2 * x.loc[k,k] / t))
print("     %-6s %9s %9s %9s %11s" % ("total", *[f"{x[q].sum():,}" for q in ['N1','N2','N3']], f"{n:,}"))
print("     %-6s %8.2f%% %8.2f%% %8.2f%%" % ("cobert", *[1e2*x.loc[q,q]/x[q].sum() for q in ['N1','N2','N3']]))
print("     DIAGONAL %s de %s = %.2f%%" % (f"{diag:,}", f"{n:,}", 1e2 * diag / n))

# --- 4. aislar la causa -----------------------------------------------------
print()
print("  4. la causa: partiendo por si cuenta sueldo coincide")
cs = j.flg_cs_v2.astype(int).values == ent(j.FLG_CS_V2)
for lab, msk in [("cs coincide", cs), ("cs DIFIERE ", ~cs)]:
    s = j[msk]
    b = (s.nodo_final == s.NODO_FINAL)
    print("     %s  n=%6s   nodo coincide %6s = %6.2f%%"
          % (lab, f"{len(s):,}", f"{b.sum():,}", 1e2 * b.mean() if len(s) else 0))
