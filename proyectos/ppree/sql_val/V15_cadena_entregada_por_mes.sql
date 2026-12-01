-- ============================================================================
-- V15. LA CADENA DE t_agg_comppree_rsk_v2 MES A MES. READ-ONLY, agregado.
--   V14 identifico V2-MEJOR solo en el ULTIMO mes. Una tabla se puede poblar en
--   oleadas y quedar mixta por mes: esto repite la identificacion en CADA cod_mes.
--   Por mes y celda: rho despejado del corrimiento de macro (rho = 1 - (ft/shift)^2),
--   y la recta logit(pcal) = a*logit(p) + b reconstruyendo pcal con los rho y delta
--   del SQL (rho a 6 decimales, que es lo que la tabla lleva: asi a y b salen exactos).
--   V2-MEJOR espera a = 0.8010340076 y b = -2.1828446667 en las dos celdas,
--   rho 0.079868 / 0.070354, y ft_freeze constante en todos los meses.
--   Se excluyen las filas recortadas por piso o techo. ft_rango_en_mes debe ser 0:
--   el factor de ciclo es comun a todas las filas de un mes.
-- ============================================================================
WITH b AS (
  SELECT CAST(a.cod_mes AS VARCHAR) AS cm,
         UPPER(TRIM(COALESCE(a.trf_tipo_ingreso, ''))) AS celda,
         CAST(a.prob_modelo AS DOUBLE) AS p,
         CAST(a.prob_modelo_cal AS DOUBLE) AS pv,
         CAST(a.prob_modelo_cal_smacro AS DOUBLE) AS ps,
         CAST(a.ft AS DOUBLE) AS ft,
         CAST(a.ft_freeze AS DOUBLE) AS ftz
  FROM d_perm_aws.t_agg_comppree_rsk_v2 a
  WHERE a.prob_modelo > 0.000001 AND a.prob_modelo < 0.999999
    AND a.prob_modelo_cal > 0.0006 AND a.prob_modelo_cal < 0.9998
    AND a.prob_modelo_cal_smacro > 0.0006 AND a.prob_modelo_cal_smacro < 0.9998
    AND a.ft IS NOT NULL
),
w AS (
  SELECT cm, celda, ft, ftz,
         inverse_normal_cdf(0.0, 1.0, pv) - inverse_normal_cdf(0.0, 1.0, ps) AS sh,
         ln(p / (1.0 - p)) AS x,
         inverse_normal_cdf(0.0, 1.0, ps)
           * CASE WHEN celda = 'DEP' THEN sqrt(1.0 - 0.079868) ELSE sqrt(1.0 - 0.070354) END
           - CASE WHEN celda = 'DEP' THEN 0.0185228999 ELSE 0.0872494825 END AS zc
  FROM b
),
v AS (
  SELECT cm, celda, ft, ftz, sh, x,
         ln(normal_cdf(0.0, 1.0, zc) / (1.0 - normal_cdf(0.0, 1.0, zc))) AS y
  FROM w
  WHERE normal_cdf(0.0, 1.0, zc) > 1e-12 AND normal_cdf(0.0, 1.0, zc) < 1.0 - 1e-12
),
k AS (
  SELECT cm, celda, COUNT(*) AS n,
         AVG(ft) AS ft, MIN(ft) AS ft_min, MAX(ft) AS ft_max,
         AVG(ftz) AS ftz, MIN(ftz) AS ftz_min, MAX(ftz) AS ftz_max,
         AVG(sh) AS sh,
         AVG(x) AS mx, AVG(y) AS my, AVG(x * x) AS mxx, AVG(x * y) AS mxy
  FROM v
  GROUP BY cm, celda
),
r AS (
  SELECT cm, celda, n, ft, ft_min, ft_max, ftz, ftz_min, ftz_max,
         (mxy - mx * my) / NULLIF(mxx - mx * mx, 0) AS a,
         my - ((mxy - mx * my) / NULLIF(mxx - mx * mx, 0)) * mx AS b,
         1.0 - POWER(ft / NULLIF(sh, 0), 2) AS rho
  FROM k
),
t AS (
  SELECT CAST(cod_mes AS VARCHAR) AS cm, COUNT(*) AS n_tot,
         SUM(CASE WHEN UPPER(TRIM(COALESCE(trf_tipo_ingreso, ''))) = 'DEP' THEN 1 ELSE 0 END) AS n_dep
  FROM d_perm_aws.t_agg_comppree_rsk_v2
  GROUP BY CAST(cod_mes AS VARCHAR)
)
SELECT t.cm AS cod_mes,
       t.n_tot AS n,
       ROUND(100.0 * t.n_dep / t.n_tot, 2) AS pct_dep,
       ROUND(d.ft, 10) AS ft,
       ROUND(d.ftz, 10) AS ft_freeze,
       ROUND(GREATEST(d.ft_max - d.ft_min, n.ft_max - n.ft_min,
                      d.ftz_max - d.ftz_min, n.ftz_max - n.ftz_min), 12) AS ft_rango_en_mes,
       ROUND(d.a, 8) AS a_dep, ROUND(n.a, 8) AS a_nodep,
       ROUND(d.b, 8) AS b_dep, ROUND(n.b, 8) AS b_nodep,
       ROUND(d.rho, 6) AS rho_dep, ROUND(n.rho, 6) AS rho_nodep,
       CASE WHEN abs(d.a - 0.8010340076) < 1e-6 AND abs(n.a - 0.8010340076) < 1e-6
             AND abs(d.b + 2.1828446667) < 1e-6 AND abs(n.b + 2.1828446667) < 1e-6
             AND abs(d.rho - 0.079868) < 1e-5 AND abs(n.rho - 0.070354) < 1e-5
            THEN 'V2-MEJOR' ELSE 'REVISAR' END AS veredicto
FROM t
LEFT JOIN r d ON d.cm = t.cm AND d.celda = 'DEP'
LEFT JOIN r n ON n.cm = t.cm AND n.celda = 'NO DEP'
ORDER BY 1
