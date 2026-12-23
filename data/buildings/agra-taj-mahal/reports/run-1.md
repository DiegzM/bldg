# Run 1: Taj Mahal, Agra

- Date: 2026-12-22. 49 sources (all load), 62 claims (41 inferred, 16 documented, 3 guessed, 2 bracketed), 320 parts, 1632 to today. Model file 9.86 MB.
- `bldg validate`: no errors or warnings. `bldg check --overlaps`, `--closed` and `--ground`: nothing found.
- Scope: the tomb, its plinth and four minarets in full, with the hall, screen, both cenotaphs and lamp; the terrace, river wall, mosque and guest house as good lighter models; the great gate, garden walls, pavilions, tank and channels as simple masses. Left out: forecourt, bazaars, visitor buildings, trees and planting. Script and flowers are plain bands; no word of the text is imitated.

## How the sizes were found
| Step | What | Result |
|---|---|---|
| Start | Hodgson's measures of 1825 in feet; the metric survey by Barraud (Koch 2006), read from a table on Wikipedia, not from the book | tomb 56.9 m square, plinth 95.3 m square and 5.65 high, tip 67.97 above the plinth |
| Outside (`solves/outside.json`) | photos of the 1860s, 2018 and 2019 together | parapets, spires, kiosks, arches and galleries, to about 0.1 to 0.2 m |
| Test | one photo held back, `se_side_2018` | median 0.39 m, worst 1.01 m, after four of its readings were taken out: three wall feet hidden behind the plinth rail and one misread spire (with them: 0.53 and 4.38 m) |
| Inside | V&A plan and section of about 1816 to 1824 with their scale in feet | agree with the solve to about 2 % |
| Main dome | outline from `bourne_1080` and `front_long_lens` | agree within 0.15 m |
| Mosque and guest house (`solves/mosque.json`) | photos of 1976 and 2019, scaled to the table | portal 23.8 m, middle dome tip 42.5 m |
| Great gate (`solves/gate.json`) | two photos of 2014 | flanks 16.15, portal 20.3, spires 27.2 m |

Heights are above the terrace paving. The hall floor is at 6.45.

## Cameras checked against the model
| Photo | Fit | Residual | Remark |
|---|---|---|---|
| front_long_lens | good | 2.8 px | used for sizes |
| from_mosque | good | 3.9 px | used for sizes; eye fixed 1.6 m above the mosque floor (left free it sank into the floor, at 3.3 px) |
| bourne_1080 | good | 3.6 px | used for sizes; taken from the terrace tower beside the guest house, whose rail shows in photo and model |
| back_2017 | good | 4.9 px | |
| north_2016 | good | 5.0 px | the river front, long lens |
| mosque_1976 | good | 5.5 px | used for the mosque |
| gate_ne_2014 | good | 6.0 px | used for the gate |
| gate_south_2014 | rough | 4.2 px | distance and lens trade off |
| guesthouse_north_2016 | rough | 6.9 px | lens fixed so the camera falls at the place the photo page gives |
| guesthouse_2019 | rough | 7.5 px | used for the mosque |
| beato_river_1865 | rough | 7.7 px | |
| from_river_lacma | rough | 8.1 px | fitted before the terrace tower was drawn; the eye falls about 2 m inside that tower's wall, so the place is loose and a new fit on the final model is refused |
| se_side_2018 | rough | 10.0 px | held back from the sizes |

All 13 were laid over the model with `bldg overlays` and looked at (the last build changed only the paving color after most of them). On the final model `from_river_lacma` shows nothing but a wall, because its eye falls inside the terrace tower; it was compared on an earlier build. In the other 12 the tomb, minarets, gate and mosque sit on the photos within about the residuals above.

What the overlays still show wrong:
- `guesthouse_north_2016`: the model's main dome stands about 0.7 m higher than in the photo, and the river tower's dome is a little fuller; the 1976 and 2019 photos ask for the drawn height.
- The plinth's panels are simpler than the real ones (one arch per bay; the upper panel is only a line).
- Block joints on the marble dome are hardly visible in the viewer; in photos they are strong.
- `mosque_1976`: the terrace tank lies slightly off.
- `se_side_2018`: the minaret's tip is 19 px off in this photo alone, probably its lens.

