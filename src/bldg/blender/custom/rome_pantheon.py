"""The Pantheon, Rome (rome-pantheon): this building's own generators.

Everything is drawn in the model's own frame: the origin is the center of the round room on its floor, y runs toward
the porch, x to the right-hand side of someone walking out (east), z up, meters. Angles round the room are degrees
clockwise from the entrance: 0 the door, 90 east, 180 the apse, 270 west.
Curved walls are cut with Blender booleans; whatever is laid on a surface stands at least 6 mm proud of it.
"""
import math

from ..generators import generator, molding

B = "rome-pantheon"
WHITE, DARK, BRONZE = "#e6e0d2", "#1d1a18", "#4b4a3a"
TAU = 2 * math.pi


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


# ---------------------------------------------------------------- helpers

def _way(deg):
    """The outward direction at an angle round the room."""
    return math.sin(math.radians(deg)), math.cos(math.radians(deg))


def _face_in(s, start, deg, r):
    """What was drawn since `start` facing -y (at y = 0) now stands at `deg`, `r` from the center, facing the center."""
    a, b = _way(deg)
    s.verts[start:] = [(x * b + (r + y) * a, -x * a + (r + y) * b, z) for x, y, z in s.verts[start:]]


def _face_out(s, start, deg, r):
    """The same, facing away from the center."""
    a, b = _way(deg)
    s.verts[start:] = [(-x * b + (r - y) * a, x * a + (r - y) * b, z) for x, y, z in s.verts[start:]]


def _spin(s, start, x, y, turn, z=0):
    """Turn what was drawn since `start` by `turn` radians and move it to (x, y, z)."""
    c, n = math.cos(turn), math.sin(turn)
    s.verts[start:] = [(x + u * c - v * n, y + u * n + v * c, z + w) for u, v, w in s.verts[start:]]


SIDES = {"S": 0, "E": math.pi / 2, "N": math.pi, "W": -math.pi / 2}


def _add_body(s, body, mat, smooth=False):
    first, (verts, faces) = len(s.verts), body
    if smooth:  # soft shading, its two ends flat
        s.wraps.update({len(s.faces) + i: {} for i in range(2, len(faces))})
    s.verts += verts
    s.faces += [tuple(first + i for i in f) for f in faces]
    s.mats += [mat] * len(faces)


def _soft(s, first):
    """Shade every four-sided face drawn since face number `first` smooth: turned and bent stone, at a third of the points."""
    for i in range(first, len(s.faces)):
        if len(s.faces[i]) == 4:
            s.wraps.setdefault(i, {})


def _bracket(s, x0, x1, y0, y1, z0, z1, mat):
    """A bracket under a cornice, open at its back and top, where it runs into the wall and the slab above. y0 is its front."""
    n = len(s.verts)
    s.verts += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y1), (x0, y0), (x1, y0), (x1, y1))]
    s.faces += [(n, n + 3, n + 2, n + 1)] + [(n + i, n + i + 1, n + i + 5, n + i + 4) for i in range(3)]
    s.mats += [mat] * 4


def _crisp(profile, e=0.006):
    """Extra points beside each sharp corner of a closed outline, so smooth shading round the ring keeps its edges."""
    out, n = [], len(profile)
    for i, p in enumerate(profile):
        a, b = profile[i - 1], profile[(i + 1) % n]
        la, lb = math.dist(a, p), math.dist(b, p)
        if min(la, lb) < 1e-6:
            continue
        turn = ((p[0] - a[0]) * (b[0] - p[0]) + (p[1] - a[1]) * (b[1] - p[1])) / (la * lb)
        if turn > 0.85:
            out.append(p)
            continue
        if la > 3 * e:
            out.append((p[0] + (a[0] - p[0]) * e / la, p[1] + (a[1] - p[1]) * e / la))
        out.append(p)
        if lb > 3 * e:
            out.append((p[0] + (b[0] - p[0]) * e / lb, p[1] + (b[1] - p[1]) * e / lb))
    return out


def _ring(s, profile, mat, a0=0, a1=360, n=120, at=(0, 0)):
    """A closed outline [(radius, z), ...] carried round the center from angle a0 to a1, shaded smooth round the curve."""
    profile = _crisp(profile)
    full = a1 - a0 >= 359.99
    turns = [a0 + (a1 - a0) * i / n for i in range(n if full else n + 1)]
    m, start = len(profile), len(s.verts)
    for d in turns:
        a, b = _way(d)
        s.verts += [(at[0] + r * a, at[1] + r * b, z) for r, z in profile]
    along = [0]
    for i in range(m):
        along.append(along[-1] + math.dist(profile[i], profile[(i + 1) % m]))
    k = len(turns)
    for t in range(k if full else k - 1):
        u, d0, d1 = (t + 1) % k, turns[t], turns[(t + 1) % k] + (360 if t == k - 1 else 0)
        for i in range(m):
            j = (i + 1) % m
            r = max(profile[i][0], profile[j][0])
            f = (start + t * m + i, start + t * m + j, start + u * m + j, start + u * m + i)
            s.wraps[len(s.faces)] = {f[0]: (math.radians(d0) * r, along[i]), f[1]: (math.radians(d0) * r, along[i + 1]),
                                     f[2]: (math.radians(d1) * r, along[i + 1]), f[3]: (math.radians(d1) * r, along[i])}
            s.faces.append(f)
            s.mats.append(mat)
    if not full:
        s.faces += [tuple(range(start, start + m)), tuple(range(start + (k - 1) * m, start + k * m))]
        s.mats += [mat, mat]


def _loft(loops):
    """Vertices and faces of a closed body through matching loops of points."""
    n, verts = len(loops[0]), [p for loop in loops for p in loop]
    faces = [tuple(range(n)), tuple(range((len(loops) - 1) * n, len(loops) * n))]
    for k in range(len(loops) - 1):
        faces += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    return verts, faces


def _object(verts, faces):
    import bmesh
    import bpy
    mesh = bpy.data.meshes.new("panth")
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("panth", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _tube_body(r0, r1, z0, z1, n):
    """A round wall as (vertices, faces), before anything is cut out of it."""
    verts, faces = [], []
    for i in range(n):
        a, b = _way(360 * (i + 0.5) / n)
        verts += [(r * a, r * b, z) for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1))]
    for i in range(n):
        j = (i + 1) % n
        faces += [(4 * i + k, 4 * i + (k + 1) % 4, 4 * j + (k + 1) % 4, 4 * j + k) for k in range(4)]
    return verts, faces


def _cut(s, body, cutters, mat, radii=(), paint=None):
    """Cut `cutters` out of `body` (each vertices and faces) and add what is left. Faces lying on one of `radii` round the
    center are shaded smooth and textured round the curve. `paint(center)` may name another material for a face."""
    import bpy
    base, tools = _object(*body), [_object(*c) for c in cutters]
    for t in tools:
        m = base.modifiers.new("cut", "BOOLEAN")
        m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", t
    bpy.context.view_layer.update()
    first = len(s.faces)
    s.blender(base, mat, smooth=False)
    for t in tools:
        mesh = t.data
        bpy.data.objects.remove(t, do_unlink=True)
        bpy.data.meshes.remove(mesh)
    for f in range(first, len(s.faces)):
        pts = [s.verts[i] for i in s.faces[f]]
        if paint:
            s.mats[f] = paint(tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))) or mat
        rs = [math.hypot(p[0], p[1]) for p in pts]
        for r in radii:
            if max(abs(v - r) for v in rs) < 0.004 + r * 0.0012 and max(p[2] for p in pts) - min(p[2] for p in pts) > 0.01:
                t0 = math.atan2(pts[0][0], pts[0][1])
                s.wraps[f] = {i: ((t0 + (math.atan2(p[0], p[1]) - t0 + math.pi) % TAU - math.pi) * r, p[2]) for i, p in zip(s.faces[f], pts)}
                break


def _recess(o, r, grow=0.0, front=None, n=16):
    """The hollow of one recess in the round wall as (vertices, faces). o: `at` (degrees), `w` (width), `back` (how far the
    deepest point is from the center), `head` (height), `plan` "square" or "round", `arch` true for a round-arched head
    (a half dome over a round plan, a barrel vault over a square one), `sill` (0)."""
    h, back, head = o["w"] / 2 + grow, o["back"] + grow, o["head"] + grow
    y0 = math.sqrt(r * r - (o["w"] / 2) ** 2)  # where the recess's side meets the wall
    f = y0 - 1.5 if front is None else front
    z0 = o.get("sill", 0) - (grow if o.get("sill") else 0) - (0 if front is not None or o.get("sill") else 0.5)

    def loop(z, k):
        if o.get("plan") == "round":
            curve = [(-h * k * math.cos(math.pi * i / n), max(f + 0.002, y0 + (back - y0) * k * math.sin(math.pi * i / n))) for i in range(n + 1)]
        else:
            curve = [(-h * k, back), (h * k, back)]
        return [(x, y, z) for x, y in [(-h * k, f), *curve, (h * k, f)]]
    if o.get("arch"):
        spring = head - h
        loops = [loop(z0, 1)] + [loop(spring + h * math.sin(math.pi / 2 * i / 10), max(0.004, math.cos(math.pi / 2 * i / 10))) for i in range(11)]
    else:
        loops = [loop(z0, 1), loop(head, 1)]
    verts, faces = _loft(loops)
    a, b = _way(o["at"])
    return [(x * b + y * a, -x * a + y * b, z) for x, y, z in verts], faces


def _round_plug(r, z0, z1, n=144):
    """A solid cylinder in step with the round wall's facets: cuts a recess's skin back to the wall's own curve."""
    return _loft([[(r * _way(360 * (i + 0.5) / n)[0], r * _way(360 * (i + 0.5) / n)[1], z) for i in range(n)] for z in (z0, z1)])


def _tunnel(x, half, spring, z0, y0, y1, n=12, rise=None):
    """An arched opening through a wall, running along y: round, or flatter with a `rise` less than `half`."""
    out = [(x - half, z0), *[(x - half * math.cos(math.pi * i / n), spring + (rise or half) * math.sin(math.pi * i / n)) for i in range(n + 1)], (x + half, z0)]
    return _loft([[(u, y, z) for u, z in out] for y in (y0, y1)])


def _box_body(x0, y0, z0, x1, y1, z1):
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return _loft([[(x, y, z) for x, y in ring] for z in (z0, z1)])


# ---------------------------------------------------------------- columns

def _leaf(s, points, mat):
    """A bent leaf from rows of three points."""
    first = len(s.verts)
    s.verts += [p for row in points for p in row]
    for i in range(len(points) - 1):
        for j in range(2):
            p = first + i * 3 + j
            s.wraps[len(s.faces)] = {}
            s.faces.append((p, p + 1, p + 4, p + 3))
            s.mats.append(mat)


def _capital(s, x, y, z, r, h, mat, fine=True, turn=0.0):
    """A plain Corinthian capital: a bell, two rows of eight bent leaves, four corner scrolls and a hollow-sided top slab."""
    start = len(s.verts)
    soft = len(s.faces)
    s.lathe(0, 0, [(r * 0.94, -0.004), (r * 0.9, h * 0.3), (r * 0.98, h * 0.7), (r * 1.18, h * 0.86)], mat, sides=12)
    _soft(s, soft)
    rows = [(0, 0.02, 0.86), (0.38, 0.05, 0.98), (0.72, 0.16, 0.9), (0.92, 0.36, 0.62), (0.8, 0.5, 0.2)] if fine else [(0, 0.02, 0.86), (0.6, 0.12, 0.95), (0.95, 0.38, 0.4)]
    for low, high, off in ((0, 0.40, 0), (0.02, 0.70, 0.5)):
        for k in range(8):
            a = TAU * (k + off) / 8
            c, n = math.cos(a), math.sin(a)
            _leaf(s, [[((r * (0.93 + out) + b) * c - t * half * n, (r * (0.93 + out) + b) * n + t * half * c, h * (low + (high - low) * up))
                       for t, b in ((-1, 0), (0, 0.07 * r), (1, 0))] for up, out, w in rows for half in (w * math.pi * r * 0.94 / 8,)], mat)
    reach = r * 1.72  # center to a corner of the top slab
    for k in range(4):
        a = TAU * (k + 0.5) / 4
        c, n = math.cos(a), math.sin(a)
        curl = [(r, h * 0.52), (r * 1.16, h * 0.7), (reach * 0.88, h * 0.855)]
        curl += [(reach * 0.97, h * 0.82), (reach * 0.965, h * 0.74), (reach * 0.88, h * 0.72), (reach * 0.86, h * 0.785)] if fine else [(reach * 0.95, h * 0.76), (reach * 0.86, h * 0.74)]
        first = len(s.faces)
        s.sweep([(-r * 0.12, -r * 0.05), (r * 0.12, -r * 0.05), (r * 0.12, r * 0.05), (-r * 0.12, r * 0.05)],
                [(p * c, p * n, q) for p, q in curl], mat, up=(-c * 0.3, -n * 0.3, 1))
        s.wraps.update({i: {} for i in range(first, len(s.faces) - 2)})
    slab = []
    for k in range(4):
        a = TAU * (k + 0.5) / 4
        p, q = (reach * math.cos(a), reach * math.sin(a)), (reach * math.cos(a + TAU / 4), reach * math.sin(a + TAU / 4))
        for t in (0.05, 0.28, 0.5, 0.72, 0.95) if fine else (0.05, 0.5, 0.95):
            sag = 1 - 0.68 * t * (1 - t)
            slab.append(((p[0] + (q[0] - p[0]) * t) * sag, (p[1] + (q[1] - p[1]) * t) * sag))
    s.solid([(u * 0.95, v * 0.95, h * 0.87) for u, v in slab], [(u, v, h) for u, v in slab], mat)
    if fine:
        for k in range(4):
            first, m = len(s.verts), reach * 0.59
            s.box(m - r * 0.09, -r * 0.16, h * 0.84, m + r * 0.09, r * 0.16, h * 0.985, mat)
            _spin(s, first, 0, 0, TAU * k / 4)
    _spin(s, start, x, y, turn, z)


