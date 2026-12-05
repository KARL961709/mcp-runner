-- ============================================================================
-- h08. RCC por mes en la ventana que leen las altas (m-25 de la primera a
--   m-2 de la ultima), todo el sistema. READ-ONLY. Filas con saldo > 0 por
--   cada condicion de cuenta del Recibido (tabla 4). Busca meses faltantes o
--   saltos de fuente.
-- ============================================================================
WITH
lim AS (
  SELECT
    min(CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR), '%Y%m') - INTERVAL '25' MONTH, '%Y%m') AS INTEGER)) AS desde,
    max(CAST(DATE_FORMAT(DATE_PARSE(CAST(a.codmes AS VARCHAR), '%Y%m') - INTERVAL '2' MONTH, '%Y%m') AS INTEGER)) AS hasta
  FROM d_perm_aws.altas_adm_pp_cdpp_cal a
  WHERE a.flg_ibk = 1
    AND a.flg_pd_raw = 1
),
r AS (
  SELECT
    CAST(codmes AS INTEGER) AS rmes,
    cod_cuenta_rcc,
    saldo,
    cod_clasificacion_deudor
  FROM e_perm_aws.t_fact_report_rcc_rsk
  WHERE CAST(codmes AS INTEGER) >= 201901
)
SELECT
  r.rmes,
  count(*)                                                       AS n_filas,
  sum(CASE WHEN SUBSTR(r.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(r.cod_cuenta_rcc, 4, 3) IN ('302', '925') AND r.saldo > 0 THEN 1 ELSE 0 END)       AS n_cast,
  sum(CASE WHEN ((SUBSTR(r.cod_cuenta_rcc, 1, 2) IN ('14') AND SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('4')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('1405', '1406') AND SUBSTR(r.cod_cuenta_rcc, 7, 2) IN ('19'))) AND r.cod_clasificacion_deudor <> '8' AND r.saldo > 0 THEN 1 ELSE 0 END)         AS n_ref,
  sum(CASE WHEN ((SUBSTR(r.cod_cuenta_rcc, 1, 2) IN ('14') AND SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('3')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('1405', '1406') AND SUBSTR(r.cod_cuenta_rcc, 7, 2) IN ('22'))) AND r.cod_clasificacion_deudor <> '8' AND r.saldo > 0 THEN 1 ELSE 0 END)         AS n_ree,
  sum(CASE WHEN SUBSTR(r.cod_cuenta_rcc, 1, 2) IN ('14') AND SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('6') AND r.cod_clasificacion_deudor <> '8' AND r.saldo > 0 THEN 1 ELSE 0 END)         AS n_jud,
  sum(CASE WHEN ((SUBSTR(r.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(r.cod_cuenta_rcc, 4, 3) IN ('923')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) || '0' || SUBSTR(r.cod_cuenta_rcc, 4, 3) LIKE ('720506')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) = '14' AND SUBSTR(r.cod_cuenta_rcc, 4, 1) IN ('1', '3', '4', '5', '6')) OR (SUBSTR(r.cod_cuenta_rcc, 1, 2) = '81' AND SUBSTR(r.cod_cuenta_rcc, 4, 3) IN ('302', '925'))) AND r.saldo > 0 THEN 1 ELSE 0 END)      AS n_bank
FROM r
CROSS JOIN lim
WHERE r.rmes BETWEEN lim.desde AND lim.hasta
GROUP BY r.rmes
ORDER BY r.rmes
