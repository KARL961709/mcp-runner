'use strict';
// Clasificador DesInventar antiguo (1-jun-2026), con el que se armo el escenario severo 1983+1998 por cuenca
// (05_escenario_severo_cuenca.js). Difiere del vigente: incluye marejada, vendaval, granizada y alud.

const FEN_DESINV_RE = /Inundaci|Lluvia|Aluvi|Huayco|Deslizamiento|Avenida|Marejada|Vendaval|Granizada|Alud/i;

function isFEN_desinventar(e) {
  return FEN_DESINV_RE.test(String(e || ''));
}

module.exports = { isFEN_desinventar };
