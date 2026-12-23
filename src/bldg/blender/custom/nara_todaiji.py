"""The Great Buddha Hall of Todai-ji, Nara (nara-todaiji): this building's own generators.

Model axes: x along the front, y into the building, z up, meters. Every part is drawn in the building's own coordinates, so `position` is
usually [0, 0, 0]. A run goes from `a` to `b` ([x, y]) with its outside on the right-hand side. Sizes all come from the components:
nothing here is a fact about the building. Faces nobody can see (backs, ends inside a pillar, tops under a roof) are left out.
"""
import math

from ..generators import generator

B = "nara-todaiji"
TAU = 2 * math.pi


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


def _face(s, pts, mat, uv=None, smooth=False):
    """One face from points of its own. `uv` gives (along, up) in meters for each point."""
    base = len(s.verts)
    s.verts += [tuple(p) for p in pts]
    s.faces.append(tuple(range(base, base + len(pts))))
    s.mats.append(mat)
    if uv:
        s.wraps[len(s.faces) - 1] = {base + i: uv[i] for i in range(len(pts))}
    elif smooth:
        s.wraps[len(s.faces) - 1] = {}


def _mesh(s, rows, mat, uvs=None, smooth=True, wrap=False, pick=None):
    """Faces between rows of points of equal length, sharing their corners. `pick(i, j)` may give another (material, uv function) for a face."""
    base, n = len(s.verts), len(rows[0])
    for r in rows:
        s.verts += [tuple(p) for p in r]
    for i in range(len(rows) - 1):
        for j in range(n if wrap else n - 1):
            k = (j + 1) % n
            idx = ((i, j), (i, k), (i + 1, k), (i + 1, j))
            pts = [rows[a][b] for a, b in idx]
            keep = [q for q in range(4) if math.dist(pts[q], pts[q - 1]) > 1e-5]
            if len(keep) < 3:
                continue
            f = [base + idx[q][0] * n + idx[q][1] for q in keep]
            use, m = uvs, mat
            if pick:
                m, use = pick(i, j)
            s.faces.append(tuple(f))
            s.mats.append(m)
            if use:
                s.wraps[len(s.faces) - 1] = {base + idx[q][0] * n + idx[q][1]: use(*idx[q]) for q in keep}
            elif smooth:
                s.wraps[len(s.faces) - 1] = {}


def _box(s, x0, y0, z0, x1, y1, z1, mat, skip=""):
    """A box without the sides named in `skip`: w e s n (x low, x high, y low, y high), b t (bottom, top)."""
    p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    for name, f in (("b", (3, 2, 1, 0)), ("t", (4, 5, 6, 7)), ("s", (0, 1, 5, 4)), ("e", (1, 2, 6, 5)), ("n", (2, 3, 7, 6)), ("w", (3, 0, 4, 7))):
        if name not in skip:
            _face(s, [p[i] for i in f], mat)


def _run(s, start, a, b):
    """What was drawn since `start` along x (outside facing -y, wall line at y = 0) goes to the line from a to b."""
    length = math.dist(a[:2], b[:2]) or 1
    c, n = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    s.verts[start:] = [(a[0] + x * c - y * n, a[1] + x * n + y * c, z) for x, y, z in s.verts[start:]]


def _post(s, x, y, rings, mat, sides=12, cap=False, tone=None):
    """A round post through (radius, z) rings, shaded round, without ends (or with its top)."""
    rows = [[(x + r * math.cos(TAU * k / sides), y + r * math.sin(TAU * k / sides), z) for k in range(sides)] for r, z in rings]
    n = max(1, round(TAU * max(r for r, _ in rings)))
    base = len(s.verts)
    for i, row in enumerate(rows):
        s.verts += row + [row[0]]
    for i in range(len(rows) - 1):
        for k in range(sides):
            f = [base + i * (sides + 1) + k, base + i * (sides + 1) + k + 1, base + (i + 1) * (sides + 1) + k + 1, base + (i + 1) * (sides + 1) + k]
            u0, u1, z0, z1 = n * k / sides, n * (k + 1) / sides, rings[i][1], rings[i + 1][1]
            s.faces.append(tuple(f))
            s.mats.append(tone(math.cos(TAU * (k + 0.5) / sides), math.sin(TAU * (k + 0.5) / sides)) if tone else mat)
            s.wraps[len(s.faces) - 1] = dict(zip(f, ((z0, u0), (z0, u1), (z1, u1), (z1, u0))))  # grain runs up the trunk
    if cap:
        _face(s, rows[-1], mat)


def _beam(s, p, q, w, h, mat, ends=True, top=True, bottom=True):
    """A squared timber from p to q (its foot line), w wide and h high."""
    d = math.dist(p[:2], q[:2]) or 1
    n = (-(q[1] - p[1]) / d * w / 2, (q[0] - p[0]) / d * w / 2)
    a = [(p[0] - n[0], p[1] - n[1], p[2]), (p[0] + n[0], p[1] + n[1], p[2]), (p[0] + n[0], p[1] + n[1], p[2] + h), (p[0] - n[0], p[1] - n[1], p[2] + h)]
    b = [(x + q[0] - p[0], y + q[1] - p[1], z + q[2] - p[2]) for x, y, z in a]
    for i, j, on in ((0, 1, bottom), (1, 2, True), (2, 3, top), (3, 0, True)):
        if on:
            _face(s, [a[i], a[j], b[j], b[i]], mat)
    if ends:
        _face(s, a[::-1], mat)
        _face(s, b, mat)


# ---------------------------------------------------------------------------------------------------------------- stone platform

@_g("base")
def ndj_platform(s, x0, y0, x1, y1, top, foot=-1.5, cap=0.35, lip=0.18, post=0.35, bay=3.0, plinth=0.3, stairs=(), floor="#a9a49a", panel="#8d8a82", rail=None):
    """A stone platform: panels between upright stones, a projecting edge slab, a paved floor, and flights of steps on any side.

    `stairs`: {side S E N W, at (distance along that side from its left end, seen from outside), w, n (steps), run (of one step), cheek (width)}.
    `rail` {h, inset, tone} adds a low stone rail round the top, open at the stairs.
    """
    cz = top - cap
    _face(s, [(x0 - lip, y0 - lip, top), (x1 + lip, y0 - lip, top), (x1 + lip, y1 + lip, top), (x0 - lip, y1 + lip, top)], "+" + floor)
    corner = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for k, side in enumerate("SENW"):
        a, b = corner[k], corner[(k + 1) % 4]
        length = math.dist(a, b)
        start = len(s.verts)
        _face(s, [(-lip, -lip, cz), (length + lip, -lip, cz), (length + lip, -lip, top), (-lip, -lip, top)], "base")
        _face(s, [(-lip, -lip, cz), (length + lip, -lip, cz), (length, 0, cz), (0, 0, cz)], "base")
        _face(s, [(0, 0, foot), (length, 0, foot), (length, 0, cz), (0, 0, cz)], "+" + panel)
        if plinth:
            _box(s, -0.12, -0.12, foot, length + 0.12, 0, plinth, "base", "nb")
        n = max(1, round(length / bay))
        flights = [t for t in stairs if t["side"] == side]
        for i in range(n + 1):
            x = i * length / n
            if post and not any(abs(x - t["at"]) < t["w"] / 2 + 0.3 for t in flights):
                _box(s, x - post / 2, -0.06, plinth or foot, x + post / 2, 0, cz, "base", "nbt")
        for t in flights:
            w, m, run = t["w"], t["n"], t["run"]
            h, xa, xb = top / m, t["at"] - w / 2, t["at"] + w / 2
            out, ch = -lip - 0.01, t.get("cheek", 0.4)
            for i in range(m - 1):  # step i counts from the platform down
                z = top - (i + 1) * h
                y = out - (i + 1) * run
                _face(s, [(xa, y, z), (xb, y, z), (xb, y + run, z), (xa, y + run, z)], "+" + floor)
                _face(s, [(xa, y, foot if i == m - 2 else z - h), (xb, y, foot if i == m - 2 else z - h), (xb, y, z), (xa, y, z)], "base")
            _face(s, [(xa, out, top - h), (xb, out, top - h), (xb, out, top), (xa, out, top)], "base")
            far = out - (m - 1) * run - 0.25
            for u, v in ((xa - ch, xa), (xb, xb + ch)):
                line = [(out, top + 0.06), (out - 0.5 * run, top + 0.06), (far, 0.45 * h + 0.1), (far, foot), (out, foot)]
                s.solid([(u, y, z) for y, z in line], [(v, y, z) for y, z in line], "base")
        _run(s, start, a, b)
    if rail:
        ndj_rail_run(s, [(x0 + rail["inset"], y0 + rail["inset"]), (x1 - rail["inset"], y0 + rail["inset"]), (x1 - rail["inset"], y1 - rail["inset"]), (x0 + rail["inset"], y1 - rail["inset"])],
                     top, rail, stairs)


def ndj_rail_run(s, ring, z, rail, stairs):
    for k, side in enumerate("SENW"):
        a, b = ring[k], ring[(k + 1) % 4]
        length = math.dist(a, b)
        gaps = sorted((t["at"] - rail["inset"] - t["w"] / 2 - 0.4, t["at"] - rail["inset"] + t["w"] / 2 + 0.4) for t in stairs if t["side"] == side)
        spans, x = [], 0.0
        for g0, g1 in gaps:
            spans.append((x, g0))
            x = g1
        spans.append((x, length))
        start = len(s.verts)
        for u, v in spans:
            if v - u < 0.5:
                continue
            n = max(1, round((v - u) / rail.get("bay", 2.2)))
            for i in range(n + 1):
                x = u + (v - u) * i / n
                if i == n and v == length:
                    continue  # the next side draws the corner post
                _box(s, x - 0.13, -0.13, z, x + 0.13, 0.13, z + rail["h"] + 0.15, "base", "b")
            for lo, hi in ((0.12, 0.28), (rail["h"] - 0.2, rail["h"])):
                _box(s, u, -0.07, z + lo, v, 0.07, z + hi, "base", "we")
        _run(s, start, a, b)


@_g("base")
def ndj_stones(s, xs, ys, z, r, h=0.25, skip=(), square=0.0, foot=None, sides=12):
    """Round base stones for pillars on a grid (`skip` names [column, row] pairs without one). `square` adds a square slab under each."""
    skip = {tuple(k) for k in skip}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            if (i, j) in skip:
                continue
            _mesh(s, [[(x + q * r * math.cos(TAU * k / sides), y + q * r * math.sin(TAU * k / sides), v) for k in range(sides)] for q, v in ((1.12, z - 0.02), (1.02, z + h))], "base", wrap=True)
            _face(s, [(x + 1.02 * r * math.cos(TAU * k / sides), y + 1.02 * r * math.sin(TAU * k / sides), z + h) for k in range(sides)], "base")
            if square:
                _box(s, x - square / 2, y - square / 2, z if foot is None else foot, x + square / 2, y + square / 2, z + 0.06, "base", "b")


@_g("wood")
def ndj_pillars(s, xs, ys, z0, z1, r, top=None, skip=(), only=None, hoops=(), hoop="#2c2a28", sides=12, cap=False, inside=None, outside=None):
    """Round timber pillars on a grid of `xs` by `ys` (or `only` the named [column, row] pairs). `hoops` are heights of iron bands,
    `inside` is the tone of the half that looks into the hall; `outside` [height, tone, ring] darkens the outer half of the pillars of that
    ring above that height."""
    skip = {tuple(k) for k in skip}
    pairs = [tuple(p) for p in only] if only else [(i, j) for i in range(len(xs)) for j in range(len(ys)) if (i, j) not in skip]
    for n, (i, j) in enumerate(pairs):
        x, y = xs[i], ys[j]
        end = z1 if not isinstance(z1, list) else z1[n % len(z1)]
        edge = (-1 if i == 0 else 1 if i == len(xs) - 1 else 0, -1 if j == 0 else 1 if j == len(ys) - 1 else 0)

        def tone(c, n):  # a side that looks out past the wall keeps the outdoor tone
            return "wood" if (edge[0] and c * edge[0] > -0.1) or (edge[1] and n * edge[1] > -0.1) else "+" + inside
        if outside:
            za, dark, k = outside
            edge = (-1 if i == k else 1 if i == len(xs) - 1 - k else 0, -1 if j == k else 1 if j == len(ys) - 1 - k else 0)
            _post(s, x, y, [(r, z0), (r, za)], "wood", sides)
            _post(s, x, y, [(r, za), (r, end)], "wood", sides, cap, lambda c, n: "+" + dark if (edge[0] and c * edge[0] > -0.1) or (edge[1] and n * edge[1] > -0.1) else "wood")
            for h in hoops:
                _post(s, x, y, [(r + 0.025, h - 0.08), (r + 0.025, h + 0.08)], hoop, sides)
            continue
        _post(s, x, y, [(r, z0), ((r + (top or r)) / 2, (z0 + end) / 2), (top or r, end)] if top else [(r, z0), (r, end)], "wood", sides, cap, tone if inside else None)
        for h in hoops:
            if h < end:
                _post(s, x, y, [(r + 0.025, h - 0.08), (r + 0.025, h + 0.08)], hoop, sides)


