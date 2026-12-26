'use strict';
/* El corpus: biblioteca, fichas de la hoja de trabajo y encuestas, con un mismo formato. */
const ESCALAS = [{id: 'mundial', n: 'Mundial/multilateral', a: 'MUN'}, {id: 'ue', n: 'UE/Europa', a: 'UE'}, {id: 'espana', n: 'España estatal', a: 'ESP'}, {id: 'autonomica', n: 'Autonómica', a: 'AUT'},
  {id: 'latam', n: 'América Latina', a: 'AL'}, {id: 'eeuu', n: 'EE. UU.', a: 'EEUU'}, {id: 'otro', n: 'Otro país o región', a: 'OTR'}, {id: 'noterritorial', n: 'No territorial', a: 'NT'}];
const ESC = Object.fromEntries(ESCALAS.map(e => [e.id, e]));
const EMISOR = {A: 'organismos multilaterales y estadística pública', B: 'universidad, institutos independientes, sociedad civil y sindicatos', C: 'consultoras, laboratorios y fundaciones corporativas'};
const ESTATUTO = {a: 'datos primarios y registros', b: 'encuesta de percepción', c: 'modelización o prospectiva', d: 'auditoría sociotécnica, sociojurídica o etnográfica', e: 'ensayo o argumentación sin base empírica propia'};
const ESTADOS = {validada: ['Validada', 'ok'], destacada: ['Destacada', 'ok'], sinrevisar: ['Sin revisar', ''], pendiente: ['Pendiente de validar', ''], semilla: ['Semilla, por reverificar', 'marca'], descartada: ['Descartada', ''], duplicada: ['Duplicada', ''], rechazada: ['Rechazada', '']};
const IDIOMAS = {en: 'Inglés', es: 'Español', fr: 'Francés', de: 'Alemán', it: 'Italiano', pt: 'Portugués', ca: 'Catalán', gl: 'Gallego', eu: 'Euskera', da: 'Danés', kk: 'Kazajo', ru: 'Ruso'};
const ABIERTO = {gold: 'Acceso abierto', diamond: 'Acceso abierto', hybrid: 'Acceso abierto', bronze: 'Lectura libre en la editorial', green: 'Copia abierta en repositorio'};

