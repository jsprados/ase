/**
 * ASE · Algoritmos, Sociedad y Evidencia
 * Servidor de datos públicos: publica SOLO lo validado por la dirección.
 *
 * Instalación: en la hoja de trabajo, Extensiones > Apps Script, pega este fichero
 * como Código.gs y guárdalo. Después: Implementar > Nueva implementación > Aplicación web,
 * «Ejecutar como: yo», «Quién tiene acceso: cualquier usuario». La URL /exec que devuelve
 * se guarda en GitHub como secreto ASE_HOJA_URL (ver README.md).
 *
 * Reglas (documento de arquitectura, §3):
 *  - Registro, Informes y Libros: Validación empieza por «Validado» o «Destacado» y Estado web
 *    no empieza por «Descartado» ni «Duplicado».
 *  - Contradicciones: Validación como arriba.
 *  - Matriz: Estado empieza por «Validado»; nunca sale la columna «Cambio propuesto».
 *  - Calendario: Estado empieza por «Validado» o «Confirmado».
 *    En las dos, de la columna Estado solo sale esa palabra, sin la nota que lleve detrás.
 *  - Fuentes y Fuentes_informes: todas salvo las que contienen una celda «Propuesta…»;
 *    de Fuentes_informes nunca sale la columna H (notas internas).
 *  - Fuentes_libros: solo las que dicen «Activa» en la columna Estado, sin más notas que la fecha.
 *  - Cola_libros y Propuesta_normalización no salen nunca: son de trabajo interno.
 * Las columnas se localizan por el nombre de la cabecera: añadir columnas no rompe nada.
 */

var HOJA_ID = ''; // Vacío si el script está vinculado a la hoja. Si no, pon aquí el ID.

function hoja_() {
  return HOJA_ID ? SpreadsheetApp.openById(HOJA_ID) : SpreadsheetApp.getActiveSpreadsheet();
}

function norm_(s) {
  return String(s == null ? '' : s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
}

function valores_(nombre) {
  var h = hoja_().getSheetByName(nombre);
  if (!h || h.getLastRow() < 1) return null;
  return h.getRange(1, 1, h.getLastRow(), h.getLastColumn()).getDisplayValues();
}

/** Índice de la primera cabecera que coincide exactamente (=) o empieza por el texto. */
function col_(cab, texto, exacta) {
  var t = norm_(texto);
  for (var i = 0; i < cab.length; i++) {
    var c = norm_(cab[i]);
    if (exacta ? c === t : c.indexOf(t) === 0) return i;
  }
  return -1;
}

function vacia_(fila) {
  return !fila.some(function (c) { return String(c).trim() !== ''; });
}

function validada_(v) {
  v = norm_(v);
  return v.indexOf('validado') === 0 || v.indexOf('destacado') === 0;
}

function quitarColumnas_(filas, indices) {
  if (!indices.length) return filas;
  return filas.map(function (f) { return f.filter(function (_, i) { return indices.indexOf(i) < 0; }); });
}

function fichas_(nombre) {
  var v = valores_(nombre); if (!v) return [];
  var cab = v[0], iVal = col_(cab, 'Validación', true), iWeb = col_(cab, 'Estado web');
  if (iVal < 0) throw new Error(nombre + ': falta la columna Validación');
  var filas = v.slice(1).filter(function (f) {
    if (vacia_(f) || !validada_(f[iVal])) return false;
    var w = iWeb < 0 ? '' : norm_(f[iWeb]);
    return w.indexOf('descartado') !== 0 && w.indexOf('duplicado') !== 0;
  });
  return [cab].concat(filas);
}

function contradicciones_() {
  var v = valores_('Contradicciones'); if (!v) return [];
  var iVal = col_(v[0], 'Validación', true);
  if (iVal < 0) throw new Error('Contradicciones: falta la columna Validación');
  return [v[0]].concat(v.slice(1).filter(function (f) { return !vacia_(f) && validada_(f[iVal]); }));
}

/** Filas cuyo Estado empieza por una de esas palabras. De esa celda solo sale la palabra. */
function soloPalabra_(filas, iEst, vale) {
  return filas.filter(function (f) { return vale.test(norm_(f[iEst])); }).map(function (f) {
    var g = f.slice(), p = norm_(f[iEst]).match(vale)[0];
    g[iEst] = p.charAt(0).toUpperCase() + p.slice(1);
    return g;
  });
}

function matriz_() {
  var v = valores_('Matriz'); if (!v) return [];
  var cab = v[0], iEst = col_(cab, 'Estado', true), iCambio = col_(cab, 'Cambio propuesto');
  if (iEst < 0) iEst = 12; // columna M
  if (iCambio < 0) iCambio = 10; // columna K
  var filas = [cab].concat(soloPalabra_(v.slice(1), iEst, /^validado/));
  return quitarColumnas_(filas, [iCambio]);
}

function calendario_() {
  var v = valores_('Calendario'); if (!v) return [];
  var iEst = col_(v[0], 'Estado', true); if (iEst < 0) iEst = 6; // columna G
  return [v[0]].concat(soloPalabra_(v.slice(1), iEst, /^(?:validado|confirmado)/));
}

function fuentes_(nombre, quitarH) {
  var v = valores_(nombre); if (!v) return [];
  var filas = [v[0]].concat(v.slice(1).filter(function (f) {
    return !vacia_(f) && !f.some(function (c) { return norm_(c).indexOf('propuesta') === 0; });
  }));
  return quitarH ? quitarColumnas_(filas, [7]) : filas;
}

function colecciones_() {
  var v = valores_('Fuentes_libros'); if (!v) return [];
  var iEst = col_(v[0], 'Estado', true);
  if (iEst < 0) throw new Error('Fuentes_libros: falta la columna Estado');
  return [v[0]].concat(v.slice(1).filter(function (f) { return norm_(f[iEst]).indexOf('activa') === 0; }).map(function (f) {
    var fecha = String(f[iEst]).match(/20\d\d-\d\d-\d\d/), g = f.slice();
    g[iEst] = fecha ? 'Activa ' + fecha[0] : 'Activa';
    return g;
  }));
}

function construir_() {
  return {
    generado: new Date().toISOString(),
    tabs: {
      Registro: fichas_('Registro'),
      Informes: fichas_('Informes'),
      Libros: fichas_('Libros'),
      Contradicciones: contradicciones_(),
      Matriz: matriz_(),
      Calendario: calendario_(),
      Fuentes: fuentes_('Fuentes', false),
      Fuentes_informes: fuentes_('Fuentes_informes', true),
      Fuentes_libros: colecciones_()
    }
  };
}

function doGet() {
  var salida;
  try { salida = construir_(); }
  catch (e) { salida = {error: String(e && e.message || e)}; }
  return ContentService.createTextOutput(JSON.stringify(salida)).setMimeType(ContentService.MimeType.JSON);
}

/** Ejecútala desde el editor para ver qué saldría sin desplegar nada. */
function probarPublicacion() {
  var d = construir_();
  Object.keys(d.tabs).forEach(function (k) {
    var n = d.tabs[k].length ? d.tabs[k].length - 1 : 0;
    Logger.log(k + ': ' + n + ' filas públicas');
  });
}
