You are connected to Blender through the Blender connector. Work on a repo that already exists on this computer.

Repo: {{REPO_PATH}}
Building: {{BUILDING_ID}}
Blender version this repo was tested with: {{BLENDER_VERSION}}

Step 1. Check the connection. Print `bpy.app.version_string` and tell me if it differs from the tested version.

Step 2. Read the instructions from the repo. If you have a file tool, use it; otherwise use the connector's Python tool, e.g. `print(open("{{REPO_PATH}}/AGENTS.md").read())`. Read `AGENTS.md` first, then `playbooks/add-building.md`, then `docs/data-model.md`. Do not work from memory of what these files might say.

Step 3. Build the house in this live scene with the repo's code, so every part keeps its years and can be rebuilt (do not model parts by hand in the scene; see the playbook, "How parts are made"):
```python
import sys; sys.path.insert(0, "{{REPO_PATH}}/src")
from bldg.blender import build_scene
build_scene.build("{{REPO_PATH}}", "{{BUILDING_ID}}", date=1888)   # only the parts standing in 1888
```
`build()` refuses to run until `validate` has passed on the current data. Run the repo's CLI with `subprocess` from Blender's Python:
```python
import subprocess
r = subprocess.run(["python3", "-m", "bldg", "validate", "--building", "{{BUILDING_ID}}"], cwd="{{REPO_PATH}}/src", capture_output=True, text=True)
print(r.stdout, r.stderr)
```
If `validate` fails, stop and report the errors. Do not bypass it. `build()` replaces only what an earlier `build()` made; other objects in the scene stay. `date=None` builds every part of every period at once, so old parts and the parts that replaced them overlap. Use it to inspect the timeline, not to judge one year.

Step 4. Review what you see. Use the connector's viewport/screenshot tool if it has one, or call `build_scene.render_views("{{REPO_PATH}}", "{{BUILDING_ID}}", date=1888)`, which returns the paths of four PNG files in `out/{{BUILDING_ID}}/renders/`. Look at the earliest year, the 1920s state and the latest year (`date=1888`, `date=1930`, `date=2007`, the last year it stands in the model). Also check the scene contains only the building's components: no ground plane, terrain, trees or other non-building objects (unless a component is a garden or terrace). List every visible problem: floating parts, gaps, parts that do not match their claim, wrong proportions, stray objects.

Step 5. Write the review to `{{REPO_PATH}}/data/buildings/{{BUILDING_ID}}/reports/run-N.md` (next unused N), using the format in `playbooks/add-building.md`. Label each problem `data gap`, `generation error`, `source conflict`, or `validator miss`.

Step 6. Fix only through the repo: edit the files in `components/` and `claims/`, a generator in `src/bldg/blender/generators.py`, or the building's own in `src/bldg/blender/custom/`, run validate, rebuild, and compare. After editing a Python file, reload it before rebuilding:
```python
import importlib, bldg.data, bldg.blender.generators
for m in (bldg.data, bldg.blender.generators, build_scene): importlib.reload(m)
```
When you are done, run `python3 -m bldg build --timeline` the same way as `validate`, so the web viewer gets the new model. Fix until the model agrees with every photo you have, then tell me what is still wrong. Do not invent facts to make the render look better. If something needs a number we do not have, add a `guessed` claim that names its rule.

Report at the end: what you built, what problems remain, and which of them are data gaps versus generation errors.
