"""Generators only Incarnation Church, Glendale (1951-52, Gene Verge Sr.) uses.

Its Moderne front, stepped tower, canted coffered ceiling and pendant lanterns have no shared generator.
All are drawn with x running east and y north from the component's position.
"""
import math

from ..generators import generator, arc


def _lancets(s, x, y0, width, sill, head, count, gap, depth, mat="glass", frame="+#c98b6f"):
    """Tall flat-topped windows side by side on a wall facing east (+x), with salmon mullions."""
    w = (width - gap * (count - 1)) / count
    for i in range(count):
        a = y0 + i * (w + gap)
        s.box(x - depth, a, sill, x - depth + 0.04, a + w, head, mat)
        for k in range(1, 6):  # leading bars
            z = sill + (head - sill) * k / 6
            s.box(x - depth + 0.04, a, z - 0.015, x - depth + 0.06, a + w, z + 0.015, "#3a3a44")
        if i < count - 1:
            s.box(x - depth, a + w, sill, x, a + w + gap, head, frame)
    s.box(x - depth, y0 - 0.08, sill - 0.12, x + 0.02, y0 + width + 0.08, sill, frame)


def _grille(s, place, u0, u1, v0, v1, cols, rows, mat="#7a4f3c"):
    """A pierced screen of rings and crossing bars. `place(u, v)` turns face coordinates into a point."""
    du, dv = (u1 - u0) / cols, (v1 - v0) / rows
    r = min(du, dv) * 0.42
    for i in range(cols + 1):
        s.rod(place(u0 + i * du, v0), place(u0 + i * du, v1), 0.03, mat, sides=4)
    for j in range(rows + 1):
        s.rod(place(u0, v0 + j * dv), place(u1, v0 + j * dv), 0.03, mat, sides=4)
    for i in range(cols):
        for j in range(rows):
            cu, cv = u0 + (i + 0.5) * du, v0 + (j + 0.5) * dv
            ring = [place(cu + r * math.cos(t), cv + r * math.sin(t)) for t in (2 * math.pi * k / 10 for k in range(11))]
            for a, b in zip(ring, ring[1:]):
                s.rod(a, b, 0.022, mat, sides=4)


SALMON, DEEP, CREAM, GREEN = "+#d29d86", "+#c4876c", "+#ede2d4", "#6f9a87"


def _ybox(s, x0, x1, y0, y1, z0, z1, mat):
    s.box(min(x0, x1), min(y0, y1), z0, max(x0, x1), max(y0, y1), z1, mat)


