#!/usr/bin/env python3
"""Recogida diaria de ASE: lee las fuentes declaradas, criba, clasifica y archiva lo nuevo.

  python3 ingesta/recoger.py                                   # hoy (mira también los días anteriores)
  python3 ingesta/recoger.py --desde 2026-12-01 --hasta 2026-12-20 --retro   # carga de días pasados

Escribe datos/archivo/AAAA/AAAA-MM-DD.json. Una pieza entra una sola vez, el día en que se detecta. Los resúmenes
se usan para cribar y se quedan en .cache/, que no se publica.
"""
import argparse
import collections
import concurrent.futures as cf
import datetime as dt
import html
import os
import re
import time
import traceback
from urllib.parse import quote

import catalogos
import clasificar as K
import colecciones
import revistas as vigia
import series
from comun import (APARTADOS, ARCHIVO, CACHE, RAIZ, ahora_iso, clave_de, consulta, dias, espacios, guardar, hoy, huella, isbn13, leer, limpiar,
                   pedir, pedir_json, persona, ruta_dia, sin_version, titular, titulo_clave, tope)
from lectores import DE_LISTA, EDIT, LECTORES

VENTANA = 4          # días hacia atrás que se releen en cada pase diario
VENTANA_LISTA = 10   # las revistas de la lista se releen durante más tiempo: el resumen tarda en llegar a los índices
LARGA = {n for n, _ in DE_LISTA}
# En la carga de días pasados, cuántos días se piden de una vez a las fuentes que devuelven listas largas
TRAMO = {'Crossref, revistas de la lista': 4, 'Crossref, artículos': 1, 'DOAJ': 2, 'arXiv': 2, 'SSRN': 1, 'Crossref, libros': 3, 'Crossref, informes y OCDE': 6, 'OSF (SocArXiv y otros)': 4, 'GOV.UK': 5, 'DataCite': 15}
TOPE = {'articulos': 42, 'preprints': 20, 'libros': 20, 'informes': 20, 'encuestas': 12, 'datos': 10, 'normas': 10}
UMBRAL = {'articulos': 8.0, 'preprints': 6.5, 'libros': 4.5, 'informes': 3.0, 'encuestas': 2.5, 'datos': 1.0, 'normas': 1.0}
TOPE_AMBITO = {5: 6, 6: 5}  # artículos en inglés por día con ese ámbito como principal; el resto, 6
HUECO_LENGUAS = 14          # sitio reservado cada día para artículos que no están en inglés
TOPE_REVISTA = 8            # artículos por día de una misma revista; si registra más de golpe, los demás esperan al día siguiente
# Editoriales de actas y libros por encargo con revisión dudosa
VETO_ED = re.compile(r'\bEWA\b|deep science|bentham|gbp publications|igi global|psyforu|scientific research publishing|crown academic|clausius|cineforum|restitution law review|iterative international|redshine|prakhar|garch press|\brfm\b|clube dos autores|resnova|world academic press|open christian|sophia editions'
                     # informes: cursos, protocolos, laboratorios nacionales y sellos sin equipo reconocible
                     r'|instats|inplasy|witfoo|los alamos|fermi national|national laborator|\bosti\b|real safety ai|\bthe observatory\b|sciro|global ai governance and policy|icaily|moroccan association|institute of artificial intelligence f', re.I)
EMISOR_A = re.compile(r'\bocde\b|\boecd\b|world bank|banco mundial|unesco|united nations|naciones unidas|\bilo\b|\boit\b|international idea|asian development bank|inter-american development|banco interamericano|african development|council of europe|european (?:commission|union|parliament)|uni[oó]n europea|international monetary|ministerio|ministry|department (?:for|of)|instituto nacional|parliament|national audit', re.I)
EMISOR_C = re.compile(r'linux foundation|microsoft|google|openai|anthropic|\bibm\b|mckinsey|deloitte|accenture|\bpwc\b|kpmg|capgemini|\binc\.?$|\bllc\b|\bltd\b|gmbh|bbva research|caixabank|telef[oó]nica', re.I)
COMO_INFORME = re.compile(r'international idea|world bank|\boecd\b|unesco|united nations|asian development|inter-american development|council of europe|royal society$|food and agriculture', re.I)
SUPLEMENTO = re.compile(r'(?:systematic|scoping|literature) (?:survey|review)|revisi[oó]n (?:sistem[aá]tica|bibliogr[aá]fica)|supplementa(?:ry|l)|codebook|scoring guide|screening data|analysis outputs?|transformation log|\bscripts?\b|reliability analysis|replication (?:package|files)', re.I)
OA = 'https://api.openalex.org'
CAMPOS_SOCIALES = {'Social Sciences', 'Arts and Humanities', 'Economics, Econometrics and Finance', 'Business, Management and Accounting', 'Psychology', 'Decision Sciences'}