def _shaft(s, x, y, z0, z1, r, top, mat, flutes=0, sides=24):
    """A shaft that thins toward the top with a slight swelling; `flutes` grooves run up it."""
    def radius(t):
        return r + (top - r) * t ** 1.8
    if not flutes:
        s.lathe(x, y, [(r * 1.06, z0), (r * 1.05, z0 + r * 0.1), (r, z0 + r * 0.2)] + [(radius(t), z0 + (z1 - z0) * t) for t in (0.2, 0.4, 0.6, 0.8)] +
                [(top, z1 - top * 0.25), (top * 1.08, z1 - top * 0.12), (top * 1.08, z1)], mat, sides=sides)
        return
    rings = [[(x + radius(t) * k * math.cos(TAU * (i + f) / flutes), y + radius(t) * k * math.sin(TAU * (i + f) / flutes), z0 + (z1 - z0) * t)
              for i in range(flutes) for f, k in ((0, 1), (0.2, 1), (0.4, 0.93), (0.8, 0.93))] for t in (0, 0.45, 1)]
    first, m = len(s.verts), 4 * flutes
    face = len(s.faces) + 2
    _add_body(s, _loft(rings), mat, smooth=True)
    for k in range(2):  # the stone's veins run on round the shaft
        for i in range(m):
            j = (i + 1) % m
            s.wraps[face + k * m + i] = {first + q * m + (e % m): (TAU * r * e / m + x * 3 + y, rings[q][0][2] + x) for q, e in ((k, i), (k, i + 1), (k + 1, i + 1), (k + 1, i))}


def _base(s, x, y, z, r, h, mat, sides=20, turn=0.0):
    """An Attic base: a square plinth, a big round, a hollow and a small round."""
    k, first = r * 1.4, len(s.verts)
    s.box(-k, -k, 0, k, k, h * 0.3, mat)
    _spin(s, first, x, y, turn, z)
    soft = len(s.faces)
    s.lathe(x, y, [(r * 1.22, h * 0.29), (r * 1.36, h * 0.35), (r * 1.4, h * 0.44), (r * 1.34, h * 0.54), (r * 1.2, h * 0.59), (r * 1.12, h * 0.67),
                   (r * 1.14, h * 0.75), (r * 1.22, h * 0.8), (r * 1.24, h * 0.88), (r * 1.18, h * 0.95), (r * 1.06, h)], mat, sides=sides, z=z)
    _soft(s, soft)


def _column(s, x, y, z, height, r, top=None, base=None, capital=None, shaft="wall", trim="trim", flutes=0, fine=True, turn=0.0, foot=None):
    top, base, capital = top or r * 0.87, r if base is None else base, r * 2.3 if capital is None else capital
    if base:
        _base(s, x, y, z, r, base, foot or trim, sides=20 if fine else 12, turn=turn)
    _shaft(s, x, y, z + base - 0.01, z + height - capital, r, top, shaft, flutes, 24 if fine else 14)
    _capital(s, x, y, z + height - capital, top, capital, trim, fine, turn)


@_g("wall")
def panth_columns(s, height, radius, at=(), ring=(), top_radius=None, base=None, capital=None, trim=WHITE, flutes=0, fine=True, foot=None):
    """Corinthian columns standing at `at` [[x, y, z], ...] or round the room at `ring` [[degrees, distance from the center, z], ...].

    `height` is the whole column with base and capital; the shaft takes the component's color, `trim` is the marble of base and capital (`foot` another color for the base).
    """
    spots = [(x, y, z, 0.0) for x, y, z in at] + [(r * _way(d)[0], r * _way(d)[1], z, -math.radians(d)) for d, r, z in ring]
    for x, y, z, turn in spots:
        _column(s, x, y, z, height, radius, top_radius, base, capital, "wall", trim, flutes, fine, turn, foot)


def _pilaster(s, w, d, z0, z1, base, capital, shaft, trim, flutes=0, back=0.035):
    """A flat Corinthian pilaster facing -y, its middle at x = 0, its back `back` inside the wall at y = 0."""
    if base:
        s.box(-w * 0.62, -d - w * 0.12, z0, w * 0.62, back, z0 + base * 0.35, trim)
        s.box(-w * 0.57, -d - w * 0.07, z0 + base * 0.34, w * 0.57, back, z0 + base, trim)
    s.box(-w / 2, -d, z0 + max(0, base - 0.005), w / 2, back - 0.012, z1 - capital + 0.005, shaft)
    for i in range(flutes):
        x = -w / 2 + w * (i + 1) / (flutes + 1)
        first, a, b = len(s.verts), z0 + base + w * 0.3, z1 - capital - w * 0.25  # a thin rib, open at its back and ends
        s.verts += [(x + u, v, q) for q in (a, b) for u, v in ((-w * 0.028, -d + 0.01), (-w * 0.028, -d - 0.022), (w * 0.028, -d - 0.022), (w * 0.028, -d + 0.01))]
        s.faces += [(first + k, first + k + 1, first + k + 5, first + k + 4) for k in range(3)]
        s.mats += [shaft] * 3
    if not capital:
        return
    b, h = z1 - capital, capital
    s.solid([(-w * 0.48, -d + 0.01, b), (w * 0.48, -d + 0.01, b), (w * 0.48, back, b), (-w * 0.48, back, b)],
            [(-w * 0.6, -d - w * 0.1, b + h * 0.87), (w * 0.6, -d - w * 0.1, b + h * 0.87), (w * 0.6, back, b + h * 0.87), (-w * 0.6, back, b + h * 0.87)], trim)
    for low, high, xs in ((0.02, 0.42, (-0.33, 0, 0.33)), (0.02, 0.7, (-0.48, -0.165, 0.165, 0.48))):  # two rows of leaves
        for x in xs:
            _leaf(s, [[(x * w + t * w * 0.15 * k, -d - w * (out + b2), b + h * (low + (high - low) * up)) for t, b2 in ((-1, 0), (0, 0.04), (1, 0))]
                      for up, out, k in ((0, 0.02, 0.9), (0.55, 0.09, 1), (0.92, 0.2, 0.7), (0.82, 0.27, 0.25))], trim)
    for side in (-1, 1):
        s.rod((side * w * 0.6, -d - w * 0.2, b + h * 0.78), (side * w * 0.6, -d + 0.02, b + h * 0.78), h * 0.085, trim, sides=8)
    s.box(-w * 0.72, -d - w * 0.22, b + h * 0.868, w * 0.72, back, b + h, trim)


@_g("wall")
def panth_pilasters(s, height, width, depth, ring=(), at=(), base=0.5, capital=1.2, trim=WHITE, flutes=0, z=0, back=0.035):
    """Flat Corinthian pilasters: round the room at `ring` [[degrees, radius of the wall face], ...] facing the center, or on
    straight walls at `at` [[x, y, side], ...], side N, S, E or W the way they look, or degrees turned from N."""
    for d, r in ring:
        first = len(s.verts)
        _pilaster(s, width, depth, z, z + height, base, capital, "wall", trim, flutes, back)
        _face_in(s, first, d, r)
    for x, y, side in at:
        first = len(s.verts)
        _pilaster(s, width, depth, z, z + height, base, capital, "wall", trim, flutes, back)
        _spin(s, first, x, y, SIDES[side] if side in SIDES else SIDES["N"] + math.radians(side))


# ---------------------------------------------------------------- the round wall

@_g("wall")
def panth_drum(s, inner, outer, height, recesses=(), cuts=(), low=0.0, segments=144):
    """The great round wall: a ring `inner` to `outer` meters from the center, `low` to `height` tall, with the recesses cut into it.

    `recesses` as [{at, w, back, head, plan, arch, sill}] (see `_recess`); `cuts` [[x0, y0, z0, x1, y1, z1], ...] are square openings such as the door's.
    """
    _cut(s, _tube_body(inner, outer, low, height, segments), [_recess(o, inner) for o in recesses] + [_box_body(*c) for c in cuts], "wall", radii=(outer,))


@_g("wall")
def panth_lining(s, inner, thickness, z0, z1, recesses=(), segments=144, bands=()):
    """The marble skin of the round room between two heights, with the recesses left open. `bands` [[z0, z1, proud, color], ...] run round it, broken at the recesses."""
    _cut(s, _tube_body(inner, inner + thickness, z0, z1, segments), [_recess(o, inner) for o in recesses], "wall", radii=(inner,))
    for k, (b0, b1, proud, color) in enumerate(bands):
        _cut(s, _tube_body(inner - proud, inner + thickness / 2, b0, b1, segments), [_recess(o, inner - proud, grow=0.02 + 0.007 * k) for o in recesses], color, radii=(inner - proud,))


@_g("wall")
def panth_recess(s, inner, at, w, back, head, plan="square", arch=False, thickness=0.12, vault=None, bands=(), hole=None):
    """The skin inside one recess: its back and sides from the floor to the head, and its ceiling. `vault` colors the ceiling
    (or the half dome over an arched one); `bands` [[z0, z1, proud, color], ...] run round it; `hole` [width, height] is a doorway through its back."""
    o = {"at": at, "w": w, "back": back, "head": head, "plan": plan, "arch": arch}
    y0 = math.sqrt(inner * inner - (w / 2) ** 2) + 0.004
    spring = head - w / 2 if arch else head - 0.02
    door = [_round_plug(inner + 0.004, -2, head + 2)]
    if hole:
        (a, b), body = _way(at), _box_body(-hole[0] / 2, back - 1, -1, hole[0] / 2, back + 1, hole[1])
        door += [([(x * b + y * a, -x * a + y * b, z) for x, y, z in body[0]], body[1])]
    first = len(s.faces)
    _cut(s, _recess(o, inner, grow=thickness - 0.006, front=y0), [_recess(o, inner)] + door, "wall", paint=lambda c: vault if vault and c[2] > spring else None)
    if plan == "round":  # shade the hollow smooth
        (a, b), h, axis = _way(at), w / 2, math.sqrt(inner * inner - (w / 2) ** 2)
        for f in range(first, len(s.faces)):
            q = [math.sqrt((x * b - y * a) ** 2 + ((x * a + y * b - axis) * h / (back - axis)) ** 2 + (max(0, z - spring) ** 2 if arch else 0)) for x, y, z in (s.verts[i] for i in s.faces[f])]
            if max(q) - min(q) < 0.05 and min(q) > h * 0.95:
                s.wraps[f] = {i: (math.atan2(s.verts[i][0] * b - s.verts[i][1] * a, s.verts[i][0] * a + s.verts[i][1] * b - axis) * h, s.verts[i][2]) for i in s.faces[f]}
    for b0, b1, proud, color in bands:
        flat = {**o, "arch": False}
        verts, faces = _recess({**flat, "head": b1}, inner, grow=0, front=y0 + 0.01)
        _cut(s, ([(x, y, max(z, b0)) for x, y, z in verts], faces), [_recess({**flat, "w": w - 2 * proud, "back": back - proud, "head": b1 + 1}, inner)] + door, color)


def _cornice(d, h):
    """The outline of a full classical cornice, from the wall out and back."""
    return [(0, 0), (0.2 * d, 0.16 * h), (0.2 * d, 0.3 * h), (0.34 * d, 0.4 * h), (0.34 * d, 0.6 * h), (0.82 * d, 0.6 * h), (0.82 * d, 0.79 * h), (0.96 * d, 0.92 * h), (d, h)]


def _architrave(d, h):
    """Three flat steps, each a little prouder, under a small molding."""
    return [(0.3 * d, 0), (0.3 * d, 0.26 * h), (0.45 * d, 0.26 * h), (0.45 * d, 0.55 * h), (0.6 * d, 0.55 * h), (0.6 * d, 0.84 * h), (0.9 * d, 0.93 * h), (d, 0.94 * h), (d, h)]


def _plain_cornice(d, h):
    """The same outline with fewer edges, for cornices seen from the street."""
    return [(0, 0), (0.3 * d, 0.4 * h), (0.34 * d, 0.6 * h), (0.82 * d, 0.6 * h), (0.82 * d, 0.79 * h), (d, h)]


SHAPES = {"cornice": _cornice, "plain": _plain_cornice, "architrave": _architrave, "band": lambda d, h: [(d, 0), (d, h)]}


@_g("wall")
def panth_rings(s, items):
    """Moldings that run round the building. Each item: `r` (the wall face), `z`, `h`, `d` (how far it stands out), `kind`
    cornice, architrave or band, `inward` true inside the room, `from`/`to` degrees (a full ring without them), `blocks`
    (spacing of its brackets), `color`."""
    for o in items:
        r, z, h, d = o["r"], o["z"], o["h"], o["d"]
        way, tuck = (-1 if o.get("inward") else 1), o.get("tuck", 0.05)
        profile = [(r - way * tuck, z)] + [(r + way * u, z + v) for u, v in SHAPES[o.get("kind", "cornice")](d, h)] + [(r - way * tuck, z + h)]
        a0, a1, color = o.get("from", 0), o.get("to", 360), o.get("color") or "wall"
        _ring(s, profile, color, a0, a1, n=max(6, round((a1 - a0) / 360 * o.get("segments", 120))))
        if o.get("blocks"):
            n = max(1, round(math.radians(a1 - a0) * r / o["blocks"]))
            for i in range(n):
                first, bw = len(s.verts), o.get("block_width", o["blocks"] * 0.42)
                _bracket(s, -bw / 2, bw / 2, -d * 0.78, 0.02, z + h * 0.42, z + h * 0.61, color)
                (_face_in if o.get("inward") else _face_out)(s, first, a0 + (a1 - a0) * (i + 0.5) / n, r)


