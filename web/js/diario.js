'use strict';
/* El diario de ASE: edición de cada día, hemeroteca, apartados del archivo, reseñas y banco de cifras.
   Todo se lee de la carpeta datos/diario, que se rehace sola cada día. */
const APARTADOS = [
  {id: 'libros', n: 'Libros', uno: 'Libro', art: 'un libro', clase: 'libro', lim: 'Entran los libros de editoriales académicas y generales con la IA en el título o el subtítulo y una dimensión social reconocible. Muchas editoriales no publican resumen: esos libros llevan un aviso. Los que no están en inglés vienen sobre todo de los catálogos de Alemania, Italia, Suiza, España y Brasil. No recoge la autoedición.'},
  {id: 'articulos', n: 'Artículos', uno: 'Artículo', art: 'un artículo', clase: 'artículo', lim: 'Entran artículos de revistas de la lista del observatorio, del directorio DOAJ o de la lista central del CWTS, con la IA como tema central de su resumen. Hay un máximo diario por ámbito y por revista, para que ninguno tape al resto. Los que no caben un día vuelven a competir en los siguientes.'},
  {id: 'preprints', n: 'Preprints', uno: 'Preprint', art: 'un preprint', clase: 'preprint', lim: 'Preprints y documentos de trabajo: todavía no han pasado revisión por pares y pueden cambiar o retirarse. No conviene citarlos como resultado firme.'},
  {id: 'informes', n: 'Informes', uno: 'Informe', art: 'un informe', clase: 'informe', lim: 'Estudios de organismos públicos, centros independientes, sindicatos, consultoras y laboratorios. El tipo de emisor importa: en los de tipo C hay que separar el dato de su presentación.'},
  {id: 'encuestas', n: 'Encuestas', uno: 'Encuesta', art: 'una encuesta', clase: 'encuesta', lim: 'Encuestas publicadas y ficheros de datos depositados en repositorios. Antes de comparar dos, mira a quién preguntan, cuándo y con qué palabras.'},
  {id: 'datos', n: 'Datos', uno: 'Dato', art: 'un dato', clase: 'dato', lim: 'Avisa cuando se actualiza una estadística o un registro. La cifra completa está siempre en la página del productor, y lo que mide cada fuente, en Series.'},
  {id: 'normas', n: 'Normas', uno: 'Norma', art: 'una norma', clase: 'informe', lim: 'Boletín Oficial del Estado, actos de la Unión Europea y orientaciones de las autoridades de protección de datos. No recoge los boletines autonómicos ni sustituye al texto oficial.'}];
const APART = Object.fromEntries(APARTADOS.map(a => [a.id, a]));
const LENGUAS_N = {es: 'Español', en: 'Inglés', pt: 'Portugués', fr: 'Francés', de: 'Alemán', it: 'Italiano', ca: 'Catalán', gl: 'Gallego', eu: 'Euskera'};
const DIAS_N = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'];
const fechaDe = iso => { const [a, m, d] = iso.split('-').map(Number); return new Date(a, m - 1, d); };
const diaLargo = (iso, corto) => { const f = fechaDe(iso); return DIAS_N[f.getDay()] + (corto ? ' ' : ', ') + f.getDate() + ' de ' + MESES[f.getMonth()] + (corto ? '' : ' de ' + f.getFullYear()); };
const mayus = t => t.charAt(0).toUpperCase() + t.slice(1);
const ACENTOS = ['albero', 'almagra', 'anil', 'noche'];

