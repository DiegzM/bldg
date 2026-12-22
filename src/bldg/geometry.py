"""The built model as triangles in numpy, and rays cast against them.

Used by `fit-camera` (is a camera inside a wall, is a fitted point hidden) and `check --closed` (does any ray from inside
reach the sky). Reads the built GLB, so it sees what a visitor sees. Needs numpy.
"""
import math

from .data import BldgError
from .overlaps import _matrix, read_glb

try:
    import numpy as np
except ImportError:  # the commands that need it say so
    np = None

_DTYPES = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
_WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def need_numpy(what="this command"):
    if np is None:
        raise BldgError(f"{what} needs numpy", "pip install numpy (or the full set: pip install numpy scipy opencv-python-headless pillow playwright)")


def _accessor(gltf, binary, index):
    a = gltf["accessors"][index]
    view = gltf["bufferViews"][a["bufferView"]]
    dtype, width = np.dtype(_DTYPES[a["componentType"]]), _WIDTH[a["type"]]
    start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = view.get("byteStride") or dtype.itemsize * width
    if stride == dtype.itemsize * width:
        values = np.frombuffer(binary, dtype, a["count"] * width, start)
    else:
        rows = np.frombuffer(binary, np.uint8, (a["count"] - 1) * stride + dtype.itemsize * width, start)
        values = np.concatenate([rows[i * stride:i * stride + dtype.itemsize * width].view(dtype) for i in range(a["count"])])
    return values.reshape(-1, width) if width > 1 else values


class Mesh:
    """Every triangle of a built model, in model meters (Z up), with the part and material of each.

    tris: (T, 3, 3) float64; part: (T,) index into parts; material: (T,) index into materials;
    parts: [(component id, extras)]; materials: [name].
    """

    def __init__(self, tris, part, material, parts, materials):
        self.tris, self.part, self.material, self.parts, self.materials = tris, part, material, parts, materials

    @classmethod
    def load(cls, path):
        need_numpy()
        gltf, binary = read_glb(path)
        materials = [m.get("name", f"material {i}").removeprefix("bldg_") for i, m in enumerate(gltf.get("materials", []))]
        parts, index, chunks = [], {}, []

        def visit(node_index, parent, part):
            node = gltf["nodes"][node_index]
            world = parent @ np.array(_matrix(node), dtype=float)
            extras = node.get("extras") or {}
            part = extras.get("component_id") or part or node.get("name", f"node {node_index}")
            if part not in index:
                index[part] = len(parts)
                parts.append((part, extras))
            if "mesh" in node:
                for primitive in gltf["meshes"][node["mesh"]]["primitives"]:
                    if primitive.get("mode", 4) != 4:
                        continue
                    points = _accessor(gltf, binary, primitive["attributes"]["POSITION"]).astype(float)
                    points = points @ world[:3, :3].T + world[:3, 3]
                    points = np.stack([points[:, 0], -points[:, 2], points[:, 1]], axis=1)  # glTF is Y up; the data is Z up
                    order = _accessor(gltf, binary, primitive["indices"]).astype(np.int64) if "indices" in primitive else np.arange(len(points))
                    order = order[:len(order) // 3 * 3].reshape(-1, 3)
                    chunks.append((points[order], index[part], primitive.get("material", -1)))
            for child in node.get("children", []):
                visit(child, world, part)

        for root in gltf["scenes"][gltf.get("scene", 0)]["nodes"]:
            visit(root, np.eye(4), None)
        if not chunks:
            return cls(np.zeros((0, 3, 3)), np.zeros(0, int), np.zeros(0, int), parts, materials)
        tris = np.concatenate([c[0] for c in chunks])
        part = np.concatenate([np.full(len(c[0]), c[1]) for c in chunks])
        material = np.concatenate([np.full(len(c[0]), c[2]) for c in chunks])
        return cls(tris, part, material, parts, materials)

    def alive(self, year):
        """Only the parts that stand in `year` (valid_from <= year < valid_to); None keeps everything."""
        if year is None:
            return self
        keep = np.array([(e.get("valid_from", -10**9) <= year) and (e.get("valid_to") is None or year < e["valid_to"]) for _, e in self.parts] or [True])
        mask = keep[self.part] if len(self.part) else np.zeros(0, bool)
        return Mesh(self.tris[mask], self.part[mask], self.material[mask], self.parts, self.materials)

    def years(self):
        """Every year in which the set of standing parts changes."""
        found = set()
        for _, e in self.parts:
            for key in ("valid_from", "valid_to"):
                if isinstance(e.get(key), int):
                    found.add(e[key])
        return sorted(found)

    def bounds(self):
        if not len(self.tris):
            return np.zeros(3), np.zeros(3)
        flat = self.tris.reshape(-1, 3)
        return flat.min(axis=0), flat.max(axis=0)

    def normals(self):
        n = np.cross(self.tris[:, 1] - self.tris[:, 0], self.tris[:, 2] - self.tris[:, 0])
        length = np.linalg.norm(n, axis=1, keepdims=True)
        return n / np.where(length > 0, length, 1)


def _unit_rows(dirs):
    dirs = np.asarray(dirs, float)
    return dirs / np.linalg.norm(dirs, axis=1, keepdims=True)


def cast_all(mesh, origin, dirs, chunk=40000):
    """Every hit of rays cast from one point: (ray index, triangle index, distance) arrays, in no order.

    The triangles are culled first by the cone of directions each one covers as seen from the origin, so only
    the few a ray could hit are tested exactly (Moller-Trumbore)."""
    need_numpy()
    origin, dirs = np.asarray(origin, float), _unit_rows(dirs)
    found = []
    for start in range(0, len(mesh.tris), chunk):
        tris = mesh.tris[start:start + chunk] - origin
        unit = tris / np.maximum(np.linalg.norm(tris, axis=2, keepdims=True), 1e-9)
        axis = unit.sum(axis=1)
        axis_len = np.linalg.norm(axis, axis=1)
        axis = axis / np.maximum(axis_len, 1e-9)[:, None]
        cos_r = np.min(np.einsum("tij,tj->ti", unit, axis), axis=1)
        wide = (axis_len < 1e-6) | (cos_r <= 0.05)  # the origin is (nearly) in the plane, or the triangle wraps round it
        limit = np.where(wide, -2.0, cos_r - 1e-6)
        ray_i, tri_i = np.nonzero(dirs @ axis.T >= limit[None, :])  # the (ray, triangle) pairs that could meet
        if not len(ray_i):
            continue
        a, b, c = tris[tri_i, 0], tris[tri_i, 1], tris[tri_i, 2]
        d = dirs[ray_i]
        e1, e2 = b - a, c - a
        p = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, p)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
        s = -a
        u = np.einsum("ij,ij->i", s, p) * inv
        q = np.cross(s, e1)
        v = np.einsum("ij,ij->i", d, q) * inv
        t = np.einsum("ij,ij->i", e2, q) * inv
        hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6)
        found.append((ray_i[hit], tri_i[hit] + start, t[hit]))
    if not found:
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0)
    return tuple(np.concatenate(k) for k in zip(*found))


