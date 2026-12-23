"""The original Pennsylvania Station, New York (new-york-penn-station): this building's own generators.

Meters, z up. A run goes from `a` to `b` ([x, y]) with its outside on the right-hand side. Parts that repeat (a bay of the vaults, a steel
arch, a stair) are drawn from their own middle and placed by the component's position and turn, so the file holds each shape once.
Whatever is laid on a surface stands at least 6 mm proud of it. The small drawing tools below were first made for the Capitol model.
Sizes all come from the components: nothing here is a fact about the building.
"""
import math

from ..generators import generator

B = "new-york-penn-station"
GLASS, SKY, DARK, STEEL = "#2b3134", "~#c9d0cc", "#1d1a18", "#3b3f3d"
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
        s.solid([(r * 1.0, -r * 0.13, h * 0.6), (r * 1.4, -r * 0.13, h * 0.66), (r * 1.4, r * 0.13, h * 0.66), (r * 1.0, r * 0.13, h * 0.6)],
                [(r * 1.12, -r * 0.13, h * 0.89), (r * 1.48, -r * 0.13, h * 0.89), (r * 1.48, r * 0.13, h * 0.89), (r * 1.12, r * 0.13, h * 0.89)], mat)
        a = TAU * (k + 0.5) / 4
        s.verts[first:] = [(u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a), w) for u, v, w in s.verts[first:]]
    slab, reach = [], r * 1.62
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
            for i in range(flutes * 3):
                g = TAU * i / (flutes * 3)
                ring.append((x + q * (1.0 if i % 3 else 0.9) * math.cos(g), y + q * (1.0 if i % 3 else 0.9) * math.sin(g), lo + (hi - lo) * t))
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
def pnyc_wall(s, a, b, z0, z1, t, openings=(), inside=None, reveal=None, top=None, back=True):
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
def pnyc_windows(s, runs, deep=0.35, frame=0.12, bar=0.05, glass=GLASS, tone="trim", case=0.0, proud=0.08, lit=False, stone=None):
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
def pnyc_lunette(s, w, sill, head, mullions=(), mull=0.9, deep=0.6, bars=(16, 8), bar=0.09, frame=0.35, glass="#58656a", iron="#4a4f4c", light="~#e3e4da", thick=0.12, stone="wall", ring=0.0, key=0.0, inside=0.0, room=None):
    """A great half-round window in a wall whose outside faces -y at y = 0, its middle at x = 0: stone uprights at `mullions`, and a grid of metal
    bars `bars` [across, up] on both sides of the glass. Dark glass outside, daylight glass inside."""
    o = {"at": 0.0, "w": w, "sill": sill, "head": head, "top": "half"}
    y = deep
    for grow, d, mat, back in ((0.02, y, glass, False), (0.02, y + thick, light, True)):
        _pane(s, _edge(o, grow), d, mat, back)
    r, tall = w / 2, head - sill
    top = lambda x, g=0.0: sill + tall * math.sqrt(max(0.0, 1 - (x / (r - g)) ** 2)) if abs(x) < r - g else sill
    reach = lambda z: r * math.sqrt(max(0.0, 1 - ((z - sill) / tall) ** 2))
    for side, d in ((-1, y - 0.05), (1, y + thick + 0.05)):
        for i in range(1, bars[0]):
            x = -r + w * i / bars[0]
            k = bar * (2.0 if i % 4 == 0 else 1.0)
            q = [(x - k / 2, d, sill), (x + k / 2, d, sill), (x + k / 2, d, top(x + k / 2)), (x - k / 2, d, top(x - k / 2))]
            _quads(s, iron, q if side < 0 else q[::-1])
        for j in range(1, bars[1]):
            z = sill + tall * j / bars[1]
            k = bar * (2.0 if j % 4 == 0 else 1.0)
            e = d + side * 0.012
            m0, m1 = reach(z - k / 2), reach(z + k / 2)
            q = [(-m0, e, z - k / 2), (m0, e, z - k / 2), (m1, e, z + k / 2), (-m1, e, z + k / 2)]
            _quads(s, iron, q if side < 0 else q[::-1])
        _strip(s, [[(x, d + side * 0.03, z) for x, z in _edge(o, 0.02)], [(x, d + side * 0.03, z) for x, z in _edge(o, -frame)]], iron, closed=True)
    if ring:  # the raised arch round it, outside and (`inside`: the wall's thickness) in the room
        for y0, y1, hide in ((-0.18, 0.01, "back"),) + (((inside - 0.01, inside + 0.18, None),) if inside else ()):
            _ring(s, _edge(o, ring), _edge(o, 0.1), y0, y1, stone if y0 < 0 else (room or stone), closed=False, hide=hide)
    if key:
        s.solid([(-key * 0.36, -0.55, head - 0.1), (key * 0.36, -0.55, head - 0.1), (key * 0.36, 0.01, head - 0.1), (-key * 0.36, 0.01, head - 0.1)],
                [(-key * 0.5, -0.8, head + ring + 0.3), (key * 0.5, -0.8, head + ring + 0.3), (key * 0.5, 0.01, head + ring + 0.3), (-key * 0.5, 0.01, head + ring + 0.3)], stone)
    for x in mullions:
        for y0, y1 in ((0.12, y - 0.09), (y + thick + 0.09, y + thick + 0.5)):
            s.solid([(x - mull / 2, y0, sill), (x + mull / 2, y0, sill), (x + mull / 2, y1, sill), (x - mull / 2, y1, sill)],
                    [(x - mull / 2, y0, top(x - mull / 2)), (x + mull / 2, y0, top(x + mull / 2)), (x + mull / 2, y1, top(x + mull / 2)), (x - mull / 2, y1, top(x - mull / 2))], stone if y0 < y else (room or stone))


@_g("wall")
def pnyc_courses(s, runs, z0, z1, n, out=0.06, joint=0.06, block=0.0):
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


# ---------------------------------------------------------------- the orders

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
def pnyc_columns(s, at, z0, z1, radius, order="doric", sides=16, flutes=0, turn=0.0, top=0.84, block=0.0):
    """Free columns at each [x, y] of `at`: order doric (plain Roman), ionic or corinthian. `block` stands them on square pedestals."""
    for x, y in at:
        _order(s, x, y, z0, z1, radius, "trim", sides, order, flutes, math.radians(turn), top, block)


@_g("trim")
def pnyc_pilasters(s, runs, z0, z1, width, out=0.2, order="doric", base=True, fine=False):
    """Flat pilasters on walls: `runs` are {"a", "b", "at": distances, "wide": another width}."""
    for run in runs:
        start = len(s.verts)
        for x in run["at"]:
            _pil(s, x, run.get("wide", width), out, z0, z1, "trim", order, base=base, fine=fine)
        _run(s, start, run["a"], run["b"])


@_g("trim")
def pnyc_entablature(s, z, height, depth, path, closed=False, back=0.02, teeth=0, blocks=0, parts="full", face=0.0, inner=0.0):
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
def pnyc_balustrade(s, z, height, path, closed=False, posts=6.0, post=0.7, step=0.5, thick=0.34):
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
def pnyc_pediment(s, a, b, z, depth, rise, cornice=0.7, out=0.9, sunk=0.6, blocks=0, roof="roof", back=True):
    """A gable over a pavilion: its front runs from `a` to `b` (outside on the right), its roof goes back `depth`."""
    start, w = len(s.verts), math.dist(a, b)
    m, k = w / 2, rise / (w / 2 + out)
    top, h, first = z + rise, cornice, len(s.faces)
    _flat(s, [(0.02, z - 0.01), (w - 0.02, z - 0.01), (m, z + (m - 0.02) * k)], sunk, sunk + 0.12, "trim")
    _bare(s, first, (1, sunk + 0.12))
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
    if back and depth > sunk + 1:
        _flat(s, [(0.02, z), (w - 0.02, z), (m, top - out * k - 0.2)], depth - 0.12, depth - 0.02, "trim")
    _run(s, start, a, b)


# ---------------------------------------------------------------- blocks, floors, roofs, steps

