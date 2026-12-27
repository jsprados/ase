#!/usr/bin/env python3
"""Prueba sin conexión la renovación de la copia privada: python3 pruebas/copia.py"""
import json
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'ingesta'))
import copia  # noqa: E402

fallos = []


def mira(que, bien):
    if not bien:
        fallos.append(que)


publica = (RAIZ / 'web' / 'index.html').read_text(encoding='utf-8')
s = copia.privada(publica)
mira('la página privada no activa el modo público', 'ASE_PUBLICO' not in s)
mira('no quedan direcciones ni canales de la web pública', 'rel="canonical"' not in s and 'og:' not in s and 'rel="alternate"' not in s)
mira('la mesa se carga justo antes del arranque', '<script src="js/redaccion.js"></script>\n<script src="js/arranque.js"></script>' in s)
mira('está el enlace a Redacción', s.count('href="#redaccion"') == 1)
mira('están la franja y el título', s.count('id="franja"') == 1 and copia.TITULO in s)
mira('sin número de versión en los programas ni direcciones propias, que solo existen en la web pública', '?v=' not in s and '<base' not in s and 'ASE_PAGINAS' not in s and 'href="#europa"' not in s and s.count('href="#metodo"') == publica.count('href="#metodo"') and 'href="metodo/"' not in s)
mira('todos los programas públicos están también en la privada', all(x in s for x in __import__('re').findall(r'<script src="js/[\w-]+\.js"></script>', publica)))

with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    copia.SITIO, copia.SALIDA = t / '_site', t / 'salida'
    for r, x in {'index.html': 'la pública, que no es la plantilla', 'css/base.css': 'a', 'js/nucleo.js': 'b', 'js/redaccion.js': 'no debería', 'datos/series.json': '{}', 'datos/biblioteca.json': '{}', 'datos/encuestas.json': '{}', 'datos/encuestas-por-abrir.json': '{}', 'datos/portada.json': '{}',
                 'datos/hoja.json': '{}', 'datos/boletines.json': '{}', 'datos/episodios.json': '{}', 'datos/diario/dias/2026-12-24.json': '{}', 'portadas/x.jpg': 'z', 'canales/diario.xml': 'x', 'CNAME': 'www.ase.es'}.items():
        f = copia.SITIO / r
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(x, encoding='utf-8')
    l = copia.ficheros()
    mira('no se tocan la mesa ni los ficheros con lo que está por aprobar', not copia.PROPIOS & set(l))
    mira('no se pisan las listas de boletines y de episodios con las vacías', not set(copia.LISTAS) & set(l))
    mira('solo va lo que usa la página', set(l) == {'index.html', 'css/base.css', 'js/nucleo.js', 'datos/series.json', 'datos/encuestas.json', 'datos/diario/dias/2026-12-24.json', 'portadas/x.jpg'})
    todo = copia.preparar(l, {}, '2026-12-24T06:15')
    mira('la primera vez se prepara todo, y la lista va al final', len(todo) == 1 and len(todo[0]['files']) == len(l) + 1 and todo[0]['files'][-1]['as'] == copia.LISTA)
    mira('todo lo que se manda subir existe', all(Path(x['path']).is_file() for x in todo[0]['files']))
    lista = json.loads(Path(todo[0]['files'][-1]['path']).read_text(encoding='utf-8'))
    mira('la lista lleva la huella de cada fichero', set(lista['ficheros']) == set(l) and lista['hecha'] == '2026-12-24T06:15')
    lista['ficheros']['datos/hoja.json'] = lista['ficheros']['datos/boletines.json'] = 'x' * 16
    nada = copia.preparar(copia.ficheros(), lista, '2026-12-25T06:15')
    mira('si no cambia nada, solo se sube la lista', [x['as'] for x in nada[0]['files']] == [copia.LISTA] and 'remove' not in nada[0])
    (copia.SITIO / 'datos/series.json').write_text('{"a":1}', encoding='utf-8')
    (copia.SITIO / 'portadas/x.jpg').unlink()
    uno = copia.preparar(copia.ficheros(), lista, '2026-12-25T06:15')[0]
    mira('se sube lo que cambia y se quita lo que ya no está', [x['as'] for x in uno['files']] == ['datos/series.json', copia.LISTA] and uno.get('remove') == ['portadas/x.jpg'])
    muchos = {'ficheros': {**lista['ficheros'], **{f'en/datos/{i}.json': 'x' for i in range(60)}}}
    mira('si de pronto sobrara medio sitio, no se borra', 'remove' not in copia.preparar(copia.ficheros(), muchos, 'x')[-1])
    for i in range(450):
        (copia.SITIO / 'portadas' / f'{i}.jpg').write_text(str(i))
    m = copia.preparar(copia.ficheros(), {}, 'x')
    mira('más de 200 ficheros van en varias tandas, y la lista en la última', len(m) == 3 and all(len(x['files']) <= copia.TANDA for x in m) and m[-1]['files'][-1]['as'] == copia.LISTA)
    from hoja import CABECERAS, SIN_REVISAR
    lect = t / 'lecturas'
    lect.mkdir()
    for n, c in CABECERAS.items():
        (lect / f'{n}.json').write_text(json.dumps({'range': f"'{n}'!A1:Z9", 'values': [c or ['Nombre'], ['x']]}, ensure_ascii=False), encoding='utf-8')
    h = json.loads(copia.ficheros([str(lect)], 'ID-DE-PRUEBA', '2026-12-24')['datos/hoja.json'][0])
    mira('la hoja lleva su identificador, la fecha y las pestañas', h['id'] == 'ID-DE-PRUEBA' and h['lectura'] == '2026-12-24' and set(h['tabs']) == set(CABECERAS))
    mira('la mesa sabe qué fichas salen ya sin revisar', h['libres'] == json.loads(SIN_REVISAR.read_text(encoding='utf-8'))['huellas'])
    (t / 'escrituras.json').write_text(json.dumps([{'range': 'Comprobación!A3:H3', 'values': [['hoy']]}]), encoding='utf-8')
    h = json.loads(copia.ficheros([str(lect), str(t / 'escrituras.json')], 'ID-DE-PRUEBA', '2026-12-24')['datos/hoja.json'][0])
    mira('lleva también lo que se acaba de escribir en la hoja', h['tabs']['Comprobación'][-1] == ['hoy'])
    mira('sin identificador no hay hoja', 'datos/hoja.json' not in copia.ficheros([str(lect)], '', '2026-12-24'))
    (lect / 'Registro.json').write_text('{}')
    mira('si la lectura viene mal, la hoja no se toca', 'datos/hoja.json' not in copia.ficheros([str(lect)], 'ID-DE-PRUEBA', '2026-12-24'))

if fallos:
    sys.exit('Fallan:\n- ' + '\n- '.join(fallos))
print('Copia privada: solo se sube lo que cambia y no se toca lo que es suyo.')
