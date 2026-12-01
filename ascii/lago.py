"""lago.py: atardecer en un lago con sauce llorón, dibujado con miles de caracteres de colores.
Escribe escena.webp (la animación, bucle perfecto) y codigo.svg (este mismo archivo resaltado, desplazándose).
Uso: python lago.py [--fijo N]   (Pillow + numpy)"""
import html
import io
import keyword
import sys
import tokenize

import numpy as np
from PIL import Image, ImageDraw, ImageFont

COLS, FILAS = 266, 70          # rejilla de caracteres
CW, CH = 6, 8                  # píxeles por carácter → 1596x560
T, FPS = 48, 12                # 4 s de bucle
HZ = 0.6                       # horizonte
SOL = (0.64, 0.4, 0.05)       # x, y, radio
GLIFOS = " .:-=+*#%@"
VELO = 0.34                    # color de la escena detrás de cada carácter
FUENTE = "C:/Windows/Fonts/consola.ttf"

v, u = np.mgrid[0:FILAS, 0:COLS].astype(float)
u, v = (u + .5) / COLS, (v + .5) / FILAS
ASP = COLS * CW / (FILAS * CH)
rng = np.random.default_rng(12)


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
    (HZ - .08 - .2 * monte_r(X * 1.6, .5), (168, 120, 172)),
    (HZ - .04 - .13 * monte_r(X * 3 + 5, 2.5), (132, 92, 150)),
    (HZ - .025 - .05 * monte_r(X * 6 + 9, 4) - pinos(X, 1, 90, .05), (98, 66, 122)),
    (HZ - .005 - .02 * monte_r(X * 9 + 3, 6) - pinos(X, 2, 55, .07), (60, 42, 84)),
]
POLEN = [(rng.random(), rng.uniform(.15, .95), rng.integers(1, 3), rng.uniform(0, 6.3)) for _ in range(46)]
PETALOS = [(rng.uniform(.0, .4), rng.random(), rng.integers(1, 3), rng.uniform(0, 6.3)) for _ in range(14)]


def cielo(x, y):
    t = np.clip(y / HZ, 0, 1)
    paradas = np.array([(78, 70, 150), (150, 110, 182), (226, 140, 176), (255, 178, 150), (255, 214, 168)], float)
    c = np.stack([np.interp(t, [0, .35, .65, .88, 1], paradas[:, k]) for k in range(3)], -1)
    d = np.hypot((x - SOL[0]) * ASP, y - SOL[1])
    return c + (np.exp(-(d / .22) ** 2) * 70)[..., None] * np.array([1, .78, .5])


