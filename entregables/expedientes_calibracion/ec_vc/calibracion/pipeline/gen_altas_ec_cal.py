# -*- coding: utf-8 -*-
"""Deploy: altas_ec_cal = ESPEJO de ds_ec_cdd_cal (sub_producto='EC') + PD calibrada (SINGLE MODEL).
Cadena PIT inline: pd_raw -> platt(logit/sigmoid) -> probit -> +delta(celda ti,nodo, fallback global)
-> +lambda*ft -> /sqrt(1-rho) -> Phi = prob_modelo_cal (PRE-MoC, SIN MoC). puntuacion=round(1000*(1-prob)).
pd_cal SOLO donde pd_raw. flg_clean=1 todos (sin dirty). 1 CTAS, coefs inline. + QA."""
import os, json, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = r'C:\Users\CARLOS\mcp-runner\proyectos\ecvc\sql_deploy'
TBL = 'disc_model_owner.altas_ec_cal'
DS = 'disc_model_owner.ds_ec_cdd_cal'
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; DGLOB = co['delta_global']; CAL = co['calibrador']
assert CAL['tipo'] == 'platt', 'este generador es para platt'
A = '%.10f' % CAL['A']; B = '%.10f' % CAL['B']
SR = '%.10f' % g['sqrt_1_rho']; LAM = '%.6f' % g['lambda_desplegado']; EPS = 1e-6
cel = pd.read_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv'))
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str})
ovj = json.load(open(os.path.join(ROOT, 'outputs/json/overlay_nodo2.json')))
OVCUT = ovj['cutoff_codmes']; OVW = ovj['w']
MIRROR = ['tip_doc', 'key_value', 'cod_instit_financiera', 'flg_ibk', 'sub_producto', 'tipo_ingreso', 'nodo',
          'pd_raw', 'flg_pd_raw', 'flg_calib', 'flg_clean'] + ['target_%02dm' % m for m in range(1, 13)]


def vals(df, fmt):
    return ',\n'.join('    ' + fmt(r, i == 0) for i, (_, r) in enumerate(df.iterrows()))


CEL = vals(cel, lambda r, c: ("(CAST('%s|%s' AS varchar), CAST(%.10f AS double))" % (r.tipo_ingreso, r.nodo, r.delta)) if c else ("('%s|%s', %.10f)" % (r.tipo_ingreso, r.nodo, r.delta)))
FT = vals(ftm, lambda r, c: ("(CAST('%s' AS varchar), CAST(%.10f AS double))" % (r.codmes, r.ft)) if c else ("('%s', %.10f)" % (r.codmes, r.ft)))
_ovitems = list(ovj['overlay'].items())
OV = ',\n'.join(('    ' + (("(CAST('%s' AS varchar), CAST(%.10f AS double))" % (ak, v)) if i == 0 else ("('%s', %.10f)" % (ak, v)))) for i, (ak, v) in enumerate(_ovitems))
MIR = ',\n    '.join('a.%s' % c for c in MIRROR)

QUERY = f"""WITH
coef_celda(ak, delta) AS (VALUES
{CEL}
),
coef_ft(codmes, ft) AS (VALUES
{FT}
),
coef_overlay(ak, ov) AS (VALUES
{OV}
),
base AS (
  SELECT {', '.join(MIRROR)}, codmes,
         greatest(least(CAST(pd_raw AS double), 1 - {EPS}), {EPS}) AS p
  FROM {DS}
  WHERE sub_producto = 'EC'
),
cal AS (
  SELECT b.*, 1.0 / (1.0 + exp(-({A} * ln(b.p / (1 - b.p)) + {B}))) AS pcal
  FROM base b
),
anch AS (
  SELECT c.*,
    COALESCE(cc.delta, {DGLOB:.10f})
      + CASE WHEN c.nodo = 'NODO 2' AND c.codmes >= '{OVCUT}' THEN COALESCE(ov.ov, 0.0) ELSE 0.0 END AS delta,
    COALESCE(ft.ft, 0.0) AS ftv
  FROM cal c
  LEFT JOIN coef_celda cc ON cc.ak = c.tipo_ingreso || '|' || c.nodo
  LEFT JOIN coef_overlay ov ON ov.ak = c.tipo_ingreso || '|' || c.nodo
  LEFT JOIN coef_ft ft ON ft.codmes = c.codmes
),
scored AS (
  SELECT a.*,
    CASE WHEN a.pd_raw IS NULL THEN NULL ELSE
      normal_cdf(0, 1, (inverse_normal_cdf(0, 1, greatest(least(a.pcal, 1 - {EPS}), {EPS})) + a.delta + {LAM} * a.ftv) / {SR}) END AS prob_c
  FROM anch a
)
SELECT
    {MIR},
    a.prob_c AS prob_modelo_cal,
    CASE WHEN a.prob_c IS NULL THEN NULL ELSE CAST(round(1000.0 * (1 - a.prob_c)) AS integer) END AS puntuacion_modelo_cal,
    a.codmes
FROM scored a"""

