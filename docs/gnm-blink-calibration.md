# GNM blink calibration: actual failure retained (design only)

The face-relief and eye-optics candidates expose real eye geometry and
material groups. Neither changes the older blink expression. The actual
official GNM Body 4.0 data at revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781` is the only model used for
these numerical diagnoses. No source-model substitution or additional
expression model/asset is introduced.

## Read-only same-pose expression study

Use the corrected actual athletic pack, same idle pose at t=0, identical
body morphs and exactly fixed portrait camera. Ignore the corneal shader
only for geometric skin aperture measurement. The old idle blink weight
is zero at t=0. The open aperture in one 15° view is left/right iris
138/133 visible pixels, sclera 346. Current exporter sets positive 2.6
in both eye-region PCA coefficients with suffix 001; peak blink actually
increases opening, not closing it. Both sign directions and the adjacent
actual eye PCA mode were tested without moving eye material or source
geometry.

| Official eye-region coefficients (000,001) on both sides | L/R iris, sclera at 15° | Shape concerns |
|---|---:|---|
| current (0,+2.6) | 160/148,507 | opens instead of closing |
| (0,-2.6) | 12/13,184 | 101 local edges >2×, two <0.25× |
| (-2.6,0) | 17/21,84 | incomplete closure, one >2× edge |
| (-2.6,-1.3) | 5/1,63 | one collapsed edge, four >2× |
| (-2,-2) | 5/1,78 | three collapsed edges, 45 >2× |
| (-3,-1) | 5/1,51 | two collapsed edges, three >2× |
| (-3,-2) | 5/1,45 | one collapsed edge, 39 >2× |
| (-3,-3) | 5/1,41 | six collapsed edges, 94 >2× |

These are actual geometry proxies, not rendered eyelid motion. All
sampled original eye-region expressions have zero deformation of the
official ocular interior/exterior and of the non-head region. The
numerically promising negative direction is therefore real, but
simple extreme parameter tuning leaves the sclera exposed and introduces
local edge deformation. **None of these tested blink candidates is
accepted.** Preserve the original branch until independently solved.
Do not conceal a failed aperture using shader opacity, moving eyeballs,
fake skin strips or invented eyes.

The original official skin triangle mesh is closed (no singly incident
boundary edges), so a simplistic “find eyelid hole boundary loop” method
is invalid. There are 608 source vertices in the genuine eye_sockets
group and explicit orbital/eye expression regions. These are the needed
source regions for a robust calibration.

## Proposed next experiment

- Use the official eye-socket and expression regions and actual visible
  lid margin where skin occludes the globe; do not guess a vertex ring
  from arbitrary image paint or replace the original eye model.
- Derive paired upper/lower lid target paths from actual neutral eyelid
  geometry and retain the original inner/outer canthi. Fit a constrained,
  regularized official eye-region expression basis response using
  physically plausible closure geometry, not a manual sign guess or
  unbounded PCA coefficients. Maintain the actual source ocular sphere.
- Gate closure at peak independently for each eye, monotonic aperture
  change through closing/opening, preservation of the genuine open state
  at weight 0, pose/shape tests, fixed-view side/front left/right,
  local edge/area/normal distortion, no new skin/globe intersection,
  and eyelid/canthus shape instead of only hiding iris pixels. Preserve
  other head controls and all non-head vertices. Inspect actual original
  rate motion and true blink/sleep behavior in both runtimes.
- Validate the known current “blink opens” direction explicitly. Use
  genuine official expression data only; don't fetch an incompatible
  separate head-model replacement or change the scope of the shape and
  material fixes. Retain current failed results and adopt a blink
  corrective only on all actual acceptance gates.
