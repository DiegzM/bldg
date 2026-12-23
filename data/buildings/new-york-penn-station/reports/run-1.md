# Run 1: the original Pennsylvania Station, New York (2026-12-22)

One surveyor (sources, sizes, cameras, checks) and one builder (parts), working at the same time.

## What it was
A granite block 238.5 by 127.6 m between Seventh and Eighth Avenue, 31st and 33rd Street, by McKim, Mead & White, over the Pennsylvania Railroad's tracks. It opened on 8 September and 27 November 1910 and was taken down from 28 October 1963 to late 1966. It is not today's station under Madison Square Garden, not the Farley post office or Moynihan Train Hall across Eighth Avenue, and not Grand Central.

## The building in words
- **Outside:** one low block with a giant Doric order all round, capitals at 11.55 m. Seventh Avenue has an open colonnade with a pedimented portico at each end and a higher middle pavilion with clock, figures and eagles. Eighth Avenue has pilasters on the corner pavilions, three rows of windows over a high plinth, and a small middle porch. The side streets have a porch in line with the waiting room.
- **Above it:** the waiting room, 99 by 36 m, with three cross gables, ridges at about 46 m and eight half-round windows.
- **Inside, east to west:** entrance vestibule; shopping arcade with seven bays; loggia, with the dining and lunch rooms beside it; great stair down 5 m; general waiting room; two sub-waiting rooms; concourse of steel and glass, open in part down to the tracks; stairs to Eighth Avenue.
- **Between front and waiting room:** two sunken carriage drives along the side streets.

## What the sources showed
| Source | What it gave |
|---|---|
| Monograph plates 300-310 | Plan with scale, Seventh Avenue front, section through the waiting room with written sizes and levels, details, photographs. No section of the concourse |
| ASCE Transactions 69 (Gibbs; steel paper) | Six floor plans, sizes, materials, setbacks from the house lines, dates of steel and granite, two heights in the concourse |
| Railroad booklet 1910 | Uses and levels of the rooms |
| Bain 1908, 1909 | Steel frame; the south-east corner in stone first; walls up in May 1909 with the roof still open steel |
| Detroit photographs, about 1910 | All four sides, waiting room, arcade, concourse, tracks |
| Bird's-eye view, 1910s | Roofs, courts, arcade windows, concourse vaults |
| FSA, August 1942 | Escalators in the great stair; crowded concourse with clear end glass |
| HABS photographs 1-10, 1962 | Corner, side street, porch, waiting room with canopy, stair, concourse |
| Rizzuto, August 1958 | Concourse with benches and shop fronts |
| Hatos finding aid; McGrath; 25 June 1966 | Order and dates of the demolition; colors of the dining room |
| OpenStreetMap, lidar, tide station | Place, bearing, height |

## Views against eras (number of pictures and texts that show it)
| | 1904-09 | 1910-20 | 1921-55 | 1956-62 | 1963-66 |
|---|---|---|---|---|---|
| Seventh Avenue | 2 | 7 | 0 | 2 | 3 |
| Eighth Avenue | 1 | 1 | 0 | 0 | 0 |
| 31st / 33rd Street | 1 | 3 | 0 | 3 | 1 |
| Roofs | 1 | 2 | 0 | 0 | 0 |
| Arcade and stair | 0 | 2 | 1 | 2 | 0 |
| Waiting room | 0 | 6 | 0 | 2 | 2 |
| Concourse | 0 | 4 | 1 | 4 | 2 |
| Dining rooms | 0 | 2 | 0 | 0 | 1 |
| Tracks | 0 | 4 | 0 | 1 | 0 |

Thin: 1921-55, and Eighth Avenue after 1920.

## Cameras
Good: Eighth Avenue 2.3 px, front from the north-east 2.5, HABS 9 concourse 2.8, HABS 8 concourse 3.7, HABS 5 waiting room 3.8, bird's-eye 4.1. Rough: waiting room on the axis 5.2, HABS 1 corner 5.9, Detroit concourse 11.3.
Other photographs were compared by eye only.

Concourse heights were solved from three photographs together (`solves/concourse.json`). No photograph was held back, so nothing outside the solve tests it except ASCE's 100 ft from floor to glass, which it meets: column collars 6.6 ± 0.3 m, end girder 14.0 ± 0.4, underside of the crown 24.3 ± 0.6.

## Where sources disagreed, and the decision
- **Which end fell first.** The first guess was the Seventh Avenue front. The finding aid and the picture of June 1966 show it fell last. Model: stone, roofs and glass west of x = 147.5 end in 1965, bare steel stands that year, arcade and drives end in 1966, the front in 1967 (gone).
- **War-time blackout.** A later article says the skylights were tarred over. Photographs of August 1942 and 1962 show clear glass. Told in a claim, not drawn.
- **Ticket canopy.** "Late 1950s" in one text, 1956 in the article on its designer, which cites a magazine of October 1956. Drawn from 1956, hung on cables as HABS 5 shows.
- **Height.** Lidar 11.61 m, the drawings' railroad datum about 11.8 m. Used 11.7.
- **Colors.** The stone was pale in 1910 and dark with soot by 1962. The model keeps the early color in all years.

## Below the ground
Rail bed, platforms, exit concourse and stairs are drawn only under the building's own walls, and end with it. In fact they ran on under the streets and are still in use, much rebuilt.

## What still does not match, or is a guess
- HABS 5: a column of the south screen stands in the way of the model's view and not in the photograph's, so that camera is some way off its true place although its points agree.
- Waiting room on the axis: the model's gallery floor hides the near floor that the photograph shows.
- Which month the concourse glass went, and the date of the escalators (between 1914 and 1942; drawn from 1935).
- The inside of the office ranges is a guess. Clock figures and eagles are plain stand-ins; the wall maps are plain fields.
- Advertising, later shop fronts in the concourse, and the street lanterns are not drawn.
- Eighth Avenue: the feet of the tall windows still look slightly notched where the ledge meets them; the pilasters read weakly on the shaded sides.
- In the concourse some arches seem to stop in mid air, because the glass of the next bay hides their upper end. Floors there take a blue tint from the viewer's sky light.
- The statue niche by the great stair and the splayed lowest steps are missing; the canopy's sharp fold is drawn as a smooth ridge.

## Checks on the final build
`bldg validate`: 0 errors, 0 warnings. Overlaps 0, openings to the sky 0 (the builder's run). `bldg landscape` made after the final build; `bldg check --ground`: nothing floats, from 1906 to 1966. Under the walls the natural ground lies 2.4 m below to 1.2 m above the model's zero, 1.1 m below in the middle, as the land falls from Seventh Avenue. (The tool first gave no numbers and did not test the last 40 m by Seventh Avenue, because the building reaches past its finest grid. That was corrected and the check run again: nothing floats.) `bldg check-links`: 28 load; 24 Library of Congress pages refuse the checker (its public data links and pictures loaded); 1 needs a browser.

Code added: `src/bldg/blender/custom/new_york_penn_station.py` (the builder's generators for this station).
