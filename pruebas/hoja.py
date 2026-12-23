#!/usr/bin/env python3
"""Pruebas del paso de la hoja a la web, sin conexión: solo sale lo validado y, si algo no cuadra, no se escribe nada.

  python3 pruebas/hoja.py
"""
import json
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'ingesta'))
import hoja as H  # noqa: E402

fallos = []
DIA = '2027-03-01'


def es(que, visto, esperado):
    if visto != esperado:
        fallos.append(f'{que}: se esperaba {esperado!r} y sale {visto!r}')


def ficha(titulo, estado, validacion, n=19):
    f = [''] * n
    f[2], f[8], f[15], f[16] = titulo, titulo.lower(), estado, validacion
    return f


REG = ['Entrega (lunes)', 'Fecha de publicación', 'Tipo', 'Fuente', 'Referencia APA 7', 'DOI', 'URL', 'Ideas principales', 'Clave de duplicado', 'Estatus', 'Órdenes sociales', 'Escala', 'Tipo de emisor', 'Estatuto epistémico', 'Idioma y acceso', 'Estado web', 'Validación']
INF = ['Fecha de detección', 'Fecha de publicación', 'Título exacto', 'Institución', 'Referencia APA 7', 'DOI o identificador', 'URL', 'Hallazgos clave', 'Clave de duplicado', 'Metodología y limitaciones', 'Órdenes sociales', 'Escala', 'Tipo de emisor', 'Estatuto epistémico', 'Idioma y acceso', 'Estado web', 'Validación', 'Relación con fichas previas', 'Tipo de registro']
MAT = ['Orden social', 'Mundial: nivel', 'Cambio propuesto', 'Estado']


def hoja_de_prueba(**cambios):
    t = {'Registro': [REG, ficha('A1', 'Pendiente de validar', '', 17), ficha('A2', 'Pendiente de validar', 'Validado', 17), ficha('A3', 'Descartado: fuera de alcance', 'Validado', 17)],
         'Informes': [INF, ficha('I1', 'Semilla, por reverificar', 'Rechazado'), ficha('I2', 'Pendiente de validar', 'Destacado')],
         'Contradicciones': [['Fecha de detección', 'Indicador', 'Estado web', 'Validación'], ['', 'x', '', ''], ['', 'y', '', 'validado']],
         'Matriz': [MAT, ['1', 'Alta', 'nota interna', 'Pendiente'], ['2', 'Baja', 'otra nota', 'Validado']],
         'Calendario': [['Serie', 'Estado'], ['s', 'Propuesta 2026-12-23'], ['r', 'Confirmado'], ['t', 'Validado 2027-01-10. Propuesta 2026-12-23: nota interna']],
         'Fuentes': [['Nombre', 'Tipo', 'Estado de verificación'], ['f', 'x', 'Verificado 2026-11-22; nota interna'], ['g', 'Propuesta', '']],
         'Fuentes_informes': [['Institución', 'Escala', 'Estado', 'Clase'], ['i', 'UE', 'nota interna', ''], ['j', 'UE', 'Propuesta 2026-12-23', '']]}
    return {**t, **cambios}


def lee(tabs, trocear=False):
    """Escribe las respuestas como las guarda el conector y las vuelve a leer."""
    with tempfile.TemporaryDirectory() as d:
        for i, (n, v) in enumerate(tabs.items()):
            trozos = [(1, v[:2]), (3, v[2:])] if trocear and len(v) > 2 else [(1, v)]
            for a, w in trozos:
                r = {'range': f"'{n}'!A{a}:Z{a + 50}" if '_' in n else f'{n}!A{a}:Z{a + 50}', 'majorDimension': 'ROWS', 'values': w}
                Path(d, f'{i}-{a}.json').write_text(json.dumps(r if i % 2 else {'content': [{'type': 'text', 'text': json.dumps(r, ensure_ascii=False)}]}, ensure_ascii=False), encoding='utf-8')
        return H.leer_pestanas([d])


def para(que, f):
    try:
        f()
        fallos.append(f'{que}: tenía que pararse')
    except H.Alto:
        pass


