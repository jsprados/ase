#!/usr/bin/env python3
"""Pruebas del podcast, sin conexión y sin voces: la comprobación de los guiones, las cifras en letra, lo que se oye y la web.

  python3 pruebas/podcast.py

Un guion que no pasa la comprobación no impide publicar: se avisa, y ese día sale el que se hace solo con los textos de la edición.
"""
import contextlib
import copy
import io
import json
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / 'ingesta'), str(RAIZ / 'prensa')]
import guion as G  # noqa: E402
import podcast as P  # noqa: E402
from decir import decir  # noqa: E402

fallos = []


def es(que, visto, esperado=True):
    if visto != esperado:
        fallos.append(f'{que}: se esperaba {esperado!r} y sale {visto!r}')


# 1. Los guiones de los últimos días
hay = sorted(G.CARPETA.glob('*.json'))
for f in hay[-7:]:
    if malo := G.comprobar(f.stem):
        print(f'AVISO {f.stem}: el guion no pasa la comprobación y saldrá el automático. {malo[0]}')

# 2. La comprobación ve lo que tiene que ver. Se estropea un guion bueno de una en una. Si se corrige la edición de muestra y su
# guion deja de pasar, estas pruebas se saltan: no es motivo para no publicar
DIA = '2026-12-23'
bueno = json.loads((G.CARPETA / f'{DIA}.json').read_text(encoding='utf-8'))
sirve = not G.comprobar(DIA, bueno)
if not sirve:
    print(f'AVISO la muestra de {DIA} ha cambiado: hay que elegir otra para probar la comprobación')


def con(que, cambia, espera):
    if not sirve:
        return
    g = copy.deepcopy(bueno)
    cambia(g)
    f = G.comprobar(DIA, g)
    es(f've {que}', any(re.search(espera, x) for x in f), True)


def turno(k, n, a, b):
    def f(g):
        t = g['bloques'][k]['turnos'][n]
        assert a in t[1], a
        t[1] = t[1].replace(a, b)
    return f


con('una cifra cambiada', turno(0, 0, '52%', '58%'), r'la cifra 58 no está')
con('una cifra que en el boletín es de otra cosa', turno(0, 0, '52%', '53%'), r'la cifra 53 está en el boletín, pero hablando de otra cosa')
con('una cifra de otra pieza', turno(1, 0, '527 personas', '5.273 personas'), r'la cifra 5273 no está')
con('una cifra en letra que no consta', turno(3, 0, 'cinco modelos', 'siete modelos'), r'«siete» no está')
con('un nombre que no está en el boletín', turno(1, 0, 'Xiao Zhan', 'Xiao Pérez'), r'el nombre «Pérez»')
con('una certeza de más', turno(0, 5, 'no explica por qué', 'demuestra por qué'), r'afirma más')
con('propaganda', turno(0, 0, 'El mayor cambio', 'El impactante cambio'), r'propaganda')
con('un paréntesis', turno(0, 0, 'El mayor cambio', 'El mayor (y claro) cambio'), r'signos que no se dicen')
con('que falta una pieza a fondo', lambda g: g['bloques'].pop(1), r'faltan piezas')
con('que la apertura no va primero', lambda g: g['bloques'].insert(0, g['bloques'].pop(1)), r'tiene que ser la apertura')
con('que no se dice que es un preprint', turno(1, 4, 'Es un preprint y falta la revisión por pares.', 'Conviene leerlo entero.'), r'es un preprint y no se dice')
con('que falta el límite', lambda g: g['bloques'][0].__setitem__('turnos', g['bloques'][0]['turnos'][:4]), r'falta el límite')
con('que no se dice que el estudio incluye a Claude', turno(3, 5, 'es Claude, de', 'es de'), r'incluye a Claude')
con('dos turnos seguidos de la misma voz', lambda g: g['bloques'][0]['turnos'][1].__setitem__(0, 'A'), r'misma voz')
con('que sobra una nota de método', lambda g: g['bloques'].append(g['bloques'][-1]), r'una sola nota')
g = copy.deepcopy(bueno)
g['bloques'].pop(5)
es('se puede dejar fuera una breve', sirve and G.comprobar(DIA, g) or [], [])
es('16,6 se puede decir 17', G.esta('17', {'16.6'}) and G.esta('54.8', {'54.76'}) and not G.esta('16', {'16.6'}) and not G.esta('2', {'1.5'}))

