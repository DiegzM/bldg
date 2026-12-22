# Run 5: rebuilt from scratch on a measured plan (2026-12-21)

The old generator file was deleted at the maintainer's request and a new one written without opening it. The plan now
comes from a sharp 2026 aerial, the heights from four outside photos solved together, and the inside from five inside
photos solved together. 36 components, 91 claims, 4 new sources (aerials of 2014, 2020, 2024 and 2026).

## What run 4 had wrong

- Five window bays instead of six.
- The south wing stood 3 m too far out, and the sanctuary was in the wrong place.
- The tower was about 1.6 m too short.
- The nave ceiling had a flat middle. The photos show a plain gable on rigid frames.

## What each source showed

- **air_2026, air_2024, air_2020, air_2014:** the plan: hull flush with the front pylons, sanctuary block, two wings
  beside the altar, side entries, aisles, the block beside the tower and the rooms round the back. No change in the
  roofs from 2014 to 2026. la_county_2017 agrees except at the south side entry (below).
- **spinelli_south_2015, spinelli_wide_2015:** the south side and the back: six window pairs, the wing's three saints'
  windows, the west gable with its round window and south slit, windows and a door in the back rooms.
- **locke_southeast_2017, cbl62_side_2008, cbl62_front_2008, santo_tower_2010:** heights of the pylons, gable and tower;
  the north block beside the tower.
- **spinelli_front_2014:** widths of the front and the look of its parts. Its heights are stretched (below).
- **santo_doors_2010, spinelli_frieze_2014, spinelli_frontup_2014:** the small inscription between two tiles, doors with
  packed round panes, the roundel frieze, four rails on the front steps.
- **spinelli_tower_2014, spinelli_towertop_2014:** the tower's crown, grilles, fins and cross.
- **santo_nave_2010, santo_loftwide_2010, santo_loft_2010, santo_loftside_2010, santo_sanctuary_2010:** frames, ceiling
  ribs, windows, stations, lanterns, pews, floor stripes and star, the opening and the sanctuary.
- **santo_doorway_2010:** the inner oak doors, glazed above; an independent check on the opening and the screen.
- **santo_aisle_2010, santo_southaisle_2010:** reeded piers with green stencils, confessional doors, stripes on both
  sides of each side aisle. The second one looks down the north aisle, in spite of its id.
- **santo_altar_2010, santo_reredos_2010, santo_tabernacle_2010:** the recess with V-shaped lines, marble frame, mosaic,
  crucifix, deep canopy with a gold star, back altar and tabernacle.
- **santo_altarview_2010:** the view back to the loft: clock, organ pipes each side of the window, red chairs.
- **santo_windows_2010:** Brigid, Patrick and Columba, drawn as plain robed shapes in the main colors.
- **glendale_pab2097_2024, parish_history:** confessionals, dates and changes.

## Where they disagreed, and what was decided

- **Nave floor.** The five inside photos, solved together as they are, put it at -0.95 to -1.08 m, about 1.3 m below the
  front platform. This run first followed them and drew steps down inside the doors. A visitor who has been inside then
  said the floor is level with the top of the front steps. It is now drawn so, at 0.3 m, with no steps down
  (`inferred`: a first-hand account without a link). Three tests:
  - The platform is at about 0.3 m in three of four front photos; the fourth, santo_tower_2010, disagrees.
  - A floor sloping down from the doors fits worse than either level floor (misfit 1149).
  - `bldg solve inside` (added after this run) settles it better. With no stretch, holding the floor at 0.3 m doubles the
    misfit (1740 against 889, floor free at -1.02 m). With one upright stretch shared by these photos, 0.3 m fits as
    well as any height (895 against 887), at a stretch of 14 percent. So the photos cannot tell the floor's height by
    themselves, and the visitor's word decides it. Nothing on their page says they were stretched.
- **Heights inside.** Those read from inside photos (sanctuary floor, screen, altars, loft, lanterns, paneling,
  confessionals) are corrected for a stretch of 12 percent, worked
  out by hand before `bldg solve` existed. The side beams and aisle ceilings are not: the aisle roofs outside
  limit them.
- **Front photo of 2014.** One meter is 25.7 px low down and 23 px high up, so it was straightened unevenly. Used for
  widths, not for the tower.
