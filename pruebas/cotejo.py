#!/usr/bin/env python3
"""Pruebas del cotejo de fichas, sin conexión: qué cuenta como cifra encontrada, qué documento vale y qué fichas tocan.

  python3 pruebas/cotejo.py
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'ingesta'))
import cotejo as C  # noqa: E402

fallos = []


def es(que, visto, esperado):
    if visto != esperado:
        fallos.append(f'{que}: se esperaba {esperado!r} y sale {visto!r}')


# 1. La huella es la misma cuenta que hace la mesa de redacción: si cambia, todas las fichas parecerían nuevas
es('huella', C.huella(['Uno', 'dós', '', None] + ['x'] * 9), C.huella(['Uno', 'dós', '', '', 'x', 'x', 'x', 'x', 'x']))
es('huella, valor fijo', C.huella(['a', 'b']), 'e394f1ae')
es('la validación no cambia la huella', C.huella(['a'] * 9 + ['', 'Validado']), C.huella(['a'] * 9))

# 2. Cifras: cuáles se buscan y cuáles se dan por encontradas
es('cifras de un resumen', C.cifras('En 2026 la usa el 69% (pp. 7-10), 1.065 personas entre el 7 de enero y el 10 de febrero (sec. 2.1), 2024-2025, 3 veces más.'), ['69', '1.065'])
T = 'The share rose to 31,30% in 2025. Of 43,463,120,000 records, $61.5 billion.7 came from 1 065 users, and .606 of variance. In 175 cases and 20.5%.'
es('formas de una misma cifra', C.faltan(['31,3', '43.463', '61.500', '1.065', '0,606', '175', '20,5'], T), [])
es('una cifra no vale como parte de otra', C.faltan(['75', '5', '46', '1.06'], T), ['75', '5', '46', '1.06'])

# 3. El documento enlazado tiene que ser ese y no otra edición de la serie
P = 'Índice Latinoamericano de Inteligencia\nArtificial (ILIA) 2025. Publicado en 2026'
es('otra edición no vale', C.seguido('Índice Latinoamericano de Inteligencia Artificial (ILIA) 2026', P), False)
es('la misma sí', C.seguido('Índice Latinoamericano de Inteligencia Artificial (ILIA) 2025: Resumen', P), True)
es('fecha entera', C.fecha_en('2026-09-29', 'Press release, September 29, 2026'), 2)
es('solo el mes', C.fecha_en('2026-09-29', 'Septiembre de 2026'), 1)
es('solo el año', C.fecha_en('2026-09-29', 'Informe 2026'), 0)

# 4. Qué fichas tocan
CAB = ['Fecha de detección', 'Fecha de publicación', 'Título exacto', 'Institución', 'Referencia APA 7', 'DOI o identificador', 'URL', 'Hallazgos clave', 'Clave de duplicado', 'Metodología', 'Órdenes', 'Escala', 'Tipo de emisor', 'Estatuto', 'Idioma', 'Estado web', 'Validación']
f = lambda n, web='Pendiente de validar', val='', h='': ['', '', n, '', '', '', '', h, n.lower(), '', '', '', '', '', '', web, val]
A, B, S, D = f('A'), f('B'), f('S', 'Semilla, por reverificar'), f('D', 'Pendiente de validar', '', 'Hallazgos por extraer; figuran mezclados en la fila 4.')
tabs = {'Informes': [CAB, A, B, S, D, f('V', val='Validado'), f('X', 'Descartado: fuera de alcance')], C.PESTANA: [C.CAB, ['Informes', 'a', 'A', 'Pasa', '', '', '2027-01-01', C.huella(A)], ['Informes', "'b", 'B', 'Pasa', '', '', '2027-01-01', '00000000']]}
P = list(C.pendientes(tabs))
es('las nuevas y las que han cambiado', [(x[1], x[5]) for x in P], [(3, 'B'), (4, 'S'), (5, 'D')])
es('la semilla mezclada sabe con qué fila', [x[6] for x in P], [(), ['5'], ()])
red = lambda dia, porque: {'Informes': [CAB, A], C.PESTANA: [C.CAB, ['Informes', 'a', 'A', 'Sin comprobar', '', porque, dia, C.huella(A)]]}
E = 'el enlace no se ha podido abrir (%s de www.ejemplo.org)'
es('un fallo pasajero se repite a la semana', [len(list(C.pendientes(red(d, E % n), '2027-01-10'))) for d, n in (('2027-01-02', 502), ('2027-01-08', 502), ('2027-01-02', 403))], [1, 0, 0])
es('sin la pestaña Validación_web no se añade nada', C.sin_fila({}), [])
todas = C.sin_fila({C.WEB: [['Tipo', 'ID', 'Nombre', 'Enlace', 'Validación', 'Fecha', 'Datos']]})
es('faltan todas las series y revistas', {x[0] for x in todas}, {'Serie', 'Revista'})
es('la que ya tiene fila no se repite', len(C.sin_fila({C.WEB: [['Tipo', 'ID'], [todas[0][0], todas[0][1]]]})), len(todas) - 1)
es('se añaden sin validar', {(x[4], x[5], x[6]) for x in todas}, {('', '', '')})

if fallos:
    print(*fallos, sep='\n')
    sys.exit(f'{len(fallos)} fallos')
print('Cotejo: las cifras, los documentos y las fichas que tocan se reconocen bien.')
