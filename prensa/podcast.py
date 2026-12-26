#!/usr/bin/env python3
"""El podcast de cada día: pone voz al guion de datos/podcast/, monta el episodio y prepara el canal para las aplicaciones.

  python3 prensa/podcast.py --faltan                    # cuántos episodios faltan o han cambiado
  python3 prensa/podcast.py --hacer 2026-12-23 es       # uno, en la carpeta _podcast/, para oírlo
  python3 prensa/podcast.py --guardar --segundos 5400   # los que faltan, y los guarda en GitHub
  python3 prensa/podcast.py --web                       # los pone en la web ya construida: audio, transcripción y canales

Las voces son de Supertonic 3, un modelo abierto que funciona sin conexión y sin tarjeta gráfica. Cada episodio se vuelve a
escuchar con otro modelo, Whisper, que lo transcribe: donde lo oído no coincide con el guion, y sobre todo en las cifras, se
repite la toma. Aquí no se escribe nada: el texto viene comprobado de ingesta/guion.py.

Solo --hacer y --guardar necesitan lo que dice prensa/requisitos-podcast.txt, y ffmpeg. El audio no se guarda con el código: vive
en una entrega («release») del repositorio por mes, y los tiempos de cada episodio, en la rama «podcast». La web tiene los audios
más recientes, los que caben en TOPE_MB; los demás se descargan de su entrega.
"""
import argparse
import collections
import concurrent.futures
import datetime as dt
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import traceback
import unicodedata
import urllib.request
import uuid
from email.utils import format_datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path[:0] = [str(AQUI), str(RAIZ), str(RAIZ / 'ingesta')]
import boletin as B  # noqa: E402
import construir as C  # noqa: E402
import guion as G  # noqa: E402
from decir import decir  # noqa: E402

SITIO, REPO, RAMA = RAIZ / '_site', 'jsprados/ase', 'podcast'
CUBIERTA = {'es': RAIZ / 'sitio' / 'podcast.jpg', 'en': RAIZ / 'sitio' / 'podcast_en.jpg'}
LEEME = '# Podcast de ASE\n\nLos tiempos, los capítulos y la transcripción de cada episodio. Los hace `prensa/podcast.py`, en la rama `main`, a partir del guion de cada día, y no se editan a mano. Los audios están en las entregas `podcast-AAAA-MM` del repositorio y se escuchan en https://www.ase.es/.\n'
VERSION = 1  # al subirla se rehacen todos los episodios, a unos cinco minutos cada uno
LENGUAS = ('es', 'en')
VOCES, PASOS, VELOCIDAD = ('F1', 'M1'), 10, {'es': 1.13, 'en': 1.08}  # las dos distinguen «casa» de «caza»: español de España
TOPE_MB = 350  # GitHub Pages admite un gigabyte en total, y ahí están también los PDF
KBPS, SR = 64, 44100
OIDO = '0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf'  # la versión de Whisper que se ha probado; la de las voces la fija su propio paquete
e = C.e

DICHO = {
    'es': {'programa': 'ASE. Algoritmos, Sociedad y Evidencia', 'lema': 'El boletín diario, en audio', 'idioma': 'es-ES', 'id3': 'spa',
           'que': 'Cada día, lo nuevo sobre inteligencia artificial y sociedad en unos siete minutos: qué se ha publicado, con qué datos y con qué límites. Estudios, libros, informes y encuestas en español y en otras lenguas, con sus fuentes enlazadas. Dos voces sintéticas leen un guion que un modelo de lenguaje escribe solo con lo que dice el boletín de ese día, sin revisar por la dirección. Dirige Juan Sebastián Fernández-Prados, Universidad de Almería.',
           'aviso': 'Voces sintéticas y guion escrito con IA a partir del boletín, sin revisar por la dirección.', 'aviso_rev': 'Voces sintéticas y guion escrito con IA a partir del boletín, que la dirección ha revisado.', 'duda': 'Alguna cifra puede no oírse bien: vale la del texto.',
           'fuentes': 'Fuentes, por orden', 'ver': 'La edición completa, con la transcripción y el PDF', 'escuchar': 'Escuchar este boletín', 'mp3': 'Descargar en MP3', 'canal': 'Seguir el podcast', 'trans': 'Transcripción', 'voz': 'Voz'},
    'en': {'programa': 'ASE. Algorithms, Society and Evidence', 'lema': 'The daily bulletin, in audio', 'idioma': 'en-GB', 'id3': 'eng',
           'que': "Every day, what is new on artificial intelligence and society in about seven minutes: what has been published, with what data and with what limits. Studies, books, reports and surveys in Spanish and other languages, with links to their sources. Two synthetic voices read a script that a language model writes using only what that day's bulletin says, not reviewed by the director. Directed by Juan Sebastián Fernández-Prados, University of Almería.",
           'aviso': 'Synthetic voices and a script written with AI from the bulletin, not reviewed by the director.', 'aviso_rev': 'Synthetic voices and a script written with AI from the bulletin, which the director has reviewed.', 'duda': 'A figure may be hard to hear: the one in the text is right.',
           'fuentes': 'Sources, in order', 'ver': 'The full edition, with the transcript and the PDF', 'escuchar': 'Listen to this bulletin', 'mp3': 'Download as MP3', 'canal': 'Follow the podcast', 'trans': 'Transcript', 'voz': 'Voice'}}


