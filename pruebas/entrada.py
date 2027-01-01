#!/usr/bin/env python3
"""Qué entra en el archivo, en qué apartado y con qué enlace. Los casos son piezas que entraron mal en diciembre de 2026.
Comprueba también que lo corregido sigue como se anotó y que lo retirado no sale ni vuelve a entrar. No abre la red."""
import contextlib
import io
import json
import re
import sys
import tempfile
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / 'ingesta')]
import comun as C  # noqa: E402
import lectores as L  # noqa: E402
import recoger as R  # noqa: E402

fallos = []


def igual(que, sale, espera):
    if sale != espera:
        fallos.append(f'{que}: sale {sale!r} y debía salir {espera!r}')


# 1. Lo que publica el BOE y no es una norma
BOE = {'data': {'sumario': {'diario': [{'seccion': [
    {'nombre': 'I. Disposiciones generales', 'departamento': [{'nombre': 'MINISTERIO', 'item': [
        {'identificador': 'BOE-A-2026-1', 'titulo': 'Real Decreto 1/2026, por el que se regula el uso de sistemas de inteligencia artificial en la Administración.'},
        {'identificador': 'BOE-A-2026-2', 'titulo': 'Resolución por la que se publica el plan de estudios de Graduado o Graduada en Inteligencia Artificial.'},
        {'identificador': 'BOE-A-2026-3', 'titulo': 'Resolución por la que se nombra Catedrático de Universidad, área de Ciencia de la Computación e Inteligencia Artificial.'}]}]},
    {'nombre': 'V. Anuncios', 'departamento': [{'nombre': 'MINISTERIO', 'item': [
        {'identificador': 'BOE-B-2026-39849', 'titulo': 'Anuncio de formalización de contratos de: Dirección de la Agencia Española de Supervisión de Inteligencia Artificial.'},
        {'identificador': 'BOE-B-2026-39806', 'titulo': 'Anuncio de formalización de contratos. Objeto: Servicio de mantenimiento motores Makila I AI.'},
        {'identificador': 'BOE-B-2026-41998', 'titulo': 'Resolución por la que se anuncia la constitución de la asociación empresarial denominada AI Alianza.'}]}]}]}]}}}
L.pedir_json = lambda u, **k: BOE
igual('normas de un día del BOE', [p['claveurl'] for p in L.boe(date(2026, 12, 22), date(2026, 12, 22))], ['boe-a-2026-1'])

# «AI/AN» (American Indian and Alaska Native) no es inteligencia artificial
igual('AI/AN no cuenta como IA', [R.K.cuenta_ia('Coverage of American Indian and Alaska Native (AI/AN) people'), R.K.cuenta_ia('the AI Act and AI/ML tools')], [0, 3])

# Los datos de una revisión de estudios («systematic survey») no son una encuesta
igual('material de una revisión', [bool(R.SUPLEMENTO.search(t)) for t in ('Data and code for "Security of Generative AI Agents: A Systematic Survey"', 'Survey data on AI use among primary teachers')], [True, False])

# 2. Un documento de trabajo no es un informe
una = lambda doi, ed, inst=None: {'DOI': doi, 'type': 'report', 'title': ['Artificial intelligence and work: what changes'], 'publisher': ed, 'institution': [{'name': inst}] if inst else None, 'author': [{'family': 'Ruiz', 'given': 'Ana'}], 'issued': {'date-parts': [[2026, 12, 1]]}, 'created': {'date-parts': [[2026, 12, 1]]}}
FICHAS = [una('10.65864/a', 'CESifo GmbH', 'CESifo'), una('10.3386/w36084', 'National Bureau of Economic Research'), una('10.7249/b', 'RAND Corporation'), una('10.1787/c', 'Organisation for Economic Co-Operation and Development (OECD)', 'OECD Working Papers')]
L._pagina = lambda filtro, q=None, filas=200, campos=None: FICHAS
igual('apartado de cada informe de Crossref', {p['doi']: p['apartado'] for p in L.crossref_informes(date(2026, 12, 1), date(2026, 12, 2))},
      {'10.65864/a': 'preprints', '10.3386/w36084': 'preprints', '10.7249/b': 'informes', '10.1787/c': 'informes'})

# 3. Una columna o un boletín con DOI tampoco
PAGINA = '<html><head><link rel="canonical" href="https://royalsociety.org/{}/2026/12/ai-in-2050/"></head><body><p>' + 'La inteligencia artificial y la sociedad en 2050. ' * 4 + '</p></body></html>'


def criba(titulo, camino='publications', **k):
    R.pedir = lambda u, **q: PAGINA.format(camino).encode()
    p = {'titulo': titulo, 'apartado': 'informes', 'fuente': 'The Royal Society', 'url': 'https://doi.org/10.1098/x', 'doi': '10.1098/x', 'fecha': '2026-12-17', 'creado': '2026-12-17', 'idioma': 'en', 'resumen': '', **k}
    R.leer_pagina(p)
    R.valorar(p, {})
    p['puntos'], p['peso'] = 9, [(11, 5)]
    return R.cribar(p)


