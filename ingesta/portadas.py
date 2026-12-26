#!/usr/bin/env python3
"""Portadas de libros e informes y primeras páginas de artículos, solo si su licencia permite enseñarlas.

  python3 ingesta/portadas.py                         # lo que falta, empezando por lo reseñado; para a los 150 segundos
  python3 ingesta/portadas.py --dia 2026-12-23        # solo lo reseñado ese día
  python3 ingesta/portadas.py anadir ID imagen.jpg --licencia "Con permiso de la editorial" --fuente https://…

Busca la licencia en la ficha, en arXiv, en OpenAlex y en el propio documento. Si es Creative Commons, de dominio público o
una licencia abierta de la Administración, guarda la portada o la primera página entera, en pequeño, con su licencia y el
enlace de donde sale. Si no lo es, no guarda nada: la web dibuja entonces una portada propia. Las imágenes se sirven
desde www.ase.es, nunca desde la editorial, para no entregarle la dirección IP de quien visita la web.
Necesita pdftotext y pdftoppm, del paquete poppler-utils.
"""
import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

from comun import EDICIONES, RAIZ, consulta, hoy, limpiar, norm, pedir, pedir_json

CARPETA = RAIZ / 'datos' / 'portadas'
INDICE, ESTADO = CARPETA / 'indice.json', RAIZ / 'datos' / 'estado' / 'portadas.json'
ANCHO = 420
REINTENTO = 45  # días que se espera antes de volver a mirar una obra sin licencia
MAXIMO = 45_000_000

# ---------- licencias ----------
CC = re.compile(r'creativecommons\.org/(?:licenses/(by(?:-nc)?(?:-sa|-nd)?)/(\d\.\d)(?:/(igo|[a-z]{2})\b(?!/?\w))?|publicdomain/(zero|mark)/(1\.0))', re.I)
CC_TEXTO = re.compile(r'\bCC[\s-]+(BY(?:[\s-]*-?\s*NC)?(?:[\s-]*-?\s*(?:SA|ND))?)(?:\s+(\d\.\d))?(?:\s+(IGO))?\b')
CC_NOMBRE = re.compile(r'(?:Creative Commons|Licencia|License|Licence)?\s*(?:Attribution|Atribución|Reconocimiento|Attribuzione|Namensnennung|Atribuição)((?:[\s–-]+(?:Non[\s-]?Commercial|No[\s-]?Comercial|Non commerciale|Nicht kommerziell|Não Comercial|No[\s-]?Derivatives|No[\s-]?Derivs|Sin[\s-]?Obra[\s-]?Derivada|SinDerivadas|Non opere derivate|Keine Bearbeitungen?|Sem Derivações|Share[\s-]?Alike|Compartir[\s-]?Igual)){0,2})[\s,]+(\d\.\d)', re.I)


def nombre_cc(cual, version='', extra=''):
    return ' '.join(x for x in ('CC', cual.upper(), version, 'IGO' if extra.lower() == 'igo' else extra.upper()) if x)


def licencia(texto):
    """(nombre, enlace) de la licencia abierta que declara un texto, o None. No se deduce de «acceso abierto»."""
    t = re.sub(r'\s+', ' ', str(texto or ''))
    if m := CC.search(t):
        if m[4]:
            return ('CC0 1.0' if m[4].lower() == 'zero' else 'Dominio público', f'https://creativecommons.org/publicdomain/{m[4].lower()}/1.0/')
        return nombre_cc(m[1], m[2], m[3] or ''), f'https://creativecommons.org/licenses/{m[1].lower()}/{m[2]}/' + (m[3].lower() + '/' if m[3] else '')
    if m := re.fullmatch(r'\s*cc-(by(?:-nc)?(?:-sa|-nd)?)\s*', t, re.I):
        return nombre_cc(m[1]), ''
    if re.fullmatch(r'\s*(cc0|public-domain|pd)\s*', t, re.I):
        return ('CC0' if '0' in t else 'Dominio público'), ''
    if m := CC_TEXTO.search(t):
        c = re.sub(r'[\s-]+', '-', m[1]).upper().replace('BYNC', 'BY-NC')
        return nombre_cc(c, m[2] or '', m[3] or ''), f'https://creativecommons.org/licenses/{c.lower()}/{m[2]}/' + ('igo/' if m[3] else '') if m[2] else ''
    if m := CC_NOMBRE.search(t):
        n = norm(m[1])
        c = 'by' + ('-nc' if re.search(r'non|no[\s-]?comercial|nicht|nao comercial', n) and re.search(r'com', n) or 'kommerziell' in n else '') + ('-nd' if re.search(r'deriv|keine', n) else '-sa' if re.search(r'share|compartir', n) else '')
        return nombre_cc(c, m[2]), f'https://creativecommons.org/licenses/{c}/{m[2]}/'
    if re.search(r'Open Government Licence(?: v?3\.0)?', t):
        return 'Open Government Licence v3.0', 'https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/'
    return None


