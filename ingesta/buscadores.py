#!/usr/bin/env python3
"""Avisa a Bing y a los demás buscadores que usan IndexNow de las páginas que han cambiado. No avisa de nada hasta que la dirección lo activa.

  python3 ingesta/buscadores.py ver       # qué direcciones se mandarían hoy, sin mandar nada
  python3 ingesta/buscadores.py avisar    # las manda (lo usa GitHub una vez al día, después de publicar)

La configuración está en datos/base/buscadores.json: `activo` y `clave`, que son de 8 a 128 letras, cifras o guiones elegidos al azar. La
clave no es un secreto: construir.py la publica en www.ase.es/CLAVE.txt y así el buscador sabe que quien avisa es el dueño del sitio.
Solo se avisa de lo que ha cambiado desde ayer, según el mapa del sitio ya publicado, y solo de dos clases de páginas: las que salen de
datos oficiales o de fichas del observatorio, y las reseñas y ediciones que llevan el sello de la dirección. De lo que nadie ha revisado
no se avisa. Google no usa este sistema: lee el mapa del sitio.
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request

from comun import RAIZ, hoy, leer

WEB = os.environ.get('ASE_WEB', 'https://www.ase.es').rstrip('/')
API = os.environ.get('INDEXNOW_API', 'https://api.indexnow.org/indexnow')


def pide(url, datos=None):
    r = urllib.request.Request(url, data=json.dumps(datos).encode() if datos else None, headers={'User-Agent': 'ASE, aviso a buscadores (https://www.ase.es)', **({'Content-Type': 'application/json; charset=utf-8'} if datos else {})})
    with urllib.request.urlopen(r, timeout=60) as x:
        return x.status, x.read().decode('utf-8')


def que_se_avisa(mapa, dia, validado):
    """De las direcciones del mapa del sitio, las que han cambiado desde ayer y no están sin revisar."""
    ayer, l = str(dt.date.fromisoformat(str(dia)) - dt.timedelta(1)), []
    for url, cambio in re.findall(r'<url><loc>(.*?)</loc>(?:<lastmod>(.*?)</lastmod>)?</url>', mapa):
        ruta = re.sub(r'^https?://[^/]+/(?:en/)?', '', url)
        m = re.match(r'(dia|resena)/([\w-]+)/$', ruta)
        if cambio >= ayer and (not m or m[2] in (validado.get({'dia': 'ediciones', 'resena': 'resenas'}[m[1]]) or {})):
            l.append(url)
    return l


def main(orden):
    conf = leer(RAIZ / 'datos' / 'base' / 'buscadores.json', {})
    if orden == 'avisar' and not conf.get('activo'):
        return print('El aviso a los buscadores no está activado en datos/base/buscadores.json: no se manda nada')
    l = que_se_avisa(pide(f'{WEB}/sitemap.xml')[1], hoy(), leer(RAIZ / 'datos' / 'hoja' / 'validado.json', {}))
    print(f'{len(l)} direcciones han cambiado desde ayer y se pueden anunciar', *l, sep='\n')
    if orden != 'avisar' or not l:
        return None
    clave = conf['clave']
    try:
        if pide(f'{WEB}/{clave}.txt')[1].strip() != clave:
            sys.exit('La clave publicada no es la de la configuración: no se manda nada')
        codigo, _ = pide(API, {'host': re.sub(r'^https?://', '', WEB), 'key': clave, 'keyLocation': f'{WEB}/{clave}.txt', 'urlList': l[:10000]})
    except urllib.error.HTTPError as x:
        sys.exit(f'No se ha podido avisar: {x.url} responde {x.code}')
    print(f'Avisado. IndexNow responde {codigo}')


if __name__ == '__main__':
    if sys.argv[1:] not in (['ver'], ['avisar']):
        sys.exit(__doc__)
    main(sys.argv[1])
