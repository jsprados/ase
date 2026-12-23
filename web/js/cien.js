'use strict';
/* Instrumento: cien personas. Dos hemiciclos de cien asientos que se llenan con datos de Eurostat. */
(() => {
  const P = () => ASE.datos.personas, planos = () => P().grupos.flatMap(g => g[1]), geoN = g => (P().paises.find(p => p[0] === g) || [])[1] || g;
  const val = (g, i, u, y) => { const x = P().v[g] && P().v[g][i]; return x ? x[u * 2 + y] : null; };
  const dudoso = (g, i, u, y) => { const x = P().flags[g] && P().flags[g][i]; return x && x[u * 2 + y] === 'u'; };
  const EN = {EU27_2020: 'la UE', NL: 'los Países Bajos', CZ: 'Chequia'}, enPais = g => 'en ' + (EN[g] || geoN(g));
  const GR = {IND_TOTAL: 'personas de 16 a 74 años', F_Y16_74: 'mujeres', M_Y16_74: 'hombres', I0_2: 'personas con estudios bajos', I3_4: 'personas con estudios medios', I5_8: 'personas con estudios altos', STUD: 'estudiantes', SAL_SELF_FAM: 'personas ocupadas', UNE: 'personas en paro', RETIR_OTHER: 'personas jubiladas o inactivas',
    ISCO0_5: 'personas con trabajo no manual', ISCO6_9: 'personas con trabajo manual', IND_DEG1: 'personas que viven en ciudades', IND_DEG2: 'personas de localidades intermedias', IND_DEG3: 'personas de zonas rurales', CB_NAT: 'personas nacidas en el país', CB_FOR: 'personas nacidas en otro país', CB_EXT_EU: 'personas nacidas fuera de la UE',
    DIS_NONE: 'personas sin limitación', DIS_LTD: 'personas con una limitación no grave', DIS_SEV: 'personas con una limitación grave'};
  const grupoN = i => GR[i] || (planos().find(x => x[0] === i) || ['', ''])[1].replace(/^(Mujeres|Hombres), /, (m, a) => a.toLowerCase() + ' de ').replace(/^(\d+ a \d+)( años)?/, 'personas de $1 años').replace(/(de \d+ a \d+)$/, '$1 años').replace(/^(Women|Men), /, (m, a) => a.toLowerCase() + ' aged ').replace(/^(\d+ to \d+)/, 'people aged $1');
  const USO = ['usaron IA generativa', 'la usaron para fines privados', 'la usaron para trabajar', 'la usaron para estudiar'];
  const BRECHAS = [['Edad', 'Y16_24', 'Y65_74', 'De 16 a 24 frente a 65 a 74'], ['Estudios', 'I5_8', 'I0_2', 'Altos frente a bajos'], ['Limitación', 'DIS_NONE', 'DIS_SEV', 'Sin limitación frente a grave'], ['Ocupación', 'ISCO0_5', 'ISCO6_9', 'No manual frente a manual'], ['Empleo', 'SAL_SELF_FAM', 'UNE', 'Con empleo frente a en paro'],
    ['Residencia', 'IND_DEG1', 'IND_DEG3', 'Ciudades frente a zonas rurales'], ['Sexo', 'M_Y16_74', 'F_Y16_74', 'Hombres frente a mujeres'], ['Nacimiento', 'CB_NAT', 'CB_FOR', 'En el país frente a en otro']];
  const PRE = [['Un año en España', 0, 'ES', 'IND_TOTAL', 0, 'ES', 'IND_TOTAL', 1], ['Jóvenes y mayores', 0, 'ES', 'Y65_74', 1, 'ES', 'Y16_24', 1], ['Estudios bajos y altos', 0, 'ES', 'I0_2', 1, 'ES', 'I5_8', 1], ['Mujeres y hombres', 0, 'ES', 'F_Y16_74', 1, 'ES', 'M_Y16_74', 1], ['Oficina y taller', 2, 'ES', 'ISCO6_9', 1, 'ES', 'ISCO0_5', 1], ['España y Noruega', 0, 'ES', 'IND_TOTAL', 1, 'NO', 'IND_TOTAL', 1], ['Campo y ciudad', 0, 'ES', 'IND_DEG3', 1, 'ES', 'IND_DEG1', 1]];
  let E, vista, lados, frase, usoC, brechas, chips;
  const preset = p => ({uso: p[1], a: {g: p[2], i: p[3], y: p[4]}, b: {g: p[5], i: p[6], y: p[7]}});
  function deRuta(p) {
    if (p.length < 7) return null; const i = planos(), g = x => x === 'UE' ? 'EU27_2020' : x, y = x => x === '25' ? 0 : 1, u = Number((p[6] || 'u0').slice(1));
    return P().v[g(p[0])] && P().v[g(p[3])] && i[p[1]] && i[p[4]] && u < 4 ? {uso: u, a: {g: g(p[0]), i: i[p[1]][0], y: y(p[2])}, b: {g: g(p[3]), i: i[p[4]][0], y: y(p[5])}} : null;
  }
  const aRuta = () => { const k = planos().map(x => x[0]), l = x => (x.g === 'EU27_2020' ? 'UE' : x.g) + '-' + k.indexOf(x.i) + '-' + (x.y ? 26 : 25); return 'cien-personas-' + l(E.a) + '-' + l(E.b) + '-u' + E.uso; };
  function lado(k, color) {
    const cam = camara({color}), n = h('b', {class: 'grande'}), t = h('span', {class: 'cien__t'}), aviso = h('small', {class: 'nota'});
    const pais = desplegable({rotulo: 'País', opciones: P().paises, valor: E[k].g, alCambiar: v => { E[k].g = v; pinta(true); }}), grupo = desplegable({rotulo: 'Grupo', opciones: P().grupos, valor: E[k].i, alCambiar: v => { E[k].i = v; pinta(true); }}), anio = segmentos({rotulo: 'Año', grupo: true, opciones: [[0, '2025'], [1, '2026']], valor: E[k].y, alCambiar: v => { E[k].y = Number(v); pinta(true); }});
    const caja = h('div', {class: 'cien__l cien__l--' + k}, h('div', {class: 'cien__cam'}, cam, h('p', {class: 'cien__n'}, n, t)), aviso, h('div', {class: 'cien__m'}, pais, grupo, anio));
    caja.pinta = anim => { const x = E[k], v = val(x.g, x.i, E.uso, x.y); cam.llenar(v, anim); n.textContent = v == null ? '?' : Math.round(v); t.textContent = v == null ? 'sin dato para esta combinación' : `de cada 100 ${grupoN(x.i)} ${USO[E.uso]} ${enPais(x.g)} en ${2025 + x.y}`; aviso.textContent = v == null ? '' : 'Valor exacto: ' + pct(v, 1) + (dudoso(x.g, x.i, E.uso, x.y) ? '. Eurostat avisa de que es poco fiable.' : ''); pais.sel.value = x.g; grupo.sel.value = x.i; anio.fijar(x.y); };
    return caja;
  }
  function pinta(anim) {
    ASE.estado.cien = E; usoC.fijar(E.uso); lados.forEach(l => l.pinta(anim));
    const a = val(E.a.g, E.a.i, E.uso, E.a.y), b = val(E.b.g, E.b.i, E.uso, E.b.y); vaciar(frase);
    if (a == null || b == null) frase.append(h('p', {text: 'Falta un dato para comparar. Prueba con otro año u otro grupo.'}));
    else { const d = b - a, may = d >= 0 ? 'segundo' : 'primer'; frase.append(h('p', null, h('b', {class: 'grande', text: num(Math.abs(d), 1)}), h('span', {text: Math.abs(d) < .05 ? 'puntos. Los dos grupos están igualados.' : 'puntos más en el ' + may + ' grupo. ' + (Math.min(a, b) > 0 ? 'Por cada 10 personas que la usan en el grupo menor, en el otro hay ' + num(Math.max(a, b) / Math.min(a, b) * 10, 0) + '.' : '')}))); }
    $$('button', chips).forEach((x, i) => { const q = preset(PRE[i]); x.setAttribute('aria-pressed', JSON.stringify(q) === JSON.stringify(E)); });
    pintaBrechas();
  }
  function pintaBrechas() {
    const g = E.b.g, l = BRECHAS.map(b => { const f = y => { const p = val(g, b[1], E.uso, y), q = val(g, b[2], E.uso, y); return p == null || q == null ? null : p - q; }; return {b, h: f(0), n: f(1)}; }).filter(x => x.n != null).sort((x, y) => Math.abs(y.n) - Math.abs(x.n)); vaciar(brechas);
    brechas.append(h('h2', {text: 'Qué separa a la población ' + enPais(g)}));
    if (!l.length) { brechas.append(h('p', {class: 'nota', text: 'Eurostat no da estos grupos para este país en 2026.'})); return; }
    const crece = l.filter(x => x.h != null && Math.abs(x.n) - Math.abs(x.h) > 2).map(x => x.b[0].toLowerCase()), baja = l.filter(x => x.h != null && Math.abs(x.h) - Math.abs(x.n) > 2).map(x => x.b[0].toLowerCase()), y = z => z.length > 1 ? z.slice(0, -1).join(', ') + ' y ' + z[z.length - 1] : z[0];
    brechas.append(h('p', {class: 'prosa'}, 'Distancia en puntos entre dos grupos en 2026. La raya marca la de 2025. Solo se comentan los cambios de más de dos puntos: los menores pueden deberse al azar de la muestra. ', crece.length ? 'Crece la distancia por ' + y(crece) + '. ' : '', baja.length ? 'Se reduce la distancia por ' + y(baja) + '.' : ''));
    const max = Math.max(...l.flatMap(x => [Math.abs(x.n), Math.abs(x.h || 0)]), 10);
    brechas.append(h('div', {class: 'brechas'}, l.map(x => h('button', {type: 'button', class: 'brecha', 'data-t': x.b[0] + ': ' + x.b[3] + '\n2026: ' + num(x.n, 1) + ' puntos' + (x.h == null ? '' : '\n2025: ' + num(x.h, 1) + ' puntos'), onclick: () => { E = {uso: E.uso, a: {g, i: x.b[2], y: 1}, b: {g, i: x.b[1], y: 1}}; pinta(true); $('.cien', vista).scrollIntoView({behavior: quieto() ? 'auto' : 'smooth', block: 'start'}); }},
      h('span', {class: 'brecha__n'}, h('b', {text: x.b[0]}), h('small', {text: x.b[3]})), h('span', {class: 'brecha__b'}, h('i', {style: `width:${Math.abs(x.n) / max * 100}%`}), x.h == null ? null : h('em', {style: `left:${Math.abs(x.h) / max * 100}%`})), h('span', {class: 'brecha__v', text: num(x.n, 1)})))));
  }
  function datos() { const k = planos(), u = E.uso; return {cab: ['Grupo', ...[...new Set([E.a.g, E.b.g])].flatMap(g => [geoN(g) + ' 2025', geoN(g) + ' 2026'])], filas: k.map(([i, n]) => [n, ...[...new Set([E.a.g, E.b.g])].flatMap(g => [val(g, i, u, 0), val(g, i, u, 1)])])}; }
  ASE.registrar('cien-personas', {
    montar(v, p) {
      vista = v; E = deRuta(p) || ASE.estado.cien || preset(PRE[0]);
      usoC = segmentos({rotulo: 'Para qué la usaron', opciones: [[0, 'Cualquier uso'], [1, 'Vida privada'], [2, 'Trabajo'], [3, 'Estudios']], valor: E.uso, alCambiar: x => { E.uso = Number(x); pinta(true); }});
      chips = h('div', {class: 'chips', role: 'group', 'aria-label': 'Comparaciones preparadas'}, PRE.map(q => h('button', {class: 'chip', type: 'button', text: q[0], onclick: () => { E = preset(q); pinta(true); }})));
      lados = [lado('a', 'var(--ue)'), lado('b', 'var(--es)')]; frase = h('div', {class: 'cien__f', 'aria-live': 'polite'}); brechas = h('div', {class: 'cien__br'});
      poner(v, [testa({id: 'cien-personas', titulo: INSTR[0].q, texto: 'Cada figura es una persona de cada cien. Elige dos grupos y compáralos: por país, edad, sexo, estudios, trabajo o lugar donde viven.', color: 'almagra'}),
        h('div', {class: 'cont cuerpo'}, h('div', {class: 'cien__top'}, chips, usoC), h('div', {class: 'cien'}, lados), frase, brechas,
          pieDato({fuente: fuenteP('Eurostat, tabla isoc_ai_iaiu, actualizada el 17 de diciembre de 2026. Personas de 16 a 74 años que usaron herramientas de IA generativa en los tres meses anteriores a la encuesta.', P().url), nombre: 'cien-personas', enlace: aRuta, datos, notas: ['Los asientos redondean: 54,8% son 55 personas. El valor exacto está debajo de cada hemiciclo.', 'La encuesta pregunta a cada persona por su propio uso. No mide frecuencia, ni qué herramienta, ni con qué resultado.']}), siguiente('cien-personas'))]); pinta(false);
    },
    entrar(p) { const x = deRuta(p); if (x) { E = x; pinta(true); } }
  });
})();
