#!/usr/bin/env python3
"""¿Está hoy todo en la web publicada? Mira la edición, la página de su apertura, el PDF y el audio, en las dos lenguas.
Sale con error y dice qué falta. La usa el trabajo «avisar» de actualizar.yml: si sale en rojo, GitHub escribe al dueño del repositorio.

  python3 pruebas/viva.py                                    # https://www.ase.es, hoy
  python3 pruebas/viva.py http://localhost:8123 2026-12-26   # otra dirección y otro día
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from zoneinfo import ZoneInfo


def trae(url, solo=False):
    """El JSON de esa dirección, o {} si no está. Con «solo», únicamente si responde."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'ASE, comprobación diaria (https://www.ase.es)'}), timeout=60) as r:
            return True if solo else json.load(r)
    except Exception:  # noqa: BLE001  lo que no responde o no se entiende es justo lo que se busca
        return {}


def faltan(web, dia):
    l = []
    if (p := trae(f'{web}/datos/diario/indice.json').get('portada')) != dia:
        l.append(f'la portada no enseña la edición del {dia}, sino la del {p}' if p else 'el índice de ediciones no responde')
    ed = trae(f'{web}/datos/diario/dias/{dia}.json').get('edicion') or {}
    apertura = next((r['id'] for r in ed.get('piezas') or [] if r.get('lugar') == 'apertura'), None)
    if not apertura:
        l.append(f'no hay titulares del {dia}')
    pdf, audio = trae(f'{web}/datos/boletines.json').get(dia) or {}, trae(f'{web}/datos/episodios.json').get(dia) or {}
    for lengua, pre, k in (('español', '', 'es'), ('inglés', 'en/', 'en')):
        if apertura and not trae(f'{web}/{pre}resena/{apertura}/', solo=True):
            l.append(f'falta la página de la apertura en {lengua}')
        if k not in pdf:
            l.append(f'falta el PDF en {lengua}')
        if k not in audio:
            l.append(f'falta el audio en {lengua}')
    return l


if __name__ == '__main__':
    ahora = dt.datetime.now(ZoneInfo('Europe/Madrid'))
    web = (sys.argv[1] if len(sys.argv) > 1 else 'https://www.ase.es').rstrip('/')
    dia = sys.argv[2] if len(sys.argv) > 2 else ahora.date().isoformat()
    if len(sys.argv) < 3 and ahora.hour < 9:
        print('La edición sale por la mañana: a esta hora no se comprueba')  # una pasada que GitHub ha retrasado hasta la madrugada
        sys.exit()
    # los pasos que no paran la publicación aunque fallen los anota el propio flujo
    l = [f'falló {x.strip()}' for x in os.environ.get('FALLOS', '').split(';') if x.strip()] + faltan(web, dia)
    for x in l:
        print(f'::error::{x[:1].upper() + x[1:]}' if os.environ.get('GITHUB_ACTIONS') else f'- {x}')
    if l:
        sys.exit(f'En {web} faltan cosas del {dia}: {len(l)}')
    print(f'En {web} está todo lo del {dia}')