@generator("building", building="glendale-incarnation")
def inca_front(s, depth=4.2, low_width=3.5, low=5.2, pylon=3.4, strip=0.5, bay=6.3, height=12.0, apex=13.4, recess=1.4,
               window=(4.63, 9.88, 3.2), band=(2.08, 2.82, 4.17), base=10.15, base_width=3.22, hood=10.27, relief=(8.7, 9.96), small=(1.08, 1.9)):
    """The Brand Boulevard front, from the 2014 straight-on photo and the 2010 and Christmas 2014 close views.

    South to north: a low block, a pylon (an outer pier and a stepped inner strip), the deep middle bay under a hood
    and low gable, the other pylon, and the tower's base block. `depth` is how far the front block reaches back
    (west) from its east face; `band` gives the tops of the doors, the rosette frieze and the inscription panel.
    """
    e = depth
    y0 = 0.0
    # -- low south block, with a salmon cap and base, a slit window, and the crossed keys high on its south face
    s.box(0, y0, 0, e - 0.2, y0 + low_width, low, "wall")
    s.box(-0.02, y0 - 0.04, low - 0.3, e - 0.16, y0 + low_width, low, SALMON)
    s.box(0, y0 - 0.03, 0, e - 0.17, y0 + low_width, 0.45, SALMON)
    s.box(e - 0.22, y0 + 1.6, 1.3, e - 0.18, y0 + 1.95, 3.6, "glass")
    # -- the two pylons
    py = [(y0 + low_width, y0 + low_width + pylon, 1), (y0 + low_width + pylon + bay, y0 + low_width + 2 * pylon + bay, -1)]
    for a, b, side in py:
        outer = (a, b - strip) if side == 1 else (a + strip, b)
        inner = (b - strip, b) if side == 1 else (a, a + strip)
        s.box(0, outer[0], 0, e, outer[1], height, "wall")                     # outer pier
        s.box(0, inner[0], 0, e - 0.25, inner[1], height, "wall")              # inner strip, stepped back
        s.box(e - 0.02, outer[0] - 0.08, height - 0.22, e + 0.1, outer[1] + 0.08, height, "wall")  # thin cap slab
        s.box(e, outer[0], height - 0.62, e + 0.01, outer[1], height - 0.58, "#b9a796")  # score line under it
        c = (outer[0] + outer[1]) / 2
        r0, r1 = relief
        s.box(e - 0.12, c - 0.83, r0, e + 0.01, c + 0.83, r1, DEEP)             # sunk relief panel
        for k in range(6):                                                      # standing robed figures in it
            fy = c - 0.65 + k * 0.26
            h0, h1 = r0 + 0.06, r1 - 0.3
            s.solid([(e - 0.12, fy - 0.1, h0), (e - 0.12, fy + 0.1, h0), (e - 0.12, fy + 0.07, h1), (e - 0.12, fy - 0.07, h1)],
                    [(e + 0.0, fy - 0.08, h0), (e + 0.0, fy + 0.08, h0), (e + 0.0, fy + 0.05, h1), (e + 0.0, fy - 0.05, h1)], "+#e8c9b6")
            s.tube(e - 0.06, fy, h1, h1 + 0.22, 0.06, "+#e8c9b6", sides=8)
        s.box(e, outer[0], 0, e + 0.03, outer[1], 0.5, SALMON)                 # base band
        wy = c + (0.6 if side == 1 else -0.6)
        s.box(e - 0.1, wy - 0.13, small[0], e + 0.005, wy + 0.13, small[1], "glass")  # small low window
    m0, m1 = y0 + low_width + pylon, y0 + low_width + pylon + bay
    mid = (m0 + m1) / 2
    w = e - recess                                                              # face of the window wall
    # -- the deep middle bay
    s.box(w - 0.5, m0, 0, w, m1, height, "wall")
    s.box(w, m0, band[2], e - 0.25, m0 + 0.01, height, DEEP)                    # salmon sides of the recess
    s.box(w, m1 - 0.01, band[2], e - 0.25, m1, height, DEEP)
    sill, head, ww = window
    for a0, a1, b0, b1 in ((m0, mid - ww / 2 - 0.3, sill - 0.05, hood), (mid + ww / 2 + 0.3, m1, sill - 0.05, hood), (mid - ww / 2 - 0.3, mid + ww / 2 + 0.3, head + 0.12, hood)):
        s.box(w, a0, b0, w + 0.02, a1, b1, SALMON)                             # salmon field around the window
    lw = (ww - 2 * 0.28) / 3
    for i in range(3):                                                         # three lancets, deep in the wall
        ly = mid - ww / 2 + i * (lw + 0.28)
        s.box(w - 0.18, ly, sill, w - 0.14, ly + lw, head, "#2b3555")
        s.box(w - 0.55, ly, sill, w - 0.5, ly + lw, head, "~#5a6fb8")            # its glow from inside
        for k in range(1, 9):
            z = sill + (head - sill) * k / 9
            s.box(w - 0.14, ly, z - 0.02, w - 0.12, ly + lw, z + 0.02, "#16161c")
        s.box(w - 0.14, ly + lw / 2 - 0.02, sill, w - 0.12, ly + lw / 2 + 0.02, head, "#16161c")
        for k in range(4):  # patches of colored glass, as in the photos
            z = sill + 0.4 + k * (head - sill - 0.8) / 3
            s.box(w - 0.14, ly + 0.08, z - 0.25, w - 0.13, ly + lw - 0.08, z + 0.25, ("#7d3b3b", "#3e5f8a", "#8a6a3a", "#3e6b55")[(i + k) % 4])
        if i < 2:
            s.box(w - 0.18, ly + lw, sill, w + 0.12, ly + lw + 0.28, head, DEEP)  # thick salmon mullions
    for yy0, yy1 in ((mid - ww / 2 - 0.3, mid - ww / 2), (mid + ww / 2, mid + ww / 2 + 0.3)):
        s.box(w - 0.18, yy0, sill, w + 0.12, yy1, head, DEEP)                    # window jambs
    s.box(w - 0.18, mid - ww / 2 - 0.3, head, w + 0.12, mid + ww / 2 + 0.3, head + 0.12, DEEP)
    s.box(w - 0.05, mid - ww / 2 - 0.45, sill - 0.12, w + 0.22, mid + ww / 2 + 0.45, sill, SALMON)  # sill ledge
    for side in (-1, 1):                                                        # carved square tiles, six a side
        ty = mid + side * (ww / 2 + 0.72)
        for k in range(6):
            z = sill + 0.45 + k * (head - sill - 0.9) / 5
            s.box(w + 0.02, ty - 0.21, z - 0.21, w + 0.07, ty + 0.21, z + 0.21, DEEP)
            s.box(w + 0.07, ty - 0.13, z - 0.04, w + 0.1, ty + 0.13, z + 0.04, "+#a86a52")
            s.box(w + 0.07, ty - 0.04, z - 0.13, w + 0.1, ty + 0.04, z + 0.13, "+#a86a52")
    # -- hood and low gable over the bay, flush with the pylons
    s.box(w, m0 - strip, hood, e, m1 + strip, height, SALMON)                  # hood face
    for k in range(3):                                                          # downlights in its soffit
        s.box(w + 0.3 + k * 0.35, mid - 0.15, 10.44, w + 0.5 + k * 0.35, mid + 0.15, hood, "~#ffe7bd")
    gable = [(m0 - strip - 0.15, height), (m1 + strip + 0.15, height), (mid + 0.9, apex), (mid - 0.9, apex)]
    s.solid([(w, y, z) for y, z in gable], [(e, y, z) for y, z in gable], SALMON)
    s.box(e - 0.3, mid - 0.25, apex, e, mid + 0.25, apex + 0.3, "#8d8a84")         # cross on a small block
    s.box(e - 0.22, mid - 0.07, apex + 0.3, e - 0.08, mid + 0.07, apex + 1.5, "#8d8a84")
    s.box(e - 0.22, mid - 0.4, apex + 0.95, e - 0.08, mid + 0.4, apex + 1.1, "#8d8a84")
    # -- entrance band: inscription panel (sloped cap, green tiles), rosette frieze, posts with saints, doors
    dtop, ftop, itop = band
    s.box(w, m0 - strip, ftop, e + 0.3, m1 + strip, itop, CREAM)
    s.solid([(e + 0.3, m0 - strip, itop), (e + 0.3, m1 + strip, itop), (w, m1 + strip, itop), (w, m0 - strip, itop)],
            [(e + 0.12, m0 - strip, itop + 0.18), (e + 0.12, m1 + strip, itop + 0.18), (w, m1 + strip, itop + 0.18), (w, m0 - strip, itop + 0.18)], CREAM)
    for ly, lz in ((0.33, 0.72), (0.33, 0.35)):                                # two lines of lettering
        s.box(e + 0.3, mid - 2.1, ftop + lz - 0.07, e + 0.315, mid + 2.1, ftop + lz + 0.07, "#5e5a52")
    for ty in (m0 - strip + 0.45, m1 + strip - 0.45):
        s.box(e + 0.3, ty - 0.18, ftop + 0.36, e + 0.33, ty + 0.18, ftop + 0.72, GREEN)
    s.box(w, m0 - strip, dtop, e + 0.18, m1 + strip, ftop, DEEP)               # frieze
    n = 13
    for k in range(n):
        cy = m0 - strip + 0.3 + (k + 0.5) * (m1 - m0 + 2 * strip - 0.6) / n
        s.box(e + 0.18, cy - 0.24, dtop + 0.14, e + 0.21, cy + 0.24, ftop - 0.14, SALMON)
        ring = [(cy + 0.18 * math.cos(t), dtop + (ftop - dtop) / 2 + 0.18 * math.sin(t)) for t in (2 * math.pi * i / 12 for i in range(13))]
        for (ya, za), (yb, zb) in zip(ring, ring[1:]):
            s.rod((e + 0.22, ya, za), (e + 0.22, yb, zb), 0.025, "+#a86a52", sides=4)
        s.box(e + 0.21, cy - 0.05, dtop + (ftop - dtop) / 2 - 0.05, e + 0.25, cy + 0.05, dtop + (ftop - dtop) / 2 + 0.05, GREEN)
    span = m1 - m0 + 2 * strip - 0.5
    dw = (span - 2 * 0.42) / 3
    for k in range(3):
        a = m0 - strip + 0.25 + k * (dw + 0.42)
        s.box(e - 0.12, a, 0, e - 0.06, a + dw, dtop, "#6b4426")
        s.box(e - 0.06, a + dw / 2 - 0.02, 0, e - 0.02, a + dw / 2 + 0.02, dtop, "#3a2616")
        for l0, l1 in ((a + 0.1, a + dw / 2 - 0.1), (a + dw / 2 + 0.1, a + dw - 0.1)):
            for z0, z1 in ((0.08 * dtop, 0.4 * dtop), (0.46 * dtop, 0.66 * dtop)):
                s.box(e - 0.06, l0, z0, e - 0.03, l1, z1, "#5a3820")
            g0, g1 = 0.71 * dtop, 0.95 * dtop
            s.box(e - 0.06, l0 + 0.05, g0, e - 0.02, l1 - 0.05, g1, "#2b2b30")      # round-pane grille
            for gy in range(3):
                for gz in range(3):
                    cy, cz = l0 + 0.12 + gy * (l1 - l0 - 0.24) / 2, g0 + (gz + 0.5) * (g1 - g0) / 3
                    s.box(e - 0.02, cy - 0.06, cz - 0.06, e - 0.0, cy + 0.06, cz + 0.06, "#8a7a5a")
        if k < 2:
            c = a + dw + 0.21
            s.box(e - 0.12, c - 0.21, 0, e + 0.12, c + 0.21, dtop, DEEP)        # post
            s.box(e + 0.12, c - 0.13, 0.45 * dtop, e + 0.3, c + 0.13, 0.9 * dtop, SALMON)     # saint
            s.box(e + 0.12, c - 0.09, 0.9 * dtop, e + 0.28, c + 0.09, 0.98 * dtop, SALMON)
    for jy in (m0 - strip, m1 + strip - 0.25):
        s.box(e - 0.12, jy, 0, e + 0.05, jy + 0.25, dtop, DEEP)
    s.box(e, m0 - strip, 0, e + 1.6, m1 + strip, 0.16, "#d3cbbf")              # steps
    s.box(e + 1.6, m0 - strip, 0, e + 2.6, m1 + strip, 0.08, "#d3cbbf")
    # -- the tower's base block (cream), flush with the front, with a salmon base
    ty0 = m1 + pylon
    s.box(0, ty0, 0, e, ty0 + base_width, base, "wall")
    s.box(e, ty0, 0, e + 0.03, ty0 + base_width, 0.5, SALMON)
    s.box(e - 0.08, ty0 + base_width / 2 - 0.12, 6.0, e + 0.005, ty0 + base_width / 2 + 0.12, 6.8, "glass")


