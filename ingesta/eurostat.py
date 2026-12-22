"""Estadística oficial de Eurostat: vuelve a leer las tablas que usan los instrumentos y rehace sus ficheros.

  python3 ingesta/eurostat.py            # solo descarga si alguna tabla ha cambiado
  python3 ingesta/eurostat.py --todo     # descarga siempre

Los años son fijos: cuando Eurostat añada uno nuevo, el programa lo avisa y no lo mezcla, porque los textos de los
instrumentos hablan de años concretos.
"""
import collections
import json
import re
import sys

from comun import RAIZ, ahora_iso, guardar, hoy, leer, pedir, pedir_json

BASE = RAIZ / 'datos' / 'base'
API = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'
TOTAL = 'C10-T951_X_L'
PAIS = {
    'EU27_2020': 'UE-27', 'BE': 'Bélgica', 'BG': 'Bulgaria', 'CZ': 'Chequia', 'DK': 'Dinamarca', 'DE': 'Alemania', 'EE': 'Estonia',
    'IE': 'Irlanda', 'EL': 'Grecia', 'ES': 'España', 'FR': 'Francia', 'HR': 'Croacia', 'IT': 'Italia', 'CY': 'Chipre',
    'LV': 'Letonia', 'LT': 'Lituania', 'LU': 'Luxemburgo', 'HU': 'Hungría', 'MT': 'Malta', 'NL': 'Países Bajos', 'AT': 'Austria',
    'PL': 'Polonia', 'PT': 'Portugal', 'RO': 'Rumanía', 'SI': 'Eslovenia', 'SK': 'Eslovaquia', 'FI': 'Finlandia', 'SE': 'Suecia',
    'IS': 'Islandia', 'NO': 'Noruega', 'CH': 'Suiza', 'ME': 'Montenegro', 'MK': 'Macedonia del Norte', 'AL': 'Albania', 'RS': 'Serbia',
    'TR': 'Turquía', 'BA': 'Bosnia y Herzegovina', 'XK': 'Kosovo', 'MD': 'Moldavia', 'UA': 'Ucrania', 'EA': 'Zona del euro',
}
GRUPOS = [
    ('Todas', [('IND_TOTAL', 'Todas las personas, 16 a 74 años')]),
    ('Edad', [('Y16_24', '16 a 24 años'), ('Y25_34', '25 a 34 años'), ('Y35_44', '35 a 44 años'), ('Y45_54', '45 a 54 años'), ('Y55_64', '55 a 64 años'), ('Y65_74', '65 a 74 años'), ('Y75_89', '75 a 89 años')]),
    ('Sexo', [('F_Y16_74', 'Mujeres'), ('M_Y16_74', 'Hombres')]),
    ('Estudios', [('I0_2', 'Estudios bajos'), ('I3_4', 'Estudios medios'), ('I5_8', 'Estudios altos')]),
    ('Situación', [('STUD', 'Estudiantes'), ('SAL_SELF_FAM', 'Personas ocupadas'), ('UNE', 'Personas en paro'), ('RETIR_OTHER', 'Jubiladas o inactivas, sin estudiantes')]),
    ('Ocupación', [('ISCO0_5', 'Trabajo no manual'), ('ISCO6_9', 'Trabajo manual')]),
    ('Lugar de residencia', [('IND_DEG1', 'Ciudades'), ('IND_DEG2', 'Localidades intermedias'), ('IND_DEG3', 'Zonas rurales')]),
    ('País de nacimiento', [('CB_NAT', 'Nacidas en el país'), ('CB_FOR', 'Nacidas en otro país'), ('CB_EXT_EU', 'Nacidas fuera de la UE')]),
    ('Limitación en la vida diaria', [('DIS_NONE', 'Sin limitación'), ('DIS_LTD', 'Limitación no grave'), ('DIS_SEV', 'Limitación grave')]),
    ('Edad y sexo', [('F_Y16_24', 'Mujeres, 16 a 24'), ('M_Y16_24', 'Hombres, 16 a 24'), ('F_Y25_34', 'Mujeres, 25 a 34'), ('M_Y25_34', 'Hombres, 25 a 34'), ('F_Y35_44', 'Mujeres, 35 a 44'), ('M_Y35_44', 'Hombres, 35 a 44'), ('F_Y45_54', 'Mujeres, 45 a 54'), ('M_Y45_54', 'Hombres, 45 a 54'), ('F_Y55_64', 'Mujeres, 55 a 64'), ('M_Y55_64', 'Hombres, 55 a 64'), ('F_Y65_74', 'Mujeres, 65 a 74'), ('M_Y65_74', 'Hombres, 65 a 74')]),
    ('Edad y estudios', [('Y16_24LO', '16 a 24, estudios bajos'), ('Y16_24ME', '16 a 24, estudios medios'), ('Y16_24HI', '16 a 24, estudios altos'), ('Y25_54LO', '25 a 54, estudios bajos'), ('Y25_54ME', '25 a 54, estudios medios'), ('Y25_54HI', '25 a 54, estudios altos'), ('Y55_74LO', '55 a 74, estudios bajos'), ('Y55_74ME', '55 a 74, estudios medios'), ('Y55_74HI', '55 a 74, estudios altos')]),
]
TEC = [
    ('TM', 'Analizar textos'),
    ('ASR', 'Reconocer el habla'),
    ('NLG', 'Generar texto, voz o código'),
    ('PVSG', 'Generar imágenes, vídeo o sonido'),
    ('IR', 'Reconocer imágenes'),
    ('ML', 'Aprendizaje automático'),
    ('RPA', 'Automatizar procesos'),
    ('AR', 'Mover máquinas o vehículos'),
]
FIN = [
    ('ORG_BAM', 'Administración y gestión'),
    ('MKTG_SLS', 'Marketing o ventas'),
    ('FIN', 'Contabilidad y finanzas'),
    ('PRD', 'Producción o servicios'),
    ('RND_INN_ACT', 'I+D e innovación'),
    ('ICT_SECU', 'Seguridad informática'),
    ('LOG', 'Logística'),
]
BAR = [
    ('LEXPT_RLV', 'Falta de conocimientos'),
    ('LCLRY_LEG', 'Dudas sobre las consecuencias legales'),
    ('CNC_VL_DPR', 'Protección de datos y privacidad'),
    ('DIF_AVL_QUAL', 'Datos insuficientes o malos'),
    ('HCOST', 'Coste alto'),
    ('INCOMP_ESS', 'Incompatibilidad con sus equipos o programas'),
    ('ETH', 'Reparos éticos'),
    ('NUSE', 'No le resulta útil'),
]
CCAA = [
    ('ES61', 'Andalucía', 'AND'),
    ('ES24', 'Aragón', 'ARA'),
    ('ES12', 'Asturias', 'AST'),
    ('ES53', 'Illes Balears', 'BAL'),
    ('ES70', 'Canarias', 'CAN'),
    ('ES13', 'Cantabria', 'CTB'),
    ('ES42', 'Castilla-La Mancha', 'CLM'),
    ('ES41', 'Castilla y León', 'CYL'),
    ('ES51', 'Cataluña', 'CAT'),
    ('ES52', 'Comunitat Valenciana', 'VAL'),
    ('ES43', 'Extremadura', 'EXT'),
    ('ES11', 'Galicia', 'GAL'),
    ('ES30', 'Comunidad de Madrid', 'MAD'),
    ('ES62', 'Región de Murcia', 'MUR'),
    ('ES22', 'Navarra', 'NAV'),
    ('ES21', 'País Vasco', 'PVA'),
    ('ES23', 'La Rioja', 'RIO'),
    ('ES63', 'Ceuta', 'CEU'),
    ('ES64', 'Melilla', 'MEL'),
]
SEC = [
    ('C10-T951_X_L', 'Todas las actividades'),
    ('C', 'Industria manufacturera'),
    ('D_E', 'Energía, agua y residuos'),
    ('F', 'Construcción'),
    ('G', 'Comercio'),
    ('H', 'Transporte y almacenamiento'),
    ('I', 'Hostelería'),
    ('J', 'Edición y contenidos audiovisuales'),
    ('K', 'Informática y telecomunicaciones'),
    ('M_N', 'Actividades profesionales e inmobiliarias'),
    ('O', 'Servicios administrativos'),
]


