#!/usr/bin/env python3
"""El PDF del día se hace otra vez si cambia su edición, y al cerrarse el día. No cada vez que entra una pieza: cada PDF rehecho se queda
para siempre en la rama «boletines». No necesita Chrome ni la web construida.

  python3 pruebas/boletin.py
"""
import contextlib
import copy
import io
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / 'prensa')]
import boletin as B  # noqa: E402

fallos = []


def es(que, hay, debe=True):
    if hay != debe:
        fallos.append(f'{que}: hay {str(hay)[:160]!r} y debía haber {str(debe)[:160]!r}')


with contextlib.redirect_stdout(io.StringIO()):
    dias, por_id, ediciones = B.C.cargar()
    ultimo = max(d for d in ediciones if d >= B.PRIMERO)


def compuesto(cambia=lambda X, ed: None, lengua='es', dia_de_hoy=ultimo):
    X, ed = copy.deepcopy(dias[ultimo]), copy.deepcopy(ediciones[ultimo])
    cambia(X, ed)
    B.fecha_de_hoy = lambda: dia_de_hoy
    return B.composicion(B.Numero(ultimo, {**dias, ultimo: X}, por_id, {**ediciones, ultimo: ed}, []), lengua)


def entra_una(X, ed):
    X['piezas'].append({**X['piezas'][0], 'titulo': 'Una pieza que entra a media mañana', 'idioma': 'pt'})
    X['pases'] = [*(X.get('pases') or []), {'hora': f'{ultimo}T12:50:48+01:00', 'nuevas': 1}]


def se_corrige(X, ed):
    ed['piezas'][0]['titular'] += ' de Europa'


manana = '9999-12-31'
for l in ('es', 'en') if (B.idioma.EN / 'ediciones' / f'{ultimo}.json').exists() else ('es',):
    antes, luego = compuesto(lengua=l), compuesto(entra_una, l)
    es(f'{l}: la pieza nueva sale en la lista', luego.count('Una pieza que entra a media mañana'), 1)
    es(f'{l}: con el día abierto, una pieza nueva no obliga a rehacerlo', B.huella(luego), B.huella(antes))
    es(f'{l}: una corrección sí', B.huella(compuesto(se_corrige, l)) != B.huella(antes))
    es(f'{l}: el recuento dice su hora', bool(re.search(r'12:50', luego)))
    cerrado = compuesto(entra_una, l, manana)
    es(f'{l}: al cerrarse el día se rehace, con todo lo que entró', B.huella(cerrado) != B.huella(luego))
    es(f'{l}: y ya no dice la hora', bool(re.search(r'12:50', cerrado)), False)
    es(f'{l}: con el día cerrado, cualquier cambio cuenta', B.huella(cerrado) != B.huella(compuesto(lengua=l, dia_de_hoy=manana)))

if fallos:
    sys.exit('Fallan:\n- ' + '\n- '.join(fallos))
print('Boletín correcto: el PDF del día se rehace si cambia su edición y al cerrarse el día')
