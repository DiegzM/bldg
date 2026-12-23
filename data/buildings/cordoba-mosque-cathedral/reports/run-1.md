# Run 1: Mosque-Cathedral of Córdoba

- Date: 2026-12-22. 78 sources: 77 load; `fernandez_puertas_2000` was opened and read, but the link checker cannot verify its server's certificate and marks it `suspect`.
- 77 claims, 940 parts, years 786 to today, model file 9.12 MB.
- `bldg validate`: no errors or warnings. Overlapping faces: none. Openings to the sky: none, apart from the declared open site of 1523-1547. `bldg check --ground`: nothing floats in any of 37 years tested.
- Today (December 2026) the building stands and is in use as a cathedral and a visited monument.

## The building in words
The prayer wall is on the south side. In the model y runs north to the court, x east, and z = 0 is the hall floor.

| Years | What changes | How we know |
|---|---|---|
| before 785 | nothing drawn; walls and mosaics were dug up, their meaning is disputed | texts |
| 786 | first hall, 11 aisles, court without galleries | plan of 1868, measures by Félix Hernández quoted in 2000 |
| about 793 | first minaret, 6.06 m square | base measured; its height is a guess |
| 833 | hall longer to the south | plan, chapter's page |
| 951, 958 | court longer, great minaret 8.46 m square, second layer on the court front | texts, painting of about 1500 for the minaret's look |
| 962-966 | hall longer again: mihrab, its three domes, Villaviciosa skylight | plan, section of 1873, photos |
| 987 | eight more aisles to the east, wider court | plan, texts |
| 1236-1489 | church inside the mosque; Royal Chapel 1371, Gothic nave 1489 | texts, plan |
| 1510-1516 | court galleries rebuilt | chapter's page |
| 1523-1607 | cathedral in the middle; open site drawn 1523-1547 | texts; the years of the open roof are inferred |
| 1593-1664 | bell tower round the old minaret | texts, photos |
| 1697 on | Salazar chapel; plaster vaults over the aisles early in the 1700s | texts, photos of about 1890 |
| about 1900-1975 | marble floor, gates restored, flat wooden ceilings back in the first three halls | texts give periods only |
| 2025-2026 | fire of August 2025 in the Anunciación chapel, 50 to 60 m²; vault rebuilt by July 2026 | press |

## Coverage: main witnesses per side and era
| | before 1523 | 1523-1850 | 1850-1930 | 1930-2026 |
|---|---|---|---|---|
| Plan | later plans, read back by phase | plan_1741 | mae_plan_1868 | commons_plan_toledano, osm_mosque, pnoa_ortho |
| Section | **none** | villanueva_1776 | mae_section_1873 | **none** |
| South | **none** | **none** | river_old (1856) | river_a, b, c, south_a, b, c, fortepan_1971 |
| West | **none** | **none** | west_old, east_old (mirrored print) | west_a, b, c |
| East | **none** | **none** | east_1892 | east_a, b, c, d, e |
| North and court | **none** | **none** | patio_old, tower_old, perdon_1874 | tower_b, patio_a, ext_core |
| Roofs | **none** | **none** | mae_section_1873 | roof_a to roof_f |
| Tower | painting of about 1500 (ugr_tower_study) | plan_1741 | tower_old | tower_a, tower_b |
| Hall, mihrab | texts | villanueva_1776 | hall_old, mihrab_old, villav_old | hall_a, maq_a |
| Cathedral inside | - | villanueva_1776 | choir_old | crossing_a, choir_a, transept_a |

No picture of any outside face before 1741 was found, so every earlier look is worked out from what still stands. The print filed as an east side (east_old) is the west side, mirrored: its negative number reads backwards.

## Sizes solved from photos
`bldg solve outside` uses seven photos and holds two back.

| Held back | Median error | Worst |
|---|---|---|
| roof_c | 0.18 m | 0.49 m |
| river_b | 0.38 m | 1.27 m |

Heights in meters: crossing roof tip 39.6, choir ridge 33.4, choir eave 26.2, buttress piers 19.1, Palmas block 13.3, aisle ridges 12.1, Salazar roof tip 24.6, tower 21.2 / 32.5 / 40.0 / 46.0 / 52.5, statue 57.7. The top of the south wall is weak: 11.5 and 12.0, each give or take 0.6.

Two more solves cover the long walls. **Neither has a photo held back, so nothing tests them.**

