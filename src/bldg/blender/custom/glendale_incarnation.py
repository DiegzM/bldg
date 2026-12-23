"""Incarnation Church, Glendale (glendale-incarnation): this building's own generators.

Written from scratch in run 5, after a 2026 aerial gave the roof plan. Everything is drawn in the building's own
coordinates (+X east, +Y north, Z up, meters) and placed at [0, 0, 0], so params read as places in the building.
A wall is a `Face`: u runs along it (y on E and W faces, x on N and S faces), d is the depth into it from its outer
plane (negative d stands proud), z is the height. Laid-on trim stands 1.2 cm proud; ends tuck 1 cm or stop short.
"""
import math

from ..generators import arc, generator

B = "glendale-incarnation"
BASE = -1.4  # where the walls start: below the yard, which falls about 1.05 m behind the Brand sidewalk (z 0)
YARD = -1.2  # where the back rooms' walls start: the yard behind lies about a meter lower
P = 0.012  # how far trim stands proud of the face under it
SALMON, DEEP, GREEN, IRON, GOLD = "#c08670", "#a8705c", "#5f8c7c", "#2e2a26", "#b08a3c"
OAK, DARK, LEAD, CREAM, ROSE = "#8a5a32", "#5a3218", "#2e3238", "#ece5cf", "#c49a7c"
GLOW = "~#ffe2a6"
STAINED = ("~#2342b8", "~#2f5fd6", "~#1c2f8e", "~#3f86d8", "~#2342b8", "~#a8322c", "~#2f5fd6", "~#2e8a55", "~#1c2f8e", "~#3f86d8", "~#2342b8", "~#c99a35", "~#2f5fd6")


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


class Face:
    """An upright plane. `side` is the way it looks (E, W, N, S); `at` is its x (E, W) or y (N, S)."""

    def __init__(self, side, at):
        self.side, self.at, self.sign = side, at, 1 if side in "EN" else -1

    def p(self, u, d, z):
        c = self.at - self.sign * d
        return (c, u, z) if self.side in "EW" else (u, c, z)

    def box(self, s, u0, u1, d0, d1, z0, z1, mat):
        a, b = self.p(u0, d0, z0), self.p(u1, d1, z1)
        s.box(*(min(i, j) for i, j in zip(a, b)), *(max(i, j) for i, j in zip(a, b)), mat)

    def prism(self, s, outline, d0, d1, mat):
        s.solid([self.p(u, d0, z) for u, z in outline], [self.p(u, d1, z) for u, z in outline], mat)

    def disc(self, s, u, z, r, d0, d1, mat, n=24):
        self.prism(s, [(u + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)], d0, d1, mat)

    def ring(self, s, u, z, r, w, d0, d1, mat, n=24, a0=0.0, a1=2 * math.pi):
        for i in range(n):
            a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            self.prism(s, [(u + q * math.cos(t), z + q * math.sin(t)) for q, t in ((r, a), (r, b), (r - w, b), (r - w, a))], d0, d1, mat)

    def bar(self, s, a, b, w, d0, d1, mat):
        """A straight strip of width w on the face from a to b, both (u, z)."""
        n = math.hypot(b[0] - a[0], b[1] - a[1])
        x, y = -(b[1] - a[1]) / n * w / 2, (b[0] - a[0]) / n * w / 2
        self.prism(s, [(a[0] + x, a[1] + y), (b[0] + x, b[1] + y), (b[0] - x, b[1] - y), (a[0] - x, a[1] - y)], d0, d1, mat)


def _z(top, u):
    for (a, za), (b, zb) in zip(top, top[1:]):
        if a - 1e-9 <= u <= b + 1e-9:
            return za + (zb - za) * (u - a) / (b - a)
    return top[-1][1]


def _wall(s, f, z0, top, t, holes=(), mat="wall", d=0.0):
    """A wall from z0 to a drawn top line [(u, z), ...], `t` thick, with rectangular holes [u0, u1, z0, z1]."""
    cuts = sorted({round(u, 4) for u, _ in top} | {round(v, 4) for h in holes for v in h[:2] if top[0][0] < v < top[-1][0]})
    for a, b in zip(cuts, cuts[1:]):
        m, z = (a + b) / 2, z0
        for h in sorted((h for h in holes if h[0] < m < h[1]), key=lambda h: h[2]):
            if h[2] > z + 1e-6:
                f.box(s, a, b, d, d + t, z, h[2], mat)
            z = max(z, h[3])
        if z < min(_z(top, a), _z(top, b)):
            f.prism(s, [(a, z), (b, z), (b, _z(top, b)), (a, _z(top, a))], d, d + t, mat)


def _flat(u0, u1, z):
    return [(u0, z), (u1, z)]


def _rand(*k):
    v = math.sin(sum((i + 1) * 12.9898 * x for i, x in enumerate(k))) * 43758.5453
    return v - math.floor(v)


def _stained(s, f, u0, u1, z0, z1, d, seed, figure=False):
    """Leaded stained glass seen from inside: pieces of colored light between dark leads, with a robed figure if asked."""
    f.box(s, u0, u1, d, d + 0.01, z0, z1, LEAD)
    n, m = max(2, round((u1 - u0) / 0.13)), max(4, round((z1 - z0) / 0.19))
    grid = [[(u0 + (u1 - u0) * (i + (0 if i in (0, n) else 0.5 * (_rand(i, j, seed) - 0.5))) / n,
              z0 + (z1 - z0) * (j + (0 if j in (0, m) else 0.6 * (_rand(j, i, seed + 5) - 0.5))) / m) for i in range(n + 1)] for j in range(m + 1)]
    robe = ("~#3f86d8", "~#d8c39a", "~#7fb2dd", "~#c99a35")[seed % 4]
    for j in range(m):
        for i in range(n):
            q = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
            cu, cz = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
            h, w = (cz - z0) / (z1 - z0), abs(cu - (u0 + u1) / 2) / (u1 - u0)
            tone = STAINED[int(_rand(i, j, seed + 11) * len(STAINED))]
            f.prism(s, [(cu + (a - cu) * 0.9, cz + (b - cz) * 0.93) for a, b in q], d + 0.01, d + 0.018, tone)
    if figure:  # a robed saint over the pieces: robe, mantle, face and halo, in plain shapes
        c, w, h = (u0 + u1) / 2, u1 - u0, z1 - z0
        mantle = ("~#8e4a2c", "~#1f7a44", "~#7a3f2a", "~#1c2f8e")[seed % 4]
        z = lambda q: z0 + h * q
        f.prism(s, [(c - 0.27 * w, z(0.14)), (c + 0.27 * w, z(0.14)), (c + 0.25 * w, z(0.6)), (c + 0.15 * w, z(0.79)), (c - 0.15 * w, z(0.79)), (c - 0.25 * w, z(0.6))], d + 0.0165, d + 0.025, mantle)
        f.prism(s, [(c - 0.11 * w, z(0.12)), (c + 0.11 * w, z(0.12)), (c + 0.09 * w, z(0.77)), (c - 0.09 * w, z(0.77))], d + 0.022, d + 0.031, robe)
        f.disc(s, c, z(0.79) + 0.17 * w, 0.23 * w, d + 0.0275, d + 0.037, "~#a8322c", 16)
        f.disc(s, c, z(0.79) + 0.15 * w, 0.13 * w, d + 0.033, d + 0.043, "~#d9a27c", 12)


def _window(s, f, u0, u1, z0, z1, t, seed=0, glass=0.2, sill=0.28, bars=2, lining=SALMON, stained=True, figure=False, both=True):
    """What goes in a hole [u0, u1, z0 - sill, z1]: salmon reveals, a sloped sill, dark leaded glass outside and stained
    glass inside. The hole itself is cut by the wall."""
    w, low = 0.03, z0 - sill
    ins = t + 0.004 if both else glass + 0.02
    f.box(s, u0, u0 + w, 0.012, ins, low, z1, lining)
    f.box(s, u1 - w, u1, 0.012, ins, low, z1, lining)
    f.box(s, u0 + w, u1 - w, 0.012, ins, z1 - w, z1, lining)
    s.solid([f.p(u0 + w, a, z) for a, z in ((0.02, low), (glass, low), (glass, z0), (0.02, low + 0.03))],
            [f.p(u1 - w, a, z) for a, z in ((0.02, low), (glass, low), (glass, z0), (0.02, low + 0.03))], lining)
    if both:
        f.box(s, u0 + w, u1 - w, glass + 0.03, ins, low, z0 - 0.02, lining)
    f.box(s, u0 + w, u1 - w, glass, glass + 0.02, z0, z1 - w, LEAD)
    for k in range(1, bars + 1):
        z = z0 + (z1 - z0) * k / (bars + 1)
        f.box(s, u0 + w, u1 - w, glass - 0.02, glass - 0.001, z - 0.018, z + 0.018, "#8d8a84")
    if stained:
        _stained(s, f, u0 + w, u1 - w, z0, z1 - w - 0.012, glass + 0.025, seed, figure)


def _coping(s, f, u0, u1, z, h=0.28, mat=ROSE, d1=0.002):
    """The painted band along a parapet's top."""
    f.box(s, u0, u1, -P, d1, z - h, z + 0.01, mat)


def _plinth(s, f, u0, u1, z0=0.0, h=0.62, d1=0.002):
    """The deep salmon base, with the paler band over it."""
    f.box(s, u0, u1, -0.05, d1, z0, h, DEEP)
    f.box(s, u0, u1, -0.028, d1, h, h + 0.22, ROSE)


def _leaf(s, f, u0, u1, z0, z1, d, panels=2, light=True, mat=OAK):
    """One door leaf: raised square panels with a pyramid center, and a light of round leaded panes at the top."""
    f.box(s, u0, u1, d, d + 0.05, z0, z1, mat)
    w, h, m = u1 - u0, z1 - z0, 0.11 * (u1 - u0) + 0.04
    top = z1 - 0.1
    if light:
        a, b, c, e = u0 + m + 0.03, u1 - m - 0.03, top - 0.23 * h, top
        f.box(s, a - 0.03, b + 0.03, d - 0.02, d + 0.01, c - 0.03, e + 0.03, DARK)
        f.box(s, a, b, d - 0.028, d - 0.005, c, e, "#7d8583")
        r = (b - a) / 10.4  # roundels packed like honeycomb, a half row shifted
        rows = max(3, round((e - c - 2 * r) / (1.75 * r)) + 1)
        for j in range(rows):
            for i in range(5 if j % 2 == 0 else 4):
                f.disc(s, a + r * (1.2 + 2 * i + (j % 2)), c + r * 1.12 + (e - c - 2.24 * r) * j / (rows - 1), r * 0.88, d - 0.036, d - 0.02, "#1f272e", 10)
        top = c - 0.1
    for k in range(panels):
        gap = (top - z0 - 0.14) / panels
        a, b, c, e = u0 + m, u1 - m, z0 + 0.14 + gap * k + 0.03, z0 + 0.14 + gap * (k + 1) - 0.03
        f.box(s, a, b, d - 0.022, d + 0.01, c, e, DARK)
        i = min(b - a, e - c) * 0.17
        s.solid([f.p(*q) for q in ((a + i, d - 0.024, c + i), (b - i, d - 0.024, c + i), (b - i, d - 0.024, e - i), (a + i, d - 0.024, e - i))],
                [f.p(*q) for q in ((a + 2 * i, d - 0.055, c + 2 * i), (b - 2 * i, d - 0.055, c + 2 * i), (b - 2 * i, d - 0.055, e - 2 * i), (a + 2 * i, d - 0.055, e - 2 * i))], mat)


def _saint(s, f, u, z0, h, d, mat, w=None):
    """A robed standing figure in relief: body, folded arms, head and halo. No named saint."""
    w = w or h * 0.27
    f.disc(s, u, z0 + h * 0.88, h * 0.115, d - 0.02, d, mat, 16)
    f.prism(s, [(u - w * 0.42, z0), (u + w * 0.42, z0), (u + w * 0.5, z0 + h * 0.62), (u + w * 0.33, z0 + h * 0.77), (u - w * 0.33, z0 + h * 0.77), (u - w * 0.5, z0 + h * 0.62)], d - 0.045, d, mat)
    f.disc(s, u, z0 + h * 0.865, h * 0.068, d - 0.075, d - 0.02, mat, 12)
    for k in (-0.25, 0, 0.25):
        f.bar(s, (u + k * w, z0 + 0.01), (u + k * w * 0.7, z0 + h * 0.5), w * 0.07, d - 0.058, d - 0.044, mat)
    f.bar(s, (u - w * 0.42, z0 + h * 0.62), (u + w * 0.1, z0 + h * 0.5), w * 0.17, d - 0.07, d - 0.044, mat)
    f.bar(s, (u + w * 0.42, z0 + h * 0.62), (u - w * 0.1, z0 + h * 0.53), w * 0.17, d - 0.076, d - 0.046, mat)


def _tile(s, f, u, z, a, d, kind, back=SALMON, mark=GREEN):
    """A square glazed tile: "lily" (fleur-de-lis), "leaf" (an eight-pointed leaf), "grid" (a coffered square) or "sun"."""
    h = a / 2
    f.box(s, u - h, u + h, d - 0.03, d + 0.001, z - h, z + h, back)
    e = d - 0.045
    if kind == "lily":
        f.prism(s, [(u - 0.1 * a, z - 0.1 * a), (u + 0.1 * a, z - 0.1 * a), (u + 0.12 * a, z + 0.2 * a), (u, z + 0.42 * a), (u - 0.12 * a, z + 0.2 * a)], e, d - 0.02, mark)
        f.box(s, u - 0.27 * a, u + 0.27 * a, e - 0.008, d - 0.02, z - 0.16 * a, z - 0.08 * a, mark)
        for k in (-1, 1):
            f.ring(s, u + k * 0.23 * a, z + 0.06 * a, 0.16 * a, 0.08 * a, e + 0.004, d - 0.02, mark, 10, math.pi * (0.0 if k > 0 else 1.0), math.pi * (1.35 if k > 0 else -0.35))
            f.bar(s, (u, z - 0.12 * a), (u + k * 0.2 * a, z - 0.38 * a), 0.09 * a, e + 0.006, d - 0.02, mark)
        f.bar(s, (u, z - 0.1 * a), (u, z - 0.42 * a), 0.1 * a, e + 0.002, d - 0.02, mark)
    elif kind == "grid":
        for i in range(5):
            for j in range(5):
                if i in (0, 4) or j in (0, 4):
                    f.box(s, u + (i - 2) * a / 5 - 0.08 * a, u + (i - 2) * a / 5 + 0.08 * a, e, d - 0.02, z + (j - 2) * a / 5 - 0.08 * a, z + (j - 2) * a / 5 + 0.08 * a, mark)
        f.bar(s, (u - 0.24 * a, z - 0.24 * a), (u + 0.24 * a, z + 0.24 * a), 0.08 * a, e, d - 0.02, mark)
        f.bar(s, (u - 0.2 * a, z + 0.2 * a), (u + 0.2 * a, z - 0.2 * a), 0.06 * a, e + 0.006, d - 0.02, mark)
    else:
        for k in range(8):
            t, n = math.pi * k / 4, (0.44 if k % 2 == 0 else 0.36) * a
            f.bar(s, (u + 0.05 * a * math.cos(t), z + 0.05 * a * math.sin(t)), (u + n * math.cos(t), z + n * math.sin(t)), 0.11 * a, e + 0.001 * k, d - 0.02, mark)


