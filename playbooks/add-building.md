# Playbook: add or improve a building

`AGENTS.md` has the goal and the rules: as much understanding of the building as possible, in all its years; every source a witness, none the base. This is the method. `bldg next` says where you are. Tell the person what you found and decided as you go.

## 1. Identify it
- Set `type`, `place`, `summary` (`docs/data-model.md` has the type list).
- **Does it stand?** Current and older imagery; `status_today` `stands` or `gone` (a gone building gets `ended` and every part a `valid_to`).
- **Namesakes.** Same or similar names, the same address on another street, earlier or later buildings on the site: list them in `not_confused_with` and check every source is about *this* building.
- **Its height and ground.** Note spot heights, benchmarks and contour lines on every plan and map you open, and in which years the ground lay lower or higher (step 7).
- **Pin it** once the masses exist: fit the model's footprint to a cited outline or aerial; `lat`/`lon` with every decimal, `bearing_deg`, honest `accuracy_m`, `origin`, `basis`, `sources` (`docs/data-model.md`, "Pinning the origin"). Never a geocoder point. Can't pin it: `null` and say why.
- Log every search, empty ones too, in `searched`.

## 2. Gather everything
The first run does the full source search below; later runs read `searched` and the coverage table in the latest report, and search only the gaps.
- **Any kind of source counts:** blueprints and measured drawings, maps (each Sanborn edition brackets changes), satellite and aerial images, surveys, permits, National Register and other reports, newspapers, parish, institutional and architect histories, library and historical-society collections, texts, old and new photos, street-level imagery from different years.
- **Blueprints and measured drawings are gold.** Look for them first (HABS/HAER at the Library of Congress, city permits, university and architect archives). Read every sheet and every written dimension. They outrank other sources for size and layout but never cancel them: check them against photos, and note whether each shows the building as designed, as built or as later changed. If they disagree, record both and say why you chose one.
- **Cover all angles, outside and in:** front, back, both sides, roof, each main room and each distinctive part, 2 or more sources each. Work out where in the building each inside photo was taken (which room, which way it looks); with no evidence, give your best guess and say so. Many modern photos are fine, but once a side has 5 good ones, stop collecting it and look for the sides with none.
- **Cover the whole timeline:** sources from every era the building stood in, and from before and after each major change (additions, fires, earthquakes, ruin, restoration). For eras before photography, use drawings, paintings, maps, inventories and written accounts.
- **Track it in a table:** angles and rooms down, eras across, the number of sources in each cell. Always search the emptiest cells next. Put the table in `reports/run-N.md`.
- **Budget:** keep about 30-60 sources and open up to about 150 candidates; a drawing set counts as one source. Stop when the table is full, or when 10 candidates in a row add nothing new. This is a guide, not a limit: go past it for a large site, several buildings, many eras, or when historical information is scarce, as long as new sources still fill empty or thin cells.
- **Gaps:** search each empty cell at least twice in different ways, then log it as a gap in `searched` (what you tried) and `open_questions`. Never hide one.

For every source:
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

