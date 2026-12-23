"""Build a building in Blender from its data.

Headless:  blender --background --python src/bldg/blender/build_scene.py -- --building <id> [--date YEAR] [--timeline] [--render] [--out PATH]
Live:      from bldg.blender import build_scene; build_scene.build(repo, building_id, date=None)
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bldg import data, glb  # noqa: E402
from bldg.blender.generators import GENERATORS  # noqa: E402

COLLECTION = "bldg"
TOUCH = 0.05  # meters


def build(repo, building_id, date=None):
    """Build all components, or only those alive in `date`, and return {component_id: object}.

    Replaces what an earlier build() put in the scene and leaves everything else alone.
    """
    data.require_validated(building_id, repo)
    d = data.load(building_id, repo)
    claims = {c["id"]: c for c in d["claims"]}
    _clear(COLLECTION)
    collection = bpy.data.collections.new(COLLECTION)
    bpy.context.scene.collection.children.link(collection)
    objects = {}
    for c in d["components"]:
        if date is not None and not data.alive(c, date):
            continue
        params, position = data.resolved(c, claims)
        try:
            obj = GENERATORS[c["generator"]]["run"](c["id"], params, *data.looks(c, claims))
        except Exception as e:
            raise data.BldgError(f"{c['id']}: the {c['generator']} generator failed: {type(e).__name__}: {e}",
                                 f"check the params in components/{c['id']}.json, then validate and build again") from e
        if c.get("bevel"):  # round the sharp edges a little: real stone and plaster are never knife-edged
            bevel = obj.modifiers.new("bevel", "BEVEL")
            bevel.width, bevel.segments, bevel.limit_method = c["bevel"], 2, "ANGLE"
            bevel.angle_limit = math.radians(40)
        obj.location = position
        obj.rotation_euler.z = math.radians(c.get("rotation_deg", 0))
        obj["component_id"] = c["id"]
        obj["valid_from"] = c["valid_from"]
        if c.get("valid_to") is not None:  # Blender properties cannot hold null: no valid_to means still standing
            obj["valid_to"] = c["valid_to"]
        obj["level"] = data.component_level(c, claims)
        obj["feature"] = c.get("feature", "building")
        obj["claim_ids"] = c["claims"]
        obj["source_ids"] = _source_ids(c, claims)
        if data.looks(c, claims)[0]:
            obj["surface"] = data.looks(c, claims)[0]
        collection.objects.link(obj)
        objects[c["id"]] = obj
    bpy.context.view_layer.update()
    return objects


def _source_ids(component, claims):
    return sorted({s for c in component["claims"] for s in claims[c].get("sources", [])})


def _clear(name):
    collection = bpy.data.collections.get(name)
    if collection:
        for obj in list(collection.objects):
            content = obj.data
            bpy.data.objects.remove(obj)
            if isinstance(content, bpy.types.Mesh) and not content.users:
                bpy.data.meshes.remove(content)
        bpy.data.collections.remove(collection)


def bounds(objects):
    """World axis-aligned box around some objects: (min corner, max corner)."""
    points = [o.matrix_world @ Vector(corner) for o in objects for corner in o.bound_box]
    return tuple(Vector([pick(p[i] for p in points) for i in range(3)]) for pick in (min, max))


def floating(objects, components, date=None):
    """Components that, at some point in their life (or in `date`), have no path of touching parts down to the ground."""
    boxes = {i: bounds([o]) for i, o in objects.items()}
    spans = {c["id"]: c for c in components if c["id"] in objects}
    years = [date] if date is not None else sorted({y for c in spans.values() for y in (c["valid_from"], c.get("valid_to")) if y is not None})

    def touch(a, b):
        return all(a[0][i] <= b[1][i] + TOUCH and b[0][i] <= a[1][i] + TOUCH for i in range(3))

    loose = {}
    for year in years:
        alive = {i for i, c in spans.items() if data.alive(c, year)}
        held = {i for i in alive if boxes[i][0].z <= TOUCH}
        while more := {i for i in alive - held if any(touch(boxes[i], boxes[j]) for j in held)}:
            held |= more
        for i in alive - held:
            loose.setdefault(i, year)
    return loose


def export(objects, path):
    """Write only these objects to a GLB, then read the file back and return its node names."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects.values():
        obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_extras=True, export_apply=True,
                              export_cameras=False, export_lights=False, export_yup=True, export_animations=False,
                              export_image_format="JPEG", export_jpeg_quality=85)  # tiles are photos of noise: JPEG is a fraction of PNG
    raw = glb.share_data(path.read_bytes())
    path.write_bytes(raw)
    gltf = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]])
    return sorted(n["name"] for n in gltf["nodes"])