@_g("wall")
def panth_arches(s, r, items, proud=0.02, color=None, segments=18, inward=False):
    """Relieving arches in the brick face of the round wall: thin curved bands of bricks on edge (or, `inward`, a marble ring round an arch inside the room).

    Items: {at, w (clear span), z (springing), ring (band height), rise (half the span for a half circle), leg (upright part under the curve)}.
    """
    for o in items:
        half, ring, loops = o["w"] / 2, o.get("ring", 0.6), []
        rise = o.get("rise", half)
        turns = [math.pi * i / segments for i in range(segments + 1)]
        for a, drop in ([(0, o["leg"])] if o.get("leg") else []) + [(a, 0) for a in turns] + ([(math.pi, o["leg"])] if o.get("leg") else []):
            loop = []
            for g, out in ((0, -0.05), (0, proud), (ring, proud), (ring, -0.05)):
                out = -out if inward else out
                d = math.radians(o["at"]) + (half + g) * math.cos(a) / r
                loop.append(((r + out) * math.sin(d), (r + out) * math.cos(d), o["z"] + o.get("leg", 0) - drop + (rise + g) * math.sin(a)))
            loops.append(loop)
        verts, faces = _loft(loops)
        _add_body(s, (verts, [f for i, f in enumerate(faces) if i < 2 or (i - 2) % 4 != 3]), color or "wall")


@_g("wall")
def panth_coat(s, zones, walls=()):
    """A thin coat of plaster on the outside. `zones` [[radius, z0, z1, from, to], ...] of the round wall, `walls` flat pieces
    [[x0, y0, x1, y1, z0, z1], ...] with the outside on the right as you go from the first point to the second."""
    for r, z0, z1, a0, a1 in zones:
        n, first = max(6, round((a1 - a0) / 2.5)), len(s.verts)
        for i in range(n + 1):
            a, b = _way(a0 + (a1 - a0) * i / n)
            s.verts += [(r * a, r * b, z0), (r * a, r * b, z1), ((r - 0.05) * a, (r - 0.05) * b, z1)]
        step = math.radians((a1 - a0) / n) * r
        s.wraps.update({len(s.faces) + 2 * i: {first + 3 * i: (i * step, z0), first + 3 * i + 3: ((i + 1) * step, z0), first + 3 * i + 4: ((i + 1) * step, z1), first + 3 * i + 1: (i * step, z1)} for i in range(n)})
        for i in range(n):
            q = first + 3 * i
            s.faces += [(q, q + 3, q + 4, q + 1), (q + 1, q + 4, q + 5, q + 2)]
        s.mats += ["wall"] * (2 * n)
    for x0, y0, x1, y1, z0, z1 in walls:
        c, n = (x1 - x0) / math.hypot(x1 - x0, y1 - y0), (y1 - y0) / math.hypot(x1 - x0, y1 - y0)
        ring = [(x0 + n * 0.014, y0 - c * 0.014), (x1 + n * 0.014, y1 - c * 0.014), (x1 - n * 0.05, y1 + c * 0.05), (x0 - n * 0.05, y0 + c * 0.05)]
        s.solid([(x, y, z0) for x, y in ring], [(x, y, z1) for x, y in ring], "wall")


@_g("wall")
def panth_slots(s, r, items, inward=False, frame=0.0, trim=WHITE):
    """Small windows and doors in a curved face: {at, z, w, h, color, frame}. A dark panel with a frame round it."""
    for o in items:
        first, w, h, z, f = len(s.verts), o["w"] / 2, o["h"], o["z"], o.get("frame", frame)
        sag = o["w"] ** 2 / 8 / r  # the flat panel stands clear of the curve
        out = -0.02 - (sag if inward else 0)
        s.box(-w, out, z, w, sag + 0.1, z + h, o.get("color", DARK))
        if f:
            for x0, x1, z0, z1 in ((-w - f, -w, z, z + h), (w, w + f, z, z + h), (-w - f, w + f, z + h, z + h + f)):
                s.box(x0, out - 0.08, z0, x1, sag + 0.1, z1, trim)
        (_face_in if inward else _face_out)(s, first, o["at"], r)


# ---------------------------------------------------------------- the dome

@_g("wall")
def panth_coffers(s, radius, spring, oculus, rows, per_ring=28, rib=0.24, steps=3, deep=0.45, shell=1.1, turn=0.0, lift=0.3):
    """The inside of the dome: a half sphere of `radius` from the level `spring` up to the round hole of radius `oculus`, which stays open.

    `rows` are the coffer rings as [bottom, top] in degrees above the springing; `per_ring` coffers in each, with ribs that take
    the share `rib` of the pitch; every coffer steps in `steps` times to `deep` (one number, or one for each ring). `lift` sets the inner frames higher than the
    outer ones, so that they look centered from the floor.
    """
    top, pitch, marks = math.degrees(math.acos(oculus / radius)), 360 / per_ring, []
    for i in range(per_ring):  # angles round: coffer edge, coffer middle, other edge
        a = turn + pitch * (i - 0.5)
        marks += [a + pitch * rib / 2, a + pitch / 2, a + pitch * (1 - rib / 2)]
    lines = sorted({0.0, *(float(v) for row in rows for v in row), *[rows[-1][1] + (top - rows[-1][1]) * k / 4 for k in range(1, 5)]})

    def point(d, f, r=radius):
        (a, b), c, n = _way(d), math.cos(math.radians(f)), math.sin(math.radians(f))
        return (r * c * a, r * c * b, spring + r * n)

    def face(*f, smooth=False):
        if smooth:
            s.wraps[len(s.faces)] = {}
        s.faces.append(f)
        s.mats.append("wall")
    n, first = len(marks), len(s.verts)
    s.verts += [point(d, f) for f in lines for d in marks]
    starts = {float(row[0]) for row in rows}
    for i in range(len(lines) - 1):
        for j in range(n):
            if lines[i] in starts and j % 3 != 2:
                continue  # a coffer goes here
            k = (j + 1) % n
            face(first + i * n + j, first + i * n + k, first + (i + 1) * n + k, first + (i + 1) * n + j, smooth=True)
    for ring, (bottom, up) in enumerate(rows):
        sunk = deep[ring] if isinstance(deep, (list, tuple)) else deep
        i = lines.index(float(bottom))
        low, high = first + i * n, first + (i + 1) * n
        for c in range(per_ring):
            j = 3 * c
            edge = [low + j, low + j + 1, low + j + 2, high + j + 2, high + j + 1, high + j]
            d0, d1, f0, f1 = marks[j], marks[j + 2], bottom, up
            w, h = (d1 - d0) * 0.09, (up - bottom) * 0.09
            for step in range(steps):
                r = radius + sunk * (step + 1) / steps
                for ledge in range(1 if step == steps - 1 else 2):  # straight in, then the flat ledge
                    if ledge:
                        d0, d1, f0, f1 = d0 + w, d1 - w, f0 + h * (1 + lift), f1 - h * (1 - lift)
                    here = len(s.verts)
                    s.verts += [point(*q, r) for q in ((d0, f0), (d1, f0), (d1, f1), (d0, f1))]
                    a, b, c1, d = range(here, here + 4)
                    if len(edge) == 6:  # the outermost frame meets the curved ribs in six points
                        face(edge[0], edge[1], edge[2], b, a)
                        face(edge[2], edge[3], c1, b)
                        face(edge[3], edge[4], edge[5], d, c1)
                        face(edge[5], edge[0], a, d)
                    else:
                        for q in range(4):
                            face(edge[q], edge[(q + 1) % 4], here + (q + 1) % 4, here + q)
                    edge = [a, b, c1, d]
            face(*edge)
    back, ups = len(s.verts), [0, 15, 30, 45, 60]  # the back of the shell, hidden in the wall and under the covering
    s.verts += [point(d, f, radius + shell) for f in ups for d in marks]
    rim = spring + math.sqrt((radius + shell) ** 2 - oculus ** 2)
    s.verts += [(oculus * _way(d)[0], oculus * _way(d)[1], rim) for d in marks]
    last, end = first + (len(lines) - 1) * n, back + len(ups) * n
    for j in range(n):
        k = (j + 1) % n
        for i in range(len(ups)):
            face(back + i * n + j, back + i * n + k, back + (i + 1) * n + k, back + (i + 1) * n + j, smooth=True)
        face(first + j, first + k, back + k, back + j)
        face(last + j, last + k, end + k, end + j)


@_g("wall")
def panth_dome_top(s, outline, inner, spring, segments=120, seams=0, seam=0.05, cap_from=0):
    """The outside of the dome: `outline` [[radius, z], ...] from its outer foot up over the step rings and the smooth cap to the
    rim of the round hole. Its underside is a sphere of radius `inner` round the level `spring`. `seams` raised ribs run down
    the cap from outline point `cap_from` on (lead sheets)."""
    out = [tuple(p) for p in outline]
    f0 = math.degrees(math.asin(max(0, min(1, (out[0][1] - spring) / inner))))
    f1 = math.degrees(math.acos(out[-1][0] / inner))
    under = [(inner * math.cos(math.radians(f0 + (f1 - f0) * i / 5)), spring + inner * math.sin(math.radians(f0 + (f1 - f0) * i / 5))) for i in range(6)]
    _ring(s, out + under[::-1], "wall", n=segments)
    for k in range(seams):
        a, b = _way(360 * (k + 0.5) / seams)
        _add_body(s, _loft([[(r * a + t * b, r * b - t * a, z + up) for t, up in ((-seam, -0.03), (0, seam), (seam, -0.03))] for r, z in out[cap_from:]]), "wall", smooth=True)


# ---------------------------------------------------------------- the block and the porch

@_g("wall")
def panth_block(s, width, front, top, outer, bay, low=0.0, niches=(), cuts=()):
    """The straight-sided block between the porch and the round wall. Its back follows the round wall (`outer`, its radius).

    `front` is the y of its north face; `bay` {w, spring, rise, back} the arched entrance bay, open to the north, back to the y `back`;
    `niches` [{x, w, sill, head, deep}] the round-headed niches beside it; `cuts` [[x0, y0, z0, x1, y1, z1], ...] other openings.
    """
    h, r = width / 2, outer - 0.4
    edge = math.asin(min(1, h / r))
    curve = [(r * math.sin(edge - 2 * edge * i / 32), r * math.cos(edge - 2 * edge * i / 32)) for i in range(33)]
    half = bay["w"] / 2
    tools = [_tunnel(0, half, bay["spring"], low - 1, front + 1, bay["back"], rise=bay["rise"])]
    for o in niches:
        n, spring, straight, loops = o["w"] / 2, o["head"] - o["w"] / 2, o["deep"] - o["w"] / 2, []
        for z, k in [(min(o["sill"], top + 1), 1)] + [(spring + n * math.sin(math.pi / 2 * i / 8), max(0.004, math.cos(math.pi / 2 * i / 8))) for i in range(9)]:
            loops.append([(o["x"] - n * k, front + 0.5, z)] + [(o["x"] - n * k * math.cos(math.pi * i / 12), front - straight - n * k * math.sin(math.pi * i / 12), z) for i in range(13)] + [(o["x"] + n * k, front + 0.5, z)])
        tools.append(_loft(loops))
    _cut(s, _loft([[(x, y, z) for x, y in [(-h, front), (h, front)] + curve] for z in (low, top)]), tools + [_box_body(*c) for c in cuts], "wall")


@_g("wall")
def panth_bay(s, w, spring, rise, y0, y1, thickness=0.12, vault=None, coffers=0, hole=None):
    """The marble skin of an arched bay that runs north from `y0` to `y1`: side walls up to `spring`, a vault that rises by `rise`
    (`vault` its color) with `coffers` rows of raised frames, and at its south end a wall with a doorway `hole` [width, height]."""
    half, t = w / 2, thickness - 0.006
    _cut(s, _tunnel(0, half + t, spring, 0, y0 + 0.004, y1, n=16, rise=rise + t), [_tunnel(0, half, spring, -1, y0 - 1, y1 + 1, n=16, rise=rise)], "wall",
         paint=lambda c: vault if vault and c[2] > spring + 0.05 else None)
    _cut(s, _tunnel(0, half + 0.03, spring, 0, y0 - 0.2, y0 + thickness, n=16, rise=rise + 0.03), [_box_body(-hole[0] / 2, y0 - 1, -1, hole[0] / 2, y0 + 1, hole[1])] if hole else [], "wall")
    step, count = (y1 - y0 - thickness) / max(1, coffers), 7
    for i in range(coffers):
        yy = y0 + thickness + step * (i + 0.5)
        for k in range(count):
            a = math.pi * (k + 0.5) / count
            c, n, g = math.cos(a), math.sin(a), half * 0.17
            for grow, sink, color in ((1.0, 0.03, vault or "wall"), (0.72, 0.05, "wall"), (0.45, 0.07, vault or "wall")):
                u, v = g * grow, step * 0.4 * grow
                q, h = half - sink, rise - sink
                s.solid([(q * c - x * n, yy + y, spring + h * n + x * c) for x, y in ((-u, -v), (u, -v), (u, v), (-u, v))],
                        [((q + 0.12) * c - x * n, yy + y, spring + (h + 0.12) * n + x * c) for x, y in ((-u, -v), (u, -v), (u, v), (-u, v))], color)


