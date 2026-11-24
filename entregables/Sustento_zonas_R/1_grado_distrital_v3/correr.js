'use strict';
// Ejecuta los 8 pasos del grado distrital v3 en orden y compara las salidas con esperado/ por MD5.
// Uso    : node correr.js [carpeta_fuentes] [carpeta_trabajo]      (por defecto ./fuentes y ./trabajo)
// Salida : intermedios y finales en carpeta_trabajo; código de salida 0 si grado_fen_v3.csv y _v3_create.sql calzan.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { spawnSync } = require('child_process');

const fuentes = path.resolve(process.argv[2] || path.join(__dirname, 'fuentes'));
const trabajo = path.resolve(process.argv[3] || path.join(__dirname, 'trabajo'));
if (!fs.existsSync(fuentes)) { console.error('No existe la carpeta de fuentes: ' + fuentes); process.exit(2); }
fs.mkdirSync(trabajo, { recursive: true });

const md5 = f => fs.existsSync(f) ? crypto.createHash('md5').update(fs.readFileSync(f)).digest('hex') : '(no generado)';

// MD5 de referencia de cada paso; los pasos 07 y 08 se comparan contra esperado/.
const PASOS = [
  ['01_parsear_desinventar.js', 'desinventar_peru_1970_2015.csv', '6b33b3cc4c7c86b6aeeb528ee9c28ecf'],
  ['02_maestro_distrital_sinpad.js', 'distrito_master_reconciliado.csv', '738f68117f177c83d149d368ede3a434'],
  ['03_distrito_cuenca.js', 'distrito_cuenca.csv', 'aa30b61dc5500878c0230a07cd7b16f7'],
  ['04_exposicion_cenepred.js', 'cenepred_exposicion_distrito.csv', 'b782f92f8a572d4b3dc7e886a8278361'],
  ['05_escenario_severo_cuenca.js', 'escenario_severo_cuenca.csv', '0f2ac7f36a0957c00c78568a46b8bd23'],
  ['06_recuperar_distritos.js', 'recuperados.json', 'b646f22f390a9f59fa38700caf36c8ed'],
  ['07_grado_v3.js', 'grado_fen_v3.csv', md5(path.join(__dirname, 'esperado', 'grado_fen_v3.csv'))],
  ['08_sql_v3.js', '_v3_create.sql', md5(path.join(__dirname, 'esperado', '_v3_create.sql'))],
];

console.log('fuentes: ' + fuentes + '\ntrabajo: ' + trabajo + '\n');
const filas = [];
for (const [script, salida, esperado] of PASOS) {
  const r = spawnSync(process.execPath, [path.join(__dirname, 'codigo', script), fuentes, trabajo], { encoding: 'utf8', maxBuffer: 1 << 26 });
  process.stdout.write('[' + script + '] ' + (r.stdout || '') + (r.stderr || ''));
  if (r.status !== 0) { console.error('\nFallo ' + script + ' (codigo ' + r.status + ')'); process.exit(1); }
  const obtenido = md5(path.join(trabajo, salida));
  filas.push([script.slice(0, 2), salida, obtenido, esperado, obtenido === esperado ? 'OK' : 'DIFIERE']);
}

const cab = ['paso', 'archivo', 'MD5 obtenido', 'MD5 esperado', ''];
const w = cab.map((c, i) => Math.max(c.length, ...filas.map(f => f[i].length)));
const linea = f => f.map((v, i) => v.padEnd(w[i])).join('  ');
console.log('\n' + linea(cab));
filas.forEach(f => console.log(linea(f)));

const ok = filas.slice(-2).every(f => f[4] === 'OK');
console.log('\n' + (ok ? 'RESULTADO: grado_fen_v3.csv y _v3_create.sql calzan con esperado/' : 'RESULTADO: la salida final NO calza con esperado/'));
process.exit(ok ? 0 : 1);
