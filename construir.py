#!/usr/bin/env python3
"""Construye la web pública de ASE en _site/ a partir de la aplicación (web/) y de los datos (datos/).

  python3 construir.py                 # con lo validado que copió la tarea diaria, datos/hoja/validado.json
  ASE_HOJA_URL=https://script.google.com/macros/s/…/exec python3 construir.py --exigir-hoja     # leyendo la hoja en directo

Hace seis cosas: copia la aplicación en modo público, compila el archivo diario en ficheros ligeros, escribe una página propia
para cada día y cada reseña, da a cada sección de la aplicación su dirección (secciones.py), publica los canales de novedades y saca
de todo ello la versión en inglés, en _site/en/. Solo usa la biblioteca estándar. Los boletines en PDF los añade después
prensa/boletin.py; el podcast, prensa/podcast.py, y la imagen de cada página, prensa/tarjetas.py.
"""
import argparse
import collections
import datetime as dt
import html
import json
import os
import re
import shutil
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / '_site'
DIR = 'https://www.ase.es/'
APARTADOS = {'libros': ('Libros', 'Libro'), 'articulos': ('Artículos', 'Artículo'), 'preprints': ('Preprints', 'Preprint'), 'informes': ('Informes', 'Informe'), 'encuestas': ('Encuestas', 'Encuesta'), 'datos': ('Datos', 'Dato'), 'normas': ('Normas', 'Norma')}
PESTANAS = ['Registro', 'Informes', 'Libros', 'Contradicciones', 'Matriz', 'Calendario', 'Fuentes', 'Fuentes_informes', 'Fuentes_libros']
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo']
e = lambda t: html.escape(str(t or ''), quote=True)


def leer(ruta, defecto=None):
    ruta = Path(ruta)
    return json.loads(ruta.read_text(encoding='utf-8')) if ruta.exists() else defecto


def escribir(ruta, d):
    ruta = SALIDA / ruta
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


def norm(s):
    s = unicodedata.normalize('NFD', str(s or ''))
    return ''.join(c for c in s if not unicodedata.combining(c)).lower().strip()


def dia_largo(iso):
    d = dt.date.fromisoformat(iso)
    return f'{DIAS[d.weekday()]}, {d.day} de {MESES[d.month - 1]} de {d.year}'


def fecha_larga(iso):
    p = str(iso or '').split('-')
    return ' de '.join(([str(int(p[2]))] if len(p) > 2 else []) + ([MESES[int(p[1]) - 1]] if len(p) > 1 else []) + p[:1]) if p[0] else ''


def miles(v):
    """Un número como se escribe en español: 3.611 y 716,263."""
    ent, dec = (str(v).split('.') + [''])[:2]
    return re.sub(r'(?<=\d)(?=(\d{3})+$)', '.', ent) + (',' + dec if dec and int(dec) else '')


# ---------- hoja de trabajo: lo validado y, con su etiqueta, lo que ha pasado el cotejo ----------
def col(cab, texto, exacta=False):
    t = norm(texto)
    return next((i for i, c in enumerate(cab) if (norm(c) == t if exacta else norm(c).startswith(t))), -1)


def celda(f, i):
    return f[i] if 0 <= i < len(f) else ''


MARCA = re.compile(r'\[(?:NO VERIFICABLE|SIN FUENTE VERIFICADA)[^\]]*\]')
RECADO = re.compile(r'\bversi[oó]n \w+ .{0,60}no registrada\b|\bsin ficha\b|\bno tienen? ficha\b|\bFuentes_\w|\bCola_\w')  # hablan de la hoja, no de la obra
APUNTE = re.compile(RECADO.pattern + r'|\blagunas?\b|\b[oó]rden(?:es)? \d|\b[Ff]ichas? previas?\b|\b[Pp]rimera fila\b|\b[Ll]a web la vigila\b|\bCalendario\b|\bContradicciones\b')  # y estos, en la relación de una ficha con otras
ENLAZA = re.compile(r'(?:relacionad|complementa|mism[oa]s? |divergencia|contradice|contin[uú]a|actualiza|ampl[ií]a|sustituye|replica|usa |cita |toma )', re.I)
ORIGEN = re.compile(r'\s*\[(?:Recuperada|Payload|VERIFICADO)[^\]]*\]')
INCOMPLETA = re.compile(r'\s*\[[^\[\]]*\bno disponibles? en [^\[\]]*\]\.?|\s+Sin DOI\.(?=\s)')  # lo que le falta a una cita
LIBRE = 'Sin revisar'  # en la columna Validación: ha pasado el cotejo y la dirección no la ha mirado
CORTA = re.compile(r'(?:^|[\s(])(?:EE|UU|[A-ZÁÉÍÓÚÑ]|pp?|n|núm|arts?|vol|eds?|sec|cap|aprox|etc|Dr|Prof)\.$')


def en_frases(t):
    f = re.split(r'(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡«\d\[])', t)
    for i in range(len(f) - 1, 0, -1):
        if CORTA.search(f[i - 1]):  # «EE. UU. acumula…» es una sola frase
            f[i - 1:i + 1] = [f[i - 1] + ' ' + f[i]]
    return f


def sin_parentesis(t, marca):
    """Quita de cada paréntesis solo los trozos que llevan la marca, y el paréntesis si no queda ninguno."""
    n = 0

    def limpia(m):
        nonlocal n
        trozos = re.split(r';\s*', m[1])
        buenos = [x for x in trozos if not marca.search(x)]
        n += len(trozos) - len(buenos)
        return f' ({"; ".join(buenos)})' if buenos else ''
    return re.sub(r'\s*\(([^()]*)\)', lambda m: limpia(m) if marca.search(m[1]) else m[0], t), n


def sin_marcas(t, campo='', marca=MARCA):
    """Quita lo que la propia ficha declara sin comprobar: la frase entera o, dentro de un paréntesis, solo ese trozo.
    Devuelve el texto que se publica y cuántos trozos se han quitado. En la hoja no cambia nada."""
    if not marca.search(t):
        return t, 0
    corte = r';\s*' if norm(campo).startswith('idioma') else None
    t, n = sin_parentesis(t, marca)
    frases = re.split(corte, t) if corte else en_frases(t)
    buenas = [x for x in frases if not marca.search(x)]
    return ('; ' if corte else ' ').join(buenas).strip(), n + len(frases) - len(buenas)


def sin_apuntes(t):
    """De «Relación con fichas previas» deja lo que une la obra con otra y quita los recados: el plan de cobertura, si había
    ficha antes o en qué pestaña se anotó algo. Lo que sigue a un recado en la misma frase solo queda si enlaza con otra obra."""
    if not APUNTE.search(t):
        return t
    frases = []
    for frase in en_frases(sin_parentesis(re.sub(r'\s+anotada en Contradicciones\b', '', t), APUNTE)[0]):
        trozos = re.split(r';\s+(?![^(]*\))', frase)  # el punto y coma de dentro de un paréntesis no corta
        buenos = [x for k, x in enumerate(trozos) if not APUNTE.search(x) and (ENLAZA.match(x) or not any(map(APUNTE.search, trozos[:k])))]
        if buenos:
            x = '; '.join(buenos)
            frases.append(x[0].upper() + x[1:] + ('' if x[-1] in '.!?' else '.'))
    return ' '.join(frases)


def garantia_de(t):
    """De la «Evidencia» de un libro, solo por qué se tiene por riguroso. Dónde se comprobó lo enlaza su ficha de Colecciones."""
    m = re.search(r'\bMarca R\d: ([^|]+)', t)
    return m[1].strip() if m else '' if re.search(r'https?://|\|', t) else t


