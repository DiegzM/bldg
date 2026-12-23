# Data model (schema_version 1)

All data is plain JSON under `data/buildings/<building-id>/`, one file per record. Dates are integer years; years before Christ are negative (`-447` shows as "447 BC"). `null` in `valid_to` means "still exists".

## Schema at a glance
Every field a file may have. A field marked required must be there (an unknown field or a missing required one is a validator error); an optional field may be left out. `bldg describe` prints this list from the code, and the sections below explain each field.

| file | required | optional |
|---|---|---|
| `building.json` | `schema_version`, `id`, `name`, `address`, `type`, `place`, `summary`, `status_today`, `location`, `not_confused_with`, `orientation`, `notes`, `open_questions`, `searched` | `tags`, `also_called`, `history`, `interior`, `ended`, `seen_from`, `ground`, `landscape` |
| `location` | `lat`, `lon`, `bearing_deg`, `accuracy_m`, `origin`, `basis`, `sources` | `elevation` |
| `location.elevation` | `height_m`, `datum`, `accuracy_m`, `level`, `basis`, `sources` | - |
| `ground`, each record | `outline`, `claim` | `z`, `points`, `keep_relief`, `blend_m`, `valid_from`, `valid_to` |
| `landscape` | - | `height_data`, `dry`, `earthworks` |
| `sources/<id>.json` | `id`, `url`, `title`, `kind`, `status` | `note`, `date`, `date_basis`, `author`, `publisher`, `archive_url`, `sha256`, `content_type`, `retrieved_at`, `last_checked`, `fail_count`, `view` |
| `claims/<id>.json` | `id`, `attribute`, `value`, `level` | `valid_from`, `valid_to`, `sources`, `locator`, `method`, `derived_from`, `note` |
| `components/<id>.json` | `id`, `name`, `generator`, `params`, `position`, `valid_from`, `claims` | `valid_to`, `rotation_deg`, `replaces`, `finish`, `color`, `feature`, `note`, `build_note`, `bevel` |

`schema_version` is the version of this format. It is 1 today. See "Changing the schema" at the end.

