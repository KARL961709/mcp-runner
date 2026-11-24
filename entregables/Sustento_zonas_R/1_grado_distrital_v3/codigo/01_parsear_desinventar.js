'use strict';
// 01 Parsear DesInventar: fichas de desastres del Peru 1970-2015 con su ubigeo y daños.
// Entrada: fuentes/desinventar/DI_export_per.xml si existe; si no, el único .zip de fuentes/desinventar/
//          (DI_export_per_2026-11-09.zip en la copia entregada), del que se lee DI_export_per.xml
// Salida : trabajo/desinventar_peru_1970_2015.csv
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');
const { rutas, BOM } = require('./lib/comun.js');
const { F, T } = rutas();

function leerEntradaZip(zipFile, name) {
  const b = fs.readFileSync(zipFile);
  let e = b.length - 22;
  while (e >= 0 && b.readUInt32LE(e) !== 0x06054b50) e--;
  if (e < 0) throw new Error('zip sin directorio central');
  const n = b.readUInt16LE(e + 10);
  let p = b.readUInt32LE(e + 16);
  for (let i = 0; i < n; i++) {
    const met = b.readUInt16LE(p + 10), csz = b.readUInt32LE(p + 20), fl = b.readUInt16LE(p + 28), xl = b.readUInt16LE(p + 30), cl = b.readUInt16LE(p + 32), off = b.readUInt32LE(p + 42);
    if (b.toString('utf8', p + 46, p + 46 + fl) === name) {
      const s = off + 30 + b.readUInt16LE(off + 26) + b.readUInt16LE(off + 28);
      const raw = b.subarray(s, s + csz);
      return met === 8 ? zlib.inflateRawSync(raw) : raw;
    }
    p += 46 + fl + xl + cl;
  }
  throw new Error('entrada ' + name + ' no encontrada en ' + zipFile);
}

function leerXml() {
  const dir = F('desinventar');
  if (fs.existsSync(path.join(dir, 'DI_export_per.xml'))) return fs.readFileSync(path.join(dir, 'DI_export_per.xml'));
  const zips = fs.readdirSync(dir).filter(f => /\.zip$/i.test(f));
  if (zips.length !== 1) throw new Error('se espera un solo .zip en ' + dir + ' (hay ' + zips.length + ')');
  return leerEntradaZip(path.join(dir, zips[0]), 'DI_export_per.xml');
}

const s = leerXml().toString('utf8');
const fi = s.indexOf('<fichas>');
const body = fi >= 0 ? s.slice(fi) : s;
const recs = body.match(/<TR>[\s\S]*?<\/TR>/g) || [];
const g = (blk, tag) => { const m = blk.match(new RegExp('<' + tag + '>([\\s\\S]*?)</' + tag + '>')); return m ? m[1].trim() : ''; };

const rows = [];
for (const r of recs) {
  const ub = g(r, 'level2'), yr = +g(r, 'fechano');
  if (!ub || !yr) continue; // sin ubigeo distrital o sin año: no se puede ubicar
  rows.push({
    ubigeo: ub, dep: g(r, 'name0'), prov: g(r, 'name1'), dist: g(r, 'name2'), evento: g(r, 'evento'), year: yr,
    muertos: +g(r, 'muertos') || 0, afectados: +g(r, 'afectados') || 0, damnif: +g(r, 'damnificados') || 0,
    vivdest: +g(r, 'vivdest') || 0, vivafec: +g(r, 'vivafec') || 0, hect: +g(r, 'nhectareas') || 0
  });
}

const cols = ['ubigeo', 'departamento', 'provincia', 'distrito', 'evento', 'year', 'muertos', 'afectados', 'damnificados', 'vivdest', 'vivafec', 'hectareas'];
const out = [cols.join(',')].concat(rows.map(r => [r.ubigeo, `"${r.dep}"`, `"${r.prov}"`, `"${r.dist}"`, `"${r.evento}"`, r.year, r.muertos, r.afectados, r.damnif, r.vivdest, r.vivafec, r.hect].join(',')));
fs.writeFileSync(T('desinventar_peru_1970_2015.csv'), BOM + out.join('\r\n'), 'utf8');
console.log('fichas en el XML: ' + recs.length + ' | con ubigeo y año: ' + rows.length);
