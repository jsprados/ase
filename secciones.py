#!/usr/bin/env python3
"""Las secciones de la aplicación con dirección propia: www.ase.es/europa/, www.ase.es/reglamento-ia/…

La aplicación es una sola página y sus secciones se abrían solo con almohadilla (www.ase.es/#europa). Un buscador no distingue esas
direcciones y, al compartirlas, todas enseñan la misma tarjeta. Aquí cada sección recibe su dirección, su título, su descripción y un texto
que se lee sin JavaScript, sacado de los mismos ficheros que lee la aplicación. Las direcciones con almohadilla siguen valiendo.

Lo llama construir.py cuando los datos ya están en _site/. Para añadir una sección basta una línea en SECCIONES y, si tiene datos que
enseñar, su función en FIJO. La copia privada no pasa por aquí: es una sola página y conserva las almohadillas.
"""
import datetime as dt
import json
import re

import construir as C

e = C.e
NOMBRE = 'ASE. Algoritmos, Sociedad y Evidencia'
# sección de la aplicación, dirección, título para buscadores, descripción, encabezado que ya tiene la sección y color de su cabecera
SECCIONES = [
    ('cien-personas', 'cien-personas', 'Cuántas personas usan la IA, de cada cien', 'Compara cuántas personas de cada cien usan inteligencia artificial generativa, por país, edad, sexo, estudios y trabajo. Datos oficiales de Eurostat.', '¿Cuántas de cada cien personas usan ya la IA?', 'almagra'),
    ('meta', 'meta-2030', '¿Llegará Europa a su meta de IA para 2030?', 'Mueve la meta, el techo y el ritmo, y mira en qué año llegarían las empresas o las personas de cada país. Es un escenario, no una predicción.', '¿Llegaremos a la meta de 2030?', ''),
    ('opinion', 'tu-opinion', 'Qué opina España de la IA: responde y compárate', 'Ocho preguntas que el CIS hizo a 4.004 personas en 2025. Responde y mira cuántas piensan como tú. Tus respuestas no salen de la página.', '¿En qué te pareces a los demás cuando opinas sobre la IA?', 'albero'),
    ('cifras', 'cifras-en-conflicto', '¿Usa la IA el 89% de las empresas o el 33%?', 'Dos cifras ciertas pueden contradecirse. Iguala las condiciones una a una y mira cuánto explica cada una: quién pregunta, a quién y cuándo.', '¿Por qué dos cifras ciertas se contradicen?', 'noche'),
    ('europa', 'europa', 'Uso de la IA en Europa, país a país', 'Qué parte de las personas y de las empresas usa inteligencia artificial en cada país europeo, y cuánto ha cambiado en un año. Datos de Eurostat.', '¿Quién va delante en Europa?', ''),
    ('espana', 'espana', 'Qué empresas usan IA en España, por comunidad y sector', 'Mapa del uso de inteligencia artificial en las empresas españolas, por comunidad autónoma, sector y tecnología. Datos oficiales, con su fuente.', '¿Dónde y para qué la usan las empresas en España?', 'almagra'),
    ('reglamento', 'reglamento-ia', 'Reglamento de IA: qué obliga ya y qué falta', 'Las fechas del Reglamento europeo de inteligencia artificial, de 2024 a 2030, con el aplazamiento de 2026. Elige quién eres y mira qué te toca.', '¿Qué obliga ya el Reglamento de IA?', 'noche'),
    ('lecturas', 'biblioteca', 'Biblioteca sobre inteligencia artificial y sociedad', 'Libros, artículos, informes y encuestas sobre IA y sociedad, en doce ámbitos. Filtra, guarda lo que te sirva y expórtalo a tu gestor de referencias.', 'Lecturas', 'biblioteca'),
    ('encuestas', 'encuestas', 'Encuestas sobre inteligencia artificial: directorio', 'Qué se ha preguntado a la gente sobre la inteligencia artificial, a quién, dónde y cuándo, con enlace al cuestionario o a la ficha técnica.', 'Encuestas', 'almagra'),
    ('series', 'series', 'Estadísticas y registros de IA, con sus límites', 'Encuestas periódicas, estadísticas e inventarios con datos sobre inteligencia artificial. Qué mide cada uno, qué no mide y cuándo cambió.', 'Series y registros', 'noche'),
    ('colecciones', 'colecciones', 'Colecciones de libros sobre IA y sociedad', 'Colecciones académicas dedicadas a la inteligencia artificial y la sociedad, con sus últimos volúmenes. Un programa las mira cada día.', 'Libros y colecciones', ''),
    ('mapa', 'mapa', 'Qué se sabe de la IA y la sociedad, y qué falta', 'Doce ámbitos cruzados con seis escalas, de lo mundial a lo autonómico. Los huecos también son un resultado: dicen dónde investigar.', 'Qué sabemos y qué falta por saber', ''),
    ('metodo', 'metodo', 'Cómo trabaja ASE: fuentes, reglas y correcciones', 'Qué hacen las máquinas, qué decide la dirección, qué fuentes se leen y cómo se corrigen los errores del observatorio.', 'Cómo trabajamos', 'noche'),
    ('facil', 'lectura-facil', 'ASE en lectura fácil', 'Qué es este observatorio sobre la inteligencia artificial y qué puedes hacer en él, con frases cortas y palabras sencillas.', 'ASE en lectura fácil', 'albero'),
    ('hemeroteca', 'hemeroteca', 'Novedades sobre IA y sociedad, día a día', 'Cada día guardado con sus titulares, sus gráficos y todo lo que entró, con el boletín en PDF y en audio.', 'Hemeroteca', ''),
    ('suscripcion', 'suscripcion', 'Boletín sobre IA y sociedad: RSS, podcast y PDF', 'Recibe cada mañana lo nuevo sobre inteligencia artificial y sociedad: titulares, reseñas breves y gráficos. En español y en inglés, gratis.', 'El boletín, cada mañana', 'albero'),
    ('archivo-libros', 'libros', 'Libros nuevos sobre inteligencia artificial y sociedad', 'Los libros sobre inteligencia artificial y sociedad que entran cada día en el archivo, con su editorial, su lengua y su ámbito.', 'Libros', ''),
    ('banco', 'cifras-ia', 'Cifras sobre inteligencia artificial, con su fuente', 'Todos los datos que han salido en la web, uno por uno, con su fuente y con lo que conviene saber antes de citarlos.', 'Cifras', 'almagra'),
]
INSTRUMENTOS = [s[0] for s in SECCIONES[:7]]
RUTA = {s[0]: s[1] for s in SECCIONES} | {'revistas': 'revistas'}  # la de revistas la escribe construir.py desde antes, sin la aplicación
CANALES = [('diario', 'Edición diaria'), ('resenas', 'Reseñas'), ('series', 'Series y registros'), ('colecciones', 'Colecciones de libros')] + [(a, n) for a, (n, _) in C.APARTADOS.items()]