@generator("building", building="glendale-incarnation")
def inca_tower(s, width=4.4, depth=4.4, base=10.15, height=23.5, pier=1.45, step=0.25, recess=0.4, grille=(2.3, 1.2), upper=4.7, cross=2.0):
    """The Moderne bell tower shaft, from the 2010 and 2014 photos: salmon corner piers with a stepped outer corner,
    a deep recess down the middle of each face (cream below with a slit window, darker salmon at the top with a
    pierced grille of rings), piers rising past a low parapet, a green fin at the middle of each face, and a cross.

    `grille` is [height of the grille, its gap below the parapet]. The shaft stands on the base block at `base`.
    """
    w, d, h = width, depth, height
    z0 = base - 0.3
    upper = h - upper
    # core inside the recesses
    s.box(recess, recess, z0, w - recess, d - recess, h - 0.4, "wall")

    def face(place, length):
        """Draw one face's piers, recess and details. place(u, v, depth_out) -> point; u along the face, v up."""
        def box(u0, u1, v0, v1, o0, o1, mat):
            pts = [place(u, v, o) for u in (u0, u1) for v in (v0, v1) for o in (o0, o1)]
            xs, ys, zs = zip(*pts)
            s.box(min(xs), min(ys), min(zs), max(xs), max(ys), max(zs), mat)
        for u0, u1 in ((0, pier), (length - pier, length)):                     # piers with a stepped outer corner
            outer = u0 == 0
            box(u0 + (step if outer else 0), u1 - (0 if outer else step), z0, h, -recess, 0, SALMON)
            box(u0 + (0 if outer else pier - step), u0 + (step if outer else pier), z0, h - 0.25, -recess, -0.25, SALMON)
        c0, c1 = pier, length - pier
        box(c0, c1, z0, upper, -recess - 0.01, -recess, CREAM)                   # lower recess, cream
        box(c0, c1, upper, h - 0.4, -recess - 0.01, -recess + 0.02, DEEP)        # upper recess, salmon
        g1 = h - 0.4 - grille[1]
        g0 = g1 - grille[0]
        box(c0 + 0.3, c1 - 0.3, g0, g1, -recess + 0.02, -recess + 0.04, "#3b2a22")
        _grille(s, lambda u, v: place(u, v, -recess + 0.06), c0 + 0.3, c1 - 0.3, g0, g1, 4, 6)
        box(length / 2 - 0.12, length / 2 + 0.12, z0 + 5.0, z0 + 6.0, -recess + 0.01, -recess + 0.03, "glass")  # slit window
        box(c0, c1, h - 0.55, h - 0.4, -recess, 0.02, DEEP)                       # parapet cap between the piers
        box(length / 2 - 0.13, length / 2 + 0.13, h - 1.5, h + 0.35, -recess + 0.05, 0.25, GREEN)  # fin
        for k in range(int((h - z0) / 0.9)):                                     # block joints on the piers
            v = z0 + 0.9 * (k + 1)
            for u0, u1 in ((step, pier), (length - pier, length - step)):
                box(u0, u1, v - 0.015, v + 0.015, 0, 0.006, "#b07a62")
    face(lambda u, v, o: (w + o, u, v), d)            # east
    face(lambda u, v, o: (-o, d - u, v), d)           # west
    face(lambda u, v, o: (w - u, d + o, v), w)        # north
    face(lambda u, v, o: (u, -o, v), w)               # south
    s.box(-0.05, -0.05, z0, w + 0.05, d + 0.05, z0 + 0.25, DEEP)               # belt where the shaft leaves the base
    c = w / 2
    s.tube(c, d / 2, h - 0.4, h + 0.2, 0.14, "#8d8a84", sides=8)
    s.box(c - 0.05, d / 2 - 0.05, h + 0.2, c + 0.05, d / 2 + 0.05, h + 0.2 + cross, "#8d8a84")
    s.box(c - 0.05, d / 2 - 0.45, h + 0.2 + cross * 0.64, c + 0.05, d / 2 + 0.45, h + 0.2 + cross * 0.72, "#8d8a84")


