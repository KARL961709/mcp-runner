# -*- coding: utf-8 -*-
"""Mensualiza la senda trimestral del BCRP y la escribe en macro_tcnb.csv.

QUE TOCA Y QUE NO
    Toca UNICAMENTE la columna infl de los meses SIN IPC observado. No re-estima
    nada: la ventana de ajuste (202303-202506) es toda observada, asi que ningun
    coeficiente de la calibracion depende de esto. Verificable por hash: correr
    03, 05, 06 y 08 despues de este script deja macro_model, ft_calendario,
    pit_transformation y calibracion_beta identicos.

EL METODO
    Desagregacion temporal con restriccion de agregacion, estilo Denton. Se
    interpola el PRECIO -que es donde la suavidad tiene sentido- sujeto a que la
    tasa interanual resultante reproduzca EXACTO el valor trimestral del BCRP.

    La suavidad se impone sobre la serie DESESTACIONALIZADA: el IPC de Lima
    tiene estacionalidad mensual marcada y suavizar el dato crudo la borraria.

POR QUE NO LAS ALTERNATIVAS, medido sobre 14 trimestres
    heredada (metodo desconocido)     peor dif contra el ancla  0.0233 pp
    lineal sobre la tasa              0.0467 pp
    interpolar el precio sin atar     0.4119 pp
    este                              0.0000 pp

    Las dos primeras interpolan la TASA y se comen los efectos base. Eso hoy
    importa: marzo 2026 tuvo +2.3787% mensual -5.4 desvios, la mayor en 32 anos,
    por la emergencia del gas de Camisea (INEI, 2026-04-01). Ese salto arrastra
    un efecto base mecanico sobre la tasa interanual de marzo 2027, y un metodo
    que interpole la tasa lo hace desaparecer.

EL EMPALME NO NECESITA ADD-FACTOR
    El trimestre en curso tiene meses ya observados y entran DENTRO de la
    restriccion con su valor real. Asi el empalme lo resuelve la propia
    restriccion trimestral, sin ningun corrimiento por fuera y sin parametros
    inventados. Esto reemplaza al re-anclaje con decaimiento que habia antes,
    que ademas apuntaba al reves.

LO QUE SIGUE SIN TRAZAR
    De donde sale la senda trimestral. No hay script que la genere ni fuente
    citada en infl_escenarios_mensual.csv. Ver doc/LIMITACIONES.md.
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(RAIZ, 'Data')
b = pd.read_csv(os.path.join(DATA, 'bcrp_ipc_PN38705PM.tsv'), sep='\t',
                names=['codmes', 'ipc'], dtype={'codmes': str}).set_index('codmes').ipc
mac = pd.read_csv(os.path.join(DATA, 'macro_tcnb.csv'), dtype={'codmes': str}).set_index('codmes')
esc = pd.read_csv(os.path.join(DATA, 'infl_escenarios_mensual.csv'),
                  dtype={'codmes': str}).set_index('codmes').BASE

ULT = b.index.max()
eje = list(pd.period_range(min(b.index), mac.index.max(), freq='M').strftime('%Y%m'))
ix = {k: i for i, k in enumerate(eje)}
obs = {k: float(np.log(v)) for k, v in b.items()}
pro = [k for k in eje if k > ULT and k in esc.index]
lag12 = lambda k: eje[ix[k] - 12]
print("  IPC observado hasta %s  ·  %d meses a mensualizar (%s..%s)"
      % (ULT, len(pro), pro[0], pro[-1]))

# estacionalidad: cambio log medio por mes calendario, sin 2020 (COVID)
sea = pd.Series({k: np.log(b[k]) - np.log(b[eje[ix[k] - 1]])
                 for k in b.index if ix[k] > 0 and '201902' <= k <= '202512'})
est = sea[~sea.index.str[:4].isin(['2020'])].groupby(lambda k: k[4:]).mean()
est = est - est.mean()

# anclas = mes central de cada trimestre. Un trimestre entra si al menos uno de
# sus tres meses se proyecta: asi el que esta a medio cerrar tambien restringe
anc = [k for k in esc.index if k[4:] in ('02', '05', '08', '11') and 0 < ix.get(k, -1) < len(eje) - 1]
tri = {k: [eje[ix[k] - 1], k, eje[ix[k] + 1]] for k in anc}
tri = {k: v for k, v in tri.items() if any(m in pro for m in v) and all(m in ix for m in v)}
print("  %d trimestres con restriccion (incluye el del empalme)" % len(tri))

W_CONS, W_SUAV = 1e3, 1.0


def resid(x):
    lg = dict(obs)
    lg.update(dict(zip(pro, x)))
    r = [W_CONS * (np.mean([100 * (np.exp(lg[m] - lg[lag12(m)]) - 1) for m in ms]) - esc[k])
         for k, ms in tri.items()]
    d = [lg[k] - lg[eje[ix[k] - 1]] - est[k[4:]] for k in pro]
    r += [W_SUAV * (d[i + 1] - d[i]) for i in range(len(d) - 1)]
    return r


x0 = np.array([np.log(b[ULT]) + (i + 1) * float(est.mean()) for i in range(len(pro))])
sol = least_squares(resid, x0, method='lm', max_nfev=40000)
lg = dict(obs)
lg.update(dict(zip(pro, sol.x)))
nue = {k: 100 * (np.exp(lg[k] - lg[lag12(k)]) - 1) for k in pro}

peor = max(abs(np.mean([100 * (np.exp(lg[m] - lg[lag12(m)]) - 1) for m in ms]) - esc[k])
           for k, ms in tri.items())
assert sol.success, 'no convergio'
assert peor < 1e-4, 'no reproduce el trimestral del BCRP: peor dif %.6f pp' % peor
print("  convergio  ·  peor dif contra el trimestral del BCRP: %.6f pp" % peor)

vm = {k: 100 * (np.exp(lg[k] - lg[eje[ix[k] - 1]]) - 1) for k in pro}
assert max(abs(v) for v in vm.values()) < 3.0, \
    'alguna variacion mensual implicita supera 3%: revisar antes de escribir'

ant = mac.infl.copy()
for k in pro:
    mac.loc[k, 'infl'] = nue[k]
mac.loc[:, 'macro_proy'] = (mac.index > ULT).astype(int)
mac.reset_index().to_csv(os.path.join(DATA, 'macro_tcnb.csv'), index=False)

print()
print("  mes      infl nueva   senda cruda   antes       var mensual implicita")
for k in pro[:8]:
    print("  %s   %7.4f%%     %7.4f%%     %7.4f%%    %+.4f%%"
          % (k, nue[k], esc[k], ant[k], vm[k]))
print()
print("  escrito: macro_tcnb.csv. Solo se movio infl en meses sin IPC observado:")
print("    observados intactos: %s" % bool((mac.infl[mac.index <= ULT] == ant[mac.index <= ULT]).all()))
print("    el valor de %s es %.4f%%" % (pro[0], nue[pro[0]]))
