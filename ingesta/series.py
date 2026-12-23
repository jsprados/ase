#!/usr/bin/env python3
"""Vigila las series y registros del catálogo, datos/base/series.json.

En cada recogida, un lector por serie mira si ha cambiado la edición, la versión o el recuento, y solo descarga el
fichero completo cuando ve un cambio. Lo leído queda en datos/estado/series.json. Si la edición nueva trata de la
inteligencia artificial, y eso se ha podido comprobar, entra además una pieza en el archivo del día. Los titulares
salen de plantillas y de las cifras leídas: aquí no escribe ningún modelo de lenguaje.

  python3 ingesta/series.py                # lee todas y enseña lo que ve, sin guardar nada
  python3 ingesta/series.py pstw cnj       # solo las que contengan ese texto

Una serie nueva no necesita código: basta con su ficha, que dice en «vigila» qué página se mira y qué se busca en ella.
Los tipos que hay (documento, cetic, tabla, lista, pagina y cis) están más abajo. Solo tienen función propia las fuentes
que obligan a abrir una base y contar.

Un lector recibe lo que se sabía de su serie y devuelve None si nada ha cambiado, o un diccionario con:
  marca     lo que identifica la versión; si no cambia, no hay novedad
  edicion   nombre de la edición tal como se enseña         fecha   cuándo se publicó; vacía si la fuente no lo dice
  n         recuentos, [[valor, qué cuenta], …]              url     dónde se ve
  ia        True si se ha comprobado que trata de la IA, False si no, None si no se ha podido comprobar
  titulo    la frase que anuncia el cambio                   nota    algo más que conviene saber
"""
import csv
import datetime as dt
import html
import io
import json
import re
import sys
import urllib.parse
import zipfile

from comun import MADRID, RAIZ, consulta, fecha_libre, guardar, hoy, leer, limpiar, norm, pedir, pedir_json
from lectores import _canal

CATALOGO = leer(RAIZ / 'datos' / 'base' / 'series.json')
FICHAS = {s['id']: s for s in CATALOGO['series'] + CATALOGO['contexto']}
RUTA = RAIZ / 'datos' / 'estado' / 'series.json'
ESTADO = leer(RUTA, {})
LEIDO = {}      # lo que se ha visto en esta recogida; se guarda al final, cuando las piezas ya están archivadas
PARCIAL = {}    # nombre del lector: qué parte no se ha podido mirar esta vez
PAUSA = 7       # días que se esperan entre dos avisos de un registro que cambia a menudo; una ficha puede pedir más
RECIENTE = 30   # en la primera lectura de una serie, solo se anuncia lo publicado en estos días
IA = re.compile(r'inteligencia artificial|\bIA\b|chat-?gpt|chatbot', re.I)
TRATA = r'(?i:intelig[eê]ncia artificial|artificial intelligence|intelligence artificielle|algor[ií]tmic|algorithm|decis\w+ automatizad)|\b(?:IA|AI)\b'  # de qué trata una edición, si la ficha no dice otra cosa

MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()
MES_EN = dict(zip('January February March April May June July August September October November December'.split(), MESES))


# ---------- utilidades ----------
def texto(url, **k):
    x = pedir(url, **k).decode('utf-8', 'replace')
    return limpiar(re.sub(r'<(script|style)\b.*?</\1>', ' ', x, flags=re.S | re.I)), x


def miles(n):
    return f'{n:,}'.replace(',', '.')


def cifra(v):
    return miles(v) if isinstance(v, int) else str(v).replace('.', ',')


def fecha_texto(iso):
    p = iso.split('-')
    return ' de '.join(([str(int(p[2]))] if len(p) > 2 else []) + ([MESES[int(p[1]) - 1]] if len(p) > 1 else []) + p[:1])


def busca(patron, t, que):
    m = re.search(patron, t, re.S | re.I)
    if not m:
        raise RuntimeError(f'la página ha cambiado: no se encuentra {que}')
    return m


def dia_madrid(x):
    """El día de una fecha con hora. Las que van en hora universal se pasan a la de Madrid: las 23:00 Z ya son del día siguiente."""
    x = str(x or '')
    return dt.datetime.fromisoformat(x.replace('Z', '+00:00')).astimezone(MADRID).date().isoformat() if x.endswith('Z') else x[:10]


def castellano(t):
    """«3 to 28 June 2026» pasa a «3 al 28 de junio de 2026»."""
    t = re.sub(r'(\d{1,2} )?\b(' + '|'.join(MES_EN) + r')\b( 20\d\d)?', lambda m: (m[1] + 'de ' if m[1] else '') + MES_EN[m[2]] + (' de' + m[3] if m[3] else ''), t)
    t = re.sub(r'(?<=20\d\d) ?to ?(?=20\d\d)', ' a ', re.sub(r'(?<=[\da-z]) to (?=\d{1,2} )', ' al ', t))
    return t[:1].upper() + t[1:]


def en(d, ruta):
    """Lo que hay en una respuesta JSON, con la ruta escrita con puntos: «title.rendered», «0.fecha»."""
    for k in str(ruta).split('.') if ruta else []:
        d = d[int(k)] if isinstance(d, list) else (d or {}).get(k)
    return d


def antes(e, i=0):
    """El recuento que se anunció la última vez, para poder decir «pasa de … a …»."""
    n = ((e.get('cambios') or [{}])[-1]).get('n') or []
    return n[i][0] if len(n) > i else None