## Coverage: what was seen
| View | 1632-1643 | 1810s-1870s | 1900-1950 | 1970-2026 |
|---|---|---|---|---|
| South front | text only | beato_fountains, photo_1874 | garden_19c | front_long_lens |
| East and corners | - | bourne_1080, from_river_lacma | - | se_side_2018, se45_2018, back_2017 |
| West | - | - | - | from_mosque |
| North, river | - | beato_river_1865 | - | north_2016, north_2013 |
| Dome from near | - | - | scaffold_1943 | spandrel_2015 (portal) |
| Hall, screen, graves | text only | screen_bourne, va_section, va_plan | - | hall_arches, cenotaphs_photo |
| Crypt | - | va_section | - | - |
| Mosque, guest house | - | in the river view | - | mosque_1976, mosque_2018, guesthouse_2019, guesthouse_north_2016 |
| Great gate | - | gate_1860s | - | gate_south_2014, gate_ne_2014, gate_channel_2013 |
| Walls, pavilions | - | - | - | naubat_2014 |
| From above | - | - | air_1940, scaffold_air_1943 | esri_aerial |

Empty and searched: the building site before 1643, the first small grave building and the gold rail (no picture exists); the hall in color from 1900 on beyond a few visitors' photos (photography is not allowed there).

## Where they disagreed
| Question | Decision |
|---|---|
| Mosque height: the table gives 20.3 m; first read as the portal | it fits the side walls; the portal is higher (25 and 29 gaz in the same table) |
| `back_2017` ("back view") and `from_river_lacma` ("From the River") | both fitted cameras stand in the east court, south-east of the tomb; captions set aside |
| Dome shoulder: read point by point it came out about half a meter too full | a camera looking up sees past the curve; the inner edge of all sight lines is used |
| Bands on the drum: first 1.5 to 2.5 m too high | placed again on the near face of the drum, not on its axis |
| Corner towers of the terrace: 22.6 m (section), 21.2 (1976), 22.1 (2016) | 21.2 |
| Mosque's corner kiosks and main dome: 1976 and 2019 against 2016, up to 0.8 m | in between |
| Purpose of the 1942 scaffold: against air attack (Wikipedia) or repairs (AP) | drawn 1942 to 1945; told as protection; the end year was not found |
| Year of the present finial: "early 19th century"; often 1810 | 1810 used; the V&A drawing already shows a gold finial with crescent |
| OpenStreetMap: tomb and terrace drawn 5 to 8 m west of its own garden | not used for the pin |
| End of work: 1643, 1648 or 1653 | the main buildings from 1643, when court writers describe them; the gate's inscription ended in 1648 |

Whole years show the scaffold of 1942 to 1945 only. Those of 1965, 1971, 2015 to 2017 and 2025 are told in the history. From 1632 to 1643 only the terrace and a stand-in for the small first grave are shown; the tomb was rising then, but no source says how far it was in which year.

Legends not repeated as facts: a black twin across the river, maimed workers, minarets leaning on purpose by a measured amount. The minarets are drawn upright.

## Place, height and ground
- Pin from ground-level edges on two Esri aerials of different years, which agree within 2.5 m; accuracy 4 m. Bearing 0, perhaps 1 degree off.
- Terrace 161 m above the sea, give or take 2.5: the garden reads 160 to 163 m in the Copernicus model and lies 1.0 to 1.3 lower; in July 2023 the river stood at 152 m on the gauge with water at the wall, whose foot is 8.7 m down. A second model (SRTM) reads 164 to 169 m among the trees. No benchmark was found.
- Garden, terrace and river bank are `ground` records; before 1632 a guessed bank falls to the river.

## Code
`src/bldg/blender/custom/agra_taj_mahal.py` (the building's own generators). Nothing shared was changed.

## Still uncertain
- Koch and Barraud's own drawings, the best survey, were not opened.
- Height above the sea (2.5 m) and place (4 m).
- Sizes of the garden walls and mid-wall pavilions (one photo scaled by the map, about a meter).
- Heights of the screen, cenotaphs and lamp: from interior photos without a fitted camera.
- The crypt: from the section only, plain.
- Which year the 1942 scaffold came down, and the exact year of the finial.
