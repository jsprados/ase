'use strict';
/* Portada: índice de instrumentos con vista previa, mesa de la semana, caminos por perfil y recuento. */
const V_ES = () => ASE.datos.personas.v.ES, EMP = () => ASE.datos.empresas;
function claves() {
  const P = V_ES(), E = EMP(), v = ASE.datos.personas.v, op = ASE.datos.opinion.preguntas.find(q => q.id === 'trabajo').r.total.p;
  const max = ASE.datos.personas.paises.filter(p => p[0] !== 'EU27_2020' && v[p[0]].IND_TOTAL && v[p[0]].IND_TOTAL[1] != null).sort((a, b) => v[b[0]].IND_TOTAL[1] - v[a[0]].IND_TOTAL[1])[0];
  const T = E.SEC[0][0], reg = E.CCAA.filter(c => !['ES63', 'ES64'].includes(c[0])).sort((a, b) => E.reg[b[0]][T].ANY - E.reg[a[0]][T].ANY)[0];
  return {'cien-personas': [Math.round(P.IND_TOTAL[1]) + ' de 100', 'usaron IA generativa en España en 2026'], meta: [pct(E.serie.ES.GE10[4], 0), 'de las empresas en España usa IA; en 2030 la UE quiere un 75% con nube, macrodatos o IA'], opinion: [pct(op[2], 0), 've más perjuicios que beneficios para el trabajo, entre quienes conocen estas herramientas'],
    cifras: ['33 u 89%', 'de las empresas, según a quién se pregunte'], europa: [pct(v[max[0]].IND_TOTAL[1], 0), 'de la población la usa en ' + max[1] + ', el valor más alto'], espana: [pct(E.reg[reg[0]][T].ANY, 0), 'de las empresas en ' + reg[1] + ', la comunidad con más uso'], reglamento: (() => { const p = proximoHito(); return [p.dias + ' días', 'para el próximo plazo, el ' + fechaLarga(p.f)]; })()};
}
function proximoHito() { const hoy = new Date(); hoy.setHours(0, 0, 0, 0); for (const x of ASE.datos.reglamento.hitos) { const [a, m, d] = x.f.split('-').map(Number), f = new Date(a, m - 1, d); if (f > hoy) return {f: x.f, t: x.t, dias: Math.round((f - hoy) / 864e5)}; } return {f: '2030-08-02', t: '', dias: 0}; }

