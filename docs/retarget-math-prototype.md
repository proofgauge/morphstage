# Proper-frame retarget and fixed-contact residual math (prototype, HOLD)

Independent follow-up to the safe ASF/AMC intake candidate
`298e475c0a2785e576ada4a6712e819c42a61b3f`. All new operations are pure
numerical diagnostics; no source dataset was fetched, no actual measured
gait was decoded, no production scene/gait/path/cloth/Studio code was
changed, no animation or rendered GNM figure was created. Previous actual
gait NO-GO and CMU 503 remain unresolved.

## Real target conventions, separate from source calibration

The verified local GNM Body v4 pack is from official model source revision
[69a73d4e70c0daacdb2af9e71cc8e52260868781](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781)
and weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
The exporter includes the official `boneOrient` matrices together with
`jointBind` and `jointParent`. The official
[rotation-frame conversion](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_xnp.py#L1056-L1104)
specifies conversion of bone-aligned rotations to world-aligned rotation
space by a proper basis B; the matrix form is B R B^T. The official
[deformation-rig documentation](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_deformation_rig.py#L730-L762)
identifies the third column as the bone axis.

In contrast, Morphstage's current `lbs.forward_kinematics` uses **world-
aligned local Euler deltas** (column vectors, Rz@Ry@Rx), accumulating
parent rotations and rotating parent-to-child bind offsets. It does not
interpret the exported bone orientation as its local axis. Existing
`motion.SIGN` defines anatomical control-to-Euler signs; never substitute
a source tuple, raw axis-angle rotation or a target bone-frame rotation
directly. Verified lower target chain:

- hips root -> left/right leg -> corresponding knee -> foot -> toe_base;
  actual parent metadata checks must pass.
- Hip forward leg flex is negative local X for both sides; leg yaw/roll
  and foot yaw/roll signs differ by side. Knee flex is positive local X;
  **knee yaw/roll signs are zero** even though GNM rig ROM describes small
  ranges for those controls. A matrix requiring those angles is not
  representable by the production semantic evaluator.
- Toe-base joints exist but **current ROM omits both**; the existing
  default sign fallback is not an explicit anatomical contract. This
  prototype rejects unrated/non-explicit joint rotations, including
  unrated toe identity as a ROM certification. True supported toe motion
  remains a required separate improvement, not a silent assumed range.
- Meter stage coordinates, +X anatomical left, +Y up, +Z forward.
  CMU's documented root position scale for its .45-inch table is
  .0254/.45 m per stored unit, reused from the parser. Actual ASF
  source axes/orientation have not been observed.

## Pure mathematical contract

`cmu_root_delta_stage` requires a caller-verified proper global source
world-to-stage basis S and reference source root position/orientation.
Translation is S (p-p0) * .0254/.45. Root rotation is S Q(t) Q0^T S^T:
global heading mapped once at root. No floor adjustment, root-height
fitting, morphology scale or path edits. The present tests supply explicit
invented axes; no claim they are the actual CMU 35-6 axes.

`transfer_local_rotation` requires already decoded global source parent
and joint rest frames P0/J0 and motion frames P/J. Relative source motion
in its neutral bone basis is
`Ds = (P0^T J0)^T (P^T J)`. A must be a separately verified proper
alignment of homologous source/target anatomical bone axes. With target
official proper rest-bone orientation B, the local world-aligned
rotation for Morphstage is `B A Ds A^T B^T`. Common source parent/global
root rotation cancels. This is the corresponding target parent-relative
delta even though existing target FK accumulates global rotations.
Source hierarchy links requiring composition must be resolved upstream.
A is mandatory, not silently identity; the target B alone does not
identify source axes, anatomy, sign or orientation. Actual source ASF FK
is still missing.

`decode_semantic_angles` inverts Rz@Ry@Rx on the principal nonsingular
Euler branch, and inverts the actual existing SIGN for rated joints.
Disabled axes must be numerically zero before any ROM evaluation.
Non-representable axes, out-of-range angles, missing/non-explicit
controls, singular frames and improper rotations raise an explicit
failure; no clipping/reallocation. Strict limits used from the target
rig, no new anatomical range. Numerical orthonormal and matrix roundtrip
tolerance 2e-6 (whole matrix); disabled-axis tolerance 1e-6 rad, only
for numerical residual. The accepted tuple reconstructs the original
local rotation within that matrix tolerance, using production's real
Euler implementation. This is not a temporal Euler-unwrapping or
trajectory solution.

`support_contact_residual` measures an explicit fixed list of material
sample IDs against their fixed world reference points during a support
interval. Reports maximum per-ID horizontal and vertical drift, centroid
horizontal drift, maximum support-patch floor distance, and minimum
full-foot sample floor clearance. The same sample correspondence,
not a moving nearest vertex/sole proxy, is needed to diagnose support
drift/yaw. An unchanged centroid can conceal substantial individual
drift. `minimum_floor_clearance` exposes swing clearance separately.
Nonfinite/overflowing results or duplicate/unknown IDs are rejected.
These are **diagnostic quantities**, not automatic acceptance or force
measurement: a heel/toe pivot must declare its actual phase-specific
fixed material patch; future real weighted geometry, true anatomical
toe, contact area and original real motion gates must still pass. This
prototype never changes root/foot positions, relaxes a motion threshold,
chooses a contact event or calculates a whole-body IK solution.

## Evidence

Exact candidate before this note `071facf8f81bf5e868e9cbbe6d75c00f6dbb60c3`;
source blob `2f5b0225ebe4b7487ce365a51e3df539e19df20b`, test blob
`0bfd83f35eba77b95e5400ff6ecb24ce47570f71`, exact connector readback.
Cloud read-only, `-B`, no cache: compiled exact source/tests in memory and
called **34/34 synthetic test cases/parameter instances**, 0 failures.
This was a direct harness using existing pytest assertions, not formal
pytest collection/CI. Existing production motion and LBS source blobs
`486238afd07a3807cb420040c82500217c7a44b7` and
`43e508675bd640c1645156ac80e3928d3a02ea44` were verified exact.

Synthetic tests cover unit and proper basis, rest cancellation under changing
global parents, declared nonidentity alignment, production semantic
signs and ROM roundtrip, disabled axes even within listed ROM, singular/
unrated toe/reversed knee, hierarchy, true parent accumulation and
preserved synthetic bind lengths, fixed patch drift using production
FK/LBS with invented points, negative floor clearance, centroid-only
false contact and nonfinite/invalid data.

Separately read only the existing official target pack's rig and three
small joint metadata chunks (actual bind positions, parents and bone
orientations, no body surface points):
- Actual 64-joint manifest/hierarchy consistent; all nine lower target
  structural anchors present. Actual nine `boneOrient` max
  orthonormal residual 1.89e-7; determinants 1.000000029–1.000000187.
  Actual left/right knee bone-axis third-column dot against normalized
  inbound segment is -0.999620 and +0.999620, respectively: a uniform
  assumed bone-axis sign would be wrong.
- Same explicit invented coordinate calibration with B^T chosen to map
  synthetic source rotation into target world axes: seven rated controls
  decoded using actual GNM ROM, max neutral-matrix error 1.87e-7 and
  transferred local matrix error 3.70e-7. Actual production 64-joint FK
  under these invented rotations preserved all bind-segment lengths to
  5.96e-8 m maximum absolute error. This constructed alignment is a
  numerical oracle, not a calibration against source movement.
- Invented 10-degree rotation about each actual knee's official bone
  axis with identity anatomical alignment was **rejected** on both sides
  as unrepresentable yaw by production SIGN; both actual toe ROM
  omissions remain explicitly unresolved. No actual skin/contact
  kinematics or measured gait used in this target check. Only scalar
  results are recorded; no raw asset or joint matrices are published.

Formal pytest, actual official CMU source, verified ASF FK/axis/semantic
calibration, actual target stance+ROM+continuity/stride and safe clothing
visual gates are separate remaining work. No measured gait or true contact
solution has passed. **Retarget remains HOLD.**
