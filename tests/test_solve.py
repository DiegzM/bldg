"""Run from the repo root: python3 -m unittest discover tests  (the solve tests need numpy and scipy)"""
import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import numpy as np
    import scipy  # noqa: F401
except ImportError:
    np = None

from bldg import cli, data  # noqa: E402
from bldg.data import BldgError  # noqa: E402
from test_overlaps import glb  # noqa: E402

# A house 12 x 8 m known in plan; its eave, ridge, chimney top and a porch's depth and height are to be found.
TRUE = {"eave": 5.2, "ridge": 8.4, "stack": 10.1, "deep": 2.6, "porch": 3.1}
START = {"eave": 4, "ridge": 7, "stack": 9, "deep": 2, "porch": 2.5}
POINTS = {"sw foot": [0, 0, 0], "se foot": [12, 0, 0], "ne foot": [12, 8, 0], "nw foot": [0, 8, 0], "sw eave": [0, 0, "eave"], "se eave": [12, 0, "eave"],
          "ne eave": [12, 8, "eave"], "nw eave": [0, 8, "eave"], "west ridge": [0, 4, "ridge"], "east ridge": [12, 4, "ridge"], "stack a": [3, 4, "stack"],
          "stack b": [4, 4, "stack"], "porch w": [4, "0 - deep", "porch"], "porch e": [8, "-deep", "porch"], "porch foot": [8, "-deep", 0]}
CAMERAS = {"south-west": [-14, -16, 1.6], "south-east": [27, -15, 1.7], "south": [7, -22, 1.6], "high": [22, -18, 12]}


def rooted(function, repo):
    """A data function that looks in another repo folder."""
    return lambda building_id=None, repo=repo: function(building_id, repo)


def at(name, values=TRUE):
    from bldg import solve
    return [c + sum(f * values[n] for n, f in terms.items()) for c, terms in (solve.expression(v, values, "test") for v in POINTS[name])]


def house(noise=0.7, stretch=None, check=("high",)):
    """A solve file for the house, its pixels made with known cameras."""
    from bldg import camera
    rng, photos = np.random.default_rng(5), {}
    for sid, eye in CAMERAS.items():
        cam = camera.from_model({"at": eye, "look": [6, 3, 4], "fov": 45, "size_px": [1200, 900]})
        uv = camera.project(cam, [at(n) for n in POINTS])[0] + rng.normal(0, noise, (len(POINTS), 2))
        if stretch and sid not in check:
            uv[:, 1] = 450 + (uv[:, 1] - 450) * stretch
        photos[sid] = {"size_px": [1200, 900], "px": {n: [float(a), float(b)] for n, (a, b) in zip(POINTS, uv)}}
    return {"unknowns": dict(START), "points": copy.deepcopy(POINTS), "photos": photos, "check": list(check)}


