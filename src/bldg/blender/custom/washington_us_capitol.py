"""The United States Capitol, Washington (washington-us-capitol): this building's own generators.

Model axes: x east, y north, z up, meters. A run goes from `a` to `b` ([x, y]) with its outside on the right-hand side. Angles round the
Rotunda and the domes are degrees counter-clockwise from east. Parts that stand twice (the north and south wings) are drawn round
their own middle and placed by the component's position and turn, so the file holds them once.
Whatever is laid on a surface stands at least 6 mm proud of it. Sizes all come from the components: nothing here is a fact about the building.
"""
import math

from ..generators import generator, molding

B = "washington-us-capitol"
GLASS, SKY, DARK, IRON = "#232a2e", "~#c9d3d8", "#1d1a18", "#3a3a38"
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


def _sheet(s, outer, holes, y0, y1, mat, inner=None, reveal=None):
    """A flat sheet between y0 and y1 with holes. `outer` is the foot's left corner, then the top from right to left.
    Openings whose sill is at or below the foot cut its edge."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    foot = min(z for _, z in outer)
    x0, x1 = min(x for x, _ in outer), max(x for x, _ in outer)
    ring, cut = [(x0, foot)], set()
    for o in sorted((o for o in holes if o["sill"] <= foot + 0.02), key=lambda o: o["at"]):
        pts = _hole({**o, "sill": foot})
        cut |= set(range(len(ring), len(ring) + len(pts) - 1))
        ring += pts
    ring += [(x1, foot)] + [p for p in outer if p[1] > foot + 1e-6]
    rings = [ring] + [_hole(o) for o in holes if o["sill"] > foot + 0.02]
    tri = tessellate_polygon([[Vector((x, z, 0)) for x, z in r] for r in rings])

    def area(r):
        return abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, r[1:] + r[:1]))) / 2
    flat = [p for r in rings for p in r]
    drawn, meant = sum(area([flat[i] for i in t]) for t in tri), area(ring) - sum(map(area, rings[1:]))
    if abs(drawn - meant) > 0.01 * meant:
        raise ValueError(f"openings overlap each other or the edge of the sheet ({drawn:.2f} of {meant:.2f} square meters drawn)")
    base, n = len(s.verts), len(flat)
    s.verts += [(x, y, z) for y in (y0, y1) for x, z in flat]
    s.faces += [tuple(base + i for i in t) for t in tri] + [tuple(base + n + i for i in t) for t in tri]
    s.mats += [mat] * len(tri) + [inner or mat] * len(tri)
    first = 0
    for k, r in enumerate(rings):
        for i in range(len(r)):
            j = (i + 1) % len(r)
            s.faces.append((base + first + i, base + first + j, base + n + first + j, base + n + first + i))
            s.mats.append((reveal or mat) if k or i in cut else mat)
        first += len(r)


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


def _way(a, b, path):
    return [tuple(p[:2]) for p in (path or (a, b))]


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
    skirt(0.0, 0.40, 0, 0.98, 0.24)
    skirt(0.18, 0.70, 1, 1.0, 0.36)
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
    b, cap = (w * 0.5 if base else 0.0), (w * 1.15 if order == "corinthian" else w * 0.42)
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
    for n, lo, hi, out in ((3, 0.0, 0.42, 0.15), (4, 0.3, 0.72, 0.2)) if fine else ((3, 0.1, 0.66, 0.2),):
        for k in range(n):
            u, h = x + w * 1.02 * ((k + 0.5) / n - 0.5), w * 0.5 / n * 0.94
            f = -d - 0.012 - w * 0.1 * lo
            _quads(s, mat, [(u - h, f, c + cap * lo), (u + h, f, c + cap * lo), (u + h * 0.7, f - w * out, c + cap * hi), (u - h * 0.7, f - w * out, c + cap * hi)],
                   [(u - h * 0.7, f - w * out, c + cap * hi), (u + h * 0.7, f - w * out, c + cap * hi), (u, f - w * out * 1.1, c + cap * (hi - 0.13))])
    _shelf(s, x - w * 0.72, x + w * 0.72, -d - w * 0.22, c + cap * 0.87, z1, mat, back)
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


# ---------------------------------------------------------------- walls and their openings

@_g("wall")
def uscap_wall(s, a, b, z0, z1, t, openings=(), inside=None, reveal=None, top=None, back=False):
    """A straight wall from `a` to `b`, z0 to z1, `t` thick, with real openings {"at", "w", "sill", "head", "top": flat | round | seg | full}.
    `back` true draws the room side in the tone `inside`; `top` lists [x, z] from left to right for a gable or a broken wall top."""
    start, first, length = len(s.verts), len(s.faces), math.dist(a, b)
    edge = [tuple(p) for p in reversed(top)] if top else [(length, z1), (0, z1)]
    _sheet(s, [(0, z0)] + edge, openings, 0, t, "wall", inside, reveal)
    if not back:
        _bare(s, first, (1, t))
    _run(s, start, a, b)


@_g("wall")
def uscap_courses(s, runs, z0, z1, n, out=0.05, joint=0.11, block=0.0):
    """A rusticated basement: `n` raised courses with sunk joints on each of `runs` {"a", "b", "openings", "ends": [first, last inset]}.
    `block` cuts them into stones of about that length."""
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
                    half = o["w"] / 2 + g
                    if o.get("top") == "round" and u > o["head"] - o["w"] / 2:
                        rise = min(u - (o["head"] - o["w"] / 2), half)
                        half = math.sqrt(max(0.0, half * half - rise * rise))
                    free.append((x, o["at"] - half))
                    x = max(x, o["at"] + half)
            free.append((x, length - e1))
            for p, q in free:
                if q - p < 0.1:
                    continue
                m = max(1, round((q - p) / block)) if block else 1
                for i in range(m):
                    x0, x1 = p + (q - p) * i / m + (joint / 2 if i else 0), p + (q - p) * (i + 1) / m - (joint / 2 if i < m - 1 else 0)
                    _quads(s, "wall", [(x0, -out, u), (x1, -out, u), (x1, -out, v), (x0, -out, v)], [(x0, -out, v), (x1, -out, v), (x1, 0, v), (x0, 0, v)])
                    for e in (x0, x1):
                        _quads(s, "wall", [(e, -out, u), (e, 0, u), (e, 0, v), (e, -out, v)])
        _run(s, start, run["a"], run["b"])


@_g("wall")
def uscap_face(s, a, b, z0, z1, t, openings=(), base=None, band=None, inside=None, back=False, top=None, ends=(0, 0), block=0.0):
    """One front in stone: a wall with its openings (as `uscap_wall`), a rusticated basement `base` [z1, courses, out] and a plain molded band
    `band` [z, height, out] above it. `ends` moves the courses in from the corners."""
    uscap_wall(s, a, b, z0, z1, t, openings=openings, inside=inside, back=back, top=top)
    if base:
        uscap_courses(s, [{"a": a, "b": b, "openings": [{**o, "clear": o.get("clear", 0.0)} for o in openings], "ends": ends}], z0, base[0], base[1], out=base[2], block=block)
    if band:
        start, length, (z, h, d) = len(s.verts), math.dist(a, b), band
        _shelf(s, 0, length, -d, z, z + h * 0.7, "wall", 0.02)
        _shelf(s, 0, length, -d * 1.5, z + h * 0.7, z + h, "wall", 0.02)
        _run(s, start, a, b)


@_g("trim")
def uscap_windows(s, runs, deep=0.3, frame=0.11, bar=0.045, glass=GLASS, case=0.0, proud=0.07, out=0.32, lit=False):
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
def uscap_niches(s, a, b, items, deep=0.5, tone="#8d8a82"):
    """Round-headed or flat recesses shown as a shadowed panel with a frame: `items` as openings."""
    start = len(s.verts)
    for o in items:
        _flat(s, _hole(o, 0.02), deep, deep + 0.05, tone)
    _run(s, start, a, b)


# ---------------------------------------------------------------- the order

@_g("trim")
def uscap_columns(s, at, z0, z1, radius, order="corinthian", sides=12, flutes=0, turn=0.0, top=0.86, block=0.0):
    """Free columns at each [x, y] of `at`. `flutes` grooves the shafts; `block` stands them on square pedestals of that height."""
    for x, y, *r in at:
        if block:
            k = radius * 1.5
            s.box(x - k, y - k, z0, x + k, y + k, z0 + block - 0.12, "trim")
            s.box(x - k - 0.07, y - k - 0.07, z0 + block - 0.12, x + k + 0.07, y + k + 0.07, z0 + block, "trim")
        _column(s, x, y, z0 + block, z1, radius, "trim", sides, order, flutes, math.radians(turn), top)


@_g("trim")
def uscap_pilasters(s, runs, z0, z1, width, out=0.2, order="corinthian", base=True, fine=True, sides=0, foot=0.0, panel=True):
    """Pilasters on walls: `runs` are {"a", "b", "at": distances, "wide": another width}. `sides` above 2 draws engaged half columns of that many sides instead. `foot` stands them on pedestals of that height, below z0."""
    for run in runs:
        start, w = len(s.verts), run.get("wide", width)
        for x in run["at"]:
            if foot:
                g = w * 0.72
                _shelf(s, x - g, x + g, -out - w * 0.2, z0 - foot, z0 - 0.14, "trim", 0.02, under=False)
                _shelf(s, x - g - 0.06, x + g + 0.06, -out - w * 0.2 - 0.06, z0 - 0.14, z0, "trim", 0.02)
            if sides:
                _column(s, x, -out, z0, z1, w / 2, "trim", sides, order)
            else:
                _pil(s, x, w, out, z0, z1, "trim", order, base=base, fine=fine)
        _run(s, start, run["a"], run["b"])


@_g("trim")
def uscap_entablature(s, z, height, depth, a=None, b=None, path=None, closed=False, back=0.02, teeth=0, blocks=0, parts="full", face=0.0):
    """An entablature or a cornice along a run or a `path`, projecting to its right: `parts` is "full" (architrave, frieze, cornice), "cornice" or "band".
    `teeth` spaces dentils, `blocks` modillions. `back` carries it that far behind the line; `face` is how far the architrave stands out."""
    path = _way(a, b, path)
    d, h, f = depth, height, face
    if parts == "full":
        profile = [(f + 0.05 * d, 0), (f + 0.05 * d, 0.14 * h), (f + 0.1 * d, 0.14 * h), (f + 0.1 * d, 0.27 * h), (f + 0.2 * d, 0.31 * h), (f + 0.05 * d, 0.31 * h), (f + 0.05 * d, 0.6 * h),
                   (f + 0.25 * d, 0.66 * h), (f + 0.3 * d, 0.78 * h), (f + 0.86 * d, 0.79 * h), (f + 0.86 * d, 0.89 * h), (f + d, h)]
        t0, t1, m0, m1 = 0.665, 0.75, 0.70, 0.785
    elif parts == "cornice":
        profile = [(f + 0.05 * d, 0), (f + 0.25 * d, 0.2 * h), (f + 0.28 * d, 0.45 * h), (f + 0.85 * d, 0.47 * h), (f + 0.85 * d, 0.74 * h), (f + d, h)]
        t0, t1, m0, m1 = 0.2, 0.42, 0.24, 0.46
    else:
        profile, teeth, blocks = [(f + d, 0), (f + d, 0.8 * h), (f + d * 0.4, h)], 0, 0
        t0 = t1 = m0 = m1 = 0
    first = len(s.faces)
    s.sweep([(-back, 0.0)] + profile + [(-back, h)], [(*p, z) for p in path], "trim", closed=closed)
    for i in range(first, len(s.faces)):
        s.wraps.pop(i, None)
    for p, q in _legs(path, closed):
        length = math.dist(p, q)
        for step, v0, v1, y0, wide in ((teeth, t0, t1, 0.46, 0.55), (blocks, m0, m1, 0.76, 0.38)):
            n = int((length - 0.02) / step) if step else 0
            for k in range(n):
                x, start = length / 2 + (k - (n - 1) / 2) * step, len(s.verts)
                g, y1, u, v = step * wide / 2, -f - 0.2 * d, z + h * v0, z + h * v1
                q0 = -f - d * y0
                _quads(s, "trim", [(x - g, q0, u), (x + g, q0, u), (x + g, q0, v), (x - g, q0, v)], [(x - g, y1, u), (x + g, y1, u), (x + g, q0, u), (x - g, q0, u)],
                       [(x - g, y1, u), (x - g, q0, u), (x - g, q0, v), (x - g, y1, v)], [(x + g, q0, u), (x + g, y1, u), (x + g, y1, v), (x + g, q0, v)])
                _run(s, start, p, q)


@_g("trim")
def uscap_balustrade(s, z, height, a=None, b=None, path=None, closed=False, posts=(), post=0.7, step=0.5, thick=0.34, solid=(), course=0.0):
    """A stone parapet on a run or a path: plinth, balusters, rail. A pedestal stands at each corner and end, and at the distances `posts`
    of the first leg (or at a list of distances for each leg); a number spaces them evenly. `course` is the height of a solid course below. `solid` [from, to] stretches of the first leg are closed panels; step 0 closes it all."""
    path, t = _way(a, b, path), thick / 2
    legs = _legs(path, closed)
    for m, (p, q) in enumerate(legs):
        start, length = len(s.verts), math.dist(p, q)
        if isinstance(posts, (int, float)):
            n = max(1, round(length / posts))
            mine = [length * k / n for k in range(1, n)]
        else:
            mine = list(posts[m] if posts and isinstance(posts[0], (list, tuple)) else (posts if m == 0 else ()))
        first = len(s.faces)
        if course:
            _quads(s, "trim", [(0, -t, z - course), (length, -t, z - course), (length, -t, z + 0.01), (0, -t, z + 0.01)], [(0, t, z - course), (length, t, z - course), (length, t, z + 0.01), (0, t, z + 0.01)])
            for x in (0, length):
                _quads(s, "trim", [(x, -t, z - course), (x, t, z - course), (x, t, z), (x, -t, z)])
        s.box(0, -t, z, length, t, z + 0.17 * height, "trim")
        s.box(0, -t * 1.15, z + 0.84 * height, length, t * 1.15, z + height, "trim")
        _bare(s, first, (2, z), (0, 0), (0, length))
        stops = sorted({0.0, length, *mine})
        for u, v in zip(stops, stops[1:]):
            lo, hi = u + post / 2, v - post / 2
            shut = not step or any(c - 0.01 <= u and v <= d + 0.01 for c, d in (solid if m == 0 else ()))
            if shut:
                first = len(s.faces)
                s.box(u, -t * 0.7, z + 0.16 * height, v, t * 0.7, z + 0.85 * height, "trim")
                _bare(s, first, (2, z + 0.16 * height), (2, z + 0.85 * height), (0, u), (0, v))
                continue
            n = max(0, round((hi - lo) / step))
            for k in range(n):
                x, g = lo + (hi - lo) * (k + 0.5) / n, step * 0.21
                e, c = z + 0.165 * height, z + 0.845 * height
                w = e + (c - e) * 0.32
                rings = [[(x + i * r, j * r, zz) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for zz, r in ((e, g * 0.7), (w, g), (c, g * 0.55))]
                _strip(s, rings, "trim")
        for d in {0.0, *mine, *([length] if m == len(legs) - 1 and not closed else ())}:
            first = len(s.faces)
            s.box(d - post / 2, -t * 1.3, z - course - 0.008, d + post / 2, t * 1.3, z + height + 0.05, "trim")
            _bare(s, first, (2, z - course - 0.008))
        _run(s, start, p, q)


@_g("trim", "roof")
def uscap_pediment(s, a, b, z, depth, rise, cornice=0.7, out=0.9, sunk=0.6, blocks=0, roof="#8f9390", figures=0, seed=1, floor=True):
    """A gable over a portico: the front runs from `a` to `b` (outside on the right) and its roof goes back `depth`. `figures` sets that many
    draped stand-ins in the tympanum, tallest in the middle; they claim no likeness of the real sculpture."""
    start, w = len(s.verts), math.dist(a, b)
    m, k = w / 2, rise / (w / 2 + out)
    top = z + rise
    first = len(s.faces)
    _flat(s, [(0.02, z - 0.01), (w - 0.02, z - 0.01), (m, z + (m - 0.02) * k)], sunk, sunk + 0.12, "trim")
    _bare(s, first, (1, sunk + 0.12))
    h = cornice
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
        tall = (z + (m - abs(x - m)) * k - h * 0.9 - z) * 0.93
        if tall < 0.45:
            continue
        r = math.sin((i + 1) * 12.9898 * seed) * 43758.5453 % 1
        want = min(tall, rise * 0.62)
        _figure(s, x, sunk - 0.32, z + 0.02, want, "trim", turn=(r - 0.5) * 0.7, lean=-u * 0.22 * r, sit=r > 0.62 and want > 0.8, arm=(-1, 0, 1, 0)[int(r * 4)])
    _run(s, start, a, b)


@_g("trim")
def uscap_figures(s, items):
    """Draped stand-ins for statues and groups: `items` [x, y, z, height, turn in degrees] with an optional sixth value 1 for a seated one."""
    for i, (x, y, z, h, turn, *sit) in enumerate(items):
        _figure(s, x, y, z, h, "trim", math.radians(turn), sit=bool(sit and sit[0]), arm=(1, 0, -1)[i % 3])


# ---------------------------------------------------------------- blocks, floors, roofs, steps

@_g("wall")
def uscap_slab(s, outline, z0, z1, top=None, edge=None, under=True):
    """A flat slab over an outline of [x, y] points: a floor, a terrace, a flat roof. `top` is the tone of its upper face, `edge` of its sides."""
    first = len(s.faces)
    s.solid([(*p, z0) for p in outline], [(*p, z1) for p in outline], "wall")
    if top:
        s.mats[first + 1] = top
    if edge:
        s.mats[first + 2:] = [edge] * (len(s.mats) - first - 2)
    if not under:
        _bare(s, first, (2, z0))


@_g("wall")
def uscap_boxes(s, items, under=True):
    """Plain masonry blocks [x0, y0, z0, x1, y1, z1], with a tone as an optional seventh value."""
    for x0, y0, z0, x1, y1, z1, *tone in items:
        f0 = len(s.faces)
        s.box(x0, y0, z0, x1, y1, z1, tone[0] if tone else "wall")
        if not under:
            _bare(s, f0, (2, z0))


@_g("roof")
def uscap_roof(s, rings, cap=None, foot=False, seams=0.0):
    """Roof slopes between rectangles from the eaves up: `rings` are [x0, y0, x1, y1, z]. Two rings make a hipped roof with a deck or, when the
    last is a line, a ridge. `seams` spaces the raised ribs of a metal roof on the two long slopes."""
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
    if foot:
        _quads(s, "roof", pts[0][::-1])


@_g("roof")
def uscap_glassroofs(s, items, glass="#5f6d70", curb="#c9c7bf"):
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


@_g("roof")
def uscap_chimneys(s, items, cap=0.3):
    """Plain chimneys [x0, y0, x1, y1, z0, z1] with a projecting cap."""
    for x0, y0, x1, y1, z0, z1 in items:
        s.box(x0, y0, z0, x1, y1, z1 - cap, "roof")
        s.box(x0 - 0.1, y0 - 0.1, z1 - cap, x1 + 0.1, y1 + 0.1, z1, "roof")


@_g("trim")
def uscap_steps(s, a, b, z0, z1, n, go, cheeks=0.0, landing=None, cheek_top=0.25, stepped=True, inner=()):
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


@_g("wall")
def uscap_shell_top(s, runs, z, thick, tone="#6f665b"):
    """The broken top of a burned wall: `runs` {"a", "b", "bumps": [[from, to, height], ...]} of blocks still standing above z."""
    for run in runs:
        start = len(s.verts)
        for x0, x1, h in run["bumps"]:
            s.solid([(x0, 0.03, z - 0.05), (x1, 0.03, z - 0.05), (x1, thick - 0.03, z - 0.05), (x0, thick - 0.03, z - 0.05)],
                    [(x0 + 0.12 * (x1 - x0), 0.06, z + h), (x1 - 0.2 * (x1 - x0), 0.06, z + h * 0.8), (x1 - 0.2 * (x1 - x0), thick - 0.06, z + h * 0.75), (x0 + 0.12 * (x1 - x0), thick - 0.06, z + h * 0.95)], tone)
        _run(s, start, run["a"], run["b"])


@_g("wall")
def uscap_soot(s, runs, tone="#4b463f", tall=1.8, proud=0.012):
    """Smoke marks above burned openings: `runs` {"a", "b", "openings"}; tapering tongues laid on the wall."""
    for run in runs:
        start = len(s.verts)
        for i, o in enumerate(run["openings"]):
            h, z, up = o["w"] / 2, o["head"], tall * (0.7 + 0.5 * ((i * 7) % 5) / 5)
            pts = [(-h * 0.95, z + 0.02), (h * 0.95, z + 0.02), (h * 1.1, z + up * 0.45), (h * 0.55, z + up * 0.7), (h * 0.2, z + up), (-h * 0.25, z + up * 0.72), (-h * 0.8, z + up * 0.85), (-h * 1.1, z + up * 0.4)]
            _quads(s, tone, [(o["at"] + x, -proud, v) for x, v in pts])
        _run(s, start, run["a"], run["b"])


# ---------------------------------------------------------------- domes and round rooms

@_g("trim")
def uscap_rings(s, items, n=72, at=(0, 0), a0=0.0, a1=360.0):
    """Moldings, walls and floors that run round a center: `items` are {"line": [[radius, z], ...], "closed": bool, "tone": color}.
    Lines go from the foot up and are smooth round the ring; an open line is a skin, a closed one a solid."""
    for it in items:
        _spin(s, it["line"], it.get("tone") or "trim", n=it.get("n", n), a0=it.get("a0", a0), a1=it.get("a1", a1), x=at[0], y=at[1], closed=it.get("closed", False), soft=it.get("soft", 35))


@_g("roof")
def uscap_shell(s, line, n=72, at=(0, 0), seams=0, seam=0.05, tile=1.0, a0=0.0, a1=360.0, open=False):
    """The skin of a dome: the outline [[radius, z], ...] from the foot up, spun round. `seams` lays raised joints of its metal covering up it. `open`: no lid."""
    _spin(s, line, "roof", n=n, a0=a0, a1=a1, x=at[0], y=at[1], soft=70, tile=tile)
    if line[-1][0] > 0.05 and not open:
        m, base = n if a1 - a0 > 359.9 else n + 1, len(s.verts)
        s.verts += [(at[0] + line[-1][0] * math.cos(math.radians(a0 + (a1 - a0) * i / n)), at[1] + line[-1][0] * math.sin(math.radians(a0 + (a1 - a0) * i / n)), line[-1][1]) for i in range(m)]
        s.faces.append(tuple(range(base, base + m)))
        s.mats.append("roof")
    for k in range(seams):
        _rib(s, line, 360.0 * (k + 0.5) / seams, 0.06, seam, "roof", at)


def _rib(s, line, deg, width, out, mat, at=(0, 0), taper=1.0, back=0.03):
    """A strip up a round surface that follows its outline, `out` proud of it."""
    c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    rows, m = [], len(line)
    for k, (r, z) in enumerate(line):
        p, q = line[max(0, k - 1)], line[min(m - 1, k + 1)]
        d = math.dist(p, q) or 1
        nr, nz = (q[1] - p[1]) / d, -(q[0] - p[0]) / d
        w = width / 2 * (1 + (taper - 1) * k / (m - 1))
        rows.append([(rr * c - u * n + at[0], rr * n + u * c + at[1], zz) for u, rr, zz in ((-w, r - nr * back, z - nz * back), (-w, r + nr * out, z + nz * out), (w, r + nr * out, z + nz * out), (w, r - nr * back, z - nz * back))])
    for i in range(3):
        base = len(s.verts)
        s.verts += [row[j] for row in rows for j in (i, i + 1)]
        for k in range(m - 1):
            s.wraps[len(s.faces)] = {}
            s.faces.append((base + 2 * k, base + 2 * k + 1, base + 2 * k + 3, base + 2 * k + 2))
            s.mats.append(mat)
    for row in (rows[0], rows[-1]):
        _quads(s, mat, row)


@_g("trim")
def uscap_ribs(s, line, n, width, out, at=(0, 0), first=0.0, taper=1.0, only=None):
    """`n` ribs up a dome, following the outline [[radius, z], ...], the first at `first` degrees; `taper` is their width at the top as a share."""
    for k in only or range(n):
        _rib(s, line, first + 360.0 * k / n, width, out, "trim", at, taper)


def _along(line, z):
    """The point of an outline at the height z and the slope there (outward normal)."""
    for (r0, z0), (r1, z1) in zip(line, line[1:]):
        if z0 <= z <= z1 and z1 > z0:
            t, d = (z - z0) / (z1 - z0), math.dist((r0, z0), (r1, z1))
            return r0 + (r1 - r0) * t, ((z1 - z0) / d, -(r1 - r0) / d)
    raise ValueError(f"no point of the outline at z = {z}")


@_g("trim")
def uscap_ports(s, line, rows, at=(0, 0), glass=GLASS, n=0, only=None):
    """Windows in the skin of a dome, each in a raised frame that stands on the slope: `rows` are {"z", "n", "first", "w", "h", "top": round | full | flat,
    "frame", "hood"}."""
    for row in rows:
        r, (nr, nz) = _along(line, row["z"])
        w, h, f = row["w"], row["h"], row.get("frame", 0.2)
        for k in only or range(row["n"]):
            start = len(s.verts)
            o = {"at": 0.0, "w": w, "sill": -h / 2, "head": h / 2, "top": row.get("top", "round")}
            if o["top"] == "full":
                outer, inner = [[(g * math.cos(TAU * i / 12), e * math.sin(TAU * i / 12)) for i in range(12)] for g, e in ((w / 2 + f, h / 2 + f), (w / 2, h / 2))]
            else:
                outer, inner = _hole(o, f), _hole(o)
            _ring(s, outer, inner, -row.get("out", 0.22), 0.05, "trim", hide="back")
            _pane(s, inner, -0.03, glass)
            if row.get("hood"):
                _shelf(s, -w / 2 - f - 0.12, w / 2 + f + 0.12, -row.get("out", 0.22) - 0.25, h / 2 + f, h / 2 + f + 0.14, "trim", 0.1)
            # lean the frame back onto the slope: its up is the direction up the outline
            s.verts[start:] = [(x, y * nr + v * nz, v * nr - y * nz) for x, y, v in s.verts[start:]]
            s.verts[start:] = [(x, y, v + row["z"]) for x, y, v in s.verts[start:]]
            _out(s, start, row.get("first", 0.0) + 360.0 * k / row["n"], r, *at)


@_g("trim")
def uscap_ringcolumns(s, n, r, z0, z1, radius, first=0.0, at=(0, 0), order="corinthian", sides=10, flutes=0, skip=(), top=0.86, only=None):
    """`n` columns in a circle of radius `r`, the first at `first` degrees; `skip` or `only` lists their numbers."""
    for k in range(n):
        if k in skip or (only is not None and k not in only):
            continue
        d = math.radians(first + 360.0 * k / n)
        _column(s, at[0] + r * math.cos(d), at[1] + r * math.sin(d), z0, z1, radius, "trim", sides, order, flutes, d, top)


@_g("trim")
def uscap_ringpilasters(s, n, r, z0, z1, width, out=0.15, first=0.0, at=(0, 0), order="corinthian", inward=False, skip=(), fine=False, base=True, degs=None, only=None):
    """`n` pilasters round a drum of radius `r`, or round a room when `inward`; `degs` lists their directions instead."""
    for k, d in enumerate(degs if degs is not None else [first + 360.0 * k / n for k in range(n)]):
        if k in skip or (only is not None and k not in only):
            continue
        start = len(s.verts)
        _pil(s, 0.0, width, out, z0, z1, "trim", order, fine=fine, base=base, back=0.06)
        (_in if inward else _out)(s, start, d, r, *at)


@_g("trim")
def uscap_ringrail(s, r, z, height, n, each, thick=0.3, at=(0, 0), post=0.55, first=0.0, course=0.0, only=None):
    """A balustrade round a dome: `n` pedestals, the first at `first` degrees, and `each` balusters between two of them. `course` is a solid course below."""
    t, x, y = thick / 2, *at
    m = len(only) if only else n
    _spin(s, [(r - t, z - course), (r - t, z + height * 0.17), (r + t, z + height * 0.17), (r + t, z - course)][::-1], "trim", n=m * 2, a0=first, a1=first + 360 * m / n, x=x, y=y)
    _spin(s, [(r - t * 1.15, z + height * 0.84), (r + t * 1.15, z + height * 0.84), (r + t * 1.15, z + height), (r - t * 1.15, z + height)], "trim", n=m * 2, a0=first, a1=first + 360 * m / n, x=x, y=y, closed=True)
    gap = TAU * r / n
    for k in range(m):
        start, f0 = len(s.verts), len(s.faces)
        s.box(-post / 2, -t * 1.3, z - course, post / 2, t * 1.3, z + height + 0.05, "trim")
        _bare(s, f0, (2, z - course))
        _out(s, start, first + 360.0 * k / n, r, *at)
        for i in range(each):
            g = min(0.1, gap / each * 0.24)
            d = first + 360.0 * (k + (post / 2 + (gap - post) * (i + 0.5) / each) / gap) / n
            start = len(s.verts)
            e, c = z + 0.165 * height, z + 0.845 * height
            _strip(s, [[(p * q, v * q, zz) for p, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for zz, q in ((e, g * 0.7), (e + (c - e) * 0.32, g), (c, g * 0.55))], "trim")
            _out(s, start, d, r, *at)


@_g("trim")
def uscap_consoles(s, n, r, z0, z1, width, reach, first=0.0, at=(0, 0), lean=0.0, only=None):
    """Scrolled brackets standing round a dome: `n` of them, `reach` deep at the foot; `lean` moves their tops in."""
    h = z1 - z0
    for k in only or range(n):
        start, f0 = len(s.verts), len(s.faces)
        side = [(0.3, 0), (-reach, 0), (-reach * 1.0, 0.22 * h), (-reach * 0.62, 0.36 * h), (-reach * 0.4 + lean * 0.6, 0.6 * h), (-reach * 0.66 + lean, 0.78 * h), (-reach * 0.62 + lean, h), (0.3 + lean, h)]
        s.solid([(-width / 2, p, z0 + v) for p, v in side], [(width / 2, p, z0 + v) for p, v in side], "trim")
        _out(s, start, first + 360.0 * k / n, r, *at)


@_g("trim")
def uscap_dome_base(s, face, wide, notch, z, slope=0.0, cornice=None, open_=16.5):
    """The cross-shaped iron base of the dome: four long faces `face` from the middle and `wide` long, stepped back by `notch` at their ends and joined
    by diagonals. `z` [foot, top]; `slope` is how far it leans in; `cornice` [z0, z1, out] a molded band."""
    h = wide / 2

    def ring(f):
        q = [(f, h), (f - notch, h), (h, f - notch), (h, f)]
        return [(x * c - y * n, x * n + y * c) for c, n in ((1, 0), (0, 1), (-1, 0), (0, -1)) for x, y in q]
    lo, hi = ring(face), ring(face - slope)
    for i in range(16):
        j = (i + 1) % 16
        _quads(s, "trim", [(*lo[i], z[0]), (*lo[j], z[0]), (*hi[j], z[1]), (*hi[i], z[1])])
    for i in range(16):  # the flat top, open in the middle over the Rotunda
        a, b = hi[i], hi[(i + 1) % 16]
        g = [(open_ * p[0] / math.hypot(*p), open_ * p[1] / math.hypot(*p)) for p in (a, b)]
        _quads(s, "trim", [(*a, z[1]), (*b, z[1]), (*g[1], z[1]), (*g[0], z[1])])
    if cornice:
        z0, z1, out = cornice
        t = (z0 - z[0]) / (z[1] - z[0])
        path = ring(face - slope * t)
        first = len(s.faces)
        q = z1 - z0
        s.sweep([(-0.3, 0), (0.1 * out, 0), (0.35 * out, 0.4 * q), (0.95 * out, 0.45 * q), (out, 0.85 * q), (0.6 * out, q), (-0.3, q)], [(*p, z0) for p in path], "trim", closed=True)
        for i in range(first, len(s.faces)):
            s.wraps.pop(i, None)


@_g("trim")
def uscap_modillions(s, n, r, z0, z1, width, reach, first=0.0, at=(0, 0), only=None):
    """Small blocks under a round cornice."""
    for k in only or range(n):
        start, f0 = len(s.verts), len(s.faces)
        s.box(-width / 2, -reach, z0, width / 2, 0.05, z1, "trim")
        _bare(s, f0, (1, 0.05), (2, z1))
        _out(s, start, first + 360.0 * k / n, r, *at)


@_g("wall")
def uscap_drum(s, n, r, z0, z1, t, first=0.0, at=(0, 0), opening=None, back=True, inside=None, skip=(), frame=0.12, deep=0.25, glass=GLASS, case=0.2, panes=(2, 4), lit=True, only=None):
    """A drum of `n` flat bays whose corners lie on the radius `r`: the middle of the first bay is at `first` degrees. `opening` {"w", "sill", "head",
    "top"} is cut in each bay and glazed, unless its number is in `skip`. `back` draws the room side too."""
    half, flat = r * math.sin(math.pi / n), r * math.cos(math.pi / n)
    for k in range(n):
        if only is not None and k not in only:
            continue
        start, face = len(s.verts), len(s.faces)
        holes = [{**opening, "at": 0.0}] if opening and k not in skip else []
        cut = [(-half, z0), (half, z1), (-half, z1)]
        _sheet(s, cut, holes, 0.0, t, "wall", inside)
        _bare(s, face, (0, half), (0, -half), *(() if back else ((1, t),)))
        inner = half * (flat - t) / flat
        s.verts[start:] = [(x * (inner / half if y > t - 1e-6 and abs(abs(x) - half) < 1e-6 else 1), y, z) for x, y, z in s.verts[start:]]
        for o in holes:
            _ring(s, _hole(o, 0.012), _hole(o, -frame), deep, deep + 0.1, "trim", hide="outer")
            pane, y = _hole(o, -frame + 0.01), deep + 0.05
            _pane(s, pane, y, glass)
            if lit:
                _pane(s, pane, y + 0.02, SKY, back=True)
            if case:
                _ring(s, _hole(o, case), _hole(o, -0.01), -0.09, 0.01, "trim", hide="back")
            w, lo, hi = o["w"] / 2 - frame, o["sill"] + frame, o["head"] - frame
            spring = hi - w if o.get("top") == "round" else hi
            for i in range(1, panes[0]):
                x = -w + 2 * w * i / panes[0]
                _quads(s, "trim", [(x - 0.03, y - 0.03, lo), (x + 0.03, y - 0.03, lo), (x + 0.03, y - 0.03, hi if panes[0] == 2 else spring), (x - 0.03, y - 0.03, hi if panes[0] == 2 else spring)])
            for j in range(1, panes[1] + (o.get("top") == "round")):
                z = lo + (spring - lo) * j / panes[1]
                _quads(s, "trim", [(-w, y - 0.036, z - 0.03), (w, y - 0.036, z - 0.03), (w, y - 0.036, z + 0.03), (-w, y - 0.036, z + 0.03)])
        _out(s, start, first + 360.0 * k / n, flat, *at)


@_g("wall")
def uscap_round_wall(s, r, z0, z1, t, n=96, openings=(), at=(0, 0), outside=False, reveal=None):
    """The wall of a round room of radius `r`, seen from inside, `t` thick: `openings` {"deg", "w", "sill", "head"} are flat-headed.
    `outside` draws its outer face too."""
    step = TAU / n
    cuts = []
    for o in openings:
        h = math.asin(o["w"] / 2 / r)
        cuts.append((math.radians(o["deg"]) % TAU, h, o["sill"], o["head"]))
    turns = {round(i * step, 6) for i in range(n)}
    for c, h, *_ in cuts:
        near = {a for a in turns if abs((a - c + math.pi) % TAU - math.pi) < h + step * 0.3}
        turns -= {a for a in near if abs((a - c + math.pi) % TAU - math.pi) > h - step * 0.3}
        turns |= {round((c + h) % TAU, 6), round((c - h) % TAU, 6)}
    turns = sorted(turns)
    zs = sorted({z0, z1} | {min(max(v, z0), z1) for *_, lo, hi in cuts for v in (lo, hi)})

    def hole(a, z):
        return any(abs((a - c + math.pi) % TAU - math.pi) < h and lo < z < hi for c, h, lo, hi in cuts)
    m, k = len(turns), len(zs) - 1
    grid = [[hole((turns[i] + ((turns[(i + 1) % m] - turns[i]) % TAU) / 2) % TAU, (zs[j] + zs[j + 1]) / 2) for j in range(k)] for i in range(m)]

    def pt(i, z, q):
        a = turns[i % m]
        return (at[0] + q * math.cos(a), at[1] + q * math.sin(a), z)
    for q, inner in ((r, True), (r + t, False)) if outside else ((r, True),):
        base = len(s.verts)
        s.verts += [pt(i, z, q) for z in zs for i in range(m)]
        run = [0.0]
        for i in range(m):
            run.append(run[-1] + ((turns[(i + 1) % m] - turns[i]) % TAU) * q)
        for i in range(m):
            for j in range(k):
                if grid[i][j]:
                    continue
                e = (i + 1) % m
                f = (base + j * m + i, base + j * m + e, base + (j + 1) * m + e, base + (j + 1) * m + i)
                s.wraps[len(s.faces)] = {f[0]: (run[i], zs[j]), f[1]: (run[i + 1], zs[j]), f[2]: (run[i + 1], zs[j + 1]), f[3]: (run[i], zs[j + 1])}
                s.faces.append(f)
                s.mats.append("wall")
    tone = reveal or "wall"
    for i in range(m):
        for j in range(k):
            if not grid[i][j]:
                continue
            a, b, u, v = i, i + 1, zs[j], zs[j + 1]
            for gone, quad in ((grid[i - 1][j], [pt(a, u, r), pt(a, u, r + t), pt(a, v, r + t), pt(a, v, r)]), (grid[(i + 1) % m][j], [pt(b, u, r), pt(b, u, r + t), pt(b, v, r + t), pt(b, v, r)]),
                               (j > 0 and grid[i][j - 1] or j == 0, [pt(a, u, r), pt(b, u, r), pt(b, u, r + t), pt(a, u, r + t)]), (j < k - 1 and grid[i][j + 1], [pt(a, v, r), pt(b, v, r), pt(b, v, r + t), pt(a, v, r + t)])):
                if not gone:
                    _quads(s, tone, quad)


@_g("wall")
def uscap_coffers(s, line, rows, n, first=0.0, at=(0, 0), rib=0.22, deep=0.25, steps=1, tone=None, only=None):
    """The inside of a dome with sunk square panels: `line` [[radius, z], ...] is its inner outline from the foot up, cut into `rows` rows of `n`.
    `tone` colors the backs of the panels."""
    total = [0.0]
    for p, q in zip(line, line[1:]):
        total.append(total[-1] + math.dist(p, q))

    def on(d):
        d = min(max(d, 0.0), total[-1])
        i = 0
        while i < len(line) - 2 and d > total[i + 1]:
            i += 1
        t = (d - total[i]) / (total[i + 1] - total[i])
        (r0, z0), (r1, z1) = line[i], line[i + 1]
        e = total[i + 1] - total[i]
        return r0 + (r1 - r0) * t, z0 + (z1 - z0) * t, (z1 - z0) / e, -(r1 - r0) / e
    # rows shrink with the radius, so the panels stay square
    weights, d = [], 0.0
    for k in range(rows):
        weights.append(on(total[-1] * (k + 0.5) / rows)[0] + 0.25 * line[0][0])
    edge = [0.0]
    for w in weights:
        edge.append(edge[-1] + total[-1] * w / sum(weights))

    def pt(d, a, back):
        r, z, nr, nz = on(d)
        r, z = r + nr * back, z + nz * back
        return (at[0] + r * math.cos(a), at[1] + r * math.sin(a), z)
    for k in only or range(n):
        a0, a1 = math.radians(first + 360.0 * k / n), math.radians(first + 360.0 * (k + 1) / n)
        for u, v in zip(edge, edge[1:]):
            r = on((u + v) / 2)[0]
            g, e = rib / 2 / max(r, 0.5), rib / 2
            loops = [(u, v, a0, a1, 0.0), (u + e, v - e, a0 + g, a1 - g, 0.0)]
            for m in range(steps):
                q = (m + 1) / steps
                loops.append((u + e * (1 + 0.7 * q), v - e * (1 + 0.7 * q), a0 + g * (1 + 0.7 * q), a1 - g * (1 + 0.7 * q), deep * q))
            pts = [[pt(p, x, b), pt(p, y, b), pt(q_, y, b), pt(q_, x, b)] for p, q_, x, y, b in loops]
            for a, b in zip(pts, pts[1:]):
                for i in range(4):
                    j = (i + 1) % 4
                    _quads(s, "wall", [a[i], a[j], b[j], b[i]])
            _quads(s, tone or "wall", pts[-1])


@_g("metal")
def uscap_skeleton(s, inner, outer, n, first=0.0, at=(0, 0), hoops=4, thick=0.11, webs=6, only=None):
    """The bare iron ribs of a dome under construction: `n` trussed ribs between two outlines [[radius, z], ...] with the same number of points, and hoops."""
    m, some = len(outer), len(only) if only else n
    for k in range(some):
        c, e = math.cos(math.radians(first + 360.0 * k / n)), math.sin(math.radians(first + 360.0 * k / n))
        p = [(at[0] + r * c, at[1] + r * e, z) for r, z in inner]
        q = [(at[0] + r * c, at[1] + r * e, z) for r, z in outer]
        for i in range(m - 1):
            _stick(s, p[i], p[i + 1], thick, "metal", 4)
            _stick(s, q[i], q[i + 1], thick, "metal", 4)
            _stick(s, p[i], q[i + 1], thick * 0.7, "metal", 3)
        _stick(s, p[-1], q[-1], thick, "metal", 4)
    for h in range(hoops):
        r, z = outer[round((m - 1) * (h + 1) / hoops)]
        _spin(s, [(r - thick, z - thick), (r + thick, z - thick), (r + thick, z + thick), (r - thick, z + thick)], "metal", n=some, a0=first, a1=first + 360 * some / n, x=at[0], y=at[1], closed=True)


@_g("wood")
def uscap_tower(s, x, y, half, z0, z1, levels, mast=0.0, boom=(0.0, 0.0, 0.0), size=0.28, taper=1.0):
    """A braced timber tower standing on z0 with `levels` stages, a mast `mast` high above it and a crane arm `boom` [reach, direction in degrees, rise]."""
    def corners(k):
        g, z = half * (1 + (taper - 1) * k / levels), z0 + (z1 - z0) * k / levels
        return [(x + g, y + g, z), (x - g, y + g, z), (x - g, y - g, z), (x + g, y - g, z)]
    for k in range(levels):
        a, b = corners(k), corners(k + 1)
        for i in range(4):
            j = (i + 1) % 4
            _stick(s, a[i], b[i], size, "wood", 4)
            _stick(s, b[i], b[j], size * 0.7, "wood", 4)
            _stick(s, a[i], b[j], size * 0.5, "wood", 4)
            _stick(s, a[j], b[i], size * 0.5, "wood", 4)
    if mast:
        _stick(s, (x, y, z1 - 1.5), (x, y, z1 + mast), size * 1.1, "wood", 6)
        reach, deg, rise = boom
        tip = (x + reach * math.cos(math.radians(deg)), y + reach * math.sin(math.radians(deg)), z1 + rise)
        _stick(s, (x, y, z1 + 0.4), tip, size * 0.8, "wood", 6)
        _stick(s, (x, y, z1 + mast - 0.1), tip, 0.05, IRON, 3)
        for i in range(4):
            _stick(s, (x, y, z1 + mast - 0.2), corners(levels)[i], 0.05, IRON, 3)
        _stick(s, tip, (tip[0], tip[1], tip[2] - 6), 0.04, IRON, 3)


@_g("trim")
def uscap_freedom(s, x, y, z, h, turn=0.0, tone="trim"):
    """The bronze figure on the dome, simplified: a robed woman facing `turn` degrees, a crested helmet, one hand on a sheathed sword, a shield and wreath at the other."""
    start = len(s.verts)
    k = h / 6.0
    robe = [(0.98, 0.0), (0.92, 0.5), (0.80, 1.5), (0.74, 2.4), (0.80, 3.0), (0.62, 3.5), (0.74, 4.05), (0.78, 4.4), (0.52, 4.72), (0.24, 4.82)]
    n, rings = 20, []
    for r, v in robe:  # folds: every other point stands in
        f = 0.12 * max(0.0, 1 - v / 3.4)
        rings.append([(r * k * (1 - f * (i % 2)) * math.cos(TAU * i / n), r * k * 0.86 * (1 - f * (i % 2)) * math.sin(TAU * i / n), v * k) for i in range(n)])
    _strip(s, rings, "trim")
    _spin(s, [(0.22 * k, 4.75 * k), (0.2 * k, 4.95 * k), (0.31 * k, 5.12 * k), (0.34 * k, 5.35 * k), (0.42 * k, 5.4 * k), (0.4 * k, 5.6 * k), (0.2 * k, 5.78 * k), (0.001, 5.82 * k)], "trim", n=12, soft=100)
    s.prism([(0.42 * k, 5.5 * k), (0.5 * k, 5.7 * k), (0.2 * k, 6.0 * k), (-0.35 * k, 5.95 * k), (-0.62 * k, 5.5 * k), (-0.5 * k, 5.2 * k), (-0.3 * k, 5.6 * k)], -0.08 * k, 0.08 * k, "trim")
    for e, hand in ((-1, (0.75, -0.95, 2.75)), (1, (0.55, 1.05, 2.9))):  # arms, seen from the figure facing +x
        elbow = (0.12 * k, e * 1.0 * k, 3.45 * k)
        _stick(s, (0, e * 0.62 * k, 4.35 * k), elbow, 0.2 * k, "trim", 6)
        _stick(s, elbow, tuple(v * k for v in hand), 0.17 * k, "trim", 6)
    _stick(s, (0.8 * k, -0.98 * k, 2.85 * k), (0.72 * k, -1.02 * k, 0.05), 0.09 * k, "trim", 5)
    first = len(s.verts)
    s.solid([(0.62 * k, (0.75 + a * 0.42) * k, v * k) for a, v in ((-1, 0.9), (0, 0.35), (1, 0.9), (1, 2.3), (0, 2.45), (-1, 2.3))],
            [(0.78 * k, (0.75 + a * 0.42) * k, v * k) for a, v in ((-1, 0.9), (0, 0.35), (1, 0.9), (1, 2.3), (0, 2.45), (-1, 2.3))], "trim")
    c, e = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    s.verts[start:] = [(x + u * c - v * e, y + u * e + v * c, z + w) for u, v, w in s.verts[start:]]


# ---------------------------------------------------------------- the Rotunda

@_g("trim")
def uscap_paintings(s, r, items, at=(0, 0), wood="#8a6a35", tones=("#8b97a0", "#a08a68", "#57493a")):
    """Large framed paintings on the wall of a round room: `items` {"deg", "w", "sill", "head"}. Each canvas is a plain stand-in (sky, a crowd, ground), not a copy."""
    for i, o in enumerate(items):
        start, h, lo, hi = len(s.verts), o["w"] / 2, o["sill"], o["head"]
        d = r - math.sqrt(r * r - h * h) + 0.05
        o = {"at": 0.0, "w": o["w"], "sill": lo, "head": hi}
        _ring(s, _hole(o), _hole(o, -0.34), -0.16 - d, 0.0, wood, hide="back")
        _ring(s, _hole(o, -0.33), _hole(o, -0.42), -0.10 - d, 0.0, "#c9a55a", hide="back")
        y, x0, x1, u, v = -0.05 - d, -h + 0.41, h - 0.41, lo + 0.41, hi - 0.41
        w, q = x1 - x0, v - u

        def shape(pts, tone, k):
            _quads(s, tone, [(x0 + w * a, y - 0.006 * k, u + q * b_) for a, b_ in pts])
        f = (lambda a: 1 - a) if i % 2 else (lambda a: a)  # every other one turned round

        def part(pts, tone, k):
            pts = [(f(a), b_) for a, b_ in pts]
            shape(pts[::-1] if i % 2 else pts, tone, k)
        part([(0, 0.5), (1, 0.5), (1, 1), (0, 1)], tones[0], 0)
        part([(0, 0), (1, 0), (1, 0.5), (0, 0.5)], tones[2], 0)
        part([(0, 0.42), (1, 0.42), (1, 0.56), (0.7, 0.62), (0.45, 0.57), (0.2, 0.66), (0, 0.6)], "#6d7a7c", 1)
        part([(0, 0), (1, 0), (1, 0.2), (0.6, 0.26), (0.3, 0.2), (0, 0.27)], "#3e352b", 1)
        for (cx, cz, rx, rz), tone in (((0.3, 0.36, 0.22, 0.17), "#4a3d33"), ((0.72, 0.33, 0.2, 0.13), "#55463a")):
            part([(cx + rx * math.cos(TAU * k / 12), cz + rz * math.sin(TAU * k / 12)) for k in range(12)], tone, 2 if tone != tones[1] else 3)
        _in(s, start, items[i]["deg"], r, *at)


@_g("trim")
def uscap_frieze(s, r, z0, z1, n=76, at=(0, 0), tones=("#85837d", "#cbc8c0", "#b3b0a8")):
    """The painted band round the Rotunda that imitates carved relief: a grey ground and `n` pale figures as flat stand-ins."""
    _spin(s, [(r, z0), (r, z1)], tones[0], n=72, x=at[0], y=at[1])
    h = z1 - z0
    for k in range(n):  # a robed body, a head and a reaching arm, each a flat shape a few centimeters proud
        start, up, tone = len(s.verts), h * (0.72 + 0.045 * ((k * 5) % 5)), tones[1 + k % 2]
        g, lean, y = h * (0.10 + 0.02 * ((k * 7) % 4)), h * 0.05 * (((k * 3) % 5) - 2), -0.05 - 0.008 * (k % 3)
        body = [(-g * 1.2, 0.05 * h), (g * 1.2, 0.05 * h), (g * 0.8 + lean, up * 0.5), (g * 0.95 + lean, up * 0.74), (lean, up * 0.84), (-g * 0.95 + lean, up * 0.74), (-g * 0.8 + lean, up * 0.5)]
        head = [(lean + h * 0.055 * math.cos(TAU * i / 6), up * 0.91 + h * 0.065 * math.sin(TAU * i / 6)) for i in range(6)]
        e = 1 if k % 3 else -1
        arm = [(lean + e * g * 0.7, up * 0.72), (lean + e * g * 2.1, up * (0.5 + 0.13 * (k % 4))), (lean + e * g * 2.0, up * (0.43 + 0.13 * (k % 4))), (lean + e * g * 0.7, up * 0.6)]
        for n_, shape in enumerate((body, head, arm)):
            _quads(s, tone, [(x, y - 0.006 * n_, z0 + v) for x, v in shape])
        _in(s, start, 360.0 * k / n, r, *at)


@_g("trim")
def uscap_canopy(s, line, at=(0, 0), n=48, tones=("#d9a94e", "#e6c98a", "#c9b7a0", "#8fa3ad", "#b98a72", "#7f8d94")):
    """The painted bowl high in the dome, seen from below: `line` [[radius, z], ...] from its rim to its middle. Patches of the fresco's main tones and
    rings of small figures stand in for the picture; it is not a copy."""
    m = len(line)
    for k in range(m - 1):
        (r0, z0), (r1, z1) = line[k], line[k + 1]
        sect = n // (1 if k < m // 2 else 2) if k < m - 2 else n // 2
        warm = k / (m - 2)
        for i in range(sect):
            a, b = TAU * i / sect, TAU * (i + 1) / sect
            tone = tones[0] if warm > 0.75 else tones[1] if warm > 0.5 else tones[2 + (i * 5 + k * 3) % 4] if k == 0 else tones[(1, 2, 3, 1, 2)[(i * 3 + k) % 5]]
            q = [(at[0] + r * math.cos(t), at[1] + r * math.sin(t), z) for r, z, t in ((r0, z0, a), (r0, z0, b), (r1, z1, b), (r1, z1, a))]
            _quads(s, tone, q if r1 > 0.01 else q[:3])
    for ring, count, size in ((0.8, 36, 0.95), (0.36, 15, 0.7)):
        d = ring * line[0][0]
        for (r1, z1), (r0, z0) in zip(line, line[1:]):
            if r0 <= d <= r1:
                z = z0 + (z1 - z0) * (d - r0) / (r1 - r0)
                sl = (z0 - z1) / (r1 - r0)
        for i in range(count):
            t = TAU * i / count
            c, e, tone = math.cos(t), math.sin(t), ("#efe0c2", "#a5503f", "#5d7486", "#e0c27e", "#7a6a86")[i % 5]
            pts = [(d + size, -0.3), (d + size, 0.3), (d, 0.42), (d - size * 0.7, 0.16), (d - size, 0.0), (d - size * 0.7, -0.16), (d, -0.42)]
            _quads(s, tone, [(at[0] + p * c - q * e, at[1] + p * e + q * c, z - (p - d) * sl - 0.09 - 0.012 * (i % 3)) for p, q in pts])


@_g("trim")
def uscap_paving(s, rings, z, at=(0, 0), n=72, tones=("#b9ad99", "#9a8f7e", "#cfc5b1")):
    """A round stone floor in rings: `rings` the radii from the middle out; alternate tones, laid just above the slab."""
    for k, (a, b) in enumerate(zip(rings, rings[1:])):
        _spin(s, [(b, z), (max(a, 0.001), z)], tones[k % len(tones)], n=n, x=at[0], y=at[1])


@_g("trim")
def uscap_doorcases(s, r, items, at=(0, 0), frame=0.45, relief=True):
    """Stone frames round the doors of a round room, each with a cornice on scrolls and, with `relief`, a carved panel above: {"deg", "w", "sill", "head"}."""
    for o in items:
        start, h = len(s.verts), o["w"] / 2 + 0.02
        d = r - math.sqrt(r * r - (h + frame) ** 2)
        q = {"at": 0.0, "w": 2 * h, "sill": o["sill"], "head": o["head"] + 0.02}
        _ring(s, _footed(q, frame, o["sill"]), _footed(q, 0.0, o["sill"]), -d - 0.1, 0.02, "trim", closed=False, hide="back")
        z = o["head"] + frame
        _shelf(s, -h - frame, h + frame, -d - 0.06, z, z + 0.35, "trim", 0.0)
        _shelf(s, -h - frame - 0.25, h + frame + 0.25, -d - 0.42, z + 0.35, z + 0.6, "trim", 0.0)
        if relief:
            u, v = o.get("panel", (z + 1.0, z + 2.8))
            p = {"at": 0.0, "w": 1.5, "sill": u, "head": v}
            _ring(s, _hole(p, 0.16), _hole(p), -d - 0.12, 0.0, "trim", hide="back")
            _pane(s, _hole(p, 0.02), -d - 0.02, "#96938c")
            for k in range(3):
                _figure(s, (k - 1) * 0.42, -d - 0.03, u + 0.05, (v - u) * (0.86 - 0.08 * (k % 2)), "trim", arm=(k % 3) - 1)
        _in(s, start, o["deg"], r, *at)


# ---------------------------------------------------------------- the terraces

@_g("trim")
def uscap_terrace_wall(s, runs, z0, z1, step=0.0, out=0.12, coping=0.35, panel=True):
    """The face of a terrace: a plinth, a coping and shallow piers `step` apart with sunk panels between them; `runs` {"a", "b", "skip": [[from, to]]}."""
    for run in runs:
        start, length = len(s.verts), math.dist(run["a"], run["b"])
        _shelf(s, 0, length, -out * 1.6, z0, z0 + 0.5, "trim", 0.02)
        _shelf(s, 0, length, -out * 2.2, z1 - coping, z1 - 0.006, "trim", 0.02)
        n = max(1, round(length / step)) if step else 0
        for k in range(n + 1 if n else 0):
            x = 0.45 + (length - 0.9) * k / n
            if any(u < x < v for u, v in run.get("skip", ())):
                continue
            _shelf(s, x - 0.45, x + 0.45, -out, z0 + 0.5, z1 - coping, "trim", 0.02, under=False)
        _run(s, start, run["a"], run["b"])


@_g("metal")
def uscap_lamps(s, items, h=3.2, globe="~#efe9d6"):
    """Bronze lamp standards [x, y, z] with a cluster of globes."""
    for x, y, z in items:
        _spin(s, [(0.42, z), (0.4, z + 0.25), (0.2, z + 0.45), (0.13, z + 0.9), (0.09, z + h * 0.8), (0.16, z + h * 0.84)], "metal", n=8, x=x, y=y, soft=80)
        for k in range(5):
            r = 0.0 if k == 4 else 0.42
            c, e, v = x + r * math.cos(TAU * k / 4), y + r * math.sin(TAU * k / 4), z + h * (1.0 if k == 4 else 0.86)
            _spin(s, [(0.02, v - 0.17), (0.17, v - 0.05), (0.17, v + 0.06), (0.001, v + 0.18)], globe, n=6, x=c, y=e, soft=100)


# ---------------------------------------------------------------- what stood here before

@_g("wall")
def uscap_oval(s, rx, ry, z0, z1, t, bays, at=(0, 0), openings=None, skip=(), slopes=(), tone="#6f6a5f"):
    """An oval hall: `bays` flat stretches of wall round an ellipse with half axes `rx` and `ry`, a window {"w", "sill", "head", "top"} in each, and
    a roof in `slopes` [out from the wall, z] from the eaves up, in the tone `tone`."""
    ring = [(at[0] + rx * math.cos(TAU * k / bays), at[1] + ry * math.sin(TAU * k / bays)) for k in range(bays)]
    for k in range(bays):
        a, b = ring[k], ring[(k + 1) % bays]
        start, face, length = len(s.verts), len(s.faces), math.dist(a, b)
        holes = [{**openings, "at": length / 2}] if openings and k not in skip else []
        _sheet(s, [(0, z0), (length, z1), (0, z1)], holes, 0.0, t, "wall")
        _bare(s, face, (1, t))
        for o in holes:
            _pane(s, _hole(o, 0.02), t * 0.6, GLASS)
            _quads(s, "trim", [(o["at"] - 0.04, t * 0.6 - 0.03, o["sill"]), (o["at"] + 0.04, t * 0.6 - 0.03, o["sill"]), (o["at"] + 0.04, t * 0.6 - 0.03, o["head"]), (o["at"] - 0.04, t * 0.6 - 0.03, o["head"])])
        _run(s, start, a, b)
    for (d0, h0), (d1, h1) in zip(slopes, slopes[1:]):
        for k in range(bays):
            p, q = TAU * k / bays, TAU * (k + 1) / bays
            _quads(s, tone, [(at[0] + (rx + d) * math.cos(u), at[1] + (ry + d) * math.sin(u), h) for d, u, h in ((d0, p, h0), (d0, q, h0), (d1, q, h1), (d1, p, h1))])
    if slopes:
        d, h = slopes[-1]
        base = len(s.verts)
        s.verts += [(at[0] + (rx + d) * math.cos(TAU * k / bays), at[1] + (ry + d) * math.sin(TAU * k / bays), h) for k in range(bays)]
        s.faces.append(tuple(range(base, base + bays)))
        s.mats.append(tone)


@_g("wood")
def uscap_braces(s, rx, ry, z, reach, n, size=0.25, skip=()):
    """Beams that lean on an oval wall from the height `z` down to the ground `reach` out."""
    for k in range(n):
        if k in skip:
            continue
        c, e = math.cos(TAU * k / n), math.sin(TAU * k / n)
        _stick(s, (rx * c, ry * e, z), ((rx + reach * (1 + 4 / z)) * c, (ry + reach * (1 + 4 / z)) * e, -4.0), size / 1.4, "wood", 4)


@_g("roof")
def uscap_gable(s, x0, x1, y0, y1, z, rise, thick=0.12):
    """A plain gabled roof over a passage that runs north to south."""
    m = (x0 + x1) / 2
    for e, x in ((0, x0), (1, x1)):
        q = [(x, y0, z), (x, y1, z), (m, y1, z + rise), (m, y0, z + rise)]
        s.solid(q, [(a, b, c + thick) for a, b, c in q], "roof")
    for y in (y0 + 0.15, y1 - 0.15):
        _quads(s, "roof", [(x0 + 0.2, y, z), (x1 - 0.2, y, z), (m, y, z + rise)])


@_g("wall")
def uscap_wood_passage(s, x0, x1, y0, y1, z0, z1, floors, rise, window=(1.0, 1.0), roof="#5d5a54", bays=12):
    """A covered passage of rough boards that runs north to south: a row of `bays` small windows above each of `floors`, and a gabled roof."""
    for a, b in (((x1, y0), (x1, y1)), ((x0, y1), (x0, y0))):
        length = y1 - y0
        holes = [{"at": length * (k + 0.5) / bays, "w": window[0], "sill": f + 1.2, "head": f + 1.2 + window[1]} for f in floors for k in range(bays)]
        uscap_wall(s, a, b, z0, z1, 0.2, openings=holes)
        start = len(s.verts)
        for o in holes:
            _pane(s, _hole(o, 0.02), 0.1, GLASS)
        for k in range(bays + 1):
            u = 0.12 + (length - 0.24) * k / bays
            _shelf(s, u - 0.08, u + 0.08, -0.05, z0, z1 - 0.05, "wall", 0.02, under=False)
        _run(s, start, a, b)
    first = len(s.mats)
    uscap_gable(s, x0 - 0.3, x1 + 0.3, y0, y1, z1 - 0.1, rise)
    s.mats[first:] = [roof] * (len(s.mats) - first)


@_g("trim")
def uscap_lunette(s, x, y, half, z0, rise, back, roof="#7d8f86"):
    """A wide half-round window facing east at the foot of a low dome, with a curved roof running back into it."""
    n = 14
    arc = [(half * math.cos(math.pi * i / n), rise * math.sin(math.pi * i / n)) for i in range(n + 1)]
    big = [((half + 0.45) * math.cos(math.pi * i / n), (rise + 0.4) * math.sin(math.pi * i / n)) for i in range(n + 1)]
    start = len(s.verts)
    _ring(s, [(p, z0 + q) for p, q in big], [(p, z0 + q) for p, q in arc], -0.25, 0.1, "trim", closed=False)
    _pane(s, [(p, z0 + q) for p, q in arc], 0.0, GLASS)
    for i in range(1, 12):
        p = -half + 2 * half * i / 12
        top = rise * math.sqrt(max(0.0, 1 - (p / half) ** 2))
        _quads(s, "trim", [(p - 0.06, -0.04, z0), (p + 0.06, -0.04, z0), (p + 0.06, -0.04, z0 + top), (p - 0.06, -0.04, z0 + top)])
    _quads(s, "trim", [(-half * 0.93, -0.05, z0 + rise * 0.3), (half * 0.93, -0.05, z0 + rise * 0.3), (half * 0.93, -0.05, z0 + rise * 0.36), (-half * 0.93, -0.05, z0 + rise * 0.36)])
    _strip(s, [[(p, 0.02, z0 + q - 0.03) for p, q in big], [(p, back, z0 + q - 0.03) for p, q in big]], roof, closed=False)
    _run(s, start, (x, y), (x, y + 1))


@_g("wall")
def uscap_face4(s, x0, y0, x1, y1, z0, z1, t=0.5, openings=((), (), (), ()), panels=0.0, base=None):
    """Four plain walls round a rectangle (south, east, north, west), each with its openings; `panels` spaces shallow piers along them."""
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for k in range(4):
        a, b = ring[k], ring[(k + 1) % 4]
        uscap_wall(s, a, b, z0, z1, t, openings=openings[k])
        if base:
            uscap_courses(s, [{"a": a, "b": b, "openings": openings[k]}], z0, base[0], base[1], out=base[2])
        if panels:
            start, length = len(s.verts), math.dist(a, b)
            n = max(1, round(length / panels))
            for i in range(n + 1):
                x = 0.35 + (length - 0.7) * i / n
                _shelf(s, x - 0.35, x + 0.35, -0.12, z0, z1 - 0.02, "wall", 0.02, under=False)
            _run(s, start, a, b)


@_g("wall")
def uscap_octagon(s, across, z0, z1, t=0.8, panel=None, at=(0, 0)):
    """An eight-sided drum whose flats face the axes, `across` between opposite flats. `panel` [width, height, z of its middle] sinks one panel into each face."""
    flat = across / 2
    half = flat * math.tan(math.pi / 8)
    for k in range(8):
        start, face = len(s.verts), len(s.faces)
        hole = [{"at": 0.0, "w": panel[0], "sill": panel[2] - panel[1] / 2, "head": panel[2] + panel[1] / 2}] if panel else []
        _sheet(s, [(-half, z0), (half, z1), (-half, z1)], hole, 0.0, t, "wall")
        _bare(s, face, (1, t), (0, half), (0, -half))
        for o in hole:
            _pane(s, _hole(o, 0.02), 0.22, "wall")
            _ring(s, _hole(o, -0.25), _hole(o, -0.45), 0.12, 0.23, "wall", hide="back")
        _out(s, start, 45.0 * k, flat, *at)


@_g("trim")
def uscap_skirt_panels(s, n, r, z0, z1, w, first=0.0, at=(0, 0), inward=False, frame=0.16, out=0.1):
    """Raised frames round a drum or a room, one in each of `n` bays: flat panels that catch the light."""
    for k in range(n):
        start = len(s.verts)
        o = {"at": 0.0, "w": w, "sill": z0, "head": z1}
        sag = r - math.sqrt(r * r - w * w / 4)
        d = (0.0 if not inward else sag)
        _ring(s, _hole(o), _hole(o, -frame), -out - d, 0.25, "trim", hide="back")
        (_in if inward else _out)(s, start, first + 360.0 * k / n, r, *at)


@_g("trim")
def uscap_reliefs(s, r, items, at=(0, 0), ground="#96938c"):
    """Framed carved panels on the wall of a round room; a wreath and two sprays stand in for each carving."""
    for o in items:
        start, h = len(s.verts), o["w"] / 2
        d = r - math.sqrt(r * r - h * h) + 0.04
        q = {"at": 0.0, "w": o["w"], "sill": o["sill"], "head": o["head"]}
        _ring(s, _hole(q), _hole(q, -0.18), -0.12 - d, 0.0, "trim", hide="back")
        _pane(s, _hole(q, -0.17), -0.02 - d, ground)
        m, t = (o["sill"] + o["head"]) / 2, (o["head"] - o["sill"]) / 2 - 0.3
        a = [(t * 0.82 * math.cos(TAU * k / 16), m + t * 0.82 * math.sin(TAU * k / 16)) for k in range(16)]
        b = [(t * 0.66 * math.cos(TAU * k / 16), m + t * 0.66 * math.sin(TAU * k / 16)) for k in range(16)]
        _ring(s, a, b, -0.12 - d, -d, "trim", hide="back")
        _spin_flat(s, 0.0, m, t * 0.3, -0.14 - d, "trim", 12)
        for e in (-1, 1):
            for k, g in enumerate((0.4, 0.34)):  # curling leaf scrolls on both sides
                x, q_ = e * (t * 1.33 + k * t * 0.78), t * g
                a = [(x + q_ * math.cos(TAU * n / 10), m + q_ * 1.15 * math.sin(TAU * n / 10)) for n in range(10)]
                b = [(x + q_ * 0.74 * math.cos(TAU * n / 10), m + q_ * 0.85 * math.sin(TAU * n / 10)) for n in range(10)]
                if abs(x) + q_ < h - 0.2:
                    _ring(s, a, b, -0.12 - d, -d, "trim", hide="back")
                    _spin_flat(s, x, m, q_ * 0.32, -0.1 - d, "trim")
        _in(s, start, o["deg"], r, *at)


def _spin_flat(s, x, z, r, y, mat, n=8):
    base = len(s.verts)
    s.verts += [(x + r * math.cos(TAU * k / n), y, z + r * 1.25 * math.sin(TAU * k / n)) for k in range(n)]
    s.faces.append(tuple(range(base, base + n)))
    s.mats.append(mat)


@_g("wall")
def uscap_terrace_face(s, path, foot, z1, step=4.6, courses=7, windows=None):
    """The marble retaining wall of a terrace along a `path` (outside on the right) whose foot falls with the lawn: `foot` is its height at each point.
    Raised courses between piers `step` apart, a plinth and a coping; `windows` {"w", "sill", "head", "top"} opens one in each bay."""
    pts = [tuple(v) for v in path]
    for (p, q), f0, f1 in zip(_legs(pts), foot, foot[1:]):
        length = math.dist(p, q)
        n = max(1, round(length / step))
        wide, low = length / n, min(f0, f1)
        holes = [{**windows, "at": wide * (k + 0.5)} for k in range(n)] if windows and length > 8 else []
        uscap_wall(s, p, q, low, z1 + 0.02, 0.8, openings=holes)

        def at(x):
            return f0 + (f1 - f0) * x / length
        mark = len(s.verts)
        for o in holes:
            _pane(s, _hole(o, 0.02), 0.45, GLASS)
        h = (z1 - 0.42 - low) / courses
        for k in range(n):
            x0, x1 = wide * k + 0.55, wide * (k + 1) - 0.55
            for c in range(courses if not holes and x1 - x0 > 0.4 else 0):
                v0, v1 = low + c * h, low + (c + 1) * h - 0.07
                if v1 > max(at(x0), at(x1)) + 0.3:
                    _shelf(s, x0, x1, -0.06, v0, v1, "wall", 0.01, under=False)
        _shelf(s, -0.28, length + 0.28, -0.3, z1 - 0.42, z1 + 0.35, "wall", 0.35)
        for k in range(n + 1):
            x = min(max(wide * k, 0.5), length - 0.5)
            _shelf(s, x - 0.5, x + 0.5, -0.13, low, z1 - 0.42, "wall", 0.02, under=False)
        _run(s, mark, p, q)


@_g("trim")
def uscap_wreaths(s, n, r, z, size, first=0.0, at=(0, 0)):
    """`n` small carved wreaths in the frieze of a round room."""
    for k in range(n):
        start = len(s.verts)
        a, b = [[(q * math.cos(TAU * i / 10), z + q * math.sin(TAU * i / 10)) for i in range(10)] for q in (size, size * 0.6)]
        _ring(s, a, b, -0.09, 0.02, "trim", hide="back")
        _in(s, start, first + 360.0 * k / n, r, *at)


@_g("wall")
def uscap_tilted(s, outline, high, low, curb=None):
    """A paved surface that falls evenly in the x direction: from the height `high` [x, z] to `low` [x, z]. `curb` [x, z] closes the step up at that x."""
    def z(x):
        return high[1] + (low[1] - high[1]) * (x - high[0]) / (low[0] - high[0])
    _quads(s, "wall", [(x, y, z(x)) for x, y in outline])
    if curb:
        ys = [y for x, y in outline if abs(x - curb[0]) < 1e-6]
        _quads(s, "wall", [(curb[0], max(ys), z(curb[0]) - 0.02), (curb[0], min(ys), z(curb[0]) - 0.02), (curb[0], min(ys), curb[1]), (curb[0], max(ys), curb[1])])


@_g("trim")
def uscap_flatglass(s, items, height, rim=0.7, bars=3.0, glass="#6b7d84", stone="#6e6c68"):
    """Flat glass roofs of rooms under the ground, [x0, y0, x1, y1], each in a dark stone rim `height` high with bars over the glass."""
    for x0, y0, x1, y1 in items:
        for q in ((x0, y0, x1, y0 + rim), (x0, y1 - rim, x1, y1), (x0, y0 + rim, x0 + rim, y1 - rim), (x1 - rim, y0 + rim, x1, y1 - rim)):
            f0 = len(s.faces)
            s.box(q[0], q[1], -1.6, q[2], q[3], height, stone)
            _bare(s, f0, (2, -1.6))
        _quads(s, glass, [(x0 + rim, y0 + rim, height - 0.12), (x1 - rim, y0 + rim, height - 0.12), (x1 - rim, y1 - rim, height - 0.12), (x0 + rim, y1 - rim, height - 0.12)])
        n = max(1, round((x1 - x0) / bars))
        for k in range(1, n):
            x = x0 + (x1 - x0) * k / n
            _quads(s, stone, [(x - 0.06, y0 + rim, height - 0.1), (x + 0.06, y0 + rim, height - 0.1), (x + 0.06, y1 - rim, height - 0.1), (x - 0.06, y1 - rim, height - 0.1)])