# ---------------------------------------------------------------- outside

@_g()
def inca_front(s, x, low, south, bay, north, pylon_top, low_top, west, soffit, gable, cross_top, ledge, panel, door_plane, doors, door_head,
               lancets, glass, tiles, figures, slits, side_door, keys, roof_line, plaque, t=0.4):
    """The Brand front: two pylons, the deep window bay under its gabled hood, the three doors, and the low south block.

    `west` is where the pylons end behind; `roof_line` [ridge y, ridge z, slope] is the nave roof they stand up from.
    """
    e = Face("E", x)
    ry, rz, slope = roof_line
    over = lambda y: rz - slope * abs(y - ry)
    # pylons: hollow, open to the loft inside, closed on top
    for (a, b), out, near in ((south, "S", "N"), (north, "N", "S")):
        slit = next(q for q in slits if a < q[0] < b)
        fig = next(q for q in figures if a < q[0] < b)
        _wall(s, e, BASE, _flat(a, b, pylon_top), t, [(slit[0], slit[1], slit[2], slit[3]), (fig[0], fig[1], fig[2], fig[3])])
        _window(s, e, slit[0], slit[1], slit[2] + 0.28, slit[3], t, bars=0, stained=False, glass=0.16)
        e.box(s, fig[0], fig[1], 0.07, 0.2, fig[2], fig[3], SALMON)  # the carved panel, sunk in the face
        e.box(s, fig[0], fig[1], -0.01, 0.07, fig[2], fig[2] + 0.27, SALMON)
        for k in range(6):
            _saint(s, e, fig[0] + (fig[1] - fig[0]) * (k + 0.5) / 6, fig[2] + 0.28, (fig[3] - fig[2] - 0.27) * (0.93 + 0.04 * (k % 2)), 0.07, SALMON, 0.25)
        for u0, u1 in ((a + 0.004, fig[0] - 0.03), (fig[1] + 0.03, b - 0.004)):  # the shallow strips each side, fading out below
            s.solid([e.p(*q) for q in ((u0, 0.01, 6.4), (u1, 0.01, 6.4), (u1, 0.01, pylon_top - 0.3), (u0, 0.01, pylon_top - 0.3))],
                    [e.p(*q) for q in ((u0, 0.0, 6.4), (u1, 0.0, 6.4), (u1, -0.045, pylon_top - 0.3), (u0, -0.045, pylon_top - 0.3))], "wall")
        ya, yb = (a, a + t) if out == "S" else (b - t, b)
        side = Face(out, a if out == "S" else b)
        cut = [(keys[0], keys[1], keys[2], keys[3])] if out == "S" else []
        _wall(s, side, BASE, _flat(west, x - t, pylon_top), t, cut)
        inner = Face(near, b if out == "S" else a)  # the return over the roof, beside the hood
        _wall(s, inner, BASE, _flat(x - 1.2, x - t, pylon_top), 0.3)
        lo = min(over(a), over(b)) - 0.35
        _wall(s, inner, lo, _flat(west, x - 1.2, pylon_top), 0.3)
        _wall(s, Face("W", west), lo, _flat(a + (t if out == "S" else 0.3), b - (0.3 if out == "S" else t), pylon_top), 0.3)
        s.box(west + 0.3, a + 0.31, pylon_top - 0.45, x - t - 0.01, b - 0.31, pylon_top - 0.25, "wall")
        _coping(s, e, a - 0.0, b, pylon_top)
        _coping(s, side, west, x - 0.021, pylon_top)
        _coping(s, inner, west, x - 0.021, pylon_top)
        _coping(s, Face("W", west), a + 0.021, b - 0.021, pylon_top)
        _plinth(s, e, a if out == "N" else a - 0.0, b)
    k0, k1, kz0, kz1 = keys  # the papal arms on the south pylon's south face
    f = Face("S", south[0])
    f.box(s, k0, k1, 0.06, 0.2, kz0, kz1, ROSE)
    w, h, m = k1 - k0, kz1 - kz0, (k0 + k1) / 2
    f.box(s, m - 0.025, m + 0.025, 0.02, 0.07, kz0 + 0.07 * h, kz0 + 0.9 * h, DEEP)
    for z, r in ((0.79, 0.3), (0.67, 0.41)):
        f.box(s, m - r * w, m + r * w, 0.024, 0.07, kz0 + z * h - 0.022, kz0 + z * h + 0.022, DEEP)
        for q in (-1, 1):
            f.disc(s, m + q * r * w, kz0 + z * h, 0.045, 0.016, 0.07, DEEP, 10)
    f.disc(s, m, kz0 + 0.91 * h, 0.05, 0.016, 0.07, DEEP, 10)
    for q in (-1, 1):
        f.bar(s, (m + q * 0.34 * w, kz0 + 0.5 * h), (m - q * 0.22 * w, kz0 + 0.24 * h), 0.04, 0.008 + 0.004 * q, 0.07, DEEP)
        f.ring(s, m - q * 0.29 * w, kz0 + 0.19 * h, 0.1 * w + 0.02, 0.03, 0.02, 0.07, DEEP, 14)
        f.prism(s, [(m + q * 0.34 * w, kz0 + 0.5 * h), (m + q * 0.43 * w, kz0 + 0.44 * h), (m + q * 0.33 * w, kz0 + 0.39 * h), (m + q * 0.22 * w, kz0 + 0.45 * h)], 0.026, 0.07, DEEP)
    u = (slits[0][0] + slits[0][1]) / 2  # a dark plaque under the south slit; its words are not readable
    e.box(s, u - 0.32, u + 0.32, -0.03, 0.002, plaque[0], plaque[1], "#3a332e")
    e.box(s, u - 0.27, u + 0.27, -0.037, -0.01, plaque[0] + 0.05, plaque[1] - 0.05, "#4a423b")
    # the low south block, with its own door on the south
    l0, l1 = low
    _wall(s, e, BASE, _flat(l0, l1 + 0.01, low_top), t, d=0.006)
    sf = Face("S", l0)
    d0, d1, dz0, dz1 = side_door
    _wall(s, sf, BASE, _flat(west, x - t, low_top), t, [(d0, d1, 0, dz1 + 0.6)], d=0.0)
    _wall(s, Face("W", west), BASE, _flat(l0 + t, l1, low_top), 0.3)
    s.box(west + 0.3, l0 + t, low_top - 0.5, x - t, l1, low_top - 0.3, "wall")
    s.box(west + 0.3, l0 + t, 3.0, x - t, l1, 3.1, "wall")
    for face, u0, u1 in ((e, l0, l1), (sf, west, x - 0.021), (Face("W", west), l0 + 0.021, l1 + 0.002)):
        _coping(s, face, u0, u1, low_top, d1=0.008 if face is e else 0.002)
    _plinth(s, e, l0, l1 - 0.01, d1=0.008)
    _plinth(s, sf, west, d0)
    _plinth(s, sf, d1, x - 0.03)
    _door_block(s, sf, d0, d1, dz0, dz1, 0.6, ihs=True)
    sf.ring(s, (d0 + d1) / 2, 4.15, 0.36, 0.07, -0.02, 0.01, SALMON, 24)  # the round relief over the door
    for k in range(4):
        sf.bar(s, ((d0 + d1) / 2 + 0.28 * math.cos(k * math.pi / 4), 4.15 + 0.28 * math.sin(k * math.pi / 4)),
               ((d0 + d1) / 2 - 0.28 * math.cos(k * math.pi / 4), 4.15 - 0.28 * math.sin(k * math.pi / 4)), 0.05, -0.018 - 0.002 * k, 0.01, SALMON)
    # the window bay: strips and tile walls splayed back to the deep lancets
    y0, y1 = bay
    g0, g1 = lancets[0][0] - 0.03, lancets[-1][1] + 0.03
    a0, a1 = y0 + 0.78, y1 - 0.78
    line = [(y0, 0.34), (a0, 0.45), (g0, 0.72)]
    for flip in (False, True):
        pts = [(y0 + y1 - y, d) for y, d in line] if flip else line
        for n, ((u, d), (v, c)) in enumerate(zip(pts, pts[1:])):
            q = [(u, d), (v, c), (v, 1.74), (u, 1.74)]
            s.solid([e.p(i, j, ledge[1] - 0.05) for i, j in q], [e.p(i, j, soffit + 0.03) for i, j in q], "+#cfae9a" if n == 0 else "+#dcc3b2")
        (u, d), (v, c) = pts[1], pts[2]
        for k, z in enumerate(tiles["z"]):  # bronze-green tiles, turned with the splay
            _splay_tile(s, e, (u, d), (v, c), z, tiles["size"], "lily" if k % 2 == 0 else "leaf")
    zb, zt = glass
    for n, (u, v) in enumerate(lancets):
        e.box(s, u, v, 1.45, 1.47, zb, zt, LEAD)
        for z in tiles["bars"]:
            e.box(s, u, v, 1.41, 1.449, z - 0.02, z + 0.02, "#a59a90")
        for j in range(24):  # the leads' pattern seen from outside
            for i in range(3):
                p, q = (u + 0.02 + (v - u - 0.04) * (i + _rand(i, j, n)) / 3, zb + (zt - zb) * (j + _rand(j, i, n)) / 24), (u + 0.02 + (v - u - 0.04) * (i + _rand(j, n, i)) / 3, zb + (zt - zb) * min(1, (j + 1 + _rand(n, i, j)) / 24))
                if math.dist(p, q) > 0.05:
                    e.bar(s, p, q, 0.012, 1.438 + 0.001 * (i + j % 3), 1.457, "#6d7680")
        _stained(s, e, u, v, zb, zt, 1.475, 40 + n, True)
    apron = ledge[1] - 0.05
    e.box(s, g0, g1, 1.40, 1.7, apron, zb, SALMON)
    e.box(s, g0, g1, 1.40, 1.7, zt, soffit + 0.03, SALMON)
    edges = [g0] + [v for u, w_ in zip(lancets, lancets[1:]) for v in (u[1], w_[0])] + [g1]
    for i in (0, 4):
        e.box(s, *((g0, lancets[0][0]) if i == 0 else (lancets[-1][1], g1)), 0.721, 1.7, zb, zt, SALMON)
    for (u, v) in ((edges[1], edges[2]), (edges[3], edges[4])):  # the mullions stand out as fins, cut to a slope at the foot
        e.box(s, u, v, 1.35, 1.7, zb, zt, SALMON)
        q = [(0.95, soffit + 0.02), (0.95, apron + 1.2), (1.36, apron + 0.15), (1.36, soffit + 0.02)]
        s.solid([e.p(u + 0.05, d, z) for d, z in q], [e.p(v - 0.05, d, z) for d, z in q], SALMON)
    # the hood: a gable set just behind the pylons, its soffit with three lights
    mid = (y0 + y1) / 2
    lift = lambda u: gable[1] - (gable[1] - gable[0]) * abs(u - mid) / (gable[2] / 2)
    e.prism(s, [(y0 - 0.02, soffit), (y1 + 0.02, soffit), (y1 + 0.02, lift(y1)), (mid, gable[1]), (y0 - 0.02, lift(y0))], 0.05, 0.75, "+#cfae9a")
    for a, b in ((mid - gable[2] / 2, y0 - 0.01), (y1 + 0.01, mid + gable[2] / 2)):  # its square shoulders behind the pylon tops
        e.prism(s, [(a, pylon_top - 0.24), (b, pylon_top - 0.24), (b, lift(b)), (a, lift(a))], 0.32, 0.75, "+#cfae9a")
    s.box(x - 1.73, y0 + 0.008, soffit, x - 0.74, y1 - 0.008, soffit + 0.25, "+#cfae9a")
    for u, v in lancets:
        c = (u + v) / 2
        s.box(x - 1.15, c - 0.2, soffit - 0.02, x - 0.85, c + 0.2, soffit + 0.01, "#7d8a80")
        s.box(x - 1.1, c - 0.15, soffit - 0.028, x - 0.9, c + 0.15, soffit - 0.01, GLOW)
    _ringed_cross(s, x - 0.4, mid, gable[1] - 0.35, cross_top)
    _wall(s, Face("W", x - 1.76), 3.6, [(y0, over(y0) - 0.3), (mid, rz - 0.3), (y1, over(y1) - 0.3)], 0.012,
          [(g0, g1, apron, zt)], CREAM)  # the plastered inside of the bay, seen from the loft
    # ledge, lettered panel, soffit
    e.box(s, y0 + 0.008, y1 - 0.008, 0.0, 1.73, ledge[0], ledge[1], "+#e0c7b6")
    e.box(s, y0, y1, 0.03, 0.4, panel[1], ledge[0] - 0.0, "wall")
    for k in range(8):
        u = y0 + (y1 - y0) * (k + 0.5) / 8
        e.box(s, u - 0.25, u + 0.25, -0.006, 0.028, ledge[0] - 0.07, ledge[0], SALMON)
    e.box(s, y0, y1, 0.015, 0.4, panel[0], panel[1], "wall")
    e.box(s, y0, y1, 0.03, door_plane + 0.3, panel[0] - 0.12, panel[0], SALMON)
    for u in (y0 + 0.65, y1 - 0.65):
        _tile(s, e, u, (panel[0] + panel[1]) / 2, 0.38, 0.015, "grid", back="#4f7a6b")
    _letters(s, e, "DOMUS MEA DOMUS  ORATIONIS", mid, (panel[0] + panel[1]) / 2 + 0.07, 0.17, 0.015, 3.6)
    _letters(s, e, "VOCABITUR DICIT DOMINUS.", mid - 0.4, (panel[0] + panel[1]) / 2 - 0.2, 0.17, 0.015, 2.8)
    _letters(s, e, "MATT 21,13", mid + 1.43, (panel[0] + panel[1]) / 2 - 0.2, 0.11, 0.015, 0.72)
    # doors, posts with saints, the roundel frieze
    dp, ztop = door_plane, panel[0] - 0.12
    e.box(s, y0, doors[0][0], 0.35, dp + 0.3, 0, ztop, ROSE)
    e.box(s, doors[-1][1], y1, 0.35, dp + 0.3, 0, ztop, ROSE)
    for k in range(4):
        for u in (y0 + 0.1, y1 - 0.1):
            e.box(s, u - 0.05, u + 0.05, 0.335, 0.36, 0.75 + 0.72 * k, 0.95 + 0.72 * k, SALMON)
    for n, (u, v) in enumerate(doors):
        e.box(s, u, v, dp - 0.14, dp + 0.3, door_head, ztop, "#e2c3ac")
        e.box(s, u, v, dp - 0.19, dp - 0.1385, door_head, door_head + 0.1, SALMON)
        step = (v - u) / 5
        cz = (door_head + 0.1 + ztop) / 2
        for k in range(5):
            c, r = u + step * (k + 0.5), min(step, ztop - door_head - 0.16) * 0.42
            e.disc(s, c, cz, r, dp - 0.165, dp - 0.13, SALMON, 20)
            if k % 2 == 0:
                e.ring(s, c, cz, r * 0.8, r * 0.14, dp - 0.175, dp - 0.16, DEEP, 16)
                e.bar(s, (c - r * 0.7, cz), (c + r * 0.7, cz), r * 0.2, dp - 0.182, dp - 0.16, DEEP)
                e.bar(s, (c, cz - r * 0.7), (c, cz + r * 0.7), r * 0.2, dp - 0.179, dp - 0.16, DEEP)
            else:
                e.prism(s, [(c + r * 0.8, cz), (c, cz + r * 0.8), (c - r * 0.8, cz), (c, cz - r * 0.8)], dp - 0.175, dp - 0.16, DEEP)
                e.prism(s, [(c + r * 0.4, cz), (c, cz + r * 0.4), (c - r * 0.4, cz), (c, cz - r * 0.4)], dp - 0.184, dp - 0.17, SALMON)
            for i in (-1, 1):
                for j in (-1, 1):
                    q, w_ = c + i * step * 0.47, cz + j * (ztop - door_head - 0.16) * 0.47
                    e.prism(s, [(q, w_), (q - i * step * 0.24, w_), (q, w_ - j * step * 0.24)], dp - 0.152, dp - 0.13, DEEP)
        m = (u + v) / 2
        for a, b, q in ((u + 0.03, m - 0.004, m - 0.07), (m + 0.004, v - 0.03, m + 0.07)):
            _leaf(s, e, a, b, 0.32, door_head - 0.02, dp)
            e.box(s, q - 0.015, q + 0.015, dp - 0.1, dp - 0.01, 1.25, 1.6, "#3a4a42")
        e.box(s, u, v, dp + 0.0505, dp + 0.3, 0.0, 0.33, "deck")
    for (_, u), (v, _) in zip(doors, doors[1:]):
        e.box(s, u, v, dp - 0.3, dp + 0.3, 0.9, ztop, "#e6cdbb")
        e.box(s, u - 0.0, v, dp - 0.33, dp + 0.3, 0, 0.9, DEEP)
        _saint(s, e, (u + v) / 2, 2.0, ztop - 2.04, dp - 0.3, "#f0dccb", 0.34)
        for z in (1.0, 1.75):
            for q in (u + 0.05, v - 0.05):
                e.box(s, q - 0.04, q + 0.04, dp - 0.315, dp - 0.29, z, z + 0.18, SALMON)


