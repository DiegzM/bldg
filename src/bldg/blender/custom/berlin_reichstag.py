"""The Reichstag building, Berlin (berlin-reichstag): this building's own generators.

Model axes, sizes and dates all come from the components: nothing here is a fact about the building. A run goes from `a` to `b` ([x, y]) with its
outside on the right-hand side. Parts that stand several times (towers, bays, courts) are drawn round their own middle and placed by the
component's position and turn, so the file holds them once. Whatever is laid on a surface stands at least 6 mm proud of it.
"""
import math

from ..generators import generator

B = "berlin-reichstag"
GLASS, SKY, DARK, IRON, STEEL = "#232a2e", "~#c9d3d8", "#1d1a18", "#3a3a38", "#4a4f4c"
TAU = 2 * math.pi


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


def _run(s, start, a, b):
    """What was drawn since `start` along x (outside at y = 0, facing -y) goes to the line from a to b."""
    length = math.dist(a[:2], b[:2])
    c, n = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    s.verts[start:] = [(a[0] + x * c - y * n, a[1] + x * n + y * c, z) for x, y, z in s.verts[start:]]


def _bare(s, first, *planes):
    """Drop the faces drawn since face `first` that lie wholly in one of the planes (axis, value): backs and ends nobody can see."""
    keep = [i for i in range(first, len(s.faces)) if not any(all(abs(s.verts[v][axis] - at) < 1e-6 for v in s.faces[i]) for axis, at in planes)]
    wraps = {first + n: s.wraps[i] for n, i in enumerate(keep) if i in s.wraps}
    for i in range(first, len(s.faces)):
        s.wraps.pop(i, None)
    s.faces[first:], s.mats[first:] = [s.faces[i] for i in keep], [s.mats[i] for i in keep]
    s.wraps.update(wraps)


def _turned(s, x, y, profile, mat, sides, z):
    """A small turned part without its hidden ends, shaded round, so few sides are enough."""
    first = len(s.faces)
    s.lathe(x, y, profile, mat, sides=sides, z=z)
    _bare(s, first, (2, z + profile[0][1]), (2, z + profile[-1][1]))
    for i in range(first, len(s.faces)):
        s.wraps[i] = {}


def _stick(s, p, q, r, mat, sides=4):
    """A thin round stick from p to q without ends, shaded round."""
    d = [b - a for a, b in zip(p, q)]
    n = math.sqrt(sum(v * v for v in d))
    if n < 1e-6:
        return
    d = [v / n for v in d]
    side = (d[1], -d[0], 0.0) if abs(d[2]) < 0.9 else (0.0, d[2], -d[1])
    n = math.sqrt(sum(v * v for v in side))
    u = [v / n for v in side]
    w = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
    base = len(s.verts)
    for c in (p, q):
        s.verts += [tuple(c[i] + r * (math.cos(t) * u[i] + math.sin(t) * w[i]) for i in range(3)) for t in (2 * math.pi * k / sides for k in range(sides))]
    for k in range(sides):
        j = (k + 1) % sides
        s.faces.append((base + k, base + j, base + sides + j, base + sides + k))
        s.mats.append(mat)
        s.wraps[len(s.faces) - 1] = {}


def _hole(o, grow=0.0):
    """The edge of an opening from its lower left corner up, over and down to the lower right.

    `top`: "flat", "round" (a half circle), "seg" (a flatter arc that rises `rise`) or "full" (a circle).
    """
    at, h, z0, z1 = o["at"], o["w"] / 2 + grow, o["sill"] - grow, o["head"] + grow
    kind, n = o.get("top", "flat"), 14 if o["w"] > 1.3 else 8
    if kind == "flat":
        return [(at - h, z0), (at - h, z1), (at + h, z1), (at + h, z0)]
    if kind == "full":
        c = (o["sill"] + o["head"]) / 2
        return [(at - h * math.cos(t), c + h * math.sin(t)) for t in (2 * math.pi * i / 20 for i in range(20))]
    if kind == "round":
        return [(at - h, z0)] + [(at - h * math.cos(math.pi * i / n), z1 - h + h * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(at + h, z0)]
    rise = o.get("rise", 0.12 * o["w"])
    r = (h * h + rise * rise) / (2 * rise)
    half = math.asin(min(1, h / r))
    return [(at - h, z0)] + [(at + r * math.sin(t), z1 - r + r * math.cos(t)) for t in (-half + half * i / 4 for i in range(9))] + [(at + h, z0)]


def _footed(o, grow, z):
    """The edge of an opening that stands on the floor at z."""
    return [(x, max(v, z)) for x, v in _hole(o, grow)]


def _ring(s, outer, inner, y0, y1, mat, closed=True, hide=None):
    """The band between two outlines with the same number of points, from y0 to y1: window frames, arch rings.
    `hide` leaves out a side nobody sees: "outer" or "back"."""
    gone = {"outer": (2, 0), "back": (3, 2)}.get(hide)
    n, base = len(outer), len(s.verts)
    s.verts += [(x, y, z) for r, y in ((outer, y0), (inner, y0), (outer, y1), (inner, y1)) for x, z in r]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for p, q in ((0, 1), (1, 3), (3, 2), (2, 0)):
            if (p, q) == gone:
                continue
            s.faces.append((base + p * n + i, base + p * n + j, base + q * n + j, base + q * n + i))
            s.mats.append(mat)
    if not closed:
        for i in (0, n - 1):
            s.faces.append((base + i, base + n + i, base + 3 * n + i, base + 2 * n + i))
            s.mats.append(mat)


def _flat(s, pts, y0, y1, mat):
    s.solid([(x, y0, z) for x, z in pts], [(x, y1, z) for x, z in pts], mat)


def _pane(s, pts, y, mat, back=False):
    """One face of glass at y in the outline `pts`, seen from outside (or, with `back`, from the room)."""
    ccw = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) > 0
    base, n = len(s.verts), len(pts)
    s.verts += [(x, y, z) for x, z in pts]
    s.faces.append(tuple(base + i for i in (range(n) if ccw != back else range(n - 1, -1, -1))))
    s.mats.append(mat)


def _bar(s, p, q, w, y0, y1, mat="trim"):
    """A flat bar in the wall's plane from p to q ([x, z])."""
    d = math.dist(p, q) or 1
    n = (-(q[1] - p[1]) / d * w / 2, (q[0] - p[0]) / d * w / 2)
    _flat(s, [(p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1]), (q[0] - n[0], q[1] - n[1]), (p[0] - n[0], p[1] - n[1])], y0, y1, mat)


def _quads(s, mat, *quads):
    for q in quads:
        base = len(s.verts)
        s.verts += list(q)
        s.faces.append(tuple(range(base, base + len(q))))
        s.mats.append(mat)


def _shelf(s, x0, x1, y0, z0, z1, mat, y=0.0, under=True):
    """A band on a wall's face without its back: front, ends, top and underside."""
    first = len(s.faces)
    s.box(x0, y0, z0, x1, y, z1, mat)
    _bare(s, first, (1, y), *(() if under else ((2, z0), (2, z1))))


def _strip(s, rings, mat, closed=True):
    """Smooth faces between matching rings of points: one ring above the other."""
    n, base = len(rings[0]), len(s.verts)
    for ring in rings:
        s.verts += [tuple(p) for p in ring]
    for k in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            s.wraps[len(s.faces)] = {}
            s.faces.append((base + k * n + i, base + k * n + j, base + (k + 1) * n + j, base + (k + 1) * n + i))
            s.mats.append(mat)


def _spin(s, profile, mat, n=72, a0=0.0, a1=360.0, x=0.0, y=0.0, closed=False, wave=None, soft=35, tile=0.0):
    """An outline [(radius, z), ...] carried round (x, y) from angle a0 to a1. Shaded smooth round the ring; the outline's own corners
    stay sharp unless they turn less than `soft` degrees. `closed` joins its end to its start and caps a part ring."""
    full = a1 - a0 > 359.9
    turns = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n if full else n + 1)]
    pts = [tuple(p) for p in profile] + ([tuple(profile[0])] if closed else [])
    lines, line, along = [], [0], [0.0]
    for p, q in zip(pts, pts[1:]):
        along.append(along[-1] + math.dist(p, q))
    for k in range(1, len(pts)):
        line.append(k)
        if k == len(pts) - 1:
            lines.append(line)
            break
        a, b = (pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]), (pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1])
        c = (a[0] * b[0] + a[1] * b[1]) / ((math.hypot(*a) * math.hypot(*b)) or 1)
        if c < math.cos(math.radians(soft)):
            lines.append(line)
            line = [k]
    for line in lines:
        base, m, first = len(s.verts), len(turns), len(s.faces)
        s.verts += [(x + pts[k][0] * math.cos(t), y + pts[k][0] * math.sin(t), pts[k][1]) for k in line for t in turns]
        big = max(pts[k][0] for k in line)
        for u in range(len(line) - 1):
            for i in range(m if full else m - 1):
                j = (i + 1) % m
                f = (base + u * m + i, base + u * m + j, base + (u + 1) * m + j, base + (u + 1) * m + i)
                if tile:
                    d = TAU * big / 360 * (a1 - a0) / n
                    s.wraps[len(s.faces)] = {f[0]: (i * d, along[line[u]]), f[1]: ((i + 1) * d, along[line[u]]), f[2]: ((i + 1) * d, along[line[u + 1]]), f[3]: (i * d, along[line[u + 1]])}
                else:
                    s.wraps[len(s.faces)] = {}
                s.faces.append(f)
                s.mats.append(mat)
    if closed and not full:
        for t in (turns[0], turns[-1]):
            base = len(s.verts)
            s.verts += [(x + r * math.cos(t), y + r * math.sin(t), z) for r, z in profile]
            s.faces.append(tuple(range(base, base + len(profile))))
            s.mats.append(mat)


def _out(s, start, deg, r, x=0.0, y=0.0):
    """What was drawn since `start` facing -y (at y = 0) now stands `r` from (x, y) in the direction `deg`, facing away from it."""
    c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    s.verts[start:] = [(x + (r - v) * c - u * n, y + (r - v) * n + u * c, z) for u, v, z in s.verts[start:]]


def _in(s, start, deg, r, x=0.0, y=0.0):
    """The same, facing (x, y)."""
    c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    s.verts[start:] = [(x + (r + v) * c + u * n, y + (r + v) * n - u * c, z) for u, v, z in s.verts[start:]]


def _legs(path, closed=False):
    loop = path + path[:1] if closed else path
    return list(zip(loop, loop[1:]))


def _capital(s, x, y, z, r, h, mat, turn=0.0, fine=False):
    """A plain Corinthian capital: a flaring bell, two rows of leaves drawn as scalloped skirts, corner scrolls and a hollow-sided slab."""
    start = len(s.verts)
    n = 16
    def skirt(z0, z1, off, r0, wide):
        rings = []
        for up, tip, base in ((0.0, 0.0, 0.0), (0.62, 0.07, 0.03), (1.0, wide, 0.02)):
            ring = []
            for k in range(n):
                on = (k % 2) == off
                rr = r * (r0 + (tip if on else base))
                zz = h * (z0 + (z1 - z0) * (up if on else up * 0.72))
                ring.append((rr * math.cos(TAU * k / n), rr * math.sin(TAU * k / n), zz))
            rings.append(ring)
        _strip(s, rings, mat)
    _spin(s, [(r * 0.95, -0.004), (r * 0.95, h * 0.55), (r * 1.22, h * 0.87)], mat, n=8)
    skirt(0.0, 0.42, 0, 1.0, 0.4)
    skirt(0.2, 0.76, 1, 1.04, 0.56)
    for k in range(4):
        first = len(s.verts)
        s.solid([(r * 1.0, -r * 0.13, h * 0.6), (r * 1.55, -r * 0.13, h * 0.66), (r * 1.55, r * 0.13, h * 0.66), (r * 1.0, r * 0.13, h * 0.6)],
                [(r * 1.12, -r * 0.13, h * 0.89), (r * 1.62, -r * 0.13, h * 0.89), (r * 1.62, r * 0.13, h * 0.89), (r * 1.12, r * 0.13, h * 0.89)], mat)
        a = TAU * (k + 0.5) / 4
        s.verts[first:] = [(u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a), w) for u, v, w in s.verts[first:]]
    slab, reach = [], r * 1.78
    for k in range(4):
        a = TAU * (k + 0.5) / 4
        p, q = (reach * math.cos(a), reach * math.sin(a)), (reach * math.cos(a + TAU / 4), reach * math.sin(a + TAU / 4))
        for t in (0.06, 0.5, 0.94):
            sag = 1 - 0.6 * t * (1 - t)
            slab.append(((p[0] + (q[0] - p[0]) * t) * sag, (p[1] + (q[1] - p[1]) * t) * sag))
    s.solid([(u, v, h * 0.87) for u, v in slab], [(u, v, h) for u, v in slab], mat)
    c, e = math.cos(turn), math.sin(turn)
    s.verts[start:] = [(x + u * c - v * e, y + u * e + v * c, z + w) for u, v, w in s.verts[start:]]


def _column(s, x, y, z0, z1, r, mat, sides=12, order="corinthian", flutes=0, turn=0.0, top=0.86, plinth=True):
    """A column with a molded base; `order` corinthian or doric/tuscan. `flutes` draws grooves as alternating radii."""
    base, cap = r * 1.0, (r * 2.35 if order == "corinthian" else r * 1.0)
    if plinth:
        start, k = len(s.verts), r * 1.38
        first = len(s.faces)
        s.box(-k, -k, z0, k, k, z0 + base * 0.34, mat)
        _bare(s, first, (2, z0))
        c, e = math.cos(turn), math.sin(turn)
        s.verts[start:] = [(x + u * c - v * e, y + u * e + v * c, w) for u, v, w in s.verts[start:]]
    _spin(s, [(r * 1.34, z0 + base * 0.33), (r * 1.38, z0 + base * 0.5), (r * 1.14, z0 + base * 0.66), (r * 1.22, z0 + base * 0.86), (r * 1.02, z0 + base)], mat, n=sides, x=x, y=y, soft=100)
    lo, hi = z0 + base, z1 - cap
    if flutes:
        rings = []
        for t in (0.0, 0.4, 1.0):
            q, ring = r * (1 - (1 - top) * t ** 1.6), []
            for i in range(flutes * 2):
                g = TAU * i / (flutes * 2)
                ring.append((x + q * (1.0 if i % 2 else 0.93) * math.cos(g), y + q * (1.0 if i % 2 else 0.93) * math.sin(g), lo + (hi - lo) * t))
            rings.append(ring)
        _strip(s, rings, mat)
    else:
        _spin(s, [(r, lo - 0.01), (r * (1 - (1 - top) * 0.23), lo + (hi - lo) * 0.4), (r * top, hi)], mat, n=sides, x=x, y=y)
    q = r * top
    if order == "corinthian":
        _capital(s, x, y, hi, q, cap, mat, turn)
    else:
        _spin(s, [(q, hi - 0.01), (q * 1.12, hi + cap * 0.08), (q, hi + cap * 0.16), (q, hi + cap * 0.4), (q * 1.32, hi + cap * 0.68)], mat, n=sides, x=x, y=y, soft=60)
        k = q * 1.36
        s.box(x - k, y - k, hi + cap * 0.66, x + k, y + k, z1, mat)


