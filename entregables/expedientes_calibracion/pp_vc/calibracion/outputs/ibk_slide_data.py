# -*- coding: utf-8 -*-
"""Datos para la lamina comparativa Inflacion vs IBK+ (ventana comun 2022-2025, ser justos).
Ambos: probit(rd_ssff_clean) ~ X, X = IPC MA3 (+) / IBK+ nac MA3 (signo inverso) / IBK+ raw.
Salida JSON para el generador de la lamina."""
import os, sys, json
import numpy as np, pandas as pd
from scipy.stats import norm
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from reg import ols_hac, probit
TCNB = r"C:\Users\CARLOS\Documents\2026\GDM\Calibración\New\TCNOBANK\ENTREGA_TCNB\Data"
Phi = norm.cdf
IBK = {'202201':4.4,'202202':9.3,'202203':6.1,'202204':5.6,'202205':5.3,'202206':3.6,'202207':3.0,'202208':2.1,'202209':2.5,'202210':3.3,'202211':1.9,'202212':1.0,'202301':2.0,'202302':0.3,'202303':-0.1,'202304':0.2,'202305':0.6,'202306':0.3,'202307':0.4,'202308':0.1,'202309':-0.2,'202310':-0.6,'202311':-0.5,'202312':0.3,'202401':0.8,'202402':1.2,'202403':1.1,'202404':1.4,'202405':2.1,'202406':2.3,'202407':2.8,'202408':2.9,'202409':3.4,'202410':3.8,'202411':4.3,'202412':4.0,'202501':4.0,'202502':3.6,'202503':3.8,'202504':4.0,'202505':3.7,'202506':3.3,'202507':3.3,'202508':3.6,'202509':3.8,'202510':3.7,'202511':4.0,'202512':3.9,'202601':3.9,'202602':3.8,'202603':3.7,'202604':4.0,'202605':3.3,'202606':3.1,'202607':3.2,'202608':3.3,'202609':3.4,'202610':3.2}

S = pd.read_csv(os.path.join(ROOT, 'outputs', 'csv', 'rd_series_ppvc.csv'), dtype={'codmes': str})
ipc = pd.read_csv(os.path.join(TCNB, 'macro_tcnb.csv'), dtype={'codmes': str})
ipc = ipc[ipc.fuente == 'observado'].set_index('codmes')['infl']
ipc_ma3 = ipc.rolling(3, min_periods=1).mean()
ibk_s = pd.Series(IBK); ibk_ma3 = ibk_s.rolling(3, min_periods=1).mean()
S['ipc_ma3'] = S['codmes'].map(ipc_ma3); S['ibk'] = S['codmes'].map(IBK); S['ibk_ma3'] = S['codmes'].map(ibk_ma3)
TGT = 'rd_ssff_clean'
LO, HI = '202201', '202507'
m = S[(S.codmes >= LO) & (S.codmes <= HI)].dropna(subset=[TGT, 'ibk', 'ipc_ma3']).copy()
y = probit(m[TGT].values)

BUCK = [('subida 2022', '202201', '202212'), ('baja 2023-24', '202301', '202412'), ('reciente 2025', '202501', '202507')]


def fit_one(col):
    x = m[col].values
    r = ols_hac(y, x, maxlags=4)
    a, b = r['beta'][0], r['beta'][1]
    fit = Phi(a + b * m[TGT].map(lambda v: 0).values * 0 + (a * 0))  # placeholder
    fitm = Phi(a + b * x)
    mae = float(np.mean(np.abs(fitm - m[TGT].values)) * 1e4)
    se = r['se'][1]; t = b / se
    est = {}
    for tag, lo, hi in BUCK:
        sl = ((m.codmes >= lo) & (m.codmes <= hi)).values
        est[tag] = float(np.mean(np.abs(fitm[sl] - m[TGT].values[sl])) * 100) if sl.sum() >= 3 else None
    return dict(a=float(a), b=float(b), r2=float(r['r2']), t=float(t), p=float(r['p'][1]),
                dw=float(r['dw']), corr=float(np.corrcoef(x, y)[0, 1]), mae=mae, est=est)


res = {'ipc_ma3': fit_one('ipc_ma3'), 'ibk_ma3': fit_one('ibk_ma3'), 'ibk_raw': fit_one('ibk')}

# series para el chart: 202201..202610 (fitted donde exista el regresor)
meses = ['%04d%02d' % (y_, mo) for y_ in range(2022, 2027) for mo in range(1, 13) if '%04d%02d' % (y_, mo) <= '202610']
ser = []
for cm in meses:
    row = {'cm': cm}
    r1 = S[S.codmes == cm]
    row['rd_sys'] = float(r1[TGT].iloc[0]) if len(r1) and pd.notna(r1[TGT].iloc[0]) and cm <= HI else None
    row['rd_ibk'] = float(r1['rd_ibk_clean'].iloc[0]) if len(r1) and pd.notna(r1['rd_ibk_clean'].iloc[0]) and cm <= HI else None
    row['n'] = int(r1['n_ssff'].iloc[0]) if len(r1) and pd.notna(r1['n_ssff'].iloc[0]) else None
    ip = ipc_ma3.get(cm); ik = ibk_ma3.get(cm)
    row['fit_ipc'] = float(Phi(res['ipc_ma3']['a'] + res['ipc_ma3']['b'] * ip)) if pd.notna(ip) else None
    row['fit_ibk'] = float(Phi(res['ibk_ma3']['a'] + res['ibk_ma3']['b'] * ik)) if ik is not None and pd.notna(ik) else None
    row['ibk_raw'] = float(IBK.get(cm)) if cm in IBK else None
    ipraw = ipc.get(cm)
    row['ipc_raw'] = float(ipraw) if ipraw is not None and pd.notna(ipraw) else None
    im3 = ibk_ma3.get(cm)
    row['ibk_ma3v'] = float(im3) if im3 is not None and pd.notna(im3) else None
    ser.append(row)

out = {'window': [LO, HI], 'n': len(m), 'target': TGT, 'fit': res, 'serie': ser}
json.dump(out, open(os.path.join(ROOT, 'outputs', 'json', 'ibk_slide.json'), 'w'), indent=1)
print('n=%d  ventana %s-%s' % (len(m), LO, HI))
for k, v in res.items():
    print('  %-9s R2=%.3f t=%+.2f p=%.1e MAE=%.0fbps corr=%+.3f est=%s' %
          (k, v['r2'], v['t'], v['p'], v['mae'], v['corr'], {kk: (round(x, 2) if x else x) for kk, x in v['est'].items()}))
print('serie: %d meses %s..%s' % (len(ser), ser[0]['cm'], ser[-1]['cm']))
