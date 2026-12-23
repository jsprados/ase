'use strict';
/* Suscripción: el boletín de cada día por correo, como podcast o por RSS. El correo se activa en datos/base/correo.json; mientras no lo
   esté, la web pública lo dice y ofrece el RSS, y la copia privada enseña la ventana y lo que falta. */
ASE.registrar('suscripcion', {async montar(v, p) {
  const [c, pod] = await Promise.all(['correo', 'podcast'].map(f => fetch(DATOS + f + '.json').then(r => r.ok ? r.json() : {}).catch(() => ({})))), abierto = !!(c.activo && c.alta && enlaceSeguro(c.alta[IDIOMA])), ver = abierto || !ASE.sitioPublico;
  const L = [['es', 'Español'], ['en', 'Inglés']]; let lengua = IDIOMA;
  const estado = h('p', {class: 'alta__e', role: 'status', hidden: true}), di = (t, mal) => { estado.hidden = false; estado.classList.toggle('alta__e--mal', !!mal); vaciar(estado).append(t); };
  const correo = h('input', {type: 'email', id: 'alta-correo', name: c.campo || 'EMAIL', autocomplete: 'email', required: true, placeholder: 'nombre@correo.es', maxlength: 254});
  const acepta = h('input', {type: 'checkbox', id: 'alta-acepta', required: true}), envia = h('button', {class: 'boton boton--lleno', type: 'submit', text: 'Suscribirme'});
  const form = h('form', {class: 'alta', method: 'post', target: '_blank', novalidate: true, 'aria-labelledby': 'alta-t', onsubmit: async e => {
    if (!correo.checkValidity()) { e.preventDefault(); di('Escribe un correo completo, por ejemplo nombre@correo.es.', true); correo.focus(); return; }
    if (!acepta.checked) { e.preventDefault(); di('Marca la casilla para que podamos enviarte el boletín.', true); acepta.focus(); return; }
    if (!abierto) { e.preventDefault(); di('Vista previa: todavía no se guarda ningún correo ni se envía nada.'); return; }
    form.action = c.alta[lengua] || c.alta[IDIOMA]; // si el navegador no deja leer la respuesta, el alta sigue en la página del servicio de envío
    if (!window.fetch) return; e.preventDefault(); envia.disabled = true;
    try {
      const r = await fetch(form.action + (form.action.includes('?') ? '&' : '?') + 'isAjax=1', {method: 'POST', body: new FormData(form)}), j = await r.json();
      if (j.success) { form.reset(); di('Falta un paso: abre el mensaje que te acabamos de enviar y confirma. Si no lo ves, mira en el correo no deseado.'); } else di('No se ha podido completar el alta. Revisa la dirección e inténtalo otra vez.', true);
    } catch (x) { form.submit(); }
    envia.disabled = false;
  }}, h('h2', {id: 'alta-t', text: 'Recíbelo cada mañana en tu correo'}),
    h('div', {class: 'campo'}, h('label', {for: 'alta-correo', text: 'Tu correo'}), correo),
    segmentos({rotulo: 'Lengua del boletín', opciones: L, valor: lengua, grupo: true, alCambiar: x => { lengua = x; }}),
    h('label', {class: 'alta__ok', for: 'alta-acepta'}, acepta, h('span', {text: 'Quiero recibir el boletín diario de ASE y he leído qué se hace con mi correo.'})),
    h('input', {type: 'text', name: 'email_address_check', tabindex: '-1', autocomplete: 'off', 'aria-hidden': 'true', class: 'alta__trampa'}), h('input', {type: 'hidden', name: 'locale', value: IDIOMA}),
    envia, estado, h('p', {class: 'nota', text: 'Te llegará un mensaje para confirmar. Hasta que lo confirmes no te enviamos nada.'}));
  const canal = 'https://www.ase.es/' + (IDIOMA === 'es' ? '' : IDIOMA + '/') + 'canales/diario.xml', ult = Object.keys(ASE.diario.boletines || {}).sort().reverse().find(d => ASE.diario.boletin(d)), b = ult && ASE.diario.boletin(ult);
  const rss = h('section', {class: 'alta__otra'}, h('h2', {text: 'O síguelo por RSS'}), h('p', {class: 'prosa', text: 'Un lector de RSS es un programa o una web que te avisa cuando una página publica algo. Copia esta dirección en el tuyo: cada día trae los titulares y el boletín en PDF.'}), h('p', {class: 'alta__dir'}, h('code', {text: canal})), h('p', {class: 'chips'}, h('button', {class: 'boton', type: 'button', text: 'Copiar la dirección', onclick: e => copiar(canal, e.currentTarget)}), h('a', {class: 'boton boton--llano', href: (IDIOMA === 'es' ? 'https://www.ase.es/' : 'https://www.ase.es/en/') + 'canales/diario.xml', text: 'Abrirla'})),
    h('details', null, h('summary', {text: 'Los demás canales'}), h('ul', {class: 'met__r alta__c'}, [['resenas', 'Reseñas'], ['series', 'Series y registros'], ['colecciones', 'Colecciones de libros'], ...APARTADOS.map(a => [a.id, a.n])].map(([f, n]) => h('li', null, h('a', {href: canal.replace('diario.xml', f + '.xml'), text: n}))))));
  const datos = h('section', {class: 'alta__datos', id: 'alta-datos'}, h('h2', {text: 'Qué hacemos con tu correo'}), h('ul', {class: 'met__r'},
    h('li', null, h('b', {text: 'Para qué. '}), 'Solo para enviarte el boletín. Ni publicidad ni cesiones a terceros.'), h('li', null, h('b', {text: 'Quién responde. '}), c.responsable || 'Juan Sebastián Fernández-Prados, director del observatorio', c.contacto ? [', ', h('a', {href: 'mailto:' + c.contacto, text: c.contacto})] : null, '.'),
    h('li', null, h('b', {text: 'Dónde se guarda. '}), 'En el servicio de envío, Brevo, que lo trata por cuenta del observatorio. La web no lo guarda.'), h('li', null, h('b', {text: 'Con qué permiso. '}), 'Con el tuyo, que das al confirmar y puedes retirar cuando quieras.'),
    h('li', null, h('b', {text: 'Hasta cuándo. '}), 'Hasta que te des de baja, con el enlace que lleva cada mensaje.'), h('li', null, h('b', {text: 'Tus derechos. '}), 'Puedes pedir ver, corregir o borrar tus datos, y reclamar ante la ', h('a', {href: 'https://www.aepd.es/', rel: 'noopener', text: 'Agencia Española de Protección de Datos'}), '.')));
  const falta = !ASE.sitioPublico && !abierto ? h('div', {class: 'lim'}, h('p', null, h('b', {text: 'Solo lo ves tú, en la copia privada. '}), 'Así será la ventana. En la web pública sale el RSS y un aviso de que el alta por correo no está abierta, hasta que exista la cuenta del servicio de envío.')) : null;
  const cerrado = h('section', {class: 'alta alta--no'}, h('h2', {text: 'Por correo, todavía no'}), h('p', {class: 'prosa', text: 'El alta por correo no está abierta. Mientras tanto, puedes escucharlo como podcast, seguirlo por RSS o descargarlo en PDF.'}), h('p', {class: 'chips'}, b ? h('a', {class: 'boton boton--lleno', href: b.url, text: 'Descargar el último en PDF'}) : null, h('a', {class: 'boton', href: '#hemeroteca', text: 'Ver los anteriores'})));
  poner(v, [testa({id: 'suscripcion', titulo: 'El boletín, cada mañana', texto: 'La edición del día en unas páginas: titulares, reseñas breves, infografías y la lista completa de lo que ha entrado. También en audio, como podcast. En español y en inglés, gratis.', color: 'albero'}),
    h('div', {class: 'cont cuerpo'}, falta, h('div', {class: 'altas'}, ver ? form : cerrado, ASE.podcast.seguir(pod), rss), ver ? datos : null, h('p', {class: 'nota'}, 'La selección es automática y las reseñas se redactan con IA, sin revisar por la dirección. ', h('a', {href: '#metodo', text: 'Cómo se hace'}), '.'))]);
  this.entrar(p);
}, entrar(p) { if (p && p[0]) setTimeout(() => { const x = $('#' + p[0]); if (x) x.scrollIntoView(); }, 60); }});
