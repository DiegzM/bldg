# Run 4: rebuilt from scratch from every photo (2026-12-20)

The old generator file, all 77 claims and all 48 components were deleted at the maintainer's request; only the
sources, `building.json` and the reports were kept. The old generator code was not reused or opened. The model was
then rebuilt from the photos, the county outline and the parish texts: a new `src/bldg/blender/custom/glendale_incarnation.py`
(15 generators), 66 claims and 25 components.

## How it was checked

- Every photo was opened at full size and zoomed in parts. The two aerial images the maintainer supplied (2008
  colour-infrared at 50 cm, 1996 black-and-white infrared at 1 m) were looked at with raised contrast: they carry no
  scale or extent and the church cannot be picked out, so the roofs come from the high 2015 views instead.
- Cameras were fitted by least squares to points on known parts (roll fixed at 0) for spinelli_south_2015,
  cbl62_side_2008, locke_southeast_2017, cbl62_front_2008, spinelli_wide_2015, santo_sanctuary_2010 and
  santo_loftwide_2010. Two photos are perspective-corrected (upright verticals), so they were fitted as a level camera
  with the picture shifted: spinelli_front_2014 (eye level, about 36 m out) and santo_tower_2010. santo_nave_2010 and
  santo_altar_2010 were set by reasoning (axis, distance, known widths); the close photos have cameras set by eye.
- Where a fit could slide in depth (all points in nearly one plane), the eye height was taken from the vanishing
  point of the nave's long lines instead (santo_loftwide_2010: horizon row 360, eye 4.7 m).
- Two fitted cameras were used to triangulate the south transept's saints' windows.
- Every photo with a camera was overlaid on the model (high quality), and close side-by-sides were made of the front,
  the tower and the sanctuary.
- `bldg check --overlaps`: 0 pairs. Closure: 45 renders from inside (nave, sanctuary, both transepts, both aisles,
  the north block, the loft and the front bay; four directions and straight up) show no sky anywhere.

## What each source showed

Photos:
- spinelli_front_2014: the whole Brand front straight on, perspective-corrected: pylons, window bay with three lancets
  and bronze tiles, gabled hood with the ringed cross, lettered panel, frieze, three doors, the tower's east face.
  Main source for the front's heights and the tower's heights.
- spinelli_frontup_2014, flickr_christmas_2014: the front from the steps looking up; the hood's soffit lights, the
  depth of the window bay, the tower's south face.
- spinelli_frieze_2014, santo_doors_2010: the roundel frieze, the carved saints on the inner door posts, the doors with
  round-paned lights, the inscription.
- spinelli_ihs_2014: a carved IHS on a salmon lintel with a lit soffit; its place is not in any wider photo.
- spinelli_keys_2014: the papal arms (two-barred cross over crossed keys); located this run on the south pylon's
  south face, high up (9.15-10.45 m), from cbl62_front_2008.
- spinelli_tower_2014, spinelli_towertop_2014: the tower top: stepped corner piers, terracotta grilles with ringed
  crosses, lintel, collar, cream band, slab, the green fins and the cross.
- santo_tower_2010: the tower's east and north faces with the north door, the nave's north wall with its window
  pairs, and the low block west of the tower with a small relief panel and two small windows.
- cbl62_front_2008: the front from the south-east at street level; the south pylon's south face with the keys panel.
- cbl62_side_2008: the south side from Brand: tile roof band, the nave windows, the low south parts, a sunken yard.
- locke_southeast_2017: the south side, front and tower from the corner of Brand and Glenoaks.
- spinelli_south_2015: high view from the south-west: all roofs, the sanctuary block and its gable with the round
  window, the south transept's tall block with three windows, the aisles' heights, the west rooms.
- spinelli_wide_2015: the same side from farther away; confirms the transept's south face.
- santo_nave_2010, santo_loft_2010, santo_loftwide_2010, santo_loftside_2010, santo_doorway_2010: the nave: canted
  coffered ceiling on trusses, clerestory pairs, wood-faced piers with green stencils, lit cove ledges, the loft,
  the pews and the aisle runner.
- santo_sanctuary_2010, santo_altarview_2010: the opening into the sanctuary (narrower than the sanctuary, a steep
  timber-framed peak, peach returns, fleur tiles beside the peak); the view east from behind the altar.
- santo_altar_2010, santo_reredos_2010, santo_tabernacle_2010: the reredos: salmon screen, tall cream recess with
  a pointed top and grooved walls, dark marble frame, gold mosaic, crucifix, a thin canopy with a star on its
  underside, gold curtains, the back altar with Chi-Rho, alpha and omega, the tabernacle, white walls striped low down.
- santo_lanterns_2010: the iron lanterns close up: tall spire of four rods with looped cages, four large glowing bowls
  with dark domed caps on posts, a scrolled band.
- santo_aisle_2010, santo_southaisle_2010: the south aisle: narrow, flat-ceiled, confessional doors in the outer
  wall, the pier row.
- santo_windows_2010: the three saints' windows (Brigid, Patrick, Columba) in the south transept's south wall.
- verge_rendering: the architect's design: the same massing with a Gothic lantern spire and traceried window that
  were not built.
- parish_canfield, parish_hall_1928, parish_sisters: earlier buildings and a snapshot with the tower behind; not
  this model's geometry.

