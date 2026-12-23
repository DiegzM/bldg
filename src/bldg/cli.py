"""The bldg command line. Every command prints small JSON with a `next`, or an error with a `fix`."""
import argparse
import functools
import hashlib
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from . import data, links, overlaps
from .blender.generators import GENERATORS
from .data import BldgError
from .surfaces import RELIEF, SURFACES
from .validate import validate

BLENDER_PATHS = ("/Applications/Blender.app/Contents/MacOS/Blender",)
BUILD_SCRIPT = Path(__file__).parent / "blender/build_scene.py"
COMMANDS = {
    "new": "start a building: bldg new <id> --name \"...\" --address \"...\"; then follow playbooks/add-building.md",
    "describe": "this overview",
    "kit": "the reusable parts: every generator and surface; bldg kit <name> gives one in full, with examples from built buildings",
    "next": "the one most useful thing to do now, and the playbook for it",
    "validate": "check the JSON against every rule; build needs this to pass",
    "check-links": "open every source link and record what is there",
    "build": "make the GLB and manifest.json in Blender (--timeline, or --date YEAR); fails if `check --overlaps` finds anything",
    "check": "read the built model: --overlaps lists every pair of faces that would flicker (same plane or under 5 mm apart, facing the same way, different materials, standing in the same years), by part; --closed casts rays from every space (the interior walk area, each room) and lists where they reach the sky; --ground looks at every year for parts that float, walls that end above the ground and pits with no floor",
    "landscape": "make the real ground around the building, bare earth within 100 km, for the viewer (needs location.elevation); reports how the height data lies under the walls and how much `ground` moved it; --list names the height data",
    "publish": "build what is out of date, assemble site/ and bucket/, and with --upload <rclone dest> send bucket/ there (--force, --public-url, --building)",
    "inspect": "full inspection of a photo: bldg inspect <file or url> saves it whole and in zoomed tiles, each with a labeled pixel grid, to read positions and measure from (--tiles, --grid, --crop x0,y0,x1,y1)",
    "shot": "a picture of the model as visitors see it (textures, light) from a photo's camera: --source <id>, or --at x,y,z --look x,y,z; --overlay <photo> lays it over the photo, cropped to the photo's frame (shifted and rolled cameras too); --quality low|medium|high (default high); needs Playwright",
    "fit-camera": "fit a photo's camera from pixel <-> model pairs in sources/<id>.fit.json (--photo <link> starts the file): random restarts, refuses cameras below ground or inside the model, writes view.model with residual_px and quality (good/rough/failed) and saves an overlay; --eye Z, --level, --fov A,B, --roll",
    "vp": "find a photo's straight lines and vanishing points (OpenCV): the horizon, whether it is level or perspective-corrected, a field of view, an eye height from --ref x_bottom,y_bottom,x_top,y_top,height_m; gives a snippet for fit-camera",
    "solve": "solve several photos together, before drawing: finds the sizes named as unknowns in solves/<name>.json with every camera at once, then tries them on the photos held back in `check` and reports that error in pixels and meters; --start a,b,c [--check d] begins the file, --hold name=value tests an idea against the free answer, --write-fits fills in the photos' .fit.json",
    "overlays": "render every source with a fitted camera (good or rough) in one go, lay each over its photo, best fit first, and make contact sheets (--good-only leaves out rough cameras, --source a,b picks)",
    "render": "PNG views in Blender: front, 3/4 aerial, side, 3/4 rear (--date YEAR, default the latest year it stood)",
    "serve": "serve the viewer on localhost (--port); without --building it opens the list",
}


def read_json(path):
    return json.loads(path.read_text()) if path.exists() else None


def next_action(building_id):
    """The order here is the workflow."""
    d, out = data.load(building_id), data.out_dir(building_id)
    if d["building"].get("status_today") not in ("stands", "gone"):
        return {"do": "identify the building (milestone 1)", "why": "nobody has checked yet which building this is, where it is, or whether it still stands",
                "playbook": "playbooks/add-building.md (step 1: identify)"}
    unchecked = [s.get("id") for s in d["sources"] if s.get("status") == "unchecked"]
    if unchecked:
        return {"do": "bldg check-links", "why": f"{len(unchecked)} unchecked sources", "playbook": "playbooks/add-building.md (step 2: gather everything)"}
    errors, _ = validate(d)
    if errors:
        return {"do": "fix the validate errors, then run bldg validate", "why": f"{len(errors)} errors; first: {errors[0]['where']}: {errors[0]['message']}",
                "fix": errors[0]["fix"], "playbook": "docs/data-model.md"}
    for name, step in (("claims", "step 3: understand it from all the witnesses"), ("components", "step 4: block it out")):
        if not d[name]:
            return {"do": f"add {name}: one file each in data/buildings/{building_id}/{name}/", "why": f"there are no {name} yet", "playbook": f"playbooks/add-building.md ({step})"}
    manifest = read_json(out / "manifest.json")
    stale = not manifest or manifest["data_hash"] != data.data_hash(building_id) or not (out / "timeline.glb").exists()
    if stale:
        do = "bldg build --timeline" if data.is_validated(building_id) else "bldg validate, then bldg build --timeline"
        return {"do": do, "why": "the data changed since the last build" if manifest else "nothing is built yet", "playbook": "playbooks/add-building.md (Review)"}
    if manifest.get("overlaps"):
        first = manifest["overlaps"][0]
        return {"do": f"fix the {len(manifest['overlaps'])} pairs of overlapping faces (bldg check --overlaps), then build again",
                "why": f"{first['parts'][0]} and {first['parts'][1]} share a face at {first['at']} ({first['area_m2']} m²): it flickers in the viewer",
                "fix": OVERLAP_FIX, "playbook": "playbooks/add-building.md (Review)"}
    if manifest.get("openings"):
        first = manifest["openings"][0]
        return {"do": f"close the {len(manifest['openings'])} openings to the sky (bldg check --closed), then build again",
                "why": f"rays from the {first['space']} reach the sky near {first['at']}", "fix": CLOSED_FIX, "playbook": "playbooks/add-building.md (Review)"}
    if manifest["warnings"]:
        return {"do": f"review the {len(manifest['warnings'])} warnings in out/{building_id}/manifest.json", "why": manifest["warnings"][0]["message"],
                "playbook": "playbooks/add-building.md (Review)"}
    if (d["building"].get("location") or {}).get("elevation"):
        from . import landscape
        if not landscape.is_current(building_id, d):
            return {"do": "bldg landscape, then bldg check --ground", "why": "the ground around the building is not made yet, or the place, the ground or the model changed since",
                    "playbook": "playbooks/add-building.md (step 7: the ground around it)"}
    if not list((data.data_dir(building_id) / "reports").glob("run-*.md")):
        return {"do": f"bldg render, look at the images, write data/buildings/{building_id}/reports/run-1.md", "why": "no run report yet",
                "playbook": "playbooks/add-building.md (Review)"}
    questions = d["building"].get("open_questions") or []
    return {"do": "look for evidence on an open question" if questions else "nothing is pending",
            "why": questions[0] if questions else "data, build and report are up to date", "playbook": "playbooks/add-building.md (step 2: gather everything)"}


