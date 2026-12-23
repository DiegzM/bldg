"""Neuschwanstein Castle (schwangau-neuschwanstein): this building's own generators.

A wall run goes from a to b with its outside on the right hand, so a plan listed counter-clockwise has its outside
outward. A `rows` entry puts one kind of window in a row: `side` (number of the wall, or a list), `z` sill, `h` height to
the arch's top, `w` width of one light, `n` lights side by side with slim columns between, and `at` (middles, meters
along the wall) or `count` with `from` / `to`. All numbers come from the claims named in each component.
Whatever is laid on a surface stands at least 6 mm proud of it.
"""
import math

from ..generators import generator

B = "schwangau-neuschwanstein"
GLASS, TRIM, IRON, OAK = "#262b31", "+#cbc1ae", "#2b2a29", "#4a3322"
GILT, COPPER = "#b08a3c", "#5d7f72"


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


# ---------------------------------------------------------------- plan and outline helpers

def _offset(poly, d, closed=True):
    """A counter-clockwise plan (or an open line, outside on its right) moved outward by d, corners mitered."""
    n, out = len(poly), []
    for i in range(n):
        p, q, r = poly[i - 1], poly[i], poly[(i + 1) % n]
        a, b = _dir(p, q), _dir(q, r)
        if not closed and i in (0, n - 1):
            a = b = b if i == 0 else a
        na, nb = (a[1], -a[0]), (b[1], -b[0])
        k = d / max(0.25, 1 + na[0] * nb[0] + na[1] * nb[1])
        out.append((q[0] + (na[0] + nb[0]) * k, q[1] + (na[1] + nb[1]) * k))
    return out


def _dir(p, q):
    l = math.dist(p[:2], q[:2]) or 1
    return ((q[0] - p[0]) / l, (q[1] - p[1]) / l)


def _ngon(x, y, r, n, turn=0.0):
    return [(x + r * math.cos(2 * math.pi * i / n + math.radians(turn)), y + r * math.sin(2 * math.pi * i / n + math.radians(turn))) for i in range(n)]


def _segs(path, closed=True):
    n = len(path)
    return [(i, tuple(path[i]), tuple(path[(i + 1) % n])) for i in range(n if closed else n - 1)]


def _place(s, start, a, b):
    """What was drawn since `start` along x (outside facing -y) goes to the line from a to b."""
    c, n = _dir(a, b)
    s.verts[start:] = [(a[0] + x * c - y * n, a[1] + x * n + y * c, z) for x, y, z in s.verts[start:]]


def _face(s, pts, mat):
    a = len(s.verts)
    s.verts += [tuple(p) for p in pts]
    s.faces.append(tuple(range(a, a + len(pts))))
    s.mats.append(mat)


def _sheet(s, rings, y, mat):
    """A flat sheet at depth y: rings[0] is its outline, the others are holes."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    a = len(s.verts)
    s.verts += [(x, y, z) for r in rings for x, z in r]
    for t in tessellate_polygon([[Vector((x, z, 0)) for x, z in r] for r in rings]):
        s.faces.append(tuple(a + i for i in t))
        s.mats.append(mat)


def _bend(p, q, r):
    d = math.degrees(math.atan2(r[1] - q[1], r[0] - q[0]) - math.atan2(q[1] - p[1], q[0] - p[0]))
    return abs((d + 180) % 360 - 180)


def _edge(s, ring, y0, y1, mat, closed=True, skip=()):
    """The edge of an outline running back from y0 to y1, curves shaded smooth."""
    a, n, along = len(s.verts), len(ring), 0.0
    s.verts += [(x, y, z) for y in (y0, y1) for x, z in ring]
    for i in range(n if closed else n - 1):
        j, long = (i + 1) % n, math.dist(ring[i], ring[(i + 1) % n])
        if i in skip or long < 1e-6:
            continue
        if _bend(ring[i - 1], ring[i], ring[j]) < 50 and _bend(ring[i], ring[j], ring[(i + 2) % n]) < 50:
            s.wraps[len(s.faces)] = {a + i: (along, y0), a + j: (along + long, y0), a + n + j: (along + long, y1), a + n + i: (along, y1)}
        s.faces.append((a + i, a + j, a + n + j, a + n + i))
        s.mats.append(mat)
        along += long


def _spun(s, x, y, profile, sides, mat="wall", smooth=True, turn=0.0):
    """A round shaft without end faces: `profile` [(radius, z), ...] from the bottom up."""
    a, step = len(s.verts), 2 * math.pi / sides
    s.verts += [(x + r * math.cos(step * i + turn), y + r * math.sin(step * i + turn), z) for r, z in profile for i in range(sides)]
    u = step * max(r for r, _ in profile)
    run = 0.0
    for k in range(len(profile) - 1):
        long = math.dist(profile[k], profile[k + 1])
        for i in range(sides):
            j = (i + 1) % sides
            f = (a + k * sides + i, a + k * sides + j, a + (k + 1) * sides + j, a + (k + 1) * sides + i)
            if smooth:
                s.wraps[len(s.faces)] = dict(zip(f, ((i * u, run), ((i + 1) * u, run), ((i + 1) * u, run + long), (i * u, run + long))))
            s.faces.append(f)
            s.mats.append(mat)
        run += long


def _box(s, x0, y0, z0, x1, y1, z1, mat, skip=""):
    """A box without the faces named in `skip` (b bottom, t top, s y0, n y1, w x0, e x1)."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    for k, f in {"b": (3, 2, 1, 0), "t": (4, 5, 6, 7), "s": (0, 1, 5, 4), "n": (2, 3, 7, 6), "w": (3, 0, 4, 7), "e": (1, 2, 6, 5)}.items():
        if k not in skip:
            _face(s, [v[i] for i in f], mat)


# ---------------------------------------------------------------- openings

