# -*- coding: utf-8 -*-
"""Cadena CHUNKED para scorear scr_ppvc_cal desde scr_vcadmbnk_final_hist_rsk (384M).
Espejo VC + drivers (ds_adm via LEFT JOIN) + salidas _cal. Particionada por codmes,
1 tramo por mes (~11M) -> no muere. Coefs inline. Ambos modelos por fila (prod no sabe subprod)."""
import os, json, numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = r'C:\Users\CARLOS\mcp-runner\proyectos\ppvc\sql_build'
TBL = 'disc_model_owner.scr_ppvc_cal'
VC = 'd_perm_aws.scr_vcadmbnk_final_hist_rsk'
DS = 'disc_model_owner.ds_adm_pp_cdpp_cal'
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json'))); g = co['globales']; fac = co['calibrador']['PP_FACIL']
DIRTY = json.load(open(os.path.join(ROOT, 'outputs/json/dirty_overlay.json')))['PP_FACIL']['delta']
cel = pd.read_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv'))
iso = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_iso_ppcd.csv'))
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str})
SR = '%.6f' % g['sqrt_1_rho']; LAM = g['lambda']
def vals(df, fmt):
    return ',\n'.join(('    ' + fmt(r, i == 0)) for i, (_, r) in enumerate(df.iterrows()))
CELDA = vals(cel, lambda r, c: ("(CAST('%s' AS varchar), CAST(%.6f AS double))" % (r.ak, r.delta)) if c else ("('%s', %.6f)" % (r.ak, r.delta)))
ISO = vals(iso, lambda r, c: ("(CAST(%.8f AS double),CAST(%.8f AS double),CAST(%.8f AS double),CAST(%.8f AS double))" % (r.x_lo, r.x_hi, r.y_lo, r.y_hi)) if c else ("(%.8f,%.8f,%.8f,%.8f)" % (r.x_lo, r.x_hi, r.y_lo, r.y_hi)))
FT = vals(ftm, lambda r, c: ("(CAST('%s' AS varchar), CAST(%.8f AS double))" % (r.codmes, r.ft)) if c else ("('%s', %.8f)" % (r.codmes, r.ft)))

def query(mes):
    return f"""WITH
coef_celda(ak, delta) AS (VALUES
{CELDA}
),
coef_iso(x_lo, x_hi, y_lo, y_hi) AS (VALUES
{ISO}
),
coef_ft(codmes, ft) AS (VALUES
{FT}
),
base AS (
  SELECT v.cod_tip_doc, v.key_value, v.probabilidad, v.puntuacion, v.modelo, v.fec_replica, v.segmento, v.p_codmes,
         d.tipo_ingreso AS trf_tipo_ingreso, d.nodo, d.flg_clean, d.flg_ibk, d.sub_producto,
         greatest(least(CAST(v.probabilidad AS double), 1 - 1e-6), 1e-6) AS p,
         v.codmes AS codmes
  FROM {VC} v
  LEFT JOIN {DS} d
    ON v.codmes = d.codmes
   AND v.key_value = d.key_value
   AND CAST(COALESCE(NULLIF(v.cod_tip_doc, ''), '99') AS integer) = CAST(COALESCE(NULLIF(d.tip_doc, ''), '99') AS integer)
  WHERE v.codmes = '{mes}' AND v.probabilidad IS NOT NULL
),
cal AS (
  SELECT b.*,
    1.0 / (1.0 + exp(-({fac['m']:.6f} + {fac['a']:.6f} * ln(b.p) - {fac['b']:.6f} * ln(1 - b.p)))) AS pcal_facil,
    iso.y_lo + (iso.y_hi - iso.y_lo) * (b.p - iso.x_lo) / (iso.x_hi - iso.x_lo) AS pcal_cd
  FROM base b
  LEFT JOIN coef_iso iso ON b.p >= iso.x_lo AND b.p < iso.x_hi
),
anch AS (
  SELECT c.*,
    CASE WHEN c.flg_clean = 0 THEN {DIRTY:.6f} ELSE COALESCE(ff_t.delta, ff_n.delta, ff_p.delta, 0.0) END AS delta_facil,
    CASE WHEN c.flg_clean = 0 THEN {DIRTY:.6f} ELSE COALESCE(cc_t.delta, cc_n.delta, cc_p.delta, 0.0) END AS delta_cd,
    CASE WHEN c.flg_clean = 0 THEN 'd' WHEN ff_t.delta IS NOT NULL THEN 't' WHEN ff_n.delta IS NOT NULL THEN 'n' WHEN ff_p.delta IS NOT NULL THEN 'p' ELSE 'x' END AS nivel_facil,
    CASE WHEN c.flg_clean = 0 THEN 'd' WHEN cc_t.delta IS NOT NULL THEN 't' WHEN cc_n.delta IS NOT NULL THEN 'n' WHEN cc_p.delta IS NOT NULL THEN 'p' ELSE 'x' END AS nivel_cd,
    COALESCE(ft.ft, 0.0) AS ft
  FROM cal c
  LEFT JOIN coef_celda ff_t ON ff_t.ak = 't|PP_FACIL|' || c.trf_tipo_ingreso || '|' || c.nodo
  LEFT JOIN coef_celda ff_n ON ff_n.ak = 'n|PP_FACIL|' || c.nodo
  LEFT JOIN coef_celda ff_p ON ff_p.ak = 'p|PP_FACIL'
  LEFT JOIN coef_celda cc_t ON cc_t.ak = 't|PP_CD|' || c.trf_tipo_ingreso || '|' || c.nodo
  LEFT JOIN coef_celda cc_n ON cc_n.ak = 'n|PP_CD|' || c.nodo
  LEFT JOIN coef_celda cc_p ON cc_p.ak = 'p|PP_CD'
  LEFT JOIN coef_ft ft ON ft.codmes = c.codmes
),
scored AS (
  SELECT a.*,
    normal_cdf(0, 1, (inverse_normal_cdf(0, 1, greatest(least(pcal_facil, 1 - 1e-6), 1e-6)) + delta_facil + {LAM} * ft) / {SR}) AS prob_f,
    normal_cdf(0, 1, (inverse_normal_cdf(0, 1, greatest(least(pcal_cd, 1 - 1e-6), 1e-6)) + delta_cd + {LAM} * ft) / {SR}) AS prob_c
  FROM anch a
)
SELECT
  cod_tip_doc, key_value, probabilidad, puntuacion, modelo, fec_replica, segmento, p_codmes,
  trf_tipo_ingreso, nodo, flg_clean, flg_ibk, sub_producto, nivel_facil, nivel_cd,
  prob_f AS prob_modelo_cal_ppfacil,
  prob_c AS prob_modelo_cal_ppcd,
  CAST(round(1000.0 * (1 - prob_f)) AS integer) AS puntuacion_modelo_cal_ppfacil,
  CAST(round(1000.0 * (1 - prob_c)) AS integer) AS puntuacion_modelo_cal_ppcd,
  codmes
FROM scored"""

