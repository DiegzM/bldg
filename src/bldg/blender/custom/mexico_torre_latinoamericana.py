"""Torre Latinoamericana, Mexico City (mexico-torre-latinoamericana): this building's own generators.

Everything is drawn in the model's own frame (x east, y north, z up, meters; z = 0 is the sidewalk, the origin is the
south-west corner of the lower floors). A wall run goes from `a` to `b` with its outside on the right-hand side; along
the run x is the distance from `a`, y = 0 the outer face and +y goes into the building.
Whatever is laid on a surface stands at least 6 mm proud of it; parts that meet tuck inside each other or stop short.
"""
import math

from ..generators import generator

B = "mexico-torre-latinoamericana"
BLUE, STEEL, DARK, PALE = "#263c80", "#a9adae", "#2b2e31", "#d9dbd9"
RUST = "#6b3a2c"
GLASS = ["#40525c", "#4b606a", "#33434c", "#5d727a", "#46585f", "#3b4b55", "#52666f", "#87959a", "#a7b0ae"]  # the last two: blinds drawn


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


def _run(s, start, a, b):
    """What was drawn since `start` along x (outside at y = 0, facing -y) goes to the line from a to b."""
    length = math.dist(a, b)
    c, n = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    s.verts[start:] = [(a[0] + x * c - y * n, a[1] + x * n + y * c, z) for x, y, z in s.verts[start:]]


def _tone(*key):
    """The same pane always gets the same tone, whatever is drawn before it."""
    h = 7
    for k in key:
        h = (h * 1103515245 + int(round(k * 100)) + 12345) % 2147483648
    return GLASS[(h >> 8) % len(GLASS)]


def _pane(s, x0, y0, z0, x1, y1, z1, mat):
    """A sheet of glass before it goes on its run: only its outer and inner face, since the bars hide the edges."""
    i = len(s.verts)
    s.verts += [(x, y, z) for y in (y0, y1) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
    s.faces += [(i, i + 1, i + 2, i + 3), (i + 5, i + 4, i + 7, i + 6)]
    s.mats += [mat, mat]


def _bar(s, x0, y0, z0, x1, y1, z1, mat):
    """An upright bar whose ends and back are covered: its front and two sides."""
    i = len(s.verts)
    s.verts += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y1), (x0, y0), (x1, y0), (x1, y1))]
    s.faces += [(i + k, i + k + 1, i + k + 5, i + k + 4) for k in range(3)]
    s.mats += [mat] * 3


def _wall(s, lower, upper, thickness, mat):
    """A flat, possibly leaning wall panel between two edges, `lower` and `upper` (each two points), thickened inward."""
    (ax, ay, az), (bx, by, bz) = lower
    (cx, cy, cz), (dx, dy, dz) = upper
    L = math.hypot(bx - ax, by - ay)
    nx, ny = -(by - ay) / L * thickness, (bx - ax) / L * thickness
    s.solid([(ax, ay, az), (bx, by, bz), (bx + nx, by + ny, bz), (ax + nx, ay + ny, az)],
            [(cx, cy, cz), (dx, dy, dz), (dx + nx, dy + ny, dz), (cx + nx, cy + ny, cz)], mat)


def _square(d, z, x0=6.64, y0=6.5, w=21.0):
    """The tower's square set in by d, at height z, counter-clockwise from the south-west."""
    return [(x0 + d, y0 + d, z), (x0 + w - d, y0 + d, z), (x0 + w - d, y0 + w - d, z), (x0 + d, y0 + w - d, z)]


@_g("trim")
def curtain_wall(s, runs, floors, height, pane=1.3125, sill=0.55, head=2.3, blue=True, top=True):
    """The office front: for each floor level in `floors` a strip of windows over a blue glass strip, a thin ledge and
    a band of ribbed aluminum that hides the next floor. `runs` are [[x, y], [x, y]] with the outside on the right.
    `top` False leaves out the aluminum band of the last floor."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        n = max(1, round(L / pane))
        w = L / n
        for k, z in enumerate(floors):
            s.box(-0.07, -0.08, z - 0.05, L + 0.07, 0.1, z, STEEL)                        # the ledge
            if blue:
                s.box(0.02, 0.012, z - 0.014, L - 0.02, 0.09, z + sill - 0.03, BLUE)
            elif sill > 0.05:
                s.box(0.02, 0.012, z - 0.014, L - 0.02, 0.09, z + sill - 0.03, "trim")
            s.box(0.006, -0.02, z + sill - 0.04, L - 0.006, 0.11, z + sill, STEEL)
            for i in range(n):
                _pane(s, max(i * w + 0.02, 0.05), 0.03, z + sill - 0.01, min((i + 1) * w - 0.02, L - 0.05), 0.044, z + head + 0.01, _tone(a[0], a[1], b[1], z, i))
            for i in range(n + 1):
                x = min(max(i * w, 0.032), L - 0.032)
                _bar(s, x - 0.026, -0.012, z - 0.002, x + 0.026, 0.1, z + head + 0.022, STEEL)
            if top or k < len(floors) - 1:
                s.box(0.0, 0.0, z + head, L, 0.13, z + height - 0.045, "trim")
        _run(s, start, a, b)


@_g("trim")
def tall_glazing(s, runs, foot, top, pane=2.0, rows=2, band=0.7, cover=0.95):
    """The two-storey windows over the shops: big panes in `rows`, with a plain aluminum band under and over them."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        n = max(1, round(L / pane))
        w, h = L / n, (top - foot) / rows
        s.box(0.0, -0.02, foot - band, L, 0.2, foot, "trim")
        s.box(0.0, 0.0, top, L, 0.16, top + cover, "trim")
        for i in range(n):
            for j in range(rows):
                _pane(s, max(i * w + 0.02, 0.086), 0.05, foot + j * h, min((i + 1) * w - 0.02, L - 0.086), 0.08, foot + (j + 1) * h, _tone(a[0], a[1], b[1], foot + j, i))
        for i in range(n + 1):
            x = min(max(i * w, 0.05), L - 0.05)
            s.box(x - 0.045, -0.012, foot - 0.01, x + 0.045, 0.14, top + 0.012, STEEL)
        for j in range(1, rows):
            s.box(0.01, -0.004, foot + j * h - 0.035, L - 0.01, 0.13, foot + j * h + 0.035, STEEL)
        _run(s, start, a, b)


