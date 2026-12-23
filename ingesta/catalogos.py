#!/usr/bin/env python3
"""Catálogos donde aparecen los libros que Crossref no ve: los que no están en inglés y los que no tienen DOI.

  python3 ingesta/catalogos.py                 # consulta todos y enseña lo que ve, sin guardar nada
  python3 ingesta/catalogos.py dnb unebook     # solo los que contengan ese texto
  python3 ingesta/catalogos.py --base          # fija el punto de partida: anota lo que ya hay sin anunciarlo

Cada catálogo se consulta a su ritmo (CATALOGOS) y las listas largas de consultas se reparten entre varios días. La
primera vez que se hace una consulta solo se anota lo que hay; desde entonces, lo que no estaba es nuevo. Lo visto queda
en datos/estado/catalogos.json. Lo que no se puede decidir solo (libros sin fecha) se deja en «dudas» para la
comprobación de libros. Aquí no se usa ningún buscador que el propio sitio cierre a los programas en su robots.txt.
"""
import datetime as dt
import html
import re
import sys
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET

import clasificar as K
from comun import RAIZ, consulta, doi_limpio, fecha_partes, guardar, hoy, isbn13, leer, limpiar, norm, pedir, pedir_json, titular
from lectores import AUTOED, EDIT, FUENTES, LIBRO

RUTA = RAIZ / 'datos' / 'estado' / 'catalogos.json'
ESTADO = leer(RUTA, {})
LEIDO, PARCIAL, DUDAS = {}, {}, []
BASE = False                                          # con --base, lo que hay se anota y no se devuelve
FUERA = re.compile(FUENTES['sin_consejo'], re.I)      # autoedición, manuales de uso y libros de texto
MANUAL = re.compile(r'\b(?:praxis)?leitfaden\b|\bpraxisbuch\b|\banleitung\b|\blifehacks?\b|\bin \w+ schritten\b|\b\d+ schritte\b|\bf[uü]r (?:einsteiger|dummies|anf[aä]nger)|\bguida pratica\b|\bper principianti\b|\bguide pratique\b|pour les nuls|\bmanual pr[aá]ctico\b|\bpaso a paso\b|\bpara (?:torpes|dummies|principiantes)|\bprompting\b|\bprompts\b|\besercizi\b|\bübungsbuch\b', re.I)


# ---------- utilidades ----------
def memoria(nombre):
    e = ESTADO.get(nombre) or {}
    return {'consultas': dict(e.get('consultas') or {}), 'vistos': dict(e.get('vistos') or {})}


def desde_anio():
    """Un libro se busca durante los cinco meses siguientes a su año de publicación."""
    return (hoy() - dt.timedelta(150)).year


def turno(m, consultas, n):
    """Las n consultas que llevan más tiempo sin hacerse."""
    return sorted(consultas, key=lambda q: (m['consultas'].get(q, ''), consultas.index(q)))[:len(consultas) if BASE else n]


def titulo_limpio(*partes):
    """Une título y subtítulo como los da un catálogo: sin marcas de alfabetización, sin la mención de autoría y con dos puntos."""
    l = [re.sub(r'\s+', ' ', limpiar(re.sub(r'<<|>>|[\u0098\u009c]', '', html.unescape(str(x or ''))))).strip(' /:;,=') for x in partes]  # las marcas, antes que las etiquetas: «<<La>>» parece una
    t = re.sub(r"^((?:L|Un|Gl|D|Dell|All|Nell|Sull|Quell)['’]) (?=\w)", r'\1', l[0])
    for s in l[1:]:
        if s:
            t += (' ' if t[-1:] in '?!' else ': ') + s
    t = re.sub(r'\s+[–-]\s+\d{3,6}$', '', re.sub(r': \([^)]{3,70}\)\s*[–-]\s*', ': ', t))  # el nombre y el número de la serie, metidos en el subtítulo
    return titular(re.sub(r'\s+([:;,])', r'\1', t))


