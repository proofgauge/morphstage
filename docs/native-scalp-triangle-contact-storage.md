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

## Actual revalidation after source-face coverage correction

The exact coverage-binding code from PR18 head
`8b9665bb9048110a0afcc1074036ae58e128b8f6` (hair_strands.py blob
`1252b498e9137e3ad2f519e4aff73f4fd60bc5d6`) was injected into the same
verified pack and tested with this exact storage-precision contact helper.
The source before and after the binding preparation function matches the
previous tested implementation byte for byte. Independently measured:
4720/4720 original scalp faces represented; only ID 47735 changes root
face (1876 → 895). Random barycentric attributes, radius and hash ID order
unchanged. At t=0, all 119,999 other strands' eight control positions,
all radii, and all guide paths are byte-identical to the old sampling.

The new binding was nevertheless re-evaluated through the full original
comb gate and all 120,000-strand triangle/straight segment/local-radius
sample contact gate at each of the four poses, not accepted by inference.
All four passed. Actual changed strand counts, remaining counts, arc ratios,
maximum offset, minimum local gap and barycentric root errors exactly
matched the previous table. Actual triangle-stage timings under different
concurrent load: 127.43, 93.13, 317.17, 298.29 seconds. The new pool evidence
is limited to this genuine pack, .035m, athletic walk and these four real
poses. The coverage correction itself is managed in PR18, not copied into
this branch.

## Full .10m storage-precision experiment — still HOLD

The prior sampling and same real calibrated pack, idle t=0, full 120,000
strands with .10m nominal hair; old comb gate passed (50,202 near guides
with zero inside; 831,850 near controls, zero inside/radius failures;
guide arc .9999971–1.0000017). The initial 547 bad strands had 2 control,
457 departure, 490 root ray, 55 other ray and 303 radius sample failures.
544 repaired. Three unresolved routes remain: root departure 3, root ray
3 and radius sample 2. No added post-float32 residual beyond the raw
counts of those three unresolved routes, no old changed-control proxy,
new kink or arc violations. Root/radius arrays exact, max actual
displacement 7.980mm, corrected arc ratios .9999969–1.0000028.
Actual experimental triangle stage 544.85 seconds. This remains a
nonaccepted long-hair result rather than an invitation to relax gates.

The three unresolved strands all failed in the first fixed-length link:

- checked row 14092, source face [22372,22297,22294], first segment 16.536mm.
- checked row 44884, source face [29011,29009,29008], first segment 11.485mm.
- checked row 110986, source face [28939,29011,29012], first segment 11.323mm.

The long first chords can shortcut the detailed underlying comb path;
future root-near nonuniform arc sampling may avoid such a crossing, but
must preserve strand/roots/nominal style and actual arc length, physical
taper and strict contact gates. This is a design hypothesis, not yet a
demonstrated solution. Long hair appearance, gravity/contact dynamics and
full continuous finite-radius collision remain distinct unresolved work.
