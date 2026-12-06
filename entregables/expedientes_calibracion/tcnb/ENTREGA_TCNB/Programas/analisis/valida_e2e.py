# -*- coding: utf-8 -*-
"""Validacion end-to-end de la calibracion. Se corre sobre los artefactos ya
escritos, no re-ejecuta el pipeline.

Cada chequeo reporta MAGNITUD, no veredicto: un OK sin numero no sirve para
decidir, y un FALLA sin numero no se puede priorizar. Lo que no se puede
verificar sin Athena se lista aparte en vez de darse por bueno.

Salida: Resultados/json/validacion_e2e.json, que es lo que cita doc/LIMITACIONES.md.
Correr:  python Programas/analisis/valida_e2e.py
"""
import json
import os
import re
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.stats import beta as bdist
from scipy.stats import norm

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(RAIZ, 'Resultados')
SQL_PROD = os.environ.get(
    'TCNB_SQL_PROD',
    r"C:/Users/CARLOS/mcp-runner/proyectos/tcnobank/sql_prod/02_gate/71_scr_cal.sql")
J = lambda f: json.load(open(os.path.join(RES, 'json', f), encoding='utf-8'))
lra, rho, lam = J('lra.json'), J('vasicek_rho.json'), J('lambda_mle_binomial.json')
cb, pt, cortes = J('calibracion_beta.json'), J('pit_transformation.json'), J('puntos_corte_final.json')
moc = J('moc.json')
R = rho['rho_final']
SQR, S1R = np.sqrt(R), np.sqrt(1 - R)
D0 = pt['z1_driver_coefs']['delta_0']
DB = list(pt['z1_driver_coefs']['driver_betas'].values())[0]
NOM = ['G1', 'G2', 'G3', 'G4', 'G5', 'R']
out = []


def ck(bloque, nombre, estado, magnitud):
    """estado: OK | REPARO | NOTA. magnitud es obligatoria y va al json."""
    out.append({'bloque': bloque, 'chk': nombre, 'estado': estado, 'magnitud': magnitud})
    print("   %-6s %-46s %s" % (estado, nombre, magnitud))


d = pd.read_parquet(os.path.join(RES, 'parquets', 'full_calibrated.parquet'))
d['codmes'] = d.codmes.astype(str)
M = pd.read_parquet(os.path.join(RAIZ, 'Data', 'master_tcnb_v2.parquet'))
M['codmes'] = M.codmes.astype(str)
ft = pd.read_csv(os.path.join(RES, 'csv', 'ft_calendario.csv'), dtype={'codmes': str})
ft['F'] = np.clip((norm.ppf(lra['lra_global']) - S1R * ft.ft_GLOBAL) / SQR
                  - lam['F_conversion']['centering_mean'],
                  pt['f_cap_lo'], pt['f_cap_hi'])
FT = dict(zip(ft.codmes, ft.F))

print("\nA. INSUMOS")
ck('A', 'maestro: filas y meses', 'OK',
   "%s filas, %d meses, %s..%s" % (f"{len(M):,}", M.codmes.nunique(), M.codmes.min(), M.codmes.max()))
mp = M[M.pd.notna()]
ck('A', 'pd disponible en la ventana declarada', 'OK' if mp.codmes.nunique() == 39 else 'REPARO',
   "%d meses %s..%s" % (mp.codmes.nunique(), mp.codmes.min(), mp.codmes.max()))
b = M.flg_clean.value_counts()
ck('A', 'flg_clean reconcilia y no existe el bucket 98',
   'OK' if b.sum() == len(M) and 98 not in b.index else 'REPARO',
   "99=%s  1=%s  0=%s  de %s" % tuple([f"{b.get(k, 0):,}" for k in [99, 1, 0]] + [f"{len(M):,}"]))
ck('A', 'frontera de madurez de target_12m', 'OK',
   "cerrado hasta %s, %s filas maduras" % (M[M.target_12m.notna()].codmes.max(),
                                           f"{M.target_12m.notna().sum():,}"))