/* ---------- lectura de pestañas ---------- */
function tabla(valores) {
  if (!valores || !valores.length) return {cab: [], filas: []};
  const filas = [];
  valores.slice(1).forEach((f, i) => { if (f && f.some(c => String(c == null ? '' : c).trim())) { f._n = i + 2; filas.push(f); } });
  return {cab: valores[0].map(norm), filas};
}
/* Devuelve una función que busca la columna por el principio de su nombre; con «=» exige el nombre exacto. */
function lector(t) {
  const memo = {};
  return (fila, ...claves) => {
    const k = claves.join('|');
    if (!(k in memo)) { memo[k] = -1; for (const c of claves) { const i = t.cab.findIndex(x => c[0] === '=' ? x === c.slice(1) : x.startsWith(c)); if (i >= 0) { memo[k] = i; break; } } }
    return memo[k] < 0 ? '' : String(fila[memo[k]] == null ? '' : fila[memo[k]]).trim();
  };
}
function tituloDesdeApa(apa, fuente) {
  const m = /\(\d{4}[^)]*\)\.\s+([\s\S]*)$/.exec(apa || ''); if (!m) return '';
  const resto = m[1], f = (fuente || '').replace(/\s*\(fuera de la lista de fuentes\)\s*$/i, '');
  let i = f ? resto.indexOf('. ' + f) : -1;
  if (i <= 0) { const m2 = /^([\s\S]+?[.?!])\s+[^.]+?,\s*\d+/.exec(resto); if (m2) return m2[1].replace(/\.$/, '').trim(); i = resto.search(/[.?!]\s/); }
  return cortar((i > 0 ? resto.slice(0, i + (/[?!]/.test(resto[i]) ? 1 : 0)) : resto).trim(), 220);
}
function escalaDe(t) {
  const n = norm(t), det = (/\(([^)]+)\)/.exec(t || '') || [])[1] || '';
  const p = [['mundial', 'mundial'], ['ue', 'ue'], ['espana', 'espana'], ['autonomica', 'autonomica'], ['america latina', 'latam'], ['ee. uu', 'eeuu'], ['ee.uu', 'eeuu'], ['no territorial', 'noterritorial']].find(x => n.startsWith(x[0]));
  return {id: p ? p[1] : n ? 'otro' : '', det};
}
function fechaNorm(t) {
  const m = /^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?$/.exec(t || ''); if (m) return m[1] + '-' + (m[2] || '00') + '-' + (m[3] || '00');
  const a = /(\d{4})/.exec(t || ''), n = norm(t), i = MESES.findIndex(x => new RegExp('\\b' + x.slice(0, 3)).test(n));
  return a ? a[1] + '-' + (i >= 0 ? String(i + 1).padStart(2, '0') : '00') + '-00' : '';
}
/* Año con decimales. Sin mes se sitúa a mitad de año, y sin día a mitad de mes. */
function anioDecimal(iso) {
  const m = /^(\d{4})-?(\d{2})?-?(\d{2})?/.exec(iso || ''); if (!m) return null;
  const mes = Number(m[2]) || 0, dia = Number(m[3]) || 0; return Number(m[1]) + (mes ? (mes - 1 + (dia || 15) / 31) / 12 : .5);
}
/* La lengua de una ficha de la hoja, que empieza por ella: «EN, abierto CC BY» o «Inglés; acceso abierto». */
const LENGUA = {ingles: 'en', english: 'en', espanol: 'es', spanish: 'es', frances: 'fr', french: 'fr', aleman: 'de', german: 'de', portugues: 'pt', portuguese: 'pt', catalan: 'ca', italiano: 'it', italian: 'it', gallego: 'gl', galician: 'gl', euskera: 'eu', basque: 'eu', danes: 'da', danish: 'da'};
const lenguaDe = t => { const w = (/^[a-z]+/.exec(norm(t)) || [''])[0]; return LENGUA[w] || (w.length === 2 ? w : ''); };
/* Un nombre corto y estable a partir de un texto. La fila de una ficha cambia cuando entran o salen otras; su clave, no. */
const cifrar = t => { let n = 2166136261; for (const c of String(t)) n = Math.imul(n ^ c.codePointAt(0), 16777619) >>> 0; return n.toString(36); };
/* En pantalla, las rayas de la hoja se leen como comas. El dato original no se toca. */
const sinRaya = t => String(t || '').replace(/\s*—\s*(?=[,.;:)])/g, '').replace(/\(\s*—\s*/g, '(').replace(/\s*—\s*/g, ', ');
function fichasDeLaHoja(tabs) {
  const out = [], usados = new Set();
  [['Registro', 'entrega'], ['Informes', 'fecha de deteccion'], ['Libros', 'fecha de deteccion']].forEach(([pest, det]) => {
    const t = tabla(tabs[pest]), c = lector(t), libro = pest === 'Libros';
    t.filas.forEach(f => {
      const apa = c(f, 'referencia apa'), fuente = libro ? c(f, 'editorial') : c(f, 'fuente', 'institucion'), val = norm(c(f, '=validacion')), web = norm(c(f, 'estado web')), tipo = norm(pest === 'Informes' ? c(f, 'tipo de registro') : c(f, '=tipo'));
      const estado = web.startsWith('descartado') ? 'descartada' : web.startsWith('duplicado') ? 'duplicada' : val.startsWith('rechazado') ? 'rechazada' : val.startsWith('destacado') ? 'destacada' : val.startsWith('validado') ? 'validada' : val === 'sin revisar' ? 'sinrevisar' : web.startsWith('semilla') ? 'semilla' : 'pendiente';
      const clase = libro ? 'libro' : pest === 'Informes' ? 'informe' : tipo.startsWith('preprint') ? 'preprint' : 'artículo', esc = escalaDe(c(f, '=escala')), fecha = fechaNorm(c(f, 'fecha de publicacion')), hall = sinRaya(c(f, 'ideas principales', 'hallazgos', 'de que trata')), met = sinRaya(c(f, 'metodologia', 'evidencia')), garantia = libro && !met.includes(' | '); // en la copia privada llega entera la nota de dónde se comprobó
      const titulo = (c(f, 'titulo') || tituloDesdeApa(apa, fuente) || cortar(apa, 160) || 'Sin título').replace(/\s*\[[^\]]{3,30}\]\.?$/, ''), firma = Array.from({length: 9}, (_, i) => f[i] == null ? '' : String(f[i])).join('|'), publica = estado === 'validada' || estado === 'destacada', activa = !['descartada', 'duplicada', 'rechazada'].includes(estado);
      const donde = sinRaya(fuente.replace(/\s*\(fuera de la lista de fuentes\)\s*$/i, '')), quien = pest === 'Registro' ? firmar({autores: autoriaDe(apa).map(a => [a[1], a[0]].filter(Boolean).join(' '))}) : '';
      let id = pest + '-' + cifrar(c(f, 'clave de duplicado') || titulo); if (usados.has(id)) id += '-' + f._n; usados.add(id);
      /* «libre»: sale en la web con «Sin revisar» porque ha pasado el cotejo. En la copia privada, donde la hoja está entera, lo dice la mesa. */
      out.push({id, origen: 'hoja', pestana: pest, fila: f._n, firma, clase, titulo, libre: activa && !publica && (estado === 'sinrevisar' || !!(ASE.esLibre && ASE.esLibre(firma))),
        ...(libro ? {rotulos: ['De qué trata', garantia ? 'Garantías' : 'Evidencia'], isbn: c(f, 'isbn')} : {}), sub: libro ? fuente : pest === 'Registro' && quien ? donde : '', firmaTxt: libro ? c(f, 'autoria') : pest === 'Registro' && quien ? quien : donde, fuente: donde, fecha, anio: Number(fecha.slice(0, 4)) || null, ords: (c(f, 'ordenes').match(/\d+/g) || []).map(Number).filter(n => n >= 1 && n <= 12),
        esc: esc.id, escDet: esc.det, em: (/^[ABC]/.exec(c(f, 'tipo de emisor')) || [''])[0], est: norm(c(f, 'estatuto')).match(/\b[a-e]\b/g) || [], idioma: c(f, 'idioma'), apa, doi: c(f, 'doi'), url: c(f, '=url'), hallazgos: hall, metodo: garantia && met ? mayus(met) + '.' : met,
        relacion: c(f, 'relacion'), deteccion: c(f, det), estado, publica, activa, marcas: /\[NO VERIFICABLE/i.test(hall + met + c(f, 'idioma'))});
    });
  });
  return out;
}

/* ---------- biblioteca ---------- */
const nombres = o => o.autores && o.autores.length ? o.autores : o.editores || [], INGLES = IDIOMA === 'en', UNE = INGLES ? ' and ' : ' y ';
function firmar(o, max = 3) {
  const a = nombres(o), n = o.n_autores || a.length, ed = !(o.autores && o.autores.length) && a.length; if (!a.length) return '';
  return (a.length <= max ? (a.length > 1 ? a.slice(0, -1).join(', ') + UNE + a[a.length - 1] : a[0]) : a[0] + UNE + (n - 1) + (INGLES ? ' more' : ' más')) + (ed ? (a.length > 1 ? ' (eds.)' : ' (ed.)') : '');
}
const tituloObra = o => o.titulo + (o.subtitulo ? (/[?!.:]$/.test(o.titulo) ? ' ' : ': ') + o.subtitulo : '');
const enlaceObra = o => o.doi ? 'https://doi.org/' + o.doi : enlaceSeguro(o.enlace || o.url_abierta) || (o.ol ? 'https://openlibrary.org' + o.ol : '');
function procedencia(o) {
  if (o.tipo === 'artículo' || o.tipo === 'preprint') return (o.fuente || o.editorial || '') + (o.volumen ? ', ' + o.volumen + (o.numero ? '(' + o.numero + ')' : '') : '');
  return o.tipo === 'capítulo' ? (INGLES ? 'In ' : 'En ') + (o.fuente || (INGLES ? 'edited volume' : 'obra colectiva')) + (o.editorial ? '. ' + o.editorial : '') : o.editorial || o.fuente || '';
}
/* Cita en APA 7 a partir de los metadatos, en texto plano y sin cursivas. */
const iniciales = n => String(n || '').split(/\s+/).filter(Boolean).map(p => p.split('-').map(x => x[0].toUpperCase() + '.').join('-')).join(' ');
function apaNombres(pares, sueltos) {
  let l = pares && pares.length ? pares.map(p => p[1] ? p[0] + ', ' + iniciales(p[1]) : p[0]) : (sueltos || []).map(n => { const t = n.trim().split(/\s+/); return t.length > 1 ? t[t.length - 1] + ', ' + iniciales(t.slice(0, -1).join(' ')) : n; });
  if (l.length > 20) l = l.slice(0, 19).concat(['…', l[l.length - 1]]);
  return l.length > 1 ? l.slice(0, -1).join(', ') + (INGLES ? ', & ' : ' y ') + l[l.length - 1] : l[0] || '';
}
const apaObra = o => { const t = apa7(o); traducir.propio(t); return t; };
function apa7(o) {
  const aut = apaNombres(o.ap, o.autores), eds = apaNombres(o.ap_ed, o.editores), nEd = (o.ap_ed || o.editores || []).length, punto = x => x ? (/[.?!…]$/.test(x) ? x : x + '.') : '';
  const cab = aut || (eds ? eds + (nEd > 1 ? ' (Eds.)' : ' (Ed.)') : ''), t = tituloObra(o), fin = o.doi ? ' https://doi.org/' + o.doi : enlaceSeguro(o.enlace) ? ' ' + o.enlace : '';
  const ini = (cab ? punto(cab) + ' ' : '') + '(' + (o.anio || (INGLES ? 'n.d.' : 's. f.')) + '). ';
  if (o.tipo === 'artículo') return ini + punto(t) + ' ' + (o.fuente || '') + (o.volumen ? ', ' + o.volumen + (o.numero ? '(' + o.numero + ')' : '') : '') + (o.paginas ? ', ' + o.paginas : '') + '.' + fin;
  if (o.tipo === 'preprint') return ini + punto(t) + ' ' + punto(o.fuente || o.editorial || 'Preprint') + fin;
  if (o.tipo === 'capítulo') return ini + punto(t) + (INGLES ? ' In ' : ' En ') + (aut && eds ? eds + (nEd > 1 ? ' (Eds.), ' : ' (Ed.), ') : '') + (o.fuente || '') + (o.paginas ? ' (pp. ' + o.paginas + ')' : '') + '. ' + punto(o.editorial) + fin;
  return ini + punto(t) + ' ' + (o.editorial && !cab.startsWith(o.editorial) ? punto(o.editorial) : '') + fin;
}
const claveBib = o => { const p = (o.ap && o.ap[0] && o.ap[0][0]) || (o.ap_ed && o.ap_ed[0] && o.ap_ed[0][0]) || (nombres(o)[0] || 'anon').split(/\s+/).pop(); return norm(p).replace(/[^a-z0-9]/g, '') + (o.anio || '') + (norm(o.titulo).split(/\s+/).find(w => w.length > 3) || '').replace(/[^a-z0-9]/g, ''); };
/* Las fichas de la hoja solo traen la cita en APA: se descompone para que un gestor de referencias la entienda. */
const APA = /^([\s\S]*?)\s*\((\d{4})[^)]*\)\.\s+([\s\S]*)$/;
function autoriaDe(apa, defecto = '') {
  const m = APA.exec(apa || ''), quien = (m ? m[1] : defecto).replace(/\s*\((?:eds?|coords?)\.\)\.?$/i, '').trim(), ap = [];
  const RE = /([^,&]+?),\s*(\p{Lu}\.(?:[\s-]*\p{Lu}\.)*)(?=\s*(?:,|&|\sy\s|…|$))/gu; let x, usado = 0;
  while ((x = RE.exec(quien))) { ap.push([x[1].replace(/^[\s,&…]+|^\s*y\s+/g, '').trim(), x[2].trim()]); usado += x[0].length; }
  if (usado < quien.length * .6) { ap.length = 0; quien.replace(/\.$/, '').split(/\s*,?\s*&\s*/).filter(Boolean).forEach(n => ap.push([n])); }
  return ap;
}
function obraDeFicha(p) {
  const apa = p.apa || '', m = APA.exec(apa), ap = autoriaDe(apa, p.firmaTxt);
  if (p.clase === 'libro') return {tipo: 'libro', titulo: p.titulo, ap, autores: ap.map(a => a.join(', ')), anio: p.anio || (m ? Number(m[2]) : ''), fuente: '', editorial: p.sub, doi: p.doi, enlace: p.url, idioma: ''};
  const cola = m ? m[3].slice(Math.max(0, m[3].indexOf(p.fuente)) + p.fuente.length) : '', v = /^,\s*(\d+)?\s*(?:\((\d[^)]*)\))?(?:,\s*([^.[]+?))?\.(?:\s|$)/.exec(cola) || [], doi = (/10\.\d{4,9}\/[^\s;\]]+/.exec(p.doi || '') || /10\.\d{4,9}\/[^\s;\]]+/.exec(apa) || [''])[0].replace(/[.,]+$/, ''), art = p.clase === 'artículo';
  return {tipo: p.clase, titulo: p.titulo, ap, autores: ap.map(a => a.join(', ')), anio: p.anio || (m ? Number(m[2]) : ''), fuente: p.clase === 'informe' ? '' : p.fuente, volumen: art ? v[1] || '' : '', numero: art ? v[2] || '' : '', paginas: art ? (v[3] || '').replace(/^Artículo\s+/i, '').trim() : '', editorial: p.clase === 'informe' ? p.fuente : '', doi, enlace: p.url, idioma: lenguaDe(p.idioma)};
}
function bibtex(l) {
  const T = {'artículo': 'article', 'libro': 'book', 'capítulo': 'incollection', 'informe': 'techreport', 'preprint': 'misc'}, y = (p, x) => p && p.length ? p.map(q => q[1] ? q[0] + ', ' + q[1] : '{' + q[0] + '}').join(' and ') : (x || []).join(' and '), limpia = (k, v) => /url|doi/.test(k) ? v : (/author|editor/.test(k) ? String(v) : String(v).replace(/[{}]/g, '')).replace(/&/g, '\\&');
  return l.map(o => '@' + (T[o.tipo] || 'misc') + '{' + claveBib(o) + ',\n' + [['title', tituloObra(o)], ['author', y(o.ap, o.autores)], ['editor', y(o.ap_ed, o.autores && o.autores.length ? [] : o.editores)], ['year', o.anio], [o.tipo === 'capítulo' ? 'booktitle' : 'journal', /art|cap/.test(o.tipo) ? o.fuente : ''],
    ['volume', o.volumen], ['number', o.numero], ['pages', o.paginas], [o.tipo === 'informe' ? 'institution' : 'publisher', o.tipo === 'artículo' ? '' : o.editorial], ['doi', o.doi], ['isbn', (o.isbn || [])[0]], ['url', enlaceObra(o)], ['langid', (o.idioma || '').slice(0, 2)]]
    .filter(x => x[1]).map(x => '  ' + x[0] + ' = {' + limpia(x[0], x[1]) + '}').join(',\n') + '\n}').join('\n\n');
}
function ris(l) {
  const T = {'artículo': 'JOUR', 'libro': 'BOOK', 'capítulo': 'CHAP', 'informe': 'RPRT', 'preprint': 'GEN'};
  return l.map(o => ['TY  - ' + (T[o.tipo] || 'GEN'), ...(o.ap && o.ap.length ? o.ap.map(p => p[1] ? p[0] + ', ' + p[1] : p[0]) : o.autores || []).map(a => 'AU  - ' + a), ...(o.autores && o.autores.length ? [] : (o.editores || []).map(a => 'ED  - ' + a)), 'TI  - ' + tituloObra(o), o.anio && 'PY  - ' + o.anio,
    o.fuente && o.tipo !== 'libro' && (o.tipo === 'capítulo' ? 'T2  - ' : 'JO  - ') + o.fuente, o.volumen && 'VL  - ' + o.volumen, o.numero && 'IS  - ' + o.numero, ...(o.paginas ? String(o.paginas).split(/\s*[-–]\s*/).slice(0, 2).map((x, i) => (i ? 'EP  - ' : 'SP  - ') + x) : []), o.editorial && o.tipo !== 'artículo' && 'PB  - ' + o.editorial, o.doi && 'DO  - ' + o.doi, o.isbn && o.isbn[0] && 'SN  - ' + o.isbn[0], enlaceObra(o) && 'UR  - ' + enlaceObra(o), o.idioma && 'LA  - ' + o.idioma.slice(0, 2), 'ER  - '].filter(Boolean).join('\n')).join('\n\n');
}