@_g("wood")
def ndj_beams(s, items):
    """Squared timbers. Each item: `a` and `b` ([x, y]), `z` (its underside), `w`, `h`; optional `nose` (runs on past both ends),
    `zb` (underside at b), `rise` (a bowed "rainbow" beam: its middle stands higher), `open` (leave out the ends), `at` (list of [dx, dy] repeats)."""
    for o in items:
        for dx, dy in o.get("at", [[0, 0]]):
            a, b = [o["a"][0] + dx, o["a"][1] + dy], [o["b"][0] + dx, o["b"][1] + dy]
            d = math.dist(a, b)
            t = [(b[i] - a[i]) / d for i in (0, 1)]
            nose = o.get("nose", 0)
            a, b = [a[i] - t[i] * nose for i in (0, 1)], [b[i] + t[i] * nose for i in (0, 1)]
            za, zb = o["z"], o.get("zb", o["z"])
            n = 8 if o.get("rise") else 1
            for k in range(n):
                p, q = ([a[i] + (b[i] - a[i]) * f for i in (0, 1)] + [za + (zb - za) * f + o.get("rise", 0) * (1 - (2 * f - 1) ** 2)] for f in (k / n, (k + 1) / n))
                _beam(s, p, q, o["w"], o["h"], "wood", ends=False)
            if not o.get("open"):
                for p, q in ((a + [za], b), (b + [zb], a)):
                    d = math.dist(p[:2], q[:2])
                    u = (-(q[1] - p[1]) / d * o["w"] / 2, (q[0] - p[0]) / d * o["w"] / 2)
                    _face(s, [(p[0] + u[0], p[1] + u[1], p[2]), (p[0] - u[0], p[1] - u[1], p[2]), (p[0] - u[0], p[1] - u[1], p[2] + o["h"]), (p[0] + u[0], p[1] + u[1], p[2] + o["h"])], "wood")


@_g("wood")
def ndj_brackets(s, sets, z, tiers, step, rise, arm=(0.3, 0.36), block=(0.5, 0.3), root=0.4, start=0.5, cross=0.0, tips=None, big=0.0, every=1):
    """Bracket sets: at each [x, y, direction in degrees, reach factor] a stack of arms, each reaching `step` farther out than the one below
    and carrying a small bearing block at its end. `cross` is the length of side arms on every `every`-th tier (0: none, as when the arms are
    pushed straight through the pillar), `tips` paints the arm ends, `big` is the size of a large block under the stack."""
    w, h = arm
    for x, y, deg, *k in sets:
        far = k[0] if k else 1.0
        first = len(s.verts)
        if big:
            _box(s, -big / 2, -big / 2, z - big * 0.62, big / 2, big / 2, z, "wood", "t")
        for i in range(tiers):
            zz, reach = z + i * rise, (start + (i + 1) * step) * far
            _box(s, -w / 2, -reach, zz, w / 2, root, zz + h, "wood", "nst")
            _face(s, [(-w / 2, -reach, zz + h * 0.25), (w / 2, -reach, zz + h * 0.25), (w / 2, -reach, zz + h), (-w / 2, -reach, zz + h)], tips or "wood")
            _face(s, [(-w / 2, -reach + h * 0.3, zz), (w / 2, -reach + h * 0.3, zz), (w / 2, -reach, zz + h * 0.25), (-w / 2, -reach, zz + h * 0.25)], "wood")
            gap = rise - h
            u, v, c = block[0] / 2, block[0] / 2 * 0.72, -reach + block[0] * 0.55
            if gap > 0.03:
                lo = [(-v, c - v, zz + h), (v, c - v, zz + h), (v, c + v, zz + h), (-v, c + v, zz + h)]
                hi = [(-u, c - u, zz + rise), (u, c - u, zz + rise), (u, c + u, zz + rise), (-u, c + u, zz + rise)]
                for q in range(4):
                    _face(s, [lo[q], lo[(q + 1) % 4], hi[(q + 1) % 4], hi[q]], "wood")
            if cross and i % every == 0 and gap > 0.03 and i < tiers - 1:
                _box(s, -cross / 2, c - w / 2 + 0.01, zz + rise + 0.004, cross / 2, c + w / 2 - 0.01, zz + rise + h - 0.01, "wood", "")
                for px in (-cross / 2 + u, cross / 2 - u):
                    _box(s, px - v, c - v, zz + rise + h - 0.01, px + v, c + v, zz + 2 * rise - 0.004, "wood", "t")
        a = math.radians(deg) + math.pi / 2  # drawn facing -y; direction 270 is south
        ca, sa = math.cos(a), math.sin(a)
        s.verts[first:] = [(x + p * ca - q * sa, y + p * sa + q * ca, r) for p, q, r in s.verts[first:]]


# ---------------------------------------------------------------------------------------------------------------------------- roofs

class _Roof:
    """The surface of a hipped roof with hollow slopes and rising corners: heights at any place, for tiles, rafters and ridges alike."""

    def __init__(self, cx, cy, eave, top, z_eave, z_top, sag=0.25, curve=None, corner=(0.0, 8.0, 2.5), out=0.0, kara=None, gap=None, dip=None):
        self.dip = dip  # [depth, distance from the corner, width]: an eave that hangs between middle and corner
        self.c, self.e, self.t, self.z0, self.z1 = (cx, cy), eave, top, z_eave, z_top
        self.sag, self.curve, self.corner, self.out, self.kara, self.gap = sag, curve, corner, out, kara, gap

    def f(self, t):
        if self.curve:  # [[share of the run, share of the rise], ...], joined smoothly
            c = self.curve
            for i in range(len(c) - 1):
                if t <= c[i + 1][0] + 1e-9:
                    def m(k):
                        a, b = c[max(0, k - 1)], c[min(len(c) - 1, k + 1)]
                        return (b[1] - a[1]) / (b[0] - a[0])
                    d = c[i + 1][0] - c[i][0]
                    u = (t - c[i][0]) / d
                    return ((2 * u ** 3 - 3 * u * u + 1) * c[i][1] + (u ** 3 - 2 * u * u + u) * d * m(i)
                            + (3 * u * u - 2 * u ** 3) * c[i + 1][1] + (u ** 3 - u * u) * d * m(i + 1))
        return t - self.sag * t * (1 - t)

    def half(self, side, t):
        """Half the length of a side at share t of the way up, and the distance of that side from the middle."""
        a, b = (0, 1) if side in "SN" else (1, 0)
        return self.e[a] + (self.t[a] - self.e[a]) * t, self.e[b] + (self.t[b] - self.e[b]) * t

    def under(self, side, x, t, d):
        """The point d meters square below the slope, so that boards and tiles run truly parallel."""
        hl, dist = self.half(side, t)
        e = 0.01 if t < 0.99 else -0.01
        m = abs(self.f(t + e) - self.f(t)) * (self.z1 - self.z0) / max(1e-6, abs(self.half(side, t + e)[1] - dist))
        n = math.sqrt(1 + m * m)
        return self.at(side, x, t, d / n, d * m / n)

    def at(self, side, x, t, drop=0.0, pull=0.0):
        """The point `x` along a side (from its middle, to the right seen from outside) and `t` of the way up."""
        hl, dist = self.half(side, t)
        rise, length, power = self.corner
        q = max(0.0, 1 - (hl - abs(x)) / length) ** power * max(0.0, 1 - t) ** 1.5
        z = self.z0 + (self.z1 - self.z0) * self.f(t) + rise * q - drop
        if self.dip:
            z -= self.dip[0] * math.exp(-((hl - abs(x) - self.dip[1]) / self.dip[2]) ** 2) * max(0.0, 1 - t) ** 2.5
        o = self.out * q
        dist += o - pull
        x += math.copysign(o * max(0.0, 1 - (hl - abs(x)) / length), x) if x else 0
        u, v = {"S": (x, -dist), "E": (dist, x), "N": (-x, dist), "W": (-dist, -x)}[side]
        return (self.c[0] + u, self.c[1] + v, z)

    def wave(self, x):
        """The curved gable's roof: S-shaped shoulders and a round top; its ends stand at `z`."""
        k = self.kara
        u = min(1.0, abs(x - k["at"]) / (k["w"] / 2))
        v = min(1.0, u / k.get("flat", 0.8))  # level tips, S-shaped shoulders, a broad round top
        return k["z"] + k["rise"] * (0.5 + 0.5 * math.cos(math.pi * v ** k.get("full", 1.25)))

    def meets(self, x, z):
        """The share of the way up at which the south slope reaches the height z at x."""
        lo, hi = 0.0, 1.0
        if self.at("S", x, 0)[2] >= z:
            return 0.0
        for _ in range(24):
            m = (lo + hi) / 2
            if self.at("S", x, m)[2] < z:
                lo = m
            else:
                hi = m
        return lo

    def strips(self, side, ts, cols):
        """The slope as strips of (x, t) rows; the south one may have a gap in its eave under the curved gable, where the tiles start higher up."""
        spread = [math.sin(math.pi / 2 * (2 * i / cols - 1)) * 0.55 + (2 * i / cols - 1) * 0.45 for i in range(cols + 1)]
        if side != "S" or not self.gap:
            return [([[(self.half(side, t)[0] * v, t) for v in spread] for t in ts], False)]
        g0, g1 = self.gap
        half, m = cols // 2, 12
        left = [[(-self.half(side, t)[0] + (g0 + self.half(side, t)[0]) * (i / half) ** 1.3, t) for i in range(half + 1)] for t in ts]
        right = [[(self.half(side, t)[0] - (self.half(side, t)[0] - g1) * (i / half) ** 1.3, t) for i in range(half, -1, -1)] for t in ts]
        if not self.kara:
            return [(left, False), (right, False)]
        mid = []
        for t in ts:
            row = []
            for i in range(m + 1):
                x = g0 + (g1 - g0) * i / m
                low = self.meets(x, self.wave(x) - 0.12)
                row.append((x, low + (1 - low) * t / max(ts)) if max(ts) >= 1 else (x, min(low, max(ts) - 0.01) + (max(ts) - min(low, max(ts) - 0.01)) * t / max(ts)))
            mid.append(row)
        return [(left, False), (mid, True), (right, False)]


def _roof(p):
    return _Roof(p["at"][0], p["at"][1], p["eave"], p["top"], p["z"][0], p["z"][1], p.get("sag", 0.25), p.get("curve"),
                 p.get("corner", (0.0, 8.0, 2.5)), p.get("out", 0.0), p.get("kara"), p.get("gap"))


@_g("roof")
def ndj_tiles(s, shape, spacing=0.4, course=0.4, rows=10, cols=24, thick=0.18, discs=False, sides="SENW", edge="#6f7070", end="#4c4d4e", cheeks=0.0):
    """The tiled surface of a hipped roof with hollow slopes and rising corners, its eave edge, and the round tile ends along it.

    `shape` (shared with the rafters and ridges): `at` [x, y] of the middle, `eave` and `top` half sizes [x, y], `z` [eave, top], `sag` or `curve`
    for the slope, `corner` [rise, length, power], `out` (corners pushed out in plan), `gap` [x0, x1] and `kara` {at, w, z, rise} for a curved
    gable that breaks the south eave.
    `cheeks` closes the two ends of a one-sided roof with boards that deep.
    """
    r = _roof(shape)
    ku, kv = 1.15 / (5 * spacing), 1.15 / (3 * course)
    for side in sides:
        ts = [i / rows for i in range(rows + 1)]
        far = [0.0]
        for a, b in zip(ts, ts[1:]):
            d = [r.half(side, t)[1] for t in (a, b)]
            z = [r.at(side, 0.0, t)[2] for t in (a, b)]
            far.append(far[-1] + math.hypot(d[0] - d[1], z[1] - z[0]))

        def up(t):
            k = min(rows - 1, int(t * rows))
            return far[k] + (far[k + 1] - far[k]) * (t * rows - k)
        for grid, high in r.strips(side, ts, cols):
            _mesh(s, [[r.at(side, x, t) for x, t in row] for row in grid], "roof", uvs=lambda i, j: (grid[i][j][0] * ku, up(grid[i][j][1]) * kv))
            if not high:
                foot = [r.at(side, x, t) for x, t in grid[0]]
                _mesh(s, [[(x, y, z - thick) for x, y, z in foot], foot], edge, smooth=False)
        if cheeks:
            for g in (-1, 1):
                line = [r.at(side, g * r.half(side, t)[0], t) for t in ts]
                _mesh(s, [[(x, y, z - cheeks) for x, y, z in line], line], edge, smooth=False)
        hl, _ = r.half(side, 0)
        n = int(2 * hl / spacing)
        for i in range(n):
            x = -hl + (i + 0.5) * 2 * hl / n
            if side == "S" and r.gap and r.gap[0] - 0.1 < x < r.gap[1] + 0.1:
                continue
            if discs:
                q, e = r.at(side, x, 0), spacing * 0.27
                c, d = {"S": ((1, 0), (0, -1)), "E": ((0, 1), (1, 0)), "N": ((-1, 0), (0, 1)), "W": ((0, -1), (-1, 0))}[side]
                _face(s, [(q[0] + e * math.cos(a) * c[0] + 0.03 * d[0], q[1] + e * math.cos(a) * c[1] + 0.03 * d[1], q[2] - e * 0.35 + e * math.sin(a)) for a in (TAU * k / 8 for k in range(8))], end)


