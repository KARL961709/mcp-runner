# -*- coding: utf-8 -*-
"""Genera el CTAS de disc_model_owner.scr_ppvc_cal desde ds_adm_pp_cdpp_cal (pd_raw).
DISENO: cada fila se scorea bajo AMBOS modelos (FACIL y CD, cada uno con sus coefs)
-> columnas prob/puntuacion_modelo_ppfacil y _ppcd. SIN filtro por entidad ni producto
(solo flg_calib=1 = clean+dirty). Anchor por producto: clean->celda t->n->p, dirty->overlay.
Escribe SUELTO en proyectos/ppvc/sql_score (Run-Athena no recurre)."""
import os, json, numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = r'C:\Users\CARLOS\mcp-runner\proyectos\ppvc\sql_score'
TBL = 'disc_model_owner.scr_ppvc_cal'
SRC = 'disc_model_owner.ds_adm_pp_cdpp_cal'
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']; fac = co['calibrador']['PP_FACIL']
DIRTY = json.load(open(os.path.join(ROOT, 'outputs/json/dirty_overlay.json')))['PP_FACIL']['delta']
cel = pd.read_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv'))
# isotonica: construir segmentos DESDE el JSON (fuente unica) -> evita CSV stale tras re-fit
_ic = co['calibrador']['PP_CD']; _xu, _yu = _ic['x_umbral'], _ic['y_valor']
_segs = [(0.0, float(_xu[0]), float(_yu[0]), float(_yu[0]))]
for _i in range(len(_xu) - 1):
    _segs.append((float(_xu[_i]), float(_xu[_i + 1]), float(_yu[_i]), float(_yu[_i + 1])))
_segs.append((float(_xu[-1]), 1.0000001, float(_yu[-1]), float(_yu[-1])))
iso = pd.DataFrame(_segs, columns=['x_lo', 'x_hi', 'y_lo', 'y_hi'])
iso.to_csv(os.path.join(ROOT, 'outputs/csv/coef_iso_ppcd.csv'), index=False)
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str})

def vals(df, fmt):
    return ',\n'.join(('  ' + fmt(r, i == 0)) for i, (_, r) in enumerate(df.iterrows()))

celda_vals = vals(cel, lambda r, c: ("(CAST('%s' AS varchar), CAST(%.6f AS double))" % (r.ak, r.delta)) if c else ("('%s', %.6f)" % (r.ak, r.delta)))
iso_vals = vals(iso, lambda r, c: ("(CAST(%.8f AS double), CAST(%.8f AS double), CAST(%.8f AS double), CAST(%.8f AS double))" % (r.x_lo, r.x_hi, r.y_lo, r.y_hi)) if c else ("(%.8f, %.8f, %.8f, %.8f)" % (r.x_lo, r.x_hi, r.y_lo, r.y_hi)))
ft_vals = vals(ftm, lambda r, c: ("(CAST('%s' AS varchar), CAST(%.8f AS double))" % (r.codmes, r.ft)) if c else ("('%s', %.8f)" % (r.codmes, r.ft)))
SR = '%.6f' % g['sqrt_1_rho']