# ---------- lo ya archivado ----------
def conocidas():
    """Claves y títulos de lo archivado, e ISBN de los libros que ya están en el archivo, en la biblioteca o entre los comprobados."""
    claves, titulos, isbn = set(), set(), set()
    for f in ARCHIVO.glob('*/*.json'):
        for p in leer(f)['piezas']:
            claves |= {p['clave'], sin_version(p['clave'])} | ({p['doi'].lower()} if p.get('doi') else set())
            titulos.add(titulo_clave(p['titulo']))
            isbn.add(isbn13(p.get('isbn')))
    for o in leer(RAIZ / 'datos' / 'base' / 'biblioteca.json', {'obras': []})['obras'] + colecciones.CATALOGO['obras']:
        if o.get('tipo', 'libro') == 'libro':
            isbn |= {isbn13(x) for x in o.get('isbn') or []}
            claves |= {o['doi'].lower()} if o.get('doi') else set()
            titulos.add(titulo_clave(o['titulo'] + ' ' + (o.get('subtitulo') or '')))
    return claves, titulos, isbn - {''}


# ---------- enriquecimiento con OpenAlex ----------
def revistas(issn):
    """Qué se sabe de cada revista: si está en la lista central del CWTS, en DOAJ y de qué trata. Se guarda para no repetir."""
    ruta = RAIZ / 'datos' / 'estado' / 'revistas.json'
    r = leer(ruta, {})
    faltan = sorted(x for x in issn if x not in r)
    for i in range(0, len(faltan), 40):
        lote = faltan[i:i + 40]
        try:
            d = pedir_json(consulta(OA + '/sources', filter='issn:' + '|'.join(lote), per_page=100, select='display_name,issn,is_core,is_in_doaj,type,country_code,topics'))
        except RuntimeError as e:
            print('  aviso, revistas sin consultar:', e)
            break
        for x in d['results']:
            c = [t['field']['display_name'] in CAMPOS_SOCIALES for t in (x.get('topics') or [])[:10]]
            for s in x.get('issn') or []:
                if s in lote:
                    r[s] = [x['display_name'], int(bool(x.get('is_core'))), int(bool(x.get('is_in_doaj'))), x.get('country_code') or '', round(sum(c) / len(c), 2) if c else 0]
        for s in lote:
            r.setdefault(s, ['', 0, 0, '', 0])
    if faltan:
        guardar(ruta, dict(sorted(r.items())))
    return r


def doi_vivo(doi):
    """Si doi.org ya conoce ese DOI. Muchas revistas lo anuncian en su web semanas antes de registrarlo."""
    try:
        return pedir_json('https://doi.org/api/handles/' + quote(doi, safe='/'), espera=25, intentos=2).get('responseCode') == 1
    except (RuntimeError, ValueError):
        return False


def enlazar(p):
    """DOAJ y las webs de las revistas dan el DOI antes de que exista. Hasta que doi.org lo conozca, la pieza enlaza la página de la revista.
    La clave conserva el DOI: así no entra otra vez, y repasar_doi() lo pone en cuanto se registra."""
    if p.get('doi') and (p.get('oai') or p.get('enlace')):
        if doi_vivo(p['doi']):
            p['url'] = 'https://doi.org/' + p['doi']
        else:
            p['url'], p['doi'] = re.sub(r'^http://', 'https://', p.get('enlace') or p['url']), ''
    return p


def repasar_versiones(d2, dias_atras=240, tanda=40):
    """Un preprint que ya ha salido en una revista lo dice y enlaza esa versión. Lo declara su depósito en Crossref, no se deduce del título."""
    dias_ = {f: leer(f) for f in sorted(ARCHIVO.glob('*/*.json'), reverse=True) if f.stem >= str(d2 - dt.timedelta(dias_atras))}
    P = {p['doi'].lower(): (f, p) for f, d in dias_.items() for p in d['piezas'] if p['apartado'] == 'preprints' and p.get('doi') and not p.get('publicada')}
    dois, tocados = sorted(P), set()
    for i in range(0, len(dois), tanda):
        j = pedir_json(f'https://api.crossref.org/works?rows={tanda * 2}&select=DOI,relation&filter=' + ','.join('doi:' + quote(d, safe='/().-_;:') for d in dois[i:i + tanda]))
        for x in j['message']['items']:
            for v in (x.get('relation') or {}).get('is-preprint-of') or []:
                try:
                    m = pedir_json('https://api.crossref.org/works/' + quote(v['id'], safe='/().-_;:'))['message']
                except Exception:  # noqa: BLE001  otro depósito, que no está en Crossref
                    continue
                if m.get('type') in ('journal-article', 'proceedings-article', 'book-chapter') and m.get('container-title') and x['DOI'].lower() in P:
                    f, p = P[x['DOI'].lower()]
                    p['publicada'] = {'doi': m['DOI'], 'en': html.unescape(m['container-title'][0])}
                    tocados.add(f)
                    print(f'{p["id"]}: ya publicado en {p["publicada"]["en"]}')
    for f in tocados:
        guardar(f, dias_[f], compacto=True)


