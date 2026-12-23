'use strict';
/* Idioma. La web se escribe en español. En inglés, cada texto pasa por traducir() al crearse y sale del diccionario; los datos
   llegan ya traducidos de en/datos/. Lo que no tiene traducción se queda en español. El mismo motor, en Python, está en
   ingesta/idioma.py: si cambia uno, cambia el otro. Las cifras las escriben ya en inglés miles() y num(), en nucleo.js. */
const IDIOMA = (() => {
  if (window.ASE_IDIOMA) return window.ASE_IDIOMA; // lo fijan las páginas de www.ase.es/en/
  if (window.ASE_PUBLICO) return 'es';
  try { return localStorage.getItem('ase.idioma') === 'en' ? 'en' : 'es'; } catch (e) { return 'es'; } // la copia privada tiene una sola dirección
})();
const RAIZ = window.ASE_IDIOMA ? '../' : '', DATOS = IDIOMA === 'en' && !window.ASE_IDIOMA ? 'en/datos/' : 'datos/';

const traducir = (() => {
  if (IDIOMA === 'es') return Object.assign(t => t, {cargar: async () => {}, pagina: () => {}}); // en español no hace nada
  const MES = {enero: 'January', febrero: 'February', marzo: 'March', abril: 'April', mayo: 'May', junio: 'June', julio: 'July', agosto: 'August', septiembre: 'September', octubre: 'October', noviembre: 'November', diciembre: 'December'};
  const DIA = {lunes: 'Monday', martes: 'Tuesday', 'miércoles': 'Wednesday', jueves: 'Thursday', viernes: 'Friday', 'sábado': 'Saturday', domingo: 'Sunday'};
  const M = Object.keys(MES).join('|'), MI = Object.values(MES).join('|'), DI = Object.values(DIA).join('|');
  const FECHA = new RegExp(`(?:(${Object.keys(DIA).join('|')})(,?) )?(?:(\\d{1,2}) de (${M})(?: de (\\d{4}))?|(${M}) de (\\d{4}))(?![\\wáéíóúñ])`, 'gi');
  const YA = `(?:(?:${DI}),? )?\\d{1,2} (?:${MI})(?: \\d{4})?|(?:${MI}) \\d{4}`; // una fecha que ya está en inglés
  const FICHAS = new RegExp(`(${YA})|(\\d+(?:[.,]\\d+)*)`, 'g');
  const fecha = (_, ds, coma, d, m, a, m2, a2) => (ds ? DIA[ds.toLowerCase()] + coma + ' ' : '') + (d ? d + ' ' + MES[m.toLowerCase()] + (a ? ' ' + a : '') : MES[m2.toLowerCase()] + ' ' + a2);
  const letras = /[a-záéíóúüñç]/i, faltan = window.ASE_FALTAN = new Set(), memoria = new Map();
  let D = {}, P = [];
  const cambiaInicial = t => { const c = t.charAt(0), o = c === c.toLowerCase() ? c.toUpperCase() : c.toLowerCase(); return o === c ? null : o + t.slice(1); };
  /* Exacto o con cifras y fechas en su sitio: «# piezas», «Leído el @». */
  function directo(t) {
    if (Object.hasOwn(D, t)) return D[t];
    const f = t.replace(FECHA, fecha), fs = [], ns = [], k = f.replace(FICHAS, (x, a) => { if (a) { fs.push(a); return '@'; } ns.push(x); return '#'; });
    if (Object.hasOwn(D, k)) { let i = 0, j = 0; return D[k].replace(/#(\d)?|@(\d)?/g, (x, a, b) => x[0] === '#' ? ns[a ? a - 1 : i++] ?? x : fs[b ? b - 1 : j++] ?? x); }
    return null;
  }
  function conInicial(t) { const r = directo(t); if (r != null) return r; const o = cambiaInicial(t), q = o && directo(o); return q == null ? null : t.charAt(0) === t.charAt(0).toLowerCase() ? (/^(I |I'|[A-Z]{2})/.test(q) || MAYUS.test(q) ? q : q.charAt(0).toLowerCase() + q.slice(1)) : q.charAt(0).toUpperCase() + q.slice(1); }
  const MAYUS = /^(?:English|Spanish|French|German|Italian|Portuguese|Catalan|Galician|Basque|Spain|Europe|Latin|United|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Eurostat|Regulation)/;
  function buscar(t, hondo) {
    if (!letras.test(t)) return t;
    const m = /^([\s.,;:()«»“”¿¡·…-]*)([\s\S]*?)([\s.,;:()«»“”…-]*)$/.exec(t);
    let r = conInicial(t); if (r != null) return r;
    if (m[1] || m[3]) { // la puntuación de los bordes no forma parte de la clave
      r = conInicial(m[2] + (/^\./.test(m[3]) ? '.' : '')); if (r != null) return m[1] + r + (/^\./.test(m[3]) ? m[3].slice(1) : m[3]);
      r = conInicial(m[2]); if (r != null) return m[1] + r + m[3];
    }
    for (const [re, en] of P) { const x = re.exec(t); if (x) return en.replace(/\$(\d)/g, (_, i) => x[i] == null ? '' : suelto(x[i])); }
    if (hondo > 3) return null;
    for (const [corte, une] of [[/(?<=[.?!:;])\s+/, ' '], [/;\s+/, '; '], [/,\s+/, ', '], [/\s+(?:y|e)\s+/, ' and '], [/\s+o\s+/, ' or ']]) { // por frases y, si no, por enumeración
      const l = t.split(corte); if (l.length < 2) continue;
      const q = l.map(x => buscar(x, hondo + 1)); if (q.every(x => x != null)) return q.join(une);
    }
    return null;
  }
  /* Un trozo que puede ser un nombre propio: si no tiene traducción, se deja. */
  const suelto = t => buscar(t, 1) ?? t.replace(FECHA, fecha);
  function di(t) {
    if (t == null || typeof t === 'boolean') return t; t = String(t); if (!t.trim()) return t;
    if (memoria.has(t)) return memoria.get(t);
    let r;
    if (t.includes('\n')) r = t.split('\n').map(di).join('\n');
    else { r = buscar(t, 0); if (r == null) { faltan.add(t); r = t.replace(FECHA, fecha).replace(/ y (\d+) más\b/, ' and $1 more'); } }
    memoria.set(t, r); return r;
  }
  di.cargar = async () => { const r = await fetch(DATOS + 'idioma.json'); if (!r.ok) return; const d = await r.json(); D = d.t; P = d.p.map(([a, b]) => [new RegExp(a), b]); memoria.clear(); };
  /* Todo lo que la aplicación escribe pasa por estos tres sitios, así que nadie tiene que acordarse de di al programar. */
  const VISIBLES = new Set(['aria-label', 'aria-valuetext', 'placeholder', 'title', 'alt', 'label', 'data-t']);
  const texto = Object.getOwnPropertyDescriptor(Node.prototype, 'textContent'), nodo = document.createTextNode.bind(document), atributo = Element.prototype.setAttribute;
  Object.defineProperty(Node.prototype, 'textContent', {...texto, set(v) { texto.set.call(this, di(v)); }});
  document.createTextNode = t => nodo(di(String(t)));
  Element.prototype.setAttribute = function (k, v) { return atributo.call(this, k, VISIBLES.has(k) ? di(v) : v); };
  /* Los textos que ya vienen escritos en la página. En www.ase.es/en/ llegan traducidos; en la copia privada, no. */
  di.pagina = () => {
    document.documentElement.lang = 'en'; if (window.ASE_IDIOMA) return;
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT); let n;
    while ((n = w.nextNode())) {
      if (n.nodeType === 3) { if (!/^(SCRIPT|STYLE)$/.test(n.parentNode.tagName) && n.data.trim()) n.data = n.data.replace(/^(\s*)([\s\S]*?)(\s*)$/, (_, a, b, c) => a + di(b) + c); }
      else ['aria-label', 'placeholder', 'title', 'alt'].forEach(a => { if (n.hasAttribute(a)) n.setAttribute(a, di(n.getAttribute(a))); });
    }
  };
  return di;
})();

/* El enlace de la cabecera que cambia de lengua sin perder la página en la que se está. */
function cambiarIdioma(e) {
  if (window.ASE_PUBLICO) { e.currentTarget.href = (IDIOMA === 'es' ? 'en/' : '../') + location.hash; return; }
  e.preventDefault();
  try { localStorage.setItem('ase.idioma', IDIOMA === 'es' ? 'en' : 'es'); location.reload(); } catch (x) { avisar('Este navegador no deja guardar el idioma. La versión en inglés está en www.ase.es/en/.'); }
}