@_g("trim")
def shop_fronts(s, runs, height, bays=5.0, shutters=True, sign=None):
    """Street-level shops: glass between aluminum piers on a low base, a rolled shutter box over each, some shut."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        n = max(1, round(L / bays))
        w = L / n
        s.box(0.045, 0.27, 0.0, L - 0.045, 0.45, 0.42, "#6f6d69")
        for i in range(n + 1):
            x = min(max(i * w, 0.185), L - 0.185)
            s.box(x - 0.16, 0.02, 0, x + 0.16, 0.6, height - 0.004, "trim")
        for i in range(n):
            x0, x1 = max(i * w + 0.17, 0.341), min((i + 1) * w - 0.17, L - 0.341)
            s.box(x0, 0.24, height - 0.55, x1, 0.62, height - 0.02, "#8d9192")
            if shutters and i % 3 == 1:
                for k in range(int((height - 0.55) / 0.12)):
                    s.box(x0, 0.25, k * 0.12, x1, 0.29, k * 0.12 + 0.11, "#83888b")
            else:
                s.box(x0, 0.3, 0.42, x1, 0.335, height - 0.55, _tone(a[0], a[1], b[1], 1, i))
                for k in (1, 2):
                    x = x0 + (x1 - x0) * k / 3
                    s.box(x - 0.025, 0.285, 0.41, x + 0.025, 0.36, height - 0.545, STEEL)
        _run(s, start, a, b)


@_g()
def solid_walls(s, runs, z0, z1, thickness=0.3):
    """Plain walls between two heights."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        s.box(0, 0, z0, L, thickness, z1, "wall")
        _run(s, start, a, b)


@_g()
def party_wall(s, runs, z0, z1, storey=3.14, bay=3.0, thickness=0.28):
    """A blind wall of brick panels between concrete posts and beams, as it stood bare after the neighbor was pulled down."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        s.box(0.04, 0.034, z0, L - 0.04, thickness, z1 - 0.014, "wall")
        n = max(1, round(L / bay))
        for i in range(n + 1):
            x = min(max(i * L / n, 0.14), L - 0.14)
            s.box(x - 0.12, 0.012, z0, x + 0.12, 0.05, z1, "#a7a39b")
        k = 0
        while z1 - k * storey > z0 + 0.4:
            z = z1 - k * storey
            s.box(0.0, 0.018, z - 0.5, L, 0.06, z - 0.007, "#b9b6ae")
            if z - 1.9 > z0:
                s.box(0.03, 0.012, z - 1.9, L - 0.03, 0.06, z - 1.78, "#a7a39b")
            k += 1
        _run(s, start, a, b)


@_g()
def lift_shaft(s, x0, y0, x1, y1, z0, z1):
    """The blank concrete shaft on the east side: a wire grille, four small windows and a parapet."""
    s.box(x0, y0, z0, x1, y1, z1, "wall")
    s.box(x0 - 0.05, y0 - 0.05, z1, x1 + 0.05, y1 + 0.05, z1 + 0.12, "wall")
    cy = y1 - 2.6
    s.box(x1 - 0.02, cy - 1.0, z0 + 1.6, x1 + 0.03, cy + 1.0, z0 + 4.2, "#17191a")
    for i in range(9):
        s.box(x1 + 0.03, cy - 1.0 + i * 0.25 - 0.012, z0 + 1.6, x1 + 0.05, cy - 1.0 + i * 0.25 + 0.012, z0 + 4.2, "#4a4c4d")
    for k in range(4):
        z = z0 + 5.3 + 3.1 * k
        for y in (y1 - 1.25, y1 - 0.6):
            if z + 1.1 < z1:
                s.box(x1 - 0.02, y - 0.22, z, x1 + 0.02, y + 0.22, z + 0.9, "#1c2022")


@_g("metal")
def air_duct(s, x0, y0, x1, y1, z0, z1):
    """The sheet-metal duct that filled the recess, with a joint every 1.2 m and a slanted hood at the bottom."""
    s.box(x0, y0, z0, x1, y1, z1, "metal")
    for k in range(1, int((z1 - z0) / 1.2)):
        s.box(x0 - 0.0, y0 + 0.01, z0 + k * 1.2, x1 + 0.04, y1 - 0.01, z0 + k * 1.2 + 0.05, "metal")
    s.solid([(x0, y0 + 0.3, z0 - 1.6), (x1 - 0.9, y0 + 0.3, z0 - 1.6), (x1 - 0.9, y1 - 0.3, z0 - 1.6), (x0, y1 - 0.3, z0 - 1.6)],
            [(x0, y0 + 0.01, z0 + 0.01), (x1 - 0.01, y0 + 0.01, z0 + 0.01), (x1 - 0.01, y1 - 0.01, z0 + 0.01), (x0, y1 - 0.01, z0 + 0.01)], "metal")


@_g("base")
def floor_slabs(s, plates, thickness=0.16, top="#8b8a86"):
    """Concrete floors: [x0, y0, x1, y1, [levels]]. The slab's top is 6 mm above the level it is named for."""
    for x0, y0, x1, y1, levels in plates:
        for z in levels:
            s.box(x0, y0, z - thickness, x1, y1, z + 0.006, "base")
            s.box(x0 + 0.25, y0 + 0.25, z + 0.003, x1 - 0.25, y1 - 0.25, z + 0.018, top)


@_g("metal")
def steel_frame(s, xs, ys, levels, foot, size=0.42, beam=0.46, reach=0.0, cut=0.2, skip=(), deep=None):
    """Riveted columns on the lines `xs` x `ys` from `foot` to the last level, with a beam on every line at each level.
    Beams run `reach` past the outer columns, to carry the overhanging front, and stop at the open recesses in `skip`
    ([x0, y0, x1, y1]). `deep` is the columns' size along y, if not `size`."""
    def spans(lo, hi, holes):  # what is left of lo..hi between the recesses
        out = [(lo, hi)]
        for p, q in holes:
            out = [r for u, v in out for r in ((u, min(v, p)), (max(u, q), v)) if r[1] - r[0] > 0.05]
        return out
    h, w = size / 2, (deep or size) / 2
    top = levels[-1]
    for x in xs:
        for y in ys:  # an H section: two flanges and a web
            if any(q[0] < x < q[2] and q[1] < y < q[3] for q in skip):
                continue
            s.box(x - h, y - w, foot, x + h, y - w + 0.05, top - cut, "metal")
            s.box(x - h, y + w - 0.05, foot, x + h, y + w, top - cut, "metal")
            s.box(x - 0.03, y - w + 0.04, foot + 0.005, x + 0.03, y + w - 0.04, top - cut - 0.005, "metal")
    for z in levels:
        for y in ys:
            for u, v in spans(xs[0] - reach, xs[-1] + reach, [(q[0], q[2]) for q in skip if q[1] < y < q[3]]):
                s.box(u, y - 0.1, z - cut - beam, v, y + 0.1, z - cut, "metal")
        for x in xs:
            for u, v in spans(ys[0] - reach, ys[-1] + reach, [(q[1], q[3]) for q in skip if q[0] < x < q[2]]):
                s.box(x - 0.09, u, z - cut - beam + 0.02, x + 0.09, v, z - cut - 0.02, "metal")
        if reach:  # the light edge beam the front hangs on
            x0, x1, y0, y1 = xs[0] - reach, xs[-1] + reach, ys[0] - reach, ys[-1] + reach
            for a in (y0, y1 - 0.1):
                s.box(x0, a, z - cut - 0.3, x1, a + 0.1, z - cut - 0.04, "metal")
            for a in (x0, x1 - 0.1):
                s.box(a, y0 + 0.01, z - cut - 0.29, a + 0.1, y1 - 0.01, z - cut - 0.05, "metal")