def dato(n):
    return json.loads((C.SALIDA / 'datos' / f'{n}.json').read_text(encoding='utf-8'))


def cien(v):
    return 'sin dato' if v is None else f'{v:.1f}%'.replace('.', ',')


def tabla(titulo, cab, filas):
    """Una tabla que se lee sin JavaScript. Cada texto va en su celda, entero, para que la versión inglesa lo encuentre en el diccionario."""
    return (f'<h2>{e(titulo)}</h2><div class="scroll" tabindex="0" role="region" aria-label="{e(titulo)}"><table><thead><tr>' + ''.join(f'<th scope="col"{" class=n" if i else ""}>{e(c)}</th>' for i, c in enumerate(cab)) + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(f'<td class="n">{e(c)}</td>' if i else f'<th scope="row">{e(c)}</th>' for i, c in enumerate(f)) + '</tr>' for f in filas) + '</tbody></table></div>')


def fuente(texto, url):
    return f'<p class="nota"><b>Fuente.</b> <span>{e(texto)}</span> <a href="{e(url)}" rel="noopener">Abrir la fuente</a></p>'


def lista(l):
    return '<ul class="met__r">' + ''.join(f'<li>{x}</li>' for x in l) + '</ul>'


def obra(titulo, url, idioma, *resto):
    """Un título en su lengua, que no se traduce, y lo que lo acompaña, cada cosa en su etiqueta."""
    return f'<a href="{e(url)}" rel="noopener" lang="{e(idioma or "es")}">{e(titulo)}</a>. ' + ' '.join(f'<span>{e(x)}.</span>' for x in resto if x)