/* ---------- corpus unificado ---------- */
ASE.corpus = [];
function construirCorpus() {
  const D = ASE.datos, tabs = D.hoja ? D.hoja.tabs : {};
  const obras = D.biblioteca.obras.map(o => ({id: 'obra-' + o.clave, origen: 'biblioteca', clase: o.tipo, titulo: tituloObra(o), firmaTxt: firmar(o), sub: procedencia(o), fecha: o.fecha || String(o.anio || ''), anio: o.anio, ords: o.ords || [], idioma: (o.idioma || '').slice(0, 2), abierta: !!ABIERTO[o.acceso], em: o.em || '', publica: o.pub !== false, activa: true, nueva: !!o.nueva, url: enlaceObra(o), obra: o}));
  const fichas = fichasDeLaHoja(tabs);
  const enc = D.encuestas.encuestas.map(e => ({id: 'enc-' + e.id, origen: 'encuestas', clase: 'encuesta', titulo: e.n, firmaTxt: e.prod, sub: e.muestra, fecha: fechaNorm(e.campo) || String(e.anio), anio: e.anio, ords: e.ords || [], esc: e.esc, em: e.em, est: e.est || [], publica: !!e.revisada, libre: !e.revisada && e.pub !== false, activa: true, nueva: !!e.nueva, url: e.url || e.cues || (e.doi ? 'https://doi.org/' + e.doi : ''), enc: e}));
  ASE.corpus = obras.concat(fichas, enc);
  ASE.corpus.forEach(p => { p.t = anioDecimal(p.fecha) || (p.anio ? p.anio + .5 : null); if (p.t > ASE.ahora) p.t = ASE.ahora; p.busca = norm([p.titulo, p.firmaTxt, p.sub, p.hallazgos, p.doi, p.anio].join(' ')); });
  ASE.libros = (D.colecciones ? D.colecciones.obras : []).map(libroComprobado); // aparte del fondo de la dirección: están sin validar
  const porIsbn = {}; ASE.libros.forEach(p => p.libro.isbn.forEach(i => { porIsbn[i] = p; })); // el que se valida en la hoja dice sus garantías, y dónde constan, como en Colecciones
  fichas.forEach(p => { const l = p.isbn && porIsbn[p.isbn]; if (l) Object.assign(p, {rotulos: l.rotulos, metodo: l.metodo, accion: l.accion}); });
  ASE.porId = Object.fromEntries(ASE.corpus.concat(ASE.libros).map(p => [p.id, p]));
  ((D.colecciones || {}).colecciones || []).forEach(c => c.vols.concat(c.espera || []).forEach(v => traducir.propio(v.t, v.a))); ((D.revistas || {}).revistas || []).forEach(r => traducir.propio(r.n));
  ASE.corpus.concat(ASE.libros).forEach(p => traducir.propio(p.titulo, p.firmaTxt, p.apa, p.origen === 'encuestas' ? '' : p.sub));
  ASE.corpus.forEach(p => { if (p.origen === 'hoja') traducir.propio(p.hallazgos, p.metodo, p.relacion); });
}
/* Un libro de la primera tanda comprobada, con el formato común. */
function libroComprobado(o) {
  const nom = l => (l || []).map(a => [a[1], a[0]].filter(Boolean).join(' ')), obra = {tipo: 'libro', titulo: o.titulo, ap: o.autores || [], ap_ed: o.editores || [], autores: nom(o.autores), editores: nom(o.editores), anio: o.anio, editorial: o.editorial, doi: o.doi, isbn: o.isbn, idioma: o.idioma, enlace: o.url, acceso: o.abierto ? 'gold' : o.abierto === false ? 'closed' : ''};
  const p = {id: 'libro-' + o.id, origen: 'libros', clase: 'libro', titulo: o.titulo, firmaTxt: firmar(obra), sub: o.editorial + (o.coleccion ? ', ' + o.coleccion : ''), fecha: o.fecha, anio: o.anio, ords: o.ambitos, esc: o.escala, em: o.emisor, est: o.estatuto, idioma: o.idioma, abierta: !!o.abierto, publica: true, activa: true, url: o.url, obra, libro: o, rotulos: ['De qué trata', 'Garantías'], hallazgos: o.trata, metodo: mayus(o.garantia) + (o.rigor === 'R2' && !/declar/.test(o.garantia) ? ', ' + traducir('sin declaración expresa de revisión para este libro') + '.' : '.'),
    accion: q => h('p', {class: 'nota'}, h('b', {text: 'Dónde consta. '}), (o.registros || []).map((x, i) => [i ? ', ' : '', h('a', {href: x[1], rel: 'noopener', text: x[0]})]), o.garantia_url ? [o.registros && o.registros.length ? '. ' : '', h('a', {href: o.garantia_url, rel: 'noopener', text: 'Dónde se declara la revisión'})] : null, '. ' + (o.validada || q.origen === 'hoja' && q.publica ? 'Validado por la dirección.' : 'La dirección no lo ha revisado.'))};
  p.busca = norm([p.titulo, p.firmaTxt, p.sub, o.trata, o.doi, o.isbn.join(' '), p.anio].join(' ')); return p;
}
/* En la vista pública solo entra lo publicable: obras con «pub», fichas y encuestas validadas por la dirección y, con su etiqueta, las que se han cotejado con su fuente. */
const visibles = () => ASE.corpus.filter(p => p.activa && (ASE.vista !== 'publica' || p.publica || p.libre));

