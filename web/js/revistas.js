'use strict';
/* Revistas: la lista que un programa lee cada día, con la parte de lo que publica cada una que trata de la IA.
   La lista está en ingesta/fuentes.json y las fichas, en datos/base/revistas.json; el resto lo calcula construir.py. */
(() => {
  const D = () => ASE.datos.revistas, L = () => D().revistas;
  let F, c = {};
  const serie = l => l.length > 1 ? l.slice(0, -1).join(', ') + (/^h?i/i.test(l[l.length - 1]) ? ' e ' : ' y ') + l[l.length - 1] : l[0] || '', lenguas = r => serie(r.lenguas.map(x => LENGUAS_N[x].toLowerCase())), temas = r => serie((r.ambitos || []).map(n => minus(ORDEN(n).corto)));
  const parte = r => r.indice ? r.indice[0] / r.indice[1] * 100 : -1, pc = r => r.indice ? num(parte(r), parte(r) < 1 ? 1 : 0) + '%' : 'Sin medir', comun = () => num(D().conjunto[0] / D().conjunto[1] * 100, 0);
  const desde = r => plural(r.callada, 'día', 'días');
  const pasa = (r, salvo) => (salvo === 'lengua' || !F.lengua || r.lenguas.includes(F.lengua)) && (salvo === 'orden' || !F.orden || (r.ambitos || []).includes(+F.orden)) && (!F.q || casanTodas(norm([r.n, r.issn, r.editorial, r.pais, r.alcance, temas(r)].join(' ')), palabras(F.q)));
  const ORDENES = {ia: ['La parte sobre IA', (a, b) => parte(b) - parte(a)], fecha: ['El último artículo', (a, b) => b.ultimo.localeCompare(a.ultimo)], archivo: ['Lo que han dado al archivo', (a, b) => b.archivo - a.archivo || parte(b) - parte(a)], nombre: ['El nombre', (a, b) => a.n.localeCompare(b.n, 'es')]};

  ASE.abrirRevista = r => {
    const dl = h('dl', {class: 'ficha-dl'}), par = (a, b) => { if (b) dl.append(h('dt', {text: a}), h('dd', null, b)); }, E = r.enlaces || {}, prueba = (t, u) => t ? [t + '. ', enlaceSeguro(u) ? h('a', {href: u, rel: 'noopener', text: 'Dónde consta'}) : null] : null;
    par('ISSN', r.issn); par('Lenguas', mayus(lenguas(r))); par('Ámbitos', (r.ambitos || []).map(n => ORDEN(n).largo).join('; ')); par('Último artículo', fechaLarga(r.ultimo) || 'Todavía no se ha visto ninguno'); par('Cómo se lee', r.vias.length > 1 ? 'En Crossref, por su ISSN, y en su propia web, porque Crossref no la tiene, la tiene tarde o la tiene sin resúmenes' : 'En Crossref, por su ISSN'); par('Aviso', r.fallan ? `Hace más de dos días que no responde ${r.fallan.join(' ni ')}.` : '');
    par('Revisión por pares', prueba(r.revision, E.revision)); par('Acreditación', prueba((r.acreditacion || '').replace(/ \(alta ([\d-]{10})\)/g, (_, f) => ', desde el ' + fechaLarga(f)), E.acreditacion));
    abrirPanel(r.n, [r.editorial ? h('p', {class: 'ficha-quien', text: `${r.editorial} (${r.pais})`}) : null,
      r.callada ? h('p', {class: 'critica'}, h('b', {text: 'Calla más de lo normal. '}), `No se ve ningún artículo nuevo desde hace ${desde(r)}. Puede que se haya detenido o que ya no registre lo que publica.`) : null,
      r.alcance ? h('div', {class: 'ser__p'}, h('h3', {text: 'De qué se ocupa'}), h('p', null, r.alcance + ' ', enlaceSeguro(E.alcance) ? h('a', {href: E.alcance, rel: 'noopener', text: 'Dónde lo dice'}) : null)) : null,
      h('div', {class: 'ser__p'}, h('h3', {text: 'Cuánto trata de la IA'}), h('p', {text: r.indice ? `${miles(r.indice[0])} de los ${miles(r.indice[1])} artículos con resumen que ha publicado desde ${D().desde}: el ${pc(r)}. En el conjunto de las ciencias sociales es el ${comun()}%.` : ''}), r.nota ? h('p', {text: r.nota}) : null),
      h('p', {class: 'chips'}, h('a', {class: 'boton boton--lleno', href: r.url, rel: 'noopener', text: 'Abrir la revista'})), dl,
      h('div', null, h('h4', {text: 'Lo que ha dado al archivo'}), r.recientes.length ? h('ul', {class: 'met__r'}, r.recientes.slice(0, 8).map(p => h('li', null, h('a', {href: p.url, rel: 'noopener', lang: p.idioma, text: p.titulo}), h('span', {class: 'nota', text: `${/[.?!]$/.test(p.titulo) ? '' : '.'} Entró el ${fechaLarga(p.dia)}.`}))), r.archivo > 8 ? h('li', {class: 'nota', text: `Y ${miles(r.archivo - 8)} más.`}) : null) : h('p', {class: 'nota', text: 'Nada todavía. El archivo empieza el 1 de diciembre de 2026.'})),
      h('div', {class: 'lim'}, h('p', null, h('b', {text: 'De dónde sale esta ficha. '}), (r.comprobada ? `El tema, la revisión y la acreditación se comprobaron en las páginas enlazadas el ${fechaLarga(r.comprobada)}, con ayuda de un modelo de lenguaje. ` : 'Su tema, su revisión por pares y su acreditación están por comprobar. ') + (r.indice ? `El porcentaje y los ámbitos son una medida automática del ${fechaLarga(D().medido)}. ` : '') + (r.revisada ? `Validada por la dirección el ${fechaLarga(r.revisada)}.` : 'La dirección no ha revisado esta ficha.')))]);
  };
  const fila = r => h('tr', null,
    h('th', {scope: 'row'}, h('button', {type: 'button', onclick: () => ASE.abrirRevista(r), text: r.n}), h('span', {class: 'nota', text: (r.lenguas.length ? `En ${lenguas(r)}.` : '') + (r.ambitos ? ` Sobre todo, ${temas(r)}.` : '')})),
    h('td', null, h('div', {class: 'rev__ia'}, h('b', {text: pc(r)}), h('i', {'aria-hidden': 'true'}, h('i', {style: `width:${Math.max(parte(r), 0)}%`})), h('span', {class: 'nota', text: r.indice ? `${miles(r.indice[0])} de ${miles(r.indice[1])} artículos` : r.nota && /todavía/.test(r.nota) ? 'Añadida después de la última medida' : 'OpenAlex no los da como artículos'}))),
    h('td', {'data-r': 'Último artículo: '}, r.callada ? h('span', {class: 'ser__av', text: fechaLarga(r.ultimo) + '. Calla'}) : fechaLarga(r.ultimo) || 'Sin dato'),
    h('td', {class: 'n', 'data-r': 'En el archivo: ', text: miles(r.archivo)}));
  const csv = () => ({cab: ['Revista', 'ISSN', 'Dirección', 'Artículos sobre IA', 'Artículos con resumen', 'Porcentaje', 'Medido', 'Lenguas', 'Órdenes sociales', 'Último artículo', 'Se lee en', 'Piezas en el archivo', 'Editorial', 'País', 'Tema', 'Revisión por pares', 'Acreditación', 'Comprobada', 'Nota'],
    filas: L().filter(r => pasa(r)).map(r => [r.n, r.issn, r.url, r.indice ? String(r.indice[0]) : '', r.indice ? String(r.indice[1]) : '', r.indice ? num(parte(r), 1) : '', D().medido, r.lenguas.join(', '), (r.ambitos || []).join(', '), r.ultimo, r.vias.join(' y '), String(r.archivo), r.editorial, r.pais, r.alcance, r.revision, r.acreditacion, r.comprobada, r.nota])});
  function pintar() {
    ASE.estado.revistas = F; const l = L().filter(r => pasa(r)).sort(ORDENES[F.por][1]), cuenta = (campo, f) => L().filter(r => pasa(r, campo) && f(r)).length;
    vaciar(c.cuerpo).append(...l.map(fila)); c.tabla.hidden = !l.length; c.nada.hidden = !!l.length; c.quitar.hidden = !(F.q || F.lengua || F.orden); c.n.textContent = plural(l.length, 'revista', 'revistas') + (l.length < L().length ? ' de ' + L().length : '') + '.';
    const op = (id, valor, todas) => { const s = $('#' + id); vaciar(s).append(...todas.map(o => h('option', {value: o[0], text: o[1]}))); s.value = valor; };
    op('rev-lengua', F.lengua, [['', 'Todas']].concat(Object.keys(LENGUAS_N).map(x => [x, `${LENGUAS_N[x]} (${cuenta('lengua', r => r.lenguas.includes(x))})`, cuenta('lengua', r => r.lenguas.includes(x))]).filter(x => x[2])));
    op('rev-orden', F.orden, [['', 'Todos']].concat(ASE.datos.portada.ordenes.map(o => [o.n, `${o.corto} (${cuenta('orden', r => (r.ambitos || []).includes(o.n))})`, cuenta('orden', r => (r.ambitos || []).includes(o.n))]).filter(x => x[2])));
  }
  const fijar = q => { Object.assign(F, q); pintar(); };
  function callan() {
    const l = L().filter(r => r.callada); if (!l.length) return null;
    return h('section', null, h('div', {class: 'sec__t'}, h('h2', {text: 'Las que callan'}), h('p', {text: 'Llevan sin artículos nuevos más tiempo del que es normal en ellas. Puede que se hayan detenido o que ya no registren lo que publican.'})), h('ul', {class: 'ser__c'}, l.map(r => h('li', null, h('span', {text: 'Desde el ' + fechaLarga(r.ultimo)}), h('button', {type: 'button', onclick: () => ASE.abrirRevista(r), text: `${r.n}, ${desde(r)} sin artículos nuevos`})))));
  }
  function abrirDe(p) { const r = p && p.length && L().find(x => x.issn.toLowerCase() === p.join('-').toLowerCase()); if (r) setTimeout(() => ASE.abrirRevista(r), 80); }
  ASE.registrar('revistas', {
    montar(v, p) {
      F = {q: '', lengua: '', orden: '', por: 'ia', ...(ASE.estado.revistas || {})}; let reloj;
      c = {cuerpo: h('tbody'), n: h('p', {class: 'nota', role: 'status'}), nada: h('p', {class: 'vacio', hidden: true}, h('b', {text: 'Ninguna revista cumple esos filtros.'}), 'Quita uno, o busca en los artículos: allí entran también otras revistas.'), quitar: h('button', {type: 'button', class: 'boton boton--llano', text: 'Quitar filtros', onclick: () => { $('#rev-q').value = ''; fijar({q: '', lengua: '', orden: ''}); }})};
      c.tabla = h('table', {class: 'rev'}, h('caption', {class: 'oculto', text: 'Revistas que se leen cada día'}), h('thead', null, h('tr', null, h('th', {scope: 'col', text: 'Revista'}), h('th', {scope: 'col', text: 'Qué parte trata de la IA'}), h('th', {scope: 'col', text: 'Último artículo'}), h('th', {scope: 'col', class: 'n', text: 'En el archivo'}))), c.cuerpo);
      const q = h('input', {type: 'search', id: 'rev-q', placeholder: 'Nombre, ISSN o tema', value: F.q}); q.addEventListener('input', () => { clearTimeout(reloj); reloj = setTimeout(() => fijar({q: q.value.trim()}), 160); });
      const campo = (id, r, alCambiar) => h('div', {class: 'campo'}, h('label', {for: id, text: r}), h('select', {id, onchange: e => alCambiar(e.target.value)}));
      poner(v, [h('header', {class: 'testa testa--noche'}, h('div', {class: 'cont testa__c'}, h('h1', {text: 'Revistas'}), h('p', {text: `${L().length} revistas y actas de congresos que un programa lee cada día. Aquí se ve qué parte de lo que publica cada una trata de la IA y cuándo sacó su último artículo.`}))),
        h('div', {class: 'cont cuerpo'}, h('div', {class: 'lim'}, h('p', null, h('b', {text: 'Qué mide el porcentaje. '}), `De los artículos con resumen que ha publicado cada revista desde ${D().desde}, cuántos tratan de la IA desde una mirada social, según OpenAlex. En el conjunto de las ciencias sociales es el ${comun()}%.`), h('p', null, h('b', {text: 'Qué no mide. '}), 'No es una nota de calidad. Un porcentaje bajo solo dice que la IA es uno de los muchos temas de esa revista.'), h('p', null, h('b', {text: 'Cómo leerlo. '}), `La lista la decide la dirección. La medida es automática, del ${fechaLarga(D().medido)}, y se queda algo corta, porque no cuenta los resúmenes que solo usan siglas.`)),
          callan(), h('div', {class: 'rev__h'}, h('div', {class: 'campo'}, h('label', {for: 'rev-q', text: 'Buscar'}), q), campo('rev-lengua', 'Lengua', x => fijar({lengua: x})), campo('rev-orden', 'Ámbito', x => fijar({orden: x})), desplegable({rotulo: 'Ordenar por', opciones: Object.keys(ORDENES).map(k => [k, ORDENES[k][0]]), valor: F.por, alCambiar: x => fijar({por: x})})), h('div', {class: 'lec__li0'}, c.n, c.quitar), c.tabla, c.nada,
          pieDato({fuente: h('p', null, h('b', {text: 'Fuente. '}), 'OpenAlex para la medida. Crossref y la web de cada revista para el último artículo, que se mira varias veces al día.'), notas: ['«En el archivo» cuenta los artículos que han entrado en esta web desde el 1 de diciembre de 2026.', h('span', null, 'Si falta una revista, ', h('a', {href: 'https://github.com/jsprados/ase/issues/new', rel: 'noopener', text: 'proponla en el repositorio público'}), '.')], nombre: 'revistas-ia', numericas: 99, datos: csv}))]);
      pintar(); abrirDe(p);
    },
    entrar(p) { pintar(); abrirDe(p); }
  });
})();