@_g("metal")
def steel_square(s, d0, d1, z0, z1, levels=(), size=0.3, thirds=2):
    """The frame of the narrowing top: posts leaning from the tower's square set in by d0 at z0 to d1 at z1, and rings."""
    a, b = _square(d0, z0), _square(d1, z1)
    for i in range(4):
        j = (i + 1) % 4
        for k in range(thirds):
            t = k / thirds
            p = [a[i][m] + (a[j][m] - a[i][m]) * t for m in range(3)]
            q = [b[i][m] + (b[j][m] - b[i][m]) * t for m in range(3)]
            s.rod(p, q, size / 2, "metal", sides=4)
        for z in levels:
            f = (z - z0) / (z1 - z0) if z1 != z0 else 0
            ring = _square(d0 + (d1 - d0) * f, z)
            s.rod(ring[i], ring[j], size / 2.4, "metal", sides=4)


@_g("trim")
def crown_storey(s, d, z0, z1, sill=0.5, head=2.3, bays=5, ledge=0.25, skip=()):
    """One upper floor on the tower's square set in by d: big panes between white posts under an aluminum band."""
    c = _square(d, 0)
    for i in range(4):
        if i in skip:
            continue
        a, b = c[i][:2], c[(i + 1) % 4][:2]
        start, L = len(s.verts), math.dist(a, b)
        w = L / bays
        s.box(0, 0, z0 - 0.02, L, 0.12, z0 + sill, "trim")
        for k in range(bays):
            _pane(s, max(k * w + 0.03, 0.086), 0.05, z0 + sill - 0.01, min((k + 1) * w - 0.03, L - 0.086), 0.08, z0 + head + 0.01, _tone(a[0], a[1], z0, k))
        for k in range(bays + 1):
            x = min(max(k * w, 0.08), L - 0.08)
            s.box(x - 0.07, -0.014, z0 + sill - 0.02, x + 0.07, 0.13, z0 + head + 0.02, PALE)
        s.box(0, 0, z0 + head, L, 0.14, z1 - 0.1, "trim")
        s.box(-ledge, -ledge, z1 - 0.1, L + ledge, 0.3, z1 - 0.01, STEEL)
        _run(s, start, a, b)


