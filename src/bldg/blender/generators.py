"""Small parametric generators. One function per kind of part, meters, Z up, crude but connected.

Every generator draws from its own origin: the south-west corner of the part. `position` in
a component's file puts that corner in the building. Arguments without a default are required params;
the validator reads them from the signature, so there is no second list to keep in sync.

Directions are compass letters: `facing` is the way a wall looks, `attach` is the side of a porch
or stair that touches the building, `high` is the upper side of a shed roof.
"""
import inspect
import math

from ..surfaces import PIXELS, SURFACES, normals, pixels

try:
    import bpy
except ImportError:  # the validator imports this file without Blender
    bpy = None

GENERATORS = {}

# Greys only. Tone separates the parts; it is not a claim about paint colors.
MATERIALS = {
    "wall": (0.78, 0.77, 0.74), "trim": (0.92, 0.91, 0.88), "base": (0.40, 0.38, 0.36),
    "roof": (0.23, 0.23, 0.24), "metal": (0.50, 0.52, 0.53), "glass": (0.06, 0.07, 0.08),
    "door": (0.30, 0.28, 0.26), "deck": (0.55, 0.53, 0.50),
    "paving": (0.52, 0.51, 0.49), "plant": (0.30, 0.36, 0.28), "wood": (0.24, 0.21, 0.18), "dome": (0.70, 0.69, 0.66),
}


class Shape:
    """Collects vertices and faces, then becomes one Blender object."""

    def __init__(self):
        self.verts, self.faces, self.mats = [], [], []
        self.wraps = {}  # face number -> {vertex number: (along, up) in meters}, for round shapes, which are shaded smooth

    def solid(self, bottom, top, mat):
        """Close two matching rings of points into a solid."""
        n, start = len(bottom), len(self.verts)
        self.verts += [tuple(p) for p in bottom] + [tuple(p) for p in top]
        faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        self.faces += [tuple(start + i for i in f) for f in faces]
        self.mats += [mat] * len(faces)

    def box(self, x0, y0, z0, x1, y1, z1, mat):
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        self.solid([(x, y, z0) for x, y in ring], [(x, y, z1) for x, y in ring], mat)

    def slab(self, points, thickness, mat):
        """A sloped sheet: `points` is its underside."""
        self.solid(points, [(x, y, z + thickness) for x, y, z in points], mat)

    def tube(self, x, y, z0, z1, radius, mat, sides=12, top=None):
        top = radius if top is None else top
        ring = [(math.cos(a), math.sin(a)) for a in (2 * math.pi * i / sides for i in range(sides))]
        first, start, step = len(self.faces) + 2, len(self.verts), 2 * math.pi * max(radius, top) / sides
        for i in range(sides if sides > 8 else 0):
            j, u = (i + 1) % sides, (i + x * 7 + y * 3) * step  # no two columns start the pattern at the same place
            self.wraps[first + i] = {start + i: (u, z0), start + j: (u + step, z0), start + sides + j: (u + step, z1), start + sides + i: (u, z1)}
        self.solid([(x + radius * c, y + radius * s, z0) for c, s in ring],
                   [(x + top * c, y + top * s, z1) for c, s in ring], mat)

    def rod(self, p, q, radius, mat, sides=8, flat=False):
        """A round bar from point p to point q: ridge tiles, pipes, rails. `flat` keeps only the upper half (a ridge cap)."""
        axis = [b - a for a, b in zip(p, q)]
        length = math.sqrt(sum(c * c for c in axis)) or 1
        axis = [c / length for c in axis]
        helper = (0, 0, 1) if abs(axis[2]) < 0.9 else (1, 0, 0)
        side = [axis[1] * helper[2] - axis[2] * helper[1], axis[2] * helper[0] - axis[0] * helper[2], axis[0] * helper[1] - axis[1] * helper[0]]
        n = math.sqrt(sum(c * c for c in side))
        side = [c / n for c in side]
        up = [axis[1] * side[2] - axis[2] * side[1], axis[2] * side[0] - axis[0] * side[2], axis[0] * side[1] - axis[1] * side[0]]
        angles = [math.pi * i / sides for i in range(sides + 1)] if flat else [2 * math.pi * i / sides for i in range(sides)]
        ring = [[radius * (math.cos(a) * side[k] + math.sin(a) * up[k]) for k in range(3)] for a in angles]
        self.solid([tuple(p[k] + r[k] for k in range(3)) for r in ring], [tuple(q[k] + r[k] for k in range(3)) for r in ring], mat)

    def lathe(self, x, y, profile, mat, sides=16, z=0):
        """Spin an outline around a vertical axis at (x, y): `profile` is [(radius, height), ...] from the bottom up.

        Columns, balusters, finials, urns, globes, lamp bodies, bells. Shaded smooth where the outline curves.
        """
        start, first = len(self.verts), len(self.faces)
        for r, h in profile:
            self.verts += [(x + r * math.cos(2 * math.pi * i / sides), y + r * math.sin(2 * math.pi * i / sides), z + h) for i in range(sides)]
        length = 0
        for k in range(len(profile) - 1):
            (r0, h0), (r1, h1) = profile[k], profile[k + 1]
            seg = math.hypot(r1 - r0, h1 - h0)
            curved = _curved(profile, k)
            for i in range(sides):
                j = (i + 1) % sides
                a, b = start + k * sides + i, start + k * sides + j
                self.faces.append((a, b, b + sides, a + sides))
                self.mats.append(mat)
                if curved:
                    step = 2 * math.pi * max(r0, r1, 0.01) / sides
                    self.wraps[len(self.faces) - 1] = {a: (i * step, length), b: ((i + 1) * step, length), b + sides: ((i + 1) * step, length + seg), a + sides: (i * step, length + seg)}
            length += seg
        for k, flip in ((0, True), (len(profile) - 1, False)):  # close the ends that are not points
            if profile[k][0] > 1e-4:
                ring = tuple(start + k * sides + i for i in range(sides))
                self.faces.append(ring[::-1] if flip else ring)
                self.mats.append(mat)

    def sweep(self, profile, path, mat, closed=False, up=(0, 0, 1)):
        """Pull a closed 2D `profile` [(out, up), ...] along a 3D `path` of points: moldings, arch rings, rails, arms.

        `out` points away from the path's left side as seen from above when `up` is Z (for a path running east, out
        is south, so a molding on a south-facing wall is drawn with out > 0). For a path drawn in a wall's plane, give
        `up` as the wall's outward direction, (0, -1, 0) for a south-facing wall: then `out` points into the curve.
        Corners are mitered. `closed` joins the path's end to its start (a window frame), otherwise the ends are capped.
        """
        n, rings, start = len(profile), [], len(self.verts)
        count = len(path)
        for k in range(count):
            p = path[k]
            prev = path[k - 1] if (k or closed) else p
            nxt = path[(k + 1) % count] if (k < count - 1 or closed) else p
            t0, t1 = _unit(_sub(p, prev)) if prev is not p else None, _unit(_sub(nxt, p)) if nxt is not p else None
            t = _unit(_add(t0 or t1, t1 or t0))
            side = _unit(_cross(t, up))
            lift = _cross(side, t)
            miter = 1 / max(0.35, _dot(t, t1 or t0))  # keep the profile's width round a corner
            rings.append([tuple(p[i] + a * miter * side[i] + b * lift[i] for i in range(3)) for a, b in profile])
        for ring in rings:
            self.verts += ring
        segs = count if closed else count - 1
        for k in range(segs):
            a0, b0 = start + k * n, start + ((k + 1) % count) * n
            for i in range(n):
                j = (i + 1) % n
                self.faces.append((a0 + i, a0 + j, b0 + j, b0 + i))
                self.mats.append(mat)
                if _curved(profile + profile[:1], i):
                    self.wraps[len(self.faces) - 1] = {}
        if not closed:
            self.faces += [tuple(range(start + n - 1, start - 1, -1)), tuple(range(start + (count - 1) * n, start + count * n))]
            self.mats += [mat, mat]

    def prism(self, outline, y0, y1, mat):
        """Extrude a drawn outline [(x, z), ...] from y0 to y1: pediments, brackets, cut panels, letters, shields."""
        self.solid([(x, y0, z) for x, z in outline], [(x, y1, z) for x, z in outline], mat)

    def turn(self, side, width, depth, start=0):
        """Parts below are drawn with the building on their north side. Turn them to `side`."""
        moves = {"N": lambda x, y: (x, y), "S": lambda x, y: (width - x, depth - y),
                 "E": lambda x, y: (y, width - x), "W": lambda x, y: (depth - y, x)}
        self.verts[start:] = [(*moves[side](x, y), z) for x, y, z in self.verts[start:]]

    def sheet(self, front, back, mat, above=None, upper=None):
        """Close two matching grids of points (rows of equal length) into one curved, thick shell.

        Rows from number `above` on take the material `upper`.
        """
        rows, cols, start = len(front), len(front[0]), len(self.verts)
        self.verts += [tuple(p) for grid in (front, back) for row in grid for p in row]

        def at(side, i, j):
            return start + side * rows * cols + i * cols + j

        def quad(a, b):
            for side in (0, 1):
                yield at(side, *a), at(side, *b), at(side, b[0] + 1, b[1]), at(side, a[0] + 1, a[1])
        faces = [f for i in range(rows - 1) for j in range(cols - 1) for f in quad((i, j), (i, j + 1))]
        rim = [(0, j) for j in range(cols)] + [(i, cols - 1) for i in range(1, rows)]
        rim += [(rows - 1, j) for j in range(cols - 2, -1, -1)] + [(i, 0) for i in range(rows - 2, 0, -1)]
        faces += [(at(0, *a), at(0, *b), at(1, *b), at(1, *a)) for a, b in zip(rim, rim[1:] + rim[:1])]
        for n in range(2 * (rows - 1) * (cols - 1)):
            self.wraps[len(self.faces) + n] = {}
        self.faces += faces
        self.mats += [upper if above is not None and n // (2 * (cols - 1)) >= above and n < 2 * (rows - 1) * (cols - 1) else mat for n in range(len(faces))]

    def blender(self, obj, mat="wall", smooth=None):
        """Take any Blender object (built with bpy, bmesh, modifiers, curves, booleans...) into this part with `mat`.
        Its modifiers are applied, it is placed by its own transform, and the object itself is removed."""
        depsgraph = bpy.context.evaluated_depsgraph_get()
        if obj.name not in bpy.context.scene.collection.objects and not obj.users_collection:
            bpy.context.scene.collection.objects.link(obj)
            depsgraph.update()
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        m = obj.matrix_world
        base = len(self.verts)
        self.verts += [tuple(m @ v.co) for v in mesh.vertices]
        for poly in mesh.polygons:
            self.faces.append(tuple(base + i for i in poly.vertices))
            self.mats.append(mat)
            if (poly.use_smooth if smooth is None else smooth):  # smooth shading, textured by position
                self.wraps[len(self.faces) - 1] = {base + i: (self.verts[base + i][0] + self.verts[base + i][1], self.verts[base + i][2]) for i in poly.vertices}
        ev.to_mesh_clear()
        bpy.data.objects.remove(obj, do_unlink=True)

    def to_object(self, name, finish=None, color=None, main=()):
        """`finish` is the surface and `color` the cited tone of the `main` materials. The rest keep their plain grey."""
        import bmesh
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        used = sorted(set(self.mats))
        for m in used:
            mesh.materials.append(_material(m, finish, color) if m in main else _material(m, finish if m.startswith("+") else None))
        for poly, m in zip(mesh.polygons, self.mats):
            poly.material_index = used.index(m)
            poly.use_smooth = poly.index in self.wraps
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if finish:
            _unwrap(bm, SURFACES[finish][0], [i for i, m in enumerate(used) if m in main or m.startswith("+")], self.wraps)
        bm.to_mesh(mesh)
        bm.free()
        return bpy.data.objects.new(name, mesh)


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(a):
    n = math.sqrt(_dot(a, a)) or 1
    return tuple(x / n for x in a)


def _curved(points, k):
    """Is segment k of an outline part of a curve (shade it smooth) rather than a crisp edge?"""
    def angle(i):
        if i <= 0 or i >= len(points) - 1:
            return 180
        a, b = _sub(points[i], points[i - 1]), _sub(points[i + 1], points[i])
        na, nb = math.hypot(*a), math.hypot(*b)
        return math.degrees(math.acos(max(-1, min(1, _dot(a, b) / ((na * nb) or 1)))))
    return angle(k) < 35 and angle(k + 1) < 35


def arc(cx, cz, r, a0, a1, n=12):
    """Points on a circle around (cx, cz) from angle a0 to a1 in degrees, counter-clockwise; for profiles and paths."""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def bezier(p0, p1, p2, p3, n=12):
    """Points on a smooth curve from p0 to p3 pulled toward p1 and p2 (2D or 3D): scrolls, S-curves, brackets."""
    return [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))
            for t in (i / n for i in range(n + 1))]


