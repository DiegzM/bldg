"""The Mosque-Cathedral of Cordoba (cordoba-mosque-cathedral): this building's own generators.

Meters, z up. A row of columns, a roof over one aisle or a length of wall is drawn from its own origin and placed by its component's
`position` (and `rotation_deg`): rows that are alike have the very same shape, which the export stores once. So keep repeated rows
exactly alike. Arcades run along +y with their middle at x = 0; walls run along +x with the outside facing -y. Sizes all come from the
components: nothing here is a fact about the building. Faces nobody can see are left out.
"""
import functools
import math

from ..generators import generator

B = "cordoba-mosque-cathedral"
PI = math.pi
TAU = 2 * PI


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


def _weld(draw):
    """Joins the faces of a part at their shared corners, so that its fronts and backs are told apart."""
    @functools.wraps(draw)
    def run(s, *a, **k):
        v0, f0 = len(s.verts), len(s.faces)
        draw(s, *a, **k)
        seen, to, keep = {}, {}, []
        for i in range(v0, len(s.verts)):
            key = tuple(round(c, 4) for c in s.verts[i])
            if key not in seen:
                seen[key] = v0 + len(keep)
                keep.append(s.verts[i])
            to[i] = seen[key]
        s.verts[v0:] = keep
        for n in range(f0, len(s.faces)):
            f = [to[i] for i in s.faces[n]]
            f = [p for i, p in enumerate(f) if p != f[i - 1]]
            s.faces[n] = tuple(f)
            if s.wraps.get(n):
                s.wraps[n] = {to[i]: w for i, w in s.wraps[n].items()}
        bad = [n for n in range(f0, len(s.faces)) if len(set(s.faces[n])) < 3 or len(set(s.faces[n])) < len(s.faces[n])]
        if bad:
            old = {n: w for n, w in s.wraps.items()}
            s.wraps.clear()
            m = 0
            faces, mats = [], []
            for n in range(len(s.faces)):
                if n in bad:
                    continue
                faces.append(s.faces[n])
                mats.append(s.mats[n])
                if n in old:
                    s.wraps[m] = old[n]
                m += 1
            s.faces[:], s.mats[:] = faces, mats
    return run


# ---------------------------------------------------------------------------------------------------------------- small tools

def _face(s, pts, mat, smooth=False):
    keep = [tuple(p) for i, p in enumerate(pts) if math.dist(p, pts[i - 1]) > 1e-6]
    if len(keep) < 3:
        return
    i = len(s.verts)
    s.verts += keep
    s.faces.append(tuple(range(i, i + len(keep))))
    s.mats.append(mat)
    if smooth:
        s.wraps[len(s.faces) - 1] = {}


