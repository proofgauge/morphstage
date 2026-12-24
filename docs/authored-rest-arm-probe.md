# Fixed measured quiet direction, rest-arm research (HOLD)
 
Source-only independent candidate; full walking, skin and garment acceptance
not asserted. Existing main unchanged. This branch is not the prior
rejected lateral-pelvis variant. Base `a30de87a862d69a74898777f7fd20c189df37942`;
same reachable root height, zero-twist lower solver, two-second clock,
foot anchors, scoped knee correctives and original GNM body hierarchy.

The existing authorized frozen HOLD 004 reference (SHA256
`b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`)
supplies only median normalized upper/forearm segment directions in its
original pelvis-local frames 0–30, native dt .008333 s. No captured
motion array, data, model, output mesh or image is published here.
Upper rotations are the single minimal rotation from target bind
direction to that median reference direction. Axial twist is not
observed. Existing elbow only admits local Z geometry, so a single
projected forearm direction is used; left residual 9.50 degrees, right
0.59 degrees. All four local matrices pass existing semantic-axis
representation and ROM. Wrist, shoulder/clavicle, spine, root and all
lower joint matrices remain unchanged outside the arm subtrees.
No natural arm swing or source-matched walking claimed.

Actual 241 ticks old/new lower gate reports are exactly equal; both
pass. The strict lower skin material invariant fails: existing semantic
right arm flex 9.1975 degrees activates `raise_arm_r`, yielding up to
38.3 nanometres non-arm lower corrective displacement and actual sampled
lower skin float32 delta 59.6 nm. That is an explicit HOLD, not a
correction-field edit. Foot corrective delta is exact zero and lower
rig weights contain no arm influence.

An actual old/new 3-pair still entry uses the exact previous CPU common
camera and authored clock at 0, 150 and 240. No audio.

```sh
PYTHONPATH=OFFICIAL_GNM_SOURCE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/render_authored_rest_arm_probe.py VERIFIED_OLD_RUNTIME OFFICIAL_GNM_WEIGHTS VERIFIED_004 --out-dir PRIVATE_EMPTY_DIRECTORY --threads 2
```

`tests/diagnose_authored_rest_arm_probe.py` verifies actual body
self-crossings, existing collision/layer gates, and fixed-sleeve material
longitudinal graph paths and projected cuff width. The executed strict skin and garment results follow. The local CPU render is diagnostic only, not a production
acceptance criterion. The earlier actual fixed-camera full GNM images
from the reachable-height study were viewed at ticks 0, 120, 170, 240
(2026-12-25 JST); the A-pose arms and rigid rear foot were conspicuous.
The candidate stills are a separate optional local CPU comparison; no
new rendered visual pass is asserted here.

Primary biomechanics context: Collins, Adamczyk, Kuo (2009), DOI
10.1098/rspb.2009.0664, author-hosted full paper
https://www.andrew.cmu.edu/user/shc17/Arm_Swinging/Collins_2009_PRSB.pdf
(read 2026-12-25 JST). Their ten-person experiment and dynamic modeling
support the importance of normal arm swing to whole-body mechanics; a
fixed quiet reference cannot establish this. No copyrighted study
figure or measured subject data copied.

No raw official asset or motion data, no new package, no paid service.

## Final actual runtime evidence (HOLD, exit 0)

