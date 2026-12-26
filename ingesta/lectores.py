"""Un lector por fuente. Cada uno recibe el primer y el último día y devuelve piezas en bruto.

Campos: titulo, autores [[apellidos, nombre], …], fuente, editorial, issn, fecha (publicación), creado (alta en el
registro), idioma, resumen, doi, url, apartado, tipo, escala, detalle, emisor. El resumen solo se usa para cribar:
nunca se guarda en el archivo público.
"""
import csv
import datetime as dt
import html
import io
import json
import re
import urllib.parse
import zipfile

from comun import RAIZ, consulta, doi_limpio, fecha_libre, fecha_partes, guardar, isbn13, leer, limpiar, norm, pedir, pedir_json, titular
import clasificar as K

FUENTES = leer(RAIZ / 'ingesta' / 'fuentes.json')


def con_la_hoja(lista, filas):
    """La lista, por ISSN, más las revistas y actas que la dirección ha añadido en la pestaña Fuentes de la hoja de trabajo.
    Con el ISSN basta para leerlas en Crossref; la ficha y la medida se añaden después."""
    out, nombres_ = {r['issn']: r for r in lista}, {norm(r['n']) for r in lista}
    cab = [norm(c) for c in (filas or [[]])[0]]
    for f in filas[1:] if {'nombre', 'issn'} <= set(cab) else []:
        x = dict(zip(cab, f))
        m = re.search(r'\b\d{4}-\d{3}[\dX]\b', x.get('issn', '').upper())
        if m and m[0] not in out and norm(x['nombre']) not in nombres_:
            out[m[0]] = {'n': x['nombre'].strip(), 'issn': m[0], 'url': x.get('url de seguimiento', '').strip()}
    return out


LISTA = con_la_hoja(FUENTES['revistas'], leer(RAIZ / 'datos' / 'hoja' / 'validado.json', {}).get('tabs', {}).get('Fuentes'))
CR = 'https://api.crossref.org/works'
CAMPOS = 'DOI,title,subtitle,author,editor,container-title,ISSN,ISBN,created,published,published-online,issued,abstract,publisher,volume,issue,page,article-number,type'
IA_TITULOS = ['artificial intelligence', 'inteligencia artificial', 'inteligência artificial', 'intelligence artificielle', 'künstliche intelligenz', 'generative AI ChatGPT', 'algorithmic algorithms', 'algoritmos algorítmica', 'large language models chatbots', 'automated decision-making', 'AI governance ethics society']


def nombres(l):
    out = []
    for a in l or []:
        if a.get('family'):
            out.append([limpiar(a['family']), limpiar(a.get('given'))])
        elif a.get('name') or a.get('literal'):
            out.append([limpiar(a.get('name') or a.get('literal'))])
    return out


def _subtitulo(x, t):
    """El subtítulo, si de verdad sigue al título. Hay revistas que depositan ahí el título traducido, y alguna, el de otro artículo:
    si ya figura entre los títulos, o si los dos son largos y están en lenguas distintas sin que la ficha lo declare, no se une."""
    sub = titular(re.sub(r'^[\s:–—-]+', '', limpiar((x.get('subtitle') or [''])[0])))
    if not sub or norm(sub) in norm(t) or norm(sub) in [norm(titular(limpiar(y))) for y in (x.get('title') or [])[1:]]:
        return ''
    a, b = K.lengua(t), K.lengua(sub)  # con menos de ocho palabras la lengua no se reconoce bien
    return '' if min(len(t.split()), len(sub.split())) > 7 and a and b and a != b and b != (x.get('language') or '')[:2].lower() else sub


def _crossref(x, apartado):
    t = titular(limpiar((x.get('title') or [''])[0]))
    sub = _subtitulo(x, t)
    if sub:
        t = t.rstrip(' .:') + (' ' if t[-1:] in '?!' else ': ') + sub
    return {'titulo': t, 'autores': nombres(x.get('author')), 'editores': nombres(x.get('editor')), 'fuente': limpiar((x.get('container-title') or [''])[0]),
            'editorial': limpiar(x.get('publisher')), 'issn': x.get('ISSN') or [], 'isbn': (x.get('ISBN') or [''])[0], 'fecha': fecha_partes(x.get('published-online') or x.get('published') or x.get('issued')),  # «published» trae a veces la del volumen anual
            'creado': (x.get('created') or {}).get('date-time', '')[:10], 'idioma': (x.get('language') or '')[:2].lower(), 'resumen': re.sub(r'^\s*(?:abstract|resumen|resumo|r[eé]sum[eé])[\s:.]+', '', limpiar(x.get('abstract')), flags=re.I),
            'doi': doi_limpio(x.get('DOI')), 'url': 'https://doi.org/' + doi_limpio(x.get('DOI')), 'vol': x.get('volume'), 'num': x.get('issue'), 'pag': x.get('page') or x.get('article-number'), 'apartado': apartado, 'tipo_cr': x.get('type')}


def _pagina(filtro, q=None, filas=200, campos=CAMPOS):
    d = pedir_json(consulta(CR, filter=filtro, rows=filas, select=campos, **({'query.title': q} if q else {})), espera=70)
    return d['message']['items']


def _todas(filtro, filas=400):
    """Una consulta a Crossref entera, página a página: unas actas pueden registrar cientos de artículos el mismo día."""
    out, total = [], 1
    while len(out) < total:
        d = pedir_json(consulta(CR, filter=filtro, rows=filas, offset=len(out) or None, select=CAMPOS), espera=70)['message']
        if not d['items']:
            break
        out, total = out + d['items'], d['total-results']
    return out


# ---------- revistas de la lista ----------
def crossref_revistas(d1, d2):
    """Las revistas de la lista del observatorio, por ISSN: todo lo registrado en esos días."""
    issn, out = list(LISTA), []
    for i in range(0, len(issn), 18):
        for x in _todas(','.join(['issn:' + x for x in issn[i:i + 18]] + ['type:journal-article', f'from-created-date:{d1}', f'until-created-date:{d2}'])):
            p = _crossref(x, 'articulos')
            r = next((LISTA[n] for n in p['issn'] if n in LISTA), None)
            if r:
                out.append({**p, 'fuente': titulo_revista(r), 'lista': True, 'revista': r['issn']})
    return out