def hojas(b):
    """Las hojas de un libro XLSX: {nombre: [{columna: texto}, …]}. Sin dependencias."""
    z, ss = zipfile.ZipFile(io.BytesIO(b)), []
    junta = lambda x: html.unescape(''.join(re.findall(r'<t\b[^>]*>(.*?)</t>', x, re.S)))
    if 'xl/sharedStrings.xml' in z.namelist():
        ss = [junta(x) for x in re.findall(r'<si\b[^>]*>(.*?)</si>', z.read('xl/sharedStrings.xml').decode('utf-8', 'replace'), re.S)]
    nombres = [html.unescape(x) for x in re.findall(r'<sheet\b[^>]*name="([^"]+)"', z.read('xl/workbook.xml').decode('utf-8', 'replace'))]
    ficheros = sorted((x for x in z.namelist() if re.match(r'xl/worksheets/sheet\d+\.xml$', x)), key=lambda x: int(re.findall(r'\d+', x)[0]))
    out = {}
    for i, f in enumerate(ficheros):
        filas = []
        for r in re.findall(r'<row\b[^>]*>(.*?)</row>', z.read(f).decode('utf-8', 'replace'), re.S):
            fila = {}
            for m in re.finditer(r'<c\b([^>]*?)(?:/>|>(.*?)</c>)', r, re.S):
                col, v, c = re.search(r'r="([A-Z]+)\d+"', m[1]), re.search(r'<v>(.*?)</v>', m[2] or '', re.S), m[2] or ''
                if col:
                    fila[col[1]] = ss[int(v[1])] if v and 't="s"' in m[1] else html.unescape(v[1]) if v else junta(c)
            filas.append(fila)
        out[nombres[i] if i < len(nombres) else f] = filas
    return out


def zenodo(q):
    return pedir_json(consulta('https://zenodo.org/api/records', q=q, sort='mostrecent', size=12), espera=60)['hits']['hits']


# ---------- encuestas con lector propio ----------
def dnr(e):
    """La edición más reciente de Zenodo. La IA se da por comprobada cuando la web del informe ya es la de ese año y la nombra."""
    l = [(m[1], 'ejecutivo' not in norm(r['metadata']['title']), r) for r in zenodo('title:"Digital News Report España"') if (m := re.search(r'España (20\d\d)', r['metadata']['title']))]
    if not l:
        raise RuntimeError('Zenodo no devuelve ninguna edición')
    a, _, r = max(l, key=lambda x: x[:2])
    if e.get('marca') == str(r['id']) and e.get('ia') is not None:
        return None
    t, _ = texto(FICHAS['dnr-espana']['url'])
    return {'marca': str(r['id']), 'edicion': a, 'fecha': r['metadata']['publication_date'], 'url': f'https://zenodo.org/records/{r["id"]}', 'ia': True if f'019.{a}' in t and 'inteligencia artificial' in t.lower() else None,
            'titulo': f'Sale el Digital News Report España {a}, con un capítulo sobre inteligencia artificial'}


def apm(e):
    """La nota de prensa anuncia la edición; la página de publicaciones dice hasta qué año se descarga gratis."""
    F = FICHAS['apm-profesion']
    libres = re.findall(r'Informe Anual de la Profesión Periodística (20\d\d)', texto(F['url'])[0])
    if not libres:
        raise RuntimeError('la página ya no lista las ediciones')
    x = {'edicion': e.get('edicion') or F['ultima']['edicion'], 'fecha': e.get('fecha') or F['ultima']['fecha'], 'url': e.get('url') or F['url'], 'ia': e.get('ia'), 'abierto': False}
    libre, tit = max(libres), f'La APM presenta el Informe Anual de la Profesión Periodística {x["edicion"]}, con datos sobre IA'
    for p in _canal({'n': '', 'url': 'https://www.apmadrid.es/feed/', 's': '', 'e': '', 'ed': '', 'm': '', 'si': r'informe.anual.*profesi[oó]n.period[ií]stica', 'no': ''}, hoy() - dt.timedelta(40), hoy()):
        a = re.search(r'20\d\d', p['titulo'])
        if a and a[0] >= x['edicion'] and (a[0] != e.get('edicion') or e.get('ia') is None):
            x.update(edicion=a[0], fecha=p['fecha'], url=p['url'], ia='inteligencia artificial' in texto(p['url'])[0].lower())
            tit = f'La APM presenta el Informe Anual de la Profesión Periodística {a[0]}, con datos sobre IA'
    if e and x['edicion'] == e.get('edicion') and libre == x['edicion']:
        x.update(url=F['url'], abierto=True)
        tit = f'La APM abre en PDF el Informe Anual de la Profesión Periodística {libre}'
    return {**x, 'marca': f'{x["edicion"]}, en abierto hasta {libre}', 'titulo': tit, 'nota': f'Se descargan gratis las ediciones hasta la de {libre}.'}