Old runtime and hardened knee-corrective scope same as
`a30de87a862d69a74898777f7fd20c189df37942`. Official Body 4.0 raw weights
SHA256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`,
official source revision `69a73d4e70c0daacdb2af9e71cc8e52260868781`.
37,105 actual vertices; 64 named control joints. No new source shape,
skin binding, official model weights, arm correctives or thresholds
modified. Main `6413c02fa7c0965f87d2a03e722037fe7ba79347` scoped knee
correction remains untouched. The earlier own-repository strict skin
intersection helper from `0c2f48a6` is reused verbatim (blob
`b4ddae3aef72eeee893418e7b8fc27c713628ca0`) for these isolated
noncoplanar nonadjacent interior triangle-intersection checks. Tangent,
coplanar and shared-topology contact are not measured by this metric.

| Measured geometric angle (degrees) | Left base -> candidate | Right base -> candidate |
|---|---:|---:|
| Upper segment error to quiet median | 23.113 -> 0 | 31.001 -> 0 |
| Upper segment inclination from vertical-down | 44.480 -> 21.859 | 44.480 -> 13.618 |
| Forearm direction error to quiet median | 43.010 -> 9.503 | 42.576 -> .590 |

Quiet variation is independently small: observed maximum source segment
angular spread from its median upper L.319/R.305 degrees, forearm
L.331/R.364 degrees. This is a static angular reference only, not source
arm-swing timing, wrist pose, humeral twist or anatomical motion capture
of the target body. The left projected forearm's 9.503-degree residual
is far greater than the quiet variation, so do not label it a full
source match.

Both 241-tick actual lower solver runs have zero reach/ROM rejects, pass
the same existing weighted floor/anchor/slip/ankle jerk and bone length
gate, and both complete. The complete old/new **per-side gate report
objects are identical**. Same original root height range, same route,
clock, contact labels, foot anchors. Actual joint/rotation arrays outside
the two arm subtrees at all three sampled full poses are byte-identical.
The existing arm reactive corrective has lower source leakage
38.3 nm; actual sampled lower skin delta max 59.6 nm. No lower material
has arm weights, no foot receives the corrective. This is explicitly
retained as strict lower-surface invariant failure and no gate is
loosened.

### Whole skin intersections, actual sampled poses

| Tick | Old all | Candidate all | Old arm-related | Candidate arm-related | New pairs |
|---|---:|---:|---:|---:|---:|
| 0 | 250 | 704 | 0 | 451 | 458 |
| 150 | 252 | 653 | 0 | 398 | 405 |

These are strict actual triangle crossings, not pixels or an anatomical
diagnosis. Existing old unrelated body crossings remain. Candidate
creates hundreds of new arm-related crossings; exact resting segment
direction alignment alone is insufficient.

### Real fixed-source short/long sleeves at t=0, calm

Actual existing pattern/garment extraction, LBS, unchanged collision
resolver, old outside-body/layer assertions. No added wind, no new
garment solver, no post-fit mesh adjustment. A separate exact
crossing audit detects mixed body/top triangle intersections even
when source-vertex gap checks pass.

| Garment | Old/new top material vertices | Old/new existing outside and layer checks | Strict body-top intersections old -> new |
|---|---:|---|---:|
| Sport tee, length setting .35 | 4593 / 4593 | pass/pass both | 0 -> 737 |
| Business full sleeve, setting 1.0 | 8631 / 8631 | pass/pass both | 0 -> 711 |

Same source indices/topology in each comparison. The fixed material
cuff IDs are the distal .04 source-progress boundary band, dominant
arm/forearm family; proximal source band progress <=.08. A shortest
path on the old unposed top mesh is fixed for every sampled cuff point
then measured identically on both actual posed garments. Cuff width is
projected diameter perpendicular to the actual terminal limb segment;
selected boundary-edge sum is not assumed to be a closed circumference.
All 39/39 sport and 20/22 business cuff material paths were connected.
This directly measures shape changes despite unchanged topology.

| Sleeve | Material path median old -> new mm | Max same-path abs length change mm | Projected cuff width change mm | Selected boundary length change mm |
|---|---:|---:|---:|---:|
| Sport left |143.543 ->141.640|41.010|+.000006|-.000004|
| Sport right |142.065 ->141.407|42.227|+.100710|-6.185734|
| Business left |483.047 ->483.970|24.696|-.000007|+.000070|
| Business right |480.884 ->478.742|12.335|+.000010|-.000031|

Width is mostly preserved in this particular lowering experiment, but
the shirt cannot be accepted: multiple material paths deform by
centimetres and the right sport cuff selected boundary shortens by
6.19 mm. No assertion regarding raised-arm sleeve width, sewing
pattern, constitutive strain, arm swing, wind response, other body
profiles or temporal cloth behavior.

### Worst remaining faults, in order

1. **Actual geometry fails**: 451/398 new arm-region intersections
   in the GNM whole skin and 737/711 actual mixed body/top crossings in
   the sport/business garments, even though existing source-gap/layer
   checks pass. Those checks alone are not a sufficiently strict
   acceptance gate here. The old rig/morph geometry, shoulder and
   garment contact must be handled jointly in future work; do not
   hide crossings by loosening checks or suppressing triangles.
2. **Material shape regression**: same source topology still deforms
   individual sleeve paths by up to 42.23 mm; right sport cuff selected
   boundary loses 6.19 mm. Direct source topology is not cloth
   length preservation, and projected width alone misses this.
3. **Limited posture fidelity**: left forearm still 9.50 degrees
   from quiet source due to local Z-only representability, with static
   arms, unchanged clavicle/trunk/hand/finger behavior and rear foot.
   The existing tiny lower corrective leakage also prevents strict
   byte-invariant lower skin. No natural swing or full-body acceptance.
   No visual result beyond old image inspection and the new paired
   render entry is represented as passed.

### Reproduction and timing

```sh
PYTHONPATH=OFFICIAL_GNM_SOURCE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/diagnose_authored_rest_arm_probe.py VERIFIED_OLD_RUNTIME OFFICIAL_GNM_WEIGHTS VERIFIED_004
python -m pytest -q tests/test_authored_one_step_diagnostic.py tests/test_authored_rest_arm_probe.py
```

Actual full diagnostic exit 0 and existing four plus new three
source-only test functions all pass in the exact in-memory overlay
(read-only cloud). Source matrix and contact rejection is the result,
not a software execution failure. CPU test took approximately three
minutes, research/implementation/validation about seven minutes
(2026-12-25 JST). No paid service/new package, no raw/derived target
mesh or source motion file, no main change or merge. **HOLD**.
