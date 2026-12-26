"""Lo que le falta al PDF que hace Chrome para que lo lea bien un lector de pantalla: metadatos, un texto en cada enlace, listas
bien formadas y los adornos marcados como adornos. Con eso pasa todas las comprobaciones automáticas de PDF/UA-1 (veraPDF) menos la 5-1,
la que pide declararse conforme: no se declara, porque afirmarlo exige que una persona revise las alternativas y el orden de lectura.
Necesita pikepdf. Si no está, el PDF sale como lo hace Chrome.
"""
import html
import json
import re

from pikepdf import Array, Dictionary, Name, ObjectStreamMode, Operator, Pdf, String, parse_content_stream, unparse_content_stream

CAMINO, PINTA = {'m', 'l', 'c', 'v', 'y', 'h', 're', 'W', 'W*'}, {'f', 'F', 'f*', 'S', 's', 'B', 'B*', 'b', 'b*'}


def rotulos(h):
    """El texto de cada enlace de la página, por su dirección. Si hay varios con la misma, vale el más largo. De una imagen, el título de
    la obra que enseña. Las infografías las dibuja el navegador, así que su fuente se saca de los datos."""
    r, pares = {}, []
    for u, t in re.findall(r'<a\b[^>]*?href="([^"]*)"[^>]*>([\s\S]*?)</a>', h):
        alt = re.search(r'alt="([^"]*)"', t)
        t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)).strip()
        pares.append((u, t or (re.sub(r'^.*?[«“](.+)[»”].*$', r'\1', alt[1]) if alt else '')))
    for g in re.findall(r'data-g="([^"]*)"', h):
        g = json.loads(html.unescape(g))
        pares.append((g.get('url') or '', g.get('fuente') or ''))
    for u, t in pares:
        u, t = html.unescape(u), html.unescape(t)
        if len(t) > len(r.get(u, '')):
            r[u] = t
    return r


def enlaces(pdf, textos):
    for p in pdf.pages:
        for a in p.obj.get('/Annots') or []:
            if a.get('/Subtype') == Name.Link and '/Contents' not in a:
                u = str(a.get('/A', {}).get('/URI', ''))
                a.Contents = String(textos.get(u) or textos.get(u.rstrip('/')) or u or 'Enlace')


def listas(pdf):
    """En una lista, cada elemento lleva su contenido dentro de un LBody."""
    def baja(n):
        if not isinstance(n, Dictionary):
            return
        k = n.get('/K')
        hijos = list(k) if isinstance(k, Array) else [k] if k is not None else []
        if n.get('/S') == Name.LI and any(not isinstance(x, Dictionary) or x.get('/S') not in (Name.Lbl, Name.LBody) for x in hijos):
            cuerpo = pdf.make_indirect(Dictionary(Type=Name.StructElem, S=Name.LBody, P=n, K=Array(hijos)))
            if '/Pg' in n:
                cuerpo.Pg = n.Pg
            for x in hijos:
                if isinstance(x, Dictionary) and '/P' in x:
                    x.P = cuerpo
            n.K = Array([cuerpo])
        for x in hijos:
            if isinstance(x, Dictionary) and '/S' in x:
                baja(x)
    baja(pdf.Root.StructTreeRoot.K if isinstance(pdf.Root.StructTreeRoot.K, Dictionary) else pdf.Root.StructTreeRoot.K[0])


def adornos(pdf):
    """Fondos, rayas y demás trazos que no son contenido: se marcan como artefactos para que nadie los lea."""
    abre, cierra = ([Name.Artifact], Operator('BMC')), ([], Operator('EMC'))
    for p in pdf.pages:
        sale, camino, texto, hondo = [], [], None, 0
        for x in parse_content_stream(p):
            op = str(x.operator) if hasattr(x, 'operator') else 'BI'
            y = x if op == 'BI' else (x.operands, x.operator)
            if op in ('BDC', 'BMC'):
                hondo += 1
            elif op == 'EMC':
                hondo -= 1
            if texto is not None:  # dentro de BT … ET: se decide al cerrarlo
                texto[0].append(y)
                texto[1] |= op in ('BDC', 'BMC')
                if op == 'ET':
                    sale += texto[0] if texto[1] else [abre, *texto[0], cierra]
                    texto = None
                continue
            if op == 'BT' and not hondo:
                texto = [[y], False]
            elif op in CAMINO:
                camino.append(y)
            elif op in PINTA or op == 'n':
                sale += [abre, *camino, y, cierra] if op != 'n' and not hondo else [*camino, y]
                camino = []
            elif op in ('Do', 'sh', 'BI') and not hondo:
                sale += [abre, y, cierra]
            else:
                sale.append(y)
        p.Contents = pdf.make_stream(unparse_content_stream(sale + camino))


def arreglar(ruta, h, titulo, lengua):
    """Lo deja en el mismo fichero. `h` es la página de la que salió el PDF. Si algo falla, el PDF de Chrome se queda como estaba."""
    nuevo = ruta.with_suffix('.ua')
    with Pdf.open(ruta) as pdf:
        enlaces(pdf, rotulos(h))
        listas(pdf)
        adornos(pdf)
        with pdf.open_metadata(set_pikepdf_as_editor=False, update_docinfo=False) as m:
            m['dc:title'], m['dc:language'] = titulo, {lengua}
        pdf.save(nuevo, object_stream_mode=ObjectStreamMode.generate, compress_streams=True)
    nuevo.replace(ruta)
