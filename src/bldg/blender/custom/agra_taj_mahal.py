"""The Taj Mahal (agra-taj-mahal): this building's own generators, all starting with tajm_.

Meters, z up. Walls are drawn as flat strips: u runs to the right along the strip, v is up, d is how far something stands out of
it toward the viewer (negative = into the wall). A strip faces -y; components turn it with `rotation_deg`, so the four sides, the four
corners, the minarets, the kiosks and the mosque and its twin each have one shape that the export stores once. No size here is a
fact about the building: they all come from the components. Backs that nobody can see are left out.
"""
import functools
import math

from ..generators import generator

B = "agra-taj-mahal"
PI, TAU = math.pi, 2 * math.pi


def _weld(draw):
    """Joins the faces of a part at their shared corners, so that fronts and backs are told apart."""
    @functools.wraps(draw)
    def run(s, *a, **k):
        draw(s, *a, **k)
        seen, to, keep = {}, [], []
        for v in s.verts:
            key = tuple(round(c, 4) for c in v)
            if key not in seen:
                seen[key] = len(keep)
                keep.append(v)
            to.append(seen[key])
        faces, mats, wraps = [], [], {}
        for n, f in enumerate(s.faces):
            g = [to[i] for i in f]
            g = [p for i, p in enumerate(g) if p != g[i - 1]]
            if len(g) < 3 or len(set(g)) < len(g):
                continue
            if n in s.wraps:
                wraps[len(faces)] = {to[i]: w for i, w in s.wraps[n].items()}
            faces.append(tuple(g))
            mats.append(s.mats[n])
        s.verts[:], s.faces[:], s.mats[:] = keep, faces, mats
        s.wraps.clear()
        s.wraps.update(wraps)
    return run


def _g(*main):
    def register(draw):
        return generator("building", main=main or ("wall",), building=B)(_weld(draw))
    return register


# ------------------------------------------------------------------------------------------------------------------ small tools

def _face(s, pts, mat, smooth=False, uv=None):
    keep = [n for n, p in enumerate(pts) if math.dist(p, pts[n - 1]) > 1e-5]
    if len(keep) < 3:
        return
    i = len(s.verts)
    s.verts += [tuple(pts[n]) for n in keep]
    s.faces.append(tuple(range(i, i + len(keep))))
    s.mats.append(mat)
    if uv:
        s.wraps[len(s.faces) - 1] = {i + m: uv[n] for m, n in enumerate(keep)}
    elif smooth:
        s.wraps[len(s.faces) - 1] = {}


