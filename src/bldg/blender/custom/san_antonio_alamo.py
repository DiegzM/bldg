"""The Alamo, San Antonio de Valero, Texas (san-antonio-alamo): this building's own generators.

Everything is drawn in the building's own coordinates (x, y in meters, z up). A wall is a run from a to b along its outer
face with the building on its left: u runs along it, d goes into it. A wall that was broken and later raised is two
parts that share one ragged line: `top` of the old part and `bottom` of the new one, broken by the same `rough` and
`seed`, so the stones fit. No size is written here: they all come from the components and their claims.
Whatever is laid on a surface stands at least 6 mm proud of it; parts that meet tuck 1 cm inside or stop short.
"""
import math

from ..generators import generator

B = "san-antonio-alamo"
P = 0.008
WOOD, DARK, IRON, GLASS = "#66574a", "#3f352c", "#2b2927", "#262b2e"


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


def _move(s, start, x=0.0, y=0.0, deg=0.0, z=0.0):
    c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    s.verts[start:] = [(x + a * c - b * n, y + a * n + b * c, h + z) for a, b, h in s.verts[start:]]


def _rnd(i, seed=0.0):
    return (math.sin(seed * 12.9898 + i * 78.233) * 43758.5453) % 1


def _noise(x, seed=0.0):
    """Smooth, repeatable, -1 to 1."""
    i = math.floor(x)
    f = x - i
    f = f * f * (3 - 2 * f)
    return 2 * (_rnd(i, seed) * (1 - f) + _rnd(i + 1, seed) * f) - 1


def _line(top, u0, u1):
    return [(u0, top), (u1, top)] if isinstance(top, (int, float)) else [tuple(p) for p in top]


def _at(line, u):
    for a, b in zip(line, line[1:]):
        if a[0] <= u <= b[0] and b[0] > a[0]:
            return a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0])
    return line[-1][1] if u > line[-1][0] else line[0][1]


def _ragged(line, rough, seed=0.0, step=0.45):
    """Break a drawn line into uneven courses, as fallen masonry leaves it. The same line, rough and seed always give the same stones."""
    if not rough:
        return line
    out, u, end, i = [line[0]], line[0][0], line[-1][0], 0
    while u < end - 0.08:
        v = min(end, u + step * (0.55 + 0.9 * _rnd(2 * i, seed)))
        if end - v < 0.12:
            v = end
        z = _at(line, (u + v) / 2) + rough * 2 * (_rnd(2 * i + 1, seed) - 0.5)
        out += [(u + (0.03 if i else 0.0), z + 0.02), (v, z - 0.03)]
        u, i = v, i + 1
    clean = [out[1]]
    for p in out[2:]:
        if p[0] > clean[-1][0] + 1e-3:
            clean.append(p)
    return [(round(a, 3), round(b, 3)) for a, b in clean]


def _hole(o, grow=0.0):
    """The closed edge of an opening. `top`: flat, round, arch (`rise`), pointed or full (a circle)."""
    h, z0, z1 = o["w"] / 2 + grow, o["sill"] - grow, o["head"] + grow
    a, b, at, kind, n = o["at"] - h, o["at"] + h, o["at"], o.get("top", "flat"), o.get("n", 14)
    if kind == "full":
        r = (z1 - z0) / 2
        return [(at + h * math.cos(t), (z0 + z1) / 2 + r * math.sin(t)) for t in (2 * math.pi * i / 20 for i in range(20))]
    if kind == "flat":
        return [(a, z0), (b, z0), (b, z1), (a, z1)]
    if kind == "shape":  # its own outline, as points from the opening's middle and sill
        return [(at + x * (1 + grow / (o["w"] / 2)), o["sill"] + z * (1 + grow / (o["w"] / 2))) for x, z in o["points"]]
    rise = h if kind == "round" else o.get("rise", h * 0.3)
    if kind == "pointed":
        side = [(at + h * (1 - (i / 6) ** 1.6), z1 - rise + rise * math.sin(math.pi / 2 * i / 6)) for i in range(7)]
        return [(a, z0), (b, z0)] + side + [(2 * at - x, z) for x, z in side[-2::-1]]
    return [(a, z0), (b, z0)] + [(at + h * math.cos(math.pi * i / n), z1 - rise + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]


def _inside(ring, x, z):
    hit = False
    for (x0, z0), (x1, z1) in zip(ring, ring[1:] + ring[:1]):
        if (z0 > z) != (z1 > z) and x < x0 + (x1 - x0) * (z - z0) / (z1 - z0):
            hit = not hit
    return hit


def _on(ring, x, z, eps=2e-3):
    for (x0, z0), (x1, z1) in zip(ring, ring[1:] + ring[:1]):
        dx, dz = x1 - x0, z1 - z0
        n = dx * dx + dz * dz
        t = max(0, min(1, ((x - x0) * dx + (z - z0) * dz) / n)) if n else 0
        if math.hypot(x - x0 - t * dx, z - z0 - t * dz) < eps:
            return True
    return False


def _panel(s, outline, holes, y0, y1, mat, inner=None, reveal=None, splay=(), shift=None, plug=False):
    """A slab between y0 and y1: `outline` minus `holes`, which may cross its edge. `splay` widens each hole at the back,
    `shift(x, z)` moves the back's edge up or down, so a broken top is not a clean cut."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    pts, edges = [], []
    for r in [outline, *holes]:
        r = [p for i, p in enumerate(r) if math.dist(p, r[i - 1]) > 1e-4]
        a = len(pts)
        pts += [Vector(p) for p in r]
        edges += [(a + i, a + (i + 1) % len(r)) for i in range(len(r))]
    vs, _, faces, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-5)
    keep = []
    for f in faces:
        cx, cz = sum(vs[i].x for i in f) / len(f), sum(vs[i].y for i in f) / len(f)
        if _inside(outline, cx, cz) and any(_inside(h, cx, cz) for h in holes) == plug:
            keep.append(tuple(f))
    if not keep:
        return
    used = sorted({i for f in keep for i in f})
    new, base, n = {v: i for i, v in enumerate(used)}, len(s.verts), len(used)
    back = []
    for i in used:
        x, z = vs[i].x, vs[i].y
        for h, sp in zip(holes, splay):
            if sp and _on(h, x, z):
                xs, zs = [p[0] for p in h], [p[1] for p in h]
                cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
                x += sp * (x - cx) / ((max(xs) - min(xs)) / 2)
                if not _on(outline, vs[i].x, vs[i].y):
                    z += 0.6 * sp * (z - cz) / ((max(zs) - min(zs)) / 2)
                break
        else:
            z += shift(x, z) if shift else 0
        back.append((x, y1, z))
    s.verts += [(vs[i].x, y0, vs[i].y) for i in used] + back
    sides = set()
    for f in keep:
        g = [new[i] for i in f]
        s.faces += [tuple(base + i for i in g), tuple(base + n + i for i in reversed(g))]
        s.mats += [mat, inner or mat]
        for a, b in zip(g, g[1:] + g[:1]):
            sides.symmetric_difference_update({(a, b)}) if (b, a) not in sides else sides.discard((b, a))
    for a, b in sorted(sides):
        x, z = (vs[used[a]].x + vs[used[b]].x) / 2, (vs[used[a]].y + vs[used[b]].y) / 2
        s.faces.append((base + b, base + a, base + n + a, base + n + b))
        s.mats.append((reveal or inner or mat) if any(_on(h, x, z) for h in holes) else mat)


def _edge(e, u0, u1):
    """A wall's foot or top: a height, a drawn line [[u, z], ...], or {"z": either, "rough", "seed", "step"} for broken stone."""
    if isinstance(e, dict):
        return _cut(_ragged(_line(e["z"], u0, u1), e.get("rough", 0.15), e.get("seed", 0.0), e.get("step", 0.45)), u0, u1)
    return _cut(_line(e, u0, u1), u0, u1)


def _cut(line, u0, u1):
    """The part of a line between u0 and u1."""
    return [(u0, _at(line, u0))] + [p for p in line if u0 + 1e-3 < p[0] < u1 - 1e-3] + [(u1, _at(line, u1))]


def _wall(s, length, t, top, z0=0.0, openings=(), mat="wall", inner=None, u0=0.0, dress=True, plugs=False):
    """One straight wall facing -y, from u0 to length, with its openings. `plugs` draws only the stone that fills them."""
    low, up = _edge(z0, u0, length), _edge(top, u0, length)
    outline = low + up[::-1]
    broken = [(e, _ragged(_line(e["z"], u0, length), e.get("rough", 0.15), e.get("seed", 0.0), e.get("step", 0.45))) for e in (z0, top) if isinstance(e, dict)]

    def shift(x, z):  # follows the drawn line, not the part, so the stones above and below it still meet at the back
        for e, line in broken:
            if abs(_at(line, x) - z) < 4e-3 or any(abs(x - a) < 2e-3 and abs(z - b) < 2e-3 for a, b in line):
                n = [0.7 * e.get("rough", 0.15) * _noise(a * 1.7, e.get("seed", 0.0) + 3) for a, _ in line]
                return _at([(a, m) for (a, _), m in zip(line, n)], x)
        return 0
    blind = [o for o in openings if o.get("depth")]
    through = [o for o in openings if not o.get("depth")]
    rings, splay = [_hole(o) for o in through], [o.get("splay", 0) for o in through]
    if plugs:
        _panel(s, outline, rings, 0, t, mat, inner, splay=splay, shift=shift, plug=True)
        return
    d = max([o["depth"] for o in blind], default=0)
    if blind:
        _panel(s, outline, rings + [_hole(o) for o in blind], 0, d, mat, mat)
        _panel(s, outline, rings, d, t, mat, inner, splay=splay, shift=shift)
    else:
        _panel(s, outline, rings, 0, t, mat, inner, splay=splay, shift=shift)
    for o in openings if dress else ():
        _dress(s, o, t)


def _band(s, o, w, d, mat, back=0.03, grow=0.0, foot=False):
    """A flat raised frame round an opening: `w` wide, `d` proud. `foot` leaves out the sill."""
    a, b = _hole(o, grow - P), _hole(o, grow + w)
    pairs = list(zip(a, b))
    if o.get("top") == "full":
        pairs += pairs[:1]
    elif foot:
        pairs = pairs[1:] + pairs[:1]
        pairs[0], pairs[-1] = [((p[0], o["sill"]), (q[0], o["sill"])) for p, q in (pairs[0], pairs[-1])]
    else:
        pairs = pairs + pairs[:1]
    for (p, q), (p2, q2) in zip(pairs, pairs[1:]):
        if math.dist(q, q2) > 1e-6:
            s.prism([p, q, q2, p2], -d, back, mat)


def _dress(s, o, t):
    """Leaves, glass, bars, lintels and frames of one opening."""
    at, h, sill, head, fill = o["at"], o["w"] / 2, o["sill"], o["head"], o.get("fill", "open")
    y, wood = min(o.get("set", 0.35), t * 0.6), o.get("wood", WOOD)
    flat = head if o.get("top", "flat") == "flat" else head - (h if o.get("top") == "round" else o.get("rise", h * 0.3))
    if fill in ("door", "planks"):
        s.prism(_hole(o, 0.012), y, y + 0.07, wood)
        n = max(2, round(2 * h / 0.26))
        for i in range(1, n):
            x = at - h + 2 * h * i / n
            top = flat - 0.03 if o.get("top", "flat") == "flat" else flat + (head - flat) * math.sqrt(max(0, 1 - ((x - at) / h) ** 2)) - 0.04
            s.box(x - 0.011, y - 0.012, sill + 0.015, x + 0.011, y + 0.02, top, DARK)
        if fill == "door":
            rows = o.get("rows", 5)
            for j in range(rows + 1):
                z = sill + 0.12 + (flat - sill - 0.24) * j / rows
                s.box(at - h + 0.02, y - 0.035, z - 0.05, at + h - 0.02, y + 0.03, z + 0.05, wood)
            s.box(at - 0.05, y - 0.05, sill + 0.02, at + 0.05, y + 0.015, flat - 0.02, DARK)
    elif fill in ("glass", "bars", "boards"):
        s.prism(_hole(o, 0.012), y + 0.02, y + 0.045, GLASS if fill != "boards" else wood)  # the viewer has no see-through glass
        if fill == "glass":
            for a, b in ((-h, -h + 0.06), (h - 0.06, h)):
                s.box(at + a - 0.004, y - 0.02, sill, at + b + 0.004, y + 0.03, flat, wood)
            cols, rows = o.get("panes", [2, 4])
            for i in range(1, cols):
                x = at - h + 2 * h * i / cols
                s.box(x - 0.015, y - 0.014, sill + 0.01, x + 0.015, y + 0.03, head - (0.02 if flat == head else (head - flat) * 0.12), wood)
            for j in range(rows + 1):
                z = sill + 0.02 + (flat - sill - 0.04) * j / rows
                s.box(at - h + 0.01, y - 0.017, z - 0.018, at + h - 0.01, y + 0.03, z + 0.018, wood)
        if fill == "bars":
            for i in range(o.get("count", 5)):
                x = at - h + 2 * h * (i + 0.5) / o.get("count", 5)
                s.box(x - 0.016, y - 0.1, sill - 0.01, x + 0.016, y - 0.068, (flat if flat == head else flat + (head - flat) * math.sqrt(max(0, 1 - ((x - at) / h) ** 2))) + 0.01, wood)
            for j in range(3):
                z = sill + (flat - sill) * (j + 0.6) / 3
                s.box(at - h - 0.01, y - 0.075, z - 0.03, at + h + 0.01, y - 0.05, z + 0.03, wood)
    if o.get("lintel"):
        s.box(at - h - 0.2, -0.012, head - 0.012, at + h + 0.2, 0.16, head + 0.18, DARK)
    for w, d, *tone in ([o["frame"]] if o.get("frame") else []):
        _band(s, o, w, d, tone[0] if tone else "wall", foot=o.get("foot", fill in ("door", "planks", "open")))


def _place(s, start, r):
    a, b = r["a"], r["b"]
    _move(s, start, a[0], a[1], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))


