#!/usr/bin/env python3
"""Comprobaciones de la web construida en _site/ antes de publicarla. Sale con error si alguna falla."""
import json
import re
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SITE = RAIZ / '_site'
fallos = []
mal = fallos.append
norm = lambda s: ''.join(c for c in unicodedata.normalize('NFD', str(s or '')) if not unicodedata.combining(c)).lower().strip()
leer = lambda r: json.loads((SITE / r).read_text(encoding='utf-8'))

# 1. Modo público y nada interno
html = (SITE / 'index.html').read_text(encoding='utf-8')
if not re.search(r'ASE_PUBLICO = true.*?nucleo\.js', html, re.S):
    mal('La portada no activa el modo público antes de cargar la aplicación')
for f in SITE.rglob('*'):
    if f.name in ('redaccion.js',) or f.suffix in ('.map', '.py'):
        mal(f'Fichero interno en la web: {f.relative_to(SITE)}')
    if f.suffix in ('.html', '.js', '.json', '.xml', '.css'):
        t = f.read_text(encoding='utf-8')
        if re.search(r'(?:docs|drive)\.google\.com/(?:spreadsheets|file|drive|open)|script\.google\.com/macros', t):
            mal(f'Enlace a la zona de trabajo en {f.relative_to(SITE)}')
        if re.search(r'"(?:resumen|abstract)"\s*:\s*"[^"]{40}', t):
            mal(f'Hay un resumen ajeno en {f.relative_to(SITE)}')
        if f.suffix == '.json':
            json.loads(t)
        if f.suffix == '.xml':
            ET.fromstring(t.encode('utf-8'))

# 2. Datos: solo lo publicable
b, enc, hoja = leer('datos/biblioteca.json'), leer('datos/encuestas.json'), leer('datos/hoja.json')
if any(o.get('pub') is False or 'conf' in o for o in b['obras']) or set(b) - {'fecha', 'obras'}:
    mal('La biblioteca trae obras o campos sin publicar')
if any(e.get('pub') is False for e in enc['encuestas'] + enc['archivos']):
    mal('El directorio de encuestas trae fichas sin validar')
for nombre in ('Registro', 'Informes', 'Contradicciones'):
    t = (hoja.get('tabs') or {}).get(nombre) or []
    if t:
        iv = [norm(c) for c in t[0]].index('validacion')
        for f in t[1:]:
            if not norm(f[iv] if iv < len(f) else '').startswith(('validado', 'destacado')):
                mal(f'{nombre}: fila sin validar en la web')

# 3. Archivo diario
I = leer('datos/diario/indice.json')
if not I['dias']:
    mal('El archivo diario está vacío')
ids = set()
for x in I['dias']:
    X = leer(f'datos/diario/dias/{x["d"]}.json')
    if len(X['piezas']) != x['total']:
        mal(f'{x["d"]}: el índice no cuadra con el día')
    for p in X['piezas']:
        if p['id'] in ids:
            mal(f'{x["d"]}: pieza repetida, {p["titulo"][:60]}')
        ids.add(p['id'])
        if not p.get('titulo') or not str(p.get('url', '')).startswith('https://'):
            mal(f'{x["d"]}: pieza sin título o sin enlace seguro, {p.get("id")}')
    if not (SITE / 'dia' / x['d'] / 'index.html').exists():
        mal(f'Falta la página del {x["d"]}')
if sum(I['totales'].values()) != len(ids):
    mal('Los totales no cuadran con las piezas')
for r in leer('datos/diario/resenas.json'):
    if not (SITE / 'resena' / r['id'] / 'index.html').exists():
        mal(f'Falta la página de la reseña {r["id"]}')

# 4. Series y registros: fichas completas, con su página, sin datos de contacto y con la vigilancia probada
S = leer('datos/series.json')
if len(S['series']) < 10:
    mal('El catálogo de series está incompleto')
if re.search(r'[\w.+-]+@[\w-]+\.\w+', json.dumps(S, ensure_ascii=False)):
    mal('El catálogo de series trae un correo electrónico')
for s in S['series'] + S['contexto']:
    if not (SITE / 'serie' / s['id'] / 'index.html').exists():
        mal(f'Falta la página de la serie {s["id"]}')
    if not str(s['ahora'].get('url') or s['url']).startswith('https://'):
        mal(f'{s["id"]}: enlace no seguro')
for n in ('series', 'hoja'):
    prueba = subprocess.run([sys.executable, str(RAIZ / 'pruebas' / f'{n}.py')], capture_output=True, text=True)
    if prueba.returncode:
        mal(f'Pruebas de {n}: ' + (prueba.stdout.strip() or prueba.stderr.strip())[-600:])

# 5. Sin recursos de terceros: ni guiones, ni estilos, ni tipografías, ni imágenes, ni medición
for f in SITE.rglob('*.html'):
    t = f.read_text(encoding='utf-8')
    for patron in (r'<link[^>]+rel="stylesheet"[^>]+href="https?://', r'<script[^>]+src="https?://', r'<img[^>]+src="https?://', r'<iframe', r'@import\s+url\(\s*["\']?https?://'):
        if re.search(patron, t):
            mal(f'Recurso de terceros en {f.relative_to(SITE)}')
    base = f.parent
    for h in re.findall(r'(?:href|src)="((?!https?:|data:|#|mailto:)[^"]+)"', t):
        ruta = re.sub(r'[?#].*$', '', h)
        r = SITE / ruta.lstrip('/') if ruta.startswith('/') else (base / ruta).resolve() if ruta else base
        if r.is_dir():
            r = r / 'index.html'
        if not r.exists():
            mal(f'{f.relative_to(SITE)}: enlace roto a {h}')

if fallos:
    print('\n'.join('FALLO ' + x for x in dict.fromkeys(fallos)))
    sys.exit(1)
print(f'Comprobaciones superadas: {len(I["dias"])} días, {len(ids)} piezas, {len(S["series"])} series, sin contenido interno ni recursos de terceros.')