class Tabla:
    """Lector de JSON-stat, el formato de la API de Eurostat."""

    def __init__(self, codigo, **filtro):
        d = pedir_json(API + codigo + '?format=JSON&lang=EN' + ''.join(f'&{k}={v}' for k, l in filtro.items() for v in (l if isinstance(l, (list, tuple)) else [l])), espera=180)
        self.ids, self.val, self.st, self.tam = d['id'], d['value'], d.get('status', {}), d['size']
        self.idx = {k: d['dimension'][k]['category']['index'] for k in self.ids}
        self.lab = {k: d['dimension'][k]['category'].get('label', {}) for k in self.ids}
        self.mul = [1] * len(self.ids)
        for i in range(len(self.ids) - 2, -1, -1):
            self.mul[i] = self.mul[i + 1] * self.tam[i + 1]
        self.fecha = d.get('updated', '')[:10]

    def pos(self, **k):
        p = 0
        for i, n in enumerate(self.ids):
            if n in k:
                if k[n] not in self.idx[n]:
                    return None
                p += self.idx[n][k[n]] * self.mul[i]
            elif self.tam[i] != 1:
                raise KeyError('falta la dimensión ' + n)
        return str(p)

    def __call__(self, dec=2, **k):
        v = self.val.get(self.pos(**k))
        return None if v is None else round(v, dec)

    def marca(self, **k):
        return self.st.get(self.pos(**k)) or ''

    def codigos(self, n):
        return sorted(self.idx[n], key=self.idx[n].get)


