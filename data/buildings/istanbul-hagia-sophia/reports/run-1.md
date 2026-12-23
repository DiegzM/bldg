# Run 1: Hagia Sophia, Istanbul

- Date: 2026-12-22. 66 sources (59 load; the Library of Congress refuses the link checker for its 7 lithograph pages, which were opened by hand), 104 claims (36 documented, 66 inferred, 2 guessed), 279 parts, years 415 to today. Model file 9.98 MB.
- `bldg validate`: no errors or warnings. No overlapping faces. The closed-roof check passes; 558-562, 989-994 and 1346-1354, with their fallen vaults, are recorded as open.
- Not done: a solve of the inside from several photos at once; the test of changing one claim and checking which parts change.

## The building in words
A nearly square church of 78 by 72 m. A dome 33 m wide stands on four piers and four arches; half domes to the east and west stretch the nave to 80 m, with small niches (exedrae) in their corners. Aisles with galleries run along both sides, two entrance halls (narthexes) along the west. Four heavy towers stiffen the dome north and south. Buttresses, minarets and small buildings grew round it later.

| Stage | What stands |
|---|---|
| 415 | second church: porch as dug out in 1935, the church behind it a guess |
| 537 | today's church with a first, flatter dome, atrium, baptistery, treasury (skeuophylakion) |
| 558-562 | dome and east side fallen; then the higher ribbed dome |
| 867-870 | image in the apse; new north and south window walls |
| 989-994, 1346-1354 | west part, then east part, fallen and rebuilt |
| 1230, 1317 | flying arches on the west; stone buttresses north and east |
| 1453 | mosque: prayer niche, mats, wooden minaret; screen, altar and ambo gone |
| 1481, 1500, 1577 | south-east, north-east and the two west minarets |
| 1573-1590 | Sinan's buttresses; pulpit and platforms |
| 1739 | library in the south aisle |
| 1849 | Fossati repair: striped walls, round tower tops, eight round panels, sultan's loge, lamps |
| 1873 | last of the atrium gone |
| 1930 | stripes gone (year between 1905 and 1934) |
| 1935 | museum: bare floor, porch of 415 dug out |
| 2020 | mosque again, turquoise carpet |
| 2025-2026 | steel legs in the nave, dome under a cover, nets, north-east minaret rebuilt |

## How the sizes were found
| Step | What | Result |
|---|---|---|
| Start | studies that quote the survey of Robert Van Nice; printed plans and sections | plan, levels, dome, piers, arches |
| Check | Salzenberg's section of 1854 | same levels up to the upper cornice; its dome is about 2 m lower |
| Place | OpenStreetMap outline, satellite image of 2025 | turned 34.3 degrees, good to about 2.5 m |
| Outside | six photos solved together, a seventh held back (`solves/outside.json`) | held-back photo: median error 0.23 m, worst 1.81 m |
| Porch of 415 | the excavator's plan and drawing, in Şahin 2024 | columns, steps and gable; his atrium agrees within about 1 m |

Heights count from the nave floor.

## Where they disagreed
| Question | Decision |
|---|---|
| Dome height: Salzenberg about 2 m lower than the modern survey | 56.0 m inside, the modern survey; the photos agree |
| West minarets: tip at 74.5 m on a section, 71.4 m in the photos | the photos |
| North-east minaret: drawn first like the brick one in the south-east | stone, like the west pair but slimmer (lithograph of 1852, photos) |
| Porch of 415: first read as standing north of the axis, because only that half lies open | centered on the axis, as the excavator drew it |
| Stripes of 1849: on all walls, or on some | on towers, dome block, half domes and apse only; the galleries were plain (photos of 1857 to about 1905) |
| End of the stripes: first set at 1950 as a guess | about 1930: an aerial of June 1934 and a photo of 1937 hardly show them |
| Round tower tops: in all years, or new | from 1849; the plate of the state before the repair shows small pitched roofs |
| Lead of the domes: smooth down to the edge, or stepped | stepped caps over the short buttresses (aerial of 1934, fitted photos) |
| Platform under the dome: reports say platform, photos of October 2026 show legs and trusses only | legs and trusses, no closed deck |
| Atrium: columns on three sides or gone early | stood in part until the 1870s (plan of 1680, Şahin 2024) |

