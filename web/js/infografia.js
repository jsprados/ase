'use strict';
/* Infografías: un mismo formato para las que acompañan a una reseña y para el dato oficial de cada día.
   La ficha {forma, titulo, sub, unidad, datos, leer, fuente, url} se escribe en JSON y aquí se dibuja. */
const infografia = (() => {
  const SVG = 'http://www.w3.org/2000/svg';
  const e = (t, at, ...hijos) => {
    const n = at && at.svg ? document.createElementNS(SVG, t) : document.createElement(t);
    for (const k in at || {}) { if (k === 'svg' || at[k] == null || at[k] === false) continue; if (k === 'texto') n.textContent = at[k]; else n.setAttribute(k, at[k]); }
    hijos.flat(Infinity).forEach(x => { if (x != null && x !== false) n.appendChild(x.nodeType ? x : document.createTextNode(String(x))); });
    return n;
  };
  const sv = (t, at, ...h) => e(t, {svg: 1, ...at}, ...h);
  /* En inglés cambian los pocos rótulos que pone este fichero y la forma de escribir las cifras. La ficha llega ya traducida. */
  const EN = {'sin dato': 'no data', 'Valor': 'Value', 'Mínimo': 'Lowest', 'Máximo': 'Highest', 'Porcentaje': 'Percentage', 'Total': 'Total', 'Cómo leer este dato': 'How to read this figure', 'Ver los datos': 'See the data', 'Fuente: ': 'Source: ', ' y ': ' and ', ' a ': ' to '};
  const ingles = () => document.documentElement.lang === 'en', r = t => ingles() ? EN[t] : t;
  const cifra = (v, g) => {
    if (v == null) return r('sin dato');
    const d = g.dec != null ? g.dec : Number.isInteger(v) ? 0 : 1, t = Number(v).toFixed(d).split('.');
    return t[0].replace(/\B(?=(\d{3})+(?!\d))/g, ingles() ? ',' : '.') + (t[1] ? (ingles() ? '.' : ',') + t[1] : '') + (g.unidad === '%' ? '%' : '');
  };
  const conUnidad = (v, g) => cifra(v, g) + (g.unidad && g.unidad !== '%' ? ' ' + g.unidad : '');
  const tope = (g, l) => g.max || (g.unidad === '%' && Math.max(...l) > 50 ? 100 : Math.max(...l, 1e-9) * 1.06);

  /* Barras: una fila por categoría, con el valor escrito al final. */
  function barras(g) {
    const m = tope(g, g.datos.map(d => d.v)), algo = g.datos.some(d => d.d);
    return e('div', {class: 'if__barras'}, g.datos.map(d => e('div', {class: 'if__fila' + (d.d || !algo ? ' es-clave' : '')}, e('span', {class: 'if__n', texto: d.n}), e('span', {class: 'if__carril'}, e('i', {style: `width:${Math.max(.6, d.v / m * 100).toFixed(1)}%`})), e('b', {texto: cifra(d.v, g)}))));
  }
  /* Cien personas en un hemiciclo, el mismo dibujo que la marca. */
  function cien(g) {
    const p = []; [12, 16, 20, 24, 28].forEach((n, f) => { for (let k = 0; k < n; k++) { const a = (177 - k * 174 / (n - 1)) * Math.PI / 180, r = 78 + f * 27.5; p.push([200 + r * Math.cos(a), 196 - r * Math.sin(a), a, f]); } });
    p.sort((a, b) => b[2] - a[2] || a[3] - b[3]);
    let k = 0; const quien = []; g.datos.forEach((d, i) => { for (let j = Math.round(d.v); j > 0 && k < 100; j--, k++) quien.push(i); });
    return e('div', {class: 'if__cien'}, sv('svg', {viewBox: '0 0 400 208', 'aria-hidden': 'true'}, p.map((q, i) => sv('g', {transform: `translate(${q[0].toFixed(1)} ${q[1].toFixed(1)})`, class: 'if__p' + (quien[i] == null ? '' : ' if__p' + quien[i])}, sv('path', {d: 'M-7.6 9.6C-7.6 3.4-4.4 1.2 0 1.2S7.6 3.4 7.6 9.6Z'}), sv('circle', {cy: -4.6, r: 4.7})))),
      e('ul', {class: 'if__ley'}, g.datos.map((d, i) => e('li', {class: 'if__p' + i}, e('b', {texto: cifra(d.v, g)}), ' ' + d.n)), g.resto ? e('li', null, e('b', {texto: cifra(100 - g.datos.reduce((a, d) => a + d.v, 0), g)}), ' ' + g.resto) : null));
  }
  /* Dos medidas de lo mismo: antes y después, o un grupo frente a otro. */
  function pares(g) {
    const m = tope(g, g.datos.flatMap(d => [d.a, d.b])), algo = g.datos.some(d => d.d);
    return e('div', {class: 'if__pares'}, e('p', {class: 'if__ley'}, e('span', {class: 'if__a', texto: g.series[0]}), e('span', {class: 'if__b', texto: g.series[1]})), g.datos.map(d => {
      const x = v => v / m * 100, i = Math.min(x(d.a), x(d.b)), f = Math.max(x(d.a), x(d.b));
      return e('div', {class: 'if__fila' + (d.d || !algo ? ' es-clave' : '')}, e('span', {class: 'if__n', texto: d.n}), e('span', {class: 'if__carril if__carril--par'}, e('i', {style: `left:${i.toFixed(1)}%;width:${(f - i).toFixed(1)}%`}), e('u', {style: `left:${x(d.a).toFixed(1)}%`}), e('s', {style: `left:${x(d.b).toFixed(1)}%`})), e('b', null, cifra(d.a, g), e('small', {texto: r(' y ')}), cifra(d.b, g)));
    }));
  }
  /* Respuestas de una pregunta: cada fila suma cien. */
  function apilada(g) {
    const cl = i => 'if__o if__o' + (g.destaca === i ? '-clave' : i % 6);
    return e('div', {class: 'if__apil'}, g.filas.map(f => e('div', {class: 'if__fila if__fila--ap'}, f.n ? e('span', {class: 'if__n', texto: f.n}) : null, e('span', {class: 'if__pila'}, f.v.map((v, i) => v ? e('i', {class: cl(i), style: `flex:${v} 1 0`}, v >= 9 ? cifra(v, {...g, dec: 0}) : '') : null)))),
      e('ul', {class: 'if__ley if__ley--ap'}, g.opciones.map((o, i) => e('li', null, e('i', {class: cl(i)}), o, g.filas.length === 1 ? e('b', {texto: ' ' + cifra(g.filas[0].v[i], g)}) : null))));
  }
  /* Serie en el tiempo, con el último valor escrito. */
  function linea(g) {
    const W = 520, H = 250, n = g.x.length, sola = g.series.length === 1, todos = g.series.flatMap(q => q.v).filter(v => v != null), m = g.max || Math.max(...todos) * (sola ? 1.2 : 1.14), dcha = sola ? 40 : 86, X = i => (sola ? 28 : 8) + i / (n - 1) * (W - dcha - (sola ? 28 : 0)), Y = v => H - 34 - v / m * (H - 62), algo = g.series.some(q => q.d);
    const fin = g.series.map((q, i) => ({i, y: Y(q.v[n - 1]), q})).sort((a, b) => a.y - b.y); fin.forEach((f, i) => { if (i && f.y - fin[i - 1].y < 40) f.y = fin[i - 1].y + 40; });
    const rotulos = sola ? g.series[0].v.map((v, i) => v == null || (n > 6 && i && i !== n - 1) ? null : sv('text', {x: X(i), y: Y(v) - 13, 'text-anchor': 'middle', class: 'if__v' + (i === n - 1 ? '' : ' if__v2')}, cifra(v, g)))
      : fin.map(f => sv('g', {class: 'if__fin' + (f.q.d || !algo ? ' es-clave' : '')}, sv('text', {x: X(n - 1) + 12, y: f.y + 3, class: 'if__v'}, cifra(f.q.v[n - 1], g)), sv('text', {x: X(n - 1) + 12, y: f.y + 18, class: 'if__x'}, f.q.n)));
    return e('div', {class: 'if__linea'}, sv('svg', {viewBox: `0 0 ${W} ${H}`, 'aria-hidden': 'true'}, sv('line', {x1: X(0), x2: X(n - 1), y1: Y(0), y2: Y(0), class: 'if__eje'}), g.x.map((a, i) => i === 0 || i === n - 1 || n <= 6 ? sv('text', {x: X(i), y: H - 10, 'text-anchor': sola ? 'middle' : i === 0 ? 'start' : i === n - 1 ? 'end' : 'middle', class: 'if__x'}, a) : null),
      g.series.map(q => sv('path', {d: q.v.map((v, i) => v == null ? '' : (i && q.v[i - 1] != null ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(v).toFixed(1)).join(''), class: 'if__tr' + (q.d || !algo ? ' es-clave' : '')})), g.series.map(q => q.v.map((v, i) => v == null || (!sola && i !== n - 1) ? null : sv('circle', {cx: X(i), cy: Y(v), r: 5.5, class: 'if__pt' + (q.d || !algo ? ' es-clave' : '')}))), rotulos));
  }
  function columnas(g) {
    const m = tope(g, g.datos.map(d => d.v)), algo = g.datos.some(d => d.d);
    return e('div', {class: 'if__cols', style: `--n:${g.datos.length}`}, g.datos.map(d => e('div', {class: d.d || !algo ? 'es-clave' : null}, e('b', {texto: cifra(d.v, g)}), e('i', {style: `height:${Math.max(2, d.v / m * 150).toFixed(0)}px`}), e('span', {texto: d.n}))));
  }
  /* Estimación con su intervalo. */
  function rango(g) {
    const m = tope(g, g.datos.map(d => d.hi)), algo = g.datos.some(d => d.d), x = v => (v / m * 100).toFixed(1);
    return e('div', {class: 'if__pares'}, g.datos.map(d => e('div', {class: 'if__fila' + (d.d || !algo ? ' es-clave' : '')}, e('span', {class: 'if__n', texto: d.n}), e('span', {class: 'if__carril if__carril--par'}, e('i', {style: `left:${x(d.lo)}%;width:${(d.hi - d.lo) / m * 100}%`}), e('s', {style: `left:${x(d.v)}%`})), e('b', null, cifra(d.v, g), e('small', {texto: ` (${cifra(d.lo, g)}${r(' a ')}${cifra(d.hi, g)})`})))));
  }
  const numero = g => e('div', {class: 'if__num'}, g.datos.map((d, i) => e('p', {class: i ? 'if__num2' : null}, e('b', {texto: conUnidad(d.v, g)}), e('span', {texto: d.n}))));
  const FORMAS = {barras, cien, pares, apilada, linea, columnas, rango, numero};

  /* La misma información en una tabla, para quien no ve el dibujo o quiere copiarla. */
  function filas(g) {
    if (g.forma === 'linea') return [['', ...g.x], ...g.series.map(q => [q.n, ...q.v.map(v => cifra(v, g))])];
    if (g.forma === 'apilada') return [['', ...g.opciones], ...g.filas.map(f => [f.n || r('Total'), ...f.v.map(v => cifra(v, g))])];
    if (g.forma === 'pares') return [['', ...g.series], ...g.datos.map(d => [d.n, cifra(d.a, g), cifra(d.b, g)])];
    if (g.forma === 'rango') return [['', r('Valor'), r('Mínimo'), r('Máximo')], ...g.datos.map(d => [d.n, cifra(d.v, g), cifra(d.lo, g), cifra(d.hi, g)])];
    return [['', g.unidad === '%' ? r('Porcentaje') : g.unidad || r('Valor')], ...g.datos.map(d => [d.n, cifra(d.v, g)])];
  }
  const enPalabras = g => { const f = filas(g); return f.slice(1).map(x => x[0] + ': ' + x.slice(1).map((v, i) => (f[0].length > 2 ? f[0][i + 1] + ' ' : '') + v).join(', ')).join('. '); };
  return function (g, op = {}) {
    if (!g || !FORMAS[g.forma]) return null;
    if (g.dec == null && g.forma !== 'numero') { const v = JSON.stringify([g.datos, g.series, g.filas]).match(/(?<=[:,[])-?\d+(?:\.\d+)?(?=[,}\]])/g) || []; g = {...g, dec: v.some(x => x.includes('.')) ? 1 : 0}; }
    let dib; try { dib = FORMAS[g.forma](g); } catch (x) { return null; }
    const dicho = enPalabras(g); if (typeof traducir === 'function') traducir.propio(dicho); // los datos ya vienen en su lengua
    dib.setAttribute('role', 'img'); dib.setAttribute('aria-label', dicho);
    const t = filas(g), d = e('details', {class: 'if__mas'}, e('summary', {texto: r(g.leer ? 'Cómo leer este dato' : 'Ver los datos')}), g.leer ? e('p', {texto: g.leer}) : null, e('div', {class: 'if__tabla', tabindex: '0', role: 'region', 'aria-label': g.titulo}, e('table', null, e('thead', null, e('tr', null, t[0].map(c => c ? e('th', {scope: 'col', texto: c}) : e('td')))), e('tbody', null, t.slice(1).map(f => e('tr', null, f.map((c, i) => e(i ? 'td' : 'th', {scope: i ? null : 'row', texto: c}))))))));
    return e('figure', {class: `if if--${op.tema || 'claro'} if--f-${g.forma}` + (op.ancha ? ' if--ancha' : '')}, e('figcaption', null, e(op.titulo || 'h3', {class: 'if__t', texto: g.titulo}), g.sub ? e('p', {class: 'if__s', texto: g.sub}) : null), dib,
      e('div', {class: 'if__pie'}, d, e('p', {class: 'if__f'}, r('Fuente: '), /^https:\/\//.test(g.url || '') ? e('a', {href: g.url, rel: 'noopener', texto: g.fuente}) : g.fuente, g.donde ? ', ' + g.donde : '', '.')));
  };
})();
