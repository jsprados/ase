#!/usr/bin/env python3
"""Comprobaciones de la web construida en _site/ antes de publicarla. Sale con error si alguna falla."""
import json
import re
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from construir import LIBRE  # noqa: E402

SITE = RAIZ / '_site'
fallos = []
mal = fallos.append
norm = lambda s: ''.join(c for c in unicodedata.normalize('NFD', str(s or '')) if not unicodedata.combining(c)).lower().strip()
leer = lambda r: json.loads((SITE / r).read_text(encoding='utf-8'))

# 1. Modo público y nada interno
html = (SITE / 'index.html').read_text(encoding='utf-8')
if not re.search(r'ASE_PUBLICO = true.*?nucleo\.js', html, re.S):
    mal('La portada no activa el modo público antes de cargar la aplicación')
for f in SITE.rglob('*'):
    if f.name in ('redaccion.js',) or f.suffix in ('.map', '.py'):
        mal(f'Fichero interno en la web: {f.relative_to(SITE)}')
    if f.suffix in ('.html', '.js', '.json', '.xml', '.css'):
        t = f.read_text(encoding='utf-8')
        if re.search(r'(?:docs|drive)\.google\.com/(?:spreadsheets|file|drive|open)|script\.google\.com/macros', t):
            mal(f'Enlace a la zona de trabajo en {f.relative_to(SITE)}')
        if re.search(r'"(?:resumen|abstract)"\s*:\s*"[^"]{40}', t):
            mal(f'Hay un resumen ajeno en {f.relative_to(SITE)}')
        if f.suffix == '.json':
            json.loads(t)
        if f.suffix == '.xml':
            ET.fromstring(t.encode('utf-8'))

# 2. Datos: solo lo publicable
b, enc, hoja = leer('datos/biblioteca.json'), leer('datos/encuestas.json'), leer('datos/hoja.json')
if any(o.get('pub') is False or 'conf' in o for o in b['obras']) or set(b) - {'fecha', 'obras'}:
    mal('La biblioteca trae obras o campos sin publicar')
for e in enc['encuestas'] + enc['archivos']:  # sin revisar sí; con la fuente por abrir o con notas de trabajo, solo si la dirección la aprueba
    if {'pub', 'conf', 'nota', 'alta', 'nueva', 'rel', 'radar'} & set(e) or e.get('ver') == 'P' and not e.get('revisada'):
        mal(f'El directorio de encuestas trae algo que no se publica: {e["id"]}')
INTERNO = re.compile(r'\[(?:NO VERIFICABLE|SIN FUENTE|Recuperada|Payload|VERIFICADO|INFERENCIA|ESPECULACIÓN)|Pendiente de validar|\b(?:Fuentes|Cola)_\w|\bSemilla\b|[\w.+-]+@[\w-]+\.\w{2,}')
libres = 0
for nombre in ('Registro', 'Informes', 'Libros', 'Contradicciones'):
    t = (hoja.get('tabs') or {}).get(nombre) or []
    if t:
        cab = [norm(c) for c in t[0]]
        iv, callan = cab.index('validacion'), [i for i, c in enumerate(cab) if c in ('estado web', 'detectada por', 'estatus')]
        for f in t[1:]:
            v = f[iv] if iv < len(f) else ''
            if v == LIBRE and nombre in ('Registro', 'Informes'):
                libres += 1
                if any(f[i] for i in callan if i < len(f)) or INTERNO.search(' '.join(map(str, f))):
                    mal(f'{nombre}: una ficha sin revisar trae notas de trabajo, {str(f[0])[:60]}')
            elif not norm(v).startswith(('validado', 'destacado')):
                mal(f'{nombre}: fila sin validar en la web')
S0 = json.loads((RAIZ / 'datos' / 'hoja' / 'sin_revisar.json').read_text(encoding='utf-8'))
if libres > len(S0['huellas']) or len(S0['huellas']) != sum(len(v) - 1 for v in S0['tabs'].values()):
    mal(f'Salen {libres} fichas sin revisar y solo {len(S0["huellas"])} han pasado el cotejo')

# 3. Archivo diario
I = leer('datos/diario/indice.json')
if not I['dias']:
    mal('El archivo diario está vacío')
