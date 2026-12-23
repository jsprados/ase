#!/usr/bin/env python3
"""Libros comprobados uno a uno: qué falta por mirar, si las fichas nuevas están bien y dónde se guardan.

  python3 ingesta/comprobados.py pendientes [--dias 8] [--n 30]   # libros que han entrado solos y nadie ha comprobado, y dudas
  python3 ingesta/comprobados.py cobertura                        # libros por ámbito y lengua, para saber dónde faltan
  python3 ingesta/comprobados.py comprobar nuevas.json            # revisa las fichas sin guardar nada
  python3 ingesta/comprobados.py filas nuevas.json                # las filas para la pestaña Libros de la hoja de trabajo
  python3 ingesta/comprobados.py anadir nuevas.json               # las suma al catálogo público, datos/base/colecciones.json

Un programa no puede decidir si un libro trata de verdad de la IA y la sociedad ni si alguien lo ha revisado: eso lo hace
la tarea semanal, que abre las páginas y rellena la ficha. Aquí se comprueba todo lo que sí se puede comprobar solo. Nada
de lo que sale de aquí está validado: eso es cosa de la dirección, en la hoja de trabajo, y lo trae ingesta/hoja.py. El
formato de una ficha está en EDICION.md.
"""
import argparse
import collections
import datetime as dt
import json
import re
import sys
import urllib.parse

from comun import ARCHIVO, RAIZ, clave_de, doi_limpio, guardar, hoy, isbn13, leer, titulo_clave
from lectores import AUTOED, FUENTES

RUTA = RAIZ / 'datos' / 'base' / 'colecciones.json'
CLASES = ('monografía', 'volumen colectivo', 'manual de referencia', 'ensayo')
LENGUAS = {'es': 'Español', 'en': 'Inglés', 'pt': 'Portugués', 'fr': 'Francés', 'it': 'Italiano', 'de': 'Alemán', 'ca': 'Catalán', 'gl': 'Gallego', 'eu': 'Euskera'}
ESCALAS = {'mundial': 'Mundial/multilateral', 'ue': 'UE/Europa', 'espana': 'España estatal', 'autonomica': 'Autonómica', 'latam': 'América Latina', 'eeuu': 'EE. UU.', 'otro': 'Otro país o región', 'noterritorial': 'No territorial'}
AMBITOS = 'Trabajo, Desigualdad, Democracia, Derechos, Educación, Salud, Género, Ecología, Cultura, Administración, Opinión, Gobernanza'.split(', ')
PUBLICO = ('id', 'titulo', 'clase', 'autores', 'editores', 'fecha', 'anio', 'editorial', 'coleccion', 'doi', 'isbn', 'url', 'trata', 'rigor', 'garantia', 'garantia_url', 'registros', 'ambitos', 'escala', 'detalle', 'emisor', 'estatuto', 'idioma', 'abierto', 'licencia', 'comprobada')
COLUMNAS = 'Fecha de detección,Fecha de publicación,Clase,Título exacto,Autoría o edición,Editorial,Colección,Referencia APA 7,DOI,ISBN-13,URL,De qué trata,Clave de duplicado,Rigor,Evidencia,Órdenes sociales,Escala,Tipo de emisor,Estatuto epistémico,Idioma y acceso,Relación con el Proyecto,Estado web,Validación'.split(',')
FUERA = re.compile(FUENTES['sin_consejo'], re.I)


def fondo():
    """Los libros que ya están: los de la biblioteca de la dirección y los comprobados."""
    return [o for o in leer(RAIZ / 'datos' / 'base' / 'biblioteca.json', {'obras': []})['obras'] if o.get('tipo') == 'libro'], leer(RUTA)['obras']


def recuento():
    """{(ámbito, lengua): libros}, con la biblioteca y los comprobados."""
    b, c = fondo()
    return collections.Counter((a, o.get('idioma')) for o in b + c for a in o.get('ords') or o.get('ambitos') or [])


