# Run 4: inside, the entrance hall, the chapels and the chandeliers

- Date: 2026-12-19. Blender 5.3.1 (the `bpy` module, headless). Viewer checked in headless Chrome, Inside view.
- Commands: `bldg validate`, `bldg build --timeline`, `bldg kit`, with `--building pasadena-st-andrews`; `bldg build --timeline --building brenham-411-alamo` for the regression.
- New references from the maintainer, each opened and recorded with its date and where it was taken from (`view.model`):

| Source | Date | How the date is known | Where in the model |
|---|---|---|---|
| `yelp_hall` | 2016/2026 | shows the hall after the 2016 restoration; the Yelp page was not found | entrance hall, from its south end looking north |
| `hall_vaults_2025` | before 2025-05-10 | upload time in the file address | entrance hall vaults, from below |
| `perez_chapel_altar` | not known | no page or caption found | a side chapel; which one is not known |
| `dianablog_nave_2015` | before 2015-08 | WordPress upload folder 2015/07 | nave, looking east to the wall under the choir loft |

## What changed
| Part | Evidence | Level |
|---|---|---|
| Entrance hall: five groin-vault bays with patterned arches and corbels, gilded painted vaults | Yelp and Squarespace photos | documented; bay count inferred; the painting is a generic stand-in pattern |
| Entrance hall: marbleized walls, red dado, light stone floor, lantern sconces, hanging lanterns, door frames | Yelp photo | documented; tones inferred |
| Nave chandeliers: chain, cage lantern, two rings of candle arms, white globe | 2015 photo | documented; the real scrollwork is finer |
| East wall under the choir loft: pilasters, bands, a dentil cornice, door frames, a pediment over the middle door | 2015 photo | documented |
| Side chapels: altarpieces with yellow marble columns, an attic of colonnettes, a pediment, a gold niche; tabernacles | Joe Perez photo | documented for one chapel, guessed for the other four |
| North-west wing: hollow, with a warm, plain chapel inside (plaster, beams, pews, altarpiece, chandeliers, sconces) | the maintainer's account | guessed; the shell outside is unchanged |
| Ridge tiles | follow from the documented clay-tile roofs | inferred (was guessed, which ghosted whole roofs in the viewer) |

## New in the kit
Generators `vault`, `room`, `chandelier`, `sconces`, `aedicule`; surfaces `faux-marble`, `stencil`, `mosaic`; a `dome` item and a shared column helper; the `bldg kit` command. Sources gain `date`, `date_basis`, `author`, `publisher` and `view.model`.

## Photo match
| What differs | Label | Done |
|---|---|---|
| Hall vault painting is a generic scroll, not the real design | data gap | by rule: no copying of the real painting |
| Hall oculi and the white pedimented door frames on one side are not modeled | data gap | left |
| Chandeliers are smaller and plainer than the real ironwork | generation error | left; budget |
| The nave entrance-wall frieze panels (cross, monogram) are not modeled | data gap | left: specific emblems |
| North-west chapel is unlit in the viewer: the indoor lamps only cover the nave | generation error | left |

Checks: validate 0 errors (1 known warning). 133 parts, 0 build warnings. `timeline.glb` 8.4 MB, about 151,000 triangles, 273 primitives: at the budget, a third of it in the chandeliers. Brenham builds, 53 parts. Unit tests OK.