igual('una columna de opinión con DOI', criba('Artificial intelligence in 2050: three obsessions', 'opinions'), 'no es un informe')
igual('un boletín con DOI', criba('Global Newsletter, Issue 03: artificial intelligence at work'), 'no es un informe')
igual('un informe con DOI', criba('Artificial intelligence in 2050: a report on three obsessions'), '')
igual('una nota de una fuente declarada, que no pasa por Crossref', criba('Artificial intelligence and industry: what the study says', 'news', doi=''), '')
F = {c['n']: c for c in L.FUENTES['canales']}
for n, t, entra in (('TEDIC (Paraguay)', 'hola-ia-con-mi-cara-no-cierre-de-ano-y-lanzamiento-de-campana-de-tedic Hola IA: cierre de año y lanzamiento de campaña', False), ('TEDIC (Paraguay)', 'Nuevo informe sobre la economía de plataformas', True),
                    ('CIPESA', 'CIPESA Brief on Climate Change and Information Integrity in Africa Launched at IGF 2026', False), ('CIPESA', 'Policy brief on AI and elections in Uganda', True)):
    igual(f'«{t[:40]}» en {n}', bool(re.search(F[n]['si'], t, re.I)) and not (F[n]['no'] and re.search(F[n]['no'], t, re.I)), entra)

# 4. Un DOI que la revista anuncia y todavía no existe
L.pedir_json = lambda u, **k: {'message': {'items': []}} if 'crossref' in u else {'total': 1, 'results': [{'bibjson': {'title': 'Inteligencia artificial y docencia', 'identifier': [{'type': 'doi', 'id': '10.6018/edumed.746131'}], 'link': [{'type': 'fulltext', 'url': 'http://revistas.um.es/edumed/article/view/746131'}], 'journal': {'country': 'ES'}, 'author': [{'name': 'Ana Ruiz'}]}}]}
p = L.doaj('2026-12-01', '2026-12-02')[0]
R.doi_vivo = lambda d: False
enlazar = getattr(R, 'enlazar', lambda p: p)
q = enlazar(dict(p))
igual('DOI sin registrar', (q['url'], q['doi']), ('https://revistas.um.es/edumed/article/view/746131', ''))
R.doi_vivo = lambda d: True
q = enlazar(dict(p))
igual('DOI registrado', (q['url'], q['doi']), ('https://doi.org/10.6018/edumed.746131', '10.6018/edumed.746131'))
with tempfile.TemporaryDirectory() as t:
    real, R.ARCHIVO = R.ARCHIVO, Path(t)
    f = R.ARCHIVO / '2026' / '2026-12-20.json'
    C.guardar(f, {'dia': '2026-12-20', 'piezas': [{'id': 'a', 'clave': '10.6018/edumed.746131', 'url': 'https://revistas.um.es/1'}, {'id': 'b', 'clave': '10.18601/01236458.v47n122.09', 'url': 'https://revistas.uexternado.edu.co/2'}, {'id': 'c', 'clave': 'tedic.org/informe', 'url': 'https://www.tedic.org/informe'}]}, compacto=True)
    R.doi_vivo = lambda d: d == '10.6018/edumed.746131'
    getattr(R, 'repasar_doi', lambda d: None)(date(2026, 12, 26))
    igual('lo que ya existe pasa a enlazar su DOI, y lo demás no cambia', [(x['id'], x['url'], x.get('doi')) for x in json.loads(f.read_text(encoding='utf-8'))['piezas']],
          [('a', 'https://doi.org/10.6018/edumed.746131', '10.6018/edumed.746131'), ('b', 'https://revistas.uexternado.edu.co/2', None), ('c', 'https://www.tedic.org/informe', None)])
    # Un preprint que ya salió en una revista la enlaza; si lo que declara es otro depósito, no
    CR = {'filter': {'message': {'items': [{'DOI': '10.31234/osf.io/T62SC_v1', 'relation': {'is-preprint-of': [{'id': '10.1177/10596011261513688'}]}}, {'DOI': '10.31235/osf.io/s4j7w_v1', 'relation': {'is-preprint-of': [{'id': '10.5281/zenodo.24940808'}]}}]}},
          '10.1177/10596011261513688': {'message': {'DOI': '10.1177/10596011261513688', 'type': 'journal-article', 'container-title': ['Group &amp; Organization Management']}}}
    C.guardar(f, {'dia': '2026-12-20', 'piezas': [{'id': 'd', 'apartado': 'preprints', 'doi': '10.31234/osf.io/t62sc_v1'}, {'id': 'e', 'apartado': 'preprints', 'doi': '10.31235/osf.io/s4j7w_v1'}, {'id': 'f', 'apartado': 'articulos', 'doi': '10.1000/x'}]})
    R.pedir_json = lambda u, **k: CR['filter' if 'filter=' in u else u.split('/works/')[1]]
    with contextlib.redirect_stdout(io.StringIO()):
        getattr(R, 'repasar_versiones', lambda d: None)(date(2026, 12, 28))
    igual('el preprint enlaza su versión publicada', [(x['id'], x.get('publicada')) for x in json.loads(f.read_text(encoding='utf-8'))['piezas']],
          [('d', {'doi': '10.1177/10596011261513688', 'en': 'Group & Organization Management'}), ('e', None), ('f', None)])
    R.ARCHIVO = real