# ---------- revisar ----------
def validar(o):
    """Los fallos de una ficha, en una lista. Vacía si está bien."""
    f, https = [], lambda u: str(u or '').startswith('https://')
    for c, m in (('titulo', 6), ('editorial', 2), ('garantia', 12), ('fecha', 4)):
        if len(str(o.get(c) or '')) < m:
            f.append(f'falta «{c}»')
    if o.get('clase') not in CLASES:
        f.append('«clase» ha de ser una de estas: ' + ', '.join(CLASES))
    gente = (o.get('autores') or []) + (o.get('editores') or [])
    if not gente or any(not isinstance(a, list) or not 1 <= len(a) <= 2 or not a[0] for a in gente):
        f.append('la autoría o la edición va en pares [apellidos, nombre]')
    if o.get('autores') and o.get('editores'):
        f.append('o «autores» o «editores», no las dos cosas')
    if not re.fullmatch(r'(?:19|20)\d\d(?:-\d\d(?:-\d\d)?)?', str(o.get('fecha') or '')) or str(o.get('fecha'))[:10] > str(hoy())[:len(str(o.get('fecha')))]:
        f.append('la fecha no es válida o todavía no ha llegado')
    if not o.get('isbn') or not isinstance(o['isbn'], list) or any(isbn13(i) != i for i in o['isbn']):
        f.append('«isbn» es una lista de ISBN de trece cifras, sin guiones y con el dígito de control correcto')
    if o.get('doi') and doi_limpio(o['doi']) != o['doi']:
        f.append('el DOI va sin dirección y en minúsculas')
    if not https(o.get('url')):
        f.append('«url» ha de ser la página donde se ha leído de qué trata')
    if not 120 <= len(str(o.get('trata') or '')) <= 420:
        f.append('«trata» ocupa entre 120 y 420 caracteres, con palabras propias')
    if o.get('rigor') not in ('R1', 'R2', 'R3') or (o.get('rigor') in ('R1', 'R3') and not https(o.get('garantia_url'))):
        f.append('«rigor» es R1, R2 o R3; R1 y R3 necesitan «garantia_url», la página que lo dice')
    if not o.get('registros') or any(not isinstance(r, list) or len(r) != 2 or not https(r[1]) for r in o['registros']):
        f.append('«registros» lleva al menos un catálogo, como [nombre, dirección]')
    elif len({urllib.parse.urlsplit(u).hostname for u in [o.get('url')] + [r[1] for r in o['registros']]}) < 2 or any(re.search(r'unebook|amazon|casadellibro|agapea|fnac|thalia|ibs\.it', r[1]) for r in o['registros']):
        f.append('hacen falta dos registros independientes: valen Crossref, un catálogo de biblioteca y la página de la editorial; una librería, no')
    if not o.get('ambitos') or not set(o['ambitos']) <= set(range(1, 13)) or len(o['ambitos']) > 4:
        f.append('de uno a cuatro ámbitos, del 1 al 12')
    if o.get('escala') not in ESCALAS or (o.get('escala') in ('otro', 'autonomica') and not o.get('detalle')):
        f.append('escala desconocida, o falta «detalle» con el lugar')
    if o.get('emisor') not in ('A', 'B', 'C') or not o.get('estatuto') or not set(o['estatuto']) <= set('abcde'):
        f.append('«emisor» es A, B o C, y «estatuto», una lista con letras de la a a la e')
    if o.get('idioma') not in LENGUAS:
        f.append('lengua fuera de la lista')
    if o.get('licencia') and o.get('abierto') is not True:
        f.append('tiene licencia abierta y no dice que esté en abierto')
    if AUTOED.search(str(o.get('editorial'))) or FUERA.search(str(o.get('editorial'))):
        f.append('editorial sin consejo: autoedición, manuales o servicios de publicación')
    if re.search(r'[—–]|[\w.+-]+@[\w-]+\.\w+|Pendiente de validar', ' '.join(str(o.get(k)) for k in PUBLICO if k not in ('url', 'garantia_url', 'registros'))):
        f.append('hay una raya larga, un correo electrónico o una nota interna')
    return f


