#!/usr/bin/env python3
"""Lleva a la web lo que la dirección ha validado en la hoja de trabajo.

La hoja es privada y este repositorio es público: aquí solo entra lo validado. La tarea diaria lee cada pestaña con el
conector de Google Sheets, guarda la respuesta en un fichero y llama a este programa con esos ficheros o con su carpeta:

  python3 ingesta/hoja.py /ruta/lecturas              # aplica las reglas y escribe datos/hoja/validado.json
  python3 ingesta/hoja.py --ensayo /ruta/lecturas     # dice qué saldría, sin escribir nada

Hace tres cosas:
  1. Filtra las siete pestañas de contenido con las reglas de construir.py, que son las del Apps Script.
  2. Aplica la pestaña «Validación_web»: lo que la dirección aprueba y no es una fila de las otras. Tipos: Serie, Edición,
     Encuesta, Archivo y Obra. Los tres últimos traen en «Datos» lo que se publica.
  3. Anota en datos/cola.json cuántas fichas hay en la hoja.
Si falta una pestaña, si viene cortada o si algo no cuadra, sale con error y no escribe nada: la web sigue como estaba.
"""
import argparse
import json
import re
import sys
from pathlib import Path

from comun import EDICIONES, RAIZ, guardar, hoy, leer, norm

sys.path.insert(0, str(RAIZ))
from construir import PESTANAS, celda, col, segunda_barrera  # noqa: E402

WEB = 'Validación_web'
CABECERAS = {'Registro': ['Referencia APA', 'Clave de duplicado', 'Validación', 'Estado web'], 'Informes': ['Título exacto', 'Clave de duplicado', 'Validación', 'Estado web'], 'Contradicciones': ['Indicador', 'Validación'],
             'Matriz': ['Orden social', 'Estado', 'Cambio propuesto'], 'Calendario': ['Serie', 'Estado'], 'Fuentes': [], 'Fuentes_informes': ['Institución', 'Estado'], WEB: ['Tipo', 'ID', 'Validación', 'Fecha', 'Datos']}
CORREO = re.compile(r'[\w.+-]+@[\w-]+\.\w{2,}')
BASE, SALIDA = RAIZ / 'datos' / 'base', RAIZ / 'datos' / 'hoja' / 'validado.json'
INTERNOS = ('pub', 'conf', 'nota', 'alta', 'nueva')  # campos de trabajo que no se publican


class Alto(Exception):
    """Algo no cuadra: no se escribe nada."""


def respuestas(x):
    """Los rangos leídos, estén donde estén dentro de la respuesta del conector."""
    if isinstance(x, str) and x.lstrip()[:1] in ('{', '[') and 'values' in x:
        try:
            x = json.loads(x)
        except ValueError:
            return
    if isinstance(x, dict):
        if isinstance(x.get('values'), list) and x.get('range'):
            yield x['range'], x['values']
            return
        x = list(x.values())
    for y in x if isinstance(x, list) else []:
        yield from respuestas(y)


def leer_pestanas(rutas):
    """Une las lecturas de cada pestaña por su primera fila, por si alguna se ha leído a trozos."""
    ficheros = [f for r in map(Path, rutas) for f in (sorted(r.iterdir()) if r.is_dir() else [r]) if f.is_file()]
    trozos = {}
    for f in ficheros:
        for rango, valores in respuestas(f.read_text(encoding='utf-8')):
            m = re.match(r"'?(.+?)'?!\$?[A-Z]+\$?(\d+)", rango)
            if m:
                trozos.setdefault(m[1], {})[int(m[2])] = [[str(c) if c is not None else '' for c in fila] for fila in valores]
    tabs = {}
    for nombre, t in trozos.items():
        filas = []
        for desde in sorted(t):
            if desde != len(filas) + 1:
                raise Alto(f'{nombre}: falta un trozo antes de la fila {desde}')
            filas += t[desde]
        tabs[nombre] = filas
    for nombre, cabs in CABECERAS.items():
        if nombre not in tabs:
            if nombre == WEB:
                continue
            raise Alto(f'no se ha leído la pestaña {nombre}')
        if not tabs[nombre] or any(col(tabs[nombre][0], c) < 0 for c in cabs):
            raise Alto(f'{nombre}: no está la cabecera que se esperaba, con {", ".join(cabs) or "algún dato"}')
    return tabs


def contar(tabs):
    return {n: sum(any(c.strip() for c in f) for f in tabs[n][1:]) for n in PESTANAS}


def contenido(tabs):
    """Lo publicable de las siete pestañas, sin las notas de trabajo."""
    limpio, _ = segunda_barrera({n: tabs[n] for n in PESTANAS})
    v = limpio['Fuentes_informes']
    i = col(v[0], 'Estado', True)
    limpio['Fuentes_informes'] = [[c for k, c in enumerate(f) if k != i] for f in v]
    for n, v in limpio.items():
        for f in v:
            if CORREO.search(' '.join(f)):
                raise Alto(f'{n}: hay un correo electrónico en «{f[0][:60]}». No se publica nada hasta quitarlo')
    return limpio


def aprobados(tabs):
    """Las filas de Validación_web, por tipo: {tipo: {id: (validada, fecha, datos)}}. Si un ID se repite, vale la última."""
    out = {t: {} for t in ('serie', 'edicion', 'encuesta', 'archivo', 'obra')}
    if WEB not in tabs:
        return out
    cab = tabs[WEB][0]
    it, ii, iv, ih, idt = (col(cab, c) for c in ('Tipo', 'ID', 'Validación', 'Fecha', 'Datos'))
    for f in tabs[WEB][1:]:
        t, i = norm(celda(f, it)), celda(f, ii).strip()
        if not i:
            continue
        if t not in out:
            raise Alto(f'{WEB}: tipo desconocido, «{celda(f, it)}»')
        fecha = celda(f, ih).strip()
        out[t][i] = (norm(celda(f, iv)).startswith(('validado', 'destacado')), fecha if re.fullmatch(r'20\d\d-\d\d-\d\d', fecha) else '', celda(f, idt).strip())
    return out


