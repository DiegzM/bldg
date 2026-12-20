"""Generators only Incarnation Church, Glendale (1951-52, Gene Verge Sr.) uses.

The church is a tall clerestory hull (nave and a lower-roofed sanctuary) flush with the two front pylons, low aisles
along both sides, low transepts and wings at the west end, a Moderne front and a stepped corner tower.
Every function draws with x running east and y north from the component's position.
"""
import math

from ..generators import generator

SALMON, DEEP, CREAM, GREEN = "+#d29d86", "+#c4876c", "+#ede2d4", "#6f9a87"
IRON, WOOD, PANEL = "#2a2622", "#6b4426", "#5a3820"


def _ring(s, place, cu, cv, r, mat, thick=0.022, n=12):
    pts = [place(cu + r * math.cos(t), cv + r * math.sin(t)) for t in (2 * math.pi * k / n for k in range(n + 1))]
    for a, b in zip(pts, pts[1:]):
        s.rod(a, b, thick, mat, sides=4)


def _grille(s, place, u0, u1, v0, v1, cols, rows, mat="#7a4f3c"):
    """The tower's pierced screen: a grid of bars, a ringed cross in every other cell and small square holes in the rest.
    `place(u, v)` turns face coordinates into a point."""
    du, dv = (u1 - u0) / cols, (v1 - v0) / rows
    for i in range(cols + 1):
        s.rod(place(u0 + i * du, v0), place(u0 + i * du, v1), 0.035, mat, sides=4)
    for j in range(rows + 1):
        s.rod(place(u0, v0 + j * dv), place(u1, v0 + j * dv), 0.035, mat, sides=4)
    r = min(du, dv) * 0.4
    for i in range(cols):
        for j in range(rows):
            cu, cv = u0 + (i + 0.5) * du, v0 + (j + 0.5) * dv
            if (i + j) % 2 == 0:
                _ring(s, place, cu, cv, r, mat)
                s.rod(place(cu - r, cv), place(cu + r, cv), 0.018, mat, sides=4)
                s.rod(place(cu, cv - r), place(cu, cv + r), 0.018, mat, sides=4)
            else:
                s.rod(place(cu - du / 2, cv), place(cu + du / 2, cv), 0.03, mat, sides=4)
                s.rod(place(cu, cv - dv / 2), place(cu, cv + dv / 2), 0.03, mat, sides=4)


def _rosette(s, x, cy, cz, kind, mat="+#a86a52"):
    """One of the four carved rosettes of the door frieze, on a face looking east at x."""
    place = lambda u, v: (x, cy + u, cz + v)
    _ring(s, place, 0, 0, 0.2, mat, 0.028)
    if kind == 0:      # cross in a circle
        s.box(x - 0.01, cy - 0.15, cz - 0.03, x + 0.03, cy + 0.15, cz + 0.03, mat)
        s.box(x - 0.01, cy - 0.03, cz - 0.15, x + 0.03, cy + 0.03, cz + 0.15, mat)
    elif kind == 1:    # diamond in a circle
        d = [(0, 0.14), (0.14, 0), (0, -0.14), (-0.14, 0), (0, 0.14)]
        for (a, b), (c, e) in zip(d, d[1:]):
            s.rod(place(a, b), place(c, e), 0.025, mat, sides=4)
    elif kind == 2:    # shell
        for k in range(5):
            t = math.pi * (0.15 + 0.7 * k / 4)
            s.rod(place(0, -0.1), place(0.15 * math.cos(t), -0.1 + 0.2 * math.sin(t)), 0.02, mat, sides=4)
    else:              # open hands
        for side in (-1, 1):
            s.solid([(x - 0.01, cy + side * 0.02, cz - 0.12), (x - 0.01, cy + side * 0.15, cz - 0.02), (x - 0.01, cy + side * 0.1, cz + 0.12), (x - 0.01, cy + side * 0.02, cz + 0.04)],
                    [(x + 0.03, cy + side * 0.02, cz - 0.12), (x + 0.03, cy + side * 0.15, cz - 0.02), (x + 0.03, cy + side * 0.1, cz + 0.12), (x + 0.03, cy + side * 0.02, cz + 0.04)], mat)


def _figure(s, x, y, z0, z1, mat, width=0.2, depth=0.12, out=1):
    """A standing robed figure in low relief on a face looking east (out=1) or west (out=-1): a tapering robe and a head."""
    h = z1 - z0
    a, b = x, x + out * depth
    s.solid([(a, y - width / 2, z0), (a, y + width / 2, z0), (a, y + width * 0.38, z0 + h * 0.8), (a, y - width * 0.38, z0 + h * 0.8)],
            [(b, y - width * 0.4, z0), (b, y + width * 0.4, z0), (b, y + width * 0.3, z0 + h * 0.8), (b, y - width * 0.3, z0 + h * 0.8)], mat)
    s.tube(x + out * depth * 0.45, y, z0 + h * 0.8, z0 + h, width * 0.3, mat, sides=8)