@_g("roof")
def ndj_tilerows(s, shape, spacing, sides="SENW", rows=6, h=0.14, w=0.17, end="#55575a"):
    """The rows of round tiles standing up from a roof (same `shape` as its tiles), each with its round end at the eave."""
    r = _roof(shape)
    for side in sides:
        a, b = (0, 1) if side in "SN" else (1, 0)
        hl, _ = r.half(side, 0)
        n = int(2 * hl / spacing)
        for i in range(n):
            x = -hl + (i + 0.5) * 2 * hl / n
            t0 = 0.0
            if side == "S" and r.gap and r.gap[0] - 0.12 < x < r.gap[1] + 0.12:
                if not r.kara:
                    continue
                t0 = r.meets(x, r.wave(x))
            t1 = min(1.0, (r.e[a] - abs(x) - 0.1) / max(1e-6, r.e[a] - r.t[a])) if r.e[a] > r.t[a] else 1.0
            if t1 - t0 < 0.04:
                continue
            line = [t0] + [k / rows for k in range(1, rows) if t0 + 0.02 < k / rows < t1 - 0.02] + [t1]  # bends where the tiled surface bends
            for pair in (((-w * 1.35, -0.1), (0, h)), ((0, h), (w * 1.35, -0.1))):  # two halves, each with its own shading: one bent sheet turns black along its crest
                _mesh(s, [[r.at(side, x + u, t, -v) for u, v in pair] for t in line], "roof")
            if t0 == 0.0:
                c, d = {"S": ((1, 0), (0, -1)), "E": ((0, 1), (1, 0)), "N": ((-1, 0), (0, 1)), "W": ((0, -1), (-1, 0))}[side]
                q = r.at(side, x, 0)
                _face(s, [(q[0] + u * c[0] + 0.03 * d[0], q[1] + u * c[1] + 0.03 * d[1], q[2] + v) for u, v in ((0, h), (-w, -0.03), (-w * 0.55, -0.12), (w * 0.55, -0.12), (w, -0.03))], end)


@_g("wood")
def ndj_eaves(s, shape, wall, thick=0.18, board=0.2, rafter=(0.14, 0.18), spacing=0.6, fan=0.0, rows=3, cols=24, inset=0.25, sides="SENW", tips=None, second=None, boards=None, fascia=None, to=None, edge=None):
    """The underside of a roof's eaves: boards, and rafters from the edge to the wall line `wall` (half sizes [x, y]).

    `fan` (meters from the corner) spreads the rafters toward the corner there; 0 keeps them parallel. `second` {out, drop} adds a lower, shorter
    row of rafters. `tips` paints the rafter ends, `fascia` [height, tone] hangs a board over them, `to` (half sizes) carries the boards on
    inside past the wall. `rows` must be the same as the tiles' own, so that boards and tiles run parallel. `edge` paints the eave board.
    """
    r = _roof(shape)
    down = thick + board
    for side in sides:
        a, b = (0, 1) if side in "SN" else (1, 0)
        span = r.e[b] - r.t[b]
        t1 = min(0.999, (r.e[b] - wall[b]) / span)
        t2 = max(t1, min(0.999, (r.e[b] - to[b]) / span)) if to else t1
        for grid, high in r.strips(side, [i / rows for i in range(rows + 1) if i / rows < t2 - 0.01] + [t2], cols):
            _mesh(s, [[r.under(side, x, t, down) for x, t in row] for row in grid][::-1], boards or "wood", smooth=False)
            if high:
                continue
            _mesh(s, [[r.under(side, x, 0, down) for x, _ in grid[0]], [r.at(side, x, 0, thick) for x, _ in grid[0]]], edge or "wood", smooth=False)
            if fascia:
                t0 = (inset - 0.06) / span
                line = [x * r.half(side, t0)[0] / r.half(side, 0)[0] for x, _ in grid[0]]
                _mesh(s, [[r.at(side, x, t0, down + d) for x in line] for d in (fascia[0], -0.02)], fascia[1], smooth=False)
        hl, _ = r.half(side, 0)
        if r.t[0] < r.e[0]:  # the great corner rafter under the hip
            hip, (w, h) = [], rafter
            for i in range(5):
                t = 0.12 / span + (t1 * 1.02 - 0.12 / span) * i / 4
                p = r.at(side, r.half(side, t)[0], t, down)
                c = {"S": (0.7, 0.7), "E": (-0.7, 0.7), "N": (-0.7, -0.7), "W": (0.7, -0.7)}[side]
                hip.append([(p[0] - c[0] * w, p[1] - c[1] * w, p[2] + 0.05), (p[0] - c[0] * w, p[1] - c[1] * w, p[2] - 2 * h), (p[0] + c[0] * w, p[1] + c[1] * w, p[2] - 2 * h), (p[0] + c[0] * w, p[1] + c[1] * w, p[2] + 0.05)])
            _mesh(s, hip, "wood", smooth=False)
            _face(s, hip[0], "wood")
        for back, drop, gap in ([(inset, 0.0, spacing)] + ([(second["out"], second["drop"], second.get("spacing", spacing))] if second else [])):
            n = int(2 * hl / gap)
            for i in range(n):
                x = -hl + (i + 0.5) * 2 * hl / n
                if side == "S" and r.gap and r.gap[0] - 0.15 < x < r.gap[1] + 0.15:
                    continue
                t0 = back / span
                hw, _ = r.half(side, t1)
                xe = x * r.half(side, t0)[0] / hl
                xi, tt, corner = xe, t1, wall[a]
                if fan and abs(x) > corner - fan:  # radiate from a point behind the wall's corner
                    share = (abs(x) - (corner - fan)) / (hl - corner + fan)
                    xi = math.copysign(corner - fan + share * (hw - corner + fan) * 0.98, x)
                elif abs(xe) > hw - 0.05:  # cut by the hip
                    tt = max(t0 + 0.02, min(t1, (r.e[a] - abs(xe) - 0.12) / max(0.01, r.e[a] - r.t[a])))
                    if (tt - t0) * span < 0.4:
                        continue
                w, h = rafter
                pts = []
                for k in range(3):
                    f, lift = k / 2, 0.11 if k == 0 and not fascia else 0.0  # the tips stay clear of the eave board
                    t, xx = t0 + (tt - t0) * f, xe + (xi - xe) * f
                    pts.append([r.at(side, xx - w / 2, t, down + drop - 0.01 + lift), r.at(side, xx - w / 2, t, down + drop + h), r.at(side, xx + w / 2, t, down + drop + h), r.at(side, xx + w / 2, t, down + drop - 0.01 + lift)])
                _mesh(s, pts, "wood")
                if not fascia:
                    _face(s, pts[0], tips or "wood")


