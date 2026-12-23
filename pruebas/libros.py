#!/usr/bin/env python3
"""Pruebas de la vigilancia de libros, sin conexión: colecciones, catálogos y fichas comprobadas.

  python3 pruebas/libros.py
"""
import contextlib
import datetime as dt
import io
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'ingesta'))
import catalogos as T  # noqa: E402
import clasificar as K  # noqa: E402
import colecciones as C  # noqa: E402
import comun  # noqa: E402
import comprobados as FB  # noqa: E402
import recoger as R  # noqa: E402
from comun import isbn13  # noqa: E402

fallos = []
CID = 'ia-juridica'


def es(que, visto, esperado):
    if visto != esperado:
        fallos.append(f'{que}: se esperaba {esperado!r} y sale {visto!r}')


def dia(a, m, d):
    """Fija el día de hoy en los dos módulos."""
    x = dt.date(a, m, d)
    C.hoy = T.hoy = lambda: x
    return x


def vol(k, titulo, fecha, resumen='', isbn='9788413699752'):
    return {'id': k, 'titulo': titulo, 'url': f'https://ejemplo.org/{k}', 'fecha': fecha, 'resumen': resumen, 'isbn': isbn, 'autores': [['Pérez', 'Ana']]}


def lee(l, x):
    """Una lectura completa: se compara y se guarda, como hace la recogida."""
    p = C.repasar(CID, l, lambda c, v: v, x)
    C.ESTADO[CID] = C.LEIDO.pop(CID)
    return p


# 1. Colecciones: la primera lectura es el punto de partida y no anuncia nada, ni siquiera lo reciente
H = dia(2027, 3, 1)
C.ESTADO.clear()
A, B, F = vol('a', 'Inteligencia artificial y derecho', '2027-02-20'), vol('b', 'Fiscalidad local', '2026-05'), vol('f', 'Robots e inteligencia artificial', '2027-04-15')
es('primera lectura', lee([F, A, B], H), [])
es('lo publicado se lista', [v['id'] for v in C.ESTADO[CID]['vols']], ['a', 'b'])
es('lo anunciado espera', [v['id'] for v in C.ESTADO[CID]['espera']], ['f'])

# 2. Un volumen nuevo sobre IA entra en el archivo; si no trata de la IA, solo se anota; si no se sabe, queda como duda
N = vol('n', 'Jueces y algoritmos', '2027-03')
p = lee([N, F, A, B], H)
es('volumen nuevo', [(x['titulo'], x['coleccion'], x['claveurl'], x['apartado']) for x in p], [('Jueces y algoritmos', CID, 'isbn:9788413699752', 'libros')])
es('sin cambios no hay nada', lee([N, F, A, B], H), [])
es('no trata de la IA', lee([vol('o', 'Derecho concursal', '2027-03-01', 'Una exposición del concurso de acreedores. ' * 8), N, F, A, B], H), [])
es('queda anotado que no trata', next(v for v in C.ESTADO[CID]['vols'] if v['id'] == 'o')['ia'], False)
C.DUDAS.clear()
es('sin presentación no se decide', lee([vol('q', 'El jurista del futuro', '2027-03-01'), N, F, A, B], H), [])
es('la duda se apunta', [x['titulo'] for x in C.DUDAS], ['El jurista del futuro'])
es('la presentación basta', len(lee([vol('r', 'El jurista del futuro, II', '2027-03-01', 'La inteligencia artificial cambia el oficio. Los algoritmos entran en los juzgados. ' * 4), N, F, A, B], H)), 1)
es('nombres a la española', C.gente(['Pedro Ángel Colao Marín', 'José Ortega y Gasset', 'Luis de la Torre', 'Pérez, Ana'], dos=True), [['Colao Marín', 'Pedro Ángel'], ['Ortega y Gasset', 'José'], ['de la Torre', 'Luis'], ['Pérez', 'Ana']])
es('la nota biográfica no cuenta como presentación', C.presentacion('<p>' + 'Ana Pérez es catedrática de Derecho y experta en inteligencia artificial y algoritmos. ' * 3 + '</p>'), '')
es('un volumen antiguo que aparece tarde no es noticia', lee([vol('v', 'Algoritmos y fisco', '2024-05-01'), N, F, A, B], H), [])

