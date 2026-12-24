# Independent authored calibrated world-sole reference: necessary reach preflight — HOLD

## Scope and source boundaries

Continue the immutable [official pelvis morphology/reference registration
study](hold-pelvis-reference-morphology.md), 76d30cd3, and existing
independent [authored stop-to-step-to-stop experiment](authored-gait-comparison-visual.md). The old captured HOLD station
sequence **is not used as an authored walk**. Its unknown pressure/contact
states are not filled. Only the prior official hip-width coefficient is
re-derived from the authorized source **rest rig geometry**, not its
motion data or estimated support phases.

Actual same exact accepted b33712c8 GNM export/loader, body.bin hash
`18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228`,
all previous pack hashes identical. Official source Body 4.0 model
hash `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`;
same previously acquired local HOLD Take004 rest hierarchy hash
`b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`.
Same license/official first-hand anatomy/source-width documentation as
[previous notes](hold-pelvis-reference-morphology.md). Authored plan
numbers below are **ours**, not measurements or clinical normal gait.
No captured pose, timing, force, source unknown support labels or raw
data published. Production main/PR28 remains unchanged.

New research question: for this explicit authored one-step, what fixed
world material references follow from the registered actual neutral foot
geometry, and can the previous authored geometric midpoint height
trajectory simultaneously satisfy both feet? This is a necessary-
condition experiment, not production integration or an attempt to force
a real heel contact into the source capture.

## One fixed calibration, no fit after a failure

Use the existing geometric planner exactly:
- One straight ordered route, centerline X=0, Z=0→.25 m; speed .25 m/s
  peak, old timing/acceleration and hold intervals unchanged.
- 241 times on the same 120-Hz, 2 s clock. Station labels, initial
  double support, left lift .95 s, left landing 1.75 s, final double
  support preserved. Right foot stays on one declared station. Original
  swing quintic horizontal interpolation and 35 mm nonnegative lift
  polynomial unchanged. No phase manufactured from HOLD.
- Old planner's schematic lateral reference was +/−.10 m, Z=station.
  For the new fixed material reference, choose each registered actual
  neutral foot mask's lowest material point ONCE (same earlier
  material-reference method). The fixed XZ offset is its neutral
  position minus **registered modeled bilateral hip midpoint** XZ.
  Convert an existing route station to a new immutable world point by
  adding this fixed neutral offset, rotated by the anchor-heading.
  In this one straight step all yaws zero. A stance site depends only
  on station and material geometry — not current root, pose, time
  sampling order, or successful IK. Check its equality at every
  stance sample. Candidate site offsets:
  left (+.159953050,0,−.092100251) m,
  right (−.160574861,0,−.090472843) m.
- Floor reference Y=0 in planner coordinates; runtime floor is the
  same .012 m. Ankle goal = declared material site + fixed neutral
  ankle-minus-material vector, swing height and old floor offset.
  No foot flattening, lowering into ground or independent foot
  translation after IK.
- Body reference is explicitly the registered bilateral hip midpoint.
  Path XZ equals the original pure route XZ exactly. Retain the
  earlier approved-in-research geometric authored height witness
  from the old neutral model/existing schematic references, converted
  into old hip-midpoint Y. Native GNM root differs by the **fixed**
  midpoint-origin offset previously registered, not a new per-frame
  adjustment. Compute original height from the exact old source
  function `derive_reachable_height` and original old reference
  goals before any new site is applied. It is **not reoptimized**.
  This explicitly chooses the previous authored Y witness unchanged
  at the modeled midpoint; a new Y path would be a different candidate.

The geometry-only revised anchor sites (Y shown in planner frame):

| Site | Old | Fixed registered material candidate |
|---|---|---|
| L initial | (.100,0,0) | (.159953,0,−.092100) |
| R throughout | (−.100,0,0) | (−.160575,0,−.090473) |
| L terminal | (.100,0,.250) | (.159953,0,.157900) |

Same prior official `skel_left_leg/right_leg` shared −.025362037
identity; matching actual official neutral vertices and joints, legs
unchanged −.193/+ .882 nm total length difference. Modeled midpoint
origin registered without shape threshold fitting. No new changes
to existing solver/planner/source.

## A. Existing world-reference safety conditions succeed

For the fixed straight route, distance to the **closed** centerline
segment is convex. Swing is the original monotone quintic translation
between new fixed endpoints, and stance a single fixed point.
Hence the largest horizontal reference corridor distance is at a
station endpoint; exact same idea gives an optimistic *unposed
neutral projected mesh* envelope by checking all static foot vertices
translated to both endpoint sites. This is not continuous physical
posed-body, clothing or terrain collision.