@_g("roof")
def ndj_ridges(s, shape, main=None, hip=None, top=None, body="#77787a", line="#c9c7c0", oni="#4a4b4c", ends=(("S", 1), ("E", 1), ("N", 1), ("W", 1))):
    """The ridges of a hipped roof: `main` [width, height] along the top, `hip` [width, height, start, step] down the four corners with an
    end tile, `top` [width, height] where a lower roof meets the wall above it."""
    r = _roof(shape)
    (cx, cy), (tx, ty) = r.c, r.t
    if main:
        w, h = main[:2]
        n, rows, half = 12, [], tx + (main[3] if len(main) > 3 else 0.0)  # `main`: width, height, lift of the ends, how far it runs past the roof's top
        for i in range(n + 1):
            x = -half + 2 * half * i / n
            z = r.z1 - 0.25 + main[2] * abs(x / half) ** 3 if len(main) > 2 else r.z1 - 0.25
            hh = h + 0.25
            low = -0.75 if half > tx and i in (0, n) else 0
            rows.append([(cx + x, cy + y, z + u) for y, u in ((-w / 2, low), (-w / 2, hh * 0.86), (-w * 0.32, hh), (w * 0.32, hh), (w / 2, hh * 0.86), (w / 2, low))])
        _mesh(s, rows, body, smooth=False)
        for k, row in ((0, rows[0]), (1, rows[-1])):
            _face(s, row, body)
        for u in (0.35, 0.6):
            for y, d in ((-w / 2, -1), (w / 2, 1)):
                _mesh(s, [[(p[0], cy + y + d * 0.03, row[2][2] - (h + 0.25) * (1 - u) + e) for row, p in ((row, row[0]) for row in rows)] for e in (0, 0.09)], line, smooth=False)
    if hip:
        w, h, begin, *more = hip
        steps = more[0] if more else 0
        high = more[1] if len(more) > 1 else h * 1.4  # the taller ridge above the upper end tile
        horn = more[2] if len(more) > 2 else 0  # length of the horn that curls up and out over each end tile
        for side, sgn in ends:
            run = math.hypot(r.e[0] - tx, r.e[1] - ty)
            legs = [(begin / run, 1.0, w, h)] + ([(steps / run, 1.0, w * 0.92, high)] if steps else [])
            for leg, (t0, t1, ww, hh) in enumerate(legs):
                rows = []
                n = 10
                for i in range(n + 1):
                    t = t0 + (t1 - t0) * i / n
                    hl, _ = r.half(side, t)
                    p = r.at(side, hl * sgn, t, 0.12)
                    q = r.at(side, r.half(side, min(1, t + 0.02))[0] * sgn, min(1, t + 0.02)) if t < 0.99 else None
                    if q:
                        d = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
                        nx, ny = -(q[1] - p[1]) / d, (q[0] - p[0]) / d
                    up = 0.1 * max(0, 1 - i / 2.0) * hh
                    rows.append([(p[0] + nx * v, p[1] + ny * v, p[2] + u) for v, u in ((-ww / 2, -0.35), (-ww / 2, hh * 0.8 + up), (-ww * 0.3, hh + up), (ww * 0.3, hh + up), (ww / 2, hh * 0.8 + up), (ww / 2, -0.35))])
                _mesh(s, rows, body, smooth=False)
                _face(s, rows[0], body)
                p, q = rows[0], rows[1]
                m = [sum(v[k] for v in p) / 6 for k in range(3)]
                d = math.hypot(q[0][0] - p[0][0], q[0][1] - p[0][1]) or 1
                dx, dy = (p[0][0] - q[0][0]) / d, (p[0][1] - q[0][1]) / d
                nx, ny = -dy, dx
                b, tall = p[0][2], hh * (1.15 if leg else 0.78)  # a small tile at the foot, the bigger one further up
                ww = ww * (1.0 if leg else 0.72)
                face = [(-0.75, 0), (-0.85, 0.45), (-0.55, 1.0), (-0.3, 1.25), (0, 1.55), (0.3, 1.25), (0.55, 1.0), (0.85, 0.45), (0.75, 0)]  # the end tile
                s.solid([(m[0] + nx * u * ww + dx * 0.02, m[1] + ny * u * ww + dy * 0.02, b + v * tall) for u, v in face],
                        [(m[0] + nx * u * ww + dx * 0.2, m[1] + ny * u * ww + dy * 0.2, b + v * tall) for u, v in face], oni)
                if horn:
                    zt = max(v[2] for v in p) - 0.12
                    rows = []
                    for f, g, k in ((-0.25, 0.0, 0.16), (0.25, 0.08, 0.15), (0.6, 0.28, 0.12), (0.85, 0.62, 0.08), (0.92, 0.98, 0.03)):
                        c = (m[0] + dx * f * horn, m[1] + dy * f * horn, zt + g * horn)
                        rows.append([(c[0] + nx * a * k, c[1] + ny * a * k, c[2] + e * k) for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
                    _mesh(s, rows, oni, wrap=True, smooth=False)
                    _face(s, rows[-1], oni)
    if top:
        w, h = top
        x0, x1, y0, y1 = cx - tx - 0.02, cx + tx + 0.02, cy - ty - 0.02, cy + ty + 0.02
        z = r.z1
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        out = [(x0 - w, y0 - w), (x1 + w, y0 - w), (x1 + w, y1 + w), (x0 - w, y1 + w)]
        _mesh(s, [[(x, y, z - 0.3) for x, y in out], [(x, y, z + h) for x, y in out], [(x, y, z + h * 1.2) for x, y in ring]], body, smooth=False, wrap=True)


@_g("wood")
def ndj_shibi(s, x, y, z, h, l, w):
    """A pair of curled ridge ends standing on the ridge at x and -x: a broad foot, a back that swells outward, a tip curling inward, fins."""
    prof = [(0.05, 0.0), (0.98, 0.0), (1.0, 0.16), (0.93, 0.32), (0.76, 0.46), (0.62, 0.58), (0.58, 0.70), (0.64, 0.80), (0.80, 0.84), (0.98, 0.80), (1.06, 0.86), (1.0, 0.95), (0.82, 1.0), (0.56, 0.98), (0.32, 0.88), (0.13, 0.70), (0.02, 0.48), (-0.02, 0.24)]
    for d in (-1, 1):
        pts = [(d * (x + 0.12 * l) - d * u * l, z + v * h) for u, v in prof]
        cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        mid = [(cx + (a - cx) * 0.8, cz + (b - cz) * 0.88 if b > z + 0.01 else b) for a, b in pts]
        rings = [[(a, y + v * w / 2, b) for a, b in line] for v, line in ((-1, mid), (-0.6, pts), (0.6, pts), (1, mid))]
        _mesh(s, rings, "wood", wrap=True, smooth=False)
        from mathutils import Vector
        from mathutils.geometry import tessellate_polygon
        for ring in (rings[0], rings[-1]):
            base = len(s.verts)
            s.verts += ring
            for f in tessellate_polygon([[Vector((a, c, 0)) for a, _, c in ring]]):
                s.faces.append(tuple(base + q for q in f))
                s.mats.append("wood")
        for k in range(12, 17):  # fins down the back
            a, b = pts[k], pts[k + 1]
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            n = math.dist(a, b)
            o = ((b[1] - a[1]) / n, -(b[0] - a[0]) / n)
            g = 1 if (m[0] + o[0] - cx) ** 2 + (m[1] + o[1] - cz) ** 2 > (m[0] - cx) ** 2 + (m[1] - cz) ** 2 else -1
            tip = (m[0] + g * o[0] * 0.10 * l, m[1] + g * o[1] * 0.10 * l)
            for v in (-0.35, 0.35):
                _face(s, [(a[0], y + v * w, a[1]), (b[0], y + v * w, b[1]), (tip[0], y + v * w * 0.6, tip[1])], "wood")
            _face(s, [(a[0], y - 0.35 * w, a[1]), (a[0], y + 0.35 * w, a[1]), (tip[0], y + 0.21 * w, tip[1]), (tip[0], y - 0.21 * w, tip[1])], "wood")
            _face(s, [(b[0], y - 0.35 * w, b[1]), (b[0], y + 0.35 * w, b[1]), (tip[0], y + 0.21 * w, tip[1]), (tip[0], y - 0.21 * w, tip[1])], "wood")


@_g("wood")
def ndj_ridgeends(s, x, y, z, w, h, t):
    """Demon-faced end tiles closing both ends of a ridge: plain stand-ins with horns and a raised boss."""
    out = [(-0.5, 0.0), (-0.56, 0.3), (-0.44, 0.62), (-0.40, 0.86), (-0.24, 0.80), (0.0, 1.0), (0.24, 0.80), (0.40, 0.86), (0.44, 0.62), (0.56, 0.3), (0.5, 0.0)]
    for d in (-1, 1):
        a = d * x
        s.solid([(a, y + u * w, z + v * h) for u, v in out], [(a + d * t, y + u * w, z + v * h) for u, v in out], "wood")
        rows = [[(a + d * (t + e), y + q * w * math.cos(TAU * i / 10), z + 0.42 * h + q * h * 0.8 * math.sin(TAU * i / 10)) for i in range(10)] for q, e in ((0.36, 0.0), (0.26, 0.14), (0.02, 0.2))]
        _mesh(s, rows, "wood", wrap=True)


@_g("wood")
def ndj_cheeks(s, upper, lower, x, y0, drop):
    """Boards closing the ends of a raised strip of roof: between its slope and the lower roof beside it, from the wall line y0 inward."""
    a, b = _roof(upper), _roof(lower)
    for g in x:
        def z(r, y):
            return r.at("S", g, max(0.0, min(1.0, (y - r.c[1] + r.e[1]) / (r.e[1] - r.t[1]))))[2]
        first = max(a.c[1] - a.e[1], b.c[1] - b.e[1]) + 0.05
        ys = [first + (a.c[1] - a.t[1] - first) * i / 8 for i in range(9)]
        _mesh(s, [[(g, y, min(z(b, y) - drop - 0.15, z(a, y) - drop - 0.1)) for y in ys], [(g, y, z(a, y) - 0.06) for y in ys]], "wood", smooth=False)


@_g("wood")
def ndj_balcony(s, x, y, x_in, y_in, z, t, foot):
    """A narrow gallery all round an upper storey: its floor, edge beam and the boarding down to the roof below."""
    out, inn = [(-x, -y), (x, -y), (x, y), (-x, y)], [(-x_in, -y_in), (x_in, -y_in), (x_in, y_in), (-x_in, y_in)]
    g = 0.35
    low = [(-x + g, -y + g), (x - g, -y + g), (x - g, y - g), (-x + g, y - g)]
    _mesh(s, [[(*p, foot) for p in low], [(*p, z) for p in low], [(*p, z) for p in out], [(*p, z + t) for p in out], [(*p, z + t) for p in inn]], "wood", wrap=True, smooth=False)


@_g("wood")
def ndj_truss(s, xs, y0, y1, z, h, n, w):
    """Riveted lattice girders running front to back at each x: two booms and crossed bars."""
    for x in xs:
        for a in (z, z + h - w):
            _box(s, x - w / 2, y0, a, x + w / 2, y1, a + w, "wood", "")
        d = (y1 - y0) / n
        for i in range(n):
            for p, q, e in ((z + w, z + h - w, -0.05), (z + h - w, z + w, 0.05)):
                a, b = (y0 + i * d, p), (y0 + (i + 1) * d, q)
                m = math.hypot(d, q - p)
                u = (-(q - p) / m * w * 0.3, d / m * w * 0.3)
                for f in (e - 0.03, e + 0.03):
                    _face(s, [(x + f, a[0] + u[0], a[1] + u[1]), (x + f, b[0] + u[0], b[1] + u[1]), (x + f, b[0] - u[0], b[1] - u[1]), (x + f, a[0] - u[0], a[1] - u[1])], "wood")


@_g("wood")
def ndj_props(s, posts, r):
    """Round props: [x, y, foot, top] each."""
    for x, y, z0, z1 in posts:
        _post(s, x, y, [(r, z0), (r * 0.9, z1)], "wood", 14, cap=True)


@_g("wood")
def ndj_window(s, at, w, z, frame, shutter, sill):
    """A shuttered opening in the front wall: heavy frame, two leaves folded back, a deep sill on brackets. Nothing fills it: one looks in."""
    x, y = at
    (z0, z1), h = z, w / 2
    for a, b, p, q in ((-h - frame, h + frame, z0 - frame, z0), (-h - frame, h + frame, z1, z1 + frame), (-h - frame, -h, z0, z1), (h, h + frame, z0, z1)):
        _box(s, x + a, y - 0.2, p, x + b, y + 0.2, q, "wood", "")
    _box(s, x - h - frame - 0.2, y - 0.2 - sill, z0 - frame - 0.16, x + h + frame + 0.2, y - 0.21, z0 - frame + 0.02, "wood", "")
    for d in (-1, 1):
        a, b = sorted((d * (h + 0.06), d * (h + 0.06 + shutter * 0.62)))
        _box(s, x + a, y - 0.36, z0, x + b, y - 0.28, z1, "wood", "")
        for v in (0.12, 0.5, 0.88):
            zz = z0 + (z1 - z0) * v
            _box(s, x + a + 0.04, y - 0.41, zz - 0.07, x + b - 0.04, y - 0.36, zz + 0.07, "wood", "n")


@_g("wood")
def ndj_lantern(s, at, z, h, r, light="#d9b45a", sides=8):
    """An eight-sided bronze lantern: stone-like foot, round shaft, lotus bracket, lamp house with pierced panels, spreading roof, jewel."""
    x, y = at

    def ring(q, v, turn=0.5):
        return [(x + r * q * math.cos(TAU * (k + turn) / sides), y + r * q * math.sin(TAU * (k + turn) / sides), z + h * v) for k in range(sides)]
    _mesh(s, [ring(q, v) for q, v in ((1.05, -0.12), (1.05, 0.05), (0.9, 0.055), (0.86, 0.085), (0.5, 0.12))], "wood", wrap=True, smooth=False)
    _post(s, x, y, [(r * 0.27, z + h * 0.11), (r * 0.25, z + h * 0.22), (r * 0.31, z + h * 0.235), (r * 0.31, z + h * 0.265), (r * 0.25, z + h * 0.28), (r * 0.25, z + h * 0.38), (r * 0.62, z + h * 0.44), (r * 0.78, z + h * 0.465)], "wood", 12)
    _mesh(s, [ring(q, v) for q, v in ((0.70, 0.45), (0.86, 0.455), (0.86, 0.48), (0.66, 0.485))], "wood", wrap=True, smooth=False)
    _mesh(s, [ring(0.58, 0.48), ring(0.58, 0.70)], light, wrap=True, smooth=False)
    lo, hi = ring(0.64, 0.48), ring(0.64, 0.70)
    for k in range(sides):
        a, b, c, d = lo[k], lo[(k + 1) % sides], hi[(k + 1) % sides], hi[k]

        def at_(u, v):
            return tuple((a[i] * (1 - u) + b[i] * u) * (1 - v) + (d[i] * (1 - u) + c[i] * u) * v for i in range(3))
        for u0, u1, v0, v1 in ((0, 0.12, 0, 1), (0.88, 1, 0, 1), (0.12, 0.88, 0, 0.14), (0.12, 0.88, 0.86, 1), (0.46, 0.54, 0.14, 0.86), (0.12, 0.88, 0.46, 0.54)):
            _face(s, [at_(u0, v0), at_(u1, v0), at_(u1, v1), at_(u0, v1)], "wood")
    _mesh(s, [ring(q, v) for q, v in ((0.60, 0.69), (1.12, 0.70), (1.16, 0.735), (0.80, 0.775), (0.42, 0.83), (0.16, 0.87))], "wood", wrap=True, smooth=False)
    _post(s, x, y, [(r * 0.2, z + h * 0.865), (r * 0.2, z + h * 0.89), (r * 0.1, z + h * 0.90), (r * 0.19, z + h * 0.935), (r * 0.13, z + h * 0.97), (0.005, z + h)], "wood", 10)


@_g("wood")
def ndj_karahafu(s, shape, ahead=0.3, board=0.5, thick=0.3, deep=0.25, pendant=1.2, gold="#a98f4a", roof="#7f9a8c", ridge=None, oni="#4a4b4c", ground=None, back=1.2, eave=0.4, wall=None):
    """The curved gable over the middle of a roof's south eave: its own bowed roof running back into the slope, a thick bargeboard that follows
    the wave, the hanging ornament and metal fittings, boards (tone `ground`) set `back` behind it that close the sides down to the tiles, the cut edge of
    the main eave (`eave` deep), the front `wall` [y, foot, tone] carried up to the curved roof, and a ridge with an end tile."""
    r = _roof(shape)
    k, cx = r.kara, r.c[0]
    n = 30
    xs = [k["at"] + k["w"] * (i / n - 0.5) for i in range(n + 1)]
    front = r.c[1] - r.e[1] - ahead
    span = r.e[1] - r.t[1]

    def end(x, z):
        return min(r.c[1] - r.t[1], r.c[1] - r.e[1] + r.meets(x, z) * span + 0.15)
    top = [r.wave(x) for x in xs]
    roof_t = "+" + roof
    rows = []
    for f in (0.0, 0.5, 1.0):
        rows.append([(cx + x, front + (end(x, z) - front) * f, z) for x, z in zip(xs, top)])
    _mesh(s, rows, roof_t, uvs=lambda i, j: (rows[i][j][1], xs[j]))
    _mesh(s, [[(x, y, z - thick) for x, y, z in row] for row in (rows[0], rows[2])], "wood")
    _mesh(s, [rows[0], [(x, y, z - thick) for x, y, z in rows[0]]], roof_t, smooth=False)
    for q in (0, n):
        _face(s, [rows[0][q], rows[2][q], (*rows[2][q][:2], rows[2][q][2] - thick), (*rows[0][q][:2], rows[0][q][2] - thick)], roof_t)
    line, norm = [(x, z - thick * 0.55) for x, z in zip(xs, top)], []
    for i in range(n + 1):
        a, b = line[max(0, i - 1)], line[min(n, i + 1)]
        d = math.dist(a, b)
        u = 1 - abs(2 * i / n - 1)
        h = board * (1 + 0.45 * (1 - u) ** 3)
        norm.append((line[i][0] + (b[1] - a[1]) / d * h * 0.6, line[i][1] - h))
    y0, y1 = front + 0.12, front + 0.12 + deep
    _mesh(s, [[(cx + x, y, z) for x, z in edge] for y, edge in ((y1, line), (y0, line), (y0, norm), (y1, norm))], "wood", smooth=False)
    for q in (0, n):
        _face(s, [(cx + line[q][0], y0, line[q][1]), (cx + norm[q][0], y0, norm[q][1]), (cx + norm[q][0], y1, norm[q][1]), (cx + line[q][0], y1, line[q][1])], "wood")
    ye = r.c[1] - r.e[1]

    def slope(x, y):
        return r.at("S", x, max(0.0, min(1.0, (y - ye) / span)))[2]
    yb = front + back
    tone = ground or "wood"
    for x in (xs[1], xs[-2]):  # closed at the sides, down to the tiles
        z, y2 = r.wave(x) - thick * 0.5, end(x, r.wave(x))
        ys = [yb + (y2 - yb) * i / 4 for i in range(5)]
        _mesh(s, [[(cx + x, y, slope(x, y) - 0.15) for y in ys], [(cx + x, y, z) for y in ys]], tone, smooth=False)
    for g, d in ((r.gap[0], -1), (r.gap[1], 1)) if r.gap else ():
        z, y2 = r.wave(g) - thick, end(g, r.wave(g))  # the cut edge of the main roof
        n1 = 8
        ys = [ye + 0.02 + (y2 - ye) * i / n1 for i in range(n1 + 1)]
        _mesh(s, [[(cx + g, y, slope(g, y) - eave) for y in ys], [(cx + g, y, slope(g, y) + 0.03 if y < yb else max(z + 0.02, slope(g, y) - eave + 0.02)) for y in ys]], "wood", smooth=False)
        out = [x for x in xs[1:-1] if (x - g) * d > 0.05] + [g]
        out.sort()
        _mesh(s, [[(cx + x, yb, slope(x, yb) - 0.15) for x in out], [(cx + x, yb, r.wave(x) - thick * 0.5) for x in out]], tone, smooth=False)
    if r.gap and wall:  # the front wall goes on up to the curved roof
        inner = [r.gap[0]] + [x for x in xs if r.gap[0] + 0.05 < x < r.gap[1] - 0.05] + [r.gap[1]]
        _mesh(s, [[(cx + x, wall[0], wall[1]) for x in inner], [(cx + x, wall[0], r.wave(x) - thick * 0.5) for x in inner]], wall[2], smooth=False)
    if pendant:
        z = norm[n // 2][1] + 0.12
        p = [(0, 0), (0.32, -0.05), (0.62, -0.3), (0.5, -0.5), (0.3, -0.55), (0.34, -0.78), (0.15, -0.88), (0, -1.05)]
        out = [(cx + k["at"] + u * pendant, z + v * pendant) for u, v in p] + [(cx + k["at"] - u * pendant, z + v * pendant) for u, v in p[-2:0:-1]]
        s.prism(out, y0 - 0.1, y0 - 0.012, "wood")
        c = [(cx + k["at"] + 0.13 * math.cos(TAU * i / 8), y0 - 0.108, z - 0.32 * pendant + 0.13 * math.sin(TAU * i / 8)) for i in range(8)]
        _face(s, c, gold)
    def on(q, v):  # a point of the bargeboard: q along it, v from its foot (0) to its top (1)
        i = min(n - 1, int(q))
        a, b = ([e[i][g] + (e[i + 1][g] - e[i][g]) * (q - i) for g in (0, 1)] for e in (norm, line))
        return (cx + a[0] + (b[0] - a[0]) * v, y0 - 0.008, a[1] + (b[1] - a[1]) * v)
    _mesh(s, [[on(i, v) for i in range(n + 1)] for v in (0.07, 0.16)], gold, smooth=False)  # one thin gilt line
    for q in (n / 2 - 7.5, n / 2 + 7.5, 0.5, n - 0.5):  # small mounts
        _face(s, [on(q - 0.3, 0.3), on(q + 0.3, 0.3), on(q + 0.3, 0.85), on(q - 0.3, 0.85)], gold)
    if ridge:
        w, h = ridge
        z, x = r.wave(k["at"]), cx + k["at"]
        _box(s, x - w / 2, front + 0.1, z - 0.05, x + w / 2, end(k["at"], z + h), z + h, oni, "nb")
        half = [(1.9, -0.1), (2.3, 0.25), (1.95, 0.6), (1.5, 0.62), (1.6, 1.0), (1.2, 1.35), (0.75, 1.4), (0.7, 1.75), (0.35, 2.0)]
        s.prism([(x - u * w, z + v * h) for u, v in half] + [(x, z + 2.35 * h)] + [(x + u * w, z + v * h) for u, v in half[::-1]], front - 0.06, front + 0.12, oni)


# --------------------------------------------------------------------------------------------------------------------------- walls

@_g("wall")
def ndj_walls(s, items, wood="#5b4a3c", dark="#2a2521"):
    """Wall panels between pillars, one item each: `a`, `b`, `z` [foot, top], `kind`:
    plaster, lattice (upright bars before a dark ground), door (two plank leaves; `open` in degrees swings them), folded (a doorway `w` wide
    with leaves `leaf` wide folded back), planks, or shutters.
    Optional `t` (thickness), `frame` (width of the timber round it), `bars` (their spacing), `rails` (heights of cross timbers)."""
    _panels(s, items, wood, "+" + wood, dark)


@_g("wood")
def ndj_doors(s, items, dark="#2a2521"):
    """Doors, latticed doors and windows, boarding: the same items as ndj_walls, all in timber."""
    _panels(s, items, "wood", "wood", dark)


def _panels(s, items, wood, W, dark):
    for o in items:
        length, start = math.dist(o["a"], o["b"]), len(s.verts)
        (z0, z1), t, f, kind = o["z"], o.get("t", 0.12), o.get("frame", 0.25), o["kind"]
        g = f if kind != "plaster" or o.get("frame") else 0.0
        if g:
            for u, v, p, q in ((0, length, z0, z0 + g), (0, length, z1 - g, z1), (0, g, z0 + g, z1 - g), (length - g, length, z0 + g, z1 - g)):
                _box(s, u, -t - 0.06, p, v, t + 0.06, q, wood, "")
        x0, x1, lo, hi = g, length - g, z0 + g, z1 - g
        if kind == "plaster":
            _box(s, x0, -t / 2, lo, x1, t / 2, hi, "wall", "webtn")
            _face(s, [(x1, t / 2, lo), (x0, t / 2, lo), (x0, t / 2, hi), (x1, t / 2, hi)], "+" + o["inner"] if o.get("inner") else "wall")
            for h in o.get("rails", ()):
                for y in (-t / 2 - 0.05, t / 2):
                    _box(s, x0, y, h - 0.12, x1, y + 0.05, h + 0.12, wood, "we" + ("n" if y < 0 else "s"))
        elif kind == "lattice":
            _box(s, x0, 0.0, lo, x1, 0.05, hi, o.get("back", dark), "webt")
            gap = o.get("bars", 0.24)
            n = max(2, round((x1 - x0) / gap))
            for i in range(1, n):
                x = x0 + (x1 - x0) * i / n
                _box(s, x - gap * 0.24, -t * 0.8, lo, x + gap * 0.24, 0, hi, o.get("tone", wood), "nbt")
            for h in o.get("rails", ()):
                _box(s, x0, -t * 0.8 - 0.03, h - 0.07, x1, 0, h + 0.07, wood, "nwe")
        elif kind == "lattdoor":  # two latticed leaves, swung out by `open` degrees
            ang = math.radians(o.get("open", 0))
            wl = (x1 - x0) / 2 - 0.05
            for sgn, hinge in ((1, x0 + 0.03), (-1, x1 - 0.03)):
                k = len(s.verts)
                for u, v, p, q in ((0, wl, lo + 0.04, lo + 0.26), (0, wl, hi - 0.24, hi - 0.04), (0, 0.2, lo + 0.26, hi - 0.24), (wl - 0.2, wl, lo + 0.26, hi - 0.24)):
                    _box(s, u, -0.07, p, v, 0.07, q, W, "")
                for i in range(1, 6):
                    x = 0.2 + (wl - 0.4) * i / 6
                    _face(s, [(x - 0.045, -0.0, lo + 0.26), (x + 0.045, 0.0, lo + 0.26), (x + 0.045, 0.0, hi - 0.24), (x - 0.045, 0.0, hi - 0.24)], W)
                m = max(3, round((hi - lo) / 0.75))
                for i in range(1, m):
                    z = lo + 0.26 + (hi - lo - 0.5) * i / m
                    _face(s, [(0.2, 0.012, z - 0.045), (wl - 0.2, 0.012, z - 0.045), (wl - 0.2, 0.012, z + 0.045), (0.2, 0.012, z + 0.045)], W)
                c, q = math.cos(ang), math.sin(ang)
                s.verts[k:] = [(hinge + sgn * (x * c + y * q), -x * q + y * c, z) for x, y, z in s.verts[k:]]
        elif kind in ("door", "shutters"):
            ang = o.get("open", 0)
            for sgn, hinge in ((1, x0 + 0.03), (-1, x1 - 0.03)):
                k = len(s.verts)
                wl = (x1 - x0) / 2 - 0.05
                _box(s, 0, -0.07, lo + 0.05, wl, 0.05, hi - 0.03, W, "")
                rails = o.get("rails") or [lo + (hi - lo) * v for v in (0.08, 0.36, 0.64, 0.92)]
                for h in rails:
                    _box(s, 0.03, -0.12, h - 0.13, wl - 0.03, -0.07, h + 0.13, wood, "nwe")
                if o.get("inward"):
                    c, n_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                else:
                    c, n_ = math.cos(math.radians(ang)), -math.sin(math.radians(ang))
                s.verts[k:] = [(hinge + sgn * (x * c + y * n_), x * n_ + y * c, z) for x, y, z in s.verts[k:]]
        elif kind == "folded":  # a doorway with its leaves folded back beside it, their tops cusped
            w, lw = o["w"], o["leaf"]
            m = length / 2
            for u, v in ((x0, m - w / 2), (m + w / 2, x1)):
                _box(s, u, -0.05, lo, v, 0.05, hi, wood, "webt")
            for u in (m - w / 2, m + w / 2):
                _box(s, u - 0.17, -0.16, lo, u + 0.17, 0.16, hi, wood, "bt")
            for u in o.get("posts", ()):
                _box(s, m + u - 0.13, -0.1, lo, m + u + 0.13, 0.1, hi, wood, "bt")
            if o.get("lintel"):
                _box(s, m - w / 2 + 0.17, -0.12, o["lintel"] - 0.15, m + w / 2 - 0.17, 0.12, o["lintel"] + 0.15, wood, "we")
                _box(s, m - w / 2 + 0.17, -0.02, o["lintel"] + 0.15, m + w / 2 - 0.17, 0.03, hi, dark, "webt")
                n = max(2, round(w / 0.3))
                for i in range(1, n):
                    x = m - w / 2 + w * i / n
                    _box(s, x - 0.05, -0.08, o["lintel"] + 0.15, x + 0.05, -0.02, hi, wood, "nbt")
            H = hi - lo - 0.15
            for sgn in (-1, 1):
                for k, ang in enumerate(o.get("angles", (168, 118))):
                    a, first = math.radians(ang), len(s.verts)
                    prof = [(0.03, 0.0), (lw, 0.0), (lw, H * 0.95), (lw * 0.76, H * 0.968), (lw * 0.515, H), (lw * 0.27, H * 0.968), (0.03, H * 0.95)]
                    s.solid([(x, -0.05, lo + 0.05 + z) for x, z in prof], [(x, 0.05, lo + 0.05 + z) for x, z in prof], "+" + o["tone"])
                    for h in (0.05, 0.3, 0.55, 0.8):
                        _box(s, 0.05, 0.05, lo + H * h, lw - 0.03, 0.095, lo + H * h + 0.24, wood, "swe")
                    c, q = math.cos(a), math.sin(a)
                    hinge = (m + sgn * (w / 2 + 0.05 + 0.02 * k), -0.24 - 0.12 * (1 - k))
                    s.verts[first:] = [(hinge[0] - sgn * (x * c - y * q), hinge[1] - (x * q + y * c), z) for x, y, z in s.verts[first:]]
        elif kind == "planks":
            _box(s, x0, -0.05, lo, x1, 0.05, hi, W, "webt")
        _run(s, start, o["a"], o["b"])


@_g("wood")
def ndj_ceiling(s, x0, y0, x1, y1, z, cell=1.8, bar=(0.18, 0.2), tone="#4b3b2e", fine=0.0, hole=None):
    """A coffered timber ceiling: one board with a grid of bars under it. The board's edges tuck into the walls.
    `fine` is the spacing of a thin lattice between the bars."""
    xs = [x0, x1] if not hole else [x0, hole[0], hole[2], x1]
    ys = [y0, y1] if not hole else [y0, hole[1], hole[3], y1]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if hole and i == 1 and j == 1:
                continue
            _box(s, xs[i], ys[j], z, xs[i + 1], ys[j + 1], z + 0.08, "+" + tone, "wesn")
    if fine:
        for k, (lo, hi, a, b) in enumerate(((x0, x1, y0, y1), (y0, y1, x0, x1))):
            n = round((hi - lo) / fine)
            for i in range(1, n):
                v, e, zz = lo + (hi - lo) * i / n, fine * 0.17, z - 0.03 - 0.02 * k
                spans = [(a, b)]
                if hole and hole[k] < v < hole[k + 2]:
                    spans = [(a, hole[1 - k]), (hole[3 - k], b)]
                for p0, p1 in spans:
                    pts = [(v - e, p0), (v + e, p0), (v + e, p1), (v - e, p1)]
                    _face(s, [(*(p if k == 0 else p[::-1]), zz) for p in (pts[::-1] if k == 0 else pts)], "wood")
    w, h = bar
    for lo, hi, other, along in ((x0, x1, (y0, y1), 0), (y0, y1, (x0, x1), 1)):
        n = round((hi - lo) / cell)
        for i in range(1, n):
            v = lo + (hi - lo) * i / n
            spans = [other]
            if hole and hole[along] < v < hole[along + 2]:
                spans = [(other[0], hole[1 - along]), (hole[3 - along], other[1])]
            for p, q in spans:
                d = 0.0 if along == 0 else 0.03
                if along == 0:
                    _box(s, v - w / 2, p, z - h + d, v + w / 2, q, z, "wood", "tsn")
                else:
                    _box(s, p, v - w / 2, z - h + d, q, v + w / 2, z, "wood", "twe")


@_g("wood")
def ndj_struts(s, sets, z, h, w, t=0.16, kind="arms", mat2=None):
    """Bracket pieces lying flat on a wall between the pillars, at each [x, y, direction in degrees]: `arms` (two stacked cross arms on small
    blocks, on a short post) or `frog` (a splayed, leg-shaped strut)."""
    arms = [(0.0, 0.0), (0.10, 0.0), (0.12, 0.18), (0.31, 0.26), (0.33, 0.42), (0.24, 0.48), (0.44, 0.58), (0.5, 0.80), (0.42, 1.0)]
    frog = [(0.0, 0.42), (0.12, 0.36), (0.30, 0.08), (0.5, 0.0), (0.42, 0.22), (0.24, 0.52), (0.14, 0.68), (0.24, 0.84), (0.24, 1.0)]
    half = arms if kind == "arms" else frog
    line = [(u * w, z + v * h) for u, v in half] + [(-u * w, z + v * h) for u, v in reversed(half) if u > 0]
    if kind == "frog":
        line = [(u * w, z + v * h) for u, v in half] + [(-u * w, z + v * h) for u, v in half[::-1][:-1]]
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    tri = tessellate_polygon([[Vector((x, q, 0)) for x, q in line]])
    for x, y, deg in sets:
        first = len(s.verts)
        base = len(s.verts)
        s.verts += [(u, -t, v) for u, v in line]
        for f in tri:
            s.faces.append(tuple(base + i for i in f))
            s.mats.append("wood")
        n = len(line)
        for i in range(n):
            a, b = line[i], line[(i + 1) % n]
            _face(s, [(a[0], -t, a[1]), (b[0], -t, b[1]), (b[0], 0, b[1]), (a[0], 0, a[1])], mat2 or "wood")
        a = math.radians(deg) + math.pi / 2
        ca, sa = math.cos(a), math.sin(a)
        s.verts[first:] = [(x + p * ca - q * sa, y + p * sa + q * ca, r) for p, q, r in s.verts[first:]]


@_g("wood")
def ndj_railing(s, path, z, h, bay=2.0, post=0.14, rails=(0.12, 0.55, 1.0), bar=0.11, panel=None, closed=False, knob=None, past=0.0):
    """A timber balustrade along `path` ([x, y] points): posts, level rails (shares of the height), an optional panel between the lower two."""
    pts = path + path[:1] if closed else path
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        length, start = math.dist(a, b), len(s.verts)
        n = max(1, round(length / bay))
        for i in range(n + (0 if closed or k < len(pts) - 2 else 1)):
            x = i * length / n
            _box(s, x - post / 2, -post / 2, z, x + post / 2, post / 2, z + h * (rails[-1] if not knob else 1.0) - bar * 0.5, "wood", "bt")
            if knob:
                _post(s, x, 0, [(post * 0.5, z + h), (post * 0.62, z + h * 1.06), (post * 0.5, z + h * 1.14), (0.01, z + h * 1.22)], knob, 8)
        for q, v in enumerate(rails):
            top = v == rails[-1]
            e = past if top else 0.0
            g = bar / 2 * (1.0 if top else 0.8)
            _box(s, -e, -g, z + h * v - bar * (0.5 if not top else 1), length + e, g, z + h * v + (bar * 0.5 if not top else 0.004), "wood", "we" if not e else "")
        if panel:
            _box(s, 0, -0.02, z + h * rails[0] + bar * 0.4, length, 0.02, z + h * rails[1] - bar * 0.4, panel, "webt")
        _run(s, start, a, b)


# ------------------------------------------------------------------------------------------------------------------------- figures

def _clay(balls, limbs, voxel, faces, move=None):
    """One smooth body from ellipsoids (x, y, z, rx, ry, rz) and tapered limbs (p, q, radius at p, radius at q), joined and thinned out.
    `move(x, y, z, normal)` may shift each point before thinning. Returns (points, faces)."""
    import bmesh
    import bpy
    from mathutils import Matrix, Vector
    bm = bmesh.new()
    for x, y, z, rx, ry, rz in balls:
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((rx, ry, rz, 1.0)))
    for p, q, r0, r1 in limbs:
        p, q = Vector(p), Vector(q)
        d = q - p
        turn = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r0, radius2=r1, depth=d.length, matrix=Matrix.Translation((p + q) / 2) @ turn)
        for c, r in ((p, r0), (q, r1)):
            bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r, matrix=Matrix.Translation(c))
    mesh = bpy.data.meshes.new("clay")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("clay", mesh)
    bpy.context.scene.collection.objects.link(obj)
    remesh = obj.modifiers.new("r", "REMESH")
    remesh.mode, remesh.voxel_size, remesh.use_smooth_shade = "VOXEL", voxel, True
    smooth = obj.modifiers.new("s", "SMOOTH")
    smooth.factor, smooth.iterations = 0.5, 6

    def baked():
        bpy.context.view_layer.update()
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return bpy.data.meshes.new_from_object(ev)
    m = baked()
    obj.modifiers.clear()
    if move:
        normals = [v.normal.copy() for v in m.vertices]
        for v, n in zip(m.vertices, normals):
            v.co = Vector(move(v.co.x, v.co.y, v.co.z, n))
    obj.data = m
    thin = obj.modifiers.new("d", "DECIMATE")
    thin.ratio = min(1.0, faces / max(1, sum(len(p.vertices) - 2 for p in m.polygons)))
    done = baked()
    out = [tuple(v.co) for v in done.vertices], [tuple(p.vertices) for p in done.polygons]
    bpy.data.objects.remove(obj, do_unlink=True)
    for x in (mesh, m, done):
        bpy.data.meshes.remove(x)
    return out