- **South side entry.** The photos read 0.4 to 0.8 m further south than the county outline. The outline is followed.
- **Tower cross.** Its top reads 29.4 to 29.7 m; 29.4 m is drawn.
- **Loft.** A first guess at the photographers' eye height (4.8 m) put them well behind the rail. The loft-side photo
  puts its camera at 5.5 m (now about 1.5 m above the loft floor), and the rail's edge falls on one line at x 37.5 m (37.7 m in the model), so the loft stays.

## Cameras

| Photo | Residual (px) | On a picture of | Label |
|---|---|---|---|
| santo_nave_2010 | 2.1 | 1024 x 680 | good |
| santo_sanctuary_2010 | 2.1 | 687 x 1023 | good |
| santo_loftside_2010 | 3.6 | 680 x 1024 | good |
| spinelli_wide_2015 | 1.3 | 1024 x 576 | rough: distance uncertain by 12 m of 143 m |
| spinelli_south_2015 | 3.7 | 1024 x 683 | rough |
| locke_southeast_2017 | 3.8 | 1024 x 683 | rough |
| santo_altar_2010 | 6.9 | 687 x 1024 | rough |
| santo_doorway_2010 | 4.6 | 1024 x 680 | good: eye height and lens bounded by hand |
| santo_loftwide_2010 | 6.4 | 1024 x 680 | rough |
| spinelli_front_2014 | 6.8 | 1024 x 701 | rough: photo unevenly stretched |
| cbl62_side_2008 | 7.6 | 1920 x 1414 | rough |
| santo_loft_2010 | 12.2 | 1024 x 789 | rough: lens bounded to keep the camera at the rail (9.9 free) |
| santo_tower_2010 | 14.6 | 680 x 1024 | rough |
| cbl62_front_2008 | 14.9 | 1920 x 2356 | rough |

The inside cameras are fitted mostly to the windows, frames and opening, so a small residual does not test the floor. In
their overlays the pews, side beams and lanterns stand clearly off the photo, which is the unsettled stretch above.

Most of these cameras are not independent of the model: eleven of the photos also set its sizes. The later fits of
spinelli_wide_2015, santo_doorway_2010 and santo_loftside_2010 were not used for sizes. All 14 overlays were looked at.
Fifteen other pictures (close-ups, narrow views, the 1948 rendering) have cameras set by eye. All but two were compared
side by side: the page of flickr_christmas_2014 refused the download, and the rendering shows a design that was not
built as drawn.

## Held-back photos

Solved again with `bldg solve` (`solves/outside.json`, `solves/inside.json`), each time leaving some photos out as a test.
The model was not changed to these results.

| Held back | Residual (px) | Typical error of a point | What it says alone |
|---|---|---|---|
| spinelli_wide_2015 | 1.4 | 0.12 m | window heads -0.25 m, sanctuary sills +0.33 m, tower top +0.69 m |
| spinelli_front_2014 | 6.6 | 0.08 m | pylons +0.10 m, gable +0.49 m, tower top -1.50 m (unevenly straightened) |
| santo_tower_2010 | 15.1 | 0.44 m | tower base +0.88 m, tower top -1.96 m (straightened) |
| santo_loftside_2010 (inside) | 4.5 | 0.09 m | side beams -0.13 m, ridge -0.55 m |

- Outside, the solve puts most heights within 0.2 m of the model and the tower top 0.35 m lower (25.1 m, not 25.4 m).
- Inside, it puts the side beams at 5.1 m, against 4.4 m drawn under the limit of the aisle roofs, and the screen's
  recess 0.4 to 0.5 m higher than drawn. Both are open.

## Checks

- `bldg validate`: ok. `bldg check --overlaps`: 0. `bldg check --closed`: 0.
- A denser closed test, 146 points in seven spaces, found 0 openings.
- Links: 48 of 49 load; tripadvisor_2020 refuses automated checks.

## Still wrong or simple

- The photos are strongly toned, so the inside colors are toned-down readings, not measurements.
- The saints, stations, statues, crucifix and pylon panels are plain shapes. The reeding of the piers is not modeled.
- The yard behind the church lies about 1 m below the sidewalk, which the viewer's flat floor hides from outside.

## Still uncertain

See `open_questions` in `building.json`. The main ones: whether the inside photos are stretched; the north side west of the
tower; the back wall; the place of the IHS lintel; the old font chapel and the font's place since 2025; the statues on
the side altars.
