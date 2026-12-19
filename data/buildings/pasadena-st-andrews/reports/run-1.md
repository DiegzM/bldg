# Run 1: St. Andrew Catholic Church

- Date: 2026-12-15
- Blender: 5.2.0 LTS
- Commands: `bldg validate`, `bldg build --timeline`, `bldg build --date 1927 / 1928 / 1930 / 1980`, `bldg render` (2026 and 1928), all with `--building pasadena-st-andrews`
- Result: 84 parts, 0 build warnings, GLB 3.4 MB. Validator: 0 errors, 1 warning (`vestibule-covered` has no finish, on purpose: two sources disagree on the material).
- Parts by level: 83 inferred, 1 guessed. Claims by level: 29 documented, 4 bracketed, 71 inferred, 1 guessed.

## Scale check
No drawing with dimensions was found, so there is no documented size to check against except the tower: 150 ft in the 1927 article, 152 ft to the tip of the roof in the model. All other outside sizes come from the 2016 laser scan.

## Findings
| What | Label | Done |
|---|---|---|
| No original plans found online; every size is `inferred` | data gap | logged in `open_questions` and `searched` |
| Rooms behind the apse, the north-east block and the north-west wing: use and layout unknown | data gap | drawn closed; noted on the parts |
| North side seen only partly in photos | data gap | plain walls, noted |
| Size of the piazza not measured | data gap | `guessed`, drawn as a ghost; fountains and trees left out |
| Dates of the organ, pews, side altars and chandeliers unknown | data gap | bracketed 1928-2016, shown from 1928 |
| Murals, Stations and stained glass are plain tones | data gap | by choice; the playbook leaves such ornament out |
| Tower height, cost, canopy height, vestibule covering, street corner | source conflict | both sides kept in `open_questions` |
| Chapel side walls showed the outside color from within | generation error | `wall` now lines its side walls too |
| Columns looked flat and faceted | generation error | round shapes are shaded smooth and carry the marble pattern |
| Low roofs around the apse are simplified; small gaps remain next to the round wall, seen only from straight above | generation error | open |
| Street slope left out, so the south porch has 2 steps instead of about 5 | data gap | noted on the part |

## Changes to the code
- Textures (`surfaces.py`) and the `finish` / `color` rules, with tests.
- Generators: `wall`, `tower`, `apse` for the outside; `trusses`, `fittings` for the interior, which was asked for. Small options on `roof` and `volume`.
- Viewer: Outside / Cutaway / Inside, history on the timeline, color swatches, first view and light from a chosen corner.
- `bldg serve` works without `--building` and opens the list.
- Regression: all 53 Brenham parts keep the same `shape_hash`.

## Links
Three sources are marked `suspect` by the automated check (two Calisphere pages send it an empty answer, Ship of Fools has a certificate problem) and one is `blocked` (Library of Congress). All four were opened by hand on 2026-12-15.
