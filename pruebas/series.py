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

# 5. El catálogo está completo y cada serie tiene su lector
FIJOS = ('id', 'nombre', 'productor', 'firma', 'tipo', 'mide', 'limites', 'naturaleza', 'lugar', 'cifra', 'ultima', 'periodicidad', 'acceso', 'url', 'ambitos', 'escala', 'emisor', 'estatuto', 'se_mira')
DE_SERIE = ('apartado', 'poblacion', 'muestra', 'seleccion', 'modo', 'campo', 'pregunta', 'definicion', 'denominador', 'primera', 'proxima', 'rupturas', 'financiacion', 'microdatos')
es('lectores y fichas', set(S.LECTURAS), set(S.FICHAS))
for s in S.CATALOGO['series'] + S.CATALOGO['contexto']:
    q = s['id']
    falta = [c for c in FIJOS + (DE_SERIE if s in S.CATALOGO['series'] else ()) if not s.get(c)]
    if falta:
        fallos.append(f'{q}: faltan {falta}')
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', q) or s['tipo'] not in ('encuesta', 'estadistica', 'registro', 'estimacion'):
        fallos.append(f'{q}: identificador o tipo no válidos')
    if s['naturaleza'] not in ('Muestra probabilística', 'Muestra no probabilística', 'Registro por avisos', 'Declaración obligatoria', 'Estimación con un modelo', 'Estadística oficial'):
        fallos.append(f'{q}: naturaleza fuera de la lista')
    if not set(s['ambitos']) <= set(range(1, 13)) or s['escala'] not in ('mundial', 'ue', 'espana', 'autonomica', 'latam', 'eeuu', 'otro', 'noterritorial') or s['emisor'] not in 'ABC' or not set(s['estatuto']) <= set('abcde'):
        fallos.append(f'{q}: clasificación fuera de la taxonomía')
    if any(not str(s[c]).startswith('https://') for c in ('url', 'metodo', 'datos') if s.get(c)):
        fallos.append(f'{q}: hay un enlace que no es https')
    t = ' '.join(str(v) for v in s.values())
    if re.search(r'[—–]|[\w.+-]+@[\w-]+\.\w+', t):
        fallos.append(f'{q}: hay una raya larga o un correo electrónico')

if fallos:
    print('\n'.join('FALLO ' + x for x in fallos))
    sys.exit(1)
print(f'Series: {len(S.FICHAS)} fichas completas y vigilancia correcta.')
