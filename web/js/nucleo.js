'use strict';
/* Núcleo: utilidades, estado, rutas, descripción emergente, panel lateral y exportación. */
const ASE = window.ASE = {
  datos: {}, vistas: {}, estado: {}, montadas: {},
  sitioPublico: !!window.ASE_PUBLICO,          // la versión de www.ase.es lo pone a true
  vista: window.ASE_PUBLICO ? 'publica' : 'redaccion'
};

/* La fecha de hoy en años con decimales. Los datos son del 21 de diciembre de 2026, así que nunca queda antes. */
ASE.ahora = (() => { const d = new Date(); return Math.max(2026.97, d.getFullYear() + (d.getMonth() + d.getDate() / 31) / 12); })();

/* ---------- DOM ---------- */
const $ = (q, r) => (r || document).querySelector(q);
const $$ = (q, r) => Array.from((r || document).querySelectorAll(q));
function poner(e, hijos) {
  hijos.flat(Infinity).forEach(k => { if (k == null || k === false) return; e.appendChild(k.nodeType ? k : document.createTextNode(String(k))); });
  return e;
}
function h(tag, at, ...hijos) {
  const e = document.createElement(tag);
  for (const k in at || {}) {
    const v = at[k];
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v;
    else if (k === 'text') e.textContent = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? '' : k === 'href' && v[0] === '#' ? enlace(v.slice(1)) : v);
  }
  return poner(e, hijos);
}
const SVGNS = 'http://www.w3.org/2000/svg';
function s(tag, at, ...hijos) {
  const e = document.createElementNS(SVGNS, tag);
  for (const k in at || {}) {
    if (at[k] == null || at[k] === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), at[k]); else e.setAttribute(k, at[k]);
  }
  return poner(e, hijos);
}
const vaciar = e => { while (e.firstChild) e.removeChild(e.firstChild); return e; };

/* ---------- texto y números ---------- */
const norm = t => String(t == null ? '' : t).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
const MILLAR = IDIOMA === 'es' ? '.' : ',', DECIMAL = IDIOMA === 'es' ? ',' : '.'; // 1.234,5 en español y 1,234.5 en inglés
const miles = n => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, MILLAR);
const num = (v, d = 1) => { if (v == null || isNaN(v)) return 'sin dato'; const [e, f] = Number(v).toFixed(d).split('.'); return f ? e.replace(/\B(?=(\d{3})+(?!\d))/g, MILLAR) + DECIMAL + f : e; };
const pct = (v, d = 1) => v == null || isNaN(v) ? 'sin dato' : num(v, d) + '%';
const plural = (n, uno, varios) => miles(n) + ' ' + (n === 1 ? uno : varios);
const cortar = (t, n) => { t = String(t || ''); if (t.length <= n) return t; const c = t.slice(0, n - 1).replace(/[\s,;:.]+$/, '') + '…'; traducir.propio(c); return c; }; // lo recortado son nombres y títulos
/* Búsqueda: una palabra vale si alguna del texto empieza así; con cinco letras o más, también si aparece dentro. */
const casa = (texto, w) => { const i = texto.indexOf(w); if (i < 0) return false; if (w.length > 4) return true; for (let k = i; k >= 0; k = texto.indexOf(w, k + 1)) if (k === 0 || !/[a-z0-9]/.test(texto[k - 1])) return true; return false; };
const palabras = q => norm(q).split(/\s+/).filter(Boolean);
const casanTodas = (texto, l) => l.every(w => casa(texto, w));
const minus = t => String(t).charAt(0).toLowerCase() + String(t).slice(1);
const enlaceSeguro = u => /^https:\/\//i.test(u || '') ? u : '';
const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
function fechaLarga(iso) {
  const m = /^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?/.exec(iso || ''); if (!m) return iso || '';
  return (m[3] && m[3] !== '00' ? Number(m[3]) + ' de ' : '') + (m[2] && m[2] !== '00' ? MESES[m[2] - 1] + ' de ' : '') + m[1];
}
const limitar = (v, a, b) => Math.min(b, Math.max(a, v));
const quieto = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

