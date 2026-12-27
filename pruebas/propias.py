#!/usr/bin/env python3
"""Las secciones con dirección propia, tal como las ve quien llega sin JavaScript: un buscador, un asistente o un lector de texto.

  python3 construir.py && python3 pruebas/propias.py

No necesita navegador ni conexión. Lo que hace la aplicación con esas direcciones se mira en pruebas/navegador.py.
"""
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import construir as C  # noqa: E402
import secciones as S  # noqa: E402

SITIO, fallos = RAIZ / '_site', []
leer = lambda r: (SITIO / r).read_text(encoding='utf-8')


def mira(que, bien):
    if not bien:
        fallos.append(que)


def uno(patron, t):
    l = re.findall(patron, t, re.S)
    return html.unescape(l[0]) if len(l) == 1 else f'({len(l)} veces)'


def texto(h):
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))).strip()


js = '\n'.join(f.read_text(encoding='utf-8') for f in (RAIZ / 'web' / 'js').glob('*.js'))
rutas_app = re.findall(r"id: '([\w-]+)', q:", js) + re.findall(r"'([\w-]+)'", re.search(r'const RUTAS = INSTR.*?concat\((.*?)\);', js)[1])
vistos = {}
for l, dir_ in (('', C.DIR), ('en/', C.DIR + 'en/')):
    if l and not (SITIO / 'en').exists():
        continue
    for s, r, titulo, desc, h1, _ in S.SECCIONES:
        q = f'{l}{r}/'
        if not (SITIO / q / 'index.html').exists():
            fallos.append(f'{q}: no tiene página')
            continue
        t = leer(q + 'index.html')
        T, D, u = uno(r'<title>(.*?)</title>', t), uno(r'<meta name="description" content="([^"]*)"', t), dir_ + r + '/'
        mira(f'{q}: el título o la descripción no son los suyos, «{T}»', l or (T, D) == (S.con_titulo(titulo), desc))
        mira(f'{q}: el título o la descripción siguen en español, «{T}»', not l or T != S.con_titulo(titulo) and D != desc)
        mira(f'{q}: el título tiene {len(T)} letras y la descripción {len(D)}', len(T) <= 70 and 70 <= len(D) <= 175)
        mira(f'{q}: comparte título o descripción con {vistos.get(T) or vistos.get(D)}', T not in vistos and D not in vistos)
        vistos[T] = vistos[D] = q
        mira(f'{q}: la dirección que declara no es la suya', uno(r'rel="canonical" href="([^"]*)"', t) == u == uno(r'property="og:url" content="([^"]*)"', t) and [uno(rf'hreflang="{k}" href="([^"]*)"', t) for k in ('es', 'en')] == [C.DIR + r + '/', f'{C.DIR}en/{r}/'])
        mira(f'{q}: al compartirla no sale su título', uno(r'property="og:title" content="([^"]*)"', t) + (' ASE' if T.endswith(('? ASE', '! ASE')) else '. ASE') == T and uno(r'property="og:description" content="([^"]*)"', t) == D)
        mira(f'{q}: faltan los ajustes de la página propia', '<base href="../">' in t and 'max-image-preview:large' in t and 'id="v-inicio" hidden' in t and "documentElement.className = 'js'" in t)
        fijo = re.search(r'<div class="fijo" id="fijo">(.*?)\n  <section class="vista" id="v-inicio"', t, re.S)
        cuerpo = texto(fijo[1]) if fijo else ''
        mira(f'{q}: sin JavaScript solo se leen {len(cuerpo.split())} palabras', len(cuerpo.split()) >= 80)
        mira(f'{q}: el encabezado no es el de la sección', l or fijo and texto(re.search(r'<h1>(.*?)</h1>', fijo[1])[1]) == h1 and f"'{h1}'" in js)
        n = [int(x) for x in re.findall(r'<h([1-6])', fijo[1])] if fijo else []
        mira(f'{q}: los encabezados se saltan un nivel', n[:1] == [1] and n.count(1) == 1 and all(b <= a + 1 for a, b in zip(n, n[1:])))
        mira(f'{q}: «sin dato» o un hueco en lo que se lee', not re.search(r'\bNone\b|\bnan\b|: \.|<span></span>|<b></b>', fijo[1] if fijo else 'None'))
        try:
            ld = json.loads(uno(r'<script type="application/ld\+json">(.*?)</script>', t))
            mira(f'{q}: la ficha para buscadores no es la suya', ld['url'] == u and ld['description'] == D and ld['inLanguage'] == (l[:2] or 'es') and (s not in S.DATOS or ld['mainEntity']['@type'] == 'Dataset' and 50 <= len(ld['mainEntity']['description']) <= 5000 and (SITIO / ld['mainEntity']['distribution']['contentUrl'][len(C.DIR):]).exists()))
        except (ValueError, KeyError) as x:
            fallos.append(f'{q}: la ficha para buscadores no se entiende, {x!r}')
        mira(f'{q}: en los menús no consta como la página abierta', re.search(rf'<a href="{r}/" aria-current="page">', t) or s in S.INSTRUMENTOS or s == 'facil')
    p = leer(l + 'index.html')
    mira(f'{l}portada: la aplicación no conoce la dirección de cada sección', json.loads(uno(r'window\.ASE_PAGINAS = (\{.*?\});', p)) == S.RUTA)
    mira(f'{l}portada: hay menús que apuntan todavía a la almohadilla de una sección con página', not [x for x in re.findall(r'href="#([\w-]+)"', p) if x in S.RUTA or x == 'inicio'])
    I = json.loads(leer(l + 'datos/diario/indice.json'))
    ed = json.loads(leer(f'{l}datos/diario/dias/{I["portada"]}.json'))['edicion']
    fijo = p.split('id="hoy"', 1)[1].split('id="cielo"', 1)[0]
    mira(f'{l}portada: sin JavaScript no se leen los titulares del día', not ed or all(f'<a href="resena/{x["id"]}/">{html.escape(x["titular"], quote=False)}</a>' in fijo.replace('&quot;', '"').replace('&#x27;', "'") for x in ed['piezas']))
    mira(f'{l}portada: los titulares van sin su aviso', not ed or ('redactadas con IA' if not l else 'written and translated by AI') in fijo)
    lista = p.split('id="inst-lista"', 1)[1].split('</ol>', 1)[0]
    mira(f'{l}portada: sin JavaScript no están los siete instrumentos', re.findall(r'<a href="([\w-]+)/">', lista) == [x[1] for x in S.SECCIONES[:7]])