def marcar(d, validada, fecha, dia):
    """Pone o quita «revisada». Si la hoja no dice la fecha, vale la primera vez que se vio."""
    antes = d.get('revisada')
    if validada:
        d['revisada'] = fecha or antes or dia
    else:
        d.pop('revisada', None)
    return d.get('revisada') != antes


def fichas(A, tipo, clave, lista):
    """Sustituye en un catálogo lo que llegó de la hoja por lo que hay aprobado ahora. Lo demás no se toca."""
    fijas = [x for x in lista if x.get('via') != 'hoja']
    nuevas = []
    for i, (ok, _, datos) in A[tipo].items():
        if not ok:
            continue
        try:
            x = json.loads(datos)
        except ValueError:
            raise Alto(f'{WEB}: los datos de «{i}» no se pueden leer') from None
        if not isinstance(x, dict) or str(x.get(clave)) != i:
            raise Alto(f'{WEB}: los datos de «{i}» son de otra ficha')
        if CORREO.search(datos):
            raise Alto(f'{WEB}: hay un correo electrónico en los datos de «{i}»')
        if any(y.get(clave) == i for y in fijas):
            fijas = [y for y in fijas if y.get(clave) != i]
        nuevas.append({**{k: v for k, v in x.items() if k not in INTERNOS}, 'via': 'hoja'})
    return fijas + nuevas


def aplicar(tabs, dia):
    """Calcula todo antes de escribir nada. Devuelve [(ruta, datos), …] y el resumen."""
    cambios, avisos = [], []
    publico, filas = contenido(tabs), contar(tabs)
    antes = leer(SALIDA, {})
    for n, k in (antes.get('filas') or {}).items():
        if filas.get(n, 0) < .9 * k:
            raise Alto(f'{n}: llegan {filas.get(n, 0)} filas y antes había {k}. Parece una lectura incompleta')
    cambios.append((SALIDA, {'leida': dia, 'filas': filas, 'tabs': publico}))
    cola = {'total': 0, 'leida': dia}
    for n in ('Registro', 'Informes'):
        iw = col(tabs[n][0], 'Estado web')
        cola['total'] += sum(any(c.strip() for c in f) and not norm(celda(f, iw)).startswith(('descartado', 'duplicado')) for f in tabs[n][1:])
    cambios.append((RAIZ / 'datos' / 'cola.json', cola))
    A = aprobados(tabs)
    C = leer(BASE / 'series.json')
    S = {s['id']: s for s in C['series'] + C['contexto']}
    toca = False
    for i, (ok, fecha, _) in A['serie'].items():
        if i not in S:
            avisos.append(f'la serie «{i}» no existe')
            continue
        toca |= marcar(S[i], ok, fecha, dia)
        if ok and S[i]['revisada'] < S[i]['comprobada']:
            avisos.append(f'la ficha de «{S[i]["nombre"]}» ha cambiado después de validarla: vuelve a salir sin revisar')
    if toca:
        cambios.append((BASE / 'series.json', C))
    for i, (ok, fecha, _) in A['edicion'].items():
        ruta = EDICIONES / f'{i}.json'
        x = leer(ruta) if re.fullmatch(r'20\d\d-\d\d-\d\d', i) else None
        if not x:
            avisos.append(f'no hay edición del «{i}»')
        elif marcar(x, ok, fecha, dia):
            cambios.append((ruta, {k: x[k] for k in ['dia', 'hecha', 'revisada'] if k in x} | {k: v for k, v in x.items() if k not in ('dia', 'hecha', 'revisada')}))
    E, B = leer(BASE / 'encuestas.json'), leer(BASE / 'biblioteca.json')
    e = {**E, 'encuestas': fichas(A, 'encuesta', 'id', E['encuestas']), 'archivos': fichas(A, 'archivo', 'id', E['archivos'])}
    b = {**B, 'obras': fichas(A, 'obra', 'clave', B['obras'])}
    cambios += [(BASE / f'{n}.json', y) for n, x, y in (('encuestas', E, e), ('biblioteca', B, b)) if x != y]
    val = sum(ok for t in A.values() for ok, *_ in t.values())
    n = {k: max(len(v) - 1, 0) for k, v in publico.items()}
    return cambios, f'De la hoja salen {n["Registro"]} artículos, {n["Informes"]} informes, {n["Contradicciones"]} contradicciones, {n["Matriz"]} filas de la matriz y {n["Calendario"]} del calendario. Aprobado en {WEB}: {val}. En cola, {cola["total"]} fichas.', avisos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rutas', nargs='+', help='ficheros con las respuestas del conector, o la carpeta donde están')
    ap.add_argument('--ensayo', action='store_true', help='no escribe nada')
    a = ap.parse_args()
    try:
        cambios, resumen, avisos = aplicar(leer_pestanas(a.rutas), str(hoy()))
    except Alto as x:
        sys.exit(f'No se cambia nada: {x}.')
    for ruta, datos in cambios:
        if not a.ensayo:
            guardar(ruta, datos)
    print(resumen, *(f'AVISO: {x}.' for x in avisos), ('Cambiaría ' if a.ensayo else 'Escrito ') + ', '.join(str(r.relative_to(RAIZ)) for r, _ in cambios) + '.', sep='\n')


if __name__ == '__main__':
    main()