@_g("wall")
def panth_facing(s, y, items, thickness=0.12, holes=(), trim=WHITE, back=0.03):
    """Marble slabs and flat moldings on a wall that looks north at `y`. Items: [x0, z0, x1, z1, proud, color or null];
    `holes` [{x, w, sill, head, arch}] are cut through them; `back` is how far they reach into the wall."""
    for i, (x0, z0, x1, z1, proud, color) in enumerate(items):
        tools = []
        for o in holes:
            if o["x"] + o["w"] / 2 <= x0 or o["x"] - o["w"] / 2 >= x1 or o["head"] <= z0 or o.get("sill", 0) >= z1:
                continue
            half = o["w"] / 2 + 0.01 + 0.008 * i
            tools.append(_tunnel(o["x"], half, o["head"] - (o.get("rise") or o["w"] / 2), o.get("sill", 0) - 0.01, y - 1 - back, y + 1, n=16, rise=o.get("rise")) if o.get("arch") else
                         _box_body(o["x"] - half, y - 1 - back, o.get("sill", 0) - 0.01, o["x"] + half, y + 1, o["head"] + 0.01))
        body = _box_body(x0, y - back - 0.008 * i, z0, x1, y + thickness + proud, z1)
        _cut(s, body, tools, color or "wall") if tools else _add_body(s, body, color or "wall")


def _entablature(s, path, z, parts, back, mat, blocks=0):
    """Architrave, frieze and cornice along a level path (outside on its right). parts: [[kind, height, depth], ...]."""
    for kind, h, d in parts:
        shape = [(-back, 0)] + SHAPES[kind](d, h) + [(-back, h)]
        s.sweep(shape, [(x, y, z) for x, y in path], mat)
        if blocks and kind in ("cornice", "plain"):
            for (x0, y0), (x1, y1) in zip(path, path[1:]):
                length, a = math.hypot(x1 - x0, y1 - y0), math.atan2(y1 - y0, x1 - x0)
                n = max(1, round(length / blocks))
                for i in range(n):
                    first, u = len(s.verts), length * (i + 0.5) / n
                    _bracket(s, u - blocks * 0.2, u + blocks * 0.2, -d * 0.78, 0.02, h * 0.4, h * 0.61, mat)
                    _spin(s, first, x0, y0, a, z)
        z += h


@_g("wall")
def panth_entablature(s, runs, z, parts, back=1.2, blocks=0):
    """A straight or cornered entablature. `runs` are paths [[x, y], ...] with the outside on the right as you walk them;
    `parts` from the bottom up [[kind, height, depth], ...] with kind architrave, band or cornice; `back` is its thickness."""
    for path in runs:
        _entablature(s, path, z, parts, back, "wall", blocks)


@_g("wall")
def panth_pediment(s, width, rise, y, z, thickness, cornice=(0.9, 1.0), blocks=0, recess=0.0, wall=None):
    """A gable that looks north: the triangular wall between the level cornice and two sloping ones.

    `y` is the face of the wall, `cornice` [height, depth] of the sloping cornices, whose upper edge ends at the full `width`
    and `rise`; `wall` colors the field.
    """
    h, d = cornice
    half, slope = width / 2, math.atan2(rise, width / 2)
    down = h / math.cos(slope)  # the sloping cornice's height measured straight down
    face = y - recess
    s.prism([(-half + 0.02, z), (half - 0.02, z), (half - 0.02, z + 0.02), (0, z + rise - 0.05), (-half + 0.02, z + 0.02)], face - thickness, face, wall or "wall")
    first = len(s.verts)
    s.sweep([(-h, -recess - 0.05)] + [(v - h, u) for u, v in _cornice(d, h)] + [(0, -recess - 0.05)], [(-half, y, z), (0, y, z + rise), (half, y, z)], "wall", up=(0, 1, 0))
    s.verts[first:] = [(x, yy, max(zz, z + 0.004)) for x, yy, zz in s.verts[first:]]
    if blocks:
        n, length = max(1, round(math.hypot(half, rise) / blocks)), math.hypot(half, rise)
        for side in (-1, 1):
            for i in range(n):
                t = (i + 0.5) / n
                if t * rise < down:
                    continue
                x, zz = side * half * (1 - t), z + rise * t - down * 0.62
                w = blocks * 0.2
                dz = -side * w * math.tan(slope)
                s.solid([(x - w, face - 0.02, zz - dz), (x + w, face - 0.02, zz + dz), (x + w, y + d * 0.78, zz + dz), (x - w, y + d * 0.78, zz - dz)],
                        [(x - w, face - 0.02, zz - dz + down * 0.24), (x + w, face - 0.02, zz + dz + down * 0.24), (x + w, y + d * 0.78, zz + dz + down * 0.24), (x - w, y + d * 0.78, zz - dz + down * 0.24)], "wall")


@_g("metal")
def panth_gable_marks(s, half, rise, y, z, rows=0, pitch=0.8, wreath=0.0):
    """What is fixed to the empty field of a gable whose triangle is `half` wide to each side and `rise` high over (y, z):
    `rows` of small dark dowel holes, scattered a little, or a plain round `wreath` of that radius."""
    for row in range(rows):
        up = rise * (0.07 + 0.8 * row / rows)
        n = int((half * (1 - up / rise) - 0.6) / pitch)
        for i in range(-n, n + 1):
            k = math.sin(row * 12.9 + i * 78.2) * 43758.5
            k, q = k - math.floor(k), math.sin(row * 39.3 + i * 11.1) * 9631.7
            q -= math.floor(q)
            if k < 0.25:
                continue
            x, w = (i + 0.7 * (q - 0.5)) * pitch, 0.035 + 0.03 * k
            zz = z + up + 0.5 * (k - 0.6)
            if abs(x) < half * (1 - (zz + 0.2 - z) / rise) and zz > z + 0.05:
                first = len(s.verts)
                s.verts += [(x + w, y + 0.008, zz), (x - w, y + 0.008, zz), (x - w, y + 0.008, zz + 2.2 * w), (x + w, y + 0.008, zz + 2.2 * w)]
                s.faces.append((first, first + 1, first + 2, first + 3))
                s.mats.append(DARK)
    if wreath:
        soft, zc = len(s.faces), z + rise * 0.4
        path = [(wreath * math.cos(TAU * i / 28), y + 0.12, zc + wreath * math.sin(TAU * i / 28)) for i in range(28)]
        s.sweep([(0.2 * math.cos(TAU * i / 7), 0.16 * math.sin(TAU * i / 7)) for i in range(7)], path, "metal", closed=True, up=(0, 1, 0))
        _soft(s, soft)


@_g("roof")
def panth_slopes(s, width, y0, y1, eave, ridge, thickness=0.25, rows=0, tile=0.12):
    """The two slopes of the porch roof, ridge running north to south. `rows` raised cover tiles run down each slope."""
    h, c = width / 2, math.cos(math.atan2(ridge - eave, width / 2))
    t = thickness / c
    s.prism([(-h, eave - t), (0, ridge - t), (h, eave - t), (h, eave), (0, ridge), (-h, eave)], y0, y1, "roof")
    for i in range(rows):
        y = y0 + (y1 - y0) * (i + 0.5) / rows
        for side in (-1, 1):
            s.solid([(side * h, y - tile / 2, eave - 0.03), (side * h, y + tile / 2, eave - 0.03), (side * h, y + tile / 3, eave + tile * 0.7), (side * h, y - tile / 3, eave + tile * 0.7)],
                    [(0, y - tile / 2, ridge - 0.03), (0, y + tile / 2, ridge - 0.03), (0, y + tile / 3, ridge + tile * 0.7), (0, y - tile / 3, ridge + tile * 0.7)], "roof")
    if rows:
        s.rod((0, y0, ridge + 0.03), (0, y1, ridge + 0.03), tile * 1.3, "roof", sides=6, flat=True)


@_g("wall")
def panth_arcade(s, x, thickness, y0, y1, z0, z1, arches, relief=()):
    """A wall inside the porch, running from the block to the front over the inner columns, open in round arches.
    `arches` [[y of the middle, clear width, springing z], ...]."""
    def turn(body):
        return [(x + v, u, z) for u, v, z in body[0]], body[1]
    tools = [turn(_tunnel(y, w / 2, zs, z0 - 1, -thickness, thickness, n=14)) for y, w, zs in arches]
    _cut(s, _box_body(x - thickness / 2, y0, z0, x + thickness / 2, y1, z1), tools, "wall")


@_g("wood")
def panth_trusses(s, at, spans, eave, ridge, half, beam=0.35, purlins=4, y0=None, y1=None, under=0.3, tie=None, rafters=0.0):
    """The porch roof's frame. At each y in `at`: a king-post truss over the middle span and a leaning rafter over each side one.

    `spans` [half width of the middle aisle, outer half width], `half` and `eave`/`ridge` describe the roof the rafters follow, `under` how far below its top they lie.
    """
    mid, outer = spans
    k = beam / 2

    def slope(x):
        return ridge - under - (ridge - eave) * abs(x) / half
    tie = slope(mid) - 0.3 if tie is None else tie
    for y in at:
        s.box(-mid, y - k, tie - beam, mid, y + k, tie, "wood")  # the tie beam
        for side in (-1, 1):
            for x0, x1, z0, z1 in ((0.02, outer, slope(0.02), slope(outer)), (0.2, mid * 0.62, tie + 1.0, tie)):
                a, b = (x0, z0), (x1, z1)
                s.solid([(side * a[0], y - k * 0.9, a[1] - beam), (side * a[0], y + k * 0.9, a[1] - beam), (side * a[0], y + k * 0.9, a[1]), (side * a[0], y - k * 0.9, a[1])],
                        [(side * b[0], y - k * 0.9, b[1] - beam), (side * b[0], y + k * 0.9, b[1] - beam), (side * b[0], y + k * 0.9, b[1]), (side * b[0], y - k * 0.9, b[1])], "wood")
            s.box(side * mid * 0.5 - k, y - k * 0.8, tie - 0.01, side * mid * 0.5 + k, y + k * 0.8, slope(mid * 0.5) - 0.05, "wood")
        s.box(-k, y - k * 0.8, tie - 0.01, k, y + k * 0.8, slope(0) - beam * 0.5, "wood")
    a, b = (min(at) - 1 if y0 is None else y0), (max(at) + 1 if y1 is None else y1)
    n = round((b - a) / rafters) if rafters else 0  # the close-set thin rafters right under the tiles
    for i in range(n):
        y, w = a + (b - a) * (i + 0.5) / n, 0.05
        for side in (-1, 1):
            lo, hi = [(side * x, slope(x) + min(0.16, under - 0.08) + 0.0) for x in (outer, 0.1)]
            first = len(s.verts)
            s.verts += [(x, y + q, z + d) for x, z in (lo, hi) for q, d in ((-w, 0.1), (-w, -0.012), (w, -0.012), (w, 0.1))]
            s.faces += [(first + k, first + k + 1, first + k + 5, first + k + 4) for k in range(3)]
            s.mats += ["wood"] * 3
    for i in range(purlins):
        x = outer * (i + 0.5) / purlins
        for side in (-1, 1):
            s.box(side * x - k * 0.6, a, slope(x) - 0.04, side * x + k * 0.6, b, slope(x) + min(0.16, under - 0.08), "wood")


@_g("base")
def panth_steps(s, width, y, top, low, count, tread=0.35, depth=2.0, sides=0):
    """Steps going down to the north from the edge `y` of a platform at level `top` to `low`. `sides` carries them round the flanks by that depth."""
    rise = (top - low) / count
    for i in range(count):
        x = width / 2 + (i * tread if sides else 0)
        s.box(-x, y - (sides or depth), low, x, y + i * tread, top - rise * i - (0.0 if i else 0.012), "base")


@_g("base")
def panth_blocks(s, items):
    """Plain blocks: [[x0, y0, z0, x1, y1, z1, color or null], ...]."""
    for x0, y0, z0, x1, y1, z1, color in items:
        s.box(x0, y0, z0, x1, y1, z1, color or "base")


@_g("wall")
def panth_letters(s, text, x, y, z, height, width=None, deep=0.03, color=None):
    """Raised letters on a wall that looks north; `x` is the middle, `z` the foot of the letters, `width` stretches the line to fit."""
    import bpy
    curve = bpy.data.curves.new("panth", "FONT")
    curve.body, curve.size, curve.align_x = text, 1.0, "CENTER"
    curve.extrude, curve.resolution_u, curve.space_character = 0.5, 2, 1.1
    obj = bpy.data.objects.new("panth", curve)
    first = len(s.verts)
    s.blender(obj, color or "wall", smooth=False)
    got = s.verts[first:]
    lo, hi = [min(v[k] for v in got) for k in range(3)], [max(v[k] for v in got) for k in range(3)]
    kz = height / (hi[1] - lo[1])
    kx = width / (hi[0] - lo[0]) if width else kz
    mid = (lo[0] + hi[0]) / 2
    s.verts[first:] = [(x - (u - mid) * kx, y + (w + 0.5) * (deep + 0.02) - 0.02, z + (v - lo[1]) * kz) for u, v, w in got]


