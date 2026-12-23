# ASE, Algoritmos, Sociedad y Evidencia

Observatorio permanente sobre inteligencia artificial y sociedad (nombre provisional). Dirección: Juan Sebastián Fernández-Prados, Universidad de Almería. Web: https://www.ase.es/

Cada día reúne libros, artículos, preprints, informes, encuestas, datos y normas sobre la IA y la sociedad, escribe titulares y reseñas breves con infografías, y lo guarda todo por fecha y por apartado. La cobertura es la que declara la página de Método: no es exhaustiva ni funciona en tiempo real.

## Cómo se actualiza

| Paso | Quién | Cuándo | Dónde queda |
|---|---|---|---|
| 1. Recoger y cribar | `ingesta/recoger.py`, con reglas públicas y sin IA | Cada día, en la tarea diaria y en GitHub Actions como respaldo | `datos/archivo/AAAA/AAAA-MM-DD.json` |
| 2. Series y registros | `ingesta/series.py`, dentro de la recogida, sin IA | Cada día; solo se anota lo que cambia | `datos/estado/series.json`, y una pieza en el archivo si la edición nueva trata de la IA |
| 3. Tablas oficiales | `ingesta/eurostat.py` y `ingesta/oficial.py` | Cada día; solo cambian cuando Eurostat publica | `datos/base/`, y el dato del día en el archivo |
| 4. Titulares, reseñas e infografías | Un modelo de lenguaje (Claude) que sigue `EDICION.md` | Una vez al día | `datos/ediciones/AAAA-MM-DD.json` |
| 5. Construir, comprobar y publicar | `construir.py` y `pruebas/comprobar.py`, en GitHub Actions | Con cada subida | GitHub Pages |
| 6. Validar | La dirección | Cuando quiera | Campo `revisada` de la edición, y la hoja de trabajo |

Lo que hace el paso 4 sale con la etiqueta «Sin revisar». Si un día falla, la portada muestra las piezas con más puntuación y lo dice.

GitHub retrasa a menudo sus tareas programadas, a veces varias horas. Por eso la publicación puntual depende de la subida de la tarea diaria, y las cuatro pasadas de GitHub son un respaldo. GitHub también suspende los flujos programados tras 60 días sin actividad en el repositorio; se reactivan en la pestaña Actions.

## Qué hay en cada carpeta

| Ruta | Contenido |
|---|---|
| `web/` | La aplicación: HTML, CSS y JavaScript sin dependencias. Los datos se añaden al construir |
| `datos/archivo/` | Un fichero por día con todas las piezas: metadatos y clasificación propuesta, nunca resúmenes ajenos |
| `datos/ediciones/` | Titulares, reseñas e infografías de cada día |
| `datos/base/` | Biblioteca de la dirección, tablas de Eurostat, resultados del CIS y catálogos, entre ellos `series.json`, con la ficha de cada serie vigilada. Solo las dos tablas de Eurostat (`personas.json` y `empresas.json`) se rehacen solas; lo demás se cambia a mano |
| `datos/estado/` | Última lectura de cada fuente y, en `series.json`, la última edición, el recuento y los cambios vistos en cada serie |
| `datos/correcciones.json` | Errores corregidos, con su fecha |
| `ingesta/` | Lectores de fuentes, cribado, edición y subida. La lista de fuentes está en `ingesta/fuentes.json` |
| `construir.py` | Hace `_site/`: compila el archivo, crea una página por día y por reseña, los canales RSS y el mapa del sitio |
| `pruebas/` | `comprobar.py` impide publicar si aparece algo interno, sin fuente o mal formado. `series.py` prueba sin conexión qué cambios generan una pieza |
| `apps-script/` | Servidor opcional que entrega solo las filas validadas de la hoja de trabajo |
| `sitio/` | Ficheros fijos: `CNAME`, `robots.txt`, icono e imagen para compartir |

## Órdenes útiles

```
python3 ingesta/recoger.py                     # recoge lo de hoy
python3 ingesta/edicion.py candidatas          # lista corta con resúmenes para escribir la edición
python3 ingesta/edicion.py comprobar           # revisa la edición escrita
python3 ingesta/series.py                      # lee las series vigiladas y enseña lo que ve, sin guardar nada
python3 ingesta/subir.py "Edición del día"     # comprueba, construye, prueba y sube datos/
python3 construir.py && python3 pruebas/comprobar.py && python3 -m http.server -d _site 8000
```

Solo hace falta Python 3.10 o posterior; no hay que instalar nada.

