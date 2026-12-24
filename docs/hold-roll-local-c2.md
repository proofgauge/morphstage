# One local ankle C2 bridge at the observed-orientation sole exchange — HOLD

Scope: one interpolated interval of the earlier 36-tick civilian straight
walking candidate, not a whole gait, a production solver, a force model,
a real motion capture of the interpolation, or a visual acceptance.
This branch is based on the existing research baseline
[a30de87a](https://github.com/proofgauge/morphstage/commit/a30de87a862d69a74898777f7fd20c189df37942)
so the exact old support diagnostic and all failed experiments remain available.
Only these diagnostic/test/notes files are added; production main, PR28,
the reference and all existing gate thresholds are untouched.

## Provenance and reproduction

Same authorized local original RAI/Boston Dynamics [HOLD 004 at f80b04d](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE);
previous source review 2026-12-25 JST. SHA-256
`b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`.
Source interval still 2913–2948 inclusive, 36 times, header dt=.008333 s.
The nine unknown ticks 2920–2928 remain unknown; the right unanimous
estimated heel-marker period 2931–2934 and toe-marker period 2941–2948
are kinematic marker evidence only. No observed force/pressure or contact
area, no measured joint angle at the sub-tick. Source marker placement and
filter uncertainty remain as described in previous research.

Actual target: official local Google [GNM Body 4.0](https://huggingface.co/google/gnm-v4)
(source revision 69a73d4e70c0daacdb2af9e71cc8e52260868781,
Apache-2.0; authenticated weight hash
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`).
Generated from exact previously accepted production
[b33712c8](https://github.com/proofgauge/morphstage/commit/b33712c8facedd6fec6c865a086f899a95612d4a),
exporter blob `944f7672f2f6ef1de9509dda7c9a3454e5e9d83d` (scoped knee
proxy and existing eye extension retained), loader blob
`6333bef7a8abc661453bea07438fed5f230e6846`, and official LICENSE (no new
acquisition). SHA-256 of actual in-memory export:

| File | SHA-256 |
| --- | --- |
| body.bin | `18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228` |
| body.json | `03b6fcee6592ab796d7af1a799b44a0a92828e7a682d05a638fd0006eba9fb13` |
| parts.bin | `bb435cb223ef68f107b9bc09e11a51221a8f9b504c9097b70408f78a87c322e4` |
| rig.json | `2c7c400d75f8000915270c0a6bbad0ec0ef1825f4f50aa2dad9ca56b284ac017` |
| gnm_body.glb | `c59dd8b210562d964d7b3feaa2267a49947d9d8c029814d47fbce03d532d902c` |

Export that exact production revision separately to a private local pack,
then execute this research branch with the same authorized local files
and Python/Numpy existing runtime. The nine relevant old research modules
were checked against the branch's exact Git object hashes. Do not attach
raw, source-derived mesh, time-series or a private pack to GitHub.

```sh
python -B -m pytest -q tests/test_hold_roll_c2.py tests/test_hold_support_roll.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/diagnose_hold_roll_c2.py /local/Walk_Random_Take_004.bvh /local/verified_b337_gnm_pack
```

The actual export and all diagnostics ran within memory on the managed
read-only CPU host; 5 new data-free test bodies passed in memory,
the 7 prior support-roll test cases passed via actual pytest (0.12 s).
Current identical export about 17.3 s with concurrent jobs; actual old
36-tick and dense subinterval diagnostic 26.2 s. Prior isolated repeat
export 6.05 s and 36-tick diagnostic 11.0 s. No new dependencies or CI
execution. Full production/visual suite not claimed for this isolated HOLD.

## One hypothesis and predeclared experiment

[Earlier geometry exchange](hold-support-roll.md) found the old failure at
2947–2948 and a unique lowest-point identity change **2946→2947**. Preserve
the same two stations, source mapped rotations (short SO(3) geodesic
inside this sample interval), root, times and full measured-tick pose
selection. No new source poses measured, no time stretch, free ankle
translation outside the IK, target ROM clamp, force invention or switching
material IDs to match an output.

The old target ankle is station minus a provisional weighted foot vector.
Analytically differentiate that vector through both nested geodesic
rotations. The old branches meet position-continuously at u=.27101224918
but their velocities are different: the two nonadjacent sole vertices
are 14.012719 mm apart. The exact fixed-point model jumps **5.451725
mm/s** in ankle velocity (vertical component +5.305019 mm/s), acceleration
jump .00216931 m/s². This transverse minimum exchange, even with the
same captured angles, cannot be made differentiable simply by relabeling
the lowest vertex at the crossing.

Test exactly one finite-band repair, no parameter sweep: replace ONLY
the right ankle goal in this one .008333 s interval with the unique
quintic polynomial matching position, velocity and acceleration of the
old-point branch at its left endpoint and new-point branch at its right
endpoint, using the same interval's interpolation germs. This is C2
within that bridge and matches those endpoint jets; the surrounding source
knots and their geodesics are still unmodified (not a global C2 spline).
Use the original solved incumbent twist at both endpoints and a single
shortest interpolation of that twist, exact analytic single-root knee
reach and existing semantic ROM throughout, rather than introducing grid
selection changes at sub-ticks. Both endpoints are independently checked
against the previous chosen full 36-tick actual poses.

Re-solve both legs, actual GNM complete four-weight skin on both fixed
foot masks and true triangle proximity, 129 uniformly spaced fractions
plus exact modeled crossing (130 evaluations for each mode). Left ankle
uses the same linear interpolation of its original endpoints in both
modes. Measured ticks are not modified or augmented. The old 36-tick
actual solve and distinct crossing oracle are independently rerun on the
current pack: all previous bilateral reach/ROM/anchor/floor/bone gates
pass. Original normalized ankle jerk ratios left .86530675, right
.39500540, below old 1.15. Max source ankle positional departure left
6.774 mm, right 5.148 mm unchanged. Floor tolerance = **16.020899 µm**
(2e-5 target leg length); unchanged fixed-anchor residual normalized .02,
same-point horizontal slip .30 leg-length/s.

## Results, not physically accepted

| Metric (only original 2946→2947 interval) | Piecewise fixed | One-interval C2 |
| --- | ---: | ---: |
| Actual weighted evaluations, all rated ROM and reach | 130/130 | 130/130 |
| Actual right minimum floor residual, min/max | −.00735 / +.00569 µm | **−.99641 / +2.04343 µm** |
| Active point absolute floor gap max | .00735 µm | 2.04343 µm |
| Active station point residual max | .06718 µm | 2.10782 µm |
| Same ID horizontal slip max | 1.88748 mm/s | 2.73720 mm/s |
| Other foot minimum above floor | 66.4263 mm | 66.4263 mm |
| Bone-length residual | 2.78e-16 m | 3.33e-16 m |
| Matched endpoint pose component max residual | 0 | 4.44e-16 |
| True triangle area, all 3 vertices within strict floor band | 0 | **0** |

The local repair displaces the right ankle goal by at most 2.10185 µm;
max endpoint position/velocity/acceleration numerical matching errors
1.11e-16 m, 1.30e-18 m/s, 1.21e-15 m/s². All existing bands pass
on the dense **sampled** actual mesh, not asserted between all samples.
In particular a +2.04 µm gap within the legacy numerical tolerance is
**not** literal force-bearing contact.

Right ankle high-resolution finite-difference peak velocity m/s,
acceleration m/s², jerk m/s³ for the exact double-precision FK ankle at
uniform spacing dt/128:
- old .058651 / 57.733646 / 887009.82;
- C2 .059054 / 1.576979 / 1463.812.
Analytic C2 peak upper sampled values .059054 / 1.577184 / 1549.716.
The source is only 120 Hz, with right 36-tick finite difference maxima
.787403 / 15.802914 / 2262.497. These **different sample rates are not
a clinical comparison or a new jerk acceptance threshold**. The original
36-tick guard remains unchanged. Same dense-clock right leg semantic
angle vector velocity / acceleration / jerk norms (degrees-based)
111.177 / 40299.412 / 631211219 → 111.177 / 1022.437 / **1039306**.
The latter is still very high on this tiny interval; it is not an
anatomically validated bound. No normal-motion claim for the high
frequency interpolated reference.

The adjacent original knot velocity jumps are independently **6.697 and
6.895 mm/s**, acceleration-mismatch norms .003462 and .003295 m/s².
This one bridge does not fix those or the original SO(3) geodesic corner
derivatives. Neither the active point selection nor the small geometric
floor-error band constitutes a real continuous contact patch.

Worst three remaining faults:
1. The narrow two nonadjacent material stations have no complete triangle
   in the strict contact band; the tiny positive floor gap and point-anchor
   passing are not proof of physical heel-to-toe load transfer. Target toe
   clinical hinge ROM and anatomical foot deformation are unrated.
2. Local C2 annihilates this one ankle target kink, but adjacent
   source-orientation knots still have velocity jumps and the joint
   angular jerk remains high. The source measurement cadence/filter
   and pressure uncertainty prevent validated full-time physiological gates.
3. The 36-tick lower-body-only candidate retains nine unknown contact
   ticks and a neutral upper body. Whole 3D human walking, COM, natural arm
   swing, route integration, clothing wind/skin collision, all shapes and
   independent visual acceptance remain HOLD.

This is a useful local numerical feasibility and a negative physical
contact/whole-gait result. `accepted=false` remains unconditional.
