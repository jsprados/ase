'use strict';
/* Instrumento: Reglamento de IA. Línea de tiempo con fecha móvil, efectos por perfil y comparación con el calendario original. */
(() => {
  const R = () => ASE.datos.reglamento, INI = Date.UTC(2024, 6, 1), FIN = Date.UTC(2030, 9, 1), DIA = 864e5, ms = f => { const [a, m, d] = f.split('-').map(Number); return Date.UTC(a, m - 1, d); };
  const hoy = () => { const d = new Date(); return limitar(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()), INI, FIN); }, txtFecha = t => { const d = new Date(t); return d.getUTCDate() + ' de ' + MESES[d.getUTCMonth()] + ' de ' + d.getUTCFullYear(); };
  let F, perfil = 'todos', antes = false, linea, lee, lista, W = 0, des, chips, bAntes;
  function pintarLinea() {
    if (!W) return; const H = R().hitos, vert = W < 640, m = vert ? 18 : 26, X = t => m + (t - INI) / (FIN - INI) * (W - 2 * m), k = [], y = 84, alto = antes ? 172 : 132, t = (x, yy, q, o = {}) => s('text', {x, y: yy, fill: 'var(--tinta2)', style: 'font-size:14px', 'text-anchor': 'middle', ...o}, q);
    k.push(s('line', {x1: m, x2: W - m, y1: y, y2: y, stroke: 'var(--off)', 'stroke-width': 8, 'stroke-linecap': 'round'}), s('line', {x1: m, x2: X(F), y1: y, y2: y, stroke: 'var(--f-albero)', 'stroke-width': 8, 'stroke-linecap': 'round'}));
    for (let a = 2025; a <= 2030; a++) k.push(s('line', {x1: X(Date.UTC(a, 0, 1)), x2: X(Date.UTC(a, 0, 1)), y1: y + 10, y2: y + 18, stroke: 'var(--gris)'}), t(X(Date.UTC(a, 0, 1)), y + 36, a));
    if (antes) H.filter(q => q.antes).forEach((q, i) => { const x0 = X(ms(q.antes)), x1 = X(ms(q.f)), h0 = 30 + i * 15; k.push(s('path', {d: `M${x0} ${y + 6}C${x0} ${y + h0 + 34} ${x1} ${y + h0 + 34} ${x1} ${y + 12}`, fill: 'none', stroke: 'var(--es)', 'stroke-width': 2.5, 'stroke-dasharray': '5 4'}), s('circle', {cx: x0, cy: y, r: 6, fill: 'var(--papel)', stroke: 'var(--es)', 'stroke-width': 2.5, 'data-t': q.t + '\nEn el calendario de 2024: ' + fechaLarga(q.antes)})); });
    H.forEach(q => { const x = X(ms(q.f)), ya = ms(q.f) <= F, mio = perfil !== 'todos' && q.r[perfil]; k.push(s('circle', {class: 'reg__p', cx: x, cy: y, r: mio ? 13 : 10, fill: ya ? 'var(--tinta)' : 'var(--papel)', stroke: mio ? 'var(--es)' : 'var(--tinta)', 'stroke-width': mio ? 4 : 2.5, 'data-t': fechaLarga(q.f) + '\n' + q.t, tabindex: 0, role: 'button', 'aria-label': fechaLarga(q.f) + ', ' + q.t, onclick: () => { const e = $('#reg-' + q.f); if (e) e.scrollIntoView({behavior: quieto() ? 'auto' : 'smooth', block: 'center'}); }})); });
    const xf = X(F), et = Math.abs(F - hoy()) < DIA ? 'Hoy' : txtFecha(F), w = anchoTexto(et, 16, 700) + 26, xe = limitar(xf, w / 2 + 2, W - w / 2 - 2);
    k.push(s('g', {class: 'reg__asa'}, s('line', {x1: xf, x2: xf, y1: 40, y2: y + 8, stroke: 'var(--tinta)', 'stroke-width': 2.5}), s('rect', {x: xe - w / 2, y: 6, width: w, height: 34, rx: 3, fill: 'var(--f-albero)'}), s('text', {x: xe, y: 29, 'text-anchor': 'middle', fill: '#161c4f', style: 'font-size:16px;font-weight:700'}, et)));
    const svg = s('svg', {viewBox: `0 0 ${W} ${alto}`, width: W, height: alto, role: 'group', 'aria-label': 'Línea de tiempo del Reglamento, de 2024 a 2030'}, k);
    /* El gráfico se redibuja al mover: se mide siempre el que está en pantalla. */
    const mover = e => { const b = linea.firstElementChild.getBoundingClientRect(), q = INI + (e.clientX - b.left - m) / (W - 2 * m) * (FIN - INI); F = Math.round(limitar(q, INI, FIN) / DIA) * DIA; pintar(); };
    svg.addEventListener('pointerdown', e => { if (e.target.closest('.reg__p')) return; const b = svg.getBoundingClientRect(); if (Math.abs(e.clientX - b.left - xf) > 60 && e.clientY - b.top > 44) return; e.preventDefault(); capturar(linea, e); const mv = z => { z.preventDefault(); mover(z); }, fin = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', fin); removeEventListener('pointercancel', fin); }; addEventListener('pointermove', mv, {passive: false}); addEventListener('pointerup', fin); addEventListener('pointercancel', fin); });
    vaciar(linea).append(svg);
  }
  function pintar() {
    ASE.estado.reglamento = {perfil, antes}; const H = R().hitos, ya = H.filter(q => ms(q.f) <= F), no = H.filter(q => ms(q.f) > F), prox = no[0], es = Math.abs(F - hoy()) < DIA; des.fijar((F - INI) / DIA);
    vaciar(lee).append(h('p', null, h('b', {class: 'medio', text: ya.length + ' de ' + H.length}), h('span', {text: `plazos ${es ? 'cumplidos' : 'se habrán cumplido o se habían cumplido'} el ${txtFecha(F)}. ` + (prox ? `${es ? 'Faltan' : 'Desde esa fecha faltarían'} ${miles((ms(prox.f) - F) / DIA)} días para el siguiente: ${minus(prox.t)}.` : 'No queda ninguno.')})));
    const it = q => { const nota = q.r[perfil], sin = perfil !== 'todos' && !nota; return h('li', {id: 'reg-' + q.f, class: 'reg__i' + (sin ? ' sin' : '')}, h('p', {class: 'reg__f', text: fechaLarga(q.f)}), h('div', null, h('h3', {text: q.t}), sin ? null : h('p', {text: q.p}), nota ? h('p', {class: 'reg__n'}, h('b', {text: R().perfiles.find(p => p[0] === perfil)[1] + '. '}), nota) : null, perfil === 'todos' ? h('ul', {class: 'reg__q'}, Object.keys(q.r).map(p => h('li', null, h('b', {text: R().perfiles.find(z => z[0] === p)[1] + '. '}), q.r[p]))) : null, h('p', {class: 'nota', text: 'Base legal: ' + q.art + (q.antes ? '. En el calendario de 2024 era el ' + fechaLarga(q.antes) + '.' : '.')}))); };
    vaciar(lista).append(h('section', null, h('h2', {text: 'Ya se aplica'}), ya.length ? h('ol', null, ya.slice().reverse().map(it)) : h('p', {class: 'nota', text: 'Nada todavía en esta fecha.'})), h('section', null, h('h2', {text: 'Todavía no'}), no.length ? h('ol', null, no.map(it)) : h('p', {class: 'nota', text: 'Todo el calendario se ha cumplido.'})));
    $$('button', chips).forEach(b => b.setAttribute('aria-pressed', b.dataset.v === perfil)); bAntes.setAttribute('aria-pressed', antes); pintarLinea();
  }
  ASE.registrar('reglamento', {
    montar(v, p) {
      const g = ASE.estado.reglamento || {}; perfil = R().perfiles.some(z => z[0] === p[0]) ? p[0] : g.perfil || 'todos'; antes = !!g.antes; F = hoy(); linea = h('div', {class: 'reg__l'}); lee = h('div', {class: 'reg__lee', 'aria-live': 'polite'}); lista = h('div', {class: 'reg__2'});
      chips = h('div', {class: 'chips', role: 'group', 'aria-label': 'Ver para'}, R().perfiles.map(z => h('button', {class: 'chip', type: 'button', 'data-v': z[0], text: z[1], onclick: () => { perfil = z[0]; pintar(); }})));
      bAntes = h('button', {class: 'chip', type: 'button', text: 'Comparar con el calendario de 2024', onclick: () => { antes = !antes; pintar(); }});
      des = deslizador({rotulo: 'Fecha', min: 0, max: (FIN - INI) / DIA, paso: 1, valor: (F - INI) / DIA, formato: x => txtFecha(INI + x * DIA), alCambiar: x => { F = INI + x * DIA; pintar(); }});
      poner(v, [testa({id: 'reglamento', titulo: INSTR[6].q, color: 'noche', texto: 'La ley europea entró en vigor en 2024, pero obliga por tramos hasta 2030. En julio de 2026 la Unión retrasó una parte. Mueve la fecha y elige quién eres.'}),
        h('div', {class: 'cont cuerpo'}, chips, h('div', null, linea, des, h('div', {class: 'chips'}, h('button', {class: 'chip', type: 'button', text: 'Volver a hoy', onclick: () => { F = hoy(); pintar(); }}), bAntes)), lee, lista,
          pieDato({fuente: h('p', null, h('b', {text: 'Fuentes. '}), R().fuentes.map((f, i) => [i ? '; ' : '', h('a', {href: f[1], rel: 'noopener', text: f[0]})]).flat(), '. Artículos leídos el 21 de diciembre de 2026.'), nombre: 'reglamento-ia-plazos', numericas: 99, enlace: () => 'reglamento-' + perfil, datos: () => ({cab: ['Fecha', 'Plazo', 'Base legal', 'Fecha en el calendario de 2024', 'Qué cambia'], filas: R().hitos.map(q => [q.f, q.t, q.art, q.antes || '', q.p])}),
            notas: ['Es un resumen divulgativo y no sirve como asesoramiento jurídico. Lo que vale es el texto publicado en el Diario Oficial.', 'Que el derecho a pedir explicaciones (art. 86) cobre efecto en diciembre de 2027 es lectura del observatorio: depende de la clasificación de alto riesgo, que empieza entonces.']}), siguiente('reglamento'))]);
      alRedimensionar(linea, w => { W = w; pintarLinea(); }); W = linea.clientWidth || 700; pintar();
    },
    entrar(p) { if (R().perfiles.some(z => z[0] === p[0])) { perfil = p[0]; pintar(); } }
  });
})();