Maps, records and texts:
- la_county_2017: the roof outline GLEN59402; the plan follows it except where noted below.
- parish_history, wikipedia, pcad_6712, pcad_6713, pcad_6716, verge_wikipedia, alumni_school, tghs_tour, cvw_2026,
  glendale_pab2097_2024, tripadvisor_2020: the dates (1951-52), the architect, the 1972-86 changes (altar turned to
  the people, paneling, organ), the 2025 font move, the neighbouring parish buildings.

## The building in words

A tall clerestory hull 12.9 m wide (eave 10.35 m) runs west from the Brand front, flush with the front's two pylons,
which flank a deep window bay under a gabled hood. A square tower stands at the north-east corner (slab top 24.2 m,
cross to 26.1 m). Low tile-roofed or flat-topped aisles run along both sides. At the west end a lower sanctuary block
(eave 9.0 m) has its own gable with a round window. Transepts sit beside the altar, the south one with a tall block
carrying three saints' windows, and one-storey rooms (sacristies) wrap the west end. Inside: a canted coffered timber
ceiling on trusses, wood-faced square piers with green stencils, iron lanterns, a choir loft at the east end, a
peaked opening into the sanctuary, and a salmon screen with a tall cream recess holding the gold mosaic and crucifix.

## Where witnesses disagreed, and what was decided

- **The front photo's perspective.** spinelli_front_2014 is perspective-corrected. Its stored far camera only holds for
  the front plane; depth was judged with a level camera at the real distance (recipe in the source's note).
- **Nave eave.** Earlier readings gave 9.5-9.6 m; the fitted south view gives 10.35 m, and the 2008 side view agrees
  within 0.35 m after the change. 10.35 m drawn.
- **Tower top.** Raised from 23.9 to 24.18 m (slab) after the close overlays: the recesses stand farther from the
  camera than the piers. santo_tower_2010 reads the top about 0.8 m lower, but its fit uses points only up to 10 m and
  perspective correction changes the vertical scale; the 2014 readings are kept.
- **South transept beyond the outline.** Two fitted cameras put the saints' windows' face at y -7.4 m, 3.1 m beyond the
  outline's -4.3 m; spinelli_wide_2015 agrees. The photos are followed; the outline's small jog at y 22.47 m on the
  north was dropped.
- **Sanctuary opening height.** At the sanctuary's own scale the loft photos put the opening's peak at 10.8-11.5 m;
  the fitted outside view fixes the sanctuary roof (ridge about 10.8 m) and the nave roof (ridge about 12.1 m). The
  roofs were kept and the opening drawn as high as they allow (peak 10.6 m, sides 9.0 m); its width (10.2 m) and
  shape follow the photos.
- **The star over the mosaic.** First drawn on the recess wall; the straight-on photo shows no star there, and the
  close upward photo shows it on the underside of a canopy over the frame. Moved there.
- **The papal keys.** On the south pylon's south face, as cbl62_front_2008 shows; the north block's panel is a small
  plain relief panel.
- **The north block.** The outline puts its north face at y 20.77 m; the fitted 2010 view reads 20.23 m. Plan from the
  outline, heights from the photo (top 5.45 m instead of 5.9 m, panel centred about 4.5 m up).
- **Round window.** Drawn centred at 9.3 m; it lands about 1 m east of the photo in the fitted south view.
- **The cbl62_front_2008 fit.** Residuals up to 31 px at the cross top and the slits, likely the lens; heights follow the
  2014 photo.
- **Aerials.** The two supplied aerials give nothing measurable (see above); they contradict nothing drawn.

## What changed

Everything below is new this run.
- **Generators:** front, tower, hull with the west gable wall and the sanctuary opening, ceiling, sanctuary block,
  rooms, hollow low parts (transepts and aisles), floor, pews, lanterns, loft, reredos, altar, font and paneling.
- **Late fixes:**
  - the sanctuary opening narrowed and peaked, with peach returns, a timber frame and fleur tiles beside the peak;
  - the sanctuary ceiling made steep, and the screen made to follow it;
  - the canopy with the star on its underside;
  - lanterns redrawn from the close photo, their rods running up into the ceiling;
  - piers lightened;
  - the transepts' west walls closed above the rooms (there was a gap to the sky);
  - the north block lowered;
  - darker marble on the frame and the back altar.
- **Cameras:** stored for 29 photos (fitted or set as above); `view.shows` corrected for four interior photos whose
  descriptions did not match what they show.

## What the overlays still show wrong

- Interior colours: the photos are HDR (boosted); the model's walls read paler and the woodwork darker.
- The rough close cameras (frontup, frieze, ihs, doors, flickr_christmas, tower, towertop, lanterns, loftside, aisle)
  frame the right parts but do not line up edge for edge.
- The front pylons' carved figure panels are drawn as framed arcades, not figures.
- The tabernacle, crucifix, lanterns and stained glass are simplified; the saints' windows are plain blue.
- The sanctuary's peak sits lower in the loft views than in the photos (the conflict above).
- santo_altarview_2010: the photo shows the transepts open wide on both sides; the model's openings read narrower.

## Code

- `src/bldg/blender/custom/glendale_incarnation.py`, written from scratch: face helpers, walls with holes, windows,
  rings, stars, relief figures, the keys panel, outline helpers, and the 15 generators above.

### Overlapping faces (after the run)

`bldg check --overlaps`: 0.

## Still uncertain

See `open_questions` in `building.json`:
- the transept beyond the outline;
- the north side west of the tower (guessed);
- the sanctuary's inside heights against the roofs;
- the IHS panel's place;
- the font's place;
- the round window's offset;
- the sunken yard;
- the south aisle's taller middle block;
- the rooms' insides;
- the dates of the 1972-86 changes.
