# ASE, Algoritmos, Sociedad y Evidencia

Observatorio permanente sobre inteligencia artificial y sociedad (nombre provisional). Dirección: Juan Sebastián Fernández-Prados, Universidad de Almería. Web: https://www.ase.es/

Cada día reúne libros, artículos, preprints, informes, encuestas, datos y normas sobre la IA y la sociedad, escribe titulares y reseñas breves con infografías, y lo guarda todo por fecha y por apartado. La cobertura es la que declara la página de Método: no es exhaustiva ni funciona en tiempo real.

## Cómo se actualiza

| Paso | Quién | Cuándo | Dónde queda |
|---|---|---|---|
| 1. Recoger y cribar | `ingesta/recoger.py`, con reglas públicas y sin IA | Cada día, en la tarea diaria y en GitHub Actions como respaldo | `datos/archivo/AAAA/AAAA-MM-DD.json` |
| 2. Series y registros | `ingesta/series.py`, dentro de la recogida, sin IA | Cada día; solo se anota lo que cambia | `datos/estado/series.json`, y una pieza en el archivo si la edición nueva trata de la IA |
| 3. Colecciones y catálogos de libros | `ingesta/colecciones.py` y `ingesta/catalogos.py`, dentro de la recogida, sin IA | Cada día, con las consultas repartidas en varios días | `datos/estado/colecciones.json` y `datos/estado/catalogos.json`, y una pieza en el archivo por cada libro nuevo que cumple |
| 4. Revistas | `ingesta/lectores.py` y `ingesta/revistas.py`, dentro de la recogida, sin IA | Cada día | Una pieza en el archivo por cada artículo que cumple, y `datos/estado/lista.json`, con el último de cada revista |
| 5. Tablas oficiales | `ingesta/eurostat.py` y `ingesta/oficial.py` | Cada día; solo cambian cuando Eurostat publica | `datos/base/`, y el dato del día en el archivo |
| 6. Titulares, reseñas e infografías | Un modelo de lenguaje (Claude) que sigue `EDICION.md` | Una vez al día | `datos/ediciones/AAAA-MM-DD.json` |
| 7. Libros comprobados | Un modelo de lenguaje (Claude), con `ingesta/comprobados.py` | Una vez a la semana, los miércoles | `datos/base/colecciones.json` y la pestaña Libros de la hoja de trabajo |
| 8. Poner al día las fichas de series y sumar las nuevas | Un modelo de lenguaje (Claude), con el documento del productor | Una vez a la semana | `datos/base/series.json`; las fichas semilla y la cola de candidatas, en la hoja de trabajo |
| 9. Construir, comprobar y publicar | `construir.py` y `pruebas/comprobar.py`, en GitHub Actions | Con cada subida | GitHub Pages |
| 10. Cotejar las fichas propuestas | `ingesta/cotejo.py`, dentro de la tarea diaria, sin IA | Cada mañana, las nuevas y las que han cambiado | Pestaña `Comprobación` de la hoja de trabajo |
| 11. Validar | La dirección, en la mesa de redacción de la copia privada o en la hoja de trabajo | Cuando quiera | Hoja de trabajo privada |
| 12. Traer las fichas de la hoja: lo validado y, con «Sin revisar», lo que pasa el cotejo | `ingesta/hoja.py`, dentro de la tarea diaria | Cada mañana | `datos/hoja/validado.json` y `datos/hoja/sin_revisar.json`, y la marca `revisada` de series, revistas, ediciones, reseñas, encuestas y archivos |
| 13. Renovar la copia privada | `ingesta/copia.py` prepara lo que ha cambiado y la tarea diaria lo sube | Cada mañana | La copia privada, fuera de este repositorio |
| 14. Portadas | `ingesta/portadas.py`, sin IA | Con la edición y en cada pasada de GitHub, las de obras nuevas | `datos/portadas/`, con la licencia de cada una |
| 15. Inglés | Un modelo de lenguaje (Claude) que sigue `EDICION.md`, con `ingesta/idioma.py` | Con la edición | `datos/en/` |
| 16. Boletín en PDF | `prensa/boletin.py`, en GitHub Actions, sin IA | Con cada subida, los que faltan o han cambiado | Rama `boletines` y `https://www.ase.es/boletin/` |
| 17. Guion del podcast | Un modelo de lenguaje (Claude) que sigue `EDICION.md`; `ingesta/guion.py` comprueba cada cifra y cada nombre | Con la edición | `datos/podcast/AAAA-MM-DD.json` |
| 18. Voz y canal del podcast | `prensa/podcast.py`, en GitHub Actions, con voces sintéticas abiertas | Al subir el guion, los que faltan o han cambiado | Entregas `podcast-AAAA-MM`, rama `podcast`, `https://www.ase.es/podcast/` y `canales/podcast.xml` |
| 19. Boletín por correo | `ingesta/correo.py`, en GitHub Actions | Apagado hasta que se active en `datos/base/correo.json` | Campañas del servicio de envío |
| 20. Imagen de cada página | `prensa/tarjetas.py`, en GitHub Actions, sin IA | Con cada subida, las que faltan o han cambiado. Las de reseñas sin sello caducan a los 60 días | Rama `tarjetas`, que no guarda historia, y `https://www.ase.es/tarjetas/` |
| 21. Avisar a los buscadores | El trabajo `buscadores` de `actualizar.yml`, con `ingesta/buscadores.py`, sin IA | Apagado hasta que se active en `datos/base/buscadores.json`. Encendido, una vez al día y solo de páginas oficiales o con sello | IndexNow, que usan Bing y otros |
| 22. Avisar si falta algo del día | El trabajo `avisar` de `actualizar.yml`, con `pruebas/viva.py`, sin IA | En las pasadas de las 10:41 y las 17:17, hora UTC | La ejecución sale en rojo y GitHub escribe a quien programó el flujo, si tiene encendidos los avisos de Actions |

