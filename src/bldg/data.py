"""Load and save the JSON for one building, plus the few rules everything shares.

Layout of data/buildings/<id>/: building.json, then one folder each for sources, claims and components,
holding one <record id>.json per record. Two people adding records never touch the same file.
"""
import datetime as dt
import hashlib
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RECORDS = ("sources", "claims", "components")  # a folder each, one <id>.json per record
FIT_SUFFIX = ".fit.json"  # sources/<id>.fit.json: the pixel <-> model pairs bldg fit-camera reads
RECORD_ID = re.compile(r"[a-z0-9][a-z0-9_-]*")  # ids are file names; lowercase so macOS and Linux agree

# Strongest first. A component shows the weakest level among its claims.
LEVELS = {
    "documented": "a source states it directly; needs at least 1 source",
    "bracketed": "a date range bounded by sources; needs at least 2 sources and an expressed range",
    "inferred": "reasoned from facts; needs method and (derived_from or at least 1 source)",
    "guessed": "no evidence; needs method naming the rule or prior",
}
SOURCE_KINDS = ("record", "map", "photo", "drawing", "text", "rights")
BUILDING_STATUSES = ("stands", "gone", "unknown")  # status_today in building.json
# A starting list for `type`, close to OpenStreetMap's building values. To add one, add it here and in docs/data-model.md.
BUILDING_TYPES = ("house", "apartments", "church", "school", "civic", "commercial", "industrial", "farm", "hotel", "hospital", "theater", "station", "temple", "mosque")
SOURCE_STATUSES = ("unchecked", "ok", "suspect", "dead", "blocked", "needs_browser")

SCHEMA_VERSION = 1  # change it when a field is renamed, removed or changes meaning; docs/data-model.md, "Changing the schema"