PARTICULA = set('de del la las el los y e i en da do dos das per'.split())
SIGLA = set('boe ceu cef cis csic esic eunsa inap uab uam ub ucam ucm uclm udg udima udl uib ujaen ulpgc umu unam uned unex unia unir uned uoc upc upf upm upv urv us uv uva'.split())


def institucion(x):
    """«UNIVERSIDAD DE VALLADOLID» → «Universidad de Valladolid». Lo que ya viene en minúsculas se respeta."""
    if not x.isupper():
        return x
    l = x.split()
    r = ' '.join(w if w.strip('()').lower() in SIGLA or re.fullmatch('[IVX]{2,}', w) or (w == 'I' and n == len(l) - 1) else w.lower() if n and w.lower() in PARTICULA else w[:1] + w[1:].lower() for n, w in enumerate(l))
    return re.sub(r'\blas Palmas\b', 'Las Palmas', re.sub(r'-la\b', '-La', r))


def nombre(x):
    """«Pagallo, Ugo <1956- >» → ['Pagallo', 'Ugo']."""
    x = re.sub(r'[\u0098\u009c]|<[^>]*>|\(\d{4}.*?\)|\d{4}-(?:\d{4})?', '', limpiar(html.unescape(str(x or '')))).strip(' ,.;')
    a = [y.strip(' .') if len(y.strip()) > 3 else y.strip() for y in x.split(',', 1)]
    return [y for y in a if y]


def libro(catalogo, titulo, editorial, url, fecha='', isbn='', doi='', autores=(), editores=(), idioma='', claves='', resumen='', abierto=None):
    """Una pieza en bruto del apartado Libros, o None si no pasa lo que se puede mirar sin leer el libro."""
    i, d, editorial = isbn13(isbn), doi_limpio(doi), re.sub(r'^([^\W\d]+), [^\W\d]+$', r'\1', editorial)  # «Reclam, Philipp»
    if not titulo or not (i or d) or not K.cuenta_ia(titulo) or LIBRO.search(titulo) or MANUAL.search(titulo) or not editorial or AUTOED.search(editorial) or FUERA.search(editorial):
        return None
    return {'titulo': titulo, 'autores': list(autores), 'editores': list(editores), 'fuente': editorial, 'editorial': editorial, 'fecha': fecha, 'creado': str(hoy()), 'isbn': i, 'doi': d, 'idioma': idioma, 'resumen': resumen, 'claves': claves, 'abierto': abierto,
            'url': 'https://doi.org/' + d if d else url, 'claveurl': '' if d else 'isbn:' + i, 'apartado': 'libros', 'catalogo': catalogo}


def nuevos(m, consulta_, vistos):
    """De lo que devuelve una consulta, {id: año}, lo que no estaba. La primera vez no hay nada nuevo: es el punto de partida."""
    primera = consulta_ not in m['consultas']
    n = [] if primera or BASE else [k for k in vistos if k not in m['vistos']]
    m['vistos'].update({k: a for k, a in vistos.items()})
    m['consultas'][consulta_] = str(hoy())
    return n


def duda(p, motivo):
    """Deja para la comprobación de libros uno al que solo le falta una comprobación: el resto de los requisitos ya los cumple."""
    todo = ' '.join([p['titulo'], p['resumen'], p['claves']])
    if (p['catalogo'] in ('UNEbook', 'SciELO Livros') or EDIT.search(p['editorial'])) and (K.SOCIAL.search(todo) or K.ambitos(p['titulo'], p['resumen'], p['claves'], libro=True)):
        DUDAS.append({'titulo': p['titulo'], 'editorial': p['editorial'], 'isbn': p['isbn'], 'url': p['url'], 'motivo': motivo})


