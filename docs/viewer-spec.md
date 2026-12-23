# Viewer spec (v1)

One static page that works for **any** building. Same template, different data. No framework, no build step: plain HTML, CSS and JavaScript modules, with three.js loaded from a CDN import map (pin the version). Files: `viewer/index.html`, `viewer/style.css`, `viewer/viewer.js`, `viewer/landscape.js` (the ground), `viewer/glb.js`.

URL: `viewer/index.html?b=<building-id>`. With no `b`, the same page is the homepage (`home.js`). The short address `http://localhost:<port>/` leads there.
Run: `python3 -m bldg serve` (serves the repo root on localhost and prints the URL). The viewer reads, relative to the repo root:
- `out/<id>/timeline.glb` and `out/<id>/manifest.json`. `out/` is read from `window.BLDG_OUT` (set in `viewer/config.js`, default `../out`); `bldg publish --public-url` writes a `site/viewer/config.js` that points it at a bucket, which must allow CORS from the site
- `out/<id>/landscape.glb` (written by `bldg landscape`), only when the data has `location.elevation`; missing or broken, the plain floor shows instead
- `out/<id>/data.json` (written by `bldg build`: the building, its sources, claims and components in one file). The page refuses data or a manifest whose `schema_version` is not the `SCHEMA` number at the top of `viewer.js`, and shows the building's `location` under the address as a link to the origin on a map

Nothing in the page is specific to one building. Title, address, years, parts and documents all come from the data.

## Look
- Architectural, mostly black. Page and panels near-black (`#0a0a0a`), the 3D view a half-dark landscape (see "Landscape"), text white / soft white (`#f2f2f0`), secondary text light grey (`#b9b9b4`), hairline rules (`1px`, low-opacity white). No gradients on UI chrome, no rounded-pill buttons, no drop shadows. Think architectural drawing set: thin lines, generous spacing, small uppercase tracked labels.
- Fonts (Google Fonts), chosen to sit between a clean modern UI face and a historical, literary sans:
  - Headings and labels: **Josefin Sans** (light weight, uppercase, wide letter-spacing; has an early 20th-century architectural-lettering feel).
  - Body and numbers: **Libre Franklin** (revival of a classic American gothic; modern but with history).
  Put both in CSS variables (`--font-head`, `--font-body`) so I can swap them in one place.
- The year readout is large, light weight, and changes smoothly.
- Evidence levels are shown with line and tone, not bright colors: documented = solid white, bracketed = solid grey, inferred = dashed, guessed = dotted. The timeline uses these marks; the panel spells the level out in words, with a legend at the top that ties word and mark together.

## Layout
- Full-viewport 3D canvas as the background of the page.
- Top-left: small header with the building name and address.
- Bottom: the timeline (below).
- Right: an expanding panel (below).
- Responsive: works on a phone-width screen. On narrow screens the panel opens as a bottom sheet over the timeline's top edge.

## Homepage
- Title "BLDG", one line of text, and one box per building in `out/index.json`: picture, name, address, `summary`, years, number of parts and sources. The whole box is a link.
- Pointing at a box draws its frame and dims the others.
- Every building page has a "BLDG" link back, above its name.
- **Pictures:** open `?b=<id>&cover`, which hides everything but the model and stops the rotation, and save a 16:10 screenshot as `data/buildings/<id>/cover.jpg` (about 1600 x 1000). `window.bldg.camera` moves the camera there. Take a new one when the model changes visibly. The maintainer takes these by hand; an agent does not need to.

