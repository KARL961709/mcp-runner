'use strict';
// 04 Exposicion CENEPRED: poblacion de centros poblados expuesta a inundacion y a movimientos en masa (escenario FEN 2023),
//    total y en nivel Alto o Muy alto, sumada por ubigeo distrital.
// Entradas: fuentes/cenepred_fen_2023/Tabla 2_Elementos_expuestos_inundacion_FEN_2023.xlsx (hoja centros_poblados_exp_inundacion)
//           fuentes/cenepred_fen_2023/Tabla 1_Elementos_expuestos_movimientos_masa_ERFEN_2023.xlsx (hoja centros_poblados_er_mm_fen)
//           Columnas: 0 Departamento, 1 Provincia, 2 Distrito, 3 Ubigeo, 6 Poblacion, 8 Nivel de exposicion
// Salida  : trabajo/cenepred_exposicion_distrito.csv
const fs = require('fs');
const XLSX = require('xlsx');
const { rutas, BOM } = require('./lib/comun.js');
const { F, T } = rutas();

const ALTO = v => v === 'Alto' || v === 'Muy alto';
const D = {};
function leer(archivo, hoja, kTot, kAlto) {
  const a = XLSX.utils.sheet_to_json(XLSX.readFile(F('cenepred_fen_2023', archivo)).Sheets[hoja], { header: 1, defval: null });
  a.slice(1).forEach(r => {
    if (r[3] == null) return;
    const u = String(r[3]).replace(/\D/g, '').padStart(6, '0');
    D[u] = D[u] || { dep: r[0], prov: r[1], dist: r[2], pob_inund: 0, pob_inund_muyalto_alto: 0, pob_mm: 0, pob_mm_muyalto_alto: 0 };
    const p = +r[6] || 0;
    D[u][kTot] += p;
    if (ALTO(r[8])) D[u][kAlto] += p;
  });
}
leer('Tabla 2_Elementos_expuestos_inundacion_FEN_2023.xlsx', 'centros_poblados_exp_inundacion', 'pob_inund', 'pob_inund_muyalto_alto');
leer('Tabla 1_Elementos_expuestos_movimientos_masa_ERFEN_2023.xlsx', 'centros_poblados_er_mm_fen', 'pob_mm', 'pob_mm_muyalto_alto');

const out = ['ubigeo,departamento,provincia,distrito,pob_inund,pob_inund_muyalto_alto,pob_mm,pob_mm_muyalto_alto'];
Object.keys(D).forEach(u => { const d = D[u]; out.push([u, '"' + d.dep + '"', '"' + d.prov + '"', '"' + d.dist + '"', d.pob_inund, d.pob_inund_muyalto_alto, d.pob_mm, d.pob_mm_muyalto_alto].join(',')); });
fs.writeFileSync(T('cenepred_exposicion_distrito.csv'), BOM + out.join('\r\n'), 'utf8');
console.log('distritos con exposicion CENEPRED: ' + (out.length - 1));
