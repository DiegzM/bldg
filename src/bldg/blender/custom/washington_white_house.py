"""The White House, Washington (washington-white-house): this building's own generators.

A run goes from `a` to `b` (model x, y), or along a `path` of points, with its outside on the right-hand side; heights are the model's own.
Whatever is laid on a surface stands at least 6 mm proud of it; parts that meet tuck inside each other or stop short.
Sizes all come from the components: nothing here is a fact about the building.
"""
import math

from ..generators import generator, molding

B = "washington-white-house"
WHITE, STONE, GLASS, SKY = "#ece8dc", "#a9aaa3", "#1d2328", "~#cfd9de"
DARK, IRON, GILT = "#2b2320", "#23211f", "#c9a040"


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
    base, cap = w * 0.42, w * {"ionic": 0.55, "corinthian": 1.15}.get(order, 0.42)
    _shelf(s, x - w / 2, x + w / 2, y - d, z0 + base, z1 - cap, shaft or mat, y + 0.004)
    _shelf(s, x - w * 0.6, x + w * 0.6, y - d - w * 0.1, z0, z0 + base * 0.55, mat, y + 0.004)
    _shelf(s, x - w * 0.55, x + w * 0.55, y - d - w * 0.05, z0 + base * 0.55, z0 + base, mat, y + 0.004)
    if order == "corinthian":  # a bell with two rows of leaves, corner scrolls and a thin top slab
        _shelf(s, x - w * 0.47, x + w * 0.47, y - d + 0.006, z1 - cap, z1 - cap * 0.13, mat, y + 0.004)
        _shelf(s, x - w * 0.55, x + w * 0.55, y - d - w * 0.04, z1 - cap - 0.02, z1 - cap * 0.94, mat, y + 0.004)
        _shelf(s, x - w * 0.72, x + w * 0.72, y - d - w * 0.2, z1 - cap * 0.13, z1, mat, y + 0.004)
        for n, lo, hi, out in ((3, 0.93, 0.56, 0.12), (4, 0.6, 0.27, 0.17)):
            for k in range(n):
                u, h, f = x + w * 0.94 * ((k + 0.5) / n - 0.5), w * 0.47 / n * 0.92, y - d + 0.006
                q = len(s.verts)
                s.verts += [(u - h, f, z1 - cap * lo), (u + h, f, z1 - cap * lo), (u + h * 0.8, f - w * out, z1 - cap * hi), (u - h * 0.8, f - w * out, z1 - cap * hi), (u, f, z1 - cap * hi)]
                s.faces += [(q, q + 1, q + 2, q + 3), (q + 3, q + 2, q + 4)]
                s.mats += [mat] * 2
        for e in (-1, 1):
            s.rod((x + e * w * 0.56, y - d - w * 0.16, z1 - cap * 0.23), (x + e * w * 0.56, y, z1 - cap * 0.23), w * 0.1, mat, sides=6)
    else:
        _shelf(s, x - w * 0.54, x + w * 0.54, y - d - w * 0.04, z1 - cap, z1 - cap * 0.45, mat, y + 0.004)
        _shelf(s, x - w * 0.62, x + w * 0.62, y - d - w * 0.12, z1 - cap * 0.45, z1, mat, y + 0.004)
    if order == "ionic":  # the scrolls, as short round bars across the front
        for e in (-1, 1):
            s.rod((x + e * w * 0.52, y - d - w * 0.15, z1 - cap * 0.6), (x + e * w * 0.52, y, z1 - cap * 0.6), w * 0.15, mat, sides=10)
    for k in range(flutes):  # raised fillets read as fluting and cost one box each
        u = x - w / 2 + w * (k + 0.5) / flutes
        _shelf(s, u - w / flutes * 0.22, u + w / flutes * 0.22, y - d - 0.012, z0 + base + 0.06, z1 - cap - 0.06, mat, y - d + 0.004, False)


# ---------------------------------------------------------------- shared with other classical houses


@_g("wall")
def wh_wall(s, a, b, z0, z1, t, openings=(), inside=None, reveal=None, top=None):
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
def wh_door(s, a, b, at, w, sill, head, deep=0.2, frame=0.1, leaves=2, transom=0, fan=False, open=0, panels=(0.22, 0.45, 0.33), leaf=None, t=0.05):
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
def wh_doorcase(s, a, b, at, w, z0, h, out=0.22, pilaster=0.3, entab=0.5, pediment=0.7, order="doric", steps=(), step_tone="#8f8d86", arch=False, broken=0, swan=False, cone=0):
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
def wh_hip(s, ring, eave, top, inner, over=0.3, thick=0.12, low=None):
    """A hipped roof: `ring` [x0, y0, x1, y1] at the eaves, `inner` the same at the top (a ridge line or a small deck).
    `low` sets the height of the overhanging edge (default: the slope runs on)."""
    (x0, y0, x1, y1), (p0, q0, p1, q1) = ring, inner
    edge = [(x0 - over, y0 - over), (x1 + over, y0 - over), (x1 + over, y1 + over), (x0 - over, y1 + over)]
    if low is None:
        low = eave - over * (top - eave) / (q0 - y0)
    s.solid([(x, y, low) for x, y in edge], [(x, y, top + thick) for x, y in ((p0, q0), (p1, q0), (p1, q1), (p0, q1))], "roof")


@_g("wall")
def wh_chimneys(s, stacks, z0, z1, links=(), base=None, cap=0.28, stone=STONE, lip=0.09):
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
        for g, p, q in ((lip * 0.45, 1.0, 0.66), (lip, 0.66, 0.3)):
            s.box(x0 - g, y0 - g, z1 - cap * p, x1 + g, y1 + g, z1 - cap * q, "wall")
        s.solid([(x, y, z1 - cap * 0.3) for x, y in ((x0 - lip * 0.78, y0 - lip * 0.78), (x1 + lip * 0.78, y0 - lip * 0.78), (x1 + lip * 0.78, y1 + lip * 0.78), (x0 - lip * 0.78, y1 + lip * 0.78))],
                [(x, y, z1) for x, y in ((x0 + 0.05, y0 + 0.05), (x1 - 0.05, y0 + 0.05), (x1 - 0.05, y1 - 0.05), (x0 + 0.05, y1 - 0.05))], stone)
        s.box(x0 + 0.16, y0 + 0.16, z1 - 0.02, x1 - 0.16, y1 - 0.16, z1 + 0.008, "#171513")
    for (x0, _, x1, y1), (_, v0, _, _), g in zip(stacks, stacks[1:], links):
        mid, run, start, t = (x0 + x1) / 2, v0 - y1, len(s.verts), g["t"] / 2
        o = {"at": 0.02 + run / 2, "w": g["w"], "sill": g["sill"], "head": g["spring"] + g["w"] / 2, "top": "round"}
        _sheet(s, [(0, z0), (run + 0.04, z1 - cap * 0.5), (0, z1 - cap * 0.5)], [o], -t, t, "wall")
        s.box(0, -t - 0.05, z1 - cap * 0.5, run + 0.04, t + 0.05, z1 - cap * 0.2, stone)
        _run(s, start, (mid, y1 - 0.02), (mid, v0 + 0.02))


