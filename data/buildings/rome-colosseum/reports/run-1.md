# Run 1: Colosseum, Rome

- Date: 2026-12-22. 55 sources (54 load for the link checker; the Esri picture needs a browser), 92 claims (19 documented, 59 inferred, 14 guessed), 90 parts, years 80 to today.
- `bldg validate`: no errors or warnings. No overlapping faces. The closed-roof check passes; the building is recorded as open to the sky at all times. Model file 9.70 MB. Unit tests pass (84, 1 skipped).
- Not done: a `bldg solve` of several photos together (a measured plan and section gave the sizes; ten photos fitted one by one tested them); the test of changing one claim and checking which parts change.

## The building in words
An oval of 188 by 156 m round an arena of 81 by 49 m. Eighty bays run round it. From outside in: a wall of three arcaded storeys and a closed top storey (ring 1), a vaulted corridor, ring 2, a second corridor, ring 3, radial walls that carried the seats, two more rings round a third corridor, a last set of radial walls, a narrow corridor and the podium. Below the arena lie long parallel walls with lift shafts.

Since the Middle Ages the two outer rings stand on the north side only. There the outer wall keeps its full height from bay 4 to bay 36. On the south one looks at ring 3: two storeys of plain arches, then a brick wall with square windows.

Bays are counted from the east entrance (0) through north (20), west (40) and south (60). The carved gate numbers run the same way: XXIII is bay 4, LIV is bay 36.

| Stage | What stands |
|---|---|
| 80 | three arcaded storeys, seats, a timber arena without cellars |
| 90 | top storey, colonnade, wooden seats, awning, walls below the arena |
| 217-240 | after the fire: no wooden top, no arena floor |
| 240-523 | repaired |
| 523-850 | after the last shows: cellars filled with earth, top colonnade gone |
| 850 | marble seats gone (year is a guess) |
| 1100-1312 | Frangipane, then Annibaldi: eastern arches walled up (shape is a guess) |
| 1349 | rings 1 and 2 fallen on the south |
| 1517-1827 | chapel beside the east entrance |
| 1749-1874 | fourteen shrines round the arena, cross in the middle from 1750 |
| 1807, 1826 | Stern's brick prop in the east, Valadier's stepped brick end in the west |
| 1845, 1852 | brick stretch of ring 3 on the south; seats at the top of the north side |
| 1874, 1938 | east half, then all of the cellars dug out |
| 2000, 2016 | platform over the east end; outer wall washed, one shrine rebuilt |
| 2026 | steps and travertine paving back on the south side |

A full new arena floor was announced in 2021. No picture or notice up to December 2026 shows it, so it is not drawn.

## How the sizes were found
| Step | What | Result |
|---|---|---|
| Plan | plan of the four levels, scaled to 188 by 156 m | rings as parallel curves, 80 even bays of 6.76 m |
| Check of the plan | OpenStreetMap parts | rings 3 and 4 within 0.25 and 0.47 m |
| Heights | measured section | floors 0, 12.75, 24.3 m; wall top 49.1 m |
| Place | the same map, with the lean of its aerial picture taken out | center good to about 3 m, short axis 19.6 degrees |
| Test | ten photos fitted with a camera | below |

## Where they disagreed
| Question | Decision |
|---|---|
| Last arches in the west: photos alone fit with any bay number, and a first fit gave one bay too few | bay 39 on the ground, 38 and 37 above. Counted from the west entrance on the photo from above; the attic windows, large in every second bay, agree |
| Top of the brick wall of ring 3: 31 m on the section, 29.2 to 30.1 m on four fitted photos | 31 m when whole, 29.7 m as a ruin |
| Stern's walled arches: first read as bays 2 and 3 | bays 4 and 5, from the drone photo of the east end and its position data |
| Date of the south collapse: stages after 500, 847, 1231 and 1349 | drawn as one loss in 1349 |
| Chapel: first taken as gone in 1874 | 1517 to about 1827, then moved inside a corridor (page of the park) |
| Digging of 1874: "about half" | the east half and a curved trench on the north, as photos of the 1870s show |

## Cameras checked against the model
All are labeled rough: a round building seen from one side leaves the distance to the camera loose. The pictures still sit closely on the model.

| Photo | Residual | What it tested |
|---|---|---|
| drone_north_2021 | 1.3 px | 36 arches of the outer wall, attic top |
| drone_east_2021 | 1.7 px | east end, Stern's prop |
| drone_south | 2.2 px | south wall, dips in its top |
| outside_2026_01 | 3.0 px | west part of the outer wall |
| alinari_5819 | 3.2 px | west end, ring 2, ring 3 |
| drone_above_2021 | 3.4 px | bay count from the west entrance, terrace |
| alinari_5817 | 4.2 px | brick stretch of 1845 (bays 53 to 59) |
| drone_north2_2021 | 4.8 px | attic on both ends |
| outside_2026_18 | 5.3 px | west end from the ground |
| jones_1846 | 7.6 px | west end in 1846 (paper negative) |
| inside_2026_54, inside_2026_58 | 3.5 and 3.9 px, refused by the tool | windows of the attic and of ring 3; the eye falls inside a radial wall of the model |

Not fitted: drone_west_2021, swissair_1953 and the close views, which were compared by eye only; the paintings and prints, which bend the perspective.

## Coverage
Number of sources that show or describe each part, by era.

| Part | whole building (plans, texts) | 1500-1800 | 1800-1870 | 1870-1960 | 2000-2026 |
|---|---|---|---|---|---|
| North, outer wall | 5 | 0 | 0 | 2 | 6 |
| East end | 1 | 2 | 1 | 1 | 6 |
| South | 2 | 2 | 0 | 2 | 8 |
| West end | 1 | 2 | 1 | 2 | 5 |
| Seats and inside | 4 | 1 | 2 | 5 | 8 |
| Arena | 2 | 2 | 2 | 5 | 5 |
| Below the arena | 2 | 0 | 0 | 4 | 5 |
| Corridors | 3 | 0 | 0 | 0 | 1 |

Empty or thin: the cellars before 1874; corridors before 2000; every view before 1500 is a text or a later reconstruction.

## What is still uncertain
- When exactly did the south side of the outer rings fall? The model uses the earthquake of 1349, the date most writers give; no witness describes the fall.
- How did the top look? The colonnade, the wooden seats and the ropes of the awning are worked out from the section drawings and loose fragments; nothing of them stands.
- What did the arena look like in the opening year? The model shows a timber floor without the built cellars, which are usually given to Domitian.
- Shape of the Frangipane fort (about 1100 to 1312): only its place in the eastern arches is known. The walled-up arches are a guess.
- The new arena floor announced in 2021 was not found on any photo or notice up to 2026 and is not drawn. Check again later.
- The bronze shields and the statues in the arches are plain stand-ins. Coins show them, but no piece in place.
- Two inside photos of 2026 fit within 4 px, but the tool refuses their cameras because the eye falls inside a radial wall of the model near bays 45 and 61. The walkway there may be wider than drawn.
- Which brick repairs inside belong to which year between 1845 and 1938 is only partly known.
- The aerial from the south (drone_south) has no exact date, so its overlay shows the model of 2026 with the new paving, which the photo does not have.
- The dips in the top of the outer wall are drawn as whole bays, up to 0.3 bay off the reading.
- Bays 4, 5 and 7 of the top storey have blocked windows; the year 1807 for that is a guess.
- Rounded, broken wall tops are drawn as straight blocks to keep the file light.
