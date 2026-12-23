"""Run from the repo root: python3 -m unittest discover tests  (these need numpy and scipy; vp also OpenCV and Pillow)"""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import numpy as np
    import scipy  # noqa: F401
except ImportError:
    np = None
try:
    import cv2  # noqa: F401
    from PIL import Image, ImageDraw
except ImportError:
    cv2 = None

from bldg.data import BldgError  # noqa: E402
from bldg.validate import validate  # noqa: E402
from test_overlaps import glb  # noqa: E402

# A block 20 x 10 x 8 m and a tower: corners a person could pick in a photo.
POINTS = [[x, y, z] for x in (0, 20) for y in (0, 10) for z in (0, 8)] + [[8, 4, 20], [12, 4, 20], [12, 7, 20], [8, 7, 20]]


def box(x0, y0, z0, x1, y1, z1, skip=()):
    """The six faces of a box, facing out, as quads for test_overlaps.glb; `skip` leaves faces out ("top", ...)."""
    faces = {"bottom": [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], "top": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
             "south": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], "north": [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
             "west": [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], "east": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]}
    return [("wall", q) for k, q in faces.items() if k not in skip]


@unittest.skipIf(np is None, "needs numpy and scipy")
class Fitting(unittest.TestCase):
    def pairs(self, model, noise=0.8, **options):
        from bldg import camera
        cam = camera.from_model(model)
        uv, depth = camera.project(cam, POINTS)
        uv = uv + np.random.default_rng(3).normal(0, noise, uv.shape)
        raw = {"size_px": model["size_px"], "points": [{"px": list(map(float, p)), "at": a} for p, a, d in zip(uv, POINTS, depth) if d > 0], **options}
        return cam, camera.read_pairs(raw, "test")

    def test_recovers_a_free_camera(self):
        from bldg import camera
        cam, pairs = self.pairs({"at": [40, -30, 1.6], "look": [10, 5, 6], "fov": 50, "size_px": [1600, 1200]})
        result = camera.fit(pairs, restarts=24)
        self.assertLess(np.linalg.norm(result["best"]["cam"]["eye"] - cam["eye"]), 1.0)
        self.assertEqual(camera.quality(result)[0], "good")

    def test_level_camera_with_shift(self):
        """A perspective-corrected photo: pitch 0, the center of view slid down the frame."""
        from bldg import camera
        cam, pairs = self.pairs({"at": [30, -25, 1.7], "look": [10, 5, 1.7], "fov": 60, "size_px": [1200, 1600], "shift": [0, 0.3]}, level=True)
        best = camera.fit(pairs, restarts=24)["best"]["cam"]
        self.assertEqual(best["pitch"], 0.0)
        self.assertAlmostEqual(best["cy"] / 1600 - 0.5, 0.3, delta=0.01)
        model = camera.to_model(best)
        self.assertEqual(model["at"][2], model["look"][2])
        self.assertAlmostEqual(model["shift"][1], 0.3, delta=0.01)

    def test_fixed_eye_height_and_fov_range(self):
        from bldg import camera
        _, pairs = self.pairs({"at": [-15, -20, 1.6], "look": [10, 5, 8], "fov": 40, "size_px": [1600, 1200]}, eye=1.6, fov=[35, 45])
        best = camera.fit(pairs, restarts=16)["best"]["cam"]
        self.assertEqual(best["eye"][2], 1.6)
        self.assertTrue(35 - 1e-6 <= camera.to_model(best)["fov"] <= 45 + 1e-6)

    def test_refused_cameras_are_not_chosen(self):
        from bldg import camera
        _, pairs = self.pairs({"at": [40, -30, 1.6], "look": [10, 5, 6], "fov": 50, "size_px": [1600, 1200]})
        result = camera.fit(pairs, restarts=16, check=lambda cam: "inside a solid part" if cam["eye"][0] > 30 else None)
        self.assertTrue(result["best"] is None or result["best"]["cam"]["eye"][0] <= 30)
        if result["best"] is None:
            self.assertEqual(camera.quality(result)[0], "failed")

    def test_too_few_pairs(self):
        from bldg import camera
        pairs = camera.read_pairs({"size_px": [100, 100], "points": [{"px": [1, 2], "at": [0, 0, 0]}, {"px": [5, 2], "at": [1, 0, 0]}]}, "test")
        with self.assertRaises(BldgError):
            camera.fit(pairs, restarts=2)

    def test_bad_pairs_files_say_what_to_fix(self):
        from bldg import camera
        for raw in ({"points": []}, {"size_px": [10, 10], "points": [{"px": [1], "at": [0, 0, 0]}]}, {"size_px": [10, 10], "lines": [{"px": [[0, 0], [0, 9]], "dir": "w"}]},
                    {"size_px": [10, 10], "fov": [200, 300]}, {"size_px": [10, 10], "colour": 1}):
            with self.assertRaises(BldgError):
                camera.read_pairs(raw, "test")

    def test_lines_and_horizon_help_a_thin_fit(self):
        """Vertical edges and the horizon pin pitch and height where points alone would be few."""
        from bldg import camera
        model = {"at": [40, -30, 1.6], "look": [10, 5, 6], "fov": 50, "size_px": [1600, 1200]}
        cam = camera.from_model(model)
        uv, _ = camera.project(cam, POINTS[:6])
        ends = [camera.project(cam, [[x, 0, 1], [x, 0, 7]])[0] for x in (0, 20)]
        h = camera.horizon(cam)
        horizon = [[0, -h[2] / h[1]], [1600, -(h[0] * 1600 + h[2]) / h[1]]]
        pairs = camera.read_pairs({"size_px": [1600, 1200], "points": [{"px": list(p), "at": a} for p, a in zip(uv.tolist(), POINTS[:6])],
                                   "lines": [{"px": e.tolist(), "dir": "z"} for e in ends], "horizon": horizon}, "test")
        best = camera.fit(pairs, restarts=24)["best"]
        self.assertLess(best["rms"], 0.5)

    def test_a_flat_front_square_on_is_not_good_until_a_far_edge_settles_it(self):
        """Points in one plane seen square on leave distance and lens trading off: the spread says so. A known far edge
        (a tower's side showing past its front) pins the distance."""
        from bldg import camera
        model = {"at": [60, 10, 1.6], "look": [20, 10, 1.6], "fov": 40, "size_px": [1600, 1200]}
        cam = camera.from_model(model)
        front = [[20, y, z] for y in (0, 6, 14, 20) for z in (0, 9)] + [[20, 10, 12]]
        uv, _ = camera.project(cam, front)
        raw = {"size_px": [1600, 1200], "points": [{"px": list(p), "at": a} for p, a in zip(uv.tolist(), front)], "eye": 1.6, "level": True}
        flat = camera.fit(camera.read_pairs(raw, "test"), restarts=16)
        self.assertEqual(camera.quality(flat)[0], "rough")
        self.assertTrue("uncertain" in camera.quality(flat)[1] or "nearly as well" in camera.quality(flat)[1])
        side = camera.project(cam, [[14, 20, 2], [14, 20, 12]])[0]  # the far corner of a block 6 m deep behind the front's north end
        raw["lines"] = [{"px": side.tolist(), "dir": "z", "at": [14, 20, 5]}]
        settled = camera.fit(camera.read_pairs(raw, "test"), restarts=16)
        self.assertLess(settled["best"]["eye_sd_m"], 0.05 * settled["best"]["reach_m"])
        self.assertLess(np.linalg.norm(settled["best"]["cam"]["eye"] - cam["eye"]), 1.0)

    def test_render_plan_warps_into_the_photo(self):
        """The warp sends each photo pixel to where its ray falls in the centered, unrolled render."""
        from bldg import camera
        model = {"at": [0, 0, 1.6], "look": [10, 0, 1.6], "fov": 50, "size_px": [900, 1200], "shift": [0.05, 0.3], "roll_deg": 4}
        plan = camera.render_plan(model, out_height=1200)
        cam = camera.from_model(model)
        flat = {**cam, "roll": 0.0, "cx": plan["render"][0] / 2, "cy": plan["render"][1] / 2,
                "F": plan["render"][1] / 2 / math.tan(math.radians(plan["fov"]) / 2)}
        a, b, c, d, e, f = plan["affine"]
        for point in ([12, 3, 6], [9, -2, 0], [20, 1, 14]):
            (u, v), = camera.project(cam, [point])[0]
            (U, V), = camera.project(flat, [point])[0]
            self.assertAlmostEqual(a * u + b * v + c, U, delta=0.5)
            self.assertAlmostEqual(d * u + e * v + f, V, delta=0.5)
        plain = camera.render_plan({"at": [0, 0, 1], "look": [1, 0, 1], "fov": 40, "size_px": [1600, 1200]}, out_height=1200)
        self.assertAlmostEqual(plain["fov"], 40, delta=0.1)


