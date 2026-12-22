# Run 3: the tower top and the front, compared up close (2026-12-20)

Blender 5.2.0 LTS, `bldg build --timeline --building glendale-incarnation`. 45 sources, 77 claims, 48 parts, 4.85 MB (was 5.1 MB).
The person asked to delete the old front and tower generators and start them again, comparing the model up close with the photos. `inca_front` and `inca_tower` (and their helpers `_grille`, `_rosette`) were deleted and written again from the photos; the other generators were kept.

## How it was checked
Every front and tower photo was opened at full size (1024 px, the largest public size) and zoomed with labeled pixel grids. Model shots were laid over the photos with `bldg shot --overlay`: the straight-on front (2014), the tower from the north-east (2014), the tower top (2014), the doors (2010), the 2010 north-east view, and the 2017 south-east view.

## What each photo showed (new readings this run)
- `spinelli_front_2014` (straight-on, perspective-corrected; 509 px from the south block's corner to the tower's north face = 19.64 m, so 0.0386 m per pixel):
  - Widths: low block 3.4 m, south pylon 3.24 m, bay 6.48 m, north pylon 3.17 m.
  - Tower: its east face is 3.83 m wide. The 15 px pale strip left of it, above the pylons, is the tower's **south face**: the real camera stood south of the tower. Run 2 had counted that strip in the tower's width (4.4 m).
  - Gable: a true triangle, with upright ends from 11.2 to 11.55 m and its peak at 12.6 m. It is about 0.45 m wider than the bay on each side.
  - Over the bay: a plain solid face, flush with the pylons, from a soffit at 9.9 m (three lights) up into the gable. There is no IHS panel on it.
  - Window: from 4.1 to 9.6 m, three lancets 0.95 m wide.
  - Tiles: five a side (rows at 4.8 to 9.0 m), not six; also counted on `spinelli_frontup_2014` and `flickr_christmas_2014`.
  - Pylon windows: centered on each pylon, 0.8 to 1.6 m.
  - Figure panels: centered on each whole pylon, 8.2 to 9.75 m.
  - Tower:
    - Corner piers are 1.0 m and the recess between them 1.8 m.
    - The grille is 1.2 m wide, from 19.4 to 21.6 m, 3 cells across and 7 up; ringed crosses fill alternate cells, starting at the top left.
    - The recess is salmon from 18.4 m up and cream below.
    - The cap has a cream band (22.7-23.03 m), then a salmon slab 2.83 m wide up to 23.36 m.
    - Fins are 0.3 m wide, from 22.6 to 23.6 m.
    - The cross is 1.9 m tall to 25.25 m, with arms 1.4 m wide facing east.
    - Slits: on the shaft at 15.8-16.8 m and on the base block at 6.3-7.2 m.
- `spinelli_tower_2014` and `spinelli_towertop_2014`:
  - The corner piers are **pale pink**, not salmon. They step back on their outer faces near the top, with the last step the largest.
  - The cap's two layers are set in on the piers.
  - Each fin is a plain grey-green block standing out of the middle of a face, from the top of the recess to above the slab. Run 2 drew a cross-shaped green piece with white blocks.
  - The grille is terracotta in the recess's salmon, set deeper than the salmon face.
  - The cross's arms look about half as wide here as in the front photo, so the arms face east.
  - The broad face with the low slit is the east face, so the photo was taken from the north-east. Run 2's camera stood south-east.