def new_building(args):
    name, address = args.name.strip(), args.address.strip()
    if not data.valid_id(args.id):
        raise BldgError(f"'{args.id}' is not a valid id", "use lowercase letters, digits and hyphens, such as pasadena-st-andrews")
    if not name or not address:
        raise BldgError("name and address must not be empty", "pass --name and --address")
    folder = data.data_dir(args.id)
    if folder.exists():
        raise BldgError(f"data/buildings/{args.id} already exists", f"choose another id, or work on this one with --building {args.id}")
    data.write_json(folder / "building.json", data.scaffold(args.id, name, address)["building"])
    for sub in (*data.RECORDS, "reports"):
        (folder / sub).mkdir()
    return {"ok": True, "created": f"data/buildings/{args.id}", "next": next_action(args.id)}


def describe(args, building_id):
    d = data.load(building_id)
    errors, warnings = validate(d)
    counts = {level: sum(c.get("level") == level for c in d["claims"]) for level in data.LEVELS}
    statuses = [s.get("status") for s in d["sources"]]
    return {
        "what": "source-cited, date-aware 3D models of historical buildings",
        "commands": COMMANDS,
        "data_files": {f"data/buildings/{building_id}/{n}": why for n, why in (
            ("building.json", "name, address, type, place, summary, status_today, location, not_confused_with, open_questions, searched"),
            ("sources/<id>.json", "one link per file, with check-links status"), ("claims/<id>.json", "one fact per file, with a level and its evidence"),
            ("components/<id>.json", "one building part per file, with valid_from / valid_to"))},
        "levels": data.LEVELS,
        "schema": {"version": data.SCHEMA_VERSION, **{name: {f: ("required: " if req else "optional: ") + what for f, (req, what) in table.items()}
                                                      for name, table in (("building.json", data.BUILDING_FIELDS), ("location", data.LOCATION_FIELDS), ("location.elevation", data.ELEVATION_FIELDS), ("ground", data.GROUND_FIELDS), ("landscape", data.LANDSCAPE_FIELDS), ("sources", data.SOURCE_FIELDS),
                                                                          ("claims", data.CLAIM_FIELDS), ("components", data.COMPONENT_FIELDS))}},
        "generators": {n: {"kind": g["kind"], "does": g["does"], "params": {p: g["defaults"].get(p, "required") for p in g["params"]}} for n, g in GENERATORS.items()},
        "surfaces": list(SURFACES),
        "rules": "AGENTS.md (hard rules), docs/data-model.md (schema and validator rules)",
        "building": {"id": building_id, "sources": {s: statuses.count(s) for s in sorted(set(statuses), key=str)}, "claims": counts,
                     "components": len(d["components"]), "errors": len(errors), "warnings": len(warnings),
                     "validated": data.is_validated(building_id), "built": (data.out_dir(building_id) / "timeline.glb").exists()},
        "next": next_action(building_id)}


def kit(args):
    """The detail kit: what each generator and surface is for, and how buildings already use it."""
    import inspect
    if not args.name:
        from .blender.generators import PROFILES
        return {"shape_tools": {
                    "lathe(x, y, profile, mat, sides, z)": "spin an outline [(radius, height)]: columns, balusters, finials, urns, globes, lamp bodies",
                    "sweep(profile, path, mat, closed, up)": "pull a closed profile [(out, up)] along a path of points: moldings, cornices, arch rings, rails, curved arms",
                    "prism(outline, y0, y1, mat)": "extrude a drawn outline [(x, z)]: pediments, brackets, cut panels",
                    "molding(*parts, depth, height)": f"stack named profiles into one molding profile; PROFILES: {', '.join(PROFILES)}",
                    "arc(cx, cz, r, a0, a1, n) / bezier(p0, p1, p2, p3, n)": "points on circles and smooth curves, for outlines and paths",
                    "box / tube / rod / solid / sheet": "boxes, round tubes, bars between two points, closed rings, curved shells"},
                "generators": {n: {"kind": g["kind"], "does": g["does"], "params": {p: g["defaults"].get(p, "required") for p in g["params"]},
                               **({"only_for": g["building"]} if g.get("building") else {})} for n, g in GENERATORS.items()},
                "surfaces": {n: {"tile_m": size, "relief": RELIEF.get(n, 0)} for n, (size, _) in SURFACES.items()},
                "next": "bldg kit <name> for one part in full, with examples; playbooks/add-building.md, 'How parts are drawn', says which layer to use"}
    examples = []
    for b in data.buildings():
        for c in data.load(b)["components"]:
            if c["generator"] == args.name or args.name in SURFACES and args.name == (data.looks(c, {x["id"]: x for x in data.load(b)["claims"]})[0]):
                examples.append({"building": b, "component": f"data/buildings/{b}/components/{c['id']}.json", "params": c["params"], "position": c["position"]})
    if args.name in GENERATORS:
        g = GENERATORS[args.name]
        doc = inspect.getdoc(g["draw"]) if "draw" in g else g["does"]
        return {"generator": args.name, "kind": g["kind"], "doc": doc, "params": {p: g["defaults"].get(p, "required") for p in g["params"]},
                "takes_finish_and_color": list(g["main"]), "examples": examples[:3],
                "next": "copy an example into a new components/<id>.json, change the numbers, cite the claims behind them, validate and build"}
    if args.name in SURFACES:
        return {"surface": args.name, "tile_m": SURFACES[args.name][0], "relief": RELIEF.get(args.name, 0), "used_by": [e["component"] for e in examples][:10],
                "next": "point a component's finish at a finish.* claim whose value is this word"}
    raise BldgError(f"'{args.name}' is not a generator or a surface", "run `bldg kit` for the list")


def cmd_next(args, building_id):
    return {"building": building_id, "next": next_action(building_id)}


def cmd_validate(args, building_id):
    errors, warnings = validate(data.load(building_id))
    stamp = data.out_dir(building_id) / ".validated"
    if errors:
        stamp.unlink(missing_ok=True)
        return {"ok": False, "errors": errors, "warnings": warnings, "next": "fix each error (see its fix), then run bldg validate again"}
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.write_text(data.data_hash(building_id))
    return {"ok": True, "errors": [], "warnings": warnings, "next": next_action(building_id)}


def check_links(args, building_id):
    d = data.load(building_id)
    sources = d["sources"]
    bad = [e for e in validate(d)[0] if e["where"].startswith("sources")]
    if bad:
        return {"ok": False, "errors": bad, "next": "fix these files in data/buildings/<id>/sources/, then run bldg check-links again"}
    results = links.check_all(sources)
    data.save_records(building_id, "sources", sources)
    return {"building": building_id, "checked": results, "next": next_action(building_id)}


def find_blender():
    found = os.environ.get("BLENDER") or shutil.which("blender") or next((p for p in BLENDER_PATHS if Path(p).exists()), None)
    if not found:
        raise BldgError("Blender was not found", "install it from blender.org, or set BLENDER=/path/to/blender, then run this again")
    return found


def run_blender(building_id, *extra):
    """Run build_scene.py headless and return the JSON it prints on its last marked line."""
    cmd = [find_blender(), "--background", "--factory-startup", "--python-exit-code", "1", "--python", str(BUILD_SCRIPT),
           "--", "--building", building_id, *extra]
    try:
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise BldgError(f"could not run Blender: {e}", "check that Blender opens, or set BLENDER=/path/to/blender, then run this again")
    marked = [line for line in run.stdout.splitlines() if line.startswith("BLDG_RESULT ")]
    if run.returncode or not marked:
        tail = (run.stderr.strip() or run.stdout.strip()).splitlines()[-12:]
        raise BldgError("Blender failed:\n" + "\n".join(tail), "read the Python error above; fix the data or src/bldg/blender, then rebuild")
    result = json.loads(marked[-1].removeprefix("BLDG_RESULT "))
    if "error" in result:
        raise BldgError(result["error"], result["fix"])
    return result


