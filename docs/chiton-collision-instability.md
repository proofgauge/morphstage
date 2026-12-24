# Greek chiton frame-2 collision amplification — causal diagnosis only

**Disposition: HOLD.** No garment, body, cloth dynamics, collision gate, or production file is changed. This is an investigation of the failed rigid-material row experiment at `d4be94d2b65c8cd33479f4f28300d2813fb2e4bc`. It neither rehabilitates that experiment nor qualifies the fixed-reference parent. Date of experiment: 2026-12-25 JST. Existing verified GNM Body 4.0 pack; same athletic walk, Greek chiton, 24 fps, ordered frame 2 (t=2/24s), same fixed neutral material, actor FK, skin, normals, wind and other incoming outfits. No extra dependency or fee.

## 1. Identify the amplification in the actual existing call graph

Two full actual evaluations reproduce the exact earlier final 80 vs 80 strict body-triangle crossings, **20 new** crossing pairs (20 removed), 212 vs 210 body pairs below the 8 mm engineering clearance (30 new). Counts alone would hide the regression. Existing pair oracle: finite triangle distances with both vertex-face directions, edge-edge distances and strict edge/interior intersections; this is a discrete contact check, not continuous CCD.

Post-wind input max difference 0.098552707 mm; after the first two `project_outside` calls it remains 0.098552707 mm. Both stages have 100 strict crossings, 417 below-clearance pairs, zero newly introduced pairs. The first `clear_triangle_interiors` call in `blender/lib/collide.py:888` changes the max difference to **38.146461936 mm** with 13 new strict crossing pairs and 18 new below-clearance pairs already present. Subsequent stages yield final **40.969576689 mm** difference; only 11 vertices differ by >0.1 mm, and 4 differ by >10 mm. A same-rank upper garment is not an input to this lower garment's solver, and rank-1 sandals are excluded by `stays_under_outer`; actual original operation traces confirmed every lower-garment intermediate surface is the byte-identical actor skin. All body and non-target inputs were exact. Only the belt differs after solving (expected downstream layer coupling, under 0.1 mm here). This excludes other-garment geometry as the initiating cause for this case.

All 13 lower-garment operation outputs and their max-difference scalars were recorded. True finite pair measurements were explicitly run to operation index 4 and at the final result; the redundant full pair re-queries on the remaining intermediate stages were stopped after localization. No claimed intermediate pair counts outside the measured entries.

## 2. One operation, original implementation, actual sample observations

Trace the first `clear_triangle_interiors` call twice without changing its outputs. Original 7 samples per triangle (3 vertices, center, 3 edge midpoints); four averaged passes then six sequential seat passes. The old and new 67,200 nearest lookups matched by exact phase/pass/triangle/sample address; both observed outputs are byte-identical to the untraced actual operator. The first average produces 6.662812787 mm max difference before the second pass starts; then 7.382980, 4.516917 mm, 18.424541 mm entering sequential seat, and 38.146462 mm after all seat passes. Across the entire first call 379 nearest IDs switch and 35 samples toggle active status. These totals include downstream consequences; they are **not** the initiating cause.

At the **first averaged pass alone** (6,720 queries), 6,717 nearest IDs are identical; 12 active statuses toggle; 10 material rows change their normalization counts. Reconstruct exactly the actual float32 accumulated vector `P` and count `W`, including repeated vertex samples from adjacent triangles. Applying `P/W` to the original pass input reproduces the next actual pass input byte-for-byte for both paths. Verify all feature/active switched queries plus every query contributing to the worst material vertex against the original grid implementation: 98 exact nearest-index/distance matches.

Worst material vertex 348:

| Observation | Previous fixed material | Rigid-row input |
|---|---:|---:|
| Count W of positive correction contributions | 19 | 11 |
| Norm of accumulated correction P (mm) | 174.065480626 | 174.065461279 |
| Incoming row difference (mm) | 0 (reference) | 0.00004214685 |
| Difference of accumulated vectors (mm) | 0 (reference) | 0.00002235174 |
| Resulting row difference after first average (mm) | 0 (reference) | 6.662812787 |

All eight changed active samples contributing to row 348 keep the same nearest index. Two actual corner query locations, differing by only 0.00004214685 / 0.00005161914 mm, have signed clearances 7.999997586→8.000004105 and 7.999994792→8.000012487 mm. They occur repeatedly among actual triangle samples, so the positive near-zero correction is counted 8 times on one path and omitted 8 times on the other. This causes a finite denominator jump even though the accumulated correction is almost identical. For a nonzero remaining correction sum S and k positive terms, an additional term tending to zero changes S/k to S/(k+1). The jump S/[k(k+1)] does **not** vanish with the new correction. This is a fixed input-size numerical instability, not evidence of real cloth inertia. The subsequent nearest switches and ordered seating amplify this already-established difference.

## 3. One diagnostic counterfactual, not a remedy

Keep the new input and new correction numerator completely unchanged; for the first averaging pass only use the previously observed old count vector and old nonzero-count mask. This is a deliberately nonphysical counterfactual requiring knowledge of a different evaluation, **not deployable** and not a new garment proposal. In the first averaging pass the worst row difference returns to 0.00004214685 mm, and all-cloth max returns to 0.098552707 mm. Both actual first-pass reconstructions, followed by the original `passes=3` suffix and the rest of the unchanged original collision calls, produce their entire actual final arrays byte-exact. Thus the split does not alter the actual solver.

Continue from the denominator-only counterfactual through the same suffix and target's body-only solver path that exactly reproduces both original whole-evaluation target witnesses. Final max difference drops from 40.969577 to 2.621490 mm; 20 newly introduced strict finite body-intersection pairs drop to 0. Nevertheless 2 new below-8mm pairs remain (total 213 vs baseline 212), existing baseline intersections remain 80, and no all-layer, material or temporal approval is inferred. This establishes that initial count normalization is a major causal factor in the *specific* prior failure, not that all nearest/sample/discrete collision issues are thereby solved.

A future solver must avoid the active-count jump while not erasing needed clearance corrections or changing source material, garment lengths, non-target objects, physical constraints, or actual contact acceptance. Simply including every zero term in the denominator would reduce an isolated required correction; simply freezing a previous count is invalid. No such change is proposed or merged here.

## Reproduce and limits

```sh
python tools/diagnose_chiton_collision_instability.py --mode stages --accelerated-nearest
python tools/diagnose_chiton_collision_instability.py --mode trace --accelerated-nearest
python tools/diagnose_chiton_collision_instability.py --mode weights --accelerated-nearest
```

Run using the project's existing verified pack; acceleration is the previously verified diagnostic exact-nearest KD implementation (optional; omit flag for the original grid). The read-only VM observations used an in-memory exact source overlay and existing CPU packages, no new packages, raw asset upload, rendered image, paid service, or new scene. Actual code and numeric aggregate witnesses only. Source asset and geometry stay local. `docs/qa/chiton-collision-instability.json` is the observed numeric record; `--mode stages` can complete the remaining redundant stage pairs if independently rerun. Source line numbers refer to the fixed parent. This is one condition, one frame, discrete checks only. Other shape/wind/pose, complete material/layer/self-safety and continuous motion remain unproven.

Final diagnostic source after removing unused intervention hooks was executed again with identical aggregate results for the exact first-average reconstruction and the denominator-only counterfactual. Verified clean-source replay, no new production edits.