def _put(s, clay, mat, place):
    points, faces = clay
    base = len(s.verts)
    s.verts += [place(*p) for p in points]
    for f in faces:
        s.wraps[len(s.faces)] = {}
        s.faces.append(tuple(base + i for i in f))
        s.mats.append(mat)


def _place(at, scale=1.0, turn=0.0):
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return lambda x, y, z: (at[0] + scale * (x * c - y * n), at[1] + scale * (x * n + y * c), at[2] + scale * z)


def _seated(h, knees, deep, shoulders, neck, hands=True, folds=1.0, voxel=0.11, faces=9000, hand=1.0, sleeve=0.0):
    """The body of a seated figure facing -y, `h` high up to the neck's top, on z = 0."""
    k, w = knees / 2, shoulders / 2
    kr = h * 0.115
    balls = [(0, 0.06 * h, h * 0.44, w * 0.80, deep * 0.30, h * 0.46), (0, 0.04 * h, h * 0.17, k * 0.66, deep * 0.42, h * 0.17),
             (0, 0.03 * h, h * 0.70, w * 0.86, deep * 0.24, h * 0.17), (0, -deep * 0.27, h * 0.10, k * 0.72, deep * 0.22, h * 0.085)]
    limbs = []
    for d in (-1, 1):
        knee = (d * (k - kr), -deep * 0.22, kr * 1.0)
        limbs += [((d * k * 0.38, deep * 0.12, kr * 1.15), knee, kr * 1.25, kr), (knee, (-d * k * 0.1, -deep * 0.40, kr * 0.95), kr * 0.95, kr * 0.62),
                  ((d * (w - h * 0.105), 0.03 * h, h * 0.755), (d * w * 1.10, -deep * 0.04, h * 0.40), h * 0.115, h * 0.10),
                  ((d * w * 0.35, 0.04 * h, h * 0.86), (d * (w - h * 0.11), 0.03 * h, h * 0.77), h * 0.09, h * 0.10)]
    elbow_r, elbow_l = (-w * 1.10, -deep * 0.04, h * 0.38), (w * 1.10, -deep * 0.04, h * 0.38)
    wrist_r, wrist_l = (-w * 0.90, -deep * 0.40, h * 0.53), (w * 0.86, -deep * 0.38, h * 0.30)
    limbs += [(elbow_r, wrist_r, h * 0.095, h * 0.05), (elbow_l, wrist_l, h * 0.095, h * 0.055),
              (elbow_r, (-w * 1.0, -deep * 0.15, h * 0.2), h * 0.075, h * 0.05), (elbow_l, (w * 1.0, -deep * 0.2, h * 0.17), h * 0.08, h * 0.06),
              ((0, 0.02 * h, h * 0.84), (0, 0.0, h * 1.0), neck * 1.15, neck)]
    if sleeve:  # the sleeves hang full between arm and chest
        for d in (-1, 1):
            limbs += [((d * w * 0.80, 0.02 * h, h * 0.66), (d * w * 0.88, 0.0, h * 0.24), h * 0.13 * sleeve, h * 0.15 * sleeve), ((d * w * 0.95, -deep * 0.02, h * 0.42), (d * w * 0.95, -deep * 0.16, h * 0.17), h * 0.12 * sleeve, h * 0.10 * sleeve)]
    if hands:
        g = h * hand
        x, y, z = wrist_r  # the right hand stands up, its palm to the front
        balls.append((x, y - g * 0.01, z + g * 0.105, g * 0.080, g * 0.034, g * 0.088))
        limbs += [((x + (i - 1.5) * g * 0.040, y - g * 0.012, z + g * 0.15), (x + (i - 1.5) * g * 0.047, y - g * (0.035 + 0.012 * (i in (1, 2))), z + g * (0.295 + 0.022 * (i in (1, 2)))), g * 0.0195, g * 0.0145) for i in range(4)]
        limbs.append(((x + g * 0.07, y - g * 0.012, z + g * 0.08), (x + g * 0.125, y - g * 0.03, z + g * 0.18), g * 0.023, g * 0.016))
        x, y, z = wrist_l  # the left hand lies on the knee, its palm up
        balls.append((x, y - g * 0.07, z + g * 0.0, g * 0.066, g * 0.075, g * 0.028))
        limbs += [((x + (i - 1.5) * g * 0.034, y - g * 0.12, z + g * 0.004), (x + (i - 1.5) * g * 0.038, y - g * 0.225, z + g * 0.012), g * 0.0165, g * 0.012) for i in range(4)]
        limbs.append(((x - g * 0.055, y - g * 0.05, z + g * 0.01), (x - g * 0.10, y - g * 0.12, z + g * 0.03), g * 0.019, g * 0.013))

    def drape(x, y, z, n):
        a = 0.0
        u = abs(x) / w
        neckline = h * (0.52 + 0.36 * u ** 1.6)  # the robe hangs open over the chest
        front = n.y < 0.2 and y < 0.12 * h
        if front and z > neckline and u < 0.75 and z < h * 0.93 and y > -deep * 0.36:
            a = -0.012 * h
        elif z < h * 0.86 and not (hands and ((x < -w * 0.6 and z > h * 0.52 and y < -deep * 0.3) or (x > w * 0.45 and y < -deep * 0.40 and z > h * 0.25))):
            if z < h * 0.26:  # over the legs the folds run round the knees
                g = math.hypot((abs(x) - k * 0.9) * 0.9, (y + deep * 0.05) * 0.8, z * 0.6)
                a = 0.0085 * h * math.sin(g * 34 / h) * min(1, max(0.0, z / (0.06 * h)))
            else:
                g = z - 0.30 * h * (u ** 1.7) + (0.10 * x if y < 0.1 * h else 0)
                a = 0.0075 * h * math.sin(g * 46 / h)
        return x + n.x * a * folds, y + n.y * a * folds, max(0.0, z + n.z * a * folds)
    return _clay(balls, limbs, voxel, faces, drape)