OVERLAP_FIX = ("anything laid on a surface stands at least 5 mm proud of it, and no two parts share a face: where parts meet, one stops short "
               "or tucks inside the other. Move the face named in `at` (model meters) in the part's params or its generator")
SHOWN = 40  # overlaps printed at once; the manifest keeps them all


def overlap_report(found, total_key="overlaps"):
    shown = found[:SHOWN]
    report = {total_key: shown, "count": len(found)}
    if len(found) > SHOWN:
        report["not_shown"] = f"{len(found) - SHOWN} more, smaller ones: all are in the manifest's `overlaps`"
    return report


def build(args, building_id):
    data.require_validated(building_id)
    data.write_bundle(building_id)  # the viewer reads out/<id>/data.json
    result = run_blender(building_id, *(["--date", str(args.date)] if args.date is not None else ["--timeline"]))
    found = overlaps.find(result["glb"])  # the faces that would flicker: a build with any is not done
    gaps, _ = openings(building_id, result["glb"])  # the inside open to the sky: neither is a build with any
    info = read_json(Path(result["manifest"]))
    info["overlaps"], info["openings"] = found, gaps
    data.write_json(Path(result["manifest"]), info)
    if args.date is None and not found and not gaps:  # the fingerprint publish compares to decide whether this model is out of date
        (data.out_dir(building_id) / ".build_key").write_text(build_key(building_id))
    write_index()
    if found:
        return {"ok": False, **result, "error": f"{len(found)} pairs of faces overlap and would flicker in the viewer", "fix": OVERLAP_FIX,
                **overlap_report(found), **({"openings": gaps} if gaps else {}), "next": "fix each pair, then build again"}
    if gaps:
        return {"ok": False, **result, "error": f"{len(gaps)} openings to the sky from inside (bldg check --closed)", "fix": CLOSED_FIX,
                "openings": gaps, "next": "close each opening, then build again"}
    heavy = weight_warning(result["glb"])
    return {**result, **({"warnings": [heavy]} if heavy else {}), "next": next_action(building_id)}


HEAVY_MB = 10  # a phone on a slow connection waits about ten seconds for this much


def weight_warning(glb, limit_mb=HEAVY_MB):
    """What to say when a model is heavy for a browser, naming the parts that weigh the most; None when it is light enough."""
    size = Path(glb).stat().st_size / 1e6
    if size <= limit_mb:
        return None
    gltf, _ = overlaps.read_glb(glb)
    views, accessors, parts = gltf.get("bufferViews", []), gltf.get("accessors", []), {}
    for node in gltf.get("nodes", []):
        if "mesh" in node:
            used = {a for p in gltf["meshes"][node["mesh"]]["primitives"] for a in [*p["attributes"].values(), p.get("indices")] if a is not None}
            name = (node.get("extras") or {}).get("component_id") or node.get("name", "?")
            parts[name] = parts.get(name, 0) + sum(views[accessors[a]["bufferView"]]["byteLength"] for a in used)
    top = sorted(parts.items(), key=lambda p: -p[1])[:4]
    return (f"the model is {size:.1f} MB, over {limit_mb} MB, and slow to open on a phone. Heaviest parts: {', '.join(f'{n} {b / 1e6:.1f} MB' for n, b in top)}. "
            "Use fewer sides on round things, fewer small repeated pieces, and relief maps instead of modeled grain")


CLOSED_FIX = ("the inside must be closed above: a roof or ceiling meets every wall top, a lower roof meets the wall it leans on, no slot is left "
              "between parts. Look up from `seen_from` along `looking` (bldg shot --at <seen_from> --look <at> --inside), then close the gap at `at`. "
              "If a source shows it really stood without a roof, say so in `interior.roofless` (docs/data-model.md)")


def openings(building_id, glb):
    from . import closed
    found, stats = closed.find(glb, data.load(building_id))
    return found, stats


def check(args, building_id):
    if not (args.overlaps or args.closed or args.ground):
        raise BldgError("say what to check", "bldg check --overlaps, --closed or --ground")
    glb = data.out_dir(building_id) / "timeline.glb"
    if not glb.exists():
        raise BldgError(f"{building_id} is not built yet", "bldg build --timeline")
    report, ok = {}, True
    if args.overlaps:
        found = overlaps.find(glb)
        ok = ok and not found
        report.update(overlap_report(found) if found else {"overlaps": []})
        if found:
            report.update(fix=OVERLAP_FIX, how_to_read="parts and materials: the two faces; at: a point of the biggest overlap and extent: the box around all of it, in model meters; gap_mm: how far apart the planes are; years: when both stand")
    if args.closed:
        found, stats = openings(building_id, glb)
        ok = ok and not found
        report.update(openings=found, tested=stats)
        if found:
            report.update(fix_closed=CLOSED_FIX, how_to_read_closed="space: where the rays started; at: about where the opening is (model meters), extent: the box round it; rays: how many found it; years: from which years it is open")
    if args.ground:
        from . import landscape
        found, stats = landscape.check(building_id)
        bad = [f for f in found if not f["what"].startswith("lid")]
        ok = ok and not bad and stats["current"]
        report.update(ground=found[:SHOWN], ground_count=len(found), ground_tested=stats)
        if found or not stats["current"]:
            report.update(fix_ground=GROUND_FIX)
    return {"ok": ok, **report, "next": next_action(building_id) if ok else "fix each finding, build, and check again"}


GROUND_FIX = ("first make sure location.elevation and the pin are right (bldg landscape prints how nature lies under the walls); then give the ground its shape there with a `ground` "
              "record (docs/data-model.md, The ground around it), run bldg landscape and check again. A part that really hung in the air needs what carried it. A lid is only "
              "a note: give the pit a floor if it had one. If `current` is false, run bldg landscape first")


def cmd_landscape(args, building_id):
    from . import landscape
    if args.list:
        return {"height_data": landscape.PROVIDERS, "by_country": landscape.BY_COUNTRY, "elsewhere": "gedtm30, then glo30 for gaps", "next": "bldg landscape --building <id>"}
    building_id = data.resolve(building_id)
    data.require_validated(building_id)
    report = landscape.make(building_id, scratch(building_id, "heights"), lambda text: print(text, file=sys.stderr, flush=True))
    data.write_bundle(building_id)  # the viewer reads the height and the place from out/<id>/data.json
    return {"ok": True, **report, "next": f"bldg check --ground --building {building_id}, then look: bldg shot from low, high, near and far, in several years"}


