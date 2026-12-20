# Playbook: add or improve a building

`AGENTS.md` has the goal and the rules: as much understanding of the building as possible, in all its years; every source a witness, none the base. This is the method. `bldg next` says where you are. Tell the person what you found and decided as you go.

## 1. Identify it
- Set `type`, `place`, `summary` (`docs/data-model.md` has the type list).
- **Does it stand?** Current and older imagery; `status_today` `stands` or `gone` (a gone building gets `ended` and every part a `valid_to`).
- **Namesakes.** Same or similar names, the same address on another street, earlier or later buildings on the site: list them in `not_confused_with` and check every source is about *this* building.
- **Pin it** once the masses exist: fit the model's footprint to a cited outline or aerial; `lat`/`lon` with every decimal, `bearing_deg`, honest `accuracy_m`, `origin`, `basis`, `sources` (`docs/data-model.md`, "Pinning the origin"). Never a geocoder point. Can't pin it: `null` and say why.
- Log every search, empty ones too, in `searched`.

## 2. Gather everything
Look for every kind of source across every era, not only enough to start: photos from all sides, inside and out, old and new; drawings, plans, permits; Sanborn and other maps (each edition brackets changes); aerials; National Register and survey forms; newspapers; parish, institutional and architect histories; library, university and historical-society collections; street-level imagery from different years. Read `searched` first so you don't repeat a search.
- One `sources/<id>.json` per link you opened (`id`, `url`, `title`, `kind`, `note`, `status: "unchecked"`; `bldg check-links` fills the rest). Never invent a source, date or author.
- **Every photo and drawing gets its metadata,** including ones the person hands you: the page it comes from, `date` with `date_basis` (caption, EXIF, upload date, what it shows), `author`, `publisher`, and `view` (where the camera stood). An undated photo still counts: give a range and say why.
- Download photos to look at them with `bldg inspect` (they stay in the temporary scratch folder, never the repo).

## 3. Understand it from all the witnesses
Before drawing, open every photo fully (`bldg inspect`: the whole picture, then every tile) and write in the run report what each one shows. Then write the building in words, agreed across all of them:
- **Masses:** each block, its rough height and footprint, which faces are flush and which step back, what is in front of what, which parts are low lean-tos and which rise above them, how roofs meet.
- **Rhythm:** bays, openings per bay, piers, buttresses, on every side.
- **Every side and every room you can learn about,** including the ones only one photo shows.
- **Each era:** what was there when, and what changed (dated photos, permits, maps, histories).
- **Disagreements:** where witnesses don't agree, what you decided and why.
A confirmed drawing weighs most for sizes and layout; check it against the photos all the same. A footprint outline gives the outer edges under all the roofs, not which parts are tall. Oblique and side photos settle depth and flushness; a straight-on photo cannot.