# ---- walls ----------------------------------------------------------------------------------------------------

@_g("wall")
def ala_walls(s, runs, lining=None, plugs=False, dress=False):
    """Thick walls, whole or broken. Each run: a, b (the outer face, building on the left), t, z0 (foot) and top, each a
    height, a drawn line [[u, z], ...] or {z, rough, seed} for broken stone (new work on old gets the same line), openings.

    The back edge of a broken line rises and falls with its `rough`. `trim` [from, to] pulls a run's ends in. `plugs` draws only the
    stone in the openings, for the years before they were cut. `dress` hangs doors and sashes too.
    """
    for i, r in enumerate(runs):
        start, n = len(s.verts), math.dist(r["a"], r["b"])
        k0, k1 = r.get("trim", (0, 0))
        _wall(s, n - k1, r["t"], r["top"], r.get("z0", -1.0), r.get("openings", ()), inner=lining and f"+{lining}", u0=k0, dress=dress, plugs=plugs)
        _place(s, start, r)


@_g("wall")
def ala_sashes(s, runs):
    """What stands in the openings of walls drawn elsewhere: doors, sashes, bars, lintels. Runs as in ala_walls."""
    for r in runs:
        start = len(s.verts)
        for o in r["openings"]:
            _dress(s, o, r["t"])
        _place(s, start, r)


@_g("wall")
def ala_curtain(s, path, thickness, height, rough=0.0, seed=1.0, z0=-0.8, gaps=(), base=None):
    """A plain compound wall along a path [[x, y], ...], centered on it. `gaps` are [from, to] distances left open.
    `base` is the ground along it, [[distance, z], ...]: the height counts from there."""
    run = 0.0
    for k, (a, b) in enumerate(zip(path, path[1:])):
        n = math.dist(a, b)
        cuts = sorted((max(0, g0 - run), min(n, g1 - run)) for g0, g1 in gaps if g1 > run and g0 < run + n)
        u = -thickness / 2 + 0.01 if k else 0.0
        parts = []
        for g0, g1 in cuts:
            parts.append((u, g0))
            u = g1
        parts.append((u, n + (thickness / 2 if k < len(path) - 2 else 0)))
        for i, (u0, u1) in enumerate(parts):
            if u1 - u0 < 0.2:
                continue
            start = len(s.verts)
            top = [(u, height + z) for u, z in _cut([(d - run, z) for d, z in base], u0, u1)] if base else height
            _wall(s, u1, thickness, {"z": top, "rough": rough, "seed": seed + k * 7 + i, "step": 1.6}, z0, u0=u0)
            s.verts[start:] = [(x, y - thickness / 2, z - (0.004 * k)) for x, y, z in s.verts[start:]]
            _place(s, start, {"a": a, "b": b})
        run += n


@_g("wall")
def ala_rooms(s, length, depth, height, t=0.6, parapet=0.35, roof_z=None, S=(), N=(), W=(), E=(), cross=(), z0=-0.6, floor=0.06,
              rough=0.0, seed=2.0, roof=True, spouts=0, roof_color="#a3906f", floor_color="#9a8564", beams=0.0, skip=""):
    """A row of flat-roofed rooms, x along it, y across: walls, doors and windows, floor, a flat earth roof behind a low parapet.

    `S`, `N`, `W`, `E` list the openings of each side (at: from its west or south end); `cross` are the x of walls between
    rooms; `spouts` a drain every so many meters on the south side; `roof` false leaves it open; `skip` leaves sides out.
    """
    rz = height - parapet if roof_z is None else roof_z
    for side, run, items in (("S", length, S), ("N", length, N), ("W", depth, W), ("E", depth, E)):
        if side in skip:
            continue
        start = len(s.verts)
        u0, u1 = (0.0, run) if side in "SN" else (t - 0.006 if "S" not in skip else 0.0, run - t + 0.006 if "N" not in skip else run)
        _wall(s, u1, t, {"z": height, "rough": rough, "seed": seed + ord(side), "step": 0.9}, z0, items, u0=u0)
        s.verts[start:] = [{"S": (x, y, z), "N": (x, depth - y, z), "W": (y, x, z), "E": (length - y, x, z)}[side] for x, y, z in s.verts[start:]]
    a, b = t - 0.02, length - t + 0.02
    c, d = t - 0.02, depth - t + 0.02
    if floor is not None:
        s.box(a, c, z0 + 0.1, b, d, floor, floor_color)
    for x in cross:
        s.box(x - 0.25, c - 0.015, z0 + 0.05, x + 0.25, d + 0.015, rz - 0.05, "wall")
    if roof:
        s.box(a, c, rz - 0.22, b, d, rz, roof_color)
        n = round(length / beams) if beams else 0
        for i in range(n):
            x = a + (b - a) * (i + 0.5) / n
            s.box(x - 0.09, c - 0.1, rz - 0.4, x + 0.09, d + 0.1, rz - 0.2, DARK)
    if spouts:
        n = max(1, round(length / spouts))
        for i in range(n):
            x = length * (i + 0.5) / n
            s.box(x - 0.08, -0.45, rz + 0.02, x + 0.08, 0.1, rz + 0.14, WOOD)


@_g("wall")
def ala_block(s, boxes):
    """Plain blocks [x0, y0, z0, x1, y1, z1]: piers, buttresses, footings, steps, fallen stones."""
    for b in boxes:
        s.box(*b, "wall")