for s in S.RUTA:
    mira(f'la aplicación no tiene la sección «{s}»', s.split('-')[0] in rutas_app or s in rutas_app)

# El mapa del sitio: todas las páginas, una vez, y ninguna que no exista
m = re.findall(r'<loc>(.*?)</loc>', leer('sitemap.xml'))
hay = {C.DIR + f.parent.relative_to(SITIO).as_posix() + '/' if f.parent != SITIO else C.DIR for f in SITIO.rglob('index.html') if 'noindex' not in f.read_text(encoding='utf-8')[:3000]}
mira(f'el mapa del sitio no cuadra con las páginas: {sorted(set(m) ^ hay)[:4]}', len(m) == len(set(m)) and set(m) == hay)

# La agenda del Reglamento, en las dos lenguas
R = json.loads((RAIZ / 'datos' / 'base' / 'reglamento.json').read_text(encoding='utf-8'))
for l in ('', 'en/'):
    f = SITIO / l / 'canales' / 'reglamento.ics'
    if not f.exists():
        if (SITIO / l).exists():
            fallos.append(f'{l}canales/reglamento.ics: no está')
        continue
    b = f.read_bytes()
    mira(f'{l}agenda: hay líneas de más de 75 octetos o sin su final', all(len(x) <= 75 for x in b.split(b'\r\n')) and b.endswith(b'END:VCALENDAR\r\n') and b.count(b'\n') == b.count(b'\r\n'))
    t = b.decode().replace('\r\n ', '')  # una línea partida sigue en la siguiente, que empieza por un espacio
    mira(f'{l}agenda: no están las fechas del Reglamento', re.findall(r'DTSTART;VALUE=DATE:(\d+)', t) == [h['f'].replace('-', '') for h in R['hitos']] and len(set(re.findall(r'UID:(.*)', t))) == len(R['hitos']))
    mira(f'{l}agenda: un aviso de un día no acaba al día siguiente', all(dt.datetime.strptime(z, '%Y%m%d') - dt.datetime.strptime(a, '%Y%m%d') == dt.timedelta(1) for a, z in re.findall(r'DTSTART;VALUE=DATE:(\d+)\r\nDTEND;VALUE=DATE:(\d+)', t)))
    mira(f'{l}agenda: los textos no son los del Reglamento', l or all(h['t'].replace(',', r'\,').replace(';', r'\;') in t for h in R['hitos']))
    mira(f'{l}agenda: sigue en español', not l or 'Plazos del Reglamento' not in t and not any(h['t'].replace(',', r'\,') in t for h in R['hitos']))

if fallos:
    sys.exit('Fallan:\n- ' + '\n- '.join(fallos))
print(f'Páginas propias: {len(vistos) // 2}, con su título, su texto y sus enlaces; el mapa del sitio y la agenda cuadran.')