@_g("wood")
def ndj_buddha(s, at, height, knees, deep, shoulders, neck, hands=True, faces=9000, turn=0.0, tilt=0.0, cut=1.0, hand=1.0, sleeve=0.0):
    """The body of a great seated figure from its seat to the top of the neck, robed, the right hand raised with its palm out and the left on
    the knee. Simplified: masses and folds, no copy of the real casting. `tilt` leans it forward (degrees), `cut` leaves only that share of
    the height, with a ragged, melted edge."""
    start = len(s.verts)
    points, skin = _seated(height, knees, deep, shoulders, neck, hands, voxel=height / 105, faces=faces, hand=hand, sleeve=sleeve)
    if cut < 1:
        points = [(x, y, min(z, height * (cut + 0.035 * math.sin(1.7 * x) + 0.03 * math.sin(2.3 * y + 1)))) for x, y, z in points]
    _put(s, (points, skin), "wood", _place((0, 0, 0)))
    _lean(s, start, at, tilt, turn)


def _lean(s, start, at, tilt, turn):
    c, n = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    put = _place(at, 1.0, turn)
    s.verts[start:] = [put(x, y * c - z * n, y * n + z * c) for x, y, z in s.verts[start:]]


@_g("wood")
def ndj_head(s, at, height, width, deep, knob=0.16, curls=9, hair=None, plain=False, faces=6500, turn=0.0, tilt=0.0, mark=None):
    """The head of the great figure: rounded face, long ears, half-closed eyes, the raised crown and rows of snail curls (`curls` rows, 0 for none).
    `at` is the chin's level at the neck's middle, `height` chin to crown. `plain` leaves the features shallow (a head of beaten sheet)."""
    h, w, d = height, width / 2, deep / 2
    f = 0.45 if plain else 1.0
    face = h * (1 - knob)
    balls = [(0, 0, face * 0.52, w, d, face * 0.50), (0, -d * 0.10, face * 0.28, w * 0.88, d * 0.82, face * 0.28), (0, d * 0.05, h * 0.82, w * 0.70, d * 0.72, h * 0.18)]
    for g in (-1, 1):
        balls += [(g * w * 1.0, d * 0.08, face * 0.42, w * 0.13, d * 0.17, face * 0.24), (g * w * 1.0, d * 0.02, face * 0.17, w * 0.11, d * 0.12, face * 0.09),
                  (g * w * 0.42, -d * 0.56, face * 0.28, w * 0.36, d * 0.18 * f, face * 0.17)]
        balls.append((g * w * 0.42, -d * 0.83, face * 0.445, w * 0.27, d * 0.11 * f, face * 0.055))
    limbs = [((0, -d * 0.90, face * 0.50), (0, -d * (0.95 + 0.13 * f), face * 0.335), w * 0.07, w * 0.12), ((-w * 0.1, -d * (0.92 + 0.07 * f), face * 0.335), (w * 0.1, -d * (0.92 + 0.07 * f), face * 0.335), w * 0.075, w * 0.075),
             ((-w * 0.22, -d * 0.875, face * 0.236), (0, -d * 0.935, face * 0.232), w * 0.04, w * 0.055), ((w * 0.22, -d * 0.875, face * 0.236), (0, -d * 0.935, face * 0.232), w * 0.04, w * 0.055),
             ((-w * 0.13, -d * 0.875, face * 0.19), (w * 0.13, -d * 0.875, face * 0.19), w * 0.055, w * 0.055)]
    balls.append((0, -d * 0.60, face * 0.10, w * 0.34, d * 0.22, face * 0.09))
    for g in (-1, 1):  # brows
        pts = [(g * w * (0.10 + 0.62 * t), -d * (0.93 - 0.27 * t ** 2), face * (0.505 + 0.055 * math.sin(math.pi * min(1, t * 1.15)))) for t in (0, 0.33, 0.66, 1.0)]
        limbs += [(p, q, w * 0.035 * f, w * 0.03 * f) for p, q in zip(pts, pts[1:])]
    line = face * 0.63

    def cut(x, y, z, n):
        a = 0.0
        if y < 0 and abs(abs(x) - w * 0.42) < w * 0.25 and abs(z - face * (0.437 - 0.010 * math.cos((abs(x) / w - 0.42) * 7))) < face * 0.009:
            a = -0.014 * h * f  # the slit between the lids
        return x + n.x * a, y + n.y * a, z
    start = len(s.verts)
    _put(s, _clay(balls, limbs, h / 115, faces, cut), "wood", _place((0, 0, 0)))
    if curls:
        tone = hair or "wood"
        rows = curls
        for i in range(rows):
            for part in ("skull", "crown"):
                e = (i + 0.35) / rows
                if part == "skull":
                    z = line + (face * 1.02 - line) * e * 0.99
                    q = math.sqrt(max(0.0, 1 - ((z - face * 0.52) / (face * 0.50)) ** 2)) if z < face * 1.018 else 0
                    rx, ry, y0 = w * q, d * q, 0
                    if z > h * 0.72 and rx < w * 0.66:
                        continue
                else:
                    if i > rows * 0.6:
                        continue
                    z = h * 0.85 + h * 0.15 * (i / (rows * 0.6))
                    q = math.sqrt(max(0.0, 1 - ((z - h * 0.82) / (h * 0.18)) ** 2))
                    rx, ry, y0 = w * 0.70 * q, d * 0.72 * q, d * 0.05
                size = (face - line) * 1.25 / rows * 0.62
                n = max(1, int(TAU * math.sqrt((rx * rx + ry * ry) / 2) / (size * 1.9)))
                for j in range(n):
                    a = TAU * (j + 0.5 * (i % 2)) / n
                    x, y = rx * math.cos(a), y0 + ry * math.sin(a)
                    nv = (math.cos(a) * q, math.sin(a) * q, max(0.2, math.sqrt(max(0, 1 - q * q))))
                    _bud(s, (x, y, z), nv, size, tone)
        for side in (1,):  # the sides and back of the skull below the hairline's level
            for i in range(1, 7):
                z = line - i * (face * 0.075)
                q = math.sqrt(max(0.0, 1 - ((z - face * 0.52) / (face * 0.50)) ** 2))
                size = (face - line) * 1.25 / rows * 0.62
                n = max(1, int(TAU * w * q / (size * 1.9)))
                for j in range(n):
                    a = TAU * (j + 0.5 * (i % 2)) / n
                    if math.sin(a) > 0.28:
                        _bud(s, (w * q * math.cos(a), d * q * math.sin(a), z), (math.cos(a), math.sin(a), 0.0), size, tone)
    if mark:
        _bud(s, (0, -d * 0.985, face * 0.565), (0, -1, 0), w * 0.055, mark)
    _lean(s, start, at, tilt, turn)


