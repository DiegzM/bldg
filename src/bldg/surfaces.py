"""Surface textures, drawn by code: one small grey tile per material, shared by every part that uses it.

Each entry in SURFACES is (meters per tile, pattern). A pattern takes u and v from 0 to 1 and returns a
brightness; the part's own tone or cited color is multiplied in later. Plain Python, so the validator can
read the list without Blender.
"""
import math

PIXELS = 256


def _noise(a, b, seed=0):
    """A repeatable value from 0 to 1 for a pair of whole numbers."""
    n = math.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453
    return n - math.floor(n)


def _grain(u, v, cells, amount, stretch=1):
    return 1 - amount * _noise(int(u * cells * stretch), int(v * cells), cells)


def _courses(rows, columns, joint_v, joint_u, spread, offset=0.5):
    """Bricks, blocks or shingles: rows with staggered joints and a little variation per piece."""
    def draw(u, v):
        row = int(v * rows)
        x = u * columns + (offset if row % 2 else 0)
        if (v * rows) % 1 < joint_v or x % 1 < joint_u:
            return 0.66
        return 1 - spread * _noise(int(x) % columns, row)
    return draw


def _boards(rows, shadow, across=False):
    """Overlapping boards: each course is darker just under the one above it."""
    def draw(u, v):
        p = ((u if across else v) * rows) % 1
        return (0.62 if p > 1 - shadow else 0.9 + 0.1 * p) * _grain(u, v, 64, 0.05)
    return draw


def _pantiles(u, v):
    """Half-round roof tiles: barrels side by side, a shadow at the foot of each course."""
    barrel, course = (u * 5) % 1, (v * 3) % 1
    shade = 0.62 + 0.38 * math.sin(math.pi * barrel)
    return shade * (0.7 if course < 0.1 else 1) * (1 - 0.16 * _noise(int(u * 5), int(v * 3), 3))


def _seams(u, v):
    return 0.62 if (u * 3) % 1 < 0.07 else 1 - 0.04 * _noise(int(u * 3), 0)


def _marble(u, v):
    wave = math.sin(2 * math.pi * (2 * u + v) + 2.2 * math.sin(2 * math.pi * (u + 2 * v)) + math.sin(2 * math.pi * (3 * u - v)))
    return 1 - 0.34 * max(0, 1 - abs(wave) * 5) - 0.07 * math.sin(2 * math.pi * (u - v))


def _planks(u, v):
    return (0.6 if (v * 5) % 1 < 0.06 else 1 - 0.12 * _noise(int(v * 5), 0)) * _grain(u, v, 80, 0.1, 0.1)


SURFACES = {
    "clapboard": (0.90, _boards(6, 0.12)), "shiplap": (0.84, _boards(6, 0.06)),
    "board-and-batten": (1.2, _boards(4, 0.14, across=True)),
    "wood-shingle": (0.96, _courses(6, 7, 0.12, 0.05, 0.22)), "asphalt-shingle": (1.0, _courses(7, 3, 0.08, 0.02, 0.1)),
    "slate": (1.2, _courses(6, 4, 0.06, 0.03, 0.2)), "clay-tile": (1.15, _pantiles), "standing-seam-metal": (1.35, _seams),
    "brick": (0.88, _courses(12, 4, 0.14, 0.05, 0.26)), "stone": (1.8, _courses(4, 2, 0.03, 0.015, 0.1)),
    "stucco": (1.5, lambda u, v: _grain(u, v, 128, 0.09)), "plaster": (2.0, lambda u, v: _grain(u, v, 64, 0.04)),
    "concrete": (2.4, lambda u, v: (0.85 if v < 0.01 else 1) * _grain(u, v, 96, 0.07)),
    "painted-wood": (1.0, lambda u, v: _grain(u, v, 48, 0.03, 0.1)), "plain-wood": (1.0, _planks), "marble": (1.6, _marble),
}


def pixels(name):
    """The tile as a flat list of RGBA floats, bottom row first."""
    draw = SURFACES[name][1]
    out = []
    for j in range(PIXELS):
        for i in range(PIXELS):
            g = max(0.0, min(1.0, draw((i + 0.5) / PIXELS, (j + 0.5) / PIXELS)))
            out += (g, g, g, 1.0)
    return out
