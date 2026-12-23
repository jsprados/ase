#!/usr/bin/env python3
"""Vigila las colecciones de libros del catálogo, datos/base/colecciones.json.

  python3 ingesta/colecciones.py               # lee todas y enseña lo que ve, sin guardar nada
  python3 ingesta/colecciones.py dykinson      # solo las que contengan ese texto en el nombre o la editorial
  python3 ingesta/colecciones.py --base        # fija el punto de partida de las que aún no lo tienen

Una vez al día se mira la página de cada colección, o su ISSN en Crossref, y se compara con los volúmenes ya vistos. Un
volumen nuevo entra en el apartado Libros del archivo diario si trata de la inteligencia artificial en su título o en su
presentación. Si no se puede saber, queda como duda para la tarea semanal de libros. Un volumen anunciado espera a su
fecha. Lo leído queda en datos/estado/colecciones.json.

Para sumar una colección basta su ficha en el catálogo, con uno de estos lectores:
  {"tipo": "crossref", "issn": "…"}   cualquier colección con ISSN que registre sus DOI (Springer, Palgrave, T.M.C. Asser…)
  {"tipo": "cambridge" | "ucpress" | "dykinson" | "comares" | "mimesis"}   la página de la colección, en «url»
"""
import datetime as dt
import html
import re
import sys

import clasificar as K
from comun import RAIZ, consulta, doi_limpio, fecha_partes, guardar, hoy, isbn13, leer, limpiar, pedir, pedir_json, titular
from lectores import CAMPOS, CR, _crossref

CATALOGO = leer(RAIZ / 'datos' / 'base' / 'colecciones.json')
FICHAS = {c['id']: c for c in CATALOGO['colecciones']}
RUTA = RAIZ / 'datos' / 'estado' / 'colecciones.json'
ESTADO = leer(RUTA, {})
LEIDO, PARCIAL, DUDAS = {}, {}, []
DESDE = 2022        # los volúmenes anteriores no se listan en la web
GUARDA = 60         # volúmenes que se conservan por colección
RECIENTE = 365      # un volumen que aparece en la página más de un año después de publicarse se anota, pero no es noticia


# ---------- utilidades ----------
def pagina(url):
    return pedir(url, espera=60).decode('utf-8', 'replace')


def absoluta(base, ruta):
    return ruta if ruta.startswith('http') else re.match(r'https://[^/]+', base)[0] + ruta


def llano(t):
    return re.sub(r'[ \t\xa0]*\n\s*', '\n', html.unescape(re.sub(r'<[^>]+>', '\n', re.sub(r'<(script|style|svg)\b.*?</\1>', ' ', t, flags=re.S | re.I))))


# Párrafos que no hablan del libro: avisos legales y notas biográficas de quien firma
AJENO = re.compile(r'cookies|derechos reservados|all rights reserved|\b(?:catedr[aá]tic[oa]|(?:profesora?|professora?|professor(?:essa)?) (?:titular|contratad|asociad|ayudante|em[eé]rit|de |del |di |ordinari|associat)|doctora? (?:en|por|cum)|licenciad[oa]|graduad[oa] en|abogad[oa] (?:del|en|y)|laureat[oa] in|avvocat[oa]|insegna\b)|\bis (?:an? |the )?(?:\w+ ){0,3}(?:professor|lecturer|fellow|director|researcher)\b', re.I)


def presentacion(t):
    """Los párrafos largos de la página de un libro. Solo sirven para saber de qué trata: no se guardan en el archivo público."""
    return ' '.join(x for x in llano(t).split('\n') if len(x) > 110 and not AJENO.search(x))[:6000]


def gente(l, dos=False):
    """«Apellidos, Nombre» o «Nombre Apellidos» → [apellidos, nombre]. Con «dos», las dos últimas palabras son los apellidos, a la española."""
    out = []
    for x in l:
        x = limpiar(x).strip(' ,;')
        if not x:
            continue
        w = x.split()
        n = 2 if dos and len(w) > 2 else 1
        while n + 1 < len(w) and (w[-n].lower() in ('y', 'e', 'i') or w[-n - 1].lower() in ('de', 'del', 'la', 'las', 'los', 'y', 'e', 'i', 'da', 'do', 'dos', 'di', 'van', 'von', 'den', 'der', 'san')):
            n += 1  # «de la Peña», «Ortega y Gasset»
        out.append([y.strip() for y in x.split(',', 1)] if ',' in x else [' '.join(w[-n:]), ' '.join(w[:-n])] if len(w) > 1 else [x])
    return out


