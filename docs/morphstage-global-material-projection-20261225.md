# Global native material edge projection without contact: HOLD

2026-12-25 JST. One explicit static geometric candidate on the same real official-GNM Athletic lower / actual 135° overhead (40° scaption) C/D/B source fixture. It tests whether releasing the overconstrained fixed hem and preserving neutral native material lengths **alone** can produce plausible independently moving cloth while retaining neckline, torso and shoulder material identities. It cannot. No garment production code or body, source morph, pose, lower layer, hair, original rest mesh, fabric length, clearance threshold or primary branch was modified. All previous negative findings preserved.

## Reference and rationale

Actual apparel primary sources visually inspected in the two preceding studies, 2026-12-25 JST:

* [Makabe, 1981, pp. 306–307](https://www.jstage.jst.go.jp/article/jhej1951/32/4/32_4_303/_pdf#page=4): Figs. 3–11 compare restrained waist/armhole test garments versus released seam/waist through cross-cuts. The release enables more movement, demonstrating the importance of material freedom; it does not imply cloth can pass through a body.
* [Okamoto/Ishige, 1975, Photo 1 and Fig. 2–3](https://www.jstage.jst.go.jp/article/jhej1951/26/2/26_2_143/_pdf/-char/en#page=4) and [1983, Table 4](https://www.jstage.jst.go.jp/article/jhej1951/34/12/34_12_798/_pdf/-char/ja#page=3): asymmetrical garment-body lift, moving-side greatest, with sleeve geometry affecting rise.
* [Yamamura/Ishigaki/Inomata, 2020, Fig. 8](https://www.jstage.jst.go.jp/article/jsgs/54/1/54_3/_pdf/-char/ja#page=7): photographs of actual test shirts at 90°/180° show folds opening and relative material movement. Geometry induced by wear/contact is not synonymous with numerical wrinkling of an inextensible shell.

No fabric stiffness, friction, ease, mass density, measurements from their subjects, photos, patterns or external models transferred. The prior *ours* real source metric study 02eca104 proved mandatory movement at 2,121/5,754 chart points, 914 necessarily upward in the raised case; fixed native supports imply max relocation lower bound 149.213 mm. The 109 auxiliary cap crossing samples in that graph are not independent mesh nodes in this candidate (they lie on original material faces), hence 5,645 free proximal mesh vertices rather than 5,754 sampled graph nodes.

## The single candidate

Cut at established .20 material ring using exactly the same finite source-face interpolation as earlier. Full top 14,840 split triangles (area-conserving split); the same 11,226 proximal face indices are selected for exact before/after finite contact audit. The 83-point .20 ring and opposite 39-point cuff are held at their actual posed positions, and all 5,645 other actual proximal mesh vertices are freely positionable. These supports are numerical boundary choices locally verified in 02eca104, not physical pins in a real garment. Distal existing vertices remain exactly as before. Neck, shoulders, hem, torso, source stitch and face identities are unchanged; no skin source-nearest projection.

Every one of the 16,995 proximal material edges is constrained to its exact original neutral length. Initial positions are the current legacy actual pose. For each edge with current difference d, target length L and inverse reference lumped point area w (relative uniform area weights, fixed points have w=0), project the pair by (||d||−L)d/||d|| apportioned by w/(w_i+w_j). A deterministic edge coloring provides ten independent batches per sweep; one target tolerance of 0.01 mm is the unchanged **numeric** metric criterion, not fabric compliance. One preregistered numerical cap of 1,024 sweeps, no tuned stiffness, damping, alteration of reference geometry, collision weights or retry with more sweeps. Local constraints are iterated because other edges couple the solution; this is not a cloth equilibrium or minimizer guarantee. The synthetic positive fixed triangle control converges within the same band; a planar volume-proxy control equals zero.

Contact is deliberately a **separate exact static diagnostic**, no corrective push after projection. The unchanged finite triangle classifier and independently hardened accelerator are the exact blobs from d257e496b034d9f9ff9659bd21f1be831b03de45: scalar `472ebf799e23ee16650483d12b50cc8cc5303e50`, fast `c4c232cb261db57632e657435d3738f050c9ab6e`. These unchanged research dependencies are carried into this branch; no runtime dependency added. Same split face IDs mean pair-set differences are directly comparable. Original vertex-index legacy body/layer diagnostics are retained on the original source vertices, without trying to assign interpolated split vertices to a new skin correspondence. Candidate source-vertex gate is informative; full selected finite triangle pairs decide its failure independently. No signed-volume, full self/continuous-time feasibility claim.

## Real results

| Native proximal metric | Lower old → candidate | Raised old → candidate |
|---|---:|---:|
| Edge RMS error (mm) | 0.861875 → 0.205958 | 3.662798 → 1.620474 |
| Maximum edge error (mm) | 10.846415 → 6.633716 | 55.754250 → 35.893321 |
| Edges > 0.01 mm | 8,147 → **7,089** | 8,223 → **11,379** |
| Abs log-edge ratio p95 | .113298 → .014251 | .317623 → .095684 |
| Maximum edge length ratio | 4.1677 → **4.5812** | 43.6954 → **46.9458** |
| Proximal actual area (neutral 0.921318 m²) | .934541 → .926454 | .960064 → .953268 |
| Largest triangle area ratio to neutral | 21.6854 → **127.1731** | 772.4528 → 700.4186 |
| New normals opposed to corresponding old face normal | 237 | 428 |
| Hem perimeter (neutral 1781.407850 mm) | 1873.994072 → 1782.219314 | 1873.994072 → 1786.354564 |
| Neck perimeter (neutral 988.354910 mm) | 988.967504 → 989.045269 | 985.144080 → 1009.469317 |
| Max candidate vertex displacement from legacy | 44.278 mm | **113.947 mm** |

Both 1,024-sweep runs fail exact rest-metric target. Raised candidate maximum vertex move 113.947 mm is less than the prior necessary 149.213 mm source-target relocation, independently consistent with its remaining strain. Mean improvement cannot establish a material-length pass; distorted worst edges and local area are explicit counterexamples. Normal opposition is diagnostic relative to old, not proof of a material orientation inversion because physical folds can legitimately reorient.

Both fixed ring and opposite cuff retain identical coordinates and original measured metric. Candidate source-index 8/6/14 body and layer both FAIL in both poses (old PASS). Static finite exact triangle audit of all selected 11,226 faces against the complete actual skin and bottom mesh:

| Clearance diagnostic | Lower old → candidate (new pairs) | Raised old → candidate (new pairs) |
|---|---:|---:|
| Body strict crosses | 0 → **98** (98) | 280 → **1,555** (1,555) |
| Body below 8 mm band | 298 → **6,707** (6,637) | 3,760 → **29,015** (28,934) |
| Bottom strict crosses | 0 → **121** (121) | 0 → **30** (30) |
| Bottom below 6 mm band | 0 → **3,203** (3,203) | 0 → **636** (636) |

The old finite 280 strict raised crossings are all removed/replaced by 1,555 newly crossing pair IDs, not a repair; there are significantly more actual collisions. Self full finite audit not run because independent rest length, body and lower layer gates all fail; no self-contact pass stated.

## Geometry and visibility

Open top cloth has no modeled thickness. Oriented edge topology is valid; artificial centroid fans cap the four actual openings solely to compute a signed enclosed-shell proxy. Old/candidate lower = 78.429 → 76.011 L, raised = 77.327 → 65.862 L. This is neither cloth material volume nor physical air volume, and self intersections can invalidate the proxy. The raised apparent collapsed shell is corroborated by occlusion, not judged by volume alone.

Matched 400×480 orthographic depth-tested CPU diagnostic using existing rasterizer and flat light, same actual body/other layers and exact source split mesh. Existing rasterizer layer buffer, exposed only in diagnostic call, identifies actual visible pixels. New body-visible pixels where old top occluded them:
* Lower front 76; oblique -45° 87. Old top pixels 18,674→18,040 / 15,716→15,062.
* Raised front **1,420**; oblique -45° **2,367**. Old top pixels 18,258→15,692 / 15,836→12,320. Lower layer and background also visibly replace some old top coverage.

Directly inspected matched image: lower has new jagged crumpling, shoulder gaps and waist/lower-layer overlap; raised has major exposed bare skin through the armpit/chest and side, collapsed cloth silhouette with unnatural folds. These are clear regressions, **not** authentic wrinkle opening from the primary apparel experiments. An artistic improvement from a different lighting/shader is explicitly ruled out by identical diagnostic conditions and quantitative depth-buffer evidence.

## Verdict and next prerequisite

HOLD. This isolates the second half of the problem: freeing the legacy fixed hem is necessary under the previous material graph proof, but rest-edge projection alone cannot produce a physically clear garment. Material metric and contact must be solved simultaneously with legitimate body-side support and textile pattern properties. This is a failure of this particular unconstrained geometric iteration and boundary model, **not** a general impossibility theorem for sewn cloth, real material, or every constraint solver. Do not turn the failed geometry into production or fix the numbers by weakening thresholds or arbitrary stretch.

Worst remaining defects, worst first:
1. Massive new body and lower-cloth intersections, source clearance failures, visible exposure/collapse. Existing body shoulder pose and old contact defects remain separate.
2. The exact neutral metric is not satisfied after the one bounded iteration; thousands of edges fail, worst edge/triangle ratios can worsen despite RMS improvement.
3. No physically justified garment support/contact model, calibrated cloth constitutive response, verified full self contact, temporal response, or photorealistic textile visual result yet.

Reproduce from this research branch using existing pinned source asset and pack:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/diagnose_global_material_projection.py --weights /path/to/gnm_body.npz --asset-dir /path/to/legacy-pack --draw
```
Actual process exit 0. Material geometric iteration CPU lower 4.912 s, raised 3.886 s excluding real source build, finite audit and images. Exact unchanged accelerator and original classifier copied from the pinned independent research branch for reproducibility, with no runtime integration. Derived matched actual image 1200×551 SHA256 bc961ca28c0517427108b7940435cedb4d38f209b9775518d96e236c2299f7bc. No raw official body, weight or posed coordinate data distributed.