def publica(cab, i, c, libre=False):
    """Una celda como sale en la web: sin lo que la ficha declara sin comprobar y sin las notas del observatorio."""
    n, c = norm(cab[i]) if i < len(cab) else '', str(c)
    if n in ('estado web', 'detectada por', 'estatus') or n.startswith('relacion con') and (libre or norm(c).startswith(('semilla', 'desdoblada'))):
        return ''  # por qué pasos ha ido una ficha y qué se le corrigió es asunto interno
    if n == 'relacion con el proyecto':
        return ''  # qué hueco llena un libro o una colección se lo dice la tarea a la dirección
    if n == 'evidencia':
        c = garantia_de(c)
    if n == 'tipo de emisor':
        return c if re.match(r'\s*[ABC]\b', c) else ''
    if n == 'fuente':
        return re.sub(r'\s*\(fuera de la lista de fuentes\)\s*$', '', c)
    t = sin_marcas(c, n)[0]
    t = ORIGEN.sub('', sin_apuntes(t) if n.startswith('relacion con') else sin_marcas(t, n, RECADO)[0])
    if n.startswith('referencia apa'):
        return INCOMPLETA.sub('', t).strip()
    return re.sub(r'(^|\+ )\([a-e](?:\s*[+,y]\s*[a-e])*\)\s*', r'\1', t) if n.startswith(('metodologia', 'evidencia')) else t  # «(a + b)» ya sale como estatuto


def segunda_barrera(tabs):
    """Repite el filtro del Apps Script. Si algo no validado llegase, se descarta y se avisa."""
    limpio, avisos = {}, []
    validada = lambda v: norm(v).startswith(('validado', 'destacado'))
    for nombre in PESTANAS:
        v = tabs.get(nombre) or []
        if not v:
            limpio[nombre] = []
            continue
        cab, filas = v[0], [f for f in v[1:] if any(str(c).strip() for c in f)]
        if nombre in ('Registro', 'Informes', 'Libros', 'Contradicciones'):
            iv, iw = col(cab, 'Validación', True), col(cab, 'Estado web')
            if iv < 0:
                sys.exit(f'{nombre}: la respuesta no trae la columna Validación')
            buenas = [f for f in filas if validada(celda(f, iv)) and not norm(celda(f, iw)).startswith(('descartado', 'duplicado'))]
        elif nombre in ('Matriz', 'Calendario'):  # el Estado puede llevar detrás una nota de trabajo: solo sale la palabra
            ie, ic = col(cab, 'Estado', True), col(cab, 'Cambio propuesto') if nombre == 'Matriz' else -1
            vale = re.compile('validado' if nombre == 'Matriz' else 'validado|confirmado')
            buenas = [[vale.match(norm(c))[0].capitalize() if i == ie else c for i, c in enumerate(f)] for f in filas if ie >= 0 and vale.match(norm(celda(f, ie)))]
            if ic >= 0:
                cab, buenas = [c for i, c in enumerate(cab) if i != ic], [[c for i, c in enumerate(f) if i != ic] for f in buenas]
        elif nombre == 'Fuentes_libros':
            ie = col(cab, 'Estado', True)
            buenas = [f for f in filas if ie >= 0 and norm(celda(f, ie)).startswith('activa')]
        else:
            buenas = [f for f in filas if not any(norm(c).startswith('propuesta') for c in f)]
        if len(buenas) != len(filas) and nombre not in ('Matriz', 'Calendario'):
            avisos.append(f'{nombre}: {len(filas) - len(buenas)} filas no validadas retiradas')
        limpio[nombre] = [cab] + [[publica(cab, i, c) for i, c in enumerate(f)] for f in buenas]
    return limpio, avisos


def con_las_libres(tabs):
    """Suma a lo validado las fichas de artículos e informes que han pasado el cotejo y esperan a la dirección. Salen con
    «Sin revisar» en la columna Validación, que es lo que lee la web. Las prepara ingesta/hoja.py."""
    libres = leer(RAIZ / 'datos' / 'hoja' / 'sin_revisar.json', {}).get('tabs') or {}
    for n in ('Registro', 'Informes'):
        if not (v := libres.get(n)):
            continue
        cab, iv, ic = v[0], col(v[0], 'Validación', True), col(v[0], 'Clave de duplicado')
        ya = tabs.get(n) or [cab]
        claves = {norm(celda(f, col(ya[0], 'Clave de duplicado'))) for f in ya[1:]}
        orden = [col(cab, c, True) for c in ya[0]]  # por si las dos lecturas traen las columnas en otro orden
        tabs[n] = ya + [[celda(f, i) for i in orden] for f in v[1:] if celda(f, iv) == LIBRE and norm(celda(f, ic)) not in claves]
    return tabs


def leer_hoja(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'ase-construir/3.0'}), timeout=120) as r:
        d = json.loads(r.read().decode('utf-8'))
    if d.get('error') or not isinstance(d.get('tabs'), dict):
        raise RuntimeError(f'respuesta sin pestañas: {d.get("error") or str(d)[:200]}')
    return d['tabs']


def hoja(exigir):
    """Lo validado y el día en que se leyó. Con ASE_HOJA_URL se lee en directo; sin ella, vale lo que copió la tarea diaria."""
    url = os.environ.get('ASE_HOJA_URL', '').strip()
    if not url:
        copia = leer(RAIZ / 'datos' / 'hoja' / 'validado.json')
        if not copia:
            if exigir:
                sys.exit('Falta ASE_HOJA_URL')
            return {}, ''
        tabs, avisos = segunda_barrera(copia['tabs'])
        print(*('AVISO ' + a for a in avisos), sep='\n', end='\n' if avisos else '')
        return con_las_libres(tabs), copia['leida']
    try:
        tabs, avisos = segunda_barrera(leer_hoja(url))
        print(*('AVISO ' + a for a in avisos), sep='\n')
        return con_las_libres(tabs), dt.datetime.now(ZoneInfo('Europe/Madrid')).date().isoformat()
    except Exception as x:  # noqa: BLE001
        if exigir:
            sys.exit(f'No se pudo leer la hoja: {x}')
        print('AVISO sin hoja:', x)
        return {}, ''


# ---------- archivo diario ----------
RETIRADAS = {}  # las llena cargar(): salen en Método con su motivo


def cargar():
    dias, por_id = {}, {}
    sys.path.insert(0, str(RAIZ / 'ingesta'))
    from comun import retiradas
    from edicion import comprobar
    sin = retiradas()
    for f in sorted((RAIZ / 'datos' / 'archivo').glob('*/*.json')):
        d = leer(f)
        dias[d['dia']] = d
        for p in d['piezas']:
            p['dia'] = d['dia']
            if p['id'] in sin:
                RETIRADAS[p['id']] = {**{k: p[k] for k in ('titulo', 'fuente', 'url', 'dia')}, **{k: sin[p['id']][k] for k in ('motivo', 'fecha')}}
            else:
                por_id[p['id']] = p
        d['piezas'] = [p for p in d['piezas'] if p['id'] not in sin]
    ediciones, ficheros = {}, sorted((RAIZ / 'datos' / 'ediciones').glob('*.json'))
    for f in ficheros:
        x = leer(f)
        # las diez últimas se vuelven a revisar: una reseña que incumple EDICION.md no se publica, y el resto sí
        malas = {m.group(1): t for t in (comprobar(x['dia'], por_id)[0] if f in ficheros[-10:] else []) if (m := re.match(r'\[(\w+)\]', t))}
        buenas = []
        for r in x['piezas']:
            if r['id'] not in por_id or r['id'] in malas:
                print(f'AVISO {f.name}: no se publica la reseña {malas.get(r["id"]) or r["id"] + ", que no tiene pieza en el archivo"}')
                continue
            # quien reseña corrige los datos que faltaban y la clasificación automática, y el archivo entero lo recoge
            p = por_id[r['id']]
            p.update(r.get('corrige') or {})
            p.update({c: r[c] for c in ('ambitos', 'emisor', 'estatuto', 'escala') if r.get(c)})
            if r.get('escala'):
                p['detalle'] = r.get('detalle') or None
            buenas.append(r)
        if buenas and x['dia'] in dias:
            if not any(r.get('lugar') == 'apertura' for r in buenas):
                buenas[0]['lugar'] = 'apertura'
            if x.get('revisada'):  # el sello de la edición entera vale para cada una de sus reseñas; también puede haberlas selladas sueltas
                buenas = [{**r, 'revisada': r.get('revisada') or x['revisada']} for r in buenas]
            ediciones[x['dia']] = {**x, 'piezas': buenas}
    return dias, por_id, ediciones