def write_index():
    """List every building that has a built model in out/index.json, the homepage's list. Rebuilt from the data and out/
    each time, so a model built elsewhere and copied in still shows up."""
    built = []
    for out in sorted((data.REPO / "out").glob("*/timeline.glb")):
        building_id = out.parent.name
        if not (data.REPO / "data/buildings" / building_id / "building.json").exists():
            continue
        d = data.load(building_id)
        ends = [c.get("valid_to") for c in d["components"]]
        built.append({"id": building_id, "name": d["building"]["name"], "parts": len(d["components"]), "sources": len(d["sources"]),
                      "type": d["building"].get("type"), "place": d["building"].get("place"), "status": d["building"].get("status_today"),
                      "location": d["building"].get("location") and {k: d["building"]["location"][k] for k in ("lat", "lon")},
                      "from": min(c["valid_from"] for c in d["components"]), "to": None if None in ends else max(ends)})
    data.write_json(data.REPO / "out/index.json", built)


def code_hash():
    """Hash of the code that draws the models (generators and textures), so changing it makes every model out of date."""
    h = hashlib.sha256()
    here = Path(__file__).parent
    code = [p for p in (here / "blender").rglob("*") if p.is_file() and p.suffix != ".pyc" and "__pycache__" not in p.parts]
    for path in sorted(code + [here / "surfaces.py"]):
        h.update(path.name.encode())
        h.update(path.read_bytes())
    return h.hexdigest()


def build_key(building_id):
    """What a model was built from: the data (which includes schema_version) plus the Blender code."""
    return hashlib.sha256((data.data_hash(building_id) + code_hash()).encode()).hexdigest()


def is_current(building_id):
    out = data.out_dir(building_id)
    key = out / ".build_key"
    return (out / "timeline.glb").exists() and key.exists() and key.read_text().strip() == build_key(building_id)


def make_site(public_url=None):
    """Assemble bucket/ (the models, for the bucket) and site/ (the viewer, for the web host). With no public_url, site/ also holds a copy of the
    models so it works on its own. Returns the ids that were assembled."""
    site, bucket = data.REPO / "site", data.REPO / "bucket"
    for folder in (site, bucket):
        if folder.exists():
            shutil.rmtree(folder)
    shutil.copytree(data.REPO / "viewer", site / "viewer")
    (site / "index.html").write_text('<!doctype html><meta http-equiv="refresh" content="0; url=viewer/index.html"><a href="viewer/index.html">BLDG</a>\n')
    ids = [b for b in data.buildings() if (data.out_dir(b) / "timeline.glb").exists()]
    for b in ids:
        (bucket / b).mkdir(parents=True)
        for name in ("data.json", "manifest.json", "timeline.glb", "landscape.glb"):
            if name != "landscape.glb" or (data.out_dir(b) / name).exists():  # a building without an elevation has none
                shutil.copy2(data.out_dir(b) / name, bucket / b / name)
        (site / "data/buildings" / b).mkdir(parents=True)
        for name in ("building.json", "cover.jpg"):
            if (data.data_dir(b) / name).exists():
                shutil.copy2(data.data_dir(b) / name, site / "data/buildings" / b / name)
    write_index()
    data.write_json(bucket / "index.json", [e for e in read_json(data.REPO / "out/index.json") or [] if e["id"] in ids])
    if public_url:  # the models are served from somewhere else, such as a bucket
        (site / "viewer/config.js").write_text(f'window.BLDG_OUT = "{public_url.rstrip("/")}";\n')
    else:
        shutil.copytree(bucket, site / "out")
    return ids


def upload(destination):
    rclone = shutil.which("rclone")
    if not rclone:
        raise BldgError("rclone was not found", "install it with `brew install rclone`, run `rclone config` once to add your bucket, then publish again")
    run = subprocess.run([rclone, "copy", str(data.REPO / "bucket"), destination, "--s3-no-check-bucket"], capture_output=True, text=True, timeout=3600)
    if run.returncode:
        raise BldgError("rclone failed:\n" + "\n".join((run.stderr.strip() or run.stdout.strip()).splitlines()[-8:]),
                        "check the remote and bucket name (`rclone lsd <remote>:<bucket>`), then publish again")


def publish(args, building_id):
    public_url = args.public_url or os.environ.get("BLDG_PUBLIC_URL")
    destination = args.upload or os.environ.get("BLDG_UPLOAD")
    if public_url and not re.fullmatch(r"https?://[A-Za-z0-9.\-]+(:\d+)?(/[A-Za-z0-9._~/\-]*)?", public_url):
        raise BldgError(f"'{public_url}' is not a plain web address", "use the form https://pub-xxxx.r2.dev or https://models.example.com, with no quotes or spaces")
    if destination and (destination.startswith("-") or any(c.isspace() for c in destination)):
        raise BldgError(f"'{destination}' is not an rclone destination", "use the form <remote>:<bucket>, such as r2:bldg-models")
    ids = [building_id] if building_id else data.buildings()
    if not ids:
        raise BldgError("there are no buildings yet", "add one with `bldg new <id> --name \"...\" --address \"...\"`")
    for b in ids:  # check everything first, so a mistake does not appear after a long build
        report = cmd_validate(args, b)
        if not report["ok"]:
            raise BldgError(f"{b} does not pass validate ({len(report['errors'])} errors)", f"run `bldg validate --building {b}`, fix each error, then publish again")
    stale = [b for b in ids if args.force or not is_current(b)]
    for b in stale:
        built = build(SimpleNamespace(date=None), b)
        if not built.get("ok", True):
            raise BldgError(f"{b}: {built['error']}", f"run `bldg check --overlaps --building {b}` and fix each pair, then publish again")
    ground, no_ground = [], []
    for b in ids:  # the landscape: made again when the place, the ground or the model changed; an old one still shows
        d = data.load(b)
        if (d["building"].get("location") or {}).get("elevation"):
            from . import landscape
            if args.force or not landscape.is_current(b, d):
                try:
                    cmd_landscape(SimpleNamespace(list=False), b)
                    ground.append(b)
                except (BldgError, ImportError) as e:
                    no_ground.append(f"{b}: {getattr(e, 'message', e)}")
    on_site = make_site(public_url)
    done = bool(destination) and not args.no_upload
    if done:
        upload(destination)
    return {"ok": True, "built": stale, "up_to_date": [b for b in ids if b not in stale], "landscapes": ground, **({"landscapes_not_made": no_ground} if no_ground else {}), "site": f"site/ and bucket/ ({len(on_site)} buildings)",
            "uploaded_to": destination if done else None,
            "next": ("upload done: put site/ on any static host (it holds no models when --public-url is set)" if done else
                     "look at it with `python3 -m http.server -d site 8000`, then add `--upload <rclone remote>:<bucket>` to send bucket/ to your bucket")}


def render(args, building_id):
    data.require_validated(building_id)
    year = args.date if args.date is not None else data.latest_year(data.load(building_id)["components"])
    return {**run_blender(building_id, "--render", "--date", str(year)), "next": "look at the images, then log what you see in reports/run-N.md"}


def scratch(building_id, *parts):
    """A folder for downloaded photos and pictures made from them: in the system's temporary folder, which the system
    wipes, never in the repo (sources are links only)."""
    import tempfile
    path = Path(tempfile.gettempdir()) / "bldg-scratch" / (building_id or "any")
    for p in parts:
        path = path / p
    path.mkdir(parents=True, exist_ok=True)
    return path


