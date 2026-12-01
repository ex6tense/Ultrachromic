"""Fondo de Jellyfin en arte ASCII de verdad (texto, no imagen): atardecer en un lago con sauce llorón.
Genera fondo-ascii.css: una tira de N fotogramas de texto en un ::before fijo que sube un fotograma cada paso
(steps), así el texto se anima sin JavaScript. Los colores del atardecer son degradados recortados a las letras.
Uso: python generar_css.py   → escribe fondo-ascii.css y vista.txt (el primer fotograma)"""
import math
import random

C, R = 150, 46              # columnas y filas de cada fotograma
H = 27                      # fila del horizonte
N, PASO = 12, 0.35          # fotogramas y segundos por fotograma
SOL = (117, H - 8, 6.5)      # centro (col, fila) y radio en filas: sol bajo que asoma tras la sierra
random.seed(4)


def lienzo():
    return [[" "] * C for _ in range(R)]


def poner(g, f, c, ch):
    if 0 <= f < R and 0 <= c < C:
        g[f][c] = ch


def cresta(semilla, base, alto, suave):
    """Altura (fila) de una sierra por columna."""
    r = random.Random(semilla)
    ondas = [(r.uniform(.3, 1) / k, r.uniform(1, 2.2) * k / C * suave, r.uniform(0, 6.3)) for k in range(1, 6)]
    h = [sum(a * math.sin(2 * math.pi * w * x + p) for a, w, p in ondas) for x in range(C)]
    lo, hi = min(h), max(h)
    return [round(base - alto * (v - lo) / (hi - lo)) for v in h]


def dibujar_cresta(g, alturas, relleno=" ", desde=0, hasta=C):
    """Línea de la sierra con / \\ _ según la pendiente; debajo, el relleno hasta el horizonte."""
    for x in range(desde, hasta):
        y0 = alturas[x]
        y1 = alturas[x + 1] if x + 1 < C else y0
        ch = "/" if y1 < y0 else "\\" if y1 > y0 else "_"
        fila = min(y0, y1) if ch != "_" else y0 - 1
        for f in range(fila + 1, H):                            # tapa lo de detrás (el sol)
            g[f][x] = relleno if (f + x) % 3 == 0 else " "
        poner(g, fila, x, ch)
        for f in range(min(y0, y1) + 1, max(y0, y1)):       # pendientes fuertes: rellena el escalón
            poner(g, f, x, ch)


lejos = cresta(3, H - 1, 9, 1.0)
cerca = cresta(11, H - 1, 4, 1.6)
NUBES = [(14, 4, 22), (60, 8, 30), (112, 5, 18), (40, 14, 14)]  # col, fila, ancho
GOLONDRINAS = [(80, 3), (86, 5), (92, 2), (136, 11)]
RAMAS = [(random.uniform(-1, 1), random.randint(6, 14), random.uniform(0, 6.3)) for _ in range(26)]
LUCES = [(random.randint(40, C - 2), random.randint(H + 2, R - 2), random.randint(0, N - 1)) for _ in range(10)]