## 3D viewer
- three.js with `GLTFLoader`. glTF `extras` arrive in `object.userData`: `component_id`, `valid_from`, `valid_to`, `level`, `claim_ids`, `source_ids`.
- **Display floor, not part of the model**, only for a building with no elevation yet, with `?land=0`, or with "Show the landscape" off: a soft grey circular "museum plinth" under the building, like a product shot. A radial gradient, light grey in the centre that fades smoothly to the black background at the edge, sized from the model's bounding box (about 1.8x its footprint). It also receives a soft shadow from the building (a `ShadowMaterial` or a baked-looking blurred shadow). Lighting that reads as daylight: one warm sun that casts soft shadows, a cool sky and warm ground bounce, a soft environment light for the shade (made once, not per frame) and filmic tone mapping. Surfaces show their texture and its relief (normal) map.
- **Picture quality: low, medium, high.** The switch sits in the 3D view, under Move freely, next to a Settings button that opens the panel at Settings. The choice is kept in `localStorage` as `bldg.quality`; `?q=low|medium|high` sets it for one visit. The default is high, and a slow phone can be set to low. Nothing traces rays.
  - **low**, as cheap as it gets: one pixel per CSS pixel, a 1024 shadow map with little softening, the environment light from `RoomEnvironment`.
  - **medium**: up to 1.5 pixels per CSS pixel, a sky-dome environment light (blue overhead, a darker warm ground), less hemisphere light, and a softer 4096 shadow map.
  - **high**: up to 2 pixels per CSS pixel, medium plus post-processing (`EffectComposer`).
    - The scene is drawn into a multisampled half-float target (4 samples, 2 on high-density screens).
    - `GTAOPass` adds ambient occlusion with a reach of about 2 m, denoised. Its normal pass is double-sided, like the model's materials, and follows the cutaway's clipping plane.
    - `OutputPass` does tone mapping and colour.
    - The post-processing code loads only when high is first chosen. If it fails, the page stays on the medium look and logs a warning.
- **Draw only when needed:** a frame is drawn only when the camera moved (by more than 0.1 mm), a part is fading, the selection, a setting or the view changed, or the window resized. An idle page draws nothing.
  - The shadow map is redrawn only when parts come or go, the cut moves, or the view or quality changes; it never follows the camera.
  - The timeline ruler is redrawn only when it moved.
- **Depth:** an ordinary depth buffer. The camera's near and far planes fit the view:
  - orbiting: near at 2% of the building's reach (1% in the cutaway), far past the floor's edge;
  - walking outside: 0.1 m to 4× the reach;
  - inside: 0.05 m to 2× the reach;
  - a photo camera: near at 0.2 m.
  - Faces that would flicker are kept out of the model by the build's `check --overlaps`, so no logarithmic depth buffer is needed.
  - with a landscape the far plane is at least 5 km; ground beyond 1.6 km has a depth range of its own (below).
- Because a render pass clears with the last clear colour, the background is set as `scene.background` (still `#0a0a0a`). In high it goes through tone mapping with the floor's edge, so the two still meet without a rim. The floor is created by the viewer and never read from the GLB.
- Controls: `OrbitControls` with damping, so rotate, zoom in and zoom out feel smooth. Limit the minimum and maximum distance from the model's size, and do not let the camera go below the floor; over a landscape it rises to 1.7 m above any hill in its way. Pan is off.
- **The building rotates slowly by default (auto-rotate on).** Any click or drag on the canvas stops the auto-rotate so the user is in control. It resumes after about 8 seconds without interaction, and the Settings panel has a toggle and a speed slider. (Assumption: "auto rotate when you click" means rotation stops on click. If I meant the opposite, flip it in one place and make it a named constant.)
- Parts have no outlines (outlines make the model look drawn). Click on a part: highlight it (slightly brighter, with an outline) and show its evidence in the panel, with a light background behind its row. Click on empty space clears the selection.
- Resize with a `ResizeObserver`; cap device pixel ratio at 2. Frame the model automatically on load.
- Components appear and disappear with a short fade (about 300 ms) when the year changes, instead of popping. If fading is awkward, switching visibility instantly is acceptable for v1.
- Components with `level: guessed` are drawn solid, like the rest: the panel shows their level. "Fade guessed parts" in Settings (off by default) draws them ghosted (about 55% opacity).
- **Outside, Cutaway, Inside** (buttons under the address, only when `building.json` has `interior`). Cutaway removes everything south of a plane that a slider moves; it starts at `interior.cut`, or at the south edge of the walking area; parts behind the cut can be clicked. The ground (or the plain floor) stays in every view, open wherever the parts that are drawn go below it, so it never covers a sunken room. Inside stands at eye level in the main room, with free move on.
- **Two ways to get around**, one switch ("Move freely"). Off by default: the view turns around the middle of the building, as above. On:
  - W A S D or the arrow keys move, Space goes up, Shift goes down. Forward goes where you look; inside it keeps your height. The arrows then move the camera instead of the year, unless the ruler has the focus.
  - Dragging looks around: right looks right, up looks up. Escape locks the mouse (no cursor, a dot in the middle, moving the mouse looks around, a click picks what the dot points at); Escape again frees it. If the browser refuses the lock, the next click or key does it.
  - The wheel sets the speed between a slowest and a fastest value that fit the building; a slider shows it.
  - The area is limited: outside to a circle around the building (wider with a landscape), from eye level above the ground to above the roof; inside to the floor area and `ceiling` from the data. Walls do not stop you.
  - Touch screens get buttons to hold.
  - Turning the switch off, or "Reset view", returns to the centered view.
