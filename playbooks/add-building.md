# Playbook: add or improve a building

Work through the steps in order. `bldg next` tells you where you are, and `AGENTS.md` has the rules and stop rules. After each step, tell the person what is done, what is not, and what you decided.

## 1. Identify the building
Settle which building this is before any modelling. (The Brenham house was first mixed up with a famous house two lots away.)
- **Describe it.** Set `type` (a word from the list in `docs/data-model.md`), `place` (city, region, country) and `summary` (one to three plain sentences). `tags` and `also_called` are optional and help search.
- **Pin it, exactly or not at all.** `location` is where the model's origin (0, 0, 0), the south-west ground corner of the main volume, is on Earth. Get an outline of the building from a map you can cite (county footprint, OpenStreetMap outline, a dated aerial), fit the model's footprint to it, and record `lat` and `lon` with every decimal (at least 6), `bearing_deg`, an honest `accuracy_m`, `origin` in words, `basis` (what was fitted to what, how well it agreed) and the `sources` used. The method is in `docs/data-model.md`, "Pinning the origin". A search or geocoder point is not a measurement of the origin: do not use one. You can do this once the massing model exists (step 3): for now set status and namesakes, and come back to pin it. If you cannot match it, leave `location` null and add an open question. For a gone building, match against things that still exist or a dated aerial, and give a larger `accuracy_m`.
- **Does it stand?** Check current aerial and street-level imagery and older dated imagery. Set `status_today` to `stands` or `gone`. If gone, fill `ended` and give every component a `valid_to`. If you cannot tell, leave `unknown` and log what you tried.
- **Namesakes.** Search for buildings with the same or a similar name, the same address on another street, or an earlier or later building on the site. List each in `not_confused_with`. Check that every source you plan to cite is about *this* building.
- Log every search, including empty ones, in `searched`.

## 2. Collect evidence
Turn sources into claims, honestly labeled, in small batches.
1. Read `open_questions` and `searched` first. Do not repeat a logged search.
2. Create `sources/<id>.json` per link (short lowercase id such as `sanborn_1912`): you write `id`, `url`, `title`, `kind`, `note` and `status: "unchecked"`, and `bldg check-links` fills in the rest. Cite only what you opened.
   **Every photo and drawing gets its metadata,** including ones the person hands you: find the page it comes from and record `date` with `date_basis` (caption, EXIF, an upload date in the page or the file address, or what the picture shows), `author` and `publisher` as credited, and `view` (where the camera stood; for an interior or a single part add `model` `at`/`look` in model meters). Put the date in `title` too. A photo whose date you cannot pin is still useful: give a range and say why. Never invent a date, an author or a page.
3. Write claims, one file each in `claims/`, for what the model needs: when it was built and each later change; footprint, storeys, roof shape and pitch, porch, chimneys, openings, trim; what was removed and when; materials as `finish.*` claims (`finish.walls`, `finish.roof`, `finish.foundation`, `finish.trim`).
4. Pick the level (`docs/data-model.md`): states it directly -> `documented` with a `locator` (sheet, page); two sources bound a date range -> `bracketed`; reasoned from documented facts -> `inferred` with `method` and `derived_from`; nothing supports it but the model needs a value -> `guessed` with `method` naming the rule or prior.
5. Keep each claim's evidence small: the best one to three sources. Cite a large photo collection once, and cite the specific item only for the claim that needs it. Search for what a missing claim needs, not for everything that exists.

**Which source wins**
| Fact | Trust most | Then |
|---|---|---|
| Size, plan, roof pitch | measured drawings, cited by sheet | a map footprint (outline only), then photos scaled from a known size |
| What it looked like in year Y | photos dated to that year | later descriptions |
| When built or changed | permits, deeds, dated records, newspapers | maps and photos that bracket the date |
| Where it stands | maps and aerial imagery | street addresses, which change |
A drawing outranks a photo for size. A dated photo outranks a drawing for what stood in a given year, because a plan only shows what was intended. When they disagree, keep both claims, log it in `open_questions`, and say in the claim's `note` which one the model follows. A size read off a photo is `inferred`, with `method` naming the part you scaled from and its documented size. Photos and street-level or aerial imagery are `kind: photo`, with the date in `locator` and where it was taken from in `view` (`docs/data-model.md`).