@unittest.skipIf(np is None, "needs numpy")
class Geometry(unittest.TestCase):
    def mesh(self, parts):
        from bldg.geometry import Mesh
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "m.glb"
            path.write_bytes(glb(parts))
            return Mesh.load(path)

    def test_rays_inside_a_solid_and_hidden_points(self):
        from bldg import geometry
        m = self.mesh([("block", 1900, None, box(0, 0, 0, 10, 10, 6))])
        self.assertGreater(geometry.enclosed(m, [5, 5, 3])["inside_solid"], 0.9)
        self.assertEqual(geometry.enclosed(m, [20, 5, 3])["inside_solid"], 0)
        self.assertTrue(geometry.hidden(m, [20, 5, 3], [-1, 5, 3]))
        self.assertFalse(geometry.hidden(m, [20, 5, 3], [10, 5, 3]))
        self.assertEqual(len(m.alive(1850).tris), 0)


@unittest.skipIf(np is None, "needs numpy")
class Closed(unittest.TestCase):
    def find(self, parts, rooms=(), roofless=()):
        from bldg import closed
        d = {"building": {"interior": {"eye": [5, 5, 1.6], "target": [0, 5, 2], "walk": [[1, 1], [9, 9]], "roofless": list(roofless)}}, "components": list(rooms)}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "m.glb"
            path.write_bytes(glb(parts))
            return closed.find(path, d)

    @staticmethod
    def hall(roof=True, start=1900, roof_to=None):
        """A 10 x 10 m hall, walls 0.3 thick, 5 m high, and a roof slab that may be missing or end."""
        walls = [("south", start, None, box(0, 0, 0, 10, 0.3, 5)), ("north", start, None, box(0, 9.7, 0, 10, 10, 5)),
                 ("west", start, None, box(0, 0.3, 0, 0.3, 9.7, 5)), ("east", start, None, box(9.7, 0.3, 0, 10, 9.7, 5))]
        return walls + ([("roof", start, roof_to, box(-0.2, -0.2, 5, 10.2, 10.2, 5.3))] if roof else [])

    def test_a_closed_hall_passes(self):
        found, stats = self.find(self.hall())
        self.assertEqual(found, [])
        self.assertGreater(stats["points"], 0)

    def test_a_hall_without_roof_fails(self):
        found, _ = self.find(self.hall(roof=False))
        self.assertTrue(found)
        self.assertGreater(found[0]["at"][2], 4)

    def test_a_slot_between_wall_and_roof_is_found(self):
        parts = self.hall()
        parts[-1] = ("roof", 1900, None, box(-0.2, 1.5, 5, 10.2, 10.2, 5.3))  # the roof stops 1.2 m short of the south wall
        found, _ = self.find(parts)
        self.assertTrue(found)
        self.assertTrue(all(f["at"][1] < 3 for f in found))

    def test_only_the_years_it_is_open(self):
        parts = self.hall(roof_to=1950) + [("new-roof", 1960, None, box(-0.2, -0.2, 5, 10.2, 10.2, 5.3))]
        found, _ = self.find(parts)
        self.assertEqual(sorted({y for f in found for y in f["years"]}), [1950])

    def test_a_declared_ruin_is_left_out_only_in_its_years(self):
        parts = self.hall(roof_to=1950) + [("new-roof", 1960, None, box(-0.2, -0.2, 5, 10.2, 10.2, 5.3))]
        self.assertEqual(self.find(parts, roofless=[{"valid_from": 1950, "valid_to": 1960}])[0], [])
        self.assertTrue(self.find(parts, roofless=[{"valid_from": 1960, "valid_to": 1970}])[0])

    def test_room_parts_are_spaces(self):
        room = {"id": "chapel", "generator": "room", "params": {"width": 10, "depth": 10, "height": 5, "thickness": 0.3}, "position": [20, 0, 0],
                "valid_from": 1900, "valid_to": None}
        parts = [(n, s, e, [(m, [(x + 20, y, z) for x, y, z in q]) for m, q in faces]) for n, s, e, faces in self.hall(roof=False)]
        found, _ = self.find(self.hall() + parts, rooms=[room])
        self.assertTrue(found)
        self.assertEqual({f["space"] for f in found}, {"room chapel"})


