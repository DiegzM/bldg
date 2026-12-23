# bldg

![Scrolling through the history of Notre-Dame, the Templo Mayor, the Reichstag and Pennsylvania Station in bldg](docs/bldg.gif)

## Overview
**Historic buildings as they stood in any year, with the evidence for every part.** See them at [diegzm.github.io/bldg](https://diegzm.github.io/bldg/).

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
- St. Andrew Catholic Church, Pasadena, CA (1927-28), with its interior
- Incarnation Catholic Church, Glendale, CA (1951-52), with its interior
- Mission San Juan Capistrano, CA (from 1776), with the Great Stone Church before and after the 1812 earthquake
- Torre Latinoamericana, Mexico City (1948-56), from its steel frame to today, with the offices that stood there before
- Pantheon, Rome (from 25 BC), Agrippa's temple, then Hadrian's domed building through its years as a church
- Parthenon, Athens (from 490 BC), as temple, church, mosque, ruin and restored monument
- Independence Hall, Philadelphia (from 1735), with every steeple and the Assembly Room
- Notre-Dame, Paris (from 1182), from the half-built church to the fire of 2019 and its restoration
- Hagia Sophia, Istanbul (from 415), as church, mosque, museum and mosque again, inside and out
- White House, Washington (from 1800), with the 1814 fire, every wing since, and the East Room inside
- Colosseum, Rome (from 80), from the full arena with its awning to the quarried ruin and today's monument
- United States Capitol, Washington (from 1800), from one small wing through the 1814 fire to the iron dome, with the Rotunda inside
- Great Buddha Hall of Tōdai-ji, Nara (from 749), three halls over one Buddha, two of them burned, with the years it sat in the open
- Mosque-Cathedral of Córdoba (from 786), every enlargement of the mosque, then the cathedral built through its middle, with the forest of arches inside
- Templo Mayor, Mexico City (from 1325), seven pyramids one inside the other, the buried years, and the excavated ruin
- Pennsylvania Station, New York (1906 to 1966), from bare steel to the great waiting room and glass concourse, then torn down stage by stage
- Reichstag, Berlin (from 1885), Wallot's dome, the fire, the ruin of 1945, the domeless years, the wrapping and Foster's glass dome
- Taj Mahal, Agra (from 1632), the marble tomb inside and out, with its mosque, guest house, gate and garden walls above the Yamuna
- Neuschwanstein Castle, Schwangau (from 1869), rising in scaffold on its rock ridge, with the Throne Hall and Singers' Hall inside
- The Alamo, San Antonio (from 1724): mission, the fort of 1836, ruin, Army store, shop and shrine

Twenty is a start. Adding more is the point.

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

Uploading adds and replaces files but never deletes any. After removing a building from `data/buildings/`, publish as usual (it leaves the homepage), then delete its old models from the bucket: `rclone purge <rclone remote>:<bucket>/<building id>`.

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

## Film credits
The film at the top uses footage of Notre-Dame by [Tasnim News Agency](https://www.tasnimnews.ir/en/news/2019/04/17/1991616/video-shows-damage-done-to-notre-dame-cathedral-by-fire) (April 2019, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), cropped and shortened). Pictures and documents: Detroit Publishing Co. (Library of Congress); McKim, Mead & White monograph; G. W. Bromley atlas, 1916; Transactions of the American Society of Civil Engineers, 1910; Pennsylvania Railroad; Sgt. Hewitt, No. 5 Army Film & Photographic Unit (Imperial War Museums, BU 8573).