Lo que hacen los pasos 6, 7, 8 y 17, el directorio de encuestas y las fichas del paso 12 que la dirección todavía no ha decidido salen con la etiqueta «Sin revisar». Si un día falla la edición, la portada sigue con la última y, desde el mediodía, dice que la de ese día no ha salido. La página de ese día muestra las piezas con más puntuación.

Los lunes, la recogida pregunta a Crossref si algún preprint ya ha salido en una revista, y lo enlaza. Cuando la revista anuncia un DOI que todavía no existe, la pieza enlaza la página de la revista, y cada pasada vuelve a mirar si ya funciona.

La recogida se corta sola para no perder lo leído por culpa de una fuente lenta: a los 8 minutos y 40 segundos en la tarea diaria, que le da diez, y a los 25 en GitHub. Lo que no da tiempo a leer sale como fuente sin respuesta y se intenta en la pasada siguiente.

GitHub retrasa a menudo sus tareas programadas, a veces varias horas. Por eso la publicación puntual depende de la subida de la tarea diaria, y las cuatro pasadas de GitHub son un respaldo. GitHub también suspende los flujos programados tras 60 días sin actividad en el repositorio; se reactivan en la pestaña Actions.

## Qué hay en cada carpeta

| Ruta | Contenido |
|---|---|
| `web/` | La aplicación: HTML, CSS y JavaScript sin dependencias. Los datos se añaden al construir |
| `datos/archivo/` | Un fichero por día con todas las piezas: metadatos y clasificación propuesta, nunca resúmenes ajenos |
| `datos/ediciones/` | Titulares, reseñas e infografías de cada día |
| `datos/podcast/` | El guion del podcast de cada día, sacado solo de su edición |
| `datos/base/` | Biblioteca de la dirección, tablas de Eurostat, resultados del CIS y catálogos. `series.json` tiene la ficha de cada serie vigilada, y `colecciones.json`, la de cada colección de libros y los libros comprobados. `revistas.json`, la ficha y la medida de cada revista. `encuestas.json`, el directorio de encuestas y los archivos donde se han buscado. Solo las dos tablas de Eurostat (`personas.json` y `empresas.json`) se rehacen solas; lo demás se cambia a mano |
| `datos/estado/` | Última lectura de cada fuente y, en `series.json`, la última edición, el recuento y los cambios vistos en cada serie. `colecciones.json` y `catalogos.json` guardan los libros ya vistos; `dudas-libros.json`, los que un programa no puede decidir. `lista.json`, el último artículo visto de cada revista |
| `datos/hoja/` | Lo que sale de la hoja de trabajo. `validado.json`, lo que ha validado la dirección. `sin_revisar.json`, las fichas de artículos e informes que pasan el cotejo y la esperan. Los escribe `ingesta/hoja.py`; no se editan. `semillas_releidas.json`, la huella de las fichas de la primera cartografía que se han vuelto a leer con su documento |
| `datos/correcciones.json` | Errores corregidos, con su fecha. Si la corrección es de una reseña lleva su `id`, y la página de esa reseña enseña «Corregida el…» |
| `datos/base/retiradas.json` | Piezas que entraron sin cumplir el criterio, o repetidas: `id`, `fecha` y `motivo`. Siguen en el archivo para que no vuelvan a entrar, pero no salen en las listas ni en los recuentos |
| `datos/base/enmiendas.json` | Cada dato corregido en una pieza del archivo: `id`, `fecha`, `que`, `antes` y `ahora`. Sale en Método, en Correcciones |
| `ingesta/` | Lectores de fuentes, cribado, edición y subida. La lista de fuentes está en `ingesta/fuentes.json` |
| `datos/portadas/` | Portadas y primeras páginas originales con licencia para enseñarlas, y `indice.json` con su procedencia |
| `datos/en/` | Traducciones al inglés: `interfaz.json`, `fichas.json` y una por edición |
| `prensa/` | El boletín en PDF: composición, estilos para papel y tipografías; `accesible.py` lo deja listo para los lectores de pantalla. `tarjetas.py`, la imagen de cada página. Y el podcast: `podcast.py` graba, escucha y monta; `decir.py` pasa cifras y siglas a palabras, y `sintonia.py` hace la música |
| `construir.py` | Hace `_site/`: compila el archivo, crea una página por día y por reseña, los canales RSS y el mapa del sitio |
| `secciones.py` | La dirección propia de cada sección de la aplicación, con su título, su descripción y lo que se lee en ella sin JavaScript. También la agenda de los plazos del Reglamento, `canales/reglamento.ics` |
| `pruebas/` | `comprobar.py` impide publicar si aparece algo interno, sin fuente o mal formado. `series.py` prueba sin conexión los lectores y qué cambios generan una pieza. `libros.py`, la vigilancia de libros. `revistas.py`, la de revistas. `hoja.py`, que solo sale lo validado y lo que pasa el cotejo, cada cosa con su etiqueta. `cotejo.py`, qué se da por encontrado al cotejar una ficha. `copia.py`, que la copia privada recibe lo nuevo y conserva lo suyo. `correo.py`, los envíos, con un servicio simulado. `podcast.py`, que la comprobación de los guiones ve lo que tiene que ver, y el canal. `metadatos.py`, que los títulos no mezclen lenguas, los apellidos no se partan y dos versiones de un depósito no entren dos veces. `edicion.py`, que una edición no se ponga el sello de la dirección ni lleve direcciones web, y que se vea el resumen que trae órdenes para quien redacta. `entrada.py`, que no vuelva a entrar lo que se retiró y que ninguna pieza conserve un dato ya enmendado. `boletin.py`, cuándo se rehace un PDF. `propias.py`, que cada sección con dirección propia tenga su título, su texto sin JavaScript y sus enlaces, y que el mapa del sitio y la agenda cuadren. `tarjetas.py`, qué imagen va en cada página, sin dibujarla. `difusion.py`, que el aviso a los buscadores solo anuncie lo que puede, con un servicio simulado. `viva.py` mira la web publicada y dice si falta la edición, el PDF o el audio del día. `ingles.py` busca los menús sin traducir. `navegador.py` mide en Chrome si la página salta al cargar, el título de cada pestaña, los nombres de los botones, el contraste y el teclado; se pasa a mano cuando cambia algo en `web/` |
| `apps-script/` | Servidor opcional que entrega solo las filas validadas de la hoja de trabajo |
| `sitio/` | Ficheros fijos: `CNAME`, `robots.txt`, icono, imagen general para compartir, la página de error y `rase/`, que orienta a quien llega de una cita de la revista que usó antes esta dirección |

