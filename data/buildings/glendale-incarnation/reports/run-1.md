# Run 1: Incarnation Church, first model (2026-12-19)

Blender 5.3.1 (bpy module), `bldg build --timeline --building glendale-incarnation`. 44 sources, 59 claims, 47 parts.

## How it went
A first pass drawn from estimates looked like boxes; the maintainer was right to reject it. The photos had been
glanced at, not inspected. Rule 7 (full photo inspection) and `bldg inspect` came out of this run. The model was then
redone from full-resolution inspection of the photos below. Image downloads were refused in this session, so the
photos were inspected in a browser at full size, region by region, instead of with `bldg inspect`.

## Inspection lists (what each photo shows, and the sizes taken from it)
- spinelli_front_2014 (straight on, scale from the three double doors, about 0.034 m per pixel): low south block 5.2 m;
  pylons 3.4 m wide, 12.0 m tall, a thin cap slab and a score line under it, a sunk relief of six standing figures at
  9.0-10.5 m, a small window at about 1.4-2.1 m, a salmon base band; stepped inner strips beside the bay; the bay
  6.3 m wide, recessed; three lancets 3.05 m across from 4.63 to 10.36 m with thick salmon mullions; six carved square
  tiles each side; hood face from 10.46 m; low gable to 13.4 m with a cross to 14.6 m; inscription panel 3.26-4.29 m
  with green tiles at the ends; rosette frieze 2.5-3.26 m; three paired doors to 2.5 m with saints on the posts.
- santo_tower_2010 (from the north-east): the tower stands on a cream base block flush with the front; the shaft is
  directly above it; the base's north face has a door with a salmon frame and steps; a low block (about 5.9 m) with a
  salmon cap and a carved emblem stands west of it; window pairs on the north wall run about 7.4-10.2 m.
- spinelli_towertop_2014, spinelli_tower_2014: salmon corner piers with a stepped outer corner and course joints;
  a deep recess on each face, darker salmon at the top with a pierced grille of rings, cream below with a slit window;
  piers rise past a low parapet; a narrow green fin at the middle of each face.
- flickr_christmas_2014: the middle bay is deep and the gable juts over it as a hood with downlights; the inscription
  panel has a sloped top.
- spinelli_south_2015: west end lower and narrower with its own steeper gable and a round window; three low blocks on
  the south (west end wing, a taller wing with a shallow gabled parapet and three tall windows, a small annex); six
  window pairs, lancets about 0.4 m wide, about 7.2-10.4 m, in salmon frames; a coping along the wall top.
- santo_loftwide_2010, santo_nave_2010, santo_lanterns_2010, santo_aisle_2010: canted coffered ceiling with deep beams
  on brackets at each pier; pale panels; square tan piers with stems and green diamonds; low aisle ceilings with a lit
  cove; black iron lanterns with a stepped spire and three bowls; terrazzo with red and green aisle borders.

## Findings and changes
- generation error: the nave roof was a filled wedge whose flat underside at the eave hid the upper ceiling. Now a shell
  with gable walls at both ends.
- generation error: interior parts started at the walls' outer face and flickered through them. Moved to the inner faces.
- viewer: indoor lamps hung 6 m above eye level, too close under a 12 m ceiling; they now sit a third of the way up to
  `interior.ceiling` and dim under low ceilings (all buildings).
- source conflict: the county outline puts a 5.7 m square on the north side 4.2 m behind the front; the 2010 photo shows
  the tower over the front corner. The tower follows the photos; the bump is read as the low north block.

## Still off (next rounds)
- The sanctuary: the niche, curtains and Chi-Rho over the mosaic are flat; the west round window shows inside.
- Relief figures, carved tiles and door grilles read only from close by.
- The north wing, the transepts inside, the confessionals and the St. Joseph altar are not drawn from photos yet.
- All 44 sources are unchecked (`bldg check-links` not run this session).

## Round 3 (2026-12-20): sizes checked by overlays
The maintainer said the sizes were still wrong; they were. The photos were downloaded into the temporary scratch folder
(not the repo), inspected with `bldg inspect`, and every main size checked by laying a shot from the photo's own camera
over the photo (`bldg shot --overlay`).
- Front: read off a 10 px grid on the straight-on 2014 photo, scaled by the county outline's 19.6 m front (0.0386 m/px).
  Pylons 11.46 m (was 12.0), gable 12.78 m (13.4), tower parapet 23.5 m (26.5), base of the shaft 10.15 m, south block
  4.9 m (5.2), window 4.63-9.88 m, doors 2.08 m. The five front widths add up to the outline within 5 cm.
- Side: the 2008 photo's camera was solved with OpenCV from the tower and pylon corners (a 9.5 degree telephoto from
  about 160 m); window pairs back-projected onto the south wall fall at 16.6, 20.95 and 25.3 m: bays of 4.35 m (were
  5.12 m), eave 9.67 m (was 11.3). The 2015 view, fitted to those places, shows five nave pairs and one on the west
  block: the nave runs 14.7-39.0 m and the west block 0-14.7 m (was 8.3 m), with the same eave under a flatter roof.
- Inside: the 2010 nave photo's camera follows from the pier spacing (4.35 m again); the walls rise to about 9.1 m, the
  aisle ceilings to about 4.3 m, the paneling to about 2.4 m.
- viewer: the orbit controls lifted any camera looking up (they hold it 2 degrees above level), so shots from street
  photos were off; `api.look` now places the camera exactly. Source cameras may give `fov`.
- source conflict: the 2010 north-east photo (wide lens, HDR) fits a taller tower (26-27 m) best; the 2008 telephoto and
  the 2014 front agree on about 23.5 m, and that is kept. It fits the 10.15 m shaft base better than 11.3 m.
- Still off: the ceiling near the back reads a little low against the 2010 photo; the roof pitch (10 degrees) is a
  compromise with the 2008 roof band (about 7.5 degrees); the sanctuary and the north side are not overlay-checked yet.
