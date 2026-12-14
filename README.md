# ASE · Algoritmos, Sociedad y Evidencia

Observatorio de la investigación sobre inteligencia artificial y sociedad. Dirección: Juan Sebastián Fernández-Prados (Universidad de Almería). Web prevista: https://www.ase.es

Este repositorio contiene **solo la versión pública**: fichas validadas por la dirección, biblioteca identificada, mesa de novedades, indicadores de Eurostat, directorio de archivos de encuestas y radar de OpenAlex. La vista de redacción, la bandeja de validación y las propuestas sin validar viven en el prototipo privado de Claude y no se suben aquí.

## Cómo funciona

```
Hoja de trabajo (Google Sheets)
   └─ apps-script/Codigo.gs  →  URL /exec con SOLO lo validado
                                   │  (secreto ASE_HOJA_URL)
GitHub Actions, cada día 05:23 UTC ┘
   └─ construir.py  →  vuelve a filtrar (segunda barrera) e inserta los datos en la plantilla
   └─ pruebas/comprobar.py  →  bloquea la publicación si aparece algo interno o sin validar
   └─ GitHub Pages  →  www.ase.es
```

Si la lectura de la hoja falla, el flujo se detiene y la web sigue mostrando la última versión buena.

## Estructura

| Ruta | Contenido |
|---|---|
| `plantilla/plantilla.html` | Página pública (HTML, CSS y JS en un solo fichero) con el marcador de datos |
| `datos/base.json` | Biblioteca publicable, mesa de novedades, indicadores, encuestas validadas y órdenes |
| `apps-script/Codigo.gs` | Servidor de datos: publica solo filas validadas de la hoja |
| `construir.py` | Construye `_site/` (sin dependencias externas) |
| `pruebas/comprobar.py` | Comprobaciones previas a publicar |
| `sitio/` | Ficheros estáticos: tipografías Archivo e Ibarra Real Nova (OFL, alojadas aquí), `CNAME`, `robots.txt` |
| `herramientas/sanear.py` | Genera la plantilla y `base.json` a partir de una nueva versión del prototipo privado |
| `.github/workflows/actualizar.yml` | Construcción diaria y despliegue en Pages |

## Puesta en marcha

1. **Pages**: Settings > Pages > Build and deployment > Source: **GitHub Actions**.
2. **Apps Script**: en la hoja de trabajo, Extensiones > Apps Script. Pega `apps-script/Codigo.gs` como `Código.gs` y guarda. Ejecuta una vez `probarPublicacion` (pedirá permisos) y mira el registro. Después: Implementar > Nueva implementación > Aplicación web; Ejecutar como: tú; Quién tiene acceso: cualquier usuario. Copia la URL que termina en `/exec`.
3. **Secreto**: Settings > Secrets and variables > Actions > New repository secret. Nombre `ASE_HOJA_URL`, valor la URL `/exec`.
4. **Primera publicación**: Actions > «Construir y publicar ASE» > Run workflow. La web queda en https://jsprados.github.io/ase/ hasta que se active el dominio.
5. **Dominio** (Settings > Pages > Custom domain: `www.ase.es`). Antes, conviene verificar el dominio en la cuenta (Settings de la cuenta > Pages > Add a domain). En la zona DNS de OVH:
   - `www` CNAME `jsprados.github.io.`
   - `ase.es` registros A: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - Cuando GitHub dé el DNS por bueno, marca **Enforce HTTPS**.

Si la hoja está en Google Workspace con la compartición externa restringida, puede no aparecer «cualquier usuario» en el paso 2; habría que pedir la excepción o mover el script a otra cuenta.

## Qué se actualiza y qué no

| Parte | Actualización |
|---|---|
| Fichas, contradicciones, matriz, agenda y fuentes | Diaria, desde la hoja, solo lo validado |
| Biblioteca, mesa de novedades, indicadores, encuestas y radar | Instantánea del 13/12/2026 en `datos/base.json` y en la plantilla. Se renuevan regenerando con `herramientas/sanear.py` a partir del prototipo privado |

La mesa de novedades tiene programadas las semanas 2026-W50 a 2027-W05; después repite la última hasta que se renueve `base.json`. La ingesta automática de Eurostat, OpenAlex y la carpeta de bibliografía está pendiente de incorporar al flujo.

GitHub suspende los flujos programados de un repositorio público tras 60 días sin actividad; basta con volver a activarlo en Actions.

## Reglas de publicación

- Registro e Informes: Validación empieza por «Validado» o «Destacado», y Estado web no empieza por «Descartado» ni «Duplicado».
- Contradicciones: Validación como arriba. Matriz: Estado = «Validado», sin la columna «Cambio propuesto». Calendario: «Validado» o «Confirmado». Fuentes: todas salvo «Propuesta…»; de Fuentes_informes nunca sale la columna H.
- Sin cookies, sin analítica, sin tipografías ni imágenes de terceros.

## Probar en local

```
python3 construir.py && python3 pruebas/comprobar.py
python3 -m http.server -d _site 8000
```

## Cita propuesta

Fernández-Prados, J. S. (dir.). (2026). *ASE. Algoritmos, Sociedad y Evidencia: observatorio de inteligencia artificial y sociedad*. Universidad de Almería. https://www.ase.es

Tipografías bajo SIL Open Font License 1.1 (`sitio/fuentes/OFL-*.txt`). Los metadatos bibliográficos proceden de Crossref, OpenAlex y Open Library; los indicadores, de Eurostat.