@_g("trim")
def sloped_glazing(s, d0, z0, d1, z1, parapet, rows=4, bays=(0.13, 0.247, 0.246, 0.247, 0.13), glazed=True):
    """The two leaning floors under the lookout: rows of glass between posts, and the plain aluminum parapet over them.
    `glazed` False draws only the parapet and the upper two rows of panels, as before the lower floor was closed in."""
    def at(z):
        f = (z - z0) / (parapet - z0)
        dp = d0 + (d1 - d0) * (parapet - z0) / (z1 - z0)
        return d0 + (dp - d0) * f
    for i in range(4):
        def edge(z, t0, t1, out=0.0):
            c = _square(at(z) - out, z)
            p, q = c[i], c[(i + 1) % 4]
            return tuple(tuple(p[m] + (q[m] - p[m]) * t for m in range(3)) for t in (t0, t1))
        h = (z1 - z0) / rows
        for r in range(0 if glazed else rows // 2, rows):
            t = 0.0
            for k, w in enumerate(bays):
                p, q = max(t, 0.006), min(t + w, 0.994)
                _wall(s, edge(z0 + r * h, p, q), edge(z0 + (r + 1) * h, p, q), 0.06, _tone(i, r, k, 5))
                t += w
        for r in range(0 if glazed else rows // 2, rows + 1):
            z = z0 + r * h
            _wall(s, edge(z - 0.04, 0, 1, 0.03), edge(z + 0.04, 0, 1, 0.03), 0.14, PALE)
        t = 0.0
        for k in range(len(bays) + 1):
            u = min(max(t, 0.006), 0.994)
            _wall(s, edge(z0 - 0.02, u - 0.006, u + 0.006, 0.05), edge(z1 + 0.02, u - 0.006, u + 0.006, 0.05), 0.2, PALE)
            t += bays[k] if k < len(bays) else 0
        _wall(s, edge(z1 + 0.03, 0, 1, 0.02), edge(parapet, 0, 1, 0.02), 0.16, "trim")
        for k in range(1, 11):  # upright joints of the parapet panels
            _wall(s, edge(z1 + 0.05, k / 11 - 0.0025, k / 11 + 0.0025, 0.032), edge(parapet - 0.02, k / 11 - 0.0025, k / 11 + 0.0025, 0.032), 0.05, "#8f9496")


@_g("metal")
def deck_cage(s, d, z0, z1, mesh=0.55, lean=0.35):
    """The wire cage round the open lookout: posts, two rails, raking stays over the visitors' heads and a diamond mesh."""
    a, b = _square(d, z0), _square(d + lean, z1)
    top = _square(d + 2.3, z1 + 0.9)
    for i in range(4):
        j = (i + 1) % 4
        L = math.dist(a[i], a[j])
        for k in range(4):
            t = k / 4
            p, q, r = ([c[i][m] + (c[j][m] - c[i][m]) * t for m in range(3)] for c in (a, b, top))
            s.rod(p, q, 0.05, "metal", sides=4)
            s.rod(q, r, 0.05, "metal", sides=4)
        s.rod(b[i], b[j], 0.045, "metal", sides=4)
        s.rod(top[i], top[j], 0.06, "metal", sides=4)
        n = int(L / mesh)
        for k in range(-int((z1 - z0) / mesh), n + 1):
            for up in (1, -1):
                t0, t1 = k / n, k / n + (z1 - z0) / L
                lo, hi = 0.0, 1.0
                if t0 < 0:
                    lo = -t0 / (t1 - t0)
                if t1 > 1:
                    hi = (1 - t0) / (t1 - t0)
                if hi <= lo + 0.02:
                    continue
                def pt(f):
                    t = t0 + (t1 - t0) * f
                    g = f if up > 0 else 1 - f
                    return [(a[i][m] + (a[j][m] - a[i][m]) * t) * (1 - g) + (b[i][m] + (b[j][m] - b[i][m]) * t) * g for m in range(3)]
                s.rod(pt(lo), pt(hi), 0.008, "#6d7274", sides=3)


@_g()
def deck_kiosk(s, half, z0, z1):
    """The tiled block in the middle of the lookout, where the stair and the elevator come up, with its glass doors."""
    x, y = 17.14, 17.0
    s.box(x - half, y - half, z0, x + half, y + half, z1, "wall")
    s.box(x - half - 0.12, y - half - 0.12, z1, x + half + 0.12, y + half + 0.12, z1 + 0.14, PALE)
    for sx in (-1, 1):
        s.box(x + sx * (half + 0.015) - 0.02, y - 0.55, z0 + 0.02, x + sx * (half + 0.015) + 0.02, y + 0.55, z1 - 0.25, "#26313a")
    for sx in (-1, 1):
        for sy in (-1, 1):  # coin telescopes
            tx, ty = x + sx * 4.1, y + sy * 4.1
            s.lathe(tx, ty, [(0.16, z0), (0.16, z0 + 0.04), (0.04, z0 + 0.08), (0.04, z0 + 1.15)], STEEL, sides=8)
            s.rod((tx - 0.25 * sx, ty - 0.25 * sy, z0 + 1.2), (tx + 0.25 * sx, ty + 0.25 * sy, z0 + 1.26), 0.08, STEEL, sides=8)


@_g("metal")
def tv_mast(s, z0, z1, neck, top, tip, foot=2.55, r=1.12, speakers=True, aerials=True):
    """The steel mast: eight raking legs that draw together at `neck`, a round cage of twelve ribs up to `top` with
    hoops and a ladder inside, and a thin pole with small aerials to `tip`."""
    x, y = 17.14, 17.0
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        f = foot / max(abs(math.cos(a)), abs(math.sin(a)))
        s.rod((x + f * math.cos(a), y + f * math.sin(a), z0), (x + r * math.cos(a), y + r * math.sin(a), neck), 0.13, "metal", sides=4)
    for i in range(12):
        a = 2 * math.pi * i / 12
        c, n = math.cos(a), math.sin(a)
        s.rod((x + r * c, y + r * n, z0 + 2.9), (x + r * c, y + r * n, z1), 0.15, "metal", sides=4)
    z = z0 + 3.0
    while z < z1:
        s.lathe(x, y, [(r - 0.14, z), (r + 0.0, z), (r + 0.0, z + 0.12), (r - 0.14, z + 0.12)], "metal", sides=12)
        s.box(x - r + 0.05, y - 0.05, z + 0.02, x + r - 0.05, y + 0.05, z + 0.1, "metal")
        z += 1.95
    s.lathe(x, y, [(r + 0.1, z1 - 0.1), (r + 0.1, z1 + 0.02), (0.0, z1 + 0.05)], "metal", sides=12)
    for sx in (-0.22, 0.22):
        s.box(x + sx - 0.03, y - 0.03, z0 + 2.7, x + sx + 0.03, y + 0.03, z1, "metal")
    k = z0 + 2.95
    while k < z1:
        s.box(x - 0.2, y - 0.02, k, x + 0.2, y + 0.02, k + 0.04, "metal")
        k += 0.65
    s.lathe(x, y, [(0.17, z1), (0.15, z1 + (tip - z1) * 0.6), (0.08, tip - 0.4), (0.02, tip)], "metal", sides=8)
    if aerials:
        s.rod((x + 0.75, y, z1), (x + 0.75, y, tip - 1.6), 0.05, "metal", sides=6)
        for i in range(8):
            z = z1 + 1.4 + i * (tip - z1 - 2.2) / 8
            s.rod((x, y, z), (x + 0.75, y, z), 0.03, "metal", sides=4)
            sx = 1 if i % 2 else -1
            e = x + (1.55 if sx > 0 else -0.95)
            s.rod((x, y, z + 0.5), (e, y, z + 0.5), 0.03, "metal", sides=4)
            s.rod((e, y - 0.4, z + 0.3), (e, y + 0.4, z + 0.7), 0.025, "metal", sides=4)
            s.rod((e, y - 0.4, z + 0.7), (e, y + 0.4, z + 0.3), 0.025, "metal", sides=4)
        for sx in (-1, 1):
            s.rod((x + sx * 2.3, y + 2.3, z0 + 3.4), (x + sx * 2.3, y + 2.3, z0 + 9), 0.025, "metal", sides=4)
            s.rod((x + sx * 2.3, y + 2.3, z0 + 3.6), (x + sx * 1.6, y + 1.6, z0 + 3.4), 0.04, "metal", sides=4)
    if speakers:
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4
            for dz in (0, 1.1):
                c, n = math.cos(a + dz * 0.35), math.sin(a + dz * 0.35)
                p = [x + (r + 0.05) * c, y + (r + 0.05) * n, 149.9 + dz]
                q = [x + (r + 0.85) * c, y + (r + 0.85) * n, 149.75 + dz]
                s.rod(p, [(p[m] + q[m]) / 2 for m in range(3)], 0.12, "#7b7f80", sides=8)
                s.rod([(p[m] + q[m]) / 2 for m in range(3)], q, 0.27, "#8a8e8f", sides=10)


def _text(s, text, width, height, x, z, y0, y1, mat):
    """Block letters, fitted into width x height, standing between y0 and y1."""
    import bpy
    curve = bpy.data.curves.new("letters", "FONT")
    curve.body, curve.size, curve.extrude, curve.offset, curve.resolution_u = text, 1.0, 0.5, 0.022, 3
    obj = bpy.data.objects.new("letters", curve)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    first = len(s.verts)
    s.blender(obj, mat, smooth=False)
    pts = s.verts[first:]
    ax, bx = min(p[0] for p in pts), max(p[0] for p in pts)
    az, bz = min(p[1] for p in pts), max(p[1] for p in pts)
    dep = max(p[2] for p in pts) * 2 or 1
    s.verts[first:] = [(x + (p[0] - ax) / (bx - ax) * width, y0 + (0.5 - p[2] / dep) * (y1 - y0), z + (p[1] - az) / (bz - az) * height) for p in pts]


@_g("trim")
def roof_sign(s, runs, text, z0, z1, margin=0.8, panel="#dcdcd6", letters="#1c2550", stand=0.0, frame=True):
    """Big letters on a paneled board on each run, on a light steel frame. The board's face is `stand` in front of the line."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        h = z1 - z0
        s.box(margin, -stand, z0, L - margin, -stand + 0.1, z1, panel)
        for k in range(1, 4):
            s.box(margin + 0.01, -stand - 0.008, z0 + h * k / 4 - 0.012, L - margin - 0.01, -stand + 0.01, z0 + h * k / 4 + 0.012, "#9a9c98")
        _text(s, text, L - 2 * margin - 0.7, h * 0.72, margin + 0.35, z0 + h * 0.14, -stand - 0.3, -stand - 0.02, letters)
        if frame:
            n = max(2, round(L / 3))
            for i in range(n + 1):
                x = margin + 0.1 + (L - 2 * margin - 0.2) * i / n
                s.rod((x, -stand + 0.16, z0 - 0.05), (x, -stand + 0.16, z1 + 0.05), 0.045, "metal", sides=4)
        _run(s, start, a, b)


SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


@_g("metal")
def digit_clock(s, runs, text, z0, z1, margin=0.0, lit="~#ffe9c4", back="#141517", bulbs=False):
    """A clock of numerals on a dark board on each run: solid lit strokes, or single bulbs if `bulbs`."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        x0, x1, h = margin, L - margin, z1 - z0
        s.box(x0, 0, z0, x1, 0.18, z1, back)
        for q in ((x0 - 0.06, z0 - 0.06, x1 + 0.06, z0), (x0 - 0.06, z1, x1 + 0.06, z1 + 0.06), (x0 - 0.06, z0, x0, z1), (x1, z0, x1 + 0.06, z1)):
            s.box(q[0], -0.05, q[1], q[2], 0.2, q[3], "metal")
        cells = sum(0.5 if c == ":" else 1 for c in text)
        w = (x1 - x0) * 0.9 / cells
        x, dh, t = x0 + (x1 - x0) * 0.05, h * 0.66, h * 0.09
        zb = z0 + h * 0.17
        for ch in text:
            if ch == ":":
                strokes = [(x + w * 0.25 - t / 2, zb + dh * f - t / 2, x + w * 0.25 + t / 2, zb + dh * f + t / 2) for f in (0.28, 0.72)]
                x += w * 0.5
            else:
                l, r = x + w * 0.14, x + w * 0.86
                m = zb + dh / 2
                box = {"a": (l, zb + dh - t, r, zb + dh), "g": (l, m - t / 2, r, m + t / 2), "d": (l, zb, r, zb + t), "f": (l, m, l + t, zb + dh),
                       "b": (r - t, m, r, zb + dh), "e": (l, zb, l + t, m), "c": (r - t, zb, r, m)}
                strokes = [box[c] for c in SEGMENTS[ch]]
                x += w
            for u0, v0, u1, v1 in strokes:
                if bulbs:
                    nu, nv = max(1, round((u1 - u0) / 0.3)), max(1, round((v1 - v0) / 0.3))
                    for i in range(nu):
                        for j in range(nv):
                            u, v = u0 + (u1 - u0) * (i + 0.5) / nu, v0 + (v1 - v0) * (j + 0.5) / nv
                            s.box(u - 0.07, -0.08, v - 0.07, u + 0.07, 0.01, v + 0.07, lit)
                else:
                    s.box(u0, -0.03, v0, u1, 0.01, v1, lit)
        _run(s, start, a, b)


@_g("metal")
def service_walk(s, d, z, width=1.1, rail=1.0, stays=True):
    """The narrow steel walk hung round the top of the office floors, with raking brackets below and a rail."""
    inner, outer = _square(d - 0.12, z), _square(d - width, z)
    for i in range(4):
        j = (i + 1) % 4
        _ = (inner[i], inner[j])
        s.solid([inner[i], inner[j], outer[j], outer[i]], [(p[0], p[1], z + 0.07) for p in (inner[i], inner[j], outer[j], outer[i])], "metal")
        for h in (rail / 2, rail):
            s.rod((*outer[i][:2], z + h), (*outer[j][:2], z + h), 0.022, "metal", sides=4)
        n = 10
        for k in range(n):
            t = k / n
            p = [outer[i][m] + (outer[j][m] - outer[i][m]) * t for m in range(2)]
            q = [inner[i][m] + (inner[j][m] - inner[i][m]) * t for m in range(2)]
            s.rod((*p, z), (*p, z + rail), 0.022, "metal", sides=4)
            if stays:
                s.rod((*p, z), (*q, z - 0.9), 0.035, "metal", sides=4)


@_g("trim")
def terrace_edge(s, runs, z, height=0.5):
    """The low parapet round a set-back terrace: the same blue glass strip and ledge as the floors below, with a cap."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        n = max(1, round(L / 1.3125))
        s.box(-0.07, -0.08, z - 0.05, L + 0.07, 0.1, z, STEEL)
        s.box(0.02, 0.012, z - 0.022, L - 0.02, 0.03, z + height - 0.004, BLUE)
        s.box(0.03, 0.028, z - 0.034, L - 0.03, 0.16, z + height - 0.012, "trim")
        s.box(-0.02, -0.03, z + height - 0.02, L + 0.02, 0.18, z + height + 0.03, STEEL)
        for i in range(n + 1):
            x = min(max(i * L / n, 0.026), L - 0.026)
            s.box(x - 0.02, -0.008, z - 0.002, x + 0.02, 0.02, z + height - 0.015, STEEL)
        _run(s, start, a, b)


@_g("metal")
def roof_rail(s, runs, z, height=0.75, posts=1.6):
    """A plain two-bar steel railing standing on the edge of a terrace."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        n = max(1, round(L / posts))
        for i in range(n + 1):
            s.box(L * i / n - 0.02, 0.0, z, L * i / n + 0.02, 0.04, z + height, "metal")
        for h in (0.45, 1.0):
            s.box(0, 0.005, z + height * h - 0.035, L, 0.035, z + height * h, "metal")
        _run(s, start, a, b)


@_g("#dadada")
def dish_aerials(s, items):
    """Round radio dishes on short posts: [x, y, z, radius, heading in degrees clockwise from north]."""
    for x, y, z, r, head in items:
        a = math.radians(90 - head)
        c, n = math.cos(a), math.sin(a)
        s.rod((x, y, z - 0.9), (x, y, z + r * 0.4), 0.05, STEEL, sides=5)
        s.rod((x + 0.05 * c, y + 0.05 * n, z), (x + (0.1 + r * 0.45) * c, y + (0.1 + r * 0.45) * n, z), r, "#dadada" if r > 0.3 else "#c9b8a0", sides=12)


@_g("trim")
def corner_clock(s, x, y, z, size=2.3):
    """The square clock hung on the corner over the shops, with a white dial toward each street."""
    h = size / 2
    cx, cy = x - h * 0.55, y + h * 0.55
    s.box(cx - h, cy - h, z, cx + h, cy + h, z + size, "trim")
    for q in (z - 0.07, z + size):
        s.box(cx - h - 0.08, cy - h - 0.08, q, cx + h + 0.08, cy + h + 0.08, q + 0.07, STEEL)

    def dial(place):
        for k in range(12):
            a = math.pi * k / 6
            u, v = 0.8 * h * math.sin(a), 0.8 * h * math.cos(a)
            place(u - 0.05, v - 0.09, u + 0.05, v + 0.09, 0.03, DARK)
        place(-0.05, -0.12, 0.05, 0.62 * h, 0.045, DARK)
        place(-0.12, -0.05, 0.42 * h, 0.05, 0.055, DARK)
    zc = z + h
    s.box(cx - h + 0.12, cy + h - 0.01, z + 0.12, cx + h - 0.12, cy + h + 0.015, z + size - 0.12, "#f1f0ea")
    s.box(cx - h - 0.015, cy - h + 0.12, z + 0.12, cx - h + 0.01, cy + h - 0.12, z + size - 0.12, "#f1f0ea")
    dial(lambda u0, v0, u1, v1, d, m: s.box(cx - u1, cy + h, zc + v0, cx - u0, cy + h + d, zc + v1, m))
    dial(lambda u0, v0, u1, v1, d, m: s.box(cx - h - d, cy + u0 * -1 - (u1 - u0), zc + v0, cx - h, cy - u0, zc + v1, m))


@_g("trim")
def tall_entry(s, a, b, height, transom, sign=None, letters="#26356e", doors=2):
    """A glass entrance between ribbed aluminum piers: doors at the foot, a name panel and tall panes over it."""
    start, L = len(s.verts), math.dist(a, b)
    s.box(0.0, -0.02, 0, 0.3, 0.3, height - 0.003, "trim")
    s.box(L - 0.3, -0.02, 0, L, 0.3, height - 0.003, "trim")
    s.box(0.29, 0.1, 0.0, 1.35, 0.13, transom, "#6e8287")
    s.box(L - 1.35, 0.1, 0.0, L - 0.29, 0.13, transom, "#6e8287")
    s.box(0.28, 0.0, transom, L - 0.28, 0.2, transom + 0.12, PALE)
    s.box(0.29, 0.05, transom + 0.11, L - 0.29, 0.12, transom + 1.25, "#aebabd")
    s.box(0.28, 0.0, transom + 1.24, L - 0.28, 0.2, transom + 1.36, PALE)
    for i in range(2):
        s.box(0.3 + (L - 0.6) * i / 2 + 0.03, 0.08, transom + 1.35, 0.3 + (L - 0.6) * (i + 1) / 2 - 0.03, 0.11, height - 0.022, _tone(a[0], a[1], i))
    s.box(L / 2 - 0.05, 0.02, transom + 1.34, L / 2 + 0.05, 0.18, height - 0.012, PALE)
    if sign:
        _text(s, sign, L - 1.4, 0.42, 0.7, transom + 0.46, 0.0, 0.045, letters)
    for sgn in (0, 1):  # the glass doors, standing open inward
        x = 1.4 if not sgn else L - 1.4
        s.box(x - 0.02, 0.13, 0.02, x + 0.02, 1.35, transom - 0.05, "#7f9298")
        s.box(x - 0.06, 0.95, 0.95, x + 0.06, 1.0, 1.25, STEEL)
    _run(s, start, a, b)


@_g()
def entrance_hall(s, x0, y0, x1, y1, ceiling, elevators=7, core_x=(8.0, 25.5)):
    """The hall that runs through the building from street to courtyard: pale granite floor, black marble elevator
    fronts on the south side, columns in aluminum, and the lit ceiling of long lozenges."""
    s.box(x0, y0, 0.0, x1, y1, 0.03, "#b9b4a6")
    s.box(x0, y0, ceiling + 0.09, x1, y1, ceiling + 0.12, "~#f6f0d2")
    w, h = 1.6, 0.85
    n, m = int((x1 - x0) / w) + 2, int((y1 - y0) / h) + 1
    for k in range(-m, n + m):  # two families of slanting bars make the lozenges
        for sgn in (1, -1):
            xa, xb = x0 + k * w, x0 + k * w + sgn * (y1 - y0) / h * w / 2
            f0, f1 = 0.0, 1.0
            lo, hi = sorted(((x0 - xa) / (xb - xa), (x1 - xa) / (xb - xa)))
            f0, f1 = max(f0, lo), min(f1, hi)
            if f1 - f0 < 0.02:
                continue
            p, q = ((xa + (xb - xa) * f, y0 + (y1 - y0) * f, ceiling + 0.05) for f in (f0, f1))
            s.rod(p, q, 0.03, "#2f2f2c", sides=4)
    s.box(x0, y1 - 0.12, 0.03, x1, y1, ceiling + 0.09, "wall")
    s.box(x0, y0, 0.03, core_x[0], y0 + 0.12, ceiling + 0.09, "wall")
    s.box(core_x[1], y0, 0.03, x1, y0 + 0.12, ceiling + 0.09, "wall")
    s.box(core_x[0], y0, 0.03, core_x[1], y0 + 0.14, ceiling + 0.09, "#1a1b1d")
    step = (core_x[1] - core_x[0]) / elevators
    for i in range(elevators):
        c = core_x[0] + step * (i + 0.5)
        s.box(c - 0.62, y0 + 0.13, 0.02, c + 0.62, y0 + 0.165, 2.35, "#5d6163")
        s.box(c - 0.55, y0 + 0.16, 0.035, c - 0.008, y0 + 0.18, 2.27, "#a9adaf")
        s.box(c + 0.008, y0 + 0.16, 0.035, c + 0.55, y0 + 0.18, 2.27, "#a9adaf")
        s.box(c - 0.16, y0 + 0.135, 2.5, c + 0.16, y0 + 0.17, 2.66, "~#ffb347")
    for x in (8.14, 14.14, 20.14, 26.14):
        s.box(x - 0.34, y1 - 0.55, 0.02, x + 0.34, y1 - 0.11, ceiling + 0.08, STEEL)
    s.box(x1 - 6.0, y1 - 1.5, 0.03, x1 - 3.2, y1 - 0.75, 1.1, "#24262a")  # the ticket desk
    s.box(x1 - 6.1, y1 - 1.6, 1.1, x1 - 3.1, y1 - 0.65, 1.16, "#c9ccc9")


@_g()
def service_core(s, x0, y0, x1, y1, z0, z1, levels, shafts=6, doors=True):
    """The elevator and stair core: walls all round, a stair at its west end and, on each floor, a row of doors north."""
    t = 0.18
    for q in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0 + t, x0 + t, y1 - t), (x1 - t, y0 + t, x1, y1 - t)):
        s.box(q[0], q[1], z0, q[2], q[3], z1, "wall")
    xs = x0 + 3.0
    s.box(xs, y0 + t, z0, xs + 0.12, y1 - t, z1, "wall")
    for i, z in enumerate(levels):
        top = levels[i + 1] if i + 1 < len(levels) else None
        if top is None:
            continue
        h, n, w = top - z, 9, (y1 - y0 - 2 * t - 1.6) / 9
        for k in range(n):  # two flights, there and back
            zz = z + h / 2 * (k + 1) / n
            s.box(x0 + t + 0.02, y0 + t + 0.8 + k * w, zz - 0.2, x0 + 1.55, y0 + t + 0.8 + (k + 1) * w, zz, "#97948d")
            zz = z + h / 2 + h / 2 * (k + 1) / n
            s.box(x0 + 1.6, y1 - t - 0.8 - (k + 1) * w, zz - 0.2, xs - 0.02, y1 - t - 0.8 - k * w, zz, "#97948d")
        s.box(x0 + t + 0.02, y1 - t - 0.8, z + h / 2 - 0.2, xs - 0.02, y1 - t - 0.01, z + h / 2, "#97948d")
        if doors:
            step = (x1 - xs - 0.4) / shafts
            for k in range(shafts):
                c = xs + 0.3 + step * (k + 0.5)
                s.box(c - 0.55, y1 - 0.01, z + 0.02, c + 0.55, y1 + 0.02, z + 2.15, "#8d9294")


