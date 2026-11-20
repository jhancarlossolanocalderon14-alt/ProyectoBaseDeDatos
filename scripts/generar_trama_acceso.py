"""Genera la trama isométrica del inicio de sesión y los trazos de sus destellos.

Cada caja se ancla en su vértice delantero inferior F (coordenadas de pantalla, lienzo 1600×1000) y
mide w (eje que sube a la izquierda), d (eje que sube a la derecha) y h (alto). Proyección 2:1.

Uso (desde la raíz del proyecto):
    python scripts/generar_trama_acceso.py
Escribe riskmap/static/images/fondo-acceso.svg e imprime los <path> de los destellos, que van dentro
del <svg class="acceso-destellos"> de riskmap/templates/auth/login.html.
Reglas: docs/sistema-de-diseno/pantallas/acceso.md.
"""
import pathlib

ANCHO, ALTO = 1600, 1000
COLORES = {
    "oliva": ("#68773F", 3.4),
    "verde": ("#174F2B", 3.1),
    "menta": ("#96C7A4", 2.4),
}


def caja(F, w, d, h):
    fx, fy = F
    v = {
        "F": (fx, fy),
        "R": (fx + d, fy - d / 2),
        "L": (fx - w, fy - w / 2),
    }
    v["Ft"] = (fx, fy - h)
    v["Rt"] = (v["R"][0], v["R"][1] - h)
    v["Lt"] = (v["L"][0], v["L"][1] - h)
    v["Bt"] = (fx + d - w, fy - (w + d) / 2 - h)
    return v


def p(pt):
    return f"{pt[0]:.1f} {pt[1]:.1f}"


def linea(a, b):
    return f"M{p(a)}L{p(b)}"


def interp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def rayado(cara, v, n, sentido):
    """Rayas paralelas dentro de una cara. sentido 'h': paralelas a la base; 'v': verticales."""
    esquinas = {"izq": ("L", "F", "Ft", "Lt"), "der": ("F", "R", "Rt", "Ft"), "arriba": ("Lt", "Ft", "Rt", "Bt")}[cara]
    a, b, c, dd = (v[k] for k in esquinas)
    trazos = []
    for k in range(1, n + 1):
        t = k / (n + 1)
        if sentido == "h":   # de la arista a-d a la b-c
            trazos.append(linea(interp(a, dd, t), interp(b, c, t)))
        else:                # de la arista a-b a la d-c
            trazos.append(linea(interp(a, b, t), interp(dd, c, t)))
    return trazos


def poligono(v, claves):
    return "M" + "L".join(p(v[k]) for k in claves) + "Z"


CARAS = {"izq": ("L", "F", "Ft", "Lt"), "der": ("F", "R", "Rt", "Ft"), "arriba": ("Lt", "Ft", "Rt", "Bt")}

# (F, w, d, h, color, {cara: rayado}, [caras tintadas], opacidad)
CAJAS = [
    # Izquierda
    ((150, 300), 260, 300, 330, "oliva", {"izq": ("h", 7)}, [], 1),
    ((470, 520), 230, 260, 250, "oliva", {"der": ("h", 5)}, ["izq"], 1),
    ((250, 870), 240, 250, 190, "verde", {"izq": ("h", 8), "arriba": ("h", 6)}, ["der"], 1),
    ((40, 1060), 200, 210, 230, "verde", {"der": ("v", 6)}, [], 1),
    ((380, 700), 150, 150, 170, "menta", {}, ["der"], .9),
    ((520, 1010), 180, 160, 150, "oliva", {"izq": ("v", 5)}, [], 1),
    # Arriba
    ((760, 140), 210, 190, 220, "oliva", {}, ["der"], 1),
    ((620, 40), 120, 140, 100, "menta", {"der": ("h", 4)}, [], .9),
    # Derecha
    ((1260, 230), 240, 280, 290, "verde", {"izq": ("h", 8)}, [], 1),
    ((1560, 330), 220, 230, 260, "menta", {"der": ("h", 7)}, [], .95),
    ((1180, 640), 200, 220, 220, "menta", {"izq": ("v", 5)}, ["der"], .95),
    ((1350, 950), 280, 260, 230, "verde", {"izq": ("h", 9)}, ["arriba", "der"], 1),
    ((1620, 760), 170, 180, 200, "oliva", {"izq": ("h", 5)}, [], 1),
    ((1080, 1040), 160, 170, 150, "verde", {"der": ("h", 5)}, [], 1),
    # Centro (detrás de la tarjeta, apenas asoma)
    ((900, 860), 260, 240, 260, "menta", {}, [], .7),
]

# Rombos y triángulos sueltos (F de un rombo plano: vértice inferior)
ROMBOS = [((330, 560), 70, "oliva"), ((1060, 520), 62, "verde"), ((1440, 520), 56, "verde"), ((610, 300), 48, "menta")]
TRIANGULOS = [((1010, 90), 70, "menta"), ((300, 120), 80, "oliva")]

