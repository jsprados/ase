#!/usr/bin/env python3
"""El guion del podcast de cada día, y la comprobación de que no dice nada que no esté en el boletín de ese día.

  python3 ingesta/guion.py material 2026-12-24     # lo que se puede contar: cada pieza con su texto, sus cifras y sus límites
  python3 ingesta/guion.py comprobar 2026-12-24    # revisa datos/podcast/2026-12-24.json; tiene que terminar en «Guion correcto»
  python3 ingesta/guion.py ver 2026-12-24 en       # el episodio entero, con la entrada y el cierre, y lo que duraría

El guion lo escribe la tarea diaria con las normas de EDICION.md. La entrada, los avisos y el cierre los pone este programa. Si
un día no hay guion, o el que hay no pasa la comprobación, sale uno hecho solo con los textos de la edición. El audio lo hace
prensa/podcast.py en GitHub.
"""
import argparse
import contextlib
import hashlib
import io
import json
import re
import sys

import idioma
from comun import RAIZ, leer, norm

sys.path.insert(0, str(RAIZ))
import construir as C  # noqa: E402

CARPETA = RAIZ / 'datos' / 'podcast'
PRIMERO = '2026-12-14'  # el número 1 del boletín
PALABRAS_MIN = {'es': 152, 'en': 158}  # medido con las dos voces, pausas incluidas

FIJO = {
    'es': {'saludo': 'Esto es ASE, Algoritmos, Sociedad y Evidencia. Boletín número {num}, {dia}.',
           'aviso': 'Somos dos voces sintéticas. Un modelo de lenguaje ha escrito este guion solo con lo que dice el boletín, y la dirección no lo ha revisado. Las fuentes, con sus enlaces, están en las notas del episodio.',
           'aviso_revisado': 'Somos dos voces sintéticas. Un modelo de lenguaje ha escrito este guion solo con lo que dice el boletín, que la dirección ha revisado. Las fuentes, con sus enlaces, están en las notas del episodio.',
           'aviso_auto': 'Somos dos voces sintéticas y hoy leemos el boletín tal cual. Sus textos los ha escrito un modelo de lenguaje, y la dirección no los ha revisado. Las fuentes, con sus enlaces, están en las notas del episodio.',
           'breve': 'Y ahora, en breve.', 'dato': 'El dato oficial del día.', 'metodo': 'Y antes de cerrar, una nota de método.',
           'cierre': 'Hasta aquí el boletín número {num}. La lista completa de lo que ha entrado hoy, el PDF y la transcripción están en www.ase.es, con ese de sociedad.',
           'fin': 'Si encuentras un error, avísanos desde la web: lo corregido queda anotado. Dirige ASE Juan Sebastián Fernández-Prados, de la Universidad de Almería. Hasta mañana.',
           'fuente': 'La fuente es {f}.',
           'cap_entrada': 'Entrada', 'cap_dato': 'El dato oficial del día', 'cap_metodo': 'Nota de método', 'cap_cierre': 'Cierre'},
    'en': {'saludo': 'This is ASE, Algorithms, Society and Evidence. Bulletin number {num}, {dia}.',
           'aviso': 'We are two synthetic voices. A language model wrote this script using only what the bulletin says, and the director has not reviewed it. The sources, with their links, are in the episode notes.',
           'aviso_revisado': 'We are two synthetic voices. A language model wrote this script using only what the bulletin says, and the director has reviewed that bulletin. The sources, with their links, are in the episode notes.',
           'aviso_auto': 'We are two synthetic voices, and today we read the bulletin as it stands. A language model wrote its texts, and the director has not reviewed them. The sources, with their links, are in the episode notes.',
           'breve': 'And now, in brief.', 'dato': "Today's official figure.", 'metodo': 'And before we close, a note on method.',
           'cierre': 'That was bulletin number {num}. The full list of what came in today, the PDF and the transcript are at www.ase.es.',
           'fin': 'If you find a mistake, tell us through the website: corrections are put on record. ASE is directed by Juan Sebastián Fernández-Prados, of the University of Almería. Until tomorrow.',
           'fuente': 'The source is {f}.',
           'cap_entrada': 'Opening', 'cap_dato': "Today's official figure", 'cap_metodo': 'A note on method', 'cap_cierre': 'Close'}}

_todo = _ingles = None


