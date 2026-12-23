# Run 1: Pantheon, Rome

- Date: 2026-12-22. 70 sources (all load), 113 claims (60 documented, 1 bracketed, 44 inferred, 8 guessed), 146 parts, years 25 BC to today. Model file 10.0 MB.
- `bldg validate`: no errors or warnings. No overlapping faces. The inside is open to the sky only through the oculus: with a lid on it, no other opening was found (25 years of change from 125 to 1950, tested on the final build).

## How the sizes were found
| Step | What | Result |
|---|---|---|
| Start | Francesco Piranesi's dimensioned plan, front, side, sections and orders of 1790, in Roman palmi | first value for almost every size |
| Check of the round room | open-access papers on the laser scans (`aung_bork_2025`, `aliberti_2015`, `fletcher_2019`), Desgodetz 1682, Durm 1905 | inner width 43.6 m, dome close to a sphere |
| Outside (`solves/outside.json`) | photos of 2010 and 2005 together | gable peak 26.18 m (drawn 26.27), half width 17.75 (17.85), eaves 18.64 (18.75), front of the upper block between 31.9 and 33.0 |
| Test | one photo held back, `northeast_2022` | median 0.11 m, worst 0.93 m |
| Bell towers (`solves/towers.json`) | old photos together, `brogi_279` as check | towers 6.6 m wide at the foot (claim: 6.2 for the body), top cornice at 39.9, tip of the dome at 44.6 |
| Place on the map | circle fitted to the OpenStreetMap outline | radius 29.15 m (29.1 in the model); within 0.2 m of all 23 corners |

Heights here are above the ancient paving in front of the porch; the floor inside is at 1.30.

## Cameras checked against the model
| Photo | Fit | Residual | Remark |
|---|---|---|---|
| front_2010 | good | 5.7 px | used for sizes |
| northeast_2005 | good | 5.3 px | used for sizes |
| zeno_1853 | good | 6.6 px | with the bell towers |
| northeast_2022 | rough | 8.8 px | held back from the sizes |
| macpherson | rough | 7.5 px | with the bell towers |
| brogi_279 | rough | 5.0 px | distance loose by about 4 m |
| west_2025 | rough | 7.4 px | the fitted eye is 9 m up, which is not believable for a street; the picture is probably stretched |
| dome_east_2026 | rough | 9.2 px | from a roof terrace |
| inside_north_2013 | rough | 16.8 px | eye fixed 1.6 m above the floor; five floor points tie it to the floor grid (two other places on the grid gave 26 and 35 px) |
| altar_2013 | rough | 13.9 px | tall picture joined from several |

All ten were laid over the model with `bldg overlays` and looked at. Outside, the porch, block, upper gable, drum, slit windows, bell towers and dome steps sit on the photos within a few pixels. Inside, the comparison showed that the picture over the altar, the stalls and the candlesticks had been drawn too low, the attic panels too small, and the apse wall with panels it does not have; the claims were corrected from it, the model was rebuilt, and a second round on five of the photos showed them in place. The yellow marble is still a little warmer in the model than in the photos.

The other photos were read by eye; their cameras were not fitted.

## What each group of sources showed
| Sources | Showed |
|---|---|
| fpir_* (1790) | plan, levels, shell, step rings, orders, attic after the 1750s, walls behind; his "ancient" sheets are partly guesses and were not used for statues |
| desgodetz_* (1682), panini_1734 | the Roman attic before it was stripped |
| anonymus_b_* (about 1538) | seven front columns, the walled east corner, the medieval bell tower |
| alt_1836, zeno_1853, macpherson | both bell towers from several sides |
| podium_1997, heene_2004, wiki_fr | Agrippa's temple: ten columns, two stairs of 11 steps |
| corpus_cosmatorum | bell tower and altar canopy of 1270 |
| inside_1908 | apse still dark, marble rail, altars before the shrines |
| inside_north_2013, altar_2013, panorama_2008, recess_2014, floor_2013 | marbles, floor pattern, shrines, attic, altar and benches today |
| tomb_victor_2010, tomb_umberto_2010, raphael_2006 | the three tombs |
| porch_arches_2014, rafters_2014, porch_side_2005, door_2013 | porch roof, stone arches, door |
| aerial_1970, dome_east_2026, dome_roofs_2003, gianicolo_2012 | lead cap, two stairs, brick ring at the foot of the dome, bronze ring at the oculus |
| east_2004, southwest_2008, south_2025, west_2025, back_niche_2008 | brick arches, cornices, the walls behind |

