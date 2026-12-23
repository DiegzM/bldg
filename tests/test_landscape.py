"""The ground around a building: python3 -m unittest discover tests"""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bldg import data, landscape as G  # noqa: E402

try:
    import numpy as np
except ImportError:
    np = None
try:
    import scipy  # noqa: F401
except ImportError:
    scipy = None

PLACE = {"lat": 41.89, "lon": 12.49, "bearing_deg": 19.6}


@unittest.skipUnless(np and scipy, "needs numpy and scipy")
class Nature(unittest.TestCase):
    def test_a_cutting_is_bridged_and_a_valley_kept(self):
        f, levels = G.Frame(PLACE, 0.0), []
        for k in range(G.LEVELS):
            x, y = G.axes(k)
            z = 0.02 * x - 12 * np.exp(-((x - 60) / 60) ** 2)  # a slope with a valley along y
            levels.append((z - 8.0 * (np.abs(y - 40) < 15), np.zeros(x.shape)))  # and a cutting along x
        lat, lon, _ = f.to_earth(np.array([-3000.0, 3000.0]), np.array([40.0, 40.0]), np.zeros(2))
        works = [{"what": "a road", "along": [[[lat[0], lon[0]], [lat[1], lon[1]]]], "width_m": 60, "sources": ["s"]}]
        out = G._nature_again(levels, works, f)
        x, y = G.axes(0)
        want = 0.02 * x - 12 * np.exp(-((x - 60) / 60) ** 2)
        self.assertLess(np.abs(out[0][0] - want).max(), 2.5)  # was 8
        far = np.abs(y - 40) > 32
        np.testing.assert_array_equal(out[0][0][far], levels[0][0][far])

    def test_water_follows_the_low_ground(self):
        x, y = G.axes(0)
        z = np.where(np.abs(y) < 30, -6.0, 0.0)
        wet = G._shore(z, (np.abs(y - 12) < 30).astype(float), G.CELL)  # the coarse mask lies on the bank
        self.assertEqual(wet[(y > 32)].max(), 0)
        self.assertEqual(wet[(np.abs(y) < 25)].min(), 1)


@unittest.skipUnless(np, "needs numpy")
class Frame(unittest.TestCase):
    def test_there_and_back_on_the_model_axes(self):
        f = G.Frame(PLACE, 23.5)
        x, y, z = np.array([0.0, 300.0, -90000.0]), np.array([0.0, -40.0, 60000.0]), np.array([0.0, 5.0, -700.0])
        lat, lon, h = f.to_earth(x, y, z)
        self.assertAlmostEqual(h[0], 23.5, 4)
        for a, b in zip(f.to_model(lat, lon, h), (x, y, z)):
            np.testing.assert_allclose(a, b, atol=0.002)
        north = f.to_earth(np.array(0.0), np.array(100.0), np.array(0.0))  # +Y points along the bearing, clockwise from north
        east = (north[1] - 12.49) * math.cos(math.radians(41.89))
        self.assertAlmostEqual(math.degrees(math.atan2(east, north[0] - 41.89)), 19.6, delta=0.1)

    def test_a_level_sea_curves_away(self):
        z, _, _ = G.Frame(PLACE, 0).heights(np.array([0.0, 100000.0]), np.array([0.0, 0.0]), lambda lat, lon: np.zeros(lat.shape))
        self.assertAlmostEqual(z[0], 0, 3)
        self.assertAlmostEqual(z[1], -784, delta=4)