ids = set()
SELLOS = json.loads((RAIZ / 'datos' / 'hoja' / 'validado.json').read_text(encoding='utf-8')).get('ediciones') or {}
for x in I['dias']:
    X = leer(f'datos/diario/dias/{x["d"]}.json')
    sello = (X.get('edicion') or {}).get('revisada')
    if sello and SELLOS.get(x['d']) != sello:
        mal(f'{x["d"]}: la edición sale como validada por la dirección y en la hoja de trabajo no consta')
    if len(X['piezas']) != x['total']:
        mal(f'{x["d"]}: el índice no cuadra con el día')
    for p in X['piezas']:
        if p['id'] in ids:
            mal(f'{x["d"]}: pieza repetida, {p["titulo"][:60]}')
        ids.add(p['id'])
        if not p.get('titulo') or not str(p.get('url', '')).startswith('https://'):
            mal(f'{x["d"]}: pieza sin título o sin enlace seguro, {p.get("id")}')
    if not (SITE / 'dia' / x['d'] / 'index.html').exists():
        mal(f'Falta la página del {x["d"]}')
if sum(I['totales'].values()) != len(ids):
    mal('Los totales no cuadran con las piezas')
RS, CO = leer('datos/diario/resenas.json'), {x['id'] for x in I['correcciones'] if x.get('id')}
for r in RS:
    f = SITE / 'resena' / r['id'] / 'index.html'
    if not f.exists():
        mal(f'Falta la página de la reseña {r["id"]}')
        continue
    h = f.read_text(encoding='utf-8')
    if 'class="Z3988"' not in h:
        mal(f'{r["id"]}: la página de la reseña no lleva los datos de la obra que leen los gestores de referencias')
    if (r['id'] in CO) != ('Corregida el' in h):
        mal(f'{r["id"]}: la página de la reseña no dice bien si se ha corregido')
if CO - {r['id'] for r in RS}:
    mal(f'Correcciones de reseñas que no existen: {sorted(CO - {r["id"] for r in RS})}')
# Las páginas propias bajan de nivel de encabezado sin saltarse ninguno. El título de una infografía lo escribe infografia.js
for f in (f for c in ('dia', 'resena', 'serie', 'coleccion', 'revistas') for f in (SITE / c).rglob('index.html')):
    h = f.read_text(encoding='utf-8')
    n = [int(a) if a else 2 if "titulo:'h2'" in h else 3 for a, _ in re.findall(r'<h([1-6])\b|( data-if=)', h)]
    if n[:1] != [1] or any(b > a + 1 for a, b in zip(n, n[1:])):
        mal(f'{f.parent.relative_to(SITE)}: los encabezados se saltan un nivel, {n[:12]}')

# 4. Series y registros: fichas completas, con su página, sin datos de contacto y con la vigilancia probada
S = leer('datos/series.json')
if len(S['series']) < 10:
    mal('El catálogo de series está incompleto')
if re.search(r'[\w.+-]+@[\w-]+\.\w+', json.dumps(S, ensure_ascii=False)):
    mal('El catálogo de series trae un correo electrónico')
for s in S['series'] + S['contexto']:
    if not (SITE / 'serie' / s['id'] / 'index.html').exists():
        mal(f'Falta la página de la serie {s["id"]}')
    if not str(s['ahora'].get('url') or s['url']).startswith('https://'):
        mal(f'{s["id"]}: enlace no seguro')
for n in ('series', 'libros', 'revistas', 'cotejo', 'hoja', 'copia', 'correo', 'podcast', 'metadatos', 'edicion', 'entrada', 'boletin'):
    prueba = subprocess.run([sys.executable, str(RAIZ / 'pruebas' / f'{n}.py')], capture_output=True, text=True)
    if prueba.returncode:
        mal(f'Pruebas de {n}: ' + (prueba.stdout.strip() or prueba.stderr.strip())[-600:])

# 5. Colecciones y libros comprobados: con su página, sin datos de contacto y sin nada interno de la hoja de trabajo
C = leer('datos/colecciones.json')
if not C['colecciones'] or not C['obras']:
    mal('El catálogo de colecciones está incompleto')
if re.search(r'[\w.+-]+@[\w-]+\.\w+|Pendiente de validar|"lector"', json.dumps(C, ensure_ascii=False)):
    mal('El catálogo de colecciones trae algo que no se publica')
for c in C['colecciones']:
    if not (SITE / 'coleccion' / c['id'] / 'index.html').exists():
        mal(f'Falta la página de la colección {c["id"]}')
    if not c['vols'] and not c['espera']:
        mal(f'{c["id"]}: sin ningún volumen')
    for v in c['vols'] + c['espera']:
        if not v['u'].startswith('https://') or not v.get('t'):
            mal(f'{c["id"]}: volumen sin título o sin enlace seguro')

# 6. Revistas que se leen cada día: con su medida o el motivo de no tenerla, y sin nada interno
V = leer('datos/revistas.json')
if len(V['revistas']) < 30 or not (SITE / 'revistas' / 'index.html').exists():
    mal('La lista de revistas está incompleta')
if re.search(r'[\w.+-]+@[\w-]+\.\w+|Pendiente de validar|openalex\.org/S|"oai"', json.dumps(V, ensure_ascii=False)):
    mal('La lista de revistas trae algo que no se publica')