@generator("building", building="glendale-incarnation")
def inca_front(s, depth=4.5, low_width=3.33, low=4.7, pylon=2.8, strip=0.45, bay=7.0, height=11.2, bay_top=11.9, apex=12.6,
               recess=1.4, window=(4.6, 9.9, 3.2), band=(2.3, 2.95, 3.9), tower_from=15.24, relief=(8.6, 9.9), rosettes=5):
    """The Brand Boulevard front: south to north, the low block that ends the south aisle, the south pylon, the deep
    middle bay, and the north pylon running in under the tower (drawn separately from `tower_from`).

    Each pylon is an outer pier with a thin cap and a stepped inner strip, a sunk panel of six robed figures near the
    top, a small low window and a salmon base. The bay holds three tall stained lancets between thick salmon mullions,
    six carved tiles up each side, a salmon hood with an IHS panel and soffit lights, a low gable with a cross, and the
    entrance band: inscription panel, rosette frieze (`rosettes` per door), three paired doors, saints on the posts.
    `depth` is how far the front reaches back (west) from its east face at x = depth.
    """
    e = depth
    # -- the low block (east end of the south aisle): salmon cap and base, a slit window on its east face
    s.box(0, 0, 0, e - 0.15, low_width, low, "wall")
    s.box(-0.02, -0.05, low - 0.32, e - 0.1, low_width, low, SALMON)
    s.box(-0.02, -0.03, 0, e - 0.12, low_width, 0.45, SALMON)
    s.box(e - 0.17, low_width / 2 - 0.15, 1.4, e - 0.13, low_width / 2 + 0.15, 3.4, "glass")
    m0, m1 = low_width + pylon, low_width + pylon + bay
    mid = (m0 + m1) / 2
    # -- the two pylons
    for a, b, side in ((low_width, m0, 1), (m1, m1 + pylon, -1)):
        outer = (a, b - strip) if side == 1 else (a + strip, b)
        inner = (b - strip, b) if side == 1 else (a, a + strip)
        s.box(0, outer[0], 0, e, min(outer[1], tower_from), height, "wall")
        s.box(0, inner[0], 0, e - 0.25, inner[1], height, "wall")
        s.box(e - 0.02, outer[0] - 0.06, height - 0.2, e + 0.08, min(outer[1] + 0.06, tower_from), height, "wall")
        s.box(e, outer[0], height - 0.6, e + 0.01, min(outer[1], tower_from), height - 0.56, "#b9a796")
        c = (outer[0] + outer[1]) / 2 if side == 1 else (outer[0] + outer[1]) / 2 - 0.33  # the tower hides part of the north pylon
        r0, r1 = relief
        s.box(e - 0.12, c - 0.78, r0, e + 0.01, c + 0.78, r1, DEEP)
        for k in range(6):
            _figure(s, e - 0.12, c - 0.62 + k * 0.248, r0 + 0.08, r1 - 0.1, "+#e8c9b6", width=0.19, depth=0.11)
        s.box(e, outer[0], 0, e + 0.03, min(outer[1], tower_from), 0.5, SALMON)
        wy = c + 0.55 * side
        s.box(e - 0.1, wy - 0.12, 1.1, e + 0.005, wy + 0.12, 1.9, "glass")
    w = e - recess
    # -- the deep middle bay: back wall, salmon returns, the window
    sill, head, ww = window
    for a0, a1, b0, b1 in ((m0, mid - ww / 2 - 0.32, band[2], bay_top), (mid + ww / 2 + 0.32, m1, band[2], bay_top),
                           (mid - ww / 2 - 0.32, mid + ww / 2 + 0.32, band[2], sill - 0.14), (mid - ww / 2 - 0.32, mid + ww / 2 + 0.32, head + 0.14, bay_top)):
        s.box(w - 0.5, a0, b0, w, a1, b1, "wall")                             # the bay's back wall, cut for the window
    s.box(w, m0, band[2], e - 0.25, m0 + 0.02, height, DEEP)
    s.box(w, m1 - 0.02, band[2], e - 0.25, m1, height, DEEP)
    lw = (ww - 2 * 0.3) / 3
    glass = ("#7d3b3b", "#3e5f8a", "#8a6a3a", "#3e6b55", "#5b3f7a")
    for i in range(3):
        ly = mid - ww / 2 + i * (lw + 0.3)
        s.box(w - 0.2, ly, sill, w - 0.16, ly + lw, head, "#253050")
        s.box(w - 0.6, ly, sill, w - 0.55, ly + lw, head, "~#5a6fb8")
        for k in range(1, 10):
            z = sill + (head - sill) * k / 10
            s.box(w - 0.16, ly, z - 0.02, w - 0.14, ly + lw, z + 0.02, "#16161c")
        s.box(w - 0.16, ly + lw / 2 - 0.02, sill, w - 0.14, ly + lw / 2 + 0.02, head, "#16161c")
        for k in range(5):
            z = sill + 0.45 + k * (head - sill - 0.9) / 4
            s.box(w - 0.16, ly + 0.08, z - 0.28, w - 0.15, ly + lw - 0.08, z + 0.28, glass[(i + 2 * k) % 5])
        if i < 2:
            s.box(w - 0.2, ly + lw, sill, w + 0.12, ly + lw + 0.3, head, DEEP)
    for y0, y1 in ((mid - ww / 2 - 0.32, mid - ww / 2), (mid + ww / 2, mid + ww / 2 + 0.32)):
        s.box(w - 0.2, y0, sill, w + 0.12, y1, head, DEEP)
    s.box(w - 0.2, mid - ww / 2 - 0.32, head, w + 0.12, mid + ww / 2 + 0.32, head + 0.14, DEEP)
    s.box(w - 0.05, mid - ww / 2 - 0.5, sill - 0.14, w + 0.22, mid + ww / 2 + 0.5, sill, SALMON)
    for a0, a1, b0, b1 in ((m0, mid - ww / 2 - 0.32, band[2], height - 0.9), (mid + ww / 2 + 0.32, m1, band[2], height - 0.9)):
        s.box(w, a0, b0, w + 0.02, a1, b1, "wall")
    for side in (-1, 1):  # carved square tiles, six up each side, each with a cross of leaves
        ty = mid + side * (ww / 2 + 0.78)
        for k in range(6):
            z = sill + 0.4 + k * (head - sill - 0.8) / 5
            s.box(w + 0.02, ty - 0.22, z - 0.22, w + 0.07, ty + 0.22, z + 0.22, DEEP)
            for dy, dz in ((0, 0.11), (0, -0.11), (0.11, 0), (-0.11, 0)):
                s.solid([(w + 0.07, ty + dy - 0.05, z + dz - 0.05), (w + 0.07, ty + dy + 0.05, z + dz - 0.05), (w + 0.07, ty + dy + 0.05, z + dz + 0.05), (w + 0.07, ty + dy - 0.05, z + dz + 0.05)],
                        [(w + 0.1, ty + dy * 0.6 - 0.02, z + dz * 0.6 - 0.02), (w + 0.1, ty + dy * 0.6 + 0.02, z + dz * 0.6 - 0.02), (w + 0.1, ty + dy * 0.6 + 0.02, z + dz * 0.6 + 0.02), (w + 0.1, ty + dy * 0.6 - 0.02, z + dz * 0.6 + 0.02)], "+#a86a52")
    # -- hood over the bay with its IHS panel and soffit lights, then the low gable and cross
    hood = height - 0.9
    s.box(w, m0 - strip, hood, e, m1 + strip, height, SALMON)
    s.box(e, mid - 0.45, hood + 0.15, e + 0.02, mid + 0.45, height - 0.15, DEEP)
    for dy in (-0.25, 0, 0.25):
        s.box(e + 0.02, mid + dy - 0.04, hood + 0.25, e + 0.035, mid + dy + 0.04, height - 0.25, "#4f6f62")
    for k in range(3):
        s.box(w + 0.3 + k * 0.4, mid - 0.15, hood - 0.01, w + 0.5 + k * 0.4, mid + 0.15, hood, "~#ffe7bd")
    s.box(w - 0.5, m0 - strip, height, e, m1 + strip, bay_top, SALMON)
    gable = [(m0 - strip, bay_top), (m1 + strip, bay_top), (mid + 1.0, apex), (mid - 1.0, apex)]
    s.solid([(w - 0.5, y, z) for y, z in gable], [(e, y, z) for y, z in gable], SALMON)
    s.box(e - 0.35, mid - 0.25, apex, e - 0.05, mid + 0.25, apex + 0.3, "#8d8a84")
    s.box(e - 0.27, mid - 0.08, apex + 0.3, e - 0.11, mid + 0.08, apex + 1.4, "#8d8a84")
    s.box(e - 0.27, mid - 0.38, apex + 0.88, e - 0.11, mid + 0.38, apex + 1.04, "#8d8a84")
    # -- entrance band: inscription panel with a sloped cap and green tiles, rosette frieze, doors, saints on the posts
    dtop, ftop, itop = band
    s.box(w, m0 - strip, ftop, e + 0.3, m1 + strip, itop, CREAM)
    s.solid([(e + 0.3, m0 - strip, itop), (e + 0.3, m1 + strip, itop), (w, m1 + strip, itop), (w, m0 - strip, itop)],
            [(e + 0.12, m0 - strip, itop + 0.18), (e + 0.12, m1 + strip, itop + 0.18), (w, m1 + strip, itop + 0.18), (w, m0 - strip, itop + 0.18)], CREAM)
    for lz in (0.62, 0.32):  # two lines of carved lettering, drawn as dark bands
        s.box(e + 0.3, mid - 2.0, ftop + lz - 0.07, e + 0.315, mid + 2.0, ftop + lz + 0.07, "#5e5a52")
    for ty in (m0 - strip + 0.5, m1 + strip - 0.5):
        s.box(e + 0.3, ty - 0.2, ftop + 0.28, e + 0.33, ty + 0.2, ftop + 0.68, GREEN)
    s.box(w, m0 - strip, dtop, e + 0.18, m1 + strip, ftop, DEEP)
    span = m1 - m0 + 2 * strip - 0.5
    dw = (span - 2 * 0.42) / 3
    for k in range(3):
        a = m0 - strip + 0.25 + k * (dw + 0.42)
        for r in range(rosettes):
            cy = a + (r + 0.5) * dw / rosettes
            s.box(e + 0.18, cy - 0.24, dtop + 0.08, e + 0.2, cy + 0.24, ftop - 0.08, SALMON)
            _rosette(s, e + 0.21, cy, (dtop + ftop) / 2, (r + k) % 4)
        s.box(e - 0.12, a, 0, e - 0.06, a + dw, dtop, WOOD)
        s.box(e - 0.06, a + dw / 2 - 0.02, 0, e - 0.02, a + dw / 2 + 0.02, dtop, "#3a2616")
        for l0, l1 in ((a + 0.1, a + dw / 2 - 0.1), (a + dw / 2 + 0.1, a + dw - 0.1)):
            for z0, z1 in ((0.07 * dtop, 0.33 * dtop), (0.38 * dtop, 0.62 * dtop)):
                s.box(e - 0.06, l0, z0, e - 0.03, l1, z1, PANEL)
                s.solid([(e - 0.03, l0, z0), (e - 0.03, l1, z0), (e - 0.03, l1, z1), (e - 0.03, l0, z1)],
                        [(e - 0.0, (l0 + l1) / 2 - 0.04, (z0 + z1) / 2 - 0.04), (e - 0.0, (l0 + l1) / 2 + 0.04, (z0 + z1) / 2 - 0.04),
                         (e - 0.0, (l0 + l1) / 2 + 0.04, (z0 + z1) / 2 + 0.04), (e - 0.0, (l0 + l1) / 2 - 0.04, (z0 + z1) / 2 + 0.04)], PANEL)
            g0, g1 = 0.68 * dtop, 0.92 * dtop
            s.box(e - 0.06, l0 + 0.05, g0, e - 0.02, l1 - 0.05, g1, "#2b2b30")
            for gy in range(4):
                for gz in range(4):
                    _ring(s, lambda u, v: (e - 0.015, u, v), l0 + 0.12 + gy * (l1 - l0 - 0.24) / 3, g0 + 0.05 + (gz + 0.5) * (g1 - g0 - 0.1) / 4, 0.045, "#a8a08a", 0.008, 6)
        if k < 2:
            c = a + dw + 0.21
            s.box(e - 0.12, c - 0.21, 0, e + 0.12, c + 0.21, dtop + 0.08, DEEP)
            _figure(s, e + 0.12, c, 1.05, dtop - 0.05, "+#ead2c0", width=0.3, depth=0.14)
    for jy in (m0 - strip, m1 + strip - 0.25):
        s.box(e - 0.12, jy, 0, e + 0.05, jy + 0.25, dtop, DEEP)
    s.box(e, m0 - strip, 0, e + 1.4, m1 + strip, 0.17, "#d3cbbf")
    s.box(e + 1.4, m0 - strip, 0, e + 2.4, m1 + strip, 0.085, "#d3cbbf")
    for ry in (mid - 1.3, mid + 1.3):  # green hand rails down the steps
        s.rod((e + 0.2, ry, 0.95), (e + 2.2, ry, 0.9), 0.025, "#6f9a87", sides=6)
        for rx in (e + 0.2, e + 2.2):
            s.rod((rx, ry, 0), (rx, ry, 0.95), 0.025, "#6f9a87", sides=6)


