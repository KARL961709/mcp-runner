'use strict';
// Clasificador FEN vigente: decide si un evento es lluvia/inundacion/flujo/mov. de masa por lluvia.
// Lo usan 06_recuperar_distritos.js y 07_grado_v3.js.
// SINPAD (peligroPrincipal en mayusculas) y DesInventar (evento capitalizado) tienen vocabularios distintos.

const FEN_SINPAD_RE = /LLUVIA|INUNDAC|HUAIC|HUAYC|ALUVI|ANIEGO|TEMPORAL|EROSION FLUVIAL|AGENTE CLIM|EMBALSE|DESLIZ|DERRUMBE CERRO/;
const FEN_SINPAD_EXCL = /DERRUMBE DE ROCA|REPTAC|LAHAR|DERRUMBE VIVIENDA|COLAPSO POR|COLAPSO DE ESTRUCTURA POR (ACTIVIDAD|AGENTE BIOL)/;
const FEN_DESINV_RE = /Inundaci|Lluvia|Aluvi|Huayco|Deslizamiento|Avenida/i;

function isFEN_sinpad(p) {
  const s = String(p || '').toUpperCase();
  if (FEN_SINPAD_EXCL.test(s)) return false;
  return FEN_SINPAD_RE.test(s);
}

function isFEN_desinventar(e) {
  return FEN_DESINV_RE.test(String(e || ''));
}

module.exports = { isFEN_sinpad, isFEN_desinventar };