def nearest(mesh, dirs, hits, keep=None):
    """From cast_all's hits, the nearest per ray among the triangles `keep` allows (a boolean mask; None = all).
    Returns (distance, triangle index, facing): inf and -1 where nothing is hit; facing +1 where the ray meets the
    front of a face, -1 its back."""
    dirs = _unit_rows(dirs)
    ray_i, tri_i, t = hits
    if keep is not None and len(tri_i):
        ok = keep[tri_i]
        ray_i, tri_i, t = ray_i[ok], tri_i[ok], t[ok]
    best, which = np.full(len(dirs), np.inf), np.full(len(dirs), -1)
    if len(t):
        order = np.lexsort((t, ray_i))
        ray_i, tri_i, t = ray_i[order], tri_i[order], t[order]
        first = np.r_[True, ray_i[1:] != ray_i[:-1]]
        best[ray_i[first]], which[ray_i[first]] = t[first], tri_i[first]
    facing = np.zeros(len(dirs))
    got = which >= 0
    if got.any():
        n = mesh.normals()[which[got]]
        facing[got] = np.where(np.einsum("ij,ij->i", n, dirs[got]) < 0, 1.0, -1.0)
    return best, which, facing


def cast(mesh, origin, dirs):
    """The nearest hit of each ray from one point: (distance, triangle index, facing), as `nearest` gives them."""
    return nearest(mesh, dirs, cast_all(mesh, origin, dirs))


def sphere(count, min_elevation_deg=-90.0):
    """About `count` directions spread evenly over the sphere (Fibonacci), keeping those at or above the elevation."""
    need_numpy()
    lo = math.sin(math.radians(min_elevation_deg))
    n = max(1, round(count * 2 / max(1e-6, 1 - lo)))  # sample the whole sphere densely enough that the kept part has `count`
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    keep = z >= lo - 1e-9
    z, i = z[keep], i[keep]
    r = np.sqrt(np.maximum(0, 1 - z * z))
    angle = i * math.pi * (3 - math.sqrt(5))
    return np.stack([r * np.cos(angle), r * np.sin(angle), z], axis=1)


def enclosed(mesh, point, rays=160):
    """How a point sits in the model: the share of rays that hit the back of a face first (inside a solid part),
    and the share that hit nothing (open to the outside)."""
    dist, which, facing = cast(mesh, point, sphere(rays))
    return {"inside_solid": float(np.mean(facing < 0)), "open": float(np.mean(which < 0))}


def hidden(mesh, eye, point, slack=0.25):
    """Whether something stands between the eye and a point (more than `slack` meters before it)."""
    eye, point = np.asarray(eye, float), np.asarray(point, float)
    gap = np.linalg.norm(point - eye)
    if gap < 1e-6:
        return False
    dist, _, _ = cast(mesh, eye, (point - eye)[None, :] / gap)
    return bool(dist[0] < gap - slack)
