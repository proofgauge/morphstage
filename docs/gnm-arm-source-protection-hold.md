# Official raw arm source protection: separate shape-only research HOLD

No change to any runtime pose, bone binding, static sign/scale, workflow,
production pack or renderer. This study starts from the same verified
official Body 4.0 data and legacy runtime.

## Source contract

Official [Body 4.0 vertex groups and rig](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md),
consulted 25 December 2026 JST. Use the approved/pinned official source and
weights, not a replacement human or an externally copied mesh.

Protection alpha derives from the actual official **full** joint weights
of both arm/elbow/hand/finger families. Smoothstep between weight .20 and .85,
restricted to skin, excluding the official head. Exactly 9,856 touched
source vertices (9,378 full, 478 transition). Official hand and forearm
groups include 6,736 vertices; their complete raw official source geometry
is preserved; all have weight approximately one and no overlap with the
head/non-skin. Source topology and old neutral bones are unchanged.
Outside the mask, the neutral positions/normals, all 20 morph arrays and
all other data remain byte-identical. All 10 existing corrective fields and
anatomy, parts, skin weights and joint bind arrays remain unchanged
everywhere. Normals are recomputed only on the target region.

Two isolated views:
- A: protect raw identity endpoint geometry, leave existing slouch delta.
- B: additionally apply the existing .28 rad slouch endpoint as a rigid
  **whole-arm** transform inside the same arm protection mask, instead
  of cutting through a forearm by world Y. This is not a whole-body slouch
  change, and the rest of the body is untouched.

C: 9 cm geodesic Dirichlet transition inside the **same** support.
The target geometry is raw official; interpolate the old-minus-raw residual
with a fixed 320-iteration weighted harmonic operator (equivalent to a
raw-frame Poisson transition). Apply the same linear operator separately
to the neutral basis and every raw morph endpoint, not a profile-specific
shape edit. Exterior and official hand/forearm data remain exact.
All candidates are local research views, not new runtime asset releases.

## Direct real render entry, same source and same camera

Use the actual pinned official source and weights locally; never commit
or upload the binary mesh or model data.

```python
import sys
from pathlib import Path
sys.path[:0] = ["tools", "blender"]
from export_gnm import _load_gnm
from lib.gnm_io import load_gnm_asset
from lib import character
from diagnose_arm_source_protection import prepare_candidates

source = load_gnm_asset(Path("/private/verified-legacy-pack"))
model = _load_gnm(Path("/private/official-gnm-body.npz"))
view_a, view_b, weight = prepare_candidates(model, source)
from diagnose_arm_source_protection import prepare_poisson_candidate
view_c, mask, distance = prepare_poisson_candidate(model, source)
# Existing real renderer, SAME scene, same camera and lighting, same
# time and legacy pose, fresh resets for both. Only choose the asset view.
character._ASSET = source
# render legacy ...
character._ASSET = view_b  # or view_c (raw-frame 9 cm transition)
# render candidate ... (no runtime pose or bone change)
```

Recommended controlled comparison: athletic preset, sport top with short
sleeves, identical close framing of shoulder/axilla/elbow/fingers at
front and side (camera orbit 0° and 90°), same light; same legacy idle
or reach at .36 s. The full-body source may be inspected with clothes
kept opaque. Render both original and candidate; retain heavy and seam
failures and do not equate a more attractive image with adoption.

## Initial real strict inspection results

```sh
python tools/diagnose_arm_source_protection.py --weights /private/gnm_body.npz --full-skin
```

Whole-skin strict noncoplanar nonadjacent triangle crossings at bind (both
A and B had the same counts):

| Profile | legacy all / arm | candidate all / arm | new pairs |
| --- | --- | --- | --- |
| neutral | 234 / 0 | 234 / 0 | 0 |
| athletic | 741 / 509 | 232 / 0 | 0 |
| tall | 711 / 479 | 232 / 0 | 0 |
| heavy | 1369 / 1097 | 326 / 54 | 53 |

Athletic and tall arm crossings all removed, preexisting head/neck pairs
byte/geometry unchanged. Heavy residual: 40 left-arm/left-arm and
14 left-arm/left-shoulder by dominant source family. The direct official
raw heavy source, additive raw and additive rigid-slouch arm shapes
each have zero crossings in this source region, so the residual is not
an intrinsic official finger defect: the shoulder blend introduces it.
All fully protected source vertices were byte-identical to the raw
additive rigid-slouch geometry.