def molding(*parts, depth=1.0, height=1.0):
    """A molding profile [(out, up), ...] stacked from named PROFILES, bottom to top, closed back to the wall.

    Each part is (name, height share, projection share at its top). The result fills depth x height meters.
    """
    pts, z, total = [(0.0, 0.0)], 0.0, sum(h for _, h, _ in parts)
    out = 0.0
    for name, h, reach in parts:
        dz = h / total * height
        for u, v in PROFILES[name]:
            pts.append((out + (reach * depth - out) * u, z + dz * v))
        z, out = z + dz, reach * depth
    pts.append((0.0, height))
    return pts


# Classic molding shapes in a unit square: u = how far out (0 at the start, 1 at the end), v = how far up.
PROFILES = {
    "fillet": [(0, 0), (1, 0), (1, 1)],  # a flat step
    "fascia": [(1, 0), (1, 1)],  # a plain vertical band
    "cyma recta": [(0.5 - 0.5 * math.cos(math.pi * t), t) for t in (i / 10 for i in range(11))],  # S-curve, hollow below, round above
    "cyma reversa": [(t + 0.16 * math.sin(2 * math.pi * t), t) for t in (i / 10 for i in range(11))],  # S-curve, round below, hollow above
    "ovolo": [(math.sin(math.pi / 2 * t), 1 - math.cos(math.pi / 2 * t)) for t in (i / 8 for i in range(9))],  # quarter round
    "cavetto": [(1 - math.cos(math.pi / 2 * t), math.sin(math.pi / 2 * t)) for t in (i / 8 for i in range(9))],  # hollow quarter
    "torus": [(0.5 + 0.5 * math.sin(math.pi * t), t) for t in (i / 10 for i in range(11))],  # a fat half-round
    "bead": [(0.5 + 0.5 * math.sin(math.pi * t), t) for t in (i / 6 for i in range(7))],
}


def _unwrap(bm, tile, slots, wraps):
    """Lay the texture flat on every face at real size: level courses on walls, courses up the slope on roofs."""
    from mathutils import Vector
    layer = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        if face.material_index not in slots:
            continue
        if wraps.get(face.index):
            for loop in face.loops:
                loop[layer].uv = [v / tile for v in wraps[face.index][loop.vert.index]]
            continue
        n = face.normal
        along = Vector((-n.y, n.x, 0)).normalized() if math.hypot(n.x, n.y) > 0.02 else Vector((1, 0, 0))
        up = n.cross(along)
        for loop in face.loops:
            loop[layer].uv = (loop.vert.co.dot(along) / tile, loop.vert.co.dot(up) / tile)