# ---------- lo que se lee en cada página sin JavaScript ----------
def _cien():
    P = dato('personas')
    es, ue, u = P['v']['ES'], P['v']['EU27_2020'], len(P['anios']) - 1  # la última encuesta
    return tabla(f'Uso de IA generativa en {P["anios"][u]}, por grupos', ('Grupo', 'España', 'UE-27'), [(n, cien(es[k][u]), cien(ue[k][u])) for _, g in P['grupos'][:5] for k, n in g if es.get(k) and ue.get(k)]) \
        + fuente(f'Eurostat, tabla isoc_ai_iaiu, actualizada el {C.fecha_larga(P["actualizada"])}. Personas de 16 a 74 años que usaron herramientas de IA generativa en los tres meses anteriores a la encuesta.', P['url']), P['actualizada']


def _meta():
    E = dato('empresas')
    s = E['serie']
    return tabla('Empresas de 10 o más empleados que usan IA', ('Año', 'España', 'UE-27'), [(str(a), cien(s['ES']['GE10'][i]), cien(s['EU27_2020']['GE10'][i])) for i, a in enumerate(E['anios'])]) \
        + '<p>La meta europea para 2030 es que el 75% de las empresas use computación en la nube, macrodatos o IA.</p>' + fuente('Eurostat, tabla isoc_e_aits, sin dato en 2022. Meta: Decisión (UE) 2022/2481, artículo 4.', E['url'] + 'isoc_e_aits'), E['actualizada']


def _opinion():
    O = dato('opinion')
    return ''.join(f'<section><h2>{e(q["t"])}</h2>' + lista(f'<span>{e(o)}:</span> <b>{cien(v)}</b>' for o, v in zip(q['o'], q['r']['total']['p'])) + '</section>' for q in O['preguntas']) \
        + fuente('CIS, estudio 3495, «Inteligencia artificial», del 6 al 15 de febrero de 2025. Responden las 3.880 personas que conocían alguna de estas herramientas.', O['url']), O['leida']


def _cifras():
    K = dato('cifras')
    valor = lambda q: ' a '.join(str(x).replace('.', ',') for x in q['rango']) + '%' if q.get('rango') else cien(q['v'])
    return ''.join(f'<section>{tabla(t["t"], ("Quién publica", "Cifra", "Dónde", "A quién se cuenta", "Qué cuenta como uso"), [(q["n"], valor(q), q["territorio"], q["quien"], q["que"]) for q in t["pines"]])}<p>{e(t["cierre"])}</p>'
                   + lista(f'<a href="{e(q["url"])}" rel="noopener">{e(q["src"])}</a>' for q in t['pines']) + '</section>' for t in K['temas']), None


def _europa():
    P, E = dato('personas'), dato('empresas')
    u = len(P['anios']) - 1
    p = lambda c: (P['v'].get(c, {}).get('IND_TOTAL') or [None] * (u + 1))[u]
    emp = lambda c: (E['serie'].get(c, {}).get('GE10') or [None])[-1]
    return tabla(f'Uso de IA en {P["anios"][u]}, por países', ('País', 'Personas', 'Empresas'), sorted(((n, cien(p(c)), cien(emp(c))) for c, n in P['paises'] if p(c) is not None), key=lambda f: -float(f[1][:-1].replace(',', '.')))) \
        + fuente(f'Eurostat, tablas isoc_ai_iaiu (personas, {C.fecha_larga(P["actualizada"])}) e isoc_e_aits (empresas, {C.fecha_larga(E["actualizada"])}).', P['url']) \
        + '<p class="nota">En personas, uso de IA generativa en los últimos tres meses. En empresas de 10 o más empleados, uso de alguna de ocho tecnologías de IA.</p>', max(P['actualizada'], E['actualizada'])


def _espana():
    E = dato('empresas')
    sec = [s for s in E['SEC'] if s[0] in (E['SEC'][0][0], 'C', 'G', 'I')]
    v = lambda c, s: (E['reg'][c].get(s) or {}).get('ANY')
    return tabla(f'Empresas que usan IA en {E["anios"][-1]}, por territorio', ('Territorio', *(n for _, n in sec)), [(n, *(cien(v(c, s)) for s, _ in sec)) for c, n, _ in sorted(E['CCAA'], key=lambda c: -(v(c[0], sec[0][0]) or 0))]) \
        + fuente(f'Eurostat, tabla isoc_r_e_aitn, actualizada el {C.fecha_larga(E["actualizada"])}. Empresas de 10 o más empleados, sin sector financiero, agrario ni minero.', E['url'] + 'isoc_r_e_aitn'), E['actualizada']


