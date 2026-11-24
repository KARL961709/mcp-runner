'use strict';
// 02 Maestro distrital: distritos con al menos una emergencia de lluvia en SINPAD 2019-2025, llevados a ubigeo INEI
//    con el catalogo de ubigeos. Define la base de distritos y su punto lat/lon (capital) para el paso 03.
// Entradas: fuentes/catalogo_ubigeo/ubig.csv
//           fuentes/sinpad_api/emergencias_2019_sinpad.json ... emergencias_2025_sinpad.json
// Salida  : trabajo/distrito_master_reconciliado.csv (total_lluvia solo fija el orden de filas)
const fs = require('fs');
const { rutas, BOM, norm } = require('./lib/comun.js');
const { isFEN_sinpad } = require('./lib/fen_classifier_sinpad_jun2026.js');
const { F, T } = rutas();

const lev = (a, b) => {
  const m = a.length, n = b.length;
  const d = Array.from({ length: m + 1 }, (_, i) => [i, ...Array(n).fill(0)]);
  for (let j = 0; j <= n; j++) d[0][j] = j;
  for (let i = 1; i <= m; i++) for (let j = 1; j <= n; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  return d[m][n];
};

const lines = fs.readFileSync(F('catalogo_ubigeo', 'ubig.csv'), 'utf8').trim().split(/\r?\n/);
const H = lines[0].split(',');
const off = [], byDPD = {}, byDD = {};
for (const l of lines.slice(1)) {
  const p = l.split(','); const o = {};
  H.forEach((h, i) => o[h] = p[i]);
  o.nd = norm(o.departamento); o.np = norm(o.provincia); o.ndi = norm(o.distrito);
  off.push(o);
  byDPD[o.nd + '|' + o.np + '|' + o.ndi] = o;
  (byDD[o.nd + '|' + o.ndi] = byDD[o.nd + '|' + o.ndi] || []).push(o);
}

// Cruce por nombre: 1 exacto dep+prov+dist; 2 dep+dist unico; 3 grafia a distancia 1 unica en el depto; 4 desempate por provincia.
function matchUbigeo(dep, prov, dist) {
  let nd = norm(dep);
  if (/LIMA/.test(nd)) nd = 'LIMA';
  if (/CALLAO/.test(nd)) nd = 'CALLAO';
  const np = norm(prov), ndi = norm(dist);
  if (byDPD[nd + '|' + np + '|' + ndi]) return byDPD[nd + '|' + np + '|' + ndi];
  const dd = byDD[nd + '|' + ndi];
  if (dd && dd.length === 1) return dd[0];
  const cand = off.filter(o => o.nd === nd && lev(o.ndi, ndi) <= 1);
  if (cand.length === 1) return cand[0];
  if (dd && dd.length > 1) { const c2 = dd.filter(o => lev(o.np, np) <= 2); if (c2.length === 1) return c2[0]; }
  return null;
}

const YEARS = [2019, 2020, 2021, 2022, 2023, 2024, 2025];
const S = {};
for (const y of YEARS) {
  const j = JSON.parse(fs.readFileSync(F('sinpad_api', 'emergencias_' + y + '_sinpad.json'), 'utf8'));
  for (const e of j) {
    if (!isFEN_sinpad(e.peligroPrincipal)) continue;
    const f = (e.fechaHoraEvento || '').split(' ')[0].split('/');
    if (+f[2] !== y) continue;
    const loc = (e.dptoProvDistr || '').split('/'); const k = loc.join('|');
    S[k] = S[k] || { dep: loc[0], prov: loc[1], dist: loc[2], total: 0 };
    S[k].total++;
  }
}

// Varias claves SINPAD pueden caer en el mismo ubigeo: se suman.
const U = {}; let matched = 0, evMatch = 0, evTot = 0;
for (const k of Object.keys(S)) {
  const s = S[k]; evTot += s.total;
  const o = matchUbigeo(s.dep, s.prov, s.dist);
  if (!o) continue;
  matched++; evMatch += s.total;
  const u = o.inei;
  U[u] = U[u] || { ubigeo: u, dep: o.departamento, prov: o.provincia, dist: o.distrito, lat: +o.latitude, lon: +o.longitude, total: 0 };
  U[u].total += s.total;
}
const arr = Object.values(U);

const cols = ['ubigeo', 'departamento', 'provincia', 'distrito', 'lat', 'lon', 'total_lluvia'];
const esc = v => typeof v === 'number' ? (Number.isFinite(v) ? +(+v).toFixed(5) : '') : `"${v}"`;
const out = [cols.join(',')];
for (const d of arr.sort((a, b) => b.total - a.total)) {
  out.push([d.ubigeo, d.dep, d.prov, d.dist, d.lat, d.lon, d.total].map(esc).join(','));
}
fs.writeFileSync(T('distrito_master_reconciliado.csv'), BOM + out.join('\r\n'), 'utf8');
console.log('claves SINPAD: ' + Object.keys(S).length + ' | cruzadas: ' + matched + ' | eventos cruzados: ' + (100 * evMatch / evTot).toFixed(2) + '% | distritos: ' + arr.length);
