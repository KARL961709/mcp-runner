# -*- coding: utf-8 -*-
"""altas_adm_pp_cdpp_cal = ESPEJO de ds_adm_pp_cdpp_cal + salidas de la PD calibrada.
Universo = ds_adm (altas, ya trae pd_raw + drivers nativos nodo/tipo_ingreso/flg_clean: SIN join).
Cadena PIT: pd_raw -> calibrador(por modelo) -> probit -> + delta_celda (dirty=overlay; clean/99=jerarquia
t->n->p) -> + lambda*ft -> /sqrt(1-rho) -> Phi. AMBOS modelos por fila (ppfacil beta, ppcd isotonica).
pd_cal SOLO donde pd_raw no es null (regla del usuario). puntuacion = round(1000*(1-pd)).
1 solo CTAS (ds_adm es chico), particion codmes, coefs inline. + QA (perfil, calce PD-RD, dedup)."""
import os, json, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = r'C:\Users\CARLOS\mcp-runner\proyectos\ppvc\sql_altas'
TBL = 'disc_model_owner.altas_adm_pp_cdpp_cal'
DS = 'disc_model_owner.ds_adm_pp_cdpp_cal'
co = json.load(open(os.path.join(ROOT, 'outputs/json/coeficientes_finales.json')))
g = co['globales']
fac = co['calibrador']['PP_FACIL']
DIRTY_F = json.load(open(os.path.join(ROOT, 'outputs/json/dirty_overlay.json')))['PP_FACIL']['delta']
DIRTY_C = json.load(open(os.path.join(ROOT, 'outputs/json/dirty_overlay.json')))['PP_CD']['delta']
cel = pd.read_csv(os.path.join(ROOT, 'outputs/csv/celdas_coef.csv'))
iso = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_iso_ppcd.csv'))
ftm = pd.read_csv(os.path.join(ROOT, 'outputs/csv/coef_ft_mes.csv'), dtype={'codmes': str})
SR = '%.10f' % g['sqrt_1_rho']
LAM = '%.6f' % g['lambda']
# isotonica debe cubrir [eps, 1-eps]
assert iso.x_lo.min() <= g['eps'] and iso.x_hi.max() >= 1 - g['eps'], 'iso no cubre el clip'
# 23 columnas espejo (todas menos codmes, que va al final por particion)
MIRROR = ['tip_doc', 'key_value', 'cod_instit_financiera', 'flg_ibk', 'sub_producto', 'nodo',
          'pd_raw', 'flg_pd_raw', 'flg_calib', 'flg_clean'] + ['target_%02dm' % m for m in range(1, 13)] + ['tipo_ingreso']


def vals(df, fmt):
    return ',\n'.join('    ' + fmt(r, i == 0) for i, (_, r) in enumerate(df.iterrows()))


CELDA = vals(cel, lambda r, c: ("(CAST('%s' AS varchar), CAST(%.10f AS double))" % (r.ak, r.delta)) if c else ("('%s', %.10f)" % (r.ak, r.delta)))
ISO = vals(iso, lambda r, c: ("(CAST(%.10f AS double), CAST(%.10f AS double), CAST(%.10f AS double), CAST(%.10f AS double))" % (r.x_lo, r.x_hi, r.y_lo, r.y_hi)) if c else ("(%.10f, %.10f, %.10f, %.10f)" % (r.x_lo, r.x_hi, r.y_lo, r.y_hi)))
FT = vals(ftm, lambda r, c: ("(CAST('%s' AS varchar), CAST(%.10f AS double))" % (r.codmes, r.ft)) if c else ("('%s', %.10f)" % (r.codmes, r.ft)))
MIR = ',\n    '.join('a.%s' % c for c in MIRROR)