# The schema in one place: {field: (required, what it holds)}. `validate` enforces it, `bldg describe` prints it, and a test checks
# that docs/data-model.md and AGENTS.md mention every field name. Optional fields may be left out.
BUILDING_FIELDS = {
    "schema_version": (True, "whole number, 1 today: which version of this format the files use"),
    "id": (True, "the folder name: lowercase words joined by hyphens"),
    "name": (True, "the building's usual name"),
    "address": (True, "street address, city, state"),
    "type": (True, "one word from the type list (house, church, school ...); null until known"),
    "place": (True, "{city, region, country}; null until known"),
    "summary": (True, "one to three plain sentences on what it is; empty until written"),
    "status_today": (True, "stands, gone or unknown"),
    "location": (True, "null, or where the model's origin is on Earth (see the location fields)"),
    "not_confused_with": (True, "other buildings that share the name, address or site; [] only after looking"),
    "orientation": (True, "which way the front faces and how the model's axes run; null if unknown"),
    "notes": (True, "free text for the editor"),
    "open_questions": (True, "what is still unknown, one sentence each"),
    "searched": (True, "searches already done, so nobody repeats them"),
    "tags": (False, "lowercase words: style, denomination, architect, era"),
    "also_called": (False, "other names people use for it"),
    "history": (False, "dated events: [{year, text, sources}]"),
    "interior": (False, "{eye, target, walk, ceiling, cut} in model meters; switches on the Cutaway and Inside views"),
    "ended": (False, "only for a gone building: how we know it is gone"),
    "seen_from": (False, "the corner the viewer opens on, such as south-east"),
    "ground": (False, "the ground's shape at the building, by year, where the height data is not good enough: a list (see the ground fields)"),
    "landscape": (False, "which height data the landscape is made from and its tone (see the landscape fields); left out, the country's best is used"),
}
LOCATION_FIELDS = {
    "lat": (True, "latitude of the model origin, WGS84 degrees, at least 6 decimals"),
    "lon": (True, "longitude of the model origin, WGS84 degrees, at least 6 decimals"),
    "bearing_deg": (True, "true compass bearing of the model's +Y axis, clockwise from north, 0 up to 360"),
    "accuracy_m": (True, "your honest error margin for the origin, in meters"),
    "origin": (True, "in words, which point the model's (0, 0, 0) is, e.g. the south-west ground corner of the nave"),
    "basis": (True, "how it was matched, so someone else can repeat it"),
    "sources": (True, "ids of the maps or aerials it was matched on; at least one"),
    "elevation": (False, "how high the model's z = 0 is above the sea (see the elevation fields); without it the viewer shows no landscape"),
}
ELEVATION_FIELDS = {  # location.elevation
    "height_m": (True, "height of the model's z = 0 above sea level, in meters"),
    "datum": (True, "which sea level: NAVD88, NGF-IGN69, EGM2008, the national one ..."),
    "accuracy_m": (True, "your honest error margin for that height, in meters"),
    "level": (True, "documented, bracketed, inferred or guessed"),
    "basis": (True, "where the number comes from and what it was compared with"),
    "sources": (True, "ids of the surveys, plans or height data; at least one"),
}
GROUND_FIELDS = {  # one record of `ground`
    "outline": (True, "[[x, y], ...] in model meters, or \"footprint\": the place the record holds for"),
    "claim": (True, "id of the claim that says how the ground lay here and how we know"),
    "z": (False, "level ground at this height (model z)"),
    "points": (False, "[[x, y, z], ...]: spot heights, joined by flat slopes; give z or points"),
    "keep_relief": (False, "true: shift the height data so it passes through the points, and keep its shape between them"),
    "blend_m": (False, "how far outside the outline the ground runs back to the height data; left out, a gentle slope"),
    "valid_from": (False, "first year it lay so; left out, always"), "valid_to": (False, "first year it no longer did; null if still"),
}
LANDSCAPE_FIELDS = {
    "height_data": (False, "names of height data, best first (bldg landscape --list)"),
    "dry": (False, "0 green to 1 dry: the ground's tone, a matter of climate and never evidence"),
    "earthworks": (False, "big modern diggings and banks to take out: a list of {what, along, width_m, sources} or {what, outline, sources}"),
}
SOURCE_FIELDS = {
    "id": (True, "file name without .json"), "url": (True, "http(s) link to the page or file"),
    "title": (True, "short name, a colon, then what it is"), "kind": (True, "record, map, photo, drawing, text or rights"),
    "status": (True, "unchecked for a new source; bldg check-links sets the rest"),
    "note": (False, "one line on what it contains"), "archive_url": (False, "an archived copy of the page"),
    "sha256": (False, "set by check-links"), "content_type": (False, "set by check-links"), "retrieved_at": (False, "set by check-links"),
    "last_checked": (False, "set by check-links"), "fail_count": (False, "set by check-links"),
    "date": (False, "when it was made or taken: YYYY, YYYY-MM, YYYY-MM-DD, a range YYYY/YYYY, or before YYYY-MM-DD"),
    "date_basis": (False, "how the date is known: caption, EXIF, upload date, what the picture shows"),
    "author": (False, "photographer, writer or maker, as credited"), "publisher": (False, "the site, archive or paper it is published in"),
    "view": (False, "photos only: {lat, lon, heading_deg, shows, approximate, model}; model is {at, look} in model meters"),
}
CLAIM_FIELDS = {
    "id": (True, "file name without .json"), "attribute": (True, "short dotted key such as roof.pitch_deg"),
    "value": (True, "the fact; a number for _m and _deg attributes"), "level": (True, "documented, bracketed, inferred or guessed"),
    "valid_from": (False, "first year it is true; null if always"), "valid_to": (False, "first year it is no longer true; null if still"),
    "sources": (False, "source ids; documented needs 1, bracketed needs 2"), "locator": (False, "where in the source: sheet, page, caption"),
    "method": (False, "how it was reasoned; required for inferred and guessed"), "derived_from": (False, "claim ids an inferred claim rests on"),
    "note": (False, "anything a reader should know"),
}
COMPONENT_FIELDS = {
    "id": (True, "file name without .json"), "name": (True, "about 28 characters, shown in the panel"),
    "generator": (True, "a generator name from bldg describe"), "params": (True, "that generator's parameters, in meters"),
    "position": (True, "[x, y, z] of the part's south-west corner, in model meters"), "valid_from": (True, "first year it stands"),
    "claims": (True, "ids of the claims that support it"),
    "valid_to": (False, "first year it no longer stands; null if still"), "rotation_deg": (False, "turn around Z, default 0"),
    "replaces": (False, "id of the part this one swaps out"), "finish": (False, "{\"claim\": id}: surface texture"),
    "color": (False, "{\"claim\": id}: a #rrggbb color claim"), "feature": (False, "garden or terrace, for site parts only"),
    "note": (False, "shown to visitors"), "build_note": (False, "for whoever edits the model"),
    "bevel": (False, "round sharp edges by this many meters (0.01 to 0.05)"),
}


class BldgError(Exception):
    """An error that tells the reader what to do about it."""

    def __init__(self, message, fix):
        super().__init__(message)
        self.message, self.fix = message, fix


def buildings(repo=REPO):
    return sorted(p.parent.name for p in (Path(repo) / "data/buildings").glob("*/building.json"))


def resolve(building_id=None, repo=REPO):
    ids = buildings(repo)
    if building_id in ids:
        return building_id
    if building_id is None and len(ids) == 1:
        return ids[0]
    what = f"unknown building '{building_id}'" if building_id else "which building?"
    raise BldgError(what, f"pass --building with one of: {', '.join(ids) or '(none yet: run bldg new <id> --name ... --address ...)'}")


