# Both-eye finite-contact joint constraints at the worst existing gaze key (HOLD)

25 December 2026 JST. Exact same athlete, official eye pivots, two optical eye surfaces, world-target trajectory, prior passive lid shape and all old strict/sensitive predicates. Base main b33712c8facedd6fec6c865a086f899a95612d4a. Nothing in the production runtime changes. Source only, no raw asset redistribution or new dependency. Actual independent nine-key observation 20.155 s; exact one-mesh program including repeated nine-key observation 39.955 s. Total approximately seven minutes including analysis and source review.

## What this study tests and what it does not

The prior [one-site study](https://github.com/proofgauge/morphstage/tree/f2ba5fe5d749774de88141890d64545ba829eab0) distinguished a closed exterior shading shell and an open posterior inner shading surface. Its tangential local study removed three selected right-eye finite crossing faces, not all crossings. GNM's [official containment test](https://github.com/google/gnm/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_numpy_test.py#L717) and [separate optical lighting passes](https://github.com/google/gnm/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/prediction/fitter/visualization/gnm_studio.py#L820) do not label independent anatomical anterior and posterior eye/lid tissue.

Primary references used in the previous study, re-used here on 2026-12-25: [Bérard et al. real-eye capture, photometric and geometric reconstruction](https://la.disneyresearch.com/wp-content/uploads/High-Quality-Capture-of-Eyes-Pub-Paper.pdf#page=1), [author real-eye/reconstruction image](https://la.disneyresearch.com/wp-content/uploads/High-Quality-Capture-of-Eyes-Image-1024x160.png), [Knop et al. actual lid margin and wiper histology](https://onlinelibrary.wiley.com/doi/10.1111/j.1469-7580.2011.01355.x), [Feng & Simpson actual OCT central and limbal corneal thickness](https://pubmed.ncbi.nlm.nih.gov/15894917/), [Neog et al. actual high-speed gaze acquisition with skin displacement](https://www.cs.ubc.ca/research/eyemoveweb3d16/Interactive%20Gaze%20Driven%20Animation%20of%20the%20Eye%20Region.pdf#page=5). Neither a physical tissue intersection nor a true gaze-dependent skin displacement measurement follows from the shading surface coordinates. No copied source model/texture/image. All candidate displacement bounds and point samples below are **ours**, not calibrated human lid motions.

Use exact prior [world gaze](https://github.com/proofgauge/morphstage/tree/1620f1207dda78076a6044bbce1b59531157de71), [passive lid follow](https://github.com/proofgauge/morphstage/tree/7ca8202acbd91e37090a5070a19a72dc28e62ef5) and [two-shell observation](https://github.com/proofgauge/morphstage/tree/f2ba5fe5d749774de88141890d64545ba829eab0). Pinned source identities verified by both scripts. Fixed actual Body pack SHA256 5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7; official weight SHA256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353. No raw assets, images, arrays, or external textures included.

## Necessary-condition audit before trying any candidate mesh

For each of the exact nine old key times, enumerate distinct (side, shell, exterior skin face) hits new against either original reference (same-head zero-eye and initial target); combine strict/sensitive face sets, not pair counts or a maximum across eyes. Strict and sensitive union counts agree in this fixture.

| t sec | residual face/shell union | full previous support | partial support | largest inner first-hit radial decrease mm |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 1 | 0 | 1 | 0 |
| .100 | 1 | 0 | 1 | 0 |
| .120 | 8 | 7 | 1 | -.636481 |
| .141 | 19 | 18 | 1 | -1.483205 |
| .147 | 19 | 18 | 1 | **-1.519113** |
| .1471 | 19 | 18 | 1 | -1.519101 |
| .200 | 19 | 18 | 1 | -1.487466 |
| .520 | 12 | 10 | 2 | -.816522 |
| .650 | 12 | 10 | 2 | -.816522 |

Choose the worst by maximum residual union, then strict sum, then largest inner first-hit loss, then earliest time. This selects .147, not the previous nearby .1471 selected-site time. There are left inner 9, right inner 9, right outer 1 faces at the worst key.

Three tests clarify why there is no simple impossibility proof from the earlier source support alone:

* No residual face is wholly outside the previous positive-weight support; no strict or sensitive finite skin edge crossing in the residual face set has both endpoints fixed. We test the exact old segment/triangle predicate. A fixed skin edge strictly crossing a fixed optical triangle would survive any third-corner motion and thus give an immediate impossibility certificate, but there is none here.
* Every current exterior shell has center winding 1, closed consistent orientation, and all its outward face plane distances from center positive (minimum >13.88 mm). Consequently transverse radial rays exit rather than re-enter. Preserving the closed-shell signed distances at vertices whose signs are opposite would require a finite face intersection by continuity. For a robust certificate we look for endpoints with opposite signs, each separated from the shell by >1 um, and verify the signs against actual solid-angle winding. There are **zero** such new exterior faces in all nine keys. This 1 um value is only a certification separation, never a relaxed contact gate. The right outer residual actually includes a near-shell reference corner (about -0.000033 mm at .147), so a robust sign-straddle impossibility is not demonstrated; it is not a zero-contact pass.
* The inner optical shell has a rear aperture and no interior solid-volume certificate. Its radial first-hit losses are useful to diagnose the change in optical shadow geometry but do not prove epithelial depth.

## One joint tangential field and point feasibility

For the worst frame only, all residual face corners of each eye are seeds. Use all previous positive support, old canthal/boundary fixed weights, multiplied by an extra 2 mm geodesic distance feather from the union of residual corners (ours). This gives 48/60 modified vertices for left/right; 15/16 seed vertices. All other vertices remain exact. Do not change the existing passive signed outer radial distance at any moved vertex; this also conserves partial-support offsets rather than replacing them with full reference offsets. Each chosen direction is a common local head tangent coordinate within a fixed 0.5 mm bound (actual total displacement can differ slightly when following the real curved shell; no outward gain). One fixed 0.05 mm disk lattice has 317 directions per eye. For each direction evaluate the three material face corners, three edge midpoints and centroid of each residual face (63 left, 70 right probes including shared corners). Require radial first-hit clearance >= max(min(same-head reference,0), min(initial reference,0)) as a sampled **surrogate**. For inner surface this is not signed volume. We evaluate point constraints numerically and select exactly one vector per eye by least worst deficit, least total deficit, minimum tangent command, deterministic tie. No complete mesh is evaluated during the point grid. No point or finite-contact thresholds retuned.

| | left | right |
| --- | ---: | ---: |
| independently sampled feasible seed vertices | 11/15 | 13/16 |
| independently sampled infeasible seed vertices | 4 | 3 |
| worst independent best seed deficit mm | .144156 | .215632 |
| common vector with all seed constraints | 0/317 | 0/317 |
| common vector with all 7-probe constraints | 0/317 | 0/317 |
| zero-vector worst probe loss mm | .339074 | .438394 |
| best common probe deficit mm | .228268 | .227162 |
| selected local tangent vector mm | (+.45,+.15) | (+.45,-.20) |
| command norm mm | .474342 | .492443 |

Both the shared-vector and even independently sampled seed conditions fail. This does **not** certify impossibility over a continuous 0.5 mm disk, an arbitrary independent smooth field, or a different anatomical support.

One exact additional necessary condition **is** conclusive for this 2 mm patch family: the previous tight shape failure is edge 31550–31553 (length ratio 1.2998235772 versus old maximum 1.25). Both its endpoints lie outside this new joint local patch. Any deformation supported only on the tested patch leaves its coordinates and ratio exactly unchanged. Full acceptance is thus impossible within this family even if all point constraints could be solved. We still run one selected actual mesh as a diagnostic of exact finite contact and shape, not as an acceptance claim.

## One complete actual mesh

The old strict and sensitive finite face contact sets (all skin triangles tested, two old references, same pair classification) are preserved as gates. Existing shape ratios, no flips, contact severity, self-pairs, exact actual runtime readback, projected aperture and unchanged-eye source are tested. Neither geometry nor contact thresholds change apart from the selected local surface patch.

| actual residual face / side / shell | old | one mesh | removed | new identities |
| --- | ---: | ---: | ---: | ---: |
| left outer | 0 | 0 | 0 | 0 |
| left inner | 9 | 8 | 1 | 0 |
| right outer | 1 | 1 | 0 | 0 |
| right inner | 9 | 6 | 3 | 0 |
| union sum | 19 | 15 | 4 | 0 |

Strict and sensitive sets have the same counts and the same removed/remaining/added counts in this fixture. No relocated exterior face identities were found. Existing maximum new count across both eyes and old references 9 -> 8. Deepest new radial, non-socket, iris and pupil crossing counts remain zero. Worst outer radial delta to the old references remains -.0858864 mm.

Actual geometric costs: left/right tangent maxima .474164/.492249 mm, total movement .488174/.522393 mm (follows actual shell geometry), outer radial stand-off error <=.000030055 mm. Non-target vertices and all optical eye geometry byte exact; actual GnmScene character body/joints identical to pinned runtime before the local research patch. New nonadjacent skin self-pairs 0/0, no flips. Local edge range .66944–1.27790, area .50944–1.29531, **25** new local tight shape violations; entire old lid support edge .66951–1.29982, area .50731–1.39209, **29** tight violations instead of the earlier one. Old broad shape bounds still pass, but not the required tight small-motion gate. Optical views yaw 0/-15/+15 pass the unchanged old aperture gate, min iris .751445, min pupil .976190, min sclera 238 pixels. Visible iris and pupil do not establish physical contact, natural appearance or successful geometry.

## Worst remaining faults and decision

1. 15 new exterior face/shell contacts still remain, and the existing strict-maximum count remains eight; therefore the unchanged finite contact gate fails. No complete continuous-time candidate is validated.
2. The actual joint patch distorts the previous lid shape: tight violations 1 -> 29, including an immutable length violation outside the chosen support. Existing local-tangent family is provably insufficient for the whole unchanged shape gate, and its point grid is already infeasible.
3. The true two-layer margin, continuous opacity transition, tear film and actual time-dependent tissue slide are not independently identified in GNM's optical geometry. More displacements on this same patch do not resolve that identifiability limit. Human timing/appearance across actor profiles remains unproven.

**HOLD.** Stop repeated same-family geometric tuning. A reasonable next research requirement is a separately identifiable lid boundary/support model that handles the existing deformed edge as well as contact, with physical anterior/posterior margin sources (not assume these tissues already exist in either shell) and a measured skin displacement. No scaling up the tangent/height bounds, no hiding source self-intersections, no clipping or eye moves, no generic 129-phase acceptance.

## Reproduction (private local authorized pack only)

Obtain the exact pinned tools and assets as documented by the earlier branches; colocate this branch's two new tools with the exact prior `observe_gaze_two_shell.py` from f2ba5fe5. The actual observer is standalone against the previous exact fixture and support. Both read via the same parameters as the previous two-shell branch (including optional exact current main lighting/scene path overrides). Single-candidate tool internally re-runs and selects the worst of the nine keys.
```sh
python tools/observe_joint_lid_constraints.py --runtime R --weights W --asset-dir A --ray-source CORNEA --fixture OLD_FIXTURE --helper OLD_HELPER --lid-context LID_CONTEXT --lid-support LID_SUPPORT
python tools/check_joint_lid_constraints.py --runtime R --weights W --asset-dir A --ray-source CORNEA --fixture OLD_FIXTURE --helper OLD_HELPER --lid-context LID_CONTEXT --lid-support LID_SUPPORT
```
