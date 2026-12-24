# Independent finite-triangle fast-path hardening — 2026-12-25 JST

Parent: `56b3915cc022c47caa7444e12b67a330bfa008a6`.
Original scalar reference `472ebf799e23ee16650483d12b50cc8cc5303e50`
and original fast module `3998b46655407e38d7e5130b9909cee6e20d7c04`.
Only the separate optional experimental fast module and its diagnostic
records/controls change. No production solver, geometry, skin, garment,
material, renderer, 8/6/14mm thresholds, uncertainty parameters, main or
earlier scalar diagnostic modified. No raw asset or new dependency.

## Identified and corrected input/verification faults

- Negative physical clearance (e.g. -5e-6 m) could pass the expanded
  broadphase radius check in the old fast audit, while the original
  scalar classifier rejected that same actual pair. Direct batched
  calls also accepted nonfinite clearance. Fractional shared-vertex
  counts (e.g. +.5 or -.5) were silently truncated to zero before
  deciding which path to use. Now require finite nonnegative real
  scalar clearance, valid concrete coordinates and integer indices
  and shared counts 0..3 before casting/broadphase/classification.
  Reject complex, text/object/bool, masked/mixed-bool, malformed
  shape, invalid index or unrepresentable input. Ordinary concrete
  real lists/tuples and plain numeric arrays are supported. The
  separate fast entry avoids the old permissive source coercions;
  the scalar reference itself is untouched.
- Previously known coordinate-precision or shared-topology HOLD
  rows were nevertheless evaluated in the vectorized arithmetic
  before their scalar fallback. Valid finite extreme coordinates
  could cause numerous overflow/invalid warnings (or a hard
  FloatingPointError with strict NumPy error handling), although
  their scalar classification immediately returned unresolved.
  Now partition these rows **before** translation/normalization;
  degenerate-scale and conditioning-dispatch rows are likewise
  partitioned before the more advanced vector operations. Each
  such row is evaluated by the unchanged original classifier. The
  remaining directed EF, VF and EE arithmetic, order, gap and
  dispatch/diagnostic thresholds are unchanged.
- The broadphase chooses an axis using half-extents to avoid
  finite opposite-sign overflow. An outward infinite box bound
  at float64's limits is still a conservative candidate bound,
  never a narrowed box. The exact inclusive XYZ overlap filter
  and canonical self-pair identities are unchanged.
- The parity checker previously allowed a nonfinite distance to
  disappear through `max(current, abs(delta))`; ordinary assert
  statements also vanished under `python -O`. Now invalid
  distances, mismatched pair IDs, discrete fields, availability
  or numerical disagreement explicitly raise AssertionError.
  The comparison bound remains 1e-12 m; it is not a physical
  contact tolerance.

## Independent controls

Run explicitly (no raw weights):

```sh
python tools/diagnose_finite_triangle_fast.py --controls --stress
python tools/diagnose_finite_triangle_fast_hardening.py --stress
```

The three prior-source negative control groups fail for the expected
reasons. With hardening, **70 malformed requests reject without warning**,
including the platform's wider-float test; **19 invalid parity records
reject**, including when running Python with `-O`. In a 10-pair mixed
batch (precision-extreme cases at scale factors 1e9, 1e100, 1e200, 1e308,
shared/degenerate/ordinary controls) all reference fields and distances
match, 9 fallback, no warnings with strict overflow/invalid/divide
handling. Extreme conservative box identity also matches. These
controls do not purport to fix a pathological condition of the **old
scalar classifier** itself. All 400 independent cross/self broadphase
scenes match the old expanded inclusive boxes and retain every
exhaustive comparison candidate; selected index permutations and
nonmonotonic maxima included.

The independent 640-case narrowphase stress checks cover scaled,
near-slender/degenerate, near-band, near-parallel and translated
triangles (up to 1e6 m offsets): all pair/discrete/witness comparisons
match the scalar reference, 361 fallback, maximum distance delta
9.71445146547012e-17 m. Original parent controls and 340 regular +
9 adverse + 1,000 stress pairs all pass, with their prior fallback
counts 1/8/750 and maximum distance deltas <=1.1102230246251565e-16 m.
All these were executed from the exact in-memory sources in the existing
Python/NumPy environment. The independent commands exit 0 for the
hardened candidate; no claim of an arbitrary-input interval proof.

## Read-only actual fixture preservation

Reconstructed the **same** authorized fixed 1d97152 135-degree athletic
legacy fixture using the parent benchmark's pinned GNM and helper
sources. Verified official weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`,
D corrective SHA-256
`3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a`,
1101 proximal rows, 2264 incident triangles, 63496 skin faces, 14674 top
faces, the six exact original witness faces and legacy gates PASS/PASS.
No new pose or geometry candidate.

On these same arrays executed **the old fast module and hardened fast**
for every actual scope. The prior 56b3915 scalar-to-old-fast record
remains independent; its expensive wide scalar pass was intentionally
not repeated. Every one of **28,817** actual pairs has the same ID,
contact/clearance/topology, primitive witness counts and even binary64
distance bits. The entire prior wide result is preserved, not aggregated
counts alone. The six pre-body, six final-body and small self comparisons
also exactly match. No new raw coordinates were saved/uploaded.

| Query | Pair count | Old/new strict crossings | Old/new deficit pairs | Old/new scalar fallback | Different distance bits |
|---|---:|---:|---:|---:|---:|
| Small pre body | 323 | 12 | 112 | 0 | 0 |
| Small final body | 517 | 28 | 174 | 0 | 0 |
| Small final self | 239 | 4 | 0 | 63 | 0 |
| Wide final body | 27738 | 280 | 3579 | 0 | 0 |

Wide upper-band separations 24120; unresolved threshold-band 39.
None of these results is a physical pass. The point gates still pass
despite finite interpenetration: the existing geometry's failure
cannot be hidden by fast measurement.

In this shared single-process verification the fixture preparation took
30.45 CPU / 32.09 wall s. Old-fast/hardened CPU seconds (one observation):
small pre 0.071/0.090, small final 0.103/0.105, small self 0.168/0.199,
wide 2.279/5.457. The new input/dispatch validation has cost; the wide
time increased in this observation. These are not isolated benchmark
or RSS measurements. The independently recorded prior wide scalar was
259.449 CPU s; no new scalar speed ratio or production throughput
guarantee. Full verification wall 41.03 s. Numeric summaries are in
[the aggregate evidence](qa/finite-triangle-fast-hardening.json).

## Remaining limitations

- The actual garment still fails static finite contact/clearance, and
  signed containment, continuous collision and cloth material/artistic
  acceptance remain unproved. No physical/visual acceptance.
- The 2,048 batch bounds temporary narrowphase arrays only. Total
  expanded AABB candidates, pair-key set, row dictionaries and IPC
  serialization remain potentially quadratic/unbounded. The caller
  must select a trusted finite scope and budget; no global memory,
  wall-time or concurrency guarantee.
- This remains a floating-point diagnostic with the original uncertainty
  thresholds, not an analytic interval proof or general runtime
  collision test. Extreme input handling does not modify the old
  scalar predicate, its precision assumptions or its uncertainty kinds.

Technical result: stricter exact-scope optional diagnostic with actual
evidence preserved. **Physical/visual HOLD**. Parent research branch and
main are not changed.
