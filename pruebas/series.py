#!/usr/bin/env python3
"""Pruebas de la vigilancia de series, sin conexión: qué genera una pieza, qué solo se anota y qué se deja para luego.

  python3 pruebas/series.py
"""
import datetime as dt
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'ingesta'))
import series as S  # noqa: E402

fallos = []
D = dt.date(2027, 3, 1)


def es(que, visto, esperado):
    if visto != esperado:
        fallos.append(f'{que}: se esperaba {esperado!r} y sale {visto!r}')


def pasa(sid, x, dia):
    """Una lectura completa: se anota y se guarda, como hace la recogida."""
    p = S.anotar(sid, x, dia)
    if sid in S.LEIDO:
        S.ESTADO[sid] = S.LEIDO.pop(sid)
    return p


def lectura(marca, fecha='2027-02-20', **k):
    return {'marca': marca, 'edicion': marca, 'fecha': fecha, 'url': 'https://ejemplo.org/', 'ia': True, 'titulo': f'Sale la edición {marca}', **k}


# 1. Primera lectura: lo antiguo se anota sin anunciarlo; lo reciente sí se anuncia
S.ESTADO.clear()
es('primera lectura, edición antigua', pasa('dnr-espana', lectura('2026', '2026-06-16'), D), None)
es('la línea de base no lleva texto', 'texto' in S.ESTADO['dnr-espana']['cambios'][0], False)
p = pasa('tic-governo', lectura('2027'), D)
es('primera lectura, edición reciente', p and p['titulo'], 'Sale la edición 2027')
es('la clave identifica la serie', p and p['claveurl'], 'serie:tic-governo:2027-2027')

# 2. Sin cambios no pasa nada, y si el lector no ve cambios devuelve None
es('misma marca', pasa('tic-governo', lectura('2027'), D), None)
es('un solo cambio anotado', len(S.ESTADO['tic-governo']['cambios']), 1)
es('lector sin novedad', S.anotar('tic-governo', None, D), None)

# 3. Edición nueva sin comprobar si trata de la IA: se anota y no sale. Cuando se comprueba, sale
es('edición sin comprobar', pasa('dnr-espana', lectura('2027', ia=None), D), None)
es('el aviso lo dice', 'Falta comprobar' in S.ESTADO['dnr-espana']['cambios'][-1]['texto'], True)
p = pasa('dnr-espana', lectura('2027'), D + dt.timedelta(2))
es('edición comprobada después', p and p['serie'], 'dnr-espana')
es('lo que no trata de la IA no sale', pasa('data-center-bombs', lectura('v2', ia=False), D), None)
es('lo que un lector calla no sale', pasa('cnj-judicial', lectura('2024, 4 informes', calla=True), D), None)

# 4. Registros que cambian a menudo: el recuento se guarda al momento y se anuncia pasada la pausa, con lo acumulado
def registro(ia, resto, alto):
    def pedir_json(url, **k):
        if 'views' in url:
            return {'rowsUpdatedAt': 1803859200}
        return [{'tipus_sistema': "Sistema d'IA", 'nivell_de_risc': 'Risc alt', 'n': str(alto)}, {'tipus_sistema': "Sistema d'IA", 'nivell_de_risc': 'Risc limitat', 'n': str(ia - alto)}, {'tipus_sistema': 'Algorisme determinista', 'nivell_de_risc': 'Risc alt', 'n': str(resto)}]
    S.pedir_json = pedir_json
    return S.cataluna(S.ESTADO.get('registro-cataluna') or {})


p = pasa('registro-cataluna', registro(33, 4, 4), D)
es('primer recuento', p and p['titulo'], 'El registro catalán de algoritmos recoge 33 sistemas de IA, 4 de ellos de riesgo alto')
es('un algoritmo sin IA y de riesgo alto no cuenta como IA', S.ESTADO['registro-cataluna']['n'], [[33, 'sistemas de IA'], [4, 'algoritmos sin IA'], [4, 'sistemas de IA de riesgo alto']])
es('cambio dentro de la pausa', pasa('registro-cataluna', registro(34, 4, 4), D + dt.timedelta(2)), None)
es('el recuento sí se guarda', S.ESTADO['registro-cataluna']['n'][0][0], 34)
p = pasa('registro-cataluna', registro(36, 4, 4), D + dt.timedelta(S.PAUSA))
es('pasada la pausa', p and p['titulo'], 'El registro catalán de algoritmos pasa de 33 a 36 sistemas de IA')
p = pasa('registro-cataluna', registro(36, 6, 4), D + dt.timedelta(2 * S.PAUSA))
es('solo cambian los demás', p and p['titulo'], 'El registro catalán de algoritmos pasa de 40 a 42 sistemas, 36 de ellos de IA')
try:
    S.pedir_json = lambda url, **k: [{'tipus_sistema': 'Altres', 'nivell_de_risc': 'Baix', 'n': '9'}]
    S.cataluna({})
    fallos.append('un registro que cambia de forma tiene que dar error, no un cero')
except RuntimeError:
    pass