def fetch_image(src, building_id):
    """Open a photo from a file or a public link; a downloaded copy is kept in the scratch folder, never in the repo."""
    import io
    import urllib.request
    from PIL import Image
    if re.match(r"^https?://", src):
        try:
            links.public_host(src)
        except OSError as e:
            raise BldgError(str(e), "give a public http(s) link or a file path")
        name = re.sub(r"[^A-Za-z0-9_.-]+", "_", urllib.parse.urlparse(src).path.rsplit("/", 1)[-1] or "image")
        # the short code from the whole link keeps apart two photos whose links end alike (".../default.jpg")
        keep = scratch(building_id, "photos") / f"{hashlib.sha256(src.encode()).hexdigest()[:8]}-{name[-100:]}"
        if not keep.exists():
            req = urllib.request.Request(src, headers={"User-Agent": "bldg-inspect/1"})
            with urllib.request.build_opener(links._PublicRedirects).open(req, timeout=60) as r:
                keep.write_bytes(r.read(40_000_000))
        path = keep
    else:
        path = Path(src).expanduser()
        if not path.is_file():
            raise BldgError(f"no file at {src}", "give a file path or an http(s) link")
    return Image.open(io.BytesIO(path.read_bytes())).convert("RGB"), path


def inspect(args, building_id):
    """Save a photo whole and in zoomed tiles, each with a labeled pixel grid in the original's pixels, so an agent
    can look at every part at full resolution and read positions off the grid to measure."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        raise BldgError("bldg inspect needs Pillow", "pip install pillow")
    src = args.image
    image, path = fetch_image(src, building_id)
    name = path.name
    if args.crop:
        x0, y0, x1, y1 = (int(float(v)) for v in args.crop.split(","))
        image, origin = image.crop((x0, y0, x1, y1)), (x0, y0)
    else:
        origin = (0, 0)
    out = scratch(building_id, "inspect", Path(name).stem + (f"-crop{origin[0]}_{origin[1]}" if args.crop else ""))

    def gridded(img, ox, oy, step, scale):
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS) if scale != 1 else img.copy()
        d = ImageDraw.Draw(img)
        first_x, first_y = (-ox) % step, (-oy) % step
        for x in range(first_x, round(img.width / scale), step):
            X = round(x * scale)
            d.line([(X, 0), (X, img.height)], fill=(255, 0, 255) if (x + ox) % (step * 5) == 0 else (0, 230, 255), width=1)
            d.text((X + 2, 2), str(x + ox), fill=(255, 255, 0))
        for y in range(first_y, round(img.height / scale), step):
            Y = round(y * scale)
            d.line([(0, Y), (img.width, Y)], fill=(255, 0, 255) if (y + oy) % (step * 5) == 0 else (0, 230, 255), width=1)
            d.text((2, Y + 2), str(y + oy), fill=(255, 255, 0))
        return img
    whole_scale = min(1.0, 1600 / max(image.size))
    files = []
    whole = gridded(image, *origin, args.grid * 2, whole_scale)
    whole.save(out / "whole.jpg", quality=90)
    files.append(str(out / "whole.jpg"))
    n = args.tiles
    tw, th = image.width / n, image.height / n
    for j in range(n):
        for i in range(n):  # tiles overlap by 10% so nothing is cut at an edge
            x0, y0 = max(0, int(i * tw - tw * 0.1)), max(0, int(j * th - th * 0.1))
            x1, y1 = min(image.width, int((i + 1) * tw + tw * 0.1)), min(image.height, int((j + 1) * th + th * 0.1))
            tile = image.crop((x0, y0, x1, y1))
            scale = min(3.0, 1400 / max(tile.size))
            f = out / f"tile-r{j + 1}c{i + 1}.jpg"
            gridded(tile, origin[0] + x0, origin[1] + y0, args.grid, scale).save(f, quality=92)
            files.append(str(f))
    return {"image": src, "copy": str(path), "size_px": [image.width, image.height], "origin_px": list(origin), "files": files,
            "next": "open whole.jpg and then every tile yourself; write what it shows (masses, what is flush, rhythm, details) next to what the other photos show (playbook, step 3)"}


def _point(text):
    try:
        x, y, z = (float(v) for v in text.split(","))
        return [x, y, z]
    except ValueError:
        raise BldgError(f"'{text}' is not a point", "write x,y,z in model meters, such as 47.2,1.4,1.6")


def source_year(src):
    found = re.match(r"(\d{4})", str(src.get("date") or ""))
    return int(found.group(1)) if found else None


def find_source(d, source_id):
    src = next((s for s in d["sources"] if s["id"] == source_id), None)
    if not src:
        raise BldgError(f"there is no source '{source_id}'", "give a source id from data/buildings/<id>/sources/")
    return src


def is_inside(src):
    return str((src.get("view") or {}).get("shows", "")).lower().startswith("inside")


def shot(args, building_id):
    """Open the viewer headless and save what it shows: the check that `render` cannot give (textures, light, glass).
    A fitted camera with a shift (a perspective-corrected photo) or a roll is rendered wider, then warped into the photo's frame."""
    from . import shots
    d = data.load(building_id)
    model, inside, name, year = None, args.inside, args.out, args.date
    if args.source:
        src = find_source(d, args.source)
        model = (src.get("view") or {}).get("model")
        if not model:
            raise BldgError(f"source '{args.source}' has no view.model camera", "fit one with `bldg fit-camera <source>` (docs/data-model.md), or use --at and --look")
        model = dict(model)
        name = name or args.source
        inside = inside or is_inside(src)
        year = year if year is not None else source_year(src)
    elif args.at or args.look:
        if not (args.at and args.look):
            raise BldgError("give both --at and --look", "for example --at 47.2,1.4,1.6 --look 47.2,14.5,3.2")
        model = {"at": _point(args.at), "look": _point(args.look)}
    if model is not None and args.fov:
        model["fov"] = args.fov
    if model and inside and not d["building"].get("interior"):
        raise BldgError("this building has no inside view yet", "add `interior` {eye, target, walk, ceiling} to building.json (docs/data-model.md), or leave out --inside")
    photo = fetch_image(args.overlay, building_id)[0] if args.overlay else None
    path = data.out_dir(building_id) / "shots" / f"{name or 'cover'}{f'-{year}' if year else ''}.png"
    if model is None:
        job = {"at": None, "width": args.width, "height": args.height or 1000, "year": year, "path": path, "warp": None}
    else:
        size = None if model.get("size_px") or photo is None else list(photo.size)
        height = args.height or (900 if photo is not None or model.get("size_px") else 1000)
        job = shots.job_for(model, path, out_height=height, size=size, inside=bool(inside), year=year)
        if not job["warp"]:
            job["width"] = round(height * photo.width / photo.height) if photo is not None else args.width
    errors, warnings = shots.render(building_id, [job], args.quality, land=not (photo is not None or args.no_land))  # over a photo, the landscape would hide what differs
    path = shots.finish(job)
    compare = None
    if photo is not None:  # the photo and the shot side by side, and the shot laid over the photo at half strength
        compare = [str(p) for p in shots.compare(photo, path, scratch(building_id, "overlay"), path.stem)]
    return {"shot": str(path.relative_to(data.REPO)), "compare": compare, "year": year, "quality": args.quality,
            "camera": model and {k: model[k] for k in ("at", "look", "fov", "shift", "roll_deg") if k in model} | {"inside": bool(inside)},
            "page_errors": errors, "console_warnings": warnings[:20], "next": "open it next to the photo; list the differences, fix the biggest, build, and shoot again"}