def nombre(dia, lengua='es', ext='mp3'):
    return f'ASE_{dia}{"" if lengua == "es" else "_" + lengua}.{ext}'


def huella(ep):
    """Cambia cuando cambia lo que es propio de ese día. Si se cambian las voces o la entrada, solo se nota en los nuevos."""
    return f"{VERSION}-{ep[0]['h']}"


def elegido(dia, lengua, ind):
    """El episodio que toca y si su audio ya está hecho. Manda el guion escrito; si falta o no pasa la comprobación, el automático."""
    h = (ind.get(nombre(dia, lengua)) or {}).get('h')
    ep = G.episodio(dia, lengua)
    if ep and huella(ep) == h:
        return ep, True
    if not ep or G.comprobar(dia):
        ep = G.episodio(dia, lengua, auto=True)
    return ep, bool(ep) and huella(ep) == h


def dias_con_episodio():
    return sorted((d for d in G.cargar()[2] if d >= G.PRIMERO), reverse=True)


def pendientes(ind):
    """Los que faltan o han cambiado, del más reciente al más antiguo."""
    l = [(d, l, *elegido(d, l, ind)) for d in dias_con_episodio() for l in LENGUAS]
    return [(d, l, ep) for d, l, ep, hecho in l if ep and not hecho]


# ---------- voz ----------
_tts = _oido = None