def nube(g, x, y, w, f):
    d = (f // 4) % 2                                           # se desplaza despacio, ida y vuelta
    x += d
    poner(g, y, x + 2, "."); poner(g, y, x + w - 3, ".")
    for i in range(3, w - 3):
        poner(g, y - 1 if w // 3 < i < 2 * w // 3 else y, x + i, "-" if i % 5 else "~")
    poner(g, y + 1, x, "("); poner(g, y + 1, x + w - 1, ")")
    for i in range(1, w - 1):
        poner(g, y + 1, x + i, " ")
    poner(g, y + 2, x + 1, "`")
    for i in range(2, w - 2):
        poner(g, y + 2, x + i, "-" if i % 4 else ".")
    poner(g, y + 2, x + w - 2, "'")


def sol(g, f):
    r"""Sol retro: contorno ( ) / \ y franjas horizontales en la mitad de abajo que bajan despacio."""
    cx, cy, r = SOL
    top = math.ceil(cy - r)
    for y in range(top, H):
        dy = y - cy
        if abs(dy) > r:
            continue
        w = round(2.1 * math.sqrt(max(r * r - min(dy * dy, (r - .7) ** 2), 0)))
        if y == top:
            for x in range(cx - w + 1, cx + w):
                poner(g, y, x, "_")
            continue
        izq, der = ("/", "\\") if dy < -r * 0.45 else ("\\", "/") if dy > r * 0.45 else ("(", ")")
        poner(g, y, cx - w, izq); poner(g, y, cx + w, der)
        franja = dy > 0 and (y + f // 3) % 2 == 0                 # franjas que se desplazan hacia abajo
        for x in range(cx - w + 1, cx + w):
            poner(g, y, x, "=" if franja else " ")


def sauce(g, f):
    tx = 22                                                     # el tronco sale de la orilla y se curva
    for y in range(13, R - 9):
        x = tx + round(2.5 * ((y - 13) / (R - 22)) ** 2) - 1
        poner(g, y, x - 1, "(" if y % 3 else "{"); poner(g, y, x, "|"); poner(g, y, x + 1, ")" if y % 4 else "|")
    cx, cy, rx, ry = 22, 9, 17, 6.5                             # copa: contorno irregular y hojas dentro
    vai = 1 if (f // 3) % 4 in (1, 2) else 0
    for y in range(int(cy - ry) - 1, int(cy + ry) + 1):
        for x in range(cx - rx - 2, cx + rx + 3):
            a = math.atan2(y - cy, (x - cx) / 2)
            borde = 1 + 0.12 * math.sin(5 * a) + 0.08 * math.sin(9 * a + 1)
            d = math.hypot((x - cx - vai) / rx, (y - cy) / ry) / borde
            if 0.9 < d <= 1.05:
                poner(g, y, x, "." if y < cy else "'" if (x + y) % 2 else "`")
            elif d <= 0.9:
                poner(g, y, x, "@" if (x * 7 + y * 3) % 11 == 0 else "&" if (x + y * 2) % 5 == 0 else "%" if (x * y) % 7 == 0 else "*")
    for rx_, largo, ph in RAMAS:                                # ramas que cuelgan y se mecen por la punta
        x0 = cx + round(rx_ * rx * 0.95)
        y0 = cy + round(ry * 0.6 * (1 - rx_ * rx_) ** 0.5) + 1
        for k in range(largo):
            p = k / largo
            dx = round(1.6 * math.sin(2 * math.pi * f / N + ph) * p ** 1.5)
            if (k + int(ph * 10)) % 5 == 4:
                continue
            poner(g, y0 + k, x0 + dx, ";" if k < largo - 1 else ("," if dx >= 0 else "'") if p > .5 else ":")


OLAS = {y: [(random.randint(0, C), random.randint(2, 4 + (y - H) // 3), random.choice((-1, 1))) for _ in range(5 + (y - H) // 2)]
        for y in range(H + 1, R)}                                 # ondas sueltas por fila: inicio, largo, sentido


def agua(g, f):
    cx = SOL[0]
    for y in range(H + 1, R):
        prof = (y - H) / (R - H)
        ancho = 3 + prof * 9                                      # reflejo del sol: más ancho y roto hacia abajo
        for x in range(round(cx - ancho), round(cx + ancho) + 1):
            if g[y][x] == " " and (x * 3 + y * 5 + f) % 4:
                g[y][x] = "=" if prof < .25 else "-" if (x + y + f) % 3 else "~"
        for x0, largo, sentido in OLAS[y]:
            x0 = (x0 + sentido * f) % C                           # cada onda se desliza un poco
            for i in range(largo):
                xx = (x0 + i) % C
                if g[y][xx] == " ":
                    g[y][xx] = "~" if i % 2 == 0 else "-"
    for x in range(C):                                          # línea del horizonte
        if g[H][x] == " ":
            g[H][x] = "_" if x % 7 else "-"


def orilla(g):
    for y in range(R - 12, R):
        fin = round(10 + (R - y) ** 0.5 * -2 + (y - (R - 12)) * 3.2)
        for x in range(0, max(0, fin)):
            g[y][x] = " "
        if fin > 0:
            poner(g, y, fin, "\\" if y < R - 1 else "_")
        for x in range(0, fin, 4):
            poner(g, y, x + (y % 3), "\"" if (x + y) % 3 else ",")
    for x in range(0, 46, 3):                                   # hierba alta junto al tronco
        if x % 9:
            poner(g, R - 13 + (x % 2), x, "\\|/"[(x // 3) % 3])


def fotograma(f):
    g = lienzo()
    for x, y, w in NUBES:
        nube(g, x, y, w, f)
    for i, (x, y) in enumerate(GOLONDRINAS):
        x += (f // 2) % 3
        ala = "v" if (f + i) % 4 < 2 else "~"
        poner(g, y, x, ala if ala == "v" else "-"); poner(g, y, x - 1, "\\" if ala == "v" else "~"); poner(g, y, x + 1, "/" if ala == "v" else "~")
    sol(g, f)
    dibujar_cresta(g, lejos, ".")
    dibujar_cresta(g, cerca, ":")
    agua(g, f)
    orilla(g)
    sauce(g, f)
    for x, y, k in LUCES:                                       # luciérnagas que se encienden por turnos
        if (f - k) % N < 3:
            poner(g, y, x, "*" if (f - k) % N == 1 else ".")
    return ["".join(fila).rstrip() for fila in g]


def css_str(lineas):
    return "\\A ".join(l.replace("\\", "\\\\").replace('"', '\\"') for l in lineas)


if __name__ == "__main__":
    fr = [fotograma(f) for f in range(N)]
    assert all(len(l) <= C for f in fr for l in f) and all(len(f) == R for f in fr)
    open("vista.txt", "w", encoding="utf-8").write("\n".join(fr[0]))
    texto = "\\A ".join(css_str(f) for f in fr)
    alto = f"(100vh / {R})"
    css = f"""/* Fondo en arte ASCII (texto de verdad) generado por ascii/generar_css.py: {N} fotogramas de {C}x{R} apilados en un
   ::before fijo que sube un fotograma por paso. Colores de atardecer: degradados recortados a las letras.
   Va en el login y en las páginas sin imagen de fondo (con Fondos activado, la ficha usa la imagen de lo que se ve). */
#loginPage,
html:not(.transparentDocument) .backgroundContainer:not(.withBackdrop) {{
  background: linear-gradient(#2a2347, #4a3358 45%, #7a4a5e 58%, #3a2c48 59%, #1d1a30) fixed !important;
}}
#loginPage::before,
html:not(.transparentDocument) .backgroundContainer:not(.withBackdrop)::before {{
  content: "{texto}";
  position: fixed; top: 0; left: 50%; z-index: 0; pointer-events: none;
  white-space: pre; font-family: "Cascadia Mono", Consolas, "DejaVu Sans Mono", Menlo, monospace; font-weight: 600;
  line-height: calc{alto}; font-size: max(calc(100vw / {C * 0.6:.0f}), calc{alto} * 0.82);
  color: transparent;
  background:
    radial-gradient(ellipse 22vw 26vh at 15% 22%, #b8e09a, #7fb88a 55%, transparent 75%),
    radial-gradient(ellipse 16vw 22vh at 65% 58%, #fff1b8, #ffc98a 45%, transparent 80%),
    linear-gradient(#b9a3e3 0%, #e7a6c8 32%, #ffc2a0 52%, #ffd9a8 58.6%, #c99ac0 59.5%, #8f7bc0 80%, #6b6aa8 100%);
  background-size: 100% calc(100vh); background-repeat: repeat-y;
  -webkit-background-clip: text; background-clip: text;
  opacity: .78;
  transform: translateX(-50%);
  animation: asciiFondo {N * PASO:.2f}s steps({N}) infinite;
}}
#loginPage > * {{ position: relative; z-index: 1; }}
@keyframes asciiFondo {{
  from {{ transform: translate(-50%, 0); }}
  to {{ transform: translate(-50%, -{N * 100}vh); }}
}}
@media (prefers-reduced-motion: reduce) {{
  #loginPage::before, html:not(.transparentDocument) .backgroundContainer:not(.withBackdrop)::before {{ animation: none; }}
}}
"""
    open("fondo-ascii.css", "w", encoding="utf-8").write(css)
    print(len(css) // 1024, "KB")
