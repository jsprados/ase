#!/usr/bin/env python3
"""Lleva a la web las fichas de la hoja de trabajo: lo que la dirección ha validado y, con «Sin revisar», lo que pasa el cotejo.

La hoja es privada y este repositorio es público: aquí solo entra lo que sale en la web. La tarea diaria lee cada pestaña con
el conector de Google Sheets, guarda la respuesta en un fichero y llama a este programa con esos ficheros o con su carpeta:

  python3 ingesta/hoja.py /ruta/lecturas              # aplica las reglas y escribe los ficheros de datos/hoja/
  python3 ingesta/hoja.py --ensayo /ruta/lecturas     # dice qué saldría, sin escribir nada

Hace cinco cosas:
  1. Filtra las pestañas de contenido con las reglas de construir.py, que son las del Apps Script. Va a validado.json.
  2. Aparta los artículos e informes sin decidir que pasan el cotejo tal como están hoy. Van a sin_revisar.json y salen con
     esa etiqueta hasta que la dirección los valida o los rechaza. La función libres() dice cuáles se quedan en la hoja.
  3. Aplica la pestaña «Validación_web»: lo que la dirección aprueba y no es una fila de las otras. Tipos: Serie, Revista
     (su ID es el ISSN), Edición (su ID es la fecha), Reseña (su ID es el del final de su dirección), Encuesta, Archivo y
     Obra. Los tres últimos traen en «Datos» lo que se publica.
  4. Quita del catálogo de libros lo que la dirección ha rechazado en «Libros» o en «Fuentes_libros».
  5. Anota en datos/cola.json cuántas fichas hay en la hoja.
Si falta una pestaña, si viene cortada o si algo no cuadra, sale con error y no escribe nada: la web sigue como estaba. Las
dos de libros y la del cotejo pueden faltar: entonces se avisa y se queda lo que había de ellas.
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

from comun import EDICIONES, RAIZ, guardar, hoy, leer, norm

sys.path.insert(0, str(RAIZ))
from construir import LIBRE, PESTANAS, celda, col, publica, segunda_barrera, sin_marcas  # noqa: E402,F401

WEB, COTEJO = 'Validación_web', 'Comprobación'
PUEDEN_FALTAR = (WEB, COTEJO, 'Libros', 'Fuentes_libros')
CABECERAS = {'Registro': ['Referencia APA', 'Clave de duplicado', 'Validación', 'Estado web'], 'Informes': ['Título exacto', 'Clave de duplicado', 'Validación', 'Estado web'], 'Contradicciones': ['Indicador', 'Validación'],
             'Matriz': ['Orden social', 'Estado', 'Cambio propuesto'], 'Calendario': ['Serie', 'Estado'], 'Fuentes': [], 'Fuentes_informes': ['Institución', 'Estado'],
             'Libros': ['Título exacto', 'ISBN-13', 'Validación', 'Estado web'], 'Fuentes_libros': ['Colección', 'Estado'], WEB: ['Tipo', 'ID', 'Validación', 'Fecha', 'Datos'],
             COTEJO: ['Pestaña', 'Clave', 'Resultado', 'Huella']}
CORREO = re.compile(r'[\w.+-]+@[\w-]+\.\w{2,}')
BASE, SALIDA = RAIZ / 'datos' / 'base', RAIZ / 'datos' / 'hoja' / 'validado.json'
SIN_REVISAR = SALIDA.with_name('sin_revisar.json')
RELEIDAS = SALIDA.with_name('semillas_releidas.json')  # huellas de las semillas que se han vuelto a leer con su documento delante
PIDE_DECISION = re.compile(r'valorar si se admite|conviene una revisi[oó]n humana|pendiente de decisi[oó]n', re.I)
INTERNOS = ('pub', 'conf', 'nota', 'alta', 'nueva', 'rel', 'radar')  # campos de trabajo que no se publican


class Alto(Exception):
    """Algo no cuadra: no se escribe nada."""


def huella(fila):
    """La misma cuenta que hace la mesa de redacción (FNV-1a) sobre las columnas A a I: si cambian, hay que volver a mirar."""
    n = 0x811c9dc5
    for b in '|'.join(str(c or '') for c in (list(fila) + [''] * 9)[:9]).encode('utf-8'):
        n = ((n ^ b) * 0x01000193) & 0xffffffff
    return f'{n:08x}'


def titulo_de(ref):
    m = re.search(r'\(\d{4}[^)]*\)\.\s+([\s\S]*)$', ref)
    return re.split(r'(?<=[.?!])\s+(?=[A-ZÁÉ])', m[1])[0].rstrip('.') if m else ref[:160]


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
            if nombre in PUEDEN_FALTAR:
                continue
            raise Alto(f'no se ha leído la pestaña {nombre}')
        if not tabs[nombre] or any(col(tabs[nombre][0], c) < 0 for c in cabs):
            raise Alto(f'{nombre}: no está la cabecera que se esperaba, con {", ".join(cabs) or "algún dato"}')
    return tabs


def contar(tabs):
    return {n: sum(any(c.strip() for c in f) for f in tabs[n][1:]) for n in PESTANAS if n in tabs}


def contenido(tabs, dia='', antes=()):
    """Lo publicable de las pestañas de contenido, sin las notas de trabajo."""
    limpio, _ = segunda_barrera({n: tabs[n] for n in PESTANAS if n in tabs})
    v = limpio['Fuentes_informes']
    i = col(v[0], 'Estado', True)
    limpio['Fuentes_informes'] = [[c for k, c in enumerate(f) if k != i] for f in v]
    v = limpio['Fuentes']
    i = col(v[0], 'Estado de verificación') if v else -1
    if i >= 0:  # «Verificado 2026-11-22; 0 publicaciones indexadas…»: la nota se queda en la hoja
        limpio['Fuentes'] = [v[0]] + [[c.split(';')[0].strip() if k == i else c for k, c in enumerate(f)] for f in v[1:]]
    v = limpio['Fuentes_libros']
    if v:  # de una colección aprobada sale «Activa» y la fecha: la de la hoja o la del primer día en que se vio
        i, fecha = col(v[0], 'Estado', True), lambda c: (re.search(r'20\d\d-\d\d-\d\d', str(c)) or [''])[0]
        ya = {f[0]: fecha(f[i]) for f in antes[1:] if i < len(f)}
        limpio['Fuentes_libros'] = [v[0]] + [f[:i] + [f'Activa {fecha(f[i]) or ya.get(f[0]) or dia}'.strip()] + f[i + 1:] for f in v[1:]]
    for n, v in limpio.items():
        for f in v:
            if CORREO.search(' '.join(f)):
                raise Alto(f'{n}: hay un correo electrónico en «{f[0][:60]}». No se publica nada hasta quitarlo')
    return limpio


def libres(tabs, antes=(), releidas=()):
    """Los artículos e informes sin decidir que salen con «Sin revisar»: pasan el cotejo con el texto que tienen hoy.

    Se quedan en la hoja, a la espera de la dirección: el ensayo y el periodismo, que la web no recoge por su cuenta; las
    fichas que en su propio texto piden una decisión; y las semillas, salvo las que se han releído con su documento, porque
    el cotejo ve si una cifra está, no si significa lo que dice la frase. Devuelve las filas ya limpias, sus huellas, cuántas
    se quedan y por qué, y los avisos. Sin la pestaña del cotejo vale lo que salía antes, si no ha cambiado."""
    sin = lambda t: str(t).strip().lstrip("'")
    vistas = {(celda(f, 0), sin(celda(f, 1))): (celda(f, 3), sin(celda(f, 7))) for f in tabs.get(COTEJO, [[]])[1:]}  # si una sale dos veces, vale la última
    salen, huellas, quedan, avisos = {}, [], collections.Counter(), []
    for n in ('Registro', 'Informes'):
        cab, filas = tabs[n][0], []
        iv, iw, ik, it = col(cab, 'Validación', True), col(cab, 'Estado web'), col(cab, 'Clave de duplicado'), col(cab, 'Tipo de registro') if n == 'Informes' else col(cab, 'Tipo', True)
        for f in tabs[n][1:]:
            f = list(f) + [''] * (len(cab) - len(f))
            web = norm(f[iw])
            if not any(c.strip() for c in f) or f[iv].strip() or web.startswith(('descartado', 'duplicado')):
                continue
            clave, h = f[ik].strip() or celda(f, col(cab, 'Título')) or titulo_de(celda(f, col(cab, 'Referencia APA'))), huella(f)
            if h not in antes if COTEJO not in tabs else vistas.get((n, clave)) != ('Pasa', h):
                quedan['no pasan el cotejo'] += 1
            elif norm(celda(f, it)).startswith(('analisis', 'ensayo')):
                quedan['son ensayo o periodismo'] += 1
            elif PIDE_DECISION.search(' '.join(f)):
                quedan['piden una decisión'] += 1
            elif web.startswith('semilla') and h not in releidas:
                quedan['son semillas sin releer'] += 1
            elif CORREO.search(' '.join(f)):
                avisos.append(f'{n}: no sale «{clave[:60]}», que trae un correo electrónico')
            else:
                huellas.append(h)
                filas.append([LIBRE if i == iv else publica(cab, i, c, True) for i, c in enumerate(f)])
        salen[n] = [cab] + filas
    return salen, sorted(huellas), quedan, avisos


def aprobados(tabs):
    """Las filas de Validación_web, por tipo: {tipo: {id: (validada, fecha, datos, rechazada)}}. Si un ID se repite, vale la última."""
    out = {t: {} for t in ('serie', 'revista', 'edicion', 'resena', 'encuesta', 'archivo', 'obra')}
    if WEB not in tabs:
        return out
    cab = tabs[WEB][0]
    it, ii, iv, ih, idt = (col(cab, c) for c in ('Tipo', 'ID', 'Validación', 'Fecha', 'Datos'))
    for f in tabs[WEB][1:]:
        t, i = norm(celda(f, it)), celda(f, ii).strip().lstrip("'")
        if not i:
            continue
        if t not in out:
            raise Alto(f'{WEB}: tipo desconocido, «{celda(f, it)}»')
        fecha = celda(f, ih).strip().lstrip("'")
        out[t][i] = (norm(celda(f, iv)).startswith(('validado', 'destacado')), fecha if re.fullmatch(r'20\d\d-\d\d-\d\d', fecha) else '', celda(f, idt).strip(), norm(celda(f, iv)).startswith('rechazad'))
    return out


def rechazados(tabs, C):
    """El catálogo de libros sin lo que la dirección ha rechazado. En la hoja sigue constando; aquí no se anota."""
    no = lambda t: norm(t).startswith(('rechazad', 'descartad', 'duplicad', 'baja'))
    malos = {'Libros': set(), 'Fuentes_libros': set()}
    for n, clave, cols in (('Libros', 'ISBN-13', ('Validación', 'Estado web')), ('Fuentes_libros', 'Colección', ('Estado',))):
        if n in tabs:
            cab = tabs[n][0]
            malos[n] = {norm(celda(f, col(cab, clave))) for f in tabs[n][1:] if any(no(celda(f, col(cab, c))) for c in cols)} - {''}
    return {**C, 'colecciones': [c for c in C['colecciones'] if norm(c['nombre']) not in malos['Fuentes_libros']], 'obras': [o for o in C['obras'] if not malos['Libros'] & set(o['isbn'])]}


def marcar(d, validada, fecha, dia):
    """Pone o quita «revisada». Si la hoja no dice la fecha, vale la primera vez que se vio."""
    antes = d.get('revisada')
    if validada:
        d['revisada'] = fecha or antes or dia
    else:
        d.pop('revisada', None)
    return d.get('revisada') != antes


def fichas(A, tipo, clave, lista, dia=''):
    """Lleva a un catálogo lo que la dirección ha decidido: lo aprobado sustituye a la ficha que hubiera y lo rechazado sale. Las
    encuestas y los archivos aprobados llevan «revisada»; los que nadie ha decidido se quedan como estaban, «Sin revisar»."""
    def aprobada(i, fecha, datos, antes):
        try:
            x = json.loads(datos)
        except ValueError:
            raise Alto(f'{WEB}: los datos de «{i}» no se pueden leer') from None
        if not isinstance(x, dict) or str(x.get(clave)) != i:
            raise Alto(f'{WEB}: los datos de «{i}» son de otra ficha')
        if CORREO.search(datos):
            raise Alto(f'{WEB}: hay un correo electrónico en los datos de «{i}»')
        x = {k: v for k, v in x.items() if k not in INTERNOS and k not in ('via', 'revisada')}
        if tipo == 'obra':  # la biblioteca es el fondo de la dirección: no lleva sello
            return {**x, 'via': 'hoja'}
        return {**x, 'revisada': fecha or antes.get('revisada') or dia, **({} if antes and antes.get('via') != 'hoja' else {'via': 'hoja'})}
    out, vistas = [], set()
    for x in lista:
        i = x.get(clave)
        ok, fecha, datos, no = A[tipo].get(i, (False, '', '', False))
        vistas.add(i)
        if ok:
            out.append(aprobada(i, fecha, datos, x))
        elif not no and x.get('via') != 'hoja':  # lo que solo estaba porque se aprobó en la hoja se va con la aprobación
            out.append({k: v for k, v in x.items() if k != 'revisada'})
    return out + [aprobada(i, fecha, datos, {}) for i, (ok, fecha, datos, _) in A[tipo].items() if ok and i not in vistas]


def sellar(A, ediciones, dia):
    """Las ediciones validadas, según la hoja, y las que hay que volver a escribir. Un sello que la hoja no respalda se quita: puede haberlo
    puesto por error quien redacta la edición. pruebas/comprobar.py no publica una edición con un sello que no conste aquí."""
    consta, cambian, avisos = {}, {}, [f'no hay edición del «{i}»' for i in A if not ediciones.get(i)]
    for i, x in ediciones.items():
        ok, fecha, *_ = A.get(i) or (False, '')
        if x.get('revisada') and i not in A:
            avisos.append(f'la edición del {i} llevaba el sello de la dirección y en la hoja no consta: se quita')
        if marcar(x, ok, fecha, dia):
            cambian[i] = {k: x[k] for k in ['dia', 'hecha', 'revisada'] if k in x} | {k: v for k, v in x.items() if k not in ('dia', 'hecha', 'revisada')}
        if ok:
            consta[i] = x['revisada']
    return consta, cambian, avisos


def sellar_resenas(A, ediciones, dia, corregidas=None):
    """Lo mismo, reseña a reseña: {id: fecha} de las validadas y las ediciones que hay que volver a escribir. El sello dice que la dirección
    ha leído ese texto: si se corrige después, la reseña vuelve a salir sin revisar hasta que se valide otra vez, con la fecha nueva."""
    consta, cambian, avisos, estan = {}, {}, [], {r.get('id') for x in ediciones.values() for r in x.get('piezas') or []}
    avisos += [f'no hay ninguna reseña «{i}»' for i in A if i not in estan]
    for d, x in ediciones.items():
        toca = False
        for r in x.get('piezas') or []:
            i = r['id']
            ok, fecha, *_ = A.get(i) or (False, '')
            if ok and (fecha or r.get('revisada') or dia) < (corregidas or {}).get(i, ''):
                ok = False
                avisos.append(f'la reseña «{r["titular"]}» se ha corregido después de validarla: vuelve a salir sin revisar')
            if r.get('revisada') and i not in A:
                avisos.append(f'la reseña {i} llevaba el sello de la dirección y en la hoja no consta: se quita')
            toca |= marcar(r, ok, fecha, dia)
            if ok:
                consta[i] = r['revisada']
        if toca:
            cambian[d] = x
    return consta, cambian, avisos


def aplicar(tabs, dia):
    """Calcula todo antes de escribir nada. Devuelve [(ruta, datos), …] y el resumen."""
    cambios, avisos = [], []
    antes = leer(SALIDA, {})
    ya = {'filas': {}, 'tabs': {}, **antes}
    publico, filas = contenido(tabs, dia, ya['tabs'].get('Fuentes_libros') or ()), contar(tabs)
    for n in ('Libros', 'Fuentes_libros'):
        if n not in tabs:
            avisos.append(f'no se ha leído la pestaña {n}: se queda lo que había de ella')
            publico[n], filas[n] = ya['tabs'].get(n) or [], ya['filas'].get(n, 0)
    for n, k in (antes.get('filas') or {}).items():
        if filas.get(n, 0) < .9 * k:
            raise Alto(f'{n}: llegan {filas.get(n, 0)} filas y antes había {k}. Parece una lectura incompleta')
    salida = {'leida': dia, 'filas': filas, 'ediciones': antes.get('ediciones') or {}, 'resenas': antes.get('resenas') or {}, 'tabs': publico}
    cambios.append((SALIDA, salida))
    ayer = leer(SIN_REVISAR, {})
    if COTEJO in tabs and len(tabs[COTEJO]) < .9 * ayer.get('cotejadas', 0):
        raise Alto(f'{COTEJO}: llegan {len(tabs[COTEJO])} filas y antes había {ayer["cotejadas"]}. Parece una lectura incompleta')
    if COTEJO not in tabs:
        avisos.append(f'no se ha leído la pestaña {COTEJO}: siguen saliendo las fichas sin revisar que no han cambiado')
    salen, huellas, quedan, malas = libres(tabs, ayer.get('huellas') or (), leer(RELEIDAS, []))
    avisos += malas
    cambios.append((SIN_REVISAR, {'leida': dia, 'cotejadas': len(tabs[COTEJO]) if COTEJO in tabs else ayer.get('cotejadas', 0), 'huellas': huellas, 'tabs': salen}))
    cola, esperan = {'total': 0, 'leida': dia}, 0
    for n in ('Registro', 'Informes', 'Libros'):
        if n not in tabs:
            cola['total'] += filas[n]
            continue
        iw = col(tabs[n][0], 'Estado web')
        iv, vivas = col(tabs[n][0], 'Validación', True), [f for f in tabs[n][1:] if any(c.strip() for c in f) and not norm(celda(f, iw)).startswith(('descartado', 'duplicado'))]
        cola['total'], esperan = cola['total'] + len(vivas), esperan + sum(not celda(f, iv).strip() for f in vivas)
    cambios.append((RAIZ / 'datos' / 'cola.json', cola))
    A = aprobados(tabs)
    C = leer(BASE / 'series.json')
    S = {s['id']: s for s in C['series'] + C['contexto']}
    toca = False
    for i, (ok, fecha, *_) in A['serie'].items():
        if i not in S:
            avisos.append(f'la serie «{i}» no existe')
            continue
        toca |= marcar(S[i], ok, fecha, dia)
        if ok and S[i]['revisada'] < S[i]['comprobada']:
            avisos.append(f'la ficha de «{S[i]["nombre"]}» ha cambiado después de validarla: vuelve a salir sin revisar')
    if toca:
        cambios.append((BASE / 'series.json', C))
    V = leer(BASE / 'revistas.json')
    R = {r['issn']: r for r in V['revistas']}
    toca = False
    for i, (ok, fecha, *_) in A['revista'].items():
        if i not in R:
            avisos.append(f'la revista «{i}» no está en la lista')
            continue
        toca |= marcar(R[i], ok, fecha, dia)
        if ok and R[i]['revisada'] < R[i].get('comprobada', ''):
            avisos.append(f'la ficha de la revista «{i}» ha cambiado después de validarla: vuelve a salir sin revisar')
    if toca:
        cambios.append((BASE / 'revistas.json', V))
    if WEB in tabs:
        todas, corregidas = {f.stem: leer(f) for f in sorted(EDICIONES.glob('*.json'))}, {}
        for x in leer(RAIZ / 'datos' / 'correcciones.json', []):
            if x.get('id'):
                corregidas[x['id']] = max(x['fecha'], corregidas.get(x['id'], ''))
        salida['ediciones'], nuevas, mas = sellar(A['edicion'], todas, dia)
        salida['resenas'], sueltas, otros = sellar_resenas(A['resena'], {**todas, **nuevas}, dia, corregidas)
        cambios += [(EDICIONES / f'{i}.json', x) for i, x in {**nuevas, **sueltas}.items()]
        avisos += mas + otros
    E, B = leer(BASE / 'encuestas.json'), leer(BASE / 'biblioteca.json')
    e = {**E, 'encuestas': fichas(A, 'encuesta', 'id', E['encuestas'], dia), 'archivos': fichas(A, 'archivo', 'id', E['archivos'], dia)}
    b = {**B, 'obras': fichas(A, 'obra', 'clave', B['obras'])}
    cambios += [(BASE / f'{n}.json', y) for n, x, y in (('encuestas', E, e), ('biblioteca', B, b)) if x != y]
    K = leer(BASE / 'colecciones.json')
    k2 = rechazados(tabs, K)
    if k2 != K:
        cambios.append((BASE / 'colecciones.json', k2))
        avisos.append(f'salen del catálogo de libros {len(K["obras"]) - len(k2["obras"])} libros y {len(K["colecciones"]) - len(k2["colecciones"])} colecciones que la dirección ha rechazado')
    val = sum(ok for t in A.values() for ok, *_ in t.values())
    n = {k: max(len(v) - 1, 0) for k, v in publico.items()}
    return cambios, f'De la hoja salen {n["Registro"]} artículos, {n["Informes"]} informes, {n["Libros"]} libros, {n["Fuentes_libros"]} colecciones, {n["Contradicciones"]} contradicciones, {n["Matriz"]} filas de la matriz y {n["Calendario"]} del calendario. Aprobado en {WEB}: {val}. Esperan decisión {esperan} de las {cola["total"]} fichas de la hoja.\nCon «{LIBRE}» salen {len(salen["Registro"]) - 1} artículos y {len(salen["Informes"]) - 1} informes; {len(set(huellas) - set(ayer.get("huellas") or ()))} no estaban ayer. Se quedan en la hoja: {", ".join(f"{v} {k}" for k, v in quedan.items()) or "ninguno"}.', avisos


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
