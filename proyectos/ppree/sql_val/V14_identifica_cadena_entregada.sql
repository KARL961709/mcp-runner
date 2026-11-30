-- ============================================================================
-- V14. QUE CALIBRACION LLEVA t_agg_comppree_rsk_v2. READ-ONLY, un statement, agregado.
--
--   V13 dio la estructura y resulto mejor de lo esperado: la tabla guarda las TRES
--   variantes de PD (prob_modelo_cal, _smacro, _freeze) y ADEMAS el f_t de cada una
--   (ft, ft_freeze). Con eso la cadena se identifica sin reproducir la macro: el f_t
--   no hay que adivinarlo, esta escrito.
--
--   LAS TRES CANDIDATAS Y COMO SE SEPARAN
--     V1          BetaCal por celda + Vasicek con rho UNICO 0.0380301160
--     V2-ACTUAL   Platt POR CELDA  + rho por celda
--     V2-MEJOR    Platt COMUN      + rho por celda, delta por celda
--
--     I1  el corrimiento de macro en probit, por celda. Es shift = lambda*ft/sqrt(1-rho),
--         y como ft esta guardado se despeja rho = 1 - (ft/shift)^2.
--           rho IGUAL en las dos celdas  -> V1
--           rho distinto                 -> alguna V2, y se compara contra
--                                           0.0798684281 (DEP) / 0.0703538613 (NO DEP)
--     I2  la pendiente del calibrador. Se reconstruye pcal invirtiendo la cadena con
--         los rho y delta de V2-MEJOR y se ajusta logit(pcal) = a*logit(p) + b por
--         minimos cuadrados con agregados puros (sin regr_slope, para no depender del
--         motor). Si la cadena ES V2-MEJOR, a debe salir 0.8010340076 y b
--         -2.1828446667 en LAS DOS celdas.
--           a igual en las dos      -> Platt COMUN
--           a distinto por celda    -> Platt POR CELDA (o BetaCal)
--     I3  curvatura. Platt es EXACTAMENTE lineal en logit, BetaCal no. Se parte el
--         rango en dos por logit(p) = -2.5 y se ajusta la pendiente en cada mitad.
--           misma pendiente en las dos mitades  -> Platt
--           pendientes distintas                -> BetaCal (el residuo del 135 fue 2.6e-1)
--
--   FIRMAS ESPERADAS. Simuladas antes de escribir la query, con las tres cadenas
--   corridas hacia adelante sobre 40,000 pd y despues invertidas con esta misma
--   logica. Asi el resultado se lee sin volver a preguntar:
--
--     cadena      shift DEP / NO DEP     rho implicito        a recuperado
--     V1          -0.0277 / -0.0277      -24.29 (absurdo)     1.081 / 0.946
--                 NEGATIVO e IGUAL       la formula no aplica  y con CURVATURA
--     V2-ACTUAL   +0.1452 / +0.1444      0.079868 / 0.070354  0.865 / 0.767
--                 positivo y DISTINTO    exactos              DISTINTOS entre celdas
--     V2-MEJOR    +0.1452 / +0.1444      0.079868 / 0.070354  0.80103401 / 0.80103401
--                 positivo y DISTINTO    exactos              IGUALES, y exactos
--
--   El signo del shift separa V1 de las V2 de un golpe: V1 entra como -sqrt(rho)*f_t,
--   asi que con f_t positivo el corrimiento es NEGATIVO y ademas igual en las dos
--   celdas porque su rho es unico. Y entre las dos V2 decide I2: si a sale
--   0.8010340076 y b -2.1828446667 en LAS DOS celdas, la tabla entregada es V2-MEJOR
--   parametro por parametro, porque la reconstruccion usa justamente sus rho y delta.
--
--   SE CORRE SOBRE UN SOLO MES (el ultimo), que alcanza para identificar la cadena y
--   evita barrer los 4.77 millones de filas de todos los meses. Dentro de un mes el
--   f_t es constante, que es justo lo que I1 necesita.
--
--   SE EXCLUYEN LAS FILAS RECORTADAS. El piso de PD y el techo sacan a la fila de la
--   curva, asi que una PD en 0.0005 o en 0.9999 no sirve para identificar nada. El
--   filtro deja fuera todo lo que este pegado a los bordes.
--
--   I0 va primero y mide el dominio EXACTO de trf_tipo_ingreso: el CASE de abajo
--   compara contra 'DEP' y hay que ver con que literal, con que largo y sin espacios.
-- ============================================================================
WITH ult AS (
  SELECT MAX(CAST(cod_mes AS VARCHAR)) AS cm
  FROM d_perm_aws.t_agg_comppree_rsk_v2
),
cel AS (
  SELECT COALESCE(a.trf_tipo_ingreso, 'NULO') AS valor,
         COUNT(*) AS n,
         MIN(LENGTH(COALESCE(a.trf_tipo_ingreso, ''))) AS len_min,
         MIN(LENGTH(TRIM(COALESCE(a.trf_tipo_ingreso, '')))) AS len_trim
  FROM d_perm_aws.t_agg_comppree_rsk_v2 a
  CROSS JOIN ult u
  WHERE CAST(a.cod_mes AS VARCHAR) = u.cm
  GROUP BY COALESCE(a.trf_tipo_ingreso, 'NULO')
),
b AS (
  SELECT UPPER(TRIM(COALESCE(a.trf_tipo_ingreso, ''))) AS celda,
         CAST(a.prob_modelo AS DOUBLE) AS p,
         CAST(a.prob_modelo_cal AS DOUBLE) AS pv,
         CAST(a.prob_modelo_cal_smacro AS DOUBLE) AS ps,
         CAST(a.prob_modelo_cal_freeze AS DOUBLE) AS pz,
         CAST(a.ft AS DOUBLE) AS ft,
         CAST(a.ft_freeze AS DOUBLE) AS ftz
  FROM d_perm_aws.t_agg_comppree_rsk_v2 a
  CROSS JOIN ult u
  WHERE CAST(a.cod_mes AS VARCHAR) = u.cm
    AND a.prob_modelo      > 0.000001 AND a.prob_modelo      < 0.999999
    AND a.prob_modelo_cal  > 0.000600 AND a.prob_modelo_cal  < 0.999800
    AND a.prob_modelo_cal_smacro > 0.000600 AND a.prob_modelo_cal_smacro < 0.999800
    AND a.prob_modelo_cal_freeze > 0.000600 AND a.prob_modelo_cal_freeze < 0.999800
    AND a.ft IS NOT NULL AND a.ft_freeze IS NOT NULL
),
w AS (
  SELECT celda, p, ft, ftz,
         inverse_normal_cdf(0.0, 1.0, pv) - inverse_normal_cdf(0.0, 1.0, ps) AS sh_viv,
         inverse_normal_cdf(0.0, 1.0, pz) - inverse_normal_cdf(0.0, 1.0, ps) AS sh_frz,
         inverse_normal_cdf(0.0, 1.0, ps)
           * CASE WHEN celda = 'DEP' THEN sqrt(1.0 - 0.0798684281)
                  ELSE sqrt(1.0 - 0.0703538613) END
           - CASE WHEN celda = 'DEP' THEN 0.0185228999 ELSE 0.0872494825 END AS zc,
         ln(p / (1.0 - p)) AS x
  FROM b
),
v AS (
  SELECT celda, x, ft, ftz, sh_viv, sh_frz,
         ln(normal_cdf(0.0, 1.0, zc) / (1.0 - normal_cdf(0.0, 1.0, zc))) AS y,
         CASE WHEN x < -2.5 THEN 'cola baja' ELSE 'cuerpo alto' END AS mitad
  FROM w
  WHERE normal_cdf(0.0, 1.0, zc) > 1e-12
    AND normal_cdf(0.0, 1.0, zc) < 1.0 - 1e-12
),
i1 AS (
  SELECT celda, COUNT(*) AS n,
         AVG(ft) AS ft, AVG(ftz) AS ftz,
         AVG(sh_viv) AS sh_viv, STDDEV_POP(sh_viv) AS sd_viv,
         AVG(sh_frz) AS sh_frz
  FROM v
  GROUP BY celda
),
i2 AS (
  SELECT celda, 'TODO el rango' AS tramo, COUNT(*) AS n,
         AVG(x) AS mx, AVG(y) AS my, AVG(x * x) AS mxx, AVG(x * y) AS mxy
  FROM v
  GROUP BY celda
  UNION ALL
  SELECT celda, mitad, COUNT(*),
         AVG(x), AVG(y), AVG(x * x), AVG(x * y)
  FROM v
  GROUP BY celda, mitad
)
SELECT CONCAT('I0 celda [', c.valor, ']') AS bloque,
       CAST(c.n AS VARCHAR) AS n,
       CONCAT('largo ', CAST(c.len_min AS VARCHAR), ' trim ',
              CAST(c.len_trim AS VARCHAR)) AS magnitud,
       CASE WHEN c.len_min <> c.len_trim THEN 'ATENCION tiene espacios' ELSE 'dominio' END
         AS lectura