/* ---------- vistas previas ---------- */
function previa(id) {
  const L = '#f5f6fb', O = '#161c4f', A = '#e9ad3c', E = EMP(), P = ASE.datos.personas, k = [], t = (x, y, c, tam, peso, q, an) => txt(x, y, c, FU, tam, peso, q, an);
  const svg = () => s('svg', {viewBox: '0 0 480 330', class: 'previa'}, k);
  if (id === 'cien-personas') {
    const n25 = Math.round(P.v.ES.IND_TOTAL[0]), n26 = Math.round(P.v.ES.IND_TOTAL[1]);
    asientos(240, 262, 92, 33).forEach((p, i) => k.push(s('g', {transform: `translate(${p.x.toFixed(1)} ${p.y.toFixed(1)}) scale(1.16)`, fill: i < n25 ? A : i < n26 ? '#fff' : '#c4624b'}, s('path', {d: 'M-7.6 9.6C-7.6 3.4-4.4 1.2 0 1.2S7.6 3.4 7.6 9.6Z'}), s('circle', {cy: -4.6, r: 4.7}))));
    k.push(t(26, 312, A, 16, 700, n25 + ' en 2025'), t(140, 312, '#fff', 16, 700, 'y ' + (n26 - n25) + ' más en 2026'));
  } else if (id === 'meta') {
    const X = a => 40 + (a - 2021) * 44, Y = v => 286 - v * 2.75, es = E.serie.ES.GE10, b = (lgt(es[4], 100) - lgt(es[1], 100)) / 3, f = a => inv(lgt(es[4], 100) + b * (a - 2026), 100);
    [25, 50, 75].forEach(v => k.push(s('line', {x1: 40, x2: 452, y1: Y(v), y2: Y(v), stroke: '#6470cc'}), t(34, Y(v) + 5, '#c9cdea', 14, 500, v, 'end')));
    k.push(s('line', {x1: 40, x2: 452, y1: Y(0), y2: Y(0), stroke: '#c9cdea'}), s('path', {d: 'M' + [...Array(37)].map((_, i) => 2026 + i / 9).map(a => X(a).toFixed(1) + ' ' + Y(f(a)).toFixed(1)).join('L'), fill: 'none', stroke: A, 'stroke-width': 4, 'stroke-dasharray': '2 9', 'stroke-linecap': 'round'}));
    k.push(s('path', {d: 'M' + E.anios.map((a, i) => X(a) + ' ' + Y(es[i])).join('L'), fill: 'none', stroke: L, 'stroke-width': 5, 'stroke-linejoin': 'round'}), s('circle', {cx: X(2026), cy: Y(es[4]), r: 8, fill: L}), s('circle', {cx: X(2030), cy: Y(75), r: 11, fill: 'none', stroke: A, 'stroke-width': 4}));
    ['2021', '2026', '2030'].forEach(a => k.push(t(X(+a), 310, '#c9cdea', 14, 500, a, 'middle'))); k.push(t(X(2030) - 18, Y(75) - 16, L, 16, 700, 'Meta', 'end'));
  } else if (id === 'opinion') {
    const q = ASE.datos.opinion.preguntas.find(x => x.id === 'trabajo'), r = q.r.total.p;
    q.o.forEach((o, i) => { const y = 52 + i * 88; k.push(s('rect', {x: 28, y: y + 14, width: 424, height: 36, fill: '#d39a2f', rx: 3}), s('rect', {x: 28, y: y + 14, width: 424 * r[i] / 60, height: 36, fill: O, rx: 3}), t(28, y, O, 17, 600, o), t(452, y, O, 19, 750, pct(r[i], 0), 'end')); });
  } else if (id === 'cifras') {
    const X = v => 30 + v * 4.2; k.push(s('rect', {x: 30, y: 196, width: 420, height: 8, fill: '#3b4696', rx: 4}));
    [0, 25, 50, 75, 100].forEach(v => k.push(t(X(v), 232, '#aab2ea', 14, 500, v, 'middle')));
    [[33, '#7c90f2', 'Eurostat', 78], [89, '#f0603f', 'McKinsey', 40]].forEach(([v, c, n, y]) => k.push(s('line', {x1: X(v), x2: X(v), y1: y + 30, y2: 200, stroke: c, 'stroke-width': 3}), s('circle', {cx: X(v), cy: 200, r: 11, fill: c}), t(X(v), y, L, 40, 750, v + '%', 'middle'), t(X(v), y + 22, '#c9cdea', 15, 500, n, 'middle')));
  } else if (id === 'europa') {
    const l = P.paises.filter(p => P.v[p[0]].IND_TOTAL && P.v[p[0]].IND_TOTAL[0] != null && P.v[p[0]].IND_TOTAL[1] != null).sort((a, b) => P.v[b[0]].IND_TOTAL[1] - P.v[a[0]].IND_TOTAL[1]), q = l.slice(0, 3).concat(l.filter(p => ['ES', 'EU27_2020'].includes(p[0])), l.slice(-2));
    q.forEach((p, i) => { const v = P.v[p[0]].IND_TOTAL, y = 38 + i * 42, X = z => 138 + z * 4.2, es = p[0] === 'ES'; k.push(t(126, y + 6, es ? A : L, 16, es ? 750 : 500, p[1], 'end'), s('line', {x1: X(v[0]), x2: X(v[1]), y1: y, y2: y, stroke: es ? A : '#8f9df5', 'stroke-width': 6, 'stroke-linecap': 'round'}), s('circle', {cx: X(v[0]), cy: y, r: 6, fill: '#2a37a6', stroke: es ? A : '#8f9df5', 'stroke-width': 3}), s('circle', {cx: X(v[1]), cy: y, r: 9, fill: es ? A : L})); });
  } else if (id === 'espana') {
    const T = E.SEC[0][0], m = Math.max(...E.CCAA.map(c => E.reg[c[0]][T].ANY));
    TESELAS.forEach(([c, x, y]) => { const v = E.reg[c][T].ANY, r = E.CCAA.find(z => z[0] === c); const osc = v / m > .7; k.push(s('g', {transform: `translate(${66 + x * 50} ${10 + y * 45})`}, s('rect', {width: 46, height: 41, rx: 3, fill: `color-mix(in oklab,#fff3dc ${Math.round((1 - v / m) * 100)}%,#e9ad3c)`}), t(23, 18, O, 12.5, 600, r[2], 'middle'), t(23, 34, O, 15, 750, num(v, 0), 'middle'))); });
  } else {
    const H0 = ASE.datos.reglamento.hitos, X = f => 34 + (anioDecimal(f) - 2024.5) / 6.2 * 412, hoy = ASE.ahora; k.push(s('line', {x1: 34, x2: 446, y1: 178, y2: 178, stroke: '#4c5ad0', 'stroke-width': 4}), s('line', {x1: 34, x2: 34 + (hoy - 2024.5) / 6.2 * 412, y1: 178, y2: 178, stroke: A, 'stroke-width': 6}));
    H0.forEach((x, i) => { const pas = anioDecimal(x.f) <= hoy; k.push(s('line', {x1: X(x.f), x2: X(x.f), y1: 178, y2: i % 2 ? 236 : 116, stroke: pas ? A : '#6470cc', 'stroke-width': 2}), s('circle', {cx: X(x.f), cy: 178, r: 9, fill: pas ? A : '#0d1240', stroke: pas ? A : '#8f9df5', 'stroke-width': 3})); });
    const n = H0.filter(x => anioDecimal(x.f) <= hoy).length; k.push(t(34, 62, L, 42, 750, n + ' de ' + H0.length), t(34, 88, '#c9cdea', 16, 500, 'plazos cumplidos')); [2025, 2027, 2029].forEach(a => k.push(t(34 + (a - 2024.5) / 6.2 * 412, 270, '#aab2ea', 14, 500, a, 'middle')));
  }
  return svg();
}
const lgt = (v, L) => Math.log(v / (L - v)), inv = (z, L) => L / (1 + Math.exp(-z));
/* Mapa de teselas: columna y fila de cada territorio. */
const TESELAS = [['ES11', 0, 0], ['ES12', 1, 0], ['ES13', 2, 0], ['ES21', 3, 0], ['ES22', 4, 0], ['ES41', 1, 1], ['ES23', 3, 1], ['ES24', 4, 1], ['ES51', 5, 1], ['ES30', 2, 2], ['ES42', 3, 2], ['ES52', 4, 2], ['ES53', 6, 2], ['ES43', 1, 3], ['ES61', 2, 3], ['ES62', 3, 3], ['ES63', 1, 5], ['ES64', 2, 5], ['ES70', 4, 5]];

