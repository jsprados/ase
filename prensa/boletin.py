#!/usr/bin/env python3
"""El boletín de cada día en PDF. Lee los mismos ficheros que la web y no llama a ningún modelo de lenguaje.

  python3 prensa/boletin.py 2026-12-23               # un día, en las dos lenguas, en la carpeta _boletin/
  python3 prensa/boletin.py 2026-12-14 2026-12-23    # un intervalo
  python3 prensa/boletin.py --web                    # solo lo que falta o ha cambiado, y lo pone en _site/boletin/
  python3 prensa/boletin.py --web --guardar          # además lo guarda en la rama «boletines» (así lo usa GitHub)

Con --web hay que haber construido antes la web (python3 construir.py). Los PDF ya hechos viven en la rama «boletines»,
aparte del código, para que clonar el repositorio no pese cada día más. El PDF lo hace Chrome sin interfaz; si no se
llama google-chrome, se indica en la variable CHROME.
"""
import argparse
import collections
import contextlib
import datetime as dt
import hashlib
import html
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / 'ingesta')]
import construir as C  # noqa: E402
import idioma  # noqa: E402
try:
    import accesible  # noqa: E402
except ImportError:  # sin pikepdf, el PDF sale como lo hace Chrome y se rehace cuando lo haya
    accesible = None

CHROME = os.environ.get('CHROME', 'google-chrome')
SITIO, PORTADAS = RAIZ / '_site', RAIZ / 'datos' / 'portadas'
PRIMERO = '2026-12-14'  # el número 1
VERSION = 1  # al subirla se rehacen todos los números
LENGUAS = ('es', 'en')  # en inglés, solo los días que ya tienen traducción en datos/en/ediciones/
e = C.e
LUGAR = {'mundial': 'Mundial', 'ue': 'Europa', 'espana': 'España', 'latam': 'América Latina', 'eeuu': 'Estados Unidos', 'autonomica': 'Autonómica'}
LENG = {'es': 'español', 'en': 'inglés', 'pt': 'portugués', 'fr': 'francés', 'de': 'alemán', 'it': 'italiano', 'ca': 'catalán', 'gl': 'gallego', 'eu': 'euskera'}
BASE = {'resumen': 'del resumen de la obra', 'texto': 'del texto completo', 'pagina': 'de la página oficial', 'datos': 'de los datos oficiales'}


def leer(ruta, defecto=None):
    return C.leer(RAIZ / ruta, defecto)


def una(n, a, b):
    return f'{C.miles(n)} {a if n == 1 else b}'


def lista(l):
    return l[0] if len(l) == 1 else ', '.join(l[:-1]) + ' y ' + l[-1]


def nombre(dia, lengua='es'):
    return f'ASE_{dia}{"" if lengua == "es" else "_" + lengua}.pdf'


def fecha_de_hoy():
    return dt.datetime.now(C.ZoneInfo('Europe/Madrid')).date().isoformat()


def numero(dia, ediciones):
    return sorted(d for d in ediciones if d >= PRIMERO).index(dia) + 1


def hemi(color, cx=50, cy=50, R=50, r0=27):
    """El hemiciclo de doce sectores de la marca."""
    k, paso = [], (180 - 11 * 3) / 12
    p = lambda r, g: f'{cx + r * math.cos(math.radians(g)):.2f} {cy - r * math.sin(math.radians(g)):.2f}'
    for i in range(12):
        a = 180 - i * (paso + 3)
        b = a - paso
        k.append(f'<path fill="{color}" d="M{p(R, a)}A{R} {R} 0 0 1 {p(R, b)}L{p(r0, b)}A{r0} {r0} 0 0 0 {p(r0, a)}Z"/>')
    return f'<svg viewBox="0 0 100 50" aria-hidden="true">{"".join(k)}</svg>'