(() => {
  const D = ASE.diario = {indice: null, dias: {}, partes: {}};
  D.traer = async ruta => { const r = await fetch(DATOS + 'diario/' + ruta + (D.version ? '?v=' + D.version : '')); if (!r.ok) throw new Error(ruta + ' ' + r.status); return traducir.hecho(await r.json()); };
  D.iniciar = async () => { D.version = String(Date.now()).slice(0, 8); D.indice = await D.traer('indice.json'); D.version = encodeURIComponent(D.indice.version || ''); D.recordar(); [D.boletines, ASE.podcast.hay] = await Promise.all(['boletines', 'episodios'].map(f => fetch(DATOS + f + '.json?v=' + D.version).then(r => r.ok ? r.json() : {}).catch(() => ({})))); return D.indice; };
  /* El boletín en PDF de un día, si ya está hecho. La copia privada enlaza el de la web pública. */
  D.boletin = d => { const x = (D.boletines[d] || {})[IDIOMA]; return x && {url: (ASE.sitioPublico ? RAIZ : 'https://www.ase.es/') + 'boletin/ASE_' + d + (IDIOMA === 'es' ? '' : '_' + IDIOMA) + '.pdf', ...x}; };
  D.dia = async d => D.dias[d] || (D.dias[d] = await D.traer('dias/' + d + '.json'));
  D.parte = async (a, mes) => D.partes[a + mes] || (D.partes[a + mes] = (await D.traer(`apartados/${a}-${mes}.json`)).map(alCorpus));

  /* ---------- una pieza del archivo con el formato común de la web ---------- */
  function obraDe(p) {
    const ap = p.autores || [], ed = p.editores || [], inst = !ap.length && !ed.length, libro = p.apartado === 'libros';
    const nom = l => l.map(a => [a[1], a[0]].filter(Boolean).join(' '));
    return {tipo: {libros: 'libro', articulos: 'artículo', preprints: 'preprint'}[p.apartado] || 'informe', titulo: p.titulo, ap: inst && !libro ? [[p.fuente]] : ap, ap_ed: ed, autores: inst && !libro ? [p.fuente] : nom(ap), editores: nom(ed), n_autores: p.n_autores, anio: (p.fecha || '').slice(0, 4), fuente: p.fuente,
      volumen: p.vol, numero: p.num, paginas: p.pag, editorial: libro || (!inst && !/art|pre/.test(p.apartado)) ? p.fuente : '', doi: p.doi, enlace: p.url, idioma: p.idioma, isbn: p.isbn ? [p.isbn] : [], acceso: p.abierto ? 'gold' : ''};
  }
  function porQue(p) {
    const [t, r] = p.ia || [0, 0], v = [];
    if (t || r) v.push('La inteligencia artificial aparece ' + (t ? 'en el título' + (r ? ' y ' + (r === 1 ? 'una vez' : r + ' veces') + ' en el resumen' : '') : (r === 1 ? 'una vez' : r + ' veces') + ' en el resumen') + '.');
    if (p.serie) return 'Esta fuente está en la lista de series que se miran cada día, y ha cambiado. El titular sale de una plantilla y de lo leído en la fuente.';
    const col = p.coleccion && ASE.datos.colecciones.colecciones.find(x => x.id === p.coleccion); if (col) v.push(`Es un volumen nuevo de ${col.nombre}, una de las colecciones que se miran cada día.`);
    if (p.catalogo) v.push(`Se ha encontrado en el catálogo ${{'SBN': 'de las bibliotecas italianas, SBN', 'Biblioteca Nacional de Alemania': 'de la Biblioteca Nacional de Alemania', 'swisscovery': 'de las bibliotecas suizas, swisscovery', 'UNEbook': 'de las editoriales universitarias españolas, UNEbook', 'SciELO Livros': 'de SciELO Livros'}[p.catalogo] || p.catalogo}.`);
    if (p.lista) v.push('La revista está en la lista del observatorio.');
    if (p.solo_titulo) v.push('La editorial no publica un resumen abierto: solo se ha comprobado el título.');
    if (p.preguntas) v.push('El cuestionario incluye ' + plural(p.preguntas, 'pregunta', 'preguntas') + ' que menciona' + (p.preguntas === 1 ? '' : 'n') + ' la inteligencia artificial.');
    return v.join(' ');
  }
  function alCorpus(p) {
    const id = 'dia-' + p.id; if (ASE.porId[id]) return ASE.porId[id];
    const A = APART[p.apartado], o = obraDe(p), q = {id, origen: 'diario', clase: A.clase, apartado: p.apartado, titulo: p.titulo, firmaTxt: firmar(o), sub: /art|pre|lib/.test(p.apartado) || (p.autores || []).length ? p.fuente : '', fecha: p.fecha || '', anio: Number((p.fecha || '').slice(0, 4)) || null, ords: p.ambitos || [], esc: p.escala || '', escDet: p.detalle || '', em: p.emisor || '', est: p.estatuto || [],
      idioma: p.idioma, abierta: !!p.abierto, publica: true, activa: true, url: p.url, obra: o, dia: p.dia, crudo: p, motivo: porQue(p), resena: p.resena || null};
    q.t = anioDecimal(q.fecha) || (q.anio ? q.anio + .5 : null); if (q.t > ASE.ahora) q.t = ASE.ahora;
    traducir.propio(p.serie ? '' : q.titulo, q.firmaTxt, q.sub);
    q.busca = norm([q.titulo, q.firmaTxt, q.sub, p.resena && p.resena.titular].join(' ')); return ASE.porId[id] = q;
  }
  D.alCorpus = alCorpus;
  /* Lo guardado del archivo diario vuelve a la estantería aunque ese mes no esté cargado. */
  D.recordar = () => { try { Object.values(JSON.parse(localStorage.getItem('ase.estante.diario') || '{}')).forEach(alCorpus); } catch (e) { /* sin almacenamiento */ } };
  /* El cielo de la portada enciende también lo último que ha entrado. */
  D.alCielo = async () => { ASE.recientes = (await D.traer('cielo.json')).map(alCorpus); };

  /* ---------- trozos comunes ---------- */
  const sello = r => h('span', {class: 'sello' + (r && r.revisada ? ' sello--ok' : ''), 'data-t': r && r.revisada ? 'Validada por la dirección\n' + fechaLarga(r.revisada) : 'Sin revisar por la dirección\nLa pieza la elige una regla automática y la reseña se redacta con IA a partir de la fuente enlazada.', text: r && r.revisada ? 'Validada' : 'Sin revisar'});
  const que = (q, r) => h('p', {class: 'que'}, h('span', {text: APART[q.apartado].uno}), h('span', {text: (r && r.ambitos || q.ords).slice(0, 2).map(n => ORDEN(n).corto).join(' y ') || 'Sin ámbito'}), donde(q, r) ? h('span', {text: donde(q, r)}) : null, r ? sello(r) : null);
  const donde = (q, r) => { const e = r && r.escala || q.esc; return !e || e === 'noterritorial' ? '' : (r && r.detalle) || q.escDet || {mundial: 'Mundial', ue: 'Europa', espana: 'España', latam: 'América Latina', eeuu: 'Estados Unidos', autonomica: 'Autonómica', otro: ''}[e] || ''; };
  const deQuien = q => [h('b', {text: cortar(q.firmaTxt || q.sub, 90)}), q.sub && q.sub !== q.firmaTxt ? '. ' + q.sub : '', q.fecha ? '. ' + mayus(fechaLarga(q.fecha)) : '', q.idioma && q.idioma !== 'es' ? '. En ' + LENGUAS_N[q.idioma].toLowerCase() : '', q.abierta ? '. Acceso abierto' : '', '.', q.crudo && q.crudo.publicada ? [' Ya publicado en ', h('a', {href: 'https://doi.org/' + q.crudo.publicada.doi, rel: 'noopener', text: q.crudo.publicada.en}), '.'] : ''];
  const acciones = (q, propia) => h('div', {class: 'hacer'}, h('a', {class: 'boton boton--llano', href: q.url, rel: 'noopener', text: q.crudo && q.crudo.catalogo && !q.crudo.doi ? 'Ver en el catálogo' : 'Leer la fuente'}), h('button', {class: 'boton boton--llano', type: 'button', text: 'Citar y ver la ficha', onclick: () => abrirPieza(q)}), q.crudo && q.crudo.serie ? h('a', {class: 'boton boton--llano', href: '#series-' + q.crudo.serie, text: 'Ver la serie'}) : null, q.crudo && q.crudo.coleccion ? h('a', {class: 'boton boton--llano', href: '#colecciones-' + q.crudo.coleccion, text: 'Ver la colección'}) : null, botonLlano(q), propia ? h('a', {class: 'boton boton--llano', href: '#resena-' + q.crudo.id, text: 'Página de la reseña'}) : null);
  function botonLlano(q) { const b = botonEstante(q); b.className = 'boton boton--llano'; return b; }
  const portada2 = q => foto(q.crudo.id, q.titulo) || caratula({clase: q.clase === 'dato' ? 'informe' : q.clase, rotulo: APART[q.apartado].uno, titulo: q.titulo, firma: firmar(q.obra, 2), anio: q.anio, ordenes: q.ords, pie: /lib|art|pre/.test(q.apartado) ? q.crudo.fuente : ''});
  const grafico = (r, tema, op) => r.cifra ? infografia(r.cifra, {tema, ...op}) : null;

  /* El hemiciclo del día: cada sector crece con las piezas que han entrado en su ámbito. */
  function hemiDia(cuenta) {
    const m = Math.max(...cuenta, 1), cx = 280, cy = 292, r0 = 70, R = 186, k = [];
    DOCE.forEach(i => {
      const o = ORDEN(i + 1), v = cuenta[i], r = v ? r0 + 16 + (R - r0 - 16) * Math.sqrt(v / m) : r0 + 2, g = anguloMed(i), dentro = r + 24 > R, [x, y] = polar(cx, cy, dentro ? r - 15 : r + 13, g), [nx, ny] = polar(cx, cy, R + 9, g), izq = g > 90;
      k.push(s('path', {d: sectorD(i, cx, cy, R, r0), fill: 'var(--cal2)'}), s('path', {d: sectorD(i, cx, cy, r, r0), fill: v ? 'var(--es)' : 'var(--gris)', 'data-t': o.largo + '\n' + plural(v, 'pieza', 'piezas') + ' en este ámbito'}),
        v ? s('text', {x, y: y + 5, 'text-anchor': 'middle', fill: dentro ? '#fff' : 'var(--tinta)', style: 'font-size:15px;font-weight:750;pointer-events:none'}, v) : null,
        s('text', {transform: `translate(${nx.toFixed(1)} ${ny.toFixed(1)}) rotate(${(izq ? 180 - g : -g).toFixed(1)})`, 'text-anchor': izq ? 'end' : 'start', dy: '.34em', fill: 'var(--tinta2)', style: 'font-size:14px;font-weight:550'}, o.corto.replace('Opinión pública', 'Opinión')));
    });
    return s('svg', {viewBox: '0 0 560 300', role: 'img', 'aria-label': 'Piezas de hoy por ámbito: ' + DOCE.map(i => ORDEN(i + 1).corto + ' ' + cuenta[i]).join(', ')}, k);
  }

  /* ---------- la edición de un día ---------- */
  function sinEdicion(piezas) { // si ese día no hay reseñas, abre la pieza con más puntuación de cada apartado
    const v = [...piezas].sort((a, b) => b.crudo.puntos - a.crudo.puntos), l = [], ap = new Set();
    v.forEach(q => { if (!ap.has(q.apartado)) { ap.add(q.apartado); l.push(q); } }); return l.concat(v.filter(q => !l.includes(q))).slice(0, 9);
  }
  /* La hora de la última lectura, tal como la anota la recogida: hora de Madrid. */
  const hoyMadrid = () => new Date().toLocaleDateString('sv-SE', {timeZone: 'Europe/Madrid'}), cuandoFue = t => (t.slice(0, 10) === hoyMadrid() ? 'hoy' : 'el ' + diaLargo(t.slice(0, 10), true)) + ' a las ' + t.slice(11, 16);
  /* Qué se dice de un día que ya tiene piezas y todavía no tiene titulares. Pasado el mediodía ya no llegan: la edición de ese día ha fallado. */
  D.queEspera = (dia, ahora = new Date()) => { const [f, h1] = ahora.toLocaleString('sv-SE', {timeZone: 'Europe/Madrid'}).split(' '); return dia < f || Number(h1.slice(0, 2)) >= 12 ? 'Su edición no ha salido: aquí sigue la última. ' : 'Los titulares llegan por la mañana. '; };
  const selladas = ed => ed.piezas.filter(r => r.revisada).length;
  function vecinos(d) { const l = D.indice.dias.map(x => x.d), i = l.indexOf(d); return [l[i + 1], i > 0 ? l[i - 1] : null]; }
  const ICONO_PDF = () => s('svg', {viewBox: '0 0 20 20', 'aria-hidden': 'true'}, s('path', {d: 'M10 2.5v10M5.5 8.5 10 13l4.5-4.5M3 17.5h14', fill: 'none', stroke: 'currentColor', 'stroke-width': 2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round'}));
  function pdfDia(d) { const b = D.boletin(d); return b ? h('a', {class: 'boton boton--pdf', href: b.url, 'data-t': plural(b.p, 'página', 'páginas') + '\n' + miles(b.kb) + ' KB, PDF'}, ICONO_PDF(), h('span', {text: 'Descargarlo en PDF'})) : null; }
  function cabecera(X, enPortada) {
    const [ant, sig] = vecinos(X.dia), n = X.piezas.length, u = (X.pases || []).slice(-1)[0], ed = X.edicion;
    const auto = ed ? ['Selección automática y reseñas redactadas con IA a partir de cada fuente, ', h('b', {text: selladas(ed) === ed.piezas.length ? 'revisadas por la dirección. ' : selladas(ed) ? 'sin revisar por la dirección salvo las que llevan su sello. ' : 'sin revisar por la dirección. '})] : ['Todavía no hay reseñas de este día. Se muestran las piezas con más puntuación. '];
    const I = D.indice, luego = enPortada && I.hoy !== X.dia ? I.dias[0] : null;
    const copia = enPortada && !ASE.sitioPublico ? h('p', {class: 'ed__hoy'}, h('b', {text: 'Copia privada. '}), `Se renueva sola cada mañana; la última vez, ${cuandoFue(I.version)}. En la web pública entran piezas nuevas varias veces al día. `, h('a', {href: 'https://www.ase.es/', rel: 'noopener', text: 'Abrir la web pública'})) : null;
    return h('div', {class: 'ed__cab'}, copia || (luego ? h('p', {class: 'ed__hoy'}, h('b', {text: mayus(diaLargo(luego.d, true)) + ': '}), `ya ${luego.total === 1 ? 'ha entrado una pieza' : 'han entrado ' + luego.total + ' piezas'}. ${D.queEspera(luego.d)}`, h('a', {href: '#dia-' + luego.d, text: 'Ver lo que hay'})) : null), h('div', null, h('div', {class: 'ed__f'}, h('h1', {text: mayus(diaLargo(X.dia))}), ASE.podcast.boton(X.dia, 'boton boton--oir', enPortada ? 'Escuchar el boletín del día' : 'Escuchar este boletín', true), pdfDia(X.dia)), h('p', {style: 'margin-top:10px'}, auto, X.retro ? 'Día cargado más tarde, a partir de las fechas de registro. ' : '', h('a', {href: '#metodo', text: 'Cómo se hace'}), '.'), enPortada && I.recogida ? h('p', {style: 'margin-top:4px', text: `Las fuentes se leen solas varias veces al día. La última lectura fue ${cuandoFue(I.recogida)}.`}) : null),
      h('div', {class: 'ed__dias'}, ant ? h('a', {href: '#dia-' + ant, text: 'Día anterior', rel: 'prev'}) : h('span', {text: 'Día anterior'}), sig ? h('a', {href: '#dia-' + sig, text: 'Día siguiente', rel: 'next'}) : enPortada ? null : h('span', {text: 'Día siguiente'})));
  }
  /* La portada de verdad, en pequeño junto al texto. En las breves solo la de libros e informes: la primera página de un artículo no se leería. */
  const mini = (q, cl, soloCubierta) => { const x = fotoDe(q.crudo.id); return x && (!soloCubierta || x.k === 'cubierta') ? h('a', {class: 'mini' + (cl ? ' ' + cl : ''), href: q.url, rel: 'noopener', 'data-t': queFoto(x) + ' del original\nLicencia ' + x.l}, foto(q.crudo.id, q.titulo)) : null; };
  function apertura(q, r) {
    const g = r && grafico(r, 'albero'), g2 = g && (r.cifras || [])[0] ? infografia(r.cifras[0], {tema: 'noche'}) : null;
    return h('article', {class: 'aper' + (r ? '' : ' aper--sin')}, h('div', null, que(q, r), h('h2', null, h('a', {href: r ? '#resena-' + q.crudo.id : q.url, text: r ? r.titular : q.titulo})), h('div', {class: 'cm'}, g ? mini(q) : null, h('p', {class: 'res__t', text: r ? r.resena : porQue(q.crudo)})), h('p', {class: 'deq'}, deQuien(q)), acciones(q, !!r)), g ? h('div', {class: 'aper__g'}, g, g2) : h('div', {style: 'max-width:300px;justify-self:center;width:100%'}, portada2(q), creditoFoto(q.crudo.id)));
  }
  /* Las piezas con infografía van a lo ancho, alternando el lado. El resto va de dos en dos, y si una queda sola ocupa el ancho con el texto junto al titular. */
  function colocar(pr) {
    const con = pr.filter(x => x[1] && x[1].cifra).map((x, i) => [[x, i % 2 ? 'ancha izq' : 'ancha', i]]), sin = pr.filter(x => !(x[1] && x[1].cifra)), filas = [], l = [];
    for (let i = 0; i < sin.length; i += 2) filas.push(sin[i + 1] ? [[sin[i], 'media', i], [sin[i + 1], 'media', i]] : [[sin[i], 'sola', i]]);
    while (con.length || filas.length) { if (con.length) l.push(...con.shift()); if (filas.length) l.push(...filas.shift()); }
    return l;
  }
  function principal([[q, r], modo, i]) {
    const g = r && grafico(r, ['claro', 'anil', 'almagra'][i % 3]), libro = !g && (q.apartado === 'libros' || !!fotoDe(q.crudo.id)), cl = {'ancha': ' nota1--ancha', 'ancha izq': ' nota1--ancha nota1--izq', 'sola': ' nota1--ancha nota1--sola', 'media': ''}[modo] + (libro && modo === 'media' ? ' nota1--libro' : '');
    const tit = [que(q, r), h('h3', null, h('a', {href: r ? '#resena-' + q.crudo.id : q.url, text: r ? r.titular : q.titulo}))], txt = [h('div', {class: 'cm'}, g || modo === 'sola' ? mini(q) : null, r ? h('p', {class: 'res__t', text: r.resena}) : null), h('p', {class: 'deq'}, deQuien(q)), acciones(q, !!r)];
    if (modo === 'sola') return h('article', {class: 'nota1' + cl}, h('div', {class: 'nota1__t'}, tit), h('div', {class: 'nota1__t nota1__x'}, txt));
    return h('article', {class: 'nota1' + cl}, h('div', {class: 'nota1__t'}, tit, txt), g || libro ? h('div', {class: 'nota1__x'}, g || [portada2(q), creditoFoto(q.crudo.id)]) : null);
  }
  const breve = (q, r) => h('li', null, que(q, r), h('h3', null, h('a', {href: r ? '#resena-' + q.crudo.id : q.url, text: r ? r.titular : q.titulo})), h('div', {class: 'cm'}, mini(q, 'mini--br', true), r ? h('p', {class: 'res__t', text: r.resena}) : null), h('p', {class: 'deq'}, deQuien(q)));
  function reparto(X) {
    const Q = X.piezas.map(p => alCorpus({...p, dia: X.dia})), por = Object.fromEntries(Q.map(q => [q.crudo.id, q])); let l;
    if (X.edicion) l = X.edicion.piezas.map(r => [por[r.id] || (r.pieza && alCorpus({...r.pieza, dia: r.pieza.dia || X.dia})), r]).filter(x => x[0]);
    else l = sinEdicion(Q).map(q => [q, null]);
    const de = x => X.edicion ? l.filter(y => y[1].lugar === x) : x === 'apertura' ? l.slice(0, 1) : x === 'principal' ? l.slice(1, 4) : l.slice(4);
    return {Q, ap: de('apertura')[0] || l[0], pr: de('principal'), br: de('breve')};
  }
  const banda = (cl, ...x) => h('div', {class: 'banda' + (cl ? ' banda--' + cl : '')}, h('div', {class: 'cont'}, x));
  function entradas(X, Q) {
    const c = DOCE.map(i => Q.filter(q => q.ords.includes(i + 1)).length), n = a => Q.filter(q => q.apartado === a.id), u = (X.pases || []).slice(-1)[0] || {}, lg = {}; Q.forEach(q => { lg[q.idioma] = (lg[q.idioma] || 0) + 1; });
    const len = Object.entries(lg).sort((a, b) => b[1] - a[1]).map(([k, v]) => v + ' en ' + (LENGUAS_N[k] || 'otra lengua').toLowerCase());
    return banda('', h('div', {class: 'sec__t'}, h('h2', {text: 'Han entrado ' + plural(Q.length, 'pieza', 'piezas')}), h('p', {text: len.length > 1 ? len.slice(0, -1).join(', ') + ' y ' + len[len.length - 1] + '. Todas quedan guardadas en su apartado.' : 'Todas quedan guardadas en su apartado.'})),
      h('div', {class: 'ent'}, h('div', {class: 'ent__h'}, hemiDia(c), h('p', {class: 'nota', text: 'Piezas de este día en cada uno de los doce ámbitos. Una pieza puede contar en tres. La clasificación es automática.'})),
        h('ul', {class: 'ent__l'}, APARTADOS.map(a => [a, n(a)]).filter(x => x[1].length).map(([a, l]) => h('li', null, h('a', {href: `#dia-${X.dia}-${a.id}`}, h('b', {text: l.length}), h('span', {text: l.length === 1 ? a.uno : a.n}), h('small', {text: l.slice(0, 3).map(q => q.titulo.replace(/[.?!]$/, '')).join('. ')}))))))
      , u.sin_respuesta && u.sin_respuesta.length && !X.retro ? h('p', {class: 'nota', style: 'margin-top:20px', text: 'En la última lectura no respondieron: ' + u.sin_respuesta.join(', ') + '. Se vuelve a intentar en la próxima.'}) : null);
  }
  const oficial = X => X.dato ? h('div', {class: 'banda banda--cal'}, h('div', {class: 'cont'}, h('p', {class: 'que', style: 'margin-bottom:14px'}, h('span', {text: 'El dato oficial del día'}), h('span', {text: 'Se elige y se dibuja solo a partir de las tablas de ' + X.dato.fuente.split(',')[0] + '. Ninguna cifra la escribe un modelo de lenguaje.'})), infografia(X.dato, {tema: ACENTOS[(fechaDe(X.dia).getDate() + 2) % 4], ancha: true, titulo: 'h2'}))) : null;
  function anteriores(d, n = 8) {
    const prev = D.indice.dias.filter(x => x.d < d), con = prev.filter(x => x.t), l = (con.length >= 4 ? con : prev).slice(0, n); if (!l.length) return null;
    return banda('', h('div', {class: 'sec__t'}, h('h2', {text: 'Días anteriores'}), h('p', null, h('a', {href: '#hemeroteca', text: 'Ver toda la hemeroteca'}))), h('div', {class: 'dant'}, l.map(x => h('a', {href: '#dia-' + x.d}, h('span', {text: mayus(diaLargo(x.d, true))}), h('b', {text: x.t || 'Sin titulares propios'}), h('span', {text: plural(x.total, 'pieza', 'piezas') + (x.r ? ', ' + plural(x.r, 'reseña', 'reseñas') : '')})))));
  }
  /* Listado completo de un día, por apartados. */
  function completo(X, Q) {
    return banda('', h('h2', {text: 'Todo lo que entró este día'}), APARTADOS.map(a => { const l = Q.filter(q => q.apartado === a.id); return l.length ? h('section', {id: 'd-' + a.id, style: 'margin-top:36px;scroll-margin-top:80px'}, h('h3', {text: a.n}), a.id === 'libros' ? estanteria(l) : l.map(q => fila(q))) : null; }));
  }
  const fila = q => { const r = q.resena; return h('article', {class: 'pz'}, h('div', null, r ? que(q, r) : null, h('h4', null, h('a', {href: r ? '#resena-' + q.crudo.id : q.url, rel: r ? null : 'noopener', text: r ? r.titular : q.titulo})), r ? h('p', {class: 'pz__o', text: q.titulo}) : null, h('p', {class: 'deq'}, deQuien(q)), acciones(q)), hemiMini(q.ords, true)); };
  const estanteria = l => h('div', {class: 'libros'}, l.map(q => lomo(q, portada2(q), q.titulo, q.firmaTxt, h('span', {text: [q.crudo.fuente, LENGUAS_N[q.idioma]].filter(Boolean).join('. ')}))));

  D.pintarDia = (caja, X, enPortada) => {
    const {Q, ap, pr, br} = reparto(X); vaciar(caja);
    caja.append(h('section', {class: 'ed', 'aria-label': 'Edición del ' + diaLargo(X.dia)}, h('div', {class: 'cont'}, cabecera(X, enPortada), ap ? apertura(ap[0], ap[1]) : null)));
    if (pr.length) caja.append(h('div', {class: 'banda'}, h('div', {class: 'cont prin'}, colocar(pr).map(principal))));
    if (br.length) caja.append(banda('cal', h('div', {class: 'sec__t'}, h('h2', {text: 'En breve'})), h('ul', {class: 'brev'}, br.map(([q, r]) => breve(q, r)))));
    caja.append(entradas(X, Q)); const of = oficial(X); if (of) caja.append(of);
    if (!enPortada) caja.append(completo(X, Q));
    const an = anteriores(X.dia, enPortada ? 8 : 4); if (an) caja.append(an);
  };

  /* ---------- rutas ---------- */
  const espera = v => { vaciar(v).append(h('div', {class: 'cont cuerpo'}, h('p', {class: 'nota', role: 'status', text: 'Leyendo el archivo…'}))); };
  const fallo = (v, x) => { vaciar(v).append(h('div', {class: 'cont cuerpo'}, h('p', {class: 'vacio'}, h('b', {text: 'No se ha podido leer esta parte del archivo.'}), 'Recarga la página. Si sigue igual, puede que esa fecha todavía no exista. ', h('a', {href: '#hemeroteca', text: 'Abrir la hemeroteca'})))); };
  const vistaCon = pinta => ({montar(v, p) { this.v = v; this.entrar(p); }, async entrar(p) { const v = this.v, t = this.turno = (this.turno || 0) + 1; espera(v); try { const f = await pinta(p); if (t === this.turno) { vaciar(v); poner(v, [f]); ponerTitulo(v.id.slice(2)); } } catch (x) { if (t === this.turno) fallo(v, x); } }});

  ASE.registrar('dia', vistaCon(async p => {
    const d = p.slice(0, 3).join('-'), X = await D.dia(d), c = h('div'); D.pintarDia(c, X, false);
    if (p[3]) setTimeout(() => { const s1 = $('#d-' + p[3], c); if (s1) s1.scrollIntoView(); }, 60);
    return c;
  }));

  /* Una reseña con su página propia: texto, infografía, ficha, cita y procedencia. */
  ASE.registrar('resena', vistaCon(async p => {
    const x = (await D.traer('resenas.json')).find(y => y.id === p[0]); if (!x) throw new Error('no está'); const q = alCorpus(x), r = x.resena, dl = h('dl', {class: 'ficha2'}), par = (a, b) => { if (b) dl.append(h('dt', {text: a}), h('dd', null, b)); };
    par('Título original', q.titulo); par('Quién firma', q.firmaTxt); par('Publicado en', q.sub); par('Fecha', fechaLarga(q.fecha)); par('Ámbitos', (r.ambitos || q.ords).map(n => ORDEN(n).largo).join('; ')); par('Escala', (r.escala || q.esc) ? ESC[r.escala || q.esc].n + (r.detalle || q.escDet ? ` (${r.detalle || q.escDet})` : '') : ''); par('Emisor', (r.emisor || q.em) ? 'Tipo ' + (r.emisor || q.em) + ', ' + EMISOR[r.emisor || q.em] : ''); par('Tipo de prueba', (r.estatuto || q.est).map(e => ESTATUTO[e]).join('; ')); par('Lengua', LENGUAS_N[q.idioma]); par('DOI', q.crudo.doi);
    const cita = apaObra(q.obra), aviso = `Error en la reseña «${r.titular}»`;
    return [h('header', {class: 'testa testa--noche'}, h('div', {class: 'cont'}, h('div', {class: 'ed', style: 'padding:0'}, que(q, r), h('h1', {style: 'max-width:22ch;margin-top:10px', text: r.titular})))), h('div', {class: 'cont cuerpo'}, h('div', {class: 'resena'},
      h('div', null, h('p', {class: 'res__t', style: 'font-size:19px', text: r.resena}), r.critica ? h('p', {class: 'critica'}, h('b', {text: 'Lectura crítica. '}), r.critica) : null, acciones(q), dl, h('div', null, h('h2', {class: 'h4', text: 'Cita de la obra en APA 7'}), h('p', {class: 'apa', text: cita}), h('button', {class: 'boton', type: 'button', text: 'Copiar la cita', onclick: e => copiar(cita, e.currentTarget)}), [['RIS', ris, '.ris', 'application/x-research-info-systems'], ['BibTeX', bibtex, '.bib', 'application/x-bibtex']].map(([n, f, ext, tipo]) => h('button', {class: 'boton boton--llano solo-descarga', type: 'button', text: 'Descargar ' + n, onclick: () => descargar('ase-' + x.id + ext, f([q.obra]), tipo)}))),
        h('div', {class: 'lim'}, h('p', null, h('b', {text: 'De dónde sale esta página. '}), 'Reseña redactada con IA el ' + fechaLarga(r.hecha || x.dia) + ' a partir ' + ({'resumen': 'del resumen de la obra', 'texto': 'del texto completo', 'pagina': 'de la página oficial de presentación', 'datos': 'de los datos oficiales'}[r.base] || 'de la fuente enlazada') + '. ' + (r.revisada ? 'Validada por la dirección el ' + fechaLarga(r.revisada) + '.' : 'La dirección no la ha revisado.')), D.indice.correcciones.filter(c => c.id === x.id).map(c => h('p', null, h('b', {text: 'Corregida el ' + fechaLarga(c.fecha) + '. '}), h('span', {text: c.texto}))), h('p', null, h('b', {text: 'Por qué está aquí. '}), q.motivo || 'Cumple el criterio de inclusión del observatorio.'), h('p', null, h('a', {href: 'https://github.com/jsprados/ase/issues/new?title=' + encodeURIComponent(aviso) + '&body=' + encodeURIComponent('Página: ' + location.href + '\n\nQué está mal y cuál es la fuente correcta:\n'), rel: 'noopener', text: 'Avisar de un error'}), '. ', h('a', {href: '#dia-' + x.dia, text: 'Ver la edición de ese día'}), '.'))),
      h('div', null, grafico(r, 'albero'), !r.cifra || fotoDe(q.crudo.id) ? h('div', {class: 'resena__p'}, portada2(q), creditoFoto(q.crudo.id)) : null, (r.cifras || []).map((g, i) => infografia(g, {tema: 'claro'})))))];
  }));

  /* ---------- hemeroteca ---------- */
  ASE.registrar('hemeroteca', vistaCon(async () => {
    const L = D.indice.dias, por = Object.fromEntries(L.map(x => [x.d, x])), max = Math.max(...L.map(x => x.total)), meses = [...new Set(L.map(x => x.d.slice(0, 7)))];
    const cal = m => { const [a, mm] = m.split('-').map(Number), n = new Date(a, mm, 0).getDate(), hueco = (new Date(a, mm - 1, 1).getDay() + 6) % 7; return h('div', null, h('h3', {text: mayus(MESES[mm - 1]) + ' de ' + a}), h('div', {class: 'cal__g'}, ['L', 'M', 'X', 'J', 'V', 'S', 'D'].map(x => h('span', {class: 'cal__s', 'aria-hidden': 'true', text: x})), [...Array(hueco)].map(() => h('span')), [...Array(n)].map((_, i) => { const d = m + '-' + String(i + 1).padStart(2, '0'), x = por[d], pc = x ? 8 + 46 * x.total / max : 0; /* más allá del 55 % la cifra ya no se lee, en claro ni en oscuro */ if (!x) return h('span', {class: 'cal__n', text: i + 1}); const b = D.boletin(d);
      return h('div', {class: 'cal__d'}, h('a', {href: '#dia-' + d, style: `--p:${pc.toFixed(0)}`, 'data-t': mayus(diaLargo(d)) + '\n' + plural(x.total, 'pieza', 'piezas') + (x.r ? ' y ' + plural(x.r, 'reseña', 'reseñas') : ''), 'aria-label': diaLargo(d) + ', ' + plural(x.total, 'pieza', 'piezas')}, i + 1, h('small', {'aria-hidden': 'true', text: x.total})),
        b ? h('a', {class: 'cal__pdf', href: b.url, text: 'PDF', 'data-t': 'Boletín en PDF\n' + mayus(diaLargo(d)) + '. ' + plural(b.p, 'página', 'páginas') + ', ' + miles(b.kb) + ' KB', 'aria-label': 'Descargar el boletín en PDF, ' + diaLargo(d)}) : null, ASE.podcast.boton(d, 'cal__pdf cal__oir', 'Audio')); }))); };
    const q = h('input', {type: 'search', id: 'hem-q', placeholder: 'Busca en los titulares', 'aria-label': 'Buscar en los titulares'}), lista = h('ul', {class: 'hem'}), T = D.indice.titulares || [];
    const pinta = () => { const w = palabras(q.value); vaciar(lista); (w.length ? T.filter(t => casanTodas(norm(t.t + ' ' + t.o), w)) : L.filter(x => x.t).map(x => ({d: x.d, t: x.t, id: x.id, n: x.total, r: x.r}))).slice(0, 200).forEach(t => lista.append(h('li', null, h('span', null, h('a', {href: '#dia-' + t.d, text: mayus(diaLargo(t.d, true))})), h('a', {href: t.id ? '#resena-' + t.id : '#dia-' + t.d}, h('b', {text: t.t})), h('span', {class: 'hem__f'}, h('span', {text: t.n ? plural(t.n, 'pieza', 'piezas') : APART[t.a] ? APART[t.a].uno : ''}), t.n && D.boletin(t.d) ? h('a', {class: 'hem__pdf', href: D.boletin(t.d).url, text: 'PDF', 'aria-label': 'Descargar el boletín en PDF, ' + diaLargo(t.d)}) : null, t.n ? ASE.podcast.boton(t.d, 'hem__pdf hem__oir', 'Audio') : null)))); if (!lista.firstChild) lista.append(h('li', null, h('span'), h('p', {text: 'Ningún titular contiene esas palabras.'}))); };
    q.addEventListener('input', pinta); pinta();
    return [h('header', {class: 'testa'}, h('div', {class: 'cont testa__c'}, h('h1', {text: 'Hemeroteca'}), h('p', {text: 'Cada día queda guardado con sus titulares, sus infografías y todas las piezas que entraron. El color indica cuántas. Debajo de cada fecha con titulares está su boletín, en PDF y en audio.'}))), h('div', {class: 'cont cuerpo'}, h('p', {class: 'nota hem__alta'}, '¿Quieres que te llegue cada mañana? ', h('a', {href: '#suscripcion', text: 'Suscríbete al boletín diario'}), ' o ', h('a', {href: '#suscripcion-podcast', text: 'sigue el podcast'}), '.'), h('h2', {class: 'oculto', text: 'Calendario'}), h('div', {class: 'cal'}, meses.slice(0, 6).map(cal)), h('div', null, h('div', {class: 'sec__t'}, h('h2', {text: 'Titulares'}), h('div', {style: 'width:min(420px,100%)'}, q)), lista))];
  }));

  /* ---------- apartados: libros, artículos, informes… ---------- */
  function leerFiltros(p) { const f = {a: '', l: '', t: ''}; p.forEach(x => { if (/^a\d+$/.test(x)) f.a = x.slice(1); else if (/^l[a-z]{2}$/.test(x)) f.l = x.slice(1); else if (x === 'lotras') f.l = 'otras'; else if (/^t[a-z]+$/.test(x)) f.t = x.slice(1); }); return f; }
  ASE.registrar('archivo', vistaCon(async p => {
    const A = APART[p[0]] || APARTADOS[0], F = leerFiltros(p.slice(1)), meses = D.indice.meses[A.id] || [], total = D.indice.totales[A.id] || 0; let piezas = [], vistos = 0, texto = '', cuantas = 60;
    const lista = h('div'), cuenta = h('p', {class: 'nota', role: 'status'}), mas = h('button', {class: 'boton', type: 'button'});
    const ruta = () => ['archivo', A.id, F.a && 'a' + F.a, F.l && 'l' + F.l, F.t && 't' + F.t].filter(Boolean).join('-');
    const pasa = q => (!F.a || q.ords.includes(+F.a)) && (!F.l || (F.l === 'otras' ? q.idioma !== 'en' : q.idioma === F.l)) && (!F.t || q.esc === F.t) && (!texto || casanTodas(q.busca, palabras(texto)));
    async function carga() { const m = meses[vistos]; if (!m) return; vistos++; piezas = piezas.concat(await D.parte(A.id, m)); }
    const pinta = () => {
      const l = piezas.filter(pasa), hay = F.a || F.l || F.t || texto; vaciar(lista); cuenta.textContent = hay ? plural(l.length, 'pieza cumple', 'piezas cumplen') + ' el filtro, de ' + miles(piezas.length) + ' cargadas.' : plural(total, 'pieza', 'piezas') + ' desde el ' + fechaLarga(D.indice.desde[A.id]) + '.';
      const dias = {}; l.slice(0, cuantas).forEach(q => { (dias[q.dia] = dias[q.dia] || []).push(q); });
      Object.keys(dias).sort().reverse().forEach(d => lista.append(h('section', null, h('div', {class: 'dia__t'}, h('h3', null, h('a', {href: '#dia-' + d, text: mayus(diaLargo(d))})), h('span', {class: 'nota', text: plural(l.filter(q => q.dia === d).length, A.uno.toLowerCase(), A.n.toLowerCase())})), A.id === 'libros' ? estanteria(dias[d]) : dias[d].map(fila))));
      if (!l.length) lista.append(h('p', {class: 'vacio'}, h('b', {text: 'Nada con ese filtro en lo cargado.'}), 'Quita un filtro o carga un mes anterior.'));
      const sig = meses[vistos]; mas.hidden = l.length <= cuantas && !sig; mas.textContent = l.length > cuantas ? 'Ver más' : sig ? 'Cargar ' + MESES[+sig.slice(5) - 1] + ' de ' + sig.slice(0, 4) : ''; mas.onclick = async () => { if (l.length > cuantas) cuantas += 60; else { mas.disabled = true; await carga(); mas.disabled = false; cuantas += 60; } pinta(); };
    };
    const cambia = () => { ASE.silencio = true; history.replaceState(null, '', enlace(ruta())); setTimeout(() => { ASE.silencio = false; }, 60); cuantas = 60; pinta(); };
    await carga(); if (piezas.length < 12) await carga();
    const cta = (fn) => { const c = {}; piezas.forEach(q => fn(q).forEach(k => { c[k] = (c[k] || 0) + 1; })); return c; }, ca = cta(q => q.ords), cl = cta(q => [q.idioma]), ct = cta(q => q.esc ? [q.esc] : []);
    const bus = h('input', {type: 'search', id: 'arch-q', placeholder: 'Título, autoría o revista'}); let esp; bus.addEventListener('input', () => { clearTimeout(esp); esp = setTimeout(() => { texto = bus.value; cuantas = 60; pinta(); }, 180); });
    const sel = [h('div', {class: 'campo'}, h('label', {for: 'arch-q', text: 'Buscar en este apartado'}), bus), desplegable({rotulo: 'Ámbito', opciones: [['', 'Todos']].concat(ASE.datos.portada.ordenes.filter(o => ca[o.n]).map(o => [o.n, `${o.corto} (${ca[o.n]})`])), valor: F.a, alCambiar: v => { F.a = v; cambia(); }}), desplegable({rotulo: 'Lengua', opciones: [['', 'Todas'], ['otras', 'Todas menos inglés']].concat(Object.keys(cl).sort((a, b) => cl[b] - cl[a]).map(k => [k, `${LENGUAS_N[k] || k} (${cl[k]})`])), valor: F.l, alCambiar: v => { F.l = v; cambia(); }}), desplegable({rotulo: 'Territorio', opciones: [['', 'Todos']].concat(ESCALAS.filter(e => ct[e.id]).map(e => [e.id, `${e.n} (${ct[e.id]})`])), valor: F.t, alCambiar: v => { F.t = v; cambia(); }})];
    pinta(); const obras = () => piezas.filter(pasa), fichas = A.id === 'normas' ? 0 : visibles().filter(p => p.origen === 'hoja' && p.clase === A.clase).length;
    return [h('header', {class: 'testa' + ({libros: '', articulos: ' testa--noche', preprints: ' testa--noche', informes: ' testa--albero', encuestas: ' testa--almagra', datos: '', normas: ' testa--albero'}[A.id])}, h('div', {class: 'cont testa__c'}, h('h1', {text: A.n}), h('p', {text: `${plural(total, A.uno.toLowerCase(), A.n.toLowerCase())} en el archivo. Se añaden solos cada día y aquí se quedan.`}))),
      h('div', {class: 'cont cuerpo'}, h('div', {class: 'lim'}, h('p', null, h('b', {text: 'Qué hay y qué no. '}), A.lim), h('p', null, h('b', {text: 'Cómo leerlo. '}), 'La selección y la clasificación son automáticas y nadie las ha revisado. La fecha del encabezado es el día en que entró; la de publicación va en cada pieza.'), A.id === 'libros' ? h('p', null, h('b', {text: 'Lo comprobado. '}), 'Las colecciones que se vigilan y los libros revisados en catálogo están en ', h('a', {href: '#colecciones', text: 'Libros y colecciones'}), '.') : A.id === 'articulos' ? h('p', null, h('b', {text: 'De dónde salen. '}), `${ASE.datos.revistas.revistas.length} revistas se leen enteras cada día. `, h('a', {href: '#revistas', text: 'Ver cuáles son y cuánto tratan de la IA'}), '.') : null, fichas ? h('p', null, h('b', {text: 'Con más detalle. '}), `La Biblioteca tiene ${plural(fichas, 'ficha', 'fichas')} de ${A.n.toLowerCase()} con sus ideas o hallazgos, cotejadas con su documento. `, h('a', {href: '#lecturas-fichas-' + norm(A.clase), text: 'Abrirlas'}), '.') : null), h('div', {class: 'arch__f'}, sel), h('div', {style: 'display:flex;flex-wrap:wrap;justify-content:space-between;gap:6px 24px;align-items:center'}, cuenta, h('div', {class: 'hacer', style: 'margin:0'}, h('button', {class: 'boton boton--llano', type: 'button', text: 'Copiar en BibTeX', onclick: e => copiar(bibtex(obras().map(q => q.obra)), e.currentTarget)}), h('button', {class: 'boton boton--llano solo-descarga', type: 'button', text: 'Descargar CSV', onclick: () => descargar(`ase-${A.id}.csv`, '\ufeff' + aCsv(['dia', 'titulo', 'autoria', 'fuente', 'fecha', 'doi', 'url', 'lengua', 'ambitos', 'escala'], obras().map(q => [q.dia, q.titulo, q.firmaTxt, q.crudo.fuente, q.fecha, q.crudo.doi, q.url, q.idioma, q.ords.join(' '), q.esc])), 'text/csv;charset=utf-8')}), h('a', {class: 'boton boton--llano', href: `canales/${A.id}.xml`, text: 'Canal RSS'}))), h('h2', {class: 'oculto', text: 'Por día de entrada'}), lista, h('p', null, mas))];
  }));

  /* ---------- banco de cifras ---------- */
  ASE.registrar('banco', vistaCon(async p => {
    const L = await D.traer('cifras.json'), F = {a: (p[0] || '').replace(/^a/, '')}, caja = h('div', {class: 'cifs'}), nota = h('p', {class: 'nota', role: 'status'}); let n = 24;
    const mas = h('button', {class: 'boton', type: 'button', text: 'Ver más cifras', onclick: () => { n += 24; pinta(); }}), c = {}; L.forEach(x => (x.ambitos || []).forEach(k => { c[k] = (c[k] || 0) + 1; }));
    const pinta = () => { const l = L.filter(x => !F.a || (x.ambitos || []).includes(+F.a)); vaciar(caja); l.slice(0, n).forEach((x, i) => { const f = infografia(x.g, {titulo: 'h2', tema: ['claro', 'noche', 'claro', 'albero', 'claro', 'almagra', 'claro', 'anil'][i % 8]}); if (!f) return; f.append(h('p', {class: 'nota', style: 'color:inherit;opacity:.85'}, x.id ? h('a', {style: 'color:inherit', href: '#resena-' + x.id, text: 'Leer la reseña'}) : 'Dato oficial', ', ' + fechaLarga(x.d) + '.')); caja.append(f); }); nota.textContent = plural(l.length, 'cifra', 'cifras') + '.'; mas.hidden = l.length <= n; };
    pinta(); return [h('header', {class: 'testa testa--almagra'}, h('div', {class: 'cont testa__c'}, h('h1', {text: 'Cifras'}), h('p', {text: 'Todos los datos que han salido en la web, uno por uno, con su fuente y con lo que conviene saber antes de citarlos.'}))), h('div', {class: 'cont cuerpo'}, h('div', {class: 'lim'}, h('p', null, h('b', {text: 'Antes de usarlas. '}), 'Las cifras de las reseñas salen de los documentos enlazados y no están revisadas por la dirección. Las oficiales se leen de las tablas del productor. Dos cifras parecidas pueden contar cosas distintas: abre «Cómo leer este dato».')), h('div', {style: 'display:flex;flex-wrap:wrap;gap:14px 28px;align-items:end;justify-content:space-between'}, desplegable({rotulo: 'Ámbito', opciones: [['', 'Todos']].concat(ASE.datos.portada.ordenes.filter(o => c[o.n]).map(o => [o.n, `${o.corto} (${c[o.n]})`])), valor: F.a, alCambiar: v => { F.a = v; n = 24; pinta(); }}), nota), caja, h('p', null, mas))];
  }));
})();
