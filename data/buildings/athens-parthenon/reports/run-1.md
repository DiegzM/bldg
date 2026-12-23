# Run 1: Parthenon, Athens

- Date: 2026-12-22. 69 sources (66 load, 3 plates at Heidelberg need a browser), 78 claims (41 documented, 1 bracketed, 31 inferred, 5 guessed), 147 parts, years 490 BC to today. Model file 9.85 MB.
- `bldg validate`: no errors or warnings. No overlapping faces. The closed-roof check passes; the years without a roof (490-438 BC, about 267-360, and since 1687) are recorded as open.

## How the sizes were found
| Step | What | Result |
|---|---|---|
| Start | Penrose's measured survey (1846-47, edition of 1888): written sizes, plan, section | almost every size of the temple |
| Test | Penrose's sizes in seven photos of 1935 to 2025 (`solves/south-columns.json`) | held-back photos: median 0.07 to 0.36 m; the largest error is at far corners in two wide-angle pictures |
| Broken south columns since 1933 | three photos together, slide of 1935 held back | 7.95, 3.7, 2.3 and 7.2 m, each within 0.16; the slide agrees within 0.04 |
| Broken north columns 1844-1922 (`solves/north-columns.json`) | three photos together, one held back | 4.6, 7.1 and 6.4 m, about 0.2 either way; held-back photo median 0.09 m |
| Small mosque (`solves/mosque.json`) | three drawn views, a fourth held back | weak: about 1 m on sizes, 1.5 m on place; the fourth view does not fit |
| East porch columns since 2004 | read through the camera of 2025 and from Mount Lycabettus | 5.6, 5.2 and 4.9 m; 0.1 to 0.4 either way |
| Place on the map | Penrose's lowest step laid on the OpenStreetMap outline | 72.58 x 33.93 against 72.68 x 33.78 m |

Heights are above the ground at the west front; the top step is at 1.885.

## Cameras checked against the model
| Photo | Fit | Residual |
|---|---|---|
| photo_ne_2022, photo_s_1935 | good | 2.0, 2.0 px |
| photo_ne_1880, photo_sw_2025a, photo_s_1978 | good | 3.1, 3.7, 3.8 px |
| photo_se_2020, photo_n_1870, photo_nw_1858, photo_ne_2025 | good | 4.0, 4.1, 4.2, 5.1 px |
| photo_se_1858 | rough | 2.8 px; far away, so the distance is loose by about 9 m |
| photo_s_2022 | rough | 5.5 px; distance loose by about 3 m |

All eleven were laid over the model with `bldg overlays` and looked at. Steps, columns, beams, triglyph blocks, cornice pieces, what is left of both pediments and the broken columns sit on the photos in 1858, about 1870, about 1880, 1935, 1978, 2020, 2022 and 2025. The comparison corrected the east porch columns, the end of the south beam and the length of the scaffold. The other photos and all drawings were read by eye.

## What each group of sources showed
| Sources | Showed |
|---|---|
| penrose_* | plan, heights, roof slope, colors, traces of the old rows and the statue base |
| dooge_1909, wp_church, wp_mosque | what changed in the church and the mosque |
| wp_older | the unfinished temple burnt in 480 BC |
| stuart_plan, stuart_1751, dodwell_inside, pomardi_inside, skene_1838, peytier_1830s, rorbye_* | the ruin after 1687 and the small mosque |
| view_1670, fanelli_1707 | the whole building with tower and minaret before the explosion |
| photos of 1858 to 1896 | what was put back up in the 1840s, the wall ends, the inside |
| photo_1923*, photo_in_1935*, photo_nwalk_1935, photo_in_1967, photo_e_1976, photo_s_1978 | the north side before and after 1933, no east porch columns yet |
| photo_e_2013, photo_e_2021, photo_lyk_2022, photos of 2019 to 2025 | the present repairs, new marble, porch columns, crane, scaffold |
| wp_metopes, wp_frieze, wp_pediments, wp_elgin | how much sculpture there was and when it left |

## Where they disagreed
| Question | Decision |
|---|---|
| Doorway lining in the west: read as gone | wrong: it shows in a photo of 2021, so it is drawn to today |
| Wall ends of the west room: nearly to x 28 and 30 in plans of the 1750s and 1846, stepped back in photos from about 1860 | both, changing in 1844 |
| East porch columns: first estimated 7, 5 and 3 m | 5.6, 5.2 and 4.9 from two photos |
| Small mosque: 11 m or 12.7 m wide hall; the 1830s watercolor fits neither | 11, the common size; marked inferred |
| Height of the statue base: 0.9 m estimated from the plan, 1.3 to 1.5 in the text | 1.3 |
| Year of the great fire and the new roof | about 267 and 360, the middle of what the texts say |

## Coverage: angles and rooms against years
| | 490-448 BC | 447 BC-266 | 267-589 | 590-1457 | 1458-1686 | 1687-1843 | 1844-1932 | 1933-83 | 1984-today |
|---|---|---|---|---|---|---|---|---|---|
| East front | plan | plan | none | text | none | drawings | photos | photo | yes |
| West front | plan | plan, section | none | text | drawing | photo print 1839 | photos | none | yes |
| North side | plan | plan | none | none | print | drawings | photos | photos | yes |
| South side | plan | plan | none | none | drawing, print | plan | photos | photos | yes |
| Roof | - | text | text | text | drawing | gone | gone | gone | gone |
| East room | - | plan, text | text | text | text | drawings | photos | photos | photo |
| West room | - | plan | none | plan traces | none | drawings | photos | photos | none |
| Sculpture | - | text | none | text | none | drawings | photos | photos | photos |

"None" means nothing was found that shows it at that time. The model then shows the state known before or after, or a reasoned guess with its level.

## Still uncertain
- The fire, the late roof and the church are known from texts and traces, not pictures: dates, windows, fittings and the clay roof are inferred or guessed.
- The top of the west door wall is ragged in the photos after 1844 and drawn nearly straight.
- Tower and minaret heights come from one small drawing of 1670.
- The tones of blue and red, the burnt look of the older temple and how far it had risen are guesses.
- Sculpture is drawn as plain stand-ins; none of it copies a real figure.
- The places of the white marble patches in the north columns are not recorded. Loose blocks round the temple are left out after 1844.
- The podium is taller in life on the south and west, where the rock falls away; the model stands on level ground.
- The Acropolis Restoration Service's site refused automated access; its measured drawings would settle most of what is open, above all the state of the side walls since 2010.