def en_crossref(doi='', isbn=''):
    """Lo que consta en Crossref de un libro, por DOI o por ISBN. Diccionario vacío si no está."""
    if not doi and not isbn:
        return {}
    try:
        m = pedir_json(CR + '/' + doi if doi else consulta(CR, filter='isbn:' + isbn, rows=1), espera=60)['message']
    except RuntimeError as e:
        if '404' in str(e):
            return {}
        raise
    x = m if doi else (m['items'] or [None])[0]
    return _crossref(x, 'libros') if x else {}


def resumen_abierto(doi):
    """El resumen que tenga OpenAlex, para los libros cuya editorial no lo registra."""
    try:
        ab = pedir_json(f'https://api.openalex.org/works/doi:{doi}?select=abstract_inverted_index', intentos=2).get('abstract_inverted_index') if doi else None
    except RuntimeError:
        return ''
    return limpiar(' '.join(w for _, w in sorted((n, w) for w, l in (ab or {}).items() for n in l)))


# ---------- lectores: cada uno da la lista de volúmenes, lo más reciente primero, y sabe completar uno ----------
def lista_crossref(c, todo):
    d = pedir_json(consulta(CR, filter=f'issn:{c["lector"]["issn"]},type:book,type:monograph,type:edited-book,type:reference-book', rows=100 if todo else 40, sort='created', order='desc', select=CAMPOS), espera=70)
    out = []
    for x in d['message']['items']:
        v = _crossref(x, 'libros')
        if v['fecha'] == v['creado'][:4]:  # Springer solo registra el año: el día es el del alta del DOI, que coincide con la salida
            v['fecha'] = v['creado']
        out.append({'id': v['doi'], **{k: v[k] for k in ('titulo', 'autores', 'editores', 'fecha', 'isbn', 'doi', 'url', 'resumen')}})
    return out


def completa_crossref(c, v):
    if len(v.get('resumen') or '') < 200 and not K.cuenta_ia(v['titulo']):
        v['resumen'] = resumen_abierto(v['doi'])
    return v


def lista_cambridge(c, todo):
    return [{'id': k, 'titulo': limpiar(t), 'url': absoluta(c['url'], u)} for u, k, t in re.findall(r'<h5>\s*<a href="(/core/elements/[\w%-]+/([0-9A-F]{32}))"[^>]*>(.*?)</a>', pagina(c['url']), re.S)]


def completa_cambridge(c, v):
    t = pagina(v['url'])
    m = lambda n: [html.unescape(x) for x in re.findall(rf'<meta\b[^>]*\bname="{n}"[^>]*\bcontent="([^"]*)"', t)]
    doi = doi_limpio((m('citation_doi') or [''])[0])
    if not doi:
        raise RuntimeError('la página del volumen no da su DOI: ha cambiado de forma')
    x = en_crossref(doi)
    return {**v, 'doi': doi, 'isbn': isbn13((m('citation_isbn') or [''])[0]), 'fecha': x.get('fecha') or (m('citation_online_date') or [''])[0].replace('/', '-'), 'autores': x.get('autores') or gente(m('citation_author')), 'editores': x.get('editores') or [], 'resumen': x.get('resumen') or presentacion(t)}


MES = {m: i + 1 for i, m in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}


def mes_ingles(x):
    m = re.search(r'\b([A-Z][a-z]{2})[a-z]*\.? (20\d\d)', x or '')
    return f'{m[2]}-{MES[m[1].lower()]:02d}' if m and m[1].lower() in MES else ''


def lista_ucpress(c, todo):
    return [{'id': k, 'titulo': re.sub(r'\s+([:,])', r'\1', limpiar(t)), 'url': f'https://www.ucpress.edu/books/{k}/paper', 'fecha': mes_ingles(f), 'autores': gente(x for x in re.findall(r'<span>([^<]{4,60})<span>', r))}
            for k, t, r, f in re.findall(r'<a class="a-link" href="/books/([\w-]+)/\w+"><h3[^>]*>(.*?)</h3>\s*</a>(.*?)<div class="text-neutral-70">([^<]*)</div>', pagina(c['url']), re.S)]