@unittest.skipUnless(np, "needs numpy")
class File(unittest.TestCase):
    def test_heights_and_other_years_come_back(self):
        rng = np.random.default_rng(1)
        n = G.CELLS + 1 + 2 * G.APRON
        x, y = np.meshgrid(np.arange(n), np.arange(n))
        first = [np.sin(x / 40) * 20 * (k + 1) + y * 0.3 - 700 * (k == 9) + rng.normal(0, 0.2, (n, n)) for k in range(G.LEVELS)]
        later = [z.copy() for z in first]
        later[0][100:140, 90:200] = -3.0
        levels = [(z, np.zeros((n, n), np.float32)) for z in first]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "landscape.glb"
            G.write(path, levels, [(80, first), (1500, later)], {"key": "k"})
            info, states = G.read(path)
        self.assertEqual((info["format"], info["key"], list(states)), (G.FORMAT, "k", [80, 1500]))
        for k in range(G.LEVELS):
            self.assertLessEqual(np.abs(states[80][k] - first[k]).max(), G.step_of(k) / 2 + 1e-6)
            self.assertLessEqual(np.abs(states[1500][k] - later[k]).max(), G.step_of(k) + 1e-6)

    def test_high_mountains_near_the_building_come_back(self):
        """A height is kept in 16 bits: 700 m above the origin once came back 1090 m too low, a trench round the castle."""
        n = G.CELLS + 1 + 2 * G.APRON
        x, y = np.meshgrid(np.arange(n), np.arange(n))
        first = [700.0 - x * 0.5 - y * 0.25 for _ in range(G.LEVELS)]
        first[3] = first[3] - 1500  # and as far below
        later = [z.copy() for z in first]
        later[1][20:60, 30:90] += 5.0
        levels = [(z, np.zeros((n, n), np.float32)) for z in first]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "landscape.glb"
            G.write(path, levels, [(80, first), (1500, later)], {"key": "k"})
            info, states = G.read(path)
        for k in range(G.LEVELS):
            step = info["grids"][k]["step"]
            self.assertLess(step, G.step_of(k) + 0.05)
            self.assertLessEqual(np.abs(states[80][k] - first[k]).max(), step / 2 + 1e-6)
            self.assertLessEqual(np.abs(states[1500][k] - later[k]).max(), step + 1e-6)

    def test_the_viewer_reads_the_same_format(self):
        js = (Path(__file__).resolve().parents[1] / "viewer/landscape.js").read_text()
        self.assertIn(f"const FORMAT = {G.FORMAT};", js)


