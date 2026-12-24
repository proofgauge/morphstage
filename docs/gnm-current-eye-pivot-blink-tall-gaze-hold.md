# Same blink preview pipeline, tall profile and +5/+3 gaze (production HOLD)

Comparative fixture only, following exact athletic/neutral-gaze pass
[`71509212486e8319d1362899855afb8dcd622273`](https://github.com/proofgauge/morphstage/tree/71509212486e8319d1362899855afb8dcd622273).
No change to source shape, expression basis, coefficient amplitude,
runtime, timing, thresholds, iteration limits, or old solver.
Main runtime exact `6dbea3ac5936777a7155c223e513bf612f831d08`;
historical research `9ec47b334aaa10d474a8e17a986070f710164c3f`.
Identical actual eye-pivot pack SHA-256
`5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7`.
Official WINK138, amplitude 1, no more fitting, no new dependency.
Profile is the athletic preset with height/limb_length set to 1;
actual fixed gaze yaw +5°, flex +3° on both sides before actor-matched
FK/LBS (actual local radians .052359879 flex and .087266460 yaw).
The experiment is **not** an arbitrary gaze or actor test; both
profile and gaze differ from the previous fixture.

The small wrapper verifies previous adapter Git blob
`aa35e889cf85a4a3a00c770306fcd630a235c6da`, changes three exact
strings (printed fixture label, actor, gaze arguments), executes it in
memory and calls the same interface. The actual run used exactly this
transformed source; independent syntax and string-substitution check
confirmed byte equivalence. Original margin source blob
`9a89d505e667fead6461ddedaca7e507c2bc9dbe` was loaded from the
pinned research source; original .25mm margin seed cap and 128-residual
scope cap preserved. No changed thresholds, alternative sample, extra
gain, or adjustment beyond the historical algorithm.

Compare the previous linear failure in the *same* actual tall +5/+3
gaze fixture: official WINK138 raw line reached 366 new strict skin
pairs despite visible coverage, continuous edge min .077893, two
midpoint edge/area violations and actual new exterior relative cornea
deficits >.2mm 5/1 at midpoint. See the previous
[`795869b549dbb24d5a6425a7c0c1daa129701ac4`](https://github.com/proofgauge/morphstage/tree/795869b549dbb24d5a6425a7c0c1daa129701ac4)
audit. This does not allow direct amplitude substitution.

## Unchanged solver: observed intermediate results

All sparse curve/PBD keys passed existing edge .25–2 and area .15–3
checks; peak edge .295654–1.844623, area .194164–1.667620,
additional PBD correction .497453mm, non-target motion exactly zero.
Peak real iris/sclera and both corneas all three reference views at
768 exposed pixels zero. Reference outer eye contact includes initial
relative source embedding: on right one original sampled exterior
skin point about -.011618mm to cornea; final PBD exterior min clearance
+.165160mm right, +.004989mm left. This is an actual region-specific
test, not absolute all-surface physical contact. No new deep exterior
contact at sampled PBD keys.

Original full/dirty cache comparison, all 61 phases: coordinate
difference exactly zero, 336986/61148 cornea rays, edge .299999999998
to 1.84606269, area .1899999516 to 1.66761972, no shape, relative radial
or non-target failures. Max local correction from cache guess
.102932mm. Intermediate computational metrics are not interactive
runtime claims.

All 17 strict skin continuation keys passed strict pairs zero,
shape violations zero and relative radial deficit zero. Peak additional
strict correction .802645mm relative to cache geometry. The preceding
raw line's 366 intersections were removed by the unchanged pipeline,
not hidden by eye motion. Exact index contained 248446 candidate pairs.

At the original exterior margin step, **one** true cornea residual
sample at 3072 frontal left remained. The unchanged algorithm selected
one eligible upper exterior source edge; 21 local movable vertices;
max requested .02647079376mm. Its first preexisting gain=1 trial
passed all shape/contact/rounded/normal checks, no new strict or
sensitivity intersections, min changed face-normal dot .99967247. All
18 view/side/resolution sample counts zero afterwards; exact full
depth and acceleration sample identities agreed. No extra gain trials
or relaxation. Final rounded peak:
- strict/sensitivity pair counts 0/0,
- edge .29944731–1.85025004, area .18999314–1.66761972,
- relative radial deficit 0, outside source support 0,
- micro-margin max displacement .02647079mm, 21 vertices.

These are positive intermediate results only. The original final
rounded 61-phase and 9-phase visibility gates determine preview
permission; no production or art approval follows even from a pass.

## Final exact gate result: fixed tall gaze sampled preview PASS

61/61 normalized phase float32 geometry inspections passed the
original strict, determinant-sensitivity, edge/area, relative radial
and bit-exact non-target checks, no bad phase. Rounded max relative
radial deficit 1.12463343e-8 m (unchanged 1e-7 m tolerance), rounding
guard repair calls/vertices 0/0. Maximum adjacent sample movement
.169536mm and second difference .141889mm; normalized phase samples,
not independently validated human velocity or timing. After final
rounding, all 18 peak cornea coverage counts remained zero.

Nine-phase simultaneous measured true cornea visibility (1536
equivalent, order -15 L/R, front L/R, +15 L/R):

| Phase | -15 L/R | Front L/R | +15 L/R |
|---:|---:|---:|---:|
| 0 | 917/1025 | 1009/1019 | 1007/931 |
| .125 | 802/863 | 871/883 | 852/817 |
| .25 | 674/715 | 725/737 | 706/689 |
| .375 | 541/561 | 567/576 | 550/556 |
| .5 | 416/394 | 426/432 | 388/411 |
| .625 | 272/238 | 270/275 | 238/274 |
| .75 | 135/94 | 124/124 | 96/133 |
| .875 | 12/5 | 9/11 | 2/21 |
| 1 | 0/0 | 0/0 | 0/0 |

Every one of the six series strictly decreases. Exact historical
`MARGIN_EXPORT_GATE tall True True` and adapter
`CURRENT_PACK_MARGIN_GATE True True`. Independent requested actual
float32 samples were then each re-evaluated under their original
pointwise gate:

| Phase | Strict/sensitivity pairs | Edge min–max | Area min–max | Relative radial max m | Outside movement m |
|---:|---:|---:|---:|---:|---:|
| 0 | 0/0 | ≈1–1 | ≈1–1 | 0 | 0 |
| .25 | 0/0 | .602722–1.332243 | .438656–1.361480 | 0 | 0 |
| .5 | 0/0 | .301499–1.552491 | .205839–1.577228 | 0 | 0 |
| .75 | 0/0 | .299961–1.699859 | .189981–1.503994 | 0 | 0 |
| 1 | 0/0 | .299447–1.850250 | .189993–1.667620 | 0 | 0 |

Both fixtures now have a sampled geometry preview pass for WINK138
with the **same** unchanged algorithm, including one bounded automated
upper exterior micro-margin operation in the tall fixture only.
This establishes a second useful counterexample to claims that the
linear scalar endpoint is sufficient or that a single fixture proves
general quality. It does not prove all tall identities, all gaze, a
dynamic gaze during closure, temporal physiology, continuous swept
skin/cornea collision, correct contact at every possible surface
location, render art quality, hair collision or Studio parity.

## Reproduce

Using exact main and historical checkouts and the approved local
official asset files (same arguments as the athletic adapter):

```sh
PYTHONPATH=/approved/local/GNM OPENBLAS_NUM_THREADS=1 \
OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
python tools/diagnose_current_pivot_blink_margin_tall.py \
  --runtime /path/to/main-6dbea-checkout \
  --research /path/to/research-9ec47b3-checkout \
  --weights /approved/local/gnm_body.npz \
  --decoder /approved/local/GNM/gnm/shape/data/semantic_sampler/expression_decoder_model.npz \
  --asset-dir /approved/local/verified-eye-pivot-pack
```

This is the only accepted fixed tall test. The same returned local
preview API applies strictly to tall +5/+3, not the athletic fixture.
The existing main auto-saccade routine can overwrite explicitly supplied
eye axes; the diagnostic sets these two axes after pose evaluation and
checks the actual local rotations. Any real renderer must reproduce the
fixed actor, actual eye orientations, neutral pre-placement body and
transforms (e.g. disable auto-saccades and check explicit overrides).
Recheck rounded render coordinates; true geometry is not successfully
rendered merely because the diagnostic returned true. The child’s
read-only numerical run did not render this tall fixture. Never reuse
preview arrays for the other actor or gaze. No image or raw geometry
uploaded, no main/PR changes, no additional or paid dependency.

**Production HOLD.** Fixed-case numerical feasibility is supported
on two tested fixtures. Actual rendered visual quality, held-out
gaze/identity/expressions, source contact mechanics and dynamic
continuous geometry/runtime behavior remain independent gates. No
timing change to make incomplete geometry appear natural.
