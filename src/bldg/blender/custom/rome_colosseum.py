"""The Colosseum, Rome (rome-colosseum): this building's own generators.

Everything is laid out on one oval. `oval` is {a, b, n} : the half axes of the outer face and the number of bays (an
optional `r` draws it from four arcs with that end radius instead of a true ellipse; `wx`, `wy` widen the bays on the
long and the short axis). A place is given as (u, d, z): u counts bays, 0 the middle of the bay at the +x end, going
round through +y (n/4), -x (n/2) and -y (3n/4), so piers stand at the halves; d is the distance inward from the outer
face, square to it, so every ring is a parallel curve and every radial wall runs straight in; z is the height.
Within a bay every ring is straight: the bends fall on the pier lines, behind the columns.
A part is any run of bays [first, last]; the ruin and the whole building share the bays that stand in both.
"""
import math

from ..generators import generator

B = "rome-colosseum"
_OVALS = {}


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


def _rand(*key):
    """The same key always gives the same number from 0 to 1."""
    n = math.sin(sum(k * w for k, w in zip(key, (12.9898, 78.233, 37.719, 4.581, 91.17)))) * 43758.5453
    return n - math.floor(n)


class _Oval:
    def __init__(self, a, b, n=80, r=None, wx=None, wy=None, x=0, y=0):
        pts, m = [], 7200
        if r:
            R = ((a - r) ** 2 + b * b - r * r) / (2 * (b - r))
            turn = math.atan2(R - b, a - r)
        for i in range(m + 1):
            t = 2 * math.pi * i / m
            if r:  # t is the direction of the outward normal
                c, s = math.cos(t), math.sin(t)
                q = abs(math.atan2(s, abs(c)))
                if q <= turn:
                    p = (math.copysign(a - r, c) + r * c, r * s)
                else:
                    p = (R * c, -math.copysign(R - b, s) + R * s)
                nn = (c, s)
            else:
                p = (a * math.cos(t), b * math.sin(t))
                nn = (math.cos(t) / a, math.sin(t) / b)
                h = math.hypot(*nn)
                nn = (nn[0] / h, nn[1] / h)
            pts.append((p, nn))
        run = [0]
        for p, q in zip(pts, pts[1:]):
            run.append(run[-1] + math.dist(p[0], q[0]))
        self.pts, self.run, self.n, self.c = pts, run, n, (x, y)
        quarter = run[-1] / 4
        wx, wy = wx or run[-1] / n, wy or run[-1] / n
        self.marks = [(0, 0), (.5, wx / 2), (n / 4 - .5, quarter - wy / 2), (n / 4, quarter)]
        self.quarter, self.memo = quarter, {}

    def line(self, u):
        """The point on the outer face at bay coordinate u and the outward direction there."""
        u = round(u % self.n, 6)
        if u not in self.memo:
            q, v = divmod(u, self.n / 4)
            if q % 2:
                v = self.n / 4 - v
            for (u0, l0), (u1, l1) in zip(self.marks, self.marks[1:]):
                if v <= u1 + 1e-9:
                    break
            l = l0 + (l1 - l0) * (v - u0) / (u1 - u0)
            l = (q + 1) * self.quarter - l if q % 2 else q * self.quarter + l
            lo, hi = 0, len(self.run) - 1
            while hi - lo > 1:
                mid = (lo + hi) // 2
                lo, hi = (mid, hi) if self.run[mid] <= l else (lo, mid)
            f = (l - self.run[lo]) / ((self.run[hi] - self.run[lo]) or 1)
            (p, a), (p2, a2) = self.pts[lo], self.pts[hi]
            nn = [a[i] + (a2[i] - a[i]) * f for i in (0, 1)]
            h = math.hypot(*nn)
            self.memo[u] = ((p[0] + (p2[0] - p[0]) * f + self.c[0], p[1] + (p2[1] - p[1]) * f + self.c[1]), (nn[0] / h, nn[1] / h))
        return self.memo[u]

    def on(self, u, d):
        """The point at u, d on the true curve."""
        (x, y), (nx, ny) = self.line(u)
        return x - nx * d, y - ny * d

    def width(self, k, d):
        return math.dist(self.on(k - .5, d), self.on(k + .5, d))

    def at(self, k, x, d):
        """In bay k, x meters along from its middle (clamped to its pier lines), at depth d, on the straight chord."""
        p, q = self.on(k - .5, d), self.on(k + .5, d)
        f = min(1, max(0, .5 + x / math.dist(p, q)))
        return p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f

    def beside(self, u, x, d):
        """x meters along the tangent from the pier line u, at depth d: for things square to a pier or wall."""
        (px, py), (nx, ny) = self.line(u)
        return px - nx * d - ny * x, py - ny * d + nx * x


def _oval(o):
    key = tuple(sorted(o.items()))
    if key not in _OVALS:
        _OVALS[key] = _Oval(**o)
    return _OVALS[key]


def _face(s, pts, mat="wall"):
    i = len(s.verts)
    s.verts += [tuple(p) for p in pts]
    s.faces.append(tuple(range(i, i + len(pts))))
    s.mats.append(mat)


def _strip(s, rows, mat="wall", lift=None, turn=False):
    """A smooth sheet through rows of points; neighbours share their corners, texture included, so it is light.

    The texture runs along the rows (the first row's length) and up across them; `lift` starts it at that height; `turn` lays
    the courses across the rows instead (the sides of an opening)."""
    start, m = len(s.verts), len(rows[0])
    al, up = [0], [rows[0][0][2] if lift is None else lift]
    for i in range(1, m):
        al.append(al[-1] + math.dist(rows[0][i], rows[0][i - 1]))
    for j in range(1, len(rows)):
        up.append(up[-1] + max(math.dist(rows[j][0], rows[j - 1][0]), math.dist(rows[j][-1], rows[j - 1][-1])))
    for r in rows:
        s.verts += [tuple(p) for p in r]
    for j in range(len(rows) - 1):
        for i in range(m - 1):
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            s.wraps[len(s.faces)] = {start + b * m + c: (up[b], al[c]) if turn else (al[c], up[b]) for b, c in q}
            s.faces.append(tuple(start + b * m + c for b, c in q))
            s.mats.append(mat)


def _us(run, step=1.0):
    """Bay lines of a run [first, last]: its ends and every pier line between; `step` 0.5 adds the middles."""
    a, b = run[0] - .5, run[1] + .5
    n = max(1, round((b - a) / step))
    return [a + (b - a) * i / n for i in range(n + 1)]