@generator("building", building="glendale-incarnation")
def inca_tower(s, width=4.4, depth=4.4, base=10.15, height=23.3, pier=1.4, steps=3, recess=0.45, grille=(3.0, 0.9), grid=(4, 8),
               upper=4.9, slits=(5.5, 6.3), cross=2.4):
    """The bell tower: a cream base block flush with the front up to `base`, then a shaft whose salmon corner piers
    step back `steps` times toward the top and rise past a two-layer parapet cap. Down the middle of each face runs a
    deep recess, cream below with slit windows and salmon at the top, holding a pierced grille (`grid` columns by
    rows of ringed crosses and square holes). A green fin rises from the middle of each face; a metal cross on top.
    """
    w, d, h = width, depth, height
    s.box(0, 0, 0, w, d, base, "wall")
    s.box(-0.03, -0.03, 0, w + 0.03, d + 0.03, 0.5, SALMON)
    s.box(-0.04, -0.04, base - 0.3, w + 0.04, d + 0.04, base, DEEP)
    s.box(recess, recess, base, w - recess, d - recess, h - 0.6, "wall")
    top = h - upper

    def face(place, length):
        def box(u0, u1, v0, v1, o0, o1, mat):
            pts = [place(u, v, o) for u in (u0, u1) for v in (v0, v1) for o in (o0, o1)]
            xs, ys, zs = zip(*pts)
            s.box(min(xs), min(ys), min(zs), max(xs), max(ys), max(zs), mat)
        for k in range(steps + 1):  # stepped corner piers: each step a little narrower and set back
            v0 = base + (h - base) * (0 if k == 0 else 0.55 + 0.15 * (k - 1))
            v1 = base + (h - base) * (0.55 + 0.15 * k) if k < steps else h
            cut = 0.12 * k
            for u0, u1 in ((cut, pier), (length - pier, length - cut)):
                box(u0, u1, v0, v1, -recess, -cut * 0.5, SALMON)
        c0, c1 = pier, length - pier
        box(c0, c1, base, top, -recess - 0.01, -recess, CREAM)
        box(c0, c1, top, h - 0.6, -recess - 0.01, -recess + 0.02, DEEP)
        g1 = h - 0.6 - grille[1]
        g0 = g1 - grille[0]
        box(c0 + 0.2, c1 - 0.2, g0, g1, -recess + 0.02, -recess + 0.04, "#3b2a22")
        _grille(s, lambda u, v: place(u, v, -recess + 0.07), c0 + 0.2, c1 - 0.2, g0, g1, *grid)
        box(c0 + 0.05, c1 - 0.05, g0 - 0.35, g0, -recess, -recess + 0.12, DEEP)          # sill band under the grille
        for v in slits:
            box(length / 2 - 0.1, length / 2 + 0.1, base + v, base + v + 0.7, -recess + 0.01, -recess + 0.03, "glass")
        box(c0, c1, h - 0.6, h - 0.3, -recess, 0.04, CREAM)                             # cap: cream band, salmon slab
        box(c0 - 0.1, c1 + 0.1, h - 0.3, h, -recess, 0.1, DEEP)
        box(length / 2 - 0.16, length / 2 + 0.16, h - 1.4, h + 0.45, -recess + 0.05, 0.06, GREEN)
        for k in range(int((h - base) / 0.85)):
            v = base + 0.85 * (k + 1)
            for u0, u1 in ((0.1, pier), (length - pier, length - 0.1)):
                box(u0, u1, v - 0.012, v + 0.012, 0, 0.006, "#b8a08e")
    face(lambda u, v, o: (w + o, u, v), d)
    face(lambda u, v, o: (-o, d - u, v), d)
    face(lambda u, v, o: (w - u, d + o, v), w)
    face(lambda u, v, o: (u, -o, v), w)
    c = w / 2
    s.lathe(c, d / 2, [(0.2, 0), (0.2, 0.15), (0.12, 0.2), (0.18, 0.35), (0.06, 0.45), (0.05, 0.6)], "#8d8a84", sides=10, z=h)
    s.box(c - 0.05, d / 2 - 0.05, h + 0.6, c + 0.05, d / 2 + 0.05, h + 0.6 + cross, "#8d8a84")
    s.box(c - 0.05, d / 2 - 0.55, h + 0.6 + cross * 0.66, c + 0.05, d / 2 + 0.55, h + 0.6 + cross * 0.73, "#8d8a84")


