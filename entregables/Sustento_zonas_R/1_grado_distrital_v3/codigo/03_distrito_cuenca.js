'use strict';
// 03 Distrito -> cuenca: ubica el punto lat/lon de cada distrito del maestro en las Unidades Hidrograficas de la ANA.
// Entradas: fuentes/ana_cuencas/cuencas.geojson, trabajo/distrito_master_reconciliado.csv
// Salida  : trabajo/distrito_cuenca.csv (maestro + vertiente, cuenca_n3, cuenca_nombre, uh_codigo)
const fs = require('fs');
const { rutas, BOM, prepararPoligonos, buscarCuenca } = require('./lib/comun.js');
const { F, T } = rutas();

const polys = prepararPoligonos(JSON.parse(fs.readFileSync(F('ana_cuencas', 'cuencas.geojson'), 'utf8')));

const rows = fs.readFileSync(T('distrito_master_reconciliado.csv'), 'utf8').trim().split(/\r?\n/);
const H = rows[0].replace(/^﻿/, '').split(',');
const idx = {};
H.forEach((h, i) => idx[h] = i);
const out = [H.concat(['vertiente', 'cuenca_n3', 'cuenca_nombre', 'uh_codigo']).join(',')];
let asign = 0, sin = 0;
for (const line of rows.slice(1)) {
  const c = line.split(',');
  const uh = buscarCuenca(polys, +c[idx.lon], +c[idx.lat]);
  if (uh) {
    asign++;
    const vert = uh.NOMB_UH_N1 || uh.NIVEL1;
    out.push(line + ',' + ['"' + vert + '"', '"' + (uh.NOMB_UH_N3 || uh.NIVEL3 || '') + '"', '"' + (uh.NOMBRE || '') + '"', '"' + (uh.CODIGO || '') + '"'].join(','));
  } else {
    sin++;
    out.push(line + ',"(fuera)","","",""');
  }
}
fs.writeFileSync(T('distrito_cuenca.csv'), BOM + out.join('\r\n'), 'utf8');
console.log('distritos con cuenca: ' + asign + ' | fuera de toda cuenca: ' + sin);
