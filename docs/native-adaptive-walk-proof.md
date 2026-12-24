# Actual adaptive 10 cm sampled walking continuity audit (research only)

**Fixture.** Native short-textured style requested at 0.10 m, 120,000 real
fibres, 960,000 stored controls, all 4,720 eligible source faces represented.
Genuine calibrated `body.bin` SHA256
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
from official Body 4.0 weights (SHA256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`).
No upstream weights, geometry, textures or exports are included.

**Reproduction.** `tests/diagnose_adaptive_native_walk.py` (usage at the
top) isolates the previously published adaptive knot and exact contact
helpers without changing the existing renderer. The true-check implementation
is blob `1096f2ad0a93232b6743d1789690a52bd87a9007` (verified CPU optimization,
same gates); adaptive comb blob `0f5ccc9cb3df85bebc20e26a53e54881db260123`;
immutable full-pool sampling blob `1252b498e9137e3ad2f519e4aff73f4fd60bc5d6`.
This pass used the actual Blender 4.3.2 BVH and NumPy 2.2.4, in-order
`athletic_walk.json` / walk_cycle pose evaluation from t=0, retaining the
character's relative wind. Single-character evaluator in the concurrent
PR18 rebase has the same actual body/pose computations as PR18; its unrelated
multi-cast validation does not affect this fixture.

Time | Repaired / unresolved | Initial events (control, departure, first-ray, other-ray, radius sample) | Max change | Max root-to-canonical difference | Comb+proof process CPU
---|---|---|---|---|---
0.125 s | 59 / 0 | 0/7/11/47/58 | 7.023 mm | 0.201 µm | 176.66 s
0.250 s | 64 / 0 | 0/7/11/51/64 | 6.831 mm | 0.209 µm | 234.04 s
0.375 s | 66 / 0 | 1/7/11/54/66 | 6.799 mm | 0.206 µm | 225.25 s

Each new row independently checked **all 120,000** fibres. No remaining
control, root departure, first straight segment ray, other straight segment
ray or interior shaft-radius sample event; no unchanged local radius, arc,
new kink, displacement or unresolved-route failure. Through refinement,
roots and radii remained byte-for-byte identical. Corrected-to-original
arc ratio ranged from 0.99999774 to 1.00000212 over these evaluations.
Original full native control proxy and guide check were clear before the
strict check. This adds three actual 10 cm walking samples, not just the
previous standalone idle and walk t=0 evidence. The post-refinement
bundle is diagnostic; the main renderer does not yet run or consume it.

**Remaining hazards.** Blender 4.3.2 actual native Curves with eight stored
points gave 85 points through Geometry Nodes Curve to Points EVALUATED
in an independent synthetic probe; the evaluated path between two controls
can depart visibly from their chord. Thus even today's complete 120k
straight-link/radius-sample PASS does not certify the displayed smooth
centreline, continuous physical tube, every frame, hair-hair/garment
interaction, running/wind/facial hair, or an actual artist assessment.
Per-pose CPU values depend on simultaneous workload. No main/PR18,
workflow, package, assets or public user controls were changed.