def _splay_tile(s, e, a, b, z, size, kind):
    """A tile on a wall splayed in plan from a to b, both (u, d): drawn flat, then turned about the middle."""
    n = len(s.verts)
    (u0, d0), (u1, d1) = a, b
    cu, cd = (u0 + u1) / 2, (d0 + d1) / 2
    _tile(s, e, cu, z, size, 0.0, kind)
    t = (d1 - d0) / (u1 - u0)
    c, w = 1 / math.hypot(1, t), t / math.hypot(1, t)
    for i in range(n, len(s.verts)):
        x, y, h = s.verts[i]
        du, dd = y - cu, (e.at - x)
        s.verts[i] = (e.at - (cd + du * w + dd * c), cu + du * c - dd * w, h)


def _ringed_cross(s, x, y, z0, z1):
    """The green ringed cross on its block at the hood's peak."""
    e = Face("E", x)
    h = z1 - z0
    e.prism(s, [(y - 0.26, z0), (y + 0.26, z0), (y + 0.26, z0 + 0.3 * h), (y + 0.14, z0 + 0.4 * h), (y - 0.14, z0 + 0.4 * h), (y - 0.26, z0 + 0.3 * h)], -0.45, 0.1, GREEN)
    z = z0 + 0.79 * h
    e.box(s, y - 0.075, y + 0.075, -0.2, -0.05, z0 + 0.39 * h, z1, GREEN)
    e.box(s, y - 0.29, y + 0.29, -0.194, -0.056, z - 0.075, z + 0.075, GREEN)
    e.ring(s, y, z, 0.23, 0.05, -0.17, -0.08, GREEN, 20)


FONT = {  # strokes on a 4 x 6 grid
    "A": ((0, 0, 2, 6), (2, 6, 4, 0), (.8, 2, 3.2, 2)), "B": ((0, 0, 0, 6), (0, 6, 3, 5), (3, 5, 0, 3.2), (0, 3.2, 3.5, 1.5), (3.5, 1.5, 0, 0)),
    "C": ((4, 5, 2, 6), (2, 6, 0, 3), (0, 3, 2, 0), (2, 0, 4, 1)), "D": ((0, 0, 0, 6), (0, 6, 3, 5), (3, 5, 4, 3), (4, 3, 3, 1), (3, 1, 0, 0)),
    "E": ((0, 0, 0, 6), (0, 6, 3, 6), (0, 3, 2.5, 3), (0, 0, 3, 0)), "I": ((2, 0, 2, 6),), "M": ((0, 0, .6, 6), (.6, 6, 2, 1), (2, 1, 3.4, 6), (3.4, 6, 4, 0)),
    "N": ((0, 0, 0, 6), (0, 6, 4, 0), (4, 0, 4, 6)), "O": ((2, 0, 0, 3), (0, 3, 2, 6), (2, 6, 4, 3), (4, 3, 2, 0)),
    "R": ((0, 0, 0, 6), (0, 6, 3, 5), (3, 5, 0, 3), (0, 3, 3.5, 0)), "S": ((3.5, 5.2, 2, 6), (2, 6, .5, 4.6), (.5, 4.6, 3.4, 1.6), (3.4, 1.6, 2, 0), (2, 0, .3, .9)),
    "T": ((2, 0, 2, 6), (0, 6, 4, 6)), "U": ((0, 6, 0, 1.4), (0, 1.4, 2, 0), (2, 0, 4, 1.4), (4, 1.4, 4, 6)), "V": ((0, 6, 2, 0), (2, 0, 4, 6)),
    ".": ((1.7, 0, 2.3, .5),), ",": ((2, .5, 1.6, -.8),), "1": ((2, 0, 2, 6),), "2": ((.3, 5, 2, 6), (2, 6, 3.6, 4.4), (3.6, 4.4, 0, 0), (0, 0, 4, 0)),
    "3": ((.4, 5.4, 3, 5.4), (3, 5.4, 1.8, 3.2), (1.8, 3.2, 3.5, 1.6), (3.5, 1.6, .4, .3))}


def _letters(s, f, text, u, z, h, d, width):
    """Incised letters filled green: strokes a few millimeters proud, `width` meters across in all, read from outside."""
    step, flip = width / len(text), 1 if f.side in "ES" else -1
    for i, ch in enumerate(text):
        a = u + flip * (-width / 2 + step * i + step * 0.12)
        for n, (x0, y0, x1, y1) in enumerate(FONT.get(ch, ())):
            k = step * 0.74 / 4 * flip
            f.bar(s, (a + x0 * k, z + y0 * h / 6), (a + x1 * k, z + y1 * h / 6), h * 0.1, d - 0.008 - 0.0004 * n, d + 0.004, "#456a5e")


def _door_block(s, f, u0, u1, z0, z1, lintel, ihs=False, deep=0.75, leaves=2):
    """A doorway sunk deep in a wall: salmon reveals, the framed lintel, paired leaves at the back, a lit soffit."""
    t = z1 + lintel
    f.box(s, u0, u1, -0.03, 0.4, z1, t, SALMON)
    f.box(s, u0, u1, -0.045, -0.0285, t - 0.08, t, DEEP)
    f.box(s, u0, u1, -0.045, -0.0285, z1, z1 + 0.08, DEEP)
    f.box(s, u0, u0 + 0.08, 0.01, deep, 0, z1 - 0.002, SALMON)
    f.box(s, u1 - 0.08, u1, 0.01, deep, 0, z1 - 0.002, SALMON)
    f.box(s, u0, u1, 0.401, deep, z1, z1 + 0.12, SALMON)
    f.box(s, u0 + 0.081, u1 - 0.081, 0.02, deep + 0.05, 0, z0, "deck")
    m = (u0 + u1) / 2
    f.box(s, m - 0.15, m + 0.15, 0.25, 0.38, z1 - 0.012, z1 + 0.001, GLOW)
    f.box(s, u0, u1, deep + 0.055, deep + 0.09, 0, z1 + 0.12, DARK)
    if leaves == 1:
        _leaf(s, f, u0 + 0.09, u1 - 0.09, z0, z1 - 0.01, deep)
    else:
        _leaf(s, f, u0 + 0.09, m - 0.004, z0, z1 - 0.01, deep)
        _leaf(s, f, m + 0.004, u1 - 0.09, z0, z1 - 0.01, deep)
    if ihs:  # the carved monogram on the lintel's middle block
        flip = 1 if f.side in "ES" else -1
        c, h = (z1 + t) / 2, lintel * 0.5
        for q in (-0.36, 0.36):
            f.box(s, m + q - 0.006, m + q + 0.006, -0.037, -0.0285, z1 + 0.081, t - 0.081, DEEP)
        for n, (a, b) in enumerate((((-0.2, -0.45), (-0.2, 0.2)), ((-0.24, 0.12), (-0.16, 0.28)), ((-0.06, -0.55), (-0.06, 0.6)), ((-0.14, 0.38), (0.02, 0.38)),
                                    ((-0.08, 0.5), (0.1, 0.62)), ((-0.05, 0.1), (0.07, 0.24)), ((0.07, -0.45), (0.07, 0.12)), ((0.17, 0.25), (0.27, 0.15)),
                                    ((0.18, 0.12), (0.18, -0.12)), ((0.18, -0.12), (0.27, 0.0)), ((0.27, 0.0), (0.27, -0.45)), ((0.27, -0.5), (0.17, -0.4)))):
            f.bar(s, (m + flip * a[0], c + a[1] * h), (m + flip * b[0], c + b[1] * h), 0.035, -0.037 - 0.0003 * n, -0.02, GREEN)


@_g()
def inca_tower(s, base, base_top, shaft, pier, recess, salmon, grille, lintel, steps, pier_top, crown, fin_top, cross, slits, base_slit, door, t=0.4):
    """The square bell tower: a plain base with the north door, corner piers stepping in, recessed faces with terracotta
    grilles, and the stepped crown with four green fins and the cross."""
    x0, x1, y0, y1 = base
    e, n, w = Face("E", x1), Face("N", y1), Face("W", x0)
    _wall(s, e, BASE, _flat(y0, y1, base_top), t, [tuple(base_slit)])
    _window(s, e, base_slit[0], base_slit[1], base_slit[2] + 0.25, base_slit[3], t, bars=0, stained=False, glass=0.16, sill=0.25, both=False)
    d0, d1, dz0, dz1, dl = door
    _wall(s, n, BASE, _flat(x0, x1 - t, base_top), t, [(d0, d1, 0, dz1 + dl)])
    _wall(s, w, BASE, _flat(y0, y1 - t, base_top), t)
    s.box(x0 + t, y0, base_top - 0.4, x1 - t, y1 - t, base_top - 0.2, "wall")
    s.box(x0 + t, y0, 3.1, x1 - t, y1 - t, 3.2, CREAM)
    _door_block(s, n, d0, d1, dz0, dz1, dl)
    for f, a, b in ((e, y0, y1), (n, x0, x1 - 0.021), (w, y0, y1 - 0.021)):
        f.box(s, a, b, -0.03, 0.002, base_top - 0.2, base_top + 0.02, "#d6b49f")
    _plinth(s, e, y0, y1)
    _plinth(s, n, x0, d0)
    _plinth(s, n, d1, x1 - 0.021)
    # the shaft
    a0, a1, b0, b1 = shaft
    levels = [base_top - 0.1] + [z for z, _ in steps] + [pier_top]
    insets = [0.0] + [i for _, i in steps]
    for cx, cy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        for (z0, z1), i in zip(zip(levels, levels[1:]), insets):
            px0 = a0 + i if cx == 0 else a1 - pier
            px1 = a0 + pier if cx == 0 else a1 - i
            py0 = b0 + i if cy == 0 else b1 - pier
            py1 = b0 + pier if cy == 0 else b1 - i
            last = z1 == pier_top
            s.box(px0, py0, z0, px1, py1, z1 - (0.18 if last else 0), "+#d6b49f")
            if last:
                q = 0.05
                s.box(px0 + (q if cx == 0 else 0), py0 + (q if cy == 0 else 0), z1 - 0.18, px1 - (q if cx else 0), py1 - (q if cy else 0), z1, "+#d6b49f")
    faces = (("E", a1, b0, b1), ("W", a0, b0, b1), ("N", b1, a0, a1), ("S", b0, a0, a1))
    for side, at, u0, u1 in faces:
        f = Face(side, at)
        u, v, m = u0 + pier - 0.01, u1 - pier + 0.01, (u0 + u1) / 2
        slit = next((q for q in slits if q[0] == side), None)
        hole = [(slit[1] - 0.13, slit[1] + 0.13, slit[2], slit[3])] if slit else []
        _wall(s, f, base_top - 0.16, _flat(u, v, salmon), 0.25, hole, d=recess)
        if slit:
            n_ = len(s.verts)
            _window(s, f, slit[1] - 0.13, slit[1] + 0.13, slit[2] + 0.22, slit[3], 0.25, bars=0, stained=False, glass=0.16, sill=0.22, both=False)
            for i in range(n_, len(s.verts)):  # sunk with the recessed face
                p = list(s.verts[i])
                p[0 if side in "EW" else 1] -= f.sign * recess
                s.verts[i] = tuple(p)
        g0, g1, gw = grille
        _wall(s, f, salmon, _flat(u, v, g1), 0.25, [(m - gw / 2, m + gw / 2, g0, g1)], "+" + DEEP, d=recess - 0.006)
        f.box(s, u, v, recess - 0.14, recess + 0.25, g1, lintel, "+" + SALMON)
        f.box(s, m - gw / 2, m + gw / 2, recess + 0.2, recess + 0.22, g0, g1, "#241c19")
        cw, ch = gw / 3, (g1 - g0) / 7
        for j in range(7):  # seven rows of three: ringed crosses and four small lights by turns
            for i in range(3):
                c, z = m - gw / 2 + cw * (i + 0.5), g0 + ch * (j + 0.5)
                f.box(s, c - cw / 2, c - cw / 2 + 0.03, recess + 0.08, recess + 0.19, z - ch / 2, z + ch / 2, SALMON)
                f.box(s, c - cw / 2, c + cw / 2, recess + 0.083, recess + 0.187, z - ch / 2, z - ch / 2 + 0.03, SALMON)
                f.box(s, c - 0.022, c + 0.022, recess + 0.09, recess + 0.18, z - ch / 2, z + ch / 2, SALMON)
                f.box(s, c - cw / 2, c + cw / 2, recess + 0.093, recess + 0.177, z - 0.022, z + 0.022, SALMON)
                if (i + j) % 2 == 0:
                    f.ring(s, c, z, min(cw, ch) * 0.44, 0.045, recess + 0.06, recess + 0.16, SALMON, 14)
        f.box(s, m + gw / 2 - 0.02, m + gw / 2, recess + 0.079, recess + 0.186, g0, g1, SALMON)
    # the crown: collar, cream band, salmon rim round four sunk panels, the fins joined across the top
    cx, cy = (a0 + a1) / 2, (b0 + b1) / 2
    z = lintel - 0.02
    s.box(cx - 1.5, cy - 1.5, salmon + 0.03, cx + 1.5, cy + 1.5, salmon + 0.2, "wall")
    for half, top, mat in crown:
        s.box(cx - half, cy - half, z, cx + half, cy + half, top, mat)
        z = top
    half, low = crown[-1][0], fin_top - 0.12
    for f, c in ((Face("E", a1), cy), (Face("W", a0), cy), (Face("N", b1), cx), (Face("S", b0), cx)):
        d = (a1 - cx if f.side in "EW" else b1 - cy)
        f.box(s, c - 0.17, c + 0.17, recess - 0.1, d - half + 0.12, lintel - 0.12, fin_top, GREEN)
        q = [(d - half + 0.11, crown[-1][1] - 0.05), (d - 0.18, crown[-1][1] - 0.05), (d - 0.18, fin_top + 0.18), (d - half + 0.11, low)]
        s.solid([f.p(c - 0.1, i, j) for i, j in q], [f.p(c + 0.1, i, j) for i, j in q], GREEN)
    s.box(cx - 0.19, cy - 0.19, crown[-1][1] - 0.04, cx + 0.19, cy + 0.19, fin_top + 0.24, GREEN)
    s.lathe(cx, cy, [(0.12, 0), (0.05, 0.1), (0.16, 0.18), (0.13, 0.28), (0.05, 0.34), (0.05, 0.5), (0.2, 0.55), (0.17, 0.66), (0.045, 0.72)], "#7f8a80", 14, fin_top + 0.23)
    s.tube(cx, cy, fin_top + 0.9, cross[0], 0.045, "#7f8a80", 10)
    s.rod((cx, cy - cross[2] / 2, cross[1]), (cx, cy + cross[2] / 2, cross[1]), 0.04, "#7f8a80")
    for y in (-1, 1):
        s.rod((cx, cy + y * (cross[2] / 2 - 0.04), cross[1]), (cx, cy + y * (cross[2] / 2 + 0.02), cross[1]), 0.06, "#7f8a80")


