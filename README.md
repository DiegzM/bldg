# bldg

**Historic buildings as they stood in any year, with the evidence for every part.**

Pick a year and the building changes: wings appear when they were built and vanish when they were torn down. Click any part and see how we know: the sources, and how sure we are.

## Why it matters
Old buildings get remodeled, demolished and forgotten, and the proof of what they looked like is scattered across archives, maps, drawings and photos. Today every 3D model of one starts with the same research from zero, and an AI can draw a convincing building in a minute without telling you which parts are real.

bldg keeps the research, the evidence and the model together, so it is done once and anyone can build on it.

## What you get
- **A model for any year** we have evidence for. Download it as a GLB, whole or just the parts you pick, for a game, film, artwork or AR scene. GLB is a standard 3D format that Blender, game engines and web viewers can open.
- **Evidence on every part.** Each fact is `documented`, `bracketed` (dated between two sources), `inferred` or `guessed`, and links to its sources. Guesses are labeled and say what rule they follow.
- **Data agents can use directly.** Plain JSON, one small file per record, with sources, claims and dated parts. No searching the whole web: read it, extend it, or fix it.
- **Always checkable.** We link to sources and never copy them. A validator and a deterministic build stop bad data from becoming a pretty but wrong model.

## Who it's for
- **Creators** who want an accurate historic building without researching it.
- **Historians and local history groups** who want their findings kept and shown.
- **AI agents and developers** who need structured, sourced building history.

## Buildings so far
- Reichardt-Schuerenburg House, Brenham, TX (1888, gone by 2008)
- St. Andrew Catholic Church, Pasadena, CA (1927-28), with its interior

Two is a start. Adding more is the point.

## Try it
Needs Python 3.9+ to read and check data, and Blender (tested with 5.2 LTS on macOS) to build models.

    cd src
    python3 -m bldg serve        # open the printed link
    python3 -m bldg next         # what to do next on a building
    python3 -m bldg validate     # check data (no Blender needed)
    python3 -m bldg kit          # the reusable parts, with examples
    python3 -m bldg shot --building <id> --source <photo id>   # the model as the viewer shows it, from that photo's camera
    python3 -m bldg inspect <photo file or url> --building <id>  # the photo whole and in zoomed tiles with a pixel grid, to measure from
    python3 -m bldg vp <photo file or url>                    # its straight lines, vanishing points, horizon, eye height
    python3 -m bldg solve <name> --building <id>              # find sizes from several photos at once, tested on photos held back
    python3 -m bldg fit-camera <source id> --building <id>    # fit that photo's camera from pairs in sources/<id>.fit.json
    python3 -m bldg overlays --building <id>                  # every fitted camera rendered over its photo, with contact sheets
    python3 -m bldg check --closed --building <id>            # is any space open to the sky (build runs it too)
    python3 -m bldg build --timeline

## Publish (maintainer only)
Checking a model against photos needs a few Python packages: `pip install numpy scipy opencv-python-headless pillow playwright` (numpy is also needed by `bldg build`, which runs `check --closed`). `bldg shot`, `overlays` and `fit-camera`'s overlay need Playwright and either `python3 -m playwright install chromium` or Google Chrome (set `CHROME=/path` if it is somewhere unusual). Pictures go to `out/<id>/shots/`.

`bldg publish` checks every building, builds only the ones whose data or Blender code changed, and assembles two folders: `bucket/` (the models) and `site/` (the viewer, which also holds a copy of the models unless `--public-url` is set). Try it locally with `python3 -m http.server -d site 8000`. Add `--upload <rclone remote>:<bucket>` to send `bucket/` to your bucket, and `--public-url <address>` so the site loads models from there; then `site/` is all a static host needs. The bucket key lives in your own rclone config (`rclone config`), never in this repo, so only the person who holds it can upload. `--force` rebuilds everything.

## What a fact looks like
Each file in `data/buildings/<id>/claims/` is one fact:

    {"id": "c-built", "attribute": "built", "value": "1927-1928", "level": "bracketed",
     "sources": ["post_1927", "wikipedia", "parish_history"],
     "locator": "1927 article: foundations being poured; first Mass in May 1928"}

## Contribute
Read `CONTRIBUTING.md`: clone the repo, then add or update a building by hand or, better, with an AI agent (use the latest models). The agent reads `AGENTS.md`, explains as it goes and guides you. You can say things like:
- *"Take a look at <address>. Add it to the data."*
- *"The claims are wrong, here are the updated notes: [paste]. Please fix the data for <address>."*

Or open an issue with a link to the source, or send a pull request with the new `sources/` and `claims/` files. A person should check anything that says *which* building it is or *where*: the validator checks structure, not truth.

## Where things are
- `data/buildings/<id>/`: the data. `building.json`, plus `sources/`, `claims/` and `components/` with one file per record
- `CONTRIBUTING.md`: how to add or update a building
- `AGENTS.md` and `playbooks/add-building.md`: the instructions for agents
- `docs/data-model.md`: every field, the location rules and every validator rule
- `src/bldg/`: the `bldg` command, validator and Blender build; shapes are drawn by code in `src/bldg/blender/generators.py` (shared) and `src/bldg/blender/custom/` (one file per building). `viewer/`: the web page. `tests/`: run `python3 -m unittest discover tests` from the repo root