for r in V['revistas']:
    if not r['url'].startswith('https://') or not (r.get('indice') or r.get('nota')) or not r['vias']:
        mal(f'{r["issn"]}: ficha de revista incompleta')
    if not r['ultimo']:
        print(f'aviso, {r["n"]}: todavía no se ha visto ningún artículo')

# 7. Portadas: solo con su licencia, su fichero y su texto alternativo. Y nada de la configuración del correo que no deba verse
P = leer('datos/portadas.json')
for i, x in P.items():
    if not (SITE / 'portadas' / x['f']).exists() or not re.match(r'CC|Dominio público|Open Government|Con permiso', x['l']) or x['k'] not in ('cubierta', 'pagina'):
        mal(f'{i}: portada sin fichero o sin licencia para enseñarla')
for f in (SITE / 'portadas').glob('*'):
    if f.name not in {x['f'] for x in P.values()}:
        mal(f'{f.name}: imagen sin ficha de licencia')
    if f.stat().st_size > 200_000:
        mal(f'{f.name}: la imagen pesa demasiado')
K = leer('datos/correo.json')
if K['activo'] and not (K['contacto'] and K['responsable'] and any(K['listas'].values()) and any(str(u).startswith('https://') for u in K['alta'].values())):
    mal('El correo está activado sin responsable, contacto, lista o formulario')
if re.search(r'xkeysib|api[-_]?key', json.dumps(K), re.I):
    mal('La configuración del correo lleva una clave')

# 8. Versión inglesa: la misma web, en su carpeta
if (SITE / 'en').exists():
    es_ = {f.relative_to(SITE).as_posix() for f in SITE.rglob('index.html') if f.relative_to(SITE).parts[0] != 'en'}
    en_ = {f.relative_to(SITE / 'en').as_posix() for f in (SITE / 'en').rglob('index.html')}
    if es_ != en_:
        mal(f'La versión inglesa no tiene las mismas páginas: {sorted(es_ ^ en_)[:4]}')
    t = (SITE / 'en' / 'index.html').read_text(encoding='utf-8')
    for h, lengua, url in ((html, 'es', 'https://www.ase.es/'), (t, 'en', 'https://www.ase.es/en/')):  # qué web es, dicho para los buscadores
        x = json.loads((re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S) or [0, '{}'])[1])
        if (x.get('@type'), x.get('inLanguage'), x.get('url')) != ('WebSite', lengua, url):
            mal(f'La portada en «{lengua}» no dice bien qué web es en sus datos estructurados')
    if "ASE_IDIOMA = 'en'" not in t or '<html lang="en"' not in t:
        mal('La portada inglesa no activa el inglés')
    for f in (SITE / 'datos').rglob('*.json'):
        if f.name != 'boletines.json' and not (SITE / 'en' / f.relative_to(SITE)).exists():
            mal(f'Falta en inglés {f.relative_to(SITE)}')
    de = lambda h: {n: [t[0], *([c for i, c in enumerate(f) if norm(t[0][i]).startswith(('validacion', 'estado', 'escala', 'tipo', 'clave'))] for f in t[1:])] for n, t in (h.get('tabs') or {}).items() if t}
    if de(hoja) != de(leer('en/datos/hoja.json')):
        mal('La versión inglesa cambia los nombres de las columnas o los estados de la hoja, y sus fichas no se verían')

# 8 bis. El aviso de que un texto lo ha escrito una IA va con él adonde vaya: buscadores, tarjetas al compartir, canales y datos para máquinas
for en, frases in (('', ('Texto redactado con IA', 'redactadas con IA')), ('en/', ('Text written with AI', 'written and translated by AI'))):
    for f in sorted([*(SITE / en / 'resena').glob('*/index.html'), *(SITE / en / 'dia').glob('*/index.html')]):
        t = f.read_text(encoding='utf-8')
        if '/dia/' in f.as_posix() and '<article' not in t:
            continue  # día sin reseñas
        cab, cuerpo = t.split('<body', 1)
        if len(re.findall(r'(?:name="description"|property="og:description") content="' + frases[0], cab)) != 2 or f'"description": "{frases[0]}' not in cab or 'TrainedAlgorithmicMedia' not in cab or 'name="twitter:card"' not in cab:
            mal(f'{f.relative_to(SITE)}: falta el aviso de texto hecho con IA en la descripción o en los datos de la página')
        if '/dia/' in f.as_posix() and frases[1] not in cuerpo.split('<article', 1)[0]:
            mal(f'{f.relative_to(SITE)}: falta el aviso de texto hecho con IA antes de la primera reseña')
    for c in ('resenas', 'diario'):
        items = re.findall(r'<item>.*?</item>', (SITE / en / 'canales' / f'{c}.xml').read_text(encoding='utf-8'), re.S)
        sin = [x for x in items if f'<description>{frases[0]}' not in x and (c == 'resenas' or 'boletin' in x or 'piezas nuevas' not in x and 'new items' not in x)]
        if sin:
            mal(f'{en}canales/{c}.xml: {len(sin)} de {len(items)} entradas sin el aviso de texto hecho con IA')