@generator("building", building="glendale-incarnation", main=("wood",))
def inca_ceiling(s, length, width, wall_top, crown, flat, bays, beam=0.45, rib=0.12, coffers=(9, 5), panel="#efe9dc", beams=None):
    """The canted coffered ceiling: a flat middle and two sloping sides, crossed by deep timber beams at each bay and
    a grid of lighter ribs, with pale panels between. `flat` is the width of the flat middle, `crown` its height.

    Drawn from the component's position along +x (the nave), across +y.
    """
    side = (width - flat) / 2
    sec = [(0, wall_top), (side, crown), (side + flat, crown), (width, wall_top)]  # cross-section points (y, z)

    def z_at(y):
        if y <= side:
            return wall_top + (crown - wall_top) * y / side
        if y >= side + flat:
            return wall_top + (crown - wall_top) * (width - y) / side
        return crown
    # panels: three thin sloped/flat sheets
    for (y0, z0), (y1, z1) in zip(sec, sec[1:]):
        s.solid([(0, y0, z0), (length, y0, z0), (length, y1, z1), (0, y1, z1)],
                [(0, y0, z0 + 0.06), (length, y0, z0 + 0.06), (length, y1, z1 + 0.06), (0, y1, z1 + 0.06)], panel)
    xs = sorted(beams) if beams else [length * b / bays for b in range(bays + 1)]  # beams over the piers, if given
    if xs[0] > 0.01:
        xs = [0.0] + xs
    if xs[-1] < length - 0.01:
        xs = xs + [length]
    for x in xs:  # main beams, following the section, with a small bracket at each wall
        x = min(max(x, beam / 2), length - beam / 2)
        for (y0, z0), (y1, z1) in zip(sec, sec[1:]):
            s.solid([(x - beam / 2, y0, z0 - beam), (x + beam / 2, y0, z0 - beam), (x + beam / 2, y1, z1 - beam), (x - beam / 2, y1, z1 - beam)],
                    [(x - beam / 2, y0, z0), (x + beam / 2, y0, z0), (x + beam / 2, y1, z1), (x - beam / 2, y1, z1)], "wood")
        for y in (0, width - 0.5):
            s.box(x - beam / 2 - 0.05, y, wall_top - 1.4, x + beam / 2 + 0.05, y + 0.5, wall_top - beam + 0.02, "wood")
    # coffer ribs: along the nave at each grid line across, and across the nave between beams
    nx, ny = coffers
    for j in range(1, ny * 3):
        y = width * j / (ny * 3)
        z = z_at(y)
        s.box(0, y - rib / 2, z - rib * 1.6, length, y + rib / 2, z, "wood")
    for x0, x1 in zip(xs, xs[1:]):
        for i in range(1, nx):
            x = x0 + (x1 - x0) * i / nx
            for (y0, z0), (y1, z1) in zip(sec, sec[1:]):
                s.solid([(x - rib / 2, y0, z0 - rib * 1.6), (x + rib / 2, y0, z0 - rib * 1.6), (x + rib / 2, y1, z1 - rib * 1.6), (x - rib / 2, y1, z1 - rib * 1.6)],
                        [(x - rib / 2, y0, z0), (x + rib / 2, y0, z0), (x + rib / 2, y1, z1), (x - rib / 2, y1, z1)], "wood")
    # the bend lines where the slopes meet the flat middle, a heavier timber
    for y in (side, side + flat):
        s.box(0, y - 0.15, crown - 0.35, length, y + 0.15, crown, "wood")