class Numero:
    """Un número del boletín: la edición de un día compuesta para papel."""
    ambitos = {o['n']: o['corto'] for o in leer('datos/base/portada.json')['ordenes']}
    reglamento = leer('datos/base/reglamento.json')['hitos']
    portadas = leer('datos/portadas/indice.json', {})
    motor = None  # el diccionario inglés, si hace falta

    def __init__(self, dia, dias, por_id, ediciones, cambios):
        self.dia, self.X, self.ed, self.por_id, self.cambios = dia, dias[dia], ediciones[dia], por_id, cambios
        self.num = numero(dia, ediciones)

    def antetitulo(self, p, r):
        esc = r.get('escala') or p.get('escala')
        donde = r.get('detalle') or p.get('detalle') or LUGAR.get(esc, '')
        amb = lista([self.ambitos[n] for n in (r.get('ambitos') or p.get('ambitos') or [])[:2]] or ['Sin ámbito'])
        return f'<p class="ante"><b>{C.APARTADOS[p["apartado"]][1]}</b> <span>{e(amb)}</span>{f". <span>{e(donde)}</span>" if donde else ""}</p>'

    def firma(self, p, r):
        lengua = f' En {LENG.get(p["idioma"], p["idioma"])}.' if p['idioma'] != 'es' else ''
        return f'<p class="firma"><span>{e(C.de_quien(p))}.</span>{lengua} <a href="{e(p["url"])}">Leer la fuente</a>. Reseña hecha a partir {BASE.get(r.get("base"), "de la fuente")}.{" Validada por la dirección." if r.get("revisada") and not self.ed.get("revisada") else ""}</p>'

    @staticmethod
    def grafico(g, tema, ancha=False):
        return f'<div class="graf" data-tema="{tema}"{" data-ancha" if ancha else ""} data-g="{e(json.dumps(g, ensure_ascii=False))}"></div>' if g else ''

    def imagen(self, p, cl=''):
        """La portada o la primera página, si su licencia permite enseñarla."""
        x = self.portadas.get(p['id'])
        if not x or not (PORTADAS / x['f']).exists():
            return ''
        que = 'Portada' if x['k'] == 'cubierta' else 'Primera página del original'
        return f'<figure class="cap{cl}" role="group"><a href="{e(p["url"])}"><img src="{(PORTADAS / x["f"]).as_uri()}" alt="{que} de «{e(p["titulo"])}»"></a><figcaption>{que}. <span>{e(x["l"])}</span>.</figcaption></figure>'

    def pagina(self):
        dia, X, ed, num = self.dia, self.X, self.ed, self.num
        R, P = ed['piezas'], lambda r: self.por_id[r['id']]
        ap = next(r for r in R if r['lugar'] == 'apertura')
        pr, br = [r for r in R if r['lugar'] == 'principal'], [r for r in R if r['lugar'] == 'breve']
        enl = lambda r, t: f'<a href="{C.DIR}resena/{r["id"]}/">{e(t)}</a>'
        rev = ed.get('revisada')
        nota = f'Edición revisada por la dirección el {C.fecha_larga(rev)}.' if rev else 'Selección automática y reseñas redactadas con IA a partir de cada fuente, ' + C.quien_revisa(ed)
        n, leng = collections.Counter(p['apartado'] for p in X['piezas']), collections.Counter(p['idioma'] for p in X['piezas'])
        cuenta = lista([una(n[a], u.lower(), t.lower()) for a, (t, u) in C.APARTADOS.items() if n[a]])
        lenguas = lista([f'{v} en {LENG.get(k, k)}' for k, v in leng.most_common()])
        fecha = C.dia_largo(dia).capitalize()
        # Mientras el día sigue abierto entran piezas en cada recogida: el recuento y la lista van entre marcas, dicen su hora
        # y no obligan a rehacer el PDF. Al día siguiente ya no hay marcas y se rehace una vez, con todo lo que entró.
        abierto = dia >= fecha_de_hoy()
        sigue = (lambda h: f'<!--sigue-->{h}<!--/sigue-->') if abierto else (lambda h: h)
        hora = f' <span>Recuento de las {int(X["pases"][-1]["hora"][11:13])}:{X["pases"][-1]["hora"][14:16]}.</span>' if abierto and X.get('pases') else ''
        franja = f'''<p><b>{"Hoy ha" if len(X["piezas"]) == 1 else "Hoy han"} entrado {una(len(X["piezas"]), "pieza", "piezas")}.</b> <span>{cuenta[0].upper() + cuenta[1:]}.</span> <span>Por lenguas, {lenguas}.</span>{hora} <span>La lista completa, al final.</span></p>'''

        p1 = f'''<section class="hoja portada" id="p1">
<div class="tira"><span>{e(fecha)}</span><span>Número {num}</span><a href="{C.DIR}">www.ase.es</a></div>
<header class="cabecera"><div class="logo">{hemi("#2a37a6")}<b>ASE</b></div><p>Algoritmos, Sociedad y Evidencia</p></header>
<p class="aviso">{e(nota)}</p>
<article class="apertura">{self.antetitulo(P(ap), ap)}<h1>{enl(ap, ap["titular"])}</h1>
<div class="dos"><div class="texto capitular"><p>{e(ap["resena"])}</p>{self.firma(P(ap), ap)}{self.imagen(P(ap), " cap--ap")}</div>{self.grafico(ap.get("cifra"), "albero")}</div></article>
<div class="llamadas">{"".join(f'<article>{self.antetitulo(P(r), r)}<h3>{enl(r, r["titular"])}</h3><p class="ver">Sigue en páginas interiores</p></article>' for r in pr[:4])}</div>
<div class="franja"><div class="franja__h">{hemi("#e9ad3c")}</div>{sigue(franja)}</div>
</section>'''

        extra = ''.join(f'<div class="ampl">{self.grafico(g, "noche", True)}</div>' for g in ap.get('cifras') or [])
        prin = ''
        for i, r in enumerate(pr):
            p, img = P(r), self.imagen(P(r))
            g = self.grafico(r.get('cifra'), ['claro', 'anil', 'almagra', 'albero'][i % 4])
            critica = f'<p class="critica"><b>Lectura crítica.</b> <span>{e(r["critica"])}</span></p>' if r.get('critica') else ''
            prin += f'<article class="pz{" pz--g" if g else ""}{" pz--c" if img else ""}"><div>{self.antetitulo(p, r)}<h2>{enl(r, r["titular"])}</h2><div class="texto">{img}<p>{e(r["resena"])}</p>{critica}{self.firma(p, r)}</div></div>{g}</article>'
        # en las breves solo cabe la portada de libros e informes: la primera página de un artículo no se leería
        cubierta = lambda p: self.imagen(p, ' cap--br') if self.portadas.get(p['id'], {}).get('k') == 'cubierta' else ''
        breves = ''.join(f'<article>{self.antetitulo(P(r), r)}<h3>{enl(r, r["titular"])}</h3>{cubierta(P(r))}<p>{e(r["resena"])}</p>{self.firma(P(r), r)}</article>' for r in br)
        dato = (X.get('dato') or {}).get('g')
        oficial = f'<section class="bloque junto"><h2 class="rotulo">El dato oficial del día</h2>{self.grafico(dato, "almagra", True)}</section>' if dato else ''

        hoy = dt.date.fromisoformat(dia)
        plazos = ''.join(f'<li><b>{e(C.fecha_larga(h["f"]))}</b>, <span>dentro de {una((dt.date.fromisoformat(h["f"]) - hoy).days, "día", "días")}</span>. <span>{e(h["t"])}</span> ({e(h["art"])}).</li>' for h in [h for h in self.reglamento if h['f'] > dia][:3])
        cambios = ''.join(f'<li><b>{e(c["nombre"])}.</b> <a href="{C.DIR}serie/{c["id"]}/">{e(c["texto"])}</a>.</li>' for c in [c for c in self.cambios if c['d'] <= dia][:4])
        agenda = f'<section class="bloque dos junto"><div><h2 class="rotulo">Plazos del Reglamento de IA</h2><ul class="lista">{plazos}</ul></div>' + (f'<div><h2 class="rotulo">Series y registros con cambios</h2><ul class="lista">{cambios}</ul></div>' if cambios else '') + '</section>'

        todo = ''
        for a, (t, _) in C.APARTADOS.items():
            l = [p for p in X['piezas'] if p['apartado'] == a]
            if l:
                todo += f'<h3>{t} <span>{len(l)}</span></h3><ul>' + ''.join(f'<li><a href="{e(p["url"])}"{C.en_su_lengua(p)}>{e(p["titulo"])}</a>. <span>{e(C.de_quien({**p, "fecha": ""}))}.</span></li>' for p in l) + '</ul>'
        colofon = f'''<section class="colofon junto"><div><h2 class="rotulo">Cómo se hace este boletín</h2><p>Un programa lee cada día las fuentes que declara la web, descarta lo que no trata de la IA y de la sociedad, y clasifica el resto. Un modelo de lenguaje, Claude, elige unas pocas piezas, abre su fuente y escribe titulares, reseñas e infografías. {"" if rev else "Nadie las ha revisado antes de publicarlas. "}La cobertura es parcial: pesan más el inglés y lo publicado en abierto.</p><p>Si ves un error, avísanos en <a href="https://github.com/jsprados/ase/issues/new">github.com/jsprados/ase</a>. Lo corregido queda anotado en la página de Método.</p><p class="cita">Fernández-Prados, J. S. (Dir.). ({dia[:4]}). <i>ASE. Algoritmos, Sociedad y Evidencia</i> <span>[edición del {e(C.fecha_larga(dia))}, núm. {num}]</span>. {C.DIR}dia/{dia}/</p></div><a class="qr" href="{C.DIR}dia/{dia}/">{(AQUI / "qr.svg").read_text()}<span>La edición en la web</span></a></section>'''

        return f'''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>ASE, número {num}, {e(C.fecha_larga(dia))}</title><meta name="author" content="Observatorio ASE. Dirección: Juan Sebastián Fernández-Prados"><meta name="description" content="{e(ap["titular"])}">
<link rel="stylesheet" href="{(RAIZ / "web/css/base.css").as_uri()}"><link rel="stylesheet" href="{(RAIZ / "web/css/diario.css").as_uri()}"><style>{self.estilo(fecha)}</style></head><body>
{p1}<main class="dentro"><h2 class="seccion">A fondo</h2>{extra}{prin}<h2 class="seccion">En breve</h2><div class="breves">{breves}</div>{oficial}{agenda}
<h2 class="seccion">Todo lo que ha entrado</h2><div class="todo">{sigue(todo)}</div>{colofon}</main>
<script src="{(RAIZ / "web/js/infografia.js").as_uri()}"></script><script>
document.querySelectorAll('.graf').forEach(x => {{ const g = JSON.parse(x.dataset.g), f = infografia(g, {{tema: x.dataset.tema, ancha: 'ancha' in x.dataset, titulo: x.closest('#p1') ? 'h2' : 'h3'}}); if (!f) return x.remove();
  f.setAttribute('role', 'group'); // la alternativa la lleva el dibujo, y el título y la nota se leen aparte
  const d = f.querySelector('details'); if (d) {{ const p = document.createElement('p'); p.className = 'leer'; p.textContent = g.leer || ''; d.replaceWith(p); }} x.replaceWith(f); }});
const h = document.getElementById('p1'), t = h.querySelector('h1'); let k = 100;
while (h.scrollHeight > h.clientHeight + 1 && k > 62) {{ k -= 2; h.style.setProperty('--k', k / 100); }}
</script></body></html>'''

    def estilo(self, fecha):
        return (AQUI / 'boletin.css').read_text(encoding='utf-8').replace('__F__', (AQUI / 'fuentes').as_uri()).replace('__FECHA__', f'{fecha}. Número {self.num}')