PUBLICO = ('id', 'apartado', 'titulo', 'autores', 'n_autores', 'editores', 'fuente', 'fecha', 'url', 'doi', 'isbn', 'vol', 'num', 'pag', 'idioma', 'ambitos', 'escala', 'detalle', 'emisor', 'estatuto', 'abierto', 'ia', 'lista', 'solo_titulo', 'muestra', 'preguntas', 'microdatos', 'serie', 'coleccion', 'catalogo', 'puntos', 'publicada', 'dia', 'resena')


def compilar(dias, por_id, ediciones):
    for d, x in ediciones.items():
        for r in x['piezas']:
            if 'resena' not in por_id[r['id']]:
                por_id[r['id']]['resena'] = {**{k: v for k, v in r.items() if k not in ('id', 'lugar', 'corrige')}, 'dia': d, 'hecha': str(x.get('hecha') or d)[:10]}
    corta = lambda p, sin=(): {k: p[k] for k in PUBLICO if p.get(k) not in (None, '', []) and k not in sin}
    totales, meses, desde, partes = collections.Counter(), collections.defaultdict(list), {}, collections.defaultdict(list)
    indice, titulares, resenas, cifras = [], [], [], []
    for d in sorted(dias, reverse=True):
        X, ed = dias[d], ediciones.get(d)
        ps = X['piezas']
        for p in ps:
            a = p['apartado']
            totales[a] += 1
            desde[a] = d
            partes[a, d[:7]].append(corta(p))
            if d[:7] not in meses[a]:
                meses[a].append(d[:7])
        ap = next((r for r in ed['piezas'] if r.get('lugar') == 'apertura'), ed['piezas'][0]) if ed else None
        indice.append({'d': d, 'total': len(ps), 'n': dict(collections.Counter(p['apartado'] for p in ps)), **({'t': ap['titular'], 'id': ap['id'], 'r': len(ed['piezas'])} if ed else {}), **({'retro': True} if X.get('retro') else {})})
        if ed:
            for r in ed['piezas']:
                p = por_id[r['id']]
                titulares.append({'d': d, 't': r['titular'], 'o': p['titulo'], 'id': r['id'], 'a': p['apartado']})
                resenas.append({**corta(p), 'dia': d})
                for g in [r.get('cifra')] + (r.get('cifras') or []):
                    if g:
                        cifras.append({'d': d, 'id': r['id'], 'ambitos': r.get('ambitos') or p.get('ambitos') or [], 'g': g})
        if X.get('dato'):
            cifras.append({'d': d, 'ambitos': X['dato'].get('ambitos') or [], 'g': X['dato']['g']})
        fuera = [{**corta(por_id[r['id']], ('resena',))} for r in (ed['piezas'] if ed else []) if por_id[r['id']]['dia'] != d]
        escribir(f'datos/diario/dias/{d}.json', {'dia': d, 'retro': bool(X.get('retro')), 'pases': [{k: v for k, v in q.items() if k != 'cribado'} for q in X.get('pases', [])[-1:]], 'piezas': [corta(p, ('resena',)) for p in ps],
                 'dato': (X.get('dato') or {}).get('g'), 'edicion': {'hecha': ed.get('hecha'), 'revisada': ed.get('revisada'), 'piezas': [{**r, **({'pieza': next(f for f in fuera if f['id'] == r['id'])} if any(f['id'] == r['id'] for f in fuera) else {})} for r in ed['piezas']]} if ed else None})
    for (a, m), l in partes.items():
        escribir(f'datos/diario/apartados/{a}-{m}.json', l)
    # para el cielo de la portada, una muestra equilibrada del último mes: primero lo reseñado y después lo mejor puntuado
    ult = sorted((p for d in sorted(dias, reverse=True)[:30] for p in dias[d]['piezas']), key=lambda p: -p.get('puntos', 0) - 20 * ('resena' in p))
    cupo = {'libros': 60, 'articulos': 80, 'preprints': 35, 'informes': 40, 'encuestas': 30, 'normas': 5}
    cielo = [p for a, n in cupo.items() for p in [q for q in ult if q['apartado'] == a][:n]]
    escribir('datos/diario/cielo.json', [corta(p, ('resena',)) for p in cielo])
    escribir('datos/diario/resenas.json', resenas)
    escribir('datos/diario/cifras.json', cifras)
    # Método lo pide aparte: qué se ha corregido en cada pieza y qué se ha retirado, con su motivo
    todas = {**por_id, **RETIRADAS}
    escribir('datos/diario/enmiendas.json', {'cambios': [{**x, **{k: todas[x['id']][k] for k in ('titulo', 'url', 'dia')}} for x in leer(RAIZ / 'datos' / 'base' / 'enmiendas.json', []) if x['id'] in todas],
                                             'retiradas': sorted(RETIRADAS.values(), key=lambda x: (x['fecha'], x['motivo'], x['titulo']))})
    estado = leer(RAIZ / 'datos' / 'estado' / 'fuentes.json', {})
    hoy = indice[0]['d'] if indice else ''
    ahora = dt.datetime.now(ZoneInfo('Europe/Madrid')).isoformat(timespec='seconds')
    # la portada enseña la última edición escrita si es de hoy o de ayer; si no, el último día, aunque no tenga titulares
    con = next((x['d'] for x in indice if x.get('t')), '')
    portada = con if con and (dt.date.fromisoformat(hoy) - dt.date.fromisoformat(con)).days <= 1 else hoy
    I = {'version': ahora, 'hoy': hoy, 'portada': portada, 'dias': indice, 'totales': dict(totales), 'meses': dict(meses), 'desde': desde, 'titulares': titulares,
         'recogida': max((p['hora'] for X in dias.values() for p in X.get('pases', [])), default=''),
         'fuentes': [{'n': n, **{k: v.get(k) for k in ('ultima_lectura', 'ultima_novedad', 'aportadas', 'error', 'parcial') if v.get(k)}} for n, v in sorted(estado.items())],
         'oficial': leer(RAIZ / 'datos' / 'estado' / 'oficial.json', {}), 'correcciones': leer(RAIZ / 'datos' / 'correcciones.json', []), 'cola': leer(RAIZ / 'datos' / 'cola.json')}
    escribir('datos/diario/indice.json', I)
    return I, resenas


# ---------- revistas ----------
def compilar_revistas(por_id):
    """La lista de revistas que se leen cada día: su ficha, su último artículo y lo que han dado al archivo."""
    from lectores import LISTA, nombre_revista, titulo_revista
    from revistas import ESTADO, dias_callada
    cat, lec = leer(RAIZ / 'datos' / 'base' / 'revistas.json'), leer(RAIZ / 'datos' / 'estado' / 'fuentes.json', {})
    fichas, hoy = {f['issn']: f for f in cat['revistas']}, dt.datetime.now(ZoneInfo('Europe/Madrid')).date()
    por_nombre = {norm(x): r['issn'] for r in LISTA.values() for x in (r['n'], titulo_revista(r))}  # lo archivado antes de anotar el ISSN
    suyas = collections.defaultdict(list)
    for p in por_id.values():
        i = p.get('revista') or (por_nombre.get(norm(p['fuente'])) if p['apartado'] == 'articulos' else None)
        if i:
            suyas[i].append(p)

    def una(r):
        f, e, n = fichas.get(r['issn']), ESTADO.get(r['issn']) or {}, dias_callada(r, hoy)
        if not f:  # recién añadida en la hoja: ya se lee, pero nadie la ha medido
            f = {'url': r['url'] if str(r.get('url')).startswith('https://') else 'https://portal.issn.org/resource/ISSN/' + r['issn'], 'lenguas': [], 'nota': 'Sin medir todavía: la dirección la ha añadido después de la última medida.'}
        vias = [('Crossref', lec.get('Crossref, revistas de la lista'))] + ([('su web', lec.get(nombre_revista(r)))] if r.get('oai') else [])
        # algunas webs no responden a GitHub y sí a la tarea diaria: solo se avisa si fallan durante más de dos días
        malas = [v for v, x in vias if x and x.get('error') and ((hoy - dt.date.fromisoformat(x['ultima_lectura'][:10])).days > 2 if x.get('ultima_lectura') else x.get('fallos', 0) > 9)]
        l = sorted(suyas[r['issn']], key=lambda p: (p['dia'], p.get('fecha') or ''), reverse=True)
        return {'n': r.get('t') or r['n'], **{k: v for k, v in f.items() if k != 'issn' and not (k == 'revisada' and v < f.get('comprobada', ''))}, 'issn': r['issn'], 'vias': [v for v, _ in vias], 'ultimo': e.get('ultimo', ''), 'plazo': r.get('plazo'), **({'callada': n} if n else {}), **({'fallan': malas} if malas else {}),
                'archivo': len(l), 'recientes': [{'titulo': p['titulo'], 'url': p['url'], 'fecha': p.get('fecha', ''), 'dia': p['dia'], 'idioma': p['idioma'], 'ambitos': p.get('ambitos') or []} for i, p in enumerate(l) if i < 8 or p['dia'] >= str(hoy - dt.timedelta(10))]}  # la tarea semanal necesita ver toda la semana
    R = {k: v for k, v in cat.items() if k != 'revistas'}
    R.update(leida=max((x.get('ultima_lectura') or '' for n, x in lec.items() if n == 'Crossref, revistas de la lista'), default='')[:10], revistas=[una(r) for r in LISTA.values()])
    escribir('datos/revistas.json', R)
    return R