def _pil(s, x, w, d, z0, z1, mat, order="corinthian", back=0.02, base=True, fine=True):
    """A flat pilaster facing -y at the distance x along a run, its back open and tucked into the wall."""
    b, cap = (w * 0.5 if base else 0.0), (w * 1.22 if order == "corinthian" else w * 0.42)
    if base:
        _shelf(s, x - w * 0.66, x + w * 0.66, -d - w * 0.16, z0, z0 + b * 0.4, mat, back, under=False)
        _shelf(s, x - w * 0.58, x + w * 0.58, -d - w * 0.08, z0 + b * 0.4, z0 + b, mat, back)
    _shelf(s, x - w / 2, x + w / 2, -d, z0 + b, z1 - cap, mat, back, under=False)
    c = z1 - cap
    if order != "corinthian":
        _shelf(s, x - w * 0.53, x + w * 0.53, -d - w * 0.03, c, c + cap * 0.55, mat, back)
        _shelf(s, x - w * 0.64, x + w * 0.64, -d - w * 0.14, c + cap * 0.55, z1, mat, back)
        for k in range(6 if fine else 0):  # the fillets between the flutes
            u = x + w * 0.44 * (k / 2.5 - 1)
            _shelf(s, u - w * 0.028, u + w * 0.028, -d - 0.035, z0 + b + 0.1, c - 0.1, mat, 0.0)
        return
    q = len(s.verts)  # the bell, wider at its top
    s.verts += [(x - w * 0.48, back, c), (x - w * 0.48, -d - 0.01, c), (x + w * 0.48, -d - 0.01, c), (x + w * 0.48, back, c)]
    s.verts += [(x - w * 0.6, back, c + cap * 0.87), (x - w * 0.6, -d - w * 0.1, c + cap * 0.87), (x + w * 0.6, -d - w * 0.1, c + cap * 0.87), (x + w * 0.6, back, c + cap * 0.87)]
    s.faces += [(q + i, q + i + 1, q + i + 5, q + i + 4) for i in range(3)]
    s.mats += [mat] * 3
    for n, lo, hi, out in ((3, 0.0, 0.44, 0.24), (4, 0.3, 0.78, 0.32)) if fine else ((3, 0.1, 0.7, 0.3),):
        for k in range(n):
            u, h = x + w * 1.02 * ((k + 0.5) / n - 0.5), w * 0.5 / n * 0.94
            f = -d - 0.012 - w * 0.1 * lo
            _quads(s, mat, [(u - h, f, c + cap * lo), (u + h, f, c + cap * lo), (u + h * 0.7, f - w * out, c + cap * hi), (u - h * 0.7, f - w * out, c + cap * hi)],
                   [(u - h * 0.7, f - w * out, c + cap * hi), (u + h * 0.7, f - w * out, c + cap * hi), (u, f - w * out * 1.1, c + cap * (hi - 0.13))])
    _shelf(s, x - w * 0.76, x + w * 0.76, -d - w * 0.24, c + cap * 0.87, z1, mat, back)
    for e in (-1, 1) if fine else ():
        _shelf(s, x + e * w * 0.6 - w * 0.09, x + e * w * 0.6 + w * 0.09, -d - w * 0.21, c + cap * 0.66, c + cap * 0.88, mat, back, under=True)


def _figure(s, x, y, z, h, mat, turn=0.0, lean=0.0, sit=False, arm=0):
    """A draped stand-in for a carved figure: robe, chest, head and one or two arms. No likeness of any known statue is claimed."""
    start = len(s.verts)
    w = h * 0.13
    if sit:
        _spin(s, [(w * 1.5, 0), (w * 1.35, h * 0.35), (w * 0.95, h * 0.45), (w * 1.1, h * 0.72), (w * 0.45, h * 0.8)], mat, n=7, soft=100)
        s.box(-w * 0.8, -w * 2.6, 0, w * 0.8, -w * 0.4, h * 0.42, mat)
    else:
        _spin(s, [(w * 1.35, 0), (w * 1.05, h * 0.28), (w * 1.15, h * 0.5), (w * 0.85, h * 0.6), (w * 1.2, h * 0.78), (w * 0.42, h * 0.84)], mat, n=7, soft=100)
    _spin(s, [(w * 0.4, h * 0.82), (w * 0.56, h * 0.9), (w * 0.45, h * 0.97), (0.001, h)], mat, n=6, soft=100)
    for e in (-1, 1):
        up = arm == e or arm == 2
        _stick(s, (e * w * 1.05, 0, h * 0.77), (e * w * (2.1 if up else 1.35), -w * 0.7, h * (0.95 if up else 0.48)), w * 0.32, mat, 4)
    c, n, g = math.cos(turn), math.sin(turn), math.tan(lean)
    s.verts[start:] = [(x + (u + w_ * g) * c - v * n, y + (u + w_ * g) * n + v * c, z + w_) for u, v, w_ in s.verts[start:]]


def _edge(o, grow=0.0):
    """`_hole`, plus "half": a half circle standing on its sill (the great lunettes)."""
    if o.get("top") != "half":
        return _hole(o, grow)
    r, n = o["w"] / 2 + grow, o.get("n", 24)
    z = o["sill"] - grow
    a = math.asin(max(-1.0, min(1.0, -grow / r)))
    k = (o["head"] - o["sill"] + grow) / (r + grow) if r + grow else 1.0  # a flatter or taller arc when head - sill is not the radius
    return [(o["at"] - r * math.cos(t), z + grow + (r * math.sin(t)) * (k if t > 0 and t < math.pi else 1.0)) for t in (a + (math.pi - 2 * a) * i / n for i in range(n + 1))]


