"""Run from the repo root: python3 -m unittest discover tests"""
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bldg.overlaps import find  # noqa: E402


def glb(parts):
    """A small GLB. Each part: (name, valid_from, valid_to, [(material, [quad corners in model meters, Z up]), ...])."""
    binary, views, accessors, meshes, nodes, materials = bytearray(), [], [], [], [], []
    for name, start, end, faces in parts:
        primitives = []
        for material, quad in faces:
            if material not in materials:
                materials.append(material)
            points = [(x, z, -y) for x, y, z in quad]  # glTF is Y up
            for data, kind, count, type_ in ((b"".join(struct.pack("<3f", *p) for p in points), 5126, 4, "VEC3"),
                                             (struct.pack("<6H", 0, 1, 2, 0, 2, 3), 5123, 6, "SCALAR")):
                views.append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(data)})
                accessors.append({"bufferView": len(views) - 1, "componentType": kind, "count": count, "type": type_})
                binary += data + b"\0" * (-len(data) % 4)
            primitives.append({"attributes": {"POSITION": len(accessors) - 2}, "indices": len(accessors) - 1, "material": materials.index(material)})
        meshes.append({"primitives": primitives})
        extras = {"component_id": name, "valid_from": start, **({"valid_to": end} if end else {})}
        nodes.append({"name": name, "mesh": len(meshes) - 1, "extras": extras})
    gltf = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes,
            "materials": [{"name": "bldg_" + m} for m in materials], "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(binary)}]}
    text = json.dumps(gltf).encode()
    text += b" " * (-len(text) % 4)
    body = struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(binary), 0x004E4942) + bytes(binary)
    return struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body


def front(y, x0=0.0, x1=2.0, z0=0.0, z1=2.0):
    """A face looking toward -y (counter-clockwise seen from there)."""
    return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]


class Overlaps(unittest.TestCase):
    def found(self, *parts):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.glb"
            path.write_bytes(glb(parts))
            return find(path)

    def test_flush_panel_on_a_wall_is_found(self):
        hits = self.found(("wall", 1900, None, [("stucco", front(0))]), ("panel", 1900, None, [("tile", front(-0.002, 0.5, 1.5, 0.5, 1.5))]))
        self.assertEqual(len(hits), 1)
        self.assertEqual(sorted(hits[0]["parts"]), ["panel", "wall"])
        self.assertAlmostEqual(hits[0]["area_m2"], 1.0, places=3)
        self.assertEqual(hits[0]["facing"], "-y")
        self.assertEqual(hits[0]["gap_mm"], 2.0)

    def test_five_mm_proud_passes(self):
        self.assertEqual(self.found(("wall", 1900, None, [("stucco", front(0))]), ("panel", 1900, None, [("tile", front(-0.005, 0.5, 1.5, 0.5, 1.5))])), [])

    def test_tilted_faces_far_from_the_origin_are_measured_where_they_overlap(self):
        # planes 0.05 degree apart: 40 mm between them at x = 1000, though equally far from the origin
        def leaning(slope, lift=0.0, x0=1000.0):
            return [(x0, slope * x0 + lift, 0.0), (x0 + 2, slope * (x0 + 2) + lift, 0.0), (x0 + 2, slope * (x0 + 2) + lift, 2.0), (x0, slope * x0 + lift, 2.0)]
        self.assertEqual(self.found(("roof", 1900, None, [("tile", leaning(0))]), ("rib", 1900, None, [("wood", leaning(0.00004))])), [])
        hits = self.found(("roof", 1900, None, [("tile", leaning(0))]), ("rib", 1900, None, [("wood", leaning(0.000001))]))  # 1 mm there
        self.assertEqual(len(hits), 1)

    def test_same_material_passes(self):
        self.assertEqual(self.found(("a", 1900, None, [("stucco", front(0))]), ("b", 1900, None, [("stucco", front(0, 1, 3))])), [])

    def test_faces_that_only_touch_at_an_edge_pass(self):
        self.assertEqual(self.found(("a", 1900, None, [("stucco", front(0))]), ("b", 1900, None, [("brick", front(0, 2, 4))])), [])

    def test_opposite_faces_pass(self):  # two blocks back to back: the shared plane is inside
        back = [tuple(p) for p in reversed(front(0))]
        self.assertEqual(self.found(("a", 1900, None, [("stucco", front(0))]), ("b", 1900, None, [("brick", back)])), [])

    def test_parts_from_different_years_pass(self):
        self.assertEqual(self.found(("old", 1900, 1950, [("stucco", front(0))]), ("new", 1950, None, [("brick", front(0))])), [])

    def test_one_part_with_two_materials_is_found(self):
        hits = self.found(("front", 1900, None, [("stucco", front(0)), ("tile", front(0, 0.5, 1, 0.5, 1))]))
        self.assertEqual([h["parts"] for h in hits], [["front", "front"]])

    def test_undersides_on_the_ground_pass(self):
        down = [(0, 0, 0), (0, 2, 0), (2, 2, 0), (2, 0, 0)]
        self.assertEqual(self.found(("a", 1900, None, [("stucco", down)]), ("b", 1900, None, [("brick", down)])), [])


if __name__ == "__main__":
    unittest.main()