function pintarInstrumentos() {
  const lista = vaciar($('#inst-lista')), pre = $('#inst-previa'), K = claves(); let act = '';
  const ver = i => { if (act === i.id) return; act = i.id; pre.className = 'inst__previa inst__previa--' + i.c; vaciar(pre).append(previa(i.id)); $$('a', lista).forEach(a => a.classList.toggle('viva', a.dataset.i === i.id)); };
  INSTR.forEach(i => {
    const a = h('a', {href: '#' + i.id, 'data-i': i.id}, h('span', {class: 'inst__q', text: i.q}), h('span', {class: 'inst__k'}, h('b', {text: K[i.id][0]}), h('small', {text: K[i.id][1]})));
    a.addEventListener('pointerenter', () => ver(i)); a.addEventListener('focus', () => ver(i)); lista.append(h('li', null, a));
  });
  ver(INSTR[0]);
}

/* ---------- mesa de la semana ---------- */
function rangoSemana(desde) {
  const [a, m, d] = desde.split('-').map(Number), i = new Date(Date.UTC(a, m - 1, d)), f = new Date(i.getTime() + 6 * 864e5), mm = i.getUTCMonth() === f.getUTCMonth(), aa = i.getUTCFullYear() === f.getUTCFullYear();
  return 'Del ' + i.getUTCDate() + (mm ? '' : ' de ' + MESES[i.getUTCMonth()]) + (aa ? '' : ' de ' + i.getUTCFullYear()) + ' al ' + f.getUTCDate() + ' de ' + MESES[f.getUTCMonth()] + ' de ' + f.getUTCFullYear();
}
/* De la biblioteca: tres obras por semana. Si no hay semana programada, la rotación sigue sola con lo publicable. */
function semanaDe(k) {
  const lunes = new Date(2026, 11, 7 + 7 * k), iso = lunes.getFullYear() + '-' + String(lunes.getMonth() + 1).padStart(2, '0') + '-' + String(lunes.getDate()).padStart(2, '0'), fija = ASE.datos.portada.semanas.find(x => x.desde === iso && !x.prevista);
  if (fija) return {desde: iso, obras: [fija.libro, fija.articulo, fija.tercero.clase === 'dato' ? null : fija.tercero.id].filter(Boolean)};
  const L = ASE.datos.biblioteca.obras.filter(o => o.pub !== false), de = (...c) => L.filter(o => c.includes(o.tipo)), toma = (l, i) => l.length ? l[((k * 7 + i) % l.length + l.length) % l.length].clave : null;
  return {desde: iso, obras: [toma(de('libro', 'capítulo'), 0), toma(de('artículo', 'preprint'), 3), toma(de('informe').length ? de('informe') : de('artículo'), 11)].filter(Boolean)};
}
function pintarMesa() {
  const caja = vaciar($('#s-mesa')), hoyK = Math.floor((new Date() - new Date(2026, 11, 7)) / 6048e5); let k = Math.max(0, hoyK);
  const fila = h('div', {class: 'mesa__f'}), rot = h('p', {class: 'mesa__r', 'aria-live': 'polite'}), ant = h('button', {class: 'boton', type: 'button', text: 'Semana anterior'}), sig = h('button', {class: 'boton', type: 'button', text: 'Semana siguiente'});
  const pinta = () => {
    const x = semanaDe(k); vaciar(fila); rot.textContent = rangoSemana(x.desde) + '.'; ant.disabled = k === 0; sig.disabled = k >= hoyK;
    x.obras.forEach(id => { const p = ASE.porId['obra-' + id]; if (p) fila.append(h('button', {class: 'pieza', type: 'button', onclick: () => abrirPieza(p)}, portadaDe(p), h('span', {class: 'pieza__r', text: CLASE_N[p.clase]}), h('b', {text: p.titulo}), h('span', {class: 'nota', text: p.firmaTxt + (p.sub ? '. ' + p.sub : '')}))); });
  };
  ant.onclick = () => { k--; pinta(); }; sig.onclick = () => { k++; pinta(); };
  caja.append(h('div', {class: 'cont mesa'}, h('div', {class: 'mesa__t'}, h('h2', {text: 'De la biblioteca'}), rot, h('p', {class: 'nota', text: 'Tres obras del fondo elegido por la dirección, que cambian cada semana. En las portadas que compone el observatorio, el hemiciclo del pie señala los ámbitos de cada pieza.'}), h('div', {class: 'chips'}, ant, sig)), fila)); pinta();
}

