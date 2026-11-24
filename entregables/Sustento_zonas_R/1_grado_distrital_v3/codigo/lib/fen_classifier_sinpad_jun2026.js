'use strict';
// Clasificador SINPAD de junio 2026, con el que se armo el maestro distrital (02_maestro_distrital_sinpad.js).
// Difiere del vigente: incluye reptacion, derrumbe de roca y lahar, y no tiene lista de exclusion.

const FEN_SINPAD_RE = /LLUVIA|INUNDAC|HUAIC|HUAYC|ALUVI|ANIEGO|TEMPORAL|EROSION FLUVIAL|AGENTE CLIM|EMBALSE|DESLIZ|DERRUMBE CERRO|REPTAC|DERRUMBE DE ROCA|LAHAR/;

function isFEN_sinpad(p) {
  return FEN_SINPAD_RE.test(String(p || '').toUpperCase());
}

module.exports = { isFEN_sinpad };
