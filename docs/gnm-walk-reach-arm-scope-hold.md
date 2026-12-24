# Walk / reach arm target feasibility (isolated diagnostic HOLD)

This work depends on the separately rejected official elbow hinge candidate.
It does not update any runtime clip, alter gait/foot placement, or introduce a
new global semantic mapping. It is a controlled diagnosis of **walking and
a single deliberate right-arm reaching gesture only**.

## References and target intent

- Actual anatomical GNM data: same pinned official Body 4.0 source already
  identified in [official elbow hinge candidate](gnm-elbow-hinge-candidate.md).
- [Detailed kinematic evaluation of shoulder motion during normal gait](https://dpcsms.delapress.com/index.php/dpcsms/article/view/145),
  accessed 25 December 2026. The study's 45 healthy young men had a reported
  average flexion-extension shoulder excursion of 24.6° (SD 3.4°); abduction-
  adduction was much smaller. This is a guide to a controlled ordinary walk,
  not a universal reference for all ages, speeds, shapes and tasks.
- [Control and function of arm swing in human walking and running](https://pubmed.ncbi.nlm.nih.gov/19181900/),
  accessed 25 December 2026. The experimental treadmill study supports an
  arm-counterrotation relationship with the trunk and lower-body movements.
  This task does not claim the full body dynamic response is simulated.

The target reaching gesture is an authored forward upward trajectory, not
a clinically defined motion. The selected peak is roughly shoulder +0.12 m.
No study figure, photograph or model geometry is copied.

## Actual-body baseline

49 samples across the 1.08-second walk and the 2.9-second reach. Right upper
arm length 258.349 mm; forearm 253.947 mm; unchanged within 0.0003 mm
between baseline, hinge and trial. The hinge alone produced these failures:

| Metric (real FK) | legacy | official elbow alone |
| --- | ---: | ---: |
| Walk right wrist forward/back range | 25.35 mm | 15.93 mm |
| Walk right total elbow bend range | 17.23° stationary | 33.22–41.22° |
| Reach right wrist maximum height relative to shoulder | −223.55 mm | −182.86 mm |

Existing arm flex rotates only 0.15° per semantic degree. A test inflating
arm commands to 40±85° increased the actual walk sagittal motion to only
15.5°, while introducing an undesirable ~220 mm lateral wrist displacement
relative to the shoulder, and incorrectly activating scapular/corrective
controls. This is not valid anatomical calibration.

For the clip-specific **diagnostic only**, using a 1:1 arm flex rotation,
walking 5±15° in reciprocal phase and arm roll −40° delivered actual
20.5° upper-arm sagittal swing and 175.13 mm wrist forward/back range.
A right-arm authored reaching swing (flex 55→93°, roll −5°, yaw 45°)
raised the wrist to +116.65 mm relative to shoulder. Other clips are never
modified. Upper and forearm bone lengths remain unchanged.

## Strict sampled skin crossings, identity dependence

The script measures strict noncoplanar interior triangle crossings of
dominant skin source groups: left arm/torso, right arm/torso, left/right arm.
The uniform-grid AABB broadphase preserves these candidate triangle pairs.
No tangent, coplanar, shared-edge or continuous-time contact claim is made.
The four profiles each use five samples; a sampled zero is not a global pass.

Legacy and hinge-alone had zero of these selected cross-group hits for both
clips and all four identities. The fixed athletic walk recipe at roll −40°
had zero for athletic/tall, but neutral 86–121 per arm and heavy 194–246 per
arm (sampled maxima), so it is a failure as a general recipe.

Trial shape-dependent angles, **not approved runtime parameters**:

| Profile | first sampled-zero walk roll | wrist fore/aft | maximum lateral wrist distance | first sampled-zero reach right arm flex base / roll / yaw | peak wrist height |
| --- | ---: | ---: | ---: | ---: | ---: |
| athletic | −40° | 175.1 mm | 115.9 mm | 55 / −5 / 45° | 116.6 mm |
| neutral | −20° | 149.3 mm | 247.5 mm | 55 / −5 / 45° | 116.6 mm |
| tall | −40° | 175.1 mm | 115.9 mm | 55 / −5 / 45° | 116.6 mm |
| heavy | −15° | 143.5 mm | 276.7 mm | 55 / 25 / 30° | 167.8 mm |

The nonreaching arm stays at its original controls. The neutral/heavy relaxed
walk remains too wide and unnatural; the morph-dependent shape versus fixed
bone pivots should be solved rather than hiding the problem by spreading
the arms. No interpolation rule for arbitrary morph combinations is approved.

## Actual sleeve and existing collision gates, unchanged

On the previous elbow-only candidate the real business long-sleeve source
measurements at .36 s for walk/reach retained all source IDs/edges. Existing
outer-body tests passed and minimum shoulder/root gap stayed 8.0 mm, cuff
18.25–18.55 mm. The right sleeve track arc ratio shortened to 0.971/0.966
(legacy approximately 1.000). Belt/top layer test counted 7571→7075 pokes
walking and 3414→3442 reaching: both old and new failed.

With the scoped arm target on the athletic figure, actual sports tee/shorts
evaluations at walk .27 s and reach 1.45 s passed the existing outside-body
and layer assertions both before and after. This is sampled and does not
prove fabric motion. The athlete in business long sleeves at reach 1.45 s
used exactly the same outfit, shape and time in old/new. Existing body
clearance passed; root/cuff remained 8.00/18.44 mm; right sleeve track arc
1.000→0.96885 and the root cross section changed from 198.29 to 195.10 mm
rest→posed (no extreme width expansion in that sample). The belt/top
layer failure **worsened 3275→3441**, and the sleeve arc still shortened
roughly 3.1%. The existing full difficult Greek-chiton baseline was also
layer-failing (chiton/belt 946); the unrelated candidate rerun was stopped
after the known broad NO-GO, not represented as a pass.

## Reproduction and decision

```sh
python tools/diagnose_walk_reach_arm_scope.py
```

Uses only the official locally prepared GNM pack, existing NumPy, and the
same scene. No data is uploaded, no render or paid model is required and
the diagnostic restores the temporary arm mapping after each scenario.

Worst remaining defects, worst first:

1. Generic fixed angles cause genuine arm/torso penetration at some shapes;
   sampled-safe wider angles do not yield believable arm-hang geometry.
2. Real raised long-sleeve business layer rejection worsened, and sleeve arc
   conservation is unmet despite unchanging skeleton lengths.
3. The short sampled trajectory and scoped shoulder/wrist directions do not
   establish natural motion, including acceleration, forearm pronation,
   hand posture, wind, head/neck behavior, or continuous contact.

**HOLD.** The independent diagnostic branch does not alter any runtime
clip. Keep the official elbow hinge fix separate and reject global
defaulting until coherent morph-aware joint/arm pose and garment constraints
are established and appropriate real render comparisons pass.