| Solve | Photos | Ledge under the merlons | Drawn |
|---|---|---|---|
| west-side | west_b, west_c | 11.0 m, give or take 0.5 | 10.6 m |
| east-side | east_a, east_b | 11.75 m, give or take 0.45 | 11.4 m |

The west is drawn at the low end because west_old shows the wall one step lower than the south-west corner (11.2 m). The photos would rather have about 0.3 m more: this stays open. For the east there is one outside check: the press gives the San Nicolás gate about 13 m, and 11.4 m plus merlons plus the terrace 0.55 m below the floor makes 12.95 m.

**A mistake made and corrected.** The first west-side solve gave 9.5 m. Its camera for west_b had a 51 mm equivalent lens, while the photo's file says 41 mm, and the tower behind the wall came out far too large. The lens is now held at the file's value and the tower's known heights are included. The same check showed that the tower's upper storeys had been drawn too wide.

## Cameras
| Photo | Quality | Residual, px |
|---|---|---|
| roof_a | good | 4.9 |
| roof_c | rough | 6.4 |
| roof_e | good | 5.5 |
| river_a | good | 4.6 |
| river_b | rough | 4.5 |
| river_c | rough | 2.2 |
| tower_b | good | 4.9 |
| west_b | rough | 10.9 |
| west_c | rough | 10.8 |
| east_a | good | 3.8 |
| east_b | good | 5.2 |

The west_b and west_c points stand at 10.9 m, near the solve, not at the drawn 10.6 m.

Not fitted: maq_a, hall_a, hall_old, choir_old, mihrab_old, villav_old (inside, which bay is not certain or too few known points), crossing_a (a stitched panorama), south_c (one flat front seen square on; a solve needs two photos), roof_b, roof_d, roof_f, ext_core, patio_a, patio_old, tower_a, tower_old, west_a, west_old, east_c, east_d, east_e, east_1892, river_old, south_a, south_b, fortepan_1971 (compared by eye only).

## Where sources disagree
| Question | Witnesses | Decision |
|---|---|---|
| Tower height | chapter 54 m; plan of 1741 70.5 varas, about 59 m; photos 57.7 m to the statue's top | photos; 54 m fits the top without the statue |
| Choir ridge | 31.6 (1873), 33.4 (photos), 34 (map) | photos |
| Aisle ridges | 13 to 13.6 (1873), 12.1 (photos), 13 (map) | photos |
| Crossing | 37 (1776), 39.6 (photos), 40 (map) | photos |
| Court galleries in 951 | chapter: scholars disagree; encyclopedia: porticoes; excavation report: a caliph's portico whose remains are gone | drawn as a guess |
| Mihrab room | eight sides (chapter), seven (English encyclopedia) | eight |
| Outer aisles of the first hall | there from the start, or added in the 800s (Pavón asks) | from the start |
| Floor height above the sea | gallery floor surveyed at 104.6 m; terrain model 105 m | 104.7 m, give or take 0.3 |

## The ground
Today's street heights are used for every year, because no older ones were found. The level patch under the building follows its outline at each stage (786, 833, 951, 962, 987), so land not yet built on keeps its natural slope toward the river.

## Still uncertain
- The court's east wall is taken to be as high as the hall's east wall; no photo of it was opened.
- The carving of the gates is simplified to rings, frames and rows of arches.
- The first roofs were lower than today's by an unknown amount; one height is drawn for all years.
- The court floor of 987 lay 0.35 m lower; one level is drawn.
- Years 1713, 1910 and 1975 for vaults and ceilings, 1750 for the south-west arches and 1500 for the street terraces are single years standing for periods or guesses.
- The north wall is taken to be as high as the west wall.
- The floor before 1900 has the gray-brown of the photo of about 1890; for earlier centuries that is a guess.
- After July 2026 nothing was found on the fire repair or on the San Nicolás gate, which had scaffolding then.
- Script bands are drawn as plain ornament.

## Refused or not found
UNESCO's page, a study on core.ac.uk and plans in the Junta's archive refused automated access. No measured east or west elevation was found.

## Not drawn
The bishop's seat, the third tier of the altarpiece, eight small windows at the foot of the crossing dome, the niche and gable of San Clemente on the south wall, the lobes of the small gate arches, and the orange trees. A thin dashed seam shows on the court front near x = 37.