## Layout: one file per record
```
data/buildings/<building-id>/
  building.json              the building itself (identity, status, location, notes)
  sources/<source-id>.json   one link per file
  sources/<source-id>.fit.json  a photo's pixel <-> model pairs for bldg fit-camera (not a record; see "Fitting a camera")
  solves/<name>.json           points read in several photos, for bldg solve (not a record; see "Solving photos together")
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
    {"where": "Library of Congress Sanborn maps", "query": "Pasadena 1910", "result": "sheets listed, lot not yet identified", "date": "2026-12-15"}
  ]
}
```
`status_today`: `stands`, `gone` or `unknown`. `bldg new` starts it as `unknown`, and `bldg next` asks for it before anything else.
`type`: one word from the list: house, apartments, church, school, civic, commercial, industrial, farm, hotel, hospital, theater, station, temple, mosque (close to OpenStreetMap's building values). To add one, add it to `BUILDING_TYPES` in `src/bldg/data.py` and to this list. A type not in the list is a warning, not an error.
`place`: `{"city", "region", "country"}`, all text (region is the state or province, country a short code such as `US`). Search filters on it.
`tags` and `also_called` (optional): lists of text. Tags are free lowercase words (style, denomination, architect, era). `also_called` holds other names people use.
`location`: `null` until the building is pinned. When set it says where the model's **origin** is on Earth, and every field but `elevation` is required:
- `origin`: in words, which point the model's (0, 0, 0) is. Make it a corner you can find on a plan: the south-west ground corner of the main volume (for a church, of the nave).
- `lat`, `lon`: that point in WGS84 degrees. Write them with all the decimals you measured, **at least 6** (4 decimals is about 11 m, 6 about 0.1 m, 7 about 1 cm); fewer is a warning because the pin looks rounded.
- `bearing_deg`: the true compass bearing of the model's +Y axis, clockwise from north, 0 up to but not including 360. A model whose +Y points north has 0.
- `accuracy_m`: your honest error margin for the origin in meters. This is how far to trust the point, not how many digits it has. Above 5 is a warning.
- `basis`: how you matched it, so someone else can repeat it: what was fitted to what and how well it agreed.
- `sources`: ids of the maps, outlines or aerials it was matched on (at least one, and they must exist).
- `elevation`: how high the model's z = 0 is above the sea. See "The ground around it" below. Without it the viewer shows a plain floor and no landscape (a warning).
With these a viewer can put the model on a globe exactly where it stood. A pin from a search or geocoder is not a measurement of the origin: do not use one. If you cannot pin it, leave `location` null and say why in `open_questions`.
`not_confused_with`: other buildings that share the name, a similar name, the address or the site. Empty only after you looked.
`ended` (only for a building that is gone): one or two sentences on how we know. Every component then has a `valid_to`. If the end is only bracketed, use the first year a source shows it gone and say so in the claim.
`searched` records negative and partial searches so nobody repeats them.
`history` (optional): `[{"year": 1903, "text": "one sentence", "sources": ["sanborn_1903"]}]`. Dated events, also from before the building or where the model does not change. The viewer lists them and marks them on the timeline.
`summary`: one to three plain sentences on what the building is, for the homepage box and for search. Required (a warning if missing).
`interior` (optional, only when rooms are modeled): `{"eye": [x, y, z], "target": [x, y, z], "walk": [[x0, y0], [x1, y1]], "ceiling": z}` in model meters: where you stand, what you look at, the floor area you can move over, and how high you can go (leave `ceiling` out to stay at eye level). An optional `cut` (a model y) is the line where the cutaway first opens; without it, the south edge of `walk`. Give one when `walk` takes in a south aisle or wing, or the cutaway opens on its wall and not on the main room. It switches on the Cutaway and Inside views. An optional `roofless`, `[{"valid_from": 1890, "valid_to": 1896, "claim": "c-chapel-roofless"}]`, names years the main room really stood open to the sky (a ruin); `bldg check --closed` leaves those years out, and the claim must show it. Never use it to get past a gap in the model.
`seen_from` (optional): the corner the viewer opens on, such as `"south-east"`.

Next to the data files a building can have `cover.jpg` (the homepage picture). It is a picture of our own model, never of a source. There are no videos. How to make it: `docs/viewer-spec.md`, "Homepage".

### The ground around it
The viewer shows the real ground within 100 km, bare earth with no other building (`docs/viewer-spec.md`, "Landscape"). `bldg landscape` makes it from open height data. The pin, the bearing and the height decide how the building meets it, so get those right first and shape the ground only for what is left.
```json
"location": {
  "...": "...",
  "elevation": {"height_m": 23.5, "datum": "Italian mean sea level (Genova 1942)", "accuracy_m": 0.5, "level": "inferred",
                "basis": "where the number comes from, what it was compared with, and by how much they differ", "sources": ["arena_level"]}
},
"ground": [
  {"outline": "footprint", "z": 0, "claim": "c-ground-street"},
  {"outline": [[-30, -20], [90, -20], [90, 60], [-30, 60]], "points": [[-30, -20, 0.2], [90, -20, -1.4]], "blend_m": 25, "valid_from": 1748, "claim": "c-ground-yard"}
],
"landscape": {"height_data": ["mapterhorn"], "dry": 0.3}
```
- `elevation.height_m`: meters above sea level of the model's z = 0, the point `location.origin` names. Best first: a survey benchmark or a spot height on a measured plan; then national lidar read at several points beside the walls, on ground the model also has at z = 0; a 30 m world grid is only a last check. `accuracy_m` is your honest margin, `level` follows the rules of any claim, `sources` lists what you opened.
- `elevation.datum`: which sea level. National systems differ by up to a few decimeters, and heights from a satellite receiver (the ellipsoid) by tens of meters: convert those first.
- `ground` (optional): the ground's shape at the building where the height data is not good enough: it is too coarse, a cellar or a neighbor's cut is in it, or the ground lay lower or higher in other years. Records apply in order, each to the years it holds for. With no `ground` at all, the earth under the footprint is laid level at z = 0 and runs out gently into the terrain; `[]` leaves nature as it is.
  - `outline`: the area, `[[x, y], ...]` in model meters, or `"footprint"` for whatever stands on the ground plus a meter.
  - `z` for level ground, or `points` `[[x, y, z], ...]`: spot heights with a smooth surface through them. With `keep_relief: true` the points only shift the height data until it passes through them: right for a wide area with a few known heights.
  - `blend_m`: how far outside the outline it takes to reach the terrain again. Left out, a slope of about one in six. Small values make a bank or terrace edge.
  - `valid_from` / `valid_to`: whole years, as everywhere. `claim`: how we know, with its own level.
  - The ground is never part of the model: no component, nothing in the GLB.
- Within about a kilometer the height data is rounded off over 10 m: nature only, so kerbs, road cuttings, trenches and retaining walls go and hills stay. A terrace, bank or cliff that belongs to the building's site comes back as a `ground` record.
- `landscape` (optional): `height_data`, names from `bldg landscape --list`, best first (left out: the country's best, then the world's), and `dry`, 0 green to 1 dry, the ground's tone. The tone is climate, never evidence.
- Italy: TINITALY is a few wide triangles in the old towns, so its heights are joined with the shape of the 30 m world model there (hills and rivers come back, 14 m of houses taken off). Mexico: lidar within 3 km only.
- `landscape.earthworks` (optional): big modern diggings and banks that would still show (a freeway cutting, a railway bank, a harbor basin within about 3 km). Each is `{what, along, width_m, sources}`, where `along` lists lines of `[lat, lon]` and the strip is `width_m` wide, or `{what, outline, sources}`. The land is stretched across the strip from its edges, so a valley that a road crosses keeps its shape. Make the strip a little wider than the digging. Natural valleys, rivers, and the works of the building's own time stay.
- **The building always wins.** Do not draw a hole anywhere. In every year the viewer leaves the ground out wherever a standing part is at or below it: cellars, sunken floors and pits open by themselves. A pit needs a floor part: with walls only, the ground closes over it (`bldg check --ground` notes it as a lid).
- `bldg landscape` prints how nature lies under the walls (`natural_z_under_the_walls`). Around 0 is right. Everything off by the same amount means the height or the pin is wrong, not the ground.

### Pinning the origin
1. Get an outline of the building from a map you can cite: a county or city building footprint, an OpenStreetMap outline, or trace the roof on a dated aerial. Convert its corners to meters east and north of one reference point.
2. Take the footprint of the model (the parts standing in the year of the outline) in the same meters.
3. Move and turn the footprint until it overlaps the outline best. A small grid search over shift and rotation is enough. The shift gives the origin's position, the rotation gives `bearing_deg`.
4. Measure the leftover: how far the model's edges lie from the outline's. That, and how good the outline is, sets `accuracy_m`. If rotating by a degree or two barely changes the fit, take the bearing from the streets and the outline's own edges and say so in `basis`.
5. Convert the origin back to latitude and longitude, keep every decimal, and look at the point on a map once.
6. The terrain shows a wrong turn or shift that a map hides: a street that climbs, a terrace edge or a hillside must meet the walls where the photos show it.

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
- `view` (optional, for photos, with `model` inside for interiors): where the camera stood and which way it looked. `lat`, `lon` in degrees, `heading_deg` clockwise from north (0 = looking north, 90 = looking east), `shows` in a few words. Set `approximate: true` when you matched the spot by eye and not from the photo's own GPS record. For a photo taken inside, or of one part, add `model`: `{"at": [x, y, z], "look": [x, y, z], "fov": 50}` in model meters, where the camera stood, a point it looked at, and optionally the photo's vertical field of view in degrees (5 to 120; the viewer's own is 32), so anyone can put a camera there and compare (`bldg shot --source <id> --overlay <photo>`). For a vertical aerial, give the point below the camera, `heading_deg` 0, and say "from above" in `shows`. A page with many photos gets the view of its main outside picture. The photo-match review uses these to place its cameras. Fit `model` with `bldg fit-camera` rather than by eye: it also writes the fields below.
- `view.model`, fields `bldg fit-camera` writes (all optional): `shift` `[x, y]`, where the photo's center of view lies, as fractions of its width and height from the middle, right and down positive (a perspective-corrected photo is a level camera whose center of view slid down: `[0, 0.3]`); `roll_deg`, the camera's roll; `size_px` `[w, h]`, the photo size it was fitted on (needed with a shift or roll); `residual_px`, the rms error of the fit in those pixels; `quality`, `good`, `rough` or `failed`. `fov` is then the vertical angle of the photo's own height. `bldg shot` and `bldg overlays` render such cameras wider and crop them to the photo's frame.
- `status`: unchecked | ok | suspect | dead | blocked | needs_browser
- Only `check-links` writes `status`, `fail_count`, `last_checked`, `sha256`, `content_type`, `retrieved_at`.

## Fitting a camera
A photo's camera is fitted, not guessed: `bldg fit-camera <source>` reads `sources/<source>.fit.json`, pairs of photo pixels and model points, and finds where the eye stood, which way it looked, and its lens. The file is kept in the repo next to its source, so anyone can check and extend the fit; it holds measurements, not a copy of the photo.
```json
{
  "source": "spinelli_front_2014",
  "image": "https://live.staticflickr.com/.../photo_b.jpg",
  "size_px": [1024, 1278],
  "points": [{"px": [212, 1201], "at": [43.3, 2.1, 0.0], "what": "south pylon's foot at the street"}],
  "lines": [{"px": [[880, 1180], [884, 260]], "dir": "z", "what": "the tower's south-east corner"}],
  "horizon": [[0, 1012], [1024, 1012]],
  "eye": 1.6,
  "level": true,
  "fov": [40, 90],
  "note": "perspective-corrected: verticals parallel"
}
```
- `image`: a direct link to the picture file (not the page; that is the source's `url`). `size_px`: the size of the picture the pixels were read on (`bldg inspect` prints it). Pixels run right and down from the top-left corner.
- `points`: a pixel and the model point it shows, in model meters. Pick 6 or more, spread across the picture and in depth (near and far corners, the ground and the top), on things the model and the photo surely share: corners of masses, the feet of walls, a roof's ends. A point the model has wrong spoils the fit: leave it out, or fit and read the errors.
- `lines` (optional): a straight edge in the photo and the model direction it runs along, `"x"`, `"y"`, `"z"` or `[dx, dy, dz]`. Uprights (`"z"`) are the most useful: they fix the tilt. Add `at`, any model point on the edge, when you know which edge it is (a corner of a mass whose ends are hidden): then the segment must lie on that edge's image, which also fixes where the camera stands. A far edge seen beside a near one (the side of a tower showing past its front) is the best cure for a photo of one flat front. `horizon` (optional): two points on the horizon line. `bldg vp <photo>` finds both.
- `eye` fixes the eye's height (model z); `level: true` fits a level camera with a vertical shift, for perspective-corrected photos (parallel verticals); `fov` bounds the vertical field of view, `[least, most]` or one value (5 to 120); `roll: true` also fits a roll; `min_z` is the lowest the eye may stand (default 0.3); `year` the year the photo shows (default the source's date). The command line's `--eye`, `--level`, `--fov`, `--roll`, `--min-z`, `--year` override these.
- How it fits: from 60 starting cameras spread all round the points, near and far, high and low, wide and long, each refined by least squares. Cameras below ground, inside a solid part of the model, or that would see most points through walls are refused. When another camera fits nearly as well from somewhere else, the fit is ambiguous and says so: add an eye height, an upright, or a point in depth.
- `quality`: `good` when the rms error is at most 5 px per 1000 px of the photo's long side, no point is off by more than three times that, the pairs say more than the unknowns by 4 or more, no rival camera fits nearly as well, and the eye's place is known to 5% of its distance (`uncertainty` in the output: one standard deviation of the eye's place and of the fov, from how the errors change as the camera moves; points nearly in one plane seen square on, or a long lens, leave distance and lens trading off); `rough` up to 15 px per 1000 px, or good but thin, ambiguous or with one far-off point; `failed` beyond that or when every camera was refused. A failed fit writes nothing. `bldg overlays` draws good and rough cameras, closest fit first, and marks weak ones, over 5 px per 1000 (`--good-only` leaves rough ones out).
- It writes `view.model` (with `residual_px` and `quality`) into the source, prints each pair's error worst first and, when the building is pinned, `view_from_fit` (the camera's `lat`, `lon`, `heading_deg`; copy them into `view` if they are better than the ones you had), and saves to the scratch folder the photo with each pair marked (green: the photo, red: where the camera puts the model point) laid over the model.
- The source needs a `view` first (`lat`, `lon`, `heading_deg`, `shows`, approximate is fine). `bldg fit-camera <source> --photo <link>` starts the pairs file with the picture's size.

## Solving photos together
`bldg solve <name>` reads `solves/<name>.json`: things seen in several photos, with their unknown sizes named. It finds the sizes and every photo's camera at once, so no photo is fitted to a size someone guessed.
```json
{
  "unknowns": {"ridge": 8, "deep": {"start": 2, "min": 0, "max": 5}, "floor": {"start": 0, "near": [0.3, 0.1], "what": "a drawing says 0.3"}},
  "points": {"south-west foot": [0, 0, 0], "west ridge": [0, 4, "ridge"], "porch corner": [4, "-deep", 3.1], "foot of the wall": [null, 0, "floor"]},
  "photos": {
    "front_1950": {"size_px": [1600, 1200], "px": {"west ridge": [412, 230], "foot of the wall": [[300, 900], [710, 880]]}, "eye": 1.6}
  },
  "check": ["side_1962"],
  "note": "what you decided and why"
}
```
- `unknowns`: meters. A number is only the starting guess; `min` and `max` bound it; `near` `[value, give]` adds what another witness says and how far it may be off.
- `points`: model coordinates, each a number, an unknown or a sum of them (`"mid - half"`, `"2*bay + 0.3"`). `null` (one per point) slides along that axis, for an edge whose place along its length is not known; every reading of it slides on its own. Known numbers, such as a plan read off an aerial, set the scale: give enough of them.
- `photos`: by source id, `size_px` and `px` (point name to pixel, or a list of pixels), and `lines`, `horizon`, `eye`, `level`, `fov`, `roll`, `min_z` as in a pairs file. Use photos from years when the building looked the same. Each needs about 5 points that do not slide. `stretch: true` also fits an upright stretch of the picture; photos given the same word share one. A stretch hides heights: with it, a floor or eye height may need another witness.
- `check`: photos held back. They set nothing. Each gives `error_m`, how far the solved points lie from where it shows them, and `alone_says`, what that photo by itself would make each size: the independent error to report.
- Read `sd_m` (one standard deviation; `null` means these photos leave the size open), `warnings` and each photo's worst readings. `sd_m` assumes the known numbers and the readings' names are right, so trust the held-back photos over it.
- `--hold name=value` compares the misfit with a held value and without; `--start a,b --check c` begins the file from those sources' pairs files; `--write-fits` puts the solved points into them.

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
- `generator` is a shared generator, the building's own (from `src/bldg/blender/custom/<building_id>.py`; another building cannot use it), or `mesh_file` for a part modeled by hand and saved as `data/buildings/<id>/parts/<name>.glb` (under 10 MB).
- `bevel` (optional): round the part's sharp edges by that many meters, 0.01 to 0.05 for stone and plaster, up to 0.3 for very rounded forms. It adds triangles.
- **One part, many years; never one model per year.** A part that changes gets a new component that `replaces` the old one, so a change to one window adds one small component, not a new building.
- `replaces`: id of the component this one swaps out. The replaced component's `valid_to` must equal this one's `valid_from` (same-year swap, no overlap).
- Renovation = several components that each replace an old one on the same year. Demolition = set `valid_to`. A rebuild on the same lot = new components, no `replaces`.
- Large change = new component. Small tweak (e.g. window count) = replace with a new version of the same component.

## What a component may contain
Components are **parts of the building only**: structure, roof, porch, steps, foundation piers, chimneys, openings, ornament.
Never generate or export: a ground plane, terrain, lawn, road, sidewalk, trees, shrubs, fences, vehicles, people, sky, or any display base. The ground comes from height data and `ground` ("The ground around it") and is drawn by the viewer. Walls run down to the ground on every side, and below it on a slope: the building always cuts the ground, so a wall that goes too deep is hidden and one that ends too high floats.
**Exception:** a component with `feature` set to `"garden"` or `"terrace"` may contain the landscaping or paving that belongs to that garden or terrace (planting beds, paving, a pergola, a planted tree that is part of the garden). It needs its own claims like any other component, and it is flagged `site` in the manifest so the viewer can show or hide it.
Generators are marked `kind: "building"` or `kind: "site"` in code. `site` generators are only allowed on components with `feature` garden or terrace.

## Surfaces
A surface is a small tiling texture drawn by code at build time (never downloaded). Current list: `clapboard`, `shiplap`, `board-and-batten`, `wood-shingle`, `asphalt-shingle`, `slate`, `clay-tile`, `standing-seam-metal`, `corrugated-metal`, `brick`, `stone`, `stucco`, `scored-stucco`, `plaster`, `concrete`, `painted-wood`, `plain-wood`, `marble`, `weathered-marble`. `bldg describe` prints the current list; the code (`src/bldg/surfaces.py`) is authoritative. Each is a 512 px grey tile multiplied by the part's color, with a relief (normal) map made from the same tile; `RELIEF` sets how deep it looks. Add a surface when a material you need is missing.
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

13. `location.elevation`, `ground` and `landscape` hold only their fields and all the required ones, with real numbers, a known `level`, sources and claims that exist, either `z` or `points`, and height data the code knows (errors). A missing `elevation` is a warning (rule `ground`).

Errors are printed as JSON with a `fix` hint. Warnings do not block.

## Build outputs (`out/<building-id>/`, git-ignored)
- `timeline.glb`: all components as separate nodes. Each node has glTF `extras`: `component_id`, `valid_from`, `valid_to`, `level`, `feature`, `claim_ids`, `source_ids`. `valid_to` is left out when it is null, because Blender cannot store null.
- `<id>-<year>.glb`: only components alive that year, with its own `<id>-<year>.manifest.json` so it never overwrites the timeline's `manifest.json`.
- `manifest.json`: node -> component -> claims -> sources, plus the `schema_version` and `data_hash` it was built from and `warnings` (floating parts, GLB nodes that are not components). Each component entry includes `feature` (`building`, `garden` or `terrace`) and `level`, plus `surface` (the finish word, or null) and a `shape_hash` that changes only when the part's geometry or surface does. `glb_nodes` is read back from the exported file. `overlaps` lists the pairs of faces that would flicker. `build` reads the GLB back with `src/bldg/overlaps.py` and fails while the list is not empty; `bldg check --overlaps` prints it again.
  - The rule: two faces pointing the same way (within 2°), less than 5 mm apart, overlapping by at least 1 cm² and 3 mm across, with different materials, on parts that stand in the same years.
  - Faces pointing opposite ways, and undersides on the ground, are ignored.
- `out/index.json`: list of built buildings for the viewer (`id`, `name`, `type`, `place`, `status`, the `lat`/`lon` of the origin, and counts).
- `renders/`: PNG views.
- `landscape.glb`: the ground within 100 km, made by `bldg landscape` (heights in a GLB container, no meshes; `docs/viewer-spec.md`, "Landscape"). `bldg publish` carries it along and makes it again when the place, the `ground` or the model changed.
- `data.json`: the building's data in one file (building, sources, claims, components), written by `build` and `landscape`. The viewer reads it and refuses a `schema_version` it does not know.
- `.validated`: hash of the data (not of the files, so reformatting does not change it) that last passed `validate`. `build` checks it.

## Changing the schema
The JSON in git is the source of truth; GLBs and `data.json` are rebuilt from it. To change the format:
1. Change the field tables at the top of `src/bldg/data.py` (they drive `validate`, `bldg describe` and the tests), then the code that uses the field.
2. Bump `SCHEMA_VERSION` if a field is renamed, removed or changes meaning. Adding an optional field needs no bump.
3. Write a throwaway script that rewrites every building's files to the new format, run it, and run `bldg validate` on each building. Commit the data and the code together.
4. Update this file and `AGENTS.md` (a test fails if they miss a field), and the `SCHEMA` number at the top of `viewer/viewer.js`.
5. Rebuild each building. Old builds carry the old `schema_version`, and the viewer says so instead of breaking quietly.
