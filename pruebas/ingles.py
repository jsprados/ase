#!/usr/bin/env python3
"""Recorre la web inglesa ya construida, como lo haría una persona, y apunta las frases de los menús y mandos que siguen en español.

  python3 construir.py && python3 pruebas/ingles.py /tmp/interfaz.json

Escribe {"frase en español": ""}, con «#» donde va una cifra y «@» donde va una fecha. Se rellena y se guarda con
«python3 ingesta/idioma.py guardar /tmp/interfaz.json». Si una de las frases es en realidad un nombre propio, se repite tal cual
y no vuelve a salir. Los textos de las ediciones y de las fichas no pasan por aquí: los da «ingesta/idioma.py faltan».

Tarda un par de minutos y necesita Google Chrome (variable CHROME si se llama de otra forma). Si desde la última vez no ha
cambiado nada en web/ ni en el diccionario, lo dice y no hace nada; con --siempre lo recorre igual.
"""
import functools
import glob
import hashlib
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / 'ingesta')]
import idioma  # noqa: E402

SITIO, ESTADO, CHROME = RAIZ / '_site', RAIZ / 'datos' / 'estado' / 'ingles.json', os.environ.get('CHROME', 'google-chrome')
GUIA = '''<!DOCTYPE html><meta charset="utf-8"><title>Recorrido</title><iframe id="f" src="/en/index.html" style="width:1280px;height:900px;border:0"></iframe><script>
const espera = ms => new Promise(r => setTimeout(r, ms)), fuera = /copi|descarg|download|copy|imprim/i, errores = [];
const V = async w => { // toca los mandos de la vista que esté abierta
  const d = w.document, v = d.querySelector('.vista:not([hidden])') || d.body, E = (t, o) => new w.Event(t, {bubbles: true, ...o}); let n = 0;
  const abre = () => v.querySelectorAll('details').forEach(x => { x.open = true; }), panel = () => { const p = d.getElementById('panel'); if (p && p.open) p.close(); };
  abre(); await espera(60);
  for (const s of [...v.querySelectorAll('select')].slice(0, 14)) { const a = s.value; for (const o of [...s.options].slice(0, 60)) { s.value = o.value; s.dispatchEvent(E('change')); if (++n % 12 === 0) await espera(8); } s.value = a; s.dispatchEvent(E('change')); }
  for (const r of [...v.querySelectorAll('input[type=range]')].slice(0, 8)) { const a = r.value; for (const f of [0, .25, .5, .75, 1]) { r.value = +r.min + (r.max - r.min) * f; r.dispatchEvent(E('input')); await espera(8); } r.value = a; r.dispatchEvent(E('input')); }
  for (let k = 0; k < 2; k++) for (const b of [...v.querySelectorAll('button, svg [role=button]')].slice(0, 160)) { if (fuera.test(b.textContent + (b.getAttribute('aria-label') || '')) || b.closest('.pieza,.libros,.cel') || !b.isConnected) continue; b.dispatchEvent(new w.MouseEvent('click', {bubbles: true})); await espera(5); panel(); }
  abre();
  for (const q of v.querySelectorAll('input[type=search]')) { q.value = 'zzzz'; q.dispatchEvent(E('input')); await espera(250); q.value = ''; q.dispatchEvent(E('input')); await espera(60); }
  await espera(150);
};
document.getElementById('f').onload = async () => {
  const w = document.getElementById('f').contentWindow, donde = {}; w.addEventListener('error', e => errores.push(String(e.message))); await espera(3000);
  const F = w.ASE_FALTAN, suma = F.add.bind(F); F.add = t => { donde[t] = donde[t] || (new w.Error().stack.split('\\n').map(l => /js\\/([a-z-]+\\.js)[^:]*:(\\d+)/.exec(l)).find(m => m && !/^(idioma|nucleo)/.test(m[1])) || []).slice(1).join(':'); return suma(t); };
  const I = w.ASE.diario.indice, dias = I.dias.map(x => x.d), ruta = async (r, ms) => { w.location.hash = r; await espera(ms); };
  /* Además de lo que el motor da por no traducido, lo que se ve: un texto en español que el motor tome por un nombre no se apunta solo. */
  const ES = /(?:^|[^\\wáéíóúñ])(?:de|la|el|los|las|con|que|más|del|una|para|en|se|su|por|al|sin|inglés|español|francés|alemán|italiano|portugués|catalán|gallego|euskera|revista|serie|informes?|encuestas?|artículos?|libros?|semanas?|mes|meses|años?|días?|hoy|ayer|abiert[oa]|fuentes?|enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)(?![\\wáéíóúñ])/i, vistos = {}, dibujos = {};
  const mira = r => { const d = w.document, t = d.createTreeWalker(d.body, 5); let n; const pon = (x, svg) => { x = x.trim(); if (x.length > 2 && ES.test(x)) { const o = svg ? dibujos : vistos; o[x] = o[x] || r; } };
    while ((n = t.nextNode())) { if (n.nodeType === 3) { if (!/^(SCRIPT|STYLE|NOSCRIPT)$/.test(n.parentNode.nodeName) && !n.parentNode.closest('body [lang]')) pon(n.data, !!n.parentNode.closest('svg')); } else if (!n.closest('body [lang]')) for (const a of ['aria-label', 'title', 'placeholder', 'alt']) if (n.hasAttribute(a)) pon(n.getAttribute(a)); } };
  const vistas = w.eval('RUTAS').filter(r => !['redaccion', 'dia', 'archivo', 'resena'].includes(r)).concat(['inicio', 'instrumentos'], ['ensenanza', 'administracion', 'trabajo', 'investigacion', 'ciudadania'].map(x => 'reglamento-' + x), w.eval('APARTADOS').map(a => 'archivo-' + a.id));
  for (const r of vistas) { await ruta(r, r.startsWith('archivo') ? 1100 : 500); try { await Promise.race([V(w), espera(60000)]); } catch (e) { errores.push(r + ': ' + e.message); } mira(r); }
  for (const d of [dias[0], dias[1], dias[dias.length - 1]]) { await ruta('dia-' + d, 1200); mira('dia-' + d); }
  for (const r of w.ASE.datos.series.series.slice(0, 3)) { await ruta('series-' + r.id, 200); mira('series-' + r.id); }
  const P = w.eval('abrirPieza'), por = {}; // una o dos fichas de cada clase
  for (const p of w.ASE.corpus.concat(w.ASE.libros || [], Object.values(w.ASE.porId))) { const c = p.crudo || {}, k = [p.origen, p.clase, p.apartado, p.idioma, !!c.lista, !!c.solo_titulo, !!c.serie, c.catalogo, !!c.coleccion].join('/'); if ((por[k] = (por[k] || 0) + 1) > 2) continue; try { P(p); mira('ficha de ' + p.id); } catch (e) { errores.push(p.id + ': ' + e.message); } await espera(2); w.document.getElementById('panel').close(); }
  await fetch('/__sale', {method: 'POST', body: JSON.stringify({faltan: [...F], donde, vistos, dibujos, fichas: Object.keys(por).length, vistas: vistas.length, errores})});
};
</script>'''


