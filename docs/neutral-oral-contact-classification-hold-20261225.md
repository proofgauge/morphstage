# Neutral oral source: surface apposition is not a penetration certificate (HOLD)

2026-12-25, read-only diagnostic. Base main
`b33712c8facedd6fec6c865a086f899a95612d4a`. No changed
runtime, pose, mesh, material, expression, threshold, rendering, or asset.
No new candidate proposed. Only source and aggregate observations are
retained; original GNM and fixed actor geometry stay local.

## Anatomical and semantic boundaries

Primary anatomy/physiology read 2026-12-25:

- [Saxena et al. (2021), PMID 34188407](https://pubmed.ncbi.nlm.nih.gov/34188407/):
  10 male cadavers, histological sections through the right lip commissure;
  anterior cutaneous, transition vermilion and interior mucosal epithelia
  differ. This is tissue histology, not a bulk collision tolerance or a
  measurement of total lip thickness/contact depth in living neutral faces.
  No donor geometry, photograph, color or tissue thickness was transferred.
- [Yemm et al. (1978), PMID 280639](https://pubmed.ncbi.nlm.nih.gov/280639/):
  relaxed lip posture and face height were measured with EMG and standardized
  profile photography. Lip separation varied, partly with mandibular posture;
  active lip contact can change lower face height. A selected closed-mouth
  pose requires apposition, but not every resting human must have sealed lips.
- [Lip competence EMG comparison, PMID 31663426](https://pubmed.ncbi.nlm.nih.gov/31663426/):
  63 participants in competent, incompetent and forced-closure groups.
  Those are functionally different states, not one neutral geometric offset.
- [Schutte et al. (2023), closed maximum smile](https://pmc.ncbi.nlm.nih.gov/articles/PMC9911205/):
  clinical mouth-corner directions from the previous diagnostic still apply
  only as qualitative smile requirements, not strength or a rest-gap target.

Official source, GNM revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, inspected locally:

- [Body topology](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md)
  declares a single skin component, separate dental composites and tongue.
- [Sticky lips](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/prediction/fitter/losses/sticky_lips.py)
  explicitly requires **HEAD**, v3/v4, with a fixed 5-by-19 contour grid
  on each lip. It penalizes signed point-to-plane separation through a
  1.5 mm smooth ramp. The [ramp definition](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/prediction/fitter/math.py)
  clamps inputs below zero and beyond the upper range; negative distances
  have zero penalty, not a finite non-penetration proof. No BODY ID transfer,
  copied upstream loss implementation, or extrapolation of the gap parameter.
- [Face fitting loss](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/prediction/fitter/losses/face_losses.py)
  also applies separate dental composite hull constraints to lip/cheek
  queries, and [hull implementation](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/prediction/fitter/losses/convex_hull.py)
  has padding for skin thickness, not the actual finite face test. No
  official term was applied to BODY and no fitting objective was changed.

## Fixed source, reproducible finite diagnostic

Official weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Runtime body.bin SHA-256
`5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7`;
body.json `f17d2381248c8af9d62ee356dc7a9e476147c30fd9978987564a406a9c6ffc2b`.
Previously verified fixed athlete idle/neutral actual base float32
position bytes SHA-256
`23af18dfc4d1536fd2f43637fc98df574e78aebf4305c34652d208ac157345a0`;
37,105 vertices, 74,000 triangles, exact topology validated.
Raw/export literal lips, mouth socket, dental composites and tongue are
byte-identical. All reported raw/export finite pair identities identical.

Run `tools/diagnose_neutral_lip_surface.py --weights <authorized-NPZ>
--asset-dir <verified-export> --render-base <prior-fixed-actor-NPZ>
--pair-source <prior-check_world_gaze_fixture.py>
--oral-probe <prior-diagnose_legacy_smile.py>`.
The prior scripts are available on their source-only research branches:
[legacy smile](https://github.com/proofgauge/morphstage/tree/2a305fab3d78117654db235d7e3e1b5fe88360b4), and
[world gaze](https://github.com/proofgauge/morphstage/tree/1620f1207dda78076a6044bbce1b59531157de71).
Exact AST extraction of the original finite pair/segment predicates,
blob `96920ba888245ef27cb00f1a8ab5fa840de749b4` and
`c1e3941bc632f4545b1fef5c296e2fa396403e77`.
No adjacent faces counted. Strict/sensitivity determinant
1e-12/1e-15 in meters; same interior eps 1e-6. Coplanar tangency is not
classified as crossing. Additional finite segment endpoints reconstructed
from edges and opposing face planes. Synthetic known crossing and
coplanar/tangent controls, including an analytic sign-changing projected
gap, pass. No previous strict pair removed.

The literal lip regions are disjoint exterior skin patches; each has 145
vertices, 224 triangles, 64 boundary edges in one loop, Euler characteristic
1. Mouth_sock is non-exterior skin, 406 vertices/752 faces/58-edge loop,
Euler 1. Whole skin alone is a single topologically closed component,
31,750 verts/63,496 triangles/Euler 2; this does **not** imply a geometrically
embedded solid given self-intersections. Each dental composite has an open
50-edge loop, 1,440 vertices/2,828 faces; hard-teeth-only subsets each
934 vertices/1,640 faces, 16 separate open patches, 196 boundary edges.
All 196 hard-boundary vertices per jaw are also gum-flagged.
Tongue has an open 40-edge loop. No independent closed lip-tissue,
enamel solid, or inner tissue volume is identified by these flags.

## Lip-lip intersections: actual surface crossing, not normal tangency

Each raw/export/actor yielded 143 strict and 143 sensitivity pairs, 123
identities retained after actor evaluation, 20 changed in each direction.
All 143 pairs had a nonzero finite intersection segment; all 143
crossed both sides of each other's plane by >1 micrometer, and 135 raw /
140 actor exceeded 10 micrometers. These margins describe the supplied
mesh, not uncertainty in real anatomy. 141 of 143 pairs have an acute
plane crossing angle >15 degrees (diagnostic bin, not clinical criterion).

| Observation | Raw/export | Fixed actor |
|---|---:|---:|
| Intersection length sum across pairs, mm | 61.9291 | 63.3777 |
| Median segment, mm | 0.24728 | 0.24232 |
| Max segment, mm | 2.36290 | 2.46423 |
| Median acute plane angle, degrees | 65.5645 | 67.0711 |
| Median signed both-plane-side margin, mm | 0.20569 | 0.21175 |
| Both triangles incident to lip/socket bridge vertices | 28 | 30 |
| Both 1 edge hop from bridge (minimum face-vertex hop) | 109 | 107 |

The lip/socket bridge contains 29 vertices on each lip. All 143 pairs
also have an upper-bottom and lower-top normal eligible for the
predeclared vertical projection test (`n_upper.y <= -0.25`,
`n_lower.y >= +0.25`; source Y up). At shared x,z points **inside
both finite projected triangles**, the exact affine height difference
`y_upper - y_lower` has both signs in every one of these pairs. Thus
surface order reverses over a finite area, not only coincident rim
vertices. Minimum over polygons is -0.52516/-0.55476 mm and median
of pair minimums -0.24617/-0.28356 mm (raw/actor).
Negative-gap projected area sums 9.04412/9.71135 mm² over the pairs
(total overlap pair area 39.92726/43.51311 mm²).
These sums may count overlapping projected patches more than once;
they are neither physical apposition area nor tissue volume, and the
vertical gap is not a normal penetration depth. The orientation guard
and 1/10-micrometer sensitivity reports do not relax any strict gate.
The visual effect of a closed line does not establish a physical seal.

## Separate tooth and mucosal source intersections

Hard flags and gum flags overlap at 392 vertices (196 per jaw), but their
all-corners face sets are disjoint: hard 3,280 faces, gum 2,376 faces,
no unclassified/mixed faces in the dental composites. A face labelled
gum here is not a separate verified clinical layer, and a hard face is
a model flag, not a histologically traced enamel surface.

| Strict = sensitivity finite triangle pairs | Raw/export | Fixed actor |
|---|---:|---:|
| Literal lips vs hard | 0 | 0 |
| Broad upper/lower lip regions vs hard | 0 | 0 |
| Cheek regions vs hard | 0 | 0 |
| Hard upper/lower | 0 | 0 |
| Dental composite upper/lower | 0 | 0 |
| Mouth_sock vs hard | 75 | 100 |
| Mouth_sock vs gum-flagged faces | 492 | 461 |
| Tongue vs hard | 0 | 0 |
| Tongue vs gum-flagged faces | 110 | 110 |

All mouth_sock/hard pairs are transverse, >1 micrometer both-plane-sided
and >15° acute plane angle: raw median 48.83°, actor 45.26°. Total
finite segment lengths 37.873/45.676 mm. Not solely a shared dental
assembly seam: of 75/100 raw/actor pairs, 12/23 touch an entirely
non-boundary hard triangle (minimum vertex hop >0). 23/37 midpoints
are more than 1 mm from **any** finite hard boundary edge in that jaw
(max nearest-edge distance 2.748/2.776 mm). Diagnostic distance bin only,
not measured biological margin. Upper/lower raw pairs 28/47;
actor 45/55. Hard cavity intersections therefore cannot be excused as
lip closing or simply adjacent gum/teeth joining. The gum/skin and
gum/tongue pairs may involve composite assembly surfaces; no tissue
volume or biological tissue penetration is claimed for these open patches.

The previous .2 legacy smile produced 148 *new* hard upper/lower crossings
from zero with jaw fixed. This neutral observation is not evidence that
those new tooth-to-tooth crossings are acceptable.

## Decision

HOLD: a real closed mouth should allow surface apposition without
crossing, and the neutral model already has actual finite lip reversals
and a separate internal hard-surface problem. We cannot infer separate
tissue volumes, pressure or physiological competence from this mesh.
Future design needs an explicitly identified BODY lip/mucosal boundary
and independent hard-dental constraints, not widening tolerance or
blindly adopting a HEAD-only fitting objective. Do not turn off the
143-pair gate, remove teeth, create a fake slit, or perturb the scene
based on an arbitrary offset. Existing exact-nullspace negative result
remains in force. No geometry/render or new dependency. Final measured
diagnostic 11.37 s on CPU, synthetic geometric self-checks passed.
