# Opt-in finite triangle diagnostic acceleration (exact measured decision parity)

2026-12-25 JST; parent b055524bd4228aab26761a9c1f0f4a2fa5fc4177.
Research-only CPU acceleration of the existing explicit diagnostic.
No modification to the scalar reference, older 8/6/14mm checks,
body, pose, clothing, workflow, renderer, main, or dependencies.
No raw geometry upload and no added cost. This is not a collision
solver, a production validation step, or a material/visual pass.

## Exact comparison contract

The scalar source (parent) remains independent and untouched.
An optional separate module uses:

- A sorted active-interval sweep, choosing the obstacle axis of
  largest extent, with the **identical** outward-expanded boxes,
  inclusive three-axis overlap predicate, selected scope and
  original pair IDs. A query's max need not grow monotonically:
  previously entered obstacles are filtered by the exact old XYZ
  condition, expired ones cannot intersect later min bounds.
  No candidate count/size caps; self pairs remain canonical
  unordered distinct IDs. The result is a complete candidate
  list; the algorithm is not an exact collision predicate on
  arbitrary geometric inputs.
- Vectorized float64 primitive evaluation in 2,048-pair batches:
  the same directed strict edge/face intersection tests, both
  directions of VF distance, all nine EE distance candidates.
  Poorly conditioned, near-parallel, coplanar/near-boundary,
  shared topology, and near-clearance comparisons are dispatched
  to the original scalar `classify`. The stricter dispatch
  margins are **not acceptance tolerances**. The old 8mm/6mm
  checks, source-shell 14mm check, 0.01mm numerical uncertainty
  band, and 1nm near-contact classification remain unchanged.
  No broadcast of a different body's normals, no vertex exclusion,
  no approximation or smoothing as a substitute for contact.
- Every scalar-vs-fast pair key and every discrete classification
  (contact kind, clearance category, shared topology, counts
  of strict and boundary primitive witnesses) must match exactly.
  The numeric distance comparison is at most 1e-12m difference,
  not a promise of bit-identical floats or a physical tolerance.
  No omitted uncertain case is accepted. The wider real fixture
  proved every individual pair's decision parity. This remains
  floating geometry, not an all-input exact arithmetic certificate.

Controls include the original parent positive/negative finite
cross, near-coplanar/boundary/duplicate/degenerate/coordinate
precision and threshold-band cases, 340 cross and 360 canonical
same-mesh broadphase pairs against exhaustive AABB and scalar
oracles, nonmonotone query maxima, permutations, nine adverse
classification cases, and 1000 additional scaled, planar offset,
near-zero tilt and degenerate pair cases. The 1,000-pair stress
set dispatched 750 to scalar, 250 regular; all discrete
decisions and witnesses exact, max gap difference 1.11e-16m.
The regular 340-pair set matched all decisions with one fallback.
No speed guarantee for adversarial scenes or whole models.
The standalone controls (including the appended stress-only test)
exit 0; actual benchmark has the identical core executable functions.

A subsequent [input and fallback hardening](finite-triangle-fast-hardening.md)
retains these original measurements and adds exact, bit-for-bit fast-to-fast
readback of all four actual queries, including the wide region. It does not
repeat the expensive scalar-wide benchmark or claim that the clothing passes.

## Genuine raised sports sleeve fixture

Use the exact fixed prior 1d97152 C/B/D 135° right-arm athletic
trial at .36 seconds; authorized official Body4.0 source hash
262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353,
D corrective hash 3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a.
No new source parameters, learned deformation, dynamic pose or
garment adjustment. The old body and layer point gates both PASS.
Small prior witness scope uses six actual incident triangles.
Wider scope is **all 1,101** corresponding right proximal source
sleeve rows in progress <= .32, including protected path vertices,
and all **2,264 incident** top triangles versus all **63,496 actual
skin** faces. The band is the predeclared parent source region, not
chosen by the result. Top full geometry has 14,674 faces. No new
face selection based on failures.

| Actual comparison | Pair IDs | All discrete decisions | Max gap delta (m) |
|---|---:|---|---:|
| Six faces pre vs skin | 323 | exact | 3.47e-18 |
| Six faces final vs skin | 517 | exact | 6.94e-18 |
| Six faces final vs top/self | 239 | exact | 3.47e-18 |
| All 2264 proximal incident faces final vs skin | **27738** | **exact** | **1.388e-17** |