# 3. Qué episodio sale: el guion escrito manda; si no pasa, el automático; y lo fijo no cambia la huella
ep, hecho = P.elegido(DIA, 'es', {})
es('sin índice, está por hacer', (hecho, ep == G.episodio(DIA, auto=not sirve)), (False, True))
ind = {P.nombre(DIA): {'h': P.huella(ep)}}
es('con su huella, está hecho', P.elegido(DIA, 'es', ind)[1])
antes, G.FIJO['es'] = G.FIJO['es'], {**G.FIJO['es'], 'fin': 'Otra despedida.', 'aviso': 'Otro aviso.'}
es('cambiar la despedida no rehace los viejos', P.elegido(DIA, 'es', ind)[1])
G.FIJO['es'] = antes
real, G.comprobar = G.comprobar, lambda d, g=None: ['algo']
es('si el guion no pasa, sale el automático', P.elegido(DIA, 'es', {})[0] == G.episodio(DIA, auto=True))
es('pero el que ya se hizo con él se respeta', P.elegido(DIA, 'es', ind)[1])
G.comprobar = real
for l in P.LENGUAS:
    e = G.episodio(DIA, l, auto=not sirve)
    es(f'el episodio está entero en {l}', e and [b['tipo'] for b in e][:3] + [e[-1]['tipo']], ['gancho', 'saludo', 'fondo', 'cierre'])
    es(f'dice que las voces son sintéticas en {l}', bool(re.search(r'voces sintéticas|synthetic voices', e[1]['turnos'][1][1])))
carpeta, G.CARPETA = G.CARPETA, Path('/no/existe')
es('sin guion escrito sale el automático', (G.episodio(DIA), P.elegido(DIA, 'es', {})[0]), (None, G.episodio(DIA, auto=True)))
G.CARPETA = carpeta

# 4. Las cifras y las siglas, en letra
for t, bien in {'El 27,1% de 5.273 personas': 'El veintisiete coma uno por ciento de cinco mil doscientas setenta y tres personas', '1.094.208 estudiantes': 'un millón noventa y cuatro mil doscientos ocho estudiantes', '21 informes': 'veintiún informes',
                '1,02 puntos': 'uno coma cero dos puntos', 'del 27 al 74%': 'del veintisiete al setenta y cuatro por ciento', 'en 2026': 'en dos mil veintiséis', 'El CIS y la UGT': 'El Cis y la u ge te', '100.000 millones de litros': 'cien mil millones de litros'}.items():
    es(f'«{t}» en español', decir(t), bien)
for t, bien in {'27.59% of 406,600 people': 'twenty-seven point five nine percent of four hundred and six thousand six hundred people', 'in 2026': 'in twenty twenty-six', '100,000 million litres': 'one hundred billion litres'}.items():
    es(f'«{t}» en inglés', decir(t, 'en'), bien)

# 5. El oído: distingue una cifra mal dicha de una palabra escrita de otra manera
T = ['Solo el 27,1% había pedido permiso.', 'Lo firma Xiao Zhan.']
es('lo bien dicho pasa', P.cotejar(T, 'Solo el 27,1% había pedido permiso. Lo firma Xiao Zhan.', 'es'), [(0, 0), (0, 0)])
es('una cifra distinta se ve', P.cotejar(T, 'Solo el 26,1% había pedido permiso. Lo firma Xiao Zhan.', 'es')[0][1] > 0)
es('un apellido mal escrito no es una cifra mal dicha', P.cotejar(T, 'Solo el 27,1% había pedido permiso. Lo firma Chao San.', 'es')[1][1], 0)

J = 'ruido {x}\n[Parsed_loudnorm_0 @ 0x1] \n{\n\t"input_i" : "-20.1",\n\t"target_offset" : "0.1"\n}\n'
es('la medida del volumen se lee aunque ffmpeg escriba más detrás', [P.medida(J + z)['input_i'] for z in ('', '[out#0/null @ 0x2] video:0kB audio:10kB\nsize=N/A time=00:00:04.00\n')], ['-20.1'] * 2)