def pagina_revistas(R):
    """La misma lista en una página propia, para que se pueda leer y encontrar sin abrir la aplicación."""
    parte = lambda r: r['indice'][0] / r['indice'][1] * 100 if r.get('indice') else -1
    filas = ''.join(f'<tr><th scope="row"><a style="color:inherit" href="{e(r["url"])}" rel="noopener">{e(r["n"])}</a></th><td>{e(r["issn"])}</td><td class="n">{f"{parte(r):.{int(parte(r) < 1)}f}%".replace(".", ",") if r.get("indice") else "sin medir"}</td><td>{e(fecha_larga(r["ultimo"]) or "sin dato")}</td></tr>' for r in sorted(R['revistas'], key=parte, reverse=True))
    texto = f'{len(R["revistas"])} revistas y actas de congresos que ASE lee cada día, con la parte de sus artículos que trata de la inteligencia artificial desde {R["desde"]} y la fecha del último.'
    c = f'''<h1 style="font:700 clamp(32px,4.8vw,56px)/1.04 var(--tit)">Revistas sobre inteligencia artificial y sociedad</h1><p class="res__t" style="font-size:19px">{e(texto)}</p>
<div class="lim"><p><b>Cómo leerlo.</b> El porcentaje es una medida automática con datos de OpenAlex, del {e(fecha_larga(R["medido"]))}. No es una nota de calidad: en el conjunto de las ciencias sociales es el {R["conjunto"][0] / R["conjunto"][1] * 100:.0f}%.</p></div>
<div class="scroll"><table><thead><tr><th scope="col">Revista</th><th scope="col">ISSN</th><th scope="col" class="n">Sobre la IA</th><th scope="col">Último artículo</th></tr></thead><tbody>{filas}</tbody></table></div>'''
    escribir('revistas/index.html', pagina('revistas/', 'Revistas sobre inteligencia artificial y sociedad', texto, c, '#revistas', {'@type': 'WebPage', 'mainEntity': {'@type': 'Dataset', 'name': 'Revistas sobre inteligencia artificial y sociedad', 'description': texto, 'url': DIR + 'revistas/', 'isAccessibleForFree': True, 'creator': OBSERVATORIO, 'dateModified': R['leida'] or R['medido'], 'distribution': {'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': DIR + 'datos/revistas.json'}}}))
    return [('revistas/', R['leida'] or R['medido'])]


# ---------- series y registros ----------
def compilar_series():
    """Une la ficha de cada serie, que se escribe a mano, con lo que el programa lee cada día."""
    from series import antigua  # la carpeta ingesta/ ya está en la ruta: la pone cargar()
    cat, est, lec = leer(RAIZ / 'datos' / 'base' / 'series.json'), leer(RAIZ / 'datos' / 'estado' / 'series.json', {}), leer(RAIZ / 'datos' / 'estado' / 'fuentes.json', {})
    hoy = dt.datetime.now(ZoneInfo('Europe/Madrid')).date()

    def une(s):
        x, f = est.get(s['id']) or {}, lec.get(s['nombre'] + ' (serie)') or {}
        ult = (f.get('ultima_lectura') or '')[:10]
        if x.get('edicion') == s['ultima']['edicion']:
            x = {**x, 'fecha': x.get('fecha') or s['ultima']['fecha']}  # hay fuentes que dicen la edición y no el día
        caida = f.get('error') and (not ult or (hoy - dt.date.fromisoformat(ult)).days > 2)  # un fallo suelto no es una caída
        return {**{k: v for k, v in s.items() if k not in ('apartado', 'vigila') and not (k == 'revisada' and v < s['comprobada'])}, 'ahora': {k: x[k] for k in ('edicion', 'fecha', 'url', 'n', 'nota') if x.get(k)}, 'lectura': ult, **({'antigua': True} if antigua(s, x.get('edicion')) else {}), **({'error': f['error']} if caida else {}), **({'parcial': f['parcial']} if f.get('parcial') else {}),
                'cambios': [{**{k: c[k] for k in ('d', 'edicion', 'fecha', 'n', 'ia', 'texto') if k in c}, 'url': c.get('url') or x.get('url') or s['url']} for c in reversed(x.get('cambios') or []) if c.get('texto')]}
    S = {'comprobado': cat['comprobado'], 'sin_respuesta': cat['sin_respuesta'], 'series': [une(s) for s in cat['series']], 'contexto': [une(s) for s in cat['contexto']]}
    S['cambios'] = sorted(({'id': s['id'], 'nombre': s['nombre'], **c} for s in S['series'] + S['contexto'] for c in s['cambios']), key=lambda c: (c['d'], str(c.get('fecha'))), reverse=True)[:60]
    escribir('datos/series.json', S)
    return S


CAMPOS_SERIE = [('poblacion', 'A quién o qué cuenta'), ('lugar', 'Dónde'), ('muestra', 'Tamaño'), ('seleccion', 'Cómo se elige'), ('modo', 'Cómo se recoge'), ('campo', 'Cuándo'), ('pregunta', 'Qué recoge sobre la IA'), ('definicion', 'Cómo define la IA'), ('denominador', 'Sobre qué total'), ('primera', 'Primera edición'),
                ('periodicidad', 'Cada cuánto'), ('proxima', 'Próxima edición'), ('rupturas', 'Cambios de método'), ('financiacion', 'Quién lo paga'), ('microdatos', 'Microdatos'), ('acceso', 'Acceso'), ('se_mira', 'Qué se mira cada día')]