**Materials decide the textures.** Every wall, roof and foundation part needs a material claim. Written down or seen in a dated photo -> `documented`. Reasoned from what is documented -> `inferred`. Nothing says -> `guessed`, with `method` naming the period and region prior ("clapboard siding, typical of 1880s Texas frame houses"). A guessed material still beats grey, and the model shows it as guessed. Materials change over time: one claim per period with `valid_from` / `valid_to`. Color is a separate `color.*` claim (step 4).

**Where to look.** Library of Congress HABS/HAER/HALS records and drawings; Sanborn fire insurance maps (compare editions: a footprint change brackets a date); city and county records, historical commission surveys, National Register nominations, local newspapers and archives; the architect's papers and parish or institutional histories; local library or university collections. Contributors may submit links: open each one before citing it.

## 3. Massing model
Main volumes and roofs only, each tied to claims, before any ornament or small openings. A wrong mass makes all the detail wrong.
1. Start with the oldest documented state. One component per physical part that can change independently (main volume, roof, porch, chimney, window run, later addition), in `components/`.
2. Pick the closest generator (`bldg describe` lists them). Put real numbers in `params` (meters), or point at a claim with `{"claim": "<id>"}`. Every number should trace to a claim; if one has none, add a `guessed` claim naming the prior.
3. Fill `valid_from` / `valid_to` from the claims. If a date is only bracketed, use the earliest plausible year and say so in `note`. For a change, add a component with `replaces` set to the old one in the same year. For a demolition, set `valid_to`.
4. Parts must connect: sit on the ground (min Z near 0) or touch another part alive at the same time.
5. `bldg validate`, then `bldg build --timeline`, then read the `warnings` in `manifest.json`. Check the scale against a documented dimension, render, review (below).

## 4. Detail and textures (the default target)
**High detail.** Someone who knows the building should recognize it from across the street, and anyone should read it as a real, well-made building, not a diagram. Detail is the point; accuracy is tracked by the claims, so it can be fixed later.
- **Model what a person across the street would see:** cornices and the blocks under them, raking cornices on gables, pilasters and corner strips, raised rings round arches and frames round windows, grilles, bars and glazing patterns, belt courses, ridge tiles, lanterns, cupolas and domes, columns with bases and capitals, clock faces, crosses, steps and railings, chimneys with caps. Towers, apses, bays and porches are their own components. Roofing, siding and masonry coursing are textures, not modeled pieces.
- **Guess, and say so.** Where a photo shows an area but not its detail, or no photo shows that side at all, draw the most likely detail for the building's style, period and region, and mark it `guessed` with the prior in `method` ("half-round ridge tiles, standard on clay barrel-tile roofs of the 1920s"). A labeled guess beats a blank wall: anyone can correct the claim later and the model follows. One claim can cover one kind of detail everywhere it appears (all the window grilles, all the ridge tiles). The only things you must not invent are specific, checkable facts no source shows: an inscription, a date stone, a named statue, a scene in a mural.
- **Spend polygons where they show, not where they don't.** No modeled bricks, tiles or shingles (the texture and its relief do that), no smooth curves where 12 to 16 sides read as round, no detail inside walls or under roofs nobody can see. A large church fits in about 150k triangles and 10 MB; a house in a tenth of that. Over that, stop and report what is using the budget (count triangles per part from the GLB) before adding more.
- **Textures are drawn by code** (`src/bldg/surfaces.py`), never downloaded: one 512 px grey tile per surface at real-world scale, multiplied by the part's color, plus a relief (normal) map made from the same tile. 512 px is the cap; a bigger tile costs memory and shows nothing more at this scale. Changing a `finish.*` claim must change the part's `shape_hash`.
- **Color.** A cited color photo gives an `inferred` `color.*` claim (sample sunlit and shaded areas and take a tone between). With no color source, a `guessed` color from the style and material ("buff stucco, typical of 1920s Mission Revival") still beats grey.
- **Add details one change at a time,** biggest first, building and checking each in the viewer.
- **Never put ground or non-building objects in a component** (no ground plane, terrain, lawn, road, trees, fences, cars, people), except a garden or terrace marked with `feature`. The ground is just Z = 0; the viewer draws its own floor.
- Take the homepage picture when you finish (`docs/viewer-spec.md`, "Homepage").