@_g("metal")
def panth_doors(s, y, width, height, leaf, thickness=0.25, post=0.6, panels=3, grille=True, open_deg=0, frame=0.6, frame_color=WHITE, studs=True):
    """The great bronze doors in their marble frame, looking north. Two leaves `leaf` meters high between flat bronze posts of
    width `post`, a beam, and a bronze grille above up to `height`. `open_deg` swings the leaves inward."""
    w = width / 2
    for x0, x1, z0, z1 in ((-w - frame, -w, 0, height), (w, w + frame, 0, height), (-w - frame, w + frame, height, height + frame)):  # marble frame, two steps
        s.box(x0, y - 0.5, z0 + 0.003, x1, y + 0.32, z1, frame_color)
        g = frame * 0.35
        s.box(x0 if x0 != w else w + frame - g, y - 0.4, z0 if z0 == 0 else z1 - g, x1 if x0 != -w - frame or z0 else -w - frame + g, y + 0.42, z1 + (0.05 if z0 else 0), frame_color)
    s.sweep([(-0.1, 0)] + _cornice(0.6, frame * 0.8) + [(-0.1, frame * 0.8)], [(w + frame + 0.05, y + 0.3, height + frame + 0.05), (-w - frame - 0.05, y + 0.3, height + frame + 0.05)], frame_color)
    inner = w - post
    for side in (-1, 1):  # flat bronze posts with simple capitals
        cx = side * (w - post / 2)
        s.box(cx - post / 2 + 0.01, y - 0.15, 0.01, cx + post / 2 - 0.01, y + 0.12, leaf, "metal")
        for i in range(4):
            u = cx + post * (-0.33 + 0.22 * i)
            s.box(u - post * 0.07, y + 0.1, post * 0.6, u + post * 0.07, y + 0.15, leaf - post * 0.9, "metal")
        s.box(cx - post * 0.48, y + 0.1, leaf - post * 0.75, cx + post * 0.48, y + 0.2, leaf - 0.02, "metal")
        s.box(cx - post * 0.48, y + 0.1, 0.012, cx + post * 0.48, y + 0.2, post * 0.45, "metal")
    s.box(-w + 0.01, y - 0.16, leaf + 0.005, w - 0.01, y + 0.24, leaf + 0.42, "metal")  # beam
    for side in (-1, 1):  # the leaves
        first, lw = len(s.verts), inner - 0.012
        s.box(0, -thickness / 2, 0.03, lw, thickness / 2, leaf - 0.01, "metal")
        gap, ph = lw * 0.12, (leaf - 0.4) / panels
        for i in range(panels):
            z0 = 0.2 + ph * i
            for face in (-1, 1):
                a, b = sorted((face * (thickness / 2 - 0.01), face * (thickness / 2 + 0.05)))
                for x0, x1, q0, q1 in ((gap, lw - gap, z0 + 0.08, z0 + 0.18), (gap, lw - gap, z0 + ph - 0.18, z0 + ph - 0.08),
                                       (gap, gap + 0.1, z0 + 0.181, z0 + ph - 0.181), (lw - gap - 0.1, lw - gap, z0 + 0.181, z0 + ph - 0.181)):
                    s.box(x0, a, q0, x1, b, q1, "metal")
            if studs:
                for sx in (gap * 0.5, lw / 2, lw - gap * 0.5):
                    s.rod((sx, thickness / 2 - 0.02, z0), (sx, thickness / 2 + 0.07, z0), 0.07, "metal", sides=6)
        a = math.radians(open_deg)
        # hinge at the outer edge; the leaf's own x runs from the hinge to the middle and swings south
        s.verts[first:] = [(side * (inner - (u * math.cos(a) - v * math.sin(a))), y - 0.02 - (u * math.sin(a) + v * math.cos(a)), z) for u, v, z in s.verts[first:]]
    if grille:
        z0, z1 = leaf + 0.42, height
        s.box(-w + 0.01, y - 0.06, z1 - 0.15, w - 0.01, y + 0.06, z1 - 0.005, "metal")
        nx, nz = max(4, round(width / 0.55)), max(2, round((z1 - z0) / 0.55))
        for i in range(nx + 1):
            x = -w + 0.06 + (width - 0.12) * i / nx
            s.box(x - 0.035, y - 0.04, z0 - 0.01, x + 0.035, y + 0.04, z1 - 0.14, "metal")
        for i in range(1, nz):
            z = z0 + (z1 - 0.15 - z0) * i / nz
            s.box(-w + 0.02, y - 0.03, z - 0.03, w - 0.02, y + 0.03, z + 0.03, "metal")


@_g("roof")
def panth_gutter(s, runs, z, h=0.2, d=0.2):
    """A plain lead or stone coping along level paths, outside on the right."""
    for path in runs:
        s.sweep([(-d, 0), (d, 0), (d, h), (-d, h)], [(x, y, z) for x, y in path], "roof")


# ---------------------------------------------------------------- inside the round room

def _clip_round(poly, r, n=72):
    """The part of a convex polygon inside the circle of radius r."""
    out = poly
    for i in range(n):
        a, b = _way(360 * i / n)

        def inside(p):
            return p[0] * a + p[1] * b <= r
        given, out = out, []
        for j in range(len(given)):
            p, q = given[j - 1], given[j]
            if inside(p) != inside(q):
                dp, dq = r - p[0] * a - p[1] * b, r - q[0] * a - q[1] * b
                t = dp / (dp - dq)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            if inside(q):
                out.append(q)
        if not out:
            return []
    clean = [p for i, p in enumerate(out) if math.dist(p, out[i - 1]) > 1e-3]
    return clean if len(clean) > 2 else []


@_g("paving")
def panth_floor(s, radius, slab, module, band, square, disc, colors, centered=True, holes=0, low=-0.3, deep=0.02, border=0.0):
    """The marble floor: a round slab with a chessboard of squares-in-squares and discs-in-squares between bands.

    `slab` is the radius of the plain bed that also floors the recesses. `module` is the pitch, `band` the width of the bands, `square` and `disc` the share of a field its inner square and disc
    take, `colors` [field a, inner square, field b, disc, every other disc]. Whole and cut fields are inlaid a few millimeters proud.
    `centered` puts the middle of a field at the room's center, otherwise a crossing of bands. `holes` small drains ring the middle.
    """
    ring = [(slab * _way(5 * i)[0], slab * _way(5 * i)[1]) for i in range(72)][::-1]
    s.solid([(x, y, low) for x, y in ring], [(x, y, -deep) for x, y in ring], "paving")

    def lay(poly, z, color):
        poly = _clip_round(poly, radius - border - 0.02 - (z + deep))
        if poly:
            first, k = len(s.verts), len(poly)
            s.verts += [(x, y, z) for x, y in poly] + [(x, y, -deep - 0.02 + 0.75 * (z + deep)) for x, y in poly]
            tops = [tuple(range(first, first + k))]
            if k > 5:  # many corners: triangles round the middle
                s.verts.append((sum(x for x, _ in poly) / k, sum(y for _, y in poly) / k, z))
                tops = [(first + i, first + (i + 1) % k, first + 2 * k) for i in range(k)]
            s.faces += tops + [(first + i, first + (i + 1) % k, first + k + (i + 1) % k, first + k + i) for i in range(k)]
            s.mats += [color] * (k + len(tops))
            if k > 5:
                s.wraps.update({len(s.faces) - k + i: {} for i in range(k)})
    n = int(radius / module) + 2
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = (i + (0 if centered else 0.5)) * module, (j + (0 if centered else 0.5)) * module
            h = (module - band) / 2
            if math.hypot(max(0, abs(x) - h), max(0, abs(y) - h)) > radius - 0.1:
                continue
            kind = (i + j + 1) % 2  # a disc in the middle field
            lay([(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)], -deep + 0.008, colors[2 if kind else 0])
            if kind:
                q = h * disc
                turn = colors[4] if len(colors) > 4 and (i - j) // 2 % 2 == 0 else colors[3]
                q = 0.985 if centered and i == j == 0 else q
                lay([(x + q * math.cos(TAU * t / 24), y + q * math.sin(TAU * t / 24)) for t in range(24)], -deep + 0.016, turn)
            else:
                q = h * square
                lay([(x - q, y - q), (x + q, y - q), (x + q, y + q), (x - q, y + q)], -deep + 0.016, colors[1])
    for i in range(holes):
        a, b = _way(360 * i / holes)
        rr = 1.2 if i % 2 else 2.4
        s.tube(rr * a, rr * b, -deep - 0.004, 0.0, 0.045, DARK, sides=8)


@_g("wall")
def panth_attic(s, r, z0, z1, windows, w, h, sill, pilasters=(), pilaster=(0.6, 0.06), frame=0.18, gables="none", panels=(), panel_color="#c9b58f",
                 dark=DARK, trim=WHITE, colors=("#6d2f33",), cap=0.35, grille=True, inner=None, ground=None, ground_color=None, arches=(), line=None, slabs=None, blind=None, glass=()):
    """The storey between the main entablature and the dome: false windows and what stands between them, drawn on the skin at radius `r`.

    `windows` and `panels` are angles; `w`, `h`, `sill` the window's size and foot; `pilasters` angles of thin marble strips
    `pilaster` [width, depth] running the full height between a foot band and a cap band `cap` high; `gables` "flat",
    "triangle" or "alternate" (triangles and arches by turns) over the windows; `inner` colors the slab behind the grille. `ground` [from, to] lays `ground_color` over the wall between two angles,
    left open at the `arches` [{at, w, spring}]; `line` colors a thin line round each panel, and a long flat panel over it. `slabs` {walls, panels} adds flat slabs (see panth_panels). `blind` fills the windows with a panel of that color, except those listed in `glass`.
    """
    if ground:
        a0, a1 = ground
        n = max(6, round((a1 - a0) / 2.5))
        verts = []
        for i in range(n + 1):
            a, b = _way(a0 + (a1 - a0) * i / n)
            verts += [(q * a, q * b, z) for q, z in ((r - 0.012, z0 + 0.012), (r + 0.05, z0 + 0.012), (r + 0.05, z1 - 0.012), (r - 0.012, z1 - 0.012))]
        body = _loft([verts[i:i + 4] for i in range(0, len(verts), 4)])
        tools = []
        for o in arches:
            (a, b), (v, f) = _way(o["at"]), _tunnel(0, o["w"] / 2, o["spring"], z0 - 2, r - 4, r + 3, n=20)
            tools.append(([(x * b + y * a, -x * a + y * b, z) for x, y, z in v], f))
        _cut(s, body, tools, ground_color or "wall", radii=(r - 0.012,))
    if slabs:
        for o in slabs if isinstance(slabs, list) else [slabs]:
            _panels(s, o["walls"], o["panels"], base=0.03)
    def at(deg, draw):
        first = len(s.verts)
        draw()
        _face_in(s, first, deg, r)
    sag = (w / 2 + frame) ** 2 / 2 / r
    for k, deg in enumerate(windows):
        def window():
            x, z = w / 2, sill
            out = -sag - 0.02
            open_ = blind is None or deg in glass  # the others are filled with a pale panel
            s.box(-x - 0.012, out, z - 0.012, x + 0.012, 0.008, z + h + 0.012, dark if open_ else blind)
            for x0, x1, q0, q1 in ((-x - frame, -x, z, z + h), (x, x + frame, z, z + h), (-x - frame, x + frame, z + h, z + h + frame), (-x - frame * 1.2, x + frame * 1.2, z - frame * 0.8, z)):
                s.box(x0, out - 0.1, q0, x1, 0.02, q1, trim)
            if grille and open_:
                bars = [(-x + w * i / 4 - 0.03, -x + w * i / 4 + 0.03, z, z + h, 0.05) for i in range(1, 4)] + [(-x, x, z + h * i / 5 - 0.03, z + h * i / 5 + 0.03, 0.04) for i in range(1, 5)]
                for x0, x1, q0, q1, d in bars:  # flat bars: only their faces show
                    first = len(s.verts)
                    s.verts += [(x0, out - d, q0), (x1, out - d, q0), (x1, out - d, q1), (x0, out - d, q1)]
                    s.faces.append((first, first + 1, first + 2, first + 3))
                    s.mats.append(inner or trim)
            top = z + h + frame
            if gables != "none":
                g = x + frame * 1.6
                s.box(-g, out - 0.22, top - 0.004, g, 0.02, top + 0.14, trim)
                if gables == "triangle" or (gables == "alternate" and k % 2 == 0):
                    s.prism([(-g, top + 0.135), (g, top + 0.135), (0, top + 0.14 + g * 0.45)], out - 0.2, 0.02, trim)
                elif gables == "alternate":
                    s.prism([(g * math.cos(math.pi * i / 10), top + 0.135 + g * 0.42 * math.sin(math.pi * i / 10)) for i in range(11)], out - 0.2, 0.02, trim)
        at(deg, window)
    for deg in panels:
        def panel():
            x, out = w / 2, -sag - 0.02
            s.box(-x - frame, out, sill, x + frame, 0.02, sill + h + frame, trim)
            s.box(-x, out - 0.02, sill + frame, x, 0.01, sill + h, line or panel_color)
            if line:
                g, top = frame * 0.55, sill + h + frame
                s.box(-x + g, out - 0.03, sill + frame + g, x - g, 0.0, sill + h - g, trim)
                s.box(-x + g * 1.7, out - 0.04, sill + frame + g * 1.7, x - g * 1.7, -0.01, sill + h - g * 1.7, panel_color)
                s.box(-x - frame, out, top + 0.22, x + frame, 0.02, z1 - 0.25, trim)
                s.box(-x - frame * 0.4, out - 0.012, top + 0.34, x + frame * 0.4, 0.01, z1 - 0.37, line)
        at(deg, panel)
    for k, deg in enumerate(pilasters):
        def strip():
            pw, pd = pilaster
            s.box(-pw / 2, -pd, z0 + cap * 0.7, pw / 2, 0.02, z1 - cap * 1.55, colors[k % len(colors)])
            s.box(-pw * 0.58, -pd - 0.04, z0 + 0.002, pw * 0.58, 0.02, z0 + cap * 0.705, trim)
            s.solid([(-pw * 0.5, -pd - 0.02, z1 - cap * 1.555), (pw * 0.5, -pd - 0.02, z1 - cap * 1.555), (pw * 0.5, 0.02, z1 - cap * 1.555), (-pw * 0.5, 0.02, z1 - cap * 1.555)],
                    [(-pw * 0.68, -pd - 0.1, z1 - cap * 0.98), (pw * 0.68, -pd - 0.1, z1 - cap * 0.98), (pw * 0.68, 0.02, z1 - cap * 0.98), (-pw * 0.68, 0.02, z1 - cap * 0.98)], trim)
        at(deg, strip)


def _figure(s, x, y, z, h, mat):
    """A plain draped standing figure: a stand-in, not a likeness."""
    soft = len(s.faces)
    s.lathe(x, y, [(h * 0.15, 0), (h * 0.13, h * 0.25), (h * 0.115, h * 0.5), (h * 0.14, h * 0.7), (h * 0.12, h * 0.8), (h * 0.045, h * 0.84), (h * 0.05, h * 0.87),
                   (h * 0.065, h * 0.92), (h * 0.05, h * 0.97), (0.001, h)], mat, sides=10, z=z)
    _soft(s, soft)