- The first view is a corner view with mostly the front; `seen_from` picks the corner. The key light comes from the same corner.
- Components with `feature` garden or terrace can be toggled in Settings ("Show gardens and terraces").

## Landscape
The real ground within 100 km, as if no other building existed: no city, trees, water effects or scenery. `viewer/landscape.js` draws it from `out/<id>/landscape.glb`; the fields behind it are in `docs/data-model.md`, "The ground around it".
- **The file.** A GLB container, so any host serves it: JSON in `asset.extras`, one buffer. It holds ten square grids of 384 x 384 cells around the origin, along the model's axes, the finest with cells of 1.04 m, each next one twice as coarse, the last reaching 102 km. A height is the model's z on the plane that touches the Earth at the origin, so the Earth's curve (785 m at 100 km) is in it. Heights are whole steps (1 cm at the center, a little more where the land lies over 327 m above or below the origin, because a number has 16 bits), each stored as its difference from what its neighbors foretell, deflated (`DecompressionStream`). A water share per point, and for other years only the windows that differ (`states`). 0.7 to 3 MB.
- **No rings, no seams.** Over its outer third a grid turns into the next coarser one, heights and slopes alike, and its edge leaves out every second point, so it meets the coarser grid exactly.
- **The building always wins.** Whenever parts come, go or are cut, the visible model is drawn once from below into a 2048 map: the lowest surface in every column. The ground is left out where that surface is at or below it, except for one map point along the edge, which stays inside the wall. Parts that only overhang leave it alone. No year or depth is written anywhere.
- **Never a hole.** Under the cut runs a second sheet of earth, 0.3 m below the lowest surface: what has no floor shows earth.
- **Depth.** One pass: sky, the grids beyond 1.6 km with their own depth range, then the depth is cleared and the near grids and the building use the camera's.
- **Light.** The building keeps its spotlight. The same light lies on the ground around it and falls to half at two and a half times the building's width. Hills throw their own shadow (worked out once from the heights and the lamp's direction). The sky is half dark, and haze takes the ground to the sky's color at 100 km.
- **Color is not evidence:** a quiet tone from slope, height and `landscape.dry`, with a fine drawn grain near the camera so that close ground is not a blur; water is a flat, darker surface at its own level, its banks taken from the heights. The credit for the height data shows under "About the building".
- **Loading.** The building appears first; the ground fades in from the dark behind it (1.1 s). The other years are made ready ahead, and the ground slides to a new shape in 0.35 s.
- Ambient occlusion takes in the near ground, with the cut. Low quality draws a quarter of the triangles.
- Photo overlays (`bldg shot --overlay`, `bldg overlays`, `bldg fit-camera`) turn it off, so nothing hides what differs; other shots show it (`--no-land` leaves it out).

