# Calibración PD — Admisión TC No Bancarizado

Adaptación del pipeline de **Comportamental PP Reenganche**. Corre completo: 14 pasos.
Dos pasos se reescribieron para este producto (01 y 03) y tres defectos estructurales
del original se corrigieron; el resto de la cadena no se tocó.

---

## Cómo se ejecuta

```
cd Programas
python Ejecutar.py
```

| opción | efecto |
|---|---|
| `--sin-reportes` | corre la cadena sin generar los Excel |
| `--sin-macro` | omite la selección de variable macro |
| `--hasta 06` | corta después del paso indicado |

---

## Estado

```
FLUJO COMPLETO — 14 pasos en ~41s
```

### Alineación de la PD entregada

```
tramo                     n        PD_pit   PD_ttc_adj   RD obs      EC
Z1 completo 2303-2506  103,656    9.5504%    9.3719%   10.7780%   -11.39%  ámbar
pre  2303-2410          83,308   10.3693%    9.9560%   12.0277%   -13.79%  ámbar
RÉGIMEN 2411-2506       20,348    6.1977%    6.9801%    5.6615%    +9.47%  verde

backtest trimestral del régimen
  2024Q4  EC  +2.56%  verde     2025Q1  EC  +7.98%  verde     2025Q2  EC +17.70%  ámbar
```

El régimen vigente es lo que hay que acertar y queda **verde, del lado conservador**.
Los tramos previos salen ámbar porque el ancla está definida a la composición de hoy y
esos meses tenían otra: no es desalineación, es la consecuencia declarada del ancla.

---

## Las tres decisiones que definen esta calibración

### 1. El ancla se estandariza a la mezcla de score actual

```
LRA cruda (mediana 53 meses)                    11.6425%
LRA estandarizada a la mezcla de 202411+         6.9834%      −466 bps
  N1 4.0286%   N2 5.3107%   N3 9.1833%
  coherencia nodos↔global                          −0.9 bps   (cruda: −129.6 bps)
```

De la caída de 7.11 pp de la RD entre el régimen previo y el vigente, **el 60 % es mezcla**
—el decil 10 pasó de 11.5 % a 4.8 % de la composición— y el 40 % es riesgo a score
constante. El 60 % ya lo captura la PD sola, así que anclar a la LRA cruda **deshace la
mejora de admisión que el banco consiguió**.

La ventana arranca en 202303 porque el score no existe antes: los 49 meses previos no son
comparables en la dimensión que decide. Se excluye 202307–202310 (apretón transitorio).

### 2. El ciclo se identifica en un panel de 5 entidades, no sobre IBK

```
panel 5 entidades × 71 meses = 355 celdas, 1,626,885 registros
ciclo común (efectos de tiempo con efectos fijos de entidad): sd 0.158
macro contra ese ciclo:  b=+0.0601  p=3.5e-11  ΔR²=+0.333  mitades +0.0666 / +0.0344
carga de IBK sobre el ciclo:  +0.7284  (p=8.8e-10)
```

Sobre una sola entidad no se identifica nada: IBK mezcla ciclo con su propia política de
admisión y **toda regresión en niveles sale espuria** — las dos mitades dan signo opuesto
mientras el ajuste completo da significativo.

La variable es **inflación (var 12m del IPC), contemporánea**. Los rezagos cambian de signo
entre mitades; los adelantos mejoran algo el panel pero empeoran IBK de forma monótona
(el MAE fuera de muestra pasa de 69.6 a 116.6 bps entre k=0 y k=4). Se eligió sobre
expectativa de inflación —correlacionan 0.970 y empatan fuera de muestra— porque **tiene
proyección por escenario hasta 2029** y la expectativa no.

**Se descartó el desempleo** pese a ganar por p-valor en toda prueba ingenua: signo
invertido, y en el panel largo cambia de signo entre mitades. Medía la reacción de admisión
de los bancos, no riesgo — el volumen admitido explica la mora con +0.408 (p=1.8e-19).

