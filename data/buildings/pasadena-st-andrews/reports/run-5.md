# Run 5: rebuilt from scratch

- Date: 2026-12-21. Every part and claim of runs 1 to 4 was dropped and drawn again; those reports describe the old model.
- 70 sources (65 load, 3 refuse scripts, 2 need a browser), 113 claims (69 documented, 4 bracketed, 38 inferred, 2 guessed), 160 parts.

## How the sizes were found
| Step | What | Result |
|---|---|---|
| Outside (`solves/outside.json`) | four 2024 photos together, with the 2016 laser scan | all four cameras 2.8 to 5.3 px. Held back: `fl_front_2005` 0.30 m median (worst 0.62), `fl_chestnut_2007` 0.23 m (worst 1.06) |
| Inside (`solves/inside.json`) | two 2024 photos together | 3.2 and 3.3 px. Held back: `fl_nave_2019` 0.28 m median (worst 1.01) |
| Place on the map | footprint over the county outline | median 0.25 m, 9 in 10 within 0.8 m |

## Cameras checked against the model
| Photo | Fit | Residual |
|---|---|---|
| travel_guide, socal_nave_2024, socal_sw_2024, socal_se_2024 | good | 2.3, 3.2, 3.7, 4.9 px |
| fl_sw_2007, fl_chestnut_2007, fl_rear_2009, fl_front_2005, fl_nw_2017, fl_rear_2017 | rough | 4.6 to 7.6 px |
| socal_street_sw_2024 | rough | 12.3 px; the picture is stretched sideways by about 15% |
| dianablog_nave_2015, perez_chapel_altar, commons_front_2008 | rough | 12.7 to 15.3 px; eye height had to be given |
| socal_ne_2024 | failed alone, good in the solve | 18.8 px; stretched about 21% |
| fl_nave_2019 | failed alone, used as the held-back test | taken from the loft doorway, which hides some of the points |
| hall_vaults_2025 | failed | the hall's proportions are inferred, so this view does not test them |

`bldg overlays` was run on the 14 that fit and every sheet looked at. Masses, roofs, tower stages, windows, columns and altars sit on the photos.

## What each group of sources showed
| Sources | Showed |
|---|---|
| lidar_2016, la_county, osm | roof heights, tower, yard walls; the street rises to the north |
| socal_*_2024 | the whole outside from above, the nave and the altar |
| fl_2005 to fl_2023 | the back, the flue, the uncovered hall, the floor |
| maitai_*_2016, parish_gallery, pv_chapel_2008 | each chapel and altar, the aisle stonework, the loft, the baptistery |
| katney_1928, post_1927 | the building site; the architect's drawing |
| air_1938 to air_2025 | the outline has not changed; garden until about 2010, then piazza |
| outlook_2024, pdh_1995, tasca, parish_restoration | dated repairs: loft lamps, tower strengthening, hall paintings |

## Coverage: angles and rooms against years
| | 1927-30 | 1938-76 | 1990-98 | 2005-10 | 2011-26 |
|---|---|---|---|---|---|
| Front | drawing | - | photo | photos | photos |
| South side | - | air | photos | photos | photos |
| North side | - | air | - | air | photos |
| Back | - | air | - | photos | photos |
| Nave and altar | - | - | - | photos | photos |
| Entrance hall | - | - | - | photo | photos |
| Side chapels | - | - | - | one | photos |
| North-west wing inside | - | - | - | - | - |

## Where sources disagreed
- **Tower height.** 150 ft (1927), 140 ft (later pages), about 157 ft to the roof tip in the laser scan. The scan is used.
- **Altar canopy.** 40 ft in a visitor report, about 37 ft in the solved photos. The photos are used.
- **Clock faces.** They look white in some photos and almost black in others. Close crops show gray-green glass with dark numerals, pale in sun and dark in shade; one clock is drawn for all years.
- **Hall paintings.** Covered by wallpaper (artist's site) or wood paneling (parish). Drawn as plain walls from 1978 to 2010.
- **Stretched photos.** Two of the 2024 street photos had their verticals corrected and are wider than real. They were used with their own stretch, not to set widths.
- **Old model.** It stood on level ground, gave all five chapels the same altar and lacked the low rooms, arched porch and stone gate posts at the south-west. The photos and the scan show otherwise.

## Changes over time in the model
1927 foundations; 1928 church; 1930 apse painting; 1935 Stations; 1971 loft lamps lost; 1978 hall paintings covered, rail gone, tabernacle to the St. Joseph altar; 2010 hall uncovered; about 2011 garden to piazza; about 2020 tabernacle back, flue cap; 2024 loft lamps back.

## Still uncertain
- No floor plan was found, so the rooms behind the apse, the baptistery's place and the hall's proportions are inferred.
- The inside of the north-west wing is a guess: the maintainer says it is a chapel, and no photo was found.
- No picture of the inside before 1980 was found. The rail and the plain band before 1935 follow the custom of the time.
- Paintings are simple figures, not copies. Colors were read by eye.
- The model is 20 MB, over the 10 MB aim, so it opens slowly on a phone. The tower, columns and chandeliers are heaviest.

## Checks
`validate` 0 errors, 0 warnings; `build` no overlapping faces, closed to the sky; unit tests pass; other years looked at: 1927, 1928, 1930, 1950, 2024.
The link checker now calls a firewall's empty HTTP 202 answer "blocked" instead of "dead" (`src/bldg/links.py`, with a test).
