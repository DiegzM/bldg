# Run 1: Independence Hall, Philadelphia

- Date: 2026-12-22. Blender 5.2.0. 64 sources, 93 claims (64 documented, 5 bracketed, 21 inferred, 3 guessed), 395 parts, years 1735 to today. Model file 9.87 MB.
- `bldg validate`: no errors or warnings. `check --overlaps` and `check --closed`: nothing found.
- Commands: `bldg validate`, `bldg build --timeline`, `bldg solve`, `bldg fit-camera`, `bldg overlays`, `bldg shots`, `bldg check-links`, each with `--building philadelphia-independence-hall`.

## The building in words
A brick house of two tall floors, 32.58 m wide and 13.56 m deep, nine bays on Chestnut Street, with marble belts and panels and soapstone corners. Steep roof slopes rise to a balustrade round a nearly flat deck; four chimneys joined by arches stand at each end. A brick stair tower stands against the middle of the south side and carries the steeple. Open arcades join a low wing on each side.

Years when it changes:

| Years | State |
|---|---|
| 1735-50 | main block with a cupola on the roof; first wings with stairs in the arcades from 1736 |
| 1750-53 | tower and first steeple; clock dials in both gables, the west one over a stone case |
| 1754 | small turret for the clock bell in front of the tower |
| 1781 | first steeple down, low hip roof and thin spire on the brick tower |
| 1812-13 | first wings down, Mills office rows built against the main block |
| 1828 | Strickland's steeple with four dials; gable clocks and turret gone |
| 1831 | Haviland's Assembly Room with a flat ceiling (plain plaster from 1816) |
| 1896-98 | Mills rows down, arcades and wings rebuilt, dummy clock case on the west wall |
| 1964-68 | Assembly Room and court room restored |
| 1973 | west wall clock rebuilt |

## How the sizes were found
Written sizes on the Historic American Buildings Survey sheets (plans 9 to 15, elevations 16 to 21, section 22, Assembly Room 29 and 30) give almost everything standing today. Scale checks: the section's written height for the tip, 51.39 m, equals the 168 feet 7 1/4 inches given by the Park Service, and the plan laid on the OpenStreetMap outline pins the place (39.9488625, -75.1502253, turned 9.1 degrees, within about 1 m).

What is gone was sized against the standing walls: the Mills rows from the 1847 and 1896 photos (`solves/outside.json`), the first steeple from the view of 1778, the cupola from the drawing of 1732.

## Cameras checked against the model
| Photo | Fit | Residual |
|---|---|---|
| stereo_1896, highsmith_2013_tower, highsmith_2013_north | good | 1.4, 2.9, 3.2 px |
| habs_photo_west, detroit_1900, habs_photo_fifth, habs_photo_east_wing_ne | good | 3.4, 3.6, 4.0, 5.0 px |
| highsmith_2013_mall, habs_photo_aerial, stereo_1901 | rough | 0.9, 2.2, 3.0 px |
| highsmith_steeple, daguerreotype_1847, highsmith_north | rough | 3.3, 3.4, 5.2 px |
| habs_photo_east_wing_n | rough | 6.6 px: straight on, so the distance is loose |
| highsmith_2013_south | rough | 12.8 px: editing squeezed the picture upright to about 91%; with that allowed for, 4.4 px in a separate test outside `bldg` |

All 15 were laid over the model and looked at. Walls, roof, tower and steeple stages sit within about 2 to 4 pixels in 1847, 1896, 1900, the 1930s, 1959 and today. One mismatch is left: in habs_photo_east_wing_n the model's roof ridge stands about 20 pixels too high; the same roof fits in the 1900 and the other 1959 photo, so the loose distance of that camera is the likely cause. The other pictures and all drawings were compared by eye.