@_g("wall")
def pnyc_boxes(s, items, under=True):
    """Plain blocks [x0, y0, z0, x1, y1, z1], with a tone as an optional seventh value."""
    for x0, y0, z0, x1, y1, z1, *tone in items:
        f0 = len(s.faces)
        s.box(x0, y0, z0, x1, y1, z1, tone[0] if tone else "wall")
        if not under:
            _bare(s, f0, (2, z0))


@_g("wall")
def pnyc_floor(s, outline, z, thick, holes=(), under=None, edge=None, patches=(), curb=0.0):
    """A level floor or flat roof over an outline of [x, y] points, cut by `holes` (outlines). `under` is the tone of its ceiling side, `edge` of the
    holes' sides. `patches` [x0, y0, x1, y1, tone] are laid 8 mm proud on top (glass lenses, borders)."""
    _plate(s, [tuple(p) for p in outline], [[tuple(p) for p in h] for h in holes], lambda u, v: (u, v, z), lambda u, v: (u, v, z - thick), "wall", under, edge)
    for x0, y0, x1, y1, tone in patches:
        _quads(s, tone, [(x0, y0, z + 0.008), (x1, y0, z + 0.008), (x1, y1, z + 0.008), (x0, y1, z + 0.008)])


@_g("wall")
def pnyc_slope(s, items, thick=0.4, under=None):
    """Sloping floors and lean-to roofs: each item lists its upper corners [x, y, z]; the slab is `thick` deep below them."""
    for top in items:
        first = len(s.faces)
        s.solid([(x, y, z - thick) for x, y, z in top], [tuple(p) for p in top], "wall")
        if under:
            s.mats[first] = under


@_g("roof")
def pnyc_roof(s, rings, cap=None):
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


@_g("roof")
def pnyc_gables(s, width, y0, y1, eave, rise, cross=(), over=0.0, thick=0.25):
    """The roof of the great room: a ridge along y from `y0` to `y1` over a span `width` in x, its middle at x = 0, and across it low gables
    `cross` [y, half width, rise] on both sides, over the great windows. A thin sheet with its edge turned down by `thick`."""
    h = width / 2 + over
    z = lambda x: eave + rise * (1 - abs(x) / (width / 2))
    for g in (-1, 1):
        _quads(s, "roof", [(0, y0, z(0)), (g * h, y0, z(h)), (g * h, y1, z(h)), (0, y1, z(0))])
        for y in (y0, y1):
            _quads(s, "roof", [(0, y, z(0)), (g * h, y, z(h)), (g * h, y, z(h) - thick), (0, y, z(0) - thick)])
        for c, half, up in cross:
            deep = width / 2 * (1 - up / rise)
            for e in (-1, 1):
                _quads(s, "roof", [(g * h, c + e * half, eave), (g * h, c, eave + up), (g * deep, c, eave + up), (g * width / 2, c + e * half, eave)])
                _quads(s, "roof", [(g * h, c + e * half, eave), (g * h, c, eave + up), (g * h, c, eave + up - thick), (g * h, c + e * half, eave - thick)])


@_g("trim")
def pnyc_steps(s, width, z0, z1, n, go, cheek=0.0, cheek_top=0.25, solid=True, rail=0.0, wall="trim", iron=STEEL, soffit=0.0):
    """A straight stair, its top edge along x (middle at x = 0) at y = 0, going down toward -y. `solid` fills it to z0, otherwise it has a sloping
    underside `soffit` thick. `cheek` is the width of the sloping side walls, `rail` the height of metal rails."""
    rise, w = (z1 - z0) / n, width / 2
    for k in range(n):
        y, z = -k * go, z1 - (k + 1) * rise
        _quads(s, "trim", [(-w, y, z), (w, y, z), (w, y, z + rise), (-w, y, z + rise)])
        if k < n - 1:
            _quads(s, "trim", [(-w, y - go, z), (w, y - go, z), (w, y, z), (-w, y, z)])
    end = -(n - 1) * go
    for e in (-1, 1):
        x = e * w
        if solid:
            _quads(s, "trim", [(x, 0, z0), (x, 0, z1), (x, end, z0 + rise), (x, end, z0)])
        if cheek:
            x0, x1 = sorted((x + e * 0.006, x + e * (0.006 + cheek)))
            low = z0 if solid else None
            lo = [(x0, 0.0, low if solid else z1 - soffit - 0.3), (x1, 0.0, low if solid else z1 - soffit - 0.3), (x1, end - 0.3, z0), (x0, end - 0.3, z0)]
            s.solid(lo, [(x0, 0.0, z1 + cheek_top), (x1, 0.0, z1 + cheek_top), (x1, end - 0.3, z0 + rise + cheek_top), (x0, end - 0.3, z0 + rise + cheek_top)], wall)
        if rail:
            g = x - e * 0.12
            for up in (1.0, 0.55):
                _stick(s, (g, 0, z1 + rail * up), (g, end, z0 + rise + rail * up), 0.035, iron, 4)
            m = max(2, round(-end / 1.8))
            for i in range(m + 1):
                yy = end * i / m
                zz = z1 + (z0 + rise - z1) * i / m
                _stick(s, (g, yy, zz - rise), (g, yy, zz + rail), 0.03, iron, 4)
    if not solid and soffit:
        _quads(s, wall, [(-w, 0, z1 - soffit), (w, 0, z1 - soffit), (w, end, z0), (-w, end, z0)])


@_g("metal")
def pnyc_rails(s, runs, z, h=1.1, step=0.0, r=0.03, solid=None):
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


# ---------------------------------------------------------------- sculpture

def _eagle(s, x, y, z, h, mat, turn=0.0):
    """A standing eagle with folded wings, on its own low block: a plain stand-in."""
    start = len(s.verts)
    s.box(-h * 0.24, -h * 0.24, 0, h * 0.24, h * 0.24, h * 0.12, mat)
    _spin(s, [(h * 0.12, h * 0.11), (h * 0.21, h * 0.36), (h * 0.2, h * 0.58), (h * 0.1, h * 0.78), (h * 0.11, h * 0.9), (0.001, h)], mat, n=8, soft=100)
    s.solid([(-0.03 * h, -h * 0.1, h * 0.8), (0.03 * h, -h * 0.1, h * 0.8), (0.03 * h, -h * 0.1, h * 0.91), (-0.03 * h, -h * 0.1, h * 0.91)], [(-0.01 * h, -h * 0.21, h * 0.8), (0.01 * h, -h * 0.21, h * 0.8), (0.01 * h, -h * 0.2, h * 0.85), (-0.01 * h, -h * 0.2, h * 0.85)], mat)
    for e in (-1, 1):  # half-spread wings: a shoulder piece and long feathers below it
        s.solid([(e * h * 0.1, -h * 0.14, h * 0.62), (e * h * 0.34, -h * 0.1, h * 0.66), (e * h * 0.34, h * 0.06, h * 0.66), (e * h * 0.1, h * 0.16, h * 0.62)],
                [(e * h * 0.12, -h * 0.1, h * 0.8), (e * h * 0.36, -h * 0.05, h * 0.92), (e * h * 0.36, h * 0.04, h * 0.92), (e * h * 0.1, h * 0.12, h * 0.8)], mat)
        for k in range(4):
            u0, u1 = 0.13 + 0.065 * k, 0.185 + 0.065 * k
            low, y0 = 0.16 + 0.05 * k, -0.13 + 0.012 * k
            s.solid([(e * h * u0, h * (y0 + 0.05), h * low), (e * h * u1, h * (y0 + 0.05), h * (low + 0.03)), (e * h * u1, h * 0.1, h * (low + 0.03)), (e * h * u0, h * 0.12, h * low)],
                    [(e * h * u0, h * y0, h * 0.64), (e * h * u1, h * y0, h * 0.67), (e * h * u1, h * 0.05, h * 0.67), (e * h * u0, h * 0.1, h * 0.64)], mat)
    c, n = math.cos(turn), math.sin(turn)
    s.verts[start:] = [(x + u * c - v * n, y + u * n + v * c, z + w) for u, v, w in s.verts[start:]]


@_g("trim")
def pnyc_eagles(s, items):
    """Stone eagles [x, y, z, height, turn in degrees] (turn 0 looks toward -y): plain stand-ins."""
    for x, y, z, h, turn in items:
        _eagle(s, x, y, z, h, "trim", math.radians(turn))