def repetida(o, otras):
    """El título de la ficha que ya recoge este libro, o una cadena vacía."""
    i, d, t = set(o.get('isbn') or []), o.get('doi'), titulo_clave(o.get('titulo'))
    for x in otras:
        if x is not o and (i & {isbn13(y) for y in x.get('isbn') or []} or (d and d == (x.get('doi') or '').lower()) or t == titulo_clave(x['titulo'] + ' ' + (x.get('subtitulo') or ''))):
            return x['titulo']
    return ''


def leer_nuevas(ruta):
    """Lee el fichero, completa lo que se deduce de la propia ficha y se detiene si algo no está bien."""
    l = json.load(open(ruta, encoding='utf-8'))
    l, b, fallos = l if isinstance(l, list) else [l], sum(fondo(), []), []
    for o in l:
        o['id'], o['anio'], o['comprobada'] = (o.get('isbn') or [''])[0], int(str(o.get('fecha') or '0')[:4]), o.get('comprobada') or str(hoy())
        r = repetida(o, b + l)
        fallos += [f'{o.get("titulo")}: {x}' for x in validar(o) + ([f'ya está en el fondo: {r}'] if r else [])]
        palabras = re.findall(r'[^\W\d]{4,}', str(o.get('titulo')))
        if o.get('idioma') in ('en', 'pt') and len(palabras) > 2 and sum(w[0].isupper() for w in palabras) > len(palabras) * .7 and not (o.get('titulo_apa') or o.get('apa')):
            fallos.append(f'{o["titulo"]}: tiene mayúsculas en cada palabra; añade «titulo_apa» con el título como una frase normal, para la referencia')
    if fallos:
        print('\n'.join('FALLO ' + x for x in fallos))
        sys.exit(1)
    return l


# ---------- la fila de la hoja ----------
NEXO = {'da', 'de', 'del', 'di', 'do', 'dos', 'la', 'van', 'von', 'der', 'den', 'e', 'y'}


def iniciales(n):
    return ' '.join(w.lower() if w.lower() in NEXO else '-'.join(x[0].upper() + '.' for x in w.split('-') if x) for w in n.split())


def apa(o):
    """Referencia APA 7 en texto llano. «titulo_apa» es el título sin mayúsculas en cada palabra; con «apa», la ficha trae la referencia entera."""
    t = re.sub(r'(?<=[^\W\d]{2})\. (?=[^\W\d])', ': ', o.get('titulo_apa') or o['titulo'])  # el subtítulo va tras dos puntos
    q = [f'{a[0]}, {iniciales(a[1])}' if len(a) > 1 and a[1] else a[0] for a in o.get('autores') or o['editores']]
    quien = ', '.join(q[:-1]) + ', & ' + q[-1] if len(q) > 1 else q[0]
    quien += (' (Eds.).' if len(q) > 1 else ' (Ed.).') if not o.get('autores') else '' if quien.endswith('.') else '.'
    return f'{quien} ({o["anio"]}). {t}{"" if t[-1] in "?!." else "."} {o["editorial"]}.' + (f' https://doi.org/{o["doi"]}' if o.get('doi') else f' {o["url"]}' if o.get('abierto') else '')


def fila(o):
    q = [' '.join(x for x in (a[1:2] + a[:1]) if x) for a in o.get('autores') or o['editores']]
    quien = (', '.join(q[:-1]) + ' y ' + q[-1] if len(q) > 1 else q[0]) + ('' if o.get('autores') else ' (eds.)' if len(q) > 1 else ' (ed.)')
    prueba = [f'Objeto: {o["url"]}', f'Marca {o["rigor"]}: {o["garantia"]}'] + ([f'Rigor: {o["garantia_url"]}'] if o.get('garantia_url') else []) + ['Registros: ' + ' ; '.join(r[1] for r in o['registros'])] + (['Otros ISBN: ' + ', '.join(o['isbn'][1:])] if o['isbn'][1:] else []) + ([o['nota']] if o.get('nota') else [])
    acceso = ('acceso abierto ' + o.get('licencia', '')).strip() if o.get('abierto') else 'de pago' if o.get('abierto') is False else 'acceso sin comprobar'
    return [o['comprobada'], o['fecha'], o['clase'], o['titulo'], quien, o['editorial'], o.get('coleccion') or 'no consta', o.get('apa') or apa(o), o.get('doi') or 'no consta', o['isbn'][0], o['url'], o['trata'], o['isbn'][0], o['rigor'], ' | '.join(prueba), ', '.join(map(str, o['ambitos'])),
            ESCALAS[o['escala']] + (f' ({o["detalle"]})' if o.get('detalle') else ''), o['emisor'], ', '.join(o['estatuto']), f'{LENGUAS[o["idioma"]]}; {acceso}', o.get('relacion') or 'NUEVA', 'Pendiente de validar', '']


