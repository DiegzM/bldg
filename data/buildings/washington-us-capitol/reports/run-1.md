# Run 1: United States Capitol, Washington DC

- Date: 2026-12-22. 59 sources, 81 claims (43 documented, 1 bracketed, 36 inferred, 1 guessed), 593 parts, years 1800 to today. Model file 9.75 MB.
- `bldg validate`: no errors or warnings. `check --overlaps` and `check --closed`: nothing found (build 4).
- Recorded only from published historical and architectural sources. **Security arrangements and tunnels are left out on purpose**, and nothing about them was looked for.

## The building in words
A long building on the brow of a hill, facing east onto a level plaza and west over the falling ground. In the middle is the Rotunda, 29.26 m across, under the dome. The two old sandstone wings (Senate north, House south) stand beside it; joining corridors lead to the two marble extensions, 43.5 by 72.8 m each. The old dome was copper on wood; today's is cast iron, painted, with the statue on top.

| Years | State |
|---|---|
| 1800-07 | north wing alone; the Oven, a temporary oval brick hall for the House, 1801-04 |
| 1807-14 | south wing in use 1807, finished 1811; rough board passage between the wings |
| 1814-19 | burned August 24, 1814; bare walls under temporary roofs, then rebuilt with low domes |
| 1818-26 | Bulfinch's center: west side 1822, copper dome 1824, east portico 1826 |
| 1855-57 | old dome taken down, tower and derrick in the Rotunda |
| 1857-59 | House extension in use 1857, Senate extension 1859; iron ring of columns 1857 |
| 1860-63 | drum, attic (1861), ribs (1862), shell and statue (December 2, 1863) |
| 1863-67 | porticoes of the extensions one by one |
| 1884-92 | marble terraces on the west, north and south |
| 1901 | steel and copper roofs over the old wings, their domes about 1.5 m lower |
| 1950 | low copper roofs without glass over both chambers |
| 1958-62 | east front rebuilt in marble 9.9 m farther east |
| 1980s | old west front restored in place (no change of shape drawn) |
| 2008 | visitor center: only its six skylights show above ground and are drawn |

## How the sizes were found
Written sizes in Brown's and Allen's histories, the written heights on Walter's 1859 section of the dome, the principal floor plan of 1997 and the OpenStreetMap outline. No measured drawing of the whole building was found: the Historic American Buildings Survey has single rooms only.

`solves/old-east-front.json` found six heights from the photographs of 1846 and 1857 together: pediment top 24.04 m (give or take 0.13), dome rail 44.39, lantern 29.75, parapet 21.13. The photograph of January 1856 was held back as the test: middle error 0.21 m, worst 0.48 m.

Place: the outline fits the model by 19 wall lines with at most 1.0 m left on any. The National Geodetic Survey points under and on top of the dome (38.8898100, -77.0090600) agree with that fit within 0.25 m. The plaza, z = 0, is 26.9 m above sea level (NAVD 88, give or take 0.15), from the USGS bare-earth map, checked against the Architect's published 88 ft and the survey point on the statue.

## Cameras checked against the model
| Photo | Fit | Residual |
|---|---|---|
| west_2016, west_2013 | good | 1.3, 4.3 px |
| plumbe_1846, east_2018 | rough: distance loose | 1.7, 1.8 px |
| jan_1856, sept_1860, air_2007_w | rough: distance loose | 2.4, 2.7, 2.8 px |
| cvc_plaza_2008, air_2007_nw, dec_1857 | rough: distance loose | 3.4, 3.6, 4.3 px |
| winter_1863, sw_2017, east_2018_ne | rough, weak | 6.2, 6.7, 9.4 px: they prove little |

All 13 were laid over the model and looked at (all on build 3; build 4 changed only colors, basement joints and small ornaments, and was laid over them again). Masses, dome stages, tower and derrick, wings, stairs, terraces and skylights sit on the photos.

