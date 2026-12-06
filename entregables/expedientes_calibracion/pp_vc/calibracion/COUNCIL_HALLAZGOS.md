# PP VC — Council de puntos ciegos (6 lentes + síntesis)

Veredicto global: **GAP-MATERIAL-ENCONTRADO.** Los parámetros del modelo (λ, ρ, segmentación, timing, 2º factor, AR, saldo, COVID) están bien explorados — el council no aporta ahí. Lo material está en 3 ejes NO tocados: forward-looking (FEN), producción, y el rigor estadístico de las validaciones.

## ALTO — sign-off / material

1. **FEN 2026 costero ACTIVO, invisible.** El modelo no tiene eje geográfico y su único canal forward es el IPC nacional, que no capta un shock de ingreso localizado en la costa. Hay un El Niño en curso (ICEN ~1.98, 796 distritos declarados) y el equipo YA tiene el clasificador FEN + geocoding por distrito. → Cruzar ubigeo de la cartera viva vs los 796 distritos; medir uplift histórico de RD (2017/Yaku 2023); si es material, **overlay MoC geográfico FEN2026** (no un factor macro). *(MRM+Crédito)*

2. **IPC disponibilidad lag0 vs lag1 en producción.** El ft se ajustó con IPC contemporáneo (lag0), pero INEI publica el mes M ~el 1 de M+1. Si el pipeline corre al cierre de M antes de la publicación, en producción solo hay IPC hasta M-1 → la ft desplegada es de facto **lag1**, distinta de la que optimizó R²=0.67. Error sistemático en cada punto de inflexión — justo el giro 1.5%→4.0% que sostiene el 10.25%. *(Datos/prod)*

3. **El piso de ruido (4.4%) es BINOMIAL e ignora la correlación de default (ρ>0).** El piso real de |EC| es MAYOR. Casi todas las comparaciones ("OOT 5.1% < in-sample 6.2%", "nodo-aware 5.1% vs pooled 5.7%", "2º factor 5.1→4.9%") son gaps **por debajo del piso** → indistinguibles del ruido. → Recalcular el piso con la varianza Vasicek; no declarar superioridad si el gap < piso; reetiquetar "OOT mejor que in-sample" como **indistinguible**. *(Econometría)*

4. **HAC maxlags=4 sobre RD con ventanas 12m SOLAPADAS.** El solapamiento induce MA(~11); truncar HAC en 4 sub-estima la varianza ~30-50% y **sobre-estima la significancia** (β panel, ciclo~IPC, funnel: 1793/5241 pasan p<0.05 vs ~262 esperadas). Incoherencia interna (reconocimos el solapamiento para el AR pero no en nuestros propios contrastes). → Recalcular HAC con banda ≥11-13. *(Econometría)*

5. **El OOT 5.1% es un PROMEDIO que esconde un mes severamente anti-conservador (202412 = −16.3%).** El mismo defecto que MRM cazó in-sample (pooled esconde celdas malas) reaparece en el eje TIEMPO del OOT y no se reportó. → Reportar OOT por mes (máx anti-conservador), CUSUM/rachas; investigar si 202412 es estacional. *(Metodología)*

6. **El calce forward V1 se validó SOLO pooled** (cobertura media +2.6%), no por celda → reintroduce en el FORWARD el defecto "pooled esconde anti-conservador". → V1 vs PD por celda con floor forward por celda. *(Metodología)*

7. **Score externo sin contrato/versión + PSI como único semáforo vivo.** pd_raw es externo (Visión Cliente), y el calibrador es función FIJA de su distribución sin pin de versión: si VC re-versiona/re-escala, mapea sobre otro dominio en silencio. La subida pd_raw 10.4→12.6% mientras la RD baja es **el patrón de una re-versión del score**, no necesariamente más riesgo. Con el outcome a ~14m, el **PSI del input es el único monitor vivo** y no está declarado. → Fijar contrato de versión; diagnosticar si la subida es re-versión (comparar distribuciones por añada); gate mensual de PSI. *(Datos+MRM+Red)*

8. **Definición de Default (DoD) no documentada.** target_12m (¿90dpd? materialidad, curas, ventanas) no está en ningún doc, ni se demuestra que coincide con la DoD regulatoria SBS y con la de producción. Requisito de firma. → Documentar y reconciliar la tasa de default vs reporte SBS. *(MRM)*

## MEDIO — reforzar

9. **El 10.25% no está "fundamentado" limpio:** el análogo "IPC 4-6%→RD 10.8% (2021/2023)" es **circular** (esos años SON los de sobre-colocación); apila dos empujes (drift del score + macro) sin netearlos; y se despliega para la cohorte 202607 que EXCLUIMOS por "menor riesgo". → Descomponer el 10.25% (δ/LRA vs λ·ft vs drift score) y validar contra un análogo con inflación alta pero originación NORMAL.
10. **IFRS9 alcance:** un solo sendero macro + λ=1; falta ponderación de escenarios (Jensen: E[PD]≠PD(E[macro]) → ECL sesgado a la baja) y PD lifetime (Stage 2). → Declarar alcance y el puente al motor ECL.
11. **Canal tasa de interés omitido:** IPC y tasa BCRP casi colineales 2021-23 → el β puede capturar el ciclo de TASA, no solo inflación. → Testear tasa; declarar el ft como proxy conjunto si son inseparables.
12. **Panel NO es identificación independiente** (las 5 entidades comparten la inflación nacional); coincidencia β mecánica. → Reetiquetar como "estimación más limpia del mismo ciclo"; SE con Driscoll-Kraay.
13. **Demanda-pull vs oferta:** la inflación 2021-22 fue demanda (con retiros AFP sosteniendo ingreso); un FEN 2026 es oferta/alimentos (erosiona ingreso sin estímulo) → transmite PEOR a default → el modelo podría SUB-predecir. Argumento para MANTENER λ=1.
14. **Estabilidad de celda en producción:** nodo/tipo_ingreso son derivados que cambian por reclasificación → la PD de un obligado salta sin cambio de riesgo. → Congelar el mapa celda→nivel en el FIT, no recomputar mensual.
15. **Cambio de año base INEI:** verificar empalme homogéneo del IPC var12m/MA3 en el rebase (evitar escalón de definición en μ/β).
16. **Caps P05/P95 truncan la senda forward en estrés** → ECL adverso anti-conservador justo en el escenario severo (FEN empujando IPC alimentos). → Sin cap en modo estrés.
17. **Gobernanza de overlays + plan de monitoreo no formalizados** (λ=1 impuesto, floor, MoC judiciales sin política de override; sin umbrales V/A/R, PSI, frecuencia, disparadores de recalibración).
18. **(ρ,λ) posible calibración al resultado:** ρ_raw 0.028 dice sistémico despreciable vs "macro explica 66%" (se contradicen); λ MLE inconsistente entre docs (0.33/0.36/0.68 = no identificado); λ=1 conservador SOLO al alza (en desinflación sub-provisiona). → Conciliar; un solo λ MLE; escenario de desinflación en la tabla.
19. **"0 anti-conservadoras" es NO FALSABLE** (el floor lo garantiza) y |EC| es varianza, no sesgo de nivel; el MoC aditivo COMPONE si la base ya está sesgada alta. → EC CON SIGNO + test direccional; demostrar base centrada antes de sumar MoC; reportar costo de sobre-conservaduría.

## BAJO — vigilar
20. Estabilidad β up-leg vs down-leg (pass-through asimétrico) no testeada.
21. Riesgo político 2026 (elecciones, alivio/condonación de deuda → default estratégico) — overlay de gestión, no modelable.
