#!/usr/bin/env python3
"""Comprueba, guarda y sube al repositorio lo que ha cambiado en datos/. Lo usan la tarea diaria y el flujo de GitHub.

  python3 ingesta/subir.py "Edición del 2026-12-22"              # comprueba la edición, construye, prueba y sube
  python3 ingesta/subir.py "Recogida del 2026-12-22" --rapido    # solo guarda y sube (lo usa GitHub, que construye después)
  python3 ingesta/subir.py "Libros comprobados" --sin-edicion    # construye, prueba y sube, sin mirar la edición del día

Solo confirma ficheros de datos/. Si alguien ha subido algo mientras tanto, une los dos archivos del día sin perder piezas.
"""
import argparse
import json
import subprocess
import sys

from comun import RAIZ


def git(*a, fallar=True):
    r = subprocess.run(['git', '-C', str(RAIZ), *a], capture_output=True, text=True)
    if fallar and r.returncode:
        sys.exit(f'git {" ".join(a)}: {r.stderr.strip() or r.stdout.strip()}')
    return r


def unir(ruta):
    """Resuelve un conflicto en un fichero de datos. La fase 2 es lo que ya estaba subido; la 3, lo nuestro."""
    ya, nuestro = (git('show', f':{n}:{ruta}', fallar=False) for n in (2, 3))
    if not (ya.returncode or nuestro.returncode) and ruta.startswith(('datos/en/', 'datos/portadas/')) and ruta.endswith('.json'):
        a, b = json.loads(ya.stdout), json.loads(nuestro.stdout)  # traducciones y portadas: se suman las de los dos
        junto = {**a, **b, **({'textos': {**a['textos'], **b['textos']}} if 'textos' in a and 'textos' in b else {})}
        (RAIZ / ruta).write_text(json.dumps(junto, ensure_ascii=False, indent=0) + '\n', encoding='utf-8')
    elif ya.returncode or nuestro.returncode or '/archivo/' not in ruta:
        git('checkout', '--theirs', '--', ruta)  # estado, tablas y ediciones: vale lo último que se ha escrito
    else:
        a, b = json.loads(ya.stdout), json.loads(nuestro.stdout)
        vistas = {p['clave'] for p in a['piezas']}
        a['piezas'] += [p for p in b['piezas'] if p['clave'] not in vistas]
        a['pases'] = (a.get('pases') or []) + [p for p in b.get('pases') or [] if p not in (a.get('pases') or [])]
        a['dato'] = a.get('dato') or b.get('dato')
        (RAIZ / ruta).write_text(json.dumps(a, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    git('add', '--', ruta)


def subir(mensaje):
    git('add', 'datos')
    if git('diff', '--cached', '--quiet', fallar=False).returncode:
        git('commit', '-m', mensaje)
    for _ in range(4):
        git('fetch', 'origin', 'main')
        if git('merge-base', '--is-ancestor', 'origin/main', 'HEAD', fallar=False).returncode:
            r = git('-c', 'core.editor=true', 'rebase', 'origin/main', fallar=False)
            while r.returncode:
                malos = [x for x in git('diff', '--name-only', '--diff-filter=U').stdout.split('\n') if x]
                if not malos or any(not x.startswith('datos/') for x in malos):
                    git('rebase', '--abort', fallar=False)
                    sys.exit(f'No se puede unir con lo que ya está subido: {malos or r.stderr.strip()}')
                for x in malos:
                    unir(x)
                r = git('-c', 'core.editor=true', 'rebase', '--continue', fallar=False)
                if r.returncode and 'No changes' in r.stdout + r.stderr:
                    r = git('rebase', '--skip', fallar=False)
        if git('rev-parse', 'HEAD').stdout == git('rev-parse', 'origin/main').stdout:
            return 'Nada nuevo que subir'
        if not git('push', 'origin', 'HEAD:main', fallar=False).returncode:
            return 'Subido: ' + git('log', '-1', '--format=%h %s').stdout.strip()
    sys.exit('No se ha podido subir después de cuatro intentos')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mensaje')
    ap.add_argument('--rapido', action='store_true')
    ap.add_argument('--sin-edicion', action='store_true')
    ap.add_argument('--dia')
    a = ap.parse_args()
    fuera = [x[3:] for x in git('status', '--porcelain').stdout.split('\n') if x and not x[3:].startswith('datos/')]
    if fuera:
        sys.exit(f'Hay cambios fuera de datos/ y esta orden no los sube: {fuera[:6]}')
    if not a.rapido:
        from comun import hoy
        for orden in ([] if a.sin_edicion else [['ingesta/edicion.py', 'comprobar', a.dia or str(hoy())]]) + [['construir.py'], ['pruebas/comprobar.py']]:
            r = subprocess.run([sys.executable, *orden], cwd=RAIZ, capture_output=True, text=True)
            print(r.stdout.strip()[-1500:])
            if r.returncode:
                sys.exit(f'No se sube: {orden[0]} ha encontrado fallos. {r.stderr.strip()[-800:]}')
    print(subir(a.mensaje))