def repasar_doi(d2, dias_atras=150, tope_consultas=60):
    """Lo que entró con la dirección de la revista porque su DOI aún no existía: si ya existe, pasa a enlazarlo. La clave guarda el DOI."""
    dias_ = {f: leer(f) for f in sorted(ARCHIVO.glob('*/*.json'), reverse=True) if f.stem >= str(d2 - dt.timedelta(dias_atras))}
    esperan = [(f, p) for f, d in dias_.items() for p in d['piezas'] if not p.get('doi') and re.match(r'10\.\d{4,}/', p['clave'])][:tope_consultas]
    with cf.ThreadPoolExecutor(6) as ex:
        vivos = [x for x, vive in zip(esperan, ex.map(lambda x: doi_vivo(x[1]['clave']), esperan)) if vive]
    for f, p in vivos:
        p['doi'], p['url'] = p['clave'], 'https://doi.org/' + p['clave']
    for f in {f for f, _ in vivos}:
        guardar(f, dias_[f], compacto=True)
    if esperan:
        print(f'DOI por registrar: {len(esperan)} consultados, {len(vivos)} ya existen')


def completar(piezas):
    """Busca en OpenAlex el resumen, la lengua y el acceso de lo que no los trae."""
    faltan = [p for p in piezas if p.get('doi') and p['apartado'] in ('articulos', 'preprints', 'libros') and (len(p.get('resumen') or '') < 200 or p['apartado'] == 'articulos')]
    por = {p['doi']: p for p in faltan}
    dois = [d for d in por if not re.search(r'[|,\s]', d)]
    for i in range(0, len(dois), 50):
        try:
            d = pedir_json(consulta(OA + '/works', filter='doi:' + '|'.join(dois[i:i + 50]), per_page=50, select='doi,language,is_retracted,open_access,primary_topic,abstract_inverted_index'))
        except RuntimeError as e:
            print('  aviso, OpenAlex no respondió:', e)
            return
        for x in d['results']:
            p = por.get((x.get('doi') or '').replace('https://doi.org/', '').lower())
            if not p:
                continue
            ab = x.get('abstract_inverted_index')
            if ab and len(p.get('resumen') or '') < 200:
                pos = sorted((n, w) for w, l in ab.items() for n in l)
                p['resumen'] = limpiar(' '.join(w for _, w in pos))
            p['abierto'] = p.get('abierto') or (x.get('open_access') or {}).get('is_oa')
            p['campo'] = ((x.get('primary_topic') or {}).get('field') or {}).get('display_name', '')
            p['retractada'] = x.get('is_retracted')


# Springer deja sin resumen en Crossref más de la mitad de sus artículos y OpenAlex tampoco los tiene. Su web, en cambio, lo
# lleva en una etiqueta de la página de cada artículo, y su robots.txt permite leerla.
PAGINA_ARTICULO = {'10.1007/': 'https://link.springer.com/article/'}


def leer_resumen(p):
    """El resumen que falta de un artículo de la lista, de la etiqueta que lleva su propia página."""
    base = next((u for d, u in PAGINA_ARTICULO.items() if (p.get('doi') or '').startswith(d)), '')
    if not base:
        return
    try:
        t = pedir(base + quote(p['doi'], safe='/'), espera=40, intentos=2).decode('utf-8', 'replace')
    except RuntimeError as e:
        print(f'  aviso, {p["doi"]} sigue sin resumen: {e}')
        return
    if re.search(r'<meta name="citation_article_type" content="(?:book review|correction|editorial|erratum|retraction|obituary)', t, re.I):
        return
    m = re.search(r'<meta name="dc\.description" content="([^"]+)"', t, re.I)
    if m and len(limpiar(m[1])) > len(p.get('resumen') or ''):
        p['resumen'] = limpiar(m[1])


def leer_pagina(p):
    """Para informes con descripción breve: lee la presentación oficial y criba sobre ese texto."""
    try:
        t = pedir(p['url'], espera=25, intentos=1).decode('utf-8', 'replace')
    except RuntimeError:
        return
    canonica = (re.search(r'<link[^>]+rel="canonical"[^>]+href="([^"]+)"', t) or re.search(r'<link[^>]+href="([^"]+)"[^>]+rel="canonical"', t) or [None, ''])[1]
    if NO_INFORME.search(canonica):
        p['otra_cosa'] = True
    m = [limpiar(x) for x in re.findall(r'<meta[^>]+(?:name|property)="(?:og:|dc\.)?description"[^>]+content="([^"]+)"', t, re.I)]
    cuerpo = re.sub(r'<(script|style|nav|header|footer|aside|form)\b.*?</\1>', ' ', t, flags=re.S | re.I)
    par = [limpiar(x) for x in re.findall(r'<p\b[^>]*>(.*?)</p>', cuerpo, re.S | re.I)]
    texto = ' '.join(m[:1] + [x for x in par if len(x) > 60][:14])
    if len(texto) > len(p.get('resumen') or ''):
        p['resumen'] = texto[:6000]