@_g()
def inca_nave(s, x0, x1, y0, y1, low, top, pairs, win, t=0.4, solid=()):
    """The tall nave walls: a window pair to each bay outside; textured plaster panels, framed Stations and a lit cove
    ledge inside. `low` is the beam's underside; `solid` lists stretches [x0, x1, side] walled down to the ground."""
    zs, zh, half, gap = win
    for side, y in (("S", y0), ("N", y1)):
        f = Face(side, y)
        holes = [(c + q * (gap / 2 + half) - half, c + q * (gap / 2 + half) + half, zs - 0.28, zh) for c in pairs for q in (-1, 1)]
        _wall(s, f, low, _flat(x0, x1, top), t, holes)
        for n, h in enumerate(holes):
            _window(s, f, h[0], h[1], zs, zh, t, seed=n + (30 if side == "N" else 0), figure=True)
        for a, b, which in solid:
            if side in which:
                f.box(s, a, b, 0.0, t, BASE, low, "wall")
        i = Face({"S": "N", "N": "S"}[side], y + (t if side == "S" else -t))  # the inside face
        for c in pairs:
            for q in (-1, 1):
                a, b = sorted((c + q * 0.98, c + q * 2.05))
                i.box(s, a, b, -0.02, 0.01, 5.95, zh + 0.1, "#f3efe6")
            i.box(s, c - 0.36, c + 0.36, -0.035, 0.01, 5.1, 6.2, ROSE)  # a Station of the Cross in its frame
            i.box(s, c - 0.2, c + 0.2, -0.05, 0.0, 5.25, 6.0, DARK)
            i.box(s, c - 0.15, c + 0.15, -0.056, -0.02, 5.32, 5.93, GOLD)
            _saint(s, i, c, 5.36, 0.5, -0.056, "#6b5138", 0.14)
        i.box(s, x0 + 0.41, x1 - 0.01, -0.34, 0.0, low - 0.02, low + 0.14, ROSE)  # the cove ledge and its light
        i.box(s, x0 + 0.41, x1 - 0.01, -0.34, -0.30, low + 0.14, low + 0.36, ROSE)
        i.box(s, x0 + 0.42, x1 - 0.02, -0.26, -0.06, low + 0.141, low + 0.17, GLOW)


@_g("wood")
def inca_frames(s, at, y0, y1, low, spring, ridge, width=0.5, deep=0.4, floor=0.35, skip=()):
    """The rigid frames: piers and wall legs that lean in as they rise, joined by straight rafters at the ridge, with the
    green stencils: stems with leaves or notched lines on the piers, diamonds on the legs."""
    mid = (y0 + y1) / 2
    for n, x in enumerate(at):
        a, b = x - width / 2, x + width / 2
        for side in (-1, 1):
            wall = y0 if side < 0 else y1
            inn = lambda z: wall - side * (0.24 + 0.42 * z / spring)
            q = [(wall + side * 0.36, floor - 0.07), (inn(0.3), floor - 0.07), (inn(low - 0.03), low - 0.03), (wall + side * 0.36, low - 0.03)]
            if x not in skip:
                s.solid([(a, y, z) for y, z in q], [(b, y, z) for y, z in q], "wood")
                s.box(a - 0.02, min(wall + side * 0.38, inn(0.3) - side * 0.02), floor - 0.03, b + 0.02, max(wall + side * 0.38, inn(0.3) - side * 0.02), floor + 0.15, "#4f6e5c")
            q = [(wall - side * 0.05, low - 0.03), (inn(low - 0.03), low - 0.03), (inn(spring), spring), (wall - side * 0.05, spring)]
            s.solid([(a, y, z) for y, z in q], [(b, y, z) for y, z in q], "wood")
            top = lambda y: ridge + deep - (ridge - spring) * abs(y - mid) / abs(wall - mid)
            q = [(wall - side * 0.05, spring), (inn(spring), spring), (mid, ridge), (mid, ridge + deep), (wall - side * 0.05, top(wall))]
            s.solid([(a, y, z) for y, z in q], [(b, y, z) for y, z in q], "wood")
            for face, fx in (("E", b), ("W", a)):
                f = Face(face, fx)
                c = wall - side * 0.12 + 0.0
                if x in skip:
                    continue
                if n % 2:
                    f.box(s, c - 0.012, c + 0.012, -0.007, 0.004, floor + 0.3, 3.35, "#3c6b5e")
                    for k in range(7):
                        z = 0.75 + 0.42 * k
                        for m in (-1, 1):
                            f.bar(s, (c, z), (c + m * 0.13, z + 0.17), 0.028, -0.006, 0.004, "#3c6b5e")
                    for m, h in ((-0.17, 0.26), (-0.09, 0.32), (0, 0.4), (0.09, 0.32), (0.17, 0.26)):
                        f.bar(s, (c + m * 0.35, 3.46), (c + m, 3.46 + h), 0.02, -0.0065, 0.004, "#3c6b5e")
                    f.prism(s, [(c - 0.05, 3.3), (c + 0.05, 3.3), (c + 0.08, 3.45), (c - 0.08, 3.45)], -0.009, 0.004, "#3c6b5e")
                else:
                    f.box(s, c - 0.01, c + 0.01, -0.007, 0.004, floor + 0.3, 3.3, "#3c6b5e")
                    for k in range(7):
                        f.prism(s, [(c + 0.009, 0.72 + 0.37 * k), (c + 0.05, 0.76 + 0.37 * k), (c + 0.05, 0.94 + 0.37 * k), (c + 0.009, 0.98 + 0.37 * k)], -0.006, 0.004, "#3c6b5e")
                    f.box(s, c - 0.13, c + 0.13, -0.006, 0.004, 3.45, 3.47, "#3c6b5e")
                    for m in (-1, 1):
                        f.bar(s, (c - 0.12 * m, 3.5), (c + 0.12 * m, 3.8), 0.03, -0.006 - 0.001 * m, 0.004, "#3c6b5e")
            # green diamonds up the leg's inner face, which leans: placed on it by height
            for k, z in enumerate((5.6, 6.9, 8.2)):
                y = inn(z)
                r = 0.13
                pts = [(x, z - r * 1.15), (x + r, z), (x, z + r * 1.15), (x - r, z)]
                s.solid([(i, inn(j) + side * 0.01, j) for i, j in pts], [(i, inn(j) - side * 0.012, j) for i, j in pts], GREEN)
            for z, h in ((9.05, 0.06), (9.2, 0.06), (9.35, 0.24)):
                pts = [(x - 0.09, z), (x + 0.09, z), (x + 0.09, z + h), (x - 0.09, z + h)]
                s.solid([(i, inn(j) + side * 0.01, j) for i, j in pts], [(i, inn(j) - side * 0.012, j) for i, j in pts], GREEN)


@_g()
def inca_ceiling(s, x0, x1, y0, y1, frames, ridge, spring, slope_ribs=6, cross_ribs=2, rib=0.13, wood="#b08458", panel=0.05):
    """A straight gabled ceiling: pale panels in a grid of wood ribs between the frames, `spring` high at the walls."""
    mid = (y0 + y1) / 2
    z = lambda y: ridge - (ridge - spring) * abs(y - mid) / (y1 - mid)
    for side in (-1, 1):
        w = y0 if side < 0 else y1
        m = mid - side * 0.02
        q = [(w, z(w)), (m, ridge), (m, ridge + panel), (w, z(w) + panel)]
        s.solid([(x0, y, h) for y, h in q], [(x1, y, h) for y, h in q], "wall")
        for k in range(slope_ribs + 1):
            y = w + (mid - w) * k / slope_ribs - (side * 0.07 if k == 0 else 0)
            if k == slope_ribs:
                if side < 0:
                    s.box(x0 + 0.008, mid - 0.07, ridge - 0.2, x1 - 0.008, mid + 0.07, ridge + 0.01, wood)
                continue
            a, b = y - rib / 2, y + rib / 2
            q = [(a, z(a) - 0.17), (b, z(b) - 0.17), (b, z(b) + 0.01), (a, z(a) + 0.01)]
            s.solid([(x0 + 0.008, y_, h) for y_, h in q], [(x1 - 0.008, y_, h) for y_, h in q], wood)
        stops = [x0] + list(frames) + [x1]
        for a, b in zip(stops, stops[1:]):
            for k in range(1, cross_ribs + 1):
                x = a + (b - a) * k / (cross_ribs + 1)
                e = mid + side * 0.03
                q = [(w - side * 0.01, z(w) - 0.155), (e, z(e) - 0.155), (e, z(e) + 0.008), (w - side * 0.01, z(w) + 0.008)]
                s.solid([(x - rib / 2, y, h) for y, h in q], [(x + rib / 2, y, h) for y, h in q], wood)


@_g()
def inca_sanctuary(s, x0, x1, y0, y1, roof_line, low, middle, slits, oculus, pair, arch, nave_roof, t=0.4):
    """The lower block over the altar: side walls with a window pair, and the west gable, whose middle stands forward with
    a round window, a tall slit in the notch at each side. At `x1` the wall into the nave, cut by a peaked opening."""
    ry, rz, k = roof_line
    over = lambda y: rz - k * abs(y - ry)
    zs, zh, half, gap, c = pair
    for side, y in (("S", y0), ("N", y1)):
        f = Face(side, y)
        holes = [(c + q * (gap / 2 + half) - half, c + q * (gap / 2 + half) + half, zs - 0.28, zh) for q in (-1, 1)]
        _wall(s, f, low, _flat(x0 + t, x1 + 0.01, over(y0) - 0.138), t, holes)
        f.box(s, x0 + t, x1, 0, t, BASE, low, "wall")
        for n, h in enumerate(holes):
            _window(s, f, h[0], h[1], zs, zh, t, seed=70 + n, figure=True)
    w = Face("W", x0)
    m0, m1, out = middle
    cut = [(a, b, slits[2], slits[3]) for a, b in (slits[0], slits[1])]
    _wall(s, w, BASE, [(y0, over(y0) - 0.138), (ry, rz - 0.138), (y1, over(y1) - 0.138)], t, cut)
    for a, b, z0, z1 in cut:
        _window(s, w, a, b, z0 + 0.2, z1, t, bars=3, sill=0.2, glass=0.14, stained=False, both=False)
        w.box(s, a - 0.07, b + 0.07, 0.24, t + 0.01, z0 - 0.05, z1 + 0.05, "wall")  # they light the recess from behind the screen: no window shows inside
    oz, r = oculus
    w.prism(s, [(m0, low), (m1, low), (m1, over(m1) - 0.138), (ry, rz - 0.138), (m0, over(m0) - 0.138)], -out, 0.01, "wall")
    w.disc(s, ry, oz, r, -out - 0.015, 0.0, "#d9a184", 28)
    w.ring(s, ry, oz, r + 0.17, 0.17, -out - 0.035, 0.0, "#ecdccd", 28)
    for a, b in ((y0, y0 + 0.55), (y1 - 0.55, y1)):  # the plain corner strips
        w.prism(s, [(a, low), (b, low), (b, over(b) - 0.3), (a, over(a) - 0.3)], -0.03, 0.01, "wall")
    # the wall between nave and sanctuary, from its opening up into the nave's gable
    a0, a1, shoulder, peak, dz = arch
    ny, nz, nk = nave_roof
    top = lambda y: nz - nk * abs(y - ny) - 0.138
    e = Face("E", x1 + 0.4)
    lift = lambda y: shoulder + (peak - shoulder) * (1 - abs(y - ry) / ((a1 - a0) / 2))
    e.prism(s, [(y0 + 0.0, BASE), (a0, BASE), (a0, top(a0)), (y0, top(y0))], 0, 0.4, "wall")
    e.prism(s, [(a1, BASE), (y1, BASE), (y1, top(y1)), (a1, top(a1))], 0, 0.4, "wall")
    for p, q in ((a0, ry), (ry, a1)):
        e.prism(s, [(p, lift(p)), (q, lift(q)), (q, top(q)), (p, top(p))], 0, 0.4, "wall")
    face = "#d9b79a"
    e.box(s, y0 + t, a0 - 0.0, -P, 0.002, -1.1, shoulder, face)
    e.box(s, a1, y1 - t, -P, 0.002, -1.1, shoulder, face)
    hi = lambda y: top(y) - 0.3
    for p, q in ((y0 + t, a0), (a0, ry), (ry, a1), (a1, y1 - t)):
        under = lambda y: shoulder if y <= a0 or y >= a1 else lift(y)
        e.prism(s, [(p, under(p)), (q, under(q)), (q, hi(q)), (p, hi(p))], -P, 0.002, face)
    for q in (-dz, dz):
        _tile(s, e, ry + q, peak + 0.33, 0.52, -P, "lily", back="#c9a184", mark="#8f5f45")


