# Run 1: Great Buddha Hall, Todai-ji, Nara

- Date: 2026-12-22. 42 sources (all load), 80 claims, 209 parts, years 749 to today. Model file 9.77 MB.
- `bldg validate`: no errors or warnings. Clean build: no overlapping faces, no openings. `bldg check --ground`: nothing floats in any year.
- Today (December 2026) the hall of 1709 stands, a working temple and a visited monument.

## The building in words
A Buddha of 15 m on a lotus seat has sat here since 749. Three halls stood over it, one after another, on the same stone platform.

| Years | What stands | How we know |
|---|---|---|
| 749-752 | bare bronze Buddha on the platform; the hall is being built | texts |
| 752-1181 | hall 1: eleven by seven bays, 86 by 50.5 m, lean-to roof with a raised middle, balcony, hipped roof; Buddha gilded from 757 | plan known from an old drawing; the look is **a scholar's reconstruction** (Amanuma's 1:50 model) |
| 1181-1195 | open air: ruined Buddha, whole again in 1185 | texts; how much of the body stood is inferred |
| 1195-1567 | hall 2: same plan, both roofs equally wide on rows of bracket arms | plan as hall 1; the look is **a reconstruction** (1:50 model of 2004) |
| 1568-1610 | makeshift hall | text only; its form is guessed |
| 1610-1709 | open air: head patched with copper sheet, new head by 1691 | texts |
| 1709-1913 | hall 3: seven by seven bays, 57 by 50.5 m, curved gable in front; eaves sag and stand on props; a pointed roof covers the gable about 1903-1911 | the hall itself, old photos |
| since 1913 | repaired hall: eaves lifted, props gone, steel girders, gilded ridge ends | the hall itself, photos |

The two pagodas, the middle gate and the galleries are left out: they are separate buildings.

## Which size follows which study
| Size | Follows |
|---|---|
| Hall 3, total size and height; the Buddha | the temple's own page |
| Hall 3, bays, levels, roofs, gable | `bldg solve outside`: four photos at once |
| Halls 1 and 2, plan: 290 by 170 old feet, foot of 29.7 cm | Sakurai and Furui 2004 |
| Halls 1 and 2, single bays | inferred from those totals and the bays of hall 3 |
| Hall 1, columns 1.13 m thick; hall 2, 1.5 m | Nara institute, 2015 |
| Hall 1, heights and roofs | Amanuma's model, two photos solved together |
| Hall 2, heights and roofs | the 2004 model, two photos solved together |

No open measured section of the present hall was found. The repair report of 1980 exists only in print.

## Coverage: sources per angle and era
| | 749-1181 | 1181-1195 | 1195-1567 | 1568-1709 | 1709-1912 | 1913-1960 | 1961-2026 |
|---|---|---|---|---|---|---|---|
| Plan | 2 | 0 | 1 | 0 | 0 | 0 | 2 |
| Front | 1 (model) | 0 | 3 (model, paintings) | 0 | 3 | 2 | 2 |
| East side | 2 (models) | 0 | 1 (model) | 0 | 0 | 0 | 4 |
| West side | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| Back | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| From the air | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| Inside | 0 | 0 | 1 (scroll) | 0 | 0 | 1 | 4 |
| Texts | 4 | 3 | 4 | 4 | 4 | 3 | 3 |

Empty cells searched and still empty: any picture of 1568-1709; back, sides and inside before 1913.