## Cameras checked against the model
| Photo | Fit | Residual |
|---|---|---|
| commons_s_2005, commons_sw_2016, commons_w_2009 | good | 0.8, 2.6, 4.2 px |
| commons_sw_2026, commons_sw_2024 | good | 5.3, 5.7 px |
| sebah_west | rough, distance loose by 29 m | 4.1 px |
| commons_e_2011 | rough, distance loose by 8 m | 6.0 px |
| sebah_301, abdullah_sw, photochrom_sw | rough | 5.4, 6.6, 7.6 px |
| sebah_nave (inside) | rough, lens held | 5.6 px |
| photochrom_e | rough | 13.0 px |
| commons_w_2011 | rough, very close with a wide lens | 20.3 px |

All thirteen were laid over the model with `bldg overlays` and looked at. Dome, half domes, towers, minarets, window rows, arcades, panels, loge and pulpit fall in place. Still off:
- sebah_nave: a free fit (4.1 px) puts the camera 4 m farther back, where the gallery rail would hide the floor that the photo shows. The lens was held (`--fov 62,64`) so that the camera stands near the rail; in the model the rail still hides the front part of the floor.
- photochrom_e: the two east minarets are 10 to 23 px off; a retouched color print.
- The aerials of 1934, the photos of 1857 and 1937, the other inside photos and all drawings were compared by eye, without a fitted camera.

## What each group of sources showed
| Sources | Showed |
|---|---|
| duppel_2009, polimi_thesis, commons_plan_*, commons_section_1908, commons_museum_sign | plan, levels, dome, piers |
| salzenberg_1854, lethaby_1894, pallas_sanctuary | church fittings, marble, second check of levels |
| sahin_2024, theodosian_panel_2009 | porch of 415, atrium, dig of 1935 |
| osm_church, esri_2025 | place and turn |
| grelot_1680_plan | atrium and stairs before the Fossati repair |
| fossati_1852_*, godard_1855_apse | state before and after 1849, outside and inside |
| robertson_1857, abdullah_sw, sebah_*, photochrom_* | stripes, roofs, mats, lamps, loge, panels |
| eth_1934_*, fortepan_1937 | every roof, stripes gone |
| commons_*, in_1992_east, in_2012_west, gallery_2007, skeuophylakion_2015 | all sides and the inside from 1992 to 2024 |
| in_2026_*, commons_sw_2026, ntv_*, milliyet_2026, haberturk_2026, karar_2026 | the works of 2025 and 2026 |
| wikipedia_en, byzantine_legacy, caa_nelson_1999 | who built what and when; the red stripes |

## Coverage: angles and rooms against years
| | 415-1452 | 1453-1846 | 1847-1856 | 1857-1905 | 1906-1933 | 1934-1991 | 1992-2024 | 2025-2026 |
|---|---|---|---|---|---|---|---|---|
| West front | text, plans | plan | drawing | photo, far | none | none | photos | none |
| South side | text, plans | plan, plate of the old state | drawings | photos | none | photo, aerials | photos | photo |
| North side | text, plans | plan | drawing, part | none | none | aerials, part | photo, far | none |
| East end | text, plans | plan | drawings | color print | none | aerials | photo | none |
| Roofs | text | none | drawings | photos, far | none | aerials | photos | photo, satellite |
| Nave | text, section | plate of the old state | drawings | photos | none | none | photos | photos |
| Aisles, galleries | plans | none | drawings | none | none | none | photo | none |
| Narthexes | plans | plan | none | none | none | none | none | none |
| Porch of 415, atrium | excavator's plan | plan | none | none | none | text | photo of the panel | none |

"None" means nothing was opened that shows it at that time. The model then shows the state known before or after, or a reasoned guess with its level. Not found after two searches each: the inside before 1847, the north side's middle bay without trees, open plates of the Van Nice survey.

## Still uncertain
- The first dome of 537: only that it was 6 to 7 m lower is recorded; the shallow cap is a guess.
- The church of 415 behind its porch.
- When the four buttress towers got today's height, and which added buttress belongs to 1317 and which to 1573.
- The builder of the north-east minaret, and the heights of all minarets before 1849.
- The wall color between 1930 and the first color photos.
- The north side's middle bay, drawn like the south side.
- How far the falls of 989 and 1346 reached; drawn as whole bays.
- The image in the apse stays visible in all years after 867, though plaster covered it for a long time under the mosque.
- Winged angels, image and panels are plain stand-ins; no writing is copied. The marble pattern is simplified.
- The sultans' tombs, the school and the fountain south of the church are left out, and the ground is level in all years.

## Code added
`src/bldg/blender/custom/istanbul_hagia_sophia.py`: the building's own generators (domes, half domes, arcades, window walls, towers, minarets, lead roofs, porch of 415, fittings, steel legs).
