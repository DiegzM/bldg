"""St. Andrew Catholic Church, Pasadena (pasadena-st-andrews): this building's own generators.

Everything is drawn in the model's own frame (x east, y north, z up, meters; z = 0 is the pavement at the foot of the
tower, the church floor is at 1.4). A wall run goes from `a` to `b` with its outside on the right-hand side.
Whatever is laid on a surface stands at least 6 mm proud of it; parts that meet tuck inside each other or stop short.
"""
import math

from ..generators import arc, generator, molding

B = "pasadena-st-andrews"
WOOD, DARK, IRON, WHITE, GOLD = "#4a2a1a", "#2e1c12", "#1f1c1a", "#ebe5d8", "#c79a3e"
LATTICE, GLASS, BLUE = "#d8cdb8", "#1b2430", "~#2f49b8"
CIRCLE = [(math.cos(2 * math.pi * i / 24), math.sin(2 * math.pi * i / 24)) for i in range(24)]


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


def _run(s, start, a, b):
    """What was drawn since `start` along x (outside at y = 0, facing -y) goes to the line from a to b."""
    length = math.dist(a, b)
    c, n = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    s.verts[start:] = [(a[0] + x * c - y * n, a[1] + x * n + y * c, z) for x, y, z in s.verts[start:]]


def _hole(o, grow=0.0, sill=None):
    """The edge of an opening from its lower left corner up, over and down. `top`: flat, round, or full (a circle)."""
    h, z0, z1, at = o["w"] / 2 + grow, o.get("sill", 0) - grow if sill is None else sill, o["head"] + grow, o["at"]
    kind = o.get("top", "round")
    if kind == "full":
        return [(at - h * c, (o["sill"] + o["head"]) / 2 + h * n) for c, n in CIRCLE]
    if kind == "flat":
        return [(at - h, z0), (at - h, z1), (at + h, z1), (at + h, z0)]
    return [(at - h, z0)] + [(at - h * math.cos(math.pi * i / 16), z1 - h + h * math.sin(math.pi * i / 16)) for i in range(17)] + [(at + h, z0)]


def _holed(s, rings, y0, y1, mat, inner=None, reveal=None, cut=0):
    """A flat sheet between y0 and y1 with holes: the first ring is the outline, whose first `cut` points after the
    corner run round openings that start at its foot."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    tri = tessellate_polygon([[Vector((x, z, 0)) for x, z in r] for r in rings])
    a, n = len(s.verts), sum(map(len, rings))
    s.verts += [(x, y, z) for y in (y0, y1) for r in rings for x, z in r]
    s.faces += [tuple(a + i for i in t) for t in tri] + [tuple(a + n + i for i in t) for t in tri]
    s.mats += [mat] * len(tri) + [inner or mat] * len(tri)
    first = 0
    for k, r in enumerate(rings):
        for i in range(len(r)):
            j = (i + 1) % len(r)
            s.faces.append((a + first + i, a + first + j, a + n + first + j, a + n + first + i))
            s.mats.append((reveal or mat) if k or 1 <= i < cut else mat)
        first += len(r)


def _lattice(s, o, y, inner=True):
    """A pierced screen of small round-headed openings with colored glass behind, as in every window of the church."""
    cols, rows = o.get("grid", [4, 8])
    h, sill, head = o["w"] / 2 - 0.01, o["sill"] + 0.01, o["head"] - 0.01
    ring = _hole(dict(o, w=2 * h, sill=sill, head=head))
    cw, rh = 2 * h / cols, (head - sill) / rows
    holes = []
    for i in range(cols):
        for j in range(rows):
            x, z, bw, bh = o["at"] - h + cw * (i + 0.5), sill + rh * j + rh * 0.12, cw * 0.36, rh * 0.8
            edge = abs(x - o["at"]) + bw
            limit = head if o.get("top", "round") == "flat" else head - h + math.sqrt(max(0, h * h - edge * edge)) - 0.03
            top = min(z + bh, limit)
            if o.get("top") == "full":
                z = max(z, sill + h - math.sqrt(max(0, h * h - edge * edge)) + 0.03)
            if top - z < 0.14:
                continue
            r = min(bw, top - z - 0.02)
            holes.append([(x - bw, z), (x - bw, top - r)] + [(x - bw * math.cos(math.pi * k / 4), top - r + r * math.sin(math.pi * k / 4)) for k in (1, 2, 3)] + [(x + bw, top - r), (x + bw, z)])
    _holed(s, [ring] + holes, y, y + 0.07, LATTICE)
    s.prism(ring, y + 0.09, y + 0.10, GLASS)
    if inner:
        s.prism(ring, y + 0.115, y + 0.125, o.get("glow", BLUE))


def _door(s, o, y, z0):
    """A pair of paneled doors with round bosses."""
    h, sill, head = o["w"] / 2, max(o.get("sill", 0), z0), o["head"]
    rows = o.get("rows", 4)
    s.box(o["at"] - h + 0.005, y, sill + 0.004, o["at"] + h - 0.005, y + 0.08, head - 0.004, WOOD)
    leaves = 2 if o["w"] > 1.3 else 1
    lw = 2 * h / leaves
    for i in range(leaves):
        for j in range(rows):
            cx, ph = o["at"] - h + lw * (i + 0.5), (head - sill) / rows
            cz = sill + ph * (j + 0.5)
            for y0, y1 in ((y - 0.025, y - 0.0), (y + 0.08, y + 0.105)):
                a, b, c, d = cx - lw * 0.38, cx + lw * 0.38, cz - ph * 0.38, cz + ph * 0.38
                s.box(a, y0, c, b, y1, d, DARK)
                r = min(lw, ph) * 0.2
                yy = (y0 - 0.02, y0) if y0 < y else (y1, y1 + 0.02)
                s.prism([(cx + r * u, cz + r * v) for u, v in CIRCLE[::2]], yy[0], yy[1], WOOD)


def _gate(s, o, y, z0):
    """An iron gate under an arch: bars, a lock rail with rings, and a pierced fan above."""
    h, sill, head, at = o["w"] / 2, max(o.get("sill", 0), z0), o["head"], o["at"]
    spring = head - h
    n = 14
    for i in range(1, n):
        x = at - h + 2 * h * i / n
        s.box(x - 0.012, y, sill + 0.02, x + 0.012, y + 0.024, spring + math.sqrt(max(0, h * h - (x - at) ** 2)) - 0.02, IRON)
    for z in (sill + 0.1, sill + 1.05, sill + 1.25, spring - 0.12, spring):
        s.box(at - h + 0.01, y - 0.012, z, at + h - 0.01, y + 0.036, z + 0.04, IRON)


@_g()
def masonry(s, runs, lining=None, reveal=None):
    """Straight walls with real openings.

    Each run: `a`, `b` (outside on the right going from a to b), `t`, `top` (a height or a drawn top line [[x, z], ...]),
    optional `z0` (foot) and `openings`: `at` (along the run), `w`, `sill`, `head`, `top` (round, flat, full), `fill`
    (lattice with `grid` and `glow`, glass, door, gate, open, blind), `set` (how deep the filling sits), `frame`
    [width, depth] and `sillstone`. An opening that starts at the foot of the wall cuts through its bottom edge.
    """
    for w in runs:
        start, length, t, z0, top = len(s.verts), math.dist(w["a"], w["b"]), w["t"], w.get("z0", 0), w["top"]
        line = [(0, top), (length, top)] if isinstance(top, (int, float)) else [tuple(p) for p in top]
        ops = w.get("openings", [])
        foot = sorted((o for o in ops if o.get("sill", 0) <= z0 and o.get("top") != "full"), key=lambda o: o["at"])
        ring = [(0, z0)]
        for o in foot:
            ring += _hole(o, sill=z0)
        rings = [ring + [(length, z0)] + line[::-1]] + [_hole(o) for o in ops if o not in foot]
        _holed(s, rings, 0, t, "wall", w.get("lining", lining), w.get("reveal", reveal), len(ring))
        for o in ops:
            y, fill = min(o.get("set", 0.28), t - 0.14), o.get("fill", "lattice")
            if fill == "lattice":
                _lattice(s, o, y)
            elif fill == "glass":
                s.prism(_hole(o, -0.004), y, y + 0.03, o.get("glow", GLASS))
            elif fill == "blind":
                s.prism(_hole(o, -0.002), o.get("set", 0.12), t - 0.03, "wall")
            elif fill == "door":
                _door(s, o, y, z0)
            elif fill == "gate":
                _gate(s, o, y, z0)
            if o.get("frame"):
                fw, fd = o["frame"]
                outer, inner = _hole(o, fw), _hole(o, -0.007)
                if o in foot or o.get("door"):
                    zf = max(z0, o.get("sill", 0)) + 0.004
                    outer, inner = [(x, max(z, zf)) for x, z in outer], [(x, max(z, zf)) for x, z in inner]
                    _holed(s, [outer + inner[::-1]], -fd, 0.02, o.get("frame_color", "trim"))
                else:
                    _holed(s, [outer, inner], -fd, 0.02, o.get("frame_color", "trim"))
            if o.get("sillstone"):
                s.box(o["at"] - o["w"] / 2 - 0.1, -0.1, o["sill"] - 0.13, o["at"] + o["w"] / 2 + 0.1, 0.05, o["sill"] - 0.01, "trim")
        _run(s, start, w["a"], w["b"])


SHAPES = {
    "eave": lambda d, h: molding(("fillet", 1, 0.12), ("cavetto", 2, 0.45), ("fillet", 1, 0.6), ("fascia", 2, 0.85), ("cyma recta", 2, 1.0), ("fillet", 0.6, 1.0), depth=d, height=h),
    "string": lambda d, h: molding(("ovolo", 1, 0.7), ("fillet", 1, 1.0), depth=d, height=h),
    "base": lambda d, h: molding(("fascia", 4, 1.0), ("cavetto", 1, 0.4), depth=d, height=h),
    "band": lambda d, h: [(0, 0), (d, 0), (d, h), (0, h)],
    "brick": lambda d, h: [(0, 0), (d * 0.3, 0), (d * 0.3, h * 0.16), (d * 0.45, h * 0.16), (d * 0.45, h * 0.3), (d * 0.6, h * 0.3), (d * 0.6, h * 0.62), (d, h * 0.66), (d, h * 0.86), (0, h)],
}


@_g("trim")
def moldings(s, items):
    """Molded cornices, string courses and bands along drawn lines.

    Each item: `path` [[x, y, z], ...] (the molding stands out to the right going along it, foot at z), `shape`
    (eave, string, base, band, brick), `d` (projection), `h` (height), optional `closed`, `dentils` [size, spacing,
    drop, reach] (blocks under the shelf, `dentil_color`), `color`, `tuck` (how far its back sits inside the wall).
    """
    for it in items:
        tuck = it.get("tuck", 0.02)
        prof = [(o - tuck if o < 1e-6 else o, z) for o, z in SHAPES[it.get("shape", "eave")](it["d"], it["h"])]
        path = [tuple(p) for p in it["path"]]
        s.sweep(prof, path, it.get("color", "trim"), closed=it.get("closed", False))
        if it.get("dentils"):
            size, gap, drop, reach = it["dentils"]
            pts = path + path[:1] if it.get("closed") else path
            for p, q in zip(pts, pts[1:]):
                length = math.dist(p[:2], q[:2])
                if length < gap:
                    continue
                c, n, rise = (q[0] - p[0]) / length, (q[1] - p[1]) / length, (q[2] - p[2]) / length
                count = int(length / gap)
                for i in range(count):
                    u = (length - (count - 1) * gap) / 2 + i * gap
                    x, y, z = p[0] + c * u, p[1] + n * u, p[2] + rise * u - drop
                    a, b = (x - c * size / 2, y - n * size / 2), (x + c * size / 2, y + n * size / 2)
                    out = lambda w, r: (w[0] + n * r, w[1] - c * r)
                    ring = [out(a, -0.01), out(a, reach), out(b, reach), out(b, -0.01)]
                    a0, up = len(s.verts), z + drop + 0.01
                    s.verts += [(*r, q) for q in (z, up) for r in ring]
                    s.faces += [(a0, a0 + 1, a0 + 2, a0 + 3), (a0, a0 + 1, a0 + 5, a0 + 4), (a0 + 1, a0 + 2, a0 + 6, a0 + 5), (a0 + 2, a0 + 3, a0 + 7, a0 + 6)]
                    s.mats += [it.get("dentil_color", it.get("color", "trim"))] * 4


# ---- the tower ----------------------------------------------------------------------------------------------------

@_g("wall")
def campanile(s, center, half, foot, ledges, eave, thickness=0.95):
    """The brick bell tower: a plain base, two storeys of blind arches, a clock storey and three open belfries.

    `ledges` are the heights of the six ledges between the storeys, `eave` the foot of the roof. The top corners keep
    their small lamps. Clocks face south, east and west.
    """
    cx, cy, w = *center, 2 * half
    trim, pale, column = "#b98a62", "#e6dcc8", "#cdb893"
    storeys = list(zip([foot] + ledges, ledges + [eave]))
    sides = [((cx - half, cy - half), (cx + half, cy - half), "S"), ((cx + half, cy - half), (cx + half, cy + half), "E"),
             ((cx + half, cy + half), (cx - half, cy + half), "N"), ((cx - half, cy + half), (cx - half, cy - half), "W")]
    for a, b, face in sides:
        ew = face in "EW"
        for k, (z0, z1) in enumerate(storeys):
            start = len(s.verts)
            x0, x1 = (thickness - 0.02, w - thickness + 0.02) if ew else (0, w)
            ops, rings = [], []
            if k == 0 and face == "S":
                ops = [dict(at=w / 2, w=0.62, sill=8.0, head=9.35, fill="glass")]
            if k == 0 and face == "E":
                ops = [dict(at=w / 2 - 0.05, w=0.62, sill=8.0, head=9.35, fill="glass"), dict(at=w - 1.35, w=0.55, sill=2.35, head=3.25, top="flat", fill="glass")]
            if k in (1, 2):
                at = (-1.35, 1.35) if k == 1 else (-1.55, 0, 1.55)
                r, crown = (0.88, z0 + 3.4) if k == 1 else (0.62, z0 + 3.5)
                ops = [dict(at=w / 2 + d, w=2 * r, sill=z0 + 0.03, head=crown, blind=True) for d in at]
            if k >= 4:
                crown = z0 + (3.35, 3.65, 4.0)[k - 4]
                ops = [dict(at=w / 2 + d, w=1.3, sill=z0 + 0.3, head=crown) for d in (-1.5, 0, 1.5)]
            rings = [[(x0, z0), (x1, z0), (x1, z1), (x0, z1)]] + [_hole(o) for o in ops]
            _holed(s, rings, 0, thickness, "wall", reveal="wall")
            for o in ops:
                if o.get("blind"):
                    s.prism(_hole(o, 0.004), 0.16, thickness - 0.05, "wall")
                    if k == 1 or abs(o["at"] - w / 2) > 0.1:  # the slits
                        s.box(o["at"] - 0.1, 0.12, z0 + 0.9, o["at"] + 0.1, 0.17, z0 + 2.1, GLASS)
                if o.get("fill") == "glass":
                    s.prism(_hole(o, -0.004), 0.3, 0.33, GLASS)
                    s.box(o["at"] - 0.45, -0.09, o["sill"] - 0.15, o["at"] + 0.45, 0.1, o["sill"] - 0.01, pale)
                if o.get("blind") or k >= 4:  # two raised brick rings round each arch
                    h, spring = o["w"] / 2, o["head"] - o["w"] / 2
                    for grow, out in ((0.1, 0.035), (0.24, 0.065)):
                        ring = arc(o["at"], spring, h + grow, 180, 0, 12) + arc(o["at"], spring, h + grow - (0.1 if grow < 0.2 else 0.09), 0, 180, 12)
                        _holed(s, [ring], -out, 0.03, "wall")
            if k >= 4:  # paired stone columns with heavy blocks on their heads
                spring = ops[0]["head"] - 0.65
                for d in (-0.75, 0.75):
                    x = w / 2 + d
                    s.lathe(x, thickness * 0.42, [(0.17, z0 + 0.29), (0.17, z0 + 0.4), (0.125, z0 + 0.46), (0.115, spring - 0.5), (0.15, spring - 0.42), (0.2, spring - 0.26)], column, sides=12)
                    s.solid([(x - 0.13, 0.22, spring - 0.27), (x + 0.13, 0.22, spring - 0.27), (x + 0.13, 0.6, spring - 0.27), (x - 0.13, 0.6, spring - 0.27)],
                            [(x - 0.17, 0.03, spring + 0.02), (x + 0.17, 0.03, spring + 0.02), (x + 0.17, thickness - 0.03, spring + 0.02), (x - 0.17, thickness - 0.03, spring + 0.02)], pale)
            band = {1: 2.55, 2: 2.8, 3: 2.75, 4: 2.7, 5: 3.0, 6: 3.35}.get(k)
            if band:  # the string course that wraps the corner piers at the spring of the arches
                reach = w / 2 - {1: 2.55, 2: 2.45, 3: 2.1}.get(k, 2.45)
                for p, q in ((-0.1, reach), (w - reach, w + 0.1)):
                    s.box(p if p > 0 or not ew else 0.01, -0.09, z0 + band, q if q < w or not ew else w - 0.01, 0.02, z0 + band + 0.1, "wall")
                    s.box(p + 0.03 if p > 0 or not ew else 0.012, -0.05, z0 + band - 0.09, q - 0.03 if q < w or not ew else w - 0.012, 0.02, z0 + band + 0.01, "wall")
            if k == 3:
                zc = z0 + 2.32
                if face != "N":
                    s.box(w / 2 - 2.0, -0.012, z0 + 0.12, w / 2 + 2.0, 0.05, z1 - 0.75, "#bd8455")
                    disc = lambda r, y0, y1, m: s.prism([(w / 2 + r * math.cos(t), zc + r * math.sin(t)) for t in (2 * math.pi * i / 48 for i in range(48))], y0, y1, m)
                    disc(1.84, -0.09, 0.06, "#e9e2d2")
                    disc(1.66, -0.10, 0.07, "#2a3638")
                    disc(1.6, -0.108, 0.08, "#6f827f")
                    disc(1.0, -0.116, 0.09, "#dfe3df")
                    disc(0.93, -0.124, 0.1, "#6f827f")
                    for i in range(12):
                        t = math.pi * i / 6
                        p = lambda r, o: (w / 2 + r * math.sin(t) + o * math.cos(t), zc + r * math.cos(t) - o * math.sin(t))
                        s.prism([p(1.08, -0.05), p(1.08, 0.05), p(1.52, 0.085), p(1.52, -0.085)], -0.1161, -0.05, "#1d2628")
                    for i in range(8):
                        t = math.pi * (i + 0.5) / 4
                        p = lambda r, o: (w / 2 + r * math.sin(t) + o * math.cos(t), zc + r * math.cos(t) - o * math.sin(t))
                        s.prism([p(0, -0.03), p(0, 0.03), p(0.93, 0.03), p(0.93, -0.03)], -0.131, -0.12, "#dfe3df")
                    for ang, r, o in ((312, 0.95, 0.08), (60, 1.4, 0.06)):
                        t = math.radians(ang)
                        p = lambda q, e: (w / 2 + q * math.sin(t) + e * math.cos(t), zc + q * math.cos(t) - e * math.sin(t))
                        s.prism([p(-0.3, -o), p(-0.3, o), p(r * 0.8, o), p(r, 0), p(r * 0.8, -o)], -0.15 - o / 4, -0.135, "#15191c")
            _run(s, start, a, b)
    square = lambda r, z: [(cx - r, cy - r, z), (cx + r, cy - r, z), (cx + r, cy + r, z), (cx - r, cy + r, z)]
    for i, z in enumerate(ledges + [eave - 0.05]):  # brick ledges with a row of white blocks
        big = i == 6
        d, h = (0.62, 0.72) if big else ((0.16, 0.34) if i == 0 else (0.34, 0.52))
        s.sweep([(o - 0.02 if o < 1e-6 else o, v - h) for o, v in SHAPES["brick"](d, h)], square(half, z), "wall", closed=True)
        if i:
            gap, reach = (0.42, d * 0.85) if big else (0.36, d * 0.92)
            for a, b, face in sides:
                start = len(s.verts)
                count = int((w + 0.3) / gap)
                for j in range(count):
                    x = w / 2 + (j - (count - 1) / 2) * gap
                    s.box(x - gap * 0.26, -reach, z - h * 0.44, x + gap * 0.26, 0.01, z - h * 0.33 + 0.02, pale)
                _run(s, start, a, b)
        if 3 <= i <= 5:  # small lamp housings on the ledge
            for a, b, face in sides:
                start = len(s.verts)
                for x in (-0.22, w / 2 - 2.0, w / 2, w / 2 + 2.0):
                    s.lathe(x, -0.16, [(0.1, z - 0.02), (0.1, z + 0.3), (0.07, z + 0.4), (0, z + 0.43)], pale, sides=8)
                _run(s, start, a, b)
    inner = half - thickness + 0.03
    for z in [foot + 0.35] + ledges[3:]:  # floors: the ground room and the three open belfries
        s.box(cx - inner, cy - inner, z + 0.01, cx + inner, cy + inner, z + 0.24, "#8d6a4c")
    s.box(cx - inner, cy - inner, eave - 0.3, cx + inner, cy + inner, eave - 0.1, "#6a4a34")
    top = ledges[-1]
    for i in range(12):  # the tubular chimes hang in the top belfry
        a = 2 * math.pi * i / 12
        s.tube(cx + 1.1 * math.cos(a), cy + 1.1 * math.sin(a), top + 1.2, top + 4.3 - 0.12 * (i % 6), 0.055, "#b7bcc0", sides=9)
    s.tube(cx, cy, top + 4.3, top + 4.4, 1.3, IRON, sides=16)
    s.rod((cx, cy, top + 4.35), (cx, cy, eave - 0.2), 0.05, IRON)
    start = len(s.verts)  # the notice case and the stone tablet beside the front
    s.box(2.15, -0.08, 2.0, 3.35, 0.02, 3.1, pale)
    s.box(2.27, -0.09, 2.12, 3.23, 0.0, 2.98, "#39424a")
    s.prism([(2.05, 3.1), (2.75, 3.45), (3.45, 3.1)], -0.12, 0.02, pale)
    s.box(0.95, -0.03, 1.25, 2.0, 0.02, 1.95, "#c0855a")
    _run(s, start, (cx + half, cy - half), (cx + half, cy + half))


@_g("roof")
def tower_roof(s, center, half, z, pitch_deg, cross_top):
    """The tower's low pyramid of tiles with ridge tiles, a stone knob, a gilt ball and an iron cross."""
    cx, cy = center
    top = z + half * math.tan(math.radians(pitch_deg))
    ring = [(cx - half, cy - half), (cx + half, cy - half), (cx + half, cy + half), (cx - half, cy + half)]
    s.solid([(x, y, z) for x, y in ring], [(x, y, z + 0.1) for x, y in ring], "roof")
    s.solid([(x, y, z + 0.1) for x, y in ring], [(cx + (x - cx) * 0.02, cy + (y - cy) * 0.02, top + 0.1) for x, y in ring], "roof")
    for x, y in ring:
        s.rod((x, y, z + 0.13), (cx, cy, top + 0.13), 0.12, "roof", flat=True)
    s.lathe(cx, cy, [(0.5, top - 0.25), (0.5, top + 0.12), (0.36, top + 0.2), (0.4, top + 0.42), (0.18, top + 0.55)], "#d8cbb0", sides=16)
    s.lathe(cx, cy, [(0, top + 0.5), (0.2, top + 0.62), (0.26, top + 0.76), (0.2, top + 0.92), (0, top + 1.0)], GOLD, sides=14)
    s.box(cx - 0.05, cy - 0.05, top + 0.95, cx + 0.05, cy + 0.05, cross_top, IRON)
    s.box(cx - 0.055, cy - 0.72, cross_top - 1.0, cx + 0.055, cy + 0.72, cross_top - 0.89, IRON)