@generator("building", building="glendale-incarnation")
def inca_block(s, length, width, height, parapet=0.0, cap=0.3, base=0.45, gable=0.0, hollow=False, thickness=0.35,
               ceiling=None, openings=None, lining="#e9dfcf", emblem=None, walls="SNEW"):
    """A low stucco block with a salmon cap and base: the aisle ends, transepts, sacristies and the block by the tower.

    `parapet` raises the walls above the flat roof; `gable` lifts the middle of the south and north parapets into a
    shallow gable. `openings` is {"S"|"N"|"E"|"W": [{"kind": "window"|"door"|"open", "at", "sill", "head", "width"}]}.
    With `hollow` the walls have `thickness` and a flat ceiling at `ceiling` (no floor; the church floor runs under it),
    and the "open" openings are wide passages into the church. `emblem` [side, at, z] puts the carved papal cross and
    keys panel on a face. `walls` lists the sides that have a wall; leave out a side that opens onto the church.
    """
    L, W, H = length, width, height
    top = H + parapet
    t = thickness if hollow else None
    sides = {"S": (0, L, lambda u, o, v: (u, -o, v)), "N": (0, L, lambda u, o, v: (L - u, W + o, v)),
             "W": (0, W, lambda u, o, v: (-o, W - u, v)), "E": (0, W, lambda u, o, v: (L + o, u, v))}
    ops = openings or {}

    def box(place, u0, u1, o0, o1, v0, v1, mat):
        pts = [place(u, o, v) for u in (u0, u1) for o in (o0, o1) for v in (v0, v1)]
        xs, ys, zs = zip(*pts)
        s.box(min(xs), min(ys), min(zs), max(xs), max(ys), max(zs), mat)
    if not hollow:
        s.box(0, 0, 0, L, W, H, "wall")
    for side, (_, n, place) in sides.items():
        if side not in walls:
            continue
        holes = sorted(ops.get(side, []), key=lambda o: o["at"])
        th = t or 0.0
        if hollow:  # the wall itself, cut around its openings
            cuts = [(o["at"] - o["width"] / 2, o["at"] + o["width"] / 2, o["sill"], o["head"]) for o in holes]
            u = 0.0
            for a, b, z0, z1 in cuts:
                box(place, u, a, -th, 0, 0, top, "wall")
                box(place, a, b, -th, 0, 0, z0, "wall") if z0 > 0 else None
                box(place, a, b, -th, 0, z1, top, "wall")
                u = b
            box(place, u, n, -th, 0, 0, top, "wall")
        elif parapet:
            box(place, 0, n, -0.3, 0, H, top, "wall")
        g = gable if side in ("S", "N") else 0
        if g:
            p = [(n * 0.3, top), (n * 0.7, top), (n * 0.5, top + g)]
            pts = [place(u, 0.0, v) for u, v in p]
            back = [place(u, -0.3, v) for u, v in p]
            s.solid(pts, back, "wall")
        box(place, -0.02, n + 0.02, 0.0, 0.05, top - cap, top, SALMON)
        box(place, -0.02, n + 0.02, 0.0, 0.03, 0, base, SALMON)
        for o in holes:
            a, b = o["at"] - o["width"] / 2, o["at"] + o["width"] / 2
            if o["kind"] == "window":
                box(place, a, b, -(th or 0.12) + 0.05, -(th or 0.12) + 0.09, o["sill"], o["head"], "glass")
                box(place, a - 0.08, b + 0.08, 0.0, 0.04, o["sill"] - 0.1, o["sill"], DEEP)
                if hollow:
                    box(place, a, b, -th - 0.01, -th, o["sill"], o["head"], "~#c9d6f0")
            elif o["kind"] == "door":
                box(place, a, b, -(th or 0.15), -(th or 0.15) + 0.06, 0, o["head"], WOOD)
                box(place, a - 0.15, b + 0.15, 0.0, 0.05, 0, o["head"] + 0.2, DEEP)
    if hollow and ceiling:
        s.box(t, t, ceiling, L - t, W - t, ceiling + 0.08, lining)
    if emblem:
        side, at, z = emblem
        place = sides[side][2]
        box(place, at - 0.35, at + 0.35, 0.0, 0.04, z - 0.55, z + 0.55, DEEP)
        box(place, at - 0.03, at + 0.03, 0.04, 0.08, z - 0.45, z + 0.4, "+#a86a52")
        for dz, half in ((0.25, 0.2), (0.1, 0.28)):
            box(place, at - half, at + half, 0.04, 0.08, z + dz - 0.025, z + dz + 0.025, "+#a86a52")
        for side_u in (-1, 1):
            s.rod(place(at - side_u * 0.25, 0.06, z - 0.05), place(at + side_u * 0.25, 0.06, z - 0.45), 0.02, "+#a86a52", sides=4)