@_g()
def inca_transept(s, side, x0, x1, wall, face, bar, inner, flank_top, shoulder, peak, windows, ceiling, tee, t=0.35):
    """A wing beside the altar: a tall flat-roofed room open to the nave between the piers, its middle standing forward
    under a shallow gable with three saints' windows.

    `wall` is the flanks' outer plane, `face` the middle's, `bar` [x0, x1] the middle's width, `inner` the nave wall.
    """
    f, sg = Face(side, wall), 1 if side == "N" else -1
    g = Face(side, face)
    a, b = bar
    zs, zh, half, gap = windows
    c = (a + b) / 2
    holes = [(c + q * gap - half, c + q * gap + half, zs - 0.25, zh) for q in (-1, 0, 1)]
    _wall(s, f, BASE, _flat(x0, a, flank_top), t)
    _wall(s, f, BASE, _flat(b, x1, flank_top), t)
    _wall(s, g, BASE, [(a, shoulder), (c, peak), (b, shoulder)], t + abs(face - wall), holes)
    deep = t + abs(face - wall)
    for n, h in enumerate(holes):
        _window(s, g, h[0], h[1], zs, zh, deep, seed=96 + n + (5 if side == "N" else 0), bars=5, sill=0.25, glass=0.26, figure=True)
        i = Face({"S": "N", "N": "S"}[side], wall - sg * t)
        for u in (h[0] - 0.09, h[1] + 0.09):
            i.box(s, u - 0.09, u + 0.09, -0.02, 0.002, zs - 0.35, zh + 0.12, ROSE)
        i.box(s, h[0], h[1], -0.02, 0.002, zh, zh + 0.12, ROSE)
        i.box(s, h[0], h[1], -0.02, 0.002, zs - 0.35, zs - 0.25, ROSE)
    lo, hi = sorted((wall - sg * t, inner))
    for x, look in ((x0, "W"), (x1, "E")):
        w = Face(look, x)
        cut = [tuple(tee)] if look == "E" else []
        _wall(s, w, BASE, _flat(lo, hi, flank_top), t, cut)
        _coping(s, w, *((lo - t + 0.021, hi) if sg < 0 else (lo, hi + t - 0.021)), flank_top)
    s.box(x0 + t, lo, flank_top - 0.6, x1 - t, hi, flank_top - 0.35, "#e9e6df")
    s.box(x0 + t + 0.002, lo + 0.002, ceiling, x1 - t - 0.002, hi - 0.002, ceiling + 0.08, CREAM)
    for u, v in ((x0, a), (b, x1)):
        _coping(s, f, u, v, flank_top)
        _plinth(s, f, u, v)
    g.prism(s, [(a, shoulder), (c, peak), (b, shoulder), (b, shoulder + 0.05), (c, peak + 0.05), (a, shoulder + 0.05)], -0.03, deep + 0.02, "wall")
    _plinth(s, g, a, b)


@_g()
def inca_porch(s, side, x0, x1, wall, inner, top, door, t=0.35):
    """The small low entry block in the corner of a transept and an aisle, with a deep door looking to Brand."""
    f, e, sg = Face(side, wall), Face("E", x1), 1 if side == "N" else -1
    _wall(s, f, BASE, _flat(x0, x1, top), t)
    lo, hi = sorted((wall - sg * t, inner))
    u0, u1, z0, z1, l = door
    _wall(s, e, BASE, _flat(lo, hi, top), t, [(u0, u1, 0, z1 + l)])
    s.box(x0 + 0.03, lo, top - 0.35, x1 - t, hi, top - 0.15, "#e9e6df")
    _door_block(s, e, u0, u1, z0, z1, l, deep=0.6, leaves=1 if u1 - u0 < 1.5 else 2)
    full = (lo - t, hi) if sg < 0 else (lo, hi + t)
    _coping(s, f, x0, x1, top)
    _coping(s, e, full[0] + (0.021 if sg < 0 else 0), full[1] - (0 if sg < 0 else 0.021), top)
    _plinth(s, f, x0, x1)
    _plinth(s, e, full[0] + (0.021 if sg < 0 else 0), u0)
    _plinth(s, e, u1, full[1] - (0 if sg < 0 else 0.021))


@_g()
def inca_aisle(s, side, x0, x1, wall, inner, top, ceiling, slits, niches=(), t=0.35):
    """A low aisle: its outer wall with small slits, a flat ceiling level with the nave's beams."""
    f, sg = Face(side, wall), 1 if side == "N" else -1
    cut = [(c - 0.13, c + 0.13, 1.75, 2.3) for c in slits] + [tuple(n) for n in niches]
    _wall(s, f, BASE, _flat(x0, x1, top), t, cut)
    for c in slits:
        _window(s, f, c - 0.13, c + 0.13, 1.9, 2.3, t, bars=0, sill=0.15, glass=0.14, stained=False)
    lo, hi = sorted((wall - sg * t, inner))
    s.box(x0 + 0.01, lo, ceiling, x1 - 0.01, hi - 0.0, ceiling + 0.08, "#e6dccb")
    u = x0
    for a, b, *_ in list(niches) + [(x1, x1)]:
        if a > u:
            _plinth(s, f, u, a)
        u = b
    f.box(s, x0 + 0.01, x1 - 0.01, -0.2, 0.002, top - 0.16, top - 0.05, "#dcc0ae")


@_g()
def inca_north_block(s, x0, x1, wall, inner, top, windows, panel, gate, east, t=0.35):
    """The flat-roofed block west of the tower, with a carved sunburst panel, and inside it a small chapel behind an
    iron gate."""
    f, w = Face("N", wall), Face("W", x0)
    _wall(s, f, BASE, _flat(x0, x1, top), t, [(c - 0.17, c + 0.17, 1.35, 2.7) for c in windows])
    for n, c in enumerate(windows):
        _window(s, f, c - 0.17, c + 0.17, 1.75, 2.7, t, seed=120 + n, bars=0, sill=0.4, glass=0.16)
    _wall(s, w, BASE, _flat(inner, wall - t, top), t)
    s.box(x0 + t, inner + 0.01, top - 0.45, x1 - 0.05, wall - t + 0.03, top - 0.25, "#e9e6df")
    s.box(x0 + t, inner + 0.01, 3.6, x1 - 0.05, wall - t + 0.03, 3.68, CREAM)
    e = Face("E", x1)  # the bit of its east side that clears the tower
    _wall(s, e, BASE, _flat(east, wall - t, top), t)
    _coping(s, e, east, wall - 0.021, top)
    _plinth(s, e, east, wall - 0.021)
    _coping(s, f, x0, x1, top)
    _coping(s, w, inner, wall - 0.021, top)
    _plinth(s, f, x0, x1)
    _plinth(s, w, inner, wall - 0.021)
    c, z, a, h = panel  # the relief: rays from the middle, up and down
    f.box(s, c - a / 2, c + a / 2, -0.02, 0.01, z - h / 2, z + h / 2, ROSE)
    for k, q in enumerate((-0.42, -0.2, 0.0, 0.2, 0.42)):
        for up in (-1, 1):
            f.bar(s, (c + q * a * 0.25, z + up * 0.05), (c + q * a, z + up * h * 0.46), 0.05, -0.04 - 0.001 * k, -0.01, DEEP)
    f.box(s, c - a * 0.45, c + a * 0.45, -0.047, -0.01, z - 0.04, z + 0.04, DEEP)
    g0, g1, gz = gate  # wrought iron between the aisle and the chapel
    y = inner + 0.12
    for k in range(9):
        x = g0 + (g1 - g0) * k / 8
        s.rod((x, y, 0.35), (x, y, gz), 0.012, IRON, 6)
    for z_ in (0.45, 1.3, gz - 0.12):
        s.box(g0, y - 0.015, z_, g1, y + 0.015, z_ + 0.03, IRON)
    i = Face("S", y)
    for k in range(4):
        i.ring(s, g0 + (g1 - g0) * (2 * k + 1) / 8, 1.75, (g1 - g0) / 9, 0.015, -0.008, 0.008, IRON, 14)


@_g()
def inca_rooms(s, x0, x1, y0, y1, top, west, south, north_step, house, block, t=0.35):
    """The one-storey sacristies round the back of the sanctuary: a west wall on the yard, a parapet all round, the lower
    strip along the north and the small housing on the roof. `west` and `south` list openings [kind, u0, u1, z0, z1]."""
    bx, by0, by1 = block  # the sanctuary block they wrap
    w, f = Face("W", x0), Face("S", y0)
    _wall(s, w, YARD, _flat(y0, y1, top), t, [(o[1], o[2], o[3], o[4]) for o in west])
    _wall(s, f, YARD, _flat(x0 + t, x1, top), t, [(o[1], o[2], o[3], o[4]) for o in south])
    _wall(s, Face("N", y1), YARD, _flat(x0 + t, x1, top), t)
    for face, items in ((w, west), (f, south)):
        for kind, u0, u1, z0, z1 in items:
            if kind == "door":
                face.box(s, u0, u1, 0.1, 0.16, z0, z1, "#b9805f")
                face.box(s, u0 + 0.08, u1 - 0.08, 0.085, 0.12, z0 + 0.0, z1 - 0.1, "#c08a6a")
                continue
            face.box(s, u0, u1, 0.18, 0.2, z0, z1, LEAD)
            for a, b, c, e in ((u0, u0 + 0.05, z0, z1), (u1 - 0.05, u1, z0, z1), (u0 + 0.05, u1 - 0.05, z1 - 0.05, z1), (u0 + 0.05, u1 - 0.05, z0, z0 + 0.06)):
                face.box(s, a, b, 0.06, 0.179, c, e, "#a4634d")
            n = max(2, round((u1 - u0) / 0.38))
            for k in range(1, n):
                u = u0 + (u1 - u0) * k / n
                face.box(s, u - 0.025, u + 0.025, 0.09, 0.179, z0 + 0.06, z1 - 0.05, "#a4634d")
            for k in range(1, 3):
                z = z0 + (z1 - z0) * k / 3
                face.box(s, u0 + 0.05, u1 - 0.05, 0.11, 0.179, z - 0.012, z + 0.012, "#a4634d")
    for a, b, c, e in ((x0 + t, y0 + t, bx, y1 - t), (bx, y0 + t, x1, by0), (bx, by1, x1, y1 - t)):
        s.box(a, b, top - 0.35, c, e, top - 0.15, "#e2dfd6")
    for face, u, v in ((w, y0, y1), (f, x0 + 0.021, x1), (Face("N", y1), x0 + 0.021, x1)):
        _coping(s, face, u, v, top, 0.22)
    # the lower strip along the north
    nx0, nx1, ny, nz = north_step
    s.box(nx0, y1 + 0.031, YARD, nx1, ny, nz, "wall")
    s.box(nx0 - 0.08, y1 + 0.031, nz, nx1 + 0.08, ny + 0.08, nz + 0.12, "#e2dfd6")
    n = Face("N", ny)
    for k in range(3):
        u = nx0 + (nx1 - nx0) * (k + 0.5) / 3
        n.box(s, u - 0.4, u + 0.4, -0.02, 0.01, 1.3, 2.3, "#a4634d")
        n.box(s, u - 0.34, u + 0.34, -0.026, 0.0, 1.36, 2.24, LEAD)
        n.box(s, u - 0.02, u + 0.02, -0.036, -0.015, 1.37, 2.23, "#a4634d")
    hx0, hx1, hy0, hy1, hz = house
    s.box(hx0, hy0, top - 0.16, hx1, hy1, hz, "wall")
    s.box(hx0 - 0.1, hy0 - 0.1, hz, hx1 + 0.1, hy1 + 0.1, hz + 0.1, "#cfcabf")
    s.box(hx0 - 0.02, (hy0 + hy1) / 2 - 0.4, top - 0.14, hx0 + 0.01, (hy0 + hy1) / 2 + 0.4, hz - 0.2, "#8d8478")


@_g("roof")
def inca_roof(s, x0, x1, ridge_y, ridge_z, slope, south, north, thick=0.14, cuts=(), cap=0.11, west_eave=None, rake=True, fascia="#ece0d2"):
    """A clay-tile gable with its ridge along x. `south` and `north` are the eave lines; `cuts` [x0, x1, side, y] stops a
    slope short beside a pylon or the tower; `west_eave` [y0, y1, out] carries the middle of the west rake forward."""
    z = lambda y: ridge_z - slope * abs(y - ridge_y)
    for side, eave in (("S", south), ("N", north)):
        parts = [(x0, x1, eave)]
        for a, b, which, y in cuts:
            if which == side:
                parts = [(p, min(q, a), e) for p, q, e in parts if p < a] + [(max(p, a), min(q, b), y)  for p, q, e in parts if q > a] + [(b, q, e) for p, q, e in parts if q > b]
        for a, b, e in parts:
            q = [(e, z(e) - thick), (ridge_y, ridge_z - thick), (ridge_y, ridge_z), (e, z(e))]
            s.solid([(a, y, h) for y, h in q], [(b, y, h) for y, h in q], "roof")
            if e == eave:  # the pale gutter board under the tiles, with its paler soffit
                o = -1 if side == "S" else 1
                s.box(a + 0.02, min(e - o * 0.02, e - o * 0.12), z(e) - thick - 0.2, b - 0.02, max(e - o * 0.02, e - o * 0.12), z(e) - thick - 0.012, fascia)
                s.box(a + 0.03, min(e - o * 0.12, e - o * 0.42), z(e) - thick - 0.12, b - 0.03, max(e - o * 0.12, e - o * 0.42), z(e) - thick - 0.06, fascia)
    s.rod((x0, ridge_y, ridge_z - 0.03), (x1, ridge_y, ridge_z - 0.03), cap, "roof", flat=True)
    for o, ya, yb in (((0, south, north),) if rake else ()) + (((west_eave[2], west_eave[0], west_eave[1]),) if west_eave else ()):
        for a, b in ((ya, ridge_y + 0.012), (ridge_y - 0.012, yb)):  # rake boards up the west gable
            q = [(a, z(a) - thick - 0.2), (b, z(b) - thick - 0.2), (b, z(b) - 0.02), (a, z(a) - 0.02)]
            s.solid([(x0 - o - 0.06, y, h) for y, h in q], [(x0 - o - 0.002, y, h) for y, h in q], fascia)
            if o:
                a, b = (a, ridge_y) if a == ya else (ridge_y, b)
                q = [(a, z(a) - thick), (b, z(b) - thick), (b, z(b)), (a, z(a))]
                s.solid([(x0 - o, y, h) for y, h in q], [(x0 + 0.03, y, h) for y, h in q], "roof")


