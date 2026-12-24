# Actor-matched eye pivot audit (diagnostic-only)

Based on `9ec47b334aaa10d474a8e17a986070f710164c3f`, the separate
fixed-pose upper-lid margin diagnostic. The only code change is an
optional `--matched-eye-bind` flag in the diagnostic shell. The flag
does not change normal default behavior, the runtime, the asset pack,
Studio, the official source, or main. No production adoption is made.

## Root cause: morph identity and procedural posture endpoint

The verified official BODY model's zero identity joint positions are
exactly the old local fixture pack's neutral bind positions. Fitting
the actual official paired cornea surfaces gives centre/pivot
distances .2824/.2822mm. The official neutral pivot is not a defect.

The old face-calibrated fixture uses fixed neutral joint positions
despite actor identity morphs. Actual cornea centre/pivot distances
for the athletic fixture are 126.077/126.102mm, and tall
207.974/208.006mm. A real +5 degree yaw/+3 degree flex on both eyes
moves the old-fixture corneal centres 5.050/5.035mm while the pivot
position stays unchanged. This creates an exposed globe before blink;
its attempted closed gaze had hundreds of visible cornea samples at
768 and tens of thousands at 3072. Reconstructing the arc in posed
coordinates alone failed: 536–603 visible 768 cornea samples across
the views at peak. These negative results remain in the parent
margin documentation.

With the same local official source and calibrated exporter
`morph_identity` endpoints, sum the actual runtime signed/one-sided
weights times `joint_positions_bind_pose(identity_endpoint)` minus
the neutral bind. This is the same identity-linear basis concept as
the separate, unadopted whole-skeleton experiment
`fd3324cd98b9078ffd7adaf19b2f8330a59366bd` / exporter
`4247348a6b75b20fe10e52db011480db7a439387`.
The old fixture's eye discrepancy then shrinks to ~6.58mm for either
actor. The residual is the existing procedural `posture_slouch=.04`
vertex endpoint: the exporter pitches neutral geometry above Y=1.05m
by .28 radians and exports that difference. Its identity coefficients
are zero, so identity-only joint data omit it.

This diagnostic applies the identical neutral pitch operation to
the **neutral joint endpoint**, subtracts the neutral positions,
then multiplies by the same actor slouch weight, not a separately
guessed pose or an angle-times-weight rotation. Together these
give centre/bind distances .28030/.28004mm athletic and
.28030/.28005mm tall, matching the original official ~.282mm offset.
Each source eye joint is a leaf and its 771 influenced vertices
are all inside the actual source eye/cornea masks; no nonocular
vertex is influenced. The diagnostic substitutes the two matched
eye joints only, validates exact nonocular posed coordinates
against the legacy path, and refuses use with existing optional
joint morphs to avoid double application. All other joint positions
and existing skin geometry are untouched. A full identity+slouch
joint basis is a separate whole-rig task, requiring gait, garment
and other shape proof.

## Actual fixed-gaze results

Same official source/weights/calibrated legacy pack, actual
eye-expression basis, pose solver/LBS, exact pair index, 17-key
continuation and multi-grid margin diagnostic. The gaze changes
are the existing bilateral eye degrees, not shader artifacts.

| actor | source symmetric blink | fixed yaw / flex | actual centre motion L / R mm | eye bind distance |
| --- | --- | --- | --- | --- |
| Athletic | 138, scale 1 | +5 / +3 degrees | .026805 / .026783 | .28030 / .28004 mm |
| Tall | 104, scale 1.25 | -5 / -3 degrees | .030541 / .030515 | .28030 / .28005 mm |

Both have exact nonocular posed-vertex differences zero against
the legacy fixed skeleton at the same pose. Joint centre positions
are invariant under their eye rotation. Actual gaze rotations were
verified to be the requested radians (+/- .08726646 yaw,
+/- .05235988 flex). The older athletic PBD shell needed up to
2.898mm peak local correction and left hundreds of visible
corneal samples; the new athletic shell needed .49751mm and
the tall opposite-gaze shell .10112mm. These are actual
sampled contact measurements, not a universal physiological claim.

For **both** fixed actor/gaze combinations:
- All 17 continuation keys passed the strict sampled skin-pair,
  edge/area, radial and non-eye gates.
- The ordinary, 2x and 4x depth cross-view peak counts were all zero
  even **before** the local upper margin patch. No extra margin
  vertex displacement was required. This supports correcting the
  cause rather than cosmetically covering the old protruding globe.
- The 61/61 rounded float32 samples passed strict pair and separate
  1e-15 determinant-sensitivity, shape, ocular radial, local normal
  and non-eye checks. Neither numeric rounding guard nor local
  margin correction was needed.
- Rounded peak at 768/1536/3072, three views and both eyes: 18/18
  zero visible actual cornea sample counts. Nine normalized phase
  1536 resolution aperture counts decrease monotonically in every
  view/side.
- Requested API phases 0, .61, .83, .99 and 1 all passed an
  independent float32 output coordinate check. Both margin export
  gates True/True.
- Athletic max rounded radial error 2.23018e-9m in dense samples,
  5.76322e-9m in arbitrary requests. Tall dense max 7.59044e-11m,
  sampled arbitrary requests zero. The previous 1e-7m tolerance
  is unchanged.

Motion maximum step/second difference in the normalized 61-point
samples: athletic .169537/.141806mm, tall .181177/.099115mm, same
before and after the optional margin stage since no margin was
applied. These are not a promise of natural temporal performance
in every gaze/body pose. The athletic acceleration proxy is larger
than the earlier default-pose result.

The measured actual paths were evaluated in memory from the
diagnostic source/local physics fixture after omitting redundant
legacy display/benchmark loops. The exact new source is preserved
here and was syntax-checked; formal CI, live production and an
independent actual rendered matched-gaze sequence are not claimed.

## Reproduce

Use the same parent margin command, append parameters:

```sh
--matched-eye-bind --actor athletic --candidate 138 --scale 1 \
  --gaze-yaw 5 --gaze-flex 3
```

or

```sh
--matched-eye-bind --actor tall --candidate 104 --scale 1.25 \
  --gaze-yaw -5 --gaze-flex -3
```

The ordinary `margin_preview_delta(phase)` is posed relative to
the **matched** `preview_base`. A legacy renderer's eye mesh at the
same gaze differs intentionally. For a diagnostic render, evaluate
the corresponding official matched eye pivot FK/LBS, verify exact
nonocular agreement and actual ocular coordinates, then apply the
eyelid delta to that matched pose. Do not apply a skin delta alone
to the legacy displaced eye or apply the matched geometry a second
time. Recheck actual final numeric mesh, render and visually inspect.

Do not treat this diagnostic as the production rig. All-other-joint
matching, the procedural slouch endpoint in full-body export,
whole-body skin and garment contacts, moving head/gaze, arbitrary
morph combinations, continuous-time collision, dynamic gaze
prediction, actual rendered matched-gaze quality and Python/Studio
parity require separate proof. The source weights are not attached
or distributed. The whole-skeleton candidate remains distinct.
