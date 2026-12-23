"""The Templo Mayor of Tenochtitlan, Mexico City (mexico-templo-mayor): this building's own generators.

The temple was enlarged by building a new pyramid over the old one, again and again, so everything is drawn in one shared
frame: x runs east into the pyramid, y runs north, the temple faces -x.

A stage is a "body": {base: [x0, y0, x1, y1], z0, foot, tiers: [{h, lean, ledge}], stairs: {...}}. `lean` is how far the
wall leans in over the tier's height and `ledge` the width of the walk above it; each is one number or [west, south,
east, north]. `foot` carries the walls down into the ground.
stairs: {x0, x1, z0, z1, n, flights: [[y0, y1], ...], rails: [[y0, y1], ...], rail: {up, z_kink, front, top}}: x0 is
the foot and x1 the edge of the platform; the rails (balustrades) run `up` above the steps and turn steeper at z_kink.

A ruin is the same body cut off by an uneven surface: `cut` is {rect, step, z, rough, zones: [{outline or rect, z}],
seed, drop}; later zones win and `drop` lowers it all. `inner` lists the bodies already standing inside, which are taken out of this one, so that the
stages lie round each other like the skins of an onion.
"""
import math

from ..generators import Shape, bpy, generator

B = "mexico-templo-mayor"


def _g(*main):
    return generator("building", main=main or ("wall",), building=B)


def _rand(*key):
    """The same key always gives the same number from 0 to 1."""
    n = math.sin(sum(k * w for k, w in zip(key, (12.9898, 78.233, 37.719, 4.581, 91.17)))) * 43758.5453
    return n - math.floor(n)


def _four(v):
    return list(v) if isinstance(v, (list, tuple)) else [v] * 4


def _in(rect, by):
    w, s, e, n = _four(by)
    return [rect[0] + w, rect[1] + s, rect[2] - e, rect[3] - n]


def _ring(rect, z):
    x0, y0, x1, y1 = rect
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]


def _loft(s, rings, mat):
    """Join rings of points (same count, bottom to top) into one closed solid. `mat` may be a list, one per band, then the top."""
    n, start = len(rings[0]), len(s.verts)
    mats = mat if isinstance(mat, list) else [mat] * len(rings)
    for r in rings:
        s.verts += [tuple(p) for p in r]
    s.faces.append(tuple(range(start, start + n))[::-1])
    s.mats.append(mats[0])
    for k in range(len(rings) - 1):
        a = start + k * n
        for i in range(n):
            j = (i + 1) % n
            s.faces.append((a + i, a + j, a + n + j, a + n + i))
            s.mats.append(mats[k])
    s.faces.append(tuple(range(start + (len(rings) - 1) * n, start + len(rings) * n)))
    s.mats.append(mats[-1])


def _body_rings(b, grow=0.0):
    rect, z = _in(b["base"], -grow), b["z0"]
    rings = [_ring(rect, z - b.get("foot", 0.5) - grow)]
    if b.get("foot", 0.5) > 0:
        rings.append(_ring(rect, z))
    for k, t in enumerate(b["tiers"]):
        z += t["h"]
        rect = _in(rect, t.get("lean", 0))
        rings.append(_ring(rect, z + grow))
        if k < len(b["tiers"]) - 1:
            rect = _in(rect, t.get("ledge", 0.6))
            rings.append(_ring(rect, z + grow))
    return rings


def body_top(b):
    """The top platform of a body: (rect, z)."""
    r = _body_rings(b)[-1]
    return [r[0][0], r[0][1], r[2][0], r[2][1]], r[0][2]


def _flight_line(st, grow=0.0):
    n, x0, x1, z0, z1 = st["n"], st["x0"], st["x1"], st["z0"], st["z1"]
    run, rise = (x1 - x0) / max(1, n - 1), (z1 - z0) / n
    pts = [(x0 - grow, z0 - st.get("foot", 0.5) - grow)]
    for i in range(n - 1):
        pts += [(x0 + i * run - grow, z0 + (i + 1) * rise + grow), (x0 + (i + 1) * run - grow, z0 + (i + 1) * rise + grow)]
    pts += [(x1 + 0.37, z1 - rise + grow), (x1 + 0.37, z0 - st.get("foot", 0.5) - grow)]
    return pts


def _rail_line(st, grow=0.0):
    r = st.get("rail", {})
    n, x0, x1, z0, z1 = st["n"], st["x0"], st["x1"], st["z0"], st["z1"]
    rise = (z1 - z0) / n
    slope = (z1 - z0 - rise) / (x1 - x0)
    up, front = r.get("up", 0.35), r.get("front", 0.3)
    top = z1 + r.get("top", 0.02) + grow
    kink = r.get("z_kink", z0 + 0.86 * (z1 - z0))

    def line(x):
        return z0 + rise + up + (x - x0) * slope
    xk = x0 + (kink - z0 - rise - up) / slope
    foot = z0 - st.get("foot", 0.5) - grow - 0.007
    x_top = min(x1 - 0.02, xk + (top - kink) * r.get("steep", 0.18))
    return [(x0 - front - grow, foot), (x0 - front - grow, max(z0 + 0.02, line(x0 - front)) + grow), (xk - grow, kink + grow), (x_top - grow, top),
            (x1 + 0.43, top), (x1 + 0.43, foot)]


def _stairs(s, st, mat, rail_mat, grow=0.0, flights=True, rails=True):
    if flights:
        line = _flight_line(st, grow)
        for y0, y1 in st["flights"]:
            s.prism(line, y0 - grow, y1 + grow, mat)
    if rails and st.get("rails"):
        line = _rail_line(st, grow)
        for y0, y1 in st["rails"]:
            s.prism(line, y0 - grow, y1 + grow, rail_mat)


def _all_stairs(b):
    st = b.get("stairs")
    return st if isinstance(st, list) else [st] if st else []


# ---- cutting, with Blender's booleans

def _zone_z(cut, x, y):
    z = cut.get("z", 1e3)
    for zone in cut.get("zones", []):
        if "rect" in zone:
            x0, y0, x1, y1 = zone["rect"]
            hit = x0 <= x <= x1 and y0 <= y <= y1
        else:
            pts, hit = zone["outline"], False
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                    hit = not hit
        if hit:
            v = zone["z"]
            if isinstance(v, list):  # a slope: [z at the west edge, z at the east edge] or [sw, se, ne, nw] over the zone's box
                xs, ys = ([zone["rect"][0], zone["rect"][2]], [zone["rect"][1], zone["rect"][3]]) if "rect" in zone else (
                    [min(p[0] for p in pts), max(p[0] for p in pts)], [min(p[1] for p in pts), max(p[1] for p in pts)])
                u, w = (x - xs[0]) / (xs[1] - xs[0]), (y - ys[0]) / (ys[1] - ys[0])
                sw, se, ne, nw = v if len(v) == 4 else (v[0], v[1], v[1], v[0])
                v = (sw * (1 - u) + se * u) * (1 - w) + (nw * (1 - u) + ne * u) * w
            z = v
    return z


