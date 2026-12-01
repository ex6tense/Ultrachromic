"""Fondo ASCII animado para Jellyfin: lago al anochecer (estrellas, luna, montañas, agua con reflejo, árbol que se mece,
hojas que caen y luciérnagas). Sale un WebP animado en bucle perfecto: todo lo que se mueve es periódico en T fotogramas.
Uso: python generar_fondo.py [salida.webp] [--fijo [fotograma]]   (necesita Pillow y numpy)"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

COLS, FILAS = 200, 62          # celdas de texto
CW, CH = 7, 12                 # píxeles por celda → 1400x744
T, FPS = 96, 12                # 8 s de bucle
FUENTE, TAM = "C:/Windows/Fonts/consola.ttf", 12
FONDO = 0.28                   # cuánto color de la escena va detrás de cada carácter (suaviza)
HORIZ = 0.56                   # altura del horizonte (fracción)
# cada zona con sus caracteres, de menos a más luz: así se lee qué es cada cosa
ZONAS = {"cielo": " .:;+", "estrella": "+*", "luna": "oO0@", "monte": "^/\\#", "colina": ".,;:",
         "agua": "-~~=", "brillo": "~=*#", "orilla": ".,;'\"|", "tronco": "(|)", "copa": ".,:;*%&", "rama": ".:;!", "hoja": "*", "luz": ".o*"}
rng = np.random.default_rng(7)

y, x = np.mgrid[0:FILAS, 0:COLS].astype(float)
yn, xn = (y + .5) / FILAS, (x + .5) / COLS
ASPECTO = (COLS * CW) / (FILAS * CH)            # para que los círculos salgan redondos


def mezcla(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return np.array(a, float) * (1 - t) + np.array(b, float) * t


def cielo(yy, xx):
    """Anochecer: azul noche arriba, violeta, rosa y naranja en el horizonte, con un brillo cian a la izquierda."""
    t = np.clip(yy / HORIZ, 0, 1)
    paradas = np.array([(70, 66, 130), (128, 100, 170), (205, 130, 175), (250, 165, 160), (255, 200, 150)], float)
    pos = np.array([0, .4, .7, .9, 1])
    c = np.stack([np.interp(t, pos, paradas[:, k]) for k in range(3)], -1)
    c += np.exp(-((xx - 0.3) ** 2 / 0.08 + (yy - 0.25) ** 2 / 0.06))[..., None] * np.array([20, 10, 30])
    return c


def sierra(xx, semilla, alto, base):
    r = np.random.default_rng(semilla)
    h = sum(r.uniform(.3, 1) / k * np.sin(2 * np.pi * (k * xx * r.uniform(1, 2.5) + r.uniform(0, 1))) for k in range(1, 7))
    return base - alto * (h - h.min()) / (np.ptp(h) or 1)


cumbre1 = sierra(xn[0], 3, 0.22, HORIZ)        # montañas lejanas
cumbre2 = sierra(xn[0], 11, 0.09, HORIZ)       # colinas cercanas
estrellas = [(rng.integers(0, int(FILAS * 0.2)), rng.integers(0, COLS), rng.integers(1, 4), rng.uniform(0, 2 * np.pi)) for _ in range(25)]
LUNA = (0.66, 0.44, 0.075)                     # el sol, bajo: x, y, radio (fracción de alto)
SAUCE = (0.15, 0.24)                            # centro de la copa del sauce
ramas = [(rng.uniform(-1, 1), rng.uniform(0.08, 0.3), rng.uniform(0, 2 * np.pi), rng.uniform(0.3, 1)) for _ in range(34)]  # x relativa, largo, fase, tono
hojas = [(rng.uniform(0.05, 0.32), rng.uniform(0, 1), rng.integers(1, 3), rng.uniform(0, 2 * np.pi)) for _ in range(12)]
luciernagas = [(rng.uniform(0.3, 0.95), rng.uniform(0.62, 0.95), rng.uniform(0, 2 * np.pi), rng.integers(1, 3)) for _ in range(16)]


def escena(f):
    """Devuelve (color RGB por celda, zona por celda)."""
    fase = 2 * np.pi * (f % T) / T
    zona = np.full(yn.shape, "cielo", object)
    c = cielo(yn, xn)
    lx, ly, lr = LUNA
    d = np.hypot((xn - lx) * ASPECTO, yn - ly)
    c += (np.exp(-(d / (lr * 4)) ** 2) * 70)[..., None] * np.array([1, .75, .45])
    luna = d < lr
    c = np.where(luna[..., None], mezcla((255, 238, 200), (255, 190, 140), (d / lr) ** 2), c)
    zona[luna] = "luna"
    for fy, fx, k, ph in estrellas:
        if not luna[fy, fx]:
            b = 0.5 + 0.5 * np.sin(k * fase + ph)
            c[fy, fx] = mezcla(c[fy, fx], (255, 240, 250), np.array(b) * 0.45)
            zona[fy, fx] = "estrella"
    sobre = yn < HORIZ
    m1, m2 = (yn > cumbre1[None, :]) & sobre, (yn > cumbre2[None, :]) & sobre
    c = np.where(m1[..., None], mezcla((170, 120, 170), (130, 92, 150), (yn - cumbre1) / 0.12), c)
    zona[m1] = "monte"
    c = np.where(m2[..., None], mezcla((100, 72, 120), (78, 56, 100), (yn - cumbre2) / 0.08), c)
    zona[m2] = "colina"
    # lago: reflejo del cielo y las montañas con ondas que se desplazan
    agua = ~sobre
    py = HORIZ - (yn - HORIZ) * 1.1
    prof = (yn - HORIZ) / (1 - HORIZ)
    ox = (0.003 + 0.012 * prof) * np.sin(2 * np.pi * (yn * 29) - 2 * fase) + 0.006 * prof * np.sin(2 * np.pi * (yn * 7 + xn * 3) - fase)
    rx = np.clip(xn + ox, 0, 0.999)
    ref = cielo(py, rx)
    ci = np.clip((rx * COLS).astype(int), 0, COLS - 1)
    ref = np.where((py > cumbre1[ci])[..., None], np.array([140, 100, 150.]), ref)
    ref = np.where((py > cumbre2[ci])[..., None], np.array([84, 62, 106.]), ref)
    ref = ref * (0.85 - 0.2 * prof)[..., None]
    dm = np.abs(rx - lx) * ASPECTO / (0.04 + 0.08 * prof)
    brillo = np.exp(-dm ** 2) * np.clip(np.sin(2 * np.pi * yn * 37 - 3 * fase + 3 * xn), 0, 1) * agua
    c = np.where(agua[..., None], ref + (brillo * 170)[..., None] * np.array([1, .8, .55]), c)
    zona[agua] = "agua"
    zona[brillo > 0.35] = "brillo"
    # orilla, tronco y copa a la izquierda (la copa se mece más arriba)
    orilla = (yn > 0.66 + 0.6 * np.clip(xn - 0.03, 0, None) ** 1.3) & (xn < 0.4)
    c = np.where(orilla[..., None], mezcla((120, 140, 90), (60, 70, 60), (yn - 0.66) / 0.34), c)
    zona[orilla] = "orilla"
    # sauce llorón: tronco curvo desde la orilla, copa redondeada iluminada por el lado de la luna y ramas que cuelgan
    sx, sy = SAUCE
    tx = sx - 0.04 * ((yn - sy) / 0.5) ** 2 + 0.02 * (yn - sy)          # el tronco se curva hacia la orilla
    tronco = (np.abs(xn - tx) * ASPECTO < 0.012 + 0.03 * np.clip(yn - sy, 0, None)) & (yn > sy) & (yn < 0.73)
    c = np.where(tronco[..., None], mezcla((140, 100, 110), (70, 46, 62), np.abs(xn - tx) * ASPECTO / 0.02), c)
    zona[tronco] = "tronco"
    vaiven = 0.006 * np.sin(fase)
    ang = np.arctan2(yn - sy, (xn - sx - vaiven) * ASPECTO)
    borde = 1 + 0.12 * np.sin(5 * ang + 1) + 0.07 * np.sin(11 * ang + 2)   # contorno irregular
    dc = np.hypot((xn - sx - vaiven) * ASPECTO / 0.16, (yn - sy) / 0.15) / borde
    copa = (dc < 1) & (yn < sy + 0.06)
    luz = np.clip(0.75 + 0.6 * ((xn - sx) * ASPECTO / 0.17) - 0.5 * (yn - sy) / 0.13 + 0.15 * np.sin(2 * np.pi * (xn * 23 + yn * 17)), 0, 1)
    c = np.where(copa[..., None], mezcla((50, 80, 60), (215, 225, 140), luz * np.clip(1.2 - dc, 0, None) ** 0.7), c)
    zona[copa] = "copa"
    for rx_, largo, ph, tono in ramas:                                   # cada rama cuelga y se mece más por la punta
        x0 = sx + rx_ * 0.17 / ASPECTO * 0.95
        y0 = sy + 0.03 + 0.05 * (1 - rx_ ** 2) ** 0.5
        for fila in range(int(y0 * FILAS), int(min(y0 + largo, 0.72) * FILAS)):
            p = max(0.0, (fila / FILAS - y0) / largo)
            xc = x0 + (0.012 * np.sin(fase + ph) + 0.006 * np.sin(2 * fase + ph * 2)) * p ** 1.5 / ASPECTO * 2
            col_ = int(np.clip(xc, 0, 0.999) * COLS)
            if (fila * 7 + int(ph * 100)) % 4 == 0 or zona[fila, col_] == "tronco":
                continue                                                 # huecos entre hojas; el tronco se ve detrás
            l = np.clip(0.5 + 0.5 * tono + 0.4 * rx_ - 0.4 * p, 0.1, 1)
            c[fila, col_], zona[fila, col_] = mezcla((60, 96, 66), (220, 230, 150), np.array(l)), "rama"
    # hojas que caen (rosas): cruzan la pantalla k veces por bucle, así que vuelven a su sitio
    for hx, hy, k, ph in hojas:
        yy = (hy + (k * f % T) / T) % 1
        xx = hx + 0.02 * np.sin(2 * k * fase + ph)
        r_, c_ = int(yy * FILAS), int((xx % 1) * COLS)
        c[r_, c_], zona[r_, c_] = (255, 140, 190), "hoja"
    # luciérnagas sobre el agua
    for lxf, lyf, ph, k in luciernagas:
        b = max(0.0, np.sin(k * fase + ph)) ** 2
        if b > 0.05:
            r_, c_ = int((lyf + 0.01 * np.sin(fase + ph)) * FILAS), int((lxf + 0.01 * np.cos(fase + ph)) * COLS)
            c[r_, c_], zona[r_, c_] = mezcla(c[r_, c_], (255, 220, 150), np.array(b) * 0.8), "luz"
    return np.clip(c, 0, 255), zona


def glifos():
    fuente = ImageFont.truetype(FUENTE, TAM)
    out = {}
    for ch in sorted(set("".join(ZONAS.values()))):
        im = Image.new("L", (CW, CH))
        ImageDraw.Draw(im).text((0, -1), ch, fill=255, font=fuente)
        out[ch] = np.asarray(im, float) / 255
    return out


def fotograma(f, G):
    col, zona = escena(f)
    lum = (col @ np.array([.3, .55, .15])) / 255
    img = np.zeros((FILAS, COLS, CH, CW, 3))
    for z, chars in ZONAS.items():
        m = zona == z
        if not m.any():
            continue
        i = np.clip((lum[m] ** 0.8 * len(chars)).astype(int), 0, len(chars) - 1)
        mascaras = np.stack([G[ch] for ch in chars])[i]                 # (n, CH, CW)
        tinta = np.clip(col[m] * 1.15 + 10, 0, 255)[:, None, None, :]
        img[m] = col[m][:, None, None, :] * FONDO + mascaras[..., None] * tinta * (1 - FONDO)  # velo suave del color + carácter
    img = img.transpose(0, 2, 1, 3, 4).reshape(FILAS * CH, COLS * CW, 3)
    return Image.fromarray(img.astype(np.uint8))


if __name__ == "__main__":
    salida = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "fondo.webp"
    G = glifos()
    if "--fijo" in sys.argv:  # solo un fotograma, para ajustar rápido
        fotograma(int(sys.argv[-1]) if sys.argv[-1].isdigit() else 0, G).save(salida.rsplit(".", 1)[0] + ".png")
        sys.exit()
    fr = [fotograma(f, G) for f in range(T)]
    assert np.array_equal(np.asarray(fotograma(T, G)), np.asarray(fr[0])), "el bucle no cierra"
    fr[0].save(salida, save_all=True, append_images=fr[1:], duration=1000 // FPS, loop=0, quality=70, method=6)
    fr[0].save(salida.rsplit(".", 1)[0] + ".png")                       # vista fija (y para sin animación)
    print(salida, fr[0].size, T, "fotogramas")
