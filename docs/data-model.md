# Data model (schema_version 1)

All data is plain JSON under `data/buildings/<building-id>/`, one file per record. Dates are integer years. `null` in `valid_to` means "still exists".

## Schema at a glance
Every field a file may have. A field marked required must be there (an unknown field or a missing required one is a validator error); an optional field may be left out. `bldg describe` prints this list from the code, and the sections below explain each field.

| file | required | optional |
|---|---|---|
| `building.json` | `schema_version`, `id`, `name`, `address`, `type`, `place`, `summary`, `status_today`, `location`, `not_confused_with`, `orientation`, `notes`, `open_questions`, `searched` | `tags`, `also_called`, `history`, `interior`, `ended`, `seen_from` |
| `location` | `lat`, `lon`, `bearing_deg`, `accuracy_m`, `origin`, `basis`, `sources` | - |
| `sources/<id>.json` | `id`, `url`, `title`, `kind`, `status` | `note`, `date`, `date_basis`, `author`, `publisher`, `archive_url`, `sha256`, `content_type`, `retrieved_at`, `last_checked`, `fail_count`, `view` |
| `claims/<id>.json` | `id`, `attribute`, `value`, `level` | `valid_from`, `valid_to`, `sources`, `locator`, `method`, `derived_from`, `note` |
| `components/<id>.json` | `id`, `name`, `generator`, `params`, `position`, `valid_from`, `claims` | `valid_to`, `rotation_deg`, `replaces`, `finish`, `color`, `feature`, `note`, `build_note`, `bevel` |

`schema_version` is the version of this format. It is 1 today. See "Changing the schema" at the end.

## Layout: one file per record
```
data/buildings/<building-id>/
  building.json              the building itself (identity, status, location, notes)
  sources/<source-id>.json   one link per file
  claims/<claim-id>.json     one fact per file
  components/<part-id>.json  one building part per file
  reports/run-N.md           what each build review found
  cover.jpg                  optional homepage picture (a screenshot of our own model)
```
- A record file holds **one JSON object** (not a list). Its file name is its `id` plus `.json`, and the `id` inside must match: the loader refuses a mismatch.
- Ids are lowercase letters, digits, hyphens and underscores, starting with a letter or digit, because the id is the file name. Use short readable ids such as `c-roof-pitch` or `post_1927`.
- Files are UTF-8 JSON, indented 2 spaces, with a final newline, and keys in the order the examples below show. `bldg` writes exactly this and never rewrites a file whose content did not change, so a git diff shows only real changes.
- Two people adding records touch different files, so their changes do not conflict. Change a record by editing its file. Remove a record by deleting its file, then run `bldg validate` to find what still points at it.
- Order does not matter. `bldg` reads each folder sorted by id.
- `bldg build` also writes `out/<building-id>/data.json`, all of the building's data in one file, for the viewer.