ctas = f"""-- ============================================================================
-- 90. scr_ppvc_cal : scoreo PD PIT (TC No Bank) desde ds_adm_pp_cdpp_cal.
--     Cada fila bajo AMBOS modelos (FACIL/CD). SIN filtro entidad/producto.
--     rho={g['rho']} lambda={g['lambda']} beta={g['beta_panel']:.6f} mu={g['mu_ipc']:.4f} cap=[{g['cap_lo']:.5f},{g['cap_hi']:.5f}] dirty={DIRTY:.6f}.
--     PD es PRE-MoC (prob crudas del modelo). El overlay MoC +~8pct se aplica aguas abajo (motor ECL).
--     Calibrado en IBK (flg_ibk=1). No-IBK se scorea por extrapolacion, marcado con nivel_ = p. flg_ibk y nivel_ se propagan.
--     RE-crear: vaciar antes <S3_DATOS>/scr_cal/ (DROP no limpia S3).
-- ============================================================================
CREATE TABLE {TBL}
WITH (format = 'PARQUET', write_compression = 'SNAPPY',
      external_location = '<S3_DATOS>/scr_cal/') AS
WITH
coef_celda(ak, delta) AS (VALUES
{celda_vals}
),
coef_iso(x_lo, x_hi, y_lo, y_hi) AS (VALUES
{iso_vals}
),
coef_ft(codmes, ft) AS (VALUES
{ft_vals}
),
base AS (
  SELECT codmes, key_value, sub_producto, tipo_ingreso, nodo, flg_clean, flg_ibk,
         CAST(pd_raw AS double) AS pd_raw,
         greatest(least(CAST(pd_raw AS double), 1 - 1e-6), 1e-6) AS p
  FROM {SRC}
  WHERE flg_calib = 1 AND pd_raw IS NOT NULL
),
cal AS (
  SELECT b.*,
    1.0 / (1.0 + exp(-({fac['m']:.6f} + {fac['a']:.6f} * ln(b.p)))) AS pcal_facil,
    iso.y_lo + (iso.y_hi - iso.y_lo) * (b.p - iso.x_lo) / (iso.x_hi - iso.x_lo) AS pcal_cd
  FROM base b
  LEFT JOIN coef_iso iso ON b.p >= iso.x_lo AND b.p < iso.x_hi
),
anch AS (
  SELECT c.*,
    CASE WHEN c.flg_clean = 0 THEN {DIRTY:.6f}
         ELSE COALESCE(ff_t.delta, ff_n.delta, ff_p.delta, 0.0) END AS delta_facil,
    CASE WHEN c.flg_clean = 0 THEN {DIRTY:.6f}
         ELSE COALESCE(cc_t.delta, cc_n.delta, cc_p.delta, 0.0) END AS delta_cd,
    CASE WHEN c.flg_clean = 0 THEN 'd' WHEN ff_t.delta IS NOT NULL THEN 't' WHEN ff_n.delta IS NOT NULL THEN 'n' WHEN ff_p.delta IS NOT NULL THEN 'p' ELSE 'x' END AS nivel_facil,
    CASE WHEN c.flg_clean = 0 THEN 'd' WHEN cc_t.delta IS NOT NULL THEN 't' WHEN cc_n.delta IS NOT NULL THEN 'n' WHEN cc_p.delta IS NOT NULL THEN 'p' ELSE 'x' END AS nivel_cd,
    ft.ft AS ft
  FROM cal c
  LEFT JOIN coef_celda ff_t ON ff_t.ak = 't|PP_FACIL|' || c.tipo_ingreso || '|' || c.nodo
  LEFT JOIN coef_celda ff_n ON ff_n.ak = 'n|PP_FACIL|' || c.nodo
  LEFT JOIN coef_celda ff_p ON ff_p.ak = 'p|PP_FACIL'
  LEFT JOIN coef_celda cc_t ON cc_t.ak = 't|PP_CD|' || c.tipo_ingreso || '|' || c.nodo
  LEFT JOIN coef_celda cc_n ON cc_n.ak = 'n|PP_CD|' || c.nodo
  LEFT JOIN coef_celda cc_p ON cc_p.ak = 'p|PP_CD'
  LEFT JOIN coef_ft ft ON ft.codmes = c.codmes
),
scored AS (
  SELECT codmes, key_value, sub_producto, tipo_ingreso, nodo, flg_clean, flg_ibk, nivel_facil, nivel_cd, pd_raw,
    normal_cdf(0, 1, (inverse_normal_cdf(0, 1, greatest(least(pcal_facil, 1 - 1e-6), 1e-6))
                      + delta_facil + {g['lambda']} * COALESCE(ft, 0.0)) / {SR}) AS prob_facil,
    normal_cdf(0, 1, (inverse_normal_cdf(0, 1, greatest(least(pcal_cd, 1 - 1e-6), 1e-6))
                      + delta_cd + {g['lambda']} * COALESCE(ft, 0.0)) / {SR}) AS prob_cd
  FROM anch
)
SELECT
  codmes, key_value, sub_producto, tipo_ingreso, nodo, flg_clean, flg_ibk, pd_raw,
  nivel_facil, nivel_cd,
  prob_facil AS prob_modelo_cal_ppfacil,
  prob_cd    AS prob_modelo_cal_ppcd,
  CAST(round(1000.0 * (1 - prob_facil)) AS integer) AS puntuacion_modelo_cal_ppfacil,
  CAST(round(1000.0 * (1 - prob_cd))    AS integer) AS puntuacion_modelo_cal_ppcd
FROM scored
"""

check = f"""-- ============================================================================
-- v00. Esquema de la fuente: confirmar key_value + drivers + flg_clean + pd_raw.
-- ============================================================================
SELECT column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'disc_model_owner' AND table_name = 'ds_adm_pp_cdpp_cal'
  AND column_name IN ('key_value','sub_producto','tipo_ingreso','nodo','flg_clean','pd_raw','flg_calib')
ORDER BY column_name
"""
drop = f"""-- ============================================================================
-- r001. DROP de scr_ppvc_cal. DROP no limpia S3: vaciar <S3_DATOS>/scr_cal/ antes
--        de RE-crear (aws s3 rm ... --recursive). Primera corrida: no aplica.
-- ============================================================================
DROP TABLE IF EXISTS {TBL}
"""
val = f"""-- ============================================================================
-- v10. Resumen post-build: n, medias de prob por producto, rango puntuacion, nulls.
-- ============================================================================
SELECT flg_ibk, flg_clean,
       COUNT(*) AS n,
       ROUND(AVG(prob_modelo_cal_ppfacil), 4) AS pd_facil,
       ROUND(AVG(prob_modelo_cal_ppcd), 4) AS pd_cd,
       SUM(CASE WHEN prob_modelo_cal_ppfacil IS NULL OR prob_modelo_cal_ppcd IS NULL THEN 1 ELSE 0 END) AS nulls
FROM {TBL}
GROUP BY flg_ibk, flg_clean
ORDER BY flg_ibk, flg_clean
"""

os.makedirs(RUN, exist_ok=True)
for name, txt in [('10_schema_source', check), ('20_drop_scr_cal', drop),
                  ('30_scr_cal', ctas), ('40_resumen_scr_cal', val)]:
    with open(os.path.join(RUN, name + '.sql'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(txt)
    print('OK ->', name + '.sql', '(%d lineas)' % (txt.count(chr(10)) + 1))
print('celdas=%d (incl p-level)  iso=%d  ft=%d  dirty_delta=%.6f' % (len(cel), len(iso), len(ftm), DIRTY))
assert ';' not in ctas and ctas.count('(') == ctas.count(')')
print('forma OK: sin ; , parentesis balanceados (%d)' % ctas.count('('))