## Timeline (bottom)
- A horizontal ruler of years that **scrolls smoothly**: drag it, use the mouse wheel or trackpad, or use the left and right arrow keys. Movement has inertia and eases to rest. A fixed marker at the centre is the selected year; the year readout above it updates continuously.
- Range: from the earliest `valid_from` minus a small margin to the current year, or to the last `valid_to` if every part has one (the building is gone; the page then opens on the last year it stood). Tick scale adapts (every 10 or 25 years when zoomed out, every year when zoomed in); the ruler zooms with ctrl + wheel or pinch.
- Event marks on the ruler: one mark for each `valid_from` and `valid_to` that exists in the data, using the evidence-level line style. Hovering or tapping a mark shows a small label with the component name. Clicking a mark snaps the timeline to that year. `history` years get a short grey mark and extend the ruler back before the building.
- Selecting a year shows exactly the components alive that year (`valid_from <= year < valid_to`, `valid_to` null = still standing). This must match the build's `--date` rule.
- A play button steps through the event years in order, easing between them.

## Right panel (expands and collapses)
- A narrow vertical tab on the right edge ("INFO", with a chevron). Clicking it slides the panel open and closed smoothly. Closed by default on narrow screens, open by default on wide ones.
- From top to bottom:
  1. **Legend**: the four evidence levels, each with its timeline mark and a few words on what it means.
  2. **What changed**: "New in 1935" and "Removed in 1935" with the parts, or "Unchanged since 1925" when nothing happened that year. The last year of a building that is gone reads "Gone by 2008", with `ended` from `building.json`.
  3. **Settings** (closed; opened by the Settings button in the 3D view): auto-rotate on/off and speed, show evidence levels, fade guessed parts, show gardens and terraces, show the landscape, reset view.
  4. **Download** (closed): the whole building as it stands in the selected year, or a choice of parts, as one GLB. An open part has its own button. The file is cut from `timeline.glb` in the browser (`glb.js`): same meshes, textures and evidence extras, and every part keeps its place. Name: `<id>-<year>[-<part>].glb`.
  5. **History** (only with `history` data): one line per event with its sources; clicking the year goes there. The event of the selected year also shows under "What changed".
  6. **All parts in {year}**, with a count. One line per part: name, start year, evidence word. Clicking a row opens it and selects the part on the model; clicking again closes it. Only one part is open at a time.
  7. **About the building** (closed): name, address, notes, and `open_questions` (shown as "Unresolved").
  8. **References** (closed, with a count): every source as a link (new tab), and its link status in words when it is not `ok`. Dead sources are shown but dimmed.
- An open part shows a tally ("3 documented, 1 guessed"), then each claim with its reasoning and sources. A part picked on the canvas opens in place and scrolls into view.
- No raw data keys in the text. Labels are made from the key's words ("dressing_addition.windows" reads "Windows" inside that part); the key itself is behind a small "Details" button.
- Sources of one kind are combined: "HABS sheets 4–7" is one link. It leads to those rows in References, where each sheet has its own link.
- Parts with a `finish` show their texture in the 3D view, and the surface name in the part's entry ("Clapboard") with its evidence level. Ghosting for guessed parts applies on top of the texture.
- Secondary text is at least 13px. Keep the text column narrow.

## Out of scope for v1
Search, accounts, editing from the page, annotations, mobile polish beyond the layout above.

## Testing
Serve it, load a building, and check: it loads with no console errors; the timeline changes which parts are visible; the model rotates and stops on click; the panel opens and closes; a source link opens; each quality (`bldg shot --quality low|medium|high`) draws with no page errors or console warnings, and the cutaway looks the same in high as in low. If a headless browser (for example Playwright with Chromium) works in your environment, take screenshots at two different years. If WebGL will not run headless, say so and list what you could not check.

- Inside, two warm lamps hang a third of the way up to `interior.ceiling`, dimmer under a low ceiling so the ceiling does not wash out.

## For tools
- `?y=<year>` opens that year. `?land=0` leaves the landscape out. `window.bldg.settled` turns true when the landscape is in, or there is none. `?q=low|medium|high` sets the picture quality for that visit (`bldg shot --quality`, default high). With `?cover` or `?debug`, `window.bldg.api.look(from, at, inside)` puts the camera at a model point (meters, Z up, as in the data) looking at another, outside or in the walking view; `bldg shot` uses it to match a photo's camera.