def _plate(s, outer, holes, f, g, mat, inner=None, reveal=None):
    """A flat plate with holes: `f(u, v)` places its front, `g(u, v)` its back (None for no back)."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    rings = [[p for n, p in enumerate(r) if math.dist(p, r[n - 1]) > 1e-6] for r in [outer, *holes]]
    tri = tessellate_polygon([[Vector((u, v, 0)) for u, v in r] for r in rings])

    def area(r):
        return abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, r[1:] + r[:1]))) / 2
    flat = [p for r in rings for p in r]
    drawn, meant = sum(area([flat[i] for i in t]) for t in tri), area(rings[0]) - sum(map(area, rings[1:]))
    if abs(drawn - meant) > 0.01 * meant:
        raise ValueError(f"openings overlap each other or the edge ({drawn:.2f} of {meant:.2f} square meters drawn)")
    base, n = len(s.verts), len(flat)
    s.verts += [tuple(f(*p)) for p in flat]
    s.faces += [tuple(base + i for i in t) for t in tri]
    s.mats += [mat] * len(tri)
    if g is None:
        return
    s.verts += [tuple(g(*p)) for p in flat]
    if inner != "none":
        s.faces += [tuple(base + n + i for i in t) for t in tri]
        s.mats += [inner or mat] * len(tri)
    first = 0
    for k, r in enumerate(rings):
        for i in range(len(r)):
            j = (i + 1) % len(r)
            s.faces.append((base + first + i, base + first + j, base + n + first + j, base + n + first + i))
            s.mats.append((reveal or mat) if k else mat)
        first += len(r)


@_g("wall")
def brt_wall(s, a, b, z0, z1, t, openings=(), inside=None, reveal=None, top=None, back=True):
    """A straight wall from `a` to `b`, `t` thick, with real openings {"at", "w", "sill", "head", "top": flat | round | seg | full | half}.
    `inside` is the tone of its room side (`back` false leaves that side out); `top` lists [x, z] from left to right for a gable."""
    start, length = len(s.verts), math.dist(a, b)
    line = [tuple(p) for p in reversed(top)] if top else [(length, z1), (0, z1)]
    low, holes, ring = [], [], [(0, z0)]
    for o in sorted(openings, key=lambda o: o["at"]):
        (low if o["sill"] <= z0 + 0.02 else holes).append(o)
    for o in low:  # openings that stand on the foot cut the edge
        ring += _edge({**o, "sill": z0})
    ring += [(length, z0)] + [p for p in line if p[1] > z0 + 1e-6]
    _plate(s, ring, [_edge(o) for o in holes], lambda u, v: (u, 0, v), lambda u, v: (u, t, v), "wall", inside if back else "none", reveal)
    _run(s, start, a, b)


@_g("trim")
def brt_windows(s, runs, deep=0.35, frame=0.12, bar=0.05, glass=GLASS, tone="trim", case=0.0, proud=0.08, lit=False, stone=None):
    """Windows and doors set into the openings of a wall: `runs` are {"a", "b", "openings"}. An opening may add "panes" [across, up],
    "door": a leaf tone, "case": the width of a stone frame round it, "ledge": the height of its sill. `lit` draws the pane from the room side too."""
    stone = stone or "trim"
    for run in runs:
        begin = len(s.verts)
        for o in run["openings"]:
            if not o.get("fill", True):
                continue
            start, at, kind, h = len(s.verts), o["at"], o.get("top", "flat"), o["w"] / 2
            o = {**o, "at": 0.0}
            lo, hi, y = o["sill"], o["head"], deep + 0.055
            n = len(_edge(o))
            base = len(s.verts)
            s.verts += [(x, deep, z) for x, z in _edge(o, 0.012)] + [(x, deep, z) for x, z in _edge(o, -frame)]
            for i in range(n):
                j = (i + 1) % n
                s.faces.append((base + i, base + j, base + n + j, base + n + i))
                s.mats.append(tone)
            _pane(s, _edge(o, -frame + 0.01), y, o.get("door") or glass)
            if lit:
                _pane(s, _edge(o, -frame + 0.01), y + 0.05, SKY, back=True)
            w, u, v = h - frame, lo + frame, hi - frame
            spring = v - w if kind == "round" else v
            across, up = o.get("panes", (2, 4))
            for i in range(1, across):
                x = -w + 2 * w * i / across
                _quads(s, tone, [(x - bar / 2, y - 0.03, u), (x + bar / 2, y - 0.03, u), (x + bar / 2, y - 0.03, spring), (x - bar / 2, y - 0.03, spring)])
            for j in range(1, up + (kind == "round")):
                z = u + (spring - u) * j / up
                _quads(s, tone, [(-w, y - 0.037, z - bar / 2), (w, y - 0.037, z - bar / 2), (w, y - 0.037, z + bar / 2), (-w, y - 0.037, z + bar / 2)])
            c = o.get("case", case)
            if c:
                foot = o.get("foot", False)
                outer, inner = (_footed(o, c, lo), _footed(o, -0.01, lo)) if foot else (_edge(o, c), _edge(o, -0.01))
                _ring(s, outer, inner, -proud, 0.01, stone, closed=not foot, hide="back")
            if o.get("ledge"):
                _shelf(s, -h - c - 0.12, h + c + 0.12, -proud - 0.12, lo - c - o["ledge"], lo - c - 0.004, stone)
            s.verts[start:] = [(x + at, v_, w_) for x, v_, w_ in s.verts[start:]]
        _run(s, begin, run["a"], run["b"])


@_g("wall")
def brt_courses(s, runs, z0, z1, n, out=0.06, joint=0.06, block=0.0):
    """Raised stone courses with sunk joints on each of `runs` {"a", "b", "openings", "ends": [first, last inset]}."""
    h = (z1 - z0) / n
    for run in runs:
        start, length = len(s.verts), math.dist(run["a"], run["b"])
        e0, e1 = run.get("ends", (0, 0))
        for k in range(n):
            u, v = z0 + k * h + (joint / 2 if k else 0.0), z0 + (k + 1) * h - joint / 2
            free, x = [], e0
            for o in sorted(run.get("openings", ()), key=lambda o: o["at"]):
                g = o.get("clear", 0.0)
                if o["sill"] - g < v and o["head"] + g > u:
                    free.append((x, o["at"] - o["w"] / 2 - g))
                    x = max(x, o["at"] + o["w"] / 2 + g)
            free.append((x, length - e1))
            for p, q in free:
                if q - p < 0.1:
                    continue
                m = max(1, round((q - p) / block)) if block else 1
                for i in range(m):
                    x0, x1 = p + (q - p) * i / m + (joint / 2 if i else 0), p + (q - p) * (i + 1) / m - (joint / 2 if i < m - 1 else 0)
                    _quads(s, "wall", [(x0, -out, u), (x1, -out, u), (x1, -out, v), (x0, -out, v)], [(x0, -out, v), (x1, -out, v), (x1, 0.01, v), (x0, 0.01, v)])
                    for e in (x0, x1):
                        _quads(s, "wall", [(e, -out, u), (e, 0.01, u), (e, 0.01, v), (e, -out, v)])
        _run(s, start, run["a"], run["b"])


def _ionic(s, x, y, z, r, h, mat, turn=0.0):
    """A plain Ionic capital: a cushion, two scroll rolls front to back and a thin slab."""
    start, first = len(s.verts), len(s.faces)
    _spin(s, [(r, -0.01), (r * 1.12, h * 0.3), (r * 1.2, h * 0.62)], mat, n=10, soft=100)
    for e in (-1, 1):
        ring = [(e * r * 1.18 + r * 0.42 * math.cos(TAU * k / 8), h * 0.42 + r * 0.42 * math.sin(TAU * k / 8)) for k in range(8)]
        s.solid([(p, -r * 1.12, q) for p, q in ring], [(p, r * 1.12, q) for p, q in ring], mat)
    k = r * 1.34
    s.box(-k, -k, h * 0.62, k, k, h, mat)
    c, e = math.cos(turn), math.sin(turn)
    s.verts[start:] = [(x + u * c - v * e, y + u * e + v * c, z + w) for u, v, w in s.verts[start:]]


def _order(s, x, y, z0, z1, r, mat, sides, order, flutes, turn, top, block):
    if block:
        k = r * 1.336
        s.box(x - k, y - k, z0, x + k, y + k, z0 + block, mat)
    if order != "ionic":
        _column(s, x, y, z0 + block, z1, r, mat, sides, order, flutes, turn, top)
        return
    cap = r * 0.95
    zb, k = z0 + block, r * 1.36
    s.box(x - k, y - k, zb, x + k, y + k, zb + r * 0.3, mat)
    _spin(s, [(r * 1.32, zb + r * 0.29), (r * 1.34, zb + r * 0.5), (r * 1.12, zb + r * 0.65), (r * 1.2, zb + r * 0.85), (r, zb + r)], mat, n=sides, x=x, y=y, soft=100)
    _spin(s, [(r, zb + r - 0.01), (r * (1 - (1 - top) * 0.25), zb + (z1 - zb) * 0.42), (r * top, z1 - cap)], mat, n=sides, x=x, y=y)
    _ionic(s, x, y, z1 - cap, r * top, cap, mat, turn)


@_g("trim")
def brt_columns(s, at, z0, z1, radius, order="doric", sides=16, flutes=0, turn=0.0, top=0.84, block=0.0):
    """Free columns at each [x, y] of `at`: order doric (plain Roman), ionic or corinthian. `block` stands them on square pedestals."""
    for x, y in at:
        _order(s, x, y, z0, z1, radius, "trim", sides, order, flutes, math.radians(turn), top, block)


@_g("trim")
def brt_pilasters(s, runs, z0, z1, width, out=0.2, order="doric", base=True, fine=False):
    """Flat pilasters on walls: `runs` are {"a", "b", "at": distances, "wide": another width}."""
    for run in runs:
        start = len(s.verts)
        for x in run["at"]:
            _pil(s, x, run.get("wide", width), out, z0, z1, "trim", order, base=base, fine=fine)
        _run(s, start, run["a"], run["b"])


@_g("trim")
def brt_entablature(s, z, height, depth, path, closed=False, back=0.02, teeth=0, blocks=0, parts="full", face=0.0, inner=0.0):
    """An entablature, cornice or band along a `path`, projecting to its right. `parts` is "full" (architrave, frieze, cornice), "cornice", "band"
    or "coping". `teeth` spaces dentils, `blocks` mutules or modillions. `back` carries it that far behind the line; `inner` gives the back a cornice too."""
    path = [tuple(p[:2]) for p in path]
    d, h, f = depth, height, face
    t0 = t1 = m0 = m1 = 0
    if parts == "full":
        profile = [(f, 0), (f, 0.13 * h), (f + 0.05 * d, 0.13 * h), (f + 0.05 * d, 0.27 * h), (f + 0.13 * d, 0.27 * h), (f + 0.13 * d, 0.31 * h), (f + 0.01, 0.31 * h), (f + 0.01, 0.62 * h),
                   (f + 0.18 * d, 0.67 * h), (f + 0.24 * d, 0.78 * h), (f + 0.86 * d, 0.79 * h), (f + 0.86 * d, 0.89 * h), (f + d, h)]
        t0, t1, m0, m1 = 0.67, 0.75, 0.70, 0.785
    elif parts == "cornice":
        profile = [(f + 0.05 * d, 0), (f + 0.25 * d, 0.2 * h), (f + 0.28 * d, 0.45 * h), (f + 0.85 * d, 0.47 * h), (f + 0.85 * d, 0.74 * h), (f + d, h)]
        t0, t1, m0, m1 = 0.2, 0.42, 0.24, 0.46
    elif parts == "coping":
        profile = [(f + d, 0), (f + d, 0.75 * h), (f + 0.2 * d, h)]
    else:
        profile = [(f + d, 0), (f + d, h)]
    behind = [(-back, 0.0)]
    end = [(-back - inner, h), (-back - inner, 0.7 * h), (-back, 0.6 * h)] if inner else [(-back, h)]
    first = len(s.faces)
    s.sweep(behind + profile + end, [(*p, z) for p in path], "trim", closed=closed)
    for i in range(first, len(s.faces)):
        s.wraps.pop(i, None)
    for p, q in _legs(path, closed):
        length = math.dist(p, q)
        for step, v0, v1, y0, wide in ((teeth, t0, t1, 0.46, 0.55), (blocks, m0, m1, 0.76, 0.45)):
            n = int((length - 0.02) / step) if step else 0
            for k in range(n):
                x, start = length / 2 + (k - (n - 1) / 2) * step, len(s.verts)
                g, y1, u, v = step * wide / 2, -f - 0.15 * d, z + h * v0, z + h * v1
                q0 = -f - d * y0
                _quads(s, "trim", [(x - g, q0, u), (x + g, q0, u), (x + g, q0, v), (x - g, q0, v)], [(x - g, y1, u), (x + g, y1, u), (x + g, q0, u), (x - g, q0, u)],
                       [(x - g, y1, u), (x - g, q0, u), (x - g, q0, v), (x - g, y1, v)], [(x + g, q0, u), (x + g, y1, u), (x + g, y1, v), (x + g, q0, v)])
                _run(s, start, p, q)


@_g("trim")
def brt_balustrade(s, z, height, path, closed=False, posts=6.0, post=0.7, step=0.5, thick=0.34):
    """A stone parapet on a path: plinth, balusters, rail, and a pedestal at each corner and about every `posts` meters. `step` 0 closes it."""
    path, t = [tuple(p[:2]) for p in path], thick / 2
    legs = _legs(path, closed)
    for m, (p, q) in enumerate(legs):
        start, length = len(s.verts), math.dist(p, q)
        n = max(1, round(length / posts)) if posts else 1
        stops, first = [length * k / n for k in range(n + 1)], len(s.faces)
        s.box(0, -t, z, length, t, z + 0.17 * height, "trim")
        s.box(0, -t * 1.15, z + 0.84 * height, length, t * 1.15, z + height, "trim")
        _bare(s, first, (2, z), (0, 0), (0, length))
        if not step:
            first = len(s.faces)
            s.box(0, -t * 0.7, z + 0.16 * height, length, t * 0.7, z + 0.85 * height, "trim")
            _bare(s, first, (2, z + 0.16 * height), (2, z + 0.85 * height), (0, 0), (0, length))
        for u, v in zip(stops, stops[1:]) if step else ():
            lo, hi = u + post / 2, v - post / 2
            c = max(0, round((hi - lo) / step))
            for k in range(c):
                x, g = lo + (hi - lo) * (k + 0.5) / c, step * 0.21
                rings = [[(x + i * r, j * r, zz) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for zz, r in ((z + 0.165 * height, g * 0.7), (z + 0.38 * height, g), (z + 0.845 * height, g * 0.55))]
                _strip(s, rings, "trim")
        for d in stops if m == len(legs) - 1 and not closed else stops[:-1]:
            first = len(s.faces)
            s.box(d - post / 2, -t * 1.3, z - 0.008, d + post / 2, t * 1.3, z + height + 0.05, "trim")
            _bare(s, first, (2, z - 0.008))
        _run(s, start, p, q)


@_g("trim", "roof")
def brt_pediment(s, a, b, z, depth, rise, cornice=0.7, out=0.9, sunk=0.6, blocks=0, roof="#8f9390", figures=0, seed=1, floor=True):
    """A gable over a portico: the front runs from `a` to `b` (outside on the right) and its roof goes back `depth`. `figures` sets that many
    draped stand-ins in the tympanum, tallest in the middle; they claim no likeness of the real sculpture."""
    start, w = len(s.verts), math.dist(a, b)
    m, k = w / 2, rise / (w / 2 + out)
    top = z + rise
    first = len(s.faces)
    _flat(s, [(0.02, z - 0.01), (w - 0.02, z - 0.01), (m, z + (m - 0.02) * k)], sunk, sunk + 0.12, "trim")
    _bare(s, first, (1, sunk + 0.12))
    h = cornice
    s.box(0.02, sunk, z - h + 0.006, w - 0.02, depth - 0.03, z - 0.012, "trim")
    bar = [(-sunk - 0.05, -h), (0.05, -h), (0.25 * out, -0.7 * h), (0.3 * out, -0.55 * h), (0.86 * out, -0.53 * h), (0.86 * out, -0.25 * h), (out, 0.0), (-sunk - 0.05, 0.0)]
    s.sweep(bar, [(-out, 0, z + 0.02), (m, 0, top), (w + out, 0, z + 0.02)], "trim")
    if blocks:
        n = int(math.hypot(m, rise) / blocks)
        for g in (-1, 1):
            for i in range(1, n):
                x, zz = m + g * (m + out) * i / n, top - rise * i / n
                s.box(x - blocks * 0.2, -out * 0.76, zz - h * 0.78, x + blocks * 0.2, -out * 0.2, zz - h * 0.545, "trim")
    for g in (-1, 1):
        q = [(m, -out * 0.5), (m + g * (m + out * 0.97), -out * 0.5), (m + g * (m + out * 0.97), depth), (m, depth)]
        low = [(x, y, top - abs(x - m) * k + 0.03) for x, y in q]
        s.solid([(x, y, v - 0.16) for x, y, v in low], low, roof)
    if depth > sunk + 1:
        _flat(s, [(0.02, z), (w - 0.02, z), (m, top - out * k - 0.2)], depth - 0.12, depth - 0.02, "trim")
    for i in range(figures):
        u = -1 + 2 * (i + 0.5) / figures
        x = m + u * (m - 0.6)
        tall = ((m - abs(x - m)) * k - h * 0.2) * 0.93
        if tall < 0.45:
            continue
        r = math.sin((i + 1) * 12.9898 * seed) * 43758.5453 % 1
        want = min(tall, rise * 0.62)
        _figure(s, x, sunk - 0.32, z - h + 0.01, want, "trim", turn=(r - 0.5) * 0.7, lean=-u * 0.22 * r, sit=r > 0.62 and want > 0.8, arm=(-1, 0, 1, 0)[int(r * 4)])
    _run(s, start, a, b)


@_g("trim")
def brt_steps(s, a, b, z0, z1, n, go, cheeks=0.0, landing=None, cheek_top=0.25, stepped=True, inner=()):
    """A wide straight flight down from the line `a` to `b` (it goes down to its right), from z1 to z0 in `n` risers of tread `go`, solid to z0.
    `cheeks` is the width of the block walls beside it, `inner` distances of more of them; `landing` [riser number, depth] puts a rest in it.
    `stepped` cheeks go down in two level blocks, otherwise they slope."""
    start, w = len(s.verts), math.dist(a, b)
    rise, y = (z1 - z0) / n, 0.0
    marks = []
    for k in range(n - 1):
        d = go + (landing[1] if landing and landing[0] == k + 1 else 0.0)
        z = z1 - (k + 1) * rise
        _quads(s, "trim", [(0, -y, z), (w, -y, z), (w, -y, z + rise), (0, -y, z + rise)], [(0, -y - d, z), (w, -y - d, z), (w, -y, z), (0, -y, z)])
        for x in (0, w):
            _quads(s, "trim", [(x, -y - d, z0), (x, -y, z0), (x, -y, z), (x, -y - d, z)])
        y += d
        marks.append((y, z))
    _quads(s, "trim", [(0, -y, z0), (w, -y, z0), (w, -y, z0 + rise), (0, -y, z0 + rise)])
    spots = [(-cheeks, -0.006), (w + 0.006, w + cheeks)] + [(c - cheeks / 2, c + cheeks / 2) for c in inner] if cheeks else []
    for x0, x1 in spots:
        if stepped:
            half = y * 0.5
            zm = z1 - (z1 - z0) * 0.5 + cheek_top
            s.box(x0, -half, z0, x1, 0.01, z1 + cheek_top, "trim")
            s.box(x0, -y - go, z0, x1, -half - 0.001, zm, "trim")
        else:
            s.solid([(x0, 0.01, z0), (x1, 0.01, z0), (x1, -y - 0.4, z0), (x0, -y - 0.4, z0)],
                    [(x0, 0.01, z1 + cheek_top), (x1, 0.01, z1 + cheek_top), (x1, -y - 0.4, z0 + rise + cheek_top), (x0, -y - 0.4, z0 + rise + cheek_top)], "trim")
    _run(s, start, a, b)


@_g("trim")
def brt_figures(s, items):
    """Draped stand-ins for statues and groups: `items` [x, y, z, height, turn in degrees] with an optional sixth value 1 for a seated one."""
    for i, (x, y, z, h, turn, *sit) in enumerate(items):
        _figure(s, x, y, z, h, "trim", math.radians(turn), sit=bool(sit and sit[0]), arm=(1, 0, -1)[i % 3])


@_g("wall")
def brt_boxes(s, items, under=True):
    """Plain blocks [x0, y0, z0, x1, y1, z1], with a tone as an optional seventh value."""
    for x0, y0, z0, x1, y1, z1, *tone in items:
        f0 = len(s.faces)
        s.box(x0, y0, z0, x1, y1, z1, tone[0] if tone else "wall")
        if not under:
            _bare(s, f0, (2, z0))


@_g("wall")
def brt_floor(s, outline, z, thick, holes=(), under=None, edge=None, patches=(), curb=0.0):
    """A level floor or flat roof over an outline of [x, y] points, cut by `holes` (outlines). `under` is the tone of its ceiling side, `edge` of the
    holes' sides. `patches` [x0, y0, x1, y1, tone] are laid 8 mm proud on top (glass lenses, borders)."""
    _plate(s, [tuple(p) for p in outline], [[tuple(p) for p in h] for h in holes], lambda u, v: (u, v, z), lambda u, v: (u, v, z - thick), "wall", under, edge)
    for x0, y0, x1, y1, tone in patches:
        _quads(s, tone, [(x0, y0, z + 0.008), (x1, y0, z + 0.008), (x1, y1, z + 0.008), (x0, y1, z + 0.008)])


@_g("wall")
def brt_slope(s, items, thick=0.4, under=None):
    """Sloping floors and lean-to roofs: each item lists its upper corners [x, y, z]; the slab is `thick` deep below them."""
    for top in items:
        first = len(s.faces)
        s.solid([(x, y, z - thick) for x, y, z in top], [tuple(p) for p in top], "wall")
        if under:
            s.mats[first] = under


@_g("roof")
def brt_roof(s, rings, cap=None):
    """Roof slopes between rectangles from the eaves up: `rings` are [x0, y0, x1, y1, z]. The last may be a line (a ridge)."""
    pts = [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for x0, y0, x1, y1, z in rings]
    for low, up in zip(pts, pts[1:]):
        for i in range(4):
            j = (i + 1) % 4
            q = [low[i], low[j], up[j], up[i]]
            q = [p for k, p in enumerate(q) if math.dist(p, q[k - 1]) > 1e-6]
            if len(q) > 2:
                _quads(s, "roof", q)
    x0, y0, x1, y1, z = rings[-1]
    if x1 - x0 > 0.01 and y1 - y0 > 0.01:
        _quads(s, cap or "roof", pts[-1])


@_g("metal")
def brt_rails(s, runs, z, h=1.1, step=0.0, r=0.03, solid=None):
    """Plain metal railings round the openings of a floor: `runs` are paths of [x, y] (or [x, y, z]). `solid` fills them with a flat panel of that tone."""
    for run in runs:
        pts = [(p[0], p[1], p[2] if len(p) > 2 else z) for p in run]
        for p, q in zip(pts, pts[1:]):
            for up in (h, h * 0.5):
                _stick(s, (*p[:2], p[2] + up), (*q[:2], q[2] + up), r, "metal", 4)
            n = max(1, round(math.dist(p, q) / (step or 2.0)))
            for i in range(n + 1):
                c = [p[k] + (q[k] - p[k]) * i / n for k in range(3)]
                _stick(s, tuple(c), (c[0], c[1], c[2] + h), r * 0.9, "metal", 4)
            if solid:
                _quads(s, solid, [(*p[:2], p[2]), (*q[:2], q[2]), (*q[:2], q[2] + h * 0.94), (*p[:2], p[2] + h * 0.94)])


def _truss(s, low, up, wide, mat, flat=0.12, lace=0.07):
    """An open steel rib between two matching lines of points: flanges `wide` across, and zigzag lacing in between, all of flat bars.
    `wide` is a vector: the direction across the rib times its width."""
    h = [v / 2 for v in wide]
    n = len(low)
    for line in (low, up):
        _quads(s, mat, *[[tuple(p[i] - h[i] for i in range(3)), tuple(p[i] + h[i] for i in range(3)), tuple(q[i] + h[i] for i in range(3)), tuple(q[i] - h[i] for i in range(3))] for p, q in zip(line, line[1:])])
    for i in range(n - 1):
        for p, q in ((low[i], up[i + 1]), (up[i], low[i + 1])):
            d = [b - a for a, b in zip(low[i], low[i + 1])]
            m = math.sqrt(sum(v * v for v in d)) or 1
            d = [v / m * lace for v in d]
            _quads(s, mat, [tuple(p[k] - d[k] for k in range(3)), tuple(p[k] + d[k] for k in range(3)), tuple(q[k] + d[k] for k in range(3)), tuple(q[k] - d[k] for k in range(3))])