def manifest(repo, building_id, objects, nodes, output, date=None):
    d = data.load(building_id, repo)
    claims = {c["id"]: c for c in d["claims"]}
    built = [c for c in d["components"] if c["id"] in objects]
    warnings = [{"component": i, "type": "floating", "message": f"{i} touches neither the ground nor a supported part in {year}"}
                for i, year in floating(objects, built, date).items()]
    for name in sorted(set(nodes) ^ set(objects)):
        warnings.append({"component": name, "type": "nodes", "message": f"{name} is in the {'GLB but is not a component' if name in nodes else 'data but not in the GLB'}"})
    entries = []
    for c in built:
        low, high = bounds([objects[c["id"]]])
        mesh = objects[c["id"]].data
        surface, color = data.looks(c, claims)
        shape = json.dumps([[[round(x, 4) for x in v.co] for v in mesh.vertices], data.resolved(c, claims)[1], c.get("rotation_deg", 0),
                            *([surface, color] if surface or color else [])])
        entries.append({
            "node": objects[c["id"]].name, "component": c["id"], "name": c["name"], "generator": c["generator"],
            "feature": c.get("feature", "building"), "site": GENERATORS[c["generator"]]["kind"] == "site",
            "level": data.component_level(c, claims), "surface": surface, "valid_from": c["valid_from"], "valid_to": c.get("valid_to"),
            "claims": [{"id": i, "level": claims[i]["level"], "sources": claims[i].get("sources", [])} for i in c["claims"]],
            "box": [[round(v, 3) for v in low], [round(v, 3) for v in high]],
            "shape_hash": hashlib.sha256(shape.encode()).hexdigest()[:16]})
    return {"building": building_id, "output": output, "built_at": dt.datetime.now().isoformat(timespec="seconds"),
            "blender": bpy.app.version_string, "data_hash": data.data_hash(building_id, repo), "schema_version": data.SCHEMA_VERSION,
            "glb_nodes": nodes, "components": entries, "warnings": warnings}


def nothing_standing(date):
    return data.BldgError(f"nothing is standing in {date}", "pick another --date")