# ---------- valoración ----------
ESTATUTOS = [('b', r'\bsurvey(?:ed|s)?\b|\bquestionnaire|\brespondents\b|\bencuesta|\bcuestionario|\bquestion[aá]rio|\benqu[eê]te\b|\bquestionnaire\b|\bumfrage|\bbefrag|\bpoll(?:s|ing)?\b|\bsondage'),
             ('d', r'ethnograph|\binterviews?\b|focus groups?|\baudit(?:ed|ing|s)?\b|case stud(?:y|ies)|doctrinal|legal analysis|etnogr[aá]f|entrevistas?|grupos? (?:focal|de discusi)|estudio de caso|an[aá]lisis jur[ií]dic|\bauditor[ií]a|entretiens|\bintervist'),
             ('c', r'\bsimulat|agent-based|\bforecast|\bscenario|structural model|we (?:develop|build) a model|general equilibrium|\bprojection|simulaci[oó]n|\bescenarios\b|proyecci[oó]n'),
             ('a', r'\bexperiment|randomi[sz]ed|administrative data|\bdataset\b|\bcorpus\b|content analysis|panel data|difference-in-differences|\bbibliometr|\bregression|text mining|topic model|experimento|an[aá]lisis de contenido|datos administrativos|bibliom[eé]tric|corpus'),
             ('e', r'\bessay\b|\bwe argue\b|this (?:article|paper|chapter) argues|\bconceptual\b|theoretical|philosoph|\bcritique\b|critical (?:reflection|theory)|\bensayo\b|reflexi[oó]n|te[oó]ric|argument(?:a|amos)\b|filos[oó]f|cet article (?:propose|soutient)')]


def valorar(p, rev):
    t, r = p['titulo'], p.get('resumen') or ''
    p['ia'] = [K.cuenta_ia(t), K.cuenta_ia(r)]
    p['peso'] = p.get('ambitos') and [(n, 5) for n in p['ambitos']] or K.ambitos(t, r, p.get('claves') or '', p['apartado'] in ('informes', 'encuestas', 'datos'), p['apartado'] == 'libros' and p.get('idioma') != 'en' and K.lengua(t) != 'en') or p.get('lista') and K.ambitos(t, r, minimo=1) or {'normas': [(12, 2)], 'datos': [(11, 2)], 'encuestas': [(11, 2)] if p.get('fija') else []}.get(p['apartado'], [])
    if p['apartado'] == 'libros' and COMO_INFORME.search(p.get('editorial') or ''):
        p['apartado'] = 'informes'
    if p['apartado'] == 'informes' and p.get('via') in ('Crossref, informes y OCDE', 'Crossref, libros'):
        ent = f"{p.get('fuente')} {p.get('editorial')}"
        p['emisor'] = 'A' if EMISOR_A.search(ent) else 'C' if EMISOR_C.search(ent) else 'B' if re.search(r'universi|institut|centre|center|foundation|fundaci|society|academy|association|college|cesifo|\brand\b|ithaka|sipri|observatoire', ent, re.I) else None
    p['idioma'] = 'es' if p.get('fuente') == 'BOE' else K.lengua(t + ' ' + r[:600], p.get('idioma')) or p.get('idioma') or ({'espana': 'es', 'latam': 'es'}.get(p.get('escala')) or 'en')
    if not p.get('escala') and p['apartado'] != 'normas':
        p['escala'], det = K.escala(t, r)
        p['detalle'] = p.get('detalle') or det
    s = next((rev[i] for i in p.get('issn') or [] if i in rev and rev[i][0]), None)
    if s and re.search(r'[^\u0000-\u024f\u2010-\u2027\u1e00-\u1eff]', p.get('fuente') or ''):
        p['fuente'] = s[0]  # nombre de la revista en alfabeto latino
    p['nucleo'], p['doaj'] = bool(s and s[1]), bool(p.get('doaj') or (s and s[2]))
    social = (s[4] if s else 0) if p['apartado'] == 'articulos' else 1.0 if p.get('campo') in CAMPOS_SOCIALES else .4
    tec = set(x.lower() for x in K.TECNICO.findall(t)), set(x.lower() for x in K.TECNICO.findall(r))
    n = 5 * bool(p.get('lista')) + 2 * p['nucleo'] + p['doaj'] + 2 * (p['idioma'] not in ('en', '')) + min(2, p['ia'][0]) + .5 * bool(p.get('abierto'))
    n += min(4, sum(w for _, w in p['peso'][:2]) / 3) + 2 * social - 1.5 * len(tec[0]) - min(3, .6 * len(tec[1])) + .5 * bool(K.ENCUESTA.search(t + ' ' + r))
    if p['peso'] and p['peso'][0][0] not in (5, 6):
        n += 1  # educación y salud ya copan la producción: se empuja un poco al resto
    if p['apartado'] == 'libros':
        n += 2 if EDIT.search(p.get('editorial') or '') else -2
    if VETO_ED.search(f"{p.get('editorial')} {p.get('fuente')}"):
        n -= 6
    if p['apartado'] == 'articulos' and K.AMBITOS[6].search(t) and not [x for x in p['peso'] if x[0] not in (5, 6)]:
        n -= 2  # clínica pura
    p['puntos'] = round(n, 1)
    if not p.get('estatuto'):
        v = [e for e, er in ESTATUTOS if re.search(er, t + ' ' + r, re.I)]
        p['estatuto'] = v[:2] if v != ['e'] else ['e']
        if 'e' in p['estatuto'] and len(p['estatuto']) > 1:
            p['estatuto'].remove('e')
    return p


