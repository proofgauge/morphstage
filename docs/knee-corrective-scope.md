# Scope only the exporter-authored knee muscle proxy

Narrow exporter correction; no change to animation pose, locomotion,
IK, reach/jerk thresholds, GNM rigid/skin transforms, cloth algorithms,
ocular contract, or the official source assets. Independent actual
source and regression evidence, 2026-12-25 JST.

## Source and reason

The knee proxy is authored normal-direction deformation, not trained
GNM Body pose corrections. In `tools/export_gnm.py` the old
`flex_knee_l/r` arrays combine quadriceps (9 mm) and calf (6 mm)
anatomy-field bulges. The calf field's rounded segment radius extends
beyond the ankle and causes distal foot/heel surface motion under knee
flex even when its world ankle and toe rotations are fixed.

Official fixed GNM Body 4.0 source
[69a73d4](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781),
verified archive SHA256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
The official [preview disclaimer](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/docs/body/index.html#L70-L80)
and actual loaded model agree: no trained pose-correctives regressor.
The official model does have 64 control joints / 88 deformation joints
with helpers. The candidate does not alter either. Direct fixed-source
four joints × left/right 30° test demonstrated no official corrective
offsets and confirmed pure ankle-weighted marker tracking under knee
rotation. See [complete direct source audit](https://github.com/proofgauge/morphstage/blob/72bd26fa4a61439a641b53ce508f441f55f90cb8/docs/knee-corrective-locality.md).

This patch multiplies only the two authored knee arrays at export by a
same-side official **full** leg+knee control weight smooth support and
a distal shank-coordinate taper (ours 0.50 to 0.75 of knee-to-ankle
length). It is a geometric mask for the existing proxy, not an
inferred biological or measured muscle simulation. No world floor
threshold or pose-dependent support-selection is used; no existing
corrective amplitude/normal direction increases. All other arrays
stay unchanged. The active knee peak is maintained, unrelated
ankle/toe-weighted rows no longer receive the proxy.
A future source with trained correctives is rejected, not silently
suppressed or reinterpreted.

Numeric hardening validates inputs, subtracts coordinates in float64,
rejects unrepresentable/overflowed/nonfinite intermediates, and only
then safely preserves the old representable finite float32 axis
rounding. Malformed extreme finite inputs may not silently leave the
old proxy unmasked. See
[hardening and byte-identical check](https://github.com/proofgauge/morphstage/blob/cd848e5e62f92924a4613a13973d761a01ee55f8/docs/knee-corrective-numeric-domain.md).

## Exact current-main comparison

Based on current main `6dbea3ac5936777a7155c223e513bf612f831d08`
including PR25's fresh-export default ocular extension.
Executed the **actual** original/current and candidate exporter
functions with the same verified official source and official LICENSE,
with a memory-only output sink, no generated asset file writes or uploads.
On the same CPU/local environment:

- All six normal export output paths and manifests retain the same layout.
  The body binary's **72 chunks differ only** in
  `corr_flex_knee_l` and `corr_flex_knee_r` (all other bytes including
  alignment padding exact). Both knee arrays remain active. Actual
  left/right old geometric foot-mask proxy nonzero rows fall to 0.
- All eight other corrective arrays, all morphs, bind joints, full rig
  metadata, material masks, skin weights/indices, neutral geometry,
  anatomy metadata, parts.bin, body.json, rig.json and license bytes
  are preserved exactly relative to that current-main export.
- Ocular default unchanged: `eyeBindDeltas` shape [20,2,3], 480 bytes,
  SHA256 `ba9c9da28584b0b2cf91b660b9fc2a47d4310ca9d1aef65a46d199a5fa3da9a9`,
  exactly equal between fresh old and candidate export. Explicit
  legacy/no-ocular mode and all PR25 code stay untouched.
- GLB: 36 buffer views; only the two knee target views (28,29) differ.
  All other raw bytes including padding and JSON metadata are exact
  except the corresponding two target accessor min/max values.
- Current fresh export differs from the earlier real-lab pack in
  prior head/body morph/other geometry revisions. For both knee
  arrays, old-to-old and scoped-to-scoped comparison to that prior
  pack has exactly zero numerical change; difference of 549 signed
  zero components per scoped array only. This is **not** a claim
  that the older pack equals all of current main.

Original exact current exporter and candidate source files differ only
in the two import alternatives and one narrow export hook. No workflow,
schema, Studio code, motion, gait, pose, route, cloth or runtime code
is changed. No raw GNM asset or derived pack is checked into this PR.

## Evidence and limitations

- 6 asset-independent scope/hardening tests pass locally.
  Added real verified-pack test ensures an active knee proxy remains
  and the actual existing left/right foot masks have exactly zero
  knee-proxy leakage. Existing current-main CI already exports
  authorized fixed official assets, runs full existing Python/Studio
  and generated-asset checks; no new CI workflow/package or paid service.
- Previous exact older verified-pack actual scope experiment:
  [source audit and unchanged 241-tick one-step gates](https://github.com/proofgauge/morphstage/blob/72bd26fa4a61439a641b53ce508f441f55f90cb8/docs/knee-corrective-locality.md).
  Actual prior foot mask leaked in 531 / 548 rows at peak 4.175/4.256mm
  and fell to zero; 241 authored-step feet floor gaps at nm scale
  instead of 0.355/0.375mm penetration. **That authored step and subsequent
  height/twist/pose research are not included here.**
- [Actual long wardrobe regression](https://github.com/proofgauge/morphstage/blob/c96d534f1a2d9f05786be7014ce4dc3d127eb26e/docs/knee-scope-wardrobe-regression.md):
  old17/17 and scoped17/17, all original three garment/body/layer assertion
  functions completed on both prior packs, process exit0. Existing
  pure motion/plant15/15 and collision-convergence25/25 also passed.
  Those results apply to that checked older runtime; the current-main
  fresh export's normal CI is a separate required gate. Total older
  verified wardrobe CPU wall time about80 min under concurrent load;
  fresh in-memory current exports about5.4/5.1s.

Worst remaining faults (not masked by this narrow change):
1. Actual natural movement/physical balance and toe ROM still unresolved.
   No gait or visual acceptance is claimed.
2. The old authored muscle bulge is a geometry heuristic, not a trained or
   anatomical tissue deformation; local image quality requires further review.
3. Official helper deformation behavior and other unrelated runtime
   differences are outside this change.

No production merger, raw asset publication, new dependency or weakening
of any test. Existing branch/CI and independent review decide adoption.