def _rose(s, r0, r1, y0, y1, z, mat, n=24, wave=0.0):
    """A thick ring in the wall's plane round (0, z), from y0 (front) to y1; `wave` makes it leafy."""
    rings = []
    for r, y in ((r1, y1), (r1, (y0 + y1) / 2), ((r0 + r1) / 2, y0), (r0, (y0 + y1) / 2), (r0, y1)):
        rings.append([((r + (wave if i % 2 else -wave) * (r > r0)) * math.cos(TAU * i / n), y, z + (r + (wave if i % 2 else -wave) * (r > r0)) * math.sin(TAU * i / n)) for i in range(n)])
    _strip(s, rings, mat)


@_g("trim")
def pnyc_clock(s, r, z, figure=0.0, gap=0.6, eagles=0.0, spread=0.0, base=None, face="#d9d3c0", hands="#24211e", hour=(4, 0)):
    """A stone clock in a wreath between two draped figures, with an eagle beyond each: plain stand-ins. It faces -y at y = 0, the dial's middle at
    height `z`. `base` [width, height, depth] is the block they stand on, its top `z` - `r` * 1.35."""
    foot = z - r * 1.35
    if base:
        w, h, d = base
        s.box(-w / 2, -0.35, foot - h, w / 2, d, foot, "trim")
        s.box(-w / 2 - 0.12, -0.47, foot - 0.25, w / 2 + 0.12, d + 0.02, foot + 0.01, "trim")
    s.solid([(-r * 1.2, 0.05, foot), (r * 1.2, 0.05, foot), (r * 1.2, 0.75, foot), (-r * 1.2, 0.75, foot)], [(-r * 0.95, 0.05, z + r * 0.9), (r * 0.95, 0.05, z + r * 0.9), (r * 0.95, 0.75, z + r * 0.9), (-r * 0.95, 0.75, z + r * 0.9)], "trim")
    _rose(s, r * 1.0, r * 1.34, -0.4, 0.3, z, "trim", 28, r * 0.05)
    _pane(s, [(r * 1.02 * math.cos(TAU * i / 28), z + r * 1.02 * math.sin(TAU * i / 28)) for i in range(28)], -0.12, face)
    for i in range(12):
        a = TAU * i / 12
        _bar(s, (r * 0.78 * math.cos(a), z + r * 0.78 * math.sin(a)), (r * 0.94 * math.cos(a), z + r * 0.94 * math.sin(a)), r * 0.05, -0.135, -0.125, hands)
    hh, mm = hour
    for turn, long, wide in (((hh + mm / 60) / 12, 0.5, 0.08), (mm / 60, 0.8, 0.05)):
        a = TAU * (0.25 - turn)
        _bar(s, (-0.1 * r * math.cos(a), z - 0.1 * r * math.sin(a)), (r * long * math.cos(a), z + r * long * math.sin(a)), r * wide, -0.15, -0.14 + (0.002 if long > 0.6 else 0), hands)
    if figure:
        for e in (-1, 1):
            _figure(s, e * (r * 1.34 + gap), 0.15, foot, figure, "trim", turn=-e * 0.35, lean=-e * 0.06, arm=-e)
    if eagles:
        for e in (-1, 1):
            _eagle(s, e * (spread or r * 1.34 + gap * 2 + 1.0), 0.2, foot, eagles, "trim", 0.0)


@_g("trim")
def pnyc_figures(s, items):
    """Draped stand-ins for statues: [x, y, z, height, turn in degrees] with an optional sixth value 1 for a seated one."""
    for i, (x, y, z, h, turn, *sit) in enumerate(items):
        _figure(s, x, y, z, h, "trim", math.radians(turn), sit=bool(sit and sit[0]), arm=(1, 0, -1)[i % 3])


# ---------------------------------------------------------------- vaults

def _coffer(s, at, q, face, shape, m, deep, panel, rim, boss=None):
    """One sunk coffer in the cell q = (u0, u1, v0, v1): `at(u, v, d)` places a point d outside the surface. `m` is the margin (0 to 0.5)."""
    u0, u1, v0, v1 = q
    cell = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    a0, a1, b0, b1 = u0 + (u1 - u0) * m[0], u1 - (u1 - u0) * m[0], v0 + (v1 - v0) * m[1], v1 - (v1 - v0) * m[1]
    if shape == "octagon":
        k = 0.29
        ca, cb = (a1 - a0) * k, (b1 - b0) * k
        ring = [(a0 + ca, b0), (a1 - ca, b0), (a1, b0 + cb), (a1, b1 - cb), (a1 - ca, b1), (a0 + ca, b1), (a0, b1 - cb), (a0, b0 + cb)]
        faces = [[cell[0], cell[1], ring[1], ring[0]], [cell[1], ring[2], ring[1]], [cell[1], cell[2], ring[3], ring[2]], [cell[2], ring[4], ring[3]],
                 [cell[2], cell[3], ring[5], ring[4]], [cell[3], ring[6], ring[5]], [cell[3], cell[0], ring[7], ring[6]], [cell[0], ring[0], ring[7]]]
    else:
        ring = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        faces = [[cell[i], cell[(i + 1) % 4], ring[(i + 1) % 4], ring[i]] for i in range(4)]
    _quads(s, face, *[[at(*p, 0.0) for p in f] for f in faces])
    cu, cv = (a0 + a1) / 2, (b0 + b1) / 2
    n = len(ring)
    if shape == "octagon":  # a first, shallower step
        one, two = ([(cu + (p - cu) * g, cv + (r - cv) * g) for p, r in ring] for g in (0.88, 0.7))
        half = deep * 0.5
        for i in range(n):
            j = (i + 1) % n
            _quads(s, rim, [at(*ring[i], 0.0), at(*ring[j], 0.0), at(*one[j], half), at(*one[i], half)])
            _quads(s, face, [at(*one[i], half), at(*one[j], half), at(*two[j], half), at(*two[i], half)])
        ring = two
        ins = [(cu + (p - cu) * 0.84, cv + (r - cv) * 0.84) for p, r in ring]
        _quads(s, rim, *[[at(*ring[i], half), at(*ring[(i + 1) % n], half), at(*ins[(i + 1) % n], deep), at(*ins[i], deep)] for i in range(n)])
    else:
        ins = [(cu + (p - cu) * 0.8, cv + (r - cv) * 0.8) for p, r in ring]
        _quads(s, rim, *[[at(*ring[i], 0.0), at(*ring[(i + 1) % n], 0.0), at(*ins[(i + 1) % n], deep), at(*ins[i], deep)] for i in range(n)])
    _quads(s, panel, [at(*p, deep) for p in ins])
    if boss:
        du, dv = (a1 - a0) * 0.13, (b1 - b0) * 0.13
        tip, low = at(cu, cv, deep * 0.35), [at(cu + i * du, cv + j * dv, deep - 0.01) for i, j in ((-1, 0), (0, -1), (1, 0), (0, 1))]
        _quads(s, boss, *[[low[i], low[(i + 1) % 4], tip] for i in range(4)])


def _webs(width, bay, spring, rise, cross, rise2=None, reach=0.0):
    """The four curved fields of a groin vault: (place(t, turn, d), foot of the field at an angle, its outer end). `rise2` is the height of the
    cross barrel when it is lower than the long one; `reach` carries it on past the long barrel's springing."""
    w, c, l, low = width / 2, cross, bay / 2, rise2 or rise

    def main(e):  # part of the long barrel, on the side y = e
        def at(t, a, d=0.0):
            nx, nz = math.cos(a) / w, math.sin(a) / rise
            n = math.hypot(nx, nz)
            return (w * math.cos(a) + d * nx / n, e * t, spring + rise * math.sin(a) + d * nz / n)
        return at, (lambda a: c * math.sqrt(max(0.0, 1 - min(1.0, rise * math.sin(a) / low) ** 2))), l

    def side(e):  # part of the cross barrel, on the side x = e
        def at(t, a, d=0.0):
            ny, nz = math.cos(a) / c, math.sin(a) / low
            n = math.hypot(ny, nz)
            return (e * t, c * math.cos(a) + d * ny / n, spring + low * math.sin(a) + d * nz / n)
        return at, (lambda a: w * math.sqrt(max(0.0, 1 - (low * math.sin(a) / rise) ** 2))), w + reach
    return [main(1), main(-1)], [side(1), side(-1)]