# 3. Lo anunciado sale cuando llega su fecha, y no antes
es('todavía no', lee([N, F, A, B], dia(2027, 4, 14)), [])
p = lee([N, F, A, B], dia(2027, 4, 15))
es('sale en su fecha', [x['titulo'] for x in p], ['Robots e inteligencia artificial'])
es('deja de estar anunciado', C.ESTADO[CID]['espera'], [])

# 4. Catálogos: punto de partida por consulta, reparto por turnos y olvido de lo antiguo
dia(2027, 3, 1)
m = {'consultas': {}, 'vistos': {}}
es('primera consulta', T.nuevos(m, 'uno', {'1': '2027', '2': '2027'}), [])
es('segunda vez', T.nuevos(m, 'uno', {'1': '2027', '2': '2027', '3': '2027'}), ['3'])
es('otra consulta empieza de cero', T.nuevos(m, 'dos', {'3': '2027', '4': '2027'}), [])
es('turnos', T.turno({'consultas': {'a': '2027-03-01', 'b': '2027-02-01'}}, ['a', 'b', 'c'], 2), ['c', 'b'])
T.cerrar('prueba', {'consultas': {}, 'vistos': {'viejo': '2023', 'nuevo': '2027', 'sin año': ''}})
es('se olvida lo antiguo', sorted(T.LEIDO.pop('prueba')['vistos']), ['nuevo', 'sin año'])
L = lambda t, e='Mimesis', **k: T.libro('SBN', t, e, 'https://ejemplo.org/x', fecha='2027', isbn='9791222336763', **k)
es('un libro sin DOI se identifica por su ISBN', L('Algoritmi e potere')['claveurl'], 'isbn:9791222336763')
es('autoedición', L('Algoritmi e potere', 'Youcanprint'), None)
es('manual de uso', L('KI im Alltag: Leitfaden für Einsteiger'), None)
es('sin IA en el título', L('Storia del diritto'), None)
T.DUDAS.clear()
es('fechado en un año que no ha llegado', T.salida([{**L('Algoritmi e potere'), 'fecha': '2028'}, {**L('Algoritmi per i fluidi'), 'fecha': '2028'}, {**L('Algoritmi e potere', 'Edizioni Pinco'), 'fecha': '2028'}]), [])
es('queda como duda solo lo que entraría si se supiera la fecha', [(x['titulo'], x['editorial']) for x in T.DUDAS], [('Algoritmi e potere', 'Mimesis')])
MARC = '''<r xmlns:m="http://www.loc.gov/MARC21/slim"><numberOfRecords>1</numberOfRecords><m:record><m:controlfield tag="001">77</m:controlfield><m:controlfield tag="008">270201s2027    gw ||||| |||| 00||||ger  </m:controlfield>
<m:datafield tag="020"><m:subfield code="a">978-3-518-12871-8</m:subfield></m:datafield><m:datafield tag="245"><m:subfield code="a">\u0098Der\u009c KI-Staat :</m:subfield><m:subfield code="b">Demokratie und Macht</m:subfield></m:datafield>
<m:datafield tag="264"><m:subfield code="b">Suhrkamp,</m:subfield></m:datafield><m:datafield tag="700"><m:subfield code="a">Muster, Eva</m:subfield><m:subfield code="4">edt</m:subfield></m:datafield></m:record></r>'''
n, l = T.leer_marc(MARC)
p = T.ficha_marc('Biblioteca Nacional de Alemania', l[0], 'https://d-nb.info/77')
es('ficha MARC', (n, p['titulo'], p['editorial'], p['editores'], p['fecha'], p['isbn']), (1, 'Der KI-Staat: Demokratie und Macht', 'Suhrkamp', [['Muster', 'Eva']], '2027', '9783518128718'))
es('apellidos con fechas', T.nombre('Pagallo, Ugo <1956-    >'), ['Pagallo', 'Ugo'])
es('serie metida en el subtítulo', T.titulo_limpio('KI und Demokratie', '(Was bedeutet das alles?) – Wie Macht entsteht – 14789'), 'KI und Demokratie: Wie Macht entsteht')
es('editorial con nombre de pila', L('KI und Demokratie', 'Reclam, Philipp')['editorial'], 'Reclam')
es('nombre de una institución', [T.institucion(x) for x in ('UNIVERSIDAD DE LAS PALMAS', 'EDITORIAL UOC', 'UNIVERSITAT JAUME I', 'UNIVERSIDAD DE CASTILLA-LA MANCHA', 'Mimesis')], ['Universidad de Las Palmas', 'Editorial UOC', 'Universitat Jaume I', 'Universidad de Castilla-La Mancha', 'Mimesis'])
es('artículo italiano', T.titulo_limpio("L' era del prompt", 'società ed educazione'), "L'era del prompt: società ed educazione")
m = T.leer_marc('<r xmlns="http://www.loc.gov/MARC21/slim"><numberOfRecords>1</numberOfRecords><record><controlfield tag="001">99</controlfield><controlfield tag="008">250101s2025    sz</controlfield><datafield tag="245"><subfield code="a">&lt;&lt;La&gt;&gt; IA en España</subfield><subfield code="b">una propuesta</subfield></datafield></record></r>')[1][0]
es('artículo entre marcas, como lo dan las bibliotecas suizas', T.datos_marc(m)['titulo'], 'La IA en España: una propuesta')
es('sin editorial no entra en el archivo', T.ficha_marc('swisscovery', m, 'https://ejemplo.org'), None)

