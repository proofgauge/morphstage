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