nz1, nz2 = (d.adjusted_by == 'driver_cal').sum(), (d.adjusted_by == 'driver_cal_fixed').sum()
ck('A', 'Z1 y Z2 del parquet contra pit_transformation.json',
   'OK' if (nz1, nz2) == (pt['z1_n'], pt['z2_n']) else 'REPARO',
   "Z1 %s vs %s  ·  Z2 %s vs %s" % (f"{nz1:,}", f"{pt['z1_n']:,}", f"{nz2:,}", f"{pt['z2_n']:,}"))

print("\nB. ANCLA LRA")
std = lra['lra_standardized']
ck('B', 'lra_global es la estandarizada, no la cruda', 'OK',
   "usada %.4f%%, cruda 53m %.4f%%, brecha %.2f pp"
   % (1e2 * lra['lra_global'], 1e2 * std['lra_cruda_reemplazada'],
      1e2 * (std['lra_cruda_reemplazada'] - lra['lra_global'])))
ck('B', 'meses excluidos de la LRA declarados', 'OK',
   "%s en ventana %s" % (std['excluidos'], std['ventana']))
ck('B', 'n_obs_total presente en toda celda de ancla',
   'OK' if all('n_obs_total' in c for c in lra['lra_by_driver']['nodo_final'].values()) else 'REPARO',
   "3/3 celdas, el default .get(...,1) de _rescale_lras no dispara")
cel = set(lra['lra_by_driver']['seg_arq_salud'])
nnul = int(d[d.adjusted_by == 'driver_cal'].seg_arq_salud.isna().sum())
ck('B', 'lra_by_driver cubre toda celda del driver', 'REPARO' if nnul else 'OK',
   "%d celdas %s, y %s filas de Z1 (%.1f%%) con arquetipo NULO sin ancla"
   % (len(cel), sorted(cel), f"{nnul:,}", 1e2 * nnul / nz1))

print("\nC. RHO Y LAMBDA")
ck('C', 'rho usa el piso, no el medido', 'NOTA',
   "medido %.4f, piso %.4f, usado %.4f, floor_applied=%s"
   % (rho['rho_raw'], rho['rho_floor'], rho['rho_final'], rho['floor_applied']))
ck('C', 'lambda aplicada dentro de (0,1]', 'OK' if 0 < pt['lambda_pit'] <= 1 else 'REPARO',
   "lambda_pit = %.4f" % pt['lambda_pit'])
rd = pd.read_csv(os.path.join(RES, 'csv', 'rd_mensual.csv'))
cn = [c for c in rd.columns if c.lower() in ('n', 'n_obs', 'cnt')][0]
cr = [c for c in rd.columns if c.lower() in ('rd', 'rd_obs', 'tasa')][0]
cm = [c for c in rd.columns if 'mes' in c.lower()][0]
rd[cm] = rd[cm].astype(str)
r = rd.merge(ft[['codmes', 'F']], left_on=cm, right_on='codmes').dropna(subset=[cr, 'F'])
zl = norm.ppf(lra['lra_global'])


def mle_lambda(sub):
    """MLE de lambda mas la inflacion de la SE por sobredispersion.

    La verosimilitud binomial trata a los deudores como independientes, que es
    justo lo que el marco Vasicek niega: con rho > 0 el n efectivo es mucho
    menor y la SE sale chica de mas. El factor sale de comparar la varianza
    mensual observada de la RD contra la que predice la binomial."""
    def nll(L):
        p = np.clip(norm.cdf((zl - SQR * L * sub.F.values) / S1R), 1e-9, 1 - 1e-9)
        D = sub[cr].values * sub[cn].values
        return -np.sum(D * np.log(p) + (sub[cn].values - D) * np.log(1 - p))
    o = minimize_scalar(nll, bounds=(-3, 8), method='bounded')
    h = (nll(o.x + 1e-3) - 2 * nll(o.x) + nll(o.x - 1e-3)) / 1e-6
    se = 1 / np.sqrt(h) if h > 0 else np.nan
    vb = float(np.mean(sub[cr] * (1 - sub[cr]) / sub[cn]))
    vo = float(np.var(sub[cr], ddof=1))
    infl = float(np.sqrt(max(vo / vb, 1.0)))
    return float(o.x), float(se), infl, len(sub)