/* Los botones dibujados en SVG responden también a Intro y a la barra espaciadora. */
document.addEventListener('keydown', e => {
  if (e.defaultPrevented || (e.key !== 'Enter' && e.key !== ' ')) return; const b = e.target.closest && e.target.closest('svg [role="button"]');
  if (b) { e.preventDefault(); b.dispatchEvent(new MouseEvent('click', {bubbles: true})); }
});

/* Al redibujar un gráfico se perdería el foco del teclado: vuelve al mismo elemento. */
document.addEventListener('keydown', e => {
  const b = e.target.closest && e.target.closest('svg [aria-label][tabindex]'); if (!b) return;
  const rotulo = x => x.getAttribute('aria-label') || '', base = t => t.replace(/, [^,]*$/, ''), l = rotulo(b);
  setTimeout(() => {
    if (document.activeElement && document.activeElement !== document.body) return;
    const c = $$('.vista:not([hidden]) svg [aria-label][tabindex]'), n = c.find(x => rotulo(x) === l) || c.find(x => base(rotulo(x)) === base(l));
    if (n) n.focus({preventScroll: true});
  }, 60);
}, true);

/* ---------- descripción emergente: atributo data-t, primera línea en negrita ---------- */
const tip = $('#tip');
function verTip(texto, x, y) {
  const l = String(texto).split('\n'); vaciar(tip);
  tip.appendChild(h('b', {text: l[0]})); if (l.length > 1) tip.appendChild(document.createTextNode(l.slice(1).join('\n')));
  tip.hidden = false;
  const w = tip.offsetWidth, a = tip.offsetHeight;
  tip.style.left = limitar(x - w / 2, 8, innerWidth - w - 8) + 'px';
  tip.style.top = (y - a - 14 < 6 ? y + 20 : y - a - 14) + 'px';
}
const ocultarTip = () => { tip.hidden = true; };
document.addEventListener('pointerover', e => { const o = e.target.closest && e.target.closest('[data-t]'); if (o) verTip(o.dataset.t, e.clientX, e.clientY); else ocultarTip(); });
document.addEventListener('pointermove', e => { const o = e.target.closest && e.target.closest('[data-t]'); if (o && e.pointerType === 'mouse') verTip(o.dataset.t, e.clientX, e.clientY); });
document.addEventListener('focusin', e => { const o = e.target.closest && e.target.closest('[data-t]'); if (o && o.matches(':focus-visible')) { const r = o.getBoundingClientRect(); verTip(o.dataset.t, r.left + r.width / 2, r.top); } });
document.addEventListener('focusout', ocultarTip);
addEventListener('scroll', ocultarTip, {passive: true});

let relojAviso;
function avisar(texto) {
  const a = $('#aviso'); a.textContent = texto; a.hidden = false; clearTimeout(relojAviso);
  relojAviso = setTimeout(() => { a.hidden = true; }, 4200);
}

/* ---------- controles ---------- */
let cuentaId = 0;
function desplegable({id, rotulo, opciones, valor, alCambiar}) {
  const sel = h('select', {id: id || 'sel-' + (++cuentaId)});
  opciones.forEach(o => {
    if (Array.isArray(o[1])) sel.appendChild(h('optgroup', {label: o[0]}, o[1].map(p => h('option', {value: p[0], text: p[1]}))));
    else sel.appendChild(h('option', {value: o[0], text: o[1]}));
  });
  sel.value = valor; sel.addEventListener('change', () => alCambiar(sel.value));
  const caja = h('div', {class: 'campo'}, h('label', {for: sel.id, text: rotulo}), sel); caja.sel = sel; return caja;
}
function segmentos({rotulo, opciones, valor, alCambiar, grupo}) {
  const caja = h('div', {class: 'sel', role: 'group', 'aria-label': rotulo});
  const pintar = v => $$('button', caja).forEach(b => b.setAttribute('aria-pressed', b.dataset.v === String(v)));
  opciones.forEach(o => caja.appendChild(h('button', {type: 'button', 'data-v': o[0], text: o[1], onclick: () => { pintar(o[0]); alCambiar(String(o[0])); }})));
  pintar(valor); caja.fijar = pintar;
  if (!grupo) return caja;
  const c = h('div', {class: 'campo'}, h('span', {text: rotulo}), caja); c.fijar = pintar; return c;
}
function deslizador({id, rotulo, min, max, paso, valor, formato, alCambiar, nota}) {
  const r = h('input', {type: 'range', id: id || 'des-' + (++cuentaId), min, max, step: paso}), o = h('output', {for: r.id});
  const pinta = () => { o.textContent = formato(Number(r.value)); r.style.setProperty('--p', (r.value - min) / (max - min) * 100 + '%'); r.setAttribute('aria-valuetext', o.textContent); };
  r.value = valor; pinta(); r.addEventListener('input', () => { pinta(); alCambiar(Number(r.value)); });
  const c = h('div', {class: 'campo desl'}, h('label', {for: r.id}, h('span', {text: rotulo}), o), r, nota ? h('small', {class: 'nota', text: nota}) : null);
  c.fijar = v => { r.value = v; pinta(); }; c.entrada = r; return c;
}

