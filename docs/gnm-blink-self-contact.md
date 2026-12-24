# GNM blink self-contact continuation (diagnostic only)

Status: **HOLD for production.** This branch is based on the cached posed-eye
prototype `c26c94345eb59d2f6e54fec99fea26bdc40bffb7`, not a change to the
renderer, asset pack, Studio runtime, or main. It uses the same verified official
GNM source and expression decoder, calibrated pack and fixed idle pose as the
prior experiments. No replacement model, eye movement, opacity, or exterior
geometry masking is used.

## Why the previous preview is not accepted

The prior radial cornea constraint and edge/area gates did not check skin vs
skin. With the athletic actor (symmetric official semantic sample 138, scale
1.0) we checked all 63,496 skin faces against the 7,580 faces touching the
actual eye-expression movable vertices. The criterion is strict nonadjacent
triangle intersection in both segment-to-interior directions, identical to
the reference `strict_crossing_pairs` predicate in proofgauge/morphstage
`415e1648668b7e29b7207ec0ff5c7cda50c45b70`,
`blender/lib/shape_fit.py` (blob
`9858409cebc01d1d5e2b2c1da531d83d0e75def5`). The local batch method uses a
complete 4mm grid, exact overlapping AABBs, canonical pair deduplication,
shared-vertex exclusion, and the same 1e-12 m^3 determinant/1e-6 segment and
barycentric strict-interior tests. Oversized boxes are scanned, not truncated.
Reference and batch lists agreed at the checked phases; lowering the
determinant threshold to 1e-15 for a separate sensitivity check gave the same
counts in this original path.

| normalized blink phase | original strict pairs | touch official socket on at least one face |
| --- | ---: | ---: |
| 0, .125, .25, .375, .5 | 0 | 0 |
| .625 | 7 | 7 |
| .75 | 28 | 28 |
| .875 | 75 | 70 |
| 1 | 337 | 187 |

At peak 150 pairs are outside the socket group on both faces. Of 337 pairs,
313 have opposite upper/lower nearest open socket path labels, 21 have an
ambiguous canthus label on at least one face, and 3 are both nearest lower.
This is a source-path proximity proxy, **not** a semantic claim about the
visible eyelid margin. Two peak pairs include a face not entirely classified
as orbital. The first crossing examples include 20223/57181 and 26758/62661.
No opening-frame crossings were found in this scope. These results disqualify
the old full-closing preview despite its projected cornea disappearance.

## Contact prototypes

A moving separating-axis/full-face Jacobi projection reduced the peak
337 -> 0 (0.67024mm largest correction, strict edge/area and radial pass) but
left crossings at .625 (3) and .75 (11); at peak the front projection retained
one cornea pixel per eye. Reject that independent method. Choosing persistent
separating planes from the preceding noncrossing geometry and projecting only
violating support vertices instead achieved 7 -> 0 at .625 (0.07644mm),
28 -> 0 at .75 (0.32934mm). An isolated jump from .5 straight to peak did
reduce 337 -> 0, but three triangle areas remained below the earlier .15
ratio gate; maximum displacement 2.231mm. It is also rejected.

The new **continuation** diagnostic advances sequential normalized phases.
The previous corrected minus raw displacement initializes the next phase,
without accumulating root or camera transforms. For each newly crossing
pair the previous valid geometry defines a separating axis and order. The
persistent pair is locally projected with a 5 micrometre numerical clearance,
and the existing actual ocular radial, edge and area constraints are
reapplied. Every step is checked on the full scoped skin and failed steps are
not accepted. No change to the earlier strict shape constraints (edge
ratios .25..2, face areas .15..3, radial error <= 1e-7m, exact non-eye)
has been made. The source shell and both eyes remain invariant.

Athletic, sample 138 scale 1: eight successive phases .5625..1 all checked
zero strict self-intersection pairs and shape/radial violations, exact
non-eye coordinates. At peak the additional continuation correction was
0.79203mm, edge ratio min .29997, area min .19413. Actual scoped projected
cornea at -15, 0, +15 degrees is zero pixels on both sides.

Tall, sample 104: same eight-point continuation passed strict self-cross,
shape and radial gates at all tested scales below. Residual peak visible
cornea remains; no complete blink claim. Scaling alone does not solve it.

