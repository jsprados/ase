#!/usr/bin/env python3
"""Prueba qué imágenes se hacen, qué dicen y en qué página se ponen. No dibuja ninguna: no necesita Chrome ni Pillow.

  python3 construir.py && python3 pruebas/tarjetas.py
"""
import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'prensa'))
import boletin as B  # noqa: E402
import tarjetas as T  # noqa: E402

fallos, REAL = [], T.SITIO


def mira(que, bien):
    if not bien:
        fallos.append(que)


leer = lambda r: json.loads((T.SITIO / r).read_text(encoding='utf-8'))
R, hoy = leer('datos/diario/resenas.json'), leer('datos/diario/indice.json')['hoy']
I, usa = T.que_toca(hoy)
mira('hay reseñas de estos días sin imagen', all(f'r_{p["id"]}' in I and usa.get(f'resena/{p["id"]}/') for p in R[:20]))
mira('hay secciones, series o colecciones sin imagen', all(usa.get(f'{f.parent.relative_to(T.SITIO).as_posix()}/') for c in ('europa', 'reglamento-ia', 'serie', 'coleccion', 'revistas') for f in (T.SITIO / c).rglob('index.html')))
mira('una reseña sin sello no dice que nadie la ha revisado', all(T.ROTULOS['es'][1 if not p['resena'].get('revisada') else 2] in I[f'r_{p["id"]}'][1] for p in R[:20]))
p = json.loads(json.dumps(R[0]))
p['resena'].pop('revisada', None)
sin = T.de_resena(p, 'es')
p['resena']['revisada'] = hoy
mira('con el sello, la tarjeta no cambia', T.ROTULOS['es'][2] in T.de_resena(p, 'es') and T.ROTULOS['es'][1] in sin and T.huella('tarjeta', sin) != T.huella('tarjeta', T.de_resena(p, 'es')))
mira('la fuente no está en la tarjeta', T.e(p['fuente']) in sin and T.e(p['resena']['titular']) in sin)

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    # 1. Pasados los días, solo siguen teniendo imagen las que llevan sello
    T.SITIO = tmp / 'viejo'
    shutil.copytree(REAL / 'datos' / 'diario', T.SITIO / 'datos' / 'diario')
    for c in [s[1] for s in __import__('secciones').SECCIONES] + ['revistas', 'serie', 'coleccion']:
        shutil.copytree(REAL / c, T.SITIO / c)
    V = json.loads(json.dumps(R))
    for i, x in enumerate(V):
        x['resena'].pop('revisada', None)
        if i == 3:
            x['resena']['revisada'] = hoy
    (T.SITIO / 'datos' / 'diario' / 'resenas.json').write_text(json.dumps(V), encoding='utf-8')
    luego = str(T.dt.date.fromisoformat(hoy) + T.dt.timedelta(T.DIAS + 1))
    mira('una reseña vieja y sin sello sigue ocupando sitio, o la sellada lo pierde', {n for n in T.que_toca(luego)[0] if n[0] in 'rg'} <= {f'r_{V[3]["id"]}', f'g_{V[3]["id"]}'} and f'r_{V[3]["id"]}' in T.que_toca(luego)[0])

    # 2. La imagen se pone en su página, solo si está hecha, y no toca lo demás
    T.SITIO, c = tmp / 'sitio', tmp / 'hechas'
    c.mkdir()
    a, b = next(x for x in R if x['resena'].get('cifra')), next(x for x in R if not x['resena'].get('cifra'))
    U = {f'resena/{x["id"]}/': usa[f'resena/{x["id"]}/'] for x in (a, b)} | {'europa/': usa['europa/'], 'metodo/': usa['metodo/']}
    for r in U:
        shutil.copytree(REAL / r, T.SITIO / r)
    antes = (T.SITIO / 'metodo' / 'index.html').read_text(encoding='utf-8')
    limpia = {r: re.sub(r'<meta property="og:image[^>]*>', '', (T.SITIO / r / 'index.html').read_text(encoding='utf-8')) for r in U}
    for r in U:  # como sale de construir.py, con la imagen general
        (T.SITIO / r / 'index.html').write_text(limpia[r].replace('<meta property="og:type"', '<meta property="og:image" content="https://www.ase.es/ase.png"><meta property="og:type"', 1), encoding='utf-8')
    hechas = {n for r in U if r != 'metodo/' for n in U[r] if n}
    for n in hechas:
        (c / f'{n}.png').write_bytes(b'x')
    mira('no se ponen las que están hechas', T.colocar(c, hechas, U) == 3)
    h = {r: (T.SITIO / r / 'index.html').read_text(encoding='utf-8') for r in U}
    ld = {r: json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', h[r], re.S)[1]) for r in U}
    foto = lambda r: re.findall(r'<meta property="og:image" content="([^"]*)">', h[r])
    mira('la tarjeta no es la de su reseña', foto(f'resena/{a["id"]}/') == [f'https://www.ase.es/tarjetas/r_{a["id"]}.png'] and 'og:image:width" content="1200"' in h[f'resena/{a["id"]}/'])
    mira('el gráfico no va el primero para los buscadores', ld[f'resena/{a["id"]}/']['image'] == [f'https://www.ase.es/tarjetas/g_{a["id"]}.png', f'https://www.ase.es/tarjetas/r_{a["id"]}.png'] and ld[f'resena/{b["id"]}/']['image'] == [f'https://www.ase.es/tarjetas/r_{b["id"]}.png'])
    mira('la página de una sección no lleva la suya', foto('europa/') == ['https://www.ase.es/tarjetas/p_europa.png'])
    mira('una página sin imagen hecha pierde la general', foto('metodo/') == ['https://www.ase.es/ase.png'] and 'image' not in ld['metodo/'])
    mira('no se copian a la web justo las que se usan', {f.stem for f in (T.SITIO / 'tarjetas').iterdir()} == hechas)
    T.SITIO = REAL

    # 3. La rama donde se guardan no acumula historia
    raiz, g = B.RAIZ, lambda *x, en: subprocess.run(['git', '-C', str(en), '-c', 'user.name=x', '-c', 'user.email=x@example.org', *x], capture_output=True, text=True, check=True).stdout.strip()
    (tmp / 'copia').mkdir()
    subprocess.run(['git', 'init', '-q', '--bare', str(tmp / 'origen')], check=True)
    subprocess.run(['git', 'init', '-q', str(tmp / 'copia')], check=True)
    (tmp / 'copia' / 'a.txt').write_text('código')
    g('add', '-A', en=tmp / 'copia')
    g('commit', '-qm', 'código', en=tmp / 'copia')
    g('remote', 'add', 'origin', str(tmp / 'origen'), en=tmp / 'copia')
    B.RAIZ = tmp / 'copia'
    if B.git('remote', 'get-url', 'origin').stdout.strip() != str(tmp / 'origen'):  # sin esto, la prueba podría escribir en el repositorio de verdad
        sys.exit('La prueba no está apuntando a su repositorio de usar y tirar: no se sigue')
    try:
        for n in ('uno', 'dos'):
            with contextlib.redirect_stdout(io.StringIO()), B.almacen(True, 'tarjetas', 'x\n', r'(?:[\w-]+\.png|indice\.json)', historia=False) as c:
                for f in c.glob('*.png'):
                    f.unlink()
                (c / f'{n}.png').write_text(n)
                (c / 'nota.txt').write_text('esto no se guarda')
        mira('la rama guarda historia, o cosas que no son suyas', g('rev-list', '--count', 'tarjetas', en=tmp / 'origen') == '1' and g('ls-tree', '--name-only', 'tarjetas', en=tmp / 'origen').split() == ['README.md', 'dos.png'])
    finally:
        B.RAIZ = raiz

if fallos:
    sys.exit('Fallan:\n- ' + '\n- '.join(fallos))
print(f'Imágenes: {len(I)} hacen falta hoy, cada una en su página y con su aviso; la rama no engorda.')