# 1. Solo sale lo validado, y sin las notas de trabajo
T = lee(hoja_de_prueba(), trocear=True)
es('las lecturas a trozos se unen', len(T['Registro']), 4)
P = H.contenido(T)
es('artículos', [f[2] for f in P['Registro'][1:]], ['A2'])
es('informes', [f[2] for f in P['Informes'][1:]], ['I2'])
es('contradicciones', len(P['Contradicciones']) - 1, 1)
es('la matriz sale sin los cambios propuestos', P['Matriz'], [['Orden social', 'Mundial: nivel', 'Estado'], ['2', 'Baja', 'Validado']])
es('calendario, sin las notas del estado', P['Calendario'][1:], [['r', 'Confirmado'], ['t', 'Validado']])
es('fuentes sin propuestas ni notas', P['Fuentes'][1:], [['f', 'x', 'Verificado 2026-11-22']])
es('instituciones sin notas internas', P['Fuentes_informes'], [['Institución', 'Escala', 'Clase'], ['i', 'UE', '']])

# 1 ter. Lo que la ficha declara sin comprobar no se publica
NV = '[NO VERIFICABLE EN BÚSQUEDA - REVISAR MANUALMENTE]'
for que, t, campo, sale in (('sin marca no se toca', 'Uno. Dos.', '', ('Uno. Dos.', 0)), ('la frase entera', f'El 20% la usa. En EE. UU. sube al 73% {NV}. Baja en Asia.', '', ('El 20% la usa. Baja en Asia.', 1)),
                             ('un trozo del paréntesis', f'Encuesta (muestra al azar; n exacto {NV}). Fin.', '', ('Encuesta (muestra al azar). Fin.', 1)), ('el paréntesis', f'Naciones Unidas (39 expertos {NV})', '', ('Naciones Unidas', 1)),
                             ('el acceso', f'Inglés; acceso {NV} (OpenAlex lo marca como cerrado)', 'Idioma y acceso', ('Inglés', 1)), ('sin fuente', 'Baja un 38%. Otra versión da 39,8% [SIN FUENTE VERIFICADA].', '', ('Baja un 38%.', 1)), ('nada queda', f'{NV} Hallazgos por extraer.', '', ('', 1))):
    es('marcas: ' + que, H.sin_marcas(t, campo), sale)
f = ficha('I3', '', 'Validado')
f[7] = f'Dato bueno. Cifras y páginas: {NV}.'
es('la marca no sale en la web', H.contenido(lee(hoja_de_prueba(Informes=[INF, f])))['Informes'][1][7], 'Dato bueno.')
f = ficha('I4', 'Semilla, por reverificar', 'Validado')
f += [''] * (19 - len(f))
f[17], g = 'Semilla de la Cartografía, reverificada 2026-12-23. La ficha daba otra cifra.', ficha('I5', 'Pendiente de validar', 'Validado')
g += [''] * (19 - len(g))
g[17] = 'Nueva edición de I4'
g[9] = '(a + c) Índice compuesto. Lo firman dos organismos.'
es('el recorrido interno de una ficha no sale', [(x[15], x[17], x[9]) for x in H.contenido(lee(hoja_de_prueba(Informes=[INF, f, g])))['Informes'][1:]], [('', '', f[9]), ('', 'Nueva edición de I4', 'Índice compuesto. Lo firman dos organismos.')])

# 1 bis. Las dos pestañas de libros
LIB = ['Fecha de detección', 'Fecha de publicación', 'Clase', 'Título exacto', 'Autoría o edición', 'Editorial', 'Colección', 'Referencia APA 7', 'DOI', 'ISBN-13', 'URL', 'De qué trata', 'Clave de duplicado', 'Rigor', 'Evidencia', 'Órdenes sociales', 'Escala', 'Tipo de emisor', 'Estatuto epistémico', 'Idioma y acceso', 'Relación con el Proyecto', 'Estado web', 'Validación']
libro = lambda isbn, validacion, web='Pendiente de validar': [''] * 3 + ['Libro ' + isbn] + [''] * 5 + [isbn] + [''] * 11 + [web, validacion]
L = {'Libros': [LIB, libro('111', ''), libro('222', 'Validado'), libro('333', 'Rechazado'), libro('444', '', 'Descartado: fuera de alcance')],
     'Fuentes_libros': [['Colección', 'Editorial', 'Estado'], ['Una', 'X', 'Propuesta 2027-01-02'], ['Dos', 'X', 'Activa, me gusta'], ['Tres', 'X', 'Rechazada'], ['Cuatro', 'X', 'Activa 2027-02-03']]}
