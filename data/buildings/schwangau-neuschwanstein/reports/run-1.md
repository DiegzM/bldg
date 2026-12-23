# Run 1: Neuschwanstein Castle, Schwangau

- Date: 2026-12-22. 46 sources (all load), 104 claims (64 inferred, 34 documented, 5 guessed, 1 bracketed), 310 parts, years 1869 to today.
- Not Hohenschwangau Castle across the valley, and not the planned Falkenstein. Visitor security was neither researched nor drawn.

## The building in words
A long, narrow castle on a rock ridge that drops on every side. From west to east: the Palas, five floors under a steep roof, its west part turned 11.4 degrees, with a two-storey loggia on the west gable, a tall stair tower on the north and a lower one on the south; the upper court (0 m) between the Knights' House on the north and the Bower on the south; the Square Tower; the lower court 7.25 m below; the connecting wing; and the brick gatehouse, reached by a road on a buttressed wall. The 90 m keep with its chapel was planned for the upper court. Only its foundation and an outline in the paving exist, and only the outline is drawn.

## How the sizes were found
| Step | What | Result |
|---|---|---|
| Outlines and roofs | state survey building model (`lod2_2026`), laser roofs | about 0.3 m; used as fixed points |
| Layout, wall lines, courts | plan of the whole castle (`plan_gesamt`), two more floor plans | agree with the survey to about 0.5 m, except the south half of the gatehouse, where the survey was followed |
| Heights the survey leaves out | `solves/outside.json`, four photos together | floors, strings, turret and tower heights, each to about 0.2 to 0.7 m |
| Test | `aerial_2005`, held back from the solve | median 0.57 m, worst 2.03 m |
| Second test | `bridge_2025`, used for no main size | outlines within about 1 m; its south roof showed chimneys and dormers up to 5 m out of place, corrected |

The lens of the court photo was first taken as 40 to 45 degrees; its file data give about 34. The solve was repeated with the right lens: no height moved by more than about 0.2 m.
No section or elevation with a scale was found. Floor levels come from windows seen from outside; heights inside the halls are inferred.

## Cameras checked against the model
All are "rough" by the tool's measure. All were laid over the model and looked at.
| Photo | Residual | What the overlay shows |
|---|---|---|
| loc_photochrom (1890 to 1905) | 3.3 px | gatehouse, towers and gable sit on the print; the road wall too |
| court_east_gable (2008) | 4.9 px | court gable sits; the side wings stand up to about 70 px off. The laser roofs and two other photos support the drawn wings, so the loose distance of this camera is the likely cause, not proven |
| johannes_1886 (1882 to 1885) | 5.2 px | window rows, gables, roof, scaffold extent agree |
| bridge_2025 | 6.3 px | see above; the camera's distance is loose by 67 m of 261 |
| aerial_nw (2023) | 6.9 px | roofs and north side agree |
| west_2017 | 11.2 px | six points only; loggia and windows agree; the side turret of the north tower was too small and too close in |
| aerial_2005 | 12.5 px | long lens; good to about 1 m |

## Place, height, ground
- Pin and bearing from the survey model; the orthophoto shows the same edges. The OpenStreetMap outline has the same shape but lies about 6 m west and 3 m north of both, so it was not used for the place.
- z = 0 is 968.9 m: laser terrain 968.85 to 968.91 m in the upper court; heights from aerial photographs of 2024 give 969.01 to 969.12 m. These are two different methods, 0.2 m apart. No published spot height was found.
- The viewer's height data near the castle are the same laser terrain, but it rounds them over 10 m, which takes the ridge away. Seven `ground` records bring it back: nearly 300 spots on the rock, the approach road, both courts, the stairs, the terrace, and a guessed higher ridge before 1869.
- The cliff holds. The Bower's foot stands 27 m lower than the court beside it. The rock looks smooth, because the terrain has 1 m cells and the viewer draws no trees or ledges.
- Corrected after the first run: a square ring of land, 800 to 1600 m from the castle, was drawn 1090.5 m too low in every year, like a trench. The height data and the `ground` records were right. The program that writes `landscape.glb` kept each block's first height in 16 bits, and the mountains here stand too high above the castle for that. The program is fixed and the landscape made again. Along 36 lines out to 3 km the drawn land now follows the laser terrain (middle difference 0.0 m in that ring, at most 13 m on steep rock, where heights are rounded). On the gorge walls 140 to 400 m out, that rounding still changes heights by up to 19 m.
- `bldg check --ground`: nothing floats in any year; five notes on places filled to ground level.
- Changed in the last check: the feet of the Bower bay and of both stair towers got an underside, because the viewer left loose strips of ground along them. The blind arch between the Bower and its tower ran far below the rock and opened a pit; it now ends on a sill at -14.8 m. Where the arch really ends is not known (guessed).

## Checks on the final build
Model file 8.9 MB. `bldg validate`: no errors or warnings. `--overlaps`, `--closed` and `--ground` pass. The main room counts as open to the sky from 1873 to 1880, when the Palas had no roof (`c-roofless`).

## Coverage: sources per angle and era
| | before 1869 | 1869 to 1886 | 1886 to 1910 | 1990 to 2010 | 2011 to 2026 |
|---|---|---|---|---|---|
| South, gorge side | 1 (tiny view) | 2 | 0 | 1 | 3 |
| West | 0 | 2 | 0 | 0 | 2 |
| North | 0 | 0 | 0 | 1 | 2 |
| East, gate | 0 | 0 | 1 | 0 | 1 |
| Upper court | 0 | 1 | 1 | 1 | 3 |
| Lower court | 0 | 0 | 0 | 1 | 1 |
| Throne Hall, Singers' Hall | 0 | 0 | 4 | 0 | 2 pages |
| Plans | 0 | 0 | 0 | 1 | 3 |

Emptiest: the north side before 1990 and the gate while it was being built. The gatehouse in its first years is therefore drawn from its finished look.

## Where witnesses disagreed
- **Palas walls in the 1870s.** A text says the first floor in 1876; the Schradler photograph, "circa 1875" on its page, shows two storeys more. The photograph is taken as 1877 to 1879.
- **Square Tower in 1886.** Texts say it was in scaffold when the king died; a photograph dated 1886 shows its south side bare up to the corbels. Only the top is drawn in scaffold until 1889.
- **Height of the north tower.** The first reading was 68 m; three photos and the texts agree on 65 m.
- **A mirrored slide.** `levy_court` shows the court the wrong way round.
- **A wrong title.** `from_north_2023` says 2024; its file data say October 2023.

## What stands in for what
Gable figures are plain stand-ins. Wall paintings, mosaics and patterns are plain color fields. Capitals and candle stands repeat simple shapes. The throne was never made and is not drawn.

## Still uncertain
See `open_questions` in `building.json`: yearly progress of the Palas, inside heights, the ruins before 1868, the date of the paving outline, the rock face under the trees, the darker walls of 1992, and whether anything is in scaffold in December 2026 (pictures of May and August 2025 show none on three sides; the gate side is hidden).

## Code
Own generators in `src/bldg/blender/custom/schwangau_neuschwanstein.py` (names start with `nsw_`). No shared code was changed.
