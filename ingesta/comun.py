"""Utilidades de la recogida diaria: red, texto, claves y fechas. Solo biblioteca estándar."""
import contextlib
import datetime as dt
import email.utils
import gzip
import hashlib
import html
import http.client
import json
import os
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO = RAIZ / 'datos' / 'archivo'
EDICIONES = RAIZ / 'datos' / 'ediciones'
CACHE = RAIZ / '.cache'
MADRID = ZoneInfo('Europe/Madrid')
AGENTE = 'Mozilla/5.0 (compatible; ASE-observatorio/3.0; +https://www.ase.es/)'
APARTADOS = ['libros', 'articulos', 'preprints', 'informes', 'encuestas', 'datos', 'normas']

# Segundos mínimos entre dos peticiones al mismo servidor
PAUSAS = {'api.crossref.org': 1.2, 'export.arxiv.org': 3.2, 'doaj.org': .7, 'openlibrary.org': .5, 'api.osf.io': .5,
          'api.openalex.org': .2, 'www.eurofound.europa.eu': 2, 'wikimedia.org': 1.5, 'link.springer.com': 1.5, 'opac.sbn.it': 1, 'services.dnb.de': 1, 'www.dykinson.com': 1.5, 'unebook.es': 2,
          'directory.doabooks.org': 10, 'library.oapen.org': 10, 'swisscovery.slsp.ch': 10}  # los tres últimos lo piden en su robots.txt
# Servidores que solo admiten una petición a la vez
DE_UNA_EN_UNA = {'api.crossref.org': threading.Lock(), 'export.arxiv.org': threading.Lock(), 'openlibrary.org': threading.Lock()}
_cerrojo, _ultima = threading.Lock(), {}
_fin = [None]  # cuándo se deja de pedir; lo fija tope()


def tope(segundos):
    """Desde ahora y pasado ese tiempo, toda petición falla enseguida. Así una fuente lenta no hace perder lo que han dado las demás."""
    _fin[0] = time.monotonic() + segundos if segundos else None


def _queda():
    return _fin[0] - time.monotonic() if _fin[0] else 9999


def _turno(servidor):
    pausa = PAUSAS.get(servidor, .25)
    with _cerrojo:
        ahora = time.monotonic()
        salida = max(ahora, _ultima.get(servidor, 0) + pausa)
        _ultima[servidor] = salida
    if salida > ahora:
        time.sleep(salida - ahora)


def _abrir(servidor, peticion, espera):
    if _queda() <= 0:
        raise RuntimeError(f'se acabó el tiempo de la recogida antes de leer {servidor}')
    _turno(servidor)
    return urllib.request.urlopen(peticion, timeout=min(espera, max(_queda(), 5)))


def pedir(url, cabeceras=None, datos=None, espera=45, intentos=4):
    """Descarga una dirección. Reintenta ante límites de uso y fallos del servidor, con espera creciente."""
    servidor = urllib.parse.urlsplit(url).hostname or ''
    copia = CACHE / 'http' / hashlib.sha1(url.encode() + (datos or b'')).hexdigest() if os.environ.get('ASE_COPIA_HTTP') else None
    if copia and copia.exists():  # solo para desarrollo: no repite peticiones ya hechas
        return copia.read_bytes()
    cab = {'User-Agent': AGENTE, 'Accept': '*/*', 'Accept-Encoding': 'gzip', **(cabeceras or {})}
    for i in range(intentos):
        turno = DE_UNA_EN_UNA.get(servidor) or contextlib.nullcontext()
        try:
            with turno, _abrir(servidor, urllib.request.Request(url, headers=cab, data=datos), espera) as r:
                b = r.read()
                b = gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b
                if copia:
                    copia.parent.mkdir(parents=True, exist_ok=True)
                    copia.write_bytes(b)
                return b
        except urllib.error.HTTPError as e:
            if e.code not in (408, 425, 429, 500, 502, 503, 504) or i == intentos - 1:
                raise RuntimeError(f'{e.code} de {servidor}') from None
            aviso = e.headers.get('Retry-After') or ''
            time.sleep(min(max(_queda(), 0), min(int(aviso), 60) if aviso.isdigit() and int(aviso) else (12 if e.code == 429 else 4) * 2 ** i))  # quien pide calma la necesita de verdad
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError, http.client.HTTPException) as e:
            if i == intentos - 1:
                raise RuntimeError(f'sin respuesta de {servidor}: {str(getattr(e, "reason", e))[:80]}') from None
            time.sleep(min(max(_queda(), 0), 3 * 2 ** i))


