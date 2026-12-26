'use strict';
/* El cielo de la portada. Ángulo: ámbito. Distancia a la cúpula: antigüedad. Forma y color: tipo de pieza. */
ASE.cielo = (() => {
  const TIPOS = [{id: 'articulo', n: 'Artículos', c: '#f5f6fb', cl: ['artículo']}, {id: 'preprint', n: 'Preprints', c: '#f5f6fb', cl: ['preprint']}, {id: 'libro', n: 'Libros y capítulos', c: '#e9ad3c', cl: ['libro', 'capítulo']},
    {id: 'informe', n: 'Informes', c: '#f0603f', cl: ['informe']}, {id: 'encuesta', n: 'Encuestas', c: '#9fb0ff', cl: ['encuesta']}];
  const DE = {}; TIPOS.forEach(t => t.cl.forEach(c => { DE[c] = t; }));
  const ANILLOS = [[1, '1 mes'], [6, ''], [12, '1 año'], [36, '3 años'], [120, '10 años']], TONOS = ['#3443bd', '#2a37a2', '#202b86', '#182168', '#11184f'];
  let E0 = 170;                                // meses de la pieza más antigua, se recalcula al colocar
  const INI = 2014, FIN = ASE.ahora, PASOS = Math.floor((FIN - INI) * 12);
  let lienzo, cx2, cupula, caja, W = 0, H = 0, X = 0, Y = 0, R0 = 0, Rm = 0, dpr = 1, puntos = [], T = FIN, sel = -1, fijo = -1, entra = 1, cuadro = 0, reproduce = false;
  const vistos = () => ASE.estado.cieloTipos || (ASE.estado.cieloTipos = Object.fromEntries(TIPOS.map(t => [t.id, true])));

  const azar = t => { let a = 2166136261; for (let i = 0; i < t.length; i++) { a ^= t.charCodeAt(i); a = Math.imul(a, 16777619); } return () => { a = Math.imul(a ^ (a >>> 15), 2246822507); a = Math.imul(a ^ (a >>> 13), 3266489909); a ^= a >>> 16; return (a >>> 0) / 4294967296; }; };
  const radio = meses => R0 + 12 + (Rm - R0 - 12) * Math.log(1 + Math.max(0, meses)) / Math.log(1 + E0);

  /* Cada pieza cae en el sector de uno de sus ámbitos. Entre varios ángulos posibles se elige el que deja más aire. */
  function colocar() {
    puntos = [];
    /* Si solo consta el año, el punto se reparte dentro del año; si solo consta el mes, dentro del mes. */
    const cuando = p => { const f = p.fecha || '', r = azar('f' + p.id)(), a = Math.floor(p.t); return /^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/.test(f) ? p.t : /^\d{4}-(0[1-9]|1[0-2])/.test(f) ? Math.min(FIN, a + (Number(f.slice(5, 7)) - 1 + r) / 12) : Math.min(FIN - .02, a + .06 + r * .88); };
    const v = visibles(), doi = p => norm(p.doi || (p.obra && p.obra.doi)), ya = new Set(v.flatMap(p => [norm(p.titulo), doi(p)]).filter(Boolean)); // lo que ya está en la biblioteca no se enciende dos veces
    const lista = v.concat((ASE.recientes || []).filter(p => !ya.has(norm(p.titulo)) && !ya.has(doi(p)))).filter(p => p.t && DE[p.clase]).map(p => ({p, t: cuando(p)})).sort((a, b) => b.t - a.t);
    E0 = lista.length ? (FIN - lista[lista.length - 1].t) * 12 : 170;
    lista.forEach(({p, t}) => {
      const rnd = azar(p.id), ords = p.ords, r = radio((FIN - t) * 12), q = {p, t, tipo: DE[p.clase], ord: -1, ang: 0};
      if (!ords.length) { q.ang = rnd() < .5 ? 180 : 0; q.suelo = true; puntos.push(q); return; }
      let mejor = -1;
      for (let k = 0; k < 14; k++) {
        const i = ords[Math.floor(rnd() * ords.length)] - 1, g = anguloFin(i) + .9 + rnd() * (PASO - 1.8), [x, y] = polar(0, 0, r, g);
        let d = 1e9; for (const o of puntos) if (!o.suelo) { const e = Math.hypot(o.x0 - x, o.y0 - y); if (e < d) d = e; }
        if (d > mejor) { mejor = d; q.ang = g; q.ord = i; q.x0 = x; q.y0 = y; }
      }
      puntos.push(q);
    });
  }
  function medir() {
    const b = caja.getBoundingClientRect(), e = cupula.getBoundingClientRect();
    W = b.width; H = b.height; X = W / 2; Y = e.bottom - b.top - 34; dpr = Math.min(2, devicePixelRatio || 1);
    const alto = e.height - 42; Rm = Math.min(W / 2 - 14, alto); R0 = Math.min(limitar(W * .17, 74, 152), Rm * .42);
    lienzo.width = W * dpr; lienzo.height = H * dpr; lienzo.style.width = W + 'px'; lienzo.style.height = H + 'px';
  }
  function dibujarCupula() {
    vaciar(cupula); const eb = cupula.getBoundingClientRect(), cy = Y - (eb.top - caja.getBoundingClientRect().top), r = R0 * .36, tecla = R0 - r, ancho = tecla >= 70;      // con teclas cortas, números en vez de nombres
    cupula.setAttribute('viewBox', `0 0 ${W} ${eb.height}`); cupula.dataset.tecla = Math.round(tecla);
    cupula.append(s('line', {x1: 0, x2: W, y1: cy + .5, y2: cy + .5, stroke: '#4c5ad0'}));
    /* Rótulos de antigüedad, de fuera hacia dentro. El que no cabe junto al anterior no se pinta. */
    let libre = 0; ANILLOS.slice().reverse().forEach(([m, t]) => {
      if (!t) return; const w = anchoTexto(t, 13, 400), px = Math.max(X - radio(m), w / 2 + 4); if (px - w / 2 < libre) return; libre = px + w / 2 + 12;
      cupula.append(s('text', {x: px, y: cy + 25, 'text-anchor': 'middle', fill: '#b9c1f2', style: 'font-size:13px'}, t));
    });
    cupula.append(s('text', {x: X, y: cy + 25, 'text-anchor': 'middle', fill: '#b9c1f2', style: 'font-size:13px'}, 'hoy'));
    DOCE.forEach(i => {
      const o = ORDEN(i + 1), g = anguloMed(i), sec = s('g', {class: 'cup', tabindex: 0, role: 'button', 'aria-pressed': 'false', 'aria-label': i + 1 + '. ' + o.largo, 'data-i': i});
      sec.append(s('path', {class: 'cup__haz', d: sectorD(i, X, cy, Rm + 6, R0 + 5)}), s('path', {class: 'cup__s', d: sectorD(i, X, cy, R0, r)}));
      const [tx, ty] = polar(X, cy, ancho ? R0 - 8 : (R0 + r) / 2 + 2, g), izq = g > 90;
      sec.append(ancho ? s('text', {class: 'cup__t', x: tx, y: ty, dy: '.35em', transform: `rotate(${izq ? 180 - g : -g} ${tx} ${ty})`, 'text-anchor': izq ? 'start' : 'end'}, o.corto)
        : s('text', {class: 'cup__t', x: tx, y: ty, dy: '.35em', 'text-anchor': 'middle'}, String(i + 1)));
      sec.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') elegir(i, false); });
      sec.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse') elegir(fijo, false); });
      sec.addEventListener('focus', () => { if (sec.matches(':focus-visible')) elegir(i, false); });
      const pulsa = () => { fijo = fijo === i ? -1 : i; elegir(fijo, true); };
      sec.addEventListener('click', pulsa); sec.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pulsa(); } });
      cupula.append(sec);
      const rot = $('.cup__t', sec), breve = {6: 'Ciclo vital', 9: 'Admón.', 10: 'Opinión'}[i]; // se mide el texto ya dibujado: en inglés unos nombres son más largos
      if (ancho && breve && rot.getComputedTextLength() > tecla - 14) rot.textContent = traducir(breve);
    });
  }
  function elegir(i) {
    sel = i; $$('.cup', cupula).forEach(g => { const k = Number(g.dataset.i); g.classList.toggle('on', k === i); g.setAttribute('aria-pressed', k === fijo); });
    cupula.classList.toggle('hay', i >= 0); nota(); pedir();
  }
  const cuentan = q => q.t <= T + .001 && vistos()[q.tipo.id];
  function nota() {
    const n = $('#cielo-nota'); vaciar(n); n.hidden = false;
    const dentro = puntos.filter(q => cuentan(q) && (sel < 0 || q.p.ords.includes(sel + 1))), por = TIPOS.map(t => [t, dentro.filter(q => q.tipo === t).length]).filter(x => x[1]);
    n.append(h('p', {class: 'cielo__n'}, h('b', {class: 'medio', text: miles(dentro.length)}), sel < 0 ? ' piezas con fecha' : ' sobre ' + ORDEN(sel + 1).largo.charAt(0).toLowerCase() + ORDEN(sel + 1).largo.slice(1)));
    n.append(h('p', {text: por.map(x => miles(x[1]) + ' ' + (x[1] === 1 ? x[0].n.toLowerCase().replace(/s\b/g, '') : x[0].n.toLowerCase())).join(', ') || 'Ninguna en esta fecha'}));
    if (sel >= 0) n.append(h('a', {href: '#lecturas-orden-' + (sel + 1), text: 'Verlas en Lecturas'}));
    else if (puntos.some(q => q.suelo)) n.append(h('p', {class: 'cielo__peq', text: 'Sobre la línea del horizonte, las que aún no tienen ámbito.'}));
  }
  function forma(c, tipo, x, y, r) {
    c.beginPath();
    if (tipo.id === 'libro') c.rect(x - r * .82, y - r * 1.05, r * 1.64, r * 2.1);
    else if (tipo.id === 'informe') { c.moveTo(x, y - r * 1.35); c.lineTo(x + r * 1.2, y); c.lineTo(x, y + r * 1.35); c.lineTo(x - r * 1.2, y); c.closePath(); }
    else if (tipo.id === 'encuesta') { c.moveTo(x, y - r * 1.25); c.lineTo(x + r * 1.25, y + r); c.lineTo(x - r * 1.25, y + r); c.closePath(); }
    else c.arc(x, y, tipo.id === 'preprint' ? r * .82 : r, 0, 6.2832);
    if (tipo.id !== 'preprint') { c.lineWidth = 2.2; c.strokeStyle = 'rgba(16,22,84,.9)'; c.stroke(); }
    if (tipo.id === 'preprint') { c.lineWidth = Math.max(1.3, r * .5); c.strokeStyle = tipo.c; c.stroke(); } else { c.fillStyle = tipo.c; c.fill(); }
  }
  function pintar() {
    cuadro = 0; const c = cx2; c.setTransform(dpr, 0, 0, dpr, 0, 0);
    c.fillStyle = '#0b1038'; c.fillRect(0, 0, W, H);
    for (let i = ANILLOS.length - 1; i >= 0; i--) { c.beginPath(); c.arc(X, Y, radio(ANILLOS[i][0]), Math.PI, 2 * Math.PI); c.closePath(); c.fillStyle = TONOS[i]; c.fill(); }
    c.fillStyle = '#0b1038'; c.fillRect(0, Y, W, H - Y);
    const base = limitar(W / 330, 2.7, 3.9), foco = pintar.foco;
    puntos.forEach(q => {
      q.on = cuentan(q); if (!q.on) return;
      const e = (T - q.t) * 12, r = R0 + (radio(e) - R0) * entra; let x, y;
      if (q.suelo) { x = X + (q.ang ? -r : r); y = Y + 7; } else [x, y] = polar(X, Y, r, q.ang);
      q.x = x; q.y = y; const mia = sel < 0 || q.p.ords.includes(sel + 1);
      c.globalAlpha = mia ? 1 : .16; forma(c, q.tipo, x, y, base * (1 + .45 * Math.exp(-e / 1.1)) * (sel >= 0 && mia ? 1.35 : 1));
    });
    c.globalAlpha = 1;
    if (foco && foco.on) { c.beginPath(); c.arc(foco.x, foco.y, 11, 0, 6.2832); c.lineWidth = 2; c.strokeStyle = '#fff'; c.stroke(); }
  }
  const pedir = () => { if (!cuadro) cuadro = requestAnimationFrame(pintar); };
  function cercano(e, tope) {
    const b = lienzo.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top; let m = null, d = tope;
    puntos.forEach(q => { if (!q.on || (sel >= 0 && !q.p.ords.includes(sel + 1))) return; const k = Math.hypot(q.x - x, q.y - y); if (k < d) { d = k; m = q; } }); return m;
  }
  function rotular() { const a = Math.floor(T), m = limitar(Math.floor((T - a) * 12), 0, 11); $('#cielo-rotulo').textContent = 'El corpus en ' + MESES[m] + ' de ' + a; }
  function fijarFecha(m) { T = m >= PASOS ? FIN : INI + (m + .97) / 12; rotular(); const r = $('#cielo-fecha'); r.style.setProperty('--p', m / PASOS * 100 + '%'); nota(); pedir(); }
  /* Reproducción: recorre los años desde donde esté el mando. Pausar deja la fecha donde se ha parado. */
  const D = 13000, QUIEBRO = 96, avance = m => m < QUIEBRO ? m / QUIEBRO * .28 : .28 + (m - QUIEBRO) / (PASOS - QUIEBRO) * .72, mes = f => f < .28 ? f / .28 * QUIEBRO : QUIEBRO + (f - .28) / .72 * (PASOS - QUIEBRO);
  let turno = 0;
  function mando(on) {
    reproduce = on; turno++; const b = $('#cielo-play'), fin = Number($('#cielo-fecha').value) >= PASOS - 1;
    b.setAttribute('aria-label', on ? 'Pausar' : fin ? 'Reproducir desde 2014' : 'Seguir reproduciendo');
    b.firstElementChild.replaceChildren(s('path', {d: on ? 'M5 4h4v12H5zM11 4h4v12h-4z' : 'M6 3.5v13l11-6.5z', fill: 'currentColor'}));
  }
  function reproducir() {
    if (reproduce) { mando(false); return; }
    const r = $('#cielo-fecha'), v = Number(r.value), t0 = performance.now() - avance(v >= PASOS - 1 ? 0 : v) * D; let ultimo = -1; mando(true); const mio = turno;
    const paso = t => {
      if (!reproduce || mio !== turno) return;
      if (document.body.dataset.ruta !== 'inicio') { mando(false); return; }
      const f = Math.min(1, Math.max(0, t - t0) / D), m = mes(f);
      if (f >= 1) { r.value = PASOS; fijarFecha(PASOS); mando(false); return; }
      r.value = m; T = INI + (m + .97) / 12; rotular(); r.style.setProperty('--p', m / PASOS * 100 + '%'); if (Math.round(m) !== ultimo) { ultimo = Math.round(m); nota(); } pintar(); requestAnimationFrame(paso);
    }; requestAnimationFrame(paso);
  }
  function tipos() {
    const c = vaciar($('#cielo-tipos')), V = vistos();
    TIPOS.forEach(t => {
      const m = h('canvas', {width: 36, height: 36, 'aria-hidden': 'true'}), k = m.getContext('2d'); k.scale(2, 2); forma(k, t, 9, 9, 5.4);
      const b = h('button', {type: 'button', class: 'cielo__tipo', 'aria-pressed': String(V[t.id])}, m, t.n); b.addEventListener('click', () => { V[t.id] = !V[t.id]; b.setAttribute('aria-pressed', V[t.id]); nota(); pedir(); }); c.append(b);
    });
  }
  function rehacer() { if (!caja || !caja.clientWidth) return; medir(); colocar(); dibujarCupula(); elegir(fijo); }
  function montar() {
    caja = $('#cielo'); lienzo = $('#cielo-lienzo'); cx2 = lienzo.getContext('2d'); cupula = $('#cielo-cupula');
    $('#cielo-fecha').max = PASOS; $('#cielo-fecha').value = PASOS; tipos(); rotular(); $('#cielo-fecha').style.setProperty('--p', '100%');
    $('#cielo-fecha').addEventListener('input', e => { const m = Number(e.target.value); if (reproduce) mando(false); fijarFecha(m); if (!reproduce) $('#cielo-play').setAttribute('aria-label', m >= PASOS - 1 ? 'Reproducir desde 2014' : 'Seguir reproduciendo'); }); $('#cielo-play').addEventListener('click', reproducir);
    caja.addEventListener('pointermove', e => { if (e.pointerType !== 'mouse' || e.target.closest('.cielo__mandos,.cielo__nota,a,button')) return; const q = cercano(e, 13); if (q !== pintar.foco) { pintar.foco = q; pedir(); } caja.style.cursor = q ? 'pointer' : ''; if (q) verTip(q.p.titulo + '\n' + [q.p.firmaTxt, CLASE_N[q.p.clase] + ', ' + (q.p.anio || '')].filter(Boolean).join('\n'), e.clientX, e.clientY); else if (!e.target.closest('[data-t]')) ocultarTip(); });
    caja.addEventListener('pointerleave', () => { pintar.foco = null; ocultarTip(); pedir(); });
    caja.addEventListener('click', e => { if (e.target.closest('.cielo__mandos,.cielo__nota,a,button')) return; const q = cercano(e, e.pointerType === 'mouse' ? 13 : 20); if (q) { e.stopPropagation(); pintar.foco = q; pedir(); abrirPieza(q.p); } }, true);
    alRedimensionar(caja, rehacer); rehacer();
    if (!quieto() && !document.hidden) { const t0 = performance.now(); entra = 0; const sube = t => { const f = Math.min(1, (t - t0) / 1100); entra = 1 - Math.pow(1 - f, 3); pintar(); if (f < 1) requestAnimationFrame(sube); }; requestAnimationFrame(sube); setTimeout(() => { entra = 1; pedir(); }, 1500); }
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => rehacer());
  }
  return {montar, rehacer};
})();
