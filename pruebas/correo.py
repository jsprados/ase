#!/usr/bin/env python3
"""El envío por correo, contra un Brevo de mentira. Aquí no sale ningún mensaje."""
import contextlib
import datetime as dt
import http.server
import io
import json
import os
import sys
import threading
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / 'ingesta')]
campanas, fallos = [], []


class Brevo(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _da(self, codigo, d):
        self.send_response(codigo)
        self.end_headers()
        self.wfile.write(json.dumps(d).encode())

    def do_GET(self):
        self._da(200, {'campaigns': [{k: c[k] for k in ('id', 'name', 'status')} for c in campanas]})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or '{}')
        if self.headers.get('api-key') != 'clave':
            return self._da(401, {'message': 'Key not found'})
        if self.path.endswith('/sendNow'):
            next(c for c in campanas if c['id'] == int(self.path.split('/')[-2]))['status'] = 'queued'
            return self._da(204, {})
        campanas.append({**d, 'id': len(campanas) + 1, 'status': 'queued' if 'scheduledAt' in d else 'draft'})
        self._da(201, {'id': len(campanas)})


def es(que, tengo, quiero):
    if tengo != quiero:
        fallos.append(f'{que}: {tengo!r} en vez de {quiero!r}')


s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Brevo)
threading.Thread(target=s.serve_forever, daemon=True).start()
os.environ.update(BREVO_API=f'http://127.0.0.1:{s.server_port}', BREVO_API_KEY='clave')
import correo  # noqa: E402

ultimo = max(f.stem for f in (RAIZ / 'datos' / 'ediciones').glob('*.json'))


class Reloj(dt.datetime):
    hora = (6, 15)

    @classmethod
    def now(cls, tz=None):
        a, m, d = map(int, ultimo.split('-'))
        return cls(a, m, d, *cls.hora, tzinfo=tz)


correo.dt = type('dt', (), {'datetime': Reloj, 'timedelta': dt.timedelta})
correo.disponible = lambda url: True


def corre():
    b = io.StringIO()
    try:
        with contextlib.redirect_stdout(b):
            correo.enviar()
    except SystemExit as x:
        return b.getvalue() + f'salida {x.code}'
    return b.getvalue()


es('la configuración publicada', set(correo.CONF) >= {'activo', 'alta', 'listas', 'remitente', 'hora'}, True)
correo.CONF = {'activo': False, 'listas': {'es': 3, 'en': 0}, 'remitente': {'nombre': 'ASE', 'correo': 'boletin@example.org'}, 'hora': '07:30'}
corre()
es('sin activar no sale nada', len(campanas), 0)
correo.CONF['activo'] = True
corre()
es('una campaña por lista con número', [(c['name'], c['recipients']) for c in campanas], [(f'ASE {ultimo} es', {'listIds': [3]})])
es('sale a la hora prevista', campanas[0].get('scheduledAt', '')[:16], ultimo + 'T07:30')
h = campanas[0]['htmlContent']
es('lleva la baja', '{{ unsubscribe }}' in h, True)
es('lleva el PDF del día', f'boletin/ASE_{ultimo}.pdf' in h, True)
es('dice que no está revisado', 'sin revisar por la dirección' in h or 'Revisado por la dirección' in h, True)
es('no lleva imágenes ni guiones de fuera', '<img' in h or '<script' in h, False)
es('cabe en Brevo', len(h) < 1_000_000, True)
corre()
es('repetirlo no duplica el envío', len(campanas), 1)
campanas.clear()
Reloj.hora = (9, 0)
corre()
es('pasada la hora, sale en el momento', [c['status'] for c in campanas], ['queued'])
campanas.clear()
Reloj.hora = (18, 0)
corre()
es('por la tarde ya no se envía', len(campanas), 0)
Reloj.hora = (6, 15)
os.environ['BREVO_API_KEY'] = 'otra'
es('una clave mala se cuenta y no para la web', 'Brevo responde 401' in corre(), True)
s.shutdown()
if fallos:
    print('\n'.join(fallos))
    sys.exit(1)
print('Correo: pruebas superadas')