@_g("wood")
def wh_stair(s, flights, landings=(), rail_h=0.85, tread=0.04, rail=None, soffit=0.18, white=WHITE):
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
def wh_guard(s, runs, height=0.9, step=0.13, rail=None, wood="trim"):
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
def wh_paneling(s, a, b, z0, z1, openings=(), bays=(), dado=0.9, entab=0.6, pilaster=None, order="doric", rail=2.9, teeth=0.16, thick=0.04, crown=0.25, flutes=0, casing=0.14, panels=None):
    """A paneled room side from `a` to `b`, seen from the right of that line: base, dado, raised panels, pilasters, entablature.

    `bays` are the distances where the wall divides: a pilaster (`pilaster` [width, out], or none) stands on each. Between two of
    them come a dado panel, a tall panel and one above `rail`; an `openings` entry (as in `wh_wall`) in a bay leaves room for itself;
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
def wh_cove(s, x0, y0, x1, y1, z, flat, reach, steps=7, border=0.12):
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
def wh_fireplace(s, a, b, at, z0, w, h, wide, tall, out=0.16, marble="#b9b4ab", over=None):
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


@_g("trim")
def wh_lustre(s, x, y, top, drop, tiers, urn=0.16, swags=3, tent=0, drops=True, light="~#ffe1a3", glass="#d3dfe2"):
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
                _stick(s, p, q, 0.012, glass, 3)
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


@_g("cloth")
def wh_shades(s, a, b, openings, drop=1.05, deep=0.1, folds=9):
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


@_g("metal")
def wh_pipes(s, a, b, at, z0, z1, radius=0.055, step=1.5, head=True):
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
def wh_rosette(s, x, y, z, r, petals=36):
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


# ---------------------------------------------------------------- runs along straight lines and bows

def _ends(a, b, path):
    return [tuple(p[:2]) for p in (path or (a, b))]


def _frame(path):
    """Distances along a path, and at each of its points the outward normal, widened so that corners are mitered."""
    at, normals = [0.0], []
    for p, q in zip(path, path[1:]):
        at.append(at[-1] + math.dist(p, q))
    dirs = [((q[0] - p[0]) / math.dist(p, q), (q[1] - p[1]) / math.dist(p, q)) for p, q in zip(path, path[1:])]
    for i in range(len(path)):
        u, v = dirs[max(0, i - 1)], dirs[min(len(dirs) - 1, i)]
        n = (-(u[1] + v[1]), u[0] + v[0])
        size = (n[0] ** 2 + n[1] ** 2) / 2 or 1
        half = 1 + u[0] * v[0] + u[1] * v[1]
        normals.append((n[0] / half, n[1] / half) if size and half > 0.05 else (-v[1], v[0]))
    return at, normals, dirs


def _lay(s, start, path):
    """Bend what was drawn since `start` (x along, y into the building) onto a path."""
    if len(path) == 2:
        return _run(s, start, *path)
    at, normals, dirs = _frame(path)
    out = []
    for x, y, z in s.verts[start:]:
        i = 0
        while i < len(at) - 2 and x > at[i + 1] + 1e-9:
            i += 1
        t = (x - at[i]) / (at[i + 1] - at[i])
        (px, py), (qx, qy), (mx, my), (nx, ny) = path[i], path[i + 1], normals[i], normals[i + 1]
        out.append((px + (qx - px) * t + y * (mx + (nx - mx) * t), py + (qy - py) * t + y * (my + (ny - my) * t), z))
    s.verts[start:] = out


def _spot(path, d):
    """The point at distance d along a path, and the direction there (a chord, so a flat window sits square in a bow)."""
    at, _, dirs = _frame(path)

    def point(v):
        i = 0
        while i < len(at) - 2 and v > at[i + 1]:
            i += 1
        t = v - at[i]
        return path[i][0] + dirs[i][0] * t, path[i][1] + dirs[i][1] * t
    if len(path) == 2:
        return point(d), dirs[0]
    p, q = point(d - 0.3), point(d + 0.3)
    n = math.dist(p, q)
    return point(d), ((q[0] - p[0]) / n, (q[1] - p[1]) / n)


def _put(s, start, path, d):
    """Move what was drawn since `start` round x = 0 to the distance d along a path."""
    (px, py), (c, n) = _spot(path, d)
    s.verts[start:] = [(px + x * c - y * n, py + x * n + y * c, z) for x, y, z in s.verts[start:]]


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


# ---------------------------------------------------------------- walls

@_g("wall")
def wh_wall(s, z0, z1, t, a=None, b=None, path=None, openings=(), inside=None, reveal=None, top=None, back=True):
    """A wall from `a` to `b` or along a `path` of points (a bow), z0 to z1, `t` thick, with real openings.

    Openings: {"at", "w", "sill", "head", "top": flat | round | seg | full, "rise"}; in a bow they are flat-headed. `inside` is the tone of the
    room side, `reveal` that of the openings' edges. `top` lists [x, z] left to right for a gable or a broken wall top (straight walls only).
    `back` false leaves out the room side, for a wall that nobody can see from behind.
    """
    path, start = _ends(a, b, path), len(s.verts)
    length = _frame(path)[0][-1]
    if len(path) == 2:
        edge = [tuple(p) for p in reversed(top)] if top else [(length, z1), (0, z1)]
        first = len(s.faces)
        _sheet(s, [(0, z0)] + edge, openings, 0, t, "wall", inside, reveal)
        if not back:
            _bare(s, first, (1, t))
    else:
        xs = sorted({round(v, 5) for v in _frame(path)[0]} | {round(o["at"] + e * o["w"] / 2, 5) for o in openings for e in (-1, 1)})
        zs = sorted({z0, z1} | {min(max(o[k], z0), z1) for o in openings for k in ("sill", "head")})
        xs = [x for i, x in enumerate(xs) if i == 0 or x - xs[i - 1] > 1e-4]

        def hole(i, j):
            if not (0 <= i < len(xs) - 1 and 0 <= j < len(zs) - 1):
                return None
            x, z = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            return any(abs(x - o["at"]) < o["w"] / 2 and o["sill"] < z < o["head"] for o in openings)
        n, m = len(xs) - 1, len(zs) - 1
        for i in range(n):
            x0, x1, j = xs[i], xs[i + 1], 0
            while j < m:
                if hole(i, j):  # the edges of an opening
                    u, v = zs[j], zs[j + 1]
                    for (p, q), quad in (((i - 1, j), [(x0, 0, u), (x0, 0, v), (x0, t, v), (x0, t, u)]), ((i + 1, j), [(x1, 0, u), (x1, 0, v), (x1, t, v), (x1, t, u)]),
                                         ((i, j - 1), [(x0, 0, u), (x1, 0, u), (x1, t, u), (x0, t, u)]), ((i, j + 1), [(x0, 0, v), (x1, 0, v), (x1, t, v), (x0, t, v)])):
                        if hole(p, q) is False:
                            _quads(s, reveal or "wall", quad)
                    j += 1
                    continue
                k = j
                while k < m and not hole(i, k):
                    k += 1
                u, v = zs[j], zs[k]
                _quads(s, "wall", [(x0, 0, u), (x1, 0, u), (x1, 0, v), (x0, 0, v)])
                if back:
                    _quads(s, inside or "wall", [(x1, t, u), (x0, t, u), (x0, t, v), (x1, t, v)])
                j = k
            _quads(s, "wall", *([(x0, 0, v), (x1, 0, v), (x1, t, v), (x0, t, v)] for v, k in ((z0, 0), (z1, m - 1)) if not hole(i, k)))
        for x, i in ((xs[0], 0), (xs[-1], n - 1)) if math.dist(path[0], path[-1]) > 1e-6 else ():
            _quads(s, "wall", *([(x, 0, zs[j]), (x, t, zs[j]), (x, t, zs[j + 1]), (x, 0, zs[j + 1])] for j in range(m) if not hole(i, j)))
    _lay(s, start, path)
    for o in openings if len(path) > 2 else ():
        if o.get("top") == "round":  # the corners over an arch, flat behind the bow's face
            h, z, sag = o["w"] / 2, o["head"], 0.012 + (o["w"] ** 2 / 8 / o["bow"] if o.get("bow") else 0)
            for e in (-1, 1):
                mark = len(s.verts)
                pts = [(e * h * math.cos(math.pi / 2 * k / 7), z - h + h * math.sin(math.pi / 2 * k / 7)) for k in range(8)] + [(e * h, z)]
                _flat(s, pts, sag, t - 0.02, reveal or "wall")
                _put(s, mark, path, o["at"])


@_g("wall")
def wh_rustic(s, z0, z1, course, a=None, b=None, path=None, block=1.2, out=0.03, joint=0.035, openings=(), ends=(0, 0)):
    """Raised blocks laid in courses on a wall's face, with joints between them: a rusticated basement. They stop at the openings
    (as in `wh_wall`; `clear` widens one). `ends` moves the first and last block in from the ends of the run."""
    path, start = _ends(a, b, path), len(s.verts)
    nodes = _frame(path)[0]
    n = max(1, round((z1 - z0) / course))
    h = (z1 - z0) / n
    for k in range(n):
        u, v = z0 + k * h + joint / 2, z0 + (k + 1) * h - joint / 2
        cuts = sorted((o["at"] - o["w"] / 2 - o.get("clear", 0.0), o["at"] + o["w"] / 2 + o.get("clear", 0.0)) for o in openings
                      if o["sill"] - 0.02 < v and o["head"] + o.get("clear", 0.0) + 0.02 > u)
        free, x = [], ends[0]
        for p, q in cuts:
            free.append((x, p))
            x = max(x, q)
        free.append((x, nodes[-1] - ends[1]))
        for p, q in free:
            if q - p < 0.12:
                continue
            m = max(1, round((q - p) / block))
            wide = (q - p) / m
            edges = [p] + [p + wide * (i + (0.5 if k % 2 else 1.0)) for i in range(m if k % 2 else m - 1)] + [q]
            for i, (x0, x1) in enumerate(zip(edges, edges[1:])):
                x0, x1 = x0 + (joint / 2 if i else 0), x1 - (joint / 2 if i < len(edges) - 2 else 0)
                for c0, c1 in zip([x0] + [c for c in nodes if x0 + 0.01 < c < x1 - 0.01], [c for c in nodes if x0 + 0.01 < c < x1 - 0.01] + [x1]):
                    _quads(s, "wall", [(c0, -out, u), (c1, -out, u), (c1, -out, v), (c0, -out, v)], [(c0, -out, v), (c1, -out, v), (c1, 0, v), (c0, 0, v)])
                if x1 == q or x0 == p:  # the corner blocks show their ends
                    e = x1 if x1 == q else x0
                    _quads(s, "wall", [(e, -out, u), (e, 0, u), (e, 0, v), (e, -out, v)])
    _lay(s, start, path)


@_g("trim")
def wh_sashes(s, openings, a=None, b=None, path=None, deep=0.2, frame=0.09, bar=0.03, inside=True, glass=GLASS, sky=SKY):
    """Sliding sash windows, each flat in its opening: frame, meeting rail, glazing bars, glass. Light enough for a house with
    a hundred of them. An opening is that of `wh_wall` with `panes` [across, up]; `deep` sets the frame back; `inside` draws the bars on the room side."""
    path = _ends(a, b, path)
    for o in openings:
        start, kind, (across, up), at = len(s.verts), o.get("top", "flat"), o.get("panes", [3, 4]), o["at"]
        o = {**o, "at": 0.0}
        d = deep + (o["w"] ** 2 / 8 / o["bow"] if o.get("bow") else 0)  # a flat window in a bow sits back by the bow's own depth
        _ring(s, _hole(o, 0.015), _hole(o, -frame), d, d + 0.12, "trim", hide="outer")
        pane, y = _hole(o, -frame + 0.012), d + 0.05
        _pane(s, pane, y, glass)
        if o.get("inside", inside):
            _pane(s, pane, y + 0.02, sky, back=True)
        h, lo, hi = o["w"] / 2 - frame, o["sill"] + frame, o["head"] - frame
        spring = hi - h if kind == "round" else hi - o.get("rise", 0) if kind == "seg" else hi
        bars = [(-h + 2 * h * i / across - bar / 2, lo, -h + 2 * h * i / across + bar / 2, spring, 0.02) for i in range(1, across)]
        for j in range(1, up):
            z, half = lo + (spring - lo) * j / up, 0.03 if j == o.get("meet", up // 2) else bar / 2
            bars.append((-h, z - half, h, z + half, 0.034 if half == 0.03 else 0.024))
        if kind == "round":
            bars.append((-h, spring - bar / 2, h, spring + bar / 2, 0.024))
        for x0, u, x1, v, out in bars:
            _quads(s, "trim", [(x0, y - out, u), (x1, y - out, u), (x1, y - out, v), (x0, y - out, v)])
            if o.get("inside", inside):
                _quads(s, "trim", [(x1, y + 0.02 + out, u), (x0, y + 0.02 + out, u), (x0, y + 0.02 + out, v), (x1, y + 0.02 + out, v)])
        if kind == "round":
            many = o.get("fan", across + 1)
            for t in (math.pi * k / many for k in range(1, many)):
                _bar(s, (h * 0.3 * math.cos(t), spring + h * 0.3 * math.sin(t)), (h * math.cos(t), spring + h * math.sin(t)), bar, y - 0.02, y + 0.04)
            _ring(s, _half(0, spring, h * 0.34), _half(0, spring, h * 0.28), y - 0.024, y + 0.044, "trim", closed=False)
        _put(s, start, path, at)


@_g("trim")
def wh_heads(s, openings, a=None, b=None, path=None, frame=0.2, proud=0.06, frieze=0.0, shelf=0.0, out=0.3, rise=0.5, consoles=0.0, ledge=0.0, keys=0.0, blocks=0):
    """Stone frames round windows and doors: an architrave `frame` wide; over it a `frieze` and a `shelf` (its height; `out` its reach) on scrolled
    `consoles` (their height), with the pediment named by the opening's `hood`: "tri", "arc", "shelf" or "none"; a `ledge` (the height of its sill) on brackets.
    `keys` draws a wedge-shaped flat arch of that height instead of a frame, with `blocks` raised stones up each jamb. An opening may set any of these for itself; `foot` true: no sill, stands on the floor."""
    path, base = _ends(a, b, path), dict(frame=frame, proud=proud, frieze=frieze, shelf=shelf, out=out, rise=rise, consoles=consoles, ledge=ledge, keys=keys, blocks=blocks)
    for o in openings:
        start, q = len(s.verts), {**base, **{k: o[k] for k in base if k in o}}
        at, o, w = o["at"], {**o, "at": 0.0}, o["w"] / 2
        f, p, z = q["frame"], q["proud"], o["head"]
        if q["keys"]:
            n = 5
            for k in range(n):
                x0, x1, lean = -w * 1.0 + 2 * w * k / n, -w + 2 * w * (k + 1) / n, 0.22
                g = 0.012
                quad = [(x0 + g, z), (x1 - g, z), (x1 - g + lean * (k + 1 - n / 2) / n * 2 * q["keys"], z + q["keys"]), (x0 + g + lean * (k - n / 2) / n * 2 * q["keys"], z + q["keys"])]
                first = len(s.faces)
                _flat(s, quad, -p - (0.03 if k == n // 2 else 0), 0.0, "trim")
                _bare(s, first, (1, 0.0))
            for k in range(q["blocks"]):
                u = o["sill"] + (z - o["sill"]) * (2 * k + 0.5) / (2 * q["blocks"])
                for e in (-1, 1):
                    x0, x1 = sorted((e * w, e * (w + 0.42)))
                    _shelf(s, x0, x1, -p, u, u + (z - o["sill"]) / (2 * q["blocks"]), "trim")
        elif f:
            on = bool(o.get("foot"))
            outer, inner = (_footed(o, f, o["sill"]), _footed(o, -0.012, o["sill"])) if on else (_hole(o, f), _hole(o, -0.012))
            _ring(s, outer, inner, -p, 0.01, "trim", closed=not on, hide="back")
            mid = (_footed(o, f, o["sill"]), _footed(o, f * 0.62, o["sill"])) if on else (_hole(o, f), _hole(o, f * 0.62))
            _ring(s, *mid, -p - 0.025, -p + 0.005, "trim", closed=not on, hide="back")
            z += f
        hood = o.get("hood", "none")
        if hood != "none":
            half, r = w + f * 1.15 + (q["consoles"] and 0.16), q["out"]
            if q["frieze"]:
                _shelf(s, -w - f * 0.9, w + f * 0.9, -p * 0.8, z, z + q["frieze"], "trim", under=False)
                z += q["frieze"]
            if q["consoles"]:
                for e in (-1, 1):
                    x, c, first = e * (half - 0.1), q["consoles"], len(s.faces)
                    s.solid([(x - 0.085, y, v) for y, v in ((0, z - c), (-0.35 * r, z - c), (-0.5 * r, z - c * 0.8), (-0.3 * r, z - c * 0.5), (-0.8 * r, z - c * 0.16), (-0.8 * r, z), (0, z))],
                            [(x + 0.085, y, v) for y, v in ((0, z - c), (-0.35 * r, z - c), (-0.5 * r, z - c * 0.8), (-0.3 * r, z - c * 0.5), (-0.8 * r, z - c * 0.16), (-0.8 * r, z), (0, z))], "trim")
                    _bare(s, first, (1, 0), (2, z))
            h, x = q["shelf"], half + 0.06
            slope = [(0.0, 0.0), (0.4 * r, 0.0), (0.55 * r, 0.3 * h), (0.9 * r, 0.36 * h), (0.92 * r, 0.7 * h), (r, h), (0.0, h)]
            s.sweep(slope, [(-x, 0, z), (x, 0, z)], "trim")
            z += h
            if hood == "tri":
                first = len(s.faces)
                _flat(s, [(-x, z - 0.004), (x, z - 0.004), (0, z + q["rise"] - h * 0.5)], -p, 0.0, "trim")
                _bare(s, first, (1, 0.0))
                bar = [(0.0, -0.75 * h), (0.5 * r, -0.75 * h), (0.86 * r, -0.35 * h), (0.9 * r, -0.08 * h), (r, 0.0), (0.0, 0.0)]
                s.sweep(bar, [(-x - r * 0.6, 0, z + 0.3 * h), (0, 0, z + q["rise"] + 0.3 * h), (x + r * 0.6, 0, z + 0.3 * h)], "trim")
            elif hood == "arc":
                u, m = x + r * 0.5, q["rise"]
                big = (u * u + m * m) / (2 * m)
                t = math.asin(min(1.0, u / big))
                pts = [(big * math.sin(-t + 2 * t * k / 10), z + m - big + big * math.cos(-t + 2 * t * k / 10)) for k in range(11)]
                first = len(s.faces)
                _flat(s, [(c, max(z - 0.004, v - 0.5 * h)) for c, v in pts[1:-1]], -p, 0.0, "trim")
                _bare(s, first, (1, 0.0))
                bar = [(0.0, -0.75 * h), (0.5 * r, -0.75 * h), (0.86 * r, -0.35 * h), (0.9 * r, -0.08 * h), (r, 0.0), (0.0, 0.0)]
                s.sweep(bar, [(c, 0, v + 0.3 * h) for c, v in pts], "trim")
        if q["ledge"] and not o.get("foot"):
            v = o["sill"] - (0 if q["keys"] else f)
            f = 0.42 if q["blocks"] else f
            _shelf(s, -w - f - 0.08, w + f + 0.08, -max(0.14, p + 0.07), v - q["ledge"], v - 0.004, "trim")
            for e in (-1, 1) if q["consoles"] else ():
                _shelf(s, e * (w + f * 0.5) - 0.08, e * (w + f * 0.5) + 0.08, -max(0.1, p + 0.03), v - q["ledge"] - 0.2, v - q["ledge"] - 0.004, "trim")
        _put(s, start, path, at)


@_g("wall")
def wh_infill(s, openings, a=None, b=None, path=None, deep=0.12, t=0.2):
    """Openings of a wall that are blind: a panel in each, `deep` back from the wall's face and `t` thick."""
    path = _ends(a, b, path)
    for o in openings:
        start = len(s.verts)
        _flat(s, _hole({**o, "at": 0.0}, 0.02), deep, deep + t, "wall")
        _put(s, start, path, o["at"])