# 8 bis 2. La página de un día no se llama como la reseña con la que abre: para un buscador serían la misma
for en in ('', 'en/'):
    de_ = lambda c: [(re.search(r'<title>(.*?)</title>', t)[1], re.search(r'name="description" content="(.*?)"', t)[1]) for t in (f.read_text(encoding='utf-8') for f in (SITE / en / c).glob('*/index.html'))]
    d, r = de_('dia'), de_('resena')
    if igual := {x[0] for x in d} & {x[0] for x in r} | {x[1] for x in d} & {x[1] for x in r}:
        mal(f'{en}dia/: {len(igual)} títulos o descripciones iguales que los de una reseña, {sorted(igual)[0][:80]}')

# 8 ter. Lo que Método dice de quién ha revisado cada cosa no contradice a los datos
fila = re.search(r"\['Revistas: qué parte trata de la IA, y ficha'.*?\]", (SITE / 'js' / 'metodo.js').read_text(encoding='utf-8'))
if not fila or 'pendiente de la dirección' in fila[0] and all(r.get('revisada') for r in V['revistas']):
    mal('Método dice que las revistas están pendientes de la dirección, y todas llevan su sello')

# 8 quater. Ningún mando se para en un año escrito a mano: el 1 de enero dejaría fuera lo nuevo
for f in sorted((SITE / 'js').glob('*.js')):
    for m in re.finditer(r'.{0,30}(?:<|(?<!=)>)=?\s*(?:' + '|'.join(map(str, range(2026, int(I['hoy'][:4]) + 1))) + r')\b.{0,20}', f.read_text(encoding='utf-8')):
        mal(f'js/{f.name}: año fijo como tope, «{m[0].strip()}»')

# 9. Sin recursos de terceros: ni guiones, ni estilos, ni tipografías, ni imágenes. Lo único que sale de la web es el aviso de visita a GoatCounter, sin cookies
for f in SITE.rglob('*.html'):
    t = f.read_text(encoding='utf-8')
    for patron in (r'<link[^>]+rel="stylesheet"[^>]+href="https?://', r'<script[^>]+src="https?://', r'<img[^>]+src="https?://', r'<iframe', r'@import\s+url\(\s*["\']?https?://'):
        if re.search(patron, t):
            mal(f'Recurso de terceros en {f.relative_to(SITE)}')
    base = f.parent
    for h in re.findall(r'(?:href|src)="((?!https?:|data:|#|mailto:)[^"]+)"', t):
        ruta = re.sub(r'[?#].*$', '', h)
        r = SITE / ruta.lstrip('/') if ruta.startswith('/') else (base / ruta).resolve() if ruta else base
        if r.is_dir():
            r = r / 'index.html'
        if not r.exists():
            mal(f'{f.relative_to(SITE)}: enlace roto a {h}')

# 10. Lo que tienen todas las webs del autor: icono, botón de fondo claro y oscuro, contador de visitas y el aviso de qué cuenta
for f in SITE.rglob('index.html'):
    t = re.sub(r'\.js\?v=\d+"', '.js"', f.read_text(encoding='utf-8'))
    for que, x in (('icono', 'rel="apple-touch-icon"'), ('botón de fondo', 'id="tema"'), ('guion del fondo', 'js/tema.js'), ('contador', 'js/contador.js" data-codigo="observatorioase" data-web="www.ase.es"'), ('total de visitas', 'id="visitas" hidden'), ('aviso de privacidad', 'https://www.goatcounter.com/help/privacy')):
        if x not in t:
            mal(f'{f.relative_to(SITE)}: falta el {que}')
if re.findall(r'https?://[^`\s\'"]+', re.sub(r'(?m)^//.*$', '', (SITE / 'js' / 'contador.js').read_text(encoding='utf-8'))) != ['https://${codigo}.goatcounter.com/']:
    mal('js/contador.js habla con otro sitio que no es GoatCounter')

if fallos:
    print('\n'.join('FALLO ' + x for x in dict.fromkeys(fallos)))
    sys.exit(1)
print(f'Comprobaciones superadas: {len(I["dias"])} días, {len(ids)} piezas, {len(S["series"])} series, {len(C["colecciones"])} colecciones, {len(V["revistas"])} revistas, sin contenido interno ni recursos de terceros.')
