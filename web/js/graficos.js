'use strict';
/* Geometría de la marca (hemiciclo de doce sectores), cien asientos y portadas compuestas. */
const G180 = Math.PI / 180, HUECO = 3.4, PASO = (180 - 11 * HUECO) / 12;
const DOCE = Array.from({length: 12}, (_, i) => i);
/* Ángulos (en grados, de izquierda a derecha) del sector i. */
const anguloIni = i => 180 - i * (PASO + HUECO), anguloFin = i => anguloIni(i) - PASO, anguloMed = i => anguloIni(i) - PASO / 2;
const polar = (cx, cy, r, g) => [cx + r * Math.cos(g * G180), cy - r * Math.sin(g * G180)];
function sectorD(i, cx, cy, R, r, holgura = 0) {
  const p = (rad, g) => polar(cx, cy, rad, g).map(v => v.toFixed(2)).join(' ');
  const a = anguloIni(i) + holgura, b = anguloFin(i) - holgura;
  return `M${p(R, a)}A${R} ${R} 0 0 1 ${p(R, b)}L${p(r, b)}A${r} ${r} 0 0 0 ${p(r, a)}Z`;
}
const hemiD = (cuales, cx, cy, R, r) => cuales.map(i => sectorD(i, cx, cy, R, r)).join('');
const indices = ords => (ords || []).map(n => n - 1).filter(i => i >= 0 && i < 12);
$('#marca-hemi').setAttribute('d', hemiD(DOCE, 50, 50, 50, 27));

const ORDEN = n => ASE.datos.portada.ordenes[n - 1];
function hemiMini(ords, propuesta) {
  const on = indices(ords), off = DOCE.filter(i => !on.includes(i));
  return s('svg', {class: 'hemi-mini', viewBox: '0 0 100 50', role: 'img', 'aria-label': 'Ámbitos: ' + (on.length ? on.map(i => ORDEN(i + 1).corto).join(', ') : 'sin asignar'),
    'data-t': (propuesta ? 'Ámbitos propuestos, sin validar\n' : 'Ámbitos\n') + (on.length ? on.map(i => ORDEN(i + 1).largo).join('\n') : 'Sin asignar')},
    s('path', {fill: 'var(--off)', d: hemiD(off, 50, 50, 50, 28)}), s('path', {fill: 'var(--es)', d: hemiD(on, 50, 50, 50, 28)}));
}

/* Cien asientos en cinco filas (12, 16, 20, 24 y 28), numerados de izquierda a derecha. */
const FILAS = [12, 16, 20, 24, 28];
function asientos(cx, cy, R0, dr) {
  const l = [];
  FILAS.forEach((n, f) => { for (let k = 0; k < n; k++) { const g = 180 - 3 - k * (174 / (n - 1)), [x, y] = polar(cx, cy, R0 + f * dr, g); l.push({x, y, g, f}); } });
  return l.sort((a, b) => b.g - a.g || a.f - b.f);
}
/* Un hemiciclo de cien personas. Devuelve el svg con un método llenar(v). */
function camara({v = 0, color = 'var(--es)', etiqueta = '', off = 'var(--off)'}) {
  const pts = asientos(200, 196, 78, 27.5);
  const g = pts.map(p => s('g', {transform: `translate(${p.x.toFixed(1)} ${p.y.toFixed(1)})`}, s('path', {d: 'M-7.6 9.6C-7.6 3.4-4.4 1.2 0 1.2S7.6 3.4 7.6 9.6Z'}), s('circle', {cy: -4.6, r: 4.7})));
  const svg = s('svg', {class: 'camara', viewBox: '0 0 400 210', role: 'img'}, g);
  const rot = etiqueta;
  svg.llenar = (val, animar) => {
    const n = val == null ? 0 : Math.round(val);
    g.forEach((e, i) => { e.style.transitionDelay = animar && !quieto() ? (Math.abs(i - (svg.n || 0)) * 7) + 'ms' : '0ms'; e.setAttribute('fill', i < n ? color : off); });
    svg.n = n; svg.setAttribute('aria-label', (rot ? rot + ': ' : '') + (val == null ? 'sin dato' : n + ' de cada 100'));
  };
  svg.llenar(v); return svg;
}