## Órdenes útiles

```
python3 ingesta/recoger.py                     # recoge lo de hoy
python3 ingesta/edicion.py candidatas          # lista corta con resúmenes para escribir la edición
python3 ingesta/edicion.py comprobar           # revisa la edición escrita
python3 ingesta/series.py                      # lee las series vigiladas y enseña lo que ve, sin guardar nada
python3 ingesta/colecciones.py                 # lee las colecciones vigiladas y enseña lo que ve, sin guardar nada
python3 ingesta/catalogos.py                   # lo mismo con los catálogos de libros
python3 ingesta/revistas.py                    # último artículo de cada revista y cuáles callan
python3 ingesta/revistas.py comunicar          # pregunta ahora por las que contengan ese texto, sin guardar nada
python3 ingesta/comprobados.py pendientes      # libros que han entrado solos y nadie ha comprobado, y dudas
python3 ingesta/comprobados.py cobertura       # libros por ámbito y lengua, para saber dónde faltan
python3 ingesta/comprobados.py registros 978…  # qué dicen de un ISBN Crossref y tres catálogos nacionales o universitarios
python3 ingesta/cotejo.py lecturas/            # coteja las fichas nuevas con su documento y prepara lo que hay que escribir en la hoja
python3 ingesta/hoja.py --ensayo lecturas/     # qué saldría de la hoja de trabajo, sin escribir nada
python3 ingesta/portadas.py --dia 2026-12-24   # busca las portadas con licencia de las obras reseñadas ese día
python3 ingesta/idioma.py faltan               # lo que no tiene traducción al inglés; «guardar» y «comprobar» completan el paso
python3 pruebas/navegador.py                   # dos minutos, después de construir; necesita Chrome
python3 pruebas/ingles.py /tmp/menus.json      # recorre la web inglesa ya construida y apunta los menús que siguen en español; necesita Chrome
python3 prensa/boletin.py 2026-12-24           # el boletín de un día en PDF, en las dos lenguas, en _boletin/
python3 prensa/tarjetas.py --muestra 0a52f4cae9   # la imagen de esa reseña, en _tarjetas/; con --web, todas las que faltan
python3 ingesta/buscadores.py ver              # qué direcciones se anunciarían hoy a los buscadores, sin mandar nada
python3 ingesta/guion.py material 2026-12-24   # lo que se puede contar ese día; «comprobar» revisa el guion y «ver» enseña el episodio entero
python3 prensa/podcast.py --hacer 2026-12-24 es   # graba un episodio en _podcast/, para oírlo antes de subir nada
python3 ingesta/correo.py ver 2026-12-24 es b.html   # el mensaje de ese día, sin enviar nada
python3 ingesta/subir.py "Edición del día"     # comprueba, construye, prueba y sube datos/
python3 construir.py && python3 pruebas/comprobar.py && python3 -m http.server -d _site 8000
```

Solo hace falta Python 3.10 o posterior; no hay que instalar nada. Las portadas piden además `pillow` y `pdftoppm`; el boletín, Google Chrome y, para que lo lea bien un lector de pantalla, lo que dice `prensa/requisitos-boletin.txt`; grabar el podcast, `ffmpeg` y lo que dice `prensa/requisitos-podcast.txt`.