def salida(l):
    """Lo que se puede archivar. Un libro fechado en un año que no ha llegado puede no haber salido: queda como duda."""
    for p in l:
        if p and p['fecha'][:4] > str(hoy().year):
            duda(p, f'{p["catalogo"]} lo fecha en {p["fecha"][:4]}: falta comprobar que ha salido')
    return [p for p in l if p and p['fecha'][:4] <= str(hoy().year)]


def cerrar(nombre_, m):
    """Olvida lo de años que ya no se consultan, para que el fichero no crezca, y deja el estado listo para guardarse."""
    m['vistos'] = dict(sorted((k, a) for k, a in m['vistos'].items() if not a or int(a) >= desde_anio()))
    LEIDO[nombre_] = {'lectura': str(hoy()), 'consultas': dict(sorted(m['consultas'].items())), 'vistos': m['vistos']}


# ---------- registros MARC, los de casi todas las bibliotecas ----------
MARC = '{http://www.loc.gov/MARC21/slim}'


def texto_marc(x):
    """El texto de un campo, sin las marcas del artículo («<<La>>») y con las tildes que algunas fichas traen mal codificadas («EÌ\x81ticos»)."""
    x = re.sub(r'<<|>>', '', x or '')
    try:
        x = unicodedata.normalize('NFC', x.encode('latin-1').decode('utf-8'))
    except UnicodeError:
        pass
    return limpiar(x)


def sub(r, campo, codigos):
    out = []
    for f in r.iter(MARC + 'datafield'):
        if f.get('tag') == campo:
            v = [texto_marc(s.text) for s in f if s.get('code') in codigos and s.text]
            if v:
                out.append(' '.join(v))
    return out


def personas_marc(r):
    """(autores, responsables de la edición), según la función que declara el catálogo."""
    au, ed = [], []
    for f in r.iter(MARC + 'datafield'):
        if f.get('tag') not in ('100', '700'):
            continue
        c = {}
        for s in f:
            c.setdefault(s.get('code'), []).append(texto_marc(s.text))
        papel, quien = ' '.join(c.get('4', []) + c.get('e', [])).lower(), nombre((c.get('a') or [''])[0])
        if quien and (f.get('tag') == '100' or re.search(r'\baut\b|verfasser|auteur|autore', papel)):
            au.append(quien)
        elif quien and re.search(r'\bedt\b|\bhrsg|herausgeb|[eé]diteur scientifique|curator', papel):
            ed.append(quien)
    return au, ed


def leer_marc(texto):
    try:
        raiz = ET.fromstring(texto)
    except ET.ParseError:
        raise RuntimeError('la respuesta no es XML válido') from None
    n = re.search(r'<(?:\w+:)?numberOfRecords>(\d+)', texto)
    if not n:
        raise RuntimeError('el catálogo rechaza la consulta: ' + limpiar((re.search(r'<(?:\w+:)?message>(.*?)</', texto, re.S) or [0, 'sin explicación'])[1])[:80])
    return int(n[1]), list(raiz.iter(MARC + 'record'))


def datos_marc(r):
    """Lo que dice la ficha de un libro, sea del tema que sea."""
    c = {f.get('tag'): f.text or '' for f in r.iter(MARC + 'controlfield')}
    au, ed = personas_marc(r)
    ocho = c.get('008', '').ljust(38)
    return {'titulo': titulo_limpio((sub(r, '245', 'a') or [''])[0], (sub(r, '245', 'b') or [''])[0]), 'editorial': (sub(r, '264', 'b') or sub(r, '260', 'b') or [''])[0].strip(' ,;:'), 'fecha': ocho[7:11] if ocho[7:11].isdigit() else '',
            'isbn': (sub(r, '020', 'a') or [''])[0], 'doi': next((x for x in sub(r, '024', 'a') if x.startswith('10.')), ''), 'autores': au, 'editores': [] if au else ed, 'claves': ' '.join(x for x in sub(r, '650', 'a') + sub(r, '653', 'a') + sub(r, '689', 'a') if not x.startswith('('))[:600], 'resumen': ' '.join(sub(r, '520', 'a'))[:3000]}


