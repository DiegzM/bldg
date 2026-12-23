# AGENTS.md

bldg builds source-cited, date-aware 3D models of historical buildings. Each building is plain JSON in `data/buildings/<id>/`, one file per record. Blender builds the model from that data and a web viewer shows it for any year.

**The goal: as much understanding of the building as possible, in all its years.** Every wall, side, dimension, opening, ornament and room you can find out about or reasonably work out, drawn in detail, with each fact saying how well it is supported. Model it carefully once; then anyone can improve it part by part.

## Start
`bldg` means `python3 -m bldg`, run from `src/`. `bldg describe` lists the commands, fields, generators and surfaces; `bldg next` says what to do now (read a command's `fix` hint when it fails). New building: `bldg new <id> --name "..." --address "..."`, then `playbooks/add-building.md`. Existing building: read its `open_questions`, `searched` and latest report, then the same playbook.

## How to know the building
1. **Every source is a witness; none is the base.** Photos from all angles and years, drawings, plans, maps, outlines, texts. Build the understanding that agrees with all of them. Do not pick one photo, outline or measurement and bend the rest to fit it.
2. **A confirmed drawing (a plan, section or elevation that matches what was built) weighs most for sizes and layout.** It still does not cancel the photos: buildings change and drawings get revised, so check it against them. A footprint outline (county, OpenStreetMap) merges everything under one roof line: it tells you the edges, not which parts are tall or low.
3. **Search every angle and every era, then look at everything, fully.** Look for blueprints and measured drawings first; track angles and rooms against eras in a table, search the emptiest cells next, and log what stays empty as a gap (playbook, step 2, has the budget and when to go past it). Open every photo yourself at full resolution and look at all of it; zoom into each part (`bldg inspect <file or link>` gives a pixel grid and tiles). A thumbnail or caption is not looking. Downloaded photos stay in the temporary scratch folder these commands use, never in the repo. Photos someone attaches to the session are used the same way.
4. **Masses first, from all views together.** Before any size: which blocks there are, which faces are flush, what stands in front of what, what is tall and what is low, how many bays. Oblique and side views show depth that a straight-on view hides.
5. **Then sizes, from all photos at once.** Before drawing, `bldg solve` finds the unknown sizes and every camera together from points read in several photos; 2 or 3 photos held back test the answer. Confirm each main size against a drawing, a dated aerial or a known thing (a door, a step).
6. **Check against every view.** Fit each photo's camera with the tools (`bldg vp`, `bldg solve`, `bldg fit-camera`), never by eye or your own scripts; each is labeled good, rough or failed with its residual in pixels. `bldg overlays` lays the model over every fitted photo and says how far to trust each. A view that does not fit is a question about the model first; blame the photo only for a reason you can name (a wide lens, an edited perspective, a stretched picture). When witnesses disagree, resolve it and write down what you decided and why, in the claim or `open_questions`. Never smooth it over.
7. **Fill every gap with the most reasonable answer.** Where the sources run out (a side no photo shows, the inside of a wing, a year with no picture), work it out from the style, period, region, the building's own pattern and the rooms' use, and draw it in detail as `inferred` or `guessed`, saying the reasoning in `method`. A reasoned guess beats a blank. Never invent a specific checkable fact no source shows (an inscription, a date stone, a named statue).

## Data rules
- **Links only, never invented.** Cite what you actually opened. No copies of sources in the repo; one quote under 15 words at most.
- **Every fact has a level:** `documented`, `bracketed`, `inferred` or `guessed`. Don't raise one without new evidence. Group related facts into one claim where it reads naturally (one claim for a front, not one per color).
- **One part per thing, never a model per year.** Each part exists once with `valid_from` / `valid_to`; a change is a new part that `replaces` the old one. One record per file: create a file to add, edit only that file to change. Run `bldg validate` before `bldg build`.
- **Identify first.** Which building, where exactly, does it still stand, what could it be confused with. A location is exact (fitted to a cited outline or aerial) or `null` with the reason (`docs/data-model.md`, "Pinning the origin").
- Fields and every validator rule: `docs/data-model.md`. Dates are years, `valid_to` is the first year gone (`null` = standing), lengths are meters. Unknown fields are errors.
  - `building.json`: `schema_version`, `id`, `name`, `address`, `type`, `place`, `summary`, `status_today`, `location`, `not_confused_with`, `orientation`, `notes`, `open_questions`, `searched`; optional `tags`, `also_called`, `history`, `interior`, `ended`, `seen_from`, `ground`, `landscape`
  - `location`: `lat`, `lon`, `bearing_deg`, `accuracy_m`, `origin`, `basis`, `sources`; optional `elevation` (`height_m`, `datum`, `accuracy_m`, `level`, `basis`, `sources`): the height above sea level of z = 0
  - `ground`, a list: `outline`, `claim`, then `z` or `points`; optional `keep_relief`, `blend_m`, `valid_from`, `valid_to`. `landscape`: optional `height_data`, `dry`, `earthworks`
  - `sources/<id>.json`: `id`, `url`, `title`, `kind`, `status`; optional `note`, `date`, `date_basis`, `author`, `publisher`, `archive_url`, `sha256`, `content_type`, `retrieved_at`, `last_checked`, `fail_count`, `view`
  - `sources/<id>.fit.json` and `solves/<name>.json` (not records): the pixel readings `bldg fit-camera` and `bldg solve` use; fields in `docs/data-model.md`
  - `claims/<id>.json`: `id`, `attribute`, `value`, `level`; optional `valid_from`, `valid_to`, `sources`, `locator`, `method`, `derived_from`, `note`
  - `components/<id>.json`: `id`, `name`, `generator`, `params`, `position`, `valid_from`, `claims`; optional `valid_to`, `rotation_deg`, `replaces`, `finish`, `color`, `feature`, `note`, `build_note`, `bevel`

## How parts are drawn
By code from each component's numbers; `bldg build` runs Blender (its window never needs to open). Use whatever draws the part best:
- shared generators for common parts (`bldg kit`, `bldg kit <name>`);
- the building's own generators in `src/bldg/blender/custom/<building_id>.py`, which may use any Blender Python (bmesh, modifiers, bevels, booleans, curves, arrays) through `s.blender(obj, mat)`, alongside the shape tools (`lathe`, `sweep`, `prism`, `molding`, boxes, rods);
- a part modeled by hand in Blender, saved as `data/buildings/<id>/parts/<name>.glb` and used through `mesh_file` (allowed; slower to change).
Round hard edges with a component's `bevel` (about 0.02 m) where real material is rounded.
**No shared faces.** Anything laid on a surface (trim, panels, bands, tiles, lining) stands at least 5 mm proud of it. No two parts may share a face: where parts meet, one stops short or tucks inside the other. Two faces in one plane flicker in the viewer. `bldg build` runs `bldg check --overlaps` and fails while any such pair remains; it names the parts and a point (`at`) to move. It also runs `bldg check --closed` and fails while the inside is open to the sky anywhere (a roof that misses a wall top). Keep it light enough for a browser: textures and relief maps for bricks, tiles and grain; geometry for what has depth.

**The ground is not a part.** The viewer stands the building in its real landscape (bare earth, 100 km), so pin, bearing and `location.elevation` must be right; shape the ground at the walls with `ground` records only for what is left (playbook, step 7). Walls run down into the ground on every side: the building always cuts it, in any year, so never draw a hole for a cellar, and give every pit a floor. `bldg landscape` makes it, `bldg check --ground` finds what floats.

## Working with the person
They may be new to this; explain anything in plain words when asked. Say what you are about to do, show what you found, and ask only about choices that are theirs (which building, which years, what to leave out). Their pasted notes are evidence: ask for a link or keep the claim `inferred`. For photos they give: find each one's page, date (with how you know), author, what it shows and where the camera stood (`view`), and say where it belongs in the model. Never delete a file without asking. Never read, print or ask for keys, tokens or passwords; `bldg publish` without `--upload` is safe, uploading and deploying are the maintainer's job. End each task with what changed, what is still uncertain, and what you need to ask.

## Done means
The model agrees with every source you found (a fitted camera for every photo that allows one, and `bldg overlays` checked for each), `bldg validate` passes, it is built, `reports/run-N.md` lists what each source showed, what you decided where they disagreed, and what is still uncertain, and `location` is pinned, with its `elevation`, or `null` with the reason; `bldg landscape` is made and `bldg check --ground` passes.
