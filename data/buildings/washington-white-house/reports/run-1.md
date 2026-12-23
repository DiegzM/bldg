# Run 1: White House, Washington

- Date: 2026-12-22. 65 sources (41 load, 24 blocked to the checker), 76 claims (45 documented, 26 inferred, 5 guessed), 459 parts, 1800 to today. Model file 9.96 MB.
- `bldg validate`: 0 errors, 0 warnings. Last build (09:21): no overlapping faces, open-sky check passed.
- **Left out on purpose:** security arrangements and every room below ground. Only what published historical and architectural sources show is drawn. The wings are shown from outside only.

## What the building was, in words
A block of 51.24 x 26.05 m with a round bow on the south. Six pilasters stand on each end, and four half columns with a gable mark the north front. The half-round South Portico (1824) and the deep North Portico (1830) are as tall as the house. Low wings run east and west with their roofs at the level of the state floor. Everything beyond them came and went: glasshouses on the west (1857-1902), offices in their place (1902, 1909, 1934), guest entrances on the east (1902, 1942), and since October 2025 a building site.

## How the sizes were found
| Step | What | Result |
|---|---|---|
| Main house | survey drawings HABS DC-37 (41 sheets, 1985-1992) with written sizes | every size of the outside, state floor plan, East Room walls |
| Test of the main house | cameras fitted to eight photos of 1857 to 1992; none was used to set these sizes | 0.8 to 4.8 px left over |
| Wings of 1902 | plans of McKim, Mead & White, 1903 report | terraces, east entrance, first offices |
| First two West Wings (`solves/west-wing.json`) | photos of 1903-1909 and the 1910s together | 30.1 m wide (plan: 31.4), 15.1 m deep in 1902 (plan: 16.3), 29.2 m from 1909 (plan: 29.4); window heads 4.1 m, sills 0.85, parapet 7.4 |
| Old west terrace | photo of 1857 with its fitted camera | about 60 m long before 1902, not 42 |
| Flagpole | photos with fitted cameras; the drawing has a break line | north and west photos 32.4 m (used), three looser ones 30.2 to 30.7 |
| Place on the map | wall rectangle fitted to the OpenStreetMap outline | outline 52.3 x 26.5 m at the eaves; about 0.5 m left over on each side |

In the West Wing solve the photos alone put the wing 7 m too far west, because the house in the distance fixes it poorly. The survey's site plan and OpenStreetMap agree within 0.5 m, so the place was held to them. No photo of the wing was held back, so its sizes are tested only against the plans.

## Cameras checked against the model
| Photo | Fit | Residual | Remark |
|---|---|---|---|
| habs_photo_e | rough | 4.8 px | eye height set to 5.6 m, a person on the terrace |
| habs_photo_er_ne | rough | 9.1 px | inside |
| habs_photo_n | good | 1.3 px | north |
| habs_photo_s | rough | 1.9 px | eye height set to 1.6 m; long lens |
| habs_photo_w | good | 2.5 px | west |
| office_1909 | good | 2.8 px | also used in the solve |
| photochrom_1898 | rough | 2.0 px | long lens |
| ppmsca_1857_south | rough | 1.2 px | long lens |
| ppmsca_1857_west | rough | 2.2 px | long lens |
| stereo_1901_west | rough | 0.8 px | left half of the card |
| west_wing_1910s | good | 2.8 px | also used in the solve |

All were laid over the model with `bldg overlays` (the stereo card with `bldg shot`, on a local cut of its left half) and looked at. "Rough" is mostly a long lens: the picture fits, but the distance is loose. The East Room fit is poor and was used only to check the room's pattern, not its sizes. Photos not fitted: `stereo_1869_west` (half of a stereo card, few points), `west_wing_1984`, `west_wing_2007`, `habs_photo_ww`, `habs_photo_ew` and the three pictures of the ballroom works; they were read by eye.

## Coverage: views and years
| View | 1800-1814 | 1814-1830 | 1830-1866 | 1866-1902 | 1902-1927 | 1927-1948 | 1948-2025 | 2025-2026 |
|---|---|---|---|---|---|---|---|---|
| North | old prints | watercolor 1814 | a photo of about 1861, seen but not cited | report 1903 | report 1903 | none | survey | none |
| South | none | none | photos 1857 | photos 1866, 1898 | report 1903 | none | survey | photos |
| West | none | none | photo 1857 | photos 1869, 1901 | photos | photo 1934 | survey, aerial 1984 | none |
| East | none | watercolor 1814 | photo 1857, part | report 1903 | plans | none | survey | photos |
| Roof | none | none | none | photo 1901 | plan 1902 | none | survey | none |
| State floor | plan 1803 | none | texts | plan 1900 | plan 1902 | none | survey | none |

The emptiest cells are 1927-1948 and everything before 1814 except the plan of 1803.

## What each group of sources showed
| Sources | Showed |
|---|---|
| habs_* drawings | sizes, orders, windows, doors, site plan |
| habs_photo_* | the same outside with paint removed, both colonnades, both wings, East Room, Entrance Hall |
| restoration_1903 | plans of all floors before and after 1902, old roof, terraces, east entrance, first offices |
| latrobe_1803_plan, owen_1900_plan | rooms before 1902, wooden bridge and balcony of 1803 |
| munger_1814 | burned walls, parapet still standing, soot over the windows |
| ppmsca_1857_*, stereo_1866_south, stereo_1869_west, photochrom_1898, stereo_1901_west | glasshouses, long terrace, old roof and chimneys |
| office_1909, west_wing_1910s, west_wing_1934_works, west_wing_1984, west_wing_2007 | the West Wing in all its shapes |
| ncpc_*, ballroom_2026_*, fox5_2026_12, newsweek_2026 | history of the east side, the approved plan, what stands today |
| whha_*, wiki_* | dates |

## Where they disagreed
| Question | Decision |
|---|---|
| Height of the East Room: 6.0 m on the drawing, 22 feet (6.7 m) in an article | 6.0 m, the measured drawing |
| Length of the west terrace: 42 m on plans of 1902 and later, about 60 m in the photo of 1857 | long until 1902, short since |
| First building years: catalog 1792-1810, histories 1800 | drawn from 1800, when it was first lived in |
| Orangery: first placed beside the east terrace | removed: a history says it made room for a Treasury wing, so it stood outside the model |

## Still uncertain
- Places and dates of the lower glasshouses, and the west end of the conservatory of 1868.
- Heights of the East Wing of 1942 (one photo, about 0.5 m either way).
- The 1934 south front of the West Wing (trees hide it), steel spacing in the ballroom frame and during the works of 1949-1952.
- Colors inside, because the survey photos are black and white.
- The ballroom building as drawn is the state seen in October to December 2026.
- 24 Library of Congress links are marked "blocked": the site refuses the automatic check. Their drawings and photos were downloaded through its data service the same day and looked at.
- Known simplifications: the first terraces are white in 1814-1817 although they burned too, and the fireplaces of the East Room do not stand out farther before 1902, as a history says they did.

## Later correction (2026-12-22)
Two parts hung above the sloping ground and now reach it: the East Wing steps (1942 to 2025), and the east edge of the ballroom terrace (2026). The steps now have ten risers instead of five; that number follows from the height of the ground and is not taken from a source.
