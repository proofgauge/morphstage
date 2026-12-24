# Unchanged source-elevation rule on 14 extra actual root contacts — HOLD

This is a transfer test of the exact source-elevation family at
`0d31a999f5ad16a291505ea5dbc7b2ff5ce902d5`, not a modified algorithm.
The separate later middle-shaft candidate `eeff475...` is intentionally
not in the parent of this branch or the reconstructed comparison.

Only `tests/diagnose_extra_source_emergence.py` and this evidence note
are new. Parent algorithm blob `b976baff0e3915b830d4ea55bc3017e88e8e2b6e`
is byte-identical. No change to the earlier first-link assumption, target
angle, Hermite shape, curvature, 1µm design margin, 2r root exception,
source root coordinate, radius, old proxy or hardened audit
(`55feaab...`). The source-elevation applicability tests are **not**
relaxed in the hope of making all 14 cases pass.

Same actual calibrated head pack SHA256
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
official Body4.0 pin, athletic idle t=0, Blender 4.3.2 explicit dense
native POLY, 71 fixed selected rows × 85 actual centres/radii,
24,820 real posed head/skin triangles. Mandatory external
canonical barycentric root discrepancy ≤0.5µm and actual unit
normal validation retained. No raw asset data distributed.

## Independent selection and one unchanged rule application

The prior actual root-only comparison was reconstructed, including 17
previous elevation corrections; its old total counts and actual
physical-radius counts independently reproduced. The extra rows were
selected because the **existing discrete gate passed in every category**
while the hardened continuous actual finite-radius audit showed a
proximal collision. The resulting 14 immutable pool rows were
384, 512, 610, 1408, 2304, 3328, 3456, 3712, 4352, 6016, 6144, 6272,
6528, 6784. No change to the other 57 paths, including all original
17 root-elevation successes and all three middle-shaft failures.

Apply the exact same source-normal elevation and cubic Hermite return
to the existing first interior knot as the parent, once per selected
row. On **13/14** the existing shape and applicability predicates
passed. Row 6528 was held unchanged, as its 2r exposure boundary
lies in the second stored segment and the existing first-segment
assumption therefore does not apply. It was neither relabelled as
pass nor given a new parameter or a second method.

Actual native geometry and evaluated radius readback were byte-identical
to each proposed stored result. Every incoming root, every original
source knot, all 85 radius data, and all later dense vertices from
original knot one onward are unchanged. Canonical root maximum
discrepancy remains 0.14403µm.

For 13 proposed rows:
- Existing actual source elevation 21.049–29.884°; exact same rule's
  calculated requirement 30.742–31.501°; stored actual source elevation
  30.735–31.513°.
- First-link length storage discrepancy at most 0.03776µm.
- Final path/original native arc 0.995572–1.000283.
- Max extra local turn across the original-path comparison 11.25155°,
  including already-retained predecessor geometry (old bound ≤12°).
  Maximum original-native displacement 1.42909mm, also including
  earlier dense repair; the new root method does not enlarge the
  existing displacement gate.
- Smallest local curvature circle radii across candidate rows
  0.48281–9.81530mm; each above its unchanged per-row curvature floor
  (0.45800–1.000mm).

## Actual continuous contacts and retained old gate

| Criterion | additional 14 before | additional 14 after | all 71 root-only before | all 71 root-only after |
|---|---:|---:|---:|---:|
| Curves clear on exposed finite-radius criterion | 0 | **13** | 54 | **67** |
| Definite exposed finite-radius collision curves | 14 | **1** | 17 | **4** |
| Clear / uncertain / collided spans | 1161/0/14 | 1174/0/1 | 5934/1/22 | 5947/1/9 |
| Hardened continuous overall HOLD | 14 | 8 | 48 | 42 |
| Source-root status/crossing HOLD | 7 | 7 | 40 | 40 |
| After-root centreline intersection rows | 0 | 0 | 3 | 3 |

All 13 permitted proposals cleared the actual **continuous** exposed
shaft-radius criterion. Seven of the 14 still have existing source-root
rounding crosses (HOLD), and one unchanged row still has actual radius
contact. Six of the 14 pass the complete hardened local continuous
centre-plus-radius conditions; all eight vetoes stay visible.
The one unchanged row 6528 retains one real Euclidean radius-collision
span with −3.718µm clearance at 91.751µm arc in the second stored
segment (and no after-root centreline crossing).

The total root-only result now clears 30 of the original 31 measured
proximal physical-contact paths, by applying the one same rule in
two selected passes (17 + 13). The remaining four physically colliding
rows are the one unhandled first/second-segment boundary case and
the original three middle failures. These root-only counts must not
be conflated with the separate middle candidate's 2/3 physical clearance,
since combining those branches was not tested.

Original discrete engineering counts **identical before and after**
for all 71 (13 negative centres, 6 straight-link intersections, 52
projected triangle radius events, 53 old nearest-normal proxy events,
0 negative root departure; 20 failing rows). All 14 extra rows remain
discrete-pass before and after in all categories.

In a separate mathematical check, the generalized moving nearest-plane
support certificate at the shared arclength 2r₀+1µm now also proves
proxy incompatibility on two of these additional fixed follicles, despite
their discrete gate being clear. Pool row 2304: 5.476µm support deficit;
row 6784: 1.227µm deficit. The previous 17 mathematical proxy conflicts
are unchanged; their roots and first 25 radius entries were not modified.
No incompatibility is claimed for the other 12 extra rows without a proof.
Thus two new physical-radius successes still cannot certify the old
continuous proxy condition; changing check sample positions would not
solve that mathematical conflict.

**Decision HOLD.** Transfer of the identical local rule is strong on
these 13 permitted cases but does not solve the root constraint outside
its first-segment applicability, the immutable source-root precision
crossings, the old proxy, the middle defects, or real visual/motion
quality. The sample is deliberately contact-enriched and not a full
density population statistic. The old and corrected physical gates veto
integration, no full-120k rerun, no main/PR18, package or renderer edit.
No paid service. No new algorithmic change after this run.

Actual reproduction: `tests/diagnose_extra_source_emergence.py`; Blender
4.3.2 CPU, same locally verified runtime pack. Exit HOLD while any old
or hardened continuous condition remains unresolved.