## What the pictures showed
| Source | Shows |
|---|---|
| front_props | before the repair: eaves on tall posts, dark eave edge, plain ridge ends, open curved gable |
| front_pointed, front_kudo | pointed roof over the gable; first scaffolds in the second |
| front_kitlv, front_postcard | after the repair: straight eaves, gilded ridge ends, no props |
| front_2007, front_2011 | today's front, near and straight on |
| east_2006, east_2014, southeast_2014 | seven bays on the side, door in the middle bay, lattice window in the second |
| back_2010, back_deer_2010, northeast_2010 | back: trees hide the wall below the lower roof |
| west_2023 | west side, same order as the east |
| aerial_2023 | roof, courtyard, galleries |
| model_hall1, model_hall1_se, model_front_1to50 | the scholars' first hall |
| model_hall2, model_hall2_front | the scholars' second hall |
| scroll_1536, paintings_1300s | second hall as painters saw it: double halo, two wide roofs |
| buddha_front_2023, buddha_side_1935, inside_2025, guardian_2023 | statue, halo, rail, attendants, hooped columns, lattice ceilings |

## Where they disagreed
| Question | Decision |
|---|---|
| Height of the present hall: 48.74 m (temple) or 47.5 m (Cultural Affairs) | 48.74 m, floor to the top of the ridge ends; the photos agree |
| First hall's height: 126 old feet in the text, about 156 in Amanuma's model | the model, which looks right with 15 m of statue inside; open question |
| First hall's columns: 28 each of three lengths, but the plan's rings hold 36, 28 and 20 | plan kept; lengths follow the roof |
| Meiji repair: 1904 to 1913 (temple's English page) or 1906 to 1915 (Japanese texts) | the model changes in 1913; the claim gives both |
| Second hall's upper roof: narrower in the 14th-century painting, as wide as the lower one in the model | the model, because painters shorten halls |
| Buddha: gilded or bronze | gilded 757-1181 by the text; later gilding not found, so bronze |
| Height of the yard: 101.9 m (1 m laser) or 102.2 to 103.8 m (10 m grid) | the laser heights |

## Cameras checked against the model
| Photo | Fit | Residual |
|---|---|---|
| front_2007 | good | 2.7 px |
| model_hall1_se, model_hall1 | good | 1.0, 2.4 px |
| aerial_2023 | rough, distance loose | 1.5 px |
| front_props, front_2011, front_kitlv | rough, distance loose | 3.2, 4.0, 4.5 px |
| model_hall2, model_hall2_front | rough | 4.8, 5.6 px |
| east_2006 | rough | 9.1 px |

Test of the sizes: two photos were held back from `outside`. front_kitlv: median error 0.28 m, worst 1.33 m. east_2006: median 0.2 m, worst 1.7 m. The two model halls had only two photos each, so nothing was held back there.

## The ground
Height 101.9 m above Tokyo sea level, within 0.3 m, from laser heights along the front steps. A second set of tiles (Mapterhorn) gives the same shape: 0.1 to 0.7 m above the model's zero under the walls. Nature is left as it is; the platform cuts it on all sides. No older ground heights were found.

## Still uncertain
- Everything about the look of halls 1 and 2 above the platform. No picture shows the first one.
- Bays of the wide halls (23 and 26 old feet) are worked out, not measured from the stones. The Nara institute's report server refused automatic access.
- The makeshift hall is a plain shed; its size is guessed.
- Statues are plain stand-ins with the right overall size. The year 1751 for the attendants comes from a search result, not an opened page.
- Dates of the props and of the pointed roof are known only from photos.
- The back wall below the lower roof is hidden by trees; drawn like the sides.

## What the overlays still show
- Old photo (front_props): the model's upper eave stands 0.6 m further in along the whole front, not only at the corners, to keep the tiles closed.
- The upper demon tiles on the corner ridges sit up to 1 m nearer the tip than in the photo of 2007.
- east_2006: the lower eave lies about 15 px (roughly 1 m) below the photo's, within twice the error of this weak fit; front_2007 and aerial_2023 agree with the model.
- At the viewer's highest quality a few single black pixels can still show on the tile rows (none at medium quality). Splitting each tile row into two shaded halves removed nearly all of them.

## Code added
`src/bldg/blender/custom/nara_todaiji.py`: the three halls, roofs with rows of tiles, statues, shed. No shared code was changed.