def _patch(s, place, x0, x1, z0, z1, proud, mat, n=1, back=-0.015):
    """A thin slab on a wall, open at its back. `place(x, out, z)` puts a point of the wall, unrolled, into the model."""
    first, ys = len(s.verts), [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    front = [place(x, proud, z) for z in (z0, z1) for x in ys]
    mid, k = (x0 + x1) / 2, math.dist(place(x0, proud, 0), place(x1, proud, 0)) / math.dist(place(x0, back, 0), place(x1, back, 0))
    rear = [place(mid + (x - mid) * k, back, z) for z in (z0, z1) for x in ys]  # its sides square to its middle
    m = n + 1
    s.verts += front + rear
    faces = [(i, i + 1, m + i + 1, m + i) for i in range(n)]
    faces += [(i, 2 * m + i, 2 * m + i + 1, i + 1) for i in range(n)] + [(m + i, m + i + 1, 3 * m + i + 1, 3 * m + i) for i in range(n)]
    faces += [(0, m, 3 * m, 2 * m), (n, 2 * m + n, 3 * m + n, m + n)]
    if n > 1:
        s.wraps.update({len(s.faces) + i: {first + q: (ys[q % m] + z0 * 3 + front[0][0], front[q][2]) for q in faces[i]} for i in range(n)})
    s.faces += [tuple(first + i for i in f) for f in faces]
    s.mats += [mat] * len(faces)


@_g("wall")
def panth_panels(s, walls, panels, base=0.018, step=0.012):
    """Slabs of colored marble on the walls of the room; see `_panels` for the two lists."""
    _panels(s, walls, panels, base, step)


def _panels(s, walls, panels, base=0.018, step=0.012):
    """Slabs of colored marble on the walls of the room. `walls` say where: {at, r} is the round wall itself, `r` from the center;
    {at, r, flat: true} a straight wall at that distance; {at, r, bend} a hollow of radius `bend` whose own center lies `r` out;
    {at, r, x, side} the side wall of a recess, `x` from its middle (`side` 1 or -1), `r` out; {x, y, face} a straight wall that looks N, S, E or W.

    `panels` are laid on every one of them, x meters to the side of its middle: {x, z, w, h, color}, with `round` for a disc
    of diameter w, `swag` for a hanging garland, `lay` 1, 2, 3 for slabs lying on others (each a few millimeters prouder), and `both` to repeat it at -x.
    """
    for wall in walls:
        (a, b), r, bend = _way(wall.get("at", 0)), wall.get("r", 0), wall.get("bend")

        def place(x, out, z):
            if wall.get("face"):
                c, n = math.cos(SIDES[wall["face"]]), math.sin(SIDES[wall["face"]])
                return wall["x"] + x * c + out * n, wall["y"] + x * n - out * c, z
            if wall.get("side"):
                u, v = wall["side"] * (wall["x"] - out), r + x
            elif wall.get("flat"):
                u, v = x, r - out
            elif bend:
                u, v = (bend - out) * math.sin(x / bend), r + (bend - out) * math.cos(x / bend)
            else:
                u, v = (r - out) * math.sin(x / r), (r - out) * math.cos(x / r)
            return u * b + v * a, -u * a + v * b, z
        for o in panels:
            proud, color = base + step * o.get("lay", 0) + (0.036 if bend else 0), o.get("color") or "wall"
            back = (-0.075 if bend else -0.03) + 0.008 * o.get("lay", 0)  # no two hidden backs in one plane
            for x in (o["x"], -o["x"]) if o.get("both") else (o["x"],):
                if o.get("round"):
                    q, first, m = o["w"] / 2, len(s.verts), 16
                    zc = o["z"] + q
                    def put(x, u, d, z, place=place):  # flat, except in a tight hollow
                        if bend:
                            return place(x + u, d, z)
                        c, e = place(x, d, z), place(x + 0.01, d, z)
                        return c[0] + (e[0] - c[0]) * u / 0.01, c[1] + (e[1] - c[1]) * u / 0.01, z
                    s.verts += [put(x, q * math.cos(TAU * i / m), d, zc + q * math.sin(TAU * i / m)) for d in (proud, back) for i in range(m)]
                    s.verts.append(place(x, proud, zc))
                    s.faces += [(first + i, first + (i + 1) % m, first + 2 * m) for i in range(m)] + [(first + i, first + (i + 1) % m, first + m + (i + 1) % m, first + m + i) for i in range(m)]
                    s.mats += [color] * (2 * m)
                    s.wraps.update({len(s.faces) - m + i: {} for i in range(m)})
                elif o.get("swag"):  # a hanging garland, thickest in the middle
                    first, m, w, h = len(s.verts), 8, o["w"] / 2, o["h"]
                    for i in range(m + 1):
                        t = -1 + 2 * i / m
                        low, thick = o["z"] + h * t * t * 0.8, h * (0.12 + 0.3 * (1 - t * t))
                        s.verts += [place(x + w * t, d, q) for d, q in ((-0.015, low), (proud + 0.05, low + thick * 0.3), (proud + 0.05, low + thick * 0.7), (-0.015, low + thick))]
                    s.wraps.update({len(s.faces) + i: {} for i in range(3 * m)})
                    s.faces += [(first + 4 * i + k, first + 4 * i + k + 1, first + 4 * i + k + 5, first + 4 * i + k + 4) for i in range(m) for k in range(3)]
                    s.mats += [color] * (3 * m)
                else:
                    _patch(s, place, x - o["w"] / 2, x + o["w"] / 2, o["z"], o["z"] + o["h"], proud, color, n=o["n"] if o.get("n") else 1 if wall.get("flat") or wall.get("face") or wall.get("side") else max(1, math.ceil(o["w"] / (0.4 if bend else 0.75))), back=back)


@_g("wall")
def panth_stalls(s, r, bend, at, half, height=2.6, seats=9, z=0.0, deck=0.0, crest=0.5):
    """Wooden choir stalls round a hollow of radius `bend` whose center lies `r` out: a paneled back with small gables, a seat along its foot. `half` is their reach to each side in degrees, `deck` the height of a raised floor under them, `crest` of the points on top."""
    a, b = _way(at)
    for i in range(seats):
        t = math.radians(-half + 2 * half * (i + 0.5) / seats)
        first, w = len(s.verts), 2 * bend * math.sin(math.radians(half) / seats)
        s.box(-w / 2 + 0.004, -0.16, z + 0.004, w / 2 - 0.004, -0.06, z + height, "wall")
        s.prism([(-w * 0.42, z + height - 0.004), (w * 0.42, z + height - 0.004), (0, z + height + crest)], -0.14, -0.08, "wall")
        s.box(-w * 0.36, -0.185, z + deck + 0.95, w * 0.36, -0.155, z + height - 0.25, "wall")
        s.box(-w / 2 + 0.01, -0.62, z + 0.006, w / 2 - 0.01, -0.155, z + deck + 0.5, "wall")
        if deck:  # the raised floor before the seats
            s.box(-w / 2 + 0.05, -1.15, z + 0.016, w / 2 - 0.05, -0.6, z + deck, "wall")
        c, n = math.cos(t), math.sin(t)
        out = []
        for x, y, q in s.verts[first:]:
            u, v = x * c + (bend + y) * n, r - x * n + (bend + y) * c
            out.append((u * b + v * a, -u * a + v * b, q))
        s.verts[first:] = out


@_g("wall")
def panth_shrine(s, r, at, width, column, radius, base=1.2, gable="triangle", shaft="#c08a3e", flutes=0, trim=WHITE, back="#8a4a3c", niche=True,
                 fill="figure", fill_color=None, entablature=0.9, rise=1.3, deep=1.1, altar=0.0, half=0.0):
    """One of the small temple fronts that stand against the piers: two columns on a pedestal, an entablature and a gable.

    `r` the wall face, `at` the angle, `width` between column axes, `column` the column's height, `base` the pedestal's;
    `gable` triangle or round; `fill` figure, painting or none in the niche between them; `altar` the height of an altar table in front.
    """
    first, x, b = len(s.verts), width / 2, base
    sag = (x + 0.8) ** 2 / 2 / r
    wide = x + radius * 1.5
    s.box(-wide, -deep, 0.004, wide, sag + 0.1, b, trim)
    s.box(-wide - 0.08, -deep - 0.08, b - 0.12, wide + 0.08, sag + 0.09, b + 0.03, trim)
    s.box(-wide - 0.06, -deep - 0.06, 0.003, wide + 0.06, sag + 0.09, 0.2, trim)
    z = b + 0.03
    for side in (-1, 1):
        _column(s, side * x, -deep + radius * 1.45, z - 0.005, column, radius, shaft=shaft, trim=trim, flutes=flutes, fine=False)
        first2 = len(s.verts)
        _pilaster(s, radius * 1.8, 0.09, z - 0.005, z - 0.005 + column, radius, radius * 2.3, shaft, trim, back=sag + 0.1)
        s.verts[first2:] = [(u + side * x, v, w) for u, v, w in s.verts[first2:]]
    top = z + column - 0.01
    e, y0 = entablature, -deep + radius * 0.5
    s.box(-x - radius, y0, top, x + radius, sag + 0.1, top + e * 0.62, trim)
    s.box(-x - radius + 0.03, y0 - 0.012, top + e * 0.33, x + radius - 0.03, y0 + 0.02, top + e * 0.58, back)
    s.sweep([(-0.1, 0)] + _cornice(0.34, e * 0.38) + [(-0.1, e * 0.38)], [(-x - radius, sag + 0.1, top + e * 0.62), (-x - radius, y0, top + e * 0.62), (x + radius, y0, top + e * 0.62), (x + radius, sag + 0.1, top + e * 0.62)], trim)
    g, zt = x + radius + 0.34, top + e
    if gable == "round":
        outline = [(g * math.cos(math.pi * i / 14), zt - 0.004 + rise * math.sin(math.pi * i / 14)) for i in range(15)]
        inner = [(g * 0.84 * math.cos(math.pi * i / 14), zt + 0.1 + (rise - 0.32) * math.sin(math.pi * i / 14)) for i in range(15)]
    else:
        outline, inner = [(-g, zt - 0.004), (g, zt - 0.004), (g, zt + 0.06), (0, zt + rise), (-g, zt + 0.06)], [(-g * 0.76, zt + 0.1), (g * 0.76, zt + 0.1), (0, zt + rise - 0.27)]
    s.prism(outline, y0, sag + 0.1, trim)
    # the raking molding stands proud of the field
    line = outline[:15] if gable == "round" else [(g, zt + 0.06), (0, zt + rise), (-g, zt + 0.06)]
    s.sweep([(-0.18, 0.02), (0.002, 0.02), (0.002, -0.32), (-0.07, -0.32), (-0.13, -0.16), (-0.18, -0.12)], [(-u, y0, v) for u, v in line], trim, up=(0, 1, 0))
    s.prism(inner, y0 - 0.02, y0 + 0.01, back)
    w = x - radius * 1.25
    s.box(-w, -0.03, z - 0.004, w, sag + 0.08, top + 0.02, back)  # the slab behind
    if niche:
        n, zc = w * 0.72, z + column * 0.62
        m = n + 0.012
        s.prism([(-m, z + 0.138), *[(-m * math.cos(math.pi * i / 14), zc + m * math.sin(math.pi * i / 14)) for i in range(15)], (m, z + 0.138)], -0.062, 0.012, fill_color or "#5a5048")
        ring = [(-n, z + 0.15), *[(-n * math.cos(math.pi * i / 14), zc + n * math.sin(math.pi * i / 14)) for i in range(15)], (n, z + 0.15)]
        s.sweep([(-0.12, 0), (0, 0), (0, 0.06), (-0.12, 0.06)], [(u, -0.05, v) for u, v in ring[::-1]], trim, up=(0, -1, 0))
    if fill == "figure":
        s.box(-0.35, -0.75, z - 0.003, 0.35, -0.12, z + 0.22, trim)
        _figure(s, 0, -0.45, z + 0.215, column * 0.52, WHITE)
    elif fill == "painting":
        s.box(-w * 0.82, -0.12, z + 0.35, w * 0.82, 0.0, z + column * 0.86, "#a8874a")
        s.box(-w * 0.72, -0.14, z + 0.5, w * 0.72, -0.05, z + column * 0.86 - 0.15, fill_color or "#5b4a3a")
    if altar:
        s.box(-x * 0.8, -deep - 0.75, 0.005, x * 0.8, -deep - 0.09, altar - 0.12, trim)
        s.box(-x * 0.86, -deep - 0.85, altar - 0.125, x * 0.86, -deep - 0.085, altar, "#cfc6b4")
    _face_in(s, first, at, r)


@_g("wall")
def panth_fills(s, r, items, z, height=4.3, w=1.45, deep=0.0):
    """What stands in the niches of the shrines: {at, kind} with kind statue (a plain draped stand-in) or painting (a dark picture in a gilt frame). `z` is the niche's floor, `height` the shrine's columns."""
    for o in items:
        first = len(s.verts)
        if o["kind"] == "statue":
            s.box(-0.35, -0.75, z - 0.003, 0.35, -0.12, z + 0.22, "wall")
            _figure(s, 0, -0.45, z + 0.215, height * 0.52, "wall")
        else:
            s.box(-w * 0.82, -0.24, z + 0.3, w * 0.82, 0.0, z + height * 0.88, "#a8874a")
            s.box(-w * 0.72, -0.262, z + 0.45, w * 0.72, -0.08, z + height * 0.88 - 0.15, o.get("color") or "#5b4a3a")
        _face_in(s, first, o["at"], r)


@_g("metal")
def panth_tomb(s, r, at, back, kind, stone="#c9a36a", porphyry="#5c323b", gold="#b88f3a"):
    """The two royal tombs in the round recesses, `r` from the center, on a hidden block that reaches to `back`.
    `kind` "plate": a black bronze plate with a shield and palms under it, an eagle over it, a tablet below and two candlesticks.
    `kind` "slab": an alabaster slab between bronze moldings under a dark frieze with garlands, and a porphyry altar with a crown before it."""
    first = len(s.verts)

    def fan(points, y0, y1, mat="metal"):
        s.prism(points, y0, y1, mat)
    if kind == "plate":
        s.box(-1.75, 0.02, 3.2, 1.75, back - r, 5.0, "metal")
        s.box(-2.5, -0.1, 3.1, 2.5, 0.12, 5.1, "metal")
        s.box(-2.58, -0.18, 5.0, 2.58, 0.1, 5.16, "metal")
        s.box(-2.58, -0.18, 3.04, 2.58, 0.1, 3.16, "metal")
        for z0, z1, x0, x1 in ((3.3, 3.34, -2.25, 2.25), (4.82, 4.86, -2.25, 2.25), (3.35, 4.81, -2.25, -2.21), (3.35, 4.81, 2.21, 2.25)):
            s.box(x0, -0.125, z0, x1, -0.09, z1, "metal")
        fan([(-0.55, 2.95), (0.55, 2.95), (0.5, 2.35), (0.25, 2.0), (0, 1.88), (-0.25, 2.0), (-0.5, 2.35)], -0.15, back - r - 0.1)
        for side in (-1, 1):  # palms
            for k in range(3):
                q = 2.62 - 0.2 * k
                blade = [(side * 0.4, q - 0.22), (side * 1.4, q - 0.02), (side * (2.4 - 0.3 * k), q + 0.4), (side * 1.3, q + 0.16)]
                fan(blade if side > 0 else blade[::-1], -0.06 - 0.02 * k, 0.12)
            wing = [(side * 0.12, 5.3), (side * 0.5, 5.75), (side * 1.4, 6.35), (side * 1.36, 6.02), (side * 1.02, 5.72), (side * 0.6, 5.42)]
            fan(wing if side > 0 else wing[::-1], -0.12, 0.05)
            soft = len(s.faces)
            s.lathe(side * 2.35, -1.6, [(0.34, 0.012), (0.27, 0.3), (0.08, 0.45), (0.13, 0.9), (0.07, 1.35), (0.05, 1.85), (0.22, 1.98), (0.03, 2.04)], "metal", sides=10)
            _soft(s, soft)
            s.box(side * 2.35 - 0.045, -1.645, 2.0, side * 2.35 + 0.045, -1.555, 3.0, "metal")
            s.box(side * 2.35 - 0.33, -1.64, 2.5, side * 2.35 + 0.33, -1.56, 2.59, "metal")
        soft = len(s.faces)
        s.lathe(0, -0.05, [(0.2, 5.14), (0.27, 5.4), (0.24, 5.75), (0.12, 6.0), (0.14, 6.12), (0.09, 6.26), (0.001, 6.3)], "metal", sides=10)
        _soft(s, soft)
        s.box(-0.45, back - r - 0.12, 0.25, 0.45, back - r + 0.3, 1.8, "metal")
    else:
        s.box(-1.75, 0.02, 3.1, 1.75, back - r, 6.0, "metal")
        s.box(-2.3, -0.06, 3.2, 2.3, 0.12, 5.0, stone)
        for z0, z1, d in ((3.06, 3.22, 0.16), (4.98, 5.14, 0.18), (6.12, 6.26, 0.2)):
            s.box(-2.4, -d, z0, 2.4, 0.13, z1, gold)
        s.box(-2.32, -0.08, 5.12, 2.32, 0.12, 6.14, "metal")
        for i in range(4):
            u = -1.74 + 1.16 * i
            for k in range(6):
                t0, t1 = -1 + k / 3, -1 + (k + 1) / 3
                z0, z1 = 5.4 + 0.45 * t0 * t0, 5.4 + 0.45 * t1 * t1
                s.solid([(u + 0.54 * t0, -0.15, z0 - 0.08), (u + 0.54 * t1, -0.15, z1 - 0.08), (u + 0.54 * t1, -0.07, z1 - 0.08), (u + 0.54 * t0, -0.07, z0 - 0.08)],
                        [(u + 0.54 * t0, -0.15, z0 + 0.08), (u + 0.54 * t1, -0.15, z1 + 0.08), (u + 0.54 * t1, -0.07, z1 + 0.08), (u + 0.54 * t0, -0.07, z0 + 0.08)], gold)
        y = 20.7 - r
        for w, d, z0, z1, mat in ((1.3, 0.95, 0.012, 0.16, "#3f4744"), (1.15, 0.8, 0.15, 0.32, porphyry), (0.95, 0.62, 0.31, 0.5, porphyry), (0.62, 0.42, 0.49, 1.45, porphyry), (0.76, 0.54, 1.44, 1.6, porphyry), (0.7, 0.48, 1.59, 1.72, gold)):
            s.box(-w, y - d, z0, w, y + d, z1, mat)
        soft = len(s.faces)
        s.lathe(0, y, [(0.36, 1.7), (0.52, 1.78), (0.5, 1.86), (0.3, 1.9)], "#23262b", sides=12)
        s.lathe(0, y, [(0.22, 1.89), (0.24, 1.98), (0.2, 2.06), (0.001, 2.12)], gold, sides=10)
        _soft(s, soft)
    _face_in(s, first, at, r)


@_g("paving")
def panth_discs(s, items, proud=0.008):
    """Round slabs let into a floor: [[x, y, diameter], ...]."""
    for x, y, d in items:
        first, m = len(s.verts), 28
        s.verts += [(x + d / 2 * math.cos(TAU * i / m), y + d / 2 * math.sin(TAU * i / m), z) for z in (proud, -0.01) for i in range(m)] + [(x, y, proud)]
        s.faces += [(first + i, first + (i + 1) % m, first + 2 * m) for i in range(m)] + [(first + i, first + (i + 1) % m, first + m + (i + 1) % m, first + m + i) for i in range(m)]
        s.mats += ["paving"] * (2 * m)


@_g("roof")
def panth_dome_stair(s, at, outline, width=0.9, rise=0.24):
    """Straight stairs up the outside of the dome at the angles `at`, over the [radius, z] points of `outline` from the outside in."""
    for turn in at:
        first = len(s.verts)
        for (r0, z0), (r1, z1) in zip(outline, outline[1:]):
            n = max(1, round((z1 - z0) / rise))
            for i in range(n):
                a, b = r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n
                z = z0 + (z1 - z0) * (i + 1) / n
                s.box(-width / 2, b - 0.02, z0 + (z1 - z0) * i / n - 0.35, width / 2, a + 0.12, z + 0.05, "roof")
        a, b = _way(turn)
        s.verts[first:] = [(x * b + y * a, -x * a + y * b, z) for x, y, z in s.verts[first:]]


@_g("wall")
def panth_altar(s, y, width=3.2, steps=3, gradine=0.9, cross=1.6, candles=6, color=WHITE, inlay="#6d2f33", floor=0.0, canopy=0.0, rise=0.17, candle=1.0, cross_color="#a8874a", spread=0.0):
    """The high altar in front of the apse, looking north: steps, the table, a shelf with candlesticks and a cross.
    `canopy` draws a four-columned stone canopy of that height over it; `spread` is the width of the row of candlesticks."""
    w, z = width / 2, floor
    reach = spread / 2 or w * 0.85
    for i in range(steps):
        g = (steps - i) * 0.42
        s.box(-w - 0.4 - g, y - 1.0 - 0.05 * i, z + 0.003, w + 0.4 + g, y + 0.75 + g, z + rise * (i + 1), color)
    z += rise * steps
    s.box(-w, y - 0.5, z - 0.01, w, y + 0.45, z + 0.86, color)
    s.box(-w * 0.86, y + 0.4, z + 0.12, w * 0.86, y + 0.47, z + 0.74, inlay)
    s.box(-w - 0.1, y - 0.6, z + 0.855, w + 0.1, y + 0.56, z + 0.99, color)
    s.box(-max(w * 0.95, reach + 0.15), y - 0.58, z + 0.98, max(w * 0.95, reach + 0.15), y - 0.2, z + 0.98 + gradine * 0.35, color)
    zt = z + 0.98 + gradine * 0.35
    for i in range(candles):
        x = -reach + 2 * reach * i / max(1, candles - 1)
        if abs(x) > 0.25:
            soft = len(s.faces)
            s.lathe(x, y - 0.39, [(a * max(1, candle * 0.8), b * candle) for a, b in ((0.1, 0), (0.03, 0.08), (0.05, 0.3), (0.03, 0.5), (0.07, 0.58), (0.02, 0.6), (0.02, 0.95), (0.001, 0.97))], "#a8874a", sides=8, z=zt - 0.004)
            _soft(s, soft)
    if cross:
        s.box(-0.16, y - 0.5, zt - 0.004, 0.16, y - 0.28, zt + 0.12, "#a8874a")
        s.box(-0.045, y - 0.43, zt + 0.11, 0.045, y - 0.35, zt + cross, cross_color)
        s.box(-cross * 0.24, y - 0.425, zt + cross * 0.66, cross * 0.24, y - 0.355, zt + cross * 0.66 + 0.09, cross_color)
    if canopy:
        for sx in (-1, 1):
            for dy in (-1.3, 1.1):
                _column(s, sx * (w + 0.35), y + dy, z - 0.02, canopy * 0.62, 0.2, shaft="#6d2f33", trim=color, fine=False)
        zc = z - 0.02 + canopy * 0.62
        s.box(-w - 0.65, y - 1.6, zc - 0.01, w + 0.65, y + 1.4, zc + canopy * 0.07, color)
        s.solid([(-w - 0.5, y - 1.45, zc + canopy * 0.065), (w + 0.5, y - 1.45, zc + canopy * 0.065), (w + 0.5, y + 1.25, zc + canopy * 0.065), (-w - 0.5, y + 1.25, zc + canopy * 0.065)],
                [(-0.1, y - 0.2, zc + canopy * 0.36), (0.1, y - 0.2, zc + canopy * 0.36), (0.1, y, zc + canopy * 0.36), (-0.1, y, zc + canopy * 0.36)], color)


@_g("wall")
def panth_canopy(s, y, z, size, height, shaft):
    """A stone canopy on four columns over an altar whose middle is at `y`: a square beam and a low pointed roof."""
    h, col = size / 2, height * 0.58
    for sx in (-1, 1):
        for sy in (-1, 1):
            _column(s, sx * (h - 0.2), y + sy * (h - 0.2), z - 0.28, col + 0.28, 0.17, shaft=shaft, trim="wall", fine=False)
    s.box(-h, y - h, z + col - 0.01, h, y + h, z + col + 0.4, "wall")
    s.box(-h - 0.12, y - h - 0.12, z + col + 0.39, h + 0.12, y + h + 0.12, z + col + 0.52, "wall")
    a, b, top = h - 0.1, 0.25, z + height
    s.solid([(-a, y - a, z + col + 0.51), (a, y - a, z + col + 0.51), (a, y + a, z + col + 0.51), (-a, y + a, z + col + 0.51)],
            [(-b, y - b, top - 0.45), (b, y - b, top - 0.45), (b, y + b, top - 0.45), (-b, y + b, top - 0.45)], "wall")
    s.solid([(-b, y - b, top - 0.46), (b, y - b, top - 0.46), (b, y + b, top - 0.46), (-b, y + b, top - 0.46)], [(-0.02, y - 0.02, top), (0.02, y - 0.02, top), (0.02, y + 0.02, top), (-0.02, y + 0.02, top)], "wall")


@_g("wall")
def panth_side_altars(s, r, at, front=1.29, width=1.8, height=1.0, steps=3, inlay="#5c323b"):
    """Altar tables on low steps before the shrines at the angles `at`; `front` is how far the shrine stands out from the wall `r`."""
    for deg in at:
        first, w = len(s.verts), width / 2
        for i in range(steps):
            g = 0.32 * (steps - i)
            s.box(-w - g, -front - 0.75 - g, 0.014 if i == 0 else 0.15 * i - 0.01, w + g, -front - 0.004 - 0.008 * i, 0.15 * (i + 1), "wall")
        z = 0.15 * steps
        s.box(-w + 0.08, -front - 0.68, z - 0.01, w - 0.08, -front - 0.03, z + height - 0.12, "wall")
        s.box(-w * 0.75, -front - 0.7, z + 0.15, w * 0.75, -front - 0.67, z + height - 0.25, inlay)
        s.box(-w, -front - 0.76, z + height - 0.125, w, -front - 0.036, z + height, "wall")
        _face_in(s, first, deg, r)


@_g("wood")
def panth_benches(s, rows, length, z=0.0, seat=0.45, back=0.9):
    """Plain wooden benches that look south to the altar: [[x of the middle, y], ...]."""
    for x, y in rows:
        h = length / 2
        s.box(x - h, y - 0.2, z + seat - 0.05, x + h, y + 0.2, z + seat, "wood")
        s.box(x - h, y + 0.17, z + seat + 0.12, x + h, y + 0.21, z + back, "wood")
        for u in (-h + 0.05, h - 0.13):
            s.box(x + u, y - 0.18, z + 0.002, x + u + 0.08, y + 0.18, z + seat - 0.045, "wood")
            s.box(x + u + 0.01, y + 0.165, z + seat - 0.055, x + u + 0.07, y + 0.215, z + back - 0.01, "wood")


# ---------------------------------------------------------------- later additions

@_g("wall")
def panth_belfry(s, width, depth, height, base, arch_w, arch_h, storeys=1, arches=1, sill=0.35, thickness=0.6, cap="dome", cap_height=2.5, cross=1.0, trim=WHITE, roof="#6f7378",
                 cornice=0.5, reach=0.5, bells=True, strips=0.5):
    """A bell tower, its middle at the origin: a plain foot `base` high, then `storeys` open on all four sides in `arches` round
    arches each, a cornice that stands out by `reach`, and a `pyramid`, `dome` or `ogee` cap with a ball and cross. `height` is up to the cornice's top."""
    hx, hy, tier = width / 2, depth / 2, (height - base) / storeys
    ring = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]

    def molding(z, d, h):
        s.sweep([(-0.05, 0)] + _cornice(d, h) + [(-0.05, h)], [(x, y, z) for x, y in ring], trim, closed=True)
    s.box(-hx, -hy, 0, hx, hy, base, "wall")
    half = arch_w / 2
    for k in range(storeys):
        z, last = base + k * tier, k == storeys - 1
        c = cornice if last else cornice * 0.55
        tools = [_box_body(-hx + thickness, -hy + thickness, z + sill, hx - thickness, hy - thickness, z + tier - c - 0.1)]
        for i in range(arches):
            u = (i + 0.5) / arches - 0.5
            tools.append(_tunnel(u * (width - 2 * strips if arches > 1 else width), half, z + sill + arch_h - half, z + sill, -hy - 1, hy + 1))
            verts, faces = _tunnel(u * (depth - 2 * strips if arches > 1 else depth), half, z + sill + arch_h - half, z + sill, -hx - 1, hx + 1)
            tools.append(([(y, x, q) for x, y, q in verts], faces))
        _cut(s, _box_body(-hx, -hy, z - 0.004, hx, hy, z + tier - 0.02), tools, "wall")
        if strips:  # flat piers at the corners
            for x in (-1, 1):
                for y in (-1, 1):
                    s.box(min(x * (hx + 0.09), x * (hx - strips)), min(y * (hy + 0.09), y * (hy - strips)), z + 0.012, max(x * (hx + 0.09), x * (hx - strips)), max(y * (hy + 0.09), y * (hy - strips)), z + tier - c + 0.03, trim)
        if bells:
            s.lathe(0, 0, [(0.62, 0), (0.52, 0.12), (0.4, 0.5), (0.3, 0.8), (0.05, 0.9)], BRONZE, sides=12, z=z + sill + arch_h * 0.5)
            s.rod((0, 0, z + sill + arch_h * 0.5 + 0.85), (0, 0, z + tier - c - 0.08), 0.05, BRONZE, sides=6)
        molding(z + tier - c, reach if last else reach * 0.5, c)
    z, gx, gy = height - 0.03, hx + reach * 0.6, hy + reach * 0.6
    if cap == "pyramid":
        s.solid([(-gx, -gy, z), (gx, -gy, z), (gx, gy, z), (-gx, gy, z)], [(-0.06, -0.06, z + cap_height), (0.06, -0.06, z + cap_height), (0.06, 0.06, z + cap_height), (-0.06, 0.06, z + cap_height)], roof)
    else:
        shape = [(1, 0), (0.98, 0.18), (0.9, 0.38), (0.74, 0.58), (0.5, 0.76), (0.25, 0.9), (0.05, 1)] if cap == "dome" else [(1, 0), (0.97, 0.15), (0.85, 0.32), (0.6, 0.48), (0.36, 0.62), (0.2, 0.78), (0.05, 1)]
        s.box(-gx, -gy, z, gx, gy, z + 0.16, roof)
        first = len(s.verts)
        s.lathe(0, 0, [(a, cap_height * b) for a, b in shape], roof, sides=20, z=z + 0.15)
        s.verts[first:] = [(x * hx * 0.94, y * hy * 0.94, q) for x, y, q in s.verts[first:]]
        z += 0.15
    s.lathe(0, 0, [(0.08, 0), (0.24, 0.16), (0.28, 0.34), (0.2, 0.54), (0.001, 0.62)], BRONZE, sides=10, z=z + cap_height - 0.05)
    if cross:
        q = z + cap_height + 0.5
        s.box(-0.04, -0.04, q, 0.04, 0.04, q + cross, BRONZE)
        s.box(-cross * 0.3, -0.036, q + cross * 0.6, cross * 0.3, 0.036, q + cross * 0.6 + 0.08, BRONZE)