**Not fitted, compared by eye only:** west_1848, west_1853, may_1858, jan_1859, attic_1861, cupola_1862, ribs_1862, july_1863, west_1870, east_works_1960, west_1999, both Rotunda photos (one is a panorama, which no single camera fits), and the drawings. So the west front before 1860 has no camera check.

## What each group of sources showed
| Sources | Showed |
|---|---|
| brown_*, allen_* | dates, written sizes, materials, who built what; old plans and elevations |
| birch_1800, munger_1814 | north wing alone; both burned wings, with the south recess bay full height |
| plumbe_1846 | profile and dark color of the copper dome, east front, stairs |
| west_1848, west_1853 | old west front, earth terrace |
| jan_1856 to winter_1863 | the iron dome going up year by year, tower, derrick, unfinished wings |
| dome_section_1859, dome_scaffold | heights and radii of the iron dome, inner dome, scaffold, temporary roof |
| west_1870, brown_frontis | west side before and after the marble terraces |
| east_works_1960, plan_1997 | the front moved east |
| air_2007_*, cvc_plaza_2008, east_2018*, west_2013, west_2016, west_1999, sw_2017 | today's roofs, terraces, plaza, colors |
| rotunda_2024, rotunda_up_2024, aoc_rotunda | Rotunda walls, floor, paintings, canopy, frieze |
| osm_outline, ngs_points, usgs_3dep, aoc_dome_numbers | place, height above sea level, ground |

## Where they disagreed
| Question | Decision |
|---|---|
| Old dome: 140 ft (Allen) or 145 ft (Brown) | 44.4 m (145.6 ft) to the rail, from the photographs |
| Old dome's shape: lithograph (radius 12.8 m) or 1846 photograph | the photograph: copper starts at radius 15.2 m straight above the drum |
| Old stone drum gone with the dome in 1855-56? | no: photographs show it under the iron ring until about 1862; the iron skirt closed 1861-63 |
| Center pediment 23.4 m (first reading) or 24.0 | 24.0, from the solve |
| South wing's recess bay: half built (view of 1807-08, Brown plate 55) or full height (1814 drawing) | half built to 1810, full from 1811 |
| Terrace depth: from the first photo readings or the ground map | the ground map with two refitted cameras; the first reading took the lawn's edge for the wall's foot |
| End walls of the extensions: spacing of windows | 17 windows, 4.0 m apart; the camera was off, not the model |

## Coverage: angles and rooms against years
Pictures and drawings used that show it; "text" means words only; "-" means it did not exist.

| | 1800-14 | 1814-26 | 1826-55 | 1855-66 | 1866-1958 | 1958-today |
|---|---|---|---|---|---|---|
| East front | 1 | 1 | 1 | 8 | none | 4 |
| West front | none | none | 2 | 1 | 2 | 6 |
| North end | 1 | none | none | 1 | none | 1 |
| South end | none | 1 | none | 1 | none | 1 |
| Roofs from above | none | none | none | none | none | 3 |
| Dome | - | text | 3 | 11 | 2 | 10 |
| Terraces | - | - | - | - | 1 | 6 |
| The Oven | text | - | - | - | - | - |
| Rotunda | - | text | text | 2 | text | 3 |

The emptiest cells are the west side before 1826 and the ends before 1855. The histories print plans and views of those years, and the model follows them there. No photograph of the east front between 1866 and 1958 was used; it did not change shape in those years.

## Links
`bldg check-links`: all 59 load.

## Still uncertain
- West side before 1860: slope, earth terrace and the raised attic over the middle (taken away about 1852) are worked out from prints and early photographs.
- The Oven, the board passage and the roofs of 1800-14 rest on text and one or two views.
- The small domes of 1819-1901 before 1846 rest on the lithograph.
- Depths of all foundations are guesses that only make the walls meet the falling ground.
- Skylights of 2008: sizes measured from one aerial, good to about 1 m.
- Colors: judged from photos; the paint of the old walls and the copper's tone before 1846 are guesses.
- Sculpture, paintings and the frieze are plain stand-ins. Rooms other than the Rotunda are not modeled.
- The curved inner brick faces of the two wings (1807-18) are drawn straight to save size.