@_g("wall")
def wh_soot(s, openings, a=None, b=None, path=None, tone="#4a443d", char="#1c1916", tall=1.8, proud=0.012):
    """What a fire left on a wall: tongues of soot above its empty openings, and charred stubs of frames in them."""
    path = _ends(a, b, path)
    for i, o in enumerate(openings):
        start, w, z = len(s.verts), o["w"] / 2, o["head"]
        hood = o.get("hood", "none") != "none"
        foot, half, p0 = (z + 0.95, w * 1.45, proud) if hood else (z - 0.02, w * 1.02, 0.115)  # over the hood, or across the frame
        top = min(z + (2.45 if hood else 0.76), z + tall * (1.45 if hood else 1.0))
        for g, up, mat, k in ((0.62, 1.0, "#8f8573", 0), (0.4, 0.82, tone, 1), (0.14, 0.62, char, 2)):
            h, lean = (top - foot) * up * (0.86 + 0.14 * ((i * 7) % 5) / 4), 0.14 * ((i * 3) % 3 - 1)
            ring = [(-half, foot), (half, foot)]
            for j in range(11):  # a plume that spreads and frays upward
                u = 1 - j / 5
                fray = 0.84 + 0.16 * math.sin(j * 2.4 + i * 1.7)
                ring.append((u * (half + g * 0.9) + lean * (1 - abs(u)), foot + h * (0.3 + 0.7 * (1 - abs(u) ** 2.2)) * fray))
            _pane(s, ring, -p0 - 0.008 * k, mat)
            if not hood:  # down the sides of the frame
                for e in (-1, 1):
                    side = [(e * w, foot + 0.01), (e * w, z - 1.1 * up), (e * (w + g * 0.4), z - 0.8 * up), (e * (w + g * 0.9), foot + 0.01)]
                    _pane(s, side if e < 0 else side[::-1], -p0 - 0.008 * k, mat)
        s.box(-w + 0.006, 0.2, o["sill"] + 0.008, -w + 0.09, 0.34, o["sill"] + (o["head"] - o["sill"]) * (0.3 + 0.12 * (i % 4)), char)
        s.box(w - 0.09, 0.2, o["sill"] + 0.008, w - 0.006, 0.34, o["sill"] + (o["head"] - o["sill"]) * (0.5 - 0.1 * (i % 3)), char)
        _put(s, start, path, o["at"])


# ---------------------------------------------------------------- order