def pedir_json(url, **k):
    k.setdefault('cabeceras', {}).setdefault('Accept', 'application/json')
    return json.loads(pedir(url, **k).decode('utf-8', 'replace'))


def consulta(base, **p):
    return base + '?' + urllib.parse.urlencode({k: v for k, v in p.items() if v is not None}, doseq=True)


# ---------- texto ----------
def limpiar(x):
    """Texto llano: sin etiquetas, sin entidades y con espacios simples."""
    x = re.sub(r'<!\[CDATA\[(.*?)\]\]>', r'\1', str(x or ''), flags=re.S)
    x = html.unescape(html.unescape(x))
    x = re.sub(r'<(?:br|/p|/div|/li|/jats:p|/jats:title)[^>]*>', ' ', x, flags=re.I)
    x = re.sub(r'<[^<>]{1,300}>|[\u00ad\u200b\u2060\ufeff]', '', x)  # y sin caracteres invisibles
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFC', x)).strip()


def norm(t):
    t = unicodedata.normalize('NFD', str(t or ''))
    return ''.join(c for c in t if not unicodedata.combining(c)).lower().strip()


def titulo_clave(t):
    """Título reducido a letras y cifras, para reconocer dos versiones de la misma pieza."""
    return re.sub(r'[^a-z0-9]+', '', norm(re.sub(r'^\s*\[?DP\d+\]?\s*', '', str(t or ''))))[:90]


def titular(t):
    """Quita añadidos de la editorial, pone la inicial y baja a tipo oración los títulos escritos enteros en mayúsculas."""
    t = re.sub(r'\s*[(\[](?:online first|early view|in press|ahead of print|accepted manuscript)[)\]]\s*$', '', t, flags=re.I)
    t = re.sub(r'\s*\[version \d+;[^\]]*\]\s*$|\s*[*†‡§]+\s*$', '', t)  # «[version 1; peer review: 2 approved]» y la llamada a una nota
    t = re.sub(r'\s*\.$', '', t) if t.count('.') == 1 else t
    t = re.sub(r':\s*[–—-]+\s+', ': ', re.sub(r'[\s:]+$', '', t))  # dos puntos sin nada detrás, o seguidos de un guion
    t = t[:1].upper() + t[1:] if re.match(r'[a-záéíóúñ][a-záéíóúñ]', t) else t
    letras = [c for c in t if c.isalpha()]
    if len(letras) > 12 and sum(c.isupper() for c in letras) / len(letras) > .7:
        t = t.lower()
        t = re.sub(r'(^|[.?!¿¡]\s*)([a-záéíóúñçàèìòùâêîôûäëïöü])', lambda m: m.group(1) + m.group(2).upper(), t)
        t = re.sub(r'\b(ia|ai|ki|ue|eu|chatgpt|llm|llms|unesco|ocde|oecd)\b', lambda m: {'chatgpt': 'ChatGPT', 'llms': 'LLMs'}.get(m.group(1), m.group(1).upper()), t)
        t = re.sub(r'\b(españa|europa|américa latina|latinoamérica|iberoamérica|américa|méxico|argentina|colombia|chile|perú|brasil|portugal|italia|francia|alemania|andalucía|cataluña|galicia|euskadi|madrid|barcelona|unión europea)\b', lambda m: m.group(1).title(), t)
    return t