/* ---------- caminos por perfil ---------- */
const CAMINOS = {
  estudiante: ['Estudio', [['opinion', 'Opina y compárate', 'Responde ocho preguntas del CIS y mira cuántas personas de tu edad piensan lo mismo.'], ['cien-personas', 'Busca la desigualdad', 'Compara dos grupos y encuentra la distancia más grande.'], ['encuestas', 'Elige datos para tu trabajo', 'Filtra las encuestas que dan microdatos y cita la ficha técnica.']]],
  docente: ['Doy clase', [['cifras', 'Lleva a clase un conflicto', 'Dos cifras ciertas que se contradicen. Que el grupo encuentre qué condición lo explica.'], ['reglamento-ensenanza', 'Mira qué te obliga ya', 'Los plazos del Reglamento que afectan a un centro de enseñanza.'], ['metodo', 'Enseña a leer una fuente', 'El tejuelo resume quién habla, de dónde y con qué clase de prueba.']]],
  periodista: ['Informo', [['cifras', 'Comprueba antes de titular', 'Qué cuenta cada encuesta, a quién y en qué periodo.'], ['espana', 'Busca tu comunidad', 'Uso de la IA en las empresas de cada territorio, por sector y tecnología.'], ['banco', 'Busca la cifra y su letra pequeña', 'Cada dato publicado aquí, con su fuente, su muestra y lo que no mide.']]],
  administracion: ['Trabajo en una administración', [['reglamento-administracion', 'Ordena los plazos', 'Qué obliga hoy y qué obligará en 2027 y 2030.'], ['lecturas-orden-10', 'Lee sobre el sector público', 'Obras e informes del ámbito de administración y Estado de bienestar.'], ['mapa', 'Mira qué falta por saber', 'Las lagunas de evidencia por ámbito y territorio.']]],
  investigacion: ['Investigo', [['archivo-articulos', 'Ponte al día', 'Los artículos nuevos de cada día, por ámbito, lengua y territorio.'], ['mapa', 'Localiza una laguna', 'La cobertura del corpus frente a lo que se publica en el mundo.'], ['lecturas', 'Exporta tu bibliografía', 'Guarda piezas en tu estantería y llévatelas en APA, BibTeX o RIS.']]]};