# 5. Criba de los libros que llegan de un catálogo
def criba(t, ed, lengua='it', **k):
    p = {'titulo': t, 'editorial': ed, 'fuente': ed, 'fecha': str(R.hoy())[:4], 'creado': str(R.hoy()), 'idioma': lengua, 'apartado': 'libros', 'url': 'https://ejemplo.org/x', 'catalogo': 'SBN', **k}
    R.valorar(p, {})
    return R.cribar(p)


es('editorial académica y tema social', criba('Algoritmi, lavoro e disuguaglianze', 'Il Mulino'), '')
es('la sociedad en general también entra', criba('Intelligenza artificiale e società', 'Carocci'), '')
es('editorial desconocida en una biblioteca nacional', criba('Algoritmi, lavoro e disuguaglianze', 'Edizioni Pinco'), 'editorial fuera de la lista')
es('UNEbook solo tiene editoriales universitarias', criba('Algoritmos, trabajo y desigualdad', 'Universidad de Ejemplo', 'es', catalogo='UNEbook'), '')
es('sin dimensión social', criba('Algoritmi per la meccanica dei fluidi', 'Il Mulino'), 'la IA no es central')
for t in ('Algorithmen im Alltag', 'Algorismes i drets', 'La inteŀligència artificial', 'Intelligenze artificiali', 'Der KI-Staat'):
    es(f'se reconoce la IA en «{t}»', K.cuenta_ia(t), 1)
for t, dice, sale in (("L'algoritmo sovrano", 'it', 'it'), ("L'intelligenza che resta umana: governare l'AI senza perdere il controllo", '', 'it'), ("Quand l'algorithme décide : l'État, l'IA et nous", '', 'fr'), ("L'ètica de l'algorisme", '', 'ca'), ('Inteligencia artificial y trabajo en la universidad', 'en', 'es')):
    es(f'lengua de «{t}»', K.lengua(t, dice), sale)
hace = lambda n: str(R.hoy() - dt.timedelta(n))
es('un libro de hace ocho meses entra', criba('Algoritmi, lavoro e disuguaglianze', 'Il Mulino', fecha=hace(240)), '')
es('uno de hace catorce, no', criba('Algoritmi, lavoro e disuguaglianze', 'Il Mulino', fecha=hace(430)), 'publicada hace meses')
es('ISBN de diez cifras', isbn13('0-262-03384-4'), '9780262033848')
es('ISBN con el dígito mal', isbn13('9788835178348'), '')