@_g("wall")
def panth_balustrade(s, runs, z, height=1.2, spacing=0.45, posts=3.0, thick=0.3):
    """A stone balustrade along level runs [[x, y], ...]: a foot, small turned posts, a top rail and square piers."""
    for path in runs:
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            first, length = len(s.verts), math.hypot(x1 - x0, y1 - y0)
            s.box(0, -thick / 2, 0, length, thick / 2, height * 0.18, "wall")
            s.box(0, -thick / 2, height * 0.84, length, thick / 2, height, "wall")
            n = max(1, round(length / posts))
            for i in range(n + 1):
                u = length * i / n
                s.box(u - thick * 0.6, -thick * 0.6, 0.002, u + thick * 0.6, thick * 0.6, height + 0.04, "wall")
            n = max(1, round(length / spacing))
            for i in range(n):
                soft = len(s.faces)
                s.lathe(length * (i + 0.5) / n, 0, [(0.06, height * 0.17), (0.1, height * 0.36), (0.05, height * 0.62), (0.08, height * 0.85)], "wall", sides=6)
                _soft(s, soft)
            _spin(s, first, x0, y0, math.atan2(y1 - y0, x1 - x0), z)


@_g("metal")
def panth_railing(s, runs, z, height=1.6, spacing=0.16, posts=2.2):
    """An iron railing along [[x, y], ...] runs."""
    for path in runs:
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            length = math.hypot(x1 - x0, y1 - y0)
            s.rod((x0, y0, z + height - 0.12), (x1, y1, z + height - 0.12), 0.025, "metal", sides=4)
            s.rod((x0, y0, z + 0.15), (x1, y1, z + 0.15), 0.025, "metal", sides=4)
            n = max(1, round(length / spacing))
            for i in range(n + 1):
                x, y, big = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, i % max(1, round(posts / spacing)) == 0 or i == n
                s.rod((x, y, z), (x, y, z + height + (0.1 if big else 0)), 0.035 if big else 0.012, "metal", sides=4)


