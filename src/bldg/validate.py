"""All validator rules. Offline and deterministic: this code is the schema."""
import json
import math
import re
from collections import Counter

from .data import REPO
from .blender.generators import GENERATORS
from .data import (BUILDING_FIELDS, BUILDING_STATUSES, BUILDING_TYPES, CLAIM_FIELDS, COMPONENT_FIELDS, ELEVATION_FIELDS, GROUND_FIELDS, LANDSCAPE_FIELDS, LEVELS, LOCATION_FIELDS, RECORD_ID, SCHEMA_VERSION,
                   SOURCE_FIELDS, SOURCE_KINDS, SOURCE_STATUSES, linked_claims)
from .landscape import PROVIDERS
from .surfaces import SURFACES

BANNED = ("ground", "terrain", "lawn", "road", "tree", "fence", "vehicle", "person", "sky")
SITE_FEATURES = ("garden", "terrace")
SIZES = ("width", "depth", "height", "length", "radius", "span")
NEEDS_FINISH = ("volume", "roof", "wall", "tower", "apse")  # walls, roofs and foundations
TEXT = ("id", "name", "level", "generator", "replaces")  # fields that hold one string
REFS = ("sources", "derived_from", "claims")  # fields that hold a list of ids


def _year(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _link(v):
    return isinstance(v, dict) and list(v) == ["claim"] and isinstance(v["claim"], str)


def _decimals(v):
    """How many decimals a number was written with: 34.1507 is 4, about 11 m on the ground; 7 is about 1 cm."""
    text = repr(float(v))
    return 0 if "e" in text or "." not in text else len(text.split(".")[1].rstrip("0"))


def _fields(err, where, item, table):
    """Unknown fields are usually typos; missing required fields would break a build later."""
    for key in item:
        if key not in table:
            err("schema", where, f"unknown field '{key}'", f"remove it or fix the spelling; the fields are: {', '.join(table)} (docs/data-model.md)")
    for key, (required, what) in table.items():
        if required and key not in item:
            err("schema", where, f"missing field '{key}'", f"add \"{key}\" ({what}); see docs/data-model.md")


MODEL_EXTRA = {"shift", "roll_deg", "size_px", "residual_px", "quality"}  # written by bldg fit-camera


def _fitted(model):
    """What is wrong with the fields bldg fit-camera adds to view.model."""
    found = []
    if "shift" in model and not (isinstance(model["shift"], list) and len(model["shift"]) == 2 and all(_number(v) and -2 <= v <= 2 for v in model["shift"])):
        found.append("shift must be [x, y], each from -2 to 2 (fractions of the photo's width and height)")
    if "roll_deg" in model and not (_number(model["roll_deg"]) and -45 <= model["roll_deg"] <= 45):
        found.append("roll_deg must be a number from -45 to 45")
    if "size_px" in model and not (isinstance(model["size_px"], list) and len(model["size_px"]) == 2 and all(isinstance(v, int) and v > 0 for v in model["size_px"])):
        found.append("size_px must be [width, height] in whole pixels")
    if "residual_px" in model and not (_number(model["residual_px"]) and model["residual_px"] >= 0):
        found.append("residual_px must be a number of pixels, 0 or more")
    if "quality" in model and model["quality"] not in ("good", "rough", "failed"):
        found.append("quality must be good, rough or failed")
    if ("shift" in model or "roll_deg" in model) and "size_px" not in model:
        found.append("a shift or roll needs size_px, the photo's size it was fitted on")
    return found


def _ground(data, err, warn):
    """How high the building stands and how the ground lies: optional, but wrong ones would put it in the air or in the earth."""
    b, known, claims = data["building"], [s.get("id") for s in data["sources"]], [c.get("id") for c in data["claims"]]
    where, help_ = "building.json", "see docs/data-model.md, The ground around it"
    loc = b.get("location")
    up = loc.get("elevation") if isinstance(loc, dict) else None
    if isinstance(loc, dict) and up is None:
        warn("ground", where, "location.elevation is missing: the viewer shows no landscape", f"find the height above sea level of the model's z = 0; {help_}")
    elif up is not None and not isinstance(up, dict):
        err("building", where, "location.elevation must be an object", help_)
    elif up is not None:
        _fields(err, "building.json:location.elevation", up, ELEVATION_FIELDS)
        for key in ("height_m", "accuracy_m"):
            if key in up and not _number(up[key]):
                err("building", where, f"location.elevation.{key} must be a number", "write meters, not text")
        if _number(up.get("height_m")) and not -450 <= up["height_m"] <= 6000:
            err("building", where, "location.elevation.height_m is no height on Earth", "give meters above sea level")
        if _number(up.get("accuracy_m")) and up["accuracy_m"] <= 0:
            err("building", where, "location.elevation.accuracy_m must be above 0", "give your honest error margin in meters")
        if "level" in up and up["level"] not in LEVELS:
            err("building", where, f"location.elevation.level '{up['level']}' is not valid", f"use one of: {', '.join(LEVELS)}")
        for key in ("datum", "basis"):
            if key in up and not (isinstance(up[key], str) and up[key].strip()):
                err("building", where, f"location.elevation.{key} must say something", help_)
        ids = up.get("sources")
        if ids is not None and not (isinstance(ids, list) and ids and all(isinstance(i, str) for i in ids)):
            err("building", where, "location.elevation.sources must list at least one source id", "list the survey, plan or height data it comes from")
        for sid in ids if isinstance(ids, list) else []:
            if sid not in known:
                err("refs", where, f"location.elevation.sources points to '{sid}', which does not exist", "add that source or remove the reference")

    def points(v, size, least):
        return isinstance(v, list) and len(v) >= least and all(isinstance(p, list) and len(p) == size and all(_number(n) for n in p) for p in v)
    records = b.get("ground")
    if records is not None and not isinstance(records, list):
        err("building", where, "ground must be a list", help_)
    for n, r in enumerate(records if isinstance(records, list) else []):
        at = f"building.json:ground[{n}]"
        if not isinstance(r, dict):
            err("building", at, "must be an object", help_)
            continue
        _fields(err, at, r, GROUND_FIELDS)
        if "outline" in r and r["outline"] != "footprint" and not points(r["outline"], 2, 3):
            err("building", at, "outline must be \"footprint\" or at least 3 points [x, y]", "give model meters")
        if ("z" in r) == ("points" in r):
            err("building", at, "give either z or points", "z for level ground, points [[x, y, z], ...] for ground that slopes")
        if "z" in r and not _number(r["z"]) or "points" in r and not points(r["points"], 3, 1):
            err("building", at, "z must be a number and points a list of [x, y, z]", "give model meters")
        if "keep_relief" in r and not isinstance(r["keep_relief"], bool) or r.get("keep_relief") and "points" not in r:
            err("building", at, "keep_relief is true or false and needs points", help_)
        if r.get("blend_m") is not None and not (_number(r["blend_m"]) and r["blend_m"] > 0):
            err("building", at, "blend_m must be above 0", "give meters, or leave it out")
        if any(r.get(k) is not None and not _year(r[k]) for k in ("valid_from", "valid_to")) or (_year(r.get("valid_from")) and _year(r.get("valid_to")) and r["valid_from"] >= r["valid_to"]):
            err("dates", at, "valid_from and valid_to must be years, in order", "leave them out when it never changed")
        if isinstance(r.get("claim"), str) and r["claim"] not in claims:
            err("refs", at, f"claim points to '{r['claim']}', which does not exist", "add a claim that says how the ground lay here")
    land = b.get("landscape")
    if land is not None and not isinstance(land, dict):
        err("building", where, "landscape must be an object", help_)
    elif land is not None:
        _fields(err, "building.json:landscape", land, LANDSCAPE_FIELDS)
        names = land.get("height_data", [])
        if not isinstance(names, list) or any(n not in PROVIDERS for n in names):
            err("building", where, f"landscape.height_data has a name this code does not know: {names}", f"use: {', '.join(PROVIDERS)}")
        if "dry" in land and not (_number(land["dry"]) and 0 <= land["dry"] <= 1):
            err("building", where, "landscape.dry must be from 0 (green) to 1 (dry)", help_)
        works = land.get("earthworks", [])
        for i, w in enumerate(works if isinstance(works, list) else [None]):
            here = f"{where}:landscape.earthworks[{i}]"
            spots = [*w.get("along", []), w.get("outline")] if isinstance(w, dict) and isinstance(w.get("along", []), list) else []
            spots = [p for p in spots if p is not None]
            if not isinstance(w, dict) or set(w) - {"what", "along", "width_m", "outline", "sources"} or not w.get("what") or not spots or ("along" in w and not _number(w.get("width_m"))):
                err("building", here, "an earthwork needs what it is, and either `along` (lists of [lat, lon]) with `width_m` or an `outline` of [lat, lon]", help_)
            elif any(not points(line, 2, 2) or any(abs(q[0]) > 90 or abs(q[1]) > 180 for q in line) for line in spots):
                err("building", here, "points must be [lat, lon]", help_)
            elif not w.get("sources") or any(s not in known for s in w["sources"]):
                err("refs", here, "an earthwork needs a source that shows where it lies", "add the map it was read from to sources/")


def validate(data):
    """Return (errors, warnings), each a list of {rule, where, message, fix}."""
    errors, warnings = [], []

    def err(rule, where, message, fix):
        errors.append({"rule": rule, "where": where, "message": message, "fix": fix})

    def warn(rule, where, message, fix):
        warnings.append({"rule": rule, "where": where, "message": message, "fix": fix})

    for key in ("id", "name", "address"):
        if not data["building"].get(key):
            err("building", "building.json", f"missing '{key}'", f"add '{key}' to building.json")

    # identity: which building is this, where is it, does it stand? (playbooks/add-building.md, step 1)
    b = data["building"]
    if b.get("status_today") not in (None, *BUILDING_STATUSES):
        err("building", "building.json", f"status_today '{b.get('status_today')}' is not valid", f"use one of: {', '.join(BUILDING_STATUSES)}")
    elif b.get("status_today") in (None, "unknown"):
        warn("identity", "building.json", "status_today is unknown: nobody has checked whether it still stands",
             "look at current imagery, then set status_today to stands or gone (playbooks/add-building.md, step 1)")
    if "schema_version" in b and b["schema_version"] != SCHEMA_VERSION:
        newer = _year(b["schema_version"]) and b["schema_version"] > SCHEMA_VERSION
        err("schema", "building.json", f"schema_version is {b['schema_version']!r}, but this code reads {SCHEMA_VERSION}",
            "update bldg (git pull) and try again" if newer else f"migrate the files to version {SCHEMA_VERSION} (docs/data-model.md, Changing the schema)")
    loc = b.get("location")
    if loc is None:
        warn("identity", "building.json", "location is not confirmed", "match the building to a place on a map or aerial and set location, or log why you cannot in open_questions")
    elif not isinstance(loc, dict):
        err("building", "building.json", "location must be null or an object", "see docs/data-model.md, location")
    else:  # lat/lon is the model's origin; bearing, accuracy and the sources are what let someone check it and put the model on a globe
        _fields(err, "building.json:location", loc, LOCATION_FIELDS)
        for key in ("lat", "lon", "bearing_deg", "accuracy_m"):
            if key in loc and not _number(loc[key]):
                err("building", "building.json", f"location.{key} must be a number", f"write {key} as a number, not text")
        for key in ("origin", "basis"):
            if key in loc and not (isinstance(loc[key], str) and loc[key].strip()):
                err("building", "building.json", f"location.{key} must say something", f"describe it in words (docs/data-model.md, location)")
        if _number(loc.get("lat")) and not -90 <= loc["lat"] <= 90 or _number(loc.get("lon")) and not -180 <= loc["lon"] <= 180:
            err("building", "building.json", "location lat must be -90 to 90 and lon -180 to 180", "check that lat and lon are not swapped")
        if _number(loc.get("bearing_deg")) and not 0 <= loc["bearing_deg"] < 360:
            err("building", "building.json", "location.bearing_deg must be from 0 to under 360", "give the true compass bearing of the model's +Y axis, clockwise from north")
        if _number(loc.get("accuracy_m")) and loc["accuracy_m"] <= 0:
            err("building", "building.json", "location.accuracy_m must be above 0", "give your honest error margin in meters")
        elif _number(loc.get("accuracy_m")) and loc["accuracy_m"] > 5:
            warn("identity", "building.json", f"location.accuracy_m is {loc['accuracy_m']} m, too rough to put the model exactly on a globe",
                 "match the origin corner on a sharper map or aerial, then lower accuracy_m")
        if any(_number(loc.get(k)) and _decimals(loc[k]) < 6 for k in ("lat", "lon")):
            warn("identity", "building.json", "lat or lon has fewer than 6 decimals (4 decimals is about 11 m), so the pin looks rounded",
                 "write the coordinates you measured with all their decimals (7 is about 1 cm); accuracy_m says how far to trust them")
        ids = loc.get("sources")
        known = {s.get("id") for s in data["sources"]}
        if ids is not None and not (isinstance(ids, list) and ids and all(isinstance(i, str) for i in ids)):
            err("building", "building.json", "location.sources must list at least one source id", "list the maps or aerials the origin was matched on")
        for sid in ids if isinstance(ids, list) else []:
            if sid not in known:
                err("refs", "building.json", f"location.sources points to '{sid}', which does not exist", "add that source or remove the reference")

    _ground(data, err, warn)

    # what search and the catalog use to describe the building
    if b.get("type") not in BUILDING_TYPES:
        warn("catalog", "building.json", "type is missing" if not b.get("type") else f"type '{b.get('type')}' is not in the list",
             f"set type to one of: {', '.join(BUILDING_TYPES)}. To add a type, add it to BUILDING_TYPES in src/bldg/data.py and to docs/data-model.md")
    place = b.get("place")
    if place is None:
        warn("catalog", "building.json", "place is missing", 'set place to {"city": "...", "region": "...", "country": "US"}')
    elif not (isinstance(place, dict) and all(isinstance(place.get(k), str) and place[k].strip() for k in ("city", "region", "country"))):
        err("building", "building.json", "place needs text for city, region and country", 'write place as {"city": "Pasadena", "region": "CA", "country": "US"}')
    if not str(b.get("summary") or "").strip():
        warn("catalog", "building.json", "summary is missing", "write one to three plain sentences on what it is, for the homepage and for search")
    for key in ("tags", "also_called"):
        if key in b and not (isinstance(b[key], list) and all(isinstance(i, str) for i in b[key])):
            err("building", "building.json", f"{key} must be a list of text", f'write {key} as ["...", "..."]')

    # the fields a file may and must have
    _fields(err, "building.json", b, BUILDING_FIELDS)
    for name, table in (("sources", SOURCE_FIELDS), ("claims", CLAIM_FIELDS), ("components", COMPONENT_FIELDS)):
        for n, item in enumerate(data[name]):
            _fields(err, f"{name}:{item.get('id', n)}", item, table)

    # 0. the wrong type in these fields would break every check below, so stop here
    for name in ("sources", "claims", "components"):
        for n, item in enumerate(data[name]):
            for field in TEXT:
                if item.get(field) is not None and not isinstance(item[field], str):
                    err("refs", f"{name}[{n}]", f"{field} must be text", f"write {field} as \"...\"")
            for field in REFS:
                if field in item and not (isinstance(item[field], list) and all(isinstance(i, str) for i in item[field])):
                    err("refs", f"{name}[{n}]", f"{field} must be a list of ids", f"write {field} as [\"id\", ...]")
    if errors:
        return errors, warnings

    # 1. ids are unique
    for name in ("sources", "claims", "components"):
        for item_id, n in Counter(i.get("id") for i in data[name]).items():
            if not item_id:
                err("ids", name, "an entry has no id", "give every entry a short unique id")
            elif not RECORD_ID.fullmatch(str(item_id)):
                err("ids", f"{name}:{item_id}", "the id is also the file name, so it must be lowercase letters, digits, hyphens or underscores",
                    "rename it, and every reference to it, for example c-roof-pitch")
            elif n > 1:
                err("ids", f"{name}:{item_id}", f"id used {n} times", "rename the duplicates")
    sources, claims, components = ({i.get("id"): i for i in data[n]} for n in ("sources", "claims", "components"))

    def check_refs(where, field, ids, known, file):
        for i in ids:
            if i not in known:
                err("refs", where, f"{field} points to '{i}', which does not exist", f"add a record with id '{i}' to {file}/ or remove the reference")

    def check_span(where, item, required):
        a, b = item.get("valid_from"), item.get("valid_to")
        if (a is None and required) or (a is not None and not _year(a)):
            err("dates", where, "valid_from must be an integer year", "set valid_from to a year such as 1888")
        if b is not None and not _year(b):
            err("dates", where, "valid_to must be an integer year or null", "use null if it still exists")
        if _year(a) and _year(b) and a > b:
            err("dates", where, f"valid_from {a} is after valid_to {b}", "swap or correct the years")

    # years the inside really stood open to the sky (a ruin): each needs both years and a claim that shows it
    for r in (b.get("interior") or {}).get("roofless") or []:
        ok = isinstance(r, dict) and set(r) == {"valid_from", "valid_to", "claim"} and _year(r["valid_from"]) and _year(r["valid_to"]) and r["valid_from"] < r["valid_to"]
        claim = claims.get(r["claim"]) if ok else None
        if not ok:
            err("building", "building.json", "interior.roofless entries need valid_from, valid_to (years, in order) and claim", "see docs/data-model.md, interior")
        elif not claim or claim.get("level") == "guessed":
            err("refs", "building.json", f"interior.roofless needs a claim that shows it, not '{r['claim']}'", "add a claim, with its source, that the main room had no roof, or close the roof")

    # 7. sources
    for s in data["sources"]:
        where = f"sources:{s.get('id')}"
        if not re.match(r"https?://[^\s/]+", str(s.get("url") or "")):
            err("source", where, "url must be an http(s) link", "put the page's address in url")
        if s.get("kind") not in SOURCE_KINDS:
            err("source", where, f"unknown kind '{s.get('kind')}'", f"use one of: {', '.join(SOURCE_KINDS)}")
        if s.get("status") not in SOURCE_STATUSES:
            err("source", where, f"unknown status '{s.get('status')}'", "set status to 'unchecked' and run `bldg check-links`")
        date = s.get("date")
        if date is not None and not re.fullmatch(r"(before )?\d{4}(-\d{2}(-\d{2})?)?(/\d{4}(-\d{2}(-\d{2})?)?)?", str(date)):
            err("source", where, f"date {date!r} is not a date", "write YYYY, YYYY-MM, YYYY-MM-DD, a range like 2016/2026, or 'before 2025-05-10'")
        if date is not None and not s.get("date_basis"):
            err("source", where, "date has no date_basis", "say how the date is known in date_basis (caption, EXIF, upload date, what the picture shows)")
        if not isinstance(s.get("fail_count") or 0, int):
            err("source", where, "fail_count must be a whole number", "set it to 0 and run `bldg check-links`")
        view = s.get("view")
        if view is not None:
            fix = 'use {"lat": 34.15, "lon": -118.15, "heading_deg": 270, "shows": "east front", "approximate": true}'
            if not isinstance(view, dict):
                err("view", where, "view must be an object", fix)
                continue
            for key, low, high in (("lat", -90, 90), ("lon", -180, 180), ("heading_deg", 0, 360)):
                if not _number(view.get(key)) or not low <= view[key] <= high:
                    err("view", where, f"view.{key} must be a number from {low} to {high}", fix)
            if not isinstance(view.get("shows"), str) or not view["shows"].strip():
                err("view", where, "view.shows must say what the picture shows", fix)
            if not isinstance(view.get("approximate", False), bool):
                err("view", where, "view.approximate must be true or false", fix)
            model = view.get("model")
            if model is not None and not (isinstance(model, dict) and set(model) <= {"at", "look", "fov"} | MODEL_EXTRA and all(
                    isinstance(model.get(k), list) and len(model[k]) == 3 and all(_number(x) for x in model[k]) for k in ("at", "look"))
                    and (model.get("fov") is None or (_number(model["fov"]) and 5 <= model["fov"] <= 120))):
                err("view", where, "view.model must be {\"at\": [x, y, z], \"look\": [x, y, z], \"fov\": degrees (optional)} in model meters", "give where the camera stood, a point it looked at, in the model's own axes, and optionally the photo's vertical field of view (5 to 120)")
            elif model is not None:
                for problem in _fitted(model):
                    err("view", where, f"view.model: {problem}", "run `bldg fit-camera <source>` again, which writes these, or remove the field (docs/data-model.md, Fitting a camera)")
            extra = sorted(set(view) - {"lat", "lon", "heading_deg", "shows", "approximate", "model"})
            if extra:
                err("view", where, f"unknown view field(s): {', '.join(extra)}", fix)

    # 2. levels, 3. dates, 6. dead sources
    for c in data["claims"]:
        where, level = f"claims:{c.get('id')}", c.get("level")
        cited, parents = c.get("sources", []), c.get("derived_from", [])
        check_refs(where, "sources", cited, sources, "sources")
        check_refs(where, "derived_from", parents, claims, "claims")
        check_span(where, c, required=False)
        if not c.get("attribute"):
            err("claim", where, "missing attribute", "name the fact with a dotted key such as roof.pitch")
        if c.get("value") is None:
            err("claim", where, "missing value", "state the value the claim makes")
        if level not in LEVELS:
            err("level", where, f"unknown level '{level}'", f"use one of: {', '.join(LEVELS)}")
            continue
        if level == "documented":
            if not cited:
                err("level", where, "documented needs at least 1 source", "cite the source, or lower the level to inferred or guessed")
            if parents and all(claims.get(p, {}).get("level") in ("inferred", "guessed") for p in parents):
                err("level", where, "derived only from inferred or guessed claims, so it cannot be documented", "lower it to inferred")
        if level == "bracketed":
            if len(set(cited)) < 2:
                err("level", where, "bracketed needs at least 2 sources", "cite the source on each side of the range, or use inferred")
            both = c.get("valid_from") is not None and c.get("valid_to") is not None
            value = c.get("value")
            if not (both or (isinstance(value, list) and len(value) == 2) or re.search(r"\d{4}\s*(-|–|to)\s*\d{4}", str(value))):
                err("level", where, "bracketed must express a range", "set valid_from and valid_to, or a value such as '1920-1995'")
        if level == "inferred" and not (c.get("method") and (parents or cited)):
            err("level", where, "inferred needs method and (derived_from or a source)", "explain the reasoning in method and link what it rests on")
        if level == "guessed" and not c.get("method"):
            err("level", where, "guessed needs a method naming the rule or prior", "name the rule in method, e.g. 'typical roof pitch, 1880s Texas cottage'")
        seen, todo = set(), list(parents)
        while todo:
            p = todo.pop()
            if p not in seen:
                seen.add(p)
                todo += claims.get(p, {}).get("derived_from", [])
        if c.get("id") in seen:
            err("refs", where, "derived_from loops back to itself", "a claim cannot be its own evidence; break the loop")
        dead = [i for i in cited if sources.get(i, {}).get("status") == "dead"]
        if dead and len(dead) == len(cited) and level != "guessed" and not (level == "inferred" and parents):
            err("dead", where, "all its sources are dead", "find another source or lower the level to guessed with a method")
        elif dead:
            warn("dead", where, f"dead source: {', '.join(dead)}", "look for a replacement link")

    # 3, 4, 5, 8. components
    for c in data["components"]:
        where = f"components:{c.get('id')}"
        check_span(where, c, required=True)
        if c.get("valid_from") is not None and c.get("valid_from") == c.get("valid_to"):
            warn("dates", where, "valid_from equals valid_to, so it never appears", "widen the range or remove the component")
        check_refs(where, "claims", c.get("claims", []), claims, "claims")
        if not c.get("name"):
            err("component", where, "has no name", "add a short name; the viewer shows it")
        if not c.get("claims"):
            err("component", where, "has no claims", "cite at least one claim; add a guessed claim if there is no evidence")
        params, position = c.get("params"), c.get("position")
        if not isinstance(params, dict):
            err("params", where, "params must be an object", "write params as {\"width\": 5.5, ...} in meters")
            params = {}
        if not (isinstance(position, list) and len(position) == 3 and all(_number(v) or _link(v) for v in position)):
            err("component", where, "position must be [x, y, z] in meters", "measure from the south-west ground corner of the main volume")
            position = []
        for key, v in params.items():
            if isinstance(v, (dict, list)) and not _link(v) and '"claim":' in json.dumps(v):  # plain lists and maps (openings by side) are fine
                err("params", where, f"{key} cannot be read", "link a claim only as the direct value, {\"claim\": \"<id>\"}; inside lists write plain numbers")
            elif key in SIZES and not _link(v) and not (_number(v) and v > 0):
                err("params", where, f"{key} must be a number above 0, not {v!r}", "write it in meters")
        for i in linked_claims({"params": params, "position": position}):
            if i not in c.get("claims", []):
                err("params", where, f"uses the value of claim '{i}' without citing it", f"add '{i}' to this component's claims")
            elif i in claims and not _number(claims[i].get("value")):
                err("params", where, f"claim '{i}' is not a number, so it cannot set a dimension", "point at a claim whose value is a number in meters or degrees")
        if not _number(c.get("rotation_deg", 0)):
            err("component", where, "rotation_deg must be a number", "use 0 for no rotation")
        old = c.get("replaces")
        if old is not None:
            if old not in components or old == c.get("id"):
                err("replaces", where, f"replaces '{old}', which is not another component", "use the id of the component it swaps out, or null")
            elif components[old].get("valid_to") != c.get("valid_from"):
                err("replaces", where, f"starts {c.get('valid_from')} but '{old}' ends {components[old].get('valid_to')}",
                    "give the old part's valid_to and the new part's valid_from the same year")

        # 10. surface and color
        for key, rule, good, fix in (
                ("finish", "finish", lambda v: v in SURFACES, f"use one of: {', '.join(SURFACES)}"),
                ("color", "finish", lambda v: re.fullmatch(r"#[0-9a-fA-F]{6}", str(v)), "write the color as #rrggbb, from a cited color photo or guessed from the style (say which in method)")):
            v = c.get(key)
            if v is None:
                continue
            if not _link(v):
                err(rule, where, f"{key} must point at a claim", f"write {key} as {{\"claim\": \"<id>\"}}")
            elif v["claim"] not in c.get("claims", []):
                err(rule, where, f"{key} uses claim '{v['claim']}' without citing it", f"add '{v['claim']}' to this component's claims")
            elif v["claim"] in claims and not good(claims[v["claim"]].get("value")):
                err(rule, where, f"claim '{v['claim']}' has {key} value {claims[v['claim']].get('value')!r}", fix)
        if c.get("generator") in NEEDS_FINISH and c.get("finish") is None:
            warn("finish", where, "no finish, so it shows as plain grey", "add a finish.* claim for its material (playbooks/add-building.md, step 5) and point finish at it")

        name, feature = str(c.get("generator")), c.get("feature", "building")
        banned = [w for w in BANNED if w in name.lower()]
        if banned:
            err("parts-only", where, f"generator '{name}' makes a non-building object", "remove it: components are building parts only, the ground is just Z = 0")
        if feature not in ("building", *SITE_FEATURES):
            err("parts-only", where, f"unknown feature '{feature}'", "use building, garden or terrace")
        if name not in GENERATORS:
            if not banned:
                err("generator", where, f"unknown generator '{name}'", f"use one of: {', '.join(GENERATORS)}")
            continue
        gen = GENERATORS[name]
        own = (data.get("building") or {}).get("id")
        if gen.get("building") and gen["building"] != own:
            err("generator", where, f"'{name}' is {gen['building']}'s own generator", "move it into src/bldg/blender/generators.py and make it general, then use it here")
        bevel = c.get("bevel")
        if bevel is not None and not (_number(bevel) and 0 < bevel <= 0.3):
            err("params", where, "bevel must be a number of meters above 0 and at most 0.3", "use about 0.02 for stone and plaster edges, or leave it out")
        if name == "mesh_file":
            file = str(params.get("file", ""))
            path = REPO / file
            if not file.startswith(f"data/buildings/{own}/parts/") or not file.endswith(".glb") or ".." in file:
                err("params", where, f"mesh_file file {file!r} must be data/buildings/{own}/parts/<name>.glb", "save the part as a GLB in that folder")
            elif not path.is_file():
                err("params", where, f"{file} does not exist", "save the part there, or fix the path")
            elif path.stat().st_size > 10_000_000:
                err("params", where, f"{file} is over 10 MB", "lower its polygon count where it does not show, or build the part with generators")
        if gen["kind"] == "site" and feature not in SITE_FEATURES:
            err("parts-only", where, f"'{name}' is a site generator on a building part", "set feature to garden or terrace if a source shows one, else remove it")
        if gen["kind"] == "building" and feature in SITE_FEATURES:
            err("parts-only", where, f"feature '{feature}' needs a site generator, not '{name}'", "use terrace or planting, or drop the feature field")
        missing, extra = set(gen["required"]) - set(params), set(params) - set(gen["params"])
        if missing:
            err("params", where, f"'{name}' is missing {', '.join(sorted(missing))}", "add them to params, in meters")
        if extra:
            err("params", where, f"'{name}' does not take {', '.join(sorted(extra))}", f"it takes: {', '.join(gen['params'])}")
    return errors, warnings
