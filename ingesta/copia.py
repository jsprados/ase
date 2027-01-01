#!/usr/bin/env python3
"""Prepara la renovación de la copia privada: la misma web, con la mesa de redacción donde valida la dirección.

La copia privada es un artefacto de Claude y no puede leer www.ase.es, así que hay que llevarle los ficheros. Este programa no
sube nada: compara lo que se acaba de construir con la lista de lo que ya tiene la copia, deja lo que ha cambiado en
.cache/copia y escribe las órdenes de subida, que ejecuta la tarea diaria.

  python3 ingesta/copia.py --antes copia.json --hoja /ruta/lecturas --id ID

  --antes  el datos/copia.json que tiene ahora la copia privada, con la huella de cada fichero. Sin él se prepara todo.
  --hoja   la carpeta con las lecturas de la hoja que ha hecho la tarea y, si hace falta, el fichero con lo que acaba de
           escribir en ella; --id, el identificador de la hoja. Con los dos se
           renueva también la copia de la hoja que usa la mesa cuando no hay conexión, con la lista de las fichas que ya salen
           en la web «Sin revisar». Ninguno de los dos se guarda aquí.

Tres cosas son solo de la copia privada y no se tocan: la mesa (js/redaccion.js), las obras y encuestas que no salen en la web sin
que la dirección las apruebe, y los tríos semanales de la biblioteca. Hay que haber construido antes la web, que es lo que hace subir.py.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from comun import RAIZ, leer, pedir_json

SITIO, SALIDA = RAIZ / '_site', RAIZ / '.cache' / 'copia'
CARPETAS = ('css', 'js', 'fuentes', 'datos', 'en/datos', 'portadas')
PROPIOS = {'js/redaccion.js', 'datos/hoja.json', 'datos/biblioteca.json', 'datos/encuestas-por-abrir.json', 'datos/portada.json'}
LISTA, TANDA = 'datos/copia.json', 200
LISTAS = ('datos/boletines.json', 'datos/episodios.json')  # qué días tienen PDF y audio: los hace GitHub, y solo están en la web
OPCIONALES = {'datos/hoja.json', *LISTAS}  # si hoy no se tienen, la copia privada conserva los suyos
TITULO = '<title>Observatorio ASE, versión 3</title>'
BUSCA = ('<meta name="claude:search" content="Web del observatorio ASE, Algoritmos, Sociedad y Evidencia: qué se sabe de la inteligencia artificial y la sociedad. Reúne siete instrumentos interactivos '
         '(cien personas, meta 2030, encuesta del CIS, cifras en conflicto, mapas de Europa y España, calendario del Reglamento de IA), una biblioteca con estantería propia, un directorio de encuestas, '
         'catálogos de series y registros, de colecciones y libros y de revistas, y una mesa de redacción conectada a una hoja de Google Sheets. Portada con un cielo nocturno en el que cada punto es una publicación.">')
DE_QUE = '<meta name="description" content="Qué se sabe de la inteligencia artificial y la sociedad, quién lo dice y con qué pruebas.">'
ICONO = ("<link rel=\"icon\" href=\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='5' fill='%230d1240'/%3E"
         "%3Cpath d='M4 23a12 12 0 0 1 24 0h-6.5a5.5 5.5 0 0 0-11 0z' fill='%23e9ad3c'/%3E%3C/svg%3E\">")


def privada(s):
    """La página de la copia privada, a partir de la pública: sin lo que solo vale en www.ase.es y con la mesa de redacción."""
    def una(patron, nuevo):
        nonlocal s
        s, n = re.subn(patron, lambda m: m.expand(nuevo) if '\\1' in nuevo else nuevo, s, flags=re.S)
        if n != 1:
            sys.exit(f'La plantilla ha cambiado y no se sabe hacer la copia privada: {patron[:60]} aparece {n} veces')
    s = re.sub(r'((?:src|href)="(?:js|css)/[\w-]+\.(?:js|css))\?v=\d+"', r'\1"', s)
    una(r'<title>.*?</title>', TITULO + '\n' + BUSCA)
    una(r'<meta name="description"[^>]*>(?:\n<(?:link rel="(?:canonical|alternate)"|meta property="og:|meta name="twitter:)[^>]*>)*', DE_QUE)
    una(r'<script type="application/ld\+json">.*?</script>\n', '')
    una(r'<link rel="icon" href="favicon\.ico".*?<link rel="apple-touch-icon"[^>]*>', ICONO)
    una(r'(<a class="saltar"[^\n]*\n)', '\\1<div id="franja" class="franja" hidden></div>\n')
    una(r'(\n *<a href="#metodo">Método</a>)(?=\n)', '\\1\n    <a href="#redaccion" data-privado>Redacción</a>')
    una(r'<script>window\.ASE_PUBLICO = true;</script>\n', '')
    una(r'(<script src="js/arranque\.js">)', '<script src="js/redaccion.js"></script>\n\\1')
    return s


def ficheros(lecturas=(), hoja_id='', dia='', web=''):
    """Lo que ha de tener la copia privada: la ruta con que se sirve, su contenido y dónde está en este disco, si ya está."""
    l = {'index.html': (privada((SITIO / 'index.html').read_text(encoding='utf-8')).encode(), None)}
    for c in CARPETAS:
        for f in sorted((SITIO / c).rglob('*')) if (SITIO / c).is_dir() else []:
            r = f.relative_to(SITIO).as_posix()
            if f.is_file() and r not in PROPIOS and r != LISTA:
                l[r] = (f.read_bytes(), f)
    for r in LISTAS:  # aquí están vacías
        l.pop(r, None)
        if web:
            try:
                b = pedir_json(web + r, espera=20, intentos=2)
                if isinstance(b, dict) and b:
                    l[r] = (json.dumps(b, separators=(',', ':')).encode(), None)
            except Exception as x:
                print(f'{r} no se renueva: {x}', file=sys.stderr)
    if lecturas and hoja_id:
        from hoja import SIN_REVISAR, Alto, leer_pestanas
        try:
            libres = leer(SIN_REVISAR, {}).get('huellas') or []
            l['datos/hoja.json'] = (json.dumps({'id': hoja_id, 'lectura': dia, 'libres': libres, 'tabs': leer_pestanas(lecturas)}, ensure_ascii=False, separators=(',', ':')).encode(), None)
        except Alto as x:
            print(f'La hoja no se renueva en la copia privada: {x}', file=sys.stderr)
    return l


def huella(b):
    return hashlib.sha256(b).hexdigest()[:16]


def preparar(l, antes, hecha):
    """Escribe en .cache/copia lo que no existe ya en el disco y devuelve las órdenes de subida, en tandas."""
    shutil.rmtree(SALIDA, ignore_errors=True)
    h = {r: huella(b) for r, (b, _) in l.items()}
    ya = antes.get('ficheros') or {}
    h.update({r: ya[r] for r in OPCIONALES if r in ya and r not in h})
    sobran = sorted(set(ya) - set(h))
    if len(sobran) > 40:  # demasiados para ser normal: puede que la web se haya construido a medias
        print(f'No se borra nada: sobrarían {len(sobran)} ficheros. Conviene mirarlo.', file=sys.stderr)
        h.update({r: ya[r] for r in sobran})
        sobran = []
    cambian = [r for r in l if ya.get(r) != h[r]]
    l = {**l, LISTA: (json.dumps({'hecha': hecha, 'ficheros': h}, ensure_ascii=False, separators=(',', ':')).encode(), None)}
    orden = []
    for r in cambian + [LISTA]:  # la lista va la última: si algo falla antes, mañana se vuelve a intentar entero
        b, f = l[r]
        if not f:
            f = SALIDA / r
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b)
        orden.append({'as': r, 'path': str(f)})
    tandas = [{'files': orden[i:i + TANDA]} for i in range(0, len(orden), TANDA)]
    if sobran:
        tandas[-1]['remove'] = sobran
    return tandas


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--antes')
    ap.add_argument('--hoja', nargs='+', default=[])
    ap.add_argument('--id', default='')
    a = ap.parse_args()
    if not (SITIO / 'index.html').exists():
        sys.exit('Falta _site: ejecuta antes python3 construir.py')
    antes = {}
    if a.antes:
        antes = json.loads(open(a.antes, encoding='utf-8').read())
        if not isinstance(antes.get('ficheros'), dict):
            sys.exit('El fichero de --antes no es la lista de la copia privada')
    ahora = datetime.now(ZoneInfo('Europe/Madrid'))
    t = preparar(ficheros(a.hoja, a.id, str(ahora.date()), 'https://www.ase.es/'), antes, ahora.isoformat(timespec='minutes'))
    n = sum(len(x['files']) for x in t)
    print(f'{n} ficheros para subir en {len(t)} {"vez" if len(t) == 1 else "veces"}. La copia privada es de {antes.get("hecha") or "fecha desconocida"}.')
    for x in t:
        print(json.dumps(x, ensure_ascii=False, separators=(',', ':')))
