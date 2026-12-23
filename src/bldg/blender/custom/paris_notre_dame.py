"""Notre-Dame de Paris (paris-notre-dame): this building's own generators.

Everything is drawn round the church's long axis: x runs east from the west front, y = 0 is the axis, z = 0 the
pavement. `position` puts that frame into the building's. A wall run goes from a to b with its outside on the right
hand, so the south side runs east, the rounded east end turns north and the north side runs west: one path goes round
the whole choir. One bay, one buttress, one vault cell and one pier are drawn well and used everywhere.
Whatever is laid on a surface stands at least 6 mm proud of it.
"""
import math

from ..generators import generator

B = "paris-notre-dame"
GLASS, BLUE, RED, OAK, IRON = "#20262c", "~#2a3b6c", "~#74283a", "#4b3524", "#25221f"
SHADE = "#a3977f"  # stone at the back of deep carving, where soot and shade gather


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


# ---------------------------------------------------------------- outlines (x along the wall, z up)

def _half(w, h, n):
    """Half a pointed arch as [(in from the springing, up)], starting upright: span w, height h."""
    a = w / 2
    if h < a:
        return [(a * (1 - math.cos(math.pi / 2 * i / n)), h * math.sin(math.pi / 2 * i / n)) for i in range(n + 1)]
    r = (a * a + h * h) / (2 * a)
    top = math.asin(min(1, h / r))
    return [(r * (1 - math.cos(top * i / n)), r * math.sin(top * i / n)) for i in range(n + 1)]


def _arch(at, w, foot, spring, head, n=5):
    """A pointed opening's edge from its lower left corner up, over and down."""
    left = [(at - w / 2 + u, spring + v) for u, v in _half(w, head - spring, n)]
    ring = left + [(2 * at - x, z) for x, z in left[-2::-1]]
    return ring if spring - foot < 1e-6 else [(at - w / 2, foot)] + ring + [(at + w / 2, foot)]