def _terrain(cut, floor):
    """The space under the broken surface, as a closed block."""
    x0, y0, x1, y1 = cut["rect"]
    step, rough, seed = cut.get("step", 1.0), cut.get("rough", 0.2), cut.get("seed", 1)
    nx, ny = max(2, round((x1 - x0) / step)), max(2, round((y1 - y0) / step))
    s, grid = Shape(), []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
            if 0 < i < nx and 0 < j < ny:
                x += (_rand(i, j, seed) - 0.5) * 0.5 * step
                y += (_rand(i, j, seed + 7) - 0.5) * 0.5 * step
            grid.append((x, y, max(floor + 0.5, _zone_z(cut, x, y) - cut.get("drop", 0) + (_rand(i, j, seed + 3) - 0.5) * 2 * rough)))
    count = len(grid)
    s.verts = grid + [(x, y, floor) for x, y, _ in grid]

    def at(i, j, low=0):
        return low * count + j * (nx + 1) + i
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)
            s.faces += [(a, b, c), (a, c, d)] if (i + j) % 2 else [(a, b, d), (b, c, d)]
            s.faces.append((a + count, d + count, c + count, b + count))
    for i in range(nx):
        s.faces += [(at(i, 0, 1), at(i + 1, 0, 1), at(i + 1, 0), at(i, 0)), (at(i + 1, ny, 1), at(i, ny, 1), at(i, ny), at(i + 1, ny))]
    for j in range(ny):
        s.faces += [(at(0, j + 1, 1), at(0, j, 1), at(0, j), at(0, j + 1)), (at(nx, j, 1), at(nx, j + 1, 1), at(nx, j + 1), at(nx, j))]
    s.mats = ["core"] * len(s.faces)
    return s