def render_views(repo, building_id, date=None, out_dir=None):
    """PNG views (front, 3/4 aerial, side, 3/4 rear) of `date`, default the latest year it stood. The camera and all settings are put back."""
    date = data.latest_year(data.load(building_id, repo)["components"]) if date is None else date
    objects = list(build(repo, building_id, date).values())
    if not objects:
        raise nothing_standing(date)
    out_dir = Path(out_dir or data.out_dir(building_id, repo) / "renders")
    facing = re.search(r"faces\D*?\b(north|south|east|west)", str(data.load(building_id, repo)["building"].get("orientation")), re.I)
    front = {"north": Vector((0, 1, 0)), "south": Vector((0, -1, 0)), "east": Vector((1, 0, 0)), "west": Vector((-1, 0, 0))}[
        facing.group(1).lower() if facing else "south"]
    side = Vector((front.y, -front.x, 0))
    low, high = bounds(objects)
    center, size = (low + high) / 2, (high - low).length

    scene = bpy.context.scene
    others = [o for o in scene.objects if o.name not in {x.name for x in objects} and not o.hide_render]
    render, view, shading = scene.render, scene.view_settings, scene.display.shading
    saved = [(owner, name, getattr(owner, name)) for owner, names in (
        (scene, "camera world"), (view, "view_transform exposure"), (render.image_settings, "file_format"),
        (render, "engine filepath resolution_x resolution_y resolution_percentage film_transparent"),
        (shading, "light color_type show_shadows show_cavity show_object_outline")) for name in names.split()]
    world = bpy.data.worlds.new("bldg_render_world")
    world.color = (0.35, 0.35, 0.35)
    camera = bpy.data.objects.new("bldg_render_camera", bpy.data.cameras.new("bldg_render_camera"))
    scene.collection.objects.link(camera)
    written = []
    try:
        for o in others:
            o.hide_render = True
        scene.camera, scene.world, render.engine = camera, world, "BLENDER_WORKBENCH"
        render.resolution_x, render.resolution_y, render.resolution_percentage = 1600, 1000, 100
        render.image_settings.file_format, render.film_transparent = "PNG", False
        shading.light, shading.color_type = "STUDIO", "MATERIAL"  # the cited colors; check textures in the viewer
        shading.show_shadows = shading.show_cavity = shading.show_object_outline = True
        view.view_transform, view.exposure = "Standard", 1.3
        camera.data.clip_end = size * 10
        up = Vector((0, 0, 0.75))
        views = (("front", front, True), ("aerial", front + side * 0.8 + up, False), ("side", side, True), ("rear", up - front - side * 0.8, False))
        for name, direction, ortho in views:
            camera.data.type = "ORTHO" if ortho else "PERSP"
            camera.location = center + direction.normalized() * size * 1.5
            camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
            bpy.context.view_layer.update()
            corners = [c for o in objects for v in o.bound_box for c in o.matrix_world @ Vector(v)]
            if ortho:
                flat = [camera.matrix_world.inverted() @ Vector(corners[i:i + 3]) for i in range(0, len(corners), 3)]
                camera.data.ortho_scale = 2.16 * max(max(abs(p.x) for p in flat), max(abs(p.y) for p in flat) * 1.6)
            else:
                spot, _ = camera.camera_fit_coords(bpy.context.evaluated_depsgraph_get(), corners)
                camera.location = spot + (camera.matrix_world.to_3x3() @ Vector((0, 0, 1))) * size * 0.06
            path = out_dir / f"{date}-{name}.png"
            render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            written.append(str(path))
    finally:
        for o in others:
            o.hide_render = False
        for owner, name, value in saved:
            setattr(owner, name, value)
        lens = camera.data
        bpy.data.worlds.remove(world)
        bpy.data.objects.remove(camera)
        bpy.data.cameras.remove(lens)
    return written


def main(argv):
    parser = argparse.ArgumentParser(prog="build_scene.py")
    parser.add_argument("--building", required=True)
    parser.add_argument("--repo", default=str(data.REPO))
    parser.add_argument("--date", type=int)
    parser.add_argument("--timeline", action="store_true")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--out", help="GLB path, or the folder for --render")
    args = parser.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out = data.out_dir(args.building, args.repo)
    if args.render:
        result = {"blender": bpy.app.version_string, "renders": render_views(args.repo, args.building, args.date, args.out)}
    else:
        date = None if args.timeline else args.date
        path = Path(args.out) if args.out else out / ("timeline.glb" if date is None else f"{args.building}-{date}.glb")
        objects = build(args.repo, args.building, date)
        if date is not None and not objects:
            raise nothing_standing(date)
        info = manifest(args.repo, args.building, objects, export(objects, path), path.name, date)
        info_path = path.with_name("manifest.json" if date is None else f"{path.stem}.manifest.json")
        data.write_json(info_path, info)
        result = {"blender": info["blender"], "glb": str(path), "manifest": str(info_path), "nodes": len(info["glb_nodes"]),
                  "warnings": info["warnings"]}
    print("BLDG_RESULT " + json.dumps(result))


if __name__ == "__main__" and "--" in sys.argv:
    try:
        main(sys.argv[sys.argv.index("--") + 1:])
    except data.BldgError as e:  # the CLI passes this on with its fix
        print("BLDG_RESULT " + json.dumps({"error": e.message, "fix": e.fix}))