def personas():
    a, usos, anios = Tabla('isoc_ai_iaiu', unit='PC_IND'), ['I_IUAI', 'I_IUAIPR', 'I_IUAIWP', 'I_IUAIFE'], ['2025', '2026']
    v, marcas = {}, {}
    for g in (x for x in a.codigos('geo') if x != 'EA' and x in PAIS):
        filas = {}
        for _, l in GRUPOS:
            for i, _n in l:
                f = [a(ind_type=i, indic_is=u, unit='PC_IND', geo=g, time=t) for u in usos for t in anios]
                m = [a.marca(ind_type=i, indic_is=u, unit='PC_IND', geo=g, time=t) for u in usos for t in anios]
                if any(x is not None for x in f):
                    filas[i] = f
                if any(m):
                    marcas.setdefault(g, {})[i] = m
        if filas:
            v[g] = filas
    return {'fuente': 'Eurostat', 'tabla': 'isoc_ai_iaiu', 'url': 'https://ec.europa.eu/eurostat/databrowser/product/view/isoc_ai_iaiu', 'actualizada': a.fecha, 'leida': str(hoy()), 'anios': [2025, 2026],
            'usos': [['I_IUAI', 'Cualquier uso'], ['I_IUAIPR', 'Fines privados'], ['I_IUAIWP', 'Trabajo'], ['I_IUAIFE', 'Educación formal']], 'paises': [[g, PAIS[g]] for g in v],
            'grupos': [[g, [[i, n] for i, n in l if any(i in v[k] for k in v)]] for g, l in GRUPOS], 'v': v, 'flags': marcas}


def empresas():
    anios, tam, dos = ['2021', '2023', '2024', '2025', '2026'], ['GE10', '10-49', '50-249', 'GE250'], ('ES', 'EU27_2020')
    tec = [k for k, _ in TEC]
    a = Tabla('isoc_e_aits')
    serie, marcas = {}, {}
    for g in (x for x in a.codigos('geo') if x != 'EA' and x in PAIS):
        d = {z: [a(sizeclas=z, ai_tech='ANY', unit='PC_ENT', geo=g, time=t) for t in anios] for z in tam}
        d = {z: f for z, f in d.items() if any(x is not None for x in f)}
        if d:
            serie[g] = d
            for t in anios:
                m = a.marca(sizeclas='GE10', ai_tech='ANY', unit='PC_ENT', geo=g, time=t)
                if m:
                    marcas.setdefault(g, {})[t] = m
    b, c, n, r = Tabla('isoc_e_aips'), Tabla('isoc_e_airnus'), Tabla('isoc_e_aitn'), Tabla('isoc_r_e_aitn')
    vieja = Tabla('isoc_r_eb_ain2', nace_r2='C10-S951_X_K', size_emp='GE10', indic_is='E_AI_TANY', unit='PC_ENT')
    reg = {g: {s: {k: r(1, nace_r2_1=s, ai_tech=k, unit='PC_ENT', geo=g, time='2026', sizeclas='GE10') for k in ['ANY'] + tec} for s, _ in SEC} for g, _, _ in CCAA}
    # regiones europeas: en cada país, el nivel más fino hasta NUTS 2 que tenga dato
    val = {g: r(1, nace_r2_1=TOTAL, ai_tech='ANY', unit='PC_ENT', geo=g, time='2026', sizeclas='GE10') for g in r.codigos('geo') if len(g) > 2 and g not in ('EU27_2020', 'EA')}
    niv = {}
    for g, x in val.items():
        if x is not None:
            niv.setdefault(g[:2], collections.Counter())[len(g)] += 1
    fino = {p: max([k for k in l if k <= 4] or [3]) for p, l in niv.items()}
    europa = sorted(([g, r.lab['geo'][g], x] for g, x in val.items() if x is not None and len(g) == fino[g[:2]]), key=lambda x: -x[2])
    fila = lambda t, dec=2, **k: [t(dec, time=x, **k) for x in anios]
    return {'fuente': 'Eurostat', 'url': 'https://ec.europa.eu/eurostat/databrowser/product/view/', 'actualizada': a.fecha, 'leida': str(hoy()), 'anios': [int(x) for x in anios],
            'tablas': {'serie': 'isoc_e_aits', 'fines': 'isoc_e_aips', 'barreras': 'isoc_e_airnus', 'sector': 'isoc_e_aitn', 'region': 'isoc_r_e_aitn', 'regionAnt': 'isoc_r_eb_ain2'},
            'paises': [[g, PAIS[g]] for g in serie], 'tamanos': [['GE10', '10 o más empleados'], ['10-49', '10 a 49'], ['50-249', '50 a 249'], ['GE250', '250 o más']], 'serie': serie, 'marcas': marcas,
            'iuse': {g: fila(a, sizeclas='GE10', ai_tech='ANY', unit='PC_ENT_IUSE', geo=g) for g in dos}, 'TEC': TEC,
            'tec': {g: {k: fila(a, sizeclas='GE10', ai_tech=k, unit='PC_ENT', geo=g) for k in tec + ['GE2', 'GE3']} for g in dos},
            'tecz': {g: {z: {k: a(sizeclas=z, ai_tech=k, unit='PC_ENT', geo=g, time='2026') for k in tec} for z in tam} for g in dos},
            'FIN': FIN, 'fin': {g: {k: fila(b, sizeclas='GE10', purpose=k, unit='PC_ENT_AI_TANY', geo=g) for k, _ in FIN} for g in dos}, 'BAR': BAR, 'bar': {g: {k: fila(c, sizeclas='GE10', reason=k, unit='PC_ENT_AI_EC', geo=g) for k, _ in BAR} for g in dos},
            'CCAA': CCAA, 'SEC': SEC, 'reg': reg, 'regAnt': {g: [vieja(geo=g, time=t) for t in ('2023', '2024', '2025')] for g, _, _ in CCAA},
            'sec': {g: {s: fila(n, nace_r2_1=s, ai_tech='ANY', unit='PC_ENT', geo=g, sizeclas='GE10') for s, _ in SEC} for g in dos},
            'sect': {g: {s: {k: n(1, nace_r2_1=s, ai_tech=k, unit='PC_ENT', geo=g, time='2026', sizeclas='GE10') for k in ['ANY'] + tec} for s, _ in SEC} for g in dos}, 'europa': europa}