## Para corregir

- **Un texto o una cifra de una reseña**: se edita `datos/ediciones/AAAA-MM-DD.json` y se anota en `datos/correcciones.json`.
- **Una pieza mal clasificada**: en su reseña, los campos `ambitos`, `escala`, `detalle`, `emisor`, `estatuto` y `corrige` mandan sobre la clasificación automática.
- **Dar por revisada una edición**: se añade `"revisada": "AAAA-MM-DD"` al principio de su fichero, y la etiqueta pasa a «Validada».
- **Añadir o quitar una fuente**: `ingesta/fuentes.json`.
- **Actualizar la ficha de una serie**: `datos/base/series.json`. Cuando sale una edición nueva, la web avisa de que la ficha describe la anterior; el aviso desaparece al cambiar `ultima`.
- **Dar por revisada la ficha de una serie**: se le añade `"revisada": "AAAA-MM-DD"`, y su etiqueta pasa a «Validada».
- **Vigilar una serie nueva**: su ficha en `datos/base/series.json` y un lector en `ingesta/series.py`. `python3 pruebas/series.py` dice si falta algo.

## Qué hace la vigilancia de series

Cada serie tiene un lector que mira si ha cambiado la edición, la versión o el recuento, y que solo descarga el fichero entero cuando ve un cambio. Reglas:

- La primera lectura fija el punto de partida. Solo anuncia lo publicado en los treinta días anteriores.
- Una edición nueva entra en el archivo diario si el programa comprueba que trata de la IA: abre el libro de códigos del Barómetro Andaluz, el indicador de Cetic.br o el capítulo del Digital News Report. Si no puede comprobarlo, lo anota como pendiente en Series y no crea la pieza.
- Los registros que cambian a menudo se anuncian como mucho una vez a la semana, con todo lo acumulado.
- Data Center Bombs y la tabla de Eurostat sobre centros de datos no tratan de la IA como tema central. Se siguen como contexto y no entran en el archivo diario.
- Si una página cambia de forma, el lector da error. No devuelve un cero ni repite el dato anterior como si fuera nuevo.
- No se descargan ficheros con datos personales. Del registro valenciano solo se usan el recuento y la fecha; del inventario federal de Estados Unidos, la portada.

`https://www.ase.es/datos/series.json` publica el resultado, con la lista `cambios`. La tarea semanal de informes la lee para saber qué instituciones revisar primero.

## Fichas validadas de la hoja de trabajo (opcional)

La hoja de trabajo es privada. Para que la web muestre las fichas que valida la dirección hace falta un secreto:

1. En la hoja, Extensiones, Apps Script: pegar `apps-script/Codigo.gs`, ejecutar una vez `probarPublicacion` e implementar como aplicación web, con acceso para cualquier usuario.
2. En el repositorio, Settings, Secrets and variables, Actions: crear `ASE_HOJA_URL` con la dirección que termina en `/exec`.

El script publica solo lo validado, y `construir.py` repite el filtro. Sin el secreto, la web se publica igual y dice que hay cero fichas validadas.

## Dominio

La web está en https://www.ase.es/. El dominio se escribe en Settings, Pages, Custom domain (al publicar con GitHub Actions, el fichero `CNAME` no basta). En el DNS, que está en OVH, hay un registro `www` CNAME `jsprados.github.io.` y cuatro registros A de `ase.es` a `185.199.108.153`, `185.199.109.153`, `185.199.110.153` y `185.199.111.153`. Así `ase.es` y la dirección antigua, https://jsprados.github.io/ase/, llevan a www.ase.es. Si se cambia de dominio, hay que cambiar también la constante `DIR` de `construir.py`, `sitio/robots.txt` y las direcciones de la cabecera de `web/index.html`.

## Créditos

Metadatos: Crossref, OpenAlex, DOAJ, arXiv, OSF, SciELO Preprints, NBER, CEPR, Banco Mundial, Open Library, DataCite, Zenodo, CIS, Eurostat, Oficina de Publicaciones de la UE, BOE y las instituciones que figuran en Método y en Series. Tipografías Archivo e Ibarra Real Nova, con licencia SIL Open Font License 1.1 (`web/fuentes/OFL-*.txt`). Sin cookies, sin analítica y sin recursos de terceros.

Cita propuesta: Fernández-Prados, J. S. (dir.). (2026). *ASE. Algoritmos, Sociedad y Evidencia: observatorio de inteligencia artificial y sociedad*. Universidad de Almería. https://www.ase.es/