- `santo_tower_2010`: a **door at the foot of the tower's north face**, in a salmon frame under a deep lintel, with two steps and green rails. Run 2's tower had no door. There is also a north slit at about 11.3-12.4 m.
- `santo_doors_2010` (straight on, scaled by the bay's 6.48 m):
  - Doors 2.15 m high in three pairs about 1.59 m wide, with 0.38 m posts and 0.48 m outer jambs, set about 0.45 m behind the pylons.
  - Under the inscription panel, a soffit with three lights; above the panel, a ledge on eight small salmon blocks.
  - The frieze ground and the saint posts are salmon; the roundels are about 0.29 m across on a 0.32 m spacing (run 2's overlapped).
- `spinelli_ihs_2014`: a salmon lintel with the IHS on a separate block, a soffit with a recessed light below it, and a wall corner. That does not fit the hood over the bay, where run 2 had it.

## Where witnesses disagreed, and what was decided
- **Tower width:** 4.4 m (run 2, from the same photo) against 3.83 m. The strip run 2 included is a side face, visible because the camera stood south of the tower. The face reads 3.83 m both by direct measure and from its parts: 1.0 + 1.8 + 1.0 in the front photo, and the same ratio in the tower top photo. The tower is now x 39.45-43.3, y 15.81-19.64, and the front overlay puts its edges on the photo's.
- **Pier color:** pale pink in sun, nearly salmon under cloud. The two are averaged (`c-color-tower-piers`).
- **IHS placement:** the front photo rules out the hood. It is drawn on the tower's north door lintel, as `guessed`, in its own part (`ihs-panel`).
- **Front band heights:** the doors photo and the front photo differ by 0.1-0.25 m. The front photo's values are used.

## What changed
- New `inca_front`:
  - The pylons have salmon figure panels, centered windows in salmon reveals, and copings.
  - Over the bay, a solid salmon face with its soffit lights, under a triangular gable with a ringed stone cross.
  - The window: lancets with grey glass and leading, salmon mullions, and five tiles a side.
  - The entrance: an inscription panel with lettering broken into words, a ledge on small blocks, and a lit soffit; a salmon frieze with five smaller roundels per door and triangles; salmon saint posts; outer jambs with small tiles; doors; steps and rails.
- New `inca_tower`:
  - Faces 3.85 m, with pale pink corner piers stepping back at 18.9, 20.1 and 22.6 m.
  - Recesses cream below and salmon above, with the grille set deeper.
  - A ledge, the cream band and the salmon slab.
  - Grey-green fins, a turned finial, and a cross with its arms facing east.
  - The north door with its frame, lintel, steps and rails, and slits per face.
- New parts:
  - `ihs-panel` (guessed placement).
  - `tower-west-slit` (guessed: no photo shows that face). These were kept apart so the tower itself stays `inferred`.
- Moved to meet the new tower and bay:
  - `north-low-block` now runs to the tower's west face (6.09 m long).
  - `loft` and `inner-doors` now span the bay's new width (y 6.64-13.12).
- Claims:
  - Rewritten: `c-front-sizes`, `c-front-look`, `c-front-window`, `c-tower-place`, `c-tower-look`, `c-tower-height` (23.36).
  - New: `c-gable`, `c-entrance`, `c-tower-sizes`, `c-tower-door`, `c-tower-west` (guessed), `c-ihs-place` (guessed), and the colors `c-color-salmon`, `c-color-deep-salmon`, `c-color-tower-piers`, `c-color-fins`, `c-color-crosses`, `c-color-glass`.
- Cameras: `spinelli_tower_2014` and `spinelli_towertop_2014` now stand north-east and east, set by eye (approximate).
- `shape_hash` changed only for `front`, `tower`, `north-low-block`, `loft` and `inner-doors`.

## What the overlays still show wrong
- **Front 2014:** the outlines sit on the photo, except the photo's tower south-face strip, which the near-orthographic camera cannot show. The lettering is word bands, not letters, and the figure panels are simple robed shapes.
- **Tower NE 2014:**
  - The arrangement matches.
  - Our finial is partly hidden behind the slab's front edge; the photo, taken from farther away, shows it whole.
  - The grille bars are thinner than the terracotta in the photo.
- **Tower top 2014:** the camera is rough. The top setback of the piers is larger in the photo than the model's 0.06 m.
- **Doors 2010:**
  - The door panes are rings, not the photo's close-packed round panes.
  - The wood is darker than in the HDR photo.
  - The step nosings (white rounded bars in the photo) are not drawn.
- **North-east 2010 (by eye):** the north door, the low block and the tower agree.
- **South-east 2017:** the stored camera from run 2 no longer lines up (the model sits small and to the right). It was not refit this run.

## Code
`src/bldg/blender/custom/glendale_incarnation.py`:
- `inca_front` and `inca_tower` were deleted and rewritten, along with the helpers `_grille` and `_rosette`.
- New helper: `_box`, which draws a box in face coordinates.

### Overlapping faces (after the run)
`bldg check --overlaps` found 163 pairs of faces that would flicker in the viewer. All are fixed: 0 remain.

What changed in the generators:
- Bands, frames and linings now stand on their wall or tuck 1 cm into it.
- `inca_block` has `hidden` (the stretches of a side covered by a neighbour). Its base band breaks at doors, and a hollow block's walls run 3 cm into the neighbour on the side left open.
- `inca_tower` has `bare` (a face hidden against another part, here S).

The data moves are 1–3 cm each, with a `build_note` on every part changed. No cited size changed. Walls at corners were shifted rather than shortened where a size is cited.

Things the check brought to light:
- The pylons' carved figures were hidden inside the old relief panel box. They show now, in sunk panels.
- The salmon strips and tiles of the door jambs are drawn inside the jamb blocks and cannot be seen. This is still open.
- The 2025 font stands where the last south-aisle pews are. This is still open.
- The clerestory window frames over the transepts sit behind the transepts' walls up to about 8 m: the transepts may be lower than drawn, or those windows may not exist. This is still open.

## Still uncertain
- The IHS's real place.
- The tower's west face.
- The exact pier step sizes.
- Cameras for the close tower photos.
- Whether the clerestory windows over the transepts exist, or whether the transepts are lower than drawn.
- The door jamb strips and tiles drawn inside the jambs.
- The font's place against the last south-aisle pews.

These are also in `open_questions` in `building.json`.