def centra(e):
    """Cada barómetro trae su libro de códigos: se abre y se cuentan las preguntas que nombran la IA."""
    l = [r for r in zenodo('title:"Barómetro Andaluz"') if r['metadata']['title'].startswith('Barómetro Andaluz')]
    if not l:
        raise RuntimeError('Zenodo no devuelve ningún barómetro')
    marca, sin = str(l[0]['id']), []
    if e.get('marca') == marca:
        return None
    for r in l:
        if str(r['id']) == e.get('marca'):
            break
        ola = re.sub(r'^Barómetro Andaluz (?:de )?', '', r['metadata']['title'])
        f = next((f for f in r.get('files') or [] if 'registro' in norm(f['key']) and f['key'].endswith('.xlsx')), None)
        if not f:
            raise RuntimeError(f'el barómetro de {ola.lower()} no trae libro de códigos')
        filas = next(iter(hojas(pedir(f['links']['self'], espera=60)).values()))
        n = len({re.sub(r'_\d+$', '', next(iter(x.values()))) for x in filas if IA.search(' '.join(x.values())) and next(iter(x.values()), '')})
        nota = f'{" y ".join(sin)} no pregunta{"n" if len(sin) > 1 else ""} por la IA.' if sin else ''
        if n:
            return {'marca': marca, 'edicion': ola, 'fecha': r['metadata']['publication_date'], 'url': 'https://doi.org/' + r['doi'], 'n': [[n, 'preguntas que nombran la IA']], 'ia': True, 'nota': nota[:1].upper() + nota[1:],
                    'titulo': f'El Barómetro Andaluz de {ola.lower()} dedica {n} preguntas a la inteligencia artificial'}
        sin.append(f'el barómetro de {ola.lower()}, publicado el {fecha_texto(r["metadata"]["publication_date"])},')
    if not e:
        raise RuntimeError('ningún barómetro reciente pregunta por la IA')
    nota = f'{" y ".join(sin)} no pregunta{"n" if len(sin) > 1 else ""} por la IA.'
    return {**{k: e.get(k) for k in ('edicion', 'fecha', 'url', 'n', 'ia')}, 'marca': marca, 'calla': True, 'nota': nota[:1].upper() + nota[1:], 'titulo': (nota[:1].upper() + nota[1:]).rstrip('.').replace(',', '')}


# ---------- estadística oficial, solo como contexto ----------
def eurostat_centros(e):
    """Solo contexto: no nombra la IA, así que nunca genera una pieza."""
    d = pedir_json(consulta('https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_env_ict_nrg', format='JSON', lang='EN', geo='ES'))
    a = {i: k for k, i in d['dimension']['time']['category']['index'].items()}
    v = {a[int(i)]: x for i, x in d['value'].items() if x}
    if not v:
        raise RuntimeError('Eurostat no trae ningún dato de España')
    u = max(v)
    return {'marca': f'{u}: {v[u]}', 'edicion': u, 'fecha': d['updated'][:10], 'url': FICHAS['eurostat-centros']['url'], 'n': [[v[u], f'GWh en España en {u}']], 'ia': False, 'titulo': f'Eurostat da {str(v[u]).replace(".", ",")} GWh de consumo de los centros de datos de España en {u}'}


# ---------- registros e inventarios ----------
def pstw(e):
    """El catálogo europeo enlaza el fichero de cada mes. Solo se descarga si cambia la dirección."""
    d = pedir_json('https://data.europa.eu/api/hub/search/datasets/e8e7bddd-8510-4936-9fa6-7e1b399cbd92', espera=60)['result']
    url = next((u for x in d['distributions'] for u in ([x['access_url']] if isinstance(x.get('access_url'), str) else x.get('access_url') or []) if u.lower().split('?')[0].endswith('.csv')), '')
    if not url:
        raise RuntimeError('el catálogo europeo ya no enlaza el CSV')
    if e.get('marca') == url:
        return None
    F = [f for f in csv.DictReader(io.StringIO(pedir(url, espera=120).decode('utf-8-sig', 'replace'))) if (f.get('PSTW ID') or '').strip()]
    ia = [f for f in F if (f.get('Primary Technology') or '').strip() == 'Artificial Intelligence']
    es = [f for f in ia if (f.get('Geographical coverage (country)') or '').strip() == 'Spain']
    if len(ia) < 500:
        raise RuntimeError(f'el fichero ha cambiado de forma: solo se reconocen {len(ia)} casos de IA')
    m = re.search(r'/(20\d\d-\d\d)/', url)
    a, ed = antes(e), fecha_texto(m[1]) if m else 'versión sin fecha'
    return {'marca': url, 'edicion': ed[:1].upper() + ed[1:], 'fecha': m[1] if m else '', 'url': FICHAS['pstw']['url'], 'n': [[len(ia), 'casos de IA'], [len(es), 'casos de IA en España'], [len(F), 'casos en total']], 'ia': True,
            'titulo': f'El inventario europeo de tecnología en la Administración {f"pasa de {miles(a)} a {miles(len(ia))}" if a and a != len(ia) else f"reúne {miles(len(ia))}"} casos de IA, {miles(len(es))} en España'}


