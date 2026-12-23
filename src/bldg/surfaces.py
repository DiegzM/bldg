"""Surface textures, drawn by code: one small grey tile per material, shared by every part that uses it.

Each entry in SURFACES is (meters per tile, pattern). A pattern takes u and v from 0 to 1 and returns a
brightness; the part's own tone or cited color is multiplied in later. Dark means low: the same tile also
gives the relief (a normal map), so mortar joints and tile overlaps catch the light. RELIEF says how deep.
Plain Python, so the validator can read the list without Blender.

To add a surface: write a pattern that tiles (u = 0 and u = 1 must match, the same for v), add it to
SURFACES at its real size and to RELIEF, and keep the tile at PIXELS. Most new looks are a mix of the
helpers below: _courses (bricks, blocks, shingles), _boards, _mottle (stucco, plaster, weathering).
"""
import math

PIXELS = 512  # 512 x 512 is plenty at real-world scale: a brick is about 40 pixels wide


def _noise(a, b, seed=0):
    """A repeatable value from 0 to 1 for a pair of whole numbers."""
    n = math.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453
    return n - math.floor(n)


def _smooth(u, v, cells, seed=0):
    """Soft value noise that tiles: `cells` lattice points across the tile, blended between them."""
    x, y = u * cells, v * cells
    i, j = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _noise(i % cells, j % cells, seed), _noise((i + 1) % cells, j % cells, seed)
    c, d = _noise(i % cells, (j + 1) % cells, seed), _noise((i + 1) % cells, (j + 1) % cells, seed)
    return (a + (b - a) * fx) + ((c + (d - c) * fx) - (a + (b - a) * fx)) * fy


def _mottle(u, v, amount, cells=4, seed=0):
    """Broad cloudy variation, as in hand-troweled stucco or weathered stone. 1 is the plain tone."""
    n = _smooth(u, v, cells, seed) * 0.5 + _smooth(u, v, cells * 2, seed + 1) * 0.3 + _smooth(u, v, cells * 4, seed + 2) * 0.2
    return 1 - amount * n


def _grain(u, v, cells, amount, stretch=1):
    return 1 - amount * _noise(int(u * cells * stretch), int(v * cells), cells)


def _courses(rows, columns, joint_v, joint_u, spread, offset=0.5, joint=0.62, bevel=0.0, speckle=0.0, seed=0):
    """Bricks, blocks or shingles: rows with staggered joints, a tone per piece, darker joints and edges."""
    def draw(u, v):
        row = int(v * rows) % rows
        fv = (v * rows) % 1
        x = u * columns + (offset if row % 2 else 0)
        fu = x % 1
        if fv < joint_v or fu < joint_u:
            return joint * _grain(u, v, 96, 0.08)
        piece = 1 - spread * _noise(int(x) % columns, row, seed)
        if bevel:  # the faces round off toward the joints
            edge = min((fv - joint_v) / (1 - joint_v), 1 - fv, (fu - joint_u) * columns / rows * 3, (1 - fu) * columns / rows * 3)
            piece *= 1 - bevel * max(0, 1 - edge / 0.12)
        if speckle:
            piece *= 1 - speckle * _noise(int(u * 211), int(v * 211), 7) ** 3
        return piece
    return draw


def _boards(rows, shadow, across=False):
    """Overlapping boards: each course is darker just under the one above it."""
    def draw(u, v):
        p = ((u if across else v) * rows) % 1
        return (0.62 if p > 1 - shadow else 0.9 + 0.1 * p) * _grain(u, v, 64, 0.05)
    return draw


def _pantiles(u, v):
    """Half-round clay roof tiles: barrels side by side, each a little different in tone, a shadow at each course's foot."""
    across, courses = 5, 3
    barrel, course = (u * across) % 1, (v * courses) % 1
    column, row = int(u * across) % across, int(v * courses) % courses
    shade = 0.42 + 0.58 * math.sin(math.pi * barrel)
    lap = 0.58 + 0.42 * min(1, course / 0.14) if course < 0.14 else 1  # the course above throws a short shadow
    tone = 1 - 0.28 * _noise(column, row, 3) - 0.06 * _smooth(u, v, 8, 4)
    return shade * lap * tone


def _seams(u, v):
    return 0.62 if (u * 3) % 1 < 0.07 else 1 - 0.04 * _noise(int(u * 3), 0)


