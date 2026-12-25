# Paired boundary material graph: upper top edges pass; direct fixed-lower sewing infeasible

Base [c5afe22b](https://github.com/proofgauge/morphstage/commit/c5afe22b362f699cafe96c5a51609a9b37558f94). Exact previous static opening/shoulder probe Git blob 4faf798ea4263d991152b4e310a194a6452b62a0 replayed, 3 fixed clear opening loops and both fixed finite-safe shoulder polylines unchanged. Same current GNM morph, actual idle .36 s, and retained lower seed with its 40 exact internal cut pins. No skin or opening placement adjustment, cloth surface, loft, image, dynamic force, new material property or default change.

## One historically motivated boundary assignment

Harold Koda, Met Costume Institute, [The Chiton, Peplos, and Himation in Modern Dress](https://www.metmuseum.org/essays/the-chiton-peplos-and-himation-in-modern-dress), checked 2026-12-25 JST in prior studies: one documented chiton construction uses two rectangular sheets joined at the sides and secured along portions of the upper edges, leaving the head and arms clear. We use this as the topology motivation only. Other variants exist. In particular the following split, seam lengths and lower material join are **ours**, not authentic artifact dimensions; a directly joined independent modern lower source shell is not a historical chiton requirement. No photograph or external model is copied.

Define the actual torso lateral axis from left/right posed shoulder joints projected horizontal. The perpendicular anterior sign is determined by the horizontal actual eye-center to head-joint relation (projection +84.144 mm, positive world z). For the neck ring split exclusively at the two **existing** clear shoulder anchors; for each arm ring the upper anchor is already fixed, and the opposite side-join endpoint is the lowest world-up vertex of the same existing ring, not an optimized length location. Each ring has two source-edge arcs between those endpoints. The plane-side classification toward the actual anatomical anterior axis assigns front and back; no arbitrarily symmetric split or forced equal arclength. Chord-side classification is a floating anatomical measurement with a numerical ambiguity HOLD, not a replacement for the prior exact finite-distance audit. All three actual rings have well-separated interior arc vertices on opposite sides of their split chords.

|Actual unchanged ring|Anterior arc (mm)|Posterior arc (mm)|Anterior/posterior source edges|
|---|---:|---:|---:|
|Neck|312.828221–312.828230|217.110536–217.110543|9 / 7|
|Left upper arm|230.997877–230.997885|228.961436–228.961444|8 / 8|
|Right upper arm|228.794761–228.794769|230.481495–230.481503|8 / 8|

The neck arc is genuinely asymmetric for the chosen endpoints (95.718 mm greater anterior length). Replacing both with half the ring circumference would change the sampled geometry; we do not. Minimum anterior/posterior chord-side separation at interior vertices for these assignments: 13.545, 23.182 and 22.674 mm respectively. The existing loops, body distance and straight-to-shoulder endpoint positions remain unchanged. Individual arclengths are bracketed from exact stored binary32 world positions with integer nanometre length bounds.

For each panel the upper edge follows left-underarm → left-arm opening arc → shared left shoulder seam (reversed) → neck opening arc → shared right shoulder seam → right-arm opening arc → right-underarm. The front and back are separate flat material-coordinate chains; their boundary orientation is opposite at the sewing identification. Every one of 48 physical ring source edges occurs exactly once across the two top paths. Every one of 25+26 shoulder segments occurs exactly twice with identical world endpoints and paired material reference length. Both paths are topologically continuous. No body points are copied to construct a cloth surface.

## One exact rational paired material allocation for those top edges

Existing diagnostic edge ratio gate is [0.92, 1.08]. For stored world segment length d represented by rational interval [d_lo,d_hi], its permissible reference rest length is contained in the conservative outer interval [d_lo/1.08, d_hi/.92]. Both panels have the same shared shoulder rest contribution S; let F and B be the independent sums of their unpaired opening rest intervals. A necessary common width interval comes from

```
W in S + intersection(F, B).
```

The actual selected shoulder world arcs total 557.288914–557.288965 mm, so shared rest is in [516.008254,605.748875] mm. The opening rest intervals from front and back intersect in [715.389684,735.384228] mm. Thus **every** equal rectangle compatible with the fixed top paths and existing true edge ratios must have width in the conservative outer interval **[1,231.397938,1,341.133103] mm**. This interval is a necessary bound not dependent on the one chosen material allocation.

A concrete boundary-only witness assigns each shared shoulder segment one common rational rest length (midpoint of its actual length interval). Allocate the unpaired opening segment rest lengths proportionally to each panel's actual-length midpoint references and make their total common mean the shared unpaired rest target. This creates two equal straight material edges exactly, with no geometry movement and no change to the existing lower material. This is a new **numerical proposed upper boundary dimension**, not measured fabric or a reset of existing cloth rest. No stiffness, bending, damping, actual weave, or full cloth metric is inferred.

|Boundary quantity|Front|Back|
|---|---:|---:|
|Actual upper edge path (mm)|1,329.909773–1,329.909849|1,233.842381–1,233.842455|
|Exact chosen equal reference width (mm)|1,281.8761145|1,281.8761145|
|Factor on unpaired opening references|0.937830185|1.070997634|
|True edge ratio interval|0.999999645–1.066291155|0.933708848–1.000000355|

**Boundary graph only passes:** all 76 front and 74 back top-segment rest/world ratios inside unchanged [0.92,1.08], exact paired shoulder-segment rest differences zero, same equal flat-edge width. The two flat material coordinate intervals for each paired shoulder are not the same global x positions:

|Sewn segment|Front material x (mm)|Back material x (mm)|Exactly equal constituent pairs|
|---|---:|---:|---:|
|Left|216.636786–493.410584|245.217161–521.990959|25|
|Right|786.790337–1,067.305478|754.515833–1,035.030974|26|

These different offsets must be paired by each local seam's material arclength, not by welding equal x or array column indexes. Back-panel oriented boundary is oppositely sewn along the same material lengths. There is still no side-seam path, fabric surface, area or diagonal edge check. The prior shoulder connection geometry proof and this boundary graph necessary result do not certify any upper cloth face.

## Actual fixed lower topology before attempting any faces

The retained lower mesh has two actual degree-two boundary loops of 40 vertices. Its true top boundary is source rows 0–39 (retained static upper rim); the internal 40 dynamic cut pins at source rows 120–159 are **not** a topological opening. All edges of that pin row have two incident faces. Keep the complete original 520-vertex lower with its already fitted same-walk-rest 400-vertex band. For true upper rim rest, use only the stored material of the retained current idle rows; for the internal cut use the immutable walk-rest ring. Do not substitute between poses or reset rest dimensions to the actual posed ring. Full lower coordinates and model rest arrays remain byte-exact.

|Actual material section|Rest circumference (mm)|Posed circumference (mm)|
|---|---:|---:|
|True retained upper rim|1,582.124781–1,582.124821|1,582.124743–1,582.124783|
|Internal 40-pin support row (not a seam)|1,756.399015–1,756.399055|1,756.526348–1,756.526388|

Using the fixed lateral extreme points of the true rim and the same anterior rule, front/back retained material arcs are 792.262632–792.262652 mm and 789.862149–789.862169 mm. Both parts are already unequally long. The actual old retained top-rim line passes a separate whole-skin finite 8mm check (8 candidates, zero below/band/unchecked; min of those examined pairs 53.109971 mm, not asserted the global skin minimum among AABB-rejected pairs). The old active lower material/rest and external contact gates also remain pass.

### Decisive necessary contradiction: direct one-to-one material seam

For two equal rectangles of width W with no gather/cut/extra material join, the two bottom material edges total 2W. A direct one-to-one matching of all rest edges to the fixed true lower top ring must therefore obey 2W=C_lower_rest. The fixed rim permits W only **791.062391–791.062411 mm**. This cannot intersect the **necessary 1,231.397938–1,341.133103 mm** interval of the already clear top-boundary graph: at least **440.335527 mm per equal panel** missing from the fixed lower material boundary. The actual front and back retained rim halves also differ, strengthening the constraint for an exact per-panel correspondence. This contradiction uses the entire previously allowed top-edge strain range, not just the particular 1,281.8761145 mm rest width witness.

Even if equal material matching were waived, a one-to-one placement of the entire upper bottom edge along the fixed posed rim would require `C_lower_posed / (2W) >= .92`, by the lower bound on each actual/rest edge ratio. The fixed posed rim would allow at most **859.850426 mm** width under that generous condition, still at least **371.547512 mm per panel** short. The greatest possible actual/rest circumference ratio under the allowed top width is only **0.642410**, far below .92. This is a necessary proof **before generating a triangle** that this direct sewn upper/lower variant is infeasible. No pressure, area rescale, extra meshing or contact solve can remove this metric contradiction. It is not a proof all historic chitons or physically gathered seams are impossible. Any future gathering/pleat, separately cut panel, independent upper garment, or alteration of the lower material must be a distinct explicitly specified construction, not a many-to-one index weld, invisible compression, or source-rest reset. In particular a real gather must retain the extra material length in a 3D supported interface, not collapse it onto the same fixed line.

The fixed underarm endpoint to same-side lower rim point straight chords are left 385.320975–385.320976 mm and right 384.487436–384.487437 mm. The old edge maximum ratio alone makes shared side-seam material length at least 356.778681/356.006885 mm respectively. No finite-safe side-seam lines or panel heights are asserted; the direct bottom-edge contradiction already blocks this layout before additional construction.

## Evaluation and reproducibility

Three largest remaining faults: (1) fixed lower material perimeter and required upper width are mathematically incompatible for a direct one-to-one seam; (2) the paired upper boundary graph still has no planar area, diagonal constraints, stable side-seam routes, or physical gathered material interface; (3) natural dressing/continuous motion, real cloth properties, knee lag and wind are wholly unvalidated. **Whole garment HOLD.** Do not generate a new loft by stretching or shrinking the fixed lower. A next distinct design decision would specify a real material gathering topology or a different seam arrangement with all rest metric and finite contact constraints explicit.

Same official GNM SHA256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353, Blender 4.3.2 offline single CPU thread. Prior opening replay 38.499 s, prior joint shoulder route replay 10.292 s, new boundary graph and lower necessary measurement **0.347 s**, exit 0. Prior three opening/shoulder results, 8/6 mm finite thresholds and prior lower checks unchanged. Eight independent small tests passed: asymmetric anatomical partition, reversed ring invariant assignment, ambiguous single-edge arc HOLD, exact reverse/partition edge identity, matched shoulder references, equal-width boundary assignment, incompatible fixed lower even with world edge allowance, and excess top asymmetry incompatible with equal width. Synthetic fixtures are mathematical ours, not cloth material measurements. No dependencies added, no cost.

```sh
python -B tools/probe_chiton_boundary_material_graph_controls.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
  --python tools/probe_chiton_boundary_material_graph.py
```

Run against the exact archived source tree. The script verifies the previous exact source chain and official weights. Aggregate evidence in `docs/qa/chiton-boundary-material-graph-20261225.json`; no raw body vertices or third-party geometry uploaded. Upper mesh/faces generated = 0; no images, loft, dynamics, wind, main/runtime edits.