/* Mientras no haya encuestas publicables, el público no ve el enlace del menú y los caminos ofrecen otra parada. */
const hayEncuestas = () => visibles().some(p => p.origen === 'encuestas');
const OTRAS = [['lecturas', 'Busca quién lo ha estudiado', 'Filtra la biblioteca por ámbito y llévate las referencias.'], ['europa', 'Compara países', 'Sigue a un país entre dos encuestas de Eurostat y descarga la serie.']];
const parada = (p, l) => p[0] !== 'encuestas' || hayEncuestas() ? p : OTRAS.find(o => !l.some(q => q[0] === o[0]));
function pintarCaminos() {
  const caja = vaciar($('#s-caminos')), pasos = h('ol', {class: 'pasos'}), chips = h('div', {class: 'chips', role: 'group', 'aria-label': 'Elige tu caso'});
  const pinta = id => { $$('button', chips).forEach(b => b.setAttribute('aria-pressed', b.dataset.v === id)); vaciar(pasos); CAMINOS[id][1].map((p, i, l) => parada(p, l)).forEach((p, i) => pasos.append(h('li', null, h('span', {class: 'pasos__n', 'aria-hidden': 'true', text: i + 1}), h('a', {href: '#' + p[0], text: p[1]}), h('p', {text: p[2]})))); };
  Object.keys(CAMINOS).forEach(id => chips.append(h('button', {class: 'chip chip--claro', type: 'button', 'data-v': id, text: CAMINOS[id][0], onclick: () => pinta(id)})));
  caja.append(h('div', {class: 'cont caminos'}, h('div', null, h('h2', {text: '¿Por dónde empiezas?'}), h('p', {text: 'Tres pasos según lo que necesites. Cada uno lleva a una herramienta de esta web.'})), chips, pasos)); pinta('estudiante');
}
function pintarDentro() {
  const caja = vaciar($('#s-dentro')), v = visibles(), n = o => v.filter(p => p.origen === o).length, H = ASE.corpus.filter(p => p.origen === 'hoja' && p.estado !== 'descartada' && p.estado !== 'duplicada'), val = H.filter(p => p.publica).length, sin = H.filter(p => p.libre).length, pr = ASE.datos.encuestas.encuestas.filter(e => ASE.vista !== 'publica' || e.pub !== false).reduce((a, e) => a + (e.preg || []).length, 0);
  const I = ASE.diario.indice, tot = I ? Object.values(I.totales).reduce((a, b) => a + b, 0) : 0, l = tot ? [[miles(tot), 'piezas en el archivo diario', 'hemeroteca']] : []; l.push([miles(n('biblioteca')), 'obras en la biblioteca', 'lecturas'], [miles(ASE.datos.series.series.length), 'series y registros vigilados', 'series'], [miles(ASE.datos.revistas.revistas.length), 'revistas que se leen cada día', 'revistas']); if (n('hoja')) l.push([miles(n('hoja')), ASE.vista === 'publica' ? sin ? 'fichas de artículos e informes' + (val ? '' : ', sin revisar') : 'fichas validadas por la dirección' : 'fichas en la hoja de trabajo', 'lecturas-fichas']); if (n('encuestas')) l.push([miles(n('encuestas')), 'encuestas con ' + pr + ' preguntas', 'encuestas']); [[miles(ASE.datos.personas.paises.length - 1), 'países con dato de población', 'europa'], [miles(ASE.datos.empresas.europa.length), 'regiones europeas con dato de empresas', 'espana']].forEach(x => { if (l.length % 3) l.push(x); }); // de tres en tres, para que no quede una suelta
  caja.append(h('div', {class: 'cont dentro'}, h('h2', {text: 'Qué hay dentro y qué falta'}), h('ul', {class: 'dentro__l'}, l.map(x => h('li', null, h('a', {href: '#' + x[2]}, h('b', {class: 'grande', text: x[0]}), h('span', {text: x[1]}))))),
    h('div', {class: 'dentro__t'}, h('p', {class: 'prosa'}, h('b', {text: val ? plural(val, 'ficha validada', 'fichas validadas') + (I && I.cola ? ' de ' + I.cola.total : '') + '. ' : 'Ninguna ficha está validada todavía' + (I && I.cola ? ', y ' + I.cola.total + ' esperan' : '') + '. '}), 'El archivo diario y las series se actualizan solos y lo dicen. Las fichas del observatorio las valida la dirección. Mientras llega ese momento, las que pasan un cotejo automático con su documento salen con la etiqueta «Sin revisar». Las demás no se publican.'), h('p', {class: 'prosa', text: 'El corpus no es exhaustivo. Pesa mucho lo publicado en inglés y desde 2024, y hay ámbitos con muy pocas piezas en español. El mapa de cobertura dice cuáles.'})))); 
}
ASE.registrar('inicio', {});
function pintarPortada() { $$('#nav a').find(a => destino(a) === 'encuestas').hidden = !hayEncuestas(); pintarInstrumentos(); pintarMesa(); pintarCaminos(); pintarDentro(); if (ASE.cielo) ASE.cielo.rehacer(); const P = ASE.datos.personas, E = ASE.datos.empresas, I = ASE.diario.indice; $('#pie-datos').textContent = `Tablas de Eurostat leídas el ${fechaLarga(E.leida)}; sus datos son del ${fechaLarga(E.actualizada)} y del ${fechaLarga(P.actualizada)}.` + (I && I.recogida ? ` Última recogida del archivo diario: ${fechaLarga(I.recogida)}, a las ${I.recogida.slice(11, 16)}.` : ''); }
