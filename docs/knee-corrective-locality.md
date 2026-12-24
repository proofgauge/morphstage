# Localize the authored knee proxy, not official GNM deformation (HOLD)

This source-only research follows the exact independent 241-tick authored
one-step failure documented at
[5f67f007](https://github.com/proofgauge/morphstage/commit/5f67f0075e65f785b6d5990db23002967b534561).
It does not fix a BVH capture, change a pose/IK/route solver, suppress an
official correction, or accept natural whole-body locomotion.

## Provenance and direct source audit (2026-12-25 JST)

- Official model card [Google GNM v4](https://huggingface.co/google/gnm-v4).
  Local archive SHA256
  `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`,
  confirmed by actual hash; Apache-2.0 as existing project notices.
- Fixed source revision
  [69a73d4e70c0daacdb2af9e71cc8e52260868781](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781).
  Official [preview disclaimer](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/docs/body/index.html#L70-L80)
  explicitly says trained pose correctives are not included in this preview.
  Official [model computation](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_xnp.py#L930-L963)
  returns zero offsets when no pose regressor exists. Loaded archive:
  37,105 vertices, 64 control joints, 88 deformation joints with helpers,
  no pose_correctives_regressor, bone-aligned rotation frame.
- Original exporter
  [classifies quadriceps/calf channels with rounded segments](https://github.com/proofgauge/morphstage/blob/5f67f0075e65f785b6d5990db23002967b534561/tools/export_gnm.py#L327-L335);
  [flex_knee definition](https://github.com/proofgauge/morphstage/blob/5f67f0075e65f785b6d5990db23002967b534561/tools/export_gnm.py#L522-L537)
  is an **authored** normal-direction bulge (quadriceps 9 mm +
  gastrocnemius 6 mm). This is not a call to official trained pose correctives.
  The geometry segment with 0.12 m calf radius clamps its axial parameter at
  the ankle; its round end therefore reaches into the heel. The existing
  side and surface-normal classifications do not prevent that.
- Rebuilt all 10 prior correctives directly from exact official neutral/old
  runtime base/normal/anatomy. Every array agrees with old runtime bytes.
  The official full control skin weights, their old exporter top-four
  projection, and joint bind match the actual runtime bytes. No official
  deformation rig, official asset, other correctives, neutral body,
  anatomical display channels, morphs, UVs, weights, skeleton, materials,
  pose code, cloth code or route fields are edited.
- Official groups have no lower limb/foot/toe named semantic masks. Use the
  existing **ours** geometric foot mask (Y<.16 m, side by X), not claim
  it is an official segment label. Each side contains 1,431 vertices; the
  direct official neutral geometry of these rows is byte identical to the
  runtime. On both sides the four same-side control weight rows sum to
  exactly 1 at every mask vertex.

| Official collapsed control weight in that measured foot mask | Positive rows / 1431 | Mean |
|---|---:|---:|
| leg (thigh) | 0 | 0 |
| knee (shank) | 396 | 0.188684 |
| foot (ankle) | 975 | 0.502833 |
| toe_base | 560 | 0.308483 |

A separate direct evaluation used a 30° **ours** world-X rotation at one joint
at a time, converted using official bone-aligned API. Not clinical ROM.
All 8 cases have exactly zero official pose-corrective displacement.
On the actual mask, compare the direct official deformed foot with the
runtime's control top-four LBS using the official transforms:

| Isolated joint | L max coordinate difference | R max coordinate difference |
|---|---:|---:|
| leg | 59.60 nm | 59.60 nm |
| knee | 59.60 nm | 44.70 nm |
| foot | 1.6621 mm | 1.6720 mm |
| toe_base | 29.80 nm | 29.80 nm |

In the isolated knee cases, the official direct lowest vertex position is
within 23 nm of pure ankle transform: the runtime's old extra knee bulge
moving the fully ankle-weighted sole is not an official needed correction.
The isolated ankle discrepancy is real official 88-vs-64 skinning behavior
and remains an independent problem; this change does not delete, duplicate,
or attempt to counterfeit helper joints or their weights.

## Independent author-localization candidate

The only exporter change is an explicit scope on the **two authored**
flex_knee arrays, preserving their peak amplitude and original normal
directions. No new physics, pose input, or contact-specific fitting.
Take full official same-side leg+knee control weight sum through smoothstep,
multiply by a C1 distal taper of the knee-to-ankle relative axial projection.
Taper from 0.50 to 0.75 of shank length (ours conservative geometric region,
not an inferred human measurement). Then multiply the existing proxy by
that [0,1] support once at export. No world-Y mask, floor/jerk threshold,
or sample-specific correction is used for scope. Pure foot or toe weight
cannot receive this proxy, while the distal taper also protects mixed
ankle skin. Future trained official pose corrections are rejected by this
research-only transform rather than altered.

| Check | Left old → scoped | Right old → scoped |
|---|---:|---:|
| Knee proxy nonzero vertices | 1872 → 1266 | 1885 → 1260 |
| Nonzero within actual foot mask | 531 → 0 | 548 → 0 |
| Peak in actual foot mask | 4.1753 → 0 mm | 4.2558 → 0 mm |
| Whole proxy peak | 7.8843 → 7.8843 mm | 7.9605 → 7.9605 mm |
| Whole proxy sum norm | 4.65593 → 2.95500 m | 4.69382 → 2.94143 m |
| Changed rows (of 37105) | 949 | 966 |

Pure leg/knee and proximal existing rows remain untapered where support
equals one (full scope 1103 L / 1105 R); no opposite-side rows changed.
No other corrective changed any byte (all eight same). The lowered
overall norm is a disclosed shape change, not a demonstrated improvement
to anatomical beauty. The newly scoped foot values are exactly zero,
with other foot assets byte preserved. No runtime pack binary was written
or published; the candidate is precisely the two reconstructed old arrays
modified in memory and the corresponding source exporter hook.

## Same authored 241 ticks, actual GNM

[Unchanged benchmark and constraints](authored-one-step-diagnostic.md).
The identical 2 s / 120 Hz / 241 ticks, +0.25 m route root XZ, 0.95–1.75 s
left swing, original root Y, world anchors, orientations and leg solve.
Previous root/pose/ankle metric values all identical, not independently
retuned. Actual CPU test 36.52 s for candidate one-step (concurrent load).

| Check | Old | Scoped candidate |
|---|---:|---:|
| Both legs ROM/reach | 241/241 each | 241/241 each |
| Bone max residual | 1.67e−16 m | identical |
| L stance floor abs max | 0.3551 mm | 1.863 nm |
| R stance floor abs max | 0.3750 mm | 1.863 nm |
| L fixed patch anchor error max | 0.4186 mm | 30.40 nm |
| R fixed patch anchor error max | 0.4255 mm | 23.15 nm |
| L fixed patch slip max | 84.12 µm/s | 3.576 µm/s |
| R fixed patch slip max | 180.78 µm/s | 0 |
| L ankle jerk ratio to identical authored goal | 1.000000000015 | identical |
| R zero-goal ankle residual jerk | 1.733e−9 m/s³ | identical |
| Both feet nonpenetration / stance contact | fail | pass |

All old benchmark kinematic gates pass for this one authored step;
**the dynamic gait remains HOLD**. The root projection is outside
the right sole bounding box 96/96 single-support ticks (99.06 mm max),
not COM, COP, or force. Toe ROM absent and toe/foot flat neutral,
upper body neutral, knees comparatively deep. No continuous collision,
phase transitions to repeated gait, balance, real motion or visual
quality acceptance. Old authored route and earlier authentic source
HOLD investigations and failures are preserved.

## Reproduction and regression checks

Use the same old runtime pack, verified source weights, and locally installed
upstream source on PYTHONPATH:
```
python -B tests/diagnose_knee_corrective_scope.py OLD_RUNTIME GNM_BODY_NPZ --step --legacy-cloth
```
Prints only aggregate diagnostics, no raw data or generated runtime files.
No new dependency, network, or cost. Three new asset-independent tests pass,
and actual existing motion + plant tests are 15/15 passed with pytest -s.
Original source/old runtime reconstruction is separately checked above.

The existing unchanged full cloth-collision / garment-layer suite is currently executing on both baseline and scoped runtime in memory. Final regression outcome is pending; this research commit is **not an adoption decision**. The execution result will be attached separately.

Remaining faults, worst first: (1) no dynamic weight transfer / balance,
(2) actual official helper-rig ankle discrepancy and missing toe ROM,
(3) muscle appearance and cloth naturalness not visually validated.
No main or actor adoption; the change requires independent review,
whole existing CI and art comparison before production use.
