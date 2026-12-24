# Continuous sport-tee material cut

Independent candidate based on the material-wind candidate
`92cce1fa90ca85133b3b039a5839e3caacdf171f`. It does not replace the
physics solver, the joint pack or trunk and does not change a body vertex.
The accepted production model does not yet include these prerequisites.

## Defect and rejected approaches

The existing sport top chooses or rejects *whole faces* by their mean
height. The authored waist cutoff is 941.081 mm in the neutral pack, but
the 80 source corners of the resulting border range from 930.043 to
951.169 mm. On this parent’s actual .36 s front close-up, the fabric edge
and its cast shadow show a visibly torn row of teeth. In particular,
their heights are not a material response to a gust.

- A cut confined to the old shell at 951.369 mm removed the teeth but
  shortened the average shirt by around 10 mm. Rejected.
- Sliding the original boundary vertices along estimated material
  tangents kept mean height but reversed 15 actual posed faces. Rejected.

The new cut evaluates the *existing* `hip + .45*(spine_1-hip)` rule
**in** the neutral shirt cells. A narrow support patch uses only skin
connectivity on the existing waist ring. Each missing reference corner
rides the shorts with the local upper-minus-lower displacement of four
shared material neighbours (neutral inverse-distance-squared weights:
our interpolation assumption, not garment measurements). The new waist
is a single closed loop. Each crossed edge has one fixed interpolation
fraction, independent of pose, morph and wind. Upper surfaces receive
no uniform smoothing and the body and physical shirt/shorts are untouched.
Unused support rows are removed from the render mesh. Legacy packs and
other garments stay on their previous path.

On the short-sleeve pack, 27 reference corners, 70 source cells and
131 cut points suffice. There are 89 newly exposed triangles. Both
Blender mesh creation/frame update and Studio apply the cut *after*
the existing full collision and placement pipeline. Neutral data can
be reused; current garment positions never enter the topology cache.

## Observed scope

- The prior eight zero-wind shapes/poses and three real wind snapshots were
  checked locally with the official, hash-verified GNM Body 4.0 pack.
  No face reversals or new strict self, body or shorts crossings. Across
  the newly exposed triangles no new 8-mm body or 6-mm underlayer deficits,
  tested not just at 428 samples per pose but by both vertex/triangle
  directions and all nine edge-pair distances. Existing deficits elsewhere
  in the old physical shirt are not claimed to be repaired.
- Athletic walk preset .36 s: contour vertical high-frequency excursion
  (p95, distance-weighted linear neighbour prediction) fell 21.852→0.285 mm.
  Same pose strong wind: 25.628→1.300 mm. Raised arms in strong wind:
  23.831→1.403 mm. Weighted mean vertical waist position changed by
  -0.360, -0.733 and -0.719 mm respectively.
- **What “same length” means:** the physical material mesh, all its
  rest/posed edge lengths, skin and collision output are unchanged. The
  *displayed* path through a serrated border necessarily differs: its
  full perimeter in the default snapshot changes 1877.245→1393.441 mm.
  Projected XZ outline length changes 1458.521→1387.361 mm as the teeth
  are removed. Do not report that visible perimeter is byte-identical.
- Four sleeve settings (0, .22, .55, 1): Python and Studio produce
  byte-identical compact triangle indices and compact positions on
  identical deterministic material values fed through the real local
  pack. The parent engines have historical wind/pose differences; this
  does not establish identical live final poses between engines.
- Blender 5.3.1 actual build/update at 0/.125/.25/.375 s: the same shirt
  object retained exact new mesh coordinates and triangle order, with
  unchanged physical top and exact existing lower garment.

## Ordered motion and shape stress

