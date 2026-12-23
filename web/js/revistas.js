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
    const quien = `${r.editorial} (${r.pais})`; traducir.propio(quien);
    abrirPanel(r.n, [r.editorial ? h('p', {class: 'ficha-quien', text: quien}) : null,
      r.callada ? h('p', {class: 'critica'}, h('b', {text: 'Calla más de lo normal. '}), `No se ve ningún artículo nuevo desde hace ${desde(r)}. Puede que se haya detenido o que ya no registre lo que publica.`) : null,
      r.alcance ? h('div', {class: 'ser__p'}, h('h3', {text: 'De qué se ocupa'}), h('p', null, r.alcance + ' ', enlaceSeguro(E.alcance) ? h('a', {href: E.alcance, rel: 'noopener', text: 'Dónde lo dice'}) : null)) : null,
      h('div', {class: 'ser__p'}, h('h3', {text: 'Cuánto trata de la IA'}), h('p', {text: r.indice ? `${miles(r.indice[0])} de los ${miles(r.indice[1])} artículos con resumen que ha publicado desde ${D().desde}: el ${pc(r)}. En el conjunto de las ciencias sociales es el ${comun()}%.` : ''}), r.nota ? h('p', {text: r.nota}) : null),
      h('p', {class: 'chips'}, h('a', {class: 'boton boton--lleno', href: r.url, rel: 'noopener', text: 'Abrir la revista'})), dl,
      h('div', null, h('h4', {text: 'Lo que ha dado al archivo'}), r.recientes.length ? h('ul', {class: 'met__r'}, r.recientes.slice(0, 8).map(p => h('li', null, h('a', {href: p.url, rel: 'noopener', lang: p.idioma, text: p.titulo}), h('span', {class: 'nota', text: `${/[.?!]$/.test(p.titulo) ? '' : '.'} Entró el ${fechaLarga(p.dia)}.`}))), r.archivo > 8 ? h('li', {class: 'nota', text: `Y ${miles(r.archivo - 8)} más.`}) : null) : h('p', {class: 'nota', text: 'Nada todavía. El archivo empieza el 1 de diciembre de 2026.'})),
      h('div', {class: 'lim'}, h('p', null, h('b', {text: 'De dónde sale esta ficha. '}), (r.comprobada ? `El tema, la revisión y la acreditación se comprobaron en las páginas enlazadas el ${fechaLarga(r.comprobada)}, con ayuda de un modelo de lenguaje. ` : 'Su tema, su revisión por pares y su acreditación están por comprobar. ') + (r.indice ? `El porcentaje y los ámbitos son una medida automática del ${fechaLarga(D().medido)}. ` : '') + (r.revisada ? `Validada por la dirección el ${fechaLarga(r.revisada)}.` : 'La dirección no ha revisado esta ficha.')))]);
  };
  /* ---------- el gráfico: cada círculo, una revista ---------- */
  const CARRILES = [['En español y otras lenguas', '#e9ad3c', r => r.lenguas.some(x => x !== 'en')], ['Solo en inglés', '#7c90f2', r => !r.lenguas.some(x => x !== 'en')]], AIRE = 2;
  const apodo = r => r.n.split(/: |\. /)[0].replace(/ \([^)]*\)$/, ''), dato = r => `${r.n}\n${pc(r)} de sus artículos trata de la IA: ${miles(r.indice[0])} de ${miles(r.indice[1])}`;
  let discos = [];
  /* Coloca los círculos sin que se pisen: primero los grandes, y cada uno lo más cerca posible del centro de su carril. */
  function enjambre(l, X, radio) {
    const ya = [];
    l.map(r => ({r, x: X(parte(r)), q: radio(r.indice[0])})).sort((a, b) => b.q - a.q || a.x - b.x).forEach(p => {
      const cerca = ya.filter(o => Math.abs(o.x - p.x) < o.q + p.q + AIRE), ys = [0], cabe = y => cerca.every(o => (o.x - p.x) ** 2 + (o.y - y) ** 2 >= (o.q + p.q + AIRE) ** 2 - .01);
      cerca.forEach(o => { const dy = Math.sqrt(Math.max(0, (o.q + p.q + AIRE) ** 2 - (o.x - p.x) ** 2)); ys.push(o.y + dy, o.y - dy); });
      p.y = ys.filter(cabe).sort((a, b) => Math.abs(a) - Math.abs(b))[0]; ya.push(p);
    });
    return ya;
  }
  /* Pone nombre a unas pocas revistas, las que más tratan de la IA y las que más publican sobre ella, solo donde se ve sin duda de quién es. */
  function rotular(ps, W, tope) {
    const por = f => [...ps].sort(f), orden = [], a = por((p, q) => parte(q.r) - parte(p.r)), b = por((p, q) => q.r.indice[0] - p.r.indice[0]), cajas = []; a.forEach((p, i) => { [p, b[i]].forEach(x => { if (!orden.includes(x)) orden.push(x); }); });
    const libre = (c, de, hueco) => c[0] >= 0 && c[2] <= W && ps.every(p => p === de || Math.hypot(p.x - limitar(p.x, c[0], c[2]), p.y - limitar(p.y, c[1], c[3])) >= p.q + hueco) && cajas.every(k => c[2] + 14 < k[0] || c[0] - 14 > k[2] || c[3] < k[1] || c[1] > k[3]);
    for (const p of orden) {
      if (cajas.length >= tope) break; const t = apodo(p.r), w = anchoTexto(t, 13.5, 550); if (t.length > 32) continue;
      const caja = (x, y, an, guia) => ({x, y, an, guia, c: an === 'start' ? [x, y - 8, x + w, y + 8] : an === 'end' ? [x - w, y - 8, x, y + 8] : [x - w / 2, y - 8, x + w / 2, y + 8]}), medio = limitar(p.x, w / 2, W - w / 2), lejos = d => [caja(medio, p.y - p.q - d, 'middle', -1), caja(medio, p.y + p.q + d, 'middle', 1)];
      const despejada = o => ps.every(k => k === p || (k.y - p.y) * o.guia < 0 || Math.abs(k.x - p.x) >= k.q + 4); // la guía no cruza otro círculo
      const v = [caja(p.x + p.q + 6, p.y, 'start'), caja(p.x - p.q - 6, p.y, 'end'), caja(p.x, p.y - p.q - 11, 'middle'), caja(p.x, p.y + p.q + 11, 'middle')].find(o => libre(o.c, p, 13)) || lejos(24).concat(lejos(36)).find(o => libre(o.c, p, 5) && despejada(o));
      if (v) { cajas.push(v.c); p.rot = {t, ...v}; }
    }
    return cajas;
  }
  function dibujar(caja, W, entrada) {
    const l = L().filter(r => r.indice), max = Math.max(...l.map(r => r.indice[0])), tope = Math.max(60, Math.ceil(Math.max(...l.map(parte)) / 10) * 10), ancho = W >= 720, radio = n => Math.max(4, (ancho ? 27 : 17) * Math.sqrt(n / max)), X = v => 12 + v / tope * (W - 24);
    const media = D().conjunto[0] / D().conjunto[1] * 100, marcas = []; for (let v = 0; v <= tope; v += 20) marcas.push(v);
    let y = 34; const G = []; discos = [];
    CARRILES.forEach(([n, color, es]) => {
      const de = l.filter(es), ps = enjambre(de, X, radio), cajas = rotular(ps, W, ancho ? 6 : 3), alto = Math.min(...ps.map(p => p.y - p.q), ...cajas.map(c => c[1])), bajo = Math.max(...ps.map(p => p.y + p.q), ...cajas.map(c => c[3]));
      G.push(s('text', {class: 'rev__gt', x: 0, y: y + 14}, s('tspan', {class: 'rev__gn'}, n), s('tspan', {dx: 8}, plural(de.length, 'revista', 'revistas')))); const cy = y + 30 - alto; y = cy + bajo + (ancho ? 26 : 22);
      ps.sort((a, b) => a.x - b.x).forEach(p => { p.cy = cy + p.y; p.e = s('circle', {class: 'rev__c', cx: p.x.toFixed(1), cy: p.cy.toFixed(1), r: p.q.toFixed(1), fill: color, role: 'button', tabindex: -1, 'aria-label': dato(p.r).replace('\n', '. '), 'data-t': dato(p.r), style: entrada ? `animation:rev-brota .5s ${Math.round(p.x / W * 520)}ms both` : null, onclick: () => ASE.abrirRevista(p.r)}); G.push(p.e); if (p.rot) { if (p.rot.guia) G.push(s('line', {class: 'rev__gg', x1: p.x, x2: p.x, y1: p.cy + p.q * p.rot.guia, y2: cy + p.rot.y - 9 * p.rot.guia})); p.t = s('text', {class: 'rev__gr', x: p.rot.x.toFixed(1), y: (cy + p.rot.y).toFixed(1), dy: '.34em', 'text-anchor': p.rot.an}, p.rot.t); G.push(p.t); } discos.push(p); });
    });
    const fin = y, eje = marcas.map(v => [s('line', {class: 'rev__gl', x1: X(v), x2: X(v), y1: 28, y2: fin}), s('text', {class: 'rev__ge', x: X(v), y: fin + 18, 'text-anchor': v ? 'middle' : 'start', dx: v ? 0 : -12}, v + '%')]);
    const svg = s('svg', {viewBox: `0 0 ${W} ${fin + 24}`, width: W, height: fin + 24, role: 'group', 'aria-label': 'Parte de los artículos de cada revista que trata de la IA. Con las flechas se pasa de una revista a otra. Los mismos datos están en la tabla.'}, eje,
      s('line', {class: 'rev__gm', x1: X(media), x2: X(media), y1: 22, y2: fin}), s('text', {class: 'rev__ge', x: X(media) - 4, y: 14}, `${comun()}%, el conjunto de las ciencias sociales`), s('rect', {width: W, height: fin, fill: 'transparent'}), G);
    /* El puntero no tiene que acertar: vale el círculo más cercano. */
    const cerca = e => { const b = svg.getBoundingClientRect(), x = (e.clientX - b.left) * W / b.width, yy = (e.clientY - b.top) * W / b.width; let m = null, d = 16; discos.forEach(p => { const k = Math.hypot(p.x - x, p.cy - yy) - p.q; if (k < d) { d = k; m = p; } }); return m; };
    let viva = null; const poneViva = p => { if (viva === p) return; if (viva) viva.e.classList.remove('viva'); viva = p; if (p) p.e.classList.add('viva'); svg.style.cursor = p ? 'pointer' : ''; };
    svg.addEventListener('pointermove', e => { if (e.pointerType !== 'mouse') return; const p = cerca(e); poneViva(p); if (p) verTip(dato(p.r), e.clientX, e.clientY); else ocultarTip(); }); svg.addEventListener('pointerleave', () => { poneViva(null); ocultarTip(); });
    svg.addEventListener('click', e => { if (e.target.closest('.rev__c')) return; const p = cerca(e); if (p) ASE.abrirRevista(p.r); });
    svg.addEventListener('keydown', e => { // una sola parada de tabulador; dentro, las flechas
      const i = discos.findIndex(p => p.e === document.activeElement); if (i < 0) return; const j = {ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: discos.length - 1}[e.key], otro = /^Arrow(Up|Down)$/.test(e.key) ? discos.filter(p => p.cy !== discos[i].cy && (e.key === 'ArrowDown') === (p.cy > discos[i].cy)).sort((a, b) => Math.hypot(a.x - discos[i].x, a.cy - discos[i].cy) - Math.hypot(b.x - discos[i].x, b.cy - discos[i].cy))[0] : discos[j]; if (!otro) return;
      e.preventDefault(); discos[i].e.setAttribute('tabindex', -1); otro.e.setAttribute('tabindex', 0); otro.e.focus();
    });
    if (discos.length) discos[discos.length - 1].e.setAttribute('tabindex', 0); vaciar(caja).append(svg); encender();
    vaciar($('.rev__gk', caja.parentNode)).append(h('span', {text: 'Artículos sobre IA:'}), ...[10, 100, 400].filter(x => x <= max).map(x => { const q = radio(x), d = 2 * q + 2; return h('span', null, s('svg', {viewBox: `0 0 ${d} ${d}`, width: d, height: d, 'aria-hidden': 'true'}, s('circle', {cx: q + 1, cy: q + 1, r: q, fill: 'none', stroke: 'currentColor', 'stroke-width': 1.5})), String(x)); }));
  }
  /* Los filtros de la tabla apagan en el gráfico las revistas que no cumplen. */
  const encender = () => discos.forEach(p => { const no = !pasa(p.r); p.e.classList.toggle('fuera', no); if (p.t) p.t.classList.toggle('fuera', no); });
  function figura() {
    const l = L().filter(r => r.indice), suma = c => l.filter(CARRILES[c][2]).reduce((a, r) => a + r.indice[0], 0), n = c => l.filter(CARRILES[c][2]).length, caja = h('div', {class: 'rev__gc'});
    let primera = true; alRedimensionar(caja, w => { dibujar(caja, w, primera && !quieto()); primera = false; });
    return h('figure', {class: 'rev__g'}, h('figcaption', null, h('div', null, h('h2', {text: 'Cuánto hablan de la IA'}), h('p', {text: 'Cada círculo es una revista. Más a la derecha, mayor es la parte de sus artículos que trata de la IA. Más grande, más artículos sobre IA ha publicado. Pulsa uno para abrir su ficha.'})),
      h('div', null, h('p', {text: `Las ${n(0)} que publican en español y otras lenguas suman ${miles(suma(0))} artículos sobre IA desde ${D().desde}. Las ${n(1)} que solo publican en inglés, ${miles(suma(1))}.`}),
        h('p', {class: 'rev__gk'}))), caja);
  }
  /* Lo que acaba de entrar en el archivo: uno por revista, para que una no ocupe todo el sitio. */
  function ultimos() {
    const ya = new Set(), l = L().flatMap(r => r.recientes.map(p => ({...p, r}))).sort((a, b) => b.dia.localeCompare(a.dia) || String(b.fecha).localeCompare(String(a.fecha))).filter(p => !ya.has(p.r.issn) && ya.add(p.r.issn)).slice(0, 6); if (l.length < 3) return null;
    const hoy = new Date().toLocaleDateString('sv-SE', {timeZone: 'Europe/Madrid'}), dia = f => fechaLarga(f).replace(f.slice(0, 4) === hoy.slice(0, 4) ? / de \d{4}$/ : /^$/, '');
    return h('section', null, h('div', {class: 'sec__t'}, h('h2', {text: 'Lo último sobre IA en estas revistas'}), h('p', null, 'Los elige un programa por palabras clave, sin que nadie los revise. ', h('a', {href: '#archivo-articulos', text: 'Ver todos los artículos'}))),
      h('ul', {class: 'brev'}, l.map(p => h('li', null, h('p', {class: 'que'}, h('span', {text: apodo(p.r)}), h('span', {text: LENGUAS_N[p.idioma] ? 'En ' + LENGUAS_N[p.idioma].toLowerCase() : ''})), h('h3', null, h('a', {href: p.url, rel: 'noopener', lang: p.idioma, text: p.titulo})), h('p', {class: 'deq', text: (/^\d{4}-\d\d-\d\d$/.test(p.fecha) ? `Publicado el ${dia(p.fecha)}. ` : '') + (p.dia === hoy ? 'Entró hoy.' : p.dia === p.fecha ? '' : `Entró el ${dia(p.dia)}.`)})))));
  }
  const TOPE = 20;
  const fila = r => h('tr', null,
    h('th', {scope: 'row'}, h('button', {type: 'button', onclick: () => ASE.abrirRevista(r), text: r.n}), h('span', {class: 'nota', text: (r.lenguas.length ? `En ${lenguas(r)}.` : '') + (r.ambitos ? ` Sobre todo, ${temas(r)}.` : '')})),
    h('td', null, h('div', {class: 'rev__ia'}, h('b', {text: pc(r)}), h('i', {'aria-hidden': 'true'}, h('i', {style: `width:${Math.max(parte(r), 0)}%`})), h('span', {class: 'nota', text: r.indice ? `${miles(r.indice[0])} de ${miles(r.indice[1])} artículos` : r.nota && /todavía/.test(r.nota) ? 'Añadida después de la última medida' : 'OpenAlex no los da como artículos'}))),
    h('td', {'data-r': 'Último artículo: '}, r.callada ? h('span', {class: 'ser__av', text: fechaLarga(r.ultimo) + '. Calla'}) : fechaLarga(r.ultimo) || 'Sin dato'),
    h('td', {class: 'n', 'data-r': 'En el archivo: ', text: miles(r.archivo)}));
  const csv = () => ({cab: ['Revista', 'ISSN', 'Dirección', 'Artículos sobre IA', 'Artículos con resumen', 'Porcentaje', 'Medido', 'Lenguas', 'Órdenes sociales', 'Último artículo', 'Se lee en', 'Piezas en el archivo', 'Editorial', 'País', 'Tema', 'Revisión por pares', 'Acreditación', 'Comprobada', 'Nota'],
    filas: L().filter(r => pasa(r)).map(r => [r.n, r.issn, r.url, r.indice ? String(r.indice[0]) : '', r.indice ? String(r.indice[1]) : '', r.indice ? num(parte(r), 1) : '', D().medido, r.lenguas.join(', '), (r.ambitos || []).join(', '), r.ultimo, r.vias.join(' y '), String(r.archivo), r.editorial, r.pais, r.alcance, r.revision, r.acreditacion, r.comprobada, r.nota])});
  function pintar() {
    ASE.estado.revistas = F; const l = L().filter(r => pasa(r)).sort(ORDENES[F.por][1]), cuenta = (campo, f) => L().filter(r => pasa(r, campo) && f(r)).length;
    const ver = l.length <= TOPE + 5 ? l.length : TOPE; vaciar(c.cuerpo).append(...l.slice(0, ver).map(fila)); c.mas.hidden = ver === l.length; c.mas.textContent = `Ver las ${l.length - ver} restantes`; c.mas.onclick = () => { c.cuerpo.append(...l.slice(ver).map(fila)); c.mas.hidden = true; $('button', c.cuerpo.children[ver]).focus(); }; encender(); c.tabla.hidden = !l.length; c.nada.hidden = !!l.length; c.quitar.hidden = !(F.q || F.lengua || F.orden); c.n.textContent = plural(l.length, 'revista', 'revistas') + (l.length < L().length ? ' de ' + L().length : '') + '.';
    const op = (id, valor, todas) => { const s = $('#' + id); vaciar(s).append(...todas.map(o => h('option', {value: o[0], text: o[1]}))); s.value = valor; };
    op('rev-lengua', F.lengua, [['', 'Todas']].concat(Object.keys(LENGUAS_N).map(x => [x, `${LENGUAS_N[x]} (${cuenta('lengua', r => r.lenguas.includes(x))})`, cuenta('lengua', r => r.lenguas.includes(x))]).filter(x => x[2])));
    op('rev-orden', F.orden, [['', 'Todos']].concat(ASE.datos.portada.ordenes.map(o => [o.n, `${o.corto} (${cuenta('orden', r => (r.ambitos || []).includes(o.n))})`, cuenta('orden', r => (r.ambitos || []).includes(o.n))]).filter(x => x[2])));
  }
  const fijar = q => { Object.assign(F, q); pintar(); };
  function callan() {
    const l = L().filter(r => r.callada); if (!l.length) return null;
    return h('p', {class: 'rev__av'}, h('b', {text: l.length === 1 ? 'Una revista calla más de lo normal. ' : `${l.length} revistas callan más de lo normal. `}), l.map((r, i) => [i ? ', ' : '', h('button', {type: 'button', onclick: () => ASE.abrirRevista(r), text: r.n}), ` (${desde(r)} sin artículos nuevos)`]), '. Puede que se hayan detenido o que ya no registren lo que publican.');
  }
  function abrirDe(p) { const r = p && p.length && L().find(x => x.issn.toLowerCase() === p.join('-').toLowerCase()); if (r) setTimeout(() => ASE.abrirRevista(r), 80); }
  ASE.registrar('revistas', {
    montar(v, p) {
      F = {q: '', lengua: '', orden: '', por: 'ia', ...(ASE.estado.revistas || {})}; let reloj;
      c = {cuerpo: h('tbody'), mas: h('button', {type: 'button', class: 'boton', style: 'justify-self:start'}), n: h('p', {class: 'nota', role: 'status'}), nada: h('p', {class: 'vacio', hidden: true}, h('b', {text: 'Ninguna revista cumple esos filtros.'}), 'Quita uno, o busca en los artículos: allí entran también otras revistas.'), quitar: h('button', {type: 'button', class: 'boton boton--llano', text: 'Quitar filtros', onclick: () => { $('#rev-q').value = ''; fijar({q: '', lengua: '', orden: ''}); }})};
      c.tabla = h('table', {class: 'rev'}, h('caption', {class: 'oculto', text: 'Revistas que se leen cada día'}), h('thead', null, h('tr', null, h('th', {scope: 'col', text: 'Revista'}), h('th', {scope: 'col', text: 'Qué parte trata de la IA'}), h('th', {scope: 'col', text: 'Último artículo'}), h('th', {scope: 'col', class: 'n', text: 'En el archivo'}))), c.cuerpo);
      const q = h('input', {type: 'search', id: 'rev-q', placeholder: 'Nombre, ISSN o tema', value: F.q}); q.addEventListener('input', () => { clearTimeout(reloj); reloj = setTimeout(() => fijar({q: q.value.trim()}), 160); });
      const campo = (id, r, alCambiar) => h('div', {class: 'campo'}, h('label', {for: id, text: r}), h('select', {id, onchange: e => alCambiar(e.target.value)}));
      const sin = L().filter(r => !r.indice).length;
      poner(v, [h('header', {class: 'testa testa--noche'}, h('div', {class: 'cont testa__c'}, h('h1', {text: 'Revistas'}), h('p', {text: `${L().length} revistas y actas de congresos que un programa lee cada día. Aquí se ve qué parte de lo que publica cada una trata de la IA y cuándo sacó su último artículo.`})), h('div', {class: 'cont'}, figura())),
        h('div', {class: 'cont cuerpo'}, h('div', {class: 'lim'}, h('p', null, h('b', {text: 'Qué mide el porcentaje. '}), `De los artículos con resumen que ha publicado cada revista desde ${D().desde}, cuántos tratan de la IA desde una mirada social, según OpenAlex. En el conjunto de las ciencias sociales es el ${comun()}%.`), h('p', null, h('b', {text: 'Qué no mide. '}), 'No es una nota de calidad. Un porcentaje bajo solo dice que la IA es uno de los muchos temas de esa revista.'), h('p', null, h('b', {text: 'Cómo leerlo. '}), `La lista la decide la dirección. La medida es automática, del ${fechaLarga(D().medido)}, y se queda algo corta, porque no cuenta los resúmenes que solo usan siglas.${sin ? ` En el gráfico ${sin === 1 ? 'falta una revista' : 'faltan ' + sin}, sin medida.` : ''}`)),
          ultimos(), h('div', {class: 'sec__t', style: 'margin-bottom:0'}, h('h2', {text: 'Todas las revistas'}), h('p', {text: 'Pulsa el nombre de una para ver de qué se ocupa, qué revisión declara y dónde consta.'})), callan(), h('div', {class: 'rev__h'}, h('div', {class: 'campo'}, h('label', {for: 'rev-q', text: 'Buscar'}), q), campo('rev-lengua', 'Lengua', x => fijar({lengua: x})), campo('rev-orden', 'Ámbito', x => fijar({orden: x})), desplegable({rotulo: 'Ordenar por', opciones: Object.keys(ORDENES).map(k => [k, ORDENES[k][0]]), valor: F.por, alCambiar: x => fijar({por: x})})), h('div', {class: 'lec__li0'}, c.n, c.quitar), c.tabla, c.mas, c.nada,
          pieDato({fuente: h('p', null, h('b', {text: 'Fuente. '}), 'OpenAlex para la medida. Crossref y la web de cada revista para el último artículo, que se mira varias veces al día.'), notas: ['«En el archivo» cuenta los artículos que han entrado en esta web desde el 1 de diciembre de 2026.', h('span', null, 'Si falta una revista, ', h('a', {href: 'https://github.com/jsprados/ase/issues/new', rel: 'noopener', text: 'proponla en el repositorio público'}), '.')], nombre: 'revistas-ia', numericas: 99, datos: csv}))]);
      pintar(); abrirDe(p);
    },
    entrar(p) { pintar(); abrirDe(p); }
  });
})();