### The detail kit (reuse before you write code)
`bldg kit` lists every generator and surface; `bldg kit <name>` prints one in full with examples from built buildings to copy (the docstrings in `src/bldg/blender/generators.py` are the same text). The pieces that fit most buildings:
| You see | Use |
|---|---|
| A molded cornice, with dentils or brackets, or an arched corbel table | `cornice` (`blocks`, `arches`, `returns`) |
| The sloped cornice of a gable or pediment | `cornice` with `rise` |
| Pilasters, flat strips (lesenes), engaged piers | `pilasters` (`capital` 0 and `base` 0 for plain strips) |
| A frame round a window, the ring of an arch | `surround` [width, depth] on an opening in `wall` |
| A grille, a pierced screen, leaded lights | `grille` [across, up] on an opening in `wall` |
| Ridge and hip tiles | `cap` on a gable or hip `roof` |
| A campanile with arches, clocks, corner strips | `tower` (`rings`, `corners`, a storey's `panel`) |
| A lantern, cupola or small dome | `fittings` item `dome` on a `tube` drum |
| Columns with bases and capitals, altars, benches, crosses | `fittings` items `column`, `box`, `taper`, `tube` |
| Stucco scored to look like stone blocks | surface `scored-stucco` |
| A vaulted ceiling: barrel or groin vaults, arches between bays | `vault` (`bays`, `kind`, `ribs`, `along`) |
| A room you will see inside (a chapel, a hall) instead of a solid block | `room` (`openings` by side, `floor`, `ceiling`) |
| Chandeliers, pendant lanterns | `chandelier` (one component, a point per light in `at`) |
| Wall lights | `sconces` (`kind` lantern, torch or candle) |
| An altarpiece, shrine, tomb or door frame with columns and a pediment | `aedicule` (`attic`, `niche`, `steps`) |
| Marble or painted marbleizing, painted ornament, mosaic | surfaces `faux-marble`, `stencil`, `mosaic` |

**When the kit is missing something,** compose it from `fittings` if it appears once. If it is a kind of shape that many buildings have (a dormer, a bay window, a balustrade, a rose window, a dome), add it to the kit: a parameter on an existing generator if it is a variation, otherwise one new generator, general enough for other buildings, with its parameters explained in its docstring and a line in the table above. Build and check it before the next one. A new look for a material is a new pattern in `surfaces.py`, built from its helpers. Never hand-model a one-off mesh in Blender: it cannot be rebuilt from data.

## 5. Interior (only when asked)
The same detail rules as outside. Build in order, checking each: the shell (floor, walls with thickness and window reveals, ceiling or roof structure) -> structural rhythm (columns, piers, arches: count and spacing from photos) -> the focal area on a raised platform with steps and rail -> fixed furnishings (seating in rows with aisles, doors, fixtures) -> ornament.
- Ornament is **flat panels:** a mural or stained-glass window is a framed panel at the right place and size, its color sampled from a cited photo (`color.*` claim).
- Scale from a known size (a door, column spacing) and name it in `method`; label the result `inferred`.
- Quality bar: right proportions and rhythm, nothing floating or hollow, every surface textured. A room no photo shows stays closed.

## Review (after every build)
1. `bldg render` makes front, 3/4 aerial, side and 3/4 rear views in the cited colors. Look at the earliest and the latest year. Textures and lighting show only in the viewer (`bldg serve`): look there too.
2. Confirm the scene contains only component objects (no ground plane or helper objects).
3. **Photo-match.** Pick 2 or 3 cited photos from different views, ideally different years. Render the model from a matching camera for that year, list every visible difference (proportions, what is present or missing, colors, rhythm), and fix the biggest. A render that ignores a photo it cites is a `generation error`.
4. Check textures in the viewer: each matches its claim and the scale is right (a brick course is not a door high). If a part floats, find the claim or position that put it there.
5. Write `reports/run-N.md`: date, Blender version (`bpy.app.version_string`), command used, findings, what you changed. Label each problem `data gap` (we did not know), `generation error` (we knew, the generator drew it wrong), `source conflict` or `validator miss` (a rule should have caught it; add the rule).
6. Once per building, change one fact (say a roof pitch), validate, build, and compare `shape_hash` in `manifest.json`. Only the parts that take a number from that claim should change. If more did, the dependencies are wrong.

## Blender
All logic lives in functions in `src/bldg/blender/`. The headless entry point is `blender --background --python src/bldg/blender/build_scene.py -- --building <id> [--date YEAR] [--timeline] [--render] [--out PATH]`. In a live session use `build(repo, building_id, date=None)` from the same file. A live session is for looking; fix problems in the data or the generators and rebuild.
