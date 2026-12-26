#!/usr/bin/env python3
"""Los datos con los que se cita cada pieza: título, autoría y versión. Los casos son fichas reales que salieron mal en diciembre de 2026.
No abre la red: las respuestas de Crossref y de DOAJ van copiadas aquí."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'ingesta'))
import comun as C  # noqa: E402
import lectores as L  # noqa: E402

fallos = []


def igual(que, sale, espera):
    if sale != espera:
        fallos.append(f'{que}: sale {sale!r} y debía salir {espera!r}')


# 1. El subtítulo de Crossref que no lo es
def titulo(t, s, lengua=None):
    return L._crossref({'title': t, 'subtitle': s, 'language': lengua, 'DOI': '10.1/x'}, 'articulos')['titulo']


ES, EN = 'Gobernanza Ética en la Aplicación de Inteligencia Artificial Generativa en Universidades Latinoamericanas: Una Revisión Sistemática', 'Ethical Governance in the Application of Generative Artificial Intelligence in Latin American Universities: A Systematic Review'
igual('título repetido en inglés (10.29394)', titulo([ES, EN], [EN, ES]), ES)
igual('subtítulo de otro artículo (10.35383/apuntes.v9i2.1543)', titulo(['The legal profession facing the ethical and bio-legal challenges of the use of artificial intelligence'], ['análisis bioético de los agentes implicados en la obesidad infantil']),
      'The legal profession facing the ethical and bio-legal challenges of the use of artificial intelligence')
igual('título traducido al indonesio (10.31078/jk2345)', titulo(['Constitutional Ethics for Artificial Intelligence Governance in Indonesia'], ['Etika Konstitusional untuk Tata Kelola Akal Imitasi di Indonesia']), 'Constitutional Ethics for Artificial Intelligence Governance in Indonesia')
igual('subtítulo en la lengua que declara la ficha (10.1007/s00391-026-02692-w)', titulo(['Supporting Surgery with Geriatric Co-Management and AI', 'Supporting surgery with geriatric co-management and AI'], ['Erfahrungen zum Maschinellen Lernen in der Geriatrie', 'Experiences with machine learning in geriatrics'], 'de'),
      'Supporting Surgery with Geriatric Co-Management and AI: Erfahrungen zum Maschinellen Lernen in der Geriatrie')
igual('subtítulo corto (10.23974/ijol.2026.vol11.4.669)', titulo(['Mapping the Research Landscape of Generative AI Adoption in Academic Libraries Post-ChatGPT'], ['A Bibliometric Analysis']), 'Mapping the Research Landscape of Generative AI Adoption in Academic Libraries Post-ChatGPT: A Bibliometric Analysis')
igual('pregunta y subtítulo (10.36732/riep.v8i3.1094)', titulo(['Quem a inteligência artificial ensina a lembrar?'], ['Memórias racializadas, silenciamentos algorítmicos e letramento racial digital na educação']),
      'Quem a inteligência artificial ensina a lembrar? Memórias racializadas, silenciamentos algorítmicos e letramento racial digital na educação')
igual('subtítulo que empieza por guion (10.54097/m8g9v186)', titulo(['How AI Firms Participate in Technology Governance Through Communicative Translation'], ['-- A Comparative Analysis of the U.S. AI Action Plan']), 'How AI Firms Participate in Technology Governance Through Communicative Translation: A Comparative Analysis of the U.S. AI Action Plan')
igual('dos puntos al final', C.titular('La docencia universitaria ante la Inteligencia Artificial Generativa:'), 'La docencia universitaria ante la Inteligencia Artificial Generativa')
igual('carácter invisible', C.limpiar('Tourist\u2019s\u200b buying intentions'), 'Tourist\u2019s buying intentions')

# 2. Los dos apellidos. DOAJ da el nombre entero; Crossref, si tiene la ficha, dice dónde empiezan los apellidos
CASOS = [('Judith Josefina Hernández García', 'CO', ['Hernández García', 'Judith Josefina']), ('Tania del Socorro Rodríguez Palacios', 'CO', ['Rodríguez Palacios', 'Tania del Socorro']),
         ('Juan Diego Restrepo', 'CO', ['Restrepo', 'Juan Diego']), ('Vianey Guadalupe Argüelles-Nava', 'ES', ['Argüelles-Nava', 'Vianey Guadalupe']), ('Daniele dos Santos Rosa', 'BR', ['Rosa', 'Daniele dos Santos']),
         ('Sahar Al Khalid Rahman', 'GB', ['Rahman', 'Sahar Al Khalid']), ('UNESCO', 'FR', ['UNESCO'])]
una = lambda doi, pais, *n: {'bibjson': {'title': 'Inteligencia artificial y sociedad', 'identifier': [{'type': 'doi', 'id': doi}], 'journal': {'country': pais}, 'author': [{'name': x} for x in n]}}
DOAJ = {'total': 9, 'results': [una('10.1000/a', 'ES', 'Elisa Vázquez Trejo', 'Isabel Dans Álvarez de Sotomayor'), una('10.1000/b', 'IN', 'Geetha Manoharan')] + [una(f'10.1000/c{i}', p, n) for i, (n, p, _) in enumerate(CASOS)]}
CROSSREF = {'message': {'items': [{'DOI': '10.1000/A', 'author': [{'family': 'Vázquez Trejo', 'given': 'Elisa'}, {'family': 'Dans Álvarez de Sotomayor', 'given': 'Isabel'}]},
                                  {'DOI': '10.1000/B', 'author': [{'family': 'Geetha Manoharan'}]}]}}  # nombre entero metido en el apellido: no se copia
L.pedir_json = lambda u, **k: CROSSREF if 'crossref' in u else DOAJ
r = {p['doi']: p['autores'] for p in L.doaj('2026-12-01', '2026-12-02')}
igual('apellidos que separa Crossref', r.get('10.1000/a'), [['Vázquez Trejo', 'Elisa'], ['Dans Álvarez de Sotomayor', 'Isabel']])
igual('nombre mal depositado en Crossref', r.get('10.1000/b'), [['Manoharan', 'Geetha']])
for i, (n, p, espera) in enumerate(CASOS):
    igual(f'«{n}» en una revista de {p}', r.get(f'10.1000/c{i}'), [espera])

# 3. Dos versiones de un depósito son la misma obra
sin_version = getattr(C, 'sin_version', lambda c: c)
for a, b in (('10.6084/m9.figshare.35167441.v1', '10.6084/m9.figshare.35167441'), ('10.31234/osf.io/t62sc_v1', '10.31234/osf.io/t62sc'), ('10.20944/preprints202612.0001/v2', '10.20944/preprints202612.0001'),
             ('10.21071/edmetic.v16i1.19470', '10.21071/edmetic.v16i1.19470'), ('10.1344/oxi.2026.v12', '10.1344/oxi.2026.v12'), ('ase.es/x.v2', 'ase.es/x.v2')):
    igual(f'versión de {a}', sin_version(a), b)
import recoger  # noqa: E402
vistas = recoger.conocidas()[0]
for c in ('10.6084/m9.figshare.35167441.v3', '10.31235/osf.io/s8ab5_v3'):
    if sin_version(c) not in vistas:
        fallos.append(f'{c}, versión nueva de algo ya archivado, volvería a entrar')

if fallos:
    print('\n'.join('FALLO ' + x for x in fallos))
    sys.exit(1)
print('Metadatos: los títulos no mezclan lenguas, los apellidos no se parten y las versiones no se repiten.')
