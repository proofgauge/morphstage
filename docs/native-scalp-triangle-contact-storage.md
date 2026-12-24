# Native scalp contact at actual storage precision (experimental)

This branch preserves the rejected V2 experiment and changes only its
candidate path acceptance to check positions round-tripped through the
actual native float32 storage. Each actual candidate direction is recomputed
from those quantized endpoints. Segment lengths remain constrained to the
original lengths (with only float32 rounding), roots stay exact, and the
same 8 mm displacement limit, old proxy, new sharp-turn and final full
point/ray/local radius sample checks remain. No production renderer integration.

The previous V2 short result at t=.25 had one residual actual root-ray hit
after final float32 storage, despite selecting a valid temporary double
path. The new synthetic regression asserts actual representable endpoints
for every candidate segment ray call: it fails V2 and passes this change
in local Blender 4.3.2, alongside the two earlier regressions.

## Actual short-hair all-count proof (specific sampling)

The same official head-restored + five-face-PCA GNM pack with body.bin
SHA-256 `4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
same original area-stratified scalp binding, athletic walk pose sequence,
120,000 actual native strands at nominal .035 m. All four timestamps gave
the original all-control proxy gate PASS: 51,691 near guides and zero
guide-inside; 839,899 near child controls and zero inside/radius failures;
guide arc .999994–1.000007. The same experimental exact-triangle/straight
segment and three-radius-sample checks then passed all actual 120,000
strands at each timestamp.

| time s | changed | remaining / failed routes / old proxy / arc / kink | root error m | maximum offset mm | arc ratio min–max | triangle stage s |
|---:|---:|---|---:|---:|---|---:|
| 0 | 69 | all 0 | 2.33e-10 | 1.540 | .9999967–1.0000036 | 214.86 |
| .125 | 68 | all 0 | 1.16e-10 | 1.693 | .9999962–1.0000033 | 147.05 |
| .25 | 68 | all 0 | 1.16e-10 | 1.535 | .9999957–1.0000030 | 102.45 |
| .375 | 68 | all 0 | 1.16e-10 | 1.575 | .9999965–1.0000027 | 224.65 |

Every timestamp has byte-identical original roots and point radii, fixed
120,000 strand count, no new sharp kink, no remaining ray or local radius
sample fail, and original guide gate intact. These are actual posed
geometry experiments, not a whole physical collision guarantee. Different
concurrent CPU load makes timings unsuitable for a speed comparison.

This evidence is specific to the tested scalp binding. A new source pack,
different root pool coverage assignment, morph, pose, density or length
requires revalidation; the experimental result cannot be inherited.
The previous full .10m V2 experiment remains HOLD, and the storage-precision
variant requires a separate complete long-hair trial. Even with all local
samples passing, continuous finite-radius smoothed spline, hair-hair,
body/cloth collision, dynamics and visual/artistic acceptance remain
unproven. No renderer, workflow, asset, dependency or public release is
changed by this experiment.