# ---- arches and vaults ----------------------------------------------------------------------------------------

@_g("wall")
def ala_ribs(s, ribs):
    """Arch ribs and what is left of them. Each: a, b (the feet, [x, y]), spring, rise, w (along the building), d (depth
    of the ring), and `part` [from, to] in degrees of the half circle (0 at a, 180 at b): [0, 35] is only the springing.
    `pier` draws the pilaster under each standing foot: [how far it stands out, z of its foot]. `ragged` breaks the ends."""
    for r in ribs:
        a, b, n = r["a"], r["b"], math.dist(r["a"], r["b"])
        start, half = len(s.verts), n / 2
        for lo, hi in (r["part"] if isinstance(r.get("part", [0, 180])[0], list) else [r.get("part", [0, 180])]):
            k = max(2, round((hi - lo) / 11))
            ang = [math.radians(lo + (hi - lo) * i / k) for i in range(k + 1)]
            inner = [(half - half * math.cos(t), r["spring"] + r["rise"] * math.sin(t)) for t in ang]
            outer = [(half - (half + r["d"]) * math.cos(t), r["spring"] + (r["rise"] + r["d"]) * math.sin(t)) for t in ang]
            if r.get("ragged"):
                if lo > 1:
                    outer[0] = outer[1]
                if hi < 179:
                    outer[-1] = outer[-2]
            outer = [p for i, p in enumerate(outer) if i == 0 or math.dist(p, outer[i - 1]) > 1e-6]
            _panel(s, inner + outer[::-1], [], -r["w"] / 2, r["w"] / 2, "wall")
        if r.get("pier"):
            out, z0 = r["pier"]
            for u, sign in ((0, 1), (n, -1)):
                if (u == 0 and not r.get("only_b")) or (u and not r.get("only_a")):
                    x0, x1 = sorted((u - sign * 0.3, u + sign * out))
                    s.box(x0, -r["w"] / 2 + 0.006, z0, x1, r["w"] / 2 - 0.006, r["spring"] + 0.004, "wall")
                    x0, x1 = sorted((u - sign * 0.3, u + sign * (out + 0.1)))
                    s.box(x0, -r["w"] / 2 - 0.09, r["spring"] - 0.28, x1, r["w"] / 2 + 0.09, r["spring"] - 0.02, "wall")
        _place(s, start, r)


@_g("wall")
def ala_vault(s, x0, y0, x1, y1, spring, rise, top, kind="groin", cells=10, sag=0.25):
    """A stone vault over a room, filled to a flat (or `sag`ging) top: groin, barrel-x, barrel-y or dome."""
    w, d = x1 - x0, y1 - y0

    def z(i, j):
        u, v = 2 * i / cells - 1, 2 * j / cells - 1
        cu, cv = math.sqrt(max(0, 1 - u * u)), math.sqrt(max(0, 1 - v * v))
        return spring + rise * {"groin": max(cu, cv), "barrel-x": cv, "barrel-y": cu, "dome": math.sqrt(max(0, 1 - (u * u + v * v) / 2)) * 1.0}[kind]
    grid = [[(x0 + w * i / cells, y0 + d * j / cells, z(i, j)) for j in range(cells + 1)] for i in range(cells + 1)]
    over = [[(x, y, top - sag * 0.5 * (abs(2 * i / cells - 1) ** 2)) for j, (x, y, _) in enumerate(row)] for i, row in enumerate(grid)]
    s.sheet(grid, over, "wall")
    # sheet() shades smooth; the flat top and rim look better hard
    for f in list(s.wraps):
        if all(abs(s.verts[i][2] - top) < sag for i in s.faces[f]):
            del s.wraps[f]


@_g("roof")
def ala_cross_roof(s, center, half, arms, under, over, soffit="#cfc8ba", fascia=None, hip_east=False):
    """One roof over a cross: a long body and a transept of the same section that meet in valleys or groins.

    `center` [u, v] of the crossing; `half` [half the transept's width along u, half the body's along v]; `arms` how far the
    four arms end [west u, east u, south v, north v]. `under` and `over` are the section's two sides, [[share of the half
    width, z], ...] from the eave (1, or more for an overhang) to the middle (0), at the same shares. `hip_east` slopes the
    east end too.
    """
    ts = [p[0] for p in under]
    n = len(ts)
    full = [-t for t in ts] + ts[-2::-1]
    zs = [[p[1] for p in q] + [p[1] for p in q[-2::-1]] for q in (under, over)]
    m = len(full)
    us = [arms[0]] + [center[0] + half[0] * t for t in full] + [arms[1]]
    vs = [arms[2]] + [center[1] + half[1] * t for t in full] + [arms[3]]
    at, cells, lid = {}, [], {}
    if hip_east:  # more lines across the east arm, as far from its end as the section's own lines are from the eaves
        us = us[:-1] + [arms[1] - half[1] * (ts[0] - t) for t in ts[::-1]]
        lid = {m + 1 + k: n - 1 - k for k in range(n)}

    def vert(side, i, j):
        key = (side, i, j)
        if key not in at:
            row = zs[side]
            pick = [row[k - 1] for k in (i, j) if 0 < k <= m]
            at[key] = len(s.verts)
            s.verts.append((us[i], vs[j], min(max(pick), row[lid[i]] if i in lid else 1e9)))
        return at[key]
    for i in range(len(us) - 1):
        for j in range(m + 1):
            body, across = 0 < j < m, 0 < i < m
            if body or across:
                cells.append((i, j))
    have = set(cells)
    for i, j in cells:
        c, mid = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)], (m + 1) / 2
        flip = ((i + 0.5 - mid) > 0) == ((j + 0.5 - mid) > 0)
        tris = [(0, 1, 2), (0, 2, 3)] if flip else [(0, 1, 3), (1, 2, 3)]
        for side in (0, 1):
            for tri in tris:
                f = tuple(vert(side, *c[k]) for k in (tri if side else tri[::-1]))
                s.faces.append(f)
                s.mats.append("roof" if side else soffit)
        for k, (di, dj) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
            if (i + di, j + dj) not in have:
                p, q = c[k], c[(k + 1) % 4]
                s.faces.append((vert(0, *p), vert(0, *q), vert(1, *q), vert(1, *p)))
                s.mats.append(fascia or "roof")


@_g("wall")
def ala_pendentives(s, x0, x1, y0, y1, spring, rise, upto=52, thick=0.45, only=None):
    """The curved triangles between four crossing arches, stopped at an open eight-sided ring: the dome was never built.
    `upto` is how far up the arches they reach, in degrees; `only` names the corners still there (0 to 3)."""
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        if only is not None and k not in only:
            continue
        rows, back = [], []
        for i in range(8):
            a = math.radians(upto * i / 7)
            along, z = 1 - math.cos(a), spring + rise * math.sin(a)
            p, q = (cx + sx * hx, cy + sy * hy * (1 - along)), (cx + sx * hx * (1 - along), cy + sy * hy)
            row, rear = [], []
            for j in range(7):
                f = j / 6
                bulge = 0.35 * along * math.sin(math.pi * f)  # hollow toward the corner, as part of a sphere
                x, y = p[0] + (q[0] - p[0]) * f + sx * bulge * hx * 0.5, p[1] + (q[1] - p[1]) * f + sy * bulge * hy * 0.5
                row.append((x + sx * 0.002 * i, y + sy * 0.002 * i, z))
                rear.append((x + sx * thick * 0.7, y + sy * thick * 0.7, z + 0.02))
            rows.append(row)
            back.append(rear)
        s.sheet(rows, back, "wall")
    s.wraps.clear()


@_g("wall")
def ala_piers(s, items, base=0.42, cap=0.42):
    """Pilasters and corner piers inside the church: [x0, y0, x1, y1, top] with a stepped foot and a molded capital."""
    for x0, y0, x1, y1, top in items:
        s.box(x0, y0, -0.2, x1, y1, top - 0.02, "wall")
        for z, dz, e in ((-0.2, 0.2 + base * 0.45, 0.13), (base * 0.45, base * 0.25, 0.09), (base * 0.7, base * 0.2, 0.05),
                         (top - cap, cap * 0.16, 0.04), (top - cap * 0.5, cap * 0.22, 0.06), (top - cap * 0.28, cap * 0.28, 0.12)):
            s.box(x0 - e, y0 - e, z, x1 + e, y1 + e, z + dz, "wall")