PARATEXTO = re.compile(r'^(?:correction|corrigendum|erratum|editorial board|front matter|back matter|index|contents|retraction|book review|call for papers|table of contents|introduction$|editorial$|pr[oó]logo$|presentaci[oó]n$|reviewers?|issue information|author index|cover)\b|^(?:correction|retraction) (?:to|note)\b|\beditorial$|\bpress, \d{4}\b|\bISBN\b|\b\d{2,4} ?pp\b', re.I)


# Crossref da por informe todo lo que una institución registra como tal, y algunas registran ahí sus columnas, su blog o su boletín
NO_INFORME = re.compile(r'/(?:opinions?|blogs?|newsletters?)/', re.I)
TITULO_NO_INFORME = re.compile(r'\bnewsletter\b|^reuni[oó]n (?:de|del)\b|^cr[oó]nica\b', re.I)


def cribar(p):
    """Devuelve el motivo por el que una pieza no entra, o una cadena vacía si entra."""
    a, r = p['apartado'], p.get('resumen') or ''
    if p.get('fija'):
        return ''
    if len(p['titulo']) < 12 or PARATEXTO.search(p['titulo']) or p.get('retractada'):
        return 'paratexto'
    if p['idioma'] not in K.ADMITIDAS:
        return 'lengua'
    # cinco meses de margen; un año para los libros, que tardan más en llegar a los catálogos, salvo si solo consta el año
    f, alta = p.get('fecha') or '', dt.date.fromisoformat(p.get('creado') or str(hoy()))
    tope = str(alta - dt.timedelta(365 if a == 'libros' and len(f) >= 7 else 150))
    if (len(f) >= 7 and f[:7] < tope[:7]) or (len(f) == 4 and f < tope[:4]):
        return 'publicada hace meses'
    if a == 'encuestas' and SUPLEMENTO.search(p['titulo']):
        return 'material suplementario'
    if a == 'informes' and p.get('doi') and (p.get('otra_cosa') or TITULO_NO_INFORME.search(p['titulo'])):
        return 'no es un informe'
    if a == 'articulos' and not (p.get('lista') or p['nucleo'] or p['doaj']):
        return 'revista'
    if a in ('articulos', 'preprints'):
        if len(r) < 200:
            return 'sin resumen'
        # las revistas de la lista entran con ventaja: si el título no nombra la IA, el resumen tiene que hacerlo tres veces
        if p['ia'][1] < 1 or p['ia'][0] + p['ia'][1] < (3 if p.get('lista') and not p['ia'][0] else 2):
            return 'la IA no es central'
    elif a == 'libros' and p.get('coleccion'):
        return '' if p['ia'][0] or p['ia'][1] > 1 else 'la IA no es central'  # la colección ya pasó su propio examen
    elif a == 'libros':
        social = p['idioma'] != 'en' and K.SOCIAL.search(p['titulo'] + ' ' + (p.get('claves') or ''))
        if not (p['ia'][0] and (p['peso'] or r or social)):
            return 'la IA no es central'
        # UNEbook y SciELO Livros solo tienen editoriales universitarias; las bibliotecas nacionales lo tienen todo
        if (p['idioma'] == 'en' or p.get('catalogo') not in (None, 'UNEbook', 'SciELO Livros')) and not EDIT.search(p.get('editorial') or ''):
            return 'editorial fuera de la lista'
        if social:
            return '' if p['puntos'] >= UMBRAL[a] else 'puntuación baja'
    elif p['ia'][0] < 1 and p['ia'][1] < 3:
        return 'la IA no es central'
    if not p['peso'] and a not in ('normas', 'datos'):
        return 'sin dimensión social'
    if p['puntos'] < UMBRAL[a] - (1 if a == 'articulos' and p['idioma'] != 'en' else 0):
        return 'puntuación baja'
    return ''