def toma(texto, voz, lengua, k=0):
    """Una frase o varias, dichas por una voz. La misma toma sale siempre igual; con otra `k`, distinta, y desde la quinta, más lenta."""
    global _tts
    import numpy as np
    if _tts is None:
        from supertonic import TTS
        _tts = TTS(auto_download=True)
    np.random.seed(int(hashlib.sha1(f'{texto}|{voz}|{k}'.encode()).hexdigest()[:8], 16))
    x, _ = _tts.synthesize(decir(texto, lengua), voice_style=_tts.get_voice_style(voice_name=voz), lang=lengua, total_steps=PASOS, speed=VELOCIDAD[lengua] * (.9 if k > 3 else 1), silence_duration=.28)
    x = np.asarray(x, np.float32).squeeze()
    n = SR // 100
    r = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1))
    si = np.flatnonzero(r > .015 * r.max() + .0008)
    x = x[max(si[0] - 3, 0) * n:(si[-1] + 7) * n].copy()  # sin el silencio de los bordes
    b = min(SR // 125, len(x) // 4)
    x[:b] *= np.linspace(0, 1, b)
    x[-b:] *= np.linspace(1, 0, b)
    return x * (.085 / np.sqrt((r[si] ** 2).mean()))  # las dos voces, al mismo volumen


# ---------- oído: lo que se ha dicho, frente a lo que había que decir ----------
def _a16(x):
    import numpy as np
    n = int(len(x) * 16000 / SR)
    return (np.fft.irfft(np.fft.rfft(x)[:n // 2 + 1], n) * n / len(x)).astype(np.float32)


def transcribir(x, lengua):
    global _oido
    if _oido is None:
        from faster_whisper import WhisperModel
        _oido = WhisperModel('large-v3-turbo', device='cpu', compute_type='int8', revision=OIDO)
    s, _ = _oido.transcribe(x, language=lengua, beam_size=2, condition_on_previous_text=False)
    return ' '.join(p.text for p in s)


def fichas(t, lengua, oido=False):
    """Las palabras de un texto tal como suenan, sin tildes ni signos, para poder compararlas."""
    if oido and lengua == 'es':  # Whisper escribe a veces las cifras a la inglesa
        t = re.sub(r'(?<![\d,.])\d{1,3}(?:,\d{3})+(?![\d,])', lambda m: m[0].replace(',', '.'), t)
        t = re.sub(r'(?<![\d.])(\d+)\.(\d{1,2})(?![\d.])', r'\1,\2', t)
    t = unicodedata.normalize('NFD', decir(t, lengua).lower().replace('ñ', '\0'))
    return re.findall(r'\w+', ''.join(c for c in t if unicodedata.category(c) != 'Mn').replace('\0', 'ñ'))


CIFRAS = set(' '.join(re.sub(r'[-]', ' ', decir(str(n), l)) for l in LENGUAS for n in [*range(3, 100), *range(100, 1000, 100), 1000, 10**6, 2 * 10**6]).split()) - {'y', 'and', 'a', 'un', 'one'} | {'coma', 'point'}
CIFRAS = {''.join(c for c in unicodedata.normalize('NFD', w) if unicodedata.category(c) != 'Mn') for w in CIFRAS}


def cotejar(textos, oido, lengua):
    """Para cada turno, cuántas palabras y cuántas cifras no se han oído como están escritas."""
    ref = [(w, i) for i, t in enumerate(textos) for w in fichas(t, lengua)]
    hyp = fichas(oido, lengua, True)
    mal, cif = collections.Counter(), collections.Counter()
    for op, a, b, c, d in difflib.SequenceMatcher(None, [w for w, _ in ref], hyp, autojunk=False).get_opcodes():
        if op == 'equal':
            continue
        r, h = [w for w, _ in ref[a:b]], hyp[c:d]
        turno = ref[min(a, len(ref) - 1)][1]
        n = [w for w in r if w in CIFRAS], [w for w in h if w in CIFRAS]
        if sorted(n[0]) != sorted(n[1]):
            cif[turno] += 1
        if difflib.SequenceMatcher(None, ''.join(r), ''.join(h)).ratio() < .78:  # «Zhan» y «San» no es un fallo de la voz
            mal[turno] += max(len(r), len(h))
    return [(mal[i], cif[i]) for i in range(len(textos))]


def decir_bien(turnos, lengua):
    """Graba todos los turnos, los escucha de una vez y repite los que no se entienden. Devuelve las tomas, la parte bien oída y las
    frases con alguna cifra que siga en duda. Sin oído no hay episodio: se deja para la próxima."""
    import numpy as np
    x = [toma(t, v, lengua) for v, t in turnos]
    textos = [t for _, t in turnos]
    hueco = np.zeros(16000 // 3, np.float32)
    nota = cotejar(textos, transcribir(np.concatenate([p for y in x for p in (_a16(y), hueco)]), lengua), lengua)
    largo = [len(fichas(t, lengua)) for t in textos]
    malo = lambda i, n: n[1] > 0 or n[0] > max(2, .12 * largo[i])
    for i in [i for i, n in enumerate(nota) if malo(i, n)]:
        mejor = None
        for k in range(6):
            y = toma(textos[i], turnos[i][0], lengua, k)
            n = cotejar([textos[i]], transcribir(np.concatenate([_a16(y), hueco]), lengua), lengua)[0]
            if mejor is None or (n[1], n[0]) < mejor[0]:
                mejor = (n[1], n[0]), y
            if not malo(i, n):
                break
        x[i], nota[i] = mejor[1], mejor[0][::-1]
    dudas = [textos[i] for i, n in enumerate(nota) if n[1]]
    return x, round(1 - sum(n[0] for n in nota) / sum(largo), 3), dudas


# ---------- montaje ----------
def repartir(ep, num):
    """Quién dice cada turno. Las voces se cambian los papeles en cada pieza, para que ninguna sea siempre la que sabe."""
    k, out = 1, []
    for b in ep:
        inv = num % 2 if b['tipo'] in ('gancho', 'saludo', 'cierre') else (num + k) % 2
        k += b['tipo'] not in ('gancho', 'saludo', 'cierre')
        out += [(VOCES[(v == 'B') ^ inv], t) for v, t in b['turnos']]
    return out


def montar(ep, turnos, tomas):
    """Coloca las tomas y la música en el tiempo. Devuelve la señal, las marcas de cada turno y los capítulos."""
    import numpy as np
    import sintonia as S
    partes, marcas, caps, it, t, piezas, breves, tipo = [], [], [], zip(turnos, tomas), .3, 0, 0, ''
    for b in ep:
        antes = t
        if b['tipo'] == 'saludo':
            arco, fondo = S.entrada()
            partes += [(t + .1, arco * .8), (t + 1.9, fondo * .42)]
            t += 2.75
        elif b['tipo'] == tipo == 'breve':
            partes.append((t + .3, S.toque(breves)))
            t += .72
        elif b['tipo'] != 'gancho':
            partes.append((t + .32, S.paso(piezas)))
            t += 1.15
            piezas += 1
        breves, tipo = breves + (b['tipo'] == 'breve'), b['tipo']
        if b.get('titulo'):
            caps.append([round(antes if caps else 0, 1), b['titulo'], b.get('id')])
        for k in range(len(b['turnos'])):
            (voz, texto), x = next(it)
            if k:
                t += .16 if b['turnos'][k - 1][1].endswith('?') else .27
            partes.append((t, x))
            marcas.append([round(t, 2), round(t + len(x) / SR, 2), VOCES.index(voz) + 1, texto])
            t += len(x) / SR
    partes.append((t + .35, S.salida()))
    x = np.zeros(int((t + 5.2) * SR), np.float32)
    for t0, p in partes:
        i = int(t0 * SR)
        n = min(len(p), len(x) - i)
        x[i:i + n] += p[:n].astype(np.float32)
    return x, marcas, caps


def ffmpeg(*a, entrada=None):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostdin' if entrada is None else '-y', '-y', *map(str, a)], input=entrada, capture_output=True)
    if r.returncode:
        raise RuntimeError('ffmpeg: ' + r.stderr.decode(errors='replace')[-600:])
    return r.stderr.decode(errors='replace')


def medida(t):
    """Lo que mide loudnorm. Según la versión de ffmpeg, detrás vienen más líneas o no."""
    m = re.findall(r'\{[^{}]*"input_i"[^{}]*\}', t)
    if not m:
        raise RuntimeError('ffmpeg no ha dado la medida del volumen: ' + t[-600:])
    return json.loads(m[-1])


def masterizar(x, destino, datos, caps, cubierta):
    """Volumen de podcast (-16 LUFS), MP3 en mono, portada, capítulos y la marca de que es audio sintético."""
    import numpy as np
    crudo = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()
    ent = ('-f', 's16le', '-ar', SR, '-ac', 1, '-i', '-')
    norma = 'loudnorm=I=-16:TP=-1.5:LRA=11:dual_mono=true'
    m = medida(ffmpeg(*ent, '-af', norma + ':print_format=json', '-f', 'null', '-', entrada=crudo))
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'm.txt'
        limpia = lambda s: re.sub(r'([=;#\\\n])', r'\\\1', str(s))
        fin = len(x) / SR
        f.write_text(';FFMETADATA1\n' + ''.join(f'{k}={limpia(v)}\n' for k, v in datos.items()) + ''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(c[0] * 1000)}\nEND={int((caps[i + 1][0] if i + 1 < len(caps) else fin) * 1000)}\ntitle={limpia(c[1])}\n' for i, c in enumerate(caps)), encoding='utf-8')
        img = []
        if cubierta.exists():
            ffmpeg('-i', cubierta, '-vf', 'scale=700:700', '-q:v', 4, Path(tmp) / 'c.jpg')
            img = ['-i', Path(tmp) / 'c.jpg']
        destino.parent.mkdir(parents=True, exist_ok=True)
        ffmpeg(*ent, '-i', f, *img, '-map', '0:a', *(['-map', '2:v', '-c:v', 'copy', '-disposition:v', 'attached_pic'] if img else []), '-map_metadata', 1, '-map_chapters', 1,
               '-af', f'{norma}:measured_I={m["input_i"]}:measured_TP={m["input_tp"]}:measured_LRA={m["input_lra"]}:measured_thresh={m["input_thresh"]}:offset={m["target_offset"]}:linear=true',
               '-ar', SR, '-ac', 1, '-c:a', 'libmp3lame', '-b:a', f'{KBPS}k', '-id3v2_version', 3, '-f', 'mp3', destino, entrada=crudo)


def hacer(dia, lengua, ep, carpeta):
    """Un episodio entero: el MP3 y un fichero con sus tiempos. Devuelve lo que se anota en el índice."""
    t0, num, D = time.monotonic(), G.numero(dia), DICHO[lengua]
    turnos = repartir(ep, num)
    tomas, oido, dudas = decir_bien(turnos, lengua)
    x, marcas, caps = montar(ep, turnos, tomas)
    titulo = next(b['titulo'] for b in ep if b['tipo'] == 'fondo')
    f = carpeta / nombre(dia, lengua)
    masterizar(x, f, {'title': titulo, 'artist': 'Observatorio ASE', 'album': D['programa'], 'date': dia, 'track': num, 'genre': 'Podcast', 'language': D['id3'], 'comment': f'{D["aviso"]} {C.DIR}{"" if lengua == "es" else lengua + "/"}dia/{dia}/',
                      'DigitalSourceType': 'http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia'}, caps, CUBIERTA[lengua])
    y = {'h': huella(ep), 's': round(len(x) / SR), 'b': f.stat().st_size, 'oido': oido}
    (carpeta / nombre(dia, lengua, 'json')).write_text(json.dumps({**y, 'capitulos': caps, 'turnos': marcas, 'dudas': dudas}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'{f.name}: {y["s"] // 60} min {y["s"] % 60} s, {y["b"] / 1e6:.1f} MB, bien oído {oido:.1%}, hecho en {time.monotonic() - t0:.0f} s' + ''.join(f'\n  cifra dudosa: {d}' for d in dudas), flush=True)
    return y


# ---------- almacén: el audio, en una entrega por mes; los tiempos, en la rama «podcast» ----------
def entrega(dia):
    return f'podcast-{dia[:7]}'


def direccion(dia, lengua):
    return f'https://github.com/{REPO}/releases/download/{entrega(dia)}/{nombre(dia, lengua)}'


def almacen(guardar):
    return B.almacen(guardar, RAMA, LEEME, r'(?:ASE_[\w-]+\.json|indice\.json)')


def leer(f, defecto=None):
    return json.loads(f.read_text(encoding='utf-8')) if f.exists() else defecto


def bajar(url, destino):
    for intento in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'ase-podcast/1.0'}), timeout=90) as r:
                destino.write_bytes(r.read())
            return
        except OSError as x:  # incluye los errores de HTTP
            fallo = x
        time.sleep(2 + 3 * intento)
    raise RuntimeError(f'no se puede bajar {url}: {fallo}')


def gh(*a, fallar=True):
    r = subprocess.run(['gh', *a, '--repo', REPO], capture_output=True, text=True)
    if fallar and r.returncode:
        raise RuntimeError(f'gh {" ".join(a[:3])}: {(r.stderr or r.stdout).strip()[-300:]}')
    return r


def ensayo():
    """Antes de grabar nada, lo que va después de la voz: si ffmpeg no sirve, se sabe en segundos y no al final de cada episodio."""
    import numpy as np
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'ensayo.mp3'
        masterizar(np.sin(np.arange(SR * 4) * .06) * .1, f, {'title': 'Ensayo'}, [(0, 'Uno'), (2, 'Dos')], CUBIERTA['es'])
        if f.stat().st_size < 20000:
            raise RuntimeError('el ensayo de audio ha salido vacío')


def guardar(segundos):
    """Hace los que faltan y guarda cada uno en cuanto está, para que un corte no se lleve los demás."""
    fin, mayor, hechos, fallos, quedan, hay = time.monotonic() + segundos, 420, 0, 0, 0, set()
    with almacen(False) as c:
        cola = pendientes(leer(c / 'indice.json', {}))
    if cola:
        ensayo()
    for n, (d, l, ep) in enumerate(cola):
        if time.monotonic() + mayor * 1.2 > fin:
            quedan = len(cola) - n
            print(f'AVISO se acabó el tiempo: quedan {quedan} para la próxima')
            break
        t0 = time.monotonic()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                y = hacer(d, l, ep, Path(tmp))
                if entrega(d) not in hay and gh('release', 'view', entrega(d), fallar=False).returncode:
                    gh('release', 'create', entrega(d), '--title', f'Podcast, {C.MESES[int(d[5:7]) - 1]} de {d[:4]}', '--latest=false', '--notes', 'Los audios del mes, hechos por `prensa/podcast.py` a partir del guion de cada día. Voces sintéticas. Se escuchan en https://www.ase.es/ y en el canal https://www.ase.es/canales/podcast.xml')
                hay.add(entrega(d))
                gh('release', 'upload', entrega(d), f'{tmp}/{nombre(d, l)}', '--clobber')
                with almacen(True) as c:
                    ind = {**leer(c / 'indice.json', {}), nombre(d, l): y}
                    (c / nombre(d, l, 'json')).write_bytes(Path(tmp, nombre(d, l, 'json')).read_bytes())
                    (c / 'indice.json').write_text(json.dumps(dict(sorted(ind.items())), indent=0) + '\n', encoding='utf-8')
            hechos += 1
        except Exception as x:  # noqa: BLE001
            fallos += 1
            print(f'AVISO {nombre(d, l)}: {type(x).__name__}: {x}', flush=True)
            traceback.print_exc()
            if fallos == 2 and not hechos:  # no es cosa de un episodio
                print('AVISO se para aquí: han fallado los dos primeros', flush=True)
                break
        mayor = max(mayor, time.monotonic() - t0)
    print(f'Podcast: {hechos} episodios hechos' + (f', {fallos} con fallo' if fallos else ''))
    return hechos, fallos, quedan


# ---------- la web ----------
def reloj(s, vtt=False):
    s = round(s, 3)
    h, m, x = int(s // 3600), int(s // 60 % 60), s % 60
    return f'{h:02}:{m:02}:{x:06.3f}' if vtt else (f'{h}:{m:02}' if h else str(m)) + f':{int(x):02}'


def vtt(turnos, lengua):
    """La transcripción con sus tiempos y la voz de cada turno. Los turnos largos van partidos por frases para que se puedan leer."""
    l = ['WEBVTT', '']
    for a, b, v, t in turnos:
        fr = [x for x in re.split(r'(?<=[.?!:;])\s+', t) if x]
        tot, u = sum(map(len, fr)), a
        for x in fr:
            w = u + (b - a) * len(x) / tot
            l += [f'{reloj(u, True)} --> {reloj(w, True)}', f'<v {DICHO[lengua]["voz"]} {v}>{x}', '']
            u = w
    return '\n'.join(l)


def fuentes(dia, lengua):
    """Las obras del boletín con su enlace, en el orden en que se cuentan."""
    _, por_id, ediciones = G.cargar()
    orden = sorted(ediciones[dia]['piezas'], key=lambda r: ('apertura', 'principal', 'breve').index(r['lugar']))
    m = G._motor() if lengua == 'en' else lambda t: t
    if lengua == 'en':
        m.nombres([por_id[r['id']] for r in orden])
    return [(m(r['titular']), por_id[r['id']]['titulo'], m(C.de_quien(por_id[r['id']])), por_id[r['id']]['url']) for r in orden]


def con_su_titular(dia, lengua, caps):
    """Los capítulos con el titular que tiene hoy cada pieza: si se corrige uno, la web lo dice bien sin grabar el episodio otra vez."""
    m = G._motor() if lengua == 'en' else lambda t: t
    hoy = {r['id']: m(r['titular']) for r in G.cargar()[2][dia]['piezas']}
    return [[a, hoy.get(i, t), i] for a, t, i in caps]


def reproductor(dia, lengua, j, src):
    """El bloque de la página del día: audio, descarga y lo que se oye, por capítulos."""
    D, caps, tr = DICHO[lengua], list(j['capitulos']), ''
    for a, _, v, t in j['turnos']:
        while caps and caps[0][0] <= a:
            tr += f'<h3>{e(caps.pop(0)[1])}</h3>'
        tr += f'<p><b>{D["voz"]} {v}.</b> {e(t)}</p>'
    mb = f'{j["b"] / 1e6:.1f}'.replace('.', ',' if lengua == 'es' else '.')
    return (f'<section class="lim" id="podcast"><h2 style="font-size:26px">{D["escuchar"]}</h2><p><audio controls preload="none" src="{src}" style="width:100%;max-width:640px"></audio></p>'
            f'<p><a href="{src}" download>{D["mp3"]}</a> ({reloj(j["s"])}, {mb} MB). <a href="{C.DIR}{"" if lengua == "es" else lengua + "/"}canales/podcast.xml">{D["canal"]}</a>. {aviso(dia, lengua, j)}</p>'
            f'<details><summary>{D["trans"]}</summary><div class="prosa">{tr}</div></details></section>')


def aviso(dia, lengua, j):
    D = DICHO[lengua]
    return D['aviso_rev' if G.cargar()[2][dia].get('revisada') else 'aviso'] + (' ' + D['duda'] if j.get('dudas') else '')


def canal(lengua, lista, conf):
    """El canal RSS con lo que piden Apple Podcasts, Spotify y las demás aplicaciones, más transcripción y capítulos."""
    D, base = DICHO[lengua], C.DIR + ('' if lengua == 'es' else lengua + '/')
    yo, otra = f'{base}canales/podcast.xml', C.DIR + ('en/' if lengua == 'es' else '') + 'canales/podcast.xml'
    img = f'{C.DIR}podcast{"" if lengua == "es" else "_" + lengua}.jpg'
    items = ''
    for d, x in lista:
        fu, n = fuentes(d, lengua), nombre(d, lengua)
        notas = f'<p>{e(x["turnos"][0][3])}</p><p>{e(aviso(d, lengua, x))}</p><p><b>{D["fuentes"]}</b></p><ol>' + ''.join(f'<li>{e(t)}. <a href="{e(u)}">{e(o)}</a>. {e(q)}.</li>' for t, o, q, u in fu) + f'</ol><p><a href="{base}dia/{d}/">{D["ver"]}</a>.</p>'
        cuando = G.cargar()[2][d].get('hecha') or f'{d}T07:00:00+01:00'  # la hora de la edición: una fecha futura lo escondería
        cuando = format_datetime(dt.datetime.fromisoformat(cuando))
        items += f'''<item><title>{e(fu[0][0])}</title><link>{base}dia/{d}/</link><guid isPermaLink="false">ase-podcast:{d}:{lengua}</guid><pubDate>{cuando}</pubDate>
<enclosure url="{C.DIR}podcast/{n}" length="{x["b"]}" type="audio/mpeg"/><itunes:duration>{x["s"]}</itunes:duration><itunes:episode>{G.numero(d)}</itunes:episode><itunes:episodeType>full</itunes:episodeType><itunes:explicit>false</itunes:explicit>
<description><![CDATA[{notas.replace("]]>", "]] >")}]]></description><podcast:transcript url="{C.DIR}podcast/{n[:-4]}.vtt" type="text/vtt" language="{lengua}"/><podcast:chapters url="{C.DIR}podcast/{n[:-4]}.capitulos.json" type="application/json+chapters"/></item>
'''
    dueno = f'<itunes:owner><itunes:name>Observatorio ASE</itunes:name><itunes:email>{e(conf["contacto"])}</itunes:email></itunes:owner>' if conf.get('contacto') else ''
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:podcast="https://podcastindex.org/namespace/1.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>{e(D["programa"])}</title><link>{base}</link><atom:link href="{yo}" rel="self" type="application/rss+xml"/><atom:link href="{otra}" rel="alternate" hreflang="{"en" if lengua == "es" else "es"}" type="application/rss+xml"/>
<description>{e(D["que"])}</description><language>{D["idioma"]}</language><itunes:subtitle>{e(D["lema"])}</itunes:subtitle><itunes:author>Observatorio ASE</itunes:author><itunes:type>episodic</itunes:type><itunes:explicit>false</itunes:explicit>{dueno}
<itunes:image href="{img}"/><image><url>{img}</url><title>{e(D["programa"])}</title><link>{base}</link></image><itunes:category text="Science"><itunes:category text="Social Sciences"/></itunes:category><itunes:category text="Technology"/>
<podcast:guid>{uuid.uuid5(uuid.UUID("ead4c236-bf58-58c6-a2c6-a6b28d128cb6"), yo.replace("https://", ""))}</podcast:guid><podcast:medium>podcast</podcast:medium><lastBuildDate>{format_datetime(dt.datetime.now(C.ZoneInfo("Europe/Madrid")).replace(microsecond=0))}</lastBuildDate>
{items}</channel></rss>
'''


def web():
    """Pone en la web los episodios cuyo audio corresponde al guion de hoy. Si un guion se ha corregido, el audio viejo no sale."""
    datos = {}
    with almacen(False) as c:
        ind = leer(c / 'indice.json', {})
        for d in dias_con_episodio():
            for l in LENGUAS:
                if elegido(d, l, ind)[1] and (c / nombre(d, l, 'json')).exists():
                    datos[d, l] = leer(c / nombre(d, l, 'json'))
    colocar(datos)


def colocar(datos, traer=bajar):
    """Los audios que caben, la transcripción y los capítulos de todos, la lista para la aplicación, los canales y la página de cada
    día. `datos` va del más reciente al más antiguo."""
    destino, peso, lejos = SITIO / 'podcast', 0, {}
    destino.mkdir(exist_ok=True)
    for k, j in datos.items():
        j['capitulos'] = con_su_titular(*k, j['capitulos'])
        peso += j['b']
        lejos[k] = peso > TOPE_MB * 1e6

    def baja(k):
        f = destino / nombre(*k)
        traer(direccion(*k), f)
        if f.stat().st_size != datos[k]['b']:
            raise RuntimeError('ha llegado incompleto')
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        for k, r in [(k, ex.submit(baja, k)) for k in datos if not lejos[k]]:
            try:
                r.result()
            except Exception as x:  # noqa: BLE001
                print(f'AVISO {nombre(*k)}: {x}')
                (destino / nombre(*k)).unlink(missing_ok=True)
                del lejos[k]
    por_dia, conf = collections.defaultdict(dict), C.leer(RAIZ / 'datos' / 'base' / 'podcast.json', {})
    for d, l in lejos:
        j = datos[d, l]
        (destino / nombre(d, l, 'vtt')).write_text(vtt(j['turnos'], l), encoding='utf-8')
        (destino / nombre(d, l, 'capitulos.json')).write_text(json.dumps({'version': '1.2.0', 'chapters': [{'startTime': a, 'title': t, **({'url': f'{C.DIR}{"" if l == "es" else l + "/"}resena/{i}/'} if i else {})} for a, t, i in j['capitulos']]}, ensure_ascii=False), encoding='utf-8')
        por_dia[d][l] = {'s': j['s'], 'kb': round(j['b'] / 1000), **({'u': direccion(d, l)} if lejos[d, l] else {})}
    for raiz, l in ((SITIO, 'es'), (SITIO / 'en', 'en')):
        if not raiz.exists():
            continue
        (raiz / 'datos' / 'episodios.json').write_text(json.dumps(por_dia, separators=(',', ':')), encoding='utf-8')
        for p in raiz.glob('dia/*/index.html'):
            k = p.parent.name, l
            src = k in lejos and (direccion(*k) if lejos[k] else f'{"../../" if l == "es" else "../../../"}podcast/{nombre(*k)}')
            p.write_text(p.read_text(encoding='utf-8').replace('<!--podcast-->', reproductor(*k, datos[k], src) if src else ''), encoding='utf-8')
        if lista := [(k[0], datos[k]) for k in lejos if k[1] == l and not lejos[k]]:
            (raiz / 'canales').mkdir(exist_ok=True)
            (raiz / 'canales' / 'podcast.xml').write_text(canal(l, lista, conf), encoding='utf-8')
            f = raiz / 'index.html'
            f.write_text(re.sub(r'(?=<link rel="alternate" type="application/rss\+xml")', '<link rel="alternate" type="application/rss+xml" title="ASE, podcast" href="canales/podcast.xml">\n', f.read_text(encoding='utf-8'), count=1), encoding='utf-8')
    print(f'Podcast: {len(lejos)} episodios en la web, {sum(datos[k]["b"] for k in lejos if not lejos[k]) / 1e6:.0f} MB')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('dia', nargs='?')
    ap.add_argument('lengua', nargs='?', default='es')
    ap.add_argument('--faltan', action='store_true')
    ap.add_argument('--hacer', action='store_true')
    ap.add_argument('--guardar', action='store_true')
    ap.add_argument('--web', action='store_true')
    ap.add_argument('--segundos', type=int, default=5400, help='tiempo máximo para los que falten')
    a = ap.parse_args()
    if a.faltan:
        with almacen(False) as c:
            print(len(pendientes(leer(c / 'indice.json', {}))))
    elif a.hacer:
        ep = elegido(a.dia, a.lengua, {})[0]
        if not ep:
            sys.exit('Falta la traducción de alguna frase de ese día')
        hacer(a.dia, a.lengua, ep, RAIZ / '_podcast')
    elif a.guardar:
        hechos, fallos, quedan = guardar(a.segundos)
        if salida := os.environ.get('GITHUB_OUTPUT'):
            with open(salida, 'a', encoding='utf-8') as f:
                f.write(f'hechos={hechos}\nquedan={quedan}\n')
        sys.exit(1 if fallos else 0)
    elif a.web:
        web()
    else:
        ap.error('elige --faltan, --hacer, --guardar o --web')
