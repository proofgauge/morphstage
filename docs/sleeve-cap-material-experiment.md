# Business sleeve-cap material experiment — diagnostic only

**NO-GO, not a production candidate.** This branch builds no new runtime garment
and does not alter the accepted source-only solver, source selection, body rig,
collision clearances, garment layer ordering, or Studio. It preserves a
reproducible actual-asset numerical experiment for a future independent
armhole/sleeve-cap implementation. Do not merge this branch on the basis of
the dimension measurements.

Baseline: `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f`. The earlier rejected
post-collision fit and exact posed-face contact observations are preserved in
the separate rejection history, head `a951c9b9699eea8c67bc41d1ba9146d8e9f8c385`.

## Reproduction (prepared official GNM runtime pack)

From the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B tools/diagnose_sleeve_cap_material.py
```

The script deliberately requests no new asset or output file. It uses the
existing verified real GNM diagnostic (37,105 vertices, 74,000 triangles,
64 joints; official weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`),
same `business_portrait.json`, idle and pray_orans at 0.36 s, zero wind/rain,
and the same fixed source topology. It creates experimental geometry only in
memory and compares both actual poses with their accepted old geometry.
The script is expected to exit nonzero for the current experiment. The
prototype calculations and measurements below were executed in a read-only lab
using exact prepared assets; the equivalent saved diagnostic imports were
syntax-compiled. The saved CLI has not separately run a complete CI suite.

## What the material chart establishes

The left upper sleeve has an extractable annular patch on the neutral
material/source topology. Selecting arm-family-dominant, non-hand faces with
neutral chain progress 0.08–0.44 yields 784 vertices, 1,485 triangles, no
non-manifold edges, a 45-vertex single-cycle proximal armhole boundary,
a 38-vertex single-cycle distal upper-arm boundary, and 701 interior vertices.
No vertex/source ID or face index is changed. The neutral chart uses
actual circumference along the boundary cycles and periodic harmonic
coordinates over the connected annulus, rather than a single shortest
measurement track. The interior periodic-coordinate minimum norm was 0.3731.

| Actual loop circumference (mm) | Neutral material | Idle pre-collision | Idle final | Orans pre-collision | Orans final |
|---|---:|---:|---:|---:|---:|
| Root armhole | 623.910 | 623.713 | 622.639 | 687.813 | 766.235 |
| Distal upper sleeve | 466.308 | 466.308 | 466.308 | 467.715 | 467.715 |

The root circumference increases 22.81% relative to neutral in the accepted
old orans result; distal circumference increases only 0.30%. Neutral shortest
material geodesic lengths between 38 matching proximal/distal boundary
samples span 135.10–215.54 mm. The maximum straight posed chord divided by
its corresponding neutral geodesic was 0.97115 idle and 0.95998 orans.
All sampled chords were shorter than their material geodesics. These
measurements demonstrate available longitudinal material length at these
sampled correspondences, not a complete fabric simulation or anatomical fit.

A neutral rigid arm-local cap, with a fixed seam weight field, stabilized
pre-collision dimensions (fixed source track 282.746 → 282.534 mm, root
191.338 × 181.199 → 190.160 × 181.650 mm). The old collision projection
still produced orans track 309.048 mm, root 218.458 × 196.966 mm.
A smoothed ellipse replacement made the idle root wider and the final
raised root 221.526 × 215.414 mm; rejected. Applying identical radial material
ease of 0, 4, and 8 mm across both poses without the old nearest-vertex push
still failed true body-distance and orientation diagnostics. At 8 mm,
orans had 1,107 worsened distance samples, 921 worsened oriented signed
samples, 246 newly confirmed inside samples, 51 new inversions and up to
37.903 mm source-coordinate clearance correction. Thus increasing width
or merely switching to a free rigid cap is not a sound fix.

## Connected cap with length-aware support — rejected experiment

The annulus is lofted between a rigid neutral material proximal loop and
the existing distal loop with explicit material residual transport, a
continuous four-ring torso seam band (208 vertices), and body-source/lower
shell projections using the original 8 mm and 14 mm thresholds. The nominal
support blend 0.69959 came from actual neutral root-loop shoulder/arm skin
weights. This is an engineering support parameter, not a clinical
scapulohumeral ratio. A bounded one-variable frame selection holds the
material centerline chord near the neutral centerline length; a small bowed
centerline stores remaining material length instead of shrinking the
longitudinal material coordinate. The rest geometry is the same for both
poses. The explicit armhole support/longitudinal annular chart is **separate
material geometry**, although still bound to the original skin source anchors
for these safety experiments.

The nominal 0.700 support gives neutral centerline 134.618 mm but orans chord
104.933 mm; bending alone to preserve arc requires a 38.998 mm bow and is
undesirable. The constrained support selection 0.78 idle / 0.99 orans gave
chords 133.307/133.566 mm and bows 8.446/7.568 mm. This is a static engineering
fit, not a motion or physiological claim.

| Measurement (mm) | Candidate idle | Candidate orans | Accepted old orans |
|---|---:|---:|---:|
| Fixed longitudinal track | 281.427 | 281.586 | 308.514 |
| Root width (arm-normal section) | 190.422 × 176.508 | 194.482 × 182.241 | 220.318 × 201.992 |
| Root seam perimeter after source projection | 623.910 | 652.724 | 766.235 |

Track variation 0.057%, but root width second-axis variation 3.25% and root
perimeter variation 4.62% miss the predeclared 3% dimension stability gate.
The existing source projection alone displaces a raised-cap/torso-band vertex
as much as 47.512 mm, despite the pre-projection constant seam circumference.
Source minimum 7.999988 mm (existing numerical margin); compared existing
shared-shell clearance had zero violations; other sleeve and cuff remain
unchanged within numerical precision.

**Actual connected skin-triangle safety fails**, even though the dimensions
look much better. Exact nearest actual skin triangle distance compared with
the accepted old mesh at every changed vertex, affected unique edge midpoint
and triangle center, plus oriented-face and reference-relative inversion
checks:

| Pose | Samples | Distance deficiency worsened | Signed deficiency worsened | Newly confirmed inside | New inversions | Shared-layer gap violations |
|---|---:|---:|---:|---:|---:|---:|
| idle | 5,924 | 581 | 602 | 60 | 2 | 0 |
| pray_orans | 5,924 | 1,278 | 951 | 190 | 46 | 0 |

Ambiguous face-side witnesses: 2,648/2,804; missing nearest triangle
witnesses: zero. Ambiguous signs do not prove global interior/exterior,
and these are sampled contact checks, not a guarantee of non-intersection
everywhere. Exact grid indexing includes each skin triangle in every
intersecting AABB cell; a nearest referenced vertex provides an upper bound
on true closest-triangle distance. No threshold is relaxed to accept this
result.

## Required next structural step

Treat armhole support, sleeve-cap material coordinates, and body skin anchors
as distinct. The measured neutral loop topology and available material
geodesics are a useful starting point. A real cap needs a sewn or virtual
seam and a connected collision-constrained surface with adequate ease.
Per-vertex mapped source-body clearance is still retained in this experiment;
the large 47.5 mm source correction demonstrates a serious conflict with
free material shape. A future independent sleeve mesh must establish
separate truthful body contact/provenance and preserve the physical 8 mm
body and 14 mm inner-shell requirements, real triangle coverage and old
source/hand exclusion tests—not silently remove them. The existing body LBS
and flex-only deltoid/trapezius bulge correctives are separate limitations.
No safe production change was established here.
