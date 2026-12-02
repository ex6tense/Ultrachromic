"""lago.py: un lago con sauce llorón, dibujado con miles de caracteres de colores, a varias horas del día.
Escribe <salida>.webp (la animación, bucle perfecto, 16:9 para ocupar toda la pantalla) y <salida>.png (fija).
Dos escenas: "lago" (sauce, sierras y camino de luz) y "pradera" (campo de margaritas bajo la luna o el sol).
Uso: python lago.py [--escena lago|pradera] [--momento atardecer|noche|amanecer|dia] [--salida escena] [--fijo N]"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

COLS, FILAS = 266, 112         # rejilla de caracteres
CW, CH = 6, 8                  # píxeles por carácter → 1596x896 (16:9)
T, FPS = 48, 12                # 4 s de bucle
HZ = 0.6                       # horizonte
GLIFOS = " .:-=+*#%@"
VELO = 0.34                    # color de la escena detrás de cada carácter
TAM = 9                        # tamaño de letra de los caracteres
if "--escena" in sys.argv and sys.argv[sys.argv.index("--escena") + 1] == "pradera":
    # la pradera va con letras diminutas y densas: el color manda y el texto es la textura, como una pintura de letras
    COLS, FILAS, CW, CH, TAM, VELO, GLIFOS = 399, 150, 4, 6, 6, .55, " .:;-=+*{}[]#@"
FUENTE = "C:/Windows/Fonts/consola.ttf"

v, u = np.mgrid[0:FILAS, 0:COLS].astype(float)
u, v = (u + .5) / COLS, (v + .5) / FILAS
ASP = COLS * CW / (FILAS * CH)
rng = np.random.default_rng(12)


def arg(nombre, defecto):
    return sys.argv[sys.argv.index(nombre) + 1] if nombre in sys.argv else defecto


# paleta de cada momento: cielo (arriba → horizonte), astro (x, y, radio, centro, borde), halo, nubes (sombra, luz),
# capas de sierra (atrás → delante), agua profunda, reflejo (tinte), orilla, follaje y borde iluminado del sauce, partículas
MOMENTOS = {
    "atardecer": dict(cielo=[(78, 70, 150), (150, 110, 182), (226, 140, 176), (255, 178, 150), (255, 214, 168)],
                      astro=(.64, .4, .05, (255, 246, 214), (255, 204, 150)), halo=(70, (1, .78, .5)), rayos=110,
                      nubes=((170, 120, 170), (255, 200, 205)), capas=[(168, 120, 172), (132, 92, 150), (98, 66, 122), (60, 42, 84)],
                      hondo=(52, 48, 104), reflejo=(1, .84, .58), orilla=((42, 34, 58), (230, 190, 120)),
                      follaje=((48, 36, 66), (104, 92, 84)), borde=((150, 120, 90), (255, 214, 140)),
                      polen=(255, 236, 170), n_polen=46, petalos=True, estrellas=0),
    "noche": dict(cielo=[(6, 8, 26), (12, 18, 50), (22, 30, 76), (36, 42, 98), (54, 56, 116)],
                  astro=(.72, .18, .03, (240, 244, 255), (196, 206, 236)), halo=(40, (.6, .7, 1)), rayos=0,
                  nubes=((22, 26, 54), (96, 108, 156)), capas=[(54, 60, 112), (42, 48, 94), (30, 34, 72), (16, 18, 44)],
                  hondo=(6, 8, 24), reflejo=(.75, .82, 1), orilla=((10, 12, 22), (90, 110, 150)),
                  follaje=((10, 12, 24), (34, 40, 60)), borde=((60, 70, 110), (170, 186, 236)),
                  polen=(206, 255, 140), n_polen=34, petalos=False, estrellas=220),  # 22 luciérnagas en la pradera (abajo)
    "amanecer": dict(cielo=[(64, 86, 150), (130, 140, 196), (226, 176, 190), (255, 198, 160), (255, 226, 184)],
                     astro=(.58, .5, .045, (255, 250, 228), (255, 214, 160)), halo=(60, (1, .85, .6)), rayos=80,
                     nubes=((150, 140, 186), (255, 220, 214)), capas=[(150, 146, 190), (118, 112, 166), (86, 82, 132), (54, 52, 94)],
                     hondo=(60, 70, 124), reflejo=(1, .88, .66), orilla=((40, 44, 64), (236, 206, 150)),
                     follaje=((44, 48, 72), (110, 110, 100)), borde=((160, 140, 110), (255, 226, 170)),
                     polen=(255, 246, 214), n_polen=30, petalos=True, estrellas=40),
    "dia": dict(cielo=[(56, 120, 214), (92, 156, 234), (140, 192, 244), (186, 220, 250), (220, 238, 252)],
                astro=(.76, .13, .04, (255, 255, 240), (255, 244, 196)), halo=(60, (1, .95, .8)), rayos=50,
                nubes=((180, 200, 228), (255, 255, 255)), capas=[(126, 160, 196), (96, 136, 160), (52, 102, 92), (30, 72, 60)],
                hondo=(26, 72, 120), reflejo=(1, 1, .9), orilla=((46, 84, 44), (170, 210, 100)),
                follaje=((34, 76, 44), (110, 170, 74)), borde=((120, 170, 80), (220, 240, 150)),
                polen=(255, 255, 230), n_polen=24, petalos=True, estrellas=0),
}
NOMBRE = arg("--momento", "atardecer")
ESCENA = arg("--escena", "lago")
P = MOMENTOS[NOMBRE]
SOL = P["astro"][:3]
ESTRELLAS = [(rng.random() * .95, rng.random() * .5, rng.integers(1, 4), rng.uniform(0, 6.3)) for _ in range(P["estrellas"])]


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mezcla(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


class Ruido:
    """Ruido de valor por octavas (fbm), repetible: cada octava es una rejilla aleatoria interpolada."""

    def __init__(self, semilla, octavas=4):
        r = np.random.default_rng(semilla)
        self.capas = [r.random((64, 64)) for _ in range(octavas)]
        for g in self.capas:  # la fila/columna 63 repite la 0: el ruido da la vuelta sin un corte visible
            g[63], g[:, 63] = g[0], g[:, 0]

    def __call__(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        total, amp, norma = 0, 1, 0
        for k, g in enumerate(self.capas):
            f = 2 ** k
            xx, yy = (x * f) % 63, (y * f) % 63
            x0, y0 = np.floor(xx).astype(int) % 63, np.floor(yy).astype(int) % 63  # % 63 puede dar 63.0 con negativos diminutos
            fx, fy = suave(0, 1, xx - x0), suave(0, 1, yy - y0)
            a = g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx
            b = g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx
            total, norma, amp = total + amp * (a * (1 - fy) + b * fy), norma + amp, amp * .5
        return total / norma


nubes, hojas, agua_r, monte_r, brillo_r, corteza = (Ruido(s) for s in (1, 2, 3, 4, 5, 6))


def pinos(x, semilla, densidad, alto):
    """Copas de pino: dientes de sierra con alturas al azar (un árbol por diente)."""
    r = np.random.default_rng(semilla).random(4096)
    k = x * densidad
    n = k.astype(int)
    return alto * (0.45 + 0.55 * r[n % 4096]) * (1 - 2 * np.abs(k - n - .5))


X = u[0]
# capas de atrás hacia delante: (cresta por columna, color) — cada una más oscura y menos brumosa
CAPAS = [
    (HZ - .08 - .2 * monte_r(X * 1.6, .5), P["capas"][0]),
    (HZ - .04 - .13 * monte_r(X * 3 + 5, 2.5), P["capas"][1]),
    (HZ - .025 - .05 * monte_r(X * 6 + 9, 4) - pinos(X, 1, 90, .05), P["capas"][2]),
    (HZ - .005 - .02 * monte_r(X * 9 + 3, 6) - pinos(X, 2, 55, .07), P["capas"][3]),
]
POLEN = [(rng.random(), rng.uniform(.15, .95), rng.integers(1, 3), rng.uniform(0, 6.3)) for _ in range(P["n_polen"])]
PETALOS = [(rng.uniform(.0, .4), rng.random(), rng.integers(1, 3), rng.uniform(0, 6.3)) for _ in range(14)]


def cielo(x, y):
    t = np.clip(y / HZ, 0, 1)
    paradas = np.array(P["cielo"], float)
    c = np.stack([np.interp(t, [0, .35, .65, .88, 1], paradas[:, k]) for k in range(3)], -1)
    d = np.hypot((x - SOL[0]) * ASP, y - SOL[1])
    return c + (np.exp(-(d / .22) ** 2) * P["halo"][0])[..., None] * np.array(P["halo"][1])


def escena(f):
    fase = 2 * np.pi * (f % T) / T
    cs, sn = np.cos(fase), np.sin(fase)                         # el tiempo da una vuelta: todo cierra el bucle
    c = cielo(u, v)
    # nubes bajas teñidas por el sol, que derivan despacio
    n = nubes(u * 3 + .15 * cs, v * 9 + .15 * sn)
    banda = suave(.08, .2, v) * (1 - suave(.38, .5, v))
    nube = suave(.52, .7, n) * banda
    luz = np.clip(1 - np.hypot((u - SOL[0]) * ASP, v - SOL[1]) / .9, 0, 1)
    for x0, y0, k, ph in ESTRELLAS:                              # estrellas que titilan (de noche y al amanecer)
        r_, c_ = int(y0 * FILAS), int(x0 * COLS)
        c[r_, c_] = mezcla(c[r_, c_], (255, 255, 255), np.array((.55 + .45 * np.sin(k * fase + ph)) * (1 - y0 * 1.4)))
    c = mezcla(c, mezcla(*P["nubes"], luz + .3 * (n - .5)), nube * .85)
    # sol y rayos que laten
    d = np.hypot((u - SOL[0]) * ASP, v - SOL[1])
    c = np.where((d < SOL[2])[..., None], mezcla(P["astro"][3], P["astro"][4], d / SOL[2]), c)
    ang = np.arctan2(v - SOL[1], (u - SOL[0]) * ASP)
    rayos = brillo_r(ang * 3 + 10 + .08 * cs, .08 * sn) ** 3 * np.exp(-d / .6) * (d > SOL[2])
    c += (rayos * P["rayos"])[..., None] * np.array([1, .85, .6])
    # sierras y bosques por capas, a contraluz
    for cresta, color in CAPAS:
        dentro = (v > cresta[None]) & (v < HZ)
        c = np.where(dentro[..., None], mezcla(color, np.array(color) * .82, (v - cresta) / .12), c)
    # lago: refleja cielo y capas con ondas, más oscuro abajo, y el camino de destellos del sol
    agua = v >= HZ
    prof = np.clip((v - HZ) / (1 - HZ), 0, 1)
    onda = agua_r(u * 5 + .25 * cs, v * 40 + .25 * sn)
    ry = HZ - (v - HZ) * 1.1
    rx = np.clip(u + (onda - .5) * (.006 + .04 * prof), 0, .999)
    ref = cielo(rx, ry)
    ci = (rx * COLS).astype(int)
    for cresta, color in CAPAS:
        ref = np.where((ry > cresta[ci])[..., None], np.array(color, float) * .9, ref)
    vetas = .5 + .5 * np.sin(v * FILAS * 2.1 + onda * 9)                  # líneas horizontales del agua
    ref = mezcla(ref * (.86 - .28 * prof + .08 * vetas)[..., None], P["hondo"], prof * .55)
    columna = np.exp(-((u - SOL[0]) * ASP / (.04 + .16 * prof)) ** 2)
    destello = (brillo_r(u * 70 + 6 * cs, v * 60 + 6 * sn) > .6) * columna
    ref = ref + (destello * 170 + columna * vetas * 50)[..., None] * np.array(P["reflejo"])
    c = np.where(agua[..., None], ref, c)
    # orilla y hierba en primer plano, a contraluz con puntas doradas
    alto_h = .86 + .5 * np.clip(u - .03, 0, None) ** 1.3 - .04 * hojas(u * 40 + 2 * np.sin(fase) * .02, 1.0) ** 2
    orilla = (v > alto_h) & (u < .6)
    c = np.where(orilla[..., None], mezcla(*P["orilla"], suave(.025, 0, v - alto_h) * hojas(u * 120, v * 8)), c)
    # sauce a contraluz: silueta oscura con borde dorado del lado del sol; ramas finas que se mecen por la punta
    tx = .1 + .06 * (v - .35) ** 2
    ancho = .012 + .03 * np.clip(v - .15, 0, None)
    tronco = (np.abs(u - tx) * ASP < ancho * ASP / 2.6) & (v > .1) & (v < .9)
    vaiven = (.01 * sn + .005 * np.sin(2 * fase + v * 5)) * np.clip(v - .05, 0, None) ** 1.5 * 5
    hu = u - vaiven
    copa = hojas(hu * 11, v * 7) * .6 + .55 - np.hypot((hu - .14) * ASP / 1.1, (v - .03) / .3)
    largo = .12 + .62 * hojas(hu * 30 + 3, 1.7) ** 1.5
    ramas = (hojas(hu * 260, v * 1.5) > .56) & (hojas(hu * 260, v * 30) > .3) & (v < largo) & (hu > -.02) & (hu < .36)
    follaje = (copa > .6) | ramas | tronco
    lado = np.clip((hu - .04) * 3.5 - v * .8 + .4 * (hojas(hu * 60, v * 60) - .5), 0, 1)   # el sol viene de la derecha
    c = np.where(follaje[..., None], mezcla(*P["follaje"], lado * .8), c)
    borde = follaje & ~np.roll(follaje, -1, axis=1) & (lado > .35)                        # contorno iluminado
    c = np.where(borde[..., None], mezcla(*P["borde"], lado), c)
    # polen y luciérnagas que suben y vuelven; pétalos que caen desde el sauce
    for x0, y0, k, ph in POLEN:
        y_ = (y0 - .25 * np.sin(k * fase + ph)) % 1
        x_ = (x0 + .02 * np.sin(fase + ph)) % 1
        r_, c_ = int(y_ * FILAS), int(x_ * COLS)
        b = .55 + .45 * np.sin(2 * k * fase + ph)
        c[r_, c_] = mezcla(c[r_, c_], P["polen"], np.array(b))
    for x0, y0, k, ph in PETALOS if P["petalos"] else []:
        y_ = (y0 + (k * f % T) / T) % 1
        r_, c_ = int(y_ * FILAS), int(((x0 + .03 * np.sin(2 * k * fase + ph)) % 1) * COLS)
        c[r_, c_] = (255, 170, 200)
    return np.clip(c, 0, 255)

# ---------- pradera: campo de margaritas en perspectiva bajo la luna o el sol ----------
HZP = .46                                                       # horizonte de la pradera, más alto que el del lago
PRADO = {  # hierba lejana (bruma), hierba en sombra, hierba con luz, pétalo, centro de la flor
    "atardecer": ((150, 104, 140), (44, 52, 52), (160, 160, 96), (255, 232, 228), (255, 190, 90)),
    "noche": ((70, 100, 170), (6, 36, 30), (44, 128, 84), (150, 172, 255), (244, 206, 70)),
    "amanecer": ((128, 128, 168), (36, 58, 62), (136, 166, 112), (255, 246, 240), (255, 210, 110)),
    "dia": ((110, 168, 130), (30, 92, 40), (136, 204, 84), (255, 255, 255), (255, 210, 40)),
}[NOMBRE]
_r = np.random.default_rng(31)
# repartidas sobre el suelo en perspectiva (más a lo lejos, donde el campo visible es más ancho), algo más densas delante que un reparto uniforme
_D = 1.6 + 26 * _r.random(1300) ** .62
FLORES = sorted(((_r.random(), (1 / d - 1 / 27.6) / (1 / 1.6 - 1 / 27.6), _r.uniform(0, 6.3), d) for d in _D), key=lambda x: x[1])  # de lejos a cerca
LEJANAS = _r.random((FILAS, COLS)) > .72                       # florecillas sueltas a lo lejos
# la noche de la pradera es la hora azul: cielo más claro y nubes iluminadas por la luna
AZUL = dict(cielo=[(16, 34, 118), (26, 66, 186), (40, 92, 214), (66, 118, 218), (104, 148, 224)], nubes=((26, 42, 104), (160, 180, 236)))
CELDA = CH / CW                                                 # una fila mide CELDA columnas


def pradera(f):
    fase = 2 * np.pi * (f % T) / T
    cs, sn = np.cos(fase), np.sin(fase)
    if NOMBRE == "noche":
        P.update(AZUL)
    c = cielo(u, v * HZ / HZP)                                  # el degradado llega al horizonte de la pradera
    for x0, y0, k, ph in ESTRELLAS:
        r_, c_ = int(y0 * HZP / HZ * FILAS), int(x0 * COLS)
        c[r_, c_] = mezcla(c[r_, c_], (255, 255, 255), np.array((.55 + .45 * np.sin(k * fase + ph)) * (1 - y0 * 1.4)))
    # nubes grandes y esponjosas, más claras por arriba
    # deriva lenta hacia la derecha; dos copias desfasadas se funden para que el bucle cierre sin saltos ni vaivén
    p = (f % T) / T
    # escala igual en x e y (con ASP) para que salgan cúmulos redondos y no franjas estiradas
    nx, ny = u * ASP * 3.4, v * 3.4
    n = (1 - p) * nubes(nx - .06 * p, ny) + p * nubes(nx - .06 * (p - 1), ny)
    centro = np.exp(-((v - .2) / .13) ** 2)                    # más nubes a media altura del cielo, sin bordes rectos
    m = n + .14 * centro
    nube = suave(.58, .68, m) if NOMBRE == "noche" else suave(.62, .72, m)  # de día, menos nubes
    c = mezcla(c, mezcla(*P["nubes"], (n - .46) * 4 - v * 1.5 + .4), nube * .92)
    # el astro, por delante de las nubes finas
    ax, ay, ar = SOL[0], SOL[1] * HZP / HZ, SOL[2]
    d = np.hypot((u - ax) * ASP, v - ay)
    c = np.where((d < ar)[..., None], mezcla(P["astro"][3], P["astro"][4], d / ar), c)
    c += (np.exp(-(d / .14) ** 2) * 120)[..., None] * np.array(P["halo"][1])
    # pinos en el horizonte
    cresta = HZP - .012 - np.maximum(pinos(X, 3, 60, .05), pinos(X + .004, 4, 75, .04)) - .015 * monte_r(X * 5, 1)
    c = np.where(((v > cresta[None]) & (v < HZP + .004))[..., None], np.array(P["capas"][3], float), c)
    # hierba en perspectiva: lejos, bruma; cerca, briznas que se mecen
    z = np.clip((v - HZP) / (1 - HZP), 0, 1)
    vaiven = .006 * np.sin(fase + u * 9 + z * 4) * z
    briznas = hojas((u + vaiven) * 420, v * (6 + 40 * (1 - z)))            # vetas verticales, como lluvia
    hierba = mezcla(PRADO[1], PRADO[2], (briznas - .3) * 1.6 + z * .15 + .2 * nubes(u * 4, v * 4))
    hierba = mezcla(hierba, PRADO[0], (1 - z) ** 5)
    puntitos = LEJANAS & (z < .25)
    hierba = np.where(puntitos[..., None], mezcla(hierba, (235, 240, 255), 1 - z * 3.5), hierba)  # franja de flores blancas
    c = np.where((v >= HZP + .004)[..., None], hierba, c)
    # margaritas: más grandes cuanto más cerca, cada una se mece con su fase
    for fx, fz, ph, dist in FLORES:
        fila = HZP + .01 + fz * (1 - HZP - .01)
        r = 11 / dist                                            # radio en filas: tamaño ∝ 1 / distancia
        cx = (fx + .004 * fz * np.sin(fase + ph)) * COLS
        cy = fila * FILAS
        if r < .8:
            rr, cc = int(cy), int(cx) % COLS
            if rr < FILAS:
                c[rr, cc] = mezcla(c[rr, cc], PRADO[3], np.array(.5 + .5 * fz))
            continue
        f0, f1 = int(cy - r), int(cy + r) + 1
        c0, c1 = int(cx - r * CELDA), int(cx + r * CELDA) + 1
        yy, xx = np.mgrid[max(f0, 0):min(f1, FILAS), max(c0, 0):min(c1, COLS)]
        if not yy.size:
            continue
        dy, dx = yy + .5 - cy, (xx + .5 - cx) / CELDA
        dd, ang = np.hypot(dx, dy), np.arctan2(dy, dx)
        borde_p = r * (.78 + .22 * np.cos(8 * ang + ph))
        petalo = dd < borde_p
        contorno = petalo & (dd > borde_p - .9) & (r > 2.5)                 # línea oscura que marca cada pétalo
        centro = dd < r * .3
        trozo = c[yy, xx]
        luz = np.clip(.75 - dy / r * .25, 0, 1)                  # algo más claras por arriba
        trozo = np.where(petalo[..., None], mezcla(np.array(PRADO[3]) * .7, PRADO[3], luz), trozo)
        trozo = np.where(contorno[..., None], np.array(PRADO[3]) * .45, trozo)
        trozo = np.where(centro[..., None], np.array(PRADO[4], float), trozo)
        c[yy, xx] = trozo
    # luciérnagas o polen sobre el campo
    for x0, y0, k, ph in POLEN:
        y_ = HZP + (y0 % .5) * (1 - HZP) * 1.6 - .04 * np.sin(k * fase + ph)
        r_, c_ = int(np.clip(y_, 0, .999) * FILAS), int(((x0 + .02 * np.sin(fase + ph)) % 1) * COLS)
        b = .55 + .45 * np.sin(2 * k * fase + ph)
        yy, xx = np.mgrid[max(r_ - 3, 0):min(r_ + 4, FILAS), max(c_ - 4, 0):min(c_ + 5, COLS)]
        brillo = np.exp(-(((yy - r_) * CELDA) ** 2 + (xx - c_) ** 2) / 5) * b    # halo de la luciérnaga
        c[yy, xx] = c[yy, xx] + brillo[..., None] * np.array(P["polen"]) * .8
    return np.clip(c, 0, 255)


def atlas():
    fuente = ImageFont.truetype(FUENTE, TAM)
    out = []
    for ch in GLIFOS:
        im = Image.new("L", (CW, CH))
        ImageDraw.Draw(im).text((0, -2 if TAM > 6 else -1), ch, fill=255, font=fuente)
        out.append(np.asarray(im, float) / 255)
    return np.stack(out)


def fotograma(f, A, rotulo):
    col = DIBUJAR(f)
    lum = col @ np.array([.3, .55, .15]) / 255
    i = np.clip((lum ** .9 * len(GLIFOS)).astype(int), 1, len(GLIFOS) - 1)
    tinta = np.clip(col * 1.18 + 12, 0, 255)
    img = col[:, :, None, None] * VELO + A[i][..., None] * tinta[:, :, None, None] * (1 - VELO)
    im = Image.fromarray(img.transpose(0, 2, 1, 3, 4).reshape(FILAS * CH, COLS * CW, 3).astype(np.uint8))
    d = ImageDraw.Draw(im)
    viento = 0.6 * np.sin(2 * np.pi * f / T)
    datos = (f"margaritas {len(FLORES)}   {'luciérnagas' if NOMBRE == 'noche' else 'polen'} {len(POLEN)}   letras {COLS * FILAS:,}"
             if ESCENA == "pradera" else f"{ESCENA} · {NOMBRE}   partículas {len(POLEN)}   viento {viento:+.1f}°")
    for k, texto in enumerate(("@ex6tense.ascii", datos)):
        d.text((12, im.height - 34 + k * 14), texto, fill=(230, 226, 240), font=rotulo)
    d.text((im.width - 90, 8), f"t {f / FPS:05.2f}s", fill=(230, 226, 240), font=rotulo)
    return im


DIBUJAR = pradera if ESCENA == "pradera" else escena

if __name__ == "__main__":
    A = atlas()
    rotulo = ImageFont.truetype(FUENTE, 12)
    salida = arg("--salida", "escena")
    if "--fijo" in sys.argv:
        fotograma(int(arg("--fijo", "0")), A, rotulo).save(salida + ".png")
        sys.exit()
    fr = [fotograma(f, A, rotulo) for f in range(T)]
    assert np.array_equal(DIBUJAR(T), DIBUJAR(0)), "el bucle no cierra"
    fr[0].save(salida + ".webp", save_all=True, append_images=fr[1:], duration=1000 // FPS, loop=0, quality=int(arg("--calidad", "72")), method=6)
    fr[0].save(salida + ".png")                                 # fija, para quien reduce el movimiento
    print(salida + ".webp", fr[0].size, T, "fotogramas")