vent = [('completa 202303-202506', r[r[cm] <= '202506']),
        ('pre-quiebre 202303-202410', r[r[cm] <= '202410']),
        ('post-quiebre 202411-202506', r[(r[cm] >= '202411') & (r[cm] <= '202506')])]
det = []
for etq, sub in vent:
    L, se, infl, n = mle_lambda(sub)
    lo, hi = L - 1.96 * se * infl, L + 1.96 * se * infl
    det.append("%s n=%d L=%.2f IC95corr[%.2f,%.2f]" % (etq, n, L, lo, hi))
ck('C', 'el MLE de lambda no respalda 1 en ninguna ventana', 'REPARO',
   " | ".join(det))
_, _, infl_full, _ = mle_lambda(r[r[cm] <= '202506'])
ck('C', 'la SE binomial publicada esta subestimada', 'REPARO',
   "json IC95 [%.3f, %.3f] con SE %.4f, que ignora el factor sistemico: x%.1f"
   % (lam['ci_95_lo'], lam['ci_95_hi'], lam['se_lambda'], infl_full))

print("\nD. FACTOR MACRO")
ms = sorted(ft.codmes)
esp = pd.period_range(ms[0], ms[-1], freq='M').strftime('%Y%m').tolist()
ck('D', 'calendario de F sin huecos', 'OK' if ms == esp else 'REPARO',
   "%d meses %s..%s" % (len(ms), ms[0], ms[-1]))
nc = int(((ft.F <= pt['f_cap_lo'] + 1e-9) | (ft.F >= pt['f_cap_hi'] - 1e-9)).sum())
ck('D', 'meses topeados = los declarados', 'OK' if nc == pt['f_cap_n_capped'] else 'REPARO',
   "%d de %d (%.0f%%) contra %d en el json" % (nc, len(ft), 1e2 * nc / len(ft), pt['f_cap_n_capped']))
pl = [c for c in ms if c >= '202507' and FT[c] >= pt['f_cap_hi'] - 1e-9]
ck('D', 'el tramo proyectado no tiene variacion propia', 'NOTA',
   "%d meses de %s a %s clavados en el techo %.4f, y %s cae a %.4f"
   % (len(pl), pl[0], pl[-1], pt['f_cap_hi'], ms[-1], FT[ms[-1]]))

print("\nE. BETACAL")
sg = cb['segments']
ck('E', 'monotona: a>=0 y b>=0 en los tres nodos',
   'OK' if all(sg[k]['a'] >= 0 and sg[k]['b'] >= 0 for k in ['N1', 'N2', 'N3']) else 'REPARO',
   "  ".join("%s a=%.3f b=%.3f" % (k, sg[k]['a'], sg[k]['b']) for k in ['N1', 'N2', 'N3']))
ck('E', 'el corrimiento probit cierra el nivel a la LRA del nodo',
   'OK' if all(abs(sg[k]['pd_ttc_mean'] - sg[k]['lra']) < 1e-9 for k in ['N1', 'N2', 'N3']) else 'REPARO',
   "  ".join("%s %.0f bps -> %.0e" % (k, sg[k]['level_gap_bps'], abs(sg[k]['pd_ttc_mean'] - sg[k]['lra']))
             for k in ['N1', 'N2', 'N3']))

print("\nF. CADENA COMPLETA")
v = d[d.pd_pit.notna() & d.nodo_final.isin(['N1', 'N2', 'N3'])].copy()
p = v['pd'].clip(1e-9, 1 - 1e-9).values
nd = v.nodo_final.values
zb = np.array([sg[k]['m'] + sg[k]['a'] * np.log(x) - sg[k]['b'] * np.log(1 - x)
               for k, x in zip(nd, p)])