@generator("building", building="glendale-incarnation")
def inca_clerestory(s, length, height, side="S", thickness=0.4, piers=(), pairs=(), sill=6.2, head=8.6, light=0.42, gap=0.42,
                    arcade=4.3, pier_width=0.6, coping=0.22, frames=0.12, lining="#e9dfcf", tiles=5, ledge=True, inner_y=None):
    """One long side wall of the tall hull. Above the aisle roof it is a clerestory with `pairs` of narrow windows (centers
    along x) in salmon frames under a thin coping; below `arcade` it opens into the aisle between square piers at `piers`.
    Inside, a salmon pilaster strip with green diamond tiles runs up the wall over each pier, and a ledge with a lit cove
    runs along the top of the arcade. `side` "S" draws a south wall (outside at y = 0), "N" a north one (outside at y = 0,
    facing north, the inside toward -y).
    """
    out = -1 if side == "S" else 1                  # outward direction in y
    yi = thickness if side == "S" else -thickness  # the inside face; the outside face is at y = 0

    def wbox(x0, x1, o0, o1, z0, z1, mat):          # o: distance outward from the inside face (negative: into the church)
        y0, y1 = sorted((yi + out * o0, yi + out * o1))
        s.box(x0, y0, z0, x1, y1, z1, mat)
    T = thickness
    # the wall above the arcade, cut by the window pairs
    cuts = []
    for c in pairs:
        for k in (-1, 1):
            cx = c + k * (light + gap) / 2
            cuts.append((cx - light / 2, cx + light / 2))
    cuts.sort()
    x = 0.0
    for a, b in cuts:
        wbox(x, a, 0, T, arcade, height, "wall")
        wbox(a, b, 0, T, arcade, sill, "wall")
        wbox(a, b, 0, T, head, height, "wall")
        wbox(a, b, T * 0.45, T * 0.55, sill, head, "glass")
        wbox(a, b, T * 0.42, T * 0.45, sill, head, "~#6f86c8")
        x = b
    wbox(x, length, 0, T, arcade, height, "wall")
    for c in pairs:  # salmon frame around each pair, outside
        half = light + gap / 2 + frames
        wbox(c - half, c + half, T, T + 0.04, sill - frames, sill, DEEP)
        wbox(c - half, c + half, T, T + 0.04, head, head + frames, DEEP)
        for ex in (c - half, c - frames / 2 + 0.0, c + half - frames):
            wbox(ex, ex + frames, T, T + 0.04, sill, head, DEEP)
    wbox(-0.05, length + 0.05, T - 0.05, T + 0.08, height - coping, height, "wall")      # coping
    # the arcade: piers carry the wall
    for p in piers:
        wbox(p - pier_width / 2, p + pier_width / 2, -0.1, T, 0, arcade, "wall")
        for k in range(3):  # painted stems on the piers' nave face
            z0 = 0.6 + k * 1.15
            wbox(p - 0.03, p + 0.03, -0.115, -0.1, z0, z0 + 0.9, "#3f6f6a")
            for dz, w in ((0.85, 0.16), (0.5, 0.1)):
                wbox(p - w, p + w, -0.115, -0.1, z0 + dz, z0 + dz + 0.03, "#3f6f6a")
        wbox(p - 0.25, p + 0.25, -0.12, -0.1, arcade - 0.65, arcade - 0.15, "#3f6f6a")
    if ledge:  # ledge with a lit cove along the top of the arcade, inside
        wbox(0, length, -0.35, 0.0, arcade, arcade + 0.18, lining)
        wbox(0, length, -0.33, -0.3, arcade + 0.18, arcade + 0.38, lining)
        wbox(0, length, -0.28, -0.05, arcade + 0.19, arcade + 0.21, "~#ffe3b0")
    for p in piers:  # pilaster strips with green diamond tiles up the clerestory, under each ceiling beam
        wbox(p - 0.28, p + 0.28, -0.12, 0.0, arcade + 0.38, height - 0.5, DEEP)
        for k in range(tiles):
            z = arcade + 1.0 + k * (height - arcade - 2.0) / max(tiles - 1, 1)
            wbox(p - 0.09, p + 0.09, -0.15, -0.12, z - 0.09, z + 0.09, GREEN)
    wbox(0, length, -0.01, 0.0, arcade + 0.38, height, lining)   # the inner face, in the plaster tone