def cataluna(e):
    b = 'https://analisi.transparenciacatalunya.cat/resource/2auv-ctwd.json'
    G = [(norm(x.get('tipus_sistema')), norm(x.get('nivell_de_risc')), int(x['n'])) for x in pedir_json(consulta(b, **{'$select': 'tipus_sistema,nivell_de_risc,count(*) as n', '$group': 'tipus_sistema,nivell_de_risc'}))]
    es_ia = lambda x: bool(re.search(r"\bd.ia\b", x))
    total, ia, alto = sum(n for *_, n in G), sum(n for s, _, n in G if es_ia(s)), sum(n for s, r, n in G if es_ia(s) and r == 'risc alt')
    if not ia or not any(r == 'risc alt' for _, r, _ in G):
        raise RuntimeError('el registro ha cambiado de forma: no se reconocen los sistemas de IA o su riesgo')
    f = dt.datetime.fromtimestamp(pedir_json('https://analisi.transparenciacatalunya.cat/api/views/2auv-ctwd.json')['rowsUpdatedAt'], dt.timezone.utc).date().isoformat()
    a, at = antes(e), (antes(e) or 0) + (antes(e, 1) or 0)
    tit = f'pasa de {a} a {ia} sistemas de IA' if a and a != ia else f'pasa de {at} a {total} sistemas, {ia} de ellos de IA' if a and at != total else f'recoge {ia} sistemas de IA, {alto} de ellos de riesgo alto'
    return {'marca': f'{ia} de IA, {total - ia} sin IA, {alto} de riesgo alto', 'edicion': fecha_texto(f), 'fecha': f, 'url': FICHAS['registro-cataluna']['url'], 'n': [[ia, 'sistemas de IA'], [total - ia, 'algoritmos sin IA'], [alto, 'sistemas de IA de riesgo alto']], 'ia': True, 'pausa': True,
            'titulo': 'El registro catalán de algoritmos ' + tit}


def valencia(e):
    """Del fichero solo se usan el recuento y la fecha de alta. Los datos de contacto no se guardan."""
    u = 'https://gvaoberta.gva.es/es/confia/cerca?p_p_id=registroalgoritmos_WAR_registroalgoritmosportlet&p_p_lifecycle=2&p_p_state=normal&p_p_mode=view&p_p_cacheability=cacheLevelPage&_registroalgoritmos_WAR_registroalgoritmosportlet_accion=csv&_registroalgoritmos_WAR_registroalgoritmosportlet_params=%7B%7D'
    F = list(csv.DictReader(io.StringIO(pedir(u, espera=90).decode('utf-8-sig', 'replace')), delimiter=';'))
    if not F or 'el algoritmo utiliza inteligencia artificial' not in F[0] or 'fecha de alta' not in F[0]:
        raise RuntimeError('el registro ha cambiado de forma')
    ia, f = sum(norm(x['el algoritmo utiliza inteligencia artificial']).startswith('s') for x in F), max((x['fecha de alta'] or '')[:10] for x in F)
    a, at = antes(e), (antes(e) or 0) + (antes(e, 1) or 0)
    tit = f'pasa de {a} a {ia} sistemas con IA, de {len(F)} publicados' if a and a != ia else f'pasa de {at} a {len(F)} sistemas, {ia} de ellos con IA' if a and at != len(F) else f'recoge {len(F)} sistemas, {ia} de ellos con IA'
    return {'marca': f'{ia} con IA, {len(F) - ia} sin IA', 'edicion': fecha_texto(f), 'fecha': f, 'url': FICHAS['registro-valencia']['datos'], 'n': [[ia, 'sistemas con IA'], [len(F) - ia, 'sistemas sin IA']], 'ia': True, 'pausa': True, 'titulo': 'El registro valenciano de algoritmos ' + tit}


def _uniandes(sid, e):
    """Las bases de la Universidad de los Andes: la página dice la versión y enlaza el libro. Solo se descarga si cambian."""
    u = FICHAS[sid]['url']
    t, x = texto(u, espera=60)
    v = busca(r'Versi[oó]n\s*V?\.?\s*(\d+(?:\.\d+)+)', t, 'el número de versión')[1]
    fich = html.unescape(busca(r'href="([^"]+\.xlsx)"', x, 'el enlace a la base')[1])
    marca = f'V{v}, {fich.split("/")[-1]}'
    if e.get('marca') == marca:
        return None
    H = hojas(pedir(urllib.parse.quote(fich, safe=':/%'), espera=120))
    limpia = lambda z: re.sub(r'[^\d.]|^\.+|\.+$', '', re.sub(r'^\s*V\.?\s*', '', z or '', flags=re.I))
    # la fecha de la versión está en la hoja de control, en la columna B o en la D según la base, como número de serie de Excel
    fecha = next((str(dt.date(1899, 12, 30) + dt.timedelta(int(float(f[c])))) for n, l in H.items() if 'versiones' in norm(n) for f in l for c in 'BD' if limpia(f.get('A')) == v and re.fullmatch(r'\d{5}(?:\.\d+)?', f.get(c) or '')), '')
    return H, {'marca': marca, 'edicion': 'V' + v, 'fecha': fecha, 'url': u, 'ia': True}


def uniandes(e):
    r = _uniandes('uniandes-latam', e)
    if not r:
        return None
    H, x = r
    F = [f for f in next(iter(H.values()))[1:] if re.fullmatch(r'\d+(?:\.0)?', (f.get('A') or '').strip()) and (f.get('B') or '').strip()]
    if len(F) < 500 or not norm(next(iter(H.values()))[0].get('F')).startswith('ubicacion'):
        raise RuntimeError(f'la base ha cambiado de forma: se reconocen {len(F)} sistemas')
    paises, jud = {norm(f['B']) for f in F if not norm(f['B']).startswith('paises')}, sum(norm(f.get('F')) == 'judicial' for f in F)
    return {**x, 'n': [[len(F), 'sistemas de IA'], [len(paises), 'países y territorios'], [jud, 'sistemas del poder judicial']],
            'titulo': f'La base de sistemas de IA públicos de América Latina llega a la versión {x["edicion"][1:]}, con {miles(len(F))} sistemas'}