def paginas_series(S):
    """Una página propia por serie, para que se pueda enlazar y encontrar sin abrir la aplicación."""
    rutas = []
    for s in S['series'] + S['contexto']:
        a, ruta = s['ahora'], f'serie/{s["id"]}/'
        ed, f = a.get('edicion') or s['ultima']['edicion'], fecha_larga(a.get('fecha') if a.get('edicion') else s['ultima']['fecha'])
        ed = ed if not f or norm(f) in norm(ed) else f'{ed}, publicada {"en" if len(f.split()) < 5 else "el"} {f}'
        aviso = f'<p class="critica">Hay una edición nueva, {e(a["edicion"])}. Esta ficha describe la de {e(s["ultima"]["edicion"])} y está por actualizar. <a href="{e(a.get("url") or s["url"])}" rel="noopener" style="color:inherit">Abrir la edición nueva</a></p>' if s.get('antigua') else ''
        rec, encuesta = '; '.join(f'{miles(v)} {q}' for v, q in a.get('n') or []), s['naturaleza'].startswith('Muestra')
        filas = [('Última edición', ed)] + ([('Último dato' if encuesta else 'Recuento', f'{rec}. Leído el {fecha_larga(s["lectura"])}')] if rec and s['lectura'] else []) + [(r, s[c]) for c, r in CAMPOS_SERIE if s.get(c) and not (c == 'muestra' and rec and not encuesta)]  # en un registro, el recuento de hoy sustituye al de la ficha
        enlaces = [(s['url'], 'Abrir la fuente')] + [(s[c], r) for c, r in (('metodo', 'Método'), ('datos', 'Datos')) if s.get(c) and s[c] != s['url']]
        c = f'''<div class="resena"><div><p class="que"><span>Serie vigilada</span><span>{e(s["lugar"])}</span></p><h1 style="font:700 clamp(32px,4.8vw,56px)/1.04 var(--tit)">{e(s["nombre"])}</h1><p class="ficha-quien">{e(s["productor"])}</p>
<p class="res__t" style="font-size:19px"><b>Qué mide.</b> {e(s["mide"])}</p><p class="res__t" style="font-size:19px"><b>Qué límites tiene.</b> {e(s["limites"])}</p>{aviso}
<p class="chips">{"".join(f'<a class="boton{"" if i else " boton--lleno"}" href="{e(u)}" rel="noopener">{e(r)}</a>' for i, (u, r) in enumerate(enlaces))}</p>
<div class="lim"><p><b>De dónde sale esta página.</b> Ficha redactada con IA a partir del documento del productor y comprobada el {e(fecha_larga(s["comprobada"]))}. La edición y los recuentos los lee un programa cada día. {"Validada por la dirección el " + e(fecha_larga(s["revisada"])) if s.get("revisada") else "La dirección no la ha revisado"}.</p></div></div>
<div><dl class="ficha2">{"".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in filas)}</dl>{"<h2 style='font-size:26px'>Cambios vistos</h2><ul class='met__r'>" + "".join(f"<li><b>{e(fecha_larga(c['d']))}.</b> {e(c['texto'])}.</li>" for c in s["cambios"]) + "</ul>" if s["cambios"] else ""}</div></div>'''
        conjunto = {'@type': 'Dataset', 'name': s.get('original') or s['nombre'], 'description': s['mide'] + ' ' + s['limites'], 'creator': {'@type': 'Organization', 'name': s['productor']}, 'spatialCoverage': s['lugar'], 'url': s['url']}
        escribir(ruta + 'index.html', pagina(ruta, s['nombre'], f'{s["mide"]} {s["limites"]}', c, f'#series-{s["id"]}', {'@type': 'WebPage', 'about': conjunto}))
        rutas.append((ruta, max([c['d'] for c in s['cambios']] + [s['comprobada']])))
    return rutas


# ---------- colecciones de libros ----------
def compilar_colecciones(tabs, leida):
    """Une la ficha de cada colección, que se escribe a mano, con los volúmenes que el programa ve cada día."""
    cat, est, lec = leer(RAIZ / 'datos' / 'base' / 'colecciones.json'), leer(RAIZ / 'datos' / 'estado' / 'colecciones.json', {}), leer(RAIZ / 'datos' / 'estado' / 'fuentes.json', {})
    hoy = dt.datetime.now(ZoneInfo('Europe/Madrid')).date()

    def cambio(c, v):
        q = f'Sale «{v["t"]}» en la colección {c["nombre"]}' if v.get('ia') else f'{c["nombre"]} publica «{v["t"]}»' + (', que no trata de la IA según su presentación' if v.get('ia') is False else '. Falta comprobar si trata de la IA')
        return {'d': v['d'], 'fecha': v.get('f') or '', 'texto': q, 'url': v['u'], 'ia': v.get('ia')}

    # lo que la dirección aprueba en la hoja de trabajo: «Activa» en una colección, «Validado» en un libro
    A, L = tabs.get('Fuentes_libros') or [[]], tabs.get('Libros') or [[]]
    ie, ii = col(A[0], 'Estado', True), col(L[0], 'ISBN')
    activas = {norm(f[0]): (re.search(r'20\d\d-\d\d-\d\d', str(celda(f, ie))) or [leida])[0] for f in A[1:]}
    validos = {re.sub(r'\D', '', str(celda(f, ii))) for f in L[1:]} if ii >= 0 else set()

    def une(c):
        x, f = est.get(c['id']) or {}, lec.get(c['nombre'] + ' (colección)') or {}
        ult = x.get('lectura') or ''
        caida = f.get('error') and (not ult or (hoy - dt.date.fromisoformat(ult)).days > 2)  # un fallo suelto no es una caída
        return {**{k: v for k, v in c.items() if k != 'lector'}, **({'revisada': activas[norm(c['nombre'])]} if norm(c['nombre']) in activas else {}), 'lectura': ult, **({'error': f['error']} if caida else {}), 'vols': [{k: v[k] for k in ('t', 'a', 'f', 'u', 'ia', 'd') if v.get(k) not in (None, '')} for v in x.get('vols') or []],
                'espera': [{k: v[k] for k in ('t', 'a', 'f', 'u') if v.get(k)} for v in x.get('espera') or []], 'cambios': [cambio(c, v) for v in x.get('vols') or [] if v.get('d')]}
    S = {'comprobado': cat['comprobado'], 'colecciones': [une(c) for c in cat['colecciones']], 'obras': [{**o, **({'validada': True} if validos & set(o['isbn']) else {})} for o in cat['obras']]}
    S['cambios'] = sorted(({'id': c['id'], 'nombre': c['nombre'], **x} for c in S['colecciones'] for x in c['cambios']), key=lambda x: (x['d'], x['fecha']), reverse=True)[:60]
    escribir('datos/colecciones.json', S)
    return S


CENTRALIDAD = {'nuclear': 'La colección entera trata de la IA', 'linea': 'La IA es una de sus líneas'}


def paginas_colecciones(S):
    """Una página propia por colección, para que se pueda enlazar y encontrar sin abrir la aplicación."""
    rutas = []
    for c in S['colecciones']:
        ruta, v = f'coleccion/{c["id"]}/', c['vols'][0] if c['vols'] else None
        filas = [('Editorial', c['editorial']), ('Dirección', c['direccion']), ('Lugar de la IA', CENTRALIDAD[c['centralidad']]), ('Proporción', f'{c["cuota"][0]} de {c["cuota"][1]} {c["cuota_como"]}'), ('ISSN', ', '.join(c.get('issn') or [])),
                 ('Último volumen', f'{v["t"]}. {fecha_larga(v.get("f"))}' if v else ''), ('Última lectura', fecha_larga(c['lectura']))]
        lista = lambda l: '<ul class="met__r">' + ''.join(f'<li><a href="{e(x["u"])}" rel="noopener">{e(x["t"])}</a>. {e(". ".join(y for y in (x.get("a"), fecha_larga(x.get("f"))) if y))}.</li>' for x in l) + '</ul>'
        cuerpo = f'''<div class="resena"><div><p class="que"><span>Colección vigilada</span><span>{e(c["editorial"])}</span></p><h1 style="font:700 clamp(32px,4.8vw,56px)/1.04 var(--tit)">{e(c["nombre"])}</h1><p class="ficha-quien">{e(c["direccion"])}</p>
<p class="res__t" style="font-size:19px"><b>Qué publica.</b> {e(c["publica"])}</p><p class="res__t" style="font-size:19px"><b>Qué garantías da.</b> {e(c["garantias"])}</p>
<p class="chips"><a class="boton boton--lleno" href="{e(c["url"])}" rel="noopener">Abrir la colección</a></p>
<div class="lim"><p><b>De dónde sale esta página.</b> Ficha redactada con IA a partir de la página de la editorial y comprobada el {e(fecha_larga(S["comprobado"]))}. Los volúmenes los lee un programa cada día. {"Validada por la dirección el " + e(fecha_larga(c["revisada"])) if c.get("revisada") else "La dirección no la ha revisado"}.</p></div></div>
<div><dl class="ficha2">{"".join(f"<dt>{e(k)}</dt><dd>{e(x)}</dd>" for k, x in filas if x)}</dl>{"<h2 style='font-size:26px'>Anunciados</h2>" + lista(c["espera"]) if c["espera"] else ""}<h2 style="font-size:26px">Volúmenes desde 2022</h2>{lista(c["vols"])}</div></div>'''
        datos = {'@type': 'WebPage', 'about': {'@type': 'BookSeries', 'name': c['nombre'], 'url': c['url'], 'publisher': {'@type': 'Organization', 'name': c['editorial']}, **({'issn': c['issn'][0]} if c.get('issn') else {})}}
        escribir(ruta + 'index.html', pagina(ruta, c['nombre'], f'{c["publica"]} {c["garantias"]}', cuerpo, f'#colecciones-{c["id"]}', datos))
        rutas.append((ruta, max([x['d'] for x in c['cambios']] + [S['comprobado']])))
    return rutas