T = lee(hoja_de_prueba(**L))
P = H.contenido(T, DIA, [['Colección', 'Editorial', 'Estado'], ['Dos', 'X', 'Activa 2027-01-20']])
es('libros validados', [f[9] for f in P['Libros'][1:]], ['222'])
es('colecciones activas, sin notas y con la fecha en que se vieron', [(f[0], f[2]) for f in P['Fuentes_libros'][1:]], [('Dos', 'Activa 2027-01-20'), ('Cuatro', 'Activa 2027-02-03')])
K = {'comprobado': DIA, 'colecciones': [{'nombre': n} for n in ('Una', 'Dos', 'Tres')], 'obras': [{'isbn': [i]} for i in ('111', '222', '333', '444')]}
es('lo rechazado sale del catálogo, y solo eso', H.rechazados(T, K), {'comprobado': DIA, 'colecciones': [{'nombre': 'Una'}, {'nombre': 'Dos'}], 'obras': [{'isbn': ['111']}, {'isbn': ['222']}]})
es('sin las pestañas no cambia nada', H.rechazados(lee(hoja_de_prueba()), K), K)
para('un libro con la cabecera cambiada', lambda: lee(hoja_de_prueba(Libros=[LIB[:-1]])))

# 2. Ante la duda, no se publica nada
para('falta una pestaña', lambda: lee({k: v for k, v in hoja_de_prueba().items() if k != 'Matriz'}))
para('cabecera cambiada', lambda: lee(hoja_de_prueba(Registro=[REG[:-1], ficha('A', '', '', 17)])))
para('correo electrónico en una fila validada', lambda: H.contenido(lee(hoja_de_prueba(Informes=[INF, ficha('escribe a alguien@ejemplo.org', '', 'Validado')]))))
es('un correo en una fila sin validar no estorba', len(H.contenido(lee(hoja_de_prueba(Informes=[INF, ficha('alguien@ejemplo.org', '', '')])))['Informes']), 1)

# 3. La pestaña Validación_web
CAB = ['Tipo', 'ID', 'Nombre', 'Enlace', 'Validación', 'Fecha', 'Datos']
enc = {'id': 'e1', 'n': 'Encuesta', 'pub': False, 'nueva': True}
W = [CAB, ['Revista', "'2748-5625", '', '', 'Validado', "'2027-01-11", ''], ['Serie', 'pstw', '', '', 'Validado', '2027-01-10', ''], ['Serie', 'aiid', '', '', '', '', ''], ['Encuesta', 'e1', '', '', 'Validado', '', json.dumps(enc)], ['Encuesta', 'e2', '', '', 'Rechazado', '', '{}'], ['Edición', '2026-12-22', '', '', 'Validado', '', '']]
A = H.aprobados(lee(hoja_de_prueba(**{H.WEB: W})))
es('aprobaciones por tipo', {t: {i: x[0] for i, x in v.items()} for t, v in A.items() if v}, {'serie': {'pstw': True, 'aiid': False}, 'revista': {'2748-5625': True}, 'encuesta': {'e1': True, 'e2': False}, 'edicion': {'2026-12-22': True}})
es('una encuesta aprobada entra sin los campos de trabajo', H.fichas(A, 'encuesta', 'id', [{'id': 'fija'}, {'id': 'vieja', 'via': 'hoja'}]), [{'id': 'fija'}, {'id': 'e1', 'n': 'Encuesta', 'via': 'hoja'}])
para('tipo desconocido', lambda: H.aprobados(lee(hoja_de_prueba(**{H.WEB: [CAB, ['Libro', 'x', '', '', 'Validado', '', '']]}))))
para('datos de otra ficha', lambda: H.fichas({'encuesta': {'e9': (True, '', json.dumps(enc))}}, 'encuesta', 'id', []))
d = {}
es('se marca con la fecha de la hoja', (H.marcar(d, True, '2027-01-10', DIA), d), (True, {'revisada': '2027-01-10'}))
es('sin cambios no se vuelve a escribir', H.marcar(d, True, '2027-01-10', DIA), False)
es('sin fecha en la hoja vale la que ya había', (H.marcar(d, True, '', DIA), d['revisada']), (False, '2027-01-10'))
es('si se quita la aprobación, se quita la marca', (H.marcar(d, False, '', DIA), d), (True, {}))
cambios, resumen, avisos = H.aplicar(lee(hoja_de_prueba(**{H.WEB: W})) | {}, DIA) if not H.leer(H.SALIDA) else ([(H.SALIDA, {})], '', [])
es('lo primero que cambia es lo validado', cambios[0][0].name, 'validado.json')

if fallos:
    print('\n'.join('FALLO ' + x for x in fallos))
    sys.exit(1)
print('Hoja: solo sale lo validado y, ante la duda, no se escribe nada.')