## 4. Measure, block it out, check from every view
1. **Plan first.** Before drawing it, find a sharp dated aerial (Esri Wayback, livingatlas.arcgis.com/wayback, has many years) and read walls, bays and roof edges off it; an outline alone hides them.
2. **Solve the photos together before drawing.** `bldg solve <name> --start <sources> --check <sources>` begins `solves/<name>.json`: name the unknown sizes and read the same points in every photo (`bldg inspect`'s grid), spread across the picture and in depth. `bldg solve <name>` finds the sizes and all the cameras (`docs/data-model.md`, "Solving photos together"). Hold back 2 or 3 photos in `check`; they test the answer, so report their error in the run report. Try a doubt with `--hold name=value`. Solve inside and outside separately, sharing the levels that join them.
   - `bldg vp <photo>` gives a photo's horizon and lens, and whether it is perspective-corrected (parallel verticals: `level`). Fix what you know: `eye` 1.6 for a person on the model's ground, `level`, `fov`.
   - One reading far off is a wrong reading or a wrong idea of the building: decide which and say so in `note`.
3. Draw the masses to the solved sizes, one claim each with its method. `bldg solve <name> --write-fits`, then `bldg fit-camera <source>` for each photo (it also fits one photo alone). Read `quality`, each pair's error and rivals (another camera that fits as well: add an eye height, an upright or a point in depth). Never write your own fitting or rendering scripts, or set by eye a camera that can be fitted.
4. `bldg overlays` lays the model over every fitted photo, each at its year; `bldg shot --source <id> --overlay <photo>` does one at full size. List what doesn't sit on the photo, fix the model so it agrees with all of them, and fit again after a change to the masses. Suspect the model first; blame the photo only for a reason you can name.

## 5. Detail, everywhere, every era
Start by comparing each close-up photo side by side with the model from the same spot, and list the differences. Model what a person would see, outside and in: cornices, frames, bands, piers and their steps, grilles, glazing patterns, reliefs and panels, roof edges, crosses and fittings, doors with their panels, steps and rails; inside, the structure (piers, arches, beams, ceilings), the furnishings and fittings, and what changed over the years. Where the sources run out, draw the most reasonable detail from the style, period, region, the building's own pattern and the use of each room, and mark it `inferred` or `guessed` with the reasoning. A side no photo shows gets the building's own pattern continued, as `inferred`. Never invent a specific checkable fact (an inscription, a date stone, a named statue).
- **One part per thing, never a model per year.** Each part has `valid_from` / `valid_to`; a change is a new part that `replaces` the old one. If one window changes in 1950, only that window gets a second part. Parts sit on the ground or on another part alive at the same time.
- **Claims:** one claim can cover a group of things (one for the front's sizes, one for all the grilles). Levels: `documented` (states it directly, with `locator`), `bracketed` (two sources bound a date), `inferred` (reasoned from evidence, with `method` and `derived_from`), `guessed` (the best reasonable answer, with the rule in `method`). Every number traces to a claim.
- **Materials and color:** a `finish.*` claim for every wall, roof and floor (documented, inferred or guessed from the period and region); `color.*` sampled from cited color photos, sunlit and shaded. A guessed material beats grey.
- **Light enough for a browser:** textures and relief maps for bricks, tiles, shingles and grain (`src/bldg/surfaces.py`, drawn by code, 512 px tiles); geometry for anything with depth. Curves need 12-16 sides to read round, not 64.
- No ground, trees, cars or people (a garden or terrace excepted, marked with `feature`). Run walls and steps down into the ground on every side, as deep as the lowest ground there: the building cuts the ground, and what goes too deep is hidden.

### How parts are drawn
By code from each component's numbers, so the model rebuilds from the data for any year. Use what draws the part best:
1. **Shared generators** (`src/bldg/blender/generators.py`; `bldg kit`, `bldg kit <name>`) when one matches what the photos show. A blocky stand-in is worse than a custom part.
2. **The building's own generators** (`src/bldg/blender/custom/<building_id>.py`, registered with `@generator("building", building="<id>")`) for parts only it has. They can use the shape tools (`lathe`, `sweep`, `prism`, `molding`/`PROFILES`, `arc`, `bezier`, `box`, `tube`, `rod`, `solid`, `sheet`) and any Blender Python (bmesh, modifiers, bevels, booleans, curves, arrays): build an object with `bpy` and add it to the part with `s.blender(obj, "<material>")`. When a second building needs one, move it into the shared generators.
3. **A part modeled in Blender's window** (allowed, slower to change): save that one part (transforms applied, origin at its south-west foot, meters, under 10 MB) as `data/buildings/<id>/parts/<name>.glb` and use it through `mesh_file` with its own years and claims. Never a whole building.
A component's `bevel` (meters, about 0.02) rounds hard edges where the real material is rounded.

**No shared faces.** Two faces in one plane with different materials flicker (z-fighting). Anything laid on a surface (trim, panels, bands, tiles, lining) stands at least 5 mm proud of it. Where parts meet, one stops 1 cm short or tucks 1 cm inside the other. A back face lying on the wall it is fixed to is fine: faces pointing opposite ways never flicker. When a tuck would land on a third part's face, tuck 2 or 3 cm. `bldg build` fails while `bldg check --overlaps` finds a pair. Each finding gives the two parts, their materials, `at` (a point of the biggest overlap), `extent`, the gap and the years. Fix the generator when the clash comes from how it draws, or the data (with a `build_note`) when it comes from where parts are placed.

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
| Walls of uncut field stone in mortar; a masonry ruin | surface `rubble-stone` |
| A ruin whose main room stood without a roof for some years | `interior.roofless` with its claim (`docs/data-model.md`), so the closed-roof check leaves those years out |

A new look for a material is a new pattern in `surfaces.py`, built from its helpers.

## 6. Review
- `bldg validate`, `bldg build --timeline`: it fails on overlapping faces and on openings to the sky (`bldg check --overlaps --closed` lists them, with where to look from), and warns when the file is over 10 MB, naming the heaviest parts. Read the `warnings` in `manifest.json` too.
- `bldg overlays` again for every fitted camera (good and rough; `trust` says what a mismatch there proves), each at the photo's year, and look at every contact sheet. Report each camera's `residual_px` and `quality` in the run report. For the real look anywhere else: `bldg shot --at x,y,z --look x,y,z [--inside] [--date YEAR]`; `bldg render` gives plain proportion views.
- Write `reports/run-N.md`: what each source showed, the building in words, where witnesses disagreed and what you decided, what each overlay still shows wrong, what is still uncertain, and the code you added. Put the open questions in `building.json` too.
- Once per building, change one claim (say a roof pitch), build, and check in `manifest.json` that only the parts that use it changed their `shape_hash`.

## 7. The ground around it
The viewer stands the building in the real landscape, so a wrong height floats it or buries it. `docs/data-model.md`, "The ground around it", has the fields.
1. **Check the pin again**, bearing too: lay the model's outline on a second map or an orthophoto that was not used for the pin, and write the leftover in `basis`.
2. **`location.elevation`**: find the height of the model's z = 0 in two independent ways, a spot height, benchmark or survey plan first, then lidar beside the walls. Say how far they differ. Mind the height system.
3. `bldg landscape` (needs numpy, scipy, Pillow; rasterio outside the US and France; `--list` names the height data). Read `natural_z_under_the_walls`: about 0 where the model has the ground at 0. All off by the same amount: the height or the pin is wrong. Fix that, not the ground.
4. Only then **`ground`** records, each with a claim, for what is left: a level street, a terrace, a yard at another height, an older ground in earlier years.
5. `bldg check --ground` looks at every year in which something changes; then look yourself with `bldg shot`, low, high, near, far and inside, in several years.

## Blender
`bldg build` runs Blender headless (`blender --background --python src/bldg/blender/build_scene.py -- --building <id> [--date YEAR] [--timeline] [--render] [--out PATH]`); its window never needs to open. In a live session, `build(repo, building_id, date=None)` from that file loads the scene to look around.