def uniandes_normas(e):
    """Normas y proyectos de norma sobre IA. Lo que importa es cuántas están aprobadas, no cuántas se han presentado."""
    r = _uniandes('uniandes-regulacion', e)
    if not r:
        return None
    H, x = r
    F = next((l for n, l in H.items() if norm(n).startswith('inst')), [{}])
    col = lambda t: next((c for c, z in F[0].items() if norm(z).startswith(t)), '')
    p, s = col('pais'), col('estado')
    F = [f for f in F[1:] if re.fullmatch(r'\d+(?:\.0)?', (f.get('A') or '').strip()) and (f.get(p) or '').strip()]
    apr = sum(norm(f.get(s)) == 'aprobado' for f in F)
    if len(F) < 300 or not apr:
        raise RuntimeError(f'la base ha cambiado de forma: se reconocen {len(F)} instrumentos y {apr} aprobados')
    return {**x, 'n': [[len(F), 'normas y proyectos sobre IA'], [apr, 'aprobados'], [len({norm(f[p]) for f in F}), 'países y territorios']],
            'titulo': f'La base de regulación de la IA en América Latina llega a la versión {x["edicion"][1:]}: {miles(len(F))} normas y proyectos, {miles(apr)} aprobados'}


def cnj(e):
    t, x = texto(FICHAS['cnj-judicial']['url'], espera=60)
    a = max(re.findall(r'Painel de Projetos de IA no Poder Judici[aá]rio\W{1,3}(20\d\d)', t), default='')
    pdf = sorted({html.unescape(u) for u in re.findall(r'href="([^"]+\.pdf)"', x) if re.search(r'relatorio-ia|inteligencia-artificial', u, re.I)})
    if not a:
        raise RuntimeError('la página ya no lista los paneles por año')
    marca = f'{a}, {len(pdf)} informes'
    if e.get('marca') == marca:
        return None
    F, igual = FICHAS['cnj-judicial'], (e.get('edicion') or FICHAS['cnj-judicial']['ultima']['edicion']) == a
    return {'marca': marca, 'edicion': a, 'fecha': (e.get('fecha') or F['ultima']['fecha']) if igual else '', 'url': F['url'], 'ia': True, 'calla': igual,
            'titulo': f'Cambian los informes de la página del Consejo Nacional de Justicia de Brasil, sin panel de otro año' if igual else f'Brasil publica el panel de {a} con los proyectos de IA de sus tribunales'}


def omb(e):
    """La lista de repositorios dice si hay inventario de otro año. Si no se puede ver, se anota y se releen las cifras del último."""
    lista, F = '', FICHAS['omb-federal']
    for u, k in (('https://api.github.com/orgs/ombegov/repos?per_page=100&sort=created', {'cabeceras': {'Accept': 'application/json'}}), ('https://github.com/orgs/ombegov/repositories', {})):
        try:
            lista = pedir(u, intentos=2, **k).decode('utf-8', 'replace')
            break
        except RuntimeError:
            continue
    repos = {m[1]: m[0] for m in re.finditer(r'\b(20\d\d)-Federal[\w-]*Inventory\b', lista)}
    if not repos:
        PARCIAL[nombre_lector('omb-federal')] = 'no se ha podido ver si hay un inventario de otro año'
    a = max(repos, default=e.get('edicion') or F['ultima']['edicion'])
    repo = repos.get(a) or (e.get('url') or F['url']).rstrip('/').split('/')[-1]
    t = limpiar(pedir(f'https://raw.githubusercontent.com/ombegov/{repo}/main/README.md', espera=60).decode('utf-8', 'replace'))
    ent = lambda p: int(m[1].replace(',', '')) if (m := re.search(p, t, re.I)) else None
    n, alto, f = ent(r'([\d,]{3,})\s+(?:\w+-)?(?:individually[- ]reported\s+)?(?:AI|SI|artificial intelligence|super intelligence)\W[\w\s()]{0,30}use cases'), ent(r'([\d,]{2,})\s+high-impact'), re.search(r'as of (\w+ \d{1,2}, 20\d\d)', t, re.I)
    if not n:
        raise RuntimeError(f'la portada del inventario de {a} no da el total de casos')
    fecha = dt.datetime.strptime(f[1], '%B %d, %Y').date().isoformat() if f else ''
    b, nuevo = antes(e), a != (e.get('edicion') or a)
    return {'marca': f'{a}: {n} casos', 'edicion': a, 'fecha': fecha, 'url': f'https://github.com/ombegov/{repo}', 'n': [[n, 'casos de uso']] + ([[alto, 'casos de alto impacto']] if alto else []), 'ia': True,
            'titulo': f'Estados Unidos publica el inventario federal de IA de {a}, con {miles(n)} casos de uso' if nuevo or not b else f'El inventario federal de IA de Estados Unidos pasa de {miles(b)} a {miles(n)} casos de uso'}