os.makedirs(RUN, exist_ok=True)
open(os.path.join(RUN, 'a00_drop.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"-- a00. DROP altas_ec_cal. Vaciar <S3_DATOS>/altas_ec_cal/ antes de re-crear.\nDROP TABLE IF EXISTS {TBL}")
open(os.path.join(RUN, 'a01_create.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- ============================================================================
-- a01. CREATE altas_ec_cal = espejo ds_ec_cdd_cal (sub_producto='EC') + PD calibrada (SINGLE MODEL).
--      calib=platt A={CAL['A']:.6f} B={CAL['B']:.6f} lambda={g['lambda_desplegado']} rho={g['rho']}. SIN MoC (PD calibrada pura PIT).
--      LRA = regimen actual (202311-202507). macro ft/beta REUSADA de TC (EC IBK-only). pd_cal solo si pd_raw no null.
--      OVERLAY forward-only NODO 2 (w={OVW}, desde codmes>={OVCUT}): corrige sesgo backtest +30pct. maduro y N1/N3 intactos.
-- ============================================================================
CREATE TABLE {TBL}
WITH (format = 'PARQUET', write_compression = 'SNAPPY', partitioned_by = ARRAY['codmes'],
      external_location = '<S3_DATOS>/altas_ec_cal/') AS
{QUERY}""")
open(os.path.join(RUN, 'a97_calce_pdrd.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a97. Calce PD calibrada vs RD (target_12m) - IBK EC maduro 202311-202507. Debe reproducir el ancla (~0.0772).
SELECT COUNT(*) AS n, ROUND(AVG(prob_modelo_cal), 5) AS pd_cal, ROUND(AVG(CAST(target_12m AS double)), 5) AS rd
FROM {TBL}
WHERE flg_ibk = 1 AND codmes BETWEEN '202311' AND '202507' AND target_12m IS NOT NULL""")
open(os.path.join(RUN, 'a98_perfil.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a98. Perfil por codmes: nulls pd_raw vs pd_cal deben coincidir. media pd_cal.
SELECT codmes, COUNT(*) AS n,
  SUM(CASE WHEN pd_raw IS NULL THEN 1 ELSE 0 END) AS pd_raw_null,
  SUM(CASE WHEN prob_modelo_cal IS NULL THEN 1 ELSE 0 END) AS pd_cal_null,
  ROUND(AVG(prob_modelo_cal), 5) AS pd_cal
FROM {TBL}
GROUP BY codmes ORDER BY codmes""")
open(os.path.join(RUN, 'a99_dedup_check.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a99. DEDUP: 0 filas = grano unico (codmes, tip_doc, key_value) dentro de sub_producto='EC'.
SELECT codmes, tip_doc, key_value, COUNT(*) AS n
FROM {TBL}
GROUP BY codmes, tip_doc, key_value HAVING COUNT(*) > 1 LIMIT 20""")

assert ';' not in QUERY and QUERY.count('(') == QUERY.count(')') and QUERY.isascii()
print('OK deploy EC: a00 drop + a01 create + a97/a98/a99 QA en sql_deploy | platt A=%.5f B=%.5f | cel=%d ft=%d' % (CAL['A'], CAL['B'], len(cel), len(ftm)))
print('espejo %d cols + prob_modelo_cal + puntuacion_modelo_cal (single, sub_producto=EC)' % (len(MIRROR) + 1))
