#!/usr/bin/env python3
"""Vigila las revistas de la lista: cuándo sacó cada una su último artículo y cuáles llevan demasiado tiempo calladas.

La lista está en ingesta/fuentes.json, más lo que la dirección añada en la pestaña Fuentes de su hoja. Crossref las lee todas por su ISSN y, las que lo permiten, se leen además en su
propia web por OAI-PMH. Una revista puede dejar de llegar sin que nada falle: cambia de registro, publica sin DOI o se
detiene. Por eso cada recogida anota aquí el último artículo visto, trate o no de la IA, y la web dice cuáles callan.

  python3 ingesta/revistas.py                   # enseña el estado guardado de cada revista
  python3 ingesta/revistas.py comunicar 2748    # pregunta ahora mismo por las que contengan ese texto, sin guardar nada

«plazo», en la lista, son los días sin artículos nuevos a partir de los cuales se avisa. Sale de la pausa más larga que
ha hecho la revista desde 2025; si falta, son 150.
"""
import datetime as dt
import re
import sys

from comun import RAIZ, consulta, guardar, hoy, leer, pedir_json
from lectores import CR, LISTA, paginas_oai

REVISTAS = list(LISTA.values())
RUTA = RAIZ / 'datos' / 'estado' / 'lista.json'
ESTADO = leer(RUTA, {})
PLAZO = 150
REPASO = 7   # días que pasan antes de volver a preguntar por una revista que calla


def anotar(piezas, dia):
    """Se queda con el artículo más reciente de cada revista. En Crossref cuenta el día del alta; en su web, el de publicación."""
    for p in piezas:
        f = str(p.get('fecha') if p.get('oai') else p.get('creado'))
        if not p.get('revista') or len(f) != 10 or f > str(dia):
            continue
        if not p.get('oai') and p.get('fecha') and int(p['fecha'][:4]) < int(f[:4]) - 1:
            continue  # la revista está registrando números antiguos
        apuntar(p['revista'], f, 'web' if p.get('oai') else 'crossref')


def apuntar(issn, fecha, via):
    e = ESTADO.setdefault(issn, {})
    if fecha > e.get('ultimo', ''):
        e.update(ultimo=fecha, via=via)


def dias_callada(r, dia):
    """Días sin artículos nuevos si ya pasan del plazo de la revista; si no, cero."""
    u = (ESTADO.get(r['issn']) or {}).get('ultimo')
    n = (dia - dt.date.fromisoformat(u)).days if u else 0
    return n if n > r.get('plazo', PLAZO) else 0


def preguntar(r, dia):
    """El último artículo de una revista, preguntado directamente. Hace falta la primera vez y para confirmar que calla."""
    visto = []
    d = pedir_json(consulta(CR, filter=f'issn:{r["issn"]},type:journal-article', sort='created', order='desc', rows=5, select='created,published'), espera=60, intentos=2)
    for x in d['message']['items']:
        f, a = x['created']['date-time'][:10], ((x.get('published') or {}).get('date-parts') or [[None]])[0][0]
        if f <= str(dia) and (not a or a >= int(f[:4]) - 1):
            visto.append((f, 'crossref'))
    for atras in (150, 550) if r.get('oai') else ():
        f = max((x for t in paginas_oai(r, dia - dt.timedelta(atras)) for x in re.findall(r'<dc:date[^>]*>\s*(\d{4}-\d\d-\d\d)', t) if x <= str(dia)), default='')
        if f:
            visto.append((f, 'web'))
            break
    return max(visto, default=None)


def repasar(dia, tope=4):
    """Antes de dar una revista por callada se le pregunta, una vez por semana. Pocas en cada recogida, para no alargarla."""
    toca = [r for r in REVISTAS if (not (ESTADO.get(r['issn']) or {}).get('ultimo') or dias_callada(r, dia)) and (ESTADO.get(r['issn']) or {}).get('repaso', '') <= str(dia - dt.timedelta(REPASO))]
    for r in sorted(toca, key=lambda r: (ESTADO.get(r['issn']) or {}).get('repaso', ''))[:tope]:
        try:
            u = preguntar(r, dia)
        except (RuntimeError, KeyError, ValueError) as e:
            print(f'  aviso, {r["n"]} sin repasar: {e}')
            continue
        if u:
            apuntar(r['issn'], *u)
        ESTADO.setdefault(r['issn'], {})['repaso'] = str(dia)


def guardar_estado():
    """Se llama al final de la recogida, en el orden de la lista. Las revistas que ya no están se olvidan."""
    nuevo = {r['issn']: ESTADO[r['issn']] for r in REVISTAS if ESTADO.get(r['issn'])}
    if nuevo != leer(RUTA, {}):
        guardar(RUTA, nuevo)


if __name__ == '__main__':
    hoy_ = hoy()
    for r in REVISTAS:
        if len(sys.argv) > 1:
            if not any(q.lower() in f'{r["n"]} {r["issn"]}'.lower() for q in sys.argv[1:]):
                continue
            try:
                u = preguntar(r, hoy_)
                print(f'{r["n"]} ({r["issn"]}): ' + (f'último artículo, {u[0]}, por {u[1]}' if u else 'no se encuentra ningún artículo'))
            except RuntimeError as e:
                print(f'{r["n"]} ({r["issn"]}): ERROR {e}')
        else:
            e, n = ESTADO.get(r['issn']) or {}, dias_callada(r, hoy_)
            print(f'{e.get("ultimo") or "sin dato  "}  {("CALLA, " + str(n) + " días") if n else "":18} {r["n"]}' + (' · también en su web' if r.get('oai') else ''))
