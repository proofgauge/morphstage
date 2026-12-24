# Conservative swept triangle broad-phase (linear paths)

2026-12-25 JST. CPU-only mathematical fixtures, ours, mm. Builds on the [exact rational linear triangle clearance verifier](triangle-linear-clearance-20261225.md), not an actual cloth or hair solve. No new dependency, assets, contact/material constants, main change, real-character replay or added costs. Actual garment feasibility and physical/visual quality remain HOLD. This candidate-generation optimization is preserved on a research branch only.

Run from repository root (both original research scripts are below tools):

```sh
python3 tools/probe_swept_aabb_broadphase.py
```

Final [measured output](qa/swept-aabb-broadphase-20261225.json), 4.88236 s for all synthetic tests including 128 independent narrow-phase full-reference pairs; command completed exit code zero. The CPU run loaded the exact previously saved narrow-phase module source and the new script; no filesystem, downloads or external code. No results have been extrapolated to Morphstage's garment/hair counts or performance.

## Guarantee and exact algorithm

**Preconditions:** complete finite triangle sets; fixed material connectivity/IDs over one step; each vertex's *actual* path between endpoints is linear; coordinate values represented at a known exact rational precision. For each triangle collect six endpoint positions (three start, three end), and for each axis take minima and maxima. Every point of a moving face is a convex combination of its moving vertices; each vertex coordinate is linear and lies between its own endpoint extrema. Hence every triangle point over the entire time segment lies in this closed swept AABB. For another triangle, if at some time their actual Euclidean finite-triangle distance is ≤g (g=6 or 8 mm), then on **every** coordinate axis distance between swept intervals is ≤g, by the componentwise bound on Euclidean distance. Contrapositive: if one interval gap exceeds g the pair cannot violate or touch the clearance boundary at any time in this linear segment. This is a completeness argument for candidate generation under stated preconditions, not a statement that retained pairs contact.

Sweep on x, expanding **each** interval by g/2 (total pair allowance g). Sort events by rational x, then start before end at the same x; process start against all active opposite-set intervals (or previously active ones for self-check). Test y and z using raw boxes with the inclusive predicate loA≤hiB+g and loB≤hiA+g. Include equality even though a later narrow exact proof may accept ≥g; closed intervals ensure touch is never discarded due to sorting tie. Output sorted original pair IDs exactly once. No approximate spatial hash buckets, no rounding/truncation of extrema. A direct all-pair reference uses the three-axis AABB inequality without event sweep; code asserts exact candidate-set equality and no duplicate output. The two-set and unordered self versions both preserve IDs; neither silently excludes geometric neighbours, shared edges, or touching layers. Any intentional seam/adjacency exemptions must separately be topology-authorized and checked by narrow phase.

Space cost includes O(N) events/active entries plus output candidates. Work includes sorting O(N log N) and all x-overlap examinations, potentially quadratic in the worst case; the solver can have many overlapping boxes in dense fabrics. This is not a general complexity win independent of geometry. For a true nonlinear joint interpolation, merely using endpoints is wrong (an arc can bulge beyond endpoint extrema); either bound the actual nonlinear path with conservative swept extrema plus error, or use truly defined piecewise-linear substeps and complete swept boxes for each. Do not reuse boxes after coordinates, IDs, topology or step change.

### Numeric/degenerate discipline

All comparisons here operate on Python Fraction or integer positions. Values supplied as raw floats (even finite), NaN, infinity, invalid tuple shapes, duplicate IDs or unsupported clearance cause **whole batch HOLD** and no partial candidate list. Converting rounded floats to exact rational *would not recover coordinate uncertainty*. In actual float32/float64 data, one needs proven outward rounding/errors on bounds for the represented coordinates and actual interpolation, not an arbitrary tolerance; e.g. enclose both lo and hi outward using documented numerical/error intervals and the existing physical offset. If bounds cannot be verified, HOLD instead of culling. Tests near threshold ±10^-12 mm are exact rational mathematical fixtures, not reported precision of body measurements. Real diagnostic tolerance/band remains unchanged.

A flat nondegenerate triangle has zero-width AABB in its normal axis and is ordinary; this is not a degeneracy cull rule. True zero-area endpoint triangles are marked geometry HOLD while still returning their conservative candidate set: a nearby degenerate face is retained; a degenerate far-away face can be geometrically separated by proven box bounds but the input geometry remains HOLD. An interior collapse with nondegenerate endpoints is not detected by broad-phase; the retained candidate's prior narrow verifier separates the area-vector check from distance and returns HOLD, and the eventual *whole mesh* must have its own continuous material/area validity gate, including faces culled from every distant pair. Do not interpret empty pair lists as a physical pass.

### Handoff semantics

For every retained triangle pair pass original two start/end arrays, matching engineering g and IDs to the independent exact narrow verifier. It calculates VF, EE plus direct EF and proves whole-segment separation with its relative-speed bound, or reports an exact violation witness or HOLD. For pairs not retained, the swept separation proof alone suffices only for distance at this resolution; it doesn't establish correct solid side, intended layer order, initial physical validity, material length, continuous nondegeneracy or self-intersection allowances. Narrow clearance or no candidate is not a physics certification. This prototype does not implement response, broad-phase for closed-solid containment, or actual all-mesh checks.