def valid_id(building_id):
    return bool(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", building_id))


def scaffold(building_id, name, address):
    """The data of a brand-new building: building.json plus three empty record lists. It passes validate with warnings: nobody has identified it yet."""
    return {
        "building": {"schema_version": SCHEMA_VERSION, "id": building_id, "name": name, "address": address, "type": None, "place": None, "summary": "",
                     "status_today": "unknown", "location": None,
                     "not_confused_with": [], "orientation": None, "notes": "", "open_questions": [], "searched": []},
        "sources": [], "claims": [], "components": []}


def data_dir(building_id, repo=REPO):
    return Path(repo) / "data/buildings" / building_id


def out_dir(building_id, repo=REPO):
    return Path(repo) / "out" / building_id


def _read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise BldgError(f"{path.parent.name}/{path.name} is not valid JSON: {e}", f"fix the syntax in {path}")


def load(building_id, repo=REPO):
    """Return {'building': {...}, 'sources': [...], 'claims': [...], 'components': [...]}, each list sorted by id."""
    folder = data_dir(building_id, repo)
    building = _read(folder / "building.json") if (folder / "building.json").exists() else {}
    if not isinstance(building, dict):
        raise BldgError("building.json must be an object", "see docs/data-model.md")
    data = {"building": building}
    for kind in RECORDS:
        if (folder / f"{kind}.json").exists():
            raise BldgError(f"{kind}.json is the old single-file layout", f"put each record in {kind}/<id>.json instead (docs/data-model.md)")
        data[kind] = []
        for path in sorted((folder / kind).glob("*.json"), key=lambda p: p.stem):
            if path.name.endswith(FIT_SUFFIX):
                continue  # a camera fit's pairs, next to its source (bldg fit-camera), not a record
            record = _read(path)
            if not isinstance(record, dict):
                raise BldgError(f"{kind}/{path.name} must be an object", "see docs/data-model.md")
            if record.get("id") != path.stem:
                raise BldgError(f"{kind}/{path.name} has id {record.get('id')!r}, but its file name says '{path.stem}'",
                                "make the id and the file name match: rename the file or change the id")
            data[kind].append(record)
    return data


def write_json(path, value):
    """Write indented JSON with a final newline. A file whose content would not change is left alone."""
    path = Path(path)
    text = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def save_records(building_id, kind, records, repo=REPO):
    """Write each record to <kind>/<id>.json. Only the files that changed are touched. Removing a record means deleting its file."""
    for record in records:
        if not RECORD_ID.fullmatch(str(record.get("id"))):
            raise BldgError(f"{kind} id {record.get('id')!r} cannot be a file name",
                            "use lowercase letters, digits, hyphens and underscores, starting with a letter or digit")
        write_json(data_dir(building_id, repo) / kind / f"{record['id']}.json", record)


def data_hash(building_id, repo=REPO):
    """Hash of the data itself, so it stays the same however the files are laid out."""
    text = json.dumps(load(building_id, repo), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def write_bundle(building_id, repo=REPO):
    """out/<id>/data.json: all the data in one file for the viewer, so a published site needs only out/."""
    write_json(out_dir(building_id, repo) / "data.json", load(building_id, repo))


def is_validated(building_id, repo=REPO):
    stamp = out_dir(building_id, repo) / ".validated"
    return stamp.exists() and stamp.read_text().strip() == data_hash(building_id, repo)


def require_validated(building_id, repo=REPO):
    if not is_validated(building_id, repo):
        raise BldgError("the data has not passed validate since it last changed",
                        f"run `bldg validate --building {building_id}`, fix any errors, then build again")


def alive(item, year):
    """The one lifespan rule: valid_from <= year < valid_to, where null means still standing."""
    end = item.get("valid_to")
    return item["valid_from"] <= year and (end is None or year < end)


def latest_year(components):
    """This year, or the last year anything stood if the building is gone."""
    ends = [c.get("valid_to") for c in components]
    today = dt.date.today().year
    return today if not ends or None in ends else min(today, max(ends) - 1)


def component_level(component, claims_by_id):
    """Weakest level among the component's claims."""
    order = list(LEVELS)
    return max((claims_by_id[c]["level"] for c in component["claims"]), key=order.index)


def linked_claims(component):
    """Claim ids that params or position point at with {"claim": "<id>"}."""
    values = [*component.get("params", {}).values(), *component.get("position", [])]
    return [v["claim"] for v in values if isinstance(v, dict) and "claim" in v]


def looks(component, claims_by_id):
    """(surface, color) from the claims that `finish` and `color` point at; None where the part has none."""
    return tuple(claims_by_id[component[k]["claim"]]["value"] if component.get(k) else None for k in ("finish", "color"))


def resolved(component, claims_by_id):
    """(params, position) with each {"claim": id} replaced by that claim's number, so a changed claim changes the model."""
    def number(v):
        return claims_by_id[v["claim"]]["value"] if isinstance(v, dict) and "claim" in v else v
    return {k: number(v) for k, v in component["params"].items()}, [number(v) for v in component["position"]]