@_g()
def office_floors(s, x0, y0, x1, y1, corridor, levels, height=2.55, room=5.25):
    """Rented offices: a corridor wall in front of the elevators and cross walls to the windows, with a door each."""
    for f, z in enumerate(levels):
        z0, z1 = z + 0.019, z + height
        s.box(x0 + 0.4, corridor, z0, x1 - 0.4, corridor + 0.1, z1, "wall")
        n = max(2, round((x1 - x0) / room))
        for i in range(1, n):
            if (i + f) % 3 == 0:
                continue  # some rooms are thrown together
            x = x0 + (x1 - x0) * i / n
            s.box(x - 0.05, corridor + 0.1, z0, x + 0.05, y1 - 0.4, z1, "wall")
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            s.box(x - 0.45, corridor - 0.025, z + 0.012, x + 0.45, corridor + 0.125, z + 2.1, "#6a4f38")
            s.box(x - 0.8, corridor + 3.0, z + 0.68, x + 0.8, corridor + 3.8, z + 0.74, "#7c6247")  # a desk
            for q in (-0.75, 0.7):
                s.box(x + q, corridor + 3.05, z0, x + q + 0.05, corridor + 3.75, z + 0.681, "#54575a")


@_g()
def ring_room(s, items):
    """Furniture and fittings of the public floors, each a list: ["table", x, y, z], ["bar", x0, y0, x1, y1, z],
    ["case", x, y, z, turned], ["tank", x, y, z, w, d], ["model", x, y, z], ["cabinet", x, y, z], ["spiral", x, y, z0, z1],
    ["panel", x0, y0, x1, y1, z]."""
    for it in items:
        k, v = it[0], it[1:]
        if k == "table":
            x, y, z = v
            s.lathe(x, y, [(0.25, z + 0.02), (0.04, z + 0.06), (0.04, z + 0.7)], DARK, sides=8)
            s.lathe(x, y, [(0.42, z + 0.7), (0.42, z + 0.74)], "#efece4", sides=14)
            for a in (0.6, 2.2, 3.75, 5.3):
                cx, cy = x + 0.75 * math.cos(a), y + 0.75 * math.sin(a)
                s.box(cx - 0.19, cy - 0.19, z + 0.42, cx + 0.19, cy + 0.19, z + 0.47, "#5b1f1f")
                s.box(cx - 0.02, cy - 0.02, z + 0.02, cx + 0.02, cy + 0.02, z + 0.42, DARK)
        elif k == "bar":
            x0, y0, x1, y1, z = v
            s.box(x0, y0, z + 0.02, x1, y1, z + 1.05, "#4a3322")
            s.box(x0 - 0.08, y0 - 0.08, z + 1.05, x1 + 0.08, y1 + 0.08, z + 1.1, "#1d1c1b")
        elif k == "case":
            x, y, z, turned = v
            a, b = (0.4, 0.9) if turned else (0.9, 0.4)
            s.box(x - a, y - b, z + 0.02, x + a, y + b, z + 0.85, "#e9e6de")
            s.box(x - a + 0.03, y - b + 0.03, z + 0.85, x + a - 0.03, y + b - 0.03, z + 1.25, "#9fb4b8")
        elif k == "tank":
            x, y, z, w, d = v
            s.box(x - w / 2, y - d / 2, z + 0.02, x + w / 2, y + d / 2, z + 0.8, "#33423f")
            s.box(x - w / 2 + 0.04, y - d / 2 + 0.04, z + 0.8, x + w / 2 - 0.04, y + d / 2 - 0.04, z + 1.7, "~#3f8f9c")
            s.box(x - w / 2, y - d / 2, z + 1.7, x + w / 2, y + d / 2, z + 1.85, "#33423f")
        elif k == "model":  # the wooden and brass model of the tower itself
            x, y, z = v
            s.box(x - 0.7, y - 0.7, z + 0.02, x + 0.7, y + 0.7, z + 0.5, "#5c4633")
            for w, a, b in ((0.42, 0.5, 0.83), (0.34, 0.83, 1.03), (0.26, 1.03, 1.98), (0.2, 1.98, 2.14), (0.13, 2.14, 2.24)):
                s.box(x - w / 2, y - w / 2, z + a - 0.001, x + w / 2, y + w / 2, z + b, "#6d6a60")
            s.rod((x, y, z + 2.2), (x, y, z + 2.8), 0.012, "#6d6a60", sides=5)
        elif k == "cabinet":  # the control of the carillon and its clock
            x, y, z = v
            s.box(x - 0.3, y - 0.3, z + 0.02, x + 0.3, y + 0.3, z + 1.9, "#17181a")
            s.lathe(x - 0.1, y, [(0.0, 0.0)] * 0 + [(0.02, z + 1.9), (0.02, z + 1.92)], "#c9a552", sides=8)
            s.box(x - 0.24, y - 0.315, z + 0.9, x + 0.24, y - 0.299, z + 1.75, "#c9a552")
        elif k == "spiral":
            x, y, z0, z1 = v
            s.tube(x, y, z0, z1 + 0.02, 0.09, STEEL, sides=8)
            n = int((z1 - z0) / 0.19)
            for i in range(n):
                a, b, z = 0.42 * i, 0.42 * i + 0.5, z0 + (i + 1) * (z1 - z0) / n
                ring = [(x + 0.08 * math.cos(a), y + 0.08 * math.sin(a)), (x + 1.0 * math.cos(a), y + 1.0 * math.sin(a)), (x + 1.0 * math.cos(b), y + 1.0 * math.sin(b)), (x + 0.08 * math.cos(b), y + 0.08 * math.sin(b))]
                s.solid([(*p, z - 0.05) for p in ring], [(*p, z) for p in ring], "#7d8284")
                if i % 2 == 0:
                    s.rod((*ring[1], z), (*ring[1], z + 0.95), 0.014, STEEL, sides=4)
        elif k == "panel":
            x0, y0, x1, y1, z = v
            s.box(x0, y0, z + 0.02, x1, y1, z + 2.35, "wall")