@_g("roof")
def ala_timber_roof(s, x0, x1, y0, y1, eave, ridge, axis="x", thickness=0.12, overhang=(0.0, 0.0), trusses=0, gable_ends="", board="#a2906f", lower=0.0):
    """A pitched timber roof with its boards and trusses. `axis` is the way the ridge runs; `gable_ends` "0", "1" or "01"
    closes the start or the end with boards; `overhang` [eaves, ends]; `lower` drops the whole a little for valleys."""
    start = len(s.verts)
    if axis == "y":
        x0, x1, y0, y1 = y0, y1, x0, x1
    c, h, (o, e) = (y0 + y1) / 2, (y1 - y0) / 2, overhang
    k = (ridge - eave) / h
    for sg in (-1, 1):
        q = lambda x, r, z: (x, c + sg * r, ridge - r * k + z - lower)
        s.solid([q(x0 - e, h + o, 0), q(x1 + e, h + o, 0), q(x1 + e, 0, 0), q(x0 - e, 0, 0)],
                [q(x0 - e, h + o, thickness), q(x1 + e, h + o, thickness), q(x1 + e, 0, thickness), q(x0 - e, 0, thickness)], "roof")
    for i in range(trusses):
        x = x0 + (x1 - x0) * (i + 0.5) / trusses
        a, b = y0 + 0.03, y0 + 0.25 / k  # the tie beam's ends are cut to the slope, so nothing comes through the roof
        s.solid([(x - 0.1, a, eave - 0.02), (x + 0.1, a, eave - 0.02), (x + 0.1, y0 + y1 - a, eave - 0.02), (x - 0.1, y0 + y1 - a, eave - 0.02)],
                [(x - 0.1, b, eave + 0.2), (x + 0.1, b, eave + 0.2), (x + 0.1, y0 + y1 - b, eave + 0.2), (x - 0.1, y0 + y1 - b, eave + 0.2)], WOOD)
        foot = eave + 0.02 * k - 0.05  # the rafters lie 5 cm under the boards all the way
        s.box(x - 0.07, c - 0.07, eave + 0.19, x + 0.07, c + 0.07, ridge - 0.02, WOOD)
        for sg in (-1, 1):
            s.solid([(x - 0.08, c + sg * (h - 0.02), foot - 0.18), (x + 0.08, c + sg * (h - 0.02), foot - 0.18), (x + 0.08, c, ridge - 0.23), (x - 0.08, c, ridge - 0.23)],
                    [(x - 0.08, c + sg * (h - 0.02), foot), (x + 0.08, c + sg * (h - 0.02), foot), (x + 0.08, c, ridge - 0.05), (x - 0.08, c, ridge - 0.05)], WOOD)
            s.rod((x, c, eave + 0.45), (x, c + sg * h * 0.5, eave + (ridge - eave) * 0.5 - 0.12), 0.07, WOOD, sides=4)
    for w in gable_ends:
        x = x0 + 0.02 if w == "0" else x1 - 0.1
        s.solid([(x, y0 + 0.02, eave - 0.05), (x, y1 - 0.02, eave - 0.05), (x, c, ridge - 0.02)], [(x + 0.08, y0 + 0.02, eave - 0.05), (x + 0.08, y1 - 0.02, eave - 0.05), (x + 0.08, c, ridge - 0.02)], board)
    if axis == "y":
        s.verts[start:] = [(y, x, z) for x, y, z in s.verts[start:]]


# ---- the west front -------------------------------------------------------------------------------------------
# Drawn as if it faced south: x to the right as one looks at it, y into the wall (its face is y = 0), z up; then `a`, `b`
# put the face on its real line as for a wall.

def _twist(s, x, y, z0, z1, r, mat="wall", kind="spiral", turns=2.0, lobes=4, sides=20, rows=None, deep=0.16, hand=1, top=None):
    """A column shaft, thinner at the top. kind: spiral (a twisted rope), flute (upright grooves), mixed (upright grooves
    above, twisted ones on the lower third), plain."""
    top = r * 0.9 if top is None else top
    rows = rows or (max(8, round(abs(turns) * 10)) if kind != "plain" else 2)
    start = len(s.verts)
    for j in range(rows + 1):
        f = j / rows
        z, rad = z0 + (z1 - z0) * f, r + (top - r) * f
        phase = {"spiral": 2 * math.pi * turns * f, "mixed": 2 * math.pi * turns * min(f, 0.36), "flute": 0, "plain": 0}[kind] * hand
        for i in range(sides):
            t = 2 * math.pi * i / sides
            g = rad * (1 - deep * (0.5 - 0.5 * math.cos(lobes * t - phase))) if kind != "plain" else rad
            s.verts.append((x + g * math.cos(t), y + g * math.sin(t), z))
    step = 2 * math.pi * r / sides
    for j in range(rows):
        za, zb = z0 + (z1 - z0) * j / rows, z0 + (z1 - z0) * (j + 1) / rows
        for i in range(sides):
            k = (i + 1) % sides
            a, b, c, d = (start + j * sides + i, start + j * sides + k, start + (j + 1) * sides + k, start + (j + 1) * sides + i)
            s.faces.append((a, b, c, d))
            s.wraps[len(s.faces) - 1] = {a: (i * step, za), b: ((i + 1) * step, za), c: ((i + 1) * step, zb), d: (i * step, zb)}
            s.mats.append(mat)
    s.faces += [tuple(range(start, start + sides))[::-1], tuple(range(start + rows * sides, start + (rows + 1) * sides))]
    s.mats += [mat, mat]


def _shell_niche(s, o, mat="wall", ribs=9):
    """The inside of a round-headed niche: a hollow half cylinder under a scallop shell. The wall has the hole already."""
    h, deep, spring = o["w"] / 2, o["depth"] - 0.05, o["head"] - o["w"] / 2
    n = ribs * 4
    ring = lambda k, z, y0=0.012: [(o["at"] - h * k * math.cos(math.pi * i / 14), y0 + deep * k * math.sin(math.pi * i / 14), z) for i in range(15)]
    low, high = ring(1.0, o["sill"] - 0.004), ring(1.0, spring)
    back = lambda row: [(x + (x - o["at"]) * 0.04 / h, y + (0.04 if y > 0.05 else 0), z) for x, y, z in row]
    s.sheet([low, high], [back(low), back(high)], mat)
    s.box(o["at"] - h - 0.01, 0.014, o["sill"] - 0.06, o["at"] + h + 0.01, deep + 0.04, o["sill"] + 0.006, mat)
    hub, rows = (o["at"], deep * 0.92, spring + 0.02), 5
    front, rear = [], []
    for j in range(rows + 1):
        f = j / rows
        a, b = [], []
        for i in range(n + 1):
            t = math.pi * i / n
            wave = 0.10 * h * f * abs(math.sin(ribs * t))  # hollows between the ribs of the shell
            rad = h * f
            x, z = -rad * math.cos(t), rad * math.sin(t)
            y = 0.012 + deep * math.sqrt(max(0, 1 - f * f)) * 0.95
            a.append((o["at"] + x, y + wave * (0.9 if f < 0.99 else 0), spring + z + 0.002 * f))
            b.append((o["at"] + x * 1.03, y + wave * (0.9 if f < 0.99 else 0) + 0.05, spring + z * 1.03 + 0.002 * f))
        front.append(a)
        rear.append(b)
    s.sheet(front, rear, mat)
    s.lathe(hub[0], hub[1] - 0.02, [(0.0, -0.05), (0.055, -0.03), (0.07, 0.01), (0.05, 0.05), (0.0, 0.07)], mat, sides=8, z=hub[2])


def _rosette(s, x, z, r, y=0.0, mat="wall", petals=6):
    """A carved flower standing on the wall at height z."""
    n = petals * 2
    ring = [(r * (1.0 if i % 2 else 0.8) * math.cos(math.pi * i / petals), r * (1.0 if i % 2 else 0.8) * math.sin(math.pi * i / petals)) for i in range(n)]
    a = len(s.verts)
    s.verts += [(x + p, y + 0.01, z + q) for p, q in ring] + [(x + p * 0.8, y - r * 0.32, z + q * 0.8) for p, q in ring] + [(x, y - r * 0.18, z), (x, y + 0.01, z)]
    for i in range(n):
        j = (i + 1) % n
        s.faces += [(a + i, a + j, a + n + j, a + n + i), (a + n + i, a + n + j, a + 2 * n), (a + j, a + i, a + 2 * n + 1)]
        s.mats += [mat] * 3


def _leaf(s, x, z, w, h, y=0.0, lean=0.0, mat="wall", out=0.05):
    """A flat carved leaf or scroll on the wall, pointing up (or leaning)."""
    c, n = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    pts = [(0, 0), (w * 0.5, h * 0.35), (w * 0.35, h * 0.7), (0, h), (-w * 0.35, h * 0.7), (-w * 0.5, h * 0.35)]
    pts = [(x + a * c - b * n, z + a * n + b * c) for a, b in pts]
    mid = (sum(p[0] for p in pts) / 6, sum(p[1] for p in pts) / 6)
    a = len(s.verts)
    s.verts += [(p, y + 0.012, q) for p, q in pts] + [(mid[0], y - out, mid[1]), (mid[0], y + 0.012, mid[1])]
    for i in range(6):
        j = (i + 1) % 6
        s.faces += [(a + i, a + j, a + 6), (a + j, a + i, a + 7)]
        s.mats += [mat] * 2


def _vine(s, x, z0, z1, w, y, mat="wall", step=0.26, across=False):
    """A running vine carved on a narrow panel: leaves to left and right of a stem, a flower at each turn."""
    n = max(1, round((z1 - z0) / step))
    h, start = (z1 - z0) / n, len(s.verts)
    for i in range(n):
        z, sg = (i + 0.5) * h, 1 if i % 2 else -1
        _rosette(s, sg * w * 0.16, z, min(w * 0.3, h * 0.36), y=y, mat=mat, petals=5)
        _leaf(s, -sg * w * 0.05, z - h * 0.1, w * 0.3, h * 0.62, y=y, lean=sg * 58, mat=mat, out=0.03)
        _leaf(s, -sg * w * 0.05, z - h * 0.38, w * 0.26, h * 0.5, y=y, lean=sg * 20, mat=mat, out=0.025)
    s.verts[start:] = [(x + (c if across else a), b, z0 + (a if across else c)) for a, b, c in s.verts[start:]]


def _bracket(s, x, y0, z0, z1, r, mat="wall", sides=12, lobes=0):
    """A half-round pendant under a niche: wide at the top, drawn in to a point below."""
    h = z1 - z0
    prof = [(0.10, 0.0), (0.2, 0.05), (0.14, 0.14), (0.34, 0.34), (0.72, 0.62), (0.95, 0.76), (0.95, 0.84), (1.04, 0.88), (1.04, 1.0)]
    front = [[(x - r * k * math.cos(math.pi * i / sides), y0 - 0.62 * r * k * math.sin(math.pi * i / sides) * (1 - (0.09 if i % 2 and 0.3 < k < 0.96 else 0)), z0 + h * f) for i in range(sides + 1)] for k, f in prof]
    s.sheet(front, [[(px, y0 + 0.04, pz) for px, _, pz in row] for row in front], mat)
    top = front[-1]
    s.solid([(px, py, z1 - 0.01) for px, py, _ in top], [(px, py, z1) for px, py, _ in top], mat)