MESES = ['202311', '202312'] + ['2024%02d' % m for m in range(1, 13)] + ['2025%02d' % m for m in range(1, 13)] + ['2026%02d' % m for m in range(1, 9)]
os.makedirs(RUN, exist_ok=True)
# a00 drop
drop = f"""-- ============================================================================
-- a00. DROP de scr_ppvc_cal (particionada). DROP no limpia S3: vaciar <S3_DATOS>/scr_cal/
--      antes de re-crear (aws s3 rm ... --recursive). Primera corrida: no aplica.
-- ============================================================================
DROP TABLE IF EXISTS {TBL}"""
open(os.path.join(RUN, 'a00_drop_scr.sql'), 'w', encoding='utf-8', newline='\n').write(drop)
nfiles = 1
for i, mes in enumerate(MESES):
    if i == 0:  # primer tramo = CTAS particionado (crea la tabla)
        hdr = f"""-- ============================================================================
-- b01. CREATE scr_ppvc_cal (particionada por codmes) - tramo {mes} (~11M).
--      Espejo VC + drivers(ds_adm) + _cal. cap={g['cap_lo']:.4f}/{g['cap_hi']:.4f} dirty={DIRTY:.5f}. PRE-MoC.
-- ============================================================================
CREATE TABLE {TBL}
WITH (format = 'PARQUET', write_compression = 'SNAPPY', partitioned_by = ARRAY['codmes'],
      external_location = '<S3_DATOS>/scr_cal/') AS
{query(mes)}"""
        open(os.path.join(RUN, 'b01_scr_%s.sql' % mes), 'w', encoding='utf-8', newline='\n').write(hdr)
    else:
        ins = f"""-- ============================================================================
-- b{i+1:02d}. INSERT tramo {mes} (~11M) en scr_ppvc_cal (particion codmes={mes}).
-- ============================================================================
INSERT INTO {TBL}
{query(mes)}"""
        open(os.path.join(RUN, 'b%02d_scr_%s.sql' % (i + 1, mes)), 'w', encoding='utf-8', newline='\n').write(ins)
    nfiles += 1
q = query('202311')
assert ';' not in q and q.count('(') == q.count(')'), 'forma'
print('OK: %d archivos en sql_build (a00 drop + %d tramos mensuales)' % (nfiles, len(MESES)))
print('coefs inline: celda=%d iso=%d ft=%d | meses %s..%s' % (len(cel), len(iso), len(ftm), MESES[0], MESES[-1]))
print('forma query OK: sin ; , parentesis %d' % q.count('('))