@_g("base")
def pile_field(s, x0, y0, x1, y1, columns, rows, top, foot, radius=0.21):
    """The point-bearing concrete piles under the foundation box, in an even grid."""
    for i in range(columns):
        for j in range(rows):
            x, y = x0 + (x1 - x0) * i / (columns - 1), y0 + (y1 - y0) * j / (rows - 1)
            s.tube(x, y, foot, top, radius, "base", sides=6)


@_g("base")
def raft_box(s, x0, y0, x1, y1, z0, z1, cells=(5, 5), wall=0.45, levels=()):
    """The watertight concrete box the tower floats on: a raft, outer walls, a grid of deep beams and basement floors."""
    s.box(x0, y0, z0, x1, y1, z0 + 0.9, "base")
    for q in ((x0, y0, x1, y0 + wall), (x0, y1 - wall, x1, y1), (x0, y0 + wall, x0 + wall, y1 - wall), (x1 - wall, y0 + wall, x1, y1 - wall)):
        s.box(q[0], q[1], z0 + 0.89, q[2], q[3], z1, "base")
    deep = levels[0] if levels else z1
    for i in range(1, cells[0]):
        x = x0 + (x1 - x0) * i / cells[0]
        s.box(x - 0.25, y0 + wall - 0.01, z0 + 0.89, x + 0.25, y1 - wall + 0.01, deep - 0.31, "base")
    for j in range(1, cells[1]):
        y = y0 + (y1 - y0) * j / cells[1]
        s.box(x0 + wall - 0.01, y - 0.25, z0 + 0.88, x1 - wall + 0.01, y + 0.25, deep - 0.32, "base")
    for z in levels:
        s.box(x0 + wall - 0.02, y0 + wall - 0.02, z - 0.3, x1 - wall + 0.02, y1 - wall + 0.02, z, "base")


