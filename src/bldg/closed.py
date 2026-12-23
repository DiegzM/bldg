"""Find where the inside of a building is open to the sky: a roof that does not meet a wall, a missing ceiling.

From points spread over each space (the `interior` walk area of building.json, and every `room` part), rays go out
in all directions. A ray that climbs at `MIN_ELEVATION` or more and hits nothing in a year the space stands has found
an opening to the sky. Points inside a solid part are skipped, and so are points that are outdoors: most level rays
escape, or some do and most of the sky overhead is open (a yard or a nook between wings that the walk area covers).
Years in `interior.roofless` of building.json (a ruin, with its claim) are left out for the walk area.
Low rays are ignored: doors and unglazed windows let level rays out, and that is not a hole in the roof.
"""
import math

from .geometry import Mesh, cast_all, nearest, need_numpy, sphere

MIN_ELEVATION = 30.0  # degrees above level: a ray climbing at least this steeply must hit the building
RAYS = 220  # over the whole sphere, from each point
SPACING = 2.5  # meters between points in a space
MAX_POINTS = 36  # per space


def _grid(x0, y0, x1, y1, inset=0.6):
    xs = _steps(x0 + inset, x1 - inset)
    ys = _steps(y0 + inset, y1 - inset)
    while len(xs) * len(ys) > MAX_POINTS:
        xs, ys = (xs[::2] if len(xs) >= len(ys) else xs), (ys[::2] if len(ys) > len(xs) else ys)
    return [(x, y) for x in xs for y in ys]


def _steps(a, b):
    if b <= a:
        return [(a + b) / 2]
    n = max(1, math.ceil((b - a) / SPACING))
    return [a + (b - a) * (i + 0.5) / n for i in range(n)]


def spaces(d):
    """The spaces to test: (name, points in model meters, first year, first year gone)."""
    found = []
    interior = d["building"].get("interior")
    if interior and interior.get("walk"):
        (x0, y0), (x1, y1) = interior["walk"]
        heights = [interior["eye"][2] if interior.get("eye") else 1.6]
        if interior.get("ceiling") and interior["ceiling"] > heights[0] + 3:
            heights.append(round(interior["ceiling"] - 1.5, 2))
        pts = [(x, y, z) for x, y in _grid(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)) for z in heights]
        found.append(("interior walk area", pts, None, None))
    for c in d["components"]:
        if c.get("generator") != "room":
            continue
        p = c["params"]
        t, floor = p.get("thickness", 0.3), p.get("floor", 0.0)
        z = floor + min(1.6, max(0.3, (p["height"] - floor) * 0.5))
        local = _grid(t, t, p["width"] - t, p["depth"] - t, inset=0.4)
        turn = math.radians(c.get("rotation_deg") or 0)
        ox, oy, oz = c["position"]
        pts = [(ox + x * math.cos(turn) - y * math.sin(turn), oy + x * math.sin(turn) + y * math.cos(turn), oz + z) for x, y in local]
        found.append((f"room {c['id']}", pts, c.get("valid_from"), c.get("valid_to")))
    return found


def find(glb, d, min_elevation=MIN_ELEVATION):
    """Every opening to the sky, one entry per space and place, biggest first."""
    need_numpy()
    import numpy as np
    mesh = Mesh.load(glb)
    if not len(mesh.tris):
        return [], {"spaces": 0, "points": 0}
    dirs = sphere(RAYS)
    elevation = np.degrees(np.arcsin(np.clip(dirs[:, 2], -1, 1)))
    climbing = elevation >= min_elevation
    level = np.abs(elevation) <= 15
    steep = elevation >= 60
    spacing = math.degrees(math.sqrt(4 * math.pi / len(dirs)))
    near = (dirs @ dirs.T) >= math.cos(math.radians(2.2 * spacing))
    starts = [e.get("valid_from") for _, e in mesh.parts if isinstance(e.get("valid_from"), int)]
    eras = mesh.years() or [None]
    alive_by_year = {}
    for year in eras:
        keep = np.array([(e.get("valid_from", -10**9) <= year) and (e.get("valid_to") is None or year < e["valid_to"]) for _, e in mesh.parts]) if year is not None else np.ones(len(mesh.parts), bool)
        alive_by_year[year] = keep[mesh.part]
    findings, stats = [], {"spaces": 0, "points": 0, "skipped_inside_solid": 0, "skipped_outdoors": 0}
    first = min(starts) if starts else None
    roofless = [(r["valid_from"], r["valid_to"]) for r in (d["building"].get("interior") or {}).get("roofless") or []]
    for name, points, start, end in spaces(d):
        stats["spaces"] += 1
        years = [y for y in eras if (y is None or ((start or first or y) <= y and (end is None or y < end)))]
        if name == "interior walk area":  # a ruin: the sources say it had no roof in these years
            years = [y for y in years if y is None or not any(a <= y < b for a, b in roofless)]
        for point in points:
            hits = cast_all(mesh, point, dirs)
            stats["points"] += 1
            for year in years:
                if year is not None and not alive_by_year[year].any():
                    continue
                dist, which, facing = nearest(mesh, dirs, hits, alive_by_year[year])
                missed = which < 0
                if np.mean(facing < 0) > 0.5:
                    stats["skipped_inside_solid"] += 1
                    continue
                if np.mean(missed[level]) > 0.4 or (np.mean(missed[level]) > 0.1 and np.mean(missed[steep]) > 0.5):  # a yard or a nook between wings
                    stats["skipped_outdoors"] += 1
                    continue
                for i in np.nonzero(missed & climbing)[0]:
                    around = near[i] & ~missed
                    reach = float(np.median(dist[around])) if around.any() else 4.0
                    at = np.asarray(point) + dirs[i] * reach
                    findings.append({"space": name, "year": year, "from": [round(v, 2) for v in point], "at": at,
                                     "elevation": float(elevation[i]), "dir": dirs[i]})
    return _group(findings), stats


def _group(findings):
    """One entry per space and place (openings within 1.5 m), with the years it is open and how many rays saw it."""
    import numpy as np
    groups = []
    for f in findings:
        for g in groups:
            if g["space"] == f["space"] and np.linalg.norm(g["_at"] - f["at"]) < 1.5:
                g["rays"] += 1
                g["years"].add(f["year"])
                g["steepest_deg"] = max(g["steepest_deg"], round(f["elevation"], 1))
                g["_all"].append(f["at"])
                break
        else:
            groups.append({"space": f["space"], "_at": f["at"], "_all": [f["at"]], "rays": 1, "years": {f["year"]}, "seen_from": f["from"],
                           "looking": [round(float(v), 2) for v in f["dir"]], "steepest_deg": round(f["elevation"], 1)})
    out = []
    for g in groups:
        pts = np.array(g["_all"])
        out.append({"space": g["space"], "at": [round(float(v), 2) for v in pts.mean(axis=0)],
                    "extent": [[round(float(v), 1) for v in pts.min(axis=0)], [round(float(v), 1) for v in pts.max(axis=0)]],
                    "rays": g["rays"], "steepest_deg": g["steepest_deg"], "seen_from": g["seen_from"], "looking": g["looking"],
                    "years": sorted(y for y in g["years"] if y is not None) or None})
    return sorted(out, key=lambda e: -e["rays"])