## Para corregir

- **Un texto o una cifra de una reseña**: se edita `datos/ediciones/AAAA-MM-DD.json` y se anota en `datos/correcciones.json`.
- **Algo que se dice en el podcast**: se edita `datos/podcast/AAAA-MM-DD.json` y su traducción en `datos/en/ediciones/`. Al subirlo, ese episodio se graba otra vez y el anterior deja de salir.
- **El título, los autores, la fecha o el enlace de una pieza**: se cambia en `datos/archivo/AAAA/`, y lo que decía y lo que dice se anota en `datos/base/enmiendas.json`.
- **Una pieza que no debió entrar**: su `id` en `datos/base/retiradas.json`, con la fecha y el motivo. No se borra del archivo. Una pieza con reseña no se retira: se corrige.
- **Una pieza mal clasificada**: en su reseña, los campos `ambitos`, `escala`, `detalle`, `emisor`, `estatuto` y `corrige` mandan sobre la clasificación automática.
- **Dar por revisada una edición, una reseña, una serie, una revista o una encuesta**: una fila en la pestaña `Validación_web` de la hoja de trabajo, con «Validado» y la fecha. El ID de una edición es su día; el de una reseña, el final de su dirección, y el de una revista, su ISSN. Al día siguiente su etiqueta pasa a «Validada». Con «Rechazado», una encuesta o un archivo salen del directorio.
- **Sumar una encuesta al directorio**: su ficha en `datos/base/encuestas.json`, solo si se ha visto el cuestionario, la ficha técnica, el informe o el registro del archivo. En `fv` se dice cuál, y sale «Sin revisar». Si la fuente está por abrir, espera en la copia privada.
- **Añadir o quitar una fuente**: `ingesta/fuentes.json`.
- **Actualizar la ficha de una serie**: `datos/base/series.json`. Cuando sale una edición nueva, la web avisa de que la ficha describe la anterior (`"antigua": true` en `https://www.ase.es/datos/series.json`); el aviso desaparece al cambiar `ultima`. No avisa en los registros cuya `periodicidad` dice «Se actualiza de forma continua», porque ahí lo que cambia es el recuento: su `campo` empieza por «Registro continuo» y no lleva la fecha de una lectura. Al corregir una ficha se pone la fecha en `comprobada`, y la ficha vuelve a salir sin revisar.
- **Vigilar una colección nueva**: su ficha en `datos/base/colecciones.json`, con un lector de los que explica `ingesta/colecciones.py`. Si la colección registra sus DOI, basta `{"tipo": "crossref", "issn": "…"}`. Después, `python3 ingesta/colecciones.py --base` fija el punto de partida de las que no lo tienen y `python3 pruebas/libros.py` dice si falta algo.
- **Dar por revisada una colección o un libro comprobado, o quitarlo**: en la hoja de trabajo, «Activa» o «Rechazada» en la columna Estado de `Fuentes_libros`, y «Validado» o «Rechazado» en la columna Validación de `Libros`.
- **Sumar un libro comprobado**: `ingesta/comprobados.py`. El formato está en `EDICION.md`.
- **Leer una revista nueva**: basta con su fila en la pestaña `Fuentes` de la hoja de trabajo, con el nombre y el ISSN. En cuanto la tarea diaria copia la hoja, se lee en Crossref y sale en Revistas sin medida. Para que tenga medida, plazo y ficha: su línea en la lista `revistas` de `ingesta/fuentes.json` y su ficha en `datos/base/revistas.json`, las dos con el mismo ISSN. `python3 pruebas/revistas.py` dice si falta algo. Si Crossref no la tiene o la tiene sin resúmenes, y su web da OAI-PMH, se añade `oai` con esa dirección.
- **Vigilar una serie nueva**: basta con su ficha en `datos/base/series.json`. `python3 pruebas/series.py` dice si falta algo y `python3 ingesta/series.py ID` enseña lo que lee.

## El boletín, el podcast, las portadas y el inglés

**El boletín en PDF** se compone con los mismos ficheros que la web y sin llamar a ningún modelo de lenguaje. GitHub hace los que faltan y rehace los que han cambiado, por su huella. El recuento y la lista final del día en curso no cuentan para esa huella: el PDF dice a qué hora se contaron, y se rehace una vez al día siguiente con todo lo que entró. Viven en la rama `boletines`, aparte del código, y cada publicación los copia a `boletin/ASE_AAAA-MM-DD.pdf` (en inglés, `_en.pdf`). Si el PDF falla, la web se publica igual. Se descarga en la portada, junto a la fecha, en Hemeroteca, en la página de cada día y en el RSS.

**El podcast** cuenta el boletín de cada día con dos voces sintéticas, en español y en inglés. El guion sale solo de la edición, y un programa comprueba que cada cifra y cada nombre están en ella. La voz la pone GitHub, sin claves ni servicios de pago:

- **Voces**: Supertonic 3, un modelo abierto. Su licencia, OpenRAIL-M, obliga a decir que la voz es sintética: lo dicen el episodio, sus notas, la web y los datos del propio MP3. Las dos voces elegidas distinguen «casa» de «caza».
- **Oído**: otro modelo, Whisper, transcribe lo grabado. Donde no coincide con el guion, y sobre todo en las cifras, se repite la toma, y si hace falta se dice más despacio. Si una cifra sigue en duda, la página del día y las notas del episodio avisan de que vale la del texto.
- **Dónde vive**: los audios, en una entrega del repositorio por mes; los tiempos, los capítulos y la transcripción, en la rama `podcast`. Cada publicación copia a la web los audios más recientes, hasta 350 MB, porque GitHub Pages admite un gigabyte en total. Los anteriores se siguen oyendo y descargando desde su entrega, pero salen del canal.
- **Si falla**: la web se publica igual, y ese día se intenta dos veces más. Si falta el guion, el episodio lee los textos de la edición.
- **La sintonía** está hecha con cuentas, en `prensa/sintonia.py`. No hay música ajena.

Se oye en la portada, en la página de cada día y en Hemeroteca, y se sigue en `https://www.ase.es/canales/podcast.xml` y `https://www.ase.es/en/canales/podcast.xml`.

**Las portadas** se enseñan solo con licencia abierta o con permiso. `ingesta/portadas.py` busca la licencia en la ficha, en arXiv, en OpenAlex, en Crossref, en la página de la obra y en el propio PDF. Lo que no la tiene se queda con la portada que compone la web, y se vuelve a mirar a los 45 días. Ninguna imagen se carga desde otra web.

**El inglés** está en `www.ase.es/en/` y se construye a la vez que el español. La web se programa y se escribe solo en español: cada texto pasa por un diccionario. El motor está dos veces, en `web/js/idioma.js` y en `ingesta/idioma.py`; si cambia uno, cambia el otro. Lo que no tiene traducción sale en español. Nadie ha revisado la traducción, y la web lo dice.

### Dar de alta el podcast en los directorios

Quien conoce la dirección del canal ya puede seguirlo en casi cualquier aplicación. Para que aparezca al buscarlo en Apple Podcasts o en Spotify hacen falta las cuentas de la dirección:

1. En `datos/base/podcast.json`, un correo en `contacto`. Spotify manda ahí el código con el que comprueba de quién es el canal. Queda a la vista de cualquiera.
2. En Apple Podcasts Connect y en Spotify for Creators, sumar un programa que ya existe con la dirección del canal en español y otro con la del inglés.
3. Las direcciones que den, en `directorios` del mismo fichero: `{"es": [["Spotify", "https://open.spotify.com/show/…"]], "en": []}`. Salen como botones en Suscripción.

### Activar el envío por correo

El programa está hecho y probado con un servicio simulado, pero apagado. Hace falta lo que solo puede hacer la dirección:

1. Una cuenta en Brevo, con el remitente verificado y los registros DKIM y DMARC que pida en el dominio.
2. Dos listas, español e inglés, y un formulario con doble confirmación para cada una.
3. La clave de la API, como secreto `BREVO_API_KEY` del repositorio. Nunca en un fichero.
4. En `datos/base/correo.json`: las direcciones de los dos formularios en `alta`, los números de las dos listas en `listas`, el correo del `remitente`, quién responde de los datos en `responsable`, un correo de `contacto` y, al final, `"activo": true`.

Con eso, la ventana de Suscripción se abre sola y cada mañana sale el boletín del día. `ingesta/correo.py` no repite un envío, espera a que el PDF esté publicado y no envía después de las 14 h. `pruebas/comprobar.py` no deja publicar si está activado y falta algo, o si hay una clave a la vista. La dirección de cada suscriptor la guarda el servicio de envío, no este repositorio.

## Qué hace la vigilancia de series

Cada serie tiene un lector que mira si ha cambiado la edición, la versión o el recuento, y que solo descarga el fichero entero cuando ve un cambio. El campo `vigila` de la ficha dice qué lector es y qué busca:

| `tipo` | Para qué sirve | Campos |
|---|---|---|
| `documento` | Edición única: comprueba que el PDF sigue en su sitio | `url`, o `enlace` si basta con que la página lo enlace |
| `cetic` | Encuestas de Cetic.br: edición de los microdatos e indicador sobre IA | `encuesta`, `nombre`, `indicador`, `donde`, `ruta` |
| `tabla` | Una tabla de un instituto de estadística, en JSON-stat 2.0 o en la API danesa | `url`; `casilla` y `que` para leer un valor; `frase` |
| `lista` | Un listado en JSON: WordPress, un buscador oficial, un catálogo de tablas | `url`, `en`, `titulo`, `fecha`, `enlace`, `si`, `edicion`; `total` y `que` si lo que importa es cuántos hay |
| `pagina` | Una página cualquiera, con expresiones regulares | `url`, `edicion`, `fecha`, `cuenta`; `codigo` si hay que mirar el HTML |
| `cis` | Una serie de estudios del CIS | `busca`, `si` |

`frase` es el titular y `cambia`, el que se usa cuando se mueve el recuento; `{edicion}`, `{0}`, `{1}` y `{antes}` se sustituyen por lo leído. `ia` es el patrón que prueba que la edición trata de la IA. `pausa`, los días que pasan como mínimo entre dos avisos. Solo tienen función propia en `ingesta/series.py` las fuentes que obligan a abrir una base y contar. Reglas:

- La primera lectura fija el punto de partida. Solo anuncia lo publicado en los treinta días anteriores.
- Una edición nueva entra en el archivo diario si el programa comprueba que trata de la IA: abre el libro de códigos del Barómetro Andaluz, el indicador de Cetic.br o el capítulo del Digital News Report. Si no puede comprobarlo, lo anota como pendiente en Series y no crea la pieza.
- Los registros que cambian a menudo se anuncian como mucho una vez a la semana, o al mes si su ficha lo pide, con todo lo acumulado.
- Data Center Bombs y la tabla de Eurostat sobre centros de datos no tratan de la IA como tema central. Se siguen como contexto y no entran en el archivo diario.
- Si una página cambia de forma, el lector da error. No devuelve un cero ni repite el dato anterior como si fuera nuevo.
- No se descargan ficheros con datos personales. Del registro valenciano solo se usan el recuento y la fecha; del inventario federal de Estados Unidos, la portada.

`https://www.ase.es/datos/series.json` publica el resultado, con la lista `cambios`. La tarea semanal de informes la lee para saber qué instituciones revisar primero.

## Qué hace la vigilancia de revistas

`ingesta/fuentes.json` tiene la lista de revistas que se leen enteras, y se le suman las que la dirección añada en la pestaña `Fuentes` de la hoja. Un artículo de otra revista también puede entrar, pero solo si está en el núcleo de OpenAlex o en DOAJ.

| Vía | Qué cubre | Por qué hace falta |
|---|---|---|
| Crossref, por ISSN | Las de la lista, todas | Es lo más rápido para casi todas |
| La web de la revista, por OAI-PMH | Las que llevan `oai` en la lista | Crossref no las tiene, las tiene tarde o las tiene sin resúmenes |
| La página del artículo en SpringerLink | Los artículos de Springer sin resumen | Springer no da los resúmenes a Crossref, y OpenAlex tarda en tenerlos |

Reglas:

- Un artículo entra si la IA está en su título y en su resumen. Si el título no la nombra, el resumen tiene que hacerlo tres veces.
- De cada revista entran como mucho ocho artículos al día. Las de la lista se leen con diez días de margen, así que lo que no cabe hoy vuelve a competir en los días siguientes.
- No entran editoriales, reseñas de libros, correcciones ni lo que la revista marca como no revisado por pares.
- Algunas revistas anuncian un DOI y tardan en registrarlo. Antes de guardarlo se pregunta a doi.org; si todavía no existe, la pieza enlaza la página del artículo.
- Un artículo cuya ficha cambia más de 45 días después de publicarse es una corrección de algo antiguo y no cuenta como nuevo.
- `ingesta/revistas.py` anota el último artículo de cada revista, trate o no de la IA. Si pasan más días que los de su `plazo`, se le pregunta directamente antes de decir que calla, y se repite una vez por semana.
- `plazo` sale de la pausa más larga que ha hecho cada revista desde 2025.
- El porcentaje de artículos sobre la IA se midió con OpenAlex el día que dice `medido` en `datos/base/revistas.json`. No se rehace solo. No es una nota de calidad ni un motivo para quitar una revista.

`https://www.ase.es/datos/revistas.json` publica el resultado. La tarea semanal de artículos lo lee para saber qué ha entrado de las revistas que no están en Crossref ni en OpenAlex y cuáles callan de verdad.

## Qué hace la vigilancia de libros

Un libro llega por cuatro vías y entra una sola vez: se reconoce por el DOI, por el ISBN o por el título.

| Vía | Qué cubre | Cada cuánto |
|---|---|---|
| Crossref y Open Library | Libros con DOI y novedades de editoriales de la lista | Cada día |
| Colecciones de `datos/base/colecciones.json` | Todo lo que publica cada colección: su página, o su ISSN en Crossref | Cada día |
| DOAB y OAPEN | Altas en los directorios de libros en abierto, por su servicio de recolección (OAI-PMH) | Cada día |
| Biblioteca Nacional de Alemania, swisscovery, SBN de Italia, SciELO Livros y UNEbook | Libros sin DOI o que no están en inglés | Alemania, siete grupos de temas, uno al día. Italia, 35 consultas, cinco al día. Suiza, nueve, tres al día. SciELO Livros, cada tres días. UNEbook, cada siete |

Reglas:

- La primera lectura fija el punto de partida y no anuncia nada.
- Un volumen de una colección vigilada entra si la IA está en su título o aparece al menos dos veces en su presentación. Si la presentación no la nombra, solo se anota. Si no hay presentación, queda como duda.
- Un volumen anunciado espera a su fecha.
- De las bibliotecas nacionales solo entran libros de las editoriales de la lista de `ingesta/fuentes.json`, sin manuales de uso ni autoedición.
- El programa no sabe si un libro ha pasado una revisión. Eso se mira al comprobar cada libro, abriendo sus páginas, y lo decide la dirección.
- No se usa ningún buscador que el sitio cierre a los programas en su `robots.txt`, y se respetan las pausas que piden. Por eso UNEbook se lee por su mapa del sitio.
- No responden a los programas, o no lo permiten: Google Books, la Biblioteca Nacional de España, CLACSO, Dialnet, la Biblioteca Nacional de Francia, SUDOC y K10plus. Los libros en francés y en español llegan por las demás vías, con huecos.

