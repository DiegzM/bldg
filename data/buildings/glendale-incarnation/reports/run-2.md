# Run 2: Incarnation Church, rebuilt from all the witnesses (2026-12-20)

Blender 5.3.1 (bpy module), `bldg build --timeline --building glendale-incarnation`. 45 sources, 65 claims, 46 parts, 5.1 MB.
The old generator file, claims and parts were deleted and rebuilt under the slimmed `AGENTS.md` ("every source is a witness; none is the base"). Sources and identity were kept.

## Why run 1 was wrong
It took the county outline (18.9 m across) as the walls of the hull and bent the photos to fit it, so the front was not flush with the hull, the roof was 10 degrees over a 19 m span, and the west block ran 14.7 m from the outline's edge. Its overlays were chosen from views that hide depth (straight-on front, side) and its cameras absorbed the model's errors.

## What each source showed (new or re-read this run)
- `spinelli_front_2014` (straight-on, perspective-corrected): south block 3.33 m, pylons 2.8 m, bay 7.0 m, tower 4.4 m overlapping the north pylon by 0.7 m; pylons 11.2, bay 11.9, gable 12.6, tower cap 23.3 (0.0387 m/px from the outline's 19.64 m front). Its model camera is a distant narrow one, because the photo has parallel verticals; it witnesses sizes on the front plane, not depth.
- `cbl62_side_2008` (south-east, street level): the south pylon's south face rises past the nave eave in one plane with the nave wall (the hull is flush with the pylons); roof band 50 px; three window pairs, which are pairs 2-4 (the gap from the last to the pylon fits only that).
- `locke_southeast_2017` (new; south-east across Brand and Glenoaks): the same flushness, plainly: the lit pylon face and the nave wall to its left in one plane, the nave eave a little below the pylon top, the low block standing in front. Also the south side's west end, the three-window block and a doorway porch.
- `spinelli_south_2015` (high in the south-west): the sanctuary block's window pair lies on the nave's wall plane; its round window sits under its gable's peak (a block as wide as the hull); its south face is short (about 4.4-5 m) with the pair centered; the nave's west gable shows just above its roof; five nave pairs; roof band 51 px; the three-window block with a stepped parapet rising to a shallow gable, its west end just east of a tree; the annex and the tile lean-to beyond it.
- `spinelli_wide_2015` (town view, same day): the same, smaller; the tile lean-to over the south aisle's east part.
- `santo_tower_2010` (north-east, wide-angle HDR): the north side matches the south: window pairs high in the nave wall, the low block with the papal keys beside the tower, a lower aisle roof beyond it. Lens distortion too strong for a camera fit (residuals over 80 px).
- `flickr_christmas_2014`: the south pylon's south face runs back unbroken.
- 2010 interiors (`santo_*`): tall nave between pier lines, low flat aisle ceilings with a lit cove ledge, salmon strips with green diamonds up the clerestory to each beam, lanterns in line with the piers, the ceiling stepping down over the sanctuary, red seats in the transepts, confessional doors and paneling along the aisles, no windows in the aisles' outer walls; the nave photo is taken from behind the last pews with the ceiling straight above.
- `verge_rendering`: the same massing (clerestory over low aisles, corner tower) in an earlier Gothic dress.
- `glendale_pab2097_2024` (re-read): mostly one storey, loft over the narthex, confessionals line the nave, transepts either side of the altar, about 12,300 sq ft, 759 seats.
- `la_county_2017` (decoded to meters): front x 38.8-43.3 across 19.64 m; body 18.9 m; south bump x 7.3-26 out 4.7 m; north bump x 8.3-25.6 out 4.2 m; west end x 0-7.3 across 27 m; 11,334 sq ft. The parts added up below come to about 1,050 square meters, matching it.

## The building in words
A tall hull 12.6 m wide whose walls are flush with the two pylons' outer faces, running from the front back to x 10. Its east 24 m is the nave (walls about 9.5 m, a tile gable of about 15.5 degrees, five window pairs a side); its west 4.7 m is the sanctuary block (walls about 9.0 m, its own gable facing west with a round window, one pair a side). Along both sides of the nave, low aisles about 3 m wide under tile lean-tos; the front's low south block and the tower's base are their east ends. At the west end, low transepts fill the outline's bumps, each with a tall block over its east part (the south one with three tall windows under a gable parapet); one-storey rooms fill the rest of the west end. The tower stands at the north end of the front, flush with it.

## Where witnesses disagreed, and what was decided
- Outline vs hull: the outline is the hull plus the aisles. Followed the photos for the hull, the outline for the outer edges.
- Roof pitch: a rough angle estimate gave 20 degrees; the 2015 and 2008 overlays both rejected it (60 and 70 px against 51 and 50); 15.5 is drawn.
- Sanctuary length: round 1's 14.7 m block from the outline's edge disagreed with the 2015 view; the block is 4.7 m (x 10-14.7), the outline's west end one-storey rooms.
- South transept: the first build put a 6.5 m block over the whole bump; the 2015 overlay put its windows 14 m west of the photo's. Through the 2015 camera the photo's block spans x 16.6-28 on the bump's face and needs about 8 m; drawn x 16.5-26 (the outline's end), one storey west of it.
- Eave heights: the 2015 readings of the sanctuary's eave and windows disagree by about 0.5 m; the middle is drawn and logged.
- Narthex: a screen across the nave at x 35.2 blocked the 2010 nave view; the inner doors are drawn in the front's bay and the loft starts at x 37.

## Overlays at the end
- Front 2014: outlines sit on each other across the face.
- South-west 2015: roofs, gables, window pairs (within a few px), the three-window block and its windows, the tower all sit on the photo; the aisle lean-to east of the block overlaps the photo's lower annex.
- Side 2008: roof band, eave, tower and window pairs within about 20 px.
- South-east 2017: close, but its camera fit is weak (residuals up to 7 px, camera height off).
- Nave 2010: piers, aisles, ledge, lanterns, ceiling and reredos in place; the photo's ceiling is lighter.
- North-east 2010: no camera; checked by eye.

## Code
- `src/bldg/blender/custom/glendale_incarnation.py` rewritten: `inca_front`, `inca_tower`, `inca_block` (low blocks, hollow with passages, gable parapets, the keys emblem), `inca_clerestory` (clerestory over an arcade, pilasters, cove ledge), `inca_ceiling`, `inca_lanterns`, `inca_reredos`.
- `Shape.blender(obj, mat)` in `generators.py`: any Blender object (bmesh, modifiers, curves, booleans) can go into a part.
- Limits loosened: `bevel` up to 0.3 m, a part made in Blender's window up to 10 MB.

## Still uncertain
See `open_questions` in `building.json`: the north side west of the tower, the transept's east end, the 0.5 m eave disagreement, the rooms west of the sanctuary, 1952-2008 photos, the 1972-86 dates.
