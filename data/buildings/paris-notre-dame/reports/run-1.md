# Run 1: Notre-Dame de Paris

- Date: 2026-12-22. 66 sources (54 load; the Library of Congress refuses the link checker for its 12 photo pages, which were opened by hand), 80 claims (35 documented, 42 inferred, 3 guessed), 259 parts, years 1182 to today. Model file 9.98 MB.
- `bldg validate`: no errors or warnings. No overlapping faces. The closed-roof check passes; 2019 to 2024, with its fallen vaults, is recorded as open.
- Not done: the test of changing one claim and checking which parts change.

## The building in words
A long church with two aisles on each side, a transept that hardly stands out, and a half-round east end with a double walk. The high middle is held by flying arches over low aisles and chapels. A west block 19 m deep carries two square towers. All roofs have one ridge height, with a thin spire over the crossing.

| Stage | What stands |
|---|---|
| 1182 | choir and apse, closed by a plain wall |
| 1200 | transept with short arms, eastern nave |
| 1220 | whole nave, west front up to the rose |
| 1245 | towers, great gallery, larger high windows, new flying arches, nave chapels, first spire, rood screen |
| 1270 | longer transept with the two great roses |
| 1330 | chapels round the choir, long thin choir flyers |
| 1708-1725 | rood screen gone, new choir floor, stalls and altar group |
| 1771 | middle door cut wider |
| 1793 | first spire gone, gallery of kings empty |
| 1850-1859 | sacristy; kings, door and statues restored; new spire, beasts, crest |
| 2019 | roofs and spire burnt, three holes in the vaults |
| 2024 | roofs and spire back, new altar and chairs |

## How the sizes were found
| Step | What | Result |
|---|---|---|
| Start | the measured plates of 1853: plans, sections, west and north sides | almost every size |
| Place and plan | plan laid on the OpenStreetMap outline, turned 24.7 degrees | bays agree within 0.4 m, flying arches within 0.7 m |
| Outside test | seven photos solved together, two held back (`solves/outside.json`) | held-back photos: median error 0.54 and 0.86 m, worst 2.0 m |
| Inside test | three photos together, one held back (`solves/inside.json`) | held-back photo: median 0.3 m, worst 1.4 m |

Heights count from the nave floor.

## Where they disagreed
| Question | Decision |
|---|---|
| Tower height: 69 m in the lists, 66 m (0.5 either way) in the photos | 67.3 m. The 69 m counts from the old square, which plate 2 draws about 2 m under the doors. Over the floor the long section gives 67.7 and plate 2 gives 67.1. My first reading had put 69 m on the door sills, so the whole west front was 2.5 % too high; it is corrected |
| Spire: 96 m in the lists, 93.5 m (0.7 either way) in the photos | 94 m, for the same reason |
| East end of the choir roof: 109.6 m on the section, 111.5 m (0.5 either way) in the photos | 111 m. Holding 109.3 makes the photos from the southeast fit worse, the held-back one too (median 1.09, not 0.86 m) |
| End of the first spire: 1786, 1793 or up to 1797 | 1793, with the kings |
| Sacristy roof: first drawn with gable ends from the plan alone | hipped, as the aerials of 1955 and the card of about 1855 show |
| Door of 1771: flat or arched | a wide pointed arch, seen on the daguerreotype of 1841 |
| Cross over the apse: the plate of 1853 has none | from 1650, on a print of that time and a photo of about 1855 |

## Cameras checked against the model
| Photo | Fit | Residual |
|---|---|---|
| loc_nave_1890, loc_nave | good | 1.9, 2.8 px |
| loc_baldus_apse, fl_apse_2013, fl_west_2025 | rough, close fit but the distance is loose | 2.3, 4.1, 4.3 px |
| loc_southwest, loc_south, loc_baldus_west, loc_color_1950 | rough | 5.5, 5.6, 5.6, 6.0 px |
| fl_southwest, aerial_1955_se, fl_nave_2025, loc_abside_1900 | rough | 6.9, 7.3, 7.6, 7.9 px |
| aerial_1955_sw, fl_nave_2012 | rough | 8.7, 9.8 px |