def completa_ucpress(c, v):
    t = pagina(v['url'])
    x = llano(t)
    isbn, f = isbn13((re.search(r'ISBN:\n(\d{13})', x) or [0, ''])[1]), mes_ingles((re.search(r'Publication Date:\n(.+)', x) or [0, ''])[1])
    if not isbn:
        raise RuntimeError('la página del volumen no da su ISBN: ha cambiado de forma')
    d = en_crossref(isbn=isbn)
    return {**v, 'isbn': isbn, 'doi': d.get('doi', ''), 'fecha': d.get('fecha') if d.get('fecha', '')[:7] == f else f or v['fecha'], 'resumen': presentacion(t)}


def lista_dykinson(c, todo):
    out, n = [], 1
    while n <= (8 if todo else 1):
        t = pagina(c['url'] + (f'page/{n}/' if n > 1 else ''))
        l = [{'id': u.rstrip('/').split('/')[-1], 'titulo': html.unescape(x), 'url': u} for x, u in re.findall(r'<h4 title="([^"]*)"[^>]*><a href="(https://www\.dykinson\.com/libros/[^"/]+/)"', t)]
        out += [x for x in l if x['id'] not in {y['id'] for y in out}]
        n += 1
        if f'page/{n}/' not in t:
            break
    return out


def completa_dykinson(c, v):
    t = pagina(v['url'])
    x = llano(t)
    doi, anio, isbn = doi_limpio((re.search(r'doi\.org/(10\.14679/\d+)', t) or [0, ''])[1]), (re.search(r'\nAño:?\s*\n\s*(20\d\d)', x) or [0, ''])[1], isbn13((re.search(r'\nISBN:?\s*\n\s*([\d-]{13,17})', x) or [0, v['id'].split('-')[-1]])[1])
    if not anio and not doi:
        raise RuntimeError('la ficha del volumen ha cambiado de forma')
    d = en_crossref(doi)
    aut = [limpiar(y) for y in re.findall(r'<a href="https://www\.dykinson\.com/autores/[^"]+"[^>]*>(.*?)</a>', t[t.find('<main'):t.find('Ver más libros de la colección')], re.S)]
    return {**v, 'doi': doi if d else '', 'isbn': isbn, 'fecha': d.get('fecha') if d.get('fecha', '')[:4] == anio else anio or d.get('fecha', ''), 'autores': d.get('autores') or ([] if d.get('editores') else gente(dict.fromkeys(aut))), 'editores': d.get('editores') or [], 'resumen': d.get('resumen') or presentacion(t)}


def lista_comares(c, todo):
    out = []
    for b in re.split(r'<li class="?book"?>', pagina(c['url']))[1:]:
        g = lambda k: limpiar((re.search(rf'class="?{k}"?[^>]*>(.*?)</(?:h4|p)>', b, re.S) or [0, ''])[1])
        u = re.search(r'href="?(/libro/([\w-]+)/)', b)
        if u and g('book-title'):
            ed, sub = bool(re.search(r'\((?:coord|dir|ed)', g('book-author'))), titular(g('book-list-subtitle'))  # quien coordina no figura como autor
            quien = gente(re.sub(r'\([^)]*\)', '', g('book-author')).split(', '), dos=True)
            out.append({'id': u[2], 'titulo': titular(g('book-title')) + (': ' + sub if sub else ''), 'url': absoluta(c['url'], u[1]), 'autores': [] if ed else quien, 'editores': quien if ed else []})
    return out


def completa_comares(c, v):
    t = pagina(v['url'])
    x = llano(t)
    f, isbn = re.search(r'Fecha publicación\n(\d\d)-(\d\d)-(\d{4})', x), isbn13((re.search(r'\nISBN\n([\d-]{13,17})', x) or [0, ''])[1])
    if not f or not isbn:
        raise RuntimeError('la ficha del volumen ha cambiado de forma')
    return {**v, 'isbn': isbn, 'fecha': f'{f[3]}-{f[2]}-{f[1]}', 'resumen': presentacion(t)}


