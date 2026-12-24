# Local source-geodesic distal warp transition, one opt-in (HOLD)

Exact latest production base `b33712c8facedd6fec6c865a086f899a95612d4a`.
Independent branch; no main integration, asset regeneration in
production, new dependency or paid work. The prior weight-only
scope `ed00c919d107dbff87e270a75f3179f7776d396b` stays separate:
it removed 202 right-hand/right-leg intersections without any new
pairs, but its outer boundary material shortened by 33.33% and
shoulder/torso/cloth remained HOLD. See
[previous exact evidence](https://github.com/proofgauge/morphstage/blob/ed00c919d107dbff87e270a75f3179f7776d396b/docs/distal-arm-warp-scope-hold.md).
No new wrist/shoulder/elbow rotation or alternate pose. This is one
source-space transition intervention, not a width sweep or shape
reconstruction.

## One physical-length source graph transition

Official Body 4.0 source revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`,
weights SHA256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
[Official body model topology and rig, limitations](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md)
read 2026-12-25 JST; raw neutral topology and official full
skinning-weight semantics are the existing authorized inputs.
No trained Body 4.0 pose correctives or real clothing model
is claimed. No official/raw data published.

Prespecified single width `0.06 m` (ours engineering length, selected
before any result, not a clinical measurement). Retain the exact
previous full distal core, including every official named hand and
forearm row. Take multi-source shortest path distance on the actual
immutable official neutral triangle **edge graph** (not Euclidean
nearby limbs). Paths are admitted only through skin, non-head,
dominant full official arm/elbow/hand/finger family. Source graph
edges use actual neutral material lengths. For d from the fixed
core and normalized u=d/.06, use `alpha=1-3u²+2u³` over
0<=d<.06; alpha=0 at/after .06, alpha=1 on exact core. This is
C1 in the scalar distance (zero derivative at each endpoint), not
a proof that the discrete geodesic field or deformed mesh is globally
C1. Reject if actual shortest-path fade intersects the non-arm
anatomical boundary or fails to include the old scope.

Actual source graph:
- Core unchanged 7,384; eligible 9,636; support 7,809; transition
  425 (old support 7,600 and transition 216). Only 209 new rows,
  all eligible arm-dominant source materials, no non-arm dominant
  support.
- Minimum source-graph distance from core to forbidden material
  boundary 225.64 mm; margin outside fade 165.64 mm.
  Entire old weighted support within 36.99 mm of core, and max new
  supported graph distance 59.95 mm.
- All previous fully protected source materials exact, including
  original named hand/forearm groups.

Apply only the existing raw→legacy warp residual through the new
scalar scope, with previous old exporter endpoint-offset formulation
and old anatomy/correctives retained. No arbitrary skin shape edit,
weight or bind change. No production flag change:
`research_distal_arm_warp=True` remains isolated opt-in; false/CLI
produces the exact original pack.

## Actual official exports and material geometry

Three full exact exports against existing b337 plus false/true
candidate: all actual default files byte identical.
Candidate true retains 72 chunk layout and all positions/normals/
20 morph row bytes outside the new permitted scope, all 10
correctives, anatomy arrays, weights, rig, parts/license, body
manifest byte-identical. Ocular [20,2,3] 480-byte SHA256
`ba9c9da28584b0b2cf91b660b9fc2a47d4310ca9d1aef65a46d199a5fa3da9a9`
unchanged. GLB 36 views same layout; changed only positions,
normals and 14 distal source morph deltas, non-target view binary
and metadata exact. Whole slouch and five face morphs exact.
Actual full-protected source neutral bytes exact raw.

**Do not judge only the newly relocated outer boundary.** Reconstruct
the exact old weight-scope neutral result on the same b337 source
using its independently saved raw-to-warp arithmetic. Its old
outer boundary length metrics exactly reproduce earlier results.
Then define fixed common union of all material edges touching
either old or new transition or outer boundary: 1,423 edges.
Measure both interventions on **the same** edge indices versus
both b337 legacy neutral and official raw neutral geometry.
All 1,423 common edges are manifold with nondegenerate adjacent
face normals in this comparison.

| Material result | Prior weight scope | New 60 mm geodesic scope |
|---|---:|---:|
| Outer boundary edge count (own boundary) |144|151|
| Own outer boundary min edge length ratio vs b337 |.666681|.918268|
| Own boundary max absolute length change |3.049 mm|.945 mm|
| Own boundary max abs relative length change |33.33%|8.17%|
| Common 1423 edges min ratio vs b337 |.122480|.646465|
| Common max relative deviation vs b337 |87.75%|35.35%|
| Common p95 relative deviation vs b337 |39.73%|28.45%|
| Common max absolute length delta vs b337 |8.643 mm|5.267 mm|
| Common min ratio vs official raw |.128513|.680922|
| Common max relative deviation vs raw |87.15%|31.91%|
| Common p95 relative deviation vs raw |34.96%|24.62%|
| Common max absolute length delta vs raw |8.014 mm|4.643 mm|
| Common dihedral abs-deviation to raw p95 |18.457°|3.956°|
| Common dihedral abs-deviation to raw max |42.197°|8.037°|

Original b337 common-edge dihedral deviation to raw is 1.595°
p95 and 2.933° max. New transition is materially smoother than
prior weight blending in the fixed common edge set, not simply
moved inward to fool the outer boundary metric. But it retains
significant local shortening / shape discontinuity versus both
legacy and raw. These are geometric measurements, not a physical
cloth strain or hidden threshold. No material continuity acceptance
is claimed.

Neutral strict whole-skin crossings on exact old/new actual main
exports: 234 -> 234 all; arm 0 -> 0. Every original neutral pair
ID preserved, zero new/removed. This is not articulated
acceptance.

## Reproducibility

This branch runs actual current main exporter and loader against
in-memory file sinks. Candidate True never writes an asset into the
checkout or invokes the production CLI. Data-free tests (existing
3 + new 2 geodesic graph/fail-closed functions) passed directly.
Exact existing frozen rest-arm research checkout
`f77c46a8b79a26ea3dc8524be8d6e2096996f0be` is only a
mathematical/contact diagnostic dependency, checked by Git blob.
Use same authorized official code/weights/license and original
HOLD 004 only as before.

```sh
PYTHONPATH=OFFICIAL_GNM_SOURCE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/diagnose_distal_arm_warp_scope.py EXACT_B337_EXPORTER EXACT_HOLD_CHECKOUT OFFICIAL_GNM_WEIGHTS OFFICIAL_GNM_LICENSE VERIFIED_004
python -m pytest -q tests/test_distal_arm_warp_scope.py
```

Actual same-rest-arm and clothing checks completed; final results follow.

## Actual same rest-arm condition and garments (complete)

Both old/new actual 241-tick lower gate reports pass with complete
per-side metric objects exact, identical root height, and identical
full joint position/rotation arrays at ticks 0,150,240. Same original
authored time, lower solver, source quiet arm rotations and bones;
no new pose angle.

| Actual strict skin pairs t=0 | Current b337 | Geodesic candidate |
|---|---:|---:|
| All body pairs |688|486|
| Arm-related |451|249|
| Left arm/shoulder family |50|50|
| Left arm/torso |61|61|
| Right arm/shoulder family |48|48|
| Right arm/torso |90|90|
| Right hand/right leg |202|0|

Exactly 202 pair IDs removed, all right-hand/right-leg; zero
new pair IDs in whole body. All 249 remaining arm pair IDs
are baseline pairs (and exactly the same class/pair result as
the preceding distal weight-only scope, which likewise removed
only the same 202). No new neutral skin crossing; this is a
useful simultaneous actual shape, contact and seam-improvement
result, **not** a full safe arm pose.

| Actual clothes at same failed rest-arm t=0 | Current main | Geodesic result |
|---|---|---|
| Sport .35: old outside/layer |pass both|pass both|
| Sport exact body/top strict triangle crossing count |737|710|
| Sport same 39 material paths per sleeve, topology |baseline|exact same|
| Sport max sleeve path delta, cuff projected width delta, selected boundary edge sum delta |baseline|exact 0 each side|
| Business 1.0: existing outside/layer |pass both|pass both|
| Business exact body/top strict triangle crossing count |711|711|
| Business left/right fixed material topology |baseline|both changed|

Thus previous bounded sport material lengths and widths are retained,
but the actual shirt still intersects the body; business long sleeve
material path/width comparison is not permitted because the material
source sets differ. No new clothing solver or material-ID reassignment,
and no claim of length invariance for business. Current main and
prior experimental weight scope's exact garment outcomes are
reproduced by the geodesic case. Existing source-clearance checks alone
are not proof of flesh/garment triangle clearance.

## Worst three faults, worst first (HOLD)

1. Same 249 remaining shoulder/upper-arm/torso crossings, and
   actual mixed skin/top 710/711 crossings; the body still cannot
   safely assume this static reference posture. Natural arm swing,
   anatomical shoulder motion and walking remain unaccepted.
2. Boundary shortening improves substantially, and common 1,423
   edges also improve, but a material edge in the common interior
   set still contracts by 35.35% vs legacy neutral / 31.91% vs
   official raw. Deviation from raw dihedral remains as high as
   8.04 degrees. Not a physically acceptable seam guarantee; do not
   select solely by 8.17% outer edge result.
3. Business source material topology changes, so there is no
   matched path length/cuff width proof in long sleeves. Only one
   neutral actor and the previous fixed static arm pose are studied;
   body-profile, raised arms, hand articulation, temporal wind and
   arm swing are not covered. The remaining legacy anatomy/pose
   correction fields were intentionally not changed.

All three full exports, source graph geometry, old/new material
comparison, 241-tick whole numeric pair, neutral/rest-arm body
strict intersections and both actual garment tests completed
exit 0. Five source-free regression test functions all pass.
Approximately three minutes CPU and six minutes research/
implementation/verification (2026-12-25 JST), no new paid service
or package. The improvement to known defects is preserved on
this independent branch, but **no merge or production adoption**.
