# Actual constrained HOLD -> GNM lower-body fit, partial result only

Candidate builds on the independent three-original-source comparison
`5d6adf7c2b6b08316ec0d91c40bdcf833a41464f`. That direct-angle transfer
was **NO-GO** across all 95 geometric source windows. This separate
experiment treats measured source rotations and one source ankle path
as preferences under explicit physical constraints instead of copying
angles and silently clipping them. No production evaluator, root
plant correction, actor output, road integration or source data change.

## Provenance and declared support hypothesis

Only existing private local original HOLD 004 was read. Credit RAI
Institute and Boston Dynamics, [HOLD](https://github.com/rai-opensource/hold/tree/f80b04d384d4ec8922c88deada878c88597a3cf9),
CC BY 4.0 Oct 2026, [license](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
Original unmirrored 100% human file
`Walk_Random_Take_004.bvh`, 3,052,341 bytes, SHA256
`b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`.
Source sample interval exactly .008333 s; native units unconfirmed,
explicit morphology-relative .9404477655722348 target m/native.
Existing official GNM Body 4.0 neutral local pack, 37,105 vertices,
74,000 triangles, 64 joints, original checkpoint SHA256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`;
pack originally prepared and checked through the approved official
export process. No new download/dependency.

Prior source estimated-contact study gave left heel candidate
2859–2893 and left toe candidate 2862–2919 (moderate height .02 source
leg length / speed .06 L/s). Their **first same-side repeat interval
intersection** is preset 2862–2893 inclusive, 32 original samples
(.258323 s). Source repeat onsets 2859/2929/3003, 1.199952 s,
morphology-scaled chord 1.24107989 m. This short segment's actual
source pelvis displacement .27117956 m, Y .88427748–.90449711 m.
That pelvis XYZ sequence and its measured yaw-separated local
articulation are fixed throughout, no root height band adjustment,
timewarp, shortened stride or adjusted horizontal path.

Estimated source sole bones are not clinical contact/GRF. Declare
a **simulated flat-left-support hypothesis**, not source ground truth:
median estimated left heel horizontal location across the predetermined
interval gives a fixed station, projected estimated heel-toe direction
gives fixed world yaw. Actual neutral target foot geometry determines
rigid sole envelope at existing floor Y=.012 m, 153 fixed material
points within 4 mm of the envelope. The right source ankle XZ and
mapped global foot orientation remain fixed references; its Y is a
soft source reference subject to the explicit floor constraint. Both
target toes are fixed at rest local rotation because current toe ROM
is missing. Neither genuine roll-over nor whole-cycle swing/heel/toe
support is certified.

## Numerical method and limits

Use actual target upper/lower segments u,v and geometry-declared
knee axis n; target knee explicitly matrix-aware, zero other DOFs.
Distance squared equals
`||u||²+||v||²+2u·v_parallel+2u·v_perp cos(theta)+2u·(n×v) sin(theta)`.
Solve both exact trig roots inside the **unchanged** knee flex
0–150° interval; reconstruct and recheck length. Map u+R_n(theta)v
to required world ankle vector in pelvis coordinates. A single
remaining axial twist is searched on a deterministic 1° lattice;
hip and ankle use the existing production semantic SIGN, ROM and
roundtrip checks. Exact ankle position and desired global ankle
orientation close; the geometry axis is an explicit proposed
representation, not a claim that the existing world-X knee evaluator
supports it. Dynamic programming over all fixed samples minimizes
squared local source SO(3) orientation deviation and chordal adjacent
local rotation change (explicit .03 s continuity scale). No dropping
invalid samples. Finite lattice rejection is not infeasibility proof.

Only after all 32 samples satisfy pelvis/hip/knee/ankle kinematic
constraints, run actual GNM weighted LBS on both legacy foot masks
with actual skin indices/weights and original pose knee/hip
correctives. Fixed material points never reassigned. No after-FK
foot/body translation. First baseline unmodified desired ankle Y
penetrates floor. A bounded correction returns actual minimum floor
residual to *pre-FK* ankle targets: stance touches, right assumed
swing uses nonnegative vertical source departure, then the same
analytic ROM-constrained solve is rerun. Pointwise correction creates
a sharp temporal kink and is not accepted as natural motion.

A distinct smooth comparison treats the actual required right lift as
a lower bound and minimizes the strictly convex sampled objective
`||d||² + (tau/dt)^4 ||D² d||² + (tau/dt)^6 ||D³ d||²`,
`d >= required_lift >= 0`, tau=.05 s, using a deterministic finite active
set and KKT validation. This proposed time scale is diagnostic, not
clinically fitted. Actual LBS is repeated, no inferred clearance
substituted for measured contact. First pointwise maximum four updates;
smooth maximum two updates, no iteration changes thresholds.
Source-relative third-difference guard ≤1.15 is a separate local
continuity comparison, not the existing whole-cycle legacy gait gate
or a validated physiological jerk bound.

## Actual measured comparison

Exact 32-frame real-source / real-neutral-target numeric evaluation.
All three evaluations: pelvis ROM 32/32, each leg analytic reach and
bounded ROM twist 32/32. Target upper+lower lengths L/R
.799747614/.801044955 m. Max FK segment-length error 2.78e-16 m,
ankle reconstruction at most 5.69e-16 m.
No raw geometry, rotations, reference recordings or candidate
animations published.

| Actual scalar | original ankle Y | pointwise pre-FK correction | smooth constrained envelope |
| --- | ---: | ---: | ---: |
| Left lowest fixed material point floor abs gap, m | .000126807 | .00000107092 | .0000000129342 |
| Left weighted sole min range, m | -.000126807…-.0000618827 | -.00000107102…-.000000966713 | -.0000000130385…-.00000000558794 |
| Right weighted sole min range, m | -.016326075…+.045623116 | -.00000000186265…+.045623116 | +.00000000558794…+.047024719 |
| Fixed material anchor max Euclidean, m | .000149487 | .000126808 | .000127873 |
| Fixed material slip max, m/s | .000386849 | .000386849 | .000386849 |
| Right ankle maximum deviation from scaled source, m | numerical zero | .016326075 | .016326077 |
| Right ankle max speed, m/s | 3.449111 | 3.449111 | 3.445620 |
| Right ankle max third-difference magnitude, m/s³ | 1363.186991 | 11624.820512 | 1363.639104 |
| Relative third-difference, source native sample times | 1.000000 | 8.5277 | 1.000332 |
| Right local ankle peak angular speed, deg/s | 282.17 | 419.46 | 325.51 |
| Five limited **weighted** support/floor gates | 2/5 | 5/5 | 5/5 |

Pointwise correction passed contact but failed the source-relative
continuity comparison. Smooth solves at unchanged angle/reach and
prior numeric anchor ≤.02 L, slip ≤.30 L/s, fixed lowest point and
stance floor abs <2e-5 L, both feet nonpenetration >=−2e-5 L.
The target stance Y correction relative to rigid support goal
.000062849… .000127871 m; right Y departure 0… .016326077 m.
All corrections pre-FK; original timing/pelvis/XZ held.

Smooth local angular deviation from actual source (hip,knee,ankle)
RMS degrees left (11.2231,6.2633,19.2523), right
(8.9078,5.5582,11.9697); maximum degrees left
(11.8015,7.8696,22.0955), right (10.9116,11.1485,14.9050).
Knee flex range degrees left 7.3997–15.0521, right 45.2742–68.8968.
These are intentional source-relative departures under constraints,
not a source calibration fix, clinical axis measurement, pure angle
copy, exact performance replication or a validated upper-body pose.
One combined local run observed ~20.8 s under concurrent cloud load;
no speed promise. Earlier initial and pointwise results independently
retained in the final diagnostic output.

## Verification and outstanding limitations

RO direct exact new synthetic assertions 10/10 passed (not formal
file-based pytest); actual local original/verified pack read-only
run produced the above results. The CLI is explicit, local only and
prints bounded scalar diagnostics; no auto downloads or raw output.
Formal reproduction:

```sh
python -B -m pytest -p no:cacheprovider tests/test_constrained_retarget_prototype.py -q
python -B tests/diagnose_hold_constrained_retarget.py /private/local/Walk_Random_Take_004.bvh /private/local/verified_gnm_pack
```

**Only the short simulated-support numerical fit advances. Whole
gait remains HOLD.** Missing toe ROM, true heel-to-toe roll,
genuine contact schedule/GRF and double support, source-consistent
right true swing including mid-swing clearance, upper-body/full-body
clearance, fully continuous stride/handoff and periodicity, actual
clothes, surface collision, visible naturalness and FPS/seek are
unverified. Local ankle peak angular speed in smooth fit still changes
relative to the exact-Y diagnostic. Actual weighted foot contact is
partial only, not a rendered natural human or a full actor path. The
next stage must recover continuous heel/forefoot support and true
swing using actual source uncertainty and strict unchanged complete
gait acceptance, not extrapolate this successful short interval.
No main/Studio/production edits.
