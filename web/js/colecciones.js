'use strict';
/* Libros y colecciones: qué colecciones se vigilan, qué ha salido, qué libros se han comprobado y dónde faltan.
   Las fichas se escriben a mano en datos/base/colecciones.json; los volúmenes de cada colección los lee la recogida cada día. */
(() => {
  const D = () => ASE.datos.colecciones, C = () => D().colecciones, L = () => ASE.libros, COLS = ['es', 'en', 'pt', 'fr', 'it', 'de', 'ca'];
  const GRUPOS = [['nuclear', 'La IA es su tema', 'Todos sus volúmenes, o casi todos, tratan de la IA, los robots o los algoritmos.'], ['linea', 'La IA es una de sus líneas', 'Publican sobre derecho, ética o filosofía de la tecnología, y la IA ocupa una parte.']];
  const TOPE = 40; let F, c = {};
  const lengua = k => LENGUAS_N[k] || k, sello = x => h('span', {class: 'sello' + (x.revisada || x.validada ? ' sello--ok' : ''), 'data-t': x.revisada || x.validada ? 'Validada por la dirección' : 'Sin revisar por la dirección\nFicha redactada con IA a partir de la página de la editorial y de los catálogos enlazados.', text: x.revisada || x.validada ? 'Validada' : 'Sin revisar'});
  const pasa = (x, lens, ords, texto, salvo) => (salvo === 'l' || !F.l || lens.includes(F.l)) && (salvo === 'orden' || !F.orden || ords.includes(+F.orden)) && (!F.q || casanTodas(texto, palabras(F.q)));
  const deC = (x, salvo) => pasa(x, x.lenguas, x.ambitos, norm([x.nombre, x.editorial, x.direccion, x.publica].concat(x.vols.map(v => v.t)).join(' ')), salvo), deL = (p, salvo) => pasa(p, [p.idioma], p.ords, p.busca, salvo);
  const vol = v => h('li', null, h('a', {href: v.u, rel: 'noopener', text: v.t}), '. ' + [v.a, v.f ? mayus(fechaLarga(v.f)) : ''].filter(Boolean).join('. ') + '.' + (v.d ? ' Visto el ' + fechaLarga(v.d) + '.' : ''));
  const corto = t => t.split(/(?<=\S): /)[0], nombreDe = id => (C().find(x => x.id === id) || {}).nombre;

  ASE.abrirColeccion = x => {
    const dl = h('dl', {class: 'ficha-dl'}), par = (a, b) => { if (b) dl.append(h('dt', {text: a}), h('dd', null, b)); };
    par('Editorial', x.editorial); par('Dirección', x.direccion); par('Proporción', `${x.cuota[0]} de ${x.cuota[1]} ${x.cuota_como}`); par('Lenguas', x.lenguas.map(lengua).join(', ')); par('ISSN', (x.issn || []).join(', ')); par('Ámbitos', x.ambitos.map(n => ORDEN(n).largo).join('; '));
    abrirPanel(x.nombre, [h('p', {class: 'chips', style: 'align-items:center'}, h('span', {class: 'pill' + (x.centralidad === 'nuclear' ? ' pill--ok' : ''), text: GRUPOS.find(g => g[0] === x.centralidad)[1]}), sello(x)),
      h('div', {class: 'ser__p'}, h('h3', {text: 'Qué publica'}), h('p', {text: x.publica})), h('div', {class: 'ser__p'}, h('h3', {text: 'Qué garantías da'}), h('p', null, x.garantias, ' ', x.garantias_url.map((u, i) => [i ? ', ' : '', h('a', {href: u, rel: 'noopener', text: i ? 'segunda fuente' : 'Dónde lo dice'})]), '.')),
      h('p', {class: 'chips'}, h('a', {class: 'boton boton--lleno', href: x.url, rel: 'noopener', text: 'Abrir la colección'})), dl,
      x.espera.length ? h('div', null, h('h4', {text: 'Anunciados'}), h('ul', {class: 'met__r'}, x.espera.map(vol))) : null, h('div', null, h('h4', {text: 'Volúmenes desde 2022'}), h('ul', {class: 'met__r'}, x.vols.map(vol))),
      h('div', {class: 'lim'}, h('p', null, h('b', {text: x.error ? 'No responde. ' : 'Última lectura. '}), (x.error ? 'El último intento falló: ' + x.error + '. ' : '') + (x.lectura ? mayus(fechaLarga(x.lectura)) : 'Todavía ninguna') + `. Ficha comprobada el ${fechaLarga(D().comprobado)}.`)),
      ASE.sitioPublico ? h('p', null, h('a', {class: 'boton boton--llano', href: `coleccion/${x.id}/`, text: 'Página propia de esta colección'})) : null]);
  };
  function fila(x) {
    const v = x.vols[0];
    return h('li', {class: 'ser'}, h('div', {class: 'ser__n'}, h('b', {class: 'medio col__n', text: x.cuota.join(' de ')}), h('span', {text: x.cuota[1] === 1 ? 'volumen sobre IA' : 'volúmenes sobre IA'})),
      h('div', {class: 'ser__t'}, h('h3', null, h('button', {type: 'button', onclick: () => ASE.abrirColeccion(x), text: x.nombre})), h('p', {class: 'nota', text: x.editorial + '. En ' + x.lenguas.map(k => lengua(k).toLowerCase()).join(' y ')}), h('p', {class: 'ser__m'}, h('b', {text: 'Publica. '}), x.publica), h('p', {class: 'ser__m ser__m--no'}, h('b', {text: 'Garantías. '}), x.garantias)),
      h('div', {class: 'ser__f'}, h('p', {class: 'chips'}, sello(x)), v ? h('p', null, h('b', {text: 'Último: '}), h('a', {href: v.u, rel: 'noopener', text: corto(v.t)}), '. ' + mayus(fechaLarga(v.f)) + '.') : null, x.espera.length ? h('p', null, h('b', {text: 'Anunciado: '}), corto(x.espera[0].t) + ', para ' + fechaLarga(x.espera[0].f) + '.') : null, x.error ? h('p', {class: 'ser__av', text: 'No responde desde el ' + (fechaLarga(x.lectura) || 'primer intento') + '.'}) : null));
  }
  const libro = p => h('button', {type: 'button', onclick: () => abrirPieza(p), 'aria-label': p.titulo + '. ' + p.firmaTxt + '. Ver la ficha'}, portadaDe(p), h('span', {text: [lengua(p.idioma), p.libro.rigor === 'R1' ? 'Revisión declarada' : '', p.abierta ? 'En abierto' : ''].filter(Boolean).join('. ')}), h('span', null, sello(p.libro)));

  /* Cuántos libros hay de cada ámbito en cada lengua, sumando el fondo de la dirección y los comprobados. */
  function lagunas() {
    const T = visibles().filter(p => p.origen === 'biblioteca' && p.clase === 'libro').concat(L()), n = (o, k) => T.filter(p => p.ords.includes(o) && (k ? p.idioma === k : true)).length;
    return {T, cab: ['Ámbito'].concat(COLS.map(lengua), 'Total'), filas: DOCE.map(i => [ORDEN(i + 1).corto].concat(COLS.map(k => n(i + 1, k)), n(i + 1)))};
  }
  function tablaLagunas() {
    const x = lagunas(), vacias = x.filas.reduce((a, f) => a + f.slice(1, -1).filter(v => !v).length, 0);
    return h('section', null, h('div', {class: 'sec__t'}, h('h2', {text: 'Dónde faltan libros'}), h('p', {text: `${x.T.length} libros, entre el fondo de la dirección y los comprobados. Quedan ${vacias} casillas vacías de ${12 * COLS.length}: por ahí se empieza a buscar. Un libro puede contar en varios ámbitos.`})),
      deslizable('Dónde faltan libros', h('table', {class: 'col__t'}, h('thead', null, h('tr', null, x.cab.map((t, i) => h('th', {scope: 'col', class: i ? 'n' : null, text: t})))), h('tbody', null, x.filas.map(f => h('tr', null, f.map((v, i) => h(i ? 'td' : 'th', {scope: i ? null : 'row', class: i ? 'n' + (v ? '' : ' col__0') : null, style: i && i < f.length - 1 && v ? `--p:${Math.min(100, 12 + v * 9)}` : null, text: v}))))))));
  }
  function recientes() {
    const l = C().flatMap(x => x.vols.filter(v => v.ia).map(v => ({...v, id: x.id}))).sort((a, b) => String(b.f).localeCompare(String(a.f))).slice(0, 7);
    return h('section', null, h('div', {class: 'sec__t'}, h('h2', {text: 'Los últimos volúmenes sobre IA'}), h('p', null, 'De las colecciones vigiladas, por fecha de publicación. ', ASE.sitioPublico ? h('a', {href: 'canales/colecciones.xml', text: 'Canal RSS'}) : null)),
      h('ul', {class: 'ser__c col__c'}, l.map(v => h('li', null, h('span', {text: fechaLarga(v.f)}), h('p', null, h('a', {href: v.u, rel: 'noopener', text: v.t}), h('small', {text: [v.a, nombreDe(v.id)].filter(Boolean).join('. ')}))))));
  }
  const csvC = () => ({cab: ['Colección', 'Editorial', 'Dirección', 'Qué publica', 'Garantías', 'Lugar de la IA', 'Volúmenes sobre IA', 'Volúmenes contados', 'Cómo se cuenta', 'Lenguas', 'ISSN', 'Órdenes sociales', 'Último volumen', 'Fecha', 'Enlace', 'Leído', 'Estado'], filas: C().filter(x => deC(x)).map(x => [x.nombre, x.editorial, x.direccion, x.publica, x.garantias, GRUPOS.find(g => g[0] === x.centralidad)[1], String(x.cuota[0]), String(x.cuota[1]), x.cuota_como, x.lenguas.join(', '), (x.issn || []).join(', '), x.ambitos.join(', '), (x.vols[0] || {}).t || '', (x.vols[0] || {}).f || '', x.url, x.lectura, x.revisada ? 'Validada' : 'Sin revisar'])});
  const csvL = () => ({cab: ['Título', 'Autoría o edición', 'Clase', 'Editorial', 'Colección', 'Fecha', 'ISBN-13', 'DOI', 'Lengua', 'De qué trata', 'Rigor', 'Garantía', 'Órdenes sociales', 'Escala', 'Tipo de emisor', 'Estatuto epistémico', 'Acceso', 'Enlace', 'Estado'], filas: L().filter(p => deL(p)).map(p => { const o = p.libro; return [o.titulo, p.firmaTxt, o.clase, o.editorial, o.coleccion || '', o.fecha, o.isbn[0], o.doi || '', o.idioma, o.trata, o.rigor, o.garantia, o.ambitos.join(', '), ESC[o.escala].n, o.emisor, o.estatuto.join(', '), o.licencia || (o.abierto === false ? 'De pago' : 'Sin comprobar'), o.url, o.validada ? 'Validada' : 'Sin revisar']; })});

  function pintar() {
    ASE.estado.colecciones = F; const lc = C().filter(x => deC(x)), ll = L().filter(p => deL(p)).sort((a, b) => b.fecha.localeCompare(a.fecha)), hay = F.q || F.l || F.orden; vaciar(c.cols); vaciar(c.libros);
    GRUPOS.forEach(([id, n, t]) => { const l = lc.filter(x => x.centralidad === id); if (l.length) c.cols.append(h('section', null, h('div', {class: 'sec__t'}, h('h2', {text: n}), h('p', {text: t})), h('ul', null, l.map(fila)))); });
    if (!lc.length) c.cols.append(h('p', {class: 'vacio'}, h('b', {text: 'Ninguna colección cumple esos filtros.'}), 'Mira abajo: puede haber libros sueltos.'));
    if (ll.length) { const caja = h('div', {class: 'libros'}, ll.slice(0, TOPE).map(libro)), mas = ll.length > TOPE ? h('button', {type: 'button', class: 'boton', style: 'margin-top:20px', text: `Ver los ${ll.length - TOPE} restantes`, onclick: () => { caja.append(...ll.slice(TOPE).map(libro)); caja.children[TOPE].focus(); mas.remove(); }}) : null; c.libros.append(caja); if (mas) c.libros.append(mas); } else c.libros.append(h('p', {class: 'vacio'}, h('b', {text: 'Ningún libro cumple esos filtros.'}), 'Es una de las lagunas de la tabla de abajo.'));
    c.n.textContent = `${plural(lc.length, 'colección', 'colecciones')} y ${plural(ll.length, 'libro', 'libros')}` + (hay ? ' con esos filtros.' : '. El recuento de cada colección es propio y no todas se han contado igual: la ficha dice cómo.'); c.quitar.hidden = !hay;
    const op = (id, valor, todas) => { const s0 = $('#' + id); vaciar(s0).append(...todas.map(o => h('option', {value: o[0], text: o[1]}))); s0.value = valor; }, nn = (salvo, f, g) => C().filter(x => deC(x, salvo) && f(x)).length + L().filter(p => deL(p, salvo) && g(p)).length;
    op('col-l', F.l, [['', 'Todas']].concat(COLS.map(k => [k, lengua(k), nn('l', x => x.lenguas.includes(k), p => p.idioma === k)]).filter(x => x[2]).map(x => [x[0], `${x[1]} (${x[2]})`]))); op('col-orden', F.orden, [['', 'Todos']].concat(ASE.datos.portada.ordenes.map(o => [o.n, o.corto, nn('orden', x => x.ambitos.includes(o.n), p => p.ords.includes(o.n))]).filter(x => x[2]).map(x => [x[0], `${x[1]} (${x[2]})`])));
  }
  const fijar = q => { Object.assign(F, q); pintar(); };
  function abrirDe(p) { const k = p && p.join('-'), x = k && C().find(y => y.id === k), l = k && L().find(y => y.libro.id === k); if (x) setTimeout(() => ASE.abrirColeccion(x), 80); else if (l) setTimeout(() => abrirPieza(l), 80); }
  ASE.registrar('colecciones', {
    montar(v, p) {
      F = {q: '', l: '', orden: '', ...(ASE.estado.colecciones || {})}; let reloj; c = {cols: h('div', {class: 'ser__g'}), libros: h('div'), n: h('p', {class: 'nota', role: 'status'}), quitar: h('button', {type: 'button', class: 'boton boton--llano', text: 'Quitar filtros', onclick: () => { $('#col-q').value = ''; fijar({q: '', l: '', orden: ''}); }})};
      const q = h('input', {type: 'search', id: 'col-q', placeholder: 'Título, autoría o editorial', value: F.q}); q.addEventListener('input', () => { clearTimeout(reloj); reloj = setTimeout(() => fijar({q: q.value.trim()}), 160); });
      const campo = (id, r, alCambiar) => h('div', {class: 'campo'}, h('label', {for: id, text: r}), h('select', {id, onchange: e => alCambiar(e.target.value)})), nl = new Set(L().map(x => x.idioma)).size, val = C().filter(x => x.revisada).length + L().filter(x => x.libro.validada).length;
      poner(v, [h('header', {class: 'testa'}, h('div', {class: 'cont testa__c'}, h('h1', {text: 'Libros y colecciones'}), h('p', {text: `${C().length} colecciones que un programa mira cada día, por si sale un volumen nuevo, y ${L().length} libros comprobados en catálogo, en ${nl} lenguas.`}))),
        h('div', {class: 'cont cuerpo'}, h('div', {class: 'lim'}, h('p', null, h('b', {text: 'Qué hay y qué no. '}), 'Colecciones académicas con dirección o comité a la vista y volúmenes recientes, y libros con ISBN que constan en los registros que enlaza su ficha. No es una lista completa: quedan editoriales por recorrer. Todo lo que entra cada día está en ', h('a', {href: '#archivo-libros', text: 'Libros'}), '.'),
          h('p', null, h('b', {text: 'Cómo leerlo. '}), `Un modelo de lenguaje ha redactado las fichas a partir de la página de cada editorial y de los catálogos. La última es del ${fechaLarga([D().comprobado].concat(L().map(x => x.libro.comprobada || '')).sort().pop())}. ${val ? `La dirección ha validado ${val} de ${C().length + L().length}.` : 'La dirección todavía no las ha revisado.'}`), ASE.sitioPublico ? null : h('p', null, h('b', {text: 'Copia privada. '}), `Los volúmenes son de la última lectura guardada aquí, del ${fechaLarga(C().map(x => x.lectura).sort().pop())}. Los que se renuevan cada día están en la `, h('a', {href: 'https://www.ase.es/#colecciones', rel: 'noopener', text: 'web pública'}), '.')),
          recientes(), h('div', {class: 'ser__h'}, h('div', {class: 'campo'}, h('label', {for: 'col-q', text: 'Buscar'}), q), campo('col-l', 'Lengua', x => fijar({l: x})), campo('col-orden', 'Ámbito', x => fijar({orden: x}))), h('div', {class: 'lec__li0'}, c.n, c.quitar), c.cols,
          pieDato({fuente: h('p', null, h('b', {text: 'Cómo se actualiza. '}), 'Los volúmenes se leen solos, en la página de la editorial o en Crossref. Uno nuevo entra en el archivo diario si su título o su presentación tratan de la IA.'), notas: ['El CSV recoge las colecciones que estés viendo.'], nombre: 'colecciones-ia-sociedad', numericas: 99, datos: csvC}),
          h('section', {id: 'c-libros'}, h('div', {class: 'sec__t'}, h('h2', {text: 'Libros comprobados'}), h('p', {text: 'Elegidos para llenar huecos: ámbitos con pocos libros y lenguas distintas del inglés. Cada semana se suman los que cumplen. Pulsa una portada para ver de qué trata el libro, quién lo publica y con qué garantías. Las portadas las compone el observatorio, salvo cuando la licencia permite enseñar la original.'})), c.libros),
          pieDato({fuente: h('p', null, h('b', {text: 'Cómo se eligen. '}), 'La IA ha de ser su objeto, con una pregunta social, y la editorial, académica. Se comprueban el ISBN, el DOI y el registro en catálogos.'), notas: ['El CSV recoge los libros que estés viendo.'], nombre: 'libros-comprobados-ia-sociedad', numericas: 99, datos: csvL}), tablaLagunas())]);
      pintar(); abrirDe(p);
    },
    entrar(p) { pintar(); abrirDe(p); }
  });
})();
