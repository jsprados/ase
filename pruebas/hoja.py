#!/usr/bin/env python3
"""Pruebas del paso de la hoja a la web, sin conexión: qué sale validado, qué sale sin revisar y, si algo no cuadra, nada.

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

# 1 quinquies. De la relación con otras fichas sale lo que une dos obras; de un libro, sus garantías. Los recados se quedan en la hoja
sale = lambda cab, c, t: H.publica(cab, cab.index(c), t)
for t, queda in (('Complementa A (CEPAL, 2026).', 'Complementa A (CEPAL, 2026).'), ('Toca la laguna de España en el orden 9 (obras y pagos). Sin fichas previas relacionadas.', ''), ('Sin fichas previas de la casa; complementa A (CEPAL, 2026).', 'Complementa A (CEPAL, 2026).'),
                 ('Edición anual; la de 2025 no tiene ficha. Divergencia con B (OIT; NASK) anotada en Contradicciones.', 'Edición anual. Divergencia con B (OIT; NASK).'), ('Primera encuesta en el orden 9; no mide ingresos.', ''), ('Primera fila de C. La web la vigila desde 2026-12-23.', ''),
                 ('Misma institución que D (informe de 2025; sin ficha).', 'Misma institución que D (informe de 2025).'), ('Relacionada con un estudio de la Universidad de La Laguna.', 'Relacionada con un estudio de la Universidad de La Laguna.')):
    es('relación: ' + t, (sale(INF, 'Relación con fichas previas', t), sale(INF, 'Relación con fichas previas', queda)), (queda, queda))
for t, queda in (('Objeto: https://e.org/1 | Marca R1: la colección declara doble ciego | Rigor: https://e.org/2 | Registros: https://e.org/3 ; https://e.org/4 | Otros ISBN: 978', 'la colección declara doble ciego'), ('editorial académica', 'editorial académica'), ('Vista en https://e.org/5', '')):
    es('garantías: ' + t[:40], sale(LIB, 'Evidencia', t), queda)
es('qué hueco llena un libro no sale', sale(LIB, 'Relación con el Proyecto', 'NUEVA. Refuerza el orden 7, que tenía dos libros'), '')

# 1 quater. Lo que sale con «Sin revisar»: pasa el cotejo con el texto de hoy, y no es ensayo, ni pide una decisión, ni es una semilla sin releer
def art(titulo, **c):
    f = [''] * len(REG)
    for k, v in {'Tipo': 'Revista', 'Fuente': 'Revista X (fuera de la lista de fuentes)', 'Referencia APA 7': f'Uno, A. (2026). {titulo}. Revista X, 3. [Volumen y páginas: no disponible en Crossref/OpenAlex]. https://doi.org/10.1/x', 'Ideas principales': f'Idea de {titulo}. Existe versión previa en arXiv 1.2 no registrada.',
                 'Clave de duplicado': titulo.lower(), 'Estatus': '[VERIFICADO] nota', 'Tipo de emisor': 'Sin afiliación visible', 'Estado web': 'Pendiente de validar', **c}.items():
        f[REG.index(k)] = v
    return f


def cotejada(f, res='Pasa', h=None):
    return ['Registro', "'" + f[8], '', res, '', '', DIA, "'" + (h or H.huella(f))]


def salen(filas, cotejo, antes=(), releidas=(), **otras):
    t = lee(hoja_de_prueba(Registro=[REG] + filas, **({H.COTEJO: [['Pestaña', 'Clave', 'Título', 'Resultado', 'Qué cuadra', 'Qué falta', 'Fecha', 'Huella']] + cotejo} if cotejo is not None else {}), **otras))
    v, hu, quedan, avisos = H.libres(t, antes, releidas)
    return [f[8] for f in v['Registro'][1:]], dict(quedan), len(avisos), v, hu


N, E, S, P1, D2 = art('Nueva'), art('Ensayo', Tipo='Análisis/Ensayo'), art('Semilla', **{'Estado web': 'Semilla, por reverificar'}), art('Dudosa', **{'Ideas principales': 'Es una presentación: valorar si se admite.'}), art('Descartada', **{'Estado web': 'Descartado: fuera de alcance'})
V, R, M = art('Validada', Validación='Validado'), art('Rechazada', Validación='Rechazado'), art('Correo', **{'Ideas principales': 'Escribe a uno@ejemplo.org'})
todas = [N, E, S, P1, D2, V, R, M]
r = salen(todas, [cotejada(f) for f in todas])
es('sale la que pasa y nadie ha decidido', r[:3], (['nueva'], {'son ensayo o periodismo': 1, 'son semillas sin releer': 1, 'piden una decisión': 1}, 1))
es('sale limpia y con su etiqueta', [r[3]['Registro'][1][REG.index(c)] for c in ('Fuente', 'Referencia APA 7', 'Ideas principales', 'Estatus', 'Tipo de emisor', 'Estado web', 'Validación')], ['Revista X', 'Uno, A. (2026). Nueva. Revista X, 3. https://doi.org/10.1/x', 'Idea de Nueva.', '', '', '', 'Sin revisar'])
es('una semilla releída sale', salen([S], [cotejada(S)], releidas=[H.huella(S)])[0], ['semilla'])
es('si no pasa o ha cambiado después, no sale', [salen([N], [cotejada(N, 'Falta algo')])[0], salen([N], [cotejada(N, h='00000000')])[0], salen([N], [])[0]], [[], [], []])
es('vale la última línea del cotejo', [salen([N], [cotejada(N), cotejada(N, 'Falta algo')])[0], salen([N], [cotejada(N, 'Falta algo'), cotejada(N)])[0]], [[], ['nueva']])
es('sin la pestaña del cotejo sigue lo que salía, si no ha cambiado', [salen([N, art('Otra')], None, [H.huella(N)])[0], salen([N], None)[0]], [['nueva'], []])

# 2. Ante la duda, no se publica nada
para('falta una pestaña', lambda: lee({k: v for k, v in hoja_de_prueba().items() if k != 'Matriz'}))
para('cabecera cambiada', lambda: lee(hoja_de_prueba(Registro=[REG[:-1], ficha('A', '', '', 17)])))
para('correo electrónico en una fila validada', lambda: H.contenido(lee(hoja_de_prueba(Informes=[INF, ficha('escribe a alguien@ejemplo.org', '', 'Validado')]))))
es('un correo en una fila sin validar no estorba', len(H.contenido(lee(hoja_de_prueba(Informes=[INF, ficha('alguien@ejemplo.org', '', '')])))['Informes']), 1)

# 3. La pestaña Validación_web
CAB = ['Tipo', 'ID', 'Nombre', 'Enlace', 'Validación', 'Fecha', 'Datos']
enc = {'id': 'e1', 'n': 'Encuesta', 'pub': False, 'nueva': True}
W = [CAB, ['Revista', "'2748-5625", '', '', 'Validado', "'2027-01-11", ''], ['Serie', 'pstw', '', '', 'Validado', '2027-01-10', ''], ['Serie', 'aiid', '', '', '', '', ''], ['Encuesta', 'e1', '', '', 'Validado', '', json.dumps(enc)], ['Encuesta', 'e2', '', '', 'Rechazado', '', '{}'], ['Edición', '2026-12-22', '', '', 'Validado', '', ''], ['Reseña', '0a52f4cae9', '', '', 'Validado', "'2027-01-09", '']]
A = H.aprobados(lee(hoja_de_prueba(**{H.WEB: W})))
es('aprobaciones por tipo', {t: {i: x[0] for i, x in v.items()} for t, v in A.items() if v}, {'serie': {'pstw': True, 'aiid': False}, 'revista': {'2748-5625': True}, 'encuesta': {'e1': True, 'e2': False}, 'edicion': {'2026-12-22': True}, 'resena': {'0a52f4cae9': True}})
es('una encuesta aprobada entra sin los campos de trabajo', H.fichas(A, 'encuesta', 'id', [{'id': 'fija'}, {'id': 'vieja', 'via': 'hoja'}], DIA), [{'id': 'fija'}, {'id': 'e1', 'n': 'Encuesta', 'revisada': DIA, 'via': 'hoja'}])
l = H.fichas(A, 'encuesta', 'id', [{'id': 'e2', 'n': 'La rechaza'}, {'id': 'e1', 'n': 'Sin revisar'}, {'id': 'e3', 'n': 'Se quita', 'revisada': DIA}], DIA)
es('la que ya salía cambia de sello, la rechazada se va y la que pierde la aprobación vuelve a «Sin revisar»', l, [{'id': 'e1', 'n': 'Encuesta', 'revisada': DIA}, {'id': 'e3', 'n': 'Se quita'}])
es('sin cambios se queda igual', H.fichas(A, 'encuesta', 'id', l, '2027-05-05'), l)
para('tipo desconocido', lambda: H.aprobados(lee(hoja_de_prueba(**{H.WEB: [CAB, ['Libro', 'x', '', '', 'Validado', '', '']]}))))
para('datos de otra ficha', lambda: H.fichas({'encuesta': {'e9': (True, '', json.dumps(enc), False)}}, 'encuesta', 'id', []))
d = {}
es('se marca con la fecha de la hoja', (H.marcar(d, True, '2027-01-10', DIA), d), (True, {'revisada': '2027-01-10'}))
es('sin cambios no se vuelve a escribir', H.marcar(d, True, '2027-01-10', DIA), False)
es('sin fecha en la hoja vale la que ya había', (H.marcar(d, True, '', DIA), d['revisada']), (False, '2027-01-10'))
es('si se quita la aprobación, se quita la marca', (H.marcar(d, False, '', DIA), d), (True, {}))
ed = lambda **k: {'dia': '2027-01-01', 'hecha': '2027-01-01', 'piezas': [], **k}
es('el sello de una edición sale de la hoja', H.sellar({'2027-01-01': (True, '2027-01-10')}, {'2027-01-01': ed()}, DIA), ({'2027-01-01': '2027-01-10'}, {'2027-01-01': ed(revisada='2027-01-10')}, []))
es('un sello que la hoja no respalda se quita y se avisa', H.sellar({}, {'2027-01-01': ed(revisada='2027-01-01')}, DIA), ({}, {'2027-01-01': ed()}, ['la edición del 2027-01-01 llevaba el sello de la dirección y en la hoja no consta: se quita']))
es('sin sello y sin fila no se escribe nada', H.sellar({}, {'2027-01-01': ed()}, DIA), ({}, {}, []))
es('una fila sin edición se avisa', H.sellar({'2027-01-02': (True, '')}, {}, DIA)[2], ['no hay edición del «2027-01-02»'])
r = lambda i, **k: {'id': i, 'titular': 'T ' + i, **k}
dos = lambda **k: {'2027-01-01': ed(piezas=[r('a', **k), r('b')])}
es('el sello de una reseña no toca a las demás de su edición', H.sellar_resenas({'a': (True, '2027-01-10')}, dos(), DIA), ({'a': '2027-01-10'}, dos(revisada='2027-01-10'), []))
es('una reseña sellada sin que la hoja lo diga pierde el sello, y se avisa', H.sellar_resenas({}, dos(revisada='2027-01-10'), DIA), ({}, dos(), ['la reseña a llevaba el sello de la dirección y en la hoja no consta: se quita']))
es('si se corrige después de validarla, vuelve a salir sin revisar', H.sellar_resenas({'a': (True, '2027-01-10')}, dos(revisada='2027-01-10'), DIA, {'a': '2027-01-11'}), ({}, dos(), ['la reseña «T a» se ha corregido después de validarla: vuelve a salir sin revisar']))
es('y si se valida otra vez, recupera el sello', H.sellar_resenas({'a': (True, '2027-01-11')}, dos(), DIA, {'a': '2027-01-11'})[0], {'a': '2027-01-11'})
es('sin cambios no se vuelve a escribir la edición', H.sellar_resenas({'a': (True, '2027-01-10')}, dos(revisada='2027-01-10'), DIA)[1], {})
es('una fila de una reseña que no existe se avisa', H.sellar_resenas({'z': (True, '')}, dos(), DIA)[2], ['no hay ninguna reseña «z»'])
cambios, resumen, avisos = H.aplicar(lee(hoja_de_prueba(**{H.WEB: W})) | {}, DIA) if not H.leer(H.SALIDA) else ([(H.SALIDA, {})], '', [])
es('lo primero que cambia es lo validado y, después, lo que sale sin revisar', [c[0].name for c in cambios[:2]], ['validado.json', 'sin_revisar.json'] if len(cambios) > 1 else ['validado.json'])

if fallos:
    print('\n'.join('FALLO ' + x for x in fallos))
    sys.exit(1)
print('Hoja: sale lo validado y, con su etiqueta, lo que pasa el cotejo; ante la duda, no se escribe nada.')