# Muchas revistas reparten sus metadatos con OAI-PMH, un protocolo hecho para eso. Leerlas en su propia web trae el resumen
# el mismo día y lo que Crossref no tiene, tiene tarde o tiene a medias. Son las que llevan «oai» en ingesta/fuentes.json.
SIN_PARES = re.compile(r'\b(?:no|non|not|nicht)\b.{0,20}(?:\bpeer|\bpares\b|\bpairs\b)', re.I)
RETRASO = 45  # días como mucho entre la publicación y el último cambio de la ficha: más allá, es una corrección de algo antiguo


def nombre_revista(r):
    return r['n'] + ' (revista)'


def titulo_revista(r):
    """El nombre con el que se cita: sin las siglas que lleva detrás en la lista."""
    return r.get('t') or re.sub(r'\s*\([A-ZÑ]{2,6}\)$', '', r['n'])


def paginas_oai(r, desde, tope=12):
    """Las páginas de fichas que la revista ha creado o cambiado desde ese día."""
    u = consulta(r['oai'], verb='ListRecords', metadataPrefix='oai_dc', set=r.get('conjunto'), **{'from': str(desde)})
    for _ in range(tope):
        t = pedir(u, espera=75, intentos=2).decode('utf-8', 'replace')
        if '<OAI-PMH' not in t[:4000]:
            raise RuntimeError('la dirección ya no responde por OAI-PMH')
        e = re.search(r'<error code="(\w+)"[^>]*>([^<]*)', t)
        if e and e[1] != 'noRecordsMatch':
            raise RuntimeError(('OAI-PMH: ' + (limpiar(e[2]) or e[1]))[:120])
        yield t
        m = re.search(r'<resumptionToken[^>]*>([^<]+)</resumptionToken>', t)
        if not m:
            return
        u = consulta(r['oai'], verb='ListRecords', resumptionToken=html.unescape(m[1].strip()))


def _dublin(x, campo):
    """Los valores de un campo Dublin Core con su lengua: [(lengua, texto), …]."""
    return [((re.search(r'xml:lang="([a-z]{2})', a) or [None, ''])[1], limpiar(v)) for a, v in re.findall(rf'<dc:{campo}\b([^>]*)>(.*?)</dc:{campo}>', x, re.S)]


def _en(valores, lenguas):
    """De un campo en varias lenguas, el texto de la primera que se pide. Si no está, el primero que haya."""
    return next((t for g in lenguas for q, t in valores if q == g and t), next((t for _, t in valores if t), ''))


def _autor(t, apellidos=1):
    """«PÉREZ, Ana; Universidad» o «Ana Pérez» como [apellidos, nombre], sin tratamientos ni mayúsculas de imprenta."""
    ape, _, nom = (x.strip() for x in re.sub(r'^(?:Dra?|Prof)\.\s*', '', t.split(';')[0].strip(' ,')).partition(','))
    if not nom and ' ' in ape:
        l = ape.split()
        k = apellidos if len(l) > 2 and not re.fullmatch(r'\w\.?', l[-2]) else 1
        ape, nom = ' '.join(l[-k:]), ' '.join(l[:-k])
    if not nom:
        return [ape]
    return [ape.title() if len(ape) > 1 and ape.isupper() else ape, nom.title() if len(nom) > 3 and nom.isupper() else nom]


def obra_oai(x, r, hasta):
    """Una ficha de OAI-PMH como pieza en bruto, o None si no es un artículo nuevo revisado por pares."""
    d = {c: _dublin(x, c) for c in ('title', 'creator', 'description', 'publisher', 'date', 'type', 'identifier', 'source', 'language', 'rights')}
    sello = (re.search(r'<datestamp>(\d{4}-\d\d-\d\d)', x) or [None, ''])[1]
    fecha = next((t[:10] for _, t in d['date'] if re.match(r'\d{4}-\d\d-\d\d', t)), '')  # sin el día no se sabe si es nuevo
    if not d['title'] or not sello or not fecha or fecha > str(hasta) or any(SIN_PARES.search(t) for _, t in d['type']):
        return None
    if (dt.date.fromisoformat(sello) - dt.date.fromisoformat(fecha)).days > RETRASO:
        return None
    lenguas = [LENGUA3.get(t.lower()[:3], t.lower()[:2]) for _, t in d['language']]
    ids = [t for _, t in d['identifier']]
    doi = next((y for y in map(doi_limpio, ids) if y), '')
    url = next((t for t in ids if re.match(r'https?://', t) and 'doi.org/' not in t), 'https://doi.org/' + doi if doi else '')
    res = _en(d['description'], lenguas)
    de = _en([s for s in d['source'] if ';' in s[1]], lenguas)
    num = lambda er: (re.search(er, de, re.I) or [None, None])[1]
    autores = [a for i, a in enumerate(d['creator']) if a[1] and a[1] not in [b[1] for b in d['creator'][:i]]]
    return {'titulo': titular(_en(d['title'], lenguas)), 'autores': [_autor(t, r.get('apellidos', 1)) for _, t in autores], 'fuente': titulo_revista(r), 'editorial': _en(d['publisher'], lenguas), 'issn': [r['issn']], 'revista': r['issn'], 'fecha': fecha, 'creado': sello,
            'idioma': lenguas[0] if lenguas else '', 'resumen': res if len(res) >= 200 else max([res] + [t for _, t in d['description']], key=len), 'doi': doi, 'url': re.sub(r'^http://', 'https://', url),
            'vol': num(r';\s*(?:vol\w*\.?|v\.|jg\.?|bd\.?|anno|a[nñ]o|tome|t\.)\s*(\d+)'), 'num': num(r'\b(?:no\.?|n[uú]m\.?|n[.º°]+|issue|fascicolo|heft|h\.)\s*([\w./–-]+)'), 'pag': num(r';\s*(\d+(?:\s*[-–]\s*\d+)?)\s*$'),
            'abierto': any(re.search(r'creativecommons|open ?access', t, re.I) for _, t in d['rights']) or None, 'apartado': 'articulos', 'lista': True, 'oai': True}


def revista_oai(r, d1, d2):
    """Lo nuevo de una revista de la lista, leído en su propia web."""
    return [p for t in paginas_oai(r, d1) for x in re.findall(r'<record\b[^>]*>(.*?)</record>', t, re.S) if (p := obra_oai(x, r, d2))]


# ---------- artículos de otras revistas ----------