def huella(h):
    """Cambia cuando cambia lo que se lee en el PDF, no cuando cambia la carpeta donde se hace ni con lo que sigue entrando ese día."""
    h = re.sub(r'<!--sigue-->.*?<!--/sigue-->', '', h, flags=re.S)
    return hashlib.sha1(f'{VERSION}\n{re.sub(r"file://[^)" + chr(34) + r"]*/", "", h)}'.encode()).hexdigest()[:12]


def imprimir(h, destino):
    """Lo imprime tal cual y con la lista final un poco más apretada, y se queda con el que ahorre una página casi vacía."""
    a = _imprimir(h, destino)
    corto = destino.with_suffix('.corto')
    try:
        b = _imprimir(h.replace('<html ', '<html style="--todo:.95" ', 1), corto)
        if b[0] < a[0]:
            corto.replace(destino)
            a = b
    except RuntimeError as x:
        print('AVISO', x)
    corto.unlink(missing_ok=True)
    arreglado = False
    if accesible:
        titulo, lengua = html.unescape(re.search(r'<title>(.*?)</title>', h)[1]), re.search(r'<html lang="(\w+)"', h)[1]
        try:
            accesible.arreglar(destino, h, titulo, lengua)
            arreglado = True
        except Exception as x:  # noqa: BLE001
            print(f'AVISO {destino.name}: sale sin el arreglo de accesibilidad ({type(x).__name__}: {x})')
            destino.with_suffix('.ua').unlink(missing_ok=True)
    return a[0], destino.stat().st_size, arreglado


