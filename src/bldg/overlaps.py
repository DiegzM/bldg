"""Find the faces that would flicker in the viewer ("z-fighting").

Two faces flicker when they lie in the same plane (or nearly: closer than GAP), face the same way, overlap, have
different materials, and stand in the same years. The screen cannot tell which one is in front, so it shows bits
of both, and the bits change as the camera moves. The rule that prevents it: anything laid on a surface stands at
least GAP proud of it, and where two parts meet one stops short or tucks inside the other.

Limit: faces are first grouped by their plane's distance from the origin, so two planes tilted slightly against each
other can be missed far from it.

This reads the built GLB itself, so it sees exactly what a visitor sees. Standard library only.
"""
import json
import math
import struct
from array import array
from collections import defaultdict
from pathlib import Path

GAP = 0.005  # meters: the least a face laid on another may stand proud of it
MIN_AREA = 1e-4  # square meters (1 cm²): less is too small to see
MIN_WIDTH = 0.003  # meters: a thinner overlap is two parts touching at an edge, with rounding
_SAME_WAY = math.cos(math.radians(2))
_COMPONENTS = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
_WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_glb(path):
    """The glTF JSON and the binary chunk of a .glb file."""
    raw = Path(path).read_bytes()
    if raw[:4] != b"glTF":
        raise ValueError(f"{path} is not a GLB file")
    gltf, binary, at = None, b"", 12
    while at + 8 <= len(raw):
        length, kind = struct.unpack_from("<II", raw, at)
        chunk = raw[at + 8:at + 8 + length]
        if kind == 0x4E4F534A:
            gltf = json.loads(chunk)
        elif kind == 0x004E4942:
            binary = chunk
        at += 8 + length
    return gltf, binary


def _accessor(gltf, binary, index):
    a = gltf["accessors"][index]
    view = gltf["bufferViews"][a["bufferView"]]
    code, width = _COMPONENTS[a["componentType"]], _WIDTH[a["type"]]
    size = struct.calcsize(code)
    start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = view.get("byteStride") or size * width
    if stride == size * width:
        values = array(code, binary[start:start + a["count"] * stride])
        if values.itemsize != size:  # array's own sizes differ from glTF's on some machines: fall back to struct
            values = list(struct.unpack_from(f"<{a['count'] * width}{code}", binary, start))
    else:
        values = [v for i in range(a["count"]) for v in struct.unpack_from(f"<{width}{code}", binary, start + i * stride)]
    return [tuple(values[i:i + width]) for i in range(0, len(values), width)] if width > 1 else list(values)


def _matrix(node):
    """A node's local transform as a row-major 4x4."""
    if "matrix" in node:
        m = node["matrix"]  # column-major in glTF
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    sx, sy, sz = node.get("scale", (1, 1, 1))
    tx, ty, tz = node.get("translation", (0, 0, 0))
    return [[(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y - z * w) * sy, 2 * (x * z + y * w) * sz, tx],
            [2 * (x * y + z * w) * sx, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z - x * w) * sz, ty],
            [2 * (x * z - y * w) * sx, 2 * (y * z + x * w) * sy, (1 - 2 * (x * x + y * y)) * sz, tz],
            [0, 0, 0, 1]]