def _band(s, o, run, profile, mat="wall", caps=True, step=1.0, close=None, risers=None):
    """Pull an outline [(d, z), ...] round a run of bays: moldings, floors, seats. Each side of it is one smooth strip.

    `caps` closes the two ends, or [first, last] one of them (with `close` added to the outline when it stops against a wall)."""
    us = _us(run, step)
    for i, (p, q) in enumerate(zip(profile, profile[1:])):
        _strip(s, [[(*o.on(u, d), z) for u in us] for d, z in (p, q)], risers[i // 2 % len(risers)] if risers and abs(p[0] - q[0]) < .01 else mat)
    if caps and run[1] - run[0] + 1 < o.n:
        ring = list(profile) + list(close or [])
        both = caps if isinstance(caps, (list, tuple)) else (True, True)
        for u, draw in zip((us[0], us[-1]), both):
            if draw:
                _face(s, [(*o.on(u, d), z) for d, z in ring], mat)


def _arch(r, spring, n, rise=None):
    """Half round over an opening of half width r, left to right."""
    rise = r if rise is None else rise
    return [(-r * math.cos(math.pi * i / n), spring + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]


def _arched_bay(s, o, k, d0, d1, z0, z1, r, spring, n=8, mat="wall", back=True, front=True, inside="wall"):
    """One bay of a pierced wall: faces, jambs and the round soffit. r is a half width, or None for a blind bay."""
    hole = [] if r is None else [(-r, z0)] + _arch(r, spring, n) + [(r, z0)]
    for d, draw in ((d0, front), (d1, back)):
        if draw:
            _face(s, [(*o.at(k, x, d), z) for x, z in [(-99, z0)] + hole + [(99, z0), (99, z1), (-99, z1)]], mat)
    if hole:
        _strip(s, [[(*o.at(k, x, d), z) for x, z in hole] for d in (d0, d1)], inside, lift=0, turn=True)


def _ragged(s, o, u, way, d0, d1, z0, z1, reach, seed, mat="wall", course=1.2, slope=0):
    """Broken blocks left standing at the end of a wall: courses of uneven length past the pier line u (way 1 or -1).

    `slope` draws the break back toward the top, in meters over the whole height."""
    z, i = z0, 0
    while z < z1 - .05:
        h = min(course * (.8 + .5 * _rand(i, seed, 1)), z1 - z)
        if z1 - z - h < .35:
            h = z1 - z
        x = way * max(.12, reach * (.15 + .85 * _rand(i, seed, 2)) + slope * (z1 - z) / (z1 - z0))
        a, b = d0 + .012 + .12 * _rand(i, seed, 3), d1 - .012 - .12 * _rand(i, seed, 4)
        ring = [(-.03 * way, a), (x, a), (x * (.85 + .3 * _rand(i, seed, 5)), b), (-.03 * way, b)]
        s.solid([(*o.beside(u, p, d), z + .004) for p, d in ring], [(*o.beside(u, p, d), z + h - .004) for p, d in ring], mat)
        z, i = z + h, i + 1


# ---------------------------------------------------------------- the outer wall

ORDERS = {  # how far out from the shaft's radius (1 = the radius) by height, in radii: base, then capital measured from the top
    "tuscan": ([(1.38, 0), (1.38, .5), (1.12, .8)], [(.84, -1.15), (.98, -1.0), (.98, -.85), (1.22, -.5), (1.22, 0)]),
    "ionic": ([(1.38, 0), (1.38, .35), (1.15, .75)], [(.86, -.95), (1.05, -.7), (1.3, -.6), (1.3, 0)]),
    "corinthian": ([(1.38, 0), (1.38, .35), (1.15, .75)], [(.86, -2.3), (1.0, -1.9), (1.05, -1.1), (1.4, -.4), (1.4, 0)]),
}


def _engaged(s, o, u, d, z0, z1, r, order, mat="wall", sides=6, out=.15, dress=None):
    """A half column against a wall face at pier line u; its axis stands `out` radii in front of the face at d."""
    base, cap = ORDERS[order]
    rows = [(q, z0 + h * r) for q, h in base] + [(1.0, z0 + (base[-1][1] + .1) * r)] + [(q, z1 + h * r) for q, h in cap]
    sweep = math.pi / 2 + math.asin(min(.9, out)) + .05
    ang = [-sweep + 2 * sweep * i / sides for i in range(sides + 1)]
    c = d - out * r
    ring = lambda q, z: [(*o.beside(u, q * r * math.sin(a), c - q * r * math.cos(a)), z) for a in ang]
    k, dress = len(base), dress or mat
    _strip(s, [ring(q, z) for q, z in rows[:2]], dress)
    _strip(s, [ring(q, z) for q, z in rows[1:3]], dress)
    _strip(s, [ring(q, z) for q, z in rows[k:k + 2]], mat)
    mat = dress
    _strip(s, [ring(q, z) for q, z in rows[k + 1:-1]], mat)
    square = lambda q, z: [(*o.beside(u, x * r, c - y * r), z) for x, y in ((-q, -out), (-q, q), (q, q), (q, -out))]
    top = rows[-1][0] * 1.04
    a, b = square(top, z1 - .32 * r), square(top, z1)
    for i in range(3):
        _face(s, [a[i], a[i + 1], b[i + 1], b[i]], mat)
    _face(s, a, mat)
    if order == "ionic":  # the scrolls, as two short rolls square to the wall
        for x in (-1.12, 1.12):
            m = [(x + .42 * math.cos(t), -.75 + .42 * math.sin(t)) for t in (math.pi * i / 3 for i in range(6))]
            _face(s, [(*o.beside(u, p * r, c - 1.18 * r), z1 + h * r) for p, h in m], mat)
            _strip(s, [[(*o.beside(u, p * r, c + y * r), z1 + h * r) for p, h in m + m[:1]] for y in (-1.18, 0)], mat)


def _entablature(z, h, out):
    """Outline of a beam with frieze and cornice, as (how far out, height), h tall and `out` at the cornice."""
    return [(0, z), (.38 * out, z), (.38 * out, z + .19 * h), (.46 * out, z + .19 * h), (.46 * out, z + .36 * h), (.36 * out, z + .40 * h),
            (.36 * out, z + .66 * h), (.62 * out, z + .74 * h), (out, z + .82 * h), (out, z + h), (-.05, z + h)]


@_g()
def colos_facade(s, oval, storeys, d=0, depth=2.4, columns=True, arch=8, back=True, ends=None, seed=1, sides=6, own=(True, True), dress=None):
    """The outer arcade: storeys of arches between engaged columns, each storey with its own run of bays.

    `storeys` are {bays: [first, last], z0, z1 (top of its cornice), foot (a solid band with pedestals under the
    columns), r (half width of the arches), spring, order (tuscan, ionic, corinthian), radius, ent (height of the
    entablature), out (its projection), wide {bay: [r, spring]} for unlike arches, fill (a color: arches walled up),
    blind [bays] without an arch, plain (no columns or moldings), top (true closes the top when nothing stands on it)}.
    `ends` {"first": [reach, slope], "last": [...]} leaves broken courses past that end. `own` says whether the end
    pier's column is drawn here or belongs to the neighbour; `dress` is another tone for capitals and bases."""
    o = _oval(oval)
    piers = lambda k0, k1: range(k0 + (0 if own[0] else 1), k1 + (1 if k1 - k0 + 1 >= o.n or not own[1] else 2))
    for j, t in enumerate(storeys):
        k0, k1 = t["bays"]
        ring = k1 - k0 + 1 >= o.n
        z0, z1, foot, h, out = t["z0"], t["z1"], t.get("foot", 0), t.get("ent", 0), t.get("out", .7)
        zb, zc, rad = z0 + foot, z1 - h, t.get("radius", .45)
        wide, blind = {int(k): v for k, v in (t.get("wide") or {}).items()}, t.get("blind") or []
        if foot:
            lip = .12
            _band(s, o, [k0, k1], [(d - lip, z0), (d - lip, zb - .22), (d - .24, zb - .18), (d - .24, zb), (d + depth, zb)], caps=False)
            if back:
                _band(s, o, [k0, k1], [(d + depth, z0), (d + depth, zb)], caps=False)
            if columns:
                for i in piers(k0, k1):
                    u, w, f = i - .5, 1.42 * rad, d - 1.5 * rad - .05
                    for a, b in (((-w, d - lip + .01), (-w, f)), ((-w, f), (w, f)), ((w, f), (w, d - lip + .01))):
                        _face(s, [(*o.beside(u, *a), z0), (*o.beside(u, *b), z0), (*o.beside(u, *b), zb + .012), (*o.beside(u, *a), zb + .012)])
                    _face(s, [(*o.beside(u, x, y), zb + .012) for x, y in ((-w, f), (w, f), (w, d - .2), (-w, d - .2))])
        for k in range(k0, k1 + 1):
            r, spring = wide.get(k % o.n, (t.get("r"), t.get("spring")))
            if k % o.n in blind:
                r = None
            _arched_bay(s, o, k, d, d + depth, zb, z1, r, spring, arch, back=back)
            if r is None:
                continue
            if t.get("fill"):
                _face(s, [(*o.at(k, x, d + t.get("sunk", .35)), z) for x, z in [(-r, zb)] + _arch(r, spring, arch) + [(r, zb)]], t["fill"])
            if t.get("plain"):
                continue
            e, q = .07, .42  # the raised band round the arch and the impost blocks that carry it
            rows = [[(*o.at(k, x * f, y), spring + (z - spring) * f) for x, z in _arch(r, spring, arch)] for f, y in ((1, d - e), ((r + q) / r, d - e), ((r + q) / r, d))]
            _strip(s, rows[:2])
            _strip(s, rows[1:])
            for g in (-1, 1):
                a, b, m = g * (r - .1), min(r + q + .1, o.width(k, d) / 2 - rad * .9), .16
                p = [(a, d + .5), (a, d - m), (g * b, d - m), (g * b, d)]
                lo, hi = spring - .42, spring
                for v, w in zip(p, p[1:]):
                    _face(s, [(*o.at(k, *v), lo), (*o.at(k, *w), lo), (*o.at(k, *w), hi), (*o.at(k, *v), hi)])
                _face(s, [(*o.at(k, *v), lo) for v in p])
                _face(s, [(*o.at(k, *v), hi) for v in p])
        if h:
            _band(s, o, [k0, k1], [(d - x, z) for x, z in _entablature(zc, h, out)], caps=own)
        if columns and not t.get("plain"):
            for i in piers(k0, k1):
                _engaged(s, o, i - .5, d, zb, zc, rad, t["order"], sides=sides, dress=dress)
        if t.get("top"):
            _band(s, o, [k0, k1], [(d, z1), (d + depth, z1)], caps=False)
        if not ring:
            for u, name, way, mine in ((k0 - .5, "first", -1, own[0]), (k1 + .5, "last", 1, own[1])):
                if mine:
                    _face(s, [(*o.on(u, d), z0), (*o.on(u, d + depth), z0), (*o.on(u, d + depth), z1), (*o.on(u, d), z1)])
                if ends and ends.get(name):
                    reach, slope = ends[name][:2]
                    _ragged(s, o, u, way, d, d + depth, z0 + .01, z1 - .01, reach, seed + 7 * j + way, slope=slope)


@_g()
def colos_attic(s, oval, bays, z0, z1, d=0, depth=2.0, foot=1.6, ent=1.6, out=.8, pilaster=(.9, .25), window=(.7, 1.1), sill=6, every=2, first=0,
                low_window=None, brackets=None, course=None, back=True, top=True, ends=None, seed=5, shields=None, low=None, rag=.8, own=(True, True), block=0, worn=None):
    """The solid top storey: flat pilasters, a small square window in every second bay, brackets for the awning masts.

    `pilaster` is [width, projection], `window` [half width, height] at `sill`, in bays where (bay - first) % every
    is 0; `low_window` [half width, foot, height] a hole in the foot band of the other bays; `brackets` {z, per (bay), size, out};
    `course` [z, height] a flat band; `shields` {z, radius} plain round stand-ins for the bronze shields; `ends` and
    `own` as in colos_facade; `low` {bay: z} bays that lost their cornice and end broken near that height (`rag` how
    uneven); `block` a plain course on top of the cornice, this high; `worn` [first bay, last bay] where only a
    thin rest of the cornice is left, without the block."""
    o = _oval(oval)
    k0, k1 = bays
    ring, zb, zc = k1 - k0 + 1 >= o.n, z0 + foot, z1 - ent
    low = {int(k): v for k, v in (low or {}).items()}
    full, tops = z1, {k: low.get(k, z1) for k in range(k0, k1 + 1)}
    zl = low_window[1] + low_window[2] if low_window else z0
    _band(s, o, bays, [(d - .14, zl), (d - .14, zb - .25), (d - .3, zb - .2), (d - .3, zb), (d - .001, zb)], caps=False)
    for k in range(k0, k1 + 1):
        lit, z1 = (k - first) % every == 0, tops[k]
        if k in low:
            for i in range(3):  # uneven courses along the break
                h = rag * _rand(k, i, seed)
                q = [(k - .5 + i / 3 + .003, d + .02), (k - .5 + (i + 1) / 3 - .003, d + .02), (k - .5 + (i + 1) / 3 - .003, d + depth - .02), (k - .5 + i / 3 + .003, d + depth - .02)]
                if h > .1:
                    s.solid([(*o.on(*p), z1 - .02) for p in q], [(*o.on(*p), z1 + h) for p in q], "wall")
            _band(s, o, [k, k], [(d, z1), (d + depth, z1)], caps=False)
        if k > k0 and abs(tops[k] - tops[k - 1]) > .01:
            a, b = sorted((tops[k], tops[k - 1]))
            _face(s, [(*o.on(k - .5, y), z) for y, z in ((d, a), (d + depth, a), (d + depth, b), (d, b))])
        slot = low_window and not lit
        if low_window:  # the foot band beside and under the small windows
            r, a = low_window[0], low_window[1]
            for q in [[(-99, z0), (99, z0), (99, zl), (-99, zl)]] if lit else ([(-99, z0), (99, z0), (99, a), (-99, a)], [(-99, a), (-r, a), (-r, zl), (-99, zl)], [(r, a), (99, a), (99, zl), (r, zl)]):
                _face(s, [(*o.at(k, x, d - .14), z) for x, z in q])
        for y, draw in ((d, True), (d + depth, back)):
            if not draw:
                continue
            if not lit and not slot:
                _face(s, [(*o.at(k, x, y), z) for x, z in ((-99, z0), (99, z0), (99, z1), (-99, z1))])
                continue
            r, a, b = (low_window[0], low_window[1], zl) if slot else (window[0], sill, sill + window[1])
            for q in ([(-99, z0), (99, z0), (99, a), (-99, a)], [(-99, b), (99, b), (99, z1), (-99, z1)], [(-99, a), (-r, a), (-r, b), (-99, b)], [(r, a), (99, a), (99, b), (r, b)]):
                _face(s, [(*o.at(k, x, y), z) for x, z in q])
        if lit:
            q = [(-window[0], sill), (window[0], sill), (window[0], sill + window[1]), (-window[0], sill + window[1])]
            for v, w in zip(q, q[1:] + q[:1]):
                _face(s, [(*o.at(k, v[0], d), v[1]), (*o.at(k, w[0], d), w[1]), (*o.at(k, w[0], d + depth), w[1]), (*o.at(k, v[0], d + depth), v[1])])
        elif slot:
            r, a = low_window[0], low_window[1]
            q = [(-r, a), (r, a), (r, zl), (-r, zl)]
            for v, w in zip(q, q[1:] + q[:1]):
                _face(s, [(*o.at(k, v[0], d - .14), v[1]), (*o.at(k, w[0], d - .14), w[1]), (*o.at(k, w[0], d + depth), w[1]), (*o.at(k, v[0], d + depth), v[1])])
        if shields and not lit:
            n, r = 10, shields["radius"]
            q = [(r * math.cos(2 * math.pi * i / n), shields["z"] + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
            _strip(s, [[(*o.at(k, x * f, d - y), shields["z"] + (z - shields["z"]) * f) for x, z in q + q[:1]] for f, y in ((1, .0), (.95, .14), (.3, .22), (.02, .3))], shields.get("color", "#8a6f3c"))
        if brackets:
            for i in range(brackets.get("per", 3)):
                x = (i + .5) / brackets.get("per", 3) - .5
                x, w, h, y, z = x * o.width(k, d), brackets["size"] / 2, brackets["size"], d - brackets["out"], brackets["z"]
                top_, foot_ = [(x - w, d), (x - w, y), (x + w, y), (x + w, d)], [(x - w, d), (x - w, y + .25), (x + w, y + .25), (x + w, d)]
                T, L = [(*o.at(k, *p), z + h) for p in top_], [(*o.at(k, *p), z) for p in foot_]
                for v in range(3):
                    _face(s, [L[v], L[v + 1], T[v + 1], T[v]])
                _face(s, T)
                _face(s, L)
    if course:
        _band(s, o, bays, [(d, course[0]), (d - .14, course[0] + .05), (d - .14, course[0] + course[1]), (d, course[0] + course[1])], caps=False)
    w, p = pilaster[0] / 2, pilaster[1]
    for i in range(k0 + (0 if own[0] else 1), k1 + (1 if ring or not own[1] else 2)):
        cut = min(tops.get(i, 99), tops.get(i - 1, 99)) - .15
        for a, b, x, y in ((zb, zb + .5, w + .1, p + .1), (zb + .5, min(cut, zc - .9), w, p)) + (((zc - .9, zc, w + .12, p + .14),) if cut > zc else ()):
            q = [(-x, d), (-x, d - y), (x, d - y), (x, d)]
            for v, r in zip(q, q[1:]):
                _face(s, [(*o.beside(i - .5, *v), a), (*o.beside(i - .5, *r), a), (*o.beside(i - .5, *r), b), (*o.beside(i - .5, *v), b)])
            if y > p:
                _face(s, [(*o.beside(i - .5, *v), a if a > zb + 1 else b) for v in q])
    z1, run = full, []
    thin = lambda k: bool(worn) and worn[0] <= k <= worn[1]
    for k in range(k0, k1 + 2):
        if run and (k > k1 or k in low or thin(k) != thin(run[0])):
            old = thin(run[0])
            _band(s, o, [run[0], run[-1]], [(d - x * (.4 if old else 1), z) for x, z in _entablature(zc, ent, out)])
            for i in range(4 * (run[-1] - run[0] + 1) if old else 0):  # loose blocks along the worn top
                u, h = run[0] - .5 + i / 4, .1 + .6 * _rand(i, seed, 3)
                q = [o.on(u + .01, d + .7), o.on(u + .16 + .08 * _rand(i, seed, 4), d + .7), o.on(u + .16 + .08 * _rand(i, seed, 4), d + 1.9), o.on(u + .01, d + 1.9)]
                s.solid([(*p, z1 - .02) for p in q], [(*p, z1 + h) for p in q], "wall")
            if block and not old:
                _band(s, o, [run[0], run[-1]], [(d + .05, z1 - .02), (d + .05, z1 + block), (d + depth - .05, z1 + block), (d + depth - .05, z1 - .02)])
            if top:
                _band(s, o, [run[0], run[-1]], [(d, z1), (d + depth, z1)], caps=False)
            run = []
        if k <= k1 and k not in low:
            run.append(k)
    if not ring:
        for u, name, way, mine, z1 in ((k0 - .5, "first", -1, own[0], tops[k0]), (k1 + .5, "last", 1, own[1], tops[k1])):
            if mine:
                _face(s, [(*o.on(u, d), z0), (*o.on(u, d + depth), z0), (*o.on(u, d + depth), z1), (*o.on(u, d), z1)])
            if ends and ends.get(name):
                _ragged(s, o, u, way, d, d + depth, z0 + .01, z1 - .01, ends[name][0], seed + way, slope=ends[name][1])


# ---------------------------------------------------------------- the inside: rings, vaults, radial walls

@_g()
def colos_ring(s, oval, d, depth, storeys, arch=6, back=True, pilaster=None, ends=None, seed=3, own=(True, True)):
    """A plain inner ring of piers and arches. `storeys` are {bays, z0, z1, r, spring, blind, every (an arch only in
    every so-manieth bay), only (or in these bays), door {bay: [r, spring]}, top (true: closed on top), rag (broken blocks up to so high on
    top), impost (true: a flat band), flat (no molding at the top)}. `pilaster` [width, projection] on the outer face of each pier. `ends` and
    `own` as in colos_facade."""
    o = _oval(oval)
    for j, t in enumerate(storeys):
        k0, k1 = t["bays"]
        ring, z0, z1, door = k1 - k0 + 1 >= o.n, t["z0"], t["z1"], {int(k): v for k, v in (t.get("door") or {}).items()}
        for k in range(k0, k1 + 1):
            r, spring = t.get("r"), t.get("spring")
            if k % o.n in (t.get("blind") or []) or k % t.get("every", 1) or ("only" in t and k % o.n not in t["only"]):
                r = None
            r, spring = door.get(k % o.n, (r, spring))
            _arched_bay(s, o, k, d, d + depth, z0, z1, r, spring, arch, back=back)
            if t.get("impost") and r:
                for g in (-1, 1):
                    p = [(g * (r - .08), d + .4), (g * (r - .08), d - .1), (99 * g, d - .1)]
                    for v, w in zip(p, p[1:]):
                        _face(s, [(*o.at(k, *v), spring - .35), (*o.at(k, *w), spring - .35), (*o.at(k, *w), spring), (*o.at(k, *v), spring)])
                    p.append((99 * g, d + .02))
                    for z in (spring - .35, spring):
                        _face(s, [(*o.at(k, *v), z) for v in p[1:] + [(g * (r - .08), d + .02)]])
        if t.get("rag"):
            for i in range(2 * (k1 - k0 + 1)):
                h = t["rag"] * _rand(i, seed, j) ** 1.5
                if h < .15:
                    continue
                u, a, b = k0 - .5 + i / 2, d + .02 + .3 * _rand(i, seed, 8), d + depth - .02 - .3 * _rand(i, seed, 9)
                q = [(u + .004, a), (u + .496, a), (u + .496, b), (u + .004, b)]
                s.solid([(*o.on(*p), z1 - .03) for p in q], [(*o.on(*p), z1 + h) for p in q], "wall")
        if t.get("top") or t.get("rag"):
            _band(s, o, [k0, k1], [(d, z1), (d + depth, z1)], caps=False)
        if pilaster and not t.get("bare"):
            w, p = pilaster[0] / 2, pilaster[1]
            for i in range(k0 + (0 if own[0] else 1), k1 + (1 if ring or not own[1] else 2)):
                q = [(-w, d), (-w, d - p), (w, d - p), (w, d)]
                for v, r in zip(q, q[1:]):
                    _face(s, [(*o.beside(i - .5, *v), z0), (*o.beside(i - .5, *r), z0), (*o.beside(i - .5, *r), z1 - .3), (*o.beside(i - .5, *v), z1 - .3)])
            if not t.get("flat"):
                _band(s, o, [k0, k1], [(d, z1 - .3), (d - p - .12, z1 - .3), (d - p - .12, z1), (d + .02, z1)], caps=False)
        if not ring:
            for u, name, way, mine in ((k0 - .5, "first", -1, own[0]), (k1 + .5, "last", 1, own[1])):
                if mine:
                    _face(s, [(*o.on(u, d), z0), (*o.on(u, d + depth), z0), (*o.on(u, d + depth), z1), (*o.on(u, d), z1)])
                if ends and ends.get(name):
                    _ragged(s, o, u, way, d, d + depth, z0 + .01, z1 - .01, ends[name][0], seed + 7 * j + way, slope=ends[name][1])


@_g()
def colos_corridor(s, oval, vaults, step=1.0, arch=8):
    """Round-vaulted corridors that follow the oval. `vaults` are {bays, d0, d1, spring, rise, top (its flat upper
    side: the floor above), floor (a paved floor at this height), paving (a color for both)}."""
    o = _oval(oval)
    for v in vaults:
        d0, d1, run = v["d0"], v["d1"], v["bays"]
        r, c = (d1 - d0) / 2, (d0 + d1) / 2
        line = [(c + x, z) for x, z in _arch(r, v["spring"], arch, v["rise"])]
        us = _us(run, step)
        _strip(s, [[(*o.on(u, d), z) for u in us] for d, z in line])
        _strip(s, [[(*o.on(u, d), v["top"]) for u in us] for d in (d0, d1)], v.get("paving", "wall"))
        if run[1] - run[0] + 1 < o.n:
            for u in (us[0], us[-1]):
                _face(s, [(*o.on(u, d), z) for d, z in line + [(d1, v["top"]), (d0, v["top"])]])
        if v.get("floor") is not None:
            _strip(s, [[(*o.on(u, d), v["floor"]) for u in us] for d in (d0 + .01, d1 - .01)], v.get("paving", "wall"))


@_g()
def colos_band(s, oval, bands, step=1.0):
    """Anything of one cross-section that runs round the oval: foundations, floors, slopes, plain walls. `bands` are
    {bays, line [[d, z], ...], closed (true joins its end to its start), color, risers (tones for its upright faces, in
    turn), caps}. Its corners are sharp along the
    curve and smooth round it."""
    o = _oval(oval)
    for b in bands:
        line = [tuple(p) for p in b["line"]]
        _band(s, o, b["bays"], line + line[:1] if b.get("closed") else line, b.get("color", "wall"), b.get("caps", True), step, risers=b.get("risers"))


@_g()
def colos_high_wall(s, oval, bays, d, depth, z0, z1, tops=None, rag=0, seed=9, window=None, courses=None):
    """A plain wall on top of a ring, its top uneven: `tops` {bay: z, or three heights} sets single bays, `rag` breaks each third of a bay
    lower by up to this much. `window` {half, sill, head, every, first, skip, blocked} are square openings right through; `open` lists the bays instead of every and first; `low` [half, sill, head] is a small opening in
    the bays between; `blocked` is the tone of
    the walled-up ones in the bays between."""
    o = _oval(oval)
    k0, k1 = bays
    tops, w = {int(k): v for k, v in (tops or {}).items()}, window or {}
    top = {k: tops.get(k % o.n, z1) for k in range(k0, k1 + 1)}

    def _cuts(k):
        if isinstance(top[k], (list, tuple)):
            return list(top[k])
        return [top[k] - rag * _rand(k, i, seed) ** 1.6 for i in range(3)] if rag else [top[k]]

    for k in range(k0, k1 + 1):
        cuts = _cuts(k)
        n = len(cuts)
        frac = lambda f, y: o.at(k, (f - .5) * o.width(k, y), y)
        line = [p for i, z in enumerate(cuts) for p in ((i / n, z), ((i + 1) / n, z))]
        hole = w and (k % o.n in w["open"] if "open" in w else (k - w.get("first", 0)) % w.get("every", 1) == 0) and k % o.n not in (w.get("skip") or [])
        r, a, b = (0, 0, 0) if not w else (w["half"], w["sill"], w["head"]) if hole or not w.get("low") else w["low"]
        hole = w and (hole or bool(w.get("low"))) and min(cuts) > b + .1
        for y in (d, d + depth):
            if hole:
                f = r / o.width(k, y)
                parts = [[(0, z0), (1, z0), (1, a), (0, a)], [(0, b), (1, b)] + line[::-1], [(0, a), (.5 - f, a), (.5 - f, b), (0, b)], [(.5 + f, a), (1, a), (1, b), (.5 + f, b)]]
            else:
                parts = [[(0, z0), (1, z0)] + line[::-1]]
            for q in parts:
                _face(s, [(*frac(f, y), z) for f, z in q])
        if hole:
            q = [(-r, a), (r, a), (r, b), (-r, b)]
            for v, x in zip(q, q[1:] + q[:1]):
                _face(s, [(*o.at(k, v[0], d), v[1]), (*o.at(k, x[0], d), x[1]), (*o.at(k, x[0], d + depth), x[1]), (*o.at(k, v[0], d + depth), v[1])])
        elif w.get("blocked") and min(cuts) > w["head"] + .1:
            for y in (d - .012, d + depth + .012):
                _face(s, [(*o.at(k, x, y), z) for x, z in ((-w["half"], w["sill"]), (w["half"], w["sill"]), (w["half"], w["head"]), (-w["half"], w["head"]))], w["blocked"])
        for (f, a), (g, b) in zip(line, line[1:]):
            if abs(a - b) + abs(f - g) > 1e-6:
                _face(s, [(*frac(f, d), a), (*frac(g, d), b), (*frac(g, d + depth), b), (*frac(f, d + depth), a)])
        last = line[-1][1]
        after = None
        if k < k1:
            after = _cuts(k + 1)[0]
        for f, a, b in ((1, last, z0 if after is None else after), (0, line[0][1], z0) if k == k0 and k1 - k0 + 1 < o.n else (0, 0, 0)):
            if abs(a - b) > .005:
                _face(s, [(*frac(f, d), a), (*frac(f, d), b), (*frac(f, d + depth), b), (*frac(f, d + depth), a)])


@_g()
def colos_blocks(s, items):
    """Solid blocks over any drawn outline: {outline [[x, y], ...], z0, z1, holes [outlines], tilt (how uneven the
    top is), color}. The walls below the arena are their surveyed outlines."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    for j, it in enumerate(items):
        mat = it.get("color", "wall")
        loops = [[tuple(p) for p in it["outline"]]] + [[tuple(p) for p in h] for h in it.get("holes") or []]
        loops = [q[:-1] if q[0] == q[-1] else q for q in loops]
        tilt = it.get("tilt", 0)
        up = lambda p: it["z1"] - tilt * _rand(round(p[0] / 4), round(p[1] / 4), j)
        flat = [p for q in loops for p in q]
        start = len(s.verts)
        s.verts += [(*p, up(p)) for p in flat]
        for tri in tessellate_polygon([[Vector((*p, 0)) for p in q] for q in loops]):
            s.faces.append(tuple(start + i for i in tri))
            s.mats.append(mat)
        for q in loops:
            for a, b in zip(q, q[1:] + q[:1]):
                if math.dist(a, b) > .01:
                    _face(s, [(*a, it["z0"]), (*b, it["z0"]), (*b, up(b)), (*a, up(a))], mat)


def _broken_top(line, rag, seed, step):
    """Walk a wall's top line [[d, z], ...] and break it into worn stretches up to `rag` deep, never above the line."""
    out, i = [], 0
    for (d, z), (e, y) in zip(line, line[1:]):
        n = max(1, round(abs(e - d) / step)) if rag else 1
        for m in range(n):
            f, g = m / n, (m + 1) / n
            if rag:
                a, b = rag * _rand(i, seed, 1) ** 1.6, rag * _rand(i, seed, 2) ** 1.6
                out += [(d + (e - d) * f, z + (y - z) * f - a), (d + (e - d) * g, z + (y - z) * g - (a + b) / 2)]
            else:
                out += [(d, z), (e, y)]
            i += 1
    return out


@_g()
def colos_radials(s, oval, walls, thickness=1.2, seed=11, step=2.2):
    """The walls between the rings that carry the seating. `walls` are {at [first, last] (pier lines, named by the bay
    before each) or `only` a list of them, line (top edge [[d, z], ...] from the outside in), z0, t, rag (how deep it
    is broken), vary (how much whole walls differ in height), skip, door [[d, half width, spring], ...]}."""
    o = _oval(oval)
    for j, w in enumerate(walls):
        for i in w.get("only") or range(w["at"][0], w["at"][1] + 1):
            if i % o.n in (w.get("skip") or []):
                continue
            u, half, z0 = i + .5, w.get("t", thickness) / 2, w.get("z0", 0)
            line = w["line"]
            if w.get("vary"):
                f = 1 - w["vary"] * _rand(i, seed, j)
                line = [[d, z0 + (z - z0) * f] for d, z in line]
            top = [(d, max(z, z0 + .3)) for d, z in _broken_top(line, w.get("rag", 0), seed + 13 * i + j, step)]
            foot = [(top[-1][0], z0)]
            for d, r, spring in sorted(w.get("door") or [], reverse=True):
                foot += [(d + r, z0)] + [(d - x, z) for x, z in _arch(r, spring, 6)] + [(d - r, z0)]
            foot.append((top[0][0], z0))
            ring = [p for n, p in enumerate(top) if not n or math.dist(p, top[n - 1]) > 1e-3] + foot
            for x in (-half, half):
                _face(s, [(*o.beside(u, x, d), z) for d, z in ring])
            for p, q in zip(ring, ring[1:] + ring[:1]):
                if p[1] <= z0 + .001 and q[1] <= z0 + .001:
                    continue
                _face(s, [(*o.beside(u, -half, p[0]), p[1]), (*o.beside(u, -half, q[0]), q[1]), (*o.beside(u, half, q[0]), q[1]), (*o.beside(u, half, p[0]), p[1])])


@_g()
def colos_rakes(s, oval, vaults, wall=1.2, arch=6, seed=17):
    """Vaults that climb between the radial walls, under the seats or as stairs. `vaults` are {bays, from [d, crown z],
    to [d, crown z], rise, thick, keep (share of the bays where it still stands), short (how much of its length may be
    broken off), skip, steps (count: stairs on top instead of a smooth slope)}."""
    o = _oval(oval)
    for j, v in enumerate(vaults):
        for k in range(v["bays"][0], v["bays"][1] + 1):
            if k % o.n in (v.get("skip") or []) or _rand(k, seed, j) > v.get("keep", 1):
                continue
            (da, za), (db, zb) = v["from"], v["to"]
            f = v.get("short", 0) * _rand(k, seed, j, 5)
            db, zb = db + (da - db) * f, zb + (za - zb) * f
            ends = []
            for d, z in ((da, za), (db, zb)):
                r = o.width(k, d) / 2 - v.get("wall", wall) / 2 + .02
                rise = min(v["rise"], r)
                ends.append(([(*o.at(k, x, d), y) for x, y in _arch(r, z - rise, arch, rise)], [(*o.at(k, x, d), z + v["thick"]) for x in (-r, r)]))
            (a, ta), (b, tb) = ends
            _strip(s, [a, b], lift=0)
            for under, up in ends:
                _face(s, under + up[::-1])
            n = v.get("steps", 0)
            if not n:
                _face(s, [ta[0], ta[1], tb[1], tb[0]])
            for i in range(n):
                p, q = [[tuple(m + (w - m) * g for m, w in zip(ta[e], tb[e])) for e in (0, 1)] for g in (i / n, (i + 1) / n)]
                hi, lo = max(p[0][2], q[0][2]), min(p[0][2], q[0][2])
                near = p if p[0][2] < q[0][2] else q
                _face(s, [(*p[0][:2], hi), (*p[1][:2], hi), (*q[1][:2], hi), (*q[0][:2], hi)])
                _face(s, [(*near[0][:2], lo), (*near[1][:2], lo), (*near[1][:2], hi), (*near[0][:2], hi)])


@_g()
def colos_seats(s, oval, bays, d0, z0, rows, tread, riser, stairs=None, stair_width=.9, step=1.0, front=0, back=None, under=None, seed=0, rag=0):
    """Rows of seats, from the lowest (its front edge at depth d0, its foot at z0) up and outward.

    `stairs` are the pier lines u with a flight of steps; `front` a parapet this high along the lowest row; `back` the
    height at which the wall behind the last row ends; `under` closes the underside at this thickness; `rag` breaks
    rows off at random (0 to 1, the share that is gone), for the few that lasted."""
    o = _oval(oval)
    if not rag:
        prof = [(d0, z0)]
        for i in range(rows):
            prof += [(d0 - i * tread, z0 + (i + 1) * riser), (d0 - (i + 1) * tread, z0 + (i + 1) * riser)]
        if back is not None:
            prof.append((prof[-1][0], back))
        low = [] if under is None else [(d0 - rows * tread, z0 + rows * riser - under), (d0, z0 - under + riser)]
        _band(s, o, bays, prof, step=step, close=low)
        if low:
            _band(s, o, bays, low, caps=False, step=step)
    else:
        for i in range(rows):
            for k in range(bays[0], bays[1] + 1):
                if _rand(i, k, seed) < rag:
                    continue
                q = [(k - .49, d0 - i * tread), (k + .49, d0 - i * tread), (k + .49, d0 - (i + 1) * tread - .1), (k - .49, d0 - (i + 1) * tread - .1)]
                s.solid([(*o.on(*p), z0 + (i - .4) * riser) for p in q], [(*o.on(*p), z0 + (i + 1) * riser) for p in q], "wall")
    if front:
        _band(s, o, bays, [(d0 + .06, z0 - .3), (d0 + .06, z0 + front), (d0 + .36, z0 + front), (d0 + .36, z0 - .3)])
    w = stair_width / 2
    for u in stairs or []:
        for i in range(rows):  # one step halfway up each seat
            z = z0 + i * riser
            h, f, a = z + riser / 2, d0 - i * tread + tread / 2 - .02, d0 - i * tread - .005
            p = lambda x, y, zz: (*o.beside(u, x, y), zz)
            _face(s, [p(-w, f, z), p(w, f, z), p(w, f, h), p(-w, f, h)])
            _face(s, [p(-w, f, h), p(w, f, h), p(w, a, h), p(-w, a, h)])
            for x in (-w, w):
                _face(s, [p(x, f, z), p(x, a, z), p(x, a, h), p(x, f, h)])


@_g()
def colos_doors(s, oval, at, w=.7, h=1.9, frame=.35, out=.12, dark="#2c2722", arch=False):
    """Doorways where the stairs come out among the seats, or in a ring wall: a raised frame round a dark opening.
    `at` are [u, d, z] of the middle of each sill; the opening looks inward (toward larger d)."""
    o = _oval(oval)
    for u, d, z in at:
        hole = [(-w, 0)] + (_arch(w, h - w, 6) if arch else [(-w, h), (w, h)]) + [(w, 0)]
        rim = [(-w - frame, 0), (-w - frame, h + frame), (w + frame, h + frame), (w + frame, 0)]
        p = lambda x, y, zz: (*o.beside(u, x, d + y), z + zz)
        _face(s, [p(x, out, zz) for x, zz in hole + rim[::-1]])
        for a, b in zip(rim, rim[1:]):
            _face(s, [p(a[0], -.3, a[1]), p(b[0], -.3, b[1]), p(b[0], out, b[1]), p(a[0], out, a[1])])
        for a, b in zip(hole, hole[1:]):
            _face(s, [p(a[0], .02, a[1]), p(b[0], .02, b[1]), p(b[0], out, b[1]), p(a[0], out, a[1])])
        _face(s, [p(x, .02, zz) for x, zz in hole], dark)


@_g()
def colos_colonnade(s, oval, bays, d, z0, z1, radius=.35, per=1, order="corinthian", beam=.8, roof=None, sides=8, shaft=None):
    """The covered walk round the top of the seating: free columns, a beam, and a lean-to roof.

    `per` columns to a bay; `roof` {d (its high outer edge), z, eave (how far past the beam), thick, color}."""
    o = _oval(oval)
    base, cap = ORDERS[order]
    n = (bays[1] - bays[0] + 1) * per
    for i in range(n + (0 if bays[1] - bays[0] + 1 >= o.n else 1)):
        x, y = o.on(bays[0] - .5 + i / per, d)
        rows = [(q * radius, z0 + h * radius) for q, h in base] + [(radius, z0 + base[-1][1] * radius + .05)] + [(q * radius, z1 + h * radius) for q, h in cap]
        ring = lambda q, z: [(x + q * math.cos(2 * math.pi * k / sides), y + q * math.sin(2 * math.pi * k / sides), z) for k in range(sides + 1)]
        b = len(base)
        _strip(s, [ring(*q) for q in rows[:b]])
        _strip(s, [ring(*q) for q in rows[b:b + 2]], shaft or "wall")
        _strip(s, [ring(*q) for q in rows[b + 1:]])
    h = radius * 1.1
    _band(s, o, bays, [(d + h, z1), (d + h, z1 + beam * .7), (d + h + .25, z1 + beam * .8), (d + h + .25, z1 + beam), (d - h, z1 + beam), (d - h, z1), (d + h, z1)])
    if roof:
        a, b, t = d + h + roof.get("eave", .6), roof["d"], roof.get("thick", .18)
        q = [(a, z1 + beam + .02), (a, z1 + beam + .02 + t), (b, roof["z"] + t), (b, roof["z"]), (a, z1 + beam + .02)]
        _band(s, o, bays, q, roof.get("color", "roof"))


# ---------------------------------------------------------------- arena, passages below it

def _wall(s, a, b, z0, z1, t, doors=(), rag=0, seed=1, mat="wall", arch=4, step=2.0):
    """An upright wall centered on the line a-b. `doors` [[along, half width, spring], ...]; `rag` breaks its top."""
    L = math.dist(a, b)
    c, n = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    p = lambda x, y, z: (a[0] + c * x - n * y, a[1] + n * x + c * y, z)
    top = _broken_top([[0, z1], [L, z1]], rag, seed, step)
    foot = [(L, z0)]
    for x, r, spring in sorted(doors, reverse=True):
        foot += [(x + r, z0)] + [(x - q, z) for q, z in _arch(r, spring, arch)] + [(x - r, z0)]
    foot.append((0, z0))
    ring = top + foot
    for y in (-t / 2, t / 2):
        _face(s, [p(x, y, z) for x, z in ring], mat)
    for v, w in zip(ring, ring[1:] + ring[:1]):
        if math.dist(v, w) > 1e-3 and not (v[1] <= z0 + .001 and w[1] <= z0 + .001):
            _face(s, [p(v[0], -t / 2, v[1]), p(w[0], -t / 2, w[1]), p(w[0], t / 2, w[1]), p(v[0], t / 2, v[1])], mat)


@_g()
def colos_cellar(s, oval, edge, straight=(), curved=(), z0=-6, floor=None, rag=0, seed=21):
    """The passages under the arena. `straight` walls [y, x0, x1, t, top, door pitch, door half width, door spring]
    run along the long axis (give both sides); `curved` walls {in (distance inside the arena's edge, which lies at
    depth `edge`), u [first, last], t, top, pitch (a doorway every so many bays), r, spring}; `floor` a paving
    height. Heights are absolute."""
    o = _oval(oval)
    for i, (y, x0, x1, t, top, pitch, r, spring) in enumerate(straight):
        L = abs(x1 - x0)
        n = int(L / pitch) if pitch else 0
        _wall(s, (x0, y), (x1, y), z0, top, t, [[L * (m + .5) / n, r, spring] for m in range(n)], rag, seed + i)
    for i, c in enumerate(curved):
        a, b = c["u"]
        n = max(1, round((b - a) / c.get("step", 1)))
        us = [a + (b - a) * m / n for m in range(n + 1)]
        for m, (u, v) in enumerate(zip(us, us[1:])):
            p, q = o.on(u, edge + c["in"]), o.on(v, edge + c["in"])
            L = math.dist(p, q)
            door = [[L / 2, min(c.get("r", .6), L / 2 - .2), c["spring"]]] if c.get("pitch") and m % c["pitch"] == 0 and L > 1.4 else []
            _wall(s, p, q, z0, c["top"], c["t"], door, rag, seed + 31 * i + m)
    if floor is not None:
        _face(s, [(*o.on(u, edge - .02), floor) for u in _us([0, o.n - 1])[:-1]])


def _clip(poly, x0, x1):
    """Keep the part of an outline between x0 and x1."""
    for sign, lim in ((1, x0), (-1, x1)):
        if lim is None:
            continue
        out = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            a, b = sign * (p[0] - lim), sign * (q[0] - lim)
            if a >= 0:
                out.append(p)
            if a * b < 0:
                out.append((lim, p[1] + (q[1] - p[1]) * a / (a - b)))
        poly = out
    return poly


@_g()
def colos_arena(s, oval, edge, z, thick=.4, x0=None, x1=None, inset=.02, hatches=(), hatch="+#6d5a43", under=None, rail=None, trench=None):
    """The arena's floor, whole or only between x0 and x1. `hatches` are [x, y, width, depth] trap doors, laid 2 cm
    proud; `under` another tone for its underside and edges; `rail` a parapet's height along the cut edges;
    `trench` [width, x] leaves a strip along the +y edge open, from the cut as far as x."""
    o = _oval(oval)
    ring = []
    for u in _us([0, o.n - 1])[:-1]:
        p = o.on(u, edge + inset)
        q = o.on(u, edge + inset + trench[0]) if trench and p[1] > 0 else p
        if trench and p[1] > 0 and ring and ring[-1][0] > trench[1] >= p[0]:
            ring.append(q)  # the end of the trench
        ring.append(q if trench and p[0] > trench[1] else p)
    ring = _clip(ring, x0, x1)
    _face(s, [(*p, z) for p in ring])
    _face(s, [(*p, z - thick) for p in ring], under or "wall")
    for p, q in zip(ring, ring[1:] + ring[:1]):
        _face(s, [(*p, z - thick), (*q, z - thick), (*q, z), (*p, z)], under or "wall")
        if rail and abs(p[0] - q[0]) < 1e-6 and abs(p[1] - q[1]) > 1 and any(v is not None and abs(p[0] - v) < 1e-6 for v in (x0, x1)):
            y0, y1 = sorted((p[1], q[1]))
            g = .1 if p[0] == x0 else -.1
            for h in (.5, 1):
                s.rod((p[0] + g, y0, z + rail * h), (p[0] + g, y1, z + rail * h), .03, "metal", 4)
            n = int((y1 - y0) / 2)
            for i in range(n + 1):
                y = y0 + .03 + (y1 - y0 - .06) * i / n
                s.box(p[0] + g - .03, y - .03, z - .01, p[0] + g + .03, y + .03, z + rail, "metal")
    for x, y, w, h in hatches:
        s.box(x - w / 2, y - h / 2, z - .05, x + w / 2, y + h / 2, z + .02, hatch)


@_g()
def colos_podium(s, oval, edge, z0, z1, thick=1.0, cap=.25, bays=(0, 79), panels=None, doors=None, rail=0):
    """The wall round the arena, with a molded foot and cap. It stands at depth `edge`, facing in; `panels` is the
    color of flat slabs set on it; `doors` {bay: [half width, spring]} open arches through it."""
    o = _oval(oval)
    doors = {int(k): v for k, v in (doors or {}).items()}
    run = []
    for k in range(bays[0], bays[1] + 2):
        if k <= bays[1] and k % o.n not in doors:
            run.append(k)
        elif run:
            _band(s, o, [run[0], run[-1]], [(edge - thick, z0), (edge - thick, z1), (edge + cap, z1), (edge + cap, z1 - .25), (edge + .02, z1 - .4), (edge + .02, z0 + .5), (edge + .15, z0 + .4), (edge + .15, z0)])
            run = []
    for k, (r, spring) in doors.items():
        w = o.width(k, edge)
        _arched_bay(s, o, k, edge - thick, edge + .02, z0, z1, min(r, w / 2 - .15), spring, 8)
        _band(s, o, [k, k], [(edge - thick, z1), (edge + cap, z1), (edge + cap, z1 - .25), (edge + .02, z1 - .35)], caps=False)
    if panels:
        for k in range(bays[0], bays[1] + 1):
            if k % o.n in doors:
                continue
            w = o.width(k, edge) / 2 - .12
            _face(s, [(*o.at(k, x, edge + .03), z) for x, z in ((-w, z0 + .62), (w, z0 + .62), (w, z1 - .55), (-w, z1 - .55))], panels)
    if rail:
        for z in (rail * .5, rail):
            _strip(s, [[(*o.on(u, edge + .1), z1 + z + h) for u in _us(bays)] for h in (-.04, .04)], "metal")


# ---------------------------------------------------------------- awning, figures, later additions

@_g("wood")
def colos_masts(s, oval, bays, z0, z1, d=-.6, per=3, radius=.16, sides=6):
    """The poles for the awning, `per` to a bay, standing on the brackets and through the cornice."""
    o = _oval(oval)
    for k in range(bays[0], bays[1] + 1):
        for i in range(per):
            x, y = o.at(k, ((i + .5) / per - .5) * o.width(k, d), d)
            ring = lambda r, z: [(x + r * math.cos(2 * math.pi * m / sides), y + r * math.sin(2 * math.pi * m / sides), z) for m in range(sides + 1)]
            _strip(s, [ring(radius, z0), ring(radius * .7, z1)], "wood")


@_g()
def colos_awning(s, oval, bays, d0, z0, d1, z1, sag=2.5, cuts=5, gap=.04, rope=.05, stripe=None, d2=None):
    """The awning: one strip of cloth to a bay from the masts (d0, z0) to an oval rope ring (d1, z1), hanging a little.
    `stripe` a second tone for every other strip; `d2` shows the strips drawn back to this depth, the ropes going on."""
    o = _oval(oval)
    far = d1 if d2 is None else d2

    def z(d):
        f = (d - d0) / (d1 - d0)
        return z0 + (z1 - z0) * f - 4 * sag * f * (1 - f)
    for k in range(bays[0], bays[1] + 1):
        rows = []
        for i in range(cuts + 1):
            d = d0 + (far - d0) * i / cuts
            rows.append([(*o.on(k - .5 + gap, d), z(d)), (*o.on(k, d), z(d) - .35), (*o.on(k + .5 - gap, d), z(d))])
        _strip(s, rows, stripe if stripe and k % 2 else "wall", lift=0)
        pts = [d0 + (d1 - d0) * i / (cuts + 2) for i in range(cuts + 3)]
        _strip(s, [[(*o.beside(k - .5, x, d), z(d) + .03 + h) for d in pts] for x, h in ((-rope, 0), (0, rope), (rope, 0))], "wood")
    _band(s, o, bays, [(d1 - .1, z1), (d1, z1 + .12), (d1 + .1, z1), (d1, z1 - .12), (d1 - .1, z1)], "wood")


@_g()
def colos_figures(s, oval, bays, d, z, height=2.6, base=.5, skip=(), sides=6, size=.42):
    """Plain stand-ins for the statues in the upper arches: a robed shape on a block. No attempt at who they were."""
    o = _oval(oval)
    k = height / 1.8
    for b in range(bays[0], bays[1] + 1):
        if b % o.n in skip:
            continue
        q = [(-size, d - size), (size, d - size), (size, d + size), (-size, d + size)]
        s.solid([(*o.at(b, *p), z) for p in q], [(*o.at(b, *p), z + base) for p in q], "wall")
        lean = .08 * (2 * _rand(b, z) - 1)
        rows = [(.24, .18, 0, 0), (.2, .16, .5, lean), (.17, .13, .95, lean), (.25, .14, 1.38, 0), (.08, .07, 1.5, 0), (.11, .12, 1.62, 0), (.04, .05, 1.8, 0)]
        _strip(s, [[(*o.at(b, (m + a * math.cos(2 * math.pi * i / sides)) * k, d + c * k * math.sin(2 * math.pi * i / sides)), z + base + h * k) for i in range(sides + 1)] for a, c, h, m in rows])


@_g()
def colos_spur(s, oval, items):
    """Buttress walls that stand on the oval's tangent. Each is {u, side (1 or -1: which way it runs from that pier
    line), d, t (thickness inward), outline [[along, z], ...], panels [[along, half width, foot, spring], ...] walled
    arches drawn 6 cm proud, tone}."""
    o = _oval(oval)
    for it in items:
        g, u, d, t = it["side"], it["u"], it["d"], it["t"]
        s.solid([(*o.beside(u, g * x, d), z) for x, z in it["outline"]], [(*o.beside(u, g * x, d + t), z) for x, z in it["outline"]], it.get("tone", "wall"))
        for x, r, foot, spring in it.get("panels") or []:
            line = lambda q: [(-q, foot)] + _arch(q, spring, 8) + [(q, foot)]
            rows = [[(*o.beside(u, g * (x + p), y), z) for p, z in line(q)] for q, y in ((r + .45, d), (r + .45, d - .06), (r, d - .06), (r, d))]
            for a, b in zip(rows, rows[1:]):
                _strip(s, [a, b], it.get("trim", "wall"))


@_g()
def colos_shrines(s, at, w=1.6, depth=1.1, h=3.2, roof=1.0, tone="+#c9b9a0"):
    """Small altar houses round the arena (the Stations of the Cross). `at` are [x, y, turn in degrees (0 looks to
    -y)], with a plain dark picture panel; what each showed is not drawn."""
    for x, y, turn in at:
        start, c, n = len(s.verts), math.cos(math.radians(turn)), math.sin(math.radians(turn))
        s.box(-w / 2 - .15, -depth / 2 - .3, 0, w / 2 + .15, depth / 2 + .1, .35, "wall")
        s.box(-w / 2, -depth / 2, .34, w / 2, depth / 2, h, "wall")
        _face(s, [(p, -depth / 2 - .02, z) for p, z in [(-w * .3, 1.3)] + _arch(w * .3, h - .95, 6) + [(w * .3, 1.3)]], "#4a4038")
        s.prism([(-w / 2 - .18, h - .01), (w / 2 + .18, h - .01), (0, h + roof)], -depth / 2 - .15, depth / 2 + .1, tone)
        s.box(-.04, -.04, h + roof - .1, .04, .04, h + roof + .55, "metal")
        s.box(-.18, -.035, h + roof + .25, .18, .035, h + roof + .32, "metal")
        s.verts[start:] = [(x + a * c - b * n, y + a * n + b * c, z) for a, b, z in s.verts[start:]]


@_g("wood")
def colos_cross(s, x, y, z, height=5, arm=2.4, size=.28, steps=3, step=.3, base=2.6, axis="y"):
    """A plain cross on stone steps."""
    for i in range(steps):
        w = base / 2 - i * base / (2 * steps + 1)
        s.box(x - w, y - w, z + i * step - (.01 if i else 0), x + w, y + w, z + (i + 1) * step, "trim")
    h, t = z + steps * step, size / 2
    s.box(x - t, y - t, h - .02, x + t, y + t, h + height, "wood")
    a, b = (t * .9, arm / 2) if axis == "y" else (arm / 2, t * .9)
    s.box(x - a, y - b, h + height * .68, x + a, y + b, h + height * .68 + size, "wood")


@_g()
def colos_posts(s, oval, us, d, height=1.75, w=.55, thick=.45):
    """The stone posts that stood round the building, leaning in a little: at each u of `us` (a list, or {from, to, step})."""
    o = _oval(oval)
    if isinstance(us, dict):
        us = [us["from"] + i * us["step"] for i in range(int((us["to"] - us["from"]) / us["step"] + 1.001))]
    for u in us:
        r = lambda f, e, z: [(*o.beside(u, x * f, d + y * f + e), z) for x, y in ((-w / 2, -thick / 2), (w / 2, -thick / 2), (w / 2, thick / 2), (-w / 2, thick / 2))]
        s.solid(r(1, 0, 0), r(.8, .12, height), "wall")


@_g()
def colos_shields(s, oval, bays, z, d=0, radius=1.0, every=2, first=1, sides=10):
    """Round bronze shields on the top storey, in every second bay: plain stand-ins with a boss."""
    o = _oval(oval)
    for k in range(bays[0], bays[1] + 1):
        if (k - first) % every:
            continue
        ring = [(radius * math.cos(2 * math.pi * i / sides), radius * math.sin(2 * math.pi * i / sides)) for i in range(sides + 1)]
        _strip(s, [[(*o.at(k, x * f, d - y), z + h * f) for x, h in ring] for f, y in ((1, .0), (.95, .14), (.35, .2), (.02, .34))])


@_g()
def colos_houses(s, oval, items, roof="+#9a5a44", dark="#3a322b"):
    """Small plain houses against the walls. Each is {u, d, z, w (along the wall), l (outward or inward), h, rise, bell
    (true: a bell gable)}; d is its middle; the ridge runs along the wall. Doors and windows are plain dark panels."""
    o = _oval(oval)
    for n, it in enumerate(items):
        w, l, h, z, r = it["w"] / 2, it["l"] / 2, it["h"], it["z"], it["rise"]
        p = lambda x, y, zz: (*o.beside(it["u"], x, it["d"] + y), z + zz)
        s.solid([p(x, y, 0) for x, y in ((-w, -l), (w, -l), (w, l), (-w, l))], [p(x, y, h) for x, y in ((-w, -l), (w, -l), (w, l), (-w, l))], "wall")
        e = .3
        s.solid([p(-w - e, y, zz) for y, zz in ((-l - e, h - .06), (l + e, h - .06), (0, h + r))], [p(w + e, y, zz) for y, zz in ((-l - e, h - .06), (l + e, h - .06), (0, h + r))], roof)
        for y in (-l - .02, l + .02):
            _face(s, [p(x, y, zz) for x, zz in ((-.5, .02), (.5, .02), (.5, 2.0), (-.5, 2.0))], dark)
            for x in (-w * .62, w * .62):
                _face(s, [p(x + a, y, zz) for a, zz in ((-.35, h - 1.5), (.35, h - 1.5), (.35, h - .6), (-.35, h - .6))], dark)
        if it.get("bell"):
            s.solid([p(x, y, h + r - .4) for x, y in ((-.7, -.2), (.7, -.2), (.7, .2), (-.7, .2))], [p(x, y, h + r + 1.6) for x, y in ((-.7, -.2), (.7, -.2), (.7, .2), (-.7, .2))], "wall")
            for y in (-.22, .22):
                _face(s, [p(x, y, h + r + zz) for x, zz in ((-.3, .4), (.3, .4), (.3, 1.2), (-.3, 1.2))], dark)


@_g()
def colos_pads(s, oval, sets):
    """Low square blocks on the pier lines, marking lost piers: {piers [first, last] (named by the bay before each),
    only, d [near, far], w, z0, z1}."""
    o = _oval(oval)
    for a in sets:
        w = a["w"] / 2
        for i in a.get("only") or range(a["piers"][0], a["piers"][1] + 1):
            q = [(-w, a["d"][0]), (w, a["d"][0]), (w, a["d"][1]), (-w, a["d"][1])]
            s.solid([(*o.beside(i + .5, *p), a["z0"]) for p in q], [(*o.beside(i + .5, *p), a["z1"]) for p in q], "wall")


@_g()
def colos_rubble(s, oval, areas, seed=41):
    """Fallen blocks and heaps. `areas` are {bays, d [near, far], z, count, size, heap (height of a mound under them)}."""
    o = _oval(oval)
    for j, a in enumerate(areas):
        n0, n1 = a["bays"]
        if a.get("heap"):
            us, m, rows = _us(a["bays"]), 5, []
            whole = n1 - n0 + 1 >= o.n
            for i in range(m + 1):
                f = i / m
                rise = lambda c: a["heap"] * (.55 + .6 * _rand(c % (len(us) - 1), i, seed + j)) * math.sin(math.pi * f) ** .8 if 0 < i < m and (whole or 0 < c < len(us) - 1) else 0
                rows.append([(*o.on(u, a["d"][0] + (a["d"][1] - a["d"][0]) * f), a["z"] + rise(c)) for c, u in enumerate(us)])
            _strip(s, rows)
        for i in range(a.get("count", 0)):
            q = [_rand(i, j, seed, k) for k in range(7)]
            x, y = o.on(n0 - .5 + (n1 - n0 + 1) * q[0], a["d"][0] + (a["d"][1] - a["d"][0]) * q[1])
            z = a["z"] + a.get("heap", 0) * .5 * math.sin(math.pi * q[1])
            w, h, l, t = a["size"] * (.5 + .6 * q[2]), a["size"] * (.35 + .4 * q[3]), a["size"] * (.7 + .8 * q[4]), math.pi * q[5]
            c, n, tip = math.cos(t), math.sin(t), (q[6] - .5) * .5
            ring = [(-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2)]
            s.solid([(x + p * c - r * n, y + p * n + r * c, z - .1 + tip * (p / l + .5)) for p, r in ring], [(x + p * c - r * n, y + p * n + r * c, z + h + tip * (p / l + .5)) for p, r in ring], "wall")


@generator("site", main=("paving",), building=B)
def colos_plaza(s, oval, line, bays=(0, 79), step=1.0):
    """The paving round the building, out to the stone posts, as an outline [[d, z], ...] pulled round it."""
    _band(s, _oval(oval), list(bays), [tuple(p) for p in line], "paving", step=step)


@_g()
def colos_stairs(s, oval, flights, width=1.0):
    """Flights of steps over rows of seats: one step halfway up each seat. `flights` are {at [pier lines u], d0, z0, rows,
    tread, riser} of the seats they cross."""
    o = _oval(oval)
    w = width / 2
    for g in flights:
        t, r = g["tread"], g["riser"]
        for u in g["at"]:
            for i in range(g["rows"]):
                z = g["z0"] + i * r
                h, f, a = z + r / 2, g["d0"] - i * t + min(t / 2, .4), g["d0"] - i * t - .005
                p = lambda x, y, zz: (*o.beside(u, x, y), zz)
                _face(s, [p(-w, f, z), p(w, f, z), p(w, f, h), p(-w, f, h)])
                _face(s, [p(-w, f, h), p(w, f, h), p(w, a, h), p(-w, a, h)])
                for x in (-w, w):
                    _face(s, [p(x, f, z), p(x, a, z), p(x, a, h), p(x, f, h)])


@_g()
def colos_fill(s, oval, items):
    """Masonry closing round arches, a little behind the face: {bays, r, z0, spring, d, t, slit (true: a small dark
    window), plaque (a color: a pale slab with a round top on it)}."""
    o = _oval(oval)
    for it in items:
        for k in range(it["bays"][0], it["bays"][1] + 1):
            hole = [(-it["r"], it["z0"])] + _arch(it["r"], it["spring"], 8) + [(it["r"], it["z0"])]
            for d in (it["d"], it["d"] + it["t"]):
                _face(s, [(*o.at(k, x, d), z) for x, z in hole])
            z, y = it["z0"], it["d"] - .02
            if it.get("slit"):
                _face(s, [(*o.at(k, x, y), z + b) for x, b in ((-.35, 2.4), (.35, 2.4), (.35, 3.6), (-.35, 3.6))], "#2c2722")
            if it.get("plaque"):
                _face(s, [(*o.at(k, x, y - .04), z + b) for x, b in [(-1.2, 1.2), (-1.2, 3.0), (-.75, 3.2)] + _arch(.75, 4.3, 6) + [(.75, 3.2), (1.2, 3.0), (1.2, 1.2)]], it["plaque"])


@_g()
def colos_remains(s, oval, runs, d, z, base=-.6, per=2, seed=51, niche=(.8, 1.25), share=.7, top=None, dark="#2b2521"):
    """Broken masonry round the arena: blocks with flat, uneven tops. `runs` [[first, last bay], ...]; `d` [back,
    front], `z` [lowest, highest top], `per` blocks a bay, `share` of them with a dark `niche` [width, height] toward
    the arena, `top` the tone of the broken tops."""
    o = _oval(oval)
    for k0, k1 in runs:
        for i in range(per * (k1 - k0 + 1)):
            a, b = k0 - .5 + i / per + .002, k0 - .5 + (i + 1) / per - .002
            f, h = d[1] - .9 * _rand(i, k0, seed), z[0] + (z[1] - z[0]) * _rand(i, k0, seed, 1)
            q = [o.on(a, d[0]), o.on(b, d[0]), o.on(b, f), o.on(a, f)]
            for v, w in zip(q, q[1:] + q[:1]):
                _face(s, [(*v, base), (*w, base), (*w, h), (*v, h)])
            _face(s, [(*v, h) for v in q], top or "wall")
            if _rand(i, k0, seed, 2) < share:
                v, w = o.on(a, f + .02), o.on(b, f + .02)
                t = niche[0] / 2 / math.dist(v, w)
                p = [(v[0] + (w[0] - v[0]) * x, v[1] + (w[1] - v[1]) * x) for x in (.5 - t, .5 + t)]
                _face(s, [(*p[0], -.3), (*p[1], -.3), (*p[1], -.3 + niche[1]), (*p[0], -.3 + niche[1])], dark)


@_g()
def colos_tabernacle(s, oval, u, d, z, w=2.5, depth=1.3, h=4.5, plinth=1.2, radius=.14, rise=.5):
    """One shrine facing the arena: plinth, back wall, two columns, a beam and a curved pediment."""
    o = _oval(oval)

    def box(x0, x1, y0, y1, z0, z1):
        q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        s.solid([(*o.at(u, x, d + y), z + z0) for x, y in q], [(*o.at(u, x, d + y), z + z1) for x, y in q], "wall")
    a, top = w / 2, h - rise - .4
    box(-a, a, 0, depth, 0, plinth)
    box(-a + .15, a - .15, .1, .55, plinth - .02, top + .02)
    for g in (-1, 1):
        x = g * (a - .35)
        ring = lambda z_, r: [(*o.at(u, x + r * math.cos(t * math.pi / 4), d + depth - .3 + r * math.sin(t * math.pi / 4)), z + z_) for t in range(9)]
        _strip(s, [ring(plinth, radius), ring(top - .3, radius * .85), ring(top + .01, radius * 1.4)])
    box(-a + .08, a - .08, .08, depth - .04, top, top + .4)
    arc = [(x, top + .39 + rise * (1 - (x / a) ** 2) + .01) for x in (a * (i / 5 - 1) for i in range(11))]
    s.solid([(*o.at(u, x, d + .04), z + b) for x, b in arc], [(*o.at(u, x, d + depth), z + b) for x, b in arc], "wall")
