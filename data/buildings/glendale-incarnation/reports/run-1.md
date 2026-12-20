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