/* ---------- copiar y descargar ---------- */
function copiar(texto, boton, hecho) {
  const vuelve = boton ? boton.textContent : '';
  const di = t => { if (!boton) return avisar(t); boton.textContent = t; setTimeout(() => { boton.textContent = vuelve; }, 1800); };
  try { navigator.clipboard.writeText(texto).then(() => di(hecho || 'Copiado'), () => di('No se pudo copiar')); } catch (e) { di('No se pudo copiar'); }
}
let descargas = null;
async function prepararDescargas() {
  try { descargas = window.claude && window.claude.use ? await window.claude.use('downloads') : null; } catch (e) { descargas = null; }
  if (descargas || !window.claude) document.documentElement.classList.add('puede-descargar');
}
async function descargar(nombre, texto, tipo) {
  if (descargas) {
    try { await descargas.save({filename: nombre, data: texto}); avisar('Descarga preparada: ' + nombre); }
    catch (e) { avisar('La descarga no se ha completado. Puedes usar el botón de copiar.'); }
    return;
  }
  if (!window.claude) { // sitio público: descarga normal del navegador
    const u = URL.createObjectURL(new Blob([texto], {type: tipo || 'text/plain;charset=utf-8'})), a = h('a', {href: u, download: nombre});
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 4000); return;
  }
  avisar('Esta vista no permite descargar. Usa el botón de copiar.');
}
const celdaCsv = v => '"' + String(v == null ? '' : v).replace(/"/g, '""') + '"';
const aCsv = (cab, filas) => [cab].concat(filas).map(f => f.map(celdaCsv).join(',')).join('\n');

/* Caja con desplazamiento lateral. En el móvil la tabla no cabe: con el teclado también hay que poder recorrerla. */
const deslizable = (rotulo, tabla, estilo) => h('div', {class: 'scroll', tabindex: '0', role: 'region', 'aria-label': rotulo, style: estilo || null}, tabla);
/* Pie común de los gráficos: fuente, lectura, tabla de datos y salidas. */
function tablaDatos(cab, filas, numericas) {
  return deslizable('Datos del gráfico', h('table', null, h('thead', null, h('tr', null, cab.map((c, i) => h('th', {text: c, class: numericas && i >= numericas ? 'n' : null})))),
    h('tbody', null, filas.map(f => h('tr', null, f.map((c, i) => h('td', {text: c == null ? '' : typeof c === 'number' ? num(c, 1) : c, class: numericas && i >= numericas ? 'n' : null})))))));
}
function pieDato({fuente, notas, datos, nombre, enlace, numericas = 1}) {
  const d = h('details', null, h('summary', {text: 'Ver los datos en una tabla'}));
  d.addEventListener('toggle', () => { if (d.open) { const x = datos(); $$('.scroll', d).forEach(t => t.remove()); d.appendChild(tablaDatos(x.cab, x.filas, numericas)); } });
  const acc = h('div', {class: 'pie-dato__acc'},
    enlace ? h('button', {class: 'boton boton--llano', type: 'button', text: 'Guardar este ajuste en el enlace', onclick: () => guardarEnlace(enlace())}) : null,
    datos ? h('button', {class: 'boton boton--llano', type: 'button', text: 'Copiar los datos', onclick: e => { const x = datos(); copiar(aCsv(x.cab, x.filas), e.currentTarget, 'Copiados en CSV'); }}) : null,
    datos ? h('button', {class: 'boton boton--llano solo-descarga', type: 'button', text: 'Descargar CSV', onclick: () => { const x = datos(); descargar((nombre || 'datos-ase') + '.csv', '\ufeff' + aCsv(x.cab, x.filas), 'text/csv;charset=utf-8'); }}) : null);
  return h('div', {class: 'pie-dato'}, h('div', null, fuente, (notas || []).map(n => h('p', {style: 'margin-top:6px'}, n))), acc, datos ? d : null);
}
const fuenteP = (texto, url, rotulo) => h('p', null, h('b', {text: 'Fuente. '}), texto, url ? [' ', h('a', {href: url, rel: 'noopener', text: rotulo || 'Abrir la fuente'})] : null);

/* ---------- panel lateral ---------- */
const panel = $('#panel');
let vuelta = null;
function abrirPanel(titulo, contenido) {
  vuelta = document.activeElement; vaciar(panel);
  panel.appendChild(h('div', {class: 'panel__cab'}, h('button', {class: 'cerrar', type: 'button', 'aria-label': 'Cerrar', text: '×', onclick: () => panel.close()})));
  panel.appendChild(h('div', {class: 'panel__c'}, titulo ? h('h2', {id: 'panel-t', text: titulo}) : null, contenido));
  if (!panel.open) panel.showModal(); panel.scrollTop = 0; ocultarTip();
}
panel.addEventListener('click', e => { if (e.target === panel) panel.close(); });
panel.addEventListener('close', () => { if (vuelta && vuelta.isConnected) vuelta.focus({preventScroll: true}); });

/* ---------- rutas: nombres con letras, cifras y guiones ----------
   En la copia privada, que es una sola página, todas van con almohadilla: #europa. En www.ase.es, las secciones que tienen página propia, los
   días y las reseñas usan su dirección: /europa/, /dia/2026-12-26/. La almohadilla sigue valiendo, sola o detrás de una dirección. */
const INSTR = [
  {id: 'cien-personas', q: '¿Cuántas de cada cien personas usan ya la IA?', corto: 'Cien personas', c: 'almagra'},
  {id: 'meta', q: '¿Llegaremos a la meta de 2030?', corto: 'La meta', c: 'anil'},
  {id: 'opinion', q: '¿En qué te pareces a los demás cuando opinas sobre la IA?', corto: 'Tu opinión', c: 'albero'},
  {id: 'cifras', q: '¿Por qué dos cifras ciertas se contradicen?', corto: 'Cifras en conflicto', c: 'noche'},
  {id: 'europa', q: '¿Quién va delante en Europa?', corto: 'Europa', c: 'anil'},
  {id: 'espana', q: '¿Dónde y para qué la usan las empresas en España?', corto: 'España', c: 'almagra'},
  {id: 'reglamento', q: '¿Qué obliga ya el Reglamento de IA?', corto: 'Reglamento de IA', c: 'noche'}];
const RUTAS = INSTR.map(i => i.id).concat(['lecturas', 'encuestas', 'series', 'colecciones', 'revistas', 'mapa', 'metodo', 'facil', 'redaccion', 'dia', 'hemeroteca', 'suscripcion', 'archivo', 'resena', 'banco']);
ASE.registrar = (id, def) => { ASE.vistas[id] = def; };
const PAGINAS = window.ASE_PAGINAS || {}, CASA = ASE.sitioPublico ? new URL('.', document.baseURI) : null;
const esRuta = x => x === 'inicio' || x === 'instrumentos' || RUTAS.some(r => x === r || x.startsWith(r + '-'));
/* Lo que se pone en un enlace a una vista. */
const enlace = x => !CASA || !esRuta(x) ? '#' + x : x === 'inicio' ? './' : Object.hasOwn(PAGINAS, x) ? PAGINAS[x] + '/' : /^(?:dia-\d{4}-\d\d-\d\d|resena-\w+)$/.test(x) ? x.replace('-', '/') + '/' : '#' + x;
/* La vista que pide una dirección, o nada si lleva fuera de la aplicación. Con `sola`, sin mirar la almohadilla. */
function rutaDe(u, sola) {
  const x = u.hash.slice(1); if (!CASA) return x || 'inicio';
  if (u.origin !== CASA.origin || !u.pathname.startsWith(CASA.pathname)) return null;
  const c = u.pathname.slice(CASA.pathname.length).replace(/index\.html$/, '').replace(/\/$/, ''), pag = !c ? 'inicio' : Object.keys(PAGINAS).find(k => PAGINAS[k] === c) || (/^(?:dia|resena)\/[\w-]+$/.test(c) ? c.replace('/', '-') : null);
  return pag && !sola && x ? x : pag;
}
const destino = a => rutaDe(new URL(a.href, document.baseURI));
function leerRuta(sola) {
  const x = rutaDe(location, sola);
  if (!x || x === 'inicio') return {id: 'inicio', p: []};
  if (x === 'instrumentos') return {id: 'inicio', p: [], ancla: 's-instrumentos'};
  const id = RUTAS.find(r => x === r || x.startsWith(r + '-'));
  return id ? {id, p: x === id ? [] : x.slice(id.length + 1).split('-')} : null;
}
function ir(ruta) {
  if (!CASA) { if (location.hash === '#' + ruta) entrar(); else location.hash = ruta; return; }
  const u = new URL(enlace(ruta), CASA); if (u.href !== location.href) history.pushState(null, '', u); entrar();
}
/* Los enlaces de la web pública son direcciones de verdad. Con la aplicación ya abierta no hace falta cargar otra página: se cambia de vista, y lo que esté sonando sigue. */
ASE.enlaces = () => { if (CASA) document.addEventListener('click', e => {
  const a = e.target.closest && e.target.closest('a[href]'); if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || a.target || a.hasAttribute('download')) return;
  const u = new URL(a.href), r = rutaDe(u), x = u.hash.slice(1); if (!r) return;
  if (x && !esRuta(x)) { const d = document.getElementById(x); if (d) { e.preventDefault(); d.scrollIntoView(); if (!d.hasAttribute('tabindex')) d.tabIndex = -1; d.focus({preventScroll: true}); } return; }
  e.preventDefault(); ir(r);
}); };
function guardarEnlace(ruta) {
  ASE.silencio = true; location.hash = ruta; setTimeout(() => { ASE.silencio = false; }, 60);
  if (window.claude) avisar('El enlace de esta página ya guarda el ajuste. Cópialo desde Compartir.');
  else copiar(location.href, null, 'Enlace copiado con este ajuste');
}
let primera = true, pintada = '', cuando = 0;
const LLEGADA = {titulo: document.title, camino: location.pathname, id: (leerRuta(true) || {}).id}, tituloPortada = ($('meta[property="og:site_name"]') || {}).content || document.title;
/* La pestaña lleva el nombre de la vista. Las que se pintan después de leer datos avisan cuando ya tienen su encabezado. Quien llega a la página
   propia de una sección ve el título con el que esa página sale en los buscadores. */
