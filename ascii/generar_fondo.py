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
HORIZ = 0.56                   # altura del horizonte (fracción)
# cada zona con sus caracteres, de menos a más luz: así se lee qué es cada cosa
ZONAS = {"cielo": " .:;+x", "estrella": "+*", "luna": "oO0@", "monte": "^/\\#", "colina": ".,;:",
         "agua": "-~~=", "brillo": "~=*#", "orilla": ".,;'\"|", "tronco": "|||#", "copa": ".:+&%@", "hoja": "*", "luz": ".o*"}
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
    paradas = np.array([(14, 16, 52), (52, 36, 120), (140, 60, 160), (235, 110, 140), (255, 170, 120)], float)
    pos = np.array([0, .4, .7, .9, 1])
    c = np.stack([np.interp(t, pos, paradas[:, k]) for k in range(3)], -1)
    c += np.exp(-((xx - 0.3) ** 2 / 0.08 + (yy - 0.25) ** 2 / 0.06))[..., None] * np.array([0, 40, 70])
    return c


def sierra(xx, semilla, alto, base):
    r = np.random.default_rng(semilla)
    h = sum(r.uniform(.3, 1) / k * np.sin(2 * np.pi * (k * xx * r.uniform(1, 2.5) + r.uniform(0, 1))) for k in range(1, 7))
    return base - alto * (h - h.min()) / (np.ptp(h) or 1)


cumbre1 = sierra(xn[0], 3, 0.22, HORIZ)        # montañas lejanas
cumbre2 = sierra(xn[0], 11, 0.09, HORIZ)       # colinas cercanas
estrellas = [(rng.integers(0, int(FILAS * 0.35)), rng.integers(0, COLS), rng.integers(1, 4), rng.uniform(0, 2 * np.pi)) for _ in range(120)]
LUNA = (0.7, 0.16, 0.07)                       # x, y, radio (fracción de alto)
copa = [(rng.normal(0.1, 0.07), rng.normal(0.18, 0.08), rng.uniform(0.06, 0.11)) for _ in range(40)]
hojas = [(rng.uniform(0.04, 0.3), rng.uniform(0, 1), rng.integers(1, 3), rng.uniform(0, 2 * np.pi)) for _ in range(12)]
luciernagas = [(rng.uniform(0.3, 0.95), rng.uniform(0.62, 0.95), rng.uniform(0, 2 * np.pi), rng.integers(1, 3)) for _ in range(16)]


def escena(f):
    """Devuelve (color RGB por celda, zona por celda)."""
    fase = 2 * np.pi * (f % T) / T
    zona = np.full(yn.shape, "cielo", object)
    c = cielo(yn, xn)
    lx, ly, lr = LUNA
    d = np.hypot((xn - lx) * ASPECTO, yn - ly)
    c += (np.exp(-(d / (lr * 2.5)) ** 2) * 60)[..., None]
    luna = d < lr
    c = np.where(luna[..., None], mezcla((255, 248, 230), (215, 205, 225), (d / lr) ** 4), c)
    zona[luna] = "luna"
    for fy, fx, k, ph in estrellas:
        if not luna[fy, fx]:
            b = 0.5 + 0.5 * np.sin(k * fase + ph)
            c[fy, fx] = mezcla(c[fy, fx], (255, 250, 255), np.array(b))
            zona[fy, fx] = "estrella"
    sobre = yn < HORIZ
    m1, m2 = (yn > cumbre1[None, :]) & sobre, (yn > cumbre2[None, :]) & sobre
    c = np.where(m1[..., None], mezcla((96, 70, 150), (60, 40, 110), (yn - cumbre1) / 0.12), c)
    zona[m1] = "monte"
    c = np.where(m2[..., None], mezcla((40, 30, 80), (28, 20, 56), (yn - cumbre2) / 0.08), c)
    zona[m2] = "colina"
    # lago: reflejo del cielo y las montañas con ondas que se desplazan
    agua = ~sobre
    py = HORIZ - (yn - HORIZ) * 1.1
    prof = (yn - HORIZ) / (1 - HORIZ)
    ox = (0.003 + 0.012 * prof) * np.sin(2 * np.pi * (yn * 29) - 2 * fase) + 0.006 * prof * np.sin(2 * np.pi * (yn * 7 + xn * 3) - fase)
    rx = np.clip(xn + ox, 0, 0.999)
    ref = cielo(py, rx)
    ci = np.clip((rx * COLS).astype(int), 0, COLS - 1)
    ref = np.where((py > cumbre1[ci])[..., None], np.array([70, 50, 120.]), ref)
    ref = np.where((py > cumbre2[ci])[..., None], np.array([32, 24, 62.]), ref)
    ref = ref * (0.8 - 0.25 * prof)[..., None]
    dm = np.abs(rx - lx) * ASPECTO / (0.03 + 0.05 * prof)
    brillo = np.exp(-dm ** 2) * np.clip(np.sin(2 * np.pi * yn * 37 - 3 * fase + 3 * xn), 0, 1) * agua
    c = np.where(agua[..., None], ref + (brillo * 210)[..., None], c)
    zona[agua] = "agua"
    zona[brillo > 0.35] = "brillo"
    # orilla, tronco y copa a la izquierda (la copa se mece más arriba)
    orilla = (yn > 0.66 + 0.6 * np.clip(xn - 0.03, 0, None) ** 1.3) & (xn < 0.4)
    c = np.where(orilla[..., None], mezcla((60, 120, 90), (24, 52, 46), (yn - 0.66) / 0.34), c)
    zona[orilla] = "orilla"
    tronco = (np.abs(xn - 0.1 - 0.25 * (yn - 0.72) ** 2) * ASPECTO < 0.012 + 0.02 * yn) & (yn > 0.2) & (yn < 0.74)
    c = np.where(tronco[..., None], mezcla((70, 46, 60), (40, 26, 40), yn), c)
    zona[tronco] = "tronco"
    vaiven = 0.012 * np.sin(fase + yn * 3) * (1 - yn)
    tono = np.zeros_like(xn)
    for cx, cy, r in copa:
        dd = np.hypot((xn - cx - vaiven) * ASPECTO, yn - cy)
        tono = np.maximum(tono, np.where(dd < r, 1 - dd / r, 0))
    hoja = tono > 0
    luz = np.clip(tono * 0.8 + 0.35 * np.sin(2 * np.pi * (xn * 11 + yn * 6) + fase) + 0.25 * (xn - 0.05) * 4, 0, 1)
    c = np.where(hoja[..., None], mezcla((14, 50, 58), (110, 225, 185), luz ** 1.3), c)
    zona[hoja] = "copa"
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
            c[r_, c_], zona[r_, c_] = mezcla(c[r_, c_], (255, 235, 130), np.array(b)), "luz"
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
        img[m] = mascaras[..., None] * np.clip(col[m] * 1.15 + 10, 0, 255)[:, None, None, :]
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
