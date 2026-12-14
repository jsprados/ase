#!/usr/bin/env python3
"""Comprobaciones de la web construida en _site/ antes de publicarla. Sale con error si alguna falla."""
import json
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / '_site'
html = (SITE / 'index.html').read_text(encoding='utf-8')
fallos = []


def mal(msg):
    fallos.append(msg)


m = re.search(r'<script type="application/json" id="ase-datos">(.*?)</script>', html, re.S)
cfg = json.loads(m.group(1)) if m else mal('Sin bloque de datos') or {}

# 1. Nada interno
if not cfg.get('publico'):
    mal('CFG.publico no es verdadero')
for clave in ('biblioRev', 'hojaId', 'cubiertas'):
    if clave in cfg:
        mal(f'Clave interna en los datos: {clave}')
if (cfg.get('muestra') or {}).get('Registro') or (cfg.get('muestra') or {}).get('Informes'):
    mal('La muestra de la hoja ha llegado a la web')
for marca in ('id="s-validar"', 'id="s-propuesta"', 'id="s-marca"', 'id="v-red"', 'Prototipo privado'):
    if marca in html:
        mal(f'Elemento interno en el HTML: {marca}')
if any(o.get('pub') is False for o in cfg.get('biblio', [])):
    mal('Obras de la biblioteca sin publicar')
if any('ords' in o for o in cfg.get('biblio', [])):
    mal('Clasificación por órdenes sin validar en la biblioteca')
if any(not e.get('pub') for e in (cfg.get('encuestas') or {}).get('encuestas', [])):
    mal('Encuestas sin validar')

# 2. Solo fichas validadas
def norm(s):
    import unicodedata
    s = unicodedata.normalize('NFD', str(s or ''))
    return ''.join(c for c in s if not unicodedata.combining(c)).lower().strip()

for nombre in ('Registro', 'Informes', 'Contradicciones'):
    t = (cfg.get('hoja') or {}).get(nombre) or []
    if not t:
        continue
    cab = [norm(c) for c in t[0]]
    iv = cab.index('validacion') if 'validacion' in cab else -1
    for f in t[1:]:
        v = norm(f[iv]) if 0 <= iv < len(f) else ''
        if not (v.startswith('validado') or v.startswith('destacado')):
            mal(f'{nombre}: fila sin validar en la web')

# 3. Sin recursos de terceros (las fuentes se enlazan, no se cargan)
for patron in (r'<link[^>]+href="https?://(?!www\.ase\.es)', r'<script[^>]+src="https?://', r'<img[^>]+src="https?://',
               r'@import\s+url\(\s*["\']?https?://'):
    if re.search(patron, html):
        mal(f'Recurso de terceros: {patron}')
for f in ('fuentes/fuentes.css', 'CNAME'):
    if not (SITE / f).exists():
        mal(f'Falta {f}')

if fallos:
    print('\n'.join('FALLO ' + x for x in fallos))
    sys.exit(1)
print('Comprobaciones superadas: sin contenido interno, solo fichas validadas, sin recursos de terceros.')