def _ionic(s, x, y, r, z0, z1, sides=16, square=False, swag=False):
    """An unfluted Ionic column with a molded base, a swelling shaft and a capital with corner scrolls."""
    foot, cap = r * 1.05, r * 1.15
    s.box(x - r * 1.42, y - r * 1.42, z0, x + r * 1.42, y + r * 1.42, z0 + foot * 0.36, "trim")
    _turned(s, x, y, [(r * 1.38, 0), (r * 1.42, foot * 0.14), (r * 1.34, foot * 0.28), (r * 1.12, foot * 0.36), (r * 1.2, foot * 0.5), (r * 1.1, foot * 0.6), (r, foot * 0.72)], "trim", sides, z0 + foot * 0.36)
    lo, hi = z0 + foot, z1 - cap
    _turned(s, x, y, [(r, 0), (r * 0.99, (hi - lo) * 0.35), (r * 0.85, hi - lo + 0.01)], "trim", sides, lo)
    _turned(s, x, y, [(r * 0.85, 0), (r * 0.95, cap * 0.08), (r * 0.86, cap * 0.2), (r * 0.88, cap * 0.45), (r * 1.1, cap * 0.72)], "trim", sides, hi)
    for dx, dy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        c = (x + dx * r * 0.86, y + dy * r * 0.86, hi + cap * 0.52)
        v = r * 0.17
        s.rod((c[0] - dy * v, c[1] + dx * v, c[2]), (c[0] + dy * v, c[1] - dx * v, c[2]), r * 0.33, "trim", sides=10)
    s.box(x - r * 1.14, y - r * 1.14, hi + cap * 0.72, x + r * 1.14, y + r * 1.14, z1, "trim")


@_g("trim")
def wh_columns(s, at, z0, z1, radius, order="ionic", plinth=0, sides=16, stand=None, turn=None):
    """Free columns at each [x, y] of `at`, from z0 to z1: "ionic" (smooth, corner scrolls) or "tuscan" (plain). `plinth` lifts them on square blocks;
    `stand` [half width, z] draws a molded pedestal from that height up to z0. `turn` [x, y] faces every column to that point (a round portico)."""
    r = radius
    for x, y in at:
        mark = len(s.verts)
        if stand:
            g, b = stand
            s.box(x - g, y - g, b, x + g, y + g, z0 - 0.1, "trim")
            s.box(x - g - 0.04, y - g - 0.04, z0 - 0.1, x + g + 0.04, y + g + 0.04, z0, "trim")
        if plinth:
            s.box(x - r * 1.55, y - r * 1.55, z0, x + r * 1.55, y + r * 1.55, z0 + plinth, "trim")
        z = z0 + plinth
        if order == "ionic":
            _ionic(s, x, y, r, z, z1, sides)
            if turn:
                d = math.dist((x, y), turn)
                c, n = (y - turn[1]) / d, -(x - turn[0]) / d
                s.verts[mark:] = [(x + (p - x) * c - (q - y) * n, y + (p - x) * n + (q - y) * c, v) for p, q, v in s.verts[mark:]]
            continue
        s.box(x - r * 1.35, y - r * 1.35, z, x + r * 1.35, y + r * 1.35, z + r * 0.4, "trim")
        _turned(s, x, y, [(r * 1.3, 0), (r * 1.3, r * 0.25), (r, r * 0.42), (r * 0.98, (z1 - z) * 0.4), (r * 0.84, z1 - z - r * 1.6), (r * 0.94, z1 - z - r * 1.5), (r * 0.84, z1 - z - r * 1.4),
                          (r * 0.84, z1 - z - r * 1.05), (r * 1.15, z1 - z - r * 0.8)], "trim", sides, z + r * 0.4)
        s.box(x - r * 1.22, y - r * 1.22, z1 - r * 0.42, x + r * 1.22, y + r * 1.22, z1, "trim")


@_g("trim")
def wh_pilasters(s, at, width, z0, z1, out, a=None, b=None, path=None, order="ionic", swag=True, pedestal=None):
    """Pilasters on a wall at the distances `at`: molded base, shaft, and a capital with corner scrolls and a hanging garland (`swag`).
    `pedestal` [width, out, z] carries each from that height up to z0."""
    path, w = _ends(a, b, path), width
    foot, cap = w * 0.5, w * (0.62 if order == "ionic" else 0.4)
    for d in at:
        start = len(s.verts)
        if pedestal:
            g, o, v = pedestal[0] / 2, pedestal[1], pedestal[2]
            _shelf(s, -g, g, -o, v, z0 - 0.09, "trim", under=False)
            _shelf(s, -g - 0.035, g + 0.035, -o - 0.035, z0 - 0.09, z0, "trim")
        _shelf(s, -w * 0.66, w * 0.66, -out - w * 0.16, z0, z0 + foot * 0.36, "trim")
        _shelf(s, -w * 0.61, w * 0.61, -out - w * 0.11, z0 + foot * 0.36, z0 + foot * 0.68, "trim")
        _shelf(s, -w * 0.55, w * 0.55, -out - w * 0.05, z0 + foot * 0.68, z0 + foot, "trim")
        _shelf(s, -w * 0.5, w * 0.5, -out, z0 + foot, z1 - cap, "trim", under=False)
        _shelf(s, -w * 0.54, w * 0.54, -out - w * 0.04, z1 - cap, z1 - cap * 0.86, "trim")
        _shelf(s, -w * 0.5, w * 0.5, -out - w * 0.01, z1 - cap * 0.86, z1 - cap * 0.26, "trim", under=False)
        _shelf(s, -w * 0.64, w * 0.64, -out - w * 0.16, z1 - cap * 0.26, z1, "trim")
        if order == "ionic":
            for e in (-1, 1):
                x, z = e * w * 0.5, z1 - cap * 0.48
                s.rod((x - e * w * 0.08, -out - w * 0.13, z), (x + e * w * 0.1, -out + w * 0.02, z), w * 0.17, "trim", sides=10)
        if swag:
            z, r = z1 - cap * 0.62, w * 0.34
            low = [(r * math.cos(math.pi * k / 6), z - r * 0.85 * math.sin(math.pi * k / 6)) for k in range(7)]
            up = [(r * 0.8 * math.cos(math.pi * k / 6), z - r * 0.35 * math.sin(math.pi * k / 6)) for k in range(7)]
            _flat(s, low + up[::-1], -out - w * 0.09, -out + 0.004, "trim")
        _put(s, start, path, d)


@_g("trim")
def wh_entablature(s, z, height, depth, a=None, b=None, path=None, closed=False, back=0, teeth=0, blocks=0, parts="full", ends=(0, 0)):
    """An entablature or a cornice along a run or a path, projecting to its right: `parts` is "full" (architrave, frieze, cornice), "cornice" or "band" (a plain course).
    `teeth` spaces dentils, `blocks` modillions. `back` carries it that far behind the line, over free columns."""
    path = _ends(a, b, path)
    if parts == "full":
        profile = molding(("fascia", 0.13, 0.1), ("fascia", 0.13, 0.15), ("cyma reversa", 0.05, 0.28), ("fascia", 0.27, 0.1), ("cyma reversa", 0.05, 0.22), ("fascia", 0.11, 0.24),
                          ("fascia", 0.12, 0.86), ("cavetto", 0.03, 0.9), ("cyma recta", 0.11, 1.0), depth=depth, height=height)
        t0, t1, m0, m1 = 0.63, 0.735, 0.655, 0.738
    elif parts == "cove":  # a hollow quarter curve
        profile = [(0, 0), *((depth * (1 - math.cos(math.pi / 2 * k / 5)), height * math.sin(math.pi / 2 * k / 5)) for k in range(6)), (0, height)]
        profile = profile[:1] + profile[2:]
        teeth = blocks = t0 = t1 = m0 = m1 = 0
    elif parts == "cornice":
        profile = molding(("cyma reversa", 0.12, 0.2), ("fascia", 0.32, 0.24), ("fascia", 0.26, 0.86), ("cavetto", 0.06, 0.9), ("cyma recta", 0.24, 1.0), depth=depth, height=height)
        t0, t1, m0, m1 = 0.14, 0.42, 0.18, 0.436
    else:
        profile, teeth, blocks = [(0, 0), (depth, 0), (depth, height * 0.8), (depth * 0.4, height), (0, height)], 0, 0
        t0 = t1 = m0 = m1 = 0
    profile[0], profile[-1] = (-back - 0.012, 0.0), (-back - 0.012, height)
    s.sweep(profile, [(*p, z) for p in path], "trim", closed=closed)
    loop = path + path[:1] if closed else path
    if len(loop) > 5 and not closed:
        lines = [loop]
    else:
        lines = [[p, q] for p, q in zip(loop, loop[1:])]
    for line in lines:
        length = _frame(line)[0][-1]
        for step, v0, v1, y0, wide in ((teeth, t0, t1, 0.5, 0.56), (blocks, m0, m1, 0.76, 0.4)):
            n = int((length - 0.02) / step) if step else 0
            for k in range(n):
                start, first = len(s.verts), len(s.faces)
                s.box(-step * wide / 2, -depth * y0, z + height * v0, step * wide / 2, -depth * 0.1, z + height * v1, "trim")
                _bare(s, first, (1, -depth * 0.1), (2, z + height * v1))
                _put(s, start, line, length / 2 + (k - (n - 1) / 2) * step)


@_g("trim")
def wh_balustrade(s, z, height, a=None, b=None, path=None, posts=(), post=0.6, solid=(), step=0.3, radius=0.07, thick=0.3, sides=4, open=True):
    """A stone parapet: plinth, balusters, rail, square `posts` at the distances listed. `solid` [from, to] stretches are closed panels;
    `open` false closes it all."""
    path, start = _ends(a, b, path), len(s.verts)
    nodes = _frame(path)[0]
    length, t = nodes[-1], thick / 2
    for x0, x1 in zip(nodes, nodes[1:]):
        s.box(x0, -t, z, x1, t, z + 0.16 * height, "trim")
        s.box(x0, -t * 1.12, z + 0.84 * height, x1, t * 1.12, z + height, "trim")
        if not open:
            s.box(x0, -t * 0.7, z + 0.15 * height, x1, t * 0.7, z + 0.85 * height, "trim")
    for x0, x1 in solid:
        s.box(x0, -t * 0.7, z + 0.15 * height, x1, t * 0.7, z + 0.85 * height, "trim")
    _lay(s, start, path)
    inner = [d for d in posts]
    stops = sorted({0.0, length, *posts})
    r = radius
    for p, q in zip(stops, stops[1:]) if open else ():
        lo, hi = p + (post / 2 if p in inner else 0), q - (post / 2 if q in inner else 0)
        n = max(0, round((hi - lo) / step))
        for k in range(n):
            x = lo + (hi - lo) * (k + 0.5) / n
            if any(u < x < v for u, v in solid):
                continue
            mark = len(s.verts)
            h = 0.7 * height
            _turned(s, 0, 0, [(r * 0.7, 0), (r * 1.25, 0.28 * h), (r * 0.5, 0.72 * h), (r * 0.8, h)], "trim", sides, z + 0.15 * height)
            _put(s, mark, path, x)
    for d in posts:
        mark = len(s.verts)
        s.box(-post / 2, -t * 1.25, z - 0.008, post / 2, t * 1.25, z + height + 0.008, "trim")
        s.box(-post / 2 - 0.05, -t * 1.25 - 0.05, z + height + 0.008, post / 2 + 0.05, t * 1.25 + 0.05, z + height * 1.1, "trim")
        _put(s, mark, path, d)