@unittest.skipUnless(np and scipy, "needs numpy and scipy")
class Shape(unittest.TestCase):
    def box(self, x0, y0, x1, y1, z0, z1):
        p = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        faces = [(0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
        return [[p[i] for i in f] for f in faces]

    def foot(self, *parts):
        from bldg.geometry import Mesh
        tris, part, names = [], [], []
        for n, (box, extras) in enumerate(parts):
            t = self.box(*box)
            tris += t
            part += [n] * len(t)
            names.append((f"p{n}", extras))
        return G.Foot(Mesh(np.array(tris, float), np.array(part), np.zeros(len(tris), int), names, []))

    def levels(self, slope=0.0, up=0.0):
        out = []
        for k in range(G.LEVELS):
            x, y = G.axes(k)
            out.append((x * slope + up, np.zeros(x.shape, np.float32)))
        return out

    def ground(self, z, x, y):
        return float(G._sample(z, *G._cols(np.array([float(x)]), np.array([float(y)]), 0))[0])

    def test_with_no_record_the_footprint_is_level_and_runs_out(self):
        foot = self.foot(((0, 0, 20, 10, 0, 8), {"valid_from": 1900}))
        z = G.fit(self.levels(up=2.0), G.default_records(), foot, 1950)[0]
        self.assertAlmostEqual(self.ground(z, 10, 5), 0, 2)
        self.assertAlmostEqual(self.ground(z, 100, 5), 2, 2)
        between = self.ground(z, 27, 5)
        self.assertTrue(0.1 < between < 1.9, between)

    def test_records_hold_for_their_years(self):
        foot = self.foot(((0, 0, 20, 10, 0, 8), {"valid_from": 1900}))
        records = [{"outline": [[-50, -50], [50, -50], [50, 50], [-50, 50]], "z": -1.0, "blend_m": 5, "valid_from": 1900, "valid_to": 1920, "claim": "c"},
                   {"outline": "footprint", "z": 0, "claim": "c"}]
        early, late = (G.fit(self.levels(), records, foot, y)[0] for y in (1910, 1930))
        self.assertAlmostEqual(self.ground(early, 45, 45), -1, 2)
        self.assertAlmostEqual(self.ground(late, 45, 45), 0, 2)

    def test_spot_heights_shift_the_ground_and_keep_its_relief(self):
        foot = self.foot(((0, 0, 4, 4, 0, 8), {"valid_from": 1900}))
        record = {"outline": [[-80, -80], [80, -80], [80, 80], [-80, 80]], "points": [[-60, 0, -3.0], [60, 0, 9.0]], "keep_relief": True, "claim": "c"}
        z = G.shape(record, *G.axes(0), self.levels(slope=0.1)[0][0], foot, lambda x, y: x * 0.1)
        self.assertAlmostEqual(self.ground(z, -60, 0), -3, 1)
        self.assertAlmostEqual(self.ground(z, -50, 0), -2, 1)

    def test_what_hangs_and_what_floats(self):
        foot = self.foot(((0, 0, 20, 10, 0.3, 8), {"valid_from": 1900}), ((40, 0, 44, 4, 5, 6), {"valid_from": 1950}))
        low = foot.lowest(1900)
        small, loose = G.hanging(low, np.zeros(low.shape))
        self.assertTrue(small.any())
        fixed = G.fit(self.levels(), [], foot, 1900)[0]
        fx, fy = foot.xy()
        small, loose = G.hanging(low, G._sample(fixed, *G._cols(fx, fy, 0)))
        self.assertFalse(small.any())
        _, loose = G.hanging(foot.lowest(1950), np.zeros(low.shape))
        self.assertTrue(loose[(fx > 40.5) & (fx < 43.5) & (fy > 0.5) & (fy < 3.5)].all())


@unittest.skipUnless(np and scipy, "needs numpy and scipy")
class Reach(unittest.TestCase):
    def test_a_long_building_is_measured_past_the_finest_grid(self):
        size = G.CELLS + 1 + 2 * G.APRON
        grids = [np.full((size, size), 1.0), np.full((size, size), 2.0)]
        got = G._finest(grids, np.array([0.0, 230.0]), np.array([0.0, 0.0]))
        self.assertEqual(list(got), [1.0, 2.0])


class Site(unittest.TestCase):
    def test_a_published_site_carries_the_landscape(self):
        from bldg import cli
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(data, "REPO", Path(tmp)), \
                mock.patch.object(data, "out_dir", lambda b, repo=None: Path(tmp) / "out" / b), mock.patch.object(data, "data_dir", lambda b, repo=None: Path(tmp) / "data/buildings" / b), \
                mock.patch.object(data, "buildings", lambda repo=None: ["with", "without"]), mock.patch.object(cli, "write_index", lambda: None):
            (Path(tmp) / "viewer").mkdir()
            (Path(tmp) / "viewer/config.js").write_text("")
            for b in ("with", "without"):
                (Path(tmp) / "out" / b).mkdir(parents=True)
                (Path(tmp) / "data/buildings" / b).mkdir(parents=True)
                (Path(tmp) / "data/buildings" / b / "building.json").write_text("{}")
                for name in ("data.json", "manifest.json", "timeline.glb"):
                    (Path(tmp) / "out" / b / name).write_text(json.dumps({}))
            (Path(tmp) / "out/with/landscape.glb").write_bytes(b"glTF")
            cli.make_site()
            self.assertTrue((Path(tmp) / "bucket/with/landscape.glb").exists())
            self.assertTrue((Path(tmp) / "site/out/with/landscape.glb").exists())
            self.assertFalse((Path(tmp) / "bucket/without/landscape.glb").exists())


if __name__ == "__main__":
    unittest.main()
