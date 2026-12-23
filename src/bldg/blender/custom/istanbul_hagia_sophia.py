"""Hagia Sophia, Istanbul (istanbul-hagia-sophia): this building's own generators.

Everything is drawn round the center of the dome: x runs toward the apse, y toward the north side, z = 0 is the
nave floor, meters. `plan` is the outline of the great nave, the same in every part that must meet it:
  ax, ay   half the clear square under the dome (toward the apse, toward the side)
  arch     how deep the two great arches toward the half domes are
  R        radius of the half domes; their centers stand at x = +-(ax + arch)
  spring   height of the centers of the great arches and of all the half domes; the walls stand upright below it
  conch    [degrees off the axis, radius] of the smaller half domes
  barrel   [radius, length, spring] of the tunnel vault between a half dome and the apse (or the west window)
  apse     radius of the apse
  side     how far the side walls and arcades stand back behind the square (under the two side arches)
How the curved shells meet: a sphere cut by an upright plane gives an upright circle. The pendentives are one sphere
cut by the planes of the four great arches, and each smaller half dome begins at exactly the circle where its plane cuts
the half dome, so the edges are the same curve and nothing stays open. The tunnel vaults are cut out by their own shape.
"""
import math

from ..generators import generator

try:
    import bmesh
    import bpy
    from mathutils import Vector
except ImportError:  # the validator reads this file without Blender
    bpy = None

B = "istanbul-hagia-sophia"
LIT = "~#dfe5e6"  # a window seen from inside, against the day
PI = math.pi


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


# ---------------------------------------------------------------- small tools

def _quad(s, a, b, c, d, mat, smooth=False):
    i = len(s.verts)
    pts = [a, b, c, d]
    if math.dist(c, d) < 1e-6:
        pts = [a, b, c]
    elif math.dist(a, b) < 1e-6:
        pts = [a, c, d]
    s.verts += [tuple(p) for p in pts]
    s.faces.append(tuple(range(i, i + len(pts))))
    s.mats.append(mat)
    if smooth:
        s.wraps[len(s.faces) - 1] = {}