def ficha_marc(catalogo, r, url):
    return libro(catalogo, url=url, **datos_marc(r))


# ---------- Alemania ----------
IA_DE = '(TIT="künstliche Intelligenz" or TIT="künstlicher Intelligenz" or TIT="künstlichen Intelligenz" or TIT=KI or TIT=Algorithmen or TIT=Algorithmus or TIT=algorithmische* or TIT=ChatGPT or TIT=Chatbot*)'
GRUPOS_DE = ['Gesellschaft* Soziologie soziale* Alltag*', 'Demokratie Politik* Öffentlichkeit Desinformation Medien', 'Arbeit* Ungleichheit Kapitalismus Macht', 'Geschlecht* Gender Kinder Jugend* Alter Diskriminierung', 'Recht* Datenschutz Verwaltung Staat Ethik',
             'Gesundheit* Pflege Medizin Umwelt Klima* Nachhaltigkeit', 'Bildung* Schule Hochschule Kunst Kultur* Urheberrecht']


def dnb(d1, d2):
    """Biblioteca Nacional de Alemania. Cada día, un grupo de temas. Lo anunciado y aún sin publicar espera a su fecha."""
    m, out = memoria('Biblioteca Nacional de Alemania'), []
    for g in turno(m, GRUPOS_DE, 1):
        q, vistos, ini = f'{IA_DE} and ({" or ".join("WOE=" + w for w in g.split())}) and jhr>={desde_anio()} and mat=books', {}, 1
        while ini <= 700:
            n, l = leer_marc(pedir(consulta('https://services.dnb.de/sru/dnb', version='1.1', operation='searchRetrieve', query=q, recordSchema='MARC21-xml', maximumRecords=100, startRecord=ini), espera=90).decode('utf-8', 'replace'))
            for r in l:
                k = next((f.text for f in r.iter(MARC + 'controlfield') if f.get('tag') == '001'), '')
                previsto = re.sub(r'\D', '', (sub(r, '263', 'a') or [''])[0])[:6]
                if k and not (len(previsto) == 6 and previsto > f'{hoy():%Y%m}'):
                    vistos[k] = r
            ini += 100
            if not l or ini > n:
                break
        anio = lambda r: next((f.text[7:11] for f in r.iter(MARC + 'controlfield') if f.get('tag') == '008' and (f.text or '')[7:11].isdigit()), '')
        out += [ficha_marc('Biblioteca Nacional de Alemania', vistos[k], f'https://d-nb.info/{k}') for k in nuevos(m, g, {k: anio(r) for k, r in vistos.items()})]
    cerrar('Biblioteca Nacional de Alemania', m)
    return salida(out)


# ---------- Suiza, para el francés, el alemán y el italiano ----------
CONSULTAS_CH = ['intelligence artificielle', 'künstliche Intelligenz', 'intelligenza artificiale', 'algorithmes', 'KI', 'algoritmi', 'algorithmique', 'Algorithmen', 'IA']


def swisscovery(d1, d2):
    """Catálogo común de las bibliotecas científicas suizas. Admite preguntar por la fecha de alta de cada ficha."""
    m, out = memoria('swisscovery'), []
    for q in turno(m, CONSULTAS_CH, 3):
        desde = dt.date.fromisoformat(m['consultas'].get(q) or str(hoy() - dt.timedelta(12))) - dt.timedelta(3)
        n, l = leer_marc(pedir(consulta('https://swisscovery.slsp.ch/view/sru/41SLSP_NETWORK', version='1.2', operation='searchRetrieve', maximumRecords=50, query=f'alma.title="{q}" and alma.main_pub_date>={desde_anio()} and alma.mms_createDate>{desde}'), espera=90).decode('utf-8', 'replace'))
        if n > 50:
            PARCIAL['swisscovery'] = f'«{q}» da {n} fichas y se leen 50'
        for r in l:
            c = {f.get('tag'): f.text or '' for f in r.iter(MARC + 'controlfield')}
            k, tipo = c.get('001', ''), (r.find(MARC + 'leader').text or '')[6:8] if r.find(MARC + 'leader') is not None else ''
            if k and tipo == 'am' and k not in m['vistos']:
                m['vistos'][k] = c.get('008', '')[7:11]
                if not BASE:
                    out.append(ficha_marc('swisscovery', r, f'https://swisscovery.slsp.ch/discovery/fulldisplay?docid=alma{k}&vid=41SLSP_NETWORK:VU1_UNION'))
        m['consultas'][q] = str(hoy())
    m['vistos'] = {k: a if a.isdigit() else '' for k, a in m['vistos'].items()}
    cerrar('swisscovery', m)
    return salida(out)