# ---------- estimaciones ----------
def centros_datos(e):
    """Su presentación habla de centros de datos, no de IA: se sigue como dato del orden 8 y no entra en el archivo diario."""
    b = 'https://datacenterbombs.org/data/v1/'
    m = pedir_json(b + 'manifest.json')
    if e.get('marca') == m['generated_at']:
        return None
    g, f = pedir_json(b + m['aggregates']), m['generated_at'][:10]
    s, w = g['countries']['Spain'], g['world']
    act, pro, gwh = s['operating_count'], s['dc_count'] - s['operating_count'], round(s['metrics']['energy_mwh']['value'] / 1000)
    return {'marca': m['generated_at'], 'edicion': fecha_texto(f), 'fecha': f, 'url': FICHAS['data-center-bombs']['url'], 'ia': False,
            'n': [[act, 'centros en funcionamiento en España'], [gwh, 'GWh al año, calculados, en España'], [pro, 'centros proyectados en España'], [w['operating_count'], 'en funcionamiento en Europa'], [w['dc_count'] - w['operating_count'], 'proyectados en Europa']],
            'titulo': f'El mapa Data Center Bombs {"se actualiza y" if e else ""} cuenta {act} centros de datos en funcionamiento en España y {pro} proyectados'.replace('  ', ' ')}


# ---------- lectores que describe la propia ficha ----------
# La ficha dice en «vigila» el tipo de lector y sus datos. En «frase», que es el titular, {edicion} es la edición leída, {0} y {1} son los
# recuentos y {antes} es el que se anunció la última vez; «cambia» es la frase que se usa cuando el primer recuento se mueve.
def frase(v, e, x):
    a, n = antes(e), [k for k, _ in x.get('n') or []]
    return (v['cambia'] if v.get('cambia') and a is not None and n and a != n[0] else v.get('frase') or '').format(*map(cifra, n), edicion=x['edicion'], antes=cifra(a) if a is not None else '')


def documento(F, v, e):
    """Edición única: comprueba que el documento sigue en su sitio, sin descargarlo entero. Con «enlace», que la página lo enlaza."""
    if v.get('enlace'):
        if v['enlace'] not in texto(F['url'])[1]:
            raise RuntimeError('la página ya no enlaza el documento')
    elif not pedir(v.get('url') or F['url'], cabeceras={'Range': 'bytes=0-1023', 'Accept-Encoding': 'identity'}, espera=60).startswith(b'%PDF'):
        raise RuntimeError('el documento ya no está en su dirección')
    return {'marca': 'en línea', 'edicion': F['ultima']['edicion'], 'fecha': F['ultima']['fecha'], 'url': F['url'], 'ia': True, 'titulo': ''}


def cetic(F, v, e):
    """La página de microdatos dice qué edición hay. La IA se comprueba en la tabla del indicador de esa edición."""
    t, _ = texto(f'https://cetic.br/pt/pesquisa/{v["encuesta"]}/microdados/')
    m = busca(re.escape(v['nombre']) + r' - (20\d\d)\b.*?data de publica[cç][aã]o:? *(\d{4}-\d\d-\d\d)', t, 'la edición de los microdatos')
    marca = f'{m[1]}, {m[2]}'
    if e.get('marca') == marca and e.get('ia') is not None:
        return None
    url, ia = f'https://cetic.br/pt/tics/{v.get("ruta") or v["encuesta"]}/{m[1]}/{v["indicador"]}/', None
    try:
        ia = True if re.search(r'intelig[eê]ncia artificial', texto(url, intentos=2)[0], re.I) else None
    except RuntimeError:
        pass  # el indicador puede haber cambiado de código: la edición se anota y queda sin comprobar
    return {'marca': marca, 'edicion': m[1], 'fecha': m[2], 'url': url if ia else F['url'], 'ia': ia, 'calla': bool(e) and e.get('edicion') == m[1] and e.get('ia') is not None,
            'titulo': f'Cetic.br publica los microdatos de {v["nombre"]} {m[1]}, con el uso de IA en {v["donde"]} de Brasil'}


def tabla(F, v, e):
    """Una tabla de un instituto de estadística: qué periodos trae y cuándo se actualizó. Lee JSON-stat 2.0 y la API danesa.
    «casilla» es la dirección que devuelve un solo valor, con {periodo} en el sitio del año, y «que» dice qué cuenta."""
    d = pedir_json(v['url'], espera=60)
    if 'variables' in d:
        nombre, l = d['text'], [x['id'] for x in next(x for x in d['variables'] if x.get('time'))['values']]
    else:
        nombre, l = d['label'], list(d['dimension'][d['role']['time'][0]]['category']['index'])
    u = max(l)
    if e.get('marca') == u:
        return None
    x = {'marca': u, 'edicion': u, 'fecha': d['updated'][:10], 'url': F['url'], 'ia': True if re.search(v.get('ia') or TRATA, nombre) else None}
    if v.get('casilla'):
        c = pedir_json(v['casilla'].replace('{periodo}', u), espera=60)
        c = (c.get('result') or c.get('dataset') or c)['value']
        c = [k for k in (c.values() if isinstance(c, dict) else c) if k is not None]
        if len(c) != 1:
            raise RuntimeError(f'la casilla de {u} devuelve {len(c)} valores')
        x['n'] = [[c[0], v['que']]]
    return {**x, 'titulo': frase(v, e, x)}