QUERY = f"""WITH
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
  SELECT {', '.join(MIRROR)}, codmes,
         greatest(least(CAST(pd_raw AS double), 1 - {g['eps']}), {g['eps']}) AS p
  FROM {DS}
),
cal AS (
  SELECT b.*,
    1.0 / (1.0 + exp(-({fac['m']:.10f} + {fac['a']:.10f} * ln(b.p) - {fac['b']:.4e} * ln(1 - b.p)))) AS pcal_facil,
    iso.y_lo + (iso.y_hi - iso.y_lo) * (b.p - iso.x_lo) / (iso.x_hi - iso.x_lo) AS pcal_cd
  FROM base b
  LEFT JOIN coef_iso iso ON b.p >= iso.x_lo AND b.p < iso.x_hi
),
anch AS (
  SELECT c.*,
    CASE WHEN c.flg_clean = 0 THEN {DIRTY_F:.10f} ELSE COALESCE(ff_t.delta, ff_n.delta, ff_p.delta, 0.0) END AS delta_facil,
    CASE WHEN c.flg_clean = 0 THEN {DIRTY_C:.10f} ELSE COALESCE(cc_t.delta, cc_n.delta, cc_p.delta, 0.0) END AS delta_cd,
    COALESCE(ft.ft, 0.0) AS ftv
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
  SELECT a.*,
    CASE WHEN a.pd_raw IS NULL THEN NULL ELSE
      normal_cdf(0, 1, (inverse_normal_cdf(0, 1, greatest(least(a.pcal_facil, 1 - {g['eps']}), {g['eps']})) + a.delta_facil + {LAM} * a.ftv) / {SR}) END AS prob_f,
    CASE WHEN a.pd_raw IS NULL THEN NULL ELSE
      normal_cdf(0, 1, (inverse_normal_cdf(0, 1, greatest(least(a.pcal_cd, 1 - {g['eps']}), {g['eps']})) + a.delta_cd + {LAM} * a.ftv) / {SR}) END AS prob_c
  FROM anch a
)
SELECT
    {MIR},
    a.prob_f AS prob_modelo_cal_ppfacil,
    a.prob_c AS prob_modelo_cal_ppcd,
    CASE WHEN a.prob_f IS NULL THEN NULL ELSE CAST(round(1000.0 * (1 - a.prob_f)) AS integer) END AS puntuacion_modelo_cal_ppfacil,
    CASE WHEN a.prob_c IS NULL THEN NULL ELSE CAST(round(1000.0 * (1 - a.prob_c)) AS integer) END AS puntuacion_modelo_cal_ppcd,
    a.codmes
FROM scored a"""