@_g("wall")
def pnyc_groin(s, width, bay, spring, rise, cross, rows=12, cell=3.0, shape="octagon", margin=(0.12, 0.12), deep=0.5, face="wall", panel="wall", rim="wall", boss=None,
               band=0.0, start=0, rib=0.0, rib_deep=0.35, rib_tone="wall", rise2=None, reach=0.0, ring=0.0, rows2=None, seg=1):
    """One bay of a great coffered groin vault, seen from below, its middle at x = y = 0: the long barrel spans `width` (x), the cross barrel
    2 x `cross` of the bay's length `bay` (y). `rows` coffers go round each half circle, about `cell` long; `band` keeps a plain strip that wide at
    the bay's ends, `start` leaves that many rows plain above the springing. `rib` draws a band across at both ends of the bay."""
    mains, sides = _webs(width, bay, spring, rise, cross, rise2, reach)
    for webs, edge, rows in ((mains, band, rows), (sides, ring, rows2 or rows)):
        for at, foot, end in webs:
            stop = end - edge
            long = stop - 0.0
            n = max(1, round(long / cell))
            step = long / n
            for k in range(rows):
                a0, a1 = math.pi * k / rows, math.pi * (k + 1) / rows
                low = max(foot(a0), foot(a1), foot((a0 + a1) / 2))
                if edge:
                    _quads(s, face, [at(stop, a0), at(end, a0), at(end, a1), at(stop, a1)])
                t, m = stop, 0
                while t - step >= low - 1e-6 and start <= k < rows - start:
                    _coffer(s, at, (t - step, t, a0, a1), face, shape, margin, deep, panel, rim, boss)
                    if boss and t < stop - 1e-6 and k + 1 < rows - start:  # small lozenges between the octagons
                        u, v = step * 0.21, (a1 - a0) * 0.21
                        _quads(s, panel, [at(t - u, a1, -0.03), at(t, a1 - v, -0.03), at(t + u, a1, -0.03), at(t, a1 + v, -0.03)])
                    t -= step
                if t - low >= 0.55 * step and start <= k < rows - start:  # a shorter one next to the groin
                    _coffer(s, at, (low + 0.01, t, a0, a1), face, shape, margin, deep, panel, rim, boss)
                    t = low + 0.01
                for i in range(seg):  # a finer edge along the groin
                    b0, b1 = a0 + (a1 - a0) * i / seg, a0 + (a1 - a0) * (i + 1) / seg
                    q = [at(foot(b0), b0), at(t, b0), at(t, b1), at(foot(b1), b1)]
                    q = [p for m, p in enumerate(q) if math.dist(p, q[m - 1]) > 1e-4]
                    if len(q) > 2:
                        _quads(s, face, q)
    if rib:
        for e in (-1, 1):
            y0, y1 = sorted((e * (bay / 2 - 0.004), e * (bay / 2 - rib)))
            line = [(math.cos(math.pi * i / 24), math.sin(math.pi * i / 24)) for i in range(25)]
            f = lambda d: [((width / 2 - d) * c, spring + (rise - d) * n) for c, n in line]
            low, up = f(rib_deep), f(-0.05)
            _strip(s, [[(x, y0, z) for x, z in low], [(x, y1, z) for x, z in low]], rib_tone, closed=False)
            for y in (y0, y1):
                for i in range(24):
                    _quads(s, rib_tone, [(low[i][0], y, low[i][1]), (low[i + 1][0], y, low[i + 1][1]), (up[i + 1][0], y, up[i + 1][1]), (up[i][0], y, up[i][1])])


@_g("wall")
def pnyc_barrel(s, width, length, spring, rise, bays, rows=9, glass=(), cell=0.0, margin=(0.12, 0.12), deep=0.25, rib=0.0, rib_deep=0.25, face="wall", panel="wall", rim="wall",
                light="~#dfe3dc", dark="#6b7678", bars=0, iron=STEEL, shape="square", ends=()):
    """A barrel vault along y (its middle at x = 0, from y = 0 to `length`) with an arched rib at each bay. The rows named in `glass` are skylight panes:
    daylight below, dark glass 3 cm above; the others hold coffers about `cell` long (0 for plain). `bars` sets glazing bars per bay.
    `ends` closes the half-round end walls at 0 and / or 1."""
    w, step = width / 2, length / bays

    def at(t, a, d=0.0):
        nx, nz = math.cos(a) / w, math.sin(a) / rise
        n = math.hypot(nx, nz)
        return (w * math.cos(a) + d * nx / n, t, spring + rise * math.sin(a) + d * nz / n)
    for k in range(rows):
        a0, a1 = math.pi * k / rows, math.pi * (k + 1) / rows
        for b in range(bays):
            t0, t1 = b * step, (b + 1) * step
            if k in glass:
                _quads(s, light, [at(t0, a0), at(t1, a0), at(t1, a1), at(t0, a1)])
                _quads(s, dark, [at(t0, a0, 0.03), at(t1, a0, 0.03), at(t1, a1, 0.03), at(t0, a1, 0.03)])
                for i in range(bars):
                    t = t0 + step * (i + 0.5) / bars
                    for d, g in ((-0.05, 0.05), (0.08, 0.05)):
                        _quads(s, iron, [at(t - g, a0, d), at(t + g, a0, d), at(t + g, a1, d), at(t - g, a1, d)])
                if bars:
                    for d in (-0.06, 0.09):
                        _quads(s, iron, [at(t0, a0 - 0.012, d), at(t1, a0 - 0.012, d), at(t1, a0 + 0.012, d), at(t0, a0 + 0.012, d)])
            elif cell:
                m = max(1, round((step - rib) / cell))
                e0 = t0 + rib / 2
                for i in range(m):
                    _coffer(s, at, (e0 + (step - rib) * i / m, e0 + (step - rib) * (i + 1) / m, a0, a1), face, shape, margin, deep, panel, rim)
                if rib:
                    _quads(s, face, [at(t0, a0), at(e0, a0), at(e0, a1), at(t0, a1)], [at(t1 - rib / 2, a0), at(t1, a0), at(t1, a1), at(t1 - rib / 2, a1)])
            else:
                _quads(s, face, [at(t0, a0), at(t1, a0), at(t1, a1), at(t0, a1)])
    if rib:
        for b in range(bays + 1):
            y = b * step
            y0, y1 = max(0.004, y - rib / 2), min(length - 0.004, y + rib / 2)
            line = [math.pi * i / 16 for i in range(17)]
            _strip(s, [[at(y0, a, -rib_deep) for a in line], [at(y1, a, -rib_deep) for a in line]], "trim", closed=False)
            for yy in (y0, y1):
                _quads(s, "trim", *[[at(yy, p, -rib_deep), at(yy, q, -rib_deep), at(yy, q, 0.02), at(yy, p, 0.02)] for p, q in zip(line, line[1:])])
    for e in ends:
        y = 0.002 if e == 0 else length - 0.002
        _quads(s, face, [at(y, math.pi * i / 16, 0.0) for i in range(17)])


# ---------------------------------------------------------------- the steel concourse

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


