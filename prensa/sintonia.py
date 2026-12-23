"""La sintonía del podcast, hecha con cuentas: doce notas que suben y bajan como el hemiciclo de la marca, una por ámbito.

No usa grabaciones ni música ajena. Devuelve señales de numpy, en mono, a 44.100 muestras por segundo.
"""
import numpy as np

SR = 44100
# re mayor sin notas de paso: re, fa sostenido, la, si, re, mi, fa sostenido, mi, re, si, la, fa sostenido
ARCO = [62, 66, 69, 71, 74, 76, 78, 76, 74, 71, 69, 66]
hz = lambda n: 440 * 2 ** ((n - 69) / 12)


def lamina(nota, seg=1.6, fuerza=1.0):
    """Un golpe de lámina de madera: fundamental, dos parciales propios de la marimba y un ataque corto."""
    t = np.arange(int(seg * SR)) / SR
    f = hz(nota)
    x = np.exp(-t * 3.4) * np.sin(2 * np.pi * f * t) + .28 * np.exp(-t * 9) * np.sin(2 * np.pi * 3.93 * f * t) + .07 * np.exp(-t * 22) * np.sin(2 * np.pi * 9.2 * f * t)
    x *= np.minimum(t / .003, 1)  # sin chasquido al empezar
    return fuerza * x * np.minimum((seg - t) / .05, 1)


def colchon(notas, seg, sube=.8, baja=2.2):
    """Un acorde tenue y sostenido, con un ligero batido entre dos afinaciones."""
    t = np.arange(int(seg * SR)) / SR
    x = sum(np.sin(2 * np.pi * hz(n) * k * t + i) / (1 + j) for j, n in enumerate(notas) for i, k in enumerate((.9985, 1.0015)))
    x += .25 * sum(np.sin(2 * np.pi * 2 * hz(n) * t) for n in notas[:3])
    return x / np.abs(x).max() * np.minimum(t / sube, 1) * np.clip((seg - t) / baja, 0, 1) ** 1.5


def sala(x, mezcla=.22):
    """Un poco de sala: cuatro ecos realimentados y dos difusores, como en los primeros reverberadores digitales."""
    x = np.concatenate([x, np.zeros(int(.9 * SR))])
    y = np.zeros_like(x)
    for ms, g in ((29.7, .74), (37.1, .72), (41.1, .7), (43.7, .68)):
        d = int(ms * SR / 1000)
        e = x.copy()
        for i in range(d, len(e), d):  # por bloques del tamaño del retardo: cada uno solo depende del anterior
            n = min(d, len(e) - i)
            e[i:i + n] += g * e[i - d:i - d + n]
        y += e / 4
    for ms, g in ((5.0, .6), (1.7, .6)):
        d = int(ms * SR / 1000)
        e = np.zeros_like(y)
        e[:d] = -g * y[:d]
        for i in range(d, len(y), d):
            n = min(d, len(y) - i)
            e[i:i + n] = -g * y[i:i + n] + y[i - d:i - d + n] + g * e[i - d:i - d + n]
        y = e
    return (1 - mezcla) * x + mezcla * y


def suma(partes, seg):
    x = np.zeros(int(seg * SR))
    for t, p in partes:
        i = int(t * SR)
        n = min(len(p), len(x) - i)
        x[i:i + n] += p[:n]
    return x


def ajusta(x, pico):
    return x / np.abs(x).max() * pico


def entrada():
    """El arco entero, y un acorde que se queda sonando debajo del saludo. Las notas acaban a los 2,3 segundos."""
    notas = [(.17 * i, lamina(n, fuerza=.7 + .3 * np.sin(np.pi * i / 11))) for i, n in enumerate(ARCO)] + [(.17 * 12, lamina(50, 2.6, .9)), (.17 * 12, lamina(74, 2.6, .8))]
    return ajusta(sala(suma(notas, 5)[:int(4.6 * SR)]), .5), ajusta(sala(colchon([50, 57, 61, 64, 66], 13)), .1)


def paso(k=0):
    """Entre dos piezas: tres notas del arco, distintas cada vez."""
    a = [ARCO[(k * 2 + j) % 7] for j in (0, 2, 3)]
    return ajusta(sala(suma([(.12 * i, lamina(n, 1.2)) for i, n in enumerate(a)], 1.5)), .26)


def toque(k):
    """En las breves, una sola nota por pieza, que va subiendo."""
    return ajusta(sala(lamina(ARCO[min(k, 6)], 1.0)), .2)


def salida():
    """El arco al revés, que baja hasta la nota de partida."""
    notas = [(.19 * i, lamina(n, fuerza=.8)) for i, n in enumerate(ARCO[6:] + [62])] + [(.19 * 7, lamina(50, 3.2, 1.0)), (.19 * 7, lamina(66, 3.2, .7)), (.19 * 7, lamina(69, 3.2, .6))]
    return ajusta(sala(suma(notas, 5.4)), .42)
