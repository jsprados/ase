#!/usr/bin/env python3
"""Lo que edicion.py no deja pasar: el sello de la dirección puesto por quien redacta la edición.
Parte de la última edición publicada, que tiene que estar bien, y le mete lo que no puede llevar."""
import copy
import json
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'ingesta'))
import edicion as E  # noqa: E402

fallos = []
buena = max((RAIZ / 'datos' / 'ediciones').glob('*.json'))
B = json.loads(buena.read_text(encoding='utf-8'))
B.pop('revisada', None)


def salen(cambio):
    x = copy.deepcopy(B)
    cambio(x)
    with tempfile.TemporaryDirectory() as d:
        E.EDICIONES = Path(d)
        (E.EDICIONES / buena.name).write_text(json.dumps(x, ensure_ascii=False), encoding='utf-8')
        return E.comprobar(buena.stem)[0]


if salen(lambda x: None):
    fallos.append(f'la última edición publicada no pasa: {salen(lambda x: None)}')
for que, cambio, frase in (('el sello puesto por quien redacta', lambda x: x.__setitem__('revisada', buena.stem), 'hoja.py'),):
    if not any(frase in f for f in salen(cambio)):
        fallos.append(f'pasa {que}')
if fallos:
    print('\n'.join('FALLO ' + x for x in fallos))
    sys.exit(1)
print('Edición: ningún sello sin respaldo de la hoja de trabajo.')