def crossref_articulos(d1, d2):
    """Artículos registrados en Crossref con palabras de IA en el título, en seis lenguas."""
    out = {}
    for q in IA_TITULOS:
        for x in _pagina(f'type:journal-article,from-created-date:{d1},until-created-date:{d2}', q):
            p = _crossref(x, 'articulos')
            if K.cuenta_ia(p['titulo']):
                out[p['doi']] = p
    return list(out.values())


HISPANOS = set('AR BO CL CO CR CU DO EC ES GT HN MX NI PA PE PR PY SV UY VE'.split())
ENLACES = {'de', 'del', 'la', 'las', 'los', 'y', 'da', 'das', 'do', 'dos', 'e', 'van', 'von', 'der'}


def partir(nombre, pais=''):
    """«Judith Josefina Hernández García» como [apellidos, nombre]. En una revista de un país hispanohablante, cuatro palabras son dos
    nombres y dos apellidos. Con tres no se sabe («Juan Diego Restrepo», «Elisa Vázquez Trejo») y se queda con el último."""
    l = nombre.split()
    if len(l) < 2:
        return l
    dos = pais in HISPANOS and sum(w.lower() not in ENLACES for w in l) > 3 and '-' not in l[-1] and l[-2].lower() not in ENLACES
    k = 2 if dos else 1
    return [' '.join(l[-k:]), ' '.join(l[:-k])]


def firmas_de_crossref(piezas):
    """DOAJ da cada nombre entero y no dice dónde empiezan los apellidos. Crossref sí: si tiene la ficha, manda la suya."""
    por = {p['doi']: p for p in piezas if p.get('doi') and not re.search(r'[,\s]', p['doi'])}
    for i in range(0, len(por), 40):
        try:
            fichas = _pagina(','.join('doi:' + d for d in list(por)[i:i + 40]), filas=40, campos='DOI,author')
        except RuntimeError as e:
            print('  aviso, los apellidos se quedan como los parte el programa:', e)
            return
        for x in fichas:
            p, l = por.get(doi_limpio(x.get('DOI'))), nombres(x.get('author'))
            junto = lambda a: ''.join(sorted(re.sub(r'\W', '', norm(' '.join(a)))))
            if p and len(l) == len(p['autores']) and all(len(a) > 1 and a[1] and junto(a) == junto(b) for a, b in zip(l, p['autores'])):  # las mismas personas, con todos sus nombres
                p['autores'] = l


def doaj(d1, d2):
    """DOAJ da el resumen y la licencia de cada artículo: es la mejor vía para lo que no está en inglés."""
    out = {}
    for campo, tope in (('bibjson.title:("inteligencia artificial" OR "inteligência artificial" OR "intelligence artificielle" OR "intelligenza artificiale" OR "künstliche intelligenz" OR algoritmos OR algorítmica OR algorítmico)', 100),
                        ('bibjson.title:("artificial intelligence" OR "generative AI" OR ChatGPT OR algorithmic OR chatbots OR "large language models")', 100)):
        pag = 1
        while pag <= 4:
            d = pedir_json('https://doaj.org/api/search/articles/' + urllib.parse.quote(f'{campo} AND created_date:[{d1} TO {d2}]', safe='') + f'?pageSize={tope}&page={pag}')
            for x in d.get('results', []):
                b, j = x['bibjson'], x['bibjson'].get('journal', {})
                doi = next((doi_limpio(i.get('id')) for i in b.get('identifier', []) if i.get('type') == 'doi'), '')
                enl = next((l.get('url') for l in b.get('link', []) if l.get('type') == 'fulltext'), '')
                mes = str(b.get('month') or '')
                mes = f'-{int(mes):02d}' if mes.isdigit() and 0 < int(mes) < 13 else ''
                k = doi or enl
                if k:
                    out[k] = {'titulo': titular(limpiar(b.get('title'))), 'autores': [partir(limpiar(a['name']), j.get('country')) for a in b.get('author', []) if a.get('name')],
                              'fuente': limpiar(j.get('title')), 'editorial': limpiar(j.get('publisher')), 'issn': j.get('issns') or [], 'fecha': str(b.get('year') or '') + mes, 'creado': x.get('created_date', '')[:10], 'resumen': limpiar(b.get('abstract')),
                              'doi': doi, 'url': 'https://doi.org/' + doi if doi else enl, 'enlace': enl, 'vol': j.get('volume'), 'num': j.get('number'), 'pag': '-'.join(str(b[c]) for c in ('start_page', 'end_page') if b.get(c)), 'abierto': True, 'doaj': True, 'apartado': 'articulos'}
            if pag * tope >= d.get('total', 0):
                break
            pag += 1
    firmas_de_crossref(list(out.values()))
    return list(out.values())


# ---------- preprints y documentos de trabajo ----------
def arxiv(d1, d2):
    q = '(cat:cs.CY OR ((cat:econ.GN OR cat:cs.SI OR cat:cs.HC OR cat:physics.soc-ph OR cat:cs.DL) AND (abs:"artificial intelligence" OR abs:"generative AI" OR abs:algorithmic OR abs:"language models")))'
    q += f' AND submittedDate:[{str(d1).replace("-", "")}0000 TO {str(d2).replace("-", "")}2359]'
    t = pedir(consulta('https://export.arxiv.org/api/query', search_query=q, max_results=300, sortBy='submittedDate', sortOrder='descending'), espera=90).decode('utf-8', 'replace')
    out = []
    for e in re.findall(r'<entry>(.*?)</entry>', t, re.S):
        c = lambda k: limpiar((re.search(rf'<(?:\w+:)?{k}\b[^>]*>(.*?)</(?:\w+:)?{k}>', e, re.S) or [None, ''])[1])
        num = re.search(r'arxiv\.org/abs/([\w.\-/]+?)(?:v\d+)?$', c('id'))
        if num:
            au = [limpiar(a) for a in re.findall(r'<name>(.*?)</name>', e, re.S)]
            out.append({'titulo': c('title'), 'autores': [[a.split()[-1], ' '.join(a.split()[:-1])] if ' ' in a else [a] for a in au], 'fuente': 'arXiv', 'fecha': c('published')[:10], 'creado': c('published')[:10], 'idioma': 'en', 'resumen': c('summary'),
                        'doi': '10.48550/arxiv.' + num[1].lower(), 'url': 'https://arxiv.org/abs/' + num[1], 'abierto': True, 'apartado': 'preprints'})
    return out