/* Tejuelo: órdenes, escala, emisor y estatuto. */
function tejuelo(p) {
  return h('span', {class: 'tej', 'data-t': 'Tejuelo\n' + (p.ords.map(n => ORDEN(n).largo).join('; ') || 'Sin ámbito') + '\nEscala: ' + (p.esc ? ESC[p.esc].n : 'sin asignar') + '\nEmisor ' + (p.em || 'sin asignar') + (EMISOR[p.em] ? ': ' + EMISOR[p.em] : '') + '\nEstatuto: ' + ((p.est || []).map(e => e + ', ' + ESTATUTO[e]).join('; ') || 'sin asignar')},
    h('span', {text: p.ords.length ? p.ords.join(' ') : '?'}), h('span', {text: p.esc ? ESC[p.esc].a : '?'}), h('span', {text: p.em || '?'}), h('span', {text: (p.est || []).join(' ') || '?'}));
}
const CLASE_N = {'libro': 'Libro', 'capítulo': 'Capítulo', 'artículo': 'Artículo', 'preprint': 'Preprint', 'informe': 'Informe', 'encuesta': 'Encuesta'};
const claveFoto = p => p.crudo ? p.crudo.id : p.id;
/* Un libro en la estantería. La portada dibuja lo que ya dice el texto, a veces cortado: el lector de pantalla oye el texto entero. */
const lomo = (pieza, portada, titulo, firma, ...pie) => { portada.setAttribute('aria-hidden', 'true'); return h('button', {type: 'button', onclick: () => abrirPieza(pieza)}, portada, h('span', {class: 'oculto', text: titulo + '.'}), firma ? h('span', {class: 'oculto', text: firma + '.'}) : null, pie, h('span', {class: 'oculto', text: 'Ver la ficha'})); };
const portadaDe = (p, rotulo) => foto(claveFoto(p), p.titulo) || caratula({clase: p.clase === 'dato' ? 'informe' : p.clase, rotulo, titulo: p.obra ? p.obra.titulo : p.titulo, firma: p.obra ? firmar(p.obra, 2) : p.firmaTxt, anio: p.anio, ordenes: p.ords, pie: p.obra ? (/art|pre/.test(p.clase) ? p.obra.fuente : p.obra.editorial) : p.origen === 'hoja' ? p.sub : ''});
function pildoras(p) {
  const pub = ASE.vista === 'publica', e = ESTADOS[p.estado];
  return [p.nueva ? h('span', {class: 'pill pill--nueva', text: 'Propuesta nueva'}) : null, p.libre ? h('span', {class: 'sello', 'data-t': 'Sin revisar por la dirección\n' + (p.enc ? 'En «Comprobado en», la ficha dice con qué documento se ha cotejado.' : 'Un programa ha cotejado la ficha con su documento: título, fecha y cifras.'), text: pub ? 'Sin revisar' : 'En la web, sin revisar'}) : null,
    p.origen === 'hoja' && !(pub && p.libre) ? h('span', {class: 'pill' + (e[1] ? ' pill--' + e[1] : ''), text: e[0]}) : null, p.marcas && !pub ? h('span', {class: 'pill pill--marca', text: 'Datos por reverificar'}) : null];
}
/* Las ideas de un artículo son apuntes separados por punto y coma: se leen mejor en lista. No se corta dentro de un paréntesis. */
function enIdeas(t) { const l = ['']; let d = 0; for (const c of t) { if (c === '(') d++; else if (c === ')') d--; if (c === ';' && !d) l.push(''); else l[l.length - 1] += c; } return l.map(x => x.trim().replace(/([^.])\.$/, '$1')).filter(Boolean); }
/* Ficha completa en el panel lateral. */
function abrirPieza(p) {
  if (p.enc && ASE.abrirEncuesta) return ASE.abrirEncuesta(p.enc);
  const o = p.obra, dl = h('dl', {class: 'ficha-dl'}), par = (a, b) => { if (b) dl.append(h('dt', {text: a}), h('dd', null, b)); };
  const cita = o ? apaObra(o) : INGLES ? p.apa.replace(/, Artículo (?=[\w-]+\.)/, ', Article ') : p.apa, cuerpo = []; if (!o) traducir.propio(cita);
  cuerpo.push(h('div', {class: 'ficha-alto'}, fotoDe(claveFoto(p)) ? h('div', null, portadaDe(p), creditoFoto(claveFoto(p))) : portadaDe(p), h('div', null, h('p', {class: 'ficha-quien', text: p.firmaTxt}), h('p', {class: 'nota', text: [CLASE_N[p.clase], p.sub, p.fecha ? fechaLarga(p.fecha) : p.anio].filter(Boolean).join('. ')}), h('p', {class: 'chips', style: 'margin-top:10px'}, pildoras(p)),
    h('p', {class: 'chips', style: 'margin-top:12px'}, enlaceSeguro(p.url) ? h('a', {class: 'boton boton--lleno', href: p.url, rel: 'noopener', text: 'Abrir la fuente'}) : null, p.origen !== 'encuestas' ? botonEstante(p) : null))));
  if (p.em === 'C') cuerpo.push(h('p', {class: 'critica'}, h('b', {text: 'Emisor tipo C. '}), 'Consultora, laboratorio o fundación corporativa: conviene separar el dato de cómo lo presenta quien lo publica.'));
  const rot = p.rotulos || [p.pestana === 'Registro' ? 'Ideas principales' : 'Hallazgos', 'Metodología y límites'];
  const ideas = p.pestana === 'Registro' ? enIdeas(p.hallazgos).map(mayus) : []; traducir.propio(...ideas); // ya vienen en su lengua
  if (p.hallazgos) cuerpo.push(h('div', null, h('h4', {text: rot[0]}), ideas.length > 2 ? h('ul', {class: 'ideas prosa'}, ideas.map(x => h('li', {text: x}))) : h('p', {class: 'prosa', text: p.hallazgos})));
  if (p.metodo) cuerpo.push(h('div', null, h('h4', {text: rot[1]}), h('p', {class: 'prosa', text: p.metodo})));
  if (p.libre) cuerpo.push(h('div', {class: 'lim'}, h('p', null, h('b', {text: 'De dónde sale esta ficha. '}), 'La ha redactado un modelo de lenguaje a partir de la fuente. Un programa ha comprobado que el documento existe y se titula igual, que la fecha cuadra y que las cifras están en el texto, pero no que signifiquen lo que dice la ficha. La dirección no la ha revisado: abre la fuente antes de citarla.'),
    /\b(?:Claude|Anthropic)\b/.test(p.titulo + ' ' + p.hallazgos + ' ' + p.metodo) ? h('p', null, h('b', {text: 'Aviso. '}), 'Esta fuente habla de Claude o de Anthropic, su empresa, y Claude es el modelo que ha redactado la ficha.') : null));
  if (p.resena) cuerpo.push(h('div', null, h('h4', {text: 'Reseña'}), h('p', {class: 'prosa', text: p.resena.resena}), h('p', {class: 'nota', style: 'margin-top:6px'}, 'Redactada con IA, ' + (p.resena.revisada ? 'validada por la dirección. ' : 'sin revisar por la dirección. '), h('a', {href: '#resena-' + p.crudo.id, text: 'Abrir su página'}))));
  if (p.motivo) cuerpo.push(h('p', {class: 'nota'}, h('b', {text: 'Por qué está aquí. '}), p.motivo + ' Entró el ' + fechaLarga(p.dia) + '.'));
  if (o && o.nota) cuerpo.push(h('p', {class: 'nota', text: o.nota}));
  par('Ámbitos', p.ords.length ? h('span', null, p.ords.map((n, i) => [i ? ', ' : '', ORDEN(n).largo]).flat(), p.origen !== 'hoja' && p.origen !== 'encuestas' ? h('span', {class: 'nota', text: p.origen === 'diario' ? ' (automáticos, sin revisar)' : ' (propuesta, sin validar)'}) : null) : null);
  if (p.crudo && p.crudo.publicada) par('Versión publicada', h('a', {href: 'https://doi.org/' + p.crudo.publicada.doi, rel: 'noopener', text: p.crudo.publicada.en}));
  par('Escala', p.esc ? ESC[p.esc].n + (p.escDet ? ' (' + p.escDet + ')' : '') : ''); par('Emisor', p.em ? 'Tipo ' + p.em + ', ' + EMISOR[p.em] : ''); par('Estatuto', (p.est || []).map(e => e + ', ' + ESTATUTO[e]).join('; '));
  if (o) { par('Idioma', IDIOMAS[(o.idioma || '').slice(0, 2)]); par('Acceso', ABIERTO[o.acceso] || (o.acceso === 'closed' ? 'Cerrado' : '')); par('ISBN', (o.isbn || [])[0]); par('DOI', o.doi); }
  else { // al público no le dicen nada la fila de la hoja ni de qué lista salió la ficha
    const pub = ASE.vista === 'publica'; par('Idioma y acceso', p.idioma.replace(/^[A-Z]{2}(?=[,;]|$)/, m => IDIOMAS[m.toLowerCase()] || m)); if (!pub || !/^(Semilla|Desdoblada)/.test(p.relacion)) par('Relación', p.relacion);
    if (pub) par('Detectada', fechaLarga(p.deteccion)); else par('Origen', 'Pestaña ' + p.pestana + ', fila ' + p.fila + ', detectada el ' + fechaLarga(p.deteccion));
  }
  cuerpo.push(dl);
  if (cita) cuerpo.push(h('div', null, h('h4', {text: 'Cita en APA 7'}), h('p', {class: 'apa', text: cita}), h('button', {class: 'boton', type: 'button', text: 'Copiar la cita', onclick: e => copiar(cita, e.currentTarget)})));
  if (p.accion) cuerpo.push(p.accion(p));
  abrirPanel(p.titulo, cuerpo);
}

/* ---------- mi estantería: vive en este navegador ---------- */
ASE.estante = new Set();
try { JSON.parse(localStorage.getItem('ase.estante') || '[]').forEach(x => ASE.estante.add(x)); } catch (e) { /* sin almacenamiento */ }
function alternarEstante(id) {
  if (ASE.estante.has(id)) ASE.estante.delete(id); else ASE.estante.add(id);
  try {
    localStorage.setItem('ase.estante', JSON.stringify([...ASE.estante]));
    const c = {}; ASE.estante.forEach(x => { const p = ASE.porId[x]; if (p && p.crudo) c[x] = p.crudo; }); localStorage.setItem('ase.estante.diario', JSON.stringify(c)); // las del archivo diario se guardan enteras
  } catch (e) { /* sin almacenamiento */ }
  document.dispatchEvent(new CustomEvent('ase:estante'));
}
function botonEstante(p) {
  const b = h('button', {class: 'boton', type: 'button'}), pinta = () => { const on = ASE.estante.has(p.id); b.textContent = on ? 'En mi estantería' : 'Guardar'; b.setAttribute('aria-pressed', on); };
  b.addEventListener('click', () => { alternarEstante(p.id); pinta(); }); pinta(); return b;
}