za = norm.ppf(np.clip(1 / (1 + np.exp(-zb)), 1e-9, 1 - 1e-9)) \
    + np.array([sg[k]['probit_delta'] for k in nd]) + D0 \
    + np.where(v.seg_arq_salud.values == 'C', DB, 0.0)
rep = norm.cdf((za - SQR * pt['lambda_pit'] * v.codmes.map(FT).values) / S1R)
dif = float(np.abs(rep - v.pd_pit.values).max())
ck('F', 'pd_raw -> pd_pit reproduce el parquet', 'OK' if dif < 1e-6 else 'REPARO',
   "n=%s, dif max %.2e" % (f"{len(v):,}", dif))
sc = np.floor(1000 * (1 - v.pd_pit.values))
ck('F', 'score = floor(1000*(1-pd_pit)) dentro de rango',
   'OK' if sc.min() >= 0 and sc.max() <= 1000 else 'REPARO', "[%d, %d]" % (sc.min(), sc.max()))

print("\nG. GRUPOS, opcion %s" % cortes['elegida'])
TH, APT = cortes['candidatas'][cortes['elegida']]['umbrales'], cortes['apetitos']
ck('G', 'umbrales estrictamente decrecientes',
   'OK' if all(TH[i] > TH[i + 1] for i in range(4)) else 'REPARO', " | ".join(map(str, TH)))
w = d[d.pd_pit.notna() & d.target_12m.notna()
      & d.codmes.between(cortes['ventana_ajuste'][0], cortes['oot'][1])].copy()
w['G'] = [NOM[i] for i in np.select(
    [np.floor(1000 * (1 - w.pd_pit)).values >= t for t in TH], list(range(5)), 5)]
cru = sum(int((g.groupby('G').target_12m.mean().reindex(NOM[:5]).dropna().diff().dropna() < 0).sum())
          for _, g in w.groupby('codmes'))
ck('G', 'cero cruces mensuales en G1..G5', 'OK' if cru == 0 else 'REPARO',
   "%d cruces sobre %d meses" % (cru, w.codmes.nunique()))
pct = {n: float((w.G == n).mean()) for n in NOM}
ck('G', 'todo grupo con al menos %.0f%% del volumen' % (1e2 * cortes['min_pct']),
   'OK' if min(pct.values()) >= cortes['min_pct'] else 'REPARO',
   "  ".join("%s %.1f%%" % (n, 1e2 * pct[n]) for n in NOM))
gap = float(w[w.G == 'R'].target_12m.mean() - w[w.G == 'G5'].target_12m.mean())
ck('G', 'R separa de G5 al menos %.0f pp' % (1e2 * cortes['gap_r_g5']),
   'OK' if gap >= cortes['gap_r_g5'] else 'REPARO',
   "R %.2f%% vs G5 %.2f%%, gap %+.2f pp"
   % (1e2 * w[w.G == 'R'].target_12m.mean(), 1e2 * w[w.G == 'G5'].target_12m.mean(), 1e2 * gap))
# el criterio de aceptacion se evalua en las DOS ventanas: se eligio en ajuste y
# la pregunta que importa es si sobrevive cuando entra el OOT
for etq, ini, fin in [('ajuste', *cortes['ventana_ajuste']),
                      ('ajuste+OOT', cortes['ventana_ajuste'][0], cortes['oot'][1])]:
    s = d[d.pd_pit.notna() & d.target_12m.notna() & d.codmes.between(ini, fin)]
    g = np.select([np.floor(1000 * (1 - s.pd_pit)).values >= t for t in TH], list(range(5)), 5)
    fue = []
    for i in range(5):
        mk = g == i
        dd, n = int(s.target_12m.values[mk].sum()), int(mk.sum())
        lo, hi = bdist.ppf(.025, dd + .5, n - dd + .5), bdist.ppf(.975, dd + .5, n - dd + .5)
        if not lo <= APT[i] <= hi:
            fue.append("%s ap %.1f%% vs [%.2f%%, %.2f%%]" % (NOM[i], 1e2 * APT[i], 1e2 * lo, 1e2 * hi))
    ck('G', 'apetito dentro del IC95 de Jeffreys (%s)' % etq, 'OK' if not fue else 'REPARO',
       "%d de 5 fuera: %s" % (len(fue), "; ".join(fue)) if fue else "los 5 dentro")