# 5. Los lectores que describe la propia ficha
F = {'url': 'https://ejemplo.org/', 'ultima': {'edicion': '2025', 'fecha': '2026-01-10'}}
MAL = object()


def lee(tipo, v, e=None, json_=None, web=None):
    """Pasa a un lector respuestas inventadas. Si falla con un aviso, devuelve MAL."""
    S.pedir_json = lambda u, **k: json_[u]
    S.texto = lambda u, **k: (web[u], web[u])
    try:
        return S.TIPOS[tipo](F, v, e or {})
    except RuntimeError:
        return MAL


estad = {'t': {'label': 'Use of artificial intelligence (AI)', 'updated': '2027-02-20T08:00:00Z', 'role': {'time': ['Tid']}, 'dimension': {'Tid': {'category': {'index': {'2026': 0, '2027': 1}}}}}, 'c/2027': {'value': [38.3]}, 'v/2027': {'value': [1, 2]}}
v = {'url': 't', 'casilla': 'c/{periodo}', 'que': 'por ciento de las empresas', 'frase': 'El {0}% usa IA en {edicion}'}
x = lee('tabla', v, json_=estad)
es('tabla: periodo, valor y titular', (x['marca'], x['fecha'], x['n'], x['ia'], x['titulo']), ('2027', '2027-02-20', [[38.3, 'por ciento de las empresas']], True, 'El 38,3% usa IA en 2027'))
es('tabla: sin periodo nuevo no hay novedad', lee('tabla', v, {'marca': '2027'}, estad), None)
es('tabla: una casilla con dos valores es un error', lee('tabla', {**v, 'casilla': 'v/{periodo}'}, json_=estad), MAL)
danesa = {'t': {'text': 'Use of artificial intelligence', 'updated': '2027-03-04T08:00:00', 'variables': [{'id': 'X', 'time': False, 'values': [{'id': '9999'}]}, {'id': 'Tid', 'time': True, 'values': [{'id': '2025'}, {'id': '2026'}]}]}}
es('tabla danesa', lee('tabla', {'url': 't', 'frase': 'Tabla de {edicion}'}, json_=danesa)['titulo'], 'Tabla de 2026')

blog = [{'date': '2027-01-05T10:00:00', 'link': 'https://e.org/guia', 'title': {'rendered': 'Guía'}, 'content': {'rendered': '<a href="https://e.org/2027/GUIA-algoritmica.pdf">'}},
        {'date': '2026-06-11T10:00:00', 'link': 'https://e.org/nota', 'title': {'rendered': 'Evaluación de transparencia algorítmica'}, 'content': {'rendered': '<a href="https://e.org/2026/Evaluacion-algoritmica.pdf">'}}]
v = {'url': 'b', 'titulo': 'title.rendered', 'cuerpo': 'content.rendered', 'fecha': 'date', 'enlace': 'link', 'si': r'href="([^"]*evaluaci[^"]*\.pdf)"', 'edicion': r'/(20\d\d)/', 'frase': 'Evaluación de {edicion}'}
x = lee('lista', v, json_={'b': blog})
es('listado: vale el documento que cumple el filtro, no lo último', (x['url'], x['edicion'], x['fecha'], x['ia']), ('https://e.org/2026/Evaluacion-algoritmica.pdf', '2026', '2026-06-11', True))
es('listado: si nada encaja es un error', lee('lista', {**v, 'si': 'no existe'}, json_={'b': blog}), MAL)
v = {'url': 'g', 'en': 'results', 'titulo': 'title', 'fecha': 'ts', 'enlace': 'link', 'total': 'total', 'que': 'fichas', 'ia': '.', 'pausa': 30, 'frase': 'Hay {0} fichas', 'cambia': 'Pasa de {antes} a {0} fichas'}
buscador = {'g': {'total': 1170, 'results': [{'title': 'Una', 'ts': '2026-12-18T23:30:00Z', 'link': '/una'}]}}
x = lee('lista', v, {'cambios': [{'n': [[1162, 'fichas']]}]}, buscador)
es('buscador con total: titular con lo anterior', (x['titulo'], x['marca'], x['fecha']), ('Pasa de 1.162 a 1.170 fichas', '1170', '2026-12-19'))
es('buscador sin lectura anterior', lee('lista', v, json_=buscador)['titulo'], 'Hay 1.170 fichas')

web = {'p': 'Release date: 17 July 2026 Edition in this dataset 3 to 28 June 2026 edition of this dataset. AI', 'q': '43 resultaten gevonden', 'r': '1.718 resultaten gevonden'}
x = lee('pagina', {'url': 'p', 'edicion': r'dataset\s+(.{6,45}?) edition', 'fecha': r'date: (\d+ \w+ \d{4})', 'frase': 'Oleada del {edicion}'}, web=web)
es('página: edición, fecha y titular', (x['marca'], x['fecha'], x['titulo'], x['ia']), ('3 al 28 de junio de 2026', '2026-07-17', 'Oleada del 3 al 28 de junio de 2026', True))
v = {'url': 'r', 'cuenta': [[r'([\d.]+) result', 'de IA', 'q'], [r'([\d.]+) result', 'en total']], 'ia': '.', 'frase': '{0} de {1}'}
x = lee('pagina', v, web=web)
es('página: recuentos de dos direcciones', (x['n'], x['marca'], x['titulo']), ([[43, 'de IA'], [1718, 'en total']], '43, 1718', '43 de 1.718'))
es('página: si no está el recuento es un error, no un cero', lee('pagina', {**v, 'url': 'p'}, web=web), MAL)
es('una pausa propia manda sobre la general', (pasa('aiid', lectura('1', n=[[1, 'x']], pausa=30), D), bool(pasa('aiid', lectura('2', n=[[2, 'x']], pausa=30), D + dt.timedelta(20))), bool(pasa('aiid', lectura('3', n=[[3, 'x']], pausa=30), D + dt.timedelta(31))))[1:], (False, True))