## What each group of sources showed
| Sources | Showed |
|---|---|
| habs_09 to habs_30 | sizes of the outside, plans, tower levels, Assembly Room walls |
| habs_01, nps_*, sah_archipedia, stretch_wiki, ushistory_birch22 | dates of the changes |
| map_1752, columbian_1787, birch_front_1800, birch_back_1800 | first steeple, first wings, west clock, low tower roof, bell turret |
| litho_1849, daguerreotype_1847, litho_1876, stereo_1896 | Mills rows; dark dials and three roof lanterns in 1847; domed skylights later |
| interior_1856, assembly_1905 | Haviland's Assembly Room |
| detroit_*, photochrom_1900, stereo_1890_rear, stereo_1901, harpers_1897, banquet_1904 | the restoration of 1896-98, garden front, roof from above, Long Gallery |
| habs_photo_* (1930s to 1980s) | gable ends, east wing chimneys, west clock, court room, hall, stair hall, aerial view |
| highsmith_* | north, south and tower in color today |

## Where they disagreed
| Question | Decision |
|---|---|
| West clock: 1971 (survey) or 1973 (clock article) | 1973, when the clock itself went up |
| Assembly Room: finished 1964 or summer 1965 | plaster and paneling 1964, furniture 1965 |
| First steeple: pointed cap (map of 1752) or small dome (view of 1778) | the dome; the map was drawn before it was finished |
| Skylight drums on the Mills rows: in the 1876 print and 1896 photo, not in 1847 | added between; drawn from 1860 |
| Two photos of 1959 captioned "west wing" | the east wing: a sign on its door says so, and the arcade lies to the west |
| East wing chimney: a small one in 1900, a big double one in 1959, none on the plan of 1986 | small 1898-1930, big 1930-75 |
| West ground floor windows: first read at Y 8.47 and 4.03 | 8.58 and 4.94 (sheet 19); the west photo's misfit fell from 6.8 to 3.4 px |
| Tower dials 1828-76 | dark, as in 1847; lighter after |
| A 1930s photo without a clock case on the gable | it shows the east end (street sign), so the dummy case of 1898 stands |

## Coverage: angles and rooms against years
Number of pictures and drawings used that show it (the survey sheets of 1985-90 count under today); "text" means words only; "-" means it did not exist.

| | 1735-50 | 1753-81 | 1781-1828 | 1828-96 | 1898-1973 | 1973-today |
|---|---|---|---|---|---|---|
| North front | 1 | 2 | 1 | 3 | 1 | 4 |
| South front | none | none | 1 | 1 | 3 | 2 |
| East end | none | none | none | 2 | 3 | 1 |
| West end | none | 1 | 1 | 1 | none | 2 |
| Roof | 1 | 1 | 1 | 2 | 1 | 3 |
| Tower and steeple | - | 2 | 1 | 2 | 4 | 13 |
| Wings or Mills rows | none | 1 | 1 | 4 | 5 | 6 |
| Assembly Room | text | text | text | 1 | 2 | 4 |
| Hall and stair | text | none | none | none | 2 | 2 |
| Court room | none | none | text | text | none | 2 |
| Second floor | none | none | none | none | 1 | 1 |

## Links
`bldg check-links`: 20 load, 42 blocked, 2 suspect. The blocked ones are mostly the Library of Congress, which refuses automated checks; those items were opened another way (its image server, its data service or by hand). The 2 suspect (nps_restoring, nps_change) timed out; both pages were read earlier.

## Still uncertain
- The south side before the tower (1735-50): no view found, so a door and a stair window are a guess.
- The cupola and the first steeple each rest on one drawing for their sizes.
- Years of the roof lanterns, skylight drums and east wing chimneys are middles of a range.
- The back of the Mills rows is a guess; their lengths are good to about a meter.
- The Assembly Room from 1816 to 1831 is plain plaster from texts only.
- Colors are read from photos, some faded; the west clock's are matched by eye.
- The second floor and garret are measured in the survey but not modeled inside.
- The Park Service's structure reports could not be opened (server error twice). They would settle most of this.

## Tools
No shared code was added. `bldg overlays` keeps a downloaded photo under the last part of its link, so two links ending in `default.jpg` get mixed up; worked around with a different link for stereo_1901.