# 6. El catálogo está completo, y cada colección tiene quien la lea
for c in C.CATALOGO['colecciones']:
    q = c['id']
    falta = [k for k in ('nombre', 'editorial', 'direccion', 'lenguas', 'url', 'centralidad', 'publica', 'garantias', 'garantias_url', 'cuota', 'cuota_como', 'ambitos', 'cadencia', 'lector') if not c.get(k)]
    if falta:
        fallos.append(f'{q}: faltan {falta}')
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', q) or c['centralidad'] not in ('nuclear', 'linea') or c['cadencia'] not in ('trimestral', 'semestral') or c['cuota'][0] > c['cuota'][1]:
        fallos.append(f'{q}: identificador, centralidad, cadencia o proporción no válidos')
    if c['lector']['tipo'] not in C.LISTA or c['lector']['tipo'] not in C.COMPLETA or (c['lector']['tipo'] == 'crossref' and not re.fullmatch(r'\d{4}-\d{3}[\dX]', c['lector'].get('issn', ''))):
        fallos.append(f'{q}: no hay lector para esa colección')
for x in C.CATALOGO['colecciones'] + C.CATALOGO['obras']:
    q = x['id']
    if not set(x['ambitos']) <= set(range(1, 13)) or not set(x.get('lenguas') or [x.get('idioma')]) <= {'es', 'en', 'pt', 'fr', 'it', 'de', 'ca', 'gl', 'eu'}:
        fallos.append(f'{q}: ámbitos o lenguas fuera de la taxonomía')
    if any(not str(u).startswith('https://') for u in [x['url'], x.get('garantia_url') or 'https://', *(x.get('garantias_url') or []), *(r[1] for r in x.get('registros') or [])]):
        fallos.append(f'{q}: hay un enlace que no es https')
    if re.search(r'[—–]|[\w.+-]+@[\w-]+\.\w+', ' '.join(str(v) for v in x.values())):
        fallos.append(f'{q}: hay una raya larga o un correo electrónico')
for o in C.CATALOGO['obras']:
    fallos += [f'{o["id"]}: {x}' for x in FB.validar(o) + ([] if o['id'] == o['isbn'][0] and o['anio'] == int(o['fecha'][:4]) else ['identificador o año que no salen de la ficha'])]
# 7. Las fichas nuevas de libros comprobados: qué se rechaza, qué fila sale para la hoja y cómo se cita
O = {'titulo': 'Der KI-Staat: Demokratie und Macht', 'clase': 'volumen colectivo', 'editores': [['Muster', 'Eva Maria'], ['Prado', 'Jean-Luc de']], 'fecha': '2026-10', 'editorial': 'Suhrkamp', 'isbn': ['9783518128718'], 'url': 'https://ejemplo.org/ki', 'trata': 'Examina cómo la administración usa sistemas automáticos para decidir y qué les queda a los tribunales. Trata la rendición de cuentas y el papel de los partidos.',
     'rigor': 'R2', 'garantia': 'editorial académica', 'registros': [['Biblioteca Nacional de Alemania', 'https://d-nb.info/77']], 'ambitos': [3, 10], 'escala': 'ue', 'emisor': 'B', 'estatuto': ['d'], 'idioma': 'de', 'abierto': False, 'comprobada': '2026-12-30', 'anio': 2026}
es('ficha correcta', FB.validar(O), [])
for cambio in ({'isbn': ['9783518128719']}, {'rigor': 'R1'}, {'trata': 'Corta.'}, {'ambitos': [13]}, {'escala': 'otro'}, {'fecha': '2999'}, {'registros': []}, {'editorial': 'Kindle Direct'}, {'licencia': 'CC BY 4.0'}, {'url': 'http://ejemplo.org'}, {'autores': [['Muster', 'Eva']]}, {'garantia': 'editorial académica — según su web'}, {'registros': [['Biblioteca', 'https://ejemplo.org/otra']]}, {'registros': [['UNEbook', 'https://unebook.es/x']]}):
    es(f'se rechaza {cambio}', len(FB.validar({**O, **cambio})), 1)
