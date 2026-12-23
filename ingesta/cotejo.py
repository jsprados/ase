#!/usr/bin/env python3
"""Prepara el trabajo de la mesa de redacción: coteja las fichas de la hoja con su documento y apunta lo que falta por decidir.

La dirección decide; esto le ahorra mirar lo que se puede mirar con un programa. Lee las respuestas del conector guardadas en
ficheros, como ingesta/hoja.py, y no escribe en la hoja: deja en un fichero lo que hay que escribir, con su rango.

  python3 ingesta/cotejo.py /ruta/lecturas --max 40 --salida escrituras.json

1. Pestaña «Comprobación»: mira solo las fichas sin decidir que son nuevas o han cambiado. De cada una comprueba tres cosas:
   que el documento existe y se titula igual, que la fecha coincide y que las cifras del resumen están en el texto que se ha
   podido leer. No juzga si el resumen es bueno, si la cifra significa lo que dice la frase ni si la clasificación es
   acertada. «Pasa» quiere decir solo que esas tres cosas cuadran.
2. Pestaña «Validación_web»: añade las series y revistas que se vigilan y todavía no tienen fila, con la Validación vacía.
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import difflib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

from comprobados import registros
from comun import RAIZ, fecha_partes, hoy, isbn13, leer, limpiar, norm, pedir, pedir_json
from hoja import WEB, Alto, leer_pestanas

from construir import celda, col, sin_marcas  # noqa: E402  (hoja.py ya ha puesto la raíz en la ruta)

PESTANA = 'Comprobación'
CAB = ['Pestaña', 'Clave', 'Título', 'Resultado', 'Qué cuadra', 'Qué falta', 'Fecha', 'Huella']
VACIAS = {'the', 'and', 'for', 'del', 'los', 'las', 'una', 'con', 'por', 'que', 'der', 'die', 'und', 'des', 'les', 'from', 'with', 'para', 'sobre', 'into'}
MES = {'01': 'jan|enero|janvier|janeiro|gener|januar', '02': 'feb|f[eé]vr|fev', '03': 'mar[cs]?|m[aä]r', '04': 'apr|abr|avr', '05': 'ma[yi]|mai', '06': 'jun|juin', '07': 'jul|juil', '08': 'aug|ago|ao[uû]t', '09': 'sep|set', '10': 'oct|okt|out', '11': 'nov', '12': 'dec|dic|dez|d[eé]c'}


def huella(fila):
    """La misma cuenta que hace la mesa de redacción (FNV-1a) sobre las columnas A a I: si cambian, hay que volver a mirar."""
    n = 0x811c9dc5
    for b in '|'.join(str(c or '') for c in (list(fila) + [''] * 9)[:9]).encode('utf-8'):
        n = ((n ^ b) * 0x01000193) & 0xffffffff
    return f'{n:08x}'


# ---------- texto ----------
def palabras(t):
    return [p for p in re.findall(r'\w{3,}', norm(t)) if p not in VACIAS]


def cubre(titulo, texto):
    p, s = palabras(titulo), set(palabras(texto))
    return sum(x in s for x in p) / len(p) if p else 0


def seguido(titulo, texto):
    """¿Está el título, hasta los dos puntos, tal cual y con su año? Dos ediciones de una serie comparten todas las demás palabras."""
    q = ' '.join(re.findall(r'\w+', norm(titulo.split(':')[0])))
    return bool(q) and f' {q} ' in ' ' + ' '.join(re.findall(r'\w+', norm(texto))) + ' '


def fecha_en(f, texto):
    """¿Está la fecha en el texto? 2 si está entera, 1 si solo el mes y el año, 0 si solo el año y -1 si no está."""
    a, *r = f.split('-')
    t = texto.lower()
    if not a or a not in t:
        return -1
    if not r:
        return 2
    m, d = r[0], str(int(r[1])) if len(r) > 1 else ''
    if d and re.search(rf'{a}[-/.]{m}[-/.]0?{d}\b|\b0?{d}[-/.]0?{int(m)}[-/.]({a}|{a[2:]})\b|\b0?{int(m)}/0?{d}/({a}|{a[2:]})\b|\b0?{d}(?:st|nd|rd|th|\.|º)?\s*(?:de\s+|of\s+)?(?:{MES[m]})[a-zé.ç]*\s*(?:de\s+|,\s*)?(?:of\s+)?{a}|(?:{MES[m]})[a-z.]*\s+0?{d}(?:st|nd|rd|th)?,?\s+{a}', t):
        return 2
    hay = re.search(rf'(?:{MES[m]})[a-zé.ç]*\s*(?:de\s+|,\s*|of\s+)?{a}|{a}[-/]{m}|{m}/{a}', t)
    return (1 if d else 2) if hay else 0


def cifras(t):
    """Las cifras de un resumen, sin páginas, apartados, años ni fechas."""
    t = re.sub(r'\(?\bpp?\.\s*[\dxvi]+(?:\s*(?:-|a|y|,)\s*[\dxvi]+)*\)?|\b\d{1,2}(?:\.º)? de (?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|sep?tiembre|octubre|noviembre|diciembre)|(?:sec\.|secci[oó]n(?:es)?|tabla|gr[aá]fico|figura|cap[ií]tulo|cap\.|art[ií]culos?|art\.|apartados?|fila|nota|§)\s*[\d.]+', '', t, flags=re.I)
    t = re.sub(r'\b(?:19|20)\d\d\s?[-–]\s?(?:(?:19|20)\d\d|\d\d)\b|\b\d{4}-\d\d(?:-\d\d)?\b|\b\d\d/\d\d/\d{4}\b|\bG(?:7|20)\b|arXiv \S+|\b(?:n\.º|n[uú]m\.|Paper|Working Paper) \d+|\b[A-Z]{2,}[ -]\d[\d/.-]*', '', t)
    out = []
    for m in re.finditer(r'(?<![\w.,])(\d[\d.,]*\d|\d)(\s?%)?', t):
        n = m[1].rstrip('.,')
        if (re.fullmatch(r'(19|20)\d\d', n) and not m[2]) or (len(n) == 1 and not m[2]) or n in out:
            continue
        out.append(n)
    return out


def formas(n):
    """Cómo puede venir escrita esa cifra en un documento de otra lengua."""
    e, _, d = n.partition(',')
    e = e.replace('.', '')
    f = {n, e + ('.' + d if d else ''), e + (',' + d if d else '')} | ({f'{e}{x}{d}0' for x in '.,'} if len(d) == 1 else set())
    if len(e) > 3:
        m = re.sub(r'(?<=\d)(?=(\d{3})+$)', '#', e)
        f |= {m.replace('#', x) + (y + d if d else '') for x in ('.', ',', ' ', '\u202f', '\xa0', '\u2009', '') for y in ('.', ',')}
    if re.fullmatch(r'\d+,0', n):
        f.add(n[:-2])
    if re.fullmatch(r'\d{1,3}\.\d{3}', n):  # 61.500 millones son 61.5 billion
        f |= {f'{int(e) / 1000:g} billion', f'{int(e) / 1000:g}bn'}
    return f


def faltan(lista, texto):
    t = re.sub(r'\s+', ' ', texto)
    esta = lambda x: re.search(r'(?<!\d)(?<!\d[.,])' + re.escape(x) + (r'(?!\d)(?![.,]\d)' if x[-1].isdigit() else ''), t, re.I) or (x.startswith('0.') and re.search(r'(?<!\d)' + re.escape(x[1:]) + r'(?!\d)', t))
    entera = lambda n: re.fullmatch(r'\d{1,3}\.\d{3}', n) and re.search(r'(?<!\d)' + n.replace('.', r'[., ]') + r'(?:[., ]\d{3}){2}(?!\d)', t)  # «43.463 millones», escrito 43,463,000,000
    return [n for n in lista if not any(esta(x) for x in formas(n)) and not entera(n)]


# ---------- documentos ----------
def de_pdf(b):
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(b)
        f.flush()
        try:
            t = subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, timeout=120).stdout.decode('utf-8', 'replace')
            i = subprocess.run(['pdfinfo', f.name], capture_output=True, timeout=30).stdout.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired:
            raise RuntimeError('el PDF tarda demasiado en leerse') from None
    titulo = re.search(r'^Title:\s*(.+)', i, re.M)
    return t, ' '.join(t.split('\f')[:4]) + ' ' + (titulo[1] if titulo else ''), i


def abrir(url):
    """Devuelve (texto, portada, datos con fechas, enlaces a PDF)."""
    b = pedir(url, espera=80, intentos=2)
    if b[:5] == b'%PDF-':
        return *de_pdf(b), []
    x = b.decode('utf-8', 'replace')
    cab = ' '.join(re.findall(r'<title[^>]*>(.*?)</title>', x, re.S | re.I)[:1] + re.findall(r'<meta[^>]+content="([^"]{4,300})"', x)[:40] + re.findall(r'<h1[^>]*>(.*?)</h1>', x, re.S | re.I)[:2])
    fechas = ' '.join(re.findall(r'(?:date\w*|published_time|issued)"?[^0-9]{1,40}(\d{4}[-/]\d\d[-/]\d\d)', x, re.I)[:8])
    pdf = [urllib.parse.urljoin(url, u.replace('&amp;', '&')) for u in dict.fromkeys(re.findall(r'(?:href|src)=["\']([^"\']+(?:\.pdf|/download|/bitstreams?/)[^"\']*)["\']', x, re.I))]
    t = limpiar(re.sub(r'<(script|style|svg)\b.*?</\1>', ' ', x, flags=re.S | re.I))
    return t, limpiar(cab) + ' ' + t[:6000], fechas, pdf


def de_doi(doi):
    """Título, fechas, primer autor y avisos editoriales, de Crossref o de DataCite."""
    try:
        m = pedir_json('https://api.crossref.org/works/' + urllib.parse.quote(doi), intentos=4)['message']
        a = (m.get('author') or m.get('editor') or [{}])[0]
        t = [limpiar(x) for x in (m.get('title') or [''])[:1] + (m.get('subtitle') or [])[:1]]
        return {'de': 'Crossref', 'titulos': [' '.join(t), t[0]], 'fechas': [f for f in (fecha_partes(m.get(k)) for k in ('published-online', 'published', 'published-print', 'issued', 'created')) if f],
                'autor': a.get('family') or a.get('name') or '', 'avisos': [x['type'] for x in m.get('updated-by') or [] if x.get('type') not in (None, 'new_version')], 'resumen': limpiar(m.get('abstract'))}
    except (RuntimeError, KeyError, ValueError):
        m = pedir_json('https://api.datacite.org/dois/' + urllib.parse.quote(doi), intentos=2)['data']['attributes']
        a = (m.get('creators') or [{}])[0]
        return {'de': 'DataCite', 'titulos': [limpiar(m['titles'][0]['title'])], 'fechas': [str(x['date'])[:10] for x in m.get('dates') or []] + [str(m.get('publicationYear') or '')], 'autor': a.get('familyName') or a.get('name') or '', 'avisos': [], 'resumen': limpiar(' '.join(x.get('description') or '' for x in m.get('descriptions') or []))}


def doi_registrado(doi):
    """Hay agencias, como la Oficina de Publicaciones de la UE, que no comparten sus fichas. El registro central dice si el DOI existe."""
    try:
        return pedir_json('https://doi.org/api/handles/' + urllib.parse.quote(doi) + '?type=URL', intentos=2).get('responseCode') == 1
    except (RuntimeError, ValueError):
        return False


def resumen_openalex(doi):
    try:
        a = pedir_json('https://api.openalex.org/works/doi:' + urllib.parse.quote(doi) + '?select=abstract_inverted_index', intentos=2).get('abstract_inverted_index') or {}
        return ' '.join(p for _, p in sorted((i, p) for p, l in a.items() for i in l))
    except (RuntimeError, ValueError):
        return ''


# ---------- una ficha ----------
def titulo_de(ref):
    m = re.search(r'\(\d{4}[^)]*\)\.\s+([\s\S]*)$', ref)
    return re.split(r'(?<=[.?!])\s+(?=[A-ZÁÉ])', m[1])[0].rstrip('.') if m else ref[:160]


def cotejar(pestana, cab, f, mezcla=()):
    g = lambda *n: next((celda(f, col(cab, x)).strip() for x in n if col(cab, x) >= 0), '')
    ref, titulo = g('Referencia APA'), g('Título') or titulo_de(g('Referencia APA'))
    fecha, url, texto_ficha = g('Fecha de publicación'), g('URL').split(' ')[0].rstrip(';,'), g('Ideas principales', 'Hallazgos', 'De qué trata')
    m = re.search(r'10\.\d{4,9}/[^\s;,]+', g('DOI') or ref)
    doi, si, no, texto, hay = m[0].rstrip('.') if m else '', [], [], '', False
    texto_ficha, quitado = sin_marcas(texto_ficha)
    if doi:
        try:
            d = de_doi(doi)
            texto = d['resumen'] or resumen_openalex(doi)
            igual = any(max(difflib.SequenceMatcher(None, norm(t), norm(titulo)).ratio(), cubre(t, ref + ' ' + titulo)) >= .85 for t in d['titulos'])
            hay = igual
            (si if igual else no).append(f'título {"igual" if igual else "distinto"} en {d["de"]}' + ('' if igual else f': «{d["titulos"][0][:120]}»'))
            if d['avisos']:
                no.append('aviso editorial en Crossref: ' + ', '.join(d['avisos']))
            if fecha and any(x == fecha or (len(fecha) < 10 and x.startswith(fecha)) for x in d['fechas']):
                si.append('fecha')
            elif fecha and any(x[:7] == fecha[:7] for x in d['fechas']):
                si.append('mes de publicación')
            else:
                no.append(f'fecha: en {d["de"]} es {d["fechas"][0] if d["fechas"] else "desconocida"}')
        except (RuntimeError, KeyError, ValueError, IndexError):
            hay_doi = doi_registrado(doi)
            (si if hay_doi else no).append('DOI registrado' if hay_doi else 'el DOI no está registrado en doi.org')
    isbn = isbn13(g('ISBN-13')) if pestana == 'Libros' else ''
    if isbn and not hay:  # muchos libros no tienen DOI: se pregunta por su ISBN en los catálogos
        donde = [s for s, l in registros(isbn)[0].items() if any(cubre(titulo.split('. ')[0], x[0]) >= .85 for x in l)]
        if donde:
            hay = True
            si.append('título, por su ISBN, en ' + ' y '.join(donde))
    numeros, pdf = cifras(texto_ficha), []
    fechada = any(x.startswith(('fecha', 'mes de')) for x in si)
    if url.startswith('http') and (not hay or not fechada and not doi or faltan(numeros, texto)):
        try:
            t, portada, datos, pdf = abrir(re.sub(r'^https://arxiv\.org/abs/', 'https://arxiv.org/pdf/', url))
            texto += ' ' + t
            if not hay:
                hay = cubre(titulo, portada) >= .9
                (si if hay else no).append('título, en el documento' if hay else 'el título no aparece en el documento enlazado')
            if not fechada:
                n = fecha_en(fecha, ' '.join((portada, datos, t[:200000]))) if fecha else -1
                if n >= 1 or not doi:
                    (si if n >= 1 else no).append('fecha' if n == 2 else 'mes de publicación' if n == 1 else 'la fecha no se ve en el documento')
        except (RuntimeError, ValueError, OSError) as x:
            if not hay:
                no.append(f'el enlace no se ha podido abrir ({str(x)[:60]})')
    elif not hay and not url:
        no.append('no tiene enlace ni DOI')
    for u in pdf[:5]:  # la página enlazada suele ser un resumen y las cifras están en el PDF, pero también enlaza otras ediciones
        if not faltan(numeros, texto):
            break
        try:
            t, portada, *_ = abrir(u)
            if seguido(titulo, portada):
                texto += ' ' + t
        except (RuntimeError, ValueError, OSError):
            pass
    if not numeros:
        si.append('sin cifras que comprobar') if texto_ficha else no.append('la ficha no tiene hallazgos comprobados')
    elif len(texto) < 400:
        no.append(('su única cifra' if len(numeros) == 1 else f'las {len(numeros)} cifras') + ': no se ha podido leer ningún texto')
    else:
        q = faltan(numeros, texto)
        if len(q) < len(numeros):
            si.append('su única cifra' if len(numeros) == 1 else f'{len(numeros) - len(q)} de {len(numeros)} cifras')
        if q:
            no.append('cifras sin encontrar: ' + ', '.join(q[:12]))
    if mezcla:
        no.append(f'sus hallazgos mezclan los de {"otro documento, en la fila" if len(mezcla) == 1 else "otros documentos, en las filas"} ' + ' y '.join(mezcla))
    if quitado and texto_ficha:
        si.append(f'en la web no saldrán {quitado} frases que la ficha marca sin comprobar' if quitado > 1 else 'en la web no saldrá una frase que la ficha marca sin comprobar')
    return 'Pasa' if hay and not no else 'Falta algo' if hay else 'Sin comprobar', '; '.join(dict.fromkeys(si)), '; '.join(dict.fromkeys(no))


PASAJERO = re.compile(r'\((?:408|425|429|5\d\d) de |\(sin respuesta')


def pendientes(tabs, dia=''):
    """Las fichas sin decidir que nadie ha cotejado, que han cambiado desde entonces o que fallaron hace una semana por la red."""
    vistas, hace = {}, str(dt.date.fromisoformat(dia) - dt.timedelta(7)) if dia else ''
    for f in (tabs.get(PESTANA) or [[]])[1:]:  # si una ficha sale dos veces, vale la última
        repetir = celda(f, 3) == 'Sin comprobar' and PASAJERO.search(celda(f, 5)) and celda(f, 6).lstrip("'") <= hace
        vistas[(celda(f, 0), celda(f, 1).lstrip("'"))] = '' if repetir else celda(f, 7).lstrip("'")
    for n in ('Registro', 'Informes', 'Libros'):
        if n not in tabs:
            continue
        cab, mezcla = tabs[n][0], {}
        for i, f in enumerate(tabs[n][1:], 2):  # las semillas desdobladas dicen en qué fila están sus hallazgos
            for m in re.findall(r'mezclados en la fila (\d+)', ' '.join(map(str, f))):
                mezcla.setdefault(int(m), []).append(str(i))
        iv, iw, ik, it = col(cab, 'Validación'), col(cab, 'Estado web'), col(cab, 'ISBN-13' if n == 'Libros' else 'Clave de duplicado'), col(cab, 'Título')
        for i, f in enumerate(tabs[n][1:], 2):
            if not any(str(c).strip() for c in f) or norm(celda(f, iv)) or norm(celda(f, iw)).startswith(('descartado', 'duplicado')):
                continue
            titulo = celda(f, it) or titulo_de(celda(f, col(cab, 'Referencia APA')))
            clave = celda(f, ik).strip() or titulo
            if vistas.get((n, clave)) != huella(f):
                yield n, i, cab, f, clave, titulo, mezcla.get(i, ())


def sin_fila(tabs):
    """Las series y revistas que se vigilan y no están en Validación_web, listas para añadir."""
    if WEB not in tabs:
        return []
    ya = {(norm(celda(f, 0)), celda(f, 1).strip().lstrip("'")) for f in tabs[WEB][1:]}
    C, V = leer(RAIZ / 'datos' / 'base' / 'series.json'), leer(RAIZ / 'datos' / 'base' / 'revistas.json')
    nombre = {r['issn']: r.get('t') or r['n'] for r in leer(RAIZ / 'ingesta' / 'fuentes.json')['revistas']}
    todas = [('Serie', x['id'], x['nombre'], x['url']) for x in C['series'] + C['contexto']] + [('Revista', x['issn'], nombre.get(x['issn'], x['issn']), x['url']) for x in V['revistas']]
    return [[t, "'" + i, n, u, '', '', ''] for t, i, n, u in todas if (norm(t), i) not in ya]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rutas', nargs='+', help='ficheros con las respuestas del conector, o la carpeta donde están')
    ap.add_argument('--max', type=int, default=40, help='cuántas fichas se cotejan como mucho')
    ap.add_argument('--salida', default='escrituras.json', help='fichero con lo que hay que escribir en la hoja')
    a = ap.parse_args()
    try:
        tabs = leer_pestanas(a.rutas)
    except Alto as x:
        sys.exit(f'No se prepara nada: {x}.')
    if not shutil.which('pdftotext'):
        sys.exit('No se prepara nada: falta pdftotext, del paquete poppler-utils. Sin él, los PDF quedarían como no comprobados.')
    todas = list(pendientes(tabs, str(hoy())))
    with cf.ThreadPoolExecutor(6) as ex:
        r = list(ex.map(lambda x: (*x[:6], *cotejar(x[0], x[2], x[3], x[6])), todas[:a.max]))
    for n, i, _, _, _, titulo, res, si, no in r:
        print(f'{n} {i} | {res} | {titulo[:70]} | {si} | {no}')
    filas = {PESTANA: [[n, "'" + clave, titulo[:200], res, si, no, "'" + str(hoy()), "'" + huella(f)] for n, _, _, f, clave, titulo, res, si, no in r], WEB: sin_fila(tabs)}
    salida = []
    for n, v in filas.items():
        libre = len(tabs.get(n) or [CAB]) + 1
        if v:
            salida.append({'range': f'{n}!A{libre}:{"H" if n == PESTANA else "G"}{libre + len(v) - 1}', 'values': v})
    Path(a.salida).write_text(json.dumps(salida, ensure_ascii=False), encoding='utf-8')
    print(f'{len(r)} fichas cotejadas; quedan {len(todas) - len(r)}. ' + ('Por escribir: ' + ', '.join(x['range'] for x in salida) + f', en {a.salida}.' if salida else 'Nada que escribir en la hoja.'))


if __name__ == '__main__':
    main()