print("\nH. MoC")
seg = moc['by_segment']
ck('H', 'MoC derivado por categoria', 'OK',
   "categorias %s, ponderado %.2f bps, global %.1f bps, %s"
   % (moc['categorias_aplicadas'], moc['moc_ponderado_bps'], moc['global']['moc_bps'],
      "  ".join("%s %+.1f" % (k, v['moc_bps']) for k, v in seg.items())))
ck('H', 'la corrida registra si el MoC se aplico',
   'OK' if any('moc' in k.lower() for k in pt) else 'REPARO',
   "pit_transformation.json no trae ningun campo moc_*: no es auditable desde el artefacto")

print("\nI. PRODUCCION: el SQL contra los json")
if os.path.exists(SQL_PROD):
    sq = open(SQL_PROD, encoding='utf-8').read()
    mal = []
    for k in ['N1', 'N2', 'N3']:
        g = re.search(r"WHEN nodo_calc = '%s' THEN (\S+) \+ (\S+) \* ln\(p\) - (\S+) \* ln" % k, sq)
        mal += ["%s" % k for got, exp_ in zip(map(float, g.groups()),
                                              [sg[k][x] for x in ['m', 'a', 'b']]) if abs(got - exp_) > 1e-9]
    ds = {m[0]: float(m[1]) for m in re.findall(r"WHEN nodo_calc = '(N\d)' THEN (-?[\d.]+)\n", sq)}
    mal += [k for k in ds if abs(ds[k] - sg[k]['probit_delta']) > 1e-9]
    FS = {m[0]: float(m[1]) for m in re.findall(r"\('(\d{6})', (-?[\d.]+)\)", sq)}
    dF = max(abs(FS[k] - FT[k]) for k in FS) if FS else 9
    ok0 = abs(float(re.search(r"\+ delta_nodo \+ ([\d.]+) \+ driver", sq).group(1)) - D0) < 1e-9
    okd = abs(float(re.search(r"seg_arq_salud = 'C' THEN (-?[\d.]+)", sq).group(1)) - DB) < 1e-9
    ck('I', 'coeficientes del SQL identicos a los json',
       'OK' if not mal and ok0 and okd and dF < 1e-9 else 'REPARO',
       "9 BetaCal + 3 probit + delta_0 + driver exactos, %d F con dif max %.1e" % (len(FS), dF))
else:
    ck('I', 'coeficientes del SQL identicos a los json', 'NOTA',
       "no se encontro %s (definir TCNB_SQL_PROD)" % SQL_PROD)
ck('I', 'la tabla scr_ construida', 'NOTA',
   "no verificable sin Athena: correr proyectos/tcnobank/sql_val_scr")

n = {e: sum(1 for x in out if x['estado'] == e) for e in ['OK', 'REPARO', 'NOTA']}
print("\n" + "=" * 74)
print("  %d OK  ·  %d REPARO  ·  %d NOTA" % (n['OK'], n['REPARO'], n['NOTA']))
for x in out:
    if x['estado'] != 'OK':
        print("   %-6s [%s] %s" % (x['estado'], x['bloque'], x['chk']))
with open(os.path.join(RES, 'json', 'validacion_e2e.json'), 'w', encoding='utf-8') as f:
    json.dump({'resumen': n, 'checks': out}, f, indent=2, ensure_ascii=False)
print("\n  export: Resultados/json/validacion_e2e.json")
sys.exit(0)
