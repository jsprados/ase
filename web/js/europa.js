'use strict';
/* Instrumento: Europa. Avance de cada país y relación entre el uso de las personas y el de las empresas. */
(() => {
  let E, filas, lee, nube, resu, mandos, W = 0, control;
  const EMPR = () => ASE.datos.empresas, PERS = () => ASE.datos.personas, n = g => (PERS().paises.concat(EMPR().paises).find(p => p[0] === g) || [])[1];
  const valor = (g, k) => { if (E.s === 'emp') { const x = EMPR().serie[g]; return x && x[E.z] ? x[E.z][k ? 4 : EMPR().anios.indexOf(E.desde)] : null; } const x = PERS().v[g]; return x && x[E.i] ? x[E.i][E.u * 2 + k] : null; };
  const paises = () => (E.s === 'emp' ? EMPR() : PERS()).paises.map(p => ({g: p[0], n: p[1], a: valor(p[0], 0), b: valor(p[0], 1)})).filter(p => p.b != null);
  function lista() {
    const l = paises().sort((x, y) => E.o === 'nombre' ? x.n.localeCompare(y.n, 'es') : E.o === 'avance' ? ((y.a == null ? -99 : y.b - y.a) - (x.a == null ? -99 : x.b - x.a)) : y.b - x.b), max = Math.min(100, Math.ceil(Math.max(...l.map(p => Math.max(p.b, p.a || 0))) / 10) * 10), X = v => v / max * 100, a0 = E.s === 'emp' ? E.desde : 2025;
    vaciar(filas).append(h('div', {class: 'eu__eje', 'aria-hidden': 'true'}, h('span'), h('span', {class: 'eu__marcas'}, marcas(0, max, 4).map(v => h('i', {style: `left:${X(v)}%`, text: v + (v ? '' : '%')}))), h('span')));
    l.forEach(p => { const act = p.g === E.sel, cl = p.g === 'ES' ? ' k-es' : p.g === 'EU27_2020' ? ' k-ue' : '';
      filas.append(h('button', {type: 'button', class: 'eu__f' + cl + (act ? ' act' : ''), 'aria-pressed': String(act), 'data-t': p.n + '\n2026: ' + pct(p.b, 1) + (p.a == null ? '\nSin dato en ' + a0 : '\n' + a0 + ': ' + pct(p.a, 1) + '\nCambio: ' + (p.b >= p.a ? '+' : '−') + num(Math.abs(p.b - p.a), 1) + ' puntos'), onclick: () => { E.sel = p.g; pintar(); }}, h('span', {class: 'eu__n', text: p.n}), h('span', {class: 'eu__t'}, p.a == null ? null : h('i', {class: 'eu__u', style: `left:${X(Math.min(p.a, p.b))}%;width:${X(Math.abs(p.b - p.a))}%`}), p.a == null ? null : h('i', {class: 'eu__a', style: `left:${X(p.a)}%`}), h('i', {class: 'eu__b', style: `left:${X(p.b)}%`})), h('b', {text: num(p.b, E.s === 'emp' ? 1 : 0) + '%'}))); });
    /* lectura del país elegido */
    const orden = paises().filter(p => p.g !== 'EU27_2020').sort((x, y) => y.b - x.b), k = orden.findIndex(p => p.g === E.sel), yo = l.find(p => p.g === E.sel), ue = l.find(p => p.g === 'EU27_2020'); vaciar(lee);
    if (!yo) lee.append(h('p', {text: 'Sin dato de 2026 para ' + n(E.sel) + ' con este ajuste.'}));
    else { const d = yo.a == null ? null : yo.b - yo.a, du = ue && ue.a != null ? ue.b - ue.a : null; lee.append(h('p', null, h('b', {class: 'medio', text: k < 0 ? 'UE-27' : (k + 1) + '.º de ' + orden.length}), h('span', null, h('b', {text: yo.n + ', ' + pct(yo.b, 1) + '. '}), d == null ? 'Sin dato anterior para medir el avance.' : (d >= 0 ? 'Gana ' : 'Pierde ') + num(Math.abs(d), 1) + ' puntos desde ' + a0 + (k >= 0 && du != null ? ', ' + (Math.abs(d - du) < .5 ? 'lo mismo que' : d > du ? 'más que' : 'menos que') + ' el conjunto de la UE (' + num(du, 1) + ').' : '.')))); }
  }
  /* Recta de regresión y distancias a ella, con los países que tienen los dos datos de 2026. */
  function pares() { const l = EMPR().paises.filter(p => p[0] !== 'EU27_2020').map(p => ({g: p[0], n: p[1], x: (PERS().v[p[0]] && PERS().v[p[0]].IND_TOTAL || [])[1], y: (EMPR().serie[p[0]].GE10 || [])[4]})).filter(p => p.x != null && p.y != null), m = f => l.reduce((a, p) => a + f(p), 0) / l.length, mx = m(p => p.x), my = m(p => p.y), sxy = m(p => (p.x - mx) * (p.y - my)), sx = m(p => (p.x - mx) ** 2), sy = m(p => (p.y - my) ** 2), b = sxy / sx, a = my - b * mx; l.forEach(p => { p.e = p.y - (a + b * p.x); }); return {l, a, b, r: sxy / Math.sqrt(sx * sy)}; }
  function dispersion() {
    if (!W) return; const R = pares(), H = limitar(W * .72, 300, 560), m = {l: 44, r: 14, t: 32, b: 48}, xs = R.l.map(p => p.x), ys = R.l.map(p => p.y), x0 = Math.floor(Math.min(...xs) / 10) * 10, x1 = Math.ceil(Math.max(...xs) / 10) * 10, y1 = Math.ceil(Math.max(...ys) / 10) * 10, X = v => m.l + (v - x0) / (x1 - x0) * (W - m.l - m.r), Y = v => H - m.b - v / y1 * (H - m.b - m.t), k = [], t = (x, y, q, o = {}) => s('text', {x, y, fill: 'var(--tinta2)', style: 'font-size:13.5px', ...o}, q);
    marcas(0, y1, 5).forEach(v => k.push(s('line', {x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), stroke: 'var(--linea)'}), t(m.l - 8, Y(v) + 5, v, {'text-anchor': 'end'}))); marcas(x0, x1, 5).forEach(v => k.push(t(X(v), H - m.b + 20, v, {'text-anchor': 'middle'})));
    k.push(t(W - m.r, H - 6, 'Personas que usan IA generativa, %', {'text-anchor': 'end'}), t(0, 14, 'Empresas que usan IA, %'));
    const cl = v => limitar(v, 0, y1); k.push(s('line', {x1: X(x0), y1: Y(cl(R.a + R.b * x0)), x2: X(x1), y2: Y(cl(R.a + R.b * x1)), stroke: 'var(--gris)', 'stroke-width': 2, 'stroke-dasharray': '6 5'}));
    const ext = R.l.slice().sort((a, b) => b.e - a.e), rot = new Set([ext[0], ext[1], ext[ext.length - 1], ext[ext.length - 2]].map(p => p.g).concat('ES', E.sel)), ocup = [];
    R.l.slice().sort((a, b) => (a.g === E.sel) - (b.g === E.sel)).forEach(p => { const es = p.g === 'ES', act = p.g === E.sel; k.push(s('circle', {class: 'eu__p', cx: X(p.x), cy: Y(p.y), r: act || es ? 9 : 7, fill: es ? 'var(--es)' : 'var(--ue)', stroke: act ? 'var(--tinta)' : 'var(--papel)', 'stroke-width': act ? 3 : 2, tabindex: 0, role: 'button', 'aria-label': p.n, 'data-t': p.n + '\nPersonas: ' + pct(p.x, 1) + '\nEmpresas: ' + pct(p.y, 1), onclick: () => { E.sel = p.g; pintar(); }})); });
    /* Etiquetas: de cuatro posiciones se elige la que pisa menos puntos y menos etiquetas. */
    const cajas = R.l.map(p => [X(p.x) - 8, Y(p.y) - 8, X(p.x) + 8, Y(p.y) + 8]), pisa = (q, l) => l.filter(o => q[0] < o[2] && q[2] > o[0] && q[1] < o[3] && q[3] > o[1]).length;
    R.l.filter(p => rot.has(p.g)).forEach(p => {
      const w = anchoTexto(p.n, 14.5, 700), x = X(p.x), y = Y(p.y), op = [[x + 13, y - 9, 'start', x + 13, y + 5], [x - 13 - w, y - 9, 'end', x - 13, y + 5], [x - w / 2, y - 30, 'middle', x, y - 15], [x - w / 2, y + 12, 'middle', x, y + 26]].map(o => ({c: [o[0], o[1], o[0] + w, o[1] + 18], a: o[2], x: o[3], y: o[4]}));
      const q = op.map(o => [o, pisa(o.c, cajas) + 3 * pisa(o.c, ocup) + (o.c[0] < 0 || o.c[2] > W ? 9 : 0)]).sort((a, b) => a[1] - b[1])[0][0]; ocup.push(q.c);
      k.push(t(q.x, q.y, p.n, {fill: 'var(--tinta)', 'text-anchor': q.a, style: 'font-size:14.5px;font-weight:650;paint-order:stroke;stroke:var(--papel);stroke-width:4px'}));
    });
    vaciar(nube).append(s('svg', {viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'group', 'aria-label': 'Uso de las personas frente a uso de las empresas, por país'}, k));
    const q = z => z.map(p => p.n).join(' y '); vaciar(resu).append(h('h2', {text: R.r > .6 ? 'Donde la usa la gente, la usan las empresas' : 'Personas y empresas no siempre van juntas'}), h('p', {class: 'prosa', text: `La relación es ${R.r > .8 ? 'muy fuerte' : R.r > .6 ? 'fuerte' : R.r > .4 ? 'moderada' : 'débil'} (correlación de ${num(R.r, 2)} en ${R.l.length} países, 2026), pero no dice cuál empuja a cuál. La línea marca lo que cabría esperar en las empresas a partir del uso de la población.`}), h('p', {class: 'prosa'}, h('b', {text: 'Por encima de lo esperado: '}), q(ext.slice(0, 2)) + '. ', h('b', {text: 'Por debajo: '}), q(ext.slice(-2).reverse()) + '. ', 'España queda ' + (Math.abs(R.l.find(p => p.g === 'ES').e) < 2 ? 'casi en la línea.' : num(Math.abs(R.l.find(p => p.g === 'ES').e), 1) + ' puntos por ' + (R.l.find(p => p.g === 'ES').e > 0 ? 'encima.' : 'debajo.'))));
  }
  function ponerMandos() {
    vaciar(mandos).append(segmentos({rotulo: 'Quién', grupo: true, opciones: [['per', 'Personas'], ['emp', 'Empresas']], valor: E.s, alCambiar: v => { E.s = v; ponerMandos(); pintar(); }}));
    if (E.s === 'per') mandos.append(desplegable({rotulo: 'Grupo', opciones: PERS().grupos, valor: E.i, alCambiar: v => { E.i = v; pintar(); }}), desplegable({rotulo: 'Para qué', opciones: PERS().usos.map((u, i) => [i, u[1]]), valor: E.u, alCambiar: v => { E.u = Number(v); pintar(); }}));
    else mandos.append(desplegable({rotulo: 'Tamaño', opciones: EMPR().tamanos, valor: E.z, alCambiar: v => { E.z = v; pintar(); }}), desplegable({rotulo: 'Avance desde', opciones: [[2021, 2021], [2023, 2023], [2024, 2024], [2025, 2025]], valor: E.desde, alCambiar: v => { E.desde = Number(v); pintar(); }}));
    mandos.append(desplegable({rotulo: 'Ordenar por', opciones: [['valor', 'Valor de 2026'], ['avance', 'Avance'], ['nombre', 'Nombre']], valor: E.o, alCambiar: v => { E.o = v; pintar(); }}));
  }
  function pintar() { ASE.estado.europa = E; lista(); dispersion(); $('#eu-tit').textContent = E.s === 'per' ? 'Personas: de 2025 a 2026' : 'Empresas: de ' + E.desde + ' a 2026'; }
  ASE.registrar('europa', {
    montar(v) {
      E = ASE.estado.europa || {s: 'per', i: 'IND_TOTAL', u: 0, z: 'GE10', desde: 2025, o: 'valor', sel: 'ES'}; filas = h('div', {class: 'eu__l'}); lee = h('div', {class: 'eu__lee', 'aria-live': 'polite'}); nube = h('div'); resu = h('div', {class: 'eu__r'}); mandos = h('div', {class: 'eu__m'});
      poner(v, [testa({id: 'europa', titulo: INSTR[4].q, texto: 'Cada línea va del dato anterior al de 2026. Pulsa un país para seguirlo en los dos gráficos y cambia de personas a empresas.'}),
        h('div', {class: 'cont cuerpo'}, mandos, lee, h('div', {class: 'eu'}, h('div', null, h('h2', {id: 'eu-tit'}), h('div', {class: 'leyenda', style: 'margin:10px 0 6px'}, h('span', null, h('i', {class: 'hueco'}), 'Dato anterior'), h('span', null, h('i', {style: 'background:var(--ue)'}), '2026')), filas), h('div', {class: 'eu__d'}, resu, nube)),
          pieDato({fuente: fuenteP('Eurostat, tablas isoc_ai_iaiu (personas, 17 de diciembre de 2026) e isoc_e_aits (empresas, 15 de diciembre de 2026).', PERS().url), nombre: 'europa', numericas: 1, datos: () => ({cab: ['País', E.s === 'emp' ? E.desde : 2025, 2026, 'Cambio'].map(String), filas: paises().sort((a, b) => b.b - a.b).map(p => [p.n, p.a, p.b, p.a == null ? null : p.b - p.a])}), notas: ['En personas, uso de IA generativa en los últimos tres meses. En empresas, uso de alguna de ocho tecnologías de IA. No son la misma medida: se comparan países, no los dos porcentajes entre sí.', 'Eurostat marca una ruptura de serie en empresas en Francia y Suecia (2023) y en los Países Bajos (2025).']}), siguiente('europa'))]);
      ponerMandos(); alRedimensionar(nube, w => { W = w; dispersion(); }); W = nube.clientWidth || 500; pintar();
    }
  });
})();
