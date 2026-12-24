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

## Nonregression and failed contact gates

26 previously evaluable built-in clips × 3 sampled times (0, .36, 1.25 s)
kept all **non-elbow local Euler data** and the existing corrective weights
byte/number identical; the resulting skeleton bone lengths differed from
bind by <0.0005 mm. The existing seated-prayer crash is separately tracked,
not counted as a successful clip.

Actual athletic-preset nearest-surface signed-gap proxy, forearm/wrist/hand
dominant source vertices against torso-dominant skin:

- idle, walk, run, pray, sit, reach, sleep_side, pray_orans at .36 s: old/new
  zero counted penetrations against this torso proxy.
- **pray_gassho** at .36 s: elbow angle **17.2 → 129.2°**, but old zero → new
  **277** nearest-normal negative-gap vertices, worst −21.55 mm. This
  is a concrete rejection even though a vertex-normal proxy is not a
  continuous triangle intersection proof. A static angle remap is not
  enough: arm/shoulder/wrist target geometry and contacts need calibration.

Real dressed character gates reused without loosening:
- sport_set walk: old/new pass existing outside-body and layer checks.
- business_suit reach: old/new failed existing belt/top layer overlap
  (3371 → 3301 counted pokes). Existing failure improved numerically but
  is still not accepted.

**No runtime integration.** A contact-preserving arm target solver, actual
motion/cloth validation and independent visual review are required before
this mapping can become the default. No existing collision check is relaxed.

The seated-prayer crash repair is a separate branch and its visual gesture
remains HOLD. Rendering a real seated scene with two hands together, head
and neck relaxed and no intersecting fingers, sleeves or body is a distinct
future gate. Do not use these numeric hinge results alone to adopt the
candidate for all clips.