@_g("trim", "roof")
def wh_pediment(s, a, b, z, depth, rise, cornice=0.5, out=0.6, roof="#7d807f", sunk=0.35, blocks=0, thick=0.1):
    """A gable over a portico: the front runs from `a` to `b` (outside on the right) and the roof goes back `depth`. A sunk
    tympanum, raking cornices, two plain slopes."""
    start, w = len(s.verts), math.dist(a, b)
    h, m, k = cornice, w / 2, rise / (w / 2 + out)
    top = z + rise
    first = len(s.faces)
    _flat(s, [(0.0, z - 0.01), (w, z - 0.01), (m, z + (m) * k)], sunk, sunk + 0.25, "trim")
    bar = [(-sunk - 0.05, -h * 1.0), (0.12 * out, -h), (0.3 * out, -0.62 * h), (0.84 * out, -0.55 * h), (0.86 * out, -0.25 * h), (out, 0.0), (-sunk - 0.05, 0.0)]
    s.sweep(bar, [(-out, 0, z + 0.02), (m, 0, top), (w + out, 0, z + 0.02)], "trim")
    if blocks:
        teeth = blocks * 0.8
        n = int(math.hypot(m, rise) / blocks)
        for g in (-1, 1):
            for i in range(1, n):
                x, zz = m + g * (m + out) * i / n, top - rise * i / n
                s.box(x - teeth * 0.26, -out * 0.62, zz - h * 0.88, x + teeth * 0.26, -out * 0.2, zz - h * 0.58, "trim")
    for g in (-1, 1):
        q = [(m, sunk - 0.02), (m + g * (m + out * 0.96), sunk - 0.02), (m + g * (m + out * 0.96), depth), (m, depth)]
        low = [(x, y, top - abs(x - m) * k - 0.02) for x, y in q]
        s.solid([(x, y, v - thick) for x, y, v in low], low, roof)
    _run(s, start, a, b)


@_g("wall")
def wh_slab(s, outline, z0, z1, top=None, edge=None):
    """A flat slab over an outline of [x, y] points: a floor, a ceiling, a terrace, a portico's flat roof. `top` is the tone of its upper face, `edge` of its sides."""
    first = len(s.faces)
    s.solid([(*p, z0) for p in outline], [(*p, z1) for p in outline], "wall")
    if top:
        s.mats[first + 1] = top
    if edge:
        s.mats[first + 2:] = [edge] * (len(s.mats) - first - 2)


@_g("trim")
def wh_steps(s, a, b, z0, z1, n, go, cheeks=0.0, rail=None, low=None):
    """Straight stone steps down from the line `a` to `b` (they go down to its right), from z1 to z0 in `n` risers of tread `go`.
    `cheeks` is the width of the walls beside them, `rail` the height of an iron rail. `low`: they end at that height on something else, solid down to z0."""
    start, w = len(s.verts), math.dist(a, b)
    rise, run = (z1 - (z0 if low is None else low)) / n, (n - 1) * go
    for k in range(n - 1):
        s.box(0, -(k + 1) * go, z0, w, -k * go + (0.0 if k else 0.02), z1 - (k + 1) * rise, "trim")
    for x0, x1 in ((-cheeks, -0.006), (w + 0.006, w + cheeks)) if cheeks else ():
        s.solid([(x0, 0.01, z0), (x1, 0.01, z0), (x1, -run - 0.3, z0), (x0, -run - 0.3, z0)], [(x0, 0.01, z1 + 0.12), (x1, 0.01, z1 + 0.12), (x1, -run - 0.3, z0 + rise + 0.12), (x0, -run - 0.3, z0 + rise + 0.12)], "trim")
    if rail:
        for x in (0.12, w - 0.12):
            _stick(s, (x, 0, z1 + rail), (x, -run, z1 - (n - 1) * rise + rail), 0.03, IRON, 6)
            for k in range(0, n, 2):
                y = -k * go - go * 0.5
                if -y <= run:
                    _stick(s, (x, y, z1 - (k + 1) * rise), (x, y, z1 + rail + y * rise / go), 0.014, IRON, 4)
    _run(s, start, a, b)


@_g("trim")
def wh_bowstair(s, center, r0, r1, turn0, turn1, z0, z1, n, rail=1.0, solid=False, iron=IRON, under=0.35, sy=1.0):
    """A curved flight round `center` between the radii r0 and r1, rising from the direction `turn0` to `turn1` (degrees from east,
    counter-clockwise) in `n` steps from z0 to z1, with iron rails on both sides. `solid` closes it to the ground. `sy` squeezes the circle north-south."""
    (cx, cy), rise = center, (z1 - z0) / n

    def p(r, k, z):
        t = math.radians(turn0 + (turn1 - turn0) * k / n)
        return cx + r * math.cos(t), cy + r * sy * math.sin(t), z
    for k in range(n):
        top = z0 + (k + 1) * rise
        low = z0 if solid else max(z0, top - rise - under)
        s.solid([p(r0, k, low), p(r1, k, low), p(r1, k + 1, low), p(r0, k + 1, low)], [p(r0, k, top), p(r1, k, top), p(r1, k + 1, top), p(r0, k + 1, top)], "trim")
    for r in (r0 + 0.08, r1 - 0.08) if rail else ():
        for k in range(n):
            u, v = z0 + (k + 1) * rise, z0 + (k + 1) * rise + rail
            _stick(s, p(r, k, v - rise * 0.5), p(r, k + 1, v + rise * 0.5), 0.025, iron, 5)
            _stick(s, p(r, k + 0.5, u - 0.01), p(r, k + 0.5, v), 0.012, iron, 4)


@_g("trim")
def wh_rail(s, z, height, a=None, b=None, path=None, step=0.14, tone=IRON, cross=0.0):
    """A light iron rail along a run or path: two bars and thin uprights; `cross` sets crossed panels of that length instead."""
    path = _ends(a, b, path)
    nodes, start = _frame(path)[0], len(s.verts)
    for x0, x1 in zip(nodes, nodes[1:]):
        for v in (z + 0.08, z + height):
            s.box(x0, -0.018, v - 0.036, x1, 0.018, v, tone)
    _lay(s, start, path)
    n = max(1, round(nodes[-1] / (cross or step)))
    for k in range(n + 1):
        mark = len(s.verts)
        _stick(s, (0, 0, z), (0, 0, z + height - 0.02), 0.016 if cross else 0.01, tone, 4)
        if cross and k < n:
            w = nodes[-1] / n
            _bar(s, (0, z + 0.08), (w, z + height - 0.03), 0.022, -0.01, 0.01, tone)
            _bar(s, (0, z + height - 0.03), (w, z + 0.08), 0.022, -0.012, 0.008, tone)
        _put(s, mark, path, min(k * nodes[-1] / n, nodes[-1]))


@_g("trim")
def wh_palladian(s, a, b, at, z0, spring, light, side, gap, entab, crown, floor, r=0.14):
    """The stonework of a three-part door: four small half columns, an entablature that bends up over the arched middle light, plain feet.
    `light` and `side` are the lights' widths, `gap` the distance from the middle to a side light, `crown` the top of the bent cornice."""
    start, w = len(s.verts), light / 2
    xs = [-(gap + side / 2 + r + 0.08), -(w + r + 0.09), w + r + 0.09, gap + side / 2 + r + 0.08]
    out = xs[3] + r + 0.04
    foot = z0 + 0.95
    for x in xs:
        _shelf(s, x - r - 0.07, x + r + 0.07, -r - 0.08, floor, foot, "trim")
        _ionic(s, x, -0.02, r, foot, spring, 10)
    for x0, x1 in ((-out, -w - 0.02), (w + 0.02, out)):
        _entab(s, x0, x1, spring - 0.012, entab, 0.42, "trim")
    for r0, r1, d in ((w + 0.02, w + 0.2, 0.2), (w + 0.2, crown - spring - 0.16, 0.12), (crown - spring - 0.16, crown - spring, 0.42)):
        lift = spring if d != 0.42 else spring
        _ring(s, _half(0, lift, r1, 12), _half(0, lift, r0, 12), -d, 0.0, "trim", closed=False, hide="back")
    _shelf(s, -gap - side / 2, -w - 2 * r, -0.12, floor, z0 + 0.93, "trim")
    _shelf(s, w + 2 * r, gap + side / 2, -0.12, floor, z0 + 0.93, "trim")
    _put(s, start, [tuple(a), tuple(b)], at)


@_g("trim")
def wh_fanframe(s, a, b, at, w, sill, head, frame, key_top, proud=0.09, inner=0.5):
    """The stone frame of a big half-round window: a ring, a keystone up to `key_top`, a sill on two brackets, and the solid arch inside the fan."""
    start, h, o = len(s.verts), w / 2, {"at": 0.0, "w": w, "sill": sill, "head": head, "top": "round"}
    z = head - h
    for g0, g1, d in ((frame, frame * 0.55, proud + 0.05), (frame * 0.55, 0.0, proud)):
        _ring(s, _footed(o, g0, sill), _footed(o, g1 - 0.012, sill), -d, 0.01, "trim", closed=False, hide="back")
    _ring(s, _footed({**o, "w": w * inner, "head": z + h * inner}, 0.13, sill + 0.05), _footed({**o, "w": w * inner, "head": z + h * inner}, -0.03, sill + 0.05), 0.16, 0.33, "trim", closed=False)
    _flat(s, [(-0.2, head - 0.1), (0.2, head - 0.1), (0.3, key_top), (-0.3, key_top)], -proud - 0.12, 0.0, "trim")
    _shelf(s, -h - frame - 0.08, h + frame + 0.08, -0.26, sill - 0.2, sill - 0.004, "trim")
    for e in (-1, 1):
        _shelf(s, e * (h + frame * 0.5) - 0.2, e * (h + frame * 0.5) + 0.2, -0.2, sill - 0.75, sill - 0.204, "trim")
    _put(s, start, [tuple(a), tuple(b)], at)