| source amplitude | maximum peak correction mm | -15 degrees | front | +15 degrees |
| --- | ---: | --- | --- | --- |
| 1.15 | 1.09580 | 3 / 2 | 1 / 5 | 0 / 3 |
| 1.20 | 1.32363 | 0 / 0 | 1 / 1 | 0 / 1 |
| 1.25 | 1.35555 | 0 / 0 | 1 / 1 | 0 / 0 |

The 1.25 value stays within the official typical +/-3 coefficient bound
(peak about 2.964). An alternative symmetric sample 138 at scale 1 on tall
also passed those sparse geometry gates but was less closed at peak
(9/8, 10/9, 5/11). These are experiments, not a reason to substitute
undocumented arbitrary eye shapes.

## Dense cache and actual motion

The new diagnostic constructs 17 equally spaced continuation keys and
PCHIP-interpolates their **additional corrections** on top of the earlier
validated raw cache. Every requested phase independently repeats local
constraint projection against the preceding verified key, then checks the
strict-pair/shape/ocular/other-vertex gates. Interpolation alone is not
considered safe.

Actual athletic, 61 equally spaced phases:
- 17/17 continuation keys passed.
- Raw correction interpolation alone failed 20/61 shape/radial checks
  (maximum strict self-cross count zero).
- 61/61 after local re-projection passed strict pairs, shape/radial and
  non-eye exact checks; maximum additional adjustment .021073mm.
- Maximum step/second difference .182802/.078251mm, versus original cached
  .169537/.058552mm at the same normalized sampling. Motion is not claimed
  identical or realtime. Maximum re-projection iterations one.
- Same-process exact diagnostic median 2.077 seconds, p95 3.278 seconds
  per sampled phase, with all-skin pair check. Offline only.
- Peak actual projected cornea remains 0/0 at all three views.
Actual tall, sample 104 scale 1.25, 61 equally spaced phases:
- 17/17 keys and 61/61 final sampled geometry gates passed.
- Correction interpolation alone failed 22/61, with up to 6 self-crossing
  pairs; per-phase re-projection removed the sampled crossings.
- Maximum additional adjustment .027933mm, one maximum local re-projection
  iteration; non-eye coordinates unchanged.
- Maximum step .181177mm unchanged from the original cache, but second
  difference increased from .032917 to .099237mm. This is a temporal
  quality warning, not accepted natural animation.
- Actual peak projected cornea -15/front/+15 degrees 0/0, 1/1, 0/0.
  Therefore the complete closure sample gate fails for tall. No preview
  export is approved by the helper.
- Exact diagnostic median 3.357 seconds, p95 10.741 seconds under a different
  CPU load; not a direct cross-actor performance comparison.

The backed-up exact script's baseline-only path was additionally executed
in memory from its connector-read source and actual verified pack, exit
0: all 9 original phase counts and classification reproduced. This is not
a formal checkout/CI result.

## Reproduce (local verified official files only)

Use an existing official source checkout, weights, expression decoder and
calibrated exported pack. No download, raw binary or official model data is
added by this branch. Example:

```sh
PYTHONPATH=/path/to/official/gnm/source OPENBLAS_NUM_THREADS=1 \
  python tools/diagnose_gnm_blink_self_contact.py \
  --weights /path/to/gnm_body.npz \
  --decoder /path/to/expression_decoder_model.npz \
  --asset-dir /path/to/calibrated/assets/gnm \
  --actor athletic --candidate 138 --scale 1 --phase 0 .25 .5 .75 1
```

Use `--baseline-only` for the original self-cross diagnosis, or
`--sparse-only` for key-only evaluation (not a dense preview gate). The
script reports the prior cache gate, self-contact key and dense results.
Via `runpy.run_path(..., run_name="__main__")`, the diagnostic fixture exposes
`preview_base`, `self_contact_preview_delta(phase)`, and
`check_render_coordinates(posed)`. The preview function refuses a run
without the dense geometry and peak visible-closure sample gates. The
returned vector is posed float64 in the same Y-up fixture; do not apply an
old blink as well. Match the exact actor/pose before applying, and recheck
actual renderer rounded coordinates with the third function. It reports
strict-pair and determinant-sensitivity lists, shape gate, ocular radial
error and non-eye changes. The latter test is not optional for a rounded
rendered geometry claim.

These strict checks do not cover contact exactly at shared edges or vertices,
coplanar overlap, containment, continuous swept collision between samples,
blink under gaze/pose changes, facial animation combinations, full
Blender/Studio solver parity, other actors, anatomical validity or
photorealism. Real edited geometry/animation has not been adopted. The
existing prior failure evidence is retained and no production assets or
workflow are changed.