def _circle(cx, cz, r, n=16):
    return [(cx + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _foil(cx, cz, r, lobes=4, n=4):
    """A quatrefoil, trefoil, cinquefoil...: the outline of `lobes` circles set round a center."""
    k = math.sin(math.pi / lobes)
    d = r / (1 + k)
    reach, out = math.pi / 2 + math.pi / lobes, []
    for i in range(lobes):
        a = math.pi / 2 + 2 * math.pi * i / lobes
        for j in range(n):
            b = a - reach + 2 * reach * j / n  # the first point is the cusp between two lobes
            out.append((cx + d * math.cos(a) + d * k * math.cos(b), cz + d * math.sin(a) + d * k * math.sin(b)))
    return out


def _bend(p, q, r):
    """How many degrees an outline turns at q."""
    d = math.degrees(math.atan2(r[1] - q[1], r[0] - q[0]) - math.atan2(q[1] - p[1], q[0] - p[0]))
    return abs((d + 180) % 360 - 180)


def _spun(s, x, y, profile, sides=6, mat="wall"):
    """A round shaft or bell without end faces, shaded smooth: `profile` [(radius, z), ...]. Light enough for hundreds."""
    a, step = len(s.verts), 2 * math.pi / sides
    s.verts += [(x + r * math.cos(step * i), y + r * math.sin(step * i), z) for r, z in profile for i in range(sides)]
    u = step * max(r for r, _ in profile)
    for k in range(len(profile) - 1):
        z0, z1 = profile[k][1], profile[k + 1][1]
        for i in range(sides):
            j = (i + 1) % sides
            f = (a + k * sides + i, a + k * sides + j, a + (k + 1) * sides + j, a + (k + 1) * sides + i)
            s.wraps[len(s.faces)] = dict(zip(f, ((i * u, z0), ((i + 1) * u, z0), ((i + 1) * u, z1), (i * u, z1))))
            s.faces.append(f)
            s.mats.append(mat)


def _bar4(s, x, y, z0, z1, r, mat="wall"):
    """A thin square post without ends, its edges shaded soft."""
    _spun(s, x, y, [(r * 1.2, z0), (r * 1.2, z1)], 4, mat)


def _plate(s, rings, y0, y1, mat="wall", back=True, rim=True, edges=True):
    """A flat sheet from y0 to y1 cut by holes: rings[0] is its outline. `rim` False leaves out the outline's own edge,
    `edges` False those of the holes too (where glass stands close behind both faces, nobody sees them)."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    tri = tessellate_polygon([[Vector((x, z, 0)) for x, z in r] for r in rings])
    a, n = len(s.verts), sum(map(len, rings))
    s.verts += [(x, y, z) for y in (y0, y1) for r in rings for x, z in r]
    s.faces += [tuple(a + i for i in t) for t in tri]
    if back:
        s.faces += [tuple(a + n + i for i in t[::-1]) for t in tri]
    first = 0
    for k, r in enumerate(rings):
        if (k and edges) or (not k and rim):
            along, m = 0.0, len(r)
            for i in range(m):
                j, long = (i + 1) % m, math.dist(r[i], r[(i + 1) % m])
                if _bend(r[i - 1], r[i], r[j]) < 40 or _bend(r[i], r[j], r[(i + 2) % m]) < 40:  # an arch's edge is shaded as one curve
                    s.wraps[len(s.faces)] = {a + first + i: (along, y0), a + first + j: (along + long, y0), a + n + first + j: (along + long, y1), a + n + first + i: (along, y1)}
                s.faces.append((a + first + i, a + first + j, a + n + first + j, a + n + first + i))
                along += long
        first += len(r)
    s.mats += [mat] * (len(s.faces) - len(s.mats))


def _band(s, big, small, y0, y1, closed):
    """A raised band round an opening: its face, and its outer edge back to the wall."""
    a, n = len(s.verts), len(big)
    s.verts += [(x, y0, z) for x, z in big + small] + [(x, y, z) for y in (y0, y1) for x, z in big]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        long = [math.dist(big[0], big[k]) for k in (i, j)]
        s.wraps[len(s.faces) + 1] = {a + 2 * n + i: (long[0], y0), a + 2 * n + j: (long[1], y0), a + 3 * n + j: (long[1], y1), a + 3 * n + i: (long[0], y1)}
        s.faces += [(a + i, a + j, a + n + j, a + n + i), (a + 2 * n + i, a + 2 * n + j, a + 3 * n + j, a + 3 * n + i)]
        s.mats += ["wall"] * 2


def _reveal(s, big, small, y0, y1, closed):
    """One stepped order of an arch: its face at y0 and its inner edge running back to y1."""
    a, n = len(s.verts), len(big)
    s.verts += [(x, y0, z) for x, z in big + small] + [(x, y, z) for y in (y0, y1) for x, z in small]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        long = [math.dist(small[0], small[k]) for k in (i, j)]
        s.wraps[len(s.faces) + 1] = {a + 2 * n + i: (long[0], y0), a + 2 * n + j: (long[1], y0), a + 3 * n + j: (long[1], y1), a + 3 * n + i: (long[0], y1)}
        s.faces += [(a + i, a + j, a + n + j, a + n + i), (a + 2 * n + i, a + 2 * n + j, a + 3 * n + j, a + 3 * n + i)]
        s.mats += ["wall"] * 2


def _pane(s, ring, y, mat):
    a = len(s.verts)
    s.verts += [(x, y, z) for x, z in ring]
    s.faces.append(tuple(range(a, a + len(ring))))
    s.mats.append(mat)


def _place(s, start, a, b):
    """What was drawn since `start` along x (outside facing -y) goes to the line from a to b."""
    length = math.dist(a, b)
    c, n = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    s.verts[start:] = [(a[0] + x * c - y * n, a[1] + x * n + y * c, z) for x, y, z in s.verts[start:]]


def _turned(s, start, at, deg):
    """What was drawn since `start` round the origin, reaching out along +x, is turned to `deg` and set at `at`."""
    c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    s.verts[start:] = [(at[0] + x * c - y * n, at[1] + x * n + y * c, z) for x, y, z in s.verts[start:]]


# ---------------------------------------------------------------- windows

def _tracery(s, o, y):
    """Lancets with an oculus above, cut out of one stone plate, and glass behind: dark outside, lit inside."""
    at, w, sill, spring, head = o["at"], o["w"], o["sill"], o["spring"], o["head"]
    n, m, t = o.get("lancets", 2), o.get("bar", 0.14), o.get("plate", 0.16)
    outer = _arch(at, w, sill, spring, head, o.get("n", 4))
    if n > 1:
        lw = (w - 1.4 * m - (n - 1) * m) / n
        foot = spring - o.get("drop", 0.0)  # the lancets may spring lower than the window
        holes = [_arch(at - w / 2 + 0.7 * m + lw / 2 + i * (lw + m), lw, sill + m, foot, foot + lw * 0.95, 3) for i in range(n)]
        a, h = w / 2, head - spring
        r = (a * a + h * h) / (2 * a) if h >= a else a
        edge, best = [p for q in holes for p in q], (0, 0)
        for i in range(60):  # the largest circle that clears the arch and the lancets
            z = foot + (head - foot) * i / 60
            free = (r - math.hypot(r - a, z - spring) if z > spring else a) - m
            best = max(best, (min(free, min(math.dist((at, z), p) for p in edge) - m * 0.8), z))
        if best[0] > 0.18:
            holes.append(_foil(at, best[1], best[0], o.get("foil", 4)) if o.get("foil", 4) else _circle(at, best[1], best[0], 12))
        _plate(s, [outer] + holes, y, y + t, rim=False, edges=False)
    _pane(s, outer, y + 0.04, GLASS)
    _pane(s, outer, y + t - 0.04, o.get("glow", BLUE))
    if n == 2 and o.get("glow", BLUE) == BLUE:  # red medallions in the blue glass, seen from inside
        for cx in (at - (lw + m) / 2, at + (lw + m) / 2):
            for k in range(4):
                _pane(s, _circle(cx, sill + m + (foot - sill) * (0.14 + 0.26 * k), lw * 0.27, 6), y + t - 0.032, RED)
        if best[0] > 0.6:
            _pane(s, _circle(at, best[1], best[0] * 0.38, 8), y + t - 0.032, RED)


def _petal(cx, cz, n, i, r0, r1, bar):
    a = 2 * math.pi * (i + 0.5) / n

    def half(r):
        return max(0.02, math.pi / n - bar / 2 / r)
    cap = min((r1 - r0) * 0.6, r1 * math.sin(half(r1)))
    rc = r1 - cap
    pts = [(r0, -half(r0)), (rc, -half(rc)), (rc + cap * 0.72, -half(rc) * 0.66), (r1, 0), (rc + cap * 0.72, half(rc) * 0.66), (rc, half(rc)), (r0, half(r0))]
    return [(cx + r * math.cos(a + b), cz + r * math.sin(a + b)) for r, b in pts]


def _rose(s, o, y):
    """A rose window: rings of petals [count, from, to] round an eye, pierced in one plate, with glass in alternating tones."""
    cx, cz, r, bar, t, rings = o["at"], o["cz"], o["r"], o.get("bar", 0.16), o.get("plate", 0.25), o["rings"]
    holes = [_circle(cx, cz, rings[0][1] - bar, 12)]
    for n, r0, r1 in rings:
        holes += [_petal(cx, cz, n, i, r0, r1, bar) for i in range(n)]
    _plate(s, [_circle(cx, cz, r - 0.002, 32)] + holes, y, y + t, rim=False, edges=False)
    _pane(s, _circle(cx, cz, r - 0.01, 32), y + 0.05, GLASS)
    for k, (n, r0, r1) in enumerate(rings):
        end = rings[k + 1][1] - bar / 2 if k + 1 < len(rings) else r - 0.05
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            _pane(s, [(cx + q * math.cos(a), cz + q * math.sin(a)) for q, a in ((r0 - bar / 2, a0), (end, a0), (end, a1), (r0 - bar / 2, a1))],
                  y + t - 0.05, (BLUE, RED)[(i + k) % 2])
    _pane(s, _circle(cx, cz, rings[0][1] - bar * 0.4, 12), y + t - 0.038, RED)


def _louvers(s, o, y):
    """Sloping slats that shelter the bells."""
    at, z, a, h = o["at"], o["sill"] + 0.3, o["w"] / 2, o["head"] - o["spring"]
    r = (a * a + h * h) / (2 * a)
    while z < o["head"] - 0.5:
        half = a if z + 0.5 < o["spring"] else math.sqrt(max(0, r * r - (z + 0.5 - o["spring"]) ** 2)) - (r - a)
        if half > 0.15:
            p, q = at - half + 0.01, at + half - 0.01
            s.slab([(p, y + 0.1, z), (q, y + 0.1, z), (q, y + 0.7, z + 0.5), (p, y + 0.7, z + 0.5)], 0.07, "#4a4d50")
        z += o.get("pitch", 0.95)
    _pane(s, _edge(o, 0.05), y + 0.78, "#17191b")


def _leaves(s, o, y):
    """Oak doors with iron strap hinges."""
    at, w, z0, n = o["at"], o["w"], o["sill"], o.get("leaves", 2)
    s.prism(_edge(dict(o, fill="", w=w - 0.01, sill=z0 + 0.01, head=o["head"] - 0.01)), y, y + 0.12, OAK)
    tall = o.get("spring", o["head"]) - z0
    for i in range(n):
        cx = at - w / 2 + w * (i + 0.5) / n
        for f in (0.15, 0.45, 0.75):
            s.box(cx - w / n * 0.42, y - 0.03, z0 + tall * f, cx + w / n * 0.42, y + 0.01, z0 + tall * f + 0.12, IRON)


def _edge(o, grow=0.0, foot=None):
    if o.get("fill") == "rose" or o.get("top") == "circle":
        return _circle(o["at"], o["cz"], o["r"] + grow, 32 if o["r"] > 2 else 16)
    z = o["sill"] if foot is None else foot
    if o.get("top") == "flat":
        a = o["w"] / 2 + grow
        return [(o["at"] - a, z), (o["at"] - a, o["head"] + grow), (o["at"] + a, o["head"] + grow), (o["at"] + a, z)]
    return _arch(o["at"], o["w"] + 2 * grow, z, o["spring"], o["head"] + grow, o.get("n", 4))


def _wall(s, a, b, t, z0, top, ops, off=None):
    """One wall run, its middle on the line from a to b (or its outside `off` meters to the right), with openings."""
    start, length = len(s.verts), math.dist(a, b)
    off = t / 2 if off is None else off
    ops = [dict(o, at=o.get("at", length / 2), w=o.get("w", length * o.get("f", 0))) for o in ops]
    line = [(0, top), (length, top)] if isinstance(top, (int, float)) else [tuple(p) for p in top]
    foot = sorted((o for o in ops if o.get("sill", 9e9) <= z0 + 1e-6), key=lambda o: o["at"])
    base = [(0, z0)]
    for o in foot:
        base += _edge(o, foot=z0)
    _plate(s, [base + [(length, z0)] + line[::-1]] + [_edge(o) for o in ops if o not in foot], -off, t - off)
    for o in ops:
        y, fill = -off + min(o.get("set", t * 0.45), t - 0.2), o.get("fill", "open")
        outside = o
        if o.get("steps"):  # arches stepping inward before the window: [[width, how deep it stands], ...]
            deep, last = [d for _, d in o["steps"]] + [y + off], 0.0
            for k, (w, d) in enumerate(o["steps"]):
                _reveal(s, _edge(outside, -last), _edge(outside, -last - w), -off + d, -off + deep[k + 1] + 0.01, o.get("top") == "circle" or fill == "rose")
                last += w
            o = dict(o, w=o["w"] - 2 * last, head=o.get("head", 0) - last, r=o.get("r", 0) - last)
        if fill in FILLS:
            FILLS[fill](s, o, y)
        elif fill == "blind":
            _pane(s, _edge(o), y, SHADE)
        elif fill == "glass":
            _pane(s, _edge(o), y, GLASS)
            _pane(s, _edge(o), y + 0.03, o.get("glow", BLUE))
        if o.get("sub"):  # smaller arches in a big one: the gallery's openings
            q = o["sub"]
            n, m = q["n"], q.get("bar", 0.22)
            lw = (o["w"] - m * (n + 0.6)) / n
            holes = []
            for i in range(n):
                up = q["spring"] + (q.get("rise", 0.0) if n % 2 and i == n // 2 else 0)
                holes.append(_arch(o["at"] - o["w"] / 2 + 0.8 * m + lw / 2 + i * (lw + m), lw, o["sill"] + 0.02, up, up + lw * 0.8, 3))
            if q.get("rim"):
                for h in holes:
                    grown = [(x + (q["rim"][0] if x > sum(v[0] for v in h) / len(h) else -q["rim"][0]), z + (q["rim"][0] if z > up + lw * 0.5 else 0)) for x, z in h]
                    _band(s, grown, h, y - q["rim"][1], y + 0.02, False)
            if q.get("rosette"):  # a blind rose cut into the stone over the pair
                cz, r, k = q["rosette"]
                holes += [_petal(o["at"], cz, k, i, r * 0.36, r, 0.12) for i in range(k)] + [_circle(o["at"], cz, r * 0.24, 8)]
                _pane(s, _circle(o["at"], cz, r * 1.08, 16), y + 0.2, SHADE)
                _band(s, _circle(o["at"], cz, r * 1.28, 16), _circle(o["at"], cz, r * 1.08, 16), y - 0.12, y + 0.02, True)
            if q.get("eye"):
                holes.append(_foil(o["at"], q["eye"][0], q["eye"][1], 4))
            _plate(s, [_edge(o)] + holes, y, y + 0.35, rim=False, edges=not q.get("glass") or bool(q.get("rosette")))
            if q.get("glass"):
                _pane(s, _edge(o), y + (0.24 if q.get("rosette") else 0.06), GLASS)
                _pane(s, _edge(o), y + 0.29, o.get("glow", BLUE))
        frames, last = o.get("frame") or [], 0.01
        for fw, fd in frames if frames and isinstance(frames[0], list) else [frames] if frames else []:
            _band(s, _edge(outside, last + fw), _edge(outside, last), -off - fd, -off + 0.02, fill == "rose" or o.get("top") == "circle")
            last += fw
    _place(s, start, a, b)


def _eye(s, o, y):
    """A round window cut to six lobes in a stone plate."""
    ring = _edge(o)
    _plate(s, [ring, _foil(o["at"], o["cz"], o["r"] * 0.88, 6)], y, y + 0.2, rim=False, edges=False)
    _pane(s, ring, y + 0.04, GLASS)
    _pane(s, ring, y + 0.16, o.get("glow", BLUE))


FILLS = {"eye": _eye, "tracery": _tracery, "rose": _rose, "louvers": _louvers, "door": _leaves}


@_g()
def ndame_bays(s, path, t, z0, z1, openings=(), only=None, skip=()):
    """A wall along a path of piers, the same openings in every bay: arcade, gallery, upper windows, chapel windows.

    `path` [[x, y], ...] runs with the outside on its right. Each opening: `w` meters or `f` share of the bay,
    `sill`, `spring`, `head`, `fill` (open, tracery, rose, door, blind, glass, louvers), `lancets`, `foil`, `sub` (smaller
    arches inside), `frame` [width, depth]; an opening whose sill is the wall's foot cuts through it. `only` / `skip`
    pick bays by number.
    """
    for i in range(len(path) - 1):
        if i not in skip and (only is None or i in only):
            _wall(s, path[i], path[i + 1], t, z0, z1, openings)


@_g()
def ndame_walls(s, runs):
    """Single walls, each with its own openings: `a`, `b`, `t`, `z0`, `top` (a height or [[along, z], ...]), `off`, `openings`."""
    for r in runs:
        _wall(s, r["a"], r["b"], r["t"], r.get("z0", 0), r["top"], r.get("openings", ()), r.get("off"))


# ---------------------------------------------------------------- piers and vaults

@_g()
def ndame_piers(s, points, r, cap, base=0.7, bell=0.9, z0=0.0, sides=12, abacus=1.25, shafts=None, ring=0, ring_r=0.12):
    """Round piers with a stepped base, a flaring capital and a square top stone.

    `cap` is where the arches start. `shafts` {"r", "z1", "n", "out", "to": degrees, or one per pier} are the slender wall
    shafts from the capital up to the vault. `ring` sets that many loose shafts round the pier.
    """
    for k, (x, y) in enumerate(points):
        q, c0 = r * 1.3, cap - bell
        s.box(x - q, y - q, z0, x + q, y + q, z0 + base * 0.5, "wall")
        _spun(s, x, y, [(r * 1.27, z0 + base * 0.5), (r * 1.24, z0 + base * 0.68), (r * 1.06, z0 + base * 0.85), (r, z0 + base)], sides)
        _spun(s, x, y, [(r, z0 + base), (r, c0)], sides)
        _spun(s, x, y, [(r * 1.12, c0 - 0.04), (r * 1.04, c0 + 0.1), (r * 1.12, c0 + bell * 0.55), (r * abacus * 1.05, cap - 0.18)], sides)
        q = r * abacus
        s.box(x - q, y - q, cap - 0.2, x + q, y + q, cap, "wall")
        for i in range(ring):
            a = 2 * math.pi * (i + 0.5) / ring
            _spun(s, x + (r + ring_r) * math.cos(a), y + (r + ring_r) * math.sin(a), [(ring_r, z0 + base * 0.8), (ring_r, c0 + 0.15)], 5)
        to = shafts and (shafts["to"][k] if isinstance(shafts["to"], list) else shafts["to"])
        if to is None:
            continue
        a, sr, n = math.radians(to), shafts["r"], shafts.get("n", 3)
        for i in range(n):
            f = i - (n - 1) / 2
            out, along = shafts["out"] - abs(f) * sr * 0.7, f * sr * 1.9
            cx, cy = x + math.cos(a) * out - math.sin(a) * along, y + math.sin(a) * out + math.cos(a) * along
            _spun(s, cx, cy, [(sr, cap - 0.02), (sr, shafts["z1"] - 0.6)])
            _spun(s, cx, cy, [(sr * 1.05, shafts["z1"] - 0.6), (sr * 2, shafts["z1"])])


def _curve(p, q, z0, z1, n, stilt=0.0):
    """The half arch from springing p up to q, starting upright."""
    d = math.dist(p, q)
    pts = _half(2 * d, z1 - z0 - stilt, n - 1 if stilt else n)
    out = [(p[0] + (q[0] - p[0]) * u / d, p[1] + (q[1] - p[1]) * u / d, z0 + stilt + v) for u, v in pts]
    return [(p[0], p[1], z0)] + out if stilt else out


def _rib(s, pts, w, deep):
    """A three-sided rib hanging under a vault along `pts`."""
    h = (pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1])
    length = math.hypot(*h) or 1
    h = (h[0] / length, h[1] / length)
    a = len(s.verts)
    for k, p in enumerate(pts):
        q0, q1 = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
        t = [q1[i] - q0[i] for i in range(3)]
        m = math.sqrt(sum(v * v for v in t)) or 1
        run, rise = (t[0] * h[0] + t[1] * h[1]) / m, t[2] / m
        for off, dep in ((-0.5, -0.03), (-0.32, 1), (0.32, 1), (0.5, -0.03)):  # square to the rib, toward the room
            s.verts.append((p[0] + h[1] * off * w + rise * h[0] * dep * deep, p[1] - h[0] * off * w + rise * h[1] * dep * deep, p[2] - run * dep * deep))
    long, across = 0.0, (0, deep, deep + w * 0.6, 2 * deep + w * 0.6)
    for k in range(len(pts) - 1):
        d = math.dist(pts[k], pts[k + 1])
        for i in range(3):
            j = a + 4 * k + i
            s.wraps[len(s.faces)] = {j: (across[i], long), j + 1: (across[i + 1], long), j + 5: (across[i + 1], long + d), j + 4: (across[i], long + d)}
            s.faces.append((j, j + 1, j + 5, j + 4))
            s.mats.append("wall")
        long += d


def _hit(line, holes):
    return any(((p[0] - h[0]) / h[2]) ** 2 + ((p[1] - h[1]) / h[3]) ** 2 < 1 for p in line for h in holes)


def _strip(s, one, two, holes, thick):
    """The web between two curves, left out where a hole is; `thick` gives it a top and broken edges."""
    if not holes:
        a, long = len(s.verts), 0.0
        s.verts += [p for pair in zip(one, two) for p in pair]
        for k in range(len(one) - 1):
            d = math.dist(one[k], one[k + 1]) + math.dist(two[k], two[k + 1])
            j = a + 2 * k
            f = [(j, 0, 0), (j + 1, 1, 0), (j + 3, 1, 1), (j + 2, 0, 1)]
            f = [q for i, q in enumerate(f) if math.dist(s.verts[q[0]], s.verts[f[i - 1][0]]) > 1e-5]
            if len(f) > 2:
                s.wraps[len(s.faces)] = {v: (math.dist(one[k + up], two[k + up]) * side, long + d / 2 * up) for v, side, up in f}
                s.faces.append(tuple(v for v, _, _ in f))
                s.mats.append("wall")
            long += d / 2
        return
    grid = [[tuple(a[i] + (b[i] - a[i]) * j / 4 for i in range(3)) for j in range(5)] for a, b in zip(one, two)]
    for k in range(len(one) - 1):
        for j in range(4):
            q = [grid[k][j], grid[k][j + 1], grid[k + 1][j + 1], grid[k + 1][j]]
            q = [p for i, p in enumerate(q) if math.dist(p, q[i - 1]) > 1e-5]
            mid = [[sum(p[i] for p in q) / len(q) for i in range(2)]]
            if len(q) < 3 or _hit(mid, holes):
                continue
            if thick and _hit(mid, [(x, y, a * 1.5, b * 1.5) for x, y, a, b in holes]):
                s.solid(q, [(x, y, z + thick) for x, y, z in q], "wall")
            else:
                s.wraps[len(s.faces)] = {len(s.verts) + i: (p[0] + p[2], p[1] + p[2]) for i, p in enumerate(q)}
                s.verts += q
                s.faces.append(tuple(range(len(s.verts) - len(q), len(s.verts))))
                s.mats.append("wall")


@_g()
def ndame_vaults(s, cells, spring, crown, edge=None, stilt=0.0, n=5, rib=(0.35, 0.35), arches=True, boss=0.35, holes=(), thick=0):
    """Ribbed vaults from one rule: a keystone and the ring of piers round it, whatever their number.

    Each cell is a list of points [[x, y], ...] round it, or {"pts", "key": [x, y], "crown", "spring", "edge", "stilt",
    "plain": [edge numbers whose arch has no rib]}. Four points make a plain bay, six a six-part vault, three an
    ambulatory triangle, seven or more the rounded east end. A rib climbs from every point to the keystone; an arch
    joins each point to the next, its top at `edge` (default the crown) and raised on straight sides by `stilt`.
    `holes` [[x, y, half x, half y], ...] are where the vault fell in; `thick` then shows the broken edge.
    """
    drawn = set()  # an arch between two cells is drawn once
    for c in cells:
        c = c if isinstance(c, dict) else {"pts": c}
        pts = [tuple(p[:2]) for p in c["pts"]]
        key = tuple(c.get("key") or [sum(p[i] for p in pts) / len(pts) for i in range(2)])
        z0, z1 = c.get("spring", spring), c.get("crown", crown)
        tops, stilts = c.get("edge", z1 if edge is None else edge), c.get("stilt", stilt)
        ribs = [_curve(p, key, z0, z1, n) for p in pts]
        for i, p in enumerate(pts):
            j = (i + 1) % len(pts)
            q = pts[j]
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            top, up = tops[i] if isinstance(tops, list) else tops, stilts[i] if isinstance(stilts, list) else stilts
            one, two = _curve(p, mid, z0, top, n, up), _curve(q, mid, z0, top, n, up)
            _strip(s, ribs[i], one, holes, thick)
            _strip(s, two, ribs[j], holes, thick)
            edge_id = (frozenset((round(x, 1), round(y, 1)) for x, y in (p, q)), round(top, 1))
            if arches and i not in c.get("plain", ()) and edge_id not in drawn:
                drawn.add(edge_id)
                for line in (one, two):
                    if not _hit(line, holes):
                        _rib(s, line, rib[0] * 1.3, rib[1] * 1.1)
        for line in ribs:
            if rib[0] and not _hit(line, holes):
                _rib(s, line, *rib)
        if boss and not _hit([key], holes):
            _spun(s, key[0], key[1], [(0.02, z1 - rib[1] - 0.14), (boss, z1 - rib[1] - 0.1), (boss, z1 - 0.02)], 7)


# ---------------------------------------------------------------- buttresses, pinnacles, edges

def _spirelet(s, x, y, z, w, h, mat="wall"):
    """A pinnacle: a square shaft, four small gables, a crocketed point and a finial."""
    a, b, f = w / 2, h * 0.38, w * 0.09
    k = len(s.verts)
    s.verts += [(x + a * sx, y + a * sy, zz) for zz in (z, z + b) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    s.faces += [(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for i in range(4)]
    s.mats += [mat] * 4
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        k, px, py = len(s.verts), x + sx * a * 1.12, y + sy * a * 1.12
        s.verts += [(px - sy * a, py - sx * a, z + b * 0.82), (px + sy * a, py + sx * a, z + b * 0.82), (px, py, z + b * 1.45), (x, y, z + b * 1.45),
                    (x + sx * a * 0.5 - sy * a, y + sy * a * 0.5 - sx * a, z + b * 0.82), (x + sx * a * 0.5 + sy * a, y + sy * a * 0.5 + sx * a, z + b * 0.82)]
        s.faces += [(k, k + 1, k + 2), (k, k + 2, k + 3, k + 4), (k + 1, k + 5, k + 3, k + 2), (k, k + 4, k + 5, k + 1)]
        s.mats += [mat] * 4
    k = len(s.verts)
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    s.verts += [(x + a * 0.92 * sx, y + a * 0.92 * sy, z + b * 0.98) for sx, sy in corners] + [(x, y, z + h * 0.96)]
    s.faces += [(k + i, k + (i + 1) % 4, k + 4) for i in range(4)]
    s.mats += [mat] * 4
    _spun(s, x, y, [(f * 0.5, z + h * 0.88), (f * 1.8, z + h * 0.92), (f * 0.6, z + h * 0.955), (0.01, z + h)], 5, mat)
    if w >= 1.0:
        for i in (1, 2, 3):
            q = a * 0.92 * (1 - i / 4) + f * 0.2
            for sx, sy in corners:
                _knob(s, x + sx * q, y + sy * q, z + b + (h * 0.96 - b) * i / 4, f, sx, sy, mat)


def _knob(s, x, y, z, f, sx, sy, mat="wall"):
    """A crocket: a leaf-like stone hook leaning out along (sx, sy)."""
    k = len(s.verts)
    s.verts += [(x - sy * f, y + sx * f, z - f), (x + sy * f, y - sx * f, z - f), (x + sx * f * 1.7, y + sy * f * 1.7, z + f * 1.3), (x, y, z + f * 1.6)]
    for f in ((k, k + 1, k + 2), (k, k + 2, k + 3), (k + 1, k + 3, k + 2)):
        s.wraps[len(s.faces)] = {i: (s.verts[i][0] + s.verts[i][1], s.verts[i][2]) for i in f}
        s.faces.append(f)
        s.mats.append(mat)


@_g()
def ndame_pinnacles(s, items):
    """Pinnacles standing free: `at` [x, y], `z`, `w`, `h`."""
    for i in items:
        _spirelet(s, *i["at"], i["z"], i["w"], i["h"])


@_g()
def ndame_buttresses(s, items, t, pier=None, flyers=(), cap=None, gargoyle=None):
    """Buttress piers with their flying arches, each drawn in its own upright plane and turned round the church.

    `items` [[x, y, degrees], ...] is where each starts on the wall and which way it reaches out. `pier` is a drawn side
    outline [[out, z], ...]. Each flyer: `u0`, `z0` (underside at the wall), `u1`, `z1` (underside at the pier),
    `top0`, `top1` (its sloping top edge), `t`. `cap` {"u", "w", "h", "z"} is a pinnacle; `gargoyle` [z, reach, u].
    """
    for x, y, deg in items:
        start = len(s.verts)
        if pier:
            s.solid([(u, -t / 2, z) for u, z in pier], [(u, t / 2, z) for u, z in pier], "wall")
        for f in flyers:
            w, n = f.get("t", t * 0.7) / 2, f.get("n", 8)
            under = [(f["u0"] + (f["u1"] - f["u0"]) * math.sin(math.pi / 2 * i / n), f["z1"] + (f["z0"] - f["z1"]) * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]
            u0, u1 = f["u0"], f["u1"] + 0.3

            def top(u):
                return f["top0"] + (f["top1"] - f["top0"]) * (u - u0) / (u1 - u0)
            for a, b in zip(under, under[1:]):  # strips, so that every face stays convex
                k = len(s.verts)
                s.verts += [(u, v, z) for v in (-w, w) for u, z in (a, b, (b[0], top(b[0])), (a[0], top(a[0])))]
                s.faces += [(k, k + 1, k + 2, k + 3), (k + 4, k + 7, k + 6, k + 5), (k, k + 4, k + 5, k + 1)]
                s.mats += ["wall"] * 3
            q = w + 0.09  # the coping, whose channel carries the roof's rain to the gargoyle
            s.solid([(u, v, top(u) - 0.12) for u, v in ((u0, -q), (u1, -q), (u1, q), (u0, q))],
                    [(u, v * 0.6, top(u) + 0.2) for u, v in ((u0, -q), (u1, -q), (u1, q), (u0, q))], "wall")
        if cap:
            _spirelet(s, cap["u"], 0, cap["z"], cap["w"], cap["h"])
        if gargoyle:
            z, reach, u = gargoyle
            s.solid([(u, -0.2, z), (u, 0.2, z), (u, 0.2, z + 0.45), (u, -0.2, z + 0.45)],
                    [(u + reach, -0.1, z + 0.2), (u + reach, 0.1, z + 0.2), (u + reach, 0.1, z + 0.45), (u + reach, -0.1, z + 0.45)], "wall")
        _turned(s, start, (x, y), deg)


@_g()
def ndame_tower_corners(s, box, size, z0, z1, pins, strips=3):
    """The four corner buttresses of a tower: square piers with slender shafts, crockets up their edges, and small
    gables and pinnacles on top. `box` [x0, y0, x1, y1] is the tower's outside, `size` a pier's width."""
    x0, y0, x1, y1 = box
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1)):
        ax, ay, r = cx + sx * size, cy + sy * size, 0.17
        s.box(min(cx, ax), min(cy, ay), z0, max(cx, ax), max(cy, ay), z1, "wall")
        s.box(min(cx, ax) - 0.12, min(cy, ay) - 0.12, z1 - 0.01, max(cx, ax) + 0.12, max(cy, ay) + 0.12, z1 + 0.35, "wall")
        for i in range(strips + 1):  # shafts on both outside faces
            f = size * i / strips
            for x, y in {(cx + sx * f, cy), (cx, cy + sy * f)}:
                _spun(s, x, y, [(r, z0), (r, z1 - 0.3), (r * 1.9, z1 + 0.02)])
        for k in range(int((z1 - 48) / 1.6)):
            z = 48 + 1.6 * k
            _knob(s, cx - sx * 0.1, cy - sy * 0.1, z, 0.16, -sx * 0.7, -sy * 0.7)
            _knob(s, ax, cy - sy * 0.12, z, 0.14, 0, -sy)
            _knob(s, cx - sx * 0.12, ay, z, 0.14, -sx, 0)
        for x, y in ((cx + sx * size * 0.22, cy + sy * size * 0.22), (cx + sx * size * 0.78, cy + sy * size * 0.22), (cx + sx * size * 0.22, cy + sy * size * 0.78)):
            _spirelet(s, x, y, z1 + 0.33, size * 0.36, pins)


@_g()
def ndame_moldings(s, items):
    """String courses, eaves and copings along paths: `path`, `z`, `out`, `h`, `closed`, `off` (the wall's half thickness)."""
    for i in items:
        o, h, b = i["out"], i["h"], i.get("off", 0)
        prof = [(b - 0.05, 0), (b + o * 0.3, 0), (b + o, h * 0.5), (b + o, h * 0.8), (b - 0.05, h)]
        s.sweep(prof, [(p[0], p[1], i["z"]) for p in i["path"]], "wall", closed=i.get("closed", False))


@_g()
def ndame_balustrades(s, items):
    """Pierced parapets between a plinth and a rail: `path`, `z`, `h`, `pitch`, `t`, `fine` (small arches cut in a plate)."""
    for i in items:
        z, h, t = i["z"], i["h"], i.get("t", 0.2)
        for a, b in zip(i["path"], i["path"][1:]):
            start, length = len(s.verts), math.dist(a, b)
            n = max(1, round(length / i.get("pitch", 0.8)))
            p = length / n
            if i.get("fine"):
                holes = [_arch(p * (k + 0.5), p * 0.68, z + h * 0.18, z + h * 0.52, z + h * 0.8, 1) for k in range(n)]
                _plate(s, [[(0, z), (length, z), (length, z + h), (0, z + h)]] + holes, -t / 2, t / 2)
            else:
                s.box(0, -t * 0.6, z, length, t * 0.6, z + h * 0.16, "wall")
                s.box(0, -t * 0.6, z + h * 0.84, length, t * 0.6, z + h, "wall")
                q = t * 0.42
                for k in range(n):
                    _bar4(s, p * (k + 0.5), 0, z + h * 0.15, z + h * 0.85, q)
            _place(s, start, a, b)


@_g()
def ndame_gables(s, items):
    """Steep crocketed gables over windows, portals and fronts: `a`, `b` (outside on the right), `z`, `h`, `t`, `eyes`
    [[along from the middle, up, r], ...], `lobes`, `edge` (the raised rim), `crockets` (their spacing), `bare` (the rim alone)."""
    for i in items:
        start, w = len(s.verts), math.dist(i["a"], i["b"])
        z, h, t, e = i["z"], i["h"], i.get("t", 0.3), i.get("edge", 0.16)
        if not i.get("bare"):
            _plate(s, [[(0, z), (w, z), (w / 2, z + h)]] + [_foil(w / 2 + x, z + up, r, i.get("lobes", 3)) for x, up, r in i.get("eyes", ())], -t / 2, t / 2)
        d, q = math.hypot(w / 2, h), t / 2 + e / 2
        for sx in (0, 1):
            fx, nx, nz = w * sx, h / d * (1 if sx else -1), w / 2 / d
            ends = [(fx, -q, z), (w / 2, -q, z + h), (w / 2, q, z + h), (fx, q, z)]
            s.solid(ends, [(x + nx * e, y, zz + nz * e) for x, y, zz in ends], "wall")
            n = int(d / i.get("crockets", 1.2))
            for k in range(1, n):
                _knob(s, fx + (w / 2 - fx) * k / n + nx * e, 0, z + h * k / n + nz * e, e * 0.9, -1 if not sx else 1, 0)
        _spun(s, w / 2, 0, [(e * 0.6, z + h), (e * 0.7, z + h + e * 2), (e * 1.8, z + h + e * 3.4), (e * 0.6, z + h + e * 4.6), (0.01, z + h + e * 6)], 5)
        _place(s, start, i["a"], i["b"])


# ---------------------------------------------------------------- statues, galleries, portals

def _figure(s, x, y, z, h, deg=-90, sides=6, mat="wall", crown=False):
    """A plain draped stand-in for a statue, h meters tall: robe, shoulders, neck and head, crowned for a king."""
    start = len(s.verts)
    body = [(0.165, 0), (0.125, 0.45), (0.15, 0.7), (0.115, 0.785), (0.048, 0.825), (0.066, 0.9)]
    top = [(0.06, 0.945), (0.074, 1.0), (0.0, 0.985)] if crown else [(0.055, 0.965), (0.0, 1.0)]
    if h < 1.7:  # small ones keep only the main shape
        body = [(0.16, 0), (0.125, 0.4), (0.155, 0.72), (0.05, 0.82), (0.075, 0.9)]
        top = [(0.0, 1.0)]
    _spun(s, 0, 0, [(max(r, 0.004) * h, z + k * h) for r, k in body + top], sides if h < 1.7 else 8, mat)
    if h >= 1.7:  # eight sides, every other one drawn in: the folds of the robe
        for k in range(3):
            for i in range(1, 8, 2):
                vx, vy, vz = s.verts[start + 8 * k + i]
                s.verts[start + 8 * k + i] = (vx * (0.74, 0.8, 0.95)[k], vy * (0.74, 0.8, 0.95)[k], vz)
    s.verts[start:] = [(vx * (0.7 if vz < z + 0.82 * h else 1), vy, vz) for vx, vy, vz in s.verts[start:]]
    if h >= 1.9:  # the forearms, held before the chest
        k = len(s.verts)
        s.verts += [(u * h, v * h, z + c * h) for u, v, c in ((0.02, -0.12, 0.6), (0.02, 0.12, 0.6), (0.135, 0.03, 0.63), (0.11, 0, 0.54), (0.135, -0.03, 0.63))]
        for f in ((k, k + 3, k + 4), (k + 3, k + 1, k + 2), (k + 3, k + 2, k + 4), (k, k + 4, k + 2, k + 1)):
            s.wraps[len(s.faces)] = {i: (s.verts[i][1], s.verts[i][2]) for i in f}
            s.faces.append(f)
            s.mats.append(mat)
    _turned(s, start, (x, y), deg)


@_g()
def ndame_statues(s, items, plinth=0.0, crown=False):
    """Standing figures as plain stand-ins: [[x, y, z, height, degrees it faces], ...], on blocks `plinth` tall."""
    for x, y, z, h, deg in items:
        if plinth:
            q = 0.22 * h
            s.box(x - q, y - q, z, x + q, y + q, z + plinth, "wall")
        _figure(s, x, y, z + plinth, h, deg, crown=crown)


@_g()
def ndame_beasts(s, items):
    """Crouching carved beasts looking out over a parapet, as plain stand-ins: [[x, y, z, height, degrees], ...]."""
    for x, y, z, h, deg in items:
        start = len(s.verts)
        ring = ((-0.3, 0.24, 0), (0.18, 0.26, 0), (0.05, 0.22, 0.45), (0.3, 0.13, 0.62), (0.42, 0.1, 0.9), (0.1, 0.1, 1.0))
        s.verts += [(u * h + d * 0.2 * h, v * w * h, z + r * h) for u, w, r in ring for d, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for k in range(len(ring) - 1):
            for i in range(4):
                f = (start + 4 * k + i, start + 4 * k + (i + 1) % 4, start + 4 * k + 4 + (i + 1) % 4, start + 4 * k + 4 + i)
                s.wraps[len(s.faces)] = {v: (s.verts[v][0] + s.verts[v][1], s.verts[v][2]) for v in f}
                s.faces.append(f)
        s.faces.append(tuple(range(start + 4 * len(ring) - 4, start + 4 * len(ring))))
        for v in (-1, 1):  # folded wings
            k = len(s.verts)
            s.verts += [(-0.05 * h, v * 0.2 * h, z + 0.35 * h), (-0.5 * h, v * 0.34 * h, z + 0.25 * h), (-0.3 * h, v * 0.4 * h, z + 0.95 * h), (0.05 * h, v * 0.24 * h, z + 0.65 * h)]
            s.faces.append((k, k + 1, k + 2, k + 3))
        s.mats += ["wall"] * (len(s.faces) - len(s.mats))
        _turned(s, start, (x, y), deg)


@_g()
def ndame_galleries(s, items):
    """Rows of arches on slender columns, standing before a wall or free: the kings' gallery, the great open gallery.

    Each: `path` (outside on the right), `z`, `spring`, `head`, `top`, `pitch`, `t`, `column` (radius), `eyes` [z, r]
    holes between the arches, `figure` (height of a stand-in statue in each arch, 0 for none), `inset`.
    """
    for i in items:
        z, spring, t, r = i["z"], i["spring"], i["t"], i["column"]
        for a, b in zip(i["path"], i["path"][1:]):
            start, length = len(s.verts), math.dist(a, b)
            n = max(1, round(length / i["pitch"]))
            p = length / n
            line = [(0, spring)]
            for k in range(n):
                line += _arch(p * (k + 0.5), p - 2.4 * r, spring, spring, i["head"], i.get("n", 3))
            holes = [_foil(p * k, i["eyes"][0], i["eyes"][1], 3, 2) for k in range(1, n)] if i.get("eyes") else []
            _plate(s, [line + [(length, spring), (length, i["top"]), (0, i["top"])]] + holes, -t / 2, t / 2)
            for k in range(n + 1):
                x = min(max(p * k, r), length - r)
                _spun(s, x, 0, [(r * 1.6, z), (r, z + r * 2.4), (r, spring - r * 4), (r * 1.8, spring + 0.01)], 5)
                if k < n and i.get("figure"):
                    _figure(s, p * (k + 0.5), i.get("inset", 0.4), z, i["figure"])
            for x in i.get("clusters", ()):  # bundled shafts where a buttress runs on through the gallery
                q, d = i["cluster_w"] / 2, t / 2 + 0.16
                s.box(x - q, -d, z, x + q, d, i["top"] - 0.01, "wall")
                for f in (-1, -0.33, 0.33, 1):
                    _spun(s, x + q * f, -d, [(0.24, z), (0.15, z + 0.4), (0.15, spring - 0.6), (0.3, spring - 0.02)], 6)
                    _spun(s, x + q * f, -d, [(0.13, spring), (0.13, i["top"] - 0.5), (0.24, i["top"] - 0.03)], 6)
            _place(s, start, a, b)


@_g()
def ndame_portals(s, items):
    """Deep portals: arches stepping inward, a carved head over the doors, figures on the jambs (all plain stand-ins).

    Each: `a`, `b` the wall's outside line, `at` along it, `w`, `spring`, `head` (the outermost arch, which the wall leaves
    open), `depth`, `orders`, `door` [w, lintel height], `post` (middle post with its figure), `figures` [z, height] on the
    jambs, `rows` of small figures over the doors, `lumps` (small figures round each arch), `leaves`, `z0`;
    `cut` [w, spring, head] is one wide pointed doorway instead of the flat-topped one;
    `arches` or `doors` false leaves that half out, for doors that changed under arches that did not.
    """
    for o in items:
        start, at, w, n, z0 = len(s.verts), o["at"], o["w"], o["orders"], o.get("z0", 0.0)
        dw, lintel = o["door"]
        step, back = (w - dw) / 2 / n, o["depth"] / n

        def ring(k):
            return _arch(at, w - 2 * step * k, z0, o["spring"], o["head"] - step * k, 7)
        for k in range(n if o.get("arches", True) else 0):
            _plate(s, [ring(k) + ring(k + 1)[::-1]], back * (k + 0.5), o["depth"] + 0.3, SHADE, back=False)
            r = step * 0.36
            mid = _arch(at, w - 2 * step * (k + 0.5), z0, o["spring"], o["head"] - step * (k + 0.5), o.get("lumps", 6))[1:-1]
            for (x0, h0), (x1, h1) in zip(mid, mid[1:]):  # seated figures leaning along the arch
                up = 1 if (x0 + x1) / 2 < at else -1
                (x0, h0), (x1, h1) = ((x0, h0), (x1, h1))[::up]
                long, j0, yy = math.dist((x0, h0), (x1, h1)), len(s.verts), back * (k + 0.5) - r * 0.15
                ux, uz = (x1 - x0) / long, (h1 - h0) / long
                for f, q in ((0.06, 1.0), (0.5, 0.8), (0.62, 0.95), (0.7, 0.4), (0.8, 0.5), (0.95, 0.12)):
                    s.verts += [(x0 + ux * long * f + uz * q * r * c, yy - q * r * d, h0 + uz * long * f - ux * q * r * c) for c, d in ((-1, 0), (-0.5, 0.9), (0.5, 0.9), (1, 0))]
                for m in range(5):
                    for v in range(3):
                        face = (j0 + 4 * m + v, j0 + 4 * m + v + 1, j0 + 4 * m + v + 5, j0 + 4 * m + v + 4)
                        s.wraps[len(s.faces)] = {i: (s.verts[i][0] + s.verts[i][1], s.verts[i][2]) for i in face}
                        s.faces.append(face if up > 0 else face)
                        s.mats.append("wall")
            for sx in (-1, 1):
                x, y = at + sx * (w / 2 - step * (k + 0.5)), back * (k + 0.5) - 0.12
                _spun(s, x, y, [(min(0.12, step * 0.3), z0), (min(0.12, step * 0.3), o["spring"])], 5)
                if o.get("figures") and k:
                    fz, fh = o["figures"]
                    _spun(s, x, y - 0.16, [(0.1, z0 + fz - 0.45), (0.3, z0 + fz - 0.05), (0.3, z0 + fz), (0.01, z0 + fz)], 5)
                    _figure(s, x, y - 0.18, z0 + fz, fh)
                    _spun(s, x, y - 0.16, [(0.01, z0 + fz + fh + 0.1), (0.3, z0 + fz + fh + 0.08), (0.32, z0 + fz + fh + 0.3), (0.05, z0 + fz + fh + 0.75)], 5)
        if not o.get("doors", True):
            _place(s, start, o["a"], o["b"])
            continue
        y = o["depth"] - 0.25
        head = _arch(at, dw + 0.02, lintel, o["spring"], o["head"] - step * n, 7) if lintel < o["spring"] else None
        if head is None:  # the lintel lies above the springing: cut the arch there
            full = [p for p in _arch(at, dw + 0.02, z0, o["spring"], o["head"] - step * n, 14) if p[1] > lintel]
            head = [(2 * at - full[-1][0], lintel)] + full + [(full[-1][0], lintel)]
        cut = o.get("cut")  # one wide pointed doorway [w, spring, head] cut up into the carved field
        if cut:
            _plate(s, [_arch(at, dw + 0.02, z0, o["spring"], o["head"] - step * n, 7) + _arch(at, cut[0], z0, cut[1], cut[2], 6)[::-1]], y, y + 0.5, SHADE)
            _leaves(s, {"at": at, "w": cut[0], "sill": z0, "spring": cut[1], "head": cut[2], "leaves": 2, "n": 6}, y + 0.12)
        else:
            s.prism(head, y, y + 0.5, SHADE)
        rows, room = o.get("rows", 2), o["head"] - step * n - lintel
        for j in range(rows):
            z = lintel + 0.12 + room * 0.27 * j
            half = max((x - at for x, zz in head if zz >= z + room * 0.2), default=0.5) - 0.15
            s.box(at - half, y - 0.16, z - 0.1, at + half, y + 0.05, z, "wall")
            m = max(2, round(half * 2 / (room * 0.13)))
            for k in range(m):
                _figure(s, at - half + 2 * half * (k + 0.5) / m, y - 0.03, z, room * 0.22, sides=5)
        z = lintel + 0.12 + room * 0.27 * rows
        _figure(s, at, y - 0.03, z, room * 0.4)
        for sx in (-1, 1):
            _figure(s, at + sx * room * 0.2, y - 0.02, z, room * 0.24, sides=5)
        bar = o.get("post", 0)
        if bar:
            s.box(at - bar / 2, y - 0.1, z0, at + bar / 2, y + 0.4, lintel + 0.02, "wall")
            _figure(s, at, y - 0.32, z0 + 1.6, (lintel - z0) * 0.5)
            s.box(at - bar / 2 - 0.05, y - 0.62, z0, at + bar / 2 + 0.05, y - 0.08, z0 + 1.6, "wall")
        parts = [] if cut else [(-1, 0), (0, 1)] if bar else [(-1, 1)]
        for lo, hi in parts:
            x0, x1 = at + lo * dw / 2 + (bar / 2 if lo == 0 else 0), at + hi * dw / 2 - (bar / 2 if hi == 0 else 0)
            _leaves(s, {"at": (x0 + x1) / 2, "w": x1 - x0, "sill": z0, "head": lintel, "top": "flat", "leaves": o.get("leaves", 2 if not bar else 1)}, y + 0.12)
        _place(s, start, o["a"], o["b"])


# ---------------------------------------------------------------- roofs and spires

@_g("roof")
def ndame_lead_roofs(s, items, seams=0):
    """Steep lead roofs along lines: `from`, `to` [x, y], `half` (width either side), `z` (eaves), `ridge` (height), `hip`
    [[x, y], ...] the eaves round a rounded end past `to`, counter-clockwise, `run` hips both ends of a straight roof, `crest` (spacing of a lead crest along the ridge)."""
    for i in items:
        (x0, y0), (x1, y1), h, z, r = i["from"], i["to"], i["half"], i["z"], i["ridge"]
        d = math.dist((x0, y0), (x1, y1))
        c, n = (x1 - x0) / d, (y1 - y0) / d

        def side(x, y, k):
            return (x + n * h * k, y - c * h * k, z)
        faces = [[side(x0, y0, 1), side(x1, y1, 1), (x1, y1, r), (x0, y0, r)], [side(x1, y1, -1), side(x0, y0, -1), (x0, y0, r), (x1, y1, r)]]
        if i.get("run"):  # hipped at both ends, the eaves reaching `run` past the ridge
            e = i["run"]
            corner = [(x0 - c * e + n * h, y0 - n * e - c * h, z), (x1 + c * e + n * h, y1 + n * e - c * h, z),
                      (x1 + c * e - n * h, y1 + n * e + c * h, z), (x0 - c * e - n * h, y0 - n * e + c * h, z)]
            a, b = (x0, y0, r), (x1, y1, r)
            faces = [[corner[0], corner[1], b, a], [corner[1], corner[2], b], [corner[2], corner[3], a, b], [corner[3], corner[0], a]]
        if i.get("hip"):
            ends = [side(x1, y1, 1)] + [(*p, z) for p in i["hip"]] + [side(x1, y1, -1)]
            faces += [[a, b, (x1, y1, r)] for a, b in zip(ends, ends[1:])]
        for f in () if i.get("crest_only") else faces:
            a = len(s.verts)
            s.verts += f
            s.faces.append(tuple(range(a, a + len(f))))
            s.mats.append("roof")
        if not i.get("crest_only"):
            s.rod((x0, y0, r), (x1, y1, r), 0.16, "roof", 6)
        for k in range(1, int(d / i["crest"])) if i.get("crest") else ():
            x, y = x0 + c * i["crest"] * k, y0 + n * i["crest"] * k
            _spun(s, x, y, [(0.11, r + 0.68), (0.01, r + 1.02)], 4, "#4a5156")
        if i.get("crest"):  # the pierced lead band under the points, seen as one dark strip
            q = 0.025
            foot = [(x0 + c * e + n * q * k, y0 + n * e - c * q * k) for e, k in ((0.05, 1), (d - 0.05, 1), (d - 0.05, -1), (0.05, -1))]
            s.solid([(*p, r + 0.1) for p in foot], [(*p, r + 0.72) for p in foot], "#4a5156")


@_g("roof")
def ndame_dormers(s, items, w=1.2, h=1.7, roof=1.4):
    """Small lead-covered dormers with a dark opening and a steep roof: [[x, y, z, degrees it faces], ...]."""
    for x, y, z, deg in items:
        start = len(s.verts)
        s.box(-2.2, -w / 2, z, 0, w / 2, z + h, "roof")
        k, a = len(s.verts), w / 2 + 0.12
        s.verts += [(0.12, -a, z + h), (0.12, a, z + h), (-1.9, a, z + h), (-1.9, -a, z + h), (-0.5, 0, z + h + roof)]
        s.faces += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4), (k, k + 3, k + 2, k + 1)]
        k = len(s.verts)
        s.verts += [(0.02, -w * 0.3, z + 0.35), (0.02, w * 0.3, z + 0.35), (0.02, w * 0.3, z + h * 0.7), (0.02, 0, z + h * 0.94), (0.02, -w * 0.3, z + h * 0.7)]
        s.faces.append((k, k + 1, k + 2, k + 3, k + 4))
        s.mats += ["roof"] * 5 + [GLASS]
        _turned(s, start, (x, y), deg)


def _beam(s, p, q, w):
    """A square timber from p to q."""
    s.rod(p, q, w * 0.707, "wood", 4)
    del s.faces[-6:-4], s.mats[-2:]  # its ends are buried in other timbers


@_g("wood")
def ndame_trusses(s, items, size=0.3):
    """The oak roof frame: a row of trusses (tie beam, two rafters, king post, collar) from `from` to `to`, `count` of them."""
    for i in items:
        (x0, y0), (x1, y1), h, z, r, m = i["from"], i["to"], i["half"], i["z"], i["ridge"], i["count"]
        d = math.dist((x0, y0), (x1, y1))
        c, n = (x1 - x0) / d, (y1 - y0) / d
        for k in range(m):
            f = (k + 0.5) / m
            x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f

            def at(u, zz):
                return (x + n * h * u, y - c * h * u, zz)
            _beam(s, at(-0.96, z + 0.2), at(0.96, z + 0.2), size)
            _beam(s, at(0, z + 0.2), at(0, r - 0.5), size)
            for sx in (-1, 1):
                _beam(s, at(0.95 * sx, z + 0.25), at(0.02 * sx, r - 0.4), size * 0.85)
            for u in (0.5,):
                _beam(s, at(-0.95 * (1 - u), z + (r - z) * u), at(0.95 * (1 - u), z + (r - z) * u), size * 0.8)


@_g("roof", "wall")
def ndame_spire(s, stages, sides=8, turn=22.5, mat="roof"):
    """A lead-covered timber spire over the crossing, drawn from the bottom up as `stages`.

    kind "skirt" {z0, z1, r0, r1}: a plain tapering drum. "open" {z0, z1, r0, r1, "post", "arch": [spring, head], "gable",
    "pins": height of the corner pinnacles, "rail"}: posts with an arch, a gable and a pinnacle on every side.
    "needle" {z0, z1, r0, "crockets"}: the point. "cross" {z, h, "bird"}: cross and weathercock. r is to the corners.
    """
    def ring(r):
        return [(r * math.cos(math.radians(turn + 360 * i / sides)), r * math.sin(math.radians(turn + 360 * i / sides))) for i in range(sides)]
    for g in stages:
        kind = g["kind"]
        if kind == "skirt":
            s.solid([(x, y, g["z0"]) for x, y in ring(g["r0"])], [(x, y, g["z1"]) for x, y in ring(g["r1"])], mat)
        elif kind == "needle":
            low, k = ring(g["r0"]), len(s.verts)
            s.verts += [(x, y, g["z0"]) for x, y in low] + [(0, 0, g["z1"])]
            s.faces += [(k + i, k + (i + 1) % sides, k + sides) for i in range(sides)] + [tuple(range(k, k + sides))[::-1]]
            s.mats += [mat] * (sides + 1)
            for x, y in low:
                m = g.get("crockets", 0)
                for j in range(1, m):
                    f = 1 - j / m
                    _knob(s, x * f, y * f, g["z0"] + (g["z1"] - g["z0"]) * j / m, 0.16 + 0.12 * f, x / g["r0"], y / g["r0"], mat)
        elif kind == "open":
            low, high = ring(g["r0"]), ring(g["r1"])
            for i in range(sides):
                a, b = low[i], low[(i + 1) % sides]
                start, w, p = len(s.verts), math.dist(a, b), g["post"]
                spring, head = g["arch"]
                m = g.get("lancets", 1)
                lw = (w - p * (m + 1)) / m
                base = [(0, g["z0"])]
                for j in range(m):
                    base += _arch(p + lw / 2 + j * (lw + p), lw, g["z0"], spring, head, 3)
                _plate(s, [base + [(w, g["z0"]), (w, g["z1"]), (0, g["z1"])]], 0.02, 0.02 + p * 0.8, mat, back=False)
                if g.get("gable"):
                    _plate(s, [[(w * 0.04, g["z1"] - g["gable"] * 0.25), (w * 0.96, g["z1"] - g["gable"] * 0.25), (w / 2, g["z1"] + g["gable"])]], -0.14, 0.012, mat)
                if g.get("rail"):
                    s.box(0, -0.1, g["z0"] + g["rail"] - 0.12, w, -0.01, g["z0"] + g["rail"], mat)
                    for j in range(1, 4):
                        _bar4(s, w * j / 4, -0.05, g["z0"], g["z0"] + g["rail"] - 0.1, 0.05, mat)
                _place(s, start, a, b)
            for (x, y), (u, v) in zip(low, high):  # taper to the top ring
                if g.get("pins"):
                    _spirelet(s, x * 1.03, y * 1.03, g["z0"] + (g["z1"] - g["z0"]) * 0.55, g["post"] * 1.5, g["pins"], mat)
            s.solid([(x * 0.99, y * 0.99, g["z1"] - 0.25) for x, y in low], [(x, y, g["z1"] + 0.02) for x, y in high], mat)
            s.tube(0, 0, g["z0"] - 0.05, g["z1"] - 0.1, g["post"] * 0.7, mat, 6)
        else:
            z, h, w = g["z"], g["h"], g.get("w", 0.12)
            s.lathe(0, 0, [(0.12, z - 0.4), (0.45, z), (0.12, z + 0.4)], mat, 8)
            s.box(-w / 2, -w / 2, z, w / 2, w / 2, z + h, mat)
            s.box(-w / 2, -h * 0.26, z + h * 0.58, w / 2, h * 0.26, z + h * 0.58 + w, mat)
            if g.get("bird"):
                s.prism([(-0.55, z + h + 0.55), (-0.15, z + h + 0.1), (0.15, z + h + 0.1), (0.3, z + h + 0.45), (0.5, z + h + 0.75), (0.3, z + h + 0.8), (0.1, z + h + 0.45), (-0.3, z + h + 0.75)], -0.05, 0.05, mat)
                s.box(-0.03, -0.03, z + h - 0.01, 0.03, 0.03, z + h + 0.15, mat)


# ---------------------------------------------------------------- plain surfaces and furniture

@_g("wall", "roof")
def ndame_slabs(s, items, mat="wall"):
    """Floors, terraces and lean-to roofs: `pts` [[x, y, z], ...] the top surface and `t` its thickness below."""
    for i in items:
        s.solid([(x, y, z - i["t"]) for x, y, z in i["pts"]], [tuple(p) for p in i["pts"]], mat)


@_g("wall", "roof")
def ndame_ring_roof(s, inner, outer, z_in, z_out, t=0.2, mat="roof"):
    """A sloping terrace between two paths with the same number of points, high at `inner`: the aisle and gallery roofs."""
    n, a = len(inner), len(s.verts)
    s.verts += [(x, y, z) for ring, z in ((inner, z_in), (outer, z_out), (outer, z_out - t), (inner, z_in - t)) for x, y in ring]
    for k in range(n - 1):
        s.faces += [(a + r * n + k, a + r * n + k + 1, a + (r + 1) % 4 * n + k + 1, a + (r + 1) % 4 * n + k) for r in range(4)]
    s.faces += [tuple(a + r * n + k for r in range(4)) for k in (0, n - 1)]
    s.mats += [mat] * (len(s.faces) - len(s.mats))


@_g("wood")
def ndame_stalls(s, runs, z=0.0, h=4.2):
    """Carved choir stalls: two rows of seats, a paneled back and a canopy. `runs` [[a, b], ...], the wall on the right."""
    for a, b in runs:
        start, length = len(s.verts), math.dist(a, b)
        s.box(0, 0.05, z, length, 0.2, z + h, "wood")
        s.box(0, 0.19, z, length, 1.0, z + 0.42, "wood")
        s.box(0, -0.02, z + h - 0.3, length, 0.95, z + h - 0.02, "wood")
        s.box(0, 1.6, z, length, 2.3, z + 0.2, "wood")
        n = round(length / 0.75)
        for k in range(n + 1):
            x = length * k / n
            s.box(x - 0.04, 0.18, z + 0.4, x + 0.04, 0.85, z + 1.15, "wood")
            if k < n:
                s.box(x + 0.12, 0.17, z + 1.5, x + length / n - 0.12, 0.24, z + h - 0.7, "#6a4a30")
        _place(s, start, a, b)


@_g("wood")
def ndame_chairs(s, blocks, z=0.0, row=0.95):
    """Rows of light wooden chairs facing east, each row drawn as a seat and a back: `blocks` [[x0, y0, x1, y1], ...]."""
    for x0, y0, x1, y1 in blocks:
        for k in range(int((x1 - x0) / row)):
            x = x0 + row * (k + 0.5)
            s.box(x, y0, z + 0.38, x + 0.42, y1, z + 0.45, "wood")
            s.box(x - 0.04, y0, z + 0.6, x - 0.005, y1, z + 0.88, "wood")
        for y in (y0 + 0.3, y1 - 0.36):
            s.box(x0 + 0.1, y, z, x1 - 0.2, y + 0.06, z + 0.1, "wood")
            for k in range(int((x1 - x0) / row)):
                x = x0 + row * (k + 0.5)
                _bar4(s, x - 0.02, y + 0.03, z + 0.05, z + 0.7, 0.03, "wood")


@_g("wall")
def ndame_inlay(s, areas, size=0.7, z=0.006):
    """Dark squares set cornerwise in a pale floor, a chessboard turned by 45 degrees: `areas` [[x0, y0, x1, y1, z], ...]."""
    d = size / math.sqrt(2)
    for x0, y0, x1, y1, floor in areas:
        nx, ny = int((x1 - x0) / (2 * d)), int((y1 - y0) / (2 * d))
        for i in range(nx):
            for j in range(ny):
                x, y = (x0 + x1) / 2 + (i - (nx - 1) / 2) * 2 * d, (y0 + y1) / 2 + (j - (ny - 1) / 2) * 2 * d
                a = len(s.verts)
                s.verts += [(x - d, y, floor + z), (x, y - d, floor + z), (x + d, y, floor + z), (x, y + d, floor + z)]
                s.faces.append((a, a + 1, a + 2, a + 3))
                s.mats.append("wall")


@_g("metal")
def ndame_lamps(s, items, r=0.8, top=9.6):
    """Gilt ring lamps on a rod, with a circle of small lights: `items` [[x, y, z], ...]."""
    for x, y, z in items:
        _spun(s, x, y, [(r, z), (r + 0.05, z + 0.12), (r, z + 0.24), (r - 0.05, z + 0.12), (r, z)], 9, "metal")
        _spun(s, x, y, [(0.02, z + 1.0), (0.02, top)], 3, "metal")
        for i in range(4):
            a = 2 * math.pi * i / 4
            c, n = x + r * math.cos(a), y + r * math.sin(a)
            s.rod((c, n, z + 0.2), (x, y, z + 1.02), 0.015, "metal", 3)
            _spun(s, c, n, [(0.05, z + 0.23), (0.06, z + 0.36), (0.01, z + 0.44)], 4, "~#ffe0a0")


@_g("metal")
def ndame_bowl_altar(s, w, h, steps=2):
    """The altar of 2024: a low bronze bowl under a flat table, on round-cornered pale steps."""
    for k in range(steps):
        a = w * 0.95 + 0.45 * (steps - k)
        s.box(-a * 0.7, -a, 0.15 * k, a * 0.7, a, 0.15 * (k + 1), "#ddd6c8")
    z = 0.15 * steps
    s.lathe(0, 0, [(0.35, z), (0.75, z + h * 0.18), (w * 0.4, z + h * 0.5), (w * 0.48, z + h * 0.8), (w * 0.5, z + h)], "metal", 16)


@_g("wall")
def ndame_high_altar(s, cross=5.0):
    """The old high altar with its marble group and gold cross, as plain stand-ins."""
    s.box(-0.7, -2.0, 0, 0.7, 2.0, 1.1, "wall")
    s.box(-0.8, -2.15, 1.1, 0.75, 2.15, 1.22, "wall")
    s.box(0.7, -2.6, 0, 1.9, 2.6, 1.7, "wall")
    _figure(s, 1.3, 0, 1.7, 2.3, 180, 8)
    s.solid([(0.7, -0.9, 2.0), (1.2, -0.9, 2.0), (1.2, 0.8, 2.3), (0.7, 0.8, 2.3)], [(0.8, -0.85, 2.3), (1.1, -0.85, 2.3), (1.1, 0.75, 2.65), (0.8, 0.75, 2.65)], "wall")
    for sy in (-1, 1):
        _figure(s, 1.3, sy * 2.0, 1.7, 1.6, 180, 6)
    s.box(1.75, -0.09, 1.69, 1.87, 0.09, 1.7 + cross, "#c79a3e")
    s.box(1.75, -cross * 0.24, 1.7 + cross * 0.66, 1.87, cross * 0.24, 1.7 + cross * 0.66 + 0.18, "#c79a3e")


@_g("wood")
def ndame_pulpit(s, h=2.2):
    """A carved eight-sided pulpit on a post, with a spired sounding board above and a stair behind."""
    s.tube(0, 0, 0, h, 0.35, "wood", 8)
    s.tube(0, 0, h - 0.4, h, 0.4, "wood", 8, 0.95)
    s.tube(0, 0, h - 0.01, h + 1.1, 0.95, "wood", 8)
    s.tube(0, 0, h + 1.09, h + 1.22, 1.05, "wood", 8)
    s.box(-0.5, -1.05, h, 0.5, -0.9, h + 3.3, "wood")
    s.tube(0, 0, h + 3.2, h + 3.6, 1.2, "wood", 8)
    s.tube(0, 0, h + 3.59, h + 6.2, 0.8, "wood", 8, 0.05)
    for k in range(9):
        s.box(0.95 + 0.27 * k, -1.0, 0, 1.24 + 0.27 * k, -0.1, h - 0.24 * k, "wood")


@_g("wood")
def ndame_organ(s, a, b, z, h, d=1.6, towers=5, loft=0.6):
    """The great organ on its loft: a case of round pipe towers with flat fields of pipes between them."""
    start, w = len(s.verts), math.dist(a, b)
    s.box(0, -d - 0.8, z - loft, w, 0, z, "wood")
    s.box(0, -d - 0.8, z - 0.01, w, -d - 0.68, z + 1.0, "wood")
    s.box(0.3, -d, z - 0.01, w - 0.3, 0, z + h * 0.35, "wood")
    s.box(0.3, -d * 0.5, z + h * 0.34, w - 0.3, 0, z + h * 0.8, "wood")
    p = (w - 0.6) / towers
    for i in range(towers):
        cx, tall = 0.3 + p * (i + 0.5), h * (1.0 if i in (0, towers - 1) else 0.86 if i == towers // 2 else 0.74)
        s.tube(cx, -d + 0.1, z + h * 0.3, z + h * 0.36, p * 0.3, "wood", 10)
        s.tube(cx, -d + 0.1, z + tall - 0.35, z + tall, p * 0.32, "wood", 10)
        for k in range(5):
            u = math.pi * (0.1 + 0.2 * k)
            s.tube(cx - math.cos(u) * p * 0.22, -d + 0.1 - math.sin(u) * p * 0.22, z + h * 0.355, z + tall - 0.34, p * 0.062, "#9a9c9b", 6)
        if i:
            for k in range(6):
                s.tube(cx - p / 2 - p * 0.17 + p * 0.068 * k, -d * 0.62, z + h * 0.345, z + h * (0.6 + 0.02 * abs(k - 2.5)), p * 0.03, "#9a9c9b", 5)
    _place(s, start, a, b)
