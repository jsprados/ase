# ASE, Algoritmos, Sociedad y Evidencia

Observatorio permanente sobre inteligencia artificial y sociedad (nombre provisional). Dirección: Juan Sebastián Fernández-Prados, Universidad de Almería. Web: https://www.ase.es/

Cada día reúne libros, artículos, preprints, informes, encuestas, datos y normas sobre la IA y la sociedad, escribe titulares y reseñas breves con infografías, y lo guarda todo por fecha y por apartado. La cobertura es la que declara la página de Método: no es exhaustiva ni funciona en tiempo real.

## Cómo se actualiza

| Paso | Quién | Cuándo | Dónde queda |
|---|---|---|---|
| 1. Recoger y cribar | `ingesta/recoger.py`, con reglas públicas y sin IA | Cada día, en la tarea diaria y en GitHub Actions como respaldo | `datos/archivo/AAAA/AAAA-MM-DD.json` |
| 2. Tablas oficiales | `ingesta/eurostat.py` y `ingesta/oficial.py` | Cada día; solo cambian cuando Eurostat publica | `datos/base/`, y el dato del día en el archivo |
| 3. Titulares, reseñas e infografías | Un modelo de lenguaje (Claude) que sigue `EDICION.md` | Una vez al día | `datos/ediciones/AAAA-MM-DD.json` |
| 4. Construir, comprobar y publicar | `construir.py` y `pruebas/comprobar.py`, en GitHub Actions | Con cada subida | GitHub Pages |
| 5. Validar | La dirección | Cuando quiera | Campo `revisada` de la edición, y la hoja de trabajo |

Lo que hace el paso 3 sale con la etiqueta «Sin revisar». Si un día falla, la portada muestra las piezas con más puntuación y lo dice.

GitHub retrasa a menudo sus tareas programadas, a veces varias horas. Por eso la publicación puntual depende de la subida de la tarea diaria, y las cuatro pasadas de GitHub son un respaldo. GitHub también suspende los flujos programados tras 60 días sin actividad en el repositorio; se reactivan en la pestaña Actions.

## Qué hay en cada carpeta

| Ruta | Contenido |
|---|---|
| `web/` | La aplicación: HTML, CSS y JavaScript sin dependencias. Los datos se añaden al construir |
| `datos/archivo/` | Un fichero por día con todas las piezas: metadatos y clasificación propuesta, nunca resúmenes ajenos |
| `datos/ediciones/` | Titulares, reseñas e infografías de cada día |
| `datos/base/` | Biblioteca de la dirección, tablas de Eurostat, resultados del CIS y catálogos. Solo las dos de Eurostat (`personas.json` y `empresas.json`) se rehacen solas; las demás se cambian a mano |
| `datos/estado/` | Última lectura de cada fuente |
| `datos/correcciones.json` | Errores corregidos, con su fecha |
| `ingesta/` | Lectores de fuentes, cribado, edición y subida. La lista de fuentes está en `ingesta/fuentes.json` |
| `construir.py` | Hace `_site/`: compila el archivo, crea una página por día y por reseña, los canales RSS y el mapa del sitio |
| `pruebas/comprobar.py` | Impide publicar si aparece algo interno, sin fuente o mal formado |
| `apps-script/` | Servidor opcional que entrega solo las filas validadas de la hoja de trabajo |
| `sitio/` | Ficheros fijos: `CNAME`, `robots.txt`, icono e imagen para compartir |

## Órdenes útiles

```
python3 ingesta/recoger.py                     # recoge lo de hoy
python3 ingesta/edicion.py candidatas          # lista corta con resúmenes para escribir la edición
python3 ingesta/edicion.py comprobar           # revisa la edición escrita
python3 ingesta/subir.py "Edición del día"     # comprueba, construye, prueba y sube datos/
python3 construir.py && python3 pruebas/comprobar.py && python3 -m http.server -d _site 8000
```

Solo hace falta Python 3.10 o posterior; no hay que instalar nada.

## Para corregir

- **Un texto o una cifra de una reseña**: se edita `datos/ediciones/AAAA-MM-DD.json` y se anota en `datos/correcciones.json`.
- **Una pieza mal clasificada**: en su reseña, los campos `ambitos`, `escala`, `detalle`, `emisor`, `estatuto` y `corrige` mandan sobre la clasificación automática.
- **Dar por revisada una edición**: se añade `"revisada": "AAAA-MM-DD"` al principio de su fichero, y la etiqueta pasa a «Validada».
- **Añadir o quitar una fuente**: `ingesta/fuentes.json`.

## Fichas validadas de la hoja de trabajo (opcional)

La hoja de trabajo es privada. Para que la web muestre las fichas que valida la dirección hace falta un secreto:

1. En la hoja, Extensiones, Apps Script: pegar `apps-script/Codigo.gs`, ejecutar una vez `probarPublicacion` e implementar como aplicación web, con acceso para cualquier usuario.
2. En el repositorio, Settings, Secrets and variables, Actions: crear `ASE_HOJA_URL` con la dirección que termina en `/exec`.

El script publica solo lo validado, y `construir.py` repite el filtro. Sin el secreto, la web se publica igual y dice que hay cero fichas validadas.

## Dominio

La web está en https://www.ase.es/. El dominio se escribe en Settings, Pages, Custom domain (al publicar con GitHub Actions, el fichero `CNAME` no basta). En el DNS, que está en OVH, hay un registro `www` CNAME `jsprados.github.io.` y cuatro registros A de `ase.es` a `185.199.108.153`, `185.199.109.153`, `185.199.110.153` y `185.199.111.153`. Así `ase.es` y la dirección antigua, https://jsprados.github.io/ase/, llevan a www.ase.es. Si se cambia de dominio, hay que cambiar también la constante `DIR` de `construir.py`, `sitio/robots.txt` y las direcciones de la cabecera de `web/index.html`.

## Créditos

Metadatos: Crossref, OpenAlex, DOAJ, arXiv, OSF, SciELO Preprints, NBER, CEPR, Banco Mundial, Open Library, DataCite, CIS, Eurostat, Oficina de Publicaciones de la UE, BOE y las instituciones que figuran en Método. Tipografías Archivo e Ibarra Real Nova, con licencia SIL Open Font License 1.1 (`web/fuentes/OFL-*.txt`). Sin cookies, sin analítica y sin recursos de terceros.

Cita propuesta: Fernández-Prados, J. S. (dir.). (2026). *ASE. Algoritmos, Sociedad y Evidencia: observatorio de inteligencia artificial y sociedad*. Universidad de Almería. https://www.ase.es/
