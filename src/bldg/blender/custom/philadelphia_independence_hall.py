"""Independence Hall, Philadelphia (philadelphia-independence-hall): this building's own generators.

A wall run goes from `a` to `b` (model x, y) with its outside on the right-hand side; heights are the model's own.
Whatever is laid on a surface stands at least 6 mm proud of it; parts that meet tuck inside each other or stop short.
Sizes all come from the components: nothing here is a fact about the building.
"""
import math

from ..generators import generator, molding

B = "philadelphia-independence-hall"
WHITE, STONE, GLASS, SKY = "#ece8dc", "#a9aaa3", "#1d2328", "~#cfd9de"
GAUGED, DARK, IRON, GILT = "+#a5543d", "#2b2320", "#23211f", "#c9a040"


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
    n = math.sqrt(sum(v * v for v in d)) or 1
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


def _leaf(s, foot, tip, w, y, high, mat):
    """A carved leaf on a surface at y from `foot` to `tip` ([x, z]), `w` half wide, its middle `high` proud."""
    d = math.dist(foot, tip) or 1
    u, v = (tip[0] - foot[0]) / d, (tip[1] - foot[1]) / d
    m = ((foot[0] + tip[0]) / 2, (foot[1] + tip[1]) / 2)
    base = len(s.verts)
    s.verts += [(x, y, z) for x, z in (foot, (m[0] + v * w, m[1] - u * w), tip, (m[0] - v * w, m[1] + u * w))] + [(m[0], y - high, m[1])]
    for k in range(4):
        s.faces.append((base + k, base + (k + 1) % 4, base + 4))
        s.mats.append(mat)