FIT_EXAMPLE = ('{"image": "https://.../photo.jpg", "size_px": [1600, 1200], "points": [{"px": [812, 1040], "at": [12.0, 0.0, 0.0], "what": "south-west corner at the ground"}, ...], '
               '"lines": [{"px": [[400, 900], [410, 200]], "dir": "z", "what": "tower corner"}], "eye": 1.6, "level": false, "fov": [30, 70], "note": "..."}')


def view_from_camera(location, cam):
    """lat, lon and compass heading of a fitted camera, from the building's pinned origin."""
    import math
    b = math.radians(location["bearing_deg"])
    x, y = float(cam["eye"][0]), float(cam["eye"][1])
    east, north = x * math.cos(b) + y * math.sin(b), -x * math.sin(b) + y * math.cos(b)
    lat = location["lat"] + north / 111320
    lon = location["lon"] + east / (111320 * math.cos(math.radians(location["lat"])))
    heading = (location["bearing_deg"] + 90 - math.degrees(cam["yaw"])) % 360
    return {"lat": round(lat, 6), "lon": round(lon, 6), "heading_deg": round(heading, 1)}


def fit_camera(args, building_id):
    """Fit a photo's camera from pixel <-> model pairs, refuse cameras below ground or inside the model, label it, save it."""
    from . import camera, geometry, shots
    camera.need()
    d = data.load(building_id)
    src = find_source(d, args.source)
    path = data.data_dir(building_id) / "sources" / f"{args.source}{data.FIT_SUFFIX}"
    rel = str(path.relative_to(data.REPO))
    if not path.exists():
        if not args.photo:
            raise BldgError(f"there is no {rel}", f"start it with `bldg fit-camera {args.source} --photo <direct image link>`, or write it: {FIT_EXAMPLE}")
        image, _ = fetch_image(args.photo, building_id)
        start = {"source": args.source, "image": args.photo if re.match(r"^https?://", args.photo) else None, "size_px": list(image.size),
                 "points": [], "lines": [], "note": ""}
        data.write_json(path, {k: v for k, v in start.items() if v is not None})
        return {"ok": True, "created": rel, "size_px": list(image.size),
                "next": f"bldg inspect the photo, then add 6 or more points (px from the grid, at in model meters) spread over the picture and in depth, then run `bldg fit-camera {args.source}` again"}
    raw = read_json(path)
    if not isinstance(raw, dict):
        raise BldgError(f"{rel} must be a JSON object", f"use the form {FIT_EXAMPLE}")
    for key in ("eye", "min_z", "year"):
        if getattr(args, key) is not None:
            raw[key] = getattr(args, key)
    if args.level:
        raw["level"] = True
    if args.roll:
        raw["roll"] = True
    if args.fov:
        raw["fov"] = [float(v) for v in args.fov.split(",")] * (2 if "," not in args.fov else 1)
    pairs = camera.read_pairs(raw, rel)
    year = pairs["year"] or source_year(src)
    glb = data.out_dir(building_id) / "timeline.glb"
    mesh, warnings = None, []
    if glb.exists():
        mesh = geometry.Mesh.load(glb).alive(year)
    else:
        warnings.append("the model is not built: cameras inside walls and hidden points were not checked")
    xyz = [p[1] for p in pairs["points"]]

    def check(cam):
        if cam["eye"][2] < pairs["min_z"] - 1e-6:
            return "below ground"
        if mesh is None:
            return None
        if geometry.enclosed(mesh, cam["eye"], rays=120)["inside_solid"] > 0.5:
            return "inside a solid part of the model"
        hidden = sum(geometry.hidden(mesh, cam["eye"], p) for p in xyz)
        if xyz and hidden > len(xyz) / 2:
            return f"{hidden} of {len(xyz)} points are hidden behind the model from there"
        return None

    result = camera.fit(pairs, restarts=args.restarts, seed=args.seed, check=check)
    label, why = camera.quality(result)
    out = {"source": args.source, "pairs": rel, "year": year, "quality": label, "why": why, "warnings": warnings}
    best = result["best"]
    if best is None:
        out["refused"] = [{"at": [round(float(v), 2) for v in r["cam"]["eye"]], "rms_px": round(r["rms"], 1), "why": r["why"]} for r in result["refused"][:5]]
        return {"ok": False, **out, "fix": "check the pairs (a pixel matched to the wrong model point shows as the worst error), add points in depth, or fix the eye height (--eye)"}
    import numpy as np
    center = np.mean(xyz, axis=0) if xyz else None
    model = camera.to_model(best["cam"], center)
    model.update(residual_px=round(best["rms"], 1), quality=label)
    out.update(camera=model, residual_px=round(best["rms"], 1), errors=camera.report(result, pairs), starts=result["starts"], reached_by=result["converged"])
    out["uncertainty"] = {"eye_m": round(best["eye_sd_m"], 2), "eye_axis": best["eye_sd_axis"], "fov_deg": round(best["fov_sd_deg"], 2),
                          "distance_m": round(best["reach_m"], 1)}
    if mesh is not None and xyz:
        hid = [p[2] for p in pairs["points"] if geometry.hidden(mesh, best["cam"]["eye"], p[1])]
        if hid:
            out["hidden_points"] = hid
    if result["rivals"]:
        out["rivals"] = [{"at": [round(float(v), 2) for v in r["cam"]["eye"]], "fov": camera.to_model(r["cam"])["fov"], "rms_px": round(r["rms"], 1)} for r in result["rivals"][:3]]
    if result["refused"]:
        out["refused_better_fits"] = [{"at": [round(float(v), 2) for v in r["cam"]["eye"]], "rms_px": round(r["rms"], 1), "why": r["why"]} for r in result["refused"][:3]]
    if d["building"].get("location"):
        out["view_from_fit"] = view_from_camera(d["building"]["location"], best["cam"])
    image_link = args.photo or raw.get("image")
    files = []
    if image_link:
        try:
            photo, _ = fetch_image(image_link, building_id)
            folder = scratch(building_id, "fit")
            shot_path = None
            if not args.no_render and glb.exists():
                job = shots.job_for(model, folder / f"{args.source}-model.png", out_height=min(1000, pairs["size"][1]), inside=is_inside(src), year=year)
                shots.render(building_id, [job], args.quality, land=False)
                shot_path = shots.finish(job)
                files.append(str(shot_path))
            files.append(str(shots.mark_fit(photo, pairs, result, folder / f"{args.source}-fit.jpg", shot_path)))
        except BldgError as e:
            warnings.append(f"no overlay: {e.message}")
    else:
        warnings.append("no overlay: give the photo with --photo, or its direct link as `image` in the pairs file")
    out["files"] = files
    written = False
    if label != "failed" and not args.dry_run:
        if not src.get("view"):
            warnings.append("not saved: the source has no view; add view {lat, lon, heading_deg, shows} (view_from_fit gives the first three), then run this again")
        else:
            src["view"]["model"] = model
            data.write_json(data.data_dir(building_id) / "sources" / f"{args.source}.json", src)
            written = True
    out["written"] = written
    out["next"] = ("open the -fit.jpg: green = the photo, red = the model point; fix the worst pair or the model, then fit again" if label != "good" else
                   f"bldg shot --source {args.source} --overlay <photo> at full size, or bldg overlays for every fitted camera")
    return {"ok": label != "failed", **out}