## building.json
```json
{
  "schema_version": 1,
  "id": "pasadena-st-andrews",
  "name": "St. Andrew Catholic Church",
  "address": "311 N Raymond Ave, Pasadena, CA",
  "type": "church",
  "place": {"city": "Pasadena", "region": "CA", "country": "US"},
  "tags": ["catholic", "romanesque"],
  "summary": "One to three plain sentences on what it is.",
  "status_today": "stands | gone | unknown",
  "location": {
    "lat": 34.1505841, "lon": -118.1496159, "bearing_deg": 0.0, "accuracy_m": 2,
    "origin": "the south-west ground corner of the nave: model (0, 0, 0)",
    "basis": "how it was matched: what was fitted to what, and how well it agreed",
    "sources": ["la_county", "osm_raymond_ave"]
  },
  "not_confused_with": [{"name": "All Saints Church", "address": "132 N Euclid Ave", "why": "a different church a mile away"}],
  "orientation": "front facade faces <direction, or null if unknown>",
  "notes": "free text",
  "open_questions": ["Which Sanborn sheet covers this lot?"],
  "searched": [
    {"where": "UT Sanborn index", "query": "Brenham 1901", "result": "sheets listed, lot not yet identified", "date": "2026-12-15"}
  ]
}
```
`status_today`: `stands`, `gone` or `unknown`. `bldg new` starts it as `unknown`, and `bldg next` asks for it before anything else.
`type`: one word from the list: house, apartments, church, school, civic, commercial, industrial, farm, hotel, hospital, theater, station (close to OpenStreetMap's building values). To add one, add it to `BUILDING_TYPES` in `src/bldg/data.py` and to this list. A type not in the list is a warning, not an error.
`place`: `{"city", "region", "country"}`, all text (region is the state or province, country a short code such as `US`). Search filters on it.
`tags` and `also_called` (optional): lists of text. Tags are free lowercase words (style, denomination, architect, era). `also_called` holds other names people use.
`location`: `null` until the building is pinned. When set it says where the model's **origin** is on Earth, and every field is required:
- `origin`: in words, which point the model's (0, 0, 0) is. Make it a corner you can find on a plan: the south-west ground corner of the main volume (for a church, of the nave).
- `lat`, `lon`: that point in WGS84 degrees. Write them with all the decimals you measured, **at least 6** (4 decimals is about 11 m, 6 about 0.1 m, 7 about 1 cm); fewer is a warning because the pin looks rounded.
- `bearing_deg`: the true compass bearing of the model's +Y axis, clockwise from north, 0 up to but not including 360. A model whose +Y points north has 0.
- `accuracy_m`: your honest error margin for the origin in meters. This is how far to trust the point, not how many digits it has. Above 5 is a warning.
- `basis`: how you matched it, so someone else can repeat it: what was fitted to what and how well it agreed.
- `sources`: ids of the maps, outlines or aerials it was matched on (at least one, and they must exist).
With these a viewer can put the model on a globe exactly where it stood. A pin from a search or geocoder is not a measurement of the origin: do not use one. If you cannot pin it, leave `location` null and say why in `open_questions`.
`not_confused_with`: other buildings that share the name, a similar name, the address or the site. Empty only after you looked.
`ended` (only for a building that is gone): one or two sentences on how we know. Every component then has a `valid_to`. If the end is only bracketed, use the first year a source shows it gone and say so in the claim.
`searched` records negative and partial searches so nobody repeats them.
`history` (optional): `[{"year": 1903, "text": "one sentence", "sources": ["sanborn_1903"]}]`. Dated events, also from before the building or where the model does not change. The viewer lists them and marks them on the timeline.
`summary`: one to three plain sentences on what the building is, for the homepage box and for search. Required (a warning if missing).
`interior` (optional, only when rooms are modeled): `{"eye": [x, y, z], "target": [x, y, z], "walk": [[x0, y0], [x1, y1]], "ceiling": z}` in model meters: where you stand, what you look at, the floor area you can move over, and how high you can go (leave `ceiling` out to stay at eye level). It switches on the Cutaway and Inside views.
`seen_from` (optional): the corner the viewer opens on, such as `"south-east"`.

Next to the data files a building can have `cover.jpg` (the homepage picture). It is a picture of our own model, never of a source. There are no videos. How to make it: `docs/viewer-spec.md`, "Homepage".

### Pinning the origin
1. Get an outline of the building from a map you can cite: a county or city building footprint, an OpenStreetMap outline, or trace the roof on a dated aerial. Convert its corners to meters east and north of one reference point.
2. Take the footprint of the model (the parts standing in the year of the outline) in the same meters.
3. Move and turn the footprint until it overlaps the outline best. A small grid search over shift and rotation is enough. The shift gives the origin's position, the rotation gives `bearing_deg`.
4. Measure the leftover: how far the model's edges lie from the outline's. That, and how good the outline is, sets `accuracy_m`. If rotating by a degree or two barely changes the fit, take the bearing from the streets and the outline's own edges and say so in `basis`.
5. Convert the origin back to latitude and longitude, keep every decimal, and look at the point on a map once.

## sources/<id>.json
```json
{
  "id": "habs_record",
  "url": "https://www.loc.gov/item/tx0751/",
  "title": "HABS record: TX-3413",
  "kind": "record",
  "note": "one line on what it contains",
  "date": "1934-06",
  "date_basis": "caption on the sheet",
  "author": "Historic American Buildings Survey",
  "publisher": "Library of Congress",
  "archive_url": null,
  "sha256": null,
  "content_type": null,
  "retrieved_at": null,
  "last_checked": null,
  "status": "unchecked",
  "fail_count": 0,
  "view": {"lat": 34.15058, "lon": -118.14885, "heading_deg": 300, "shows": "east front and tower", "approximate": true}
}
```
- `title`: a short name, a colon, then what it is ("HABS sheet 4: section C-C and east elevation"). The viewer shows the short name and combines names that differ only in their last number.
- `date` (optional, but find it for every photo and drawing): when it was made or taken, as precisely as you can show it: `YYYY`, `YYYY-MM`, `YYYY-MM-DD`, a range `2016/2026`, or `before 2025-05-10`. `date_basis` says how you know (a caption, the photo's EXIF data, an upload date in the page or the file address, what the picture shows, such as a part known to date from a given year); a `date` without a `date_basis` is an error. This is what lets a photo count as evidence for a given year.
- `author` and `publisher` (optional): who made it, as credited (a watermark counts), and the site, archive or paper it is published in. Leave them out rather than guess.
- `kind`: record | map | photo | drawing | text | rights. `photo` also covers street-level and aerial imagery; `map` is for drawn maps.
- `view` (optional, for photos, with `model` inside for interiors): where the camera stood and which way it looked. `lat`, `lon` in degrees, `heading_deg` clockwise from north (0 = looking north, 90 = looking east), `shows` in a few words. Set `approximate: true` when you matched the spot by eye and not from the photo's own GPS record. For a photo taken inside, or of one part, add `model`: `{"at": [x, y, z], "look": [x, y, z], "fov": 50}` in model meters, where the camera stood, a point it looked at, and optionally the photo's vertical field of view in degrees (5 to 120; the viewer's own is 32), so anyone can put a camera there and compare (`bldg shot --source <id> --overlay <photo>`). For a vertical aerial, give the point below the camera, `heading_deg` 0, and say "from above" in `shows`. A page with many photos gets the view of its main outside picture. The photo-match review uses these to place its cameras.
- `status`: unchecked | ok | suspect | dead | blocked | needs_browser
- Only `check-links` writes `status`, `fail_count`, `last_checked`, `sha256`, `content_type`, `retrieved_at`.

## claims/<id>.json
```json
{
  "id": "c-built-1888",
  "attribute": "built",
  "value": "1888",
  "valid_from": 1888,
  "valid_to": null,
  "level": "documented",
  "sources": ["habs_record"],
  "locator": "catalog summary",
  "method": null,
  "derived_from": [],
  "note": ""
}
```
`attribute` is a short dotted key such as `built`, `roof.type`, `roof.pitch_deg`, `porch.built`, `footprint.width_m`. The viewer turns it into a label, so use plain words. End it in `_m` or `_deg` when the value is a number in meters or degrees. Surfaces use `finish.<part>` (e.g. `finish.walls`, `finish.roof`, `finish.foundation`, `finish.trim`) with the surface word as the `value`.

### Levels and the rules the validator enforces
| level | meaning | required |
|---|---|---|
| documented | a source states it directly | at least 1 source |
| bracketed | a range, from sources that bound it | at least 2 sources, and `valid_from`/`valid_to` or `value` expresses the range |
| inferred | follows from documented facts plus reasoning | `method` AND (`derived_from` or at least 1 source) |
| guessed | filler, no evidence | `method` naming a rule or prior; no sources needed |

- An `inferred` claim whose parents are all `inferred` or `guessed` stays `inferred` or lower. Never `documented`.
- A claim whose only sources are `dead` is an error until downgraded or re-sourced.

## components/<id>.json
```json
{
  "id": "main-volume-1888",
  "name": "Main house volume",
  "generator": "volume",
  "params": {"width": 9.0, "depth": 12.0, "height": 3.4},
  "position": [0, 0, 0],
  "rotation_deg": 0,
  "valid_from": 1888,
  "valid_to": null,
  "claims": ["c-built-1888", "c-footprint-guess"],
  "replaces": null,
  "note": ""
}
```
- **Alive in year Y means `valid_from <= Y < valid_to`** (`valid_to` is exclusive; `null` = no end). The build, the validator and the viewer must all use this same rule.
- `feature` (optional, default `"building"`): `"garden"` or `"terrace"` only for site features (see "What a component may contain"). Anything else is a building part.
- `finish` (optional): `{"claim": "<id>"}`. The claim's `value` is the surface texture of this part, one word from the list under "Surfaces" (e.g. `clapboard` on the walls, `wood-shingle` on the roof). The component must cite the claim, so the part's level already includes how sure we are of its material. Change the claim, rebuild, and the texture follows. No `finish` means a plain neutral tone.
- `color` (optional): `{"claim": "<id>"}`, a `color.*` claim whose value is `"#rrggbb"`, sampled from a color photo that the claim cites (at best `inferred`, because photos differ with the light) or `guessed` from the style and material. Same rules as `finish`. Tones inside `params` (a column, a lining) need a `color.*` or similar claim on the component too.
- **A number can come from a claim.** In `params` and `position`, `{"claim": "c-roof-pitch"}` means "use that claim's `value`". The component must cite the claim. Change the claim, rebuild, and every part that uses it follows. It works only as a direct value of `params` or one entry of `position`, not inside lists such as `items` or `columns`; write plain numbers there.
- Units are meters. Blender axes: Z up. The origin is the point named in `location.origin`, normally the south-west ground corner of the main volume; +X and +Y are the model's own axes. `location` in `building.json` gives the lat/lon of that origin and `bearing_deg` the true bearing of +Y, so the model can be placed on Earth.
- A component's displayed level is the **weakest** level among its `claims`.
- `name` should fit on one line of the panel, about 28 characters. `note` is shown to visitors; put remarks for whoever edits the model in `build_note`.
- `generator` is a shared generator, the building's own (from `src/bldg/blender/custom/<building_id>.py`; another building cannot use it), or `mesh_file` for a part modeled by hand and saved as `data/buildings/<id>/parts/<name>.glb` (under 2 MB; allowed, not recommended).
- `bevel` (optional): round the part's sharp edges by that many meters, 0.01 to 0.05 for stone and plaster. It adds triangles, so use it where edges are seen close.
- **One part, many years; never one model per year.** A part that changes gets a new component that `replaces` the old one, so a change to one window adds one small component, not a new building.
- `replaces`: id of the component this one swaps out. The replaced component's `valid_to` must equal this one's `valid_from` (same-year swap, no overlap).
- Renovation = several components that each replace an old one on the same year. Demolition = set `valid_to`. A rebuild on the same lot = new components, no `replaces`.
- Large change = new component. Small tweak (e.g. window count) = replace with a new version of the same component.

## What a component may contain
Components are **parts of the building only**: structure, roof, porch, steps, foundation piers, chimneys, openings, ornament.
Never generate or export: a ground plane, terrain, lawn, road, sidewalk, trees, shrubs, fences, vehicles, people, sky, or any display base. The ground is only the Z = 0 reference. The viewer supplies its own display floor.
**Exception:** a component with `feature` set to `"garden"` or `"terrace"` may contain the landscaping or paving that belongs to that garden or terrace (planting beds, paving, a pergola, a planted tree that is part of the garden). It needs its own claims like any other component, and it is flagged `site` in the manifest so the viewer can show or hide it.
Generators are marked `kind: "building"` or `kind: "site"` in code. `site` generators are only allowed on components with `feature` garden or terrace.

## Surfaces
A surface is a small tiling texture drawn by code at build time (never downloaded). Current list: `clapboard`, `shiplap`, `board-and-batten`, `wood-shingle`, `asphalt-shingle`, `slate`, `clay-tile`, `standing-seam-metal`, `brick`, `stone`, `stucco`, `scored-stucco`, `plaster`, `concrete`, `painted-wood`, `plain-wood`, `marble`. `bldg describe` prints the current list; the code (`src/bldg/surfaces.py`) is authoritative. Each is a 512 px grey tile multiplied by the part's color, with a relief (normal) map made from the same tile; `RELIEF` sets how deep it looks. Add a surface when a material you need is missing.
Texture shows the **material**, the `color` claim the paint or the material's tone. A color comes from a cited color photo (`inferred`) or, with none, from the style and material (`guessed`, prior named in `method`); with no color claim the part is plain grey.

## Validator rules (code only, offline, deterministic)
1. Ids are unique within sources, claims and components, and are lowercase file-name-safe words (see Layout); every referenced id exists (sources in claims, claims in components, `replaces`, `derived_from`).
2. Level rules from the table above.
3. `valid_from <= valid_to` (when `valid_to` is set); every component has `valid_from`.
4. `replaces` timing rule above.
5. `generator` exists in the generator list; `params` has the keys that generator requires and no unknown ones; a `{"claim": id}` value points at a cited claim whose value is a number; `width`, `depth`, `height` and `length` are above 0.
6. No claim relies only on dead sources, unless it is `guessed`, or `inferred` with a `derived_from`.
7. Every source has an http(s) URL and a known `kind`.
8. A component whose generator is `kind: "site"` must have `feature` of `garden` or `terrace`; a component with `feature` set must use a `site` generator. Generator names containing `ground`, `terrain`, `lawn`, `road`, `tree`, `fence`, `vehicle`, `person`, `sky` are rejected outright (a garden's tree is built by a `site` generator such as `planting`).

9. `status_today` is `stands`, `gone` or `unknown` (an error if it is anything else). `unknown` status and a `null` location are warnings, rule `identity`.

10. `finish` is `{"claim": id}`; that claim is cited by the component and its `value` is a known surface. `color` follows the same rule with a `"#rrggbb"` value. A `volume`, `roof`, `wall`, `tower` or `apse` with no `finish` is a warning (rule `finish`).

11. A `location` object has all of `lat`, `lon`, `bearing_deg`, `accuracy_m`, `origin`, `basis` and `sources`, and nothing else; the numbers are numbers, `lat` is -90 to 90, `lon` -180 to 180, `bearing_deg` 0 up to 360, `accuracy_m` above 0; `origin` and `basis` say something; `sources` lists at least one id and each exists (errors). Fewer than 6 decimals in `lat` or `lon`, or an `accuracy_m` above 5, is a warning (rule `identity`). `type` missing or not in the list, `place` missing and `summary` missing are warnings (rule `catalog`); a malformed `place`, `tags` or `also_called` is an error.

12. Every file has only the fields in "Schema at a glance" and all the required ones, and `schema_version` equals the version this code reads (errors, rule `schema`).

Errors are printed as JSON with a `fix` hint. Warnings do not block.

## Build outputs (`out/<building-id>/`, git-ignored)
- `timeline.glb`: all components as separate nodes. Each node has glTF `extras`: `component_id`, `valid_from`, `valid_to`, `level`, `feature`, `claim_ids`, `source_ids`. `valid_to` is left out when it is null, because Blender cannot store null.
- `<id>-<year>.glb`: only components alive that year, with its own `<id>-<year>.manifest.json` so it never overwrites the timeline's `manifest.json`.
- `manifest.json`: node -> component -> claims -> sources, plus the `schema_version` and `data_hash` it was built from and `warnings` (floating parts, GLB nodes that are not components). Each component entry includes `feature` (`building`, `garden` or `terrace`) and `level`, plus `surface` (the finish word, or null) and a `shape_hash` that changes only when the part's geometry or surface does. `glb_nodes` is read back from the exported file.
- `out/index.json`: list of built buildings for the viewer (`id`, `name`, `type`, `place`, `status`, the `lat`/`lon` of the origin, and counts).
- `renders/`: PNG views.
- `data.json`: the building's data in one file (building, sources, claims, components), written by `build`. The viewer reads it and refuses a `schema_version` it does not know.
- `.validated`: hash of the data (not of the files, so reformatting does not change it) that last passed `validate`. `build` checks it.

## Changing the schema
The JSON in git is the source of truth; GLBs and `data.json` are rebuilt from it. To change the format:
1. Change the field tables at the top of `src/bldg/data.py` (they drive `validate`, `bldg describe` and the tests), then the code that uses the field.
2. Bump `SCHEMA_VERSION` if a field is renamed, removed or changes meaning. Adding an optional field needs no bump.
3. Write a throwaway script that rewrites every building's files to the new format, run it, and run `bldg validate` on each building. Commit the data and the code together.
4. Update this file and `AGENTS.md` (a test fails if they miss a field), and the `SCHEMA` number at the top of `viewer/viewer.js`.
5. Rebuild each building. Old builds carry the old `schema_version`, and the viewer says so instead of breaking quietly.