def osf(d1, d2):
    out = []
    for prov, nom in (('socarxiv', 'SocArXiv'), ('edarxiv', 'EdArXiv'), ('mediarxiv', 'MediArXiv'), ('lawarchive', 'Law Archive'), ('psyarxiv', 'PsyArXiv'), ('metaarxiv', 'MetaArXiv')):
        u = consulta('https://api.osf.io/v2/preprints/', **{'filter[provider]': prov, 'filter[date_created][gte]': str(d1), 'filter[date_created][lte]': f'{d2}T23:59:59', 'page[size]': 100, 'embed': 'bibliographic_contributors', 'sort': '-date_created'})
        try:
            d = pedir_json(u, espera=70, intentos=2)
        except RuntimeError:
            continue
        for x in d.get('data', []):
            a = x['attributes']
            au = []
            for c in (x.get('embeds', {}).get('bibliographic_contributors', {}) or {}).get('data', []) or []:
                n = ((c.get('embeds', {}).get('users', {}) or {}).get('data', {}) or {}).get('attributes', {})
                if n.get('family_name') or n.get('full_name'):
                    au.append([limpiar(n.get('family_name') or n['full_name']), limpiar(n.get('given_name'))])
            doi = doi_limpio((x.get('links') or {}).get('preprint_doi'))
            out.append({'titulo': limpiar(a.get('title')), 'autores': au, 'fuente': nom, 'fecha': (a.get('date_published') or a.get('date_created') or '')[:10], 'creado': (a.get('date_created') or '')[:10], 'resumen': limpiar(a.get('description')),
                        'claves': ' '.join(a.get('tags') or []), 'doi': doi, 'url': 'https://doi.org/' + doi if doi else (x.get('links') or {}).get('html', ''), 'abierto': True, 'apartado': 'preprints'})
    return out


def ssrn(d1, d2):
    """SSRN no deposita resúmenes en Crossref: solo pasa el cribado lo que OpenAlex ya ha resumido."""
    out = {}
    for q in ('artificial intelligence', 'algorithmic automated decision', 'generative AI language models'):
        for x in _pagina(f'prefix:10.2139,from-created-date:{d1},until-created-date:{d2}', q, 100):
            p = {**_crossref(x, 'preprints'), 'fuente': 'SSRN', 'abierto': True}
            if K.cuenta_ia(p['titulo']):
                out[p['doi']] = p
    return list(out.values())


def nber(d1, d2):
    """El canal del NBER no trae fecha por documento: se toma el mes que da su buscador."""
    d = pedir_json('https://www.nber.org/api/v1/working_page_listing/contentType/working_paper/_/_/search?page=1&perPage=50&q=artificial%20intelligence&sortBy=public_date')
    out = []
    for x in d.get('results', []):
        if not x.get('newthisweek'):
            continue
        m = re.match(r'(\w+) (\d{4})', x.get('displaydate') or '')
        mes = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
        num = (x.get('url') or '').split('/')[-1]
        au = [limpiar(a) for a in x.get('authors') or []]
        out.append({'titulo': limpiar(x.get('title')), 'autores': [[a.split()[-1], ' '.join(a.split()[:-1])] if ' ' in a else [a] for a in au], 'fuente': 'NBER, documento de trabajo ' + num.lstrip('w'), 'fecha': f'{m[2]}-{mes.index(m[1]) + 1:02d}' if m and m[1] in mes else '',
                    'creado': '', 'idioma': 'en', 'resumen': limpiar(x.get('abstract')), 'doi': '10.3386/' + num, 'url': 'https://www.nber.org' + x.get('url', ''), 'apartado': 'preprints', 'escala': 'eeuu', 'emisor': 'B'})
    return out


def scielo_preprints(d1, d2):
    return [{**p, 'fuente': 'SciELO Preprints', 'abierto': True} for p in _canal({'n': 'SciELO Preprints', 'url': 'https://preprints.scielo.org/index.php/scielo/gateway/plugin/WebFeedGatewayPlugin/rss2', 's': 'preprints', 'e': '', 'ed': '', 'm': 'B', 'si': '', 'no': ''}, d1, d2)]


def banco_mundial(d1, d2):
    d = pedir_json(consulta('https://search.worldbank.org/api/v3/wds', format='json', qterm='"artificial intelligence"', sort='docdt', order='desc', rows=40, strdate=str(d1), enddate=str(d2), fl='docdt,display_title,docty,abstracts,url,lang,authors,guid'))
    out = []
    for k, x in (d.get('documents') or {}).items():
        if k == 'facets' or not x.get('display_title'):
            continue
        ab = x.get('abstracts')
        au = [limpiar(a.get('author')) for a in (x.get('authors') or {}).values() if isinstance(a, dict)] if isinstance(x.get('authors'), dict) else []
        trabajo = 'Working Paper' in (x.get('docty') or '')
        out.append({'titulo': re.sub(r'\s+:', ':', limpiar(x['display_title'])), 'autores': [[a.split(',')[0].strip(), a.split(',')[1].strip()] if ',' in a else [a] for a in au], 'fuente': 'Banco Mundial', 'fecha': x.get('docdt', '')[:10], 'creado': x.get('docdt', '')[:10],
                    'idioma': {'English': 'en', 'Spanish': 'es', 'French': 'fr', 'Portuguese': 'pt'}.get(x.get('lang'), 'en'), 'resumen': limpiar(ab.get('cdata!') if isinstance(ab, dict) else ab), 'url': (x.get('url') or '').replace('http://', 'https://'),
                    'apartado': 'preprints' if trabajo else 'informes', 'escala': '', 'emisor': 'A', 'abierto': True})
    return out


# ---------- libros ----------
LIBRO = re.compile(r'\b(?:proceedings|conference|congress|workshop|symposium|lecture notes|handbook of research on|dummies|exam|certification|for beginners|python|tensorflow)\b', re.I)


def crossref_libros(d1, d2):
    out = {}
    for q in IA_TITULOS + ['intelligenza artificiale algoritmi', 'intel·ligència artificial algoritmes']:
        for x in _pagina(f'type:book,type:monograph,type:edited-book,type:reference-book,from-created-date:{d1},until-created-date:{d2}', q, 100):
            p = _crossref(x, 'libros')
            # RAND y el Banco Mundial registran sus informes como libros
            if K.cuenta_ia(p['titulo']) and not LIBRO.search(p['titulo']) and not re.match(r'10\.(7249|1596)/', p['doi']):
                out[p['doi']] = {**p, 'fuente': p['editorial']}
    return list(out.values())


