# Contributing

bldg grows one building at a time. Anyone can add a building, correct a fact or add detail. You do not need to know 3D or code: the data is plain JSON, and an AI agent can do most of the work with you.

## 1. Get the repo
Clone it (the URL is on this repo's GitHub page), then make a branch for your change:

    git clone <repo-url>
    cd bldg
    git checkout -b add-<building-id>

You need Python 3.9+ to read and check data. Blender (tested with 5.2 LTS) is only needed to build the 3D models; you can add and check data without it. Run `bldg` commands from the `src/` folder as `python3 -m bldg ...`.

## 2. Use an AI agent (recommended)
Open the repo folder in an agent that can read files and run commands (Claude Code, for example) and ask in plain words. It reads `AGENTS.md`, explains what it is doing, and guides you step by step. **Use the latest, most capable model you have.** Newer models find better sources, follow the evidence rules more closely and have better 3D generation quality.

Things you can say:
- *"Take a look at 311 N Raymond Ave, Pasadena. Add it to the data."*
- *"The claims are wrong, here are the updated notes/images: [paste]. Please fix the data for 411 W Alamo St, Brenham."*
- *"The tower on St. Andrew's is too short. Sheet 4 of the drawings gives its height. Fix it."*

Ask it to explain anything ("what is a claim?", "why is this one only inferred?"). You still review the result: is it the right building, and does each source link open and say what its claim says?

## 3. Or work by hand
All data is in `data/buildings/<id>/`, one JSON file per record. Every field and rule is in `docs/data-model.md`, and `python3 -m bldg describe --building <id>` prints them from the code.

**Add a building.** The full steps are in `playbooks/add-building.md`. In short:
1. `python3 -m bldg new <id> --name "..." --address "..."` creates the folder.
2. Fill in `building.json`: `type`, `place`, `summary`, `status_today`, and what you know of the rest.
3. Add `sources/<id>.json`, one per link you opened, then run `python3 -m bldg check-links --building <id>`.
4. Add `claims/<id>.json`, one per fact. Each has a level: `documented`, `bracketed`, `inferred` or `guessed`, with the evidence that level needs.
5. Add `components/<id>.json`, one per building part: a generator, its measurements, the years it stood, and the claims behind it.
6. `python3 -m bldg validate --building <id>`, then `python3 -m bldg build --timeline --building <id>` (needs Blender).
7. Pin where the model stands on Earth (`location`, see `docs/data-model.md`, "Pinning the origin"), or leave it `null` and say why in `open_questions`.

**Update a building.** Edit only the file that holds the thing you are changing, then validate. A wrong date or fact is one claim file. A part that takes its size from a claim (`{"claim": "<id>"}`) follows when you change the claim. A part that stood longer or shorter is its `valid_from` / `valid_to`.

## 4. The rules that matter
- **Links only.** Never copy a source into the repo, and never cite one you have not opened.
- **Every fact has a level**, and guesses say what rule they follow.
- **Learn as much about the building as you can, in all its years.** Every source is a witness; a confirmed drawing weighs most but photos still count. Where the sources run out, a reasonable detailed guess labeled `guessed` beats a blank wall; anyone can correct it later.
- **A location is exact or `null`.** Never use a search result as the pin.
- **One building, or one topic, per pull request.**

## 5. See your change on your computer
You never need the bucket, a key or any account. The published models live in a bucket that only the maintainer can write to, and your copy does not use it. Everything you need is on your computer:

1. `python3 -m bldg validate --building <id>` checks the data. This needs only Python.
2. `python3 -m bldg build --timeline --building <id>` makes the model. This needs Blender (free, from blender.org).
3. `python3 -m bldg serve` prints a link. Open it to see the homepage and the viewer, reading the models you just built.
4. Optional: `python3 -m bldg shot --building <id> --source <photo id>` saves the model as seen from that photo's camera, to compare with the photo (needs Playwright, see README).

A fresh clone has no models, because built files are not stored in git, so the homepage says "Nothing is built yet" until you build. Without Blender you can still add and validate data and open a pull request. The maintainer builds and checks the model before publishing it.

## 6. Before you open a pull request
- `python3 -m bldg validate --building <id>` shows no errors for every building you touched. Warnings are allowed.
- If you changed code, `python3 -m unittest discover tests` passes (run it from the repo root).
- Do not commit `out/` (built models) or `.private/`.
- In the description, say which building, what changed, and which sources support it.

A maintainer reviews every pull request. The validator checks structure, not truth, so the reviewer checks that it is the right building and that the sources support the claims. Merged data is built and published by a maintainer.

## Changing the code or the format
Shapes are drawn by code: shared generators in `src/bldg/blender/generators.py`, a building's own in `src/bldg/blender/custom/<building_id>.py` (see the playbook, "How parts are made"). Adding or improving these is welcome in a pull request with the building that uses them; say what you changed. A building's own generators may use any Blender Python. You may also model a part in Blender's window, though it is slower to change: save that one part as `data/buildings/<id>/parts/<name>.glb` and use it through a `mesh_file` component with its own years. Never save a whole building, or one model per year.

For changes to the data format, open an issue first; they follow `docs/data-model.md`, "Changing the schema".
