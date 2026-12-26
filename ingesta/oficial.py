"""El dato oficial del día: una infografía por jornada, dibujada a partir de las tablas de Eurostat y del CIS.

Las frases son plantillas y las cifras salen de datos/base/*.json: aquí no interviene ningún modelo de lenguaje.
Cada día de la semana tiene su asunto y, dentro de él, las fichas se suceden sin repetirse hasta agotarlas.
"""
import datetime as dt

from comun import RAIZ, leer

BASE = RAIZ / 'datos' / 'base'
INICIO = dt.date(2026, 12, 1)


def n1(v, d=0):
    return f'{v:.{d}f}'.replace('.', ',')


def fichas():
    P, E, O = (leer(BASE / f'{x}.json') for x in ('personas', 'empresas', 'opinion'))
    p26 = lambda g, i, u=0: P['v'].get(g, {}).get(i, [None] * 8)[2 * u + 1]
    p25 = lambda g, i, u=0: P['v'].get(g, {}).get(i, [None] * 8)[2 * u]
    fp = {'unidad': '%', 'fuente': 'Eurostat, tabla isoc_ai_iaiu', 'url': P['url'], 'donde': 'actualizada el ' + fecha(P['actualizada'])}
    lp = 'Cuenta a las personas de 16 a 74 años, salvo que se indique otra edad, que dicen haber usado herramientas de IA generativa en los tres meses anteriores a la encuesta. No mide cuánto ni para qué la usan. No se puede comparar con encuestas que preguntan por «alguna vez».'
    fe = {'unidad': '%', 'fuente': 'Eurostat', 'donde': 'actualizada el ' + fecha(E['actualizada'])}
    le = 'Cuenta empresas de 10 o más empleados, sin el sector financiero, el agrario ni el minero, que usan al menos una de ocho tecnologías de IA. Una empresa grande y una pequeña pesan lo mismo. No mide cuánta IA usan ni si la usa toda la plantilla.'
    url = lambda t: E['url'] + t
    TOT = 'C10-T951_X_L'
    F = {k: [] for k in range(7)}

    def ficha(dia, clave, ambitos, **g):
        F[dia].append({'clave': clave, 'ambitos': ambitos, 'g': {k: v for k, v in g.items() if v is not None}})

    # lunes: quién la usa en España y en la UE, por grupos de población
    frases = {
        'Edad': lambda a, b: f'La edad marca la distancia: usa IA generativa el {n1(a[1])}% de quienes tienen {a[0]} y el {n1(b[1])}% de quienes tienen {b[0]}',
        'Sexo': lambda a, b: 'Mujeres y hombres usan la IA generativa casi por igual' if abs(a[1] - b[1]) < 3 else f'{a[0]}, {n1(a[1])}%; {b[0].lower()}, {n1(b[1])}%: la distancia en el uso de IA generativa',
        'Estudios': lambda a, b: f'Con estudios altos usa IA generativa el {n1(a[1])}%; con estudios bajos, el {n1(b[1])}%',
        'Situación': lambda a, b: f'Entre estudiantes usa IA generativa el {n1(a[1])}%; entre personas jubiladas o inactivas, el {n1(b[1])}%',
        'Ocupación': lambda a, b: f'En los trabajos no manuales usa IA generativa el {n1(a[1])}%; en los manuales, el {n1(b[1])}%',
        'Lugar de residencia': lambda a, b: f'En las ciudades usa IA generativa el {n1(a[1])}%; en las zonas rurales, el {n1(b[1])}%',
        'País de nacimiento': lambda a, b: 'Haber nacido en otro país apenas cambia el uso de IA generativa' if a[1] - b[1] < 3 else f'{a[0]} usan más la IA generativa que las {b[0].lower()}',
        'Limitación en la vida diaria': lambda a, b: f'Sin limitaciones en la vida diaria usa IA generativa el {n1(a[1])}%; con una limitación grave, el {n1(b[1])}%'}
    for geo, sitio in (('ES', 'España'), ('EU27_2020', 'UE-27')):
        for nombre, l in P['grupos'][1:9]:
            filas = [(t, p26(geo, i), p25(geo, i)) for i, t in l if p26(geo, i) is not None]
            orden = sorted(filas, key=lambda x: -x[1])
            a, b = orden[0], orden[-1]
            dos = all(x[2] is not None for x in filas)
            ficha(0, f'personas:{geo}:{nombre}', [2, 7] if nombre in ('Edad', 'Sexo', 'Limitación en la vida diaria') else [2, 5] if nombre == 'Estudios' else [1, 2] if nombre in ('Situación', 'Ocupación') else [2, 11],
                  forma='pares' if dos else 'barras', titulo=frases[nombre](a, b), sub=f'{sitio}. Personas que usaron IA generativa en los tres meses anteriores' + ('' if dos else ', 2026'),
                  series=['2025', '2026'] if dos else None, datos=[{'n': t, 'a': y, 'b': x} if dos else {'n': t, 'v': x, **({'d': 1} if t == a[0] else {})} for t, x, y in filas], leer=lp, **fp)
    # martes: una comunidad autónoma
    for g, nombre, _ in E['CCAA']:
        v = E['reg'][g][TOT]['ANY']
        if g in ('ES63', 'ES64') or v is None:
            continue
        es, ue = E['serie']['ES']['GE10'][4], E['serie']['EU27_2020']['GE10'][4]
        en = {'ES53': 'En Illes Balears', 'ES30': 'En la Comunidad de Madrid', 'ES52': 'En la Comunitat Valenciana', 'ES62': 'En la Región de Murcia', 'ES22': 'En Navarra', 'ES21': 'En el País Vasco', 'ES23': 'En La Rioja'}.get(g, 'En ' + nombre)
        tec = sorted(((E['reg'][g][TOT][k], t) for k, t in E['TEC'] if E['reg'][g][TOT][k] is not None), reverse=True)
        ficha(1, f'comunidad:{g}', [1, 2], forma='barras', titulo=f'{en} usa IA el {n1(v, 1)}% de las empresas', sub='Empresas de 10 o más empleados, 2026', datos=[{'n': nombre, 'v': v, 'd': 1}, {'n': 'España', 'v': es}, {'n': 'UE-27', 'v': ue}] + [{'n': f'{nombre}: {t[0].lower() + t[1:]}', 'v': x} for x, t in tec[:2]],
              leer=le + ' La muestra regional es más pequeña que la nacional, así que las diferencias cortas entre comunidades pueden deberse al azar.', url=url('isoc_r_e_aitn'), **{**fe, 'fuente': 'Eurostat, tabla isoc_r_e_aitn'})
    # miércoles: qué opina la población en España
    tit = {'sentimiento': 'La incertidumbre es el sentimiento que más despierta la IA, por delante de la preocupación', 'trabajo': 'El 56% cree que la IA traerá más perjuicios que beneficios al mercado de trabajo', 'salud': 'Dos de cada tres esperan de la IA más beneficios que perjuicios en medicina y salud',
           'operacion': 'Una de cada tres personas no estaría nada a gusto si la operase un robot', 'desigualdad': 'El 72% cree que la IA puede hacer el mundo más desigual', 'derechos': 'El 51% ve en la IA más perjuicios que beneficios para la protección de los derechos',
           'inteligencia': 'El 50% cree que la IA nunca será tan inteligente como una persona; el 47% discrepa', 'avisar': 'El 93% quiere que las empresas avisen cuando una IA sustituye a una persona'}
    fo = {'unidad': '%', 'fuente': 'CIS, estudio 3495, «Inteligencia artificial»', 'url': O['url'], 'donde': 'cálculo propio con los microdatos'}
    lo = f'Pregunta hecha a {n1(O["base"]).replace("3880", "3.880")} personas de 18 años o más que conocían alguna herramienta de IA, del {O["campo"].replace(" a ", " al ", 1)}. Lo que falta hasta cien no sabe o no contesta. Es una opinión de aquel momento, no una previsión.'
    grupos = {'sexo': ('m', 'h'), 'edad': ('e1', 'e2', 'e3', 'e4'), 'estudios': ('s1', 's2', 's3'), 'uso': ('u1', 'u0')}
    rot = dict(O['grupos'])
    clave_op = {'sentimiento': 0, 'trabajo': 2, 'salud': 0, 'desigualdad': 0, 'derechos': 2, 'inteligencia': 0, 'avisar': 0, 'operacion': 0}
    for q in O['preguntas']:
        r = q['r']
        if q.get('escala'):
            ficha(2, f'opinion:{q["id"]}', q['ords'], forma='columnas', titulo=tit[q['id']], sub='España. De 1, nada a gusto, a 10, muy a gusto', datos=[{'n': o, 'v': v, **({'d': 1} if o == '1' else {})} for o, v in zip(q['o'], r['total']['p'])], leer=lo, **fo)
        else:
            ficha(2, f'opinion:{q["id"]}', q['ords'], forma='barras' if len(q['o']) > 4 else 'apilada', titulo=tit[q['id']], sub='España. ' + q['t'], leer=lo, **fo,
                  **({'datos': [{'n': o, 'v': v, **({'d': 1} if i == 0 else {})} for i, (o, v) in enumerate(zip(q['o'], r['total']['p']))]} if len(q['o']) > 4 else {'opciones': q['o'], 'filas': [{'v': r['total']['p']}], 'destaca': clave_op[q['id']]}))
    # jueves: un país frente a España
    es = p26('ES', 'IND_TOTAL')
    for g, nombre in P['paises']:
        v = p26(g, 'IND_TOTAL')
        if g in ('ES', 'EU27_2020') or v is None:
            continue
        en = {'NL': 'En los Países Bajos'}.get(g, 'En ' + nombre)
        cola = ', más que en España' if v - es >= 1 else ', menos que en España' if es - v >= 1 else ', casi lo mismo que en España'
        ficha(3, f'pais:{g}', [2, 11], forma='barras', titulo=f'{en} usa IA generativa el {n1(v)}% de la población{cola}', sub='Personas que usaron IA generativa en los tres meses anteriores, 2026', datos=[{'n': nombre, 'v': v, 'd': 1}, {'n': 'España', 'v': es}, {'n': 'UE-27', 'v': p26('EU27_2020', 'IND_TOTAL')}], leer=lp, **fp)
    # viernes: para qué y con qué la usan las empresas
    S, a = E['serie'], [str(x) for x in E['anios']]
    ficha(4, 'empresas:serie', [1, 2], forma='linea', titulo=f'En España usa IA el {n1(S["ES"]["GE10"][4])}% de las empresas; en 2025 era el {n1(S["ES"]["GE10"][3])}%', sub='Empresas de 10 o más empleados', x=a, series=[{'n': 'España', 'v': S['ES']['GE10'], 'd': 1}, {'n': 'UE-27', 'v': S['EU27_2020']['GE10']}], leer=le + ' Hasta 2024 la encuesta preguntaba por siete: la de crear imágenes, vídeo o audio se añadió en 2025.', url=url('isoc_e_aits'), **{**fe, 'fuente': 'Eurostat, tabla isoc_e_aits'})
    ficha(4, 'empresas:tamano', [1, 2], forma='pares', titulo=f'El {n1(S["ES"]["GE250"][4])}% de las empresas grandes de España usa IA; de las pequeñas, el {n1(S["ES"]["10-49"][4])}%', sub='Por número de empleados, 2026', series=['España', 'UE-27'], datos=[{'n': t, 'a': S['ES'][z][4], 'b': S['EU27_2020'][z][4]} for z, t in E['tamanos'][1:]], leer=le, url=url('isoc_e_aits'), **{**fe, 'fuente': 'Eurostat, tabla isoc_e_aits'})
    ultimo = lambda d, l: sorted(((d['ES'][k][4], d['EU27_2020'][k][4], t) for k, t in l if d['ES'][k][4] is not None), reverse=True)
    t = ultimo(E['tec'], E['TEC'])
    ficha(4, 'empresas:tecnologias', [1], forma='pares', titulo=f'{t[0][2]} y {t[1][2][0].lower() + t[1][2][1:]}: lo que más hacen con IA las empresas en España', sub='Empresas que usan cada tecnología, 2026', series=['España', 'UE-27'], datos=[{'n': x[2], 'a': x[0], 'b': x[1]} for x in t], leer=le + ' Una empresa puede usar varias tecnologías.', url=url('isoc_e_aits'), **{**fe, 'fuente': 'Eurostat, tabla isoc_e_aits'})
    t = ultimo(E['fin'], E['FIN'])
    ficha(4, 'empresas:fines', [1], forma='pares', titulo=f'En España, las empresas usan la IA sobre todo para {t[0][2][0].lower() + t[0][2][1:]}', sub='Porcentaje sobre las empresas que ya usan IA, 2026', series=['España', 'UE-27'], datos=[{'n': x[2], 'a': x[0], 'b': x[1]} for x in t], leer='El total son las empresas que ya usan IA, no todas las empresas. Una empresa puede señalar varios fines.', url=url('isoc_e_aips'), **{**fe, 'fuente': 'Eurostat, tabla isoc_e_aips'})
    t = ultimo(E['bar'], E['BAR'])
    ficha(4, 'empresas:barreras', [1, 12], forma='pares', titulo=f'En España, la falta de conocimientos frena al {n1(dict((x[2], x[0]) for x in t)["Falta de conocimientos"])}% de las empresas que pensaron en usar IA', sub='Porcentaje sobre las empresas que lo consideraron y no la usan, 2026', series=['España', 'UE-27'], datos=[{'n': x[2], 'a': x[0], 'b': x[1]} for x in t],
          leer='El total son las empresas que se plantearon usar IA y no la usan, una parte pequeña del conjunto. Una empresa puede señalar varios motivos.', url=url('isoc_e_airnus'), **{**fe, 'fuente': 'Eurostat, tabla isoc_e_airnus'})
    t = sorted(((E['sec']['ES'][s][4], n) for s, n in E['SEC'][1:] if E['sec']['ES'][s][4] is not None), reverse=True)
    ficha(4, 'empresas:sectores', [1, 2], forma='barras', titulo=f'Del {n1(t[0][0])}% en {t[0][1][0].lower() + t[0][1][1:]} al {n1(t[-1][0])}% en {t[-1][1][0].lower() + t[-1][1][1:]}: el uso de IA depende del sector', sub='España. Empresas de 10 o más empleados que usan IA, 2026', datos=[{'n': n, 'v': v, **({'d': 1} if i == 0 else {})} for i, (v, n) in enumerate(t)], leer=le, url=url('isoc_e_aitn'), **{**fe, 'fuente': 'Eurostat, tabla isoc_e_aitn'})
    for u, (_, t) in list(enumerate(P['usos']))[1:]:
        nom = {'Fines privados': 'para asuntos privados', 'Trabajo': 'en el trabajo', 'Educación formal': 'para estudiar'}[t]
        ficha(4, f'personas:uso:{t}', {'Trabajo': [1], 'Educación formal': [5]}.get(t, [11]), forma='pares', titulo=f'El {n1(p26("ES", "IND_TOTAL", u))}% de la población en España usa IA generativa {nom}', sub='Personas de 16 a 74 años, uso en los tres meses anteriores', series=['2025', '2026'], datos=[{'n': n, 'a': p25(g, 'IND_TOTAL', u), 'b': p26(g, 'IND_TOTAL', u)} for g, n in (('ES', 'España'), ('EU27_2020', 'UE-27'), ('PT', 'Portugal'), ('FR', 'Francia'), ('IT', 'Italia'), ('DE', 'Alemania')) if p26(g, 'IND_TOTAL', u) is not None and p25(g, 'IND_TOTAL', u) is not None], leer=lp, **fp)
    # sábado: las empresas de otro país
    es = S['ES']['GE10'][4]
    for g, nombre in E['paises']:
        v = S[g].get('GE10', [None] * 5)[4]
        if g in ('ES', 'EU27_2020') or v is None:
            continue
        ant = S[g]['GE10'][3]
        en = {'NL': 'En los Países Bajos'}.get(g, 'En ' + nombre)
        ficha(5, f'empresas:{g}', [1, 2], forma='barras', titulo=f'{en} usa IA el {n1(v)}% de las empresas' + (f'; un año antes, el {n1(ant)}%' if ant is not None else ''), sub='Empresas de 10 o más empleados, 2026', datos=[{'n': nombre, 'v': v, 'd': 1}, {'n': 'España', 'v': es}, {'n': 'UE-27', 'v': S['EU27_2020']['GE10'][4]}],
              leer=le + (' Ese país avisa de una ruptura en su serie: compara los años con cuidado.' if E['marcas'].get(g) else ''), url=url('isoc_e_aits'), **{**fe, 'fuente': 'Eurostat, tabla isoc_e_aits'})
    # domingo: la opinión, por grupos
    for nombre, ids in grupos.items():
        for q in O['preguntas']:
            if q.get('escala') or len(q['o']) > 4:
                continue
            c = clave_op[q['id']]
            suma = (lambda g: q['r'][g]['p'][0] + q['r'][g]['p'][1]) if len(q['o']) == 4 else (lambda g: q['r'][g]['p'][c])
            l = sorted(ids, key=suma)
            a, b = l[-1], l[0]
            que = {'trabajo': 've más perjuicios que beneficios de la IA para el trabajo', 'salud': 'espera de la IA más beneficios que perjuicios para la salud', 'desigualdad': 'cree que la IA puede hacer el mundo más desigual', 'derechos': 've más perjuicios que beneficios para los derechos', 'inteligencia': 'cree que la IA nunca será tan inteligente como una persona', 'avisar': 'quiere que se avise cuando una IA sustituye a una persona'}[q['id']]
            quien = {'m': 'de las mujeres', 'h': 'de los hombres', 'e1': 'de quienes tienen de 18 a 34 años', 'e2': 'de quienes tienen de 35 a 49 años', 'e3': 'de quienes tienen de 50 a 64 años', 'e4': 'de quienes tienen 65 años o más', 's1': 'de quienes tienen hasta secundaria obligatoria', 's2': 'de quienes tienen bachillerato o FP', 's3': 'de quienes tienen estudios superiores', 'u1': 'de quienes han usado alguna herramienta', 'u0': 'de quienes no han usado ninguna'}
            if suma(a) - suma(b) < 4:
                continue
            ficha(6, f'opinion:{q["id"]}:{nombre}', q['ords'], forma='apilada', titulo=f'El {n1(suma(a))}% {quien[a]} {que}; {quien[b]}, el {n1(suma(b))}%', sub='España. ' + q['t'], opciones=q['o'], filas=[{'n': rot[g], 'v': q['r'][g]['p']} for g in ids], destaca=c, leer=lo + ' Al dividir la muestra en grupos, el margen de error crece.', **fo)
    return F


def fecha(iso):
    m = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
    a, b, c = iso.split('-')
    return f'{int(c)} de {m[int(b) - 1]} de {a}'


def del_dia(dia, banco=None):
    """La ficha que toca: el día de la semana fija el asunto y el número de semana, la ficha."""
    F = banco or fichas()
    l = F[dia.weekday()]
    semana = (dia - INICIO).days // 7
    paso = next(p for p in (7, 5, 3, 1) if len(l) % p or len(l) == 1 or p == 1)  # salta por la lista para que no salgan seguidas las parecidas
    return l[semana * paso % len(l)]


if __name__ == '__main__':
    F = fichas()
    print({k: len(v) for k, v in F.items()}, sum(len(v) for v in F.values()), 'fichas')
    for i in range(28):
        d = INICIO + dt.timedelta(i)
        x = del_dia(d, F)
        print(d, x['g']['forma'], '|', x['g']['titulo'])