def escena(f):
    fase = 2 * np.pi * (f % T) / T
    cs, sn = np.cos(fase), np.sin(fase)                         # el tiempo da una vuelta: todo cierra el bucle
    c = cielo(u, v)
    # nubes bajas teñidas por el sol, que derivan despacio
    n = nubes(u * 3 + .15 * cs, v * 9 + .15 * sn)
    banda = suave(.08, .2, v) * (1 - suave(.38, .5, v))
    nube = suave(.52, .7, n) * banda
    luz = np.clip(1 - np.hypot((u - SOL[0]) * ASP, v - SOL[1]) / .9, 0, 1)
    c = mezcla(c, mezcla((170, 120, 170), (255, 200, 205), luz + .3 * (n - .5)), nube * .85)
    # sol y rayos que laten
    d = np.hypot((u - SOL[0]) * ASP, v - SOL[1])
    c = np.where((d < SOL[2])[..., None], mezcla((255, 246, 214), (255, 204, 150), d / SOL[2]), c)
    ang = np.arctan2(v - SOL[1], (u - SOL[0]) * ASP)
    rayos = brillo_r(ang * 3 + 10 + .08 * cs, .08 * sn) ** 3 * np.exp(-d / .6) * (d > SOL[2])
    c += (rayos * 110)[..., None] * np.array([1, .85, .6])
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
    ref = mezcla(ref * (.86 - .28 * prof + .08 * vetas)[..., None], (52, 48, 104), prof * .55)
    columna = np.exp(-((u - SOL[0]) * ASP / (.04 + .16 * prof)) ** 2)
    destello = (brillo_r(u * 70 + 6 * cs, v * 60 + 6 * sn) > .6) * columna
    ref = ref + (destello * 170 + columna * vetas * 50)[..., None] * np.array([1, .84, .58])
    c = np.where(agua[..., None], ref, c)
    # orilla y hierba en primer plano, a contraluz con puntas doradas
    alto_h = .86 + .5 * np.clip(u - .03, 0, None) ** 1.3 - .04 * hojas(u * 40 + 2 * np.sin(fase) * .02, 1.0) ** 2
    orilla = (v > alto_h) & (u < .6)
    c = np.where(orilla[..., None], mezcla((42, 34, 58), (230, 190, 120), suave(.025, 0, v - alto_h) * hojas(u * 120, v * 8)), c)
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
    c = np.where(follaje[..., None], mezcla((48, 36, 66), (104, 92, 84), lado * .8), c)
    borde = follaje & ~np.roll(follaje, -1, axis=1) & (lado > .35)                        # contorno iluminado
    c = np.where(borde[..., None], mezcla((150, 120, 90), (255, 214, 140), lado), c)
    # polen y luciérnagas que suben y vuelven; pétalos que caen desde el sauce
    for x0, y0, k, ph in POLEN:
        y_ = (y0 - .25 * np.sin(k * fase + ph)) % 1
        x_ = (x0 + .02 * np.sin(fase + ph)) % 1
        r_, c_ = int(y_ * FILAS), int(x_ * COLS)
        b = .55 + .45 * np.sin(2 * k * fase + ph)
        c[r_, c_] = mezcla(c[r_, c_], (255, 236, 170), np.array(b))
    for x0, y0, k, ph in PETALOS:
        y_ = (y0 + (k * f % T) / T) % 1
        r_, c_ = int(y_ * FILAS), int(((x0 + .03 * np.sin(2 * k * fase + ph)) % 1) * COLS)
        c[r_, c_] = (255, 170, 200)
    return np.clip(c, 0, 255)


def atlas():
    fuente = ImageFont.truetype(FUENTE, 9)
    out = []
    for ch in GLIFOS:
        im = Image.new("L", (CW, CH))
        ImageDraw.Draw(im).text((0, -2), ch, fill=255, font=fuente)
        out.append(np.asarray(im, float) / 255)
    return np.stack(out)


def fotograma(f, A, rotulo):
    col = escena(f)
    lum = col @ np.array([.3, .55, .15]) / 255
    i = np.clip((lum ** .9 * len(GLIFOS)).astype(int), 1, len(GLIFOS) - 1)
    tinta = np.clip(col * 1.18 + 12, 0, 255)
    img = col[:, :, None, None] * VELO + A[i][..., None] * tinta[:, :, None, None] * (1 - VELO)
    im = Image.fromarray(img.transpose(0, 2, 1, 3, 4).reshape(FILAS * CH, COLS * CW, 3).astype(np.uint8))
    d = ImageDraw.Draw(im)
    viento = 0.6 * np.sin(2 * np.pi * f / T)
    for k, texto in enumerate(("@ex6tense.ascii", f"atardecer   partículas {len(POLEN)}   viento {viento:+.1f}°")):
        d.text((12, im.height - 34 + k * 14), texto, fill=(230, 226, 240), font=rotulo)
    d.text((im.width - 90, 8), f"t {f / FPS:05.2f}s", fill=(230, 226, 240), font=rotulo)
    return im