/* ---------- portadas compuestas ---------- */
const FT = '"Ibarra Real Nova",Georgia,serif', FU = 'Archivo,"Helvetica Neue",Arial,sans-serif';
const ESTILOS = {
  'libro': {n: 'Libro', fondo: '#2a37a6', tinta: '#f5f6fb', sub: '#d9dcf3', off: '#4753b6', on: '#e9ad3c'},
  'capítulo': {n: 'Capítulo', fondo: '#161c4f', tinta: '#f5f6fb', sub: '#c9cdea', off: '#2f3672', on: '#e9ad3c'},
  'informe': {n: 'Informe', fondo: '#e9ad3c', tinta: '#161c4f', sub: '#3a3f6b', off: '#d39a2f', on: '#161c4f'},
  'artículo': {n: 'Artículo', fondo: '#ffffff', tinta: '#161c4f', sub: '#585e86', off: '#dfe2f3', on: '#b4472e', borde: '#cfd3e6', banda: '#2a37a6'},
  'preprint': {n: 'Preprint', fondo: '#ffffff', tinta: '#161c4f', sub: '#585e86', off: '#dfe2f3', on: '#2a37a6', borde: '#cfd3e6', banda: '#b4472e'},
  'encuesta': {n: 'Encuesta', fondo: '#a83f28', tinta: '#ffffff', sub: '#fbe0d6', off: '#bd5c45', on: '#f5f6fb'},
  'dato': {n: 'Dato', fondo: '#161c4f', tinta: '#f5f6fb', sub: '#c9cdea', on: '#e9ad3c'}};