@_g("roof")
def inca_lean_to(s, x0, x1, low, high, fascia="#ece0d2", thick=0.12):
    """The tile lean-to over an aisle: `low` [y, z] is the eave, `high` [y, z] the line where it meets the nave wall."""
    (a, za), (b, zb) = low, high
    q = [(a, za - thick), (b, zb - thick), (b, zb), (a, za)]
    s.solid([(x0, y, z) for y, z in q], [(x1, y, z) for y, z in q], "roof")
    o = -1 if a < b else 1
    s.box(x0 + 0.02, min(a - o * 0.02, a - o * 0.1), za - thick - 0.16, x1 - 0.02, max(a - o * 0.02, a - o * 0.1), za - thick - 0.012, fascia)


@_g("paving")
def inca_front_steps(s, platforms, rails, planters=()):
    """The paved platforms and their white-edged steps outside the doors, with green pipe rails.

    A platform is [x0, y0, x1, y1, top, sides]: two steps go down on each side named in `sides`.
    """
    for x0, y0, x1, y1, top, sides in platforms:
        s.box(x0, y0, 0, x1, y1, top, "paving")
        out = 0.36
        a0, b0 = x0 - (out if "W" in sides else 0), y0 - (out if "S" in sides else 0)
        a1, b1 = x1 + (out if "E" in sides else 0), y1 + (out if "N" in sides else 0)
        s.box(a0, b0, 0.0, a1, b1, top / 2, "paving")
        for z, r in ((top, (x0, y0, x1, y1)), (top / 2, (a0, b0, a1, b1))):
            for side in sides:  # the painted nosing
                p, q, m, n = r
                box = {"E": (m - 0.13, q - 0.02, m + 0.02, n + 0.02), "S": (p - 0.02, q - 0.02, m + 0.02, q + 0.13), "N": (p - 0.02, n - 0.13, m + 0.02, n + 0.02), "W": (p - 0.02, q - 0.02, p + 0.13, n + 0.02)}[side]
                lift = 0.006 * (1 + "ESNW".index(side) * 0.9)
                s.box(box[0], box[1], z - 0.05, box[2], box[3], z + lift, "#e9e9e6")
    for n, (x0, y0, x1, y1, h) in enumerate(planters):  # salmon planters against the wall, drawn empty
        for q in ((x0, y0, x1, y0 + 0.15), (x0, y1 - 0.15, x1, y1), (x1 - 0.15, y0 + 0.15, x1, y1 - 0.15)):
            s.box(q[0], q[1], 0, q[2], q[3], h, SALMON)
        s.box(x0, y0 + 0.151, 0, x1 - 0.151, y1 - 0.151, h - 0.08, "#4a3a2c")
    for x, y, top, look in rails:
        dx, dy = {"E": (1, 0), "N": (0, 1), "S": (0, -1)}[look]
        pts = [(x - 0.5 * dx, y - 0.5 * dy, top + 0.88), (x, y, top + 0.88), (x + 0.75 * dx, y + 0.75 * dy, top + 0.55)]
        for p, q in zip(pts, pts[1:]):
            s.rod(p, q, 0.025, GREEN)
        for k in range(6):
            t = k / 5
            u = -0.5 + 1.25 * t
            z = top + 0.88 if u <= 0 else top + 0.88 - 0.44 * u
            s.rod((x + u * dx, y + u * dy, 0.0 if u > 0.1 else top - 0.02), (x + u * dx, y + u * dy, z), 0.013, GREEN, 6)


# ---------------------------------------------------------------- inside

@_g()
def inca_floor(s, z, outline, levels, flights, stripes, medallions, inlay):
    """The floors: cream terrazzo with green and red border strips and star medallions; other levels; and the steps.

    `outline` lists rectangles [x0, y0, x1, y1] at z; `levels` ones with their own z; a flight is
    [x, way, y0, y1, top, foot, risers, tread, tone]: steps going down from the edge at x toward `way` (1 east, -1 west).
    """
    for x0, y0, x1, y1 in outline:
        s.box(x0, y0, z - 0.12, x1, y1, z, "wall")
    for x0, y0, x1, y1, h in levels:
        s.box(x0, y0, z - 0.13, x1, y1, h, "wall")
    for n, (x, way, y0, y1, top, foot, risers, tread, tone) in enumerate(flights):
        rise = (top - foot) / risers
        for k in range(1, risers):
            a, b = sorted((x + way * tread * (k - 1), x + way * tread * k))
            s.box(a, y0, z - 0.14, b, y1, top - rise * k, tone)
        for k in range(risers):  # a darker edge to each step
            e = x + way * tread * k
            a, b = sorted((e - way * 0.05, e + way * 0.012))
            s.box(a, y0 + 0.012, top - rise * k - 0.04, b, y1 - 0.012, top - rise * k + 0.007, "#46705c" if tone != "wall" else "#8f8468")
    for x0, y0, x1, y1, tone in stripes:
        s.box(x0, y0, z - 0.04, x1, y1, z + 0.006, tone)
    for x, y, r in medallions:
        for k, (q, tone) in enumerate(((1.0, "#c9a04a"), (0.55, "#7c3526"))):
            pts = [(x + r * q * (1 if i % 2 == 0 else 0.45) * math.cos(math.pi * i / 8), y + r * q * (1 if i % 2 == 0 else 0.45) * math.sin(math.pi * i / 8)) for i in range(16)]
            s.solid([(a, b, z - 0.02 - 0.008 * k) for a, b in pts], [(a, b, z + 0.007 + 0.006 * k) for a, b in pts], tone)
    for x0, y0, x1, y1, h, tone in inlay:  # colored bands let into the sanctuary's floor and landing
        s.box(x0, y0, h - 0.02, x1, y1, h + 0.006, tone)


@_g("wood")
def inca_pews(s, rows, z=0.35, depth=0.5):
    """Oak bench pews: shaped ends with a carved number roundel, seat, back with book racks, and a kneeler.

    A row is [x, y0, y1, facing]: x is the back's plane; W pews look to the altar, N and S ones into the nave (there x and y swap).
    """
    for x, a, b, look in rows:
        n = len(s.verts)
        for y in (a, b - 0.06):
            q = [(0.03, 0), (-0.56, 0), (-0.56, 0.6), (-0.42, 0.64), (-0.12, 0.72), (-0.02, 1.0), (0.08, 1.02), (0.08, 0.3)]
            s.solid([(u, y, z + h) for u, h in q], [(u, y + 0.06, z + h) for u, h in q], "wood")
        for y, d in ((a - 0.012, 0.02), (b - 0.008, 0.02)):
            Face("S", y).disc(s, -0.12, z + 0.55, 0.07, -0.0, -d, "#6e4524", 12)
        for u0, u1, h0, h1 in ((-0.02, 0.03, 0.34, 0.96), (-0.5, -0.02, 0.4, 0.45)):
            s.box(u0, a + 0.061, z + h0, u1, b - 0.061, z + h1, "wood")
        s.box(-0.035, a + 0.061, z + 0.9605, 0.055, b - 0.061, z + 0.99, "#a26c3e")
        count = max(1, round((b - a) / 1.5))
        for k in range(count):
            y = a + (b - a) * (k + 0.5) / count
            s.box(0.031, y - 0.3, z + 0.62, 0.11, y + 0.3, z + 0.65, "#6e4524")
            s.box(0.095, y - 0.3, z + 0.65, 0.11, y + 0.3, z + 0.78, "#6e4524")
        s.box(0.2, a + 0.1, z + 0.13, 0.38, b - 0.1, z + 0.18, "#6d3a34")
        s.box(0.24, a + 0.12, z, 0.34, b - 0.12, z + 0.13, "#4a2c18")
        for i in range(n, len(s.verts)):
            u, y, h = s.verts[i]
            s.verts[i] = {"W": (x + u, y, h), "E": (x - u, y, h), "N": (y, x - u, h), "S": (y, x + u, h)}[look]


@_g("metal")
def inca_chairs(s, rows, z=0.35, step=0.56, seat="#8e2f2b"):
    """Rows of stacking chairs with red pads on dark legs. A row is [y, x0, x1, way]: way 1 faces south, -1 north."""
    for y, x0, x1, way in rows:
        for k in range(int((x1 - x0) / step)):
            x = x0 + step * (k + 0.5)
            for i in (-0.2, 0.2):
                for j in (-0.2, 0.2):
                    s.box(x + i - 0.012, y + j - 0.012, z, x + i + 0.012, y + j + 0.012, z + (0.85 if j * way > 0 else 0.42), "metal")
            s.box(x - 0.23, y - 0.23, z + 0.421, x + 0.23, y + 0.23, z + 0.48, seat)
            a, b = sorted((y + way * 0.18, y + way * 0.225))
            s.box(x - 0.22, a, z + 0.55, x + 0.22, b, z + 0.87, seat)


@_g("metal")
def inca_lanterns(s, hang, bowls):
    """The nave's iron lanterns: a chain from the rafters to a pointed cap with a small cross, four long rods tied by arched
    loops, and a square of brackets carrying four glowing bowls under dark domed lids. `bowls` are the plain aisle lamps."""
    for x, y, top, z in hang:
        spire = z + 2.85
        s.lathe(x, y, [(0.15, 0), (0.13, 0.08), (0.05, 0.16)], "metal", 10, top - 0.16)
        s.rod((x, y, spire + 0.35), (x, y, top - 0.1), 0.014, "metal", 6)
        s.lathe(x, y, [(0.05, 0), (0.08, 0.04), (0.08, 0.24), (0.02, 0.34)], "metal", 8, spire + (top - spire) * 0.54)
        s.lathe(x, y, [(0.17, 0), (0.17, 0.04), (0.14, 0.05), (0.14, 0.12), (0.17, 0.13), (0.17, 0.17), (0.015, 0.6)], "metal", 10, spire - 0.2)
        s.box(x - 0.02, y - 0.05, spire + 0.5, x + 0.02, y + 0.05, spire + 0.52, GOLD)
        s.box(x - 0.026, y - 0.02, spire + 0.38, x + 0.026, y + 0.02, spire + 0.58, GOLD)
        r = 0.16
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            s.rod((x + i * r, y + j * r, z + 1.0), (x + i * r * 0.85, y + j * r * 0.85, spire - 0.15), 0.013, "metal", 5)
            s.rod((x + i * r * 1.3, y + j * r * 1.3, z + 0.02), (x + i * r * 1.3, y + j * r * 1.3, z + 1.0), 0.015, "metal", 5)
            q = [(x + i * (r * 1.3 + 0.13 * math.sin(a)), y + j * (r * 1.3 + 0.13 * math.sin(a) * 0.3), z + 1.0 + 0.1 * (1 - math.cos(a))) for a in (0, 0.8, 1.6, 2.4, 3.0)]
            for p, w in zip(q, q[1:]):
                s.rod(p, w, 0.012, "metal", 5)
        for h, w in ((0.62, 0.225), (0.72, 0.225), (0.82, 0.225)):
            for i, j, k, l in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
                s.rod((x + i * w, y + j * w, z + h), (x + k * w, y + l * w, z + h), 0.012, "metal", 5)
        for h in (1.45, 1.85, 2.2, 2.5):
            for f, u in ((Face("S", y - r * 0.92), x), (Face("N", y + r * 0.92), x), (Face("E", x + r * 0.92), y), (Face("W", x - r * 0.92), y)):
                f.ring(s, u, z + h, r * 0.92, 0.018, -0.008, 0.008, "metal", 6, 0, math.pi)
        s.lathe(x, y, [(0.23, 0), (0.25, 0.03), (0.25, 0.25), (0.23, 0.28)], "#6b4f33", 12, z - 0.06)  # the pierced drum
        s.lathe(x, y, [(0.02, 0), (0.09, 0.08), (0.02, 0.16), (0.1, 0.3), (0.02, 0.32)], "metal", 8, z + 0.25)
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = x + i * 0.62, y + j * 0.62
            for h in (0.0, 0.2):
                s.rod((x + i * 0.24, y + j * 0.24, z + h), (a, b, z + h), 0.016, "#6b4f33", 5)
            m, n = x + i * 0.42, y + j * 0.42
            for c in (-1, 1):
                s.rod((m - i * 0.13, n - j * 0.13, z + 0.1 + c * 0.085), (m + i * 0.13, n + j * 0.13, z + 0.1 - c * 0.085), 0.011, "#6b4f33", 5)
            s.lathe(a, b, [(0.0, -0.18), (0.05, -0.06), (0.045, 0.0), (0.045, 0.3)], "#4a3a2c", 8, z)
            s.lathe(a, b, [(0.05, 0.0), (0.16, 0.05), (0.235, 0.12)], GLOW, 16, z + 0.28)
            s.lathe(a, b, [(0.25, 0.0), (0.25, 0.02), (0.15, 0.07), (0.05, 0.085), (0.0, 0.1)], "#3a3836", 16, z + 0.4)
    for x, y, top, z in bowls:
        s.lathe(x, y, [(0.09, 0), (0.09, 0.03)], "metal", 8, top - 0.04)
        for k in range(3):
            q = 2 * math.pi * k / 3
            s.rod((x + 0.05 * math.cos(q), y + 0.05 * math.sin(q), z + 0.1), (x + 0.05 * math.cos(q), y + 0.05 * math.sin(q), top - 0.02), 0.009, GOLD, 5)
        s.lathe(x, y, [(0.02, -0.11), (0.2, -0.07), (0.33, 0.0)], GLOW, 18, z)
        s.lathe(x, y, [(0.35, 0.0), (0.35, 0.03), (0.32, 0.035)], IRON, 18, z)