`https://www.ase.es/datos/colecciones.json` publica el resultado, con la lista `cambios`, y `canales/colecciones.xml`, los volúmenes nuevos.

## De la hoja de trabajo a la web

La hoja de trabajo es privada. Cada mañana, la tarea diaria lee sus pestañas, coteja las fichas nuevas y llama a `ingesta/hoja.py`, que copia aquí solo lo que sale en la web. No hace falta ningún secreto. Las fichas tienen dos maneras de salir:

| Etiqueta | Qué hace falta | Dónde queda |
|---|---|---|
| Validada | La dirección la valida | `datos/hoja/validado.json` |
| Sin revisar | Es un artículo o un informe, nadie lo ha decidido y pasa el cotejo con el texto que tiene hoy | `datos/hoja/sin_revisar.json` |

Reglas de lo validado:

- `Registro`, `Informes` y `Contradicciones`: la columna Validación empieza por «Validado» o «Destacado», y el Estado web no empieza por «Descartado» ni por «Duplicado».
- `Libros`: la misma regla. Un libro comprobado pasa a «Validada»; si se rechaza, sale del catálogo público. De su columna Evidencia salen solo las garantías que da la editorial o la colección; dónde constan lo enlaza la ficha.
- `Fuentes_libros`: solo las que dicen «Activa», sin más notas que la fecha. Si dice «Rechazada» o «Baja», la colección deja de vigilarse y sale de la web.
- `Matriz`: el Estado empieza por «Validado», y nunca sale la columna «Cambio propuesto». `Calendario`: el Estado empieza por «Validado» o «Confirmado». En las dos, la nota que haya detrás de esa palabra se queda en la hoja.
- Lo que una ficha marca con `[NO VERIFICABLE…]` o `[SIN FUENTE VERIFICADA]` no se publica: se quita la frase entera o, dentro de un paréntesis, solo ese trozo.
- El Estado web, quién detectó una ficha y de qué semilla viene se quedan en la hoja: en la web, una ficha validada es validada.
- De la relación con otras fichas sale lo que une una obra con otra. Los recados se quedan en la hoja: qué laguna llena, si había ficha antes, en qué pestaña se anotó algo. Lo hace `sin_apuntes()`, en `construir.py`.
- `Fuentes` y `Fuentes_informes`: todas menos las propuestas, y sin las notas de la columna Estado.
- `Validación_web`: lo que se aprueba y no es una fila de las otras, por tipos: Serie, Revista, Edición, Reseña, Encuesta, Archivo y Obra. En los tres últimos, la columna Datos trae la ficha que se publica. Una encuesta o un archivo que ya salía «Sin revisar» pasa a «Validada» con el contenido que se aprobó, y vuelve a «Sin revisar» si se quita la aprobación. Las obras propuestas para la biblioteca no salen sin validar: es el fondo que elige la dirección.
- Una serie, una revista o una reseña validada vuelve a salir «Sin revisar» si se corrige después.
- `Comprobación`, `Cola_series`, `Cola_libros` y `Propuesta_normalización` no salen nunca: son de trabajo interno.
- Las dos pestañas de libros pueden faltar en una lectura: se avisa y se queda lo que había de ellas.
- Si falta otra pestaña, si llegan bastantes menos filas que la vez anterior o si aparece un correo electrónico, no se escribe nada y la web se queda como estaba.

Reglas de lo que sale «Sin revisar», que están en la función `libres()` de `ingesta/hoja.py`:

- Vale la última línea de la ficha en `Comprobación`: tiene que decir «Pasa» y llevar la huella del texto actual. Si alguien cambia la ficha, deja de salir hasta que el cotejo la vuelve a mirar.
- Se quedan en la hoja, a la espera de la dirección, el ensayo y el periodismo, y las fichas que en su texto dicen «valorar si se admite», «conviene una revisión humana» o «pendiente de decisión».
- Las semillas, que son las fichas de la primera cartografía, salen solo si se han vuelto a leer con su documento. El cotejo ve que una cifra está en el texto, no que signifique lo que dice la frase, y en esas fichas ha habido varios casos. La que se corrige del todo deja de ser semilla en la hoja; de las que ya estaban bien, `datos/hoja/semillas_releidas.json` guarda la huella.
- No salen las notas de trabajo: las etiquetas de procedencia, las frases que hablan de la hoja, el Estatus, el Estado web, la relación con otras fichas ni quién la detectó.
- Al validarla pasa a «Validada». Si se rechaza o se descarta, desaparece al día siguiente. En los dos casos basta con la columna Validación.
- Si un día falta la pestaña `Comprobación`, siguen las que salían y no han cambiado.

### Qué comprueba el cotejo y qué no

`ingesta/cotejo.py` mira las fichas de `Registro`, `Informes` y `Libros` que nadie ha decidido y que son nuevas o han cambiado. De cada una comprueba tres cosas: que el documento existe y se titula igual (en Crossref, en DataCite, en los catálogos de libros o en el propio documento), que la fecha coincide y que las cifras del resumen están en el texto. El resultado es «Pasa», «Falta algo» o «Sin comprobar», con los motivos.