def huella():
    h = hashlib.sha1()
    for f in sorted(glob.glob(str(RAIZ / 'web' / 'js' / '*.js'))) + [str(RAIZ / 'web' / 'index.html'), str(RAIZ / 'datos' / 'en' / 'interfaz.json'), __file__]:
        h.update(Path(f).read_bytes())
    return h.hexdigest()[:12]


def recorrer():
    fin, sale = threading.Event(), {}

    class Servidor(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path != '/__guia':
                return super().do_GET()
            b = GUIA.encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_POST(self):
            sale.update(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            self.send_response(204)
            self.end_headers()
            fin.set()
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Servidor, directory=str(SITIO)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        c = subprocess.Popen([CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--remote-debugging-port=0', '--window-size=1300,950', f'--user-data-dir={tmp}', f'http://127.0.0.1:{s.server_address[1]}/__guia'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            if not fin.wait(420):
                sys.exit('El recorrido no ha terminado en siete minutos')
        finally:
            c.kill()
            c.wait()
            s.shutdown()
    return sale


NOMBRES_HOJA = ('Título exacto', 'Institución', 'Fuente', 'Autoría o edición', 'Editorial', 'Colección', 'Referencia APA 7', 'Serie', 'Nombre')
ESPANOL = re.compile(r'\b(?:de|la|el|en|los|las|con|por|que|más|y|del|una?|para|se|su|es|al|sin|lo|le|son|ya|hoy|esta?|este|inglés|español|francés|alemán|italiano|portugués|catalán|gallego|euskera|revista|serie|informes?|encuestas?|artículos?|libros?|abiert[oa]|enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b|[a-z]ción\b|[a-z]ado\b|[a-z]ada\b', re.I)
INGLES = re.compile(r"\b(?:the|of|and|in|to|is|a|for|with|by|or|on|from|at|are|its)\b", re.I)


def nombres():
    """Todo lo que ya viene de los datos en su lengua final: títulos, autores, revistas, instituciones, países. No se traduce."""
    l = set()

    def anda(x):
        if isinstance(x, dict):
            for v in x.values():
                anda(v)
        elif isinstance(x, list):
            for v in x:
                anda(v)
        elif isinstance(x, str):
            l.add(plano(x))
    for f in (SITIO / 'en' / 'datos').rglob('*.json'):
        d = json.loads(f.read_text(encoding='utf-8'))
        if f.name == 'hoja.json':  # trae también códigos en español, que la aplicación traduce al enseñarlos
            anda([[c for i, c in enumerate(r) if t[0][i] in NOMBRES_HOJA + idioma.HOJA.get(n, ())] for n, t in d['tabs'].items() if t for r in t[1:]])
        elif f.name != 'idioma.json':
            anda(d)
    return l, '\n'.join(sorted(l))


def plano(t):
    return re.sub(r'[«»“”]', '"', re.sub(r'\s+', ' ', t)).strip(' .,;:()"·').lower()


def frases(x):
    ya, junto = nombres()
    largos = sorted((z for z in ya if len(z) > 12 or ' ' in z), key=len, reverse=True)

    def dato(v, corto=20):  # un dato, o un trozo de un dato que se ha recortado o partido en líneas
        v = plano(v)
        return len(v) < 3 or v in ya or (v.endswith('…') and v[:-1].strip() in junto) or (len(v) > corto and v in junto)

    def queda(v, corto):
        """Lo que sigue en español al quitar los nombres y datos que lleva dentro: «Cover of “Título”», «Universidad de Girona (Spain)»."""
        if dato(v, corto):
            return ''
        w = plano(re.sub(r"\b(?:https?://|www\.)\S+|\b[A-ZÁÉÍÓÚÑ][\w'’-]*, (?:[A-ZÁÉÍÓÚÑ]\.[ -]?)+", ' ', v))  # sin direcciones ni «Apellido, N.»
        for z in largos:
            if z in w:
                w = w.replace(z, ' ; ')
        trozos = [z.strip() for z in re.split(r'[,:;()"]|\. | and | in |\d+(?:[.,]\d+)*%?', w)]
        nombre = lambda z: ' ' in z and all(x[0].isupper() for x in re.findall(r"[^\W\d_]{3,}", v[max(0, plano(v).find(z)):][:len(z)]) if x)  # «Fei Su»
        return next((z for z in trozos if ESPANOL.search(z) and not dato(z, corto) and not nombre(z)), '')
    r = {}
    for t, donde, corto in [(t, x['donde'].get(t, ''), 20) for t in x['faltan']] + [(*z, 20) for z in x['vistos'].items()] + [(*z, 3) for z in x['dibujos'].items()]:
        for u in t.split('\n'):
            v = re.sub(r'\s+', ' ', u).strip(' .,;:()«»“”·')
            if len(v) < 4 or not ESPANOL.search(v) or v.startswith('http') or re.match(r'Ver -\d', v) or re.fullmatch(r'(?:Copy |Download )?[\w-]+\.(?:json|csv|xml)', v):
                continue
            if queda(v, corto):
                r.setdefault(idioma.FICHAS.sub(lambda m: '@' if m[1] else '#', idioma.fechas(u.strip())), donde)
    return r


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--siempre']
    if not (SITIO / 'en' / 'index.html').exists():
        sys.exit('Falta _site/en: ejecuta antes python3 construir.py')
    h = huella()
    if '--siempre' not in sys.argv and json.loads(ESTADO.read_text(encoding='utf-8') if ESTADO.exists() else '{}').get('h') == h:
        print('Interfaz: nada nuevo desde el último recorrido')
        sys.exit(0)
    if not shutil.which(CHROME):
        print(f'Interfaz: sin recorrer, porque aquí no está {CHROME}. Queda para otro día')
        sys.exit(0)
    x = recorrer()
    f = frases(x)
    if args:
        Path(args[0]).write_text(json.dumps(dict.fromkeys(f, ''), ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'Interfaz: {x["vistas"]} vistas y {x["fichas"]} clases de ficha recorridas. Frases en español: {len(f)}')
    print('\n'.join(f'  {k}  [{v}]' for k, v in list(f.items())[:40]))
    for e in dict.fromkeys(x['errores']):
        print('ERROR', e)
    if not f and not x['errores']:
        ESTADO.write_text(json.dumps({'h': h}) + '\n', encoding='utf-8')