# ---------- el panel de código: este archivo, resaltado, desplazándose ----------
COLORES = {"kw": "#c792ea", "str": "#c3e88d", "com": "#7f8a99", "num": "#f78c6c", "def": "#82aaff", "op": "#89ddff", "nom": "#d6deeb"}


def resaltar(fuente):
    lineas = [[] for _ in fuente.splitlines()]
    anterior = None
    for t in tokenize.generate_tokens(io.StringIO(fuente).readline):
        if t.type in (tokenize.NEWLINE, tokenize.NL, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER):
            continue
        tipo = ("kw" if keyword.iskeyword(t.string) else "def" if anterior in ("def", "class") else "nom") if t.type == tokenize.NAME else \
            {tokenize.STRING: "str", tokenize.COMMENT: "com", tokenize.NUMBER: "num", tokenize.OP: "op"}.get(t.type, "nom")
        (f0, c0), (f1, c1) = t.start, t.end
        partes = t.string.split("\n")
        for k, p in enumerate(partes):                          # cadenas de varias líneas
            lineas[f0 - 1 + k].append((c0 if k == 0 else 0, tipo, p))
        anterior = t.string
    return lineas


def svg_codigo(fuente, ancho=1600, alto=342, lh=18):
    lineas = resaltar(fuente)
    n = len(lineas)
    filas = []
    for k in range(2 * n):                                      # dos copias seguidas: el desplazamiento cierra el bucle
        y = 46 + k * lh
        trozos, col = [], 0
        for c0, t, p in lineas[k % n]:                          # los huecos van como espacios reales: alinea con cualquier fuente
            trozos.append(" " * max(c0 - col, 0) + f'<tspan fill="{COLORES[t]}">{html.escape(p)}</tspan>')
            col = c0 + len(p)
        filas.append(f'<text y="{y}" xml:space="preserve"><tspan x="16" fill="#4b5263">{k % n + 1:>4}</tspan>   {"".join(trozos)}</text>')
    dur = n * 0.9
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}" preserveAspectRatio="xMinYMin slice">
<style>
text {{ font: 13.5px Consolas, "Cascadia Mono", Menlo, "DejaVu Sans Mono", monospace; white-space: pre; }}
#rollo {{ animation: rollo {dur:.0f}s linear infinite; }}
@keyframes rollo {{ to {{ transform: translateY(-{n * lh}px); }} }}
@media (prefers-reduced-motion: reduce) {{ #rollo {{ animation: none; }} }}
</style>
<rect width="100%" height="100%" fill="#0b0e17" fill-opacity=".94"/>
<rect y="{alto // 2}" width="100%" height="{lh}" fill="#ffffff" fill-opacity=".05"/>
<g id="rollo">{"".join(filas)}</g>
<rect width="100%" height="30" fill="#0b0e17"/>
<text x="16" y="20" fill="#d6deeb">lago.py</text>
<text x="{ancho - 230}" y="20" fill="#9aa4b2"><tspan fill="#c3e88d">●</tspan> running · {FPS} fps</text>
<rect y="30" width="100%" height="1" fill="#ffffff" fill-opacity=".08"/>
</svg>'''


if __name__ == "__main__":
    A = atlas()
    rotulo = ImageFont.truetype(FUENTE, 12)
    if "--fijo" in sys.argv:
        fotograma(int(sys.argv[-1]) if sys.argv[-1].isdigit() else 0, A, rotulo).save("escena.png")
        sys.exit()
    fr = [fotograma(f, A, rotulo) for f in range(T)]
    assert np.array_equal(escena(T), escena(0)), "el bucle no cierra"
    fr[0].save("escena.webp", save_all=True, append_images=fr[1:], duration=1000 // FPS, loop=0, quality=72, method=6)
    fr[0].save("escena.png")                                    # fija, para quien reduce el movimiento
    open("codigo.svg", "w", encoding="utf-8").write(svg_codigo(open(__file__, encoding="utf-8").read()))
    print("escena.webp", fr[0].size, T, "fotogramas")