# ---------- páginas propias ----------
def firma(p, y=' y ', mas='más'):
    l = [' '.join(x for x in (a[1:2] + a[:1]) if x) for a in p.get('autores') or p.get('editores') or []]
    n = p.get('n_autores') or len(l)
    return '' if not l else l[0] + f'{y}{n - 1} {mas}' if len(l) > 3 else y.join([', '.join(l[:-1])] * (len(l) > 1) + l[-1:])


def en_su_lengua(p):
    """El título de una obra lleva marcada su lengua, y así no se traduce. El de una serie sale de una plantilla y sí se traduce."""
    return '' if p.get('serie') else f' lang="{p["idioma"]}"'


def de_quien(p, **k):
    q = firma(p, **k)
    return '. '.join(x for x in ([q] if q else []) + [p['fuente'], fecha_larga(p.get('fecha'))] if x)


def coins(p):
    """La obra reseñada, dicha para un gestor de referencias (COinS): al abrir la página, Zotero ofrece guardarla con su autoría y su DOI.
    No van etiquetas «citation_» a propósito: un buscador académico tomaría la reseña por la obra."""
    clase = {'articulos': ('journal', 'genre', 'article'), 'libros': ('book', 'genre', 'book'), 'informes': ('book', 'genre', 'report'), 'preprints': ('dc', 'type', 'preprint')}.get(p['apartado'], ('dc', 'type', 'document'))
    doi, art = p.get('doi'), clase[0] == 'journal'
    k = [('ctx_ver', 'Z39.88-2004'), ('rft_val_fmt', 'info:ofi/fmt:kev:mtx:' + clase[0]), ('rft.' + clase[1], clase[2]), ('rft_id', 'info:doi/' + doi if doi else p['url']),
         ('rft.atitle' if art else 'rft.btitle' if clase[0] == 'book' else 'rft.title', p['titulo']), ('rft.jtitle' if art else 'rft.publisher', p['fuente']), ('rft.date', p.get('fecha')),
         ('rft.volume', p.get('vol')), ('rft.issue', p.get('num')), ('rft.pages', p.get('pag')), ('rft.isbn', p.get('isbn')), ('rft.language', p.get('idioma'))] + [('rft.au', ', '.join(a)) for a in p.get('autores') or []]
    return f'<span class="Z3988" aria-hidden="true" title="{e(urllib.parse.urlencode([(a, b) for a, b in k if b]))}"></span>'


def aviso_ia(ed):
    """Lo primero que se lee de un texto de la edición cuando sale de la web: en buscadores, tarjetas al compartir y canales. El Reglamento de
    IA pide decirlo, como muy tarde, en la primera exposición (artículo 50, apartados 4 y 5)."""
    return 'Texto redactado con IA y validado por la dirección. ' if ed.get('revisada') else 'Texto redactado con IA, sin revisar por la dirección. '


def entrada(t, n=300):
    """El principio de un texto para la descripción de su página: las frases enteras que caben. Nunca corta una palabra."""
    if len(t) <= n:
        return t
    s = ''
    for f in en_frases(t):
        if len(s) + len(f) + 1 > n:
            break
        s = f'{s} {f}'.strip()
    return s or t[:n - 1].rsplit(' ', 1)[0].rstrip(' ,;:') + '…'


def con_aviso(x, texto):
    """El texto con su aviso de IA: delante mientras la dirección no lo haya validado y detrás cuando lleva su sello."""
    return f'{texto} {aviso_ia(x).strip()}' if x.get('revisada') else aviso_ia(x) + texto


CON_IA = {'digitalSourceType': 'https://schema.org/TrainedAlgorithmicMediaDigitalSource'}  # lo mismo, dicho para las máquinas
OBSERVATORIO = {'@type': 'Organization', 'name': 'Observatorio ASE', 'url': DIR}


def pagina(ruta, titulo, resumen, cuerpo, spa, datos=None, tipo='article', con_ia=None):
    """Una página propia. `con_ia` es la reseña o la edición de la que sale el resumen: con ella, la descripción lleva el aviso de texto hecho
    con IA. La imagen es la general; prensa/tarjetas.py pone la de cada página cuando la tiene hecha."""
    base = '../' * ruta.count('/')
    desc = con_aviso(con_ia, entrada(resumen)) if con_ia else entrada(resumen)
    ld = {'@context': 'https://schema.org', '@type': 'WebPage' if tipo == 'website' else 'Article', 'headline': titulo, 'description': con_aviso(con_ia, resumen) if con_ia else resumen, 'inLanguage': 'es', 'url': DIR + ruta, 'author': OBSERVATORIO, 'publisher': {'@type': 'Organization', 'name': 'ASE, Algoritmos, Sociedad y Evidencia'}, **(datos or {})}
    ld = json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')
    return f'''<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>{e(titulo)}. ASE</title><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{e(desc)}"><meta name="robots" content="max-image-preview:large"><link rel="canonical" href="{DIR}{ruta}"><link rel="alternate" hreflang="es" href="{DIR}{ruta}"><link rel="alternate" hreflang="en" href="{DIR}en/{ruta}"><meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="{tipo}"><meta property="og:url" content="{DIR}{ruta}"><meta property="og:site_name" content="ASE. Algoritmos, Sociedad y Evidencia"><meta property="og:image" content="{DIR}ase.png"><meta name="twitter:card" content="summary_large_image">
<link rel="alternate" type="application/rss+xml" title="ASE, edición diaria" href="{base}canales/diario.xml"><link rel="icon" href="{base}icono.svg"><link rel="stylesheet" href="{base}css/base.css"><link rel="stylesheet" href="{base}css/vistas.css"><link rel="stylesheet" href="{base}css/diario.css">
<script type="application/ld+json">{ld}</script></head>
<body><header class="cab"><a class="cab__marca" href="{base}" aria-label="ASE, ir a la portada"><svg viewBox="0 0 32 32" style="width:34px" aria-hidden="true"><path d="M4 23a12 12 0 0 1 24 0h-6.5a5.5 5.5 0 0 0-11 0z" fill="currentColor"/></svg><b>ASE</b></a><nav class="cab__nav cab__nav--fija" aria-label="Secciones"><a href="{base}">Hoy</a><a href="{base}hemeroteca/">Hemeroteca</a><a href="{base}metodo/">Método</a><a href="{base}en/{ruta}" hreflang="en" lang="en">English</a></nav></header>
<main class="cont cuerpo" id="contenido">{cuerpo}<p><a class="boton boton--lleno" href="{base}{spa}">Abrir en la web del observatorio</a></p></main>
<footer class="pie"><div class="cont pie__c"><p class="pie__n">Observatorio ASE</p><p>Dirección: Juan Sebastián Fernández-Prados, Universidad de Almería. Selección automática y reseñas redactadas con IA, sin revisar por la dirección salvo aviso.</p></div></footer>
<script src="{base}js/infografia.js"></script><script>document.querySelectorAll('[data-if]').forEach(function(x){{var f=infografia(JSON.parse(x.dataset.if),{{tema:x.dataset.tema||'claro',titulo:'h2'}});if(f)x.replaceChildren(f)}})</script></body></html>
'''


