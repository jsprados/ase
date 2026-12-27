#!/usr/bin/env python3
"""La versión en inglés. La web se escribe en español y el inglés sale de los diccionarios de datos/en/.

  python3 ingesta/idioma.py faltan --dia 2026-12-24 > /tmp/f.json   # lo que falta de una edición, como {"español": ""}
  python3 ingesta/idioma.py faltan > /tmp/f.json                    # lo que falta de las fichas y de las últimas ediciones
  python3 ingesta/idioma.py guardar /tmp/f.json                     # lo guarda, ya traducido, en el fichero que toca
  python3 ingesta/idioma.py comprobar                               # cifras iguales en las dos lenguas y nada a medias

Diccionarios: interfaz.json (menús y frases de la aplicación, con patrones para las que llevan nombres dentro), fichas.json
(datos/base) y ediciones/AAAA-MM-DD.json. La clave es el texto en español. En interfaz.json, «#» es una cifra y «@», una
fecha: «# piezas» vale para cualquier cantidad. Lo que no tiene traducción sale en español: nunca deja de publicarse nada.
El mismo motor, en JavaScript, está en web/js/idioma.js: si cambia uno, cambia el otro.
"""
import argparse
import html
import html.parser
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.append(str(RAIZ))  # construir.py está en la raíz
EN = RAIZ / 'datos' / 'en'
MES = dict(zip('enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(), 'January February March April May June July August September October November December'.split()))
DIA = dict(zip('lunes martes miércoles jueves viernes sábado domingo'.split(), 'Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()))
_m, _mi, _di = '|'.join(MES), '|'.join(MES.values()), '|'.join(DIA.values())
FECHA = re.compile(rf'(?:({"|".join(DIA)})(,?) )?(?:(\d{{1,2}}) de ({_m})(?: de (\d{{4}}))?|({_m}) de (\d{{4}}))(?![\wáéíóúñ])', re.I)
FICHAS = re.compile(rf'((?:(?:{_di}),? )?\d{{1,2}} (?:{_mi})(?: \d{{4}})?|(?:{_mi}) \d{{4}})|(\d+(?:[.,]\d+)*)')
LETRAS = re.compile(r'[a-záéíóúüñç]', re.I)
MAYUS = re.compile(r'^(?:English|Spanish|French|German|Italian|Portuguese|Catalan|Galician|Basque|Spain|Europe|Latin|United|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Eurostat|Regulation)')
FRASE = re.compile(r'(?<=[.?!:;])\s+')
CORTES = [(FRASE, ' ', ' '), (re.compile(r',\s+'), ', ', ', '), (re.compile(r'\s+(?:y|e)\s+'), ' y ', ' and '), (re.compile(r'\s+(?:o|ni por)\s+'), ' o ', ' or ')]
LINDE = re.compile(r'[.?!] [A-ZÁÉÍÓÚÑ¿¡]')  # donde acaba una frase y empieza otra


def _fecha(m):
    ds, coma, d, me, a, me2, a2 = m.groups()
    return (DIA[ds.lower()] + (coma or '') + ' ' if ds else '') + (f'{d} {MES[me.lower()]}' + (f' {a}' if a else '') if d else f'{MES[me2.lower()]} {a2}')


def fechas(t):
    return FECHA.sub(_fecha, t)


def cifra(n):
    if re.fullmatch(r'\d{1,3}(\.\d{3})+(,\d+)?', n):
        return n.replace('.', '\1').replace(',', '.').replace('\1', ',')
    return n.replace(',', '.') if re.fullmatch(r'\d+,\d+', n) else n


class Motor:
    def __init__(self, textos, patrones=()):
        self.D, self.P, self.memoria, self.faltan, self.propios = textos, [(re.compile(a), b) for a, b in patrones], {}, set(), set()

    def directo(self, t):
        if t in self.D:
            return self.D[t]
        fs, ns = [], []

        def ficha(m):
            (fs if m[1] else ns).append(m[1] or cifra(m[2]))
            return '@' if m[1] else '#'
        k = FICHAS.sub(ficha, fechas(t))
        if k not in self.D:
            return None
        i = {'#': 0, '@': 0}

        def pon(m):
            l, c = (ns if m[0][0] == '#' else fs), m[0][0]
            j = int(m[1]) - 1 if m[1] else i[c]
            if not m[1]:
                i[c] += 1
            return l[j] if j < len(l) else m[0]
        return re.sub(r'[#@](\d)?', pon, self.D[k])

    def con_inicial(self, t):
        r = self.directo(t)
        if r is not None or not t:
            return r
        c = t[0]
        o = c.upper() if c == c.lower() else c.lower()
        q = self.directo(o + t[1:]) if o != c else None
        if q is None:
            return None
        if c == c.lower():
            return q if re.match(r"I |I'|[A-Z]{2}", q) or MAYUS.match(q) else q[:1].lower() + q[1:]
        return q[:1].upper() + q[1:]

    def exacto(self, t):
        """La frase tal cual o, si no, sin la puntuación de los bordes, que no forma parte de la clave."""
        r = self.con_inicial(t)
        if r is None and t[-1:] in '.;' and len(t) > 1:
            r = self.con_inicial(t[:-1])
            r = None if r is None else r + t[-1]
        if r is not None:
            return r
        if (n := re.match(r'([\d.,]+) (?=[^\W\d])', t)) and (r := self.exacto(t[n.end():])) is not None:
            return cifra(n[1]) + ' ' + r  # «33 sistemas de IA»: la cifra no hace falta en la clave
        a, b, c = re.match(r'^([\s.,;:()«»“”¿¡·…-]*)([\s\S]*?)([\s.,;:()«»“”…-]*)$', t).groups()
        if a or c:
            if (r := self.con_inicial(b + ('.' if c[:1] == '.' else ''))) is not None:
                return a + r + (c[1:] if c[:1] == '.' else c)
            if (r := self.con_inicial(b)) is not None:
                return a + r + c
        return None

    def propio(self, t):
        s = t.rstrip('.')
        return (t in self.propios or s in self.propios) and not any(x in self.D for x in (t, s, t[:1].swapcase() + t[1:]))

    def busca(self, t, hondo=0):
        if not LETRAS.search(t):
            return re.sub(r'\d+(?:[.,]\d+)*', lambda m: cifra(m[0]), t)
        if t != t.strip():
            q = self.busca(t.strip(), hondo)
            return None if q is None else t[:len(t) - len(t.lstrip())] + q + t[len(t.rstrip()):]
        r = self.exacto(t)
        if r is not None:
            return r
        tarde = None
        pon = lambda x, en: re.sub(r'\$(\d)', lambda m: self.suelto(x[int(m[1])]) if x[int(m[1])] is not None else '', en)
        for rx, en in self.P:
            if x := rx.search(t):
                if not any(y and LINDE.search(y) and not self.propio(y) and self.exacto(y) is None for y in x.groups()):
                    return pon(x, en)
                tarde = tarde or (x, en)  # un hueco que se come otra frase, solo si no hay nada mejor
        if hondo < 4:
            for corte, une, sale in CORTES:  # por frases y, si no, como enumeración
                if (r := self.frases(t, hondo, False, corte, une, sale)) is not None:
                    return r
        return pon(*tarde) if tarde else None

    def frases(self, t, hondo, parcial=False, corte=FRASE, une=' ', sale=' '):
        """Frase a frase, probando antes con las más largas: un titular o un título pueden llevar dentro dos puntos. Con «parcial»,
        lo que no tiene traducción, casi siempre un nombre propio, se deja como está."""
        l, r, i = corte.split(t), [], 0
        if len(l) < 2 and not parcial:
            return None
        while i < len(l):
            for j in range(len(l), i, -1):
                x = une.join(l[i:j])
                q = x if self.propio(x) else self.exacto(x)
                if q is not None:
                    break
            else:
                q = self.busca(l[i], hondo + 1) if len(l) > 1 else None
                if q is None:
                    if not parcial:
                        return None
                    self.faltan.add(l[i])
                    q = fechas(l[i])
            r.append(q)
            i = j
        return sale.join(r)

    def dudosos(self):
        """De lo que no tiene traducción, lo que parece una frase en español y no un nombre propio."""
        return sorted(t for t in self.faltan if re.search(r'\b(?:el|en|los|las|con|por|que|una?|para|se|su|es|no|al)\b', re.sub(r'\S+\.\w{2,}\S*', '', t)) and not t.startswith(('Revista', 'Centro', 'Universidad')))

    def nombres(self, piezas):
        """Las firmas no se buscan palabra por palabra: se unen en inglés desde los datos. Los títulos se quedan en su lengua, y las
        fuentes con nombre oficial en inglés lo llevan."""
        import construir as C
        for p in piezas:
            q = {**p, 'fuente': self.D.get(p['fuente'], p['fuente'])}
            for a, b in ((p, q), ({**p, 'fecha': ''}, {**q, 'fecha': ''})):
                self.D.setdefault(C.de_quien(a), fechas(C.de_quien(b, y=' and ', mas='more')))
            if C.firma(p):
                self.D.setdefault(C.firma(p), C.firma(p, y=' and ', mas='more'))
            if not p.get('serie'):
                self.propios.add(p['titulo'])

    def volumenes(self, colecciones):
        for x in (v for c in colecciones for v in c['vols'] + c['espera']):
            self.propios.add(x['t'])
            if x.get('a'):
                self.D.setdefault(x['a'], re.sub(r' y (?!.* y )', ' and ', x['a']).replace(' más', ' more'))

    def suelto(self, t):
        r = t if self.propio(t) else self.busca(t, 1)
        if r is None:
            l = [(x, self.busca(x, 2)) for x in t.split(', ')]
            self.faltan.update(x for x, y in l if y is None)
            r = ', '.join(fechas(x) if y is None else y for x, y in l)
        return r

    def __call__(self, t):
        if not isinstance(t, str) or not t.strip():
            return t
        if t not in self.memoria:
            if '\n' in t:
                r = '\n'.join(self(x) for x in t.split('\n'))
            elif t in self.propios and t not in self.D:
                r = t
            else:
                r = self.busca(t)
                r = (self.frases(t, 0, True) if r is None else r).replace('«', '“').replace('»', '”')
            self.memoria[t] = r
        return self.memoria[t]


# ---------- diccionarios ----------
def leer(ruta, defecto):
    return json.loads(ruta.read_text(encoding='utf-8')) if ruta.exists() else defecto


def interfaz():
    return leer(EN / 'interfaz.json', {'textos': {}, 'patrones': []})


def motor():
    """Todo junto: manda lo de las fichas y las ediciones, que son frases enteras."""
    i, t = interfaz(), {}
    t.update(i['textos'])
    t.update(leer(EN / 'fichas.json', {}))
    for f in sorted((EN / 'ediciones').glob('*.json')):
        t.update(leer(f, {}))
    return Motor({k: v for k, v in t.items() if v}, i['patrones'])


# ---------- qué se traduce de cada fichero ----------
def _hojas(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from _hojas(v)
    elif isinstance(x, list):
        for v in x:
            yield from _hojas(v)
    elif isinstance(x, str):
        yield x


SERIE = ('nombre', 'productor', 'firma', 'mide', 'limites', 'naturaleza', 'poblacion', 'lugar', 'muestra', 'seleccion', 'modo', 'campo', 'pregunta', 'definicion', 'denominador', 'primera', 'periodicidad', 'proxima', 'rupturas', 'financiacion', 'microdatos', 'acceso', 'se_mira', 'detalle')
de = lambda l, *k: [x[y] for x in l for y in k if isinstance(x.get(y), str)]
seg = lambda l, i=1: [x[i] for x in l]
TEXTOS = {
    'portada': lambda d: de(d['ordenes'], 'corto', 'largo'),
    'glosario': lambda d: seg(d, 0) + seg(d, 1),
    'opinion': lambda d: [d['fuente'], d['campo']] + [x for g in d['grupos'] for x in g[1:] if isinstance(x, str)] + de(d['preguntas'], 'ref', 't', 'corta') + [o for q in d['preguntas'] for o in q['o']],
    'cifras': lambda d: seg(d['atributos']) + de(d['temas'], 't', 'corto', 'intro', 'cierre') + [x for t in d['temas'] for x in de(t['pines'], 'n', 'territorio', 'quien', 'que', 'ventana', 'fecha', 'modo', 'src')] + [x for t in d['temas'] for e in t['escalera'] for x in _hojas(e) if ' ' in x],
    'reglamento': lambda d: [x for x in _hojas(d['fuentes']) if not x.startswith('http')] + seg(d['perfiles']) + de(d['hitos'], 't', 'art', 'p') + [x for h in d['hitos'] for x in _hojas(h.get('r') or {})],
    'personas': lambda d: seg(d['usos']) + seg(d['paises']) + [g[0] for g in d['grupos']] + [x[1] for g in d['grupos'] for x in g[1]],
    'empresas': lambda d: [x for k in ('paises', 'tamanos', 'TEC', 'FIN', 'BAR', 'CCAA', 'SEC') for y in d[k] for x in y[1:] if isinstance(x, str)],
    'revistas': lambda d: [x for r in d['revistas'] for x in [r.get(k) for k in ('nota', 'pais', 'alcance', 'revision', 'acreditacion')] if x],
    'colecciones': lambda d: de(d['colecciones'], 'publica', 'garantias', 'cuota_como', 'cadencia', 'direccion') + de(d['obras'], 'clase', 'trata', 'garantia', 'detalle'),
    'encuestas': lambda d: seg(d.get('asuntos') or []) + de(d.get('encuestas') or [], 'n', 'prod', 'campo', 'muestra', 'escDet', 'acceso', 'desc', 'fv') + [x for s in d.get('encuestas') or [] for x in de(s.get('preg') or [], 't') + [c for c in de(s.get('preg') or [], 'c') if re.search(r'^(?:Tabla|[A-Z][a-zó]+$)| y ', c)]] + [x for a in d.get('archivos') or [] for k, x in a.items() if isinstance(x, str) and k not in ('n', 'url') and ' ' in x],
    'series': lambda d: [x for s in d['series'] + d['contexto'] for x in [s.get(k) for k in SERIE] + [(s.get('cifra') or [0, ''])[1], (s.get('ultima') or {}).get('edicion')] if x],
}
HOJA = {'Registro': ('Ideas principales', 'Idioma y acceso'), 'Informes': ('Hallazgos clave', 'Metodología y limitaciones', 'Idioma y acceso', 'Relación con fichas previas'), 'Libros': ('De qué trata', 'Evidencia', 'Idioma y acceso'),
        'Contradicciones': ('Indicador', 'Cifra 1', 'Cifra 2', 'Explicación probable [INFERENCIA]'), 'Matriz': ('Mundial: fuentes y lagunas', 'UE y Europa: fuentes y lagunas', 'España: fuentes y lagunas'),
        'Calendario': ('Mes o trimestre esperado', 'Última edición registrada', 'Próxima edición esperada', 'Fuente de la previsión')}
con_letras = lambda l: list(dict.fromkeys(x for x in l if isinstance(x, str) and LETRAS.search(x)))


def de_las_fichas():
    """Todo lo escrito que no es una edición: datos/base, las fichas de la hoja que salen en la web y las correcciones."""
    import construir as C
    l = [t for n, saca in TEXTOS.items() for t in saca(leer(RAIZ / 'datos' / 'base' / f'{n}.json', None))]
    tabs = C.con_las_libres(C.segunda_barrera(leer(RAIZ / 'datos' / 'hoja' / 'validado.json', {}).get('tabs') or {})[0])
    for n, cols in HOJA.items():
        for f in (tabs.get(n) or [[]])[1:]:
            l += [f[i] for i, c in enumerate(tabs[n][0]) if c in cols and i < len(f)]
    return con_letras(l + [x['texto'] for x in leer(RAIZ / 'datos' / 'correcciones.json', [])] + [x['motivo'] for x in leer(RAIZ / 'datos' / 'base' / 'retiradas.json', [])] + [x['que'] for x in leer(RAIZ / 'datos' / 'base' / 'enmiendas.json', [])])


def de_un_grafico(g):
    if not g:
        return []
    l = [g.get(k) for k in ('titulo', 'sub', 'leer', 'fuente', 'donde', 'resto')] + [g['unidad'] if g.get('unidad') not in (None, '%') else None]
    l += [d.get('n') for d in g.get('datos') or []] + [f.get('n') for f in g.get('filas') or []] + list(g.get('opciones') or []) + list(g.get('x') or [])
    return l + [s if isinstance(s, str) else s.get('n') for s in g.get('series') or []]


def de_una_resena(r):
    return [r.get(k) for k in ('titular', 'resena', 'critica', 'detalle')] + [x for g in [r.get('cifra')] + (r.get('cifras') or []) for x in de_un_grafico(g)]


def del_guion(dia):
    """Lo que se oye en el podcast de ese día, si ya tiene guion."""
    g = leer(RAIZ / 'datos' / 'podcast' / f'{dia}.json', None)
    return [g['gancho'], *(t for b in g['bloques'] for _, t in b['turnos'])] if g else []


def de_una_edicion(x):
    return con_letras([t for r in x['piezas'] for t in de_una_resena(r)]) + (del_guion(x['dia']) if x.get('dia') else [])


# ---------- traducción de datos y páginas ----------
def fichero(nombre, d, m):
    """Una copia de un fichero de datos/base con sus textos en inglés. Los códigos, nombres y enlaces no se tocan."""
    s = set(TEXTOS[nombre](leer(RAIZ / 'datos' / 'base' / f'{nombre}.json', d))) if nombre in TEXTOS else set()
    return _cambia(d, lambda t: m(t) if t in s else t)


def _cambia(x, f):
    if isinstance(x, dict):
        return {k: _cambia(v, f) for k, v in x.items()}
    if isinstance(x, list):
        return [_cambia(v, f) for v in x]
    return f(x) if isinstance(x, str) else x


def grafico(g, m):
    s = set(x for x in de_un_grafico(g) if x)
    return _cambia(g, lambda t: m(t) if t in s else t) if g else g


def resena(r, m):
    return {**r, **{k: m(r[k]) for k in ('titular', 'resena', 'critica', 'detalle') if r.get(k)}, **({'cifra': grafico(r['cifra'], m)} if r.get('cifra') else {}), **({'cifras': [grafico(g, m) for g in r['cifras']]} if r.get('cifras') else {})}


def fuente(n, m):
    """El nombre de una fuente vigilada, que puede llevar al lado de qué clase es."""
    x = re.fullmatch(r'(.+) \((serie|revista)\)', n)
    return f"{m(x[1]) if x[2] == 'serie' else x[1]} ({'series' if x[2] == 'serie' else 'journal'})" if x else m(n)


def pieza(p, m):
    """De una pieza del archivo solo se traduce lo que escribe el observatorio: los títulos de las obras se quedan como son."""
    q = {**p, 'fuente': m.D.get(p['fuente'], p['fuente']), **({'detalle': m(p['detalle'])} if p.get('detalle') else {}), **({'resena': resena(p['resena'], m)} if p.get('resena') else {})}
    if p.get('serie'):  # estos titulares salen de una plantilla en español
        q['titulo'] = m(p['titulo'])
    return q


class Pagina(html.parser.HTMLParser):
    """Traduce una página ya hecha: textos, atributos que lee una persona y fichas de infografía. No toca lo que lleva su propia lengua."""
    VISIBLES = {'aria-label', 'alt', 'title', 'placeholder', 'data-t'}
    VACIAS = {'meta', 'link', 'img', 'br', 'input', 'hr', 'path', 'circle', 'source'}

    def __init__(self, m):
        super().__init__(convert_charrefs=True)
        self.m, self.s, self.pila = m, [], []

    def _abre(self, tag, at, fin):
        a, propia = dict(at), False
        if tag == 'html':
            a['lang'] = 'en'
        elif a.get('lang'):
            propia = True  # el título de una obra se queda en su lengua, también si es la española
        ajena = propia or any(x[1] for x in self.pila)
        k = []
        for n, v in a.items():
            if v is None:
                k.append(f' {n}')
                continue
            if n in ('data-if', 'data-g'):
                v = json.dumps(grafico(json.loads(v), self.m), ensure_ascii=False)
            elif not ajena and (n in self.VISIBLES or (tag == 'meta' and n == 'content' and (a.get('name') or a.get('property') or '') in ('description', 'og:title', 'og:description', 'og:site_name'))):
                v = self.m(v)
            k.append(f' {n}="{html.escape(v, quote=True)}"')
        self.s.append(f'<{tag}{"".join(k)}{fin}>')
        if not fin and tag not in self.VACIAS:
            self.pila.append((tag, propia))

    def handle_starttag(self, tag, at):
        self._abre(tag, at, '')

    def handle_startendtag(self, tag, at):
        self._abre(tag, at, '/')

    def handle_endtag(self, tag):
        self.s.append(f'</{tag}>')
        while self.pila:
            if self.pila.pop()[0] == tag:
                break

    def handle_data(self, d):
        dentro = self.pila[-1][0] if self.pila else ''
        if dentro in ('script', 'style'):
            self.s.append(d)
        elif dentro == 'title' and (x := re.fullmatch(r'(.*?)(\. ASE|(?<=[?!]) ASE)', d)):
            self.s.append(html.escape(self.m(x[1]) + x[2], quote=False))
        elif not d.strip() or any(x[1] for x in self.pila):
            self.s.append(html.escape(d, quote=False))
        else:
            a, b, c = re.match(r'^(\s*)([\s\S]*?)(\s*)$', d).groups()
            self.s.append(html.escape(a + self.m(b) + c, quote=False))

    def handle_comment(self, d):
        self.s.append(f'<!--{d}-->')

    def handle_decl(self, d):
        self.s.append(f'<!{d}>')

    def unknown_decl(self, d):
        self.s.append(f'<![{d}]>')


def pagina(h, m):
    p = Pagina(m)
    p.CDATA_CONTENT_ELEMENTS = ('script', 'style')
    p.feed(h)
    p.close()
    return ''.join(p.s)


# ---------- la web entera ----------
def _json(ruta, d, m):
    """Un fichero ya compilado de _site/datos, en inglés. `ruta` es relativa a esa carpeta."""
    n = Path(ruta).stem
    if ruta.startswith('diario/dias/'):
        return {**d, 'pases': [{**x, 'sin_respuesta': [fuente(n, m) for n in x.get('sin_respuesta') or []]} for x in d.get('pases') or []], 'piezas': [pieza(p, m) for p in d['piezas']], 'dato': grafico(d.get('dato'), m), 'edicion': d['edicion'] and {**d['edicion'], 'piezas': [{**resena(r, m), **({'pieza': pieza(r['pieza'], m)} if r.get('pieza') else {})} for r in d['edicion']['piezas']]}}
    if ruta.startswith('diario/apartados/') or ruta in ('diario/cielo.json', 'diario/resenas.json'):
        return [pieza(p, m) for p in d]
    if ruta == 'diario/enmiendas.json':  # lo que decía y lo que dice son datos de la obra: no se traducen
        return {'cambios': [{**x, 'que': m(x['que'])} for x in d['cambios']], 'retiradas': [{**x, 'motivo': m(x['motivo'])} for x in d['retiradas']]}
    if ruta == 'diario/cifras.json':
        return [{**x, 'g': grafico(x['g'], m)} for x in d]
    if ruta == 'diario/indice.json':
        return {**d, 'dias': [{**x, **({'t': m(x['t'])} if x.get('t') else {})} for x in d['dias']], 'titulares': [{**x, 't': m(x['t'])} for x in d['titulares']], 'correcciones': [{**x, 'texto': m(x['texto'])} for x in d['correcciones']], 'fuentes': [{**x, 'n': fuente(x['n'], m), **({'error': m(x['error'])} if x.get('error') else {})} for x in d['fuentes']]}
    if ruta == 'hoja.json':  # solo los textos: la aplicación busca las columnas y los estados por su nombre en español
        return {**d, 'tabs': {n: t and [t[0]] + [[(m.busca(c) or c) if c and t[0][i] in HOJA.get(n, ()) else c for i, c in enumerate(f)] for f in t[1:]] for n, t in (d.get('tabs') or {}).items()}}
    d = fichero(n, d, m)
    if n in ('series', 'colecciones'):
        d['cambios'] = [{**c, 'texto': m(c['texto'])} for c in d['cambios']]
        for x in d['series'] + d['contexto'] if n == 'series' else d['colecciones']:
            x['cambios'] = [{**c, 'texto': m(c['texto'])} for c in x['cambios']]
            for k in ('vols', 'espera'):
                if x.get(k):
                    x[k] = [{**v, 'a': m.D.get(v['a'], v['a'])} if v.get('a') else v for v in x[k]]
            if a := x.get('ahora'):
                x['ahora'] = {**a, **{k: m(a[k]) for k in ('edicion', 'nota') if a.get(k)}, **({'n': [[v, m(q)] for v, q in a['n']]} if a.get('n') else {})}
    if n == 'revistas':
        for x in d['revistas']:
            x.update({k: [m(v) for v in x[k]] for k in ('vias', 'fallan') if x.get(k)})
    return d


def _enlaces(h):
    """La página inglesa vive un nivel más abajo: los ficheros comunes se buscan una carpeta más arriba."""
    return re.sub(r'((?:href|src)=")((?:\.\./)*)((?:css|js|fuentes|portadas)/|icono\.svg|ase\.png)', r'\1../\2\3', h)


def web(sitio, dir_, secciones=()):
    """Escribe en sitio/en/ la versión inglesa de todo lo construido: aplicación, páginas propias, datos y canales. `secciones` son las
    direcciones de las que tienen página propia dentro de la aplicación."""
    m, en, n = motor(), sitio / 'en', 0
    for f in (sitio / 'datos' / 'diario' / 'dias').glob('*.json'):
        m.nombres(json.loads(f.read_text(encoding='utf-8'))['piezas'])
    m.nombres(leer(sitio / 'datos' / 'diario' / 'resenas.json', []))
    m.volumenes(leer(sitio / 'datos' / 'colecciones.json', {}).get('colecciones') or [])
    from construir import entrada
    m.D.update({entrada(k): entrada(v) for k, v in m.D.items() if len(k) > 300})  # la descripción de una página es el principio de su texto
    for n, l, a, b in (('series', 'series', 'mide', 'limites'), ('colecciones', 'colecciones', 'publica', 'garantias')):
        c = leer(sitio / 'datos' / f'{n}.json', {})
        for x in (c.get(l) or []) + (c.get('contexto') or []):
            todo_es, todo_en = f'{x[a]} {x[b]}', f'{m(x[a])} {m(x[b])}'
            m.D.update({todo_es: todo_en, entrada(todo_es): entrada(todo_en)})
    n = 0
    for f in sorted((sitio / 'datos').rglob('*.json')):
        r = f.relative_to(sitio / 'datos').as_posix()
        g = en / 'datos' / r
        g.parent.mkdir(parents=True, exist_ok=True)
        g.write_text(json.dumps(_json(r, json.loads(f.read_text(encoding='utf-8')), m), ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    i = interfaz()
    (en / 'datos' / 'idioma.json').write_text(json.dumps({'t': {k: v for k, v in i['textos'].items() if v}, 'p': i['patrones']}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    for f in [sitio / 'index.html', *sorted(sitio.glob('dia/*/index.html')), *sorted(sitio.glob('resena/*/index.html')), *sorted(sitio.glob('serie/*/index.html')), *sorted(sitio.glob('coleccion/*/index.html')), *sorted(sitio.glob('revistas/index.html')), *(sitio / s / 'index.html' for s in secciones)]:
        ruta = f.parent.relative_to(sitio).as_posix()
        ruta = '' if ruta == '.' else ruta + '/'
        h = f.read_text(encoding='utf-8')
        sube = '../' if '<base href=' in h else '../' * (ruta.count('/') + 1)  # con <base>, los enlaces parten ya de en/
        h = _enlaces(pagina(h, m))
        h = re.sub(r'(<link rel="canonical" href="|property="og:url" content=")' + re.escape(dir_), r'\1' + dir_ + 'en/', h)
        h = re.sub(r'<a ([^>]*)href="[^"]*" hreflang="en" lang="en"([^>]*)>.*?</a>', lambda x: f'<a {x[1]}href="{sube}{ruta}" hreflang="es" lang="es"{x[2].replace("English version", "Versión en español")}>' + ('<span>Español</span><span aria-hidden="true">ES</span>' if 'aria-hidden' in x[0] else 'Español') + '</a>', h, flags=re.S)

        def ld(x):
            d = json.loads(x[1])
            en_ = lambda y: {**y, **{k: m(y[k]) for k in ('headline', 'description', 'name') if y.get(k)}, **({'url': y['url'].replace(dir_, dir_ + 'en/')} if str(y.get('url')).startswith(dir_) else {})}
            d = {**en_(d), 'inLanguage': 'en', 'url': dir_ + 'en/' + ruta, **{k: en_(d[k]) for k in ('isPartOf', 'mainEntity') if d.get(k)}}
            return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace('</', '<\\/') + '</script>'
        h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', ld, h, flags=re.S)
        h = h.replace('window.ASE_PUBLICO = true;', "window.ASE_PUBLICO = true; window.ASE_IDIOMA = 'en';")
        g = en / ruta / 'index.html'
        g.parent.mkdir(parents=True, exist_ok=True)
        g.write_text(h, encoding='utf-8')
        n += 1
    (en / 'canales').mkdir(exist_ok=True)
    for f in (sitio / 'canales').glob('*.xml'):
        x = re.sub(r'<(title|description)>(.*?)</\1>', lambda y: f'<{y[1]}>{html.escape(m(html.unescape(y[2])), quote=True)}</{y[1]}>', f.read_text(encoding='utf-8'), flags=re.S)
        x = re.sub(re.escape(dir_) + r'(?=(?:dia|resena|serie|canales)/|</link>)', dir_ + 'en/', x).replace('<language>es<', '<language>en<')
        (en / 'canales' / f.name).write_text(x, encoding='utf-8')
    return n, m


# ---------- órdenes ----------
def cifras_de(t, ingles=False):
    """Las cifras de un texto, para comparar las dos lenguas. Los números escritos con letras no cuentan."""
    l = re.findall(r'\d+(?:[.,]\d+)*', t if ingles else fechas(t))
    return sorted((x if ingles else cifra(x)).replace(',', '') for x in l)


def ediciones(dia=None, n=12):
    fs = sorted((RAIZ / 'datos' / 'ediciones').glob('*.json'))
    return [f for f in (fs if dia else fs[-n:]) if not dia or f.stem == dia]


def sin_traducir(m, t):
    """No tiene traducción, o solo casa con el patrón de otra frase y por dentro seguiría en español: «All los que usaron IA»."""
    r = m.busca(t)
    return r is None or t not in m.D and bool(re.search(r'\b(?:el|los|las|una|un|que|para|con|del|por|en|de|la|su|se|al|es|más)\b', r))


def pendientes(dia=None):
    m, r = motor(), {}
    for t in [t for f in ediciones(dia) for t in de_una_edicion(leer(f, {'piezas': []}))] + ([] if dia else de_las_fichas()):
        if sin_traducir(m, t):
            r[t] = ''
    r.update({t: '' for f in ediciones(dia) for t in del_guion(f.stem) if t not in m.D})  # el podcast no admite nada a medias
    return r


def guardar(nuevos):
    por = {f.stem: set(de_una_edicion(leer(f, {'piezas': []}))) for f in ediciones(n=4000)}
    base = set(de_las_fichas())
    destino = {}
    for k, v in nuevos.items():
        if not isinstance(v, str) or not v.strip():
            continue
        d = next((d for d in sorted(por, reverse=True) if k in por[d]), None)
        destino.setdefault(EN / 'ediciones' / f'{d}.json' if d else EN / 'fichas.json' if k in base else EN / 'interfaz.json', {})[k] = v.strip()
    for f, t in destino.items():
        x = leer(f, {'textos': {}, 'patrones': []} if f.name == 'interfaz.json' else {})
        (x['textos'] if f.name == 'interfaz.json' else x).update(t)
        escribir(f, x)
        print(f'{f.relative_to(RAIZ)}: {len(t)} textos')


def escribir(f, x):
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(x, ensure_ascii=False, indent=0) + '\n', encoding='utf-8')


def comprobar():
    """Avisos sobre lo traducido. No impide publicar: lo que falla se corrige y, mientras, se ve."""
    malas = []
    titulos = {e['n'] for e in (leer(RAIZ / 'datos' / 'base' / 'encuestas.json', {}).get('encuestas') or [])}  # el nombre de una encuesta no se traduce
    for f in [EN / 'fichas.json', EN / 'interfaz.json', *sorted((EN / 'ediciones').glob('*.json'))]:
        x = leer(f, {})
        for a, b in (x.get('textos', x) if f.name == 'interfaz.json' else x).items():
            if f.name != 'interfaz.json' and cifras_de(a) != cifras_de(b, True):
                malas.append(f'{f.name}: no cuadran las cifras de «{a[:70]}»: {cifras_de(a)} y {cifras_de(b, True)}')
            suelto = [x for x in re.findall(r'(?=(\S+ (?:que|para|los|las|una|del|con) \S+))', b) if x not in a]  # lo que está igual en las dos lenguas es un nombre
            if suelto or re.search(r'[—]', b) or (len(a) > 90 and a == b and a not in titulos):
                malas.append(f'{f.name}: parece quedar español o una raya en «{b[:80]}»')
    for a, b in interfaz()['patrones']:
        re.compile(a)
    return malas


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('orden', choices=['faltan', 'guardar', 'comprobar'])
    ap.add_argument('fichero', nargs='?')
    ap.add_argument('--dia')
    a = ap.parse_args()
    if a.orden == 'faltan':
        print(json.dumps(pendientes(a.dia), ensure_ascii=False, indent=1))
    elif a.orden == 'guardar':
        guardar(json.loads(Path(a.fichero).read_text(encoding='utf-8')))
        print('Faltan todavía', len(pendientes(a.dia)))
    else:
        m = comprobar()
        print('\n'.join(m) or 'Inglés correcto')
        f = len(pendientes(a.dia))
        print(f'{f} textos sin traducir' if f else 'No falta nada')
        sys.exit(1 if m else 0)
