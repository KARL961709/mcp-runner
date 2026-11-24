'use strict';
// Utilidades comunes: rutas (fuentes/ y trabajo/ por argumento), lectura de CSV simple y geometria.
const fs = require('fs');
const path = require('path');

function rutas() {
  const [fuentes, trabajo] = process.argv.slice(2);
  if (!fuentes || !trabajo) {
    console.error('Uso: node ' + path.basename(process.argv[1]) + ' <carpeta_fuentes> <carpeta_trabajo>');
    process.exit(2);
  }
  fs.mkdirSync(trabajo, { recursive: true });
  return { F: (...p) => path.join(fuentes, ...p), T: (...p) => path.join(trabajo, ...p) };
}

const BOM = '﻿';
const pad = u => String(u || '').replace(/\D/g, '').padStart(6, '0');
const uq = x => (x || '').replace(/^"|"$/g, '');
const norm = s => uq(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toUpperCase().replace(/[^A-Z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim();

// CSV sin comillas embebidas: split por coma; ix = posicion de cada columna.
function leerCsv(f) {
  const L = fs.readFileSync(f, 'utf8').trim().split(/\r?\n/);
  const H = L[0].replace(/^﻿/, '').split(',');
  const ix = {};
  H.forEach((h, i) => ix[h] = i);
  return { rows: L.slice(1).map(l => l.split(',')), ix };
}

// Poligonos de cuencas con caja envolvente; punto en poligono por regla par-impar sobre todos los anillos.
function prepararPoligonos(geojson) {
  return geojson.features.map(f => {
    let mnx = 1e9, mny = 1e9, mxx = -1e9, mxy = -1e9;
    const eat = r => r.forEach(([x, y]) => { if (x < mnx) mnx = x; if (x > mxx) mxx = x; if (y < mny) mny = y; if (y > mxy) mxy = y; });
    if (f.geometry.type === 'Polygon') f.geometry.coordinates.forEach(eat);
    else f.geometry.coordinates.forEach(p => p.forEach(eat));
    return { p: f.properties, g: f.geometry, bb: [mnx, mny, mxx, mxy] };
  });
}
function enAnillo(x, y, r) {
  let c = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const xi = r[i][0], yi = r[i][1], xj = r[j][0], yj = r[j][1];
    if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)) c = !c;
  }
  return c;
}
function enPoligono(x, y, rings) {
  let c = false;
  for (const r of rings) if (enAnillo(x, y, r)) c = !c;
  return c;
}
function contiene(x, y, P) {
  if (x < P.bb[0] || x > P.bb[2] || y < P.bb[1] || y > P.bb[3]) return false;
  if (P.g.type === 'Polygon') return enPoligono(x, y, P.g.coordinates);
  return P.g.coordinates.some(poly => enPoligono(x, y, poly));
}
// Primera cuenca (en el orden del geojson) que contiene el punto.
function buscarCuenca(polys, lon, lat) {
  for (const P of polys) if (contiene(lon, lat, P)) return P.p;
  return null;
}

module.exports = { rutas, BOM, pad, uq, norm, leerCsv, prepararPoligonos, buscarCuenca };
