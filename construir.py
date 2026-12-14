#!/usr/bin/env python3
"""Construye la web pública de ASE en _site/.

  python3 construir.py                 # sin hoja: web con 0 fichas (útil para probar)
  ASE_HOJA_URL=https://script.google.com/macros/s/…/exec python3 construir.py --exigir-hoja

Lee las fichas validadas del Apps Script (apps-script/Codigo.gs), vuelve a aplicar aquí el
filtro de publicación como segunda barrera y las incrusta en plantilla/plantilla.html junto
con datos/base.json (biblioteca, mesa de novedades, indicadores, directorio de encuestas).
Solo usa la biblioteca estándar de Python.
"""
import argparse
import datetime as dt
import json
import os
import shutil
import sys
import unicodedata
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / '_site'
PESTANAS = ['Registro', 'Informes', 'Contradicciones', 'Matriz', 'Calendario', 'Fuentes', 'Fuentes_informes']


def norm(s):
    s = unicodedata.normalize('NFD', str(s or ''))
    return ''.join(c for c in s if not unicodedata.combining(c)).lower().strip()


def col(cab, texto, exacta=False):
    t = norm(texto)
    for i, c in enumerate(cab):
        if (norm(c) == t) if exacta else norm(c).startswith(t):
            return i
    return -1


def validada(v):
    v = norm(v)
    return v.startswith('validado') or v.startswith('destacado')


def celda(f, i):
    return f[i] if 0 <= i < len(f) else ''


def segunda_barrera(tabs):
    """Repite el filtro del Apps Script. Si algo no validado llegase, se descarta y se avisa."""
    limpio, avisos = {}, []
    for nombre in PESTANAS:
        v = tabs.get(nombre) or []
        if not v:
            limpio[nombre] = []
            continue
        cab, filas = v[0], [f for f in v[1:] if any(str(c).strip() for c in f)]
        if nombre in ('Registro', 'Informes', 'Contradicciones'):
            iv, iw = col(cab, 'Validación', True), col(cab, 'Estado web')
            if iv < 0:
                sys.exit(f'{nombre}: la respuesta no trae la columna Validación')
            buenas = [f for f in filas if validada(celda(f, iv))
                      and not norm(celda(f, iw)).startswith(('descartado', 'duplicado'))]
        elif nombre == 'Matriz':
            ie, ic = col(cab, 'Estado', True), col(cab, 'Cambio propuesto')
            buenas = [f for f in filas if ie >= 0 and norm(celda(f, ie)) == 'validado']
            if ic >= 0:
                cab = [c for i, c in enumerate(cab) if i != ic]
                buenas = [[c for i, c in enumerate(f) if i != ic] for f in buenas]
        elif nombre == 'Calendario':
            ie = col(cab, 'Estado', True)
            buenas = [f for f in filas if ie >= 0 and norm(celda(f, ie)) in ('validado', 'confirmado')]
        else:
            buenas = [f for f in filas if not any(norm(c).startswith('propuesta') for c in f)]
        if len(buenas) != len(filas) and nombre not in ('Matriz', 'Calendario'):
            avisos.append(f'{nombre}: {len(filas) - len(buenas)} filas no validadas retiradas por la segunda barrera')
        limpio[nombre] = [cab] + buenas
    return limpio, avisos


def leer_hoja(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'ase-construir/1.0'})
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.loads(r.read().decode('utf-8'))
    if d.get('error') or not isinstance(d.get('tabs'), dict):
        raise RuntimeError(f'Respuesta del Apps Script sin pestañas: {d.get("error") or str(d)[:200]}')
    return d['tabs']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--exigir-hoja', action='store_true', help='falla si no puede leer la hoja')
    a = ap.parse_args()

    url = os.environ.get('ASE_HOJA_URL', '').strip()
    hoja = {}
    if url:
        try:
            hoja, avisos = segunda_barrera(leer_hoja(url))
            for x in avisos:
                print('AVISO', x)
        except Exception as e:  # noqa: BLE001
            if a.exigir_hoja:
                sys.exit(f'No se pudo leer la hoja: {e}')
            print('AVISO sin hoja:', e)
            hoja = {}
    elif a.exigir_hoja:
        sys.exit('Falta ASE_HOJA_URL')

    hoy = dt.datetime.now(ZoneInfo('Europe/Madrid')).date().isoformat()
    cfg = json.loads((RAIZ / 'datos' / 'base.json').read_text(encoding='utf-8'))
    cfg.update({'publico': True, 'publicado': hoy, 'hoja': hoja})
    datos = json.dumps(cfg, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

    plantilla = (RAIZ / 'plantilla' / 'plantilla.html').read_text(encoding='utf-8')
    fecha = dt.date.fromisoformat(hoy).strftime('%d/%m/%Y')
    html = plantilla.replace('__ASE_DATOS__', datos, 1).replace('__ASE_FECHA__', fecha)
    if '__ASE_' in html:
        sys.exit('Quedan marcadores sin sustituir en la plantilla')

    if SALIDA.exists():
        shutil.rmtree(SALIDA)
    shutil.copytree(RAIZ / 'sitio', SALIDA)
    (SALIDA / 'index.html').write_text(html, encoding='utf-8')
    # Datos abiertos: solo lo validado
    (SALIDA / 'fichas.json').write_text(json.dumps({'publicado': hoy, 'tabs': hoja}, ensure_ascii=False), encoding='utf-8')
    n = sum(max(len(hoja.get(p) or []) - 1, 0) for p in ('Registro', 'Informes'))
    print(f'_site/index.html: {len(html)} bytes; {n} fichas validadas; {len(cfg["biblio"])} obras; fecha {hoy}')


if __name__ == '__main__':
    main()