@_g("metal")
def brt_girders(s, runs, z, h=1.0, wide=0.35, panel=1.2):
    """Open steel girders under a floor or roof: `runs` are [x0, y0, x1, y1], their top at `z`."""
    for x0, y0, x1, y1 in runs:
        n = max(1, round(math.dist((x0, y0), (x1, y1)) / panel))
        pts = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
        d = math.dist((x0, y0), (x1, y1))
        across = (-(y1 - y0) / d * wide, (x1 - x0) / d * wide, 0.0)
        _truss(s, [(*p, z - h) for p in pts], [(*p, z) for p in pts], across, "metal")


@_g("metal")
def brt_frame(s, xs, ys, zs, size=0.45, skip=()):
    """A bare steel skeleton (the building while it came down): posts at every crossing of `xs` and `ys`, beams at each height of `zs` after the first."""
    g = size / 2
    out = {tuple(p) for p in skip}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            if (i, j) in out:
                continue
            first = len(s.faces)
            s.box(x - g, y - g, zs[0], x + g, y + g, zs[-1], "metal")
            for z in zs[1:]:
                if i + 1 < len(xs) and (i + 1, j) not in out:
                    s.box(x + g + 0.01, y - g * 0.6, z - size, xs[i + 1] - g - 0.01, y + g * 0.6, z - 0.01, "metal")
                if j + 1 < len(ys) and (i, j + 1) not in out:
                    s.box(x - g * 0.6, y + g + 0.01, z - size, x + g * 0.6, ys[j + 1] - g - 0.01, z - 0.01, "metal")


@_g("wall")
def brt_panels(s, runs, frame=0.28, proud=0.08, fill=None, deep=0.0):
    """Framed panels on a wall: `runs` {"a", "b", "items": [[from, to, bottom, top], ...]}. `fill` is the tone of the field."""
    for run in runs:
        start = len(s.verts)
        for x0, x1, z0, z1 in run["items"]:
            out = [(x0, z0), (x0, z1), (x1, z1), (x1, z0)]
            ins = [(x0 + frame, z0 + frame), (x0 + frame, z1 - frame), (x1 - frame, z1 - frame), (x1 - frame, z0 + frame)]
            _ring(s, out, ins, -proud, 0.01, "wall", hide="back")
            if fill:
                _quads(s, fill, [(x0 + frame, -0.012, z0 + frame), (x1 - frame, -0.012, z0 + frame), (x1 - frame, -0.012, z1 - frame), (x0 + frame, -0.012, z1 - frame)])
        _run(s, start, run["a"], run["b"])