def _old_column(s, x, y, z, parts, r, mat="wall", hand=1):
    """One column of the lower order. `parts` are the heights from the drawing: base, fluted, band, twisted, neck, capital."""
    base, flute, band, twist, neck, cap = parts
    s.box(x - r * 1.42, y - r * 1.42, z, x + r * 1.42, 0.03, z + base * 0.42, mat)
    s.lathe(x, y, [(r * 1.3, base * 0.41), (r * 1.42, base * 0.52), (r * 1.42, base * 0.62), (r * 1.28, base * 0.72), (r * 1.12, base * 0.76), (r * 1.2, base * 0.86), (r * 1.2, base * 0.92), (r, base * 1.01)], mat, sides=20, z=z)
    z += base
    _twist(s, x, y, z, z + flute, r, mat, "flute", lobes=20, sides=40, rows=1, deep=0.12, top=r)
    z += flute
    s.lathe(x, y, [(r * 1.0, -0.005), (r * 1.09, band * 0.2), (r * 1.09, band * 0.42), (r * 1.0, band * 0.5), (r * 1.08, band * 0.62), (r * 1.08, band * 0.9), (r * 0.96, band * 1.02)], mat, sides=20, z=z)
    z += band
    _twist(s, x, y, z, z + twist, r * 0.98, mat, "spiral", turns=3.0, lobes=7, sides=35, rows=13, deep=0.24, hand=hand, top=r * 0.86)
    z += twist
    s.lathe(x, y, [(r * 0.9, -0.005), (r * 1.04, neck * 0.3), (r * 1.04, neck * 0.6), (r * 0.9, neck * 1.02)], mat, sides=20, z=z)
    z += neck
    s.lathe(x, y, [(r * 0.88, 0), (r * 0.92, cap * 0.45), (r * 1.16, cap * 0.8), (r * 1.16, cap * 0.84)], mat, sides=12, z=z)
    for tier, (k, z0, h, m, turn) in enumerate(((0.9, 0.04, 0.42, 8, 0), (0.95, 0.38, 0.46, 8, 0.5))):  # two rows of leaves that curl outward
        for i in range(m):
            t = 2 * math.pi * (i + turn) / m
            c, n = math.cos(t), math.sin(t)
            q = lambda out, side, zz: (x + c * r * out - n * side, y + n * r * out + c * side, z + cap * zz)
            w = r * 0.3
            low = [q(k, -w, z0), q(k, w, z0), q(k - 0.2, w, z0), q(k - 0.2, -w, z0)]
            mid = [q(k + 0.2, -w * 1.1, z0 + h * 0.7), q(k + 0.2, w * 1.1, z0 + h * 0.7), q(k, w * 1.1, z0 + h * 0.7), q(k, -w * 1.1, z0 + h * 0.7)]
            tip = [q(k + 0.42, -w * 0.4, z0 + h), q(k + 0.42, w * 0.4, z0 + h), q(k + 0.18, w * 0.4, z0 + h), q(k + 0.18, -w * 0.4, z0 + h)]
            s.solid(low, mid, mat)
            s.solid(mid, tip, mat)
    s.box(x - r * 1.36, y - r * 1.36, z + cap * 0.83, x + r * 1.36, 0.03, z + cap, mat)
    _rosette(s, x, z + cap * 0.9, r * 0.32, y=y - r * 1.36, mat=mat, petals=5)