@unittest.skipIf(np is None, "needs numpy and scipy")
class Solving(unittest.TestCase):
    def solve(self, raw, **options):
        from bldg import solve
        return solve.solve(solve.read(raw), **{"rounds": 2, "restarts": 8, **options})

    def test_finds_the_sizes_and_tests_them_on_a_held_back_photo(self):
        result = self.solve(house())
        self.assertTrue(result["ok"], result["warnings"])
        for name, true in TRUE.items():
            self.assertAlmostEqual(result["unknowns"][name]["value"], true, delta=0.06, msg=name)
            self.assertLess(result["unknowns"][name]["sd_m"], 0.05)
        self.assertNotIn("high", result["photos"])
        check = result["check"]["high"]
        self.assertLess(check["rms_px"], 3)
        self.assertLess(check["error_m"]["median"], 0.05)
        self.assertLess(abs(check["alone_says"]["ridge"]["off_by_m"]), 0.1)

    def test_a_held_back_photo_shows_a_size_that_is_wrong(self):
        raw = house()
        for name in ("west ridge", "east ridge"):  # the held-back photo saw a ridge 0.6 m higher
            raw["photos"]["high"]["px"][name][1] -= 20
        result = self.solve(raw)
        self.assertAlmostEqual(result["unknowns"]["ridge"]["value"], TRUE["ridge"], delta=0.06)  # it did not pull the answer
        self.assertGreater(result["check"]["high"]["alone_says"]["ridge"]["off_by_m"], 0.3)

    def test_a_held_value_costs_more_when_the_photos_disagree(self):
        free, wrong = self.solve(house()), self.solve(house(), hold={"ridge": 7.4})
        self.assertGreater(wrong["misfit"], 5 * free["misfit"])
        self.assertNotIn("ridge", wrong["unknowns"])

    def test_an_edge_with_no_known_place_along_it_still_gives_its_height(self):
        raw = house()
        raw["points"]["string course"] = [None, 0, "band"]
        raw["unknowns"]["band"] = 2
        from bldg import camera
        for sid, x in (("south-west", (2, 5)), ("south-east", (6, 10)), ("south", (1, 11))):
            cam = camera.from_model({"at": CAMERAS[sid], "look": [6, 3, 4], "fov": 45, "size_px": [1200, 900]})
            raw["photos"][sid]["px"]["string course"] = [[float(v) for v in uv] for uv in camera.project(cam, [[a, 0, 3.7] for a in x])[0]]
        self.assertAlmostEqual(self.solve(raw)["unknowns"]["band"]["value"], 3.7, delta=0.05)

    def test_a_shared_stretch_is_found_and_reported(self):
        raw = house(noise=0.3, stretch=1.1)
        for p in raw["photos"].values():
            p["stretch"] = "same hand"
        for name, px in raw["photos"]["high"]["px"].items():  # the held-back photo is by the same hand
            px[1] = 450 + (px[1] - 450) * 1.1
        result = self.solve(raw)
        self.assertLess(result["check"]["high"]["rms_px"], 3)
        self.assertAlmostEqual(result["photos"]["south"]["stretch"], 1.1, delta=0.02)
        self.assertAlmostEqual(result["unknowns"]["ridge"]["value"], TRUE["ridge"], delta=0.15)
        self.assertTrue(any("10% too tall" in w for w in result["warnings"]))

    def test_says_what_the_photos_cannot_fix(self):
        raw = house()
        raw["unknowns"]["slack"] = 0
        raw["points"]["porch w"] = [4, "-deep", "porch + slack"]
        raw["points"]["porch e"] = [8, "-deep", "porch + slack"]  # only their sum shows
        result = self.solve(raw)
        self.assertFalse(result["ok"])
        self.assertIsNone(result["unknowns"]["slack"]["sd_m"])
        self.assertIsNone(result["unknowns"]["porch"]["sd_m"])
        self.assertIsNotNone(result["unknowns"]["ridge"]["sd_m"])
        raw["unknowns"]["slack"] = {"start": 0, "near": [0, 0.01]}  # another witness settles it
        self.assertAlmostEqual(self.solve(raw)["unknowns"]["porch"]["value"], TRUE["porch"], delta=0.1)

    def test_bad_files_say_what_to_fix(self):
        from bldg import solve

        def change(**fields):
            return {**house(), **fields}
        lost = house()
        lost["photos"]["south"]["px"]["no such point"] = [1, 1]
        for raw in ([], change(colour=1), change(unknowns={**START, "ridge": "high"}), change(points={**POINTS, "sw eave": [0, 0, "eaves"]}),
                    change(points={**POINTS, "sw eave": [None, None, 3]}), change(points={**POINTS, "sw eave": [0, 0, "eave eave"]}), change(check=["nobody"]), lost):
            with self.assertRaises(BldgError) as caught:
                solve.read(raw)
            self.assertTrue(caught.exception.fix)
        for raw in (change(unknowns={**START, "unread": 1}), change(check=["south", "south-west", "south-east"])):
            with self.assertRaises(BldgError):
                self.solve(raw)

    def test_command_from_start_to_pairs_files(self):
        """--start takes the pairs files over; --write-fits gives the solved points back, leaving their other fields."""
        def run(*argv):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as done:
                cli.main(["solve", *argv, "--building", "house"])
            return done.exception.code, json.loads(out.getvalue())
        raw = house()
        with tempfile.TemporaryDirectory() as tmp, mock.patch.multiple(data, REPO=Path(tmp), **{
                f: rooted(getattr(data, f), Path(tmp)) for f in ("load", "data_dir", "resolve")}):
            folder = Path(tmp) / "data/buildings/house"
            data.write_json(folder / "building.json", data.scaffold("house", "House", "1 Main St")["building"])
            for s in CAMERAS:
                data.write_json(folder / "sources" / f"{s}.json", {"id": s, "url": f"https://example.org/{s}", "title": s, "kind": "photograph", "status": "ok"})
            for sid, p in raw["photos"].items():
                guess = [{"px": px, "at": at(n, START), "what": n} for n, px in p["px"].items()]
                data.write_json(folder / "sources" / f"{sid}.fit.json", {"image": f"https://example.org/{sid}.jpg", "size_px": p["size_px"], "points": guess})
            code, began = run("house-front", "--start", "south-west,south-east,south", "--check", "high")
            self.assertEqual(code, 0, began)
            path = folder / "solves/house-front.json"
            started = json.loads(path.read_text())
            self.assertEqual(started["check"], ["high"])
            self.assertEqual(set(started["points"]), set(POINTS))  # one point per description, shared by the photos
            data.write_json(path, {**started, "unknowns": START, "points": POINTS})
            code, result = run("house-front", "--write-fits", "--rounds", "1")
            self.assertEqual(code, 0, result)
            fit = json.loads((folder / "sources/south.fit.json").read_text())
            self.assertEqual(fit["image"], "https://example.org/south.jpg")
            ridge = next(p["at"][2] for p in fit["points"] if p["what"] == "west ridge")
            self.assertAlmostEqual(ridge, TRUE["ridge"], delta=0.06)
            code, held = run("house-front", "--hold", "ridge=7", "--rounds", "1")
            self.assertGreater(held["misfit"], held["free_misfit"])


class Weight(unittest.TestCase):
    def test_a_heavy_model_names_its_heaviest_part(self):
        with tempfile.TemporaryDirectory() as tmp:
            quad = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
            path = Path(tmp) / "timeline.glb"
            path.write_bytes(glb([("steps", 1900, None, [("wall", quad)]), ("lanterns", 1900, None, [("wall", quad)] * 200)]))
            self.assertIsNone(cli.weight_warning(path))
            self.assertIn("Heaviest parts: lanterns", cli.weight_warning(path, limit_mb=0.001))


if __name__ == "__main__":
    unittest.main()
