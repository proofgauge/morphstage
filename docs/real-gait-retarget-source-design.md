# Measured gait intake and retargeting design (HOLD, no motion data imported)

2026-12-25. This note follows the actual periodic gait preview NO-GO at
`2dff6a883118eb02a1563fec49e99efde06a4a82`. It neither supersedes that
failure nor claims that measured human motion has been retargeted. The existing
pure route/footfall planner `154fd692cfe32d609b0a2480d219ea56c0749bf7`
passed direct Python/Vitest (13 each), full TypeScript checking, and six parity
fixtures; this only establishes trajectory/contact-event logic, not real body IK.
The actual one-period .648649 m step, 1.85 steps/s preview failed geometry
(97/131 neutral, 93/131 fitted frames), contact, ROM and continuity. A repeat
of the same procedural reach search would not constitute measured gait.

## Official source shortlist and license decision

All findings below are documentation/metadata inspection only. No external
script, executable, motion file, binary archive, participant geometry or
third-party motion was obtained, run or added to this repository.

| Source | Official data/revision and conditions | Actual data availability and scope |
| --- | --- | --- |
| Camargo et al., Georgia Tech EPIC Lab | [Official lab page](https://www.epic.gatech.edu/opensource-biomechanics-camargo-et-al/); [Data Part 1 v2, 18 Oct 2021, DOI 10.17632/fcgm3chfff.2](https://data.mendeley.com/datasets/fcgm3chfff/2), **CC BY 4.0**; [J Biomech article](https://doi.org/10.1016/j.jbiomech.2021.110320) | 22 healthy participants, treadmill recordings at 28 speeds .5–1.85 m/s (increments .05), 30 seconds each, motion/force and processed IK/ID. Valuable independent GRF contact reference and measured cadence. The official collection is large, and the per-file list, exact small table, byte count, header, hash and coordinate mapping were not available during inspection. Do not download the collection. |
| Horst et al. | [Official Data v2, DOI 10.17632/svx74xcrjr.2](https://data.mendeley.com/datasets/svx74xcrjr/2), **CC BY 4.0** | 57 healthy adults, barefoot self-selected walking on a 10 m walkway; 62-marker kinematics 250 Hz, GRF 1000 Hz with two force plates. TSV marker and force files are described. Exact per-trial filenames/bytes/headers not checked. Raw markers require anatomical calibration and IK; not ready-to-play skeletal joint rotations. |
| Carnegie Mellon Graphics Lab Motion Capture Database | [Official database/terms](https://mocap.cs.cmu.edu/), [FAQ](https://mocap.cs.cmu.edu/faqs.php), [format/conversion documentation](https://mocap.cs.cmu.edu/info.php) | Official site permits free research use and inclusion in commercial products, prohibits direct resale of data (including converted form), and requests acknowledgment of CMU Graphics Lab/NSF EIA-0196217. Candidate [subject 35 trial 6](https://mocap.cs.cmu.edu/search.php?subjectnumber=35&trinum=6), catalogued walk, 120 Hz. Subject-specific ASF and trial AMC ASCII records are necessary. Exact file bytes/size/hash/actual headers not verified. No immutable release ID found; must pin actual hashes on authorized intake. Ground force is not in the advertised ASF/AMC representation: contact can only be inferred from motion. |
| OpenSim reference example, not selected | [Core file pinned to 7e60ab548bd77562a78d1fdac1447a7bec64c17f](https://github.com/opensim-org/opensim-core/blob/7e60ab548bd77562a78d1fdac1447a7bec64c17f/OpenSim/Examples/Plugins/AnalysisPluginExample/TestPlugin/subject01_walk1_ik.mot), blob e0a5740045d6dd60b95e61095215b266dfa9daa0, 86,558 B. [Official gait tutorial](https://opensimconfluence.atlassian.net/wiki/spaces/OpenSim33/pages/53674342/Tutorial%2B3%2B-%2BScaling%2BInverse%2BKinematics%2Band%2BInverse%2BDynamics). | Header only inspected: 211 rows, 24 columns, degrees, named pelvis/hip/knee/ankle/subtalar/MTP/lumbar coordinates. Identical blob in opensim-models d9b05d470b1a481c222372c85b75772faf8f7792; associated GRF file 223,624 B. Core repository license is Apache-2.0, but the example's separately authored captured motion is not demonstrated to share that grant; models repository does not expose a repository-wide license. **Do not import or retarget this table until data rights are verified.** |

The CMU source is a practical candidate for a **single measured skeletal
trajectory**, after an exact small source/skeleton pair is confirmed. Camargo
v2 is a stronger quantitative source for stance, load transfer, and measured
contact timing if a clearly licensed small IK/GRF pair can be identified.
Never compare inferred CMU contact to measured force as though they were the
same measurement. Reznick et al. [University of Michigan official lab
page](https://locolab.robotics.umich.edu/data.html) provides rich measured
gait but described MAT files are outside the small plain-table intake scope.
The Fukuchi et al. paper ([Sci Data](https://pmc.ncbi.nlm.nih.gov/articles/PMC5922232/))
describes useful alternate gait data; the corresponding versioned dataset's
exact small files and rights were not independently checked. Do not infer a
dataset license from a paper's open-access license or acquire converted
animations from a mirror.

## Intake gate before any actual file use

One approved, bounded pair/trial only. First confirm official URLs, total
expected byte count (proposed maximum 1 MiB per plaintext table; stop and seek
authorization if larger or unavailable), format and license. Do not crawl the
CMU repository. On authorized retrieval, pin the DOI version/revision or
trial identifier plus SHA-256 for each exact original byte stream and record
retrieval UTC, filename, byte count, author/credit and source terms. A small
table can be useful despite the whole database being huge, but no guessed
filename or unrelated snippet is a measured dataset. Static source skeleton
metadata is required for ASF/AMC and must be independently approved as part of
that bounded format; no executable scripts, archive loaders, binary MAT,
third-party converters, plugins or dependencies.

The local source manifest must describe axis conventions, source skeleton
hierarchy/reference anatomy, units, time units/rate, exact column/channel
names, segment definitions, complete/missing frame policy, contact measurement
or inference, and trial/time selection; retain data/terms separately from MIT
project code. Use only necessary deidentified numerical measurements. No raw
source/derived participant data or actor pack in a public Git commit during
development; record the pinned source identity and aggregate test results.
When rights allow a downstream product, distinguish embedding a new rendered
work from directly reselling motion data or converted source animation.
Maintain attribution. Do not attach an unsupported claim that any license
grants rights to an unrelated asset, person likeness, or source format.

## Coordinate and time contract

The CMU [official Acclaim format description](https://graphics.cs.cmu.edu/nsp/course/cs229/info/ACCLAIMdef.html)
and [skeleton description](https://graphics.cs.cmu.edu/nsp/course/cs229/info/Acclaim_Skeleton_Format.html)
define a hierarchy with root translation/rotation order, bone direction and
length, axis orientation/order and per-bone animated DOFs. The database
conversion note gives ASF/AMC length/root translation conversion
`(1/.45)*.0254 = .0564444444 m` for its standard .45 scale. Verify the
actual ASF units and actual trial headers before applying this conversion.
Angles are degrees if the source states degrees; do not assume a unit from a
filename. Integer trial frame IDs map to `(id-first_id)/120` seconds for
the catalogued 120 Hz trial, after validating monotonically consecutive IDs.
Do not borrow the coordinate convention of the database's separate binary
Vicon format (Z up) for an uninspected AMC file. Preserve exact source time;
interpolate translations and proper rotations with a stated continuous
scheme for presentation, not by skipping source events.

The source parser must respect actual DOF order/axis convention and hierarchy.
With column-vector notation and the verified Acclaim rotation convention,
use the source static axis basis C and motion matrix M to express the local
axis correction (the equivalent of `C M C^-1` under that basis definition).
Test its direction/order using single-axis and multi-axis analytic fixtures
against the official convention before any real replay. Root channels are
global and distinct from a bone joint. Apply fixed rest offsets and recursively
accumulate actual source transforms. Do not infer a missing animated channel
or treat bone vectors as point coordinates. Source `:FULLY-SPECIFIED`,
frame order, units, nonfinite numbers, unknown/duplicated bones, hierarchy
cycles, missing DOFs and invalid root declarations are explicit checks;
unimplemented source variants fail rather than silently reinterpret data.

Morphstage uses a right-handed stage (+X anatomical left, +Y up, +Z forward)
and meters. Establish the proper orthonormal source-to-stage basis from the
documented source axes and verified reference anatomy (hip left-right,
vertical, forward gait/feet). Assert determinant +1 and correct left/right,
no mirror, before mapping global orientation/translation. A floor/initial
translation/initial heading calibration may remove arbitrary capture/world
origin, but not motion variation. Preserve source vertical displacement,
time and relative bilateral phase; report unit conversion and any morphology
scale explicitly. An OpenSim alternative requires the exact scaled model
and Coordinate axes. If that model specifies ground X-forward/Y-up/Z-right,
the conditional proper mapping is `(-z_source,y_source,x_source)`, not
the identity. Its `time` column is seconds, `pelvis_t*` translations
and degree coordinate declarations require model verification; knee flexion
sign and Euler order must not be copied by name. None of these trial axes
have yet been derived from downloaded data.

## Minimum actor mapping and real retarget contract

For CMU, the conventional Acclaim source names below are *proposed mapping
keys*, not a claim that the uninspected subject 35 ASF contains these exact
bones. Inspect the actual tree, offsets and joint semantics first; confirm
all target names/parent relationships against the verified current GNM
`rig.json`. Map anatomical joints, not equally named bone endpoints.

| Proposed source semantics | GNM target semantics |
| --- | --- |
| root / pelvic attachment | hips/pelvis plus independent stage root translation |
| l/r hipjoint + femur | left/right hip (leg upper joint); compose any intervening fixed source link |
| l/r tibia | knee/shank articulation |
| l/r foot | ankle/foot articulation |
| l/r toes | toe-base articulation and foot roll |
| lowerback/upperback/thorax | pelvis-to-spine-chain rotations, distributed with actual bind frames |
| lowerneck/upperneck/head | neck/head orientation, optional fixed-source segments composed |
| clavicle/humerus/radius/wrist/hand | shoulder, upper arm, elbow, hand; validate true twist axes |

The CMU FAQ cautions that hand/toe tracking may be noisy and some small finger
joints may be inferred rather than captured. Do not manufacture a measured
finger articulation; keep unsupported fingers in a declared neutral pose.
Require actual observed toe/front-foot geometry and event continuity, not
a claim based on a source bone's name.

1. Decode the source FK and inspect rest offsets, measured root path,
   bilateral relative rotations, and forward direction. Require the captured
   source cycle duration and steps to be measured from actual frames, not
   constructed from the prior nominal test cadence.
2. Construct source and actual target anatomical joint frames from their
   respective bind bones, anatomical joint axes and reference stance.
   Use the **relative, neutral-corrected** source joint motion in that
   anatomical basis, not raw Euler tuple copying. In column notation,
   with global anatomical frames Q, evaluate
   Ls(t)=Qsp(t)^T Qsj(t), Ls0=Qsp0^T Qsj0 and
   Delta_s=Ls0^T Ls(t); transfer Delta_s into the aligned semantic
   target joint basis and compose Lt(t)=Lt0 Delta_t. Recurse in the
   target hierarchy. Root global heading is mapped once, not separately
   absorbed into every joint.
3. The existing GNM evaluator uses target-specific bind offsets, parent
   FK, world-aligned local rotation deltas and learned pose correctives.
   In that representation, if Dt_j=Qt_j(t)Qt_j0^T and Dt_parent is
   the corresponding parent accumulated rotation, local target rotation
   is Dt_parent^T Dt_j. Preserve actual target bone length and correct
   neutral pose; check the real FK convention and semantic angle signs
   before converting to supported local controls. Check ROM and actual
   weighted geometry. Do not bypass ROM, silently clamp unreachable poses,
   or use source bone weights on GNM assets. The fitted-bind candidate is
   independent and not a proven general solution.
4. Source root forward/vertical motion and source steps are coupled.
   Choose up front whether output is measured-speed or an explicitly
   morphology-scaled trial; document any scale in terms of corresponding
   measured source and actual target anatomical dimensions. Do not invent
   tiny steps or lower the legacy root band to manufacture reachability.
   Establish one physically meaningful source cycle first, before a
   route adaptation.
5. Determine source heel/flat/toe lift and touchdown from actual source
   landmarks/trajectory/floor and velocity, clearly called **kinematically
   inferred** for CMU. If official force and synchronization metadata
   are available from a selected CC BY dataset, derive source stance
   from measured force with a documented threshold and corresponding
   event times. Contact cannot be inferred correctly from source frame
   index alone. On the target, solve with the existing real weighted
   sole patch and source ID/normal semantics, preserving fixed world
   anchor and yaw through actual support, anatomical toe-base roll,
   asymmetric load transfer and a true unsupported swing. Legacy
   percentile heel/toe proxy must remain alongside real semantic
   contact/area checks (the previous proxy misclassified genuine
   toe-base weighted contact). No foot dragging or arbitrary anchor
   reassignment when source/target proportions disagree.
6. If actual GNM proportions, old safety gates and measured-scale
   timing cannot coexist, report the particular source/target case
   as HOLD and diagnose source/target incompatibility separately.
   The existing footfall planner provides route event timing, but
   first prove a measured straight cycle; only then reschedule
   actual reachable motion on turns, stops and route geometry.
   Running flight belongs to a different source/contract. Hair,
   clothing and wind must consume the same final deterministic scene
   clock and accepted body motion; no visual effects hiding failed feet.

## Staged evidence gates (not yet executed)

- Parser-only tests from independent hand-calculated source axis/order,
  parent offset, time/rate and meters fixtures; finite input, duplicate,
  missing, unsupported motion variants rejected; proper rotation,
  left/right identity, source neutral pose and parent-child distances.
  Keep exact bytes/hash/source provenance; no source data recoded into
  fixtures without permission.
- Read one bounded official trial locally; verify decoded source joint
  frame continuity, actual cycle/step duration, cadence, travel, pelvis
  motion and foot events. For force data, align timestamps and distinguish
  measured contact from inference. Confirm source parse/FK with independent
  analytic and source metadata invariants before target retarget.
- One complete real GNM cycle with official body pack, actual pose
  correctives, neutral and fitted-bind trials reported separately:
  original body/foot ROM, heel/toe/flat support, stance contact drift,
  floor, weighted semantic toe/heel/patch area, true swing clearance,
  stride/time and cadence, pelvis speed/acceleration/angle, seam/continuity,
  repeated seek/24/30/60 FPS equality at common time. Existing failed
  thresholds remain unchanged. Actual collisions/garment safety,
  visual full-clothed successive frames and comparison with measured
  timing are separate required checks before adoption.
- Retarget has not executed. No source downloaded, no parser, no GNM
  movement, no claim of output quality, production readiness, contact,
  runtime or speed. A clear license without a verified exact small file
  is not intake approval; a verified example header without motion
  rights is not a usable clip. Previous NO-GO and all original main
  output remain untouched.

## Follow-up: official links confirmed, download still blocked

At 2026-12-24 17:34 UTC, the official CMU site's indexed [walking
category](https://mocap.cs.cmu.edu/search.php?maincat=3&subcat=2) was
navigated to [subject 35 trial 6](https://mocap.cs.cmu.edu/search.php?subjectnumber=35&trinum=6).
That official record explicitly identifies **walk, 120 Hz** and supplies
both of the following links; their names are no longer inferred:

- [Subject-specific skeleton](https://mocap.cs.cmu.edu/subjects/35/35.asf)
- [Measured trial channel table](https://mocap.cs.cmu.edu/subjects/35/35_06.amc)

The official indexed database home also confirms its research/product-use
permission, no direct data resale, acknowledgment request, distinct calibrated
skeleton per subject, possible noisy toes/hands, and synthetic convenience
finger/thumb joints that are not measured. See
[official terms and notes](https://mocap.cs.cmu.edu/). No external script or
conversion was used.

With authorization for at most 2 MB per original file, bounded HTTPS HEAD
requests from the managed Cloud environment were issued for these two exact
links, in addition to the prior trial-page HEAD. All ended with HTTP/2 503,
a 91-byte plain-text error, not a successful source response (the preceding
HTTP 200 is a connection-level response, not the requested source file).
Web document retrieval likewise could not open either download. The 91
bytes are not the ASF/AMC size. No file contents, source header, source
size, frame count, bone/DOF names, source SHA-256 or actual joint values
could be verified. No file was saved; no retarget/math was run.
Do not substitute another site's mirror or bypass HTTPS/network policy.
The condition for the next source intake remains successful access to the
same official files, original file size within the approved bound, actual
ASCII validation, exact byte hashes and source kinematic checks.