def solve_photos(args, building_id):
    """Solve solves/<name>.json: shared sizes and all cameras together, tested on the photos held back."""
    from . import solve
    d = data.load(building_id)
    folder = data.data_dir(building_id)
    path = folder / "solves" / f"{args.name}.json"
    rel = str(path.relative_to(data.REPO))
    if not data.valid_id(args.name):
        raise BldgError(f"'{args.name}' is not a good name", "use short lowercase words and hyphens, such as front or nave")
    check = [s for s in (args.check or "").split(",") if s]
    fits = {}
    if args.start:
        if path.exists():
            raise BldgError(f"{rel} is there already", "edit it, or pick another name")
        for sid in dict.fromkeys([*args.start.split(","), *check]):
            find_source(d, sid)
            pairs = folder / "sources" / f"{sid}{data.FIT_SUFFIX}"
            fits[sid] = read_json(pairs) if pairs.exists() else {}
        path.parent.mkdir(exist_ok=True)
        data.write_json(path, solve.starter(fits, check))
        return {"ok": True, "created": rel, "next": "name the sizes to find in `unknowns` and use those names in `points`; give each photo its size_px and px (bldg inspect); "
                                                    f"then bldg solve {args.name}"}
    if not path.exists():
        raise BldgError(f"there is no {rel}", f"begin it with bldg solve {args.name} --start <source>,<source> --check <source> (docs/data-model.md, \"Solving photos together\")")
    raw = read_json(path)
    if check and isinstance(raw, dict):
        raw["check"] = check
    spec = solve.read(raw, rel)
    for sid in spec["photos"]:
        find_source(d, sid)
    hold = {}
    for item in args.hold or []:
        name, _, value = item.partition("=")
        try:
            hold[name.strip()] = float(value)
        except ValueError:
            raise BldgError(f"--hold {item}: not a value", "write --hold name=1.25 (repeat for more)")
    result = solve.solve(spec, hold, rounds=args.rounds, seed=args.seed)
    values = result.pop("values")
    if hold:
        free = solve.solve(spec, rounds=args.rounds, seed=args.seed, test=False)
        result["free_misfit"] = free["misfit"]
        result["how_to_read"] = "misfit with the held values against free_misfit without: close means the photos allow them, much higher means they speak against them"
    if args.write_fits:
        if not result["ok"]:
            raise BldgError("the solve is not sound, so no pairs files were written", "; ".join(result["warnings"])[:600])
        result["written"] = []
        for sid, fit in solve.fit_files(spec, raw, values).items():
            target = folder / "sources" / f"{sid}{data.FIT_SUFFIX}"
            data.write_json(target, {**(read_json(target) if target.exists() else {}), **fit})
            result["written"].append(str(target.relative_to(data.REPO)))
    result["next"] = ("settle the warnings first" if not result["ok"] else "draw the masses to these sizes (one claim each, with this solve as its method), put the check errors in the run report, then "
                      + ("bldg fit-camera for each photo" if args.write_fits else f"bldg solve {args.name} --write-fits and bldg fit-camera for each photo"))
    return result


def cmd_vp(args, building_id):
    """Straight lines and vanishing points of a photo, and the horizon, fov, eye height and level they suggest."""
    from . import vp
    vp.need()
    image, path = fetch_image(args.image, building_id)
    refs = []
    for text in args.ref or []:
        try:
            refs.append(tuple(float(v) for v in text.split(",")))
            assert len(refs[-1]) == 5
        except (ValueError, AssertionError):
            raise BldgError(f"'{text}' is not a reference", "write x_bottom,y_bottom,x_top,y_top,height_m: a door's foot and head in pixels and its height, such as 812,1040,812,760,2.1")
    result = vp.analyse(image, refs)
    picture = scratch(building_id, "vp") / f"{path.stem}-lines.jpg"
    vp.draw(image, result, picture)
    result = {k: v for k, v in result.items() if not k.startswith("_") and k != "families_draw"}
    return {"image": args.image, **result, "picture": str(picture),
            "next": "open the picture (red: upright family, blue/green: level families, magenta: horizon); put fit_snippet's entries in the source's .fit.json, "
                    "say which model axis each level family runs along (\"dir\": \"x\" or \"y\"), then bldg fit-camera"}


def overlays(args, building_id):
    """Every source with a fitted camera, rendered in one browser, laid over its photo, and gathered on contact sheets."""
    from . import shots
    d = data.load(building_id)
    chosen = args.source.split(",") if args.source else None
    folder = scratch(building_id, "overlays")
    jobs, skipped = [], []
    for src in shots.choose(d["sources"], chosen, args.good_only):
        model = src["view"]["model"]
        fit = data.data_dir(building_id) / "sources" / f"{src['id']}{data.FIT_SUFFIX}"
        link = (read_json(fit) or {}).get("image") if fit.exists() else None
        if not link:
            skipped.append({"source": src["id"], "why": f"no image link in {fit.name}"})
            continue
        try:
            photo, _ = fetch_image(link, building_id)
        except (BldgError, OSError) as e:
            skipped.append({"source": src["id"], "why": f"the photo did not open: {getattr(e, 'message', e)}"})
            continue
        year = args.date if args.date is not None else source_year(src)
        job = shots.job_for(model, folder / f"{src['id']}.png", out_height=min(args.height, photo.height),
                            size=None if model.get("size_px") else list(photo.size), inside=is_inside(src), year=year)
        jobs.append((src, model, photo, job))
    if not jobs:
        return {"ok": True, "rendered": [], "skipped": skipped, "next": "fit cameras first (bldg fit-camera <source>): good and rough ones are drawn, failed and hand-set ones only with --source"}
    errors, warnings = shots.render(building_id, [j for *_, j in jobs], args.quality, land=False)
    entries, done = [], []
    for src, model, photo, job in jobs:
        shot_path = shots.finish(job)
        side, over = shots.compare(photo, shot_path, folder, src["id"])
        label = f"{src['id']}  {job.get('year') or ''}  {model.get('quality', 'not fitted')}  {model.get('residual_px', '?')} px  ({shots.trust(model)})"
        entries.append({"photo": photo, "shot": shot_path, "label": label})
        done.append({"source": src["id"], "quality": model.get("quality"), "residual_px": model.get("residual_px"), "trust": shots.trust(model), "year": job.get("year"), "overlay": str(over)})
    sheets = shots.contact_sheets(entries, folder)
    return {"ok": True, "rendered": done, "skipped": skipped, "sheets": [str(p) for p in sheets], "page_errors": errors[:10], "console_warnings": warnings[:10],
            "next": "open every sheet: list what does not sit on its photo, fix the model or the camera, build, and run bldg overlays again"}


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":  # the short address opens the homepage
            self.send_response(302)
            self.send_header("Location", "/viewer/index.html")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # always show the latest build
        super().end_headers()

    def log_message(self, *args):
        pass


def serve(args, building_id):
    handler = functools.partial(Handler, directory=str(data.REPO))
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    except (OSError, OverflowError) as e:
        raise BldgError(f"cannot use port {args.port}: {e}", "try another one, such as `bldg serve --port 8001`")
    show({"url": f"http://localhost:{args.port}/viewer/index.html{f'?b={building_id}' if building_id else ''}", "next": "open the url; press ctrl-c to stop"})
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def show(value):
    print(json.dumps(value, indent=2, ensure_ascii=False), flush=True)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        show({"error": message, "fix": "run `bldg describe` for the commands, or `bldg <command> --help`"})
        sys.exit(2)