@unittest.skipIf(np is None or cv2 is None, "needs numpy, OpenCV and Pillow")
class VanishingPoints(unittest.TestCase):
    def test_finds_horizon_fov_and_eye_height(self):
        from bldg import camera, vp
        model = {"at": [35, -28, 1.6], "look": [10, 5, 5], "fov": 55, "size_px": [1600, 1200]}
        cam = camera.from_model(model)
        img = Image.new("RGB", (1600, 1200), (205, 205, 205))
        d = ImageDraw.Draw(img)
        edges = [([x, 0, 0], [x, 0, 10]) for x in (0, 7, 13, 20)] + [([20, y, 0], [20, y, 10]) for y in (6, 12)]
        edges += [([0.5, 0, z], [6.5, 0, z]) for z in (2, 5, 8)] + [([13.5, 0, z], [19.5, 0, z]) for z in (2, 5, 8)]
        edges += [([20, 0.5, z], [20, 5.5, z]) for z in (2, 5, 8)] + [([20, 6.5, z], [20, 11.5, z]) for z in (2, 5, 8)]
        for a, b in edges:
            (p, q), _ = camera.project(cam, [a, b])
            d.line([tuple(p), tuple(q)], fill=(25, 25, 25), width=3)
        foot, head = camera.project(cam, [[20, 0, 0], [20, 0, 10]])[0]
        result = vp.analyse(img, refs=[(*foot, *head, 10.0)])
        h = camera.horizon(cam)
        true_y = -(h[0] * 800 + h[2]) / h[1]
        (x0, y0), (x1, y1) = result["horizon"]
        self.assertAlmostEqual(y0 + (y1 - y0) * (800 - x0) / (x1 - x0), true_y, delta=8)
        self.assertAlmostEqual(result["fov_deg"], 55, delta=3)
        self.assertAlmostEqual(result["eye_m"][0], 1.6, delta=0.3)
        self.assertFalse(result["level"])
        self.assertEqual([f["kind"] for f in result["families"]].count("vertical"), 1)