EDIT = re.compile('|'.join(FUENTES['editoriales'].values()), re.I)
AUTOED = re.compile(r'independently|self-?publish|lulu|kindle|createspace|\bLLC\b|\bInc\.?$|autoedici|bubok|letrame|c[ií]rculo rojo|studio|records|blurb|draft2digital|unabh[aä]ngig', re.I)


def openlibrary(d1, d2):
    """Catálogo abierto: recoge novedades de editoriales españolas y latinoamericanas que no registran DOI."""
    ruta, out, anio = RAIZ / 'datos' / 'estado' / 'openlibrary.json', {}, d2.year
    altas = leer(ruta, {})
    for q, lang in (('inteligencia artificial', 'es'), ('inteligência artificial', 'pt'), ('intelligence artificielle', 'fr'), ('algoritmos', 'es'), ('artificial intelligence', 'en'), ('algorithmic', 'en')):
        d = pedir_json(consulta('https://openlibrary.org/search.json', q=f'title:"{q}" AND first_publish_year:[{anio} TO {anio + 1}]', sort='new', limit=100, fields='key,title,subtitle,author_name,publisher,isbn,first_publish_year,language'), espera=70)
        for x in d.get('docs', []):
            ed = limpiar((x.get('publisher') or [''])[0]).strip('\u200e ')
            if not ed or AUTOED.search(ed) or not EDIT.search(ed) or LIBRO.search(x.get('title', '')) or x['key'] in out:
                continue
            if x['key'] not in altas or altas[x['key']] >= str(d1):  # la fecha de alta solo se pide una vez por libro
                w = pedir_json('https://openlibrary.org' + x['key'] + '.json')
                altas[x['key']] = ((w.get('created') or {}).get('value') or '')[:10]
            alta = altas[x['key']]
            if not str(d1) <= alta <= str(d2):
                continue
            des = w.get('description')
            t = limpiar(x['title']) + (': ' + limpiar(x['subtitle']) if x.get('subtitle') else '')
            out[x['key']] = {'titulo': re.sub(r'\s+:', ':', titular(t)), 'autores': [partir(a, 'ES' if lang == 'es' and K.lengua(t) in ('es', '') else '') for a in x.get('author_name', [])], 'fuente': ed, 'editorial': ed, 'fecha': str(x.get('first_publish_year') or ''), 'creado': alta,
                             'isbn': next((i for i in x.get('isbn', []) if len(i) == 13), (x.get('isbn') or [''])[0]), 'idioma': K.lengua(t) or lang, 'resumen': limpiar(des.get('value') if isinstance(des, dict) else des), 'url': 'https://openlibrary.org' + x['key'], 'apartado': 'libros'}
    guardar(ruta, dict(sorted(altas.items())))
    return list(out.values())


LENGUA3 = {'eng': 'en', 'spa': 'es', 'por': 'pt', 'fre': 'fr', 'fra': 'fr', 'ger': 'de', 'deu': 'de', 'ita': 'it', 'cat': 'ca', 'glg': 'gl', 'baq': 'eu', 'eus': 'eu'}


def _oai(base, sitio):
    """Altas de un directorio de libros en abierto por OAI-PMH, el servicio que ofrece para recolectar sus fichas. Trae resumen y licencia."""
    def f(d1, d2):
        out, u = [], consulta(base, verb='ListRecords', metadataPrefix='oai_dc', **{'from': d1})
        for _ in range(12):
            t = pedir(u, espera=80).decode('utf-8', 'replace')
            if '<OAI-PMH' not in t[:900]:
                raise RuntimeError('la respuesta no es del servicio de recolección')
            for r in re.findall(r'<record>(.*?)</record>', t, re.S):
                g = lambda k, at='': [limpiar(x) for x in re.findall(rf'<{k}\b[^>]*{at}[^>]*>(.*?)</{k}>', r, re.S)]
                alta = min((x[:10] for x in g('dc:date') if re.match(r'\d{4}-\d\d-\d\dT', x)), default='')
                tit = titular(re.sub(r'\s+([:;,])', r'\1', (g('dc:title') or [''])[0]))
                if 'book' not in g('oaire:resourceType') or not str(d1) <= alta <= str(d2) or not K.cuenta_ia(tit):
                    continue  # la fecha del servicio es la del último retoque: vale la de alta en el directorio
                doi, ed = doi_limpio((g('oapen:identifierdoi') + g('dc:alternateIdentifier', 'type="DOI"') + [''])[0]), next((x for x in g('dc:publisher') if len(x) > 3), '')
                gente = lambda l: [[y.strip() for y in x.split(' | ')[0].split(',', 1)] for x in l]
                f = re.match(r'(\d{4})-?(\d\d)?-?(\d\d)?', (g('dc:date', 'type="Issued"') or [''])[0])
                out.append({'titulo': tit, 'autores': gente(g('dc:creator')), 'editores': gente(g('dc:contributor', 'type="Editor"')), 'fuente': ed, 'editorial': ed, 'fecha': '-'.join(x for x in f.groups() if x) if f else '', 'creado': alta,
                            'isbn': next((x for x in map(isbn13, g('oapen:relationisbn') + g('dc:alternateIdentifier', 'type="ISBN"')) if x), ''),
                            'idioma': LENGUA3.get((g('dc:language') or [''])[0][:3].lower(), ''), 'resumen': ' '.join(g('dc:description'))[:6000], 'claves': ' '.join(x for x in g('dc:subject') if '::' not in x)[:600], 'doi': doi,
                            'url': 'https://doi.org/' + doi if doi else next((x for x in g('dc:identifier', 'type="URL"') if x.startswith('https://' + sitio)), ''), 'abierto': True, 'apartado': 'libros'})
            sig = re.search(r'<resumptionToken[^>]*>([^<]+)', t)
            if not sig:
                break
            u = consulta(base, verb='ListRecords', resumptionToken=sig[1])
        return [p for p in out if p['url']]
    return f