def compilar_portadas():
    """Las portadas y primeras páginas con licencia para enseñarlas, y su ficha. Las busca ingesta/portadas.py."""
    P = {i: x for i, x in leer(RAIZ / 'datos' / 'portadas' / 'indice.json', {}).items() if (RAIZ / 'datos' / 'portadas' / x['f']).exists()}
    (SALIDA / 'portadas').mkdir(exist_ok=True)
    for f in {x['f'] for x in P.values()}:
        shutil.copy2(RAIZ / 'datos' / 'portadas' / f, SALIDA / 'portadas' / f)
    escribir('datos/portadas.json', {i: {k: x[k] for k in ('f', 'k', 'l', 'lu', 'w', 'h') if k in x} for i, x in P.items()})
    return P


def figura(P, p, base):
    x = P.get(p['id'])
    if not x:
        return ''
    que = 'Portada' if x['k'] == 'cubierta' else 'Primera página'
    lic = f'<a href="{e(x["lu"])}" rel="noopener license">{e(x["l"])}</a>' if x.get('lu') else e(x['l'])
    return f'<figure class="resena__p"><a href="{e(p["url"])}" rel="noopener"><img class="cub cub--foto" src="{base}portadas/{x["f"]}" width="{x["w"]}" height="{x["h"]}" alt="{que} de «{e(p["titulo"])}»"></a><figcaption class="cub__l">{que} del original. {lic}.</figcaption></figure>'


def hueco_grafico(g, tema='albero'):
    """El dibujo lo hace infografia.js, con un título de segundo nivel, el que sigue al de la página. Sin JavaScript queda la frase con su fuente."""
    return f'<div data-tema="{tema}" data-if="{e(json.dumps(g, ensure_ascii=False))}"><p class="lim"><b>{e(g["titulo"])}</b> Fuente: {e(g["fuente"])}.</p></div>' if g else ''


def seguir(r, d, todas, nombres):
    """Lo que se enlaza al pie de una reseña: su edición, su ámbito en la biblioteca y otras tres, las más recientes que comparten ámbito."""
    amb = set(r.get('ambitos') or [])
    otras = sorted((x for x in todas if x['id'] != r['id']), key=lambda x: (not amb & set(x.get('ambitos') or []), todas.index(x)))[:3]
    l = [f'<a href="../../dia/{d}/">Edición del {e(fecha_larga(d))}</a>'] + [f'<span>En la biblioteca:</span> <a href="../../biblioteca/#lecturas-orden-{n}">{e(nombres[n])}</a>' for n in (r.get('ambitos') or [])[:1]] + [f'<a href="../{x["id"]}/">{e(x["titular"])}</a>' for x in otras]
    return '<nav aria-label="Seguir leyendo"><h2 style="font-size:26px">Seguir leyendo</h2><ul class="met__r">' + ''.join(f'<li>{x}</li>' for x in l) + '</ul></nav>'


VALIDADA = '<span class="sello sello--ok">Validada</span>'


def quien_revisa(ed):
    """Qué parte de una edición ha validado la dirección, dicho en su página."""
    n = sum(1 for r in ed['piezas'] if r.get('revisada'))
    return 'revisadas por la dirección.' if n == len(ed['piezas']) else 'sin revisar por la dirección salvo las que llevan su sello.' if n else 'sin revisar por la dirección.'


def paginas(dias, por_id, ediciones, portadas):
    rutas, corregidas = [], leer(RAIZ / 'datos' / 'correcciones.json', [])
    todas, nombres = [r for d in sorted(ediciones, reverse=True) for r in ediciones[d]['piezas']], {o['n']: o['largo'] for o in leer(RAIZ / 'datos' / 'base' / 'portada.json')['ordenes']}
    for d, X in dias.items():
        ed = ediciones.get(d)
        ap = next((r for r in ed['piezas'] if r.get('lugar') == 'apertura'), ed['piezas'][0]) if ed else None
        partes = [f'<h1 style="font:700 clamp(30px,4.4vw,48px)/1.06 var(--tit)">{e(dia_largo(d).capitalize())}</h1><p class="nota">{len(X["piezas"])} piezas nuevas' + (f' y {len(ed["piezas"])} reseñas' if ed else '') + '.</p>' + (f'<p class="lim">Selección automática y reseñas redactadas con IA a partir de cada fuente, {quien_revisa(ed)} <a href="../../metodo/">Cómo se hace</a>.</p><!--boletin--><!--podcast-->' if ed else '')]
        for r in ed['piezas'] if ed else []:
            p = por_id[r['id']]
            partes.append(f'<article class="nota1" style="grid-column:auto"><p class="que"><span>{APARTADOS[p["apartado"]][1]}</span>{VALIDADA if r.get("revisada") else ""}</p><h2 style="font-size:clamp(24px,2.8vw,34px)"><a style="color:inherit" href="../../resena/{r["id"]}/">{e(r["titular"])}</a></h2><p class="res__t">{e(r["resena"])}</p><p class="deq">{e(de_quien(p))}. <a href="{e(p["url"])}" rel="noopener">Leer la fuente</a></p></article>')
        if X.get('dato'):
            partes.append(hueco_grafico(X['dato']['g'], 'noche'))
        for a, (n, _) in APARTADOS.items():
            l = [p for p in X['piezas'] if p['apartado'] == a]
            if l:
                partes.append(f'<section><h2 style="font-size:28px">{n}</h2><ul class="met__r">' + ''.join(f'<li><a href="{e(p["url"])}" rel="noopener"{en_su_lengua(p)}>{e(p["titulo"])}</a>. {e(de_quien(p))}.</li>' for p in l) + '</ul></section>')
        ruta = f'dia/{d}/'
        escribir(ruta + 'index.html', pagina(ruta, ap['titular'] if ap else 'Novedades del ' + dia_largo(d), ap['resena'] if ap else f'{len(X["piezas"])} piezas nuevas sobre inteligencia artificial y sociedad.', '\n'.join(partes), f'#dia-{d}', {'datePublished': d, **(CON_IA if ed else {})}, con_ia=ed))
        rutas.append((ruta, d))
        for r in ed['piezas'] if ed else []:
            p = por_id[r['id']]
            ruta = f'resena/{r["id"]}/'
            cambio = max([d, r.get('revisada') or ''] + [x['fecha'] for x in corregidas if x.get('id') == r['id']])  # la última vez que cambió lo que dice
            base = {'resumen': 'del resumen de la obra', 'texto': 'del texto completo', 'pagina': 'de la página oficial de presentación', 'datos': 'de los datos oficiales'}.get(r.get('base'), 'de la fuente enlazada')
            c = f'''<div class="resena"><div><p class="que"><span>{APARTADOS[p["apartado"]][1]}</span><span>{e(p["fuente"])}</span></p><h1 style="font:700 clamp(32px,4.8vw,56px)/1.04 var(--tit)">{e(r["titular"])}</h1><p class="res__t" style="font-size:19px">{e(r["resena"])}</p><p class="deq"><b{en_su_lengua(p)}>{e(p["titulo"])}</b>. {e(de_quien(p))}.</p>{coins(p)}<p><a class="boton" href="{e(p["url"])}" rel="noopener">Leer la fuente</a></p>
<div class="lim"><p><b>De dónde sale esta página.</b> Reseña redactada con IA el {e(fecha_larga(str(ed.get('hecha') or d)[:10]))} a partir {base}. {"Validada por la dirección el " + e(fecha_larga(r["revisada"])) if r.get("revisada") else "La dirección no la ha revisado"}.</p>{"".join(f'<p><b>Corregida el {e(fecha_larga(x["fecha"]))}.</b> {e(x["texto"])}</p>' for x in corregidas if x.get("id") == r["id"])}</div>{seguir(r, d, todas, nombres)}</div><div>{figura(portadas, p, "../../")}{hueco_grafico(r.get("cifra"))}{"".join(hueco_grafico(g, "claro") for g in r.get("cifras") or [])}</div></div>'''
            escribir(ruta + 'index.html', pagina(ruta, r['titular'], r['resena'], c, f'#resena-{r["id"]}', {'datePublished': d, 'dateModified': cambio, 'isBasedOn': p['url'], **CON_IA}, con_ia=r))
            rutas.append((ruta, cambio))
    return rutas


