'use strict';
/* Instrumento: cifras en conflicto. Una recta de 0 a 100 con las cifras publicadas y una cifra oficial que se mueve al cambiar sus condiciones. */
(() => {
  const C = () => ASE.datos.cifras, COL = {A: 'var(--ue)', B: 'var(--anil)', C: 'var(--es)'}; let tema, of, sel, carril, mandos, compara, lee, esc, W = 0, tabs, intro, titulo, paso = 0;
  const T = () => C().temas.find(t => t.id === tema), pin = id => T().pines.find(p => p.id === id);
  const TAM = {GE10: '10 o más empleados', '10-49': '10 a 49 empleados', '50-249': '50 a 249 empleados', GE250: '250 o más empleados'};
  function oficial() {
    const o = of[tema]; if (o.fuente === 'empresas') { const x = ASE.datos.empresas, r = x.serie[o.geo] && x.serie[o.geo][o.size]; return r ? r[x.anios.indexOf(o.anio)] : null; }
    const r = ASE.datos.personas.v[o.geo] && ASE.datos.personas.v[o.geo][o.ind]; return r ? r[o.uso * 2 + (o.anio - 2025)] : null;
  }
  const lugar = g => (ASE.datos.empresas.paises.concat(ASE.datos.personas.paises).find(p => p[0] === g) || [])[1], grupoTxt = i => (ASE.datos.personas.grupos.flatMap(g => g[1]).find(x => x[0] === i) || [])[1];
  const rotOf = () => { const o = of[tema]; return o.fuente === 'empresas' ? `${lugar(o.geo)}, ${TAM[o.size]}, ${o.anio}` : `${lugar(o.geo)}, ${grupoTxt(o.ind).replace(', 16 a 74 años', '').toLowerCase()}, ${o.anio}`; };
  const dec = p => p.em === 'A' && !p.aprox && !p.rango ? 1 : 0, cifra = p => p.rango ? p.rango.join(' a ') + '%' : (p.aprox ? 'cerca del ' : '') + num(p.v, dec(p)) + '%', limpia = v => num(v, 1).replace(/,0$/, '');
  const pulsable = p => ({tabindex: 0, role: 'button', 'aria-pressed': String(sel.includes(p.id)), 'aria-label': p.n + ', ' + cifra(p), onclick: () => elegir(p.id), onkeydown: e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); elegir(p.id); } }});
  /* En pantallas estrechas, una fila por cifra. */
  function dibujarFilas(v) {
    const l = T().pines.map(p => ({p, v: p.v})); if (v != null) l.push({p: null, v}); l.sort((a, b) => b.v - a.v);
    const alto = 54, m = 9, X = q => m + q / 100 * (W - 2 * m), k = [];
    l.forEach(({p, v: q}, i) => {
      const y = i * alto, on = p && sel.includes(p.id), c = p ? COL[p.em] : 'var(--f-albero)', g = s('g', p ? {class: 'cif__pin' + (on ? ' on' : ''), ...pulsable(p)} : {}, s('rect', {x: 0, y: y + 1, width: W, height: alto - 3, rx: 3, fill: p ? (on ? 'var(--cal2)' : 'transparent') : 'var(--f-albero)'}));
      g.append(s('text', {x: m, y: y + 21, fill: p ? 'var(--tinta)' : '#161c4f', style: 'font-size:15px;font-weight:' + (on || !p ? 700 : 550)}, p ? p.n : cortar(rotOf(), 38)), s('text', {x: W - m, y: y + 21, 'text-anchor': 'end', fill: p ? 'var(--tinta)' : '#161c4f', style: 'font-size:15.5px;font-weight:700'}, p ? cifra(p) : num(q, 1) + '%'),
        s('rect', {x: m, y: y + 36, width: W - 2 * m, height: 4, rx: 2, fill: p ? 'var(--off)' : '#c78f27'}), p && p.rango ? s('rect', {x: X(p.rango[0]), y: y + 33, width: X(p.rango[1]) - X(p.rango[0]), height: 10, rx: 5, fill: c}) : s('circle', {cx: X(q), cy: y + 38, r: on || !p ? 8 : 6, fill: p ? c : '#161c4f'})); k.push(g);
    });
    carril.append(s('svg', {viewBox: `0 0 ${W} ${l.length * alto}`, width: W, height: l.length * alto, role: 'group', 'aria-label': 'Cifras publicadas, de mayor a menor'}, k));
  }
  /* En pantallas anchas, una recta. Cada etiqueta es una banderola a la derecha de su línea y sube de fila si alguna línea la cruzaría. */
  function dibujar() {
    vaciar(carril); if (!W) return; const v = oficial(); if (W < 640) return dibujarFilas(v);
    const m = 24, X = q => m + q / 100 * (W - 2 * m), fila = 25, k = [], ancho = t => anchoTexto(t, 14.5, 700) + 15, ps = T().pines.slice().sort((a, b) => b.v - a.v), der = [], izq = [];
    ps.forEach(p => { p._cx = X(p.v); });
    /* Si dos cifras caen en el mismo punto, se separan unos píxeles para que se vean las dos. */
    ps.forEach((p, i) => { const q = ps[i + 1]; if (q && p._cx - q._cx < 6) { p._cx += 5; q._cx -= 5; } });
    ps.forEach(p => { p._t = p.n + ' ' + cifra(p); p._w = ancho(p._t); (p._cx + p._w > W ? izq : der).push(p); });
    der.forEach((p, i) => { p._a = p._cx; p._f = der.slice(0, i).reduce((f, q) => q._cx < p._cx + p._w + 6 ? Math.max(f, q._f + 1) : f, 0); });
    izq.forEach((p, i) => { p._a = p._cx - p._w; p._f = der.concat(izq.slice(0, i)).reduce((f, q) => q._a < p._cx + 6 && q._a + q._w > p._a - 6 ? Math.max(f, q._f + 1) : f, 0); });
    const n = Math.max(...ps.map(p => p._f)) + 1, yR = n * fila + 34, H = yR + 104;
    k.push(s('rect', {x: X(0), y: yR - 4, width: X(100) - X(0), height: 8, rx: 4, fill: 'var(--off)'})); [0, 25, 50, 75, 100].forEach(q => k.push(s('text', {x: X(q), y: yR + 26, 'text-anchor': 'middle', fill: 'var(--tinta2)', style: 'font-size:13.5px'}, q + (q === 100 ? '%' : ''))));
    ps.forEach(p => { const y = (n - 1 - p._f) * fila + 2, on = sel.includes(p.id), c = COL[p.em]; if (p.rango) k.push(s('rect', {x: X(p.rango[0]), y: yR - 6, width: X(p.rango[1]) - X(p.rango[0]), height: 12, rx: 6, fill: c, opacity: .45}));
      k.push(s('g', {class: 'cif__pin' + (on ? ' on' : ''), ...pulsable(p)}, s('line', {x1: p._cx, x2: p._cx, y1: yR, y2: y, stroke: c, 'stroke-width': on ? 3 : 1.5}), s('circle', {cx: p._cx, cy: yR, r: on ? 10 : 7, fill: c, stroke: 'var(--papel)', 'stroke-width': 2}), s('rect', {x: p._a, y, width: p._w, height: 22, fill: on ? c : 'transparent'}), s('text', {x: p._a + 7, y: y + 16, style: 'font-size:14.5px;font-weight:' + (on ? 700 : 550), fill: on ? 'light-dark(#fff,#0e1233)' : 'var(--tinta)'}, p._t))); });
    if (v != null) { const t = 'Oficial: ' + num(v, 1) + '%', w = anchoTexto(t, 17, 750) + 36, x = limitar(X(v), w / 2 + 2, W - w / 2 - 2); k.push(s('path', {d: `M${X(v)} ${yR + 9}l9 27h-18Z`, fill: 'var(--f-albero)'}), s('rect', {x: x - w / 2, y: yR + 36, width: w, height: 32, rx: 3, fill: 'var(--f-albero)'}), s('text', {x, y: yR + 58, 'text-anchor': 'middle', fill: '#161c4f', style: 'font-size:17px;font-weight:750'}, t), s('text', {x: limitar(X(v), 150, W - 150), y: yR + 90, 'text-anchor': 'middle', fill: 'var(--tinta2)', style: 'font-size:14px'}, rotOf())); }
    carril.append(s('svg', {viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'group', 'aria-label': 'Cifras publicadas sobre una recta de 0 a 100'}, k));
  }
  function elegir(id) { paso = -1; sel = sel.includes(id) ? (sel.length > 1 ? sel.filter(x => x !== id) : sel) : [sel[sel.length - 1], id]; pintar(); }
  function tablaCompara() {
    const [a, b] = sel.map(pin), at = C().atributos; vaciar(compara); if (!b) { compara.append(h('p', {class: 'nota', text: 'Elige otra cifra de la recta para compararla con ' + a.n + '.'})); }
    const dif = b ? at.filter(x => a[x[0]] !== b[x[0]]).length : 0;
    if (b) compara.append(h('h3', {text: `${a.n} y ${b.n}: ${limpia(Math.abs(a.v - b.v))} puntos y ${dif} de ${at.length} condiciones distintas`}));
    const cab = p => h('th', null, h('b', {class: 'medio', text: cifra(p)}), h('span', {class: 'cif__em'}, h('i', {style: 'background:' + COL[p.em]}), p.n + ', emisor tipo ' + p.em));
    compara.append(h('table', {class: 'cif__tb' + (b ? '' : ' uno')}, h('thead', null, h('tr', null, h('th', {text: ''}), cab(a), b ? cab(b) : null)), h('tbody', null, at.map(x => h('tr', {class: b && a[x[0]] === b[x[0]] ? 'igual' : ''}, h('th', {scope: 'row', text: x[1]}), h('td', {text: a[x[0]]}), b ? h('td', {text: a[x[0]] === b[x[0]] ? 'Igual' : b[x[0]]}) : null)), h('tr', null, h('th', {scope: 'row', text: 'Fuente'}), [a, b].filter(Boolean).map(p => h('td', null, h('a', {href: p.url, rel: 'noopener', text: p.src})))))));
    if ([a, b].some(p => p && p.em === 'C')) compara.append(h('p', {class: 'critica'}, h('b', {text: 'Hay un emisor de tipo C. '}), 'Consultoras, laboratorios y fundaciones corporativas pueden tener interés en el resultado. Compara el dato, no el titular.'));
  }
  function mandosOficial() {
    const o = of[tema]; vaciar(mandos); const cambia = q => { Object.assign(o, q); pintar(true); };
    mandos.append(h('div', {class: 'cif__mt'}, h('h3', {text: 'Mueve la cifra oficial'}), h('p', {class: 'nota', text: 'Es Eurostat. Cambia una condición cada vez.'})));
    if (o.fuente === 'empresas') { const x = ASE.datos.empresas; mandos.append(desplegable({rotulo: 'País', opciones: x.paises, valor: o.geo, alCambiar: v => cambia({geo: v})}), desplegable({rotulo: 'Tamaño de la empresa', opciones: x.tamanos, valor: o.size, alCambiar: v => cambia({size: v})}), desplegable({rotulo: 'Año', opciones: x.anios.map(a => [a, a]), valor: o.anio, alCambiar: v => cambia({anio: Number(v)})})); }
    else { const x = ASE.datos.personas; mandos.append(desplegable({rotulo: 'País', opciones: x.paises, valor: o.geo, alCambiar: v => cambia({geo: v})}), desplegable({rotulo: 'Grupo', opciones: x.grupos, valor: o.ind, alCambiar: v => cambia({ind: v})}), desplegable({rotulo: 'Año', opciones: [[2025, 2025], [2026, 2026]], valor: o.anio, alCambiar: v => cambia({anio: Number(v)})})); }
    mandos.append(h('div', {class: 'campo'}, h('span', {text: 'Reto'}), h('button', {class: 'boton', type: 'button', text: 'Acércala a ' + pin(T().ref).n, onclick: acercar})));
  }
  /* Busca la combinación oficial de 2026 más próxima a la cifra de referencia. */
  function acercar() {
    const o = of[tema], ref = pin(T().ref).v; let m = null; const prueba = q => { const g = {...o}; Object.assign(o, q); const v = oficial(); Object.assign(o, g); if (v != null && (!m || Math.abs(v - ref) < m.d)) m = {q, d: Math.abs(v - ref)}; };
    if (o.fuente === 'empresas') ASE.datos.empresas.paises.forEach(p => Object.keys(TAM).forEach(z => prueba({geo: p[0], size: z, anio: 2026}))); else ASE.datos.personas.grupos.flatMap(g => g[1]).forEach(i => prueba({geo: 'ES', ind: i[0], anio: 2026}));
    Object.assign(o, m.q); mandosOficial(); pintar(true);
  }
  function lectura() { const r = pin(T().ref), v = oficial(); vaciar(lee); if (v == null) { lee.append(h('p', {text: 'Eurostat no publica esa combinación. Prueba con otro año u otro país.'})); return; } const d = r.v - v; lee.append(h('p', null, h('b', {class: 'medio', text: limpia(Math.abs(d)) + ' puntos'}), h('span', {text: Math.abs(d) < 1.5 ? `separan la cifra oficial de la de ${r.n}. Con estas condiciones, las dos dicen casi lo mismo.` : `separan la cifra oficial de la de ${r.n} (${cifra(r)}). ${d > 0 ? 'La oficial es más baja.' : 'La oficial es más alta.'}`}))); }
  function escalera() {
    const l = T().escalera; vaciar(esc).append(h('h2', {text: 'De una cifra a otra, cambio a cambio'}), h('ol', {class: 'cif__esc', style: '--n:' + l.length}, l.map(([id, t], i) => { const p = pin(id), a = i ? pin(l[i - 1][0]) : null; return h('li', null, h('button', {type: 'button', 'aria-pressed': String(paso === i), onclick: () => { paso = i; sel = a ? [a.id, id] : [id]; pintar(); }}, h('span', {class: 'cif__alt', style: `height:${p.v}%;background:${COL[p.em]}`}), h('b', {class: 'medio', text: (p.aprox ? '~' : '') + num(p.v, dec(p)) + '%'}), a ? h('span', {class: 'cif__dif', text: (p.v >= a.v ? 'sube ' : 'baja ') + limpia(Math.abs(p.v - a.v))}) : h('span', {class: 'cif__dif', text: 'partida'}), h('b', {text: p.n}), h('span', {class: 'nota', text: t}))); })), h('p', {class: 'prosa', text: T().cierre}));
  }
  function pintar() { ASE.estado.cifras = {tema, of, sel}; dibujar(); lectura(); tablaCompara(); escalera(); }
  function ponerTema(id) { tema = id; paso = 0; const t = T(); sel = id === 'empresas' ? ['mck', 'es'] : id === 'personas' ? ['ine26', 'iaon'] : ['estot', 'pwc']; tabs.fijar(id); titulo.textContent = t.t; intro.textContent = t.intro; mandosOficial(); pintar(); }
  ASE.registrar('cifras', {
    montar(v, p) {
      of = Object.fromEntries(C().temas.map(t => [t.id, {...t.oficial}])); carril = h('div', {class: 'cif__r'}); mandos = h('div', {class: 'cif__m'}); compara = h('div', {class: 'cif__c'}); lee = h('div', {class: 'cif__l', 'aria-live': 'polite'}); esc = h('div', {class: 'cif__e'}); titulo = h('h2'); intro = h('p', {class: 'prosa'});
      tabs = segmentos({rotulo: 'Asunto', opciones: C().temas.map(t => [t.id, t.corto]), valor: 'empresas', alCambiar: ponerTema});
      poner(v, [testa({id: 'cifras', titulo: INSTR[3].q, color: 'noche', texto: 'Porque no cuentan lo mismo, ni a los mismos, ni en la misma fecha. Aquí puedes igualar las condiciones una a una y ver cuánto explica cada una.'}),
        h('div', {class: 'cont cuerpo'}, h('div', {class: 'cif__cab'}, tabs, titulo, intro), h('div', null, h('div', {class: 'leyenda'}, h('span', null, h('i', {style: 'background:var(--ue)'}), 'Estadística pública'), h('span', null, h('i', {style: 'background:var(--es)'}), 'Emisor corporativo'), h('span', null, h('i', {style: 'background:var(--f-albero);border-radius:2px'}), 'Cifra oficial móvil')), carril), mandos, lee, compara, esc,
          pieDato({fuente: h('p', null, h('b', {text: 'Fuentes. '}), 'Cada cifra enlaza con su documento en la tabla de comparación. Todas se abrieron el 21 de diciembre de 2026.'), nombre: 'cifras-en-conflicto', numericas: 99, datos: () => ({cab: ['Asunto', 'Quién publica', 'Tipo', 'Cifra (%)', ...C().atributos.map(a => a[1]), 'Fuente', 'Enlace'], filas: C().temas.flatMap(t => t.pines.map(q => [t.corto, q.n, q.em, q.rango ? q.rango.join(' a ') : num(q.v, 1), ...C().atributos.map(a => q[a[0]]), q.src, q.url]))}),
            notas: ['El observatorio no promedia cifras que discrepan. Las explica por emisor, muestra, definición y fecha.', 'La cifra del CIS la calcula el observatorio con los microdatos. No la ha publicado el CIS. La de Microsoft procede del blog del Banco de España, no del informe original.']}), siguiente('cifras'))]);
      alRedimensionar(carril, w => { W = w; dibujar(); }); W = carril.clientWidth || 700; ponerTema(C().temas.some(t => t.id === p[0]) ? p[0] : 'empresas');
    },
    entrar(p) { if (C().temas.some(t => t.id === p[0])) ponerTema(p[0]); }
  });
})();