# 6. La web: canal, página del día, lista para la aplicación, transcripción y lo que no cabe o llega mal
with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
    P.SITIO, P.TOPE_MB = Path(tmp), .0025  # caben dos audios de mil octetos
    cab = '<head>\n<link rel="alternate" type="application/rss+xml" title="ASE, edición diaria" href="canales/diario.xml">\n</head>'
    for r in ('', 'en/'):
        for f, x in {'index.html': cab, 'datos/x': '', **{f'dia/{d}/index.html': '<p>PDF</p><!--podcast--><p>fin</p>' for d in ('2026-12-23', '2026-12-22', '2026-12-21')}}.items():
            (P.SITIO / r / f).parent.mkdir(parents=True, exist_ok=True)
            (P.SITIO / r / f).write_text(x, encoding='utf-8')
    J = lambda ep: {'s': 430, 'b': 1000, 'capitulos': [[0, 'Entrada & más', None], [9.5, 'Un titular que después se corrigió', '055d6f9fef']], 'turnos': [[.3, 5, 1, ep[0]['turnos'][0][1]], [10, 14.25, 2, 'Una frase. Y <otra>.']]}
    datos = {(d, l): J(G.episodio(d, l) or G.episodio(d, l, auto=True)) for d in ('2026-12-23', '2026-12-22') for l in P.LENGUAS}
    P.colocar(datos, lambda u, f: f.write_bytes(b'x' * (1000 if '_en' not in u else 900)))
    leer = lambda r: (P.SITIO / r).read_text(encoding='utf-8')
    E = json.loads(leer('datos/episodios.json'))
    es('el más reciente está en la web', E['2026-12-23'].get('es'), {'s': 430, 'kb': 1})
    es('el que llega incompleto no sale', 'en' in E['2026-12-23'], False)
    es('el que no cabe se enlaza en su entrega', E['2026-12-22']['es'].get('u'), 'https://github.com/jsprados/ase/releases/download/podcast-2026-12/ASE_2026-12-22.mp3')
    es('la página del día lleva el audio y el texto', all(x in leer('dia/2026-12-23/index.html') for x in ('src="../../podcast/ASE_2026-12-23.mp3"', 'Entrada &amp; más', 'Y &lt;otra&gt;.', '7:10')))
    es('no quedan huecos sin rellenar', [f.name for f in P.SITIO.rglob('*.html') if '<!--podcast' in f.read_text(encoding='utf-8')], [])
    es('un día sin audio no dice nada', leer('dia/2026-12-21/index.html'), '<p>PDF</p><p>fin</p>')
    c = ET.fromstring(leer('canales/podcast.xml').encode())
    it, ns = c.findall('channel/item'), {'i': 'http://www.itunes.com/dtds/podcast-1.0.dtd'}
    es('el canal lleva solo lo que está en la web', [x.find('guid').text for x in it], ['ase-podcast:2026-12-23:es'])
    es('con lo que piden las aplicaciones', (it[0].find('enclosure').attrib, it[0].find('i:duration', ns).text, c.find('channel/i:image', ns).get('href')), ({'url': 'https://www.ase.es/podcast/ASE_2026-12-23.mp3', 'length': '1000', 'type': 'audio/mpeg'}, '430', 'https://www.ase.es/podcast.jpg'))
    es('las notas llevan las fuentes con su enlace y el aviso', it[0].find('description').text.count('<li>') == 10 and 'Voces sintéticas' in it[0].find('description').text)
    es('la portada anuncia el canal', leer('index.html').count('canales/podcast.xml'), 1)
    es('sin episodios no hay canal inglés', (P.SITIO / 'en/canales/podcast.xml').exists(), False)
    v = leer('podcast/ASE_2026-12-23.vtt')
    es('la transcripción lleva tiempos y voces', v.startswith('WEBVTT') and '00:00:10.000 --> ' in v and '<v Voz 2>Una frase.' in v)
    es('los capítulos enlazan con su reseña y llevan el titular de hoy', json.loads(leer('podcast/ASE_2026-12-23.capitulos.json'))['chapters'][1], {'startTime': 9.5, 'title': next(r['titular'] for r in G.cargar()[2]['2026-12-23']['piezas'] if r['id'] == '055d6f9fef'), 'url': 'https://www.ase.es/resena/055d6f9fef/'})

if fallos:
    sys.exit('Fallan:\n- ' + '\n- '.join(fallos))
print(f'Podcast correcto: {len(hay)} guiones, y la comprobación, las cifras, el oído y la web')
