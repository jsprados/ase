#!/usr/bin/env python3
"""El PDF del día se hace otra vez si cambia su edición, y al cerrarse el día. No cada vez que entra una pieza: cada PDF rehecho se queda
para siempre en la rama «boletines». No necesita Chrome ni la web construida.

  python3 pruebas/boletin.py
"""
import contextlib
import copy
import io
import re
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / 'prensa')]
import boletin as B  # noqa: E402

fallos = []


def es(que, hay, debe=True):
    if hay != debe:
        fallos.append(f'{que}: hay {str(hay)[:160]!r} y debía haber {str(debe)[:160]!r}')


with contextlib.redirect_stdout(io.StringIO()):
    dias, por_id, ediciones = B.C.cargar()
    ultimo = max(d for d in ediciones if d >= B.PRIMERO)


def compuesto(cambia=lambda X, ed: None, lengua='es', dia_de_hoy=ultimo):
    X, ed = copy.deepcopy(dias[ultimo]), copy.deepcopy(ediciones[ultimo])
    cambia(X, ed)
    B.fecha_de_hoy = lambda: dia_de_hoy
    return B.composicion(B.Numero(ultimo, {**dias, ultimo: X}, por_id, {**ediciones, ultimo: ed}, []), lengua)


def entra_una(X, ed):
    X['piezas'].append({**X['piezas'][0], 'titulo': 'Una pieza que entra a media mañana', 'idioma': 'pt'})
    X['pases'] = [*(X.get('pases') or []), {'hora': f'{ultimo}T12:50:48+01:00', 'nuevas': 1}]


def se_corrige(X, ed):
    ed['piezas'][0]['titular'] += ' de Europa'


manana = '9999-12-31'
for l in ('es', 'en') if (B.idioma.EN / 'ediciones' / f'{ultimo}.json').exists() else ('es',):
    antes, luego = compuesto(lengua=l), compuesto(entra_una, l)
    es(f'{l}: la pieza nueva sale en la lista', luego.count('Una pieza que entra a media mañana'), 1)
    es(f'{l}: con el día abierto, una pieza nueva no obliga a rehacerlo', B.huella(luego), B.huella(antes))
    es(f'{l}: una corrección sí', B.huella(compuesto(se_corrige, l)) != B.huella(antes))
    B.C.RETIRADAS['0' * 10] = {'dia': ultimo, 'fecha': ultimo, 'titulo': 'x', 'fuente': 'x', 'url': 'x', 'motivo': 'x'}
    es(f'{l}: retirar una pieza de ese día, también', B.huella(compuesto(lengua=l)) != B.huella(antes))
    del B.C.RETIRADAS['0' * 10]
    es(f'{l}: el recuento dice su hora', bool(re.search(r'12:50', luego)))
    cerrado = compuesto(entra_una, l, manana)
    es(f'{l}: al cerrarse el día se rehace, con todo lo que entró', B.huella(cerrado) != B.huella(luego))
    es(f'{l}: y ya no dice la hora', bool(re.search(r'12:50', cerrado)), False)
    es(f'{l}: con el día cerrado, cualquier cambio cuenta', B.huella(cerrado) != B.huella(compuesto(lengua=l, dia_de_hoy=manana)))

# El arreglo de accesibilidad, con un PDF mínimo: un fondo sin marcar, un texto marcado, una lista mal formada y un enlace sin texto.
# pikepdf no es obligatorio: donde no está, el boletín sale como lo hace Chrome y esto no se prueba.
if B.accesible:
    from pikepdf import Array, Dictionary, Name, Pdf, String, parse_content_stream
    with tempfile.TemporaryDirectory() as tmp:
        f, U = Path(tmp) / 'x.pdf', 'https://www.ase.es/resena/abc/'
        with Pdf.new() as pdf:
            p = pdf.add_blank_page(page_size=(200, 200))
            p.Contents = pdf.make_stream(b'0.5 g 0 0 50 50 re f /P <</MCID 0>> BDC BT /F1 9 Tf (hola) Tj ET EMC 0 0 9 9 re W n BT /F1 9 Tf (adorno) Tj ET')
            p.Annots = Array([pdf.make_indirect(Dictionary(Type=Name.Annot, Subtype=Name.Link, Rect=Array([0, 0, 9, 9]), A=Dictionary(S=Name.URI, URI=String(U))))])
            raiz = pdf.make_indirect(Dictionary(Type=Name.StructTreeRoot))
            li = pdf.make_indirect(Dictionary(Type=Name.StructElem, S=Name.LI, Pg=p.obj))
            li.K = Array([pdf.make_indirect(Dictionary(Type=Name.StructElem, S=Name.Link, P=li, K=0))])
            raiz.K = pdf.make_indirect(Dictionary(Type=Name.StructElem, S=Name.L, P=raiz, K=Array([li])))
            pdf.Root.StructTreeRoot = raiz
            pdf.save(f)
        B.accesible.arreglar(f, f'<a href="{U}">El <b>titular</b> &amp; más</a><a href="{U}">Leer</a>', 'ASE, número 1', 'es')
        with Pdf.open(f) as pdf:
            ops = [str(x.operator) for x in parse_content_stream(pdf.pages[0])]
            es('los adornos quedan marcados y lo demás no cambia', ' '.join(ops), 'g BMC re f EMC BDC BT Tf Tj ET EMC re W n BMC BT Tf Tj ET EMC')
            es('cada enlace dice adónde lleva', str(pdf.pages[0].Annots[0].Contents), 'El titular & más')
            es('la lista lleva su contenido en un LBody', [str(x.S) for x in pdf.Root.StructTreeRoot.K.K[0].K], ['/LBody'])
            with pdf.open_metadata() as m:
                es('título y lengua en los metadatos, sin declararse conforme', (m['dc:title'], 'es' in str(m['dc:language']), 'pdfuaid:part' in m), ('ASE, número 1', True, False))
        # Si el arreglo falla, queda el PDF de Chrome, se dice y no se da por arreglado.
        B._imprimir = lambda h, destino: (destino.write_bytes(b'%PDF-roto'), (2, 9))[1]
        with contextlib.redirect_stdout(io.StringIO()) as dicho:
            r = B.imprimir('<html lang="es"><title>x</title>', f)
        es('si el arreglo falla, queda el PDF de Chrome y se dice', (r, f.read_bytes(), 'AVISO x.pdf' in dicho.getvalue(), [x.name for x in Path(tmp).iterdir()]), ((2, 9, False), b'%PDF-roto', True, ['x.pdf']))
    es('el texto de los enlaces: el de la obra en una imagen, la fuente en una infografía', B.accesible.rotulos('<a href="u"><img alt="Portada de «El libro»"></a><a href="u">Leer</a><i data-g="{&quot;url&quot;:&quot;v&quot;,&quot;fuente&quot;:&quot;INE&quot;}"></i>'), {'u': 'El libro', 'v': 'INE'})

if fallos:
    sys.exit('Fallan:\n- ' + '\n- '.join(fallos))
print('Boletín correcto: el PDF del día se rehace si cambia su edición y al cerrarse el día')