def _bud(s, p, n, r, mat):
    """A small dome on a surface: a snail curl, a stud."""
    d = math.sqrt(sum(v * v for v in n)) or 1
    n = [v / d for v in n]
    side = (n[1], -n[0], 0.0) if abs(n[2]) < 0.9 else (0.0, n[2], -n[1])
    d = math.sqrt(sum(v * v for v in side))
    u = [v / d for v in side]
    w = (n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0])
    base = len(s.verts)
    for k in range(6):
        a = TAU * k / 6
        s.verts.append(tuple(p[i] + r * (math.cos(a) * u[i] + math.sin(a) * w[i]) - 0.2 * r * n[i] for i in range(3)))
    s.verts.append(tuple(p[i] + 0.85 * r * n[i] for i in range(3)))
    for k in range(6):
        s.wraps[len(s.faces)] = {}
        s.faces.append((base + k, base + (k + 1) % 6, base + 6))
        s.mats.append(mat)


@_g("wood")
def ndj_lotus(s, at, r, z0, z1, petals=28, sx=1.0, sy=1.0, drum=None, inner=0.86, small=True, down=True):
    """A lotus seat: a round top over two rows of upturned petals, and a ring of downturned ones at its foot. `sx`, `sy` make it oval."""
    start, h = len(s.verts), z1 - z0
    _post(s, 0, 0, [(r * 0.90, z1 - 0.10 * h), (r * inner, z1)], "wood", 40, cap=True)
    _post(s, 0, 0, [(r * 0.74, z0), (r * 0.70, z0 + h * 0.22), (r * 0.80, z0 + h * 0.5), (r * 0.90, z1 - 0.10 * h)], "wood", 40)

    def petal(a, wide, line):
        """`line`: (out, up, share of the width) from the root to the tip."""
        rows = []
        for out, up, share in line:
            half = wide * share / 2
            rows.append([((out - 0.10 * r * share * (1 - v * v) * -0.35) * math.cos(a + v * half / r), (out - 0.10 * r * share * (1 - v * v) * -0.35) * math.sin(a + v * half / r), up) for v in (-1, -0.5, 0, 0.5, 1)])
        _mesh(s, rows, "wood")
    wide = TAU * r / petals
    for k in range(petals):
        a = TAU * (k + 0.5) / petals
        petal(a, wide * 1.02, [(r * 0.76, z0 + h * 0.36, 0.7), (r * 0.93, z0 + h * 0.46, 0.96), (r * 1.0, z0 + h * 0.68, 1.0), (r * 1.0, z0 + h * 0.86, 0.72), (r * 0.985, z0 + h * 0.985, 0.06)])
        if small:
            a = TAU * k / petals
            petal(a, wide * 0.9, [(r * 0.90, z0 + h * 0.5, 0.8), (r * 0.955, z0 + h * 0.75, 0.9), (r * 0.955, z0 + h * 0.92, 0.55), (r * 0.94, z0 + h * 1.0, 0.05)])
        if down:
            a = TAU * (k + 0.5) / petals
            petal(a, wide * 1.0, [(r * 0.72, z0 + h * 0.30, 0.7), (r * 0.90, z0 + h * 0.25, 0.98), (r * 1.0, z0 + h * 0.12, 0.7), (r * 1.03, z0 + 0.01, 0.05)])
    s.verts[start:] = [(at[0] + x * sx, at[1] + y * sy, z) for x, y, z in s.verts[start:]]


@_g("base")
def ndj_dais(s, at, r, z0, z1, sides=8, sx=1.0, sy=1.0, lip=0.15, cap=0.3, turn=0.5):
    """A many-sided or round stone dais with a projecting top slab."""
    pts = [(at[0] + r * sx * math.cos(TAU * (k + turn) / sides), at[1] + r * sy * math.sin(TAU * (k + turn) / sides)) for k in range(sides)]
    g = 1 + lip / r
    big = [(at[0] + (x - at[0]) * g, at[1] + (y - at[1]) * g) for x, y in pts]
    rows = [[(x, y, z0) for x, y in pts], [(x, y, z1 - cap) for x, y in pts], [(x, y, z1 - cap) for x, y in big], [(x, y, z1) for x, y in big]]
    _mesh(s, rows, "base", smooth=sides > 12, wrap=True)
    _face(s, rows[-1], "base")


@_g("wall")
def ndj_altar(s, x0, y0, x1, y1, z0, z1, frame="#2c2a28", field="#4f7a62", top="#7a3f34", bay=3.6):
    """The square platform round the lotus seat: white panels with cusped colored fields between thin dark frames, a timber floor on top."""
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    _face(s, [(x0 - 0.12, y0 - 0.12, z1), (x1 + 0.12, y0 - 0.12, z1), (x1 + 0.12, y1 + 0.12, z1), (x0 - 0.12, y1 + 0.12, z1)], top)
    for k in range(4):
        a, b = c[k], c[(k + 1) % 4]
        length, start = math.dist(a, b), len(s.verts)
        _face(s, [(0, 0, z0), (length, 0, z0), (length, 0, z1 - 0.2), (0, 0, z1 - 0.2)], "wall")
        _box(s, -0.12, -0.12, z1 - 0.22, length + 0.12, 0.0, z1, frame, "nt")
        _box(s, -0.06, -0.06, z0 - 0.03, length + 0.06, 0.0, z0 + 0.16, frame, "nb")
        n = max(1, round(length / bay))
        for i in range(n + 1):
            x = length * i / n
            _box(s, x - 0.09, -0.07, z0 + 0.16, x + 0.09, 0.0, z1 - 0.22, frame, "nbt")
        for i in range(n):
            m, w, h, zc = length * (i + 0.5) / n, length / n * 0.38, (z1 - z0) * 0.27, (z0 + z1) / 2 - 0.02
            pts = [(m + w * u, zc + h * v) for u, v in ((1, 0), (0.93, 0.32), (0.80, 0.40), (0.80, 0.72), (0.58, 0.80), (0.3, 0.92), (0, 1.0))]
            pts += [(2 * m - x, z) for x, z in pts[-2::-1]]
            pts += [(x, 2 * zc - z) for x, z in pts[-2:0:-1]]
            _face(s, [(x, -0.012, z) for x, z in pts], field)
        _run(s, start, a, b)


@_g("wood")
def ndj_halo(s, at, w, h, t=0.4, figures=0, size=1.2, disc=0.30, disc_z=0.55, tilt=0.0, foot=0.42, posts=None, ground=None, rays=0, turn=0.0, double=None):
    """A leaf-shaped halo standing behind a figure: a thick rim, an inner ring round the head and one round the body, `figures` small seated
    figures along the rim, posts behind it. `at` is the middle of its foot; `disc` the head ring's radius as a share of `w`."""
    start = len(s.verts)

    def leaf(g, n=40):
        out = []
        for i in range(n):
            a = -math.pi / 2 + TAU * (i + 0.5) / n
            x, z = math.cos(a), math.sin(a)
            r = 1.0 if z < 0 else 1.0
            half = w / 2 * (abs(x) ** 0.92) * (1 - 0.10 * max(0, z))
            up = 0.5 + 0.5 * z if z > 0 else 0.5 + 0.5 * z
            zz = h * up ** (1.0 if z > 0 else 1.0)
            if z < 0:
                half = max(half, w / 2 * foot)
            out.append((math.copysign(half, x) * g, h * 0.5 + (zz - h * 0.5) * g))
        return out
    if double:  # two plain round halos: [radius, height of the middle] of the head's and the body's
        for q, (rad, cz) in enumerate(double):
            y = 0.0 - 0.35 * (1 - q)
            rows = [[(k_ * rad * math.cos(TAU * k / 48), y + v, cz + k_ * rad * math.sin(TAU * k / 48)) for k in range(48)] for k_, v in ((0.80, -0.10), (0.84, -0.30), (0.97, -0.30), (1.0, -0.16), (1.0, 0.0))]
            _mesh(s, rows, "wood", wrap=True, smooth=False)
            _face(s, rows[0], ground or "wood")
            _face(s, rows[-1][::-1], "wood")
            for k in range(36):  # the beaded rim
                a = TAU * k / 36
                _bud(s, (0.905 * rad * math.cos(a), y - 0.30, cz + 0.905 * rad * math.sin(a)), (0, -1, 0), 0.035 * rad, "wood")
        for x, d, top in (posts or ()):
            _box(s, x - 0.22, 0.02, -0.5, x + 0.22, 0.37, top, "#5b4a3c", "b")
        _lean(s, start, at, tilt, turn)
        return
    rim, body = leaf(1.0), leaf(0.80)
    _face(s, [(x, 0.0, z) for x, z in body], ground or "wood")
    rows = [[(x, 0.0, z) for x, z in body], [(x, -t * 0.55, z) for x, z in body], [(x * 0.98, -t, z) for x, z in leaf(0.86)], [(x, -t * 0.4, z) for x, z in rim], [(x, t * 0.3, z) for x, z in rim]]
    _mesh(s, rows, "wood", wrap=True, smooth=False)
    _face(s, [(x, t * 0.3, z) for x, z in rim][::-1], "wood")
    cz = h * disc_z
    for r0, r1, z in ((disc * w * 0.80, disc * w, cz), (disc * w * 1.13, disc * w * 1.28, h * 0.30)):
        rows = [[(r * math.cos(TAU * k / 32), y, z + r * math.sin(TAU * k / 32)) for k in range(32)] for r, y in ((r0, -0.03), (r0, -t * 0.6), (r1, -t * 0.6), (r1, -0.03))]
        _mesh(s, rows, "wood", wrap=True, smooth=False)
    for k in range(rays):
        a = TAU * k / rays
        for v in (-0.045, 0.0, 0.045):  # rays stand in bundles of three
            b = a + v
            c, n = math.cos(b), math.sin(b)
            hx, hz = w / 2 * 1.02, h / 2 * 1.02
            q = 1 / math.sqrt((c / hx) ** 2 + (n / hz) ** 2) * (1.0 if v else 1.04)
            g, e = disc * w * 1.05, 0.07
            zz = h * 0.5
            for y in (-t - 0.12,):
                _box_ray(s, (g * c, y, zz + g * n), (q * c, y, zz + q * n), e, "wood")
    if figures:
        edge = leaf(0.93, 200)
        good = sorted((p for p in edge if p[1] > h * 0.16), key=lambda p: math.atan2(p[1] - h * 0.3, p[0]))
        run = [0.0]
        for p, q in zip(good, good[1:]):
            run.append(run[-1] + math.dist(p, q))
        for i in range(figures):
            want = run[-1] * i / (figures - 1)
            k = min(range(len(run)), key=lambda j: abs(run[j] - want))
            _mini(s, good[k][0], -t * 0.72, good[k][1] - size * 0.5, size)
    for x, d, top in (posts or ()):
        _box(s, x - 0.22, t * 0.3 + 0.01, -0.5, x + 0.22, t * 0.3 + 0.36, top, "#5b4a3c", "b")
    _lean(s, start, at, tilt, turn)


def _box_ray(s, p, q, e, mat):
    """A flat gilded rod in a plane y = constant, seen from the front."""
    d = math.hypot(q[0] - p[0], q[2] - p[2])
    n = (-(q[2] - p[2]) / d * e, (q[0] - p[0]) / d * e)
    a = [(p[0] - n[0], p[1] + e, p[2] - n[1]), (p[0], p[1] - e, p[2]), (p[0] + n[0], p[1] + e, p[2] + n[1])]
    b = [(q[0] - n[0], q[1] + e, q[2] - n[1]), (q[0], q[1] - e, q[2]), (q[0] + n[0], q[1] + e, q[2] + n[1])]
    _mesh(s, [a, b], mat, smooth=False)