# ---------- registro público ----------
def publicable(p):
    """Lo que se guarda: metadatos y clasificación propuesta. Nunca el resumen."""
    au = [x for x in (persona(a) for a in p.get('autores') or [] if a and a[0]) if x]
    corto = au if len(au) <= 20 else au[:19] + au[-1:]
    x = {'id': huella(p['clave']), 'clave': p['clave'], 'apartado': p['apartado'], 'titulo': espacios(titular(p['titulo']), p['idioma']), 'autores': corto, 'n_autores': len(au) if len(au) > 20 else None, 'editores': (p.get('editores') or [])[:8] if not au else None,
         'fuente': p.get('fuente') or p.get('editorial') or '', 'editorial': p.get('editorial') if p.get('editorial') != p.get('fuente') and p['apartado'] in ('libros', 'normas') else None, 'fecha': p.get('fecha') or '', 'url': p['url'], 'doi': p.get('doi') or None, 'isbn': p.get('isbn') or None,
         'vol': p.get('vol'), 'num': p.get('num'), 'pag': p.get('pag'), 'idioma': p['idioma'], 'ambitos': [n for n, _ in p['peso']], 'escala': p.get('escala') or None, 'detalle': p.get('detalle') or None,
         'emisor': p.get('emisor') or ('B' if p['apartado'] in ('articulos', 'preprints') else None), 'estatuto': p.get('estatuto') or None, 'abierto': True if p.get('abierto') else None, 'ia': p['ia'], 'lista': True if p.get('lista') else None, 'revista': p.get('revista'),
         'solo_titulo': True if p['apartado'] == 'libros' and len(p.get('resumen') or '') < 120 else None, 'muestra': p.get('muestra'), 'preguntas': p.get('preguntas'), 'microdatos': p.get('microdatos'), 'tablas': p.get('tablas'), 'serie': p.get('serie'), 'coleccion': p.get('coleccion'), 'catalogo': p.get('catalogo'), 'puntos': p['puntos']}
    return {k: v for k, v in x.items() if v not in (None, '', [])}


