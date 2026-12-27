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
  if (IDIOMA === 'es') return Object.assign(t => t, {cargar: async () => {}, pagina: () => {}, propio: () => {}, hecho: x => x}); // en español no hace nada
  const MES = {enero: 'January', febrero: 'February', marzo: 'March', abril: 'April', mayo: 'May', junio: 'June', julio: 'July', agosto: 'August', septiembre: 'September', octubre: 'October', noviembre: 'November', diciembre: 'December'};
  const DIA = {lunes: 'Monday', martes: 'Tuesday', 'miércoles': 'Wednesday', jueves: 'Thursday', viernes: 'Friday', 'sábado': 'Saturday', domingo: 'Sunday'};
  const M = Object.keys(MES).join('|'), MI = Object.values(MES).join('|'), DI = Object.values(DIA).join('|');
  const FECHA = new RegExp(`(?:(${Object.keys(DIA).join('|')})(,?) )?(?:(\\d{1,2}) de (${M})(?: de (\\d{4}))?|(${M}) de (\\d{4}))(?![\\wáéíóúñ])`, 'gi');
  const YA = `(?:(?:${DI}),? )?\\d{1,2} (?:${MI})(?: \\d{4})?|(?:${MI}) \\d{4}`; // una fecha que ya está en inglés
  const FICHAS = new RegExp(`(${YA})|(\\d+(?:[.,]\\d+)*)`, 'g');
  const fecha = (_, ds, coma, d, m, a, m2, a2) => (ds ? DIA[ds.toLowerCase()] + coma + ' ' : '') + (d ? d + ' ' + MES[m.toLowerCase()] + (a ? ' ' + a : '') : MES[m2.toLowerCase()] + ' ' + a2);
  const letras = /[a-záéíóúüñç]/i, faltan = window.ASE_FALTAN = new Set(), memoria = new Map(), propios = new Set();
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
  /* La frase tal cual o, si no, sin la puntuación de los bordes, que no forma parte de la clave. */
  function exacto(t) {
    let r = conInicial(t); if (r != null) return r;
    if (/[^.;][.;]$/.test(t)) { r = conInicial(t.slice(0, -1)); if (r != null) return r + t.slice(-1); }
    const n = /^([\d.,]+) (?=[a-záéíóúñü])/i.exec(t); if (n) { r = exacto(t.slice(n[0].length)); if (r != null) return n[0] + r; } // «33 sistemas de IA»: la cifra no hace falta en la clave
    const m = /^([\s.,;:()«»“”¿¡·…-]*)([\s\S]*?)([\s.,;:()«»“”…-]*)$/.exec(t); if (!m[1] && !m[3]) return null;
    const punto = /^\./.test(m[3]);
    r = conInicial(m[2] + (punto ? '.' : '')); if (r != null) return m[1] + r + (punto ? m[3].slice(1) : m[3]);
    r = conInicial(m[2]); return r == null ? null : m[1] + r + m[3];
  }
  const propio = x => { const s = x.replace(/\.$/, ''), o = cambiaInicial(x); return (propios.has(x) || propios.has(s) || propios.has(o)) && !Object.hasOwn(D, x) && !Object.hasOwn(D, s) && !Object.hasOwn(D, o); };
  function buscar(t, hondo) {
    if (!letras.test(t) || propio(t)) return t;
    const e = /^(\s*)([\s\S]*?)(\s*)$/.exec(t); if (e[1] || e[3]) { const q = buscar(e[2], hondo); return q == null ? null : e[1] + q + e[3]; }
    let r = exacto(t), tarde = null; if (r != null) return r;
    for (const [re, en] of P) {
      const x = re.exec(t); if (!x) continue;
      const pon = () => en.replace(/\$(\d)/g, (_, i) => x[i] == null ? '' : suelto(x[i])); if (!x.slice(1).some(y => y && LINDE.test(y) && !propio(y) && exacto(y) == null)) return pon(); tarde = tarde || pon; // un hueco que se come otra frase, solo si no hay nada mejor
    }
    if (hondo < 4) for (const c of CORTES) { r = frases(t, hondo, false, ...c); if (r != null) return r; } // por frases y, si no, como enumeración
    return tarde ? tarde() : null;
  }
  /* Frase a frase, probando antes con las más largas: un titular o un título pueden llevar dentro dos puntos. Con «parcial»,
     lo que no tiene traducción, casi siempre un nombre propio, se deja como está. */
  const LINDE = /[.?!] [A-ZÁÉÍÓÚÑ¿¡]/;
  const CORTES = [[/(?<=[.?!:;])\s+/, ' '], [/,\s+/, ', '], [/\s+(?:y|e)\s+/, ' y ', ' and '], [/\s+(?:o|ni por)\s+/, ' o ', ' or ']];
  function frases(t, hondo, parcial, corte = CORTES[0][0], une = ' ', sale = une) {
    const l = t.split(corte), r = []; if (l.length < 2 && !parcial) return null;
    for (let i = 0, j; i < l.length; i = j) {
      let q = null;
      for (j = l.length; j > i; j--) { const x = l.slice(i, j).join(une); q = propio(x) ? x : exacto(x); if (q != null) break; }
      if (q == null) { j = i + 1; q = l.length > 1 ? buscar(l[i], hondo + 1) : null; if (q == null) { if (!parcial) return null; faltan.add(l[i]); q = l[i].replace(FECHA, fecha); } }
      r.push(q);
    }
    return r.join(sale);
  }
  /* Un trozo de una frase con huecos, que puede ser un nombre propio o una lista de nombres: lo que no tiene traducción se deja. */
  const suelto = t => propio(t) ? t : buscar(t, 1) ?? t.split(', ').map(x => { const r = buscar(x, 2); if (r == null) faltan.add(x); return r ?? x.replace(FECHA, fecha); }).join(', ');
  function di(t) {
    if (t == null || typeof t === 'boolean') return t; t = String(t); if (!t.trim()) return t;
    if (memoria.has(t)) return memoria.get(t);
    let r;
    if (t.includes('\n')) r = t.split('\n').map(di).join('\n');
    else if (propios.has(t) && !Object.hasOwn(D, t)) r = t;
    else r = (buscar(t, 0) ?? frases(t, 0, true)).replace(/«/g, '“').replace(/»/g, '”');
    memoria.set(t, r); return r;
  }
  di.cargar = async () => { const r = await fetch(DATOS + 'idioma.json'); if (!r.ok) return; const d = await r.json(); D = d.t; P = d.p.map(([a, b]) => [new RegExp(a), b]); memoria.clear(); };
  /* Lo que llega de los datos ya está en su lengua final. */
  di.hecho = x => { if (typeof x === 'string') propios.add(x); else if (x && typeof x === 'object') Object.values(x).forEach(di.hecho); return x; };
  /* Títulos y firmas: se quedan en su lengua. */
  di.propio = (...l) => l.forEach(t => { if (t) propios.add(String(t)); });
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
  if (window.ASE_PUBLICO) { e.currentTarget.href = (IDIOMA === 'es' ? 'en/' : '../') + location.pathname.slice(CASA.pathname.length) + location.hash; return; }
  e.preventDefault();
  try { localStorage.setItem('ase.idioma', IDIOMA === 'es' ? 'en' : 'es'); location.reload(); } catch (x) { avisar('Este navegador no deja guardar el idioma. La versión en inglés está en www.ase.es/en/.'); }
}