def _head(w, top, n):
    """The top of one light from its left springing to its right one, as (from the left, up)."""
    if top == "flat":
        return [(0, 0), (w, 0)]
    if top == "seg":
        return [(w * i / n, w * 0.18 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    if top == "point":
        a = [(w * (1 - math.cos(math.pi / 3 * i / 3)), w * math.sin(math.pi / 3 * i / 3)) for i in range(4)]
        return a + [(w - x, z) for x, z in a[-2::-1]]
    return [(w / 2 * (1 - math.cos(math.pi * i / n)), w / 2 * math.sin(math.pi * i / n)) for i in range(n + 1)]


def _rise(o):
    return {"flat": 0.0, "seg": o["w"] * 0.18, "point": o["w"] * 0.866}.get(o.get("top"), o["w"] / 2)


def _ring(o, grow=0.0, foot=None):
    """The outline of a group of lights as one hole, from its lower left corner up, over and down."""
    n, w, g = o.get("n", 1), o["w"], o.get("gap", 0.24)
    if o.get("top") == "circle":
        return [(o["at"] + (w / 2 + grow) * math.cos(2 * math.pi * i / 14), o["z"] + w / 2 + (w / 2 + grow) * math.sin(2 * math.pi * i / 14)) for i in range(14)]
    x0, spring = o["at"] - (n * w + (n - 1) * g) / 2, o["z"] + o["h"] - _rise(o)
    z = o["z"] if foot is None else foot
    if grow and n > 1:
        full = n * w + (n - 1) * g + 2 * grow
        return [(x0 - grow, z), (x0 - grow, o["z"] + o["h"] + grow), (x0 - grow + full, o["z"] + o["h"] + grow), (x0 - grow + full, z)]
    pts = [(x0 - grow, z)]
    for i in range(n):
        pts += [(x0 + i * (w + g) - grow + x, spring + u) for x, u in _head(w + 2 * grow, o.get("top"), o.get("arc", 6))]
    return pts + [(pts[-1][0], z)]


def _span(o):
    return o.get("n", 1) * o["w"] + (o.get("n", 1) - 1) * o.get("gap", 0.24)


def _opening(s, o, reveal, foot=False):
    """Everything in and round one hole: its edge, the glass or door, slim columns, a frame, a sill, an arch over it."""
    ring, d, trim = _ring(o), o.get("deep", reveal), o.get("trim", TRIM)
    closed = o.get("top") == "circle"
    _edge(s, ring, 0, d, o.get("jamb", "wall"), True, () if not foot else (len(ring) - 1,))
    fill = o.get("fill", "glass")
    if fill == "glass":
        _sheet(s, [ring], d, o.get("glass", GLASS))
    elif fill == "door":
        _sheet(s, [ring], d, OAK)
    elif fill == "blind":
        _sheet(s, [ring], d, "wall")
    n, w, g = o.get("n", 1), o["w"], o.get("gap", 0.24)
    x0, spring = o["at"] - _span(o) / 2, o["z"] + o.get("h", w) - _rise(o)
    for i in range(1, n):
        x, y, r = x0 + i * (w + g) - g / 2, min(d * 0.45, 0.3), g * 0.36
        _spun(s, x, y, [(r * 1.5, o["z"]), (r * 1.5, o["z"] + 0.12), (r, o["z"] + 0.18), (r * 0.94, spring - 0.26), (r * 1.65, spring - 0.02)], o.get("sides", 6), trim)
        _box(s, x - g / 2 - 0.02, 0.03, spring - 0.03, x + g / 2 + 0.02, d - 0.01, spring + 0.012, trim, "n")
    if o.get("bars") and fill == "glass":  # a cross of window bars, laid on the glass
        for i in range(n):
            cx, top = x0 + i * (w + g) + w / 2, o["z"] + o["h"] - 0.03
            y = d - 0.012
            _face(s, [(cx - 0.03, y, o["z"]), (cx + 0.03, y, o["z"]), (cx + 0.03, y, top), (cx - 0.03, y, top)], o.get("bar", "#6b5a45"))
            z = o["z"] + (spring - o["z"]) * 0.66
            _face(s, [(cx - w / 2, y - 0.006, z), (cx + w / 2, y - 0.006, z), (cx + w / 2, y - 0.006, z + 0.06), (cx - w / 2, y - 0.006, z + 0.06)], o.get("bar", "#6b5a45"))
    if o.get("frame"):
        fw, fd = o["frame"]
        small, big = _ring(o, 0.012 if n == 1 else 0), _ring(o, fw)
        if n == 1:
            a, m = len(s.verts), len(big)
            s.verts += [(x, -fd, z) for x, z in big + small]
            for i in range(m if closed else m - 1):
                j = (i + 1) % m
                s.faces.append((a + i, a + j, a + m + j, a + m + i))
                s.mats.append(trim)
            _edge(s, big, -fd, 0.01, trim, closed)
            _edge(s, small, -fd, 0.01, trim, closed)
        else:
            lower = [(big[0][0], o["z"] + 0.004), big[1], big[2], (big[3][0], o["z"] + 0.004)]
            inner = ring[:]
            outline = lower[:1] + lower[1:] + inner[::-1]
            _sheet(s, [outline], -fd, trim)
            _edge(s, lower, -fd, 0.01, trim, False)
            _edge(s, inner, -fd, 0.0, trim, False)
    if o.get("sill"):
        e = o["sill"]
        _box(s, x0 - 0.12, -e, o["z"] - 0.2, x0 + _span(o) + 0.12, 0.02, o["z"] - 0.008, trim, "n")
    if o.get("hood"):  # a round relieving arch over the whole group
        hw, hd = o["hood"][:2]
        r, foot_z = _span(o) / 2 + hw + 0.1, o["z"] + o["h"] + (o["hood"][2] if len(o["hood"]) > 2 else -_rise(o))
        big = [(o["at"] - r * math.cos(math.pi * i / 12), foot_z + r * math.sin(math.pi * i / 12)) for i in range(13)]
        small = [(o["at"] - (r - hw) * math.cos(math.pi * i / 12), foot_z + (r - hw) * math.sin(math.pi * i / 12)) for i in range(13)]
        _sheet(s, [big + small[::-1]], -hd, trim)
        _edge(s, big, -hd, 0.01, trim, False)
        _edge(s, small, -hd, 0.01, trim, False)


def _spread(rows, side, length):
    out = []
    for r in rows:
        if side not in (r["side"] if isinstance(r.get("side"), list) else [r.get("side", 0)]):
            continue
        at = r.get("at")
        if at is None:
            a, b, k = r.get("from", 0), r.get("to", length), r.get("count", 1)
            b = b + length if b <= 0 else b
            at = [a + (b - a) * (i + 0.5) / k for i in range(k)]
        for x in at if isinstance(at, (list, tuple)) else [at]:
            out.append(dict(r, at=x if x >= 0 else length + x))
    return out


def _wall(s, a, b, z0, top, ops, reveal, mat="wall", back=None):
    """One wall skin from a to b. `top` is a height or an outline [[along, z], ...]. `back` adds an inner face this deep."""
    start, length = len(s.verts), math.dist(a, b)
    line = [(0, top), (length, top)] if isinstance(top, (int, float)) else [tuple(p) for p in top]
    foot = sorted((o for o in ops if o.get("top") != "circle" and o["z"] <= z0 + 1e-6), key=lambda o: o["at"])
    base = [(0, z0)]
    for o in foot:
        base += _ring(o, foot=z0)
    outline = base + [(length, z0)] + line[::-1]
    _sheet(s, [outline] + [_ring(o) for o in ops if o not in foot], 0, mat)
    for o in ops:
        _opening(s, o, reveal, o in foot)
    if back:
        _sheet(s, [[(0.0, z0), (length, z0)] + line[::-1]], back, mat)
        _edge(s, line, 0, back, mat, False)
    _place(s, start, a, b)


# ---------------------------------------------------------------- walls

@_g()
def nsw_walls(s, path, z0, z1, rows=(), closed=True, reveal=0.45, skip=(), tops=None, feet=None, back=0.0, cap=0.0):
    """The outside of a block along its plan, with rows of round-arched windows.

    `path` [[x, y], ...] counter-clockwise. `tops` {"side": [[along, z], ...]} gives a side another top line (a gable, a
    half-built wall), `feet` {"side": z} another foot. `back` draws an inner face this deep where the wall is seen from behind, `cap` closes the top flat.
    """
    for i, a, b in _segs(path, closed):
        if i not in skip:
            _wall(s, a, b, (feet or {}).get(str(i), z0), (tops or {}).get(str(i), z1), _spread(rows, i, math.dist(a, b)), reveal, "wall", back or None)
    if cap:
        inner = _offset(path, -cap)
        for i, a, b in _segs(path):
            c, d = inner[i], inner[(i + 1) % len(path)]
            _face(s, [(*a, z1), (*b, z1), (*d, z1), (*c, z1)], "wall")


@_g()
def nsw_gable(s, a, b, z0, eave, apex, thick=0.7, kind="coped", steps=7, over=0.5, rows=(), reveal=0.4, coping=None, middle=None, flat=0.0, eave2=None):
    """A gable wall standing on the line a to b: `coped` with sloping edges or `stepped`. Its foot is at z0, its shoulders
    at `eave`, its top at `apex` (`eave2` the second shoulder when it differs); `over` lifts the edge above the roof behind. `flat` is the width of the flat top."""
    start, length = len(s.verts), math.dist(a, b)
    mid = length / 2 if middle is None else middle
    if kind == "stepped":
        left, half = [(0, eave)], flat / 2
        for i in range(steps):
            x0, x1 = (mid - half) * i / steps, (mid - half) * (i + 1) / steps
            z = eave + (apex - eave) * (i + 1) / (steps + 1)
            left += [(x0, z), (x1, z)]
        left += [(mid - half, apex)]
        k = (length - mid - half) / max(mid - half, 0.01)
        line = left[1:] + [(mid + half + (mid - half - x) * k, z) for x, z in left[:0:-1]]
        line = [(0, eave)] + line + [(length, eave)] if line[0][1] > eave else line
    else:
        line = [(0, eave + over), (mid - flat / 2, apex + over), (mid + flat / 2, apex + over), (length, (eave if eave2 is None else eave2) + over)]
        if not flat:
            line.pop(2)
    ops = _spread(rows, 0, length)
    outline = [(0, z0), (length, z0)] + line[::-1]
    _sheet(s, [outline] + [_ring(o) for o in ops], 0, "wall")
    _sheet(s, [outline], thick, "wall")
    _edge(s, outline, 0, thick, "wall", True, (0,))
    for o in ops:
        _opening(s, o, reveal)
    if coping:  # a stone edge on the slope or on each step
        cw, ch = coping
        for p, q in zip(line, line[1:]):
            if abs(q[0] - p[0]) < 1e-6:
                continue
            if kind == "stepped":
                _box(s, min(p[0], q[0]) - cw, -cw, p[1] + 0.006, max(p[0], q[0]) + cw, thick + cw, p[1] + ch, TRIM)
            else:
                x0, x1 = p[0] - (0.04 if p[0] < 0.01 else 0), q[0] + (0.04 if q[0] > length - 0.01 else 0)
                lift = [(x0, p[1] - 0.02), (x1, q[1] - 0.02), (x1, q[1] + ch), (x0, p[1] + ch)]
                s.prism(lift, -cw, thick + cw, TRIM)
    _place(s, start, a, b)


@_g("base")
def nsw_foot(s, path, z0, z1, batter=0.08, closed=True, skip=(), ledge=0.0):
    """Rough battered masonry under a wall, reaching down to z0. `path` is the wall's own line at z1; `ledge` lets the
    foot stand out by this much at its top, closed with a sloping course."""
    top = _offset(path, ledge) if ledge else [tuple(p) for p in path]
    low = _offset(path, ledge + batter * (z1 - z0))
    for i, _, _ in _segs(path, closed):
        j = (i + 1) % len(path)
        if i in skip:
            continue
        _face(s, [(*low[i], z0), (*low[j], z0), (*top[j], z1), (*top[i], z1)], "base")
        if ledge:
            _face(s, [(*top[i], z1), (*top[j], z1), (*path[j], z1 + ledge * 1.2), (*path[i], z1 + ledge * 1.2)], "base")


@_g()
def nsw_belts(s, path, at, closed=True, skip=(), tone=None):
    """String courses and cornices along a plan: `at` lists [z, height, how far out]."""
    for z, h, out in at:
        outer = _offset(path, out, closed)
        inner = _offset(path, -0.02, closed)
        for i, _, _ in _segs(path, closed):
            if i in skip:
                continue
            j = (i + 1) % len(path)
            a, b, c, d = inner[i], inner[j], outer[j], outer[i]
            m = tone or "wall"
            _face(s, [(*d, z), (*c, z), (*c, z + h), (*d, z + h)], m)
            _face(s, [(*a, z), (*b, z), (*c, z), (*d, z)], m)
            _face(s, [(*d, z + h), (*c, z + h), (*b, z + h + out * 0.5), (*a, z + h + out * 0.5)], m)
            if not closed or (i + 1) % len(path) in skip or (i - 1) % len(path) in skip:
                for p, q in ((a, d), (b, c)):
                    _face(s, [(*p, z), (*q, z), (*q, z + h), (*p, z + h + out * 0.5)], m)


def _frieze(s, a, b, z, h, step, out, mat):
    """Little round arches on corbels standing out from a wall: one run."""
    start, length = len(s.verts), math.dist(a, b)
    n = max(1, round(length / step))
    w, line = length / n, []
    leg = min(0.28 * w, 0.16)
    r = (w - leg) / 2
    for i in range(n):
        x = i * w
        spring = z + h - r - 0.12
        line += [(x, z), (x + leg / 2, z)] if i == 0 else [(x + leg / 2, z)]
        line += [(x + leg / 2 + r * (1 - math.cos(math.pi * k / 4)), spring + r * math.sin(math.pi * k / 4)) for k in range(5)]
        line += [(x + w - leg / 2, z)]
    line += [(length, z)]
    _sheet(s, [line + [(length, z + h), (0, z + h)]], -out, mat)
    _edge(s, line, -out, 0.01, mat, False)
    _place(s, start, a, b)


@_g()
def nsw_frieze(s, path, z, h=0.9, step=0.9, out=0.3, closed=True, skip=(), cornice=0.25, tone=None):
    """A corbel table: a row of little round arches under an eave or a gallery, closed above by a plain course."""
    outer = [tuple(p) for p in path]
    for i, a, b in _segs(outer, closed):
        if i not in skip:
            _frieze(s, a, b, z, h, step, out, tone or "wall")
    nsw_belts_draw(s, path, z + h, cornice, out + 0.1, closed, skip, tone)


def nsw_belts_draw(s, path, z, h, out, closed, skip, tone):
    outer, inner, m = _offset(path, out, closed), _offset(path, -0.02, closed), tone or "wall"
    for i, _, _ in _segs(path, closed):
        if i in skip:
            continue
        j = (i + 1) % len(path)
        a, b, c, d = inner[i], inner[j], outer[j], outer[i]
        _face(s, [(*d, z), (*c, z), (*c, z + h), (*d, z + h)], m)
        _face(s, [(*a, z), (*b, z), (*c, z), (*d, z)], m)
        _face(s, [(*d, z + h), (*c, z + h), (*b, z + h), (*a, z + h)], m)
        if not closed or j in skip or (i - 1) % len(path) in skip:
            for p, q in ((a, d), (b, c)):
                _face(s, [(*p, z), (*q, z), (*q, z + h), (*p, z + h)], m)


def _crown(s, path, z, wall_h, merlon_h, merlon_w, gap_w, thick, closed, skip, mat, peak=0.0):
    inner = _offset(path, -thick, closed)
    for i, a, b in _segs(path, closed):
        if i in skip:
            continue
        j = (i + 1) % len(path)
        c, d = inner[j], inner[i]
        _face(s, [(*a, z), (*b, z), (*b, z + wall_h), (*a, z + wall_h)], mat)
        _face(s, [(*c, z), (*d, z), (*d, z + wall_h), (*c, z + wall_h)], mat)
        _face(s, [(*a, z + wall_h), (*b, z + wall_h), (*c, z + wall_h), (*d, z + wall_h)], mat)
        if merlon_h:
            start, length = len(s.verts), math.dist(a, b)
            n = max(1, round(length / (merlon_w + gap_w)))
            pitch = length / n
            w = pitch * merlon_w / (merlon_w + gap_w)
            for k in range(n):
                x = pitch * (k + 0.5)
                _box(s, x - w / 2, 0, z + wall_h, x + w / 2, thick, z + wall_h + merlon_h, mat, "bt" if peak else "b")
                if peak:
                    t = z + wall_h + merlon_h
                    q = [(x - w / 2 - 0.05, -0.05, t), (x + w / 2 + 0.05, -0.05, t), (x + w / 2 + 0.05, thick + 0.05, t), (x - w / 2 - 0.05, thick + 0.05, t)]
                    top = [(x - w / 2, thick / 2, t + peak), (x + w / 2, thick / 2, t + peak)]
                    _face(s, [q[0], q[1], top[1], top[0]], mat)
                    _face(s, [q[2], q[3], top[0], top[1]], mat)
                    _face(s, [q[1], q[2], top[1]], mat)
                    _face(s, [q[3], q[0], top[0]], mat)
                    _face(s, q, mat)
            _place(s, start, a, b)


@_g()
def nsw_parapet(s, path, z, wall_h=0.9, merlon_h=0.8, merlon_w=0.9, gap_w=0.6, thick=0.4, closed=True, skip=(), peak=0.0, tone=None):
    """A parapet with battlements along a plan (`merlon_h` 0 for a plain one, `peak` for sloped tops)."""
    _crown(s, [tuple(p) for p in path], z, wall_h, merlon_h, merlon_w, gap_w, thick, closed, skip, tone or "wall", peak)


# ---------------------------------------------------------------- roofs

@_g("roof")
def nsw_roof(s, plan, ridge, z, top, over=0.4, drop=None, flare=0.0, crest=None, open_ends=(), soffit=True):
    """A steep roof over a four-cornered plan [A, B, C, D] with its ridge [[x, y], [x, y]] from the side D-A to the side
    B-C. A ridge end that lies on its side makes a gable end (no slope there), one that stands back a hip.

    `over` is the eave beyond the walls, `flare` softens the foot, `crest` [height, step] a line of ornament on the ridge. `soffit`
    False leaves out the flat underside where a hall reaches up into the roof.
    """
    A, Bb, C, D = [tuple(p) for p in plan]
    P, Q = [tuple(p) for p in ridge]
    hip0, hip1 = _to_line(P, D, A) > 0.3, _to_line(Q, Bb, C) > 0.3
    e = _offset(plan, over)
    if not hip0:  # a gable end: the eave stops at the wall there
        e[0], e[3] = _along(A, Bb, e[0]), _along(D, C, e[3])
    if not hip1:
        e[1], e[2] = _along(Bb, A, e[1]), _along(C, D, e[2])
    slope = (top - z) / max(0.5, _to_line(P, A, Bb))
    low = z - over * slope if drop is None else z - drop
    a, b, c, d = [(*p, low) for p in e]
    p, q = (*P, top), (*Q, top)
    if flare:
        f = 0.16
        def lift(u, v):
            return tuple(u[i] + (v[i] - u[i]) * f for i in range(2)) + (low + (top - low) * f * (1 - flare),)
        a2, b2, c2, d2 = lift(a, p), lift(b, q), lift(c, q), lift(d, p)
        _face(s, [a, b, b2, a2], "roof")
        _face(s, [c, d, d2, c2], "roof")
        if hip1:
            _face(s, [b, c, c2, b2], "roof")
        if hip0:
            _face(s, [d, a, a2, d2], "roof")
    else:
        a2, b2, c2, d2 = a, b, c, d
    _face(s, [a2, b2, q, p], "roof")
    _face(s, [c2, d2, p, q], "roof")
    if "1" not in map(str, open_ends):
        _face(s, [b2, c2, q], "roof")
    if "0" not in map(str, open_ends):
        _face(s, [d2, a2, p], "roof")
    if soffit:
        _face(s, [d, c, b, a], "roof")
    long = math.dist(P, Q)
    if long > 1:
        d = _dir(P, Q)
        s.rod((P[0] + d[0] * 0.05, P[1] + d[1] * 0.05, top), (Q[0] - d[0] * 0.05, Q[1] - d[1] * 0.05, top), 0.13, "roof", sides=4)
    if crest:
        h, step = crest
        n = max(1, int(math.dist(P, Q) / step))
        for i in range(n + 1):
            x, y = P[0] + (Q[0] - P[0]) * i / n, P[1] + (Q[1] - P[1]) * i / n
            _spun(s, x, y, [(0.05, top), (0.09, top + h * 0.5), (0.0, top + h)], 4, IRON, False)


def _to_line(p, a, b):
    d = _dir(a, b)
    return abs((p[0] - a[0]) * d[1] - (p[1] - a[1]) * d[0])


def _along(a, b, p):
    """p slid along a wall's direction until it stands level with a."""
    d = _dir(a, b)
    t = (p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]
    return (p[0] - d[0] * t, p[1] - d[1] * t)


@_g("roof", "wall")
def nsw_slabs(s, items, thick=0.14, mat="roof"):
    """Sloping or level sheets: each item lists the corners of its upper face [[x, y, z], ...], counter-clockwise."""
    for pts in items:
        s.solid([(x, y, z - thick) for x, y, z in pts], [tuple(p) for p in pts], mat)


@_g()
def nsw_buttresses(s, at):
    """Buttresses: `at` lists {x, y, dir (degrees, the way it reaches out), w, out [[reach, z], ...] from its foot up to
    where it meets the wall}. `inset` tucks its back into the wall."""
    for o in at:
        start, w, k = len(s.verts), o["w"] / 2, -o.get("inset", 0.4)
        line = [(k, o["out"][0][1])] + [tuple(p) for p in o["out"]] + [(k, o["out"][-1][1])]
        s.prism(line, -w, w, "wall")
        c, n = math.cos(math.radians(o["dir"])), math.sin(math.radians(o["dir"]))
        s.verts[start:] = [(o["x"] + x * c - y * n, o["y"] + x * n + y * c, z) for x, y, z in s.verts[start:]]


@_g("roof")
def nsw_cones(s, at, sides=16, finial=None, flare=0.25):
    """Tall pointed roofs on towers and turrets: `at` lists [x, y, radius at the eave, eave z, tip z]; optional sixth and
    seventh numbers are the sides and the turn in degrees. `finial` [height, ball radius] in dark iron (c-col-iron)."""
    for c in at:
        x, y, r, z0, z1 = c[:5]
        n, turn = (int(c[5]) if len(c) > 5 else sides), (math.radians(c[6]) if len(c) > 6 else 0.0)
        h, smooth = z1 - z0, n > 9
        knee = [(r, z0), (r * (1 - 0.13 - 0.05 * flare), z0 + h * 0.13 * (1 - 0.6 * flare)), (0.03, z1)] if flare else [(r, z0), (0.03, z1)]
        _spun(s, x, y, knee, n, "roof", smooth, turn)
        _face(s, [(x + r * math.cos(2 * math.pi * i / n + turn), y + r * math.sin(2 * math.pi * i / n + turn), z0) for i in range(n)][::-1], "roof")
        if finial:
            fh, b = finial
            _spun(s, x, y, [(0.07, z1 - 0.25), (0.05, z1 + fh * 0.25), (b, z1 + fh * 0.36), (b, z1 + fh * 0.44), (0.045, z1 + fh * 0.55), (b * 0.5, z1 + fh * 0.7), (0.0, z1 + fh)], 6, "#3a3d3c")


@_g()
def nsw_dormers(s, at, roof="#5f666a", trim=None):
    """Roof windows: `at` lists {x, y, z (sill level on the roof), dir (the way it looks, degrees), w, h, back (how far it
    runs back into the roof), peak (height of its own roof), lights, kind "gable", "hip" or "shed"}."""
    for o in at:
        start = len(s.verts)
        w, h, back, peak = o["w"], o["h"], o["back"], o["peak"]
        lit = o.get("lights", 1)
        lw = min(0.75 * w, w - 0.35) / lit - (0.1 if lit > 1 else 0)
        win = {"at": w / 2, "z": 0.25, "h": h - 0.45, "w": lw, "n": lit, "gap": 0.12, "arc": 4}
        gable = o.get("kind", "gable") == "gable"
        line = [(0, h), (w / 2, h + peak), (w, h)] if gable else [(0, h), (w, h)]
        _sheet(s, [[(0, -0.6), (w, -0.6)] + line[::-1], _ring(win)], 0, "wall")
        _opening(s, win, 0.15)
        _face(s, [(0, 0, -0.6), (0, 0, h), (0, back, h), (0, back, -0.6)], "wall")
        _face(s, [(w, 0, -0.6), (w, back, -0.6), (w, back, h), (w, 0, h)], "wall")
        k, z = 0.15, h - 0.15 * peak / (w / 2)
        if gable:
            for t in (0.0, 0.07):
                _face(s, [(-k, -k, z + t), (w / 2, -k, h + peak + t), (w / 2, back * 1.6, h + peak + t), (-k, back * 1.6, z + t)], roof)
                _face(s, [(w + k, -k, z + t), (w + k, back * 1.6, z + t), (w / 2, back * 1.6, h + peak + t), (w / 2, -k, h + peak + t)], roof)
        elif o.get("kind") == "shed":
            s.solid([(-k, -k, h), (w + k, -k, h), (w + k, back * 1.4, h + peak), (-k, back * 1.4, h + peak)], [(-k, -k, h + 0.08), (w + k, -k, h + 0.08), (w + k, back * 1.4, h + peak + 0.08), (-k, back * 1.4, h + peak + 0.08)], roof)
        else:
            tip = (w / 2, w / 2, h + peak)
            far = (w / 2, back * 1.6, h + peak)
            _face(s, [(-k, -k, h), (w + k, -k, h), tip], roof)
            _face(s, [(-k, -k, h), tip, far, (-k, back * 1.6, h)], roof)
            _face(s, [(w + k, -k, h), (w + k, back * 1.6, h), far, tip], roof)
            _face(s, [(-k, -k, h), (-k, back * 1.6, h), (w + k, back * 1.6, h), (w + k, -k, h)], roof)
            _spun(s, w / 2, w / 2, [(0.04, h + peak - 0.1), (0.07, h + peak + 0.3), (0, h + peak + 0.7)], 4, GILT, False)
        a = math.radians(o["dir"] + 90)
        c, n = math.cos(a), math.sin(a)
        s.verts[start:] = [(o["x"] + (x - w / 2) * c - y * n, o["y"] + (x - w / 2) * n + y * c, o["z"] + z) for x, y, z in s.verts[start:]]


@_g()
def nsw_stacks(s, at, turn=0.0):
    """Chimneys of cut stone: `at` lists [x, y, width of the base, depth, z0, top of the base, top]. A slim stack stands on
    the wide base and ends in a cross-shaped head."""
    for x, y, w, d, z0, zb, z1 in at:
        start = len(s.verts)
        _box(s, -w / 2, -d / 2, z0, w / 2, d / 2, zb, "wall", "bt")
        _box(s, -w / 2 - 0.12, -d / 2 - 0.12, zb, w / 2 + 0.12, d / 2 + 0.12, zb + 0.22, "wall")
        k, f = 0.36, zb + 0.22
        s.solid([(a * w * 0.42, b * d * 0.42, f - 0.01) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(a * k, b * k, f + 0.5) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "wall")
        _box(s, -k + 0.03, -k + 0.03, f + 0.49, k - 0.03, k - 0.03, z1 - 0.7, "wall", "bt")
        for a, b in ((0.62, 0.24), (0.24, 0.62)):
            _box(s, -a, -b, z1 - 0.7 + (0.006 if a > b else 0), a, b, z1 - 0.25 + (0.006 if a > b else 0), "wall")
        s.solid([(-0.3, -0.3, z1 - 0.26), (0.3, -0.3, z1 - 0.26), (0.3, 0.3, z1 - 0.26), (-0.3, 0.3, z1 - 0.26)], [(-0.1, -0.1, z1), (0.1, -0.1, z1), (0.1, 0.1, z1), (-0.1, 0.1, z1)], "wall")
        c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        s.verts[start:] = [(x + u * c - v * n, y + u * n + v * c, z) for u, v, z in s.verts[start:]]


@_g()
def nsw_chimneys(s, at, pots=True, turn=0.0):
    """Chimney stacks: `at` lists [x, y, width, depth, z0, z1]; `turn` lines them up with the roof."""
    for x, y, w, d, z0, z1 in at:
        start = len(s.verts)
        _box(s, -w / 2, -d / 2, z0, w / 2, d / 2, z1 - 0.3, "wall", "bt")
        _box(s, -w / 2 - 0.1, -d / 2 - 0.1, z1 - 0.3, w / 2 + 0.1, d / 2 + 0.1, z1, "wall")
        if z1 - z0 > 4:
            _box(s, -w / 2 - 0.08, -d / 2 - 0.08, z1 - 1.9, w / 2 + 0.08, d / 2 + 0.08, z1 - 1.65, "wall")
        if pots:
            n = max(1, round(max(w, d) / 0.6))
            for i in range(n):
                q = (i + 0.5) / n - 0.5
                px, py = (q * w, 0) if w >= d else (0, q * d)
                _spun(s, px, py, [(0.17, z1 - 0.01), (0.15, z1 + 0.25), (0.13, z1 + 1.7), (0.21, z1 + 1.75), (0.21, z1 + 2.1), (0.0, z1 + 2.2)], 6, "#b9bab6")
        c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        s.verts[start:] = [(x + u * c - v * n, y + u * n + v * c, z) for u, v, z in s.verts[start:]]


# ---------------------------------------------------------------- towers

@_g()
def nsw_tower(s, x, y, profile, sides=20, turn=0.0, windows=(), belts=(), friezes=(), crowns=(), floors=(), smooth=None):
    """A round or many-sided tower or a turret hanging on a wall: `profile` [[radius, z], ...] from the bottom up.

    `windows` lists {z, h, w, n (lights), angles (degrees) or count and first, r (radius of the shaft there)}; `belts` [z,
    height, out, r]; `friezes` [z, height, count, out, r] rows of little arches; `crowns` [r, z, wall, merlon, count,
    thick] battlements; `floors` [r, z] flat tops.
    """
    round_ = sides > 9 if smooth is None else smooth
    _spun(s, x, y, [tuple(p) for p in profile], sides, "wall", round_, math.radians(turn))
    flat = 1.0 if round_ else math.cos(math.pi / sides)
    for r, z in floors:
        _face(s, [(*p, z) for p in _ngon(x, y, r, sides, turn)], "wall")
    for z, h, out, r in belts:
        _spun(s, x, y, [(r - 0.02, z), (r + out, z), (r + out, z + h), (r - 0.02, z + h + out * 0.4)], sides, "wall", False, math.radians(turn))
    for z, h, count, out, r in friezes:
        ring = _ngon(x, y, r, count if round_ else sides, turn)
        for i, a, b in _segs(ring):
            _frieze(s, a, b, z, h, math.dist(a, b) if round_ else max(0.6, 2 * math.pi * r / count), out, "wall")
        m = count if round_ else sides
        _spun(s, x, y, [(r - 0.02, z + h), (r + out + 0.08, z + h), (r + out + 0.08, z + h + 0.22), (r - 0.02, z + h + 0.22)], m, "wall", False, math.radians(turn))
    for r, z, wall, merlon, count, thick in crowns:
        m = count if round_ else sides
        step = 2 * math.pi * r / count
        _crown(s, _ngon(x, y, r, m, turn), z, wall, merlon, step * 0.6, step * 0.4, thick, True, (), "wall")
    for o in windows:
        angles = o.get("angles") or [o.get("first", 0) + 360 * i / o["count"] for i in range(o["count"])]
        for a in angles:
            start = len(s.verts)
            _applied(s, dict(o, at=0.0))
            c, n = math.cos(math.radians(a + 90)), math.sin(math.radians(a + 90))
            r = _radius(profile, o["z"] if o["z"] > profile[0][1] else profile[0][1], o.get("r")) * flat
            ux, uy = math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r
            s.verts[start:] = [(x + ux + u * c - (v + 0.0) * n, y + uy + u * n + v * c, z) for u, v, z in s.verts[start:]]


def _radius(profile, z, given=None):
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        if z0 <= z <= z1 and z1 > z0:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return given or profile[-1][0]


def _applied(s, o):
    """A window set on a round wall: a frame standing out a hand's breadth, the glass just proud of the wall's curve."""
    ring, fw, fd = _ring(o), o.get("frame", [0.14, 0.1])[0], o.get("frame", [0.14, 0.12])[1] + 0.04
    trim = o.get("trim", "wall")
    n = o.get("n", 1)
    big = _ring(o, fw)
    low = o["z"] - fw
    big = [(big[0][0], low)] + big[1:-1] + [(big[-1][0], low)] if o.get("top") != "circle" else big
    _sheet(s, [big, ring], -fd, trim)
    _edge(s, big, -fd, 0.25, trim)
    _edge(s, ring, -fd, 0.0, trim)
    _sheet(s, [ring], -0.05, o.get("glass", GLASS))
    spring, g, w = o["z"] + o["h"] - _rise(o), o.get("gap", 0.24), o["w"]
    x0 = o["at"] - _span(o) / 2
    for i in range(1, n):
        _spun(s, x0 + i * (w + g) - g / 2, -fd * 0.4, [(g * 0.34, o["z"]), (g * 0.3, spring - 0.2), (g * 0.55, spring)], 6, trim)


@_g()
def nsw_machicolation(s, path, z, height, counts, out, leg=0.55, spring=0.55, closed=True, skip=(), slab=0.4, lip=0.12, round_=False):
    """Tall pointed arches on brackets that lean out from a wall and carry an overhanging top. `counts` arches for each
    side in turn; `leg` the brackets' width, `spring` where the arches begin (share of the height); `slab` the course above;
    `round_` draws half-round arches instead of pointed ones."""
    grown = _offset(path, out, closed)
    for i, a, b in _segs(path, closed):
        if i in skip:
            continue
        n, start = counts[i % len(counts)], len(s.verts)
        A, C = grown[i], grown[(i + 1) % len(path)]
        length, knee, line = math.dist(A, C), z + height * spring, []
        w = (length - leg) / n - leg
        for k in range(n):
            x = leg + k * (w + leg)
            line += [(x - leg, z), (x - 0.02, z), (x, knee)] if k == 0 else [(x - leg * 0.98, z), (x - 0.02, z), (x, knee)]
            rise = z + height * 0.93 - knee
            bow = [((1 - math.cos(math.pi * i / 10)) / 2, math.sin(math.pi * i / 10)) for i in range(1, 10)] if round_ else ((0.08, 0.36), (0.22, 0.68), (0.5, 1.0), (0.78, 0.68), (0.92, 0.36))
            line += [(x + w * t, knee + rise * q) for t, q in bow]
            line += [(x + w, knee)]
        line += [(length - leg + 0.02, z), (length, z)]
        outline = line + [(length, knee), (length, z + height), (0, z + height), (0, knee)]
        _sheet(s, [outline], 0, "wall")
        _edge(s, line, 0, out + 0.05, "wall", False)
        s.verts[start:] = [(x, y if y > 1e-6 else out * (1 - min(1.0, (v - z) / (knee - z))), v) for x, y, v in s.verts[start:]]
        _place(s, start, A, C)
    nsw_belts_draw(s, path, z + height, slab, out + lip, closed, skip, None)


@_g()
def nsw_panels(s, path, items, closed=False):
    """Flat fields of color or stone laid on a wall: `items` lists {side, u0, u1, z0, z1, color, out, arch (round top)}."""
    runs = _segs(path, closed)
    for o in items:
        i, a, b = runs[o.get("side", 0)]
        start, d = len(s.verts), o.get("out", 0.03)
        x0, x1, z0, z1 = o["u0"], o["u1"], o["z0"], o["z1"]
        ring = [(x0, z0), (x1, z0)] + ([(x1, z1), (x0, z1)] if not o.get("arch") else
                                       [((x0 + x1) / 2 + (x1 - x0) / 2 * math.cos(math.pi * k / 10), z1 - (x1 - x0) / 2 + (x1 - x0) / 2 * math.sin(math.pi * k / 10)) for k in range(11)])
        _sheet(s, [ring], -d, o.get("color", "wall"))
        _edge(s, ring, -d, 0.01, o.get("color", "wall"))
        _place(s, start, a, b)


@_g()
def nsw_posts(s, at):
    """Square posts with round tops on parapets and gable corners: `at` lists [x, y, z, size, height]."""
    for x, y, z, w, h in at:
        k = w / 2
        ring = [(-k, 0), (k, 0)] + [(k * math.cos(math.pi * i / 6), h - k + k * math.sin(math.pi * i / 6)) for i in range(7)]
        a = len(s.verts)
        s.prism([(x + u, z + v) for u, v in ring], y - k, y + k, "wall")


@_g()
def nsw_retaining_wall(s, path, tops, feet, step=4.0, batter=0.08, thick=0.6, rib=0.9, proud=0.45):
    """A tall leaning retaining wall whose top follows a rising road, with buttress strips. The outside is on the right."""
    outer = [_offset([tuple(p) for p in path], batter * (t - f), False)[i] for i, (t, f) in enumerate(zip(tops, feet))]
    inner = _offset([tuple(p) for p in path], -thick, False)
    for i in range(len(path) - 1):
        a, b = path[i], path[i + 1]
        _face(s, [(*outer[i], feet[i]), (*outer[i + 1], feet[i + 1]), (*b, tops[i + 1]), (*a, tops[i])], "wall")
        _face(s, [(*a, tops[i]), (*b, tops[i + 1]), (*inner[i + 1], tops[i + 1]), (*inner[i], tops[i])], "wall")
        _face(s, [(*inner[i + 1], tops[i + 1] - 3), (*inner[i], tops[i] - 3), (*inner[i], tops[i]), (*inner[i + 1], tops[i + 1])], "wall")
        n, d = max(1, round(math.dist(a, b) / step)), _dir(a, b)
        for k in range(n):
            t = (k + 0.5) / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            zt, zf = tops[i] + (tops[i + 1] - tops[i]) * t - 1.2, feet[i] + (feet[i + 1] - feet[i]) * t
            start = len(s.verts)
            lean = batter * (zt - zf)
            s.solid([(-rib / 2, 0.3 - lean, zf), (rib / 2, 0.3 - lean, zf), (rib / 2, -proud - lean, zf), (-rib / 2, -proud - lean, zf)],
                    [(-rib / 2, 0.3, zt), (rib / 2, 0.3, zt), (rib / 2, -proud, zt - 0.4), (-rib / 2, -proud, zt - 0.4)], "wall")
            s.verts[start:] = [(x + u * d[0] - v * d[1], y + u * d[1] + v * d[0], z) for u, v, z in s.verts[start:]]


@_g("paving")
def nsw_bands(s, path, wide, z, thick=0.1, closed=True):
    """A flat band laid in the paving along a line."""
    inner = _offset(path, -wide)
    for i, a, b in _segs(path, closed):
        c, d = inner[(i + 1) % len(path)], inner[i]
        ring = [a, b, c, d]
        s.solid([(*q, z - thick) for q in ring], [(*q, z) for q in ring], "paving")


@_g()
def nsw_figures(s, at):
    """Plain stand-ins for the figures on the gables: `at` lists {x, y, z, h, dir, kind "lion", "knight" or "robed"}."""
    for o in at:
        start, h = len(s.verts), o["h"]
        _box(s, -0.5, -0.5, 0, 0.5, 0.5, h * 0.16, "wall")
        if o["kind"] == "lion":  # seated, looking along +x
            _spun(s, -0.12, 0, [(0.42, h * 0.16), (0.44, h * 0.35), (0.3, h * 0.62), (0.2, h * 0.74)], 8)
            _spun(s, 0.1, 0, [(0.1, h * 0.6), (0.34, h * 0.68), (0.36, h * 0.8), (0.24, h * 0.95), (0.0, h)], 8)
            for y in (-0.2, 0.2):
                _spun(s, 0.3, y, [(0.12, h * 0.16), (0.1, h * 0.4), (0.16, h * 0.6)], 5)
            _box(s, 0.35, -0.12, h * 0.7, 0.58, 0.12, h * 0.82, "wall")
        else:
            _spun(s, 0, 0, [(0.34, h * 0.16), (0.24, h * 0.4), (0.3, h * 0.62), (0.32, h * 0.74), (0.12, h * 0.8), (0.17, h * 0.86), (0.15, h * 0.95), (0.0, h)], 8)
            if o["kind"] == "knight":
                s.rod((0.2, 0.42, h * 0.16), (0.2, 0.42, h * 1.25), 0.04, "wall", sides=4)
                _box(s, 0.1, -0.5, h * 0.35, 0.2, -0.05, h * 0.66, "wall")
        c, n = math.cos(math.radians(o["dir"])), math.sin(math.radians(o["dir"]))
        s.verts[start:] = [(o["x"] + x * c - y * n, o["y"] + x * n + y * c, o["z"] + z) for x, y, z in s.verts[start:]]


# ---------------------------------------------------------------- floors, stairs, building works

@_g("paving", "wall")
def nsw_deck(s, plan, z, thick=0.4, soffit=True, mat="paving"):
    """A flat floor or courtyard over a plan."""
    s.solid([(*p, z - thick) for p in plan], [(*p, z) for p in plan], mat)


@_g("paving", "wall")
def nsw_steps(s, a, b, width, z0, z1, count=None, foot=None, cheeks=0.0, cheek_h=0.9):
    """A straight flight from a (at z0) up to b (at z1), `width` wide, solid down to `foot`; `cheeks` thick side walls."""
    start, length = len(s.verts), math.dist(a, b)
    n = count or max(1, round((z1 - z0) / 0.17))
    low = (z0 if foot is None else foot)
    line = [(0, low)]
    for i in range(n):
        z = z0 + (z1 - z0) * (i + 1) / n
        line += [(length * i / n, z), (length * (i + 1) / n, z)]
    line += [(length, low)]
    _sheet(s, [line], -width / 2, "paving")
    _sheet(s, [line], width / 2, "paving")
    _edge(s, line, -width / 2, width / 2, "paving", True, (len(line) - 1,))
    if cheeks:
        for y in (-width / 2 - cheeks, width / 2 + 0.006):
            s.prism([(-0.2, low), (length, low), (length, z1 + cheek_h), (-0.2, z0 + cheek_h)], y, y + cheeks - 0.006, "wall")
    _place(s, start, a, b)


@_g("wood")
def nsw_scaffold(s, path, z0, z1, out=0.5, wide=1.4, bay=3.2, lift=2.6, closed=True, skip=(), ramps=True, dense=False):
    """Timber scaffolding of poles, rails and boards along the outside of a wall that is going up."""
    n = max(1, round((z1 - z0) / lift))
    for i, a, b in _segs(path, closed):
        if i in skip:
            continue
        start, length = len(s.verts), math.dist(a, b)
        m = max(1, round(length / bay))
        for y in (-out, -out - wide):
            for k in range(m + 1):
                x = length * k / m
                _spun(s, x, y, [(0.13, z0), (0.11, z1 + 1.0)], 4, "wood", False)
        for j in range(1, n + 1):
            z = z0 + (z1 - z0) * j / n
            _box(s, 0, -out - wide - 0.1, z - 0.07, length, -out + 0.1, z, "#8a7350")
            _box(s, 0, -out - wide - 0.14, z + 0.9, length, -out - wide - 0.06, z + 1.0, "wood")
        if ramps:
            for j in range(n):
                za, zb = z0 + (z1 - z0) * j / n, z0 + (z1 - z0) * (j + 1) / n
                for k in range(m) if dense else [(j * 2 + i) % m]:
                    xa, xb = length * k / m, length * (k + 1) / m
                    if (j + k) % 2:
                        xa, xb = xb, xa
                    s.rod((xa, -out - wide - 0.1, za), (xb, -out - wide - 0.1, zb), 0.09, "wood", sides=4)
        _place(s, start, a, b)


@_g()
def nsw_blocks(s, boxes, tone=None):
    """Plain boxes [x0, y0, z0, x1, y1, z1, optional color]: piers, plinths, benches, posts."""
    for b in boxes:
        _box(s, *b[:6], b[6] if len(b) > 6 else tone or "wall")


@_g()
def nsw_arcade(s, a, b, z, count, height, pier=0.5, thick=0.6, top=None, columns=True, sides=8, soffit=True, tone=None, shaft=TRIM, z_foot=None, rail=0.0):
    """An open row of round arches on columns or piers between a and b: galleries, balconies, cloister walks.
    `height` is to the arches' tops, `top` the flat top of the wall above; `rail` a parapet between the columns."""
    start, length = len(s.verts), math.dist(a, b)
    w = (length - pier) / count - pier
    spring, top, m = z + height - w / 2, top or z + height + 0.4, tone or "wall"
    line = [(0, spring)]
    for i in range(count):
        x0 = pier + i * (w + pier)
        line += [(x0 + w / 2 * (1 - math.cos(math.pi * k / 8)), spring + w / 2 * math.sin(math.pi * k / 8)) for k in range(9)]
    line += [(length, spring)]
    outline = line + [(length, top), (0, top)]
    _sheet(s, [outline], 0, m)
    _sheet(s, [outline], thick, m)
    _edge(s, outline, 0, thick, m)
    for i in range(count + 1):
        x = pier / 2 + i * (w + pier)
        if columns and 0 < i < count:
            r = pier * 0.36
            _spun(s, x, thick / 2, [(r * 1.5, z), (r * 1.5, z + 0.15), (r * 1.05, z + 0.25), (r, spring - 0.4), (r * 1.6, spring - 0.08)], sides, shaft)
            _box(s, x - pier / 2 - 0.02, 0.02, spring - 0.09, x + pier / 2 + 0.02, thick - 0.02, spring + 0.008, shaft)
        else:
            _box(s, x - pier / 2, 0.0, z, x + pier / 2, thick, spring + 0.002, m, "t")
    if rail:
        for i in range(count):
            x0 = pier + i * (w + pier)
            _box(s, x0 - 0.05, thick * 0.25, z, x0 + w + 0.05, thick * 0.6, z + rail, m)
    _place(s, start, a, b)


# ---------------------------------------------------------------- the building site

@_g("wood")
def nsw_trestle(s, plan, z, feet, bay=4.0, braces=True, rail=0.0, thick=0.3):
    """A timber platform or bridge on tall braced posts: `plan` [x0, y0, x1, y1], deck at z, `feet` the height of the
    posts' feet at the x0 and the x1 end."""
    x0, y0, x1, y1 = plan
    _box(s, x0, y0, z - thick, x1, y1, z, "wood")
    nx, ny = max(1, round((x1 - x0) / bay)), max(1, round((y1 - y0) / bay))
    xs, ys = [x0 + 0.15 + (x1 - x0 - 0.3) * i / nx for i in range(nx + 1)], [y0 + 0.15 + (y1 - y0 - 0.3) * j / ny for j in range(ny + 1)]
    foot = [feet[0] + (feet[1] - feet[0]) * i / nx for i in range(nx + 1)]
    for i, x in enumerate(xs):
        for y in ys:
            _spun(s, x, y, [(0.15, foot[i]), (0.13, z - thick + 0.02)], 4, "wood", False)
    if braces:
        top = z - thick - 0.1
        for y in (ys[0], ys[-1]):
            for i in range(nx):
                k = max(1, round((top - max(foot[i], foot[i + 1])) / 4.5))
                for j in range(k):
                    a, b = max(foot[i], foot[i + 1]) + (top - max(foot[i], foot[i + 1])) * j / k, max(foot[i], foot[i + 1]) + (top - max(foot[i], foot[i + 1])) * (j + 1) / k
                    s.rod((xs[i], y, a), (xs[i + 1], y, b), 0.08, "wood", sides=4)
                    s.rod((xs[i + 1], y, a), (xs[i], y, b), 0.08, "wood", sides=4)
                    s.rod((xs[i], y, a), (xs[i + 1], y, a), 0.09, "wood", sides=4)
        for i, x in ((0, xs[0]), (nx, xs[-1])):
            for j in range(ny):
                s.rod((x, ys[j], foot[i]), (x, ys[j + 1], top), 0.08, "wood", sides=4)
                s.rod((x, ys[j + 1], foot[i]), (x, ys[j], top), 0.08, "wood", sides=4)
    if rail:
        for y in (y0 + 0.1, y1 - 0.1):
            s.rod((x0, y, z + rail), (x1, y, z + rail), 0.06, "wood", sides=4)
            for x in xs:
                _spun(s, x, y, [(0.06, z), (0.06, z + rail)], 4, "wood", False)


@_g("wood")
def nsw_sheds(s, at, roof="#6d665c"):
    """Long timber sheds and huts with pitched roofs: `at` lists [x0, y0, x1, y1, z0, eave, ridge]; the ridge runs the long way."""
    for x0, y0, x1, y1, z0, e, r in at:
        start, turn = len(s.verts), (y1 - y0) > (x1 - x0)
        l, w = (y1 - y0, x1 - x0) if turn else (x1 - x0, y1 - y0)
        s.solid([(0, 0, z0), (0, w, z0), (0, w, e), (0, w / 2, r), (0, 0, e)], [(l, 0, z0), (l, w, z0), (l, w, e), (l, w / 2, r), (l, 0, e)][:5], "wood")
        k = 0.4
        drop = (r - e) / (w / 2) * k
        for a, b in ((-k, w / 2), (w + k, w / 2)):
            s.solid([(-k, a, e - drop + 0.02), (l + k, a, e - drop + 0.02), (l + k, b, r + 0.02), (-k, b, r + 0.02)], [(-k, a, e - drop + 0.1), (l + k, a, e - drop + 0.1), (l + k, b, r + 0.1), (-k, b, r + 0.1)], roof)
        s.verts[start:] = [((x1 - y, y0 + x, z) if turn else (x0 + x, y0 + y, z)) for x, y, z in s.verts[start:]]


# ---------------------------------------------------------------- the two halls

def _poly(s, pts, mat):
    """A face without its doubled corners."""
    out = [p for i, p in enumerate(pts) if math.dist(p, pts[i - 1]) > 1e-4]
    if len(out) > 2:
        _face(s, out, mat)


@_g()
def nsw_hall_arcade(s, a, b, spring, widths, pier, top, thick=0.5, ring=None, ring_w=0.2, feet=None, jamb=None, tone=None):
    """The wall above a row of columns: round arches of the given widths, `pier` apart, all springing at one height. The
    columns are a part of their own. `ring` paints a band round each arch, `feet` runs both ends down to that height (`jamb` wide),
    `top` is a height or an outline [[along, z], ...]."""
    start, length = len(s.verts), math.dist(a, b)
    end = (length - sum(widths) - pier * (len(widths) - 1)) / 2
    line, x, arches = [(0, spring)] if feet is None else [(0, feet), (jamb or end, feet), (jamb or end, spring)], end, []
    for w in widths:
        line += [(x + w / 2 * (1 - math.cos(math.pi * k / 10)), spring + w / 2 * math.sin(math.pi * k / 10)) for k in range(11)]
        arches.append((x + w / 2, w / 2))
        x += w + pier
    crest = [(length, top), (0, top)] if isinstance(top, (int, float)) else [tuple(p) for p in top][::-1]
    outline = line + ([(length, spring)] if feet is None else [(length - (jamb or end), spring), (length - (jamb or end), feet), (length, feet)]) + crest
    _sheet(s, [outline], 0, tone or "wall")
    _sheet(s, [outline], thick, tone or "wall")
    _edge(s, outline, 0, thick, "wall")
    if ring:
        for c, r in arches:
            q = min(ring_w, pier / 2 - 0.01)
            big = [(c - (r + q) * math.cos(math.pi * k / 12), spring + (r + q) * math.sin(math.pi * k / 12)) for k in range(13)]
            small = [(c - (r + 0.01) * math.cos(math.pi * k / 12), spring + (r + 0.01) * math.sin(math.pi * k / 12)) for k in range(13)]
            for y in (-0.012, thick + 0.012):
                _sheet(s, [big + small[::-1]], y, ring)
    _place(s, start, a, b)


@_g()
def nsw_columns(s, at, z, h, r=0.22, cap=GILT, base="#25211f", sides=12, plinth=0.0):
    """Polished columns with a carved capital (a plain bell and block) and a dark base: `at` lists [x, y]."""
    for x, y in at:
        k = r * 1.75
        if plinth:
            _box(s, x - k, y - k, z, x + k, y + k, z + plinth, base, "b")
        f = z + plinth
        _spun(s, x, y, [(r * 1.6, f), (r * 1.65, f + 0.1), (r * 1.25, f + 0.17), (r * 1.4, f + 0.24), (r * 1.05, f + 0.3)], sides, base)
        _spun(s, x, y, [(r * 1.04, f + 0.3), (r * 0.9, z + h - 0.55)], sides, "wall")
        _spun(s, x, y, [(r * 0.98, z + h - 0.55), (r * 1.05, z + h - 0.4), (r * 1.6, z + h - 0.12)], 8, cap)
        _box(s, x - k, y - k, z + h - 0.12, x + k, y + k, z + h - 0.006, cap)


@_g()
def nsw_hall_rail(s, a, b, z, h, n, thick=0.3, red="#8a2f2a", white="#ddd6c6"):
    """A gallery parapet of white panels with a red lozenge in each."""
    start, length = len(s.verts), math.dist(a, b)
    _box(s, 0, 0, z, length, thick, z + h, "wall", "b")
    w = length / n
    for i in range(n):
        x0, x1, c, m = w * i + 0.18, w * (i + 1) - 0.18, w * (i + 0.5), z + h / 2
        for y, f in ((-0.012, -0.008), (thick + 0.012, 0.008)):
            _face(s, [(x0, y, z + 0.18), (x1, y, z + 0.18), (x1, y, z + h - 0.18), (x0, y, z + h - 0.18)], red)
            _face(s, [(x0 + 0.08, y + f, m), (c, y + f, z + 0.24), (x1 - 0.08, y + f, m), (c, y + f, z + h - 0.24)], white)
    _place(s, start, a, b)


@_g()
def nsw_dome(s, x, y, half, spring, ring, crown, strips=(), star=GILT, stars=(8, 14, 20, 24)):
    """A flat dome over a square on four pendentives, with gilt stars and a sun, and vaulted strips before and behind
    ([[y0, y1], ...]). `half` is half the square's side; the arches over its sides rise from `spring` to `ring`."""
    big, squash = half * math.sqrt(2), (ring - spring) / half
    band = "+#b79a58"
    lift = lambda r: spring + squash * math.sqrt(max(0.0, big * big - r * r))
    n = 12
    for q in range(4):
        for i in range(n):
            t0, t1 = math.pi / 2 * (q + i / n), math.pi / 2 * (q + (i + 1) / n)
            for j in range(3):
                pts = []
                for t, f in ((t0, j / 3), (t0, (j + 1) / 3), (t1, (j + 1) / 3), (t1, j / 3)):
                    edge = half / max(abs(math.cos(t)), abs(math.sin(t)))
                    r = edge + (half - edge) * f
                    pts.append((x + r * math.cos(t), y + r * math.sin(t), lift(r)))
                _poly(s, pts, band)
    _spun(s, x, y, [(half + 0.02, ring - 0.02), (half - 0.12, ring - 0.02), (half - 0.12, ring + 0.2), (half + 0.02, ring + 0.2)], 48, star, False)
    rise = crown - ring - 0.1
    cap = lambda r: ring + 0.1 + rise * (1 - (r / half) ** 2)
    _spun(s, x, y, [(half * k, cap(half * k)) for k in (1.0, 0.85, 0.7, 0.5, 0.3, 0.12, 0.004)], 48)
    for k, count in enumerate(stars):
        r = half * (0.3 + 0.6 * k / max(1, len(stars) - 1))
        for i in range(count):
            t = 2 * math.pi * (i + 0.5 * (k % 2)) / count
            cx, cy, pts = x + r * math.cos(t), y + r * math.sin(t), []
            for m in range(10):
                g, a = (0.13 if m % 2 == 0 else 0.055), math.pi * m / 5 + t
                px, py = cx + g * math.cos(a), cy + g * math.sin(a)
                pts.append((px, py, cap(math.dist((px, py), (x, y))) - 0.03))
            _face(s, pts, star)
    rays = [(x + (0.75 if m % 2 == 0 else 0.4) * math.cos(math.pi * m / 12), y + (0.75 if m % 2 == 0 else 0.4) * math.sin(math.pi * m / 12), crown - 0.1) for m in range(24)]
    _face(s, rays, star)
    arc = [(x - half * math.cos(math.pi * i / 16), spring + squash * half * math.sin(math.pi * i / 16)) for i in range(17)]
    for y0, y1 in strips:
        for p, q in zip(arc, arc[1:]):
            _face(s, [(p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1, q[1]), (p[0], y1, p[1])], band)


@_g()
def nsw_apse(s, x, y, r, y0, z0, spring, dado, half, arch, dado_tone="+#8d8a78"):
    """A half-round apse seen from inside: patterned wall below, gold above, a half dome, and the wall round its opening.
    `y0` is where the room ends, `half` half the room's width, `arch` [spring, crown] of the room's own vault there."""
    n = 16
    line = [(x + r, y0)] + [(x + r * math.cos(math.pi * i / n), y + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(x - r, y0)]
    for a, b in zip(line, line[1:]):
        _face(s, [(*a, z0), (*b, z0), (*b, dado), (*a, dado)], dado_tone)
        _face(s, [(*a, dado), (*b, dado), (*b, spring), (*a, spring)], "wall")
    for z, h in ((dado - 0.02, 0.2), (spring - 0.1, 0.16)):
        c = [(x + (p[0] - x) * (1 - 0.08 / r), p[1] - (0.08 if p[1] > y + 0.1 else 0)) for p in line]
        for a, b in zip(c, c[1:]):
            _face(s, [(*a, z), (*b, z), (*b, z + h), (*a, z + h)], "#8a2f2a")
        for (a, b), (p, q) in zip(zip(c, c[1:]), zip(line, line[1:])):
            _face(s, [(*a, z + h), (*b, z + h), (*q, z + h), (*p, z + h)], "#8a2f2a")
            _face(s, [(*a, z), (*p, z), (*q, z), (*b, z)], "#8a2f2a")
    m = 7
    pt = lambda i, j: (x + r * math.cos(math.pi * i / n) * math.cos(math.pi / 2 * j / m), y + r * math.sin(math.pi * i / n) * math.cos(math.pi / 2 * j / m), spring + r * math.sin(math.pi / 2 * j / m))
    for i in range(n):
        for j in range(m):
            _poly(s, [pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)], "wall")
    bow = [(x - r * math.cos(math.pi * i / 14), spring + r * math.sin(math.pi * i / 14)) for i in range(15)]
    for p, q in zip(bow, bow[1:]):
        _face(s, [(p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y, q[1]), (p[0], y, p[1])], "+#b79a58")
    top = [(x - half * math.cos(math.pi * i / 16), arch[0] + (arch[1] - arch[0]) * math.sin(math.pi * i / 16)) for i in range(17)]
    _sheet(s, [[(x - half, z0), *top, (x + half, z0), (x + r, z0)] + bow[::-1] + [(x - r, z0)]], y0, "wall")


@_g("paving")
def nsw_mosaic(s, x, y, z, rings, sides=40):
    """Rings of colored stone laid in a floor: `rings` lists [outer radius, inner radius, color]."""
    for r1, r0, tone in rings:
        a, b = _ngon(x, y, r1, sides), _ngon(x, y, r0, sides)
        for i in range(sides):
            j = (i + 1) % sides
            _face(s, [(*a[i], z), (*a[j], z), (*b[j], z), (*b[i], z)], tone or "paving")


@_g("paving")
def nsw_apse_floor(s, x, y, r, y0, y1, step_half, z, low):
    """The raised floor of the apse, with the steps' bay cut out of its front."""
    ring = [(x + step_half, y0 + 0.01), (x + r - 0.01, y0 + 0.01)] + [(x + (r - 0.01) * math.cos(math.pi * i / 16), y + (r - 0.01) * math.sin(math.pi * i / 16)) for i in range(17)] + [(x - r + 0.01, y0 + 0.01), (x - step_half, y0 + 0.01), (x - step_half, y1), (x + step_half, y1)]
    _sheet_flat(s, ring, z, "paving")
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if a[1] <= y1 + 0.01 and b[1] <= y1 + 0.01:
            _face(s, [(*a, low), (*b, low), (*b, z), (*a, z)], "paving")


def _sheet_flat(s, ring, z, mat):
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    a = len(s.verts)
    s.verts += [(*p, z) for p in ring]
    for t in tessellate_polygon([[Vector((p[0], p[1], 0)) for p in ring]]):
        s.faces.append(tuple(a + i for i in t))
        s.mats.append(mat)


@_g("paving")
def nsw_stair_rail(s, at, foot, head, z0, z1, n=7, h=1.0):
    """White marble rails beside the apse steps: sloping, on little columns with arches, a square post at each end.
    `at` lists the middles across, `foot` and `head` the places along y."""
    for x in at:
        w = 0.17
        for y, z, low in ((foot, z0, z0 - 0.01), (head, z1, z1 - 0.01)):
            _box(s, x - 0.27, y - 0.27, low, x + 0.27, y + 0.27, z + h + 0.12, "paving", "b")
            _box(s, x - 0.33, y - 0.33, z + h + 0.12, x + 0.33, y + 0.33, z + h + 0.24, "paving")
        slope = lambda y: z0 + (z1 - z0) * (y - foot) / (head - foot)
        a, b = foot + 0.27, head - 0.27
        for u0, u1 in ((0.02, 0.16), (h - 0.3, h)):
            s.solid([(x - w, a, slope(a) + u0), (x + w, a, slope(a) + u0), (x + w, b, slope(b) + u0), (x - w, b, slope(b) + u0)],
                    [(x - w, a, slope(a) + u1), (x + w, a, slope(a) + u1), (x + w, b, slope(b) + u1), (x - w, b, slope(b) + u1)], "paving")
        for i in range(n):
            y = a + (b - a) * (i + 0.5) / n
            _spun(s, x, y, [(0.09, slope(y) + 0.1), (0.06, slope(y) + 0.3), (0.06, slope(y) + 0.55), (0.12, slope(y) + h - 0.27)], 6, "paving")


@_g("metal")
def nsw_wheel_lights(s, at, r=1.2, tiers=2, gap=0.75, hang=2.0, candles=24, flame="~#ffdf9a"):
    """Gilt wheel chandeliers: `at` lists [x, y, z of the lowest wheel]; each tier is smaller than the one below."""
    for x, y, z in at:
        for t in range(tiers):
            q, h = r * (1 - 0.32 * t), z + gap * t
            for r0, r1 in ((q, q - 0.04),):
                _spun(s, x, y, [(r0, h), (r0 + 0.03, h + 0.05), (r0, h + 0.28), (r1, h + 0.28), (r1, h), (r0, h)], 24, "metal", False)
            for i in range(4):
                a = math.pi * i / 4
                s.rod((x - q * math.cos(a), y - q * math.sin(a), h + 0.1), (x + q * math.cos(a), y + q * math.sin(a), h + 0.1), 0.025, "metal", sides=4)
            n = max(6, round(candles * (1 - 0.32 * t)))
            for i in range(n):
                a = 2 * math.pi * i / n
                cx, cy = x + (q + 0.06) * math.cos(a), y + (q + 0.06) * math.sin(a)
                _spun(s, cx, cy, [(0.07, h + 0.2), (0.07, h + 0.25), (0.02, h + 0.25), (0.02, h + 0.52)], 4, "#e9e2cf", False)
                _spun(s, cx, cy, [(0.018, h + 0.53), (0.026, h + 0.57), (0.0, h + 0.64)], 4, flame, False)
        top = z + gap * (tiers - 1)
        for i in range(6):
            a = math.pi * i / 3
            q = r * (1 - 0.32 * (tiers - 1))
            s.rod((x + r * math.cos(a), y + r * math.sin(a), z + 0.28), (x + q * math.cos(a), y + q * math.sin(a), top + 0.02), 0.015, "metal", sides=3)
            s.rod((x + q * math.cos(a), y + q * math.sin(a), top + 0.28), (x, y, top + hang * 0.55), 0.015, "metal", sides=3)
        s.rod((x, y, top + hang * 0.5), (x, y, top + hang), 0.03, "metal", sides=5)


@_g("metal")
def nsw_candle_stands(s, at, h=2.4, arms=8, flame="~#ffdf9a"):
    """Tall gilt standing candelabra: `at` lists [x, y, z]."""
    for x, y, z in at:
        _spun(s, x, y, [(0.38, z), (0.38, z + 0.06), (0.12, z + 0.3), (0.06, z + 0.5), (0.05, z + h * 0.45), (0.09, z + h * 0.48), (0.045, z + h * 0.52), (0.05, z + h * 0.72), (0.14, z + h * 0.76), (0.04, z + h * 0.8), (0.04, z + h * 0.9)], 8, "metal")
        for i in range(arms):
            a = 2 * math.pi * i / arms
            r, k = (0.42, 0.78) if i % 2 else (0.26, 0.86)
            cx, cy = x + r * math.cos(a), y + r * math.sin(a)
            s.rod((x, y, z + h * (k - 0.03)), (cx, cy, z + h * k), 0.02, "metal", sides=4)
            _spun(s, cx, cy, [(0.06, z + h * k), (0.02, z + h * k + 0.03), (0.02, z + h * k + 0.3)], 4, "#e9e2cf", False)
            _spun(s, cx, cy, [(0.016, z + h * k + 0.31), (0.024, z + h * k + 0.35), (0.0, z + h * k + 0.42)], 4, flame, False)


@_g("wood")
def nsw_timber_ceiling(s, x0, x1, line, bay=2.7, rows=(3, 2, 3), console=0.9):
    """A sloping coffered timber ceiling: `line` [[y, z], ...] is its outline across the hall, `bay` the distance between
    the trusses; `rows` coffers on each slope. Each truss stands on carved and gilt consoles."""
    dark, light = "+#432813", "+#7a5230"
    for (a, b), k in zip(zip(line, line[1:]), rows):
        _face(s, [(x0, *a), (x1, *a), (x1, *b), (x0, *b)], "wood")
        d = _dir(a, b)
        out = (d[1], -d[0])  # down into the hall
        n = max(1, round((x1 - x0) / bay))
        def bar(p, q, u0, u1, deep, tone):  # a bar along the slope from share p to q, between x u0 and u1
            f = lambda t, o: (a[0] + (b[0] - a[0]) * t + out[0] * o, a[1] + (b[1] - a[1]) * t + out[1] * o)
            s.solid([(u0, *f(p, deep)), (u1, *f(p, deep)), (u1, *f(q, deep)), (u0, *f(q, deep))], [(u0, *f(p, -0.02)), (u1, *f(p, -0.02)), (u1, *f(q, -0.02)), (u0, *f(q, -0.02))], tone)
        long = math.dist(a, b)
        for i in range(n + 1):
            c = min(max(x0 + (x1 - x0) * i / n, x0 + 0.14), x1 - 0.14)
            bar(0.0, 1.0, c - 0.13, c + 0.13, 0.26, dark)
            if i < n:
                m = c + (x1 - x0) / n / 2
                bar(0.0, 1.0, m - 0.06, m + 0.06, 0.13, dark)
        for j in range(k + 1):
            t = min(max(j / k, 0.07 / long), 1 - 0.07 / long)
            bar(t - 0.07 / long, t + 0.07 / long, x0, x1, 0.17, dark)
        for i in range(2 * n):
            for j in range(k):
                u, v = x0 + (x1 - x0) * (i + 0.5) / (2 * n), (j + 0.5) / k
                f = lambda t, o: (a[0] + (b[0] - a[0]) * t + out[0] * o, a[1] + (b[1] - a[1]) * t + out[1] * o)
                g, h = 0.32, 0.24 / long
                _face(s, [(u - g, *f(v, 0.02)), (u, *f(v - h, 0.02)), (u + g, *f(v, 0.02)), (u, *f(v + h, 0.02))], light)
    if console:
        n = max(1, round((x1 - x0) / bay))
        for i in range(n + 1):
            c = min(max(x0 + (x1 - x0) * i / n, x0 + 0.16), x1 - 0.16)
            for (y, z), g in ((line[0], 1), (line[-1], -1)):
                for k, (reach, low, high) in enumerate(((0.35, 1.5, 1.06), (0.65, 1.05, 0.56), (console, 0.55, -0.05))):
                    a, b = sorted((y - g * 0.02, y + g * reach))
                    _box(s, c - 0.158, a, z - low, c + 0.158, b, z - high, dark if k != 1 else GILT)


@_g("wood")
def nsw_benches(s, at, seat="#a2432c"):
    """Carved benches with red cushions: `at` lists [x, y, z, length, way it faces +1 or -1]."""
    for x, y, z, l, f in at:
        a, b = sorted((y, y + f * 0.12))
        _box(s, x - l / 2, a, z + 0.02, x + l / 2, b, z + 1.15, "wood")
        a, b = sorted((y + f * 0.126, y + f * 0.62))
        _box(s, x - l / 2, a, z + 0.3, x + l / 2, b, z + 0.42, "wood")
        _box(s, x - l / 2 + 0.05, a + 0.03, z + 0.426, x + l / 2 - 0.05, b - 0.035, z + 0.52, seat)
        a, b = sorted((y + f * 0.127, y + f * 0.18))
        _box(s, x - l / 2 + 0.05, a, z + 0.53, x + l / 2 - 0.05, b, z + 1.0, seat)
        for e in (x - l / 2 + 0.05, x + l / 2 - 0.05):
            a, b = sorted((y + f * 0.14, y + f * 0.6))
            _box(s, e - 0.06, a, z + 0.02, e + 0.045, b, z + 0.75, "wood")
