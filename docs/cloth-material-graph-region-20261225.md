# Necessary unlock region for the failed knee contact chart

2026-12-25 JST. Mathematical/design-only follow-up to [finite cloth contact validation](finite-cloth-contact-validation-20261225.md). This note derives a concrete lower bound on the required material-chart freedom from published existing evidence and authored indices. It performs no GNM evaluation, optimization, cloth simulation, new dependency, new physics, or main change. The garment worker separately owns the actual full-chart diagnostic.

## 1. Exact failed model

[ebdc0369fb9768d7c719b4b6b8d4dcab85ca1864](https://github.com/proofgauge/morphstage/commit/ebdc0369fb9768d7c719b4b6b8d4dcab85ca1864), [description](https://github.com/proofgauge/morphstage/blob/ebdc0369fb9768d7c719b4b6b8d4dcab85ca1864/docs/knee-finite-contact-feasibility.md), [aggregate evidence](https://github.com/proofgauge/morphstage/blob/ebdc0369fb9768d7c719b4b6b8d4dcab85ca1864/docs/qa/knee-finite-contact-feasibility.json), [diagnostic source](https://github.com/proofgauge/morphstage/blob/ebdc0369fb9768d7c719b4b6b8d4dcab85ca1864/tools/probe_knee_constraint_feasibility.py) read 2026-12-25 JST.

Same ordered athletic walk, frame 2 at 2/24 s, long Greek chiton .88, external wind zero but existing relative-air term retained. Existing finite right-knee crossings 63, pairs below 8 mm 169. The solve targets six contacting cloth triangles; their 1-ring gives 19 movable vertices, other 501 fixed. Phase I converged numerically but kept 104.12260 mm of support slack, and exact checks found new and remaining intersections/deficits. No adoption. Repeated calculation of the failed iterate is unnecessary here.

For each contacting cloth face c, the experimental support plane uses a unit area-weighted direction n_c from actual consistently oriented knee faces, and h_c=max dot(n_c, actual witnessed body face vertices)+8 mm. The condition n_c·x_v≥h_c applies to each of that cloth face's three vertices. This is **sufficient**, not necessary, to separate those finite triangles. Case depending on a stronger halfspace may be infeasible even though some exact finite-feature contacts could have another solution.

Keep body/layer separation 8/6 mm, existing shell source gates where relevant, and the same 0.01 mm diagnostic band. Keep unchanged global p95/max absolute log strain, hem perimeter change ≤0.5% of old, new-pair identity, signed-body and self/intersection gates. This phase-I experiment additionally imposes individual edge/area absolute-log no-worsening +1e-5; retain this stronger experimental rule, not a replacement for the global p95/max condition. At e=(a,b), rest length R_e and actual old length C_e, the experimental **upper** constraint used below is

U_e = R_e exp(|log(C_e/R_e)|+1e-5).

The lower bound R_e exp(-|log(C_e/R_e)|-1e-5), area constraints analogously, and meridian and post-float32 verification still matter independently. Large old max ratio 4.332 is not permitted real-linen strain. No new material properties are obtained from any of these bounds.

## 2. A concrete lower bound follows from the authored topology

Read [blender/lib/chiton_lower.py](https://github.com/proofgauge/morphstage/blob/ea376cb346b2c20949462996462a7499c18d5333/blender/lib/chiton_lower.py), [schema/chiton-lower-experiment.json](https://github.com/proofgauge/morphstage/blob/ea376cb346b2c20949462996462a7499c18d5333/schema/chiton-lower-experiment.json), and [wardrobe.py#L585-L600](https://github.com/proofgauge/morphstage/blob/ea376cb346b2c20949462996462a7499c18d5333/blender/lib/wardrobe.py#L585-L600). The model is an open-top and open-hem loft, independent lower layer (hips/spine skinned) overlapping the separate upper chiton shell, not a verified physically sewn complete garment. Treat the top ring as the operational fixed waist boundary in this experiment (40 rows/IDs 0..39, confirmed with garment worker); do not infer a true historical seam/anchor model from this topology.

40 circumferential segments, 12 vertical stacks, 13 rings. 520 vertices, 960 triangles and 1480 distinct fabric edges (520 horizontal +480 vertical +480 diagonal). Vertex id=40r+j (r=0..12, j=0..39 modulo 40). Two faces per cell: id 80r+2j has vertices a=40r+j, b=40r+(j+1 mod 40), c=40(r+1)+j; id 80r+2j+1 has b,d=40(r+1)+(j+1 mod 40),c. This is enough to identify material graph neighbours without seeing any raw body or garment geometry. Circumferential wrap is intentional; do not connect spatially nearby but unrelated layers/hem folds.

The six support face IDs in the existing evidence imply the following zero-based vertices exactly:

| face | material vertices |
| ---: | --- |
| 535 | 268,308,307 |
| 536 | 268,269,308 |
| 537 | 269,309,308 |
| 614 | 307,308,347 |
| 615 | 308,348,347 |
| 616 | 308,309,348 |

Their core is S={268,269,307,308,309,347,348}: 7 vertices. Define B_k={material vertices at shortest **unweighted topological edge count** ≤k from any seed S}; k=1 equals the source function's one-ring active set (all vertices of triangles incident to core).

Hand enumeration from regular triangle topology of this specific, non-wrapping neighbourhood:

| ring-row r | core S columns j | B1 columns | B2 columns |
| ---: | --- | --- | --- |
| 4 | – | – | 28–31 |
| 5 | – | 28–30 | 27–31 |
| 6 | 28–29 | 27–30 | 26–31 |
| 7 | 27–29 | 26–30 | 25–31 |
| 8 | 27–28 | 26–29 | 25–30 |
| 9 | – | 26–28 | 25–29 |
| 10 | – | – | 25–28 |
| total | 7 | 19 | 37 |

The 19 matches the source trial. This enumeration is topology only, no new mesh coordinates or asset export.

**Concrete impossibility witness.** Existing strongest path proof: face614/vertex308, fixed vertex311, path 308→309→310→311. Required normal separation from old fixed endpoint =354.18564205996995 mm; sum of allowed maximum edge lengths along that path=271.47175333610096 mm. Difference=**82.71388872386896 mm**, far beyond the existing 0.01 mm detection band. Since material edge 309→310→311 uses only two edges from core vertex309, and no edge can change column by more than one (modulo40), vertex311 (r7,c31) has minimum topological distance **exactly 2** from this core. It lies outside B1 but inside B2.

Thus **proof for these fixed support planes and edge caps only**:

- A monotonically enlarged free set that retains the initial 19 must include id311: at least 20 distinct free vertices. This is not a claim that 20 is the minimum among arbitrary differently selected patches.
- If the policy is whole material-neighbourhood rings, the smallest still-plausible candidate radius is at least 2, and B2 contains 37 vertices. This is a *lower bound*, not demonstration that the 37 are sufficient or unique. It leaves fixed top ring r0 and hem r12. Unweighted ring radius does not define a physical distance or support a strain calibration.
- Even if id311 is unlocked, the same three-edge bound requires n_614·(x_311-old_311)≥82.71388872386896 mm under zero support slack; allowing only the pre-existing 0.01 mm support slack would still require ≥82.70388 mm. Here n_614 is the exact source experiment direction, with no new applied force. It follows from the same path inequality with endpoint variable, not from tuning a solver. It is **necessary displacement along a particular conservative plane normal**, not extra fabric length, not 82.7 mm physical cloth push, not measured knee force. The failed one-ring candidate's max displacement 48.98 mm is a prior output, not an added displacement cap.
- The certificate can become stronger with a shorter weighted path; the published 82.71 mm remains valid for this path. No amount of further free-region enlargement alone can remove the necessary displacement of 311 while this particular halfspace, node identity and path caps are retained. The actual contact constraint may, however, be reformulated truthfully with finite features instead of this stronger halfspace. Do not loosen the existing 8/6 mm checks.

All numeric conclusions above are algebraic or read from existing evidence. There is no new tested pose, no computed global reachable region, no clothing quality approval.

## 3. Full graph propagation: necessary region, not solver

For the same fixed source baseline, let G=(V,E) be the immutable material graph, using the same individual U_e for **all** edges the experiment might activate (including boundary-crossing edges). This is a direct whole-chart extension of the previously stronger local rule, not weakening it or substituting a global uniform stretch factor. Do not update U_e from intermediate candidates; that would accumulate strain. Let H be the list of support constraints (v,n,h), one for each of the 18 source cases. Let D(v,a)=min over paths from v to a of sum U_e, in matching world units. U_e≥0. If all allowed upper lengths are respected, then for any endpoint a

n·x_a >= h - D(v,a).    (1)

Proof: for each graph path, n·(x_v-x_a) ≤ ||x_v-x_a|| ≤ sum lengths ≤ sum U_e. Taking minimum over paths and n·x_v≥h gives (1). The proof holds even across fixed or moving nodes and for multiple components separately (unreachable D=infinity; no conclusion); n must be unit. The graph distance D is a bound based on material edge capacities, **not** a geodesic along actual folded cloth, not a body-space radial selection, and not a physical force. It can be calculated with a simple shortest-path graph walk independently of the nonlinear solve; existing [path_upper_bound L42-L66](https://github.com/proofgauge/morphstage/blob/ebdc0369fb9768d7c719b4b6b8d4dcab85ca1864/tools/probe_knee_constraint_feasibility.py#L42-L66) already uses a restricted material-edge version on the one-ring with traversal terminating at fixed exterior vertices.

For each a in V, each support constraint k gives

delta_k(a)=h_k - n_k·old_a - D(v_k,a).

- If delta_k(a)>0 with certified margin, a cannot remain fixed at its original position, and n_k·(x_a-old_a)≥delta_k(a). Persist the witness original vertex and support IDs, path and bound. The union M of all such vertices is a **mandatory movable set**, hence old_active ∪ M is a necessary lower bound for monotone local expansion. One can also express all propagated inequalities directly; a point needed by multiple directions must meet them all. Distinct directions must not be collapsed into one scalar distance-to-seed or averaged; only for identical n can max_k(h_k-D(v_k,a)) be combined into one directional bound.
- If any immutable waist attachment a in W={0..39} belongs to M, then this source halfspace/edge-cap conjunction cannot be satisfied by any free-region size that respects the fixed waist. Stop this specific stronger model, no repeated optimizer calls. This is not a conclusion about a true garment under exact finite contact or differently fitted legitimate rest geometry. The shortest-path certificate remains true if other constraints also restrict motion. If no waist vertex is forced by this screen, record **necessary screen only**; not feasible or an instruction to expand to the entire garment.
- Topological ring lower bound is max_{a in old_active ∪ M} d_edges(S,a), where W stays frozen. B1 cannot work here because 311 is forced; at least B2. The core touches ring-row6 nearest the waist, ring-row8 nearest hem, so B4 can first reach the free hem, B6 the top boundary if it were not protected; these are combinatorial facts, not recommendations to unlock either.
- This single-anchor test is not sufficient. For a given contact support v, every fixed anchor a supplies a ball ||x_v-old_a||≤D(v,a), and the contact halfspace must intersect all such balls. Two anchors below a support plane can fail even when their separate radii exceed their required individual projection. Use the disk bound in the previous note, with path capacities replacing one-edge radii. If a certified pairwise contradiction involves two currently fixed nodes, at least one must become movable; not enough information to say which. A full simultaneous feasibility relaxation of **upper edge lengths plus plane inequalities plus fixed anchors** is convex, but passing it still omits lower edge bounds, areas, p95, exact contact and trajectories. A certified infeasible relaxation implies the restricted full problem is infeasible; an optimizer no-convergence/status string does not. The actual finite-face problem is more general than the sufficient halfspace model.

### Numeric witness contract and a small cost bound

Use the same baseline stored precisions and units; normalize n exactly as source and include arithmetic error. For a positive witness use a valid explicit path and a rounded/upward-bounded sum of allowable lengths plus a conservative lower bound on required normal reach; a positive excess (above the existing 0.01 mm numeric band for reported contradictions) is a safe certificate. Do not report small within-band contradictions as confirmed or convert them to a proof of safety. If using a shortest-path value to claim *absence* of path contradictions, ensure a conservative **lower** distance bound and upper required projection in that check; otherwise an underestimated/overestimated distance can lead to false certainty. In ambiguous rows report unresolved. A shortest-path winner need not be unique; deterministic original-ID order and recompute its path sum for the witness.

A graph walk from each of ≤18 source constraint starts on 520 vertices and 1480 undirected edges can be specified as ≤18 independent heap-based shortest-path passes (O(18·(E+V)log V), memory O(E+V) per pass), or reuse distances for repeated starts. No actual compute cost measured here. This is not optimization or adaptive tuning. Same-direction averaging can invalidate the result; distinct material edges remain distinct and do not use nearest Euclidean points. Incident faces and edges touching any selected region still must all be checked, including outside-region neighbours attached to fixed nodes and unrelated garment layers. Check waist and seam boundary identity, not arbitrary distance from hip centre.

### Analytic diagnostic controls (design only)

- Chain vertices 0–4, each edge upper 10 mm, projection of all old points 0 along n, constraint at v=0 needs h=35mm. D(0,j)=10j. Mandatory set for this inequality 0,1,2,3, deficits 35,25,15,5; node4 has no positive bound. If node3 is immutable, no expansion works under this conjunction; if only node4 is fixed, this screen does not disprove feasibility but does not prove area/material constraints either. Geometry is invented solely for testing the inequality logic, not garment data.
- Same old positions and h, suppose a cheaper alternate material path reduces D(0,3); it strengthens the required displacement, not weakens it. Delete an edge only if absent from actual topology, never to avoid a proof. Symmetric loop split: circumferential 39↔0 neighbours must be adjacent even when vertex ID jumps.
- Two incompatible support inequalities n·x_v≥8 mm and -n·x_v≥8 mm on a wholly free vertex: mandatory set alone finds no fixed-anchor obstruction, yet the two have no common solution. This is why passing the graph screen does not prove the prescribed halfspace problem.
- Same path tested after rigidly rotating/translating the whole configuration and its plane: delta remains invariant (h transforms with plane origin, edge capacities unchanged). Disconnected vertices are unknown through that component, not falsely forced by a 0-distance initialization.
- Boundary witness with positive margin larger than arithmetic tolerance; rerun using its explicit edges and outward-bounded upper sum; confirm a near-0 residual is unresolved, not rounded to success. The 311 witness is much larger than the band.

## 4. What additional observation is required for an exact necessary-domain map?

Current public evidence provides core topology, support face identity/touched-face counts, one maximal path proof, some margins and aggregate metric statistics. It does not publish the per-edge cap array nor each support plane's normal/offset/full vertex projections. We therefore cannot derive the whole set M, a further necessary ring radius, or a necessary obstruction at the immutable waist from those aggregates alone. The independently assigned garment worker may now calculate those from the same already authorized pack and exact ordered pose; no duplicate actual frame replay or solver here.

Minimum data for the screen (local only if asset-derived; no raw asset/model upload):
1. Immutable material graph IDs/edges and baseline rest lengths R_e and actual old lengths C_e, or exact derived U_e intervals for every relevant edge of the full 520-node graph; reject degenerate rest edges. Same saved float/reference precision throughout.
2. All 18 constraint vertex IDs, corresponding unchanged six plane orientations/support offsets (or equivalent h_k-n_k·old_a projections for all vertices) and numeric error bounds. Record which finite body faces generated each plane and confirm orientation using source procedure; no refitting the normal to obtain a tolerable region. Topological seed S and immutable waist/boundary IDs, plus any actual sewn/pinned pairs. The operational waist assumption is not evidence of real construction.
3. Same original pose, shape, layer/mesh version, storage precision/reference, one-ring verifier, material and clearance thresholds, validated source checksum. Locally derive M (mandatory set), max d_edges(S,M), forced-boundary IDs and worst witness projection/path, unresolved count. Retain which published result was an aggregate versus a measured per-element value.
4. For reproducibility publish original source/design, code hash, compact necessary-domain counts/ring indices and strongest derived witness with units, not proprietary raw coordinates or transferred scanned-body/garment data. The earlier validation code can regenerate the same authorized inputs where allowed. The Dijkstra map is **one frozen pose only**, not a whole walking cycle.

If W is contradicted, do not fire a larger optimizer at the same patch; choose a justified later finite-feature scheme or separately validated fit, while retaining existing acceptance gates. If no fixed waist contradiction, region lower bound is useful for planning one candidate, not carte blanche to loosen anchors or turn the hem into a rubber sheet. Any future candidate must pass independent full finite-distance/body-side/layer/self checks, both absolute target gap and existing no-new-pair identity, global p95/max and individual edge/area/meridian no-regression, waist/boundary, hem perimeter and float32 storage checks, plus continuous trajectory and cause/phase gates from the previous notes. The path screen cannot supply a physical time delay.

**Decision: known lower bound B2 (37 points for a whole-ring policy retaining original source conditions), equivalently at least 20 under monotone arbitrary-domain enlargement; individual 311 compulsory and large directional lower bound. Exact minimum necessary set beyond this and actual feasibility HOLD**, pending the independent full-graph derived measurements. No additional CPU experiment, paid dependency, production change or claim about a physical linen chiton.