function ponerTitulo(id) {
  if (document.body.dataset.ruta !== id) return;
  if (id !== 'inicio' && id === LLEGADA.id && location.pathname === LLEGADA.camino) { document.title = LLEGADA.titulo; return; }
  const t = id !== 'inicio' && $('#v-' + id + ' h1'); if (t || id === 'inicio') document.title = t ? t.textContent.replace(/[.]$/, '') + (/[?!]$/.test(t.textContent) ? ' ASE' : '. ASE') : tituloPortada;
}
/* Al volver atrás, el navegador puede avisar dos veces del mismo cambio. */
const llegar = () => { if (location.href !== pintada || performance.now() - cuando > 300) entrar(); };
function entrar() {
  if (ASE.silencio) return;
  const r = leerRuta() || (primera && CASA ? leerRuta(true) : null); if (!r) return; pintada = location.href; cuando = performance.now();
  if (r.id === 'redaccion' && (ASE.sitioPublico || ASE.vista === 'publica')) { ir('inicio'); return; }
  const def = ASE.vistas[r.id];
  if (def && def.montar && !ASE.montadas[r.id]) {
    const v = h('section', {class: 'vista', id: 'v-' + r.id}); $('#vistas').appendChild(v); ASE.montadas[r.id] = v; Promise.resolve(def.montar(v, r.p)).then(() => ponerTitulo(r.id));
  } else if (def && def.entrar) def.entrar(r.p);
  $$('.vista').forEach(v => { v.hidden = v.id !== 'v-' + r.id; });
  document.body.dataset.ruta = r.id; ponerTitulo(r.id);
  const fijo = $('#fijo'); if (fijo) fijo.remove(); // el texto que se lee sin JavaScript deja su sitio a la vista
  $$('#nav a').forEach(a => { const d = destino(a); const act = d === r.id || (d === 'instrumentos' && INSTR.some(i => i.id === r.id)); if (act) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  $$('#apart a').forEach(a => { const d = destino(a); if (d === r.id || (r.id === 'archivo' && d === 'archivo-' + (r.p[0] || 'libros'))) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  $('#nav').classList.remove('abierto'); $('#b-menu').setAttribute('aria-expanded', 'false'); ocultarTip();
  if (panel.open) panel.close();
  if (r.ancla) $('#' + r.ancla).scrollIntoView({behavior: primera || quieto() ? 'auto' : 'smooth'});
  else if (!primera) { scrollTo(0, 0); const t = $('#v-' + r.id + ' h1'); if (t) { t.tabIndex = -1; t.focus({preventScroll: true}); t.style.outline = 'none'; } }
  const na = $('#v-' + r.id + ' .nav-inst [aria-current]'); if (na) na.parentNode.scrollLeft = na.offsetLeft - na.parentNode.offsetLeft - 60;
  primera = false; if (ASE.alEntrar) ASE.alEntrar(r.id);
}
/* Cabecera de instrumento: banda de color, pregunta y barra para saltar de uno a otro. */
function testa({id, titulo, texto, color}) {
  const c = h('header', {class: 'testa' + (color && color !== 'anil' ? ' testa--' + color : '')}, h('div', {class: 'cont testa__c'}, h('h1', {text: titulo}), h('p', null, texto)));
  if (!INSTR.some(i => i.id === id)) return c;
  return [h('nav', {class: 'nav-inst', 'aria-label': 'Instrumentos'}, h('div', {class: 'cont nav-inst__c'}, INSTR.map(i => h('a', {href: '#' + i.id, 'aria-current': i.id === id ? 'page' : null, text: i.corto})))), c];
}
function siguiente(id) {
  const k = INSTR.findIndex(i => i.id === id), n = INSTR[(k + 1) % INSTR.length];
  return h('p', {class: 'sigue'}, h('span', {class: 'nota', text: 'Siguiente instrumento'}), h('a', {href: '#' + n.id, text: n.q}));
}
/* Ancho real de un rótulo con la letra de la página, para que las etiquetas no se queden cortas. */
const medidor = document.createElement('canvas').getContext('2d');
function anchoTexto(t, tam, peso) { medidor.font = `${peso} ${tam}px ${getComputedStyle(document.body).fontFamily}`; return medidor.measureText(traducir(t)).width; }
/* Al arrastrar con el dedo, el gesto se ata a la caja, que no se borra al redibujar. Sin esto, en iPhone el arrastre se corta. */
function capturar(caja, e) { try { caja.setPointerCapture(e.pointerId); } catch (x) { /* el puntero ya se ha soltado */ } }
/* Redibuja un gráfico cuando cambia el ancho de su caja. */
function alRedimensionar(caja, dibujar) {
  let w = 0, espera;
  const ro = new ResizeObserver(() => { const n = caja.clientWidth; if (!n || Math.abs(n - w) < 2) return; w = n; clearTimeout(espera); espera = setTimeout(() => dibujar(n), w ? 30 : 0); });
  ro.observe(caja);
}
