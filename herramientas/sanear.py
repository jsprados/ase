#!/usr/bin/env python3
"""Convierte el prototipo privado (artefacto «Observatorio ASE») en la plantilla pública del repositorio.

Uso: python3 sanear.py prototipo.html DESTINO_REPO
Escribe DESTINO_REPO/plantilla/plantilla.html y DESTINO_REPO/datos/base.json.
No se incluye en el repositorio: el prototipo contiene filas sin validar y nombres de fichero de Drive.
"""
import json
import re
import sys
from pathlib import Path

src, dest = Path(sys.argv[1]), Path(sys.argv[2])
h = src.read_text(encoding='utf-8')


def una(viejo, nuevo, texto, regex=False):
    n = len(re.findall(viejo, texto, re.S)) if regex else texto.count(viejo)
    if n != 1:
        sys.exit(f'Esperaba 1 coincidencia y hay {n}: {viejo[:80]!r}')
    return re.sub(viejo, lambda m: nuevo, texto, flags=re.S) if regex else texto.replace(viejo, nuevo)


# 1. Datos: se separan y se filtran
m = re.search(r'(<script type="application/json" id="ase-datos">)(.*?)(</script>)', h, re.S)
d = json.loads(m.group(2))
h = h[:m.start(2)] + '__ASE_DATOS__' + h[m.end(2):]

biblio = []
for o in d['biblio']:
    if o.get('pub') is False:
        continue
    o = {k: v for k, v in o.items() if k not in ('ords',)}  # clasificación por reglas: sin validar
    biblio.append(o)
claves = {o['clave'] for o in biblio}

semanas = []
for s in d['portada']['semanas']:
    refs = [s.get('libro'), s.get('articulo')]
    if s.get('tercero', {}).get('clase') == 'informe':
        refs.append(s['tercero']['id'])
    faltan = [r for r in refs if r and r not in claves]
    if faltan:
        sys.exit(f'La semana {s["semana"]} apunta a obras no publicables: {faltan}')
    semanas.append(s)

enc = d['encuestas']
enc_pub = [e for e in enc['encuestas'] if e.get('pub')]
encuestas = {
    'revisado': enc['revisado'], 'asuntos': enc['asuntos'], 'archivos': enc['archivos'],
    'encuestas': enc_pub, 'enRevision': len(enc['encuestas']) - len(enc_pub),
    'radarFecha': enc['radarFecha'], 'pistas': [], 'relacionados': [],
}
rec = d['muestra']['recuento']
fx = re.search(r'extraído el (\d\d)/(\d\d)/(\d{4})', json.dumps(d['datos'], ensure_ascii=False))
if not fx:
    sys.exit('No encuentro la fecha de extracción de los indicadores')
instantanea = f'{fx.group(3)}-{fx.group(2)}-{fx.group(1)}'
base = {
    'ordenes': d['ordenes'], 'biblio': biblio, 'datos': d['datos'], 'portada': {'semanas': semanas},
    'nSeries': d['nSeries'], 'encuestas': encuestas,
    # La web pública lee el recuento solo como respaldo del número de fuentes vigiladas.
    'muestra': {'lectura': '', 'recuento': {'fuentes': rec['fuentes'], 'fuentesInformes': rec['fuentesInformes']}},
    'instantanea': instantanea,
}

# 2. Cabecera
h = una(r'<meta name="claude:search"[^>]*>\n', '', h, regex=True)
h = una('<title>Observatorio ASE</title>',
        '<title>ASE · Algoritmos, Sociedad y Evidencia</title>\n'
        '<link rel="canonical" href="https://www.ase.es/">\n'
        '<meta property="og:title" content="ASE · Algoritmos, Sociedad y Evidencia">\n'
        '<meta property="og:type" content="website">\n<meta property="og:url" content="https://www.ase.es/">\n'
        '<meta property="og:locale" content="es_ES">', h)
h = una(r'<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="stylesheet" href="https://fonts.googleapis.com/[^"]*">',
        '<link rel="stylesheet" href="fuentes/fuentes.css">', h, regex=True)

# 3. Controles y secciones internas
h = una(r'\s*<div class="conmut" role="group" aria-label="Qué contenido se muestra">.*?</div>\n', '\n', h, regex=True)
h = una('<a href="#validar">Validar</a><a href="#marca">Marca</a><a href="#propuesta">Propuesta</a>', '', h)
h = una(r'<span><span class="punto punto--esp"></span>Hoja de trabajo: <b>muestra estática del [^<]*</b></span>',
        '<span>Fichas validadas por la dirección.</span>', h, regex=True)
h = una('<div data-solo="redaccion" id="l-revisar" class="pila" style="margin-top:34px"></div>', '', h)
h = una('<div data-solo="redaccion" id="ar-interno" class="pila" style="margin-top:34px"></div>', '', h)
h = una(r'<!-- =+ VALIDAR -->.*?</main>', '</main>', h, regex=True)
h = una(r'Prototipo privado de propuesta, \d\d/\d\d/\d{4}\.', 'Fichas leídas de la hoja de trabajo el __ASE_FECHA__.', h, regex=True)

# 4. Texto de la franja en la versión pública: distingue fichas (diarias) e instantánea (fija)
h = una("'Fichas validadas por la dirección. Indicadores de Eurostat y radar de OpenAlex actualizados el ' + fechaCorta(CFG.publicado) + '.'",
        "'Fichas validadas por la dirección, leídas de la hoja el ' + fechaCorta(CFG.publicado) + '. Indicadores de Eurostat y radar de OpenAlex: instantánea del ' + fechaCorta(CFG.instantanea) + '.'", h)

for prohibido in ('id="s-validar"', 'id="s-marca"', 'id="s-propuesta"', 'id="v-red"', 'Prototipo privado', 'fonts.googleapis', 'claude:search'):
    if prohibido in h:
        sys.exit(f'Queda {prohibido} en la plantilla')

(dest / 'plantilla').mkdir(parents=True, exist_ok=True)
(dest / 'datos').mkdir(parents=True, exist_ok=True)
(dest / 'plantilla' / 'plantilla.html').write_text(h, encoding='utf-8')
(dest / 'datos' / 'base.json').write_text(json.dumps(base, ensure_ascii=False, indent=1), encoding='utf-8')
print(f'plantilla {len(h)} bytes; biblioteca {len(biblio)} de {len(d["biblio"])}; semanas {len(semanas)}; '
      f'encuestas públicas {len(enc_pub)} de {len(enc["encuestas"])}')