def linear(hex_color):
    """"#b0704f" as the linear RGB that Blender and glTF want."""
    parts = [int(hex_color.lstrip("~+#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in parts)


def _material(name, finish=None, color=None):
    """`name` is one of MATERIALS, "#rrggbb", "+#rrggbb" to keep the part's surface in another tone, or "~#rrggbb" for a lamp or lit window."""
    key = "_".join(["bldg", name, *(x for x in (finish, color) if x)])
    mat = bpy.data.materials.get(key)
    if mat:
        return mat
    mat = bpy.data.materials.new(key)
    tone = (*(linear(color) if color else MATERIALS.get(name) or linear(name)), 1.0)
    mat.diffuse_color = tone  # what Workbench shows
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = tone  # what glTF exports
    bsdf.inputs["Roughness"].default_value = 0.35 if finish == "marble" else 0.85
    if name.startswith("~"):
        bsdf.inputs["Emission Color"].default_value = tone
        bsdf.inputs["Emission Strength"].default_value = 1.0
    if finish:  # texture x tone; the glTF exporter reads this as an image and a base color factor
        texture, mix = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeMix")
        texture.image = _image(finish)
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        links.new(texture.outputs["Color"], mix.inputs[6])
        mix.inputs[7].default_value = tone
        links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        relief = _image(finish, relief=True)
        if relief:  # joints and overlaps catch the light; glTF exports it as the normal texture
            bump, normal = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeNormalMap")
            bump.image = relief
            links.new(bump.outputs["Color"], normal.inputs["Color"])
            links.new(normal.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _image(finish, relief=False):
    """The tile for a surface, made once per build. With `relief`, its normal map, or None if the surface is flat."""
    key = f"bldg_{finish}{'_relief' if relief else ''}"
    image = bpy.data.images.get(key)
    if not image:
        values = normals(finish) if relief else pixels(finish)
        if values is None:
            return None
        image = bpy.data.images.new(key, PIXELS, PIXELS, is_data=relief)
        if relief:
            image.colorspace_settings.name = "Non-Color"
        image.pixels.foreach_set(values)
        image.pack()
    return image


def generator(kind, main=("wall",), building=None):
    """Register a function that draws into a Shape; calling it returns one Blender object.

    `main` names the materials that take the component's `finish` and `color`. `building` marks a building's own
    generator (in custom/<building_id>.py): only that building may use it.
    """
    def register(draw):
        params = list(inspect.signature(draw).parameters.values())[1:]

        def run(name, values, finish=None, color=None):
            shape = Shape()
            draw(shape, **values)
            return shape.to_object(name, finish, color, main)

        GENERATORS[draw.__name__] = {
            "kind": kind, "run": run, "main": main, "draw": draw, "building": building, "params": [p.name for p in params],
            "required": [p.name for p in params if p.default is inspect.Parameter.empty],
            "defaults": {p.name: p.default for p in params if p.default is not inspect.Parameter.empty},
            "does": (inspect.getdoc(draw) or "").split("\n\n")[0].replace("\n", " ")}
        return draw
    return register


@generator("building")
def volume(s, width, depth, height, base_height=0, rise=0, high="N"):
    """A block of rooms: walls from the ground to `height`, with an optional foundation band.

    `rise` lifts the top on the `high` side, so the walls follow a shed roof.
    """
    if base_height:
        s.box(0.04, 0.04, 0, width - 0.04, depth - 0.04, base_height, "base")
    start = len(s.verts)
    s.box(0, 0, base_height, width, depth, height, "wall")
    if rise:
        lift = {"N": lambda x, y: y / depth, "S": lambda x, y: 1 - y / depth, "E": lambda x, y: x / width, "W": lambda x, y: 1 - x / width}[high]
        s.verts[start:] = [(x, y, z + rise * lift(x, y) if z == height else z) for x, y, z in s.verts[start:]]


@generator("building", main=("roof", "metal"))
def roof(s, type, width, depth, pitch_deg, ridge="x", high="N", overhang=0, rake_start=0, rake_end=0, thickness=0.12, filled=True, hip_ends="both", cap=0):
    """gable, hip, shed or half-cone over a width x depth plan. Place it at the top of the walls.

    `filled` closes the space under a gable or shed roof. Turn it off where a room is open to the rafters.
    `hip_ends` "start" slopes only the south or west end of a hip roof, "end" only the north or east one; the other
    end runs straight into a higher wall or roof.
    A half-cone covers an apse: `width` is its diameter, `depth` its radius, the straight side is `high`.

    `ridge` is the axis the ridge runs along. `rake_start`/`rake_end` are the gable-end overhangs
    (west/east for ridge x, south/north for ridge y). Where two gables meet, run one to the
    other's ridge and let them interpenetrate: that draws the valleys.
    `cap` is the radius of half-round tiles laid along the ridge and the hips (about 0.12 for clay tile, 0 for none).
    """
    slope = math.tan(math.radians(pitch_deg))
    if type == "shed":
        along, run = (width, depth) if high in "NS" else (depth, width)
        top = run * slope
        if filled:
            s.solid([(0, 0, 0), (0, run, 0), (0, run, top)], [(along, 0, 0), (along, run, 0), (along, run, top)], "wall")
        o = overhang
        s.slab([(-o, -o, -o * slope), (along + o, -o, -o * slope), (along + o, run, top), (-o, run, top)], thickness, "metal")
        s.turn(high, along, run)
        return
    if type == "half-cone":
        r, o = width / 2, overhang
        rays = [(-math.cos(a), -math.sin(a)) for a in (math.pi * i / 16 for i in range(17))]
        under = [[(r + (r + o) * c, r + (r + o) * v, -o * slope) for c, v in rays], [(r, r, r * slope)] * 17]
        s.sheet(under, [[(x, y, z + thickness) for x, y, z in row] for row in under], "roof")
        s.turn(high, width, r)
        return
    length, span = (width, depth) if ridge == "x" else (depth, width)
    rise, o = span / 2 * slope, overhang
    if type == "gable":
        if filled:
            s.solid([(0, 0, 0), (0, span, 0), (0, span / 2, rise)],
                    [(length, 0, 0), (length, span, 0), (length, span / 2, rise)], "wall")
        x0, x1 = -rake_start, length + rake_end
        for eave, mid in ((-o, span / 2), (span + o, span / 2)):
            s.slab([(x0, eave, -o * slope), (x1, eave, -o * slope), (x1, mid, rise), (x0, mid, rise)], thickness, "roof")
        if cap:
            s.rod((x0, span / 2, rise + thickness), (x1, span / 2, rise + thickness), cap, "roof", flat=True)
    elif type == "hip":
        top, inset, low = rise + thickness, min(span, length) / 2, -o * slope
        eave = [(-o, -o), (length + o, -o), (length + o, span + o), (-o, span + o)]
        near, far = 0 if hip_ends == "end" else inset, length if hip_ends == "start" else length - inset
        if hip_ends == "start":
            eave[1:3] = [(length, -o), (length, span + o)]
        if hip_ends == "end":
            eave[0], eave[3] = (0, -o), (0, span + o)
        ridge_ring = [(near, span / 2), (far, span / 2), (far, span / 2), (near, span / 2)]
        s.solid([(x, y, low) for x, y in eave], [(x, y, top) for x, y in ridge_ring], "roof")
        if cap:
            ends = [(near, span / 2, top), (far, span / 2, top)]
            if far - near > 0.01:
                s.rod(ends[0], ends[1], cap, "roof", flat=True)
            hips = {"both": (0, 1, 2, 3), "start": (0, 3), "end": (1, 2)}[hip_ends]
            for k in hips:
                s.rod((*eave[k], low + thickness), (ends[0], ends[1], ends[1], ends[0])[k], cap, "roof", flat=True)
    else:
        raise ValueError(f"roof type must be gable, hip, shed or half-cone, not {type!r}")
    if ridge == "y":
        s.verts = [(span - y, x, z) for x, y, z in s.verts]


@generator("building", main=("metal",))
def porch(s, width, depth, attach, floor_height, eave_height, attach_height, columns=(), column_size=0.2, rails=(),
          rail_height=0.75, beam_height=0.22, inset_left=0, inset_right=0, high_depth=None, floor=True, overhang=0.15, thickness=0.08):
    """A deck, posts, rails and a metal shed roof, drawn with the building on the `attach` side.

    `width` runs along the building, `depth` out from it. Columns [x, y] and rails [x0, y0, x1, y1]
    are measured with the building at the top: x from the left, y from the open front edge.
    `inset_left`/`inset_right`/`high_depth` pull the roof's high edge in, so the roof wraps around
    an inner room with hips at the corners.
    """
    if floor:
        s.box(0, 0, 0, width, depth, floor_height - 0.15, "base")
        s.box(0, 0, floor_height - 0.15, width, depth, floor_height, "deck")
    high_y, o, low, up = depth if high_depth is None else high_depth, overhang, eave_height, attach_height
    start_z = floor_height if floor else 0
    half = column_size / 2
    for x, y in columns:  # each post stops at the underside of the roof above it
        climb = min([1, y / high_y] + ([x / inset_left] if inset_left else []) + ([(width - x) / inset_right] if inset_right else []))
        s.box(x - half, y - half, start_z, x + half, y + half, low + (up - low) * climb + 0.03, "trim")
    for x0, y0, x1, y1 in rails:
        a, b = (min(x0, x1) - 0.03, min(y0, y1) - 0.03), (max(x0, x1) + 0.03, max(y0, y1) + 0.03)
        s.box(*a, start_z + 0.08, *b, start_z + rail_height - 0.1, "trim")
        s.box(a[0] - 0.03, a[1] - 0.03, start_z + rail_height - 0.1, b[0] + 0.03, b[1] + 0.03, start_z + rail_height, "trim")
    left, right = -o if inset_left else 0, width + o if inset_right else width
    s.slab([(left, -o, low), (right, -o, low), (width - inset_right, high_y, up), (inset_left, high_y, up)], thickness, "metal")
    if inset_left:
        s.slab([(left, depth, low), (left, -o, low), (inset_left, high_y, up), (inset_left, depth, up)], thickness, "metal")
    if inset_right:
        s.slab([(right, -o, low), (right, depth, low), (width - inset_right, depth, up), (width - inset_right, high_y, up)], thickness, "metal")
    if columns:  # the beam the posts carry
        s.box(0.01, 0.1, low - beam_height, width - 0.01, 0.25, low + 0.02, "trim")  # its ends tuck 1 cm inside the roof's
    s.turn(attach, width, depth)


@generator("building", main=("base",))
def steps(s, width, depth, height, count, attach):
    """A solid flight of `count` risers that climbs toward the `attach` side."""
    for i in range(count):
        s.box(0, i * depth / count, i * height / count, width, depth, (i + 1) * height / count, "base")
    s.turn(attach, width, depth)


@generator("building")
def openings(s, facing, items, frame=0.12):
    """Windows and doors on one wall. No booleans: each is a raised frame with dark glass.

    `position` is the wall's south or west end at ground level. Each item is
    {"kind": "window"|"door", "at": center along the wall, "sill": z, "head": z, "width": clear width}.
    """
    for it in items:
        half, sill, head = it["width"] / 2, it["sill"], it["head"]
        x0, x1, door = it["at"] - half, it["at"] + half, it["kind"] == "door"
        if door:  # its top tucks into the head; its back stops 1 cm short of the frame's, so they share no face
            s.box(x0, -0.05, sill, x1, 0.01, head + 0.01, "door")
        else:  # the glass tucks 1 cm into the frame all round
            s.box(x0 - 0.01, -0.05, sill - 0.01, x1 + 0.01, 0.01, head + 0.01, "glass")
        for a, b in ((x0 - frame, x0), (x1, x1 + frame)):
            s.box(a, -0.09, sill, b, 0.02, head, "trim")
        s.box(x0 - frame - 0.04, -0.13, head, x1 + frame + 0.04, 0.02, head + 1.6 * frame, "trim")
        if door:
            s.box(it["at"] - 0.02, -0.07, sill + (0.006 if sill > 0 else 0), it["at"] + 0.02, 0.02, head, "trim")
        else:
            s.box(x0 - frame - 0.02, -0.12, sill - 0.07, x1 + frame + 0.02, 0.02, sill, "trim")
            mid = (sill + head) / 2
            s.box(x0, -0.07, mid - 0.03, x1, 0.02, mid + 0.03, "trim")
            s.box(it["at"] - 0.015, -0.065, sill, it["at"] + 0.015, 0.02, head, "trim")
    _onto_wall(s, facing)


@generator("building", main=("base", "metal"))
def chimney(s, height, size=0.5, round=False):
    """A stack or a round stove pipe with a cap. `position` is its center at the bottom."""
    if round:
        s.tube(0, 0, 0, height - 0.2, size / 2, "metal")
        s.tube(0, 0, height - 0.2, height, size * 0.85, "metal", top=0.01)
    else:
        h, c = size / 2, size / 2 + 0.06
        s.box(-h, -h, 0, h, h, height - 0.2, "base")
        s.box(-c, -c, height - 0.2, c, c, height, "base")


@generator("building", main=("trim",))
def ornament_strip(s, facing, length, height, brackets=(), bracket_depth=0.4, strip_depth=0.05):
    """A frieze board under the eaves with scroll brackets at the listed distances along it."""
    s.box(0, -strip_depth, 0, length, 0.0, height, "trim")  # its back lies on the wall face: tucked in, its ends would show on a side wall
    s.box(0, -strip_depth - 0.03, 0, length, 0.0, 0.06, "trim")
    for at in brackets:
        a, b = at - 0.05, at + 0.05
        profile = [(0.02, 0), (0.02, height), (-bracket_depth, height), (-bracket_depth, height * 0.8), (-0.12, 0)]
        s.solid([(a, y, z) for y, z in profile], [(b, y, z) for y, z in profile], "trim")
    _onto_wall(s, facing)


@generator("building", main=("trim",))
def cornice(s, facing, length, height=0.6, depth=0.45, blocks="dentil", spacing=0.3, arches=0, returns=(0, 0), rise=0):
    """A molded cornice along the top of one wall: a band, a row of blocks, a projecting shelf and a cap.

    `blocks` is "dentil" (small close teeth), "modillion" (deeper brackets) or "none". `arches` is the width of each
    small arch in an arched corbel table hung under the band (Romanesque, Lombard and Mission styles), 0 for none.
    `returns` turn the cornice back around the corners at the start and the end, by that many meters.
    With `rise`, it is the raking cornice up both slopes of a gable instead: `length` is the gable's width and `rise`
    its height, and `position` is the foot of the slopes (put it `height` below the top of the wall).
    `position` is the outside face of the wall at its south or west end, at the cornice's foot. Works for most
    classical, Italianate, Romanesque and commercial buildings; set `depth` to how far it sticks out.
    """
    if rise:
        run = length / 2
        slope = math.hypot(run, rise)
        cos, sin = run / slope, rise / slope
        for mirror in (False, True):
            start = len(s.verts)
            _cornice_run(s, slope, height, depth, "none", spacing, 0, (0, 0))
            turned = [(x * cos - z * sin, y, x * sin + z * cos) for x, y, z in s.verts[start:]]
            s.verts[start:] = [((length - x) if mirror else x, y, z) for x, y, z in turned]
    else:
        _cornice_run(s, length, height, depth, blocks, spacing, arches, returns)
    _onto_wall(s, facing)


def _cornice_run(s, length, height, depth, blocks, spacing, arches, returns):
    """One straight cornice on a south-facing wall, from x = 0 to `length`: a real molded profile swept along it."""
    h, d = height, depth
    profile = molding(("fascia", 0.22, 0.08), ("fillet", 0.04, 0.12), ("fascia", 0.32, 0.12), ("cyma reversa", 0.06, 0.25),
                      ("cavetto", 0.06, 0.9), ("fascia", 0.16, 0.9), ("cyma recta", 0.14, 1.1), depth=d, height=h)
    path = [(0.0, returns[0], 0.0)] if returns[0] else []  # a return runs back along the side wall first
    path += [(0.0, 0.0, 0.0), (length, 0.0, 0.0)]
    path += [(length, returns[1], 0.0)] if returns[1] else []
    s.sweep(profile, path, "trim")
    if blocks != "none":
        reach = d * (0.55 if blocks == "dentil" else 0.85)
        width = spacing * (0.5 if blocks == "dentil" else 0.32)
        z0, z1 = (0.3 * h, 0.58 * h) if blocks == "dentil" else (0.26 * h, 0.62 * h)
        for k in range(int(length / spacing) + 1):
            x = (length - int(length / spacing) * spacing) / 2 + k * spacing
            if blocks == "dentil":
                s.box(x - width / 2, -reach, z0, x + width / 2, 0.02, z1, "trim")
            else:  # a modillion: a scrolled bracket, drawn as a side outline and extruded across
                side = [(0.0, z1)] + [(-reach * u, z1 - (z1 - z0) * 0.35 * v) for u, v in ((0.3, 0.0), (0.7, 0.1), (1.0, 0.4))]
                side += [(-reach * 0.95, z1 - (z1 - z0) * 0.8), (-reach * 0.6, z1 - (z1 - z0) * 0.75), (-reach * 0.25, z0), (0.0, z0)]
                s.solid([(x - width / 2, y, z) for y, z in side], [(x + width / 2, y, z) for y, z in side], "trim")
    if arches:
        count = max(1, round(length / arches))
        step = length / count
        items = [{"kind": "open", "at": step * (k + 0.5), "sill": 0, "head": step * 0.42, "width": step * 0.7} for k in range(count)]
        start, first = len(s.verts), len(s.mats)
        _panel(s, length, step * 0.55, 0.07, items)  # a strip whose lower edge is cut into arches
        s.verts[start:] = [(x, y - 0.09, z - step * 0.55) for x, y, z in s.verts[start:]]
        s.mats[first:] = ["trim"] * (len(s.mats) - first)


@generator("building")
def pilasters(s, facing, height, at, width=0.6, depth=0.1, capital=0.3, base=0.3):
    """Flat pilasters or plain strips on one wall, at the distances listed in `at` (their centers).

    `capital` and `base` are the heights of a slightly wider block at the top and the foot; 0 leaves them out, which
    gives the plain strips (lesenes) of Romanesque and Mission walls. In the wall's own surface.
    `position` is the outside face of the wall at its south or west end, at the foot of the pilasters.
    """
    for x in at:
        w = width / 2
        s.box(x - w, -depth, base, x + w, 0.02, height - capital, "wall")
        if base:
            s.box(x - w - 0.05, -depth - 0.05, 0, x + w + 0.05, 0.02, base, "wall")
        if capital:
            s.box(x - w - 0.04, -depth - 0.04, height - capital, x + w + 0.04, 0.02, height - capital * 0.35, "wall")
            s.box(x - w - 0.09, -depth - 0.09, height - capital * 0.35, x + w + 0.09, 0.02, height, "wall")
    _onto_wall(s, facing)


def _onto_wall(s, facing, start=0, at=(0, 0), z0=0):
    """Drawn on a wall that faces south (outside is -y). Distances run east, or north for E/W walls."""
    moves = {"S": lambda x, y: (x, y), "N": lambda x, y: (x, -y), "E": lambda x, y: (-y, x), "W": lambda x, y: (y, x)}
    turned = ((*moves[facing](x, y), z) for x, y, z in s.verts[start:])
    s.verts[start:] = [(x + at[0], y + at[1], z + z0) for x, y, z in turned]


def _outline(it, grow=0):
    """The edge of one opening from its lower left corner, up and over, to its lower right corner."""
    half, sill, head = it["width"] / 2 + grow, it["sill"], it["head"] + grow
    a, b = it["at"] - half, it["at"] + half
    if it.get("round") == "full":  # an oculus
        sill -= grow
        return [(it["at"] - half * math.cos(t), (sill + head) / 2 + (head - sill) / 2 * math.sin(t)) for t in (math.pi * i / 12 for i in range(24))]
    if not it.get("round", True):
        return [(a, sill), (a, head), (b, head), (b, sill)]
    spring, n = max(sill, head - half), 12
    arc = [(it["at"] - half * math.cos(math.pi * i / n), spring + (head - spring) * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return ([(a, sill)] if spring - sill > 1e-6 else []) + arc + ([(b, sill)] if spring - sill > 1e-6 else [])


def _panel(s, length, height, thickness, items, rise=0, end_rise=0, lining=None):
    """A flat wall with real holes. Openings that start at z = 0 cut the bottom edge, the others are windows in it."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    notches = sorted((i for i in items if i["sill"] <= 0), key=lambda i: i["at"])
    outer = [(0, 0)] + [p for i in notches for p in _outline(i)] + [(length, 0), (length, height + end_rise)]
    outer += ([(length / 2, height + rise)] if rise else []) + [(0, height)]
    rings = [outer] + [_outline(i) for i in items if i["sill"] > 0]
    rings = [[p for n, p in enumerate(r) if math.dist(p, r[n - 1]) > 1e-6] for r in rings]
    flat = [p for r in rings for p in r]
    triangles = tessellate_polygon([[Vector((x, z, 0)) for x, z in r] for r in rings])

    def area(ring):
        return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))) / 2
    drawn, meant = sum(area([flat[i] for i in t]) for t in triangles), area(rings[0]) - sum(map(area, rings[1:]))
    if abs(drawn - meant) > 0.01 * meant:
        raise ValueError(f"the openings overlap each other or the edge of the wall ({drawn:.1f} of {meant:.1f} square meters drawn)")
    start, n = len(s.verts), len(flat)
    s.verts += [(x, y, z) for y in (0, thickness) for x, z in flat]
    faces = [tuple(start + i for i in t) for t in triangles] + [tuple(start + n + i for i in t) for t in triangles]
    first = 0
    for r in rings:
        ids = range(first, first + len(r))
        faces += [(start + a, start + b, start + n + b, start + n + a) for a, b in zip(ids, [*ids[1:], ids[0]])]
        first += len(r)
    s.faces += faces
    s.mats += ["wall"] * len(triangles) + [lining or "wall"] * (len(faces) - len(triangles))


def _surround(s, it, width, depth=0.08, mat="trim"):
    """A molded frame around one opening on a south-facing wall: an architrave, or the ring of an arch (archivolt).

    Windows get it on all sides; doors and arches that reach the ground only on the sides and over the top.
    """
    closed = it["sill"] > 0 or it.get("round") == "full"
    mid = _outline(it, width / 2)
    if not closed and len(mid) > 1:  # stand the feet on the floor
        mid = [(mid[0][0], 0.0)] + mid[1:-1] + [(mid[-1][0], 0.0)]
    elif closed and it.get("round") != "full":
        mid = [(x, z - (width / 2 if z <= it["sill"] + 1e-6 else 0)) for x, z in mid]
    w, d = width / 2, depth
    profile = [(-w, 0.0), (-w, d * 0.55), (-w * 0.75, d * 0.7), (-w * 0.45, d), (w * 0.15, d), (w * 0.4, d * 0.75), (w * 0.55, d * 0.75), (w, d * 0.35), (w, 0.0)]
    path = [(x, 0.0, z) for x, z in mid]
    s.sweep(profile, path, mat, closed=closed, up=(0, -1, 0))


def _fill(s, it, depth, inside):
    """What closes one opening: glass with bars, or a door. Kind "open" stays open."""
    if it["kind"] == "open":
        return
    ring = _outline(it, 0.02)
    if it.get("round") != "full":  # tucked 1 cm below the sill too, so the bars standing on the sill share no face with it
        ring = [(x, z - 0.01 if z <= it["sill"] + 1e-6 else z) for x, z in ring]
    y, mat = depth, "door" if it["kind"] == "door" else "glass"
    s.solid([(x, y, z) for x, z in ring], [(x, y + 0.04, z) for x, z in ring], mat)
    if it["kind"] == "window" and inside:  # the color of the glass seen from the room
        s.solid([(x, y + 0.045, z) for x, z in ring], [(x, y + 0.06, z) for x, z in ring], inside)
    half, sill, head = it["width"] / 2, it["sill"], it["head"]
    spring = max(sill, head - half) if it.get("round", True) else head
    if it.get("round") == "full":  # a cross of bars
        s.box(it["at"] - 0.03, y - 0.05, sill, it["at"] + 0.03, y + 0.1, head, "trim")
        s.box(it["at"] - half, y - 0.05, (sill + head) / 2 - 0.03, it["at"] + half, y + 0.1, (sill + head) / 2 + 0.03, "trim")
        return
    across, up = it.get("grille") or it.get("bars", (2, 1) if it["kind"] == "door" else (1, 1))
    bar = 0.022 if it.get("grille") else 0.035
    for i in range(1, across):
        x = -half + it["width"] * i / across
        top = spring + math.sqrt(max(0, half * half - x * x)) * (head - spring) / half if head > spring else head
        s.box(it["at"] + x - bar, y - 0.05, sill, it["at"] + x + bar, y + 0.1, top, "trim")
    for j in range(1, up):
        z = sill + (head - sill) * j / up
        reach = half if z <= spring else half * math.sqrt(max(0, 1 - ((z - spring) / (head - spring)) ** 2))
        s.box(it["at"] - reach, y - 0.05, z - bar, it["at"] + reach, y + 0.1, z + bar, "trim")


@generator("building")
def wall(s, facing, length, height, thickness=0.5, openings=(), gable_rise=0, end_rise=0, returns=(0, 0), inside=None, lining=None):
    """One straight wall with real openings, for buildings you can look into.

    `position` is the outside of the wall at its south or west end. Each opening is {"kind": "window", "door" or
    "open", "at": center, "sill": z, "head": z at the crown, "width": w}; `round` (default true) makes the top an
    arch and "full" a circle, `bars` [across, up] divides the glass. Openings from z = 0 side by side make an arcade.
    `gable_rise` adds a triangle on top; `end_rise` slopes the top up (or down) toward the north or east end.
    `returns` are the lengths of two plain side walls running back from the start and the end. `inside` is the color of the glass from the room, "~#rrggbb" if it glows, and `lining` the tone of the wall on that side.
    An opening's `surround` [width, depth] draws a raised frame or arch ring around it, in the wall's own surface;
    `grille` [across, up] fills it with a lattice of thin bars (pierced screens, leaded lights) instead of `bars`.
    """
    _panel(s, length, height, thickness, openings, gable_rise, end_rise, lining and f"+{lining}")
    for x, back, top in ((0, returns[0], height), (length - thickness, returns[1], height + end_rise)):
        if back:
            s.box(x, thickness, 0, x + thickness, back, top, "wall")
            if lining:
                skin = x + thickness if x == 0 else x - 0.02
                s.box(skin, thickness, 0, skin + 0.02, back, top - 0.02, f"+{lining}")
    for it in openings:
        _fill(s, it, thickness * 0.4, inside)
        if it.get("surround"):
            _surround(s, it, *it["surround"], mat="wall")
    _onto_wall(s, facing)


@generator("building")
def tower(s, width, depth, height, storeys, thickness=0.7, clock_faces="", rings=0.2, corners=0.5):
    """A square campanile. `storeys` go up from the bottom: {"top": z, "kind": ..., "arches": n, "items": [...]}.

    kind "plain" is bare wall, "blind" has shallow arched recesses, "open" has arches on colonnettes, "clock" carries
    the dials on the sides named in `clock_faces`. `items` are openings as in `wall`, on the south and east sides.
    A storey's "panel": "#rrggbb" sets a smooth square of that tone centered behind each dial.
    Every storey ends in a cornice on small brackets. `rings` is the width of the raised ring around each arch,
    `corners` the width of the flat strips (lesenes) that stiffen the corners; 0 leaves either out.
    """
    z0 = 0
    for n, storey in enumerate(storeys):
        z1, kind, count = storey["top"], storey["kind"], storey.get("arches", 3)
        tall = z1 - z0
        for face, length, at in (("S", width, (0, 0)), ("N", width, (0, depth)), ("E", depth, (width, 0)), ("W", depth, (0, 0))):
            start, side = len(s.verts), face in "EW"  # east and west fit between the other two, so corners do not overlap
            items, group = [], length * 0.56
            if kind in ("blind", "open"):
                step = group / count
                items = [{"kind": "open", "at": length / 2 + (i - (count - 1) / 2) * step, "sill": tall * 0.07, "width": step - 0.24,
                          "head": tall * (0.69 if kind == "open" else 0.74)} for i in range(count)]
            elif face in "SE":
                items = storey.get("items", [])
            cut = thickness if side else 0
            local = [{**i, "at": i["at"] - cut} for i in items]
            _panel(s, length - 2 * cut, tall, thickness, local)
            for it in local:
                _fill(s, it, thickness * 0.4, None)
            if kind == "blind":
                s.box(local[0]["at"] - 1, 0.16, 0.05, local[-1]["at"] + 1, 0.4, tall * 0.8, "wall")
            if rings and kind in ("blind", "open"):
                for it in local:
                    _surround(s, it, rings, 0.07, "wall")
            if corners:  # lesenes: flat strips up each corner, stopping under the cornice
                for x0 in (-cut, length - cut - corners):  # E and W faces start `cut` in: their strips cover the corner
                    s.box(x0, -0.06, 0, x0 + corners, 0.02, tall - 0.46, "wall")
            if storey.get("panel") and (kind == "plain" or (kind == "clock" and face in clock_faces)):  # a square centered behind the dial
                half = min(tall, length) * 0.37 * 1.22
                x, z = length / 2 - cut, tall / 2
                s.box(x - half, -0.03, z - half, x + half, 0.01, z + half, storey["panel"])  # its back stops short of the brackets' and the dial's
            if kind == "open":
                for a, b in zip(local, local[1:]):
                    x, top = (a["at"] + b["at"]) / 2, a["head"] - a["width"] / 2
                    s.tube(x, -0.02, a["sill"], top, 0.14, "trim", sides=10)
                    s.box(x - 0.2, -0.16, top - 0.22, x + 0.2, 0.3, top, "trim")
            if kind == "clock" and face in clock_faces:
                _dial(s, length / 2 - cut, tall / 2, min(tall, length) * 0.37)
            _onto_wall(s, face, start, (at[0], at[1] + cut) if side else at, z0)
        last = n == len(storeys) - 1
        for lift, reach, tone in ((0, 0.1, "wall"), (0.14, 0.2, "trim"), (0.34, 0.34, "wall")):  # a course, the brackets, the shelf
            z = z1 - 0.46 + lift
            if tone == "trim":
                for face, length, at in (("S", width, (0, 0)), ("N", width, (0, depth)), ("E", depth, (width, 0)), ("W", depth, (0, 0))):
                    start, many = len(s.verts), round(length / 0.42)
                    for i in range(many + 1):
                        x = length * i / many
                        s.box(x - 0.09, -reach - 0.06, 0, x + 0.09, 0.02, 0.2, tone)
                    _onto_wall(s, face, start, at, z)
            else:
                s.box(-reach, -reach, z, width + reach, depth + reach, z + 0.13, tone)
        if not last:
            s.box(thickness, thickness, z1 - 0.3, width - thickness, depth - thickness, z1, "deck")
        z0 = z1
    if abs(z0 - height) > 0.05:
        raise ValueError(f"the storeys end at {z0} but the tower is {height} high")


def _dial(s, x, z, r):
    """A clock face on a wall that faces south: a light ring, a white face, dark hour marks and hands."""
    def disc(y0, y1, radius, mat, n=48):
        ring = [(x + radius * math.cos(a), z + radius * math.sin(a)) for a in (2 * math.pi * i / n for i in range(n))]
        s.solid([(a, y0, b) for a, b in ring], [(a, y1, b) for a, b in ring], mat)
    disc(-0.12, 0.0, r, "trim")  # its back stops short of a panel's behind it
    disc(-0.15, -0.1, r * 0.9, "#f2efe6")
    disc(-0.16, -0.14, r * 0.62, "#e4e2da")
    for hour in range(12):  # Roman numerals read as one to four strokes from below
        a = math.pi * hour / 6
        cx, cz = x + r * 0.76 * math.sin(a), z + r * 0.76 * math.cos(a)
        strokes = 1 + hour % 4 if hour else 3
        for k in range(strokes):
            off = (k - (strokes - 1) / 2) * 0.07
            px, pz = cx + off * math.cos(a), cz - off * math.sin(a)
            s.box(px - 0.025, -0.18, pz - 0.13, px + 0.025, -0.15, pz + 0.13, "#1d1d1d")
    for t in range(60):  # the minute ring
        a = math.pi * t / 30
        px, pz = x + r * 0.88 * math.sin(a), z + r * 0.88 * math.cos(a)
        s.box(px - 0.012, -0.17, pz - 0.012, px + 0.012, -0.15, pz + 0.012, "#1d1d1d")
    s.box(x - 0.05, -0.24, z - 0.1, x + 0.05, -0.18, z + r * 0.68, "#151515")
    s.box(x - 0.09, -0.22, z - 0.06, x + r * 0.48, -0.18, z + 0.06, "#151515")


@generator("building", main=("wall", "dome"))
def apse(s, radius, height, part="wall", attach="E", thickness=0.45, lining=None, lining_height=None, crown=None):
    """The round end of a church. `position` is the middle of its straight side, which meets the building at `attach`.

    part "wall" is the half-round wall, up to `height`, with an optional facing inside ("#rrggbb", to `lining_height`).
    part "dome" is the quarter sphere over it: place it at the springing line; `height` is how far it rises,
    and `crown` another tone for its upper part.
    """
    turns = {"E": math.pi / 2, "N": math.pi, "W": -math.pi / 2, "S": 0}
    angles = [turns[attach] + math.pi * i / 24 for i in range(25)]

    def arc(r, z):
        return [(r * math.cos(a), r * math.sin(a), z) for a in angles]
    if part == "dome":
        tilts = [math.pi / 2 * i / 10 for i in range(11)]

        def shell(grow):
            return [arc((radius + grow) * math.cos(t), (height + grow) * math.sin(t)) for t in tilts]
        s.sheet(shell(0), shell(0.12), "dome", 6, f"+{crown}" if crown else "dome")
        return
    s.sheet([arc(radius - thickness, 0), arc(radius - thickness, height)], [arc(radius, 0), arc(radius, height)], "wall")
    if lining:
        s.sheet([arc(radius - thickness - 0.06, 0), arc(radius - thickness - 0.06, lining_height)],
                [arc(radius - thickness, 0), arc(radius - thickness, lining_height)], lining)  # on the wall's inner face: overlapping, their ends would share a plane


@generator("building", main=("wood",))
def trusses(s, span, height, count, spacing, beam=0.26, purlins=3, boards=False):
    """Open timber roof trusses along x: tie beam, king post, rafters, braces, and purlins between them.

    `span` is the clear width between the walls, `height` the rise from the tie beam to the ridge. `boards` closes
    the slopes above with a wooden ceiling.
    """
    half, b = span / 2, beam / 2
    for i in range(count):
        x = i * spacing
        s.box(x - b, 0, 0, x + b, span, beam, "wood")
        s.box(x - b * 0.8, half - b, beam, x + b * 0.8, half + b, height, "wood")
        for side in (1, -1):
            def bar(y0, z0, y1, z1, deep):
                a, c = half + side * y0, half + side * y1
                ring = [(a, z0), (c, z1), (c, z1 + deep), (a, z0 + deep)]
                s.solid([(x - b * 0.8, y, z) for y, z in ring], [(x + b * 0.8, y, z) for y, z in ring], "wood")
            bar(half, beam * 0.5, 0, height - beam, beam)
            bar(b, beam * 1.6, half * 0.5, height * 0.5, beam * 0.6)
    for i in range(1, purlins + 1):  # lengthwise, resting on the rafters
        f = i / (purlins + 1)
        for y in (half - half * f, half + half * f):
            z = (height - beam) * (1 - f) + beam * 0.5 * f + beam
            s.box(-spacing / 2, y - 0.07, z - 0.04, (count - 0.5) * spacing, y + 0.07, z + 0.12, "wood")
    if boards:
        x0, x1 = -spacing / 2, (count - 0.5) * spacing
        for y in (0, span):
            s.slab([(x0, y, beam * 1.5), (x1, y, beam * 1.5), (x1, half, height), (x0, half, height)], 0.04, "wood")


@generator("building", main=("base", "wood"))
def fittings(s, items):
    """Simple solids for furniture and small parts: pews, altars, columns, lanterns, crosses, slabs.

    Each item has one shape: "box" [x0, y0, z0, x1, y1, z1], "taper" [the same, then inset of the top], "tube" [x, y, z0,
    z1, radius, top radius, sides], "dome" [x, y, z, radius, height, sides] (a cupola or lantern cap, round over its
    base ring), or "column" [x, y, z0, z1, radius] with a base and a spreading capital.
    `repeat` [n, dx, dy] makes a row and can be a list of two for a grid. `mat` is a material name, "#rrggbb" or
    "~#rrggbb" for a light or "+#rrggbb" for the component's surface in another tone; the default "base" takes the component's finish and color.
    """
    for it in items:
        mat, rows = it.get("mat", "base"), it.get("repeat", [1, 0, 0])
        rows = rows if isinstance(rows[0], list) else [rows]
        moves = [(0, 0)]
        for n, dx, dy in rows:
            moves = [(x + i * dx, y + i * dy) for x, y in moves for i in range(n)]
        for dx, dy in moves:
            if "box" in it or "taper" in it:
                x0, y0, z0, x1, y1, z1, *inset = it.get("box") or it["taper"]
                i = inset[0] if inset else 0
                low = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                high = [(x0 + i, y0 + i), (x1 - i, y0 + i), (x1 - i, y1 - i), (x0 + i, y1 - i)]
                s.solid([(x + dx, y + dy, z0) for x, y in low], [(x + dx, y + dy, z1) for x, y in high], mat)
            elif "dome" in it:
                x, y, z, r, h, *rest = it["dome"]
                sides, bands = int(rest[0]) if rest else 16, 6
                for k in range(bands):
                    t0, t1 = math.pi / 2 * k / bands, math.pi / 2 * (k + 1) / bands
                    s.tube(x + dx, y + dy, z + h * math.sin(t0), z + h * math.sin(t1), r * math.cos(t0), mat, sides=sides, top=max(0.005, r * math.cos(t1)))
            elif "tube" in it:
                x, y, z0, z1, r, *rest = it["tube"]
                s.tube(x + dx, y + dy, z0, z1, r, mat, sides=int(rest[1]) if len(rest) > 1 else 16, top=rest[0] if rest else r)
            else:
                x, y, z0, z1, r = it["column"]
                _column(s, x + dx, y + dy, z0, z1, r, mat)


def _column(s, x, y, z0, z1, r, mat, trim="trim"):
    """A round column with a square base, a molded foot, a slight taper and a leafy (Corinthian-like) capital."""
    cap = min(r * 2.1, (z1 - z0) * 0.2)
    s.box(x - r * 1.35, y - r * 1.35, z0, x + r * 1.35, y + r * 1.35, z0 + r * 0.45, trim)
    s.tube(x, y, z0 + r * 0.45, z0 + r * 0.8, r * 1.2, trim, sides=16)
    s.tube(x, y, z0 + r * 0.8, z1 - cap, r, mat, sides=16, top=r * 0.88)
    for low, up, r0, r1 in ((0, 0.08, 1.0, 1.0), (0.08, 0.42, 0.9, 1.12), (0.42, 0.72, 0.96, 1.22), (0.72, 0.86, 1.05, 1.36)):  # two rows of leaves
        s.tube(x, y, z1 - cap + cap * low, z1 - cap + cap * up, r * r0, trim, sides=16, top=r * r1)
    s.box(x - r * 1.28, y - r * 1.28, z1 - cap * 0.14, x + r * 1.28, y + r * 1.28, z1, trim)


@generator("building")
def vault(s, length, width, spring, bays=1, kind="groin", along="x", ribs=0.35, rib_color=None, ends=True, thickness=0.15):
    """A vaulted ceiling over a rectangular room or corridor: barrel or groin vaults, with arches between the bays.

    `length` runs `along` the x or y axis, `width` across it. The vault springs at `spring` (top of the walls, or lower
    where it meets them in curves) and rises `width` / 2. `kind` "groin" gives cross vaults, one per bay, "barrel" a
    plain tunnel. `ribs` is the width of the transverse arch between bays (0 for none), drawn in `rib_color`
    ("+#rrggbb" keeps the vault's surface in another tone). `ends` closes the half-round ends. `position` is the room's
    south-west corner at floor level. Corridors, vestibules, crypts, cloisters, chapels, porches.
    """
    r, bay = width / 2, length / bays
    rows, cols = 9, 13

    def height(x, y):
        u = min(1, abs(y - r) / r)
        z = math.sqrt(max(0, 1 - u * u))
        if kind == "groin":
            xc = (int(x / bay) if x < length else bays - 1) * bay + bay / 2
            v = min(1, abs(x - xc) / (bay / 2))
            z = max(z, math.sqrt(max(0, 1 - v * v)))
        return spring + r * z

    start = len(s.verts)
    for b in range(bays):
        xs = [b * bay + bay * i / (rows - 1) for i in range(rows)]
        ys = [width * j / (cols - 1) for j in range(cols)]
        xs[-1] -= 1e-4 if b < bays - 1 else 0
        under = [[(x, y, height(x, y)) for y in ys] for x in xs]
        s.sheet(under, [[(x, y, z + thickness) for x, y, z in row] for row in under], "wall")
    if ribs:
        arc = [width * j / 24 for j in range(25)]
        for b in range(1, bays):
            x = b * bay
            front = [[(x + d, y, spring + r * math.sqrt(max(0, 1 - ((y - r) / r) ** 2)) - 0.13) for y in arc] for d in (-ribs / 2, ribs / 2)]
            back = [[(x2, y, z + 0.14) for x2, y, z in row] for row in front]
            s.sheet(front, back, rib_color or "trim")
            for y in (0.02, width - 0.32):  # a corbel under each foot
                s.box(x - ribs / 2 - 0.04, y, spring - 0.45, x + ribs / 2 + 0.04, y + 0.3, spring - 0.1, rib_color or "trim")
    if ends:
        ring = [(r - r * math.cos(math.pi * k / 16), spring + r * math.sin(math.pi * k / 16)) for k in range(17)]
        for x0 in (0, length - 0.06):
            s.solid([(x0, y, z) for y, z in ring], [(x0 + 0.06, y, z) for y, z in ring], "wall")
    if along == "y":
        s.verts[start:] = [(width - y, x, z) for x, y, z in s.verts[start:]]


@generator("building", main=("metal",))
def chandelier(s, at, drop, radius=0.8, arms=8, tiers=1, lantern=0.35, lantern_height=1.1, globe=0.22, light="~#ffe1a3", glass="~#f3eadb"):
    """Hanging lights: a chain, a cage lantern, rings of curved candle arms and a glass globe below. One per point in `at`.

    `at` lists [x, y, z] where each one hangs from the ceiling; `drop` is from there to the bottom of the globe.
    `radius` is how far the candle arms reach, `arms` how many per ring, `tiers` how many rings (each higher one
    smaller). `lantern` and `lantern_height` size the glass cage in the middle (0 for none), `globe` the ball at the
    bottom (0 for none). Metal parts take the component's color (wrought iron, brass); `light` and `glass` are the glow
    of the candles and of the lantern glass. Arms 0 and a small lantern give a plain pendant lantern.
    """
    for x, y, top in at:
        bottom = top - drop
        body = bottom + globe * 2 + max(lantern_height, 0.4) + 0.25
        s.rod((x, y, top), (x, y, body), 0.025, "metal", sides=6)
        for k in range(int((top - body) / 0.5)):  # a few links read as a chain from below
            z = top - 0.25 - k * 0.5
            s.tube(x, y, z - 0.06, z, 0.045, "metal", sides=6)
        s.tube(x, y, body - 0.08, body, lantern + 0.12 if lantern else 0.15, "metal", sides=12)  # the crown
        s.tube(x, y, body, body + 0.25, 0.06, "metal", sides=8, top=0.02)
        base = body - max(lantern_height, 0.4)
        if lantern:
            s.tube(x, y, base + 0.01, body - 0.08, lantern * 0.85, glass, sides=12)  # its foot tucks into the band
            for k in range(12):
                a = 2 * math.pi * k / 12
                s.rod((x + lantern * math.cos(a), y + lantern * math.sin(a), base), (x + lantern * math.cos(a), y + lantern * math.sin(a), body - 0.08), 0.014, "metal", sides=4)
            for z in (base, base + (body - base) * 0.5):
                s.tube(x, y, z, z + 0.05, lantern + 0.02, "metal", sides=12)
        s.tube(x, y, base - 0.12, base, max(lantern, 0.12) + 0.04, "metal", sides=12)
        for t in range(tiers):
            reach, lift = radius * (1 - 0.3 * t), base + 0.05 + t * (body - base) * 0.55
            for k in range(arms):
                a = 2 * math.pi * (k + 0.5 * t) / arms
                c, sn = math.cos(a), math.sin(a)
                points = [(0.12, lift), (reach * 0.45, lift - 0.22), (reach * 0.8, lift - 0.12), (reach, lift + 0.08)]  # an S curve out and up
                for (r0, z0), (r1, z1) in zip(points, points[1:]):
                    s.rod((x + r0 * c, y + r0 * sn, z0), (x + r1 * c, y + r1 * sn, z1), 0.016, "metal", sides=5)
                cx, cy, cz = x + reach * c, y + reach * sn, lift + 0.08
                s.tube(cx, cy, cz, cz + 0.03, 0.06, "metal", sides=8)  # the drip pan
                s.tube(cx, cy, cz + 0.03, cz + 0.2, 0.018, "#f1ead8", sides=6)  # the candle
                s.tube(cx, cy, cz + 0.2, cz + 0.27, 0.014, light, sides=5, top=0.002)  # the flame
        if globe:
            s.tube(x, y, base - 0.2, base - 0.12, 0.05, "metal", sides=8)
            for sign in (1, -1):
                for k in range(5):
                    t0, t1 = math.pi / 2 * k / 5, math.pi / 2 * (k + 1) / 5
                    z0, z1 = bottom + globe + sign * globe * math.sin(t0), bottom + globe + sign * globe * math.sin(t1)
                    s.tube(x, y, min(z0, z1), max(z0, z1), globe * math.cos(t0 if sign > 0 else t1), glass, sides=14, top=globe * math.cos(t1 if sign > 0 else t0))
            s.tube(x, y, bottom - 0.08, bottom, 0.02, "metal", sides=6, top=0.04)


@generator("building", main=("metal",))
def sconces(s, facing, at, z, kind="lantern", size=0.3, light="~#ffe1a3"):
    """Wall lights at the distances listed in `at`, their light `z` meters up. kind "lantern" is a small glass box on
    a bracket, "torch" an upturned glass cup, "candle" a pair of candle arms. `size` is the light's height.
    `position` is the wall face at its south or west end, at floor level. Metal takes the component's color.
    """
    for x in at:
        s.box(x - 0.08, -0.03, z - size * 0.9, x + 0.08, 0.02, z - size * 0.2, "metal")  # the back plate
        s.rod((x, 0, z - size * 0.6), (x, -0.32, z - size * 0.45), 0.018, "metal", sides=5)
        if kind == "lantern":
            s.box(x - size * 0.3, -0.32 - size * 0.3, z - size * 0.5, x + size * 0.3, -0.32 + size * 0.3, z + size * 0.4, light)
            s.tube(x, -0.32, z + size * 0.4, z + size * 0.6, size * 0.42, "metal", sides=4, top=0.02)
            s.tube(x, -0.32, z - size * 0.58, z - size * 0.5, size * 0.36, "metal", sides=4)
        elif kind == "torch":
            s.tube(x, -0.32, z - size * 0.5, z + size * 0.4, size * 0.15, light, sides=10, top=size * 0.35)
        else:
            for side in (-1, 1):
                s.rod((x, -0.32, z - size * 0.45), (x + side * size * 0.5, -0.32, z - size * 0.2), 0.015, "metal", sides=5)
                s.tube(x + side * size * 0.5, -0.32, z - size * 0.2, z + size * 0.25, 0.02, "#f1ead8", sides=6)
                s.tube(x + side * size * 0.5, -0.32, z + size * 0.25, z + size * 0.35, 0.015, light, sides=5, top=0.002)
    _onto_wall(s, facing)


@generator("building")
def aedicule(s, facing, width, height, column_radius=0.18, column_color=None, pediment=0.9, attic=0, niche=True, niche_color="#a8874a", steps=0):
    """A classical frame on a wall: two columns, an entablature and a pediment around an arched niche.

    For altars and altarpieces, tomb and shrine frames, doorways and window frames. `width` and `height` are the
    whole frame up to the top of the pediment (or of the entablature with `pediment` 0). `column_color` "+#rrggbb"
    draws the columns in the frame's surface in another tone (a colored marble). `attic` adds a band of small
    colonnettes that high between the entablature and the pediment. `niche` is the recess between the columns, in
    `niche_color` (a mosaic or painted ground). `steps` raises it on that many low steps.
    `position` is the wall face at the frame's south or west end, at its foot.
    """
    r, rise = column_radius, pediment
    foot = steps * 0.15
    for k in range(steps):
        s.box(-0.3 + k * 0.1, -0.9 + k * 0.25, k * 0.15, width + 0.3 - k * 0.1, 0.02, (k + 1) * 0.15, "wall")
    ent = height - rise - attic
    col_top = ent - 0.55
    for x in (r * 1.6, width - r * 1.6):
        s.box(x - r * 1.5, -r * 3, foot, x + r * 1.5, 0.02, foot + 0.6, "wall")  # the plinth
        _column(s, x, -r * 1.5, foot + 0.6, col_top, r, column_color or "wall", trim="wall")
    s.box(-0.1, -r * 3.2, col_top, width + 0.1, 0.02, col_top + 0.3, "wall")  # architrave and frieze
    s.box(-0.2, -r * 3.5, col_top + 0.3, width + 0.2, 0.02, ent, "wall")  # cornice
    if attic:
        s.box(0.1, -r * 2.6, ent, width - 0.1, 0.02, ent + attic, "wall")
        n = max(2, int(width / 0.6))
        for k in range(n):
            x = 0.4 + (width - 0.8) * k / (n - 1)
            s.tube(x, -r * 2.8, ent - 0.01, ent + attic - 0.01, r * 0.35, column_color or "wall", sides=10)  # tucked into the cornice and the band
        s.box(-0.15, -r * 3.3, ent + attic - 0.12, width + 0.15, 0.02, ent + attic, "wall")
    if rise:
        z = ent + attic
        tri = [(-0.2, z), (width + 0.2, z), (width / 2, z + rise)]
        s.solid([(x, -r * 3.3, zz) for x, zz in tri], [(x, 0.02, zz) for x, zz in tri], "wall")
    if niche:
        inner = width - r * 6
        it = {"at": width / 2, "sill": foot + 0.6, "head": col_top - 0.15, "width": inner}
        ring = _outline(it)
        s.solid([(x, -0.02, z) for x, z in ring], [(x, 0.0, z) for x, z in ring], niche_color)
        _surround(s, {**it, "sill": foot + 0.6}, 0.12, 0.06, "wall")
    _onto_wall(s, facing)


@generator("building")
def room(s, width, depth, height, thickness=0.3, openings=None, lining=None, floor=0.0, ceiling=True):
    """A hollow block: four walls with real openings, an optional floor and flat ceiling, so you can look inside.

    Use it instead of `volume` when the inside will be seen (a chapel, a hall, a shop). `openings` maps a side ("N",
    "S", "E", "W") to a list of openings as in `wall` (distances from the side's south or west end). `lining` is the
    inside tone ("#rrggbb"), so the outside keeps the component's color. `floor` is the floor slab's thickness (0 for
    none), `ceiling` adds a flat ceiling under the top. `position` is the south-west corner at the ground.
    """
    openings, t = openings or {}, thickness
    inner = lining and f"+{lining}"
    for face, length, at in (("S", width, (0, 0)), ("N", width, (0, depth)), ("E", depth, (width, 0)), ("W", depth, (0, 0))):
        start, side = len(s.verts), face in "EW"
        cut = t if side else 0
        items = [{**i, "at": i["at"] - cut} for i in openings.get(face, [])]
        _panel(s, length - 2 * cut, height, t, items, lining=inner)
        for it in items:
            _fill(s, it, t * 0.4, None)
        _onto_wall(s, face, start, (at[0], at[1] + cut) if side else at)
    if floor:
        s.box(t, t, 0, width - t, depth - t, floor, "base")
    if ceiling:
        s.box(t, t, height - 0.15, width - t, depth - t, height - 0.02, inner or "wall")


@generator("site", main=("paving",))
def terrace(s, width, depth, thickness=0.12):
    """Paving with a raised edge. Only for components with feature terrace or garden."""
    s.box(0, 0, 0, width, depth, thickness, "paving")
    for x0, y0, x1, y1 in ((0, 0, width, 0.15), (0, depth - 0.15, width, depth), (0, 0, 0.15, depth), (width - 0.15, 0, width, depth)):
        s.box(x0, y0, 0, x1, y1, thickness + 0.06, "base")


@generator("site")
def planting(s, width, depth, trees=(), bed_height=0.25):
    """A planting bed with simple trees at [x, y, height]. Only for feature garden or terrace."""
    s.box(0, 0, 0, width, depth, bed_height, "plant")
    for x, y, h in trees:
        s.tube(x, y, 0, h * 0.4, 0.12, "base", sides=8)
        s.tube(x, y, h * 0.35, h, h * 0.25, "plant", sides=8, top=0.05)


@generator("site", main=("base",))
def garden(s, items):
    """Paving, low walls, fountains and trees of a garden or terrace. Only for components with feature terrace or garden.

    Items are those of `fittings` ("box", "taper", "tube", with `mat` and `repeat`), and also:
    "tree" [x, y, height, kind] with kind "round", "cypress" or "palm";
    "fountain" [x, y, radius]: a four-lobed basin with a bowl on a pedestal;
    "wall" [x0, y0, x1, y1, height, thickness] along x or y, with a cap; `piers` {"every": m, "size": m, "top": "ball"|"urn"}
    adds piers at both ends and between, and `gap` [from, to] leaves an opening, measured along the wall.
    The default material "base" takes the component's finish and color; plants are "plant".
    """
    plain = [it for it in items if not {"tree", "fountain", "wall"} & set(it)]
    fittings(s, plain)
    for it in items:
        mat, rows = it.get("mat", "base"), it.get("repeat", [1, 0, 0])
        for i in range(rows[0]):
            dx, dy = i * rows[1], i * rows[2]
            if "tree" in it:
                x, y, h, kind = it["tree"]
                _tree(s, x + dx, y + dy, h, kind)
            elif "fountain" in it:
                x, y, r = it["fountain"]
                x, y = x + dx, y + dy
                for ox, oy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    s.tube(x + ox * r * 0.5, y + oy * r * 0.5, 0, 0.5, r * 0.55, mat, sides=16)
                    s.tube(x + ox * r * 0.5, y + oy * r * 0.5, 0.49, 0.52, r * 0.55 - 0.18, "metal", sides=16)  # water, tucked into the basin
                s.solid(*[[(x + a * w, y + b * w, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for w, z in ((0.34, 0.5), (0.28, 1.2))], mat)
                s.tube(x, y, 1.2, 1.32, 0.36, mat, sides=16, top=0.2)
                s.tube(x, y, 1.32, 1.62, 0.2, mat, sides=16, top=r * 0.42)
                s.tube(x, y, 1.62, 1.64, r * 0.42 - 0.08, "metal", sides=16)
            elif "wall" in it:
                x0, y0, x1, y1, h, t = it["wall"]
                along_x, length = abs(x1 - x0) >= abs(y1 - y0), max(abs(x1 - x0), abs(y1 - y0))

                def place(a, b, z0, z1, half, tone):
                    if along_x:
                        s.box(x0 + a + dx, y0 - half + dy, z0, x0 + b + dx, y0 + half + dy, z1, tone)
                    else:
                        s.box(x0 - half + dx, y0 + a + dy, z0, x0 + half + dx, y0 + b + dy, z1, tone)
                gap = it.get("gap")
                for a, b in ([(0, gap[0]), (gap[1], length)] if gap else [(0, length)]):
                    place(a, b, 0, h, t / 2, mat)
                    place(a, b, h, h + 0.08, t / 2 + 0.04, "trim")
                piers = it.get("piers")
                if piers:
                    size, count = piers.get("size", t * 1.6), max(1, round(length / piers["every"]))
                    spots = {round(length * k / count, 3) for k in range(count + 1)} | set(gap or ())
                    for at in sorted(spots):
                        if gap and gap[0] < at < gap[1]:
                            continue
                        place(at - size / 2, at + size / 2, 0, h + 0.3, size / 2, mat)
                        place(at - size / 2 - 0.05, at + size / 2 + 0.05, h + 0.3, h + 0.4, size / 2 + 0.05, "trim")
                        cx, cy = (x0 + at + dx, y0 + dy) if along_x else (x0 + dx, y0 + at + dy)
                        if piers.get("top") == "urn":
                            s.tube(cx, cy, h + 0.4, h + 0.55, size * 0.16, "trim", sides=12, top=size * 0.1)
                            s.tube(cx, cy, h + 0.55, h + 0.85, size * 0.14, "trim", sides=12, top=size * 0.36)
                            s.tube(cx, cy, h + 0.85, h + 0.95, size * 0.36, "trim", sides=12, top=size * 0.2)
                        else:
                            s.tube(cx, cy, h + 0.4, h + 0.55, size * 0.2, "trim", sides=12, top=size * 0.34)
                            s.tube(cx, cy, h + 0.55, h + 0.75, size * 0.34, "trim", sides=12, top=size * 0.2)
                if gap:  # an iron gate, drawn as bars
                    for k in range(int((gap[1] - gap[0]) / 0.14)):
                        place(gap[0] + 0.07 + k * 0.14, gap[0] + 0.1 + k * 0.14, 0.1, h - 0.1, 0.015, "metal")


def _tree(s, x, y, h, kind):
    """A simple tree: an olive-like round crown, a narrow cypress or a palm."""
    def crown(z, across, tall, rings=7):  # a ball of leaves, wider or taller as asked
        steps = [(z + tall * math.sin(a), across * math.cos(a)) for a in (math.pi * (k / rings - 0.5) for k in range(rings + 1))]
        for (z0, r0), (z1, r1) in zip(steps, steps[1:]):
            s.tube(x, y, z0, z1, max(r0, 0.03), "plant", sides=14, top=max(r1, 0.03))
    if kind == "cypress":
        s.tube(x, y, 0, h * 0.1, 0.07, "wood", sides=8)
        crown(h * 0.53, 0.05 * h + 0.14, h * 0.47)
    elif kind == "palm":
        s.tube(x, y, 0, h * 0.86, 0.26, "wood", sides=12, top=0.2)
        crown(h * 0.87, min(0.24 * h, 2.8), h * 0.13)
    else:
        s.tube(x, y, 0, h * 0.45, 0.1, "wood", sides=8)
        crown(h * 0.68, h * 0.3, h * 0.32)


@generator("building")
def mesh_file(s, file, scale=1.0):
    """A part made by hand in Blender's window (or any 3D program) and saved as a small GLB in the building's
    parts/ folder: `file` is its path from the repo root, data/buildings/<id>/parts/<name>.glb.

    Allowed, not recommended: it is slower, an agent cannot repeat it, and a change means remodeling by hand. Save one
    part with its transforms applied, its origin at its south-west foot, meters, under 10 MB. It is still one component
    with its own years, so the timeline works; never save a whole building for one year. Its faces take the
    component's surface and color.
    """
    import json, struct
    from .. import data
    raw = (data.REPO / file).read_bytes()
    size = struct.unpack("<I", raw[12:16])[0]
    gltf, binary = json.loads(raw[20:20 + size]), raw[28 + size:]

    def read(index, fmt, width):
        acc = gltf["accessors"][index]
        view = gltf["bufferViews"][acc["bufferView"]]
        at = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = view.get("byteStride", width * struct.calcsize("<" + fmt))
        return [struct.unpack_from("<" + fmt * width, binary, at + i * stride) for i in range(acc["count"])]
    for mesh in gltf["meshes"]:
        for prim in mesh["primitives"]:
            start = len(s.verts)
            s.verts += [(x * scale, -z * scale, y * scale) for x, y, z in read(prim["attributes"]["POSITION"], "f", 3)]  # glTF is Y up
            kind = {5121: "B", 5123: "H", 5125: "I"}[gltf["accessors"][prim["indices"]]["componentType"]]
            flat = [i for (i,) in read(prim["indices"], kind, 1)]
            s.faces += [(start + flat[k], start + flat[k + 1], start + flat[k + 2]) for k in range(0, len(flat), 3)]
            s.mats += ["wall"] * (len(flat) // 3)


def _load_custom():
    """Import each building's own generators from custom/, so they register like the shared ones."""
    import importlib
    import pkgutil
    from . import custom
    for module in pkgutil.iter_modules(custom.__path__):
        importlib.import_module(f"{custom.__name__}.{module.name}")


_load_custom()
