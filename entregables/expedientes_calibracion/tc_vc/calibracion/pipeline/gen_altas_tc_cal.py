# -*- coding: utf-8 -*-
"""Deploy: altas_adm_tcbank_cal = ESPEJO de ds_adm_tcbank_cal + PD calibrada (SINGLE MODEL).
Cadena PIT inline: pd_raw -> isotonica(range-join+interp) -> probit -> +delta (dirty=overlay;
clean=celda ti,nodo con fallback global) -> +lambda*ft -> /sqrt(1-rho) -> Phi = prob_modelo_cal (PRE-MoC).
puntuacion = round(1000*(1-prob)). pd_cal SOLO donde pd_raw no null. 1 CTAS, coefs inline. + QA."""
import os, json, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = r'C:\Users\CARLOS\mcp-runner\proyectos\tcvc\sql_deploy'
TBL = 'disc_model_owner.altas_adm_tcbank_cal'
DS = 'disc_model_owner.ds_adm_tcbank_cal'
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; DGLOB = co['delta_global']; DIRTY = co['dirty']['delta']
OV = co['dirty_overlay_regimen']; OV_NODO = OV['nodo']; OV_MES = OV['desde_codmes']; OV_U = OV['uplift']
SR = '%.10f' % g['sqrt_1_rho']; LAM = '%.6f' % g['lambda_desplegado']; LAMD = '%.6f' % co['lambda_dirty']; EPS = 1e-6
iso = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_iso_tc.csv'))
cel = pd.read_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv'))
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str})
assert iso.x_lo.min() <= EPS and iso.x_hi.max() >= 1 - EPS, 'iso no cubre clip'
MIRROR = ['tip_doc', 'key_value', 'cod_instit_financiera', 'flg_ibk', 'tipo_ingreso', 'nodo',
          'pd_raw', 'flg_pd_raw', 'flg_calib', 'flg_clean'] + ['target_%02dm' % m for m in range(1, 13)]


def vals(df, fmt):
    return ',\n'.join('    ' + fmt(r, i == 0) for i, (_, r) in enumerate(df.iterrows()))


ISO = vals(iso, lambda r, c: ("(CAST(%.10f AS double), CAST(%.10f AS double), CAST(%.10f AS double), CAST(%.10f AS double))" % (r.x_lo, r.x_hi, r.y_lo, r.y_hi)) if c else ("(%.10f, %.10f, %.10f, %.10f)" % (r.x_lo, r.x_hi, r.y_lo, r.y_hi)))
CEL = vals(cel, lambda r, c: ("(CAST('%s|%s' AS varchar), CAST(%.10f AS double))" % (r.tipo_ingreso, r.nodo, r.delta)) if c else ("('%s|%s', %.10f)" % (r.tipo_ingreso, r.nodo, r.delta)))
FT = vals(ftm, lambda r, c: ("(CAST('%s' AS varchar), CAST(%.10f AS double))" % (r.codmes, r.ft)) if c else ("('%s', %.10f)" % (r.codmes, r.ft)))
MIR = ',\n    '.join('a.%s' % c for c in MIRROR)

