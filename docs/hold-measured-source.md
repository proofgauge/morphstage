# First authentic measured HOLD source intake and calibration (actor HOLD)

This branch follows isolated retarget math `f3a7b90dd345d5d510d056c2a3b35903f89c1771`.
It establishes real source data availability, exact numeric parsing, source
kinematics and explicitly provisional reference/contact selection. It does
not assert that an actual GNM character now walks or follows a path. Earlier
real-model geometric/IK failures remain intact. No raw source/derived
participant geometry, poses or motion files are in this repository.

## Verified first-party source

**Credit:** RAI Institute and Boston Dynamics,
[HOLD: Humanoid Omniskill Loco-manipulation Dataset](https://github.com/rai-opensource/hold/tree/f80b04d384d4ec8922c88deada878c88597a3cf9)
(Oct 2026), licensed [CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
The source README explicitly licenses the motion data, not merely code;
maintain attribution and state modifications of source-derived output.
Original measured Vicon human motion post-processed by its authors, nominal
120 Hz. Use the **original 100% unmirrored human** recording, not the
80% scaled data or robot retarget files. The official
[processing notes](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/docs/process.md)
describe Z-up world, estimated heel/toe bones and heuristic flat-foot
calibration. These additional bones are **estimated**, not independently
measured GRF, pressure or exact material contact patches; original
floor/marker calibration may be inaccurate.

- Exact pinned source: `f80b04d384d4ec8922c88deada878c88597a3cf9`,
  `data/bvh/100_percent_scale/Walk_Random_Take_004.bvh`,
  [Git LFS pointer](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh)
  blob `55fcad5824eb332343183d0e15f42d76bd2b6261`, declared SHA-256
  `b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`,
  size **3,052,341 B**. [Individual official LFS media URL](https://media.githubusercontent.com/media/rai-opensource/hold/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh).
  At 2026-12-24 18:04 UTC, HTTPS HEAD returned 200, exact Content-Length,
  SHA-256 ETag and application/octet-stream; a single explicitly
  authorized bounded 4 MiB read verified status, content length,
  exact bytes/hash and printable ASCII. Local private copy independently
  size/hash-verified by the owner thread and reused in read-only tests.
  No source execute, archive, mirror or bulk git-lfs pull.
- Other candidates: [100STYLE author's official Neutral_FW BVH](https://www.ianxmason.com/100style/)
  is CC BY 4.0, 60 Hz with supplied trim metadata and individual files,
  but official Drive download size/access not verified here. [OSU ACCAD
  Open Motion Project](https://accad.osu.edu/research/motion-lab/mocap-system-and-data)
  CC BY 3.0 includes individual Quick Walk in compressed formats; outside
  the approved raw-table-only intake. No archive or additional motion
  file downloaded. Earlier CMU official downloads still HTTP 503.

## Strict source grammar and native FK

Source bytes parse as 29-joint tree, 11 End Sites, 3,824 frames and exactly
90 numerical channels per frame. Header Frame Time .008333 s gives
120.0048 Hz numerically (nominal 120 Hz rounded header), 31.857059 s
between first and last frame. Preserve this exact declared time, not
reconstructing a more precise 1/120 clock.

Actual outer `Z_UP_WORLD_ORIGIN` root has rotation-only channels.
Its child `Hips` has XYZ translation and XZY rotation channels. Hips
translation is **not** the outer root's data. Left/RightUpLeg XZY ->
Leg XYZ -> Foot XZY -> ToeBase XYZ are the actual named source chains;
estimated heel is child of Foot, estimated toe of ToeBase. Source files
also have differing arm joint rotation orders. Relative axis sequence
must be respected per joint. The broader source hierarchy must be
composed when mapping to a smaller target spine/neck chain.

First strict leaf-End-Site assumptions were disproven by this exact
source: both toe bases retain an End Site and have estimated child
bones, and each hand has two identical End Site offsets. The parser
preserves the actual bounded endpoints in listed order rather than
inventing fingers, discarding endpoints or mistaking them for extra
animated joints. Other unknown syntax/unsupported channel arrangements
still reject.

`hold_bvh_intake.py` provides independent local parser + native FK.
Input max 4 MiB, lines/count/depth/joints/End Sites/channel/frame/value
and FK budgets, printable ASCII, finite bounded numbers, strict grammar,
unique named nodes; exact per-frame count, no silently truncated rows.
Supported channels are zero, three unique rotations (any declared axis
permutation), or three translations followed by three unique rotations.
For official intake, original SHA, byte count, frame/channel/time and
lower hierarchy all checked. No network or filesystem operations in
the parser itself. Local diagnostic CLI reads only the passed file,
capped at 4 MiB + 1, prints scalar summaries, no writes.

The [BVH format description](https://research.cs.wisc.edu/graphics/Courses/cs-838-1999/Jeff/BVH.html)
describes offsets plus translation and row-vector YXZ multiplication
for ZXY channels; equivalent column-vector FK uses local Rz@Rx@Ry.
Apply each joint's actual declared order, then parent accumulation.
Synthetic noncommuting mixed-order/root-child translation test is
independent. This is native source FK; standard BVH Y-up is NOT
assumed for this explicit official Z-up variant. Actual source
rotation orthonormal residual max 1.9984e-15 and FK segment-length
residual max 5.2736e-16 native units (pure FK identity invariant,
not independent motion-capture accuracy).

Native femur/shank offsets yield actual left/right leg chain length
0.85108 native units; source pelvis height min/.50/max
0.89025/.93374/.95219, consistent with meters at human scale, but
the BVH header does not state a length unit and we have not found a
first-party explicit unit declaration. Retain **native units**;
anatomy-relative measurements below use L=0.85108. A future target
morphology-scaled trial can explicitly use actual target leg length in
meters divided by source L, rather than silently guessing source
units; report this scale and preserve recorded timing. It is not
evidence that the source is in metres.

## Actual first-party source observations

Source-only `hold_source_analysis.py` reports stationary reference
candidates, straight travel windows and estimated sole contact sensitivity,
not true stance. All scalar values below were actually computed from the
verified original bytes. Source calibration is one fixed coordinate choice,
not a per-frame correction or a lowering of any target floor/ROM gate.

**Reference:** first quiet candidate uses recorded frames 0–114,
0.949962 s. Conditions are all four estimated sole speeds <=.04 L/s,
root planar <=.05 L/s, four-height spread <=.05 L, duration >=.25 s.
Two candidate windows, total 239 frames. Actual body lateral alignment
min .999808, heel-to-toe forward alignment median .966759, estimated
sole local X alignment .966749, proper stage basis determinant 1.
Outer Z-up root rotation constant through trial. Estimated median quiet
floor `-0.0076929474` native relative to official Z=0, quiet range
-0.0115294 to -0.00570331. Treat as diagnostic alternative origin, not
correction of source poses. At all recorded times the estimated sole
min Z ranges -0.0240755 to -0.0185233 across the four points, and
median Z -0.0091413 to -0.0035651. The capture has nontrivial floor
uncertainty.

**Source movement selection:** initial conservative diagnostic for
instantaneous pelvis yaw rate <=.5 rad/s, forward alignment >=.9 and
speed .7–1.9 L/s continuously for 1.2 s returned **zero** episodes.
Do not hide that result. Since pelvis yaw oscillation is normal within
a stride, a separate geometric criterion uses fixed 1.2 s windows
every .1 s, mean speed .7–1.9 L/s, p5 speed >=.5 L/s, median forward
alignment >=.9 and p5 >=.8, horizontal chord/arc >=.97, body heading
span <=35°. This selects actual approximately straight travel without
assuming the pelvis instantaneously faces the exact path at every tick.
It does not loosen a target contact/reach/ROM gate. 43 source windows;
strongest frames 2873–3018, span 1.208285 s, chord/arc .996335, forward
median .990318, p5 .958126, mean speed 1.227807 L/s, displacement
1.481103 L, body heading span 15.46256 degrees. Four other independently
selected non-overlapping candidates are reported by the diagnostic.

**Contact uncertainty:** fixed source estimated heel/toe point heights
and speeds under different dimensional thresholds are **candidate
contact references** only. Per point, `abs(z-floor)<=height*L` and
speed<=velocity*L/s; a side is candidate-supported if either point
qualifies. Compare official Z=0 and quiet-floor alternative, all
thresholds as output. Across file, frames with neither candidate side
range 240–2662 by threshold/floor. This neither proves flight nor true
ground support. In strongest geometric window, quiet-floor .01 L /
.03 L/s yields 46 of 146 frames with neither, zero with both; .02 L /
.06 L/s yields 20 neither, zero both; .03 L/.06 L/s same. Candidates in
moderate test: left 2859–2919 and 3003–3157, right 2929–2991 (prior
right 2793–2849). Estimated left heel and toe point max horizontal
drifts in first respective candidate interval .002154 L and .005844 L;
right .003454 L and .004757 L. Source points may shift during roll and
contact estimation can miss double support. Do not declare these
intervals certified stance or substitute them for actual target patch
gates.

A reproducible same-side candidate repeat near the independent route
window is frames **2859 → 2929 → 3003**, left/right/left candidate
onsets, 1.199952 s over 2 steps, inferred cadence 1.666733 steps/s,
displacement 1.550582 L and body heading span 12.91554 degree. This is the
first data-driven candidate cycle in this project, not a proven closed
repeat/seam or authoritative contact phase. Actual source sequence
has finite stops/turns; do not loop it as a perfect periodic animation.
A next measured retarget test must retain time and source rotations,
build explicit source anatomical joint basis and actual GNM bind
correspondence, handle parent-relative transform and real pelvis
geometry, reject unsupported knee/foot/toe ROM, and require actual
target contact/stance, toe roll, swing clearance, root/stride/time
and clothing gates. Source calibration and uncertainty do not permit
changing the previous gates.

## Evidence and running

Exact candidate before this note `c3f485beba6c6ae88c6346a6038636c6ebbb7725`.
Source blob `c841b2ff1628e512fa6dbce89b1405d25ebe32b2`, analysis
`42cec7f890a60754b2961b4b693bfd940fc3a457`, regression test
`1ae8e93a0f08295feb041835655210e16d2886ba`, local CLI
`c9d3faf8582fbb5b7d3fd6784f2cd639df6baad5`, readback exact.
Read-only Python in-memory direct invoked **26/26 synthetic case
assertions**, 0 failure. Actual pinned local SOURCE independently
parsed and returned above calibration/window/cycle candidate.
Not formal file-based pytest, no CI or target retarget. Existing
GNM model and contact failures remain separate. Run from authorized
checkout:

```sh
python -B -m pytest -p no:cacheprovider tests/test_hold_bvh_intake.py -q
python -B tests/diagnose_hold_source.py /private/local/Walk_Random_Take_004.bvh
```

No source motion/actor geometry may be uploaded or committed. Root
retarget and real body motion acceptance remain **HOLD**.