def _reglamento():
    R = dato('reglamento')
    perfil = dict(R['perfiles'])
    return ''.join(f'<section><h2>{e(h["t"])}</h2><p><b>{e(C.fecha_larga(h["f"]))}</b></p><p>{e(h["p"])}</p>' + (lista(f'<b>{e(perfil[k])}.</b> <span>{e(v)}</span>' for k, v in h['r'].items()) if h['r'] else '') + f'<p class="nota">Base legal: {e(h["art"])}.</p></section>' for h in R['hitos']) \
        + '<p><a class="boton" href="canales/reglamento.ics">Añadir los plazos a tu calendario</a></p><p class="nota"><b>Fuentes.</b> ' + '; '.join(f'<a href="{e(u)}" rel="noopener">{e(n)}</a>' for n, u in R['fuentes']) + '.</p>', R['leido']


def _lecturas():
    B, por = dato('biblioteca'), {}
    for o in sorted(B['obras'], key=lambda o: str(o.get('fecha') or o['anio']), reverse=True):
        quien = C.firma({'autores': o.get('ap') or [[a] for a in o.get('autores') or o.get('editores') or []], 'n_autores': o.get('n_autores')})
        url = f'https://doi.org/{o["doi"]}' if o.get('doi') else o.get('url') or o.get('url_abierta')
        if url:
            por.setdefault(o['tipo'], []).append(obra(o['titulo'], url, o.get('idioma'), quien, o.get('fuente') or o.get('editorial'), str(o['anio'])))
    return ''.join(f'<section><h2>{e(t.capitalize())}</h2>{lista(l)}</section>' for t, l in por.items()), B['fecha']


def _encuestas():
    E = dato('encuestas')
    def una(x):
        url = x.get('url') or (f'https://doi.org/{x["doi"]}' if x.get('doi') else x.get('ft') or x.get('cues'))
        nombre = f'<a href="{e(url)}" rel="noopener">{e(x["n"])}</a>' if url else f'<b>{e(x["n"])}</b>'
        return f'{nombre}. ' + ' '.join(f'<span>{e(y)}.</span>' for y in (x.get('prod'), x.get('campo') or str(x['anio']), x.get('muestra')) if y)
    return '<h2>Todas las encuestas</h2>' + lista(una(x) for x in sorted(E['encuestas'], key=lambda x: -x['anio'])), E['revisado']


def _series():
    S = dato('series')
    return '<h2>Todas las series</h2>' + lista(f'<a href="serie/{e(s["id"])}/">{e(s["nombre"])}</a>. <span>{e(s["productor"])}.</span> <span>{e(s["mide"])}</span>' for s in S['series'] + S['contexto']), max([c['d'] for c in S['cambios']] + [S['comprobado']])


def _colecciones():
    K = dato('colecciones')
    return '<h2>Las colecciones</h2>' + lista(f'<a href="coleccion/{e(c["id"])}/">{e(c["nombre"])}</a>. <span>{e(c["editorial"])}.</span> <span>{e(c["publica"])}</span>' for c in K['colecciones']), max([x['d'] for x in K['cambios']] + [K['comprobado']])


def _mapa():
    n, I = {}, dato('diario/indice')
    for x in I['dias']:
        for p in dato(f'diario/dias/{x["d"]}')['piezas']:
            for a in p.get('ambitos') or []:
                n[a] = n.get(a, 0) + 1
    return tabla('Piezas del archivo diario en cada ámbito', ('Ámbito', 'Piezas'), [(o['largo'], C.miles(n.get(o['n'], 0))) for o in dato('portada')['ordenes']]) \
        + f'<p class="nota"><span>Lo que ha entrado desde el {C.fecha_larga(I["dias"][-1]["d"])}.</span> Una pieza puede contar en tres ámbitos. La clasificación es automática y la cobertura, parcial.</p>', I['hoy']