@_g("trim")
def wh_doorway(s, a, b, at, w, z0, head, fan, r, top, swag, columns=(1.05, 1.5)):
    """The carved doorway of the north front: moldings and pilasters round the door, a cornice, a leafy arch round the fanlight and a garland above.
    `head` is the door's, `fan` the height where the fanlight (radius `r`) springs, `top` that of the arch, `swag` that of the garland."""
    start = len(s.verts)
    o = {"at": 0.0, "w": w, "sill": z0, "head": head}
    _ring(s, _footed(o, 0.24, z0), _footed(o, -0.012, z0), -0.12, 0.01, "trim", closed=False, hide="back")
    for e in (-1, 1):
        _shelf(s, e * columns[0] - 0.12, e * columns[0] + 0.12, -0.2, z0, fan - 0.36, "trim", under=False)
        _ionic(s, e * columns[1], -0.02, 0.13, z0 + 0.25, fan - 0.36, 10)
        _shelf(s, e * columns[1] - 0.2, e * columns[1] + 0.2, -0.22, z0, z0 + 0.25, "trim")
    _entab(s, -columns[1] - 0.2, columns[1] + 0.2, fan - 0.36, 0.36, 0.36, "trim")
    R = top - fan
    for r0, r1, d in ((r + 0.004, r + 0.14, 0.14), (r + 0.14, R - 0.12, 0.09), (R - 0.12, R, 0.2)):
        _ring(s, _half(0, fan, r1), _half(0, fan, r0), -d, 0.0, "trim", closed=False, hide="back")
    for k in range(15):  # leaves round the arch
        t = math.pi * (k + 0.5) / 15
        m = (r + R) / 2
        _leaf(s, (m * math.cos(t - 0.1), fan + m * math.sin(t - 0.1)), (m * math.cos(t + 0.12), fan + m * math.sin(t + 0.12)), 0.1, -0.09, 0.07, "trim")
    for e in (-1, 1):  # the garland: two loops of leaves between a rose and two bows
        for k in range(8):
            u0, u1 = k / 8, (k + 1.25) / 8
            z = [swag - 0.18 - 0.62 * 4 * u * (1 - u) for u in (u0, u1)]
            _leaf(s, (e * 1.7 * u0, z[0]), (e * 1.7 * min(u1, 1.02), z[1]), 0.1, 0.0, 0.1, "trim")
        for k in range(3):
            _leaf(s, (e * 1.72, swag - 0.1 - 0.26 * k), (e * 1.72, swag - 0.42 - 0.26 * k), 0.09, 0.0, 0.09, "trim")
        for t in (0.6, 2.5):
            _leaf(s, (e * 1.72, swag - 0.1), (e * 1.72 + 0.3 * math.cos(t), swag - 0.1 + 0.3 * math.sin(t)), 0.09, 0.0, 0.07, "trim")
    for k in range(8):
        t = math.pi * k / 4
        _leaf(s, (0.04 * math.cos(t), swag - 0.12 + 0.04 * math.sin(t)), (0.24 * math.cos(t), swag - 0.12 + 0.24 * math.sin(t)), 0.08, 0.0, 0.1, "trim")
    _put(s, start, [tuple(a), tuple(b)], at)


@_g("metal")
def wh_lantern(s, at, top, low, r, sides=6, chain=0.02, iron=IRON, glow="~#ffe7b8", arm=0.0):
    """An iron lantern at each [x, y] of `at`: `top` is where its chain hangs from, `low` its foot, `r` its radius."""
    for x, y in at:
        h = r * 3.4
        if top > low + h + 0.05:
            _stick(s, (x, y, low + h), (x, y, top), chain, iron, 4)
        s.lathe(x, y, [(0.001, 0), (r * 0.3, 0.1 * h), (r * 0.62, 0.17 * h)], iron, sides=sides, z=low)
        s.lathe(x, y, [(r * 0.58, 0.17 * h), (r * 0.92, 0.62 * h)], glow, sides=sides, z=low)
        s.lathe(x, y, [(r * 1.05, 0.62 * h), (r * 1.05, 0.7 * h), (r * 0.5, 0.84 * h), (r * 0.3, 0.92 * h), (0.001, h)], iron, sides=sides, z=low)
        for k in range(sides):
            t = 2 * math.pi * k / sides
            _stick(s, (x + r * 0.62 * math.cos(t), y + r * 0.62 * math.sin(t), low + 0.16 * h), (x + r * 0.97 * math.cos(t), y + r * 0.97 * math.sin(t), low + 0.64 * h), r * 0.05, iron, 4)


@_g("metal")
def wh_flagstaff(s, x, y, z0, z1, flag=2.4, r=0.09, cloth=True):
    """A flagpole with a gilt ball; `flag` is the length of a plain striped flag."""
    _turned(s, x, y, [(r, 0), (r * 0.35, z1 - z0)], "metal", 8, z0)
    s.lathe(x, y, [(0.001, 0), (0.12, 0.12), (0.001, 0.24)], GILT, sides=8, z=z1 - 0.01)
    if cloth:
        h = flag * 0.55
        for k in range(13):
            zz, hh = z1 - 0.2 - h * (k + 1) / 13, h / 13
            x0 = x + 0.06 + (flag * 0.4 if k < 7 else 0)
            _quads(s, "#a33a3f" if k % 2 == 0 else "#ece9e2", [(x0, y, zz), (x + 0.06 + flag, y, zz), (x + 0.06 + flag, y, zz + hh), (x0, y, zz + hh)])
        _quads(s, "#2f3a5e", [(x + 0.06, y, z1 - 0.2 - h * 7 / 13), (x + 0.06 + flag * 0.4, y, z1 - 0.2 - h * 7 / 13), (x + 0.06 + flag * 0.4, y, z1 - 0.2), (x + 0.06, y, z1 - 0.2)])


# ---------------------------------------------------------------- rooms

@_g("trim")
def wh_mirror(s, a, b, at, z0, w, h, frame=GILT, glass="#aeb8ba"):
    """A gilt-framed mirror on a room side, seen from the right of the line from `a` to `b`."""
    start = len(s.verts)
    o = {"at": 0.0, "w": w, "sill": z0, "head": z0 + h}
    _ring(s, _hole(o, 0.09), _hole(o), -0.07, 0.002, frame, hide="back")
    _pane(s, _hole(o, 0.004), -0.035, glass)
    _put(s, start, [tuple(a), tuple(b)], at)


@_g("wall")
def wh_parquet(s, x0, y0, x1, y1, z, step=1.7, tones=("+#a87a48", "+#9d7041"), strip="+#8a6038", border="+#7d5532"):
    """A wooden floor of large squares laid on the diagonal, nearly alike in tone, framed by darker strips inside a border."""
    g, n, m = 0.35, max(1, round((x1 - x0 - 0.7) / step)), max(1, round((y1 - y0 - 0.7) / step))
    a0, b0, a1, b1 = x0 + g, y0 + g, x1 - g, y1 - g
    p, q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
    for i in range(4):
        j = (i + 1) % 4
        _quads(s, border, [(*p[i], z), (*p[j], z), (*q[j], z), (*q[i], z)])
    _quads(s, strip, [(*c, z) for c in q])
    u, v = (a1 - a0) / n, (b1 - b0) / m
    for i in range(2 * n + 1):
        for j in range(2 * m + 1):
            if (i + j) % 2 or (i in (0, 2 * n) and j in (0, 2 * m)):
                continue
            x, y, h, k = a0 + i * u / 2, b0 + j * v / 2, u * 0.46, v * 0.46
            ring = [(x - h, y), (x, y - k), (x + h, y), (x, y + k)]
            ring = [c for c in ring if a0 - 0.01 < c[0] < a1 + 0.01 and b0 - 0.01 < c[1] < b1 + 0.01]
            _quads(s, tones[i % 2], [(*c, z + 0.006) for c in ring])


@_g("trim")
def wh_cutglass(s, x, y, top, low, wide=1.5, reach=2.2, arms=16, tall=1.0, glass="#e6e8e6", metal="#b59a5a", light="~#ffe1a3"):
    """A chandelier that is one mass of cut glass: a crown, strings widening down to a ring, a bowl below it, and candle arms round the ring.
    `low` is its lowest point, `wide` the ring across, `reach` the arms across."""
    r = wide / 2
    s.rod((x, y, low + 2.75 * tall), (x, y, top + 0.01), 0.02, metal, sides=5)
    s.lathe(x, y, [(0.0001, -0.1), (0.08, -0.06), (0.14, 0.0)], metal, sides=10, z=top)
    _turned(s, x, y, [(p, q * tall) for p, q in [(0.001, 0.0), (0.07, 0.06), (0.03, 0.12), (r * 0.3, 0.2), (r * 0.62, 0.36), (r * 0.86, 0.58), (r * 0.98, 0.84)]], glass, 16, low)
    _turned(s, x, y, [(p, q * tall) for p, q in [(r * 0.98, 0.0), (r * 1.03, 0.02), (r * 1.03, 0.1), (r * 0.96, 0.12)]], metal, 16, low + 0.84 * tall)
    _turned(s, x, y, [(p, q * tall) for p, q in [(r * 0.96, 0.0), (r * 0.58, 0.32), (r * 0.36, 0.72), (r * 0.27, 1.18), (r * 0.27, 1.44)]], glass, 16, low + 0.96 * tall)
    _turned(s, x, y, [(p, q * tall) for p, q in [(r * 0.27, 0.0), (r * 0.42, 0.06), (r * 0.54, 0.2), (r * 0.5, 0.24), (r * 0.2, 0.3), (0.02, 0.42)]], glass, 12, low + 2.4 * tall)
    for k in range(arms):
        t, up = 2 * math.pi * (k + 0.5) / arms, 0.12 * (k % 2)
        c, n, e = math.cos(t), math.sin(t), reach / 2 - 0.14 * (k % 2)
        z = low + 0.9 * tall
        p = [(x + c * r, y + n * r, z), (x + c * (r + e) / 2, y + n * (r + e) / 2, z - 0.05 + up), (x + c * e, y + n * e, z + 0.1 + up)]
        _stick(s, p[0], p[1], 0.016, metal, 3)
        _stick(s, p[1], p[2], 0.016, metal, 3)
        _turned(s, x + c * e, y + n * e, [(0.015, 0), (0.05, 0.03), (0.014, 0.05), (0.013, 0.2)], glass, 5, p[2][2])
        _turned(s, x + c * e, y + n * e, [(0.005, 0), (0.013, 0.02), (0.001, 0.07)], light, 4, p[2][2] + 0.2)