# ---------- órdenes ----------
def pendientes(dias, n):
    """Lo que ha entrado solo y espera a que alguien lo abra. Primero, lo que llena las casillas más vacías."""
    desde, R = str(hoy() - dt.timedelta(dias)), recuento()
    ya = sum(fondo(), [])
    P = [{**p, 'dia': f.stem} for f in ARCHIVO.glob('*/*.json') if f.stem >= desde for p in leer(f)['piezas'] if p['apartado'] == 'libros']
    P = [p for p in P if not repetida({**p, 'isbn': [i for i in [isbn13(p.get('isbn'))] if i]}, ya)]
    hueco = lambda p: min((R[a, p['idioma']] for a in p.get('ambitos') or []), default=5)
    P.sort(key=lambda p: (hueco(p), -p['puntos']))
    print(f'LIBROS DEL ARCHIVO SIN COMPROBAR, desde el {desde}: {len(P)}. Se enseñan {min(n, len(P))}, primero los que llenan más hueco.\n')
    for p in P[:n]:
        print(f'{p["dia"]} · {p["idioma"]} · ámbitos {p.get("ambitos") or "sin asignar"} · ya hay {hueco(p)} en su casilla · {p["puntos"]} puntos{" · colección " + p["coleccion"] if p.get("coleccion") else ""}{" · visto en " + p["catalogo"] if p.get("catalogo") else ""}\n  {p["titulo"]}\n  {"; ".join(", ".join(a) for a in (p.get("autores") or p.get("editores") or [])[:4]) or "sin autoría"} | {p["fuente"]} | {p.get("fecha", "")} | ISBN {p.get("isbn", "sin dato")} | {p["url"]}')
    D = [x for x in leer(RAIZ / 'datos' / 'estado' / 'dudas-libros.json', []) if x['d'] >= desde]
    print(f'\nDUDAS QUE EL PROGRAMA NO PUEDE RESOLVER, desde el {desde}: {len(D)}\n')
    for x in D:
        print(f'{x["d"]} · {x["titulo"]} | {x["editorial"]} | ISBN {x.get("isbn") or "sin dato"} | {x["url"]}\n  {x["motivo"]}')


def cobertura():
    R, k = recuento(), ('es', 'en', 'pt', 'fr', 'it', 'de', 'ca')
    print('ámbito'.ljust(18) + ''.join(x.rjust(5) for x in k))
    for i, a in enumerate(AMBITOS, 1):
        print(f'{i:>2} {a}'.ljust(18) + ''.join(str(R[i, x] or '·').rjust(5) for x in k))


def anadir(l):
    d = leer(RUTA)
    d['obras'] += [{k: o[k] for k in PUBLICO if o.get(k) not in (None, '', [])} for o in l]
    guardar(RUTA, d)
    print(f'{len(l)} libros añadidos. El catálogo tiene {len(d["obras"])}.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('orden', choices=['pendientes', 'cobertura', 'comprobar', 'filas', 'anadir'])
    ap.add_argument('fichero', nargs='?')
    ap.add_argument('--dias', type=int, default=8)
    ap.add_argument('--n', type=int, default=30)
    a = ap.parse_args()
    if a.orden == 'pendientes':
        pendientes(a.dias, a.n)
    elif a.orden == 'cobertura':
        cobertura()
    elif not a.fichero:
        ap.error('falta el fichero con las fichas')
    else:
        l = leer_nuevas(a.fichero)
        if a.orden == 'filas':
            print(json.dumps([fila(o) for o in l], ensure_ascii=False, indent=1))
        elif a.orden == 'anadir':
            anadir(l)
        else:
            print(f'{len(l)} fichas correctas.')