- «Pasa» basta para que un artículo o un informe salga «Sin revisar», pero no quiere decir que la ficha sea buena. El programa no sabe si una cifra significa lo que dice la frase, si el resumen es fiel ni si la clasificación acierta.
- Un PDF enlazado en la página solo cuenta si su portada lleva el título de la ficha, con su año: las páginas de una serie enlazan también las ediciones anteriores.
- Muchas webs no se dejan leer por un programa (OCDE, PwC, Banco Interamericano de Desarrollo, CEPAL). Esas fichas quedan como «Sin comprobar» y hay que abrirlas a mano.
- El programa no escribe en la hoja. Deja en un fichero lo que hay que escribir, y lo hace la tarea diaria con el conector. También añade a `Validación_web` las series y revistas nuevas, siempre sin validar.

### Lectura directa (opcional)

Con un secreto, GitHub lee la hoja en cada publicación, sin esperar a la tarea diaria:

1. En la hoja, Extensiones, Apps Script: pegar `apps-script/Codigo.gs`, ejecutar una vez `probarPublicacion` e implementar como aplicación web, con acceso para cualquier usuario.
2. En el repositorio, Settings, Secrets and variables, Actions: crear `ASE_HOJA_URL` con la dirección que termina en `/exec`.

El script publica solo lo validado, y `construir.py` repite el filtro. Sin el secreto vale lo que copió la tarea diaria. Las fichas «Sin revisar» salen siempre de `datos/hoja/sin_revisar.json`.

## Las direcciones

La aplicación es una sola página, y cada sección se abría solo con almohadilla: `www.ase.es/#europa`. Desde la versión 4.5, dieciocho secciones tienen dirección propia en las dos lenguas, `www.ase.es/europa/` y `www.ase.es/en/europa/`, con su título, su descripción, su imagen y un texto que se lee sin JavaScript. Las hace `secciones.py`.

- La plantilla sigue siendo `web/index.html`, con los enlaces de almohadilla. Al construir, los de las secciones con página pasan a ser direcciones de verdad. La copia privada parte de la plantilla y no cambia.
- Dentro de la aplicación, un enlace a una sección, a un día o a una reseña cambia la vista y la dirección sin volver a cargar la página: por eso el podcast sigue sonando. Lo hacen `enlace()`, `rutaDe()` e `ir()`, en `web/js/nucleo.js`.
- Las direcciones con almohadilla siguen valiendo, también con ajustes: `www.ase.es/#reglamento-administracion`. No hay que cambiar las que ya se han compartido.
- Para dar dirección a otra sección basta una línea en `SECCIONES`, su función en `FIJO` si tiene datos que enseñar y su inglés, que pide `python3 ingesta/idioma.py`. `pruebas/propias.py` dice si falta algo.

### Activar el aviso a los buscadores

1. Inventar una clave de 8 a 128 letras, cifras o guiones. No es un secreto: se publica en `www.ase.es/CLAVE.txt`.
2. En `datos/base/buscadores.json`, escribirla en `clave` y poner `activo` en `true`.
3. `python3 ingesta/buscadores.py ver` enseña qué se anunciaría hoy. Lo que nadie ha revisado no se anuncia nunca.

## Dominio

La web está en https://www.ase.es/. El dominio se escribe en Settings, Pages, Custom domain (al publicar con GitHub Actions, el fichero `CNAME` no basta). En el DNS, que está en OVH, hay un registro `www` CNAME `jsprados.github.io.` y cuatro registros A de `ase.es` a `185.199.108.153`, `185.199.109.153`, `185.199.110.153` y `185.199.111.153`. Así `ase.es` y la dirección antigua, https://jsprados.github.io/ase/, llevan a www.ase.es. Si se cambia de dominio, hay que cambiar también la constante `DIR` de `construir.py`, `sitio/robots.txt` y las direcciones de la cabecera de `web/index.html`.

## Créditos

Metadatos: Crossref, OpenAlex, DOAJ, DOAB, OAPEN, arXiv, OSF, SciELO Preprints, SciELO Livros, NBER, CEPR, Banco Mundial, Open Library, Biblioteca Nacional de Alemania, swisscovery, Servicio Bibliotecario Nacional de Italia, Unión de Editoriales Universitarias Españolas, DataCite, Zenodo, CIS, Eurostat, Oficina de Publicaciones de la UE, BOE, las revistas que figuran en Revistas y las instituciones que figuran en Método y en Series. Voces del podcast: Supertonic 3, de Supertone (código MIT, modelo OpenRAIL-M); comprobación de oído: Whisper, de OpenAI, con faster-whisper (MIT). Tipografías Archivo e Ibarra Real Nova, con licencia SIL Open Font License 1.1 (`web/fuentes/OFL-*.txt`). Sin cookies, sin analítica y sin recursos de terceros.

Cita propuesta: Fernández-Prados, J. S. (dir.). (2026). *ASE. Algoritmos, Sociedad y Evidencia: observatorio de inteligencia artificial y sociedad*. Universidad de Almería. https://www.ase.es/
