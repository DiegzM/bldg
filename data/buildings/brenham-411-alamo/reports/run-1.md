# Run 1: Reichardt-Schuerenburg House

- **Date:** 2026-12-15
- **Blender:** 5.2.0 LTS, headless, macOS
- **Commands:** from `src`: `bldg validate`, `bldg build --timeline`, `bldg build --date 1888`, `bldg build --date 1930`, `bldg render --date 1888` (also 1930 and 2026)
- **Data:** 21 sources (15 ok, 5 suspect, 1 blocked), 71 claims (28 documented, 2 bracketed, 31 inferred, 10 guessed), 53 components
- **Looked at:** front, 3/4 aerial, side and 3/4 rear for all three years, next to HABS sheets 3 to 7

## Result
| build | parts | warnings |
|---|---|---|
| timeline.glb | 53 | 0 |
| 1888 | 39 | 0 |
| 1930 | 42 | 0 |

**The years differ where they should.** In 1888 the rear is one open porch and three chimneys stand on the roof. By 1930 the large metal-roofed porch wraps the rear, with a storage room under it. By 2026 the porches are closed rooms, the chimneys are gone and there is a stove pipe.

**Only components are exported.** The GLB files were read back outside Blender. The node names equal the component ids alive in that build, every node has its `extras`, and there are no cameras, lights, ground or helper objects. The lowest point is Z = 0.

## Update test: passed
Changed `c-roof-pitch` from 43.7 to 35 degrees in a copy of the repo. `build` refused until `validate` ran again. Then 4 of 53 parts changed `shape_hash`: `roof-front`, `roof-bay`, `roof-west`, `roof-rear`. Those are exactly the parts that cite the claim. Putting 43.7 back gave the original hashes.

Limit: only numbers linked with `{"claim": ...}` follow a claim. Positions and some lengths are typed in, so a changed `c-front-depth` would move the walls but not the roof end. The notes on the three roofs say so.

## Open findings
1. `source conflict`: **Siding.** Sheet 1 says clapboard, the materials list on sheet 6 says shiplap. Both claims are kept. The model shows plain walls.
2. `source conflict`: **Windows of the rear rooms.** Sheet 7 draws windows and a door in the west wall, the plan on sheet 3 draws it solid. The model follows the plan there. In the south wall the plan shows no windows and the elevation does; there the model follows the elevation.
3. `source conflict`: **Name.** The record says Schuerenburg, the text on sheet 1 says Schuerenberg.
4. `data gap`: **1888 to 1912.** No map before October 1912 draws this lot. The 1888 model is the 1912 outline carried back, because the house history names no earlier change.
5. `data gap`: **Dates of the closed-in porches.** The evidence only brackets them between 1920 and 1995. 1934 and 1935 are guesses. The 1931 and 1947 Sanborn maps could narrow this, but the Library of Congress has not put them online.
6. `data gap`: **The 1925 work.** The record gives the year and nothing else. The model assumes it was the wraparound porch.
7. `data gap`: **Kitchen enlargement, 1920s.** It is documented, but the outline of the house did not change, so there is nothing to show.
8. `data gap`: **Chimneys.** The attic drawings show where they were. Their height and the year they came down (1950) are guesses.
9. `data gap`: **Early porch posts.** Their spacing is copied from the front porch.
10. `generation error`: **Flat ground.** The lot slopes by about 1.3 ft; the model has one level, so the height of the foundation is an average.
11. `generation error`: **Missing ornament.** Not drawn: brackets and the round ornament on the gables, the cornice on the north faces of the kitchen and the parlor bay, and the carving of the porch railing, which is a plain panel.
12. `generation error`: **Missing steps.** The steps at the hall door and the rear door are on sheet 3 but not in the model, so those doors open about 1 m above the ground.

## Fixed in this run
- `generation error`: The porch generator crashed when a roof inset was 0.
- `generation error`: The first renders were dark and cut off the model. Framing and exposure now come from the size of the model.
- `generation error`: `build --date` gave false floating warnings when a part stood on one that had been replaced.
- `generation error`: Four openings onto the courtyard porch were incomplete. The entry and bedroom doors were missing, and a low dining room window was drawn as a door.
- `validator miss`: The wall height (6.163 m) did not follow from its own method. It is now 6.089 m, which puts the ridge at the printed 25'-2". No code rule can catch this; a second reader did.
- `validator miss`: The height of the foundation band had no claim. It now has one. The validator does not check that every number has a claim.
- `validator miss`: A documented claim with only dead sources passed if it also had `derived_from`. Sizes such as `"5.5"`, 0 or null passed and then broke the build. Both are errors now, with tests.

## Links
`check-links` found 15 sources ok. The Library of Congress record page blocks automated checks (403), so the same record is also cited through the Library's JSON address. The five UT Austin map links from the project notes return 404. They stay listed as suspect, and no claim uses them.