def _lattice(s, x, y, z0, z1, a, b, mat, panel, bar=0.1, core=None):
    """An open steel post: four corner angles and crossed flat bars on its four sides. `core` fills it with a flat plate of that tone."""
    a, b, g = a / 2, b / 2, bar
    for i in (-1, 1):
        for j in (-1, 1):
            _quads(s, mat, [(x + i * a, y + j * b, z0), (x + i * (a - 2 * g), y + j * b, z0), (x + i * (a - 2 * g), y + j * b, z1), (x + i * a, y + j * b, z1)],
                   [(x + i * a, y + j * b, z0), (x + i * a, y + j * (b - 2 * g), z0), (x + i * a, y + j * (b - 2 * g), z1), (x + i * a, y + j * b, z1)])
    n = max(1, round((z1 - z0) / panel))
    for k in range(n):
        u, v = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
        for j in (-1, 1):
            for p, q in ((u, v), (v, u)):
                _quads(s, mat, [(x - a + g, y + j * (b - 0.012), p - g * 0.5), (x + a - g, y + j * (b - 0.012), q - g * 0.5), (x + a - g, y + j * (b - 0.012), q + g * 0.5), (x - a + g, y + j * (b - 0.012), p + g * 0.5)],
                       [(x + j * (a - 0.012), y - b + g, p - g * 0.5), (x + j * (a - 0.012), y + b - g, q - g * 0.5), (x + j * (a - 0.012), y + b - g, q + g * 0.5), (x + j * (a - 0.012), y - b + g, p + g * 0.5)])


@_g("metal")
def pnyc_posts(s, at, z0, z1, size=(0.8, 0.8), panel=1.0, bar=0.09, foot=0.0, head=0.0):
    """Open lattice posts of riveted steel at each [x, y] of `at`, laced with crossed flat bars; `foot` stands them in a plain casing that high, `head` widens the top."""
    a, b = size
    for x, y in at:
        _lattice(s, x, y, z0 + foot * 0.9, z1, a, b, "metal", panel, bar)
        if foot:
            s.box(x - a * 0.62, y - b * 0.62, z0, x + a * 0.62, y + b * 0.62, z0 + foot, "metal")
        if head:
            s.box(x - a * 0.6, y - b * 0.6, z1 - head, x + a * 0.6, y + b * 0.6, z1, "metal")


@_g("metal")
def pnyc_glassbay(s, width, bay, spring, rise, cross=None, rows=12, panes=6, kind="groin", rib=0.5, rib_deep=0.8, light="~#d4dad5", dark="#77858a", bar=0.05, edges="NSEW", groins=True, purlin=2, shut=0, board="#c9c5b6", rise2=None, part="all", skip=0):
    """One bay of a glass vault on steel arches, its middle at x = y = 0. `kind` "groin" crosses two barrels (spans `width` in x and 2 x `cross` in y),
    "barrel" runs one along y. Daylight glass below, darker glass 3 cm above it, glazing bars proud on both sides, laced arches on the
    `edges` (N S the ends along y, E W the sides) and flat ribs on the groins. `part` "steel" leaves out the glazing, "glass" the arches. `panes` splits each field along its length."""
    l = bay / 2
    if kind == "groin":
        mains, sides = _webs(width, bay, spring, rise, cross or l, rise2)
        fields = mains + sides
    else:
        w = width / 2

        def at0(t, a, d=0.0):
            nx, nz = math.cos(a) / w, math.sin(a) / rise
            n = math.hypot(nx, nz)
            return (w * math.cos(a) + d * nx / n, t - l, spring + rise * math.sin(a) + d * nz / n)
        fields = [(at0, lambda a: 0.0, bay)]
    for at, foot, end in fields if part != "steel" else ():
        for k in range(rows):
            a0, a1 = math.pi * k / rows, math.pi * (k + 1) / rows
            if k < skip or k >= rows - skip:
                continue
            f0, f1 = foot(a0), foot(a1)
            solid = k < shut or k >= rows - shut
            for d, mat in ((0.0, board if solid else light), (0.03, "metal" if solid else dark)):
                q = [at(f0, a0, d), at(end, a0, d), at(end, a1, d), at(f1, a1, d)]
                q = [p for i, p in enumerate(q) if math.dist(p, q[i - 1]) > 1e-4]
                if len(q) > 2:
                    _quads(s, mat, q)
            for i in range(1, panes):  # bars round the curve
                t = end * i / panes
                if t < min(f0, f1):
                    continue
                b0, b1 = a0, a1
                if t < max(f0, f1):  # the bar starts on the groin
                    c = math.acos(max(-1.0, min(1.0, t / (foot(0.0) or 1))))
                    c = c if f0 > f1 else math.pi - c
                    b0, b1 = (c, a1) if f0 > f1 else (a0, c)
                for d in (-0.06, 0.07):
                    _quads(s, "metal", [at(t - bar, b0, d), at(t + bar, b0, d), at(t + bar, b1, d), at(t - bar, b1, d)])
            if k and k % purlin == 0:  # bars along it
                g = bar / max(rise, 1.0) * 1.6
                for d in (-0.08, 0.09):
                    _quads(s, "metal", [at(f0, a0 - g, d), at(end, a0 - g, d), at(end, a0 + g, d), at(f0, a0 + g, d)])
    if part == "glass":
        return
    if kind == "groin" and groins:
        w, c = width / 2, cross or l
        for e in (-1, 1):
            line = [(math.cos(math.pi * i / 20), math.sin(math.pi * i / 20)) for i in range(21)]
            n = math.hypot(w, c)
            across = (-e * c / n * rib * 0.7, w / n * rib * 0.7, 0.0)
            low = [((w - 0.25) * p, e * (c - 0.25) * p, spring + (rise - 0.25) * q) for p, q in line]
            deep = [((w - rib_deep) * p, e * (c - rib_deep) * p, spring + (rise - rib_deep) * q) for p, q in line]
            _truss(s, deep, low, across, "metal")
    arch = lambda r, up: [(r * math.cos(math.pi * i / 20), up * math.sin(math.pi * i / 20)) for i in range(21)]
    for name in edges:
        if name in "NS":
            y = (l - rib / 2 - 0.01) * (1 if name == "N" else -1)
            _truss(s, [(p, y, spring + q) for p, q in arch(width / 2 - rib_deep, rise - rib_deep)], [(p, y, spring + q) for p, q in arch(width / 2 - 0.15, rise - 0.15)], (0, rib, 0), "metal")
        else:
            c = cross or l
            x = (width / 2 - rib / 2 - 0.01) * (1 if name == "E" else -1)
            _truss(s, [(x, p, spring + q) for p, q in arch(c - rib_deep, rise - rib_deep)], [(x, p, spring + q) for p, q in arch(c - 0.15, rise - 0.15)], (-rib, 0, 0), "metal")


@_g("metal")
def pnyc_fanlight(s, w, spring, rise, z0=None, bars=(10, 5), bar=0.07, light="~#d4dad5", dark="#77858a", cut=None):
    """The glazed end of a vault, facing -y at y = 0 with its middle at x = 0: a half round of glass over an optional upright part down to `z0`,
    or only what lies above the height `cut`."""
    if cut is not None:
        a = math.asin((cut - spring) / rise)
        line = [(w / 2 * math.cos(a + (math.pi - 2 * a) * i / 20), spring + rise * math.sin(a + (math.pi - 2 * a) * i / 20)) for i in range(21)]
        z0 = cut
    else:
        line = []
    line = line or [(w / 2 * math.cos(math.pi * i / 20), spring + rise * math.sin(math.pi * i / 20)) for i in range(21)]
    low = spring if z0 is None else z0
    ring = line + ([(-w / 2, low), (w / 2, low)] if low < spring else [])
    _pane(s, ring, 0.0, dark)
    _pane(s, ring, 0.04, light, back=True)
    for d in (-0.05, 0.09):
        for i in range(bars[0] + 1):
            x = -w / 2 + w * i / bars[0]
            t = spring + rise * math.sqrt(max(0.0, 1 - (2 * x / w) ** 2))
            if t - low > 0.05:
                _quads(s, "metal", [(x - bar, d, low), (x + bar, d, low), (x + bar, d, t), (x - bar, d, t)])
        for j in range(bars[1]):
            z = low + (spring + rise - low) * j / bars[1]
            half = w / 2 * (math.sqrt(max(0.0, 1 - ((z - spring) / rise) ** 2)) if z > spring else 1.0)
            _quads(s, "metal", [(-half, d - 0.01, z - bar), (half, d - 0.01, z - bar), (half, d - 0.01, z + bar), (-half, d - 0.01, z + bar)])


