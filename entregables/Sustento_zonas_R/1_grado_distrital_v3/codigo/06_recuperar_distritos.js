'use strict';
// 06 Recuperar distritos: los distritos con exposicion CENEPRED que no estan en distrito_cuenca (sin emergencias SINPAD
//    2019-2025) se ubican en una cuenca con el centroide de su poligono distrital.
// Entradas: trabajo/distrito_cuenca.csv, trabajo/cenepred_exposicion_distrito.csv,
//           fuentes/limites_distritales/peru_dist.geojson, fuentes/ana_cuencas/cuencas.geojson
// Salida  : trabajo/recuperados.json (u, dep, dist, cuenca), ordenado por poblacion CENEPRED descendente
const fs = require('fs');
const { rutas, pad, uq, leerCsv, prepararPoligonos, buscarCuenca } = require('./lib/comun.js');
const { F, T } = rutas();

const dc = leerCsv(T('distrito_cuenca.csv'));
const enBase = new Set(dc.rows.map(c => pad(c[dc.ix.ubigeo])));
const CE = {};
leerCsv(T('cenepred_exposicion_distrito.csv')).rows.forEach(c => { CE[pad(c[0])] = { dep: uq(c[1]), dist: uq(c[3]), pob: +c[4] || 0 }; });
const missing = Object.keys(CE).filter(u => !enBase.has(u));

// Centroide = promedio simple de los vertices del poligono distrital.
function centroid(geom) {
  let x = 0, y = 0, n = 0;
  const eat = r => r.forEach(([a, b]) => { x += a; y += b; n++; });
  if (geom.type === 'Polygon') geom.coordinates.forEach(eat); else geom.coordinates.forEach(p => p.forEach(eat));
  return [x / n, y / n];
}
const cen = {};
JSON.parse(fs.readFileSync(F('limites_distritales', 'peru_dist.geojson'), 'utf8')).features.forEach(f => {
  if (f && f.geometry && f.properties && f.properties.IDDIST) cen[pad(f.properties.IDDIST)] = centroid(f.geometry);
});
const polys = prepararPoligonos(JSON.parse(fs.readFileSync(F('ana_cuencas', 'cuencas.geojson'), 'utf8')));
const findUH = u => { const xy = cen[u]; return xy ? buscarCuenca(polys, xy[0], xy[1]) : null; };

const recCuenca = {};
missing.forEach(u => {
  const uh = findUH(u);
  recCuenca[u] = uh ? (uh.NOMB_UH_N3 || uh.NIVEL3 || uh.NOMBRE || '') : '(fuera)';
});
// Lurigancho-Chosica: el centroide cae en los Andes altos; el distrito poblado esta en el valle del Rimac.
// Aqui se escribe con tilde; el paso 07 lo sobrescribe sin tilde (ver nota en 07).
if (recCuenca['150118']) recCuenca['150118'] = 'Cuenca Rímac';

const res = missing.sort((a, b) => CE[b].pob - CE[a].pob).map(u => ({ u, dep: CE[u].dep, dist: CE[u].dist, cuenca: recCuenca[u] }));
fs.writeFileSync(T('recuperados.json'), JSON.stringify(res), 'utf8');
console.log('distritos recuperados: ' + res.length);