### 3. Los dos escalones se fechan por corte de volumen

```
transitorio 202307-202310   IBK −7.8 pp y vol −49%, pero el resto también cae (−2.7 pp, vol −33%)
permanente  202411          IBK corta 38% de volumen mientras el mercado crece 36%,
                            las RD van en direcciones opuestas, y el Gini de IBK cae
                            0.544 → 0.375 sin que el del resto se mueva
```

---

## Los defectos que se corrigieron

| dónde | qué era | efecto medido |
|---|---|---|
| `03:111` | un `* 0` anulaba el centrado del ft de Z2 | el ft de Z2 quedaba 2.83 unidades probit fuera de escala; el cap lo tapaba |
| `06` `apply_vasicek` | filtraba NaN en silencio y salía 0 | 36,550 de 39,642 filas de Z2 sin PD, con "FLUJO COMPLETO" impreso |
| `06` `objective` | `nodo_final` no estaba en la función objetivo | el paso 04 anclaba a ±0 bps por nodo y el 06 lo rompía a +99 / +128 / +227 |
| `03` ft exportado | el factor de PD entraba al ft | doble conteo: el score ya baja el TTC −32.4 %, y el ft lo bajaba otros −0.206 probit |
| `06` ventana de anclaje | el ancla se imponía sobre todo Z1 | la composición entraba dos veces; el régimen quedaba 28 % bajo su propio ancla |
| `Ejecutar.py` | el preflight exigía el parquet prohibido | y no verificaba ninguno de los que sí se leen |

Los dos últimos aparecieron al correr esta calibración: con el ancla cruda quedaban
enmascarados. Juntos movían el régimen vigente de **−44.65 % a +9.47 %** de EC.

---

## Qué hay en cada carpeta

| carpeta | contenido |
|---|---|
| `Data/fuente/` | **datos madre** — ver `MANIFIESTO.md`, tiene las 25 entidades |
| `Data/` | `master_tcnb_v2.parquet`, `macro_tcnb.csv`, `panel_rd_entidad.csv`, escenarios |
| `Programas/pipeline/` | los 12 pasos. **01 y 03 reescritos**, 06 con tres correcciones |
| `Programas/src/` | módulos compartidos; `config.py` lleva toda la parametrización |
| `Programas/reportes/` | generadores de Excel, separados de la cadena a propósito |
| `Resultados/` | json, csv, parquets, charts y `_log_*.txt` de cada paso |

**Ojo con el maestro**: `master_tcnb_v2.parquet` tiene **solo IBK**. El filtro lo aplica el
script que arma el parquet, no el SQL. Para cualquier comparativo entre bancos hay que ir a
`Data/fuente/master/`, que trae las 25 entidades.

---

## Lo que queda abierto

**El residuo a score constante (−217 bps).** El score sigue ordenando pero su apertura cayó
de 39x a 16x entre deciles extremos, y eso no es ciclo: IBK mejoró mientras el mercado
empeoraba 1.84 pp. Es deterioro del modelo y decide si el ancla debe seguir bajando.

**La macro se sostiene sobre dos episodios.** Pasa en la muestra completa con los dos
criterios, pero falla sin 2020 y sobre 2022+. Va documentada con esa sensibilidad y en
monitoreo, no como relación estructural establecida.

**Los escenarios casi no se separan**: 27 bps entre base y pesimista en el punto de máxima
diferencia. Sirve para el perfil temporal; **no sirve como stress testing**. Un stress con
separación real hay que construirlo por otra vía.

**N1 queda conservador** en el régimen (PD 3.60 % contra un IC95 de [2.26 %, 3.20 %]) sobre
124 malos. N3 también, más leve. N2 cae dentro del intervalo.

**Dos firmas no verificables con lo entregado**: `id_hash` está hasheado por entidad, así
que el target Visión Cliente no se puede reconstruir; y la edad no viaja en el maestro, así
que el corte 21-50 contra 21-75 no se puede cerrar.