def lista_mimesis(c, todo):
    return [{'id': k, 'titulo': limpiar(t) + (': ' + limpiar(s) if limpiar(s) else ''), 'url': absoluta(c['url'], '/libro/' + k)} for k, t, s in re.findall(r'<a href="/libro/(97\d{11})"><h3>(.*?)</h3></a>\s*(?:<p>(.*?)</p>)?', pagina(c['url']), re.S)]


def completa_mimesis(c, v):
    t = pagina(v['url'])
    x = next((y for y in re.findall(r'<script[^>]+ld\+json[^>]*>(.*?)</script>', t, re.S) if '"Book"' in y), '')
    g = lambda k: (re.search(rf'"{k}":\s*"([^"]*)"', x) or [0, ''])[1]
    if not g('datePublished'):
        raise RuntimeError('la ficha del volumen ha cambiado de forma')
    n = lambda k: gente(html.unescape(y.encode().decode('unicode_escape', 'ignore')) if '\\u' in y else html.unescape(y) for y in re.findall(r'"name":\s*"([^"]*)"', (re.search(rf'"{k}":\s*\[(.*?)\]', x, re.S) or [0, ''])[1]))
    return {**v, 'isbn': v['id'], 'fecha': g('datePublished')[:10], 'autores': n('author'), 'editores': n('editor'), 'resumen': presentacion(t)}


LISTA = {'crossref': lista_crossref, 'cambridge': lista_cambridge, 'ucpress': lista_ucpress, 'dykinson': lista_dykinson, 'comares': lista_comares, 'mimesis': lista_mimesis}
COMPLETA = {'crossref': completa_crossref, 'cambridge': completa_cambridge, 'ucpress': completa_ucpress, 'dykinson': completa_dykinson, 'comares': completa_comares, 'mimesis': completa_mimesis}


# ---------- qué es nuevo ----------
def trata_de_ia(v):
    """True si la nombra en el título o al menos dos veces en la presentación; False si hay presentación y no lo hace; None si no se puede saber."""
    r = v.get('resumen') or ''
    return True if K.cuenta_ia(v['titulo']) or K.cuenta_ia(r) > 1 else False if len(r) > 200 else None


def futura(f):
    return bool(f) and f > str(hoy())[:len(f)]


def corta(v, **mas):
    a = v.get('autores') or v.get('editores') or []
    quien = ' y '.join(', '.join([' '.join(reversed(x)) for x in a][:3]).rsplit(', ', 1)) if len(a) < 4 else ' '.join(reversed(a[0])) + f' y {len(a) - 1} más'
    return {k: w for k, w in {'id': v['id'], 't': v['titulo'], 'a': quien, 'f': v.get('fecha'), 'u': 'https://doi.org/' + v['doi'] if v.get('doi') else v['url'], 'isbn': v.get('isbn') and isbn13(v['isbn']), 'ia': trata_de_ia(v), **mas}.items() if w not in (None, '')}