# ---------- Italia ----------
TEMAS_IT = 'società|sociologia|sociale|etica|filosofia|politica|potere|democrazia|disinformazione|informazione giornalismo|diritto|diritti fondamentali|giustizia penale|lavoro|disuguaglianze|genere|donne|minori|scuola|università|salute|sanità|cura|ambiente|sostenibilità|arte|diritto d\'autore|pubblica amministrazione|geopolitica'.split('|')
CONSULTAS_IT = ['intelligenza artificiale ' + x for x in TEMAS_IT] + ['algoritmi ' + x for x in ('società', 'diritto', 'democrazia', 'lavoro', 'potere', 'discriminazione')]


def sbn(d1, d2):
    """Servicio Bibliotecario Nacional de Italia. Las consultas, por tema, se reparten a lo largo de la semana."""
    m, out = memoria('SBN'), []
    for q in turno(m, CONSULTAS_IT, 5):
        vistos, ini = {}, 0
        while ini < 400:
            d = pedir_json(consulta('https://opac.sbn.it/opacmobilegw/search.json', any=q, type=0, start=ini, rows=50), espera=60)
            l = d.get('briefRecords') or []
            for x in l:
                a = re.findall(r'(?:19|20)\d\d', x.get('pubblicazione') or '')
                if a and int(a[-1]) >= desde_anio():
                    vistos[x['codiceIdentificativo']] = (x, a[-1])
            ini += 50
            if not l or ini >= int(d.get('numFound') or 0):
                break
        for k in nuevos(m, q, {k: a for k, (_, a) in vistos.items()}):
            x, a = vistos[k]
            tit = (x.get('titolo') or '').split(' / ')[0].split(' : ', 1)
            sello = re.sub(r'^.*? : |,?\s*[\[©c]?\s*(?:19|20)\d\d.*$', '', x.get('pubblicazione') or '')
            out.append(libro('SBN', titulo_limpio(*tit), limpiar(sello).strip(' ,;:[]'), 'https://opac.sbn.it/bid/' + re.sub(r'^IT\\ICCU\\|\\', '', k), fecha=a, isbn=x.get('isbn'), autores=[y for y in [nombre(x.get('autorePrincipale'))] if y], idioma='it'))
    cerrar('SBN', m)
    return salida(out)


# ---------- editoriales universitarias españolas ----------
IA_RUTA = re.compile(r'inteligencias?-artificial|intel[a-z-]{0,3}ligencia-artificial|artificial-intelligence|algorit|algorism|chatgpt|chatbot|[-/](?:ia|ai)(?=[-_])', re.I)