def _grid(s, rows, mat, smooth=True):
    """One curved sheet through rows of points (shared corners, so it is shaded smooth)."""
    i, n = len(s.verts), len(rows[0])
    s.verts += [tuple(p) for r in rows for p in r]
    if smooth:  # lengths along the sheet and up it, for the texture: neighbors share them, which keeps the file small
        wide = max(rows, key=lambda r: sum(math.dist(p, q) for p, q in zip(r, r[1:])))
        us, vs = [0.0], [0.0]
        for p, q in zip(wide, wide[1:]):
            us.append(us[-1] + math.dist(p, q))
        for p, q in zip(rows, rows[1:]):
            vs.append(vs[-1] + math.dist(p[n // 2], q[n // 2]))
    for a in range(len(rows) - 1):
        for b in range(n - 1):
            f = [i + a * n + b, i + a * n + b + 1, i + (a + 1) * n + b + 1, i + (a + 1) * n + b]
            pts = [s.verts[k] for k in f]
            keep = [k for m, k in enumerate(f) if math.dist(pts[m], pts[m - 1]) > 1e-6]
            if len(keep) > 2:
                s.faces.append(tuple(keep))
                s.mats.append(mat)
                if smooth:
                    s.wraps[len(s.faces) - 1] = {k: (us[(k - i) % n], vs[(k - i) // n]) for k in keep}


def _spin(s, x, y, profile, mat, sides, z=0.0):
    """An outline [(radius, height)] spun round an upright axis, shaded smooth all over: small round things in numbers."""
    _grid(s, [[(x + r * math.cos(2 * PI * k / sides), y + r * math.sin(2 * PI * k / sides), z + h) for k in range(sides + 1)] for r, h in profile], mat)


def _rod(s, p, q, radius, mat, sides=3):
    """A thin straight bar, shaded round, without the ends nobody sees: lattices and rails in numbers."""
    d = Vector(q) - Vector(p)
    a = d.orthogonal().normalized() * radius
    b = d.normalized().cross(a)
    ring = [a * math.cos(2 * PI * k / sides) + b * math.sin(2 * PI * k / sides) for k in range(sides + 1)]
    _grid(s, [[tuple(Vector(e) + o) for o in ring] for e in (p, q)], mat)


def _stub(s, place, x0, x1, w, z0, z1, h0, h1, mat, cap):
    """A short prop standing out of a wall, with a lead top sloping from h0 at the wall to h1: only the faces one can see."""
    _grid(s, [[place(x, y, z) for x, y in ((x0, -w), (x1, -w), (x1, w), (x0, w))] for z in (z0, z1)], mat, False)
    if not cap:
        return
    v, e = w + 0.06, x1 + 0.06
    lo = [place(x, y, z1) for x, y in ((x0, -v), (e, -v), (e, v), (x0, v))]
    hi = [place(x, y, z) for x, y, z in ((x0, -v, h0), (e, -v, h1), (e, v, h1), (x0, v, h0))]
    _grid(s, [lo, hi], cap, False)
    _quad(s, *hi, cap)


def _sheet(s, polygon, holes, f, mat, back=None, reveal=None, rim=False):
    """A flat drawing (outline and holes, [(u, v)]) laid on any surface: `f(u, v)` is its front, `back(u, v)` the
    far end of the holes' sides. The back itself is drawn when `rim` is true."""
    from mathutils.geometry import tessellate_polygon
    rings = [[p for n, p in enumerate(r) if math.dist(p, r[n - 1]) > 1e-6] for r in [polygon, *holes]]
    flat = [p for r in rings for p in r]
    tris = tessellate_polygon([[Vector((u, v, 0)) for u, v in r] for r in rings])
    i = len(s.verts)
    s.verts += [tuple(f(*p)) for p in flat]
    s.faces += [tuple(i + k for k in t) for t in tris]
    s.mats += [mat] * len(tris)
    if back:
        j = len(s.verts)
        s.verts += [tuple(back(*p)) for p in flat]
        if rim:
            s.faces += [tuple(j + k for k in t) for t in tris]
            s.mats += [mat] * len(tris)
        n = 0
        for k, r in enumerate(rings):
            if k or rim:
                for m in range(len(r)):
                    a, b = n + m, n + (m + 1) % len(r)
                    s.faces.append((i + a, i + b, j + b, j + a))
                    s.mats.append(reveal or mat)
                    if k and len(r) > 4 and m > 1 and m < len(r) - 1:  # the arch of an opening curves
                        s.wraps[len(s.faces) - 1] = {q: (m * 0.3 + (q in (i + b, j + b)) * 0.3, float(q >= j)) for q in (i + a, i + b, j + b, j + a)}
            n += len(r)


def _arched(at, sill, head, width, n=None, grow=0.0, flat=False):
    """Outline of a round-headed opening, counter-clockwise from the bottom left."""
    h = width / 2 + grow
    n = n or (4 if width < 1.7 else 6 if width < 3 else 10)
    if flat:
        return [(at - h, sill - grow), (at + h, sill - grow), (at + h, head + grow), (at - h, head + grow)]
    z = max(sill, head - width / 2)
    return [(at - h, sill - grow), (at + h, sill - grow)] + [(at + h * math.cos(PI * k / n), z + h * math.sin(PI * k / n)) for k in range(n + 1)]


def _pane(s, ring, f, g, bars=(3, 5), bar="#cfc8b8", w=0.05):
    """Window glass: dark from outside (`f`), bright from inside (`g`), with the bars of a pierced marble frame."""
    for h, mat in ((f, "glass"), (g, LIT)):
        i = len(s.verts)
        s.verts += [tuple(h(*p)) for p in ring]
        s.faces.append(tuple(range(i, i + len(ring))))
        s.mats.append(mat)
    us, vs = [p[0] for p in ring], [p[1] for p in ring]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    r = (u1 - u0) / 2
    round_top = len(ring) > 4
    mid, z = (u0 + u1) / 2, v1 - r if round_top else v1

    def lift(h, other):
        return lambda u, v: tuple(a + (a - b) * 1.2 for a, b in zip(h(u, v), other(u, v)))
    for h in (lift(f, g), lift(g, f)):
        for k in range(1, bars[0]):
            u = u0 + (u1 - u0) * k / bars[0]
            top = z + math.sqrt(max(0, r * r - (u - mid) ** 2)) if round_top else v1
            _quad(s, h(u - w, v0), h(u + w, v0), h(u + w, top), h(u - w, top), bar)
        for k in range(1, bars[1]):
            v = v0 + (v1 - v0) * k / bars[1]
            half = r if v <= z else math.sqrt(max(0, r * r - (v - z) ** 2))
            _quad(s, h(mid - half, v - w), h(mid + half, v - w), h(mid + half, v + w), h(mid - half, v + w), bar)


def _mesh(bm, name="hsoph"):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)


def _loft_obj(low, high):
    """A closed block between two matching rings of 3D points."""
    bm = bmesh.new()
    a, b = [[bm.verts.new(p) for p in ring] for ring in (low, high)]
    bm.faces.new(a[::-1])
    bm.faces.new(b)
    for k in range(len(a)):
        m = (k + 1) % len(a)
        bm.faces.new((a[k], a[m], b[m], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh(bm)


def _prism_obj(ring, z0, z1):
    """A closed upright block over a plan outline."""
    return _loft_obj([(x, y, z0) for x, y in ring], [(x, y, z1) for x, y in ring])


def _tunnel_obj(ring, origin, out, near, far):
    """A closed bar with the cross-section `ring` [(along, up)] running outward from `near` to `far`: cuts a window."""
    (ox, oy), c, n = origin, math.cos(out), math.sin(out)
    return _loft_obj(*([(ox + d * c - u * n, oy + d * n + u * c, v) for u, v in ring] for d in (near, far)))


def _subtract(obj, cutters):
    scene = bpy.context.scene.collection.objects
    for c in [*cutters, obj]:
        if c.name not in scene:
            scene.link(c)
    for c in cutters:
        m = obj.modifiers.new("cut", "BOOLEAN")
        m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", c
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj.modifiers.clear()
    obj.data = me
    for c in cutters:
        bpy.data.objects.remove(c, do_unlink=True)
    return obj


def _shell_obj(cx, cy, cz, r, thick, a0, a1, cols=24, rows=10, planes=()):
    """Part of a hollow half sphere from azimuth a0 to a1 (degrees), cut by upright `planes` [(direction in degrees,
    distance from the center)], as a closed solid `thick` meters outward (0 leaves a single sheet)."""
    bm = bmesh.new()
    grid = []
    for j in range(rows):
        e = PI / 2 * j / rows
        q = r * math.cos(e)
        grid.append([bm.verts.new((cx + q * math.cos(t), cy + q * math.sin(t), cz + r * math.sin(e))) for t in (math.radians(a0 + (a1 - a0) * k / cols) for k in range(cols + 1))])
    tip = bm.verts.new((cx, cy, cz + r))
    for j in range(rows):
        for k in range(cols):
            up = (tip,) if j == rows - 1 else (grid[j + 1][k + 1], grid[j + 1][k])
            bm.faces.new((grid[j][k], grid[j][k + 1], *up)).smooth = True
    for ang, dist in planes:
        d = Vector((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0))
        bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=Vector((cx, cy, cz)) + d * dist, plane_no=d, clear_outer=True)
        mid = Vector((cx, cy, cz)) + d * dist  # new points lie on the flat facets: put them back on the true circle
        q = math.sqrt(r * r - dist * dist)
        for v in bm.verts:
            off = v.co - mid
            if abs(off.dot(d)) < 1e-4 and off.length > 1e-6:
                v.co = mid + off * (q / off.length)
    if thick:  # every point pushed straight out from the center, and the rim closed
        inner = list(bm.faces)
        rim = [e for e in bm.edges if e.is_boundary]
        center, twin = Vector((cx, cy, cz)), {}
        for v in list(bm.verts):
            q = v.co - center
            twin[v] = bm.verts.new(center + q * ((r + thick) / q.length))
        for f in inner:
            bm.faces.new([twin[v] for v in reversed(f.verts)]).smooth = True
        for e in rim:
            a, b = e.verts
            bm.faces.new((a, b, twin[b], twin[a]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh(bm)


def _roll(s, path, azimuth, half, high, mat):
    """A raised roll of lead along a path that runs up a dome: a low ridge."""
    t, c, n = (-math.sin(azimuth), math.cos(azimuth)), math.cos(azimuth), math.sin(azimuth)
    a = [(x + t[0] * half, y + t[1] * half, z - 0.02) for x, y, z in path]
    b = [(x + c * high * 0.7, y + n * high * 0.7, z + high) for x, y, z in path]
    d = [(x - t[0] * half, y - t[1] * half, z - 0.02) for x, y, z in path]
    _grid(s, [a, b, d], mat)


# ---------------------------------------------------------------- the plan every part shares

def _cuts(p):
    """[(degrees off the axis, distance of the cutting plane, radius)]: two smaller half domes and the tunnel vault."""
    (a, r), rb, R = p["conch"], p["barrel"][0], p["R"]
    dc = math.sqrt(R * R - r * r)
    return [(a, dc, r), (-a, dc, r), (0, math.sqrt(R * R - rb * rb), rb)]


def _end(p, grow=0.0, apse=True, n=10):
    """The nave's outline at the apse end, from the south-east pier round to the north-east one."""
    cx, R, (a, r), (rb, long) = p["ax"] + p["arch"], p["R"], p["conch"], p["barrel"][:2]
    half, hb = math.degrees(math.asin(r / R)), math.degrees(math.asin(rb / R))
    db, dc, g = math.sqrt(R * R - rb * rb), math.sqrt(R * R - r * r), grow

    def at(q, d):
        return cx + q * math.cos(math.radians(d)), q * math.sin(math.radians(d))
    pts = [(p["ax"] - g, -p["ay"] - p.get("side", 0) - g), (p["ax"] - g, -p["ay"] - g), (cx, -R - g)] + [at(R + g, -90 + (90 - a - half) * k / 2) for k in (1, 2)]
    c1 = at(dc, -a)
    pts += [(c1[0] + (r + g) * math.cos(t), c1[1] + (r + g) * math.sin(t)) for t in (math.radians(-a - 90 + 180 * k / n) for k in range(1, n))]
    pts += [at(R + g, -a + half), at(R + g, -hb)]
    x1 = cx + db + long
    if apse:
        ra = p["apse"]
        pts.append((x1, -rb - g))
        pts += [(x1 + (ra + g) * math.cos(t), (ra + g) * math.sin(t)) for t in (math.radians(-90 + 180 * k / 12) for k in range(13))]
    else:
        pts.append((x1 + g, -rb - g))
    lower, middle = [q for q in pts if q[1] < -1e-6], [q for q in pts if abs(q[1]) <= 1e-6]
    return lower + middle + [(x, -y) for x, y in reversed(lower)]


def _nave(p, grow=0.0):
    """The whole outline of the nave, counter-clockwise, `grow` meters outside its walls."""
    ring = _end(p, grow) + [(-x, -y) for x, y in _end(p, grow, apse=False)]
    return [q for n, q in enumerate(ring) if math.dist(q, ring[n - 1]) > 1e-4]


def _turn(s, start, end):
    """What was drawn for the apse end goes to the `end` "E" or "W"."""
    if end == "W":
        s.verts[start:] = [(-x, -y, z) for x, y, z in s.verts[start:]]


# ---------------------------------------------------------------- vaults of the nave

@_g()
def hsoph_pendentives(s, plan, ring, rows=12, cols=12):
    """The four curved triangles that carry the round dome on four arches, and the upright band up to its cornice at `ring`."""
    ax, ay, z = plan["ax"], plan["ay"], plan["spring"]
    for sx in (1, -1):
        for sy in (1, -1):
            g = []
            for j in range(rows + 1):
                h = math.sin(PI / 2 * j / rows)
                q = math.sqrt(max(1.0, 2 - h * h))
                lo = math.acos(min(1, 1 / q))
                span = PI / 2 - 2 * lo
                g.append([(sx * ax * q * math.cos(lo + span * k / cols), sy * ay * q * math.sin(lo + span * k / cols), z + ax * h) for k in range(cols + 1)])
            g.append([(x, y, ring) for x, y, _ in g[-1]])
            _grid(s, g, "wall")


@_g()
def hsoph_great_arches(s, plan, side_depth, n=28):
    """The undersides of the four great arches: two open to the half domes, two over the window walls at the sides."""
    ax, ay, z, d, R = plan["ax"], plan["ay"], plan["spring"], plan["arch"], plan["R"]
    A = [PI * k / n for k in range(n + 1)]
    for t in (1, -1):  # toward the half domes the arch narrows from the square's side to the half dome's radius
        _grid(s, [[(t * x, y * math.cos(a), z + h * math.sin(a)) for a in A] for x, y, h in ((ax, ay, ax), (ax + d, R, R))], "wall")
        _grid(s, [[(ax * math.cos(a), t * y, z + ax * math.sin(a)) for a in A] for y in (ay, ay + side_depth)], "wall")


@_g("wall", "roof")
def hsoph_half_dome(s, plan, foot, end="E", part="inner", thickness=0.35, windows=(), lead=1.3, rolls=16, fins=(), top=None, ring=None):
    """One of the two great half domes with the openings of its smaller half domes and its tunnel vault cut out.

    `part` "inner" is the vault seen from the nave; "drum" the wall round its windows outside, up to `foot`; "lead" its
    roof from there up to `top`. `fins` are the angles of the short props round the drum. `windows` are [degrees off the axis, sill, head, width]; `lead`: how far the outside stands off.
    `ring` [radius, foot, head] is the smaller upper ring with niches and short props that carries the lead cap.
    """
    start = len(s.verts)
    cx, z, R, cuts = plan["ax"] + plan["arch"], plan["spring"], plan["R"], _cuts(plan)
    Ro = R + lead
    if part == "inner":
        obj = _shell_obj(cx, 0, z, R, thickness, -90, 90, cols=26, rows=9, planes=[(a, d) for a, d, _ in cuts[:2]])
        rb, zb = plan["barrel"][0], plan["barrel"][2]
        tools = [_tunnel_obj([(-rb, z - 5), (rb, z - 5)] + [(rb * math.cos(PI * k / 18), zb + rb * math.sin(PI * k / 18)) for k in range(19)], (cx, 0), 0, R * 0.5, R + 3)]
        tools += [_tunnel_obj(_arched(0, w[1], w[2], w[3]), (cx, 0), math.radians(w[0]), R * 0.4, R + 2) for w in windows]
        s.blender(_subtract(obj, tools) if tools else obj, "wall")
        for deg, sill, head, w in windows:
            c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))

            def at(q, c=c, n=n):
                return lambda u, v: (cx + q * c - u * n, q * n + u * c, v)
            ring = _arched(0, sill, head, w, grow=-0.012)
            for a, b in zip(ring, ring[1:] + ring[:1]):  # the sides of the window, from the vault out to the drum
                qa, qb = (math.sqrt(max(1, R * R - (v - z) ** 2 - u * u)) + 0.05 for u, v in (a, b))
                _quad(s, at(qa)(*a), at(qb)(*b), at(Ro - 0.2)(*b), at(Ro - 0.2)(*a), "+#cdbf9d")
            _pane(s, _arched(0, sill, head, w, grow=0.02), at(Ro - 0.28), at(Ro - 0.31), (2, 3))
    elif part == "drum":
        def at(q):
            return lambda u, v: (cx + q * math.cos(u / Ro), q * math.sin(u / Ro), v)

        def low(deg):  # it stands on the backs of the smaller half domes and the tunnel vault, never inside them
            best = z - 3
            for a, d, r in cuts:
                w, x = Ro * math.sin(math.radians(deg - a)), Ro * math.cos(math.radians(deg - a)) - d
                left = (r + 0.45) ** 2 - w * w - (x * x if a else 0)
                if x > 0 and left > 0:
                    best = max(best, z + math.sqrt(left))
            return best
        stops = {-90.0, 90.0, *(e for w in windows for e in (w[0] - 5, w[0] + 5))}
        for a, b in zip(sorted(stops), sorted(stops)[1:]):
            stops |= {a + (b - a) * i / max(1, math.ceil((b - a) / 11)) for i in range(math.ceil((b - a) / 11))}
        stops = sorted(stops)
        for a, b in zip(stops, stops[1:]):
            foot_line = [(math.radians(a + (b - a) * i / 5) * Ro, low(a + (b - a) * i / 5)) for i in range(6)]
            _sheet(s, foot_line + [(math.radians(b) * Ro, foot), (math.radians(a) * Ro, foot)],
                   [_arched(math.radians(w[0]) * Ro, w[1], w[2], w[3]) for w in windows if a < w[0] < b], at(Ro), "wall", back=at(Ro - 0.3))
        for deg in fins:
            c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            _stub(s, lambda x, y, v: (cx + (Ro + x) * c - y * n, (Ro + x) * n + y * c, v), -0.1, 1.0, 0.36, low(deg) - 0.6, foot - 0.75, foot - 0.1, foot - 0.6, "wall", "#4b5258")
        if ring:
            q, z0, z1 = ring
            n = 14
            A = [math.radians(-90 + 180 * k / 28) for k in range(29)]
            _grid(s, [[(cx + q * math.cos(a), q * math.sin(a), v) for a in A] for v in (z0 - 0.4, z1)], "wall")
            for k in range(n):
                a = math.radians(-90 + 180 * (k + 0.5) / n)
                c, m = math.cos(a), math.sin(a)
                i = len(s.verts)  # a round-headed niche in shadow
                s.verts += [(cx + (q + 0.04) * c - u * m, (q + 0.04) * m + u * c, v) for u, v in _arched(0, z0 + 0.25, z1 - 0.2, 1.25)]
                s.faces.append(tuple(range(i, len(s.verts))))
                s.mats.append("+#5b4a42")
                if k:
                    a = math.radians(-90 + 180 * k / n)
                    c, m = math.cos(a), math.sin(a)
                    _stub(s, lambda x, y, v: (cx + (q + x) * c - y * m, (q + x) * m + y * c, v), -0.05, 1.5, 0.32, z0 - 0.6, z1 - 0.9, z1 - 0.1, z1 - 0.75, "wall", "#59626a")
    elif ring:
        q, z0, z1 = ring
        A = [math.radians(-90 + 180 * k / 30) for k in range(31)]
        _grid(s, [[(cx + m * math.cos(a), m * math.sin(a), v) for a in A] for m, v in ((Ro - 0.1, foot - 0.02), (Ro + 0.2, foot - 0.02), (Ro + 0.2, foot + 0.12), (q - 0.05, z0 + 0.1))], "roof")
        _lead_cap(s, cx, 0, q, z1, top, -90, 90, 30, rolls)
    else:
        _lead_cap(s, cx, 0, Ro, foot, top or z + Ro, -90, 90, 30, rolls)
    _turn(s, start, end)


def _lead_cap(s, cx, cy, q, foot, top, a0, a1, cols, rolls, steps=9, hang=0.0, flat=False):
    """A round lead roof over part of a circle of radius q: an eave at `foot`, then a curve up to a point at `top`."""
    path = [(q - 0.1, foot - 0.02 - hang), (q + 0.22, foot - 0.02 - hang), (q + 0.22, foot + 0.12)]
    path += [((q + 0.17) * math.cos(PI / 2 * j / steps), foot + 0.14 + (top - foot - 0.14) * math.sin(PI / 2 * j / steps)) for j in range(steps + 1)]
    if flat:  # a low curve
        path[3:] = [((q + 0.17) * (1 - j / 5), foot + 0.14 + (top - foot - 0.14) * (1 - (1 - j / 5) ** 2)) for j in range(6)]
    turns = [math.radians(a0 + (a1 - a0) * k / cols) for k in range(cols + 1)]
    _grid(s, [[(cx + m * math.cos(b), cy + m * math.sin(b), h) for b in turns] for m, h in path], "roof")
    for k in range(1, rolls):
        b = math.radians(a0 + (a1 - a0) * k / rolls)
        _roll(s, [(cx + m * math.cos(b), cy + m * math.sin(b), h) for m, h in path[3:-1]], b, 0.06, 0.06, "roof")


@_g("wall", "roof")
def hsoph_conch(s, plan, end="E", part="inner", thickness=0.3, lead=0.9, windows=(), foot=None, base=-3.0, top=None):
    """The two smaller half domes at one end. `part` "inner" is the vault, "drum" the low wall round its windows outside,
    up to `foot`, and "lead" the roof over it. `windows` are [degrees off its own axis, sill, head, width]."""
    start = len(s.verts)
    cx, z = plan["ax"] + plan["arch"], plan["spring"]
    foot = foot or z
    for a, d, r in _cuts(plan)[:2]:
        t = math.radians(a)
        x, y, q = cx + d * math.cos(t), d * math.sin(t), r + lead

        def at(m, deg, x=x, y=y):
            c, n = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            return lambda u, v: (x + m * c - u * n, y + m * n + u * c, v)
        if part == "inner":
            obj = _shell_obj(x, y, z, r, thickness, a - 90, a + 90, cols=16, rows=7)
            tools = [_tunnel_obj(_arched(0, w[1], w[2], w[3]), (x, y), math.radians(a + w[0]), r * 0.4, r + 2) for w in windows]
            s.blender(_subtract(obj, tools) if tools else obj, "wall")
            for deg, sill, head, w in windows:
                ring = _arched(0, sill, head, w, grow=-0.012)
                for g, h in zip(ring, ring[1:] + ring[:1]):
                    qa, qb = (math.sqrt(max(0.5, r * r - max(0, v - z) ** 2 - u * u)) + 0.05 for u, v in (g, h))
                    _quad(s, at(qa, a + deg)(*g), at(qb, a + deg)(*h), at(q - 0.25, a + deg)(*h), at(q - 0.25, a + deg)(*g), "+#cdbf9d")
                _pane(s, _arched(0, sill, head, w, grow=0.02), at(q - 0.35, a + deg), at(q - 0.38, a + deg), (2, 3))
        elif part == "drum":
            def on(m, x=x, y=y, a=a):
                return lambda u, v: (x + m * math.cos(math.radians(a) + u / q), y + m * math.sin(math.radians(a) + u / q), v)
            stops = sorted({-88.0, 88.0, *(e for w in windows for e in (w[0] - 13, w[0] + 13))})
            for b, c in zip(stops, stops[1:]):
                k = max(1, round((c - b) / 13))
                line = [math.radians(b + (c - b) * i / k) * q for i in range(k + 1)]
                _sheet(s, [(u, z + base) for u in line] + [(u, foot) for u in reversed(line)], [_arched(math.radians(w[0]) * q, w[1], w[2], w[3]) for w in windows if b < w[0] < c], on(q), "wall", back=on(q - 0.35))
        else:
            _lead_cap(s, x, y, q, foot, top or z + q, a - 88, a + 88, 22, 10, flat=True)
    _turn(s, start, end)


@_g()
def hsoph_barrel(s, plan, end="E", thickness=0.3, n=18, start_x=None):
    """The tunnel vault between a great half dome and the apse, or the great west window."""
    start = len(s.verts)
    r, long, z = plan["barrel"]
    x1 = plan["ax"] + plan["arch"] + _cuts(plan)[2][1] + long
    x0 = start_x or x1 - long - 0.1
    A = [PI * k / n for k in range(n + 1)]
    front = [[(x, r * math.cos(a), z + r * math.sin(a)) for a in A] for x in (x0, x1 + 0.02)]
    s.sheet(front, [[(x, y * (r + thickness) / r, z + (h - z) * (r + thickness) / r) for x, y, h in row] for row in front], "wall")
    _turn(s, start, end)


@_g()
def hsoph_end_block(s, plan, half, face, z0, top, notch, end="E", lead=0.45, part="wall", over=0.25, crest=None):
    """The square block outside round a tunnel vault: two sides and an end wall at x = `face`, open below in an arch of
    radius `notch`. `part` "lead" is its flat roof, cut back to the drum of the half dome."""
    start = len(s.verts)
    cx, q, zb = plan["ax"] + plan["arch"], plan["R"] + lead, plan["barrel"][2]
    x0 = cx + math.sqrt(q * q - half * half) - 0.1
    if part == "wall":
        for t in (1, -1):
            side = [(x0, z0), (face, z0), (face, top), (x0, top)]
            if crest:  # the smaller half dome bulges past this wall: only what stands above its roof is drawn there
                side = [(x0 + 2.0, z0), (face, z0), (face, top), (x0, top), (x0, top - 0.7), (x0 + 2.0, top - 2.4)]
            _sheet(s, side, [], lambda u, v: (u, t * half, v), "wall")
        arch = [(-notch, z0)] * (z0 < zb) + [(notch * math.cos(PI - PI * k / 18), zb + notch * math.sin(PI - PI * k / 18)) for k in range(19)] + [(notch, z0)] * (z0 < zb)
        rise = []
        if crest:  # [radius]: the wall is low at both sides and climbs over the window in a round arch
            q1 = crest[0]
            e = math.asin((top - zb) / q1)
            rise = [(q1 * math.cos(a), zb + q1 * math.sin(a)) for a in (e + (PI - 2 * e) * k / 14 for k in range(15))]
            _grid(s, [[(face + 0.03, q * math.cos(PI * k / 18), zb + q * math.sin(PI * k / 18)) for k in range(19)] for q in (notch, notch + 1.2)], "+#8d7467", False)
        _sheet(s, [(-half, z0)] + arch + [(half, z0), (half, top)] + rise + [(-half, top)], [], lambda u, v: (face, u, v), "wall")
    elif crest:
        q1, h = crest[0], half + over
        e = math.asin((top - zb) / q1)
        line = [(-h, top)] + [(-q1 * math.cos(a), zb + q1 * math.sin(a)) for a in (e + (PI - 2 * e) * k / 14 for k in range(15))] + [(h, top)]
        rows = [[(face - 0.1, y, z + 0.01) for y, z in line], [(face + over, y, z + 0.01) for y, z in line], [(face + over, y, z + 0.16) for y, z in line],
                [(cx + math.sqrt((q - 0.15) ** 2 - y * y), y, z + 0.16) for y, z in line]]
        _grid(s, rows, "wall", False)
        for t in (0, -1):
            _quad(s, rows[0][t], rows[1][t], rows[2][t], rows[3][t], "wall")
    else:
        h = half + over
        a0 = math.asin(min(1, h / (q - 0.15)))
        ring = [(cx + (q - 0.15) * math.cos(a), (q - 0.15) * math.sin(a)) for a in (a0 - 2 * a0 * k / 12 for k in range(13))]
        _sheet(s, ring + [(face + over, -h), (face + over, h)], [], lambda u, v: (u, v, top + 0.16), "wall", back=lambda u, v: (u, v, top), rim=True)
    _turn(s, start, end)


# ---------------------------------------------------------------- the dome

def _cap(r, base, rise):
    """The radius of a dome (part of a sphere over a circle of radius r) at height v, and the angle at its foot."""
    R = (r * r + rise * rise) / (2 * rise)
    cz = base + rise - R
    return R, cz, math.asin(max(-1, min(1, (base - cz) / R)))


@_g("wall", "roof")
def hsoph_dome(s, radius, base, rise, part="inner", count=40, sill=0.5, head=2.6, width=1.6, depth=1.2, rib=0.95, rib_depth=0.16, medal=0.0,
               medal_color="+#24324a", pier=1.5, pier_width=1.5, pier_drop=0.5, foot=4.0, top=1.1, squash=1.0, finial=0.0, blocked=(), sector=None, skirt=None, bars=(2, 3), steps=None):
    """The great dome on its ring of windows: ribs run up between them and melt together near the crown.

    `part` "inner" is the vault with its ribs, `sill`, `head` and `width` of the windows (heights from `base`); "drum" the
    wall outside with a short pier between every two windows, up to `foot`; "lead" the roof, `top` above the vault.
    `rise` is how high the vault climbs, `squash` its width toward the sides over its width toward the apse.
    `skirt` [radius, foot, head] is a small upright step in the lead above the drum. `steps` [[radius, height], ...] are the outer edges of the two steps of lead over each prop
    and the foot of the smooth cap above them. `blocked` numbers the windows that are walled up. `sector` [first, last] draws only the bays with those numbers (bay 0
    looks toward the apse, counting on toward the north side): parts of the dome were rebuilt at different times.
    `part` "medal" is the painted round at the crown, `medal` its radius.
    """
    start = len(s.verts)
    R, cz, e0 = _cap(radius, base, rise)
    step = 2 * PI / count
    Ro = radius + depth

    first, last = sector or (0, count - 1)
    bays = range(first, last + 1)

    def sweep(per):  # the angles that divide this part of the dome, `per` to a bay
        n = len(bays) * per
        return [step * (first - 0.5 + len(bays) * k / n) for k in range(n + 1)]

    def polar(q, a, v):
        return q * math.cos(a), q * math.sin(a), v

    def on(v):
        return math.sqrt(max(0, R * R - (v - cz) ** 2))
    if part == "inner":
        top_v = base + head + 0.45
        for k in bays:
            a0 = k * step

            def front(u, v, a0=a0):
                return polar(on(v), a0 + u / radius, v)

            def at(q, a0=a0):
                return lambda u, v: polar(q, a0 + u / radius, v)
            h = step * radius / 2
            zone = [(-h, base), (0, base), (h, base), (h, (base + top_v) / 2), (h, top_v), (0, top_v), (-h, top_v), (-h, (base + top_v) / 2)]
            ring = _arched(0, base + sill, base + head, width)
            if k % count in blocked:
                _sheet(s, zone, [], front, "wall")
            else:
                _sheet(s, zone, [ring], front, "wall", back=at(Ro - 0.3), reveal="+#cdbf9d")
                _pane(s, _arched(0, base + sill, base + head, width, grow=0.02), at(Ro - 0.42), at(Ro - 0.45), bars)
        e1 = math.asin((top_v - cz) / R)
        rows = 9
        es = [e1 + (PI / 2 - e1) * j / rows for j in range(rows + 1)]
        _grid(s, [[polar(R * math.cos(e) if j < rows else 0, a, cz + R * math.sin(e)) for a in sweep(1)] for j, e in enumerate(es)], "wall")
        stop = math.acos(min(1, max(medal * 0.93, 1.5) / R))
        for k in bays if rib else ():
            a = (k + 0.5) * step
            left, right, inl, inr = [], [], [], []
            for j in range(9):
                e = e0 + 0.003 + (stop - e0) * j / 8
                q = R * math.cos(e)
                w = min(rib, step * q * 0.62) / 2 / max(q, 0.1)
                f = rib_depth * (1 - 0.6 * j / 8)
                left.append(polar(q + 0.03, a - w, cz + R * math.sin(e)))
                right.append(polar(q + 0.03, a + w, cz + R * math.sin(e)))
                g = (R - f) / R
                inl.append(polar(q * g, a - w * 0.72, cz + R * math.sin(e) * g))
                inr.append(polar(q * g, a + w * 0.72, cz + R * math.sin(e) * g))
            _grid(s, [left, inl], "wall", False)
            _grid(s, [inl, inr], "wall")
            _grid(s, [inr, right], "wall", False)
    elif part == "medal":
        if medal:
            for q0, q1, mat, drop in ((0, medal * 0.86, medal_color, 0.14), (medal * 0.84, medal, "+#c9a24a", 0.17)):
                rows_ = [[polar(q, 2 * PI * k / 40, cz + math.sqrt(R * R - q * q) - drop) for k in range(41)] for q in (q0, (q0 + q1) / 2, q1)]
                _grid(s, rows_, mat)

            def low(q, a):
                return polar(q, a, cz + math.sqrt(R * R - q * q) - 0.2)
            for k in range(20):  # thin gold rays
                a = 2 * PI * k / 20
                _quad(s, low(medal * 0.3, a - 0.05), low(medal * 0.6, a - 0.012), low(medal * 0.6, a + 0.012), low(medal * 0.3, a + 0.05), "+#c9a24a")
            _grid(s, [[low(q, 2 * PI * k / 40) for k in range(41)] for q in (medal * 0.24, medal * 0.29)], "+#c9a24a")
    elif part == "drum":
        for k in bays:
            a0 = k * step

            def at(q, a0=a0):
                return lambda u, v: polar(q, a0 + u / Ro, v)
            h = step * Ro / 2
            _sheet(s, [(-h, base - 1.2), (h, base - 1.2), (h, base + foot), (-h, base + foot)], [] if k % count in blocked else [_arched(0, base + sill, base + head, width)], at(Ro), "wall", back=at(Ro - 0.4))
            a = a0 + step / 2
            c, n = math.cos(a), math.sin(a)
            zt = base + foot - pier_drop
            _stub(s, lambda x, y, z: ((Ro + x) * c - y * n, (Ro + x) * n + y * c, z), -0.1, pier, pier_width / 2, base - 1.2, zt, zt + pier_drop + 0.05, zt + 0.12, "wall", None if steps else "#7f8688")
        if steps:  # the dark lead between the props, from the window heads up to the smooth cap
            line = [(Ro + 0.02, base + foot - 0.02), (steps[1][0] - 0.5, steps[1][1] - 0.9), (steps[2][0] + 0.1, steps[2][1] + 0.1)]
            _grid(s, [[polar(q, a, v) for a in sweep(1)] for q, v in line], "wall")
    else:
        zf = base + foot
        path = [(Ro - 0.2, zf - 0.02), (Ro + 0.35, zf - 0.02), (Ro + 0.35, zf + 0.12)]
        if skirt:
            path += [(skirt[0] + 0.02, skirt[1]), (skirt[0], skirt[2])]
            Rl, cl, el = _cap(skirt[0], skirt[2], base + rise + top - skirt[2])
        elif steps:
            q, z = steps[2]
            path = [(q - 0.1, z - 0.25), (q + 0.2, z - 0.25), (q + 0.2, z - 0.02)]
            Rl, cl, el = _cap(q, z, base + rise + top - z)
        else:
            Rl, cl, el = _cap(Ro + 0.3, zf, rise + top - foot)
        path += [(Rl * math.cos(e) if j < 10 else 0, cl + Rl * math.sin(e) + 0.02) for j, e in ((j, el + (PI / 2 - el) * j / 10) for j in range(11))]
        _grid(s, [[polar(q, a, v) for a in sweep(1 if count > 30 else 2)] for q, v in path], "roof")
        for k in bays if steps else ():  # two sloping steps of lead over each prop
            (r0, h0), (r1, h1), (r2, h2) = steps
            w = pier_width / 2 + 0.05
            c, n = math.cos((k + 0.5) * step), math.sin((k + 0.5) * step)

            def spot(x, y, z):
                return x * c - y * n, x * n + y * c, z
            line = [(r0 + 0.06, h0 - 0.12), (r0 + 0.06, h0 + 0.1), (r1, h1), (r1, h1 + 0.7), (r2 + 0.1, h2 - 0.1)]
            _grid(s, [[spot(x, y, z) for y in (-w, w)] for x, z in line], "roof", False)
            side = [*line, (r2 + 0.1, h2 - 0.6), (r1 - 0.7, h1 - 1.0), (Ro - 0.1, h0 - 0.12)]
            for y in (-w, w):
                _sheet(s, side, [], lambda u, v: spot(u, y, v), "#59626a")
        for k in bays:
            a = (k + 0.5) * step
            _roll(s, [polar(q, a, v) for q, v in path[5 if skirt else 3:-2]], a, 0.1, 0.09, "roof")
        if finial:
            z1 = path[-1][1]
            s.lathe(0, 0, [(0.5, -0.1), (0.35, 0.3), (0.16, 0.6), (0.5, 0.95), (0.16, 1.3), (0.34, 1.6), (0.12, 1.9), (0.2, 2.1), (0.05, 2.3), (0.04, finial - 0.9)], "#b8953f", sides=12, z=z1)
            ring = [(0.45 * math.cos(math.radians(d)), 0.45 * math.sin(math.radians(d))) for d in range(-240, 61, 25)]
            s.prism([(x, z1 + finial - 0.45 + z) for x, z in ring] + [(x * 0.72, z1 + finial - 0.38 + z * 0.72) for x, z in reversed(ring)], -0.03, 0.03, "#b8953f")
    if squash != 1:
        s.verts[start:] = [(x, y * squash, z) for x, y, z in s.verts[start:]]


# ---------------------------------------------------------------- walls, piers and arcades below the vaults

def _run(run):
    """A wall line as a function of (distance along, depth behind its face, height), and its length.

    [[x, y], [x, y]] is straight, its face on the right-hand side of the way from the first point to the second.
    {"arc": [x, y, radius, from, to]} (degrees) is curved, its face toward the center.
    """
    if isinstance(run, dict):
        x, y, r, a0, a1 = run["arc"]
        turn = math.copysign(1, a1 - a0)

        def f(u, d, z):
            a = math.radians(a0) + turn * u / r
            return x + (r + d) * math.cos(a), y + (r + d) * math.sin(a), z
        return f, abs(math.radians(a1 - a0)) * r
    (ax, ay), (bx, by) = run
    n = math.hypot(bx - ax, by - ay)
    c, t = (bx - ax) / n, (by - ay) / n
    return (lambda u, d, z: (ax + u * c - d * t, ay + u * t + d * c, z)), n


def _block(s, f, u0, u1, d0, d1, z0, z1, mat):
    """A box in a wall line's own frame."""
    s.solid([f(u0, d0, z0), f(u1, d0, z0), f(u1, d1, z0), f(u0, d1, z0)], [f(u0, d0, z1), f(u1, d0, z1), f(u1, d1, z1), f(u0, d1, z1)], mat)


def _shaft(s, f, u, d, z0, z1, r, mat, white, sides=12, metal="#6d5a35", plain=False):
    """A Justinianic column: molded base, smooth shaft with metal collars, and a deep basket capital that spreads from
    round to square under a plain impost block."""
    x, y, _ = f(u, d, 0)
    px, py, _ = f(u + 0.01, d, 0)
    turn = math.atan2(py - y, px - x)
    cap = min(r * 2.0, (z1 - z0) * 0.2)
    imp = cap * 0.35
    zc = z1 - cap - imp

    fine = 16 if r > 0.4 and not plain else 8
    if fine == 8:  # small columns stand high up: the same shape, simpler
        zc = z1 - r * 2.7
        _spin(s, x, y, [(r * 1.3, r * 0.3), (r * 1.15, r * 0.7), (r, r * 1.0), (r * 0.9, zc - z0)], mat, sides, z0)
        _spin(s, x, y, [(r * 0.98, zc), (r * 1.05, zc + r * 0.7), (r * 1.5, zc + r * 1.9)], white, 8)
        s.box(x - r * 1.35, y - r * 1.35, z0 - 0.02, x + r * 1.35, y + r * 1.35, z0 + r * 0.35, white)
        q = [(x - r * 1.5, y - r * 1.5), (x + r * 1.5, y - r * 1.5), (x + r * 1.5, y + r * 1.5), (x - r * 1.5, y + r * 1.5)]
        s.solid([(x + (a - x) * 0.85, y + (b - y) * 0.85, zc + r * 1.8) for a, b in q], [(a, b, z1 + 0.03) for a, b in q], white)
        return

    def ring(h, z, square):
        out = []
        for k in range(fine):
            a = 2 * PI * k / fine
            q = h * ((1 - square) + square / max(abs(math.cos(a)), abs(math.sin(a))))
            out.append((x + q * math.cos(a + turn), y + q * math.sin(a + turn), z))
        return out
    s.solid(ring(r * 1.32, z0 - 0.02, 1)[fine // 8::fine // 4], ring(r * 1.32, z0 + r * 0.4, 1)[fine // 8::fine // 4], white)
    s.lathe(x, y, [(r * 1.28, r * 0.4), (r * 1.3, r * 0.58), (r * 1.1, r * 0.72), (r * 1.18, r * 0.9), (r * 1.02, r)] if fine > 8 else [(r * 1.25, r * 0.4), (r * 1.02, r)], white, sides=sides, z=z0)
    s.lathe(x, y, [(r, r * 0.98), (r * 0.99, (zc - z0) * 0.4), (r * 0.88, zc - z0 + 0.01)], mat, sides=sides, z=z0)
    for h in (z0 + r * 1.05, zc - r * 0.3) if fine > 8 else ():
        s.tube(x, y, h, h + r * 0.2, r * 1.03 if h < zc - 1 else r * 0.95, metal, sides=sides)
    levels = [(r * 0.92, zc, 0), (r * 1.06, zc + cap * 0.35, 0.15), (r * 1.3, zc + cap * 0.75, 0.6), (r * 1.42, zc + cap * 0.9, 1)]
    levels = levels if fine > 8 else levels[::2] + levels[-1:]
    _grid(s, [(lambda o: o + o[:1])(ring(*lv)) for lv in levels], white)
    for sx in (1, -1) if fine > 8 else ():  # the small scrolls at the corners
        for sy in (1, -1):
            c, n = math.cos(turn), math.sin(turn)
            a, b = r * 1.2 * sx, r * 1.2 * sy
            s.tube(x + a * c - b * n, y + a * n + b * c, zc + cap * 0.62, zc + cap * 0.88, r * 0.26, white, sides=6)
    s.solid(ring(r * 1.3, zc + cap * 0.9, 1)[fine // 8::fine // 4], ring(r * 1.55, z1 + 0.03, 1)[fine // 8::fine // 4], white)


@_g()
def hsoph_arcade(s, runs, z0, height, top, bays, radius=0.45, thickness=1.1, margin=0.0, shafts=("#4c6153",), white="#d9d5ca", ring="+#8d8a80",
                 inlay="+#5c6d63", parapet=0.0, strips=6, ends=False, stops=None, rise=None, sides=12):
    """A row of columns and round arches carrying a wall, along straight or curved `runs`.

    Columns stand on `z0`, `height` tall; the wall over the arches goes up to `top`. `bays` is the number of arches (one
    number, or one per run), `margin` the solid wall at each end, `shafts` the colors of the shafts in turn, `ring` and
    `inlay` the tones of the arch rings and of the round inlays between them, `parapet` a low marble
    wall between columns. `stops` gives where the bays end along a run when they are not equal, `rise` the height of the arches.
    """
    for i, run in enumerate(runs):
        f, L = _run(run)
        n = bays[i] if isinstance(bays, (list, tuple)) else bays
        ends_ = stops or [margin + (L - 2 * margin) * k / n for k in range(n + 1)]
        n = len(ends_) - 1
        zs, D = z0 + height, thickness
        foot = min(radius * 1.5, min(b - a for a, b in zip(ends_, ends_[1:])) * 0.24)
        for u0, u1 in ((0, ends_[0]), (ends_[-1], L)):
            if u1 - u0 > 0.02:
                _block(s, f, u0, u1, 0, D, z0, top, "wall")
        for k in range(n):
            b0, b1 = ends_[k], ends_[k + 1]
            m, r = (b0 + b1) / 2, (b1 - b0) / 2 - foot
            h = rise or r
            A = [PI * j / (2 * strips) for j in range(2 * strips + 1)]
            us = [b0] + [m - r * math.cos(a) for a in A] + [b1]
            zz = [zs] + [zs + h * math.sin(a) for a in A] + [zs]
            for d in (0, D):
                _grid(s, [[f(u, d, z) for u, z in zip(us, zz)], [f(u, d, top) for u in us]], "wall", isinstance(run, dict))
            _grid(s, [[f(u, d, z) for u, z in zip(us, zz)] for d in (0, D)], "wall", False)
            q = min(0.42, (top - zs - h) * 0.6, foot * 0.9)
            for d in (-0.09, D + 0.05) if radius > 0.5 else (-0.09,):  # the ring of the arch
                _grid(s, [[f(m - (r + e) * math.cos(a), d, zs + (h + e) * math.sin(a)) for a in A] for e in (0.0, q)], "wall" if isinstance(run, dict) else ring, isinstance(run, dict))
            if parapet:
                u0, u1, top_, z = b0 + radius * 0.9, b1 - radius * 0.9, z0 + parapet + 0.1, z0 + parapet - 0.02
                for d in (D * 0.42, D * 0.58):
                    _quad(s, f(u0, d, z0), f(u1, d, z0), f(u1, d, z), f(u0, d, z), white)
                _grid(s, [[f(u, d, v) for u in (u0, u1)] for d, v in ((D * 0.58, z), (D * 0.36, z), (D * 0.36, top_), (D * 0.64, top_), (D * 0.64, z), (D * 0.6, z))], white, False)
            if k:  # a round of colored marble over each column
                _quads_disc(s, f, b0, zs + (top - zs) * 0.55, min(0.4, foot * 0.85, (top - zs) * 0.3), inlay)
        for k in range(0 if ends else 1, n + 1 if ends else n):
            _shaft(s, f, ends_[k], D / 2, z0, zs, radius, shafts[k % len(shafts)], white, sides)


def _quads_disc(s, f, u, z, q, mat, d=-0.02, n=12):
    i = len(s.verts)
    s.verts += [f(u + q * math.cos(2 * PI * k / n), d, z + q * math.sin(2 * PI * k / n)) for k in range(n)]
    s.faces.append(tuple(range(i, i + n)))
    s.mats.append(mat)


@_g()
def hsoph_piers(s, plan, blocks, grow=0.0):
    """Solid masonry under the vaults: `blocks` are [outline [[x, y], ...], bottom, top], each trimmed to the nave's
    outline, so its face follows the curves of the half domes exactly. `mirror` copies: every block is drawn in all
    the places its fourth item names: "N", "S" (sides), "NE", "NW", "SE", "SW", or "all"."""
    flips = {"NE": (1, 1), "NW": (-1, 1), "SE": (1, -1), "SW": (-1, -1)}
    for outline, z0, z1, where in blocks:
        for name in (flips if where == "all" else where.split()):
            sx, sy = flips[name]
            ring = [(x * sx, y * sy) for x, y in outline]
            obj = _prism_obj(ring, z0, z1)
            hole = _nave(plan, grow)
            s.blender(_subtract(obj, [_prism_obj(hole, z0 - 1, z1 + 1)]), "wall")


@_g()
def hsoph_deck(s, outline, z, thickness=0.4, plan=None, grow=0.0, holes=()):
    """A floor or a flat roof over a plan outline, with the nave left open when `plan` is given."""
    cut = [[tuple(p) for p in h] for h in holes] + ([_nave(plan, grow)] if plan else [])
    _sheet(s, [tuple(p) for p in outline], cut, lambda u, v: (u, v, z), "wall", back=lambda u, v: (u, v, z - thickness), rim=True)


@_g()
def hsoph_vault_bays(s, bays, spring, rise, plan=None, grow=0.25, thickness=0.2, n=6, band="+#7c8f8a", band_width=0.0):
    """Low domed vaults over rectangular bays [x0, y0, x1, y1]: aisles, galleries and porches. Where a bay runs into
    the nave (`plan`), the vault is cut off along its outline. A bay may add [k0, k1]: how much of the rise is left at its y0
    and y1 edges, where a low roof presses the vault down."""
    for x0, y0, x1, y1, *press in bays:
        k0, k1 = press[0] if press else (1, 1)
        cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2

        def h(u, v):
            return spring + rise * (k0 + (k1 - k0) * (v + 1) / 2) * math.sqrt(max(0.0, 1 - (u * u + v * v) / 2))
        t = [-math.cos(PI * k / n) if 0 < k < n else (-1.0 if k == 0 else 1.0) for k in range(n + 1)]
        if not plan:
            _grid(s, [[(cx + hx * u, cy + hy * v, h(u, v)) for u in t] for v in t], "wall")
        bm = bmesh.new() if plan else None
        low = plan and [[bm.verts.new((cx + hx * u, cy + hy * v, h(u, v))) for u in t] for v in t]
        if plan:
            high = [[bm.verts.new((cx + hx * u, cy + hy * v, h(u, v) + thickness)) for u in t] for v in t]
            for j in range(n):
                for k in range(n):
                    bm.faces.new((low[j][k], low[j + 1][k], low[j + 1][k + 1], low[j][k + 1])).smooth = True
                    bm.faces.new((high[j][k], high[j][k + 1], high[j + 1][k + 1], high[j + 1][k])).smooth = True
            edge = [(0, k) for k in range(n)] + [(k, n) for k in range(n)] + [(n, n - k) for k in range(n)] + [(n - k, 0) for k in range(n)]
            for a, b in zip(edge, edge[1:] + edge[:1]):
                bm.faces.new((low[a[0]][a[1]], low[b[0]][b[1]], high[b[0]][b[1]], high[a[0]][a[1]]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            obj = _mesh(bm)
            s.blender(_subtract(obj, [_prism_obj(_nave(plan, grow), spring - 2, spring + rise + 3)]), "wall")
        if band_width:  # painted bands along the edges
            w = band_width
            for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                if plan:
                    continue
                rows = []
                for q in (0.03, w):
                    row = []
                    for k in range(n + 1):
                        u, v = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
                        u, v = u * (1 - q / hx), v * (1 - q / hy)
                        row.append((cx + hx * u, cy + hy * v, h(u, v) - 0.05))
                    rows.append(row)
                _grid(s, rows, band)


@_g()
def hsoph_wall(s, runs, z0, z1, thickness=1.0, rows=(), lining=None, lit=True, bands=(), band_out=0.12, band_color=None, reveal=None, tops=None, gables=(), part="all"):
    """Straight walls with rows of windows and doors. The outside is on the right-hand side of each run.

    `rows` are {"sill", "head", "width", "count" or "at" (distances along the run), "run" (its number, default all),
    "kind" "window", "door" or "open", "flat" (straight head), "bars" [across, up]}. `lining` tones the inner face.
    `bands` are the heights of string courses, `tops` [[start, end], ...]
    the height of each run's two ends when its top slopes, `gables` [run, from, to, crown] raise its top in a round arch. A row's `lights` divides a
    wide window with that many stone-framed lights. `part` "skin" is only
    the outer face, "core" the wall behind it, "glass" the windows and doors.
    """
    for i, run in enumerate(runs):
        f, L = _run(run)
        rings, drawn = [], []
        h0, h1 = tops[i] if tops else (z1, z1)
        base = [(0, z0), (L, z0), (L, h1), (0, h0)]
        for r, a, b, crown in sorted(gables, key=lambda g: g[1]):
            if r == i:  # the round tops go in before the last corner, from the far end back
                base[3:3] = [((a + b) / 2 + (b - a) / 2 * math.cos(PI * k / 14), h0 + (crown - h0) * math.sin(PI * k / 14)) for k in range(15)]
        for row in rows:
            if row.get("run", i) != i:
                continue
            at = row.get("at") or [L * (k + 0.5) / row["count"] for k in range(row["count"])]
            for u in at:
                ring = _arched(u, max(row["sill"], z0 + 0.02), row["head"], row["width"], flat=row.get("flat", False))
                rings.append(ring)
                drawn.append((row, u, ring))
        mid = min(0.45, thickness * 0.5) - 0.02
        if part in ("all", "skin"):
            _sheet(s, base, rings, lambda u, v: f(u, 0, v), "wall", back=lambda u, v: f(u, mid, v), reveal=reveal)
            for u, h in ((0, h0), (L, h1)):
                _quad(s, f(u, 0, z0), f(u, thickness, z0), f(u, thickness, h), f(u, 0, h), "wall")
            _grid(s, [[f(u, 0, v) for u, v in base[2:]], [f(u, thickness, v) for u, v in base[2:]]], "wall", False)
        if part in ("all", "core"):
            _sheet(s, base, rings, lambda u, v: f(u, thickness, v), lining or "wall", back=lambda u, v: f(u, mid, v))
        for row, u, ring in drawn if part in ("all", "glass") else ():
            kind = row.get("kind", "window")
            wide = _arched(u, max(row["sill"], z0 + 0.02), row["head"], row["width"], grow=0.015, flat=row.get("flat", False))
            d = min(0.45, thickness * 0.5)
            if kind == "window":
                _pane(s, wide, lambda a, b: f(a, d, b), lambda a, b: f(a, d + 0.03, b), row.get("bars", (3, 5)))
                n = row.get("lights", 1)
                for k in range(1, n):  # stone posts and a cross beam
                    at_, r = (k / n - 0.5) * row["width"], row["width"] / 2
                    crown = max(row["sill"], row["head"] - r) + math.sqrt(r * r - at_ * at_)
                    _block(s, f, u + at_ - 0.14, u + at_ + 0.14, d - 0.16, d + 0.21, row["sill"] - 0.03, crown, "+#cfcabd")
                if n > 1:
                    v = row.get("beam") or max(row["sill"], row["head"] - row["width"] / 2)
                    _block(s, f, u - row["width"] / 2 - 0.03, u + row["width"] / 2 + 0.03, d - 0.13, d + 0.18, v - 0.12, v + 0.12, "+#cfcabd")
            elif kind == "door":
                h, w = row["head"], row["width"] / 2
                _block(s, f, u - w - 0.02, u + w + 0.02, d, d + 0.12, z0 + 0.01, h + 0.01, row.get("color", "#5b4a33"))
                for side in (-1, 1):  # two leaves with raised panels
                    for k in range(2):
                        a, b = z0 + 0.25 + (h - z0 - 0.35) * k / 2, z0 + 0.1 + (h - z0 - 0.35) * (k + 1) / 2
                        for e0, e1 in ((d - 0.035, d + 0.02), (d + 0.1, d + 0.155)):
                            _block(s, f, u + side * w / 2 - w * 0.36, u + side * w / 2 + w * 0.36, e0, e1, a, b, row.get("panel", "#6d5a3e"))
            if row.get("frame"):  # a flat marble frame round it, on both faces
                q = row["frame"]
                tone = row.get("frame_color", "+#d6d1c4")
                h, w = row["head"] + 0.02, row["width"] / 2 - 0.01
                for e0, e1 in ((-0.1, 0.02), (thickness - 0.02, thickness + 0.1)):
                    for a, b in ((u - w - q, u - w + 0.01), (u + w - 0.01, u + w + q)):
                        _block(s, f, a, b, e0, e1, max(z0, row["sill"]), h, tone)
                    _block(s, f, u - w - q - 0.06, u + w + q + 0.06, e0 - 0.04 if e0 < 0 else e0, e1 if e0 < 0 else e1 + 0.04, h - 0.01, h + q * 1.1, tone)
        for h in bands if part in ("all", "skin") else ():
            _block(s, f, -0.05, L + 0.05, -band_out, 0.05, h, h + 0.3, band_color or "wall")


@_g()
def hsoph_window_wall(s, y, half, spring, sill, windows, niches=(), thickness=1.2, part="inner", rise=None, bars=(3, 5), side=1, along="x", at=0.0, frame=None, posts=None, grow=0.0):
    """The thin wall that fills a great arch, full of windows: `windows` are [center, sill, head, width],
    `niches` the same for walled-up arches, drawn as shallow recesses.

    It stands at `y` (its face toward the nave), `half` the arch's half width, from `sill` up into the arch. `part` "inner"
    has the glass; "outer" is the outside leaf. `side` -1 mirrors it. `along` "y" makes it an end wall at x = `y`.
    """
    top = rise or half
    n = 28

    def place(u, d, v):
        return ((u + at, side * (y + d), v) if along == "x" else (side * (y + d), u + at, v))
    e = half + grow
    outline = [(-e, sill), (e, sill)] + [(e * math.cos(PI * k / n), spring + (top + grow) * math.sin(PI * k / n)) for k in range(0 if spring > sill else 1, n + 1 if spring > sill else n)]
    rings = [_arched(*w) for w in windows]
    blind = [_arched(*w) for w in niches]
    d = 0.0 if part == "inner" else thickness
    deep = 0.22 if part == "inner" else thickness - 0.22
    _sheet(s, outline, rings + blind, lambda u, v: place(u, d, v), "wall", back=lambda u, v: place(u, thickness * 0.5, v), reveal=frame)
    for ring in blind:
        _sheet(s, ring, [], lambda u, v: place(u, deep, v), "wall")
    if part == "inner":
        for w in windows:
            _pane(s, _arched(*w, grow=0.015), lambda u, v: place(u, thickness * 0.5 + 0.02, v), lambda u, v: place(u, thickness * 0.5 - 0.01, v), bars)
    for u, z0, z1, r in posts or ():
        x, yy, _ = place(u, d - 0.1 if part == "inner" else d + 0.1, 0)
        s.tube(x, yy, z0, z1, r, "+#cfcabd", sides=10)


@_g()
def hsoph_ledge(s, plan, z, out=0.55, height=0.6, blocks=0.0, grow=0.0, tone=None):
    """The carved marble cornice that runs all round the nave, following every curve."""
    ring = _nave(plan, grow)[::-1]
    h, o = height, out
    prof = [(-0.12, 0), (0.0, 0), (o * 0.12, 0), (o * 0.2, h * 0.2), (o * 0.62, h * 0.55), (o * 0.95, h * 0.68), (o, h * 0.7), (o, h), (-0.12, h)]
    s.sweep(prof, [(x, y, z) for x, y in ring], tone or "wall", closed=True)
    if blocks:
        total = 0
        for a, b in zip(ring, ring[1:] + ring[:1]):
            L = math.dist(a, b)
            c, t = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            u = blocks / 2 - total % blocks
            while u < L:
                f, _ = _run([a, b])
                if 0.1 < u < L - 0.1:
                    w, v0, v1 = blocks * 0.2, z + h * 0.42, z + h * 0.7  # only the faces one sees from below
                    _grid(s, [[f(u - w, -0.05, v), f(u - w, -o * 0.8, v), f(u + w, -o * 0.8, v), f(u + w, -0.05, v)] for v in (v0, v1)], tone or "wall", False)
                    _quad(s, f(u - w, -0.05, v0), f(u + w, -0.05, v0), f(u + w, -o * 0.8, v0), f(u - w, -o * 0.8, v0), tone or "wall")
                u += blocks
            total += L


@_g()
def hsoph_ring_ledge(s, radius, z, out=0.6, height=0.5, squash=1.0, rail=0.0, n=60):
    """The round cornice at the foot of the dome, with an iron rail on it."""
    prof = [(0.1, 0), (-0.05, 0), (-out * 0.55, height * 0.5), (-out, height * 0.65), (-out, height), (0.1, height)]
    a = [2 * PI * k / n for k in range(n + 1)]
    for (o0, h0), (o1, h1) in zip(prof, prof[1:]):
        _grid(s, [[((radius + o) * math.cos(t), (radius + o) * math.sin(t) * squash, z + h) for t in a] for o, h in ((o0, h0), (o1, h1))], "wall")
    if rail:
        q = radius - out + 0.12
        for k in range(n):
            p0, p1 = [(q * math.cos(a[j]), q * math.sin(a[j]) * squash) for j in (k, k + 1)]
            _rod(s, (*p0, z + height + rail), (*p1, z + height + rail), 0.025, "#3b3a38", sides=3)
            if k % 2 == 0:
                _rod(s, (*p0, z + height - 0.02), (*p0, z + height + rail), 0.02, "#3b3a38", sides=3)


@_g()
def hsoph_panels(s, runs, z0, z1, rows=3, width=1.5, tones=("+#8c7f78", "+#a9a59b", "+#6f7d74", "+#b9a48e"), frame="+#d8d4c8", out=0.03, skip=()):
    """Walls faced with sheets of colored marble: upright slabs in bands, each framed in white, split to mirror each other.

    `skip` are stretches [run, from, to] with nothing on them (doors)."""
    n = 0
    for i, run in enumerate(runs):
        f, L = _run(run)
        gaps = sorted((a, b) for r, a, b in skip if r == i)
        spans, at = [], 0.0
        for a, b in gaps:
            spans.append((at, a))
            at = b
        spans.append((at, L))
        for a, b in spans:
            if b - a < 0.5:
                continue
            k = max(1, round((b - a) / width))
            w = (b - a) / k
            for j in range(rows):
                lo, hi = z0 + (z1 - z0) * j / rows, z0 + (z1 - z0) * (j + 1) / rows
                _quad(s, f(a, -out, lo + 0.02), f(b, -out, lo + 0.02), f(b, -out, lo + 0.18), f(a, -out, lo + 0.18), frame)
                for m in range(k):
                    tone = tones[(m + 2 * j + i) % len(tones)]
                    _quad(s, f(a + m * w + 0.07, -out * 0.7, lo + 0.25), f(a + (m + 1) * w - 0.07, -out * 0.7, lo + 0.25), f(a + (m + 1) * w - 0.07, -out * 0.7, hi - 0.05), f(a + m * w + 0.07, -out * 0.7, hi - 0.05), tone)


@_g()
def hsoph_facing(s, plan, bands, extra=(), width=1.35, tones=("+#a39b90", "+#8c7f78", "+#b7b3a8", "+#76837a", "+#b3a08c"), out=0.02, dark="+#5f5a57"):
    """The great piers of the nave faced with sheets of colored marble, matched in pairs. `bands` are [bottom, top] of each
    row of upright slabs; a narrow row (under 1 m) is one dark strip. `extra` are more wall lines [[x, y], [x, y]], each drawn in all four corners."""
    end = _end(plan)
    n = 3 + 2
    lines = [(end[k], end[k + 1]) for k in range(n - 1)]
    second = next(k for k in range(n, len(end)) if abs(math.hypot(end[k][0] - plan["ax"] - plan["arch"], end[k][1]) - plan["R"]) < 1e-6 and k > n + 3)
    lines += [(end[k], end[k + 1]) for k in (second, second + 1)]
    lines += [tuple(map(tuple, e)) for e in extra]
    c = 0
    for a, b in lines:
        for sx in (1, -1):
            for sy in (1, -1):
                p, q = (a[0] * sx, a[1] * sy), (b[0] * sx, b[1] * sy)
                if sx * sy > 0:
                    p, q = q, p
                f, L = _run([p, q])
                if L < 0.4:
                    continue
                k = max(1, round(L / width))
                w = L / k
                for j, (lo, hi) in enumerate(bands):
                    if hi - lo < 1:
                        _quad(s, f(0.05, -out, lo), f(L - 0.05, -out, lo), f(L - 0.05, -out, hi), f(0.05, -out, hi), dark)
                        continue
                    for m in range(k):
                        tone = tones[(min(m, k - 1 - m) + 2 * j + c) % len(tones)]
                        u0, u1 = m * w + (0.05 if m == 0 else 0.03), (m + 1) * w - (0.05 if m == k - 1 else 0.03)
                        _quad(s, f(u0, -out, lo), f(u1, -out, lo), f(u1, -out, hi), f(u0, -out, hi), tone)
        c += 1


# ---------------------------------------------------------------- the apse

@_g("wall", "roof")
def hsoph_apse(s, plan, outside, part="wall", tiers=(), dome_windows=None, top=(28.7, 30.3), wall_top=26.1, floor=0.0, z0=0.0):
    """The apse: a round wall with tiers of windows under a half dome, flat-sided outside.

    `tiers` and `dome_windows` are [sill, head, width, angles off the axis]; `outside` is the outline of its outer faces
    from one side round to the other, `part` "wall" (the round wall inside), "vault" (its half dome), "outer" or "lead". Outside the wall ends at `wall_top`;
    a pale ring set back from it holds the windows of the half dome, up to `top` [eaves, head of the low lead roof].
    """
    r, zb = plan["apse"], plan["barrel"][2]
    cx = plan["ax"] + plan["arch"] + _cuts(plan)[2][1] + plan["barrel"][1]
    rb = plan["barrel"][0]
    everything = [(t, a) for t in [*tiers, *([dome_windows] if dome_windows else [])] for a in t[3]]

    def at(q, a):
        c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
        return lambda u, v: (cx + q * c - u * n, q * n + u * c, v)

    def hit(a):  # which outer face a window looks through, how far along it and how far out
        c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
        for k, (p, q) in enumerate(zip(outside, outside[1:])):
            ex, ey, px, py = q[0] - p[0], q[1] - p[1], p[0] - cx, p[1]
            det = ex * n - ey * c
            if abs(det) < 1e-6:
                continue
            u, d = (py * c - px * n) / det, (ex * py - ey * px) / det
            if 0 <= u <= 1 and d > 0:
                return k, u * math.hypot(ex, ey), d
        raise ValueError(f"an apse window at {a} degrees looks past the outer faces")
    if part == "wall":
        def curve(u, v):
            return cx + r * math.cos(u / r), r * math.sin(u / r), v
        angles = sorted({a for t in tiers for a in t[3]})
        half = max(math.degrees(t[2] / 2 / r) for t in tiers) + 1.5
        stops = sorted({-90.0, 90.0, *(e for a in angles for e in (a - half, a + half))})
        for a, b in zip(stops, stops[1:]):
            m = max(1, round((b - a) / 9))
            for i in range(m):
                a0, a1 = a + (b - a) * i / m, a + (b - a) * (i + 1) / m
                mine = [(t, g) for t in tiers for g in t[3] if a0 < g < a1]
                if mine or m == 1 or not any(a < g < b for g in angles):
                    u0, u1 = math.radians(a0) * r, math.radians(a1) * r
                    _sheet(s, [(u0, floor), (u1, floor), (u1, zb), (u0, zb)], [_arched(math.radians(g) * r, t[0], t[1], t[2]) for t, g in mine], curve, "wall")
                else:
                    u0, u1 = math.radians(a) * r, math.radians(b) * r
                    _sheet(s, [(u0, floor), (u1, floor), (u1, zb), (u0, zb)], [_arched(math.radians(g) * r, t[0], t[1], t[2]) for t in tiers for g in t[3] if a < g < b], curve, "wall")
                    break
    if part == "vault":
        obj = _shell_obj(cx, 0, zb, r, 0.3, -90, 90, cols=20, rows=8)
        if dome_windows:
            obj = _subtract(obj, [_tunnel_obj(_arched(0, *dome_windows[:3]), (cx, 0), math.radians(a), r * 0.3, r + 3) for a in dome_windows[3]])
        s.blender(obj, "wall")
        A = [PI * k / 18 for k in range(19)]
        _grid(s, [[(cx - 0.01, q * math.cos(a), zb + q * math.sin(a)) for a in A] for q in (r, rb + 0.05)], "wall", False)  # the step at the tunnel vault
    if part == "wall":
        for t in (1, -1):
            _quad(s, (cx - 0.01, t * r, floor), (cx - 0.01, t * (rb + 0.05), floor), (cx - 0.01, t * (rb + 0.05), zb), (cx - 0.01, t * r, zb), "wall")
    if part in ("wall", "vault"):
        for t, a in everything:
            if (t is dome_windows) != (part == "vault"):
                continue
            far = hit(a)[2]
            ring = _arched(0, *t[:3], grow=-0.012)
            for p, q in zip(ring, ring[1:] + ring[:1]):
                qa, qb = (math.sqrt(max(0.5, r * r - max(0, v - zb) ** 2 - u * u)) for u, v in (p, q))
                back = 0.5 if part == "vault" else 0.2
                _quad(s, at(qa, a)(*p), at(qb, a)(*q), at(far - back, a)(*q), at(far - back, a)(*p), "+#b5a88c")
            _pane(s, _arched(0, *t[:3], grow=0.02), at(far - back - 0.22, a), at(far - back - 0.25, a), (4, 9) if t[1] - t[0] > 3 else (3, 3))
        return
    eaves, head = top
    inner = [(39.0, 0.5 * y, head) for _, y in outside]
    if part == "outer":
        low, high = {}, {}
        for t, a in everything:
            k, u, _ = hit(a)
            (high if t is dome_windows else low).setdefault(k, []).append(_arched(u, *t[:3]))
        for k, (p, q) in enumerate(zip(outside, outside[1:])):
            f, L = _run([p, q])
            _sheet(s, [(0, z0), (L, z0), (L, wall_top), (0, wall_top)], low.get(k, []), lambda u, v: f(u, 0, v), "wall", back=lambda u, v: f(u, 0.35, v))
            _sheet(s, [(0, wall_top - 0.1), (L, wall_top - 0.1), (L, eaves), (0, eaves)], high.get(k, []), lambda u, v: f(u, 0.3, v), "+#cfc4b4", back=lambda u, v: f(u, 0.6, v))
            _quad(s, f(0, 0, wall_top), f(L, 0, wall_top), f(L, 0.35, wall_top), f(0, 0.35, wall_top), "+#cfc4b4")
            if L > 2:  # flat strips up the corners and a small cornice
                for u0, u1 in ((0.02, 0.75), (L - 0.75, L - 0.02)):
                    _block(s, f, u0, u1, -0.14, 0.05, z0, wall_top - 0.3, "wall")
                _block(s, f, 0.1, L - 0.1, -0.25, 0.1, wall_top - 0.29, wall_top - 0.02, "#7f8688")
    else:
        rim = [(x + (0.1 if x > cx + 2.2 else 0), y * 1.01) for x, y in outside]
        _grid(s, [[(x, y, eaves + 0.01) for x, y in ((x * 0.985, y * 0.93) for x, y in outside)], [(x, y, eaves + 0.01) for x, y in rim], [(x, y, eaves + 0.16) for x, y in rim], inner], "wall", False)
        _quad(s, inner[0], inner[-1], (38.9, inner[-1][1], head), (38.9, inner[0][1], head), "wall")


# ---------------------------------------------------------------- outside masses

@_g()
def hsoph_base_block(s, plan, half_y, z0, top, x0, x1, arch_out=0.4, part="wall", dome_radius=18.0, circle_top=42.1, lead=0.45, rings=0.9, west="wall"):
    """The square mass the dome sits on: two flat sides, each open in a great arch, and two sides against the half domes.
    `part` "wall" or "lead" (its sloping top, up to a circle of `dome_radius` at `circle_top`)."""
    z, n, ax = plan["spring"], 28, plan["ax"]
    if part == "lead":
        m = 48
        circle = [(dome_radius * math.cos(2 * PI * k / m), dome_radius * math.sin(2 * PI * k / m)) for k in range(m + 1)]

        def square(px, py, g):
            t = max(px / (x1 + g), px / (x0 - g), abs(py) / (half_y + g))
            return px / t, py / t
        rim = [[(*square(px, py, g), h) for px, py in circle] for g, h in ((-0.3, top + 0.01), (0.25, top + 0.01), (0.25, top + 0.15))]
        _grid(s, rim + [[(px * 0.99, py * 0.99, circle_top) for px, py in circle]], "wall", False)
        return
    for t in (1, -1):
        q = ax + arch_out
        arch = [(q * math.cos(PI - PI * k / n), z + q * math.sin(PI - PI * k / n)) for k in range(n + 1)]
        _sheet(s, [(x0, z0), (-q, z0)] + arch + [(q, z0), (x1, z0), (x1, top), (x0, top)], [], lambda u, v: (u, t * half_y, v), "wall")
        if rings:
            band = [[(e * math.cos(PI * k / n), t * (half_y + 0.03), z + e * math.sin(PI * k / n)) for k in range(n + 1)] for e in (q, q + rings)]
            _grid(s, band, "+#9a6f5a", False)
    Ro = plan["R"] + lead - 0.15
    for x in (x0, x1):
        q = math.sqrt(max(1, Ro * Ro - max(0, abs(x) - ax - plan["arch"]) ** 2))
        arch = [(q * math.cos(PI - PI * k / n), z + q * math.sin(PI - PI * k / n)) for k in range(n + 1)]
        cut = [(-q, z0)] + arch + [(q, z0)]
        niches = [_arched(t * 14.6, 36.6, 39.4, 1.9) for t in (1, -1)]
        d = -0.35 if x > 0 else 0.35
        _sheet(s, [(-half_y, z0)] + cut + [(half_y, z0), (half_y, top), (-half_y, top)], niches, lambda u, v: (x, u, v), west if x < 0 else "wall", back=lambda u, v: (x + d, u, v))
        for ring in niches:
            _sheet(s, ring, [], lambda u, v: (x + d, u, v), "+#a5745f")
    a, b, h, e = top - 0.55, top - 0.2, half_y, 0.13  # a thin cornice under the lead
    for box in ((x0 - e, -h - e, x0 + 0.05, h + e), (x1 - 0.05, -h - e, x1 + e, h + e), (x0 + 0.04, h - 0.05, x1 - 0.04, h + e), (x0 + 0.04, -h - e, x1 - 0.04, -h + 0.05)):
        s.box(box[0], box[1], a, box[2], box[3], b, "wall")


@_g()
def hsoph_arch_soffit(s, plan, y0, y1, grow=0.4, z0=None, n=28):
    """The deep underside of the great side arches, between the window wall and the outside face."""
    q, z = plan["ax"] + grow, plan["spring"]
    for t in (1, -1):
        ring = [(q * math.cos(PI * k / n), z + q * math.sin(PI * k / n)) for k in range(n + 1)]
        if z0 is not None:
            ring = [(q, z0)] + ring + [(-q, z0)]
        _grid(s, [[(x, t * y, h) for x, h in ring] for y in (y0, y1)], "wall")


@_g()
def hsoph_tower(s, x0, x1, profile, z0=0.0, part="wall", mirror=(1, 1), openings=(), cap=0.18, over=0.25, axis="x", recess=None):
    """A buttress tower: walls from x0 to x1 whose top follows `profile`, [(y, z), ...] from the nave outward.

    `part` "lead" draws the roofs on that profile. `mirror` (sx, sy) puts it in its corner. `openings` are windows
    [face "x" or "y", along, sill, head, width] on its outer sides. `axis` "y" runs it the other way: x and y change
    places. `recess` [from, to, sill, crown, depth, tone] is a tall arched hollow in the face at x0.
    """
    if axis == "y":
        start = len(s.verts)
        hsoph_tower(s, x0, x1, profile, z0, part, (mirror[1], mirror[0]), openings, cap, over, recess=recess)
        s.verts[start:] = [(y, x, z) for x, y, z in s.verts[start:]]
        return
    sx, sy = mirror
    if part == "wall":
        ring = [(profile[0][0], z0)] + [tuple(p) for p in profile] + [(profile[-1][0], z0)]
        ring = [p for k, p in enumerate(ring) if math.dist(p, ring[k - 1]) > 1e-6]
        for x in (x0, x1):
            hole = []
            if recess and x == x0:
                hole = [_arched((recess[0] + recess[1]) / 2, recess[2], recess[3], recess[1] - recess[0], n=8)]
                _sheet(s, hole[0], [], lambda u, v: (sx * (x + recess[4]), sy * u, v), recess[5])
            _sheet(s, ring, hole, lambda u, v: (sx * x, sy * u, v), "wall", back=(lambda u, v: (sx * (x + recess[4]), sy * u, v)) if hole else None, reveal=recess[5] if hole else None)
        for a, b in zip(ring, ring[1:]):
            _quad(s, *((sx * x, sy * y, z) for x, (y, z) in ((x0, a), (x1, a), (x1, b), (x0, b))), "wall")
        for face, at, sill, head, w in openings:
            out = _arched(0, sill, head, w)
            y1 = profile[-1][0]
            for f in ([lambda u, d, v: (sx * (at + u), sy * (y1 + d), v)] if face == "y" else [lambda u, d, v, x=x, t=t: (sx * (x + t * d), sy * (at + u), v) for x, t in ((x0, -1), (x1, 1))]):
                for grow, d, mat in ((0.14, 0.02, "+#b9a08c"), (0.0, 0.035, "glass")):
                    i = len(s.verts)
                    s.verts += [f(u, d, v) for u, v in _arched(0, sill, head, w, grow=grow)]
                    s.faces.append(tuple(range(i, i + len(out))))
                    s.mats.append(mat)
        return
    for (ya, za), (yb, zb) in zip(profile, profile[1:]):
        if yb - ya < 0.4:
            continue  # an upright face
        a, b = ya - (0.04 if ya > profile[0][0] else over), yb + (over if yb == profile[-1][0] else 0.03)
        slope = (zb - za) / (yb - ya)
        ha, hb = za + slope * (a - ya), zb + slope * (b - yb)
        s.solid([(sx * x, sy * y, z + 0.01) for x, y, z in ((x0 - over, a, ha), (x1 + over, a, ha), (x1 + over, b, hb), (x0 - over, b, hb))],
                [(sx * x, sy * y, z + cap) for x, y, z in ((x0 - over, a, ha), (x1 + over, a, ha), (x1 + over, b, hb), (x0 - over, b, hb))], "wall")


@_g()
def hsoph_buttress(s, items, cap="#7f8688", stone="+#b9b0a0"):
    """Later props against the walls. Each item is {"at": [x, y], "to": degrees it leans toward, "width", "pier" (its
    length), "height", "slope" (how much lower its outer edge is), and for a flying one "span" (the arch's length to
    the wall), "reach" (height where the arch meets the wall), "thick" (the arch's depth)}. `at` is its outer foot; "pass" [distance from it, width, height]
    cuts a way through, "courses" are the heights of its pale stone bands."""
    for it in items:
        c, n = math.cos(math.radians(it["to"])), math.sin(math.radians(it["to"]))
        w, long, h, drop = it["width"] / 2, it["pier"], it["height"], it.get("slope", 1.0)
        start = len(s.verts)
        z0 = it.get("base", 0)
        steps = it.get("steps", 0)
        side = [(-it.get("batter", 0), z0), (long, z0), (long, h), (0, h - drop)]
        if it.get("pass"):  # a round-arched way through its foot
            m, wide, high = it["pass"]
            q = wide / 2
            gate = [(m + q, z0), (m + q, high - q)] + [(m + q * math.cos(PI * k / 6), high - q + q * math.sin(PI * k / 6)) for k in range(1, 6)] + [(m - q, high - q), (m - q, z0)]
            side = [(0, z0), (m - q, z0)] + gate[::-1][1:-1] + [(m + q, z0), (long, z0), (long, h), (0, h - drop)]
        _sheet(s, side, [], lambda u, v: (u, -w, v), "wall", back=lambda u, v: (u, w, v), rim=True)
        for z in it.get("courses", ()):
            _grid(s, [[(x, y, v) for x, y in ((long, -w - 0.02), (-0.02, -w - 0.02), (-0.02, w + 0.02), (long, w + 0.02))] for v in (z, z + 0.75)], stone, False)
        s.solid([(-0.15, -w - 0.15, h - drop - 0.13), (long, -w - 0.15, h + 0.02), (long, w + 0.15, h + 0.02), (-0.15, w + 0.15, h - drop - 0.13)],
                [(-0.15, -w - 0.15, h - drop + 0.05), (long, -w - 0.15, h + 0.2), (long, w + 0.15, h + 0.2), (-0.15, w + 0.15, h - drop + 0.05)], cap)
        for k in range(steps):
            s.box(-0.5 * (steps - k), -w - 0.2, z0, 0.0, w + 0.2, z0 + (h - drop) * (k + 1) / (steps + 2), "wall")
        if it.get("span"):
            span, reach, thick = it["span"], it["reach"], it.get("thick", 1.2)
            low = h - drop * 0.3 - thick
            under = [(long + span * (1 - math.cos(PI / 2 * k / 10)) if False else long + span * math.sin(PI / 2 * k / 10), it.get("spring", low - (reach - low) * 0.6 - 2) + (reach - thick - it.get("spring", low - (reach - low) * 0.6 - 2)) * (1 - math.cos(PI / 2 * k / 10))) for k in range(11)]
            if it.get("quadrant", True):  # rises from the pier and flattens toward the wall
                zs = it.get("spring", h - span * 0.9)
                under = [(long - 0.01 + span * (1 - math.cos(PI / 2 * k / 10)), zs + (reach - thick - zs) * math.sin(PI / 2 * k / 10)) for k in range(11)]
            over = [(long + span, reach), (long - 0.01, h - 0.02)]
            s.prism(under + over, -w * 0.96, w * 0.96, "wall")
            s.solid([(long, -w - 0.1, h), (long + span, -w - 0.1, reach + 0.02), (long + span, w + 0.1, reach + 0.02), (long, w + 0.1, h)],
                    [(long, -w - 0.1, h + 0.17), (long + span, -w - 0.1, reach + 0.18), (long + span, w + 0.1, reach + 0.18), (long, w + 0.1, h + 0.17)], cap)
        s.verts[start:] = [(it["at"][0] + x * c - y * n, it["at"][1] + x * n + y * c, z) for x, y, z in s.verts[start:]]


@_g()
def hsoph_minaret(s, base, base_height, shaft, sides=16, ribs=False, taper=0.93, neck=2.5, balcony=0.0, balcony_out=1.0, rail=1.1, upper=0.8, upper_top=0.0, cone=0.0,
                  finial=3.0, rings=(), lead="#727a7d", turn=0.0, foot_color=None, band=None, balcony_color=None):
    """A minaret at the origin: a square foot, a tapering neck, a many-sided shaft, a balcony on rows of small corbels,
    a thinner shaft above it and a pointed lead cap with a finial.

    `base` is the foot's side, `shaft` the shaft's radius, `balcony` its floor height, `upper` the share of the radius
    above it, `upper_top` where the cap begins and `cone` the cap's height. `ribs` raises every second side as a flat rib, `band` is the tone of a tile
    band under the cap.
    """
    b = base / 2

    def ring(r, z, n=sides, ribbed=False):
        out = []
        for k in range(n):
            a = 2 * PI * (k + 0.5) / n + math.radians(turn)
            q = r * (1.055 if ribbed and k % 4 in (0, 1) else 1.0)
            out.append((q * math.cos(a), q * math.sin(a), z))
        return out

    def square(q, z):
        out = []
        for k in range(sides):
            a = 2 * PI * (k + 0.5) / sides + math.radians(turn)
            m = q / max(abs(math.cos(a)), abs(math.sin(a)))
            out.append((m * math.cos(a), m * math.sin(a), z))
        return out
    s.box(-b, -b, 0, b, b, base_height, foot_color or "wall")
    s.box(-b - 0.15, -b - 0.15, 0, b + 0.15, b + 0.15, 0.6, foot_color or "wall")
    s.box(-b - 0.14, -b - 0.14, base_height - 0.45, b + 0.14, b + 0.14, base_height - 0.05, foot_color or "wall")
    s.solid(square(b - 0.02, base_height), ring(shaft * 1.05, base_height + neck), "wall")
    s.solid(ring(shaft * 1.14, base_height + neck - 0.15), ring(shaft * 1.14, base_height + neck + 0.3), "wall")
    s.solid(ring(shaft, base_height + neck, ribbed=ribs), ring(shaft * taper, balcony - 2.2, ribbed=ribs), "wall")
    for h in rings:
        s.solid(ring(shaft * 1.1, h), ring(shaft * 1.1, h + 0.35), "wall")
    steps, r0 = 5, shaft * taper
    for k in range(steps):  # the corbels under the balcony, each ring wider than the last
        r = r0 + balcony_out * ((k + 1) / steps) ** 1.2
        z = balcony - 2.2 + 2.2 * k / steps
        s.solid(ring(r - balcony_out * 0.12, z), ring(r, z + 2.2 / steps + 0.004), balcony_color or "wall")
    R = r0 + balcony_out + 0.1
    s.solid(ring(R, balcony), ring(R, balcony + 0.18), balcony_color or "wall")
    n = sides
    lo = [ring(R - 0.08, balcony + 0.17), ring(R - 0.2, balcony + 0.17)]
    hi = [ring(R - 0.08, balcony + 0.17 + rail), ring(R - 0.2, balcony + 0.17 + rail)]
    for k in range(n):
        m = (k + 1) % n
        _quad(s, lo[0][k], lo[0][m], hi[0][m], hi[0][k], "+#bdb6a6")
        _quad(s, lo[1][k], lo[1][m], hi[1][m], hi[1][k], "+#bdb6a6")
        _quad(s, hi[0][k], hi[0][m], hi[1][m], hi[1][k], "+#bdb6a6")
    ru = r0 * upper
    s.solid(ring(ru, balcony + 0.1), ring(ru * 0.97, upper_top), "wall")
    s.solid(ring(ru * 1.12, upper_top - 0.4), ring(ru * 1.12, upper_top - 0.02), "wall")
    if band:
        s.solid(ring(ru * 1.03, upper_top - 1.5), ring(ru * 1.03, upper_top - 0.45), band)
    s.lathe(0, 0, [(ru * 1.24, upper_top - 0.02), (ru * 1.24, upper_top + 0.12), (ru * 1.1, upper_top + 0.35), (ru * 0.62, upper_top + cone * 0.45), (0.1, upper_top + cone)], lead, sides=sides)
    if finial:
        f = finial
        s.lathe(0, 0, [(0.12, -0.05), (0.08, f * 0.15), (0.26, f * 0.27), (0.08, f * 0.38), (0.19, f * 0.48), (0.06, f * 0.58), (0.12, f * 0.65), (0.04, f * 0.72), (0.03, f * 0.8)], "#b8953f", sides=8, z=upper_top + cone)
        arc = [(0.28 * math.cos(math.radians(d)), 0.28 * math.sin(math.radians(d))) for d in range(-240, 61, 30)]
        z = upper_top + cone + f * 0.9
        s.prism([(x, z + h) for x, h in arc] + [(x * 0.7, z + 0.05 + h * 0.7) for x, h in reversed(arc)], -0.025, 0.025, "#b8953f")


# ---------------------------------------------------------------- floor, furniture and lamps

@_g()
def hsoph_floor(s, plan, bands=(), band="+#7f8b84", omphalion=None, thickness=0.3, z=0.0):
    """The marble floor of the nave: large grey slabs, the dark bands that cross it ([x, width]) and the square of
    colored rounds, `omphalion` [x, y, side]."""
    ring = _nave(plan, 0.35)
    _sheet(s, ring, [], lambda u, v: (u, v, z), "wall", back=lambda u, v: (u, v, z - thickness), rim=True)
    for x, w in bands:
        h = min(plan["ay"], plan["R"]) - 0.4
        _quad(s, (x - w / 2, -h, z + 0.006), (x + w / 2, -h, z + 0.006), (x + w / 2, h, z + 0.006), (x - w / 2, h, z + 0.006), band)
    if omphalion:
        x, y, a = omphalion
        h = a / 2
        _quad(s, (x - h, y - h, z + 0.012), (x + h, y - h, z + 0.012), (x + h, y + h, z + 0.012), (x - h, y + h, z + 0.012), "+#c8c2b2")

        def disc(u, v, r, mat, up):
            n = 24 if r > 0.6 else 14
            i = len(s.verts)
            s.verts += [(x + u + r * math.cos(2 * PI * k / n), y + v + r * math.sin(2 * PI * k / n), z + up) for k in range(n)]
            s.faces.append(tuple(range(i, i + n)))
            s.mats.append(mat)
        disc(0, 0, a * 0.27, "+#8b8d8a", 0.02)
        tones = ("+#7c4a45", "+#5d6f5f", "+#a98f63", "+#77807f")
        for k in range(16):
            t = 2 * PI * k / 16
            disc(a * 0.36 * math.cos(t), a * 0.36 * math.sin(t), a * (0.055 if k % 2 else 0.035), tones[k % 4], 0.02)
        for sx in (1, -1):
            for sy in (1, -1):
                disc(sx * a * 0.39, sy * a * 0.39, a * 0.085, tones[0], 0.02)


@_g()
def hsoph_carpet(s, plan, inset=0.8, z=0.03, tone=None, stripe="+#6f8f82", rows=1.25, x0=-60.0, x1=60.0, clear=()):
    """The prayer carpet laid over the marble, with thin lines for the rows. `clear` are rectangles left open."""
    ring = [(min(max(x, x0), x1), y) for x, y in _nave(plan, -inset)]
    ring = [q for n, q in enumerate(ring) if math.dist(q, ring[n - 1]) > 1e-3]
    _sheet(s, ring, [[(a, b), (c, b), (c, d), (a, d)] for a, b, c, d in clear], lambda u, v: (u, v, z), "wall")
    lo, hi = max(x0, -plan["ax"]) + 0.5, min(x1, plan["ax"]) - 0.5
    for k in range(int((hi - lo) / rows)):
        x, h = lo + k * rows, plan["ay"] - inset - 0.2
        spans = [(-h, h)]
        for a, b, c, d in clear:
            if a - 0.1 < x < c + 0.1:
                spans = [q for u, v in spans for q in ((u, min(v, b)), (max(u, d), v)) if q[1] - q[0] > 0.2]
        for u, v in spans:
            _quad(s, (x, u, z + 0.007), (x + 0.07, u, z + 0.007), (x + 0.07, v, z + 0.007), (x, v, z + 0.007), stripe)


@_g()
def hsoph_round_panels(s, at, diameter, gold="#c9a648", rim=0.28, tilt=8.0, strokes=True):
    """Great round painted panels hung high on the piers: `at` lists [x, y, z, degrees it faces]. The gold lettering is
    a plain stand-in of long upright strokes over curved ones, not a copy of the writing."""
    r = diameter / 2
    for x, y, z, face in at:
        c, n = math.cos(math.radians(face)), math.sin(math.radians(face))
        lean = math.sin(math.radians(tilt))

        def f(u, v, d, x=x, y=y, z=z, c=c, n=n):  # u to the right as seen from the front, v up, d toward the room
            d = d + (v + r) * lean
            return x + d * c - u * n, y + d * n + u * c, z + v
        ring = [(math.cos(2 * PI * k / 32), math.sin(2 * PI * k / 32)) for k in range(32)]
        for d in (0.02, 0.14):
            i = len(s.verts)
            s.verts += [f(r * a, r * b, d) for a, b in ring]
            s.faces.append(tuple(range(i, i + 32)))
            s.mats.append("wall")
        prof = ((r - rim, 0.13), (r - rim, 0.22), (r - rim / 2, 0.27), (r + 0.04, 0.2), (r + 0.04, 0.0))
        _grid(s, [[f(q * a, q * b, d) for a, b in ring + ring[:1]] for q, d in prof], gold)
        if not strokes:
            continue
        w = r * 0.045

        def stroke(path, width):
            rows = [[], []]
            for k, (u, v) in enumerate(path):
                a, b = path[max(0, k - 1)], path[min(len(path) - 1, k + 1)]
                L = math.dist(a, b) or 1
                du, dv = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
                q = width * (0.55 + 0.45 * math.sin(PI * (k + 0.5) / len(path)))
                rows[0].append(f((u + du * q) * r, (v + dv * q) * r, 0.155))
                rows[1].append(f((u - du * q) * r, (v - dv * q) * r, 0.155))
            _grid(s, rows, gold, False)
        for k, (u, h) in enumerate(((-0.42, 0.5), (-0.14, 0.58), (0.14, 0.55), (0.42, 0.42))):
            stroke([(u, -0.18), (u + 0.02, h * 0.5), (u - 0.01, h)], 0.045)
        stroke([(0.62 * math.cos(math.radians(d)), -0.12 + 0.36 * math.sin(math.radians(d))) for d in range(180, 361, 20)], 0.06)
        stroke([(-0.3 + 0.25 * math.cos(math.radians(d)), -0.1 + 0.2 * math.sin(math.radians(d))) for d in range(180, 361, 30)], 0.045)
        stroke([(-0.25, 0.68), (0.0, 0.62), (0.25, 0.7)], 0.03)


@_g("metal")
def hsoph_lamp_rings(s, at, light="~#ffdf9d", links=4):
    """Low iron rings of oil lamps hung on long chains. `at` lists [x, y, height, radius, height of the ceiling, lamps]."""
    for x, y, z, r, top, lamps in at:
        n = max(12, min(24, lamps))
        for q, h in ((r, z), (r * 0.55, z + 0.25)) if r > 1.4 else ((r, z),):
            a = [2 * PI * k / n for k in range(n + 1)]
            _grid(s, [[(x + p * math.cos(t), y + p * math.sin(t), h + e) for t in a] for p, e in ((q, 0), (q, 0.07))], "metal", False)
            _grid(s, [[(x + p * math.cos(t), y + p * math.sin(t), h + 0.07) for t in a] for p in (q, q + 0.05)], "metal", False)
        for k in range(links):
            t = 2 * PI * k / links
            _rod(s, (x + r * math.cos(t), y + r * math.sin(t), z + 0.05), (x, y, z + max(1.6, r * 0.9)), 0.012, "metal", sides=3)
            _rod(s, (x - r * math.cos(t), y - r * math.sin(t), z + 0.03), (x, y, z + 0.03), 0.02, "metal", sides=3)
        _rod(s, (x, y, z + max(1.6, r * 0.9)), (x, y, top), 0.013, "metal", sides=3)
        for k in range(lamps):
            t = 2 * PI * (k + 0.5) / lamps
            _spin(s, x + r * math.cos(t), y + r * math.sin(t), [(0.035, -0.12), (0.1, 0.15)], light, 5, z)


@_g()
def hsoph_mihrab(s, width, height, depth=0.9, tone="+#d9d2c0", gold="#b8953f", niche="+#6d7f77", candles=True):
    """The prayer niche: a many-sided recess with a stalactite hood in a tall marble frame with a crest. It faces -x;
    the origin is the middle of its foot."""
    w, h = width / 2, height
    iw, ih = w * 0.52, h * 0.66
    ring = [(-iw, 0), (iw, 0), (iw, ih * 0.7)] + [(iw * math.cos(PI * k / 10) , ih * 0.7 + ih * 0.3 * math.sin(PI * k / 10) ** 0.8) for k in range(1, 10)] + [(-iw, ih * 0.7)]
    _sheet(s, [(-w, 0), (-iw, 0)] + [ring[-1]] + ring[-2:2:-1] + [ring[2], (iw, 0), (w, 0), (w, h), (-w, h)], [], lambda u, v: (-0.35, u, v), "wall", back=lambda u, v: (0.0, u, v), rim=True)
    pts = [(-iw, 0.0), (-iw * 0.8, depth * 0.6), (-iw * 0.3, depth), (iw * 0.3, depth), (iw * 0.8, depth * 0.6), (iw, 0.0)]
    _grid(s, [[(-0.34 + d, u, v) for u, d in pts] for v in (0.02, ih * 0.7)], niche, False)
    for k in range(5):  # the hood, in steps
        a, b = 1 - k / 5, 1 - (k + 1) / 5
        z0, z1 = ih * (0.7 + 0.3 * k / 5), ih * (0.7 + 0.3 * (k + 1) / 5)
        _grid(s, [[(-0.34 + d * a, u * a, z0) for u, d in pts], [(-0.34 + d * a, u * a, z1) for u, d in pts], [(-0.34 + d * b, u * b, z1) for u, d in pts]], tone, False)
    for q, d, mat in ((0.0, 0.10, tone), (0.28, 0.06, gold)):
        for u0, u1, z0, z1 in ((-w + q, -w + q + 0.2, 0, h - q), (w - q - 0.2, w - q, 0, h - q), (-w + q + 0.19, w - q - 0.19, h - q - 0.2, h - q - 0.01)):
            s.box(-0.35 - d, u0 + (0.02 if not q else 0), z0 - 0.02, -0.34, u1 - (0.02 if not q else 0), z1 - 0.02, mat)
    crest = [(-w * 0.9, h - 0.02), (w * 0.9, h - 0.02), (w * 0.62, h + 0.5), (w * 0.3, h + 0.62), (0, h + 1.35), (-w * 0.3, h + 0.62), (-w * 0.62, h + 0.5)]
    s.solid([(-0.4, u, v) for u, v in crest], [(-0.1, u, v) for u, v in crest], gold)
    if candles:
        for t in (-1, 1):
            s.lathe(-1.1, t * (w + 0.7), [(0.42, 0), (0.42, 0.1), (0.15, 0.3), (0.12, 0.8), (0.24, 0.95), (0.2, 1.05)], "#a98a45", sides=12)
            s.tube(-1.1, t * (w + 0.7), 1.04, 3.0, 0.13, "#ece4cd", sides=10)


@_g()
def hsoph_minbar(s, length, width, height, hood=3.2, tone="+#cfc7b4", dark="+#8f8a7c", lead="#b8953f"):
    """The pulpit: a straight marble stair between pierced sides, a door at its foot and a pointed hood over the top
    step. It climbs along +x; the origin is its lower end, on its center line."""
    w, n = width / 2, 14
    top = height
    for k in range(n):
        x = 0.7 + (length - 1.9) * k / n
        s.box(x, -w + 0.12, 0, length - 1.2, w - 0.12, top * (k + 1) / n - (0.0 if k < n - 1 else 0.01), dark)
    for t in (-1, 1):
        y0, y1 = sorted((t * w, t * (w - 0.1)))
        tri = [(0.6, 0.0), (length - 1.2, 0.0), (length - 1.2, top + 0.9), (0.6, 0.95)]
        s.prism(tri, y0, y1, "wall")
        yy = t * (w + 0.012)
        for k in range(4):  # raised triangles and stars on the sides
            x0, x1 = 1.6 + (length - 3.4) * k / 4, 1.6 + (length - 3.4) * (k + 0.86) / 4
            z = 0.5 + (top - 0.2) * k / 4
            i = len(s.verts)
            s.verts += [(x0, yy, 0.35), (x1, yy, 0.35), (x1, yy, z + 0.5), (x0, yy, z)]
            s.faces.append((i, i + 1, i + 2, i + 3))
            s.mats.append(dark)
        s.box(length - 1.21, y0, 0, length, y1, 2.1, "wall")
        s.box(0.0, y0 - 0.05, 0, 0.55, y1 + 0.05, 3.0, tone)
    s.box(-0.02, -w - 0.1, 2.98, 0.57, w + 0.1, 3.4, tone)
    s.solid([(0.05, -w * 0.9, 3.39), (0.5, -w * 0.9, 3.39), (0.5, w * 0.9, 3.39), (0.05, w * 0.9, 3.39)], [(0.05, -0.12, 4.1), (0.5, -0.12, 4.1), (0.5, 0.12, 4.1), (0.05, 0.12, 4.1)], lead)
    s.box(length - 1.21, -w + 0.02, top - 0.12, length - 0.01, w - 0.02, top, dark)
    for x in (length - 1.12, length - 0.09):
        for y in (-w + 0.08, w - 0.08):
            s.tube(x, y, top - 0.01, top + 2.3, 0.07, "wall", sides=8)
    s.box(length - 1.24, -w - 0.03, top + 2.29, length + 0.03, w + 0.03, top + 2.6, "wall")
    s.lathe(length - 0.6, 0, [(w * 0.95, top + 2.59), (w * 0.95, top + 3.0), (w * 0.35, top + 2.6 + hood * 0.55), (0.03, top + 2.6 + hood)], lead, sides=8)


@_g()
def hsoph_loge(s, width, depth, height, across=3, deep=2, radius=0.17, rail=0.9, thick=0.35, tone="+#cfc9ba", lattice=0.0, roof=0.0, gold="#b8953f", post=1.1, sides=8, arched=0.0):
    """A marble platform on small columns for the reciters, or, with `lattice` and `roof`, a closed royal box behind gilt
    screens. The origin is its south-west corner."""
    for i in range(across + 1):
        for j in range(deep + 1):
            drop = arched
            if 0 < i < across and 0 < j < deep:
                continue
            x, y = 0.25 + (width - 0.5) * i / across, 0.25 + (depth - 0.5) * j / deep
            s.lathe(x, y, [(radius * 1.5, 0), (radius * 1.5, 0.12), (radius, 0.24), (radius * 0.92, height - 0.32 - drop), (radius * 1.6, height - 0.02 - drop)], tone, sides=sides)
    s.box(0, 0, height - 0.03, width, depth, height + thick, "wall")
    if arched:  # small round arches from column to column, `arched` high
        zs = height - 0.04 - arched
        for a, b, n in (((0.25, 0.25), (width - 0.25, 0.25), across), ((0.25, depth - 0.25), (width - 0.25, depth - 0.25), across), ((0.25, 0.25), (0.25, depth - 0.25), deep), ((width - 0.25, 0.25), (width - 0.25, depth - 0.25), deep)):
            f, L = _run([a, b])
            for k in range(n):
                m, h, q = L * (k + 0.5) / n, L / n / 2, L / n / 2 - radius
                us = [m - h] + [m - q * math.cos(PI * j / 8) for j in range(9)] + [m + h]
                zz = [zs] + [zs + (arched - 0.1) * math.sin(PI * j / 8) for j in range(9)] + [zs]
                for d in (-radius, radius):
                    _grid(s, [[f(u, d, z) for u, z in zip(us, zz)], [f(u, d, height - 0.02) for u in us]], "wall", False)
                _grid(s, [[f(u, d, z) for u, z in zip(us, zz)] for d in (-radius, radius)], tone, False)
    s.box(-0.08, -0.08, height + thick - 0.1, width + 0.08, depth + 0.08, height + thick + 0.05, "wall")
    z = height + thick + 0.04
    h = lattice or rail
    for x0, y0, x1, y1 in ((0, 0, width, 0), (0, depth, width, depth), (0, 0, 0, depth), (width, 0, width, depth)):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, round(L / post))
        for k in range(n + 1):
            x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            s.box(x - 0.06, y - 0.06, z, x + 0.06, y + 0.06, z + h, gold if lattice else tone)
        dx, dy = (0.03, 0) if x0 == x1 else (0, 0.03)
        s.box(min(x0, x1) - dx, min(y0, y1) - dy, z + (h - 0.9 if lattice else 0) + 0.05, max(x0, x1) + dx, max(y0, y1) + dy, z + h - 0.12, "+#a58a4c" if lattice else tone)
        dx, dy = (0.09, 0) if x0 == x1 else (0, 0.09)
        s.box(min(x0, x1) - 0.09, min(y0, y1) - 0.09, z + h, max(x0, x1) + 0.09, max(y0, y1) + 0.09, z + h + 0.1, gold if lattice else tone)
        if lattice:
            m = max(3, round(L / 0.28))
            for k in range(1, m):
                x, y = x0 + (x1 - x0) * k / m, y0 + (y1 - y0) * k / m
                _rod(s, (x, y, z), (x, y, z + h - 0.85), 0.018, gold, sides=3)
            for k in range(1, 6):
                zz = z + (h - 0.9) * k / 6
                _rod(s, (x0, y0, zz), (x1, y1, zz), 0.018, gold, sides=3)
    if roof:
        s.lathe(width / 2, depth / 2, [(min(width, depth) * 0.6, z + h + 0.09), (min(width, depth) * 0.52, z + h + roof * 0.35), (min(width, depth) * 0.2, z + h + roof * 0.75), (0.04, z + h + roof)], gold, sides=12)


@_g()
def hsoph_urns(s, at, radius=0.85, height=1.75, stand=0.35):
    """Large round marble water jars with a lid and small taps, cut from one block."""
    for x, y in at:
        r, h = radius, height
        s.lathe(x, y, [(r * 0.55, 0), (r * 0.6, stand), (r * 0.62, stand + 0.02), (r * 0.94, stand + h * 0.22), (r, stand + h * 0.42), (r * 0.9, stand + h * 0.68), (r * 0.5, stand + h * 0.86), (r * 0.46, stand + h * 0.92), (r * 0.62, stand + h * 0.95), (r * 0.5, stand + h * 1.02), (r * 0.12, stand + h * 1.12), (0.03, stand + h * 1.2)], "wall", sides=16)


@_g()
def hsoph_screen(s, x, half, depth=6.0, height=4.6, count=12, radius=0.24, silver="#b9bcc0", gold="#c9a648", floor=0.18):
    """The altar screen of the church: a low step and columns in a U before the apse, slabs between them and a beam on
    top. It opens toward the apse; `x` is its front, `half` its half width."""
    path = [(x + depth, -half), (x, -half), (x, half), (x + depth, half)]
    s.box(x - 0.6, -half - 0.6, 0, x + depth, half + 0.6, floor, "wall")
    total = sum(math.dist(a, b) for a, b in zip(path, path[1:]))
    for k in range(count):
        d = total * (k + 0.5) / count
        for a, b in zip(path, path[1:]):
            L = math.dist(a, b)
            if d <= L:
                px, py = a[0] + (b[0] - a[0]) * d / L, a[1] + (b[1] - a[1]) * d / L
                break
            d -= L
        s.lathe(px, py, [(radius * 1.4, floor), (radius * 1.4, floor + 0.2), (radius, floor + 0.35), (radius * 0.88, height - 0.5), (radius * 1.5, height + 0.01)], silver, sides=10)
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        e = 0.17
        lo, hi = (min(ax, bx) - e, min(ay, by) - e), (max(ax, bx) + e, max(ay, by) + e)
        s.box(*lo, height, *hi, height + 0.45, silver)
        L = math.dist((ax, ay), (bx, by))
        for u0, u1 in ((0, 1),) if abs(ax - bx) > 1 else ((0, 0.42), (0.58, 1)):  # the holy doors stay open in the middle
            p, q = (ax + (bx - ax) * u0, ay + (by - ay) * u0), (ax + (bx - ax) * u1, ay + (by - ay) * u1)
            s.box(min(p[0], q[0]) - 0.07, min(p[1], q[1]) - 0.07, floor - 0.01, max(p[0], q[0]) + 0.07, max(p[1], q[1]) + 0.07, floor + 1.05, silver)


@_g()
def hsoph_ambo(s, x, y=0.0, radius=2.0, height=2.6, stair=3.6, columns=8, tone="+#cfc8b9", silver="#b9bcc0"):
    """The great pulpit of the church in the middle of the nave: an oval platform on columns with a stair east and west."""
    s.lathe(x, y, [(radius + 0.5, 0), (radius + 0.5, 0.2)], "wall", sides=24)
    for k in range(columns):
        a = 2 * PI * (k + 0.5) / columns
        s.tube(x + radius * 0.85 * math.cos(a), y + radius * 0.85 * math.sin(a), 0.19, height, 0.16, "+#6b7d70", sides=8)
    s.lathe(x, y, [(radius, height - 0.02), (radius + 0.1, height + 0.12), (radius + 0.1, height + 0.3)], tone, sides=24)
    n = 24
    for k in range(n):
        a, b = 2 * PI * k / n, 2 * PI * (k + 1) / n
        if min(abs(math.sin(a)), abs(math.sin(b))) * radius < 0.55 and True:
            continue
        for q, t in ((radius, 0), (radius - 0.1, 0)):
            _quad(s, *((x + q * math.cos(c), y + q * math.sin(c), z) for c, z in ((a, height + 0.29), (b, height + 0.29), (b, height + 1.2), (a, height + 1.2))), silver)
        _quad(s, *((x + q * math.cos(c), y + q * math.sin(c), height + 1.2) for q, c in ((radius, a), (radius, b), (radius - 0.1, b), (radius - 0.1, a))), silver)
    for t in (1, -1):
        m = 11
        for k in range(m):
            x0, x1 = sorted((x + t * (radius - 0.1), x + t * (radius + stair * (1 - k / m))))
            s.box(x0, y - 0.6, 0, x1, y + 0.6, height * (k + 1) / m, "wall")
        for d in (-0.72, 0.62):
            ring = [(x + t * (radius + stair), 0), (x + t * radius, 0), (x + t * radius, height + 0.95), (x + t * (radius + stair), 0.95)]
            s.prism(ring, y + d, y + d + 0.1, tone)


@_g()
def hsoph_altar_canopy(s, x, y=0.0, half=1.7, height=4.2, silver="#c0c3c6", gold="#c9a648"):
    """The altar table under a silver canopy on four columns with a pointed eight-sided roof."""
    s.box(x - 1.0, y - 1.5, 0, x + 1.0, y + 1.5, 1.05, gold)
    for sx in (1, -1):
        for sy in (1, -1):
            s.lathe(x + sx * half, y + sy * half, [(0.32, 0), (0.32, 0.2), (0.2, 0.35), (0.18, height - 0.5), (0.34, height + 0.01)], silver, sides=10)
    s.box(x - half - 0.3, y - half - 0.3, height, x + half + 0.3, y + half + 0.3, height + 0.35, silver)
    s.lathe(x, y, [(half * 1.2, height + 0.34), (half * 0.9, height + 1.0), (0.08, height + 3.4)], silver, sides=8)
    s.box(x - 0.05, y - 0.05, height + 3.35, x + 0.05, y + 0.05, height + 4.4, gold)
    s.box(x - 0.045, y - 0.33, height + 3.95, x + 0.045, y + 0.33, height + 4.05, gold)


@_g()
def hsoph_seraphs(s, plan, corners=(45, 135, 225, 315), z=36.0, size=1.0, faces=True, wings=("+#465262", "+#6b5138", "+#55606a"), gold="+#b0914f"):
    """The four winged angels in the corners under the dome: plain stand-ins, a broad mass of feathers in six wings round a
    small round face (or a gilt star over it). The feathers stop at the edges of the great arches."""
    ax, ay, zc = plan["ax"], plan["ay"], plan["spring"]
    R = ax * math.sqrt(2)
    rise = math.asin((z - zc) / R)
    for a in corners:
        def f(u, v, up, a=a):  # u along the level, v up the curve, laid on the sphere and kept inside the corner
            el = min(rise + v / R, math.radians(44.5))
            q = R * math.cos(el)
            room = math.radians(45) - math.acos(min(1, ax / q)) - 0.012
            th = math.radians(a) + max(-room, min(room, u / q))
            m = R - up
            return m * math.cos(el) * math.cos(th), m * math.cos(el) * math.sin(th) * ay / ax, zc + m * math.sin(el)

        def disc(r, up, mat, n=14):
            i = len(s.verts)
            s.verts += [f(r * math.cos(2 * PI * k / n), r * math.sin(2 * PI * k / n), up) for k in range(n)]
            s.faces.append(tuple(range(i, i + n)))
            s.mats.append(mat)
        # [turned from upright, root across, length, half width, tone]: two hang down and cross, two spread, two cross above
        for k, (turn, root, L, w, tone) in enumerate(((193, -0.75, 6.2, 1.25, wings[1]), (167, 0.75, 6.2, 1.25, wings[1]), (94, 0.2, 6.0, 1.45, wings[0]), (-94, -0.2, 6.0, 1.45, wings[0]), (24, -0.6, 4.6, 1.3, wings[2]), (-24, 0.6, 4.6, 1.3, wings[2]))):
            c, n, up = math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0.08 + 0.105 * k

            def g(p, e, lift, c=c, n=n, root=root):  # p across the wing, e along it
                return f(size * (root + p * c + e * n), size * (-p * n + e * c), lift)
            shape = [(0.0, 0.7), (0.35, 1.0), (0.6, 0.86), (0.82, 0.6), (1.0, 0.12)]
            cut = (-1, -0.46, -0.37, 0.37, 0.46, 1)  # the two gold feather lines are let into the wing, not laid on it
            for j in range(5):
                _grid(s, [[g(p * w * b, e * L, up) for p in cut[j:j + 2]] for e, b in shape], gold if j in (1, 3) else tone)
        disc(0.95 * size, 0.7, wings[1])
        disc(0.7 * size, 0.73, "+#c8a183" if faces else "+#d6b04f")


@_g("wall", "roof")
def hsoph_domed_house(s, sides, radius, height, dome, part="wall", windows=1, rows=((1.2, 3.2),), width=1.0, drum=0.0, turn=0.0, every=1):
    """A small building of its own beside the church: many-sided or square walls (`sides`) under a lead dome (a tomb,
    a treasury, a baptistery). `radius` is to its corners, `rows` the sills and heads of its windows, on
    `every` so many sides."""
    pts = [(radius * math.cos(math.radians(turn) + 2 * PI * (k + 0.5) / sides), radius * math.sin(math.radians(turn) + 2 * PI * (k + 0.5) / sides)) for k in range(sides)]
    flat = radius * math.cos(PI / sides)
    if part == "wall":
        for k in range(sides):
            f, L = _run([pts[k], pts[(k + 1) % sides]])
            mine = rows if k % every == 0 else ()
            rings = [_arched(L * (m + 0.5) / windows, a, b, width) for a, b in mine for m in range(windows)]
            _sheet(s, [(0, 0), (L, 0), (L, height), (0, height)], rings, lambda u, v: f(u, 0, v), "wall", back=lambda u, v: f(u, 0.4, v))
            for a, b in mine:
                for m in range(windows):
                    _pane(s, _arched(L * (m + 0.5) / windows, a, b, width, grow=0.015), lambda u, v: f(u, 0.3, v), lambda u, v: f(u, 0.33, v), (3, 4))
            _grid(s, [[f(u, d, v) for u in (0, L)] for d, v in ((0.02, height - 0.02), (-0.18, height - 0.02), (-0.18, height + 0.35))], "wall", False)
        if drum:
            s.tube(0, 0, height + 0.3, height + 0.36 + drum, flat * 0.93, "wall", sides=max(16, sides))
    else:
        z = height + 0.34
        n = max(24, sides * 2)
        ring = [(q[0] * 1.03, q[1] * 1.03, z + 0.02) for q in pts]
        s.solid(ring, [(x, y, z + 0.14) for x, y, _ in ring], "roof")
        z += drum
        q = flat * 0.95
        s.lathe(0, 0, [(q + 0.12, z + 0.1), (q + 0.12, z + 0.25)] + [(q * math.cos(PI / 2 * j / 8), z + 0.25 + dome * math.sin(PI / 2 * j / 8)) for j in range(1, 8)] + [(0.02, z + 0.25 + dome)], "roof", sides=n)
        s.lathe(0, 0, [(0.16, -0.1), (0.06, 0.3), (0.2, 0.55), (0.05, 0.85), (0.02, 1.0)], "#8f979d", sides=6, z=z + 0.25 + dome)


@_g("wall")
def hsoph_hipped(s, x0, y0, x1, y1, height, rise=1.2, cap="#7f8688", rows=(), base=0.0, sides=("S", "E", "N", "W")):
    """A plain rectangular annex: masonry walls with rows of windows [sill, head, width, spacing] under a low hipped lead roof."""
    corners = {"S": [[x0, y0], [x1, y0]], "E": [[x1, y0], [x1, y1]], "N": [[x1, y1], [x0, y1]], "W": [[x0, y1], [x0, y0]]}
    for name in ("S", "E", "N", "W"):
        f, L = _run(corners[name])
        rings = []
        if name in sides:
            for a, b, w, gap in rows:
                n = max(1, int(L / gap))
                rings += [_arched(L / 2 + (k - (n - 1) / 2) * gap, a, b, w) for k in range(n)]
        _sheet(s, [(0, base), (L, base), (L, height), (0, height)], rings, lambda u, v: f(u, 0, v), "wall", back=lambda u, v: f(u, 0.35, v))
        for ring in rings:
            i = len(s.verts)
            s.verts += [f(u, 0.25, v) for u, v in ring]
            s.faces.append(tuple(range(i, i + len(ring))))
            s.mats.append("glass")
    o, m = 0.3, min(x1 - x0, y1 - y0) / 2
    lo = [(x0 - o, y0 - o), (x1 + o, y0 - o), (x1 + o, y1 + o), (x0 - o, y1 + o)]
    hi = [(x0 + m, y0 + m), (x1 - m, y0 + m), (x1 - m, y1 - m), (x0 + m, y1 - m)]
    s.solid([(x, y, height - 0.02) for x, y in lo], [(x, y, height + 0.12) for x, y in lo], cap)
    s.solid([(x, y, height + 0.11) for x, y in lo], [(x, y, height + 0.12 + rise) for x, y in hi], cap)


@_g()
def hsoph_cross_arch(s, x0, x1, y0, y1, springs, top, z0s, where="all", n=10):
    """Masonry over an aisle, with a round arch cut through it on each floor: `springs` [[z, rise], ...], `z0s` the
    floors they stand on. Drawn as blocks between the arches, from x0 to x1 and y0 to y1."""
    flips = {"NE": (1, 1), "NW": (-1, 1), "SE": (1, -1), "SW": (-1, -1)}
    for name in (flips if where == "all" else where.split()):
        sx, sy = flips[name]
        for i, (z, rise) in enumerate(springs):
            hi = z0s[i + 1] if i + 1 < len(z0s) else top
            m, h = (y0 + y1) / 2, (y1 - y0) / 2
            arch = [(m - h * math.cos(PI * k / n), z + rise * math.sin(PI * k / n)) for k in range(n + 1)]
            for x in (x0, x1):
                _grid(s, [[(sx * x, sy * y, v) for y, v in arch], [(sx * x, sy * y, hi) for y, v in arch]], "wall", False)
            _grid(s, [[(sx * x, sy * y, v) for y, v in arch] for x in (x0, x1)], "wall")


@_g()
def hsoph_lead_domes(s, at, cols=20, rows=5):
    """Low lead-covered domes over the vaults of the galleries: `at` lists [x, y, half width x, half width y, foot, top]."""
    for x, y, hx, hy, z, top in at:
        g = [[(x + hx * math.cos(2 * PI * k / cols), y + hy * math.sin(2 * PI * k / cols), z - 0.3) for k in range(cols + 1)]]
        g += [[(x + hx * math.cos(PI / 2 * j / rows) * math.cos(2 * PI * k / cols), y + hy * math.cos(PI / 2 * j / rows) * math.sin(2 * PI * k / cols), z + (top - z) * math.sin(PI / 2 * j / rows)) for k in range(cols + 1)] for j in range(rows + 1)]
        _grid(s, g, "wall")


@_g()
def hsoph_columns(s, at, radius=0.35, shafts=("#8f9088",), white="#d9d5ca", piers=(), sides=8):
    """Free-standing columns of the aisles and galleries, [x, y, foot, top], and square `piers` [x, y, foot, top, side]."""
    for k, (x, y, z0, z1) in enumerate(at):
        f, _ = _run([[x - 1, y], [x + 1, y]])
        _shaft(s, f, 1.0, 0.0, z0, z1, radius, shafts[k % len(shafts)], white, sides)
    for x, y, z0, z1, a in piers:
        h = a / 2
        s.box(x - h, y - h, z0, x + h, y + h, z1, "wall")
        s.box(x - h - 0.12, y - h - 0.12, z0 - 0.03, x + h + 0.12, y + h + 0.12, z0 + 0.4, white)
        s.box(x - h - 0.12, y - h - 0.12, z1 - 0.45, x + h + 0.12, y + h + 0.12, z1 + 0.01, white)


@_g()
def hsoph_barrel_run(s, x0, x1, y0, y1, spring, crown, thickness=0.25, n=14, ends=True):
    """A plain tunnel vault along y (the gallery over the narthex)."""
    m, h = (x0 + x1) / 2, (x1 - x0) / 2
    arc = [(m - h * math.cos(PI * k / n), spring + (crown - spring) * math.sin(PI * k / n)) for k in range(n + 1)]
    front = [[(x, y, z) for x, z in arc] for y in (y0, y1)]
    s.sheet(front, [[(x, y, z + thickness) for x, y, z in row] for row in front], "wall")


@_g()
def hsoph_stripes(s, runs, z0, z1, step=1.15, band=0.28, out=0.012, skip=(), arches=(), spokes=()):
    """Painted level stripes on outside walls. Each run is [[x, y], [x, y]] with the outside on its right, or
    [[x, y], [x, y], bottom, top], or {"round": [x, y, radius, from, to], "z": [bottom, top]} for a round wall (degrees).
    `skip` lists [run, from, to, bottom, top] where windows interrupt them, `arches` [run, center, spring, radius] where a
    round arch does; `spokes` [run, center, spring, inner radius, outer radius] turn them into rays round an arch."""
    for i, run in enumerate(runs):
        if isinstance(run, dict):
            x, y, r, a0, a1 = run["round"]
            lo, hi = run["z"]
            L, piece = math.radians(a1 - a0) * r, 1.6

            def f(u, d, z, x=x, y=y, r=r, a0=a0):
                a = math.radians(a0) + u / r
                return x + (r - d * 10) * math.cos(a), y + (r - d * 10) * math.sin(a), z  # well clear of the flat facets
        else:
            f, L = _run(run[:2])
            piece = 1e9
            lo, hi = (run[2], run[3]) if len(run) > 2 else (z0, z1)
        z = math.ceil(lo / step) * step
        while z + band <= hi:
            cuts = [(a, b) for r_, a, b, c, d in skip if r_ == i and c < z + band and d > z]
            for r_, m, zs, q in arches:
                if r_ == i and z < zs + q:
                    h = q if z < zs else math.sqrt(q * q - (z - zs) ** 2)
                    cuts.append((m - h, m + h))
            u = 0.0
            for a, b in sorted(cuts) + [(L, L)]:
                if a - u > 0.05:
                    n = max(1, math.ceil((a - u) / piece))
                    us = [u + (a - u) * k / n for k in range(n + 1)]
                    _grid(s, [[f(w, -out, v) for w in us] for v in (z, z + band)], "wall", False)
                u = max(u, b)
            z += step
        for r_, m, zs, q0, q1 in spokes:
            if r_ == i:
                n = round(PI * q0 / step)
                for k in range(n):
                    a, w = PI * (k + 0.5) / n, band / 2 / q0
                    _quad(s, *(f(m + q * math.cos(b), -out - 0.04, zs + q * math.sin(b)) for q, b in ((q0, a - w), (q1, a - w), (q1, a + w), (q0, a + w))), "wall")


@_g()
def hsoph_lean_ends(s, profile, base, at, thickness=0.4):
    """The triangles of wall that close a lean-to roof at both ends: `profile` [[x, z], [x, z]] is the roof's line."""
    (xa, za), (xb, zb) = profile
    for y in at:
        t = math.copysign(thickness, -y)
        ring = [(xa, base), (xb, base), (xb, zb), (xa, max(za, base + 0.01))]
        s.solid([(x, y, z) for x, z in ring], [(x, y + t, z) for x, z in ring], "wall")


@_g()
def hsoph_flyers(s, at, x0=-61.1, x1=-56.5, wall_x=-49.7, top=(19.0, 19.3, 19.8), width=2.6, roof=9.75, cap="#7f8688", stone="+#b9b0a0"):
    """The flying buttresses of the west front, one at each y in `at`: a tall pier at x0 to x1 and an arm to the gallery
    wall with a pointed opening through it, over a quarter arch that clears the porch roof. Pale stone courses band the pier."""
    w = width / 2
    arc = [(x1 + (wall_x - x1) * math.sin(PI / 2 * k / 6), roof + 0.4 + (13.0 - roof - 0.4) * (1 - math.cos(PI / 2 * k / 6)) ** 0.6) for k in range(7)]
    ring = [(x0, 0), (x1, 0)] + arc + [(wall_x, top[2]), (x1, top[1]), (x0, top[0])]
    a, b, m = -54.5, -50.6, -52.55
    hole = [(a, 14.0), (b, 14.0), (b, 16.0), (b - 0.45, 17.0), (m, 18.0), (a + 0.45, 17.0), (a, 16.0)]
    for y in at:
        _sheet(s, ring, [hole], lambda u, v: (u, y - w, v), "wall", back=lambda u, v: (u, y + w, v), rim=True)
        s.box(x0 - 0.25, y - w - 0.25, 0, x1 + 0.1, y + w + 0.25, 1.2, "wall")
        s.box(x0 - 0.2, y - w - 0.12, 9.9, x1 + 0.12, y + w + 0.12, 10.25, stone)
        for z in (3.0, 5.2, 7.4, 12.2, 14.4, 16.6):
            s.box(x0 - 0.02, y - w - 0.02, z, x1 + 0.02, y + w + 0.02, z + 0.7, stone)
        for p, q in (((x0 - 0.2, top[0] - 0.03), (x1, top[1])), ((x1, top[1]), (wall_x, top[2]))):
            s.solid([(p[0], y - w - 0.15, p[1] + 0.01), (q[0], y - w - 0.15, q[1] + 0.01), (q[0], y + w + 0.15, q[1] + 0.01), (p[0], y + w + 0.15, p[1] + 0.01)],
                    [(p[0], y - w - 0.15, p[1] + 0.18), (q[0], y - w - 0.15, q[1] + 0.18), (q[0], y + w + 0.15, q[1] + 0.18), (p[0], y + w + 0.15, p[1] + 0.18)], cap)


@_g()
def hsoph_turret(s, x0, x1, y0, y1, z0, spring, part="wall", mirror=(1, 1), disc=2.3, over=0.2, pitched=None):
    """The round-topped turret on the outer end of a buttress tower: walls up to `spring`, a half-round vault running
    out from the dome above, and on its outer face a round disc with an eight-petal flower over a slit window."""
    sx, sy = mirror
    m, r = (x0 + x1) / 2, (x1 - x0) / 2

    def arch(q, z=0.0):
        return [(m + q * math.cos(PI * k / 10), spring + z + q * math.sin(PI * k / 10)) for k in range(11)]
    if pitched:  # as it was before 1849: plain walls to `pitched` [eaves, ridge] under a small lead roof
        lo, hi = pitched
        if part == "wall":
            ring = [(x0, z0), (x1, z0), (x1, lo), (m, hi), (x0, lo)]
            for y in (y0, y1):
                _sheet(s, ring, [], lambda u, v: (sx * u, sy * y, v), "wall")
            for x in (x0, x1):
                _quad(s, *((sx * x, sy * y, z) for y, z in ((y0, z0), (y1, z0), (y1, lo), (y0, lo))), "wall")
        else:
            for x in (x0 - over, x1 + over):
                g = (hi - lo) / r
                p = [(sx * a, sy * b, c) for a, b, c in ((x, y0 - 0.02, lo - over * g + 0.01), (x, y1 + over, lo - over * g + 0.01), (m, y1 + over, hi + 0.01), (m, y0 - 0.02, hi + 0.01))]
                s.solid(p, [(a, b, c + 0.17) for a, b, c in p], "wall")
        return
    if part == "wall":
        ring = [(x0, z0), (x1, z0)] + arch(r)
        for y in (y0, y1):
            _sheet(s, ring, [], lambda u, v: (sx * u, sy * y, v), "wall")
        for x in (x0, x1):
            _quad(s, *((sx * x, sy * y, z) for y, z in ((y0, z0), (y1, z0), (y1, spring), (y0, spring))), "wall")
        c, q = spring + 0.15, disc / 2
        for size, d, mat in ((q, 0.03, "+#d9cbb9"), (q * 0.86, 0.05, "+#a9826c")):
            i = len(s.verts)
            s.verts += [(sx * (m + size * math.cos(2 * PI * k / 20)), sy * (y1 + d), c + size * math.sin(2 * PI * k / 20)) for k in range(20)]
            s.faces.append(tuple(range(i, i + 20)))
            s.mats.append(mat)
        for k in range(8):
            a, i = 2 * PI * k / 8, len(s.verts)
            for u, v in ((0.12, 0), (0.45, 0.19), (0.78, 0), (0.45, -0.19)):
                s.verts.append((sx * (m + q * (u * math.cos(a) - v * math.sin(a))), sy * (y1 + 0.07), c + q * (u * math.sin(a) + v * math.cos(a))))
            s.faces.append((i, i + 1, i + 2, i + 3))
            s.mats.append("+#d9cbb9")
        i = len(s.verts)
        s.verts += [(sx * u, sy * (y1 + 0.03), v) for u, v in _arched(m, z0 - 1.6, z0 + 0.2, 0.5)]
        s.faces.append(tuple(range(i, len(s.verts))))
        s.mats.append("glass")
    else:
        rows = [[(sx * x, sy * y, z) for x, z in arch(q, 0.02)] for y, q in ((y0 - 0.02, r), (y0 - 0.02, r + 0.17), (y1 + over, r + 0.17), (y1 + over, r))]
        _grid(s, rows, "wall")


@_g()
def hsoph_gable_roofs(s, at, crown, foot, back=0.17):
    """Round-backed lead roofs behind the big arched gables: `at` lists [x from, x to, y outside, y inside] and may add its
    own [crown, foot], and "x" for a gable in an end wall (x and y change places)."""
    whole = crown, foot
    for x0, x1, y1, y0, *more in at:
        crown, foot = more[0] if more else whole
        i = len(s.verts)
        m, h = (x0 + x1) / 2, (x1 - x0) / 2
        t = math.copysign(0.25, y1)
        arc = [(m + (h + back) * math.cos(PI * k / 14), foot + (crown - foot + back) * math.sin(PI * k / 14)) for k in range(15)]
        inner = [(m + h * math.cos(PI * k / 14), foot + (crown - foot) * math.sin(PI * k / 14) + 0.01) for k in range(15)]
        _grid(s, [[(x, y1 + t, z) for x, z in inner], [(x, y1 + t, z) for x, z in arc], [(x, y0, z) for x, z in arc]], "wall")
        if len(more) > 1:
            s.verts[i:] = [(y, x, z) for x, y, z in s.verts[i:]]


@_g()
def hsoph_royal_loge(s, x, y, radius, floor, top, bridge=None, gold="#b8953f", tone="+#d8d3c6", sides=8):
    """The sultan's loge: an eight-sided platform on slim columns, closed with gilt grilles, and a bridge to the aisle
    (`bridge` [x, y] is where it lands)."""
    pts = [(x + radius * math.cos(2 * PI * (k + 0.5) / sides), y + radius * math.sin(2 * PI * (k + 0.5) / sides)) for k in range(sides)]
    s.solid([(a, b, floor - 0.4) for a, b in pts], [(a, b, floor) for a, b in pts], "wall")
    wide = [(x + (a - x) * 1.05, y + (b - y) * 1.05) for a, b in pts]
    s.solid([(a, b, floor - 0.15) for a, b in wide], [(a, b, floor + 0.08) for a, b in wide], tone)
    for k, (a, b) in enumerate(pts):
        u, v = x + (a - x) * 0.93, y + (b - y) * 0.93
        s.lathe(u, v, [(0.28, 0.0), (0.28, 0.2), (0.17, 0.35), (0.15, floor - 0.8), (0.28, floor - 0.39)], tone, sides=8)
        c, d = pts[(k + 1) % sides]
        f, L = _run([(a, b), (c, d)])
        s.tube(a, b, floor, top + 0.3, 0.09, gold, sides=6)
        _block(s, f, 0.05, L - 0.05, -0.04, 0.04, floor + 0.05, floor + 0.95, tone)
        _block(s, f, 0.0, L, -0.09, 0.09, top - 0.1, top + 0.2, gold)
        _block(s, f, 0.0, L, -0.07, 0.07, floor + 0.94, floor + 1.06, gold)
        _block(s, f, 0.05, L - 0.05, -0.015, 0.015, floor + 1.03, top - 0.08, "+#8d713a")  # the close mesh, nearly solid
        for j in range(1, 6):
            for d in (-0.03, 0.03):
                _quad(s, f(L * j / 6 - 0.025, d, floor + 1.05), f(L * j / 6 + 0.025, d, floor + 1.05), f(L * j / 6 + 0.025, d, top - 0.1), f(L * j / 6 - 0.025, d, top - 0.1), gold)
    s.lathe(x, y, [(radius * 1.12, top + 0.15), (radius * 1.12, top + 0.32), (radius * 0.45, top + 1.35), (0.05, top + 2.2)], "#8f979d", sides=sides)
    if bridge:
        dx, dy = bridge[0] - x, bridge[1] - y
        L = math.hypot(dx, dy)
        f, _ = _run([(x + dx / L * radius * 0.9, y + dy / L * radius * 0.9), bridge])
        L -= radius * 0.9
        _block(s, f, 0, L, -0.7, 0.7, floor - 0.35, floor - 0.02, "wall")
        for e in (-0.72, 0.64):
            _block(s, f, 0.02, L - 0.02, e, e + 0.08, floor - 0.06, top - 0.9, "+#a58a4c")
        for u in (L * 0.55, L - 0.3):
            px, py, _ = f(u, 0, 0)
            s.tube(px, py, 0, floor - 0.34, 0.16, tone, sides=8)


@_g()
def hsoph_pulpit(s, x, y, floor, facing=0.0, tone="+#cfc7b4"):
    """The preacher's marble chair on a high stand, with its own stair."""
    i = len(s.verts)
    s.box(-0.6, -0.6, 0, 0.6, 0.6, floor, "wall")
    for a, b, c, d in ((-0.68, -0.68, 0.68, -0.58), (-0.68, 0.58, 0.68, 0.68), (0.58, -0.57, 0.68, 0.57)):
        s.box(a, b, floor - 0.1, c, d, floor + 0.85, tone)
    for k in range(9):
        s.box(-0.6 - 0.3 * (9 - k), -0.5, 0, -0.59, 0.5, floor * (k + 1) / 10, tone)
    c, n = math.cos(math.radians(facing)), math.sin(math.radians(facing))
    s.verts[i:] = [(x + a * c - b * n, y + a * n + b * c, z) for a, b, z in s.verts[i:]]


@_g()
def hsoph_apse_figure(s, plan, z=(24.5, 29.0), robe="+#2f3f63", gold="+#d6b04f", skin="+#c8a183", seat="+#a07f4e"):
    """The mosaic of the Virgin seated with the Child in the half dome over the altar: a plain stand-in in flat shapes."""
    r, zb = plan["apse"], plan["barrel"][2]
    cx = plan["ax"] + plan["arch"] + _cuts(plan)[2][1] + plan["barrel"][1]
    lo, H = z[0], z[1] - z[0]

    def f(u, v, up):  # u across, v up in shares of the height, laid on the inside of the half dome
        h = min(lo + v * H - zb, r * 0.97)
        q = math.sqrt(max(0.3, (r - up) ** 2 - h * h))
        a = u / max(q, 1.5)
        return cx + q * math.cos(a), q * math.sin(a), zb + h

    def shape(pts, up, mat):
        i = len(s.verts)
        s.verts += [f(u, v, up) for u, v in pts]
        from mathutils.geometry import tessellate_polygon
        for t in tessellate_polygon([[Vector((u * 3, v * H, 0)) for u, v in pts]]):
            s.faces.append(tuple(i + k for k in t))
            s.mats.append(mat)

    def disc(u, v, q, up, mat):
        shape([(u + q * math.cos(2 * PI * k / 14), v + q * math.sin(2 * PI * k / 14) / H) for k in range(14)], up, mat)
    shape([(-1.3, 0.02), (1.3, 0.02), (1.3, 0.12), (1.05, 0.12), (1.05, 0.46), (-1.05, 0.46), (-1.05, 0.12), (-1.3, 0.12)], 0.10, seat)
    shape([(-0.85, 0.03), (0.85, 0.03), (0.95, 0.3), (0.62, 0.45), (0.72, 0.68), (0.3, 0.8), (-0.3, 0.8), (-0.72, 0.68), (-0.62, 0.45), (-0.95, 0.3)], 0.16, robe)
    disc(0, 0.87, 0.62, 0.14, gold)
    disc(0, 0.87, 0.42, 0.19, robe)
    disc(0, 0.865, 0.27, 0.22, skin)
    shape([(-0.32, 0.32), (0.32, 0.32), (0.3, 0.56), (-0.3, 0.56)], 0.21, gold)
    disc(0, 0.615, 0.24, 0.23, skin)


@_g()
def hsoph_seats(s, plan, steps=7, rise=0.35, run=0.55, floor=0.9, tone=None):
    """The curved marble seats of the clergy, stepping up round the apse."""
    r = plan["apse"] - 0.03
    cx = plan["ax"] + plan["arch"] + _cuts(plan)[2][1] + plan["barrel"][1]
    A = [math.radians(a) for a in range(-90, 91, 15)]
    for k in range(steps):
        q0, z0, z1 = r - run * (k + 0), floor + rise * (steps - k - 1), floor + rise * (steps - k)
        q1 = r - run * (k + 1)
        _grid(s, [[(cx + q * math.cos(a), q * math.sin(a), z) for a in A] for q, z in ((q0, z1), (q1, z1), (q1, z0))], "wall", False)
    for t in (1, -1):
        for k in range(steps):
            y0, y1 = r - run * k, r - run * (k + 1)
            _quad(s, (cx, t * y0, floor), (cx, t * y1, floor), (cx, t * y1, floor + rise * (steps - k)), (cx, t * y0, floor + rise * (steps - k)), "wall")


@_g()
def hsoph_solea(s, x0, x1, half=1.5, height=1.05, floor=0.18, tone="+#cfc8b9"):
    """The walled path from the altar screen to the great pulpit."""
    s.box(x0, -half - 0.3, 0, x1, half + 0.3, floor, "wall")
    for t in (1, -1):
        a, b = sorted((t * half, t * (half + 0.14)))
        s.box(x0 + 0.02, a, floor - 0.02, x1 - 0.02, b, floor + height, tone)
        n = max(2, round((x1 - x0) / 1.6))
        for k in range(n + 1):
            x = x0 + 0.12 + (x1 - x0 - 0.24) * k / n
            s.box(x - 0.11, a - 0.04, floor - 0.05, x + 0.11, b + 0.04, floor + height + 0.18, "wall")


@_g("metal")
def hsoph_grille_wall(s, runs, z0, z1, gap=0.3, bar=0.018, rows=8):
    """An open bronze screen between slim posts, as before the library in the south aisle."""
    for run in runs:
        f, L = _run(run)
        n = max(2, round(L / gap))
        for k in range(n + 1):
            u = L * k / n
            p = f(u, 0, z0)
            _rod(s, p, (p[0], p[1], z1), 0.07 if k % 7 == 0 else bar, "metal", sides=4)
        for k in range(rows + 1):
            z = z0 + 0.03 + (z1 - z0 - 0.06) * k / rows
            _rod(s, f(0, 0, z), f(L, 0, z), 0.05 if k in (0, rows) else bar, "metal", sides=4)


@_g()
def hsoph_portico(s, large, small, axis_x, half, floor=1.0, steps=6, tread=0.38, wall_x=-64.7, wall_top=16.7, windows=(7.0, 13.0, 19.0), white="#d9d5ca", ruin=False, roof="#a5a3a0"):
    """The columned porch of the church of 415 after its excavator's drawing: columns in a line along y on a stepped
    platform, the `large` ones in the middle under a gable broken by an arch, the `small` ones at the sides under a straight
    beam with a lean-to roof, and the church's front wall behind. `ruin` leaves what was dug out: steps, the feet of the
    columns and blocks of the beam lying before them (north half only)."""
    F = floor
    y0 = 0.0 if ruin else -half
    for k in range(steps):
        s.box(axis_x - 1.0 - tread * (steps - 1 - k), y0, 0, wall_x + (0.1 if ruin else 0.05), half, F * (k + 1) / steps, "wall")
    f, _ = _run([[axis_x, 0], [axis_x, 1]])
    places = sorted([(y, 0.5, 10.0) for y in large] + [(y, 0.4, 7.3) for y in small])
    if ruin:
        for y, q, h in places:
            if y > 0:
                s.box(axis_x - q * 1.4, y - q * 1.4, F - 0.01, axis_x + q * 1.4, y + q * 1.4, F + 0.35, white)
                s.lathe(axis_x, y, [(q * 1.3, 0.34), (q * 1.3, 0.6), (q, 0.75), (q, 1.5)], white, sides=12, z=F)
        for k in range(4):
            y = 4 + k * 5.2
            s.box(axis_x - 5.6, y - 1.3, 0, axis_x - 4.7, y + 1.3, 0.95, white)
        return
    for y, q, h in places:
        _shaft(s, f, y, 0.0, F, F + h, q, white, white, 12, plain=True)
    front, back = axis_x - 0.6, axis_x + 0.6
    outer = max(large) + 0.7
    for t in (1, -1):  # the side beams and their lean-to roofs
        a, b = sorted((t * (outer + 0.02), t * (half - 0.3)))
        s.box(front, a, F + 7.32, back, b, F + 8.4, "wall")
        s.box(front - 0.35, a, F + 8.39, back, b, F + 8.9, "wall")
        s.solid([(front - 0.5, a, F + 8.91), (wall_x + 0.02, a, F + 10.6), (wall_x + 0.02, b, F + 10.6), (front - 0.5, b, F + 8.91)],
                [(front - 0.5, a, F + 9.1), (wall_x + 0.02, a, F + 10.8), (wall_x + 0.02, b, F + 10.8), (front - 0.5, b, F + 9.1)], roof)
    e, r, c = 7.25, 2.7, F + 13.4 - 2.7  # the gable: half width, the arch's radius and the height of its center
    arch = [(r * math.cos(PI * k / 14), c + r * math.sin(PI * k / 14)) for k in range(15)]
    ring = [(-e + 0.3, F + 10.02), (-r, F + 10.02)] + arch[::-1] + [(r, F + 10.02), (e - 0.3, F + 10.02), (e - 0.3, F + 11.7), (0, F + 15.3), (-e + 0.3, F + 11.7)]
    _sheet(s, ring, [], lambda u, v: (front, u, v), "wall", back=lambda u, v: (back, u, v), rim=True)
    for q0, q1, d in ((r, r + 0.25, 0.12), (r + 0.25, r + 0.55, 0.2), (r + 0.55, r + 0.8, 0.3)):  # carved rings of the arch
        A = [PI * k / 14 for k in range(15)]
        _grid(s, [[(front - w, q * math.cos(a), c + q * math.sin(a)) for a in A] for q, w in ((q0, 0.0), (q0, d), (q1, d), (q1, 0.0))], "wall", False)
    for t in (1, -1):  # beam moldings and the sloping cornice, which is also the roof
        a, b = sorted((t * (r + 0.85), t * (e + 0.05)))
        s.box(front - 0.3, a, F + 11.25, front + 0.05, b, F + 11.7, "wall")
        p = [(t * (e + 0.25), F + 11.68), (0, F + 15.4)]
        s.solid([(front - 0.45, *p[0]), (wall_x + 0.02, *p[0]), (wall_x + 0.02, *p[1]), (front - 0.45, *p[1])],
                [(x, y, z + 0.32) for x, y, z in ((front - 0.45, *p[0]), (wall_x + 0.02, *p[0]), (wall_x + 0.02, *p[1]), (front - 0.45, *p[1]))], "wall")
    hsoph_wall(s, [[[wall_x, half + 2.4], [wall_x, -half - 2.4]]], 0, wall_top, 0.7, rows=[
        dict(at=[half + 2.4], sill=0, head=F + 7.2, width=3.3, kind="door", flat=True, frame=0.5, color="#5b4a33"),
        dict(at=[half + 2.4 + t * y for y in windows for t in (1, -1)], sill=11.4, head=14.3, width=1.8, bars=(3, 4))])


@_g("wall", "roof")
def hsoph_basilica(s, x0, x1, half, nave, low, high, rise=6.0, apse=7.0, part="wall"):
    """A plain long church with low aisles, a higher middle nave under a wooden roof and a round apse: the church of 415,
    known only from texts and its porch. `part` "wall" or "roof"."""
    if part == "wall":
        n = int((x1 - x0) / 13)
        at = [(x1 - x0) * (k + 0.5) / n for k in range(n)]
        hsoph_wall(s, [[[x0, -half], [x1, -half]], [[x1, half], [x0, half]]], 0, low, 1.0, rows=[dict(at=at, sill=3.5, head=7.0, width=1.8, bars=(2, 3))])
        hsoph_wall(s, [[[x0, -nave], [x1, -nave]], [[x1, nave], [x0, nave]]], low, high, 0.9, rows=[dict(at=at, sill=low + 4.6, head=high - 1.0, width=1.8, bars=(2, 3))])
        for x, face in ((x0, -1), (x1, 1)):
            ring = [(-half, 0), (half, 0), (half, low), (nave, low + 3.6), (nave, high), (0, high + rise), (-nave, high), (-nave, low + 3.6), (-half, low)]
            _sheet(s, ring, [], lambda u, v: (x, u, v), "wall", back=lambda u, v: (x - face * 0.9, u, v), rim=True)
        A = [PI * k / 12 - PI / 2 for k in range(13)]
        _grid(s, [[(x1 + apse * math.cos(a), apse * math.sin(a), z) for a in A] for z in (0, high - 3)], "wall")
    else:
        o = 0.5
        for t in (1, -1):
            for (ya, za), (yb, zb) in (((half + o, low - 0.1), (nave - 0.02, low + 3.65)), ((nave + o, high - 0.15), (0, high + rise + 0.05))):
                p = [(x0 - o, t * ya, za), (x1 + o, t * ya, za), (x1 + o, t * yb, zb), (x0 - o, t * yb, zb)]
                s.solid(p, [(x, y, z + 0.18) for x, y, z in p], "roof")
        g = [[(x1 + 0.4 + (apse + 0.4) * math.cos(PI / 2 * j / 5) * math.cos(a), (apse + 0.4) * math.cos(PI / 2 * j / 5) * math.sin(a), high - 3 + 5.0 * math.sin(PI / 2 * j / 5)) for a in (PI * k / 12 - PI / 2 for k in range(13))] for j in range(6)]
        _grid(s, g, "roof")


@_g()
def hsoph_work_platform(s, legs, side, top, block=5.6, block_height=1.3, truss=(20.5, 24.5), storey=3.2, post=0.35, base="+#b9b6ae"):
    """The steel tower frame put up inside in 2025: four square lattice legs on concrete blocks, tied by a lattice truss on
    all four sides and by a ring beam at the top. `legs` are their centers, going round."""
    h, b, e = side / 2, block / 2, post / 2

    def bar(p, q, w):
        _rod(s, p, q, w * 0.75, "wall", 3)
    for x, y in legs:
        s.box(x - b, y - b, 0, x + b, y + b, block_height, base)
        c = [(x + a * (h - e), y + d * (h - e)) for a, d in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        for a, d in c:
            _grid(s, [[(a + u * e, d + v * e, z) for u, v in ((1, 1), (-1, 1), (-1, -1), (1, -1), (1, 1))] for z in (block_height, top)], "wall", False)
        n = round((top - block_height) / storey)
        for k in range(n):
            z0, z1 = block_height + (top - block_height) * k / n, block_height + (top - block_height) * (k + 1) / n
            for p, q in zip(c, c[1:] + c[:1]):
                if k % 2:
                    p, q = q, p
                bar((*p, z0 + 0.1), (*q, z1 - 0.1), 0.07)
                bar((*p, z1 - 0.08), (*q, z1 - 0.08), 0.08)
    for (ax, ay), (bx, by) in zip(legs, legs[1:] + legs[:1]):
        L = math.dist((ax, ay), (bx, by))
        c, n = (bx - ax) / L, (by - ay) / L
        for d in (h - e, -(h - e)):
            p, q = (ax + c * h - n * d, ay + n * h + c * d), (bx - c * h - n * d, by - n * h + c * d)

            def at(u, z):
                return p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, z
            for z in (*truss, top - 0.2, top - 1.4):
                bar(at(0, z), at(1, z), 0.13)
            m = 6
            for lo, hi in (truss, (top - 1.4, top - 0.2)):
                for k in range(m):
                    bar(at(k / m, lo if k % 2 else hi), at((k + 1) / m, hi if k % 2 else lo), 0.08)


@_g()
def hsoph_dome_cover(s, radius, foot, top, ring=(48.0, 24.0), stand=42.3, gores=16, steel="#8b9094"):
    """The temporary roof of 2026 over the whole dome: a smooth dome of grey cloth in `gores` strips, on an open steel
    ring that sticks out round it (`ring`: its lower height and outer radius), held by posts from the roof below at `stand`."""
    n = gores * 2
    R, cz, e0 = _cap(radius, foot, top - foot)
    rows = [[(R * math.cos(e) * (1 if j < 8 else 0) * math.cos(2 * PI * k / n), R * math.cos(e) * (1 if j < 8 else 0) * math.sin(2 * PI * k / n), cz + R * math.sin(e)) for k in range(n + 1)]
            for j, e in ((j, e0 + (PI / 2 - e0) * j / 8) for j in range(9))]
    _grid(s, rows, "wall")
    for k in range(gores):  # the seams
        a = 2 * PI * (k + 0.5) / gores
        a = 2 * PI * k / gores
        _roll(s, [(R * math.cos(e0 + (PI / 2 - e0) * j / 8) * math.cos(a), R * math.cos(e0 + (PI / 2 - e0) * j / 8) * math.sin(a), cz + R * math.sin(e0 + (PI / 2 - e0) * j / 8)) for j in range(8)], a, 0.14, 0.1, "+#777b7e")
    z0, q1 = ring
    q0 = radius - 0.3
    m = 24

    def at(q, k, z):
        return q * math.cos(2 * PI * k / m), q * math.sin(2 * PI * k / m), z
    for k in range(m):
        wide = q1 if k % 6 in (3, 4) else (q0 + q1) / 2
        for q in (q0, (q0 + q1) / 2):
            for z in (z0, foot - 0.05):
                _rod(s, at(q, k, z), at(q, k + 1, z), 0.07, steel, sides=3)
        _rod(s, at((q0 + q1) / 2, k, z0), at((q0 + q1) / 2, k + 1, foot - 0.05), 0.05, steel, sides=3)
        _rod(s, at(q0, k, z0), at(wide, k, z0), 0.06, steel, sides=3)
        _rod(s, at(wide, k, z0), at(q0, k, foot - 0.05), 0.05, steel, sides=3)
        if k % 2 == 0:
            _rod(s, at(q0, k, stand), at(q0, k, z0), 0.08, steel, sides=3)


@_g()
def hsoph_nets(s, boxes, drum=None, lines=2.0, tone="+#26392f", pole="#7d8387"):
    """Green scaffold nets: thin upright sheets round the parts under repair. `boxes` are [x0, y0, x1, y1, bottom, top, sides],
    `sides` naming the faces hung with net ("S", "E", "N", "W") and "T" for a boarded top; `drum` is
    [radius, bottom, top, from, to], a curved one (degrees)."""
    def hang(f, L, z0, z1):
        for d in (0.0, 0.06):
            _quad(s, f(0, d, z0), f(L, d, z0), f(L, d, z1), f(0, d, z1), "wall")
        n = max(1, round((z1 - z0) / lines))
        for k in range(1, n):
            z = z0 + (z1 - z0) * k / n
            _quad(s, f(0, -0.02, z), f(L, -0.02, z), f(L, -0.02, z + 0.1), f(0, -0.02, z + 0.1), tone)
        m = max(1, round(L / 2.6))
        for k in range(m + 1):
            u = min(max(L * k / m, 0.06), L - 0.06)
            _quad(s, f(u - 0.05, -0.035, z0), f(u + 0.05, -0.035, z0), f(u + 0.05, -0.035, z1 + 0.7), f(u - 0.05, -0.035, z1 + 0.7), pole)
    for x0, y0, x1, y1, z0, z1, names in boxes:
        lines_ = {"S": [[x0, y0], [x1, y0]], "E": [[x1, y0], [x1, y1]], "N": [[x1, y1], [x0, y1]], "W": [[x0, y1], [x0, y0]]}
        for name in names:
            if name == "T":
                s.box(x0 + 0.1, y0 + 0.1, z1 - 0.3, x1 - 0.1, y1 - 0.1, z1 - 0.1, "#8f7a57")
            else:
                f, L = _run(lines_[name])
                hang(f, L, z0, z1)
    if drum:
        r, z0, z1, a0, a1 = drum
        n = max(2, round(abs(a1 - a0) / 11.25))
        p = [(r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
        for a, b in zip(p, p[1:]):
            f, L = _run([a, b])
            hang(f, L, z0, z1)


@_g()
def hsoph_finial(s, height):
    """The gilded finial on top of the great dome: globes on a stem and a crescent."""
    h = height
    s.lathe(0, 0, [(1.0, -0.3), (1.2, 0.25), (1.1, 0.75), (0.6, 1.25), (0.2, 1.7), (0.4, h * 0.34), (0.15, h * 0.4), (0.36, h * 0.47), (0.12, h * 0.54), (0.28, h * 0.6), (0.08, h * 0.66), (0.05, h * 0.82)], "wall", sides=12)
    arc = [(0.5 * math.cos(math.radians(d)), 0.5 * math.sin(math.radians(d))) for d in range(-240, 61, 25)]
    z = h * 0.9
    s.prism([(x, z + v) for x, v in arc] + [(x * 0.72, z + 0.09 + v * 0.72) for x, v in reversed(arc)], -0.04, 0.04, "wall")
