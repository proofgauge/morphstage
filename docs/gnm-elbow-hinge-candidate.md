# Elbow-only official bone-frame correction — independent candidate

**HOLD pending actual clothes, contact, and visual nonregression.**
Not a new hand IK solver, new prayer pose, or accepted animation library.

## Reproduced defect

Both original runtimes map each authored joint component to a separate world
Euler component. Elbow signs are (0,0,−1) on the left, (0,0,+1) on the right:
the flex axis is multiplied by zero. On the verified GNM Body 4.0 runtime
a +90° elbow flex therefore left both measured elbow joints at their
17.225° neutral bend and emitted zero Euler rotation; the morph corrective
nevertheless became 0.642857. Editing only pose angles cannot resolve this.

A direct actual-FK +10° input sweep of all existing SIGN joints confirmed:

| Control family | flex rotation | yaw rotation | roll rotation |
| --- | ---: | ---: | ---: |
| hips, spine 1–3, neck, head, legs, feet, eyes | 10° | 10° | 10° |
| knees | 10° | 0° | 0° |
| shoulders | 2° | 10° | 10° |
| upper arms | 1.5° | 10° | 10° |
| elbows | **0°** | 0° | 10° |

The latter yaw/roll/range semantics are left as existing behavior; this is
not a whole-rig anatomical calibration.

## Official source and axis

Source inspected 25 December 2026 JST:
[GNM shape API at pinned revision](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README.md)
and [bone-aligned conversion implementation](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_xnp.py).
The Body model uses bone-aligned rotations; a bone-frame axis-angle is
converted by the official orientation B. The official model card and verified
weights are the same Body 4.0 source already used by Morphstage
(SHA-256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353).

From actual bind arm→elbow and elbow→hand direction cross products, the dot
product with the official elbow B[:,1] is 0.999986 on both sides. Positive
rotation about this axis increases flexion and moves the forearm forward/up.
The existing exporter already writes this orientation chunk; Studio now reads
it. No weights or geometry arrays are modified or redistributed. The optional
bone-frame input to the conversion helper preserves the old behavior for
callers without those arrays; the normal actual-body render paths use them.

Use a relative increment from official neutral, with a cap of 150° total
flexion (the existing rig's authored upper bound). Compose any preexisting
elbow roll as the old Euler rotation and then the official hinge rotation.
A zero flex preserves the prior bytes. This is a one-axis correction:
forearm pronation/supination, changing humeral rotation, and full deformation
rig twist distribution are not implemented or implied by it.

## Initial real measurements

With the official runtime geometry, +90° flex became 107.2248° left and
107.2248° right (neutral 17.225°); +150° became 149.9996° both sides.
Max bone-length arithmetic error in the sampled neutral tests was
0.000053 mm. The Python and TypeScript actual bind/FK comparison sampled
both elbows at 0/10/45/90/120/150 degrees with 0/+7/−11 degree legacy rolls:
36 fixtures, max local Euler difference 1.20e−7 radians, max world joint
coordinate difference 0.000120 mm.

The seated-prayer crash repair is a separate branch and its visual gesture
remains HOLD. Rendering a real seated scene with two hands together, head
and neck relaxed and no intersecting fingers, sleeves or body is a distinct
future gate. Do not use these numeric hinge results alone to adopt the
candidate for all clips.