def _object(verts, faces, mats, names):
    import bmesh
    mesh = bpy.data.meshes.new("tmay_tmp")
    mesh.from_pydata(verts, [], faces)
    for name in names:
        mesh.materials.append(bpy.data.materials.get("tmay_" + name) or bpy.data.materials.new("tmay_" + name))
    for poly, m in zip(mesh.polygons, mats):
        poly.material_index = names.index(m)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("tmay_tmp", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _drop(obj):
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def _bool(obj, other, how):
    m = obj.modifiers.new("b", "BOOLEAN")
    m.object, m.operation, m.solver = other, how, "EXACT"
    try:
        m.material_mode = "INDEX"
    except (AttributeError, TypeError):
        pass


def _parts(s):
    """The separate closed pieces of a Shape: lists of face numbers."""
    up = list(range(len(s.verts)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for f in s.faces:
        a = root(f[0])
        for v in f[1:]:
            up[root(v)] = a
    found = {}
    for k, f in enumerate(s.faces):
        found.setdefault(root(f[0]), []).append(k)
    return list(found.values())


def _inside(s, inner, cut, core, clear=0.01):
    """Take the inner bodies out of everything drawn in `s`, then break it off at the cut. Works piece by piece."""
    if not inner and not cut:
        return
    import bmesh
    out, tools = Shape(), []
    names = sorted(set(s.mats) | {core, "core"})
    floor = min(v[2] for v in s.verts) - 2
    for b in inner or []:
        t = Shape()
        _loft(t, _body_rings(b, clear), core)
        for st in _all_stairs(b):
            _stairs(t, st, core, core, clear)
        for faces in _parts(t):
            used = sorted({v for k in faces for v in t.faces[k]})
            at = {v: i for i, v in enumerate(used)}
            pts = [t.verts[v] for v in used]
            tools.append((_object(pts, [tuple(at[v] for v in t.faces[k]) for k in faces], [core] * len(faces), names), pts))
    ground = None
    if cut:
        t = _terrain(cut, floor)
        ground = _object(t.verts, t.faces, [core] * len(t.faces), names)
        low = min(z for _, _, z in t.verts[:len(t.verts) // 2])
        high = max(z for _, _, z in t.verts[:len(t.verts) // 2])
    for faces in _parts(s):
        used = sorted({v for k in faces for v in s.faces[k]})
        at = {v: i for i, v in enumerate(used)}
        pts = [s.verts[v] for v in used]
        box = [(min(p[i] for p in pts), max(p[i] for p in pts)) for i in range(3)]
        if cut and box[2][0] >= high:
            continue
        near = [o for o, q in tools if all(min(p[i] for p in q) < box[i][1] and max(p[i] for p in q) > box[i][0] for i in range(3))]
        below = not cut or box[2][1] <= low
        if below and not near:
            base = len(out.verts)
            out.verts += pts
            for k in faces:
                out.faces.append(tuple(base + at[v] for v in s.faces[k]))
                out.mats.append(s.mats[k])
                if k in s.wraps:
                    out.wraps[len(out.faces) - 1] = {base + at[v]: uv for v, uv in s.wraps[k].items()}
            continue
        obj = _object(pts, [tuple(at[v] for v in s.faces[k]) for k in faces], [s.mats[k] for k in faces], names)
        for o in near:
            _bool(obj, o, "DIFFERENCE")
        if not below:
            _bool(obj, ground, "INTERSECT")
        bpy.context.view_layer.update()
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        bm = bmesh.new()
        bm.from_mesh(ev.to_mesh())
        ev.to_mesh_clear()
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), verts=bm.verts, edges=bm.edges, delimit={"MATERIAL"})
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        crumbs, seen = [], set()  # chips smaller than a stride are not drawn
        for v in bm.verts:
            if v in seen:
                continue
            seen.add(v)
            group, i = [v], 0
            while i < len(group):
                for e in group[i].link_edges:
                    w = e.other_vert(group[i])
                    if w not in seen:
                        seen.add(w)
                        group.append(w)
                i += 1
            size = [max(w.co[k] for w in group) - min(w.co[k] for w in group) for k in range(3)]
            if sorted(size)[1] < 0.9 and max(box[k][1] - box[k][0] for k in range(3)) > 3:
                crumbs += group
        if crumbs:
            bmesh.ops.delete(bm, geom=crumbs, context="VERTS")
        bm.verts.index_update()
        base = len(out.verts)
        out.verts += [tuple(v.co) for v in bm.verts]
        for f in bm.faces:
            if f.calc_area() < 1e-5:
                continue
            out.faces.append(tuple(base + v.index for v in f.verts))
            out.mats.append(names[f.material_index])
        bm.free()
        _drop(obj)
    for o, _ in tools:
        _drop(o)
    if ground:
        _drop(ground)
    s.verts, s.faces, s.mats, s.wraps = out.verts, out.faces, out.mats, out.wraps


def _band_mats(b, color, top):
    """One material per band of _body_rings: walls, then the walks and the top in their own tone."""
    mats = ["wall"] if b.get("foot", 0.5) > 0 else []
    for t in b["tiers"]:
        mats += ["wall", top or "wall"]
    return mats


@_g()
def tmay_body(s, body, inner=None, cut=None, core="+#7d7266", floor_color=None):
    """The sloping tiers of one building stage, whole or broken off at `cut`, with the older stages `inner` left out."""
    _loft(s, _body_rings(body), _band_mats(body, None, floor_color))
    _inside(s, inner, cut, core)


@_g()
def tmay_stairs(s, body, part="flights", inner=None, cut=None, core="+#7d7266", edge=None):
    """The steps ("flights") or the balustrades ("rails") of a stage. `edge` is a tone for a band along the balustrades' top end."""
    for st in _all_stairs(body):
        _stairs(s, st, "wall", "wall", flights=part == "flights", rails=part == "rails")
        if part == "rails" and edge:
            line = _rail_line(st)
            (xk, zk), (xt, zt) = line[2], line[3]
            for y0, y1 in st.get("rails", []):  # a projecting band where the slope steepens
                k = st["rail"].get("knot", 0.6)
                s.prism([(xk - 0.18, zk - k / 2), (xk - 0.18, zk + k / 2), (xk + 0.6, zk + k / 2), (xk + 0.6, zk - k / 2)], y0 + 0.02, y1 - 0.02, edge)
    _inside(s, inner, cut, core)


@_g()
def tmay_core(s, body, at, inner=None, cut=None, thickness=0.02):
    """Thin upright sheets of the rubble fill inside a stage, at the given y places: what the cutaway shows between the skins."""
    b = {**body, "base": _in(body["base"], 0.05), "foot": 0}
    b["tiers"] = [dict(t) for t in body["tiers"]]
    rings = [[(x, y, z - 0.05 if k else z) for x, y, z in r] for k, r in enumerate(_body_rings(b))]
    for y in at:
        line = []
        for (x0, y0, z), _, (x1, y1, _z), _ in rings:
            if y0 < y < y1:
                line.append((x0, x1, z))
        if len(line) > 1:
            s.prism([(a, z) for a, _, z in line] + [(c, z) for _, c, z in line[::-1]], y, y + thickness, "wall")
    _inside(s, inner, cut, "wall", 0.035)


# ---- shrines

def _crest(s, kind, x, y, z, w, h, facing, mat, t=0.16):
    """One piece of a roof comb, standing on (x, y, z), `w` wide and `h` high, seen from `facing` ("W", "S", "E", "N")."""
    if kind == "shell":  # a cut spiral shell: a round body narrowing to a tip
        line = [(-0.5, 0), (0.5, 0), (0.42, 0.35), (0.5, 0.62), (0.22, 0.95), (-0.12, 1), (-0.45, 0.75), (-0.2, 0.5), (-0.42, 0.28)]
    elif kind == "butterfly":  # stepped wings
        line = [(-0.18, 0), (0.18, 0), (0.18, 0.2), (0.5, 0.32), (0.5, 0.62), (0.3, 0.68), (0.42, 1), (0.12, 0.8), (-0.12, 0.8), (-0.42, 1), (-0.3, 0.68), (-0.5, 0.62), (-0.5, 0.32), (-0.18, 0.2)]
    else:  # a stepped merlon
        line = [(-0.5, 0), (0.5, 0), (0.5, 0.45), (0.25, 0.45), (0.25, 1), (-0.25, 1), (-0.25, 0.45), (-0.5, 0.45)]
    pts = [(u * w, v * h) for u, v in line]
    if facing in "WE":
        s.solid([(x - t / 2, y + u, z + v) for u, v in pts], [(x + t / 2, y + u, z + v) for u, v in pts], mat)
    else:
        s.solid([(x + u, y - t / 2, z + v) for u, v in pts], [(x + u, y + t / 2, z + v) for u, v in pts], mat)


def _roof(s, rect, top, roof):
    """The tall roof of a shrine from the wall top up: eave, sloping block, moldings, painted fields, studs, roof comb."""
    x0, y0, x1, y1 = rect
    o, h = roof.get("over", 0.15), roof["height"]
    lean = _four(roof.get("lean", 0.4))
    s.box(x0 - o - 0.1, y0 - o - 0.1, top + 0.005, x1 + o + 0.1, y1 + o + 0.1, top + 0.3, roof.get("eave", "wall"))
    rect0 = [x0 - o, y0 - o, x1 + o, y1 + o]
    z0, z1 = top + 0.3, top + 0.3 + h
    _loft(s, [_ring(rect0, z0 - 0.05), _ring(rect0, z0), _ring(_in(rect0, lean), z1)], "wall")

    def at(f):
        return _in(rect0, [v * f for v in lean]), z0 + h * f
    for a, b, tone in roof.get("bands", []):  # painted bands right round, a little proud
        (r0, za), (r1, zb) = at(a), at(b)
        _loft(s, [_ring(_in(r0, -0.03), za), _ring(_in(r1, -0.03), zb)], tone)
    for f, out, high in roof.get("moldings", []):  # projecting courses
        r, zz = at(f)
        s.box(r[0] - out, r[1] - out, zz, r[2] + out, r[3] + out, zz + high, roof.get("eave", "wall"))
    for p in roof.get("patches", []):  # {from, to, spans: [[a, b], ...], color, sides}: painted fields and bars on the slopes
        (r0, za), (r1, zb) = at(p["from"]), at(p["to"])
        d, e = p.get("proud", 0.03), -0.05
        for side in p.get("sides", "WSNE"):
            for a, b in p["spans"]:
                ring = []
                for r, zz in ((r0, za), (r1, zb)):
                    for o2 in ((d, e) if zz == za else (e, d)):
                        for m in ((a, b) if o2 == d else (b, a)):
                            ya, xa = r[1] + (r[3] - r[1]) * m, r[0] + (r[2] - r[0]) * m
                            ring.append({"W": (r[0] - o2, ya, zz), "E": (r[2] + o2, ya, zz), "S": (xa, r[1] - o2, zz), "N": (xa, r[3] + o2, zz)}[side])
                lo, hi = ring[:4], ring[4:]
                s.solid(lo, [hi[2], hi[3], hi[0], hi[1]], p["color"])
    st = roof.get("studs")
    if st:
        for j in range(st["rows"]):
            f = st["from"] + (st["to"] - st["from"]) * (j + 0.5) / st["rows"]
            r, zz = at(f)
            for i in range(st["count"]):
                y = r[1] + (r[3] - r[1]) * (0.13 + 0.74 * i / max(1, st["count"] - 1))
                q = st["size"] / 2
                ring = [(math.cos(math.pi * (k + 0.5) / 4) * q, math.sin(math.pi * (k + 0.5) / 4) * q) for k in range(8)]
                s.solid([(r[0] + 0.06, y + u, zz + v) for u, v in ring], [(r[0] - 0.1, y + u * 0.9, zz + v * 0.9) for u, v in ring], st["color"])
    cr = roof.get("crest")
    r, zt = at(1)
    s.box(r[0] - 0.1, r[1] - 0.1, zt - 0.01, r[2] + 0.1, r[3] + 0.1, zt + 0.18, roof.get("eave", "wall"))
    if cr:
        for f, n, a, b in (("W", cr["count"], r[1], r[3]), ("E", cr["count"], r[1], r[3]),
                           ("S", cr.get("side_count", 0), r[0], r[2]), ("N", cr.get("side_count", 0), r[0], r[2])):
            for i in range(n):
                m = a + (b - a) * (i + 0.5) / n
                x, y = {"W": (r[0] + 0.05, m), "E": (r[2] - 0.05, m), "S": (m, r[1] + 0.05), "N": (m, r[3] - 0.05)}[f]
                _crest(s, cr["kind"], x, y, zt + 0.17, cr["w"], cr["h"], f, cr["color"])


@_g()
def tmay_shrine(s, rect, z, wall, thickness, door, posts=None, partition=None, bench=None, roof=None, stripes=None, cut=None,
                core="+#7d7266", inside=None, plinth=None, batter=None):
    """A temple on the platform: four walls with a wide door on the west, an optional inner wall, bench and tall roof.

    door [y0, y1, height]; posts {at: [y], size, color}; partition {x, thickness, door}; bench {depth, height, color};
    roof {height, lean, over, bands: [[from, to, tone]], studs: {rows, count, size, color, from, to}, crest: {kind, w, h,
    count, side_count, color}, moldings: [[at, out, high]], patches: [{from, to, spans, color, sides}]}; stripes {count, color, to, solid} paints upright bars, or one band, on the front wall up to height `to`.
    """
    x0, y0, x1, y1 = rect
    t, top, sk = thickness, z + wall, 0.02
    if plinth:
        s.box(x0 - 0.12, y0 - 0.12, z - sk, x1 + 0.12, y1 + 0.12, z + plinth, "wall")
    s.box(x1 - t, y0, z - sk, x1, y1, top, "wall")
    s.box(x0, y0, z - sk, x1 - t, y0 + t, top, "wall")
    s.box(x0, y1 - t, z - sk, x1 - t, y1, top, "wall")
    d0, d1, dh = door
    s.box(x0, y0 + t, z - sk, x0 + t, d0, top, "wall")
    s.box(x0, d1, z - sk, x0 + t, y1 - t, top, "wall")
    if wall > dh + 0.02:
        s.box(x0, d0, z + dh, x0 + t, d1, top, "wall")
        s.box(x0 - 0.07, d0 - 0.25, z + dh - 0.18, x0 + t - 0.03, d1 + 0.25, z + dh + 0.02, "wood")
    for y in (posts or {}).get("at", []):
        size = posts["size"]
        px, py = (v / 2 for v in (size if isinstance(size, list) else [size, size]))
        low, stop, xm = z - sk, z + min(posts.get("height", 99), min(wall, dh) - 0.18), x0 + t / 2 + posts.get("back", 0)
        for upto, tone in posts.get("bands", []) + [[99, posts.get("color", "wall")]]:  # painted bands, from the foot up
            high = min(stop, z + upto)
            if high - low > 0.01:
                s.box(xm - px, y - py, low, xm + px, y + py, high, tone)
            low = high
        bars = posts.get("bars")  # upright bars round the foot: {to, color, n: [on the fronts, on the sides]}
        if bars:
            z1, (nf, ns) = min(stop, z + bars["to"]) - 0.01, bars["n"]
            for i in range(nf):
                m = y - py + 2 * py * (i + 0.5) / nf
                s.box(xm - px - 0.008, m - py / nf / 2, z + 0.01, xm + px + 0.008, m + py / nf / 2, z1, bars["color"])
            for i in range(ns):
                m = xm - px + 2 * px * (i + 0.5) / ns
                s.box(m - px / ns / 2, y - py - 0.008, z + 0.01, m + px / ns / 2, y + py + 0.008, z1, bars["color"])
    if partition:
        px, pt, (q0, q1, qh) = partition["x"], partition["thickness"], partition["door"]
        s.box(px, y0 + t, z - sk, px + pt, q0, top, "wall")
        s.box(px, q1, z - sk, px + pt, y1 - t, top, "wall")
        if wall > qh:
            s.box(px, q0, z + qh, px + pt, q1, top, "wall")
    if bench:
        b0, b1 = bench.get("span", [y0 + t, y1 - t])
        s.box(x1 - t - bench["depth"], b0, z - sk, x1 - t, b1, z + bench["height"], bench.get("color", "wall"))
        if bench.get("pedestal"):  # a block for the statue, before the bench
            a, b, h = bench["pedestal"]
            m, back = (b0 + b1) / 2, x1 - t - bench["depth"] - 0.01
            s.box(back - a, m - b / 2, z - sk, back, m + b / 2, z + h, bench.get("color", "wall"))
    if inside:  # colored lower wall inside, standing a little proud
        c, h = inside["color"], inside["height"]
        s.box(x1 - t - 0.012, y0 + t + 0.02, z + (bench["height"] if bench else 0) + 0.005, x1 - t + 0.01, y1 - t - 0.02, z + h, c)
        for a, b in ((y0 + t - 0.01, y0 + t + 0.012), (y1 - t - 0.012, y1 - t + 0.01)):
            s.box(x0 + t + 0.02, a, z + 0.005, x1 - t - 0.02, b, z + h, c)
    if batter:  # the foot of the walls slopes out: {out, height}
        o, h = batter["out"], z + batter["height"]
        for a, b in ((y0, 1), (y1, -1)):
            r0, r1 = [x0 - o, *sorted((a - b * o, a + b * 0.03)), x1 + o], [x0, *sorted((a, a + b * 0.03)), x1]
            _loft(s, [_ring([r0[0], r0[1], r0[3], r0[2]], z - sk), _ring([r1[0], r1[1], r1[3], r1[2]], h)], "wall")
        _loft(s, [_ring([x1 - 0.03, y0 + 0.03, x1 + o, y1 - 0.03], z - sk), _ring([x1 - 0.03, y0 + 0.03, x1, y1 - 0.03], h)], "wall")
        for a, b in ((y0 + 0.03, d0), (d1, y1 - 0.03)):
            _loft(s, [_ring([x0 - o, a, x0 + 0.03, b], z - sk), _ring([x0, a, x0 + 0.03, b], h)], "wall")
    if stripes and stripes.get("solid"):  # one painted band along the foot of the front
        for a, b in ((y0, d0), (d1, y1)):
            s.box(x0 - 0.02, a + 0.02, z + 0.02, x0 + 0.05, b - 0.02, z + stripes["to"], stripes["color"])
    elif stripes:
        w = 0.5
        for a, b in ((y0, d0), (d1, y1)):
            k = max(1, round((b - a) / (2 * w)))
            for i in range(k):
                m = a + (b - a) * (i + 0.5) / k
                s.box(x0 - 0.02, m - w / 2, z + 0.02, x0 + 0.05, m + w / 2, z + stripes.get("to", wall), stripes["color"])
    if roof:
        _roof(s, rect, top, roof)
    _inside(s, None, cut, core)


@_g()
def tmay_shrine_roof(s, rect, z, roof):
    """The roof of a shrine as its own part, standing on walls that end at z: for a roof that went before its walls."""
    _roof(s, rect, z, roof)


@_g()
def tmay_hut(s, rect, z, wall, thickness=0.15, door=1.0, rise=2.0, over=0.4, thatch="roof"):
    """A small hut of poles and mud with a steep hipped thatch roof and a door on the west."""
    x0, y0, x1, y1 = rect
    t, m, top = thickness, (y0 + y1) / 2, z + wall
    s.box(x1 - t, y0, z - 0.02, x1, y1, top, "wall")
    for a, b in ((y0, y0 + t), (y1 - t, y1)):
        s.box(x0, a, z - 0.02, x1 - t, b, top, "wall")
    s.box(x0, y0 + t, z - 0.02, x0 + t, m - door / 2, top, "wall")
    s.box(x0, m + door / 2, z - 0.02, x0 + t, y1 - t, top, "wall")
    s.box(x0, m - door / 2, top - 0.25, x0 + t, m + door / 2, top, "wood")
    a = _in(rect, -over)
    ridge = [(x0 + x1) / 2 - 0.05, (y0 + y1) / 2 - (y1 - y0) * 0.22, (x0 + x1) / 2 + 0.05, (y0 + y1) / 2 + (y1 - y0) * 0.22]
    _loft(s, [_ring(a, top - 0.25), _ring(_in(a, 0.02), top - 0.05), _ring(ridge, top + rise)], thatch)


@_g()
def tmay_hall(s, rect, z, height, side="W", opening=None, piers=2, pier=0.7, thickness=0.6, roof=0.5, merlons=None, steps=None, bench=None,
              rooms=None, roofed=True, color=None, cut=None, core="+#7d7266"):
    """A flat-roofed room or hall: walls, a wide opening on one side with square piers in it, benches, inner walls, merlons on the roof edge.

    `opening` [from, to] along the open side; merlons {w, h, step}; steps [count, tread, rise] before the opening;
    bench {depth, height} along the back wall; rooms: the places of cross walls along the long side.
    """
    x0, y0, x1, y1 = rect
    t, top = thickness, z + height
    along = side in "WE"
    a0, a1 = (y0, y1) if along else (x0, x1)
    o0, o1 = opening or [a0 + (a1 - a0) * 0.2, a1 - (a1 - a0) * 0.2]

    def slab(p0, p1, q0, q1, z0, z1, mat="wall"):
        """p runs along the open side, q in from it"""
        qa, qb = sorted({"W": (x0 + q0, x0 + q1), "E": (x1 - q0, x1 - q1), "S": (y0 + q0, y0 + q1), "N": (y1 - q0, y1 - q1)}[side])
        s.box(*((qa, p0, z0, qb, p1, z1) if along else (p0, qa, z0, p1, qb, z1)), mat)
    deep = (x1 - x0) if along else (y1 - y0)
    slab(a0, o0, 0, t, z - 0.02, top)
    slab(o1, a1, 0, t, z - 0.02, top)
    if roofed:
        slab(o0, o1, 0, t, top - 0.5, top, color or "wood")
    slab(a0, a0 + t, t, deep - t, z - 0.02, top)
    slab(a1 - t, a1, t, deep - t, z - 0.02, top)
    slab(a0, a1, deep - t, deep, z - 0.02, top)
    for i in range(piers):
        m = o0 + (o1 - o0) * (i + 1) / (piers + 1)
        slab(m - pier / 2, m + pier / 2, 0.02, pier, z - 0.02, top - (0.51 if roofed else 0), color or "wall")
    for m in rooms or []:
        slab(m - 0.25, m + 0.25, deep * 0.45, deep - t, z - 0.02, top)
    if bench:
        slab(a0 + t, a1 - t, deep - t - bench["depth"], deep - t, z - 0.02, z + bench["height"], bench.get("color", "wall"))
    if roofed:
        s.box(x0 - 0.15, y0 - 0.15, top + 0.005, x1 + 0.15, y1 + 0.15, top + roof, "wall")
        if merlons:
            w, h = merlons["w"], merlons["h"]
            for f, m0, m1 in (("W", y0, y1), ("E", y0, y1), ("S", x0, x1), ("N", x0, x1)):
                n = max(2, round((m1 - m0) / merlons["step"]))
                for i in range(n):
                    m = m0 + (m1 - m0) * (i + 0.5) / n
                    x, y = {"W": (x0, m), "E": (x1, m), "S": (m, y0), "N": (m, y1)}[f]
                    _crest(s, "step", x, y, top + roof - 0.01, w, h, f, "wall")
    if steps:
        n, tread, rise = steps
        for i in range(n):
            slab(o0 + 0.03 * i, o1 - 0.03 * i, -tread * (n - i), -tread * (n - i - 1), z - rise * n - 0.02, z - rise * (n - i - 1) - 0.03 * (i == n - 1))
    _inside(s, None, cut, core)


# ---- sculpture: plain stand-ins, drawn facing +x at size 1, then scaled, turned and placed

class _Fig:
    def __init__(self, s, color):
        self.s, self.c = s, color

    def box(self, x0, y0, z0, x1, y1, z1, mat=None):
        self.s.box(x0, y0, z0, x1, y1, z1, mat or self.c)

    def limb(self, sections, mat=None, n=8):
        """A rounded body along a line: sections of (x, y, z, half width, half height), rings standing across the way it runs."""
        rings = []
        for k, (x, y, z, w, h) in enumerate(sections):
            a, b = sections[max(0, k - 1)], sections[min(len(sections) - 1, k + 1)]
            d = [b[i] - a[i] for i in range(3)]
            m = math.sqrt(sum(v * v for v in d)) or 1
            d = [v / m for v in d]
            side = (-d[1], d[0], 0) if math.hypot(d[0], d[1]) > 0.05 else (0, 1, 0)
            q = math.hypot(*side[:2])
            side = (side[0] / q, side[1] / q, 0)
            up = (d[1] * side[2] - d[2] * side[1], d[2] * side[0] - d[0] * side[2], d[0] * side[1] - d[1] * side[0])
            rings.append([tuple((x, y, z)[i] + w * math.cos(t) * side[i] + h * math.sin(t) * up[i] for i in range(3))
                          for t in (2 * math.pi * (j + 0.5) / n for j in range(n))])
        first = len(self.s.faces)
        _loft(self.s, rings, mat or self.c)
        for f in range(first + 1, len(self.s.faces) - 1):
            self.s.wraps[f] = {}

    def ball(self, x, y, z, a, b, c, mat=None, n=8):
        self.limb([(x + a * u, y, z, b * v, c * v) for u, v in ((-1, .3), (-.75, .7), (-.2, 1), (.35, .93), (.8, .6), (1, .25))], mat, n)


def _brazier(f, tone):
    f.s.lathe(0, 0, [(0.36, 0), (0.36, 0.06), (0.3, 0.12), (0.23, 0.42), (0.23, 0.5), (0.33, 0.78), (0.4, 0.86), (0.4, 1.0), (0.33, 1.0), (0.3, 0.9), (0.0, 0.88)], f.c, sides=14)
    f.box(0.18, -0.24, 0.42, 0.33, 0.24, 0.54)  # the knotted bow
    f.box(0.18, -0.07, 0.3, 0.36, 0.07, 0.6)
    f.box(0.16, -0.2, 0.16, 0.32, -0.08, 0.42)
    f.box(0.16, 0.08, 0.16, 0.32, 0.2, 0.42)


def _serpent_head(f, tone):
    """A broad block lying on the ground: square snout, rounded top with three ridges, an open mouth. Two colors: north half, south half (facing west)."""
    a, b = f.c if isinstance(f.c, list) else (f.c, f.c)

    def side(k, dx):
        top = [(-0.55, 0.5), (-0.38, 0.65), (0.05, 0.7), (0.36, 0.64), (0.55 - dx, 0.46)]
        return ([(-0.55, 0)] + [(x, z * k) for x, z in top] + [(0.55 - dx, 0.29), (0.12, 0.27), (0.12, 0.19), (0.52 - dx, 0.17), (0.52 - dx, 0)])[::-1]
    f.s.prism(side(1, 0), -0.36, -0.003, a)
    f.s.prism(side(1, 0), 0.003, 0.36, b)
    f.s.prism(side(0.86, 0.06), -0.5, -0.363, a)
    f.s.prism(side(0.86, 0.06), 0.363, 0.5, b)
    f.box(0.1, -0.44, 0.13, 0.2, 0.44, 0.33, tone or "+#4a423c")  # the inside of the mouth
    for y in (-0.2, 0.0, 0.2):
        f.s.prism([(-0.3, 0.6), (-0.3, 0.7), (0.05, 0.75), (0.33, 0.69), (0.33, 0.6)][::-1], y - 0.045, y + 0.045, tone if tone and y == 0 else a if y < 0.1 else b)
    for y, c in ((-0.5, a), (0.5, b)):
        f.box(0.0, y - 0.03, 0.36, 0.2, y + 0.03, 0.5, tone or c)


def _chacmool(f, tone):
    """A figure lying on its back, knees up, a bowl on the belly, the head turned toward +x."""
    tone, ends = tone if isinstance(tone, list) else [tone, None]  # headdress and bowl; hands and feet
    f.box(-0.24, -0.6, 0, 0.24, 0.6, 0.07)
    f.limb([(0, -0.3, 0.2, 0.17, 0.12), (0, -0.05, 0.2, 0.17, 0.12), (0, 0.2, 0.3, 0.2, 0.13), (0, 0.38, 0.45, 0.17, 0.1)])
    f.ball(0.03, 0.42, 0.62, 0.13, 0.11, 0.14)
    f.box(-0.08, 0.3, 0.68, 0.08, 0.54, 0.8, tone)
    for x in (-0.12, 0.12):
        f.limb([(x, -0.25, 0.2, 0.07, 0.07), (x, -0.42, 0.46, 0.07, 0.07)], n=6)
        f.limb([(x, -0.42, 0.46, 0.065, 0.065), (x, -0.5, 0.1, 0.055, 0.055)], n=6)
        f.box(x - 0.06, -0.59, 0.06, x + 0.06, -0.43, 0.15, ends)
        f.ball(x * 0.8, -0.0, 0.32, 0.06, 0.05, 0.05, ends, 6)
        f.limb([(x * 1.55, 0.34, 0.42, 0.05, 0.05), (x * 1.75, 0.24, 0.12, 0.05, 0.05)], n=6)
        f.limb([(x * 1.75, 0.24, 0.14, 0.045, 0.045), (x * 0.7, 0.0, 0.32, 0.04, 0.04)], n=6)
    f.s.tube(0, -0.02, 0.3, 0.4, 0.15, tone or f.c, 12)


def _bearer(f, tone):
    """A standing or leaning figure with one fist held out for a staff."""
    f.limb([(0, -0.07, 0.0, 0.06, 0.08), (0, -0.07, 0.42, 0.075, 0.08)], n=6)
    f.limb([(0, 0.07, 0.0, 0.06, 0.08), (0, 0.07, 0.42, 0.075, 0.08)], n=6)
    f.limb([(0, 0, 0.36, 0.15, 0.1), (0, 0, 0.55, 0.13, 0.09), (0, 0, 0.75, 0.18, 0.1), (0, 0, 0.8, 0.1, 0.07)], tone)
    f.ball(0.01, 0, 0.9, 0.1, 0.09, 0.1)
    for y in (-1, 1):
        f.limb([(0, y * 0.18, 0.74, 0.045, 0.045), (0.03, y * 0.2, 0.54, 0.04, 0.04)], n=6)
        f.limb([(0.03, y * 0.2, 0.55, 0.04, 0.04), (0.2, y * 0.12, 0.58, 0.04, 0.04)], n=6)


def _frog(f, tone):
    f.ball(-0.1, 0, 0.28, 0.4, 0.3, 0.24)
    f.ball(0.3, 0, 0.36, 0.26, 0.25, 0.18)
    for y in (-1, 1):
        f.ball(0.3, y * 0.16, 0.54, 0.09, 0.07, 0.07, tone or f.c, 6)
        f.limb([(-0.25, y * 0.28, 0.22, 0.09, 0.09), (-0.02, y * 0.4, 0.08, 0.07, 0.07)], n=6)
        f.limb([(0.18, y * 0.24, 0.24, 0.06, 0.06), (0.3, y * 0.32, 0.05, 0.06, 0.05)], n=6)


def _stone(f, tone):
    """The upright stone of sacrifice: a narrow block with a low rounded top."""
    f.s.solid([(-0.18, -0.24, 0), (0.18, -0.24, 0), (0.18, 0.24, 0), (-0.18, 0.24, 0)], [(-0.12, -0.2, 1), (0.12, -0.2, 1), (0.12, 0.2, 1), (-0.12, 0.2, 1)], f.c)


_KINDS = {"brazier": _brazier, "serpent-head": _serpent_head, "chacmool": _chacmool, "bearer": _bearer, "frog": _frog, "stone": _stone}


@_g()
def tmay_figures(s, items):
    """Simple stand-ins for carved pieces: {kind, at: [x, y, z], size, turn, lean, color, tone}. Kinds: brazier, serpent-head, chacmool, bearer, frog, stone.

    `turn` is the way it faces in degrees from east (180 = west); `lean` tips it back; `size` is its height or length in meters.
    """
    for it in items:
        start = len(s.verts)
        _KINDS[it["kind"]](_Fig(s, it.get("color", "wall")), it.get("tone"))
        a, l, k = math.radians(it.get("turn", 180)), math.radians(it.get("lean", 0)), it["size"]
        ca, sa, cl, sl = math.cos(a), math.sin(a), math.cos(l), math.sin(l)
        x0, y0, z0 = it["at"]
        for i in range(start, len(s.verts)):
            x, y, z = (v * k for v in s.verts[i])
            x, z = x * cl - z * sl, x * sl + z * cl
            s.verts[i] = (x0 + x * ca - y * sa, y0 + x * sa + y * ca, z0 + z)


@_g()
def tmay_serpent(s, path, radius=0.22, wave=0.25, length=1.6, head=1.0, hump=0.0, color="wall", belly=None, sides=8, turn=None, flat=0.0):
    """A long snake lying along `path` [[x, y, z], ...], waving from side to side, with a head at the path's end. `hump` swells it upward once in each `length`, flat between."""
    pts, run = [], 0.0
    for (ax, ay, az), (bx, by, bz) in zip(path, path[1:]):
        m = math.dist((ax, ay), (bx, by))
        n = max(1, round(m / (length / 10)))
        for i in range(n):
            t = i / n
            w = wave * math.sin(2 * math.pi * (run + t * m) / length) if m else 0
            ux, uy = (bx - ax) / m, (by - ay) / m
            pts.append((ax + (bx - ax) * t - uy * w, ay + (by - ay) * t + ux * w, az + (bz - az) * t + radius * 0.9 + hump * max(0.0, math.sin(2 * math.pi * (run + t * m) / length - 0.6))))
        run += m
    x, y, z = path[-1]
    pts.append((x, y, z + radius * 0.9))
    f = _Fig(s, color)
    k = len(pts)
    base = min(p[2] for p in pts) - radius * 0.9  # the body rests on the ground everywhere: a hump is a swelling, not an arch
    line = []
    for i, (px, py, pz) in enumerate(pts):
        slim = min(1, 0.35 + 5 * i / k)
        half = (pz - base + radius * 0.9 * slim) / 2 if hump else radius * 0.9 * slim
        line.append((px, py, base + half if hump else pz, radius * slim, half))
    f.limb(line, n=sides)
    if head:
        a = turn if turn is not None else math.degrees(math.atan2(path[-1][1] - path[-2][1], path[-1][0] - path[-2][0]))
        start = len(s.verts)
        _serpent_head(_Fig(s, color), belly)
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        for i in range(start, len(s.verts)):
            u, v, w = (q * head for q in s.verts[i])
            s.verts[i] = (x + (u + head * .4) * c - v * d, y + (u + head * .4) * d + v * c, z + w)


@_g()
def tmay_disc(s, center, radius, thickness, turn=0, relief=0.06, ground=None, figure=None, trim=None, sides=48):
    """A great round stone lying flat, with a raised rim and a plain stand-in for the dismembered figure carved on it."""
    x0, y0, z0 = center
    s.tube(x0, y0, z0, z0 + thickness, radius, "wall", sides)
    z = z0 + thickness
    ring = [(radius * r * math.cos(2 * math.pi * i / sides), radius * r * math.sin(2 * math.pi * i / sides)) for r in (0.93, 0.995) for i in range(sides)]
    base = len(s.verts)  # the rim, a flat hoop
    for up in (-0.02, relief * 0.7):
        s.verts += [(x0 + x, y0 + y, z + up) for x, y in ring]
    n = sides
    for i in range(n):
        j = (i + 1) % n
        a, b, c, d = base + i, base + j, base + n + j, base + n + i
        q = 2 * n
        s.faces += [(a, d, c, b), (a + q, b + q, c + q, d + q), (a, b, b + q, a + q), (d, d + q, c + q, c)]
        s.mats += [trim or "wall"] * 4
    if ground:
        s.tube(x0, y0, z - 0.02, z + 0.006, radius * 0.92, ground, sides)
    f, start = _Fig(s, figure or "wall"), len(s.verts)
    h = relief

    def flat(pts, w0, w1, mat=None):
        f.limb([(x, y, h * 0.2, w0 + (w1 - w0) * i / (len(pts) - 1), h) for i, (x, y) in enumerate(pts)], mat, 6)
    flat([(-0.28, -0.02), (0.02, 0.02), (0.26, 0.06)], 0.2, 0.17)  # trunk
    flat([(0.36, 0.3), (0.5, 0.42), (0.6, 0.55)], 0.17, 0.13)  # head, set apart
    flat([(0.42, 0.62), (0.3, 0.75), (0.12, 0.78)], 0.07, 0.03, trim)  # feather crest
    flat([(0.24, -0.3), (0.5, -0.38), (0.68, -0.16)], 0.09, 0.06)  # arms and legs, each cut off
    flat([(0.02, 0.36), (-0.2, 0.52), (0.0, 0.66)], 0.09, 0.06)
    flat([(-0.36, 0.28), (-0.68, 0.36), (-0.74, 0.0)], 0.11, 0.07)
    flat([(-0.1, -0.36), (-0.3, -0.68), (0.06, -0.78)], 0.11, 0.07)
    for x, y in ((0.3, -0.2), (0.12, 0.26), (-0.34, 0.16), (-0.14, -0.22)):
        flat([(x - 0.05, y), (x + 0.05, y + 0.03)], 0.05, 0.05, trim)
    c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for i in range(start, len(s.verts)):
        x, y, w = s.verts[i]
        s.verts[i] = (x0 + radius * (x * c - y * d), y0 + radius * (x * d + y * c), z + w)


def _skull(s, p, along, out, w, h, mat, dark):
    """A small skull in relief on a wall: p is its middle on the wall face, `along` and `out` unit directions in plan."""
    def at(u, v, o):
        return (p[0] + along[0] * u * w + out[0] * o, p[1] + along[1] * u * w + out[1] * o, p[2] + v * h)
    ring = [(-0.32, -0.5), (0.32, -0.5), (0.46, 0.0), (0.4, 0.42), (-0.4, 0.42), (-0.46, 0.0)]
    s.solid([at(u, v, -0.02) for u, v in ring], [at(u * 0.72, v * 0.84, 0.3 * w) for u, v in ring], mat)
    for u in (-0.17, 0.17):
        s.solid([at(u - 0.1, 0.0, 0.2 * w), at(u + 0.1, 0.0, 0.2 * w), at(u, 0.24, 0.2 * w)], [at(u - 0.08, 0.02, 0.3 * w + 0.012), at(u + 0.08, 0.02, 0.3 * w + 0.012), at(u, 0.2, 0.3 * w + 0.012)], dark)


@_g()
def tmay_skulls(s, runs, size=0.28, color="wall", dark="#3a332d", skip=0.0):
    """Rows of stone skulls set in a wall: runs of {from: [x, y], to: [x, y], z0, z1, rows, count}, seen from the right of from -> to. `skip` leaves some out (a ruin)."""
    for k, r in enumerate(runs):
        (ax, ay), (bx, by) = r["from"], r["to"]
        m = math.dist((ax, ay), (bx, by))
        along = ((bx - ax) / m, (by - ay) / m)
        out = (along[1], -along[0])
        dz = (r["z1"] - r["z0"]) / r["rows"]
        w, h = min(size, 0.86 * m / r["count"]), min(size, 0.86 * dz)
        for j in range(r["rows"]):
            for i in range(r["count"]):
                if skip and _rand(i, j, k + 2) < skip:
                    continue
                t = (i + 0.5) / r["count"]
                _skull(s, (ax + (bx - ax) * t, ay + (by - ay) * t, r["z0"] + dz * (j + 0.5)), along, out, w, h, color, dark)


# ---- the site

@_g()
def tmay_blocks(s, items, cut=None, core="+#7d7266", inner=None):
    """Plain solids: {outline: [[x, y], ...] or rect, z0, z1, lean, color}. Floors, benches, retaining walls, low altars. A list for z1 gives each corner its own height; `inner` bodies are cut out."""
    for it in items:
        pts = it.get("outline") or [(x, y) for x, y, _ in _ring(it["rect"], 0)]
        z1 = it["z1"] if isinstance(it["z1"], list) else [it["z1"]] * len(pts)
        if it.get("lean"):
            top = [(x, y) for x, y, _ in _ring(_in(it["rect"], it["lean"]), 0)]
        else:
            top = pts
        s.solid([(x, y, it["z0"]) for x, y in pts], [(x, y, z) for (x, y), z in zip(top, z1)], it.get("color", "wall"))
    _inside(s, inner, cut, core)


@_g()
def tmay_pit_walls(s, outline, z0, z1, thickness=0.4, closed=True, color="wall", coping=None):
    """Retaining walls round the dug-out ground: they stand outside `outline` (counter-clockwise), from the pit floor z0 up to the street z1."""
    n = len(outline)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
    pts = outline if area > 0 else outline[::-1]

    def off(d):
        out = []
        for k in range(n):
            p, a, b = pts[k], pts[k - 1], pts[(k + 1) % n]
            n0 = (p[1] - a[1], a[0] - p[0])
            n1 = (b[1] - p[1], p[0] - b[0])
            l0, l1 = math.hypot(*n0), math.hypot(*n1)
            n0, n1 = (n0[0] / l0, n0[1] / l0), (n1[0] / l1, n1[1] / l1)
            f = d / max(0.3, 1 + n0[0] * n1[0] + n0[1] * n1[1])
            out.append((p[0] + (n0[0] + n1[0]) * f, p[1] + (n0[1] + n1[1]) * f))
        return out
    inner, outer = off(0), off(thickness)
    base = len(s.verts)
    for z in (z0, z1):
        for r in (inner, outer):
            s.verts += [(x, y, z) for x, y in r]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        a, b, c, d = base + i, base + j, base + n + j, base + n + i
        q = 2 * n
        s.faces += [(a, d, c, b), (a + q, b + q, c + q, d + q), (a, b, b + q, a + q), (d, d + q, c + q, c)]
        s.mats += [color] * 4


@_g("metal")
def tmay_walkway(s, paths, width=1.6, rail=1.05, post=3.0, deck="+#8d8a84", ground=None):
    """Raised visitor walkways: paths of {points: [[x, y, z], ...], down: z the legs reach}, a thin deck with posts and two rails a side."""
    for p in paths:
        pts, w = p["points"], p.get("width", width) / 2
        ends = []
        for k, (x, y, z) in enumerate(pts):
            a, b = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
            n = []
            for q, r in ((a, (x, y, z)), ((x, y, z), b)):
                m = math.dist(q[:2], r[:2])
                if m:
                    n.append((-(r[1] - q[1]) / m, (r[0] - q[0]) / m))
            f = 1 / max(0.4, (1 + n[0][0] * n[-1][0] + n[0][1] * n[-1][1]) / 2) ** 0.5
            sx, sy = sum(v[0] for v in n) / len(n), sum(v[1] for v in n) / len(n)
            m = math.hypot(sx, sy) or 1
            ends.append(((x + sx / m * f * w, y + sy / m * f * w, z), (x - sx / m * f * w, y - sy / m * f * w, z)))
        rings = [[(*l[:2], l[2] - 0.14), (*r[:2], r[2] - 0.14), r, l] for l, r in ends]
        _loft(s, rings, deck)
        for side in (0, 1):
            line = [e[side] for e in ends]
            for u, v in zip(line, line[1:]):
                m = math.dist(u, v)
                for h in (rail, rail * 0.5):
                    s.rod((u[0], u[1], u[2] + h), (v[0], v[1], v[2] + h), 0.025, "metal", 4)
                n = max(1, round(m / post))
                for i in range(n + 1):
                    x, y, z = (u[c] + (v[c] - u[c]) * i / n for c in range(3))
                    s.box(x - 0.025, y - 0.025, z - 0.1, x + 0.025, y + 0.025, z + rail, "metal")
                    if p.get("down") is not None and i % 2 == 0:
                        s.box(x - 0.05, y - 0.05, p["down"], x + 0.05, y + 0.05, z - 0.1, "metal")


@_g("roof")
def tmay_canopy(s, rect, z, rise=0.4, posts=(4, 2), down=0.0, thickness=0.08, post=0.12, ridge="x", beam=0.2):
    """A light protective roof on thin steel posts: two low slopes over `rect`, eaves at z, posts (along x, along y) down to `down`."""
    x0, y0, x1, y1 = rect
    if ridge == "x":
        m = (y0 + y1) / 2
        line = [(y0, z), (m, z + rise), (y1, z), (y1, z + thickness), (m, z + rise + thickness), (y0, z + thickness)]
        s.solid([(x0, y, h) for y, h in line], [(x1, y, h) for y, h in line], "roof")
    else:
        m = (x0 + x1) / 2
        line = [(x0, z), (m, z + rise), (x1, z), (x1, z + thickness), (m, z + rise + thickness), (x0, z + thickness)]
        s.solid([(x, y0, h) for x, h in line], [(x, y1, h) for x, h in line], "roof")
    nx, ny = posts
    for i in range(nx):
        x = x0 + 0.4 + (x1 - x0 - 0.8) * i / max(1, nx - 1)
        for j in range(ny):
            y = y0 + 0.4 + (y1 - y0 - 0.8) * j / max(1, ny - 1)
            f = (y - y0) / (y1 - y0) if ridge == "x" else (x - x0) / (x1 - x0)
            s.box(x - post / 2, y - post / 2, down, x + post / 2, y + post / 2, z + rise * (1 - abs(2 * f - 1)) + 0.02, "metal")
        if beam:
            s.box(x - 0.05, y0 + 0.1, z - beam, x + 0.05, y1 - 0.1, z - 0.01, "metal") if ridge == "x" else None


@_g()
def tmay_columns(s, items, sides=8):
    """Square piers or round columns: {at: [[x, y], ...], z0, z1, size, round, color}."""
    for it in items:
        h = it["size"] / 2
        for x, y in it["at"]:
            if it.get("round"):
                s.tube(x, y, it["z0"], it["z1"], h, it.get("color", "wall"), sides)
            else:
                s.box(x - h, y - h, it["z0"], x + h, y + h, it["z1"], it.get("color", "wall"))


@_g("roof")
def tmay_lean_roof(s, rect, z_west, z_east, posts=(5, 4), down=0.0, thickness=0.1, post=0.14):
    """A light roof with one slope, west to east, over a ruin: a thin sheet, steel beams under it and slim posts."""
    x0, y0, x1, y1 = rect

    def h(x):
        return z_west + (z_east - z_west) * (x - x0) / (x1 - x0)
    s.solid([(x, y, h(x)) for x, y, _ in _ring(rect, 0)], [(x, y, h(x) + thickness) for x, y, _ in _ring(rect, 0)], "roof")
    nx, ny = posts
    for j in range(ny):
        y = y0 + 0.5 + (y1 - y0 - 1) * j / max(1, ny - 1)
        beam = _ring([x0 + 0.2, y - 0.08, x1 - 0.2, y + 0.08], 0)
        s.solid([(a, b, h(a) - 0.35) for a, b, _ in beam], [(a, b, h(a) - 0.01) for a, b, _ in beam], "metal")
        for i in range(nx):
            x = x0 + 0.6 + (x1 - x0 - 1.2) * i / max(1, nx - 1)
            if j in (0, ny - 1) or i in (0, nx - 1):
                s.box(x - post / 2, y - post / 2, down, x + post / 2, y + post / 2, h(x) - 0.3, "metal")