25 consecutive samples at 24 fps (0.0–1.0 s), with a single evolving
wind and plant state, athletic walk, strength .8, gust .35, turbulence
.25, direction 40°. All 25 poses had zero strict crossings, winding
reversals and added 8/6-mm body/lower triangle-distance deficits.
The 89 newly exposed faces were checked against actual triangles:
1,325 body and 9,970 lower triangle pairs survived the distance AABB
culls. All other pairs were bounded outside their check radius.
Old contour p95 teeth ranged 21.875–25.887 mm; new 0.342–1.172 mm.
The weighted mean height shifted -0.731 to -0.336 mm. This is a sequence
of checked frames, not swept continuous collision detection between them.
At .36 s, separate strong-wind broad-muscular and full short-heavy
states passed the same local new-panel gates without declaring those
complete bodies or outfits free of pre-existing issues. Smallest
positive cut face in the eight zero states: 0.00124 mm². Sliver triangles
are a potential issue for downstream remeshing, even without inversions.
No new motion solver or filtering hides old gait issues.

The change from the physical-wind parent to the implementation affects
only Python's scene mesh hookup, Studio's displayed Humanoid and their
new cut helpers, diagnostics, docs and tests. The underlying physical
Python/Studio wardrobe, collision, wind and character files are
identical Git blobs; no acceptance threshold was modified.

The unchanged physical-parent diagnostics were also rerun independently in
full on the cut candidate. All eight waist-fit cases passed their rest and
posed strict pair, signed sample, strain, perimeter and raster gates.
Across all eight the largest old/new *physical* perimeter difference in
the parent fit comparison was 0.01099 mm. Eight still-air poses matched
all physical rows of the previous waist-fit source exactly. In the three
parent wind cases, new triangle crossings and newly deficient samples
were zero. Body-clearance deficits outside the repaired change cannot
be called solved: original→fitted totals were 0→0, 50→46, 55→53.
Nine additional Python regressions for the original fit, legacy/collar
and wind also passed. Across the 25-frame display comparison the largest
change to a single step in average edge height was 0.332 mm; this does not
certify physical gait or gust realism. See [numeric evidence](qa/sport-continuous-hem-results.json).

## Visual review and limits

In four matched 1200×900 CPU Blender renders (old/cut × front/side,
24 samples; actual four-render elapsed 7 min 22.7 s), both silhouettes
lose the sawtooth shadow. In the front view the right and
central teeth and their sawtooth shadow disappear. The bottom edge
still rises and falls in a broad curve; it is not a horizontal trim
painted over the image.
[Source reference: Met Costume Institute, cotton shirt 1985.375.28](https://www.metmuseum.org/art/collection/search/109396),
viewed 2026-12-25 JST: its lower contour stays connected as the front
takes broad shallow folds. A stationary asymmetric shirt on a dress
form is a reference for edge continuity, not a source of sportswear
dimensions or a dynamic test. No museum photo/texture was copied.
[WSU Extension, garment construction and hems](https://wpcdn.web.wsu.edu/extension/uploads/sites/74/2021/07/pnw197.Measuring-Up.pdf#page=4)
provides a separate garment-finish reference.

Worst remaining faults, in order:
1. The area above the waist still swells into a broad smooth band,
   rather than resolving into believable local fabric folds.
2. The border has little apparent folded thickness and the surface
   remains too uniform. A small dark fold/crease at the left front
   and coarse side contour remain visible.
3. Correct interpolation is not cloth simulation: real acceleration,
   knee contact, settling after gusts and long-take temporal realism
   have not been visually verified. No blind artistic pass or full
   portrait/wardrobe realism claim.

## Reproduce on the existing free CPU/official-pack environment

```sh
python -m pytest tests/test_sport_continuous_hem.py
python tools/diagnose_sport_continuous_hem.py --suite all
node tools/diagnose_sport_continuous_hem_studio.cjs
python tools/preview_sport_continuous_hem.py --out local-review/hem
cd packages/studio
npm run typecheck
npm test -- tests/sport-continuous-hem.test.ts
```

The preview needs the existing bpy-enabled Python installation. Keep
model assets and QA render exports local unless otherwise authorized.
No dependency or workflow changes.
