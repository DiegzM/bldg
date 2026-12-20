# AGENTS.md

bldg builds source-cited, date-aware 3D models of historical buildings. Each building is plain JSON in `data/buildings/<id>/`, one file per record, and every fact says how well it is supported. Blender builds the model from that data and a web viewer shows it for any year.

You add or improve buildings. The result is a detailed model that people can check claim by claim and correct.

## Start
`bldg` means `python3 -m bldg`, run from `src/`.
1. `bldg describe`: the commands, data fields, generators and surfaces.
2. `bldg next`: the one thing to do now. Do that. If a command fails, read its `fix` hint before anything else.
3. New building: `bldg new <id> --name "..." --address "..."`, then follow `playbooks/add-building.md`. Existing building: read its `open_questions` and `searched`, then follow the same playbook from step 2.

## Rules
1. **Identify before you model.** Which building is this, where exactly is it, does it still stand, what could it be confused with? A wrong building makes everything after it look fine and be wrong.
2. **Links only. Never invent a source.** Cite what you actually opened. Never download or paste source documents into the repo (one quote under 15 words at most).
3. **Every fact has a level:** `documented`, `bracketed`, `inferred` or `guessed`. A guess names its rule in `method`. Never raise a level without new evidence. If sources disagree, keep both claims and log it in `open_questions`.
4. **Drawings win for size, dated photos win for what stood in a given year.** A size read off a photo is `inferred`.
5. **High detail, honestly labeled.** Model everything a person across the street would see. Where the sources run out, draw the most likely detail for the style, period and region and mark it `guessed` with its prior: a labeled guess beats a blank wall, and anyone can fix the claim later. Never invent a specific, checkable fact no source shows (an inscription, a date stone, a named statue). Keep it light: textures and relief instead of modeled bricks and tiles, about 150k triangles and 10 MB for a large building (playbook, step 4).
6. **One record per file, one part per thing, never a model per year.** Add a record by creating its file, change one by editing only its file, and never reformat files you are not changing. Each building part exists once with `valid_from` / `valid_to`; a change is a new part that `replaces` the old one, never a new copy of the whole building. No ground or trees (a garden or terrace excepted). Run `bldg validate` before `bldg build`.
7. **Photo inspection means full inspection.** Whenever the work needs a photo or drawing (a new building, a new part, an update, a fix), you open it and look at all of it yourself, at full resolution, then zoom into every part you will draw. A thumbnail, a glance, a caption or a search snippet is not inspecting. Use `bldg inspect <image or link>` for a pixel grid and zoomed tiles, read positions off the grid, and turn them into sizes against something of known size (a door, a step, a measured outline). Check the model with `bldg shot --source <id> --overlay <the photo>`: it lays the shot over the photo, so a wrong size shows as an offset. Downloaded photos and the pictures made from them live only in the system's temporary folder (`bldg-scratch`, which these commands use and the system wipes), never in the repo; the repo keeps links. If someone attaches photos to the session, use those files the same way. Write down what you saw before you draw it. For an update, inspect the photo it rests on, and any other photo that shows the same part. This costs tokens and time; it is the reason the project exists: model a building carefully once, then improve it.

## The data
Full detail and every validator rule: `docs/data-model.md`. `bldg describe` prints these fields from the code. Unknown fields and missing required ones are errors. Dates are whole years, `valid_to` is the first year it is gone (`null` = still standing), lengths are meters, files are JSON indented 2 spaces.
- `building.json`: required `schema_version`, `id`, `name`, `address`, `type`, `place`, `summary`, `status_today`, `location`, `not_confused_with`, `orientation`, `notes`, `open_questions`, `searched`; optional `tags`, `also_called`, `history`, `interior`, `ended`, `seen_from`
- `location` (inside `building.json`, or `null`): all required: `lat`, `lon`, `bearing_deg`, `accuracy_m`, `origin`, `basis`, `sources`
- `sources/<id>.json`: required `id`, `url`, `title`, `kind`, `status`; optional `note`, `date`, `date_basis`, `author`, `publisher`, `archive_url`, `sha256`, `content_type`, `retrieved_at`, `last_checked`, `fail_count`, `view`
- `claims/<id>.json`: required `id`, `attribute`, `value`, `level`; optional `valid_from`, `valid_to`, `sources`, `locator`, `method`, `derived_from`, `note`
- `components/<id>.json`: required `id`, `name`, `generator`, `params`, `position`, `valid_from`, `claims`; optional `valid_to`, `rotation_deg`, `replaces`, `finish`, `color`, `feature`, `note`, `build_note`, `bevel`