# Destellos: (índice de caja, cadena de vértices, duración s, retraso s)
DESTELLOS = [
    (0, ["R", "F", "L"], 0, 0.8),
    (1, ["L", "Lt", "Bt", "Rt"], 0, 3.1),
    (2, ["L", "F", "R", "Rt"], 0, 5.0),
    (8, ["L", "F", "R"], 0, 1.6),
    (11, ["Lt", "Ft", "Rt"], 0, 3.9),
    (10, ["R", "Rt", "Bt"], 0, 6.2),
    (6, ["L", "F", "R"], 0, 2.3),
    (12, ["L", "Lt", "Bt"], 0, 0.3),
    (5, ["Lt", "Ft", "F"], 0, 4.6),
]


def generar(fondo=True):
    """(svg, destellos). Con fondo=False, la trama sola sobre transparente (franja del saludo del inicio)."""
    capas = {"menta": [], "oliva": [], "verde": []}
    tintes = []
    vertices = []
    for i, (F, w, d, h, color, rayas, tinte, op) in enumerate(CAJAS):
        v = caja(F, w, d, h)
        vertices.append(v)
        trazos = [poligono(v, ("L", "F", "R", "Rt", "Bt", "Lt")), linea(v["Ft"], v["F"]),
                  linea(v["Ft"], v["Rt"]), linea(v["Ft"], v["Lt"])]
        for cara, (sentido, n) in rayas.items():
            trazos += rayado(cara, v, n, sentido)
        capas[color].append((op, "".join(trazos)))
        for cara in tinte:
            tintes.append(poligono(v, CARAS[cara]))
    for (fx, fy), s, color in ROMBOS:
        capas[color].append((1, f"M{fx} {fy}L{fx + s} {fy - s / 2}L{fx} {fy - s}L{fx - s} {fy - s / 2}Z"))
    for (fx, fy), s, color in TRIANGULOS:
        capas[color].append((1, f"M{fx} {fy}L{fx + s} {fy - s / 2}L{fx + s} {fy + s / 2}Z"))

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ANCHO} {ALTO}" width="{ANCHO}" height="{ALTO}" preserveAspectRatio="xMidYMid slice">',
           "<!-- Mapas de Riesgo USB · trama isométrica del inicio de sesión (generada; ver docs/sistema-de-diseno/pantallas/acceso.md) -->",
           "<defs>",
           '<linearGradient id="tinte" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#B4DBBF" stop-opacity=".9"/><stop offset=".55" stop-color="#CBE6D3" stop-opacity=".55"/><stop offset="1" stop-color="#E4F2E8" stop-opacity="0"/></linearGradient>',
           '<radialGradient id="luz" cx=".5" cy=".5" r=".42"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".9"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>',
           "</defs>",
           '<g fill="url(#tinte)">' + "".join(f'<path d="{t}"/>' for t in tintes) + "</g>"]
    for color in ("menta", "oliva", "verde"):
        trazo, grosor = COLORES[color]
        for op, d in capas[color]:
            extra = f' opacity="{op}"' if op != 1 else ""
            out.append(f'<path d="{d}" fill="none" stroke="{trazo}" stroke-width="{grosor}" stroke-linejoin="round"{extra}/>')
    # Un velo claro al centro: la tarjeta queda sobre una zona más tranquila.
    if fondo:
        out.insert(out.index("</defs>") + 1, f'<rect width="{ANCHO}" height="{ALTO}" fill="#EFF2F0"/>')
        out.append(f'<rect width="{ANCHO}" height="{ALTO}" fill="url(#luz)" opacity=".3"/>')
    out.append("</svg>")
    svg = "\n".join(out) + "\n"

    # Cada trazo mide 100 (pathLength); la luz es un guion de unos 165 px que avanza a ~300 px/s durante
    # el 40 % del ciclo (la otra parte queda apagada). Así todos los destellos van a la misma velocidad.
    destellos = []
    for idx, cadena, _dur, ret in DESTELLOS:
        v = vertices[idx]
        puntos = [v[k] for k in cadena]
        largo = sum(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5 for a, b in zip(puntos, puntos[1:]))
        guion = round(165 / largo * 100, 1)
        duracion = round(largo * (1 + guion / 100) / 300 / .4, 1)
        d = "M" + "L".join(p(pt) for pt in puntos)
        destellos.append(f'<path d="{d}" pathLength="100" style="--guion: {guion}; --duracion: {duracion}s; --retraso: {ret}s"/>')
    return svg, destellos


if __name__ == "__main__":
    svg, destellos = generar()
    imagenes = pathlib.Path(__file__).resolve().parent.parent / "riskmap" / "static" / "images"
    destino = imagenes / "fondo-acceso.svg"
    destino.write_text(svg, encoding="utf-8", newline="\n")
    (imagenes / "trama-banda.svg").write_text(generar(fondo=False)[0], encoding="utf-8", newline="\n")
    print(f"Trama: {destino} y trama-banda.svg. Destellos para auth/login.html:")
    print("\n".join("    " + d for d in destellos))