All fifteen were laid over the model with `bldg overlays` and looked at. Doors, gallery of kings, rose, windows, great gallery, belfry openings, stair caps, gables, pinnacles, spire, roof lines, flying arches and nave piers sit on the photos from about 1860 to 2025. Still off:
- fl_apse_2013: the spire stands about 1 m to one side of the model's, because the real choir leans to the north.
- aerial_1955_sw: the far east end and the sacristy drift by a few meters; the camera is weak there. The other aerial agrees with both.
- The other photos and all drawings were compared by eye.

## What each group of sources showed
| Sources | Showed |
|---|---|
| mono_* and monographie_1853 | plan, heights, bays, vaults, fronts, plan of the sacristy |
| osm_outline | place, turn, outline, sizes of the sacristy |
| vld_*, projet_1843, fr_wikipedia, en_wikipedia, fr_fleche, universalis | what was built and changed when, the first design with four levels, both spires |
| columbia_descr, friends_layout | the order of the works, lists of sizes |
| silvestre_1650 | first spire, choir roof with its cross, thin flyers |
| dag_1841, dag_1842 | front before the restoration: no kings, no beasts, the door of 1771, no spire |
| quinet_1855, bisson_west | the years of the works, sacristy done, no spire, bare ridge |
| loc_* | all sides and the nave from about 1860 to 1960 |
| aerial_1944, aerial_1955_sw, aerial_1955_se | roofs, dormers, terraces, sacristy |
| fl_* | front, apse, side, nave, choir and altar from 2012 to 2025 |
| fire_aerial_2019, fl_crane_2020, fl_scaffold_2023, fl_apse_2023, en_fire | the fire, the holes, the rebuilding |
| ffb_forest, culture_steps, wallpaper_bardet | roof frame, reopening, new altar and chairs |
| culture_jube | years of the rood screen |

## Coverage: angles and rooms against years
| | 1182-1244 | 1245-1329 | 1330-1792 | 1793-1849 | 1850-1858 | 1859-2018 | 2019-2023 | 2024-today |
|---|---|---|---|---|---|---|---|---|
| West front | text | text | none | daguerreotypes | drawing, photo | photos | far photo | photos |
| South side | text | text | print, far | none | drawing | photos, aerials | photo | none |
| North side | text | text | none | drawing | drawing | photos | film | none |
| Apse | text | text | print, far | none | drawings, card | photos, aerial | photo | none |
| Roofs and spire | text | text, drawing | print, far | text | card | photos, aerials | film | photos, far |
| Nave | text | none | none | none | drawings | photos | text | photos |
| Choir | text | none | text | none | drawings | photos, far | none | photos |
| Aisles, transept | text | none | none | none | drawings | photo of the door | film | photos |
| Sacristy | - | - | - | - | plan, card | aerials | none | none |

"None" means nothing was opened that shows it at that time. The model then shows the state known before or after, or a reasoned guess with its level. Not found after two searches each: the inside before 1800, and the west front before 1841. The view of about 1450 by Jean Fouquet and the Inrap paper on the rood screen exist but refused automated visits.

## Still uncertain
- Everything before 1245 rests on Viollet-le-Duc's account and on the bays he restored: first windows, first flying arches, short transept ends, closing walls.
- The look and height of the rood screen are a guess.
- The first spire's start (1245 here, perhaps later) and its shape, known from one drawing of 1853.
- The exact edges of the holes of 2019; the one in the nave may belong one bay further west.
- The choir leans up to a meter to the north and may be about 1 m longer at the top of the apse; drawn straight.
- Heights of the sacristy, judged from two aerials.
- Statues, reliefs and glass are plain stand-ins; none copies a real figure or window.
- The inside keeps one stone tone in all years, the scaffolding of 2019 to 2024 is left out, and the square is level with the floor in all years. The file limit is the reason for the first.

## Code added
`src/bldg/blender/custom/paris_notre_dame.py`: the building's own generators (bays, vaults, piers, flying arches, roses, portals, spires, lead roofs, statues, furniture).