@_g("wall")
def wh_curtains(s, a, b, items, z0, z1, deep=0.2, swag=0.5, away=0.1):
    """Heavy curtains on a room side, seen from the right of the line from `a` to `b`: `items` are {"at", "w", "side": width of each folded panel} with
    a draped box over the top; `side` half of `w` closes the window."""
    for o in items:
        start, h = len(s.verts), o["w"] / 2
        for x0, x1 in ((-h, -h + o["side"]), (h - o["side"], h)):
            n = max(2, round((x1 - x0) / 0.11))
            line = [(x0 + (x1 - x0) * k / n, -away - (deep * 0.75 if k % 2 else 0.02)) for k in range(n + 1)]
            for (u, p), (v, q) in zip(line, line[1:]):
                _quads(s, "wall", [(u, p, z0), (v, q, z0), (v, q, z1), (u, p, z1)])
            _quads(s, "wall", [(x0, -away, z0), (x0, -away, z1), (x1, -away, z1), (x1, -away, z0)][::-1])
        s.box(-h - 0.08, -away - deep, z1 - 0.12, h + 0.08, -away + 0.02, z1 + 0.05, "wall")
        n, front = max(2, round(o["w"] / 0.8)), -away - deep - 0.006
        for k in range(n):  # the drapes of the box
            u0, u1 = -h - 0.07 + (o["w"] + 0.14) * k / n, -h - 0.07 + (o["w"] + 0.14) * (k + 1) / n
            low = [(u0 + (u1 - u0) * i / 6, z1 - 0.1 - swag * (0.55 + 0.45 * math.sin(math.pi * i / 6))) for i in range(7)]
            s.faces.append(tuple(range(len(s.verts), len(s.verts) + 9)))
            s.verts += [(u, front, v) for u, v in low] + [(u1, front, z1 + 0.03), (u0, front, z1 + 0.03)]
            s.mats.append("wall")
        _put(s, start, [tuple(a), tuple(b)], 0.0 + o["at"])


@_g("wall")
def wh_checker(s, rooms, z, step=1.0, tones=("#d6d1c6", "#c9b3a0"), border="#a99d8c"):
    """Marble floors laid in diagonal squares of two tones inside a border: `rooms` are [x0, y0, x1, y1]."""
    for x0, y0, x1, y1 in rooms:
        g = 0.4
        _quads(s, border, [(x0, y0, z), (x1, y0, z), (x1, y0 + g, z), (x0, y0 + g, z)], [(x0, y1 - g, z), (x1, y1 - g, z), (x1, y1, z), (x0, y1, z)],
               [(x0, y0 + g, z), (x0 + g, y0 + g, z), (x0 + g, y1 - g, z), (x0, y1 - g, z)], [(x1 - g, y0 + g, z), (x1, y0 + g, z), (x1, y1 - g, z), (x1 - g, y1 - g, z)])
        a0, b0, a1, b1 = x0 + g, y0 + g, x1 - g, y1 - g
        _quads(s, tones[0], [(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)])
        n, m = max(1, round((a1 - a0) / step)), max(1, round((b1 - b0) / step))
        u, v = (a1 - a0) / n, (b1 - b0) / m
        for i in range(n):
            for j in range(m):
                x, y = a0 + (i + 0.5) * u, b0 + (j + 0.5) * v
                _quads(s, tones[1], [(x - u / 2, y, z + 0.006), (x, y - v / 2, z + 0.006), (x + u / 2, y, z + 0.006), (x, y + v / 2, z + 0.006)])


@_g("wall")
def wh_ceiling(s, x0, y0, x1, y1, z, bays=3, deep=0.1, wide=0.45, rose=1.1):
    """A plaster ceiling at `z` in `bays` panels along its length: flat ribs with molded edges, and a round ornament in the middle of each."""
    long = (y1 - y0) / bays
    ribs = [(x0, y0, x0 + wide, y1), (x1 - wide, y0, x1, y1)] + [(x0 + wide - 0.01, min(max(y0 + k * long - wide / 2, y0), y1 - wide), x1 - wide + 0.01, min(max(y0 + k * long - wide / 2, y0), y1 - wide) + wide) for k in range(bays + 1)]
    for a, b, c, d in ribs:
        s.box(a, b, z - deep, c, d, z + 0.02, "wall")
    for k in range(bays):
        a, b, c, d = x0 + wide + 0.25, y0 + k * long + wide / 2 + 0.25, x1 - wide - 0.25, y0 + (k + 1) * long - wide / 2 - 0.25
        if k == 0:
            b += wide / 2
        if k == bays - 1:
            d -= wide / 2
        s.sweep([(-0.06, 0.01), (-0.06, -0.03), (0.0, -0.06), (0.06, -0.03), (0.06, 0.01)], [(a, b, z), (c, b, z), (c, d, z), (a, d, z)], "wall", closed=True)
        x, y = (x0 + x1) / 2, (b + d) / 2
        for r0, r1, h in ((0.86, 1.0, 0.07), (0.3, 0.42, 0.09)) if rose else ():
            s.lathe(x, y, [(r1 * rose, -h * 0.4), (r1 * rose, 0.0), (r0 * rose, 0.0), (r0 * rose, -h * 0.4), ((r0 + r1) / 2 * rose, -h), (r1 * rose, -h * 0.4)], "wall", sides=24, z=z)
        for i in range(12 if rose else 0):
            t = 2 * math.pi * i / 12
            base = len(s.verts)
            p, q, w = 0.46 * rose, 0.8 * rose, 0.09 * rose
            c_, n_ = math.cos(t), math.sin(t)
            s.verts += [(x + p * c_, y + p * n_, z - 0.004), (x + (p + q) / 2 * c_ - w * n_, y + (p + q) / 2 * n_ + w * c_, z - 0.004), (x + q * c_, y + q * n_, z - 0.004), (x + (p + q) / 2 * c_ + w * n_, y + (p + q) / 2 * n_ - w * c_, z - 0.004),
                        (x + (p + q) / 2 * c_, y + (p + q) / 2 * n_, z - 0.07)]
            for i2 in range(4):
                s.faces.append((base + i2, base + (i2 + 1) % 4, base + 4))
                s.mats.append("wall")


# ---------------------------------------------------------------- frames, shells
@_g("wall")
def wh_shell(s, center, rx, ry, rings, turn0=0.0, turn1=360.0, sides=24):
    """A low dome or cone on an oval plan: `rings` are [share of the radius, z] from the foot up, between two directions (degrees from east, counter-clockwise)."""
    whole = turn1 - turn0 > 359.9
    base, n = len(s.verts), sides if whole else sides + 1
    for q, z in rings:
        for k in range(n):
            t = math.radians(turn0 + (turn1 - turn0) * k / sides)
            s.verts.append((center[0] + rx * q * math.cos(t), center[1] + ry * q * math.sin(t), z))
    for i in range(len(rings) - 1):
        for k in range(sides):
            j = (k + 1) % n
            s.faces.append((base + i * n + k, base + i * n + j, base + (i + 1) * n + j, base + (i + 1) * n + k))
            s.mats.append("wall")
            s.wraps[len(s.faces) - 1] = {}
    s.faces += [tuple(base + k for k in range(n))[::-1], tuple(base + (len(rings) - 1) * n + k for k in range(n))]
    s.mats += ["wall", "wall"]


@_g("metal")
def wh_frame(s, x0, y0, x1, y1, z0, levels, nx, ny, size=0.35, inner=True, tone="metal", braces=()):
    """A bare building frame: posts on a grid of `nx` by `ny` bays and beams at each of `levels`. `inner` false keeps only the outer posts.
    `braces` [side, bay] put a diagonal in a bay of the "S", "N", "E" or "W" side."""
    h, xs, ys = size / 2, [x0 + (x1 - x0) * i / nx for i in range(nx + 1)], [y0 + (y1 - y0) * i / ny for i in range(ny + 1)]
    top = levels[-1]
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            if inner or i in (0, nx) or j in (0, ny):
                s.box(x - h, y - h, z0, x + h, y + h, top, tone)
    for z in levels:
        for y in ys:
            s.box(x0, y - h * 0.7, z - size * 1.4, x1, y + h * 0.7, z - 0.01, tone)
        for x in xs:
            s.box(x - h * 0.65, y0, z - size * 1.3, x + h * 0.65, y1, z - 0.02, tone)
    for side, k in braces:
        z = levels[0] if len(levels) > 1 else z0
        line = xs if side in "SN" else ys
        u, v = line[k], line[min(k + 1, len(line) - 1)]
        p, q = {"S": ((u, y0), (v, y0)), "N": ((u, y1), (v, y1)), "W": ((x0, u), (x0, v)), "E": ((x1, u), (x1, v))}[side]
        _stick(s, (*p, z), (*q, top - size), size * 0.35, tone, 4)


# ---------------------------------------------------------------- roofs

@_g("roof")
def wh_roof(s, rings, thick=0.0, cap="#6d6f70", foot=True):
    """Roof slopes between rectangles, from the eaves up: `rings` are [x0, y0, x1, y1, z]. Two rings make a hipped roof with a deck
    (or a ridge, when the last is a line); more rings break the slope. The last is closed with a deck in the tone `cap`; `foot` closes the underside."""
    first = len(s.faces)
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
        _quads(s, cap, pts[-1])
    if foot:
        _quads(s, "roof", pts[0][::-1])


