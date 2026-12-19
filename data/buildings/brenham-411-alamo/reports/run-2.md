# Run 2: the house is gone

- **Date:** 2026-12-15
- **Blender:** 5.2.0 LTS, headless, macOS
- **Commands:** from `src`: `bldg check-links`, `bldg validate`, `bldg build --timeline`, `bldg build --date 1888` (also 1930, 2007 and 2008), `bldg render`
- **Why:** the project owner could not find the house between 409 and 503 W Alamo in Street View, back to 2009.

## What the evidence shows
- The National Register file for 503 W Alamo places Bertha Reichardt Schuerenberg's family home immediately east of it. That is this house.
- The block map on HABS sheet 2 draws both neighbors. It was laid over the state's aerial photos, lined up on those two houses, which still stand.
- **1996:** a roof of the right shape fills the outline. **2008:** the outline is bare ground. **2010, 2012, 2015, 2018, 2022:** open lawn.
- 1981 is too blurred and 2004 too leafy to tell.
- The red roof just east of the lot in the newer photos is the neighbor, not this house.

## What changed
- New claim `c-gone`: gone between 1995 and 2008, `bracketed`. All 47 parts that were still standing now end in 2008, the first year a photo shows the house gone.
- The viewer's ruler ends in 2008 and the page opens on 2007. `bldg render` uses 2007 as the latest year.
- `bldg build --date 2008` answers "nothing is standing in 2008". The 1888 and 1930 builds are unchanged: every `shape_hash` is the same as in run 1.
- Notes on the closed-in porches now say why they end.

## Findings
1. `data gap`: The year the house went is not known, only the range. The model may keep it standing up to 12 years too long.
2. `data gap`: It is not known whether the house was demolished or moved. Web searches and two city preservation packets say nothing. The county appraisal district and city permits have not been tried.
3. `data gap`: The Street View link is listed as a photo, but the image did not load in an automated browser. No claim rests on it.
4. `validator miss`: Run 1 showed the house standing in 2026 with no evidence after 1995. An open question said so, but the model did not. No code rule can catch this.
