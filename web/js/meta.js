'use strict';
/* Instrumento: la meta. Curva logística que sale del último dato y mantiene el ritmo reciente. Es un escenario, no una predicción. */
(() => {
  const TAM = ['GE10', '10-49', '50-249', 'GE250'], INI = {s: 'emp', g: 'ES', z: 0, Y: 2030, M: 75, L: 100, D: 2023, R: 100};
  let E, huellas = [], vista, lienzo, lec, mandos = {}, W = 0, arrastre = false, chips;
  const nomPais = () => ((E.s === 'emp' ? ASE.datos.empresas : ASE.datos.personas).paises.find(p => p[0] === E.g) || [])[1];
  function serie(e = E) {
    if (e.s === 'emp') { const x = ASE.datos.empresas, r = x.serie[e.g] && x.serie[e.g][TAM[e.z]]; return r ? x.anios.map((a, i) => [a, r[i]]).filter(q => q[1] != null) : []; }
    const v = ASE.datos.personas.v[e.g]; return v && v.IND_TOTAL ? [[2025, v.IND_TOTAL[0]], [2026, v.IND_TOTAL[1]]].filter(q => q[1] != null) : [];
  }
  /* Ritmo: pendiente del logaritmo de la razón p/(L-p). Una curva logística es una recta en esa escala. */
  function modelo(e = E) {
    const d = serie(e); if (d.length < 2) return null;
    const u = d[d.length - 1], L = Math.max(e.L, u[1] + 1.5), ini = d.find(q => q[0] >= e.D && q[0] < u[0]) || d[d.length - 2], b = (lgt(u[1], L) - lgt(ini[1], L)) / (u[0] - ini[0]), tr = [];
    for (let i = 1; i < d.length; i++) tr.push((lgt(d[i][1], L) - lgt(d[i - 1][1], L)) / (d[i][0] - d[i - 1][0]));
    const m = e.R / 100, f = k => a => inv(lgt(u[1], L) + k * m * (a - u[0]), L), nec = e.M < L ? (lgt(e.M, L) - lgt(u[1], L)) / (e.Y - u[0]) : null;
    return {d, u, L, ini, b, f: f(b), bajo: tr.length > 1 ? f(Math.min(...tr)) : null, alto: tr.length > 1 ? f(Math.max(...tr)) : null, nec, llega: e.M <= u[1] ? u[0] : e.M < L && b * m > 0 ? u[0] + (lgt(e.M, L) - lgt(u[1], L)) / (b * m) : null, previo: d[d.length - 2]};
  }
  const quien = () => E.s === 'emp' ? 'de las empresas de ' + ['10 o más', '10 a 49', '50 a 249', '250 o más'][E.z] + ' empleados' : 'de las personas de 16 a 74 años';
  function dibujar() {
    const m = modelo(); vaciar(lienzo); if (!m || !W) { if (!m) lienzo.append(h('p', {class: 'vacio'}, h('b', {text: 'Falta un dato para calcular el ritmo.'}), 'Hacen falta al menos dos años. Elige otro país.')); return; }
    const H = limitar(W * .56, 300, 500), ml = 40, mr = W < 600 ? 14 : 86, mt = 26, mb = 34, X = a => ml + (a - 2021) / 14 * (W - ml - mr), Y = v => mt + (1 - v / 100) * (H - mt - mb), k = [];
    const linea = (f, a, b) => 'M' + Array.from({length: 57}, (_, i) => a + (b - a) * i / 56).map(t => X(t).toFixed(1) + ' ' + Y(f(t)).toFixed(1)).join('L'), t = (x, y, q, o = {}) => s('text', {x, y, fill: 'var(--tinta2)', style: 'font-size:14px', ...o}, q);
    [0, 25, 50, 75, 100].forEach(v => k.push(s('line', {x1: ml, x2: W - mr, y1: Y(v), y2: Y(v), stroke: v ? 'var(--linea)' : 'var(--tinta2)'}), t(ml - 9, Y(v) + 5, v ? v : '0%', {'text-anchor': 'end'})));
    for (let a = 2021; a <= 2035; a += W < 620 ? 3 : 2) k.push(t(X(a), H - 10, a, {'text-anchor': 'middle'}));
    if (m.L < 100) k.push(s('line', {x1: ml, x2: W - mr, y1: Y(m.L), y2: Y(m.L), stroke: 'var(--tinta)', 'stroke-width': 2}), t(ml + 8, Y(m.L) - 8, 'Techo que supones: ' + num(m.L, 0) + '%', {fill: 'var(--tinta)'}));
    if (m.bajo) k.push(s('path', {d: linea(m.alto, m.u[0], 2035) + 'L' + Array.from({length: 57}, (_, i) => 2035 - (2035 - m.u[0]) * i / 56).map(q => X(q).toFixed(1) + ' ' + Y(m.bajo(q)).toFixed(1)).join('L') + 'Z', fill: 'var(--anil)', opacity: .13}));
    huellas.forEach(e => { const q = modelo(e); if (q) k.push(s('path', {d: linea(q.f, q.u[0], 2035), fill: 'none', stroke: 'var(--gris)', 'stroke-width': 2, 'stroke-dasharray': '5 5'}), s('circle', {cx: X(e.Y), cy: Y(e.M), r: 5, fill: 'var(--gris)'})); });
    k.push(s('path', {d: linea(m.f, m.u[0], 2035), fill: 'none', stroke: 'var(--anil)', 'stroke-width': 3.5}));
    k.push(s('path', {d: 'M' + m.d.map(q => X(q[0]) + ' ' + Y(q[1])).join('L'), fill: 'none', stroke: 'var(--es)', 'stroke-width': 3.5, 'stroke-linejoin': 'round'}));
    m.d.forEach((q, i) => k.push(s('circle', {cx: X(q[0]), cy: Y(q[1]), r: 6, fill: 'var(--es)', stroke: 'var(--papel)', 'stroke-width': 2, 'data-t': q[0] + ': ' + pct(q[1], 1) + '\nDato de Eurostat'}), i === 0 || i === m.d.length - 1 ? t(X(q[0]) + (i ? -9 : 0), Y(q[1]) - 13, pct(q[1], 0), {fill: 'var(--tinta)', 'text-anchor': i ? 'end' : 'start', style: 'font-size:15.5px;font-weight:700'}) : null));
    const va = m.f(E.Y), xm = X(E.Y), ym = Y(E.M);
    k.push(s('line', {x1: xm, x2: xm, y1: Y(0), y2: ym, stroke: 'var(--f-albero)', 'stroke-width': 2}), s('line', {x1: ml, x2: xm, y1: ym, y2: ym, stroke: 'var(--f-albero)', 'stroke-width': 2}));
    k.push(s('circle', {cx: xm, cy: Y(va), r: 6, fill: 'var(--anil)', stroke: 'var(--papel)', 'stroke-width': 2, 'data-t': 'En ' + E.Y + ': ' + pct(va, 0) + '\nSegún tus supuestos'}));
    k.push(s('g', {class: 'meta__asa', tabindex: 0, role: 'slider', 'aria-label': 'Meta: flechas arriba y abajo para el porcentaje, izquierda y derecha para el año', 'aria-valuemin': 10, 'aria-valuemax': 100, 'aria-valuenow': E.M, 'aria-valuetext': E.M + '% en ' + E.Y, transform: `translate(${xm} ${ym})`}, s('circle', {r: 26, fill: 'transparent'}), s('circle', {r: 14, fill: 'var(--f-albero)', stroke: 'var(--tinta)', 'stroke-width': 2.5}), s('path', {d: 'M-5 0H5M0-5V5', stroke: '#161c4f', 'stroke-width': 2.5}),
      s('text', {x: xm + 175 > W ? (W < 600 ? W - xm - 4 : -24) : 24, y: W < 600 && xm + 175 > W ? -26 : -14, 'text-anchor': xm + 175 > W ? 'end' : 'start', fill: 'var(--tinta)', style: 'font-size:16px;font-weight:700'}, 'Meta: ' + E.M + '% en ' + E.Y)));
    if (W >= 600) k.push(t(W - mr + 8, Y(m.f(2035)) + 5, pct(m.f(2035), 0), {fill: 'var(--anil)', style: 'font-size:15.5px;font-weight:700'}));
    const svg = s('svg', {viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: 'meta__svg', role: 'group', 'aria-label': 'Gráfico de la serie, su prolongación y la meta'}, k);
    /* El gráfico se redibuja al mover: se mide siempre el que está en pantalla. */
    const mover = ev => { const b = lienzo.firstElementChild.getBoundingClientRect(); fijar({Y: limitar(Math.round(2021 + (ev.clientX - b.left - ml) / (W - ml - mr) * 14), 2027, 2035), M: limitar(Math.round((1 - (ev.clientY - b.top - mt) / (H - mt - mb)) * 100), 10, 100)}); };
    svg.addEventListener('pointerdown', ev => { const b = svg.getBoundingClientRect(); if (Math.hypot(ev.clientX - b.left - xm, ev.clientY - b.top - ym) > 34) return; ev.preventDefault(); arrastre = true; capturar(lienzo, ev); const mv = z => { z.preventDefault(); mover(z); }, fin = () => { arrastre = false; removeEventListener('pointermove', mv); removeEventListener('pointerup', fin); removeEventListener('pointercancel', fin); pintar(); }; addEventListener('pointermove', mv, {passive: false}); addEventListener('pointerup', fin); addEventListener('pointercancel', fin); });
    svg.addEventListener('keydown', ev => { const q = {ArrowLeft: {Y: -1}, ArrowRight: {Y: 1}, ArrowUp: {M: 1}, ArrowDown: {M: -1}}[ev.key]; if (!q) return; ev.preventDefault(); fijar({Y: limitar(E.Y + (q.Y || 0), 2027, 2035), M: limitar(E.M + (q.M || 0), 10, 100)}); $('.meta__asa', vista).focus(); });
    lienzo.append(svg);
  }
  function lecturas() {
    const m = modelo(); vaciar(lec); if (!m) return; const falta = E.M - m.u[1], v = m.f(E.Y), anual = falta / (E.Y - m.u[0]), ult = (m.u[1] - m.previo[1]) / (m.u[0] - m.previo[0]), razon = m.nec == null ? null : m.nec / m.b;
    const c = (n, t) => h('div', null, h('b', {class: 'medio', text: n}), h('p', {text: t}));
    poner(lec, [c(pct(v, 0), `${quien()} en ${E.Y} si se cumplen tus supuestos.` + (m.bajo ? ` Con el ritmo más lento y el más rápido de la serie, entre el ${num(m.bajo(E.Y), 0)}% y el ${num(m.alto(E.Y), 0)}%.` : ' Solo hay dos mediciones, así que el ritmo es muy incierto.')),
      c(falta <= 0 ? 'Superada' : m.llega == null ? 'Nunca' : m.llega > 2060 ? 'Después de 2060' : String(Math.floor(m.llega + 1e-6)), falta <= 0 ? 'El último dato ya está por encima de la meta.' : m.llega == null ? 'Con ese techo o ese ritmo no se alcanza la meta.' : `es el año en que se llegaría al ${E.M}%.`),
      falta <= 0 ? null : c(razon == null ? 'Imposible' : num(razon, 1) + ' veces', razon == null ? 'La meta está por encima del techo que has supuesto.' : `el ritmo reciente es lo que haría falta para llegar a tiempo. Son ${num(anual, 1)} puntos al año; en el último se ganaron ${num(ult, 1)}.`)]);
  }
  function pintar() {
    ASE.estado.meta = E; const m = modelo(), u = m ? m.u[1] : 0; mandos.Y.fijar(E.Y); mandos.M.fijar(E.M); mandos.R.fijar(E.R); mandos.L.fijar(E.L); mandos.s.fijar(E.s); mandos.D.fijar(E.D);
    mandos.z.hidden = E.s !== 'emp'; mandos.D.hidden = E.s !== 'emp'; mandos.nota.hidden = !(E.M === 75 && E.Y === 2030 && E.s === 'emp'); $('#meta-huella').disabled = !m; $('#meta-borrar').hidden = !huellas.length; mandos.L.lastChild.textContent = E.L < u + 1.5 ? 'El último dato es ' + pct(u, 0) + ': el techo no puede quedar por debajo.' : 'La parte que nunca la usaría sería el ' + (100 - E.L) + '%.'; dibujar(); lecturas();
  }
  function fijar(q) { E = {...E, ...q}; pintar(); }
  function deRuta(p) { if (p.length < 8) return null; const g = p[1] === 'UE' ? 'EU27_2020' : p[1], n = p.slice(2).map(Number), e = {s: p[0] === 'per' ? 'per' : 'emp', g, z: n[0], Y: n[1], M: n[2], L: n[3], D: n[4], R: n[5]}; return n.some(isNaN) || !serie(e).length ? null : e; }
  const aRuta = () => ['meta', E.s, E.g === 'EU27_2020' ? 'UE' : E.g, E.z, E.Y, E.M, E.L, E.D, E.R].join('-');
  function paises() { const x = E.s === 'emp' ? ASE.datos.empresas : ASE.datos.personas; return x.paises.filter(p => serie({...E, g: p[0]}).length > 1); }
  function selPais() { const n = desplegable({rotulo: 'País', opciones: paises(), valor: E.g, alCambiar: v => fijar({g: v})}); mandos.p.replaceWith(n); mandos.p = n; }
  ASE.registrar('meta', {
    montar(v, p) {
      vista = v; E = deRuta(p) || ASE.estado.meta || {...INI}; lienzo = h('div', {class: 'meta__g'}); lec = h('div', {class: 'meta__l', 'aria-live': 'polite'});
      mandos.s = segmentos({rotulo: 'Quién', grupo: true, opciones: [['emp', 'Empresas'], ['per', 'Personas']], valor: E.s, alCambiar: x => { E = {...E, s: x}; if (!serie().length) E.g = 'ES'; selPais(); pintar(); }});
      mandos.p = desplegable({rotulo: 'País', opciones: paises(), valor: E.g, alCambiar: x => fijar({g: x})});
      mandos.z = desplegable({rotulo: 'Tamaño de la empresa', opciones: ASE.datos.empresas.tamanos.map((t, i) => [i, t[1]]), valor: E.z, alCambiar: x => fijar({z: Number(x)})});
      mandos.D = segmentos({rotulo: 'Medir el ritmo desde', grupo: true, opciones: [[2021, '2021'], [2023, '2023'], [2024, '2024'], [2025, '2025']], valor: E.D, alCambiar: x => fijar({D: Number(x)})});
      mandos.R = deslizador({rotulo: 'Ritmo futuro frente al reciente', min: 25, max: 200, paso: 5, valor: E.R, formato: x => x === 100 ? 'Igual' : x + '%', alCambiar: x => fijar({R: x})});
      mandos.L = deslizador({rotulo: 'Techo', min: 40, max: 100, paso: 1, valor: E.L, formato: x => x + '%', alCambiar: x => fijar({L: x}), nota: ' '});
      mandos.Y = deslizador({rotulo: 'Año de la meta', min: 2027, max: 2035, paso: 1, valor: E.Y, formato: x => x, alCambiar: x => fijar({Y: x})});
      mandos.M = deslizador({rotulo: 'Meta', min: 10, max: 100, paso: 1, valor: E.M, formato: x => x + '%', alCambiar: x => fijar({M: x})});
      mandos.nota = h('p', {class: 'critica'}, h('b', {text: 'La meta europea no mide solo IA. '}), 'La Decisión (UE) 2022/2481 pide que en 2030 el 75% de las empresas use al menos una de tres cosas: nube, macrodatos o IA. Aquí se cuenta solo la IA, así que esta comparación es más exigente que la norma.');
      poner(v, [testa({id: 'meta', titulo: INSTR[1].q, texto: 'Arrastra la meta por el gráfico, pon un techo y cambia el ritmo. La curva sale del último dato oficial. Es un escenario, no una predicción: enseña lo que se deduce de tus supuestos.'}),
        h('div', {class: 'cont cuerpo'}, h('div', {class: 'meta'}, h('div', {class: 'meta__m'}, mandos.s, mandos.p, mandos.z, mandos.D, mandos.R, mandos.L, h('div', {class: 'meta__par'}, mandos.Y, mandos.M),
          h('div', {class: 'chips'}, h('button', {class: 'chip', type: 'button', text: '75% en 2030', onclick: () => fijar({Y: 2030, M: 75})}), h('button', {class: 'chip', type: 'button', id: 'meta-huella', text: 'Dejar huella', 'data-t': 'Dejar huella\nGuarda esta curva en gris para compararla con la siguiente.', onclick: () => { huellas = huellas.concat([{...E}]).slice(-4); pintar(); }}), h('button', {class: 'chip', type: 'button', id: 'meta-borrar', text: 'Borrar huellas', onclick: () => { huellas = []; pintar(); }}), h('button', {class: 'chip', type: 'button', text: 'Reiniciar', onclick: () => { E = {...INI}; huellas = []; selPais(); mandos.z.sel.value = 0; pintar(); }}))),
          h('div', {class: 'meta__d'}, h('div', {class: 'leyenda'}, h('span', null, h('i', {style: 'background:var(--es)'}), 'Datos de Eurostat'), h('span', null, h('i', {style: 'background:var(--anil)'}), 'Tu escenario'), h('span', null, h('i', {style: 'background:var(--anil);opacity:.25;border-radius:2px'}), 'Del ritmo más lento al más rápido de la serie')), lienzo, lec, mandos.nota)),
          pieDato({fuente: fuenteP('Eurostat, tablas isoc_e_aits (empresas, 15 de diciembre de 2026; sin dato en 2022) e isoc_ai_iaiu (personas, 17 de diciembre de 2026). Meta: Decisión (UE) 2022/2481, artículo 4.', ASE.datos.empresas.url + 'isoc_e_aits'), nombre: 'meta-escenario', enlace: aRuta, datos: () => { const m = modelo(); return {cab: ['Año', 'Dato de Eurostat (%)', 'Escenario (%)', 'Ritmo más lento (%)', 'Ritmo más rápido (%)'], filas: Array.from({length: 15}, (_, i) => 2021 + i).map(a => { const d = m.d.find(q => q[0] === a), f = a >= m.u[0]; return [String(a), d ? d[1] : '', f ? m.f(a) : '', f && m.bajo ? m.bajo(a) : '', f && m.alto ? m.alto(a) : '']; })}; },
            notas: ['Cálculo: curva logística que pasa por el último dato. Su ritmo es la pendiente media del logaritmo de la razón p/(techo menos p) desde el año elegido.', 'La franja no es un margen de error. Une los extremos de lo ya observado entre dos encuestas. Una crisis, una norma o un cambio en la pregunta quedan fuera del modelo.']}), siguiente('meta'))]);
      alRedimensionar(lienzo, w => { W = w; if (!arrastre) pintar(); }); W = lienzo.clientWidth || 700; pintar();
    },
    entrar(p) { const x = deRuta(p); if (x) { E = x; selPais(); mandos.z.sel.value = E.z; pintar(); } }
  });
})();