def _mini(s, x, y, z, h, mat="wood"):
    """A tiny seated figure, facing -y: knees, trunk, head, halo."""
    def egg(cx, cy, cz, rx, ry, rz, n=8, m=4):
        rows = [[(cx + rx * math.sin(math.pi * i / m) * math.cos(TAU * k / n), cy + ry * math.sin(math.pi * i / m) * math.sin(TAU * k / n), cz - rz * math.cos(math.pi * i / m)) for k in range(n)] for i in range(m + 1)]
        _mesh(s, rows, mat, wrap=True)
    egg(x, y - 0.10 * h, z + 0.12 * h, 0.40 * h, 0.22 * h, 0.13 * h)
    egg(x, y, z + 0.42 * h, 0.23 * h, 0.14 * h, 0.33 * h)
    egg(x, y - 0.03 * h, z + 0.86 * h, 0.115 * h, 0.12 * h, 0.16 * h)
    pts = [(x + 0.30 * h * math.cos(TAU * k / 16), y + 0.12 * h, z + 0.84 * h + 0.30 * h * math.sin(TAU * k / 16)) for k in range(16)]
    _face(s, pts, mat)


@_g("wood")
def ndj_attendant(s, at, height, turn=0.0, faces=3500, crown="#c9a24a", hair="#2c2a28", halo=1.0, mirror=False):
    """A seated bodhisattva beside the great figure: robed body, crowned head, a round halo. A plain stand-in for the real carving."""
    h = height
    start = len(s.verts)
    body = h * 0.70
    _put(s, _seated(body, h * 0.86, h * 0.60, h * 0.50, h * 0.055, voxel=h / 80, faces=faces), "wood", _place((0, 0, 0)))
    head = _clay([(0, 0, 0.52, 0.36, 0.38, 0.5), (0, 0.05, 1.02, 0.24, 0.26, 0.26), (-0.36, 0.05, 0.42, 0.05, 0.08, 0.2), (0.36, 0.05, 0.42, 0.05, 0.08, 0.2)],
                 [((0, -0.35, 0.52), (0, -0.42, 0.36), 0.035, 0.055), ((-0.08, -0.36, 0.22), (0.08, -0.36, 0.22), 0.03, 0.03)], 0.035, 900)
    _put(s, head, "wood", _place((0, -0.01 * h, body * 0.985), h * 0.235))
    ring = [[(h * r * math.cos(TAU * k / 16), -0.01 * h + h * r * 1.05 * math.sin(TAU * k / 16), body + h * z) for k in range(16)] for r, z in ((0.092, 0.15), (0.104, 0.18), (0.108, 0.235 ))]
    _mesh(s, ring, crown, wrap=True)
    _face(s, [(-0.075 * h, -0.115 * h, body + 0.17 * h), (0.075 * h, -0.115 * h, body + 0.17 * h), (0.055 * h, -0.115 * h, body + 0.29 * h), (0, -0.115 * h, body + 0.34 * h), (-0.055 * h, -0.115 * h, body + 0.29 * h)], crown)
    if halo:
        for r0, r1 in ((0.0, 0.05), (0.19, 0.235)):
            rows = [[(halo * h * r * math.cos(TAU * k / 28), 0.17 * h + y, body + 0.13 * h + halo * h * r * math.sin(TAU * k / 28)) for k in range(28)] for r, y in ((r0, 0.0), (r0, -0.03 * h), (r1, -0.03 * h), (r1, 0.0))]
            _mesh(s, rows, crown, wrap=True, smooth=False)
        for k in range(16):
            a = TAU * k / 16
            c, n = math.cos(a) * halo * h, math.sin(a) * halo * h
            z = body + 0.13 * h
            _face(s, [(0.045 * c - 0.006 * n, 0.16 * h, z + 0.045 * n + 0.006 * c), (0.045 * c + 0.006 * n, 0.16 * h, z + 0.045 * n - 0.006 * c), (0.195 * c + 0.006 * n, 0.16 * h, z + 0.195 * n - 0.006 * c), (0.195 * c - 0.006 * n, 0.16 * h, z + 0.195 * n + 0.006 * c)], crown)
        _box(s, -0.02 * h, 0.17 * h, 0.0, 0.02 * h, 0.20 * h, body + 0.13 * h, crown, "b")
    if mirror:
        s.verts[start:] = [(-x, y, z) for x, y, z in s.verts[start:]]
    _lean(s, start, at, 0.0, turn)


@_g("wood")
def ndj_guardian(s, at, height, turn=0.0, faces=3500, mirror=False, rock="#5d5a55", spear=True, helmet=True):
    """A standing armored guardian on a rock: a plain stand-in for the real carving."""
    h = height
    start = len(s.verts)
    balls = [(0, 0, 0.60, 0.125, 0.09, 0.13), (0, 0, 0.46, 0.115, 0.09, 0.07), (0, 0.01, 0.72, 0.15, 0.085, 0.07), (0, -0.01, 0.885, 0.052, 0.06, 0.07), (0, 0.015, 0.38, 0.155, 0.12, 0.11), (0, 0.03, 0.29, 0.15, 0.10, 0.09), (-0.16, 0.0, 0.765, 0.065, 0.065, 0.045), (0.16, 0.0, 0.765, 0.065, 0.065, 0.045), (0, -0.07, 0.885, 0.014, 0.014, 0.022)]
    limbs = [((-0.07, 0, 0.42), (-0.095, -0.02, 0.22), 0.065, 0.05), ((-0.095, -0.02, 0.22), (-0.10, 0.0, 0.06), 0.052, 0.04), ((-0.10, 0, 0.055), (-0.11, -0.07, 0.045), 0.032, 0.028),
             ((0.07, 0, 0.42), (0.10, -0.045, 0.23), 0.065, 0.05), ((0.10, -0.045, 0.23), (0.09, 0.0, 0.07), 0.052, 0.04), ((0.09, 0, 0.055), (0.11, -0.07, 0.045), 0.032, 0.028),
             ((-0.15, 0, 0.75), (-0.235, -0.02, 0.62), 0.052, 0.042), ((-0.235, -0.02, 0.62), (-0.215, -0.13, 0.72), 0.04, 0.03), ((0.15, 0, 0.75), (0.225, 0.01, 0.60), 0.052, 0.042),
             ((0.225, 0.01, 0.60), (0.16, -0.11, 0.545), 0.04, 0.03), ((0, 0, 0.78), (0, 0, 0.85), 0.05, 0.042), ((-0.235, 0.03, 0.62), (-0.25, 0.06, 0.40), 0.03, 0.015), ((0.225, 0.04, 0.60), (0.25, 0.07, 0.38), 0.03, 0.015)]
    if helmet:
        balls.append((0, 0.005, 0.93, 0.06, 0.066, 0.045))
        limbs.append(((0, 0, 0.96), (0, 0, 0.995), 0.02, 0.006))

    def plates(x, y, z, n):
        a = 0.004 * math.sin(z * 150) if 0.33 < z < 0.70 and abs(x) < 0.16 else 0
        return x + n.x * a, y + n.y * a, z
    _put(s, _clay(balls, limbs, 0.012, faces, plates), "wood", _place((0, 0, 0), h))
    if spear:
        s.rod((-0.215 * h, -0.135 * h, 0.04 * h), (-0.215 * h, -0.135 * h, 1.08 * h), 0.009 * h, "wood", 6)
        s.lathe(-0.215 * h, -0.135 * h, [(0.009 * h, 0), (0.024 * h, 0.03 * h), (0.001, 0.12 * h)], "wood", 6, 1.07 * h)
    k = 9
    rows = [[(r * h * (1 + 0.12 * math.sin(3 * i + j)) * math.cos(TAU * i / k), r * h * 0.8 * (1 + 0.1 * math.cos(2 * i + j)) * math.sin(TAU * i / k), z * h) for i in range(k)] for j, (r, z) in enumerate(((0.25, -0.02), (0.23, 0.02), (0.19, 0.035)))]
    _mesh(s, rows, rock, wrap=True, smooth=False)
    _face(s, rows[-1], rock)
    if mirror:
        s.verts[start:] = [(-x, y, z) for x, y, z in s.verts[start:]]
    _lean(s, start, at, 0.0, turn)


# ------------------------------------------------------------------------------------------------------------- makeshift and burned

@_g("wood")
def ndj_shelter(s, x0, y0, x1, y1, z0, eave, ridge, post=0.3, nx=4, ny=3, over=0.8, boards=(), roof="#6f6a62", along="x", t=0.1, gables=True):
    """A plain makeshift roof on posts: two slopes of boards, cross ties. `boards` names the sides (S E N W) closed with planks, each as
    [side, foot, top]. `eave` and `ridge` are heights over z0."""
    first = len(s.verts)
    X, Y = (x1 - x0, y1 - y0) if along == "x" else (y1 - y0, x1 - x0)
    for i in range(nx + 1):
        for j in range(ny + 1):
            if 0 < i < nx and 0 < j < ny:
                continue
            x, y = X * i / nx, Y * j / ny
            top = eave + (ridge - eave) * (1 - abs(2 * y / Y - 1))
            _box(s, x - post / 2, y - post / 2, 0, x + post / 2, y + post / 2, top, "wood", "bt")
    for i in range(nx + 1):
        x = X * i / nx
        _box(s, x - post * 0.35, 0, eave - 0.35, x + post * 0.35, Y, eave - 0.05, "wood", "sn")
    for y in (0, Y):
        _box(s, 0, y - post * 0.4, eave - 0.3, X, y + post * 0.4, eave, "wood", "we")
    slope = (ridge - eave) / (Y / 2)
    for d in (0, 1):
        a, b = (-over, Y / 2) if not d else (Y + over, Y / 2)
        za, zb = eave - over * slope + 0.05, ridge + 0.05
        lo = [(-over, a, za), (X + over, a, za), (X + over, b, zb), (-over, b, zb)]
        s.solid(lo, [(x, y, z + t) for x, y, z in lo], "+" + roof)
    s.box(-over - 0.05, Y / 2 - 0.25, ridge + t - 0.02, X + over + 0.05, Y / 2 + 0.25, ridge + t + 0.2, "+" + roof)
    if gables:
        for x in (0.0, X):
            _face(s, [(x, 0, eave - 0.3), (x, Y, eave - 0.3), (x, Y, eave + 0.03), (x, Y / 2, ridge + 0.03), (x, 0, eave + 0.03)], "wood")
    for side, lo, hi in boards:
        a, b = {"S": ((0, 0), (X, 0)), "N": ((X, Y), (0, Y)), "E": ((X, 0), (X, Y)), "W": ((0, Y), (0, 0))}[side]
        k = len(s.verts)
        _box(s, 0, -0.04, lo, math.dist(a, b), 0.04, hi, "wood", "we")
        _run(s, k, a, b)
    if along == "x":
        s.verts[first:] = [(x0 + x, y0 + y, z0 + z) for x, y, z in s.verts[first:]]
    else:
        s.verts[first:] = [(x1 - y, y0 + x, z0 + z) for x, y, z in s.verts[first:]]


@_g("wood")
def ndj_debris(s, x0, y0, x1, y1, z, beams=20, ash="#3c3835", seed=1, length=6.0, keep=()):
    """A burned site: charred timbers lying about and low heaps. `keep` lists [x, y, r] circles to leave clear."""
    def rnd(k):
        v = math.sin(k * 127.1 + seed * 311.7) * 43758.5453
        return v - math.floor(v)
    n = 0
    for k in range(beams * 6):
        if n >= beams:
            break
        x, y = x0 + (x1 - x0) * rnd(5 * k), y0 + (y1 - y0) * rnd(5 * k + 1)
        if any(math.hypot(x - a, y - b) < r + length / 2 for a, b, r in keep):
            continue
        a, l = math.pi * rnd(5 * k + 2), length * (0.35 + 0.65 * rnd(5 * k + 3))
        w = 0.25 + 0.3 * rnd(5 * k + 4)
        dx, dy = math.cos(a) * l / 2, math.sin(a) * l / 2
        if not (x0 < x - abs(dx) and x + abs(dx) < x1 and y0 < y - abs(dy) and y + abs(dy) < y1):
            continue
        lift = 0.02 + 0.012 * n
        _beam(s, (x - dx, y - dy, z + lift - 0.06), (x + dx, y + dy, z + lift + 0.5 * rnd(5 * k + 7)), w, w * 0.9, "wood")
        n += 1
        if n % 3 == 0:
            r = 0.8 + rnd(k) * 1.4
            rows = [[(x + q * r * (1 + 0.15 * math.sin(4 * i + k)) * math.cos(TAU * i / 10), y + q * r * math.sin(TAU * i / 10), z + v) for i in range(10)] for q, v in ((1.0, -0.03), (0.6, 0.22), (0.12, 0.35))]
            _mesh(s, rows, ash, wrap=True)
            _face(s, rows[-1], ash)


@_g("wood")
def ndj_cover(s, x, w, y0, y1, z, rise, t):
    """A plain pointed roof of two board slopes over a middle line, with a closed front triangle set back."""
    for d in (-1, 1):
        lo = [(x + d * w, y0, z), (x, y0, z + rise), (x, y1, z + rise), (x + d * w, y1, z)]
        s.solid(lo if d < 0 else lo[::-1], [(a, b, c + t) for a, b, c in (lo if d < 0 else lo[::-1])], "wood")
    s.box(x - 0.2, y0 - 0.02, z + rise + t * 0.6, x + 0.2, y1, z + rise + t + 0.16, "wood")