def lista(F, v, e):
    """Un listado en JSON (WordPress, buscadores oficiales, catálogos de tablas): vale lo más reciente que cumpla «si».
    Si «si» captura un grupo, el grupo es el documento. «en», «titulo», «fecha», «enlace» y «total» son rutas dentro de la respuesta."""
    d, l = pedir_json(v['url'], espera=90), []
    for x in en(d, v.get('en')) or []:
        t = limpiar(en(x, v['titulo']))
        todo = t + ' ' + (str(en(x, v['cuerpo']) or '') if v.get('cuerpo') else '')
        if m := re.search(v.get('si') or '.', todo, re.I | re.S):
            b, k = v.get('base') or '{}', str(en(x, v['enlace']))
            l.append((dia_madrid(en(x, v['fecha'])), t, m[1] if m.groups() else b.format(k) if '{}' in b else b + k, todo))
    if not l:
        raise RuntimeError('el listado no trae nada que encaje con esta serie')
    f, t, u, todo = max(l, key=lambda x: x[0])
    x = {'marca': u.rstrip('/').split('/')[-1] + ', ' + f, 'edicion': castellano((re.search(v['edicion'], t + ' ' + u, re.I) or [None, f[:4]])[1]) if v.get('edicion') else fecha_texto(f), 'fecha': f, 'url': html.unescape(u), 'ia': True if re.search(v.get('ia') or TRATA, todo) else None}
    if v.get('total'):
        x.update(n=[[int(en(d, v['total'])), v['que']]], marca=str(en(d, v['total'])), url=F['url'])
    return {**x, 'pausa': v.get('pausa') or 0, 'titulo': frase(v, e, x)}


def pagina(F, v, e):
    """Una página cualquiera. De «edicion» y «fecha» vale el primer hallazgo; de cada recuento [patrón, qué cuenta, dirección], el mayor."""
    hechas = {}

    def lee(u):
        if u not in hechas:
            hechas[u] = texto(u, espera=90)
        return hechas[u][1 if v.get('codigo') else 0]
    t = lee(v['url'])
    x = {'edicion': castellano(busca(v['edicion'], t, 'la edición')[1].strip()) if v.get('edicion') else fecha_texto(str(hoy())), 'fecha': '', 'url': F['url'], 'ia': True if re.search(v.get('ia') or TRATA, t) else None}
    if v.get('fecha'):
        x['fecha'] = fecha_libre(busca(v['fecha'], t, 'la fecha')[1]) or ''
    x['n'] = [[max(int(re.sub(r'\D', '', k)) for k in re.findall(c[0], lee(c[2] if len(c) > 2 else v['url']), re.I | re.S) or busca(c[0], '', c[1])), c[1]] for c in v.get('cuenta') or []]
    x['marca'] = ', '.join(str(k) for k, _ in x['n']) if x['n'] and not v.get('edicion') else x['edicion']
    return {**x, 'pausa': v.get('pausa') or 0, 'titulo': frase(v, e, x)}


def cis(F, v, e):
    """El último estudio de una serie del CIS, por su título, y si alguna de sus preguntas nombra la IA. No genera pieza: ese
    estudio ya entra en el archivo por el lector general del CIS."""
    api, cab = 'https://www.cis.es/o/opendata/v1.0', {'Content-Type': 'application/json', 'Accept': 'application/json', 'Accept-Language': 'es-ES'}
    pide = lambda r, b: json.loads(pedir(f'{api}/{r}/search', cabeceras=cab, datos=json.dumps({**b, 'page': 1, 'pageSize': 30}).encode(), espera=60).decode())
    l = [x for x in pide('surveys', {'search': v['busca'], 'sort': 'datePublished:desc'}).get('surveys', []) if re.search(v['si'], x.get('title') or '', re.I)]
    if not l:
        raise RuntimeError('el catálogo del CIS no devuelve ningún estudio de esta serie')
    x = max(l, key=lambda x: x.get('datePublished') or '')
    cod = str(x['code'])
    if e.get('marca') == cod and e.get('ia') is not None:
        return None
    n = len(pide('questions', {'search': '"inteligencia artificial"', 'filter': f"startswith(code,'{cod}/')"}).get('questions', []))
    y = {'marca': cod, 'edicion': f'Estudio {cod}', 'fecha': (x.get('datePublished') or '')[:10], 'url': x.get('surveyURL') or F['url'], 'ia': bool(n)}
    return {**y, 'calla': True, 'titulo': frase(v, e, y) if n else f'El CIS publica otra encuesta de esta serie, el {cod}, que no pregunta por la IA'}


TIPOS = {'documento': documento, 'cetic': cetic, 'tabla': tabla, 'lista': lista, 'pagina': pagina, 'cis': cis}


# ---------- registro de lectores ----------
PROPIAS = {'dnr-espana': dnr, 'apm-profesion': apm, 'barometro-andaluz': centra, 'pstw': pstw, 'registro-cataluna': cataluna, 'registro-valencia': valencia, 'uniandes-latam': uniandes, 'uniandes-regulacion': uniandes_normas,
           'cnj-judicial': cnj, 'omb-federal': omb, 'data-center-bombs': centros_datos, 'eurostat-centros': eurostat_centros}
LECTURAS = {s: PROPIAS.get(s) or (lambda e, F=F: TIPOS[F['vigila']['tipo']](F, F['vigila'], e)) for s, F in FICHAS.items()}


def nombre_lector(sid):
    return FICHAS[sid]['nombre'] + ' (serie)'