QUERY = f"""WITH
coef_iso(x_lo, x_hi, y_lo, y_hi) AS (VALUES
{ISO}
),
coef_celda(ak, delta) AS (VALUES
{CEL}
),
coef_ft(codmes, ft) AS (VALUES
{FT}
),
base AS (
  SELECT {', '.join(MIRROR)}, codmes,
         greatest(least(CAST(pd_raw AS double), 1 - {EPS}), {EPS}) AS p
  FROM {DS}
),
cal AS (
  SELECT b.*, iso.y_lo + (iso.y_hi - iso.y_lo) * (b.p - iso.x_lo) / (iso.x_hi - iso.x_lo) AS pcal
  FROM base b
  LEFT JOIN coef_iso iso ON b.p >= iso.x_lo AND b.p < iso.x_hi
),
anch AS (
  SELECT c.*,
    CASE WHEN c.flg_clean = 0 THEN {DIRTY:.10f} + (CASE WHEN c.nodo = '{OV_NODO}' AND c.codmes >= '{OV_MES}' THEN {OV_U:.10f} ELSE 0.0 END)
         ELSE COALESCE(cc.delta, {DGLOB:.10f}) END AS delta,
    COALESCE(ft.ft, 0.0) AS ftv
  FROM cal c
  LEFT JOIN coef_celda cc ON cc.ak = c.tipo_ingreso || '|' || c.nodo
  LEFT JOIN coef_ft ft ON ft.codmes = c.codmes
),
scored AS (
  SELECT a.*,
    CASE WHEN a.pd_raw IS NULL THEN NULL ELSE
      normal_cdf(0, 1, (inverse_normal_cdf(0, 1, greatest(least(a.pcal, 1 - {EPS}), {EPS})) + a.delta + (CASE WHEN a.flg_clean = 0 THEN {LAMD} ELSE {LAM} END) * a.ftv) / {SR}) END AS prob_c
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
    f"-- a00. DROP altas_adm_tcbank_cal. Vaciar <S3_DATOS>/altas_tc_cal/ antes de re-crear.\nDROP TABLE IF EXISTS {TBL}")
open(os.path.join(RUN, 'a01_create.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- ============================================================================
-- a01. CREATE altas_adm_tcbank_cal = espejo ds_adm_tcbank_cal + PD calibrada (SINGLE MODEL).
--      calib=isotonica cap {g['cap_lo']:.4f}/{g['cap_hi']:.4f}. lambda CLEAN={LAM} DIRTY={LAMD} (dirty idiosincratico, menos macro). dirty base {DIRTY:.4f}. SIN MoC.
--      OVERLAY REGIMEN: dirty {OV_NODO} codmes>={OV_MES} suma +{OV_U:.4f} (changepoint z=8.4; conservador, cubre forward - subestimar = prohibido en riesgo).
--      LRA = regimen actual (202311-202507, no TTC); el ciclo va por la macro. pd_cal solo si pd_raw no null. 1 a 1 con ds_adm.
-- ============================================================================
CREATE TABLE {TBL}
WITH (format = 'PARQUET', write_compression = 'SNAPPY', partitioned_by = ARRAY['codmes'],
      external_location = '<S3_DATOS>/altas_tc_cal/') AS
{QUERY}""")
open(os.path.join(RUN, 'a96_overlay_n3.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a96. Valida overlay regimen NODO 3 dirty (flg_clean=0, IBK, maduro): post-{OV_MES} pd_cal debe quedar >= rd (conservador, no subestima); pre sin cambio.
SELECT CASE WHEN codmes >= '{OV_MES}' THEN 'post' ELSE 'pre' END AS regimen, COUNT(*) AS n,
  ROUND(AVG(prob_modelo_cal), 5) AS pd_cal, ROUND(AVG(CAST(target_12m AS double)), 5) AS rd
FROM {TBL}
WHERE flg_ibk = 1 AND flg_clean = 0 AND nodo = '{OV_NODO}' AND codmes BETWEEN '202311' AND '202507' AND target_12m IS NOT NULL
GROUP BY CASE WHEN codmes >= '{OV_MES}' THEN 'post' ELSE 'pre' END""")
open(os.path.join(RUN, 'a97_calce_pdrd.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a97. Calce PD calibrada vs RD (target_12m) - clean IBK maduro 202311-202507. Debe reproducir el ancla.
SELECT COUNT(*) AS n, ROUND(AVG(prob_modelo_cal), 5) AS pd_cal, ROUND(AVG(CAST(target_12m AS double)), 5) AS rd
FROM {TBL}
WHERE flg_ibk = 1 AND flg_clean = 1 AND codmes BETWEEN '202311' AND '202507' AND target_12m IS NOT NULL""")
open(os.path.join(RUN, 'a98_perfil.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a98. Perfil por codmes: nulls pd_raw vs pd_cal deben coincidir; media pd_cal.
SELECT codmes, COUNT(*) AS n,
  SUM(CASE WHEN pd_raw IS NULL THEN 1 ELSE 0 END) AS pd_raw_null,
  SUM(CASE WHEN prob_modelo_cal IS NULL THEN 1 ELSE 0 END) AS pd_cal_null,
  ROUND(AVG(prob_modelo_cal), 5) AS pd_cal
FROM {TBL}
GROUP BY codmes ORDER BY codmes""")
open(os.path.join(RUN, 'a99_dedup_check.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a99. DEDUP: 0 filas = grano unico (codmes, tip_doc, key_value, cod_instit_financiera).
SELECT codmes, tip_doc, key_value, cod_instit_financiera, COUNT(*) AS n
FROM {TBL}
GROUP BY codmes, tip_doc, key_value, cod_instit_financiera HAVING COUNT(*) > 1 LIMIT 20""")

assert ';' not in QUERY and QUERY.count('(') == QUERY.count(')') and QUERY.isascii()
print('OK deploy: a00 drop + a01 create + a97/a98/a99 QA en sql_deploy | iso=%d cel=%d ft=%d' % (len(iso), len(cel), len(ftm)))
print('espejo %d cols + prob_modelo_cal + puntuacion_modelo_cal (single)' % (len(MIRROR) + 1))