def _times(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def triangles(path):
    """Every triangle of the model in model meters (Z up, as in the data), with its part and material.

    Returns (parts, triangles): parts maps a node's part id to its extras; each triangle is (part id, material, three points).
    """
    gltf, binary = read_glb(path)
    materials = [m.get("name", f"material {i}").removeprefix("bldg_") for i, m in enumerate(gltf.get("materials", []))]
    parts, found = {}, []

    def visit(index, parent, part):
        node = gltf["nodes"][index]
        world = _times(parent, _matrix(node))
        extras = node.get("extras") or {}
        part = extras.get("component_id") or part or node.get("name", f"node {index}")
        parts.setdefault(part, extras)
        if "mesh" in node:
            for primitive in gltf["meshes"][node["mesh"]]["primitives"]:
                if primitive.get("mode", 4) != 4:
                    continue  # lines and points cannot flicker against faces
                points = [(world[0][0] * x + world[0][1] * y + world[0][2] * z + world[0][3],
                           world[1][0] * x + world[1][1] * y + world[1][2] * z + world[1][3],
                           world[2][0] * x + world[2][1] * y + world[2][2] * z + world[2][3])
                          for x, y, z in _accessor(gltf, binary, primitive["attributes"]["POSITION"])]
                points = [(x, -z, y) for x, y, z in points]  # glTF is Y up; the data is Z up
                order = _accessor(gltf, binary, primitive["indices"]) if "indices" in primitive else range(len(points))
                material = materials[primitive["material"]] if "material" in primitive else "default"
                for i in range(0, len(order) - 2, 3):
                    found.append((part, material, (points[order[i]], points[order[i + 1]], points[order[i + 2]])))
        for child in node.get("children", []):
            visit(child, world, part)

    identity = [[float(r == c) for c in range(4)] for r in range(4)]
    for index in gltf["scenes"][gltf.get("scene", 0)]["nodes"]:
        visit(index, identity, None)
    return parts, found


def _together(a, b):
    """The years two parts both stand, as [from, to) with None = still standing, or None if they never do."""
    start = max(a.get("valid_from", -10**9), b.get("valid_from", -10**9))
    ends = [e for e in (a.get("valid_to"), b.get("valid_to")) if e is not None]
    end = min(ends) if ends else None
    return None if end is not None and end <= start else [start, end]


def _clip(subject, clip):
    """The part of convex polygon `subject` inside convex counter-clockwise polygon `clip` (Sutherland-Hodgman)."""
    out = subject
    for i in range(len(clip)):
        if not out:
            break
        (ax, ay), (bx, by) = clip[i], clip[(i + 1) % len(clip)]
        inside = lambda p: (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) >= 0
        given, out = out, []
        for j in range(len(given)):
            p, q = given[j], given[(j + 1) % len(given)]
            if inside(q):
                if not inside(p):
                    out.append(_cross_point(p, q, (ax, ay), (bx, by)))
                out.append(q)
            elif inside(p):
                out.append(_cross_point(p, q, (ax, ay), (bx, by)))
    return out


def _cross_point(p, q, a, b):
    dx, dy, ex, ey = q[0] - p[0], q[1] - p[1], b[0] - a[0], b[1] - a[1]
    t = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / ((dx * ey - dy * ex) or 1e-30)
    return (p[0] + t * dx, p[1] + t * dy)


def _area(poly):
    return sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly))) / -2


def _facing(n):
    names = {(0, 0, 1): "up", (0, 0, -1): "down", (1, 0, 0): "+x", (-1, 0, 0): "-x", (0, 1, 0): "+y", (0, -1, 0): "-y"}
    best = max(names, key=lambda k: k[0] * n[0] + k[1] * n[1] + k[2] * n[2])
    return names[best] if best[0] * n[0] + best[1] * n[1] + best[2] * n[2] > 0.999 else [round(v, 3) for v in n]