@_g("roof")
def wh_dormers(s, a, b, at, w, z0, h, depth, pitch=0.35, white="#e9e6dc", panes=(2, 4), flat=False):
    """Dormer windows standing on a roof: their fronts on the run from `a` to `b`, going back `depth` into the slope. `flat` gives them a shed top."""
    for d in at:
        start = len(s.verts)
        s.box(-w / 2, 0.03, z0, w / 2, depth, z0 + h, white)
        o = {"at": 0.0, "w": w * 0.76, "sill": z0 + h * 0.1, "head": z0 + h * 0.92}
        _pane(s, _hole(o), 0.018, GLASS)
        _ring(s, _hole(o, w * 0.12), _hole(o), -0.02, 0.035, white, hide="back")
        for i in range(1, panes[0]):
            x = -o["w"] / 2 + o["w"] * i / panes[0]
            _quads(s, white, [(x - 0.015, 0.005, o["sill"]), (x + 0.015, 0.005, o["sill"]), (x + 0.015, 0.005, o["head"]), (x - 0.015, 0.005, o["head"])])
        for j in range(1, panes[1]):
            z = o["sill"] + (o["head"] - o["sill"]) * j / panes[1]
            _quads(s, white, [(-o["w"] / 2, 0.002, z - 0.017), (o["w"] / 2, 0.002, z - 0.017), (o["w"] / 2, 0.002, z + 0.017), (-o["w"] / 2, 0.002, z + 0.017)])
        g, r = 0.12, 0.0 if flat else pitch * w
        for e in (-1, 1):
            low = [(0, -g, z0 + h + r + 0.02), (e * (w / 2 + g), -g, z0 + h + 0.02), (e * (w / 2 + g), depth, z0 + h + 0.02), (0, depth, z0 + h + r + 0.02)]
            s.solid(low, [(x, y, z + 0.07) for x, y, z in low], "roof")
        if not flat:
            _flat(s, [(-w / 2, z0 + h), (w / 2, z0 + h), (0, z0 + h + r)], 0.03, 0.12, white)
        _run_at(s, start, a, b, d)


def _run_at(s, start, a, b, d):
    _put(s, start, [tuple(a), tuple(b)], d)


# ---------------------------------------------------------------- glass houses, blocks, sheds

@_g("trim")
def wh_glasshouse(s, x0, y0, x1, y1, z0, foot, eave, ridge, axis="x", kind="gable", step=0.9, glass="#8fa6a6", rows=2, base="#d8d4c6", lantern=0.0, hip=False):
    """A greenhouse on a masonry `foot`: glass walls to `eave` and a glass roof up to `ridge` between thin white ribs about `step` apart.
    `kind` "gable", "curve" (a bent roof) or "lean" (one slope, high to the north or east); `hip` slopes the ends too; `lantern` lifts a vent of that height along the ridge."""
    long, wide = (x1 - x0, y1 - y0) if axis == "x" else (y1 - y0, x1 - x0)
    start, g = len(s.verts), 0.05
    s.box(0, 0, z0, long, wide, z0 + foot, base)
    m, rise = wide / 2, ridge - eave
    if kind == "lean":
        line = [(0.0, eave), (wide, ridge)]
    elif kind == "curve":
        half = [(m - m * math.cos(math.pi / 2 * k / 5), eave + rise * math.sin(math.pi / 2 * k / 5)) for k in range(6)]
        line = half + [(wide - y, z) for y, z in half[-2::-1]]
    else:
        line = [(0.0, eave), (m, ridge), (wide, eave)]
    ends = m if hip else 0.0

    def x_at(end, z):  # the ends of a hipped roof lean in
        return ends * (z - eave) / rise if not end else long - ends * (z - eave) / rise
    outline = [(0.0, z0 + foot)] + line + [(wide, z0 + foot)]
    inner = [(min(max(y, g), wide - g), z - (0 if z <= z0 + foot else g)) for y, z in outline]
    s.solid([((x_at(0, z) if z > eave else 0) + g, y, z) for y, z in inner], [((x_at(1, z) if z > eave else long) - g, y, z) for y, z in inner], glass)
    n = max(1, round(long / step))
    r = 0.035
    for k in range(n + 1):
        x = long * k / n
        for (y, z), (y2, z2) in zip(outline, outline[1:]):
            p, q = min(max(x, x_at(0, max(z, eave))), x_at(1, max(z, eave))), min(max(x, x_at(0, max(z2, eave))), x_at(1, max(z2, eave)))
            if math.dist((p, y, z), (q, y2, z2)) > 0.05:
                _stick(s, (p, y, z), (q, y2, z2), r, "trim", 4)
    levels = [z0 + foot + (eave - z0 - foot) * j / rows for j in range(rows + 1)]
    for z in levels:
        for y in (0, wide):
            _stick(s, (0, y, z), (long, y, z), r * 1.3, "trim", 4)
        for x in (0, long):
            _stick(s, (x, 0, z), (x, wide, z), r * 1.3, "trim", 4)
    for y, z in line[1:-1] if kind != "lean" else line[1:]:
        _stick(s, (x_at(0, z), y, z), (x_at(1, z), y, z), r * 1.6, "trim", 4)
    c = max(1, round(wide / step))
    for k in range(1, c):
        y = wide * k / c
        top = next(z + (z2 - z) * (y - v) / (v2 - v) for (v, z), (v2, z2) in zip(line, line[1:]) if v - 1e-9 <= y <= v2 + 1e-9)
        for x in (0, long):
            _stick(s, (x, y, z0 + foot), (x, y, eave if hip else top), r, "trim", 4)
    if lantern and kind != "lean":
        s.box(x_at(0, ridge) + 0.3, m - 0.45, ridge - 0.35, x_at(1, ridge) - 0.3, m + 0.45, ridge + lantern, "trim")
    if axis == "y":
        s.verts[start:] = [(wide - y, x, z) for x, y, z in s.verts[start:]]
    s.verts[start:] = [(x + x0, y + y0, z) for x, y, z in s.verts[start:]]


@_g("wall")
def wh_rooms(s, items, inside=None):
    """Plain partition walls and piers seen only from within: `items` are boxes [x0, y0, z0, x1, y1, z1] or with a tone as a seventh value."""
    for x0, y0, z0, x1, y1, z1, *tone in items:
        s.box(x0, y0, z0, x1, y1, z1, tone[0] if tone else "wall")


@_g("wall")
def wh_rubble(s, items, tone="#3a342e"):
    """Fallen, charred matter: `items` [x, y, z, length, width, height, turn] are low broken mounds and beams."""
    for i, (x, y, z, l, w, h, turn) in enumerate(items):
        start = len(s.verts)
        ring = [(-l / 2, -w / 2), (l / 2, -w * 0.4), (l * 0.42, w / 2), (-l * 0.46, w * 0.42)]
        s.solid([(p, q, 0) for p, q in ring], [(p * 0.55, q * 0.5, h * (1 if k % 2 else 0.7)) for k, (p, q) in enumerate(ring)], tone if i % 3 else "wall")
        c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        s.verts[start:] = [(x + p * c - q * n, y + p * n + q * c, z + v) for p, q, v in s.verts[start:]]


# ---------------------------------------------------------------- timber works before the porticoes

@_g("wood")
def wh_deckwork(s, outline, z0, z1, posts=(), rails=(), height=0.95, thick=0.16):
    """A wooden deck on posts with plain rails: `outline` its floor, `rails` paths of [x, y] along its edge."""
    s.solid([(*p, z1 - thick) for p in outline], [(*p, z1) for p in outline], "wood")
    for x, y in posts:
        s.box(x - 0.1, y - 0.1, z0, x + 0.1, y + 0.1, z1 - thick + 0.01, "wood")
    for line in rails:
        for p, q in zip(line, line[1:]):
            start, length = len(s.verts), math.dist(p, q)
            for v in (0.45, height):
                s.box(0, 0.02, z1 + v - 0.07, length, 0.09, z1 + v, "wood")
            n = max(1, round(length / 1.4))
            for k in range(n + 1):
                x = min(max(length * k / n, 0.05), length - 0.05)
                s.box(x - 0.05, 0.03, z1 - 0.02, x + 0.05, 0.12, z1 + height + 0.04, "wood")
            _run(s, start, p, q)


@_g("wood")
def wh_woodstair(s, a, b, width, z0, z1, n, height=0.9):
    """A straight wooden stair rising from `a` to `b` (its left edge looking up), open below, with two rails."""
    start, run = len(s.verts), math.dist(a, b)
    rise, go = (z1 - z0) / n, run / n
    for k in range(n):
        s.box(k * go, 0, z0 + (k + 1) * rise - 0.05, (k + 1) * go + 0.02, width, z0 + (k + 1) * rise, "wood")
    for y in (0.0, width - 0.06):
        s.solid([(0, y, z0), (0, y + 0.06, z0), (run, y + 0.06, z1 - 0.3), (run, y, z1 - 0.3)], [(0, y, z0 + 0.24), (0, y + 0.06, z0 + 0.24), (run, y + 0.06, z1 - 0.06), (run, y, z1 - 0.06)], "wood")
        _stick(s, (0.05, y + 0.03, z0 + height), (run, y + 0.03, z1 + height), 0.04, "wood", 4)
        for k in range(4):
            x = run * k / 3 * 0.98 + 0.05
            s.box(x - 0.04, y, z0 + x / run * (z1 - z0), x + 0.04, y + 0.06, z0 + x / run * (z1 - z0) + height, "wood")
    _run(s, start, a, b)


@_g("trim")
def wh_doorframe(s, a, b, at, w, z0, head, deep=0.7):
    """A small porch with a round-topped door, set into a glass house."""
    start, h = len(s.verts), w / 2
    o = {"at": 0.0, "w": w, "sill": z0, "head": head, "top": "round"}
    _ring(s, _footed(o, 0.22, z0), _footed(o, 0, z0), 0, deep, "trim", closed=False)
    _pane(s, _hole(o, 0.004), 0.12, GLASS)
    for x in (-h / 2, 0, h / 2):
        s.box(x - 0.02, 0.08, z0, x + 0.02, 0.13, head - h * (0.15 if x else 0.02), "trim")
    s.box(-h, 0.08, z0 + 0.02, h, 0.13, z0 + 0.7, "trim")
    s.box(-h, 0.075, head - h - 0.03, h, 0.13, head - h + 0.03, "trim")
    _put(s, start, [tuple(a), tuple(b)], at)