def _del_programa(fichero, nombre):
    """Una lista de textos escrita en el programa de su sección: se lee de allí para no tener el mismo texto en dos sitios."""
    t = re.search(rf'const {nombre} = (\[.*?\]);\n', (C.RAIZ / 'web' / 'js' / fichero).read_text(encoding='utf-8'), re.S)[1]
    return json.loads(re.sub(r"'([^']*)'", lambda m: json.dumps(m[1], ensure_ascii=False), t))


def _metodo():
    return '<section><h2>De la alerta a la web</h2>' + lista(f'<b>{e(a)}.</b> <span>{e(b)}</span>' for a, b in _del_programa('metodo.js', 'PASOS')) + '</section><section><h2>Reglas que no se negocian</h2>' + lista(e(x) for x in _del_programa('metodo.js', 'REGLAS')) + '</section>', None


def _facil():
    return ''.join(f'<section><h2>{e(t)}</h2>{"".join(f"<p>{e(x)}</p>" for x in l)}</section>' for t, l in _del_programa('facil.js', 'B')), None


def _hemeroteca():
    I = dato('diario/indice')
    return '<h2>Titulares</h2>' + lista(f'<a href="dia/{x["d"]}/">{e(C.dia_largo(x["d"]).capitalize())}</a>' + (f'. <span>{e(x["t"])}</span>' if x.get('t') else '') for x in I['dias']), I['hoy']


def _suscripcion():
    return '<p>El boletín de cada día se descarga en PDF y se escucha como podcast desde la <a href="hemeroteca/">Hemeroteca</a>. La selección es automática y las reseñas se redactan con IA, sin revisar por la dirección.</p><h2>Los canales</h2><p>Copia la dirección de un canal en tu lector de RSS y te avisará de lo nuevo.</p>' + lista([f'<a href="canales/{f}.xml">{e(n)}</a>' for f, n in CANALES] + ['<a href="canales/reglamento.ics">Plazos del Reglamento de IA, para tu calendario</a>']), None


def _libros():
    I, l = dato('diario/indice'), []
    for m in I['meses'].get('libros') or []:
        l += dato(f'diario/apartados/libros-{m}')
    return '<h2>Los últimos</h2>' + lista(obra(p['titulo'], p['url'], p['idioma'], C.firma(p), p['fuente'], C.fecha_larga(p.get('fecha'))) for p in l[:100]), I['hoy']


def _banco():
    l = dato('diario/cifras')
    return '<h2>Las últimas</h2>' + lista((f'<a href="resena/{x["id"]}/">{e(x["g"]["titulo"])}</a>' if x.get('id') else f'<b>{e(x["g"]["titulo"])}</b>') + f' <span>{e(x["g"].get("sub") or "")}</span> <span>Fuente: {e(x["g"]["fuente"])}.</span>' for x in l[:80]), l[0]['d'] if l else None


FIJO = {'cien-personas': _cien, 'meta': _meta, 'opinion': _opinion, 'cifras': _cifras, 'europa': _europa, 'espana': _espana, 'reglamento': _reglamento, 'lecturas': _lecturas, 'encuestas': _encuestas, 'series': _series,
        'colecciones': _colecciones, 'mapa': _mapa, 'metodo': _metodo, 'facil': _facil, 'hemeroteca': _hemeroteca, 'suscripcion': _suscripcion, 'archivo-libros': _libros, 'banco': _banco}
DATOS = {'encuestas': 'encuestas', 'series': 'series'}  # las que son un conjunto de datos, y el fichero en que se descargan


# ---------- las páginas ----------
def con_titulo(t):
    return t + (' ASE' if t[-1] in '?!' else '. ASE')


def _pon(t, patron, por):
    t, n = re.subn(patron, lambda m: por, t, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f'La plantilla ha cambiado y no se sabe hacer las páginas de cada sección: falta {patron[:60]}')
    return t


def ficha(d):
    return '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', **d}, ensure_ascii=False).replace('</', '<\\/') + '</script>'