def find(path, gap=GAP, min_area=MIN_AREA):
    """Every place where faces of two (part, material) would flicker against each other, one entry per plane, biggest first."""
    near = gap - 1e-4  # positions are float32: a face exactly `gap` proud must pass
    parts, tris = triangles(path)
    planes = defaultdict(list)  # (rounded normal, slab of the plane's offset) -> faces
    for part, material, (p, q, r) in tris:
        ux, uy, uz = q[0] - p[0], q[1] - p[1], q[2] - p[2]
        vx, vy, vz = r[0] - p[0], r[1] - p[1], r[2] - p[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        length = math.sqrt(nx * nx + ny * ny + nz * nz)
        if length < 2e-8:
            continue  # a sliver with no area
        nx, ny, nz = nx / length, ny / length, nz / length
        if nz < -0.99 and max(p[2], q[2], r[2]) < gap:
            continue  # undersides on the ground: nobody sees them
        offset = nx * p[0] + ny * p[1] + nz * p[2]
        key = (round(nx * 50), round(ny * 50), round(nz * 50))
        planes[key, math.floor(offset / gap)].append((part, material, (nx, ny, nz), offset, (p, q, r)))

    pairs = {}
    for (key, slab), faces in planes.items():
        others = faces + planes.get((key, slab + 1), [])  # a neighbouring slab can hold a plane closer than `gap`
        if len(others) < 2 or len({(f[0], f[1]) for f in others}) < 2:
            continue
        n = [k / 50 for k in key]
        length = math.sqrt(sum(v * v for v in n))
        n = [v / length for v in n]
        u = _unit(_crossv(n, (0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0)))
        v = _crossv(n, u)
        flat = []
        for f in others:
            poly = [(a[0] * u[0] + a[1] * u[1] + a[2] * u[2], a[0] * v[0] + a[1] * v[1] + a[2] * v[2]) for a in f[4]]
            if _area(poly) < 0:
                poly.reverse()
            flat.append((min(x for x, _ in poly), max(x for x, _ in poly), min(y for _, y in poly), max(y for _, y in poly), poly, f))
        mine = len(faces)
        order = sorted(range(len(flat)), key=lambda i: flat[i][0])
        live = []
        for i in order:
            x0, x1, y0, y1, poly, f = flat[i]
            live = [j for j in live if flat[j][1] > x0]
            for j in live:
                if i >= mine and j >= mine:
                    continue  # both in the next slab: that slab's own turn
                g = flat[j][5]
                if f[1] == g[1] and f[0] == g[0]:
                    continue  # one part's own faces in one material do not flicker against each other
                if f[1] == g[1]:
                    continue  # the same material looks the same whichever wins
                if abs(f[3] - g[3]) >= near or sum(a * b for a, b in zip(f[2], g[2])) < _SAME_WAY:
                    continue
                if flat[j][2] >= y1 or y0 >= flat[j][3]:
                    continue
                years = _together(parts[f[0]], parts[g[0]]) if f[0] != g[0] else [parts[f[0]].get("valid_from"), parts[f[0]].get("valid_to")]
                if years is None:
                    continue
                piece = _clip(poly, flat[j][4])
                area = _area(piece) if len(piece) > 2 else 0
                if area <= 1e-9 or 2 * area / sum(math.dist(piece[k], piece[k - 1]) for k in range(len(piece))) < MIN_WIDTH:
                    continue  # nothing, or a sliver along a shared edge
                here = _gap_there(piece, f, g, n, u, v)
                if here >= near:
                    continue  # tilted planes: `offset` compares them at the origin, but they are this far apart where they overlap
                a, b = sorted([(f[0], f[1]), (g[0], g[1])])
                entry = pairs.setdefault((a, b, key, round(min(f[3], g[3]) / gap)), {"area": 0, "gap": 0, "biggest": 0, "at": None, "facing": f[2], "years": years, "low": [math.inf] * 3, "high": [-math.inf] * 3})
                entry["area"] += area
                entry["gap"] = max(entry["gap"], here)
                for px, py in piece:
                    corner = [n[k] * f[3] + u[k] * px + v[k] * py for k in range(3)]
                    entry["low"] = [min(a_, c) for a_, c in zip(entry["low"], corner)]
                    entry["high"] = [max(a_, c) for a_, c in zip(entry["high"], corner)]
                if area > entry["biggest"]:
                    cx, cy = sum(p[0] for p in piece) / len(piece), sum(p[1] for p in piece) / len(piece)
                    o = f[3]
                    entry["biggest"], entry["at"] = area, [round(n[k] * o + u[k] * cx + v[k] * cy, 2) for k in range(3)]
            live.append(i)

    found = [{"parts": [a[0], b[0]], "materials": [a[1], b[1]], "area_m2": round(e["area"], 4), "gap_mm": round(e["gap"] * 1000, 1),
              "facing": _facing(e["facing"]), "at": e["at"],
              "extent": [[round(c, 2) for c in e["low"]], [round(c, 2) for c in e["high"]]], "years": e["years"]}
             for (a, b, *_), e in pairs.items() if e["area"] >= min_area]
    return sorted(found, key=lambda e: -e["area_m2"])


def _gap_there(piece, f, g, n, u, v):
    """The least distance between the planes of faces f and g over the overlap `piece` (corners along u and v); 0 where they cross."""
    apart = []
    for x, y in piece:
        flat = [u[k] * x + v[k] * y for k in range(3)]
        rise = (f[3] - sum(a * b for a, b in zip(f[2], flat))) / sum(a * b for a, b in zip(f[2], n))
        apart.append(sum(g[2][k] * (flat[k] + rise * n[k]) for k in range(3)) - g[3])
    return 0.0 if min(apart) < 0 < max(apart) else min(abs(d) for d in apart)


def _crossv(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(a):
    length = math.sqrt(sum(x * x for x in a))
    return tuple(x / length for x in a)