def recoger(d1, d2, retro=False, solo=None, apartados=None):
    t0 = time.time()
    leer_en, completar_en = (1200, 300) if os.environ.get('GITHUB_ACTIONS') else (430, 90)  # la tarea diaria le da diez minutos en total
    tope(0 if retro else leer_en)
    fuentes, brutas = {}, []
    # las series, las colecciones y los catálogos solo saben cómo están hoy: no entran en la carga de días pasados ni en una recogida parcial por apartados
    lectores = LECTORES + ([] if retro or apartados else series.LECTORES + colecciones.lectores() + catalogos.lectores())
    # un aviso fijo lleva su propia clave y puede repetir título: no se le aplica el control de títulos iguales
    tclave = lambda p: '' if p.get('fija') and p.get('claveurl') else titulo_clave(p['titulo'])

    def corre(x):
        nombre, f = x
        try:
            if retro and nombre in TRAMO:
                paso, r, d = dt.timedelta(TRAMO[nombre] - 1), [], d1
                while d <= d2:
                    r += f(d, min(d + paso, d2))
                    d += paso + dt.timedelta(1)
            else:
                r = f(d1 - dt.timedelta(VENTANA_LISTA - VENTANA) if not retro and nombre in LARGA else d1, d2)
            return nombre, r, ''
        except RuntimeError as e:
            return nombre, [], str(e)[:140]
        except Exception:  # noqa: BLE001  un lector roto no puede parar la recogida
            print(f'  {nombre}: ' + traceback.format_exc()[-500:])
            return nombre, [], 'el lector no entiende la respuesta'

    with cf.ThreadPoolExecutor(12) as ex:
        for nombre, r, e in ex.map(corre, [x for x in lectores if not solo or any(q.lower() in x[0].lower() for q in solo)]):
            f = fuentes.setdefault(nombre, {'leidas': 0, 'nuevas': 0})
            f['leidas'] += len(r)
            if e:
                f['error'] = e
            for p in r:
                p['via'] = nombre
            brutas += [p for p in r if not apartados or p['apartado'] in apartados]
    print(f'{len(brutas)} piezas en bruto de {len(fuentes)} fuentes en {time.time() - t0:.0f} s')
    tope(0 if retro else completar_en)
    if not retro:
        vigia.anotar(brutas, d2)

    vistas, titulos, isbns = conocidas()
    motivos, unicas = collections.Counter(), {}
    for p in brutas:
        p['clave'] = p.get('claveurl') or clave_de(p)
    brutas.sort(key=lambda p: -int((re.search(r'v(\d+)$', p['clave']) or [0, 0])[1]) if sin_version(p['clave']) != p['clave'] else 0)  # de dos versiones, primero la última
    for p in brutas:
        if not p['clave'] or not p.get('titulo'):
            continue
        tk, isbn = tclave(p), isbn13(p.get('isbn')) if p['apartado'] == 'libros' else ''
        una = sin_version(p['clave'])
        if p['clave'] in vistas or una in vistas or (len(tk) > 24 and tk in titulos) or isbn in isbns:
            motivos['ya archivada'] += 1
            continue
        k = next((q for q in (p['clave'], una, 't:' + tk if len(tk) > 24 else '', 'isbn:' + isbn if isbn else '') if q in unicas), None)
        if k:
            q = unicas[k]  # la misma pieza por dos vías: se completa la primera
            for c in ('resumen', 'idioma', 'issn', 'isbn', 'vol', 'num', 'pag', 'doi', 'autores', 'escala', 'detalle', 'coleccion', 'claves'):
                if p.get(c) and (not q.get(c) or (c == 'resumen' and len(p[c]) > len(q[c]))):
                    q[c] = p[c]
            for c in ('lista', 'revista', 'doaj', 'abierto'):
                q[c] = q.get(c) or p.get(c)
            continue
        unicas[p['clave']] = unicas[una] = p
        if len(tk) > 24:
            unicas['t:' + tk] = p
        if isbn:
            unicas['isbn:' + isbn] = p
    piezas = list({id(p): p for p in unicas.values()}.values())
    # primer filtro barato: algo de IA en el título o en el resumen, salvo lo que viene de la lista
    piezas = [p for p in piezas if p.get('fija') or p.get('lista') or K.cuenta_ia(p['titulo'] + ' ' + (p.get('resumen') or ''))]
    rev = revistas({i for p in piezas if p['apartado'] == 'articulos' for i in p.get('issn') or []})
    completar([p for p in piezas if p['apartado'] != 'articulos' or p.get('lista') or p.get('doaj') or any(rev.get(i, ['', 0, 0])[1] or rev.get(i, ['', 0, 0])[2] for i in p.get('issn') or [])])
    cortas = [p for p in piezas if p['apartado'] in ('informes', 'encuestas', 'datos') and not p.get('fija') and not p.get('microdatos') and len(p.get('resumen') or '') < 700 and K.cuenta_ia(p['titulo'] + ' ' + (p.get('resumen') or ''))]
    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(leer_pagina, cortas))
        list(ex.map(leer_resumen, [p for p in piezas if p.get('lista') and len(p.get('resumen') or '') < 200 and not PARATEXTO.search(p['titulo'])]))

    por_dia = collections.defaultdict(list)
    for p in piezas:
        valorar(p, rev)
        m = cribar(p)
        motivos[m or 'entra'] += 1
        p['motivo'] = m
        alta = p.get('creado') or ''
        if m or (retro and alta and not str(d1) <= alta <= str(d2)):
            continue
        por_dia[alta if retro and alta else str(d2)].append(p)

    total = 0
    from oficial import del_dia
    for dia in [str(d) for d in dias(d1, d2)] if retro and not apartados else sorted(por_dia) if retro else [str(d2)]:
        previo = leer(ruta_dia(dia), {'dia': dia, 'retro': retro, 'piezas': []})
        cuenta = collections.Counter(p['apartado'] for p in previo['piezas'])
        nuevas = []
        for a in APARTADOS:
            l = sorted((p for p in por_dia.get(dia, []) if p['apartado'] == a), key=lambda p: -p['puntos'])
            if a == 'articulos':
                ya = collections.Counter((p.get('ambitos') or [0])[0] for p in previo['piezas'] if p['apartado'] == a and p['idioma'] == 'en')
                otras, dentro = sum(p['apartado'] == a and p['idioma'] != 'en' for p in previo['piezas']), []
                de = collections.Counter(p.get('revista') for p in previo['piezas'])
                for p in l:
                    m = p['peso'][0][0] if p['peso'] else 0
                    if p.get('revista'):
                        de[p['revista']] += 1
                        if de[p['revista']] > TOPE_REVISTA:
                            continue
                    if p['idioma'] != 'en':
                        otras += 1
                        cabe = otras <= HUECO_LENGUAS
                    else:
                        ya[m] += 1
                        cabe = p.get('lista') or (ya[m] <= TOPE_AMBITO.get(m, 6) and sum(ya.values()) <= 40)
                    if cabe:
                        dentro.append(p)
                dentro.sort(key=lambda p: (p['idioma'] == 'en', -p['puntos']))
                motivos['por encima del tope diario'] += len(l) - len(dentro)
                l = dentro
            propia = lambda p: p.get('serie') or p.get('coleccion')  # lo de una serie o una colección vigilada entra siempre
            fijas, l = [p for p in l if propia(p)], [p for p in l if not propia(p)]
            hueco = max(0, TOPE[a] - cuenta[a])
            motivos['por encima del tope diario'] += max(0, len(l) - hueco)
            nuevas += fijas + l[:hueco]
        for p in nuevas:
            fuentes[p['via']]['nuevas'] += 1
            enlazar(p)
        previo['piezas'] = sorted(previo['piezas'] + [publicable(p) for p in nuevas], key=lambda x: (APARTADOS.index(x['apartado']), -x['puntos']))
        previo['pases'] = previo.get('pases', []) + [{'hora': ahora_iso(), 'nuevas': len(nuevas), **({'cribado': {k: v for k, v in motivos.items() if v and k != 'entra'}} if not retro else {}), 'sin_respuesta': sorted(n for n, f in fuentes.items() if f.get('error'))}]
        previo['pases'] = previo['pases'][-6:]
        if not previo.get('dato') and (RAIZ / 'datos' / 'base' / 'personas.json').exists():
            f = del_dia(dt.date.fromisoformat(dia))
            previo['dato'] = {'clave': f['clave'], 'ambitos': f['ambitos'], 'g': f['g']}
        guardar(ruta_dia(dia), previo, compacto=True)
        guardar(CACHE / 'resumenes' / f'{dia}.json', {**leer(CACHE / 'resumenes' / f'{dia}.json', {}), **{huella(p['clave']): p.get('resumen') or '' for p in nuevas if not p.get('serie')}})
        total += len(nuevas)
        print(dia, len(nuevas), 'nuevas:', dict(collections.Counter(p['apartado'] for p in nuevas)))

    parcial = {**series.PARCIAL, **colecciones.PARCIAL, **catalogos.PARCIAL}
    ruta = RAIZ / 'datos' / 'estado' / 'fuentes.json'
    est = leer(ruta, {})
    if not retro:
        for n, f in fuentes.items():
            e = est.setdefault(n, {})
            e['ultimo_intento'] = ahora_iso()
            if f.get('error'):
                e['error'] = f['error']
                e['fallos'] = e.get('fallos', 0) + 1
            else:
                e.pop('error', None)
                e.pop('parcial', None)
                e['fallos'] = 0
                e['ultima_lectura'] = ahora_iso()
                if parcial.get(n):
                    e['parcial'] = parcial[n]
            if f['nuevas']:
                e['ultima_novedad'] = str(d2)
            e['aportadas'] = e.get('aportadas', 0) + f['nuevas']
        guardar(ruta, est)
        for m in (series, colecciones, catalogos):
            m.guardar_estado()
        catalogos.anotar_dudas(colecciones.DUDAS + catalogos.DUDAS)
        if not solo and not apartados:
            vigia.repasar(d2)
            repasar_doi(d2)
            if d2.weekday() == 0:  # basta una vez por semana
                try:
                    repasar_versiones(d2)
                except Exception as x:  # noqa: BLE001  si Crossref no contesta, el lunes que viene
                    print('AVISO, versiones publicadas:', str(x)[:120])
        vigia.guardar_estado()
    guardar(CACHE / f'cribado-{d2}.json', [{k: p.get(k) for k in ('apartado', 'motivo', 'puntos', 'titulo', 'fuente', 'idioma', 'ia', 'peso', 'via', 'url')} for p in sorted(piezas, key=lambda p: -p['puntos'])])
    print('Cribado:', dict(motivos.most_common()))
    fallos = {n: f['error'] for n, f in fuentes.items() if f.get('error')}
    if fallos:
        print('Sin respuesta:', fallos)
    if parcial:
        print('Lectura incompleta:', parcial)
    print(f'{total} piezas archivadas en {time.time() - t0:.0f} s')
    return total


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--dia')
    ap.add_argument('--desde')
    ap.add_argument('--hasta')
    ap.add_argument('--retro', action='store_true', help='reparte las piezas por su día de registro')
    ap.add_argument('--solo', nargs='*', help='solo las fuentes cuyo nombre contenga este texto')
    ap.add_argument('--apartados', nargs='*', help='solo estos apartados')
    a = ap.parse_args()
    fin = dt.date.fromisoformat(a.hasta or a.dia) if a.hasta or a.dia else hoy()
    ini = dt.date.fromisoformat(a.desde) if a.desde else fin if a.retro else fin - dt.timedelta(VENTANA - 1)
    recoger(ini, fin, a.retro, a.solo, a.apartados)
