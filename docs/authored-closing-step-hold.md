# One additional authored closing step, explicit clock — HOLD

Date: 2026-12-25. The prior
[dynamic-support/isolated terminal endpoint](dynamic-support-terminal-closing-hold.md)
found that the previous stopped body cannot attain both initial knee
angles by changing Y with its staggered fixed feet, because the two
allowable height intervals are separated by 62.672 mm. It measured the
alternative quiet stance after moving the trailing foot to the final
route station, but did not animate or accept the closing operation.

Primary stopping research supports studying this **separate final step**.
Ryckewaert et al. 2014 ([DOI 10.1016/j.neucli.2014.03.004](https://pubmed.ncbi.nlm.nih.gov/24930945/))
observed planned stopping in two steps with longitudinal braking and
lateral CoP transfer. Kwon et al. 2023
([DOI 10.3390/app13127323](https://www.mdpi.com/2076-3417/13/12/7323))
used a parallel-foot quiet endpoint after planned stopping. Their
illustrated phases and the actual video frames of gait from Lavikainen
et al. 2024 were visually inspected in the prior audit. Neither paper
sets our authored timing, route, body dimensions, support pressure or
joint limits. Sudden/staggered stops can differ; this is a deliberately
bounded planned-stop experiment, not a universal gait prescription.

## Fixed design (one candidate, no optimization after feedback)

- Preserve every sample of the old one-step from 0.0 through 2.0 s,
  241 samples at 120 Hz, same root XZ, Y, foot goals, site IDs and
  support clock. No source motion slots copied; fixed 004 supplies rest
  geometry only. The explicit authored path is +Z from 0 to 0.25 m.
- Add 241 samples from 2.0 through 4.0 s. The shared endpoint is one
  physical time, yielding 481 unique ticks. The original 0.25 s
  stationary period remains; root XZ stays exactly (0,0.25) for the
  entire new segment. Left sole at its old terminal station stays fixed.
- Right old fixed material point at (-0.160574861,0,-0.090472843) m
  moves to the previously specified closing site
  (-0.160574861,0,0.159527157) m. Exactly one authored closing swing:
  t=2.0 s onset, t=2.8 s landing; exact 0.8 s and 35 mm bump from
  old one-step. The exact seam remains declared double reference,
  ticks 241–335 left-only reference, 336–480 double reference. No
  contact or load inference from these authored labels. Final hold
  1.2 s (145 samples including landing). No teleport, retiming,
  anchor reset, ankle/toe roll, or pelvis lateral correction.
- Same official registered identity coefficient -0.025362037122249603,
  same neutral foot orientation, existing rated-ROM hinge + exact
  zero-twist candidate, same 1 mm soft-min scale and 1 mm
  reach reserve. New Y is exactly the prescribed lower soft-min of
  the two continuously determined upper reach ceilings. As monotone
  horizontal quintic plus vertical bump is C2, each positive upper
  reach square root and soft-min is C2. The lower reach bounds allow
  at least 0.495027086 m margin and the upper bound has at least 1 mm
  reserve. Unique non-antipodal hinge branch proof succeeds in both
  legs for the new segment. This addresses geometric continuity,
  **not** continuous semantic ROM, force, or nature of the motion.
- Previous root path is C1 with acceleration jumps at earlier hold/
  cruise boundaries; they remain. The new root and ankle analytical
  position and zero first/second jets agree exactly at onset t=2.0
  and zero first/second jets at landing; endpoint derivative samples
  are reported, not silently smoothed. C2 alone does not bound
  acceleration magnitude inside the segment.

## Actual whole GNM skin and numeric gates

Existing fixed GNM weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`,
exact main b337 exporter with knee corrective fix, default ocular
pack body.bin
`18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228`
with original license. Old and additional 241 each actual 37,105-vertex
weighted full-skin poses evaluated; no source asset or derived mesh
committed.

| Scope | Original authored step | Added closing step |
|---|---:|---:|
| Existing rated lower ROM / fixed0 grid coverage | 241/241 both | 241/241 both |
| All 64 joint-link length residual | 1.665e-16 m | 1.110e-16 m |
| Ankle reconstruction max residual | 2.502e-16 m | 2.238e-16 m |
| Whole skin minimum floor gap | +1.863 nm | +1.863 nm |
| Modeled midpoint height range | .818675–.882347 m | .818675–.882830 m |
| Final knee flex L/R | 44.824° / 4.115° | 5.553° / 6.567° |
| Root peak speed/acceleration/jerk | .26426 m/s / .57927 m/s² / 32.79 m/s³ | .30580 m/s / 14.00535 m/s² / 1049.23 m/s³ |

At the common tick all root position, 64 world joint positions and
rotations, corrective weights and **full skin bytes** exactly coincide.
Discrete root secant velocity before/after 0 / .441744 mm/s; centered
second differences immediately before/at/after 0 / .053009 / .307002 m/s²
despite equal analytical zero endpoint jets: these are measured
finite-difference approximations over neighboring samples, not claims
of discontinuous instantaneous acceleration. Both former and new
fixed point floors match old ~16 µm tolerance with +1.967 nm gaps.

| Combined fixed material interval | Ticks inclusive | Anchor error max | Horizontal slip max |
|---|---|---:|---:|
| L initial 0.0 | 0–113 | 24.594 nm | 3.576 µm/s |
| L terminal .25 | 210–480 | 28.514 nm | 3.576 µm/s |
| R initial 0.0 | 0–240 | 24.659 nm | 3.576 µm/s |
| R closed .25 | 336–480 | 57.344 nm | 0 |

The one closing-segment R initial tick alone cannot rate slip; the
combined original support interval resolves it. R moving ankle goal
peak .585793 m/s, 2.357282 m/s², 34.225491 m/s³; actual relative jerk
ratio 1.00000000001808 (old limit 1.15). Left static ankle numerical
jerk 1.37e-9 m/s³, old zero-reference bound passes. Actual sole corridor
max left .245860 m, right .247439 m versus .30 m old cap.
Other rated joints are exact neutral with old ROM; native toe-base
ROM remains unknown, with rotation neutral. No ratings weakened.

Combined 481-sample actual ankle jerk ratios remain
1.00000000000244 (L) and 1.00000000001808 (R), both below 1.15,
with no seam omission. Combined root and local angular peaks equal the
larger added-segment peaks above. All actual joint positions, world
rotations and corrective inputs identical on all 145 final hold
samples. First and last actual full-skin meshes byte identical. The
root second differences before/at/after closing landing are .069115 /
.012125 / 0 m/s², respectively, versus mathematically zero first and
second jets at landing. The final hold has no hidden motion.

## Major failures that remain

1. **Unacceptably sharp whole-body change in the closing interval.**
   The numerical fixed-point/ankle gates do not rate absolute body
   movement. Added midpoint Y peak acceleration 14.00535 m/s² and
   jerk 1049.23 m/s³, versus previous .57927 and 32.79.
   Added left knee angular velocity/acceleration/jerk peaks
   360.23°/s, 23351.92°/s², 2.25565e6°/s³; right
   332.22°/s, 18702.35°/s², 2.33635e6°/s³. These are discrete local
   rotation diagnostics, not invented clinical threshold values.
   The existing 1-mm soft-min switches between a rising right upper
   height cap and the fixed left cap. Analytically its second
   derivative contains a negative weighted slope-variance / scale
   term in addition to the weighted cap accelerations. A C2 proof
   does not eliminate such a sharp transition; the large peak is
   unacceptable evidence for motion quality, not concealed by
   reporting ankle jerk alone. No alternate height scale or curve
   tried here.
2. **No demonstrated load-bearing contact or dynamics.** Exact
   nonzero-area coplanar minimum faces = 0 on every old and new
   stance. Original ~16 µm geometric band downward projected
   area upper-sums remain only ~0.6555 mm² L / 0.6265 mm² R.
   Left-only closing support has 95/95 samples outside even the
   optimistic 4-mm geometric hull: area-weighted *surface* centre
   distance 153.726–155.003 mm; ML projected margin -149.711 to
   -149.586 mm. X-like surface proxy exterior 152.796–157.026 mm
   and ML margin -149.952 to -149.482 mm; AP within support-projection
   interval in this case. Inferred ideal-model U-like exterior
   153.398–637.280 mm, ML margin -151.989 to -143.839 mm.
   These are only surface centre, velocity-adjusted and ideal
   acceleration proxies using the earlier arbitrary model-chain
   length .800396 m, not true mass CoM/XCoM/COP, angular momentum
   or a verified loaded BoS. ML centre velocity remains -1.068
   to +.514 mm/s, confirming no lateral body transfer in the model
   proxy. The original dynamic-interpretation warning stands:
   neither static exterior nor this arbitrary surface proxy alone
   proves actual falling; loaded physical support remains unknown.
3. **Natural whole-body realism absent.** Upper body neutral; flat
   toes and feet, no measured heel-toe roll, lateral shift, actual
   muscular loads or garment movement. Quiet final knee geometry
   returns to initial values and remains shallow; the end pose is
   better, but the added movement is not accepted as natural.

**Decision:** retain the former + closing fixed-point scoped kinematic
diagnostic only; do not adopt. Finite contact, actual dynamics, full gait
and stopping naturalness HOLD. Old main untouched. No raw or derived
assets committed.

## Reproduce

Using existing fixed authorized weights, rest-only BVH and exact pack:

```sh
python -B -m pytest -q -p no:cacheprovider tests/test_closing_step.py
python -B tests/diagnose_closing_step.py /path/Walk_Random_Take_004.bvh /path/verified-pack /path/gnm_body.npz
```

Four data-free guards passed controlled in-process tests (old exact
clock, station invariance, cubic endpoint jets, reject nonmonotone
hinge). Formal CI not run. Source-only, one CPU thread, no new
dependency or spending. Final timings: initial full diagnostic 60.64 s; added combined/terminal checks re-run 40.50 s (same geometry outputs), export 13.14 s and model load 2.33 s on that rerun. Shared CPU load varied, no performance comparison claimed.