def _half(x, z, r, n=14):
    return [(x - r * math.cos(math.pi * i / n), z + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def _circle(x, z, r, n=20):
    return [(x + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _bar(s, p, q, w, y0, y1, mat="trim"):
    """A flat bar in the wall's plane from p to q ([x, z])."""
    d = math.dist(p, q) or 1
    n = (-(q[1] - p[1]) / d * w / 2, (q[0] - p[0]) / d * w / 2)
    _flat(s, [(p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1]), (q[0] - n[0], q[1] - n[1]), (p[0] - n[0], p[1] - n[1])], y0, y1, mat)


def _raised(s, x0, z0, x1, z1, y, mat, high=0.018, bevel=0.05):
    """A raised and fielded panel on a surface at y (the viewer on the -y side)."""
    if x1 - x0 < 0.08 or z1 - z0 < 0.08:
        return
    b, first = min(bevel, (x1 - x0) * 0.3, (z1 - z0) * 0.3), len(s.faces)
    s.solid([(x0, y + 0.004, z0), (x1, y + 0.004, z0), (x1, y + 0.004, z1), (x0, y + 0.004, z1)],
            [(x0 + b, y - high, z0 + b), (x1 - b, y - high, z0 + b), (x1 - b, y - high, z1 - b), (x0 + b, y - high, z1 - b)], mat)
    _bare(s, first, (1, y + 0.004))


def _entab(s, x0, x1, z, h, d, mat, y=0.0, teeth=0.0):
    """A small entablature on a wall: architrave, frieze, cornice; `teeth` spaces dentils."""
    profile = [(u - y - 0.0, v) for u, v in molding(("fascia", 0.26, 0.42), ("fillet", 0.05, 0.5), ("fascia", 0.3, 0.42), ("cyma reversa", 0.08, 0.6),
                                                  ("fascia", 0.16, 0.92), ("cyma recta", 0.15, 1.0), depth=d, height=h)]
    profile[0], profile[-1] = (-y - 0.012, 0.0), (-y - 0.012, h)
    s.sweep(profile, [(x0, 0.0, z), (x1, 0.0, z)], mat)
    if teeth:
        n, first = int((x1 - x0) / teeth), len(s.faces)
        for k in range(n):
            x = (x0 + x1) / 2 + (k - (n - 1) / 2) * teeth
            s.box(x - teeth * 0.28, y - d * 0.62, z + h * 0.52, x + teeth * 0.28, y, z + h * 0.66, mat)
        _bare(s, first, (1, y), (2, z + h * 0.66))


def _pilaster(s, x, w, z0, z1, d, mat, y=0.0, order="doric", flutes=0, shaft=None):
    """A pilaster with a molded base and a capital, standing on z0 and carrying something at z1."""
    base, cap = w * 0.42, w * (0.55 if order == "ionic" else 0.42)
    s.box(x - w / 2, y - d, z0 + base, x + w / 2, y + 0.012, z1 - cap, shaft or mat)
    s.box(x - w * 0.6, y - d - w * 0.1, z0, x + w * 0.6, y + 0.012, z0 + base * 0.55, mat)
    s.box(x - w * 0.55, y - d - w * 0.05, z0 + base * 0.55, x + w * 0.55, y + 0.012, z0 + base, mat)
    s.box(x - w * 0.54, y - d - w * 0.04, z1 - cap, x + w * 0.54, y + 0.012, z1 - cap * 0.45, mat)
    s.box(x - w * 0.62, y - d - w * 0.12, z1 - cap * 0.45, x + w * 0.62, y + 0.012, z1, mat)
    if order == "ionic":  # the scrolls, as short round bars across the front
        for e in (-1, 1):
            s.rod((x + e * w * 0.52, y - d - w * 0.15, z1 - cap * 0.6), (x + e * w * 0.52, y, z1 - cap * 0.6), w * 0.15, mat, sides=10)
    for k in range(flutes):  # raised fillets read as fluting and cost one box each
        u = x - w / 2 + w * (k + 0.5) / flutes
        s.box(u - w / flutes * 0.22, y - d - 0.012, z0 + base + 0.06, u + w / flutes * 0.22, y - d + 0.01, z1 - cap - 0.06, mat)


def _face(s, x, z, r, y=0.0, face="#f1eee2", ink="#1a1a1a", rim=WHITE, hands=(10, 10), ring=False):
    """A clock dial on a surface at y that faces -y: rim, face, Roman hours and hands; `ring` adds a thin line inside the hours."""
    _ring(s, _circle(x, z, r, 32), _circle(x, z, r * 0.88, 32), y - 0.09, y + 0.01, rim, hide="back")
    _pane(s, _circle(x, z, r * 0.9, 32), y - 0.04, face)

    def stroke(turn, r0, q0, r1, q1, w0, w1, front):
        c, n = math.sin(turn), math.cos(turn)
        _pane(s, [(x + c * p + n * q, z + n * p - c * q) for p, q in ((r0, q0 - w0), (r0, q0 + w0), (r1, q1 + w1), (r1, q1 - w1))], y - front, ink)
    wide, u = {"I": 0.75, "V": 1.55, "X": 1.55}, r * 0.05
    for k, hour in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
        turn, q = 2 * math.pi * k / 12, -sum(wide[c] for c in hour) / 2
        for c in hour:
            m, h = (q + wide[c] / 2) * u, 0.6 * u
            for q0, q1 in {"I": ((m, m),), "V": ((m, m - h), (m, m + h)), "X": ((m - h, m + h), (m + h, m - h))}[c]:
                stroke(turn, r * 0.54, q0 * 0.8, r * 0.85, q1, u * 0.17, u * 0.21, 0.047)
            q += wide[c]
    if ring:
        _ring(s, _circle(x, z, r * 0.515, 32), _circle(x, z, r * 0.49, 32), y - 0.048, y - 0.03, ink, hide="back")
    turn = (hands[0] + hands[1] / 60) * 2 * math.pi / 12
    stroke(turn, -r * 0.12, 0, r * 0.48, 0, r * 0.035, r * 0.024, 0.066)
    stroke(hands[1] * 2 * math.pi / 60, -r * 0.15, 0, r * 0.76, 0, r * 0.024, r * 0.017, 0.076)


def _poly(cx, cy, apothem, n):
    """Corners of a regular polygon, counter-clockwise, with a flat side to the south."""
    r = apothem / math.cos(math.pi / n)
    first = -math.pi / 2 - math.pi / n
    return [(cx + r * math.cos(first + 2 * math.pi * i / n), cy + r * math.sin(first + 2 * math.pi * i / n)) for i in range(n)]


def _urn(s, x, y, z, h, mat, sides=10):
    _turned(s, x, y, [(0.16 * h, 0), (0.16 * h, 0.1 * h), (0.07 * h, 0.14 * h), (0.07 * h, 0.24 * h), (0.2 * h, 0.42 * h), (0.24 * h, 0.58 * h),
                   (0.17 * h, 0.68 * h), (0.09 * h, 0.74 * h), (0.1 * h, 0.8 * h), (0.0001, h)], mat, sides, z)


def _balusters(s, a, b, z, h, mat, step, sides=6, pedestals=(), size=0.3, r=0.055):
    """A balustrade from a to b (x, y): plinth, turned balusters, rail, and square pedestals at the listed distances."""
    start, length = len(s.verts), math.dist(a, b)
    s.box(0, -r * 1.7, z, length, r * 1.7, z + 0.1 * h, mat)
    s.box(0, -r * 2.1, z + 0.88 * h, length, r * 2.1, z + h, mat)
    n = max(1, round(length / step))
    for k in range(n):
        x = (k + 0.5) * length / n
        if not any(abs(x - p) < size / 2 + r for p in pedestals):
            _turned(s, x, 0, [(r * 0.8, 0), (r * 0.6, 0.12 * h), (r, 0.3 * h), (r * 0.5, 0.6 * h), (r * 0.8, 0.8 * h)], mat, sides, z + 0.09 * h)
    for p in pedestals:
        s.box(p - size / 2, -size / 2, z - 0.01, p + size / 2, size / 2, z + h + 0.02, mat)
        s.box(p - size / 2 - 0.05, -size / 2 - 0.05, z + h + 0.02, p + size / 2 + 0.05, size / 2 + 0.05, z + h + 0.1, mat)
    _run(s, start, a, b)


# ---------------------------------------------------------------- outside

@_g("wall")
def ihall_wall(s, a, b, z0, z1, t, openings=(), inside=None, reveal=None, top=None):
    """A brick wall from `a` to `b`, z0 to z1, `t` thick, with real openings. `top` lists [x, z] left to right for a gable or parapet.

    Openings: {"at", "w", "sill", "head", "top": flat | round | seg | full, "rise"}. `inside` is the tone of the room side.
    """
    start, length = len(s.verts), math.dist(a, b)
    edge = [tuple(p) for p in reversed(top)] if top else [(length, z1), (0, z1)]
    _sheet(s, [(0, z0)] + edge, openings, 0, t, "wall", inside, reveal)
    for o in openings if inside and t > 0.4 else ():  # plaster round the room side of each opening
        floor = o["sill"] <= z0 + 0.02 or o.get("floor")
        low, g = max(o["sill"], z0) + 0.006, 0.043 if o.get("top") == "seg" else 0.02
        outer, inner = (_footed(o, 0.03, low), _footed(o, -g, low)) if floor else (_hole(o, 0.03), _hole(o, -g))
        _ring(s, outer, inner, 0.212, t + 0.008, inside, closed=not floor, hide="outer")
    _run(s, start, a, b)


@_g("trim")
def ihall_sashes(s, a, b, openings, deep=0.12, frame=0.09, bar=0.024, casing=0, wall_t=0, sills=0, shutters=None):
    """Sliding sash windows in the openings of a wall: molded frame, meeting rail, real glazing bars, glass.

    Each opening is that of `ihall_wall` with `panes` [across, up]. `deep` sets the frame back from the wall's face; `sills`
    is how far the sill stands out. `casing` is the width of the frame on the room side of a wall `wall_t` thick.
    `shutters` ("#rrggbb") hangs a pair of paneled shutters, folded back beside each window that has `shut` true.
    """
    start = len(s.verts)
    for o in openings:
        kind, (across, up) = o.get("top", "flat"), o.get("panes", [3, 4])
        _ring(s, _hole(o, 0.015), _hole(o, -frame), deep, deep + 0.11, "trim", hide="outer")
        glass, y = _hole(o, -frame + 0.012), deep + 0.05
        _pane(s, glass, y, GLASS)
        _pane(s, glass, y + 0.02, SKY, back=True)
        at, h, f0, f1 = o["at"], o["w"] / 2 - frame, y - 0.022, y + 0.042
        lo, hi = o["sill"] + frame, o["head"] - frame
        if kind == "full":  # spokes and a middle ring
            c, many = (lo + hi) / 2, max(4, up)
            for t in (2 * math.pi * k / many for k in range(many)):
                _bar(s, (at + h * 0.3 * math.cos(t), c + h * 0.3 * math.sin(t)), (at + h * math.cos(t), c + h * math.sin(t)), bar, f0, f1)
            _ring(s, _circle(at, c, h * 0.33), _circle(at, c, h * 0.27), f0 - 0.006, f1 + 0.006, "trim")
            continue
        spring = hi - h if kind == "round" else hi - (o.get("rise", 0.12 * o["w"]) if kind == "seg" else 0)
        first = len(s.faces)
        for i in range(1, across):
            x = -h + 2 * h * i / across
            stop = spring + (hi - spring) * (1 - (x / h) ** 2) if kind == "seg" else spring
            s.box(at + x - bar / 2, f0, lo, at + x + bar / 2, f1, stop, "trim")
        for j in range(1, up):
            z, meet = lo + (spring - lo) * j / up, j == up // 2
            half = 0.028 if meet else bar / 2
            s.box(at - h, f0 - (0.02 if meet else 0.006), z - half, at + h, f1 + (0.015 if meet else 0.006), z + half, "trim")
        _bare(s, first, (0, at - h), (0, at + h), (2, lo), (2, spring))
        if kind == "round":  # the fan
            s.box(at - h, f0 - 0.006, spring - bar / 2, at + h, f1 + 0.006, spring + bar / 2, "trim")
            for t in (math.pi * k / (across + 1) for k in range(1, across + 1)):
                _bar(s, (at + h * 0.45 * math.cos(t), spring + h * 0.45 * math.sin(t)), (at + h * math.cos(t), spring + h * math.sin(t)), bar, f0, f1)
            _ring(s, _half(at, spring, h * 0.48), _half(at, spring, h * 0.42), f0 - 0.003, f1 + 0.003, "trim", closed=False)
        if sills:
            s.box(at - o["w"] / 2 - 0.09, -sills, o["sill"] - 0.12, at + o["w"] / 2 + 0.09, deep + 0.06, o["sill"] + 0.012, "trim")
        if casing and wall_t:
            _ring(s, _hole(o, casing), _hole(o, -0.01), wall_t - 0.02, wall_t + 0.035, "trim")
        if shutters and o.get("shut"):
            w, tall, m = o["w"] / 2, o["head"] - o["sill"], 0.09
            for e in (-1, 1):
                x0, x1 = sorted((at + e * (w + 0.03), at + e * (2 * w + 0.03)))
                s.box(x0, -0.055, o["sill"], x1, -0.012, o["head"], shutters)
                for p, q in ((0.0, 0.3), (0.3, 0.72), (0.72, 1.0)):
                    _raised(s, x0 + m, o["sill"] + tall * p + m * 0.6, x1 - m, o["sill"] + tall * q - m * 0.6, -0.055, shutters)
                for p in (0.12, 0.84):  # the hinge straps that hold it to the wall
                    s.box(x0 + 0.05, -0.02, o["sill"] + tall * p, x0 + 0.12, 0.01, o["sill"] + tall * p + 0.05, IRON)
    _run(s, start, a, b)


@_g("wall")
def ihall_dress(s, a, b, belts=(), panels=(), heads=(), pilasters=(), entabs=(), blocks=(), gables=(), stone=STONE, key=None, proud=0.03):
    """The dressings of a brick front from `a` to `b`: belt courses, panels between the storeys, arches with keystones.

    `belts` [x0, x1, z, height, out]; `panels` [x, z0, width, height] framed and sunk; `heads` are openings as in `ihall_wall`
    with `arch` the height of the gauged-brick (or, with `ring` true, stone) arch over them; `pilasters` [x, width, z0, z1, out, order, "brick"
    for a brick shaft];
    `entabs` [x0, x1, z, height, out, dentil spacing]; `blocks` plain boxes [x0, z0, x1, z1, out];
    `gables` [x0, x1, z, rise, out] pediments of brick with raking moldings. A head with `keys` 4 has a keystone on each side.
    """
    start, key = len(s.verts), key or stone
    for x0, x1, z, h, out in belts:
        profile = molding(("fascia", 0.68, 0.72), ("cyma reversa", 0.2, 1.0), ("fascia", 0.12, 1.0), depth=out, height=h)
        profile[0], profile[-1] = (-0.012, 0.0), (-0.012, h)
        s.sweep(profile, [(x0, 0.0, z), (x1, 0.0, z)], stone)
    for x, z, w, h in panels:
        m, x0, x1 = min(0.09, h * 0.16), x - w / 2, x + w / 2
        _ring(s, [(x0, z), (x0, z + h), (x1, z + h), (x1, z)], [(x0 + m, z + m), (x0 + m, z + h - m), (x1 - m, z + h - m), (x1 - m, z + m)], -proud - 0.012, 0.01, stone)
        s.box(x0 + m - 0.01, -proud * 0.4, z + m - 0.01, x1 - m + 0.01, 0.008, z + h - m + 0.01, stone)
        _raised(s, x0 + m * 1.9, z + m * 1.9, x1 - m * 1.9, z + h - m * 1.9, -proud * 0.4, stone, proud * 0.6, m * 0.5)
    for o in heads:
        arch, tone, h, at, head = o.get("arch", 0.35), stone if o.get("ring") else GAUGED, o["w"] / 2, o["at"], o["head"]
        if o.get("top", "flat") == "flat":  # a jack arch: splayed ends, a wedge in the middle
            sp = arch * 0.3
            _flat(s, [(at - h, head - 0.007), (at + h, head - 0.007), (at + h + sp, head + arch), (at - h - sp, head + arch)], -0.008, 0.01, tone)
        elif arch:
            full = o["top"] == "full"
            cut = slice(None) if full else slice(1, -1)
            _ring(s, _hole(o, arch)[cut], _hole(o, -0.043 if o["top"] == "seg" else -0.014)[cut], -0.03 if o.get("ring") else -0.008, 0.01, tone, closed=full, hide="back")
        if o.get("key", True):
            w, k0, k1 = o.get("key_w", 0.24), head - 0.02, head + arch + 0.04
            _flat(s, [(at - w * 0.36, k0), (at + w * 0.36, k0), (at + w * 0.55, k1), (at - w * 0.55, k1)], -proud - 0.03, 0.024, key)
            if o.get("keys") == 4:
                c = (o["sill"] + head) / 2
                for turn in (1, 2, 3):
                    cs, sn = ((0, 1), (-1, 0), (0, -1))[turn - 1]
                    _flat(s, [(at + (u - at) * cs - (v - c) * sn, c + (u - at) * sn + (v - c) * cs) for u, v in
                              ((at - w * 0.36, k0), (at + w * 0.36, k0), (at + w * 0.55, k1), (at - w * 0.55, k1))], -proud - 0.03, 0.024, key)
    for x, w, z0, z1, out, *kind in pilasters:
        _pilaster(s, x, w, z0, z1, out, stone, order=kind[0] if kind else "doric", shaft="wall" if len(kind) > 1 else None)
    for x0, x1, z, h, d, teeth in entabs:
        _entab(s, x0, x1, z, h, d, stone, teeth=teeth)
    for x0, z0, x1, z1, out in blocks:
        s.box(x0, -out, z0, x1, 0.012, z1, stone)
    for x0, x1, z, rise, out in gables:
        mid = (x0 + x1) / 2
        _flat(s, [(x0 + 0.2, z), (x1 - 0.2, z), (mid, z + rise * 0.94)], -out * 0.5, 0.012, "wall")
        for p, q in (((x0, z), (mid, z + rise)), ((mid, z + rise), (x1, z))):
            s.sweep([(-0.03, -0.24), (out * 0.62, -0.24), (out * 0.66, -0.14), (out * 0.9, -0.1), (out, 0.0), (-0.03, 0.0)], [(p[0], 0.0, p[1]), (q[0], 0.0, q[1])], WHITE)
    _run(s, start, a, b)


@_g("wall")
def ihall_plinth(s, a, b, z0, z1, out, t, windows=(), gaps=(), cap=None, stone=STONE, grates=()):
    """The thicker foot of a wall, standing `out` proud of it and `t` thick, with low basement windows.

    `gaps` [x0, x1] leave it out (at a door). `cap` [height, out] is a stone water table along its top. `windows` are openings as in
    `ihall_wall`; `grates` are openings that get a dark back and upright bars.
    """
    start, length, x = len(s.verts), math.dist(a, b), 0.0
    for u, v in [*sorted(gaps), (length, length)]:
        if u - x > 0.05:
            _sheet(s, [(x, z0), (u, z1), (x, z1)], [o for o in windows if x < o["at"] < u], -out, t - out, "wall")
            if cap:
                h, d = cap
                s.sweep([(-0.045, -h), (out + d, -h), (out + d, -h * 0.45), (0.012, 0.01), (-0.045, 0.01)], [(x - 0.012, 0.0, z1), (u + 0.012, 0.0, z1)], stone)
        x = v
    for o in grates:
        s.box(o["at"] - o["w"] / 2 - 0.01, 0.2, o["sill"] - 0.01, o["at"] + o["w"] / 2 + 0.01, 0.23, o["head"] + 0.02, "#201d1b")
        n, first, end = int(o["w"] / 0.13), len(s.faces), o["head"] - (o.get("rise", 0) if o.get("top") == "seg" else 0)
        for k in range(n):
            u = o["at"] - o["w"] / 2 + o["w"] * (k + 0.5) / n
            s.box(u - 0.02, 0.13, o["sill"], u + 0.02, 0.17, end, WHITE)
        _bare(s, first, (1, 0.17), (2, o["sill"]), (2, end))
    _run(s, start, a, b)


@_g("trim")
def ihall_cornice(s, path, z, height, depth, blocks=0, teeth=0, closed=False):
    """A wooden cornice along a path of [x, y] points, projecting to the right of it: bed molding, dentils (`teeth` apart), modillions
    (`blocks` apart), shelf and gutter molding."""
    h, d = height, depth
    s.sweep(molding(("fascia", 0.16, 0.08), ("fillet", 0.03, 0.12), ("fascia", 0.12, 0.1), ("cyma reversa", 0.08, 0.24), ("fascia", 0.2, 0.24), ("fillet", 0.02, 0.86),
                    ("fascia", 0.16, 0.86), ("cyma recta", 0.23, 1.0), depth=d, height=h), [(*p, z) for p in path], "trim", closed=closed)
    for p, q in zip(path, path[1:] + (path[:1] if closed else [])):
        length, start, first = math.dist(p, q), len(s.verts), len(s.faces)
        for k in range(int(length / teeth) if teeth else 0):
            x = length / 2 + (k - (int(length / teeth) - 1) / 2) * teeth
            s.box(x - teeth * 0.3, -d * 0.2, z + h * 0.2, x + teeth * 0.3, 0.0, z + h * 0.31, "trim")
        for k in range(int(length / blocks) if blocks else 0):
            x, w = length / 2 + (k - (int(length / blocks) - 1) / 2) * blocks, min(0.11, blocks * 0.17)
            s.solid([(x - w, u * d, z + v * h) for u, v in ((0, 0.42), (-0.5, 0.44), (-0.74, 0.5), (-0.78, 0.592), (0, 0.592))],
                    [(x + w, u * d, z + v * h) for u, v in ((0, 0.42), (-0.5, 0.44), (-0.74, 0.5), (-0.78, 0.592), (0, 0.592))], "trim")
        _bare(s, first, (1, 0.0), (2, z + h * 0.31), (2, z + h * 0.592))
        _run(s, start, p, q)


@_g("trim")
def ihall_quoins(s, corners, z0, z1, course, long=0.6, short=0.36, proud=0.025):
    """Dressed corner stones, long and short by turns. `corners` are [x, y, dx, dy]: the corner and the way into the building."""
    n = round((z1 - z0) / course)
    c = (z1 - z0) / n
    for x, y, dx, dy in corners:
        for k in range(n):
            u, v = (long, short) if k % 2 else (short, long)
            xs, ys = sorted((x - dx * proud, x + dx * u)), sorted((y - dy * proud, y + dy * v))
            s.box(xs[0], ys[0], z0 + k * c + 0.008, xs[1], ys[1], z0 + (k + 1) * c - 0.008, "trim")


@_g("wall")
def ihall_infill(s, a, b, openings, deep=0.012, t=0.25):
    """Openings of a wall that were closed: a panel in each, `deep` back from the wall's face and `t` thick."""
    start = len(s.verts)
    for o in openings:
        _flat(s, _hole(o, 0.025), deep, deep + t, "wall")
    _run(s, start, a, b)


@_g("trim")
def ihall_louvers(s, a, b, openings, deep=0.1, frame=0.1, step=0.2):
    """Sloping boards in the openings of a wall, in a plain frame, with a dark back."""
    start = len(s.verts)
    for o in openings:
        h, lo, hi = o["w"] / 2 - frame, o["sill"] + frame, o["head"] - frame
        _ring(s, _hole(o, 0.015), _hole(o, -frame), deep, deep + 0.14, "trim")
        s.box(o["at"] - h - 0.01, deep + 0.11, lo - 0.01, o["at"] + h + 0.01, deep + 0.13, hi + 0.01, GLASS)
        n = max(1, int((hi - lo) / step))
        for k in range(n):
            z, u, v = lo + (hi - lo) * k / n, o["at"] - h - 0.005, o["at"] + h + 0.005
            side = [(deep + 0.015, z), (deep + 0.015, z + 0.025), (deep + 0.1, z + step * 0.8), (deep + 0.1, z + step * 0.8 - 0.025)]
            s.solid([(u, *p) for p in side], [(v, *p) for p in side], "trim")
    _run(s, start, a, b)


@_g("trim")
def ihall_door(s, a, b, at, w, sill, head, deep=0.2, frame=0.1, leaves=2, transom=0, fan=False, open=0, panels=(0.22, 0.45, 0.33), leaf=None, t=0.05):
    """A paneled door in an opening: frame, one or two leaves, and a row of lights (`transom` high) or a fan over them.

    `open` turns the leaves inward by that many degrees. `leaf` is the leaves' tone. `panels` are the shares of the leaf's height.
    """
    start, leaf = len(s.verts), leaf or "trim"
    o = {"at": at, "w": w, "sill": sill, "head": head, "top": "round" if fan else "flat"}
    _ring(s, _footed(o, 0.015, sill), _footed(o, -frame, sill), deep, deep + 0.13, "trim", closed=False)
    h, top = w / 2 - frame, (head - w / 2) if fan else head - frame - transom
    if fan or transom:
        s.box(at - h - 0.01, deep + 0.01, top - 0.05, at + h + 0.01, deep + 0.12, top + 0.05, "trim")
        x0, x1, z1 = at - h - 0.01, at + h + 0.01, head - frame + 0.01
        glass = _half(at, top, h + 0.01) if fan else [(x0 - 0.012, top - 0.02), (x0 - 0.012, z1), (x1 + 0.012, z1), (x1 + 0.012, top - 0.02)]
        _pane(s, glass, deep + 0.05, GLASS)
        _pane(s, glass, deep + 0.07, SKY, back=True)
        for k in range(1, 6):
            if fan:
                u = math.pi * k / 6
                _bar(s, (at + h * 0.3 * math.cos(u), top + h * 0.3 * math.sin(u)), (at + h * math.cos(u), top + h * math.sin(u)), 0.025, deep + 0.03, deep + 0.09)
            else:
                x = at - h + 2 * h * k / 6
                s.box(x - 0.013, deep + 0.03, top - 0.01, x + 0.013, deep + 0.09, head - frame, "trim")
        if fan:
            _ring(s, _half(at, top, h * 0.34), _half(at, top, h * 0.28), deep + 0.026, deep + 0.094, "trim", closed=False)
        top -= 0.05
    wide, cols, m = 2 * h / leaves, 1 if leaves == 2 else 2, 0.1
    c, k = math.cos(math.radians(open)), math.sin(math.radians(open))
    for flip in (1, -1)[:leaves]:  # the left leaf hangs on the left jamb, the right one is its mirror
        first, z, tall = len(s.verts), sill, top - sill
        s.box(0.004, 0, sill + 0.012, wide - 0.004, t, top - 0.004, leaf)
        for share in panels:
            for n in range(cols):
                x0, x1 = wide * n / cols + m * (0.5 if n else 1), wide * (n + 1) / cols - m * (1 if n == cols - 1 else 0.5)
                for back in (False, True):
                    mark = len(s.verts)
                    _raised(s, x0, z + m * 0.7, x1, z + share * tall - m * 0.5, 0, leaf, 0.014, 0.04)
                    if back:
                        s.verts[mark:] = [(x, t - y, v) for x, y, v in s.verts[mark:]]
            z += share * tall
        s.rod((wide - 0.08, -0.06, sill + 1.0), (wide - 0.08, t + 0.06, sill + 1.0), 0.028, GILT, sides=8)
        s.verts[first:] = [(at - flip * h + flip * (x * c - y * k), deep + 0.04 + x * k + y * c, v) for x, y, v in s.verts[first:]]
    _run(s, start, a, b)


@_g("trim")
def ihall_doorcase(s, a, b, at, w, z0, h, out=0.22, pilaster=0.3, entab=0.5, pediment=0.7, order="doric", steps=(), step_tone="#8f8d86", arch=False, broken=0, swan=False, cone=0):
    """A classical door frame on a wall: pilasters, entablature with dentils, and a pediment.

    `w` is the clear width between the pilasters, `h` the height to the entablature's foot. `steps` are [width, depth, height] of
    the stone steps, each standing on the ground. `arch` adds a ring round a round-headed opening;
    `broken` (0 to 1) stops the pediment's slopes that far short of the middle; `swan` curves them into scrolls round a carved leaf. `cone` is the
    height of a pinecone standing on the pediment.
    """
    start, x0, x1 = len(s.verts), at - w / 2 - pilaster, at + w / 2 + pilaster
    for x in (x0 + pilaster / 2, x1 - pilaster / 2):
        _pilaster(s, x, pilaster, z0, z0 + h, out * 0.5, "trim", order=order)
    _entab(s, x0 - 0.02, x1 + 0.02, z0 + h, entab, out, "trim", teeth=0.09)
    if arch:
        o = {"at": at, "w": w - 0.02, "sill": z0, "head": z0 + h - 0.1, "top": "round"}
        _ring(s, _footed(o, 0, z0 + 0.01), _footed(o, -0.12, z0 + 0.01), -out * 0.35, 0.012, "trim", closed=False)
    if pediment:
        z, e = z0 + h + entab, out
        if not broken:
            _flat(s, [(x0 - e * 0.4, z - 0.01), (x1 + e * 0.4, z - 0.01), (at, z + pediment * 0.93)], -out * 0.45, 0.012, "trim")
        u, v = (at - x0 + e) * (1 - broken), pediment * (1 - broken)
        if swan:
            half, n = at - x0 + e, 6
            for g in (1, -1):
                curve = [(at - g * (half - u * k / n), z + v * (k / n) ** 2 * (3 - 2 * k / n)) for k in range(n + 1)]
                _flat(s, [(at - g * (half - 0.05), z - 0.01), (at - g * (half - u), z - 0.01)] + [(p, q - 0.02) for p, q in curve[:0:-1]], -out * 0.45, 0.012, "trim")
                s.sweep([(-0.012, -0.08), (0.55 * out, -0.08), (0.8 * out, -0.03), (out, 0.0), (out, 0.035), (-0.012, 0.035)], [(p, 0.0, q) for p, q in curve[::g]], "trim")
                s.rod((at - g * (half - u - 0.02), -out * 1.08, z + v - 0.05), (at - g * (half - u - 0.02), 0.0, z + v - 0.05), 0.085, "trim", sides=12)
            for k in range(7):
                a_ = math.radians(-75 + 25 * k)
                _leaf(s, (at, z + v * 0.12), (at + math.sin(a_) * v * 0.62, z + v * 0.12 + math.cos(a_) * v * 0.62), v * 0.09, -0.004, 0.07, "trim")
        if cone:
            _turned(s, at, -out * 0.55, [(0.3 * cone, 0), (0.18 * cone, 0.12 * cone), (0.36 * cone, 0.32 * cone), (0.3 * cone, 0.65 * cone), (0.001, cone)], "trim", 8, z + pediment + 0.02)
        for g in (1, -1) if broken and not swan else ():  # the wedge of wall under each half
            _flat(s, [(at - g * (at - x0 + e * 0.4), z - 0.01), (at - g * (at - x0 + e - u), z - 0.01), (at - g * (at - x0 + e - u), z + v * 0.9)], -out * 0.45, 0.012, "trim")
        for p, q in () if swan else (((x0 - e, z), (x0 - e + u, z + v)), ((x1 + e - u, z + v), (x1 + e, z))):
            s.sweep([(-0.012, -0.09), (0.55 * out, -0.09), (0.8 * out, -0.03), (out, 0.0), (out, 0.035), (-0.012, 0.035)], [(p[0], 0.0, p[1]), (q[0], 0.0, q[1])], "trim")
    for sw, sd, sh in steps:
        s.box(at - sw / 2, -sd, 0, at + sw / 2, 0.01, sh, step_tone)
    _run(s, start, a, b)


@_g("roof")
def ihall_roof(s, x0, x1, y0, y1, eave, deck, y2, y3, over=0.35, thick=0.14, ends=(0, 0), deck_tone="#6f6d69"):
    """A pitched roof cut off by a flat deck: eaves at y0 and y1 (height `eave`), the deck from y2 to y3 (height `deck`).

    With y2 = y3 it is a plain gable roof. `ends` lets it stop short of the end walls.
    """
    a, b = x0 + ends[0], x1 - ends[1]
    k0, k1 = (deck - eave) / (y2 - y0), (deck - eave) / (y1 - y3)
    low = [(y0 - over, eave - over * k0), (y2, deck), (y3, deck), (y1 + over, eave - over * k1)]
    if y3 - y2 < 0.05:
        low = [low[0], (y2, deck), low[3]]
    ring = low + [(y, z + thick) for y, z in reversed(low)]
    base, n, m = len(s.verts), len(ring), len(low)
    s.verts += [(x, y, z) for x in (a, b) for y, z in ring]
    for i in range(n):
        s.faces.append((base + i, base + (i + 1) % n, base + n + (i + 1) % n, base + n + i))
        s.mats.append("roof")
    for i in range(m - 1):  # the ends, one piece per slope
        quad = (i, i + 1, n - 2 - i, n - 1 - i)
        s.faces += [tuple(base + q for q in quad), tuple(base + n + q for q in quad)]
        s.mats += ["roof", "roof"]
    if m == 4:
        s.box(a + 0.02, y2 + 0.02, deck + thick * 0.5, b - 0.02, y3 - 0.02, deck + thick + 0.03, deck_tone)


@_g("roof")
def ihall_hip(s, ring, eave, top, inner, over=0.3, thick=0.12, low=None):
    """A hipped roof: `ring` [x0, y0, x1, y1] at the eaves, `inner` the same at the top (a ridge line or a small deck).
    `low` sets the height of the overhanging edge (default: the slope runs on)."""
    (x0, y0, x1, y1), (p0, q0, p1, q1) = ring, inner
    edge = [(x0 - over, y0 - over), (x1 + over, y0 - over), (x1 + over, y1 + over), (x0 - over, y1 + over)]
    if low is None:
        low = eave - over * (top - eave) / (q0 - y0)
    s.solid([(x, y, low) for x, y in edge], [(x, y, top + thick) for x, y in ((p0, q0), (p1, q0), (p1, q1), (p0, q1))], "roof")


@_g("trim")
def ihall_balustrade(s, runs, z, height, step=0.3, size=0.32, sides=6, radius=0.055, kerb=0):
    """Wooden balustrades: each of `runs` is {"a": [x, y], "b": [x, y], "at": [distances of the pedestals]}. `kerb` is a boarded foot
    of that height under them."""
    for r in runs:
        if kerb:
            start = len(s.verts)
            s.box(0, -0.13, z - kerb, math.dist(r["a"], r["b"]), 0.13, z + 0.005, "trim")
            _run(s, start, r["a"], r["b"])
        _balusters(s, r["a"], r["b"], z, height, "trim", step, sides, r.get("at", ()), size, radius)


@_g("wall")
def ihall_chimneys(s, stacks, z0, z1, links=(), base=None, cap=0.28, stone=STONE):
    """Brick chimneys [x0, y0, x1, y1] from z0 to z1 with a corbeled cap, in a row from south to north, and dark flues.

    `links` are the arched screens between one stack and the next: {"w", "spring", "sill", "t"} (heights are the model's), as high as
    the stacks. `base` [x0, y0, x1, y1, z0, z1] is the solid brickwork they stand on.
    """
    if base:
        x0, y0, x1, y1, b0, b1 = base
        s.box(x0, y0, b0, x1, y1, b1, "wall")
        s.box(x0 - 0.04, y0 - 0.04, b1 - 0.07, x1 + 0.04, y1 + 0.04, b1, "wall")
    for x0, y0, x1, y1 in stacks:
        s.box(x0, y0, z0, x1, y1, z1 - cap, "wall")
        for g, p, q in ((0.04, 1.0, 0.66), (0.09, 0.66, 0.3)):
            s.box(x0 - g, y0 - g, z1 - cap * p, x1 + g, y1 + g, z1 - cap * q, "wall")
        s.solid([(x, y, z1 - cap * 0.3) for x, y in ((x0 - 0.07, y0 - 0.07), (x1 + 0.07, y0 - 0.07), (x1 + 0.07, y1 + 0.07), (x0 - 0.07, y1 + 0.07))],
                [(x, y, z1) for x, y in ((x0 + 0.05, y0 + 0.05), (x1 - 0.05, y0 + 0.05), (x1 - 0.05, y1 - 0.05), (x0 + 0.05, y1 - 0.05))], stone)
        s.box(x0 + 0.16, y0 + 0.16, z1 - 0.02, x1 - 0.16, y1 - 0.16, z1 + 0.008, "#171513")
    for (x0, _, x1, y1), (_, v0, _, _), g in zip(stacks, stacks[1:], links):
        mid, run, start, t = (x0 + x1) / 2, v0 - y1, len(s.verts), g["t"] / 2
        o = {"at": 0.02 + run / 2, "w": g["w"], "sill": g["sill"], "head": g["spring"] + g["w"] / 2, "top": "round"}
        _sheet(s, [(0, z0), (run + 0.04, z1 - cap * 0.5), (0, z1 - cap * 0.5)], [o], -t, t, "wall")
        s.box(0, -t - 0.05, z1 - cap * 0.5, run + 0.04, t + 0.05, z1 - cap * 0.2, stone)
        _run(s, start, (mid, y1 - 0.02), (mid, v0 + 0.02))


@_g("metal")
def ihall_pipes(s, a, b, at, z0, z1, radius=0.055, step=1.5, head=True):
    """Rain pipes down a wall at the distances in `at`: a round pipe on straps, and a box-shaped head at the top."""
    start = len(s.verts)
    for x in at:
        s.rod((x, -0.1, z0), (x, -0.1, z1 - (0.3 if head else 0)), radius, "metal", sides=8)
        for k in range(int((z1 - z0 - 0.5) / step)):
            z = z0 + 0.4 + k * step
            s.box(x - radius * 1.7, -0.1 - radius * 1.25, z, x + radius * 1.7, 0.022, z + 0.1, "metal")
        if head:
            s.solid([(x + p * 0.09, q, z1 - 0.34) for p, q in ((-1, -0.18), (1, -0.18), (1, -0.01), (-1, -0.01))], [(x + p * 0.2, q, z1) for p, q in ((-1, -0.27), (1, -0.27), (1, 0.005), (-1, 0.005))], "metal")
    _run(s, start, a, b)


@_g("trim")
def ihall_steeple(s, x, y, stages, roof="#5f6462", gilt=GILT):
    """A wooden steeple at (x, y), as a stack of `stages` from the bottom up. Every stage has `z0` and `z1`, and `kind`:

    "drum": an `n`-sided storey, `r` from its middle to a side, `t` thick; `arch` [width, sill, head] opens every side, or `blind`
    fills it (with `louvers`), `low` boards its foot up to that height; `pilaster` [width, depth]; `columns` [radius, inset] stand free at the corners; `cornice` [height,
    depth], `teeth` dentils, `panels`, `clock` a dial's radius at `clock_z` (with a `wreath`), `rustic` a course height for boards cut like stone;
    "roof": sides `n`, `r0` to `r1`, `curve` straight | ogee | dome | bell; "balustrade": `n`, `r`, `post`; "urns": `n`, `r`, both at the
    fractions `frac` of each side (0 is the corner), urns on a
    `plinth` [width, height];
    "dials": clock faces alone, `clock` their radius at `clock_z`, tones `face` and `ink`; "bell": radius `r`, `beam`; "vane": rod and arrow; "ball": a gilded ball of radius `r`.
    """
    for g in stages:
        kind, z0, z1, n, r = g["kind"], g["z0"], g["z1"], g.get("n", 8), g.get("r", 1.0)
        pts, h = _poly(x, y, r, n), z1 - z0
        if kind == "drum":
            _drum(s, x, y, g, pts, roof)
        elif kind == "roof":
            r0, r1, curve, many = g["r0"], g["r1"], g.get("curve", "straight"), g.get("steps", 8)
            fall = {"straight": lambda u: 1 - u, "dome": lambda u: math.sqrt(max(0, 1 - u * u)), "ogee": lambda u: 0.5 + 0.5 * math.cos(math.pi * u),
                    "bell": lambda u: (1 - u) ** 2 * 0.75 + (1 - u) * 0.25}[curve]
            many = 1 if curve == "straight" else many
            prof = [(max(0.004, r1 + (r0 - r1) * fall(k / many)), z0 + h * k / many) for k in range(many + 1)]
            base = len(s.verts)
            for p, zp in prof:
                s.verts += [(*c, zp) for c in _poly(x, y, p, n)]
            quads = [(base + k * n + i, base + k * n + (i + 1) % n, base + (k + 1) * n + (i + 1) % n, base + (k + 1) * n + i) for k in range(many) for i in range(n)]
            s.faces += quads + [tuple(range(base, base + n))[::-1], tuple(range(base + many * n, base + (many + 1) * n))]
            s.mats += [g.get("mat", roof)] * (len(quads) + 2)
        elif kind == "balustrade":
            for a, b in zip(pts, pts[1:] + pts[:1]):
                _balusters(s, a, b, z0, h, "trim", g.get("step", 0.24), 5, [f * math.dist(a, b) for f in g.get("frac", [0])], g.get("post", 0.24), 0.045)
        elif kind == "urns":
            for a, b in zip(pts, pts[1:] + pts[:1]):
                for f in g.get("frac", [0]):
                    u, v, (w, low) = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, g.get("plinth", (0, 0))
                    if low:
                        s.box(u - w / 2, v - w / 2, z0 - low, u + w / 2, v + w / 2, z0 + 0.01, "trim")
                    _urn(s, u, v, z0, h, g.get("mat", "trim"), 8)
        elif kind == "dials":  # one on each side, `out` from the wall
            for a, b in zip(pts, pts[1:] + pts[:1]):
                start = len(s.verts)
                _face(s, math.dist(a, b) / 2, g["clock_z"], g["clock"], -g.get("out", 0.032), face=g.get("face", "#f1eee2"), ink=g.get("ink", "#1a1a1a"), rim="trim", ring=g.get("ring", False))
                _run(s, start, a, b)
        elif kind == "bell":
            s.lathe(x, y, [(r, 0), (r * 0.98, 0.06 * h), (r * 0.78, 0.25 * h), (r * 0.62, 0.55 * h), (r * 0.54, 0.8 * h), (r * 0.3, 0.92 * h), (0.0001, 0.94 * h)], g.get("mat", "#5c5138"), sides=16, z=z0)
            s.box(x - g["beam"], y - 0.12, z0 + 0.93 * h, x + g["beam"], y + 0.12, z0 + 0.93 * h + 0.22, "#5a4632")
        elif kind == "ball":
            s.lathe(x, y, [(0.0001 + r * math.sin(math.pi * k / 8), r - r * math.cos(math.pi * k / 8)) for k in range(9)], gilt, sides=12, z=z0)
        elif kind == "vane":
            s.rod((x, y, z0 - 0.1), (x, y, z1), g.get("rod", 0.035), IRON, sides=6)
            size, zz = g.get("size", 0.5), z0 + h * g.get("at", 0.7)
            s.box(x - size, y - 0.012, zz - 0.03, x + size, y + 0.012, zz + 0.03, gilt)
            s.prism([(x + size * 0.9, zz - 0.16), (x + size * 1.35, zz), (x + size * 0.9, zz + 0.16)], y - 0.014, y + 0.014, gilt)
            s.prism([(x - size * 1.3, zz - 0.17), (x - size * 0.75, zz - 0.02), (x - size * 0.75, zz + 0.02), (x - size * 1.3, zz + 0.17), (x - size * 1.1, zz)], y - 0.014, y + 0.014, gilt)
            for dx, dy in ((size * 0.6, 0), (0, size * 0.6)) if g.get("arms") else ():
                s.rod((x - dx, y - dy, z0 + h * 0.35), (x + dx, y + dy, z0 + h * 0.35), 0.015, IRON, sides=5)
        else:
            raise ValueError(f"unknown steeple stage {kind!r}")


def _wreath(s, x, z, r, y):
    """Two carved branches round the lower part of a dial, as leaves set in pairs."""
    for e in (-1, 1):
        for k in range(9):
            t = math.radians(-82 + 100 * k / 8)
            c, n = math.cos(t) * e, math.sin(t)
            for lean, reach in ((0.5, 0.2), (-0.35, 0.13)):  # one leaf outward, one inward, both along the branch
                u, v = -n * e + c * lean, abs(c) + n * lean
                p, w = (x + c * r, z + n * r), r * 0.05
                _leaf(s, p, (p[0] + u * r * reach, p[1] + v * r * reach), w * 1.2, y + 0.002, 0.075, "trim")


def _drum(s, x, y, g, pts, roof):
    """One storey of a steeple: `pts` are its corners."""
    z0, z1, n, r, tone, t = g["z0"], g["z1"], len(pts), g["r"], g.get("mat", "trim"), g.get("t", 0.2)
    side, (ch, cd), kind = 2 * r * math.tan(math.pi / n), g.get("cornice", [0.4, 0.3]), g.get("top", "round")
    trap = t * math.tan(math.pi / n)  # the sides meet in a miter
    for k in range(n):
        start, holes, first = len(s.verts), [], len(s.faces)
        if g.get("arch"):
            w, sill, head = g["arch"]
            holes = [{"at": side / 2, "w": w, "sill": sill, "head": head, "top": kind}]
        _sheet(s, [(0, z0), (side, z1), (0, z1)], holes, 0, t, tone)
        s.verts[start:] = [(trap if v > 0 and u < 1e-6 else side - trap if v > 0 and u > side - 1e-6 else u, v, z) for u, v, z in s.verts[start:]]
        for o in holes:
            at, half = o["at"], o["w"] / 2
            if g.get("blind"):
                _flat(s, _hole(o, 0.02), t * 0.5, t * 0.5 + 0.03, g.get("fill", tone))
                for j in range(int((o["head"] - half * 0.6 - o["sill"]) / 0.22) if g.get("louvers") else 0):
                    z = o["sill"] + 0.1 + j * 0.22
                    s.box(at - half, t * 0.25, z, at + half, t * 0.5 + 0.01, z + 0.05, "trim")
            if g.get("low"):  # boards across the foot of an open arch, up to this height
                s.box(at - half - 0.01, t * 0.3, o["sill"] - 0.01, at + half + 0.01, t * 0.3 + 0.03, g["low"], tone)
                for j in range(int((g["low"] - o["sill"]) / 0.3)):
                    s.box(at - half, t * 0.3 - 0.015, o["sill"] + 0.3 * j + 0.27, at + half, t * 0.3 + 0.01, o["sill"] + 0.3 * j + 0.3, tone)
            if g.get("sash"):  # a sash window in a molded frame, under a small pediment
                ihall_sashes(s, (0, 0), (side, 0), [{**o, "panes": g["sash"]}], deep=0.05, frame=0.07)
                rise, zt = half * 0.8, o["head"] + 0.3
                for e in (-1, 1):
                    s.box(at + e * (half + 0.13) - 0.11, -0.06, o["sill"] - 0.05, at + e * (half + 0.13) + 0.11, 0.012, zt, "trim")
                s.box(at - half - 0.3, -0.1, o["sill"] - 0.17, at + half + 0.3, 0.012, o["sill"] - 0.04, "trim")
                _flat(s, [(at - half - 0.24, zt - 0.02), (at + half + 0.24, zt - 0.02), (at, zt + rise)], -0.07, 0.012, "trim")
                for p, q in (((at - half - 0.36, zt), (at, zt + rise + 0.08)), ((at, zt + rise + 0.08), (at + half + 0.36, zt))):
                    s.sweep([(-0.012, -0.07), (0.12, -0.07), (0.17, 0.0), (0.17, 0.04), (-0.012, 0.04)], [(p[0], 0.0, p[1]), (q[0], 0.0, q[1])], "trim")
            if kind == "flat" and g.get("blind"):  # a square window: frame and cross bars
                _ring(s, _hole(o, 0.06), _hole(o, -0.05), -0.03, t * 0.5 + 0.01, "trim", hide="back")
                for p, q in (((at, o["sill"]), (at, o["head"])), ((at - half, (o["sill"] + o["head"]) / 2), (at + half, (o["sill"] + o["head"]) / 2))):
                    _bar(s, p, q, 0.035, t * 0.5 - 0.025 - 0.006 * (p[0] == q[0]), t * 0.5 + 0.004)
            if kind == "round" and not g.get("sash"):  # the arch ring, its keystone and the imposts
                _ring(s, _hole(o, 0.12)[1:-1], _hole(o)[1:-1], -0.045, 0.01, "trim", closed=False)
                s.box(at - 0.08, -0.08, o["head"] - 0.02, at + 0.08, 0.01, o["head"] + 0.2, "trim")
                for e in (-1, 1):
                    u = at + e * (half + 0.06)
                    s.box(u - 0.09, -0.06, o["head"] - half - 0.1, u + 0.09, 0.012, o["head"] - half, "trim")
        if g.get("rustic"):
            m = max(1, round((z1 - ch - z0) / g["rustic"]))
            c = (z1 - ch - z0) / m
            for j in range(m):
                s.box(0.01, -0.03, z0 + j * c + 0.02, side - 0.01, 0.012, z0 + (j + 1) * c - 0.02, tone)
            if g.get("pilaster"):  # its strips cover the ends of the boards
                _bare(s, first, (0, 0.01), (0, side - 0.01))
        if g.get("panels") and not holes:
            _raised(s, side * 0.2, z0 + (z1 - z0) * 0.18, side * 0.8, z1 - ch - (z1 - z0) * 0.12, 0, tone, 0.03, 0.08)
        if g.get("pilaster"):
            w, d = g["pilaster"]
            for u in g.get("pilaster_at") or (w * 0.62, side - w * 0.62):
                _pilaster(s, u, w, z0 + 0.06, z1 - ch, d, "trim")
        if g.get("clock"):
            if g.get("dial", True):
                _face(s, side / 2, g.get("clock_z", (z0 + z1 - ch) / 2), g["clock"], -0.032 if g.get("rustic") else 0.0, rim="trim")
            if g.get("wreath"):
                _wreath(s, side / 2, g.get("clock_z", (z0 + z1 - ch) / 2), g["clock"] * 1.12, -0.03)
        if g.get("teeth"):
            many = max(1, int(side / g["teeth"]))
            for j in range(many):
                u, w = side * (j + 0.5) / many, g["teeth"] * 0.28
                s.box(u - w, -cd * 0.6, z1 - ch * 0.62, u + w, 0.01, z1 - ch * 0.42, "trim")
        _bare(s, first, (1, 0.012), (1, 0.01), *([] if g.get("arch") and not g.get("blind") else [(1, t)]))
        _run(s, start, pts[k], pts[(k + 1) % n])
    reach = cd
    if g.get("columns"):
        cr, inset = g["columns"]
        reach, h = cd + inset, z1 - ch - z0
        for px, py in _poly(x, y, r + inset, n):
            s.lathe(px, py, [(cr * 1.4, 0), (cr * 1.4, 0.04 * h), (cr, 0.07 * h), (cr * 0.84, 0.9 * h), (cr * 1.05, 0.92 * h), (cr * 1.4, 0.96 * h), (cr * 1.4, h)], "trim", sides=12, z=z0)
    s.sweep(molding(("fascia", 0.24, 0.12), ("fillet", 0.05, 0.2), ("fascia", 0.29, 0.14), ("cyma reversa", 0.1, 0.4), ("fascia", 0.16, 0.86),
                    ("cyma recta", 0.16, 1.0), depth=reach, height=ch), [(px, py, z1 - ch) for px, py in pts], "trim", closed=True)
    low, lid = _poly(x, y, r - 0.02, n), _poly(x, y, r + reach * 0.96, n)  # a weathered top over the cornice, so nothing is open to the sky
    s.solid([(px, py, z1 - 0.05) for px, py in low], [(px, py, z1 - 0.02) for px, py in low], "trim")
    s.solid([(px, py, z1 - 0.01) for px, py in lid], [(px, py, z1 + 0.05) for px, py in low], roof)
    if g.get("arch") and not g.get("blind"):
        s.solid([(px, py, z0 - 0.03) for px, py in low], [(px, py, z0 + 0.06) for px, py in low], "trim")


def _clock_shaft(s, at, z0, base, shaft, wb, ws, db, ds, stone):
    """The stone base and shaft of the clock case."""
    first = len(s.faces)
    s.box(at - wb, -db, z0, at + wb, 0.018, base, stone)
    for k in range(2):  # two panels
        w = (2 * wb - 0.2) / 2
        _raised(s, at - wb + 0.1 + k * w + 0.06, z0 + 0.45, at - wb + 0.1 + (k + 1) * w - 0.06, base - 0.25, -db, stone, 0.02, 0.03)
    _entab(s, at - wb, at + wb, base, 0.2, 0.12, stone, y=-db)
    s.box(at - wb + 0.01, -db + 0.01, base, at + wb - 0.01, 0.018, base + 0.19, stone)
    s.box(at - ws + 0.05, -ds + 0.06, base + 0.1, at + ws - 0.05, 0.018, shaft + 0.02, stone)
    n = max(2, round((shaft - base) / 0.42))
    c = (shaft - base - 0.2) / n
    for k in range(n):  # long and short stones up both edges, the middle plain
        w = 0.52 if k % 2 else 0.3
        for e in (-1, 1):
            u, v = sorted((at + e * ws, at + e * (ws - w)))
            s.box(u, -ds, base + 0.2 + k * c + 0.008, v, 0.018, base + 0.2 + (k + 1) * c - 0.008, stone)
    _bare(s, first, (1, 0.018))


@_g("trim")
def ihall_case_clock(s, a, b, at, z0, base, shaft, hood, dial, dial_z, wide, deep, pediment, stone=None, case=None, parts="all", face="#f1eee2", ink="#1a1a1a"):
    """The tall clock case on an end wall: a stone base and shaft like a giant long-case clock, a hood with the dial, a pediment.

    `base` and `shaft` are the heights (model z) where each ends, `hood` [z0, z1] the box behind the dial; `wide` and `deep` are
    [base, shaft, hood] in meters; `pediment` its rise. The base and shaft take the tone `stone`, the hood `case`.
    `parts` is "all", "hood" (the dial and its hood alone) or "shaft" (the stonework alone, under a plain cap).
    """
    start, stone, case = len(s.verts), stone or "trim", case or "trim"
    wb, ws, wh = (w / 2 for w in wide)
    db, ds, dh = deep
    if parts != "hood":
        _clock_shaft(s, at, z0, base, shaft, wb, ws, db, ds, stone)
    if parts == "shaft":
        s.box(at - ws - 0.06, -ds - 0.06, shaft + 0.004, at + ws + 0.06, 0.018, shaft + 0.16, stone)
        s.solid([(at + p, q, shaft + 0.15) for p, q in ((-ws, -ds), (ws, -ds), (ws, 0.018), (-ws, 0.018))],
                [(at + p, q, shaft + 0.4) for p, q in ((-ws + 0.1, -0.02), (ws - 0.1, -0.02), (ws - 0.1, 0.018), (-ws + 0.1, 0.018))], stone)
        _run(s, start, a, b)
        return
    h0, h1 = hood
    front, low = -dh + 0.04, shaft + 0.2
    s.box(at - ws - 0.07, -ds - 0.12, shaft + 0.004, at + ws + 0.07, 0.026, low, case)  # a ledge, a neck with four brackets, the floor of the hood
    s.box(at - ws, -ds, low - 0.01, at + ws, 0.026, h0 - 0.13, case)
    for k in range(4):
        u = at + (ws - 0.13) * (2 * k / 3 - 1)
        side = [(-ds + 0.02, low + 0.1), (-ds - 0.12, low + 0.12), (-ds - 0.2, low + (h0 - low) * 0.5), (front - 0.02, h0 - 0.3), (front - 0.02, h0 - 0.13), (-ds + 0.02, h0 - 0.13)]
        s.solid([(u - 0.1, *p) for p in side], [(u + 0.1, *p) for p in side], case)
    s.box(at - wh - 0.05, front - 0.1, h0 - 0.14, at + wh + 0.05, 0.026, h0, case)
    s.box(at - wh + 0.04, front, h0 - 0.01, at + wh - 0.04, 0.026, h1 + 0.39, case)
    for e in (-1, 1):  # a scroll at each side of the dial under a short piece of entablature
        x, scroll = at + e * (wh - 0.05), [(0, 0), (0.1, 0.02), (0.15, 0.12), (0.09, 0.28), (0.12, 0.5), (0.27, 0.72), (0.33, 0.9), (0.3, 1.08), (0, 1.1)]
        _flat(s, [(x + e * p, h1 - 1.12 + q) for p, q in scroll], front + 0.02, front + 0.5, case)
        for p, q, r in ((0.09, 0.1, 0.1), (0.2, 0.95, 0.14)):
            s.rod((x + e * p, front - 0.05, h1 - 1.12 + q), (x + e * p, front + 0.54, h1 - 1.12 + q), r, case, sides=10)
        u, v = sorted((at + e * (wh - 0.42), at + e * (wh + 0.36)))
        s.box(u + 0.01, front, h1 + 0.01, v - 0.01, 0.0, h1 + 0.39, case)
        _entab(s, u, v, h1, 0.4, 0.24, case, y=front)
    z, e = h1 + 0.4, 0.71
    _flat(s, [(at - wh - e * 0.8, z - 0.01), (at + wh + e * 0.8, z - 0.01), (at, z + pediment * 0.92)], front - 0.03, 0.026, case)
    for p, q in (((at - wh - e, z), (at, z + pediment)), ((at, z + pediment), (at + wh + e, z))):
        s.sweep([(-0.012, -0.1), (dh + 0.16, -0.1), (dh + 0.24, 0.02), (dh + 0.24, 0.05), (-0.012, 0.05)], [(p[0], 0.0, p[1]), (q[0], 0.0, q[1])], case)
    _face(s, at, dial_z, dial, front, face=face, ink=ink, rim=case, ring=True)
    _run(s, start, a, b)


# ---------------------------------------------------------------- inside

@_g("trim")
def ihall_paneling(s, a, b, z0, z1, openings=(), bays=(), dado=0.9, entab=0.6, pilaster=None, order="doric", rail=2.9, teeth=0.16, thick=0.04, crown=0.25, flutes=0, casing=0.14, panels=None):
    """A paneled room side from `a` to `b`, seen from the right of that line: base, dado, raised panels, pilasters, entablature.

    `bays` are the distances where the wall divides: a pilaster (`pilaster` [width, out], or none) stands on each. Between two of
    them come a dado panel, a tall panel and one above `rail`; an `openings` entry (as in `ihall_wall`) in a bay leaves room for itself;
    `blank` true keeps the panels clear of something hung there (a fireplace) without cutting a hole.
    `panels` [x0, z0, x1, z1] replaces the panels worked out from the bays; a fifth number hollows the corners
    by that radius. `dado` 0 leaves out the base and the rail.
    """
    start, length = len(s.verts), math.dist(a, b)
    _sheet(s, [(0, z0), (length, z1), (0, z1)], [o for o in openings if not o.get("blank")], 0, thick, "trim")
    solid = sorted((o["at"] - o["w"] / 2 - casing, o["at"] + o["w"] / 2 + casing) for o in openings if o["sill"] < z0 + dado)

    def strips(x0, x1):
        for p, q in solid:
            if p < x1 and q > x0:
                if p > x0:
                    yield x0, p
                x0 = max(x0, q)
        if x1 > x0:
            yield x0, x1
    for x0, x1 in strips(0, length) if dado else ():
        s.box(x0, -0.03, z0, x1, 0.01, z0 + 0.2, "trim")
        s.sweep(molding(("cyma reversa", 0.4, 0.7), ("torus", 0.6, 1.0), depth=0.07, height=0.09), [(x0, 0, z0 + dado), (x1, 0, z0 + dado)], "trim")
    if entab:
        _entab(s, 0.012, length - 0.012, z1 - entab, entab, crown, "trim", teeth=teeth)
    edges, pw, top, m = sorted({0, *bays, length}), (pilaster or [0, 0])[0], z1 - entab, 0.09
    for x in bays if pilaster else ():
        s.box(x - pw * 0.6, -pilaster[1] - 0.03, z0, x + pw * 0.6, 0.012, z0 + dado + 0.1 if dado else z0 + 0.35, "trim")  # its pedestal
        _pilaster(s, x, pw, z0 + dado + 0.1 if dado else z0 + 0.35, top, pilaster[1], "trim", order=order, flutes=flutes)
    for o in (o for o in openings if not o.get("blank")):
        on_floor = o["sill"] <= z0 + 0.05
        outer, inner = (_footed(o, casing, z0), _footed(o, -0.012, z0)) if on_floor else (_hole(o, casing), _hole(o, -0.012))
        _ring(s, outer, inner, -0.045, 0.02, "trim", closed=not on_floor)
    for x0, za, x1, zb, *scoop in panels or ():
        if not scoop:
            _raised(s, x0, za, x1, zb, 0, "trim")
            continue
        r, rings = scoop[0], []  # corners hollowed by a quarter circle
        for g in (0.0, 0.05):
            corners = ((x0, za, 90, 0), (x1, za, 180, 90), (x1, zb, 270, 180), (x0, zb, 360, 270))
            rings.append([(min(max(cx + (r + g) * math.cos(math.radians(p + (e - p) * k / 5)), x0 + g), x1 - g), min(max(cz + (r + g) * math.sin(math.radians(p + (e - p) * k / 5)), za + g), zb - g)) for cx, cz, p, e in corners for k in range(6)])
        s.solid([(u, 0.004, v) for u, v in rings[0]], [(u, -0.018, v) for u, v in rings[1]], "trim")
    for x0, x1 in zip(edges, edges[1:]) if panels is None else ():
        p, q = x0 + (pw * 0.62 if x0 in bays else 0) + m, x1 - (pw * 0.62 if x1 in bays else 0) - m
        free, x = [], p
        for o in sorted((o for o in openings if o["at"] + o["w"] / 2 > p and o["at"] - o["w"] / 2 < q), key=lambda o: o["at"]):
            u, v = o["at"] - o["w"] / 2 - casing - 0.06, o["at"] + o["w"] / 2 + casing + 0.06
            free.append((x, u))
            x, u, v = v, max(p, u), min(q, v)
            if o["head"] + casing + 0.25 < top:
                _raised(s, u, o["head"] + casing + 0.1, v, top - 0.12, 0, "trim")
            if o["sill"] - casing > z0 + dado + 0.25:
                _raised(s, u, z0 + dado + 0.16, v, o["sill"] - casing - 0.08, 0, "trim")
            if o["sill"] >= z0 + dado:
                _raised(s, u, z0 + 0.27, v, z0 + dado - 0.08, 0, "trim")
        for u, v in free + [(x, q)]:
            if v - u > 0.22:
                _raised(s, u, z0 + 0.27, v, z0 + dado - 0.08, 0, "trim")
                _raised(s, u, z0 + dado + 0.16, v, min(rail, top) - 0.06, 0, "trim")
                if top - rail > 0.45:
                    _raised(s, u, rail + 0.06, v, top - 0.1, 0, "trim")
    _run(s, start, a, b)


@_g("wall")
def ihall_cove(s, x0, y0, x1, y1, z, flat, reach, steps=7, border=0.12):
    """A plaster ceiling that curves up from the cornice at `z` to a flat field at `flat`, `reach` meters in from the walls."""
    rings = []
    for k in range(steps + 1):
        t = math.pi / 2 * k / steps
        g, h = reach * (1 - math.cos(t)), (flat - z) * math.sin(t)
        rings.append([(x0 + g, y0 + g, z + h), (x1 - g, y0 + g, z + h), (x1 - g, y1 - g, z + h), (x0 + g, y1 - g, z + h)])
    base = len(s.verts)
    for ring in rings:
        s.verts += ring
    for k in range(steps):
        for i in range(4):
            s.faces.append((base + 4 * k + i, base + 4 * k + (i + 1) % 4, base + 4 * k + 4 + (i + 1) % 4, base + 4 * k + 4 + i))
            s.mats.append("wall")
            s.wraps[len(s.faces) - 1] = {}
    lid = len(s.verts)  # closed above, so it is a solid with the vault hollowed out of it
    s.verts += [(x0, y0, flat + 0.06), (x1, y0, flat + 0.06), (x1, y1, flat + 0.06), (x0, y1, flat + 0.06)]
    s.faces += [tuple(base + 4 * steps + i for i in range(4)), tuple(lid + i for i in range(4))] + [(base + i, base + (i + 1) % 4, lid + (i + 1) % 4, lid + i) for i in range(4)]
    s.mats += ["wall"] * 6
    if border:
        a, b, c, d = x0 + reach - border, y0 + reach - border, x1 - reach + border, y1 - reach + border
        s.sweep([(0, 0), (0.05, -0.05), (border, -0.05), (border + 0.04, 0.0)], [(a, b, flat), (a, d, flat), (c, d, flat), (c, b, flat)], "wall", closed=True)


@_g("trim")
def ihall_columns(s, at, z0, z1, radius, plinth=0, flutes=16, order="doric"):
    """Tapered, fluted columns at each [x, y] of `at` with molded bases and capitals, on square pedestals `plinth` high."""
    r, foot, cap = radius, z0 + plinth, radius * 1.1
    lo, hi, n = foot + r, z1 - cap, flutes * 2
    for x, y in at:
        if plinth:
            s.box(x - r * 1.5, y - r * 1.5, z0, x + r * 1.5, y + r * 1.5, foot - 0.09, "trim")
            s.box(x - r * 1.62, y - r * 1.62, foot - 0.09, x + r * 1.62, y + r * 1.62, foot, "trim")
        s.box(x - r * 1.4, y - r * 1.4, foot, x + r * 1.4, y + r * 1.4, foot + r * 0.4, "trim")
        _turned(s, x, y, [(r * 1.36, 0), (r * 1.4, r * 0.15), (r * 1.3, r * 0.32), (r * 1.1, r * 0.42), (r, r * 0.6)], "trim", 16, foot + r * 0.4)

        def ring(rad, z):
            return [(x + rad * (0.93 if i % 2 else 1) * math.cos(2 * math.pi * i / n), y + rad * (0.93 if i % 2 else 1) * math.sin(2 * math.pi * i / n), z) for i in range(n)]
        first = len(s.faces)
        s.solid(ring(r, lo - 0.01), ring(r * 0.85, hi + 0.01), "trim")
        _bare(s, first, (2, lo - 0.01), (2, hi + 0.01))
        _turned(s, x, y, [(r * 0.9, 0), (r * 0.95, cap * 0.1), (r * 0.86, cap * 0.14)], "trim", 14, hi)
        _turned(s, x, y, [(r * 0.86, cap * 0.13), (r * 0.86, cap * 0.41)], "trim", 14, hi)
        _turned(s, x, y, [(r * 0.98, cap * 0.4), (r * 1.18, cap * 0.7)], "trim", 14, hi)
        if order == "ionic":
            for dx, dy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                s.rod((x + dx * r * 0.95, y + dy * r * 0.62, hi + cap * 0.55), (x + dx * r * 0.95, y + dy * r * 1.12, hi + cap * 0.55), r * 0.36, "trim", sides=10)
        s.box(x - r * 1.22, y - r * 1.22, hi + cap * 0.7, x + r * 1.22, y + r * 1.22, z1, "trim")


@_g("trim")
def ihall_entablature(s, path, z, height, depth, triglyphs=0, closed=False, back=0):
    """A full entablature along a path of [x, y] points, projecting to the right of it; `triglyphs` spaces a Doric frieze.
    `back` carries it that far behind the path, over columns that stand clear of a wall."""
    profile = molding(("fascia", 0.22, 0.2), ("fillet", 0.05, 0.3), ("fascia", 0.33, 0.2), ("cyma reversa", 0.07, 0.42), ("fascia", 0.17, 0.92), ("cyma recta", 0.16, 1.0), depth=depth, height=height)
    profile[0], profile[-1] = (-back - 0.01, 0.0), (-back - 0.01, height)
    s.sweep(profile, [(*p, z) for p in path], "trim", closed=closed)
    for p, q in zip(path, path[1:] + (path[:1] if closed else [])):
        length, start = math.dist(p, q), len(s.verts)
        n, w, d, first = int(length / triglyphs) if triglyphs else 0, height * 0.19, depth * 0.2, len(s.faces)
        for k in range(n):
            x = length / 2 + (k - (n - 1) / 2) * triglyphs
            s.box(x - w * 0.52, -d - 0.012, z + height * 0.27, x + w * 0.52, 0, z + height * 0.6, "trim")
            for e in (-1, 0, 1):
                s.box(x + e * w * 0.36 - w * 0.13, -d - 0.025, z + height * 0.28, x + e * w * 0.36 + w * 0.13, 0, z + height * 0.59, "trim")
            s.box(x - w * 0.5, -depth * 0.85, z + height * 0.62, x + w * 0.5, 0, z + height * 0.675, "trim")
        _bare(s, first, (1, 0), (2, z + height * 0.28), (2, z + height * 0.59))
        _run(s, start, p, q)


@_g("wood")
def ihall_stair(s, flights, landings=(), rail_h=0.85, tread=0.04, rail=None, soffit=0.18, white=WHITE):
    """An open stair. `flights` are {"at": [x, y, z] the foot's left corner looking up, "dir": "N"|"E"|"S"|"W", "n": risers, "rise",
    "go": tread depth, "w": width, "rails": "L", "R" or "LR"}; `landings` are [x0, y0, x1, y1, z] with z the top.
    """
    turn, rail = {"N": (0, 1), "E": (1, 0), "S": (0, -1), "W": (-1, 0)}, rail or DARK
    for f in flights:
        start, (x, y, z), n, rise, go, w = len(s.verts), f["at"], f["n"], f["rise"], f["go"], f["w"]
        slope, run = rise / go, n * go
        for k in range(n):  # up along local y, the left side at x = 0
            top = (k + 1) * rise
            s.box(0, k * go, max(0, top - rise - soffit), w, (k + 1) * go + 0.01, top - tread, white)
            s.box(-0.03, k * go - 0.03, top - tread, w + 0.03, (k + 1) * go + 0.004, top, "wood")
        for side in f.get("rails", ""):
            u = 0.07 if side == "L" else w - 0.07
            low = [(u - 0.035, 0, rise + rail_h - 0.05), (u + 0.035, 0, rise + rail_h - 0.05), (u + 0.035, run, rise + rail_h - 0.05 + run * slope), (u - 0.035, run, rise + rail_h - 0.05 + run * slope)]
            s.slab(low, 0.07, rail)
            for k in range(n):
                for e in (0.25, 0.75):
                    v = (k + e) * go
                    _turned(s, u, v, [(0.028, 0), (0.018, 0.08), (0.032, 0.28), (0.013, 0.62), (0.02, rail_h - 0.04 + (v * slope - k * rise))], white, 5, (k + 1) * rise - 0.005)
            for v, zz in ((0.02, rise), (run - 0.02, n * rise)):
                s.box(u - 0.06, v - 0.06, zz - 0.02, u + 0.06, v + 0.06, zz + rail_h + 0.1, white)
        c, d = turn[f["dir"]]
        s.verts[start:] = [(x + p * d + q * c, y - p * c + q * d, z + v) for p, q, v in s.verts[start:]]
    for x0, y0, x1, y1, z in landings:
        s.box(x0, y0, z - 0.25, x1, y1, z - tread, white)
        s.box(x0, y0, z - tread, x1, y1, z - 0.002, "wood")


@_g("trim")
def ihall_guard(s, runs, height=0.9, step=0.13, rail=None, wood="trim"):
    """Rails on level floors and at the bar of a room: `runs` of [x0, y0, x1, y1, z] with turned balusters and a dark rail."""
    for x0, y0, x1, y1, z in runs:
        start, length = len(s.verts), math.dist((x0, y0), (x1, y1))
        s.box(0, -0.04, z, length, 0.04, z + 0.08, wood)
        s.box(0, -0.045, z + height - 0.06, length, 0.045, z + height, rail or DARK)
        n = max(1, round(length / step))
        for k in range(n):
            _turned(s, (k + 0.5) * length / n, 0, [(0.026, 0), (0.016, 0.08), (0.03, 0.28), (0.013, 0.6), (0.02, height - 0.13)], wood, 5, z + 0.075)
        for u in (0.0, length):
            s.box(u - 0.06, -0.06, z, u + 0.06, 0.06, z + height + 0.06, wood)
        _run(s, start, (x0, y0), (x1, y1))


@_g("trim")
def ihall_fireplace(s, a, b, at, z0, w, h, wide, tall, out=0.16, marble="#b9b4ab", over=None):
    """A fireplace on a room side: marble slips round a dark hearth, a molded wood frame and mantel, andirons.

    `w` and `h` are the opening, `wide` and `tall` the whole frame. `over` [width, height] adds a paneled overmantel.
    """
    start, x0, x1 = len(s.verts), at - wide / 2, at + wide / 2
    m = min(0.2, (wide - w) / 3)

    def frame(half, top, foot=0.0):
        return [(at - half, z0 + foot), (at - half, z0 + top), (at + half, z0 + top), (at + half, z0 + foot)]
    s.box(at - w / 2 - 0.005, -0.02, z0 - 0.034, at + w / 2 + 0.005, 0.012, z0 + h + 0.005, "#1c1917")
    _ring(s, frame(w / 2 + m, h + m, -0.024), frame(w / 2, h, -0.024), -0.05, 0.02, marble, closed=False)
    _ring(s, frame(wide / 2, tall - 0.16), frame(w / 2 + m - 0.01, h + m - 0.01), -out * 0.6, 0.028, "trim", closed=False)
    _entab(s, x0 - 0.03, x1 + 0.03, z0 + tall - 0.17, 0.17, out + 0.06, "trim")
    s.box(at - w / 2 - m, -0.55, z0 - 0.045, at + w / 2 + m, 0.036, z0 + 0.012, marble)
    for e in (-1, 1):  # andirons, and logs in front of the dark back
        s.lathe(at + e * w * 0.24, -0.16, [(0.05, 0), (0.02, 0.05), (0.02, 0.3), (0.045, 0.36), (0.0001, 0.42)], GILT, sides=8, z=z0 + 0.012)
    for k in range(3):
        s.rod((at - w * 0.32, -0.1 + 0.03 * k, z0 + 0.13 + 0.08 * (k % 2)), (at + w * 0.32, -0.12 + 0.03 * k, z0 + 0.14 + 0.07 * (k % 2)), 0.05, "#4a3626", sides=7)
    if over:
        w2, h2, z = over[0] / 2, over[1], z0 + tall
        _ring(s, [(at - w2, z), (at - w2, z + h2), (at + w2, z + h2), (at + w2, z)], [(at - w2 + 0.12, z + 0.12), (at - w2 + 0.12, z + h2 - 0.12), (at + w2 - 0.12, z + h2 - 0.12), (at + w2 - 0.12, z + 0.12)], -0.07, 0.014, "trim")
        _raised(s, at - w2 + 0.17, z + 0.17, at + w2 - 0.17, z + h2 - 0.17, -0.006, "trim")
        _entab(s, at - w2 - 0.02, at + w2 + 0.02, z + h2, 0.2, 0.16, "trim", teeth=0.08)
    _run(s, start, a, b)


def _place(s, start, x, y, z, turn):
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    s.verts[start:] = [(x + p * c - q * n, y + p * n + q * c, z + r) for p, q, r in s.verts[start:]]


def _chair(s, x, y, z, turn, wood, kind="windsor"):
    """A chair facing `turn` degrees from +x: Windsor (a bow of spindles), or a tall paneled armchair ("arm", or "sun" with a carved sun)."""
    start = len(s.verts)
    if kind == "windsor":
        seat = ((-0.2, -0.2), (0.21, -0.23), (0.21, 0.23), (-0.2, 0.2))
        s.solid([(p * 0.9, q * 0.9, 0.41) for p, q in seat], [(p, q, 0.45) for p, q in seat], wood)
        for p, q in ((-0.13, -0.13), (0.14, -0.15), (0.14, 0.15), (-0.13, 0.13)):
            _stick(s, (p * 1.5, q * 1.45, 0), (p, q, 0.42), 0.016, wood)
        bow = [(-0.18 - 0.1 * math.sin(math.pi * k / 6), -0.2 * math.cos(math.pi * k / 6), 0.45 + 0.5 * math.sin(math.pi * k / 6)) for k in range(7)]
        for p, q in zip(bow, bow[1:]):
            _stick(s, p, q, 0.013, wood, 3)
        for q in (-0.1, 0, 0.1):
            _stick(s, (-0.17, q * 0.9, 0.45), (-0.27, q * 1.1, 0.45 + 0.5 * math.sqrt(max(0, 1 - (q * 5.5) ** 2))), 0.008, wood, 3)
        for e in (-1, 1):
            _stick(s, (-0.23, e * 0.17, 0.68), (0.12, e * 0.25, 0.67), 0.014, wood)
            _stick(s, (0.1, e * 0.24, 0.67), (0.08, e * 0.19, 0.45), 0.011, wood)
    else:
        s.box(-0.26, -0.29, 0.36, 0.28, 0.29, 0.44, wood)
        s.box(-0.2, -0.23, 0.43, 0.25, 0.23, 0.49, "#5a2a22")
        for e in (-1, 1):
            for p in (-0.24, 0.24):
                s.box(p - 0.03, e * 0.26 - 0.03, 0, p + 0.03, e * 0.26 + 0.03, 0.37, wood)
            s.box(-0.27, e * 0.26 - 0.03, 0.43, -0.21, e * 0.26 + 0.03, 1.3, wood)
            s.box(-0.24, e * 0.27 - 0.025, 0.68, 0.24, e * 0.27 + 0.025, 0.73, wood)
            s.box(0.18, e * 0.27 - 0.022, 0.43, 0.23, e * 0.27 + 0.022, 0.69, wood)
        s.box(-0.26, -0.1, 0.43, -0.225, 0.1, 1.26, wood)
        crest = [(-0.31, 1.25), (0.31, 1.25), (0.27, 1.4), *[(0.2 * math.cos(math.pi * k / 8), 1.4 + 0.13 * math.sin(math.pi * k / 8)) for k in range(9)], (-0.27, 1.4)]
        s.solid([(-0.28, p, q) for p, q in crest], [(-0.215, p, q) for p, q in crest], wood)
        if kind == "sun":  # the half sun on the crest, gilded
            sun = [(0.1 * math.cos(math.pi * k / 8), 1.32 + 0.1 * math.sin(math.pi * k / 8)) for k in range(9)]
            s.solid([(-0.22, p, q) for p, q in sun], [(-0.2, p, q) for p, q in sun], GILT)
            for t in (math.pi * k / 8 for k in range(1, 8)):
                _stick(s, (-0.207, 0.11 * math.cos(t), 1.32 + 0.11 * math.sin(t)), (-0.207, 0.17 * math.cos(t), 1.32 + 0.17 * math.sin(t)), 0.006, GILT)
    _place(s, start, x, y, z, turn)


@_g("wood")
def ihall_furniture(s, z, tables=(), chairs=(), cloth="#4d6b4b", screens=()):
    """Tables under cloth and chairs. `tables` [x, y, turn, width, depth] with papers, an inkstand and a candle on each;
    `chairs` [x, y, turn] or [x, y, turn, "windsor" | "arm" | "sun"], facing `turn` degrees from east; `screens` [x, y, turn]
    are folding screens of three cloth leaves. `z` is the floor."""
    for x, y, turn in screens:
        start = len(s.verts)
        for k in range(3):  # leaves set in a zigzag
            u, e = -0.8 + 0.53 * k, (1, -1)[k % 2] * 0.12
            _flat(s, [(0.0, 0.02), (0.0, 1.8), (0.54, 1.8), (0.54, 0.02)], -0.012, 0.012, cloth)
            s.verts[-8:] = [(u + p, q + e * (2 * p / 0.54 - 1), r) for p, q, r in s.verts[-8:]]
        _place(s, start, x, y, z, turn)
    for k, (x, y, turn, w, d) in enumerate(tables):
        start, u, v = len(s.verts), w / 2, d / 2
        corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        s.solid([(p * (u + 0.06), q * (v + 0.06), 0.015) for p, q in corners], [(p * u, q * v, 0.76) for p, q in corners], cloth)
        left = w * (-0.3 + 0.07 * (k % 3))
        first = len(s.faces)
        s.box(left, -0.15, 0.755, left + 0.21, 0.13, 0.768, "#e9dfc4")
        s.box(w * 0.2, -0.12 + 0.05 * (k % 2), 0.755, w * 0.2 + 0.16, 0.12, 0.79, "#6b3d2a")
        _bare(s, first, (2, 0.755), (0, left), (0, left + 0.21))
        _turned(s, 0.02, 0.18, [(0.05, 0), (0.05, 0.015), (0.03, 0.03), (0.035, 0.07), (0.0001, 0.075)], "#8c8c88", 8, 0.755)
        _turned(s, w * 0.12, 0.18, [(0.05, 0), (0.012, 0.03), (0.012, 0.16), (0.022, 0.18)], GILT, 8, 0.755)
        _turned(s, w * 0.12, 0.18, [(0.011, 0), (0.011, 0.185), (0.0001, 0.19)], "#f1ead8", 6, 0.93)
        _place(s, start, x, y, z, turn)
    for x, y, turn, *kind in chairs:
        _chair(s, x, y, z, turn, "wood", *kind)


@_g("trim")
def ihall_rosette(s, x, y, z, r, petals=36):
    """A round plaster ornament under a ceiling at `z`: two molded rings, small bosses between them and a fan of leaves."""
    for r0, r1, d in ((0.88, 1.0, 0.09), (0.5, 0.62, 0.11), (0.0, 0.1, 0.14)):
        a, b = max(0.0001, r0 * r), r1 * r
        s.lathe(x, y, [(b, -d * 0.4), (b, 0.0), (a, 0.0), (a, -d * 0.4), ((a * 3 + b) / 4, -d), ((a + b * 3) / 4, -d), (b, -d * 0.4)], "trim", sides=32, z=z + 0.006)
    for k in range(petals):
        t, w, base = 2 * math.pi * k / petals, math.pi / petals * 0.92, len(s.verts)
        for q, e, d in ((0.08, 0, 0.006), (0.43, w, 0.006), (0.5, 0, 0.006), (0.43, -w, 0.006), (0.4, 0, 0.075)):
            s.verts.append((x + r * q * math.cos(t + e), y + r * q * math.sin(t + e), z - d))
        for i in range(4):  # a ridged leaf, seen from below
            s.faces.append((base + i, base + (i + 1) % 4, base + 4))
            s.mats.append("trim")
    for k in range(8):
        t = 2 * math.pi * k / 8
        s.lathe(x + r * 0.75 * math.cos(t), y + r * 0.75 * math.sin(t), [(0.0001, -0.07), (0.05 * r, -0.06), (0.085 * r, 0.0), (0.0001, 0.0)], "trim", sides=10, z=z + 0.006)


@_g("cloth")
def ihall_shades(s, a, b, openings, drop=1.05, deep=0.1, folds=9):
    """Gathered cloth shades across the top of windows, seen from the right of the line from `a` to `b`; `drop` is how far they hang."""
    start = len(s.verts)
    for o in openings:
        x0, w, top, rows, cols = o["at"] - o["w"] / 2 + 0.03, o["w"] - 0.06, o["head"] - 0.02, 4, folds * 2
        for back in (0.0, 0.012):
            base = len(s.verts)
            for j in range(rows + 1):
                u = j / rows
                for i in range(cols + 1):
                    v = i / cols
                    puff = (0.012 + 0.03 * u) * (1 if i % 2 else -1) + 0.07 * math.sin(math.pi * u) * (u > 0.4)
                    s.verts.append((x0 + w * v, deep - puff + back, top - drop * u * (1 - 0.12 * math.sin(math.pi * v * 3) ** 2 * u)))
            for j in range(rows):
                for i in range(cols):
                    p = base + j * (cols + 1) + i
                    s.faces.append((p, p + 1, p + cols + 2, p + cols + 1))
                    s.mats.append("cloth")
                    s.wraps[len(s.faces) - 1] = {}
        for i in (0, cols):  # the side edges tie front and back together
            for j in range(rows):
                p, q = base - (rows + 1) * (cols + 1) + j * (cols + 1) + i, base + j * (cols + 1) + i
                s.faces.append((p, p + cols + 1, q + cols + 1, q))
                s.mats.append("cloth")
        for j in (0, rows):
            for i in range(cols):
                p, q = base - (rows + 1) * (cols + 1) + j * (cols + 1) + i, base + j * (cols + 1) + i
                s.faces.append((p, p + 1, q + 1, q))
                s.mats.append("cloth")
    _run(s, start, a, b)


@_g("trim")
def ihall_carving(s, a, b, fans):
    """Carved ornament on a room side, as fans of plain leaves: a shell, a crest, sprays along a frieze.

    `fans` are {"at", "z", "y" (the surface, 0 the wall, minus toward the room), "r", "n": leaves, "turn": the middle leaf's degrees from
    upright, "spread": degrees from first to last leaf}."""
    start = len(s.verts)
    for f in fans:
        n, r = f.get("n", 7), f["r"]
        for k in range(n):
            t = math.radians(f.get("turn", 0) + f.get("spread", 150) * (k / (n - 1) - 0.5 if n > 1 else 0))
            c, e = math.sin(t), math.cos(t)
            _leaf(s, (f["at"] + c * r * 0.1, f["z"] + e * r * 0.1), (f["at"] + c * r, f["z"] + e * r), r * min(0.3, 0.5 * math.radians(f.get("spread", 150)) / n + 0.05), f.get("y", 0) - 0.006, r * 0.22, "trim")
    _run(s, start, a, b)


@_g("trim")
def ihall_lustre(s, x, y, top, drop, tiers, urn=0.16, swags=3, tent=0, drops=True, light="~#ffe1a3", glass="#d3dfe2"):
    """A cut-glass chandelier hung at (x, y) from a ceiling at `top`; `drop` is from there to its lowest point.

    `tiers` are [arms, reach, height above the lowest point]: S-curved glass arms with a candle on each. `urn` is the radius of the glass
    body, `swags` the droop pieces of the bead strings between arms, `tent` the number of bead strings from the crown to the widest ring."""
    low, wide = top - drop, max(t[1] for t in tiers)
    crown = low + max(t[2] for t in tiers) + 0.62
    s.rod((x, y, crown), (x, y, top + 0.01), 0.014, "#8d8a80", sides=5)
    s.lathe(x, y, [(0.0001, -0.07), (0.05, -0.05), (0.09, 0.0)], "#8d8a80", sides=10, z=top)
    base = low + min(t[2] for t in tiers)
    h = crown - base
    _turned(s, x, y, [(0.0001, low - base), (0.035, low - base + 0.05), (0.012, low - base + 0.1), (0.06, -0.03), (0.11, 0.0), (0.05, 0.05), (urn * 0.7, 0.13), (urn, h * 0.36),
                      (urn * 0.7, h * 0.5), (0.03, h * 0.58), (0.06, h * 0.66), (0.025, h * 0.76), (0.09, h * 0.9), (0.02, h)], glass, 10, base)

    def gem(px, py, pz, r, tall):
        k = len(s.verts)
        s.verts += [(px, py, pz)] + [(px + r * math.cos(t), py + r * math.sin(t), pz - tall * 0.4) for t in (0, math.pi / 2, math.pi, math.pi * 1.5)] + [(px, py, pz - tall)]
        for i in range(4):
            j = (i + 1) % 4
            s.faces += [(k, k + 1 + i, k + 1 + j), (k + 5, k + 1 + j, k + 1 + i)]
            s.mats += [glass] * 2
    for n, reach, up in tiers:
        z, ends = low + up, []
        for k in range(n):
            t = 2 * math.pi * (k + 0.5) / n
            c, e = math.cos(t), math.sin(t)
            line = [(0.06, 0.02), (0.32, -0.09), (0.62, -0.1), (0.86, -0.01), (1.0, 0.13)]
            pts = [(x + c * reach * u, y + e * reach * u, z + v * reach / 0.6) for u, v in line]
            for p, q in zip(pts, pts[1:]):
                _stick(s, p, q, 0.012, glass)
            px, py, pz = pts[-1]
            ends.append(pts[-1])
            _turned(s, px, py, [(0.012, -0.02), (0.05, 0.0), (0.02, 0.012), (0.024, 0.045)], glass, 7, pz)
            _turned(s, px, py, [(0.013, 0), (0.012, 0.15)], "#f1ead8", 5, pz + 0.04)
            _turned(s, px, py, [(0.004, 0), (0.011, 0.02), (0.001, 0.06)], light, 4, pz + 0.19)
            if drops:
                gem(px, py, pz - 0.03, 0.017, 0.1)
        for p, q in zip(ends, ends[1:] + ends[:1]) if swags else ():
            line = [tuple(p[i] + (q[i] - p[i]) * u - (0.02 + 0.42 * math.dist(p, q) * u * (1 - u) if i == 2 else 0) for i in range(3)) for u in (k / swags for k in range(swags + 1))]
            for u, v in zip(line, line[1:]):
                _stick(s, u, v, 0.008, glass, 3)
    n, reach, up = max(tiers, key=lambda t: t[1])
    for k in range(tent):
        t = 2 * math.pi * k / tent
        line = [(0.08, crown - 0.05), (wide * 0.3, crown - (crown - low - up) * 0.55), (wide * 0.62, low + up + 0.12), (wide * 0.3, low + up - 0.2), (0.03, low + 0.08)]
        for (r0, z0), (r1, z1) in zip(line, line[1:]):
            _stick(s, (x + r0 * math.cos(t), y + r0 * math.sin(t), z0), (x + r1 * math.cos(t), y + r1 * math.sin(t), z1), 0.011, glass, 3)


def _box_wall(s, a, b, steps, z, mat, cap):
    """A paneled front from a to b, its top stepping up: `steps` are [x0, x1, top]."""
    start, x0, x1 = len(s.verts), steps[0][0], steps[-1][1]
    _flat(s, [(x1, z), (x0, z)] + [(x, h) for p, q, h in steps for x in (p, q)], 0, 0.045, mat)
    for p, q, h in steps:
        _raised(s, p + 0.09, z + 0.16, q - 0.09, h - 0.12, 0, mat, 0.016, 0.04)
        s.box(p - 0.02, -0.03, h - 0.006, q + 0.02, 0.075, h + 0.04, cap)
    _run(s, start, a, b)


@_g("trim")
def ihall_court(s, z, boxes=(), bench=None, stand=None, dock=None, picture=None, dark="#2a1c1c", cap="#5d3423", boards="#6b4a37"):
    """The fittings of a court room on a floor at `z`: `boxes` [x0, y0, x1, y1, "E" | "N"] are jury boxes of three tiers rising that way;
    `bench` [x0, y0, x1, y1, platform, top] the judges' platform against the west wall behind a paneled front; `stand` [x0, y0, x1, y1, height]
    a witness stand; `dock` [x, y, side, height] an open iron cage; `picture` [x, y, z, size] a dark panel hung on a wall that faces east."""
    for x0, y0, x1, y1, way in boxes:
        start = len(s.verts)
        long, wide = (x1 - x0, y1 - y0) if way == "E" else (y1 - y0, x1 - x0)
        tier, up = long / 3, 0.17
        tops = [z + 1.0 + up * (k + 1) for k in range(3)]
        rise = [(k * tier, (k + 1) * tier, tops[k]) for k in range(3)]
        fall = [(long - q, long - p, h) for p, q, h in reversed(rise)]
        _box_wall(s, (0, 0), (long, 0), rise, z, dark, cap)
        _box_wall(s, (long, wide), (0, wide), fall, z, dark, cap)
        _box_wall(s, (0, wide - 0.05), (0, 0.05), [(0, wide - 0.1, tops[0] - 0.01)], z, dark, cap)
        _box_wall(s, (long, 0.05), (long, wide - 0.05), [(0, wide - 0.1, tops[2] - 0.01)], z, dark, cap)
        for k in range(3):
            u, h = k * tier, z + up * (k + 1)
            s.box(u + (0.05 if not k else 0), 0.05, z, u + tier - (0.05 if k == 2 else 0), wide - 0.05, h, boards)
            s.box(u + tier - 0.42, 0.06, h + 0.38, u + tier - 0.07, wide - 0.5, h + 0.42, cap)
            s.box(u + tier - 0.4, wide - 0.56, h - 0.01, u + tier - 0.08, wide - 0.52, h + 0.385, dark)
        if way == "E":
            s.verts[start:] = [(x0 + u, y0 + v, w) for u, v, w in s.verts[start:]]
        else:
            s.verts[start:] = [(x1 - v, y0 + u, w) for u, v, w in s.verts[start:]]
    if bench:
        x0, y0, x1, y1, high, top = bench
        s.box(x0 + 0.05, y0 + 0.05, z + 0.004, x1 - 0.05, y1 - 0.05, z + high, boards)
        for a, b in (((x1, y0 + 0.05), (x1, y1 - 0.05)), ((x0, y0), (x1 + 0.0, y0)), ((x1 + 0.0, y1), (x0, y1))):
            start, length = len(s.verts), math.dist(a, b)
            s.box(0, 0, z, length, 0.045, z + top, "trim")
            n = max(1, round(length / 1.6))
            for k in range(n):
                _raised(s, length * k / n + 0.1, z + top * 0.55, length * (k + 1) / n - 0.1, z + top - 0.12, 0, "trim", 0.018, 0.05)
            s.sweep([(-0.01, 0), (0.05, 0), (0.05, 0.04), (-0.01, 0.06)], [(0.02, 0, z + top * 0.47), (length - 0.02, 0, z + top * 0.47)], "trim")
            _run(s, start, a, b)
        s.box(x1 - 0.42, y0 - 0.03, z + top - 0.006, x1 + 0.04, y1 + 0.03, z + top + 0.04, cap)
    if stand:
        x0, y0, x1, y1, high = stand
        s.box(x0 + 0.04, y0 + 0.04, z - 0.01, x1 - 0.04, y1 - 0.04, z + high * 0.35, boards)
        for a, b in (((x1, y0 + 0.05), (x1, y1 - 0.05)), ((x0, y0), (x1, y0)), ((x1, y1), (x0, y1))):
            length = math.dist(a, b)
            _box_wall(s, a, b, [(0, length, z + high - (0.01 if a[0] == b[0] else 0))], z, "trim", cap)
    if dock:
        x, y, side, high = dock
        c = [(x - side / 2, y - side / 2), (x + side / 2, y - side / 2), (x + side / 2, y + side / 2), (x - side / 2, y + side / 2)]
        for (px, py), (qx, qy) in zip(c, c[1:] + c[:1]):
            for h in (0.1, high):
                _stick(s, (px, py, z + h), (qx, qy, z + h), 0.018, IRON)
            for k in range(8):
                u, v = px + (qx - px) * k / 8, py + (qy - py) * k / 8
                _stick(s, (u, v, z), (u, v, z + high), 0.02 if not k else 0.011, IRON, 4 if not k else 3)
    if picture:
        x, y, h, size = picture
        s.box(x, y - size / 2, h - size / 2, x + 0.05, y + size / 2, h + size / 2, dark)
        s.box(x + 0.01, y - size / 2 + 0.1, h - size / 2 + 0.1, x + 0.056, y + size / 2 - 0.1, h + size / 2 - 0.1, "#4a3626")


@_g("trim")
def ihall_glazed_box(s, x0, y0, x1, y1, z0, z1, pane=0.8, foot=0.3, post=0.1):
    """A low glazed lantern on a roof deck: boarded foot, posts about `pane` apart with glass between, a plate on top. Its roof is a part of its own."""
    g = 0.05
    s.box(x0 + g, y0 + g, z0 + 0.02, x1 - g, y1 - g, z1 - 0.02, GLASS)
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        start, length, first = len(s.verts), math.dist(a, b), len(s.faces)
        n = max(1, round(length / pane))
        s.box(0, 0, z0, length, g + 0.01, z0 + foot, "trim")
        s.box(0, 0, z1 - 0.12, length, g + 0.01, z1, "trim")
        for k in range(n + 1):
            u = (length - post) * k / n
            s.box(u, 0.004, z0 + foot - 0.01, u + post, g + 0.01, z1 - 0.11, "trim")
        _bare(s, first, (1, g + 0.01))
        _run(s, start, a, b)


@_g("metal")
def ihall_anchors(s, a, b, at, z, h):
    """S-shaped iron wall anchors on a wall from `a` to `b`, at the distances `at`, their middle at `z`, `h` high."""
    start = len(s.verts)
    curve = [(math.cos(t) * 0.24, 0.26 + math.sin(t) * 0.24) for t in (math.radians(-10 + 40 * k) for k in range(8))]
    line = [(-x, -y) for x, y in curve] + curve[::-1]
    line = curve + [(-x, -y) for x, y in curve[::-1]]
    for u in at:
        for (p, q), (r, v) in zip(line, line[1:]):
            _stick(s, (u + p * h, -0.022, z + q * h), (u + r * h, -0.022, z + v * h), 0.024, IRON)
    _run(s, start, a, b)


@_g("trim")
def ihall_hatches(s, at, y, z, slope, w, l, proud=0.05):
    """Flush hatches on a roof slope that falls to the north by `slope`: middles at x `at`, `y`, on the roof's surface at `z`."""
    d = l / 2 / math.hypot(1, slope)
    for x in at:
        ring = [(x + p * w / 2, y + q * d, z - q * d * slope) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        s.solid([(p, q, r - 0.03) for p, q, r in ring], [(p, q, r + proud) for p, q, r in ring], "trim")
