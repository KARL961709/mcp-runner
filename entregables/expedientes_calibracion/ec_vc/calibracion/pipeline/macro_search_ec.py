# -*- coding: utf-8 -*-
"""Busqueda de variable macro para EC por criterio DETREND (anti-espurio): sobre Phinv(RD) removida la
tendencia, cuanto aporta cada macro (ciclo dev12, lags 0-2). Familias BCRP relevantes + inflacion baseline.
Agregada (55m) y NODO 2 (21m). NO usa R2 crudo (espurio). Reporta top + mejor por familia + signo."""
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy.stats import norm
Phinv = norm.ppf; clp = lambda p: np.clip(p, 1e-6, 1 - 1e-6)
DIC = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/TCNOBANK/ENTREGA_TCNB/Data/macro_bcrp_v2_diccionario.csv"
BCRP = r"C:/Users/CARLOS/Documents/2026/GDM/Origen_Bank_BN_CALIBRACION_ALINEADA/macro/bcrp_e2ea_rsk.csv"
INFL = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/TCNOBANK/ENTREGA_TCNB/Data/macro_tcnb.csv"
ROOT = r"C:/Users/CARLOS/Documents/2026/GDM/Calibración/New/EC VC/calibracion"

rd = pd.read_csv(ROOT + '/outputs/csv/rd_ec_ag.csv', dtype={'codmes': str}).set_index('codmes')['rd_ag']
FAM_OK = ['Actividad / PBI', 'Empleo / ingresos', 'Inversión / consumo', 'Expectativas / confianza',
          'Inflación / precios', 'Inflación subyacente', 'Tipo de cambio', 'Commodities', 'Expectativas de inflación']
dic = pd.read_csv(DIC, encoding='utf-8', encoding_errors='replace')
tick_fam = dic.drop_duplicates('ticker').set_index('ticker')['familia_macro'].to_dict()
tick_nom = dic.drop_duplicates('ticker').set_index('ticker')['nombre'].to_dict()
oktk = set(t for t, f in tick_fam.items() if f in FAM_OK)

b = pd.read_csv(BCRP); b.columns = [c.strip('"').strip() for c in b.columns]
b['codmes'] = b['codmes'].astype(str); b = b[b.ticker.isin(oktk)]
piv = b.pivot_table(index='codmes', columns='ticker', values='valor', aggfunc='last').sort_index()
print('BCRP relevante: %d tickers, %d meses %s..%s' % (piv.shape[1], piv.shape[0], piv.index.min(), piv.index.max()))


def detrend_score(y_idx, x):
    """aporte de x sobre la tendencia en Phinv(RD), + signo del coef."""
    df = pd.DataFrame({'z': Phinv(clp(rd.reindex(y_idx).values)), 'x': x.reindex(y_idx).values, 't': np.arange(len(y_idx))}).dropna()
    if len(df) < 12 or df.x.std() == 0:
        return None
    z, t, xv = df.z.values, df.t.values, df.x.values

    def r2(cols):
        X = np.column_stack([np.ones(len(z))] + cols); bcoef = np.linalg.lstsq(X, z, rcond=None)[0]
        return 1 - ((z - X @ bcoef) ** 2).sum() / ((z - z.mean()) ** 2).sum(), bcoef
    r2f, bf = r2([t, xv]); r2t, _ = r2([t])
    return dict(aporta=r2f - r2t, signo=np.sign(bf[2]), n=len(df))


idx = rd.index
rows = []
for tk in piv.columns:
    s = piv[tk]
    ma12 = s.rolling(12, min_periods=6).mean(); dev = s - ma12          # ciclo dev12
    for lag in [0, 1, 2]:
        sc = detrend_score(idx, dev.shift(lag))
        if sc:
            rows.append(dict(ticker=tk, familia=tick_fam.get(tk, '?'), nombre=str(tick_nom.get(tk, ''))[:40],
                             transf='dev12', lag=lag, aporta=round(sc['aporta'], 3), signo=int(sc['signo']), n=sc['n']))
R = pd.DataFrame(rows).sort_values('aporta', ascending=False)

# baseline inflacion
infl = pd.read_csv(INFL, dtype={'codmes': str}).set_index('codmes')['infl']
ma3 = infl.rolling(3, min_periods=1).mean()
sc_infl = detrend_score(idx, ma3 - ma3.rolling(12, min_periods=6).mean())
print('\n=== BASELINE inflacion (MA3, ciclo dev12) aporta sobre tendencia = %.3f ===' % (sc_infl['aporta'] if sc_infl else np.nan))
print('\n=== TOP 15 candidatos por DETREND (agregada 55m) ===')
print(R.head(15).to_string(index=False))
print('\n=== MEJOR por familia ===')
print(R.sort_values('aporta', ascending=False).groupby('familia').head(1).sort_values('aporta', ascending=False).to_string(index=False))
R.to_csv(ROOT + '/outputs/csv/macro_search_ag.csv', index=False)
print('\n-> macro_search_ag.csv (%d combos)' % len(R))
PY