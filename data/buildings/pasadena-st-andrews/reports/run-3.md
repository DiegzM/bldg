# Run 3: exterior detail, textures and light

- Date: 2026-12-19. Blender 5.3.1 (the `bpy` module, headless), same build script as the Blender app.
- Commands: `bldg validate`, `bldg build --timeline`, `bldg render`, all with `--building pasadena-st-andrews`; viewer screenshots in headless Chrome; `bldg build --timeline --building brenham-411-alamo` for the regression.
- Goal: a model that reads as the real building rather than a diagram. Looked again at the 2008 front photo, the 2016 south-east photo and the 2014 tower photos.

## What changed in the data
| Change | Evidence | Level |
|---|---|---|
| Wall tone `#cf9f85` to `#d3ae93`, brick `#a8603d` to `#b47a50` | re-sampled from the 2008 and 2016 photos, sunlit and shaded | inferred |
| Narthex walls `stucco` to `scored-stucco` | stucco scored in courses, 2008 front photo | documented |
| Narthex: pilasters between the arches, rings round the arches, a dentil cornice | 2008 front photo, 2016 MaiTai Tom photos | documented |
| Pierced grilles in the arched windows (front, narthex, clerestory) | 2008 and 2016 photos | documented; the cell count is inferred and the real pattern is finer |
| Dentil cornices on the nave and front, replacing bracket strips | 2008 front photo | documented |
| Raking cornice up the front pediment | 2008 front photo | documented |
| Plain strips between the clerestory windows | 2016 south-east photo | inferred: they may be downspouts |
| Tower: rings round every arch, corner strips, a light square centered behind each clock, white dials with dark numerals | 2008 front photo, 2014 tower photo | documented; the panel tone is inferred |
| Lanterns: round drums with domes and a cross | 2016 south-east photo | documented |
| Half-round ridge tiles on the clay gable and hip roofs | no photo is close enough | guessed, prior named |

## What changed in the code (reusable, see the detail kit in the playbook)
- Surfaces: 512 px tiles with a relief (normal) map from the same tile; new `scored-stucco`; richer `brick`, `clay-tile`, `stone`, `stucco`. Tiles are stored so the viewer multiplies by the brightness itself (before, they decoded darker and the colors read too red). GLB textures are JPEG.
- Generators: `cornice` (dentils, modillions, arched corbel table, returns, raking with `rise`), `pilasters`; `surround` and `grille` on wall openings; `cap` (ridge tiles) on roofs; `rings`, `corners` and a storey `panel` on `tower`; `dome` in `fittings`; `Shape.rod` for bars between two points; clock dials with numerals.
- Viewer: soft environment light, warm sun and cool sky, filmic tone mapping, outlines only on the selected part.

## Photo match
| What differs | Label | Done |
|---|---|---|
| Tower brick read as flat red; photos show tan brick in courses | generation error | brick texture with relief, re-sampled tone |
| Walls read salmon; photos show cream stucco | generation error | re-sampled tone, texture decoding fixed |
| Facade and narthex were bare walls | data gap | cornices, pilasters, arch rings, grilles |
| Clock faces were grey disks | generation error | white dials, dark numerals and hands |
| Lanterns had cone caps | generation error | domes |
| Grilles are a square grid; the real screens are finer pierced patterns | data gap | left |
| Downspouts and lamps on the front are not modeled | data gap | left |
| Olive trees in the piazza read as mushrooms | generation error | left (site feature, not this run) |

Checks: validate 0 errors (1 known warning, `vestibule-covered`). 107 nodes, 0 build warnings. `timeline.glb` 5.66 MB, about 95,000 triangles, 215 primitives, 17 textures (322 KB). Brenham: builds, 53 nodes, 0 warnings. Unit tests OK.