@generator("building", building="glendale-incarnation", main=("metal",))
def inca_lanterns(s, at, top, bottom, bowls=3, reach=0.6, light="~#ffe6b8", iron="#2a2622"):
    """The nave's Moderne pendants: a long rod from the ceiling, a slender stepped spire of open ironwork, and a ring
    of shallow glass bowls on curved arms at the bottom. `at` is [[x, y], ...]; `top` the ceiling height, `bottom` the bowls."""
    for x, y in at:
        spire0, spire1 = bottom + 0.6, bottom + 3.4
        s.rod((x, y, spire1), (x, y, top), 0.02, iron, sides=6)
        for k, (z0, z1, r) in enumerate(((spire0, spire0 + 1.2, 0.24), (spire0 + 1.2, spire0 + 2.2, 0.17), (spire0 + 2.2, spire1, 0.09))):
            for dx, dy in ((-r, -r), (r, -r), (r, r), (-r, r)):
                s.rod((x + dx, y + dy, z0), (x + dx * 0.8, y + dy * 0.8, z1), 0.022, iron, sides=4)
            s.box(x - r, y - r, z0, x + r, y + r, z0 + 0.04, iron)
        s.tube(x, y, spire0 + 0.2, spire0 + 0.9, 0.1, light, sides=8)  # the glowing core
        s.rod((x, y, bottom), (x, y, spire0), 0.03, iron, sides=6)
        for i in range(bowls):
            a = 2 * math.pi * i / bowls + math.pi / 6
            bx, by = x + reach * math.cos(a), y + reach * math.sin(a)
            s.rod((x, y, bottom + 0.35), (bx, by, bottom + 0.15), 0.015, iron, sides=4)
            s.tube(bx, by, bottom, bottom + 0.12, 0.08, light, sides=12, top=0.24)
            s.tube(bx, by, bottom + 0.12, bottom + 0.15, 0.25, iron, sides=12)