| Existing pure plan criterion | Registered reference | Old bound |
|---|---:|---:|
| Reference corridor peak plus margin | .184574+.05=.234574 m | .30 m |
| Reference swing horizontal chord | .25 m | 1.45 m |
| Max initial/final two-site span | .405496 m | .90 m |
| Max route-root-to-stance-site XZ | .376439 m | .95 m |
| Unposed neutral full foot horizontal vertex envelope | L .245860/R .238759 m | .30 m |

All pass including exact repeated stance-site invariance. Prior 4 mm
neutral proximity patch envelope L .224717/R .230795 m.
The physical pose and foot loads cannot be concluded from this
pure-reference corridor calculation. The previous
[plantar-area audit](hold-plantar-area-audit.md) found no exact
finite bearing faces and no legitimate pressure inference; nothing
here changes that evidence.

## B. Exact two-leg geometry necessary condition — fixed path fails

For each sample and unchanged material site, use true target
registered hip offsets relative to modeled midpoint, fixed old
knee hinge and existing rated ROM flex limits. The exact attainable
leg endpoint-distance interval is derived from the extrema of
the hinge analytic squared-distance equation. For known horizontal
separation w, each leg has admissible midpoint-height interval
`ankleY - hipY + [sqrt(max(0,minReach²-w²)), sqrt(maxReach²-w²)]`,
with hip above ankle. The intersection of the two leg intervals
is necessary for both legs. This is not continuous semantic
ROM/skin/contact certification.

All 241 samples have a nonempty bilateral geometric height interval;
minimum shared sampled width .558348 m. Using closed bounds on
XZ path [0,.25], fixed sites/swing endpoint convex envelope,
and lift ≤.035 m, a conservative **common geometric sufficient
constant midpoint Y interval** exists [.323327,.819118] m for
every continuous time. This extremely broad geometry-only interval
is NOT a recommended posture or normal-height/COM range; it
contains physically implausible crouches and no rated hip/ankle
ROM or contact dynamics. It shows anchor design creates a nonempty
mathematical space, not that a human walks there.

BUT the unchanged prior authored reference Y trace .852586–.889083 m
is **outside this sampled two-leg reach interval at every one of
241 original times** under the recalibrated references.
Maximum downward amount required merely to enter the geometric
interval is 32.910329 mm (not applied); upward deficit zero.
Left rated max reach .799671684 m, right .800968909 m. The
bilateral upper height constraints now differ from those that
were used to construct the old height path under schematic sites.
Even the two explicitly stopped initial/final poses are geometrically
invalid at this retained trajectory, so no invalid mesh is produced.
No IK or actual weighted/COM/continuous contact acceptance is claimed
for this failed candidate; the current experiment never reaches those
gates. The script can make isolated stopped actual skin checks only
if their geometric prerequisites pass; it would not infer jerk,
slip, support pressure or balance from a single static frame.

A necessary condition for the next independently scoped authored
candidate: derive one continuous bilateral height trajectory from
the **new** immutable material site geometry, before executing IK
and actual weighted foot/ROM/jerk/visual checks, while retaining the
same path XZ, step times, fixed station identities and all numerical
bounds. Do not arbitrarily lower a body to hide feet-floor
penetration and do not use clinical ROM/COM or actual force claims
without evidence. Distinct forefoot/heel articulation and true load
support remain separate unanswered physical problems. No imported
HOLD support labels or per-frame stance motion allowed.

Worst three remaining faults: (1) calibrated references and original
world XZ/time are valid pure geometry but incompatible with the
previous Y witness for every sample; no valid stopped pose or full
movement. (2) no actual clinical heel-to-toe load response or
finite pressure-bearing patch, true COM/ROM validation or dynamical
contact. (3) independent authored one-step only; realistic whole
body/arm gait, road curves, garments/wind and visual acceptance
still HOLD. `accepted=false`.

## Offline reproduction

Use the prior exact b337 production exporter and verified local asset;
run on this independent research branch. No new network download,
dependencies, paid resource, published input or main change.

```sh
python -B -m pytest -q tests/test_world_material_anchor_step.py
PYTHONPATH=/local/official/GNM OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/diagnose_world_material_anchor_step.py /local/Walk_Random_Take_004.bvh /local/verified_b337_GNM /local/gnm_body.npz
```

Four new synthetic data-free mathematical/site tests passed in memory.
Actual official current export 4.27 s and model reload 1.58 s;
complete fixed-route geometric necessary-condition diagnostic .96 s.
Actual registered source identity joints/vertices evaluate locally,
but candidate stopped poses fail before skin; no visual render or
full production CI claimed. Preserve all prior research negative
results.