@_g()
def inca_loft(s, x0, x1, y0, y1, slab, parapet, doors, posts, clock_z, floor):
    """The choir loft over the narthex: slab, paneled front with small framed reliefs and a clock, and below it the wood
    screen with three doorways into the nave."""
    s.box(x0, y0 + 0.02, slab[0], x1, y1 - 0.02, slab[1], "wall")
    w = Face("W", x0)
    w.box(s, y0 + 0.01, y1 - 0.01, -0.06, 0.12, slab[0] - 0.06, parapet, ROSE)
    w.box(s, y0, y1, -0.1, 0.16, parapet, parapet + 0.07, "#c9937f")
    w.box(s, y0, y1, -0.085, 0.0, slab[0] - 0.02, slab[0] + 0.14, OAK)
    m = (y0 + y1) / 2
    for k in range(-3, 4):
        if k:
            c = m + k * 1.55
            w.box(s, c - 0.24, c + 0.24, -0.075, 0.0, slab[0] + 0.45, parapet - 0.22, "#d9b79a")
            _tile(s, w, c, (slab[0] + 0.45 + parapet - 0.22) / 2, 0.32, -0.075, "leaf", back="#c9a184", mark="#7c5b45")
    w.disc(s, m, clock_z, 0.2, -0.1, -0.05, "#f2efe6", 24)
    w.ring(s, m, clock_z, 0.23, 0.035, -0.115, -0.07, IRON, 24)
    w.bar(s, (m, clock_z), (m, clock_z + 0.15), 0.016, -0.108, -0.09, IRON)
    w.bar(s, (m, clock_z), (m - 0.09, clock_z + 0.03), 0.02, -0.106, -0.09, IRON)
    top = slab[0] - 0.061
    sc = Face("W", x0 + 0.02)
    _wall(s, sc, floor, _flat(y0, y1, top), 0.14, [(a, b, floor, floor + 2.5) for a, b in doors], "#9a6a3e")
    for a, b in doors:
        for u in (a, b):
            sc.box(s, u - 0.06, u + 0.06, -0.03, 0.17, floor - 0.02, floor + 2.56, OAK)
        sc.box(s, a - 0.06, b + 0.06, -0.034, 0.174, floor + 2.49, floor + 2.62, OAK)
        half = (b - a) / 2 - 0.07
        e = Face("E", x0 + 0.02 + 0.17)
        for u, k in ((a - 0.08, -1), (b + 0.08, 1)):  # oak leaves swung right back against the narthex side: glass over a panel
            u0, u1 = sorted((u, u + k * half))
            e.box(s, u0, u1, -0.08, -0.03, floor + 0.02, floor + 2.48, OAK)
            m = (u0 + u1) / 2
            e.box(s, m - half * 0.3, m + half * 0.3, -0.095, -0.05, floor + 1.17, floor + 2.33, DARK)
            e.box(s, m - half * 0.24, m + half * 0.24, -0.102, -0.06, floor + 1.23, floor + 2.27, "#b9c4c2")
            e.box(s, m - half * 0.36, m + half * 0.36, -0.092, -0.05, floor + 0.22, floor + 0.92, "#8a5a32")
            h = u + k * (half - 0.09)
            e.box(s, h - 0.045, h + 0.045, -0.1, -0.05, floor + 0.94, floor + 1.14, "#3b4038")
    edges = [y0] + [v for d in doors for v in d] + [y1]
    for a, b in zip(edges[::2], edges[1::2]):
        n = max(1, round((b - a) / 0.7))
        for k in range(n):
            u, v = a + 0.08 + (b - a - 0.16) * k / n, a + 0.08 + (b - a - 0.16) * (k + 1) / n
            sc.box(s, u + 0.05, v - 0.05, -0.015, 0.01, floor + 0.2, floor + 2.4, OAK)
    for x, y in posts:
        s.box(x - 0.14, y - 0.14, floor, x + 0.14, y + 0.14, slab[0] - 0.062, ROSE)


@_g("metal")
def inca_organ(s, x, banks, z, case="#6e4524"):
    """Organ pipes on the loft each side of the front window, tallest outside. `banks` lists [y0, y1, rise] with rise 1 or -1 for the way the tops climb."""
    for a, b, way in banks:
        s.box(x - 0.55, a, z, x, b, z + 0.7, case)
        s.box(x - 0.6, a - 0.03, z + 0.7, x - 0.0, b + 0.03, z + 0.76, case)
        n = int((b - a) / 0.15)
        for k in range(n):
            t = k / (n - 1)
            t = t if way > 0 else 1 - t
            y, h = a + (b - a) * (k + 0.5) / n, 1.35 + 0.55 * math.floor(t * 4.99) + 0.12 * (k % 2)
            s.lathe(x - 0.4, y, [(0.018, 0), (0.055, 0.28), (0.055, h), (0.05, h + 0.01)], "metal", 8, z + 0.76)
            s.box(x - 0.47, y - 0.025, z + 1.05, x - 0.44, y + 0.025, z + 1.11, "#3a3836")
        s.box(x - 0.3, a, z + 0.76, x - 0.02, b, z + 2.2, case)


@_g()
def inca_reredos(s, x, y, floor, mass, recess, frame, mosaic, crucifix, curtains, bands, side, altar, steps, tabernacle, ceiling):
    """The sanctuary's west end: striped white walls, the salmon mass with its tall lit recess, a marble frame round a gold
    mosaic, the crucifix, gold curtains, the marble altar with Chi-Rho, alpha and omega, and the gilt tabernacle.

    `x` is the wall's inner plane, `mass` [half width, depth, z where it meets the ceiling].
    """
    e = Face("E", x)
    hw, dep, slope = mass
    rw, z1, z2, z3, rin = recess
    zc = lambda u: ceiling[0] - ceiling[1] * abs(u - y)
    front = -dep  # the mass's face as a depth from the wall
    for q in (-1, 1):
        a, b = sorted((y + q * rw, y + q * hw))
        e.prism(s, [(a, floor), (b, floor), (b, zc(b)), (a, zc(a))], front, 0.0, "#d9b79a")
    st = rw * 0.77
    for q in (-1, 1):  # over the recess: shoulders, an upright step, then the slope to the peak
        s1 = [(y + q * rw, z1), (y + q * st, z1 + 0.06), (y + q * st, zc(y + q * st)), (y + q * rw, zc(y + q * rw))]
        s2 = [(y + q * st, z2), (y, z3), (y, zc(y)), (y + q * st, zc(y + q * st))]
        for o in (s1, s2):
            e.prism(s, o, front, 0.0, "#d9b79a")
        o = [(y + q * (rw + 0.0), z1 - 0.0), (y + q * st, z1 + 0.06), (y + q * st, z1 - 0.03), (y + q * rw, z1 - 0.09)]
        e.prism(s, o, front - 0.02, front + 0.12, "#a8754f")
        o = [(y + q * st, z2), (y, z3), (y, z3 - 0.09), (y + q * st, z2 - 0.09)]
        e.prism(s, o, front - 0.02, front + 0.12, "#a8754f")
    back = rin
    e.box(s, y - rw - 0.3, y + rw + 0.3, back, back + 0.03, floor - 0.02, z3 + 0.1, "#f1efe8")
    for q in (-1, 1):  # grooves drawn as nested Vs, and the light behind the edges
        for z in (z3 - 0.73, z3 - 1.29, z3 - 2.42, z3 - 2.92, z3 - 3.42):  # V-shaped lines, one inside the other, cut off by the arch and the frame
            hi = min(rw - 0.05, (z3 - z - 0.12) / (1 + (z3 - z2) / st))
            lo = max(0.0, frame[1] + 0.2 - z)
            if lo < hi:
                e.bar(s, (y + q * lo, z + lo), (y + q * hi, z + hi), 0.018, back - 0.007, back + 0.01, "#c9c5ba")
        e.box(s, *sorted((y + q * (rw - 0.01), y + q * (rw - 0.05))), back - 0.12, back - 0.06, floor + 0.9, z1 - 0.15, "~#eafcff")
    fw, fz, fd = frame
    marble = "#8a4f3f"
    e.box(s, y - fw, y + fw, back - fd, back - 0.001, floor + 1.0, fz, marble)
    for q in (-1, 1):
        e.box(s, *sorted((y + q * fw, y + q * (fw + 0.1))), back - fd - 0.08, back - 0.001, floor + 1.0, fz + 0.14, "#8a5a42")
    e.box(s, y - fw, y + fw, back - fd - 0.08, back - 0.001, fz, fz + 0.14, "#8a5a42")
    mw, m0, m1 = mosaic
    n, m = 18, round((m1 - m0) / (2 * mw / 18))
    e.box(s, y - mw, y + mw, back - fd - 0.012, back - fd + 0.01, m0, m1, "#a97b2c")
    tones = ("#d6a63e", "#e8c566", "#b87a25", "#f0d88c", "#c48c30")
    for i in range(n):
        for j in range(m):
            if _rand(i, j, 7) < 0.62:
                u, z, c = y - mw + 2 * mw * i / n, m0 + (m1 - m0) * j / m, 2 * mw / n
                e.box(s, u + 0.006, u + c - 0.006, back - fd - 0.019, back - fd - 0.005, z + 0.006, z + c - 0.006, tones[int(_rand(j, i, 3) * 5)])
    d = back - fd - 0.02
    s.box(x - d + 0.03, y - 0.8, fz + 0.045, x - d + 0.75, y + 0.8, fz + 0.105, "#8a5a42")  # the canopy, a star on its underside
    s.box(x - d + 0.04, y - 0.72, fz + 0.024, x - d + 0.7, y + 0.72, fz + 0.064, CREAM)
    pts = [(0.37 + (0.29 if i % 2 == 0 else 0.2) * math.cos(math.pi * i / 10), (0.5 if i % 2 == 0 else 0.36) * math.sin(math.pi * i / 10)) for i in range(20)]
    s.solid([(x - d + a, y + b, fz + 0.012) for a, b in pts], [(x - d + a, y + b, fz + 0.025) for a, b in pts], GOLD)
    c0, c1, arm = crucifix
    e.box(s, y - 0.09, y + 0.09, d - 0.07, d + 0.0, c0, c1, "#2a1a14")
    az = c0 + (c1 - c0) * 0.78
    e.box(s, y - arm, y + arm, d - 0.064, d + 0.0, az - 0.09, az + 0.09, "#2a1a14")
    skin = "#9c6c48"
    h = (c1 - c0) * 0.62
    s.lathe(x - d + 0.12, y, [(0.03, 0), (0.05, h * 0.3), (0.08, h * 0.48), (0.085, h * 0.55), (0.075, h * 0.62), (0.12, h * 0.82), (0.05, h * 0.9)], skin, 10, az - h * 0.86)
    s.lathe(x - d + 0.12, y, [(0.1, 0), (0.115, 0.1), (0.1, 0.2)], "#5a4634", 10, az - h * 0.86 + h * 0.44)
    s.lathe(x - d + 0.15, y, [(0.0, 0), (0.06, 0.05), (0.07, 0.12), (0.0, 0.2)], skin, 10, az - 0.0)
    for q in (-1, 1):
        s.rod((x - d + 0.12, y + q * 0.09, az - 0.06), (x - d + 0.1, y + q * (arm - 0.08), az + 0.03), 0.03, skin, 7)
    e.box(s, y - 0.17, y + 0.17, d - 0.085, d - 0.06, c1 - 0.16, c1 - 0.05, "#d9c9a8")
    cw0, cw1, cz0, cz1 = curtains
    for q in (-1, 1):
        n = 14
        for k in range(n):  # folds
            u = y + q * (cw0 + (cw1 - cw0) * (k + 0.5) / n)
            s.tube(x - back + 0.12 + 0.03 * (k % 2), u, cz0, cz1, (cw1 - cw0) / n * 0.62, "#e9ddb0" if k % 3 else "#cdb878", 7)
        e.box(s, *sorted((y + q * (cw0 - 0.04), y + q * (cw1 + 0.04))), back - 0.2, back - 0.03, cz1, cz1 + 0.1, "#a8754f")
    sw = side
    for z in bands:
        for q in (-1, 1):
            e.box(s, *sorted((y + q * (hw + 0.001), y + q * sw)), -0.012, 0.004, z, z + 0.13, "#6b4030")
            e.box(s, *sorted((y + q * (rw - 0.012), y + q * (hw + 0.012))), front - 0.012, front + 0.01, z, z + 0.13, "#7a4a38")
    for q in (-1, 1):  # credence niches and sanctuary lamps
        u = y + q * (rw + 0.4)
        e.box(s, u - 0.22, u + 0.22, front - 0.2, front + 0.0, floor + 1.03, floor + 1.09, "#5a3a2c")
        u, lx = y + q * (hw + 0.72), x + 0.32
        e.box(s, u - 0.05, u + 0.05, -0.34, 0.0, floor + 5.05, floor + 5.11, IRON)
        e.box(s, u - 0.012, u + 0.012, -0.03, 0.0, floor + 5.11, floor + 5.4, IRON)
        s.lathe(lx, u, [(0.24, 0), (0.24, 0.02), (0.05, 0.08)], IRON, 14, floor + 3.05)
        for k in range(3):
            t = 2 * math.pi * k / 3
            s.rod((lx + 0.05 * math.cos(t), u + 0.05 * math.sin(t), floor + 3.1), (lx + 0.05 * math.cos(t), u + 0.05 * math.sin(t), floor + 5.05), 0.006, IRON, 4)
            s.rod((lx + 0.2 * math.cos(t), u + 0.2 * math.sin(t), floor + 3.06), (lx + 0.1 * math.cos(t), u + 0.1 * math.sin(t), floor + 2.35), 0.006, IRON, 4)
        s.lathe(lx, u, [(0.0, 0), (0.09, 0.06), (0.11, 0.16), (0.08, 0.24)], "#b9b4a4", 12, floor + 2.12)
        s.lathe(lx, u, [(0.045, 0), (0.05, 0.1), (0.04, 0.18)], "~#c8281e", 10, floor + 2.37)
    # the altar against the wall, on three broad steps
    ax, ahw, az0, az1, adeep = altar
    for k, (sx, shw, h) in enumerate(steps):
        c = 0.5
        pts = [(x - 0.02 + dep, y - shw), (sx - c, y - shw), (sx, y - shw + c), (sx, y + shw - c), (sx - c, y + shw), (x - 0.02 + dep, y + shw)]
        s.solid([(a, b, floor - 0.03) for a, b in pts], [(a, b, h) for a, b in pts], "#eee6d6")
    s.box(ax - adeep, y - ahw - 0.32, az0 - 0.02, ax - 0.12, y + ahw + 0.32, az1 + 0.05, "#8a4f36")
    s.box(ax - 0.4, y - ahw, az0 - 0.03, ax, y + ahw, az1 - 0.09, "#b0644c")
    s.box(ax - 0.46, y - ahw - 0.06, az1 - 0.09, ax + 0.06, y + ahw + 0.06, az1 + 0.001, "#efe9dc")
    f = Face("E", ax)
    zc_ = (az0 + az1 - 0.09) / 2
    f.box(s, y - 0.55, y + 0.55, -0.014, 0.01, az0 + 0.12, az1 - 0.2, "#24382f")
    f.disc(s, y, zc_, 0.24, -0.022, 0.0, "#1c2a2e", 20)
    f.ring(s, y, zc_, 0.255, 0.025, -0.028, -0.01, GOLD, 20)
    f.bar(s, (y, zc_ - 0.2), (y, zc_ + 0.19), 0.03, -0.034, -0.01, GOLD)
    for q in (-1, 1):
        f.bar(s, (y - 0.13, zc_ - q * 0.12), (y + 0.13, zc_ + q * 0.09), 0.026, -0.032 + 0.001 * q, -0.01, GOLD)
    f.ring(s, y + 0.045, zc_ + 0.14, 0.055, 0.02, -0.031, -0.01, GOLD, 10)
    for q, strokes in ((-1, ((-0.06, -0.07, 0, 0.07), (0, 0.07, 0.06, -0.07), (-0.04, -0.02, 0.04, -0.02))), (1, ((-0.06, -0.06, -0.06, 0.04), (0, -0.06, 0, 0.03), (0.06, -0.06, 0.06, 0.04), (-0.06, -0.06, 0.06, -0.06)))):
        u = y + q * 1.18
        f.disc(s, u, zc_, 0.12, -0.014, 0.0, "#1c2a2e", 16)
        for k, (a, b, c, d_) in enumerate(strokes):
            f.bar(s, (u + a, zc_ + b), (u + c, zc_ + d_), 0.016, -0.02 - 0.0006 * k, -0.005, GOLD)
    tx, r = tabernacle
    s.lathe(tx, y, [(r + 0.05, 0), (r + 0.05, 0.05), (r, 0.07), (r, 0.12), (r - 0.02, 0.14), (r - 0.02, 0.5), (r + 0.015, 0.53), (r - 0.01, 0.57), (r + 0.015, 0.61),
                    (r * 0.95, 0.65), (r * 0.7, 0.76), (r * 0.25, 0.83), (0.02, 0.86), (0.05, 0.9), (0.05, 0.94), (0.015, 0.98)], "#c79a35", 20, az1)
    s.box(tx - 0.012, y - 0.015, az1 + 0.97, tx + 0.012, y + 0.015, az1 + 1.16, "#8a6a22")
    s.box(tx - 0.01, y - 0.06, az1 + 1.06, tx + 0.01, y + 0.06, az1 + 1.09, "#8a6a22")
    for q in (-1, 1):
        s.box(tx + r * 0.55, y + q * (r * 0.86) - 0.025, az1 + 0.02, tx + r * 0.55 + 0.05, y + q * (r * 0.86) + 0.025, az1 + 0.68, "#a87f28")
        s.lathe(ax - 0.5, y + q * (ahw + 0.02), [(0.09, 0), (0.17, 0.16), (0.18, 0.3), (0.11, 0.42), (0.13, 0.46)], "#b06a35", 12, az1 + 0.05)
        for k in range(9):  # flowers in the two jars
            t, w = 2 * math.pi * _rand(k, q), 0.05 + 0.16 * _rand(k, 5, q)
            s.lathe(ax - 0.5 + w * math.cos(t), y + q * (ahw + 0.02) + w * math.sin(t), [(0.0, 0), (0.07, 0.05), (0.06, 0.1), (0.0, 0.13)], ("#8f5fa8", "#c98fb8", "#6f8f5a")[k % 3], 7, az1 + 0.5 + 0.28 * _rand(k, 9))


