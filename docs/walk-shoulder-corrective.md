# Isolated shoulder rest-corrective experiment

**Diagnostic branch only, not adopted or a learned anatomical corrective.**
The arm-only experiment substantially lowers the A-pose and adds true
reciprocal swing, but visible front renders still show a swollen/partly
open shoulder and sleeve. The actual GNM shoulder blends have steep local
weight gradients. The old arm-only motion produces real edge stretching
and triangle distortion; simply lowering the clavicle, raising the
clavicle, smoothing existing weights or dual-quaternion skinning did not
resolve the problem. These failed alternatives are not included.

## Bounded, anatomically localized existing rest-space path

Do not edit the official GNM pack, joint hierarchy, bone lengths, raw
weights/indices, existing pose presets, authored controls or other clips.
The actual shoulder/clavicle joint transform and the original arm-only
bone transforms remain identical. Root, torso, legs, ground planting,
other body vertices and old hair/wardrobe paths stay unchanged.

Seed from actual left/right shoulder blend joint weights (914 official
source vertices); expand only two connected source-topology rings still
within the corresponding shoulder/upper-arm zone, preserving pinned
exterior vertices. Exact current pack has 1,247 movable skin source
vertices of 37,105. Starting from the actual actor's existing morphed
rest and pose-corrective weights, apply bounded Jacobi corrections to
source edge lengths, signed triangle area on the uncorrected posed
normal (avoid reversal), and triangle corner angles. These are surface
strain constraints, **not** empirical human tissue measurements.
Transfer the deterministic local correction into rest space via the actual
per-source weighted affine skin matrix inverse. Existing GNM raise-arm
corrective peaks near 7.3 mm; limit the new corrective to 7.5 mm in actual
rest space. No thresholds are relaxed to obtain a result. The numerical
strain objective merely reduces extreme deformation; it does not
constitute acceptance. The solver rejects ill-conditioned inverses,
nonfinite geometry or disagreement with actual skinning. Corrected skin
outside the source neighborhood is exactly unchanged.

Wardrobe: build the original garment cut from the original rest positions,
then add the same delta to each corresponding source-linked garment
position, preserving exact source and triangle indices and using the same
existing skinning, weather and collision functions. Reject unlinked or
inconsistent wardrobe sources in the explicit experiment rather than
guessing their displacement. Verify actual affine displacement and full
body skin/plant correspondence; no automatic change to ordinary scene
calls. The older top shell uses geometric rest cutoffs; the visible bare
shoulder from that cut may be a separate garment-design defect. This
corrective does **not** arbitrarily fill that coverage gap and does not
fix hair, wrist silhouette, legacy foot motion, drape or other clips.

## Actual numerical evidence (read-only official GNM pack)

Same parent-approved muscular sport-set actor and 8° thorax arm splay.
The final exact combined edge, signed-area and angle solver's dense trace
of 26 evenly spaced phase samples shows:

| Worst metric | Arm-only | Shoulder corrective |
|---|---:|---:|
| Edges >2× (38,501 audited; 0 tiny excluded) | 65 | 0 |
| Max edge ratio | 5.258 | 1.971 |
| Max absolute edge stretch | 14.44 mm | 12.11 mm |
| Triangles >3× area (25,752 audited; 0 tiny excluded) | 86 | 0 |
| Max triangle area ratio | 7.408 | 2.961 |
| Reversed triangles relative to arm-only | 0 | 0 |
| P99 triangle corner-angle error | 23.00° | 21.70° |
| Max corner-angle error | 76.43° | 73.28° |

All 26 pass the edge/area/reversal gate, but **14/26 fail the strict same-phase
angular nonregression** gate: index 8–19, 21, 22. Do not mistake maxima pooled
across phases for per-phase improvement. The exact repeated-time solve
produced byte-identical rest correction, body and report. Max source
reskin mismatch 3.84e-7 m, reported wall-time median 2.53 seconds per
solve under concurrent workload (not an isolated CPU benchmark).

Neutral-shape eight samples remove extreme edge/area collapse/stretch
and normal reversals, but the P99 angle-error metric can still be
slightly worse. Higher-weight eight samples still have five >2× edges,
three >3× area triangles and max angle error worsening (78.96°→93.22°).
**General GNM morphology acceptance fails.** Do not increase deformation
cap or change the acceptance gate merely to solve high-weight actors.

A predecessor edge/unsigned-area solver (not this final matrix/angle
version) had no extreme edge/area counts in the muscular 26-sample
trace, but max angle regressed and neutral reversal occurred. It passed
the existing full body/garment clearance tests four phases, with exact
root/joints/rotations and per-pose garment source/triangle topology,
body skin match within 1.2e-7 m and mapped shell displacement within
3.4e-7 m. Narrow strict nonadjacent shoulder-local triangle interior
crossings (no coplanar/tangent claims) were 0 across those four phases
for legacy, arm-only and corrected body. These predecessor results are
not evidence for a new code version. Final exact combined solver at full-body phases 0 and .25 reproduced
actual body/garment clearance/layer passes, identical world joints,
rotations and root, exact per-pose garment source/triangle topology,
708/707 shoulder source offsets in top (0 bottom), shell displacement
error <=3.46e-7 m and full-body skin error <=1.20e-7 m. Both also pass
same-phase angle and edge/area checks. The final exact separate shoulder
strict triangle-interior crossing diagnostic (2,749 affected source skin
triangles, nonincident pairs, excluding tangent/coplanar contact) at
phases 0/.25/.5/.75 reports old/arm-only/corrected 0/0/0 in each sample.
These are narrow actual-sample checks, not full-body all-motion guarantee.
The final exact dense trace is recorded above. The current test file preserves
high-weight and any angular failure rather than weakening thresholds.

There is no claim of whole-body or cloth all-triangle collision
guarantee, physically learned tissue response, GNM wide-pose validation,
browser implementation or visual quality. The renderer remains an
explicit diagnostic, with CPU cost to be measured before any adoption.

## Reproduce matched diagnostics

Use official local GNM assets and the same single-character scene,
CPU renderer, 24 FPS, outfit, lighting and fixed **world** camera as the
arm-only comparison. If source-linked and original controls are not
compatible, the command rejects them. Compare from identical initial
state and do not overwrite either output. For example:

```bash
MORPHSTAGE_PREVIEW_VARIANT=arm MORPHSTAGE_PREVIEW_ARM_SPLAY=8 blender -b -P blender/preview_arm_walk.py -- scene24.json --out arm-fixed
MORPHSTAGE_PREVIEW_VARIANT=shoulder MORPHSTAGE_PREVIEW_ARM_SPLAY=8 blender -b -P blender/preview_arm_walk.py -- scene24.json --out shoulder-fixed
```

An already installed standalone bpy Python may invoke the same script.
Set the identical optional `MORPHSTAGE_PREVIEW_TARGET_Z` on both runs.
Same `MORPHSTAGE_PREVIEW_FIXED_CAMERA` log coordinates required.
The new `MORPHSTAGE_SHOULDER_PREVIEW_FRAME` logs compare each frame's
actual source, raw/corrected strain, angular nonregression,
skin correspondence and wardrobe transform. Any failing gate remains
visible, not silently accepted. No external assets, model, audio,
API, paid service or production workflow changes.

Before any adoption: independent full-body and garment mesh geometry,
actual motion and shoulder/cuff silhouette (not just stills), varied
morphs and source topology, arbitrary seek correctness, Python/TS
equivalent implementation, CPU performance and all existing tests.