@generator("building", building="glendale-incarnation", main=("wood",))
def inca_ceiling(s, length, width, wall_top, crown, flat, beams=(), beam=0.42, rib=0.11, coffers=(4, 3), panel="#efe9dc"):
    """A canted coffered ceiling: a flat middle `flat` wide at `crown` and two sloping sides down to `wall_top`, crossed by
    deep timber beams at `beams` (x positions; the ends are added) and a grid of lighter ribs with pale panels between.
    `coffers` is [panels along each bay, panels across each slope]. Drawn along +x from the position, across +y."""
    side = (width - flat) / 2
    sec = [(0, wall_top), (side, crown), (side + flat, crown), (width, wall_top)]
    for (y0, z0), (y1, z1) in zip(sec, sec[1:]):
        s.solid([(0, y0, z0), (length, y0, z0), (length, y1, z1), (0, y1, z1)],
                [(0, y0, z0 + 0.06), (length, y0, z0 + 0.06), (length, y1, z1 + 0.06), (0, y1, z1 + 0.06)], panel)
    xs = sorted(set([0.0, length] + [b for b in beams if 0 < b < length]))
    for x in xs:
        x = min(max(x, beam / 2), length - beam / 2)
        for (y0, z0), (y1, z1) in zip(sec, sec[1:]):
            s.solid([(x - beam / 2, y0, z0 - beam), (x + beam / 2, y0, z0 - beam), (x + beam / 2, y1, z1 - beam), (x - beam / 2, y1, z1 - beam)],
                    [(x - beam / 2, y0, z0), (x + beam / 2, y0, z0), (x + beam / 2, y1, z1), (x - beam / 2, y1, z1)], "wood")
        for y in (0, width - 0.45):  # brackets where the beams meet the walls
            s.box(x - beam / 2 - 0.04, y, wall_top - 1.2, x + beam / 2 + 0.04, y + 0.45, wall_top - beam + 0.02, "wood")
    na, nb = coffers
    lines = [side * k / nb for k in range(1, nb)] + [side + flat * k / max(round(nb * flat / side), 1) for k in range(0, max(round(nb * flat / side), 1) + 1)] + [side + flat + side * k / nb for k in range(1, nb)]

    def z_at(y):
        if y <= side:
            return wall_top + (crown - wall_top) * y / side
        if y >= side + flat:
            return wall_top + (crown - wall_top) * (width - y) / side
        return crown
    for y in lines:
        z = z_at(y)
        s.box(0, y - rib / 2, z - rib * 1.5, length, y + rib / 2, z, "wood")
    for x0, x1 in zip(xs, xs[1:]):
        for i in range(1, na):
            x = x0 + (x1 - x0) * i / na
            for (y0, z0), (y1, z1) in zip(sec, sec[1:]):
                s.solid([(x - rib / 2, y0, z0 - rib * 1.5), (x + rib / 2, y0, z0 - rib * 1.5), (x + rib / 2, y1, z1 - rib * 1.5), (x - rib / 2, y1, z1 - rib * 1.5)],
                        [(x - rib / 2, y0, z0), (x + rib / 2, y0, z0), (x + rib / 2, y1, z1), (x - rib / 2, y1, z1)], "wood")