def antigua(s, edicion):
    """La fuente va por otra edición y la ficha describe la de antes. En un registro continuo no cuenta: cambia a diario, y lo
    que cambia es el recuento, que se lee solo."""
    return bool(edicion) and edicion != s['ultima']['edicion'] and not s['periodicidad'].startswith('Se actualiza de forma continua')


def anotar(sid, x, dia):
    """Compara lo leído con lo último que se contó, prepara el estado nuevo y devuelve la pieza, si la hay."""
    e, F = ESTADO.get(sid) or {}, FICHAS[sid]
    if not x:
        return None
    cambios = list(e.get('cambios') or [])
    ult = cambios[-1] if cambios else None
    nuevo = {k: x[k] for k in ('marca', 'edicion', 'fecha', 'url', 'n', 'ia', 'nota') if x.get(k) not in (None, '', [])}
    LEIDO[sid] = {**nuevo, 'cambios': cambios}
    if ult and x['marca'] == ult['marca'] and x.get('ia') == ult.get('ia'):
        return None
    if ult and x.get('pausa') and (dia - dt.date.fromisoformat(ult['d'])).days < (PAUSA if x['pausa'] is True else x['pausa']):
        return None  # el recuento ya queda guardado; se cuenta cuando pase la pausa, con todo lo acumulado
    f = str(x.get('fecha') or '')
    reciente = bool(ult) or (len(f) == 10 and (dia - dt.date.fromisoformat(f)).days <= RECIENTE)
    sale = reciente and x.get('ia') is True and not x.get('calla')
    cuenta = '' if not reciente else x['titulo'] if x.get('ia') is not None else f'{F["nombre"]}: hay edición nueva, {x["edicion"]}. Falta comprobar si trata de la IA'
    cambios.append({'d': str(dia), **{k: v for k, v in nuevo.items() if k in ('marca', 'edicion', 'fecha', 'url', 'n', 'ia')}, **({'texto': cuenta} if cuenta else {})})
    if not sale:
        return None
    clave = re.sub(r'[^a-z0-9]+', '-', norm(f'{x["edicion"]} {x["marca"].split("/")[-1]}')).strip('-')
    return {'titulo': x['titulo'], 'autores': [], 'fuente': F['firma'], 'fecha': f, 'creado': str(dia), 'idioma': 'es', 'resumen': 'inteligencia artificial', 'fija': True, 'serie': sid, 'url': x['url'], 'claveurl': f'serie:{sid}:{clave}',
            'apartado': F['apartado'], 'escala': F['escala'], 'detalle': F.get('detalle', ''), 'emisor': F['emisor'], 'ambitos': F['ambitos'], 'estatuto': F['estatuto'], 'abierto': x.get('abierto', True)}


def lector(sid):
    def f(d1, d2):
        p = anotar(sid, LECTURAS[sid](ESTADO.get(sid) or {}), hoy())
        return [p] if p else []
    return f


LECTORES = [(nombre_lector(s), lector(s)) for s in LECTURAS]


def guardar_estado():
    """Se llama cuando las piezas ya están archivadas. Si la recogida se corta antes, la próxima vuelve a ver el cambio."""
    nuevo = {s: LEIDO.get(s) or ESTADO.get(s) for s in FICHAS if LEIDO.get(s) or ESTADO.get(s)}
    if nuevo != leer(RUTA, {}):
        guardar(RUTA, nuevo)


def para_redactar(p):
    """Lo que necesita quien escribe la reseña de una pieza que viene de una serie."""
    s, c = FICHAS.get(p.get('serie')) or {}, ((leer(RUTA, {}).get(p.get('serie')) or {}).get('cambios') or [])
    rec = lambda x: ', '.join(f'{miles(v) if isinstance(v, int) else v} {t}' for v, t in x.get('n') or []) or 'sin recuento'
    if not s:
        return ''
    t = [f'SERIE DEL CATÁLOGO: {s["nombre"]}. Qué mide: {s["mide"]} Qué límites tiene: {s["limites"]}', f'Muestra: {s.get("muestra")}. Selección: {s.get("seleccion")}. Denominador: {s.get("denominador")}. Rupturas: {s.get("rupturas")}. Paga: {s.get("financiacion")}.']
    if c:
        t.append(f'Recuento leído hoy: {rec(c[-1])}.' + (f' El anterior, del {c[-2]["d"]}: {rec(c[-2])}.' if len(c) > 1 else ' No hay lectura anterior.'))
    if c and antigua(s, c[-1].get('edicion')):
        t.append(f'ATENCIÓN: esta ficha describe la edición {s["ultima"]["edicion"]}. Abre la nueva antes de dar una muestra, una fecha o un porcentaje.')
    return ' '.join(t)


if __name__ == '__main__':
    for s in LECTURAS:
        if len(sys.argv) > 1 and not any(q.lower() in s for q in sys.argv[1:]):
            continue
        try:
            x = LECTURAS[s]({})
            p = anotar(s, x, hoy())
            print(f'\n{s}\n  ' + '\n  '.join(f'{k}: {json.dumps(v, ensure_ascii=False)}' for k, v in x.items()) + f'\n  PIEZA: {p["titulo"] + " [" + p["claveurl"] + "]" if p else "no"}')
        except RuntimeError as x:
            print(f'\n{s}\n  ERROR: {x}')
    print('\nParcial:', PARCIAL or 'nada', '\nNo se ha guardado nada.')
