'use strict';
// 05 Escenario severo por cuenca: damnificados y viviendas destruidas por eventos de lluvia en los Niños
//    extraordinarios 1983 y 1998 (DesInventar), sumados por cuenca ANA.
// Entradas: trabajo/desinventar_peru_1970_2015.csv, trabajo/distrito_cuenca.csv
// Salida  : trabajo/escenario_severo_cuenca.csv (el paso 07 usa cuenca y damnif_1983_98)
// Clasificador: lib/fen_classifier_desinventar_antiguo.js (incluye Marejada, Vendaval, Granizada y Alud).
const fs = require('fs');
const { rutas, BOM, uq } = require('./lib/comun.js');
const { isFEN_desinventar } = require('./lib/fen_classifier_desinventar_antiguo.js');
const { T } = rutas();

const DL = fs.readFileSync(T('desinventar_peru_1970_2015.csv'), 'utf8').trim().split(/\r?\n/);
const DH = DL[0].replace(/^﻿/, '').split(',');
const di = {};
DH.forEach((h, i) => di[h] = i);
const R = DL.slice(1).map(l => { const c = l.split(','); return { ubigeo: c[di.ubigeo], evento: uq(c[di.evento]), year: +c[di.year], damnif: +c[di.damnificados], vivdest: +c[di.vivdest] }; })
  .filter(r => isFEN_desinventar(r.evento));

const CL = fs.readFileSync(T('distrito_cuenca.csv'), 'utf8').trim().split(/\r?\n/);
const CH = CL[0].replace(/^﻿/, '').split(',');
const ci = {};
CH.forEach((h, i) => ci[h] = i);
const ub2c = {};
CL.slice(1).forEach(l => { const c = l.split(','); ub2c[uq(c[ci.ubigeo])] = uq(c[ci.cuenca_nombre]); });

// Años neutros: 1970-2015 sin los años El Niño 1972, 1983, 1987, 1992, 1993, 1998.
const EXTRA = [1983, 1998], NEU = [];
for (let y = 1970; y <= 2015; y++) if (![1972, 1983, 1987, 1992, 1993, 1998].includes(y)) NEU.push(y);
function agg(years) {
  const G = {};
  R.filter(r => years.includes(r.year)).forEach(r => {
    const k = ub2c[r.ubigeo];
    if (k == null || k === '(fuera)') return;
    G[k] = G[k] || { damnif: 0, vivdest: 0 };
    G[k].damnif += r.damnif; G[k].vivdest += r.vivdest;
  });
  return G;
}
const exC = agg(EXTRA), neC = agg(NEU);
const tEc = Object.values(exC).reduce((a, o) => a + o.damnif, 0), tNc = Object.values(neC).reduce((a, o) => a + o.damnif, 0);
// Solo pasan cuencas con >= 200 damnificados 1983+1998; el resto tiene severidad de cuenca 0 en el paso 07.
// La amplificacion (cuota 1983+98 / cuota en años neutros) es informativa.
const cuRows = Object.keys(exC).map(k => {
  const cEx = exC[k].damnif / tEc, cNe = (neC[k] ? neC[k].damnif : 0) / tNc;
  const ampl = cNe > 0 ? cEx / cNe : (cEx > 0 ? 99 : 0);
  return { k, damnif: exC[k].damnif, vivdest: exC[k].vivdest, ampl };
}).filter(r => r.damnif >= 200).sort((a, b) => b.damnif - a.damnif);

fs.writeFileSync(T('escenario_severo_cuenca.csv'), BOM + 'cuenca,amplificacion_EN_extra,damnif_1983_98,vivdest_1983_98\r\n' +
  cuRows.map(r => [`"${r.k}"`, r.ampl === 99 ? 'Inf' : +r.ampl.toFixed(2), r.damnif, r.vivdest].join(',')).join('\r\n'), 'utf8');
console.log('cuencas con >= 200 damnificados en 1983+1998: ' + cuRows.length);