def espacios(t, lengua=''):
    """Los espacios junto a los signos: quita el que sobra antes («AI : A Call») y pone el que falta («Uses,risks», «adolescencia:Usos»,
    «Markets(Carbon Credit)»). En francés los dos puntos llevan espacio delante, así que no se toca. Dos palabras pegadas sin signo entre
    ellas, o «CHI:PLAY» y «Existential(ist)», se dejan: las primeras se corrigen a mano y las otras se escriben así."""
    if lengua == 'fr':
        return t
    t = re.sub(r'(?<=\S)\s+([:;,])(?=\s|$)(?!(?<=\d\s.)\s*\d)', r'\1', t)  # «1 : 2» es una proporción
    t = re.sub(r'(?<=[^\W\d_])([,;])(?=[^\W\d_]{2})|(?<=[a-zà-öø-ÿ]{4})([:?!])(?=[^\W\d_]{3})', r'\g<0> ', t)
    return re.sub(r'(?<=[a-zà-öø-ÿ]{3})\((?=[^\W\d_]{2,}\s[^()]*\))', ' (', t)


# ---------- claves ----------
def doi_limpio(x):
    m = re.search(r'10\.\d{4,9}/[^\s"<>]+', urllib.parse.unquote(str(x or '')))
    return m.group(0).rstrip('.,;)').lower() if m else ''


def url_clave(u):
    """La misma regla que usa la hoja de trabajo: sin protocolo, sin www, sin parámetros y sin barra final."""
    return re.sub(r'[?#].*$', '', re.sub(r'^(https?://)?(www\.)?', '', str(u or '').strip(), flags=re.I)).rstrip('/').lower()


def clave_de(p):
    return doi_limpio(p.get('doi')) or url_clave(p.get('url'))


def sin_version(clave):
    """La clave de una obra sin el número de versión. Figshare, ICPSR, OSF, Preprints.org, Research Square y Authorea dan un DOI nuevo a
    cada versión del mismo depósito («….v1», «…_v2», «…/v3»)."""
    return re.sub(r'^(10\.(?:6084|3886|31234|31235|31219|31222|35542|20944|21203|22541)/\S+?)[./_]v\d+$', r'\1', clave or '')


def isbn13(x):
    """El ISBN en trece cifras y con el dígito de control correcto. Devuelve una cadena vacía si no lo es."""
    m = re.search(r'97[89][-\s]?(?:\d[-\s]?){9}\d|(?<!\d)(?:\d[-\s]?){9}[\dXx](?![\d-])', str(x or ''))
    s = re.sub(r'[^\dX]', '', m.group(0).upper()) if m else ''
    if len(s) == 10:
        s = '978' + s[:9]
        s += str(-sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(s)) % 10)
    return s if len(s) == 13 and s.isdigit() and not sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(s)) % 10 else ''


def huella(clave):
    return hashlib.sha1(clave.encode('utf-8')).hexdigest()[:10]


# ---------- fechas ----------
def hoy():
    return dt.datetime.now(MADRID).date()


def ahora_iso():
    return dt.datetime.now(MADRID).isoformat(timespec='seconds')


def dias(desde, hasta):
    d = desde
    while d <= hasta:
        yield d
        d += dt.timedelta(1)


def fecha_partes(x):
    """Fecha de Crossref: {'date-parts': [[2026, 12, 18]]}."""
    try:
        p = [int(v) for v in x['date-parts'][0] if v]
        return '-'.join([str(p[0])] + [f'{v:02d}' for v in p[1:3]]) if p else ''
    except (KeyError, IndexError, TypeError, ValueError):
        return ''


MES_TXT = {'jan': 1, 'ene': 1, 'fev': 2, 'feb': 2, 'mar': 3, 'apr': 4, 'abr': 4, 'may': 5, 'mai': 5, 'jun': 6, 'jul': 7, 'aug': 8, 'ago': 8, 'sep': 9, 'set': 9, 'oct': 10, 'out': 10, 'nov': 11, 'dec': 12, 'dic': 12, 'dez': 12}