es('repetida por ISBN', FB.repetida(O, [{'titulo': 'Otro título', 'isbn': ['978-3-518-12871-8']}]), 'Otro título')
es('no repetida', FB.repetida(O, [{'titulo': 'Otro título', 'isbn': ['9791222336763']}]), '')
f = FB.fila(O)
es('una celda por columna', len(f), len(FB.COLUMNAS))
es('la columna Validación va vacía', dict(zip(FB.COLUMNAS, f))['Validación'], '')
es('siempre pendiente de la dirección', dict(zip(FB.COLUMNAS, f))['Estado web'], 'Pendiente de validar')
es('referencia', FB.apa(O), 'Muster, E. M., & Prado, J.-L. de (Eds.). (2026). Der KI-Staat: Demokratie und Macht. Suhrkamp.')
es('referencia de una sola autora', FB.apa({**O, 'editores': None, 'autores': [['Muster', 'Eva']], 'titulo': '¿Quién decide?', 'doi': '10.1/x'}), 'Muster, E. (2026). ¿Quién decide? Suhrkamp. https://doi.org/10.1/x')
es('subtítulo tras punto y libro en abierto sin DOI', FB.apa({**O, 'titulo': 'Algoritmi e potere. Una ricerca', 'abierto': True, 'editores': [['Rossi', 'Ada']]}), 'Rossi, A. (Ed.). (2026). Algoritmi e potere: Una ricerca. Suhrkamp. https://ejemplo.org/ki')
# 8. Los registros de un ISBN: qué dice cada catálogo, que un fallo no tape a los demás y que un ISBN de otro libro se detecte
def sin_linea(i):
    raise RuntimeError('503 de ejemplo.org')


FB.SITIOS = {'Crossref': lambda i: iter([('Der KI-Staat: Demokratie und Macht', [['Muster', 'Eva']], 'Suhrkamp', '2026', 'https://ejemplo.org/1')]), 'SBN': lambda i: iter([]), 'DNB': sin_linea}
hay, mal = FB.registros('9783518128718')
es('cada catálogo por separado', ({k: len(v) for k, v in hay.items()}, mal), ({'Crossref': 1, 'SBN': 0}, {'DNB': '503 de ejemplo.org'}))
with contextlib.redirect_stdout(io.StringIO()) as s:
    es('el ISBN es de este libro', FB.preguntar([O]), 0)
    es('el ISBN es de otro libro', FB.preguntar([{**O, 'titulo': 'Algoritmi e potere. Una ricerca'}]), 1)
    FB.SITIOS = {'SBN': lambda i: iter([])}
    es('no estar en estos catálogos es un aviso, no un fallo', FB.preguntar([O]), 0)
es('lo que se cuenta de cada una', [x.split()[0] for x in s.getvalue().split('\n')[1::3] if x][:1] + ['FALLO' in s.getvalue(), 'AVISO' in s.getvalue()], ['Lo', True, True])
es('mismo libro con el título abreviado', FB.parecido('Künstliche Intelligenz', 'Künstliche Intelligenz, Demokratie und Privatheit'), True)
es('libros distintos que solo comparten el tema', FB.parecido('Inteligencia artificial y derecho', 'Inteligencia artificial y educación'), False)
es('libros distintos cuando uno no tiene palabras propias', FB.parecido('Intelligence artificielle et société', 'Intelligence artificielle, culture et médias'), False)
es('tildes mal codificadas en un catálogo', T.texto_marc('Desafios E\u00cc\u0081ticos da Intelige\u00cc\u0082ncia'), 'Desafios Éticos da Inteligência')
es('tildes bien codificadas', T.texto_marc('Desafíos éticos de la <<La>> señal'), 'Desafíos éticos de la La señal')
# 9. El tope de tiempo: pasado, una petición falla en el acto; sin tope, no estorba
comun.tope(-1)
try:
    comun.pedir('https://ejemplo.org/')
    fallos.append('el tope de tiempo no corta las peticiones')
except RuntimeError as e:
    es('por qué falla', 'se acabó el tiempo' in str(e), True)
comun.tope(0)
es('sin tope', comun._queda() > 9000, True)
if len({i for o in C.CATALOGO['obras'] for i in o['isbn']}) != sum(len(o['isbn']) for o in C.CATALOGO['obras']):
    fallos.append('hay un ISBN en dos libros comprobados')

if fallos:
    print('\n'.join('FALLO ' + x for x in fallos))
    sys.exit(1)
print(f'Libros: {len(C.FICHAS)} colecciones, {len(C.CATALOGO["obras"])} libros comprobados y vigilancia correcta.')
