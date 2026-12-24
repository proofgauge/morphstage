# Deterministic contact/leg IK experiment (isolated)

The previous walking curve experiment failed [run 51597291158](https://github.com/proofgauge/morphstage/actions/runs/51597291158).
The later rolling-contact experiment failed [run 51603704455](https://github.com/proofgauge/morphstage/actions/runs/51603704455):
the actual left/right posterior ankle peaks improved, and pelvis handoff jump
fell from 0.20024 to 0.04543 leg lengths in the combined variant
(0.02506 in the contact-only variant). But combined non-primary sole gaps
fell to -0.03163/-0.03488 leg lengths; contact-only total stride advanced
15.13% more over eight cycles, and common 24/60 FPS and short-seek differences
exceeded 0.02 leg lengths. Neither attempt was adopted. No earlier gate or
production behavior is removed here.

This branch introduces two **standalone** modules, `blender/lib/walk_ik.py`
and `packages/studio/src/motion/walkIK.ts`, using the same deterministic
contact schedule and leg solver. They do not change the shipped `walk` clip
or its current plant, the scene schema, motion keyframes, other poses, or
normal rendering. No workflow is added or changed.

## Contact schedule and reachable joint solution

Each side uses its own fixed phase and a world-space step lattice (1.08 s
stride, 0.56 m step, floor offset 0.012 m by default). The leading foot
begins heel contact with a dorsiflexed ankle; the toe comes down smoothly,
and the flat sole rolls forward onto the toe during late stance. Toe rotation
counteracts foot pitch during toe-off, allowing heel lift. The planned stance
ends at 60% of the limb phase. The other foot is half a cycle apart, so both
have scheduled contact during the two overlap intervals. Swing transitions
to the next fixed heel contact with an eased positional and angular spline
and a clearance envelope for the rigid foot landmarks. There is no previous
sample anchor, velocity estimate, seek reset or frame-rate-dependent carry.
This is authored experimental timing, not a trajectory measured on a human.

Use actual hip, knee, ankle, toe and low heel/forefoot/toe-point bind
landmarks. Select global fixed ground targets for each stance heel and toe;
compute ankle translation from the rotated local foot geometry. For both
legs first intersect the permitted hip-height ranges from upper/lower bone
length and knee ROM under the same continuous pelvis X/Z schedule; choose a
shared reachable height. If the horizontal reach or the height intersection
is impossible, report an explicit error. Solve each knee in the forward
bend plane by exact two-sphere intersection, preserving both bone lengths.
Construct segment rotations aligning the bind and posed bone vectors.
No lower-limb twist dynamics, inverse dynamics, actuator force, foot-pressure
model, contact friction solver or knee pole selection for arbitrary authored
poses is implemented. A degenerate pole or unreachable target is a failure,
not a clamped success.

Foot landmarks are **rigid proxies** only; the actual GNM vertices have
multiple skin weights and the project's approximate morphs/correctives.
Therefore proxy contacts alone cannot establish floor clearance. The
explicit tests apply actual GNM skinning to the selected foot vertices using
the solved global lower-limb positions and rotations. The upper body is
neutral and clothing, shoes, full-body balance/torso motion, runtime arm
coupling, browser rendering, Blender images/animation and commercial
appearance are not evaluated. This does not claim a solved human walk.

The rationale for phase/contact and matched speed is from
[van der Zee et al. (2022)](https://doi.org/10.1038/s41597-022-01817-1),
[Fukuchi et al. (2018)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5922232/) and
[Sanchis-Sales et al. (2024)](https://doi.org/10.1038/s41597-024-04166-3).
Those studies inform measuring limb phases, contact and varying speed, not
the actual authored timing, dimensions or tolerances here. No motion capture
samples from those datasets have been fetched, fitted or evaluated.

## Acceptance, before any production use

- Shared tiny synthetic JSON fixture checks exact knee-circle geometry, bone
  lengths, forward bend plane failure, unreachable targets, separate heel and
  toe ground targets, simultaneous support, positive swing envelope,
  same-time/seek equality and continuity through scheduled boundaries in
  Python and TypeScript. These fixtures are not human assets.
- Real GNM foot-vertex tests require official hash-verified preparation and
  evaluate both sides across two cycles. Compare the prior authored walk
  through its existing pose/morph/LBS/plant and the deterministic experiment
  through the same skinning data. Report old and new rear ankle peaks,
  posterior reach, heel rise, toe contact, vertical gaps, knee, contact
  slide, max ankle world velocity/jerk and pelvis handoff. Retain the
  previous comparable quantitative gates. Read the actual source-vertex
  residual of the selected fixed heel/toe target during each contact,
  require at least heel, toe, swing and double-support samples, and require
  both actual target residuals within 2% bind leg length. This distance
  alone would permit a hovering foot: for **all** planned contacts including
  both feet in double support, require the actual selected anchor vertical
  gap and the minimum traced sole gap in absolute value below 2e-5 leg
  lengths (prior stance-floor tolerance). Require at least four planned
  heel, toe, true swing, mid-swing and double-support observations, and at
  least two consecutive same-anchor pairs separately in heel and toe
  contact. Measure the X/Z slip of each scheduled source contact (not an
  automatically chosen low point); each maximum must not exceed 0.30 leg
  lengths per second. Unavailable contact evidence is reported as null and
  rejects the experiment. Require every actual foot sole vertex above the intended ground
  (allow 2e-5 leg-length numerical round-off), including true swing;
  require positive mid-swing clearance and the previous comparable
  post-toe-off clearance and ankle motion non-regression. Also retain the
  former peak-knee reduction, and the comparable old heel/forefoot
  near-ground primary-region speed proxy (at least two paired samples per
  region, speed no more than old + 0.30 leg lengths/s). Those comparisons
  do not choose the planned stance samples: the independently scheduled
  actual contact tests remain mandatory.
- In the old single-primary plant, the previous non-primary foot at phase
  0.50–0.60 was implicitly labeled unplanted even when legitimate second
  contact was intended. Its old positive gap and source-gate failure remain
  visible in the comparison; they are not silently replaced by zero. With
  the explicitly scheduled double-support state, evaluate both actual
  contact targets, and label only feet outside scheduled stance as true
  swing. Ground penetration is never permitted in either category.
- Eight cycles retain each legacy measured stride and total advancement
  within 10%, and phase-aligned lateral drift within prior value plus 2%
  leg length. Also output exact nominal root movement. Actual 24/30/60 fps
  evaluation and a reversed query sequence compare identical time stamps
  with no alignment of the measured positions; retain 2% leg-length
  pelvis/ankle and 0.5% sole-gap tolerances. The legacy phase-boundary
  discontinuities remain observable; if any strict comparison fails,
  retain the result and do not adopt.

All numerical bands are engineering gates, not medical norms or measured
population averages. Run the new tests through the genuine official-asset
preparation and full existing suites. No test or production mode is changed
to make the experiment pass. Real data, visible side-view motion across
cycles, body/cloth integration and Python/Studio runtime equivalence must
be established before enabling this technique. The isolated experiment is
not yet executed or adopted.


## Source-aware weighted residual stage (still isolated)

Actual official-pack read-only measurements of the original rigid landmark
prototype showed default morphed heel/toe source shifts of about 20 mm in X
and 3–6 mm in Z; selected heel and toe vertices each had a single full joint
weight. This explained most of the world anchor error. Merely calibrating
the anchor to its default morphed rest point reduced maximum world-target
residual from about 0.0264–0.0266 to 0.00060–0.00064 leg lengths but did not
eliminate penetration or heel correction drift. At phase zero the lowest
actual heel vertex was a different nearby source from the chosen bind
landmark; at late toe roll a nearly full-toe-weight adjacent forefoot vertex
could lie slightly under the target toe.

The next isolated prototype keeps the same fixed phase schedule and
two-leg solver, but calibrates a complete default-morphed flat source
footprint once. The `walk_ik_contact.py` / `walkIKContact.ts` callback
receives actual weighted posed foot vertices in the identical source
order. At each requested time it iterates the two ankle targets against one
pelvis: for each planned contact, the lowest actual vertex's fixed flat
XZ reference follows the stride lattice, and its actual height must touch
the floor; in true swing the actual weighted sole is raised only as much as
required by the scheduled clearance envelope. At each iteration recompute
the actual deformed feet (including dynamic corrections) from the solved
transforms. Require residual ≤1e-6 m within ten bounded iterations or report
failure. No root/state carry, interpolation from previous frames or
whole-body post-skin lift is used. Moving from one source to another rolls
over its own flat reference instead of pinning unrelated heel and toe
vertices onto a single common XZ point.

For actual GNM, measure each contact against its exact selected source and
use same-source consecutive samples for slip. A near-flat foot can contact
either region; the authored heel-up/toe-up roll beyond 2 degrees requires
the appropriate forefoot or rear-foot source, independently classified by
fixed joint weights and bind Z. This 2-degree classifier is an explicit
engineering transition convention, not a clinical stance criterion. Also
check local ankle flex against the current rig's flex bounds; the exported
rig does not define a separate toe ROM, so toe angle alone cannot prove
anatomical acceptability. The complete real tests still reject unresolved
rear-lift/heel-rise/clearance/stride/velocity/jerk or playback differences.

Read-only in-memory official-pack experiment (two cycles, prototype algorithm
before this source was saved): world target residual ≤1.27e-7 leg lengths,
maximum absolute selected-anchor and sole gap ≤1.64e-8 leg lengths, true
swing gap minimum about +0.00143 leg lengths, and normalized stride advance
about 1.39931 per gait cycle. The previous actual posterior-lift and velocity
reductions remained; heel-rise proxy was only about 0.032 leg lengths and
the original post-toe-off clearance comparison still failed. A simple
quantile-based heel/forefoot region assignment also rejected 32 samples.
This new source uses a phase/pitch and joint-weight region contract.
A second read-only execution of the saved-source candidate logic on the same
official pack found target residuals 7.34e-7 / 1.94e-7 leg lengths, sole absolute
gaps 7.34e-7 / 3.49e-8 leg lengths, zero ineligible region samples, at least
42 heel and 18 toe same-source pairs per side, maximum slip 4.14e-6 leg
lengths/s, positive true-swing minimum about 0.00143 leg lengths, and ankle
local flex within the existing -40 to +30 degree ROM. Both strides were
1.399307 leg lengths. These were targeted local read-only measurements, not
a full CI/adoption pass. Heel-rise remained only 0.03265 / 0.03189 leg lengths
and post-toe-off minimum clearance 0.01077 / 0.01075 leg lengths, below the
legacy comparison gates. An earlier exact IK long-cycle measurement had zero
common 24/30/60 FPS/reverse-seek discrepancies and stable nominal stride but
failed the old per-cycle comparison at the legacy discontinuous seventh
cycle (old 1.2621 vs IK 1.3993 leg lengths); the comparison is retained.
The actual weighted contact is a meaningful advance, **not** complete motion acceptance.
The original rigid and prior failed curve/rolling candidates remain in the
separate evidence records. No production caller is connected.

For visual evaluation after numerical acceptance, render the same identity,
outfit, position, side camera and 2.16 s walking interval with the prior
renderer and the candidate. Use the same 24/30/60 sampling and fixed
ground/world framing (rather than following the pelvis to hide drift);
review full-body weight transfer, heel rise, toe departure, clearance,
sleeve and hem response, silhouette, and cycle transition at normal
playback. This requires full body skinning, wardrobe and both runtimes to
consume the solved joints consistently; neither this diagnostic nor the
rigid solver currently implements that production integration.
