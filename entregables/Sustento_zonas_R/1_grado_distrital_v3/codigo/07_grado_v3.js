'use strict';
// 07 Grado distrital v3: score = sev + rec + fra + exp (0 a 4) solo en vertiente del Pacifico; R1-R5 por cortes
//    Fisher-Jenks (k=5) sobre el score de los distritos del Pacifico; R0 = fuera del Pacifico.
// Entradas: trabajo/distrito_cuenca.csv, trabajo/cenepred_exposicion_distrito.csv, trabajo/recuperados.json,
//           trabajo/desinventar_peru_1970_2015.csv, trabajo/escenario_severo_cuenca.csv, codigo/overrides_v3.csv,
//           fuentes/indeci_2003_2020/BD_emer_danos_2003_2020.xlsx (hoja BD 2003-2020), fuentes/sinpad_api/emergencias_2023|2024_sinpad.json
// Salida  : trabajo/grado_fen_v3.csv
const fs = require('fs');
const path = require('path');
const XLSX = require('xlsx');
const { rutas, BOM, pad, uq, norm, leerCsv } = require('./lib/comun.js');
const { isFEN_sinpad, isFEN_desinventar } = require('./lib/fen_classifier_vigente.js');
const { F, T } = rutas();

// 1) Base distrital: distrito_cuenca + recuperados. Los recuperados entran con pac = 1 sin mirar su vertiente (regla de la v3 desplegada).
//    Su cuenca es NOMB_UH_N3 (paso 06), no NOMBRE como en el paso 03: su dmg_cuenca solo suma el daño 2017 de los recuperados con la misma etiqueta.
const dc = leerCsv(T('distrito_cuenca.csv'));
const D = {}, ub2cu = {};
dc.rows.forEach(c => {
  const u = pad(c[dc.ix.ubigeo]), k = uq(c[dc.ix.cuenca_nombre]), pac = /Pac/i.test(uq(c[dc.ix.vertiente]));
  D[u] = { u, dep: uq(c[dc.ix.departamento]), prov: uq(c[dc.ix.provincia]), dist: uq(c[dc.ix.distrito]), cuenca: k, pac };
  ub2cu[u] = k;
});
const CE = {};
leerCsv(T('cenepred_exposicion_distrito.csv')).rows.forEach(c => {
  const u = pad(c[0]), pob = +c[4] || 0, exp = Math.min(pob, (+c[5] || 0) + (+c[7] || 0));
  CE[u] = { prov: uq(c[2]), pob, pct: pob > 0 ? 100 * exp / pob : 0 };
});
JSON.parse(fs.readFileSync(T('recuperados.json'), 'utf8')).forEach(r => {
  if (D[r.u]) return;
  D[r.u] = { u: r.u, dep: r.dep, prov: (CE[r.u] || {}).prov || '', dist: r.dist, cuenca: r.cuenca, pac: true };
  ub2cu[r.u] = r.cuenca;
});
// Sobrescrituras de juicio experto: Lurigancho-Chosica a la cuenca Rimac y overrides_v3.csv (cuenca o nombre, con motivo).
// "Cuenca Rimac" y "Cuenca Camana" van sin tilde y no cruzan con el escenario severo ("Cuenca Rímac", "Cuenca Camaná"):
// esos distritos (150118, 040201, 040202, 040204, 040208) toman dmg_cuenca solo del daño 2017 de su grupo.
// Se mantiene para reproducir la v3 desplegada.
if (D['150118']) { D['150118'].cuenca = 'Cuenca Rimac'; ub2cu['150118'] = 'Cuenca Rimac'; }
{
  const ov = leerCsv(path.join(__dirname, 'overrides_v3.csv'));
  ov.rows.forEach(r => {
    const u = pad(r[ov.ix.ubigeo]);
    if (!D[u]) return;
    const cu = uq(r[ov.ix.set_cuenca]), pr = uq(r[ov.ix.set_prov]), di = uq(r[ov.ix.set_dist]);
    if (cu) { D[u].cuenca = cu; ub2cu[u] = cu; }
    if (pr) D[u].prov = pr;
    if (di) D[u].dist = di;
  });
}

// 2) Activaciones: 1983 y 1998 (DesInventar), 2017 (INDECI 2003-2020) y 2023-24 (SINPAD nivel >= 2, cruce por provincia+distrito).
const di = leerCsv(T('desinventar_peru_1970_2015.csv'));
const a83 = {}, a98 = {};
di.rows.forEach(c => {
  if (!isFEN_desinventar(uq(c[di.ix.evento]))) return;
  const u = pad(c[di.ix.ubigeo]), y = +c[di.ix.year];
  if (y === 1983) a83[u] = 1;
  if (y === 1998) a98[u] = 1;
});
const A = XLSX.utils.sheet_to_json(XLSX.readFile(F('indeci_2003_2020', 'BD_emer_danos_2003_2020.xlsx')).Sheets['BD 2003-2020'], { header: 1, defval: null });
const a17 = {}, dmg17 = {}, cu17 = {};
// columnas: 2 AÑO, 4 COD. DISTRITO, 8 EMERGENCIA, 13 DAMNIFICADOS; las 3 primeras filas son cabecera.
A.slice(3).forEach(r => {
  if (+r[2] !== 2017 || !isFEN_sinpad(r[8])) return;
  const u = pad(r[4]); a17[u] = 1; dmg17[u] = (dmg17[u] || 0) + (+r[13] || 0);
});
Object.keys(dmg17).forEach(u => { const k = ub2cu[u]; if (k) cu17[k] = (cu17[k] || 0) + dmg17[u]; });
const name2ub = {};
Object.values(D).forEach(d => { name2ub[norm(d.prov) + '|' + norm(d.dist)] = d.u; });
const a23 = {};
for (const y of [2023, 2024]) {
  const j = JSON.parse(fs.readFileSync(F('sinpad_api', 'emergencias_' + y + '_sinpad.json'), 'utf8'));
  for (const e of j) {
    if (!isFEN_sinpad(e.peligroPrincipal) || (+e.nivel || 0) < 2) continue;
    const p = (e.dptoProvDistr || '').split('/');
    const u = name2ub[norm(p[1]) + '|' + norm(p[2])];
    if (u) a23[u] = 1;
  }
}
const sc = leerCsv(T('escenario_severo_cuenca.csv'));
const cuSev = {};
sc.rows.forEach(c => { cuSev[uq(c[sc.ix.cuenca])] = +c[sc.ix.damnif_1983_98] || 0; });