class FitFilesAndViews(unittest.TestCase):
    def test_fit_files_are_not_records(self):
        from bldg import data
        with tempfile.TemporaryDirectory() as repo:
            folder = Path(repo) / "data/buildings/x"
            (folder / "sources").mkdir(parents=True)
            (folder / "building.json").write_text("{}")
            (folder / "sources/s1.json").write_text(json.dumps({"id": "s1"}))
            (folder / "sources/s1.fit.json").write_text(json.dumps({"size_px": [10, 10], "points": []}))
            self.assertEqual([s["id"] for s in data.load("x", repo)["sources"]], ["s1"])

    def test_overlays_draw_rough_cameras_by_default(self):
        from bldg import shots
        def source(name, **model):
            return {"id": name, "view": {"model": {"at": [0, 0, 1], "look": [1, 0, 1], "fov": 50, **model}}}
        size = [1000, 800]
        sources = [source("weak", quality="rough", residual_px=9, size_px=size), source("hand"), {"id": "text"},
                   source("close", quality="rough", residual_px=2, size_px=size), source("best", quality="good", residual_px=3, size_px=size)]
        ids = lambda *a, **k: [s["id"] for s in shots.choose(sources, *a, **k)]
        self.assertEqual(ids(), ["best", "close", "weak"])
        self.assertEqual(ids(good_only=True), ["best"])
        self.assertEqual(ids(["hand", "text"]), ["hand"])
        self.assertIn("weak", shots.trust(sources[0]["view"]["model"]))
        self.assertIn("not fitted", shots.trust(sources[1]["view"]["model"]))

    def test_view_model_fit_fields(self):
        from test_validate import sample
        view = {"lat": 34.1, "lon": -118.1, "heading_deg": 90, "shows": "front", "model": {"at": [1, 2, 1.6], "look": [5, 2, 1.6], "fov": 50}}
        d = sample()
        d["sources"][0]["view"] = view
        good = dict(view["model"], shift=[0, 0.3], size_px=[1200, 1600], residual_px=2.4, quality="good", roll_deg=1.5)
        for model, ok in ((good, True), (dict(good, quality="great"), False), (dict(good, shift=[0, 3]), False),
                          ({k: v for k, v in good.items() if k != "size_px"}, False), (dict(good, size_px=[1.5, 2]), False)):
            view["model"] = model
            self.assertEqual(not [e for e in validate(d)[0] if e["rule"] == "view"], ok, model)


class Photos(unittest.TestCase):
    def test_links_that_end_alike_stay_apart(self):
        import io
        from unittest import mock
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("needs Pillow")
        from bldg import cli

        def open_link(req, timeout=0):
            data = io.BytesIO()
            Image.new("RGB", (4, 4), (255, 0, 0) if "/one/" in req.full_url else (0, 0, 255)).save(data, "PNG")
            return io.BytesIO(data.getvalue())

        with tempfile.TemporaryDirectory() as tmp, mock.patch("tempfile.gettempdir", return_value=tmp), \
                mock.patch.object(cli.links, "public_host"), mock.patch("urllib.request.build_opener") as opener:
            opener.return_value.open = open_link
            one, _ = cli.fetch_image("https://example.org/one/default.jpg", "x")
            two, _ = cli.fetch_image("https://example.org/two/default.jpg", "x")
        self.assertEqual((one.getpixel((0, 0)), two.getpixel((0, 0))), ((255, 0, 0), (0, 0, 255)))


if __name__ == "__main__":
    unittest.main()