def _marble(u, v):
    wave = math.sin(2 * math.pi * (2 * u + v) + 2.2 * math.sin(2 * math.pi * (u + 2 * v)) + math.sin(2 * math.pi * (3 * u - v)))
    return 1 - 0.34 * max(0, 1 - abs(wave) * 5) - 0.07 * math.sin(2 * math.pi * (u - v))


def _planks(u, v):
    return (0.6 if (v * 5) % 1 < 0.06 else 1 - 0.12 * _noise(int(v * 5), 0)) * _grain(u, v, 80, 0.1, 0.1)


def _stucco(u, v):
    return _mottle(u, v, 0.12, 3) * _grain(u, v, 256, 0.05)


_blocks = _courses(4, 2, 0.012, 0.006, 0.05, joint=0.74)


def _scored(u, v):
    """Stucco scored with thin joints to look like coursed stone blocks, common on 1900-1940 buildings."""
    return _blocks(u, v) * _stucco(u, v)


def _faux_marble(u, v):
    """Marble, real or painted (marbleized plaster): soft clouds crossed by a few dark veins."""
    wave = math.sin(2 * math.pi * (u + v) + 6 * (_smooth(u, v, 3, 8) - 0.5))
    vein = max(0, 1 - abs(wave) * 9)
    return _mottle(u, v, 0.3, 3, 9) * _mottle(u, v, 0.12, 9, 11) * (1 - 0.12 * vein)


def _weathered_marble(u, v):
    """Old marble out of doors: soft patches, faint nearly level streaks along the stone's bed. No joints, so it suits columns too."""
    bed = sum(_smooth(u, (v * k) % 1, 4, 31 + k) for k in (7, 11)) / 2  # soft noise squeezed upright: long level streaks
    return _mottle(u, v, 0.12, 4, 32) * (1 - 0.08 * bed) * (1 - 0.05 * _smooth(u, v, 40, 34)) * _grain(u, v, 128, 0.03)


def _stencil(u, v):
    """Painted or gilded ornament: a repeating scroll of leaves and rosettes, drawn in dark lines on a light ground.

    A generic stand-in for decorative painting; it does not copy any real pattern.
    """
    x, y = (u * 4) % 1 - 0.5, (v * 4) % 1 - 0.5
    r, a = math.hypot(x, y), math.atan2(y, x)
    rosette = abs(r - 0.16 - 0.05 * math.cos(6 * a)) < 0.025
    scroll = abs(math.sin(8 * math.pi * u + 3 * math.sin(4 * math.pi * v))) < 0.12 and r > 0.28
    leaf = abs(r - 0.42 - 0.04 * math.sin(10 * a)) < 0.02
    line = 0.5 if (rosette or leaf) else 0.72 if scroll else 1
    return line * _mottle(u, v, 0.1, 4, 10)


_tesserae = _courses(32, 32, 0.08, 0.08, 0.3, offset=0.0, joint=0.55)


def _mosaic(u, v):
    """Small square tiles (tesserae), each a little different: gold or colored mosaic."""
    return _tesserae(u, v)


_brick = _courses(12, 4, 0.14, 0.05, 0.3, joint=0.6, bevel=0.18, speckle=0.25)
_stone = _courses(4, 2, 0.03, 0.015, 0.12, joint=0.58, bevel=0.1)



def _rubble(across=6, up=9):
    """Field stones of all sizes in lime mortar: the nearest of a jittered set of points owns each spot; mortar lies between."""
    near = {}  # for each cell, the points around it: (x, y, size, tone)
    for i in range(across):
        for j in range(up):
            near[i, j] = [(a + 0.15 + 0.7 * _noise(a % across, b % up, 21), b + 0.15 + 0.7 * _noise(a % across, b % up, 22),
                           0.16 * _noise(a % across, b % up, 24), _noise(a % across, b % up, 23)) for a in (i - 1, i, i + 1) for b in (j - 1, j, j + 1)]

    def draw(u, v):
        x, y = (u % 1) * across, (v % 1) * up
        first, second, tone = 9.0, 9.0, 0.0
        for px, py, size, shade in near[int(x), int(y)]:
            d = math.hypot(px - x, (py - y) * 0.9) - size
            if d < first:
                first, second, tone = d, first, shade
            elif d < second:
                second = d
        gap = second - first
        if gap < 0.09:
            return 0.74 * _grain(u, v, 96, 0.1)
        return (1 - 0.3 * tone) * (0.86 + 0.14 * min(1, (gap - 0.09) / 0.2)) * _mottle(u, v, 0.12, 6, 25)
    return draw


