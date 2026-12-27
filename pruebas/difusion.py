#!/usr/bin/env python3
"""El aviso a los buscadores, contra un IndexNow de mentira, y las páginas que orientan a quien llega de una cita antigua. No sale nada a internet.

  python3 construir.py && python3 pruebas/difusion.py
"""
import contextlib
import http.server
import io
import json
import os
import re
import sys
import threading
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / 'ingesta')]
llega, fallos, SITIO = [], [], RAIZ / '_site'
CLAVE = 'prueba-0123456789'
publicado = {'clave': CLAVE, 'mapa': ''}


def mira(que, bien):
    if not bien:
        fallos.append(que)


class Mentira(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _da(self, codigo, t=''):
        self.send_response(codigo)
        self.end_headers()
        self.wfile.write(t.encode())

    def do_GET(self):
        self._da(200, publicado['mapa']) if self.path == '/sitemap.xml' else self._da(200, publicado['clave']) if self.path == f'/{CLAVE}.txt' else self._da(404)

    def do_POST(self):
        llega.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        self._da(202)


s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Mentira)
threading.Thread(target=s.serve_forever, daemon=True).start()
os.environ['ASE_WEB'], os.environ['INDEXNOW_API'] = [f'http://127.0.0.1:{s.server_port}'] * 2
import buscadores as Q  # noqa: E402

u = lambda r, d: f'<url><loc>https://www.ase.es/{r}</loc>' + (f'<lastmod>{d}</lastmod>' if d else '') + '</url>'
publicado['mapa'] = '<urlset>' + ''.join(u(*x) for x in (('', '2027-01-10'), ('europa/', '2027-01-09'), ('mapa/', '2027-01-02'), ('metodo/', ''), ('dia/2027-01-09/', '2027-01-09'), ('dia/2027-01-10/', '2027-01-10'), ('resena/aaaaaaaaaa/', '2027-01-10'), ('resena/bbbbbbbbbb/', '2027-01-10'), ('en/resena/bbbbbbbbbb/', '2027-01-10'), ('serie/pstw/', '2027-01-10'))) + '</urlset>'
sellos = {'ediciones': {'2027-01-09': '2027-01-10'}, 'resenas': {'bbbbbbbbbb': '2027-01-10'}}
van = [x.replace('https://www.ase.es/', '') for x in Q.que_se_avisa(publicado['mapa'], '2027-01-10', sellos)]
mira(f'se avisa de lo que no toca: {van}', van == ['', 'europa/', 'dia/2027-01-09/', 'resena/bbbbbbbbbb/', 'en/resena/bbbbbbbbbb/', 'serie/pstw/'])


def corre(conf):
    """Lanza el aviso con esa configuración. Devuelve lo que dice."""
    leer, Q.leer, Q.hoy = Q.leer, lambda r, d=None: conf if r.name == 'buscadores.json' else sellos, lambda: '2027-01-10'
    b = io.StringIO()
    try:
        with contextlib.redirect_stdout(b):
            Q.main('avisar')
    except SystemExit as x:
        b.write(str(x))
    finally:
        Q.leer = leer
    return b.getvalue()


mira('apagado, avisa igual', 'no está activado' in corre({'activo': False, 'clave': CLAVE}) and not llega)
corre({'activo': True, 'clave': CLAVE})
mira('no llega el aviso, o no lleva su clave y sus direcciones', len(llega) == 1 and llega[0]['key'] == CLAVE and llega[0]['keyLocation'].endswith(f'/{CLAVE}.txt') and len(llega[0]['urlList']) == 6)
publicado['clave'] = 'otra'
mira('avisa aunque la clave publicada no sea la suya', 'no es la de la configuración' in corre({'activo': True, 'clave': CLAVE}) and len(llega) == 1)
real = json.loads((RAIZ / 'datos' / 'base' / 'buscadores.json').read_text(encoding='utf-8'))
mira('está apagado y hay una clave publicada', real['activo'] or not [f for f in SITIO.glob('*.txt') if f.name != 'robots.txt'])

# Quien llega de una cita de la revista que usaba antes esta dirección
rase, nada = (SITIO / 'rase' / 'index.html').read_text(encoding='utf-8'), (SITIO / '404.html').read_text(encoding='utf-8')
mira('la página de RASE no enlaza la revista, o sale en buscadores y en el mapa del sitio', 'https://turia.uv.es/index.php/RASE/es' in rase and 'content="noindex"' in rase and '/rase/' not in (SITIO / 'sitemap.xml').read_text(encoding='utf-8'))
mira('la página de RASE no dice que ASE no es la revista', 'no forma parte de la revista' in rase)
patron = re.search(r'if \((/.*?/i)\.test\(location\.pathname\)\)', nada)
mira('la página de error no reconoce las direcciones antiguas de RASE', patron and patron[1] == r'/^\/rase(?:\/|$)/i' and 'id="rase" hidden' in nada and 'https://turia.uv.es/index.php/RASE/es' in nada)
s.shutdown()

if fallos:
    sys.exit('Fallan:\n- ' + '\n- '.join(fallos))
print('Difusión: el aviso a los buscadores está apagado y, encendido, solo anuncia lo oficial y lo que lleva sello; la página de RASE orienta.')