def licencia_del_documento(texto):
    """La licencia que el documento declara para sí mismo. Una mención suelta, como el crédito de una figura ajena, no vale."""
    t = re.sub(r'\s+', ' ', texto)
    for m in re.finditer(r'\b(?:licen[sc]|lizen[sz]|creativecommons\.org/licenses|creativecommons\.org/publicdomain|open government licence)', t, re.I):
        trozo = t[max(m.start() - 160, 0):m.end() + 260]
        if re.search(r'\b(?:figure|fig\.|table|photo|image|figura|imagen|foto|abbildung|source:|fuente:)\s', t[max(m.start() - 90, 0):m.start()], re.I):
            continue
        if (l := licencia(trozo)) and re.search(r'\b(?:this|the) (?:work|report|publication|article|book|paper|document|chapter|material|title)|\b(?:est[ae]|la|el) (?:obra|informe|publicaci[oó]n|art[ií]culo|libro|documento|texto)|open access|acceso abierto|accès libre|quest[ao] (?:opera|volume)|dieses? (?:werk|buch|publikation)|est[ae] (?:obra|livro|trabalho)|cette? (?:œuvre|publication|ouvrage)|©|copyright|licensed under|distributed under|under the terms|published under|bajo (?:una |la )?licencia', trozo, re.I):
            return l
    return None


# ---------- obras ----------
def obras():
    """Todo lo que la web enseña con portada: (id, datos). Primero lo reseñado, de lo más nuevo a lo más viejo."""
    piezas, l, vistos, sin = {}, [], set(), {x['id'] for x in json.loads((RAIZ / 'datos' / 'base' / 'retiradas.json').read_text(encoding='utf-8'))}
    for f in sorted((RAIZ / 'datos' / 'archivo').glob('*/*.json')):
        d = json.loads(f.read_text(encoding='utf-8'))
        for p in d['piezas']:
            if p['id'] not in sin:
                piezas[p['id']] = {**p, 'dia': d['dia']}

    def suma(i, o):
        if i not in vistos:
            vistos.add(i)
            l.append((i, o))
    for f in sorted(EDICIONES.glob('*.json'), reverse=True):
        x = json.loads(f.read_text(encoding='utf-8'))
        for r in x['piezas']:
            if r['id'] in piezas:
                suma(r['id'], {**piezas[r['id']], **(r.get('corrige') or {}), 'edicion': x['dia']})
    base = lambda n: json.loads((RAIZ / 'datos' / 'base' / n).read_text(encoding='utf-8'))['obras']
    for o in base('colecciones.json'):
        suma('libro-' + o['id'], {'titulo': o['titulo'], 'apartado': 'libros', 'doi': o.get('doi'), 'url': o['url'], 'licencia': o.get('licencia'), 'isbn': o['isbn'][0]})
    for i, p in sorted(piezas.items(), key=lambda x: x[1]['dia'], reverse=True):
        if p['apartado'] in ('libros', 'informes') or (p['apartado'] == 'encuestas' and not re.search(r'zenodo|figshare|dataverse|mendeley|sciencedb', p['url'] + norm(p['fuente']))):
            suma(i, p)
    for o in base('biblioteca.json'):
        suma('obra-' + o['clave'], {'titulo': o['titulo'], 'apartado': {'libro': 'libros', 'informe': 'informes'}.get(o['tipo'], 'articulos'), 'doi': o.get('doi'), 'url': o.get('url_abierta') or (f'https://doi.org/{o["doi"]}' if o.get('doi') else ''), 'pdf': o.get('url_abierta'), 'licencia': o.get('licencia'), 'capitulo': o['tipo'] == 'capítulo'})
    return l