# ---------- informes, encuestas y normas: canales de novedades ----------
def _canal(c, d1, d2):
    t = pedir(c['url'], cabeceras={'Accept': 'application/rss+xml, application/atom+xml, application/xml, text/xml, */*;q=.5'}).decode('utf-8', 'replace')
    its = re.findall(r'<(?:item|entry)\b[^>]*>(.*?)</(?:item|entry)>', t, re.S)
    if not its and not re.search(r'<(?:rss|feed|rdf)', t[:600], re.I):
        raise RuntimeError('la dirección ya no devuelve un canal de novedades')
    si, no = re.compile(c['si'], re.I) if c['si'] else None, re.compile(c['no'], re.I) if c['no'] else None
    out = []
    for i in its:
        g = lambda *ks: next((v for v in (limpiar((re.search(rf'<(?:\w+:)?{k}\b[^>]*?>(.*?)</(?:\w+:)?{k}>', i, re.S) or [None, ''])[1]) for k in ks) if v), '')
        enl = g('link') or (re.search(r'<link[^>]+href="([^"]+)"', i) or [None, ''])[1]
        f = fecha_libre(g('pubDate', 'published', 'date', 'updated'))
        cats = ' '.join([limpiar(x) for x in re.findall(r'<category[^>]*>(.*?)</category>', i, re.S)] + re.findall(r'<category[^>]*term="([^"]+)"', i))
        tit, res = titular(g('title')), g('description', 'summary') or g('encoded', 'content')
        if not f or not str(d1) <= f <= str(d2) or not enl:
            continue
        todo = ' '.join([enl, tit, cats])
        if (si and not si.search(todo)) or (no and no.search(todo)):
            continue
        out.append({'titulo': tit.split(' -- by ')[0], 'autores': [], 'fuente': c['n'], 'fecha': f, 'creado': f, 'resumen': res, 'claves': cats, 'url': re.sub(r'[?#](?:pk_|utm_|fromrss).*$', '', limpiar(enl)), 'doi': doi_limpio(enl) if 'doi.org' in enl else '',
                    'apartado': c['s'], 'escala': c['e'], 'detalle': c['ed'], 'emisor': c['m'], 'abierto': True})
    return out


def _lista(c, d1, d2):
    """Novedades de una web hecha con WordPress. Admite los mismos filtros que un canal y puede cambiar el principio de la dirección."""
    d = pedir_json(consulta(c['url'], after=f'{d1}T00:00:00', before=f'{d2}T23:59:59', per_page=30, _fields='date,link,title,content'))
    si, no = re.compile(c['si'], re.I) if c.get('si') else None, re.compile(c['no'], re.I) if c.get('no') else None
    out = []
    for x in d:
        t, r, u = limpiar(x['title']['rendered']), limpiar((x.get('content') or {}).get('rendered')), x['link']
        for a, b in c.get('cambia') or []:
            u = b + u[len(a):] if u.startswith(a) else u
        if (si and not si.search(u + ' ' + t + ' ' + r)) or (no and no.search(u + ' ' + t)):
            continue
        out.append({'titulo': t, 'autores': [], 'fuente': c['n'], 'fecha': x['date'][:10], 'creado': x['date'][:10], 'resumen': r[:3000], 'url': re.sub(r'^http://', 'https://', u),
                    'apartado': c['s'], 'escala': c['e'], 'detalle': c['ed'], 'emisor': c['m'], 'abierto': True})
    return out


# Un documento de trabajo no ha pasado revisión por pares: va con los preprints, aunque Crossref lo registre como informe
DOC_TRABAJO = re.compile(r'\bcesifo\b|national bureau of economic research|\bnber\b|institute of labor economics|\biza\b|centre for economic policy research|\bcepr\b|working papers?\b|discussion papers?\b|documentos? de trabajo', re.I)


def crossref_informes(d1, d2):
    """Informes con DOI, y todo lo que registra la OCDE."""
    out = {}
    for f in ('type:report', 'prefix:10.1787'):
        for q in ('artificial intelligence', 'inteligencia artificial', 'algorithmic generative AI'):
            for x in _pagina(f'{f},from-created-date:{d1},until-created-date:{d2}', q, 60, None):
                p = _crossref(x, 'informes')
                if not K.cuenta_ia(p['titulo']) or x.get('type') in ('report-component', 'book-chapter', 'component', 'dataset'):
                    continue
                inst = limpiar(((x.get('institution') or [{}])[0] or {}).get('name'))
                ocde = p['doi'].startswith('10.1787')
                out[p['doi']] = {**p, 'apartado': 'preprints' if not ocde and DOC_TRABAJO.search(f"{inst} {p['editorial']} {p['fuente']}") else 'informes', 'fuente': 'OCDE' if ocde else inst or p['editorial'], 'emisor': 'A' if ocde else 'B', 'escala': 'mundial' if ocde else ''}
    return list(out.values())


def oficina_publicaciones(d1, d2):
    """Publicaciones generales y actos jurídicos de la UE, desde la Oficina de Publicaciones."""
    q = f'''prefix cdm: <http://publications.europa.eu/ontology/cdm#>
select distinct ?w ?t ?d ?celex ?tipo where {{
 ?w cdm:work_date_document ?d . filter(?d >= "{d1 - dt.timedelta(10)}"^^<http://www.w3.org/2001/XMLSchema#date> && ?d <= "{d2}"^^<http://www.w3.org/2001/XMLSchema#date>)
 ?e cdm:expression_belongs_to_work ?w ; cdm:expression_title ?t ; cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> .
 filter(regex(str(?t),"artificial intelligence|algorithmic|algorithms|automated decision|generative AI|AI Act","i"))
 optional {{?w cdm:resource_legal_id_celex ?celex}} optional {{?w cdm:work_has_resource-type ?tipo}}
}} limit 200'''
    d = pedir_json(consulta('https://publications.europa.eu/webapi/rdf/sparql', query=q, format='application/sparql-results+json'), cabeceras={'Accept': 'application/sparql-results+json'}, espera=90)
    por = {}
    for b in d['results']['bindings']:
        por.setdefault(b['w']['value'], {'t': b['t']['value'], 'd': b['d']['value'][:10], 'c': b.get('celex', {}).get('value', ''), 'tipos': set()})['tipos'].add(b.get('tipo', {}).get('value', '').split('/')[-1])
    out = []
    for w, x in por.items():
        cel, tid = x['c'], w.split('/')[-1]
        legal = bool(re.match(r'[1-6]', cel)) and not cel.startswith('5')
        if x['tipos'] & {'SUM_EXE', 'BROCHURE', 'LEAFLET', 'POSTER', 'ANNEX'}:
            continue
        t = re.sub(r'\s+:', ':', limpiar(x['t'].split('#')[0]))
        out.append({'titulo': t, 'autores': [], 'fuente': 'Unión Europea', 'fecha': x['d'], 'creado': x['d'], 'idioma': 'en', 'resumen': t, 'corto': True, 'url': f'https://eur-lex.europa.eu/legal-content/ES/TXT/?uri=CELEX:{cel}' if cel else f'https://op.europa.eu/es/publication-detail/-/publication/{tid}',
                    'claveurl': (f'celex:{cel}' if cel else f'op:{tid}').lower(), 'apartado': 'normas' if legal or cel.startswith('5') else 'informes', 'escala': 'ue', 'emisor': 'A', 'abierto': True})
    return out