## 4. Block it out, then check from every view
1. Draw the masses (the walls, roofs and blocks) and give every photo you can a camera (`view.model` `at`, `look`, `fov`; a phone photo's vertical field of view is often 45-60).
2. `bldg shot --source <id> --overlay <photo>` for every photo with a camera. List what doesn't sit on the photo. Fix the model so it agrees with all of them, not just the one you are looking at.
3. When one view won't fit, suspect the model first (a mass in the wrong place, a face that should be flush). Blame the photo only for a reason you can name.
4. Sizes: read them against known things in the same plane (a door about 2.1 m, a step about 0.17 m, a measured outline, a drawing) and confirm each main size in two or more sources. Record them as claims with the method.

## 5. Detail, everywhere, every era
Model what a person would see, outside and in: cornices, frames, bands, piers and their steps, grilles, glazing patterns, reliefs and panels, roof edges, crosses and fittings, doors with their panels, steps and rails; inside, the structure (piers, arches, beams, ceilings), the furnishings and fittings, and what changed over the years. Where the sources run out, draw the most reasonable detail from the style, period, region, the building's own pattern and the use of each room, and mark it `inferred` or `guessed` with the reasoning. A side no photo shows gets the building's own pattern continued, as `inferred`. Never invent a specific checkable fact (an inscription, a date stone, a named statue).
- **One part per thing, never a model per year.** Each part has `valid_from` / `valid_to`; a change is a new part that `replaces` the old one. If one window changes in 1950, only that window gets a second part. Parts sit on the ground or on another part alive at the same time.
- **Claims:** one claim can cover a group of things (one for the front's sizes, one for all the grilles). Levels: `documented` (states it directly, with `locator`), `bracketed` (two sources bound a date), `inferred` (reasoned from evidence, with `method` and `derived_from`), `guessed` (the best reasonable answer, with the rule in `method`). Every number traces to a claim.
- **Materials and color:** a `finish.*` claim for every wall, roof and floor (documented, inferred or guessed from the period and region); `color.*` sampled from cited color photos, sunlit and shaded. A guessed material beats grey.
- **Light enough for a browser:** textures and relief maps for bricks, tiles, shingles and grain (`src/bldg/surfaces.py`, drawn by code, 512 px tiles); geometry for anything with depth. Curves need 12-16 sides to read round, not 64.
- No ground, trees, cars or people (a garden or terrace excepted, marked with `feature`).

### How parts are drawn
By code from each component's numbers, so the model rebuilds from the data for any year. Use what draws the part best:
1. **Shared generators** (`src/bldg/blender/generators.py`; `bldg kit`, `bldg kit <name>`) when one matches what the photos show. A blocky stand-in is worse than a custom part.
2. **The building's own generators** (`src/bldg/blender/custom/<building_id>.py`, registered with `@generator("building", building="<id>")`) for parts only it has. They can use the shape tools (`lathe`, `sweep`, `prism`, `molding`/`PROFILES`, `arc`, `bezier`, `box`, `tube`, `rod`, `solid`, `sheet`) and any Blender Python (bmesh, modifiers, bevels, booleans, curves, arrays): build an object with `bpy` and add it to the part with `s.blender(obj, "<material>")`. When a second building needs one, move it into the shared generators.
3. **A part modeled in Blender's window** (allowed, slower to change): save that one part (transforms applied, origin at its south-west foot, meters, under 10 MB) as `data/buildings/<id>/parts/<name>.glb` and use it through `mesh_file` with its own years and claims. Never a whole building.
A component's `bevel` (meters, about 0.02) rounds hard edges where the real material is rounded.

| You see | Use |
|---|---|
| A molded cornice, with dentils, modillions or an arched corbel table | `cornice` (`blocks`, `arches`, `returns`) |
| The sloped cornice of a gable or pediment | `cornice` with `rise` |
| Pilasters, flat strips (lesenes), engaged piers | `pilasters` (`capital` 0 and `base` 0 for plain strips) |
| A molded frame round a window, the ring of an arch | `surround` [width, depth] on an opening in `wall` |
| A grille, a pierced screen, leaded lights | `grille` [across, up] on an opening in `wall` |
| Ridge and hip tiles | `cap` on a gable or hip `roof` |
| A campanile with arches, clocks, corner strips | `tower` (`rings`, `corners`, a storey's `panel`) |
| A vaulted ceiling: barrel or groin vaults, arches between bays | `vault` (`bays`, `kind`, `ribs`, `along`) |
| A room you will see inside (a chapel, a hall) instead of a solid block | `room` (`openings` by side, `floor`, `ceiling`) |
| Chandeliers, pendant lanterns | `chandelier`, or the building's own when its design differs |
| Wall lights | `sconces` (`kind` lantern, torch or candle) |
| An altarpiece, shrine, tomb or door frame with columns and a pediment | `aedicule` (`attic`, `niche`, `steps`) |
| A lantern, cupola or small dome | `fittings` item `dome` on a `tube` drum, or `lathe` for a shaped one |
| Columns with bases and capitals, altars, benches, crosses | `fittings` items `column`, `box`, `taper`, `tube` |
| A part made in Blender's window | `mesh_file` (see above) |
| Stucco scored like stone; marble or marbleizing; painted ornament; mosaic | surfaces `scored-stucco`, `faux-marble`, `stencil`, `mosaic` |

A new look for a material is a new pattern in `surfaces.py`, built from its helpers.

## 6. Review
- `bldg validate`, `bldg build --timeline`, read the `warnings` in `manifest.json`.
- Overlay every photo with a camera again, each at the photo's year (`--date`). For the real look anywhere else: `bldg shot --at x,y,z --look x,y,z [--inside] [--date YEAR]`; `bldg render` gives plain proportion views.
- Write `reports/run-N.md`: what each source showed, the building in words, where witnesses disagreed and what you decided, what each overlay still shows wrong, what is still uncertain, and the code you added. Put the open questions in `building.json` too.
- Once per building, change one claim (say a roof pitch), build, and check in `manifest.json` that only the parts that use it changed their `shape_hash`.

## Blender
`bldg build` runs Blender headless (`blender --background --python src/bldg/blender/build_scene.py -- --building <id> [--date YEAR] [--timeline] [--render] [--out PATH]`); its window never needs to open. In a live session, `build(repo, building_id, date=None)` from that file loads the scene to look around.
