# Run 1: Torre Latinoamericana

- Date: 2026-12-21. 67 sources (66 load, 1 needs a browser), 96 claims (51 documented, 1 bracketed, 39 inferred, 5 guessed), 94 parts, years 1937 to 2026. Model file 9.3 MB.
- `bldg validate`: no errors or warnings. No overlapping faces, no openings to the sky.

## How the sizes were found
| Step | What | Result |
|---|---|---|
| Start | the designers' paper of 1956: three plans, frame elevation with printed levels | first guess for every size |
| Outside (`solves/outside.json`) | photos of 2011 (street), 2016 (air) and 2024 (drone) together | 4.2, 3.8 and 5.3 px |
| Test | two photos held back, `commons_corner_2015` and `ttu_general_view` | median 0.22 and 0.21 m, worst 0.44 and 0.57 m |
| Place on the map | plan laid on the OpenStreetMap outline | within 0.1 m on three sides; 0.7 m on the south |

## Cameras checked against the model
| Photo | Fit | Residual |
|---|---|---|
| commons_san_felipe_2025 (from the east; not used for any size) | good | 2.5 px |
| commons_corner_2015, commons_northwest_2011, ttu_general_view | good | 2.9, 4.2, 5.0 px |
| commons_east_aerial_2016, commons_south_drone_2024 | rough | 3.8, 5.3 px: they see one flat side, so the distance is loose |

All six were laid over the model with `bldg overlays` and looked at: storeys, setbacks, crown, signs, clock and mast sit on the photos. The other photos were read by eye only; their cameras were not fitted.

## What each group of sources showed
| Sources | Showed |
|---|---|
| paper_1956 | plans, column lines, levels, foundation box |
| zeevaert_1986 | the order of the work year by year, finishes, the 1937 offices |
| scielo_2011 | the owner, the plot, the refit of 2006, the aquarium |
| ttu_36122, universal_2002, commons_courtyard_2010, commons_east_aerial_2016 | the east side was a blind brick wall and was later opened |
| ttu_general_view, commons_front_2003, commons_northwest_2011 | floor 42 was open steel and was later closed in with glass |
| nmas_clock_2026, chilango_clocks, commons_alameda_1986, commons_night_1_2018 | the clocks |
| commons_orbit_2024 | the crown, signs and dishes from every side |

## Where they disagreed
| Question | Decision |
|---|---|
| Terrace of floor 9: 26.00 m in the paper, 27.0 to 27.3 m in the photos | 27.0. Eight equal storeys also give 27 |
| Tip of the mast: 181.33 m in the paper, 179.9 m in the photos; lists from 166 to 204 | 181.33 |
| Length north to south: 33.5 m in the plans, 38.2 m on the map | both right: the map includes a low extension at the south-east |
| Elevators: 4, 7 or 8 | 7 |
| Pile depth: 33 or 34 m | both kept in the claim; drawn to 34 |

## Coverage: angles and rooms against years
| | 1937-48 | 1949-55 | 1956-69 | 1970-2002 | 2003-16 | 2017-26 |
|---|---|---|---|---|---|---|
| North and west fronts | one photo | steel only | none dated | yes | yes | yes |
| East side | none | steel only | none | yes | yes | yes |
| South side | none | none | none | none | upper floors | yes |
| Crown and mast | - | none | none | yes | yes | yes |
| Entrance and shops | shops only | - | none | yes | yes | yes |
| Hall and offices | none | - | text only | none | none | none |
| Floors 36 to 44 | - | - | none | none | yes | text |

## Still uncertain
- The years 1956 to about 1970: no dated photo was found. Signs, railings and the lookout are drawn as seen later.
- The year the east side was opened (between December 2002 and October 2010; drawn at 2003).
- The first clock of 1968 is not drawn: its place was not found.
- The hall, office rooms and the furniture of the public floors are reasoned from the plans and texts, not from photos of each room.
- The 1937 offices rest on one old photo.
- UNAM theses, Structurae, ICE and La Jornada could not be opened. The architect's own drawings, if they turn up, would settle most of this.