@_g("metal")
def pnyc_girders(s, runs, z, h=1.0, wide=0.35, panel=1.2):
    """Open steel girders under a floor or roof: `runs` are [x0, y0, x1, y1], their top at `z`."""
    for x0, y0, x1, y1 in runs:
        n = max(1, round(math.dist((x0, y0), (x1, y1)) / panel))
        pts = [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
        d = math.dist((x0, y0), (x1, y1))
        across = (-(y1 - y0) / d * wide, (x1 - x0) / d * wide, 0.0)
        _truss(s, [(*p, z - h) for p in pts], [(*p, z) for p in pts], across, "metal")


@_g("metal")
def pnyc_arches(s, runs, spring, rise, deep=0.45, wide=0.3, n=12):
    """Laced steel arches between posts: each of `runs` [x0, y0, x1, y1] is one arch, its underside `rise` above `spring`."""
    for x0, y0, x1, y1 in runs:
        d = math.dist((x0, y0), (x1, y1))
        u, v = (x1 - x0) / d, (y1 - y0) / d

        def line(cut, up):
            r = d / 2 - cut
            return [((x0 + x1) / 2 - u * r * math.cos(math.pi * i / n), (y0 + y1) / 2 - v * r * math.cos(math.pi * i / n), spring + up * math.sin(math.pi * i / n)) for i in range(n + 1)]
        _truss(s, line(0.2 + deep, rise), line(0.2, rise + deep), (-v * wide, u * wide, 0.0), "metal")


@_g("metal")
def pnyc_frame(s, xs, ys, zs, size=0.45, skip=()):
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


# ---------------------------------------------------------------- tracks and fittings

@_g("wall")
def pnyc_platforms(s, items, z, top, post=0.0, beam=0.0, step=9.0, edge="#c9c2ae"):
    """Station platforms: `items` are outlines of [x, y]. Their top is `top` above the trackbed `z`. `post` is the height of steel posts down the middle."""
    for ring in items:
        s.solid([(x, y, z) for x, y in ring], [(x, y, z + top) for x, y in ring], "wall")
        x0, x1 = min(p[0] for p in ring), max(p[0] for p in ring)
        y0, y1 = min(p[1] for p in ring), max(p[1] for p in ring)
        if x1 - x0 > y1 - y0:
            for y, g in ((y0 + 0.03, 0.4), (y1 - 0.43, 0.4)):
                _quads(s, edge, [(x0 + 0.05, y, z + top + 0.008), (x1 - 0.05, y, z + top + 0.008), (x1 - 0.05, y + g, z + top + 0.008), (x0 + 0.05, y + g, z + top + 0.008)])
            if post:
                n = max(1, round((x1 - x0) / step))
                for i in range(1, n):
                    x, y = x0 + (x1 - x0) * i / n, (y0 + y1) / 2
                    first = len(s.faces)
                    s.box(x - 0.17, y - 0.17, z + top, x + 0.17, y + 0.17, z + top + post, STEEL)
                    _bare(s, first, (2, z + top), (2, z + top + post))


@_g("base")
def pnyc_tracks(s, items, z, gauge=1.435, rail="#6c625a", tie="#4a3f36", step=0.0, third=True):
    """Railway tracks along x: `items` [x0, x1, y] on the bed at `z`, two rails and the third rail; `step` spaces the ties (0 for one flat band)."""
    for x0, x1, y in items:
        if step:
            n = max(1, round((x1 - x0) / step))
            for i in range(n):
                x = x0 + (x1 - x0) * (i + 0.5) / n
                _quads(s, tie, [(x - 0.12, y - 1.3, z + 0.03), (x + 0.12, y - 1.3, z + 0.03), (x + 0.12, y + 1.3, z + 0.03), (x - 0.12, y + 1.3, z + 0.03)])
        else:
            _quads(s, tie, [(x0, y - 1.3, z + 0.03), (x1, y - 1.3, z + 0.03), (x1, y + 1.3, z + 0.03), (x0, y + 1.3, z + 0.03)])
        for yy, h, g in ((y - gauge / 2, 0.2, 0.04), (y + gauge / 2, 0.2, 0.04)) + (((y + 1.45, 0.3, 0.06),) if third else ()):
            for a, b, c, d in (((x0, yy - g, z), (x1, yy - g, z), (x1, yy - g, z + h), (x0, yy - g, z + h)), ((x0, yy - g, z + h), (x1, yy - g, z + h), (x1, yy + g, z + h), (x0, yy + g, z + h)),
                               ((x0, yy + g, z), (x1, yy + g, z), (x1, yy + g, z + h), (x0, yy + g, z + h))):
                _quads(s, rail, [a, b, c, d])


@_g("metal")
def pnyc_lamps(s, items, h=5.0, globes=4, tone="~#f2ead2", r=0.28):
    """Tall lamp standards [x, y, z] with round glass globes on arms."""
    for x, y, z in items:
        _turned(s, x, y, [(0.42, 0), (0.36, 0.25), (0.2, 0.6), (0.1, 1.0), (0.07, h)], "metal", 8, z)
        for i in range(globes):
            a = TAU * i / globes
            c = (x + 0.7 * math.cos(a), y + 0.7 * math.sin(a), z + h * 0.86)
            _stick(s, (x, y, z + h * 0.8), c, 0.035, "metal", 4)
            _spin(s, [(0.02, c[2]), (r * 0.8, c[2] + r * 0.5), (r, c[2] + r), (r * 0.75, c[2] + r * 1.65), (0.01, c[2] + r * 2)], tone, n=8, x=c[0], y=c[1], soft=100)
        _spin(s, [(0.02, z + h), (r * 0.8, z + h + r * 0.5), (r, z + h + r), (r * 0.75, z + h + r * 1.65), (0.01, z + h + r * 2)], tone, n=8, x=x, y=y, soft=100)


@_g("wood")
def pnyc_benches(s, items, h=1.15, seat=0.45):
    """Long double benches [x0, y0, x1, y1] with a shared back along the longer side."""
    for x0, y0, x1, y1 in items:
        s.box(x0, y0, 0, x1, y1, seat, "wood")
        if x1 - x0 > y1 - y0:
            m = (y0 + y1) / 2
            s.box(x0 + 0.01, m - 0.07, seat - 0.01, x1 - 0.01, m + 0.07, h, "wood")
        else:
            m = (x0 + x1) / 2
            s.box(m - 0.07, y0 + 0.01, seat - 0.01, m + 0.07, y1 - 0.01, h, "wood")


@_g("wall")
def pnyc_maps(s, items, frame="#8b7a55", tones=("#a9b7b3", "#cdbf98", "#b98f63", "#7f9a97")):
    """The great painted maps: `items` {"a", "b", "z0", "z1"} on a wall (outside on the right), a flat ground with a few soft areas of color.
    A plain stand-in: no map is copied."""
    for n, it in enumerate(items):
        start, w, z0, z1 = len(s.verts), math.dist(it["a"], it["b"]), it["z0"], it["z1"]
        _shelf(s, 0, w, -0.12, z0, z1, frame, 0.02)
        u, v, uu, vv = 0.3, z0 + 0.3, w - 0.3, z1 - 0.3
        _quads(s, tones[0], [(u, -0.13, v), (uu, -0.13, v), (uu, -0.13, vv), (u, -0.13, vv)])
        for i in range(4):
            r = lambda k: math.sin((i * 7 + k * 3 + n * 11 + 1) * 12.9898) * 43758.5453 % 1
            cx, cz, rx, rz = u + (uu - u) * (0.2 + 0.2 * i), v + (vv - v) * (0.35 + 0.3 * r(1)), (uu - u) * (0.1 + 0.08 * r(2)), (vv - v) * (0.16 + 0.14 * r(3))
            ring = [(cx + rx * (0.75 + 0.35 * r(4 + k)) * math.cos(TAU * k / 9), -0.138 - 0.007 * i, cz + rz * (0.75 + 0.35 * r(4 + k)) * math.sin(TAU * k / 9)) for k in range(9)]
            _quads(s, tones[1 + i % 3], ring)
        _run(s, start, it["a"], it["b"])


@_g("wall")
def pnyc_shell(s, length, width, low, high, lift=1.2, sag=0.6, thick=0.25, cables=(), counter=(), n=20, m=8, under="~#e6e6da", masts=(), foot=0.0, iron="#a7aba8", desks=0, desk="#5b6468", tops="#c9ccc6", top="#4c4b48"):
    """The curved canopy of the 1950s ticket counter: a thin shell bent both ways, `length` along x (its middle at x = y = 0), rising from `low` at its west
    end to `high` at its east, arched by `lift` across and by `sag` along, lit below. `masts` [x, y] stand on `foot`; `desks` desks stand in a curve under it."""
    def z(x, y):
        u, v = x / length + 0.5, 2 * y / width
        return low + (high - low) * u * u * (3 - 2 * u) + lift * (1 - v * v) + sag * math.sin(math.pi * u)
    wide = lambda x: width / 2 * (0.78 + 0.22 * math.sin(math.pi * (x / length + 0.5)))
    grid = lambda d: [[(x, wide(x) * (2 * k / m - 1), z(x, wide(x) * (2 * k / m - 1)) + d) for k in range(m + 1)] for x in (-length / 2 + length * i / n for i in range(n + 1))]
    a, b = grid(0.0), grid(thick)
    _strip(s, a, under, closed=False)
    _strip(s, b, top, closed=False)
    _strip(s, [a[0], b[0]], "wall", closed=False)
    _strip(s, [a[-1], b[-1]], "wall", closed=False)
    for k in (0, -1):
        _strip(s, [[r[k] for r in a], [r[k] for r in b]], "wall", closed=False)
    _stick(s, *[(x, 0, z(x, 0) + thick + 0.12) for x in (-length / 2, length / 2)], 0.1, iron, 6)
    for x, y in masts:
        _stick(s, (x, y, foot), (x * 0.96, y * 0.9, z(x * 0.96, y * 0.9) + 0.02), 0.09, iron, 6)
    for x, y, x1, y1, z1 in cables:
        _stick(s, (x, y, z(x, y) + thick), (x1, y1, z1), 0.03, iron, 4)
    for p, q in zip(counter, counter[1:]):  # a zigzag counter of desks
        d = math.dist(p, q)
        m, g = max(1, round(d / 1.55)), math.atan2(q[1] - p[1], q[0] - p[0])
        for i in range(m):
            start, h = len(s.verts), g + (0.22 if i % 2 else -0.22)
            s.box(-0.72, -0.4, foot, 0.72, 0.4, foot + 1.0, desk)
            s.box(-0.78, -0.46, foot + 1.0, 0.78, 0.46, foot + 1.08, tops)
            c, e, x, y = math.cos(h), math.sin(h), p[0] + (q[0] - p[0]) * (i + 0.5) / m, p[1] + (q[1] - p[1]) * (i + 0.5) / m
            s.verts[start:] = [(x + u * c - v * e, y + u * e + v * c, w) for u, v, w in s.verts[start:]]
    for i in range(desks):
        t = (i + 0.5) / desks - 0.5
        x, y, start = t * length * 0.86, width * 0.3 * (4 * t * t - 0.5), len(s.verts)
        s.box(-0.7, -0.4, foot, 0.7, 0.4, foot + 1.0, desk)
        s.box(-0.76, -0.46, foot + 1.0, 0.76, 0.46, foot + 1.08, tops)
        c, e = math.cos(t * 1.1), math.sin(t * 1.1)
        s.verts[start:] = [(x + u * c - v * e, y + u * e + v * c, w) for u, v, w in s.verts[start:]]


@_g("wall")
def pnyc_letters(s, a, b, z0, z1, n, tone="#5a5348"):
    """A cut inscription shown only as a row of plain strokes: no words are drawn."""
    start, w = len(s.verts), math.dist(a, b)
    for i in range(n):
        x = w * (i + 0.5) / n
        g = w / n * 0.28
        _quads(s, tone, [(x - g, -0.008, z0), (x + g, -0.008, z0), (x + g, -0.008, z1), (x - g, -0.008, z1)])
    _run(s, start, a, b)


@_g("wall")
def pnyc_heaps(s, items, seed=1):
    """Heaps of broken stone while the building came down: [x, y, radius x, radius y, height, z]."""
    for n, (x, y, rx, ry, h, z) in enumerate(items):
        rings = []
        for f, up in ((1.0, 0.0), (0.72, 0.45), (0.35, 0.85)):
            rings.append([(x + rx * f * (0.85 + 0.3 * (math.sin((k * 5 + n * 3 + up * 9 + seed) * 12.9898) * 43758.5453 % 1)) * math.cos(TAU * k / 11),
                           y + ry * f * (0.85 + 0.3 * (math.sin((k * 7 + n * 5 + up * 4 + seed) * 78.233) * 43758.5453 % 1)) * math.sin(TAU * k / 11), z + h * up) for k in range(11)])
        for p, q in zip(rings, rings[1:]):
            _quads(s, "wall", *[[p[k], p[(k + 1) % 11], q[(k + 1) % 11], q[k]] for k in range(11)])
        _quads(s, "wall", rings[-1])


@_g("trim")
def pnyc_raking(s, path, height, depth, closed=False, back=0.3, blocks=0.0):
    """A cornice that climbs and falls along a path of [x, y, z] (its top edge), projecting to the right: the edges of the great gables."""
    d, h, first = depth, height, len(s.faces)
    s.sweep([(-back, -h), (0.06, -h), (0.12, -0.78 * h), (0.3 * d, -0.7 * h), (0.34 * d, -0.5 * h), (0.85 * d, -0.47 * h), (0.85 * d, -0.22 * h), (d, 0.0), (-back, 0.0)], [tuple(p) for p in path], "trim", closed=closed)
    for i in range(first, len(s.faces)):
        s.wraps.pop(i, None)


@_g("wall")
def pnyc_dome(s, w, d, z, rise, hole=(1.6, 1.1), n=24, roof=0.35, tar="#6f6c66", light="~#dde2dc", dark="#6b7678", iron=STEEL, bars=12):
    """A shallow tile dome over an oblong bay (its middle at x = y = 0), arched on its four sides, with an oval skylight; over it a flat roof."""
    def rim(k):
        a = TAU * k / n + TAU / 2 / n * 0
        c, e = math.cos(a), math.sin(a)
        f = min(w / 2 / abs(c) if abs(c) > 1e-9 else 1e9, d / 2 / abs(e) if abs(e) > 1e-9 else 1e9)
        return f * c, f * e
    high = lambda x, y: z + rise * (1 - (2 * x / w) ** 2 * (2 * y / d) ** 2) + 0.3 * (1 - (2 * x / w) ** 2) * (1 - (2 * y / d) ** 2)
    angles = [math.atan2(e * d / 2, c * w / 2) for c, e in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    turns = sorted({round(a % TAU, 6) for a in angles} | {round(TAU * k / n, 6) for k in range(n)})
    turns = [t for i, t in enumerate(turns) if i == 0 or t - turns[i - 1] > 0.09 or any(abs(t - round(a % TAU, 6)) < 1e-6 for a in angles)]
    rings = []
    for f in (0.0, 0.33, 0.67, 1.0):
        ring = []
        for a in turns:
            c, e = math.cos(a), math.sin(a)
            r = min(w / 2 / abs(c) if abs(c) > 1e-9 else 1e9, d / 2 / abs(e) if abs(e) > 1e-9 else 1e9)
            x0, y0, x1, y1 = r * c, r * e, hole[0] * c, hole[1] * e
            x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
            ring.append((x, y, high(x, y)))
        rings.append(ring)
    _strip(s, rings, "wall")
    top = z + rise + roof
    inner = rings[-1]
    _strip(s, [inner, [(x, y, top + 0.25) for x, y, _ in inner]], iron)
    _quads(s, light, [(x * 0.999, y * 0.999, top + 0.05) for x, y, _ in inner])
    _quads(s, dark, *[[(inner[i][0], inner[i][1], top + 0.25), (inner[(i + 1) % len(inner)][0], inner[(i + 1) % len(inner)][1], top + 0.25), (0, 0, top + 0.6)] for i in range(len(inner))])
    for k in range(bars):
        a = TAU * k / bars
        c, e = math.cos(a), math.sin(a)
        p, q = (hole[0] * c * 0.98, hole[1] * e * 0.98), (0.0, 0.0)
        g = 0.035
        _quads(s, iron, [(p[0] - e * g, p[1] + c * g, top - 0.02), (p[0] + e * g, p[1] - c * g, top - 0.02), (e * g, -c * g, top - 0.02), (-e * g, c * g, top - 0.02)])
    outer = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    _plate(s, outer, [[(x, y) for x, y, _ in inner]], lambda u, v: (u, v, top), None, tar)


@_g("wall")
def pnyc_panels(s, runs, frame=0.28, proud=0.08, fill=None, deep=0.0):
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


@_g("wall")
def pnyc_archring(s, r0, r1, spring, foot=None, out=0.2, key=0.0, n=20):
    """The raised stone ring of a round arch facing -y, its middle at x = 0; `foot` carries it down to the floor, `key` adds a scroll keystone."""
    def line(r):
        pts = [(-r * math.cos(math.pi * i / n), spring + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
        return ([(-r, foot)] if foot is not None else []) + pts + ([(r, foot)] if foot is not None else [])
    _ring(s, line(r1), line(r0), -out, 0.01, "wall", closed=False, hide="back")
    if key:
        z = spring + r0
        s.solid([(-key * 0.36, -out - 0.35, z - 0.15), (key * 0.36, -out - 0.35, z - 0.15), (key * 0.36, 0.01, z - 0.15), (-key * 0.36, 0.01, z - 0.15)],
                [(-key * 0.5, -out - 0.6, z + key * 1.5), (key * 0.5, -out - 0.6, z + key * 1.5), (key * 0.5, 0.01, z + key * 1.5), (-key * 0.5, 0.01, z + key * 1.5)], "wall")


@_g("wall")
def pnyc_beams(s, x0, y0, x1, y1, z, nx, ny, wide=0.7, drop=0.6, lid=None):
    """A flat ceiling at `z` with crossing beams that leave `nx` x `ny` coffers; `lid` is the tone of the sunk fields."""
    _quads(s, lid or "wall", [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
    g = wide / 2
    for along, a0, a1, b0, b1, n in ((0, x0, x1, y0, y1, ny), (1, y0, y1, x0, x1, nx)):
        for k in range(n + 1):
            c = b0 + (b1 - b0) * k / n
            u, v = max(b0, c - g), min(b1, c + g)
            low = z - drop + (0.012 if along else 0.0)
            q = [[(a0, u, low), (a1, u, low), (a1, v, low), (a0, v, low)]]
            q += [[(a0, e, z), (a1, e, z), (a1, e, low), (a0, e, low)] for e in (u, v) if b0 + 1e-6 < e < b1 - 1e-6]  # none against the walls
            _quads(s, "wall", *[[(p[1], p[0], p[2]) if along else p for p in f] for f in q])


@_g("wall")
def pnyc_bridge(s, length, width, z, hump, foot, crown, rail=1.1, thick=0.45, n=12, deck=None):
    """A stone bridge along y (from y = 0 to `length`, its middle at x = 0) over the carriage road: a gentle hump `hump` above `z`, a flat arch
    from `foot` up to `crown` under it, solid parapets."""
    ys = [length * i / n for i in range(n + 1)]
    top = lambda y: z + hump * math.sin(math.pi * y / length)
    low = lambda y: foot + (crown - foot) * math.sqrt(max(0.0, 1 - (2 * y / length - 1) ** 2))
    w = width / 2
    for p, q in zip(ys, ys[1:]):
        _quads(s, deck or "wall", [(-w, p, top(p)), (w, p, top(p)), (w, q, top(q)), (-w, q, top(q))])
        _quads(s, "wall", [(-w, p, low(p)), (w, p, low(p)), (w, q, low(q)), (-w, q, low(q))])
        for e in (-1, 1):
            x, i = e * w, e * (w - thick)
            _quads(s, "wall", [(x, p, low(p)), (x, q, low(q)), (x, q, top(q) + rail), (x, p, top(p) + rail)], [(i, p, top(p)), (i, q, top(q)), (i, q, top(q) + rail), (i, p, top(p) + rail)],
                   [(x, p, top(p) + rail), (x, q, top(q) + rail), (i, q, top(q) + rail), (i, p, top(p) + rail)])


@_g("roof")
def pnyc_shedroof(s, w, d, z, rise, monitor=(4.0, 1.4), bars=2.4, light="~#d4dad5", dark="#7b888b", iron=STEEL, curb=0.5):
    """A low hipped roof of glass (its middle at x = y = 0, longer along x) with a long raised monitor on its ridge: daylight below, dark glass above."""
    a, b, m = w / 2, d / 2, monitor[0] / 2
    k = b - m
    low, up = [(-a, -b), (a, -b), (a, b), (-a, b)], [(-a + k, -m), (a - k, -m), (a - k, m), (-a + k, m)]
    for i in range(4):
        j = (i + 1) % 4
        q = [(*low[i], z), (*low[j], z), (*up[j], z + rise), (*up[i], z + rise)]
        _quads(s, dark, q)
        _quads(s, light, [(x, y, v - 0.05) for x, y, v in q])
        n = max(2, round(math.dist(low[i], low[j]) / bars))
        for t in range(1, n):  # bars up the slope
            p = [low[i][c] + (low[j][c] - low[i][c]) * t / n for c in (0, 1)]
            if i % 2 == 0:
                e = min(abs(p[0] - low[i][0]), abs(low[j][0] - p[0]), k)
                r, g = (p[0], p[1] + (e if i == 0 else -e)), (0.05, 0)
            else:
                e = min(abs(p[1] - low[i][1]), abs(low[j][1] - p[1]), k)
                r, g = (p[0] + (-e if i == 1 else e), p[1]), (0, 0.05)
            for dz in (0.06, -0.11):
                _quads(s, iron, [(p[0] - g[0], p[1] - g[1], z + dz), (p[0] + g[0], p[1] + g[1], z + dz), (r[0] + g[0], r[1] + g[1], z + rise * e / k + dz), (r[0] - g[0], r[1] - g[1], z + rise * e / k + dz)])
    first = len(s.faces)
    x, h = a - k, monitor[1]
    s.box(-x, -m, z + rise - 0.05, x, m, z + rise + h, dark)
    _bare(s, first, (2, z + rise - 0.05), (2, z + rise + h))
    _quads(s, light, [(-x, -m, z + rise + h - 0.05), (x, -m, z + rise + h - 0.05), (x, m, z + rise + h - 0.05), (-x, m, z + rise + h - 0.05)])
    for e in (-1, 1):
        _quads(s, "roof", [(-x - 0.3, e * (m + 0.3), z + rise + h), (x + 0.3, e * (m + 0.3), z + rise + h), (x + 0.3, 0, z + rise + h + 0.5), (-x - 0.3, 0, z + rise + h + 0.5)])
    s.sweep([(-0.25, -curb), (0.25, -curb), (0.25, 0.1), (-0.25, 0.1)], [(*p, z) for p in low], "roof", closed=True)


@_g("metal")
def pnyc_hangclock(s, z, r=1.4, up=8.0, face="~#e9e6d8", rim=STEEL):
    """A round two-sided station clock hanging from the vault, facing -y and +y at x = y = 0, on a rod up to `up`."""
    for e in (-1, 1):
        ring = [(r * math.cos(TAU * i / 20), e * 0.2, z + r * math.sin(TAU * i / 20)) for i in range(20)]
        _quads(s, face, ring)
        for i in range(12):
            a, y = TAU * i / 12, e * 0.215
            p, q, c = (0.7 * r * math.cos(a), 0.7 * r * math.sin(a)), (0.9 * r * math.cos(a), 0.9 * r * math.sin(a)), (-math.sin(a) * 0.05 * r, math.cos(a) * 0.05 * r)
            _quads(s, rim, [(p[0] - c[0], y, z + p[1] - c[1]), (q[0] - c[0], y, z + q[1] - c[1]), (q[0] + c[0], y, z + q[1] + c[1]), (p[0] + c[0], y, z + p[1] + c[1])])
    _rose(s, r * 0.98, r * 1.14, -0.26, 0.26, z, rim, 20)
    _stick(s, (0, 0, z + r * 1.1), (0, 0, up), 0.05, rim, 4)
