"""The Parthenon, Athens (athens-parthenon): this building's own generators.

Everything is drawn in the model's own frame (meters, z up). A straight run goes from `a` to `b` with its outside on
the right-hand side; along the run u is the distance from `a`, y = 0 the outer face, +y goes into the building and -y
sticks out of it. Runs that turn a corner are mitered, so two of them meet in one plane and never share a face.
Every stretch, column and wall can be a part of its own, with its own years: the 1687 explosion took only some of them.
Marble is always "wall" (the part's cited finish and color); "+#rrggbb" is the same marble in another tone.
"""
import math

from ..generators import arc, generator

B = "athens-parthenon"
NEW = "+#d6cfc6"  # freshly cut Pentelic marble in repairs


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


def _run(s, start, a, b):
    """What was drawn since `start` along u (outside at y = 0, facing -y) goes to the line from a to b."""
    length = math.dist(a, b)
    c, n = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    s.verts[start:] = [(a[0] + x * c - y * n, a[1] + x * n + y * c, z) for x, y, z in s.verts[start:]]


def _rand(*key):
    """The same key always gives the same number from 0 to 1."""
    n = math.sin(sum(k * w for k, w in zip(key, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453
    return n - math.floor(n)


def _mbox(s, u0, u1, y0, y1, z0, z1, mat="wall", m0=0, m1=0):
    """A box along a run; with m0 or m1 = 1 that end is cut at 45 degrees for an outside corner."""
    ring = [(u0 + m0 * y0, y0), (u1 - m1 * y0, y0), (u1 - m1 * y1, y1), (u0 + m0 * y1, y1)]
    s.solid([(u, y, z0) for u, y in ring], [(u, y, z1) for u, y in ring], mat)


def _quad(s, pts, mat):
    i = len(s.verts)
    s.verts += [tuple(p) for p in pts]
    s.faces.append(tuple(range(i, i + len(pts))))
    s.mats.append(mat)


def _limb(s, p, q, r0, r1, mat, sides=5, belly=1.15):
    """A soft tapered roll from p to q, for arms, legs, bodies and folds of stand-in sculpture."""
    d = [q[k] - p[k] for k in range(3)]
    n = math.sqrt(sum(c * c for c in d)) or 1
    d = [c / n for c in d]
    h = (0, 0, 1) if abs(d[2]) < 0.8 else (1, 0, 0)
    e = [d[1] * h[2] - d[2] * h[1], d[2] * h[0] - d[0] * h[2], d[0] * h[1] - d[1] * h[0]]
    m = math.sqrt(sum(c * c for c in e))
    e = [c / m for c in e]
    f = [d[1] * e[2] - d[2] * e[1], d[2] * e[0] - d[0] * e[2], d[0] * e[1] - d[1] * e[0]]
    start = len(s.verts)
    mid = (0.5, (r0 + r1) / 2 * belly)
    rows = ((0, r0 * 0.7), mid, (1, r1 * 0.7)) if sides < 5 else ((0, r0 * 0.55), (0.12, r0), mid, (0.88, r1), (1, r1 * 0.55))
    for t, r in rows:
        for i in range(sides):
            a = 2 * math.pi * i / sides
            s.verts.append(tuple(p[k] + (q[k] - p[k]) * t + r * (math.cos(a) * e[k] + math.sin(a) * f[k]) for k in range(3)))
    faces = [(start + k * sides + i, start + k * sides + (i + 1) % sides, start + (k + 1) * sides + (i + 1) % sides, start + (k + 1) * sides + i)
             for k in range(len(rows) - 1) for i in range(sides)]
    faces += [tuple(start + i for i in range(sides))[::-1], tuple(start + (len(rows) - 1) * sides + i for i in range(sides))]
    for face in faces:  # every point is shared by its faces, texture included: a third of the size
        s.wraps[len(s.faces)] = {i: (s.verts[i][0] + s.verts[i][1], s.verts[i][2]) for i in face}
        s.faces.append(face)
        s.mats.append(mat)


def _person(s, u, y, z, h, mat, lean=0.0, seated=False, lying=0, sides=5, robe=False):
    """A plain stand-in for a carved figure `h` meters tall: no attempt at who it is. `lying` is -1 or 1: feet to that side."""
    k = h / 1.8
    if lying:
        d = lying
        _limb(s, (u, y, z + 0.32 * k), (u - d * 0.5 * k, y, z + 0.75 * k), 0.17 * k, 0.21 * k, mat, sides)      # trunk, propped up
        _limb(s, (u - d * 0.56 * k, y, z + 0.92 * k), (u - d * 0.6 * k, y, z + 1.14 * k), 0.09 * k, 0.1 * k, mat, sides)
        _limb(s, (u, y, z + 0.28 * k), (u + d * 0.55 * k, y - 0.08 * k, z + 0.5 * k), 0.15 * k, 0.1 * k, mat, sides)
        _limb(s, (u + d * 0.55 * k, y - 0.08 * k, z + 0.5 * k), (u + d * 0.95 * k, y - 0.08 * k, z + 0.1 * k), 0.1 * k, 0.06 * k, mat, sides)
        _limb(s, (u, y + 0.05 * k, z + 0.18 * k), (u + d * 1.1 * k, y + 0.05 * k, z + 0.1 * k), 0.15 * k, 0.07 * k, mat, sides)
        _limb(s, (u - d * 0.45 * k, y, z + 0.75 * k), (u - d * 0.75 * k, y - 0.05 * k, z + 0.05 * k), 0.08 * k, 0.06 * k, mat, sides)
        return
    hip = z + (0.55 if seated else 0.92) * k
    top = u + lean * 0.4 * k
    _limb(s, (u, y, hip - 0.12 * k), (top, y, hip + 0.52 * k), 0.15 * k, 0.19 * k, mat, sides, 0.9)
    _limb(s, (top - 0.27 * k, y, hip + 0.47 * k), (top + 0.27 * k, y, hip + 0.47 * k), 0.09 * k, 0.09 * k, mat, sides, 1.3)
    _limb(s, (top + lean * 0.05 * k, y, hip + 0.5 * k), (top + lean * 0.1 * k, y, hip + 0.86 * k), 0.07 * k, 0.09 * k, mat, sides, 1.35)
    side = 1 if lean >= 0 else -1
    if robe:  # one long garment with a few folds
        n, start = 10, len(s.verts)
        for q, h in ((0.17, 0.12), (0.2, -0.3), (0.27, -0.91)):
            for i in range(n):
                w = q * k * (1 if i % 2 else 0.86)
                s.verts.append((u + w * math.cos(2 * math.pi * i / n), y + 0.75 * w * math.sin(2 * math.pi * i / n), hip + h * k))
        for r in range(2):
            for i in range(n):
                s.faces.append((start + r * n + i, start + r * n + (i + 1) % n, start + (r + 1) * n + (i + 1) % n, start + (r + 1) * n + i))
                s.mats.append(mat)
        s.faces += [tuple(start + i for i in range(n)), tuple(start + 2 * n + i for i in range(n))[::-1]]
        s.mats += [mat, mat]
    for d, t in ((-1, 0.07), (1, -0.07)):
        if seated:
            knee = (u + 0.42 * k * side, y + t * k, hip + 0.02 * k)
            _limb(s, (u, y + t * k, hip), knee, 0.13 * k, 0.1 * k, mat, sides, 1.0)
            _limb(s, knee, (knee[0] - 0.05 * side * k, knee[1], z), 0.1 * k, 0.07 * k, mat, sides, 1.0)
        elif not robe:
            foot = (u + (d * 0.24 - lean * 0.35) * k, y + t * k, z)
            _limb(s, (u + d * 0.05 * k, y + t * k, hip), foot, 0.12 * k, 0.055 * k, mat, sides, 1.0)
        a = _rand(u, z, d)
        _limb(s, (top + d * 0.25 * k, y, hip + 0.46 * k), (top + d * (0.36 + 0.2 * a) * k, y - 0.08 * k, hip + (0.05 + 0.7 * a) * k), 0.07 * k, 0.045 * k, mat, sides, 1.0)
    if seated:  # the rock or chair
        s.box(u - 0.2 * k, y - 0.17 * k, z, u + 0.2 * k, y + 0.17 * k, hip - 0.1 * k, mat)


def _horse(s, u, y, z, h, d, mat, sides=5, rear=0.25):
    """A stand-in horse or centaur body, `h` to its head, facing u direction d (1 or -1)."""
    k = h / 1.8
    _limb(s, (u - d * 0.45 * k, y, z + 0.85 * k), (u + d * 0.4 * k, y, z + (0.95 + rear) * k), 0.23 * k, 0.22 * k, mat, sides)
    _limb(s, (u + d * 0.4 * k, y, z + (1.0 + rear) * k), (u + d * 0.68 * k, y, z + (1.4 + rear) * k), 0.17 * k, 0.1 * k, mat, sides)
    _limb(s, (u + d * 0.66 * k, y, z + (1.42 + rear) * k), (u + d * 0.95 * k, y, z + (1.2 + rear) * k), 0.1 * k, 0.06 * k, mat, sides)
    for x, f, up in ((-0.42, -0.5, 0), (-0.38, -0.25, 0), (0.38, 0.7, rear + 0.2), (0.36, 0.5, rear)):
        _limb(s, (u + d * x * k, y, z + 0.8 * k), (u + d * f * k, y, z + up * k), 0.1 * k, 0.05 * k, mat, sides)


def _round(s, x, y, profile, mat, sides, z):
    """Like Shape.lathe, but shaded smooth all over and closed only at the foot: its points are shared, a third of the size."""
    start, u = len(s.verts), 2 * math.pi * max(r for r, _ in profile) / sides
    for r, h in profile:
        s.verts += [(x + r * math.cos(2 * math.pi * i / sides), y + r * math.sin(2 * math.pi * i / sides), z + h) for i in range(sides)]
    for k in range(len(profile) - 1):
        for i in range(sides):
            a, b = start + k * sides + i, start + k * sides + (i + 1) % sides
            s.wraps[len(s.faces)] = {a: (i * u, profile[k][1]), b: ((i + 1) * u, profile[k][1]), b + sides: ((i + 1) * u, profile[k + 1][1]), a + sides: (i * u, profile[k + 1][1])}
            s.faces.append((a, b, b + sides, a + sides))
            s.mats.append(mat)
    s.faces.append(tuple(start + i for i in range(sides))[::-1])
    s.mats.append(mat)


# ---------------------------------------------------------------- platform

@_g()
def parth_steps(s, x0, y0, x1, y1, steps, half_steps=()):
    """The stepped platform. `steps` run from the top down: [how far out from the top step's edge, z of its foot, z of its
    top]. `half_steps` are the small steps cut in for people: [side "E" or "W", y0, y1, tread, count]."""
    for out, lo, hi in steps:
        s.box(x0 - out, y0 - out, lo, x1 + out, y1 + out, hi, "wall")
    for side, a, b, tread, n in half_steps:
        for out, lo, hi in steps:
            for k in range(1, n):
                z, r = lo + (hi - lo) * k / n, tread * (n - k) / n
                if side == "E":
                    s.box(x1 + out - 0.02, a, lo, x1 + out + r, b, z, "wall")
                else:
                    s.box(x0 - out - r, a, lo, x0 - out + 0.02, b, z, "wall")


@_g()
def parth_slabs(s, items, tone=None):
    """Plain blocks [x0, y0, z0, x1, y1, z1] and an optional tone: floors, sills, beams, patches, bases."""
    for it in items:
        s.box(*it[:6], it[6] if len(it) > 6 else (tone or "wall"))


# ---------------------------------------------------------------- columns

def _shaft(s, x, y, H, r0, r1, flutes, levels, entasis, jag, mat_at, seed, base):
    """A fluted shaft standing at `base` that would be H tall whole, drawn at the heights in `levels`. Each flute has its
    own points, so its edges stay crisp and its hollow is shaded round."""
    start, n = len(s.verts), flutes * 3
    for k, z in enumerate(levels):
        t = (z - base) / H
        r = r0 + (r1 - r0) * t + entasis * 4 * t * (1 - t)
        last = jag and k == len(levels) - 1
        for f in range(flutes):
            for i, depth in enumerate((0, 0.1, 0)):
                a = 2 * math.pi * (f + i / 2) / flutes + 0.05
                drop = jag * (0.5 + 0.5 * math.sin(a + seed * 6)) * (0.75 + 0.25 * _rand(seed, round(a, 3) * 9)) if last else 0
                q = r * (1 - depth * 10 / flutes * 1.35)
                s.verts.append((x + q * math.cos(a), y + q * math.sin(a), z - drop))
    w = math.pi * r0 / flutes
    for k in range(len(levels) - 1):
        mat = mat_at((levels[k] + levels[k + 1]) / 2)
        for f in range(flutes):
            for i in (0, 1):
                a, u = start + k * n + f * 3 + i, (f * 2 + i) * w + seed * 7
                s.wraps[len(s.faces)] = {a: (u, levels[k]), a + 1: (u + w, levels[k]), a + 1 + n: (u + w, levels[k + 1]), a + n: (u, levels[k + 1])}
                s.faces.append((a, a + 1, a + 1 + n, a + n))
                s.mats.append(mat)
    s.faces.append(tuple(start + i for i in range(n))[::-1])  # the foot also joins the flutes, so all faces point outward together
    s.mats.append("wall")
    if jag:
        top, c = start + (len(levels) - 1) * n, len(s.verts)
        s.verts.append((x, y, levels[-1] - jag * 0.55))
        for i in range(n):
            s.faces.append((c, top + i, top + (i + 1) % n))
            s.mats.append("wall")


@_g()
def parth_columns(s, items, height, lower, upper, echinus, abacus, abacus_width, flutes=20, entasis=0.017, rings=3, base=0.0):
    """Fluted Doric columns with a slight swelling, a round cushion and a square block on top.

    `height` is the whole column with its capital, `lower` and `upper` the shaft's diameters. Each item is {"at": [x, y]}
    and may add "top" (broken off at this height), "scale" (a thicker corner column), "new" [[z0, z1], ...] (drums of new
    marble), "capital" (false: without) and "newcap" (a new capital). Heights are from the column's own foot, `base`."""
    for it in items:
        x, y = it["at"]
        k = it.get("scale", 1)
        r0, r1, w = lower / 2 * k, upper / 2 * k, abacus_width / 2 * k
        H = height - echinus - abacus
        z1 = min(it.get("top", H), H)
        whole = z1 >= H - 1e-6
        new = it.get("new", ())
        cuts = {z1 * i / rings for i in range(rings + 1)} | {z for pair in new for z in pair if 0 < z < z1}
        levels = []
        for z in sorted(cuts):
            if not levels or z - levels[-1] > 0.03:
                levels.append(z)
        levels[-1] = z1

        def mat_at(z):
            return NEW if any(lo <= z - base <= hi for lo, hi in new) else "wall"
        _shaft(s, x, y, H, r0, r1, flutes, [base + z for z in levels], entasis, 0 if whole else min(0.5, z1 * 0.3), mat_at, _rand(x, y), base)
        if whole and it.get("capital", True):
            cap, e = NEW if it.get("newcap") else "wall", echinus
            curve = [(r1 * 0.99, -0.004), (r1 * 1.03, e * 0.16), (r1 + (w - r1) * 0.42, e * 0.42), (r1 + (w - r1) * 0.82, e * 0.74), (w * 0.985, e * 0.93), (w * 0.95, e + 0.004)]
            _round(s, x, y, curve if flutes > 16 else [curve[k] for k in (0, 2, 4, 5)], cap, 20 if flutes > 16 else 14, base + H)
            s.box(x - w, y - w, base + H + e, x + w, y + w, base + height, cap)


@_g()
def parth_ionic(s, items, height, lower, upper, base=0.0, flutes=20):
    """Slender fluted columns with a round molded foot and a scrolled (Ionic) capital, scrolls facing north and south."""
    for it in items:
        x, y = it["at"]
        r0, r1 = lower / 2, upper / 2
        foot, cap = r0 * 1.0, r1 * 1.3
        _round(s, x, y, [(r0 * 1.42, 0), (r0 * 1.45, foot * 0.2), (r0 * 1.36, foot * 0.38), (r0 * 1.14, foot * 0.46), (r0 * 1.12, foot * 0.6), (r0 * 1.28, foot * 0.75), (r0 * 1.02, foot)], "wall", 18, base)
        H = height - foot - cap
        _shaft(s, x, y, H, r0, r1, flutes, [base + foot - 0.01, base + foot + H / 2, base + foot + H], 0.01, 0, lambda z: "wall", _rand(x, y), base + foot)
        z = base + height - cap
        _round(s, x, y, [(r1 * 1.0, 0), (r1 * 1.3, cap * 0.4), (r1 * 1.3, cap * 0.55)], "wall", 14, z)
        s.box(x - r1 * 1.45, y - r1 * 1.12, z + cap * 0.42, x + r1 * 1.45, y + r1 * 1.12, z + cap * 0.8, "wall")
        for d in (-1, 1):
            c, rr = x + d * r1 * 1.42, r1 * 0.5
            for q, half, n in ((rr, r1 * 1.2, 12), (rr * 0.3, r1 * 1.26, 8)):
                s.prism([(c + q * math.cos(2 * math.pi * i / n), z + cap * 0.44 + q * math.sin(2 * math.pi * i / n)) for i in range(n)], y - half, y + half, "wall")
        s.box(x - r1 * 1.35, y - r1 * 1.35, z + cap * 0.79, x + r1 * 1.35, y + r1 * 1.35, z + cap, "wall")


# ---------------------------------------------------------------- entablature

def _triglyph(s, u0, u1, z0, z1, p, mat, back, m0=0, m1=0):
    """Three uprights with two V grooves between them and half a groove at each edge, under a flat band."""
    g, d, band = (u1 - u0) / 12, min(0.055, p), (z1 - z0) * 0.1
    front = [(u0, d - p), (u0 + g, -p), (u0 + 3 * g, -p), (u0 + 4 * g, d - p), (u0 + 5 * g, -p), (u0 + 7 * g, -p), (u0 + 8 * g, d - p), (u0 + 9 * g, -p), (u0 + 11 * g, -p), (u1, d - p)]
    if m0:
        front[:2] = [(u0 - p, -p)]
    if m1:
        front[-2:] = [(u1 + p, -p)]
    pts = front + [(u1 - m1 * back, back), (u0 + m0 * back, back)]
    s.solid([(u, y, z0) for u, y in pts], [(u, y, z1 - band + 0.002) for u, y in pts], mat)
    _mbox(s, u0, u1, -p - 0.006, back, z1 - band, z1, mat, m0, m1)


@_g()
def parth_entablature(s, a, b, z0, stretch, thickness, architrave, frieze, geison, projection, triglyphs, triglyph_width,
                      corners=(0, 0), layers=("architrave", "frieze", "geison"), inner=None, relief=(), triglyph_color=None,
                      metope_color=None, mutule_color=None, new=(), missing_metopes=(), blocks=0.0, panels=(), guttae=True):
    """The beams on the outer columns, from `a` to `b` along the outer face: architrave, triglyphs and metopes, and the
    projecting cornice (geison). Only the `stretch` [u0, u1], or a list of them, is drawn, so each can have its own years.

    `triglyphs` are the centers along the whole run; `corners` [1, 1] miters an end that turns a building corner. `layers`
    leaves out what has fallen: "architrave", "frieze" (triglyphs and plain panels), "reliefs" (the figures on them), "geison". `relief` numbers the metopes (0 = after the first triglyph) that carry plain stand-in
    figures. `missing_metopes` are open gaps. `new` [[u0, u1], ...] are stretches of architrave in new marble. `inner` is
    the thickness of the frieze and cornice when less than the architrave's. `blocks` leaves only the triglyphs standing, as
    single blocks that deep with open gaps between them, but for the `panels` listed."""
    if isinstance(stretch[0], (list, tuple)):
        for part in stretch:
            parth_entablature(s, a, b, z0, part, thickness, architrave, frieze, geison, projection, triglyphs, triglyph_width, corners, layers, inner,
                              relief, triglyph_color, metope_color, mutule_color, new, missing_metopes, blocks, panels, guttae)
        return
    start = len(s.verts)
    L = math.dist(a, b)
    u0, u1 = max(0, stretch[0]), min(L, stretch[1])
    m0, m1 = (corners[0] if u0 <= 0.001 else 0), (corners[1] if u1 >= L - 0.001 else 0)
    T, Ti, p, half = thickness, inner or thickness, 0.06, triglyph_width / 2
    za, zf = z0 + architrave, z0 + architrave + frieze
    mine = [c for c in triglyphs if c + half > u0 + 0.05 and c - half < u1 - 0.05]

    def clip(lo, hi):
        return max(lo, u0), min(hi, u1)
    if "architrave" in layers:
        cuts = sorted({u0, u1, *(min(max(v, u0), u1) for pair in new for v in pair)})
        for c0, c1 in zip(cuts, cuts[1:]):
            mat = NEW if any(n0 <= (c0 + c1) / 2 <= n1 for n0, n1 in new) else "wall"
            _mbox(s, c0, c1, 0, T, z0, za, mat, m0 if c0 == u0 else 0, m1 if c1 == u1 else 0)
        _mbox(s, u0, u1, -0.055, 0.02, za - 0.11, za - 0.007, "wall", m0, m1)  # the taenia, the flat band along the top
        for c in mine:
            lo, hi = clip(c - half, c + half)
            if hi - lo < 0.2:
                continue
            s.box(lo, -0.05, za - 0.18, hi, 0.01, za - 0.108, "wall")
            w = triglyph_width / 6
            for k in range(6 if guttae else 0):  # the six pegs
                g = c - half + (k + 0.5) * w
                if lo < g < hi:
                    q, r, zt, zb = w * 0.3, w * 0.4, za - 0.178, za - 0.225
                    for (xa, ya), (xb, yb) in (((-1, 0.0), (-0.8, -0.045)), ((-0.8, -0.045), (0.8, -0.045)), ((0.8, -0.045), (1, 0.0))):
                        _quad(s, [(g + xa * r, ya, zb), (g + xb * r, yb, zb), (g + xb * q, yb, zt), (g + xa * q, ya, zt)], "wall")
    if "frieze" in layers:
        if not blocks:
            _mbox(s, u0, u1, 0.32, Ti, za, zf, "wall", m0, m1)  # the blocks behind
        for c in mine:
            lo, hi = clip(c - half, c + half)
            if hi - lo >= 0.2:
                _triglyph(s, lo, hi, za + 0.006, zf - 0.006, p, triglyph_color or "wall", blocks or 0.314, m0 if lo <= 0.001 else 0, m1 if hi >= L - 0.001 else 0)
        for i, (c, d) in enumerate(zip(triglyphs, triglyphs[1:])):
            lo, hi = clip(c + half - 0.01, d - half + 0.01)
            if (blocks and i not in panels) or hi - lo < 0.15 or i in missing_metopes:
                continue
            s.box(lo, 0.03, za + 0.012, hi, 0.336, zf - 0.013, metope_color or "wall")
            s.box(lo + 0.006, -0.02, zf - 0.13, hi - 0.006, 0.05, zf - 0.02, "wall")
    if "reliefs" in layers:
        for i, (c, d) in enumerate(zip(triglyphs, triglyphs[1:])):
            lo, hi = clip(c + half, d - half)
            if i in relief and hi - lo > 0.9:
                h, z, m = frieze * 0.86, za + 0.02, (lo + hi) / 2
                kind = int(_rand(i, a[0], a[1]) * 4)
                if kind < 2:
                    d_ = 1 - 2 * kind
                    _horse(s, m - 0.12 * d_, -0.03, z, h * 0.75, d_, "wall", 4, 0.15)
                    _person(s, m + 0.35 * d_, 0.0, z, h * 0.95, "wall", -0.3 * d_, sides=4)
                else:
                    _person(s, m - 0.3, -0.02, z, h, "wall", 0.4 if kind == 2 else 0.15, sides=4, robe=kind == 3)
                    _person(s, m + 0.3, -0.02, z, h * 0.93, "wall", 0.2 if kind == 2 else -0.35, sides=4)
    if "geison" in layers:
        P, zc, z2 = projection, zf + geison * 0.3, zf + geison
        _mbox(s, u0, u1, -0.09, Ti, zf, zc, "wall", m0, m1)
        _mbox(s, u0, u1, -P, Ti, zc, z2 - geison * 0.16, "wall", m0, m1)
        _mbox(s, u0, u1, -P - 0.05, Ti, z2 - geison * 0.16, z2, "wall", m0, m1)
        for c in mine + [(c + d) / 2 for c, d in zip(triglyphs, triglyphs[1:])]:  # mutules, the flat blocks under it
            lo, hi = clip(c - half, c + half)
            if hi - lo > 0.3:
                s.box(lo, -P + 0.05, zc - 0.06, hi, -0.08, zc + 0.01, mutule_color or "wall")
    _run(s, start, a, b)


# ---------------------------------------------------------------- pediments

@_g()
def parth_pediment(s, a, b, z0, rise, slope, wall_at, wall_thickness=0.4, depth=1.2, projection=0.7, cornice=0.36, sima=0.44, sima_depth=0.3,
                   spans=None, cornice_spans=None, sima_spans=None, tympanum_color=None, figures=(), sima_color=None):
    """The gable on the cornice, from `a` to `b` (outer face of the beams): the wall in the triangle set back by `wall_at`,
    the sloping cornice over it with its gutter edge, and plain stand-in figures.

    `rise` is from z0 (the top of the level cornice) to the tip of the wall's triangle, `slope` its rise per meter. `spans`
    [[u0, u1], ...] keeps only those stretches of the wall (a third number: broken off at that share of the height), `cornice_spans` of the sloping cornice, `sima_spans` of its gutter
    edge. A figure is [u, kind, height, turn, y] with kind stand, robe, seat, lie or horse."""
    start, L = len(s.verts), math.dist(a, b)
    lo, hi, mid = -projection, L + projection, L / 2

    def strip(u0, u1, low, high, y0, y1, mat):
        """Between two lines that follow the slope, `low` and `high` above the triangle's edge, cut off level at z0."""
        for c0, c1 in ([(u0, mid), (mid, u1)] if u0 < mid < u1 else [(u0, u1)]):
            def line(u, up):
                return z0 + rise + up - slope * abs(u - mid)
            zero = rise + low if low is not None else -1  # where the lower line meets z0
            foot = [mid - zero / slope, mid + zero / slope] if low is not None else []
            us = [c0, *(u for u in foot if c0 + 0.01 < u < c1 - 0.01), c1]
            under = [(u, max(z0, line(u, low)) if low is not None else z0) for u in us]
            over = [(u, line(u, high)) for u in (c1, c0)]
            if high == 0:  # the wall itself: it ends where the slope meets z0
                w = rise / slope
                c0_, c1_ = max(c0, mid - w), min(c1, mid + w)
                if c1_ - c0_ < 0.02:
                    continue
                under, over = [(c0_, z0), (c1_, z0)], [(u, line(u, 0)) for u in (c1_, c0_) if line(u, 0) > z0 + 0.004]
            s.prism(under + [(u, max(z, z0 + 0.01)) for u, z in over], y0, y1, mat)
    everything = [[lo, hi]]
    spans = everything if spans is None else spans
    cornice_spans = spans if cornice_spans is None else cornice_spans
    for u0, u1, *share in spans:
        if share:  # broken off level
            u_ = [u0, u1]
            s.prism([(u0, z0), (u1, z0)] + [(u, z0 + share[0] * max(0.02, rise - slope * abs(u - mid))) for u in u_[::-1]], wall_at, wall_at + wall_thickness, tympanum_color or "wall")
        else:
            strip(u0, u1, None, 0, wall_at, wall_at + wall_thickness, tympanum_color or "wall")
    for u0, u1 in cornice_spans if cornice else ():
        strip(u0, u1, 0.0, cornice, -projection, depth, "wall")
    for u0, u1 in (cornice_spans if sima_spans is None else sima_spans) if sima else ():
        strip(u0, u1, cornice, cornice + sima, -projection - 0.06, sima_depth - projection, sima_color or "wall")
    for u, kind, h, *more in figures:
        d = more[0] if more else 1
        y = more[1] if len(more) > 1 else wall_at / 2 - 0.15
        if kind == "horse":
            _horse(s, u, y, z0, h, d, "wall", 6)
        elif kind == "lie":
            _person(s, u, y, z0, h, "wall", lying=d, sides=6)
        else:
            _person(s, u, y, z0, h, "wall", 0.25 * d, seated=kind == "seat", sides=6, robe=kind == "robe")
    _run(s, start, a, b)


@_g()
def parth_akroteria(s, items):
    """The ornaments on the gables' tips and corners, seen from east and west: [x, y, z, height], leaves and scrolls drawn plainly."""
    for x, y, z, h in items:
        k = h / 3

        def limb(p, q, r0, r1, sides):
            _limb(s, (x, y + p[0] * k, z + p[1] * k), (x, y + q[0] * k, z + q[1] * k), r0 * k, r1 * k, "wall", sides)
        for i in range(-3, 4):
            ang = math.radians(90 - i * 24)
            limb((0, 1.5), (1.5 * math.cos(ang), 1.55 + 1.45 * math.sin(ang)), 0.08, 0.13, 4)
        limb((0, 0), (0, 1.6), 0.22, 0.14, 6)
        for d in (-1, 1):
            pts = arc(d * 0.45, 0.75, 0.4, 0, 300, 7)
            for p, q in zip(pts, pts[1:]):
                limb(p, q, 0.09, 0.09, 4)


# ---------------------------------------------------------------- walls

@_g()
def parth_wall(s, a, b, z0, z1, thickness, openings=(), top=None, corners=(0, 0), plinth=None, new=(), crown=None, stretch=None):
    """A straight wall, whole or ruined. `openings` are {"at": [u0, u1], "z": [foot, head], "arch": true}; `top` is the
    broken outline as steps [[u where it ends, height], ...] from a to b; `plinth` [height, how far it stands out] is the
    tall bottom course; `crown` [height, out] a molding along a whole top; `new` [[u0, u1, z0, z1], ...] patches of new
    marble 1 cm proud on both faces. `stretch` [u0, u1] draws only that part of the run."""
    start, L = len(s.verts), math.dist(a, b)
    w0, w1 = stretch or (0, L)
    steps = top or [[L, z1]]
    cuts = {w0, w1} | {min(max(v, w0), w1) for v in [u for u, _ in steps] + [v for o in openings for v in o["at"]]}
    cuts = sorted(cuts)
    for c0, c1 in zip(cuts, cuts[1:]):
        if c1 - c0 < 0.005:
            continue
        m = (c0 + c1) / 2
        h = next((z for u, z in steps if m <= u), steps[-1][1])
        m0, m1 = corners[0] if c0 <= 0.001 else 0, corners[1] if c1 >= L - 0.001 else 0
        holes = sorted((o for o in openings if o["at"][0] <= m <= o["at"][1]), key=lambda o: o["z"][0])
        z = z0
        for o in holes:
            if min(h, o["z"][0]) > z + 0.001:
                _mbox(s, c0, c1, 0, thickness, z, min(h, o["z"][0]), "wall", m0, m1)
            z = o["z"][1]
        if h > z + 0.001:
            _mbox(s, c0, c1, 0, thickness, z, h, "wall", m0, m1)
        if plinth and not any(o["z"][0] < z0 + plinth[0] for o in holes):
            _mbox(s, c0, c1, -plinth[1], thickness + plinth[1], z0, z0 + plinth[0], "wall", m0, m1)
        if crown and h >= z1 - 0.01:
            _mbox(s, c0, c1, -crown[1], thickness + crown[1], z1 - crown[0], z1 + 0.006, "wall", m0, m1)
    for o in openings:
        if o.get("arch"):  # fill between the half circle and the flat head
            r, cx, head = (o["at"][1] - o["at"][0]) / 2, (o["at"][0] + o["at"][1]) / 2, o["z"][1]
            for d in (-1, 1):
                bow = [(cx + d * r * math.cos(math.pi / 2 * i / 6), head - r + r * math.sin(math.pi / 2 * i / 6)) for i in range(7)]
                s.prism([*bow, (cx + d * r, head)], 0, thickness, "wall")
    for u0, u1, n0, n1 in new:
        s.box(u0, -0.01, n0, u1, thickness + 0.01, n1, NEW)
    _run(s, start, a, b)


@_g()
def parth_antae(s, items, z0, z1, cap=0.45):
    """The thickened wall ends (antae): [x0, y0, x1, y1] with a molded top."""
    for x0, y0, x1, y1 in items:
        for o, lo, hi in ((0, z0, z1 - cap), (0.05, z1 - cap, z1 - cap * 0.45), (0.11, z1 - cap * 0.45, z1)):
            s.box(x0 - o, y0 - o, lo, x1 + o, y1 + o, hi, "wall")


# Outlines of the band's stand-in figures, in units of the band's height.
_FIGURES = {
    "ride": [(-0.62, 0.0), (-0.5, 0.03), (-0.4, 0.3), (-0.3, 0.42), (0.12, 0.42), (0.36, 0.22), (0.5, 0.26), (0.38, 0.48), (0.44, 0.6), (0.6, 0.56), (0.66, 0.64),
             (0.5, 0.84), (0.34, 0.82), (0.24, 0.66), (0.12, 0.68), (0.14, 0.86), (0.1, 0.98), (-0.02, 0.98), (-0.05, 0.86), (-0.14, 0.7), (-0.42, 0.66), (-0.58, 0.5), (-0.56, 0.28)],
    "walk": [(-0.13, 0.0), (0.02, 0.0), (0.05, 0.3), (0.12, 0.0), (0.2, 0.02), (0.15, 0.45), (0.22, 0.62), (0.13, 0.8), (0.08, 0.84), (0.09, 0.96), (0.0, 0.99), (-0.06, 0.94), (-0.04, 0.84), (-0.13, 0.78), (-0.15, 0.4)],
    "sit": [(-0.14, 0.0), (0.3, 0.0), (0.3, 0.42), (0.1, 0.52), (0.13, 0.78), (0.06, 0.82), (0.08, 0.96), (-0.02, 0.98), (-0.07, 0.9), (-0.05, 0.82), (-0.15, 0.74), (-0.17, 0.3)],
}


@_g()
def parth_procession(s, a, b, z0, height, stretch=None, kind="ride", way=1, depth=0.045, band=0.09, ground=None, step=1.0):
    """The carved band round the inner building: flat plain stand-in figures moving along a run between two thin ledges.
    `kind` is ride (horsemen), walk or sit; `way` 1 moves from a to b. `ground` tints the slab behind the figures."""
    start, L = len(s.verts), math.dist(a, b)
    u0, u1 = stretch or (0, L)
    s.box(u0, -0.012, z0, u1, 0.03, z0 + height, ground or "wall")
    s.box(u0, -0.06, z0 - band, u1, 0.03, z0, "wall")
    s.box(u0, -0.08, z0 + height, u1, 0.03, z0 + height + band, "wall")
    n = max(1, int((u1 - u0) / ({"ride": 1.0, "walk": 0.5, "sit": 0.62}[kind] * height * step)))
    for i in range(n):
        c, k = u0 + (i + 0.5) * (u1 - u0) / n, height * (0.93 + 0.05 * _rand(i, u0))
        s.prism([(c + way * x * k, z0 + 0.004 + z * k) for x, z in _FIGURES[kind]], -0.012 - depth * (0.8 + 0.4 * (i % 2)), -0.01, "wall")
    _run(s, start, a, b)


# ---------------------------------------------------------------- ceilings and roofs

@_g()
def parth_coffers(s, x0, y0, x1, y1, z, nx, ny, thickness=0.35, sink=0.18, frame=0.22, color=None):
    """A ceiling of square sunk panels (coffers) with its underside at z; `frame` is the share of a cell taken by ribs."""
    w, d = (x1 - x0) / nx, (y1 - y0) / ny

    def ring(i, j, f, up):
        ax, ay, bx, by = x0 + (i + f) * w, y0 + (j + f) * d, x0 + (i + 1 - f) * w, y0 + (j + 1 - f) * d
        return [(ax, ay, z + up), (bx, ay, z + up), (bx, by, z + up), (ax, by, z + up)]
    for i in range(nx):
        for j in range(ny):
            rings = [ring(i, j, 0, 0), ring(i, j, frame / 2, 0), ring(i, j, frame * 0.9, sink)]
            at = len(s.verts)
            s.verts += [p for r in rings for p in r]
            for q in (0, 4):
                for k in range(4):
                    m = (k + 1) % 4
                    s.faces.append((at + q + m, at + q + k, at + q + 4 + k, at + q + 4 + m))
                    s.mats.append("wall")
            s.faces.append((at + 11, at + 10, at + 9, at + 8))
            s.mats.append(color or "wall")
    s.box(x0, y0, z + sink + 0.02, x1, y1, z + thickness, "wall")


@_g("roof")
def parth_roof(s, x0, y0, x1, y1, eave, rise, thickness=0.12, courses=14, tile=0.7, antefix=0.0, ridge=0.18, rafters=0, wood="#6b5238"):
    """A low gable roof with its ridge along x, laid with flat tiles in courses, ridged cover tiles over their joints and,
    along the eaves, upright leaf-shaped ends (`antefix` high). `rafters` is how many pairs of wooden rafters show below."""
    mid, half = (y0 + y1) / 2, (y1 - y0) / 2
    n = max(1, round((x1 - x0) / tile))
    w = (x1 - x0) / n
    for d in (-1, 1):
        def pt(x, t, up):  # t from 0 at the eaves to 1 at the ridge
            return (x, mid + d * half * (1 - t), eave + rise * t + up)

        def plank(xa, xb, t0, t1, lo, hi, mat):
            s.solid([pt(x, t, lo) for x, t in ((xa, t0), (xb, t0), (xb, t1), (xa, t1))], [pt(x, t, hi) for x, t in ((xa, t0), (xb, t0), (xb, t1), (xa, t1))], mat)
        plank(x0, x1, 0, 1, 0, thickness, "roof")
        for c in range(courses):  # each course's lower edge rides on the one below
            t0, t1 = c / courses, (c + 1) / courses
            _quad(s, [pt(x0, t0, thickness), pt(x1, t0, thickness), pt(x1, t0, thickness + 0.045), pt(x0, t0, thickness + 0.045)], "roof")
            _quad(s, [pt(x0, t0, thickness + 0.045), pt(x1, t0, thickness + 0.045), pt(x1, t1, thickness + 0.008), pt(x0, t1, thickness + 0.008)], "roof")
        for i in range(n + 1):
            x = min(max(x0 + i * w, x0 + 0.1), x1 - 0.1)
            low = [pt(x - 0.1, 0, thickness + 0.03), pt(x, 0, thickness + 0.15), pt(x + 0.1, 0, thickness + 0.03)]
            high = [pt(x - 0.1, 0.995, thickness), pt(x, 0.995, thickness + 0.13), pt(x + 0.1, 0.995, thickness)]
            for pts in ([low[0], low[1], high[1], high[0]], [low[1], low[2], high[2], high[1]], low):
                _quad(s, pts, "roof")
            if antefix:
                y, z, h = mid + d * (half + 0.01), eave + thickness, antefix
                shape = [(-0.16, 0), (0.16, 0), (0.2, h * 0.45), (0.13, h * 0.8), (0, h), (-0.13, h * 0.8), (-0.2, h * 0.45)]
                s.prism([(x + u, z + v) for u, v in shape], min(y, y + d * 0.06), max(y, y + d * 0.06), "roof")
        for k in range(rafters):
            x = x0 + 0.3 + (x1 - x0 - 0.6) * k / max(1, rafters - 1)
            plank(x - 0.12, x + 0.12, 0.02, 0.98, -0.32, -0.01, wood)
    if ridge:
        s.rod((x0, mid, eave + rise + thickness - 0.02), (x1, mid, eave + rise + thickness - 0.02), ridge, "roof", sides=8)


@_g("roof")
def parth_shed_roof(s, corners, thickness=0.12, courses=8):
    """A plain sloping roof over an aisle: `corners` are four points of its underside in order round it, the low edge first."""
    p = [tuple(c) for c in corners]
    s.solid(p, [(x, y, z + thickness) for x, y, z in p], "roof")

    def pt(a, t, up):
        lo = [p[0][k] + (p[1][k] - p[0][k]) * a for k in range(3)]
        hi = [p[3][k] + (p[2][k] - p[3][k]) * a for k in range(3)]
        q = [lo[k] + (hi[k] - lo[k]) * t for k in range(3)]
        return (q[0], q[1], q[2] + thickness + up)
    for c in range(courses):
        t0, t1 = c / courses, (c + 1) / courses
        _quad(s, [pt(0, t0, 0), pt(1, t0, 0), pt(1, t0, 0.05), pt(0, t0, 0.05)], "roof")
        _quad(s, [pt(0, t0, 0.05), pt(1, t0, 0.05), pt(1, t1, 0.008), pt(0, t1, 0.008)], "roof")


# ---------------------------------------------------------------- doors and the great statue

@_g("wood")
def parth_doors(s, a, b, z0, z1, leaves=2, thickness=0.12, rows=4, studs="#8c6a2f", frame=None, frame_color="#d8cdb8", open_deg=0):
    """A pair of tall paneled doors in an opening from a to b, with a frame [width, how far it stands out] round it."""
    start, L = len(s.verts), math.dist(a, b)
    w = L / leaves
    for k in range(leaves):
        x0, x1, first = k * w + 0.012, (k + 1) * w - 0.012, len(s.verts)
        s.box(x0, 0, z0 + 0.02, x1, thickness, z1 - 0.01, "wood")
        pitch = (z1 - z0 - 0.2) / rows
        for r in range(rows):
            lo, hi = z0 + 0.15 + pitch * r, z0 + pitch * (r + 1)
            s.box(x0 + w * 0.12, -0.03, lo, x1 - w * 0.12, thickness + 0.03, hi, "wood")
            s.box(x0 + 0.03, -0.015, hi + 0.04, x1 - 0.03, thickness + 0.015, hi + 0.1, studs)
        if open_deg:
            hinge, t = (x0, math.radians(open_deg)) if k == 0 else (x1, -math.radians(open_deg))
            s.verts[first:] = [(hinge + (x - hinge) * math.cos(t) - y * math.sin(t), y * math.cos(t) + (x - hinge) * math.sin(t), z) for x, y, z in s.verts[first:]]
    if frame:
        f, out = frame
        for u0, u1, lo in ((-f, 0, z0), (L, L + f, z0), (0, L, z1)):
            s.box(u0, -out, lo, u1, 0.02, z1 + f, frame_color)
    _run(s, start, a, b)


@_g()
def parth_athena(s, x, y, z, base, base_height, height, gold="#c9a24a", ivory="#e9dcc0", facing=0):
    """The gold and ivory Athena as a plain stand-in: a standing robed woman in a crested helmet, a small winged figure on
    her right hand over a column, and shield, serpent and spear at her left. `base` is [deep, wide], `height` the figure's.
    She faces +x, turned by `facing`."""
    first = len(s.verts)
    d, w, z0, k = base[0] / 2, base[1] / 2, base_height, height / 10.0
    s.box(-d, -w, 0, d, w, z0, "wall")
    for lo, hi in ((0, z0 * 0.12), (z0 * 0.88, z0 + 0.01)):
        s.box(-d - 0.12, -w - 0.12, lo, d + 0.12, w + 0.12, hi, "wall")
    skirt = [(1.25, 0), (1.18, 0.5), (1.02, 2.6), (0.95, 4.3), (1.05, 4.9), (0.86, 5.5), (0.8, 6.0), (0.98, 7.0), (1.0, 7.5), (0.5, 7.95), (0.3, 8.1), (0.28, 8.4)]
    n, start = 28, len(s.verts)
    for r, h in skirt:  # folds: every other point stands in
        for i in range(n):
            a, q = 2 * math.pi * i / n, r * k * ((0.9 if i % 2 else 1.02) if h < 5 else 1.0)
            s.verts.append((q * math.cos(a) * 0.72, q * math.sin(a), z0 + 0.008 + h * k))
    for r in range(len(skirt) - 1):
        for i in range(n):
            j = (i + 1) % n
            if skirt[r][1] >= 5:
                s.wraps[len(s.faces)] = {}
            s.faces.append((start + r * n + i, start + r * n + j, start + (r + 1) * n + j, start + (r + 1) * n + i))
            s.mats.append(gold if skirt[r][1] < 7.95 else ivory)
    s.faces += [tuple(start + i for i in range(n))[::-1], tuple(start + (len(skirt) - 1) * n + i for i in range(n))]
    s.mats += [gold, ivory]
    s.lathe(0, 0, [(q * k, h * k) for q, h in ((0.02, 0), (0.36, 0.2), (0.48, 0.65), (0.46, 1.0), (0.3, 1.3), (0.02, 1.42))], ivory, sides=12, z=z0 + 8.25 * k)
    s.lathe(-0.04 * k, 0, [(q * k, h * k) for q, h in ((0.53, 0), (0.55, 0.3), (0.38, 0.65), (0.02, 0.8))], gold, sides=12, z=z0 + 9.05 * k)

    def limb(p, q, r0, r1, mat, sides=6, belly=1.15):  # in tenths of her height, from the top of the base
        _limb(s, (p[0] * k, p[1] * k, z0 + p[2] * k), (q[0] * k, q[1] * k, z0 + q[2] * k), r0 * k, r1 * k, mat, sides, belly)
    limb((-0.62, 0, 9.2), (0.32, 0, 9.85), 0.12, 0.13, gold, 6, 1.6)  # the crests
    for e in (-0.32, 0.32):
        limb((-0.4, e, 9.3), (0.12, e, 9.75), 0.08, 0.08, gold, 5, 1.5)
    for p, q, r0, r1 in (((0, -0.95, 7.3), (0.3, -1.35, 5.8), 0.26, 0.2), ((0.3, -1.35, 5.8), (1.35, -1.6, 5.6), 0.2, 0.15),
                         ((0, 0.95, 7.3), (0.25, 1.5, 5.6), 0.26, 0.2), ((0.25, 1.5, 5.6), (0.75, 1.75, 4.55), 0.2, 0.15)):
        limb(p, q, r0, r1, ivory, 7)
    s.lathe(1.4 * k, -1.6 * k, [(q * k, h * k) for q, h in ((0.34, 0), (0.34, 0.15), (0.24, 0.3), (0.2, 4.7), (0.36, 5.1), (0.36, 5.35))], "wall", sides=12, z=z0 + 0.008)
    zn = z0 + 5.6 * k
    _person(s, 1.4 * k, -1.6 * k, zn, 1.8 * k, gold, 0.1, robe=True)
    for e in (-1, 1):
        _limb(s, (1.3 * k, (-1.6 + e * 0.1) * k, zn + 1.3 * k), (0.9 * k, (-1.6 + e * 0.75) * k, zn + 1.75 * k), 0.14 * k, 0.05 * k, gold, 4)
    ring = [(2.1 * k * math.cos(2 * math.pi * i / 24), 2.1 * k * math.sin(2 * math.pi * i / 24)) for i in range(24)]
    cy, cz = 2.15 * k, z0 + 2.2 * k
    s.solid([(u * 0.98 + 0.35 * k, cy, cz + v) for u, v in ring], [(u * 0.88 + 0.35 * k, cy + 0.24 * k, cz + v * 0.9) for u, v in ring], gold)
    s.rod((0.95 * k, 2.65 * k, z0 + 0.012), (0.35 * k, 1.75 * k, z0 + 9.6 * k), 0.06 * k, gold, sides=6)
    pts = [(0.6 + 0.35 * math.sin(t * 1.5), 1.25 + 0.16 * math.cos(t * 1.5), 0.15 + 2.6 * t / 6) for t in range(7)]
    for p, q in zip(pts, pts[1:]):
        limb(p, q, 0.13, 0.13, gold, 5, 1.0)
    c, e = math.cos(math.radians(facing)), math.sin(math.radians(facing))
    s.verts[first:] = [(x + px * c - py * e, y + px * e + py * c, z + pz) for px, py, pz in s.verts[first:]]


# ---------------------------------------------------------------- church and mosque

@_g()
def parth_apse(s, x, y, radius, outer, z0, spring, top, sides=12, windows=(), inside=None):
    """The church's apse, bulging east from the wall's face at x: half-round inside around (x, y), faceted outside.
    `outer` are the outside corners [x, y] from south to north, first and last on the wall. The half-round is closed by a
    quarter-sphere from `spring`; the block round it ends level at `top`. `windows` are [angle from due east, width, foot, head]."""
    angles = {-math.pi / 2 + math.pi * i / sides for i in range(sides + 1)}
    angles |= {math.atan2(py - y, px - x) for px, py in outer[1:-1]}
    for deg, w, _, _ in windows:
        angles |= {math.radians(deg) - w / 2 / radius, math.radians(deg) + w / 2 / radius}
    angles = sorted(angles)

    def reach(a):
        """From the middle to the outside along this direction."""
        c, d = math.cos(a), math.sin(a)
        best = None
        for (ax, ay), (bx, by) in zip(outer, outer[1:]):
            ex, ey = bx - ax, by - ay
            det = c * -ey + ex * d
            if abs(det) > 1e-9:
                q = ((ax - x) * -ey + ex * (ay - y)) / det
                u = (c * (ay - y) - d * (ax - x)) / det
                if q > 0 and -1e-6 <= u <= 1 + 1e-6:
                    best = q if best is None else min(best, q)
        return best or radius + 1

    def p(q, a, z):
        return (x + q * math.cos(a), y + q * math.sin(a), z)
    for a0, a1 in zip(angles, angles[1:]):
        if a1 - a0 < 1e-4:
            continue
        m, z, spans = math.degrees((a0 + a1) / 2), z0, []
        for deg, w, lo, hi in windows:
            if abs(m - deg) < math.degrees(w / 2 / radius):
                spans.append((z, lo))
                z = hi
        for lo, hi in [*spans, (z, top)]:
            r = radius
            s.solid([p(r, a0, lo), p(reach(a0), a0, lo), p(reach(a1), a1, lo), p(r, a1, lo)], [p(r, a0, hi), p(reach(a0), a0, hi), p(reach(a1), a1, hi), p(r, a1, hi)], "wall")
    even = [-math.pi / 2 + math.pi * i / sides for i in range(sides + 1)]

    def shell(q):
        return [[(x + q * math.cos(e) * math.cos(a), y + q * math.cos(e) * math.sin(a), spring + q * math.sin(e)) for a in even] for e in (math.pi / 2 * 0.999 * k / 6 for k in range(7))]
    s.sheet(shell(radius + 0.12), shell(radius - 0.03), inside or "wall")


@_g()
def parth_tower(s, x0, y0, x1, y1, z0, z1, openings=(), roof=0.0, roof_color="#9a5a3c", cornice=0.0, dark="#2c2723"):
    """A square stair or bell tower. `openings` [side N/S/E/W, center from the wall's west or south end, width, foot, head]
    are dark arched recesses; `roof` is the height of a pyramid roof."""
    s.box(x0, y0, z0, x1, y1, z1, "wall")
    if cornice:
        s.box(x0 - cornice, y0 - cornice, z1 - 0.25, x1 + cornice, y1 + cornice, z1 + 0.01, "wall")
    for side, c, w, lo, hi in openings:
        r, n = w / 2, len(s.verts)
        s.prism([(c - r, lo), (c + r, lo)] + [(c + r * math.cos(math.pi * i / 6), hi - r + r * math.sin(math.pi * i / 6)) for i in range(7)], -0.012, 0.1, dark)
        s.verts[n:] = [{"S": (x0 + u, y0 + v, z), "N": (x0 + u, y1 - v, z), "W": (x0 + v, y0 + u, z), "E": (x1 - v, y0 + u, z)}[side] for u, v, z in s.verts[n:]]
    if roof:
        cx, cy, o = (x0 + x1) / 2, (y0 + y1) / 2, 0.25
        ring = [(x0 - o, y0 - o), (x1 + o, y0 - o), (x1 + o, y1 + o), (x0 - o, y1 + o)]
        s.solid([(*p, z1 + 0.02) for p in ring], [(cx + (px - cx) * 0.02, cy + (py - cy) * 0.02, z1 + roof) for px, py in ring], roof_color)


@_g()
def parth_minaret(s, x, y, z0, radius, balcony, top, cone, sides=12, foot=None, lead="#6d7478", broken=False):
    """A round minaret: an optional square `foot` [half width, height], the shaft, a balcony at `balcony`, a thinner
    upper shaft to `top` and a pointed cap `cone` high. `broken` ends it raggedly at `top`, without balcony or cap."""
    z = z0
    if foot:
        w, h = foot
        s.box(x - w, y - w, z0, x + w, y + w, z0 + h, "wall")
        s.lathe(x, y, [(w * 0.99, 0), (radius * 1.02, w * 0.5)], "wall", sides=sides, z=z0 + h - 0.004)
        z = z0 + h
    if broken:
        s.lathe(x, y, [(radius, 0), (radius * 0.97, top - z - 0.5), (radius * 0.7, top - z), (radius * 0.3, top - z - 0.4)], "wall", sides=sides, z=z)
        return
    s.lathe(x, y, [(radius, 0), (radius * 0.94, balcony - z - 0.7), (radius * 1.15, balcony - z - 0.45), (radius * 1.6, balcony - z - 0.12), (radius * 1.65, balcony - z)], "wall", sides=sides, z=z)
    for i in range(sides):  # the parapet
        q = [(x + r * math.cos(2 * math.pi * j / sides), y + r * math.sin(2 * math.pi * j / sides)) for r, j in ((radius * 1.52, i), (radius * 1.62, i), (radius * 1.62, i + 1), (radius * 1.52, i + 1))]
        s.solid([(*p, balcony - 0.01) for p in q], [(*p, balcony + 0.95) for p in q], "wall")
    s.lathe(x, y, [(radius * 0.8, 0), (radius * 0.76, top - balcony - 0.2), (radius * 0.9, top - balcony)], "wall", sides=sides, z=balcony - 0.004)
    s.lathe(x, y, [(radius * 0.98, 0), (radius * 0.9, 0.12), (0.05, cone)], lead, sides=sides, z=top + 0.006)
    s.lathe(x, y, [(0.02, 0), (0.13, 0.16), (0.02, 0.32), (0.03, 0.36), (0.02, 0.85)], "#b08d3c", sides=6, z=top + cone - 0.06)


def _pointed(m, half, z, n=5):
    """A pointed arch over [m - half, m + half] springing at z, from left to right."""
    R = 1.3 * half
    end = math.acos((R - half) / R)
    left = [(m - half + R - R * math.cos(end * i / n), z + R * math.sin(end * i / n)) for i in range(n + 1)]
    return left + [(2 * m - u, v) for u, v in left[-2::-1]]


@_g()
def parth_mosque(s, width, depth, wall_height, drum_height, dome_rise, porch, porch_height, thickness=0.8, roof_color="#a4583a", door=1.6, spring=2.9, dark="#2c2723"):
    """A small domed mosque: a square prayer room, an eight-sided drum, a tiled dome and on its south side a porch `porch`
    deep, with three pointed arches on two columns, a larger arch at each end and three small tiled domes. Its own origin
    is the room's corner at the left of the door seen from the porch; turn it with rotation_deg."""
    W, D, H, t, c = width, depth, wall_height, thickness, width / 2
    for box in ((0, D - t, 0, W, D, H), (0, t, 0, t, D - t, H), (W - t, t, 0, W, D - t, H), (0, 0, 0, c - door / 2, t, H), (c + door / 2, 0, 0, W, t, H),
                (c - door / 2, 0, 2.7, c + door / 2, t, H), (-0.12, 0.0, H, W + 0.12, D + 0.12, H + 0.16)):
        s.box(*box, "wall")
    s.box(c - door / 2, 0.25, 0, c + door / 2, 0.33, 2.7, "#5a4029")

    def opening(side, m, half, lo, hi):  # a dark arched window on side 0, 1 (x = 0, x = W) or 2 (the far wall)
        n = len(s.verts)
        s.prism([(m - half, lo), *_pointed(m, half, hi - 1.265 * half, 3), (m + half, lo)], -0.012, 0.06, dark)
        turn = (lambda u, v: (v, u), lambda u, v: (W - v, u), lambda u, v: (u, D - v))[side]
        s.verts[n:] = [(*turn(u, v), z) for u, v, z in s.verts[n:]]
    for side, long in ((0, D), (1, D), (2, W)):
        for k in range(4):
            opening(side, long * (k + 0.5) / 4, 0.5, 0.7, 2.6)
        opening(side, long / 2, 0.45, 3.9, 5.1)
    r, cx, cy, zt = min(W, D) / 2 * 0.98, W / 2, D / 2, H + 0.16 + drum_height
    n = len(s.verts)
    s.tube(0, 0, H + 0.16, zt, r, "wall", sides=8)
    s.tube(0, 0, zt, zt + 0.12, r + 0.1, "wall", sides=8)
    q = math.pi / 8
    s.verts[n:] = [(cx + x * math.cos(q) - y * math.sin(q), cy + x * math.sin(q) + y * math.cos(q), z) for x, y, z in s.verts[n:]]

    def cap(x, y, q, rise, z, sides, n):
        s.lathe(x, y, [(q * math.cos(math.pi / 2 * i / n), rise * math.sin(math.pi / 2 * i / n)) for i in range(n)] + [(0.03, rise)], roof_color, sides=sides, z=z)
    cap(cx, cy, r * 0.95, dome_rise, zt + 0.12, 20, 7)
    s.lathe(cx, cy, [(0.04, 0), (0.12, 0.18), (0.03, 0.4), (0.02, 1.0)], "#b08d3c", sides=6, z=zt + 0.08 + dome_rise)
    P, h, bay = porch, porch_height, (W - 1.0) / 3
    s.box(0, -P, -0.05, W, 0.0, 0.12, "wall")
    s.box(0, -P, 0.1, 0.55, -P + 0.55, spring, "wall")
    s.box(W - 0.55, -P, 0.1, W, -P + 0.55, spring, "wall")
    line = [(0, spring), (0.55, spring)]
    for i in range(3):
        m = 0.5 + (i + 0.5) * bay
        line += _pointed(m, bay / 2 - 0.22, spring)
        if i < 2:
            x = 0.5 + (i + 1) * bay
            s.tube(x, -P + 0.28, 0.1, spring - 0.3, 0.21, "wall", sides=12)
            s.box(x - 0.3, -P - 0.01, spring - 0.3, x + 0.3, -P + 0.57, spring + 0.002, "wall")
    line += [(W - 0.55, spring), (W, spring), (W, h), (0, h)]
    s.prism([p for i, p in enumerate(line) if i == 0 or math.dist(p, line[i - 1]) > 1e-4], -P, -P + 0.55, "wall")
    for x in (0, W - 0.55):  # the ends, one wide arch each
        n = len(s.verts)
        s.prism([(0, spring), (0.25, spring), *_pointed((P - 0.55) / 2, (P - 0.55) / 2 - 0.3, spring), (P - 0.8, spring), (P - 0.55, spring), (P - 0.55, h), (0, h)], 0, 0.55, "wall")
        s.verts[n:] = [(x + v, u - P + 0.55, z) for u, v, z in s.verts[n:]]
    s.box(0.02, -P + 0.02, h, W - 0.02, 0.0, h + 0.12, "wall")
    for i in range(3):
        cap(0.5 + (i + 0.5) * bay, -P / 2, min(bay, P) * 0.44, porch_height * 0.36, h + 0.11, 14, 5)
    s.solid([(-0.15, -P - 0.15, h - 0.02), (W + 0.15, -P - 0.15, h - 0.02), (W + 0.15, -P + 0.4, h + 0.13), (-0.15, -P + 0.4, h + 0.13)],
            [(-0.15, -P - 0.15, h + 0.08), (W + 0.15, -P - 0.15, h + 0.08), (W + 0.15, -P + 0.4, h + 0.23), (-0.15, -P + 0.4, h + 0.23)], roof_color)


# ---------------------------------------------------------------- ruin and restoration

@_g()
def parth_fallen(s, areas, seed=1):
    """Fallen marble lying about: each area is [x0, y0, x1, y1, floor, count, size] and gets that many tumbled blocks and
    column drums. Where each block lies is only a plausible scatter."""
    for n, (x0, y0, x1, y1, z, count, size) in enumerate(areas):
        for i in range(int(count)):
            q = [_rand(i, n, seed, k) for k in range(7)]
            x, y, a, tilt = x0 + (x1 - x0) * q[0], y0 + (y1 - y0) * q[1], q[2] * math.pi, (q[3] - 0.5) * 0.35
            first = len(s.verts)
            if q[6] > 0.72:  # a drum on its side
                r, tilt = size * (0.45 + 0.15 * q[4]), 0
                s.rod((-size * 0.45, 0, r * 0.93), (size * 0.45, 0, r * 0.93), r, "wall", sides=12)
            else:
                L, w, h = size * (0.6 + 0.6 * q[3]), size * (0.35 + 0.25 * q[4]), size * (0.25 + 0.25 * q[5])
                s.box(-L / 2, -w / 2, -0.05, L / 2, w / 2, h, "wall")
            c, d = math.cos(a), math.sin(a)
            s.verts[first:] = [(x + px * c - py * d, y + px * d + py * c, z + max(-0.05, pz + px * tilt)) for px, py, pz in s.verts[first:]]


@_g("metal")
def parth_scaffold(s, x0, y0, x1, y1, z0, z1, bay=2.4, lift=2.0, boards="#b58d5a", radius=0.035):
    """Steel-pipe scaffolding filling a box: standards, rails and a plank deck at each lift."""
    nx, ny, nz = (max(1, round(v)) for v in ((x1 - x0) / bay, (y1 - y0) / bay, (z1 - z0) / lift))
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            s.rod((x, y, z0), (x, y, z1 + 0.9), radius, "metal", sides=4)
    for k in range(1, nz + 1):
        z = z0 + (z1 - z0) * k / nz
        s.box(x0 + 0.05, y0 + 0.05, z, x1 - 0.05, y1 - 0.05, z + 0.05, boards)
        for h in (0.45, 0.85) if k == nz else (0.85,):
            for y in (y0, y1):
                s.rod((x0, y, z + h), (x1, y, z + h), radius, "metal", sides=4)
            for x in (x0, x1):
                s.rod((x, y0, z + h + 0.08), (x, y1, z + h + 0.08), radius, "metal", sides=4)


@_g("metal")
def parth_crane(s, x, y, z0, mast, jib, heading=0, tail=3.0, luff=0, width=0.8, color="#d8d4c8"):
    """A lattice crane: a square mast on a base and a jib `jib` long toward `heading` (degrees from +x), raised by `luff` degrees."""
    def lattice(p, q, half, side, up, n):
        rails = [(-1, -1), (1, -1), (1, 1), (-1, 1)]

        def at(t, r):
            return tuple(p[k] + (q[k] - p[k]) * t + half * (r[0] * side[k] + r[1] * up[k]) for k in range(3))
        for m, r in enumerate(rails):
            s.rod(at(0, r), at(1, r), 0.05, color, sides=4)
            for i in range(n):
                p0, p1 = (r, rails[(m + 1) % 4])[::1 if i % 2 else -1]
                s.rod(at(i / n, p0), at((i + 1) / n, p1), 0.028, color, sides=3)
    c, d, l, top = math.cos(math.radians(heading)), math.sin(math.radians(heading)), math.radians(luff), z0 + mast
    s.box(x - 1.2, y - 1.2, z0, x + 1.2, y + 1.2, z0 + 0.5, "#8d8a83")
    lattice((x, y, z0 + 0.5), (x, y, top), width / 2, (1, 0, 0), (0, 1, 0), max(2, round(mast / width / 1.2)))
    tip = (x + c * jib * math.cos(l), y + d * jib * math.cos(l), top + jib * math.sin(l))
    lattice((x, y, top), tip, width * 0.35, (-d, c, 0), (-math.sin(l) * c, -math.sin(l) * d, math.cos(l)), max(2, round(jib / width / 1.2)))
    if tail:
        ex, ey = x - c * tail, y - d * tail
        lattice((x, y, top), (ex, ey, top), width * 0.35, (-d, c, 0), (0, 0, 1), max(1, round(tail / width)))
        s.box(ex - 0.6, ey - 0.6, top - 1.0, ex + 0.6, ey + 0.6, top + 0.4, "#8d8a83")
    hx, hy, hz = (o + (t - o) * 0.75 for o, t in zip((x, y, top), tip))
    s.rod((hx, hy, hz), (hx, hy, z0 + mast * 0.55), 0.02, "#33302c", sides=3)
