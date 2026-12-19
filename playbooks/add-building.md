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
2. Create `sources/<id>.json` per link (short lowercase id such as `sanborn_1912`): you write only `id`, `url`, `title`, `kind`, `note` and `status: "unchecked"`, and `bldg check-links` fills in the rest. Cite only what you opened.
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

**Materials decide the textures.** Every wall, roof and foundation part needs a material claim. Written down or seen in a dated photo -> `documented`. Reasoned from what is documented -> `inferred`. Nothing says -> `guessed`, with `method` naming the period and region prior ("clapboard siding, typical of 1880s Texas frame houses"). A guessed material still beats grey, and the model shows it as guessed. Materials change over time: one claim per period with `valid_from` / `valid_to`. Color is not a material. Record one only if a source states it or a cited color photo shows it, as a `color.*` claim, never as a guess.

**Where to look.** Library of Congress HABS/HAER/HALS records and drawings; Sanborn fire insurance maps (compare editions: a footprint change brackets a date); city and county records, historical commission surveys, National Register nominations, local newspapers and archives; the architect's papers and parish or institutional histories; local library or university collections. Contributors may submit links: open each one before citing it.

## 3. Massing model
Main volumes and roofs only, each tied to claims, before any ornament or small openings. A wrong mass makes all the detail wrong.
1. Start with the oldest documented state. One component per physical part that can change independently (main volume, roof, porch, chimney, window run, later addition), in `components/`.
2. Pick the closest generator (`bldg describe` lists them). Put real numbers in `params` (meters), or point at a claim with `{"claim": "<id>"}`. Every number should trace to a claim; if one has none, add a `guessed` claim naming the prior.
3. Fill `valid_from` / `valid_to` from the claims. If a date is only bracketed, use the earliest plausible year and say so in `note`. For a change, add a component with `replaces` set to the old one in the same year. For a demolition, set `valid_to`.
4. Parts must connect: sit on the ground (min Z near 0) or touch another part alive at the same time.
5. `bldg validate`, then `bldg build --timeline`, then read the `warnings` in `manifest.json`. Check the scale against a documented dimension, render, review (below).

## 4. Detail and textures (the default target)
Medium-high detail with textured surfaces.
- **Include:** roofs with the right pitch, overhang, ridges, hips, dormers and chimneys; porches with floor, columns, railings and steps; windows and doors in the documented count and places, with frames; trim bands (cornice, belt course, foundation band, corner boards); towers, apses and bays as their own components; a `finish` on every wall, roof and foundation part.
- **Leave out:** carving, figurative scenes and fine ornament, hardware, small objects, landscaping unless it is a garden or terrace. Roofing and siding are textures, not modeled shingles.
- **Depict what the photos show,** as closely as you can for the year asked. Not 4K, but a visitor should read it as a sound, well-made building. If unsure about something a photo shows, model it and label it `inferred`. Do not leave it out or flatten it to a box.
- **Detail needs a claim.** Generic filler is allowed where a photo shows the area but not the detail (sash style, floor pattern, pews in rows): label it `guessed` and name the prior in `method`. Never invent a specific scene, inscription or pattern that no source shows.
- **Add details one change at a time,** in order of importance, building and checking each. A missing kind of shape (tower, apse, dome, arcade) gets **one** small parametric generator in `src/bldg/blender/generators.py`, built and checked before the next. At most 3 new generators per building. Never hand-model a one-off mesh in Blender: it cannot be rebuilt from data.
- **Textures** are drawn by code (`src/bldg/surfaces.py`): small tiling images, one per surface, never downloaded, at real-world scale, in neutral tones. Changing a `finish.*` claim must change the part's `shape_hash`.
- **Never put ground or non-building objects in a component** (no ground plane, terrain, lawn, road, trees, fences, cars, people), except a garden or terrace marked with `feature`. The ground is just Z = 0; the viewer draws its own floor.
- If `timeline.glb` passes 5 MB, stop and report before adding more. Take the homepage picture when you finish (`docs/viewer-spec.md`, "Homepage").

## 5. Interior (only when asked)
Decent detail, not perfect. Build in order, checking each: the shell (floor, walls with thickness and window reveals, ceiling or roof structure) -> structural rhythm (columns, piers, arches: count and spacing from photos) -> the focal area on a raised platform with steps and rail -> fixed furnishings (seating in rows with aisles, doors, fixtures) -> ornament.
- Ornament is **flat panels:** a mural or stained-glass window is a framed panel at the right place and size, its color sampled from a cited photo (`color.*` claim).
- Scale from a known size (a door, column spacing) and name it in `method`; label the result `inferred`.
- Quality bar: right proportions and rhythm, nothing floating or hollow, every surface textured. A room no photo shows stays closed.

## Review (after every build)
1. `bldg render` makes front, 3/4 aerial, side and 3/4 rear views. Look at the earliest and the latest year.
2. Confirm the scene contains only component objects (no ground plane or helper objects).
3. **Photo-match.** Pick 2 or 3 cited photos from different views, ideally different years. Render the model from a matching camera for that year, list every visible difference (proportions, what is present or missing, colors, rhythm), and fix the biggest. A render that ignores a photo it cites is a `generation error`.
4. Check textures: each matches its claim, the scale is right (a clapboard course is not a door high), and guessed ones read as guessed. If a part floats, find the claim or position that put it there.
5. Write `reports/run-N.md`: date, Blender version (`bpy.app.version_string`), command used, findings, what you changed. Label each problem `data gap` (we did not know), `generation error` (we knew, the generator drew it wrong), `source conflict` or `validator miss` (a rule should have caught it; add the rule).
6. Once per building, change one fact (say a roof pitch), validate, build, and compare `shape_hash` in `manifest.json`. Only the parts that take a number from that claim should change. If more did, the dependencies are wrong.

## Blender
All logic lives in functions in `src/bldg/blender/`. The headless entry point is `blender --background --python src/bldg/blender/build_scene.py -- --building <id> [--date YEAR] [--timeline] [--render] [--out PATH]`. In a live session use `build(repo, building_id, date=None)` from the same file. A live session is for looking; fix problems in the data or the generators and rebuild.