def publica(ind):
    """La plantilla, para www.ase.es: los enlaces de los menús y del pie son direcciones de verdad y la aplicación sabe cuál es la de cada vista."""
    ind = re.sub(r'href="#([\w-]+)"', lambda m: f'href="{"./" if m[1] == "inicio" else RUTA[m[1]] + "/" if m[1] in RUTA else "#" + m[1]}"', ind)
    ind = _pon(ind, r'<meta charset="utf-8">', '<meta charset="utf-8">\n<base href="./">')
    ind = _pon(ind, r'<meta property="og:type"', f'<meta property="og:site_name" content="{NOMBRE}">\n<meta property="og:type"')
    ind = _pon(ind, r'<link rel="icon"', '<meta name="robots" content="max-image-preview:large">\n<link rel="icon"')
    ind = _pon(ind, r'</head>', "<script>document.documentElement.className = 'js';</script>\n<!--ficha-->\n</head>")
    return _pon(ind, r'window\.ASE_PUBLICO = true;', f'window.ASE_PUBLICO = true; window.ASE_PAGINAS = {json.dumps(RUTA)};')


def portada(ind, dia, ed):
    """La portada, con los titulares del último día y los siete instrumentos ya escritos. La aplicación los sustituye al cargar."""
    if ed:
        n = sum(1 for r in ed['piezas'] if r.get('revisada') or ed.get('revisada'))
        como = 'revisadas por la dirección.' if n == len(ed['piezas']) else 'sin revisar por la dirección.' if not n else 'sin revisar por la dirección salvo las que llevan su sello.'
        fijo = f'<h2>{e(C.dia_largo(dia).capitalize())}</h2><p>Selección automática y reseñas redactadas con IA a partir de cada fuente, {como}</p>' + lista(f'<a href="resena/{r["id"]}/">{e(r["titular"])}</a>' for r in ed['piezas']) + f'<p><a class="boton" href="dia/{dia}/">Ver todo lo que entró este día</a></p>'
        ind = _pon(ind, r'<p>Leyendo la edición de hoy…</p>', f'<p class="con-js">Leyendo la edición de hoy…</p><div class="sin-js">{fijo}</div>')
    ind = _pon(ind, r'(?<=id="inst-lista">)(?=</ol>)', ''.join(f'<li><a href="{r}/"><span class="inst__q">{e(h)}</span></a></li>' for s, r, _, _, h, _ in SECCIONES if s in INSTRUMENTOS))
    return ind.replace('<!--ficha-->', ficha({'@type': 'WebSite', 'name': NOMBRE, 'alternateName': ['ASE', 'Observatorio ASE'], 'url': C.DIR, 'inLanguage': 'es', 'description': 'Observatorio permanente sobre inteligencia artificial y sociedad.', 'publisher': {'@type': 'Organization', 'name': 'Observatorio ASE', 'url': C.DIR, 'logo': C.DIR + 'icono.svg'}}))


def propia(ind, seccion, ruta, titulo, desc, h1, color):
    """La página de una sección: la misma aplicación, con su cabecera para buscadores y su texto fijo. Devuelve el HTML y la fecha de sus datos."""
    cuerpo, fecha = FIJO[seccion]()
    u, en = f'{C.DIR}{ruta}/', f'{C.DIR}en/{ruta}/'
    t = ind.replace('<base href="./">', '<base href="../">', 1).replace('href="#contenido"', f'href="{ruta}/#contenido"', 1).replace('href="en/" hreflang', f'href="en/{ruta}/" hreflang', 1)
    t = _pon(t, r'<title>.*?</title>', f'<title>{e(con_titulo(titulo))}</title>')
    for patron, v in ((r'<meta name="description" content=', desc), (r'<link rel="canonical" href=', u), (r'<link rel="alternate" hreflang="es" href=', u), (r'<link rel="alternate" hreflang="en" href=', en),
                      (r'<meta property="og:title" content=', titulo), (r'<meta property="og:description" content=', desc), (r'<meta property="og:url" content=', u)):
        t = _pon(t, patron + r'"[^"]*">', f'{patron}"{e(v)}">')
    sitio = {'@type': 'WebSite', 'name': NOMBRE, 'url': C.DIR}
    d = {'@type': 'WebPage', 'name': titulo, 'description': desc, 'url': u, 'inLanguage': 'es', 'isPartOf': sitio, **({'dateModified': fecha} if fecha else {})}
    if seccion in DATOS:
        d['mainEntity'] = {'@type': 'Dataset', 'name': titulo, 'description': desc, 'url': u, 'isAccessibleForFree': True, 'creator': {'@type': 'Organization', 'name': 'Observatorio ASE', 'url': C.DIR}, **({'dateModified': fecha} if fecha else {}), 'distribution': {'@type': 'DataDownload', 'encodingFormat': 'application/json', 'contentUrl': f'{C.DIR}datos/{DATOS[seccion]}.json'}}
    t = t.replace('<!--ficha-->', ficha(d))
    otras = ''
    if seccion in INSTRUMENTOS:
        aqui = lambda s: ' aria-current="page"' if s == seccion else ''
        otras = '<nav class="nav-inst" aria-label="Instrumentos"><div class="cont nav-inst__c">' + ''.join(f'<a href="{x[1]}/"{aqui(x[0])}>{e(CORTO[x[0]])}</a>' for x in SECCIONES[:7]) + '</div></nav>'
    clase, caja = ('lec__cab', 'cont') if color == 'biblioteca' else (f'testa testa--{color}' if color else 'testa', 'cont testa__c')  # la biblioteca tiene su propia cabecera
    fijo = f'<div class="fijo" id="fijo">{otras}<header class="{clase}"><div class="{caja}"><h1>{e(h1)}</h1><p>{e(desc)}</p></div></header><div class="cont cuerpo"><p class="con-js nota" role="status">Preparando los datos…</p><div class="sin-js fijo__c">{cuerpo}</div></div></div>'
    t = _pon(t, r'<section class="vista" id="v-inicio">', fijo + '\n  <section class="vista" id="v-inicio" hidden>')
    antes, despues = t.split('<main', 1)  # solo en los menús, que son los que la aplicación va cambiando
    t = antes.replace(f'<a href="{ruta}/">', f'<a href="{ruta}/" aria-current="page">') + '<main' + despues
    return t.replace('<body data-ruta="inicio">', f'<body data-ruta="{seccion.split("-")[0] if seccion.startswith("archivo") else seccion}">', 1), fecha