@_g("wood")
def inca_altar(s, x, y, z, half, depth, height=0.95):
    """The altar table facing the people: a white cloth with a gold hem on two blocks of oak, each on a dark foot."""
    for q in (-1, 1):
        s.box(x - depth * 0.32, y + q * half * 0.55 - 0.32, z + 0.08, x + depth * 0.32, y + q * half * 0.55 + 0.32, z + height - 0.06, "wood")
        s.box(x - depth * 0.28, y + q * half * 0.55 - 0.28, z, x + depth * 0.28, y + q * half * 0.55 + 0.28, z + 0.08, "#2a211b")
    s.box(x - depth / 2, y - half, z + height - 0.06, x + depth / 2, y + half, z + height, "#f4f2ec")
    for f, u0, u1, d in ((Face("E", x + depth / 2), y - half, y + half, 0), (Face("W", x - depth / 2), y - half, y + half, 0), (Face("S", y - half), x - depth / 2, x + depth / 2, 0), (Face("N", y + half), x - depth / 2, x + depth / 2, 0)):
        f.box(s, u0, u1, -0.012, 0.006, z + height - 0.34, z + height + 0.008, "#f4f2ec")
        f.box(s, u0, u1, -0.02, -0.0105, z + height - 0.33, z + height - 0.29, "#c9ab62")


@_g("wood")
def inca_sanctuary_seats(s, z, chair, ambo, rail, candles):
    """What stands round the altar: the curved presider's chair, the ambo, the paschal candle and floor candlesticks, and the
    stone-topped lengths left of the communion rail."""
    x, y = chair
    for q in (-0.28, 0.28):
        f = Face("E", x)
        for a0, a1 in ((math.pi * 1.1, math.pi * 1.9),):
            f_ = Face("S", y + q)
            f_.ring(s, x, z + 0.62, 0.32, 0.05, -0.025, 0.025, "wood", 10, a0, a1)
            f_.ring(s, x, z + 0.0, 0.3, 0.05, -0.025, 0.025, "wood", 10, 0.1 * math.pi, 0.9 * math.pi)
        s.box(x - 0.3, y + q - 0.03, z + 0.72, x + 0.3, y + q + 0.03, z + 0.77, "wood")
        for k in (-0.27, 0.27):
            s.box(x + k - 0.025, y + q - 0.026, z + 0.5, x + k + 0.025, y + q + 0.026, z + 0.8, "wood")
    s.box(x - 0.25, y - 0.25, z + 0.36, x + 0.25, y + 0.25, z + 0.44, "#7d2f34")
    x, y = ambo
    s.box(x - 0.3, y - 0.42, z, x + 0.3, y + 0.42, z + 1.0, "wood")
    s.solid([(x - 0.34, y - 0.46, z + 1.0), (x + 0.34, y - 0.46, z + 1.0), (x + 0.34, y + 0.46, z + 1.0), (x - 0.34, y + 0.46, z + 1.0)],
            [(x - 0.34, y - 0.46, z + 1.06), (x + 0.34, y - 0.46, z + 1.24), (x + 0.34, y + 0.46, z + 1.24), (x - 0.34, y + 0.46, z + 1.06)], "wood")
    s.box(x + 0.299, y - 0.3, z + 0.15, x + 0.312, y + 0.3, z + 0.85, "#e8e0cf")
    for x, y, a in rail:
        s.box(x - 0.2, y - a, z + 0.72, x + 0.2, y + a, z + 0.8, "#efe9dc")
        for q in (-1, 1):
            s.box(x - 0.13, y + q * a * 0.72 - 0.16, z, x + 0.13, y + q * a * 0.72 + 0.16, z + 0.72, "#b0644c")
    for x, y, h, big in candles:
        s.lathe(x, y, [(0.17, 0), (0.15, 0.05), (0.05, 0.12), (0.035, 0.4), (0.055, 0.44), (0.035, 0.48), (0.035, h - 0.1), (0.09, h - 0.04), (0.09, h)], GOLD, 12, z)
        s.tube(x, y, z + h, z + h + (0.95 if big else 0.22), 0.05 if big else 0.045, "#f4efe0", 10)


@_g()
def inca_shrine(s, x, y, floor, z, statue, squares, tone="#7a6248"):
    """A side altar on a transept's west wall: a pale niche lit from its edges, a robed statue on a bracket, a marble altar
    below, and pierced plaster squares beside it. The statue is not named here."""
    e = Face("E", x)
    e.box(s, y - 1.0, y + 1.0, -0.05, 0.0, floor, z, "#efe6cc")
    for q in (-1, 1):
        e.box(s, *sorted((y + q * 1.0, y + q * 1.16)), -0.24, 0.0, floor, z, "#d9b79a")
        e.box(s, *sorted((y + q * 0.94, y + q * 0.99)), -0.14, -0.08, floor + 1.4, z - 0.2, GLOW)
    e.box(s, y - 1.16, y + 1.16, -0.24, 0.0, z, z + 0.16, "#d9b79a")
    s.lathe(x + 0.24, y, [(0.03, -0.25), (0.13, -0.08), (0.2, 0)], "#cbb594", 14, statue)
    s.lathe(x + 0.24, y, [(0.17, 0), (0.18, 0.1), (0.15, 0.55), (0.17, 0.85), (0.17, 1.0), (0.07, 1.13)], tone, 14, statue)
    s.lathe(x + 0.25, y, [(0.05, 0), (0.085, 0.08), (0.08, 0.18), (0.0, 0.25)], "#c79a78", 12, statue + 1.12)
    s.rod((x + 0.36, y - 0.17, statue + 0.72), (x + 0.42, y + 0.05, statue + 0.82), 0.045, tone, 8)
    s.rod((x + 0.36, y + 0.17, statue + 0.72), (x + 0.42, y - 0.03, statue + 0.86), 0.045, tone, 8)
    s.box(x + 0.06, y - 0.95, floor, x + 0.55, y + 0.95, floor + 0.95, "#b0644c")
    s.box(x + 0.06, y - 1.0, floor + 0.95, x + 0.62, y + 1.0, floor + 1.03, "#efe9dc")
    f = Face("E", x + 0.55)
    f.box(s, y - 0.3, y + 0.3, -0.014, 0.01, floor + 0.2, floor + 0.8, "#24382f")
    f.ring(s, y, floor + 0.5, 0.18, 0.025, -0.02, 0.0, GOLD, 16)
    for u in squares:
        for k in range(4):
            h = floor + 1.6 + 0.84 * k
            e.box(s, u - 0.29, u + 0.29, -0.02, 0.0, h, h + 0.58, "#e9dcc0")
            for m in range(-1, 2):
                e.box(s, u + 0.17 * m - 0.02, u + 0.17 * m + 0.02, -0.035, -0.01, h + 0.05, h + 0.53, "#8b8f72")
                e.box(s, u - 0.24, u + 0.24, -0.038, -0.01, h + 0.29 + 0.17 * m - 0.02, h + 0.29 + 0.17 * m + 0.02, "#8b8f72")
            e.ring(s, u, h + 0.29, 0.13, 0.03, -0.045, -0.02, "#6b7258", 12)


@_g("wood")
def inca_paneling(s, runs, z0, z1, vents=()):
    """Flat oak paneling with upright joints and a cap along the walls. A run is [facing, plane, u0, u1]: the plane it stands on and the way it looks."""
    for side, at, a, b in runs:
        f = Face(side, at)
        f.box(s, a, b, -0.03, 0.005, z0 + 0.118, z1, "wood")
        f.box(s, a, b, -0.05, 0.004, z1, z1 + 0.06, "#6e4524")
        f.box(s, a, b, -0.045, 0.005, z0, z0 + 0.12, "#4f6e5c")
        n = max(1, round((b - a) / 1.1))
        for k in range(1, n):
            u = a + (b - a) * k / n
            f.box(s, u - 0.008, u + 0.008, -0.036, 0.0, z0 + 0.1, z1 - 0.008, "#5a3a20")
    for side, at, u in vents:  # low grilles for the heating
        f = Face(side, at)
        f.box(s, u - 0.36, u + 0.36, -0.052, -0.02, z0 + 0.32, z0 + 0.72, IRON)
        for k in range(5):
            f.box(s, u - 0.33, u + 0.33, -0.06, -0.04, z0 + 0.37 + 0.07 * k, z0 + 0.4 + 0.07 * k, "#5a4a3a")


@_g("wood")
def inca_confessionals(s, items, z=0.35):
    """Confessionals set in the aisles' outer walls: three narrow doors under a pale lintel with a pierced round grille."""
    for side, at, c in items:
        f = Face(side, at)
        f.box(s, c - 1.45, c + 1.45, -0.06, 0.005, z, z + 2.46, DARK)
        f.box(s, c - 1.5, c + 1.5, -0.075, 0.005, z + 2.46, z + 3.02, "#d9b79a")
        for k in (-1, 0, 1):
            u = c + 0.94 * k
            f.box(s, u - 0.41, u + 0.41, -0.085, -0.02, z + 0.02, z + 2.42, "wood")
            f.box(s, u - 0.29, u + 0.29, -0.095, -0.03, z + 0.25, z + 2.22, "#7a4c28")
            f.disc(s, u + 0.33, z + 1.0, 0.025, -0.115, -0.08, GOLD, 8)
        f.disc(s, c, z + 2.74, 0.17, -0.09, -0.02, "#3c6b5e", 18)
        f.ring(s, c, z + 2.74, 0.19, 0.03, -0.1, -0.04, "#7c5b45", 18)
        for k in range(4):
            t = math.pi * k / 4
            f.bar(s, (c - 0.16 * math.cos(t), z + 2.74 - 0.16 * math.sin(t)), (c + 0.16 * math.cos(t), z + 2.74 + 0.16 * math.sin(t)), 0.016, -0.096 - 0.0008 * k, -0.03, "#c9a184")


@_g()
def inca_font(s, x, y, z=0.35):
    """A baptismal font: an eight-sided stone bowl on a stem and step, with a bronze lid and small cross. The form is a guess."""
    for prof, mat, h in (([(0.62, 0), (0.62, 0.12)], "#cfc4ae", 0), ([(0.24, 0), (0.18, 0.1), (0.17, 0.5), (0.24, 0.58)], "wall", 0.12), ([(0.26, 0), (0.46, 0.14), (0.48, 0.34)], "wall", 0.7),
                         ([(0.45, 0), (0.42, 0.07), (0.16, 0.2), (0.03, 0.24)], "#7c6a3c", 1.04)):
        s.lathe(x, y, prof, mat, 8, z + h)
    s.box(x - 0.012, y - 0.015, z + 1.27, x + 0.012, y + 0.015, z + 1.5, GOLD)
    s.box(x - 0.01, y - 0.065, z + 1.38, x + 0.01, y + 0.065, z + 1.41, GOLD)