@generator("building", building="glendale-incarnation", main=("metal",))
def inca_lanterns(s, at, top, bottom, bowls=3, reach=0.55, light="~#ffe6b8"):
    """The nave pendants: a long rod, a slender stepped spire of open ironwork with a glowing core, and shallow glass
    bowls on curved arms at the bottom. `at` is [[x, y], ...]; `top` the ceiling height, `bottom` the bowls."""
    for x, y in at:
        sp0, sp1 = bottom + 0.6, bottom + 3.6
        s.rod((x, y, sp1), (x, y, top), 0.02, IRON, sides=6)
        for z0, z1, r in ((sp0, sp0 + 1.3, 0.24), (sp0 + 1.3, sp0 + 2.3, 0.17), (sp0 + 2.3, sp1, 0.08)):
            for dx, dy in ((-r, -r), (r, -r), (r, r), (-r, r)):
                s.rod((x + dx, y + dy, z0), (x + dx * 0.75, y + dy * 0.75, z1), 0.02, IRON, sides=4)
            s.box(x - r, y - r, z0, x + r, y + r, z0 + 0.04, IRON)
            for k in range(3):  # little arches of the open ironwork
                zz = z0 + (z1 - z0) * (k + 0.5) / 3
                s.box(x - r * 0.9, y - r * 0.9, zz, x + r * 0.9, y + r * 0.9, zz + 0.015, IRON)
        s.tube(x, y, sp0 + 0.2, sp0 + 1.0, 0.1, light, sides=8)
        s.rod((x, y, bottom), (x, y, sp0), 0.03, IRON, sides=6)
        for i in range(bowls):
            a = 2 * math.pi * i / bowls + math.pi / 6
            bx, by = x + reach * math.cos(a), y + reach * math.sin(a)
            s.rod((x, y, bottom + 0.4), (bx, by, bottom + 0.15), 0.015, IRON, sides=4)
            s.lathe(bx, by, [(0.0, 0.0), (0.12, 0.02), (0.24, 0.12), (0.25, 0.15), (0.0, 0.15)], light, sides=14, z=bottom)