CORTO = {'cien-personas': 'Cien personas', 'meta': 'La meta', 'opinion': 'Tu opinión', 'cifras': 'Cifras en conflicto', 'europa': 'Europa', 'espana': 'España', 'reglamento': 'Reglamento de IA'}


def escribir(ind, dia, ed):
    """Escribe la portada pública y la página de cada sección. Devuelve sus direcciones con la fecha de sus datos, para el mapa del sitio."""
    ind, rutas = publica(ind), []
    for s in SECCIONES:
        h, fecha = propia(ind, *s)
        C.escribir(f'{s[1]}/index.html', h)
        rutas.append((s[1] + '/', fecha))
    C.escribir('index.html', portada(ind, dia, ed))
    return rutas


# ---------- la agenda del Reglamento ----------
def agenda(R, dir_=C.DIR, m=lambda t: t, lengua='ES'):
    """Los plazos del Reglamento de IA como calendario al que suscribirse (iCalendar, RFC 5545). `m` traduce."""
    def linea(s):  # ninguna pasa de 75 octetos ni parte una letra por la mitad
        b, out = s.encode(), []
        while len(b) > 73:
            k = 73
            while b[k] & 0xC0 == 0x80:
                k -= 1
            out.append(b[:k])
            b = b' ' + b[k:]
        return b'\r\n'.join(out + [b])
    esc = lambda t: t.replace('\\', '\\\\').replace(';', r'\;').replace(',', r'\,').replace('\n', r'\n')
    L = ['BEGIN:VCALENDAR', 'VERSION:2.0', f'PRODID:-//ASE//Reglamento de IA//{lengua}', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', f'X-WR-CALNAME:{esc(m("Plazos del Reglamento de IA"))}', 'REFRESH-INTERVAL;VALUE=DURATION:P1W']
    for h in R['hitos']:
        d = dt.date.fromisoformat(h['f'])
        L += ['BEGIN:VEVENT', f'UID:reglamento-{h["f"]}@ase.es', f'DTSTAMP:{R["leido"].replace("-", "")}T000000Z', f'DTSTART;VALUE=DATE:{d:%Y%m%d}', f'DTEND;VALUE=DATE:{d + dt.timedelta(1):%Y%m%d}', f'SUMMARY:{esc(m("Reglamento de IA") + ": " + m(h["t"]))}',
              f'DESCRIPTION:{esc(m(h["p"]) + " (" + m(h["art"]) + ")")}', f'URL:{dir_}reglamento-ia/', 'TRANSP:TRANSPARENT', 'END:VEVENT']
    return b'\r\n'.join(linea(x) for x in L + ['END:VCALENDAR']) + b'\r\n'