SURFACES = {
    "clapboard": (0.90, _boards(6, 0.12)), "shiplap": (0.84, _boards(6, 0.06)),
    "board-and-batten": (1.2, _boards(4, 0.14, across=True)),
    "wood-shingle": (0.96, _courses(6, 7, 0.12, 0.05, 0.22)), "asphalt-shingle": (1.0, _courses(7, 3, 0.08, 0.02, 0.1)),
    "slate": (1.2, _courses(6, 4, 0.06, 0.03, 0.2)), "clay-tile": (1.15, _pantiles), "standing-seam-metal": (1.35, _seams),
    "corrugated-metal": (0.8, lambda u, v: 0.9 + 0.1 * math.sin(2 * math.pi * 10 * u)),  # upright ribs 8 cm apart
    "brick": (0.88, lambda u, v: _brick(u, v) * _mottle(u, v, 0.08, 2, 5)),
    "stone": (1.8, lambda u, v: _stone(u, v) * _mottle(u, v, 0.1, 3, 6)),
    "rubble-stone": (2.0, _rubble()),
    "stucco": (1.5, _stucco), "scored-stucco": (1.6, _scored), "plaster": (2.0, lambda u, v: _mottle(u, v, 0.05, 2) * _grain(u, v, 64, 0.03)),
    "concrete": (2.4, lambda u, v: (0.85 if v < 0.01 else 1) * _mottle(u, v, 0.08, 4) * _grain(u, v, 96, 0.05)),
    "painted-wood": (1.0, lambda u, v: _grain(u, v, 48, 0.03, 0.1)), "plain-wood": (1.0, _planks), "marble": (1.6, _marble),
    "weathered-marble": (2.6, _weathered_marble),
    "faux-marble": (2.2, _faux_marble), "stencil": (1.4, _stencil), "mosaic": (0.6, _mosaic),
}

# How deep the relief looks: 0 is flat. Joints and overlaps are deep, troweled surfaces shallow, polished ones flat.
RELIEF = {
    "clapboard": 3, "shiplap": 2, "board-and-batten": 3, "wood-shingle": 3, "asphalt-shingle": 1.5, "slate": 2,
    "clay-tile": 7, "standing-seam-metal": 2, "corrugated-metal": 3, "brick": 4, "stone": 4, "rubble-stone": 4, "stucco": 1.2, "scored-stucco": 2.5,
    "plaster": 0.6, "concrete": 1, "painted-wood": 0.5, "plain-wood": 1.5, "marble": 0, "weathered-marble": 0.6,
    "faux-marble": 0, "stencil": 0.4, "mosaic": 2,
}


def _greys(name):
    draw = SURFACES[name][1]
    return [[max(0.0, min(1.0, draw((i + 0.5) / PIXELS, (j + 0.5) / PIXELS))) for i in range(PIXELS)] for j in range(PIXELS)]


def _encoded(g):
    """glTF reads color textures as sRGB, so store each brightness so that it decodes back to itself."""
    return 12.92 * g if g <= 0.0031308 else 1.055 * g ** (1 / 2.4) - 0.055


def pixels(name):
    """The tile as a flat list of RGBA floats, bottom row first, encoded so the viewer multiplies by the brightness itself."""
    return [x for row in _greys(name) for g in row for x in (_encoded(g),) * 3 + (1.0,)]


def normals(name):
    """The relief as a tangent-space normal map (flat list of RGBA floats), or None for a flat surface."""
    depth = RELIEF.get(name, 0)
    if not depth:
        return None
    h, n, out = _greys(name), PIXELS, []
    scale = depth * n / 512
    for j in range(n):
        up, down, row = h[(j + 1) % n], h[j - 1], h[j]
        for i in range(n):
            dx, dy = (row[(i + 1) % n] - row[i - 1]) * scale, (up[i] - down[i]) * scale
            length = math.sqrt(dx * dx + dy * dy + 1)
            out += (0.5 - 0.5 * dx / length, 0.5 - 0.5 * dy / length, 0.5 + 0.5 / length, 1.0)
    return out