// 3) Componentes y score.
const rows = Object.values(D).map(d => {
  const u = d.u;
  d.a83 = a83[u] || 0; d.a98 = a98[u] || 0; d.a17 = a17[u] || 0; d.a23 = a23[u] || 0;
  d.n = d.a83 + d.a98 + d.a17 + d.a23;
  d.d17 = dmg17[u] || 0;
  d.d_cuenca = Math.max(cuSev[d.cuenca] || 0, cu17[d.cuenca] || 0);
  d.frag = (d.a17 || d.a23) ? 1 : 0;
  d.pct = (CE[u] || {}).pct || 0;
  return d;
});
// Topes de severidad: percentil 95 del daño (>0) entre distritos del Pacifico, para cuenca y para el propio distrito en 2017.
const p95 = arr => { const v = arr.filter(x => x > 0).sort((a, b) => a - b); return v.length ? v[Math.floor(0.95 * v.length)] : 1; };
const capCuenca = p95(rows.filter(d => d.pac).map(d => d.d_cuenca));
const capD17 = p95(rows.filter(d => d.pac).map(d => d.d17));
rows.forEach(d => {
  const sev = Math.max(Math.min(d.d_cuenca / capCuenca, 1), Math.min(d.d17 / capD17, 1));
  const rec = d.n / 4, fra = (d.a17 + d.a23) / 2, exn = d.pct / 100;
  d.sev = sev; d.rec = rec; d.fra = fra; d.exn = exn;
  d.score = d.pac ? (sev + rec + fra + exn) : 0;
});

// 4) Niveles: Fisher-Jenks exacto (programacion dinamica) con 5 clases -> 4 cortes; score >= corte i => R(i+2).
function jenks(a, k) {
  a = a.slice().sort((x, y) => x - y);
  const n = a.length, pre = [0], pr2 = [0];
  for (let i = 0; i < n; i++) { pre.push(pre[i] + a[i]); pr2.push(pr2[i] + a[i] * a[i]); }
  const cost = (i, j) => { const s = pre[j + 1] - pre[i], s2 = pr2[j + 1] - pr2[i], c = j - i + 1; return s2 - s * s / c; };
  const dp = Array.from({ length: n + 1 }, () => Array(k + 1).fill(1e18)), br = Array.from({ length: n + 1 }, () => Array(k + 1).fill(0));
  dp[0][0] = 0;
  for (let i = 1; i <= n; i++) for (let j = 1; j <= Math.min(k, i); j++) for (let p = j - 1; p < i; p++) {
    const v = dp[p][j - 1] + cost(p, i - 1);
    if (v < dp[i][j]) { dp[i][j] = v; br[i][j] = p; }
  }
  const idx = []; let i = n, j = k;
  while (j > 0) { idx.unshift(br[i][j]); i = br[i][j]; j--; }
  return idx.slice(1).map(p => a[p]);
}
const cuts = jenks(rows.filter(d => d.pac).map(d => d.score), 5);
function bucket(s) { let r = 1; for (let i = 0; i < cuts.length; i++) if (s >= cuts[i]) r = i + 2; return r; }
rows.forEach(d => { d.R = d.pac ? bucket(d.score) : 0; });

const out = ['ubigeo,departamento,provincia,distrito,cuenca,pacifico,n_eventos,a1983,a1998,a2017,a2324,dmg17_propio,dmg_cuenca,frag_moderado,pct_expuesto,sev,rec,fra,exp_n,score,R_nivel,patron_evento'];
rows.forEach(d => out.push([d.u, '"' + d.dep + '"', '"' + d.prov + '"', '"' + d.dist + '"', '"' + d.cuenca + '"', d.pac ? 1 : 0, d.n, d.a83, d.a98, d.a17, d.a23,
  Math.round(d.d17), Math.round(d.d_cuenca), d.frag, d.pct.toFixed(1), d.sev.toFixed(3), d.rec.toFixed(3), d.fra.toFixed(3), d.exn.toFixed(3), d.score.toFixed(3), 'R' + d.R,
  (d.pac ? ((d.a83 || d.a98) ? 'persistente' : ((d.a17 || d.a23) ? 'reciente_solo' : 'sin_eventos')) : 'no_pac')].join(',')));
fs.writeFileSync(T('grado_fen_v3.csv'), BOM + out.join('\r\n'), 'utf8');

const dist = {};
rows.forEach(d => dist['R' + d.R] = (dist['R' + d.R] || 0) + 1);
console.log('topes p95 -> cuenca: ' + capCuenca + ' | propio 2017: ' + capD17);
console.log('cortes Jenks (R2|R3|R4|R5): ' + cuts.map(x => x.toFixed(3)).join(' | '));
console.log('distritos: ' + rows.length + ' | distribucion R: ' + JSON.stringify(dist));
