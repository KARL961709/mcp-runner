# Apoyo de los notebooks: consulta, medidas y graficos
import textwrap
import types
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

VERDE, TINTA, GRIS, LINEA, AZUL, NARANJA, ROJO = '#067A38', '#0F191E', '#6F777B', '#D9DADB', '#0039A6', '#ED5A25', '#B81E16'
LETRA = next(n for n in ('Poppins', 'Segoe UI', 'Arial', 'DejaVu Sans') if n in {f.name for f in font_manager.fontManager.ttflist})
plt.rcParams.update({'font.family': LETRA, 'font.size': 11, 'text.color': TINTA, 'axes.labelcolor': GRIS, 'xtick.color': TINTA, 'ytick.color': TINTA,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': LINEA, 'axes.grid': False, 'figure.dpi': 110})

NOMBRE = {
 'x_pct_graves': ('Viviendas graves en Niños pasados', '%'), 'x_pct_afectadas': ('Viviendas afectadas en Niños pasados', '%'), 'x_ninos_golpeado': ('Parte de los Niños que lo dañaron', ''),
 'x_golpeado_ultimos': ('Daño en los Niños más recientes', ''), 'x_lluvia_anomala': ('Lluvia en Niños pasados (0 = normal)', ''), 'x_sequia_frecuencia': ('Frecuencia de sequía', ''), 'x_sequia_cultivo': ('Cultivo destruido por sequía', '%'),
 'x_defensas_km': ('Defensas ribereñas', 'km'), 'x_flg_lluvia': ('Tuvo daño por lluvia', ''), 'x_flg_graves': ('Tuvo viviendas graves', ''), 'x_flg_sequia': ('Tuvo sequía', ''), 'x_flg_sequia_cultivo': ('Perdió cultivo por sequía', ''), 'x_flg_sequia_tras_nino': ('Sequía después de El Niño 2017', ''),
 'x_altitud': ('Altitud', 'm'), 'x_pendiente': ('Pendiente', 'grados'), 'x_desnivel': ('Desnivel', 'm'), 'x_dist_mar_km': ('Distancia al mar', 'km'), 'x_dist_rio_km': ('Distancia al río', 'km'), 'x_pct_ccpp_rio_500m': ('Poblados a 500 m de un río', ''), 'x_pct_ccpp_rio_1km': ('Poblados a 1 km de un río', ''),
 'x_area_aguas_arriba': ('Tamaño de la cuenca de arriba', ''), 'x_pacifico': ('Vertiente del Pacífico', ''), 'x_viviendas': ('Viviendas ocupadas', ''), 'x_pea': ('Personas ocupadas', ''), 'x_empleo_agro': ('Empleo en agro y pesca', '%'), 'x_empleo_comercio': ('Empleo en comercio', '%'),
 'x_empleo_construccion': ('Empleo en construcción', '%'), 'x_empleo_servicios': ('Empleo en servicios', '%'), 'x_viv_pared_noble': ('Viviendas de material noble', '%'), 'x_viv_piso_tierra': ('Viviendas con piso de tierra', '%'), 'x_viv_agua_red': ('Viviendas con agua de red', '%'),
 'x_viv_desague_red': ('Viviendas con desagüe', '%'), 'x_viv_luz': ('Viviendas con luz', '%'), 'cmp_r_actual': ('R actual', ''), 'cmp_r_propuesta': ('R propuesta', ''), 'sd_lluvia_r': ('R solo de lluvia', ''), 'sd_sequia_r': ('R solo de sequía', ''),
 'si_estres_propuesta': ('Score indirecto', ''), 'es_estres_propuesta': ('Estrés conjunto', ''), 'sd_graves_2023': ('Viviendas graves reales 2023-24', '%'), 'sd_afectadas_2023': ('Viviendas afectadas reales 2023-24', '%')}
nombre = lambda v: NOMBRE.get(v, (v, ''))[0]

def altas_por_mes(query_athena, tabla='disc_model_owner.t_fen_modelo_altas'):
    """Altas y malos por distrito, entidad, producto y mes. Esperados = altas por la mora media de su entidad, producto y mes."""
    d = query_athena(f"""SELECT ubigeo, entidad, producto, codmes, COUNT(*) AS altas, SUM(y_12m) AS malos
FROM {tabla}
WHERE usar = 1
GROUP BY ubigeo, entidad, producto, codmes""", 'disc_model_owner')
    if d is None or len(d) == 0:
        raise RuntimeError('La consulta falló. Revisar el mensaje de arriba.')
    d['altas'], d['malos'], d['codmes'] = d.altas.astype(float), d.malos.astype(float), d.codmes.astype(int)
    s = d.groupby(['entidad', 'producto', 'codmes'])[['malos', 'altas']].transform('sum')
    d['esperados'] = d.altas * s.malos / s.altas
    return d

def por_distrito(d, desde, hasta, entidad):
    g = d[d.codmes.between(desde, hasta) & (d.entidad == entidad)].groupby('ubigeo')[['altas', 'malos', 'esperados']].sum()
    g = g[g.esperados > 0]
    return g.assign(mora_relativa=g.malos / g.esperados)

def lee_distritos(archivo='x_distrito_final.csv'):
    """Variables por distrito con lo que se sabía antes de Yaku."""
    x = pd.read_csv(archivo, dtype={'ubigeo': str}).set_index('ubigeo')
    return x[[c for c in x if not c.endswith('_d')]].rename(columns=lambda c: c[:-2] if c.endswith('_a') else c)

def rango(x, w):
    """Puesto de cada valor, con peso; los empates comparten puesto."""
    _, i = np.unique(np.asarray(x, float), return_inverse=True)
    p = np.bincount(i, weights=w)
    return (np.cumsum(p) - p / 2)[i]

def correlacion(a, b, w):
    w = np.asarray(w, float); a, b = rango(a, w), rango(b, w); a, b = a - np.average(a, weights=w), b - np.average(b, weights=w)
    d = np.sqrt((w * a * a).sum() * (w * b * b).sum())
    return 100 * (w * a * b).sum() / d if d > 0 else np.nan

def margen(f, t, veces=200, semilla=1):
    """Repite la medida cambiando las provincias de la muestra y devuelve el rango del 95 %."""
    r = np.random.default_rng(semilla); p = t.index.str[:4].values; u = np.unique(p); donde = {k: np.where(p == k)[0] for k in u}
    c = {k: t[k].values for k in t}
    v = []
    for _ in range(veces):
        i = np.concatenate([donde[k] for k in r.choice(u, len(u))]); v.append(f(types.SimpleNamespace(**{k: a[i] for k, a in c.items()})))
    return np.nanpercentile(v, [2.5, 97.5])

def titulo(ax, t, s=''):
    ax.set_title(t + ('\n' if s else ''), loc='left', fontsize=15, fontweight='bold', color=TINTA, pad=14)
    if s: ax.text(0, 1.02, s, transform=ax.transAxes, fontsize=11, color=GRIS, va='bottom')

def barras(t, valor, bajo=None, alto=None, titulo_='', sub='', eje='', color=None, ax=None):
    ax = ax or plt.subplots(figsize=(10.5, .42 * len(t) + 1.6))[1]; y = np.arange(len(t))[::-1]; v = t[valor].values
    ax.barh(y, v, color=color if color is not None else [VERDE if x < 0 else NARANJA for x in v], height=.62)
    lim = np.nanmax(np.abs(np.r_[v, t[bajo] if bajo else 0, t[alto] if alto else 0])) or 1
    if bajo: ax.hlines(y, t[bajo], t[alto], color=TINTA, lw=1.4)
    for i, x in zip(y, v):
        fin = (t[alto].iloc[len(t) - 1 - i] if x >= 0 else t[bajo].iloc[len(t) - 1 - i]) if bajo else x
        fin = max(fin, x, 0) if x >= 0 else min(fin, x, 0)
        ax.text(fin + (.02 if x >= 0 else -.02) * lim, i, f'{x:+.0f}' if abs(x) >= .5 else '0', va='center', ha='left' if x >= 0 else 'right', fontsize=11, fontweight='bold')
    ax.axvline(0, color=GRIS, lw=1); ax.set_yticks(y, t.index); ax.set_xlim(-1.25 * lim if (v < 0).any() or (bajo and (t[bajo] < 0).any()) else 0, 1.2 * lim)
    ax.set_xticks([]); ax.spines[['bottom', 'left']].set_visible(False); ax.tick_params(length=0); ax.set_xlabel(eje); titulo(ax, titulo_, sub)
    return ax

def _numero(v):
    return f'{v:,.0f}' if abs(v) >= 100 else f'{v:.1f}' if abs(v) >= 2 else f'{v:.2f}'

def _color(r):
    return VERDE if r < .9 else '#7FC79B' if r < .97 else '#E8ECEF' if r <= 1.03 else '#FFBF6B' if r <= 1.15 else NARANJA if r <= 1.25 else ROJO

def podar(modelo, x, y, w, hojas):
    """Recorta el árbol hasta dejar el número de grupos pedido."""
    from sklearn.base import clone
    for a in modelo.cost_complexity_pruning_path(x, y, sample_weight=w).ccp_alphas:
        m = clone(modelo).set_params(ccp_alpha=a).fit(x, y, sample_weight=w)
        if m.get_n_leaves() <= hojas: return m

def fuera_de_provincia(modelo, x, y, w, semilla=0, partes=5):
    """Estima cada distrito con un modelo que no vio su provincia."""
    from sklearn.base import clone
    p = x.index.str[:4]; u = np.random.default_rng(semilla).permutation(np.unique(p)); g = p.map({k: i % partes for i, k in enumerate(u)}); s = pd.Series(index=x.index, dtype=float)
    for k in range(partes):
        e = (g != k) & x.index.isin(y.index); i = x.index[e]
        s[g == k] = clone(modelo).fit(x.loc[i], y[i], w[i]).predict(x[g == k])
    return s

def dibuja_arbol(modelo, columnas, titulo_, sub, pie=None, guarda=None):
    """Dibuja el arbol con preguntas en palabras. Si = rama izquierda."""
    t = modelo.tree_; pos, hojas = {}, []
    def ubica(n, h):
        if t.children_left[n] < 0: pos[n] = (len(hojas), h); hojas.append(n); return
        ubica(t.children_left[n], h + 1); ubica(t.children_right[n], h + 1)
        pos[n] = ((pos[t.children_left[n]][0] + pos[t.children_right[n]][0]) / 2, h)
    ubica(0, 0); prof = max(h for _, h in pos.values()); pos = {n: (x, prof if n in hojas else h) for n, (x, h) in pos.items()}
    fig, ax = plt.subplots(figsize=(max(9.5, 2.75 * len(hojas)), 2.05 * (prof + 1) + 1)); W, H = .90, .62; letra = {n: chr(65 + i) for i, n in enumerate(hojas)}
    for n, (x, h) in pos.items():
        if n in letra: continue
        for hijo, dice in ((t.children_left[n], 'Sí'), (t.children_right[n], 'No')):
            a, b = pos[hijo]; ym = -h - H / 2 - .13
            ax.plot([x, x, a, a], [-h - H / 2, ym, ym, -b + H / 2], color='#8FA3B5', lw=1.8, zorder=1, solid_joinstyle='round')
            ax.text(a, ym, dice, ha='center', va='center', fontsize=10.5, fontweight='bold', color=GRIS, bbox=dict(fc='white', ec='none', pad=2.5), zorder=3)
    for n, (x, h) in pos.items():
        r = t.value[n][0][0]; hoja = n in letra; fc = _color(r) if hoja else 'white'; tc = 'white' if hoja and fc in (VERDE, NARANJA, ROJO) else TINTA
        ax.add_patch(FancyBboxPatch((x - W / 2, -h - H / 2), W, H, boxstyle='round,pad=0,rounding_size=.06', fc=fc, ec=fc if hoja else '#8FA3B5', lw=1.5, zorder=2, mutation_aspect=.8))
        if hoja:
            ax.text(x, -h + .22, f'Grupo {letra[n]}', ha='center', va='center', fontsize=11, color=tc, zorder=4)
            ax.text(x, -h + .05, f'{100 * (r - 1):+.0f} %', ha='center', va='center', fontsize=20, fontweight='bold', color=tc, zorder=4)
            ax.text(x, -h - .17, (pie or {}).get(letra[n], ''), ha='center', va='center', fontsize=10, linespacing=1.35, color=tc, zorder=4)
        else:
            nom, uni = NOMBRE.get(columnas[t.feature[n]], (columnas[t.feature[n]], ''))
            ax.text(x, -h + .1, '\n'.join(textwrap.wrap(nom, 22)), ha='center', va='center', fontsize=11, color=TINTA, zorder=4)
            ax.text(x, -h - .2, f'¿{_numero(t.threshold[n])} {uni} o menos?'.replace(' ?', '?').replace('  ', ' '), ha='center', va='center', fontsize=11.5, fontweight='bold', color=VERDE, zorder=4)
    ax.set_xlim(-.6, len(hojas) - .4); ax.set_ylim(-prof - .42, .42); ax.axis('off'); titulo(ax, titulo_, sub)
    if guarda: fig.savefig(guarda, dpi=150, bbox_inches='tight', facecolor='white')
    plt.show()
    return {n: letra[n] for n in hojas}

def reglas(modelo, columnas, letras):
    """La regla de cada grupo en palabras."""
    t = modelo.tree_; sal = {}
    def baja(n, lim):
        if n in letras:
            sal[letras[n]] = ' y '.join(f"{nombre(c)} " + (f'entre {_numero(a)} y {_numero(b)}' if a > -np.inf and b < np.inf else f'hasta {_numero(b)}' if b < np.inf else f'más de {_numero(a)}') + (f' {NOMBRE.get(c, ("", ""))[1]}').rstrip() for c, (a, b) in lim.items()); return
        c, u = columnas[t.feature[n]], t.threshold[n]; a, b = lim.get(c, (-np.inf, np.inf))
        baja(t.children_left[n], {**lim, c: (a, min(b, u))}); baja(t.children_right[n], {**lim, c: (max(a, u), b)})
    baja(0, {}); return sal

def lineas_grupos(t, titulo_, sub, colores):
    """t: filas = grupos, columnas = momentos. Mora relativa en %."""
    fig, ax = plt.subplots(figsize=(10.5, 4.6)); n = t.shape[1]; fin = t.iloc[:, -1].sort_values(); y = fin.values.copy(); paso = .055 * (t.values.max() - t.values.min())
    for i in range(1, len(y)): y[i] = max(y[i], y[i - 1] + paso)
    for g, f in t.iterrows(): ax.plot(range(n), f.values, color=colores[g], lw=3, marker='o', ms=8)
    for g, k in zip(fin.index, y): ax.text(n - 1 + .06, k, f'{g}  {fin[g]:+.0f} %', va='center', color=colores[g], fontweight='bold')
    ax.axhline(0, color=GRIS, lw=1, ls='--'); ax.text(-.12, 0, 'promedio', ha='right', va='center', fontsize=10, color=GRIS)
    ax.set_xticks(range(n), t.columns); ax.set_xlim(-.1, n - 1 + .5); ax.set_yticks([]); ax.spines[['left', 'bottom']].set_visible(False); ax.tick_params(length=0); titulo(ax, titulo_, sub); plt.show()

def tabla(t, formato=None):
    s = t.style.set_table_styles([{'selector': 'th', 'props': [('background-color', TINTA), ('color', 'white'), ('text-align', 'left'), ('padding', '7px 12px'), ('font-weight', '600')]},
                                  {'selector': 'td', 'props': [('padding', '7px 12px'), ('text-align', 'left'), ('border-bottom', '1px solid ' + LINEA), ('white-space', 'pre-wrap')]}])
    return s.format(formato) if formato else s

def grupos(d, grupo, veces=200, semilla=1):
    """Mora real entre esperada de cada grupo, en % sobre el promedio, con su margen."""
    r = np.random.default_rng(semilla); p = d.index.str[:4]; q = d.assign(g=grupo, p=p).groupby(['p', 'g'], observed=True)[['malos', 'esperados']].sum().unstack(fill_value=0)
    m, e = q['malos'].values, q['esperados'].values; k = [r.integers(0, len(q), len(q)) for _ in range(veces)]
    with np.errstate(all='ignore'):
        v = 100 * (np.array([m[i].sum(0) / e[i].sum(0) for i in k]) - 1); a = np.nanpercentile(v, [2.5, 97.5], axis=0)
    return pd.DataFrame({'valor': 100 * (m.sum(0) / e.sum(0) - 1), 'bajo': a[0], 'alto': a[1], 'distritos': d.groupby(np.asarray(grupo), observed=True).size().reindex(q['malos'].columns).values}, index=q['malos'].columns)

def subida(antes, despues, grupo, veces=200, semilla=1):
    """Cuánto cambió la mora relativa de cada grupo entre dos periodos, en %, con su margen."""
    r = np.random.default_rng(semilla); j = lambda d: d.assign(g=grupo.reindex(d.index), p=d.index.str[:4]).groupby(['p', 'g'], observed=True)[['malos', 'esperados']].sum().unstack(fill_value=0)
    a, b = j(antes).align(j(despues), join='outer', fill_value=0); f = lambda i: (b['malos'].values[i].sum(0) / b['esperados'].values[i].sum(0)) / (a['malos'].values[i].sum(0) / a['esperados'].values[i].sum(0)) * 100 - 100
    with np.errstate(all='ignore'):
        v = np.nanpercentile([f(r.integers(0, len(a), len(a))) for _ in range(veces)], [2.5, 97.5], axis=0); x = f(np.arange(len(a)))
    return pd.DataFrame({'valor': x, 'bajo': v[0], 'alto': v[1], 'distritos': grupo.reindex(despues.index).value_counts().reindex(a['malos'].columns).values}, index=a['malos'].columns)

def escalera(ax, t, titulo_, sub, colores):
    """Barras verticales: % con otro daño serio en cada tramo, con margen."""
    x = np.arange(len(t)); ax.bar(x, t.valor, color=colores, width=.66); ax.vlines(x, t.bajo, t.alto, color=TINTA, lw=1.5)
    for i, (v, a) in enumerate(zip(t.valor, t.alto)): ax.text(i, a + 1.5, f'{v:.0f} %', ha='center', fontsize=14, fontweight='bold')
    ax.set_xticks(x, [f'{i}\n{n:,} casos' for i, n in zip(t.index, t.casos)]); ax.set_yticks([]); ax.spines['left'].set_visible(False); ax.tick_params(length=0); ax.set_ylim(0, 1.18 * t.alto.max()); titulo(ax, titulo_, sub)