def repasar(cid, lista, completa, dia):
    """Compara la lista de hoy con lo visto. Devuelve las piezas nuevas y deja preparado el estado."""
    c, e = FICHAS[cid], ESTADO.get(cid) or {}
    primera, vistos, vols, espera, piezas = not e, set(e.get('vistos') or []), list(e.get('vols') or []), {x['id']: x for x in e.get('espera') or []}, []
    for i, v in enumerate(lista):
        k = v['id']
        if k in vistos and not (k in espera and not futura(espera[k].get('f'))):
            continue
        if primera and i >= 24:  # del fondo antiguo solo se anota que ya estaba
            vistos.add(k)
            continue
        v = completa(c, v)
        vistos.add(k)
        if futura(v.get('fecha')):
            espera[k] = corta(v)
            continue
        espera.pop(k, None)
        if primera:
            if (v.get('fecha') or '')[:4] >= str(DESDE):
                vols.append(corta(v))
            continue
        ia, f = trata_de_ia(v), v.get('fecha') or ''
        reciente = not f or f >= str(dia - dt.timedelta(RECIENTE))[:len(f)]
        vols.append(corta(v, d=str(dia)))
        if ia is None:
            DUDAS.append({'titulo': v['titulo'], 'editorial': c['editorial'], 'isbn': isbn13(v.get('isbn')), 'url': vols[-1]['u'], 'motivo': f'Volumen nuevo de «{c["nombre"]}»: falta comprobar si trata de la IA'})
        elif ia and reciente:
            piezas.append({'titulo': v['titulo'], 'autores': v.get('autores') or [], 'editores': v.get('editores') or [], 'fuente': c['editorial'], 'editorial': c['editorial'], 'fecha': f, 'creado': str(dia), 'isbn': isbn13(v.get('isbn')), 'doi': v.get('doi') or '', 'url': vols[-1]['u'],
                           'claveurl': '' if v.get('doi') else 'isbn:' + isbn13(v.get('isbn')) if isbn13(v.get('isbn')) else '', 'idioma': K.lengua(v['titulo'], c['lenguas'][0]) or c['lenguas'][0], 'resumen': v.get('resumen') or '', 'apartado': 'libros', 'coleccion': cid, 'emisor': 'B'})
    vols.sort(key=lambda x: (x.get('f') or '')[:10].ljust(10), reverse=True)
    LEIDO[cid] = {'lectura': str(dia), 'vistos': sorted(vistos), 'vols': vols[:GUARDA], 'espera': sorted(espera.values(), key=lambda x: x.get('f') or '')}
    return piezas


def lector(cid):
    def f(d1, d2):
        c = FICHAS[cid]
        t = c['lector']['tipo']
        l = LISTA[t](c, cid not in ESTADO)
        if not l:
            raise RuntimeError('la página de la colección no enseña ningún volumen: ha cambiado de forma')
        return repasar(cid, l, COMPLETA[t], hoy())
    return f


def nombre_lector(cid):
    return FICHAS[cid]['nombre'] + ' (colección)'


def lectores():
    """Una lectura al día por colección. Si falla, se vuelve a intentar en la recogida siguiente."""
    return [(nombre_lector(i), lector(i)) for i in FICHAS if (ESTADO.get(i) or {}).get('lectura') != str(hoy())]


def guardar_estado():
    """Se llama cuando las piezas ya están archivadas. Si la recogida se corta antes, la próxima las vuelve a ver."""
    nuevo = {i: LEIDO.get(i) or ESTADO.get(i) for i in FICHAS if LEIDO.get(i) or ESTADO.get(i)}
    if nuevo != leer(RUTA, {}):
        guardar(RUTA, nuevo)


def para_redactar(p):
    """Lo que necesita quien escribe la reseña de un volumen de una colección vigilada."""
    c = FICHAS.get(p.get('coleccion'))
    return f'COLECCIÓN VIGILADA: {c["nombre"]}, {c["editorial"]}. Dirección: {c["direccion"]}. Publica: {c["publica"]} Garantías: {c["garantias"]} ' if c else ''


if __name__ == '__main__':
    arg = [a.lower() for a in sys.argv[1:] if not a.startswith('--')]
    for i, c in FICHAS.items():
        if (arg and not any(a in (c['nombre'] + ' ' + c['editorial']).lower() for a in arg)) or ('--base' in sys.argv and i in ESTADO):
            continue  # con --base no se tocan las que ya tienen punto de partida: se perderían sus novedades
        try:
            p = lector(i)(None, None)
            x = LEIDO[i]
            print(f'\n{c["nombre"]}: {len(x["vistos"])} volúmenes vistos, {len(x["vols"])} desde {DESDE}, {len(x["espera"])} anunciados, {len(p)} nuevos')
            for v in x['vols'][:6]:
                print('  ', v.get('f', 'sin fecha'), '| IA' if v.get('ia') else '|   ', '|', v['t'][:100], '|', v.get('a', ''), '|', v.get('isbn', ''), '|', v['u'])
            for v in x['espera']:
                print('   anunciado para', v.get('f'), '|', v['t'][:100])
        except RuntimeError as e:
            print(f'\n{c["nombre"]}\n  ERROR: {e}')
    if '--base' in sys.argv:
        guardar_estado()
        print('\nPunto de partida guardado.')
    else:
        print('\nNo se ha guardado nada.', DUDAS or '')