def _imprimir(h, destino):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'n.html'
        f.write_text(h, encoding='utf-8')
        for intento in range(3):
            subprocess.run([CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--allow-file-access-from-files', '--no-pdf-header-footer', '--virtual-time-budget=6000', '--generate-pdf-document-outline', f'--user-data-dir={tmp}/perfil{intento}', f'--print-to-pdf={tmp}/n.pdf', f.as_uri()], capture_output=True, timeout=120)
            b = Path(tmp, 'n.pdf').read_bytes() if Path(tmp, 'n.pdf').exists() else b''
            paginas = max([int(x) for x in re.findall(rb'/Type\s*/Pages\b[^>]*?/Count\s+(\d+)|/Count\s+(\d+)[^>]*?/Type\s*/Pages\b', b) for x in x if x] or [0])
            if b[:5] == b'%PDF-' and 2 <= paginas <= 20 and len(b) < 4e6:
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(b)
                return paginas, len(b)
    raise RuntimeError(f'{destino.name}: Chrome no ha dado un PDF válido ({paginas} páginas, {len(b)} octetos)')


def numeros(dias, por_id, ediciones):
    """Prepara todos los números. Las llamadas a construir.cargar avisan por pantalla de lo que no se publica."""
    est, cat = leer('datos/estado/series.json', {}), leer('datos/base/series.json')
    web = SITIO / 'datos' / 'series.json'
    cambios = json.loads(web.read_text(encoding='utf-8'))['cambios'] if web.exists() else sorted(({'id': s['id'], 'nombre': s['nombre'], **c} for s in cat['series'] + cat['contexto'] for c in (est.get(s['id']) or {}).get('cambios') or [] if c.get('texto')), key=lambda c: c['d'], reverse=True)
    return {d: Numero(d, dias, por_id, ediciones, cambios) for d in ediciones if d >= PRIMERO}


def corregido(num):
    """Lo que se ha retirado o corregido de ese día. Va en un comentario que no se ve: si cambia, el PDF se rehace aunque el día siga abierto."""
    l = [i for i, x in C.RETIRADAS.items() if x['dia'] == num.dia] + [f'{x["id"]} {x["que"]} {x["fecha"]}' for x in leer('datos/base/enmiendas.json', []) if (num.por_id.get(x['id']) or {}).get('dia') == num.dia]
    return f'<!--corregido: {", ".join(sorted(l))}-->' if l else ''


def composicion(num, lengua):
    h = num.pagina() + corregido(num)
    if lengua == 'es':
        return h
    if not (idioma.EN / 'ediciones' / f'{num.dia}.json').exists() or not (idioma.EN / 'interfaz.json').exists():
        return None
    if not Numero.motor:
        Numero.motor = idioma.motor()
    m = Numero.motor
    m.nombres(num.X['piezas'] + [num.por_id[r['id']] for r in num.ed['piezas']])
    fecha = C.dia_largo(num.dia).capitalize()
    h = idioma.pagina(h, m).replace(f'{fecha}. Número {num.num}', m(f'{fecha}. Número {num.num}')).replace('ASE. Algoritmos, Sociedad y Evidencia', 'ASE. Algorithms, Society and Evidence')
    return re.sub(re.escape(C.DIR) + r'(?=(?:resena|dia|serie)/|">)', C.DIR + 'en/', h).replace('>www.ase.es</a>', '>www.ase.es/en</a>')


# ---------- almacén: la rama «boletines»; prensa/podcast.py y prensa/tarjetas.py usan otra igual ----------
LEEME = '# Boletines de ASE en PDF\n\nLos hace `prensa/boletin.py`, en la rama `main`, a partir de la edición de cada día. Se sirven en https://www.ase.es/boletin/ y no se editan a mano.\n'


def git(*a, en=None, fallar=True):
    r = subprocess.run(['git', '-C', str(en or RAIZ), *a], capture_output=True, text=True)  # RAIZ se mira al llamar: las pruebas la cambian por una de usar y tirar
    if fallar and r.returncode:
        raise RuntimeError(f'git {a[0]}: {(r.stderr or r.stdout).strip()[-300:]}')
    return r


@contextlib.contextmanager
def almacen(guardar, rama='boletines', leeme=LEEME, mio=r'(?:ASE_[\w-]+\.pdf|indice\.json)', historia=True):
    """Lo ya hecho, en una carpeta aparte. Al salir, si hay algo nuevo y se pide, se guarda en su rama, donde solo queda lo `mio`. Con
    `historia=False`, la rama se queda siempre con un solo commit: es para lo que caduca y se puede volver a hacer."""
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp) / rama
        if git('fetch', '--depth', '1', 'origin', rama, fallar=False).returncode == 0:
            git('worktree', 'add', '--detach', str(c), 'FETCH_HEAD')
        else:  # la primera vez no existe: nace vacía y sin historia del código
            git('worktree', 'add', '--detach', '--no-checkout', str(c), 'HEAD')
            git('checkout', '--orphan', f'{rama}-nueva', en=c)
            git('rm', '-rfq', '.', en=c, fallar=False)
        try:
            yield c
            if guardar:
                for x in c.iterdir():
                    if x.name != '.git' and not re.fullmatch(mio, x.name):
                        shutil.rmtree(x) if x.is_dir() else x.unlink()
                (c / 'README.md').write_text(leeme, encoding='utf-8')
                git('add', '-A', en=c)
                if git('diff', '--cached', '--quiet', en=c, fallar=False).returncode:
                    git('-c', f'user.name=ASE, {rama}', '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com', 'commit', '-qm', f'{rama.capitalize()}, {dt.datetime.now(C.ZoneInfo("Europe/Madrid")):%Y-%m-%d %H:%M}', en=c)
                    if historia:
                        git('push', 'origin', f'HEAD:refs/heads/{rama}', en=c)
                    else:  # el mismo contenido, sin padre: lo que ya no hace falta no se queda en el repositorio
                        solo = git('-c', f'user.name=ASE, {rama}', '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com', 'commit-tree', 'HEAD^{tree}', '-m', f'{rama.capitalize()} de hoy', en=c).stdout.strip()
                        git('push', '--force', 'origin', f'{solo}:refs/heads/{rama}', en=c)
                    print(f'Guardado en la rama «{rama}»')
        finally:
            git('worktree', 'remove', '--force', str(c), fallar=False)
            git('branch', '-D', f'{rama}-nueva', fallar=False)


def web(guardar, segundos):
    """Hace los números que faltan o han cambiado y los deja en la web ya construida, con su enlace en la página de cada día y en el RSS."""
    fin = time.monotonic() + segundos
    with contextlib.redirect_stdout(io.StringIO()):
        todos = numeros(*C.cargar())
    with almacen(guardar) as c:
        ind = json.loads((c / 'indice.json').read_text(encoding='utf-8')) if (c / 'indice.json').exists() else {}
        hechos = fallos = 0
        for d in sorted(todos, reverse=True):
            for l in LENGUAS:
                f, h = c / nombre(d, l), composicion(todos[d], l)
                if not h:
                    continue
                x = ind.get(f.name) or {}
                if f.exists() and x.get('h') == huella(h) and (x.get('a') or not accesible):
                    continue
                if time.monotonic() > fin:
                    print(f'AVISO {f.name}: se acabó el tiempo, queda para la próxima')
                    continue
                try:
                    pag, b, a = imprimir(h, f)
                    ind[f.name] = {'h': huella(h), 'p': pag, 'b': b, **({'a': 1} if a else {})}
                    hechos += 1
                    fallos += bool(accesible) and not a  # el PDF sale, pero se cuenta como fallo para que alguien lo mire
                except Exception as x:  # noqa: BLE001
                    fallos += 1
                    print('AVISO', x)
        ind = {k: v for k, v in sorted(ind.items()) if (c / k).exists()}
        (c / 'indice.json').write_text(json.dumps(ind, indent=0) + '\n', encoding='utf-8')
        colocar(c, ind, todos)
        print(f'Boletines: {len(ind)} en la web, {hechos} hechos ahora' + (f', {fallos} con fallo' if fallos else ''))
    return fallos


def colocar(c, ind, todos):
    """Copia los PDF a la web y rellena los huecos que dejó construir.py. Si un día no tiene PDF, el hueco se borra."""
    (SITIO / 'boletin').mkdir(exist_ok=True)
    por_dia = collections.defaultdict(dict)
    for f, x in ind.items():
        d, l = f[4:14], f[15:17] if f[14] == '_' else 'es'
        if d in todos:
            shutil.copy2(c / f, SITIO / 'boletin' / f)
            por_dia[d][l] = {'p': x['p'], 'kb': round(x['b'] / 1024)}
    for raiz, l in ((SITIO, 'es'), (SITIO / 'en', 'en')):
        if not raiz.exists():
            continue
        (raiz / 'datos' / 'boletines.json').write_text(json.dumps(por_dia, separators=(',', ':')), encoding='utf-8')
        for p in raiz.glob('dia/*/index.html'):
            d = p.parent.name
            x = por_dia.get(d, {}).get(l)
            rotulo = ('Descargar el boletín en PDF', 'páginas') if l == 'es' else ('Download the bulletin as a PDF', 'pages')
            p.write_text(p.read_text(encoding='utf-8').replace('<!--boletin-->', f'<p><a class="boton" href="{C.DIR}boletin/{nombre(d, l)}">{rotulo[0]}</a> <span class="nota">{x["p"]} {rotulo[1]}, {x["kb"]} KB</span></p>' if x else ''), encoding='utf-8')
        rss = raiz / 'canales' / 'diario.xml'
        rss.write_text(re.sub(r'<!--boletin (\d{4}-\d\d-\d\d)-->', lambda m: f'<enclosure url="{C.DIR}boletin/{nombre(m[1], l)}" length="{ind[nombre(m[1], l)]["b"]}" type="application/pdf"/>' if l in por_dia.get(m[1], {}) else '', rss.read_text(encoding='utf-8')), encoding='utf-8')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('dias', nargs='*')
    ap.add_argument('--web', action='store_true')
    ap.add_argument('--guardar', action='store_true')
    ap.add_argument('--segundos', type=int, default=480, help='tiempo máximo para los que falten')
    a = ap.parse_args()
    if a.web:
        sys.exit(1 if web(a.guardar, a.segundos) else 0)
    if not a.dias:
        ap.error('falta el día, o --web')
    N = numeros(*C.cargar())
    for d in sorted(N):
        if a.dias[0] <= d <= a.dias[-1]:
            for l in LENGUAS:
                if h := composicion(N[d], l):
                    f = RAIZ / '_boletin' / nombre(d, l)
                    pag, b, _ = imprimir(h, f)
                    print(f'{f.relative_to(RAIZ)}: número {N[d].num}, {pag} páginas, {b / 1024:.0f} KB')
