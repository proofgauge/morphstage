# Actual upper chiton anatomical finite-contact localization and one-ring feasibility: HOLD

2026-12-25 JST. Research successor to [03742894](https://github.com/proofgauge/morphstage/commit/03742894b47e0622b9e61e8b6c200da5a41e04c9). The opt-in representation has one underlying chiton physical surface and separate visual material IDs (verified in Blender); this did not remove the underlying upper source shell's existing finite skin gaps and self uncertainty. We locate the geometry problems on actual GNM and test one bounded local feasibility candidate. **No geometry change, no physics claim and no main change.**

## Actual sources and diagnostic method

Same exact bd97-compatible source runtime, authorized official GNM pack (fixed source hash, 37,105 model vertices and all 63,496 skin triangles), Blender 4.3.2 one CPU. Underlying physical chiton in the previous single-shell candidate was byte-exact to the old chiton; the source chart is the same here. Actual prepared `idle` .36 and authored `walk_cycle` t=0 from ordinary original evaluation (no re-solve of returned solved pose). Old source-shell repair invoked for the one chiton in its actual rank context; no lower-rank staying-under collider in this outfit. The research uses the relevant original source-shell projection exactly, not full production scene repair. Original body source gaps are distinct from minimum distance of the entire finite surfaces. All expanded AABB candidates were audited by the archived finite triangle diagnostic (actual 8mm + existing 0.01mm unresolved band, threshold unchanged). No source/model arrays or source IDs in the output.

For each finite failed pair, aggregate incident GNM skin weights across the three actual cloth-source vertices and the three actual skin triangle vertices, assign dominant existing GNM joint and map to coarse anatomy. This is a rig-affiliation diagnostic, not dissection or unique physical anatomical landmark. Compare cloth source vertices against the actual body's source triangle (identical face, shared edge or vertex, 1-hop or 2-hop graph adjacency, or >2 mesh graph hops). ">2 hops" is a topological relation on the actual body skin surface, not necessarily a distinct anatomical limb. Compare the actual finite VF candidate distance (both cloth and skin vertices against the opposite complete triangle) and EE distance (nine edge-pair distances). Near equal squared distances within 1e-13 m² are reported as tie; this diagnostic tolerance is not a contact gate. For selected bounded worst witnesses, independent exact rational distance over stored binary coordinates establishes the actual closest feature and checks the floating diagnostic (not a reconstructed or guessed contact).

## Real quantitative localization

| Actual relevant resolved upper shell | Prepared idle | Authored walk t=0 |
|---|---:|---:|
| Finite failed pairs (including old band HOLD) | 2,457 | 2,536 |
| Distinct cloth faces involved | 422 | 443 |
| Minimum finite skin gap | 2.49035 mm | 1.84665 mm |
| Minimum actual vertex source gap across whole shell | 10.18297 mm | 7.999989 mm |
| All 3 source vertices satisfy ≥7.9mm for these failing finite pairs | 2,457 / 2,457 | 2,536 / 2,536 |
| Failed pairs >2 hops apart in actual skin graph | 2,444 | 2,536 |
| 1-hop / 2-hop source neighbors | 2 / 11 | 0 / 0 |
| VF / EE / near-tie families | 443 / 1,002 / 1,012 | 463 / 1,034 / 1,039 |

The repaired source point gaps all meet the existing source-normal tolerance, yet actual finite surfaces fail. No mere source-vertex-normal distance adjustment can certify the gap to neighboring/nonlocal body geometry. Worst exact idle EE is between left upper-arm-affiliated cloth and upper-arm skin, 2.49035mm while the three cloth vertices are at least 16.6767mm along their own source normals. At authored walk the same coarse anatomical pair has an independent 1.84665mm EE minimum, despite its local source gap >12.119mm. The independent witness comparisons in the JSON cover worst high-count anatomical groups and source graph/feature families. Actual region totals:

| Dominant cloth→skin joint region | Idle | Walk |
|---|---:|---:|
| Left upper arm → left upper arm | 476 | 508 |
| Right upper arm → right upper arm | 428 | 405 |
| Left upper arm → torso | 329 | 454 |
| Right shoulder → right upper arm | 244 | 202 |
| Left shoulder → left upper arm | 219 | see exact full record |
| Left upper arm → left shoulder | 201 | see full record |
| Right upper arm → torso | 198 | 250 |
| Torso → left upper arm | 188 | see full record |

No raw source face or vertex IDs. These counts are **pairs**, not number of historical garment holes, observed force magnitudes or number of humans. Actual nonlocal upper-arm and adjacent torso/shoulder constraints dominate; precise signed cloth/body motions are not inferred from coarse affiliation alone.

Actual common source correspondence idle↔walk gives 3,739 shared source vertices (old counts 3,740 and 3,741). Change of world-vector cloth displacement relative to its **own** actual body source is median 1.286mm / P95 4.462mm / max 11.299mm, left upper-arm median 3.876mm / P95 6.241mm (right arm median 0.268mm). Endpoints only: no actual phase lag, relative acceleration, continuous trajectory or posture-corrective force inferred.

## Material graph and physically different pattern

Both old upper source crops have annulus-like measured connectivity: one connected component, Euler characteristic 0, two simple boundary loops with degree-two boundary vertices, no nonmanifold edges. Full vertex-link/orientation classification is not asserted by this check. Idle V/E/F = 3,740 / 10,868 / 7,128, 352 boundary edges, two loops 3.31751m and 2.80437m in the source-rest metric. Walk 3,741 / 10,868 / 7,127, 355 boundary edges, two loops 3.33120m and 2.88259m. Existing material positions are the **pose-corrected body-derived shell** before posing (drape offsets and procedural folds), not an original planar weighed/sewn garment. Idle rest area .946095m²; original rest edges span 1.5425–74.0410mm, median17.7508mm. Walk rest .947246m², not the same fixed material.

Relevant museum source checked 2026-12-25 JST: [Harold Koda, Met Costume Institute, 2003](https://www.metmuseum.org/essays/the-chiton-peplos-and-himation-in-modern-dress) explains a documented common construction where two rectangular sheets form sides, with cloth-to-cloth fastened upper seams retaining distinct head and arm openings; there are historical variants and no unique surviving original cut assumed. For that particular pattern, prior [09606f35 whole sewn pattern](https://github.com/proofgauge/morphstage/commit/09606f35) measured four separate loops (neck, two arms, hem) and Euler −2. The current **upper crop** has only two loops and no such distinct seams/opening topology (expected separate waist cut rather than hem also still leaves distinct neck/arm openings for that selected reconstruction). A topology-preserving deformation cannot magically create those additional boundary loops and sewn joins. This is not evidence that every historical chiton has one mandatory cut; it identifies a physically and historically distinct representation. Native skin-chart offset is not a measured weave or seam allowance; no historical measurements invented.

Existing material-like engineering limits are used here against this *numeric* source rest, not real textile properties. True edges [0.92,1.08], each triangular area [0.92,1.08], total area ±0.001:

| Upper source shell | Idle raw → resolved | Walk raw → resolved |
|---|---:|---:|
| Unacceptable true edges | 52 → 545 | 394 → 952 |
| Unacceptable individual face areas | 237 → 669 | 571 → 1,107 |
| Max true edge ratio | 1.172 → 4.327 | 2.126 → 4.890 |
| Min true edge ratio | .6840 → .0561 | .4826 → .0359 |
| Total area ratio | .996012 → .983594 | .999096 → .986221 |

Original source repair removed strict skin crossing but created large metric failure, not physical fabric. No claim of inherited measured cloth stiffness or physical stress. This establishes why another simple normal/outward push is the wrong optimization target.

## Exactly one local candidate, impossibility before optimizer

Choose the real worst resolved idle finite EE pair, exact distance 2.490348267mm. Independent rational closest edge solution has strict interior segment parameters 0.411606 and 0.382934; the vector from actual closest skin point to closest cloth point verifies the exact convex-triangle support plane relation. In that direction, an extra 5.50965mm of separation would be necessary to reach 8mm. This chosen local separator is a **sufficient plane construction**, not a necessary representation of all possible embeddings or contact normals. The proposal is only one existing material-face 1-ring (13 free vertices), all other stored resolved vertices fixed, no topology/coverage change, no added face and no invented material. Affected 53 true edges, 41 faces, 17 fixed neighboring anchors. Require exact original numeric-rest upper/lower edge ratios, per-face and global area bounds and original finite contact. Before any optimizer, test necessary constraints:

- Rest edge upper bounds computed with exact rational squared original length ×1.08², square root rounded **up** to a picometre integer. Dijkstra shortest upper graph path gives a rigorous reachable Euclidean distance bound between any fixed boundary vertices; a larger actual distance contradicts the original length upper limits regardless of how the movable patch is positioned. 136 reachable fixed anchor pairs, **13 impossible**. Worst actual fixed anchor distance 22.685498mm, valid original material path upper 20.516557mm, deficit **2.168941mm** (one edge; both endpoints fixed). Exact squared-length inequality, not solver convergence or approximate force.
- For the above actual separator, use exact closest vector and rational outward sqrt bounds to compare the maximum allowed projected anchor reach to the 8mm support-plane requirement. 51 tests, **zero positive support-reach deficit witnesses**. This does not prove separator feasibility or general body conflict; other constraints already contradict.
- Exactly checked immutable outside-patch material failures: 499 true edges, 630 face areas. Even allocating the full permitted ±8% area interval to every one of the 41 affected faces, and outward rounding exact cross-vector length sums, the total possible old-rest area ratio is bounded by **0.984128691 to 0.984574955**, entirely below the required .999. Cannot restore global fabric area by any move within this region.

**No nonlinear solver executed** because the stated candidate cannot satisfy unchanged material gates. No position adjustment/displacement, added faces, new gap, hidden area relaxation, subset acceptance, dynamic evaluation or wind. This is an exact conditional obstruction for this fixed-domain one-ring idea, not a global theorem that no full-source shell or valid sewn chiton exists. Initial lower same-walk-rest clear state from earlier proof was rechecked before the upper diagnostics; unchanged by this work.

## Judgment and next evidence

Three worst faults:
1. The actual authored upper cloth shape is still wrapped around the upper arms/torso in locally proximate geometry that ordinary source projections do not detect. It is not enough to maintain source vertex gaps.
2. The original collision repair destroys local/rest metric significantly; the exact fixed-domain obstruction excludes a small worst-face repair even independently of the chosen separating direction. Enlarging push distance or merely adding mesh faces cannot resolve those exact contradictory fixed boundaries and frozen area defects.
3. Existing source upper topology lacks independent openings/seams of the selected documented two-rectangle pattern. Material is a body-derived chart, not a genuine sewn sheet with measurable edge/area preservation and sensible slack; visual/physical movement remains unproved.

The appropriate next line is to re-establish a genuine **whole upper material pattern with distinct openings and seams and correct anatomically matched support**, or a coherent full-material boundary configuration, preserving the original validated lower clearance without arbitrary added source normal offsets. Prior rectangle construction/legal material-reference research remains available; it must be tested with this actual current body's setup, not assume neutral dimensions or reuse a different posed rest. Do not repeat this failed fixed-boundary local geometry optimizer with various patch radii or contact weights to manufacture acceptance. The exact local reach proof does not exclude every globally admissible embedding. No wind until actual static full contact and real material gates succeed.

Actual localization across two poses 14.03s (measured after initial authored/setup fixtures), bounded local proof 14.34s after fixture; actual CPU shared machine, not timing benchmark. No additional dependencies, no prototype visuals or CAD manufacturing, no public raw model/geometry upload. No main change. Reproduce from verified old bd97-compatible runtime with authorized GNM using these separate branch scripts, one CPU:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 timeout 160 blender -b --factory-startup --offline-mode --threads 1 --python <candidate-checkout>/tools/localize_chiton_upper_finite_anatomy.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 timeout 120 blender -b --factory-startup --offline-mode --threads 1 --python <candidate-checkout>/tools/probe_chiton_upper_one_ring_necessary.py
```
Aggregate log: `docs/qa/chiton-upper-anatomical-localization-20261225.json`. Existing audited finite helper archives reused unchanged; no external research code or photography copied.
