"""Pasa un texto escrito a como se dice en voz alta, en español y en inglés: cifras, porcentajes, siglas y nombres.

Las voces sintéticas leen mal los decimales y los millares («27,1%», «5.273»), así que las cifras se les dan en letra. Lo usa
prensa/podcast.py para el audio y para comprobar lo que se oye. La transcripción que se publica conserva el texto original.

  python3 prensa/decir.py es "El 27,1% de 5.273 personas"
"""
import re
import sys

# ---------- cifras en español ----------
U = 'cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro veinticinco veintiséis veintisiete veintiocho veintinueve'.split()
D = {3: 'treinta', 4: 'cuarenta', 5: 'cincuenta', 6: 'sesenta', 7: 'setenta', 8: 'ochenta', 9: 'noventa'}
C = {1: 'ciento', 2: 'doscientos', 3: 'trescientos', 4: 'cuatrocientos', 5: 'quinientos', 6: 'seiscientos', 7: 'setecientos', 8: 'ochocientos', 9: 'novecientos'}


def _tres(n):
    if n == 100:
        return 'cien'
    r = [C[n // 100]] if n >= 100 else []
    n %= 100
    if n >= 30:
        r.append(D[n // 10] + (f' y {U[n % 10]}' if n % 10 else ''))
    elif n:
        r.append(U[n])
    return ' '.join(r)


def _corta(t):
    """Delante de «mil», «millones» o un nombre masculino: veintiún mil, un millón."""
    return re.sub(r'veintiuno$', 'veintiún', re.sub(r'\buno$', 'un', t))


def cardinal(n, genero=''):
    """genero: «m» o «f» si detrás va un nombre; vacío si la cifra va sola."""
    if n == 0:
        return 'cero'
    r, millones, miles, resto = [], n // 10**6, n // 1000 % 1000, n % 1000
    if millones:
        r.append('un millón' if millones == 1 else _corta(cardinal(millones)) + ' millones')
    fem = lambda t: re.sub(r'(tos|entos)\b', lambda m: m[0][:-2] + 'as', t)
    if miles:
        t = '' if miles == 1 else _corta(_tres(miles))
        r.append(((fem(t).replace('veintiún', 'veintiuna') if genero == 'f' else t) + ' mil').strip())
    if resto:
        t = _tres(resto)
        r.append(_corta(t) if genero == 'm' else re.sub(r'uno$', 'una', fem(t)) if genero == 'f' else t)
    return ' '.join(r)


MASC = {'problemas', 'programas', 'sistemas', 'temas', 'idiomas', 'días', 'mapas', 'esquemas', 'dilemas', 'poemas', 'periodistas', 'especialistas', 'juristas', 'artistas', 'gigas', 'gramas', 'futbolistas', 'países', 'meses', 'autores', 'informes', 'docentes', 'estudiantes', 'puntos', 'millones'}
FEM = {'veces', 'voces', 'luces', 'imágenes', 'mujeres', 'redes', 'series', 'leyes', 'bases', 'clases', 'fases', 'partes', 'frases', 'tardes', 'noches', 'bodegas', 'actas', 'tesis', 'crisis', 'webs', 'pymes', 'apps', 'fuentes', 'variables', 'aplicaciones'}


def genero(sig):
    """El género del nombre que sigue a la cifra, por su terminación. Si hay duda, masculino, que es el que no cambia la cifra."""
    p = [x for x in re.findall(r'[a-záéíóúüñ]+', sig.lower())[:2]]
    if not p or not sig[:1].isspace():
        return ''
    a = p[0]
    if a in ('de', 'por', 'y', 'o', 'a', 'al', 'en', 'del', 'con', 'que', 'mil', 'es', 'el', 'la', 'los', 'las', 'hasta', 'son', 'coma', 'frente', 'para', 'sobre', 'entre', 'como', 'más', 'menos', 'se', 'ya', 'no', 'pero', 'cuando', 'según', 'era', 'eran', 'fue'):
        return ''
    if a in MASC:
        return 'm'
    if a in FEM or re.search(r'(?:as|ciones|siones|dades|tudes|umbres|a)$', a):
        return 'f'
    return 'm'


def numero(t, sig=''):
    """«1.094.208», «27,1» o «2026», en letra. `sig` es el texto que viene detrás."""
    ent, _, dec = t.partition(',')
    n = int(ent.replace('.', ''))
    if dec:
        ceros = len(dec) - len(dec.lstrip('0'))
        return f'{cardinal(n)} coma ' + ' '.join(['cero'] * ceros + ([cardinal(int(dec))] if int(dec) else []))
    return cardinal(n, genero(sig))


# ---------- cifras en inglés ----------
E = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
T = {2: 'twenty', 3: 'thirty', 4: 'forty', 5: 'fifty', 6: 'sixty', 7: 'seventy', 8: 'eighty', 9: 'ninety'}


def _dos(n):
    return E[n] if n < 20 else T[n // 10] + (f'-{E[n % 10]}' if n % 10 else '')


def ingles(n):
    r = []
    for m, nombre in ((10**9, 'billion'), (10**6, 'million'), (1000, 'thousand')):
        if n >= m:
            r.append(f'{ingles(n // m)} {nombre}')
            n %= m
    if n >= 100:
        r.append(f'{E[n // 100]} hundred' + (f' and {_dos(n % 100)}' if n % 100 else ''))
    elif n or not r:
        r.append(('and ' if r else '') + _dos(n))
    return ' '.join(r)


def anio(n):
    a, b = divmod(n, 100)
    return ingles(n) if n in range(2000, 2010) else f'{_dos(a)} hundred' if not b else f'{_dos(a)} {"oh " if b < 10 else ""}{_dos(b)}'


def number(t):
    ent, _, dec = t.partition('.')
    n = int(ent.replace(',', ''))
    if dec:
        return f'{ingles(n)} point ' + ' '.join(E[int(c)] for c in dec)
    return anio(n) if ',' not in t and len(t) == 4 and 1500 <= n < 2100 else ingles(n)


# ---------- siglas y nombres ----------
LETRA = {'es': dict(zip('ABCDEFGHIJKLMNÑOPQRSTUVWXYZ', 'a be ce de e efe ge hache i jota ca ele eme ene eñe o pe cu erre ese te u uve uve-doble equis i-griega zeta'.split())), 'en': {}}
COMUN = [(r'\barXiv\b', 'Arcaiv'), (r'\bSocArXiv\b', 'Soc Arcaiv'), (r'\bbioRxiv\b', 'Bio Arcaiv'), (r'\bmedRxiv\b', 'Med Arcaiv')]
DICHO = {
    'es': [(r'\bEE\.\s?UU\.?', 'Estados Unidos'), (r'\bUE-27\b', 'Unión Europea de veintisiete'), (r'\bUE\b', 'Unión Europea'), (r'\bASE\b', 'Ase'), (r'\bwww\.ase\.es\b|\base\.es\b', 'ase punto es'), (r'\bPISA\b', 'Pisa'), (r'\bUNESCO\b', 'Unesco'), (r'\bUNICEF\b', 'Unicef'), (r'\bORBIS\b', 'Orbis'),
           (r'\bCIS\b', 'Cis'), (r'\bPUCP\b', 'pe u ce pe'), (r'\bAI Now\b', 'Ei Ai Nau'), (r'\bPDF\b', 'pe de efe'), (r'\bRSS\b', 'erre ese ese'), (r'\bpreprint(s?)\b', r'príprint\1'), (r'\bChatGPT\b', 'Chat ge pe te'), (r'\bGPT\b', 'ge pe te'), (r'\bn\.º|\bnúm\.', 'número')],
    'en': [(r'\bASE\b', 'Ahseh'), (r'\bwww\.ase\.es\b|\base\.es\b', 'a s e dot e s'), (r'\bUNESCO\b', 'Unesco'), (r'\bUNICEF\b', 'Unicef'), (r'\bPISA\b', 'Pisa'), (r'\bUS\b', 'U.S.'), (r'\bORBIS\b', 'Orbis'), (r'\bpreprint(s?)\b', r'pre-print\1')]}
LEIBLES = {'IA', 'AI', 'OCDE', 'OPEP', 'OTAN', 'ONU', 'INE', 'NASA', 'RAND', 'DATO'}


def decir(t, lengua='es'):
    t = re.sub(r'[«»“”"]', '', t).replace('’', "'").replace('…', '...')
    for a, b in COMUN + DICHO[lengua]:
        t = re.sub(a, b, t)
    if lengua == 'es':
        t = re.sub(r'(\w) & (\w)', r'\1 and \2', t)
        t = re.sub(r'\b([A-ZÑ]{2,5})\b', lambda m: m[1] if m[1] in LEIBLES else ' '.join(LETRA['es'][c] for c in m[1]).replace('-', ' '), t)
        t = re.sub(r'(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)(\s?%)?', lambda m: numero(m[1], '' if m[2] else t[m.end():]) + (' por ciento' if m[2] else ''), t)
    else:
        t = re.sub(r'\b(\d{1,3}),000 million\b', r'\1 billion', t)
        t = re.sub(r'(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(\s?%)?', lambda m: number(m[1]) + (' percent' if m[2] else ''), t)
    return re.sub(r'\s+', ' ', t).strip()


if __name__ == '__main__':
    print(decir(sys.argv[2], sys.argv[1]))