@_g()
def old_offices(s, width, depth, height, ground, storeys, tower, wing=9.0):
    """The insurer's earlier offices on the corner: two plain stone wings of regular windows over a dark shop floor, and
    a stepped tower on the corner."""
    h = (height - ground) / storeys
    s.box(0, 0, 0, wing, depth - 0.01, height, "wall")
    s.box(wing - 0.01, depth - wing, 0, width, depth, height - 0.012, "wall")

    def windows(a, b, z0, n, rows, step, w=1.25, tall=1.75):
        start, L = len(s.verts), math.dist(a, b)
        for r in range(rows):
            for i in range(n):
                x, z = L * (i + 0.5) / n, z0 + r * step + 0.85
                s.box(x - w / 2, -0.012, z, x + w / 2, 0.05, z + tall, "#39424a")
                s.box(x - 0.03, -0.03, z + 0.01, x + 0.03, 0.0, z + tall - 0.01, PALE)
                s.box(x - w / 2 - 0.1, -0.07, z - 0.12, x + w / 2 + 0.1, 0.02, z, "+#d6d0c0")
        _run(s, start, a, b)

    def shops(a, b):
        start, L = len(s.verts), math.dist(a, b)
        s.box(0.03, -0.015, 0.0, L - 0.03, 0.05, ground - 0.7, "#1d2022")
        s.box(-0.3, -1.6, ground - 0.7, L + 0.3, 0.05, ground - 0.35, "#2a2c2d")
        for i in range(int(L / 4) + 1):
            x = min(max(i * 4.0, 0.222), L - 0.222)
            s.box(x - 0.2, -0.05, 0, x + 0.2, 0.04, ground - 0.71, "#3b3e40")
        _run(s, start, a, b)
    t = tower
    windows((0, depth - t), (0, 0), ground, 8, storeys, h)
    windows((width, depth), (t, depth), ground, 8, storeys, h)
    windows((wing, 0.5), (wing, depth - wing), ground, 6, storeys, h)
    windows((wing, depth - wing), (width, depth - wing), ground, 6, storeys, h)
    shops((0, depth), (0, 0))
    shops((width, depth), (0, depth))
    x, y = -0.25, depth - t + 0.25  # the corner tower stands slightly forward and steps in at the top
    zt = height + 2 * h
    s.box(x, y, ground - 0.3, t, depth + 0.25, zt, "wall")
    s.box(x + 0.7, y + 0.7, zt - 0.01, t - 0.7, depth + 0.25 - 0.7, zt + h, "wall")
    s.box(x + 1.5, y + 1.5, zt + h - 0.01, t - 1.5, depth + 0.25 - 1.5, zt + h + 1.4, "wall")
    windows((x, depth + 0.25), (x, y), ground, 1, storeys + 2, h, w=2.6, tall=2.0)
    windows((t, depth + 0.25), (x, depth + 0.25), ground, 1, storeys + 2, h, w=2.6, tall=2.0)
    windows((x + 0.7, depth - 0.45), (x + 0.7, y + 0.7), zt, 1, 1, h, w=2.0, tall=1.7)
    windows((t - 0.7, depth - 0.45), (x + 0.7, depth - 0.45), zt, 1, 1, h, w=2.0, tall=1.7)
    c = (x + t) / 2, y + (depth + 0.25 - y) / 2
    s.rod((*c, zt + h + 1.3), (*c, zt + h + 6), 0.05, STEEL, sides=6)


@_g("wall")
def machine_box(s, x0, y0, x1, y1, z0, z1):
    """What is left of the blank shaft above the terrace: a low grey box with a shallow white roof."""
    s.box(x0, y0, z0, x1, y1, z1, "wall")
    m = (y0 + y1) / 2
    s.solid([(x0 - 0.2, y0 - 0.3, z1), (x1 + 0.2, y0 - 0.3, z1), (x1 + 0.2, y1 + 0.3, z1), (x0 - 0.2, y1 + 0.3, z1)],
            [(x0 - 0.2, m - 0.05, z1 + 0.55), (x1 + 0.2, m - 0.05, z1 + 0.55), (x1 + 0.2, m + 0.05, z1 + 0.55), (x0 - 0.2, m + 0.05, z1 + 0.55)], PALE)