def fecha_libre(x):
    """Fecha ISO a partir de los formatos habituales de los canales de novedades."""
    x = limpiar(x)
    m = re.match(r'(\d{4}-\d{2}-\d{2})', x)
    if m:
        return m.group(1)
    m = re.match(r'(?:\w+\.?,?\s+)?(\d{1,2}) (\w{3})\w*\.? (\d{4})', x)
    if m and norm(m.group(2)) in MES_TXT:
        return f'{m.group(3)}-{MES_TXT[norm(m.group(2))]:02d}-{int(m.group(1)):02d}'
    try:
        return email.utils.parsedate_to_datetime(x).date().isoformat()
    except (TypeError, ValueError, IndexError):
        pass
    m = re.match(r'(\d{1,2})[/.](\d{1,2})[/.](\d{4})', x)
    return f'{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}' if m else ''


# ---------- ficheros ----------
def leer(ruta, defecto=None):
    ruta = Path(ruta)
    return json.loads(ruta.read_text(encoding='utf-8')) if ruta.exists() else defecto


def guardar(ruta, datos, compacto=False):
    """Escribe JSON. Con «compacto», una pieza por línea: el fichero ocupa menos y los cambios se leen bien."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if compacto and isinstance(datos, dict) and isinstance(datos.get('piezas'), list):
        resto = {k: v for k, v in datos.items() if k != 'piezas'}
        t = json.dumps(resto, ensure_ascii=False, indent=1)[:-2].rstrip()
        lin = ',\n'.join('  ' + json.dumps(p, ensure_ascii=False, separators=(',', ':')) for p in datos['piezas'])
        t += ',\n "piezas": [\n' + lin + ('\n' if lin else '') + ' ]\n}\n'
    else:
        t = json.dumps(datos, ensure_ascii=False, indent=1) + '\n'
    provisional = ruta.with_suffix('.tmp')
    provisional.write_text(t, encoding='utf-8')
    provisional.replace(ruta)


def ruta_dia(dia):
    return ARCHIVO / str(dia)[:4] / f'{dia}.json'


def retiradas():
    """Lo que entró sin cumplir el criterio o estaba repetido, por id. Sigue en el archivo, para que no vuelva a entrar, pero ya no
    sale en las listas ni en los recuentos: Método lo enseña aparte, con su motivo."""
    return {x['id']: x for x in leer(RAIZ / 'datos' / 'base' / 'retiradas.json', [])}


# ---------- nombres de persona ----------
GRADO = r'(?:MD|M\.D|PhD|Ph\.D|MBBS|MBChB|MSc|MPH|MBA|BSc|DPhil|EdD|DrPH|FRCP|RN|LLM|JD|Prof|Dr|Mr|Mrs|Ms)'
SOLO_GRADO = re.compile(rf'^{GRADO}\.?,?$')
ANTE = re.compile(r'^(?:(?:Assoc|Asst)\.?\s*)?(?:Prof|Dr|Mr|Mrs|Ms)\.\s*|^(?:Prof|Dr)\s+(?=[A-ZÁÉÍÓÚÑ])')
TRAS = re.compile(rf'(?:,\s*{GRADO}\.?)+,?\s*$')


def persona(a):
    """[apellidos, nombre] sin títulos académicos. Devuelve None si no es una persona (por ejemplo, una facultad)."""
    ape, nom = (re.sub(r'\s*[*†‡§¹²³⁴⁵⁶⁷⁸⁹]+', '', str(x or '')).strip() for x in [*a, ''][:2])  # sin las llamadas a la filiación
    if SOLO_GRADO.match(ape) and nom:  # «Mahmud Omar, MD» partido por el último espacio
        ape, nom = nom.rstrip(', '), ''
    ape, nom = TRAS.sub('', ANTE.sub('', ape)).strip(' ,'), TRAS.sub('', ANTE.sub('', nom)).strip(' ,')
    if re.match(r'(?:Faculty|Department|School|Institute|University|Facultad|Universidad)\b', ape) or re.search(r'\bPublish(?:ing|ers?)\b', f'{nom} {ape}'):
        return None
    era = len(a) > 1 and ape != str(a[0] or '').strip()
    if not nom and ' ' in ape and (era or len(a) > 1):
        ape, nom = ape.split()[-1], ' '.join(ape.split()[:-1])
    return [ape, nom] if nom else [ape] if ape else None