# El BOE publica también lo que no regula nada: contratos, nombramientos, planes de estudios o altas de asociaciones
NO_NORMA = re.compile(r'^\s*(?:anuncio|extracto)\b|plan(?:es)? de estudios|constituci[oó]n de (?:la|una) (?:asociaci|federaci|confederaci)|\bse nombran?\b|\bcuerpos? docentes?\b|\bpruebas selectivas\b|\bconcursos? de acceso\b|\bplazas? de (?:profesorado|catedr)|\blibre designaci[oó]n\b', re.I)


def boe(d1, d2):
    out, dia = [], d1
    while dia <= d2:
        if dia.weekday() != 6:
            try:
                d = pedir_json('https://www.boe.es/datosabiertos/api/boe/sumario/' + str(dia).replace('-', ''))
            except RuntimeError as e:
                if '404' not in str(e):
                    raise
                d = {}

            def rec(o, dep='', sec=''):
                if isinstance(o, dict):
                    if o.get('identificador') and o.get('titulo'):
                        out.append({'titulo': limpiar(o['titulo']), 'autores': [], 'fuente': 'BOE', 'editorial': dep, 'seccion': sec, 'fecha': str(dia), 'creado': str(dia), 'idioma': 'es', 'resumen': limpiar(o['titulo']), 'corto': True,
                                    'url': 'https://www.boe.es/diario_boe/txt.php?id=' + o['identificador'], 'claveurl': o['identificador'].lower(), 'apartado': 'normas', 'escala': 'espana', 'emisor': 'A', 'abierto': True})
                        return
                    if 'departamento' in o:
                        sec = o.get('nombre') or sec
                    elif o.get('nombre') and not dep:
                        dep = o['nombre']
                    for v in o.values():
                        rec(v, dep, sec)
                elif isinstance(o, list):
                    for v in o:
                        rec(v, dep, sec)
            rec(d.get('data', {}))
        dia += dt.timedelta(1)
    # los identificadores BOE-B son anuncios: licitaciones, contratos y avisos
    return [p for p in out if not p['claveurl'].startswith('boe-b') and not NO_NORMA.search(p['titulo'])
            and (K.cuenta_ia(p['titulo']) or re.search(r'actuaci[oó]n administrativa automatizada|decisiones automatizadas', p['titulo'], re.I))]


def govuk(d1, d2):
    """Estudios y estadísticas del Gobierno británico, por relevancia para la IA dentro de esas fechas."""
    out = {}
    for q in ('"artificial intelligence"', 'AI survey', 'algorithmic'):
        d = pedir_json(consulta('https://www.gov.uk/api/search.json', q=q, count=40, fields='title,description,link,public_timestamp,content_store_document_type,organisations',
                                **{'filter_content_store_document_type': ['research', 'official_statistics', 'national_statistics', 'statistics', 'independent_report', 'policy_paper', 'impact_assessment'], 'filter_public_timestamp': f'from:{d1},to:{d2}'}))
        for x in d.get('results', []):
            t = limpiar(x['title'])
            if x['link'] in out or not K.cuenta_ia(t + ' ' + limpiar(x.get('description'))):
                continue
            org = (x.get('organisations') or [{}])[0].get('title', '')
            out[x['link']] = {'titulo': t, 'autores': [], 'fuente': org or 'Gobierno del Reino Unido', 'fecha': x['public_timestamp'][:10], 'creado': x['public_timestamp'][:10], 'idioma': 'en', 'resumen': limpiar(x.get('description')), 'url': 'https://www.gov.uk' + x['link'],
                              'apartado': 'encuestas' if re.search(r'survey|tracker|poll|attitudes', t, re.I) else 'informes', 'escala': 'ue', 'detalle': 'Reino Unido', 'emisor': 'A', 'abierto': True, 'corto': True}
    return list(out.values())


# ---------- encuestas y microdatos ----------
def cis(d1, d2):
    """Estudios del CIS que preguntan por la IA, por fecha de publicación en su catálogo."""
    api, cab = 'https://www.cis.es/o/opendata/v1.0', {'Content-Type': 'application/json', 'Accept': 'application/json', 'Accept-Language': 'es-ES'}
    pide = lambda r, b: json.loads(pedir(f'{api}/{r}/search', cabeceras=cab, datos=json.dumps(b).encode(), espera=60).decode())
    filtro = f'datePublished ge {d1} and datePublished le {d2}'
    out = []
    for x in pide('surveys', {'search': '"inteligencia artificial"', 'filter': filtro, 'page': 1, 'pageSize': 30}).get('surveys', []):
        cod = str(x.get('code'))
        preg = [limpiar(q.get('title') or q.get('text')) for q in pide('questions', {'search': '"inteligencia artificial"', 'filter': f"startswith(code,'{cod}/')", 'page': 1, 'pageSize': 30}).get('questions', [])] if cod else []
        out.append({'titulo': limpiar(x.get('title')), 'autores': [], 'fuente': f'CIS, estudio {cod}', 'fecha': (x.get('datePublished') or '')[:10], 'creado': (x.get('datePublished') or '')[:10], 'idioma': 'es', 'resumen': 'Encuesta con preguntas sobre inteligencia artificial. ' + '. '.join(preg), 'url': x.get('surveyURL') or '',
                    'muestra': x.get('sampleSize'), 'preguntas': len(preg), 'apartado': 'encuestas', 'escala': 'espana', 'emisor': 'A', 'abierto': True, 'fija': True})
    return out