@_g("trim")
def brt_sashes(s, runs, deep=0.3, frame=0.11, bar=0.045, glass=GLASS, case=0.0, proud=0.07, out=0.32, lit=False):
    """Windows and doors set into the openings of a wall: `runs` are {"a", "b", "openings"}. An opening may add "panes" [across, up];
    "case" (the width of the stone frame round it), "hood": none | shelf | tri | arc | key, "ledge" (the height of its sill), "door": a leaf tone.
    `lit` also draws the pane from the room side."""
    for run in runs:
        begin = len(s.verts)
        for o in run["openings"]:
            start, kind, h = len(s.verts), o.get("top", "flat"), o["w"] / 2
            at, o = o["at"], {**o, "at": 0.0}
            lo, hi, first = o["sill"], o["head"], len(s.faces)
            if o.get("fill", True):
                n = len(_hole(o))
                base = len(s.verts)
                s.verts += [(x, deep, z) for x, z in _hole(o, 0.012)] + [(x, deep, z) for x, z in _hole(o, -frame)] + [(x, deep + 0.06, z) for x, z in _hole(o, -frame)]
                for i in range(n):
                    j = (i + 1) % n
                    s.faces += [(base + i, base + j, base + n + j, base + n + i)]
                    s.mats += ["trim"]
                y = deep + 0.055
                _pane(s, _hole(o, -frame + 0.01), y, o.get("door") or glass)
                if lit:
                    _pane(s, _hole(o, -frame + 0.01), y + 0.04, SKY, back=True)
                w, u, v = h - frame, lo + frame, hi - frame
                spring = v - w if kind == "round" else v
                if o.get("door"):
                    for e in (-1, 1):
                        x0, x1 = sorted((e * 0.03, e * (w - 0.05)))
                        for f0, f1 in ((0.05, 0.3), (0.34, 0.62), (0.66, 0.95)):
                            _shelf(s, x0 + 0.06, x1 - 0.06, y - 0.03, u + (spring - u) * f0, u + (spring - u) * f1, o["door"], y + 0.002)
                elif kind != "full":
                    across, up = o.get("panes", (2, 4))
                    for i in range(1, across):
                        x = -w + 2 * w * i / across
                        top = v if kind == "round" and across == 2 else spring
                        _quads(s, "trim", [(x - bar / 2, y - 0.03, u), (x + bar / 2, y - 0.03, u), (x + bar / 2, y - 0.03, top), (x - bar / 2, y - 0.03, top)])
                    for j in range(1, up + (kind == "round")):
                        z, g = u + (spring - u) * j / up, bar * (0.9 if j == up // 2 else 0.5)
                        _quads(s, "trim", [(-w, y - 0.037, z - g), (w, y - 0.037, z - g), (w, y - 0.037, z + g), (-w, y - 0.037, z + g)])
            c = o.get("case", case)
            foot = o.get("foot", False)
            if c:
                outer, inner = (_footed(o, c, lo), _footed(o, -0.01, lo)) if foot else (_hole(o, c), _hole(o, -0.01))
                _ring(s, outer, inner, -proud, 0.01, "trim", closed=not foot, hide="back")
            z, half = hi + c, h + c * 1.2
            hood = o.get("hood", "none")
            if hood == "key":
                first = len(s.faces)
                _flat(s, [(-0.16, hi - 0.012), (0.16, hi - 0.012), (0.24, hi + 0.5), (-0.24, hi + 0.5)], -proud - 0.05, 0.0, "trim")
                _bare(s, first, (1, 0.0))
            elif hood != "none":
                g = o.get("shelf", 0.16)
                fr = o.get("frieze", 0.18)
                _shelf(s, -half + 0.02, half - 0.02, -proud * 0.8, z, z + fr, "trim", under=False)
                for e in (-1, 1):
                    _shelf(s, e * (half + 0.02) - 0.09, e * (half + 0.02) + 0.09, -out * 0.72, z - 0.25, z + fr, "trim")
                half += 0.2
                z += fr
                _shelf(s, -half, half, -out, z, z + g, "trim")
                z += g
                rise = o.get("rise", half * 0.42)
                if hood == "tri":
                    first = len(s.faces)
                    _flat(s, [(-half + 0.1, z - 0.004), (half - 0.1, z - 0.004), (0, z + rise * 0.86)], -proud, 0.0, "trim")
                    _bare(s, first, (1, 0.0))
                    line = [(-half, z), (0, z + rise), (half, z)]
                elif hood == "arc":
                    big = (half * half + rise * rise) / (2 * rise)
                    t = math.asin(min(1.0, half / big))
                    line = [(big * math.sin(-t + 2 * t * k / 6), z + rise - big + big * math.cos(-t + 2 * t * k / 6)) for k in range(7)]
                    first = len(s.faces)
                    _flat(s, [(p, q - g * 0.5) for p, q in line[1:-1]] + [(half - 0.1, z - 0.004), (-half + 0.1, z - 0.004)], -proud, 0.0, "trim")
                    _bare(s, first, (1, 0.0))
                if hood in ("tri", "arc"):
                    for p, q in zip(line, line[1:]):
                        first = len(s.faces)
                        s.solid([(p[0], -out, p[1]), (p[0], 0, p[1]), (p[0], 0, p[1] + g), (p[0], -out, p[1] + g)], [(q[0], -out, q[1]), (q[0], 0, q[1]), (q[0], 0, q[1] + g), (q[0], -out, q[1] + g)], "trim")
                        _bare(s, first, (1, 0.0), (0, p[0]), (0, q[0]))
            if o.get("ledge") and not foot:
                _shelf(s, -h - c - 0.1, h + c + 0.1, -max(0.18, proud + 0.08), lo - c - o["ledge"], lo - c - 0.004, "trim")
            if o.get("rail"):  # a small balustrade in front of the opening's foot
                g = o["rail"]
                _shelf(s, -h - c, h + c, -out, lo - 0.004, lo + g * 0.18, "trim")
                _shelf(s, -h - c, h + c, -out - 0.03, lo + g * 0.84, lo + g, "trim")
                m = max(2, round(2 * (h + c) / 0.42))
                for i in range(m):
                    x = -h - c + 2 * (h + c) * (i + 0.5) / m
                    _shelf(s, x - 0.08, x + 0.08, -out + 0.03, lo + g * 0.17, lo + g * 0.85, "trim", -out + 0.19, under=False)
            s.verts[start:] = [(x + at, v_, w_) for x, v_, w_ in s.verts[start:]]
        _run(s, begin, run["a"], run["b"])


@_g("wall")
def brt_shell_top(s, runs, z, thick, tone="#6f665b"):
    """The broken top of a burned wall: `runs` {"a", "b", "bumps": [[from, to, height], ...]} of blocks still standing above z."""
    for run in runs:
        start = len(s.verts)
        for x0, x1, h in run["bumps"]:
            s.solid([(x0, 0.03, z - 0.05), (x1, 0.03, z - 0.05), (x1, thick - 0.03, z - 0.05), (x0, thick - 0.03, z - 0.05)],
                    [(x0 + 0.12 * (x1 - x0), 0.06, z + h), (x1 - 0.2 * (x1 - x0), 0.06, z + h * 0.8), (x1 - 0.2 * (x1 - x0), thick - 0.06, z + h * 0.75), (x0 + 0.12 * (x1 - x0), thick - 0.06, z + h * 0.95)], tone)
        _run(s, start, run["a"], run["b"])


@_g("wall")
def brt_soot(s, runs, tone="#4b463f", tall=1.8, proud=0.012):
    """Smoke marks above burned openings: `runs` {"a", "b", "openings"}; tapering tongues laid on the wall."""
    for run in runs:
        start = len(s.verts)
        for i, o in enumerate(run["openings"]):
            h, z, up = o["w"] / 2, o["head"], tall * (0.7 + 0.5 * ((i * 7) % 5) / 5)
            pts = [(-h * 0.95, z + 0.02), (h * 0.95, z + 0.02), (h * 1.1, z + up * 0.45), (h * 0.55, z + up * 0.7), (h * 0.2, z + up), (-h * 0.25, z + up * 0.72), (-h * 0.8, z + up * 0.85), (-h * 1.1, z + up * 0.4)]
            _quads(s, tone, [(o["at"] + x, -proud, v) for x, v in pts])
        _run(s, start, run["a"], run["b"])


@_g("roof")
def brt_glassroofs(s, items, glass="#5f6d70", curb="#c9c7bf"):
    """Low glazed ridges on a flat roof: `items` [x0, y0, x1, y1, z, height]."""
    for x0, y0, x1, y1, z, h in items:
        s.box(x0, y0, z, x1, y1, z + 0.35, curb)
        g = 0.12
        x0, y0, x1, y1 = x0 + g, y0 + g, x1 - g, y1 - g
        k = min(x1 - x0, y1 - y0) / 2
        low = [(x0, y0, z + 0.34), (x1, y0, z + 0.34), (x1, y1, z + 0.34), (x0, y1, z + 0.34)]
        if x1 - x0 > y1 - y0:
            up = [(x0 + k, y0 + k), (x1 - k, y0 + k), (x1 - k, y1 - k), (x0 + k, y1 - k)]
        else:
            up = [(x0 + k, y0 + k), (x1 - k, y0 + k), (x1 - k, y1 - k), (x0 + k, y1 - k)]
        up = [(p, q, z + h) for p, q in up]
        for i in range(4):
            j = (i + 1) % 4
            q = [p for n, p in enumerate((low[i], low[j], up[j], up[i])) if n < 3 or math.dist(up[i], up[j]) > 1e-6]
            _quads(s, glass, q)


def _along(line, z):
    """The point of an outline at the height z and the slope there (outward normal)."""
    for (r0, z0), (r1, z1) in zip(line, line[1:]):
        if z0 <= z <= z1 and z1 > z0:
            t, d = (z - z0) / (z1 - z0), math.dist((r0, z0), (r1, z1))
            return r0 + (r1 - r0) * t, ((z1 - z0) / d, -(r1 - r0) / d)
    raise ValueError(f"no point of the outline at z = {z}")


# ---------------------------------------------------------------- the first dome: four curved sides of steel and glass

def _quarter(s, start, q):
    """Turn what was drawn since `start` for the side facing -y to side `q` (0: -y, 1: +x, 2: +y, 3: -x)."""
    c, n = ((1, 0), (0, 1), (-1, 0), (0, -1))[q]
    s.verts[start:] = [(x * c - y * n, x * n + y * c, z) for x, y, z in s.verts[start:]]


@_g("metal")
def brt_dome(s, line, ribs=((), ()), hoops=(), part="steel", wide=0.3, deep=0.6, corner=1.1, gilt=None, light="~#cfd8d6", dark="#55686c", bar=1.1, cap=99, tone="metal", miss=(), sash="metal"):
    """A cloister vault over a rectangle: four curved sides along `line` [[half width in x, half width in y, z], ...]. "steel" draws upright ribs at fixed
    distances `ribs` [on the sides facing y, on the sides facing x], each ending on the hip, the hips themselves (`gilt` is their tone) and level
    purlins at the rows `hoops`; "glass" the panes with glazing bars `bar` apart. Rows from number `cap` on are closed with sheet metal, drawn
    with the steel. `miss` [side, row] leaves glass out."""
    m = len(line) - 1
    gone = {tuple(x) for x in miss}
    for q in range(4):
        i, j = (0, 1) if q % 2 == 0 else (1, 0)
        start = len(s.verts)

        def at(v, x, d=0.0):
            k = min(int(v), m - 1)
            t, p, r = v - k, line[k], line[k + 1]
            y, z = p[j] + (r[j] - p[j]) * t, p[2] + (r[2] - p[2]) * t
            k0, k1 = (max(0, k - 1), k + 1) if t < 1e-6 else (k, k + 1)
            dy, dz = line[k1][j] - line[k0][j], line[k1][2] - line[k0][2]
            n = math.hypot(dy, dz)
            return (x, -y - d * dz / n, z - d * dy / n)

        def end(x):
            for k in range(m):
                p, r = line[k][i], line[k + 1][i]
                if r < abs(x):
                    return k + (p - abs(x)) / (p - r)
            return float(m)
        if part == "steel":
            for x in ribs[q % 2]:
                e, w = end(x), wide / 2
                vs = [v for v in range(m + 1) if v < e - 0.05] + [e]
                _strip(s, [[at(v, x - w, -deep), at(v, x - w, 0.05), at(v, x + w, 0.05), at(v, x + w, -deep)] for v in vs], tone)
            for v in hoops:
                f0, h = len(s.faces), line[v][i]
                g = [at(v, -h, -deep * 0.6), at(v, h, -deep * 0.6), at(v, h, -0.12), at(v, -h, -0.12)]
                s.solid([(x, y, z - wide * 0.35) for x, y, z in g], [(x, y, z + wide * 0.35) for x, y, z in g], tone)
            for v in range(cap, m):
                p, r = line[v][i], line[v + 1][i]
                _quads(s, tone, [at(v, -p), at(v, p), at(v + 1, r), at(v + 1, -r)])
        else:
            for v in range(min(m, cap)):
                p, r = line[v][i], line[v + 1][i]
                if (q, v) in gone:
                    continue
                _quads(s, dark, [at(v, -p, -0.04), at(v, p, -0.04), at(v + 1, r, -0.04), at(v + 1, -r, -0.04)])
                _quads(s, light, [at(v, -p, -0.09), at(v + 1, -r, -0.09), at(v + 1, r, -0.09), at(v, p, -0.09)])
                n = int(p / bar)
                for k in range(-n, n + 1):
                    x, g = k * bar, 0.04
                    if abs(x) > p - 0.1:
                        continue
                    t = min(1.0, (p - abs(x)) / (p - r)) if p > r else 1.0
                    _quads(s, sash, [at(v, x - g, 0.0), at(v, x + g, 0.0), at(v + t, x + g, 0.0), at(v + t, x - g, 0.0)])
        _quarter(s, start, q)
    if part == "steel" and corner:
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            rows = []
            for k, (x, y, z) in enumerate(line):
                w, e = corner * (0.6 + 0.4 * (1 - k / m)), 0.12
                rows.append([(sx * (x + e), sy * (y + e), z + 0.08), (sx * (x - w), sy * (y + e), z + 0.08), (sx * (x - w), sy * (y - w), z - 0.25), (sx * (x + e), sy * (y - w), z + 0.08)])
            _strip(s, rows, gilt or tone)
            _quads(s, gilt or tone, rows[0], rows[-1])


@_g("trim")
def brt_lantern(s, hx, hy, z0, z1, n=(3, 3), post=0.4, base=0.8, head=0.9, roof=2.0, spire=0.0, crown=0.0, tone="trim", glass=None):
    """An open lantern on top of a dome: a base, posts with round arches between, an entablature, a small curved roof and, on it, a crown of
    eight arms meeting under a ball."""
    s.box(-hx - 0.25, -hy - 0.25, z0, hx + 0.25, hy + 0.25, z0 + base, tone)
    a, b, g = z0 + base, z1 - head, post / 2
    for q in range(4):
        u, v, m = (hx, hy, n[0]) if q % 2 == 0 else (hy, hx, n[1])
        start = len(s.verts)
        w = 2 * u / m
        ops = [{"at": w * (i + 0.5), "w": w - post, "sill": a, "head": b - 0.25, "top": "round"} for i in range(m)]
        s0 = len(s.verts)
        ring = [(0, a)]
        for o in ops:
            ring += _edge(o)
        _plate(s, ring + [(2 * u, a), (2 * u, b), (0, b)], [], lambda x, z: (x, 0, z), lambda x, z: (x, post, z), tone)
        s.verts[s0:] = [(x - u, y - v, z) for x, y, z in s.verts[s0:]]
        _quarter(s, start, q)
    s.box(-hx - 0.15, -hy - 0.15, b + 0.005, hx + 0.15, hy + 0.15, b + head * 0.6, tone)
    s.box(-hx - 0.5, -hy - 0.5, b + head * 0.6, hx + 0.5, hy + 0.5, z1, tone)
    if roof:
        rings = [[(sx * (hx + 0.2) * k, sy * (hy + 0.2) * k, z1 + roof * t) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, t in ((1, 0), (0.94, 0.35), (0.75, 0.68), (0.45, 0.9), (0.12, 1.0))]
        _strip(s, rings, tone)
        _quads(s, tone, rings[-1])
    if crown:
        z = z1 + roof
        r = crown * 0.5
        _spin(s, [(r * 0.8, z - 0.1), (r * 0.95, z + crown * 0.12), (r, z + crown * 0.3)], tone, n=12)
        for k in range(8):
            t = TAU * k / 8
            line = [(r * math.cos(e) * 1.0, crown * (0.3 + 0.55 * math.sin(e))) for e in (math.pi / 2 * i / 5 for i in range(6))]
            pts = [(p * math.cos(t), p * math.sin(t), z + q) for p, q in line]
            for p, q in zip(pts, pts[1:]):
                _stick(s, p, q, crown * 0.05, tone, 4)
        _spin(s, [(0.01, z + crown * 0.82), (crown * 0.1, z + crown * 0.9), (0.01, z + crown)], tone, n=8, soft=100)
        _stick(s, (0, 0, z + crown * 0.98), (0, 0, z + crown * 1.2 + spire), crown * 0.025, tone, 4)
    elif spire:
        _stick(s, (0, 0, z1 + roof - 0.1), (0, 0, z1 + roof + spire), 0.07, tone, 5)


# ---------------------------------------------------------------- the glass dome of rings, ribs, ramps and a mirrored cone

def _egg(line, z):
    """The radius of an outline [[radius, z], ...] at the height z."""
    for (r0, z0), (r1, z1) in zip(line, line[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return line[-1][0] if z > line[-1][1] else line[0][0]


@_g("metal")
def brt_glassdome(s, line, n=24, part="steel", rib=(0.18, 0.55), ring=(0.12, 0.25), pane="#647e86", inside="~#b7c9cf", cover=0.36, split=2, tone="metal"):
    """A round dome of `n` upright ribs and a horizontal ring at every point of `line` [[radius, z], ...], open at its top. "steel" draws ribs and rings,
    "glass" the panes, each row overlapping the next like shingles. So that one can see through, a pane is drawn as a bright strip over the
    share `cover` of its row and left open below."""
    if part == "steel":
        for k in range(n):
            t, rows = TAU * k / n, []
            c, e = math.cos(t), math.sin(t)
            for i, (r, z) in enumerate(line):
                p, q = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
                d = math.dist(p, q)
                nr, nz = (q[1] - p[1]) / d, -(q[0] - p[0]) / d
                w = rib[0] / 2
                a, b = r - 0.12 - rib[1], r - 0.12
                rows.append([((r - (0.12 + rib[1]) * nr) * c - u * e if j else (r - 0.12 * nr) * c - u * e, (r - (0.12 + rib[1]) * nr) * e + u * c if j else (r - 0.12 * nr) * e + u * c, z - ((0.12 + rib[1]) if j else 0.12) * nz)
                             for u, j in ((-w, 0), (w, 0), (w, 1), (-w, 1))])
            _strip(s, rows, "metal")
        for r, z in line:
            f0 = len(s.faces)
            _spin(s, [(r - 0.1 - ring[1], z - ring[0] / 2), (r - 0.1, z - ring[0] / 2), (r - 0.1, z + ring[0] / 2), (r - 0.1 - ring[1], z + ring[0] / 2)], tone, n=n * split, closed=True, soft=5)
        return
    for (r0, z0), (r1, z1) in zip(line, line[1:]):
        lip = 0.16
        m, ro, ri = n * split, r0 + lip, r1 - 0.02
        f = lambda t: (ro + (ri - ro) * t, z0 + (z1 - z0) * t)
        a, b = f(1 - cover), f(1.0)
        for d, mat in ((0.0, pane), (-0.03, inside)):
            _spin(s, [(a[0] + d, a[1]), (b[0] + d, b[1])], mat, n=m)
        a, b = f(0.0), f(0.05)
        _spin(s, [(a[0], a[1]), (b[0], b[1])], pane, n=m)


@_g("metal")
def brt_helix(s, line, z0, z1, a0, turn, wide=1.8, off=0.9, thick=0.3, n=96, rail=1.05, deck="#b9bbb8", under="#dfe1de", flat=0.0, posts=2):
    """A ramp that winds up inside a round dome from z0 to z1, starting at `a0` degrees and going round by `turn` degrees, `off` inside the outline
    `line`. Rails on both sides."""
    rows = []
    for i in range(n + 1):
        t = i / n
        z, a = z0 + (z1 - z0) * t, math.radians(a0 + turn * t)
        ro = _egg(line, z + 1.0) - off
        ri = ro - wide
        rows.append((math.cos(a), math.sin(a), ro, ri, z))
    for (k, pick, mat) in ((0, lambda c, e, ro, ri, z: ((ri * c, ri * e, z), (ro * c, ro * e, z)), deck), (1, lambda c, e, ro, ri, z: ((ri * c, ri * e, z - thick), (ro * c, ro * e, z - thick)), under),
                           (2, lambda c, e, ro, ri, z: ((ri * c, ri * e, z - thick), (ri * c, ri * e, z)), "metal"), (3, lambda c, e, ro, ri, z: ((ro * c, ro * e, z - thick), (ro * c, ro * e, z)), "metal")):
        _strip(s, [list(pick(*r)) for r in rows], mat, closed=False)
    for r in (rows[0], rows[-1]):
        c, e, ro, ri, z = r
        _quads(s, "metal", [(ri * c, ri * e, z - thick), (ro * c, ro * e, z - thick), (ro * c, ro * e, z), (ri * c, ri * e, z)])
    if rail:
        for side in (0, 1):
            pts = [((ro - 0.05 if side else ri + 0.05), c, e, z) for c, e, ro, ri, z in rows]
            for up, r in ((rail, 0.035), (rail * 0.55, 0.015)):
                _strip(s, [[((q + dx) * c, (q + dx) * e, z + up + dz) for dx, dz in ((-r, -r), (r, -r), (r, r), (-r, r))] for q, c, e, z in pts], "metal")
            for q, c, e, z in pts[::posts]:
                _stick(s, (q * c, q * e, z - 0.05), (q * c, q * e, z + rail), 0.022, "metal", 3)


@_g("metal")
def brt_cone(s, line, n=30, tiers=12, tones=("#e9eef0", "#9fb0b8", "#c4ced2", "#76868e"), back="#8b9498", tilt=0.35):
    """A hanging cone covered with tilted mirrors: `line` [[radius, z], ...] from its foot up, `n` mirrors round and `tiers` rows of them. The tones
    change from mirror to mirror, as reflections do."""
    z0, z1 = line[0][1], line[-1][1]
    _spin(s, [(r - 0.12, z) for r, z in line], back, n=n)
    for j in range(tiers):
        u, v = z0 + (z1 - z0) * j / tiers + 0.03, z0 + (z1 - z0) * (j + 1) / tiers - 0.03
        ru, rv = _egg(line, u), _egg(line, v)
        for k in range(n):
            a, b = TAU * (k + 0.03) / n, TAU * (k + 0.97) / n
            q = [(ru - tilt * 0.2, a, u), (ru - tilt * 0.2, b, u), (rv, b, v), (rv, a, v)]
            _quads(s, tones[(k * 7 + j * 3 + (k * j) % 5) % len(tones)], [(r * math.cos(t), r * math.sin(t), z) for r, t, z in q])


@_g("trim")
def brt_rings(s, items, n=72, a0=0.0, a1=360.0):
    """Walls, floors and moldings that run round a center: `items` {"line": [[radius, z], ...], "closed": bool, "tone": color}; an open line is a skin."""
    for it in items:
        _spin(s, [tuple(p) for p in it["line"]], it.get("tone") or "trim", n=it.get("n", n), a0=it.get("a0", a0), a1=it.get("a1", a1), closed=it.get("closed", False), soft=it.get("soft", 35))


# ---------------------------------------------------------------- plenary chambers

def _oval(a, b, t):
    return (a * math.cos(t), b * math.sin(t))


@_g("wall")
def brt_tiers(s, rows, z0, tone="+#6f5238"):
    """Raked floors: `rows` {"a", "b" (outer half axes), "ia", "ib" (inner), "from", "to" (degrees), "z"}: steps of a fan or an oval, solid to `z0`."""
    for r in rows:
        t0, t1 = math.radians(r["from"]), math.radians(r["to"])
        n = r.get("n") or max(3, round((t1 - t0) / math.radians(9)))
        ts = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
        out, inn = [_oval(r["a"], r["b"], t) for t in ts], [_oval(r["ia"], r["ib"], t) for t in ts]
        for i in range(n):
            q = [inn[i], out[i], out[i + 1], inn[i + 1]]
            _quads(s, "wall", [(*p, r["z"]) for p in q])
            _quads(s, tone, [(*inn[i], z0), (*inn[i + 1], z0), (*inn[i + 1], r["z"]), (*inn[i], r["z"])])
            if r.get("back"):
                _quads(s, tone, [(*out[i], z0), (*out[i + 1], z0), (*out[i + 1], r["z"]), (*out[i], r["z"])])
        for p, q in ((inn[0], out[0]), (inn[-1], out[-1])):
            _quads(s, tone, [(*p, z0), (*q, z0), (*q, r["z"]), (*p, r["z"])])


@_g("trim")
def brt_seats(s, rows, seat="#3f4a6b", desk="trim", pitch=0.75, desks=True):
    """Seats and desks on raked rows: `rows` {"a", "b", "from", "to", "z", "gaps": [[from, to], ...]}, all facing the middle. Two chairs share one shape's
    size: a seat, a back; a desk runs in front of each stretch."""
    for r in rows:
        a, b, z = r["a"], r["b"], r["z"]
        t0, t1 = math.radians(r["from"]), math.radians(r["to"])
        stops = [t0] + [math.radians(v) for g in r.get("gaps", ()) for v in g] + [t1]
        for u, v in zip(stops[::2], stops[1::2]):
            long_ = (a + b) / 2 * (v - u)
            m = max(1, round(long_ / pitch))
            for i in range(m):
                t = u + (v - u) * (i + 0.5) / m
                (x, y), d = _oval(a, b, t), math.atan2(math.sin(t) * a, math.cos(t) * b)
                c, e = math.cos(d), math.sin(d)
                start, f0 = len(s.verts), len(s.faces)
                s.box(-0.25, -0.25, z + 0.25, 0.22, 0.25, z + 0.45, seat)
                _bare(s, f0, (2, z + 0.25))
                f0 = len(s.faces)
                s.box(0.14, -0.25, z + 0.452, 0.24, 0.25, z + 0.98, seat)
                _bare(s, f0, (2, z + 0.452))
                s.verts[start:] = [(x + p * c - q * e, y + p * e + q * c, w) for p, q, w in s.verts[start:]]
            if desks:
                k = max(2, round(long_ / 1.6))
                ts = [u + (v - u) * i / k for i in range(k + 1)]
                rings = []
                for t in ts:
                    d = math.atan2(math.sin(t) * a, math.cos(t) * b)
                    c, e = math.cos(d), math.sin(d)
                    x, y = _oval(a, b, t)
                    p, q = (x - 0.85 * c, y - 0.85 * e), (x - 0.5 * c, y - 0.5 * e)
                    rings.append([(*p, z + 0.01), (*p, z + 0.74), (*q, z + 0.74), (*q, z + 0.7), (p[0] + 0.04 * c, p[1] + 0.04 * e, z + 0.7), (p[0] + 0.04 * c, p[1] + 0.04 * e, z + 0.01)])
                first = len(s.faces)
                _strip(s, rings, desk)
                for f in range(first, len(s.faces)):
                    s.wraps.pop(f, None)
                _quads(s, desk, rings[0], rings[-1])


@_g("trim")
def brt_spread(s, w, h, thick=0.12, x=0.0, y=0.0, z=0.0, turn=0.0, feathers=8):
    """A flat, broad-winged bird in outline, a plain stand-in for the eagle on a chamber wall, facing -y."""
    start = len(s.verts)
    def leaf(pts, d=1.0):
        area = sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(pts, pts[1:] + pts[:1]))
        pts = pts if area > 0 else pts[::-1]
        s.solid([(p * w, 0.0, q * h) for p, q in pts], [(p * w, -thick * d, q * h) for p, q in pts], "trim")
    leaf([(-0.08, -0.28), (0.08, -0.28), (0.15, -0.2), (0.19, -0.06), (0.19, 0.08), (0.14, 0.21), (0.06, 0.33), (-0.06, 0.33), (-0.14, 0.21), (-0.19, 0.08), (-0.19, -0.06), (-0.15, -0.2)], 1.5)
    leaf([(0.05, 0.25), (0.06, 0.4), (0.03, 0.48), (-0.03, 0.48), (-0.06, 0.42), (-0.05, 0.25)], 1.7)
    leaf([(-0.05, 0.36), (-0.05, 0.45), (-0.13, 0.38)], 1.2)
    for m in (-1, 1):
        leaf([(m * 0.09, 0.02), (m * 0.09, 0.2), (m * 0.25, 0.42), (m * 0.4, 0.46), (m * 0.47, 0.36), (m * 0.3, 0.16)])
        for k in range(feathers):
            t = k / (feathers - 1)
            x, top, low = 0.13 + 0.3 * t, 0.1 + 0.28 * t, -0.3 + 0.3 * t * t
            leaf([(m * x, top), (m * (x + 0.052), top), (m * (x + 0.06 + 0.02 * t), low + 0.03), (m * (x + 0.033 + 0.02 * t), low), (m * (x + 0.012 + 0.02 * t), low + 0.03)], 0.8 + 0.1 * (k % 2))
        leaf([(m * 0.03, -0.18), (m * 0.08, -0.2), (m * 0.15, -0.36), (m * 0.12, -0.4), (m * 0.09, -0.36), (m * 0.03, -0.26)], 1.1)
    for m in (-1, 0, 1):
        leaf([(m * 0.03 - 0.022, -0.2), (m * 0.03 + 0.022, -0.2), (m * 0.07 + 0.032, -0.46), (m * 0.07, -0.5), (m * 0.07 - 0.032, -0.46)], 1.0 + 0.1 * (m == 0))
    c, e = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    s.verts[start:] = [(x + p * c - q * e, y + p * e + q * c, z + v) for p, q, v in s.verts[start:]]


@_g("wall")
def brt_ovalwall(s, a, b, z0, z1, t, n=48, gaps=(), a0=0.0, a1=360.0, tone=None):
    """A wall on an oval plan of half axes `a` and `b`, `t` thick outward; `gaps` [from, to, head] in degrees are its doorways."""
    ts = sorted({round(a0 + (a1 - a0) * i / n, 4) for i in range(n + 1)} | {v for g in gaps for v in g[:2]})
    for u, v in zip(ts, ts[1:]):
        if v - u < 1e-3:
            continue
        lo = z0
        for g in gaps:
            if g[0] - 1e-6 <= u and v <= g[1] + 1e-6:
                lo = g[2]
        if lo >= z1:
            continue
        p, q = [(_oval(a, b, math.radians(w)), _oval(a + t, b + t, math.radians(w))) for w in (u, v)]
        s.solid([(*p[0], lo), (*p[1], lo), (*q[1], lo), (*q[0], lo)], [(*p[0], z1), (*p[1], z1), (*q[1], z1), (*q[0], z1)], tone or "wall")


# ---------------------------------------------------------------- sculpture stand-ins and small ornament

@_g("trim")
def brt_letters(s, text, size, depth=0.08, at=(0, 0, 0), turn=0.0, spread=1.0, res=2):
    """Raised letters on a wall that faces -y, centered on `at`, `size` their height. Plain capitals, not a copy of the original letter forms."""
    import bpy
    curve = bpy.data.curves.new("brt_text", "FONT")
    curve.body, curve.size, curve.align_x, curve.align_y = text, size * 1.42, "CENTER", "CENTER"
    curve.extrude, curve.resolution_u, curve.space_character = depth / 2, res, spread
    obj = bpy.data.objects.new("brt_text", curve)
    start = len(s.verts)
    s.blender(obj, "trim", smooth=False)
    c, e = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    s.verts[start:] = [(at[0] + x * c - (depth / 2 - z - depth) * e * 1.0, at[1] + x * e + (-z - depth / 2 + 0.01) * c, at[2] + y) for x, y, z in s.verts[start:]]


@_g("trim")
def brt_finials(s, items, kind="urn"):
    """Small ornaments on a parapet: `items` [x, y, z, height]. "urn", "crown" (a cushion with a crown on it), "spire" (a slim stepped spire), "tip" (a slim crowned spike), "ball" or "obelisk"."""
    lines = {"urn": [(0.2, 0), (0.2, 0.12), (0.1, 0.16), (0.13, 0.24), (0.27, 0.42), (0.24, 0.6), (0.12, 0.66), (0.15, 0.74), (0.07, 0.86), (0.001, 1)],
             "crown": [(0.3, 0), (0.3, 0.1), (0.17, 0.16), (0.2, 0.36), (0.13, 0.42), (0.24, 0.5), (0.3, 0.66), (0.25, 0.82), (0.05, 0.88), (0.07, 0.93), (0.001, 1)],
             "spire": [(0.24, 0), (0.24, 0.05), (0.19, 0.08), (0.22, 0.2), (0.22, 0.33), (0.27, 0.35), (0.27, 0.39), (0.14, 0.44), (0.16, 0.56), (0.2, 0.6), (0.09, 0.65), (0.13, 0.74), (0.12, 0.83), (0.04, 0.88), (0.05, 0.93), (0.001, 1)],
             "tip": [(0.11, 0), (0.1, 0.08), (0.15, 0.18), (0.14, 0.28), (0.1, 0.33), (0.13, 0.4), (0.15, 0.52), (0.13, 0.62), (0.05, 0.7), (0.06, 0.78), (0.03, 0.84), (0.04, 0.9), (0.001, 1)],
             "ball": [(0.28, 0), (0.28, 0.12), (0.12, 0.2), (0.1, 0.3), (0.32, 0.52), (0.34, 0.68), (0.2, 0.88), (0.001, 1)],
             "obelisk": [(0.2, 0), (0.2, 0.16), (0.12, 0.2), (0.05, 0.9), (0.001, 1)]}[kind]
    for x, y, z, h in items:
        _spin(s, [(r * h, z - 0.01 + v * h) for r, v in lines], "trim", n=8, x=x, y=y, soft=50)


@_g("trim")
def brt_shields(s, items):
    """Coats of arms as plain bosses: an oval shield in a rim with a small crown above, on walls facing `turn` degrees (0 = -y):
    `items` [x, y, z of the middle, width, height, turn]."""
    for x, y, z, w, h, turn in items:
        start, n = len(s.verts), 12
        ring = lambda k, d, up=0.0: [(k * w / 2 * math.cos(TAU * i / n), d, up + k * h * 0.4 * math.sin(TAU * i / n) - h * 0.08) for i in range(n)]
        _strip(s, [ring(1.0, 0.02), ring(1.0, -0.16 * w), ring(0.8, -0.2 * w), ring(0.74, -0.12 * w), ring(0.4, -0.2 * w)], "trim")
        _quads(s, "trim", ring(0.4, -0.2 * w))
        f0 = len(s.faces)
        s.solid([(-w * 0.26, -w * 0.2, h * 0.32), (w * 0.26, -w * 0.2, h * 0.32), (w * 0.26, 0.02, h * 0.32), (-w * 0.26, 0.02, h * 0.32)],
                [(-w * 0.36, -w * 0.26, h * 0.5), (w * 0.36, -w * 0.26, h * 0.5), (w * 0.36, 0.02, h * 0.5), (-w * 0.36, 0.02, h * 0.5)], "trim")
        c, e = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        s.verts[start:] = [(x + u * c - v * e, y + u * e + v * c, z + q) for u, v, q in s.verts[start:]]


@_g("trim")
def brt_swags(s, runs, z, h, out=0.25, each=1.6, w=None):
    """Garlands or carved blocks along a frieze: a hanging bow of `h` between every two points `each` apart on `runs` [[x, y], [x, y]]."""
    for a, b in runs:
        start, length = len(s.verts), math.dist(a, b)
        m = max(1, round(length / each))
        for i in range(m):
            x0, x1 = length * i / m + 0.12, length * (i + 1) / m - 0.12
            pts = [(x0 + (x1 - x0) * k / 6, -out * 0.5, z + h * (1 - 0.8 * math.sin(math.pi * k / 6))) for k in range(7)]
            rows = []
            for k, p in enumerate(pts):
                r = out * (0.3 + 0.35 * math.sin(math.pi * k / 6))
                rows.append([(p[0], p[1] + r * math.cos(t), p[2] + r * math.sin(t)) for t in (TAU * j / 5 for j in range(5))])
            _strip(s, rows, "trim")
        _run(s, start, a, b)


def _horse(s, x, y, z, h, mat, turn=0.0, rider=True):
    """A walking horse (a plain stand-in), `h` high at the head of its rider."""
    start, u = len(s.verts), h / 2.6
    rows = []
    for d, r, up in ((-0.95, 0.12, 1.25), (-0.8, 0.32, 1.22), (-0.3, 0.36, 1.15), (0.3, 0.36, 1.15), (0.7, 0.33, 1.25), (0.95, 0.25, 1.5), (1.2, 0.17, 1.85), (1.3, 0.12, 1.98)):
        rows.append([(r * 0.8 * u * math.cos(TAU * k / 7), -d * u, (up + r * math.sin(TAU * k / 7)) * u) for k in range(7)])
    _strip(s, rows, mat)
    _stick(s, (0, -1.22 * u, 1.98 * u), (0, -1.65 * u, 1.68 * u), 0.13 * u, mat, 5)
    for e, d, q in ((-1, -0.7, 0.1), (1, -0.65, -0.12), (-1, 0.6, -0.15), (1, 0.65, 0.25)):
        _stick(s, (e * 0.17 * u, -d * u, 1.0 * u), (e * 0.17 * u, -(d + q) * u, 0.0), 0.085 * u, mat, 4)
    _stick(s, (0, 0.92 * u, 1.3 * u), (0, 1.15 * u, 0.6 * u), 0.08 * u, mat, 4)
    if rider:
        _figure(s, 0, 0.05 * u, 1.3 * u, 1.3 * u, mat, sit=False, arm=1)
    c, n = math.cos(turn), math.sin(turn)
    s.verts[start:] = [(x + p * c - q * n, y + p * n + q * c, z + v) for p, q, v in s.verts[start:]]


@_g("trim")
def brt_riders(s, items):
    """Riders on horseback with a figure walking on each side, as plain stand-ins: `items` [x, y, z, height, turn (0 looks to -y), sides 0 or 1]."""
    for x, y, z, h, turn, *more in items:
        t = math.radians(turn)
        _horse(s, x, y, z, h, "trim", t)
        for e in (-1, 1) if more and more[0] else ():
            _figure(s, x + e * h * 0.42 * math.cos(t) + h * 0.25 * math.sin(t), y + e * h * 0.42 * math.sin(t) - h * 0.25 * math.cos(t), z, h * 0.62, "trim", t, arm=e)


@_g("metal")
def brt_wires(s, items, r=0.06):
    """The bent iron skeletons left of riders: `items` [x, y, z, height]; the horse looks to -y."""
    legs = [(-0.12, -0.3), (0.12, -0.34), (-0.12, 0.3), (0.13, 0.26)]
    for x, y, z, h in items:
        at = lambda u, v, w: (x + u * h, y + v * h, z + w * h)
        for k, (u, v) in enumerate(legs):
            _stick(s, at(u * 1.2, v * 1.1, 0), at(u * 0.8, v * 0.9, 0.42), r, "metal", 4)
        for v, q in ((-0.3, 0.11), (-0.1, 0.14), (0.1, 0.13), (0.3, 0.1)):
            ring = [at(q * math.cos(TAU * k / 6), v + 0.02 * k, 0.5 + q * math.sin(TAU * k / 6)) for k in range(6)]
            for a, b in zip(ring, ring[1:] + ring[:1]):
                _stick(s, a, b, r * 0.7, "metal", 4)
        for a, b in (((0.12, -0.36, 0.5), (0.12, 0.36, 0.48)), ((-0.12, -0.36, 0.5), (-0.12, 0.36, 0.48)), ((0, -0.36, 0.6), (0, 0.4, 0.62)), ((0, -0.3, 0.58), (0.05, -0.5, 0.86)),
                     ((0.05, -0.5, 0.86), (0, -0.42, 0.95)), ((0, 0.0, 0.62), (0.03, 0.1, 1.0)), ((0.03, 0.1, 0.88), (-0.2, 0.0, 0.8))):
            _stick(s, at(*a), at(*b), r, "metal", 4)


@_g("trim")
def brt_birds(s, items):
    """Eagles with spread wings as plain stand-ins: `items` [x, y, z, height, turn (0 looks to -y)]."""
    for x, y, z, h, turn in items:
        start = len(s.verts)
        _spin(s, [(h * 0.1, 0), (h * 0.2, h * 0.3), (h * 0.17, h * 0.6), (h * 0.08, h * 0.76), (h * 0.1, h * 0.86), (0.001, h * 0.96)], "trim", n=7, soft=100)
        s.solid([(-h * 0.03, -h * 0.2, h * 0.82), (h * 0.03, -h * 0.2, h * 0.82), (h * 0.04, -h * 0.05, h * 0.84), (-h * 0.04, -h * 0.05, h * 0.84)],
                [(-h * 0.01, -h * 0.2, h * 0.84), (h * 0.01, -h * 0.2, h * 0.84), (h * 0.04, -h * 0.05, h * 0.91), (-h * 0.04, -h * 0.05, h * 0.91)], "trim")
        for e in (-1, 1):
            q = [(e * h * 0.1, 0.0, h * 0.66), (e * h * 0.42, 0.02 * h, h * 0.98), (e * h * 0.85, 0.1 * h, h * 0.8), (e * h * 0.6, 0.1 * h, h * 0.45), (e * h * 0.16, 0.06 * h, h * 0.25)]
            s.solid([(a, b - h * 0.03, c) for a, b, c in q], [(a, b + h * 0.03, c) for a, b, c in q], "trim")
        c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        s.verts[start:] = [(x + p * c - q * n, y + p * n + q * c, z + v) for p, q, v in s.verts[start:]]


@_g("metal")
def brt_poles(s, items, r=0.09, flag=None):
    """Flagpoles [x, y, z0, z1], thinner at the top, with a ball. `flag` [length, height, [tones from the top]] flies from each."""
    for x, y, z0, z1 in items:
        s.lathe(x, y, [(r, 0), (r * 0.5, z1 - z0)], "metal", sides=6, z=z0)
        _spin(s, [(0.001, z1 - 0.05), (r * 1.6, z1 + r * 1.6), (0.001, z1 + r * 3.2)], "metal", n=6, x=x, y=y, soft=100)
        if flag:
            w, h, tones = flag
            m = len(tones)
            for i, tone in enumerate(tones):
                u, v = z1 - 0.2 - h * (i + 1) / m, z1 - 0.2 - h * i / m
                pts = [(x + r + w * k / 5, y + 0.12 * w * math.sin(k * 1.3) * k / 5) for k in range(6)]
                for p, q in zip(pts, pts[1:]):
                    _quads(s, tone, [(*p, u), (*q, u), (*q, v), (*p, v)])


@_g("trim")
def brt_turret(s, hx, hy, levels, tone="trim"):
    """A square tapering body: `levels` [[share of the half sides, z], ...] from the foot up, closed on top."""
    rings = [[(sx * hx * k, sy * hy * k, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, z in levels]
    first = len(s.faces)
    _strip(s, rings, tone)
    for f in range(first, len(s.faces)):
        s.wraps.pop(f, None)
    _quads(s, tone, rings[-1])


# ---------------------------------------------------------------- damage and repair

@_g("wall")
def brt_infill(s, runs, deep=0.25, slit=0.0):
    """Openings closed with brick: a plain sheet set back in each opening of `runs` {"a", "b", "openings"}; `slit` leaves a small hole at the top."""
    for run in runs:
        start = len(s.verts)
        for o in run["openings"]:
            if slit:
                h, g = o["head"] - o["sill"], min(0.45, o["w"] * 0.22)
                holes = [{"at": o["at"] + e * o["w"] * 0.24, "w": g, "sill": o["sill"] + h * 0.28, "head": o["sill"] + h * 0.28 + g} for e in (-1, 1)]
                _plate(s, _edge(o, 0.012), [_edge(small) for small in holes], lambda u, v: (u, deep, v), lambda u, v: (u, deep + 0.25, v), "wall")
                for small in holes:
                    _pane(s, _edge(small, 0.01), deep + 0.2, DARK)
            else:
                _pane(s, _edge(o, 0.012), deep, "wall")
                _pane(s, _edge(o, 0.012), deep + 0.25, "wall", back=True)
        _run(s, start, run["a"], run["b"])


@_g("wall")
def brt_holes(s, runs, deep=0.4, tone="#2b2622", frame=0.0):
    """Burned-out windows: nothing left in the openings but charred stubs of their frames along the edges."""
    for run in runs:
        start = len(s.verts)
        for i, o in enumerate(run["openings"]):
            h, t = o["w"] / 2, o["head"] - o["sill"]
            for e, k in ((-1, 0.35 + 0.4 * ((i * 5) % 4) / 4), (1, 0.2 + 0.5 * ((i * 3) % 5) / 5)):
                x = o["at"] + e * h
                a, b = sorted((x - e * 0.004, x - e * 0.1))
                f0 = len(s.faces)
                s.box(a, deep, o["sill"] + 0.004, b, deep + 0.1, o["sill"] + t * k, tone)
        _run(s, start, run["a"], run["b"])


@_g("wall")
def brt_heaps(s, items, seed=1):
    """Heaps of rubble [x, y, half length x, half length y, height, z]: low broken cones."""
    for i, (x, y, a, b, h, z) in enumerate(items):
        rnd = lambda k: math.sin((i * 17 + k) * 12.9898 * seed) * 43758.5453 % 1
        rings = [[(x + a * f * (0.8 + 0.35 * rnd(k + 9 * j)) * math.cos(TAU * k / 9), y + b * f * (0.8 + 0.35 * rnd(k + 9 * j)) * math.sin(TAU * k / 9), z + h * g * (0.8 + 0.4 * rnd(k + 5 * j) if j else 0)) for k in range(9)]
                 for j, (f, g) in enumerate(((1.0, 0.0), (0.62, 0.45), (0.25, 0.85)))]
        first = len(s.faces)
        _strip(s, rings, "wall")
        _quads(s, "wall", rings[-1])
        for f in range(first, len(s.faces)):
            s.wraps.pop(f, None)


# ---------------------------------------------------------------- approaches

@_g("trim")
def brt_drive(s, path, wide, zs, foot, parapet=0.9, thick=0.35, paving="#8d8a83", both=False):
    """A carriage ramp along a `path` of [x, y] with the height `zs` at each point, `wide` across, solid to `foot`, with a stone parapet on its outer
    (right) side."""
    m = len(path)
    left, right = [], []
    for k, p in enumerate(path):
        q0, q1 = path[max(0, k - 1)], path[min(m - 1, k + 1)]
        d = math.dist(q0, q1)
        n = ((q1[1] - q0[1]) / d, -(q1[0] - q0[0]) / d)
        right.append((p[0] + n[0] * wide / 2, p[1] + n[1] * wide / 2))
        left.append((p[0] - n[0] * wide / 2, p[1] - n[1] * wide / 2))
    for k in range(m - 1):
        a, b, c, d = left[k], right[k], right[k + 1], left[k + 1]
        u, v = zs[k], zs[k + 1]
        _quads(s, paving, [(*a, u), (*b, u), (*c, v), (*d, v)])
        _quads(s, "trim", [(*b, foot), (*c, foot), (*c, v), (*b, u)], [(*a, foot), (*d, foot), (*d, v), (*a, u)])
        for p0, p1, q0, q1 in ((b, c, a, d), (a, d, b, c))[:(2 if both else 1) if parapet else 0]:
            i0, i1 = [tuple(q[i] + (p[i] - q[i]) * (1 - thick / wide) for i in (0, 1)) for p, q in ((p0, q0), (p1, q1))]
            s.solid([(*i0, u - 0.05), (*p0, u - 0.05), (*p1, v - 0.05), (*i1, v - 0.05)], [(*i0, u + parapet), (*p0, u + parapet), (*p1, v + parapet), (*i1, v + parapet)], "trim")
    for k in (0, m - 1):
        _quads(s, "trim", [(*left[k], foot), (*right[k], foot), (*right[k], zs[k]), (*left[k], zs[k])])


# ---------------------------------------------------------------- cloth over the whole building

@_g("wall")
def brt_cloth(s, items, fold=2.3, deep=0.6, rope="#3b6ea8", ropes=5.0, r=0.07):
    """Silver cloth hung in upright folds: `items` {"path": closed [[x, y], ...] counter-clockwise, "z0", "z1", "lid": bool, "lean": how far the foot
    stands out}. Blue ropes run level round it every `ropes` meters."""
    for it in items:
        path, z0, z1, lean = [tuple(p) for p in it["path"]], it["z0"], it["z1"], it.get("lean", 0.0)
        ring, low = [], []
        for p, q in _legs(path, True):
            d = math.dist(p, q)
            n = max(1, round(d / fold))
            u, v = (q[0] - p[0]) / d, (q[1] - p[1]) / d
            for k in range(2 * n):
                t, o = d * k / (2 * n), (deep if k % 2 else 0.0)
                ring.append((p[0] + u * t + v * o, p[1] + v * t - u * o))
                o += lean if 0 < k < 2 * n else 0.0
                low.append((p[0] + u * t + v * o, p[1] + v * t - u * o))
        first = len(s.faces)
        _strip(s, [[(*p, z0) for p in low], [(*p, z1) for p in ring]], "wall")
        for f in range(first, len(s.faces)):
            s.wraps.pop(f, None)
        if it.get("lid", True):
            _plate(s, ring, [], lambda x, y: (x, y, z1), None, "wall")
        n = max(1, int((z1 - z0) / ropes)) if ropes else 0
        for k in range(1, n + 1):
            z = z0 + (z1 - z0) * k / (n + 1)
            for p, q in _legs(path, True):
                d = math.dist(p, q)
                u, v = (q[0] - p[0]) / d, (q[1] - p[1]) / d
                o = deep + r + lean * (z1 - z) / (z1 - z0)
                _stick(s, (p[0] + v * o - u * o, p[1] - u * o - v * o, z), (q[0] + v * o + u * o, q[1] - u * o + v * o, z), r, rope, 4)


# ---------------------------------------------------------------- walls along a path, basements, floors, small parts

def _miters(path, t, closed):
    """For each leg: how far its back moves in at its start and its end, so that the corners close."""
    pts, out = _legs(path, closed), []

    def cut(p, q, r):
        a, b = (q[0] - p[0], q[1] - p[1]), (r[0] - q[0], r[1] - q[1])
        return t * math.tan(math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1]) / 2)
    for k, (p, q) in enumerate(pts):
        before = pts[k - 1] if k or closed else None
        after = pts[(k + 1) % len(pts)] if k < len(pts) - 1 or closed else None
        out.append((p, q, cut(before[0], p, q) if before else 0.0, cut(p, q, after[1]) if after else 0.0))
    return out


@_g("wall")
def brt_walls(s, path, z0, z1, t, openings, closed=False, inside=None, reveal=None):
    """Walls along a `path` of [x, y] with their outside on its right-hand side, joined at the corners. `openings` {leg number: [openings]}, their
    distances measured along that leg."""
    for k, (p, q, m0, m1) in enumerate(_miters([tuple(v) for v in path], t, closed)):
        start, d = len(s.verts), math.dist(p, q)
        ring, holes = [(0, z0)], []
        for o in sorted(openings.get(str(k), []), key=lambda o: o["at"]):
            if o["sill"] <= z0 + 0.02:
                ring += _edge({**o, "sill": z0})
            else:
                holes.append(_edge(o))
        ring += [(d, z0), (d, z1), (0, z1)]
        _plate(s, ring, holes, lambda u, v: (u, 0, v), lambda u, v: (u + (m0 if u < 1e-6 else -m1 if u > d - 1e-6 else 0), t, v), "wall", inside, reveal)
        _run(s, start, p, q)


@_g("wall")
def brt_basement(s, path, z0, z1, openings, foot=1.0, granite="wall", t=0.9, out=0.09, rows=7, closed=False):
    """A rusticated basement along a `path`: raised courses with sunk joints, a smooth granite foot up to `foot` that stands out, and a plain band on top."""
    legs = _miters([tuple(v) for v in path], t, closed)
    band = 0.45
    for k, (p, q, m0, m1) in enumerate(legs):
        start, d = len(s.verts), math.dist(p, q)
        ops = openings.get(str(k), [])
        low = [o for o in ops if o["sill"] <= foot + 0.05]
        holes = [_edge(o) for o in ops]
        _plate(s, [(0, z0), (d, z0), (d, z1), (0, z1)], holes, lambda u, v: (u, 0, v), lambda u, v: (u + (m0 if u < 1e-6 else -m1 if u > d - 1e-6 else 0), t, v), "wall", "none")
        # what stands out runs round the corners: longer at outer corners, shorter at inner ones
        turn = lambda m, o: m / t * o
        spans, x = [], 0.0
        for o in low:
            spans.append((x, o["at"] - o["w"] / 2 - 0.02))
            x = o["at"] + o["w"] / 2 + 0.02
        spans.append((x, d))
        for a, b in spans:
            g = 0.24
            e0, e1 = -turn(m0, g) if a == 0 else 0.0, turn(m1, g) if b == d else 0.0
            _quads(s, granite, [(a + e0, -g, z0), (b + e1, -g, z0), (b + e1, -g, foot - 0.12), (a + e0, -g, foot - 0.12)],
                   [(a + e0, -g, foot - 0.12), (b + e1, -g, foot - 0.12), (b, 0, foot), (a, 0, foot)])
            for x, e in ((a, e0), (b, e1)):
                if x not in (0.0, d):
                    _quads(s, granite, [(x, -g, z0), (x, 0, z0), (x, 0, foot), (x, -g, foot - 0.12)])
        g = 0.2
        e0, e1 = -turn(m0, g), turn(m1, g)
        _quads(s, "wall", [(e0, -g, z1 - band), (d + e1, -g, z1 - band), (d + e1, -g, z1), (e0, -g, z1)], [(e0, -g, z1), (d + e1, -g, z1), (d, 0, z1), (0, 0, z1)],
               [(0, 0, z1 - band), (d, 0, z1 - band), (d + e1, -g, z1 - band), (e0, -g, z1 - band)])
        for x, e, m in ((0.0, e0, m0), (d, e1, m1)):
            if (k == 0 and x == 0 or k == len(legs) - 1 and x == d) and not closed:
                _quads(s, "wall", [(x, -g, z1 - band), (x, 0, z1 - band), (x, 0, z1), (x, -g, z1)])
                _quads(s, granite, [(x, -0.24, z0), (x, 0, z0), (x, 0, foot), (x, -0.24, foot - 0.12)])
        h = (z1 - band - foot) / rows
        for r in range(rows):
            u, v = foot + r * h + 0.05, foot + (r + 1) * h - 0.05
            free, x = [], 0.0
            for o in sorted(ops, key=lambda o: o["at"]):
                if o["sill"] - 0.02 < v and o["head"] + 0.02 > u:
                    free.append((x, o["at"] - o["w"] / 2 - 0.02))
                    x = o["at"] + o["w"] / 2 + 0.02
            free.append((x, d))
            for a, b in free:
                if b - a < 0.15:
                    continue
                n = max(1, round((b - a) / 1.5))
                cuts = [a] + ([a + (b - a) * (i + (0.25 if r % 2 else -0.25)) / n for i in range(1, n)] if n > 1 else []) + [b]
                for i, (c0, c1) in enumerate(zip(cuts, cuts[1:])):
                    x0, x1 = c0 + (0.035 if i else 0.0), c1 - (0.035 if i < len(cuts) - 2 else 0.0)
                    f0 = x0 - turn(m0, out) if c0 == 0 else x0 + 0.03
                    f1 = x1 + turn(m1, out) if c1 == d else x1 - 0.03
                    _quads(s, "wall", [(f0, -out, u + 0.03), (f1, -out, u + 0.03), (f1, -out, v - 0.03), (f0, -out, v - 0.03)], [(f0, -out, v - 0.03), (f1, -out, v - 0.03), (x1, 0, v), (x0, 0, v)],
                           [(x0, 0, u), (x1, 0, u), (f1, -out, u + 0.03), (f0, -out, u + 0.03)])
                    if c0 != 0:
                        _quads(s, "wall", [(f0, -out, u + 0.03), (f0, -out, v - 0.03), (x0, 0, v), (x0, 0, u)])
                    if c1 != d:
                        _quads(s, "wall", [(x1, 0, u), (x1, 0, v), (f1, -out, v - 0.03), (f1, -out, u + 0.03)])
        _run(s, start, p, q)


@_g("wall")
def brt_slabs(s, items, top=None):
    """Level slabs: `items` [outline of [x, y] points, underside, upper side]."""
    for outline, z0, z1 in items:
        _plate(s, [tuple(p) for p in outline], [], lambda u, v: (u, v, z1), lambda u, v: (u, v, z0), top or "wall", "wall", None)


@_g("wall")
def brt_turrets(s, items):
    """Square tapering blocks: `items` [x, y, half side in x, half side in y, [[share, z], ...]]."""
    for x, y, a, b, levels in items:
        start = len(s.verts)
        brt_turret(s, a, b, levels, "wall")
        s.verts[start:] = [(x + p, y + q, z) for p, q, z in s.verts[start:]]


@_g("trim")
def brt_crowned(s, items):
    """Groups of children or knights that hold up a crown, as plain stand-ins: `items` [x, y, z, height]."""
    for x, y, z, h in items:
        for k in range(3):
            t = TAU * k / 3 + 0.5
            _figure(s, x + h * 0.14 * math.cos(t), y + h * 0.14 * math.sin(t), z, h * 0.56, "trim", t + math.pi / 2, arm=2)
        _spin(s, [(h * 0.14, z), (h * 0.13, z + h * 0.1), (h * 0.075, z + h * 0.45), (h * 0.05, z + h * 0.68), (h * 0.09, z + h * 0.74), (h * 0.095, z + h * 0.84), (h * 0.05, z + h * 0.92), (0.001, z + h)], "trim", n=8, x=x, y=y, soft=70)


@_g("trim")
def brt_aedicules(s, at, z0, z1, half, r, rise, out=0.9, frieze=0.9):
    """A small temple front before a window: two columns, a beam and a gable; `at` [x, y, turn (0 faces -y)], each on a wall."""
    for x, y, turn in at:
        start = len(s.verts)
        for e in (-1, 1):
            s.box(e * half - r * 1.5, -out - r * 0.6, z0, e * half + r * 1.5, 0.02, z0 + 0.7, "trim")
            _order(s, e * half, -out + r, z0 + 0.7, z1, r, "trim", 10, "ionic", 0, 0.0, 0.86, 0)
        w = half + r * 1.7
        s.box(-w, -out - 0.05, z1 + 0.005, w, 0.02, z1 + frieze * 0.72, "trim")
        s.box(-w - 0.28, -out - 0.35, z1 + frieze * 0.72, w + 0.28, 0.02, z1 + frieze, "trim")
        z = z1 + frieze - 0.005
        _flat(s, [(-w - 0.1, z), (w + 0.1, z), (0, z + rise)], -out + 0.1, 0.02, "trim")
        bar = [(-0.35, 0.0), (0.35, 0.0), (0.35, 0.22), (-0.35, 0.22)]
        s.sweep(bar, [(-w - 0.28, -out, z), (0, -out, z + rise + 0.1), (w + 0.28, -out, z)], "trim")
        c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        s.verts[start:] = [(x + p * c - q * n, y + p * n + q * c, v) for p, q, v in s.verts[start:]]


@_g("metal")
def brt_glazedroof(s, r, z, curb=0.8, rise=1.5, n=12, glass="#86a4b0", light="~#d3e0e2", stone="#c9c6bd"):
    """A low round glass roof on a curb, with `n` metal ribs."""
    _spin(s, [(r - 0.45, z), (r - 0.45, z + curb), (r, z + curb), (r, z)], stone, n=n)
    lines = [(r - 0.5, z + curb - 0.02), (r * 0.62, z + curb + rise * 0.62), (0.02, z + curb + rise)]
    _spin(s, lines, glass, n=n, soft=5)
    _spin(s, [(p, q - 0.04) for p, q in lines], light, n=n, soft=5)
    for k in range(n):
        t = TAU * k / n
        for p, q in zip(lines, lines[1:]):
            _stick(s, (p[0] * math.cos(t), p[0] * math.sin(t), p[1]), (q[0] * math.cos(t), q[0] * math.sin(t), q[1]), 0.06, "metal", 4)


@_g("wall")
def brt_coffers(s, x0, x1, y0, y1, z, nx, ny, lid, rib=0.5, deep=0.5):
    """A flat ceiling with sunk square panels, its underside at `z`; closed above up to `lid`."""
    a, b = (x1 - x0) / nx, (y1 - y0) / ny
    holes = [[(x0 + a * i + rib / 2, y0 + b * j + rib / 2), (x0 + a * (i + 1) - rib / 2, y0 + b * j + rib / 2), (x0 + a * (i + 1) - rib / 2, y0 + b * (j + 1) - rib / 2), (x0 + a * i + rib / 2, y0 + b * (j + 1) - rib / 2)]
             for i in range(nx) for j in range(ny)]
    _plate(s, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], holes, lambda u, v: (u, v, z), lambda u, v: (u, v, z + deep), "wall")
    s.box(x0, y0, z + deep + 0.001, x1, y1, lid, "wall")


@_g("trim")
def brt_flight(s, a, b, z0, z1, n, go, foot, wrap=False):
    """A wide flight of `n` risers down from the line `a` to `b` toward its right-hand side, solid to `foot`. `wrap` turns the steps round both ends."""
    start, w, rise = len(s.verts), math.dist(a, b), (z1 - z0) / n
    if not wrap:
        for k in range(n):
            y, z = -k * go, z1 - (k + 1) * rise
            _quads(s, "trim", [(0, y, z), (w, y, z), (w, y, z + rise), (0, y, z + rise)], [(0, y - go, z), (w, y - go, z), (w, y, z), (0, y, z)])
            for x in (0, w):
                _quads(s, "trim", [(x, y - go, foot), (x, y, foot), (x, y, z), (x, y - go, z)])
        y = -n * go
        _quads(s, "trim", [(0, y, foot), (w, y, foot), (w, y, z0), (0, y, z0)])
    else:
        for k in range(n):
            g, z = k * go, z1 - (k + 1) * rise
            zz = foot if k == n - 1 else z
            ring = lambda d, q: [(-d, 0, q), (-d, -d - 0.001, q), (w + d, -d - 0.001, q), (w + d, 0, q)]
            top, low, far = ring(g, z + rise), ring(g, zz), ring(g + go, z)
            for i in range(3):
                _quads(s, "trim", [low[i], low[i + 1], top[i + 1], top[i]])
                if k < n - 1:
                    here = ring(g, z)
                    _quads(s, "trim", [far[i], far[i + 1], here[i + 1], here[i]])
            if k < n - 1:
                _quads(s, "trim", [(-g - go, 0, foot), (-g, 0, foot), (-g, 0, z), (-g - go, 0, z)], [(w + g, 0, foot), (w + g + go, 0, foot), (w + g + go, 0, z), (w + g, 0, z)])
    _run(s, start, a, b)


@_g("wall")
def brt_slopes(s, items, foot, paving="#8d8a83"):
    """Sloping drives: `items` are the upper corners [x, y, z] of each, solid down to `foot`."""
    for top in items:
        first = len(s.faces)
        s.solid([(x, y, foot) for x, y, _ in top], [tuple(p) for p in top], "wall")
        s.mats[first + 1] = paving


@_g("wall")
def brt_shafts(s, items, z0, z1, cap=0.35):
    """Shafts with cut corners standing against a wall: `items` [x, y, half side in x, half side in y]."""
    for x, y, a, b in items:
        for g, u, v in ((0.0, z0, z1 - cap), (0.18, z1 - cap, z1)):
            p, q, c = a + g, b + g, min(a, b) * 0.45
            ring = [(x - p + c, y - q), (x + p - c, y - q), (x + p, y - q + c), (x + p, y + q - c), (x + p - c, y + q), (x - p + c, y + q), (x - p, y + q - c), (x - p, y - q + c)]
            s.solid([(*r, u) for r in ring], [(*r, v) for r in ring], "wall")


@_g("metal")
def brt_footring(s, hx, hy, wx, wy, z0, z1):
    """A box girder round a rectangle, `wx` and `wy` wide."""
    outer, inner = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], [(-hx + wx, -hy + wy), (hx - wx, -hy + wy), (hx - wx, hy - wy), (-hx + wx, hy - wy)]
    _plate(s, outer, [inner], lambda u, v: (u, v, z1), lambda u, v: (u, v, z0), "metal")


@_g("metal")
def brt_hips(s, line, wide=1.0, proud=0.2, knobs=0.55):
    """Bands of ornament along the four ridges of a square dome, set with small knobs."""
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        rows = [[(sx * (x + proud + 0.13), sy * (y - wide), z + 0.15), (sx * (x + proud + 0.13), sy * (y + proud + 0.13), z + 0.25), (sx * (x - wide), sy * (y + proud + 0.13), z + 0.15)] for x, y, z in line]
        _strip(s, rows, "metal", closed=False)
        for p, q in zip(line, line[1:]):
            n = max(1, round(math.dist(p, q) / 1.3))
            for i in range(n):
                t = (i + 0.5) / n
                x, y, z = (p[k] + (q[k] - p[k]) * t for k in range(3))
                k = knobs / 2
                s.lathe(sx * (x + proud), sy * (y + proud), [(k, 0), (k * 1.1, knobs * 0.5), (0.01, knobs * 1.1)], "metal", sides=6, z=z)


@_g("wall")
def brt_panelling(s, runs, z0, z1, bay=1.5, frame=0.18, proud=0.07, rows=(0.0, 0.34, 1.0)):
    """Wooden panelling on the inside of walls: `runs` {"a", "b", "gaps": [[from, to], ...]}, stiles and rails standing proud of a flat sheet."""
    h = z1 - z0
    for run in runs:
        start, d = len(s.verts), math.dist(run["a"], run["b"])
        cuts = [0.0] + [v for g in run.get("gaps", ()) for v in g] + [d]
        for a, b in zip(cuts[::2], cuts[1::2]):
            if b - a < 0.1:
                continue
            f0 = len(s.faces)
            s.box(a, -0.05, z0, b, 0.0, z1, "wall")
            _bare(s, f0, (1, 0.0))
            n = max(1, round((b - a) / bay))
            for i in range(n + 1):
                x = a + (b - a) * i / n
                _shelf(s, max(a, x - frame / 2), min(b, x + frame / 2), -0.05 - proud, z0, z1, "wall", -0.049, under=False)
            for r in rows:
                z = z0 + h * r
                u, v = max(z0, z - frame * 0.7), min(z1, z + frame * 0.7)
                _shelf(s, a, b, -0.062 - proud, u, v, "wall", -0.049)
        _run(s, start, run["a"], run["b"])


@_g("metal")
def brt_glassring(s, r0, r1, z, n=24, rows=4, light="~#dfe8e8", dark="#8fa9b0", bar=0.09, outline=None):
    """A level or slightly raised glass ceiling with a round hole of radius `r0`, out to `r1`, with bars on its underside."""
    _spin(s, [(r1, z), (r0, z)], light, n=n * 2)
    _spin(s, [(r0, z + 0.06), (r1, z + 0.06)], dark, n=n * 2)
    for k in range(n):
        t = TAU * k / n
        c, e = math.cos(t), math.sin(t)
        q = [(r0, -bar / 2), (r1, -bar / 2), (r1, bar / 2), (r0, bar / 2)]
        s.solid([(r * c - u * e, r * e + u * c, z - 0.14) for r, u in q], [(r * c - u * e, r * e + u * c, z - 0.01) for r, u in q], "metal")
    for i in range(rows + 1):
        r = r0 + (r1 - r0) * i / rows
        _spin(s, [(r - bar / 2, z - 0.15), (r + bar / 2, z - 0.15), (r + bar / 2, z - 0.02), (r - bar / 2, z - 0.02)], "metal", n=n * 2, closed=True, soft=5)


@_g("wall")
def brt_lightceiling(s, x0, x1, y0, y1, z, border=2.4, nx=8, ny=5, glass="~#e9e6d6", frame="wall", cove=1.4, top=0.5):
    """A flat ceiling with a broad coved border and a field of `nx` by `ny` lit glass panels in the middle, closed above."""
    a, b, c, d = x0 + border, x1 - border, y0 + border, y1 - border
    low, up = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [(a, c), (b, c), (b, d), (a, d)]
    for i in range(4):
        j = (i + 1) % 4
        mid = [(low[i][0] * 0.65 + up[i][0] * 0.35, low[i][1] * 0.65 + up[i][1] * 0.35), (low[j][0] * 0.65 + up[j][0] * 0.35, low[j][1] * 0.65 + up[j][1] * 0.35)]
        _quads(s, "wall", [(*low[i], z - cove), (*low[j], z - cove), (*mid[1], z - cove * 0.25), (*mid[0], z - cove * 0.25)], [(*mid[0], z - cove * 0.25), (*mid[1], z - cove * 0.25), (*up[j], z), (*up[i], z)])
    _quads(s, glass, [(a, c, z + 0.12), (b, c, z + 0.12), (b, d, z + 0.12), (a, d, z + 0.12)])
    for n, u, v, along in ((nx, a, b, 0), (ny, c, d, 1)):
        for i in range(n + 1):
            p, g = u + (v - u) * i / n, 0.14 if i in (0, n) else 0.09
            f0 = len(s.faces)
            if along == 0:
                s.box(p - g, c - 0.1, z - 0.06, p + g, d + 0.1, z + 0.115, frame)
            else:
                s.box(a - 0.1, p - g, z - 0.055, b + 0.1, p + g, z + 0.11, frame)
    s.box(x0, y0, z + 0.2, x1, y1, z + 0.2 + top, "wall")


@_g("metal")
def brt_shed(s, w, d, foot, low, high, nx, ny, glass="#7fa6ad", solid=(), metal="metal", wall="wall", bar=0.09, front=None):
    """A glazed lean-to roof, `w` along x and `d` deep: it rises from `low` at y = 0 to `high` at y = d on plain walls from `foot`. `solid` lists the
    columns of its panes that are sheet metal."""
    s.solid([(0, 0, foot), (w, 0, foot), (w, d, foot), (0, d, foot)], [(0, 0, low - 0.12), (w, 0, low - 0.12), (w, d, high - 0.12), (0, d, high - 0.12)], wall)
    if front:  # a band of glass with uprights along the low side
        m = max(4, round(w / 2.4))
        _quads(s, front, [(0.3, -0.02, foot + 4.6), (w - 0.3, -0.02, foot + 4.6), (w - 0.3, -0.02, low - 0.5), (0.3, -0.02, low - 0.5)])
        for i in range(m + 1):
            u = 0.3 + (w - 0.6) * i / m
            s.box(u - 0.07, -0.12, foot + 4.6, u + 0.07, 0.01, low - 0.5, metal)
    at = lambda u, v, e=0.0: (w * u, d * v, low + (high - low) * v + e)
    for i in range(nx):
        mat = metal if i in solid else glass
        _quads(s, mat, [at(i / nx, 0), at((i + 1) / nx, 0), at((i + 1) / nx, 1), at(i / nx, 1)])
    g = bar / 2
    for i in range(nx + 1):
        u = min(max(w * i / nx, g), w - g)
        s.solid([(u - g, 0, low + 0.01), (u + g, 0, low + 0.01), (u + g, d, high + 0.01), (u - g, d, high + 0.01)], [(u - g, 0, low + 0.12), (u + g, 0, low + 0.12), (u + g, d, high + 0.12), (u - g, d, high + 0.12)], metal)
    for j in range(ny + 1):
        v = min(max(d * j / ny, g), d - g)
        z = low + (high - low) * v / d
        s.box(0, v - g, z + 0.012, w, v + g, z + 0.09, metal)


@_g("wall")
def brt_rounds(s, items, z0, z1, r, sides=16):
    """Plain round columns at each [x, y]."""
    for x, y in items:
        _spin(s, [(r, z0), (r, z1)], "wall", n=sides, x=x, y=y)