Important negative: first shoulder transition is not yet sufficiently
smooth; e.g. neutral transition max edge length ratio versus raw source
2.286 and dihedral deviation max 27.42° (old 8.29°). Heavy and tall
need independent seam improvement. More gradual spatial transitions
are separate diagnostic experiments.

Actual unchanged legacy motion, sport full-length sleeve, .36 s, shape B:

| Profile | walk arm-region crossings old→B | reach old→B |
| --- | --- | --- |
| neutral | 0→0 | 12→8 |
| athletic | 436→0 | 561→56 |
| tall | 429→0 | 558→37 |
| heavy | 1080→135 | 1187→173 |

The existing strict outside-body and layer assertions passed in all 16
sampled old/new evaluations without modification; measured top/bottom
source gaps did not violate the existing 8 mm body clearance. Sport top's
source count changed 7470→7468 due the neutral source surface change;
topology stability across time is a separate criterion. Garment sewability
or commercial realism is not established.

**HOLD.** Worst remaining faults: heavy shoulder intersection and seam
strain; residual arm intersections after posing due fixed/premapped joints;
unverified visual quality and temporal fabric/hand/other profiles.
Do not combine the bone-frame or static pose candidate into this
source-only comparison.

## Transition feasibility follow-up

The solid official hand/forearm mask lies at least 330 mm source-geodesic
distance from the shoulder boundary, allowing a transition entirely inside
the existing affected-arm support. Direct weight blends and geodesic alpha
2.5–6 cm alone did not make the shoulder smooth; in heavy they reduced the
54 remaining crossings to as few as 2 but local dihedral errors remained
large. A raw-relative 9 cm harmonic/Poisson residual instead removed **all
arm-region crossings** in the initial four-profile final-shape trial and
substantially reduced dihedral p95/max versus legacy:

| Profile | old shoulder band dihedral difference to raw p95/max | Poisson trial |
| --- | --- | --- |
| neutral | 3.29 / 8.29° | 3.40 / 16.60° |
| athletic | 16.04 / 83.93° | 7.04 / 83.49° |
| tall | 21.37 / 114.94° | 10.18 / 92.82° |
| heavy | 20.88 / 121.33° | 8.28 / 64.56° |

The endpoint-linear implementation C is retained on this branch for an
exact exported-view follow-up. The original final-shape experiment and
endpoints implementation are distinct; confirm the latter on real
profiles rather than carrying over the earlier pass. Even the trial's
neutral seam deviation was worse than old, so art/shape adoption remains
HOLD.

## Exact C endpoint follow-up

C applied the same fixed source operator to base + 20 endpoint fields, with 9,856 support / 8,820 exact raw core / 1,036 transition vertices. Real whole-skin results:

| profile | old | exact C | new pairs | arm-region remainder |
| --- | ---: | ---: | ---: | ---: |
| neutral | 234 | 234 | 0 | 0 |
| athletic | 741 | 232 | 0 | 0 |
| tall | 711 | 232 | 0 | 0 |
| heavy | 1369 | 272 | 0 | 0 |

The fully protected source core equals the same raw additive source arrays byte for byte, and all outside geometry matches the original. Exact C raw-reference shoulder band (9 cm) dihedral differences p95/max: neutral 3.11°/16.60° (old 2.87°/8.29°); athletic 6.31°/83.49° (old 15.80°/89.77°); tall 9.16°/92.82° (old 20.28°/114.94°); heavy 7.16°/64.57° (old 19.10°/121.33°). A small set of extreme edges remains, and neutral is not uniformly improved. Do not claim seam acceptance.

Legacy-motion sports full-sleeve real tests on all four profiles at walk/reach .36 s: all eight C outside-body/layer gates passed unchanged. Source gap min top/bottom >=8 mm. Arm region counts:

| profile | walk old→C | reach old→C |
| --- | --- | --- |
| neutral | 0→0 | 12→13 |
| athletic | 436→0 | 561→23 |
| tall | 429→0 | 558→17 |
| heavy | 1080→0 | 1187→45 |