os.makedirs(RUN, exist_ok=True)
open(os.path.join(RUN, 'a00_drop.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"-- a00. DROP altas_adm_pp_cdpp_cal. Vaciar <S3_DATOS>/altas_cal/ antes de re-crear (DROP no limpia S3).\nDROP TABLE IF EXISTS {TBL}")
open(os.path.join(RUN, 'a01_create.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- ============================================================================
-- a01. CREATE altas_adm_pp_cdpp_cal = espejo ds_adm + PD calibrada (ambos modelos).
--      pd_cal solo si pd_raw no null. cap {g['cap_lo']:.4f}/{g['cap_hi']:.4f} dirty {DIRTY_F:.5f}. PRE-MoC.
-- ============================================================================
CREATE TABLE {TBL}
WITH (format = 'PARQUET', write_compression = 'SNAPPY', partitioned_by = ARRAY['codmes'],
      external_location = '<S3_DATOS>/altas_cal/') AS
{QUERY}""")

# a95: calce clean VS dirty (y 99) - prueba que el overlay dirty calibra el nivel
open(os.path.join(RUN, 'a95_calce_clean_dirty.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a95. Calce PD calibrada vs RD por flg_clean (1=clean, 0=dirty, 99=scope-out) x sub_producto,
--      fit maduro 202311-202507. Dirty (flg_clean=0): el overlay +{DIRTY_F:.5f} debe subir pd_cal ~ RD dirty.
SELECT flg_clean, sub_producto, flg_ibk, COUNT(*) AS n,
  ROUND(AVG(prob_modelo_cal_ppfacil), 5) AS pd_facil,
  ROUND(AVG(prob_modelo_cal_ppcd), 5) AS pd_cd,
  ROUND(AVG(CAST(target_12m AS double)), 5) AS rd
FROM {TBL}
WHERE codmes BETWEEN '202311' AND '202507' AND target_12m IS NOT NULL
GROUP BY flg_clean, sub_producto, flg_ibk
ORDER BY flg_clean, sub_producto, flg_ibk""")

# a96: prueba que pd_cal existe donde hay pd_raw, POR flg_calib (0 y 1) -> n_pdcal debe == n_pdraw
open(os.path.join(RUN, 'a96_check_pdraw.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a96. Prueba de la regla: prob_modelo_cal existe SI Y SOLO SI hay pd_raw, sin importar flg_calib.
--      Para flg_calib 0 y 1: n_pdcal_f y n_pdcal_c deben ser IGUALES a n_pdraw (no restringimos por flg_calib).
SELECT flg_calib, flg_clean, COUNT(*) AS n,
  SUM(CASE WHEN pd_raw IS NOT NULL THEN 1 ELSE 0 END) AS n_pdraw,
  SUM(CASE WHEN prob_modelo_cal_ppfacil IS NOT NULL THEN 1 ELSE 0 END) AS n_pdcal_f,
  SUM(CASE WHEN prob_modelo_cal_ppcd IS NOT NULL THEN 1 ELSE 0 END) AS n_pdcal_c
FROM {TBL}
GROUP BY flg_calib, flg_clean
ORDER BY flg_calib, flg_clean""")

# a97: calce PD calibrada vs RD (target_12m) sobre la poblacion del fit (clean, todas las entidades,
# maduro 202311-202507) -> reproduce el ancla LRA (pd_cal ~ rd por sub_producto)
open(os.path.join(RUN, 'a97_calce_pdrd.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a97. Calce PD calibrada vs RD (target_12m) - clean maduro 202311-202507 (todas las entidades),
--      por sub_producto. PP_FACIL: prob_modelo_cal_ppfacil vs rd ; PP_CD: prob_modelo_cal_ppcd vs rd.
SELECT sub_producto, COUNT(*) AS n,
  ROUND(AVG(prob_modelo_cal_ppfacil), 5) AS pd_facil,
  ROUND(AVG(prob_modelo_cal_ppcd), 5) AS pd_cd,
  ROUND(AVG(CAST(target_12m AS double)), 5) AS rd
FROM {TBL}
WHERE flg_clean = 1 AND codmes BETWEEN '202311' AND '202507' AND target_12m IS NOT NULL
GROUP BY sub_producto
ORDER BY sub_producto""")

# a98: perfil por codmes (n, pd_raw null, pd_cal null deben coincidir, medias)
open(os.path.join(RUN, 'a98_perfil.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a98. Perfil por codmes: n, nulls de pd_raw vs pd_cal (deben coincidir), medias de la PD calibrada.
SELECT codmes, COUNT(*) AS n,
  SUM(CASE WHEN pd_raw IS NULL THEN 1 ELSE 0 END) AS pd_raw_null,
  SUM(CASE WHEN prob_modelo_cal_ppfacil IS NULL THEN 1 ELSE 0 END) AS pd_cal_null,
  ROUND(AVG(prob_modelo_cal_ppfacil), 5) AS pd_facil,
  ROUND(AVG(prob_modelo_cal_ppcd), 5) AS pd_cd
FROM {TBL}
GROUP BY codmes
ORDER BY codmes""")

# a99: dedup (debe dar 0)
open(os.path.join(RUN, 'a99_dedup_check.sql'), 'w', encoding='utf-8', newline='\n').write(
    f"""-- a99. DEDUP CHECK: 0 filas = sin duplicados por (codmes, tip_doc, key_value).
SELECT codmes, tip_doc, key_value, COUNT(*) AS n
FROM {TBL}
GROUP BY codmes, tip_doc, key_value
HAVING COUNT(*) > 1
LIMIT 20""")

assert ';' not in QUERY, 'semicolon'
assert QUERY.count('(') == QUERY.count(')'), 'parens %d vs %d' % (QUERY.count('('), QUERY.count(')'))
assert QUERY.isascii(), 'no-ascii'
print('OK altas_cal: a00 drop + a01 create (1 CTAS) + a97 calce + a98 perfil + a99 dedup en sql_altas')
print('espejo=%d cols + 4 salidas cal | celdas=%d iso=%d ft=%d' % (len(MIRROR) + 1, len(cel), len(iso), len(ftm)))
print('forma OK: sin ; , parentesis %d , ascii=%s' % (QUERY.count('('), QUERY.isascii()))
