'use strict';
/* Arranque: carga los datos, restaura el estado tras una nueva versión y enciende el conector. */
const FICHEROS = ['personas', 'empresas', 'opinion', 'cifras', 'reglamento', 'biblioteca', 'hoja', 'encuestas', 'series', 'colecciones', 'revistas', 'produccion', 'portada', 'glosario'];
/* Quien deja la página abierta no ve lo que entra después. Cada media hora, si está a la vista, se mira si hay algo nuevo y se dice abajo. No recarga sola, para no cortar la lectura. */
function avisarNovedades() {
  const I = ASE.diario.indice, suma = x => Object.values(x.totales).reduce((a, b) => a + b, 0); if (!I || !ASE.sitioPublico) return; let ultima = Date.now();
  const mirar = async () => {
    if (document.hidden || Date.now() - ultima < 18e5) return; ultima = Date.now();
    try {
      const r = await fetch(DATOS + 'diario/indice.json?v=' + Math.floor(ultima / 6e5)); if (!r.ok) return; const N = await r.json(), n = suma(N) - suma(I), otra = N.portada !== I.portada; if (!otra && n < 1) return;
      const vieja = $('#novedades'); if (vieja) vieja.remove();
      document.body.append(h('div', {class: 'franja franja--abajo', id: 'novedades', role: 'status'}, h('div', {class: 'franja__c'}, h('span', null, h('b', {text: otra ? 'Ya está la edición del ' + diaLargo(N.portada, true) + '. ' : 'Hay novedades. '}), n > 0 ? `${n === 1 ? 'Ha entrado una pieza' : 'Han entrado ' + miles(n) + ' piezas'} desde que abriste la página.` : ''),
        h('button', {type: 'button', text: 'Ver lo nuevo', onclick: () => { if (location.href === CASA.href) location.reload(); else location.assign(CASA); }}), h('button', {type: 'button', class: 'crece', text: 'Ahora no', onclick: () => $('#novedades').remove()}))));
    } catch (e) { /* sin conexión: se mirará la próxima vez */ }
  };
  document.addEventListener('visibilitychange', mirar); setInterval(mirar, 6e5);
}
async function arrancar(guardado) {
  if (guardado && guardado.estado) { ASE.estado = guardado.estado; if (!ASE.sitioPublico && guardado.vista) ASE.vista = guardado.vista; }
  document.documentElement.dataset.vista = ASE.vista;
  if (IDIOMA !== 'es') { await traducir.cargar().catch(() => {}); traducir.pagina(); }
  $('#b-menu').onclick = () => { const a = $('#nav').classList.toggle('abierto'); $('#b-menu').setAttribute('aria-expanded', a); };
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && $('#nav').classList.contains('abierto')) { $('#nav').classList.remove('abierto'); $('#b-menu').setAttribute('aria-expanded', 'false'); $('#b-menu').focus(); } });
  if ($('#b-lengua')) $('#b-lengua').addEventListener('click', cambiarIdioma);
  $('#nav').addEventListener('click', e => { if (e.target.matches('a')) $('#nav').classList.remove('abierto'); });
  try {
    await Promise.all(FICHEROS.map(async f => { const r = await fetch(DATOS + f + '.json'); if (!r.ok) throw new Error(f + ' ' + r.status); const d = await r.json(); ASE.datos[f] = f === 'hoja' ? d : traducir.hecho(d); })); // la hoja trae también códigos en español, que se traducen al enseñarlos
  } catch (e) {
    document.documentElement.classList.remove('js'); // vuelve a verse lo que la página trae escrito
    ($('#fijo .cuerpo') || $('#s-instrumentos')).prepend(h('div', {class: 'cont'}, h('p', {class: 'vacio'}, h('b', {text: 'No se han podido cargar los datos.'}), 'Recarga la página. Si sigue igual, falta algún fichero de la carpeta «datos».', ' (' + e.message + ')'))); return;
  }
  ASE.datos.portadas = await fetch(DATOS + 'portadas.json').then(r => r.ok ? r.json() : {}, () => ({})); // sin ellas, la web compone las suyas
  construirCorpus();
  try { const I = await ASE.diario.iniciar(); ASE.diario.pintarDia($('#hoy'), await ASE.diario.dia(I.portada || I.hoy), true); await ASE.diario.alCielo(); } catch (e) { $('#apart').hidden = true; $('#hoy').hidden = true; console.warn('Sin edición diaria: ' + e.message); }
  ASE.cielo.montar(); pintarPortada(); if (ASE.buscador) ASE.buscador();
  addEventListener('hashchange', llegar); if (CASA) addEventListener('popstate', llegar); entrar(); ASE.enlaces();
  prepararDescargas(); avisarNovedades(); if (ASE.redaccion) ASE.redaccion.iniciar();
}
{
  const hot = window.claude && window.claude.hot;
  if (hot && hot.snapshot) hot.snapshot(() => ({estado: ASE.estado, vista: ASE.vista}));
  if (hot && hot.ready) hot.ready(arrancar); else arrancar((hot && hot.data) || {});
}
