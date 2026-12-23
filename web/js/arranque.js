'use strict';
/* Arranque: carga los datos, restaura el estado tras una nueva versión y enciende el conector. */
const FICHEROS = ['personas', 'empresas', 'opinion', 'cifras', 'reglamento', 'biblioteca', 'hoja', 'encuestas', 'series', 'colecciones', 'revistas', 'produccion', 'portada', 'glosario'];
async function arrancar(guardado) {
  if (guardado && guardado.estado) { ASE.estado = guardado.estado; if (!ASE.sitioPublico && guardado.vista) ASE.vista = guardado.vista; }
  document.documentElement.dataset.vista = ASE.vista;
  if (IDIOMA !== 'es') { await traducir.cargar().catch(() => {}); traducir.pagina(); }
  $('#b-menu').onclick = () => { const a = $('#nav').classList.toggle('abierto'); $('#b-menu').setAttribute('aria-expanded', a); };
  if ($('#b-lengua')) $('#b-lengua').addEventListener('click', cambiarIdioma);
  $('#nav').addEventListener('click', e => { if (e.target.matches('a')) $('#nav').classList.remove('abierto'); });
  try {
    await Promise.all(FICHEROS.map(async f => { const r = await fetch(DATOS + f + '.json'); if (!r.ok) throw new Error(f + ' ' + r.status); ASE.datos[f] = await r.json(); }));
  } catch (e) {
    $('#s-instrumentos').replaceChildren(h('div', {class: 'cont'}, h('p', {class: 'vacio'}, h('b', {text: 'No se han podido cargar los datos.'}), 'Recarga la página. Si sigue igual, falta algún fichero de la carpeta «datos».', ' (' + e.message + ')'))); return;
  }
  ASE.datos.portadas = await fetch(DATOS + 'portadas.json').then(r => r.ok ? r.json() : {}, () => ({})); // sin ellas, la web compone las suyas
  construirCorpus();
  try { const I = await ASE.diario.iniciar(); ASE.diario.pintarDia($('#hoy'), await ASE.diario.dia(I.portada || I.hoy), true); await ASE.diario.alCielo(); } catch (e) { $('#apart').hidden = true; $('#hoy').hidden = true; console.warn('Sin edición diaria: ' + e.message); }
  ASE.cielo.montar(); pintarPortada(); if (ASE.buscador) ASE.buscador();
  addEventListener('hashchange', entrar); entrar();
  prepararDescargas(); if (ASE.redaccion) ASE.redaccion.iniciar();
}
{
  const hot = window.claude && window.claude.hot;
  if (hot && hot.snapshot) hot.snapshot(() => ({estado: ASE.estado, vista: ASE.vista}));
  if (hot && hot.ready) hot.ready(arrancar); else arrancar((hot && hot.data) || {});
}
