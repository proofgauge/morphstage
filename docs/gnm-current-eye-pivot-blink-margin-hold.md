# Current eye-pivot pack: exact prior blink margin re-evaluation

**Fixed-fixture numerical preview passed; production HOLD.** One actor,
athletic preset, actual fixed neutral ocular gaze (yaw 0/flex 0), idle t=0.
Only official WINK138 at amplitude 1; no more coefficient or solver tuning,
no animation timing change, no runtime/pack modifications. This is the
same fixed-pose local geometry pipeline as the earlier research, not a
general-purpose eyelid deformation, arbitrary gaze, or accepted natural
blink.

## Exact source and method

Base current runtime main `6dbea3ac5936777a7155c223e513bf612f831d08`.
Research source fixed
[`9ec47b334aaa10d474a8e17a986070f710164c3f`](https://github.com/proofgauge/morphstage/tree/9ec47b334aaa10d474a8e17a986070f710164c3f),
the exact historical margin-closure branch. The adapter checks Git blob
hashes for all four old diagnostic scripts, old `cornea_ray.py`, six
main runtime/fixture files and SHA-256 for all four actual numeric asset
files. It imports main runtime `gnm_io`, `motion`, `lbs`, `scene`,
`export_gnm`, and main face raster diagnostic before the historical
scripts execute. Body pack SHA-256
`5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7`,
20,186,304 bytes, with official actor-specific `eyeBindDeltas`.
Official local GNM Body 4.0 revision 69a73d4e70c0daacdb2af9e71cc8e52260868781
and previously verified decoder hash. No download or new package.

The only anatomical change relative to the old experiment is using
`actor_eye_asset` for both FK and inverse-bind skinning in the old shell
script, **before solve_pose**. All other bind rows are asserted exact.
The identical main preset is selected. The explicit diagnostic eye
rotations are both 0 after pose evaluation. The original actual eye
interior, cornea, and all geometry outside original ocular expression
source support remain identical. All other original assumptions, PBD
targets, thresholds, iteration limits, strict nonadjacent contact solver,
ray acceleration, margin seed eligibility, rounding guard and output
gate are untouched.

In particular, the stored local historical margin source was not the
latest committed file; the actual run used the pinned GitHub margin
file blob `9a89d505e667fead6461ddedaca7e507c2bc9dbe` in memory. Its
0.25mm micro-margin seed limit and 128 residual sample scope cap are
preserved. No loosening of its old checks or reuse of older generated
preview files. The adapter verifies that exact archived source before
execution. The historical research file is not copied or modified by
the adapter.

The preceding independent linear failure study on the **same** accepted
pack, athletic 0/0, measured raw semantic WINK138 peak 366 new strict
skin triangle crossings, edge ratio below .25, area ratio below .15 and
exact continuous scalar line minimum .077896 at phase .605349. It
closed visually in a geometric projection but was anatomically rejected.
Current work tests the older curved trajectory, contact and material
shape constraints as an alternative to that simple scalar line.

## Actual run result, Python 3.12.16, single BLAS thread

Five sparse curved/PBD keys (0/.25/.5/.75/1) passed all original edge
.25–2 and area .15–3 gates; .5 min edge .299329 and peak min edge .295650,
peak area min .194165, no non-target movement. Peak initial PBD
real iris, sclera, cornea coverage was zero at the 768 reference view,
but **this by itself was not accepted** because PBD alone is missing the
skin-vs-skin gate.

The original full vs dirty PCHIP comparison independently ran 61
normalized phases: full 365,730 cornea queries, dirty 61,259; coordinate
difference exactly zero; worst edge .29999979–1.84606269; worst area
.18999997–1.66762138; no radial, shape, or non-target failures. Max
local adjustment .075320mm relative to the cache guess. These are
intermediate solver metrics, not realtime performance claims.

The original strict skin self-contact continuation recomputed 17 keys
from 0 through 1. Every key reached zero strict pairs, zero shape
violations and zero relative cornea deficit. At peak the additional
contact adjustment relative to PCHIP was .7913478mm; the prior raw 366
pairs were absent after the strict continuation. No extra pass needed
for intermediate sampled interpolation check beyond the 17-key
continuation. Exact 248,403 candidate-pair envelope index retained.

The historical exterior-margin layer then inspected all three camera
angles (-15/0/+15 degrees), both real corneas, at 768/1536/3072
equivalent projections (18 combinations). **All 18 were already zero
before the micro-margin step**, unlike some older different gaze/pack
experiments. No micro-patch was applied: added movement 0mm, vertices 0.
Independent full-depth and cache sample identities agreed. Peak rounded
geometry had zero strict and determinant-sensitivity pairs; min edge
.29944731, max 1.85025396; min area .19450165, max 1.75286301;
relative cornea deficit max 9.0633e-10 m, outside support exactly 0.

The original final 61-phase rounded geometry gate passed, no bad
phases. No radial rounding-repair calls; worst relative deficit
1.3792271e-8 m, below unchanged 1e-7 m. Final accepted path max adjacent
sample displacement .169537mm and second difference .108061mm at the
61 equally spaced normalized phases. This is not physiological timing.
Post-rounding peak 18/18 exposure measurements remained zero.

Full original 9-phase 1536 visibility progression (yaw -15, L/R;
front L/R; yaw +15, L/R):

| Normalized phase | -15 L/R | Front L/R | +15 L/R |
|---:|---:|---:|---:|
| 0 | 973/1088 | 1069/1087 | 1063/994 |
| .125 | 851/923 | 920/933 | 910/861 |
| .25 | 715/756 | 760/777 | 745/730 |
| .375 | 572/586 | 600/616 | 577/588 |
| .5 | 431/421 | 440/454 | 415/446 |
| .625 | 282/259 | 277/294 | 252/295 |
| .75 | 136/105 | 115/121 | 95/142 |
| .875 | 13/5 | 12/13 | 3/16 |
| 1 | 0/0 | 0/0 | 0/0 |

All six series monotonically decrease. Both old and re-evaluated adapter
gates returned `True True`. Independent requested float32 samples:

| Phase | Strict/sensitivity pairs | Edge min–max | Area min–max | Relative radial max m | Outside movement m |
|---:|---:|---:|---:|---:|---:|
| 0 | 0/0 | ≈1–1 | ≈1–1 | 0 | 0 |
| .25 | 0/0 | .609196–1.220098 | .558027–1.262454 | 0 | 0 |
| .5 | 0/0 | .300091–1.428369 | .219247–1.345039 | 0 | 0 |
| .75 | 0/0 | .299993–1.699820 | .208925–1.503995 | 0 | 0 |
| 1 | 0/0 | .299447–1.850254 | .194502–1.752863 | 9.0633e-10 | 0 |

Actual non-target byte equality was explicitly checked at each requested
sample. The numerical sampled improvement relative to the unmodified
linear WINK failure is substantial, but **continuous swept** collision
between arbitrary phases is not proven, nor is exact continuous edge
extrema of this nonlinear solver. The sampled 61-phase path does not
establish that for all t. Requested phases are evaluated independently;
never interpolate the accepted preview in a different renderer without
checking its actual output coordinates. The historical solver's limited
radial contact scope and strict triangle criterion also do not cover
all possible physical contact (shared boundary/coplanar cases, tissue
thickness, pressure, etc.).

## Reproduction and fixed matched portrait entry point

Run in Python with the approved pinned official source and verified
local assets. Use the exact two historical/current checkouts; adapter
refuses mismatching blobs. It is read-only. The child environment used
in-memory verified margin source because the stored checkout was stale.

```sh
PYTHONPATH=/approved/local/GNM OPENBLAS_NUM_THREADS=1 \
OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
python tools/diagnose_current_pivot_blink_margin.py \
  --runtime /path/to/main-6dbea-checkout \
  --research /path/to/research-9ec47b3-checkout \
  --weights /approved/local/gnm_body.npz \
  --decoder /approved/local/GNM/gnm/shape/data/semantic_sampler/expression_decoder_model.npz \
  --asset-dir /approved/local/verified-eye-pivot-pack
```

A writable caller may use `runpy.run_path(..., run_name="adapter")`,
then call its `main(argv)`, which returns the underlying diagnostic
namespace only after its full execution. If `margin_dense_gate` is
true, the returned `preview_base`, `margin_preview_delta(phase)`
and `margin_check_render_coordinates` are valid for exactly this
athletic t0 idle neutral-gaze fixture. Evaluate phases 0, .5 and 1
independently with that gate; compare actual pre-placement body to
`preview_base` (or establish the one exact known placement transform),
then apply only the accepted supported skin delta. Fixed real lens,
lighting, exposure, same pose and actual cornea/iris material for all
three images. In the normal scene disable life saccade and blink at
t=0 and ensure true eye local 0/0; avoid silently using existing
auto-gaze. Reject any different pose, actor shape, eye bind, geometry,
or old blink corrective. Recheck actual rounded rendered coordinate
arrays and the unchanged non-target source; image inspection is an
additional gate. No previously generated old-pack NPZ may be reused.
No raw coordinates or derived data should be uploaded.

The read-only execution here does not itself write image files. Parent's
independent actual renderer may compare the three fixed samples under
the above contract. No claim of rendered or perceived natural appearance
is made until the actual images are observed, even if all numerical
preview gates pass.

## Remaining HOLD

The primary human evidence and causal linear failure are documented
in the immediately preceding source audit
[`795869b549dbb24d5a6425a7c0c1daa129701ac4`](https://github.com/proofgauge/morphstage/tree/795869b549dbb24d5a6425a7c0c1daa129701ac4).
Doane 1980, Stava 1994, Nakamura 2008 and other primary human studies
motivate upper downward dominance, coordinated bilateral timing
and asymmetric closing/reopening dynamics. The current *normalized
geometry passage* alone is not a timed natural blink. It says nothing
about other body/head expressions, spontaneous duration/velocity,
dynamic gaze, active jaw, diverse actor morphs, lip/cheek expressions,
continuous sweep, groom attachment or Studio/Python real runtime parity.
The old source contact solver is specialized, not adopted in runtime.
No main changes, no new pack, no paid compute, no nominal pass on the
user's broader artistic quality target.

**HOLD for production.** Positive fixed-pose numerical result is
evidence of feasibility, not a rollout or general acceptance.