## Executed comparisons

8×8 independent station pack (64 pairs per gap): exact sweep candidates equalled the reference AABB set for each gap and under reversed input order. Also performed independent **all 64** narrow-phase checks including discarded pairs at each gap; not merely confirming the candidate list against itself.

| Offset | All pairs | Candidate set | Narrow full-reference clear/violation/HOLD | Discarded narrow clear/violation/HOLD |
| --- | ---: | ---: | --- | --- |
| 6 mm | 64 | 4 | 62 / 2 / 0 | 60 / 0 / 0 |
| 8 mm | 64 | 6 | 61 / 3 / 0 | 58 / 0 / 0 |

The 8 mm candidate identities (0,100),(1,101),(2,102),(3,103),(5,105),(6,106); 6 mm retains the same apart from (3,103),(5,105). Exact outcomes distinguish:
- Both endpoints **and midpoint** clear, moving triangles intersect at u=1/4: retained for both thresholds; previous true-distance verifier sees zero distance at witness u=1/4, not just a box overlap.
- Identical coplanar faces violate the gap. Diagonally separated coplanar triangles have a 5 mm gap along both x,y bounding axes (possible candidate) but true separation >8 mm; narrow clear. Same-direction jointly translating distinct faces have overlapping swept boxes but 10 mm same-time separation; also retained then narrow clear.
- Exact 8 mm boundary pair retained at 8, culled at 6; rational 8+10^-12 beyond 8 is culled; rational 8−10^-12 is retained and witnessed violation at 8, while distant pair is excluded safely.
- Dedicated closed AABB face-contact controls on **all three axes** at each 6/8 threshold: inclusive candidate at equality and whole-segment narrow clear; after exact +10^-12 mm axis separation, excluded. The x equal-event case specifically checks starts-before-ends.
- Degenerate near and far faces both geometry HOLD; near retained and narrow HOLD, far distances can be excluded without implying a valid mesh. Linear middle area collapse remains candidate and narrow HOLD. Raw finite float, NaN, Inf in one of multiple records invalidates the entire batch. Duplicate-ID batch HOLD; zero-input exact batch no pairs. Self-case three expected candidate identities incl. shared-edge pair (no silent adjacency exemption), stable under reverse order, exact all-pair AABB equality.

### Additional sparse size comparison (AABB ONLY, not garment/hair)

96+96 independent tiny synthetic triangles on 32 mm grid, half near and half far in z, small linear per-object translation. Prepared exact boxes shared; timings measure enumeration routines, excluding prep and narrow phase. Single run, therefore raw timings not a stable speedup KPI.

| Case | All possible pairs | Sweep x overlap examinations | Retained pairs | Exhaustive AABB time s | Sweep AABB time s |
| --- | ---: | ---: | ---: | ---: | ---: |
| cross 6 mm | 9,216 | 768 | 48 | .08383 | .00827 |
| cross 8 mm | 9,216 | 768 | 48 | .03405 | .00585 |
| self 6 mm | 4,560 | 336 | 0 | .01699 | .00279 |
| self 8 mm | 4,560 | 336 | 0 | .01781 | .00247 |

All exact candidate sets equal exhaustive AABB enumeration, cross peak active 16/self 8. 48/9216 cross candidates (1/192) is only the sparse artificial case. It is neither measured GNM candidate count nor a hair benchmark, and dense folds can behave entirely differently; narrow costs not included in this scale comparison.

## Future use, limits and decision

Prior collision literature reviewed in [finite cloth contact validation](finite-cloth-contact-validation-20261225.md) distinguishes broad from narrow phase; author [Bridson et al. 2002 §§5–6](https://physbam.stanford.edu/papers/stanford2002-01.pdf) use hierarchical continuous proximity, [Wang et al. 2021 §7](https://continuous-collision-detection.github.io/tight_inclusion/CCD-benchmark-paper-350ppi.pdf) separates a conservative broad phase and CCD. Here the sweep/proof are an original tiny implementation for exact arithmetic; no published source code/data borrowed.

For actual triangle mesh cloth, broad-phase bound must be built from the confirmed body/cloth per-substep paths, preserving all relevant layers, body signs, seams and topology, and feed a validated exact/conservative narrow algorithm at applicable thresholds and numerical uncertainty. For hair, segment/capsule centerline pieces or render curve radii are not automatically triangles; they would need their own actual swept centerline/radius bounds (including curvature and thickness), correct pair allowance and appropriate finite-feature narrow predicates. Do not infer physical hair radius from the 6/8 garment gaps, or claim this prototype tests hair contact. No extra force, physical parameters, or edge/area/meridian/8/6 acceptance changes are introduced.

**PASS: the exact rational broad-phase candidate-set tests and small independent narrow comparison only. HOLD: actual meshes, physical hair and cloth dynamics, whole garment material/natural movement or artistic acceptance.** No production imports or code modification.