@_g("wall")
def panth_mounts(s, items):
    """Plain figures and blocks set on ledges: [[x, y, z, height, color], ...], stand-ins for lost sculpture."""
    for x, y, z, h, color in items:
        s.box(x - h * 0.2, y - h * 0.2, z - 0.01, x + h * 0.2, y + h * 0.2, z + h * 0.1, color or "wall")
        _figure(s, x, y, z + h * 0.095, h * 0.9, color or "wall")


@_g("wall")
def panth_mosaic(s, at, axis, z, radius, deep, items, frame="#6f5522", ground="#2c5468", star="#b9a06a"):
    """Pictures of sunk panels on a gold half dome whose middle lies `axis` out at height `z`: `items` {kind octagon or cross, turn, up, size}, `turn` and `up` in degrees from the back."""
    a, b = _way(at)
    for o in items:
        t, e, q = math.radians(o["turn"]), math.radians(o["up"]), o["size"]
        if o["kind"] == "cross":
            shape = [(u * q, v * q) for u, v in ((-.32, -1), (.32, -1), (.32, -.32), (1, -.32), (1, .32), (.32, .32), (.32, 1), (-.32, 1), (-.32, .32), (-1, .32), (-1, -.32), (-.32, -.32))]
        else:
            shape = [(q * math.cos(TAU * (i + 0.5) / 8), q * math.sin(TAU * (i + 0.5) / 8)) for i in range(8)]
        burst = [(q * (0.42 if i % 2 else 0.13) * math.cos(TAU * i / 16), q * (0.42 if i % 2 else 0.13) * math.sin(TAU * i / 16)) for i in range(16)]
        inner = [(u - math.copysign(0.09, u), v - math.copysign(0.09, v)) for u, v in shape] if o["kind"] == "cross" else [(u * 0.87, v * 0.87) for u, v in shape]
        for points, proud, color in ((shape, 0.06, frame), (inner, 0.08, ground), (burst, 0.10, star)):
            first = len(s.verts)
            for u, v in points + [(0, 0)]:
                d = [math.cos(e) * math.sin(t) + u / radius * math.cos(t) - v / radius * math.sin(e) * math.sin(t),
                     math.cos(e) * math.cos(t) - u / radius * math.sin(t) - v / radius * math.sin(e) * math.cos(t), math.sin(e) + v / radius * math.cos(e)]
                k = math.hypot(*d)
                x, y, h = d[0] / k * (radius - proud), axis + d[1] / k * (deep - proud), z + d[2] / k * (radius - proud)
                s.verts.append((x * b + y * a, -x * a + y * b, h))
            n = len(points)
            s.faces += [(first + i, first + n, first + (i + 1) % n) for i in range(n)]
            s.mats += [color] * n


@_g("wall")
def panth_rear_walls(s, xs, thick, outer, back, half, height, niche, piers=(), low=0.0, cover=None, ends=None, windows=(), small=(), frieze=None, trim=WHITE, arch=None):
    """The parallel brick walls that join the back of the round wall to the long wall behind it.

    `xs` middle lines of the walls on each side, `thick` their thickness (one number each), `back` [near face y, far face y] of the long
    wall that is `half` wide to each side, `niche` {w, sill, head} the round niche in its south face, `piers` [[x0, x1, top], ...] broken stumps standing higher; `cover` [bottom, top] the flat top of the vaulted corridors between them.
    `ends` raises the two end walls to that height under a coping, with `windows` {side, y, w, z0, z1, round, arch: [span, spring, rise, ring]}; `small` niches [[x, w, z0, z1, round], ...] and a marble `frieze` [x0, x1, z0, z1] on the back wall.
    """
    for x, t in zip(xs, thick):
        for side in (-1, 1):
            reach = -math.sqrt(max(0.0, (outer - 0.5) ** 2 - x * x)) if x < outer - 0.5 else -8.0
            top = ends if ends and x == max(xs) else cover[1] - 0.06 if cover else height - 0.02
            s.box(side * x - t / 2, back[0] - 0.02, low, side * x + t / 2, reach, top, "wall")
            if ends and x == max(xs):  # coping
                s.box(side * x - t / 2 - 0.08, back[1] - 0.06, top - 0.01, side * x + t / 2 + 0.08, reach - 0.05, top + 0.22, trim)
                s.box(side * x - t / 2 + 0.012, back[1] + 0.012, height - 0.3, side * x + t / 2 - 0.012, back[0], top, "wall")
    n, spring = niche["w"] / 2, niche["head"] - niche["w"] / 2
    deep, loops = min(n, back[0] - back[1] - 0.4), []
    for z, k in [(niche["sill"], 1)] + [(spring + n * math.sin(math.pi / 2 * i / 8), max(0.004, math.cos(math.pi / 2 * i / 8))) for i in range(9)]:
        loops.append([(n * k, back[1] - 0.5, z)] + [(n * k * math.cos(math.pi * i / 14), back[1] + deep * k * math.sin(math.pi * i / 14), z) for i in range(15)] + [(-n * k, back[1] - 0.5, z)])
    tools = [_loft(loops)]
    for x, w, z0, z1, round_ in small:  # shallow niches beside the big one
        tools.append(_tunnel(x, w / 2, z1 - w / 2, z0, back[1] - 1, back[1] + 0.8) if round_ else _box_body(x - w / 2, back[1] - 1, z0, x + w / 2, back[1] + 0.8, z1))
    _cut(s, _box_body(-half, back[1], low, half, back[0], height), tools, "wall")
    for o in windows:  # in the end walls, under brick arches
        x, first, w = max(xs) + thick[-1] / 2, len(s.verts), o["w"] / 2
        if o.get("round"):
            s.prism([(w * math.cos(math.pi * i / 10), o["z0"] + (o["z1"] - o["z0"]) * math.sin(math.pi * i / 10)) for i in range(11)], -0.03, 0.05, DARK)
        else:
            s.box(-w, -0.03, o["z0"], w, 0.05, o["z1"], DARK)
        span, spring, rise, ring = o["arch"]
        loops = []
        for i in range(15):
            c, n = math.cos(math.pi * i / 14), math.sin(math.pi * i / 14)
            loops.append([((span / 2 + g) * c, q, spring + (rise + g) * n) for g, q in ((0, 0.04), (0, -0.05), (ring, -0.05), (ring, 0.04))])
        _add_body(s, _loft(loops), arch or "wall")
        _spin(s, first, o["side"] * x, o["y"], o["side"] * math.pi / 2)
    if frieze:
        x0, x1, z0, z1 = frieze
        s.box(x0, back[1] - 0.12, z0, x1, back[1] + 0.1, z0 + (z1 - z0) * 0.62, trim)
        s.sweep([(-0.1, 0)] + _cornice(0.7, (z1 - z0) * 0.38) + [(-0.1, (z1 - z0) * 0.38)], [(x0, back[1], z0 + (z1 - z0) * 0.62), (x1, back[1], z0 + (z1 - z0) * 0.62)], trim)
    if cover:
        _cut(s, _box_body(-xs[-1] - 0.3, back[0] - 0.01, cover[0], xs[-1] + 0.3, -8, cover[1]), [_round_plug(outer - 0.3, cover[0] - 1, cover[1] + 1)], "wall")
    for x0, x1, top in piers:  # ragged tops
        s.solid([(x0, back[1] + 0.1, height - 0.05), (x1, back[1] + 0.1, height - 0.05), (x1, back[0] - 0.1, height - 0.05), (x0, back[0] - 0.1, height - 0.05)],
                [(x0 + 0.1, back[1] + 0.4, top - 0.7), (x1 - 0.5, back[1] + 0.3, top), (x1 - 0.3, back[0] - 0.4, top - 0.4), (x0 + 0.3, back[0] - 0.3, top - 1.1)], "wall")