Of the 239 small self pairs, 63 shared-topology cases followed
scalar, preserving expected-contact/unresolved counts. In the
wider body query all 27,738 regular cases used the batched path
and every result matched the separately executed old scalar
reference. This compares full pair key identity, not just totals.
The 280 actual strict body-crossing pair IDs are retained in
the numeric record (geometry coordinates are not published).
99 distinct garment faces and 122 distinct skin faces participate
in those 280 pairs. Three most involved garment face IDs by
count in this fixed region: 11837 (17), 11840 (11), 4508 (9).
The independently measured earlier wider sleeve incident subset
(e06ce50 branch) found the same 280 intersections and 3,579
8mm deficits before its failed candidate, consistent with this
complete selected proximal band (including fixed paths).

**Measured existing failures:** 280 strict finite skin/cloth
crossing pairs (560 directed strict witnesses), 3,579 body pairs
below 8mm, 39 pairs in the unchanged 0.01mm uncertainty band,
24,120 pair separations above the upper band. The 39 are not
counted as clear. Strict and deficit counts overlap; do not add
them. This quantifies actual existing contacts, not a number of
persons, dynamic events or a garment quality pass. Legacy point
tests PASS/PASS despite these finite violations.

## Isolated CPU and RSS measurement

Scalar and fast were run in separate Linux forked children on
the same already prepared read-only actual arrays, one thread
of NumPy BLAS. CPU process time and elapsed time measured at
audit entrance/exit, excluding GNM fixture preparation;
ru_maxrss recorded before and after, KiB, excluding later pipe
serialization. Another worker may share the cloud CPU and
parent memory differs slightly between sequential forks. No
hardware-independent or realtime claim.

| Query | CPU scalar → fast s | Elapsed scalar → fast s | Peak additional RSS KiB scalar → fast |
|---|---:|---:|---:|
| six pre body, 323 | 2.502 → .477 | 4.253 → 1.028 | 10740 → 11136 |
| six final body, 517 | 6.919 → .256 | 9.278 → .433 | 10600 → 10988 |
| six final self, 239 | 1.018 → .291 | 1.094 → .291 | 3988 → 4328 |
| whole proximal band, 27738 | **259.449 → 3.878** | **306.401 → 4.030** | **19060 → 24900** |

Wide final body broadphase 16.387 → 3.377s elapsed, narrowphase
289.878 → .549s elapsed. CPU ratio 66.907 and elapsed ratio
76.033 **in this one actual paired run**, not guaranteed
throughput. Absolute peak process RSS 484868 → 494872KiB
(an increase of about 9.8MiB), including the inherited large
fixture and approximately 4MiB different initial parent RSS;
additional peak increase 5840KiB. Counts and all decisions
identical. No arbitrary small per-query speed marketing: the
six-face pre broadphase itself grew from .155 to .921 seconds
because the sweep setup dominates a tiny query; the total
still improved. Shared-topology-heavy scopes can have more
scalar fallback and slower speed. The wide benchmark completed
exit 0, as did controls, with no production code changes.

## Three largest remaining faults, independent of acceleration

1. Real sleeve clearance still fails: 280 strict body pairs,
   3,579 finite 8mm deficits, 39 unresolved bands within this
   one proximal region alone. Prior unsupported high elevation
   shoulder skin itself had 119 new crossings. We did not fix
   or conceal the source anatomy.
2. Material silhouette and local integrity remain unaccepted:
   the prior exact raised fixture preserves long track proxies
   but 43.695× maximum local edge stretch and +4.19mm major root
   widening; the only relaxation candidate worsened widening and
   finite self-crossings. A fast contact measurement is not
   a fabric model.
3. Scope and contract remain limited: one static body/cloth pose,
   small self scope only, no wide pre-pose/self/layer validation,
   no exact interval predicate or signed containment or CCD.
   Added memory, fallback costs and broadphase setup are
   measurable. Do not extrapolate 4 seconds per upper sleeve
   to full clothing, continuous motion or video playback.
   Degenerate/boundary/contact uncertainty remains a diagnostic
   distinction, not safety. No definitive garment adoption.

No runtime, previous scalar validator, 8/6/14 thresholds, default
workflow or main modified. The terminal status is a successful
**equivalent opt-in diagnostic acceleration**, but **HOLD** on
physical and artistic results.

Explicit run:
```sh
python tools/diagnose_finite_triangle_fast.py --controls --stress
PYTHONPATH=/path/to/pinned/google/GNM python tools/benchmark_finite_triangle_fast.py \
 --research-root /path/to/unchanged-1d97152-checkout \
 --weights /private/gnm_body.npz --asset-dir /private/legacy-pack --scope all
```
Use a trusted local exact prior-research tree for the optional
actual fixture; no network fetch. Existing Linux benchmark uses
fork for isolated CPU/RSS, not a platform-independent runtime
feature. Elapsed about nine minutes, mainly the intentionally
unshortened 27,738-pair scalar reference. 
