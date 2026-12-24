# Chiton material ring transport separate from actor bind (HOLD)

2026-12-25 JST. Research-only follow-up to the fixed identity material
candidate [7b40d5f0b5b825dc6eb4202c5a2f32db162b8b05](https://github.com/proofgauge/morphstage/commit/7b40d5f0b5b825dc6eb4202c5a2f32db162b8b05).
It does not integrate that rejected clothing branch or modify main,
the previous continuous sport hem, body, other garments, or wind.
The separate arm-bind/source-pattern investigation
[0c2f48a6](https://github.com/proofgauge/morphstage/commit/0c2f48a6)
also keeps material source selection distinct from the actor deformer;
there is no shared arm, shoulder or sport-pattern change here.

## Precisely one local transport candidate

Keep the verified fixed-identity lower material: same canonical
neutral shape, indices, weights and all previous user sizing controls.
The existing lower cloth's 40 x 13 annulus has five upper mixed
hip/spine material rings; the eight below are single-hip-supported.
Ordinary LBS blends actor rotations as a linear matrix, and can
compress a material ring before any cloth dynamics are solved.
We do not call that physical fabric stretch.

For each mixed row, the old LBS supplies its actual placed centroid.
Compute the weighted linear component A from the *same* existing
actor rotations and skin weights. Its nearest proper rotation is
`Q = U diag(1,1,det(U V^T)) V^T`, where U/S/V^T is the SVD of A.
Rotate original row-local material around its rest centroid by Q,
then translate to the exact old LBS centroid. If singular values
are already within 1e-7 of an orthogonal transform, keep the old
coordinates. The other eight rows are returned bit-exactly from
the existing skinning, without recomputation. The actual body,
actor bind, FK, wind force/sampling function and complete
original garment collision solver are unchanged. The candidate is
called only on the independent lower chart in this research
harness; no production skinning function is edited.

The rigid rotation within a row constrains its own ring distances
(up to storage roundoff); it is NOT a globally isometric mapping of
the vertical/diagonal edges between differently transported rows.
No fabric stiffness, shear law, temporal lag, or altered actor
bind calibration is inferred from this operation.

## Real 25-pose transport evidence

With the actual athletic .88 chiton and identity material reference,
the old largest circumferential single-edge error across upper mixed
rows is **0.217847 mm**; the candidate leaves at most **0.0000974 mm**
upper-row error. The greatest point transport difference is
0.444163 mm (frame19), centroid difference ≤0.00001352 mm,
and pure-hip lower input rows are exactly identical in all 25
evaluations. Frame0 is exact throughout. The maximum absolute log
strain over *all* presolve material edges is .027842262 old vs
.027863179 next (slightly worse under the previous 1e-5 no-worsened
strain criterion). So preserving each ring alone does not establish
the preservation of material as a sheet. The device only addresses a
sub-millimetre upper material transport error; it cannot be credited
with correcting the several-fold old physical stretching or the real
right-knee triangle crossings observed in earlier studies.

Independent numeric ring oracle (not an asset): two differing actor
rotations squeeze a synthetic mixed ring's old edge lengths by up to
10.257305 mm; the rigid-row test leaves only 0.00001335 mm circumferential
ring-edge error at float32 precision. Equal rotations retain exact
old coordinates. This verifies geometry math, not cloth contact.

## Actual finite contact/other-garment checks

Use the rejected fixed-material evaluator as a comparison, not as
an accepted production baseline. Actual old/new walker state and
pose, same body and all non-target layer sources. The same complete
original solver and strict pair identities, 8/6 mm distances and
strain checks are used at the sampled poses. The existing fixed
material branch's known contact/other-garment regressions are not
rescinded by relative no-change.

At frame0 the rigid-row transport is a no-op: full collision yields
the exact same 304 body deficit and 90 strict crossing pairs.
At frame2 the upper transfer change is just 0.097649 mm, but
the actual candidate has 212→210 total body-distance deficits
with 30 newly introduced pairs; strict crossing total 80→80
has 20 new and 20 removed identities. One new strict self-crossing
pair and a changed belt position remain. This is not a collision
gain; no original thresholds were adjusted. Even this small upper
geometry difference cannot be accepted on the current solver.

All four full contact snapshots are now complete:

| Frame | Body <8-mm original-fixed→trial | New pairs | Strict crossings original-fixed→trial | New pairs | Model result |
|---|---:|---:|---:|---:|---|
| 0 | 304→304 | 0 | 90→90 | 0 | exact no-op, no gain |
| 2 | 212→210 | 30 | 80→80 | 20 | new self crossing and belt change |
| 13 | 279→279 | 0 | 92→92 | 0 | no contact gain, belt changed |
| 20 | 337→337 | 0 | 85→85 | 0 | no contact gain, belt and strain regressed |

All four evaluated body arrays, bind/joints, corrected rest, wind
force/hair/beard and the neutral chiton reference remain exactly
unchanged. Three non-no-op samples nevertheless change the existing
belt’s final resolved position. At frame20 the global log-edge p95
increases by 0.000065106. A belt overwrite or a different allowed
strain would hide the result, and neither was performed.

**HOLD, no eligible physical collision gain in any sampled pose.**
Even the small upper-ring geometry improvement does not address the
actual hip-only leg/knee material transport; later contacts can be
sensitive even to a sub-millimetre upper difference. The previous
fixed identity lower reference remains an independent requirement,
not an accepted full garment. The more substantial next physical
problem is simultaneous finite-body/layer/self contact with fixed
material graph and stable waist attachment; no dynamics is implied
by substituting one skinning rotation.

The ordered transport evidence is separate from full collision:
all 25 prepose body/skin inputs and material row comparisons were
actually evaluated; this does not assert full finite contacts for
25 poses. The selected contact snapshots use unchanged full
garment resolution. Endpoint pair queries do not certify CCD
or all solid-containment cases.

```sh
python tools/probe_chiton_rigid_row_bind.py --mode oracle
python tools/probe_chiton_rigid_row_bind.py --mode transport --accelerated-nearest
python tools/probe_chiton_rigid_row_bind.py --mode contact --accelerated-nearest
```

The final saved numerical oracle was rerun independently and produced
identical statistics.

Kavan et al., [Geometric Skinning with Approximate Dual Quaternion
Blending](https://dcgi.fel.cvut.cz/home/zara/papers/KavanEtAll-TOG08.pdf#page=1)
(ACM TOG 2008; read 2026-12-25 JST), motivates distinguishing
rotation blending artifacts from physical deformation. This experiment
uses a per-ring polar rotation, not their dual-quaternion method or
cloth-contact certification. No third-party code was copied.

Existing authorized local GNM, CPU, existing optional diagnostic
nearest accelerator. No new package, asset export, TS/runtime
integration or render. The branch holds only this research helper,
records and notes. See [numeric evidence](qa/chiton-rigid-row-bind.json).
