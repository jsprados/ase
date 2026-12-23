#!/usr/bin/env python3
"""Pruebas de la lectura de revistas, sin conexión: la lista, las fichas, la lectura en su propia web y el aviso de las que callan.

  python3 pruebas/revistas.py
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'ingesta'))
import lectores as L  # noqa: E402
import recoger as R  # noqa: E402
import revistas as V  # noqa: E402

fallos = []
HOY = dt.date(2026, 12, 23)
leer = lambda r: json.loads((RAIZ / r).read_text(encoding='utf-8'))


def es(que, visto, esperado):
    if visto != esperado:
        fallos.append(f'{que}: se esperaba {esperado!r} y sale {visto!r}')


# 1. La lista y las fichas: un ISSN válido y único por revista, una ficha para cada una y enlaces seguros
def issn_bueno(x):
    if not re.fullmatch(r'\d{4}-\d{3}[\dX]', x):
        return False
    n = [10 if c == 'X' else int(c) for c in x.replace('-', '')]
    return sum(c * (8 - i) for i, c in enumerate(n)) % 11 == 0


lista, cat = L.FUENTES['revistas'], leer('datos/base/revistas.json')
es('ISSN mal escritos', [r['issn'] for r in lista if not issn_bueno(r['issn'])], [])
es('ISSN repetidos', len({r['issn'] for r in lista}), len(lista))
es('nombres repetidos', len({L.nombre_revista(r) for r in lista}), len(lista))
es('campos desconocidos en la lista', sorted({k for r in lista for k in r} - {'n', 'issn', 'plazo', 'oai', 'conjunto', 't', 'apellidos'}), [])
es('plazos raros', [r['n'] for r in lista if not 30 <= r.get('plazo', V.PLAZO) <= 600], [])
es('direcciones de lectura', [r['n'] for r in lista if r.get('oai') and not r['oai'].startswith('https://')], [])
es('revistas sin ficha', sorted({r['issn'] for r in lista} - {f['issn'] for f in cat['revistas']}), [])
es('fichas sin revista', sorted({f['issn'] for f in cat['revistas']} - {r['issn'] for r in lista}), [])
for f in cat['revistas']:
    enlaces = [f['url'], *(f.get('enlaces') or {}).values()]
    es(f'{f["issn"]}: enlaces', [u for u in enlaces if not u.startswith('https://')], [])
    if not (f.get('indice') or f.get('nota')):
        fallos.append(f'{f["issn"]}: sin medida y sin decir por qué')
    if f.get('indice') and not 0 <= f['indice'][0] <= f['indice'][1]:
        fallos.append(f'{f["issn"]}: medida imposible, {f["indice"]}')
    if not set(f['lenguas']) or [n for n in f.get('ambitos') or [] if n not in range(1, 13)]:
        fallos.append(f'{f["issn"]}: lenguas o ámbitos mal puestos')
    if f.get('comprobada'):
        es(f'{f["issn"]}: campos de una ficha comprobada', [c for c in ('editorial', 'pais', 'alcance', 'revision', 'acreditacion') if not f.get(c)], [])
        es(f'{f["issn"]}: pruebas de una ficha comprobada', sorted(f.get('enlaces') or {}), ['acreditacion', 'alcance', 'revision'])


# 1 bis. Lo que la dirección añade en la pestaña Fuentes se lee desde el día siguiente, sin repetir lo que ya estaba
FILAS = [['Nombre', 'Tipo', 'Bloque', 'URL de seguimiento', 'ISSN', 'ID OpenAlex', 'Estado de verificación'], ['Nueva', 'Revista', '', 'https://ejemplo.org', '1234-5679', '', ''], ['Big Data & Society', 'Revista', '', '', '2053-9517', '', ''],
         ['Comunicar', 'Revista', '', '', '1134-3478', '', ''], ['ACM CHI', 'Congreso', '', 'https://chi.acm.org/', '', '', 'Pendiente'], ['Corta', 'Revista']]
C = L.con_la_hoja(lista, FILAS)
es('solo se suma la nueva', [C[i] for i in C if i not in {r['issn'] for r in lista}], [{'n': 'Nueva', 'issn': '1234-5679', 'url': 'https://ejemplo.org'}])
es('sin la hoja vale la lista', [len(L.con_la_hoja(lista, x)) for x in (None, [], [['Otra', 'cosa'], ['a', 'b']])], [len(lista)] * 3)


# 2. Una ficha de OAI-PMH: título y resumen en la lengua del artículo, DOI, fecha, volumen y autoría
def registro(**k):
    d = {'datestamp': '2026-12-20', 'titulos': [('es', 'Algoritmos y prensa local'), ('en', 'Algorithms and the local press')], 'autores': ['PÉREZ GIL, Ana; Universidad de Ejemplo', 'Luis Marín Soto'], 'fecha': '2026-12-18', 'tipo': 'info:eu-repo/semantics/article',
         'lengua': 'spa', 'ids': ['https://ejemplo.org/index.php/r/article/view/77', '10.1234/r.77'], 'fuente': 'Revista de Ejemplo; Vol. 12 Núm. 3 (2026); 45-61', 'resumen': [('es', 'El uso de algoritmos en las redacciones. ' * 6), ('en', 'The use of algorithms in newsrooms. ' * 6)]} | k
    c = lambda n, l: ''.join(f'<dc:{n} xml:lang="{g}-XX">{t}</dc:{n}>' if g else f'<dc:{n}>{t}</dc:{n}>' for g, t in l)
    s = lambda l: [('', t) for t in l]
    return f'''<record><header><identifier>oai:ejemplo:77</identifier><datestamp>{d["datestamp"]}T10:00:00Z</datestamp></header><metadata><oai_dc:dc>{c("title", d["titulos"])}{c("creator", s(d["autores"]))}{c("description", d["resumen"])}{c("publisher", s(["Editorial Ejemplo"]))}{c("date", s([d["fecha"]]))}{c("type", s([d["tipo"]]))}{c("identifier", s(d["ids"]))}{c("source", s([d["fuente"]]))}{c("language", s([d["lengua"]]))}{c("rights", s(["https://creativecommons.org/licenses/by/4.0"]))}</oai_dc:dc></metadata></record>'''


REV = {'n': 'Revista de Ejemplo (REJ)', 'issn': '2748-5625', 'oai': 'https://ejemplo.org/oai', 'plazo': 60}
p = L.obra_oai(registro(), REV, HOY)
es('artículo leído en su web', {k: p[k] for k in ('titulo', 'autores', 'fuente', 'revista', 'fecha', 'creado', 'idioma', 'doi', 'url', 'vol', 'num', 'pag', 'abierto', 'lista', 'apartado')},
   {'titulo': 'Algoritmos y prensa local', 'autores': [['Pérez Gil', 'Ana'], ['Soto', 'Luis Marín']], 'fuente': 'Revista de Ejemplo', 'revista': '2748-5625', 'fecha': '2026-12-18', 'creado': '2026-12-20', 'idioma': 'es', 'doi': '10.1234/r.77', 'url': 'https://ejemplo.org/index.php/r/article/view/77', 'vol': '12', 'num': '3', 'pag': '45-61', 'abierto': True, 'lista': True, 'apartado': 'articulos'})
es('resumen en la lengua del artículo', p['resumen'][:24], 'El uso de algoritmos en ')
es('dos apellidos', L.obra_oai(registro(autores=['Luis Marín Soto', 'Ana B. Gil']), {**REV, 'apellidos': 2}, HOY)['autores'], [['Marín Soto', 'Luis'], ['Gil', 'Ana B.']])
es('artículo en inglés', L.obra_oai(registro(lengua='eng'), REV, HOY)['titulo'], 'Algorithms and the local press')
es('no revisado por pares', L.obra_oai(registro(tipo='info:eu-repo/semantics/article. Non-peer-reviewed article'), REV, HOY), None)
es('corrección de algo antiguo', L.obra_oai(registro(fecha='2025-03-01'), REV, HOY), None)
es('fecha sin el día', L.obra_oai(registro(fecha='2026'), REV, HOY), None)
es('todavía por publicar', L.obra_oai(registro(fecha='2027-02-01'), REV, HOY), None)


# 3. Las páginas del servicio se siguen hasta el final; que no haya nada nuevo no es un error y que responda otra cosa, sí
def servir(*paginas):
    cola = list(paginas)
    L.pedir = lambda u, **k: (pedidas.append(u), cola.pop(0).encode())[1]


pedidas, de_verdad = [], L.pedir
servir('<OAI-PMH>' + registro() + '<resumptionToken cursor="0">a&amp;b</resumptionToken></OAI-PMH>', '<OAI-PMH>' + registro(ids=['https://ejemplo.org/2', '10.1234/r.78']) + '<resumptionToken></resumptionToken></OAI-PMH>')
es('dos páginas', [x['doi'] for x in L.revista_oai({**REV, 'conjunto': 'journals:ej'}, dt.date(2026, 12, 13), HOY)], ['10.1234/r.77', '10.1234/r.78'])
es('petición inicial', all(x in pedidas[0] for x in ('verb=ListRecords', 'from=2026-12-13', 'set=journals')), True)
es('petición siguiente', 'resumptionToken=a%26b' in pedidas[1] and 'metadataPrefix' not in pedidas[1], True)
servir('<OAI-PMH><error code="noRecordsMatch">Nada</error></OAI-PMH>')
es('sin novedades', L.revista_oai(REV, HOY, HOY), [])
for que, cuerpo in (('página en lugar del servicio', '<!DOCTYPE html><html></html>'), ('error del servicio', '<OAI-PMH><error code="badArgument">Fecha mal puesta</error></OAI-PMH>')):
    servir(cuerpo)
    try:
        L.revista_oai(REV, HOY, HOY)
        fallos.append(f'{que}: se ha dado por buena')
    except RuntimeError:
        pass
L.pedir = de_verdad

# 4. Crossref: la fecha buena es la de publicación en línea, no la del volumen anual
x = {'DOI': '10.1177/1', 'title': ['A title'], 'container-title': ['Big Data & Society'], 'ISSN': ['2053-9517'], 'published': {'date-parts': [[2026, 1]]}, 'published-online': {'date-parts': [[2026, 12, 15]]}, 'created': {'date-time': '2026-12-16T00:00:00Z'}, 'author': [{'family': 'Gil', 'given': 'Ana'}]}
es('fecha en línea', L._crossref(x, 'articulos')['fecha'], '2026-12-15')

# 5. El aviso de las que callan: cuenta el último artículo, trate o no de la IA, y no se deja engañar por registros atrasados
V.ESTADO.clear()
V.REVISTAS = [REV, {'n': 'Anales', 'issn': '1139-5737'}]
V.anotar([{'revista': '2748-5625', 'fecha': '2026-10-01', 'creado': '2026-10-03'}, {'revista': '2748-5625', 'fecha': '2026-10-20', 'creado': '2026-12-01', 'oai': True}, {'revista': '1139-5737', 'fecha': '2019-01-01', 'creado': '2026-12-20'}, {'revista': '1139-5737', 'fecha': '2026-08', 'creado': '2026-08-02'}, {'fecha': '2026-12-20', 'creado': '2026-12-20'}], HOY)
es('último artículo', V.ESTADO, {'2748-5625': {'ultimo': '2026-10-20', 'via': 'web'}, '1139-5737': {'ultimo': '2026-08-02', 'via': 'crossref'}})
es('calla', [V.dias_callada(r, HOY) for r in V.REVISTAS], [64, 0])
es('en plazo', V.dias_callada(REV, dt.date(2026, 12, 19)), 0)
preguntas = []
V.preguntar = lambda r, d: (preguntas.append(r['issn']), ('2026-12-10', 'web'))[1]
V.repasar(HOY)
es('se pregunta solo por la que calla', preguntas, ['2748-5625'])
es('y deja de callar', (V.ESTADO['2748-5625'], V.dias_callada(REV, HOY)), ({'ultimo': '2026-12-10', 'via': 'web', 'repaso': '2026-12-23'}, 0))
V.preguntar = lambda r, d: preguntas.append(r['issn'])
V.repasar(dt.date(2027, 3, 1))
V.repasar(dt.date(2027, 3, 4))
es('una vez por semana, primero la que más lleva sin preguntar', preguntas[1:], ['1139-5737', '2748-5625'])


# 6. La criba: el criterio se aplica sobre el resumen, nunca solo sobre el título. Si el título no nombra la IA, el resumen debe insistir en ella
def criba(titulo, resumen, **k):
    p = {'titulo': titulo, 'resumen': resumen, 'apartado': 'articulos', 'fuente': 'Revista de Ejemplo', 'idioma': 'es', 'fecha': '2026-12-18', 'creado': '2026-12-20', 'lista': True, 'autores': [['Pérez', 'Ana']], 'url': 'https://ejemplo.org/1', 'doi': '10.1234/1'} | k
    R.valorar(p, {})
    return R.cribar(p)


LARGO = 'Este trabajo estudia cómo se organizan las redacciones de los medios locales y qué cambios perciben sus periodistas en la calidad del empleo. ' * 3
es('IA en el título y en el resumen', criba('Inteligencia artificial en las redacciones locales', LARGO + 'La inteligencia artificial aparece como amenaza.'), '')
es('IA solo en el título', criba('Inteligencia artificial en las redacciones locales', LARGO), 'la IA no es central')
es('IA de pasada', criba('El empleo en las redacciones locales', LARGO + 'También se menciona la inteligencia artificial.'), 'la IA no es central')
es('resumen que insiste', criba('El empleo en las redacciones locales', LARGO + 'La inteligencia artificial y los algoritmos cambian el trabajo de los periodistas. La inteligencia artificial decide qué se cubre.'), '')
es('editorial de la revista', criba('Inteligencia artificial y periodismo: editorial', LARGO), 'paratexto')

if fallos:
    print('\n'.join('FALLO ' + x for x in fallos))
    sys.exit(1)
print(f'Revistas: {len(lista)} en la lista, {sum(1 for r in lista if r.get("oai"))} leídas en su web, y vigilancia correcta.')
