#!/usr/bin/env python3
"""Mide en un navegador de verdad lo que las demás pruebas solo pueden suponer: cuánto salta la página al cargar (CLS), qué título
queda en la pestaña al pasar de una vista a otra, si las secciones con dirección propia se abren y se recorren sin volver a cargar, si los botones tienen nombre en el móvil y ese nombre incluye lo que se ve escrito, si los
encabezados bajan de nivel sin saltarse ninguno, si las letras se distinguen del fondo, si se llega con el teclado a las tablas que no caben
y si queda alguna cabecera de tabla vacía.

  python3 construir.py && python3 pruebas/navegador.py

Tarda cuatro minutos y necesita Google Chrome (variable CHROME si se llama de otra forma). No la lanza comprobar.py, para que publicar no
dependa de un navegador: se pasa a mano cuando cambia algo en web/. Los datos se sirven con retraso, como en una red lenta, porque en
el móvil el salto solo se ve así.
"""
import functools
import html
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

SITIO, CHROME = Path(__file__).resolve().parent.parent / '_site', os.environ.get('CHROME', 'google-chrome')
PANTALLAS = {'escritorio': (1366, 900), 'móvil': (500, 844)}
VISTAS = ['', 'en/', '#lecturas', '#metodo', '#colecciones', '#cifras', '#archivo-libros', '#hemeroteca', '#suscripcion', '#mapa', '#encuestas', '#espana', '#banco', '#revistas', '#series', '#resena-0a52f4cae9', 'europa/', 'biblioteca/', 'libros/', 'metodo/', 'en/reglamento-ia/']
SONDA = '''<script>
const saltos = [], espera = ms => new Promise(r => setTimeout(r, ms));
new PerformanceObserver(l => l.getEntries().forEach(e => { if (!e.hadRecentInput) saltos.push(e.value); })).observe({type: 'layout-shift', buffered: true});
const luz = c => { const l = c.map(v => { v /= 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * l[0] + .7152 * l[1] + .0722 * l[2]; };
const lienzo = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
const color = (c, base) => { lienzo.clearRect(0, 0, 1, 1); if (base) { lienzo.fillStyle = `rgb(${base})`; lienzo.fillRect(0, 0, 1, 1); } lienzo.fillStyle = c; lienzo.fillRect(0, 0, 1, 1); return [...lienzo.getImageData(0, 0, 1, 1).data]; };
const contraste = e => { let f = null; for (let x = e; x && !f; x = x.parentElement) { const c = color(getComputedStyle(x).backgroundColor); if (c[3] > 250) f = c; } f = (f || [255, 255, 255]).slice(0, 3);
  let o = 1; for (let x = e; x; x = x.parentElement) o *= +getComputedStyle(x).opacity; const t = color(getComputedStyle(e).color, f).slice(0, 3).map((v, i) => v * o + f[i] * (1 - o)); const [a, b] = [luz(t), luz(f)].sort((x, y) => y - x); return +((a + .05) / (b + .05)).toFixed(2); };
const seVe = e => e.offsetParent && getComputedStyle(e).visibility !== 'hidden' && !e.closest('details:not([open]) > :not(summary)');
const nombre = b => (b.getAttribute('aria-label') || b.innerText || '').trim();
const plano = t => t.toLowerCase().replace(/[^\\p{L}\\p{N}%]+/gu, ' ').trim(), pinta = e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden' && !e.closest('[aria-hidden=true],details:not([open]) > :not(summary)');
const escrito = b => { const w = document.createTreeWalker(b, NodeFilter.SHOW_TEXT), l = []; while (w.nextNode()) if (plano(w.currentNode.data) && w.currentNode.parentElement.tagName !== 'title' && pinta(w.currentNode.parentElement)) l.push(plano(w.currentNode.data)); return l; };
addEventListener('load', async () => {
  await espera(4500); const sale = {cls: +saltos.reduce((a, b) => a + b, 0).toFixed(3)}, vista = document.querySelector('.vista:not([hidden])');
  sale.sinNombre = [...document.querySelectorAll('button')].filter(b => seVe(b) && !nombre(b)).map(b => b.id || b.className);
  sale.otroNombre = [...document.querySelectorAll('a[aria-label],button[aria-label],[role=button][aria-label]')].filter(b => pinta(b) && escrito(b).some(t => !plano(b.getAttribute('aria-label')).includes(t))).map(b => escrito(b).join(' ').slice(0, 40) + ' / ' + b.getAttribute('aria-label').slice(0, 60));
  const cab = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].filter(pinta); sale.niveles = cab.filter((e, i) => +e.tagName[1] > (i ? +cab[i - 1].tagName[1] : 0) + 1).map(e => e.tagName + ' ' + e.textContent.trim().slice(0, 50));
  sale.contraste = [...vista.querySelectorAll('.que > span:first-child, .ed__dias > *, .cal__g a, .cal__g small')].filter(seVe).map(e => [contraste(e), e.className || e.parentElement.className, e.textContent.slice(0, 20)]).sort((a, b) => a[0] - b[0])[0] || null;
  sale.sinTeclado = [...vista.querySelectorAll('*')].filter(e => seVe(e) && /auto|scroll/.test(getComputedStyle(e).overflowX) && e.scrollWidth > e.clientWidth + 1 && e.tabIndex < 0 && !e.querySelector('a[href],button,input,select,[tabindex]')).map(e => e.className || e.tagName);
  sale.sinCabecera = [...vista.querySelectorAll('th')].filter(t => !t.textContent.trim() && !t.getAttribute('aria-label')).length;
  sale.espera = ASE.diario.queEspera ? [['2026-12-26', '2026-12-26T05:30:00Z'], ['2026-12-26', '2026-12-26T22:00:00Z'], ['2026-12-25', '2026-12-26T05:30:00Z']].map(([d, t]) => ASE.diario.queEspera(d, new Date(t)).includes('no ha salido')) : null;
  const men = document.getElementById('b-menu'); if (seVe(men)) { men.click(); const antes = men.getAttribute('aria-expanded'); document.body.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})); sale.menu = antes === 'true' && men.getAttribute('aria-expanded') === 'false'; if (!sale.menu) men.click(); }
  const cup = document.getElementById('cielo-cupula'); sale.fuera = !cup.dataset.tecla ? ['sin medir'] : [...cup.querySelectorAll('.cup__t[transform]')].filter(x => x.getComputedTextLength() > cup.dataset.tecla - 10).map(x => x.textContent);
  sale.plurales = [...document.querySelectorAll('[aria-label]')].map(x => x.getAttribute('aria-label')).filter(x => /(?:^|[^\\d.,])1 (?:piezas|encuestas|reseñas|items|surveys|reviews)\\b/.test(x)).length;
  const donde = () => location.pathname + location.hash + ' ' + document.body.dataset.ruta, pulsa = async (q, ms = 900) => { document.querySelector(q).click(); await espera(ms); return donde(); }, portada = /^[/](?:en[/])?$/.test(location.pathname);
  sale.llegada = {titulo: document.title, h1: cab.filter(e => e.tagName === 'H1').length, fijo: !!document.getElementById('fijo'), donde: donde()};
  if (portada && !location.hash) { window.sigue = 1; sale.recorrido = [await pulsa('#nav a[href="mapa/"]'), await pulsa('#apart a[href="libros/"]', 1400), await pulsa('#apart a[href="#archivo-articulos"]', 1400), (history.back(), await espera(900), donde()), (history.back(), await espera(900), donde()), await pulsa('footer a[href="#metodo-correcciones"]'), await pulsa('.cab__marca'), window.sigue]; }
  sale.titulos = []; if (portada && !location.hash) for (const r of ['lecturas', 'encuestas', 'metodo', 'suscripcion', 'inicio']) { location.hash = 'archivo-libros'; await espera(700); location.hash = r; await espera(900); const h = document.querySelector('.vista:not([hidden]) h1'); sale.titulos.push([r, document.title, h ? h.textContent : '']); }
  if (sale.titulos.length) { location.hash = 'resena-' + (await fetch('datos/diario/resenas.json').then(r => r.json()))[0].id; await espera(1500); const m = /[^.]*\\b(?:de|a) el [a-záéíóúñ][^.]*/.exec(document.querySelector('.vista:not([hidden])').innerText); sale.contraccion = m && m[0].trim(); }
  fetch('/__sale', {method: 'POST', body: JSON.stringify(sale)});
});
</script>'''


