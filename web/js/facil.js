'use strict';
/* ASE en lectura fácil: frases cortas, una idea por línea y las palabras difíciles explicadas. */
ASE.registrar('facil', {
  montar(v) {
    const B = [['¿Qué es ASE?', ['ASE es un observatorio.', 'Un observatorio es un equipo que mira un tema con atención y cuenta lo que ve.', 'ASE mira la inteligencia artificial.', 'También se llama IA.', 'La IA son programas de ordenador que hacen tareas que antes solo hacían las personas.', 'Por ejemplo, escribir un texto, traducir o reconocer una cara.', 'ASE cuenta cómo cambia la IA la vida de la gente.', 'Por ejemplo, en el trabajo, en la escuela o en la salud.']],
      ['¿Qué puedes hacer en esta web?', ['Puedes leer las noticias de cada día.', 'Cada noticia tiene un título y un texto corto.', 'Puedes ver dibujos con datos.', 'Puedes buscar libros, artículos, informes y encuestas.', 'Una encuesta es una lista de preguntas que se hace a muchas personas.', 'Puedes mover los mandos de los instrumentos y ver cómo cambian los datos.']],
      ['¿Quién escribe los textos?', ['Los textos de cada día los escribe un programa de IA.', 'El programa lee un documento y hace un resumen.', 'El programa se puede equivocar.', 'Por eso esos textos llevan un aviso.', 'El aviso dice: «Sin revisar».', 'Eso quiere decir que ninguna persona del observatorio ha comprobado el texto.', 'Cuando una persona lo comprueba, el aviso cambia.', 'Entonces dice: «Validada».']],
      ['¿Qué haces si no te fías de un dato?', ['Debajo de cada texto hay un enlace.', 'El enlace pone «Leer la fuente».', 'La fuente es el documento de donde sale el dato.', 'Si ves un error, nos puedes avisar.', 'El enlace para avisar está al final de cada página.']],
      ['¿Quién dirige ASE?', ['El director es Juan Sebastián Fernández-Prados.', 'Es profesor de Sociología en la Universidad de Almería.', 'La Sociología estudia cómo viven las personas en sociedad.']]];
    poner(v, [h('header', {class: 'testa testa--albero'}, h('div', {class: 'cont testa__c'}, h('h1', {text: 'ASE en lectura fácil'}), h('p', {text: 'Esta página explica el observatorio con frases cortas y palabras sencillas.'}))),
      h('div', {class: 'cont cuerpo facil'}, B.map(b => h('section', null, h('h2', {text: b[0]}), b[1].map(t => h('p', {text: t})))), h('div', {class: 'lim'}, h('p', null, h('b', {text: 'Aviso. '}), 'Este texto sigue las pautas de lectura fácil. Todavía no lo han validado personas con dificultades de comprensión, que es el paso que pide la norma.')), h('p', null, h('a', {class: 'boton boton--lleno', href: '#inicio', text: 'Ir a las noticias de hoy'})))]);
  }
});
