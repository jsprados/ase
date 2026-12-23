'use strict';
/* Instrumento: tu opinión. Ocho preguntas parafraseadas del estudio 3495 del CIS y su distribución por grupos. Las respuestas no salen de la página. */
(() => {
  const D = () => ASE.datos.opinion, Q = () => D().preguntas, R = {}; let i = 0, g = 'total', caja, lateral;
  const gn = id => D().grupos.find(x => x[0] === id)[1], margen = ne => 196 * Math.sqrt(.25 / ne);
  const frecuente = q => { const p = q.r[g].p; return q.escala ? null : p.indexOf(Math.max(...p)); };
  function tarjeta() {
    const q = Q()[i], res = R[q.id], ya = res != null, p = q.r[g].p, max = Math.max(...p), resto = Math.max(0, 100 - p.reduce((a, b) => a + b, 0));
    const pulsa = k => { R[q.id] = k; pintar(); const b = $('.op__sig', caja); if (b) b.focus({preventScroll: true}); };
    const cuerpo = q.escala
      ? h('div', {class: 'op__esc' + (ya ? ' ya' : ''), role: 'group', 'aria-label': 'Escala del 1 al 10'}, q.o.map((o, k) => h('button', {type: 'button', class: res === k ? 'mia' : null, 'aria-pressed': String(res === k), onclick: () => pulsa(k)}, ya ? h('span', {class: 'op__col'}, h('small', {text: num(p[k], 0) + '%'}), h('i', {style: `height:${p[k] / max * 100}%`})) : null, h('b', {text: o}))), h('p', {class: 'nota', text: '1, totalmente incómodo'}), h('p', {class: 'nota', text: '10, totalmente cómodo'}))
      : h('div', {class: 'op__ops' + (ya ? ' ya' : '')}, q.o.map((o, k) => h('button', {type: 'button', class: res === k ? 'mia' : null, 'aria-pressed': String(res === k), onclick: () => pulsa(k)}, h('i', {style: `width:${ya ? p[k] : 0}%`}), h('span', {text: o}), ya ? h('b', {text: num(p[k], 0) + '%'}) : null)));
    return h('div', {class: 'op__t'}, h('div', {class: 'op__pasos', 'aria-hidden': 'true'}, Q().map((z, k) => h('i', {class: (k === i ? 'act ' : '') + (R[z.id] != null ? 'hecho' : '')}))), h('p', {class: 'nota', text: 'Pregunta ' + (i + 1) + ' de ' + Q().length}), h('h2', {text: q.t}), cuerpo,
      h('div', {class: 'op__lee', 'aria-live': 'polite'}, ya ? h('p', null, h('b', {text: comentario(q, res)}), q.escala ? '' : ' ' + (resto >= .5 ? 'El ' + num(resto, 0) + '% restante no contesta o da otra respuesta.' : '')) : h('p', {class: 'nota', text: 'Elige una respuesta y verás cuántas personas dieron la misma.'})),
      h('div', {class: 'chips'}, i ? h('button', {class: 'boton', type: 'button', text: 'Anterior', onclick: () => { i--; pintar(); }}) : null, h('button', {class: 'boton boton--lleno op__sig', type: 'button', text: i < Q().length - 1 ? (ya ? 'Siguiente pregunta' : 'Saltar') : 'Ver el resumen', onclick: () => { i++; pintar(); }})));
  }
  function comentario(q, k) {
    const p = q.r[g].p, quien = g === 'total' ? 'cien personas' : 'cien personas de este grupo';
    if (q.escala) { const men = p.slice(0, k).reduce((a, b) => a + b, 0), may = p.slice(k + 1).reduce((a, b) => a + b, 0); return `De cada ${quien}, ${num(p[k], 0)} dieron un ${k + 1}, ${num(men, 0)} se sentirían peor que tú y ${num(may, 0)}, mejor. La media es ${num(q.media[g], 1)}.`; }
    const f = frecuente(q); return `De cada ${quien}, ${num(p[k], 0)} respondieron lo mismo que tú. ` + (f === k ? 'Es la respuesta más frecuente.' : 'La más frecuente fue «' + q.o[f] + '».');
  }
  function resumen() {
    const hechas = Q().filter(q => R[q.id] != null), cerr = hechas.filter(q => !q.escala), igual = cerr.filter(q => frecuente(q) === R[q.id]).length, sale = cerr.map(q => [q, q.r[g].p[R[q.id]]]).sort((a, b) => b[1] - a[1]);
    return h('div', {class: 'op__t'}, h('div', {class: 'op__pasos', 'aria-hidden': 'true'}, Q().map(z => h('i', {class: R[z.id] != null ? 'hecho' : ''}))),
      hechas.length ? h('h2', {text: cerr.length ? `Das la respuesta más frecuente en ${igual} de ${cerr.length} preguntas` : 'Tu resumen'}) : h('h2', {text: 'Así respondió la gente'}),
      cerr.length > 1 ? h('p', {class: 'prosa', text: `Tu opinión más compartida es sobre «${sale[0][0].corta.toLowerCase()}»: la tienen ${num(sale[0][1], 0)} de cada 100. La menos, sobre «${sale[sale.length - 1][0].corta.toLowerCase()}»: ${num(sale[sale.length - 1][1], 0)} de cada 100.`}) : null,
      h('ul', {class: 'op__lista'}, Q().map((q, k) => { const p = q.r[g].p, r = R[q.id]; return h('li', null, h('button', {type: 'button', onclick: () => { i = k; pintar(); }}, h('b', {text: q.corta}), h('span', {class: 'nota', text: r == null ? 'Sin responder' : 'Tu respuesta: ' + q.o[r]})), h('span', {class: 'op__tira', 'aria-hidden': 'true'}, p.map((v, n) => h('i', {class: r === n ? 'mia' : '', style: `flex:${v} 0 0;--k:${n / (p.length - 1)}`, 'data-t': q.o[n] + (q.escala ? ' en la escala' : '') + '\n' + pct(v, 1)}))), h('b', {class: 'op__p', text: r == null ? '' : num(p[r], 0) + '%'})); })),
      h('div', {class: 'chips'}, h('button', {class: 'boton', type: 'button', text: 'Volver a empezar', onclick: () => { Object.keys(R).forEach(k => delete R[k]); i = 0; pintar(); }})));
  }
  /* Distancias entre grupos que superan el error de muestreo aproximado, con el tamaño efectivo de cada grupo. */
  function distancias() {
    const PAR = [['e1', 'e4'], ['s3', 's1'], ['h', 'm'], ['u1', 'u0']], l = [];
    Q().forEach(q => { let m = null; PAR.forEach(([a, b]) => q.o.forEach((o, k) => { const p = q.r[a].p[k] / 100, r = q.r[b].p[k] / 100, d = p - r, err = 1.96 * Math.sqrt(p * (1 - p) / q.r[a].ne + r * (1 - r) / q.r[b].ne); if (Math.abs(d) > err && (!m || Math.abs(d) > Math.abs(m.d))) m = {q, o, a, b, p: p * 100, r: r * 100, d}; })); if (m) l.push(m); });
    return l.sort((x, y) => Math.abs(y.d) - Math.abs(x.d)).slice(0, 6);
  }
  function pintar() { vaciar(caja).append(i < Q().length ? tarjeta() : resumen()); const q = Q()[Math.min(i, Q().length - 1)], r = q.r[g]; $('#op-n').textContent = `${miles(r.n)} entrevistas en este grupo. Margen de error aproximado: ${num(margen(r.ne), 1)} puntos.`; }
  ASE.registrar('opinion', {
    montar(v) {
      caja = h('div', {class: 'op__c'}); const dist = distancias();
      lateral = h('aside', {class: 'op__a'}, desplegable({rotulo: 'Compárate con', opciones: D().grupos, valor: g, alCambiar: x => { g = x; pintar(); }}), h('p', {class: 'nota', id: 'op-n'}), h('p', {class: 'nota'}, h('b', {text: 'Tus respuestas no se guardan. '}), 'No salen de esta página y desaparecen al cerrarla.'), h('button', {class: 'boton boton--llano', type: 'button', text: 'Ver los resultados sin responder', onclick: () => { i = Q().length; pintar(); }}));
      poner(v, [testa({id: 'opinion', titulo: INSTR[2].q, color: 'albero', texto: 'Responde ocho preguntas que el CIS hizo por teléfono a 4.004 personas en febrero de 2025. Después de cada una verás cuántas piensan como tú.'}),
        h('div', {class: 'cont cuerpo'}, h('div', {class: 'op'}, caja, lateral),
          h('div', {class: 'op__d'}, h('h2', {text: 'Donde más discrepan los grupos'}), h('p', {class: 'prosa', text: 'En cada pregunta, la mayor distancia entre jóvenes y mayores, estudios altos y bajos, hombres y mujeres, o quienes han usado estas herramientas y quienes no. Se muestran las seis más grandes que superan el error de la muestra.'}), h('ol', {class: 'op__dl'}, dist.map(x => { const t = (id, val, c) => h('p', {class: 'op__g'}, h('span', {text: gn(id)}), h('i', {style: `width:${val / 75 * 100}%;background:${c}`}), h('b', {text: num(val, 0) + '%'})); return h('li', null, h('h3', {text: x.q.corta + ': «' + (x.q.escala ? x.o + ' de 10' : x.o) + '»'}), t(x.a, x.p, 'var(--es)'), t(x.b, x.r, 'var(--ue)')); }))),
          pieDato({fuente: fuenteP('CIS, estudio 3495, «Inteligencia artificial», del 6 al 15 de febrero de 2025. Porcentajes calculados por el observatorio con los microdatos y el peso oficial. Los totales coinciden al decimal con los marginales publicados.', D().url), nombre: 'opinion-cis-3495', numericas: 2,
            datos: () => ({cab: ['Pregunta', 'Respuesta', ...D().grupos.map(x => x[1])], filas: Q().flatMap(q => q.o.map((o, k) => [q.corta + ' (' + q.ref + ')', o, ...D().grupos.map(x => q.r[x[0]].p[k])]))}),
            notas: ['Responden quienes habían oído hablar de las herramientas de IA que crean textos, imágenes o código, y quienes no supieron decirlo: 3.880 entrevistas, que por la ponderación equivalen a 1.545. Quedan fuera quienes no las conocían.', 'Las preguntas están resumidas. La redacción exacta está en el cuestionario del CIS.', 'Son datos de febrero de 2025. El uso ha crecido mucho desde entonces y la opinión puede haber cambiado.']}), siguiente('opinion'))]); pintar();
    }
  });
})();