@generator("building", building="glendale-incarnation")
def inca_reredos(s, width=4.4, height=8.2, niche=(2.6, 6.6), panel=(1.25, 4.6), cross=3.0, star=0.9, steps=3, platform=(10.2, 12.6, 0.5), walls=5.9):
    """The sanctuary's east-facing end wall: a tall white niche with a faceted canopy and angled shoulders, a gold mosaic
    panel in a marble frame with a large crucifix, gold drapery either side, a carved star above, marble bands along the
    dado, and the raised sanctuary floor (`platform` [depth, width, height]) with `steps` steps down to the nave.
    Drawn on the wall at x = 0, centered on y = 0, facing +x."""
    nw, nh = niche
    pw, ph = panel
    s.box(0, -width / 2, 0, 0.1, width / 2, height, "+#f1ebe0")
    s.box(0.1, -nw / 2 - 0.25, 0, 0.3, -nw / 2, nh, DEEP)
    s.box(0.1, nw / 2, 0, 0.3, nw / 2 + 0.25, nh, DEEP)
    shoulder = [(-nw / 2 - 0.25, nh), (nw / 2 + 0.25, nh), (nw / 2 + 0.25 - 0.5, nh + 0.5), (0.0, nh + 0.9), (-nw / 2 - 0.25 + 0.5, nh + 0.5)]
    s.solid([(0.1, y, z) for y, z in shoulder], [(0.3, y, z) for y, z in shoulder], DEEP)
    for k in range(4):  # the faceted canopy: chevron ribs in the niche's top
        z = nh - 0.4 - k * 0.55
        s.rod((0.12, -nw / 2, z + 0.5), (0.25, 0, z), 0.02, "#d9d0c2", sides=4)
        s.rod((0.12, nw / 2, z + 0.5), (0.25, 0, z), 0.02, "#d9d0c2", sides=4)
    s.box(0.12, -pw / 2 - 0.3, platform[2] + 0.9, 0.22, pw / 2 + 0.3, platform[2] + 0.9 + ph + 0.3, "#8a5a3c")   # marble frame
    s.box(0.22, -pw / 2, platform[2] + 1.05, 0.25, pw / 2, platform[2] + 0.9 + ph + 0.15, "~#c99a3a")             # gold mosaic
    cz = platform[2] + 1.5
    s.box(0.28, -0.07, cz, 0.36, 0.07, cz + cross, "#2a1d16")
    s.box(0.28, -0.75, cz + cross * 0.75, 0.36, 0.75, cz + cross * 0.75 + 0.14, "#2a1d16")
    _figure(s, 0.36, 0.0, cz + 0.6, cz + cross * 0.75 + 0.3, "#b08a6a", width=0.3, depth=0.12)
    for side in (-1, 1):  # gold drapery panels, gathered in folds
        y0 = side * (pw / 2 + 0.45)
        for k in range(6):
            yy = y0 + side * k * 0.13
            s.box(0.14, min(yy, yy + side * 0.1), platform[2] + 0.4, 0.2 + 0.04 * (k % 2), max(yy, yy + side * 0.1), nh - 0.3, "+#d8c48f")
    sz = nh + 1.2
    s.box(0.1, -star, sz - star * 0.6, 0.16, star, sz + star * 0.6, DEEP)
    for a in (0, 60, 120):
        r = math.radians(a)
        s.rod((0.18, -star * 0.7 * math.cos(r), sz - star * 0.7 * math.sin(r)), (0.18, star * 0.7 * math.cos(r), sz + star * 0.7 * math.sin(r)), 0.04, CREAM, sides=4)
    depth, pwid, ph0 = platform
    for k in range(steps):  # the raised floor and its steps
        s.box(0, -pwid / 2, 0, depth + (steps - k) * 0.35, pwid / 2, ph0 * (k + 1) / steps, "#e6dccd")
    for z in (0.95, 1.35, 1.75, 2.15):  # brown marble bands along the side walls, `walls` either side of the middle
        for side in (-1, 1):
            y0, y1 = sorted((side * walls, side * (walls - 0.02)))
            s.box(0.1, y0, ph0 + z, depth, y1, ph0 + z + 0.12, "#7a5038")
