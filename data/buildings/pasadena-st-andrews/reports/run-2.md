# Run 2: St. Andrew Catholic Church (more evidence, the site, the interior)

- Date: 2026-12-16
- Blender: 5.2.0 LTS
- Commands: `bldg validate`, `bldg check-links`, `bldg build --timeline`, all with `--building pasadena-st-andrews`; then `bldg build --timeline --building brenham-411-alamo` for the regression.
- Pictures of the model for the photo match were taken in the viewer, with the camera put at each source's `view` (lat, lon, heading), eye height 1.7 m.

## Phase 1: evidence
- 15 new sources, 36 in all. 20 of them carry a `view`. Two photos have none: `calisphere_old` shows the previous church on another site, and `barrymore_1930` is a group portrait with no background to place it.
- New: aerial photos of 1938, 1944, 1956, 1960, 1976, 2010 and 2025; the 1983 National Register form; the city inventory with a 1998 survey photo and four photos of 2017; an undated postcard; three Commons photos of 2008 and 2014. The parish page on the piazza turned out to hold a plan drawing and a photo.
- A dated image now exists for every decade from the 1930s on, except the 1980s, where the only source is the 1983 written description. For 1928 to 1937 there is the 1930 christening photo and the postcard, which is not dated.
- No original plans, no Sanborn sheet after 1903 and no ground photo between 1930 and 1989 were found online. All are logged in `searched`.

## Phase 2: outside and site
New parts: the piazza (paving, two fountains, six olive trees in a raised bed, cypress hedge, benches, street wall, two palms, service block), the garden that was there before it (1938 to 2011), the walled yard at the south-west corner, the front steps, the door of the north entry and one window of the north-west wing. One new generator, `garden`.

### Photo match
| Photo | Camera (`view`) | Year shown | Agrees | Differs | Label |
|---|---|---|---|---|---|
| `calisphere_1990`, from the south-east | 34.15033, -118.14882, heading 310 | 1990 | tower stages and cornices, clocks to south and east, south porch with three arches, chapels with lanterns, pediment, porch canopy | the photo's clock faces are white, the model's dark | source conflict, in `open_questions` |
| | | | | 5 steps at the south porch, the model has 2 | data gap: the street slope is left out |
| | | | | plaque and letter slot at the tower foot, street lamps | left out on purpose (small objects) |
| `parish_piazza`, piazza looking west | 34.15088, -118.14907, heading 265 | 2016 | brick paving, pale walk and cypress row on the right, olive row and benches on the left, fountain in front, service block and wing with its window at the far end, tall palm | trees are plain solids; the real cypresses are thinner and closer together | generation error, accepted: the tree shapes are simple on purpose |
| | | | | scroll brackets on the nave wall, wall lamps, shrubs along the north entry | data gap for the brackets (one photo, no size); the rest left out |
| | | | | the real basin is pink plaster with a stone rim; the model's is all stone | data gap: no daylight photo to take a color from |
| `chrid_2017` photo 4, from the south-west | about 34.15039, -118.14984, heading 55 | 2017 | apse and low roofs around it, yard wall with gate piers and urns, palm and tall tree, chapels, tower | the real wall has a second opening with a grille and steps forward in front of the low room | data gap: only one photo of the wall |
| | | | | downpipes on the nave wall | left out |
| `chrid_2017` photo 3, from the north-east | about 34.15105, -118.14882, heading 215 | 2017 | north-east block with tall arched windows, palm at the corner, low street wall with finials | the real wall ends in a taller pier with an urn and has iron railings | generation error, small, open |
| `air_1944` and `air_2025`, from above | 34.15071, -118.14933 | 1944, 2025 | outline of every roof; row of six round trees, hedge row and paving in 2025 | the 1944 garden trees are filler, placed from the 2010 picture | data gap, labeled `guessed` |

### Other findings
| What | Label | Done |
|---|---|---|
| The piazza was a guessed strip 7 m deep, north of where it is | data gap, now closed | remade from the plan drawing and the 2025 aerial; `inferred`, good to about 1.5 m |
| The plan drawing has no scale and does not fit the laser-scan outline everywhere | data gap | fitted between the wing and the street wall; said so in the claim |
| The north-west wing was dated 1928-2016 | data gap, narrowed | on the 1938 aerial, so 1928-1938 |
| A square pale panel behind each clock, tried in the `tower` generator | generation error | taken out again: it read too strong next to the photos |
| First tree shapes were cones and funnels | generation error | `garden` now draws round crowns, spindles for cypresses and a flat ball on a trunk for palms |

## Phase 3: interior
Date 2026-12-16, Blender 5.2.0 LTS, `bldg build --timeline --building pasadena-st-andrews`.

No new interior sources turned up in phase 1, so this phase uses the interior photos already cited (`socal_2024`, `maitai_2016`). No new generator: all five parts use `apse` or `fittings`.

Added (5 parts, 15 claims):
- `apse-dado`: red-brown marble band round the lower apse wall, color sampled.
- `sanctuary-screens`: low marble wall with a flat gilded panel on each side of the sanctuary.
- `ambo`: white marble pulpit at the south-east corner of the platform.
- `chapel-altars`: altar table and a flat painted panel in each of the five chapels. One chapel is photographed; the other four are filler, so the part is `guessed`.
- `confessionals`: three dark wooden doors on the north aisle wall.

Photo match (viewer screenshots from inside, year 2026, against the 2016 and 2024 photos):

| What differs | Label | Done |
|---|---|---|
| Lower apse was plain yellow; photos show a darker marble band | data gap | added `apse-dado` |
| Sanctuary sides were open; photos show screens | data gap | added `sanctuary-screens`; the openwork pattern is left out |
| No pulpit, chapel altars or confessionals | data gap | added |
| Chapel panel flickered against the wall facing | generation error | panel moved 3 cm off the wall |
| Confessional door frames are white; the photo shows them in the same stone as the wall | generation error | left |
| Which aisle holds the confessionals is read from one photo | data gap | `inferred`, with a note that it may be the south aisle |
| Chapel paintings are one flat tone; apse mosaic, stations and murals have no scenes | data gap | by rule: no figurative scenes |
| Sanctuary floor is grey; photos show dark green and black marble | data gap | left, no single tone can be sampled |
| No altar rail, statues, font, or sconces | data gap | left |

Checks: validate 0 errors (1 known warning, `vestibule-covered`). 102 nodes, 0 build warnings. `timeline.glb` 4,221,052 bytes (limit 8 MB). Of the 84 parts that existed before this run only `piazza` changed its `shape_hash`; none are gone; 18 are new. Brenham: 53 parts, 0 changed hashes. Unit tests OK.