class Servidor(http.server.SimpleHTTPRequestHandler):
    llega = None

    def log_message(self, *a):
        pass

    def do_GET(self):
        if '/datos/' in self.path:
            time.sleep(.35)
        if self.path.split('?')[0].endswith('/') and '<base href=' in (SITIO / self.path.split('?')[0].strip('/') / 'index.html').read_text(encoding='utf-8'):
            t = (SITIO / self.path.split('?')[0].strip('/') / 'index.html').read_text(encoding='utf-8').replace('</title>', '</title>' + SONDA, 1).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(t)))
            self.end_headers()
            self.wfile.write(t)
        else:
            super().do_GET()

    def do_POST(self):
        Servidor.llega.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        self.send_response(204)
        self.end_headers()


def mirar(puerto, ancho, alto, vista):
    Servidor.llega, perfil = [], tempfile.mkdtemp()
    p = subprocess.Popen([CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--no-first-run', '--no-proxy-server', f'--window-size={ancho},{alto}', f'--user-data-dir={perfil}', f'http://127.0.0.1:{puerto}/{vista}'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(300):
            if Servidor.llega:
                return Servidor.llega[0]
            time.sleep(.1)
        return None
    finally:
        p.kill()
        p.wait()
        shutil.rmtree(perfil, ignore_errors=True)


def main():
    if not (SITIO / 'index.html').exists():
        sys.exit('Falta _site/. Ejecuta antes: python3 construir.py')
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Servidor, directory=str(SITIO)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    fallos = []
    for n, (w, a) in PANTALLAS.items():
        for v in VISTAS:
            x, q = mirar(s.server_port, w, a, v), f'{n}, {v or "portada"}'
            if not x:
                fallos.append(f'{q}: el navegador no ha contestado')
                continue
            print(f'{q}: CLS {x["cls"]}' + (f', contraste más bajo {x["contraste"][0]}' if x['contraste'] else ''))
            if x['cls'] > .1:
                fallos.append(f'{q}: la página salta al cargar, CLS {x["cls"]} y no debe pasar de 0,1')
            if x['sinNombre']:
                fallos.append(f'{q}: botones sin nombre, {", ".join(x["sinNombre"])}')
            if x['otroNombre']:
                fallos.append(f'{q}: {len(x["otroNombre"])} botones o enlaces cuyo nombre no incluye lo que se ve, {"; ".join(x["otroNombre"][:3])}')
            if x['niveles']:
                fallos.append(f'{q}: encabezados que se saltan un nivel, {"; ".join(x["niveles"][:3])}')
            if x['sinTeclado']:
                fallos.append(f'{q}: zonas con desplazamiento a las que no llega el teclado, {", ".join(x["sinTeclado"])}')
            if x['sinCabecera']:
                fallos.append(f'{q}: {x["sinCabecera"]} cabeceras de tabla vacías')
            if x['contraste'] and x['contraste'][0] < 4.5:
                fallos.append(f'{q}: «{x["contraste"][2]}» ({x["contraste"][1]}) tiene un contraste de {x["contraste"][0]} y el mínimo es 4,5')
            if x.get('menu') is False:
                fallos.append(f'{q}: el menú no se cierra con Escape')
            if x['fuera'] and n == 'escritorio' and (v in ('', 'en/') or v[0] == '#'):  # en una página propia, la cúpula se dibuja al ir a la portada
                fallos.append(f'{q}: en la cúpula, rótulos que no caben en su sector, {", ".join(x["fuera"])}')
            if x['plurales']:
                fallos.append(f'{q}: {x["plurales"]} rótulos dicen «1 piezas» o algo parecido')
            if x['espera'] != [False, True, True]:
                fallos.append(f'{q}: si falta la edición, la portada no lo dice')
            if x.get('contraccion'):
                fallos.append(f'{q}: falta la contracción en «{x["contraccion"]}»')
            en = '/en' if v.startswith('en/') else ''
            if 'recorrido' in x and x['recorrido'] != [f'{en}/mapa/ mapa', f'{en}/libros/ archivo', f'{en}/#archivo-articulos archivo', f'{en}/libros/ archivo', f'{en}/mapa/ mapa', f'{en}/#metodo-correcciones metodo', f'{en}/ inicio', 1]:
                fallos.append(f'{q}: al recorrer los enlaces no se llega donde toca, o la página se vuelve a cargar, {x["recorrido"]}')
            if v.endswith('/') and v != 'en/':
                suyo = html.unescape(re.search(r'<title>(.*?)</title>', (SITIO / v / 'index.html').read_text(encoding='utf-8'))[1])
                if x['llegada']['titulo'] != suyo or x['llegada']['fijo'] or x['llegada']['h1'] != 1 or not x['llegada']['donde'].startswith(f'/{v} '):
                    fallos.append(f'{q}: quien llega a esta dirección no ve su sección con su título, {x["llegada"]}')
            for r, t, h in x['titulos']:
                if t != (h + '. ASE' if r != 'inicio' else 'ASE. Algorithms, Society and Evidence' if v == 'en/' else 'ASE. Algoritmos, Sociedad y Evidencia'):
                    fallos.append(f'{q}: en #{r} la pestaña dice «{t}»')
    s.shutdown()
    if fallos:
        print(*('FALLO ' + f for f in fallos), sep='\n')
        sys.exit(1)
    print('Navegador: la página no salta, cada vista tiene su título, los encabezados van en orden, los botones tienen nombre y las letras se leen.')


if __name__ == '__main__':
    main()