def de_arxiv(i):
    x = pedir(consulta('https://oaipmh.arxiv.org/oai', verb='GetRecord', identifier='oai:arXiv.org:' + i, metadataPrefix='arXiv'), intentos=2).decode('utf-8', 'replace')
    m = re.search(r'<license>\s*([^<\s]+)', x)
    return licencia(m[1]) if m else None


def donde(o):
    """La licencia declarada y las direcciones donde puede estar el PDF, de mejor a peor."""
    lic, pdf, doi = licencia(o.get('licencia')), [], (o.get('doi') or '').lower()
    ax = re.search(r'arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})', o.get('url') or '') or re.search(r'10\.48550/arxiv\.(\d{4}\.\d{4,5})', doi)
    if ax:
        return lic or de_arxiv(ax[1]), [f'https://arxiv.org/pdf/{ax[1]}']
    if o.get('pdf') and re.search(r'\.pdf\b|/pdf/|bitstream|download', o['pdf']):
        pdf.append(o['pdf'])
    if doi:
        try:
            x = pedir_json('https://api.openalex.org/works/doi:' + urllib.parse.quote(doi) + '?select=best_oa_location,primary_location,locations', intentos=2)
            for s in [x.get('best_oa_location'), x.get('primary_location')] + (x.get('locations') or []):
                if s:
                    lic = lic or licencia(s.get('license'))
                    if s.get('pdf_url'):
                        pdf.append(s['pdf_url'])
        except (RuntimeError, ValueError):
            pass
        if not lic or not pdf:
            try:
                m = pedir_json('https://api.crossref.org/works/' + urllib.parse.quote(doi), intentos=2)['message']
                lic = lic or next((y for y in (licencia(v.get('URL')) for v in m.get('license') or []) if y), None)
                pdf += [v['URL'] for v in m.get('link') or [] if 'pdf' in v.get('content-type', '')]
            except (RuntimeError, ValueError, KeyError):
                pass
    return lic, list(dict.fromkeys(u for u in pdf if u.startswith('https://')))


def de_la_pagina(o):
    """En la página de la obra: licencia declarada en sus metadatos, PDF que ofrece e imagen de cubierta."""
    url = o.get('url') or ''
    if not url.startswith('https://'):
        return None, [], ''
    x = pedir(url, intentos=2)
    if x[:5] == b'%PDF-':
        return None, [url], ''
    x = x.decode('utf-8', 'replace')
    abs_ = lambda u: urllib.parse.urljoin(url, u.replace('&amp;', '&'))
    metas = ' '.join(re.findall(r'<(?:link|meta|a)\b[^>]*(?:rel=["\']license|dc\.?rights|citation_license|creativecommons\.org)[^>]*>', x, re.I))
    pdf = re.findall(r'citation_pdf_url["\'][^>]*content=["\']([^"\']+)', x, re.I) + re.findall(r'content=["\']([^"\']+)["\'][^>]*citation_pdf_url', x, re.I)
    pdf += [u for u in re.findall(r'href=["\']([^"\'#]+\.pdf(?:\?[^"\']*)?)["\']', x, re.I)][:3]
    img = re.search(r'<img[^>]+(?:class|id|alt)=["\'][^"\']*(?:cover|cubierta|portada|copertina|capa|couverture)[^"\']*["\'][^>]*>', x, re.I)
    src = re.search(r'src=["\']([^"\']+)', img[0]) if img else None
    og = re.search(r'property=["\']og:image["\'][^>]*content=["\']([^"\']+)', x, re.I) or re.search(r'content=["\']([^"\']+)["\'][^>]*property=["\']og:image', x, re.I)
    return licencia(metas), [abs_(u) for u in dict.fromkeys(pdf)], abs_((src or og)[1]) if (src or og) else ''


# ---------- imagen ----------
def cubre(titulo, texto):
    p = [w for w in re.findall(r'[a-z0-9]{4,}', norm(titulo))] or re.findall(r'[a-z0-9]+', norm(titulo))
    t = re.sub(r'[^a-z0-9]', '', norm(texto))
    return sum(w in t for w in p) / len(p) if p else 0