def ficha_une(url):
    t = pedir(url, espera=45).decode('latin-1', 'replace')
    x = re.sub(r'[ \t\xa0]*\n\s*', '\n', html.unescape(re.sub(r'<[^>]+>', '\n', re.sub(r'<(script|style)\b.*?</\1>', ' ', t, flags=re.S | re.I))))
    v = lambda rotulo: limpiar((re.search(rotulo + r':?\s*\n(.+)', x) or [0, ''])[1])
    cab = re.search(r'\n([^\n]+) \((?:ebook|Libro en papel)\)\n(?:([^\n]*)\n)?Editorial:', x)  # la línea de autoría puede faltar
    sin = re.search(r'\nSinopsis\n(?:Comentarios\n)?(.+?)\n(?:Sé el primero|Otros libros|Titulo del libro|Comentarios)', x, re.S)
    if not cab or not v('ISBN'):
        raise RuntimeError('la ficha de UNEbook ha cambiado de forma')
    quien, isbn = limpiar(cab[2] or ''), isbn13(v('ISBN'))
    a, _, b = cab[1].partition('. ')  # algunas fichas repiten el título: «TÍTULO. Título»
    fecha = (re.search(r'20\d\d', v('Año de edición')) or [''])[0]
    if not fecha and isbn:  # los libros electrónicos no dicen el año: se mira si consta en Crossref
        d = pedir_json(consulta('https://api.crossref.org/works', filter='isbn:' + isbn, rows=1, select='published'), espera=60)['message']['items']
        fecha = fecha_partes(d[0].get('published')) if d else ''
    ed = bool(re.search(r'\((?:editor|coord|dir|ed)', quien, re.I))
    gente = [nombre(y) for y in re.sub(r'\([^)]*\)', '', quien).split(';') if nombre(y)]
    return {'titulo': titulo_limpio(b if norm(a) == norm(b) else cab[1]), 'editorial': institucion(v('Editorial')), 'isbn': isbn, 'fecha': fecha, 'autores': [] if ed else gente, 'editores': gente if ed else [], 'resumen': limpiar(sin[1])[:3000] if sin else ''}


def unebook(d1, d2):
    """Unión de Editoriales Universitarias Españolas, por su mapa del sitio: su buscador está cerrado a los programas."""
    m, vistos, rutas = memoria('UNEbook'), {}, re.findall(r'<loc>\s*([^<\s]+)', pedir('https://www.unebook.es/es/creaSiteMap.xml.php', espera=60).decode('utf-8', 'replace'))
    if not rutas:
        raise RuntimeError('el mapa del sitio está vacío')
    for r in rutas:
        for u in re.findall(r'<loc>\s*([^<\s]+)', pedir(html.unescape(r), espera=90).decode('utf-8', 'replace')):
            k = re.search(r'/es/(?:libro|ebook)/([^/]+)_(E?\d+)$', u)
            if k and IA_RUTA.search('/' + k[1] + '_'):
                vistos[k[2]] = u
    if not vistos:
        raise RuntimeError('ningún libro sobre IA en el mapa del sitio: ha cambiado de forma')
    out, ya = [], set()
    for k in nuevos(m, 'mapa del sitio', dict.fromkeys(vistos, '')):
        f = ficha_une(vistos[k])
        p = libro('UNEbook', f['titulo'], f['editorial'], vistos[k], **{c: f[c] for c in ('fecha', 'isbn', 'autores', 'editores', 'resumen')})
        if p and p['isbn'] not in ya:
            ya.add(p['isbn'])
            if p['fecha']:
                out.append(p)
            else:
                duda(p, 'UNEbook no da la fecha y no consta en Crossref')
    cerrar('UNEbook', m)
    return out