## Where they disagreed
| Question | Decision |
|---|---|
| Front of the upper block: first read as 34.2 m from the center; Piranesi's side view 32.8; photos 31.9 to 33.0 | 32.8 |
| Which way Agrippa's temple faced: south in older books, north by the digs of 1996-1997 | north |
| Who redid the attic, and when: Posi 1747, Vanvitelli 1747, or Posi by 1753 | drawn from 1753, name of Posi |
| Which stretch of attic has its Roman design back | windows at 225 and 247.5 degrees (clockwise from the door), from two photos; the window at 202.5 is of the 1750s |
| Columns of the two round recesses: yellow marble (G. B. Piranesi) or veined (photos) | veined |
| Photo `brogi_279`: the page says 1870s, but the towers are gone | taken in 1883 or later |
| End walls behind: 15.2 m in 1790, about 17 m in the photo of 2025 | both, changing in 1885 |
| Window in the west end wall: first read as 3.3 m high, laid over the photo it is 1.7 m | low window, 11.3 to 13.0 above the floor |
| Color of the yellow marble: orange under the recess lamps, pale honey in daylight | pale honey |
| Bell towers: built 1626 or 1628, removed 1881 to 1883 | 1626 and 1883 |

## Coverage: angles and rooms against years
| | 25 BC-125 | 125-608 | 609-1399 | 1400-1625 | 1626-1752 | 1753-1882 | 1883-1929 | 1930-today |
|---|---|---|---|---|---|---|---|---|
| Front and porch | dig plan | none | text | drawing | drawing 1682 | drawings, photos | photo | yes |
| East side | dig plan | none | none | drawing | none | drawing | none | yes |
| West side | dig plan | none | none | none | none | drawing, photos | none | yes |
| Back | none | none | none | none | none | drawing | none | yes |
| Dome outside | - | none | text | none | drawing 1682 | drawings | none | yes |
| Room and dome inside | none | later drawings | none | none | drawing, painting | drawings | photo | yes |
| Attic inside | - | later drawings | none | none | drawing, painting | drawing | none | yes |
| Apse and altar | - | none | text | none | none | drawing | photo | yes |
| Porch roof | - | text | none | text | drawing 1682 | drawing | none | yes |
| Rooms in the walls, stairs | - | none | none | none | none | plan | none | none |

"None" means nothing was found that shows it at that time; the model then shows the state known from later pictures, or a reasoned guess with its level.

## Still uncertain
- The years 125 to 1500 rest on texts and on what survived. Guessed: the wreath in the gable (until 663), the bare brick from 800, the loss of the three east columns from 1400.
- Agrippa's temple is known only from its podium and column bases; its height, gable and order are reasoned.
- The end walls behind: height read from one roughly fitted photo, about 2 m either way; the year is a guess.
- The gold ground of the apse came between 1908 and 2008; drawn from 1930. Exact years of the rail, the hanging canopy, the benches and the altars before the shrines are not known.
- Statues in the shrines are plain stand-ins.
- Not drawn: the raised street that hid the steps from the Middle Ages on (the model holds the building only), the hanging canopy of the altar, the rooms and stairs inside the thick wall, the corridors behind.
- World History Encyclopedia refused automated access and was not used. No point cloud of the laser scans is public.
- The next best evidence: the published Bern scan, the dig reports of 1996-1997, and any dated inside view between 1500 and 1680.