def de_pdf(b, o, destino):
    """Dibuja la primera página, si el documento es el que se busca. Devuelve lo que declara de su licencia."""
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'd.pdf'
        f.write_bytes(b)
        texto = lambda *a: subprocess.run(['pdftotext', *a, str(f), '-'], capture_output=True, timeout=60).stdout.decode('utf-8', 'replace')
        ini = texto('-l', '12')
        if cubre(o['titulo'], ini) < .7:
            raise ValueError('el PDF no parece ser esta obra')
        hojas = ini.split('\f')
        # los repositorios ponen delante una hoja suya: no es la portada de la obra
        n = 2 if re.search(r'this is (?:a|an|the) .{0,60}(?:version|copy) of|downloaded from|this version is available|para citar este documento', hojas[0][:1500], re.I) and len(hojas) > 2 and cubre(o['titulo'], hojas[1]) >= .7 else 1
        m = re.search(r'^Pages:\s*(\d+)', subprocess.run(['pdfinfo', str(f)], capture_output=True, timeout=30).stdout.decode('utf-8', 'replace'), re.M)
        fin = texto('-f', str(max(int(m[1]) - 2, 1))) if m and int(m[1]) > 12 else ''
        r = subprocess.run(['pdftoppm', '-f', str(n), '-l', str(n), '-singlefile', '-jpeg', '-jpegopt', 'quality=74,progressive=y,optimize=y', '-scale-to-x', str(ANCHO), '-scale-to-y', '-1', str(f), str(Path(tmp) / 'p')], capture_output=True, timeout=120)
        if not (Path(tmp) / 'p.jpg').exists():
            raise ValueError('no se puede dibujar: ' + r.stderr.decode('utf-8', 'replace')[-80:])
        shutil.move(Path(tmp) / 'p.jpg', destino)
        return licencia_del_documento('\f'.join(hojas[:6])) or licencia_del_documento(fin)


def de_imagen(b, destino):
    """Una cubierta que ya es imagen, al mismo tamaño que las demás. Hace falta Pillow."""
    import io

    from PIL import Image
    im = Image.open(io.BytesIO(b)).convert('RGB')
    if not 1.05 <= im.height / im.width <= 2 or im.width < 150:
        raise ValueError(f'la imagen no parece una cubierta ({im.width} por {im.height})')
    if im.width > ANCHO:
        im = im.resize((ANCHO, round(im.height * ANCHO / im.width)), Image.LANCZOS)
    im.save(destino, 'JPEG', quality=80, optimize=True, progressive=True)


def medidas(f):
    """Ancho y alto de un JPEG, sin bibliotecas."""
    b, i = f.read_bytes(), 2
    while i < len(b) - 9:
        if b[i] != 0xFF:
            i += 1
            continue
        if 0xC0 <= b[i + 1] <= 0xCF and b[i + 1] not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(b[i + 7:i + 9], 'big'), int.from_bytes(b[i + 5:i + 7], 'big')
        i += 2 + int.from_bytes(b[i + 2:i + 4], 'big')
    return 0, 0


def buscar(i, o):
    """Devuelve la ficha de la imagen, ya guardada, o lanza ValueError con el motivo de no tenerla."""
    destino = CARPETA / f'{i}.jpg'
    lic, pdf = donde(o)
    img, motivo = '', ''
    if not o.get('capitulo') and (not lic or not pdf or o['apartado'] == 'libros'):
        try:
            l2, p2, img = de_la_pagina(o)
            lic, pdf = lic or l2, list(dict.fromkeys(pdf + p2))
        except (RuntimeError, ValueError) as x:
            motivo = str(x)
    if not lic and o['apartado'] not in ('informes', 'encuestas', 'libros'):
        raise ValueError('sin licencia abierta')
    clase = 'cubierta' if o['apartado'] in ('libros', 'informes', 'encuestas') and not o.get('capitulo') else 'pagina'
    if lic and img and o['apartado'] == 'libros':  # con la licencia clara, la cubierta de su propia página es la buena
        try:
            de_imagen(pedir(img, intentos=2), destino)
            return ficha(i, 'cubierta', lic, img, destino)
        except (RuntimeError, ValueError, OSError, ImportError) as x:
            motivo = str(x)
    for u in pdf[:4]:
        try:
            b = pedir(u, espera=60, intentos=2)
            if b[:1024].find(b'%PDF-') < 0:
                raise ValueError('lo enlazado no es un PDF')
            if len(b) > MAXIMO:
                raise ValueError('PDF demasiado grande')
            dentro = de_pdf(b, o, destino)
            if not (lic or dentro):
                destino.unlink(missing_ok=True)
                raise ValueError('sin licencia abierta')
            return ficha(i, clase, dentro if dentro and dentro[1] else lic or dentro, u, destino)
        except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as x:
            motivo = str(x)[:120]
    raise ValueError(('sin licencia abierta' if not lic else motivo or 'sin PDF abierto'))