def _grid(s, rows, mat, smooth=True, pick=None):
    """A curved sheet through rows of points that share their corners. `pick(row, column)` may name another material."""
    i, n = len(s.verts), len(rows[0])
    s.verts += [tuple(p) for r in rows for p in r]
    us, vs = [0.0], [0.0]
    wide = max(rows, key=lambda r: sum(math.dist(p, q) for p, q in zip(r, r[1:])))
    for p, q in zip(wide, wide[1:]):
        us.append(us[-1] + math.dist(p, q))
    for p, q in zip(rows, rows[1:]):
        vs.append(vs[-1] + math.dist(p[n // 2], q[n // 2]))
    for a in range(len(rows) - 1):
        for b in range(n - 1):
            f = [i + a * n + b, i + a * n + b + 1, i + (a + 1) * n + b + 1, i + (a + 1) * n + b]
            pts = [s.verts[k] for k in f]
            keep = [k for m, k in enumerate(f) if math.dist(pts[m], pts[m - 1]) > 1e-6]
            if len(keep) > 2:
                s.faces.append(tuple(keep))
                s.mats.append(pick(a, b) if pick else mat)
                if smooth:
                    s.wraps[len(s.faces) - 1] = {k: (us[(k - i) % n], vs[(k - i) // n]) for k in keep}


def _spin(s, x, y, profile, mat, sides=8, cap=False, turn=0.0, smooth=True):
    """An outline [(radius, height)] spun round an upright axis."""
    _grid(s, [[(x + r * math.cos(TAU * k / sides + turn), y + r * math.sin(TAU * k / sides + turn), z) for k in range(sides + 1)] for r, z in profile], mat, smooth)
    if cap:
        r, z = profile[-1]
        _face(s, [(x + r * math.cos(TAU * k / sides + turn), y + r * math.sin(TAU * k / sides + turn), z) for k in range(sides)], mat)


def _box(s, x0, y0, z0, x1, y1, z1, mat, skip=""):
    """A box without the sides named in `skip`: w e (x low, high), s n (y low, high), b t (bottom, top)."""
    p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    for name, f in (("b", (3, 2, 1, 0)), ("t", (4, 5, 6, 7)), ("s", (0, 1, 5, 4)), ("e", (1, 2, 6, 5)), ("n", (2, 3, 7, 6)), ("w", (3, 0, 4, 7))):
        if name not in skip:
            _face(s, [p[i] for i in f], mat)


def _run(s, start, a, b):
    """What was drawn since `start` along x (outside facing -y, wall line at y = 0) goes to the line from a to b."""
    length = math.dist(a[:2], b[:2]) or 1
    c, n = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    s.verts[start:] = [(a[0] + x * c - y * n, a[1] + x * n + y * c, z) for x, y, z in s.verts[start:]]


def _sheet(s, polygon, holes, f, mat, back=None, reveal=None):
    """A flat drawing (outline and holes, [(u, v)]) laid on a surface: `f(u, v)` is its front, `back(u, v)` the far end of the holes' sides."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    rings = [[p for n, p in enumerate(r) if math.dist(p, r[n - 1]) > 1e-6] for r in [polygon, *holes]]
    flat = [p for r in rings for p in r]
    i = len(s.verts)
    s.verts += [tuple(f(*p)) for p in flat]
    for t in tessellate_polygon([[Vector((u, v, 0)) for u, v in r] for r in rings]):
        s.faces.append(tuple(i + k for k in t))
        s.mats.append(mat)
    if back:
        for r in rings[1:]:
            for m in range(len(r)):
                a, b = r[m], r[(m + 1) % len(r)]
                _face(s, [f(*a), f(*b), back(*b), back(*a)], reveal or mat, smooth=len(r) > 6 and 1 < m < len(r) - 1)


def _ring(shape, at, sill, head, w, n=8, grow=0.0):
    """The outline of an opening, counter-clockwise from the bottom left. `w` is the clear width at the jambs."""
    h = w / 2 + grow
    foot = [(at - h, sill - grow), (at + h, sill - grow)]
    top = head + grow
    if shape == "flat":
        return foot + [(at + h, top), (at - h, top)]
    if shape == "horseshoe":
        a = math.radians(24)
        r = h / math.cos(a)
        zc = top - r
        return foot + [(at + r * math.cos(t), zc + r * math.sin(t)) for t in (-a + (PI + 2 * a) * k / n for k in range(n + 1))]
    if shape == "pointed":
        r, zc = 1.25 * h * 2 * 0.8, None
        c = r - h  # the arcs' centers lie beyond the middle
        rise = math.sqrt(r * r - c * c)
        zc, a = top - rise, math.atan2(rise, c)
        right = [(at - c + r * math.cos(a * k / (n // 2)), zc + r * math.sin(a * k / (n // 2))) for k in range(n // 2 + 1)]
        return foot + right + [(2 * at - u, v) for u, v in right[-2::-1]]
    if shape == "oval":
        return [(at + h * math.cos(TAU * k / 14), (sill + head) / 2 + ((head - sill) / 2 + grow) * math.sin(TAU * k / 14)) for k in range(14)]
    if shape == "lobed":
        return foot + _lobes(at, top - h * 1.05, h, 5, 3)
    zc = max(sill, top - h)
    return foot + [(at + h * math.cos(PI * k / n), zc + h * math.sin(PI * k / n)) for k in range(n + 1)]


def _lobes(u, zc, r, lobes, m, a0=0.0, a1=PI, deep=0.16):
    """Points along a scalloped arch: cusps on the circle of radius r(1 - deep), the hollows reaching radius r."""
    out = []
    for i in range(lobes):
        for k in range(m + (i == lobes - 1)):
            q = k / m
            a = a0 + (a1 - a0) * (i + q) / lobes
            rr = r * (1 - deep + deep * math.sin(PI * q) ** 0.6 if 0 < q < 1 else 1 - deep)
            out.append((u + rr * math.cos(a), zc + rr * math.sin(a)))
    return out


def _arch(s, place, u, zc, r0, r1, a0, n, d0, d1, mats, faces="fbs", limit=None, inner=None):
    """A ring of `n` cut stones round (u, zc), from angle -a0 to 180 + a0 (radians), in the materials `mats` by turns; `place(u, v, d)`.

    `faces`: f the front at depth d0, b the back at d1, s the underside, o the outside. `limit` cuts the ring's outside off that far
    left and right of u. Returns the outer points."""
    def pt(r, k):
        a = -a0 + (PI + 2 * a0) * k / n
        if limit and abs(math.cos(a)) * r > limit:
            r = limit / abs(math.cos(a))
        return (u + r * math.cos(a), zc + r * math.sin(a))
    ins = inner or [pt(r0, k) for k in range(n + 1)]
    step = (len(ins) - 1) // n
    outs = [pt(r1, k) for k in range(n + 1)]
    for k in range(n):
        mat = mats[k % len(mats)] if k != n - 1 or n % 2 else mats[(k) % len(mats)]
        a, b = outs[k], outs[k + 1]
        low = ins[k * step:(k + 1) * step + 1]
        for on, d in (("f", d0), ("b", d1)):
            if on in faces:
                _face(s, [place(*p, d) for p in [*low, b, a]], mat)
        if "s" in faces:
            for p, q in zip(low, low[1:]):
                _face(s, [place(*p, d0), place(*q, d0), place(*q, d1), place(*p, d1)], mat, smooth=True)
        if "o" in faces:
            _face(s, [place(*a, d0), place(*b, d0), place(*b, d1), place(*a, d1)], mat, smooth=True)
    return outs


def _over(s, place, u, outs, half, top, d, mat, foot=None):
    """The wall over an arch ring: from its outer points up to `top`, `half` wide each side of u."""
    pts = [p for p in outs if abs(p[0] - u) < half - 1e-5]
    lo = foot if foot is not None else None
    if len(pts) != len(outs):  # the ring was cut off at the middle of the pier: carry on from there
        k0 = min(i for i, p in enumerate(outs) if abs(p[0] - u) < half - 1e-5)
        pts = [outs[k0 - 1]] + pts + [outs[len(outs) - k0]]
        poly = pts + [(u - half, top), (u + half, top)]
    else:
        z = lo if lo is not None else pts[0][1]
        poly = pts + ([(pts[-1][0], z)] if z < pts[-1][1] - 1e-5 else []) + [(u - half, z), (u - half, top), (u + half, top), (u + half, z)] + ([(pts[0][0], z)] if z < pts[0][1] - 1e-5 else [])
    _sheet(s, poly, [], lambda a, b: place(a, b, d), mat)


def _column(s, x, y, z0, shaft, tone, cap, sides=8, base=None, leaves=True):
    """A column: `shaft` [foot radius, top radius, top height], `cap` {h, w (half width at its top), slab (thickness of the block over
    it), slab_w, tone}, `base` {h, w, tone}."""
    r0, r1, zt = shaft
    z = z0
    if base:
        w = base["w"]
        _box(s, x - w, y - w, z0, x + w, y + w, z0 + base["h"] * 0.4, base["tone"], "b")
        _spin(s, x, y, [(w * 0.98, z0 + base["h"] * 0.4), (w * 0.95, z0 + base["h"] * 0.65), (r0 * 1.05, z0 + base["h"])], base["tone"], sides)
        z = z0 + base["h"]
    _spin(s, x, y, [(r0, z), (r1, zt)], tone, sides)
    h, w = cap["h"], cap["w"]
    c = cap["tone"]
    turn = PI / 8
    q = math.cos(PI / 8)
    if leaves:  # two rings of leaves, the corners drawn out under the block
        rows = []
        for f, a, b in ((0, 1.04, 1.04), (0.34, 1.32, 1.12), (0.36, 1.06, 1.02), (0.7, 1.22, 1.5), (0.72, 1.08, 1.4)):
            rows.append([(x + r1 * (b if k % 2 else a) * math.cos(PI / 4 * k), y + r1 * (b if k % 2 else a) * math.sin(PI / 4 * k), zt + h * f) for k in range(9)])
        rows.append([(x + w * m * math.cos(PI / 4 * k), y + w * m * math.sin(PI / 4 * k), zt + h) for k in range(9) for m in ((1.36 if k % 2 else 0.86),)])
        _grid(s, rows, c, smooth=False)
    else:
        _spin(s, x, y, [(r1 * 1.05, zt), (r1 * 1.12, zt + h * 0.5), (w / q, zt + h)], c, 8, turn=turn)
    if cap.get("slab"):
        e, g = cap.get("slab_w", w), zt + h
        _grid(s, [[(x + k * dx, y + k * dy, zz) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))] for k, zz in ((w * 0.98, g), (e, g + cap["slab"] * 0.7), (e, g + cap["slab"]))], cap.get("slab_tone", c), smooth=False)
        _face(s, [(x + dx * e, y + dy * e, g + cap["slab"]) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], cap.get("slab_tone", c))


# ---------------------------------------------------------------------------------------------------------------- the prayer hall

@_g()
def mqc_arcade(s, n, bay, shaft, cap, low, pier, high, top, wall=0.0, base=None, z0=0.0, red="#a8553d", cream="#d9cba8", tones=("#8f8f92",),
               skip=(), ends=("column", "column"), sides=8, cornice=0.0, gutter=None):
    """The two-tier arcade between two aisles: `n` bays along +y from the first column at y = 0, middle at x = 0.

    `shaft` [foot radius, top radius, top height]; `cap` the capital {h, w, slab, slab_w, tone}; `low` the free lower arch {r, ring, t
    (thickness), drop (degrees below its middle, horseshoe), n (stones)} standing on the capital's block; `pier` {w (along y), t, corbel (height of the roll
    corbels that widen it), n}; `high` the upper arch {spring, r, ring, t, n}; `top` the height of the wall over it. `tones` are the
    shafts' colors by turns, `skip` numbers columns that are missing, `ends` are "column", "half" (an arch end let into a wall) or "none".
    `gutter` is the tone of the channel that lies along the top.
    """
    def place(u, v, d):
        return (d, u, v)
    zb = shaft[2] + cap["h"] + cap.get("slab", 0)
    drop = math.radians(low.get("drop", 0))
    zc = zb + low["r"] * math.sin(drop)
    ht, t = high["t"] / 2, pier["t"] / 2
    for i in range(n + 1):
        kind = ends[0] if i == 0 else ends[1] if i == n else "column"
        y = i * bay
        if kind == "none":
            continue
        if kind == "column" and i not in skip:
            _column(s, 0, y, z0, shaft, tones[i % len(tones)], cap, sides, base)
        w = pier["w"] / 2
        a, b = (y - w if i or kind == "column" else y, y + w if i < n or kind == "column" else y)
        zk = high["spring"] - pier.get("corbel", 0)
        _box(s, -t, a, zb, t, b, zk if pier.get("corbel") else high["spring"], "wall", "tb" if pier.get("corbel") or i not in (0, n) else "b")
        if pier.get("corbel"):  # rolls stepping out from the pier to the thicker wall above
            m = pier.get("n", 3)
            for sx in (-1, 1):
                line = []
                for k in range(m):
                    x, z = t + (ht - t) * k / m, zk + pier["corbel"] * k / m
                    line += [(x, z), (x + (ht - t) / m * 0.95, z + pier["corbel"] / m * 0.35), (x + (ht - t) / m, z + pier["corbel"] / m)]
                line = [line[0]] + [p for p in line[1:]]
                _grid(s, [[(sx * x, v, z) for x, z in line] for v in (a, b)], "wall", smooth=False)
                for v in (a, b):
                    _face(s, [(0, v, zk), *[(sx * x, v, z) for x, z in line], (0, v, high["spring"])], "wall")
    for i in range(n):
        y = (i + 0.5) * bay
        _arch(s, place, y, zc, low["r"], low["r"] + low["ring"], drop, low.get("n", 13), -low["t"] / 2, low["t"] / 2, (red, cream), "fbso", limit=bay / 2)
        outs = _arch(s, place, y, high["spring"], high["r"], high["r"] + high["ring"], 0.0, high.get("n", 15), -ht, ht, (red, cream), "fbs", limit=bay / 2)
        for d in (-ht, ht):
            _over(s, place, y, outs, bay / 2, top, d, "wall")
    for k, y in ((0, 0.0), (1, n * bay)):  # the row's end faces above the last pier
        if ends[k] == "column":
            _face(s, [(-ht, y, high["spring"]), (ht, y, high["spring"]), (ht, y, top), (-ht, y, top)], "wall")
    if gutter:
        _face(s, [(-ht, 0, top), (ht, 0, top), (ht, n * bay, top), (-ht, n * bay, top)], gutter)
    if cornice:  # a small band under the ceiling
        for sx in (-1, 1):
            _box(s, min(sx * ht, sx * (ht + 0.09)), 0, top - cornice, max(sx * ht, sx * (ht + 0.09)), n * bay, top, "+#b89a6a", "sn" + ("e" if sx < 0 else "w"))


@_g("roof")
def mqc_gable_roof(s, width, length, rise, xs=(0,), eave=0.0, z=0.0, over=0.0, ridge=0.09, ends=(True, True), gable="+#cbb994", edge=0.14, hip=(0, 0)):
    """A pitched tile roof over one aisle, ridge along +y; its eave lines at x = 0 and x = `width`. `over` runs it on past the ends,
    `ends` closes its gables, `hip` slopes an end back by that many meters instead, `xs` repeats it over several aisles."""
    for x in xs:
        start = len(s.verts)
        _gable_roof(s, width, length, rise, eave, z, over, ridge, ends, gable, edge, hip)
        s.verts[start:] = [(a + x, b, c) for a, b, c in s.verts[start:]]


def _gable_roof(s, width, length, rise, eave, z, over, ridge, ends, gable, edge, hip):
    m, y0, y1 = width / 2, -over, length + over
    h0, h1 = hip
    for x in (0, width):
        _face(s, [(x, y0, z + eave), (x, y1, z + eave), (m, y1 - h1, z + eave + rise), (m, y0 + h0, z + eave + rise)], "roof")
        if edge:
            _face(s, [(x, y0, z + eave - edge), (x, y1, z + eave - edge), (x, y1, z + eave), (x, y0, z + eave)], "+#8a7a62")
    for on, y, h in ((ends[0], y0, h0), (ends[1], y1, h1)):
        if h:
            _face(s, [(0, y, z + eave), (width, y, z + eave), (m, y + (h if y == y0 else -h), z + eave + rise)], "roof")
        elif on:
            y += 0.04 if y == y0 else -0.04
            _face(s, [(0, y, z + eave - edge), (width, y, z + eave - edge), (width, y, z + eave), (m, y, z + eave + rise), (0, y, z + eave)], gable)
    if ridge:
        s.rod((m, y0 + h0 + 0.015, z + eave + rise), (m, y1 - h1 - 0.015, z + eave + rise), ridge, "roof", sides=4, flat=True)


@_g("wood")
def mqc_ceiling(s, width, length, z, xs=(0,), beam=(0.25, 0.3), spacing=0.75, board="+#8c6a45", band="+#a9764a", frieze=0.0):
    """A flat timber ceiling over one aisle: painted boards at height `z` with beams across, `width` along x from x = 0, `length` along +y."""
    for x in xs:
        start = len(s.verts)
        _ceiling(s, width, length, z, beam, spacing, board, band, frieze)
        s.verts[start:] = [(a + x, b, c) for a, b, c in s.verts[start:]]


def _ceiling(s, width, length, z, beam, spacing, board, band, frieze):
    _face(s, [(0, 0, z), (width, 0, z), (width, length, z), (0, length, z)], board)
    n = max(1, round(length / spacing))
    for i in range(n):
        y = (i + 0.5) * length / n
        _box(s, 0, y - beam[0] / 2, z - beam[1], width, y + beam[0] / 2, z, "wood", "twe")
        _face(s, [(0, y - beam[0] / 4, z - beam[1] - 0.006), (width, y - beam[0] / 4, z - beam[1] - 0.006), (width, y + beam[0] / 4, z - beam[1] - 0.006), (0, y + beam[0] / 4, z - beam[1] - 0.006)], band)
    if frieze:
        for x0, x1, k in ((0, 0.05, "w"), (width - 0.05, width, "e")):
            _box(s, x0, 0, z - beam[1] - frieze, x1, length, z - beam[1] - 0.01, band, k + "ns")


@_g()
def mqc_groins(s, width, length, n, z, rise, xs=(0,), seg=3, rib=None, band=None):
    """Plaster cross vaults over one aisle in `n` bays along +y: springing at height `z`, `rise` high at the middle. `band` tones the
    arches between the bays."""
    for x in xs:
        start = len(s.verts)
        _groins(s, width, length, n, z, rise, seg, rib, band)
        s.verts[start:] = [(a + x, b, c) for a, b, c in s.verts[start:]]


def _groins(s, width, length, n, z, rise, seg, rib, band):
    bay = length / n
    sin = [math.sin(PI / 2 * k / seg) for k in range(-seg, seg + 1)]
    for i in range(n):
        y0 = i * bay
        rows = []
        for a in range(seg * 2 + 1):
            v = sin[a]
            rows.append([((u + 1) * width / 2, y0 + (v + 1) * bay / 2, z + rise * math.sqrt(max(0.0, 1 - min(abs(u), abs(v)) ** 2)) if min(abs(u), abs(v)) < 1 else z)
                         for u in sin])
        _grid(s, rows, "wall")
        for j in (0, 1) if i == n - 1 else (0,):
            y = y0 + j * bay
            arc = [((1 - math.cos(PI * k / 8)) * width / 2, z + rise * math.sin(PI * k / 8)) for k in range(9)]
            if band:
                e = 0.22
                yy = (max(0, y - e), min(length, y + e))
                low = [(width / 2 + (x - width / 2) * 0.985, zz - 0.06) for x, zz in arc]
                _grid(s, [[(x, v, zz) for x, zz in low] for v in yy], band)
                for v in yy:
                    _grid(s, [[(x, v, zz) for x, zz in low], [(x, v, zz + 0.12) for x, zz in arc]], band, smooth=False)
            if rib is not None and (y0 + j * bay in (0, length)):
                _sheet(s, [(0, z - 0.02), (width, z - 0.02)] + [(x, zz) for x, zz in arc[::-1]], [], lambda a, b: (a, y, b), "wall")


@_g()
def mqc_piers(s, at, z0, z1, impost=0.0, tone=None, cap=None, body=None):
    """Plain piers: each [x0, y0, x1, y1] from z0 to z1, with a flat band `impost` high at the top; `cap` tones their tops."""
    for x0, y0, x1, y1 in at:
        _box(s, x0, y0, z0, x1, y1, z1, body or "wall", "bt" if cap else "b")
        if cap:
            _face(s, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], cap)
        if impost:
            _box(s, x0 - 0.07, y0 - 0.07, z1 - impost, x1 + 0.07, y1 + 0.07, z1 - 0.01, tone or "+#cfc09a", "")


@_g("base")
def mqc_floor(s, areas, z=0.0, foot=-0.4, rim=True, under=False, tone=None):
    """Paved floors: each [x0, y0, x1, y1], top at `z`, with sides down to `foot`; `under` closes the underside (a ceiling)."""
    for x0, y0, x1, y1 in areas:
        _box(s, x0, y0, foot, x1, y1, z, tone or "base", "" if under else "b" if rim else "bsenw")


# ---------------------------------------------------------------------------------------------------------------- walls, gates, courtyard

def _leaves(s, u, w, z0, z1, d, tone, stud):
    """Two door leaves with raised plates, at depth d."""
    _face(s, [(u - w / 2, d, z0), (u + w / 2, d, z0), (u + w / 2, d, z1), (u - w / 2, d, z1)], tone)
    for side in (-1, 1):
        for k in range(4):
            a, b = z0 + (z1 - z0) * (k + 0.1) / 4, z0 + (z1 - z0) * (k + 0.9) / 4
            _box(s, u + side * w / 4 - w * 0.19, d - 0.03, a, u + side * w / 4 + w * 0.19, d, b, stud, "n")


@_g()
@_weld
def mqc_wall(s, a, b, z0, z1, t=1.2, openings=(), buttress=(), bands=(), inner=None, top=True, ends=True, slope=None, plinth=0.0, back=True, peak=None, cap=None, end_in=(), end_tone=None):
    """A straight wall from `a` to `b` ([x, y]), its outside on the right-hand side of the way, `t` thick.

    `openings` {at (distance from a), w, sill, head, shape (round, flat, horseshoe, pointed, lobed), kind (window, door, open, blind, grille), tone,
    stud, frame, d}; `buttress` {at, w, d (how far out), top, cap (slope height at the top)}; `bands` {z, h, out}; `slope` [height at a, height at b],
    `peak` [distance, height] the point of a gable, `cap` the tone of the top.
    """
    start, L = len(s.verts), math.dist(a, b)
    h0, h1 = slope or (z1, z1)
    outline = [(0, z0), (L, z0), (L, h1)] + ([tuple(peak)] if peak else []) + [(0, h0)]
    top = top and not peak
    rings, blind = [], []
    for o in openings:
        ring = _ring(o.get("shape", "round"), o["at"], max(o["sill"], z0 + 0.01), o["head"], o["w"], o.get("n", 8))
        (blind if o.get("kind") == "blind" else rings).append((o, ring))
    mid = min(0.5, t * 0.45)
    _sheet(s, outline, [r for _, r in rings + blind], lambda u, v: (u, 0, v), "wall", back=lambda u, v: (u, mid, v))
    if back:
        _sheet(s, outline, [r for _, r in rings], lambda u, v: (u, t, v), inner or "wall", back=lambda u, v: (u, mid, v))
    if top:
        _face(s, [(0, 0, h0), (L, 0, h1), (L, t, h1), (0, t, h0)], cap or "wall")
    if ends:
        for i, (u, h) in enumerate(((0, h0), (L, h1))):  # `end_in`: ends seen from inside, in the inner tone
            _face(s, [(u, 0, z0), (u, t, z0), (u, t, h), (u, 0, h)], (end_tone or inner or "wall") if i in end_in else "wall")
    for o, ring in blind:
        _sheet(s, _ring(o.get("shape", "round"), o["at"], max(o["sill"], z0 + 0.01), o["head"], o["w"], o.get("n", 8), 0.004), [], lambda u, v: (u, mid, v), o.get("tone", "wall"))
    for o, ring in rings:
        kind = o.get("kind", "window")
        if kind == "open":
            continue
        big = _ring(o.get("shape", "round"), o["at"], max(o["sill"], z0 + 0.01), o["head"], o["w"], o.get("n", 8), 0.004)
        if kind == "door":
            _sheet(s, big, [], lambda u, v: (u, mid + 0.06, v), o.get("tone", "#6e5638"))
            _leaves(s, o["at"], o["w"] * 0.96, max(o["sill"], z0 + 0.02), o.get("leaf", o["head"] - 0.05), mid + 0.045, o.get("tone", "#6e5638"), o.get("stud", "#84683f"))
        elif kind == "grille":
            _sheet(s, big, [], lambda u, v: (u, mid + 0.05, v), "#3a3631")
            _lattice(s, ring, mid - 0.02, o.get("tone", "+#cbbd98"), o.get("mesh", 0.32))
        else:
            _sheet(s, big, [], lambda u, v: (u, mid + 0.05, v), "glass")
            u0, u1, v0, v1 = o["at"] - o["w"] / 2, o["at"] + o["w"] / 2, o["sill"], o["head"]
            for k in range(1, o.get("bars", 2)):
                x = u0 + (u1 - u0) * k / o.get("bars", 2)
                _box(s, x - 0.04, mid - 0.02, v0, x + 0.04, mid + 0.04, v1 - (0.12 * o["w"] if o.get("shape", "round") != "flat" else 0.01), "#77716a", "bnt")
        if o.get("frame"):
            f = o["frame"]
            for x0, x1, v0, v1 in ((o["at"] - o["w"] / 2 - f, o["at"] - o["w"] / 2, o["sill"], o["head"]), (o["at"] + o["w"] / 2, o["at"] + o["w"] / 2 + f, o["sill"], o["head"]),
                                   (o["at"] - o["w"] / 2 - f, o["at"] + o["w"] / 2 + f, o["head"], o["head"] + f)):
                _box(s, x0, -0.08, max(v0, z0), x1, 0.0, v1, o.get("frame_tone", "+#cfc3a5"), "n")
    for k in buttress:
        x0, x1 = k["at"] - k["w"] / 2, k["at"] + k["w"] / 2
        _box(s, x0, -k["d"], z0, x1, 0, k["top"], "wall", "bn" + ("t" if k.get("cap") else ""))
        if k.get("cap"):
            z = k["top"]
            _face(s, [(x0, -k["d"], z), (x1, -k["d"], z), (x1, 0, z + k["cap"]), (x0, 0, z + k["cap"])], "wall")
            for x in (x0, x1):
                _face(s, [(x, -k["d"], z), (x, 0, z), (x, 0, z + k["cap"])], "wall")
    for o in bands:
        _box(s, 0 if not ends else -0.0, -o.get("out", 0.1), o["z"], L, 0, o["z"] + o["h"], o.get("tone", "wall"), "n")
    if plinth:
        _box(s, 0, -0.12, z0, L, 0, plinth, "wall", "nb")
    _run(s, start, a, b)


def _lattice(s, ring, d, tone, mesh):
    """A pierced stone screen: crossing flat bars cut to a round-headed or square opening."""
    us, vs = [p[0] for p in ring], [p[1] for p in ring]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)

    def span(v):  # the ring's reach at a height
        xs = []
        for p, q in zip(ring, ring[1:] + ring[:1]):
            if (p[1] - v) * (q[1] - v) < 0:
                xs.append(p[0] + (q[0] - p[0]) * (v - p[1]) / (q[1] - p[1]))
        return (min(xs), max(xs)) if len(xs) > 1 else None
    w = mesh * 0.16
    n = max(2, round((v1 - v0) / mesh))
    for k in range(1, n):
        v = v0 + (v1 - v0) * k / n
        r = span(v)
        if r:
            _face(s, [(r[0], d, v - w), (r[1], d, v - w), (r[1], d, v + w), (r[0], d, v + w)], tone)
    m = max(2, round((u1 - u0) / mesh))
    for k in range(1, m):
        u = u0 + (u1 - u0) * k / m
        vv = [v0 + (v1 - v0) * i / 40 for i in range(1, 40)]
        ok = [v for v in vv if (span(v) or (9e9, -9e9))[0] < u < (span(v) or (9e9, -9e9))[1]]
        if ok:
            _face(s, [(u - w, d - 0.012, v0), (u + w, d - 0.012, v0), (u + w, d - 0.012, max(ok)), (u - w, d - 0.012, max(ok))], tone)


@_g()
def mqc_merlons(s, z, length=0.0, n=0, pitch=1.05, w=0.8, h=0.9, t=0.4, gap=0.25, steps=4, y=0.0):
    """A row of stepped battlements along +x, outer face at y = `y`: `n` of them `pitch` apart, or as many as fit in `length`."""
    if n:
        length = n * pitch
    n = n or max(1, round(length / (w + gap)))
    for i in range(n):
        x = (i + 0.5) * length / n
        left = []
        for k in range(steps):
            u = w / 2 * (1 - k / steps)
            left += [(-u, z + h * k / steps), (-u, z + h * (k + 1) / steps)]
        line = [(x + u, v) for u, v in left] + [(x - u, v) for u, v in left[::-1]]
        for d in (y, y + t):
            _face(s, [(u, d, v) for u, v in line], "wall")
        for p, q in zip(line, line[1:]):
            _face(s, [(p[0], y, p[1]), (q[0], y, q[1]), (q[0], y + t, q[1]), (p[0], y + t, p[1])], "wall")


@_g()
def mqc_crown(s, w, d, h=0.9, n=2):
    """The top of a wall buttress `w` wide standing `d` out from a face at y = 0: a small ledge and `n` battlements in front, one on each side."""
    x, e = w / 2, 0.1
    for x0, y0, x1, y1, skip in ((-x - e, -d - e, x + e, -d, "n"), (-x - e, -d, -x, 0, "nse"), (x, -d, x + e, 0, "nsw")):
        _box(s, x0, y0, -0.28, x1, y1, -0.012, "wall", skip)
    for a, b, k in (((-x, 0), (-x, -d + 0.42), 1), ((-x, -d), (x, -d), n), ((x, -d + 0.42), (x, 0), 1)):
        start, L = len(s.verts), math.dist(a, b)
        mqc_merlons(s, 0, L, w=min(0.8, L / k * 0.8), h=h, t=0.35, gap=L / k - min(0.8, L / k * 0.8))
        _run(s, start, a, b)


@_g()
def mqc_gate(s, w, door, z0=0.0, arch=None, alfiz=0.35, side=None, upper=None, red="#9c4a36", cream="#d8caa6", panel="+#c7b083", carve="+#b59a6c", eave=None, out=0.03, leaf="#7a5c33", stud="#9a7a45", t=0.45, stripe=None):
    """The carved front of a gate, laid on a wall whose face is y = 0 (outside -y), its middle at x = 0, `w` wide.

    `door` {w, h}; `arch` {spring, r, ring, n, drop} the blind horseshoe arch over the lintel; `side` {at, w, sill, head, r} the latticed windows left and
    right under small arches; `upper` {z, h, n, w} a row of crossing blind arches; `eave` {z, h, out} blocks under a small cornice.
    """
    def f(u, v, d):
        return (u, -d, v)
    dw, dh = door["w"] / 2, door["h"]
    top = max([dh + 0.6, (arch["spring"] + arch["r"] + arch["ring"] + alfiz + 0.3) if arch else 0, (upper["z"] + upper["h"] + 0.3) if upper else 0, (eave["z"] if eave else 0)])
    base = [(-w / 2, z0), (-dw, z0), (-dw, dh), (dw, dh), (dw, z0), (w / 2, z0), (w / 2, top), (-w / 2, top)]
    _sheet(s, base, [], lambda u, v: f(u, v, out), "wall")
    for a, b in ((0, 7), (6, 5)):
        _face(s, [f(*base[a], 0), f(*base[b], 0), f(*base[b], out), f(*base[a], out)], "wall")
    _face(s, [f(*base[7], 0), f(*base[6], 0), f(*base[6], out), f(*base[7], out)], "wall")
    _leaves(s, 0, door["w"], z0, dh, -out - 0.006, leaf, stud)
    n = 9  # the flat arch of cut stones over the door
    for k in range(n):
        a, b = -dw * 1.25 + dw * 2.5 * k / n, -dw * 1.25 + dw * 2.5 * (k + 1) / n
        _face(s, [f(a * 0.92, dh + 0.03, out + 0.03), f(b * 0.92, dh + 0.03, out + 0.03), f(b, dh + 0.55, out + 0.03), f(a, dh + 0.55, out + 0.03)], red if k % 2 == 0 else cream)
    if arch:
        dr = math.radians(arch.get("drop", 25))
        zc = arch["spring"] + arch["r"] * math.sin(dr)
        ins = [(arch["r"] * math.cos(q), zc + arch["r"] * math.sin(q)) for q in (-dr + (PI + 2 * dr) * k / 24 for k in range(25))]
        x = arch["r"] + arch["ring"] + 0.12
        zu = zc + x + arch.get("up", 0)
        if alfiz:
            _face(s, [f(-x, dh + 0.56, out + 0.006), f(x, dh + 0.56, out + 0.006), f(x, zu, out + 0.006), f(-x, zu, out + 0.006)], carve)
        _sheet(s, ins, [], lambda u, v: f(u, v, out + 0.014), carve)
        _arch(s, f, 0, zc, arch["r"], arch["r"] + arch["ring"], dr, arch.get("n", 19), out + 0.05, out, (red, cream), "fso")
        x = arch["r"] + arch["ring"] + 0.12
        z = arch["spring"] - 0.05
        zu = zc + x + arch.get("up", 0)
        for x0, x1, v0, v1 in ((-x - alfiz, -x, z, zu + alfiz), (x, x + alfiz, z, zu + alfiz), (-x, x, zu, zu + alfiz)) if alfiz else ():
            s.verts, k = s.verts, len(s.verts)
            _box(s, x0, -out - 0.04, v0, x1, -out, v1, panel, "n")
    if side:
        for m in (-1, 1):
            u = m * side["at"]
            zl = (side["pair"][0] if side.get("pair") else side["sill"]) - 0.75
            q = _ring("horseshoe", u, side["sill"], side["head"], side["w"], 10)
            _sheet(s, _ring("horseshoe", u, side["sill"], side["head"], side["w"], 10, 0.02), [], lambda a, b: f(a, b, out + 0.008), "#4a443c")
            start = len(s.verts)
            _lattice(s, q, -out - 0.02, "#ddd3bf", side["w"] / 6)
            r = side["w"] / 2 / math.cos(math.radians(24))
            _arch(s, f, u, side["head"] - r, r, r + 0.28, math.radians(24), 11, out + 0.042, out, (red, cream), "fso")
            if side.get("pair"):  # two small arches under the window: [sill, head]
                a, b = side["pair"]
                for e in (-0.27, 0.27):
                    _sheet(s, _ring("horseshoe", u + e, a, b, 0.4, 8), [], lambda p, v: f(p, v, out + 0.008), carve)
                    r = 0.2 / math.cos(math.radians(24))
                    _arch(s, f, u + e, b - r, r, r + 0.05, math.radians(24), 7, out + 0.03, out, (red, cream), "fso")
                    for p in (-0.24, 0.24) if e < 0 else (0.24,):
                        _box(s, u + e + p - 0.03, -out - 0.05, a, u + e + p + 0.03, -out, b - r - 0.1, "#cfc6b4", "n")
            for k in range(7):
                q = (side["w"] + 0.7) / 7
                _face(s, [f(u - q * 3.5 + q * j, v, out + 0.02) for j, v in ((k, zl), (k + 1, zl), (k + 1, zl + 0.5), (k, zl + 0.5))], cream if k % 2 else red)
    if upper:
        k, uw, z, h = upper["n"], upper["w"], upper["z"], upper["h"]
        step = uw / k
        _box(s, -uw / 2 - 0.1, -out - 0.012, z - 0.12, uw / 2 + 0.1, -out, z + h + 0.12, panel, "n")
        for i in range(k + 1):
            x = -uw / 2 + i * step
            _box(s, x - 0.06, -out - 0.07, z, x + 0.06, -out - 0.012, z + h * upper.get("col", 0.42), "#cfc6b4", "n")
        for i in range(k - 1):  # each arch springs over the next column but one, so they cross
            _arch(s, f, -uw / 2 + (i + 1) * step, z + h * upper.get("col", 0.42), step - 0.17, step - 0.006, 0, 9, out + 0.045 + 0.012 * (i % 2), out + 0.012, (red, cream), "fso", limit=None)
    if stripe:  # thin flat courses, red and pale by turns
        k, dv = 7, stripe["h"] / 7
        for c in range(k):
            v, u = stripe["z"] + c * dv, stripe["w"] / 2
            _face(s, [f(-u, v, out + 0.012), f(u, v, out + 0.012), f(u, v + dv, out + 0.012), f(-u, v + dv, out + 0.012)], cream if c % 2 else red)
    if eave:
        m = max(2, round(w / 0.55))
        for i in range(m):
            x = -w / 2 + (i + 0.5) * w / m
            _box(s, x - 0.11, -eave["out"] * 0.8, eave["z"] + 0.002, x + 0.11, -out, eave["z"] + eave["h"] * 0.6, "wall", "nt")
        _box(s, -w / 2 - 0.1, -eave["out"], eave["z"] + eave["h"] * 0.6, w / 2 + 0.1, 0, eave["z"] + eave["h"], "wall", "n")


@_g()
def mqc_gallery(s, n, bay, group, pier, column, arch, top, z0=0.0, t=0.7, back=True, alfiz=0.0, red="wall", cream="wall", over=None, ends=(True, True), tones=("#8f8f92",), cornice=0.0, wide=0.0, panel=None, strip=None):
    """A courtyard arcade of `n` arches along +x, outside facing -y: a pier after every `group` arches with columns between them.

    `pier` {w, d (how far it stands out)}; `column` {r, h, cap, slab, w}; `arch` {spring, r, ring, drop, n}; `over` {z, h, w, n} small windows
    of an upper floor, one to an arch. `wide` makes it one group of arches between two half piers, each half as wide as that: repeat it by position."""
    def f(u, v, d):
        return (u, d, v)
    dr = math.radians(arch.get("drop", 0))
    zc = arch["spring"] + arch["r"] * math.sin(dr)
    end, total = wide / 2, wide + n * bay
    for m in (0, 1) if wide else ():
        x0, x1 = (0, end) if not m else (total - end, total)
        _face(s, [(x0, 0, z0), (x1, 0, z0), (x1, 0, top), (x0, 0, top)], "wall")
        _face(s, [(x0, t, z0), (x1, t, z0), (x1, t, top), (x0, t, top)], "wall")
        x = x1 if not m else x0
        _face(s, [(x, 0, z0), (x, t, z0), (x, t, arch["spring"]), (x, 0, arch["spring"])], "wall")
        w = pier["w"] / 2
        u0, u1 = (0, w) if not m else (total - w, total)
        d = pier["d"]
        _box(s, u0, -d, z0, u1, 0, pier["top"], "wall", "bnt" + ("w" if not m else "e"))
        _face(s, [(u0, -d, pier["top"]), (u1, -d, pier["top"]), (u1, 0, pier["top"] + d * 0.9), (u0, 0, pier["top"] + d * 0.9)], "wall")
        _face(s, [(u1 if not m else u0, -d, pier["top"]), (u1 if not m else u0, 0, pier["top"]), (u1 if not m else u0, 0, pier["top"] + d * 0.9)], "wall")
        c = column
        _column(s, x + (0.02 if not m else -0.02), t / 2, z0, [c["r"], c["r"] * 0.92, arch["spring"] - c["cap"] - c["slab"]], tones[0], {"h": c["cap"], "w": c["w"], "slab": c["slab"], "slab_w": t / 2 - 0.01, "tone": c.get("tone", "#cfc5ad")}, 8)
    for i in range(n + 1):
        x = i * bay + end
        if wide and i in (0, n):
            continue
        if (i == 0 and not ends[0]) or (i == n and not ends[1]):
            continue
        if i % group == 0 and not wide:
            _box(s, x - pier["w"] / 2, -pier["d"], z0, x + pier["w"] / 2, t, arch["spring"], "wall", "bt")
            _box(s, x - pier["w"] / 2, -pier["d"], arch["spring"], x + pier["w"] / 2, 0, top - 0.02, "wall", "bn")
        else:
            c = column
            _column(s, x, t / 2, z0, [c["r"], c["r"] * 0.92, arch["spring"] - c["cap"] - c["slab"]], tones[i % len(tones)], {"h": c["cap"], "w": c["w"], "slab": c["slab"], "slab_w": t / 2 - 0.01, "tone": c.get("tone", "#cfc5ad")}, 8)
    for i in range(n):
        x = (i + 0.5) * bay + end
        outs = _arch(s, f, x, zc, arch["r"], arch["r"] + arch["ring"], dr, arch.get("n", 13), 0, t, (red, cream), "fbs" if back else "fs", limit=bay / 2)
        holes = []
        if over:
            holes = [_ring("flat", x, over["z"], over["z"] + over["h"], over["w"])]
        for d in (0, t) if back else (0,):
            k0 = min(j for j, p in enumerate(outs) if abs(p[0] - x) < bay / 2 - 1e-5)
            if k0:
                poly = [outs[k0 - 1]] + outs[k0:len(outs) - k0] + [outs[len(outs) - k0], (x - bay / 2, top), (x + bay / 2, top)]
            else:
                z = arch["spring"]
                poly = outs + [(x - bay / 2, z), (x - bay / 2, top), (x + bay / 2, top), (x + bay / 2, z)]
            _sheet(s, poly, holes if d == 0 else [], lambda u, v: f(u, v, d), panel or "wall", back=(lambda u, v: f(u, v, 0.3)) if holes and d == 0 else None)
        for ring in holes:
            _face(s, [f(u, v, 0.28) for u, v in _ring("flat", x, over["z"], over["z"] + over["h"], over["w"], grow=0.004)], "glass")
        if strip:  # flat strips over the columns
            for a in (x - bay / 2, x + bay / 2):
                a0, a1 = max(a - 0.17, x - bay / 2), min(a + 0.17, x + bay / 2)
                _box(s, a0, -0.06, arch["spring"] + 0.35, a1, 0, top - 0.01, strip, "n")
        if alfiz:
            q, z = arch["r"] + arch["ring"], zc + arch["r"] + arch["ring"] + 0.12
            q = min(q, bay / 2 - 0.06)
            _box(s, x - bay / 2 + 0.02, -0.05, z, x + bay / 2 - 0.02, 0, z + alfiz, strip or "wall", "n")
    _face(s, [f(0, top, 0), f(total, top, 0), f(total, top, t), f(0, top, t)], "wall")
    if cornice:
        _box(s, 0, -0.35, top + 0.006, total, t, top + cornice, "wall", "we")


@_g("roof")
@_weld
def mqc_lean_roof(s, length, depth, low, high, over=0.3, thick=0.15, ceiling=None, rafters=0.0, close=None):
    """A one-way tile roof along +x: eave at y = -`over` and height `low`, top at y = `depth` and height `high`; a flat timber ceiling at `ceiling`;
    `close` walls up its two ends down to that height."""
    k = (high - low) / depth
    a = [(0, -over, low - k * over), (length, -over, low - k * over), (length, depth, high), (0, depth, high)]
    _face(s, a, "roof")
    _face(s, [(x, y, z - thick) for x, y, z in a], "+#8a7a62")
    _face(s, [(x, y, z - q) for (x, y, z), q in ((a[0], thick), (a[1], thick), (a[1], 0), (a[0], 0))], "+#8a7a62")
    for u in (0, length):
        _face(s, [(u, -over, low - k * over - thick), (u, depth, high - thick), (u, depth, high), (u, -over, low - k * over)], "+#8a7a62")
    if close is not None:
        for u in (0.05, length - 0.05):
            _face(s, [(u, 0, close), (u, depth, close), (u, depth, high - thick * 0.5), (u, 0, low - thick * 0.5)], "#cdb27c")
    if ceiling:
        _face(s, [(0, 0, ceiling), (length, 0, ceiling), (length, depth, ceiling), (0, depth, ceiling)], "#7a6147")
        if rafters:
            for i in range(round(length / rafters)):
                x = (i + 0.5) * rafters
                _box(s, x - 0.08, 0, ceiling - 0.18, x + 0.08, depth, ceiling, "#6a523b", "tns")


# ---------------------------------------------------------------------------------------------------------------- the caliph's bays: domes, crossing arches, mihrab

@_g()
def mqc_rib_dome(s, half, spring, rise, skip=3, ring=None, z0=None, rib=(0.3, 0.28), windows=0.0, cup=1.4, lobes=8, shell="+#b08d4f", ribs="+#c9b181", web="+#8a6a3c", corner="+#c2a877", turn=22.5, seg=10):
    """A dome on crossing ribs, seen from below, over a square bay (`half` its half side) with its middle at (0, 0).

    The square turns into an eight-sided ring at height `spring` (corner arches start at `z0`); eight ribs run from each of its corners to the
    `skip`-th next one and rise by `rise`; the eight-sided middle they leave carries a scalloped cup. `windows` is the height of a lit ring wall under the ribs.
    """
    R = half / math.cos(PI / 8)
    t0 = math.radians(turn)

    def pt(k, r=R):
        return (r * math.cos(t0 + TAU * k / 8), r * math.sin(t0 + TAU * k / 8))
    zf = spring - windows
    z0 = zf - half * 0.55 if z0 is None else z0
    for q in range(4):  # the corners: a scalloped arch across each, with the vault behind it
        a, b = pt(2 * q), pt(2 * q + 1)
        cx, cy = half * (1 if q in (0, 3) else -1), half * (1 if q in (0, 1) else -1)
        m = 8
        line = [(a[0] + (b[0] - a[0]) * (0.5 - 0.5 * math.cos(PI * k / m)), a[1] + (b[1] - a[1]) * (0.5 - 0.5 * math.cos(PI * k / m)), z0 + (zf - 0.25 - z0) * math.sin(PI * k / m)) for k in range(m + 1)]
        _grid(s, [line, [(x, y, zf) for x, y, _ in line]], ribs, smooth=False)
        _grid(s, [line, [(x + (cx - x) * 0.55, y + (cy - y) * 0.55, z0 + (z - z0) * 0.75) for x, y, z in line], [(cx, cy, z0 - 0.1)] * (m + 1)], corner)
    if windows:
        for k in range(8):
            a, b = pt(k), pt(k + 1)
            L = math.dist(a, b)

            def f(u, v, d=0.0):
                q = u / L
                x, y = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
                r = math.hypot(x, y)
                return (x + x / r * d, y + y / r * d, v)
            hole = _ring("lobed", L / 2, zf + 0.15, spring - 0.12, L * 0.52)
            _sheet(s, [(0, zf), (L, zf), (L, spring), (0, spring)], [hole], f, shell, back=lambda u, v: f(u, v, 0.25))
            _sheet(s, _ring("lobed", L / 2, zf + 0.15, spring - 0.12, L * 0.52, grow=0.01), [], lambda u, v: f(u, v, 0.24), "~#cdbf97")
            _spin(s, *[c * 0.985 for c in a], [(0.1, zf), (0.09, spring - 0.25), (0.17, spring)], "#c9c2b2", 6)
    d = R * math.cos(PI * skip / 8)
    L2 = R * R - d * d

    def dome(r, up=0.0):
        return spring + (rise + up) * math.sqrt(max(0.0, (R * R - r * r) / L2))
    rows = []
    rc = d / math.cos(PI / 8) if skip < 4 else 0.4
    for i in range(6):
        row = []
        for k in range(17):
            a = t0 + TAU * k / 16
            edge = 1.0 if k % 2 == 0 else math.cos(PI / 8)
            r = (R + (rc - R) * i / 5) * edge
            row.append((r * math.cos(a), r * math.sin(a), dome(R + (rc - R) * i / 5) + (rib[1] * 0.35 if i else -0.03)))
        rows.append(row)
    _grid(s, rows, web)
    for k in range(8):
        a, b = pt(k), pt(k + skip)
        L = math.dist(a, b)
        n = (-(b[1] - a[1]) / L * rib[0] / 2, (b[0] - a[0]) / L * rib[0] / 2)
        lift = 0.006 * (k % 2)
        cols = []
        for i in range(seg + 1):
            q = 0.5 - 0.5 * math.cos(PI * i / seg)
            x, y = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q
            z = dome(math.hypot(x, y)) - lift
            cols.append([(x + n[0], y + n[1], z + rib[1] * 0.5), (x + n[0], y + n[1], z - rib[1] / 2), (x - n[0], y - n[1], z - rib[1] / 2), (x - n[0], y - n[1], z + rib[1] * 0.5)])
        _grid(s, cols, ribs, smooth=False)
    if cup:
        z1 = dome(d)
        n = lobes * 4
        rows = [[(rc * 1.03 * math.cos(t0 + TAU * k / n) * math.cos(PI / 8) / max(math.cos(((TAU * k / n) % (TAU / 8)) - PI / 8), 0.1), rc * 1.03 * math.sin(t0 + TAU * k / n) * math.cos(PI / 8) / max(math.cos(((TAU * k / n) % (TAU / 8)) - PI / 8), 0.1), z1 - 0.08) for k in range(n + 1)]]
        for i in range(1, 5):
            q = i / 4
            row = []
            for k in range(n + 1):
                r = rc * 0.9 * math.cos(PI / 2 * q) * (0.88 + 0.12 * abs(math.sin(PI * k / 4)))
                row.append((r * math.cos(t0 + TAU * k / n), r * math.sin(t0 + TAU * k / n), z1 + 0.15 + (cup - 0.15) * math.sin(PI / 2 * q)))
            rows.append(row)
        _grid(s, rows, shell)


@_g()
def mqc_drum(s, half, z0, z1, rise, sides=8, over=0.3, windows=None, roof="#a9825c", finial=0.0, turn=None, band=0.25, inner=0.0, trim=None, neck=None):
    """What shows of a dome outside: a square (4) or many-sided block with windows under a tiled pyramid roof, middle at (0, 0).

    `windows` {n (to a side), w, sill, head, shape, plain (no lattice)}; `inner` ends the roof as a shelf at the half width of a storey standing on it;
    `trim` tones the edge under the roof; `neck` {h, ball} a stone neck with a ball and a cross, {spike} a stone spike."""
    turn = PI / sides if turn is None else math.radians(turn)
    R = half / math.cos(PI / sides)
    pts = [(R * math.cos(turn + TAU * k / sides), R * math.sin(turn + TAU * k / sides)) for k in range(sides)]
    L = math.dist(pts[0], pts[1])
    for k in range(sides):
        a, b = pts[k], pts[(k + 1) % sides]
        start = len(s.verts)
        holes = []
        if windows:
            m = windows.get("n", 1)
            for i in range(m):
                at = L * (i + 0.5) / m
                holes.append(_ring(windows.get("shape", "horseshoe"), at, windows["sill"], windows["head"], windows["w"]))
        _sheet(s, [(0, z0), (L, z0), (L, z1), (0, z1)], holes, lambda u, v: (u, 0, v), "wall", back=lambda u, v: (u, 0.2, v))
        for h in holes:
            _sheet(s, h, [], lambda u, v: (u, 0.19, v), "#4a453d")
            windows.get("plain") or _lattice(s, h, 0.12, "+#cbbd98", 0.3)
        if band:
            _box(s, -0.05, -0.12, z1 - band, L + 0.05, 0, z1 - 0.01, trim or "wall", "n")
        _run(s, start, a, b)
    e = (half + over) / half
    k0 = [(x * e, y * e, z1 - 0.02) for x, y in pts]
    for k in range(sides):
        if inner:
            q = [(x * inner / half, y * inner / half, z1 + rise) for x, y in (pts[k], pts[(k + 1) % sides])]
            _face(s, [k0[k], k0[(k + 1) % sides], q[1], q[0]], "+" + roof)
            continue
        _face(s, [k0[k], k0[(k + 1) % sides], (0, 0, z1 + rise)], "+" + roof)
    for k in range(sides):
        a, b = pts[k], pts[(k + 1) % sides]
        _face(s, [(*a, z1 - 0.02), (*b, z1 - 0.02), k0[(k + 1) % sides], k0[k]], "+#8a7a62")
    top = z1 + rise
    if neck and neck.get("ball"):
        h, b = neck["h"], neck["ball"]
        _spin(s, 0, 0, [(0.95, top - 0.75), (0.75, top - 0.1), (0.5, top + 0.1), (0.28, top + h - b), (0.42, top + h - b * 0.9)], "wall", 8, smooth=False)
        _spin(s, 0, 0, [(0.0, top + h - b), (b * 0.7, top + h - b * 0.7), (b, top + h), (b * 0.7, top + h + b * 0.7), (0.0, top + h + b)], "#3f4440", 10)
        s.rod((0, 0, top + h + b * 0.9), (0, 0, top + h + b + neck["cross"]), 0.04, "#3f4440", sides=4)
        v = top + h + b + neck["cross"] * 0.7
        s.rod((-0.4, 0, v), (0.4, 0, v), 0.04, "#3f4440", sides=4)
    elif neck:
        h = neck["spike"]
        _spin(s, 0, 0, [(0.7, top - 0.6), (0.62, top + h * 0.12), (0.4, top + h * 0.16), (0.3, top + h * 0.5), (0.42, top + h * 0.55), (0.22, top + h * 0.6), (0.0, top + h * 0.85)], "wall", 8, smooth=False)
        s.rod((0, 0, top + h * 0.8), (0, 0, top + h), 0.03, "#3f4440", sides=4)
    if finial:
        _spin(s, 0, 0, [(0.12, z1 + rise - 0.1), (0.05, z1 + rise + finial * 0.3), (0.16, z1 + rise + finial * 0.5), (0.03, z1 + rise + finial * 0.7), (0.0, z1 + rise + finial)], "#5a564e", 6)


@_g()
def mqc_crossing_arches(s, spans, t, spring, r, ring, upper=None, lobes=5, top=None, shaft=None, cap=None, red="#a8553d", cream="#d9cba8", carve="+#c9b184", tones=("#5c6570", "#9a5a4c"), high=None, wall_t=None, free=False):
    """A screen of scalloped arches along +x, its middle plane at y = 0: `spans` is the list of column places (x).

    Lower arches join neighbors at height `spring` (`r` as share of the half span, `ring` thick); a second set springs from their crowns and
    crosses them; `high` {spring, ring} is a top row of round-headed arches over each span carrying the wall up to `top`. `shaft` [r0, r1, top] and `cap`
    draw the columns below (`free` leaves out the two at the ends, where other arcades have theirs), `upper` {r, top} small columns between the tiers."""
    def f(u, v, d):
        return (u, d, v)
    if shaft:
        for i, x in enumerate(spans):
            if free and i in (0, len(spans) - 1):
                continue
            _column(s, x, 0, 0, shaft, tones[i % len(tones)], cap, 8)
    m = 4
    n = lobes * 2 + 1
    ts = t / 2
    for i, (a, b) in enumerate(zip(spans, spans[1:])):
        u, h = (a + b) / 2, (b - a) / 2
        rr = h * r
        k = lobes * m
        # the lower, scalloped arch: stones are the lobes' halves
        ins = _lobes(u, spring, rr, lobes, m)
        outs = [(u + (rr + ring) * math.cos(PI * q / k), spring + (rr + ring) * math.sin(PI * q / k)) for q in range(k + 1)]
        for q in range(k):
            mat = red if (q // 2) % 2 == 0 else cream
            for d in (-ts - 0.006 * (i % 2), ts + 0.006 * (i % 2)):
                _face(s, [f(*ins[q], d), f(*ins[q + 1], d), f(*outs[q + 1], d), f(*outs[q], d)], mat)
            _face(s, [f(*ins[q], -ts), f(*ins[q + 1], -ts), f(*ins[q + 1], ts), f(*ins[q], ts)], mat)
            _face(s, [f(*outs[q], -ts), f(*outs[q + 1], -ts), f(*outs[q + 1], ts), f(*outs[q], ts)], mat)
    if high:
        zs = high["spring"]
        e = (wall_t or t) / 2
        for i, x in enumerate(spans):  # a small pier or column over each column, up to the high arches
            if free and i in (0, len(spans) - 1):
                continue
            w = high.get("pier", 0.5) / 2
            lo = shaft[2] + cap["h"] + cap.get("slab", 0) if shaft else spring
            _box(s, x - w, -e * 0.92, lo, x + w, e * 0.92, zs, carve, "bt")
        for i, (a, b) in enumerate(zip(spans, spans[1:])):
            u, h = (a + b) / 2, (b - a) / 2
            q = h - high["ring"]
            outs = _arch(s, f, u, zs, q, h - 0.001, 0, 11, -e, e, (red, cream), "fbs", limit=h)
            for d in (-e, e):
                _over(s, f, u, outs, h, top, d, carve, foot=zs)
        # the crossing arches: from the crown of one lower arch over the column to the crown of the next
        for i in range(1, len(spans) - 1):
            a, b = (spans[i - 1] + spans[i]) / 2, (spans[i] + spans[i + 1]) / 2
            u, h = (a + b) / 2, (b - a) / 2
            z = spring + (spans[i] - spans[i - 1]) / 2 * r + ring * 0.6
            rise = min(h, zs + 0.3 * h - z)
            k = 12
            ins = [(u + (h - 0.12) * math.cos(PI * q / k), z + (rise - 0.12) * math.sin(PI * q / k)) for q in range(k + 1)]
            outs = [(u + (h + 0.12) * math.cos(PI * q / k), z + (rise + 0.12) * math.sin(PI * q / k)) for q in range(k + 1)]
            for q in range(k):
                mat = cream if q % 2 else red
                for d in (-ts * 0.8 - 0.006 * (i % 2), ts * 0.8 + 0.006 * (i % 2)):
                    _face(s, [f(*ins[q], d), f(*ins[q + 1], d), f(*outs[q + 1], d), f(*outs[q], d)], mat)
                for line in (ins, outs):
                    _face(s, [f(*line[q], -ts * 0.8), f(*line[q + 1], -ts * 0.8), f(*line[q + 1], ts * 0.8), f(*line[q], ts * 0.8)], mat)


@_g()
def mqc_mihrab(s, w, arch, top, alfiz=0.5, room=None, dado=1.3, blind=None, gold="#b08a3e", blue="#33506a", marble="+#d9d2c1", dark="#5d4a2f", side=()):
    """The mihrab front on a wall whose room side faces -y at y = 0, middle at x = 0, `w` wide up to `top`, and the eight-sided niche behind it.

    `arch` {w (opening), spring, r, ring, n, drop}; `blind` {z, h, n} the row of small three-lobed arches over the frame; `room` {r, h} the niche
    behind; `side` {at, w, h, ring} the two doors beside it."""
    def f(u, v, d):
        return (u, -d, v)
    dr = math.radians(arch.get("drop", 30))
    zc = arch["spring"] + arch["r"] * math.sin(dr)
    hole = [(-arch["w"] / 2, 0), (arch["w"] / 2, 0), (arch["w"] / 2, arch["spring"])] + [(arch["r"] * math.cos(q), zc + arch["r"] * math.sin(q)) for q in (-dr + (PI + 2 * dr) * k / 20 for k in range(21))] + [(-arch["w"] / 2, arch["spring"])]
    doors = [(m * side["at"], _ring("horseshoe", m * side["at"], 0.01, side["h"], side["w"], 10)) for m in (-1, 1)] if side else []
    _sheet(s, [(-w / 2, 0), (w / 2, 0), (w / 2, top), (-w / 2, top)], [], lambda u, v: f(u, v, -0.35), "wall") if False else None
    outer = [(-w / 2, 0)] + hole[:1] + hole[:0:-1] + [(w / 2, 0)][:0]
    poly = [(-w / 2, 0), (-arch["w"] / 2, 0), *hole[:2:-1], (arch["w"] / 2, arch["spring"]), (arch["w"] / 2, 0), (w / 2, 0), (w / 2, top), (-w / 2, top)]
    _sheet(s, poly, [r for _, r in doors], lambda u, v: f(u, v, 0), "wall", back=lambda u, v: f(u, v, -0.5))
    for a, b in zip(hole[1:], hole[2:] + hole[:1]):
        _face(s, [f(*a, 0), f(*b, 0), f(*b, -0.9), f(*a, -0.9)], marble, smooth=True)
    # stones of the arch in turning colors, gold ground with dark leaf work
    tones = (gold, blue, "#c7a75e", "#7c3f32")
    _arch(s, f, 0, zc, arch["r"] + 0.02, arch["r"] + arch["ring"], dr, arch.get("n", 19), 0.05, 0, tones, "fso")
    x, z1 = arch["r"] + arch["ring"] + 0.1, zc + arch["r"] + arch["ring"] + 0.1
    z = arch["spring"] - 0.2
    for q, tone, e in ((0, gold, 0.05), (alfiz * 0.38, blue, 0.062), (alfiz * 0.75, gold, 0.05)):
        k = alfiz * 0.36
        for x0, x1, v0, v1 in ((-x - q - k, -x - q, z, z1 + q + k), (x + q, x + q + k, z, z1 + q + k), (-x - q, x + q, z1 + q, z1 + q + k)):
            _box(s, x0, -e, v0, x1, 0, v1, tone, "n")
    for m in (-1, 1):  # the spandrels
        _face(s, [f(m * x, z1, 0.012), f(m * x, zc + arch["r"] * 0.35, 0.012), f(m * (arch["r"] + arch["ring"]) * 0.99, zc + arch["r"] * 0.35, 0.012), f(m * (arch["r"] + arch["ring"]) * 0.72, zc + (arch["r"] + arch["ring"]) * 0.72, 0.012), f(m * 0.35, z1, 0.012)], "#8f7440")
        _box(s, m * (arch["w"] / 2 + 0.55) - 0.4, -0.04, 0.0, m * (arch["w"] / 2 + 0.55) + 0.4, 0, dado, marble, "nb")  # carved marble slabs
        for k in (0.09, 0.32):
            _spin(s, m * (arch["w"] / 2 + k), -0.12, [(0.09, 0), (0.08, arch["spring"] - 0.35), (0.15, arch["spring"] - 0.02)], "#3f5a4d" if k < 0.2 else "#8a4b41", 8)
    if blind:
        n, z, h = blind["n"], blind["z"], blind["h"]
        ww = 2 * (x + alfiz * 1.1)
        step = ww / n
        _box(s, -ww / 2, -0.012, z - 0.1, ww / 2, 0, z + h + 0.1, marble, "n")
        for i in range(n):
            u = -ww / 2 + (i + 0.5) * step
            _sheet(s, _ring("lobed", u, z, z + h, step * 0.72), [], lambda a, b: f(a, b, 0.02), gold if i % 2 else blue)
            for e in (-1, 1) if i == 0 else (1,):
                _spin(s, u + e * step / 2, -0.05, [(0.05, z), (0.045, z + h * 0.6), (0.08, z + h * 0.7)], "#c9c2b2", 6)
    for u, ring in doors:
        r = side["w"] / 2 / math.cos(math.radians(24))
        _arch(s, f, u, side["h"] - r, r + 0.02, r + side["ring"], math.radians(24), 13, 0.045, 0, tones, "fso")
        q = r + side["ring"] + 0.08
        for x0, x1, v0, v1 in ((u - q - 0.25, u - q, side["h"] - 2 * r, side["h"] + side["ring"] + 0.33), (u + q, u + q + 0.25, side["h"] - 2 * r, side["h"] + side["ring"] + 0.33), (u - q, u + q, side["h"] + side["ring"] + 0.08, side["h"] + side["ring"] + 0.33)):
            _box(s, x0, -0.04, v0, x1, 0, v1, gold, "n")
        _sheet(s, _ring("horseshoe", u, 0.01, side["h"], side["w"], 10, 0.01), [], lambda a, b: f(a, b, -0.45), dark)
    if room:
        r, h = room["r"], room["h"]
        cy = 0.9 + r * math.cos(PI / 8)
        pts = [(r * math.sin(PI / 8 + PI / 4 * k), cy - r * math.cos(PI / 8 + PI / 4 * k)) for k in range(8)]  # the first side but one opens to the hall
        for k in range(7):
            a, b = pts[k], pts[k + 1]
            _face(s, [(*a, 0), (*b, 0), (*b, h), (*a, h)], marble)
            c = [(p[0] * 0.96, cy + (p[1] - cy) * 0.96) for p in (a, b)]
            _face(s, [(*c[0], h - 0.55), (*c[1], h - 0.55), (*c[1], h - 0.4), (*c[0], h - 0.4)], "#8f8068")
        n = 32  # the shell
        rows = []
        for q in (0, 0.35, 0.65, 0.88, 1):
            row = []
            for k in range(n + 1):
                a = TAU * k / n
                rr = r * math.cos(PI / 8) / math.cos((a + PI / 8) % (PI / 4) - PI / 8) * math.cos(PI / 2 * q)
                row.append((rr * math.sin(a), cy - rr * math.cos(a), h + (room.get("rise", r * 0.7) + 0.12 * (k % 2) * math.sin(PI * q)) * math.sin(PI / 2 * q)))
            rows.append(row)
        _grid(s, rows, marble, smooth=False)
        a = arch["w"] / 2
        _face(s, [(pts[7][0], pts[7][1], 0), (-a, 0.9, 0), (-a, 0.9, h), (pts[7][0], pts[7][1], h)], marble)
        _face(s, [(pts[0][0], pts[0][1], 0), (a, 0.9, 0), (a, 0.9, h), (pts[0][0], pts[0][1], h)], marble)
        _sheet(s, [(-a, h), (-a, arch["spring"])] + hole[3:][::-1][:-1] + [(a, arch["spring"]), (a, h)], [], lambda u, v: (u, 0.9, v), marble)
        _face(s, [(x, y, 0.004) for x, y in pts], marble)


# ---------------------------------------------------------------------------------------------------------------- towers

@_g()
@_weld
def mqc_tower(s, tiers, mirror=False, sides=4, dome=None, statue=0.0, roof="#8b8478", finial=0.0, glass=True, lantern=None, spikes=(), scrolls=None):
    """A square tower with its middle at (0, 0), storey on storey. Each of `tiers`: {half, z0, z1, openings (as in a wall, `at` measured from the middle),
    hollow (wall thickness round a room with open arches), cornice {h, out}, blocks (dentils on a side), pilasters {n, w, d}, rail {h, bay}, band [[z, h, out]], merlons {w, h}, flat (no top)}.
    `dome` {r, z, rise, n} a cap with ribs, `statue` the height of a plain figure on top (a stand-in), `finial` a metal rod with balls;
    `lantern` {r, z0, z1} a round storey with buttress piers, `spikes` [[x, y, w, z0, z1]] pointed posts, mirrored to the four corners."""
    for t in tiers:
        h, z0, z1 = t["half"], t["z0"], t["z1"]
        corner = [(-h, -h), (h, -h), (h, h), (-h, h)]
        for k in range(4):
            a, b = corner[k], corner[(k + 1) % 4]
            start = len(s.verts)
            holes = []
            for o in t.get("openings", []):
                if "S" not in o.get("on", "SENW") and "SENW"[k] not in o["on"]:
                    continue
                if "on" in o and "SENW"[k] not in o["on"]:
                    continue
                q = _ring(o.get("shape", "round"), h + o["at"], o["sill"], o["head"], o["w"], o.get("n", 8))
                holes.append((o, q))
            deep = t.get("hollow", 0.6)
            _sheet(s, [(0, z0), (2 * h, z0), (2 * h, z1), (0, z1)], [q for _, q in holes], lambda u, v: (u, 0, v), "wall", back=lambda u, v: (u, deep, v))
            if t.get("hollow"):  # a room inside, seen through its open arches
                _sheet(s, [(deep, z0), (2 * h - deep, z0), (2 * h - deep, z1 - 0.3), (deep, z1 - 0.3)], [q for _, q in holes], lambda u, v: (u, deep, v), "wall")
                for o, q in holes:
                    if o.get("bell"):
                        _spin(s, h + o["at"], deep / 2, [(o["w"] * 0.34, o["sill"] + o["bell"] * 0.35), (o["w"] * 0.27, o["sill"] + o["bell"] * 0.55), (o["w"] * 0.2, o["sill"] + o["bell"] * 0.9), (0.02, o["sill"] + o["bell"])], "#6d6a52", 10)
                        _box(s, h + o["at"] - o["w"] / 2, deep / 2 - 0.08, o["sill"] + o["bell"], h + o["at"] + o["w"] / 2, deep / 2 + 0.08, o["sill"] + o["bell"] + 0.3, "#5a3a26", "ew")
            for o, q in holes:
                if o.get("kind") == "open" or t.get("hollow"):
                    continue
                big = _ring(o.get("shape", "round"), h + o["at"], o["sill"], o["head"], o["w"], o.get("n", 8), 0.004)
                _sheet(s, big, [], lambda u, v: (u, 0.58 if o.get("kind") != "blind" else 0.25, v), "wall" if o.get("kind") == "blind" else o.get("tone", "#37332e"))
                if o.get("bell"):
                    _spin(s, h + o["at"], 0.35, [(o["w"] * 0.34, o["sill"] + o["bell"] * 0.35), (o["w"] * 0.27, o["sill"] + o["bell"] * 0.55), (o["w"] * 0.2, o["sill"] + o["bell"] * 0.9), (0.02, o["sill"] + o["bell"])], "#6d6a52", 10)
            for o, q in holes:
                if o.get("ring"):
                    r = o["w"] / 2 if o.get("shape", "round") == "round" else o["w"] / 2 / math.cos(math.radians(24))
                    drop = 0 if o.get("shape", "round") == "round" else math.radians(24)
                    _arch(s, lambda u, v, d: (u, -d, v), h + o["at"], o["head"] - r, r, r + o["ring"], drop, 9, 0.02, 0, o.get("tones", ("wall",)), "f")
            p = t.get("pilasters")
            if p:
                for i in range(p["n"]):
                    x = h * 2 * i / (p["n"] - 1) if p["n"] > 1 else h
                    x = min(max(x, p["w"] / 2), 2 * h - p["w"] / 2)
                    zt = z1 - (t.get("cornice", {}).get("h", 0))
                    _box(s, x - p["w"] / 2, -p["d"], z0, x + p["w"] / 2, 0, zt, "wall", "bnt")
                    _box(s, x - p["w"] / 2 - 0.07, -p["d"] - 0.07, zt - 0.45, x + p["w"] / 2 + 0.07, 0, zt - 0.1, "wall", "n")
                    _box(s, x - p["w"] / 2 - 0.07, -p["d"] - 0.07, z0, x + p["w"] / 2 + 0.07, 0, z0 + 0.35, "wall", "nb")
            for z, bh, out in t.get("band", []):
                _face(s, [(-out, -out, z), (2 * h + out, -out, z), (2 * h + out, -out, z + bh), (-out, -out, z + bh)], "wall")
                for v in (z, z + bh):
                    _face(s, [(-out, -out, v), (2 * h + out, -out, v), (2 * h, 0, v), (0, 0, v)], "wall")
            c = t.get("cornice")
            if c:
                steps = ((0, 0), (0.35, 0.35), (0.35, 0.5), (1, 0.7), (1, 1))
                line = [(c["out"] * f, z1 - c["h"] + c["h"] * g) for f, g in steps] + [(0, z1 + 0.02)]
                for (o0, v0), (o1, v1) in zip(line, line[1:]):
                    _face(s, [(-o0, -o0, v0), (2 * h + o0, -o0, v0), (2 * h + o1, -o1, v1), (-o1, -o1, v1)], "wall")
                for i in range(t.get("blocks", 0)):
                    x = (i + 0.5) * 2 * h / t["blocks"]
                    _box(s, x - 0.13, -c["out"] * 0.85, z1 - c["h"] * 0.62, x + 0.13, -c["out"] * 0.3, z1 - c["h"] * 0.33, "wall", "nt")
            m = t.get("rail")
            if m:
                e = c["out"] * 0.6 if c else 0
                n = max(2, round((2 * h + 2 * e) / 0.42))
                _box(s, -e, -e, z1 + m["h"] - 0.18, 2 * h + e, -e + 0.22, z1 + m["h"], "wall", "")
                for i in range(n):
                    x = -e + (i + 0.5) * (2 * h + 2 * e) / n
                    _box(s, x - 0.07, -e + 0.04, z1, x + 0.07, -e + 0.18, z1 + m["h"] - 0.17, "wall", "bt")
                for x in (-e, 2 * h + e):
                    if x < 0 or not e:
                        _box(s, x - 0.02, -e - 0.02, z1, x + 0.4, -e + 0.4, z1 + m["h"] + 0.25, "wall", "b")
                        if m.get("ball"):
                            _spin(s, x + 0.19, -e + 0.19, [(0.1, z1 + m["h"] + 0.25), (0.22, z1 + m["h"] + 0.5), (0.2, z1 + m["h"] + 0.72), (0.05, z1 + m["h"] + 1.1), (0, z1 + m["h"] + 1.4)], "wall", 6)
            q = t.get("merlons")
            if q:
                st = len(s.verts)
                mqc_merlons(s, z1, 2 * h, w=q["w"], h=q["h"], t=0.35, gap=q.get("gap", 0.25))
            _run(s, start, a, b)
        if t.get("hollow"):
            d = h - t["hollow"]
            for v in (z0 + 0.05, z1 - 0.3):
                _face(s, [(-d, -d, v), (d, -d, v), (d, d, v), (-d, d, v)], "wall")
        if not t.get("flat"):
            _face(s, [(x, y, z1 + 0.02) for x, y in corner], "+" + roof)
    if scrolls:  # curved fins on the diagonals: {r0 (at the wall), r1 (outer foot), w, z0, z1}
        r0, r1, z0, dz = scrolls["r0"], scrolls["r1"], scrolls["z0"], scrolls["z1"] - scrolls["z0"]
        line = [(r1, z0), (r1, z0 + dz * 0.1)] + [(r0 + (r1 - r0) * p, z0 + dz * q) for p, q in ((0.93, 0.18), (0.72, 0.24), (0.52, 0.34), (0.4, 0.5), (0.36, 0.7), (0.42, 0.82), (0.4, 0.93), (0.25, 1.0))] + [(r0, z0 + dz)]
        for k in range(4):
            c, d = math.cos(PI / 4 + PI / 2 * k), math.sin(PI / 4 + PI / 2 * k)
            q = lambda e, o, v: (e * c - o * d, e * d + o * c, v)
            w = scrolls["w"] / 2
            for m in (-w, w):
                _sheet(s, line + [(r0, z0)], [], lambda e, v: q(e, m, v), "wall")
            for (e0, v0), (e1, v1) in zip(line, line[1:]):
                _face(s, [q(e0, -w, v0), q(e0, w, v0), q(e1, w, v1), q(e1, -w, v1)], "wall")
    if lantern:  # {r, z0, base [r low, r high, z], rail (its top), z1 (cornice), tips, dome (top)}
        r, a0, a1 = lantern["r"], lantern["z0"], lantern["z1"]
        b0, b1, zb = lantern["base"]
        _spin(s, 0, 0, [(b0, a0), (b0, a0 + 0.25), (b0 * 0.95, a0 + 0.35), (b1 * 1.02, zb - 0.3), (b1 * 1.06, zb - 0.2), (b1 * 1.06, zb), (r, zb + 0.01), (r, a1 - 0.6), (r * 1.18, a1 - 0.3), (r * 1.18, a1), (r * 0.86, a1 + 0.06)]
              + [(r * 0.86 * math.cos(PI / 2 * q), a1 + 0.06 + (lantern["dome"] - 0.35 - a1) * math.sin(PI / 2 * q)) for q in (0.25, 0.5, 0.75, 0.92)] + [(0.28, lantern["dome"] - 0.3), (0.34, lantern["dome"]), (0, lantern["dome"])], "wall", 16)
        _spin(s, 0, 0, [(b1, lantern["rail"] - 0.16), (b1, lantern["rail"]), (b1 - 0.2, lantern["rail"]), (b1 - 0.2, lantern["rail"] - 0.16), (b1, lantern["rail"] - 0.16)], "wall", 16)
        for k in range(32):
            c, d = math.cos(TAU * k / 32), math.sin(TAU * k / 32)
            w = 0.16 if k % 4 == 2 else 0.055
            _box(s, (b1 - 0.1) * c - w, (b1 - 0.1) * d - w, zb - 0.01, (b1 - 0.1) * c + w, (b1 - 0.1) * d + w, lantern["rail"] - (0.15 if k % 4 != 2 else -0.12), "wall", "b" if k % 4 == 2 else "bt")
        for k in range(8):
            c, d = math.cos(PI / 4 * k), math.sin(PI / 4 * k)
            q = lambda e, o, v: (e * c - o * d, e * d + o * c, v)
            if k % 2:
                e0, e1, v0, v1 = r * 0.9, r * 1.13, zb + 0.02, a1 - 0.32
                P = [q(e1, -0.2, v0), q(e1, 0.2, v0), q(e1, 0.2, v1), q(e1, -0.2, v1)]
                Q = [q(e0, -0.2, v0), q(e0, 0.2, v0), q(e0, 0.2, v1), q(e0, -0.2, v1)]
                _face(s, P, "wall")
                _face(s, [P[0], P[3], Q[3], Q[0]], "wall")
                _face(s, [P[1], P[2], Q[2], Q[1]], "wall")
            else:
                e = r * 1.012
                _face(s, [q(e, -r * 0.24, zb + 0.9), q(e, r * 0.24, zb + 0.9), q(e, r * 0.24, a1 - 1.2), q(e, -r * 0.24, a1 - 1.2)], "#37332e")
            _spin(s, r * 1.05 * c, r * 1.05 * d, [(0.12, a1 - 0.01), (0.09, a1 + 0.3), (0.16, a1 + 0.5), (0.05, a1 + 0.75), (0, lantern["tips"])], "wall", 5)
    for x, y, w, a0, a1 in spikes:
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            _box(s, i * x - w / 2, j * y - w / 2, a0, i * x + w / 2, j * y + w / 2, a0 + (a1 - a0) * 0.35, "wall", "b")
            _spin(s, i * x, j * y, [(w * 0.42, a0 + (a1 - a0) * 0.35), (w * 0.2, a0 + (a1 - a0) * 0.85), (w * 0.34, a0 + (a1 - a0) * 0.92), (0, a1)], "wall", 6)
    if dome:
        n = dome.get("n", 12)
        rows = [[(dome["r"] * math.cos(PI / 2 * q) * math.cos(TAU * k / n), dome["r"] * math.cos(PI / 2 * q) * math.sin(TAU * k / n), dome["z"] + dome["rise"] * math.sin(PI / 2 * q)) for k in range(n + 1)] for q in (0, 0.25, 0.5, 0.75, 1)]
        _grid(s, rows, "wall")
        top = dome["z"] + dome["rise"]
    else:
        top = lantern["dome"] if lantern else tiers[-1]["z1"]
    if statue:
        h = statue
        _spin(s, 0, 0, [(0.28 * h / 2, top - 0.1), (0.24 * h / 2, top + 0.45 * h), (0.3 * h / 2, top + 0.72 * h), (0.1 * h / 2, top + 0.82 * h), (0.13 * h / 2, top + 0.9 * h), (0.0, top + h)], "#8f8a7c", 8)
        for m in (-1, 1):  # folded wings close to the back, and a staff with a small vane
            _face(s, [(m * 0.03 * h, 0.15 * h, top + 0.8 * h), (m * 0.16 * h, 0.13 * h, top + 0.84 * h), (m * 0.14 * h, 0.16 * h, top + 0.25 * h), (m * 0.03 * h, 0.17 * h, top + 0.3 * h)], "#8f8a7c")
        s.rod((-0.2 * h, -0.08 * h, top), (-0.2 * h, -0.08 * h, top + 2 * h), 0.035, "#4a453c", sides=5)
        _box(s, -0.2 * h, -0.08 * h - 0.012, top + 1.8 * h, -0.2 * h + 0.45, -0.08 * h + 0.012, top + 1.93 * h, "#4a453c")
    if finial:
        s.rod((0, 0, top), (0, 0, top + finial), 0.05, "#6b6251", sides=5)
        for q, r in ((0.3, 0.28), (0.55, 0.22), (0.75, 0.15)):
            _spin(s, 0, 0, [(0, top + finial * q - r), (r, top + finial * q), (0, top + finial * q + r)], "#c2a14e", 8)


# ---------------------------------------------------------------------------------------------------------------- the cathedral

@_g()
def mqc_ribs(s, width, length, z, rise, kind="star", rib=(0.22, 0.25), seg=8, tone="+#d9cfb8", bosses=0.35, gold="#c9a659", ends=(True, True), domical=0.35, n=1, longrise=None, close=None):
    """Late Gothic vaults over `n` bays along +y, each `width` by `length`: a groined shell and ribs on it. `kind` "cross" has the
    diagonals and ridges, "star" adds pairs of ribs from each corner to points on the ridges. Springing at `z`, `rise` high at the middle."""
    def h(u, v):  # u, v in -1..1
        a, b = min(abs(u), abs(v)), max(abs(u), abs(v))
        arch = math.sqrt(max(0.0, 1 - a * a))
        return z + rise * (1 - domical) * arch + rise * domical * arch * (1 - 0.55 * b * b) / 1.0 if a < 1 else z
    if close:  # {on: s|n|w|e, top}: a flat wall over the vault's edge on that side
        m, e = 2 * seg, 0.02
        for k in range(m):
            q = [math.sin(PI / 2 * (j / seg - 1)) for j in (k, k + 1)]
            if close["on"] in "sn":
                v, y = (-1, e) if close["on"] == "s" else (1, n * length - e)
                p = [((u + 1) * width / 2, y, h(u, v) - 0.02) for u in q]
            else:
                u, x = (-1, e) if close["on"] == "w" else (1, width - e)
                p = [(x, (v + 1) * length / 2, h(u, v) - 0.02) for v in q]
            _face(s, [p[0], p[1], (p[1][0], p[1][1], close["top"]), (p[0][0], p[0][1], close["top"])], "wall")
    for i in range(n):
        y0 = i * length

        def at(u, v, up=0.0):
            return ((u + 1) * width / 2, y0 + (v + 1) * length / 2, h(u, v) + up)
        g = [math.sin(PI / 2 * (k / seg - 1)) for k in range(2 * seg + 1)]
        _grid(s, [[at(u, v) for u in g] for v in g], "wall")
        lines = [((-1, -1), (1, 1)), ((-1, 1), (1, -1)), ((-1, 0), (1, 0)), ((0, -1), (0, 1))]
        if i == 0 or True:
            lines += [((-1, -1), (1, -1))] + ([((-1, 1), (1, 1))] if i == n - 1 else [])
        if kind == "star":
            q = 0.42
            for a in (-1, 1):
                for b in (-1, 1):
                    lines += [((a, b), (a * q, 0)), ((a, b), (0, b * q))]
            lines += [((q, 0), (0, q)), ((0, q), (-q, 0)), ((-q, 0), (0, -q)), ((0, -q), (q, 0))]
        for k, (p, q) in enumerate(lines):
            m = seg if math.dist(p, q) > 1.2 else 4
            pts = [at(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for t in ((0.5 - 0.5 * math.cos(PI * c / m)) for c in range(m + 1))]
            dx, dy = pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]
            L = math.hypot(dx, dy)
            nx, ny = -dy / L * rib[0] / 2, dx / L * rib[0] / 2
            low = 0.004 * (k % 5)
            _grid(s, [[(x + nx, y + ny, v + 0.05), (x + nx * 0.7, y + ny * 0.7, v - rib[1] + low), (x - nx * 0.7, y - ny * 0.7, v - rib[1] + low), (x - nx, y - ny, v + 0.05)] for x, y, v in pts], tone, smooth=False)
        if bosses:
            spots = [(0, 0)] + ([(0.42, 0), (-0.42, 0), (0, 0.42), (0, -0.42)] if kind == "star" else [])
            for u, v in spots:
                x, y, zz = at(u, v)
                _spin(s, x, y, [(0, zz - rib[1] - 0.14), (bosses, zz - rib[1] - 0.05), (bosses, zz)], gold, 8)


@_g()
def mqc_barrel(s, width, length, z, rise, n, lunettes=None, cell=(6, 4), band="+#d9d0bb", relief="+#cbb98f", seg=16, inset=0.07):
    """A barrel vault along +y with cross bands between its `n` bays and raised plaster panels, cut by lunettes over the windows.

    `lunettes` {w, h (their crown above the springing)}: half-round pockets on both sides, one to a bay."""
    def pt(a, y, r=1.0):
        return (width / 2 - width / 2 * r * math.cos(a), y, z + rise * r * math.sin(a))
    bay = length / n
    e = 0.35
    al = math.asin(min(1, lunettes["h"] / rise)) if lunettes else 0
    for i in range(n):
        y0, y1 = i * bay + e, (i + 1) * bay - e
        ym = (y0 + y1) / 2
        lo = al if lunettes else 0
        m = 10
        arcs = [lo + (PI - 2 * lo) * k / m for k in range(m + 1)]
        _grid(s, [[pt(a, y0) for a in arcs], [pt(a, y1) for a in arcs]], "wall")
        if lunettes:
            half = lunettes["w"] / 2
            for side in (0, 1):
                def q(a, y):
                    return pt(a if not side else PI - a, y)
                k = 10
                edge = [(ym + half * math.cos(PI * c / k), al * math.sin(PI * c / k)) for c in range(k + 1)]
                _grid(s, [[q(0.0 if False else a, y) for y, a in edge], [((0.0 if not side else width), y, z + rise * math.sin(a) * 0.99) for y, a in edge]], "wall")
                # the vault round the pocket
                top = [q(al, y) for y, a in edge]
                _grid(s, [[q(a, y) for y, a in edge], top], "wall")
                for y_, yy in ((edge[0][0], y1), (edge[-1][0], y0)):
                    _grid(s, [[q(al * c / 3, y_) for c in range(4)], [q(al * c / 3, yy) for c in range(4)]], "wall")
        # raised frames
        for c in range(cell[0]):
            a0, a1 = lo + 0.05 + (PI - 2 * lo - 0.1) * c / cell[0] + 0.03, lo + 0.05 + (PI - 2 * lo - 0.1) * (c + 1) / cell[0] - 0.03
            r = 1 - inset / (width / 2)
            for d in range(cell[1]):
                v0, v1 = y0 + (y1 - y0) * d / cell[1] + 0.1, y0 + (y1 - y0) * (d + 1) / cell[1] - 0.1
                am, vm = (a0 + a1) / 2, (v0 + v1) / 2
                ring = [(a0, v0), (a1, v0), (a1, v1), (a0, v1)]
                inner = [(am + (a - am) * 0.72, vm + (v - vm) * 0.72) for a, v in ring]
                for j in range(4):
                    p, p2, q2, q1 = ring[j], ring[(j + 1) % 4], inner[(j + 1) % 4], inner[j]
                    _face(s, [pt(p[0], p[1], r), pt(p2[0], p2[1], r), pt(q2[0], q2[1], r), pt(q1[0], q1[1], r)], relief)
    for i in range(n + 1):
        y = i * bay
        a0, a1 = max(0, y - e - 0.02), min(length, y + e + 0.02)
        arcs = [PI * k / seg for k in range(seg + 1)]
        r = 1 - 0.16 / (width / 2)
        _grid(s, [[pt(a, a0, r) for a in arcs], [pt(a, a1, r) for a in arcs]], band)
        for v in (a0, a1):
            _grid(s, [[pt(a, v, r) for a in arcs], [pt(a, v, 1.02) for a in arcs]], band, smooth=False)


@_g()
def mqc_oval_dome(s, a, b, ring, rise, z_arch, ribs=16, thick=0.3, rings=3, tone="+#d8cfba", gold="#c4a35c", lantern=None, half=None, seg=6, pend=True):
    """A dome over an oval or round ring ({a, b} half axes) at height `ring`, on four corner pieces (pendentives) over the rectangle `half` [x, y]
    whose arches spring at `z_arch`; raised ribs and rings of plaster. `lantern` {r, h} opens its top."""
    n = 48
    r0 = lantern["r"] / a if lantern else 0.02
    qs = [math.acos(1 - (1 - r0) * k / (seg + 2)) if False else (math.acos(r0) * k / (seg + 2)) for k in range(seg + 3)]
    _grid(s, [[(a * math.cos(q) * math.cos(TAU * k / n), b * math.cos(q) * math.sin(TAU * k / n), ring + rise * math.sin(q)) for k in range(n + 1)] for q in qs], "wall")
    for k in range(ribs):
        t = TAU * k / ribs
        w = 0.22 / a
        rows = []
        for q in qs:
            f = 0.985 * math.cos(q)
            ww = w * (0.35 + 0.65 * math.cos(q)) / max(0.25, math.cos(q))
            rows.append([(a * f * math.cos(t + d), b * f * math.sin(t + d), ring + (rise * 0.985) * math.sin(q)) for d in (-ww, ww)])
        _grid(s, rows, tone)
    for f in range(1, rings + 1):
        q = qs[-1] * f / (rings + 1)
        rows = [[(a * 0.982 * math.cos(p) * math.cos(TAU * k / n), b * 0.982 * math.cos(p) * math.sin(TAU * k / n), ring + rise * 0.982 * math.sin(p)) for k in range(n + 1)] for p in (q - 0.025, q + 0.025)]
        _grid(s, rows, gold if f == rings else tone)
    for e, h0, h1 in ((0.16, -0.45, -0.15), (0.38, -0.15, 0.0)):  # the cornice under it
        rows = [[((a - e_) * math.cos(TAU * k / n), (b - e_) * math.sin(TAU * k / n), ring + h) for k in range(n + 1)] for e_, h in ((0, h0), (e, h0 + 0.05), (e, h1))]
        _grid(s, rows, tone, smooth=False)
    if half and pend:
        hx, hy = half
        for sx in (-1, 1):
            for sy in (-1, 1):
                rows = []
                for i in range(7):
                    p = i / 6
                    row = []
                    for j in range(9):
                        t = PI / 2 * j / 8
                        x1, y1 = a * math.cos(t), b * math.sin(t)
                        # the foot of the piece narrows to the corner; its sides follow the great arches
                        u = p
                        cx, cy = hx, hy
                        zz = z_arch + (ring - 0.4 - z_arch) * math.sin(PI / 2 * u)
                        k = 1 - math.cos(PI / 2 * u)
                        row.append((sx * (cx + (x1 - cx) * k), sy * (cy + (y1 - cy) * k), zz))
                    rows.append(row)
                _grid(s, rows, "wall")
    if lantern:
        r, h = lantern["r"], lantern["h"]
        z = ring + rise * math.sin(qs[-1])
        _spin(s, 0, 0, [(r, z - 0.05), (r, z + h)], tone, 8, smooth=False)
        _spin(s, 0, 0, [(r, z + h), (r * 0.6, z + h + r * 0.7), (0, z + h + r)], "wall", 8)
        for k in range(8):
            t = TAU * (k + 0.5) / 8
            q = r * math.cos(PI / 8) - 0.02
            c, d = math.cos(t), math.sin(t)
            w = r * 0.2
            _face(s, [(q * c - w * d * m, q * d + w * c * m, v) for m, v in ((-1, z + 0.2), (1, z + 0.2), (1, z + h - 0.2), (-1, z + h - 0.2))], "~#e9e2cc")


@_g()
def mqc_flyer(s, at, w=0.9, thick=0.7, cap=0.25, pinnacle=1.6):
    """Flying buttresses: each {x0, z0 (outer end, top), x1, z1 (at the high wall, top), y, foot (z of the pier's foot), pier (its length)}: a pier with a
    pointed top and a quarter arch from it to the wall. x0 may lie on either side."""
    for o in at:
        m = 1 if o["x1"] > o["x0"] else -1
        y0, y1 = o["y"] - w / 2, o["y"] + w / 2
        p = o["pier"]
        xa, xb = o["x0"], o["x0"] + m * p
        _box(s, min(xa, xb), y0, o["foot"], max(xa, xb), y1, o["z0"], "wall", "b")
        c = [((xa + xb) / 2 + i * p / 2 * 1.06, o["y"] + j * w / 2 * 1.06) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if pinnacle:
            for k in range(4):
                _face(s, [(*c[k], o["z0"] + 0.01), (*c[(k + 1) % 4], o["z0"] + 0.01), ((xa + xb) / 2, o["y"], o["z0"] + pinnacle)], "wall")
        x0, x1 = xb, o["x1"]
        n = 7
        zt = lambda x: o["z0"] - 0.1 + (o["z1"] - o["z0"] + 0.1) * (x - x0) / (x1 - x0)
        top = [(x0 + (x1 - x0) * k / n) for k in range(n + 1)]
        low = [(x, min(zt(x) - thick, zt(x1) - thick - (abs(x1 - x0) * 0.75) * (1 - math.sqrt(max(0, 1 - ((x1 - x) / (x1 - x0)) ** 2))))) for x in top]
        for y in (y0, y1):
            _face(s, [(x, y, zt(x)) for x in top[:1] + top[-1:]] + [(x, y, z) for x, z in low[::-1]], "wall")
        _face(s, [(x0, y0, zt(x0)), (x1, y0, zt(x1)), (x1, y1, zt(x1)), (x0, y1, zt(x0))], "wall")
        _grid(s, [[(x, y0, z), (x, y1, z)] for x, z in low], "wall")


@_g()
def mqc_seats(s, length, rows=2, seat=0.72, back=3.4, canopy=0.8, wood="#5a3520", dark="#452716", light="#70462b"):
    """Choir stalls along +x with their backs at y = 0, facing -y: `rows` of seats stepping up, carved backs and a canopy with a pinnacle over each."""
    n = round(length / seat)
    seat = length / n
    for r in range(rows):
        z, y = 0.45 * (rows - 1 - r), -1.15 * r
        _box(s, 0, y - 1.15, 0, length, y, z, wood, "bn") if z else None
        h = back if r == 0 else 1.15
        _box(s, 0, y - 0.12, z, length, y, z + h, wood, "b")
        for i in range(n):
            x = i * seat
            _box(s, x + 0.08, y - 0.55, z + 0.4, x + seat - 0.04, y - 0.12, z + 0.5, light, "n")
            _box(s, max(x, 0.006), y - 0.62, z, x + 0.07, y - 0.12, z + 0.95, dark, "nb")
            if r == 0:
                _face(s, [(x + 0.1, y - 0.135, z + 1.15), (x + seat - 0.05, y - 0.135, z + 1.15), (x + seat - 0.05, y - 0.135, z + 2.3), (x + 0.1, y - 0.135, z + 2.3)], light)
                _box(s, x + 0.006 if i == 0 else x - 0.03, y - 0.26, z + 1.1, x + 0.05, y - 0.12, z + back - 0.3, dark, "nb")
        if r == 0:
            _box(s, -0.02, y - canopy, z + back - 0.35, length + 0.02, y + 0.02, z + back + 0.02, dark, "n")
            for i in range(n):
                x = (i + 0.5) * seat
                q = [(x - seat * 0.32, y - 0.5), (x + seat * 0.32, y - 0.5), (x + seat * 0.32, y - 0.05), (x - seat * 0.32, y - 0.05)]
                for k in range(4):
                    _face(s, [(*q[k], z + back + 0.03), (*q[(k + 1) % 4], z + back + 0.03), (x, y - 0.27, z + back + 1.0)], wood)


@_g()
def mqc_altarpiece(s, w, h, tiers, bays, depth=0.7, stone="#8c3f36", gold="#c0983f", panel="#4f4336", white="#d8d0c0", steps=3, table=True, crown=0.18):
    """A high altar against a wall at y = 0, facing -y, middle at x = 0: `tiers` storeys of `bays` framed panels between columns, a curved top,
    steps and an altar table before it. The panels are plain stand-ins."""
    base = 0.3 * steps + 1.0
    for k in range(steps):
        e = 0.45 * (steps - k)
        _box(s, -w / 2 - e, -depth - 2.0 - e, 0.3 * k, w / 2 + e, 0, 0.3 * (k + 1), white, "nb")
    _box(s, -w / 2, -depth, 0.3 * steps, w / 2, 0, base, stone, "nb")
    th = (h * (1 - crown) - base) / tiers
    bw = w / bays
    for i in range(tiers):
        z = base + i * th
        _box(s, -w / 2, -depth * 0.55, z, w / 2, 0, z + th, stone, "nbt")
        _box(s, -w / 2 - 0.1, -depth - 0.12, z + th - 0.38, w / 2 + 0.1, 0, z + th - 0.08, gold if i % 2 else white, "n")
        for k in range(bays + 1):
            x = -w / 2 + k * bw
            x = min(max(x, -w / 2 + 0.2), w / 2 - 0.2)
            _spin(s, x, -depth * 0.8, [(0.2, z), (0.15, z + 0.3), (0.16, z + th - 0.75), (0.24, z + th - 0.4)], gold, 8)
        for k in range(bays):
            x = -w / 2 + (k + 0.5) * bw
            _sheet(s, _ring("round", x, z + 0.35, z + th - 0.6, bw * 0.55), [], lambda u, v: (u, -depth * 0.55 - 0.03, v), panel)
            _arch(s, lambda u, v, d: (u, -d, v), x, z + th - 0.6 - bw * 0.275, bw * 0.275, bw * 0.275 + 0.12, 0, 8, depth * 0.55 + 0.08, depth * 0.55, (gold,), "fso")
    z = base + tiers * th
    q = h - z
    _sheet(s, [(-w * 0.32, z)] + [(w * 0.32 * math.cos(PI * k / 10), z + q * math.sin(PI * k / 10)) for k in range(11)], [], lambda u, v: (u, -depth * 0.55, v), stone)
    _arch(s, lambda u, v, d: (u, -d, v), 0, z, 1, 1.12, 0, 10, depth * 0.55 + 0.05, depth * 0.55, (gold,), "f") if False else None
    if table:
        _box(s, -1.6, -depth - 1.5, 0.3 * steps, 1.6, -depth - 0.55, 0.3 * steps + 1.0, white, "b")


@_g()
def mqc_pulpit(s, r=0.95, floor=2.0, rail=1.05, post=0.3, roof=5.0, wood="#4b2a1a", light="#6e4227", stone="#b9a58c"):
    """An eight-sided pulpit on a stem with a tiered sounding board over it, middle at (0, 0)."""
    _spin(s, 0, 0, [(post * 2, 0), (post * 2, 0.35), (post, 0.5), (post, floor - 0.6), (r * 0.9, floor)], stone, 8, smooth=False)
    _spin(s, 0, 0, [(r, floor), (r, floor + rail), (r * 1.08, floor + rail), (r * 1.08, floor + rail + 0.1)], wood, 8, smooth=False)
    for k in range(8):
        a = TAU * (k + 0.5) / 8
        q, w = r * math.cos(PI / 8) + 0.02, r * 0.27
        c, d = math.cos(a), math.sin(a)
        _face(s, [(q * c - w * d * m, q * d + w * c * m, v) for m, v in ((-1, floor + 0.15), (1, floor + 0.15), (1, floor + rail - 0.12), (-1, floor + rail - 0.12))], light)
    _spin(s, 0, 0, [(0, roof), (r * 1.3, roof), (r * 1.3, roof + 0.3), (r * 0.9, roof + 0.6), (r * 0.9, roof + 0.9), (r * 0.4, roof + 1.5), (0, roof + 2.2)], wood, 8, smooth=False)


@_g()
def mqc_organ(s, w, h, z, depth=1.2, wood="#6b4527", gold="#bf9a4a", pipe="#a9a79c", towers=3):
    """An organ case on a balcony, facing -y with its back at y = 0, middle at x = 0, foot at `z`."""
    _box(s, -w / 2, -depth, z, w / 2, 0, z + h * 0.32, wood, "n")
    _box(s, -w / 2 - 0.15, -depth - 0.25, z - 0.25, w / 2 + 0.15, 0, z, gold, "n")
    n = towers * 2 - 1
    for k in range(n):
        x0, x1 = -w / 2 + w * k / n, -w / 2 + w * (k + 1) / n
        up = 1.0 if k % 2 == 0 else 0.8
        _box(s, x0, -depth * 0.6, z + h * 0.32, x1, 0, z + h * up, wood, "nb")
        m = 5
        for i in range(m):
            x = x0 + (x1 - x0) * (i + 0.5) / m
            _spin(s, x, -depth * 0.7, [(0.03, z + h * 0.33), ((x1 - x0) / m * 0.42, z + h * 0.42), ((x1 - x0) / m * 0.42, z + h * up - 0.35 - 0.12 * abs(i - 2))], pipe, 6)
        _box(s, x0 - 0.012, -depth * 0.85 - 0.01 * (k % 2), z + h * up - 0.25, x1 + 0.012, 0, z + h * up + 0.05, gold, "n")


# ---------------------------------------------------------------------------------------------------------------- small extras

@_g()
def mqc_frame(s, outer, inner, z0, z1, cap=None):
    """The level frame that fits a square dome into its bay: a ring between two rectangles (half sizes [x, y]), middle at (0, 0)."""
    (a, b), (c, d) = outer, inner
    for x0, y0, x1, y1 in ((-a, -b, a, -d), (-a, d, a, b), (-a, -d, -c, d), (c, -d, a, d)):
        if x1 - x0 > 0.02 and y1 - y0 > 0.02:
            _box(s, x0, y0, z0, x1, y1, z1, "wall", "t" if cap else "")
            if cap:
                _face(s, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], cap)


@_g()
def mqc_steps(s, at, w, n, rise=0.14, run=0.32, z=0.0, foot=-2.0):
    """Low steps in front of doors in a wall at y = 0 (outside -y): `n` steps down from `z`, `w` wide, at each x of `at`."""
    for x in at:
        for i in range(n):
            _box(s, x - w / 2 - 0.1 * i, -run * (i + 1) - 0.25, foot, x + w / 2 + 0.1 * i, -run * i - 0.25 if i else 0.05, z - rise * (i + 1), "wall", "bn")


@_g()
def mqc_stoops(s, ys, w, d, foot, parapet=True):
    """Landings with a flight of steps on one side, in front of gates: laid along +x against a wall at y = 0, outside -y; `ys` their middles."""
    for m in ys:
        _box(s, m - w / 2, -d, foot, m + w / 2, 0, -0.02, "wall", "bn")
        for i in range(9):
            x = m + w / 2 + 0.32 * i
            _box(s, x, -d + 0.05, foot, x + 0.32, 0, -0.02 - 0.19 * (i + 1), "wall", "bnw")
        if parapet:
            _box(s, m - w / 2, -d + 0.02, -0.02, m + w / 2, -d + 0.2, 0.55, "wall", "b")


@_g()
def mqc_balconies(s, xs, z, w, h, frame="#d8ccb0", iron="#3c3a38", pane="glass"):
    """Tall windows with stone frames, a small pediment and an iron balcony, on a wall at y = 0 (outside -y); `z` the balcony floor."""
    for x in xs:
        _face(s, [(x - w / 2, -0.02, z + 0.15), (x + w / 2, -0.02, z + 0.15), (x + w / 2, -0.02, z + h), (x - w / 2, -0.02, z + h)], pane)
        for a, b, v0, v1 in ((-w / 2 - 0.28, -w / 2, z, z + h), (w / 2, w / 2 + 0.28, z, z + h), (-w / 2 - 0.4, w / 2 + 0.4, z + h, z + h + 0.35)):
            _box(s, x + a, -0.14, v0, x + b, 0, v1, "wall", "n")
        _face(s, [(x - w / 2 - 0.4, -0.14, z + h + 0.355), (x + w / 2 + 0.4, -0.14, z + h + 0.355), (x, -0.14, z + h + 0.9)], "wall")
        for m in (-1, 1):
            _face(s, [(x + m * (w / 2 + 0.4), -0.14, z + h + 0.355), (x, -0.14, z + h + 0.9), (x, 0, z + h + 0.9), (x + m * (w / 2 + 0.4), 0, z + h + 0.355)], "wall")
        _box(s, x - w / 2 - 0.45, -0.8, z - 0.18, x + w / 2 + 0.45, 0, z, "wall", "n")
        a, b = x - w / 2 - 0.4, x + w / 2 + 0.4
        n = 9
        for i in range(n + 1):
            u = a + (b - a) * i / n
            _face(s, [(u - 0.02, -0.76, z), (u + 0.02, -0.76, z), (u + 0.02, -0.76, z + 0.95), (u - 0.02, -0.76, z + 0.95)], iron)
        _box(s, a, -0.78, z + 0.95, b, -0.73, z + 1.0, iron, "")
        for u in (a, b):
            _box(s, u - 0.02, -0.75, z + 0.95, u + 0.02, 0, z + 1.0, iron, "n")
            for i in range(3):
                _face(s, [(u, -0.2 - 0.18 * i, z), (u, -0.16 - 0.18 * i, z), (u, -0.16 - 0.18 * i, z + 0.95), (u, -0.2 - 0.18 * i, z + 0.95)], iron)


@_g("roof")
def mqc_hip_roof(s, x0, y0, x1, y1, z, rise, top=None, over=0.35, edge=0.2, ridge=0.1, knob=0.0):
    """A tiled roof sloping to all four sides of a rectangle: `top` is the half length of its ridge (0 a point), along the longer side."""
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + over, (y1 - y0) / 2 + over
    k = max(0.0, abs(hx - hy)) if top is None else top
    a, b = ((cx - k, cy), (cx + k, cy)) if hx >= hy else ((cx, cy - k), (cx, cy + k))
    c = [(cx - hx, cy - hy, z), (cx + hx, cy - hy, z), (cx + hx, cy + hy, z), (cx - hx, cy + hy, z)]
    A, B_ = (*a, z + rise), (*b, z + rise)
    faces = ([c[0], c[1], B_, A], [c[1], c[2], B_], [c[2], c[3], A, B_], [c[3], c[0], A]) if hx >= hy else ([c[0], c[1], A], [c[1], c[2], B_, A], [c[2], c[3], B_], [c[3], c[0], A, B_])
    for f in faces:
        _face(s, f, "roof")
    for p, q in zip(c, c[1:] + c[:1]):
        _face(s, [(p[0], p[1], z - edge), (q[0], q[1], z - edge), q, p], "+#8a7a62")
    _face(s, [(p[0], p[1], z - edge) for p in c], "+#8a7a62")
    if ridge:
        for p, q in zip(c, (A, B_, B_, A) if hx >= hy else (A, A, B_, B_)):
            s.rod(p, q, ridge, "roof", sides=4, flat=True)
        if k:
            s.rod(A, B_, ridge, "roof", sides=4, flat=True)
    if knob:
        _spin(s, cx, cy, [(0.14, z + rise - 0.1), (0.08, z + rise + knob * 0.4), (0.22, z + rise + knob * 0.6), (0.0, z + rise + knob)], "#5a564e", 6)


@_g()
def mqc_arch_ribs(s, xs, y0, y1, z0, rise, w=0.8, thick=0.7, top=None, sides=True, n=12):
    """Pointed stone arches across a nave that runs along x: one at each of `xs`, from y0 to y1, springing at `z0`, on wall piers from the
    floor; with `top` a wall stands on each up to a gable at `top` [eave, ridge]."""
    m, h = (y0 + y1) / 2, (y1 - y0) / 2
    r = 1.3 * h
    c = r - h
    q = rise / math.sqrt(r * r - c * c)
    a1 = math.acos(c / r)
    half = [(m + c - 0 - r * math.cos(a1 * k / n), z0 + q * r * math.sin(a1 * k / n)) for k in range(n + 1)]
    line = half + [(2 * m - y, z) for y, z in half[-2::-1]]
    for x in xs:
        a, b = x - w / 2, x + w / 2
        _grid(s, [[(a, y, z) for y, z in line], [(b, y, z) for y, z in line]], "wall")
        if top:
            poly = line + [(y1, top[0]), (m, top[1]), (y0, top[0])]
            for u in (a, b):
                _sheet(s, poly, [], lambda v, z: (u, v, z), "wall")
        else:
            out = [(m + (y - m) * (1 + thick / h), z0 + (z - z0) * (1 + thick / rise)) for y, z in line]
            for u in (a, b):
                _grid(s, [[(u, y, z) for y, z in line], [(u, y, z) for y, z in out]], "wall", smooth=False)
        for y, e in ((y0, 1), (y1, -1)):
            _box(s, a, min(y, y + e * 0.5), 0, b, max(y, y + e * 0.5), z0, "wall", "b")


@_g("wood")
def mqc_open_roof(s, x0, x1, y0, y1, eave, ridge, spacing=1.4, board="+#7a5a3c"):
    """The inside of a pitched timber roof with its ridge along x: boards on both slopes, rafters and tie beams."""
    m = (y0 + y1) / 2
    for y in (y0, y1):
        _face(s, [(x0, y, eave), (x1, y, eave), (x1, m, ridge), (x0, m, ridge)], board)
    n = max(1, round((x1 - x0) / spacing))
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        for y in (y0, y1):
            p = [(x - 0.08, y, eave - 0.2), (x + 0.08, y, eave - 0.2), (x + 0.08, m, ridge - 0.2), (x - 0.08, m, ridge - 0.2)]
            _face(s, p, "wood")
            for j, k in ((0, 3), (1, 2)):
                _face(s, [p[j], p[k], (p[k][0], p[k][1], p[k][2] + 0.19), (p[j][0], p[j][1], p[j][2] + 0.19)], "wood")
        if i % 3 == 1:
            _box(s, x - 0.13, y0, eave - 0.05, x + 0.13, y1, eave + 0.25, "wood", "ns")


@_g()
def mqc_piers_clustered(s, at, r, z0, z1, impost=0.5, shafts=3):
    """Gothic wall piers: at each [x, y] a bundle of round shafts on a base, with a leafy band where the vault springs."""
    for x, y in at:
        for k in range(8):
            a = TAU * k / 8
            _spin(s, x + r * 0.75 * math.cos(a), y + r * 0.75 * math.sin(a), [(r * 0.42, z0), (r * 0.42, z0 + 0.7), (r * 0.27, z0 + 0.8), (r * 0.27, z1 - impost), (r * 0.42, z1 - 0.05), (r * 0.42, z1)], "wall", 6)
        _spin(s, x, y, [(r * 0.8, z0), (r * 0.8, z1)], "wall", 8)


@_g()
def mqc_ledges(s, runs, z, h, out, blocks=0.0):
    """A molded ledge along the inside of walls, the room on the right-hand side of each run; `blocks` spaces brackets under it."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        line = [(0, z), (0.25 * out, z + 0.2 * h), (0.3 * out, z + 0.45 * h), (0.85 * out, z + 0.62 * h), (out, z + 0.7 * h), (out, z + h), (0, z + h + 0.02)]
        _grid(s, [[(0, -o, v) for o, v in line], [(L, -o, v) for o, v in line]], "wall", smooth=False)
        for i in range(round(L / blocks) if blocks else 0):
            x = (i + 0.5) * L / round(L / blocks)
            _box(s, x - 0.14, -out * 0.75, z + 0.4 * h, x + 0.14, -out * 0.25, z + 0.61 * h, "wall", "nt")
        _run(s, start, a, b)


@_g()
def mqc_strips(s, runs, at, w, d, z0, z1):
    """Flat wall piers with a base and a capital, the room on the right-hand side of each run, at the distances `at` along it."""
    for a, b in runs:
        start = len(s.verts)
        for x in at:
            _box(s, x - w / 2, -d, z0, x + w / 2, 0, z1, "wall", "bnt")
            _box(s, x - w / 2 - 0.1, -d - 0.1, z0, x + w / 2 + 0.1, 0, z0 + 0.8, "wall", "nb")
            _box(s, x - w / 2 - 0.12, -d - 0.12, z1 - 4.6, x + w / 2 + 0.12, 0, z1 - 3.9, "wall", "n")
        _run(s, start, a, b)


@_g()
def mqc_rail(s, runs, z, h=1.1, step=0.45, posts=0.0, spike=0.0, w=0.22):
    """A stone balustrade along each run [[x, y], [x, y]] at height `z`: `posts` apart stand square posts, with a pointed top `spike` high."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        _box(s, 0, 0, z, L, w, z + 0.12, "wall", "b")
        _box(s, 0, 0, z + h - 0.16, L, w, z + h, "wall", "")
        n = round(L / step)
        for i in range(n):
            x = (i + 0.5) * L / n
            _box(s, x - 0.07, 0.04, z + 0.12, x + 0.07, w - 0.04, z + h - 0.16, "wall", "bt")
        m = round(L / posts) if posts else 0
        for i in range(m + 1 if m else 0):
            x = i * L / m
            _box(s, x - 0.3, -0.12, z, x + 0.3, 0.48, z + h + 0.15, "wall", "b")
            if spike:
                _spin(s, x, 0.18, [(0.26, z + h + 0.15), (0.3, z + h + 0.45), (0.14, z + h + 0.55), (0.0, z + h + 0.15 + spike)], "wall", 6)
        _run(s, start, a, b)


@_g()
def mqc_spurs(s, xs, w, pier, y1, z0, top, foot, dip, wall, strip):
    """Buttress piers in a row before a high wall, each joined to it by a low wall: at each of `xs` a pier from y = 0 to `pier` with a gabled top at `top`,
    then a wall from height `foot` that sinks to `dip` and climbs to `wall` at y1, where a flat strip [out, top] runs on up the wall."""
    for x in xs:
        a, b = x - w / 2, x + w / 2
        _box(s, a, 0, z0, b, pier, top, "wall", "bt")
        _box(s, a - 0.12, -0.12, top - 1.1, b + 0.12, pier + 0.12, top - 0.85, "wall", "")
        _face(s, [(a - 0.08, -0.08, top), (b + 0.08, -0.08, top), (b + 0.08, pier / 2, top + 0.7), (a - 0.08, pier / 2, top + 0.7)], "wall")
        _face(s, [(a - 0.08, pier + 0.08, top), (b + 0.08, pier + 0.08, top), (b + 0.08, pier / 2, top + 0.7), (a - 0.08, pier / 2, top + 0.7)], "wall")
        for u in (a - 0.08, b + 0.08):
            _face(s, [(u, -0.08, top), (u, pier + 0.08, top), (u, pier / 2, top + 0.7)], "wall")
        n, c, e = 6, a + 0.12, b - 0.12
        line = []
        for i in range(n + 1):
            q = i / n
            line.append((pier + (y1 - pier) * q, (top - 1.4) * (1 - q) ** 2 + 2 * q * (1 - q) * dip + wall * q * q))
        for u in (c, e):
            _grid(s, [[(u, y, foot) for y, _ in line], [(u, y, v) for y, v in line]], "wall", smooth=False)
        _grid(s, [[(c - 0.08, y, v) for y, v in line], [(e + 0.08, y, v) for y, v in line]], "wall", smooth=False)
        _box(s, c, y1 - strip[0], wall - 1.0, e, y1, strip[1], "wall", "bn")


@_g()
def mqc_dormers(s, at, w=1.0, h=1.2, d=2.4, roof="#a9825c"):
    """Small roof dormers: each [x, y, z], the middle of its front sill, looking towards -y."""
    for x, y, z in at:
        a, b = x - w / 2, x + w / 2
        poly = [(a, z), (b, z), (b, z + h), (x, z + h + w * 0.42), (a, z + h)]
        _sheet(s, poly, [], lambda u, v: (u, y, v), "wall")
        _face(s, [(x - w * 0.28, y - 0.02, z + 0.3), (x + w * 0.28, y - 0.02, z + 0.3), (x + w * 0.28, y - 0.02, z + h - 0.1), (x - w * 0.28, y - 0.02, z + h - 0.1)], "#3a2f28")
        for u, m in ((a, -1), (b, 1)):
            _face(s, [(u, y, z - 0.3), (u, y + d, z - 0.3), (u, y + d, z + h), (u, y, z + h)], "wall")
            _face(s, [(u + m * 0.15, y - 0.15, z + h - 0.1), (u + m * 0.15, y + d, z + h - 0.1), (x, y + d, z + h + w * 0.42 + 0.05), (x, y - 0.15, z + h + w * 0.42 + 0.05)], "+" + roof)


@_g()
def mqc_gate_ring(s, r, ring, head, n, d, red="#9c4a36", cream="#d8caa6", drop=24):
    """The cut stones round a horseshoe opening of radius `r` whose crown is at `head`, on a wall at y = 0 (outside -y), standing `d` proud."""
    _arch(s, lambda u, v, q: (u, -q, v), 0, head - r, r + 0.01, r + ring, math.radians(drop), n, d, 0, (red, cream), "fso")


@_g()
def mqc_figures(s, at, urns=(), tone="+#c9bb9a"):
    """Plain stand-ins: `at` standing figures [x, y, z, height] and `urns` [x, y, z, height], turned on a lathe."""
    for x, y, z, h in at:
        _spin(s, x, y, [(0.17 * h, z), (0.17 * h, z + 0.08 * h), (0.13 * h, z + 0.09 * h), (0.11 * h, z + 0.45 * h), (0.14 * h, z + 0.72 * h), (0.05 * h, z + 0.82 * h), (0.075 * h, z + 0.9 * h), (0, z + h)], tone, 7)
    for x, y, z, h in urns:
        _spin(s, x, y, [(0.2 * h, z), (0.2 * h, z + 0.15 * h), (0.08 * h, z + 0.22 * h), (0.24 * h, z + 0.55 * h), (0.12 * h, z + 0.7 * h), (0.16 * h, z + 0.78 * h), (0, z + h)], tone, 6)


@_g()
def mqc_panel(s, w, h, grid=0.0, t=0.18, foot=-0.4, wood="#4a3020", dark="#2e2019"):
    """What closes an arch from inside it: a plain wall `w` wide and `h` high, or with `grid` a wooden screen of crossing laths that far apart."""
    if not grid:
        _box(s, -w / 2, 0, foot, w / 2, t, h, "wall", "b")
        return
    n, m = round(w / grid), round(h / grid)
    for i in range(n + 1):
        x = -w / 2 + i * w / n
        for y in (0, 0.06):
            _face(s, [(x - 0.05, y, foot), (x + 0.05, y, foot), (x + 0.05, y, h), (x - 0.05, y, h)], wood)
    for i in range(1, m + 1):
        z = i * h / m
        _face(s, [(-w / 2, 0.03, z - 0.05), (w / 2, 0.03, z - 0.05), (w / 2, 0.03, z + 0.05), (-w / 2, 0.03, z + 0.05)], wood)
    _box(s, -0.09, -0.04, foot, 0.09, 0.1, h, dark, "bt")


@_g()
def mqc_grille_rails(s, runs, z, doors=(), h=1.0, step=0.2, iron="#33302e", door="#4a3323", w=1.3, dh=2.5):
    """Iron railings along runs [[x, y], [x, y]] standing on height `z`, and plain wooden doors [x, y] on the wall behind them (outside -y)."""
    for a, b in runs:
        start, L = len(s.verts), math.dist(a, b)
        n = round(L / step)
        for i in range(n + 1):
            x = i * L / n
            _face(s, [(x - 0.012, 0, z), (x + 0.012, 0, z), (x + 0.012, 0, z + h), (x - 0.012, 0, z + h)], iron)
        _box(s, 0, -0.03, z + h, L, 0.03, z + h + 0.05, iron, "")
        _run(s, start, a, b)
    for x, y in doors:
        _box(s, x - w / 2 - 0.15, y - 0.04, z, x + w / 2 + 0.15, y + 0.1, z + dh + 0.15, "+#cbb78c", "nb")
        _box(s, x - w / 2, y - 0.055, z + 0.02, x + w / 2, y, z + dh, door, "nb")


@_g("roof")
def mqc_corners(s, hx, hy, half, z0, z1, edge=0.25):
    """The four sloping corners between a rectangle (half sizes `hx`, `hy`, at height `z0`) and an eight-sided drum of half width `half` standing in it."""
    q = half * math.tan(PI / 8)
    for i in (-1, 1):
        for j in (-1, 1):
            p, a, b = (i * hx, j * hy, z0), (i * hx, j * q, z0), (i * q, j * hy, z0)
            a1, b1 = (i * (half - 0.02), j * q, z1), (i * q, j * (half - 0.02), z1)
            for f in ((p, a, a1), (p, a1, b1), (p, b1, b)):
                _face(s, f, "roof")
            for u, v in ((p, a), (p, b)):
                _face(s, [u, v, (v[0], v[1], z0 - edge), (u[0], u[1], z0 - edge)], "+#8a7a62")


@_g()
def mqc_portal(s, w, h, pier, top, d=0.3, shape="round", crown=1, niches=0, z0=-0.6, ogee=0, leaf="#5d4227", stud="#7a5a35"):
    """A plain later doorway on a wall whose face is y = 0 (outside -y): a door `w` wide and `h` high in an arch, flat piers `pier` wide at its sides that carry a
    cornice at `top`, with `crown` a gable over it, with `niches` two small niches between the piers, with `ogee` a Gothic hood over the arch that ends in a point."""
    out = w / 2 + 0.25 + (pier + 0.9 if niches else pier) + pier * (1 if niches else 0)
    f = lambda u, v, e: (u, -e, v)
    ring = _ring(shape, 0, z0, h, w, 12)
    holes = [ring] + [_ring("round", m * (w / 2 + 0.25 + pier + 0.45), 1.6, 3.4, 0.6, 6) for m in ((-1, 1) if niches else ())]
    _sheet(s, [(-out, z0 - 0.01), (out, z0 - 0.01), (out, top), (-out, top)], holes, lambda u, v: f(u, v, d * 0.4), "wall", back=lambda u, v: f(u, v, 0.02))
    for q in holes:
        _sheet(s, q, [], lambda u, v: f(u, v, 0.021), "wall")
    _leaves(s, 0, w * 0.97, 0.0, h * 0.72, -0.04, leaf, stud)
    for u in (-out, out):
        _face(s, [f(u, z0, 0), f(u, z0, d * 0.4), f(u, top, d * 0.4), f(u, top, 0)], "wall")
    xs = [w / 2 + 0.25 + pier / 2] + ([out - pier / 2] if niches else [])
    for m in (-1, 1):
        for x in xs:
            _box(s, m * x - pier / 2, -d, z0, m * x + pier / 2, -d * 0.4, top - 0.7, "wall", "bn")
            _box(s, m * x - pier / 2 - 0.08, -d - 0.08, top - 1.05, m * x + pier / 2 + 0.08, -d * 0.4, top - 0.7, "wall", "n")
    _box(s, -out - 0.1, -d - 0.05, top - 0.7, out + 0.1, 0, top - 0.3, "wall", "n")
    _box(s, -out - 0.3, -d - 0.3, top - 0.3, out + 0.3, 0, top, "wall", "n")
    if ogee:
        a, b = w / 2 + 0.05, h + 0.75
        side = [(a, h * 0.62), (a * 0.98, h * 0.78), (a * 0.72, h * 0.93), (a * 0.3, h * 1.04), (0, b)]
        for m in (-1, 1):
            for p, k in zip(side, side[1:]):
                _box_pts = [(m * p[0], p[1]), (m * k[0], k[1]), (m * (k[0] + 0.02 if k[0] else 0), k[1] + 0.2), (m * (p[0] + 0.2), p[1] + 0.06)]
                _face(s, [f(x, v, d) for x, v in _box_pts], "wall")
                for i in range(4):
                    x, y = _box_pts[i], _box_pts[(i + 1) % 4]
                    _face(s, [f(*x, d), f(*y, d), f(*y, d * 0.4), f(*x, d * 0.4)], "wall")
    if crown:
        p = [(-out * 0.8, top), (out * 0.8, top), (0, top + out * 0.42)]
        _face(s, [f(u, v, d) for u, v in p], "wall")
        for a, b in ((0, 2), (2, 1)):
            _face(s, [f(*p[a], d), f(*p[b], d), f(*p[b], 0), f(*p[a], 0)], "wall")