def canales(dias, por_id, ediciones, resenas, series, colecciones):
    rfc = lambda d, h='07:00:00': dt.datetime.fromisoformat(f'{d}T{h}').replace(tzinfo=ZoneInfo('Europe/Madrid')).strftime('%a, %d %b %Y %H:%M:%S %z')

    def canal(nombre, titulo, desc, items):
        cuerpo = ''.join(f'<item><title>{e(t)}</title><link>{e(u)}</link><guid isPermaLink="{"true" if u.startswith(DIR) else "false"}">{e(g)}</guid><pubDate>{rfc(d)}</pubDate><description>{e(x)}</description>{f"<!--boletin {d}-->" if nombre == "diario" and d in ediciones else ""}</item>\n' for t, u, g, d, x in items)
        escribir(f'canales/{nombre}.xml', f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>{e(titulo)}</title><link>{DIR}</link><atom:link href="{DIR}canales/{nombre}.xml" rel="self" type="application/rss+xml"/><description>{e(desc)}</description><language>es</language>\n{cuerpo}</channel></rss>\n')
    ult = [d for i, d in enumerate(sorted(dias, reverse=True)) if i or d in ediciones]  # el día en curso entra en el canal cuando ya tiene edición
    canal('diario', 'ASE, edición diaria', 'Lo nuevo sobre inteligencia artificial y sociedad. Selección automática y textos redactados con IA, sin revisar por la dirección.', [((ediciones[d]['piezas'][0]['titular'] if d in ediciones else 'Novedades del ' + dia_largo(d)), f'{DIR}dia/{d}/', f'{DIR}dia/{d}/', d, aviso_ia(ediciones[d]) + '. '.join(r['titular'] for r in ediciones[d]['piezas']) + '.' if d in ediciones else f'{len(dias[d]["piezas"])} piezas nuevas.') for d in ult[:30]])
    canal('resenas', 'ASE, reseñas', 'Reseñas breves redactadas con IA a partir de cada fuente.', [(p['resena']['titular'], f'{DIR}resena/{p["id"]}/', f'{DIR}resena/{p["id"]}/', p['dia'], con_aviso(p['resena'], p['resena']['resena'])) for p in resenas[:80]])
    canal('series', 'ASE, series y registros', 'Ediciones nuevas y cambios de recuento en las encuestas, estadísticas y registros sobre IA que se vigilan cada día.', [(c['texto'], f'{DIR}serie/{c["id"]}/', f'ase:{c["id"]}:{c["d"]}', c['d'], f'{c["nombre"]}.') for c in series['cambios']])
    canal('colecciones', 'ASE, colecciones de libros', 'Volúmenes nuevos en las colecciones académicas sobre IA y sociedad que se miran cada día.', [(c['texto'], c['url'], f'ase:{c["id"]}:{c["url"]}', c['d'], f'{c["nombre"]}. {fecha_larga(c["fecha"])}.') for c in colecciones['cambios']])
    for a, (n, _) in APARTADOS.items():
        canal(a, f'ASE, {n.lower()}', f'{n} sobre inteligencia artificial y sociedad, tal como entran en el archivo.', [(p['titulo'], p['url'], 'ase:' + p['id'], d, de_quien(p) + '.') for d in ult[:45] for p in dias[d]['piezas'] if p['apartado'] == a][:100])


# ---------- montaje ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--exigir-hoja', action='store_true', help='falla si no puede leer la hoja')
    a = ap.parse_args()
    tabs, leida = hoja(a.exigir_hoja)
    ahora = dt.datetime.now(ZoneInfo('Europe/Madrid'))
    if SALIDA.exists():
        shutil.rmtree(SALIDA)
    shutil.copytree(RAIZ / 'web', SALIDA)
    shutil.copytree(RAIZ / 'sitio', SALIDA, dirs_exist_ok=True)
    for f in (RAIZ / 'datos' / 'base').glob('*.json'):
        escribir('datos/' + f.name, leer(f))
    escribir('datos/hoja.json', {'lectura': leida, 'tabs': tabs})
    avisos = leer(RAIZ / 'datos' / 'base' / 'buscadores.json')
    if avisos['activo']:  # con este fichero, los buscadores saben que quien avisa es el dueño del sitio. La clave es pública
        (SALIDA / f'{avisos["clave"]}.txt').write_text(avisos['clave'], encoding='utf-8')
    escribir('datos/boletines.json', {})  # lo rellena prensa/boletin.py cuando ha hecho los PDF
    escribir('datos/episodios.json', {})  # y este, prensa/podcast.py, con los audios ya hechos
    dias, por_id, ediciones = cargar()
    I, resenas = compilar(dias, por_id, ediciones)
    S, C, R = compilar_series(), compilar_colecciones(tabs, leida), compilar_revistas(por_id)
    P = compilar_portadas()
    rutas = paginas(dias, por_id, ediciones, P) + paginas_series(S) + paginas_colecciones(C) + pagina_revistas(R)
    canales(dias, por_id, ediciones, resenas, S, C)
    v = ahora.strftime('%Y%m%d%H%M')
    ind = (SALIDA / 'index.html').read_text(encoding='utf-8')
    ind = re.sub(r'((?:src|href)="(?:js|css)/[\w-]+\.(?:js|css))"', rf'\1?v={v}"', ind)
    if 'ASE_PUBLICO' not in ind:
        sys.exit('La plantilla no activa el modo público')
    import secciones  # aquí y no arriba: usa este mismo programa
    rutas = secciones.escribir(ind, I['portada'], ediciones.get(I['portada'])) + rutas
    reglamento = leer(RAIZ / 'datos' / 'base' / 'reglamento.json')
    (SALIDA / 'canales' / 'reglamento.ics').write_bytes(secciones.agenda(reglamento))
    import idioma
    nen, faltan = 0, 0
    if (idioma.EN / 'interfaz.json').exists():
        nen, m = idioma.web(SALIDA, DIR, [s[1] for s in secciones.SECCIONES])
        (SALIDA / 'en' / 'canales' / 'reglamento.ics').write_bytes(secciones.agenda(reglamento, DIR + 'en/', m, 'EN'))
        faltan = len(m.dudosos())
        rutas += [('en/', str(ahora.date()))] + [('en/' + r, d) for r, d in rutas]
    else:  # sin diccionario no hay versión inglesa, y ninguna página la anuncia
        for f in SALIDA.rglob('index.html'):
            f.write_text(re.sub(r'\s*<a [^>]*hreflang="en"[^>]*>.*?</a>|\n?<link rel="alternate" hreflang[^>]*>', '', f.read_text(encoding='utf-8'), flags=re.S), encoding='utf-8')
    escribir('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + f'<url><loc>{DIR}</loc><lastmod>{ahora.date()}</lastmod></url>' + ''.join(f'<url><loc>{DIR}{r}</loc>{f"<lastmod>{d}</lastmod>" if d else ""}</url>' for r, d in rutas) + '</urlset>\n')
    fichas = [celda(f, col(tabs[p][0], 'Validación', True)) for p in ('Registro', 'Informes', 'Libros') if tabs.get(p) for f in tabs[p][1:]]
    libres = fichas.count(LIBRE)
    print(f'_site: {len(I["dias"])} días, {sum(I["totales"].values())} piezas {I["totales"]}, {len(resenas)} reseñas, {len(S["series"])} series, {len(C["colecciones"])} colecciones, {len(R["revistas"])} revistas, {len(fichas) - libres} fichas validadas de la hoja y {libres} sin revisar, {len(P)} portadas, {len(rutas) - nen} páginas propias' + (f' y {nen} en inglés' + (f', con {faltan} frases todavía en español: {m.dudosos()[:2]}' if faltan else '') if nen else ''))


if __name__ == '__main__':
    main()