def ficha(i, clase, lic, url, f):
    w, h = medidas(f)
    if w < 100 or not .9 <= h / w <= 2.2:
        f.unlink(missing_ok=True)
        raise ValueError(f'la página no tiene forma de portada ({w} por {h})')
    return {'f': f.name, 'k': clase, 'l': lic[0], **({'lu': lic[1]} if lic[1] else {}), 'u': url, 'w': w, 'h': h, 'd': str(hoy())}


def guardar(ind, est):
    CARPETA.mkdir(parents=True, exist_ok=True)
    INDICE.write_text(json.dumps(dict(sorted(ind.items())), ensure_ascii=False, indent=0) + '\n', encoding='utf-8')
    ESTADO.write_text(json.dumps(dict(sorted(est.items())), ensure_ascii=False, indent=0) + '\n', encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('orden', nargs='?', choices=['anadir'])
    ap.add_argument('id', nargs='?')
    ap.add_argument('imagen', nargs='?')
    ap.add_argument('--licencia')
    ap.add_argument('--fuente')
    ap.add_argument('--dia', help='solo lo reseñado ese día')
    ap.add_argument('--segundos', type=int, default=150)
    ap.add_argument('--quedan', action='store_true', help='solo dice si hay obras por mirar: sale con 0 si las hay')
    a = ap.parse_args()
    leer = lambda f: json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    ind, est = leer(INDICE), leer(ESTADO)
    if a.orden == 'anadir':
        todas = dict(obras())
        if a.id not in todas or not a.imagen or not a.licencia or not str(a.fuente).startswith('https://'):
            sys.exit('Hacen falta un ID que esté en la web, la imagen, --licencia y --fuente con https')
        CARPETA.mkdir(parents=True, exist_ok=True)
        de_imagen(Path(a.imagen).read_bytes(), CARPETA / f'{a.id}.jpg')
        ind[a.id] = ficha(a.id, 'cubierta' if todas[a.id]['apartado'] in ('libros', 'informes', 'encuestas') else 'pagina', (a.licencia, ''), a.fuente, CARPETA / f'{a.id}.jpg')
        est.pop(a.id, None)
        guardar(ind, est)
        return print('Añadida:', todas[a.id]['titulo'][:80])
    sin_mirar = lambda i: i not in ind and not (i in est and (hoy() - dt.date.fromisoformat(est[i]['d'])).days < REINTENTO)
    if a.quedan:
        n = sum(sin_mirar(i) for i, _ in obras())
        print(n, 'obras por mirar')
        sys.exit(0 if n else 1)
    if not shutil.which('pdftoppm') or not shutil.which('pdftotext'):
        sys.exit('Falta el paquete poppler-utils')
    CARPETA.mkdir(parents=True, exist_ok=True)
    fin, nuevas, n = time.monotonic() + a.segundos, 0, 0
    por_doi = {}
    for i, o in obras():
        doi = (o.get('doi') or '').lower()
        if i in ind:
            por_doi.setdefault(doi, i)
            continue
        if a.dia and o.get('edicion') != a.dia:
            continue
        if not sin_mirar(i):
            continue
        if time.monotonic() > fin:
            print('Se acabó el tiempo: el resto queda para la próxima')
            break
        n += 1
        if doi and doi in por_doi:  # la misma obra ya tiene imagen en otro sitio de la web
            ind[i] = ind[por_doi[doi]]
            nuevas += 1
            continue
        try:
            ind[i] = buscar(i, o)
            por_doi.setdefault(doi, i)
            est.pop(i, None)
            nuevas += 1
            print(f'  {ind[i]["l"]:<18} {ind[i]["k"]:<9} {limpiar(o["titulo"])[:80]}')
        except Exception as x:  # noqa: BLE001. Una obra que falla no para a las demás
            est[i] = {'d': str(hoy()), 'por': str(x)[:120]}
        if n % 10 == 0:
            guardar(ind, est)
    guardar(ind, est)
    print(f'Portadas: {nuevas} nuevas de {n} obras miradas; {len(ind)} en total')


if __name__ == '__main__':
    main()