FROM cel c
UNION ALL
SELECT CONCAT('I1 macro ', k.celda), CAST(k.n AS VARCHAR),
       CONCAT('ft ', CAST(ROUND(k.ft, 10) AS VARCHAR),
              '  shift ', CAST(ROUND(k.sh_viv, 10) AS VARCHAR),
              ' (sd ', CAST(ROUND(k.sd_viv, 12) AS VARCHAR), ')',
              '  rho implicito ',
              COALESCE(CAST(ROUND(1.0 - POWER(k.ft / NULLIF(k.sh_viv, 0), 2), 10) AS VARCHAR), 'sin dato'),
              '  ft_freeze ', CAST(ROUND(k.ftz, 10) AS VARCHAR),
              '  shift_freeze ', CAST(ROUND(k.sh_frz, 10) AS VARCHAR)),
       CONCAT('V2-MEJOR espera rho ',
              CASE WHEN k.celda = 'DEP' THEN '0.0798684281' ELSE '0.0703538613' END)
FROM i1 k
UNION ALL
SELECT CONCAT('I2 platt ', j.celda, ' ', j.tramo), CAST(j.n AS VARCHAR),
       CONCAT('a ', CAST(ROUND((j.mxy - j.mx * j.my) / (j.mxx - j.mx * j.mx), 10) AS VARCHAR),
              '  b ', CAST(ROUND(j.my - ((j.mxy - j.mx * j.my) / (j.mxx - j.mx * j.mx))
                                 * j.mx, 10) AS VARCHAR)),
       'V2-MEJOR espera a 0.8010340076 y b -2.1828446667 en LAS DOS celdas'
FROM i2 j
ORDER BY 1
