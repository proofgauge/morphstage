# Whole-band same-material walking-start feasibility: HOLD

2026-12-25 (JST). Research successor to [0eda4f57](https://github.com/proofgauge/morphstage/commit/0eda4f574d34d9c714976df53c266cf6c4526936), not a production change. The goal is the user's actual knee-to-hem movement with preserved fabric dimensions. An already penetrating first frame cannot establish an honest inertial result.

## Identical material, anchors, body

Same previously verified real GNM asset, fixed authored first frame t=0 of `walk_cycle`, `greek_chiton` / youtube_safe linen, same 400 material vertices, 720 triangular faces, 1,120 unique edges (source rows 120–519 of the complete 520-vertex lower garment). Same walk-specific rest, not the independently cut idle rest. The top 40 original positions are **bit-exactly fixed** throughout; all 360 other vertices are free. All 63,496 actual skin triangles plus fixed chiton, chiton_fold, belt and both sandals are included in each finite-contact audit. Both old V/E/F signed sample diagnostics and the full finite pair diagnostic are required; body 8mm and other garment 6mm remain unchanged. The previously measured source-shell 14mm contract does not describe this standalone same-cloth cut, and is not replaced. Every true edge and face area must remain within [0.92,1.08] of that same rest; total area within ±0.001. Previous graph reach test for 57 conditional strict-crossing support tests was necessary only (no positive deficit witness). No claim that the full simultaneous constraints are feasible.

## One bounded candidate, not dynamic fabric

Predeclared 12 sequential linearized feasibility updates, 20mm max coordinate step (a numerical trust box, **ours**, not a physical displacement or textile measurement), existing SciPy/HiGHS one CPU thread, 4s per LP, 120s search-budget check and 210s external whole process timeout. Each step linearizes both edge ratio bounds, both per-face area ratio bounds, and total area. For the currently failing finite-triangle pairs (including unresolved threshold cases), aggregate actual obstacle normals by affected cloth face, weighted with the actual obstacle-face areas. A plane beyond the projected obstacle vertices plus the clearance and twice the archived numerical band constrains every corner of that cloth face. Concurrent signed-inside guides from actual nearest skin samples add local outward constraints. Obstacle triangles are recomputed after every accepted numerical **proposal**; no frozen contact IDs. The local plane is only a sufficient separation construction for the selected normal; it is not a necessary description of all curved surfaces or all valid placements.

The LP minimizes a common dimensionless slack in the material and contact constraints, then minimizes the sum of absolute coordinate steps at the same primary optimum. A slack of zero would only pass the *linear* approximation. The proposed float32 geometry is independently checked against the original nonlinear lengths, areas and complete finite body/layer pairs after each step. We never accept a positive-slack or nonlinear-gate-failing candidate as a usable starting shape. No simulated spring, gravity, wind, bending, mass, damping, friction or material coefficients. The slack/objective and trust box are numerical research choices only. No hidden change to the real material.

## Actual result

| Static metric | Original same walk frame | Final candidate (step 12) | Gate |
|---|---:|---:|---|
| Fixed cut pins | exact | exact | Pass |
| True edge ratio min/max | 0.999998 / 1.000002 | 0.609698 / 3.151429 | Fail |
| Edges outside bounds | 0 | 56 | Fail |
| Face area ratio min/max | 0.999998 / 1.000002 | 0.511552 / 2.927828 | Fail |
| Faces outside bounds | 0 | 46 | Fail |
| Total area ratio | 0.999999961 | 1.009299302 | Fail |
| Actual skin finite pair candidates | 3451 | 4804 | Diagnostic |
| Strict skin face-cross pairs | 126 | 144 | Fail |
| Skin deficit or unresolved threshold-band pairs | 578 (576 + 2) | 717 (714 + 3) | Fail |
| Separate upper garments/fold/belt/sandals 6mm failures | 0 | 0 | Pass for checked layers |
| Original signed V / E / F failures | 3 / 11 / 9 | 8 / 23 / 15 | Fail |
| Worst signed face gap, m | -0.052200 | -0.039300 | Still fail |
| Max displacement from authored source, m | 0 | 0.137939 | Diagnostic |

All 12 steps completed with exact cut pins, but none passed all old gates, including no dynamic preflight. Best skin bad-pair count was 501 at step 2, while this same step had 20 failing edges and 16 failing face areas, and 128 strict crossings; no mixed-frame or selective best metric is eligible. Last linear optimum slack was 6.672775 and tie slack 6.672776. Small residual improvement is not feasibility. At worst step 11, maximum edge ratio 3.378 and maximum face area ratio 4.414. The optimizer did not preserve the material at trial states, so the only appropriate action is rejection.

Additional complete connected-lower-cloth diagnostic: retain the original upper material rows, attach the unchanged pinned cut set, and audit all 960 faces in the original index space. Original/final candidate finite near-pair counts 5,819/5,899, respectively. Under the existing diagnostic, both have zero unrelated unresolved/contact pairs and zero shared-extra-overlap classifications. Both retain **4,040** unresolved shared-vertex/edge topology cases. No fake positive spacing between intentionally connected triangles, no fabric-thickness model, no claim of global self-contact proof. The printed additional_self_gate only denotes absence of those two detected categories; the topology uncertainty remains.

Actual Blender 4.3.2 embedded SciPy 1.15.3 CPU run exited 0 and completed all 12 proposals: 32.56s for the search and repeated old gates, 108.51s including the two full connected cloth diagnostics (not a speed benchmark; shared machine). No dynamic wind arms, no image produced, no visual-grade pass. The script is a failed numerical experiment. Do not transfer its positions to the production system.

## Three worst remaining faults

1. **Body interference remains and increased**; strict crossings 126→144 and bad finite pairs 578→717 despite broad material freedom. The local aggregate support normal cannot represent the entire contact topology.
2. **Material fails spectacularly**; all edges and areas were constrained in the optimization but finite accepted proposals still stretch/compress severely, and the common slack allows large violations. Linearized edge upper bounds especially cannot enforce a bound on a transverse displacement; a second-order geometric condition is necessary. Lower area/edge constraints are nonconvex. A fixed trust box is not a mathematical guarantee of material preservation.
3. **No start for dynamics**; missing verified full same-material admissible state, contact topology uncertainty, and no same-specimen physical coefficients. The timing of hem, sleeves, wind and knee remains untested here.

## Relevant first-party research, consulted 2026-12-25 JST

- [Baraff, Witkin & Kass, *Untangling Cloth*, SIGGRAPH 2003, Pixar own paper](https://graphics.pixar.com/library/UntanglingCloth/paper.pdf), abstract/introduction pp.862–863. The authors distinguish history-dependent collision avoidance from instantaneous global intersection analysis able to untangle some initial conditions; articulated body self-intersection can make contact constraints conflicting. A global intersection topology is a different problem from pushing local triangles along averaged normals. Their paper also explicitly separates plausible production animation from strict physical accuracy. We read the article only, do not copy code/figures or use its artistic method as a material-gate exemption.
- [Bridson, Fedkiw & Anderson, *Robust Treatment of Collisions, Contact and Friction for Cloth Animation*, SIGGRAPH 2002, authors' Stanford paper](https://physbam.stanford.edu/papers/stanford2002-01.pdf), introduction and collision sections. Geometric prevention supplemented by physical contact/repulsion is distinct from arbitrary position repair, and depends on collision-safe initial conditions and reliable handling of vertex-face and edge-edge events. Continuous prevention is not a cure for an already intersecting authored frame. No code copied.
- See the parent evidence and prior textile-identifiability contract for measured linens, bend, mass, damping and contact source limitations. No different textile values have been combined; no physical parameter here.

**Next research boundary:** The negative result does not prove that all full-band embeddings of this material are impossible. It excludes only this finite single candidate. Do not repeat an unbounded sequence of plane weights or native settings. The rigorous next direction is to establish a valid dressing configuration with the *same material rest* and verified exact support motion from a setup pose, using exact nonlinear length/area bounds and continuous finite-contact admissibility or explicit global intersection topology. The previous idle cut was not identical, so it must not be casually reused. Any new start needs all gates, same material, 40 supports, actual body and other layers verified before original walking/wind can be judged. If a body path itself contains incompatible crossings or fixed constraints, that requires a separate explicit obstruction test, not fake motion. No claim of global infeasibility or realistic fabric.

## Reproduction

Run the diagnostic script on the exact authorized matching GNM runtime/pack specified by the parent; source blob and asset hashes are checked. The two finite diagnostic helpers inherited from 0eda4f57 are exact verified blobs. Offline, no new dependencies:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 timeout 210 blender -b --factory-startup --offline-mode --threads 1 --python tools/probe_walk_start_whole_band_constraints.py
```
The actual read-only run loaded those exact blobs into memory instead of changing the checkout. Aggregate log and evidence are stored in docs/qa/walk-start-whole-band-constraints-20261225.json; no body/cloth coordinate arrays, protected model assets, original photography, rendered output or internal user data are published. Main is untouched.
