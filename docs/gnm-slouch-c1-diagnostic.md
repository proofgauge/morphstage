# C1 slouch boundary experiment — rejected for general use

This is an independent, opt-in numerical diagnostic. It does not modify the
renderer, rig, morph assets, wardrobe, workflow, or production branch. The
preceding hard-endpoint joint experiment was itself **not adopted**, and this
additional smoother field also **fails strict anatomy and garment checks**.
Do not expose it as a finished control.

## Source and reconstruction

- Body 4.0 official model, pinned official GNM source
  `69a73d4e70c0daacdb2af9e71cc8e52260868781`, verified archive SHA-256
  `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
- Original joint-aware experiment `fd3324cd98b9078ffd7adaf19b2f8330a59366bd`,
  previous hard-joint diagnostic `6b25426cfdf8cafd35f0aa9f5c59837c5999b16d`.
  The real old pack with optional official identity joint endpoints but
  **zero** posture endpoint was used. It had no slouch endpoint marker.
- Existing mesh slouch endpoint reconstructed exactly from its actual
  float32 neutral `positions`: `hard(points)-points`, with the existing
  0.28 rad sagittal rotation above neutral Y=1.05m. Every component matched
  the actual exported mesh delta, not merely a synthetic fixture.
- Candidate changes **only** `posture_slouch` mesh/neutral joint deltas
  in memory: for 1.05<Y<1.35, multiply existing hard endpoint delta by
  `u*u*(3-2*u)`, `u=(Y-1.05)/0.30`. Outside the transition, copy
  the original endpoint delta directly, no approximate re-evaluation.
  The new joint endpoint uses the identical field on official neutral joints,
  then the usual linear endpoint coefficient, not an angle multiplied by it.
- Exact actual candidate delta SHA-256 (float32 C order): mesh
  `4a831e7a512a3b112e090c0f651c948c1dd9b9e97f72127a0ec2766e1cc486ec`;
  joints `8c9e25ef999f720b58face32ad83014eedd4fe62d38e027ca6fde05c3eff95ce`.
  Other morphs, neutral shape, weights, topology, correctives, upper
  endpoint and lower source geometry unmodified. Do not double apply
  with the earlier eye-only or full-joint endpoint prototype.

Regional slumped-spine curvature and individual variation are documented
by Nairn et al. (2013), [PubMed 23632369](https://pubmed.ncbi.nlm.nih.gov/23632369/)
and [in-vivo lumbar curvature](https://pmc.ncbi.nlm.nih.gov/articles/PMC3946102/).
These motivate smooth posture instead of a sharp plane cutoff; they do
**not** validate our 1.05/1.35m bands or 0.28rad angle for every person.

## Actual rest geometry: 21 combinations passed the *local* checks

Same actor no-slouch reference, actual source 10,674 skin triangles touching
transition. Seven profiles (neutral, default, short-heavy, tall-feminine,
broad-muscular, athletic, neutral belly=1), three nonzero slider values
.04/.5/1. All C1 combinations had zero edge ratio violations [.25,2],
area [.15,3] violations and old-vs-reference face normal reversals.
Lower belly/source positions at neutral Y<=1.05 and unrelated control
tables are exact; actual upper source endpoint is exact. Neutral full:
edge [0.07936,2.91522] 43 violations and area [0.07933,3.27591] eight
violations plus 147 normal reversals in old hard slouch, versus C1
edge [0.75822,1.15857], area [0.75783,1.16114], all zero. Broad muscular
full C1 worst edges [.55937,1.90586], areas [.40732,2.74628],
zero violations. The direct diagnostic source was rerun; all 21
`REST_GEOMETRY` records were text-exact to the exploratory run. The
previous neutral static strict check also estimated 126 old hard endpoint
intersections -> zero smooth in the checked band (not a posed proof).

## Actual pose contacts: FAIL

Original hard mesh + zero slouch joint endpoint compared to C1 mesh +
C1 joints; same authored pose, ROM, rotations and corrective weights,
fitted FK bone lengths verified against each candidate's own bind.
One time .36s in each checked clip. Exact strict both-direction
segment-to-triangle test, no shared vertices, coplanar/edge touches
excluded. Scope: 4 arm/torso and upper-arm/shoulder masks plus 2,499
original pivot-band faces and 10,674 complete transition-band faces
against all 63,496 source skin faces. The independent checker used here
matches the earlier validated AABB grid and strict crossing predicate
(AST identical for the three core functions).

Walk complete transition count (old -> C1; no new pairs within these rows):

| Profile | .04 | .5 | 1 |
|---|---:|---:|---:|
| neutral | 0 -> 0 | 45 -> 0 | 131 -> 0 |
| athletic | 0 -> 0 | 25 -> 0 | 112 -> 0 |
| tall feminine | 0 -> 0 | 55 -> 0 | 144 -> 0 |
| default | 0 -> 0 | 24 -> 0 | not sampled |

Raised arm `pray_orans`: short-heavy .04 0->0, .5 6->0 and 1.0
48->0, none introduced in the checked transition/arm scopes. But **broad
muscular fails** even at .04.

| Broad-muscular raised .36s | old | new | introduced | removed | introduced witness IDs |
|---|---:|---:|---:|---:|---|
| .04 | 3 | 5 | 2 | 0 | (11058,11280), (11280,42632) |
| .5 | 24 | 10 | 5 | 19 | (11060,11281), (11281,42808), (11282,42808) |
| 1 | 142 | 10 | 1 | 133 | (42806,43028) |

At .5, separate original pivot band 18->0; at 1, 132->0. Thus a narrow
pivot-only test would miss newly introduced crossings. The broad .04
exploratory print initially failed to JSON-serialize NumPy int32 face
IDs; rerun cast only IDs to Python integers, re-measured these values.
No geometric predicate or threshold changed. Additional long case
sweeps were stopped after the strict failures; no claim of every pose,
time, morph combination, complete skin surface or natural appearance.

## Actual feet and skeleton

Six profiles × four slouch values (0/.04/.5/1) × walk/run × 11 times,
528 evaluations in each A/B (1,056 total). Zero slouch exact, all
authored ROM exact. Max swing height difference 0mm, floor error
<=1.76e-6mm, candidate maximum sole anchor drift <=0.00132mm, maximum
root-travel difference <=0.05174mm. This is a nonregression of the
existing limited plant, **not** an acceptance of natural gait.
Despite these results, the world-height field bends neutral shoulder-to-
elbow lengths by as much as +7.11mm (+2.75%) at full slouch, showing
why "skin and matching joint endpoints" is not the same as a physically
articulated posture. Outer limb lengths must not grow with slouch.

## Actual sport clothing: FAIL

Wind strength .8, direction 40 degrees, gust .35, turbulence .25.
One sample at .36s. The legacy source/point clearance and layer checks
both pass all 8 old/new combinations (athletic walk 0/.04/.5/1,
athletic raised .04, tall-feminine raised .04, short-heavy walk .04/1),
same source topology and weights (top 4121 vertices, bottom 1773).
However the actual strict cloth/body face pair test is more sensitive.
Numbers below use exact unchanged pair IDs, old->new (introduced/removed).

| Profile clip slouch | top | bottom |
|---|---:|---:|
| athletic walk .04 | 62->62 (1/1) | 0->0 (0/0) |
| athletic walk .5 | 80->77 (27/30) | 0->0 (0/0) |
| athletic walk 1 | 121->86 (38/73) | 0->0 (0/0) |
| short-heavy walk .04 | 560->553 (51/58) | 293->293 (1/1) |
| short-heavy walk 1 | **591->801 (672/462)** | 293->299 (11/5) |
| tall-feminine raised .04 | 6->6 (0/0) | 28->28 (0/0) |

This comparison includes pre-existing garment defects; neither pack is
certified collision-free. A decreased total count cannot justify newly
introduced crossings; the short-heavy full case clearly worsens.
Do not weaken thresholds, hide crossings or claim cloth validity.

## Independent actual eye scope: passed this limited comparison

The separately exported verified calibrated face pack and its matching
exporter were used, not the old joint-aware face shape. All 20 actual
official joint identity endpoints were derived from that exporter,
neutral joint names and coordinates exact. Both matched hard and C1
joint/mesh versions then use their corresponding posture endpoints.

Actual 1,542 ocular vertices, 608 source socket vertices, source ocular
region min Y1.58975m and all head min Y1.36347m >1.35. At each of six
profiles × four slider values, hard/C1 open eye+socket rest bytes and
eye joint pivot bytes exact. At idle/walk/raised .36s with fixed gaze
+5deg yaw/+3deg flex (72 cases), all FK rotation arrays identical;
head-local eye/socket max difference **0.0001412175 mm** (float32
roundoff). Actual head translation can differ (~3.035mm full slouch),
so world-camera positions are not identical. Athlete cornea sphere/pivot
fit error .28030/.28004mm at .04, .26854/.26830mm at .5 and
.28240/.28216mm at 1. No new blink closure or moving-eye visual claim.

## Reproduce and follow up

On the diagnostic branch, using the original verified **unmarked**
joint-aware runtime fixture as `--asset-dir` (leave assets unmodified):

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B tools/diagnose_smooth_slouch.py --asset-dir /path/to/verified/gnm --mode rest
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B tools/diagnose_smooth_slouch.py --asset-dir /path/to/verified/gnm --mode pose --clip walk
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B tools/diagnose_smooth_slouch.py --asset-dir /path/to/verified/gnm --mode pose --clip pray_orans
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B tools/diagnose_smooth_slouch.py --asset-dir /path/to/verified/gnm --mode foot
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -B tools/diagnose_smooth_slouch.py --asset-dir /path/to/verified/gnm --mode strict-cloth
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=/path/to/verified/GNM python -B tools/diagnose_smooth_slouch_eye.py --joint-pack /path/to/verified/gnm --face-root /path/to/calibrated-face-checkout --weights /path/to/verified/gnm_body.npz
```

The read-only refactored rest and eye helpers were directly exercised
using the same verified old source and assets with their exact diagnostic
dependencies imported in memory; rest records matched, eye 72 cases
completed. Remaining checks above used equivalent in-memory exploratory
code; broader helper case sets are not all run. The eye test is not a
complete full-body/eye integration.

**Next direction, not yet implemented here:** represent slouch as an
articulated posture after identity morphing, not a vertical cutoff or
stretch field spanning distal limbs. Fixed pelvis/lower spine and
constrained actual bone-length sagittal chain, with head/eye/arm descendants
carried by parent local frames. Preserve identity and all ordinary
control semantics; use the same fitted bind and posture for body and
wardrobe. Test feasible upper target, no silent clipping, bone lengths,
ROM, actual body and garment strict pair sets, foot/world anchors, eye
shape, and matched body/cloth views. The new model may need different
upper target when the old authored placement is physically unreachable;
do not conceal that tradeoff by lowering quality gates.