const txt = (x, y, fill, fam, tam, peso, t, ancla) => s('text', {x, y, fill, style: `font-family:${fam};font-size:${tam}px;font-weight:${peso}`, 'text-anchor': ancla}, t);
function partir(t, porLinea, max) {
  const lin = []; let act = '';
  String(t || '').replace(/\s+([:;?!»])/g, '\u00a0$1').split(/[ \n\t]+/).forEach(p => { if (act && (act + ' ' + p).length > porLinea) { lin.push(act); act = p; } else act = act ? act + ' ' + p : p; });
  if (act) lin.push(act);
  if (lin.length > max) { lin.length = max; lin[max - 1] = lin[max - 1].replace(/[\s,;:.(]*\S*$/, '') + '…'; if (lin[max - 1] === '…') { lin.pop(); lin[max - 2] = lin[max - 2].replace(/[\s,;:.(]+$/, '') + '…'; } }
  return lin;
}
function graficoDato(g, E, k) {
  const gx = 24, gw = 192, gy = 246, gh = 58;
  k.push(s('line', {x1: gx, x2: gx + gw, y1: gy + gh + .5, y2: gy + gh + .5, stroke: E.sub, 'stroke-opacity': .5}));
  if (g.t === 'linea') {
    const n = g.x.length, max = Math.max(...g.es, ...g.ue) * 1.12, X = a => gx + 4 + (a - g.x[0]) / (g.x[n - 1] - g.x[0]) * (gw - 8), Y = v => gy + gh - v / max * gh;
    [['ue', '#7c90f2', 'UE-27'], ['es', '#e2704c', 'España']].forEach((q, i) => {
      k.push(s('polyline', {fill: 'none', stroke: q[1], 'stroke-width': 2.5, 'stroke-linejoin': 'round', points: g.x.map((a, j) => X(a).toFixed(1) + ',' + Y(g[q[0]][j]).toFixed(1)).join(' ')}),
        s('circle', {cx: X(g.x[n - 1]), cy: Y(g[q[0]][n - 1]), r: 4, fill: q[1], stroke: E.fondo, 'stroke-width': 1.5}), s('circle', {cx: gx + 4 + i * 74, cy: gy - 12, r: 4, fill: q[1]}), txt(gx + 12 + i * 74, gy - 8, E.sub, FU, 10.5, 600, q[2]));
    });
    k.push(txt(gx, gy + gh + 15, E.sub, FU, 10.5, 500, String(g.x[0])), txt(gx + gw, gy + gh + 15, E.sub, FU, 10.5, 500, String(g.x[n - 1]), 'end'));
    return;
  }
  const n = g.v.length, max = Math.max(...g.v), paso = gw / n, bw = Math.max(3, paso - (n > 8 ? 2 : 8));
  g.v.forEach((v, i) => {
    const al = Math.max(1.5, v / max * gh);
    k.push(s('rect', {x: (gx + i * paso + (paso - bw) / 2).toFixed(1), y: (gy + gh - al).toFixed(1), width: bw.toFixed(1), height: al.toFixed(1), fill: g.marca != null && g.marca !== i ? '#7c90f2' : E.on, rx: 1.5}));
    if (n <= 7 && g.etq) k.push(txt(gx + i * paso + paso / 2, gy + gh + 14, E.sub, FU, 9.5, 500, g.etq[i], 'middle'));
  });
  if (n > 7 && g.etq) k.push(txt(gx, gy + gh + 14, E.sub, FU, 9.5, 500, cortar(g.etq[0], 18)), txt(gx + gw, gy + gh + 14, E.sub, FU, 9.5, 500, cortar(g.etq[n - 1], 18), 'end'));
}
/* La portada o la primera página de la obra, cuando su licencia permite enseñarla. Si no, se compone una con sus datos. */
const fotoDe = clave => (ASE.datos.portadas || {})[clave];
const queFoto = x => x.k === 'cubierta' ? 'Portada' : 'Primera página';
function foto(clave, titulo) {
  const x = fotoDe(clave);
  return x ? h('img', {class: 'cub cub--foto', src: RAIZ + 'portadas/' + x.f, width: x.w, height: x.h, loading: 'lazy', decoding: 'async', alt: queFoto(x) + ' de «' + titulo + '»'}) : null;
}
const creditoFoto = clave => { const x = fotoDe(clave); return x ? h('p', {class: 'cub__l'}, queFoto(x) + ' del original. ', x.lu ? h('a', {href: x.lu, rel: 'noopener license', text: x.l}) : x.l, '.') : null; };
function caratula(c) {
  const E = ESTILOS[c.clase] || ESTILOS['artículo'], k = [s('rect', {width: 240, height: 340, fill: E.fondo})];
  let y;
  if (E.borde) k.push(s('rect', {x: .5, y: .5, width: 239, height: 339, fill: 'none', stroke: E.borde}));
  if (E.banda) k.push(s('rect', {width: 240, height: 9, fill: E.banda}));
  k.push(txt(22, 42, E.sub, FU, 13, 600, c.rotulo || E.n)); if (c.anio) k.push(txt(218, 42, E.sub, FU, 13, 600, String(c.anio), 'end'));
  k.push(s('rect', {x: 22, y: 53, width: 30, height: 3, fill: E.on}));
  if (c.clase === 'dato') {
    k.push(txt(20, 124, E.on, FT, 58, 700, c.dato.numero)); y = 152;
    partir(c.dato.frase, 32, 4).forEach(l => { k.push(txt(22, y, E.tinta, FU, 12.5, 500, l)); y += 16.5; });
    graficoDato(c.dato.g, E, k);
  } else {
    const t = c.titulo || '', n = t.length, tam = n <= 22 ? 31 : n <= 45 ? 26 : n <= 80 ? 21 : 18; y = 64 + tam;
    partir(t, Math.floor(196 / (tam * .5)), tam >= 26 ? 4 : 5).forEach(l => { traducir.propio(l); k.push(txt(22, y, E.tinta, FT, tam, 700, l)); y += tam * 1.13; }); y += 3;
    partir(c.firma || '', 31, 2).forEach(l => { traducir.propio(l); k.push(txt(22, y, E.sub, FU, 12.5, 500, l)); y += 16; });
    const on = indices(c.ordenes), off = DOCE.filter(i => !on.includes(i));
    k.push(s('path', {fill: E.off, d: hemiD(off, 120, 340, 104, 60)})); if (on.length) k.push(s('path', {fill: E.on, d: hemiD(on, 120, 340, 104, 60)}));
    if (c.pie) k.push(txt(120, 328, E.sub, FU, 10.5, 600, cortar(c.pie, 19), 'middle'));
  }
  return s('svg', {class: 'cub', viewBox: '0 0 240 340', role: 'img', 'aria-label': E.n + ': ' + (c.clase === 'dato' ? c.dato.numero + ' ' + c.dato.frase : c.titulo || '')}, k);
}

/* Línea de escala para gráficos: marcas redondas. */
function marcas(a, b, n) {
  const bruto = (b - a) / n, p = Math.pow(10, Math.floor(Math.log10(bruto))), f = bruto / p, paso = (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * p, l = [];
  for (let v = Math.ceil(a / paso) * paso; v <= b + 1e-9; v += paso) l.push(Number(v.toFixed(6)));
  return l;
}
