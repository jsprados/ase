'use strict';
/* El podcast de cada día: el botón para oírlo, un reproductor que sigue sonando al cambiar de página, sus capítulos y su texto.
   El audio lo hace prensa/podcast.py. Qué días lo tienen llega en datos/episodios.json. */
(() => {
  const P = ASE.podcast = {hay: {}}, WEB = 'https://www.ase.es/' + (IDIOMA === 'es' ? '' : IDIOMA + '/'), SUFIJO = IDIOMA === 'es' ? '' : '_' + IDIOMA;
  const fichero = (d, ext) => RAIZ + 'podcast/ASE_' + d + SUFIJO + '.' + ext;
  P.canal = WEB + 'canales/podcast.xml';
  P.de = d => (P.hay[d] || {})[IDIOMA] || null;
  P.ultimo = () => Object.keys(P.hay).sort().reverse().find(P.de);
  const reloj = t => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0'), hablado = t => Math.floor(t / 60) + ' min ' + Math.floor(t % 60) + ' s';
  const trazo = d => s('path', {d, fill: 'none', stroke: 'currentColor', 'stroke-width': 2, 'stroke-linecap': 'round', 'stroke-linejoin': 'round'}), icono = (...k) => s('svg', {viewBox: '0 0 20 20', 'aria-hidden': 'true'}, k);
  const SONAR = () => icono(s('path', {class: 'oir-si', d: 'M5.5 3v14l11.5-7z', fill: 'currentColor'}), s('path', {class: 'oir-no', d: 'M4.6 3.4h3.8v13.2H4.6zM11.6 3.4h3.8v13.2h-3.8z', fill: 'currentColor'}));
  let audio, caja, act = null;

  /* ---------- botones: portada, día y hemeroteca ---------- */
  P.boton = (d, clase, texto, conTiempo) => {
    const x = P.de(d); if (!x) return null;
    const dentro = [SONAR(), h('span', {text: texto}), conTiempo ? h('small', {text: Math.max(1, Math.round(x.s / 60)) + ' min'}) : null], rotulo = [texto === 'Audio' ? 'Audio del boletín' : texto, conTiempo ? Math.max(1, Math.round(x.s / 60)) + ' min' : '', diaLargo(d)].filter(Boolean).join(', '); // el nombre empieza por lo que se ve
    if (!ASE.sitioPublico) return h('a', {class: clase, href: WEB + '#dia-' + d, rel: 'noopener', 'aria-label': rotulo, 'data-t': 'Se escucha en la web pública'}, dentro);
    return h('button', {class: clase, type: 'button', 'data-oir': d, 'aria-pressed': String(suena(d)), 'aria-label': rotulo, 'data-t': 'Boletín en audio\n' + hablado(x.s), onclick: () => P.alternar(d)}, dentro);
  };
  const suena = d => !!(act && act.d === d && !audio.paused);
  const marcar = () => $$('[data-oir]').forEach(b => b.setAttribute('aria-pressed', String(suena(b.dataset.oir))));
  P.alternar = d => { if (!act || act.d !== d) return abrir(d); if (audio.paused) sonar(); else audio.pause(); };
  const sonar = () => audio.play().catch(e => { if (e.name !== 'AbortError' && e.name !== 'NotAllowedError') fallo(); });
  const fallo = () => { if (act) { caja.ahora.textContent = 'No se ha podido cargar el audio. Prueba a descargarlo.'; act.roto = true; } };

  /* ---------- lo que se recuerda en este navegador: por dónde iba y a qué velocidad ---------- */
  const recuerdo = () => { try { return JSON.parse(localStorage.getItem('ase.podcast')) || {}; } catch (e) { return {}; } };
  const anota = () => { if (act) try { localStorage.setItem('ase.podcast', JSON.stringify({d: act.d, t: audio.ended ? 0 : Math.floor(audio.currentTime), v: audio.playbackRate})); } catch (e) { /* sin almacenamiento */ } };

  /* ---------- reproductor ---------- */
  const VELOCIDADES = [1, 1.2, 1.5, .8];
  function montar() {
    audio = new Audio(); audio.preload = 'metadata'; const c = caja = {}, r = recuerdo();
    const b = (clase, rotulo, onclick, ...k) => h('button', {class: clase, type: 'button', 'aria-label': rotulo, 'data-t': rotulo, onclick}, k);
    c.play = h('button', {class: 'redondo oir__p', type: 'button', 'aria-pressed': 'false', 'aria-label': 'Reproducir o parar', onclick: () => P.alternar(act.d)}, SONAR());
    c.titulo = h('a', {class: 'oir__t', href: '#inicio'}); c.ahora = h('p', {class: 'oir__a', 'aria-live': 'off'});
    c.pos = h('input', {type: 'range', min: 0, max: 1, step: 1, 'aria-label': 'Posición en el episodio'}); c.va = h('span', {class: 'oir__r', text: '0:00'}); c.dura = h('span', {class: 'oir__r'});
    c.vel = h('button', {class: 'oir__v', type: 'button', 'aria-label': 'Velocidad', 'data-t': 'Velocidad', onclick: () => { audio.defaultPlaybackRate = audio.playbackRate = VELOCIDADES[(VELOCIDADES.indexOf(audio.playbackRate) + 1) % VELOCIDADES.length]; }});
    c.texto = h('button', {class: 'oir__m', type: 'button', 'aria-expanded': 'false', 'aria-controls': 'oir-panel', onclick: () => abrirPanel(c.panel.hidden)}, icono(trazo('M3 5h14M3 10h14M3 15h9')), h('span', {text: 'Capítulos y texto'}));
    c.baja = h('a', {class: 'oir__m', download: '', 'aria-label': 'Descargar en MP3', 'data-t': 'Descargar en MP3'}, icono(trazo('M10 2.5v10M5.5 8.5 10 13l4.5-4.5M3 17.5h14')));
    c.caps = h('ol', {class: 'oir__c'}); c.letra = h('div', {class: 'oir__l', tabindex: '0', role: 'group', 'aria-label': 'Transcripción'});
    c.panel = h('div', {class: 'oir__x', id: 'oir-panel', hidden: true}, h('div', {class: 'oir__xc'}, h('div', null, h('h2', {text: 'Capítulos'}), c.caps), h('div', null, h('h2', {text: 'Lo que se oye'}), c.letra)));
    c.e = h('section', {class: 'oir', 'aria-label': 'Reproductor del podcast', hidden: true, onkeydown: e => { if (e.key === 'Escape' && !c.panel.hidden) { abrirPanel(false); c.texto.focus(); } }}, c.panel,
      h('div', {class: 'oir__b'}, h('div', {class: 'oir__i'}, b('oir__s', 'Retroceder 15 segundos', () => ir(audio.currentTime - 15), icono(trazo('M4.5 6.5A7 7 0 1 1 3 11M4.5 2.5v4h4'))), c.play, b('oir__s', 'Pasar a la siguiente pieza', () => ir(siguiente()), icono(trazo('M4 4l7 6-7 6zM15.5 4v12')))),
        h('div', {class: 'oir__q'}, c.titulo, c.ahora), h('div', {class: 'oir__d'}, c.va, c.pos, c.dura), h('div', {class: 'oir__k'}, c.vel, c.texto, c.baja, b('oir__m', 'Cerrar el reproductor', cerrar, icono(trazo('M4 4l12 12M16 4 4 16'))))));
    document.body.append(c.e);
    audio.playbackRate = audio.defaultPlaybackRate = VELOCIDADES.includes(r.v) ? r.v : 1; pintaVelocidad();
    c.pos.addEventListener('input', () => ir(Number(c.pos.value)));
    audio.addEventListener('play', estado); audio.addEventListener('pause', () => { estado(); anota(); }); audio.addEventListener('ended', () => { estado(); anota(); });
    audio.addEventListener('ratechange', () => { pintaVelocidad(); anota(); }); audio.addEventListener('timeupdate', late); audio.addEventListener('error', () => { if (audio.getAttribute('src')) fallo(); });
    audio.addEventListener('loadedmetadata', () => { if (!act) return; if (act.desde) { audio.currentTime = act.desde; act.desde = 0; } if (isFinite(audio.duration)) act.s = audio.duration; late(); });
    if ('mediaSession' in navigator) Object.entries({play: sonar, pause: () => audio.pause(), seekbackward: () => ir(audio.currentTime - 15), seekforward: () => ir(audio.currentTime + 30), previoustrack: () => ir(anterior()), nexttrack: () => ir(siguiente()), seekto: x => ir(x.seekTime)}).forEach(([k, f]) => { try { navigator.mediaSession.setActionHandler(k, f); } catch (e) { /* este navegador no la tiene */ } });
  }
  const pintaVelocidad = () => { caja.vel.textContent = num(audio.playbackRate, audio.playbackRate % 1 ? 1 : 0) + '×'; };
  const estado = () => { caja.play.setAttribute('aria-pressed', String(!audio.paused)); marcar(); };
  const ir = t => { if (!act) return; t = limitar(t, 0, act.s - .5); if (audio.readyState) audio.currentTime = t; else act.desde = t; act.quieto = 0; late(); };
  const cual = (l, k, t) => { let i = -1; while (i + 1 < l.length && l[i + 1][k] <= t + .05) i++; return i; };
  const siguiente = () => { const c = act.caps[cual(act.caps, 'startTime', audio.currentTime) + 1]; return c ? c.startTime : act.s; };
  const anterior = () => { const i = cual(act.caps, 'startTime', audio.currentTime), c = act.caps[audio.currentTime - (act.caps[i] || {startTime: 0}).startTime > 4 ? i : i - 1]; return c ? c.startTime : 0; };
  function cerrar() { anota(); audio.pause(); caja.e.hidden = true; document.body.classList.remove('con-oir'); const d = act.d; act = null; marcar(); const b = $(`[data-oir="${d}"]`); if (b) b.focus({preventScroll: true}); }

  async function abrir(d) {
    const x = P.de(d); if (!x) return; if (!caja) montar();
    const r = recuerdo(), t = ((ASE.diario.indice || {}).dias || []).find(y => y.d === d);
    act = {d, s: x.s, caps: [], frases: [], c: -1, f: -1, desde: r.d === d && r.t > 20 && r.t < x.s - 20 ? r.t - 3 : 0, quieto: 0};
    audio.src = x.u || fichero(d, 'mp3'); sonar(); // antes de esperar a nada: el navegador solo deja sonar dentro del gesto
    caja.titulo.textContent = 'Boletín del ' + diaLargo(d, true); caja.titulo.href = enlace('dia-' + d); caja.ahora.textContent = (t && t.t) || ''; caja.dura.textContent = reloj(x.s); caja.pos.max = Math.floor(x.s); caja.baja.href = x.u || fichero(d, 'mp3');
    vaciar(caja.caps); vaciar(caja.letra); caja.e.hidden = false; document.body.classList.add('con-oir'); late();
    if ('mediaSession' in navigator) navigator.mediaSession.metadata = new MediaMetadata({title: traducir((t && t.t) || 'Boletín del ' + diaLargo(d, true)), artist: 'ASE', album: traducir('Algoritmos, Sociedad y Evidencia'), artwork: [{src: RAIZ + 'podcast' + SUFIJO + '.jpg', sizes: '3000x3000', type: 'image/jpeg'}]});
    const [c, v] = await Promise.all([fetch(fichero(d, 'capitulos.json')).then(q => q.ok ? q.json() : {}).catch(() => ({})), fetch(fichero(d, 'vtt')).then(q => q.ok ? q.text() : '').catch(() => '')]);
    if (!act || act.d !== d) return; act.caps = traducir.hecho(c.chapters || []); act.frases = traducir.hecho(leer(v)); pintarPanel(); late();
  }
  const segundos = t => t.split(':').reduce((a, b) => a * 60 + Number(b), 0);
  const leer = v => v.split(/\n\n+/).map(b => /^([\d:.]+) --> [\d:.]+\s*\n<v ([^>]+)>([\s\S]+)$/.exec(b.trim())).filter(Boolean).map(m => ({a: segundos(m[1]), v: m[2], t: m[3]}));

  /* ---------- capítulos y transcripción: la frase que suena va marcada, y al pulsar otra se salta a ella ---------- */
  function abrirPanel(si) { caja.panel.hidden = !si; caja.texto.setAttribute('aria-expanded', String(si)); if (si) { act.f = -1; act.quieto = 0; late(); } }
  function pintarPanel() {
    vaciar(caja.caps); vaciar(caja.letra); act.c = act.f = -1; let p = null, voz = '', k = 0;
    act.caps.forEach(c => caja.caps.append(h('li', null, h('button', {type: 'button', onclick: () => { ir(c.startTime); if (audio.paused) sonar(); }}, h('span', {text: reloj(c.startTime)}), h('b', {text: c.title})))));
    act.frases.forEach(f => {
      let corte = !p || f.v !== voz; while (k < act.caps.length && act.caps[k].startTime <= f.a + .05) { caja.letra.append(h('h3', {text: act.caps[k++].title})); corte = true; }
      if (corte) { p = h('p', null, h('b', {text: f.v})); caja.letra.append(p); voz = f.v; }
      f.e = h('span', {text: f.t, onclick: () => { ir(f.a); if (audio.paused) sonar(); }}); p.append(' ', f.e);
    });
    if (!act.frases.length) caja.letra.append(h('p', {text: 'La transcripción no está disponible.'}));
  }
  ['wheel', 'touchmove', 'keydown'].forEach(k => document.addEventListener(k, e => { if (act && caja.letra.contains(e.target)) act.quieto = Date.now(); }, {passive: true})); // si alguien está leyendo, el texto no se mueve solo
  let ultima = 0;
  function late() {
    if (!act) return; const t = audio.readyState ? audio.currentTime : act.desde || 0;
    caja.va.textContent = reloj(t); caja.dura.textContent = reloj(act.s); caja.pos.max = Math.floor(act.s); caja.pos.value = Math.floor(t); caja.pos.style.setProperty('--p', t / act.s * 100 + '%'); caja.pos.setAttribute('aria-valuetext', hablado(t) + ' de ' + hablado(act.s));
    const c = cual(act.caps, 'startTime', t);
    if (c !== act.c) { act.c = c; if (c >= 0 && !act.roto) caja.ahora.textContent = act.caps[c].title; [...caja.caps.children].forEach((li, i) => { if (i === c) li.firstChild.setAttribute('aria-current', 'true'); else li.firstChild.removeAttribute('aria-current'); }); }
    if (!caja.panel.hidden) {
      const f = cual(act.frases, 'a', t);
      if (f !== act.f) { const antes = act.frases[act.f], x = act.frases[f]; if (antes) antes.e.className = ''; act.f = f; if (x) { x.e.className = 'suena'; if (Date.now() - act.quieto > 6000) { const l = caja.letra; l.scrollTo({top: x.e.offsetTop - l.offsetTop - l.clientHeight * .35, behavior: quieto() ? 'auto' : 'smooth'}); } } }
    }
    if (Date.now() - ultima > 5000 && !audio.paused) { ultima = Date.now(); anota(); }
  }

  /* ---------- cómo seguirlo: va en la vista de suscripción ---------- */
  P.seguir = conf => {
    const d = P.ultimo(); if (!d) return null; const u = P.canal, sin = u.replace('https://', '');
    const APPS = [['Apple Podcasts', 'podcast://' + sin], ['Pocket Casts', 'pktc://subscribe/' + sin], ['Overcast', 'overcast://x-callback-url/add?url=' + encodeURIComponent(u)], ['AntennaPod', 'https://antennapod.org/deeplink/subscribe?url=' + encodeURIComponent(u) + '&title=ASE']];
    const fijos = ((conf || {}).directorios || {})[IDIOMA] || []; // donde la dirección lo haya dado de alta
    return h('section', {class: 'alta__otra', id: 'podcast'}, h('h2', {text: 'Escúchalo como podcast'}), h('p', {class: 'prosa', text: 'El boletín de cada día contado por dos voces sintéticas en seis o siete minutos, con sus fuentes en las notas. Ábrelo en tu aplicación y los episodios nuevos llegarán solos.'}),
      h('p', {class: 'chips'}, fijos.concat(APPS.filter(a => !fijos.some(f => f[0] === a[0]))).map(([n, a]) => h('a', {class: 'boton', href: a, rel: 'noopener', text: n}))),
      h('p', {class: 'nota', text: 'Los enlaces abren la aplicación si la tienes. Si usas otra, copia esta dirección y pégala donde diga «Añadir por URL» o «RSS».'}), h('p', {class: 'alta__dir'}, h('code', {text: u})),
      h('p', {class: 'chips'}, h('button', {class: 'boton', type: 'button', text: 'Copiar la dirección', onclick: e => copiar(u, e.currentTarget)}), P.boton(d, 'boton boton--llano boton--oir2', 'Oír el último', true), h('a', {class: 'boton boton--llano', href: '#hemeroteca', text: 'Todos los episodios'})));
  };
})();
