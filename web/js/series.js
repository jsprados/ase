'use strict';
/* Series y registros: fuentes con datos propios que un programa mira cada día.
   La ficha se escribe a mano en datos/base/series.json; la última edición y los recuentos los lee la recogida. */
(() => {
  const D = () => ASE.datos.series, TODAS = () => D().series.concat(D().contexto);
  const GRUPOS = [
    {id: 'encuesta', n: 'Encuestas', uno: 'encuesta', t: l => { const k = l.filter(s => s.naturaleza === 'Muestra probabilística').length; return `Recogen lo que la gente declara. ${k === 1 ? 'Solo una elige' : k ? 'Solo ' + k + ' eligen' : 'Ninguna elige'} al azar a quién pregunta; en las demás, el resultado describe a quienes contestaron.`; }},
    {id: 'estadistica', n: 'Estadística oficial', t: () => 'Las hace un instituto de estadística o un centro de referencia, con el método publicado. Permiten ver la evolución solo si la pregunta no cambia.'},
    {id: 'registro', n: 'Registros, inventarios y auditorías', t: () => 'Reúnen casos uno por uno: sistemas, normas o incidentes, declarados o encontrados. Enseñan qué hay, no cuánto: si un registro crece, quizá solo se declara más.'},
    {id: 'estimacion', n: 'La electricidad de los centros de datos', t: () => { const v = (id, re) => { const s = TODAS().find(x => x.id === id), n = s && (s.ahora.n || []).find(x => re.test(x[1])); return n && n[0]; }, a = v('eurostat-centros', /GWh/), b = v('data-center-bombs', /GWh/); return 'Ninguna de las dos fuentes mide la IA, pero sitúan su coste eléctrico.' + (a && b ? ` Y no coinciden: para España, Eurostat da ${miles(a)} GWh y el mapa calcula ${miles(b)}. La primera suma lo que comunican las autoridades de energía; el segundo multiplica la potencia por un factor de carga.` : ''); }}];
  const ORDEN_CSV = [['nombre', 'Fuente'], ['productor', 'Productor'], ['naturaleza', 'Naturaleza del dato'], ['mide', 'Qué mide'], ['limites', 'Límites'], ['poblacion', 'Población'], ['lugar', 'Ámbito'], ['muestra', 'Muestra'], ['seleccion', 'Selección'], ['modo', 'Modo'], ['campo', 'Fechas'], ['pregunta', 'Qué recoge sobre la IA'], ['definicion', 'Definición de IA'], ['denominador', 'Denominador'], ['primera', 'Primera edición'], ['periodicidad', 'Periodicidad'], ['proxima', 'Próxima edición'], ['rupturas', 'Rupturas de serie'], ['financiacion', 'Financiación'], ['microdatos', 'Microdatos'], ['acceso', 'Acceso y licencia'], ['url', 'Enlace'], ['metodo', 'Método'], ['datos', 'Datos'], ['comprobada', 'Ficha comprobada']];
  let F, c = {};
  const revisadas = () => { const l = TODAS(), n = l.filter(s => s.revisada).length; return n === l.length ? 'La dirección las ha revisado.' : n ? `La dirección ha revisado ${n} de ${l.length}.` : 'La dirección todavía no las ha revisado.'; };
  const viva = s => s.tipo !== 'encuesta' && s.ahora.n && s.ahora.n[0] || s.cifra;          // lo que se cuenta: en los registros, lo último leído
  const cifra = v => Number.isInteger(v) ? miles(v) : num(v, Math.abs(v) < 100 ? 1 : 0);
  const edicion = s => s.ahora.edicion || s.ultima.edicion, fecha = s => s.ahora.edicion ? s.ahora.fecha || '' : s.ultima.fecha;
  const vieja = s => s.tipo === 'encuesta' && s.ahora.edicion && s.ahora.edicion !== s.ultima.edicion; // hay edición nueva y la ficha aún describe la anterior
  const cuando = s => { const e = edicion(s), f = fechaLarga(fecha(s)); return !f || norm(e).includes(norm(f)) ? e : `${e}, publicada ${/^\d+ de/.test(f) ? 'el' : 'en'} ${f}`; };
  const sello = s => h('span', {class: 'sello' + (s.revisada ? ' sello--ok' : ''), 'data-t': s.revisada ? 'Validada por la dirección\n' + fechaLarga(s.revisada) : 'Ficha sin revisar por la dirección\nRedactada con IA a partir del documento del productor. La edición y los recuentos los lee un programa.', text: s.revisada ? 'Validada' : 'Sin revisar'});
  const natu = s => h('span', {class: 'pill' + (/^(Muestra probabilística|Estadística oficial|Declaración)/.test(s.naturaleza) ? ' pill--ok' : /no prob|modelo/.test(s.naturaleza) ? ' pill--marca' : ''), text: s.naturaleza});
  const pasa = (s, salvo) => (salvo === 'esc' || !F.esc || s.escala === F.esc) && (salvo === 'orden' || !F.orden || s.ambitos.includes(+F.orden)) && (!F.q || casanTodas(norm([s.nombre, s.original, s.productor, s.mide, s.limites, s.lugar, s.pregunta].join(' ')), palabras(F.q)));

  ASE.abrirSerie = s => {
    const dl = h('dl', {class: 'ficha-dl'}), par = (a, b) => { if (b) dl.append(h('dt', {text: a}), h('dd', null, b)); }, rec = (s.ahora.n || []).map(x => cifra(x[0]) + ' ' + x[1]).join('; ');
    par('Última edición', cuando(s)); if (rec) par('Recuento', rec + (s.lectura ? '. Leído el ' + fechaLarga(s.lectura) : '')); par('Qué cuenta', s.poblacion); par('Dónde', s.lugar); if (!rec || s.tipo === 'encuesta') par('Tamaño', s.muestra); par('Cómo se elige', s.seleccion); par('Modo', s.modo); par('Fechas', s.campo); par('Sobre la IA', s.pregunta); par('Definición de IA', s.definicion); par('Denominador', s.denominador);
    par('Primera edición', s.primera); par('Cada cuánto', s.periodicidad); par('Próxima', s.proxima); par('Rupturas', s.rupturas); par('Quién lo paga', s.financiacion); par('Microdatos', s.microdatos); par('Acceso', s.acceso); par('Ámbitos', s.ambitos.map(n => ORDEN(n).largo).join('; ')); par('Emisor', 'Tipo ' + s.emisor + ', ' + EMISOR[s.emisor]); par('Tipo de prueba', s.estatuto.map(e => ESTATUTO[e]).join('; '));
    const en = [[s.url, 'Abrir la fuente'], [s.metodo, 'Método'], [s.datos, 'Datos']].filter((x, i) => enlaceSeguro(x[0]) && (!i || x[0] !== s.url));
    abrirPanel(s.nombre, [h('p', {class: 'ficha-quien', text: s.productor}), s.original ? h('p', {class: 'nota', text: 'Nombre original: ' + s.original}) : null, h('p', {class: 'chips', style: 'align-items:center'}, natu(s), sello(s)),
      vieja(s) ? h('p', {class: 'critica'}, h('b', {text: `Hay edición nueva, ${edicion(s)}. `}), `Esta ficha describe la de ${s.ultima.edicion} y está por actualizar. `, enlaceSeguro(s.ahora.url) ? h('a', {href: s.ahora.url, rel: 'noopener', style: 'color:inherit', text: 'Abrir la edición nueva'}) : null) : null,
      h('div', {class: 'ser__p'}, h('h3', {text: 'Qué mide'}), h('p', {text: s.mide})), h('div', {class: 'ser__p ser__p--no'}, h('h3', {text: 'Qué límites tiene'}), h('p', {text: s.limites})),
      h('p', {class: 'chips'}, en.map((x, i) => h('a', {class: 'boton' + (i ? '' : ' boton--lleno'), href: x[0], rel: 'noopener', text: x[1]}))), dl,
      h('div', {class: 'lim'}, h('p', null, h('b', {text: 'Qué se mira cada día. '}), s.se_mira + '.' + (s.ahora.nota ? ' ' + s.ahora.nota : '')), h('p', null, h('b', {text: s.error ? 'No responde. ' : 'Última lectura. '}), (s.error ? 'El último intento falló: ' + s.error + '. ' : '') + (s.lectura ? mayus(fechaLarga(s.lectura)) : 'Todavía ninguna') + (s.parcial ? ', incompleta: ' + s.parcial : '') + `. Ficha comprobada en la fuente el ${fechaLarga(s.comprobada)}.`)),
      s.cambios.length ? h('div', null, h('h4', {text: 'Cambios vistos'}), h('ul', {class: 'met__r'}, s.cambios.map(x => h('li', null, h('b', {text: fechaLarga(x.fecha || x.d) + '. '}), x.texto + '.')))) : null,
      ASE.sitioPublico ? h('p', null, h('a', {class: 'boton boton--llano', href: `serie/${s.id}/`, text: 'Página propia de esta serie'})) : null]);
  };
  function fila(s) {
    const n = viva(s);
    return h('li', {class: 'ser'}, h('div', {class: 'ser__n'}, h('b', {class: 'medio', text: cifra(n[0])}), h('span', {text: n[1]})),
      h('div', {class: 'ser__t'}, h('h3', null, h('button', {type: 'button', onclick: () => ASE.abrirSerie(s), text: s.nombre})), h('p', {class: 'nota', text: s.productor}),
        h('p', {class: 'ser__m'}, h('b', {text: 'Mide. '}), s.mide), h('p', {class: 'ser__m ser__m--no'}, h('b', {text: 'Límites. '}), s.limites)),
      h('div', {class: 'ser__f'}, h('p', {class: 'chips'}, natu(s), sello(s)), h('p', null, h('b', {text: 'Última: '}), cuando(s) + '.'), s.proxima && !/^No procede/.test(s.proxima) ? h('p', null, h('b', {text: 'Próxima: '}), minus(s.proxima) + '.') : null, vieja(s) ? h('p', {class: 'ser__av', text: 'Edición nueva, ficha por actualizar.'}) : null, s.error ? h('p', {class: 'ser__av', text: 'No responde desde el ' + (fechaLarga(s.lectura) || 'primer intento') + '.'}) : null));
  }
  const csv = () => ({cab: ORDEN_CSV.map(x => x[1]).concat(['Última edición', 'Publicada', 'Recuento', 'Leído', 'Órdenes sociales', 'Escala', 'Tipo de emisor', 'Estatuto epistémico', 'Estado']), filas: TODAS().filter(s => pasa(s)).map(s => ORDEN_CSV.map(x => s[x[0]] || '').concat([edicion(s), fecha(s), (s.ahora.n || []).map(x => cifra(x[0]) + ' ' + x[1]).join('; '), s.lectura, s.ambitos.join(', '), ESC[s.escala].n + (s.detalle ? ` (${s.detalle})` : ''), s.emisor, s.estatuto.join(', '), s.revisada ? 'Validada' : 'Sin revisar']))});
  function pintar() {
    ASE.estado.series = F; const l = TODAS().filter(s => pasa(s)), cuenta = (campo, f) => TODAS().filter(s => pasa(s, campo) && f(s)).length; vaciar(c.lista); vaciar(c.ir);
    GRUPOS.forEach(g => { const de = l.filter(s => s.tipo === g.id && !(g.id === 'estadistica' && D().contexto.includes(s)) || (g.id === 'estimacion' && D().contexto.includes(s))); if (de.length) { c.ir.append(h('button', {type: 'button', class: 'boton boton--llano', text: `${g.n} (${de.length})`, onclick: () => $('#ser-g-' + g.id).scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'})})); c.lista.append(h('section', {id: 'ser-g-' + g.id, style: 'scroll-margin-top:130px'}, h('div', {class: 'sec__t'}, h('h2', {text: g.n}), h('p', {text: g.t(de)})), h('ul', null, de.map(fila)))); } });
    if (!l.length) c.lista.append(h('p', {class: 'vacio'}, h('b', {text: 'Ninguna serie cumple esos filtros.'}), 'Quita uno, o busca en el archivo diario: allí están también los estudios sueltos.'));
    c.n.textContent = plural(l.length, 'fuente', 'fuentes') + (l.length < TODAS().length ? ' de ' + TODAS().length : ', una de ellas solo como contraste') + '. El número grande cuenta algo distinto en cada una, así que no se pueden comparar.'; c.quitar.hidden = !(F.q || F.esc || F.orden);
    const op = (id, valor, todas) => { const s = $('#' + id); vaciar(s).append(...todas.map(o => h('option', {value: o[0], text: o[1]}))); s.value = valor; };
    op('ser-esc', F.esc, [['', 'Todos']].concat(ESCALAS.map(e => [e.id, e.n, cuenta('esc', s => s.escala === e.id)]).filter(x => x[2]).map(x => [x[0], `${x[1]} (${x[2]})`]))); op('ser-orden', F.orden, [['', 'Todos']].concat(ASE.datos.portada.ordenes.map(o => [o.n, o.corto, cuenta('orden', s => s.ambitos.includes(o.n))]).filter(x => x[2]).map(x => [x[0], `${x[1]} (${x[2]})`])));
  }
  const fijar = q => { Object.assign(F, q); pintar(); };
  function cambios() {
    const l = [...D().cambios].sort((a, b) => String(b.fecha || b.d).localeCompare(String(a.fecha || a.d))).slice(0, 6); if (!l.length) return null;
    return h('section', null, h('div', {class: 'sec__t'}, h('h2', {text: 'Lo último que ha cambiado'}), h('p', null, 'Ediciones nuevas y recuentos que se mueven. ', ASE.sitioPublico ? h('a', {href: 'canales/series.xml', text: 'Canal RSS'}) : null)), h('ul', {class: 'ser__c'}, l.map(x => h('li', null, h('span', {text: fechaLarga(x.fecha || x.d)}), h('button', {type: 'button', onclick: () => ASE.abrirSerie(TODAS().find(s => s.id === x.id)), text: x.texto})))));
  }
  function abrirDe(p) { const s = p && p.length && TODAS().find(x => x.id === p.join('-')); if (s) setTimeout(() => ASE.abrirSerie(s), 80); }
  ASE.registrar('series', {
    montar(v, p) {
      F = {q: '', esc: '', orden: '', ...(ASE.estado.series || {})}; let reloj; c = {lista: h('div', {class: 'ser__g'}), ir: h('p', {class: 'chips', role: 'group', 'aria-label': 'Ir a un grupo'}), n: h('p', {class: 'nota', role: 'status'}), quitar: h('button', {type: 'button', class: 'boton boton--llano', text: 'Quitar filtros', onclick: () => { $('#ser-q').value = ''; fijar({q: '', esc: '', orden: ''}); }})};
      const q = h('input', {type: 'search', id: 'ser-q', placeholder: 'Nombre, productor o tema', value: F.q}); q.addEventListener('input', () => { clearTimeout(reloj); reloj = setTimeout(() => fijar({q: q.value.trim()}), 160); });
      const campo = (id, r, alCambiar) => h('div', {class: 'campo'}, h('label', {for: id, text: r}), h('select', {id, onchange: e => alCambiar(e.target.value)}));
      poner(v, [h('header', {class: 'testa testa--noche'}, h('div', {class: 'cont testa__c'}, h('h1', {text: 'Series y registros'}), h('p', {text: `${D().series.length} encuestas, estadísticas e inventarios con datos sobre la IA. Un programa mira cada día si han cambiado. Cada ficha dice qué mide la fuente y qué límites tiene.`}))),
        h('div', {class: 'cont cuerpo'}, h('div', {class: 'lim'}, h('p', null, h('b', {text: 'Qué hay y qué no. '}), `Fuentes con datos propios que explican, al menos en parte, cómo los obtienen. No es una lista completa: al buscarlas no respondieron ${D().sin_respuesta.slice(0, -1).join(', ')} ni ${D().sin_respuesta.slice(-1)}.`), h('p', null, h('b', {text: 'Cómo leerlo. '}), `Cada ficha se ha comprobado en el documento de su productor y dice qué día. ${revisadas()}`), ASE.sitioPublico ? null : h('p', null, h('b', {text: 'Copia privada. '}), `Los recuentos son de la última lectura guardada aquí, del ${fechaLarga(TODAS().map(s => s.lectura).sort().pop())}. Los que se renuevan cada día están en la `, h('a', {href: 'https://www.ase.es/#series', rel: 'noopener', text: 'web pública'}), '.')),
          cambios(), h('div', {class: 'ser__h'}, h('div', {class: 'campo'}, h('label', {for: 'ser-q', text: 'Buscar'}), q), campo('ser-esc', 'Territorio', x => fijar({esc: x})), campo('ser-orden', 'Ámbito', x => fijar({orden: x}))), h('div', {class: 'lec__li0'}, c.n, c.quitar), c.ir, c.lista,
          pieDato({fuente: h('p', null, h('b', {text: 'Cómo se actualiza. '}), 'La edición y los recuentos se leen solos. La ficha se corrige cuando sale una edición nueva, y hasta entonces lo avisa.'), notas: ['El CSV recoge las fuentes que estés viendo, con todos los campos de su ficha.'], nombre: 'series-ia', numericas: 99, datos: csv}))]);
      pintar(); abrirDe(p);
    },
    entrar(p) { pintar(); abrirDe(p); }
  });
})();