# 6. Con una edición nueva se avisa de que la ficha describe la de antes, sea del tipo que sea. En un registro continuo, no
for q, avisa in (('dnr-espana', True), ('tic-domicilios', True), ('statcan-empresas', True), ('cultura-dinamarca', True), ('eurostat-centros', True), ('omb-federal', True), ('cnj-judicial', True), ('ocde-incidentes', True), ('data-center-bombs', True),
                 ('registro-cataluna', False), ('registro-valencia', False), ('algoritmos-paises-bajos', False), ('atrs-reino-unido', False), ('aiid', False)):
    es(f'{q}: aviso de ficha antigua', (S.antigua(S.FICHAS[q], 'Edición de prueba'), S.antigua(S.FICHAS[q], S.FICHAS[q]['ultima']['edicion']), S.antigua(S.FICHAS[q], None)), (avisa, False, False))

# 7. El catálogo está completo y cada serie tiene su lector
FIJOS = ('id', 'nombre', 'productor', 'firma', 'tipo', 'mide', 'limites', 'naturaleza', 'lugar', 'cifra', 'ultima', 'periodicidad', 'acceso', 'url', 'ambitos', 'escala', 'emisor', 'estatuto', 'se_mira', 'comprobada')
DE_SERIE = ('apartado', 'poblacion', 'muestra', 'seleccion', 'modo', 'campo', 'pregunta', 'definicion', 'denominador', 'primera', 'proxima', 'rupturas', 'financiacion', 'microdatos')
for q, s in S.FICHAS.items():
    v = s.get('vigila')
    if (q in S.PROPIAS) == bool(v) or v and v.get('tipo') not in S.TIPOS:
        fallos.append(f'{q}: tiene que decir en «vigila» qué se mira, con un tipo de {sorted(S.TIPOS)}, o tener función propia, pero no las dos cosas')
    for k in ('si', 'ia', 'edicion', 'fecha') if v and v['tipo'] in ('pagina', 'lista', 'cis') else ():
        try:
            re.compile(v.get(k) or '') if not (v['tipo'] == 'lista' and k == 'fecha') else None
        except re.error as x:
            fallos.append(f'{q}: el patrón «{k}» no es válido, {x}')
es('funciones propias sin ficha', set(S.PROPIAS) - set(S.FICHAS), set())
for s in S.CATALOGO['series'] + S.CATALOGO['contexto']:
    q = s['id']
    falta = [c for c in FIJOS + (DE_SERIE if s in S.CATALOGO['series'] else ()) if not s.get(c)]
    if falta:
        fallos.append(f'{q}: faltan {falta}')
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', q) or s['tipo'] not in ('encuesta', 'estadistica', 'registro', 'estimacion'):
        fallos.append(f'{q}: identificador o tipo no válidos')
    if s['naturaleza'] not in ('Muestra probabilística', 'Muestra no probabilística', 'Registro por avisos', 'Declaración obligatoria', 'Recuento automático de noticias', 'Estimación con un modelo', 'Estadística oficial'):
        fallos.append(f'{q}: naturaleza fuera de la lista')
    if not set(s['ambitos']) <= set(range(1, 13)) or s['escala'] not in ('mundial', 'ue', 'espana', 'autonomica', 'latam', 'eeuu', 'otro', 'noterritorial') or s['emisor'] not in 'ABC' or not set(s['estatuto']) <= set('abcde'):
        fallos.append(f'{q}: clasificación fuera de la taxonomía')
    if any(not str(s[c]).startswith('https://') for c in ('url', 'metodo', 'datos') if s.get(c)):
        fallos.append(f'{q}: hay un enlace que no es https')
    if s['periodicidad'].startswith('Se actualiza de forma continua') != s.get('campo', '').startswith('Registro continuo'):
        fallos.append(f'{q}: si «periodicidad» dice «Se actualiza de forma continua», «campo» empieza por «Registro continuo» y no lleva la fecha de una lectura, porque caduca')
    t = ' '.join(str(v) for v in s.values())
    if re.search(r'[—–]|[\w.+-]+@[\w-]+\.\w+', t):
        fallos.append(f'{q}: hay una raya larga o un correo electrónico')

if fallos:
    print('\n'.join('FALLO ' + x for x in fallos))
    sys.exit(1)
print(f'Series: {len(S.FICHAS)} fichas completas y vigilancia correcta.')
