'use strict';
/*
 * descargar_fuentes.js
 * Descarga desde su origen público las fuentes del grado distrital v3 y compara su MD5 con el de los
 * archivos usados (los de fuentes/). No modifica fuentes/.
 * Uso:     node descargar_fuentes.js [carpeta_salida] [--sin-sinpad]
 *          carpeta_salida: carpeta nueva (por defecto ./fuentes_descargadas). Requiere Node >= 18 e internet.
 * Salida:  <carpeta_salida>/<subcarpeta>/<archivo> con la misma estructura de fuentes/, y resumen.txt.
 */
const fs = require('fs'), path = require('path'), crypto = require('crypto'), zlib = require('zlib');

const args = process.argv.slice(2);
const SIN_SINPAD = args.includes('--sin-sinpad');
const OUT = path.resolve(args.find(a => !a.startsWith('--')) || path.join(__dirname, 'fuentes_descargadas'));
if (fs.existsSync(OUT)) { console.error('La carpeta de salida ya existe: ' + OUT); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });

const UA = { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', 'Accept': '*/*' };
const ANA = 'https://www.idep.gob.pe/geoportal/rest/services/INSTITUCIONALES/ANA_WMS/MapServer/8/query?where=1%3D1&outFields=CODIGO,NOMBRE,NIVEL1,NIVEL2,NIVEL3,NIVEL4,NIVEL5,NOMB_UH_N1,NOMB_UH_N2,NOMB_UH_N3,NOMB_UH_N4,AREA_KM2&returnGeometry=true&geometryPrecision=4&outSR=4326&f=geojson';
const INDECI = 'https://portal.indeci.gob.pe/wp-content/uploads/2021/10/BD-EMER-Y-DA%C3%91OS-INTEGRADA-2003-2020-validada.xlsx';
const SINPAD = 'https://prod4.indeci.gob.pe/portal-sinpad/api/v1/public/emergencias';

const FUENTES = [
  { id: 'ANA cuencas', url: ANA, dst: 'ana_cuencas/cuencas.geojson', md5: 'a2ed61fd5539d14268fa26cd95b15688' },
  { id: 'Catalogo ubigeo', url: 'https://raw.githubusercontent.com/jmcastagnetto/ubigeo-peru-aumentado/main/ubigeo_distrito.csv', dst: 'catalogo_ubigeo/ubig.csv', md5: '1da27ba0f9dc68262bed91466be4718f' },
  { id: 'Limites distritales', url: 'https://raw.githubusercontent.com/juaneladio/peru-geojson/master/peru_distrital_simple.geojson', dst: 'limites_distritales/peru_dist.geojson', md5: '668351aa10a4ecc13c5163d5ccf90058' },
  { id: 'INDECI 2003-2020', url: INDECI, alt: 'https://web.archive.org/web/20250328104833id_/' + INDECI, dst: 'indeci_2003_2020/BD_emer_danos_2003_2020.xlsx', md5: '63a2d9a4f1adead84e04eba69885fb39' },
  {
    id: 'CENEPRED FEN 2023', url: 'https://sigrid.cenepred.gob.pe/sigridv3/storage/escenario_climatico_llu/3_excel.zip', dst: 'cenepred_fen_2023/3_excel.zip',
    extraer: [
      { patron: /Tabla 1_Elementos_expuestos_movimientos_masa_ERFEN_2023\.xlsx$/, dst: 'cenepred_fen_2023/Tabla 1_Elementos_expuestos_movimientos_masa_ERFEN_2023.xlsx', md5: '4a664a6a5da72c0427f54018461885f0' },
      { patron: /Tabla 2_Elementos_expuestos_inundacion_FEN_2023\.xlsx$/, dst: 'cenepred_fen_2023/Tabla 2_Elementos_expuestos_inundacion_FEN_2023.xlsx', md5: '635a589c854a1f0a648f03a6a2380706' },
    ],
  },
  {
    id: 'DesInventar Peru', url: 'https://www.desinventar.net/DesInventar/download/DI_export_per.zip', dst: 'desinventar/DI_export_per.zip',
    extraer: [{ patron: /(^|\/)DI_export_per\.xml$/, dst: 'desinventar/DI_export_per.xml', md5: '83d1dbcc0c8fe5dbd8cb61c32f622ab3' }],
  },
  { id: 'IGP ICEN (referencia)', url: 'http://met.igp.gob.pe/datos/ICEN.txt', dst: 'igp_icen/ICEN.txt', md5: null },
];

const SINPAD_MD5 = {
  2019: '1371457918f89b400040b091a17acb71', 2020: '76e202c07d9e00064fac6e78f9031cb3', 2021: '3e1c15a7bffc4c127ded5d3b762652f1',
  2022: 'e4b41afebd7e9f7dba8de7a6d794ca69', 2023: 'e0e3a2c428b4a86ff77b30164baabf9b', 2024: '55f82c6d2717eca0e20c7806c56fe60c',
  2025: 'c618efac14567b13ff2717ec53ef2b91',
};
const SINPAD_CAMPOS = ['codigoSinpad', 'peligroPrincipal', 'dptoProvDistr', 'fechaHoraEvento', 'nivel', 'estado', 'version'];

const md5 = b => crypto.createHash('md5').update(b).digest('hex');
const escribir = (rel, buf) => { const f = path.join(OUT, rel); fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, buf); };
const espera = ms => new Promise(r => setTimeout(r, ms));
const filas = [];
const fila = (fuente, archivo, obtenido, esperado, estado) => { filas.push({ fuente, archivo, obtenido, esperado, estado }); console.log(estado.padEnd(10) + ' ' + fuente + ' -> ' + archivo); };

async function bajar(url, intentos = 4) {
  let ultimo;
  for (let a = 0; a < intentos; a++) {
    try {
      const r = await fetch(url, { headers: UA, redirect: 'follow' });
      if (r.ok) return Buffer.from(await r.arrayBuffer());
      ultimo = 'HTTP ' + r.status;
    } catch (e) { ultimo = e.cause ? e.cause.code || e.message : e.message; }
    await espera(2000 * (a + 1));
  }
  throw new Error(ultimo);
}

function entradasZip(b) {
  let e = b.length - 22; while (e >= 0 && b.readUInt32LE(e) !== 0x06054b50) e--;
  if (e < 0) throw new Error('zip sin directorio central');
  const n = b.readUInt16LE(e + 10); let p = b.readUInt32LE(e + 16); const out = [];
  for (let i = 0; i < n; i++) {
    const met = b.readUInt16LE(p + 10), csz = b.readUInt32LE(p + 20), fl = b.readUInt16LE(p + 28), xl = b.readUInt16LE(p + 30), cl = b.readUInt16LE(p + 32), off = b.readUInt32LE(p + 42);
    const nombre = b.toString(b.readUInt16LE(p + 8) & 0x800 ? 'utf8' : 'latin1', p + 46, p + 46 + fl);
    out.push({ nombre, leer: () => { const s = off + 30 + b.readUInt16LE(off + 26) + b.readUInt16LE(off + 28); const raw = b.subarray(s, s + csz); return met === 8 ? zlib.inflateRawSync(raw) : raw; } });
    p += 46 + fl + xl + cl;
  }
  return out;
}

async function fuente(f) {
  let buf;
  try { buf = await bajar(f.url); }
  catch (e) {
    if (!f.alt) { fila(f.id, f.dst, 'error: ' + e.message, f.md5 || '-', 'FALLA'); return; }
    try { buf = await bajar(f.alt); console.log('  ' + f.id + ': origen no respondió (' + e.message + '); se usó la copia archivada'); }
    catch (e2) { fila(f.id, f.dst, 'error: ' + e.message + ' / ' + e2.message, f.md5 || '-', 'FALLA'); return; }
  }
  escribir(f.dst, buf);
  if (!f.extraer) { const m = md5(buf); fila(f.id, f.dst, m, f.md5 || '-', f.md5 ? (m === f.md5 ? 'IDENTICO' : 'CAMBIO') : 'REFERENCIA'); return; }
  fila(f.id, f.dst + ' (contenedor)', md5(buf), '-', 'DESCARGADO');
  const zs = entradasZip(buf);
  for (const x of f.extraer) {
    const z = zs.find(e => x.patron.test(e.nombre));
    if (!z) { fila(f.id, x.dst, 'no está en el zip', x.md5, 'FALLA'); continue; }
    const c = z.leer(); escribir(x.dst, c); const m = md5(c);
    fila(f.id, x.dst, m, x.md5, m === x.md5 ? 'IDENTICO' : 'CAMBIO');
  }
}

async function paginaSinpad(n) {
  for (let a = 0; a < 6; a++) {
    try {
      const r = await fetch(`${SINPAD}?pageNumber=${n}&pageSize=100`, { headers: { 'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json' } });
      if (r.ok) { const j = await r.json(); if (j && j.data) return j.data; }
    } catch (e) { }
    await espera(1500 * (a + 1));
  }
  return null;
}

async function sinpad() {
  const anio = f => { const m = (f || '').match(/\/(\d{4})\b/); return m ? +m[1] : null; };
  const primera = await paginaSinpad(1);
  if (!primera) { Object.keys(SINPAD_MD5).forEach(y => fila('SINPAD API', 'sinpad_api/emergencias_' + y + '_sinpad.json', 'API no responde', SINPAD_MD5[y], 'FALLA')); return; }
  const total = primera.page.totalPages, todos = [...primera.items], fallidas = [];
  for (let p = 2; p <= total; p += 6) {
    const ns = []; for (let k = 0; k < 6 && p + k <= total; k++) ns.push(p + k);
    const partes = await Promise.all(ns.map(async n => { const d = await paginaSinpad(n); if (!d) { fallidas.push(n); return []; } return d.items; }));
    partes.forEach(it => todos.push(...it));
    if (p % 120 === 2) console.log('  SINPAD: página ' + ns[ns.length - 1] + ' de ' + total);
  }
  console.log('  SINPAD: ' + todos.length + ' registros de ' + primera.page.totalElements + ', páginas fallidas: ' + (fallidas.join(',') || 0));
  for (const y of Object.keys(SINPAD_MD5).map(Number)) {
    const vistos = new Set();
    const rows = todos.filter(e => anio(e.fechaHoraEvento) === y && !vistos.has(e.codigoSinpad) && vistos.add(e.codigoSinpad))
      .map(e => { const o = {}; SINPAD_CAMPOS.forEach(k => o[k] = e[k]); return o; });
    const buf = Buffer.from(JSON.stringify(rows), 'utf8'); const rel = 'sinpad_api/emergencias_' + y + '_sinpad.json';
    escribir(rel, buf); const m = md5(buf);
    fila('SINPAD API', rel + ' (' + rows.length + ' reg.)', m, SINPAD_MD5[y], fallidas.length ? 'INCOMPLETO' : m === SINPAD_MD5[y] ? 'IDENTICO' : 'CAMBIO');
  }
}

(async () => {
  console.log('Descarga de fuentes del grado distrital v3 -> ' + OUT + '\n');
  for (const f of FUENTES) await fuente(f);
  if (SIN_SINPAD) Object.keys(SINPAD_MD5).forEach(y => fila('SINPAD API', 'sinpad_api/emergencias_' + y + '_sinpad.json', 'omitido', SINPAD_MD5[y], 'OMITIDO'));
  else await sinpad();

  const cab = ['estado', 'fuente', 'archivo', 'MD5 obtenido', 'MD5 del archivo usado'];
  const tab = filas.map(r => [r.estado, r.fuente, r.archivo, r.obtenido, r.esperado]);
  const an = cab.map((c, i) => Math.max(c.length, ...tab.map(t => String(t[i]).length)));
  const lin = t => t.map((v, i) => String(v).padEnd(an[i])).join(' | ');
  const notas = [
    '',
    'IDENTICO   el archivo descargado es byte a byte el usado en la v3.',
    'CAMBIO     el origen publica hoy un archivo distinto. Esperado en SINPAD 2024 y 2025: INDECI editó 48 registros',
    '           después del 1-jun-2026 (nombres de distrito y nivel); la v3 usa la copia del 1-jun-2026 de fuentes/sinpad_api.',
    '           Con la copia nueva de 2024 y 2025 la tabla v3 tiene las mismas 1,890 filas y valores; solo cambia el orden de filas.',
    'REFERENCIA ICEN: serie viva, no entra en el cálculo de la v3; no se compara.',
    'FALLA      no se pudo descargar o extraer; repetir o bajar a mano desde el enlace de FUENTES_ABIERTAS.txt.',
    'Los zip (CENEPRED, DesInventar) se comparan por su contenido extraído: el contenedor cambia en cada exportación.',
  ];
  const txt = ['Descarga ' + new Date().toISOString(), '', lin(cab), an.map(w => '-'.repeat(w)).join('-|-'), ...tab.map(lin), ...notas].join('\r\n') + '\r\n';
  fs.writeFileSync(path.join(OUT, 'resumen.txt'), txt, 'utf8');
  console.log('\n' + txt);
  process.exit(filas.some(r => r.estado === 'FALLA' || r.estado === 'INCOMPLETO') ? 1 : 0);
})();
