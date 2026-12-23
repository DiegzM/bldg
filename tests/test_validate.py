"""Run from the repo root: python3 -m unittest discover tests"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bldg.data import (BUILDING_FIELDS, CLAIM_FIELDS, COMPONENT_FIELDS, ELEVATION_FIELDS, GROUND_FIELDS, LANDSCAPE_FIELDS, LOCATION_FIELDS, SCHEMA_VERSION, SOURCE_FIELDS, BldgError, alive, buildings, data_dir, data_hash, latest_year, load, resolved, save_records, scaffold, valid_id, write_json)  # noqa: E402
from bldg.links import check  # noqa: E402
from bldg.surfaces import SURFACES  # noqa: E402
from bldg.validate import validate  # noqa: E402


def sample(**claim):
    """A tiny valid building; keyword arguments change its one claim."""
    return {
        "building": scaffold("x", "X", "1 Main St")["building"],
        "sources": [{"id": s, "url": "https://example.org/" + s, "title": "Source " + s, "kind": "record", "status": "ok"} for s in ("s1", "s2")],
        "claims": [{"id": "c1", "attribute": "built", "value": "1888", "level": "documented", "sources": ["s1"], **claim},
                   {"id": "c-finish", "attribute": "finish.walls", "value": "clapboard", "level": "documented", "sources": ["s1"]}],
        "components": [{"id": "walls", "name": "Walls", "generator": "volume", "params": {"width": 5, "depth": 5, "height": 3},
                        "position": [0, 0, 0], "valid_from": 1888, "valid_to": None, "claims": ["c1", "c-finish"],
                        "finish": {"claim": "c-finish"}, "replaces": None}]}


def rules(data):
    return {e["rule"] for e in validate(data)[0]}


class ValidatorRules(unittest.TestCase):
    def test_good_data_passes(self):
        self.assertEqual(validate(sample())[0], [])
        for name in buildings():
            self.assertEqual(validate(load(name))[0], [], name)

    def test_each_level_needs_its_evidence(self):
        bad = [dict(level="documented", sources=[]),
               dict(level="bracketed", sources=["s1"], value="1901-1912"),
               dict(level="bracketed", sources=["s1", "s2"], value="around 1900"),
               dict(level="inferred", method=None),
               dict(level="inferred", method="because", sources=[]),
               dict(level="guessed", sources=[]),
               dict(level="certain")]
        good = [dict(level="bracketed", sources=["s1", "s2"], value="1901-1912"),
                dict(level="inferred", method="scaled off the drawing"),
                dict(level="guessed", sources=[], method="typical 1880s cottage")]
        for claim in bad:
            self.assertEqual(rules(sample(**claim)), {"level"}, claim)
        for claim in good:
            self.assertEqual(rules(sample(**claim)), set(), claim)

    def test_documented_cannot_rest_on_guesses(self):
        d = sample(derived_from=["g"])
        d["claims"].append({"id": "g", "attribute": "a", "value": 1, "level": "guessed", "method": "prior", "sources": []})
        self.assertEqual(rules(d), {"level"})

    def test_broken_references_and_duplicate_ids(self):
        self.assertEqual(rules(sample(sources=["nope"])), {"refs"})
        d = sample()
        d["claims"].append(dict(d["claims"][0]))
        self.assertEqual(rules(d), {"ids"})

    def test_view_says_where_a_photo_was_taken(self):
        good = {"lat": 34.15, "lon": -118.15, "heading_deg": 270, "shows": "east front", "approximate": True}
        d = sample()
        d["sources"][0]["view"] = good
        self.assertEqual(validate(d)[0], [])
        for bad in ("east", {**good, "lat": 134}, {**good, "heading_deg": "west"}, {**good, "shows": ""},
                    {**good, "approximate": "yes"}, {**good, "zoom": 2}, {"lat": 34.15, "lon": -118.15}):
            d["sources"][0]["view"] = bad
            self.assertEqual(rules(d), {"view"}, bad)

    def test_dead_sources_do_not_count(self):
        d = sample()
        d["sources"][0]["status"] = "dead"
        self.assertEqual(rules(d), {"dead"})
        d["claims"][0]["derived_from"] = ["c2"]  # reasoning does not replace a documented claim's source
        d["claims"].append({"id": "c2", "attribute": "a", "value": 1, "level": "documented", "sources": ["s2"]})
        self.assertEqual(rules(d), {"dead"})

    def test_replacement_happens_in_one_year(self):
        d = sample()
        d["components"].append({**d["components"][0], "id": "new", "valid_from": 1925, "replaces": "walls"})
        self.assertEqual(rules(d), {"replaces"})
        d["components"][0]["valid_to"] = 1925
        self.assertEqual(rules(d), set())
        self.assertEqual([[alive(c, y) for c in d["components"]] for y in (1924, 1925)], [[True, False], [False, True]])

    def test_a_roofless_ruin_needs_its_claim(self):
        for entry, expected in (({"valid_from": 1890, "valid_to": 1896, "claim": "c1"}, set()), ({"valid_from": 1890, "valid_to": 1896, "claim": "none"}, {"refs"}),
                                ({"valid_from": 1896, "valid_to": 1890, "claim": "c1"}, {"building"}), ({"valid_from": 1890}, {"building"})):
            d = sample()
            d["building"]["interior"] = {"eye": [1, 1, 1.6], "target": [2, 2, 2], "walk": [[1, 1], [4, 4]], "roofless": [entry]}
            self.assertEqual(rules(d), expected, entry)

    def test_a_building_that_is_gone_ends(self):
        self.assertEqual(latest_year([{"valid_to": 1950}, {"valid_to": 2008}]), 2007)
        self.assertGreater(latest_year([{"valid_to": 1950}, {"valid_to": None}]), 2025)

    def test_only_building_parts(self):
        for generator, feature, expected in (("ground_plane", "building", {"parts-only"}), ("planting", "building", {"parts-only"}),
                                             ("volume", "garden", {"parts-only"}), ("planting", "garden", set())):
            d = sample()
            params = {"width": 5, "depth": 5, **({"height": 3} if generator == "volume" else {})}
            d["components"][0].update(generator=generator, feature=feature, params=params)
            self.assertEqual(rules(d), expected, (generator, feature))

    def test_params_must_fit_the_generator(self):
        d = sample()
        d["components"][0]["params"] = {"width": 5, "depth": 5, "hieght": 3}
        self.assertEqual(rules(d), {"params"})
        for bad in ("5.5", None, 0, -1, float("nan"), {"clam": "c1"}, [{"claim": "c1"}]):
            d["components"][0]["params"] = {"width": bad, "depth": 5, "height": 3}
            self.assertEqual(rules(d), {"params"}, bad)

    def test_wrong_types_are_errors_not_crashes(self):
        for field, bad in (("id", ["c1"]), ("level", ["documented"]), ("sources", [["s1"]]), ("derived_from", [{}]), ("sources", "s1")):
            self.assertIn("refs", rules(sample(**{field: bad})), (field, bad))

    def test_a_param_can_take_its_number_from_a_cited_claim(self):
        d = sample(value=3.5)
        d["components"][0]["params"]["height"] = {"claim": "c1"}
        self.assertEqual(rules(d), set())
        self.assertEqual(resolved(d["components"][0], {"c1": d["claims"][0]})[0]["height"], 3.5)
        d["claims"][0]["value"] = "tall"
        self.assertEqual(rules(d), {"params"})
        d["components"][0]["params"]["height"] = {"claim": "c2"}
        self.assertEqual(rules(d), {"params"})


class Finish(unittest.TestCase):
    def wall(self, value="brick", **component):
        d = sample()
        d["claims"][1]["value"] = value
        d["components"][0].update(component)
        return d

    def test_a_wall_without_a_finish_warns(self):
        errors, warnings = validate(self.wall(finish=None))
        self.assertEqual((errors, [w["rule"] for w in warnings if w["rule"] == "finish"]), ([], ["finish"]))

    def test_finish_and_color_need_a_cited_usable_claim(self):
        self.assertEqual(rules(self.wall()), set())
        self.assertEqual(rules(self.wall(value="#a8694a", finish=None, color={"claim": "c-finish"})), set())
        for bad in (self.wall(value="gold"), self.wall(finish="brick"), self.wall(claims=["c1"]),
                    self.wall(color={"claim": "c-finish"})):
            self.assertEqual(rules(bad), {"finish"})

    def test_every_surface_draws_a_tile_in_range(self):
        for name, (size, draw) in SURFACES.items():
            self.assertGreater(size, 0, name)
            values = [draw(i / 16 + 0.01, j / 16 + 0.01) for i in range(16) for j in range(16)]
            self.assertTrue(all(0 < v <= 1.15 for v in values), name)


IDENTIFIED = dict(status_today="stands", type="church", place={"city": "Pasadena", "region": "CA", "country": "US"}, summary="A church.",
                  location={"lat": 34.150584, "lon": -118.149616, "bearing_deg": 4.5, "accuracy_m": 2, "origin": "south-west ground corner of the nave",
                            "basis": "matched on aerial imagery", "sources": ["s1"],
                            "elevation": {"height_m": 262.4, "datum": "NAVD88", "accuracy_m": 0.3, "level": "inferred", "basis": "lidar beside the walls", "sources": ["s1"]}})


class Schema(unittest.TestCase):
    def test_unknown_and_missing_fields_are_errors(self):
        for kind, extra in (("claims", "levl"), ("sources", "urls"), ("components", "colour")):
            d = sample()
            d[kind][0][extra] = "x"
            self.assertEqual(rules(d), {"schema"}, kind)
        for kind, key in (("claims", "attribute"), ("sources", "title"), ("components", "claims"), ("components", "valid_from")):
            d = sample()
            del d[kind][0][key]
            self.assertIn("schema", rules(d), (kind, key))
        d = sample()
        d["building"]["colour"] = "red"
        self.assertEqual(rules(d), {"schema"})

    def test_optional_fields_may_be_left_out(self):
        d = sample()
        for key in [k for k, (required, _) in COMPONENT_FIELDS.items() if not required]:
            d["components"][0].pop(key, None)
        d["components"][0].pop("finish", None)
        d["components"][0]["claims"] = ["c1"]
        for key in [k for k, (required, _) in CLAIM_FIELDS.items() if not required and k != "sources"]:
            d["claims"][0].pop(key, None)
        self.assertEqual(rules(d), set())

    def test_the_format_version_must_match_the_code(self):
        for version in (SCHEMA_VERSION + 1, SCHEMA_VERSION - 1, "1"):
            d = sample()
            d["building"]["schema_version"] = version
            self.assertEqual(rules(d), {"schema"}, version)
        self.assertEqual(scaffold("x", "X", "1 Main St")["building"]["schema_version"], SCHEMA_VERSION)

    def test_the_docs_mention_every_field(self):
        docs = {name: (Path(__file__).resolve().parents[1] / name).read_text() for name in ("docs/data-model.md", "AGENTS.md")}
        for table in (BUILDING_FIELDS, LOCATION_FIELDS, ELEVATION_FIELDS, GROUND_FIELDS, LANDSCAPE_FIELDS, SOURCE_FIELDS, CLAIM_FIELDS, COMPONENT_FIELDS):
            for field in table:
                for name, text in docs.items():
                    self.assertIn(field, text, f"{name} never mentions the field '{field}'")


class Identity(unittest.TestCase):
    def test_an_unidentified_building_warns_but_is_valid(self):
        errors, warnings = validate(sample())
        self.assertEqual(errors, [])
        self.assertEqual({w["rule"] for w in warnings}, {"identity", "catalog"})

    def test_bad_status_or_location_is_an_error(self):
        for field, value in (("status_today", "demolished"), ("location", {"lat": "x", "lon": 1}), ("location", "Pasadena")):
            data = sample()
            data["building"][field] = value
            self.assertIn("building", rules(data), (field, value))

    def test_an_identified_building_has_no_identity_warnings(self):
        data = sample()
        data["building"].update(IDENTIFIED)
        self.assertEqual(validate(data), ([], []))

    def test_a_new_building_scaffold_is_valid_and_unidentified(self):
        errors, warnings = validate(scaffold("pasadena-st-andrews", "St. Andrew Catholic Church", "311 N Raymond Ave, Pasadena, CA"))
        self.assertEqual(errors, [])
        self.assertEqual({w["rule"] for w in warnings}, {"identity", "catalog"})

    def building(self, **change):
        data = sample()
        data["building"].update(IDENTIFIED)
        data["building"].update(change)
        return data

    def test_bad_location_numbers_are_errors(self):
        good = IDENTIFIED["location"]
        for bad in ({**good, "lat": 91}, {**good, "lon": -181}, {**good, "bearing_deg": 360}, {**good, "bearing_deg": "north"},
                    {**good, "accuracy_m": 0}, {**good, "sources": ["nope"]}):
            self.assertIn("refs" if bad["sources"] == ["nope"] else "building", {e["rule"] for e in validate(self.building(location=bad))[0]}, bad)

    def test_a_location_must_be_complete_and_exact(self):
        good = IDENTIFIED["location"]
        for key in [k for k, (required, _) in LOCATION_FIELDS.items() if required]:
            self.assertIn("schema", rules(self.building(location={k: v for k, v in good.items() if k != key})), key)
        self.assertIn("schema", rules(self.building(location={**good, "altitude": 3})))  # unknown field
        self.assertIn("building", rules(self.building(location={**good, "sources": []})))
        self.assertIn("building", rules(self.building(location={**good, "origin": " "})))
        warned = lambda **change: {w["rule"] for w in validate(self.building(location={**good, **change}))[1]}  # noqa: E731
        self.assertEqual(warned(elevation=None), {"ground"})  # no landscape yet: a warning, never an error
        self.assertEqual(warned(lat=34.1507), {"identity"})  # 4 decimals is about 11 m
        self.assertEqual(warned(accuracy_m=12), {"identity"})
        self.assertEqual(warned(), set())

    def test_the_height_and_the_ground(self):
        place, up = IDENTIFIED["location"], IDENTIFIED["location"]["elevation"]
        for bad in ({"height_m": "262"}, {"height_m": 9000}, {"accuracy_m": 0}, {"level": "sure"}, {"datum": ""}, {"sources": []}):
            self.assertIn("building", rules(self.building(location={**place, "elevation": {**up, **bad}})), bad)
        self.assertIn("refs", rules(self.building(location={**place, "elevation": {**up, "sources": ["nope"]}})))
        self.assertIn("schema", rules(self.building(location={**place, "elevation": {"height_m": 3}})))
        yard = {"outline": [[0, 0], [9, 0], [9, 9]], "z": 1.5, "claim": "c1"}
        self.assertEqual(rules(self.building(ground=[yard, {"outline": "footprint", "points": [[0, 0, 1]], "keep_relief": True, "valid_from": 1888, "claim": "c1"}], landscape={"dry": 0.4})), set())
        for bad, rule in (({"outline": [[0, 0]]}, "building"), ({"points": [[0, 0, 1]]}, "building"), ({"z": "low"}, "building"), ({"blend_m": 0}, "building"), ({"keep_relief": True}, "building"),
                          ({"claim": "nope"}, "refs"), ({"valid_from": 1900, "valid_to": 1890}, "dates"), ({"depth": 3}, "schema")):
            self.assertIn(rule, rules(self.building(ground=[{**yard, **bad}])), bad)
        self.assertIn("building", rules(self.building(landscape={"height_data": ["my-own"]})))

    def test_search_fields(self):
        self.assertEqual({w["rule"] for w in validate(self.building(type="castle"))[1]}, {"catalog"})  # not in the list yet: a warning, not an error
        self.assertEqual({w["rule"] for w in validate(self.building(summary=""))[1]}, {"catalog"})
        for field, value in (("place", {"city": "Pasadena"}), ("place", "Pasadena, CA"), ("tags", "catholic"), ("also_called", [1])):
            self.assertIn("building", rules(self.building(**{field: value})), (field, value))

    def test_ids_are_plain_slugs(self):
        self.assertTrue(valid_id("pasadena-st-andrews"))
        for bad in ("", "St Andrews", "../x", "a--b", "-a", "a/b"):
            self.assertFalse(valid_id(bad), bad)


class LinkRules(unittest.TestCase):
    def test_dead_takes_three_failures_on_three_days(self):
        source = {"id": "s", "url": "https://example.org", "status": "unchecked", "fail_count": 0}
        seen = []
        for day in ("2026-01-01", "2026-01-01", "2026-01-02", "2026-01-03"):
            check(source, today=day, fetcher=lambda url: (404, b"gone"))
            seen.append((source["status"], source["fail_count"]))
        self.assertEqual(seen, [("suspect", 1), ("suspect", 1), ("suspect", 2), ("dead", 3)])

    def test_walls_are_not_death(self):
        for code, body, status in ((403, b"<html><title>Just a moment...</title>", "blocked"),
                                   (202, b"", "blocked"),
                                   (200, b"", "suspect"),
                                   (200, b"<!doctype html><title>Making sure you&#39;re not a bot!</title>", "needs_browser"),
                                   (200, b"<html><title>Page not found</title></html>", "suspect"),
                                   (200, b"<html><title>404 West Alamo Street</title>" + b"An old house. " * 9, "ok"),
                                   (200, b"%PDF-1.4", "ok")):
            source = {"id": "s", "url": "https://example.org"}
            check(source, today="2026-01-01", fetcher=lambda url: (code, body))
            self.assertEqual(source["status"], status, body)


if __name__ == "__main__":
    unittest.main()


class Layout(unittest.TestCase):
    """One file per record: data/buildings/<id>/{sources,claims,components}/<record id>.json"""

    def make(self, repo):
        d = sample()
        write_json(data_dir("x", repo) / "building.json", d["building"])
        for kind in ("sources", "claims", "components"):
            save_records("x", kind, d[kind], repo)
        return d

    def test_round_trip_is_sorted_by_id(self):
        with tempfile.TemporaryDirectory() as repo:
            d = self.make(repo)
            got = load("x", repo)
            self.assertEqual(got["building"], d["building"])
            for kind in ("sources", "claims", "components"):
                self.assertEqual(got[kind], sorted(d[kind], key=lambda r: r["id"]))
            self.assertTrue((data_dir("x", repo) / "claims" / "c1.json").exists())

    def test_unchanged_records_are_not_rewritten(self):
        with tempfile.TemporaryDirectory() as repo:
            d = self.make(repo)
            self.assertFalse(write_json(data_dir("x", repo) / "claims" / "c1.json", d["claims"][0]))
            self.assertTrue(write_json(data_dir("x", repo) / "claims" / "c1.json", {**d["claims"][0], "value": "1890"}))

    def test_file_name_must_match_id(self):
        with tempfile.TemporaryDirectory() as repo:
            self.make(repo)
            (data_dir("x", repo) / "claims" / "c1.json").rename(data_dir("x", repo) / "claims" / "other.json")
            with self.assertRaises(BldgError):
                load("x", repo)

    def test_old_single_file_layout_gets_a_clear_error(self):
        with tempfile.TemporaryDirectory() as repo:
            self.make(repo)
            write_json(data_dir("x", repo) / "claims.json", [])
            with self.assertRaises(BldgError) as caught:
                load("x", repo)
            self.assertIn("old single-file layout", caught.exception.message)

    def test_hash_follows_the_data_not_the_formatting(self):
        with tempfile.TemporaryDirectory() as repo:
            self.make(repo)
            before = data_hash("x", repo)
            path = data_dir("x", repo) / "claims" / "c1.json"
            path.write_text(json.dumps(json.loads(path.read_text())))  # same data, one line
            self.assertEqual(data_hash("x", repo), before)
            save_records("x", "claims", [{**json.loads(path.read_text()), "value": "1890"}], repo)
            self.assertNotEqual(data_hash("x", repo), before)

    def test_ids_are_file_names(self):
        bad = sample()
        bad["claims"][0]["id"] = "C1"
        bad["components"][0]["claims"] = ["C1", "c-finish"]
        self.assertIn("ids", rules(bad))
        with tempfile.TemporaryDirectory() as repo:
            with self.assertRaises(BldgError):
                save_records("x", "claims", bad["claims"], repo)


class Shot(unittest.TestCase):
    def test_points(self):
        from bldg.cli import _point
        self.assertEqual(_point("1,2.5,-3"), [1.0, 2.5, -3.0])
        for bad in ("1,2", "a,b,c", "1,2,3,4"):
            with self.assertRaises(BldgError):
                _point(bad)


class Inspect(unittest.TestCase):
    def test_tiles_with_grid(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        from types import SimpleNamespace
        from bldg import cli
        with tempfile.TemporaryDirectory() as tmp:
            photo = Path(tmp) / "photo.png"
            Image.new("RGB", (600, 400), (200, 180, 160)).save(photo)
            out = cli.inspect(SimpleNamespace(image=str(photo), tiles=2, grid=50, crop=None), None)
            self.assertEqual(out["size_px"], [600, 400])
            self.assertEqual(len(out["files"]), 5)  # whole picture and four tiles
            for f in out["files"]:
                self.assertTrue(Path(f).exists())
                self.assertNotIn(str(cli.data.REPO), f)  # pictures go to the temporary scratch folder, never the repo
            shutil.rmtree(cli.scratch(None, "inspect", "photo"), ignore_errors=True)


class Safety(unittest.TestCase):
    def test_check_links_refuses_this_computer_and_its_network(self):
        from bldg.links import public_host
        for url in ("http://127.0.0.1:8000/", "http://localhost/x", "http://192.168.1.1/", "http://169.254.169.254/latest/meta-data", "http://[::1]/", "file:///etc/passwd", "ftp://example.org/x"):
            with self.assertRaises(OSError, msg=url):
                public_host(url)

    def test_publish_rejects_odd_addresses_before_doing_anything(self):
        from types import SimpleNamespace
        from bldg.cli import publish
        for public_url, upload in (('https://x.example"; alert(1);//', None), ("javascript:alert(1)", None), (None, "--config=evil"), (None, "r2:bucket --foo")):
            with self.assertRaises(BldgError, msg=f"{public_url} {upload}"):
                publish(SimpleNamespace(public_url=public_url, upload=upload, force=False, no_upload=True), None)


class Sources(unittest.TestCase):
    def test_a_date_needs_its_basis_and_a_real_shape(self):
        d = sample()
        d["sources"][0]["date"] = "2015-07"
        self.assertIn("source", rules(d))
        d["sources"][0]["date_basis"] = "upload folder in the file address"
        self.assertNotIn("source", rules(d))
        for bad in ("July 2015", "15-07", "2015/07/01x"):
            d["sources"][0]["date"] = bad
            self.assertIn("source", rules(d), bad)
        for good in ("2015", "2015-07-01", "2016/2026", "before 2025-05-10"):
            d["sources"][0]["date"] = good
            self.assertNotIn("source", rules(d), good)

    def test_an_interior_view_gives_model_points(self):
        d = sample()
        d["sources"][0]["view"] = {"lat": 34.15, "lon": -118.15, "heading_deg": 0, "shows": "inside", "model": {"at": [1, 2, 1.6], "look": [1, 9, 3]}}
        self.assertNotIn("view", rules(d))
        d["sources"][0]["view"]["model"] = {"at": [1, 2]}
        self.assertIn("view", rules(d))


class Generators(unittest.TestCase):
    def test_a_buildings_own_generator_is_only_for_it(self):
        from bldg.blender.generators import GENERATORS
        GENERATORS["only_here"] = {**GENERATORS["volume"], "building": "elsewhere"}
        try:
            d = sample()
            d["components"][0]["generator"] = "only_here"
            self.assertIn("generator", rules(d))
            GENERATORS["only_here"]["building"] = "x"
            self.assertNotIn("generator", rules(d))
        finally:
            del GENERATORS["only_here"]

    def test_bevel_and_mesh_file_are_checked(self):
        d = sample()
        d["components"][0]["bevel"] = 0.5
        self.assertIn("params", rules(d))
        d["components"][0]["bevel"] = 0.02
        self.assertNotIn("params", rules(d))
        d["components"][0].update(generator="mesh_file", params={"file": "elsewhere/part.glb"})
        self.assertIn("params", rules(d))

    def test_the_shape_tools_exist(self):
        from bldg.blender.generators import PROFILES, Shape, arc, bezier, molding
        s = Shape()
        s.lathe(0, 0, [(0.2, 0), (0.25, 0.5), (0.1, 1.0)], "wall")
        s.sweep(molding(("fascia", 1, 0.1), ("cyma recta", 1, 0.3), depth=0.3, height=0.4), [(0, 0, 0), (2, 0, 0), (2, 2, 0)], "trim")
        s.prism([(0, 0), (1, 0), (0.5, 0.6)], 0, 0.1, "wall")
        self.assertTrue(s.faces and len(s.faces) == len(s.mats))
        self.assertTrue(all(max(f) < len(s.verts) for f in s.faces))
        self.assertEqual(len(bezier((0, 0), (1, 0), (1, 1), (2, 1), 8)), 9)
        self.assertEqual(len(arc(0, 0, 1, 0, 90, 4)), 5)
        self.assertIn("cyma recta", PROFILES)
