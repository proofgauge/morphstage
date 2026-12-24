# Actual overhead reach on B+D actor arm source (research HOLD)

Parent: `0c2f48a6d4de3e1018261d118b4a405ec1722aa0`, only independent
research files. This deliberately avoids the old misleading `reach`
semantics (hand below shoulder). A true static upper arm angle of 135°
is authored on the tested C official raw arm shape, B actor shoulder/arm
bind and previous D local right shoulder correction. No production
clip, body source array, rig schema, exporter, garment solver, workflow,
full-rig/ocular pack or other body part is changed. Free CPU-only.

## Anatomical primary sources and limits

- [Ludewig et al., JBJS 2009, Motion of the Shoulder Complex During
  Multiplanar Humeral Elevation](https://pubmed.ncbi.nlm.nih.gov/19181982/),
  [full article](https://drrobertlaprademd.com/wp-content/uploads/2015/07/motion-of-the-shoulder-complex-during-multiplanar-humeral-elevation-2009.pdf).
  Consulted and directly inspected Fig.2 subject photograph, Fig.3
  clavicle axes, Fig.5-A and Fig.5-C measured graphs on 25 December 2026
  JST. Twelve healthy subjects with bone-fixed transducers. Actual
  scapular-plane elevation is 40° anterior to frontal plane; graph
  means show modest additional clavicle elevation, appreciable
  retraction and roughly 25–30° posterior axial rotation as arm gets
  high, with scapular upward rotation and posterior tilt. They report
  average changes about 6° clavicular elevation, 16° retraction,
  31° posterior axial rotation, and substantial scapulothoracic upward
  rotation. Most common-angle traces stop at 120°; mean end-range
  points around 130–140° are not universal limits.
- [Braman et al., unconstrained overhead reaching](https://pubmed.ncbi.nlm.nih.gov/19395283/),
  bone-fixed study: raising and lowering ratios differ (2.3 vs 2.7).
- [Giphart et al., normative biplane fluoroscopy](https://pubmed.ncbi.nlm.nih.gov/23389787/),
  rhythm depends on plane (scaption 1.6±.5:1, abduction 2.0±.4,
  flexion 1.1±.3). This does NOT justify a universal 2:1 law.
  All accessed 25 December 2026 JST. No photographs/graphics copied.

The official [GNM source](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape)
and locally approved Body 4.0 weights/source correspondence remain
those of C/B/D. Current 64-joint model has a shoulder control near the
chest and no independent scapula/clavicle articulation comparable to
those measured structures. In the raw A-pose the upper arm already
elevates about 45°. A conceptual increment to 135° could distribute
about 30° upward scapular rotation and 60° further humeral elevation,
but **that is a virtual reference, not a separately simulated scapula**.
Do not apply the entire 30° scapular change to the medial shoulder
control, which would create an excessive clavicle rise.

## Explicit pose contract

- Target upper arm is 135° relative to thorax-down, elevation plane
  40° anterior to coronal.
- Use modest authored shoulder-control increments of 4° elevation,
  10° retraction and 25° posterior axial rotation (ours, motivated
  by the article's measured directions and magnitudes). They are
  not patient-specific measurements and cannot recreate true AC/ST motion.
- Preserve the actor's neutral bone bend at the elbow (~17°); keep
  wrist/finger local matrices unless explicitly testing twist allocation.
  A 105° source-frame axial transport offset aligns the thumb's
  projected direction in the overhead posture (this offset includes
  frame transport and is **not** a clinical external-rotation angle).
- Retain the *same* complete lower pose source/rest shape and all
  corrective scalar coefficients, including previous D right shoulder
  compensation. No new muscle-field fitting. Preserve the precise
  legacy B actor balanced root, left arm, lower body, head, thorax and
  every non-right-arm joint matrix/position. The only altered positions
  are those with actual skin weights to the changed right arm subtree.
- Fixed neutral C pattern remains separate from B actor skinning bind.

This is not a new motion clip, an end-to-end animation, or clinical
ROM advice. The lack of an independent scapula and calibrated
high-elevation pose correctives is a known limitation.

## Actual full-skin measurements at .36s

Full 63,496 skin faces; no adjacent/coplanar/tangent exemptions beyond
the existing strict intersection metric, no loosened tests. All four
B+D lower poses have zero arm-region crossings. Actual overhead
bone lengths are preserved within less than .00015mm in the three
reported segment lengths (float32 roundoff). All true face regions,
ears, eyes, feet and body vertices without right-arm weights remain
byte-identical; broad head mask includes shared neck motion.

| Profile | Upper arm elevation | Elbow bend | Wrist above GH / skin crown mm | Full skin lower→raised | New right arm crossings |
| --- | ---: | ---: | ---: | ---: | ---: |
| Neutral | 135° | 17.225° | 387.20 / 65.80 | 241→251 | 10 |
| Athletic | 135° | 17.179° | 400.90 / 59.22 | 235→354 | 119 |
| Tall | 135° | 17.158° | 410.92 / 57.57 | 235→367 | 132 |
| Heavy | 135° | 17.179° | 400.90 / 55.15 | 274→407 | 133 |

**Actual overhead reach succeeds geometrically, but every profile is
a strict skin failure.** All new pairs are right-arm/right-arm; no
existing pair is removed by this static pose. Max displacement of
shared skin outside the C arm source shape mask is 71.77/78.06/
81.67/83.96mm. Shared neck-containing head-mask displacement
39.13/44.50/46.80/49.16mm. These very large boundary movements
are not natural acceptance.

| Profile | Source-arm boundary rest→lower ratio p95/max | rest→overhead p95/max | >1.5 edges lower→overhead |
| --- | --- | --- | --- |
| neutral | 1.514 / 1.708 | 2.885 / 3.638 | 6→42 |
| athletic | 1.563 / 2.016 | 3.056 / 5.078 | 9→53 |
| tall | 1.530 / 1.867 | 2.910 / 4.332 | 7→53 |
| heavy | 1.594 / 2.551 | 3.874 / 8.057 | 10→58 |

Broader shared region has severe stretch and collapse (e.g. neutral
maximum edge ratio 60.58; athletic 24.72; tall 10.82; heavy 30.53).
The high-ratio edges include very small reference edges; they are
reported, not disregarded. This failure calls for a proper deforming
shoulder/scapula/swing-twist skinning contract, not simply an angle
change, clipping, or deletion of corrective data.

A limited alternate transport twist/shoulder-roll scan also fails:
athletic upper transport 90/105/112° with nominal clavicle roll 25°
produces 95/119/165 new right arm pairs; heavy 108/133/170.
Reducing the clavicle roll does not solve the failure. The thumb
projection improves toward nominal ~105° but contact does not; a
separate twist allocation study can distinguish upper-arm and wrist
rotation effects.

## Actual full sleeve verification

Real `evaluate_character` with same B+D source, same time, exact lower
and overhead rest arrays, fixed C neutral pattern, full sleeve=1,
zero wind, hair/beard absent, reset plant/wind histories. Existing
8mm body, 6mm layer, 14mm shell-layer constants and gate functions
are unchanged. Top source IDs/indices are identical between the two
poses. True distal/non-weighted post-evaluator body vertices remain
byte-identical.

Measure not only one shortest sleeve track, but fixed material paths
in four angular sectors of the source arm. Every path is selected
from the lowered rest source topology and reused in the actual
raised pose. The shortest occasionally coincides with the sector-zero
path; these are diagnostic proxy tracks, not literal tailoring seams.

| Profile | Sport top minimum gap lower→overhead mm | Bottom gap mm | Existing body/layer | Fixed shortest final lower→overhead mm |
| --- | --- | ---: | --- | --- |
| neutral | 16.189→11.696 | 12.003 | PASS/PASS | 297.257904→297.257904 |
| athletic | 16.849→9.927 | 10.188 | PASS/PASS | 307.412781→307.412689 |
| tall | 17.974→12.322 | 12.268 | PASS/PASS | 317.249390→317.249390 |
| heavy | 10.994→9.225 | 7.99999 | PASS/PASS | 303.342682→303.342560 |

All 20 sport tracks (including shortest and four sector paths per
profile, some overlapping) change at most .000153mm final
lower→overhead. This is promising **material track length**, not
whole sleeve/sewability. The shoulder/root source section width proxy
on the two principal axes in the actual local arm-normal plane at
progress .2±.08:

| Profile | Lower width pair mm | Raised width pair mm |
| --- | --- | --- |
| neutral | 174.40 / 148.06 | 172.90 / 144.67 |
| athletic | 192.66 / 158.29 | 196.85 / 155.53 |
| tall | 198.04 / 163.14 | 195.74 / 155.54 |
| heavy | 232.02 / 171.92 | 233.20 / 174.18 |

Mid (.5) and cuff (.9) widths are nearly identical; the greatest
width increase in this sport fixture is +4.19mm (athletic root first
axis, approximately 2.18%), with heavy second root axis +2.26mm.
Therefore length correspondence alone cannot establish the user's
requested no lateral widening. More seriously, selected sleeve
edge strain p95 / max lower→overhead: neutral 1.048/4.919→1.467/51.802,
athletic 1.053/4.168→1.542/43.695, tall 1.057/5.057→1.533/30.375,
heavy 1.050/3.180→1.628/24.359. **The sport solver numerical gate
passes but material deformation is plainly nonphysical.**

Business top/belt layering remains FAIL: athletic
3242→3170, heavy 4405→4061 pokes. Body gates pass (raised top
10.388/9.525mm); four-sector tracks remain nearly fixed. The
business root first axis grows 3.66mm athletic, and the second
axis grows 2.76mm heavy. No business-layer success or garment
visual claim.

## Reproduce, and controlled real render entrance

```sh
python tools/diagnose_actual_overhead_reach.py \
    --weights /private/gnm_body.npz \
    --asset-dir /private/legacy-pack
# --only geometry / --only cloth
```

For a private real render use the exact already verified C/B/D source,
and the branch's `overhead_pose(C,view,pose)` in a temporary evaluator
fixture. `view` is D with the actor B bind,
`fixed_actor_pose(C,view,pose)` is the corresponding lower reference.
Build wardrobe using the *same immutable C neutral source pattern* and
actor-skin using B. Identical renderer/camera/light/profile/time, and
fresh evaluation per pose. This branch does not publish raw source
data or claim a rendered improvement.

Three worst remaining faults:
1. New right arm self-crossings in all four profiles and severe seam
   stretch/collapse.
2. Localized upper sleeve widening, extreme local edge strain, and
   old business-layer overlap despite perfect tracked lengths.
3. No independent scapula, learned pose deformation, temporal motion,
   Studio/official bone-frame parity, or art pass.

HOLD. Existing branch results are not overridden; a true raised hand
must pass skin/clothing continuity before adoption.

## Follow-up: anatomically separate axial twist, official helper reference

The exact official Body 4.0 weights do **not** include a learned
`pose_correctives_regressor`. They do contain an 88-joint helper
deformation rig, whereas the existing runtime uses collapsed 64
controls. Consulted actual pinned
[official helper implementation](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_deformation_rig.py)
and source weights locally 25 December 2026 JST. For the right arm
the driver's own arm row removes proximal axial twist, and the
three arm helpers carry 25/50/75% of the control arm twist. The
three forearm helpers are driven by the **hand control's**
axial rotation (not the elbow's), likewise 25/50/75%.

A simple transport upper-arm-only twist can overload the skin.
Use the actual actor elbow→wrist axis to distribute axial motion:
either a rigid forearm rotation (diagnostic A) or wrist control
plus the official weighted helper difference (diagnostic H), keeping
the upper arm elevation 135°, same clavicle increments, neutral
elbow angle, same wrist position for each matched axial allocation,
D rest source and all other body data. Choose an approximate
thumb-up projector (not an independently measured patient ROM).
An allocation such as upper transport 60° with forearm/wrist 66°
matches the hand orientation without putting all 105° on the
humerus; official local arm swing-twist driver for these different
allocations actually varies about 15.617/30.712/45.814/60.916/
76.011°. Transport offset is not the measured clinical external
rotation.

Apply H only as a pure deformation difference: feed actual posed
control matrices and local axes to GNM's official
`deformation_joint_transforms_world`, and sum the difference of its
right-side twist rotation row and corresponding collapsed control
row with actual official dense weights on the same local rest
coordinates. Seven right-arm twist rows (including original proximal
control), 2,765 source vertices, 274 outside the C shape region.
No other row or asset data altered, all vertices outside actual
helper support byte-exact. This is NOT a production 88-row skinning
implementation and does not apply official helper motion to all other
body parts or eyes. The helper comparison omits a garment integration;
it cannot claim improved cloth.

The exact right-arm-weighted-face contact metric considers all
triangles potentially intersecting the changed right-arm AABBs,
not just arm/arm candidate face intersections. Lower C/B/D and
lower C/B/D+H have zero affected crossings in both profiles.

| Upper transport / forearm or wrist axial degrees | Athletic direct rotated forearm | Heavy direct rotated forearm | Athletic wrist+official H | Heavy wrist+official H |
| --- | ---: | ---: | ---: | ---: |
| 30 / 90 | 105 | 133 | not run | not run |
| 45 / 87 | 100 | 117 | 105 | 132 |
| 60 / 66 | 100 | 108 | 105 | 130 |
| 75 / 45 | 94 | 107 | 105 | 130 |
| 90 / 21 | 95 | 108 | 105 | 129 |
| 105 / 0 | 119 | 133 | 106 | 129 |

All contacts are new right-arm internal crossings relative to the
lower baseline. The rigid forearm split alone can reduce twist-related
pair counts but not solve them. Official right helper rotation
difference similarly fails to clear shoulder swing contact; the
nominal heavy case improves only 133→129 and most alternate
allocations worsen. Do not treat the published helper rig as a
contact solution or claim that full official GNM integration would
pass. The helper reference is stored as a distinct read-only tool:

```sh
python tools/diagnose_overhead_twist_allocation.py \
    --weights /private/gnm_body.npz --asset-dir /private/legacy-pack
```

This separates humeral twist, wrist articulation and swing; the
most important remaining issue is high-elevation shoulder/axillary
skin deformation, not a larger correction-disable trick or arbitrary
wrist turn. Next research should address deformation near the shoulder
swing with anatomically constrained scapular geometry, an actual
high-elevation deformation operator and shared material evidence.
Keep the successful lower B+D research geometry and current main
untouched. Elapsed about 15 minutes including independent full CPU
geometry/cloth/twist trials; no new art render or acceptance.
