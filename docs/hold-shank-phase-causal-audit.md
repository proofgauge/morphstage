# Right shank phase reversal: source frame mapping versus fixed-anchor IK — HOLD

## Scope

This is a causal diagnostic and exactly one continuous-twist feasibility
hypothesis after [the rejected foot-chord alignment](hold-heel-chord-shank-hold.md),
d59fbc12. No production change, no new source acquisition, no source
sample shift, no alteration of the shared root trajectory/pelvis, no
leg-length or rig-ROM changes, no re-selection of old world bearing
stations, no foot flattening/dragging, no force inference, no full-walk
or visual acceptance. The current prior 36-tick actual weighted GNM
point-based solve is independently reverified; prior plantar region
and finite contact/physiological HOLDs remain unchanged.

Same existing RAI/Boston Dynamics [HOLD 004 reference](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
CC BY 4.0, SHA-256
`b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`;
source header dt=.008333 s, exact 2913–2948 ticks (20 existing right
conditional ticks 2929–2948, nine unknown 2920–2928 untouched). Same
official Google [GNM Body 4.0](https://huggingface.co/google/gnm-v4)
official local source revision 69a73d4e70c0daacdb2af9e71cc8e52260868781,
weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`;
exact b33712c8 exporter/loader and accepted knee-scope/eye contract.
Runtime body.bin SHA-256
`18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228`;
all generated pack hashes match [previous audit](hold-roll-local-c2.md).
The prior actual motion/clinical reference review [Owen et al. Fig 2/3,
Willems, McHenry](hold-heel-chord-shank-hold.md) is the anatomical
context: source estimated heel-marker unanimity is not observed heel
strike, pressure, GRF or individual toe-axis evidence.

## Step 1: mapping before constraint does not reverse shank

Use a common stage progression heading measured from the source
root over the existing repeat interval. Signed shank inclination is
atan2((knee−ankle)·heading,(knee−ankle)·up), positive when knee ahead.
Distinguish:

1. Original stage-scaled source positions Hs,Ks,As (hip, knee, ankle).
2. The existing geometry-frame source→target *world direction* map.
   Use exact fixed target segment lengths with those mapped direction
   matrices and the old root/pelvis target hip offset to obtain a direct
   unconstrained geometry FK Ht,Kd,Ad.
3. Existing valid analytic hinge/ROM/anchor solve, actual target
   world positions Ha,Ka,Aa. It holds exactly the old desired ankle
   and mapped foot orientation.

Direct map preserves both upper/lower unit direction vectors, measured
over 20 right conditional ticks, max norm error 3.26e-16/3.78e-16.
Source and direct-map shank angles agree to floating precision.
It is not a source sign or global-stage-axis error.

| Fixed tick group | Original source shank, degrees | Direct target map | Accepted old point-lock IK |
| --- | ---: | ---: | ---: |
| Estimated heel marker 2931–2934 | −8.37956 … −5.96469 | **same** | +2.89013 … +5.25318 |
| Estimated toe marker 2941–2948 | −2.43037 … +.01935 | **same** | +9.14908 … +12.88639 |
| Full prior right conditional 2929–2948 | −10.35918 … +.01935 | **same** | +1.03388 … +12.88639 |
| Nine unknown, descriptive only | −18.73241 … −11.38177 | **same** | −4.02222 … +.10414 |

The original marker names and their movement thresholds are not force
labels. This proves that the direction reversal enters **after**
world geometry mapping, when existing fixed-pivot constraints and
ROM must be enforced.

## Step 2: exact positional discrepancy decomposition

Both target and source share the old root/pelvis trajectory and stage
coordinates. Source scaled right thigh/shank lengths are
.4123017049/.3880945794 m, target .4111630881/.3898818666 m.
The direct map preserves unit directions us,ls along upper/lower bones,
so the ankle position offset satisfies exactly:

```
Ad - As = (Ht-Hs) + (Lt_upper-Ls_upper) * us
                   + (Lt_lower-Ls_lower) * ls
```

Across those 20 right ticks, decomposition max residual 2.64e-16 m.
The root-relative hip offset itself has constant norm **27.173697 mm**
(source scaled hip vs current target hip after mapped pelvis rotation).
The target-vs-scaled-source segment-length term is only .655–.681 mm
in resultant ankle position. Thus the dominant displacement comes from
the **pelvis-relative hip offset geometry**, not just the two segment
length ratios or sign of the anatomical frame. We do not infer which
pelvic anatomy is “correct” for this actor from an estimated capture.

At estimated heel-marker four ticks Ht−Hs:
X −13.106 to −12.747 mm, Y −23.789 to −23.612 mm,
Z +3.022 to +3.165 mm. Direct mapped ankle Ad−As:
X −12.996 to −12.673, Y −24.462 to −24.284, Z +3.016 to +3.176 mm.
Old fixed world ankle goal G remains 1.774–2.436 mm from source As,
but **25.668–26.217 mm** away from the target direct mapped ankle:
G−Ad X +12.791 to +13.099, Y +22.104 to +22.576, Z −2.614 to −2.442 mm.
At whole previous right conditional period this discrepancy norm is
24.337–26.217 mm. The existing IK must supply this missing geometric
reach while keeping root, upper/lower lengths, foot orientation and
the old material stations. That necessarily changes the original
full source 3D shank direction.

Proof for full-direction match: if the old ankle G and desired full
source shank unit vector b=(Ks−As)/||Ks−As|| are fixed, the target
knee is uniquely K*=G+Lt_lower*b. Its distance to Ht is **23.856–
24.175 mm shorter** than the fixed target upper length at the four
estimated heel-marker ticks. No amount of knee twist can keep that
full 3D direction and the original anchors/root/segment lengths.
The corresponding counterfactual smallest hip displacement to make
that unique knee reachable (norm equals absolute upper-length error)
would have X +2.938…+3.644, Y +22.826…+23.249, Z −5.899…−5.648 mm
during those four ticks. It is **not applied**: shared root constraints,
opposite leg, balance and contact would change, and the source
measurement support state is uncertain. In the full 20-tick
conditional span the length mismatch remains −24.175 … −21.783 mm.

This does not prove a sagittal-only angle impossible by geometry alone:
a rotated shank could have the same sagittal projection while changing
its lateral component. The next exact test isolates that possibility.

## Step 3: one exact continuous-twist candidate, independent of old grid

Keep the unchanged measured 36 times, root/pelvis, right ankle station
goals and target world ankle/toe rotation, target knee-axis/hinge
flex range, actual target segment lengths, left and upper pose. Source
angle is the *measured source shank sagittal inclination*. Require it
exactly **only in the old right conditional 2929–2948** as a hypothetical
phase-preservation test; no new physical assertion during unknown
2920–2928 or other earlier samples.

The unconstrained equal-length sphere intersection is a knee circle
for each fixed hip/ankle pair. For distance d, target lengths Lu,Ll,
the circle center relative to ankle is c along ankle→hip, where
c=(Ll²+d²−Lu²)/(2d), circle radius sqrt(Ll²−c²). The source desired
sagittal angle φ defines a plane normal
n=cos(φ)·heading−sin(φ)·up. This plane intersects that circle in
**all 20 ticks**; sagittal-only direction not intrinsically
impossible in an unlimited ball-joint skeleton.

Now use the existing analytic **geometry knee hinge** reach angles and
same world foot orientation. Parameterize the knee under hip twist
around ankle−hip with K(θ)−ankle = C + U cosθ + V sinθ. This is a
circle for each exact hinge solution. Solving
n·C + (n·U) cosθ + (n·V) sinθ = 0 analytically gives at most two
continuous periodic twists per root (reject degenerate infinite
cases; proper upward angle verified, no sampled grid). Reconstruct
the exact candidate hip rotation and the compensating foot rotation.
Apply the existing strict semantic joint decoder, including
original flex/yaw/roll ranges, without clamping or using an unknown
toe ROM. The original 1° twist lattice/soft dynamic-programming
objective cannot explain a missing exact-root solution in this test.

Measured actual GNM candidate results:

| Phase | Old discrete ROM fit candidates per frame | Exact shank-phase roots | Exact rated ROM pass |
| --- | ---: | ---: | ---: |
| 2931–2934 heel-marker | 40–41, all shank inclinations positive (+1.236…+5.424° across frames) | 8 | **0** |
| 2941–2948 toe-marker | 40–41 (+7.582…+12.961°) | 16 | **0** |
| 2929–2948 full conditional | 40–41 | 40 | **0** |

Each of the 40 continuous roots genuinely reconstructs unchanged
ankle goal, max error 4.44e-16 m, exact source sagittal angle max
difference 2.55e-14°. **Every one fails existing rated ROM**.
For the four heel-marker ticks both solutions each fail hip yaw,
foot yaw, foot roll; four also fail hip roll and one foot flex.
Across 20 conditional frames all 40 fail hip yaw/foot yaw/foot roll,
25 hip roll, 17 foot flex, six hip flex. Raw semantic diagnostic
angle ranges for eight heel-marker roots:
- hip yaw −71.956…+78.004° vs existing right-leg [−40,+35]°
- foot yaw −83.772…+63.871° vs existing [−20,+20]°
- foot roll −32.787…+53.532° vs existing [−15,+15]°.

These are failed mathematical solutions, **not** a clinical advice
or a proposal to extend the rig's limits. The strict decoder stops
at its first failing field; the independent raw diagnostic lists
all out-of-range semantic axes. No alternate angle chosen, no grid
refinement or acceptance by bypassing ROM. No claim that all
continuous feasible *nonexact* inclinations are positive merely
because the sampled old lattice is positive.

The only candidate contiguous valid block is original unchanged
2913–2928 prior left/unknown phase. Right support exact-phase
valid **0/20**. Accordingly no invalid-pose candidate mesh is
generated and no candidate support block is falsely stitched or
reported as physical contact. Actual previous full 36 weighted GNM
solve was rerun and its old point/anchor/floor/ROM/bone/jerk gates
pass as before, still HOLD on finite area and true phase. Candidate
never reaches later skin, floor/slip/continuity/jerk evaluation;
these old gates are **not waived**, and candidate is rejected before
them rather than "passed" from incomplete data.

## Conclusion and next scientifically defensible design

This tightly scoped experiment isolates the obstruction: current
stage rotation mapping faithfully preserves source shank direction,
but target pelvis-relative hip position differs from the source by
about 27 mm; the old near-source immutable ankle goals force
a 24–26 mm geometric correction. Fixing these two world joint
locations and the rig's limited joint ranges leaves no exact
source sagittal-direction-preserving right stance solution.
The previous foot pitch adjustment alone could not remove it.

A new separately scoped approach would have to respect morphological
pelvis-relative offsets and physically plausible bilateral support,
account for shared root/COM and truly observed source support timing
or author a clearly noncaptured step. It is not sufficient to move
the pelvis by the above counterfactual, retime the source, widen
yaw/roll ROM, drag/flatten toes, or call the estimated heel marker a
verified contact. Must establish bilateral root/contact/shape
compatibility and all gait guards first. No source/target geometry,
root or rig altered by this diagnostic.

Worst three remaining faults: (1) pelvis-relative hip offset/stance
anchor incompatibility persists; no existing-ROM exact phase solution
and physical heel support itself remains unverified. (2) Target
clinical toe ROM and distributed pressure/contact patch, source
force/motion measurement certainty, true continuous-time natural
joint dynamics unavailable. (3) Full 3D natural walking, moving
upper body and COM, route following and garment contact/wind remain
unvalidated. **HOLD**, not "nearly accepted".

## Reproduce (offline)

Separate export with the exact accepted b33712c8 pack following
[previous notes](hold-roll-local-c2.md), authorized local original BVH
only. No new dependency, new network acquisition or paid compute.

```sh
python -B -m pytest -q tests/test_shank_phase_cause.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/diagnose_shank_phase_cause.py /local/Walk_Random_Take_004.bvh /local/verified_b337_gnm_pack
```

Four new data-free mathematical tests passed in memory (analytic
circle intersections, tangency/miss/degenerate rejection, known
pose recovery/ROM rejection). Actual current exporter 8.83 s,
diagnostic 8.94 s, one BLAS/OpenMP CPU thread. Actual baseline
weighted 36-tick GNM gate reverified. No candidate invalid skin
emission, no formal production CI or visual acceptance claimed,
no main/PR28 edits. `accepted=false`.