# ---- roofs and lanterns -------------------------------------------------------------------------------------------

@_g("roof")
def fan_roof(s, center, rx, ry, z, top, drop=0.12, rays=20):
    """A half cone of tiles against a west wall: `center` on the wall, `rx` out to the west, `ry` to each side."""
    cx, cy = center
    pts = [(cx - rx * math.sin(math.pi * i / rays), cy - ry * math.cos(math.pi * i / rays)) for i in range(rays + 1)]
    under = [[(x, y, z) for x, y in pts], [(cx, cy + (y - cy) * 0.02, top) for x, y in pts]]
    s.sheet(under, [[(x, y, q + drop) for x, y, q in row] for row in under], "roof")
    for i in range(0, rays + 1):  # rows of cover tiles running down
        s.rod((*pts[i], z + drop), (cx, cy, top + drop), 0.07, "roof", sides=6, flat=True)


@_g("roof")
def lean_to(s, x0, x1, y0, y1, z0, slope, center, radii, thickness=0.12, over=0.3):
    """A lean-to of tiles rising east that stops at the round apse wall. `z0` is its underside at `x0`."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    cx, cy = center
    bow = [(cx - radii[0] * math.sin(math.pi * i / 24), cy - radii[1] * math.cos(math.pi * i / 24)) for i in range(25)]
    ring = [(x0 - over, y0 - over * 0.5), (x1, y0 - over * 0.5), *[(min(x, x1), y) for x, y in bow], (x1, y1), (x0 - over, y1)]
    z = lambda x: z0 + (x - x0) * slope
    a, n = len(s.verts), len(ring)
    s.verts += [(x, y, z(x) + d) for d in (0, thickness) for x, y in ring]
    tri = tessellate_polygon([[Vector((x, y, 0)) for x, y in ring]])
    s.faces += [tuple(a + d + i for i in t) for d in (0, n) for t in tri] + [(a + i, a + (i + 1) % n, a + n + (i + 1) % n, a + n + i) for i in range(n)]
    s.mats += ["roof"] * (2 * len(tri) + n)


@_g("roof")
def hip_shell(s, x0, x1, y0, y1, z, pitch_deg, end, over=0.3, thickness=0.12, meet=None):
    """A tiled roof with its ridge north-south and one sloping `end` (S or N), open underneath so that a vault or dome can
    rise into it. `z` is the underside at the wall line. `meet` [height, slope] is the roof behind, from its height at y1:
    the two then join in valleys."""
    k = math.tan(math.radians(pitch_deg))
    c, half = (x0 + x1) / 2, (x1 - x0) / 2
    m = (lambda x, y: (x, y)) if end == "S" else (lambda x, y: (x, y0 + y1 - y))
    low, top, turn = z - over * k, z + half * k, y0 + half
    p = lambda x, y, h: (*m(x, y), h)
    s.slab([p(x0 - over, y0 - over, low), p(x1 + over, y0 - over, low), p(c, turn, top)], thickness, "roof")
    back = y1 + max(0, (top - meet[0]) / meet[1]) if meet else y1
    for e, sgn in ((x0 - over, 1), (x1 + over, -1)):
        valley = [p(e + sgn * (meet[0] - low) / k, y1, meet[0])] if meet else []
        s.slab([p(e, y0 - over, low), p(c, turn, top), p(c, back, top), *valley, p(e, y1, low)], thickness, "roof")
    for a, b in ((p(x0 - over, y0 - over, low + thickness), p(c, turn, top + thickness)), (p(x1 + over, y0 - over, low + thickness), p(c, turn, top + thickness)), (p(c, turn, top + thickness), p(c, back, top + thickness))):
        s.rod(a, b, 0.1, "roof", flat=True)


@_g("trim")
def small_lanterns(s, items):
    """Round stone lanterns on the chapel roofs: a base ring, a pierced drum, a cornice, a dome and an iron cross."""
    for x, y, z in items:
        s.lathe(x, y, [(0.62, z - 0.5), (0.62, z + 0.1), (0.54, z + 0.16), (0.5, z + 0.3)], "trim", sides=20)
        s.lathe(x, y, [(0.42, z + 0.29), (0.42, z + 1.32)], "trim", sides=20)
        for k in range(8):
            a = 2 * math.pi * k / 8
            c, n = math.cos(a), math.sin(a)
            for j in range(4):
                p = (x + 0.41 * c, y + 0.41 * n, z + 0.42 + 0.2 * j)
                s.solid([(p[0] - 0.09 * n * q, p[1] + 0.09 * c * q, p[2] + v) for q, v in ((-1, 0), (1, 0), (1, 0.13), (-1, 0.13))],
                        [(p[0] - 0.09 * n * q + 0.018 * c, p[1] + 0.09 * c * q + 0.018 * n, p[2] + v) for q, v in ((-1, 0), (1, 0), (1, 0.13), (-1, 0.13))], "#3a3a38")
        s.lathe(x, y, [(0.46, z + 1.3), (0.6, z + 1.4), (0.6, z + 1.52), (0.5, z + 1.55), (0.46, z + 1.62)] + [(0.46 * math.cos(math.radians(t)), z + 1.62 + 0.55 * math.sin(math.radians(t))) for t in range(10, 90, 10)] + [(0.06, z + 2.2), (0.1, z + 2.28), (0, z + 2.36)], "trim", sides=20)
        s.box(x - 0.015, y - 0.015, z + 2.3, x + 0.015, y + 0.015, z + 2.95, IRON)
        s.box(x - 0.17, y - 0.014, z + 2.68, x + 0.17, y + 0.014, z + 2.71, IRON)


# ---- the apse -----------------------------------------------------------------------------------------------------

def _half(cx, cy, rx, ry, n, inner=1.0):
    return [(cx - rx * inner * math.sin(math.pi * i / n), cy - ry * inner * math.cos(math.pi * i / n)) for i in range(n + 1)]


@_g()
def round_wall(s, center, outer, inner, z0, z1, windows=(), lining=None):
    """A half-round wall standing out to the west: `outer` and `inner` are its [x, y] radii. `windows`: [angle from
    south in degrees, width, sill, head], each a small round-headed pierced screen on the outside and glass inside."""
    cx, cy = center
    n = 36
    out, inn = _half(cx, cy, *outer, n), _half(cx, cy, *inner, n)
    a = len(s.verts)
    s.verts += [(*p, z) for z in (z0, z1) for p in out] + [(*p, z) for z in (z0, z1) for p in inn]
    m = n + 1
    for i in range(n):
        for (q, r, mat) in ((0, m, "wall"), (2 * m, 3 * m, lining or "wall")):
            s.faces.append((a + q + i, a + q + i + 1, a + r + i + 1, a + r + i))
            s.mats.append(mat)
            s.wraps[len(s.faces) - 1] = {a + q + i: (i * 0.5, z0), a + q + i + 1: (i * 0.5 + 0.5, z0), a + r + i + 1: (i * 0.5 + 0.5, z1), a + r + i: (i * 0.5, z1)}
        s.faces += [(a + i, a + i + 1, a + 2 * m + i + 1, a + 2 * m + i), (a + m + i, a + m + i + 1, a + 3 * m + i + 1, a + 3 * m + i)]
        s.mats += ["wall", "wall"]
    for i in (0, n):
        s.faces.append((a + i, a + m + i, a + 3 * m + i, a + 2 * m + i))
        s.mats.append("wall")
    for deg, w, sill, head in windows:
        t = math.radians(deg)
        for (rx, ry), sign, glow in ((outer, 1, False), (inner, -1, True)):
            x, y = cx - rx * math.sin(t), cy - ry * math.cos(t)
            nx, ny = -math.sin(t) / rx, -math.cos(t) / ry
            q = math.hypot(nx, ny)
            nx, ny = nx / q * sign, ny / q * sign
            start = len(s.verts)
            o = dict(at=0, w=w, sill=sill, head=head, grid=[2, 6])
            _holed(s, [_hole(o, 0.1), _hole(o, 0.0)], -0.075, 0.22, LATTICE)
            _lattice(s, o, -0.02, inner=False)
            if glow:
                s.prism(_hole(o, -0.025), 0.045, 0.06, BLUE)
            s.verts[start:] = [(x - ny * u - nx * v, y + nx * u - ny * v, z) for u, v, z in s.verts[start:]]


@_g()
def half_dome(s, center, radii, spring, rise, thickness=0.1):
    """The half dome over the altar."""
    cx, cy = center
    rx, ry = radii
    rows = []
    for j in range(13):
        e = math.pi / 2 * j / 12
        rows.append([(cx - rx * math.cos(e) * math.sin(math.pi * i / 28), cy - ry * math.cos(e) * math.cos(math.pi * i / 28), spring + rise * math.sin(e)) for i in range(29)])
    rows[-1] = [(cx - 0.001 * math.sin(math.pi * i / 28), cy - 0.001 * math.cos(math.pi * i / 28), spring + rise) for i in range(29)]
    s.sheet(rows, [[(x - thickness * 0.6, y, z + thickness) for x, y, z in r] for r in rows], "wall")


def _face(s, points, mat):
    """One flat painted shape: only the side that shows (its back lies against the wall)."""
    a = len(s.verts)
    s.verts += points
    s.faces.append(tuple(range(a, a + len(points))))
    s.mats.append(mat)


def _figure(s, put, u, v, h, robe, w=0.34, halo=GOLD, arms=None):
    """A flat standing saint: a robe with shoulders and a fold, a head and a halo, laid on a surface through `put`."""
    p = [(1.0, 0.0), (0.74, 0.45), (0.88, 0.68), (0.3, 0.79)]
    put([(u - w * a, v + h * b) for a, b in p] + [(u + w * a, v + h * b) for a, b in p[::-1]], robe, 1)
    put([(u - w * 0.42, v + h * 0.02), (u + w * 0.05, v + h * 0.02), (u + w * 0.5, v + h * 0.64), (u + w * 0.2, v + h * 0.7)], arms or "#d3bd8c", 2)
    disc = lambda r: [(u + r * c, v + h * 0.87 + r * n) for c, n in CIRCLE[::3]]
    put(disc(h * 0.12), halo, 2)
    put(disc(h * 0.07), "#b98a64", 3)


@_g()
def apse_painting(s, center, radii, spring, rise):
    """The painting of the half dome (1930), as flat shapes: a blue sky with the head of God the Father, flying angels, a
    gold field with a standing Christ, two palms and rows of saints, and blue water along the foot. Figures are
    simplified; their number, places and colors follow the photos."""
    cx, cy = center
    rx, ry = radii

    def on(a, e, lift):
        k = 1 - lift
        return (cx - 0.02 - rx * k * math.cos(e) * math.sin(a), cy - ry * k * math.cos(e) * math.cos(a), spring + rise * k * math.sin(e))

    def patch(a0, a1, e0, e1, mat, lift, na=24, ne=4, edge=None):
        rows = [[on(a0 + (a1 - a0) * i / na, (e0 if edge is None else edge(a0 + (a1 - a0) * i / na)) * (1 - j / ne) + e1 * j / ne, lift) for i in range(na + 1)] for j in range(ne + 1)]
        s.sheet(rows, [[(x - 0.004, y, z + 0.004) for x, y, z in r] for r in rows], mat)
    rad = math.radians
    patch(rad(2), rad(178), rad(1), rad(14), "#24476a", 0.018)
    for j in range(3):
        patch(rad(3), rad(177), rad(3 + 4 * j), rad(4.2 + 4 * j), "#7fa9b8", 0.023, ne=1)
    patch(rad(2), rad(178), rad(14), rad(48), "wall", 0.018, ne=6)
    patch(rad(2), rad(178), rad(48), rad(86), "#1d2f55", 0.018, ne=6)

    def put(poly, mat, layer):
        lift, n = 0.026 + 0.005 * layer, len(poly)
        if n < 11:
            return _face(s, [on(u, v, lift) for u, v in poly], mat)
        mid = (sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n)  # a big disc follows the curve
        near = [((u + mid[0]) / 2, (v + mid[1]) / 2) for u, v in poly]
        for i in range(n):
            j = (i + 1) % n
            _face(s, [on(*poly[i], lift), on(*poly[j], lift), on(*near[j], lift), on(*near[i], lift)], mat)
            _face(s, [on(*near[i], lift), on(*near[j], lift), on(*mid, lift)], mat)
    robes = ["#6d3f2a", "#b9b39a", "#2f4a3a", "#8d2f26", "#d8cba8", "#3b3f63"]
    for i, d in enumerate((28, 41, 54, 67, 113, 126, 139, 152)):
        _figure(s, put, rad(d), rad(14.5), rad(23), robes[i % 6], w=rad(3.6))
    _figure(s, put, rad(90), rad(14.5), rad(27), "#efe3c0", w=rad(4.2))
    for d in (78, 102):  # the palms
        put([(rad(d - 0.7), rad(15)), (rad(d + 0.7), rad(15)), (rad(d + 0.5), rad(38)), (rad(d - 0.5), rad(38))], "#6b4a22", 1)
        for k in range(7):
            t = math.pi * (k + 0.5) / 7 - math.pi * 0.0
            tip = (rad(d + 7 * math.cos(t)), rad(38 + 6 * math.sin(t) - 2))
            put([(rad(d), rad(37.5)), tip, (rad(d), rad(39))], "#2f5a34", 2)
    put([(rad(90 + 13 * c), rad(60 + 9 * n)) for c, n in CIRCLE[::2]], GOLD, 3)
    put([(rad(90 + 9 * c), rad(59 + 7 * n)) for c, n in CIRCLE[::2]], "#5a4030", 6)
    put([(rad(90 + 4.5 * c), rad(61 + 4 * n)) for c, n in CIRCLE[::2]], "#c08f68", 9)
    for side in (-1, 1):  # flying angels on each side
        for k, m in enumerate(("#a33a2c", "#c9702f", "#d9b45a")):
            c = 90 + side * (24 + 9 * k)
            put([(rad(c - 7), rad(51 + 2 * k)), (rad(c + 7), rad(50 + 2 * k)), (rad(c + 5), rad(55 + 2 * k)), (rad(c - 5), rad(56 + 2 * k))], m, 1 + k % 2)


@_g()
def painted_wall(s, x, y0, y1, z0, center, arch, rows, top):
    """The painted wall over the half dome (1930): bands of small scenes round the arch, on gold. `rows` are the
    heights between the bands, `top` the sloping line of the roof [[y, z], ...]. Scenes are simplified groups."""
    cy, ry, spring, rise = center, arch[0], arch[1], arch[2]
    edge = [(cy - (ry + 0.02) * math.cos(math.pi * i / 32), spring + (rise + 0.02) * math.sin(math.pi * i / 32)) for i in range(33)]
    start = len(s.verts)
    _holed(s, [[(y0, z0)] + [(y0, spring), *edge, (y1, spring)][1:-1] + [(y1, z0), *[tuple(p) for p in top[::-1]]]] if z0 >= spring - 1e-6 else [[(y0, z0), (cy - ry - 0.02, z0), *edge, (cy + ry + 0.02, z0), (y1, z0), *[tuple(p) for p in top[::-1]]]], 0, 0.012, "wall")
    ring = [(cy - (ry + 0.22) * math.cos(math.pi * i / 32), spring + (rise + 0.22) * math.sin(math.pi * i / 32)) for i in range(33)]
    lip = [(cy - (ry + 0.004) * math.cos(math.pi * i / 32), spring + (rise + 0.004) * math.sin(math.pi * i / 32)) for i in range(33)]
    ring, lip = [[(u, max(v, spring + 0.008)) for u, v in r] for r in (ring, lip)]
    _holed(s, [ring + lip[::-1]], -0.012, 0.004, "#d9cfb6")
    inside = lambda u, v: ((u - cy) / (ry + 0.35)) ** 2 + ((v - spring) / (rise + 0.35)) ** 2 > 1 or v < spring
    roofline = lambda u: next((a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0]) for a, b in zip(top, top[1:]) if a[0] <= u <= b[0]), 0)
    tones = ["#6b2f24", "#d9c9a0", "#2d4058", "#8a5a30", "#3f5a3a", "#b5402f", "#cfd2c4"]
    k = 0
    for z in rows:
        s.box(y0 + 0.02, -0.014, z - 0.05, y1 - 0.02, 0.002, z, "#6e4a1f") if all(inside(u, z) for u in (cy,)) else [s.box(a, -0.014, z - 0.05, b, 0.002, z, "#6e4a1f") for a, b in ((y0 + 0.02, cy - (ry + 0.3) * math.sqrt(max(0, 1 - ((z - spring) / (rise + 0.3)) ** 2))), (cy + (ry + 0.3) * math.sqrt(max(0, 1 - ((z - spring) / (rise + 0.3)) ** 2)), y1 - 0.02))]
        u = y0 + 0.4
        while u < y1 - 0.3:
            h = 1.35
            if z + h < roofline(u) - 0.25 and all(inside(u + d, z + e) for d in (-0.25, 0.25) for e in (0, h)):
                put = lambda poly, m, layer: _face(s, [(x, -0.012 - 0.006 * layer, z) for x, z in poly], m)
                _figure(s, put, u, z + 0.04, h - 0.1 * (k % 3), tones[(k * 3) % 7], w=0.17, halo=GOLD if k % 3 else "#8a5a30", arms=tones[(k + 2) % 7])
            u += 0.36 if k % 5 else 0.6
            k += 1
    s.verts[start:] = [(x - v, u, z) for u, v, z in s.verts[start:]]


@_g()
def stations_band(s, x0, pitch, count, y, facing, z0, z1, painted=True):
    """The band over the arcade: plain until 1935, then the painted Stations of the Cross, a run of figures on gold in
    every spandrel under a patterned border. Figures are simplified groups; colors follow the photos."""
    n, half = 1 if facing == "N" else -1, 1.2
    length = count * pitch
    start = len(s.verts)
    spring = 7.52 + 0.33
    ring = [(0, z0)]
    for k in range(count):
        c = pitch * (k + 0.5)
        ring += [(c - half, z0), *[(c - half * math.cos(math.pi * i / 14), spring + half * math.sin(math.pi * i / 14)) for i in range(15)], (c + half, z0)]
    ring += [(length, z0), (length, z1), (0, z1)]
    _holed(s, [ring], -0.01, 0.01, "wall")
    s.box(0.007, -0.02, z1 - 0.2, length - 0.007, 0.0, z1 - 0.02, "#d8ccb2" if painted else "#b9a88f")
    for i in range(int(length / 0.2)):
        s.box(0.05 + 0.2 * i, -0.026, z1 - 0.16, 0.15 + 0.2 * i, -0.01, z1 - 0.07, "#5d4a3a") if painted else None
    if painted:
        tones = ["#6e2f28", "#cfc09c", "#2f4358", "#a3552d", "#3d5038", "#4a3226", "#96733a", "#7f8a8e"]
        put = lambda poly, m, layer: _face(s, [(x, -0.01 - 0.006 * layer, z) for x, z in poly], m)
        steps = int(length / 0.29)
        for k in range(1, steps):
            u = length * k / steps
            c = pitch * (int(u / pitch) + 0.5)
            over = spring + math.sqrt(max(0, 1.24 ** 2 - (u - c) ** 2)) if abs(u - c) < 1.24 else z0
            h = min(1.35 + 0.12 * (k * 7 % 3), z1 - 0.27 - over - 0.05)
            if (k * 5) % 11 == 3:
                continue
            put = lambda poly, m, layer, d=0.018 * (k % 2): _face(s, [(x, -0.01 - 0.006 * layer - d, z) for x, z in poly], m)
            _figure(s, put, u, z1 - 0.27 - h - 0.06 * (k % 2), h, tones[(k * 3 + k // 5) % 8], w=0.135 + 0.02 * (k % 3), halo="#caa24e" if k % 4 == 0 else tones[(k * 5 + 2) % 8], arms=tones[(k + 1) % 8])
        for k in range(1, count, 3):  # the cross
            c = pitch * k
            _face(s, [(c - 0.55, -0.054, z1 - 0.95), (c + 0.75, -0.054, z1 - 0.45), (c + 0.72, -0.054, z1 - 0.34), (c - 0.58, -0.054, z1 - 0.84)], "#5b3a1e")
    if n < 0:
        s.verts[start:] = [(x0 + x, y + v, z) for x, v, z in s.verts[start:]]
    else:
        s.verts[start:] = [(x0 + x, y - v, z) for x, v, z in s.verts[start:]]


# ---- the inside ---------------------------------------------------------------------------------------------------

@_g("trim")
def marble_columns(s, items, foot, top, r=0.36):
    """The nave columns: polished colored shafts on a molded marble foot and an eight-sided dark plinth, with leafy
    Corinthian heads. `items`: [x, y, color]."""
    cap, head = 0.82, "#e2d6bd"
    for x, y, color in items:
        oct_ = [(x + 0.56 * math.cos(math.pi * (i + 0.5) / 4), y + 0.56 * math.sin(math.pi * (i + 0.5) / 4)) for i in range(8)]
        s.solid([(*p, foot) for p in oct_], [(*p, foot + 0.17) for p in oct_], "#2a2320")
        s.lathe(x, y, [(0.5, foot + 0.17), (0.52, foot + 0.24), (0.49, foot + 0.31), (0.42, foot + 0.35), (0.42, foot + 0.4), (0.45, foot + 0.45), (0.42, foot + 0.5), (r + 0.02, foot + 0.53)], "#a5674f", sides=16)
        shaft = [(r, foot + 0.52), (r, foot + 2.0), (r * 0.985, foot + 3.3), (r * 0.93, top - cap - 0.05), (r * 0.98, top - cap)]
        s.lathe(x, y, shaft, "+" + color, sides=18)
        z = top - cap
        s.lathe(x, y, [(r * 0.98, z - 0.04), (r * 1.08, z), (r * 0.95, z + 0.05), (r * 0.92, z + 0.45), (r * 1.15, z + cap - 0.12)], head, sides=16)
        for row, (n, z0, h, r0, r1) in enumerate(((8, 0.03, 0.34, 0.94, 1.3), (8, 0.2, 0.42, 0.97, 1.45), (4, 0.42, 0.3, 1.0, 1.78))):
            for i in range(n):  # rows of leaves that curl outward
                a = 2 * math.pi * (i + (0.5 if row else 0)) / n
                c, q = math.cos(a), math.sin(a)
                w = 0.13 if row < 2 else 0.09
                line = [(r * r0, z + z0), (r * (r0 + 0.06), z + z0 + h * 0.6), (r * r1 * 0.92, z + z0 + h), (r * r1, z + z0 + h * 0.82)]
                for (p0, h0), (p1, h1), w0, w1 in zip(line, line[1:], (w, w, w * 0.8), (w, w * 0.8, w * 0.35)):
                    s.solid([(x + p0 * c - w0 * q, y + p0 * q + w0 * c, h0), (x + p0 * c + w0 * q, y + p0 * q - w0 * c, h0), (x + (p0 - 0.03) * c + w0 * q, y + (p0 - 0.03) * q - w0 * c, h0), (x + (p0 - 0.03) * c - w0 * q, y + (p0 - 0.03) * q + w0 * c, h0)],
                            [(x + p1 * c - w1 * q, y + p1 * q + w1 * c, h1), (x + p1 * c + w1 * q, y + p1 * q - w1 * c, h1), (x + (p1 - 0.03) * c + w1 * q, y + (p1 - 0.03) * q - w1 * c, h1), (x + (p1 - 0.03) * c - w1 * q, y + (p1 - 0.03) * q + w1 * c, h1)], head)
        k = 0.5
        s.box(x - k, y - k, top - 0.12, x + k, y + k, top + 0.02, head)


@_g("wood")
def nave_trusses(s, xs, y0, y1, beam, wall_top, ridge, painted=True):
    """The open roof: a tie beam at every column with painted brackets under it, sloping rafters, a king post, struts,
    purlins and boards. `beam` is the underside of the tie beams, `wall_top` and `ridge` the underside of the boards."""
    mid, half = (y0 + y1) / 2, (y1 - y0) / 2
    slope = (ridge - wall_top) / half
    hue = ["#6d3426", "#46584a", "#94753f", "#a8946c"]
    for x in xs:
        s.box(x - 0.16, y0 - 0.02, beam, x + 0.16, y1 + 0.02, beam + 0.36, "wood")
        for side in (-1, 1):
            foot, peak = (mid + side * (half - 0.05), wall_top - 0.32), (mid + side * 0.06, ridge - 0.34)
            s.solid([(x - 0.13, foot[0], foot[1]), (x + 0.13, foot[0], foot[1]), (x + 0.13, foot[0], foot[1] + 0.3), (x - 0.13, foot[0], foot[1] + 0.3)],
                    [(x - 0.13, peak[0], peak[1]), (x + 0.13, peak[0], peak[1]), (x + 0.13, peak[0], peak[1] + 0.3), (x - 0.13, peak[0], peak[1] + 0.3)], "wood")
            for at in (0.45, 0.72):  # struts
                yq = mid + side * half * at
                top = wall_top + slope * (half - half * at) - 0.3
                if at < 0.6:
                    s.rod((x, mid + side * 0.12, beam + 0.4), (x, yq, top), 0.09, "wood", sides=4)
                s.box(x - 0.08, yq - 0.08, beam + 0.35, x + 0.08, yq + 0.08, top + 0.05, "wood")
            for j, (d, w) in enumerate(((0.0, 0.75), (0.75, 0.4), (1.15, 0.25))):  # painted wall brackets
                a, b = mid + side * (half - d), mid + side * (half - d - w)
                s.box(x - 0.2, min(a, b), beam - 0.24 + 0.07 * j, x + 0.2, max(a, b) - 0.004, beam + 0.01, hue[(j + 1) % 4] if painted else "wood")
        s.box(x - 0.1, mid - 0.1, beam + 0.3, x + 0.1, mid + 0.1, ridge - 0.1, "wood")
        for j, (w, h) in enumerate(((2.1, 0.09), (1.3, 0.17), (0.6, 0.26))):  # painted plates under the middle of the beam
            s.box(x - 0.17 - 0.012 * j, mid - w, beam - h, x + 0.17 + 0.012 * j, mid + w, beam - h + 0.1, hue[j] if painted else "wood")
    x0, x1 = xs[0] - 1.9, xs[-1] + 3.0
    for side in (-1, 1):
        for at in (0.16, 0.34, 0.52, 0.7, 0.88):
            yq, z = mid + side * half * at, wall_top + slope * half * (1 - at) - 0.1
            s.box(x0, yq - 0.08, z - 0.09, x1, yq + 0.08, z + 0.05, "wood")


@_g("wood")
def aisle_rafters(s, xs, y_low, y_high, z_low, z_high):
    """The aisle roofs from inside: a beam and a sloping rafter at every column, a strut, and purlins."""
    for x in xs:
        a, b = min(y_low, y_high), max(y_low, y_high)
        s.box(x - 0.13, a, z_low - 0.55, x + 0.13, b, z_low - 0.27, "wood")
        s.solid([(x - 0.1, y_low, z_low - 0.26), (x + 0.1, y_low, z_low - 0.26), (x + 0.1, y_low, z_low - 0.04), (x - 0.1, y_low, z_low - 0.04)],
                [(x - 0.1, y_high, z_high - 0.26), (x + 0.1, y_high, z_high - 0.26), (x + 0.1, y_high, z_high - 0.04), (x - 0.1, y_high, z_high - 0.04)], "wood")
        m = (y_low + y_high) / 2
        s.box(x - 0.07, m - 0.07, z_low - 0.3, x + 0.07, m + 0.07, (z_low + z_high) / 2 - 0.1, "wood")
        w = 0.35 if y_low < y_high else -0.35
        s.box(x - 0.17, min(y_low, y_low + w), z_low - 0.75, x + 0.17, max(y_low, y_low + w), z_low - 0.54, "wood")


@_g()
def slabs(s, items):
    """Flat plates, boxes and simple polygons with a height: floors, platforms, dados, plinths. Each item: `ring`
    [[x, y], ...] or `box` [x0, y0, x1, y1], `z` [bottom, top], optional `color`."""
    for it in items:
        ring = it.get("ring") or [(it["box"][0], it["box"][1]), (it["box"][2], it["box"][1]), (it["box"][2], it["box"][3]), (it["box"][0], it["box"][3])]
        s.solid([(x, y, it["z"][0]) for x, y in ring], [(x, y, it["z"][1]) for x, y in ring], it.get("color", "wall"))


@_g("floor")
def nave_floor(s, x0, x1, z, columns, south, north, middle):
    """The polished floor: orange-red fields between dark green bands, rows of black and gold lozenges beside the
    columns, and interlaced round medallions down the middle aisle. `south`, `north` are the aisle walls."""
    s.box(x0, south, z - 0.25, x1, north, z, "floor")
    green, black, gold, pale = "#2d4a38", "#231f1d", "#c79c55", "#dccfb4"
    top = z + 0.006
    lines = [(columns[0] - 0.95, columns[0] - 0.78), (columns[0] + 0.78, columns[0] + 0.95), (columns[1] - 0.95, columns[1] - 0.78), (columns[1] + 0.78, columns[1] + 0.95), (middle - 1.12, middle - 0.93), (middle + 0.93, middle + 1.12)]
    for a, b in lines:
        s.box(x0 + 0.02, a, z - 0.02, x1 - 0.02, b, top, green)
    for i in range(int((x1 - x0) / 0.62) - 1):
        for cy in columns:
            c = x0 + 0.4 + 0.62 * i
            for d, m in ((-0.4, gold), (0.0, black), (0.4, gold)):
                m = m if i % 2 else {gold: black, black: gold}[m]
                s.solid([(c - 0.3, cy + d, z - 0.01), (c, cy + d - 0.19, z - 0.01), (c + 0.3, cy + d, z - 0.01), (c, cy + d + 0.19, z - 0.01)],
                        [(c - 0.3, cy + d, top), (c, cy + d - 0.19, top), (c + 0.3, cy + d, top), (c, cy + d + 0.19, top)], m)
    disc = lambda x, y, r, h, m, b=0.01: s.solid([(x + r * c, y + r * n, z - b) for c, n in CIRCLE], [(x + r * c, y + r * n, z + h) for c, n in CIRCLE], m)
    for x in (15.5, 26.5, 37.5):
        for dx, r in ((-0.72, 0.5), (0.72, 0.5), (0, 0.84)):
            h = 0.0 if r < 0.6 else 0.03
            disc(x + dx, middle, r, 0.007 + h, pale, 0.02 + h)
            disc(x + dx, middle, r * 0.8, 0.013 + h, black, 0.03 + h)
            for k in range(16):
                a, b = 2 * math.pi * k / 16, 2 * math.pi * (k + 0.5) / 16
                p = [(x + dx + r * q * math.cos(t), middle + r * q * math.sin(t)) for q, t in ((0.785, a), (0.785, b), (0.575, (a + b) / 2))]
                s.solid([(*u, z) for u in p], [(*u, z + 0.019 + h) for u in p], gold)
            disc(x + dx, middle, r * 0.55, 0.025 + h, pale if r < 0.6 else "#8f3f2a", 0.045 + h)
        s.box(x - 0.16, middle - 0.16, z, x + 0.16, middle + 0.16, z + 0.065, green)


@_g("wood")
def nave_pews(s, xs, blocks, z, height=0.92):
    """Rows of dark pews facing west with shaped, capped ends and kneelers. `blocks`: [y0, y1] of each side."""
    for x in xs:
        for y0, y1 in blocks:
            s.solid([(x + 0.36, y0, z + 0.4), (x + 0.36, y1, z + 0.4), (x + 0.41, y1, z + 0.4), (x + 0.41, y0, z + 0.4)],
                    [(x + 0.46, y0, z + height - 0.06), (x + 0.46, y1, z + height - 0.06), (x + 0.5, y1, z + height - 0.06), (x + 0.5, y0, z + height - 0.06)], "wood")
            s.box(x + 0.42, y0, z + height - 0.065, x + 0.53, y1, z + height - 0.02, "wood")
            s.box(x - 0.03, y0, z + 0.42, x + 0.4, y1, z + 0.46, "wood")
            for y in (y0 - 0.03, y1 - 0.03):
                s.prism([(x - 0.04, z), (x - 0.06, z + 0.56), (x + 0.12, z + 0.62), (x + 0.33, z + 0.72), (x + 0.4, z + height), (x + 0.54, z + height), (x + 0.54, z)], y, y + 0.06, "wood")
                s.box(x + 0.36, y - 0.02, z + height - 0.005, x + 0.58, y + 0.08, z + height + 0.04, "wood")


@_g("trim")
def altar_canopy(s, x0, y, half, floor, eave, top):
    """The white marble canopy over the high altar: four red-brown columns, a carved beam with an inlaid band, two
    tiers of little colored columns, an eight-sided roof, an open eight-sided lantern with a gilt dome and a ball."""
    xc = x0 - half
    red, w = "#b07a62", half
    for dx in (-1, 1):
        for dy in (-1, 1):
            x, yy = xc + dx * (w - 0.3), y + dy * (w - 0.3)
            s.box(x - 0.36, yy - 0.36, floor, x + 0.36, yy + 0.36, floor + 0.22, "trim")
            s.lathe(x, yy, [(0.34, floor + 0.21), (0.35, floor + 0.3), (0.28, floor + 0.36), (0.3, floor + 0.42), (0.25, floor + 0.46)], "trim", sides=18)
            s.lathe(x, yy, [(0.245, floor + 0.45), (0.245, floor + 2.2), (0.215, eave - 1.32)], "+" + red, sides=20)
            s.lathe(x, yy, [(0.24, eave - 1.33), (0.22, eave - 1.25), (0.3, eave - 1.02), (0.25, eave - 0.98), (0.36, eave - 0.78), (0.4, eave - 0.76)], "trim", sides=12)
            s.box(x - 0.36, yy - 0.36, eave - 0.77, x + 0.36, yy + 0.36, eave - 0.7, "trim")
    ring = lambda r, z: [(xc - r, y - r, z), (xc + r, y - r, z), (xc + r, y + r, z), (xc - r, y + r, z)]
    s.sweep([(0.0, 0), (0.28, 0), (0.28, 0.3), (0.32, 0.3), (0.32, 0.56), (0.42, 0.62), (0.42, 0.7), (0.0, 0.7)], ring(w - 0.3 - 0.16, eave - 0.7), "trim", closed=True)
    s.sweep([(0.0, 0), (0.012, 0), (0.012, 0.18), (0.0, 0.18)], ring(w - 0.142, eave - 0.36), "#8b6f4e", closed=True)
    for i in range(24):  # the inlaid band
        for face in range(4):
            u = -w + 0.28 + (2 * w - 0.56) * (i + 0.5) / 24
            a = w - 0.128
            p = [(xc + u, y - a), (xc + a, y + u), (xc + u, y + a), (xc - a, y + u)][face]
            s.box(p[0] - 0.035, p[1] - 0.035, eave - 0.3, p[0] + 0.035, p[1] + 0.035, eave - 0.24, GOLD)
    s.box(xc - w + 0.35, y - w + 0.35, eave - 0.12, xc + w - 0.35, y + w - 0.35, eave - 0.02, "trim")
    hues = ["#7a3f36", "#40505c", "#8f7440", "#6b5668"]
    z = eave
    for tier, (r, h) in enumerate(((w - 0.42, 0.85), (w - 0.72, 0.8))):
        n = 6 if tier == 0 else 5
        for i in range(n):
            for face in range(4):
                u = -r + 2 * r * i / n
                p = [(xc + u, y - r), (xc + r, y + u), (xc - u, y + r), (xc - r, y - u)][face]
                s.lathe(*p, [(0.09, z - 0.01), (0.09, z + 0.06), (0.055, z + 0.09), (0.05, z + h - 0.24), (0.08, z + h - 0.16), (0.1, z + h - 0.11)], hues[(i + face) % 4], sides=9)
        s.sweep([(-0.18, 0), (0.12, 0), (0.12, 0.08), (0.2, 0.14), (0.2, 0.2), (-0.18, 0.2)], ring(r, z + h - 0.12), "trim", closed=True)
        z += h + 0.08
        if tier == 0:
            s.box(xc - r - 0.05, y - r - 0.05, z - 0.03, xc + r + 0.05, y + r + 0.05, z + 0.005, "trim")
    octo = lambda r, q: [(xc + r * math.cos(math.pi * (i + 0.5) / 4), y + r * math.sin(math.pi * (i + 0.5) / 4), q) for i in range(8)]
    body = top - z
    s.solid(octo(w - 0.42, z - 0.02), octo(0.78, z + body * 0.42), "trim")
    s.solid(octo(0.86, z + body * 0.42 - 0.01), octo(0.86, z + body * 0.42 + 0.09), "trim")
    for i in range(8):
        px, py, _ = octo(0.68, 0)[i]
        s.tube(px, py, z + body * 0.42 + 0.08, z + body * 0.66, 0.05, "trim", sides=8)
    s.lathe(xc, y, [(0.46, z + body * 0.42 + 0.08), (0.48, z + body * 0.52), (0.36, z + body * 0.6), (0.0, z + body * 0.65)], GOLD, sides=16)
    s.solid(octo(0.84, z + body * 0.66 - 0.01), octo(0.84, z + body * 0.7), "trim")
    s.solid(octo(0.76, z + body * 0.7 - 0.01), octo(0.05, z + body * 0.93), "trim")
    s.lathe(xc, y, [(0.0, top - 0.3), (0.11, top - 0.22), (0.15, top - 0.12), (0.11, top - 0.03), (0, top)], "trim", sides=12)


@_g("trim")
def high_altar(s, x, y, z, tabernacle=True, screen=False):
    """The high altar like a carved tomb with wavy flutes, its candlesticks and cross, with the small domed tabernacle on
    a ledge behind, or a folding gilt screen of arches in the years the tabernacle was elsewhere."""
    s.box(x - 0.62, y - 1.72, z, x + 0.62, y + 1.72, z + 0.12, "trim")
    s.box(x - 0.5, y - 1.55, z + 0.12, x + 0.5, y + 1.55, z + 0.94, "trim")
    s.box(x - 0.62, y - 1.75, z + 0.94, x + 0.62, y + 1.75, z + 1.06, "trim")
    for i in range(20):  # flutes on the front
        u = y - 1.24 + 2.48 * (i + 0.5) / 20
        s.sweep([(-0.03, 0), (0.03, 0), (0.0, 0.035)], [(x + 0.495, u + 0.05 * math.sin(k * math.pi / 3), z + 0.2 + 0.11 * k) for k in range(7)], "#cfc6b2", up=(1, 0, 0))
    for sgn in (-1, 1):
        s.box(x + 0.49, y + sgn * 1.42 - 0.13, z + 0.14, x + 0.56, y + sgn * 1.42 + 0.13, z + 0.93, "trim")
    back = x - 1.0
    s.box(back - 0.3, y - 1.7, z, back + 0.3, y + 1.7, z + 1.28, "trim")
    for sgn in (-1, 1):
        for k in range(3):
            yy = y + sgn * (0.62 + 0.42 * k)
            s.lathe(back, yy, [(0.09, z + 1.27), (0.09, z + 1.31), (0.03, z + 1.36), (0.045, z + 1.55), (0.025, z + 1.75), (0.06, z + 1.82)], GOLD, sides=10)
            s.tube(back, yy, z + 1.81, z + 2.25, 0.025, "#f2ead6", sides=8)
            s.lathe(back, yy, [(0.012, z + 2.25), (0.02, z + 2.29), (0, z + 2.35)], "~#ffdf9a", sides=6)
    if tabernacle:
        s.box(back - 0.28, y - 0.4, z + 1.27, back + 0.28, y + 0.4, z + 1.42, "trim")
        for a, b in ((-0.22, -0.3), (0.22, -0.3), (-0.22, 0.3), (0.22, 0.3)):
            s.tube(back + a, y + b, z + 1.41, z + 2.0, 0.045, "#a8553f", sides=8)
        s.box(back - 0.16, y - 0.2, z + 1.41, back + 0.16, y + 0.2, z + 1.95, GOLD)
        s.box(back - 0.3, y - 0.38, z + 1.99, back + 0.3, y + 0.38, z + 2.1, "trim")
        s.solid([(back - 0.27, y - 0.35, z + 2.09), (back + 0.27, y - 0.35, z + 2.09), (back + 0.27, y + 0.35, z + 2.09), (back - 0.27, y + 0.35, z + 2.09)],
                [(back - 0.02, y - 0.02, z + 2.6), (back + 0.02, y - 0.02, z + 2.6), (back + 0.02, y + 0.02, z + 2.6), (back - 0.02, y + 0.02, z + 2.6)], "#d9b765")
        s.lathe(back, y, [(0, z + 2.55), (0.06, z + 2.62), (0, z + 2.7)], GOLD, sides=8)
    if screen:
        for i in range(7):
            yy = y - 1.5 + 0.5 * i
            _holed_x = [(yy - 0.245, z + 1.27), (yy - 0.245, z + 2.5), (yy + 0.245, z + 2.5), (yy + 0.245, z + 1.27)]
            s.solid([(back - 0.24, a, b) for a, b in _holed_x], [(back - 0.2, a, b) for a, b in _holed_x], GOLD)
            path = [(back - 0.19, yy - 0.18, z + 1.35)] + [(back - 0.19, yy - 0.18 * math.cos(math.pi * k / 8), z + 2.15 + 0.18 * math.sin(math.pi * k / 8)) for k in range(9)] + [(back - 0.19, yy + 0.18, z + 1.35)]
            s.sweep([(-0.02, -0.02), (0.02, -0.02), (0.02, 0.02), (-0.02, 0.02)], path, "#8a6420", up=(1, 0, 0))
    s.box(back + 0.02, y - 0.02, z + (2.72 if tabernacle else 1.3), back + 0.05, y + 0.02, z + (3.2 if tabernacle else 2.1), IRON)
    zc = z + (3.02 if tabernacle else 1.86)
    s.box(back + 0.018, y - 0.17, zc, back + 0.052, y + 0.17, zc + 0.04, IRON)


@_g("trim")
def aisle_altar(s, x, y, z, statue, width=3.6, cloth="#a34f34", field="#c9a35a"):
    """The altar at the west end of an aisle, facing east: two yellow marble columns carry a beam, a row of little
    columns and a gable with a cross; inside, a patterned cloth or gold field, the altar, and a white statue on a
    bracket (`statue` true) or a crucifix under a small canopy (false)."""
    h, yel = width / 2, "#c99b4e"
    s.box(x, y - h - 0.25, z, x + 1.5, y + h + 0.25, z + 0.16, "trim")
    s.box(x + 0.02, y - h + 0.25, z + 0.15, x + 0.1, y + h - 0.25, z + 4.9, field if not statue else cloth)
    if statue:  # the woven pattern
        for i in range(8):
            for j in range(13):
                yy, zz = y - h + 0.5 + (width - 1.0) * (i + 0.5 * (j % 2)) / 8, z + 1.5 + 0.26 * j
                if abs(yy - y) < h - 0.35:
                    s.solid([(x + 0.09, yy + a, zz + b) for a, b in ((-0.1, 0), (0, -0.1), (0.1, 0), (0, 0.1))], [(x + 0.108, yy + a, zz + b) for a, b in ((-0.1, 0), (0, -0.1), (0.1, 0), (0, 0.1))], "#d3a94f" if (i + j) % 2 else "#3c4a40")
    for sgn in (-1, 1):
        yy = y + sgn * (h - 0.32)
        s.box(x + 0.135, yy - 0.34, z + 0.13, x + 0.8, yy + 0.34, z + 0.4, "#2c2825")
        s.lathe(x + 0.46, yy, [(0.32, z + 0.39), (0.33, z + 0.5), (0.27, z + 0.58), (0.26, z + 0.66)], "trim", sides=18)
        s.lathe(x + 0.46, yy, [(0.255, z + 0.65), (0.255, z + 2.4), (0.22, z + 4.25)], "+" + yel, sides=20)
        s.lathe(x + 0.46, yy, [(0.24, z + 4.24), (0.22, z + 4.32), (0.31, z + 4.55), (0.26, z + 4.6), (0.38, z + 4.84)], "trim", sides=12)
        s.box(x + 0.1, yy - 0.36, z + 4.83, x + 0.82, yy + 0.36, z + 4.93, "trim")
    s.box(x + 0.02, y - h - 0.08, z + 4.92, x + 0.86, y + h + 0.08, z + 5.22, "trim")
    s.box(x + 0.02, y - h - 0.2, z + 5.21, x + 0.98, y + h + 0.2, z + 5.34, "trim")
    s.box(x + 0.035, y - h + 0.1, z + 5.33, x + 0.3, y + h - 0.1, z + 5.92, "#b98a70")
    for i in range(5):
        yy = y - h + 0.3 + (width - 0.6) * i / 4
        s.lathe(x + 0.62, yy, [(0.1, z + 5.33), (0.1, z + 5.4), (0.07, z + 5.43), (0.065, z + 5.76), (0.12, z + 5.9)], ["#8c4a3a", "#8d8d92", "#c0913f", "#8d8d92", "#8c4a3a"][i], sides=10)
    s.box(x + 0.02, y - h - 0.05, z + 5.9, x + 0.9, y + h + 0.05, z + 6.04, "trim")
    ring = [(y - h - 0.12, z + 6.03), (y + h + 0.12, z + 6.03), (y, z + 7.0)]
    s.solid([(x + 0.02, a, b) for a, b in ring], [(x + 0.8, a, b) for a, b in ring], "trim")
    ring = [(y - h + 0.45, z + 6.13), (y + h - 0.45, z + 6.13), (y, z + 6.8)]
    s.solid([(x + 0.79, a, b) for a, b in ring], [(x + 0.812, a, b) for a, b in ring], "#c9c2b2")
    s.box(x + 0.37, y - 0.05, z + 6.9, x + 0.47, y + 0.05, z + 7.55, "trim")
    s.box(x + 0.365, y - 0.24, z + 7.2, x + 0.475, y + 0.24, z + 7.3, "trim")
    s.box(x + 0.12, y - 1.25, z + 0.15, x + 0.95, y + 1.25, z + 1.1, "trim")  # the altar table
    s.box(x + 0.12, y - 1.35, z + 1.09, x + 1.05, y + 1.35, z + 1.2, "trim")
    s.box(x + 0.94, y - 0.7, z + 0.35, x + 0.965, y + 0.7, z + 0.98, "#bdb5a6")
    for a in (-0.66, -0.2, 0.2, 0.66):
        s.tube(x + 0.99, y + a, z + 0.34, z + 0.99, 0.045, "#8c4a3a", sides=8)
    if statue:
        s.box(x + 0.12, y - 1.2, z + 1.19, x + 0.42, y + 1.2, z + 1.55, "trim")
        s.box(x + 0.12, y - 0.3, z + 1.54, x + 0.44, y + 0.3, z + 2.05, "trim")
        s.lathe(x + 0.36, y, [(0.02, z + 2.35), (0.16, z + 2.5), (0.3, z + 2.72), (0.33, z + 2.82), (0.33, z + 2.88)], "#8a7a5c", sides=12)
        _statue(s, x + 0.38, y, z + 2.87, 1.55, "trim", child=statue == "child")
    else:
        s.box(x + 0.12, y - 1.0, z + 1.19, x + 0.55, y + 1.0, z + 1.6, "trim")
        for sgn in (-1, 1):
            s.solid([(x + 0.54, y + sgn * 0.68 + 0.15 * c, z + 1.4 + 0.15 * n) for c, n in CIRCLE[::2]], [(x + 0.562, y + sgn * 0.68 + 0.15 * c, z + 1.4 + 0.15 * n) for c, n in CIRCLE[::2]], "#b58a68")
        s.box(x + 0.5, y - 0.26, z + 1.22, x + 0.6, y + 0.26, z + 1.78, "#7c4334")
        for a in (-0.36, 0.36):
            for b in (0.2, 0.5):
                s.tube(x + b, y + a, z + 1.59, z + 2.45, 0.05, "#7c4334", sides=8)
        s.box(x + 0.13, y - 0.45, z + 2.44, x + 0.58, y + 0.45, z + 2.75, "trim")
        s.solid([(x + 0.15, y - 0.4, z + 2.74), (x + 0.56, y - 0.4, z + 2.74), (x + 0.56, y + 0.4, z + 2.74), (x + 0.15, y + 0.4, z + 2.74)], [(x + 0.34, y - 0.03, z + 3.3), (x + 0.38, y - 0.03, z + 3.3), (x + 0.38, y + 0.03, z + 3.3), (x + 0.34, y + 0.03, z + 3.3)], "trim")
        s.box(x + 0.35, y - 0.025, z + 1.7, x + 0.39, y + 0.025, z + 2.38, "#d9d4c8")
        s.box(x + 0.348, y - 0.2, z + 2.1, x + 0.392, y + 0.2, z + 2.15, "#d9d4c8")


def _statue(s, x, y, z, h, mat, child=False, face=(1, 0), arms="open"):
    """A robed standing figure, turned toward `face`, plain but readable: folds, shoulders, head, arms."""
    k = h / 1.7
    prof = [(0.26, 0), (0.27, 0.06), (0.22, 0.5), (0.2, 0.9), (0.24, 1.22), (0.21, 1.36), (0.09, 1.42), (0.075, 1.46), (0.11, 1.54), (0.115, 1.62), (0.08, 1.7), (0, 1.73)]
    s.lathe(x, y, [(r * k, z + v * k) for r, v in prof], mat, sides=14)
    fx, fy = face
    for i in range(7):  # folds
        a = math.pi * (i - 3) / 7
        c, n = fx * math.cos(a) - fy * math.sin(a), fy * math.cos(a) + fx * math.sin(a)
        s.rod((x + 0.255 * k * c, y + 0.255 * k * n, z + 0.03), (x + 0.19 * k * c, y + 0.19 * k * n, z + 0.95 * k), 0.025 * k, mat, sides=5)
    sx, sy = -fy, fx
    for sgn in (-1, 1):
        sh = (x + sgn * sx * 0.2 * k, y + sgn * sy * 0.2 * k, z + 1.27 * k)
        el = (x + (sgn * sx * 0.31 + fx * 0.08) * k, y + (sgn * sy * 0.31 + fy * 0.08) * k, z + 0.98 * k)
        ha = (x + (sgn * sx * (0.4 if arms == "open" else 0.08) + fx * 0.24) * k, y + (sgn * sy * (0.4 if arms == "open" else 0.08) + fy * 0.24) * k, z + (0.84 if arms == "open" else 1.12) * k)
        s.rod(sh, el, 0.07 * k, mat, sides=7)
        s.rod(el, ha, 0.055 * k, mat, sides=7)
    if child:
        s.lathe(x + (fx * 0.2 + sx * 0.12) * k, y + (fy * 0.2 + sy * 0.12) * k, [(0.1 * k, z + 1.05 * k), (0.11 * k, z + 1.25 * k), (0.05 * k, z + 1.36 * k), (0.075 * k, z + 1.44 * k), (0, z + 1.52 * k)], mat, sides=10)


@_g("trim")
def statues(s, items):
    """Robed figures and groups that photos show: `at` [x, y, z], `h`, `face` [x, y], `kind` (standing, joseph, pieta), `color`."""
    for it in items:
        x, y, z = it["at"]
        m, f = it.get("color", "trim"), it.get("face", [1, 0])
        if it.get("kind") == "pieta":
            k = it["h"] / 1.5
            s.lathe(x, y, [(0.55 * k, z), (0.58 * k, z + 0.35 * k), (0.42 * k, z + 0.55 * k), (0.26 * k, z + 0.85 * k), (0.25 * k, z + 1.05 * k), (0.1 * k, z + 1.18 * k), (0.15 * k, z + 1.3 * k), (0.15 * k, z + 1.42 * k), (0, z + 1.52 * k)], m, sides=14)
            sx, sy = -f[1], f[0]
            p = lambda a, b, c: (x + (sx * a + f[0] * b) * k, y + (sy * a + f[1] * b) * k, z + c * k)
            s.rod(p(-0.45, 0.35, 0.85), p(0.15, 0.45, 0.55), 0.15 * k, m, sides=9)
            s.rod(p(0.15, 0.45, 0.55), p(0.62, 0.5, 0.42), 0.1 * k, m, sides=8)
            s.rod(p(0.62, 0.5, 0.42), p(0.95, 0.55, 0.05), 0.07 * k, m, sides=8)
            s.rod(p(-0.35, 0.42, 0.75), p(-0.2, 0.62, 0.2), 0.05 * k, m, sides=7)
            q = p(-0.53, 0.36, 0.97)
            s.lathe(q[0], q[1], [(0, q[2] - 0.13 * k), (0.1 * k, q[2] - 0.05 * k), (0.11 * k, q[2] + 0.05 * k), (0, q[2] + 0.14 * k)], m, sides=10)
        else:
            _statue(s, x, y, z, it["h"], m, child=it.get("kind") == "joseph", face=f, arms=it.get("arms", "open"))


@_g("trim")
def stone_frame(s, items):
    """Big stone frames in the aisles, for a wall that faces +y or -y: two round columns or flat piers, a beam and a
    broken curved gable with a shield. Each item: `at` [x, y], `face` (N or S, the way it looks), `w`, `z`, `top` (of the
    beam), `panel` (color of a flat back) and `flat` true for piers."""
    for it in items:
        start = len(s.verts)
        h, z, t = it["w"] / 2, it["z"], it["top"]
        for sgn in (-1, 1):
            x = sgn * (h - 0.28)
            s.box(x - 0.36, -0.55, z, x + 0.36, 0.02, z + 0.5, "trim")
            if it.get("flat"):
                s.box(x - 0.27, -0.4, z + 0.49, x + 0.27, 0.02, t - 0.35, "trim")
            else:
                s.lathe(x, -0.27, [(0.27, z + 0.49), (0.28, z + 0.58), (0.23, z + 0.64), (0.225, z + 2.0), (0.195, t - 0.55), (0.24, t - 0.45), (0.27, t - 0.36)], "trim", sides=18)
            s.box(x - 0.34, -0.55, t - 0.37, x + 0.34, 0.02, t + 0.45, "trim")
            s.box(x - 0.42, -0.63, t + 0.44, x + 0.42, 0.02, t + 0.6, "trim")
            curve = [(sgn * (h + 0.12), t + 0.59)] + [(sgn * (h + 0.12 - (h * 0.72) * math.sin(math.pi / 2 * k / 8)), t + 0.62 + 0.95 * (1 - math.cos(math.pi / 2 * k / 8)) ** 0.8) for k in range(1, 9)]
            outer = curve
            inner = [(x2, z2 - 0.24) for x2, z2 in curve[::-1]]
            inner[-1] = (inner[-1][0], t + 0.585)
            ring = outer + [(p, max(q, t + 0.585)) for p, q in inner[:-1]]
            s.solid([(a, -0.6, b) for a, b in ring], [(a, 0.02, b) for a, b in ring], "trim")
        s.box(-h + 0.5, -0.3, t - 0.36, h - 0.5, 0.02, t + 0.45, "trim")
        shield = [(-0.42, t + 1.35), (0.42, t + 1.35), (0.46, t + 0.95), (0.25, t + 0.62), (0, t + 0.5), (-0.25, t + 0.62), (-0.46, t + 0.95)]
        s.solid([(a, -0.42, b) for a, b in shield], [(a, 0.0, b) for a, b in shield], "trim")
        shield = [(a * 0.75, t + 0.95 + (b - t - 0.95) * 0.75) for a, b in shield]
        s.solid([(a, -0.45, b) for a, b in shield], [(a, -0.41, b) for a, b in shield], "#a08a6a")
        if it.get("panel"):
            s.box(-h + 0.55, -0.06, z + 0.008, h - 0.55, 0.012, t - 0.35, it["panel"])
        if it.get("niche"):
            nw, nh = it["niche"]
            s.box(-nw / 2 - 0.16, -0.12, z + 0.9, nw / 2 + 0.16, 0.0, z + 1.1 + nh + 0.18, "trim")
            s.box(-nw / 2, -0.128, z + 1.1, nw / 2, 0.034, z + 1.1 + nh, "#7d6a55")
            s.box(-nw / 2 - 0.2, -0.75, z, nw / 2 + 0.2, -0.05, z + 1.0, "trim")
        x, y = it["at"]
        if it["face"] == "S":
            s.verts[start:] = [(x + a, y + b, c) for a, b, c in s.verts[start:]]
        else:
            s.verts[start:] = [(x - a, y - b, c) for a, b, c in s.verts[start:]]


@_g("trim")
def wainscot(s, runs):
    """Stone paneling along the aisle walls: courses of blocks, flat pilasters with leafy heads and a molded cap.
    Each run: `a`, `b` (room on the right going from a to b), `z`, `h`, `pilasters` (distances), `doors`: groups of three
    dark confession doors (distance of the middle one)."""
    for r in runs:
        start, length, z, h = len(s.verts), math.dist(r["a"], r["b"]), r["z"], r["h"]
        s.box(0, -0.05, z, length, 0.02, z + h, "trim")
        s.box(0, -0.11, z, length, 0.0, z + 0.28, "trim")
        for k in range(1, 6):
            zz = z + 0.28 + (h - 0.6) * k / 6
            s.box(0.007, -0.056, zz, length - 0.007, 0.03, zz + 0.018, "#8d7c62")
        prof = [(o - 0.02 if o < 1e-6 else o, v) for o, v in SHAPES["eave"](0.24, 0.34)]
        s.sweep(prof, [(0, -0.05, z + h - 0.32), (length, -0.05, z + h - 0.32)], "trim")
        for p in r.get("pilasters", []):
            s.box(p - 0.3, -0.15, z, p + 0.3, 0.0, z + 0.4, "trim")
            s.box(p - 0.24, -0.12, z + 0.39, p + 0.24, 0.0, z + h - 0.78, "trim")
            s.solid([(p - 0.24, -0.12, z + h - 0.79), (p + 0.24, -0.12, z + h - 0.79), (p + 0.24, 0.0, z + h - 0.79), (p - 0.24, 0.0, z + h - 0.79)],
                    [(p - 0.33, -0.2, z + h - 0.33), (p + 0.33, -0.2, z + h - 0.33), (p + 0.33, 0.0, z + h - 0.33), (p - 0.33, 0.0, z + h - 0.33)], "trim")
        for c in r.get("doors", []):
            for d in (-1.35, 0, 1.35):
                s.box(c + d - 0.52, -0.085, z, c + d + 0.52, 0.01, z + 2.45, "trim")
                s.box(c + d - 0.42, -0.1, z + 0.01, c + d + 0.42, 0.035, z + 2.32, WOOD)
                for j in range(3):
                    s.box(c + d - 0.32, -0.118, z + 0.14 + 0.73 * j, c + d + 0.32, -0.09, z + 0.76 + 0.73 * j, DARK)
                    s.prism([(c + d + 0.12 * u, z + 0.45 + 0.73 * j + 0.12 * v) for u, v in CIRCLE[::2]], -0.135, -0.11, WOOD)
            s.box(c - 1.95, -0.16, z + 2.46, c + 1.95, 0.0, z + 2.6, "trim")
            s.box(c - 0.55, -0.1, z + 2.59, c + 0.55, 0.0, z + 3.1, "trim")
            s.box(c - 0.03, -0.115, z + 2.68, c + 0.03, -0.09, z + 3.0, "#8d7c62")
            s.box(c - 0.12, -0.115, z + 2.86, c + 0.12, -0.09, z + 2.91, "#8d7c62")
        _run(s, start, r["a"], r["b"])


@_g("trim")
def gilt_screens(s, items, z, h=2.55):
    """White marble screens between the sanctuary and the aisles: a solid foot, pierced side panels and a gilt iron
    grille in the middle. Each item: [x0, x1, y]."""
    for x0, x1, y in items:
        w = x1 - x0
        s.box(x0, y - 0.1, z, x1, y + 0.1, z + 0.85, "trim")
        s.box(x0, y - 0.13, z + 0.84, x1, y + 0.13, z + 0.93, "trim")
        s.box(x0, y - 0.13, z + h - 0.25, x1, y + 0.13, z + h, "trim")
        for a, b in ((x0, x0 + w * 0.22), (x1 - w * 0.22, x1)):
            holes = []
            for i in range(3):
                for j in range(7):
                    cx, cz = a + (b - a) * (i + 0.5) / 3, z + 0.93 + (h - 1.18) * (j + 0.5) / 7
                    q = min((b - a) / 3, (h - 1.18) / 7) * 0.36
                    holes.append([(cx - q, cz), (cx, cz + q), (cx + q, cz), (cx, cz - q)])
            start = len(s.verts)
            _holed(s, [[(a, z + 0.92), (b, z + 0.92), (b, z + h - 0.24), (a, z + h - 0.24)]] + holes, y - 0.07, y + 0.07, "trim")
        a, b = x0 + w * 0.22, x1 - w * 0.22
        n = max(4, int((b - a) / 0.16))
        for i in range(1, n):
            s.box(a + (b - a) * i / n - 0.012, y - 0.012, z + 0.92, a + (b - a) * i / n + 0.012, y + 0.012, z + h - 0.24, GOLD)
        for j in range(1, 9):
            zz = z + 0.92 + (h - 1.16) * j / 9
            s.box(a - 0.005, y - 0.018, zz - 0.012, b + 0.005, y + 0.018, zz + 0.012, GOLD)


@_g("trim")
def pulpits(s, items):
    """White marble pulpits with a round inlay in the front and balls on the corners. Each item: [x, y, z, width, face]
    with `face` 1 to look east."""
    for x, y, z, w in items:
        s.box(x - 0.5, y - w / 2, z, x + 0.5, y + w / 2, z + 0.12, "trim")
        s.box(x - 0.42, y - w / 2 + 0.08, z + 0.11, x + 0.42, y + w / 2 - 0.08, z + 1.08, "trim")
        s.box(x - 0.5, y - w / 2, z + 1.07, x + 0.5, y + w / 2, z + 1.2, "trim")
        s.solid([(x + 0.41, y + 0.26 * c, z + 0.6 + 0.26 * n) for c, n in CIRCLE], [(x + 0.432, y + 0.26 * c, z + 0.6 + 0.26 * n) for c, n in CIRCLE], "#8c7a70")
        s.box(x + 0.42, y - 0.03, z + 0.4, x + 0.444, y + 0.03, z + 0.8, "#2a2622")
        s.box(x + 0.42, y - 0.2, z + 0.57, x + 0.446, y + 0.2, z + 0.63, "#2a2622")
        for a in (-0.42, 0.42):
            for b in (-w / 2 + 0.08, w / 2 - 0.08):
                s.lathe(x + a, y + b, [(0.05, z + 1.19), (0.1, z + 1.28), (0.1, z + 1.34), (0, z + 1.43)], "trim", sides=10)


@_g("trim")
def rail(s, items, z, h=0.95):
    """Low white marble rails with sunk round panels. Each item: [[x0, y0], [x1, y1]]."""
    for a, b in items:
        start, length = len(s.verts), math.dist(a, b)
        s.box(0, -0.14, z, length, 0.14, z + 0.14, "trim")
        s.box(0, -0.09, z + 0.13, length, 0.09, z + h - 0.11, "trim")
        s.box(0, -0.16, z + h - 0.12, length, 0.16, z + h, "trim")
        n = max(1, round(length / 1.15))
        for i in range(n):
            c = length * (i + 0.5) / n
            r = min(0.24, length / n * 0.35)
            for y0, y1 in ((-0.105, -0.08), (0.08, 0.105)):
                s.prism([(c + r * u, z + 0.49 + r * v) for u, v in CIRCLE], y0, y1, "#cbbfa8")
        _run(s, start, a, b)


@_g()
def loft_front(s, x, y0, y1, z0, z1, floor, door_w, door_h):
    """The marble wall under and in front of the choir loft, facing west: panels in yellow marble, flat piers with vine
    panels, a frieze with three inlaid signs, and the middle door in a white gabled frame."""
    mid, white = (y0 + y1) / 2, "#d9d5ca"
    start = len(s.verts)
    L = y1 - y0
    c = L / 2
    for sgn in (-1, 1):  # drawn as a wall facing -y, x = distance from the south end
        for p in (c + sgn * 2.02, c + sgn * 6.45):
            s.box(p - 0.42, -0.1, z0, p + 0.42, 0.02, z1 + 0.18, "wall")
            s.box(p - 0.2, -0.112, floor + 0.35, p + 0.2, 0.0, z1 - 0.5, white)
            for k in range(6):
                zz = floor + 0.5 + (z1 - 0.7 - floor - 0.5) * (k + 0.5) / 6
                s.sweep([(-0.025, 0), (0.025, 0), (0.025, 0.012), (-0.025, 0.012)], [(p + 0.09 * math.sin(t), -0.112, zz - 0.1 + 0.2 * t / math.pi / 1.5) for t in (math.pi * q / 6 for q in range(10))], "#5c4a3a", up=(0, -1, 0))
        s.box(c + sgn * 4.24 - 1.3, -0.035, z0 + 0.9, c + sgn * 4.24 + 1.3, 0.01, z0 + 3.6, "+#c9a55c")
        s.box(c + sgn * 4.24 - 1.55, -0.13, z0 + 3.7, c + sgn * 4.24 + 1.55, 0.01, z0 + 3.86, white)
    s.box(0, -0.08, z0 + 0.007, L, 0.04, z0 + 0.5, "#5a4a3a")
    for z, d, h in ((floor - 0.28, 0.2, 0.26), (z1 - 0.14, 0.16, 0.16)):
        s.sweep([(o - 0.02 if o < 1e-6 else o, v) for o, v in SHAPES["string"](d, h)], [(0, 0, z), (L, 0, z)], "wall")
    for d in (-4.24, 0, 4.24):  # the inlaid signs
        s.box(c + d - 0.85, -0.03, floor + 0.35, c + d + 0.85, 0.0, z1 - 0.45, white)
        zc = (floor + 0.35 + z1 - 0.45) / 2
        _holed(s, [[(c + d + 0.27 * u, zc + 0.27 * v) for u, v in CIRCLE], [(c + d + 0.2 * u, zc + 0.2 * v) for u, v in CIRCLE]], -0.042, -0.02, "#4f4038")
        s.box(c + d - 0.72, -0.04, zc + 0.02, c + d - 0.3, -0.02, zc + 0.06, "#4f4038")
        s.box(c + d + 0.3, -0.04, zc + 0.02, c + d + 0.72, -0.02, zc + 0.06, "#4f4038")
        for e in (-0.55, 0.55):
            s.box(c + d + e - 0.02, -0.044, zc - 0.25, c + d + e + 0.02, -0.02, zc + 0.27, "#4f4038")
    h, dz = door_w / 2, z0 + door_h  # the door's frame
    _holed(s, [[(c - h - 0.22, z0), (c - h - 0.22, dz + 0.24), (c + h + 0.22, dz + 0.24), (c + h + 0.22, z0), (c + h - 0.007, z0), (c + h - 0.007, dz - 0.007), (c - h + 0.007, dz - 0.007), (c - h + 0.007, z0)]], -0.12, 0.01, white)
    s.box(c - h - 0.26, -0.15, dz + 0.23, c + h + 0.26, 0.01, dz + 0.68, white)
    s.box(c - h - 0.35, -0.27, dz + 0.67, c + h + 0.35, 0.01, dz + 0.82, white)
    _holed(s, [[(c - h - 0.36, dz + 0.81), (c + h + 0.36, dz + 0.81), (c, dz + 1.58)]], -0.25, 0.01, white)
    _holed(s, [[(c - h - 0.02, dz + 0.89), (c + h + 0.02, dz + 0.89), (c, dz + 1.41)]], -0.262, -0.24, "#b9b4a6")
    s.verts[start:] = [(x + v, y1 - u, z) for u, v, z in s.verts[start:]]


@_g("trim")
def loft_lamps(s, x, ys, z):
    """The light pillars on the parapet of the loft: short yellow marble columns with a glass lamp on top."""
    for y in ys:
        s.box(x, y - 0.2, z, x + 0.4, y + 0.2, z + 0.16, "#d9d5ca")
        s.lathe(x + 0.2, y, [(0.13, z + 0.15), (0.1, z + 0.26), (0.09, z + 1.2), (0.16, z + 1.3)], "trim", sides=14)
        s.lathe(x + 0.2, y, [(0.12, z + 1.29), (0.17, z + 1.43), (0.17, z + 1.63), (0.1, z + 1.8), (0, z + 1.85)], "~#ffe9bd", sides=14)


@_g("wood")
def organ(s, x, centers, z, w=1.75):
    """Two groups of organ pipes on carved dark cases between the loft windows: pipes step up to the middle."""
    for y in centers:
        s.box(x - 0.62, y - w / 2, z, x + 0.25, y + w / 2, z + 0.55, "wood")
        s.box(x - 0.7, y - w / 2 - 0.08, z + 0.54, x + 0.27, y + w / 2 + 0.08, z + 0.66, "wood")
        n = 13
        for i in range(n):
            d = abs(i - (n - 1) / 2) / ((n - 1) / 2)
            yy, r = y - w / 2 + 0.1 + (w - 0.2) * i / (n - 1), 0.058
            top = z + 1.0 + 1.75 * (1 - d) ** 1.1
            s.lathe(x - 0.3, yy, [(0.02, z + 0.65), (r, z + 0.88), (r, top)], "#8c8f93", sides=10)
            s.box(x - 0.37, yy - 0.025, z + 0.95, x - 0.355, yy + 0.025, z + 1.02, IRON)


@_g("trim")
def round_dome(s, center, half, spring, drum, rise, paint, dome="#c9a04e", eye=0.28):
    """A round dome on four curved corners over a square chapel. `center` [x, y], `half` the half side of the square,
    `spring` where the corners start, `drum` the foot of the dome, `rise` of the dome. `eye` is the open ring at the top."""
    cx, cy = center
    n = 48

    def edge(t, q):  # from the square at the bottom to the circle at the drum
        c, sn = math.cos(t), math.sin(t)
        m = half / max(abs(c), abs(sn))
        r = half
        k = m * (1 - q) + r * q
        return cx + k * c, cy + k * sn
    rows = []
    for j in range(7):
        q = j / 6
        row = []
        for i in range(n + 1):
            t = 2 * math.pi * i / n
            corner = min(1, (1 / max(abs(math.cos(t)), abs(math.sin(t))) - 1) / (math.sqrt(2) - 1))
            z = drum - (drum - spring) * corner * (1 - q)
            row.append((*edge(t, q), z))
        rows.append(row)
    s.sheet(rows, [[(x, y, z + 0.06) for x, y, z in r] for r in rows], paint)
    ring = [[(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), drum + z) for i in range(n + 1)] for r, z in ((half - 0.0, 0.0), (half - 0.12, 0.03), (half - 0.15, 0.14), (half - 0.07, 0.2), (half - 0.09, 0.3))]
    s.sheet(ring, [[(cx + (x - cx) * (half + 0.12) / max(0.1, math.hypot(x - cx, y - cy)), cy + (y - cy) * (half + 0.12) / max(0.1, math.hypot(x - cx, y - cy)), z + 0.02) for x, y, z in r] for r in ring], "trim")
    rows = []
    r0 = half - 0.09
    for j in range(9):
        e = (math.pi / 2 - math.asin(eye / r0)) * j / 8
        rows.append([(cx + r0 * math.cos(e) * math.cos(2 * math.pi * i / n), cy + r0 * math.cos(e) * math.sin(2 * math.pi * i / n), drum + 0.29 + rise * math.sin(e)) for i in range(n + 1)])
    s.sheet(rows, [[(x, y, z + 0.08) for x, y, z in r] for r in rows], dome)
    s.tube(cx, cy, drum + 0.24 + rise * 0.99, drum + 0.36 + rise, eye + 0.06, "#2b2521", sides=20)


@_g("trim")
def coffer_vault(s, x0, x1, y0, y1, spring, cells=11, rows=9):
    """A round tunnel vault over a chapel (axis north-south) with rows of eight-sided sunk panels holding rosettes."""
    r, cx = (x1 - x0) / 2, (x0 + x1) / 2
    n = 28
    under = [[(cx - r * math.cos(math.pi * i / n), y, spring + r * math.sin(math.pi * i / n)) for i in range(n + 1)] for y in (y0, (y0 + y1) / 2, y1)]
    s.sheet(under, [[(cx + (x - cx) * 1.03, y, spring + (z - spring) * 1.03 + 0.05) for x, y, z in row] for row in under], "trim")

    def on(t, y, q):
        return cx - (r - q) * math.cos(t), y, spring + (r - q) * math.sin(t)
    da, dy = math.pi / cells, (y1 - y0) / rows
    for i in range(cells):
        for j in range(rows):
            t, y = da * (i + 0.5), y0 + dy * (j + 0.5)
            a, b = min(da * r, dy) * 0.42 / r, min(da * r, dy) * 0.42
            octo = [(t + a * math.cos(math.pi * (k + 0.5) / 4) * 1.08, y + b * math.sin(math.pi * (k + 0.5) / 4) * 1.08) for k in range(8)]
            for scale, q0, q1, m in ((1.0, -0.07, 0.045, "#a89878"), (0.8, 0.04, 0.09, "#7f6f56"), (0.52, 0.02, 0.13, "trim")):
                ring = [(t + (u - t) * scale, y + (v - y) * scale) for u, v in octo]
                s.solid([on(u, v, q0 - 0.03) for u, v in ring], [on(u, v, q1) for u, v in ring], m)


@_g("trim")
def painted_panel(s, items):
    """Flat pictures and hangings that photos show, in a molded frame, as plain color fields: `a`, `b` (feet of the frame,
    room on the right going from a to b), `z` [bottom, top], `colors` (rows of bands from the bottom), `frame` width, `arch`
    true for a round head, `figures` true for a row of standing saints."""
    for it in items:
        start, L, (z0, z1), f = len(s.verts), math.dist(it["a"], it["b"]), it["z"], it.get("frame", 0.1)
        o = dict(at=L / 2, w=L - 2 * f, sill=z0 + f, head=z1 - f, top="round" if it.get("arch") else "flat")
        if f:
            _holed(s, [_hole(o, f), _hole(o)], -0.07, 0.01, it.get("frame_color", GOLD))
        s.prism(_hole(o, 0.004), -0.02, 0.002, it["colors"][0])
        h = (z1 - f - (o["w"] / 2 if it.get("arch") else 0) - z0 - f) / len(it["colors"])
        for k, c in enumerate(it["colors"][1:], 1):
            s.box(f + 0.02, -0.026, z0 + f + h * k, L - f - 0.02, 0.012 + 0.006 * k, z0 + f + h * (k + 1) - 0.004, c)
        if it.get("figures"):
            put = lambda poly, m, layer: _face(s, [(x, -0.03 - 0.006 * layer, z) for x, z in poly], m)
            tones = ["#2a2622", "#c7b25a", "#9d2f24", "#d9cda8", "#c26a30", "#9b1f22", "#4a3a5a", "#2d2a28"]
            n = it.get("count", 7)
            for i in range(n):
                _figure(s, put, f + 0.3 + (L - 2 * f - 0.6) * i / (n - 1), z0 + f + 0.12, 1.5 + 0.12 * (i % 2), tones[i % 8], w=0.2)
            _figure(s, put, L / 2, z0 + f + 2.5, 1.35, "#9a2f3c", w=0.42)
            for d in (-1.0, 1.0):
                _figure(s, put, L / 2 + d * min(1.0, L * 0.28), z0 + f + 2.2, 1.3, tones[2 if d < 0 else 0], w=0.2)
        if it.get("lady"):
            put = lambda poly, m, layer: _face(s, [(x, -0.03 - 0.006 * layer, z) for x, z in poly], m)
            put([(L / 2 + 0.42 * u, (z0 + z1) / 2 + 0.75 * v) for u, v in CIRCLE], "#e0bb5a", 0)
            _figure(s, put, L / 2, (z0 + z1) / 2 - 0.62, 1.25, "#2f5f5a", w=0.24, arms="#b8605a")
        _run(s, start, it["a"], it["b"])


@_g("wall")
def hall_walls(s, x0, x1, y0, y1, z, spring, painted=True, west_doors=(0, 1, 2)):
    """The painted entrance hall: a red dado with round and square panels, a light molding, warm mottled walls with
    round frames above the doors. `painted` false shows the wood paneling that hid them for some years."""
    for a, b in (((x0, y0), (x0, y1)), ((x1, y1), (x1, y0))):
        start, L = len(s.verts), y1 - y0
        doors = [L * (k + 0.5) / 3 for k in (west_doors if a[0] == x0 else range(3))]
        edges = [0.0] + [v for d in doors for v in (d - 1.28, d + 1.28)] + [L]
        for p, q in zip(edges[::2], edges[1::2]):
            if not painted:
                s.box(p + 0.01, -0.05, z + 0.01, q - 0.01, 0.01, spring - 0.6, "#7a5230")
                for k in range(int((q - p) / 0.4)):
                    s.box(p + 0.2 + 0.4 * k, -0.06, z + 0.02, p + 0.22 + 0.4 * k, -0.04, spring - 0.62, "#4e321c")
                continue
            s.box(p + 0.006, -0.007, z + 1.601, q - 0.006, 0.012, spring + 2.35, "wall")
            s.box(p + 0.01, -0.014, z + 0.01, q - 0.01, 0.01, z + 1.5, "#8a3a26")
            s.box(p + 0.01, -0.04, z + 1.5, q - 0.01, 0.01, z + 1.6, "#d9cdb0")
            s.box(p + 0.016, -0.03, z + 0.003, q - 0.016, 0.02, z + 0.16, "#2b2320")
            w = q - p
            for k in range(max(1, int(w / 0.75))):
                c = p + w * (k + 0.5) / max(1, int(w / 0.75))
                if k % 2:
                    s.box(c - 0.16, -0.022, z + 0.45, c + 0.16, 0.02, z + 1.2, "#c9a45c")
                    s.box(c - 0.1, -0.028, z + 0.51, c + 0.1, 0.03, z + 1.14, "#5a2f24")
                else:
                    s.prism([(c + 0.26 * u, z + 0.82 + 0.36 * v) for u, v in CIRCLE], -0.022, 0.02, "#c9a45c")
                    s.prism([(c + 0.2 * u, z + 0.82 + 0.3 * v) for u, v in CIRCLE], -0.028, 0.03, "#3b4a44")
        for d in doors:
            s.box(d - 1.285, -0.007, z + 3.75, d + 1.285, 0.012, spring + 2.35, "wall")
            if painted:
                _holed(s, [[(d + 0.5 * u, spring + 0.75 + 0.42 * v) for u, v in CIRCLE], [(d + 0.4 * u, spring + 0.75 + 0.32 * v) for u, v in CIRCLE]], -0.09, 0.03, "#b9ac8c")
        _run(s, start, a, b)


@generator("site", main=("trim",), building=B)
def yard_gate(s, items, gates=()):
    """Square gate posts of banded stone with molded caps and lidded urns with iron scrolls: [x, y, foot, height, urn], and
    iron `gates` between them: [[x0, y0], [x1, y1], foot, height]."""
    railing(s, gates, spacing=0.12)
    for x, y, z, h, urn in items:
        for k in range(int(h / 0.3)):
            r = 0.36 if k % 2 else 0.33
            s.box(x - r, y - r, z + 0.3 * k + (0.002 if k else 0), x + r, y + r, z + 0.3 * (k + 1), "trim")
        t = z + 0.3 * int(h / 0.3)
        s.box(x - 0.45, y - 0.45, t, x + 0.45, y + 0.45, t + 0.14, "trim")
        s.box(x - 0.37, y - 0.37, t + 0.13, x + 0.37, y + 0.37, t + 0.24, "trim")
        if urn:
            s.lathe(x, y, [(0.2, t + 0.23), (0.12, t + 0.32), (0.13, t + 0.38), (0.3, t + 0.58), (0.33, t + 0.72), (0.22, t + 0.86), (0.12, t + 0.9), (0.17, t + 0.97), (0.05, t + 1.08), (0.07, t + 1.18), (0, t + 1.36)], "trim", sides=18)
            for sgn in (-1, 1):
                pts = [(x + sgn * (0.3 + 0.14 * math.sin(k * 0.55)), y, t + 0.52 + 0.06 * k) for k in range(7)]
                for p, q in zip(pts, pts[1:]):
                    s.rod(p, q, 0.018, IRON, sides=5)


@_g("trim")
def railing(s, runs, spacing=0.14):
    """Plain iron railings: [[x0, y0], [x1, y1], foot, height]."""
    for a, b, z, h in runs:
        start, L = len(s.verts), math.dist(a, b)
        for i in range(int(L / spacing) + 1):
            s.box(i * spacing - 0.01, -0.01, z, i * spacing + 0.01, 0.01, z + h, IRON)
        for zz in (z + 0.1, z + h - 0.12):
            s.box(0, -0.015, zz, L, 0.015, zz + 0.035, IRON)
        _run(s, start, a, b)


@_g("trim")
def wall_lamps(s, items):
    """Six-sided glass lanterns on iron brackets: [x, y, z, face x, face y]."""
    for x, y, z, fx, fy in items:
        cx, cy = x + 0.38 * fx, y + 0.38 * fy
        s.rod((x, y, z + 0.1), (cx, cy, z - 0.22), 0.025, IRON, sides=6)
        s.rod((x, y, z - 0.35), (cx, cy, z - 0.22), 0.02, IRON, sides=6)
        s.lathe(cx, cy, [(0.05, z - 0.25), (0.12, z - 0.16)], IRON, sides=6)
        s.lathe(cx, cy, [(0.115, z - 0.16), (0.17, z + 0.25)], "~#fff0cc", sides=6)
        s.lathe(cx, cy, [(0.21, z + 0.25), (0.1, z + 0.38), (0.03, z + 0.42), (0.05, z + 0.47), (0, z + 0.54)], IRON, sides=6)


@_g("trim")
def flue(s, at, r, z0, z1, cap=False):
    """The round boiler flue beside the west gable; `cap` adds the dark metal cage on top."""
    x, y = at
    s.lathe(x, y, [(r + 0.12, z0), (r + 0.12, z0 + 5.2), (r, z0 + 5.45), (r, z1)], "trim", sides=22)
    s.tube(x, y, z1 - 0.02, z1 + 0.015, r - 0.1, "#2a2522", sides=18)
    if cap:
        for i in range(10):
            a = 2 * math.pi * i / 10
            s.rod((x + (r - 0.04) * math.cos(a), y + (r - 0.04) * math.sin(a), z1), (x + (r + 0.06) * math.cos(a), y + (r + 0.06) * math.sin(a), z1 + 0.85), 0.03, "#4a2a26", sides=5)
        for z in (z1 + 0.4, z1 + 0.82):
            s.lathe(x, y, [(r + 0.0, z), (r + 0.1, z), (r + 0.1, z + 0.08), (r + 0.0, z + 0.08)], "#4a2a26", sides=18)


@_g()
def front_canopy(s, x, y, floor, depth=1.55, half=2.55, spring=5.45, crown=7.45, eave=7.35, peak=8.62):
    """The gabled canopy over the middle arch: two round columns with leafy heads, a white box with a big round arch,
    side arches, and small vaults inside."""
    x1 = x + depth
    r = crown - spring - 0.15
    r = min(r, half - 0.75)
    ring = [(-half, spring - 0.05), (-half, eave), (0, peak), (half, eave), (half, spring - 0.05), (r, spring - 0.05)] + [(r * math.cos(math.pi * k / 18), crown - r + r * math.sin(math.pi * k / 18)) for k in range(19)] + [(-r, spring - 0.05)]
    start = len(s.verts)
    _holed(s, [ring], 0, 0.42, "wall")
    s.verts[start:] = [(x1 - v, y + u, z) for u, v, z in s.verts[start:]]
    for sgn in (-1, 1):
        a, b = sorted((y + sgn * half, y + sgn * (half - 0.4)))
        s.box(x - 0.02, a + 0.002, spring + 0.9, x1 - 0.41, b - 0.002, eave - 0.004, "wall")
        s.box(x - 0.02, a + 0.004, spring - 0.05, x + 0.3, b - 0.004, spring + 0.91, "wall")
        c = y + sgn * (half - 0.42)
        for cx, col in ((x1 - 0.21, True), (x + 0.16, False)):
            if col:
                s.box(cx - 0.36, c - 0.36, floor - 0.6, cx + 0.36, c + 0.36, floor + 0.14, "wall")
                s.lathe(cx, c, [(0.31, floor + 0.13), (0.32, floor + 0.23), (0.25, floor + 0.3), (0.24, floor + 1.6), (0.205, spring - 0.6), (0.24, spring - 0.56), (0.21, spring - 0.5), (0.31, spring - 0.22), (0.27, spring - 0.18), (0.36, spring - 0.1)], "wall", sides=18)
                s.box(cx - 0.36, c - 0.38, spring - 0.11, cx + 0.23, c + 0.38, spring - 0.046, "wall")
            else:
                s.box(cx - 0.18, c - 0.24, floor - 0.3, cx + 0.12, c + 0.24, spring - 0.046, "wall")