def _grid(s, rows, mat, smooth=True, scale=1.0, pick=None, uv=True, skip=None):
    """A sheet through rows of points. `scale` stretches the surface's pattern; `pick(row, column)` may name another material."""
    i, n = len(s.verts), len(rows[0])
    s.verts += [tuple(p) for r in rows for p in r]
    wide = max(rows, key=lambda r: sum(math.dist(p, q) for p, q in zip(r, r[1:])))
    us, vs = [0.0], [0.0]
    for p, q in zip(wide, wide[1:]):
        us.append(us[-1] + math.dist(p, q) / scale)
    for p, q in zip(rows, rows[1:]):
        vs.append(vs[-1] + max(math.dist(a, b) for a, b in zip(p[::max(1, n // 4)], q[::max(1, n // 4)])) / scale)
    for a in range(len(rows) - 1):
        for b in range(n - 1):
            if skip and skip(a, b):
                continue
            f = [i + a * n + b, i + a * n + b + 1, i + (a + 1) * n + b + 1, i + (a + 1) * n + b]
            keep = [k for m, k in enumerate(f) if math.dist(s.verts[k], s.verts[f[m - 1]]) > 1e-5]
            if len(keep) > 2:
                s.faces.append(tuple(keep))
                s.mats.append(pick(a, b) if pick else mat)
                if smooth:
                    s.wraps[len(s.faces) - 1] = {k: (us[(k - i) % n], vs[(k - i) // n]) for k in keep} if uv else {}


def _spin(s, x, y, profile, mat, sides=12, cap=False, turn=0.0, smooth=True, scale=1.0, wave=None, pick=None):
    """An outline [(radius, height)] spun round an upright axis. `wave(k, row)` scales the radius (flutes)."""
    rows = []
    for j, (r, z) in enumerate(profile):
        rows.append([(x + r * (wave(k % sides, j) if wave else 1) * math.cos(TAU * k / sides + turn),
                      y + r * (wave(k % sides, j) if wave else 1) * math.sin(TAU * k / sides + turn), z) for k in range(sides + 1)])
    _grid(s, rows, mat, smooth, scale, pick)
    if cap and profile[-1][0] > 1e-4:
        _face(s, rows[-1][:-1], mat)


def _box(s, x0, y0, z0, x1, y1, z1, mat, skip=""):
    """A box without the sides named in `skip`: w e (x low, high), s n (y low, high), b t."""
    p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    for name, f in (("b", (3, 2, 1, 0)), ("t", (4, 5, 6, 7)), ("s", (0, 1, 5, 4)), ("e", (1, 2, 6, 5)), ("n", (2, 3, 7, 6)), ("w", (3, 0, 4, 7))):
        if name not in skip:
            _face(s, [p[i] for i in f], mat)


def _plane(ox, oy, deg=0.0):
    """A wall's drawing plane through (ox, oy): at 0 degrees it faces -y with u toward +x."""
    a = math.radians(deg)
    c, n = math.cos(a), math.sin(a)
    return lambda u, v, d=0.0: (ox + u * c + d * n, oy + u * n - d * c, v)


def _round(ox, oy, r, slope=None):
    """A drawing plane rolled round an upright axis: u is an angle in radians from the south, d stands out. `slope(v)` gives the radius."""
    def at(u, v, d=0.0):
        rr = (slope(v) if slope else r) + d
        return (ox + rr * math.sin(u), oy - rr * math.cos(u), v)
    return at


def _poly(s, at, outline, holes, d, mat):
    """A flat drawing with holes, at depth d."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    rings = [[p for n, p in enumerate(r) if math.dist(p, r[n - 1]) > 1e-5] for r in [outline, *holes]]
    flat = [p for r in rings for p in r]
    i = len(s.verts)
    s.verts += [tuple(at(u, v, d)) for u, v in flat]
    for t in tessellate_polygon([[Vector((u, v, 0)) for u, v in r] for r in rings]):
        s.faces.append(tuple(i + k for k in t))
        s.mats.append(mat)


def _rect(s, at, u0, v0, u1, v1, d, mat):
    _face(s, [at(u0, v0, d), at(u1, v0, d), at(u1, v1, d), at(u0, v1, d)], mat)


def _frame(s, at, u0, v0, u1, v1, w, d0, d1, mat, foot=True, edges=True):
    """A raised strip of width w just inside a rectangle, from depth d0 to d1, corners mitered. Without `foot` its two sides run down to v0."""
    o = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
    i = [(u0 + w, v0 + (w if foot else 0)), (u0 + w, v1 - w), (u1 - w, v1 - w), (u1 - w, v0 + (w if foot else 0))]
    for k in range(4 if foot else 3):
        a, b, c, e = o[k], o[(k + 1) % 4], i[(k + 1) % 4], i[k]
        _face(s, [at(*a, d1), at(*b, d1), at(*c, d1), at(*e, d1)], mat)
        if edges:
            _face(s, [at(*a, d0), at(*b, d0), at(*b, d1), at(*a, d1)], mat)
            _face(s, [at(*e, d0), at(*c, d0), at(*c, d1), at(*e, d1)], mat)


def _arch(h, rise, shape=(0.65, 54.5), n=10):
    """The four-centered Persian arch, from its right springing over the point to its left one: [(u, v)] from the middle of the spring line.

    `shape` is [radius of the haunch arcs / half width, their angle in degrees]; the two flat arcs that follow are tangent to them."""
    k, th = shape
    real, rise = rise, 0.9 * h  # the curve is set out at this height and then lowered or raised as a whole
    r, t = k * h, math.radians(th)
    c, q = math.cos(t), math.sin(t)
    px, pz = h - r + r * c, r * q
    dx, dz = -px, rise - pz
    along = dx * c + dz * q
    m = max(2, n // 2)
    pts = [(h - r + r * math.cos(t * i / m), r * math.sin(t * i / m)) for i in range(m + 1)]
    if along < -1e-6:
        big = -(dx * dx + dz * dz) / (2 * along)
        cx, cz = px - big * c, pz - big * q
        a1 = math.atan2(rise - cz, -cx)
        pts += [(cx + big * math.cos(t + (a1 - t) * i / (n - m)), cz + big * math.sin(t + (a1 - t) * i / (n - m))) for i in range(1, n - m + 1)]
    else:
        pts.append((0.0, rise))
    pts = [(x, z * real / rise) for x, z in pts[:-1]] + [(0.0, real)]
    return pts + [(-x, z) for x, z in pts[-2::-1]]


def _lobed(h, rise, lobes=9, m=3, deep=0.1):
    """A cusped (many-lobed) arch in the same form as _arch: scallops hung on the pointed curve."""
    base = _arch(h, rise, n=24)
    run = [0.0]
    for p, q in zip(base, base[1:]):
        run.append(run[-1] + math.dist(p, q))

    def on(t):
        t *= run[-1]
        k = max(i for i in range(len(run) - 1) if run[i] <= t + 1e-9)
        f = (t - run[k]) / ((run[k + 1] - run[k]) or 1)
        return tuple(a + (b - a) * f for a, b in zip(base[k], base[k + 1]))
    out = []
    for i in range(lobes):
        for k in range(m + (i == lobes - 1)):
            q = k / m
            u, v = on((i + q) / lobes)
            f = 1 - deep * (1 - math.sin(PI * q) ** 0.7 if 0 < q < 1 else 1)
            out.append((u * f, v * f if v > 0 else 0.0))
    out[0], out[-1] = (h, 0.0), (-h, 0.0)
    return out


def _hole(at, sill, spring, apex, h, shape=(0.65, 54.5), n=10, lobes=0):
    """An arched opening's outline, counter-clockwise from its bottom left corner."""
    if apex - spring < 0.03:  # a flat head
        return [(at - h, sill), (at + h, sill), (at + h, apex), (at - h, apex)]
    top = _lobed(h, apex - spring, lobes) if lobes else _arch(h, apex - spring, shape, n)
    return [(at - h, sill), (at + h, sill)] + [(at + u, spring + v) for u, v in top]


def _reveal(s, at, ring, d0, d1, mat, floor=True, smooth=True):
    """The sides of an opening between two depths."""
    for k in range(len(ring)):
        a, b = ring[k], ring[(k + 1) % len(ring)]
        if k == 0 and not floor:
            continue
        _face(s, [at(*a, d0), at(*b, d0), at(*b, d1), at(*a, d1)], mat, smooth=smooth and 1 < k < len(ring) - 1)


def _archband(s, at, ring, w, d0, d1, mat):
    """A raised molding of width w round an arched opening (its sides and top, not its sill)."""
    path = ring[1:] + ring[:1]
    out = []
    for k, p in enumerate(path):
        a, b = path[max(0, k - 1)], path[min(len(path) - 1, k + 1)]
        du, dv = b[0] - a[0], b[1] - a[1]
        m = math.hypot(du, dv) or 1
        nu, nv = dv / m, -du / m
        if 0 < k < len(path) - 1:  # keep the width round the corner at the point
            e = (path[k][0] - a[0], path[k][1] - a[1])
            em = math.hypot(*e) or 1
            miter = 1 / max(0.5, abs(nu * e[1] / em - nv * e[0] / em))
        else:
            miter = 1
        out.append((p[0] + nu * w * miter, p[1] + nv * w * miter))
    out[0], out[-1] = (path[0][0] + w, path[0][1]), (path[-1][0] - w, path[-1][1])
    for k in range(len(path) - 1):
        a, b, c, e = path[k], path[k + 1], out[k + 1], out[k]
        _face(s, [at(*a, d1), at(*b, d1), at(*c, d1), at(*e, d1)], mat)
        _face(s, [at(*e, d0), at(*c, d0), at(*c, d1), at(*e, d1)], mat)
        _face(s, [at(*a, d0), at(*b, d0), at(*b, d1), at(*a, d1)], mat)
    return out


def _span(ring, v=None, u=None):
    """Where a level (v) or upright (u) line crosses an outline: (least, most) or None."""
    hits = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        i, j, t = (1, 0, v) if v is not None else (0, 1, u)
        if (a[i] - t) * (b[i] - t) <= 0 and a[i] != b[i]:
            hits.append(a[j] + (b[j] - a[j]) * (t - a[i]) / (b[i] - a[i]))
    return (min(hits), max(hits)) if len(hits) > 1 else None


def _lattice(s, at, ring, cols, rows, d, bar, mat, dark, thick=0, border=0.0):
    """A window screen: marble bars in front of a dark ground (`dark` None leaves it open). Every `thick`-th bar is double width."""
    us, vs = [p[0] for p in ring], [p[1] for p in ring]
    if dark:
        _poly(s, at, ring, [], d, dark)
    for lo, hi, n, up in ((min(us), max(us), cols, True), (min(vs), max(vs), rows, False)):
        for k in range(0 if border else 1, n + 1 if border else n):
            w = bar / 2 * (2.2 if thick and k % thick == 0 else 1) if 0 < k < n else border / 2
            c = lo + (hi - lo) * k / n
            c = min(max(c, lo + w), hi - w)
            got = _span(ring, u=c) if up else _span(ring, v=min(c, hi - 1e-3))
            if not got:
                continue
            a, b = got
            e = d + (0.03 if up else 0.022)
            if up:
                _face(s, [at(c - w, a, e), at(c + w, a, e), at(c + w, b, e), at(c - w, b, e)], mat)
            else:
                _face(s, [at(a, c - w, e), at(b, c - w, e), at(b, c + w, e), at(a, c + w, e)], mat)


def _inside(p, ring):
    c = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]):
            c = not c
    return c


def _far(p, ring):
    best = 1e9
    for a, b in zip(ring, ring[1:] + ring[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
        best = min(best, math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dy * t))
    return best


def _scrolls(s, at, ring, d, vine, flower, least=0.2, most=0.9, line=0.05, count=40, mirror=None):
    """Inlay in a panel: spiral vines with a flower in each, packed biggest first into the outline. `mirror` u repeats it on the other side."""
    us, vs = [p[0] for p in ring], [p[1] for p in ring]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    step = least * 0.35
    spots = []
    v = v0
    while v < v1:
        u = u0
        while u < u1:
            if _inside((u, v), ring):
                r = _far((u, v), ring) - line
                if r > least * 0.6:
                    spots.append((r, u, v))
            u += step
        v += step
    done = []
    while len(done) < count:
        best = None
        for r, u, v in spots:
            for q, a, b in done:
                r = min(r, math.hypot(u - a, v - b) - q)
                if r < least:
                    break
            if r >= least and (best is None or min(r, most) > best[0] + 1e-9):
                best = (min(r, most), u, v)
        if not best:
            break
        done.append(best)
    sides = [lambda u: u] + ([lambda u: 2 * mirror - u] if mirror is not None else [])
    for flip in sides:
        for k, (r, u, v) in enumerate(done):
            turn, way = k * 2.4, 1 if k % 2 else -1
            n = 12 if r > 0.4 else 8
            line_ = []
            for i in range(n + 1):
                t = i / n
                rr, a = r * (1.02 - 0.6 * t), turn + way * TAU * 1.05 * t
                line_.append((rr, a))
            for (ra, a), (rb, b) in zip(line_, line_[1:]):
                w = min(line, r * 0.16)
                q = [(u + rr * math.cos(x), v + rr * math.sin(x)) for rr, x in ((ra, a), (rb, b), (rb - w, b), (ra - w, a))]
                _face(s, [at(flip(x), y, d) for x, y in q], vine)
            f = min(0.34 * r, 0.16)
            _face(s, [at(flip(u + f * (1.0 if i % 2 else 0.6) * math.cos(TAU * i / 10)), v + f * (1.0 if i % 2 else 0.6) * math.sin(TAU * i / 10), d + math.copysign(0.006, d)) for i in range(10)], flower)


def _script(s, at, u0, v0, u1, v1, d, ink, size=None, lines=2):
    """A band of writing, as a plain stand-in: tall thin strokes over shallow bowls and dots, with no letters in them."""
    tall = (v1 - v0) > (u1 - u0)
    length, width = (v1 - v0, u1 - u0) if tall else (u1 - u0, v1 - v0)
    pitch = size or width * 0.2
    n = max(1, int(length / pitch))
    for row in range(lines):
        b0, bw = row / lines, 1 / lines
        for k in range(n):
            q = [math.sin((k + row * 531) * 12.9898 + j * 78.233) * 43758.5453 % 1 for j in range(5)]
            c = (k + 0.5) * length / n
            w = pitch * 0.09
            lo, hi = 0.1 + 0.25 * q[0], 0.7 + 0.24 * q[1]
            marks = []
            if q[4] < 0.78:
                marks.append([(c - w, lo), (c + w, lo), (c + w * 1.6, hi), (c - w * 0.2, hi)])
            y = 0.12 + 0.42 * q[3]
            if q[4] > 0.3:  # a bowl
                a, e = c - pitch * 0.75, c + pitch * 0.45
                marks.append([(a, y + 0.2), (a + w, y + 0.06), ((a + e) / 2, y), (e, y + 0.08), (e, y + 0.17), ((a + e) / 2, y + 0.1), (a + w * 2, y + 0.2)])
            if q[2] > 0.55:
                marks.append([(c + pitch * 0.2, y + 0.3), (c + pitch * 0.32, y + 0.38), (c + pitch * 0.2, y + 0.46), (c + pitch * 0.08, y + 0.38)])
            for i, m in enumerate(marks):
                m = [(a, b0 + bw * b) for a, b in m]
                pts = [((u0 + b * width, v1 - a) if tall else (u0 + a, v0 + b * width)) for a, b in m]
                if all(u0 <= p[0] <= u1 and v0 <= p[1] <= v1 for p in pts):
                    _face(s, [at(*p, d + 0.006 * i) for p in pts], ink)


def _crest(s, at, u0, u1, v0, v1, d, mat, pitch, kind="crest"):
    """A row of small inlaid shapes along a band: "crest" (pointed leaves, up and down by turns), "arch" (loops), "diamond"."""
    n = max(1, round((u1 - u0) / pitch))
    p, h = (u1 - u0) / n, v1 - v0
    for k in range(n):
        c = u0 + (k + 0.5) * p
        if kind == "crest":
            for c2, sgn in ((c - p / 4, 1), (c + p / 4, -1)):
                b, t = (v0 + 0.1 * h, 1) if sgn > 0 else (v1 - 0.1 * h, -1)
                w = p * 0.16
                pts = [(c2 - w * 0.6, b), (c2 + w * 0.6, b), (c2 + w, b + t * 0.4 * h), (c2, b + t * 0.72 * h), (c2 - w, b + t * 0.4 * h)]
                _face(s, [at(*q, d) for q in pts], mat)
        elif kind == "arch":
            w = p * 0.46
            out = [(-w, 0), (-w, 0.55), (-w * 0.6, 0.82), (0, 1), (w * 0.6, 0.82), (w, 0.55), (w, 0)]
            ins = [(-w * 0.72, 0), (-w * 0.72, 0.5), (-w * 0.42, 0.7), (0, 0.84), (w * 0.42, 0.7), (w * 0.72, 0.5), (w * 0.72, 0)]
            for i in range(6):
                _face(s, [at(c + q[0], v0 + h * q[1], d) for q in (out[i], out[i + 1], ins[i + 1], ins[i])], mat)
            _face(s, [at(c + p * 0.09 * math.cos(TAU * i / 6), v0 + h * 0.45 + p * 0.12 * math.sin(TAU * i / 6), d) for i in range(6)], mat)
        else:
            _face(s, [at(c - p * 0.34, (v0 + v1) / 2, d), at(c, v0 + h * 0.1, d), at(c + p * 0.34, (v0 + v1) / 2, d), at(c, v1 - h * 0.1, d)], mat)


def _smoothed(knots, n=3):
    """A smooth line (Catmull-Rom, chord-length) through [(r, z)] knots, n steps between two."""
    pts = [tuple(k) for k in knots]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        a, b, c = (max(1e-6, math.dist(p, q) ** 0.5) for p, q in ((p0, p1), (p1, p2), (p2, p3)))
        for j in range(n):
            t = j / n
            q = []
            for x0, x1, x2, x3 in zip(p0, p1, p2, p3):
                m1 = (x2 - x1) if p0 == p1 else b * ((x1 - x0) / a - (x2 - x0) / (a + b) + (x2 - x1) / b)
                m2 = (x2 - x1) if p2 == p3 else b * ((x2 - x1) / b - (x3 - x1) / (b + c) + (x3 - x2) / c)
                q.append((2 * t ** 3 - 3 * t * t + 1) * x1 + (t ** 3 - 2 * t * t + t) * m1 + (3 * t * t - 2 * t ** 3) * x2 + (t ** 3 - t * t) * m2)
            out.append((max(0.0, q[0]), q[1]))
    return out + [pts[-1]]


def _finial(s, x, y, z, h, mat, sides=8, crescent=True):
    """A finial of stacked balls on a rod, with a crescent and a point, h tall in all."""
    p = [(0.16, 0), (0.09, 0.05), (0.04, 0.115), (0.025, 0.14), (0.055, 0.17), (0.069, 0.207), (0.05, 0.25), (0.022, 0.28), (0.05, 0.33), (0.088, 0.39),
         (0.092, 0.43), (0.06, 0.49), (0.02, 0.57), (0.02, 0.63), (0.052, 0.69), (0.045, 0.72), (0.012, 0.77), (0.012, 0.93), (0, 1)]
    if sides < 8:
        p = [(0.075, 0), (0.02, 0.09), (0.085, 0.16), (0.02, 0.23), (0.105, 0.33), (0.018, 0.48), (0.06, 0.56), (0.015, 0.64), (0, 1)]
    _spin(s, x, y, [(r * h, z + q * h) for r, q in p], mat, sides)
    if crescent:
        r, c = 0.092 * h, z + 0.88 * h
        n = 8
        o = [(math.radians(200 + 140 * k / n)) for k in range(n + 1)]
        ring = [(r * math.cos(a), c + r * math.sin(a)) for a in o]
        inn = [(r * 0.98 * math.cos(a) * (0.98 - 0.12 * math.sin(PI * k / n)), c + 0.012 * h + r * math.sin(a) * (1 - 0.2 * math.sin(PI * k / n))) for k, a in enumerate(o)]
        for e in (-0.008 * h, 0.008 * h):
            for k in range(n):
                _face(s, [(x + u, y + e, v) for u, v in (ring[k], ring[k + 1], inn[k + 1], inn[k])], mat)


def _lotus(s, x, y, r0, z0, r1, z1, mat, petals=24, rim=0.3, dark=None):
    """The turned-down lotus on top of a dome: a ribbed cone from radius r0 at z0 up to r1 at z1 with petal tips round its rim."""
    n = petals * 2
    line = [(1.0, 0.0), (0.72, 0.16), (0.46, 0.42), (0.26, 0.74), (0.0, 1.0)]
    prof = [(r1 + (r0 - r1) * a, z0 + (z1 - z0) * b) for a, b in line]
    _spin(s, x, y, prof, mat, n, smooth=False, wave=lambda k, j: 1.0 if k % 2 else (0.95 if j < 4 else 1.0))
    for k in range(petals):
        a, h = TAU * (k + 0.5) / petals, PI / petals * 0.86
        q = [(r0 * 0.96, a - h, z0 + 0.12 * rim), (r0 * 1.0 + rim * 0.35, a - h * 0.7, z0 + rim * 0.25), (r0 + rim * 0.62, a, z0 + rim * 0.1), (r0 * 1.0 + rim * 0.35, a + h * 0.7, z0 + rim * 0.25), (r0 * 0.96, a + h, z0 + 0.12 * rim)]
        low = [(r0 * 0.985, a + h * f, z0 - rim * g) for f, g in ((0.86, 0.15), (0.55, 0.55), (0, 0.85), (-0.55, 0.55), (-0.86, 0.15))]
        up = [(x + r * math.cos(b), y + r * math.sin(b), z) for r, b, z in q]
        dn = [(x + (r + 0.03) * math.cos(b), y + (r + 0.03) * math.sin(b), z) for r, b, z in low]
        _face(s, up, mat)
        _face(s, [up[4], up[3], up[2], up[1], up[0], dn[4], dn[2], dn[0]], dark or mat)


def _dome(s, x, y, knots, mat, sides, scale=1.0, steps=3, z0=-1e9, z1=1e9):
    line = [p for p in _smoothed(knots, steps) if z0 - 1e-6 <= p[1] <= z1 + 1e-6]
    _spin(s, x, y, line, mat, sides, scale=scale)
    return line


def _radius(line, z):
    for (r0, z0), (r1, z1) in zip(line, line[1:]):
        if min(z0, z1) - 1e-9 <= z <= max(z0, z1) + 1e-9 and z0 != z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return line[-1][0]


# --------------------------------------------------------------------------------------------------------- arches, niches, walls

OCT = [(1, 0), (1, 0.3), (0.54, 1), (-0.54, 1), (-1, 0.3), (-1, 0)]
FLAT = [(1, 0), (1, 1), (-1, 1), (-1, 0)]


def _niche(s, at, a, mats, d0=0.0):
    """The recess behind an arched opening, with its half vault: `a` as in tajm_front's arches."""
    h, dep = a["w"] / 2, a["depth"]
    c, sill, spring, apex = a["at"], a["sill"], a["spring"], a["apex"]
    plan = a.get("plan") or (FLAT if a.get("flat") else OCT)
    wall = a.get("tone", "wall")
    back = a.get("back") or []
    lift = a.get("lift", 0.0)  # how far the upright back wall runs on above the springing
    for (p, q), (r, t) in zip(plan, plan[1:]):
        if abs(q - 1) < 1e-6 and abs(t - 1) < 1e-6:  # the back
            w = abs(p) * h
            if a.get("no_back"):  # another part draws it
                continue
            rings = []
            for b in back:
                ring = _hole(c + b.get("at", 0), max(sill, b["sill"]), b["spring"], b["apex"], b["w"] / 2, n=8)
                rings.append(ring)
            _poly(s, at, [(c - w, sill), (c + w, sill), (c + w, spring + lift), (c - w, spring + lift)], rings, d0 - dep, wall)
            for b, ring in zip(back, rings):
                deep = b.get("deep", 0.25)
                _reveal(s, at, ring, d0 - dep, d0 - dep - deep, wall, floor=b["sill"] > sill)
                if b.get("jali"):
                    _lattice(s, at, ring, *b["jali"], d0 - dep - deep, b.get("bar", 0.05), mats["bars"], mats["dark"], thick=b.get("thick", 0), border=b.get("bar", 0.05) * 1.6)
                elif b.get("shut"):
                    _poly(s, at, ring, [], d0 - dep - deep, b["shut"])
                if b.get("frame"):
                    f, top = b["frame"], b.get("top", b["apex"] + b["frame"] * 0.7)
                    u0, u1 = c + b.get("at", 0) - b["w"] / 2 - f, c + b.get("at", 0) + b["w"] / 2 + f
                    _frame(s, at, u0, sill, u1, top + f * 0.5, f * 0.5, d0 - dep, d0 - dep + 0.05, wall, foot=False)
                    _frame(s, at, u0 + f * 0.14, sill, u1 - f * 0.14, top + f * 0.36, f * 0.2, d0 - dep + 0.05, d0 - dep + 0.058, mats["ink"], foot=False, edges=False)
        else:
            _face(s, [at(c + p * h, sill, d0 - q * dep), at(c + r * h, sill, d0 - t * dep), at(c + r * h, spring, d0 - t * dep), at(c + p * h, spring, d0 - q * dep)], wall)
    dense, m = [], a.get("m", 2)
    for (p, q), (r, t) in zip(plan, plan[1:]):
        dense += [(p + (r - p) * k / m, q + (t - q) * k / m) for k in range(m)]
    dense.append(plan[-1])
    ell = [(math.cos(PI * k / (len(dense) - 1)), math.sin(PI * k / (len(dense) - 1))) for k in range(len(dense))]
    top = _arch(h, apex - spring, a.get("shape", (0.65, 54.5)), a.get("n", 10))
    half = top[:len(top) // 2 + 1]
    rise = apex - spring
    if lift:
        k = next(i for i, x in enumerate(half) if x[1] > lift + 0.02)
        g = (lift - half[k - 1][1]) / (half[k][1] - half[k - 1][1])
        half = half[:k] + [(half[k - 1][0] + (half[k][0] - half[k - 1][0]) * g, lift)] + half[k:]

    def wide(v):  # half the arch's width at a height, as a share of the whole
        for (w0, v0), (w1, v1) in zip(half, half[1:]):
            if v0 - 1e-9 <= v <= v1 + 1e-9:
                return (w0 + (w1 - w0) * ((v - v0) / ((v1 - v0) or 1))) / h
        return 0.0
    rows = []
    for w, v in half:
        f = w / h
        deep = wide(max(0.0, (v - lift) * rise / (rise - lift)))
        e = min(1.0, max(0.0, v - lift) / rise * 2.2)
        e = e * e * (3 - 2 * e)
        rows.append([at(c + h * f * (p * (1 - e) + x * e), spring + v, d0 - dep * deep * (q * (1 - e) + y * e)) for (p, q), (x, y) in zip(dense, ell)])
    _grid(s, rows, a.get("vault", wall), scale=a.get("scale", 1.0),
          skip=(lambda i, k: half[i + 1][1] <= lift + 1e-6 and abs(dense[k][1] - 1) < 1e-6 and abs(dense[k + 1][1] - 1) < 1e-6) if lift else None)
    if a.get("net"):  # a net of thin raised lines over the lower rows of the half vault
        o = at(c, spring + (apex - spring) * 0.3, d0)
        for i in [i for i in range(min(a["net"], len(rows) - 2)) if half[i][1] >= lift - 1e-6]:
            for k in range(len(dense) - 1):
                for e in ((k, k + 1), (k + 1, k)):
                    P, Q = [tuple(m + (g - m) * 0.03 / (math.dist(z, o) or 1) for m, g in zip(z, o)) for z in (rows[i][e[0]], rows[i + 1][e[1]])]
                    _face(s, [(*P[:2], P[2] - 0.035), (*Q[:2], Q[2] - 0.035), (*Q[:2], Q[2] + 0.035), (*P[:2], P[2] + 0.035)], mats["net"])
    for q in a.get("rows", ()):  # raised frames on the walls of the recess: [v0, v1, how many on the back, how many on each other side, arched?]
        for (p0, q0), (p1, q1) in zip(plan, plan[1:]):
            A, C = at(c + p0 * h, 0, d0 - q0 * dep), at(c + p1 * h, 0, d0 - q1 * dep)
            L = math.dist(A, C)
            if L < 0.7:
                continue
            on = abs(q0 - 1) < 1e-6 and abs(q1 - 1) < 1e-6
            m = int(q[2] if on else q[3])
            ux, uy = (A[0] - C[0]) / L, (A[1] - C[1]) / L
            pl = lambda u, v, d=0.0: (C[0] + ux * u + uy * d, C[1] + uy * u - ux * d, v)
            for k in range(m):
                x0, x1 = L * k / m + 0.1, L * (k + 1) / m - 0.1
                if on and any(b["sill"] < q[1] and b["apex"] + b.get("frame", 0) * 0.8 > q[0] and x0 - L / 2 < b.get("at", 0) + b["w"] / 2 + b.get("frame", 0.1) and x1 - L / 2 > b.get("at", 0) - b["w"] / 2 - b.get("frame", 0.1) for b in back):
                    continue
                _frame(s, pl, x0, q[0], x1, q[1], min(0.09, (x1 - x0) * 0.1), 0, 0.03, q[5] if len(q) > 5 else wall)
                if len(q) > 4 and q[4] and x1 - x0 > 0.5:
                    g = (x1 - x0) / 2 - 0.16
                    r = _hole((x0 + x1) / 2, q[0] + 0.2, q[1] - 0.2 - g * 0.9, q[1] - 0.2, g, n=6)
                    _archband(s, pl, r, 0.06, 0, 0.025, wall)
    if a.get("facets"):  # painted-on arches and plates on the slanted walls: {arches [{w, sill, spring, apex, side, above, fill}], plates [u0, v0, u1, v1]}
        for (p0, q0), (p1, q1) in zip(plan, plan[1:]):
            if abs(p0 - p1) < 0.1 or abs(q0 - q1) < 0.1:
                continue
            A, C = at(c + p0 * h, 0, d0 - q0 * dep), at(c + p1 * h, 0, d0 - q1 * dep)
            L = math.dist(A, C)
            ux, uy = (A[0] - C[0]) / L, (A[1] - C[1]) / L
            pl = lambda u, v, d=0.0: (C[0] + ux * u + uy * d, C[1] + uy * u - ux * d, v)
            _facet(s, pl, L / 2, a["facets"], mats)
    _face(s, [at(c + p * h, sill, d0 - q * dep) for p, q in plan], a.get("floor", wall))
    if a.get("ledge"):  # a thin cornice round the recess
        for z in a["ledge"]:
            pts = [(c + p * h * 0.995, d0 - q * dep) for p, q in plan]
            ins = [(c + p * h * 0.965, d0 - (q * dep - (0.1 if q > 0.9 else 0.02))) for p, q in plan]
            for i in range(len(pts) - 1):
                A, C, D, E = pts[i], pts[i + 1], ins[i + 1], ins[i]
                _face(s, [at(E[0], z, E[1]), at(D[0], z, D[1]), at(D[0], z + 0.12, D[1]), at(E[0], z + 0.12, E[1])], wall)
                _face(s, [at(E[0], z + 0.12, E[1]), at(D[0], z + 0.12, D[1]), at(C[0], z + 0.12, C[1]), at(A[0], z + 0.12, A[1])], wall)
                _face(s, [at(E[0], z, E[1]), at(D[0], z, D[1]), at(C[0], z, C[1]), at(A[0], z, A[1])], wall)


def _facet(s, at, mid, f, mats):
    """Flat arches in inlaid panels, and plain plates, laid on a wall around the upright line `mid`."""
    for b in f.get("arches", ()):
        ring = _hole(mid, b["sill"], b["spring"], b["apex"], b["w"] / 2, n=6)
        _poly(s, at, ring, [], 0.012, b.get("fill", mats["dark"]))
        if "side" in b:
            w, top = b["w"] / 2 + b["side"], b["apex"] + b["above"]
            _poly(s, at, [(mid - w, b["spring"])] + ring[:1:-1] + [(mid + w, b["spring"]), (mid + w, top), (mid - w, top)], [], 0.03, mats["ground"])
    for u0, v0, u1, v1 in f.get("plates", ()):
        _face(s, [at(mid + u0, v0, 0.03), at(mid + u1, v0, 0.03), at(mid + u1, v1, 0.03), at(mid + u0, v1, 0.03)], mats["ground"])


def _mats(tones):
    base = {"band": "#66615a", "ink": "#4a4a48", "vine": "#3d3a37", "flower": "#8a5a3c", "ground": "+#ece6da", "bars": "#d8d2c4", "dark": "#23211e", "line": "#8f8a80", "script": "#55534f", "net": "+#e9e4d8", "zig": "#a89f90"}
    return {**base, **(tones or {})}


def _strip(s, at, w, mats, d0=0.0):
    """One flat stretch of wall with everything on it. See tajm_front."""
    u0, u1, z0, z1 = w["u0"], w["u1"], w["z0"], w["z1"]
    holes = []
    for a in w.get("arches", ()):
        ring = _hole(a["at"], a["sill"], a["spring"], a["apex"], a["w"] / 2, a.get("shape", (0.65, 54.5)), a.get("n", 10), a.get("lobes", 0))
        holes.append(ring)
    outline = [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
    for a, ring in zip(w.get("arches", ()), holes):  # an opening that starts at the foot is cut out of the outline, not a hole
        pass
    low = sorted([r for a, r in zip(w.get("arches", ()), holes) if a["sill"] <= z0 + 1e-6], key=lambda r: r[0][0])
    foot = [(u0, z0)]
    for r in low:
        foot += [r[0], *r[:1:-1], r[1]]
    _poly(s, at, foot + outline[1:], [r for r in holes if r not in low], d0, w.get("tone", "wall"))
    for a, ring in zip(w.get("arches", ()), holes):
        if a.get("open"):  # a way through: only the sides of the opening
            _reveal(s, at, ring, d0, d0 - a["open"], a.get("tone", "wall"), floor=a["sill"] > z0 + 1e-6)
        else:
            _niche(s, at, a, mats, d0)
        edge = ring
        if a.get("band"):
            _archband(s, at, ring, a["band"], d0, d0 + a.get("proud", 0.05), a.get("band_tone", "wall"))
        if a.get("panel"):  # the spandrels: [margin left and right, margin above the point]
            mx, mz = a["panel"]
            b = a.get("band", 0) + 0.02
            h = a["w"] / 2 + b
            top = [(a["at"] + u, a["spring"] + v) for u, v in _arch(h, a["apex"] - a["spring"] + b * 1.15, a.get("shape", (0.65, 54.5)), a.get("n", 10))]
            x0, x1, zt = a["at"] - a["w"] / 2 - mx, a["at"] + a["w"] / 2 + mx, a["apex"] + mz
            half = len(top) // 2
            zf = a.get("panel_foot", a["spring"])
            right = [(x1, zf), (x1, zt), (a["at"], zt)] + top[:half + 1][::-1] + ([(top[0][0], zf)] if zf < a["spring"] - 1e-6 else [])
            left = [(2 * a["at"] - u, v) for u, v in right][::-1]
            for r in (left, right):
                _poly(s, at, r, [], d0 + 0.012, mats["ground"])
            if a.get("scroll"):
                k = a["scroll"]
                _scrolls(s, at, right, d0 + 0.02, mats["vine"], mats["flower"], k[0], k[1], k[2], int(k[3]), mirror=a["at"])
            e = a.get("edge", 0.06)
            _rect(s, at, x0, zt - e, x1, zt, d0 + 0.028, mats["ink"])
            for x in (x0, x1 - e):
                _rect(s, at, x, zf, x + e, zt - e - 0.002, d0 + 0.028, mats["ink"])
    for f in w.get("frames", ()):  # [u0, v0, u1, v1, width, proud, foot?]
        _frame(s, at, *f[:4], f[4], d0, d0 + f[5], w.get("frame_tone", "wall"), foot=bool(f[6]) if len(f) > 6 else True)
    for f in w.get("lines", ()):  # inlaid lines: [u0, v0, u1, v1, width, foot?]
        _frame(s, at, *f[:4], f[4], d0, d0 + (f[6] if len(f) > 6 else 0.01), mats["ink"], foot=bool(f[5]) if len(f) > 5 else True, edges=False)
    for f in w.get("script", ()):  # [u0, v0, u1, v1, stroke pitch]
        _rect(s, at, *f[:4], d0 + 0.012, mats["ground"])
        _script(s, at, *f[:4], d0 + 0.02, mats["script"], f[4] if len(f) > 4 else None)
    for f in w.get("crests", ()):  # [u0, u1, v0, v1, pitch, kind]
        _crest(s, at, *f[:4], d0 + 0.01, mats["band"], f[4], f[5] if len(f) > 5 else "crest")
    for f in w.get("panels", ()):  # sunk look by a raised frame: [u0, v0, u1, v1, count, gap, frame width]
        n = int(f[4])
        p = (f[2] - f[0] + f[5]) / n
        for k in range(n):
            a = f[0] + k * p
            _frame(s, at, a, f[1], a + p - f[5], f[3], f[6], d0, d0 + 0.03, w.get("frame_tone", "wall"))
    for f in w.get("moldings", ()):  # [v0, v1, proud, tone?]
        t = f[3] if len(f) > 3 else "wall"
        _face(s, [at(u0, f[0], d0 + 0.0), at(u1, f[0], d0 + 0.0), at(u1, (f[0] * 0.5 + f[1] * 0.5), d0 + f[2]), at(u0, (f[0] * 0.5 + f[1] * 0.5), d0 + f[2])], t)
        _face(s, [at(u0, (f[0] + f[1]) / 2, d0 + f[2]), at(u1, (f[0] + f[1]) / 2, d0 + f[2]), at(u1, f[1], d0 + f[2]), at(u0, f[1], d0 + f[2])], t)
        _face(s, [at(u0, f[1], d0 + f[2]), at(u1, f[1], d0 + f[2]), at(u1, f[1], d0), at(u0, f[1], d0)], t)
        for u in (u0, u1):
            _face(s, [at(u, f[0], d0), at(u, (f[0] + f[1]) / 2, d0 + f[2]), at(u, f[1], d0 + f[2]), at(u, f[1], d0)], t)
    for q in w.get("merlons", ()):  # stepped or pointed battlements: [u0, u1, z, height, pitch, thickness]
        a, b, z, hh, p, t = q[:6]
        n = max(1, round((b - a) / p))
        p = (b - a) / n
        for k in range(n):
            c = a + (k + 0.5) * p
            g = [(c - p * 0.42, z), (c + p * 0.42, z), (c + p * 0.42, z + hh * 0.45), (c, z + hh), (c - p * 0.42, z + hh * 0.45)]
            _face(s, [at(*x, d0) for x in g], w.get("merlon_tone", "wall"))
            _face(s, [at(*x, d0 - t) for x in g], w.get("merlon_tone", "wall"))
            for i in (1, 2, 3, 4):
                e, f2 = g[i], g[(i + 1) % 5]
                _face(s, [at(*e, d0), at(*f2, d0), at(*f2, d0 - t), at(*e, d0 - t)], w.get("merlon_tone", "wall"))
    if w.get("left"):
        _face(s, [at(u0, z0, d0), at(u0, z1, d0), at(u0, z1, d0 - w["left"]), at(u0, z0, d0 - w["left"])], w.get("tone", "wall"))
    if w.get("right"):
        _face(s, [at(u1, z0, d0), at(u1, z1, d0), at(u1, z1, d0 - w["right"]), at(u1, z0, d0 - w["right"])], w.get("tone", "wall"))
    if w.get("top"):
        _face(s, [at(u0, z1, d0), at(u1, z1, d0), at(u1, z1, d0 - w["top"]), at(u0, z1, d0 - w["top"])], w.get("tone", "wall"))
    if w.get("back") is not None:
        t = w.get("top", 0)
        _face(s, [at(u0, w["back"], d0 - t), at(u1, w["back"], d0 - t), at(u1, z1, d0 - t), at(u0, z1, d0 - t)], w.get("tone", "wall"))


@_g()
def tajm_front(s, strips, tones=None, shafts=()):
    """Flat stretches of wall with arched recesses, frames, inlay, script bands and battlements, placed round the part's origin.

    Each strip: {x, y (a point of its line), deg (0 faces -y), d (extra depth), u0, u1, z0, z1} and, as wanted, `arches` [{at, w, sill, spring, apex,
    depth, flat, back [{at, w, sill, spring, apex, jali [columns, rows], shut, frame}], band, panel [side, above], scroll [least, most, line,
    count], open (thickness of a way through)}], `frames`, `lines`, `script`, `crests`, `panels`, `moldings`, `merlons`, and `left`, `right`, `top`, `back` to close
    its sides. `tones` names the colors ink, vine, flower, ground, bars, dark, line. `shafts` are engaged shafts, as in tajm_shaft, with x and y.
    """
    mats = _mats(tones)
    for w in strips:
        _strip(s, _plane(w.get("x", 0), w["y"], w.get("deg", 0)), w, mats, w.get("d", 0.0))
        if w.get("facets"):
            _facet(s, _plane(w.get("x", 0), w["y"], w.get("deg", 0)), 0.0, w["facets"], mats)
    for q in shafts:
        _shaft(s, q["x"], q["y"], mats, **{k: v for k, v in q.items() if k not in "xy"})


def _shaft(s, x, y, mats, r, z0, z1, pitch=0.5, rings=(), top=None, sides=8, zigzag=True, base=None, turn=None, back=False):
    """A slender engaged shaft with zigzag inlay, rings and a small domed pinnacle ({h (all of it), r})."""
    turn = PI / sides if turn is None else turn
    amp = pitch * 0.22
    zb = z0 + (base or 0)
    if base:
        _spin(s, x, y, [(r * 1.5, z0), (r * 1.5, z0 + base * 0.7), (r * 1.05, zb)], "wall", sides, turn=turn, smooth=False)
    if zigzag:
        n = max(1, round((z1 - zb) / pitch))
        front = [k for k in range(sides) if math.sin(TAU * (k + 0.5) / sides + turn) < 0.6]  # the sides against the wall are left out up to the height `back`
        up = lambda z, k: min(max(z + amp * (1 if k % 2 else -1), zb), z1)
        lv = [(zb + (z1 - zb) * (j + f) / n) for j in range(n) for f in (0.2, 0.42, 0.75, 0.88)]
        tone = (mats["ink"], "wall", mats["zig"], "wall")
        lv = [zb - 1] + lv + [z1 + 1]
        for a in range(len(lv) - 1):
            for k in front if back and lv[a + 1] < back else range(sides):
                p, q = [(x + r * math.cos(TAU * i / sides + turn), y + r * math.sin(TAU * i / sides + turn)) for i in (k, k + 1)]
                _face(s, [(*p, up(lv[a], k)), (*q, up(lv[a], k + 1)), (*q, up(lv[a + 1], k + 1)), (*p, up(lv[a + 1], k))], "wall" if a == 0 else tone[(a - 1) % 4])
    else:
        _spin(s, x, y, [(r, zb), (r, z1)], "wall", sides, turn=turn, smooth=False)
    for z in rings:
        _spin(s, x, y, [(r, z - r * 0.9), (r * 1.45, z - r * 0.35), (r * 1.45, z + r * 0.35), (r, z + r * 0.9)], "wall", sides, turn=turn, smooth=False)
    if top:
        h, q = top["h"], top.get("r", r * 1.6)
        n = sides * 2
        _spin(s, x, y, [(r, z1), (r * 1.25, z1 + h * 0.05), (r * 0.95, z1 + h * 0.1), (r * 1.1, z1 + h * 0.2), (q * 1.05, z1 + h * 0.36), (q * 0.98, z1 + h * 0.4), (q * 0.7, z1 + h * 0.4)],
              "wall", n, turn=turn, wave=lambda k, j: 1.0 if j < 3 or k % 2 else 0.86, smooth=False)
        _spin(s, x, y, [(q * 0.72, z1 + h * 0.39), (q * 0.7, z1 + h * 0.48), (q * 0.4, z1 + h * 0.57), (0.03, z1 + h * 0.62)], "wall", sides, turn=turn)
        _spin(s, x, y, [(0.05, z1 + h * 0.6), (0.1, z1 + h * 0.67), (0.03, z1 + h * 0.73), (0.08, z1 + h * 0.79), (0.02, z1 + h * 0.85), (0.045, z1 + h * 0.89), (0.0, z1 + h)], mats.get("tip", "#8a6a35"), 6)


@_g()
def tajm_shaft(s, r, z0, z1, pitch=0.5, rings=(), top=None, sides=8, zigzag=True, base=None, tones=None):
    """One slender engaged shaft with zigzag inlay, rings and a pinnacle, standing at the part's origin."""
    _shaft(s, 0, 0, _mats(tones), r, z0, z1, pitch, rings, top, sides, zigzag, base)


# --------------------------------------------------------------------------------------------------------------- domes, kiosks

def _kiosk(s, x, y, z, mats, r, h, spring, apex, w, t=0.3, sides=8, lobes=0, eave=None, drum=None, dome=None, lotus=None, finial=None, floor=0.0,
           rail=0.0, n=8, dome_sides=16, scale=1.0, tone="wall", dome_tone="wall", turn=0.0, plinth=None, column=0.0, crest=None, lift=0.0, per=1):
    ap = r * math.cos(PI / sides)
    half = r * math.sin(PI / sides)
    if plinth:  # [radius, height]
        _spin(s, x, y, [(plinth[0], z - plinth[1]), (plinth[0], z)], tone, sides, cap=True, turn=turn + PI / sides, smooth=False)
    for k in range(sides):
        deg = 360 * k / sides + math.degrees(turn)
        a = math.radians(deg)
        at = _plane(x + ap * math.sin(a), y - ap * math.cos(a), deg)
        inr = _plane(x + (ap - t) * math.sin(a), y - (ap - t) * math.cos(a), deg)
        ih = (ap - t) * math.tan(PI / sides)
        rings = [_hole((j - (per - 1) / 2) * 2 * half / per * 0.96, z + rail, z + spring, z + apex, w / 2, n=n, lobes=lobes) for j in range(per)]
        for pl, hf in ((at, half), (inr, ih)):
            low = [(-hf, z)] + ([p for ring in rings for p in (ring[0], *ring[:1:-1], ring[1])] if not rail else []) + [(hf, z), (hf, z + h), (-hf, z + h)]
            _poly(s, pl, low, rings if rail else [], 0, tone)
        for ring in rings:
            _reveal(s, at, ring, 0, -t, tone, floor=bool(rail))
        if crest:
            _crest(s, at, -half * 0.98, half * 0.98, z + h * 0.9, z + h * 0.985, 0.01, mats["ink"], crest)
    zt = z + h
    ang = turn + PI / sides
    if lift:
        zt += lift
    _face(s, [(x + ap * 0.99 * math.cos(TAU * k / sides + ang), y + ap * 0.99 * math.sin(TAU * k / sides + ang), z + h - 0.02) for k in range(sides)], tone)
    ro = r
    if eave:  # {out, drop, t}
        o, dr, th = eave["out"], eave["drop"], eave.get("t", 0.12)
        _spin(s, x, y, [(r * 0.98, zt - 0.01), (r + o, zt - dr), (r + o, zt - dr + th), (r * 0.98, zt + th + 0.05), (r * 0.98, zt + th + 0.12)], eave.get("tone", tone), sides, turn=ang, smooth=False)
        zt += th + 0.12
    if drum:  # [radius, height]
        _spin(s, x, y, [(ro * 0.98, zt), (drum[0], zt), (drum[0], zt + drum[1])], tone, sides if drum[0] > 1 else dome_sides, turn=ang, smooth=False)
        zt += drum[1]
    if dome:  # knots relative to zt
        line = _smoothed(dome, 3 if dome_sides > 12 else 2)
        if drum:
            _spin(s, x, y, [(drum[0], zt), (dome[0][0] * 0.99, zt + dome[0][1])], tone, sides if drum[0] > 1 else dome_sides, turn=ang, smooth=False)
        _spin(s, x, y, [(a, zt + b) for a, b in line], dome_tone, dome_sides, scale=scale)
        top = zt + dome[-1][1]
        if lotus:  # [radius, foot height over zt, top radius, top height over zt, petals]
            _lotus(s, x, y, lotus[0], zt + lotus[1], lotus[2], zt + lotus[3], lotus[5] if len(lotus) > 5 else dome_tone, int(lotus[4]), rim=lotus[0] * 0.13, dark=mats.get("rim"))
            top = zt + lotus[3]
        if finial:
            _finial(s, x, y, top - 0.02, finial, mats.get("metal", "#5a4d3a"), 8 if finial > 1.8 else 5, crescent=finial > 1.8)


@_g()
def tajm_kiosk(s, r, h, spring, apex, w, at=((0, 0),), t=0.3, sides=8, lobes=0, eave=None, drum=None, dome=None, lotus=None, finial=None, rail=0.0, n=8,
               dome_sides=16, scale=1.0, tones=None, dome_tone="wall", turn_deg=0.0, plinth=None, crest=None, per=1):
    """An open domed kiosk (chhatri) on arches, its floor at z = 0: once at the part's origin, or a row of them at each [x, y] of `at`.

    `r` is the radius to the outer corners, `h` the wall top; `eave` {out, drop, t}, `drum` [radius, height], `dome` [[radius, height over the drum], ...],
    `lotus` [radius, foot, top radius, top, petals], `finial` its height; `per` arches stand on each side.
    """
    for x, y in at:
        _kiosk(s, x, y, 0, _mats(tones), r, h, spring, apex, w, t, sides, lobes, eave, drum, dome, lotus, finial, 0, rail, n, dome_sides, scale, "wall", dome_tone,
               math.radians(turn_deg), plinth, 0, crest, 0.0, per)


@_g()
def tajm_dome(s, knots, sides=48, scale=2.0, steps=3, bands=(), lotus=None, finial=None, tones=None, foot=None, dome_tone="wall", crescent=True, ropes=()):
    """A great onion dome with its drum: `knots` [[radius, height], ...] from the drum's foot to the crown, joined by a smooth line above `foot`
    (the drum below it is straight). `bands` of inlay [height, height, count, kind] lie on it, `ropes` [height, radius out, thickness] stand out of it.
    `lotus` [radius, z, top radius, z, petals], `finial` [z, height]."""
    mats = _mats(tones)
    foot = knots[0][1] if foot is None else foot
    low = [tuple(k) for k in knots if k[1] < foot - 1e-6]
    high = [k for k in knots if k[1] >= foot - 1e-6]
    if low:
        _spin(s, 0, 0, low + [tuple(high[0])], "wall", sides, scale=1.0, smooth=True)
    line = _smoothed(high, steps)
    _spin(s, 0, 0, line, dome_tone, sides, scale=scale)
    whole = low + line
    for b in bands:
        z0, z1, n, kind = b[:4]
        at = _round(0, 0, 0, slope=lambda v: _radius(whole, v))
        d = b[4] if len(b) > 4 else 0.03
        if kind == "line":
            m = sides * 2
            for k in range(sides):
                a0, a1 = TAU * k / sides + PI / 2, TAU * (k + 1) / sides + PI / 2
                _face(s, [at(a0, z0, d), at(a1, z0, d), at(a1, z1, d), at(a0, z1, d)], mats["band"], smooth=True)
        else:
            _crest(s, at, 0, TAU, z0, z1, d, mats["band"], TAU / n, kind)
    for z, o, th in ropes:
        r = _radius(whole, z)
        _spin(s, 0, 0, [(r - 0.02, z - th / 2), (r + o, z - th / 4), (r + o, z + th / 4), (r - 0.02, z + th / 2)], "wall", sides)
    if lotus:
        _lotus(s, 0, 0, lotus[0], lotus[1], lotus[2], lotus[3], dome_tone, int(lotus[4]), rim=lotus[5] if len(lotus) > 5 else lotus[0] * 0.1, dark=mats.get("rim"))
    if finial:
        _finial(s, 0, 0, finial[0], finial[1], mats.get("metal", "#5a4d3a"), 12, crescent)


@_g()
def tajm_minaret(s, stages, balconies, kiosk, foot=None, sides=24, joint=None, tones=None, scale=1.0, door=None, joint_w=0.03):
    """A tapering round tower at the part's origin: `stages` [[z0, radius, z1, radius], ...], a balcony on brackets over each one:
    `balconies` [{z (its floor), out, h (rail), brackets, deep (bracket height)}], and a domed `kiosk` {z, ...as tajm_kiosk}. `foot` is a molded
    octagonal base {r, z0, z1}. `joint` draws the dark joints between its courses, [course height, blocks round it]."""
    mats = _mats(tones)
    if foot:
        _spin(s, 0, 0, [(foot["r"], foot["z0"]), (foot["r"], foot["z1"])], "wall", 8, cap=True, turn=PI / 8, smooth=False)
    for z0, r0, z1, r1 in stages:
        _spin(s, 0, 0, [(r0, z0), (r1, z1)], "wall", sides, scale=scale)
        if joint:
            c, m = joint
            n = max(1, round((z1 - z0) / c))
            at = _round(0, 0, 0, slope=lambda v: (r0 + (r1 - r0) * (v - z0) / (z1 - z0)))
            for k in range(1, n):
                z = z0 + (z1 - z0) * k / n
                _spin(s, 0, 0, [(at(0, z - joint_w / 2)[1] * -1 + 0.007, z - joint_w / 2), (at(0, z + joint_w / 2)[1] * -1 + 0.007, z + joint_w / 2)], mats["line"], sides)
            for k in range(n):
                za, zb = z0 + (z1 - z0) * k / n + joint_w, z0 + (z1 - z0) * (k + 1) / n - joint_w
                for j in range(int(m)):
                    a = TAU * (int(j * sides / m) + 0.5) / sides + (PI / m if k % 2 else 0) * 0 + (TAU / sides * (sides // m // 2) if k % 2 else 0)
                    a += PI / 2
                    g = math.cos(PI / sides)
                    w = joint_w / 2 / r0
                    _face(s, [(( _r(r0, r1, z0, z1, z) * g + 0.007) * math.sin(q), -(_r(r0, r1, z0, z1, z) * g + 0.007) * math.cos(q), z) for q, z in ((a - w, za), (a + w, za), (a + w, zb), (a - w, zb))], mats["line"])
    for b in balconies:
        z, o, h, deep = b["z"], b["out"], b["h"], b["deep"]
        r = min((_r(a[1], a[3], a[0], a[2], z - deep) for a in stages if a[0] - 1e-6 <= z - deep <= a[2] + 1e-6), default=stages[-1][3])
        R = r + o
        _spin(s, 0, 0, [(r - 0.02, z - deep), (r + o * 0.25, z - deep * 0.8), (r + o * 0.3, z - deep * 0.55), (r + o * 0.3, z - 0.14)], "wall", sides)
        _spin(s, 0, 0, [(r + o * 0.3, z - 0.14), (R, z - 0.14), (R, z), (R - 0.02, z), (R - 0.02, z + h), (R - 0.16, z + h), (R - 0.16, z), (r - 0.4, z)], "wall", sides, smooth=False)
        m = int(b["brackets"])
        for k in range(m):
            a = TAU * (k + 0.5) / m
            c, n = math.cos(a), math.sin(a)
            w = r * PI / m * 0.42
            prof = [(r + o * 0.22, z - deep * 0.7), (r + o * 0.6, z - deep * 0.5), (r + o * 0.75, z - 0.3), (r + o * 0.95, z - 0.145), (r + o * 0.2, z - 0.145)]
            for e in (-w, w):
                _face(s, [(q * c - e * n, q * n + e * c, v) for q, v in prof], "wall")
            for (qa, va), (qb, vb) in zip(prof[:3], prof[1:4]):
                _face(s, [(qa * c + w * n, qa * n - w * c, va), (qa * c - w * n, qa * n + w * c, va), (qb * c - w * n, qb * n + w * c, vb), (qb * c + w * n, qb * n - w * c, vb)], "wall")
        if b.get("inlay"):
            _crest(s, _round(0, 0, R * math.cos(PI / sides)), 0, TAU, z + 0.15, z + h - 0.12, 0.0 + 0.012 + R * (1 - math.cos(PI / sides)), mats["band"], TAU / b["inlay"], "diamond")
    if door:  # {z0, z1, w}: a dark doorway at the foot, facing `deg`
        for q in door:
            at = _plane(*[(stages[0][1] + 0.03) * v for v in (math.sin(math.radians(q["deg"])), -math.cos(math.radians(q["deg"])))], q["deg"])
            _poly(s, at, _hole(0, q["z0"], q["z0"] + (q["z1"] - q["z0"]) * 0.7, q["z1"], q["w"] / 2, n=6), [], 0, mats["dark"])
    k = dict(kiosk)
    z = k.pop("z")
    _kiosk(s, 0, 0, z, mats, **k)


def _r(r0, r1, z0, z1, z):
    return r0 + (r1 - r0) * (z - z0) / (z1 - z0)


# ------------------------------------------------------------------------------------------------------- floors, boxes, rings, water

@_g()
def tajm_slab(s, outline, z0, z1, holes=(), strips=(), tones=None, sides=True, tone="wall", low=False):
    """A flat floor or roof of any outline [[x, y], ...] with holes, from z0 to z1. `strips` are lines and fields laid on it: [x0, y0, x1, y1, tone, up]."""
    flat = lambda u, v, d=0.0: (u, v, d)
    _poly(s, flat, outline, [list(map(tuple, h)) for h in holes], z1, tone)
    if low:
        _poly(s, flat, outline, [list(map(tuple, h)) for h in holes], z0, tone)
    if sides:
        for r in [outline, *holes]:
            for a, b in zip(r, r[1:] + r[:1]):
                _face(s, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], tone)
    for q in strips:
        _face(s, [(q[0], q[1], z1 + q[5]), (q[2], q[1], z1 + q[5]), (q[2], q[3], z1 + q[5]), (q[0], q[3], z1 + q[5])], q[4])


@_g()
def tajm_tiles(s, x0, y0, x1, y1, z, size, tones, kind="star", skip=()):
    """A floor pattern of inlaid stone laid over a slab: "star" (eight-pointed stars), "check" or "hex". `skip` leaves out boxes [x0, y0, x1, y1]."""
    nx, ny = max(1, round((x1 - x0) / size)), max(1, round((y1 - y0) / size))
    px, py = (x1 - x0) / nx, (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            cx, cy = x0 + (i + 0.5) * px, y0 + (j + 0.5) * py
            if any(a - px / 2 < cx < c + px / 2 and b - py / 2 < cy < d + py / 2 for a, b, c, d in skip):
                continue
            if kind == "star":
                r = min(px, py) * 0.5
                _face(s, [(cx + (r if k % 2 == 0 else r * 0.62) * math.cos(PI * k / 8), cy + (r if k % 2 == 0 else r * 0.62) * math.sin(PI * k / 8), z) for k in range(16)], tones[0])
                if len(tones) > 1:
                    _face(s, [(cx + r * 0.4 * math.cos(PI * k / 4 + PI / 8), cy + r * 0.4 * math.sin(PI * k / 4 + PI / 8), z + 0.006) for k in range(8)], tones[1])
            elif kind == "check":
                if (i + j) % 2:
                    _face(s, [(cx - px / 2, cy - py / 2, z), (cx + px / 2, cy - py / 2, z), (cx + px / 2, cy + py / 2, z), (cx - px / 2, cy + py / 2, z)], tones[0])
            else:
                _face(s, [(cx + px * 0.42 * math.cos(PI * k / 3), cy + py * 0.42 * math.sin(PI * k / 3), z) for k in range(6)], tones[0])


@_g()
def tajm_boxes(s, boxes):
    """Plain blocks: [x0, y0, z0, x1, y1, z1, tone, sides left out (w e s n b t)]."""
    for b in boxes:
        _box(s, *b[:6], b[6] if len(b) > 6 else "wall", b[7] if len(b) > 7 else "")


@_g()
def tajm_steps(s, x0, x1, y0, y1, z0, z1, n, rise_to="N", foot=0.3, sides=True):
    """A straight flight between two walls or free: from z0 at one end up to z1 at the end that lies toward `rise_to` (N or S, E or W)."""
    along_y = rise_to in "NS"
    a0, a1 = (y0, y1) if along_y else (x0, x1)
    up = rise_to in "NE"
    pts = []
    for k in range(n):
        q0, q1 = (a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n) if up else (a1 + (a0 - a1) * k / n, a1 + (a0 - a1) * (k + 1) / n)
        pts += [(q0, z0 + (z1 - z0) * k / n), (q0, z0 + (z1 - z0) * (k + 1) / n), (q1, z0 + (z1 - z0) * (k + 1) / n)]
    b0, b1 = (x0, x1) if along_y else (y0, y1)
    P = (lambda b, a, z: (b, a, z)) if along_y else (lambda b, a, z: (a, b, z))
    for p, q in zip(pts, pts[1:]):
        _face(s, [P(b0, *p), P(b1, *p), P(b1, *q), P(b0, *q)], "wall")
    if sides:
        low = [(pts[-1][0], z0 - foot), (pts[0][0], z0 - foot)]
        for b in (b0, b1):
            _face(s, [P(b, *p) for p in pts + low], "wall")


@_g()
def tajm_ring(s, sides, storeys, tones=None, turn_deg=0.0, faces=None, top=None, at=((0, 0),)):
    """A many-sided tower, one storey over another: each {r (to the corners), z0, z1, arch {w, sill, spring, apex, depth, open, back, panel, ...}, frames,
    lines, crests, panels, moldings, rail {out, h}}. `faces` keeps only those numbers. `top` {z, ...} is a kiosk, as tajm_kiosk."""
    mats = _mats(tones)
    for x, y in at:
        for q in storeys:
            ap, half = q["r"] * math.cos(PI / sides), q["r"] * math.sin(PI / sides)
            for k in range(sides):
                if faces and k not in faces:
                    continue
                deg = 360 * k / sides + turn_deg
                a = math.radians(deg)
                w = {"u0": -half, "u1": half, "z0": q["z0"], "z1": q["z1"], "tone": q.get("tone", "wall")}
                if q.get("arch"):
                    w["arches"] = [{"at": 0, **q["arch"]}]
                for name in ("frames", "lines", "panels", "moldings", "crests", "frame_tone", "merlons"):
                    if name in q:
                        w[name] = q[name]
                _strip(s, _plane(x + ap * math.sin(a), y - ap * math.cos(a), deg), w, mats)
            ang = math.radians(turn_deg) + PI / 2 + PI / sides
            if q.get("cap", True):
                _face(s, [(x + q["r"] * math.cos(TAU * k / sides + ang), y + q["r"] * math.sin(TAU * k / sides + ang), q["z1"]) for k in range(sides)], q.get("tone", "wall"))
            if q.get("rail"):  # a ledge with a parapet round the storey's top
                o, h = q["rail"]["out"], q["rail"]["h"]
                R = q["r"] + o
                t = q["rail"].get("tone", "wall")
                _spin(s, x, y, [(q["r"] * 0.99, q["z1"] - o * 0.8), (R, q["z1"] - 0.12), (R, q["z1"] + h), (R - 0.15, q["z1"] + h), (R - 0.15, q["z1"] + 0.01)], t, sides, turn=ang, smooth=False)
        if top:
            k = dict(top)
            z = k.pop("z")
            _kiosk(s, x, y, z, mats, turn=math.radians(turn_deg), **k)


@_g()
def tajm_run(s, length, z0, z1, thickness, merlon=None, coping=None, arches=None, tones=None, faces="sn"):
    """A free-standing garden wall along +x from the origin, its middle line at y = 0, with pointed battlements [height, pitch] and, if wanted,
    a row of flat blind arches {pitch, w, sill, spring, apex, depth} on its faces."""
    mats = _mats(tones)
    t = thickness / 2
    for side in "sn":
        at = _plane(0, -t, 0) if side == "s" else _plane(length, t, 180)
        w = {"u0": 0, "u1": length, "z0": z0, "z1": z1}
        if arches and side in faces:
            n = max(1, int(length / arches["pitch"]))
            p = length / n
            w["arches"] = [{k: v for k, v in {**arches, "at": (i + 0.5) * p, "flat": True, "n": 6, "m": 1}.items() if k != "pitch"} for i in range(n)]
        _strip(s, at, w, mats)
    for x in (0, length):
        _face(s, [(x, -t, z0), (x, t, z0), (x, t, z1), (x, -t, z1)], "wall")
    _face(s, [(0, -t, z1), (length, -t, z1), (length, t, z1), (0, t, z1)], "wall")
    if coping:
        _box(s, 0.01, -t - 0.08, z1 - coping, length - 0.01, t + 0.08, z1 + 0.02, "wall")
    if merlon:
        _strip_merlons(s, length, z1 + (0.02 if coping else 0), merlon, 0.22)


def _strip_merlons(s, length, z, merlon, t):
    h, p = merlon
    n = max(1, round(length / p))
    p = length / n
    for k in range(n):
        c = (k + 0.5) * p
        g = [(c - p * 0.4, z), (c + p * 0.4, z), (c + p * 0.4, z + h * 0.5), (c, z + h), (c - p * 0.4, z + h * 0.5)]
        for y in (-t, t):
            _face(s, [(u, y, v) for u, v in g], "wall")
        for i in (1, 2, 3, 4):
            a, b = g[i], g[(i + 1) % 5]
            _face(s, [(a[0], -t, a[1]), (b[0], -t, b[1]), (b[0], t, b[1]), (a[0], t, a[1])], "wall")


@_g()
def tajm_pool(s, outline, rim, z_rim, z_water, z_bed, water="#3f5350", inner=None, jets=(), jet_tone="#c9b9a4"):
    """A basin or channel: a stone rim of width `rim` round the inside edge `outline`, water, and `jets` [x, y] for small fountain heads."""
    n = len(outline)
    cx, cy = sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n
    out = []
    for i, p in enumerate(outline):
        a, b = outline[i - 1], outline[(i + 1) % n]
        e0, e1 = (p[0] - a[0], p[1] - a[1]), (b[0] - p[0], b[1] - p[1])
        l0, l1 = math.hypot(*e0), math.hypot(*e1)
        n0, n1 = (e0[1] / l0, -e0[0] / l0), (e1[1] / l1, -e1[0] / l1)
        k = 1 + n0[0] * n1[0] + n0[1] * n1[1]
        out.append((p[0] + rim * (n0[0] + n1[0]) / k, p[1] + rim * (n0[1] + n1[1]) / k))
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = outline[i], outline[j], out[j], out[i]
        _face(s, [(*a, z_rim), (*b, z_rim), (*c, z_rim), (*d, z_rim)], "wall")
        _face(s, [(*d, z_bed), (*c, z_bed), (*c, z_rim), (*d, z_rim)], "wall")
        _face(s, [(*a, z_bed), (*b, z_bed), (*b, z_rim), (*a, z_rim)], inner or "wall")
    _poly(s, lambda u, v, d=0.0: (u, v, d), outline, [], z_water, water)
    for x, y in jets:
        _spin(s, x, y, [(0.1, z_water - 0.05), (0.07, z_water + 0.2), (0.12, z_water + 0.3), (0.05, z_water + 0.42), (0.0, z_water + 0.55)], jet_tone, 6)


# --------------------------------------------------------------------------------------------------------------- inside the tomb

@_g()
def tajm_vault(s, knots, sides=48, steps=2, net=0, tones=None, sun=None, out=None):
    """A dome seen from inside: `knots` [[radius, height], ...] from its foot to the crown, a raised net over its lower `net` rows and a `sun`
    [radius, rays, tone] at the crown."""
    mats = _mats(tones)
    line = _smoothed(knots, steps)
    _spin(s, 0, 0, line, "wall", sides)
    for i in range(min(net, len(line) - 2)):
        for k in range(sides):
            for e in ((k, k + 1), (k + 1, k)):
                P, Q = [((r - 0.03) * math.cos(TAU * j / sides), (r - 0.03) * math.sin(TAU * j / sides), z - 0.012) for (r, z), j in ((line[i], e[0]), (line[i + 1], e[1]))]
                _face(s, [(*P[:2], P[2] - 0.03), (*Q[:2], Q[2] - 0.03), (*Q[:2], Q[2] + 0.03), (*P[:2], P[2] + 0.03)], mats["net"])
    if sun:
        z = line[-1][1] - 0.06
        for k in range(int(sun[1])):
            a, w = TAU * k / sun[1], PI / sun[1] * 0.6
            zr = [p for p in line if p[0] <= sun[0] * 1.3]
            zz = _radius([(b, a_) for a_, b in line][::-1], sun[0]) - 0.05
            _face(s, [(0.35 * math.cos(a - w), 0.35 * math.sin(a - w), z), (0.35 * math.cos(a + w), 0.35 * math.sin(a + w), z), (sun[0] * math.cos(a), sun[0] * math.sin(a), zz)], sun[2])


@_g()
def tajm_screen(s, ap, base, panel, band, h, post_top, sides=8, panels=3, post=0.13, t=0.09, gate=None, doors=(0,), tones=None, pierced=True, cells=(6, 8)):
    """The screen round the tombs: `sides` walls at `ap` from the middle, each `panels` pierced slabs from height `base` to `panel`, an inlaid band to
    `band`, an open cresting to `h`, corner posts with small finials to `post_top`. `gate` {w, h, top, arch_w, arch} is the taller frame standing in the
    middle of the sides named in `doors` (open) and `gate["shut"]` (a pierced disc in it)."""
    mats = _mats(tones)
    half, r = ap * math.tan(PI / sides), ap / math.cos(PI / sides)

    def finial(at, u, z, top, w):
        x, y, _ = at(u, z, 0)
        k = top - z
        _spin(s, x, y, [(w * 0.8, z), (w * 0.35, z + k * 0.16), (w * 0.8, z + k * 0.34), (w * 0.75, z + k * 0.48), (w * 0.25, z + k * 0.6), (w * 0.4, z + k * 0.7), (0, top)], "wall", 8)

    def leafy(at, u0, u1, z0, z1):  # an inlaid band on both faces of a bar
        for d in (t / 2 + 0.008, -t / 2 - 0.008):
            _crest(s, at, u0, u1, z0, z1, d, mats["vine"], 0.17, "diamond")

    def net(at, u0, u1, z0, z1):
        if not pierced:
            _bar(s, at, u0, z0, u1, z1, t / 4, "wall")
            return
        cx, cy = max(2, round((u1 - u0) / 0.2)), max(2, round((z1 - z0) / 0.2))
        pu, pv = (u1 - u0) / cx, (z1 - z0) / cy
        for i in range(cx):
            for m in range(cy):
                c, v = u0 + (i + 0.5) * pu, z0 + (m + 0.5) * pv
                for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                    _face(s, [at(c + sx * pu / 2, v + sy * pv / 2), at(c + sx * pu * 0.1, v + sy * pv / 2), at(c + sx * pu * 0.27, v + sy * pv * 0.27), at(c + sx * pu / 2, v + sy * pv * 0.1)], "wall")

    def crest(at, u0, u1, z0, z1):  # open cresting: small vases under a rail
        _bar(s, at, u0, z1 - 0.05, u1, z1, t / 2, "wall")
        n = max(2, round((u1 - u0) / 0.24))
        for j in range(n):
            c, q, k = u0 + (u1 - u0) * (j + 0.5) / n, (u1 - u0) / n, z1 - 0.05 - z0
            pts = [(-0.12, 0), (0.12, 0), (0.36, 0.45), (0.14, 0.75), (0.26, 1), (-0.26, 1), (-0.14, 0.75), (-0.36, 0.45)]
            _face(s, [at(c + a * q, z0 + b * k, 0.0) for a, b in pts], "wall")
            _face(s, [at(c + a * q * 0.4, z0 + (0.25 + b * 0.4) * k, 0.01) for a, b in pts], mats["flower"])
    for k in range(sides):
        a = TAU * k / sides
        at = _plane(ap * math.sin(a), -ap * math.cos(a), 360 * k / sides)
        cor = _plane(r * math.sin(a + PI / sides), -r * math.cos(a + PI / sides), 360 * (k + 0.5) / sides)
        _bar(s, cor, -post / 2, 0, post / 2, h + 0.03, post / 2, "wall")
        finial(cor, 0, h + 0.03, post_top, post / 2)
        e = half - post * 0.5
        shut = gate and k in gate.get("shut", ())
        gated = gate and (k in doors or shut)
        spans = [(-e, e)] if not gated else [(-e, -gate["w"] / 2), (gate["w"] / 2, e)]
        for a0, a1 in spans:
            n = max(1, round((a1 - a0) / (2 * e / panels)))
            _bar(s, at, a0, 0, a1, base, t / 2 + 0.015, "wall")
            _bar(s, at, a0, panel, a1, band, t / 2, "wall")
            leafy(at, a0 + 0.02, a1 - 0.02, panel + 0.03, band - 0.03)
            leafy(at, a0 + 0.02, a1 - 0.02, base * 0.2, base * 0.8) if False else None
            crest(at, a0, a1, band, h)
            for j in range(n):
                u0, u1 = a0 + (a1 - a0) * j / n, a0 + (a1 - a0) * (j + 1) / n
                for u, w in ((u0, 1), (u1, -1)):
                    x, y = sorted((u, u + w * 0.05))
                    _bar(s, at, x, base, y, panel, t / 2, "wall")
                net(at, u0 + 0.05, u1 - 0.05, base, panel)
        if gated:
            w, top = gate["w"] / 2, gate["h"]
            for u in (-w, w):
                _bar(s, at, u - post / 2, 0, u + post / 2, top, post / 2 + 0.01, "wall")
                finial(at, u, top, gate["top"], post / 2)
                for d in (post / 2 + 0.018, -post / 2 - 0.018):
                    n = int(top / 0.22)
                    for i in range(n):
                        z = top * (i + 0.5) / n
                        _face(s, [at(u + x, z + y, d) for x, y in ((-0.03, 0), (0, -0.07), (0.03, 0), (0, 0.07))], mats["vine"] if i % 2 else mats["flower"])
            x = w - post / 2
            ring = _hole(0, 0.0, gate["arch"] - gate["arch_w"] / 2, gate["arch"], gate["arch_w"] / 2, n=12)
            z1 = gate["arch"] + 0.16
            low = [(-x, 0), ring[0], *ring[:1:-1], ring[1], (x, 0), (x, z1), (-x, z1)]
            for d in (t / 2, -t / 2):
                _poly(s, at, low, [], d, "wall")
            _reveal(s, at, ring, t / 2, -t / 2, "wall", floor=False)
            for d in (t / 2 + 0.008, -t / 2 - 0.008):
                pr = [(x - 0.03, gate["arch"] - gate["arch_w"] / 2), (x - 0.03, z1 - 0.03), (0.0, z1 - 0.03)] + [(u * 1.06, v + 0.03) for u, v in ring[2:2 + len(ring[2:]) // 2 + 1]][::-1]
                _scrolls(s, at, pr, d, mats["vine"], mats["flower"], 0.05, 0.16, 0.015, 12, mirror=0)
            _bar(s, at, -x, z1 + 0.004, x, z1 + 0.13, t / 2 + 0.012, "wall")
            crest(at, -x, x, z1 + 0.13, top)
            if shut:
                net(at, -gate["arch_w"] / 2, gate["arch_w"] / 2, 0.02, gate["arch"] - gate["arch_w"] / 2)
                n = 16
                R = gate["arch_w"] / 2
                zc = gate["arch"] - R
                for i in range(n):
                    b0, b1 = PI * i / n, PI * (i + 1) / n
                    for f0, f1 in ((0.0, 0.2), (0.45, 0.6), (0.86, 0.98)):
                        _face(s, [at(R * f * math.cos(b), zc + R * f * math.sin(b)) for f, b in ((f0, b0), (f1, b0), (f1, b1), (f0, b1))], "wall")
                    _face(s, [at(R * f * math.cos(b0 + g), zc + R * f * math.sin(b0 + g)) for f, g in ((0.2, 0), (0.86, 0), (0.86, 0.05), (0.2, 0.1))], "wall")


def _bar(s, at, u0, v0, u1, v1, d, mat):
    P = [at(u0, v0, d), at(u1, v0, d), at(u1, v1, d), at(u0, v1, d), at(u0, v0, -d), at(u1, v0, -d), at(u1, v1, -d), at(u0, v1, -d)]
    for f in ((0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7)):
        _face(s, [P[i] for i in f], mat)


@_g()
def tajm_cenotaph(s, steps, tones=None, inlay=True):
    """A cenotaph at the part's origin, long side along y: `steps` [[width, length, z0, z1], ...] from the plinth up, each with a line of inlaid leaves."""
    mats = _mats(tones)
    for i, (w, l, z0, z1) in enumerate(steps):
        x, y = w / 2, l / 2
        _box(s, -x, -y, z0, x, y, z1, "wall", "b")
        if inlay and z1 - z0 > 0.12:
            g = (z1 - z0) * 0.18
            for at, e in ((_plane(0, -y), x), (_plane(0, y, 180), x), (_plane(x, 0, 90), y), (_plane(-x, 0, 270), y)):
                _crest(s, at, -e + 0.06, e - 0.06, z0 + g, z1 - g, 0.008, mats["flower"] if i % 2 else mats["vine"], max(0.14, (z1 - z0) * 0.6), "crest" if i % 2 else "arch")
                for a, b in ((z0 + g * 0.3, z0 + g * 0.6), (z1 - g * 0.6, z1 - g * 0.3)):
                    _rect(s, at, -e + 0.03, a, e - 0.03, b, 0.008, mats["ink"])


@_g()
def tajm_lamp(s, z_top, z, r, tones=None, metal="#7a5f33"):
    """A hanging lamp on a chain: chain from z_top, body of radius r round height z."""
    _spin(s, 0, 0, [(0.02, z + r * 1.4), (0.02, z_top)], metal, 5)
    _spin(s, 0, 0, [(0.02, z - r * 1.3), (r * 0.35, z - r), (r * 0.9, z - r * 0.3), (r, z), (r * 0.8, z + r * 0.45), (r * 0.35, z + r * 0.8), (r * 0.3, z + r * 1.1), (0.02, z + r * 1.45)], metal, 12)


@_g()
def tajm_rail(s, length, h, posts, t=0.14, post=0.22, kind="pierced", z=0.0, cap=True):
    """A low parapet along +x from the origin, its middle line at y = 0: posts, a foot and a hand rail, and between them slabs with a raised frame
    ("panel") or a pierced net ("pierced")."""
    n = max(1, round(length / posts))
    p = length / n
    at = _plane(0, 0)
    for k in range(n + 1):
        c = min(max(k * p, post / 2), length - post / 2)
        _bar(s, at, c - post / 2, z, c + post / 2, z + h * (1.12 if cap else 1.0), post / 2, "wall")
    for k in range(n):
        a, b = max(k * p, post / 2) + post / 2 - 0.02, min((k + 1) * p, length - post / 2) - post / 2 + 0.02
        _bar(s, at, a, z + h * 0.84, b, z + h, t / 2, "wall")
        _bar(s, at, a, z, b, z + h * 0.16, t / 2 + 0.02, "wall")
        if kind == "panel":
            _bar(s, at, a, z + h * 0.14, b, z + h * 0.86, t / 2 - 0.03, "wall")
        else:
            m = max(2, round((b - a) / (h * 0.42)))
            for j in range(m):
                u0, u1, v0, v1 = a + (b - a) * j / m, a + (b - a) * (j + 1) / m, z + h * 0.15, z + h * 0.85
                w = h * 0.045
                cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
                for q in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):  # a diamond of four bars, joined to the corners
                    pass
                d = [(cu, v0), (u1, cv), (cu, v1), (u0, cv)]
                for i in range(4):
                    x, y = d[i], d[(i + 1) % 4]
                    L = math.dist(x, y)
                    nx, ny = -(y[1] - x[1]) / L * w, (y[0] - x[0]) / L * w
                    _face(s, [at(x[0] - nx, x[1] - ny, 0), at(y[0] - nx, y[1] - ny, 0), at(y[0] + nx, y[1] + ny, 0), at(x[0] + nx, x[1] + ny, 0)], "wall")
                for f in ([(u0, v0), (u0 + w, v0), (u0 + w, v1), (u0, v1)], [(u1 - w, v0), (u1, v0), (u1, v1), (u1 - w, v1)]):
                    _face(s, [at(*q, 0.012) for q in f], "wall")


@_g()
def tajm_window(s, items, tones=None, glow=None):
    """Marble window screens standing in openings, seen from both sides: each {at, y, w, sill, spring, apex, cols, rows, bar, thick (every so many bars a
    heavy one), door [width, height] left open in the middle of its foot}. `glow` closes them with a pale lit ground."""
    mats = _mats(tones)
    for q in items:
        at = _plane(0, q["y"])
        ring = _hole(q.get("at", 0), q["sill"], q["spring"], q["apex"], q["w"] / 2)
        us, vs = [p[0] for p in ring], [p[1] for p in ring]
        door = q.get("door")
        for lo, hi, n, up in ((min(us), max(us), q["cols"], True), (min(vs), max(vs), q["rows"], False)):
            for k in range(n + 1):
                heavy = q.get("thick") and k % q["thick"] == 0
                w = q["bar"] / 2 * (2.4 if heavy or k in (0, n) else 1)
                c = min(max(lo + (hi - lo) * k / n, lo + w), hi - w)
                got = _span(ring, u=c) if up else _span(ring, v=min(c, hi - 1e-3))
                if not got:
                    continue
                a, b = got
                d = (0.05 if heavy else 0.03) + (0.006 if up else 0)
                runs = [(a, b)]
                if door:
                    if up and abs(c - q.get("at", 0)) < door[0] / 2:
                        runs = [(max(a, q["sill"] + door[1]), b)]
                    elif not up and c < q["sill"] + door[1]:
                        runs = [(a, q.get("at", 0) - door[0] / 2), (q.get("at", 0) + door[0] / 2, b)]
                for a, b in runs:
                    if up:
                        _bar(s, at, c - w, a, c + w, b, d, "wall")
                    else:
                        _bar(s, at, a, c - w, b, c + w, d, "wall")
        if door:
            x, h = door[0] / 2, q["sill"] + door[1]
            for u in (-x, x):
                _bar(s, at, u - 0.09, q["sill"], u + 0.09, h, 0.09, "wall")
            _bar(s, at, -x - 0.09, h, x + 0.09, h + 0.2, 0.085, "wall")
        if glow:
            _poly(s, at, ring, [], 0, glow)


@_g()
def tajm_tunnel(s, parts, tones=None):
    """A way through thick walls along y, seen from inside: `parts` [{y0, y1, w, z0, spring, apex}, ...] in order, each with an arched ceiling; where the
    width or height changes the step is closed. `ends` of a part [bool, bool] close it altogether at y0 or y1. No floor: the building's floor runs through."""
    at = lambda y: (lambda u, v, d=0.0: (u, y + d, v))
    rings = [_hole(0, q["z0"], q["spring"], q["apex"], q["w"] / 2, n=10) for q in parts]
    for q, r in zip(parts, rings):
        _reveal(s, at(0), r, q["y0"], q["y1"], q.get("tone", "wall"), floor=bool(q.get("floor")))
        e = q.get("ends", (False, False))
        for y, on in ((q["y0"], e[0]), (q["y1"], e[1])):
            if on:
                _poly(s, at(y), r, [], 0, q.get("tone", "wall"))
    for (p, a), (q, b) in zip(zip(parts, rings), list(zip(parts, rings))[1:]):
        big, small = (a, b) if p["w"] > q["w"] else (b, a)
        low = [big[0], small[0], *small[:1:-1], small[1], *big[1:]]
        _poly(s, at(p["y1"]), low, [], 0, "wall")


@_g()
def tajm_ledge(s, ap, r, z, sides=8, steps=6):
    """The flat ring that closes the corners between a many-sided room (`ap` from middle to side) and the round foot of its dome (radius r)."""
    rows = [[], []]
    n = sides * steps
    for k in range(n + 1):
        a = TAU * k / n
        d = (a + PI / sides) % (TAU / sides) - PI / sides
        R = ap / math.cos(d)
        rows[0].append((R * math.sin(a), -R * math.cos(a), z))
        rows[1].append((r * math.sin(a), -r * math.cos(a), z + 0.001))
    _grid(s, rows, "wall", smooth=False)


@_g()
def tajm_railring(s, ap, h, posts=2, sides=8, t=0.12, floor=None):
    """A low pierced railing round a many-sided gallery, `ap` from its middle to each side, with `posts` bays a side."""
    half = ap * math.tan(PI / sides)
    draw = tajm_rail_plain
    for k in range(sides):
        start = len(s.verts)
        draw(s, 2 * half - 0.02, h, 2 * half / posts, t)
        a = TAU * k / sides
        c, n = math.cos(a), math.sin(a)
        s.verts[start:] = [((x - half + 0.01) * c + (ap - y) * n, (x - half + 0.01) * n - (ap - y) * c, z) for x, y, z in s.verts[start:]]


def tajm_rail_plain(s, length, h, posts, t):
    n = max(1, round(length / posts))
    p, at, post = length / n, _plane(0, 0), 0.2
    for k in range(n):
        c = min(max(k * p, post / 2), length - post / 2)
        _bar(s, at, c - post / 2, 0, c + post / 2, h * 1.12, post / 2, "wall")
        a, b = c + post / 2 - 0.02, (k + 1) * p - (post / 2 if k == n - 1 else post / 2) + 0.02
        _bar(s, at, a, h * 0.84, b, h, t / 2, "wall")
        _bar(s, at, a, 0, b, h * 0.16, t / 2 + 0.02, "wall")
        m = max(2, round((b - a) / (h * 0.42)))
        for j in range(m):
            u0, u1, v0, v1, w = a + (b - a) * j / m, a + (b - a) * (j + 1) / m, h * 0.15, h * 0.85, h * 0.045
            d = [((u0 + u1) / 2, v0), (u1, (v0 + v1) / 2), ((u0 + u1) / 2, v1), (u0, (v0 + v1) / 2)]
            for i in range(4):
                x, y = d[i], d[(i + 1) % 4]
                L = math.dist(x, y)
                nx, ny = -(y[1] - x[1]) / L * w, (y[0] - x[0]) / L * w
                _face(s, [at(x[0] - nx, x[1] - ny, 0), at(y[0] - nx, y[1] - ny, 0), at(y[0] + nx, y[1] + ny, 0), at(x[0] + nx, x[1] + ny, 0)], "wall")


@_g()
def tajm_finial(s, z, h, sides=12):
    """The metal finial of the main dome: bell, balls, crescent and point, `h` tall from height z."""
    _finial(s, 0, 0, z, h, "wall", sides)


@_g()
def tajm_gallery(s, length, n, h, depth, w, eave, dome, dome_tone="wall", dark="#5a4d3a"):
    """A row of `n` open arches along +x from the origin (front at y = 0, `depth` deep toward +y), under one eave and as many small domes:
    `dome` [radius, height, finial]."""
    p = length / n
    top = h * 0.9
    for y, sgn in ((0.0, 1), (depth, -1)):
        at = (lambda u, v, d=0.0, y=y, sgn=sgn: (u, y - sgn * d, v))
        rings = [_hole((k + 0.5) * p, 0.0, h * 0.6, h * 0.83, w / 2, n=6, lobes=5) for k in range(n)]
        for d in (0.0, -0.22):
            low = [(0, 0)] + [q for r in rings for q in (r[0], *r[:1:-1], r[1])] + [(length, 0), (length, top), (0, top)]
            _poly(s, at, low, [], d, "wall")
        for r in rings:
            _reveal(s, at, r, 0, -0.22, "wall", floor=False)
        e = [at(-0.0, top - 0.02), at(length, top - 0.02), at(length, top - eave * 0.35, eave), at(0, top - eave * 0.35, eave)]
        _face(s, e, "wall")
        _face(s, [(x, y_, z + 0.09) for x, y_, z in e], "wall")
        _face(s, [e[3], e[2], (*e[2][:2], e[2][2] + 0.09), (*e[3][:2], e[3][2] + 0.09)], "wall")
    for x in (0, length):
        _face(s, [(x, 0, 0), (x, depth, 0), (x, depth, h), (x, 0, h)], "wall")
    _box(s, 0, 0, top, length, depth, h, "wall", "we")
    r, z, f = dome
    for k in range(n):
        x, y = (k + 0.5) * p, depth / 2
        _spin(s, x, y, [(r * 0.8, h), (r * 0.8, h + z * 0.12), (r, h + z * 0.36), (r * 0.93, h + z * 0.58), (r * 0.58, h + z * 0.83), (0.03, h + z)], dome_tone, 12)
        _spin(s, x, y, [(0.05, h + z * 0.95), (0.12, h + z + f * 0.3), (0.03, h + z + f * 0.5), (0.08, h + z + f * 0.65), (0, h + z + f)], dark, 5)


@_g()
def tajm_scaffold(s, rings, n, levels, tall=2.0, r=0.06):
    """A cage of poles round a dome: `n` uprights through the `rings` [[radius, height], ...], `levels` rounds of level poles and some diagonals; the
    uprights end raggedly up to `tall` above the last ring."""
    def rad(z):
        return _radius(rings, z)

    def pole(p, q, w=r):
        a = (q[0] - p[0], q[1] - p[1], q[2] - p[2])
        L = math.sqrt(sum(c * c for c in a)) or 1
        u = (-a[1] / L, a[0] / L, 0.0) if abs(a[2]) < L * 0.9 else (1.0, 0.0, 0.0)
        v = (0.0, 0.0, 1.0) if abs(a[2]) < L * 0.9 else (0.0, 1.0, 0.0)
        k = [tuple(w * (math.cos(TAU * i / 3) * u[j] + math.sin(TAU * i / 3) * v[j]) for j in range(3)) for i in range(3)]
        for i in range(3):
            b, c = k[i], k[(i + 1) % 3]
            _face(s, [tuple(p[j] + b[j] for j in range(3)), tuple(p[j] + c[j] for j in range(3)), tuple(q[j] + c[j] for j in range(3)), tuple(q[j] + b[j] for j in range(3))], "wall")
    P = lambda k, z: (rad(z) * math.cos(TAU * k / n), rad(z) * math.sin(TAU * k / n), z)
    z0, z1 = rings[1][1], rings[-1][1]
    for k in range(n):
        for (ra, za), (rb, zb) in zip(rings, rings[1:]):
            pole(P(k, za), P(k, zb))
        e = P(k, z1)
        pole(e, (e[0] * 0.99, e[1] * 0.99, z1 + tall * (0.3 + 0.7 * (math.sin(k * 12.9898) * 43758.5453 % 1))))
    zs = [z0 + (z1 - z0) * i / (levels - 1) for i in range(levels)]
    for i, z in enumerate(zs):
        for k in range(n):
            pole(P(k, z), P(k + 1, z), r * 0.8)
            if i < levels - 1 and (k + i) % 6 == 0:
                pole(P(k, z), P(k + 1, zs[i + 1]), r * 0.8)