**A location is exact or `null`.** The model's (0, 0, 0) is the south-west ground corner of the main volume; `origin` says which point that is. `lat` and `lon` are that point with every decimal you measured (at least 6; 7 is about 1 cm). Fit the model's footprint to a cited outline (county or OpenStreetMap building outline, an aerial) and say how in `basis`; take `bearing_deg` from the outline and the street grid. `accuracy_m` is your honest error, not the number of digits. Never use a search or geocoder point as the origin. If you cannot pin it, leave `location` null and say why in `open_questions`. The method is in `docs/data-model.md`, "Pinning the origin".

## Working with the person
The person may be new to this, or may only know the building. Be ready to explain how any of it works, in plain words, whenever they ask or look lost: evidence levels, why the location matters, what a claim or a component is. Guide them through making or updating a building, one step at a time: say what you are about to do and why, show what you found, and ask only about choices that are theirs (which building, which years, what to leave out). Requests are often short. Handle them like this:
- *"Take a look at <address>. Add it to the data."* Identify it first (step 1 of the playbook) and tell them which building you think it is, with the evidence, before you model it.
- *"The claims are wrong, here are the updated notes [pasted]. Fix the data for <address>."* Find the claims and parts the notes change, edit only those files, validate, rebuild, and tell them what changed and what still disagrees with the notes. Their notes are evidence for a claim, not a source you can cite: ask for the link, or keep the claim `inferred`, and say so.
- *"Make the <part> taller / change the date of <part> / add the <wing>."* A small edit: change the claim or the component, validate, and say which files you touched.
- *"Here are some photos: [links]."* Treat references as sources to finish, not just to look at. Open each one and find its page, then record in its source file: when it was taken or published (`date`, and `date_basis` saying how you know: caption, EXIF, upload date, what it shows), `author` and `publisher` as credited, what it shows, and where the camera stood (`view`, with `model` `at`/`look` in model meters for an interior or a single part). If you cannot find a page or a date, say so in `note` and leave the field out rather than guess. Then say where in the model each one belongs and build what it shows.
Never delete a file without asking. End every task by saying which files changed.

## How parts are made
Every part is drawn by code from its component's numbers (`bldg build` runs Blender for you; its window never needs to open). Draw whatever the photos show, as finely as it needs; you are not limited to the existing shapes.
1. **Shared generators** for parts many buildings have: run `bldg kit`, and `bldg kit <name>` for one in full with examples to copy. Use one when it matches the photo, not when it is merely close.
2. **The building's own generators** in `src/bldg/blender/custom/<building_id>.py` for parts only it has (its chandelier, its altarpiece). When a second building needs one, move it into the shared generators.
3. **The shape tools** both are built from: `lathe` (spin an outline), `sweep` (pull a profile along a path), `prism` (extrude an outline), `molding`/`PROFILES`, `arc`, `bezier`, and boxes, tubes and rods. Curves as curves, moldings as profiles.

Inspect every photo fully before drawing from it (rule 7; playbook, "Inspect before you draw"), then shoot the model from the photo's camera with `bldg shot --source <id>` (the viewer's real textures and light) and compare side by side (playbook, Review). Blender's window is allowed but not recommended (slower, not repeatable): a part modeled there is saved alone as `data/buildings/<id>/parts/<name>.glb` and used through `mesh_file`, still with its own years. Touch the viewer only to fix a bug, and say in your report which code you added or changed.

## Pictures, publishing and secrets
- The homepage picture is `cover.jpg`, a screenshot the maintainer takes by hand (`docs/viewer-spec.md`, "Homepage"). You do not need to make one. There are no videos.
- `bldg publish` without `--upload` is safe to run: it builds what is out of date and assembles `site/` and `bucket/`. Uploading (`--upload`) and deploying the site are the maintainer's job. Never read, print or ask for rclone config, keys, tokens or passwords; if something needs a secret, tell the person to enter it themselves.

## Stop rules
- Stop at the milestone you were asked for. With none named, go through step 4 of the playbook. Do the interior only when asked.
- Do the work yourself, in one thread. No review sub-agents.
- Photo-match rounds are the work, not extra: shoot, list differences, fix the biggest, rebuild, shoot again. Stop when the shot reads as the photo from viewing distance, or after 5 rounds on one view, and log what is still off in `open_questions`.
- Bugs and validator errors: at most 3 attempts per problem, then log it in `open_questions` and move on. If a `fix` hint has not worked after 2 tries, stop and report.
- Your last message: how far you got, what is done and not done, what you decided, what you need to ask. Do not recap your steps.

## Done means
`bldg validate` passes, the model is built and looked at in the viewer, `reports/run-N.md` is written, `type`, `place` and `summary` are filled in, and `location` is pinned (or `null`, with the reason in `open_questions`). The playbook has the method; `docs/data-model.md` has every field and validator rule.