def catalogo():
    """Fecha de los datos y último año de cada tabla, según el índice de Eurostat."""
    t = pedir('https://ec.europa.eu/eurostat/api/dissemination/catalogue/toc/txt?lang=en', espera=120).decode('utf-8', 'replace')
    out = {}
    for f in t.splitlines():
        c = [x.strip('" ') for x in f.split('\t')]
        if len(c) > 6 and re.match(r'isoc_(?:r_)?(?:e_ai|ai_)', c[1]) and re.match(r'\d\d\.\d\d\.\d{4}', c[3]):
            out[c[1]] = (c[3][6:10] + '-' + c[3][3:5] + '-' + c[3][:2], c[6])
    return out


def actualizar(todo=False):
    """Devuelve los avisos para la dirección. Si Eurostat no responde, los ficheros se quedan como estaban."""
    cat, avisos = catalogo(), []
    for nombre, tablas, rehacer in (('personas', ['isoc_ai_iaiu'], personas), ('empresas', ['isoc_e_aits', 'isoc_e_aips', 'isoc_e_airnus', 'isoc_e_aitn', 'isoc_r_e_aitn'], empresas)):
        ruta, ant = BASE / f'{nombre}.json', leer(BASE / f'{nombre}.json', {})
        ultima, fin = max(cat[t][0] for t in tablas), max(cat[t][1] for t in tablas)
        if fin > '2026':
            avisos.append(f'Eurostat ya publica {fin} en las tablas de {nombre}: hay que ampliar los instrumentos.')
        if todo or not ant or ultima > ant.get('actualizada', ''):
            nuevo = rehacer()
            if len(nuevo['paises']) < .8 * len(ant.get('paises') or []):
                avisos.append(f'La descarga de {nombre} vino incompleta y no se ha usado.')
                continue
            guardar(ruta, nuevo)
            print(nombre, 'rehecho, datos del', nuevo['actualizada'])
        else:
            ant['leida'] = str(hoy())
            guardar(ruta, ant)
            print(nombre, 'sin cambios desde', ant['actualizada'])
    est = leer(RAIZ / 'datos' / 'estado' / 'oficial.json', {})
    est.update({'eurostat': {'leida': ahora_iso(), 'tablas': {k: v[0] for k, v in sorted(cat.items())}}, 'avisos': avisos})
    guardar(RAIZ / 'datos' / 'estado' / 'oficial.json', est)
    return avisos


if __name__ == '__main__':
    print(*actualizar('--todo' in sys.argv) or ['Sin avisos'], sep='\n')