# ---------- Brasil y América Latina ----------
def scielo_livros(d1, d2):
    """Libros en abierto de editoriales universitarias, con resumen."""
    m, out = memoria('SciELO Livros'), []
    for q in ('inteligência artificial', 'inteligencia artificial', 'algoritmos'):
        t = pedir(consulta('https://search.livros.scielo.org/search/', q=q, count=50, sort='YEAR_DESC'), espera=60).decode('utf-8', 'replace')
        if 'resultNavigation' not in t:
            raise RuntimeError('la página de resultados ha cambiado de forma')
        vistos = {}
        for k, b in re.findall(r'<div id="(\w+)" class="record">(.*?)(?=<div id="\w+" class="record">|<div class="resultNavigation|$)', t, re.S):
            v = lambda r: limpiar((re.search(rf'<span>{r}[^<]*</span>(.*?)</div>', b, re.S) or [0, ''])[1])
            vistos[k] = {'titulo': limpiar((re.search(r'<h3 class="title">(.*?)</h3>', b, re.S) or [0, ''])[1]), 'isbn': limpiar((re.search(r'<div class="isbn">(.*?)</div>', b, re.S) or [0, ''])[1]), 'editorial': v('Editora'), 'anio': v('Ano')[:4], 'autores': v('Autor'), 'editores': v('Organizador'), 'resumen': v('Sinopse')}
        gente = lambda s: [nombre(y) for y in s.split(';') if nombre(y)]
        for k in nuevos(m, q, {k: '' for k in vistos}):
            f = vistos[k]
            if f['anio'].isdigit() and int(f['anio']) >= desde_anio():
                out.append(libro('SciELO Livros', titulo_limpio(f['titulo']), f['editorial'], f'https://books.scielo.org/id/{k}', fecha=f['anio'], isbn=f['isbn'], autores=gente(f['autores']), editores=[] if f['autores'] else gente(f['editores']), resumen=f['resumen'], abierto=True))
    cerrar('SciELO Livros', m)
    return salida(out)


# ---------- registro ----------
CATALOGOS = [('Biblioteca Nacional de Alemania', dnb, 1), ('swisscovery', swisscovery, 1), ('SBN', sbn, 1), ('SciELO Livros', scielo_livros, 3), ('UNEbook', unebook, 7)]  # cada cuántos días


def lectores():
    """Los que tocan hoy. Un catálogo que falla vuelve a intentarse en la recogida siguiente."""
    toca = lambda n, cada: not (u := (ESTADO.get(n) or {}).get('lectura')) or (hoy() - dt.date.fromisoformat(u)).days >= cada
    return [(n, f) for n, f, cada in CATALOGOS if toca(n, cada)]


def guardar_estado():
    """Se llama cuando las piezas ya están archivadas. Si la recogida se corta antes, la próxima las vuelve a ver."""
    nuevo = {n: LEIDO.get(n) or ESTADO.get(n) for n, _, _ in CATALOGOS if LEIDO.get(n) or ESTADO.get(n)}
    if nuevo != leer(RUTA, {}):
        guardar(RUTA, nuevo)


def anotar_dudas(l):
    """Lo que un programa no puede decidir queda en una lista corta y pública para la comprobación de libros."""
    ruta = RAIZ / 'datos' / 'estado' / 'dudas-libros.json'
    ya = leer(ruta, [])
    nuevas = [x for x in l if x['url'] not in {y['url'] for y in ya}]
    if nuevas:
        guardar(ruta, ([{'d': str(hoy()), **x} for x in nuevas] + ya)[:120])


if __name__ == '__main__':
    arg = [a for a in sys.argv[1:] if not a.startswith('--')]
    BASE = '--base' in sys.argv
    for n, f, _ in CATALOGOS:
        if arg and not any(a.lower() in (n + ' ' + f.__name__).lower() for a in arg):
            continue
        try:
            l = f(hoy(), hoy())
            print(f'\n{n}: {len(LEIDO[n]["vistos"])} fichas vistas, {len(LEIDO[n]["consultas"])} consultas hechas, {len(l)} libros nuevos')
            for p in l:
                print(f'  {p["fecha"]} | {p["titulo"]} | {"; ".join(", ".join(a) for a in p["autores"] or p["editores"])} | {p["editorial"]} | {p["isbn"]} | {p["url"]}')
        except RuntimeError as x:
            print(f'\n{n}\n  ERROR: {x}')
    if BASE:
        guardar_estado()
        print('\nPunto de partida guardado.')
    else:
        print('\nNo se ha guardado nada.', DUDAS or '')
