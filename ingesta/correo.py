#!/usr/bin/env python3
"""El boletín de cada día por correo, con Brevo. No envía nada hasta que la dirección lo activa.

  python3 ingesta/correo.py ver 2026-12-23 es salida.html    # el mensaje de un día, para mirarlo
  python3 ingesta/correo.py prueba correo@ejemplo.es         # crea el de hoy en borrador y lo manda solo a esa dirección
  python3 ingesta/correo.py enviar                           # el de hoy, a las listas (lo usa GitHub tras publicar la web)

La configuración está en datos/base/correo.json y la clave de Brevo, en la variable BREVO_API_KEY (en GitHub, un secreto).
`enviar` solo actúa si `activo` es true, si hoy hay edición, si su PDF ya se puede descargar y si ese día no se ha enviado
todavía: pregunta a Brevo por el nombre de la campaña, así que repetirlo no duplica nada. Las direcciones de los
suscriptores solo están en Brevo. Este programa no las ve ni las guarda.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

from comun import RAIZ

sys.path.insert(0, str(RAIZ))
import construir as C  # noqa: E402
import idioma  # noqa: E402

API = os.environ.get('BREVO_API', 'https://api.brevo.com/v3')
MADRID = ZoneInfo('Europe/Madrid')
CONF = C.leer(RAIZ / 'datos' / 'base' / 'correo.json')
e = C.e
LETRA, TITULO = "Arial,'Helvetica Neue',sans-serif", "Georgia,'Times New Roman',serif"


def boletin(dia, l):
    return f'{C.DIR}boletin/ASE_{dia}{"" if l == "es" else "_" + l}.pdf'


def componer(dia, l):
    """Asunto, entradilla y cuerpo. Tablas y estilos en línea: es lo que entienden todos los programas de correo."""
    dias, por_id, eds = C.cargar()
    ed, base = eds[dia], C.DIR + ('' if l == 'es' else l + '/')
    R = sorted(ed['piezas'], key=lambda r: ['apertura', 'principal', 'breve'].index(r['lugar']))
    enlace = lambda r: f'{base}resena/{r["id"]}/'
    rev = ed.get('revisada')
    nota = 'Revisado por la dirección.' if rev else 'Selección automática y reseñas redactadas con IA, sin revisar por la dirección.'

    def bloque(r):
        p, grande = por_id[r['id']], r['lugar'] == 'apertura'
        texto = '' if r['lugar'] == 'breve' else f'<p style="margin:0 0 8px;font:{17 if grande else 16}px/1.55 {LETRA};color:#262d57">{e(r["resena"])}</p>'
        return f'''<tr><td style="padding:{22 if grande else 16}px 28px 0"><p style="margin:0 0 4px;font:bold 13px/1.4 {LETRA};color:#a83f28">{C.APARTADOS[p["apartado"]][1]}</p>
<h2 style="margin:0 0 8px;font:bold {28 if grande else 20 if texto else 18}px/1.18 {TITULO};color:#161c4f"><a href="{enlace(r)}" style="color:#161c4f;text-decoration:none">{e(r["titular"])}</a></h2>{texto}<p style="margin:0;font:13px/1.45 {LETRA};color:#515883"><span>{e(C.de_quien(p))}.</span></p></td></tr>'''
    h = f'''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>ASE, {e(C.fecha_larga(dia))}</title></head>
<body style="margin:0;background:#eceef8"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eceef8"><tr><td align="center" style="padding:20px 8px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px;background:#ffffff">
<tr><td style="background:#0d1240;padding:22px 28px"><p style="margin:0;font:bold 30px/1 {TITULO};color:#e9ad3c">ASE</p><p style="margin:6px 0 0;font:15px/1.4 {LETRA};color:#f5f6fb">{e(C.dia_largo(dia).capitalize())}</p></td></tr>
<tr><td style="padding:12px 28px;border-bottom:1px solid #c9cee8;font:13px/1.45 {LETRA};color:#515883">{e(nota)}</td></tr>
{"".join(bloque(r) for r in R)}
<tr><td style="padding:28px"><a href="{boletin(dia, l)}" style="display:inline-block;background:#e9ad3c;color:#161c4f;font:bold 16px/1 {LETRA};padding:15px 22px;text-decoration:none">Descargar el boletín en PDF</a><p style="margin:14px 0 0;font:15px/1.5 {LETRA}"><a href="{base}dia/{dia}/" style="color:#2a37a6">Leer la edición en la web</a></p></td></tr>
<tr><td style="background:#f3f4fb;padding:20px 28px;font:13px/1.55 {LETRA};color:#515883"><p style="margin:0 0 8px">Observatorio ASE. Algoritmos, Sociedad y Evidencia. Dirección: Juan Sebastián Fernández-Prados, Universidad de Almería.</p><p style="margin:0">Recibes este mensaje porque te suscribiste en www.ase.es. <a href="{{{{ unsubscribe }}}}" style="color:#2a37a6">Darme de baja</a>.</p></td></tr>
</table></td></tr></table></body></html>'''
    ap = R[0]['titular']
    if l == 'es':
        return f'ASE, {" de ".join(C.fecha_larga(dia).split(" de ")[:2])}: {ap}', nota, h
    m = idioma.motor()
    m.nombres([por_id[r['id']] for r in R])
    return f'ASE, {idioma.fechas(C.fecha_larga(dia)).rsplit(" ", 1)[0]}: {m(ap)}', m(nota), idioma.pagina(h, m)


def llamar(metodo, ruta, datos=None):
    clave = os.environ.get('BREVO_API_KEY', '').strip()
    if not clave:
        sys.exit('Falta BREVO_API_KEY')
    p = urllib.request.Request(API + ruta, method=metodo, data=json.dumps(datos).encode() if datos is not None else None, headers={'api-key': clave, 'Accept': 'application/json', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(p, timeout=60) as r:
            b = r.read()
            return json.loads(b) if b else {}
    except urllib.error.HTTPError as x:
        raise RuntimeError(f'Brevo responde {x.code} a {metodo} {ruta}: {x.read().decode("utf-8", "replace")[:300]}') from None


def ya_enviada(nombre):
    """Busca la campaña entre las últimas, en cualquier estado menos borrador."""
    for q in llamar('GET', '/emailCampaigns?type=classic&limit=50&offset=0&sort=desc&excludeHtmlContent=true').get('campaigns') or []:
        if q['name'] == nombre and q['status'] != 'draft':
            return q
    return None


def disponible(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'ase-correo/1.0'}), timeout=30) as r:
            return r.status == 200
    except (urllib.error.URLError, TimeoutError):
        return False


def campana(dia, l, prueba=False):
    asunto, entradilla, h = componer(dia, l)
    r = CONF['remitente']
    return {'name': f'ASE {dia} {l}' + (' prueba' if prueba else ''), 'subject': asunto, 'previewText': entradilla, 'sender': {'name': r['nombre'], 'email': r['correo']}, 'htmlContent': h, 'recipients': {'listIds': [CONF['listas'][l]]}}


def enviar():
    ahora = dt.datetime.now(MADRID)
    dia = str(ahora.date())
    if not CONF.get('activo'):
        return print('El correo no está activado en datos/base/correo.json: no se envía nada')
    if not (RAIZ / 'datos' / 'ediciones' / f'{dia}.json').exists():
        return print(f'Hoy, {dia}, todavía no hay edición: no se envía nada')
    hh, mm = map(int, CONF.get('hora', '07:30').split(':'))
    hora, fallos = ahora.replace(hour=hh, minute=mm, second=0, microsecond=0), 0
    if ahora.hour >= 14:  # un boletín de la mañana que llega por la noche molesta más que ayuda
        return print('Ya es tarde para el boletín de hoy: no se envía')
    for l, n in CONF['listas'].items():
        if not n:
            continue
        try:
            if q := ya_enviada(f'ASE {dia} {l}'):
                print(f'{l}: ya está {q["status"]}, no se repite')
                continue
            for _ in range(10):
                if disponible(boletin(dia, l)):
                    break
                time.sleep(30)
            else:
                raise RuntimeError('el PDF de hoy no se puede descargar todavía: se intentará en la próxima pasada')
            d = campana(dia, l)
            if hora > ahora + dt.timedelta(minutes=5):
                llamar('POST', '/emailCampaigns', {**d, 'scheduledAt': hora.isoformat(timespec='milliseconds')})
                print(f'{l}: programado para las {hora:%H:%M}. {d["subject"]}')
            else:
                llamar('POST', f'/emailCampaigns/{llamar("POST", "/emailCampaigns", d)["id"]}/sendNow')
                print(f'{l}: enviado. {d["subject"]}')
        except RuntimeError as x:
            fallos += 1
            print(f'AVISO {l}: {x}')
    if fallos:
        sys.exit(1)


if __name__ == '__main__':
    orden, resto = (sys.argv + [''])[1], sys.argv[2:]
    if orden == 'ver' and len(resto) == 3:
        asunto, _, h = componer(resto[0], resto[1])
        open(resto[2], 'w', encoding='utf-8').write(h)
        print(asunto)
    elif orden == 'prueba' and resto and '@' in resto[0]:
        for l in [x for x, n in CONF['listas'].items() if n]:
            i = llamar('POST', '/emailCampaigns', campana(max(f.stem for f in (RAIZ / 'datos' / 'ediciones').glob('*.json')), l, True))['id']
            llamar('POST', f'/emailCampaigns/{i}/sendTest', {'emailTo': [resto[0]]})
            print(f'{l}: prueba enviada solo a esa dirección. La campaña {i} queda en borrador')
    elif orden == 'enviar':
        enviar()
    else:
        sys.exit(__doc__)
