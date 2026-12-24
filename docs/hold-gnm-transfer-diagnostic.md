# Measured HOLD → verified neutral GNM transfer diagnostic: NO-GO

This candidate follows [authentic source intake](https://github.com/proofgauge/morphstage/blob/7f28a92104e04393f09a87e0dc651eb6ec1e2acd/docs/hold-measured-source.md).
**No source data, actor data, target LBS/weighted contact motion, or rendered
geometry is exported.** Actual source and target rig/bind metadata were read
locally. All prior target ROM/contact limits remain unchanged.

## Source knee zero versus optical calibration ambiguity

HOLD authors' first-party [processing notes](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/docs/process.md)
describe estimated sole bones/floor-calibration errors and postprocessing;
the public source is a solved skeletal BVH, not raw optical markers, a
skeletal/clinical calibration protocol, or independent anatomical
measurements. No individual knee-zero calibration or true knee hyperextension
was verified. [Vicon Plug-in Gait reference](https://help.vicon.com/space/Nexus220/897716549)
and [coordinate specification](https://vicon-help.atlassian.net/wiki/spaces/Nexus219/pages/673091882/Plug-in%2BGait%2Boutput%2Bspecification)
illustrate marker placement, flexion axis/center and anatomical offsets
influencing optical model kinematics; these are not evidence HOLD used
Plug-in Gait or those particular offsets. Healthy-person variation exists:
the [CDC joint ROM study](https://archive.cdc.gov/www_cdc_gov/ncbddd/jointrom/index.html)
and [Soucie et al. primary paper](https://pubmed.ncbi.nlm.nih.gov/21070485/)
measured passive ROM in 674 people, with age/sex-related variation
(e.g. adult 20–44 mean knee extension 1.0° men/1.6° women).
[In-vivo healthy adult gait knee study](https://pubmed.ncbi.nlm.nih.gov/32491153/)
measured flexion plus axial and frontal rotations using biplane radiography;
individual kinematic variation is real. Neither these population/measurement
references nor the BVH prove the actual participant's clinical knee-zero,
or authorize new target ROM. No per-side baseline subtraction.

Actual source zero pose (all non-world rotation/translation channels zero;
actual constant Z-up outer transform retained) has collinear femur/shank
on each side: source internal segment angle 0°; both proximal segments
align upward 1.0, toe forward direction dot .96891. Using measured source
joint-center geometry and independently signed segment flexion gives the
same knee angles as the canonical relative-rotation matrix to <=1.15e-13°.
Canonical off-axis magnitudes <=1.8e-14° throughout this source trial:
the BVH's solved knee is a pure flexion hinge. Thus the negative flexion
values are in the actual **source skeletal model**, not merely an Euler
sequence/sign error. They cannot, however, distinguish true physical
hyperextension from an optical/anatomical zero offset in the source solve.

| measured source skeletal-model angle | Left | Right |
|---|---:|---:|
| quiet frames 0–114 median (deg) | +.9814 | -4.0099 |
| quiet range (deg) | -.4536 … 3.9745 | -4.1653 … -3.5266 |
| candidate cycle 2859–3003 range (deg) | -3.6759 … 66.5669 | -5.6569 … 65.4718 |
| full 3,824-frame trial negative angle count | 387 | 726 |

The quiet right knee's persistent offset merits checking the actual source
model calibration when available. It is **not** a reason to add +4° or
clamp the measured angles. Current GNM semantic knee flex lower bound
remains 0°, exactly as before.

## Actual geometry-basis vs explicit semantic-hinge contrast

For the original source and actual official target bind metadata,
construct explicit upright bone frames from actual rest segment directions
and bilateral lateral reference (geometry-defined, not a clinical
anatomical axis fit). Source actual FK global node orientation rotates its
neutral anatomical frame. Transfer its parent-relative, neutral-corrected
rotation using the existing proper-frame math and explicit target bone
orientation basis. The prior official B/A matrix helper independently
agrees with the vectorized geometry frame within 3.0822e-7.
Target actual geometric knee lateral flexion axis differs from current
production global X by 5.362373° left and 5.362370° right. Hence even
a pure measured source hinge becomes a non-world-X matrix under this
geometry-preserving mapping. Production SIGN has knee yaw/roll = 0.
The second **explicit contrast** maps the canonical pure source hinge
onto the existing target world-X control, retaining measured flexion
exactly; this is not a geometry-aligned transfer or remedy for negative
extension. Report both, never silently substitute the contrast.

Stage heading and local hip articulation must be separate. Initially
checking source road heading as local hips yaw incorrectly rejected all
frames. Corrected experiment uses independently actual cycle horizontal
chord direction (-57.024559° stage yaw); separate proper yaw and local
pelvis matrices recompose the original global pelvis matrix (asserted).
Now local hips 145/145 are within unchanged ROM. The initial global-heading
ROM result is withdrawn. This is not an arbitrary yaw chosen to pass.
The stage heading would need to be part of the same future accepted
actual world-trajectory scene clock, not another per-frame orientation
correction or legacy auto-plant shift.

Both worlds use proper axis conversions, and no guessed source meters.
Scale explicitly by current neutral target bilateral hip-knee-ankle
segment length .800396284 m divided by actual source .85108 native:
.940447766 m/native unit. With the prior fixed quiet-origin floor estimate
and existing stage floor .012, measured-source proposed root height
.871261682–.907083337 m, actual neutral target hips bind .897333205 m,
world chord 1.241079890 m/1.199952 s. These are proposed translation
numbers only, not actual target root-band/foot clearance proofs.

## True-source strict result

Candidate source repeat frames 2859–3003 inclusive (145 frames), no
interpolation/timewarp/angle clamp. Actual target `rig.json` and official
bind/parent/boneOrient chunks only, not body or skin vertices.

| joint/control | frames strictly representable |
|---|---:|
| local hips, after genuine chord heading separate | 145/145 |
| Left leg / Right leg | 127 / 145 |
| Left foot / Right foot | 131 / 88 |
| Both geometry-frame knees individually | 0 / 145 each |
| Left knee / Right knee explicit world-hinge contrast | 118 / 134 |
| All seven rated lower controls, geometry transfer | 0 / 145 |
| All seven rated lower controls, semantic-hinge contrast | 54 / 145 |
| Both toe-base joints | unrated (ROM missing), not approved |

World-hinge contrast knee failures are source negative flexion (27 left
and 11 right frames); geometry transfer fails yaw nonrepresentability
for both knees every frame. Left leg flex outside in 18 frames;
left foot flex outside in 14, right foot flex 2 and yaw 55. Current
ROM/SIGN remained unchanged. Source relative toe rotation matrix
magnitudes (not clinical toe flexion) p5–max span 26.68–52.11° left,
20.84–46.05° right; actual target toe anatomical contract/ROM absent.
No upper body retarget acceptance.

Scan **all 43** pre-established authentic geometric 1.2s source windows,
including overlaps, each with its own real fixed chord heading, without
timewarp, deletion or angle modification. Same source selection function,
previous source window order/results unchanged. No whole window passes
geometry frame all-rated criteria; no whole window passes explicit
world-hinge contrast all-rated criteria. Longest contiguous accepted
partial rated samples in contrast frames 3337–3382, only **.374985 s**
(window 3237–3382). Knees and ankle controls alone (still ignoring
unrated toe, hips and leg/other gates) longest 1352–1423,
**.591643 s** (window 1352–1497), still not whole gait. Five strongest
nonoverlapping windows' individual results and all-window maxima are
returned by the reproducible diagnostic.

No complete transfer passes; true target weighted skin/sole contact,
swing clearance, pelvis/stride continuity, garment and whole-body
validation are therefore **not executed**. No clipping, threshold
relaxation, implicit axis remap, stitched partial cycles or measured
GRF claim. **NO-GO.**

## Reproduction and source

Exact candidate before this note `09f19e0f2008eb53a3bd9feb18941677773b76df`;
source analysis extraction-only refactor `f8b9504d86768eed65096c83cadc2bd2bf2a9e23`,
new transfer diagnostic `704251c7a94058eb9cc3a82569f4fe430cf51dc7`,
test `61a2d0c53369309960211f309f5327e2fe71be64`,
local CLI `32822e816a34118e772959e76a7c4841c5074693`, all readback exact.
RO in-memory direct prior source26 + new diagnostic4 synthetic cases
30/30 PASS (not formal pytest). Actual source and target measurements
above observed from exact private local source and three target chunks;
no external execution/dependency or source upload. Formal isolated tests
and reproducible actual CLI command:

```sh
python -B -m pytest -p no:cacheprovider tests/test_hold_bvh_intake.py tests/test_hold_gnm_transfer_diagnostic.py -q
python -B tests/diagnose_hold_gnm_transfer.py /private/local/Walk_Random_Take_004.bvh /private/local/verified_gnm_pack
```

Credit: RAI Institute and Boston Dynamics, HOLD dataset,
[fixed revision CC BY 4.0](https://github.com/rai-opensource/hold/tree/f80b04d384d4ec8922c88deada878c88597a3cf9).
GNM official source/weights as recorded in earlier reference. Future
comparison with additional original human recordings must separately
verify source calibration, exact hashes and all unchanged target gates.
