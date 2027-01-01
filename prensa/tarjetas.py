#!/usr/bin/env python3
"""La imagen de cada página: la tarjeta que se ve al compartirla y, si la reseña trae gráfico, el gráfico solo, para los buscadores.

  python3 prensa/tarjetas.py --web                  # hace las que faltan o han cambiado y las pone en _site/tarjetas/
  python3 prensa/tarjetas.py --web --guardar        # además las guarda en la rama «tarjetas» (así lo usa GitHub)
  python3 prensa/tarjetas.py --muestra 0a52f4cae9   # solo esa reseña, en la carpeta _tarjetas/, para mirarla

Hay que haber construido antes la web. Todo sale de lo que la web ya dice: el titular, la fuente, el aviso de IA y el gráfico, que dibuja
el mismo programa que en la página. No llama a ningún modelo de lenguaje. Cada página nace con la imagen general; si algo falla, se queda
con ella. Para que el sitio no engorde sin fin, solo tienen imagen propia las reseñas de los últimos DIAS días, las que llevan el sello de
la dirección y las páginas que no caducan. Necesita Chrome y Pillow, que ya usa el PDF.
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent), str(AQUI.parent / 'ingesta')]
import construir as C  # noqa: E402
from boletin import CHROME, RAIZ, SITIO, almacen, hemi  # noqa: E402

VERSION = 1  # al subirla se rehacen todas
DIAS, TANDA = 60, 12
MEDIDAS = {'tarjeta': (1200, 630), 'grafico': (1280, 720)}  # la de compartir y la que piden los buscadores, sin texto alrededor
ROTULOS = {'es': ('Fuente', 'Texto redactado con IA, sin revisar por la dirección.', 'Texto redactado con IA y validado por la dirección.', 'Observatorio de inteligencia artificial y sociedad'),
           'en': ('Source', 'Text written with AI, not reviewed by the director.', 'Text written with AI and approved by the director.', 'Observatory of artificial intelligence and society')}
LEEME = '# La imagen de cada página de ASE\n\nLas hace `prensa/tarjetas.py`, en la rama `main`, con lo que ya dice la web. Se sirven en https://www.ase.es/tarjetas/ y no se editan a mano. Esta rama no guarda historia: tiene solo las que hacen falta hoy.\n'
e = html.escape
MARCA = '<svg viewBox="0 0 32 32"><path d="M4 23a12 12 0 0 1 24 0h-6.5a5.5 5.5 0 0 0-11 0z" fill="currentColor"/></svg>'
FONDO = f'<div class="fondo">{hemi("#232d72")}</div>'
CSS = '''*{box-sizing:border-box}html{color-scheme:light}body{margin:0;background:#fff;color:#161c4f;font:400 20px/1.4 Archivo,sans-serif}
.tarjeta{width:1200px;height:630px;display:grid;overflow:hidden} .tarjeta.con{grid-template-columns:46% 54%}
.a{background:#161c4f;color:#f1f2fb;padding:44px 44px 34px;display:flex;flex-direction:column;gap:20px;min-width:0;height:630px;overflow:hidden}
.a svg{width:62px;color:#e9ad3c} .m{display:flex;align-items:center;gap:14px;font:700 34px/1 "Ibarra Real Nova",serif}
.a h1{font:700 47px/1.09 "Ibarra Real Nova",serif;margin:auto 0;text-wrap:balance} .sin .a h1{font-size:70px;max-width:17em}
.p{font-size:17.5px;line-height:1.38;color:#c9cdf0} .p b{color:#fff;font-weight:600} .sin .p{font-size:22px;max-width:42em} .sin .a{position:relative} .sin .a>:not(.fondo){position:relative} .fondo{position:absolute;right:-90px;bottom:0;width:820px} .fondo svg{display:block;width:100%}
.g{padding:36px 42px;display:flex;align-items:center;justify-content:center;overflow:hidden;min-width:0;height:630px} .g>*{width:100%}
.grafico{width:1280px;height:720px;overflow:hidden} .grafico .g{height:720px;padding:30px 50px} .grafico .g>*{width:640px;flex:none}
.g .if__leer,.g details,.g .if__datos,.g button{display:none!important} .tarjeta .g .if__fuente{display:none!important}'''
AJUSTE = '''document.fonts.ready.then(() => {
  const G = [...document.querySelectorAll('[data-g]')]; // primero se dibujan todos y después se encoge el que no quepa: nunca se recorta ninguno
  G.forEach(c => { const f = infografia(JSON.parse(c.dataset.g), {tema: 'claro', titulo: 'h2'}); if (f) { f.style.zoom = c.dataset.z; c.append(f); } });
  requestAnimationFrame(() => G.forEach(c => { const f = c.firstElementChild; if (!f) return; let z = +c.dataset.z; while (z > .7 && (c.scrollHeight > c.clientHeight + 1 || c.scrollWidth > c.clientWidth + 1)) { z -= .04; f.style.zoom = z; } }));
  document.querySelectorAll('.a h1').forEach(h => { const a = h.parentElement; let k = parseFloat(getComputedStyle(h).fontSize); while (k > 26 && (a.scrollHeight > a.clientHeight + 1 || h.scrollWidth > h.clientWidth + 1)) h.style.fontSize = --k + 'px'; });
});'''


# ---------- qué imágenes tocan ----------
def dibujo(g, z):
    return f'<div class="g" data-z="{z}" data-g="{e(json.dumps(g, ensure_ascii=False))}"></div>'


def tarjeta(l, titular, pie, g=None):
    return f'<section class="tarjeta {"con" if g else "sin"}"><div class="a">{"" if g else FONDO}<div class="m">{MARCA}ASE</div><h1>{e(titular)}</h1><div class="p">{pie}</div></div>{dibujo(g, 1.05) if g else ""}</section>'


def de_resena(p, l):
    """La tarjeta de una reseña: el titular, su fuente y, a la vista, que el texto es de una IA y si alguien lo ha revisado."""
    r, (fuente, sin, con, _) = p['resena'], ROTULOS[l]
    return tarjeta(l, r['titular'], f'<b>{fuente}:</b> {e(p["fuente"])}.<br>{con if r.get("revisada") else sin}<br><b>www.ase.es{"" if l == "es" else "/en"}</b>', r.get('cifra'))


def lee(ruta):
    return (SITIO / ruta).read_text(encoding='utf-8')


def meta(h, propiedad):
    x = re.search(rf'<meta (?:property|name)="{propiedad}" content="([^"]*)"', h)
    return html.unescape(x[1]) if x else ''


def que_toca(hoy):
    """Todas las imágenes que hacen falta: {nombre: (clase, HTML)}, y qué página usa cada una: {página: (tarjeta, gráfico)}."""
    I, usa = {}, {}
    for l, raiz in (('es', ''), ('en', 'en/')):
        if not (SITIO / raiz / 'datos' / 'diario' / 'resenas.json').exists():
            continue
        cola = '' if l == 'es' else '_en'
        apertura = {x['d']: x['id'] for x in json.loads(lee(raiz + 'datos/diario/indice.json'))['dias'] if x.get('id')}
        for p in json.loads(lee(raiz + 'datos/diario/resenas.json')):
            r = p['resena']
            if not r.get('revisada') and (dt.date.fromisoformat(hoy) - dt.date.fromisoformat(p['dia'])).days > DIAS:
                continue
            n, g = f'r_{p["id"]}{cola}', None
            I[n] = ('tarjeta', de_resena(p, l))
            if r.get('cifra'):
                g = f'g_{p["id"]}{cola}'
                I[g] = ('grafico', f'<section class="grafico">{dibujo(r["cifra"], 1.7)}</section>')
            usa[f'{raiz}resena/{p["id"]}/'] = (n, g)
            if apertura.get(p['dia']) == p['id']:  # la página del día lleva el titular de su apertura, y también su imagen
                usa[f'{raiz}dia/{p["dia"]}/'] = (n, g)
        import secciones
        for ruta in [s[1] + '/' for s in secciones.SECCIONES] + ['revistas/'] + sorted(f'{c}/{f.parent.name}/' for c in ('serie', 'coleccion') for f in (SITIO / c).glob('*/index.html')):
            h, n = lee(raiz + ruta + 'index.html'), 'p_' + ruta.strip('/').replace('/', '_') + cola
            I[n] = ('tarjeta', tarjeta(l, meta(h, 'og:title'), f'{e(C.entrada(meta(h, "description"), 190))}<br><b>www.ase.es/{raiz}{ruta.rstrip("/")}</b>'))
            usa[raiz + ruta] = (n, None)
    return I, usa


def huella(clase, h):
    return hashlib.sha1(f'{VERSION}|{clase}|{h}'.encode()).hexdigest()[:16]


# ---------- dibujarlas ----------
def documento(trozos, l='es'):
    css = ''.join(f'<link rel="stylesheet" href="{(RAIZ / "web" / "css" / f).as_uri()}">' for f in ('base.css', 'vistas.css', 'diario.css'))
    return f'<!DOCTYPE html><html lang="{l}"><head><meta charset="utf-8">{css}<style>{CSS}</style></head><body>{"".join(trozos)}<script src="{(RAIZ / "web" / "js" / "infografia.js").as_uri()}"></script><script>{AJUSTE}</script></body></html>'


def dibujar(clase, lote, destino):
    """Un lote de imágenes de la misma clase, una debajo de otra en una sola captura, que después se corta."""
    from PIL import Image
    w, h = MEDIDAS[clase]
    lengua = 'en' if lote[0][0].endswith('_en') else 'es'  # de ella dependen los rótulos y los decimales del gráfico
    with tempfile.TemporaryDirectory() as tmp:
        f, png = Path(tmp) / 't.html', Path(tmp) / 't.png'
        f.write_text(documento([x for _, x in lote], lengua), encoding='utf-8')
        for intento in range(3):
            subprocess.run([CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1', '--allow-file-access-from-files', '--virtual-time-budget=9000', f'--user-data-dir={tmp}/perfil{intento}', f'--window-size={w},{h * len(lote)}', f'--screenshot={png}', f.as_uri()], capture_output=True, timeout=150)
            if png.exists():
                im = Image.open(png).convert('RGB')
                if im.size == (w, h * len(lote)):
                    break
                png.unlink()
        else:
            raise RuntimeError(f'Chrome no ha dado la captura de {lote[0][0]} y {len(lote) - 1} más')
        for i, (n, _) in enumerate(lote):
            x = im.crop((0, i * h, w, (i + 1) * h))
            if len(x.getcolors(1 << 20) or [0] * 99) < 12:  # una imagen lisa es una imagen que no se ha dibujado
                raise RuntimeError(f'{n}: ha salido en blanco')
            x.quantize(64, dither=0).save(destino / f'{n}.png', optimize=True)


# ---------- ponerlas en la web ----------
def colocar(c, hechas, usa):
    """Copia a la web las que se usan y las pone en su página, en lugar de la general. Devuelve cuántas páginas tienen la suya."""
    (SITIO / 'tarjetas').mkdir(exist_ok=True)
    n = 0
    for ruta, (t, g) in usa.items():
        f = SITIO / ruta / 'index.html'
        if t not in hechas or not f.exists():
            continue
        h, w = f.read_text(encoding='utf-8'), MEDIDAS['tarjeta']
        u = f'{C.DIR}tarjetas/{t}.png'
        h, k = re.subn(r'<meta property="og:image" content="[^"]*">', lambda _: f'<meta property="og:image" content="{u}"><meta property="og:image:width" content="{w[0]}"><meta property="og:image:height" content="{w[1]}"><meta property="og:image:alt" content="{e(meta(h, "og:title"))}">', h, count=1)
        if not k:
            continue
        fotos = [f'{C.DIR}tarjetas/{x}.png' for x in (g, t) if x in hechas]

        def con_foto(x):
            d = json.loads(x[1])
            return '<script type="application/ld+json">' + json.dumps({**d, 'image': fotos}, ensure_ascii=False).replace('</', '<\\/') + '</script>'
        h = re.sub(r'<script type="application/ld\+json">(.*?)</script>', con_foto, h, count=1, flags=re.S)
        f.write_text(h, encoding='utf-8')
        for x in (t, g):
            if x in hechas and not (SITIO / 'tarjetas' / f'{x}.png').exists():
                shutil.copy2(c / f'{x}.png', SITIO / 'tarjetas' / f'{x}.png')
        n += 1
    return n


def web(guardar, segundos):
    fin = time.monotonic() + segundos
    I, usa = que_toca(dt.datetime.now(C.ZoneInfo('Europe/Madrid')).date().isoformat())
    with almacen(guardar, 'tarjetas', LEEME, r'(?:[\w-]+\.png|indice\.json)', historia=False) as c:
        ind = json.loads((c / 'indice.json').read_text(encoding='utf-8')) if (c / 'indice.json').exists() else {}
        for f in c.glob('*.png'):
            if f.stem not in I:
                f.unlink()
        falta = [(n, k, h) for n, (k, h) in I.items() if ind.get(n) != huella(k, h) or not (c / f'{n}.png').exists()]
        # primero lo de hoy: si se acaba el tiempo, lo antiguo espera a la próxima
        nuevas = fallos = 0
        for clase, en in ((k, x) for k in MEDIDAS for x in (False, True)):
            l = [(n, h) for n, k, h in falta if k == clase and n.endswith('_en') == en]
            for i in range(0, len(l), TANDA):
                if time.monotonic() > fin:
                    print(f'AVISO se acabó el tiempo: {len(l) - i} imágenes ({clase}) quedan para la próxima')
                    break
                lote = l[i:i + TANDA]
                try:
                    dibujar(clase, lote, c)
                except Exception as x:  # noqa: BLE001
                    fallos += 1
                    print('AVISO', x)
                    continue
                ind.update({n: huella(clase, h) for n, h in lote})
                nuevas += len(lote)
        ind = {n: v for n, v in sorted(ind.items()) if n in I and (c / f'{n}.png').exists()}
        (c / 'indice.json').write_text(json.dumps(ind, indent=0) + '\n', encoding='utf-8')
        n = colocar(c, set(ind), usa)
        print(f'Tarjetas: {n} páginas con su imagen, {len(ind)} imágenes, {sum(f.stat().st_size for f in c.glob("*.png")) / 1e6:.1f} MB, {nuevas} hechas ahora' + (f', {fallos} lotes con fallo' if fallos else ''))
    return fallos


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--web', action='store_true')
    ap.add_argument('--guardar', action='store_true')
    ap.add_argument('--segundos', type=int, default=420, help='tiempo máximo para las que falten')
    ap.add_argument('--muestra', nargs='*', default=[], help='identificadores de reseñas o direcciones de páginas')
    a = ap.parse_args()
    if a.web:
        sys.exit(1 if web(a.guardar, a.segundos) else 0)
    if not a.muestra:
        ap.error('falta --web o --muestra')
    I, _ = que_toca('2000-01-01')
    (RAIZ / '_tarjetas').mkdir(exist_ok=True)
    for clase, en in ((k, x) for k in MEDIDAS for x in (False, True)):
        l = [(n, h) for n, (k, h) in I.items() if k == clase and n.endswith('_en') == en and any(m in n for m in a.muestra)]
        for i in range(0, len(l), TANDA):
            dibujar(clase, l[i:i + TANDA], RAIZ / '_tarjetas')
    print(*sorted(f.name for f in (RAIZ / '_tarjetas').glob('*.png')))
