# Source-aware distal arm warp scope, one independent opt-in (HOLD)

Base: exact current production `b33712c8facedd6fec6c865a086f899a95612d4a`;
main exporter blob `944f7672f2f6ef1de9509dda7c9a3454e5e9d83d`.
No main edit, merge, packaged asset, paid work or new dependency.
The selected single intervention addresses the verified source
misclassification in the existing neutral exporter, not the entire
arm shape, a new actor bind, new weights, arbitrary smoothing,
whole-body morphology, pose, cloth or rendering adoption. The
existing default/CLI stays exactly on the previous production path.

## Exact reason and scope

See one-pose cause audit
[`f77c46a8b79a26ea3dc8524be8d6e2096996f0be`](https://github.com/proofgauge/morphstage/blob/f77c46a8b79a26ea3dc8524be8d6e2096996f0be/docs/rest-arm-stage-causes-hold.md):
legacy coordinate-height-only hip/waist width warp moves the original
hand-dominant rows 79.65 mm in X because both hands in A-pose happen to
fall in the hip band. Exact old right-hand/right-leg crossing pairs
199 disappear on existing official raw bind in the same old control
pose. Native raw still has 247 arm-related intersections, so this
is not a complete rest-arm, hand or gait solution.

Official model [Body 4.0 documentation](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md),
read 2026-12-25 JST. Existing verified Body 4.0 source revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, weight SHA256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Official named left/right hand and forearm groups and full 64 control
weights are read locally without external fetch. Model has no trained
pose correctives; no official muscle/contact guarantee. Existing
fixture source quiet HOLD 004 remains untouched.

One fixed support: use official full source distal family (elbow,
hand, finger) weight sum. Apply fixed smoothstep from .20 to .85
(ours engineering containment, same transition convention as earlier
own research, not an anatomical measurement). Only source skin not
head. Reject if any supported vertex's dominant family is not
arm/elbow/hand, and require all official named hand and forearm rows
fully supported. Real support 7600 rows, 7384 full and 216 transition.
Official named distal groups 6736 all full. Only 36 upper-arm-dominant
rows per side enter support; no clavicle/shoulder/torso/leg/head/
ocular dominant material. This is intentionally **distal only**:
no arbitrary alteration of shoulder or upper body.

Apply to existing *raw-to-legacy-warp residual only*, not source
identity shape or direct new geometry:
- zero support: exact legacy result; full support: exact official
  raw-to-be-warped endpoint; transition: convex smoothstep blend.
- Existing raw body identity, all asset-neutral and endpoint source
  calculations still use the official model. Existing downstream
  relief offsets and slouch operation preserved, only the same
  declared distal material rows can differ. All 20 morph deltas
  outside scope retain exact bytes; the relevant 14 endpoint
  residuals inside scope can change.
- Compute legacy anatomy and all 10 corrective fields **before**
  the independent shape-only intervention; all unchanged, as are
  rig, joint positions/parents, skin weights, ocular bind, masks
  and parts. This isolates geometric effect, not a claim that old
  anatomy/correctives are perfectly calibrated to the scoped mesh.
  Recompute normals only for supported rows and preserve all
  others, exposing boundary strain rather than changing exterior
  parameters.

`research_distal_arm_warp=True` is a strictly typed explicit
experimental keyword on the exporter only, not wired to the
production CLI. All generated asset files remained in memory.

## Three real official exports, exact byte contracts

Production b337 vs candidate with flag False: every actual exported
file identical bytes, including body binary, GLB, rig/license/parts
and manifest. Candidate flag True: existing loader re-reads the
actual bytes from memory; 72 exact chunk layouts, all unchanged
except positions/normals and 14 affected distal morph chunks.
All 20 morph arrays outside support exactly unchanged. Whole
`posture_slouch` and five face morph arrays byte-identical.
All other chunks, including every anatomy field and the 10 existing
correctives, exact. The ocular extension [20,2,3] (480 bytes)
hash remains
`ba9c9da28584b0b2cf91b660b9fc2a47d4310ca9d1aef65a46d199a5fa3da9a9`.
Body JSON, parts.bin, rig.json and official license file exactly
unchanged. 36 real GLB buffer views, only the 16 scoped base and
morph position/normal views differ; unrelated binary and metadata
exact. No changes to default behavior.

Candidate full-protection neutral rows byte-identical official
source raw; maximum vector change from old 79.655 mm. No new
source shape or weights generated.

## Actual neutral bind and boundary limitation

Current b337 neutral full-skin strict triangle pairs 234 -> 234,
arm-related 0 -> 0; exact complete original pair set unchanged.
This does not establish a safe articulated pose. Scope boundary
144 fixed material edges: new/old lengths .666681–.954777, maximum
absolute edge-length change 3.049 mm. The smooth weight transition
does **not** imply spatial surface continuity or acceptable seam
strain; a 33.3% edge contraction is an explicit defect. Do not
integrate on the basis of neutral intersections alone.

## Reproduction

Three data-free helper regression functions passed in the local
read-only in-memory source overlay. The actual metric harness also
runs full production exporter and original loader on an in-memory
file sink, no private mesh writes. For actual old/new pose and
garment metrics it consumes the existing, exact separate research
checkout `f77c46a8b79a26ea3dc8524be8d6e2096996f0be` with the
previous static rest-arm pose. Main production source resolves first;
the absent research-specific modules come only from that fixed
checkout. Its critical source hashes are checked before use.

```sh
PYTHONPATH=OFFICIAL_GNM_SOURCE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/diagnose_distal_arm_warp_scope.py EXACT_B337_EXPORTER EXACT_HOLD_CHECKOUT OFFICIAL_GNM_WEIGHTS OFFICIAL_GNM_LICENSE VERIFIED_004
python -m pytest -q tests/test_distal_arm_warp_scope.py
```

No new source assets, source motion files, generated geometry or
images committed. Actual full same-pose and garment results below: **HOLD**, not a
merge proposal or acceptance.

## Actual same rest-arm condition on current main exports (finished)

The independent original 241-time-point lower-body solve is repeated
on each actual current main and new scoped pack, at the exact same
previous static quiet-reference arm rotations. Old/new both satisfy
the original weighted foot anchor, slip, floor, rated ROM, ankle
reconstruction, bone-length and ankle-jerk numerical checks; the
complete two per-side metric-report objects are **identical**.
Original route/root height is unchanged. At all 3 captured full
poses (0, 150, 240) the complete joint matrices and positions are
identical. No attempt to change the rest-arm angle, shoulder/elbow
interpretation, existing morphology state, bones, route or contact
phase to get a better answer.

The strict skin check below is one same articulated condition,
t=0, no baseline full-body crop or pixel judgement. Current main's
previous reviewed head geometry differs from the earlier legacy
pack; therefore use the new exact main baseline 688 total strict
pairs, not the earlier 704 legacy total. The arm-region previous
451 remains identical.

| Actual skin contact at same old rest-arm pose | Current b337 | Distal scope |
|---|---:|---:|
| All strict same-material non-adjacent noncoplanar skin crossing pairs |688|486|
| Arm-related pairs |451|249|
| Left arm/shoulder self-related family |50|50|
| Left arm / torso |61|61|
| Right arm/shoulder self-related family |48|48|
| Right arm / torso |90|90|
| Right hand / right leg |202|0|
| New arm or non-arm pairs introduced |–|0|

All 249 remaining arm pairs are the **same exact triangle IDs** as
baseline; all 202 removed all-body pairs are the right-hand/right-leg
class. Neutral and articulated results therefore isolate a real
targeted improvement without adding new skin crossings in these
two cases. The originally diagnosed 199 uncorrected-bind collisions
and 202 corrected actual-pose collisions are distinct stages;
do not replace these measured values with a false 199 claim on main.

The official raw/native 88 earlier still had 247 crossings. This
distal scope does not touch that separate shoulder/torso problem.
No physical balance, natural arm swing, whole-body motion, all-time
self-intersection, hand behavior or gait acceptance is proved.

### Actual existing clothes and fixed material sleeve checks at t=0

Same actual existing main sport/business garment source extraction,
skin layer and collision resolver; no extra wind, garment algorithm,
topology or collision thresholds altered. Existing test helper is
exact current `tests/test_cloth_collision.py` blob
`d5bb402c07198680c2b88a7916978883f4f24cf2`.
Actual skin/garment modules also exact current main
wardrobe/collide/motion/plant/sport_pattern/business_sleeve/lbs/gnm_io.

| Garment / same already failed rest-arm pose | Old outside/layer | New outside/layer | Strict body/top triangle crossings old -> new | Fixed-sleeve material topology |
|---|---|---|---:|---|
| Sport tee, .35 |pass both|pass both|737 -> 710|exact same|
| Business full sleeve, 1.0 |pass both|pass both|711 -> 711|**changed both sides**|

Sport tee's same 39 paths per sleeve, same source and index lists:
maximum path length change exact 0 m, projected cuff width change
exact 0 m, selected cuff boundary edge-sum change exact 0 m on both
sides. This is a relative improvement over the same previously
failed rest-arm geometry, not a garment claim for natural arm
movement. The top still intersects the actual body 710 times.
Long business sleeve source topology no longer matches left or right,
so fixed material length / width comparison explicitly **fails as
inapplicable** rather than matching different material points
or manufacturing a number. We must not call fixed-material support
preserved merely because the old source-gap and layer checks pass.

## Worst three remaining faults (worst first)

1. Existing shoulder/upper-arm/torso contact remains severe:
   249 strict arm-related intersections, same pair IDs. No safe
   anatomical rest-arm pose, hand motion, dynamic movement or
   natural walk/run. Removing all right-hand/right-leg intersections
   is valuable but insufficient.
2. Actual distal transition boundary material edges contract up to
   33.3% relative to old, maximum 3.049 mm. Fixed smooth weights
   in source-weight space are not yet a visually valid geometric/
   physically plausible transition around the elbow.
3. Garment contact remains unacceptable, 710/711 strict body/top
   pairs. Business source material topology changes; cannot affirm
   its unchanged sleeve length/width. Existing anatomy/corrective
   arrays are deliberately held exact for causal scope, not newly
   calibrated to the new arm body. Other anthropometric endpoints
   are not all individually pose/cloth tested; all their non-target
   bytes are protected but distal mesh behavior at the extremes
   remains unverified.

This is a strictly bounded real improvement to the source defect,
but **do not merge**. The opt-in remains a research-only export and
no production default is changed. Further work on continuous
material seams, pattern membership and true shoulder/torso
contact needs separate actual geometry and garment gates. No
artistic pass or claim of fully human-scale natural movement.

All exact local actual analyses (three full official exports, two
actual 241-tick probes, neutral + rest-pose strict skin, two garment
checks) completed exit 0 in the same read-only CPU environment.
Three source-free tests executed and passed. CPU workload about
three minutes, overall research/implementation/verification about
seven minutes (2026-12-25 JST). No new assets, paid services,
network downloads, source motion frames, or production/main changes.