def main(argv=None):
    parser = Parser(prog="bldg", description="Source-cited, date-aware 3D models of historical buildings.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in COMMANDS.items():
        p = sub.add_parser(name, help=text)
        if name == "kit":
            p.add_argument("name", nargs="?", help="a generator or surface, such as cornice or scored-stucco")
            continue
        if name == "new":
            p.add_argument("id", help="short lowercase id, such as pasadena-st-andrews")
            p.add_argument("--name", required=True, help="the building's name")
            p.add_argument("--address", required=True, help="street address, city, state")
            continue
        p.add_argument("--building", help="building id (default: the only one)")
        if name in ("build", "render"):
            which = p.add_mutually_exclusive_group()
            which.add_argument("--date", type=int, help="only the parts alive in this year")
        if name == "inspect":
            p.add_argument("image", help="a photo file or an http(s) link")
            p.add_argument("--tiles", type=int, default=3, help="tiles across and down (default 3: nine tiles)")
            p.add_argument("--grid", type=int, default=50, help="grid spacing in the photo's pixels")
            p.add_argument("--crop", help="only this part: x0,y0,x1,y1 in the photo's pixels")
        if name == "shot":
            p.add_argument("--source", help="a photo source whose view.model gives the camera")
            p.add_argument("--at", help="camera position x,y,z in model meters")
            p.add_argument("--look", help="point it looks at, x,y,z")
            p.add_argument("--inside", action="store_true", help="use the walking view (indoor light); on by itself for sources that show an inside")
            p.add_argument("--date", type=int, help="the year to show")
            p.add_argument("--out", help="file name, without .png")
            p.add_argument("--width", type=int, default=1600)
            p.add_argument("--height", type=int, help="picture height in pixels (default 1000; 900 when it matches a photo)")
            p.add_argument("--fov", type=float, help="vertical field of view in degrees, to match the photo's lens (default: the viewer's 32)")
            p.add_argument("--no-land", action="store_true", help="without the landscape, on the plain floor (always so with --overlay)")
            p.add_argument("--overlay", help="a photo file or link: also save the photo and the shot side by side and laid over each other, in the scratch folder")
            p.add_argument("--quality", choices=["low", "medium", "high"], default="high", help="the viewer's picture quality (default high, as visitors on a computer see it)")
        if name == "fit-camera":
            p.add_argument("source", help="the source whose photo's camera to fit; its pairs are in sources/<source>.fit.json")
            p.add_argument("--photo", help="the photo file or direct image link (starts the pairs file when there is none)")
            p.add_argument("--eye", type=float, help="fix the eye's height: model z in meters (1.6 for a person standing on the model's ground)")
            p.add_argument("--level", action="store_true", help="a level camera with a vertical shift: for perspective-corrected photos (parallel verticals)")
            p.add_argument("--fov", help="the vertical field of view in degrees: a range least,most or one value")
            p.add_argument("--roll", action="store_true", help="also fit a roll (a photo held askew)")
            p.add_argument("--min-z", dest="min_z", type=float, help="the lowest the eye may be (default 0.3 m)")
            p.add_argument("--year", type=int, help="the year the photo shows (default: the source's date)")
            p.add_argument("--restarts", type=int, default=60, help="spread starting cameras (default 60)")
            p.add_argument("--seed", type=int, default=1)
            p.add_argument("--dry-run", action="store_true", help="fit and report, but do not write view.model")
            p.add_argument("--no-render", action="store_true", help="mark the pairs on the photo only, without a picture of the model")
            p.add_argument("--quality", choices=["low", "medium", "high"], default="medium", help="the viewer's quality for the overlay (default medium)")
        if name == "solve":
            p.add_argument("name", help="the solve: solves/<name>.json in the building's folder")
            p.add_argument("--start", help="begin the file from these sources, comma-separated (their .fit.json points are taken over)")
            p.add_argument("--check", help="hold these sources back to test the answer (instead of the file's `check`)")
            p.add_argument("--hold", action="append", metavar="NAME=VALUE", help="hold an unknown at a value and compare the misfit with the free answer (repeat for more)")
            p.add_argument("--write-fits", action="store_true", help="put the solved points into each photo's .fit.json, for bldg fit-camera")
            p.add_argument("--rounds", type=int, default=4, help="starting points to solve from (default 4)")
            p.add_argument("--seed", type=int, default=1)
        if name == "vp":
            p.add_argument("image", help="a photo file or an http(s) link")
            p.add_argument("--ref", action="append", help="something of known height standing on the ground: x_bottom,y_bottom,x_top,y_top,height_m (repeat for more)")
        if name == "overlays":
            p.add_argument("--good-only", action="store_true", help="leave out cameras labeled rough")
            p.add_argument("--source", help="only these sources, comma-separated (any camera, fitted or not, with an image link in its .fit.json)")
            p.add_argument("--date", type=int, help="the year to show (default: each photo's own date)")
            p.add_argument("--height", type=int, default=900, help="picture height in pixels (default 900)")
            p.add_argument("--quality", choices=["low", "medium", "high"], default="high")
        if name == "build":
            which.add_argument("--timeline", action="store_true", help="all parts in one GLB (the default)")
        if name == "check":
            p.add_argument("--overlaps", action="store_true", help="faces that would flicker (z-fighting): coplanar or under 5 mm apart, different materials")
            p.add_argument("--closed", action="store_true", help="openings to the sky: rays from each space that climb and hit nothing")
            p.add_argument("--ground", action="store_true", help="floating parts, hanging walls and pits without a floor, in every year something changes")
        if name == "landscape":
            p.add_argument("--list", action="store_true", help="name the height data and where each is used")
        if name == "serve":
            p.add_argument("--port", type=int, default=8000)
        if name == "publish":
            p.add_argument("--force", action="store_true", help="rebuild even if the model is up to date")
            p.add_argument("--upload", metavar="DEST", help="rclone destination for out/, such as r2:bldg-models (or set BLDG_UPLOAD)")
            p.add_argument("--no-upload", action="store_true", help="build and assemble site/ only, even if BLDG_UPLOAD is set")
            p.add_argument("--public-url", metavar="URL", help="where visitors fetch out/ from, such as the bucket's public address (or set BLDG_PUBLIC_URL)")
    args = parser.parse_args(argv)
    runs = {"describe": describe, "next": cmd_next, "validate": cmd_validate, "check-links": check_links,
            "build": build, "check": check, "landscape": cmd_landscape, "publish": publish, "render": render, "serve": serve, "shot": shot, "inspect": inspect,
            "fit-camera": fit_camera, "vp": cmd_vp, "solve": solve_photos, "overlays": overlays}
    try:
        if args.command == "new":
            result = new_building(args)
        elif args.command == "kit":
            result = kit(args)
        else:  # serve and publish can work on all the buildings, everything else works on one
            result = runs[args.command](args, None if (args.command in ("serve", "publish", "inspect", "vp") or getattr(args, "list", False)) and not args.building else data.resolve(args.building))
    except BldgError as e:
        show({"error": e.message, "fix": e.fix})
        sys.exit(1)
    if result is not None:
        show(result)
        sys.exit(0 if result.get("ok", True) else 1)