# 5. Títulos y nombres con añadidos
igual('la nota de la revisión en el título', C.titular('Adaptive Generative AI in Personalized Learning [version 1; peer review: 2 approved]'), 'Adaptive Generative AI in Personalized Learning')
igual('la llamada a una nota en el título', C.titular('Why Labels Are Settling With AI Music Platforms *'), 'Why Labels Are Settling With AI Music Platforms')
igual('la llamada a la filiación en el nombre', C.persona(['Shamwiinga*', 'Moonga']), ['Shamwiinga', 'Moonga'])
for antes, lengua, ahora in (('Preparing the Workforce for AI : A Call to Action', 'en', 'Preparing the Workforce for AI: A Call to Action'), ('Uses,risks, and recommendations', 'en', 'Uses, risks, and recommendations'),
                             ('la infancia y la adolescencia:Usos y riesgos', 'es', 'la infancia y la adolescencia: Usos y riesgos'), ('¿Desafío o dilema?Análisis crítico', 'es', '¿Desafío o dilema? Análisis crítico'),
                             ('Environmental Markets(Carbon Credit)', 'en', 'Environmental Markets (Carbon Credit)'), ('L’IA : apports et limites', 'fr', 'L’IA : apports et limites'),
                             ('CHI:PLAY, Human:AI and Existential(ist) Risk, 1 : 2', 'en', 'CHI:PLAY, Human:AI and Existential(ist) Risk, 1 : 2')):
    igual('los espacios junto a los signos', C.espacios(antes, lengua), ahora)
igual('una editorial entre los autores', C.persona(['Centre', 'Worldly Knowledge Publishing']), None)

# 6. Lo archivado: lo retirado no sale y no puede volver, y lo corregido sigue como se anotó
import construir as W  # noqa: E402
dias, por_id, _ = W.cargar()
sin, claves = getattr(C, 'retiradas', dict)(), R.conocidas()[0]
igual('retiradas que no están en el archivo', sorted(set(sin) - set(getattr(W, 'RETIRADAS', {}))), [])
igual('retiradas que siguen en las listas', sorted(i for i in sin if i in por_id or any(p['id'] == i for d in dias.values() for p in d['piezas'])), [])
igual('retiradas que están reseñadas', sorted(r['id'] for f in C.EDICIONES.glob('*.json') for r in C.leer(f)['piezas'] if r['id'] in sin), [])
TODAS = {p['id']: p for f in C.ARCHIVO.glob('*/*.json') for p in C.leer(f)['piezas']}
igual('retiradas que volverían a entrar', sorted(i for i in sin if TODAS[i]['clave'] not in claves), [])
ultima = {(x['id'], x['que']): x['ahora'] for x in reversed(C.leer(RAIZ / 'datos' / 'base' / 'enmiendas.json', []))}
HOY = {'autoría': lambda p: '; '.join(', '.join(a) for a in p.get('autores') or []), 'título': lambda p: p['titulo'], 'enlace': lambda p: p['url'], 'apartado': lambda p: p['apartado'], 'idioma': lambda p: p['idioma'], 'editorial': lambda p: p['fuente']}
for (i, que), ahora in ultima.items():
    if i not in TODAS:
        fallos.append(f'enmienda de una pieza que no existe: {i}')
    elif HOY[que](TODAS[i]) != ahora and not (que == 'enlace' and TODAS[i].get('doi')):  # el DOI ya se ha registrado
        fallos.append(f'{i}, {que}: se anotó «{ahora[:60]}» y la pieza dice «{HOY[que](TODAS[i])[:60]}»')
for i, p in TODAS.items():
    if re.search(r'[:*†]\s*$|\[version \d|\u200b', p['titulo']):
        print(f'aviso, título con restos: {i}, {p["titulo"][:80]}')  # sin parar la publicación: se corrige y se anota
    if C.espacios(p['titulo'], p.get('idioma')) != p['titulo']:
        print(f'aviso, título con un espacio de más o de menos: {i}, {p["titulo"][:80]}')

if fallos:
    print('\n'.join('FALLO ' + x for x in fallos))
    sys.exit(1)
print(f'Entrada: cada cosa en su apartado, con un enlace que existe. {len(sin)} retiradas y {len(ultima)} datos corregidos siguen como se anotaron.')