def cargar():
    """Las ediciones y sus piezas, una sola vez. construir.cargar avisa por pantalla de lo que no se publica."""
    global _todo
    if _todo is None:
        with contextlib.redirect_stdout(io.StringIO()):
            _todo = C.cargar()
    return _todo


def _motor():
    global _ingles
    if _ingles is None:
        _ingles = idioma.motor()
    return _ingles


def numero(dia):
    return sorted(d for d in cargar()[2] if d >= PRIMERO).index(dia) + 1


# ---------- lo que se puede contar ----------
def _hojas(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from _hojas(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _hojas(v)
    elif x is not None:
        yield x


ABREVIADO = [('EE. UU.', 'Estados Unidos'), ('UE-27', 'Unión Europea'), ('UE', 'Unión Europea'), ('FP', 'formación profesional')]


def cifras(t):
    """Las cifras de un texto, con «33,0» y «33» como la misma."""
    out = set()
    for x in idioma.cifras_de(t):
        try:
            out.add(f'{float(x):.10g}')
        except ValueError:
            out.add(x)
    return out


def esta(c, n):
    """Una cifra vale si es la del boletín o su redondeo: 16,6 puede decirse «17», y 54,76, «54,8» o «55»."""
    if c in n:
        return True
    try:
        v, d = float(c), len(c.partition('.')[2])
        return any(abs(v - float(x)) <= .5 * 10 ** -d + 1e-9 and abs(v - float(x)) < .03 * abs(float(x)) for x in n if '.' in x)
    except ValueError:
        return False


def material(r=None, p=None, dato=None):
    """El texto y las cifras del boletín sobre una pieza: su reseña, sus infografías y los datos de la obra."""
    t, n = [], set()
    for x in _hojas([{k: v for k, v in (r or {}).items() if k not in ('id', 'ambitos')}, {k: v for k, v in (p or {}).items() if k in ('titulo', 'autores', 'editores', 'fuente', 'fecha', 'detalle')}, dato]):
        if isinstance(x, (int, float)) and not isinstance(x, bool):
            n.add(f'{x:.10g}')
        elif not str(x).startswith('http'):
            t.append(str(x))
    t = ' · '.join(t)
    t += ' · ' + ' '.join(b for a, b in ABREVIADO if a in t)
    if p and p.get('fecha'):
        t += ' · ' + C.fecha_larga(p['fecha'])
    return t, n | cifras(t)


VACIAS = set('como para pero esta este estos estas entre sobre desde hasta quien quienes cada anos porque cuando donde tambien tiene tienen hace mismo misma otro otra otros otras dice dicen solo casi segun mucho menos'.split())
raices = lambda t: {w[:5] for w in re.findall(r'[a-zñ]{4,}', norm(t)) if w not in VACIAS}


def menciones(t):
    """Las cifras de un texto, una a una, con lo que cuentan: [(cifra, si es un porcentaje, raíz del nombre que la sigue)]."""
    l = [(m, next(iter(cifras(m[0])), '')) for m in re.finditer(r'\d+(?:[.,]\d+)*', t)]
    pct = [bool(re.match(r'\s?%', t[m.end():])) for m, _ in l]
    for i in range(len(l) - 2, -1, -1):  # «del 27 al 74%» son dos porcentajes
        pct[i] = pct[i] or pct[i + 1] and bool(re.fullmatch(r',?\s?(?:al?|y|o|e|hasta|y el|y del|frente al|y entre el|a un)\s', t[l[i][0].end():l[i + 1][0].start()]))
    sigue = [re.match(r'\s(?:de (?:los |las )?|millones de )?([a-zñáéíóúü]{4,})', t[m.end():]) for m, _ in l]
    return [(c, p, norm(x[1])[:5] if x and not p and norm(x[1]) not in VACIAS else '') for (_, c), p, x in zip(l, pct, sigue) if c]


def contextos(r=None, p=None, dato=None):
    """De qué habla el boletín cada vez que da una cifra: [(cifra, si es un porcentaje, raíces de su frase, raíces de alrededor)]. En
    las infografías, el rótulo de su fila: así se ve si a una cifra se le ha cambiado el dueño."""
    out = []

    def texto(t):
        l = [x for x in re.split(r'(?<=[.;:!?])\s+', re.sub(r'\bEE\. UU\.', 'Estados Unidos', t)) if x]
        for i, x in enumerate(l):
            out.extend((c, q, raices(x), raices(' '.join(l[max(0, i - 1):i + 2]))) for c, q, _ in menciones(x))

    def grafico(g):
        todo, q = raices(' '.join(str(g.get(k) or '') for k in ('titulo', 'sub', 'unidad'))), g.get('unidad') in (None, '%')

        def suma(v, rotulo):
            for i, x in enumerate(v if isinstance(v, list) else [v]):
                if isinstance(x, (int, float)) and not isinstance(x, bool):
                    ejes = raices(' '.join([str(rotulo or ''), *(str(k[i]) for k in (g.get('opciones') or [], g.get('x') or []) if isinstance(v, list) and i < len(k))]))
                    out.append((f'{x:.10g}', q, ejes | todo, ejes or todo))
        for x in [y for k in ('datos', 'filas', 'series') for y in g.get(k) or [] if isinstance(y, dict)]:
            texto(str(x.get('n') or ''))
            for k, v in x.items():
                if k != 'n':
                    suma(v, x.get('n'))
        for k in ('titulo', 'sub', 'leer', 'fuente', 'resto'):
            texto(str(g.get(k) or ''))
    r = r or {}
    for k in ('titular', 'resena', 'critica', 'detalle'):
        texto(r.get(k) or '')
    for g in [r.get('cifra'), *(r.get('cifras') or []), dato]:
        if g:
            grafico(g)
    if p:
        texto(f'{p["titulo"]} {p.get("fecha") and C.fecha_larga(p["fecha"])}')
    return out


def dueno(c, pct, cosa, aqui, hay_pct, ctx):
    """Si el boletín da esa cifra, con esa unidad, hablando de lo mismo."""
    return any(esta(c, {n}) and (q == pct or not pct and hay_pct) and (not w or w & aqui) and (not cosa or cosa in f or not f) for n, q, f, w in ctx)


LETRAS = {'tres': 3, 'cuatro': 4, 'cinco': 5, 'seis': 6, 'siete': 7, 'ocho': 8, 'nueve': 9, 'diez': 10, 'once': 11, 'doce': 12, 'trece': 13, 'catorce': 14, 'quince': 15, 'dieciséis': 16, 'diecisiete': 17, 'dieciocho': 18, 'diecinueve': 19, 'veinte': 20, 'veintiuno': 21,
          'treinta': 30, 'cuarenta': 40, 'cincuenta': 50, 'sesenta': 60, 'setenta': 70, 'ochenta': 80, 'noventa': 90, 'cien': 100, 'mil': 1000, 'mitad': '', 'tercio': '', 'tercios': '', 'cuartos': '', 'cuarta': '', 'quinta': '', 'décima': '', 'doble': '', 'dobla': '', 'triple': '', 'triplica': '', 'duplica': '', 'multiplica': '', 'mayoría': '', 'docena': '', 'millones': '', 'millón': ''}
PROPAGANDA = r'revolucion|sin precedentes|impactante|increíble|espectacular|asombros|fascinante|apasionante|alucinante|bombazo|histórico|imprescindible|game.?changer|como todos sabemos|obviamente|evidentemente|sin duda|(?<!no )está claro'
CERTEZA = [r'\bdemuestra[n]?\b', r'\bconfirma[n]?\b', r'(?<!no )\bprueba[n]? que\b', r'\bpor primera vez\b', r'(?<!no una )\bcausa[n]?\b', r'\bprovoca[n]?\b', r'\bgracias a la IA\b', r'\bsiempre\b', r'\bnunca\b']
LIMITE = r'\bno (?:\w+ ){0,3}(?:dice|mide|miden|prueba|representa|permite|indica|explica|aclara|consta|cuenta|vale|valen|significa|es|son|está|hay|ha|se|compara|recoge|incluye|sabe|comprueba|detalla|equivale|afirma|da|dan|dicen|representan|indican|cuánto|cuánta)\b|no concluyente|documento de parte|sin revisar|revisión por pares|estimaci|supuesto|\basocia|voluntari|preliminar|cualitativ|un único|un solo|una sola|letra pequeña|ojo|cautela|limitaci|límite|ensayo|teóric|jurídic|opinión|tampoco|interpreta|dispers'


def comprobar(dia, g=None):
    """Los fallos de un guion. Cada cifra y cada nombre tienen que estar en lo que el boletín dice de esa pieza."""
    dias, por_id, ediciones = cargar()
    g = g if g is not None else leer(CARPETA / f'{dia}.json', None)
    if not g:
        return [f'no hay guion en datos/podcast/{dia}.json']
    if dia not in ediciones:
        return [f'{dia} no tiene edición']
    ed, X, f = ediciones[dia], dias[dia], []
    R = {r['id']: r for r in ed['piezas']}
    mat = {i: material(r, por_id[i]) for i, r in R.items()}
    ctx = {i: contextos(r, por_id[i]) for i, r in R.items()}
    dato = (X.get('dato') or {}).get('g')
    mat['dato'], ctx['dato'] = material(dato=dato), contextos(dato=dato)
    vocab = {norm(w) for w in re.findall(r"[\w'’-]+", ' '.join([m[0] for m in mat.values()] + [material(p=p)[0] for p in X['piezas']] + [a for a, _ in ABREVIADO]))} | {'ase', 'ia', 'pdf', 'unido', 'estados', 'unidos', 'europa'}
    vocab |= {s for w in list(vocab) for s in w.split('-')}

    def texto(donde, t, ids, antes=''):
        t0, n0 = ' '.join(mat[i][0] for i in ids), set().union(*(mat[i][1] for i in ids))
        w0 = set(re.findall(r'\w+', t0.lower()))
        aqui = raices(antes + ' ' + t)
        for c, pct, cosa in menciones(t):
            if not esta(c, n0):
                f.append(f'{donde}: la cifra {c} no está en lo que el boletín dice de esa pieza: «{t[:90]}»')
            elif not re.fullmatch(r'(?:19|20)\d\d', c) and not dueno(c, pct, cosa, aqui, '%' in t, [x for i in ids for x in ctx[i]]):
                f.append(f'{donde}: la cifra {c} está en el boletín, pero hablando de otra cosa: «{t[:90]}»')
        for w in set(re.findall(r'\w+', t.lower())) & set(LETRAS):
            if w not in w0 and str(LETRAS[w]) not in n0:
                f.append(f'{donde}: «{w}» no está en lo que el boletín dice de esa pieza: «{t[:90]}»')
        for m in re.finditer(r"(?<![.?!:¿¡«\n]\s)(?<![¿¡«])(?<!^)\b([A-ZÁÉÍÓÚÑÜ][\w'’-]+)", t):
            if norm(m[1]) not in vocab and not (m[1].isupper() and norm(m[1]) in vocab):
                f.append(f'{donde}: el nombre «{m[1]}» no está en el boletín')
        if (m := re.search(PROPAGANDA, t, re.I)) and m[0].lower() not in t0.lower():
            f.append(f'{donde}: adjetivo o muletilla de propaganda: «{m[0]}»')
        for c in CERTEZA:
            if (m := re.search(c, t, re.I)) and not re.search(c, t0, re.I):
                f.append(f'{donde}: «{m[0]}» afirma más que el boletín')
        if re.search(r'[—–(){}\[\]*_#]|https?:|\bwww\.', t):
            f.append(f'{donde}: hay rayas, paréntesis, direcciones u otros signos que no se dicen: «{t[:80]}»')
        if not 3 <= len(t.split()) <= 64:
            f.append(f'{donde}: un turno va de 3 a 64 palabras, y este tiene {len(t.split())}')
        if not re.search(r'[.?!]$', t):
            f.append(f'{donde}: falta el punto final en «{t[-40:]}»')

    B, orden = g.get('bloques') or [], [r['id'] for r in ed['piezas']]
    ap = next(r['id'] for r in ed['piezas'] if r['lugar'] == 'apertura')
    texto('gancho', g.get('gancho') or '', [ap])
    if [b['id'] for b in B if b['tipo'] == 'fondo'][:1] != [ap]:
        f.append('el primer bloque a fondo tiene que ser la apertura del boletín')
    faltan = [i for i in orden if i not in {b.get('id') for b in B}]
    if any(R[i]['lugar'] != 'breve' for i in faltan) or len(faltan) > 1:
        f.append(f'faltan piezas del boletín: {[R[i]["titular"][:50] for i in faltan]}')
    fases = [('fondo', 'breve', 'dato', 'metodo').index(b['tipo']) for b in B]
    if fases != sorted(fases) or fases.count(2) > 1 or fases.count(3) != 1:
        f.append('el orden es: piezas a fondo, breves, el dato oficial si lo hay, y una sola nota de método')
    for b in B:
        i, tur = b.get('id'), b.get('turnos') or []
        donde = f'{b["tipo"]} {i or ""}'.strip()
        if b['tipo'] in ('fondo', 'breve') and i not in R:
            f.append(f'{donde}: esa pieza no está en la edición')
            continue
        if b['tipo'] == 'dato' and not dato:
            f.append('dato: ese día no hay dato oficial')
            continue
        ids = [i] if i else ['dato'] if b['tipo'] == 'dato' else [x for x in b.get('ids') or []]
        if not ids or any(x not in mat for x in ids):
            f.append(f'{donde}: la nota de método dice en «ids» en qué piezas se apoya')
            continue
        for k, (v, t) in enumerate(tur):
            if v not in ('A', 'B'):
                f.append(f'{donde}: las voces son A y B')
            texto(donde, t, ids, tur[k - 1][1] if k else '')
        todo = ' '.join(t for _, t in tur)
        if any(tur[k][0] == tur[k + 1][0] for k in range(len(tur) - 1)):
            f.append(f'{donde}: dos turnos seguidos de la misma voz; únelos')
        if b['tipo'] == 'fondo':
            if len(tur) < 3:
                f.append(f'{donde}: una pieza a fondo tiene al menos tres turnos, con las dos voces')
            if not re.search(LIMITE, todo, re.I):
                f.append(f'{donde}: falta el límite del estudio')
        elif len(tur) > (4 if b['tipo'] == 'metodo' else 3):
            f.append(f'{donde}: demasiados turnos')
        if i:
            p, r = por_id[i], R[i]
            quien = [w for a in (p.get('autores') or []) + (p.get('editores') or []) for w in re.findall(r'[\w’\'-]{3,}', ' '.join(a))] + re.findall(r'[A-ZÁÉÍÓÚÑ][\w-]{2,}', p['fuente'])
            if not any(norm(q) in {norm(w) for w in re.findall(r"[\w'’-]+", todo)} for q in quien):
                f.append(f'{donde}: hay que decir de quién es: {C.de_quien(p)[:90]}')
            if p['apartado'] == 'preprints' and not re.search(r'preprint|revisión por pares|documento de trabajo', todo, re.I):
                f.append(f'{donde}: es un preprint y no se dice')
            if (r.get('emisor') or p.get('emisor')) == 'C' and not re.search(r'empresa|consultora|compañía|vende|laboratorio|corporativ', todo, re.I):
                f.append(f'{donde}: el emisor es una empresa y no se dice')
            if re.search(r'\bClaude\b', r['resena']) and 'Claude' not in todo:
                f.append(f'{donde}: el estudio incluye a Claude, y hay que decirlo')
    n = palabras(g)
    if not 520 <= n <= 1150:
        f.append(f'el guion tiene {n} palabras; el margen va de 520 a 1.150')
    return list(dict.fromkeys(f))


def palabras(g):
    return len(' '.join([g.get('gancho') or ''] + [t for b in g.get('bloques') or [] for _, t in b['turnos']]).split())


# ---------- el episodio completo ----------
def automatico(dia, di=lambda t: t):
    """Un guion hecho solo con los textos de la edición, para los días en que nadie lo ha escrito. `di` los pasa al inglés."""
    dias, por_id, ediciones = cargar()
    ed, B = ediciones[dia], []
    frases = lambda t: [x for x in re.split(r'(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡«“])', t) if x and not re.search(r'\bEE\.$', x)]
    for r in sorted(ed['piezas'], key=lambda r: ('apertura', 'principal', 'breve').index(r['lugar'])):
        l, tur = frases(di(r['resena'])), [['A', di(r['titular']) + '.']]
        paso = 1 if r['lugar'] == 'breve' else 2
        for k in range(0, len(l), paso):
            tur.append(['B' if tur[-1][0] == 'A' else 'A', ' '.join(l[k:k + paso])])
        B.append({'tipo': 'breve' if r['lugar'] == 'breve' else 'fondo', 'id': r['id'], 'turnos': tur, 'fuente': por_id[r['id']]['fuente']})
    return {'dia': dia, 'auto': True, 'gancho': next(di(r['titular']) for r in ed['piezas'] if r['lugar'] == 'apertura') + '.', 'bloques': B}


def episodio(dia, lengua='es', auto=False):
    """Todo lo que se oye, en orden: [{tipo, id, titulo, turnos: [(voz, texto)]}]. Con `auto`, el que se hace sin guion. Devuelve None
    si no hay guion o, en inglés, si falta alguna traducción. El primer bloque lleva en `h` la huella de lo que es propio de ese día:
    si mañana cambian la entrada o el cierre, los episodios viejos no se rehacen."""
    dias, por_id, ediciones = cargar()
    g, F, ed = None if auto else leer(CARPETA / f'{dia}.json', None), FIJO[lengua], ediciones[dia]
    m = _motor() if lengua == 'en' else None

    def di(t):
        if m and t not in m.D:
            raise LookupError(t)
        return m.D[t] if m else t
    if not g and not auto:
        return None
    R, num, propio = {r['id']: r for r in ed['piezas']}, numero(dia), []
    fecha = C.dia_largo(dia) if lengua == 'es' else m(C.dia_largo(dia).capitalize())
    try:
        dilo = (lambda t: t) if auto else di  # lo automático ya está en su lengua
        g = automatico(dia, di) if auto else g
        out = [{'tipo': 'gancho', 'titulo': F['cap_entrada'], 'turnos': [('A', dilo(g['gancho']))]},
               {'tipo': 'saludo', 'turnos': [('B', F['saludo'].format(num=num, dia=fecha)), ('A', F['aviso_revisado' if ed.get('revisada') else 'aviso_auto' if auto else 'aviso'])]}]
        antes = 'fondo'
        for b in g['bloques']:
            tur = [(v, dilo(t)) for v, t in b['turnos']]
            propio.append([b['tipo'], b.get('id'), tur])
            if auto:
                tur.append(('B' if tur[-1][0] == 'A' else 'A', F['fuente'].format(f=b['fuente'])))
            x = {'tipo': b['tipo'], 'id': b.get('id'), 'turnos': tur}
            x['titulo'] = di(R[b['id']]['titular']) if b.get('id') else F['cap_' + b['tipo']]
            if b['tipo'] not in ('fondo', antes):  # la entradilla de las breves, del dato y de la nota
                x['turnos'] = [('B' if tur[0][0] == 'A' else 'A', F[b['tipo']])] + tur
            antes = b['tipo']
            out.append(x)
    except LookupError:
        return None
    out.append({'tipo': 'cierre', 'titulo': F['cap_cierre'], 'turnos': [('A', F['cierre'].format(num=num)), ('B', F['fin'])]})
    out[0]['h'] = hashlib.sha1(json.dumps([lengua, auto, bool(ed.get('revisada')), out[0]['turnos'], propio], ensure_ascii=False).encode()).hexdigest()[:12]
    return out


def minutos(ep, lengua='es'):
    return sum(len(t.split()) for b in ep for _, t in b['turnos']) / PALABRAS_MIN[lengua] + len(ep) * 1.1 / 60


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('orden', choices=['material', 'comprobar', 'ver'])
    ap.add_argument('dia')
    ap.add_argument('lengua', nargs='?', default='es')
    a = ap.parse_args()
    if a.orden == 'material':
        dias, por_id, ediciones = cargar()
        for r in ediciones[a.dia]['piezas']:
            print(f'\n[{r["lugar"]}, {r["id"]}, {por_id[r["id"]]["apartado"]}] {C.de_quien(por_id[r["id"]])}\n{material(r, por_id[r["id"]])[0]}')
        print('\n[dato]', material(dato=(dias[a.dia].get('dato') or {}).get('g'))[0])
    elif a.orden == 'comprobar':
        f = comprobar(a.dia)
        print('\n'.join('FALLO ' + x for x in f) or f'Guion correcto: {palabras(leer(CARPETA / f"{a.dia}.json"))} palabras, unos {minutos(episodio(a.dia)):.1f} minutos')
        sys.exit(1 if f else 0)
    else:
        ep = episodio(a.dia, a.lengua) or episodio(a.dia, a.lengua, auto=True)
        if not ep:
            sys.exit('Falta la traducción de alguna frase: python3 ingesta/idioma.py faltan')
        for b in ep:
            print(f'\n--- {b["tipo"]}{": " + b["titulo"] if b.get("titulo") else ""}')
            for v, t in b['turnos']:
                print(f'{v}: {t}')
        print(f'\nUnos {minutos(ep, a.lengua):.1f} minutos')