def datacite(d1, d2):
    """Ficheros de datos de encuestas sobre IA depositados en repositorios con DOI."""
    q = f'titles.title:(("artificial intelligence" OR "generative AI" OR ChatGPT OR algorithm* OR "inteligencia artificial" OR "inteligência artificial") AND (survey OR questionnaire OR encuesta OR attitudes OR perceptions OR interviews)) AND created:[{d1} TO {d2}]'
    d = pedir_json(consulta('https://api.datacite.org/dois', query=q, **{'resource-type-id': 'dataset', 'sort': '-created', 'page[size]': 60}), espera=60)
    out, vistos = [], set()
    for x in d.get('data', []):
        a = x['attributes']
        t = limpiar(a['titles'][0]['title'])
        if norm(t) in vistos:
            continue
        vistos.add(norm(t))
        out.append({'titulo': t, 'autores': [[limpiar(c.get('familyName')), limpiar(c.get('givenName'))] if c.get('familyName') else [limpiar(c.get('name'))] for c in a.get('creators', [])], 'fuente': limpiar(a['publisher'] if isinstance(a.get('publisher'), str) else (a.get('publisher') or {}).get('name')),
                    'fecha': a['created'][:10], 'creado': a['created'][:10], 'idioma': (a.get('language') or '')[:2], 'resumen': limpiar(' '.join(e.get('description') or '' for e in a.get('descriptions') or []))[:4000], 'doi': re.sub(r'\.\d$', '', a['doi'].lower()) if 'mendeley' in str(a.get('publisher')).lower() else a['doi'].lower(),
                    'url': 'https://doi.org/' + a['doi'], 'apartado': 'encuestas', 'emisor': 'B', 'abierto': True, 'microdatos': True})
    return out


# ---------- estadística oficial ----------
def eurostat(d1, d2):
    """Tablas de Eurostat sobre IA cuyos datos han cambiado: una pieza por día y familia de tablas."""
    t = pedir('https://ec.europa.eu/eurostat/api/dissemination/catalogue/toc/txt?lang=en', espera=90).decode('utf-8', 'replace')
    grupos = {}
    for f in csv.reader(io.StringIO(t), delimiter='\t'):
        if len(f) < 7 or f[2] != 'dataset' or not re.match(r'isoc_(?:r_)?(?:e_ai|eb_ai|ai_)', f[1]):
            continue
        m = re.match(r'(\d\d)\.(\d\d)\.(\d{4})', f[3])
        if m and str(d1) <= (d := f'{m[3]}-{m[2]}-{m[1]}') <= str(d2):
            fam = 'personas' if '_ai_' in f[1] else 'regiones' if '_r_' in f[1] else 'empresas'
            grupos.setdefault((d, fam), {})[f[1]] = [limpiar(f[0]), f[6]]
    que = {'personas': 'el uso de IA generativa por la población', 'empresas': 'el uso de IA en las empresas', 'regiones': 'el uso de IA en las empresas por región'}
    out = []
    for (d, fam), l in grupos.items():
        cod = sorted(l)
        n = len(cod)
        out.append({'titulo': f'Eurostat actualiza {"una tabla" if n == 1 else f"{n} tablas"} sobre {que[fam]}', 'autores': [], 'fuente': 'Eurostat', 'fecha': d, 'creado': d, 'idioma': 'es', 'resumen': 'inteligencia artificial', 'fija': True, 'tablas': [[c, l[c][0], l[c][1]] for c in cod],
                    'url': f'https://ec.europa.eu/eurostat/databrowser/product/page/{cod[0].upper()}', 'claveurl': f'eurostat:{fam}:{d}', 'apartado': 'datos', 'escala': 'ue', 'emisor': 'A', 'ambitos': [1, 2] if fam != 'personas' else [2, 11], 'estatuto': ['a'], 'abierto': True})
    return out


def censo_eeuu(d1, d2):
    """Encuesta quincenal de empresas del Censo de EE. UU. (BTOS): avisa cuando sale una oleada con las preguntas de IA."""
    z = zipfile.ZipFile(io.BytesIO(pedir('https://www.census.gov/hfp/btos/downloads/National.xlsx', espera=60)))
    m = re.search(r'<dcterms:modified[^>]*>([^<]+)', z.read('docProps/core.xml').decode())
    d = m[1][:10] if m else ''
    if not str(d1) <= d <= str(d2):
        return []
    return [{'titulo': 'Nueva oleada de la encuesta quincenal de empresas de Estados Unidos, con preguntas sobre uso de IA', 'autores': [], 'fuente': 'Oficina del Censo de EE. UU.', 'fecha': d, 'creado': d, 'idioma': 'es', 'resumen': 'inteligencia artificial', 'fija': True,
             'url': 'https://www.census.gov/hfp/btos/data', 'claveurl': f'btos:{d}', 'apartado': 'datos', 'escala': 'eeuu', 'emisor': 'A', 'ambitos': [1], 'estatuto': ['a'], 'abierto': True}]


# ---------- registro de lectores ----------
DE_LISTA = [('Crossref, revistas de la lista', crossref_revistas)] + [(nombre_revista(r), (lambda d1, d2, r=r: revista_oai(r, d1, d2))) for r in LISTA.values() if r.get('oai')]
LECTORES = DE_LISTA + [
    ('Crossref, artículos', crossref_articulos), ('DOAJ', doaj),
    ('arXiv', arxiv), ('OSF (SocArXiv y otros)', osf), ('SSRN', ssrn), ('NBER', nber), ('SciELO Preprints', scielo_preprints), ('Banco Mundial', banco_mundial),
    ('Crossref, libros', crossref_libros), ('Open Library', openlibrary), ('DOAB', _oai('https://directory.doabooks.org/oai/request', 'directory.doabooks.org')), ('OAPEN', _oai('https://library.oapen.org/oai/request', 'library.oapen.org')),
    ('Crossref, informes y OCDE', crossref_informes), ('Oficina de Publicaciones de la UE', oficina_publicaciones), ('GOV.UK', govuk),
    ('CIS', cis), ('DataCite', datacite), ('Eurostat', eurostat), ('Censo de EE. UU., BTOS', censo_eeuu), ('BOE', boe),
]
LECTORES += [(c['n'], (lambda d1, d2, c=c: _canal(c, d1, d2))) for c in FUENTES['canales'] if c['n'] != 'NBER']
LECTORES += [(c['n'], (lambda d1, d2, c=c: _lista(c, d1, d2))) for c in FUENTES['listas']]