@_g("wall")
def ala_retable(s, a, b, at, pedestals, pedestal, column, column_r, column_out, block, frieze_low, frieze, shelf, door, jamb, spandrel,
                niches, upper_niches, window, part="all", hearts=True):
    """The carved front of the church, stone by stone from its measured drawing. `at` is its middle along the run a-b; every
    x below is a distance from that middle and stands on both sides, every z is a height above the threshold.

    pedestals [x, ...]; pedestal {w, h, out}; column [base, fluted, band, twisted, neck, capital] heights, column_r, column_out
    (its axis before the wall); block, frieze_low, frieze, shelf: heights of the carved block over each capital, the lower
    cornice, the plain frieze and the upper cornice; door {w, spring, ring, out}; jamb {x0, x1, out}; spandrel {x, top};
    niches / upper_niches {x, w, sill, spring, depth, side, hood, pendant}; window {w, sill, head, frame, out}.
    """
    start, W = len(s.verts), "wall"
    c = column_out
    ph, pw, po = pedestal["h"], pedestal["w"] / 2, pedestal["out"]
    zc = ph + sum(column)
    z1 = zc + block
    z2 = z1 + frieze_low
    z3 = z2 + frieze
    z4 = z3 + shelf
    xs = sorted([-x for x in pedestals] + list(pedestals))
    outer, inner = max(pedestals), min(pedestals)
    if part == "up":
        _upper_order(s, upper_niches, window)
        s.verts[start:] = [(x + at, y, z) for x, y, z in s.verts[start:]]
        _place(s, start, {"a": a, "b": b})
        return
    for x in xs:
        s.box(x - pw * 0.88, -po, 0.1, x + pw * 0.88, 0.03, ph - 0.1, W)
        for z, dz, e0, e1 in ((-0.6, 0.69, 0.06, 0.06), (0.09, 0.05, 0.075, 0.05), (0.14, 0.04, 0.03, 0.0), (ph - 0.19, 0.05, 0.0, 0.03), (ph - 0.14, 0.06, 0.035, 0.07), (ph - 0.08, 0.08, 0.085, 0.085)):
            k = pw * 0.88
            s.solid([(x - k - e0, -po - e0, z), (x + k + e0, -po - e0, z), (x + k + e0, 0.035, z), (x - k - e0, 0.035, z)],
                    [(x - k - e1, -po - e1, z + dz), (x + k + e1, -po - e1, z + dz), (x + k + e1, 0.035, z + dz), (x - k - e1, 0.035, z + dz)], W)
        if hearts:  # the carved badge on each pedestal: a plain rosette among leaves
            m = ph * 0.52
            _rosette(s, x, m, 0.1, y=-po, petals=5)
            for lean in (0, 60, 120, 180, 240, 300):
                r = math.radians(lean)
                _leaf(s, x - 0.085 * math.sin(r), m + 0.1 * math.cos(r), 0.11, 0.15, y=-po, lean=lean)
        _old_column(s, x, -c, ph, column, column_r, hand=-1)
        s.box(x - column_r * 1.0, -c - column_r * 1.0, zc - 0.004, x + column_r * 1.0, 0.03, z1 + 0.01, W)
        _rosette(s, x, (zc + z1) / 2, block * 0.36, y=-c - column_r, petals=4)
        for sg in (-1, 1):
            _leaf(s, x + sg * column_r * 0.38, (zc + z1) / 2, block * 0.4, column_r * 0.5, y=-c - column_r, lean=-90 * sg, out=0.03)
    # the low molding of the pedestals runs between each pair of them
    for sg in (-1, 1):
        x0, x1 = sorted((sg * (inner + pw), sg * (outer - pw)))
        s.box(x0 - 0.02, -0.05, ph - 0.085, x1 + 0.02, 0.03, ph - 0.012, W)
        s.box(x0 - 0.02, -0.04, -0.55, x1 + 0.02, 0.03, 0.12, W)
    # two cornices with a plain frieze between them, breaking forward over the columns and the keystone
    ends, out = (-outer - column_r, outer + column_r), c + column_r
    brk = lambda e: [[x - column_r, x + column_r, e] for x in xs[:len(xs) // 2]] + [[-door["key"] / 2, door["key"] / 2, e]] + [[x - column_r, x + column_r, e] for x in xs[len(xs) // 2:]]
    low = [[0.35, [0.03, 0.05]], [0.3, [0.06, 0.1]], [0.35, 0.12]]
    big = [[0.2, 0.05], [0.25, [0.06, 0.13]], [0.2, 0.15], [0.35, [0.17, 0.24]]]
    for z, h, layers in ((z1, frieze_low, low), (z3, shelf, big)):
        _bands(s, ends[0], ends[1], z, [[h * k, e] for k, e in layers], brk(out - 0.01))
    _bands(s, ends[0], ends[1], z2 - 0.002, [[frieze + 0.004, 0.03]], brk(out - 0.02))
    # the doorway: piers with vines, an arch of carved stones, corner panels, the keystone
    w, zs, ring, do = door["w"] / 2, door["spring"], door["ring"], door["out"]
    for sg in (-1, 1):
        x0, x1 = sorted((sg * (w - P), sg * jamb["x1"]))
        e = jamb["out"]
        s.box(x0, -e, -0.55, x1, 0.03, zs - 0.1, W)
        for z, dz, g in ((-0.57, 0.71, 0.05), (0.14, 0.05, 0.03), (zs - 0.15, 0.05, 0.03), (zs - 0.1, 0.1, 0.07)):
            s.box(x0 - (g if sg < 0 else 0.012), -e - g, z, x1 + (g if sg > 0 else 0.012), 0.032, z + dz, W)
        xm, pwide = sg * (w + jamb["x1"]) / 2, jamb["x1"] - w
        k, t0, t1 = pwide * 0.32, 0.3, zs - 0.24
        for p0, p1, q0, q1 in ((xm - k, xm + k, t0, t0 + 0.03), (xm - k, xm + k, t1 - 0.03, t1), (xm - k, xm - k + 0.025, t0 + 0.028, t1 - 0.028), (xm + k - 0.025, xm + k, t0 + 0.028, t1 - 0.028)):
            s.box(p0, -e - 0.025, q0, p1, -e + 0.02, q1, W)
        _vine(s, xm, t0 + 0.05, t1 - 0.05, k * 1.7, -e)
    n = 28
    for r0, r1, e in ((w - P, w + ring * 0.12, do + 0.03), (w + ring * 0.11, w + ring * 0.8, do), (w + ring * 0.79, w + ring, do + 0.05)):
        pts = [((-r0 * math.cos(math.pi * i / n), zs + r0 * math.sin(math.pi * i / n)), (-r1 * math.cos(math.pi * i / n), zs + r1 * math.sin(math.pi * i / n))) for i in range(n + 1)]
        _panel(s, [p for p, _ in pts] + [q for _, q in pts[::-1]], [], -e, 0.03, W)
    rm, m = w + ring * 0.46, 18
    for i in range(m):  # the running vine of the arch
        t = math.pi * (i + 0.5) / m
        if abs(math.cos(t)) * rm < door["key"] / 2 + 0.06:
            continue
        x, z = -rm * math.cos(t), zs + rm * math.sin(t)
        if i % 2:
            _rosette(s, x, z, ring * 0.3, y=-do, petals=5)
        else:
            for k in (-1, 1):
                _leaf(s, x, z, ring * 0.36, ring * 0.5, y=-do, lean=90 - math.degrees(t) + 90 + k * 52)
    sx, st, se = spandrel["x"], spandrel["top"], spandrel["out"]
    ro = w + ring - 0.01
    for sg in (-1, 1):
        k = door["key"] / 2 - 0.02
        x_in = [sg * (ro * math.cos(math.pi / 2 * i / 10)) for i in range(11) if ro * math.cos(math.pi / 2 * i / 10) >= k]
        edge = [(x, zs + math.sqrt(max(0, ro * ro - x * x))) for x in x_in] + [(sg * k, zs + math.sqrt(ro * ro - k * k))]
        _panel(s, [(sg * sx, zs + 0.002)] + edge + [(sg * k, st), (sg * sx, st)], [], -se, 0.03, W)
        xa = sx - spandrel["strip"]
        for p0, p1, q0, q1 in ((xa, xa + 0.03, zs + ro * 0.62, st), (sx - 0.03, sx, zs + 0.01, st), (xa + 0.028, sx - 0.028, st - 0.03, st)):
            x0, x1 = sorted((sg * p0, sg * p1))
            s.box(x0, -se - 0.03, q0, x1, 0.02, q1 - 0.002, W)
        _vine(s, sg * (xa + sx) / 2 + sg * 0.01, zs + ro * 0.5, st - 0.06, spandrel["strip"] * 0.62, -se)
        xc, zc2 = sg * (k + (xa - k) * 0.6), st - (st - zs - ro * 0.86) * 0.42
        _rosette(s, xc, zc2, 0.14, y=-se)
        _rosette(s, xc - sg * 0.24, zc2 + 0.08, 0.09, y=-se, petals=5)
        for lean in (20, 95, 150, 215, 280, 330):
            r = math.radians(lean)
            _leaf(s, xc - 0.12 * math.sin(r), zc2 + 0.12 * math.cos(r), 0.09, 0.15, y=-se, lean=lean)
    kw, kz = door["key"] / 2, zs + w
    s.prism([(-kw * 0.62, kz - 0.03), (kw * 0.62, kz - 0.03), (kw, z1 - 0.2), (kw, z1 + 0.004), (-kw, z1 + 0.004), (-kw, z1 - 0.2)], -do - 0.17, 0.03, W)
    s.box(-kw - 0.03, -do - 0.2, z1 - 0.23, kw + 0.03, 0.02, z1 - 0.19, W)
    _rosette(s, 0, z1 - 0.1, 0.075, y=-do - 0.17)
    for sg in (-1, 1):
        _leaf(s, sg * 0.08, z1 - 0.1, 0.09, kw * 0.75, y=-do - 0.17, lean=-90 * sg)
        _leaf(s, sg * kw * 0.42, kz + 0.06, 0.09, (z1 - kz) * 0.5, y=-do - 0.17, lean=-8 * sg)
        _leaf(s, sg * kw * 0.28, z1 - 0.34, 0.08, 0.13, y=-do - 0.17, lean=-40 * sg)
    s.lathe(0, 0, [(0.0, 0.0), (kw * 0.42, 0.012), (kw * 0.42, 0.03), (0.0, 0.05)], W, sides=12, z=0)
    k = len(s.verts) - 48
    s.verts[k:] = [(x, -do - 0.165 - z, (kz + z1 - 0.23) / 2 + y) for x, y, z in s.verts[k:]]  # the plain shield in the middle
    for o in niches:
        for sg in (-1, 1):
            _aedicule(s, sg * o["x"], o)
    if part == "all":
        _upper_order(s, upper_niches, window)
    s.verts[start:] = [(x + at, y, z) for x, y, z in s.verts[start:]]
    _place(s, start, {"a": a, "b": b})


def _upper_order(s, niches, window, W="wall"):
    """The two upper niches and the framed window between them."""
    for q in niches:
        for sg in (-1, 1):
            _aedicule(s, sg * q["x"], q)
    o = {"at": 0.0, "w": window["w"], "sill": window["sill"], "head": window["head"], "top": "flat"}
    _band(s, o, window["frame"] * 0.16, window["out"] + 0.03, W)
    _band(s, o, window["frame"] * 0.72, window["out"], W, grow=window["frame"] * 0.155)
    _band(s, o, window["frame"] * 0.13, window["out"] + 0.02, W, grow=window["frame"] * 0.87)
    z = window["head"]
    s.prism([(-0.12, z - 0.02), (0.12, z - 0.02), (0.2, z + window["frame"]), (-0.2, z + window["frame"])], -window["out"] - 0.07, 0.03, W)
    _rosette(s, 0, z + window["frame"] * 0.52, 0.1, y=-window["out"] - 0.07, petals=8)


def _aedicule(s, x, o, W="wall"):
    """A shell-headed niche between two narrow carved strips, with a flowered hood above and a pendant below."""
    h, side, sill, spring, e = o["w"] / 2, o["side"], o["sill"], o["spring"], o.get("out", 0.06)
    _shell_niche(s, {"at": x, "w": o["w"], "sill": sill, "head": spring + h, "depth": o["depth"]}, ribs=11)
    for sg in (-1, 1):
        x0, x1 = sorted((x + sg * (h - P), x + sg * (h + side)))
        s.box(x0, -e, sill - 0.02, x1, 0.03, spring - 0.06, W)
        a, b = (0.0, 0.03) if sg > 0 else (0.03, 0.0)
        s.box(x0 - a, -e - 0.04, spring - 0.08, x1 + b, 0.03, spring - 0.012, W)
        s.box(x0 - 0.012, -e - 0.065, spring - 0.018, x1 + 0.012, 0.034, spring + 0.03, W)
        c, n = (x0 + x1) / 2, 5
        dz = (spring - 0.1 - sill) / n
        for i in range(n):  # five little square panels, a flower in each
            z = sill + dz * (i + 0.5)
            _rosette(s, c, z, min(side, dz) * 0.36, y=-e, petals=5)
            s.box(x0 + 0.02, -e - 0.018, z + dz * 0.5 - 0.012, x1 - 0.02, -e + 0.01, z + dz * 0.5 + 0.012, W)
        s.solid([(c - 0.01, -0.02, sill - 0.2), (c + 0.01, -0.02, sill - 0.2), (c + 0.01, 0.03, sill - 0.2), (c - 0.01, 0.03, sill - 0.2)],
                [(x0 + 0.01, -e - 0.02, sill - 0.015), (x1 - 0.01, -e - 0.02, sill - 0.015), (x1 - 0.01, 0.03, sill - 0.015), (x0 + 0.01, 0.03, sill - 0.015)], W)
    n, z = 20, spring + 0.028
    for r0, r1, out in ((h - P, h + 0.045, e + 0.03), (h + 0.044, h + o["hood"] - 0.03, e), (h + o["hood"] - 0.031, h + o["hood"], e + 0.03)):
        pts = [((x - r0 * math.cos(math.pi * i / n), z + r0 * math.sin(math.pi * i / n)), (x - r1 * math.cos(math.pi * i / n), z + r1 * math.sin(math.pi * i / n))) for i in range(n + 1)]
        _panel(s, [p for p, _ in pts] + [q for _, q in pts[::-1]], [], -out, 0.03, W)
    rm = h + o["hood"] * 0.55
    for i in range(9):
        t = math.pi * (i + 0.5) / 9
        _rosette(s, x - rm * math.cos(t), z + rm * math.sin(t), o["hood"] * 0.27, y=-e, petals=5)
    _bracket(s, x, 0.012, sill - o["pendant"], sill - 0.014, h * 0.98)


def _bands(s, x0, x1, z, layers, breaks):
    """Stacked moldings along the wall that break forward: layers [height, out or [low, high]], breaks [[x0, x1, more out], ...]."""
    steps = [(x0, 0.0)]
    for a, b, more in sorted(breaks):
        steps += [(a, 0.0), (a, more), (b, more), (b, 0.0)]
    steps.append((x1, 0.0))
    steps = [q for i, q in enumerate(steps) if i == 0 or math.dist(q, steps[i - 1]) > 1e-6]
    if len(steps) > 1 and steps[0][0] == steps[1][0]:
        steps = steps[1:]
    if len(steps) > 1 and steps[-1][0] == steps[-2][0]:
        steps = steps[:-1]

    def ring(e, zz):
        row = []
        for i, (x, m) in enumerate(steps):
            if i == 0:
                dx = -e
            elif i == len(steps) - 1:
                dx = e
            else:
                before, after = steps[i - 1][1], steps[i + 1][1]
                dx = -e if after > m or m > before else e
            row.append((x + dx, -e - m, zz))
        return [(row[0][0], 0.04, zz)] + row + [(row[-1][0], 0.04, zz)]
    for dz, out in layers:
        lo, hi = (out, out) if isinstance(out, (int, float)) else out
        _loft(s, ring(lo, z), ring(hi, z + dz))
        z += dz


def _loft(s, low, top, mat="wall"):
    """Close two matching rings that may be hollow in outline (moldings that break forward): capped with triangles."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    n, a = len(low), len(s.verts)
    s.verts += low + top
    tri = tessellate_polygon([[Vector((x, y, 0)) for x, y, _ in low]])
    s.faces += [tuple(a + i for i in t) for t in tri] + [tuple(a + n + i for i in reversed(t)) for t in tri]
    s.faces += [(a + i, a + (i + 1) % n, a + n + (i + 1) % n, a + n + i) for i in range(n)]
    s.mats += [mat] * (2 * len(tri) + n)


@_g("wall")
def ala_gable(s, a, b, outline, t, foot, coping=(0.12, 0.14)):
    """The curved gable: `outline` is its top edge [[u, z], ...], `foot` the broken line it stands on, as in ala_walls.
    `coping` [how far proud, how thick] is the band of stones that follows its edge."""
    start, top = len(s.verts), [tuple(p) for p in outline]
    _panel(s, _edge(foot, top[0][0], top[-1][0]) + top[::-1], [], 0, t, "wall")
    out, thick = coping
    s.sweep([(0.004, -0.03), (0.004, out), (-thick * 0.35, out + 0.03), (-thick * 0.8, out), (-thick, out * 0.3), (-thick, -t - 0.05), (0.004, -t - 0.05)],
            [(u, 0.0, z) for u, z in top], "wall", up=(0, -1, 0))
    _place(s, start, {"a": a, "b": b})


# ---- the store, the barracks' wooden parts --------------------------------------------------------------------

@_g("trim")
def ala_gallery(s, length, depth, floors, eave, high, posts=6, post=0.16, rail=0.95, deck=0.14, lattice=True, brackets=True, ends=(True, True), roof_color="#6f675c", deck_color="#8c7858", foot=-0.3, over=0.25):
    """A wooden gallery on the front (south side) of a house whose wall is y = depth: posts, decks at `floors`, rails and
    a lean-to roof from `eave` up to `high` at the wall."""
    h, xs = post / 2, [post / 2 + 0.02 + (length - post - 0.04) * i / (posts - 1) for i in range(posts)]
    for x in xs:
        s.box(x - h, 0.03, foot, x + h, 0.03 + post, eave + 0.02, "trim")
    zs = list(floors)
    for z in zs:
        s.box(0, 0, z - deck, length, depth - 0.01, z, deck_color)
        s.box(-0.02, -0.02, z - deck - 0.12, length + 0.02, 0.09, z - 0.03, "trim")
        if z > 0.6:
            for i in range(posts - 1):
                a, b = xs[i] + h - 0.01, xs[i + 1] - h + 0.01
                s.box(a, 0.06, z + rail - 0.08, b, 0.14, z + rail, "trim")
                s.box(a, 0.07, z + 0.1, b, 0.13, z + 0.17, "trim")
                n = max(1, round((b - a) / 0.22))
                for k in range(n):
                    x = a + (b - a) * (k + 0.5) / n
                    s.box(x - 0.018, 0.082, z + 0.16, x + 0.018, 0.118, z + rail - 0.07, "trim")
            for on, x in zip(ends, (0.03, length - 0.09)):
                if on:
                    s.box(x, 0.17, z + rail - 0.08, x + 0.06, depth - 0.02, z + rail, "trim")
                    s.box(x + 0.01, 0.17, z + 0.1, x + 0.05, depth - 0.02, z + 0.17, "trim")
    if brackets:
        for level in [z - deck - 0.12 for z in zs if z > 0.6] + [eave - 0.12]:
            for i, x in enumerate(xs):
                for sg in (-1, 1):
                    if (i or sg > 0) and (i < posts - 1 or sg < 0):
                        a, c = sorted((x + sg * (h - 0.01), x + sg * (h + 0.34)))
                        s.prism([(x + sg * (h - 0.01), level + 0.01), (x + sg * (h + 0.34), level + 0.01), (x + sg * (h + 0.1), level - 0.12), (x + sg * (h - 0.01), level - 0.36)], 0.07, 0.13, "trim")
    s.box(-0.01, 0.02, eave - 0.14, length + 0.01, 0.15, eave + 0.03, "trim")
    s.slab([(-0.12, -over, eave - over * (high - eave) / depth + 0.035), (length + 0.12, -over, eave - over * (high - eave) / depth + 0.035), (length + 0.12, depth - 0.01, high), (-0.12, depth - 0.01, high)], 0.07, roof_color)


@_g("trim")
def ala_battlement(s, path, z, height, merlon=(0.6, 0.45), notch=0.4, t=0.08, closed=False, cap=0.05, band=0.0):
    """A false battlement of boards along a path: a parapet `height` high whose top `notch` is cut into merlons [wide, gap]."""
    pts = path + (path[:1] if closed else [])
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        n = math.dist(a, b)
        start = len(s.verts)
        m = max(1, round((n + merlon[1]) / (merlon[0] + merlon[1])))
        w = (n - (m - 1) * merlon[1]) / m if m > 1 else n
        line = [(0.0, z)]
        for i in range(m):
            u = i * (w + merlon[1])
            line += [(u, z + height), (u + w, z + height)]
            if i < m - 1:
                line += [(u + w, z + height - notch), (u + w + merlon[1], z + height - notch)]
        line.append((n, z))
        _panel(s, line, [], 0 if not k % 2 else 0.006, t, "trim")
        if cap:
            for i in range(m):
                u = i * (w + merlon[1])
                s.box(u - 0.03, -0.04, z + height - 0.005, u + w + 0.03, t + 0.04, z + height + cap, "trim")
        if band:
            s.box(0.01, -0.07, z, n - 0.01, 0.03, z + band, "trim")
            s.box(0.01, -0.12, z + band - 0.006, n - 0.01, 0.03, z + band + 0.06, "trim")
        _place(s, start, {"a": a, "b": b})


@_g("trim")
def ala_parapet(s, path, z0, z1, crenel=0.3, lean=0.25, arch=1.5, block=0.42, gap=0.34, pediments=(), line="#a99c80"):
    """The store's false front of boards above the gallery: it leans in a little, carries a tracery of crossing pointed
    arches in thin strips and a row of small battlements. `path` runs with the building on its left.

    pediments {at (along the path), w, z0, z1, out, arch}: a pointed gable standing on or in front of it.
    """
    run = 0.0
    for a, b in zip(path, path[1:]):
        n, start = math.dist(a, b), len(s.verts)
        s.solid([(0, 0, z0), (n, 0, z0), (n, 0.12, z0), (0, 0.12, z0)], [(0, lean, z1), (n, lean, z1), (n, lean + 0.12, z1), (0, lean + 0.12, z1)], "trim")
        s.box(0.01, -0.09, z0 - 0.06, n - 0.01, 0.1, z0 + 0.1, "trim")
        s.box(0.01, lean - 0.07, z1 - 0.1, n - 0.01, lean + 0.17, z1 + 0.02, "trim")
        m = max(1, round(n / (block + gap)))
        for i in range(m):
            u = n * (i + 0.5) / m
            s.box(u - block / 2, lean - 0.03, z1 + 0.01, u + block / 2, lean + 0.11, z1 + crenel, "trim")
        k = max(1, round(2 * n / arch))
        w, h = n / k, z1 - z0 - 0.32  # arches two steps wide, one starting at every step, so that they cross
        f = lambda u, v: (u, lean * (v + 0.1) / (z1 - z0), z0 + 0.1 + v)
        for i in range(k - 1):
            for sg in (-1, 1):
                foot, tip = (i, i + 1) if sg < 0 else (i + 2, i + 1)
                pts = [(w * (foot + (tip - foot) * q ** 1.7), h * math.sin(math.pi / 2 * q) ** 0.9 if q else 0.0) for q in (0, 0.45, 0.75, 1)]
                for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
                    e = 0.03
                    p = [f(u0 - e, v0), f(u0 + e, v0), f(u1 + e, v1), f(u1 - e, v1)]
                    y = 0.022 + 0.006 * (sg > 0)
                    s.solid([(x, d - y, zz) for x, d, zz in p], [(x, d + 0.02, zz) for x, d, zz in p], line)
        for o in pediments:
            u = o["at"] - run
            if 0 < u < n:
                c, out = o["w"] / 2, o["out"]
                body = o.get("body", 0.0)
                s.prism([(u - c, o["z0"]), (u + c, o["z0"]), (u + c, o["z0"] + body + 0.02), (u, o["z1"]), (u - c, o["z0"] + body + 0.02)], -out, lean + 0.1, "trim")
                for sg in (-1, 1):
                    e, zt = 0.16, o["z0"] + body
                    s.prism([(u + sg * (c + 0.12), zt - 0.06), (u, o["z1"] - 0.02), (u, o["z1"] + e), (u + sg * (c + 0.12), zt + e * 0.7)], -out - 0.12, lean + 0.05, "trim")
                    if body:
                        s.prism([(u + sg * c * 0.72, o["z0"] + 0.3), (u + sg * c * 0.72 + 0.05, o["z0"] + 0.3), (u + 0.05, o["z1"] - 0.5), (u, o["z1"] - 0.5)], -out - 0.02, -out + 0.02, line)
                s.tube(u, 0, o["z1"] - 0.1, o["z1"] + o.get("pole", 0.6), 0.04, "trim", sides=6)
        _place(s, start, {"a": a, "b": b})
        run += n


@_g("trim")
def ala_turret(s, width, z0, height, depth=None, sides=4, windows=1, sill=0.9, head=2.1, ww=0.7, merlons=3, crown=0.9, notch=0.45, board="#cfc4ac", arched=True, roof_color="#6f675c", foot=None, pole=0.0, guns=False):
    """A wooden turret standing on a corner or a roof: board walls with windows, a flared cornice and wooden merlons.
    `position` is its middle. `sides` 4 or 8."""
    depth = depth or width
    if sides == 4:
        ring = [(-width / 2, -depth / 2), (width / 2, -depth / 2), (width / 2, depth / 2), (-width / 2, depth / 2)]
    else:
        r = width / 2 / math.cos(math.pi / sides)
        ring = [(r * math.cos(2 * math.pi * (i + 0.5) / sides - math.pi / 2 - 2 * math.pi / sides), r * math.sin(2 * math.pi * (i + 0.5) / sides - math.pi / 2 - 2 * math.pi / sides)) for i in range(sides)]
    top = z0 + height
    if pole:
        s.tube(0, 0, top, top + crown + pole, 0.045, "trim", sides=6, top=0.025)
    grow = lambda e, z: [(x * (1 + 2 * e / width), y * (1 + 2 * e / depth), z) for x, y in ring]
    s.solid(grow(0, z0 - 0.04 if foot is None else foot), grow(0, top), "trim")
    for z, e, dz in ((z0 + 0.0, 0.07, 0.16), (top - 0.3, 0.06, 0.08), (top - 0.1, 0.16, 0.12)):
        s.solid(grow(e, z), grow(e + 0.02, z + dz), board)
    s.solid(grow(0.05, top + 0.0), grow(0.05, top + 0.04), roof_color)
    for i in range(sides):
        a, b = ring[i], ring[(i + 1) % sides]
        n, start = math.dist(a, b), len(s.verts)
        for k in range(windows):
            at = n * (k + 0.5) / windows
            o = {"at": at, "w": ww, "sill": z0 + sill, "head": z0 + head, "top": "round" if arched else "flat"}
            s.prism(_hole(o), -0.02, 0.011, GLASS)
            _band(s, o, 0.09, 0.05, board)
            if guns:
                s.rod((0.0, 0.02, z0 + sill - 0.2), (0.0, -0.42, z0 + sill - 0.17), 0.07, IRON, sides=6)
            s.box(at - 0.02, -0.035, z0 + sill + 0.01, at + 0.02, 0.02, z0 + head - (ww * 0.05 if arched else 0.01), board)
        _place(s, start, {"a": a, "b": b})
    walls = [[x * (1 + 0.24 / width), y * (1 + 0.24 / depth)] for x, y in ring]
    n = math.dist(walls[0], walls[1])
    gap = n / (merlons * 2 - 1)
    ala_battlement(s, walls, top + 0.025, crown, (gap, gap), notch, closed=True)


# ---- the fort of 1836 -----------------------------------------------------------------------------------------

@_g("wall")
def ala_earth(s, rings, ground=None):
    """Earthworks: solids between a foot outline and a top outline, {low: [[x, y, z], ...], top: [[x, y, z], ...]}:
    ramps, gun platforms, banks against a wall. Below `ground` the slopes go straight down (see ala_bank); a ring may
    give its own `ground`, one height for each corner."""
    for r in rings:
        low, top = [tuple(p) for p in r["low"]], [tuple(p) for p in r["top"]]
        g = r.get("ground", ground)
        if g is None:
            s.solid(low, top, "wall")
            continue
        g, a, n = g if isinstance(g, list) else [g] * len(low), len(s.verts), len(low)
        mid = [tuple(p + (q - p) * (z - b[2]) / (c[2] - b[2]) for p, q in zip(b, c)) for b, c, z in zip(low, top, g)]
        s.verts += [(m[0], m[1], b[2]) for m, b in zip(mid, low)] + mid + top
        s.faces += [tuple(a + n - 1 - i for i in range(n)), tuple(a + 2 * n + i for i in range(n))]
        s.faces += [(a + k * n + i, a + k * n + (i + 1) % n, a + k * n + n + (i + 1) % n, a + k * n + n + i) for k in (0, 1) for i in range(n)]
        s.mats += ["wall"] * (2 * n + 2)


@_g("wall")
def ala_planks(s, x0, x1, y0, y1, z, t=0.07, wide=0.3):
    """A deck of rough boards laid across y."""
    n = round((x1 - x0) / wide)
    for i in range(n):
        a = x0 + (x1 - x0) * i / n
        s.box(a + 0.01, y0 + 0.12 * _rnd(i, 3), z - 0.03, a + (x1 - x0) / n - 0.01, y1 - 0.12 * _rnd(i, 4), z + t * (0.85 + 0.15 * _rnd(i, 5)), "wall")


@_g("wall")
def ala_bank(s, path, height, top, foot, z0=-0.5, base=0.0):
    """A bank of earth along a path [[x, y], ...]: `foot` wide where it leaves the ground at `base`, `top` wide above.
    Below that it goes straight down to `z0`: a foot that widens under the ground leaves a slit round it in the viewer."""
    a, n = len(s.verts), len(path) - 1
    for i, p in enumerate(path):
        q, r = path[max(0, i - 1)], path[min(n, i + 1)]
        k = math.dist(q, r)
        nx, ny = -(r[1] - q[1]) / k, (r[0] - q[0]) / k
        h = base + height * (0.97 + 0.05 * _noise(i * 0.7, 9))
        w = foot / 2
        s.verts += [(p[0] + nx * e, p[1] + ny * e, z) for e, z in ((-w, z0), (w, z0), (w, base), (top / 2, h), (-top / 2, h), (-w, base))]
    s.faces += [(a + 6 * i + k, a + 6 * i + (k + 1) % 6, a + 6 * i + 6 + (k + 1) % 6, a + 6 * i + 6 + k) for i in range(n) for k in range(6)]
    s.faces += [tuple(a + k for k in range(6)), tuple(a + 6 * n + 5 - k for k in range(6))]
    s.mats += ["wall"] * (6 * n + 2)


@_g("wall")
def ala_palisade(s, path, height, spacing=0.3, r=0.12, double=1.8, fill=1.3, z0=-0.7, wood=WOOD, seed=5.0, gaps=()):
    """Cedar posts set side by side in two rows with earth packed between them. `double` is the space between the rows,
    `fill` the height of the earth. The path is the outer row."""
    run = 0.0
    for a, b in zip(path, path[1:]):
        n, start = math.dist(a, b), len(s.verts)
        m = round(n / spacing)
        for i in range(m + 1):
            u = n * i / m
            if any(g0 < run + u < g1 for g0, g1 in gaps):
                continue
            for d, k in ((0.0, 0), (double, 1)) if double else ((0.0, 0),):
                h = height * (0.93 + 0.12 * _rnd(i + 500 * k, seed)) * (1 if not k else 0.82)
                s.tube(u, d + 0.05 * _noise(i * 0.9, seed), z0, h, r * (0.85 + 0.3 * _rnd(i, seed + 2)), wood, sides=5, top=r * 0.55)
        if double and fill:
            s.solid([(0.05, 0.05, z0), (n - 0.05, 0.05, z0), (n - 0.05, double * 0.97, z0), (0.05, double * 0.97, z0)],
                    [(0.05, 0.05, fill), (n - 0.05, 0.05, fill), (n - 0.05, double * 0.97, fill * 0.9), (0.05, double * 0.97, fill * 0.9)], "wall")
        _place(s, start, {"a": a, "b": b})
        run += n


@_g("wall")
def ala_rubble(s, x0, y0, x1, y1, z0, height, cells=9, seed=4.0, slope="", stones=20):
    """A heap of fallen stone and earth: low at the edges, highest in the middle (or toward the side `slope`)."""
    def z(i, j):
        u, v = i / cells, j / cells
        k = {"": math.sin(math.pi * u) * math.sin(math.pi * v), "E": u ** 1.3 * (0.6 + 0.4 * math.sin(math.pi * v)), "W": (1 - u) ** 1.3 * (0.6 + 0.4 * math.sin(math.pi * v)),
             "N": v ** 1.3, "S": (1 - v) ** 1.3}[slope]
        return z0 + 0.03 + height * k * (0.8 + 0.4 * _rnd(i * 31 + j, seed))
    grid = [[(x0 + (x1 - x0) * i / cells, y0 + (y1 - y0) * j / cells, z(i, j)) for j in range(cells + 1)] for i in range(cells + 1)]
    n0 = len(s.wraps)
    s.sheet(grid, [[(x, y, z0 - 0.6) for x, y, _ in row] for row in grid], "wall")
    s.wraps.clear()
    for i in range(stones):
        u, v, r = 0.1 + 0.8 * _rnd(i, seed + 1), 0.1 + 0.8 * _rnd(i, seed + 2), 0.12 + 0.2 * _rnd(i, seed + 3)
        x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * v
        base = z(min(cells, round(u * cells)), min(cells, round(v * cells)))
        start = len(s.verts)
        s.box(-r, -r * 0.7, -r * 0.5, r, r * 0.7, r * 0.6, "wall")
        s.verts[start:] = [(a, b, c + a * 0.25 * _noise(i * 3.3, seed)) for a, b, c in s.verts[start:]]
        _move(s, start, x, y, 360 * _rnd(i, seed + 5), base)