In the separate business-suit athletic reach, the outside-body check passes, top minimum source gap improves 8.0→10.6393 mm, but the existing layer check **worsens belt/top 3337→3636**. This is another adoption blocker. Existing belt and body checks must never be loosened.

Input legacy pack body.bin SHA-256 `4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`. Same-layout candidate C body bytes hash in memory: `c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f`. Candidate positions f32 hash `4dff5e20fa64b3b267bb72e32de7f6bfb1f61a2a89b10093aa07b1e007f7b03e`. No binary payload is committed.

The candidate source geometry, bone bind, local pose and skinning are intentionally separate. On B, distal source-ring center residual versus matched official endpoint shifted athletic 43.69→1.76 mm and tall 77.08→1.76 mm. Testing official matched arm descendants independently improved the posed athletic/tall reach arm intersections to zero, but also displaced some **non-target posed geometry** by up to 6.7/11.2 mm relative to root. Including clavicles moved it up to 17.7/29.3 mm. Therefore no matched bones were applied to C or its comparative fixture. A coherent arm-source/rig boundary needs its own proof.

**HOLD remains:** neutral reach regression and belt/top worsening; no independent art or rendered seam verdict. For a bind-only matched-camera diagnostic with zero existing pose correctives, use the same author scene with all life flags false and a single zero-root/empty-joint standing pose key at time 0, neutral posture and no explicit character joint overrides. Keep hair/beard, outfit, camera, lighting and renderer identical; optionally hide hair equally in both close-ups to inspect arms.

### Neutral reach regression isolation

The extra crossing count is not just one new pair: at the 9 cm transition,
**6 newly crossed / 5 removed pairs**, all right upper arm. Tested band
widths 4/6 cm yield 5 total but still 4 newly crossed / 11 removed; 7.5 cm
14 total, 10.5/12 cm 13 total. New pair source centroids near x=-184 mm,
y=1291 mm, z=-40..-50 mm. Width alone is not a nonregression solution.

At exactly the same solved old reach pose, with actual geometry:

| sampled diagnostic corrective weighting | legacy arm pairs | C arm pairs |
| --- | ---: | ---: |
| no correctives | 0 | 0 |
| all existing correctives | 12 | 13 |
| right raise-arm field only | 10 | 4 |
| right elbow-flex field only | 0 | 0 |
| full except right raise-arm | 0 | 0 |
| full except right elbow-flex | 10 | 4 |

This isolates the preexisting procedural right deltoid/trapezius raise-arm
corrective's interaction with the restored source. The temporary diagnostic
subtractions are not a proposed runtime setting or acceptance shortcut.
No corrective is changed by C. A separately validated localized corrective
reconstruction is the next pose-side task, with all off-target bytes intact.


### Independent actual matched rendering (25 December 2026 JST)
Root regenerated the exact C source view from the pinned official Body 4.0 weights. For private Blender inspection only, the changed positions, normals and twenty arm-source morph arrays replaced their existing binary chunks locally; no raw or derived asset was committed. The resulting body.bin SHA-256 independently matched `c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f`. All exterior source bytes, parts, original pose corrective arrays and bind rig were preserved. The old and C actual evaluated athletic neutral rest position hashes matched the independent measurements. All posed joints and 27,249 unchanged body rows were byte-identical.

Actual four CPU 1200×900, 24 sample Blender pictures used identical explicit static pose, skin color, hidden diagnostic hair, old sports short-sleeve style, camera scale, light and seed (front and side). Root directly inspected all pictures: the legacy fingers curl and collapse together even in this neutral source pose, while C preserves much more separated, extended hand geometry and smoother forearm silhouette. This is a visible source-shape correction rather than an animation or bone-angle change. Total actual four-view renderer elapsed 5m20.898s (concurrent CPU, three render threads). A preceding narrow framing attempt was stopped because it cropped hands and showed distracting legacy hair; it was not used as an acceptance comparison.

Worst remaining visual/technical faults: (1) shoulder transition and actual reaching motion still cause residual or new crossings in some cases; (2) static neutral hands/arms do not establish natural motion, grip, wrist anatomy, or sleeve invariance across poses; (3) other retained old clothing/skin/face defects remain visible; this study intentionally did not mix the separate smooth-hem or eye/skin candidates. No independent human art pass or production adoption. HOLD unchanged. Comparison images are private; no source/model/picture is committed.
