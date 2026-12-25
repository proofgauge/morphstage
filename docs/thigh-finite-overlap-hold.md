# Finite medial-thigh overlap and necessary geometric separation: HOLD

Date: 2026-12-25. Independent source-only research parent
`c3d12f8de92cb774eef9e2ce419543910a01d3a3`. Same pinned official
registered GNM, same existing runtime top4/warp/correctives, same
17 cm quiet-stance material anchors, root hip-midpoint XYZ
(0, 0.8823470768407092, 0) m, foot orientations, unchanged width
(neutral envelope 0.20097350150346757 m), fixed-zero knee orientations.
The preceding actual pose is reproduced: both existing leg ROM
ratings, all 279 strict skin pairs, 38 actual cross-leg pairs.
No new motion, deformation, material data, geometry resizing or
solver change.

## Primary soft-tissue references and limits

Read 2026-12-25. No source image or raw medical data copied.

- Segain et al. (2024),
  [DOI 10.1016/j.jmbbm.2024.106584](https://doi.org/10.1016/j.jmbbm.2024.106584),
  [NLM](https://pubmed.ncbi.nlm.nih.gov/38810544/),
  [authors' institutional paper](https://sam.ensam.eu/bitstream/handle/10985/25442/IBHGC_JMBBM_2024_SEGAIN.pdf?isAllowed=n&sequence=2).
  Actual thigh ultrasound/force indentation of 7 volunteers reused
  from Fougeron et al. A bilayer model explains individual layer
  displacement more accurately than a homogenized single layer.
  Median±IQR reported model shear parameters: muscle 1675±1127 Pa,
  fat 537±1131 Pa, homogenized 198±322 Pa; modeling choice changes
  strain estimates. This is indentation of a defined anterior region,
  not free medial-thigh mutual contact. The authors' numerical
  quasi-incompressibility (Poisson 0.49) is a modeling assumption,
  not a measurement of this actor's invariant tissue volume.
  Their discussion notes need to model fascia-dependent relative
  motion, different muscle/fat anisotropy, complex interior shape
  and rate dependence. The article text and figure descriptions
  were consulted; direct PDF screenshot access was unavailable.
- Fougeron et al. (2020),
  [DOI 10.1115/1.4046444](https://doi.org/10.1115/1.4046444),
  [NLM](https://pubmed.ncbi.nlm.nih.gov/32086518/). Ultrasound +
  force indentation compared contracted and relaxed thigh conditions.
  Inverse fitted hyperelastic parameters depended on configuration.
  No medial contact tissue distribution, force or loading rate
  matching our actor is available.
- [Inverse finite element characterization of human thigh soft tissue
  in seated position, NLM 31420768](https://pubmed.ncbi.nlm.nih.gov/31420768/)
  (2019) compared model types and 20 subjects; results depended
  on three-dimensional geometry, location and sex. This is not a
  calibration for a standing thigh-thigh anatomical plane.
- [Strain-dependent shear properties of human adipose tissue in vivo,
  DOI 10.1016/j.jmbbm.2023.105924](https://doi.org/10.1016/j.jmbbm.2023.105924)
  (2023) MRE in 10 female participants at four gluteal compression
  levels found nonlinear strain-dependent fat stiffness, distinct
  from passive muscle. This cannot assign a medial thigh contact
  law to an unsegmented surface character. The preceding DTI/MRI
  adductor/hip primary anatomy studies remain applicable, but do
  not specify surface deformation for the present contact.

Skin, superficial adipose, fascias, passive/active muscle and
bone interactions would need separate anatomical geometry and
material or empirical pose-space constraints before treating a
surface deformation as physiological. The following result is a
**geometric measurement of an existing failed mesh**, not a physical
compression law or a medical finding. We do not pretend that
a chosen Poisson ratio or whole-thigh pressure would create a
validated volume-preserving local corrective.

## Geometry and reproducibility

Use the exact previous fixed stance and actual full skin. The
strict cross-leg triangle pair vertices bound the observed Y band
[715.1083946, 777.8022289] mm. Freeze triangle labels (left_leg and
right_leg from the existing dominant family classification) and
original indexed edges. Each Y plane cuts source triangles into
segments; join only on identical topology-edge IDs, never
by proximity or moving coordinates. Require one separately
closed, finite nondegenerate contour per leg; reject open,
nonmanifold, multiple, vertex-critical, and strict self-crossing
sections. No filling missing edges, convexifying a body section,
adding end caps as geometry, or treating pair counts alone as
penetration depth. The fixed cross-section contour is a geometric
enclosure proxy, not isolated physical tissue compartments.

For a valid pair of XZ polygons, use Z breakpoints from each
polygon's vertex heights and cross-polygon proper edge
intersections. Between consecutive breakpoints, X intersection
coordinates are affine and their ordering is fixed; integrate
the sum of common interior widths exactly in that Z slab by its
midpoint value. A strictly positive intersection area signifies
finite occupied overlap. Y integration uses predetermined
32/64/128/256 midpoint cells (a numerical convergence study,
not exact volumetric quadrature). Report the Z-span measure of
positive overlap and its numerical Y integral as the **YZ
projected area**, not a curved skin contact area or measured
pressure-bearing area. No true surface contact patch/traction or
contact area from medical measurements can be inferred.

At fixed Y and Z where both polygons intersect the X line,
forcing the two sides into anatomical left-right X ordering
requires the sum of their separating displacement to be at
least `max(0, R_maxX - L_minX)` at that line. This is a directional
geometric condition for that ordering, not the minimum norm of an
arbitrary 3D displacement field or a globally valid contact
constraint. Sampled maximum is a lower witness of the needed
maximum over the sampled domain. Also compute unsigned closest
3D triangle distance on the exact 33 cross-pair material vertices
and give its sign only when the opposite's corresponding Y
contour is separately closed; an interior sign is supported by
odd-even XZ parity. It is not a precise continuous signed distance
field over the whole thigh.

## Actual finite overlap and missing upper band

By design the original entire observed pair band remains
incomplete: open category topology at the upper part. At 256
levels 217 are valid, 39 invalid; 200 valid planes contain
positive overlap. The largest measured XZ section intersection
26.104027 mm²; sampled ordered X need 1.746580 mm. 32 / 64 / 128 /
256 full-band valid counts are 27 / 54 / 109 / 217; no full-band
volume or projected area integral is reported. No extrapolation
of the 9.455 mm upper band.

To obtain **partial-band** reproducible integration, use the
original category edge-incidence topology itself: the first
non-two-incident edge crossing the Y band is at 769.554734 mm
left and 768.347144 mm right (six relevant edges each). Before
the earlier boundary event, integrate the common interval
[715.1083946, 768.3471441] mm only, length 53.2387495 mm.
This is an observed source topology cut, not selected by the
overlap result. Every one of the prescribed refinement slices
passes closed-contour checks; we do not claim contour simplicity
between every critical Y event solely from sampling.

| Midpoint cells | Valid | Positive overlap | Partial volume (mm³) | YZ projection (mm²) | largest XZ intersection (mm²) | sampled X-order need (mm) |
|---|---:|---:|---:|---:|---:|---:|
| 32 | 32 | 29 | 648.732988 | 940.886042 | 26.102420 | 1.727355 |
| 64 | 64 | 59 | 648.653460 | 941.740523 | 26.091347 | 1.736153 |
| 128 | 128 | 118 | 648.650745 | 941.519388 | 26.102960 | 1.742691 |
| 256 | 256 | 235 | **648.649201** | **941.494967** | **26.104209** | **1.746571** |

The 128→256 partial numerical volume difference is 0.001543 mm³.
The projected area difference is 0.024421 mm². These observed
refinement differences are not mathematical error bounds.
The same 256-grid local individual enclosed volumes over the
partial band are L 1,437,635.394 mm³ / R 1,469,374.217 mm³.
These are geometric slice volumes through parts of the meshes,
not mass, whole thigh volume or compartment composition.

The measured X-order separation witness 1.74658 mm would require
a total of at least that much local outward X separation at the
relevant fixed line if Y/Z positions and ordering are retained.
A symmetric split at that line would be about 0.87329 mm each
(outward), but it is **not** a proposed deformation, and does not
prove individual displacement or pressure distribution.

| Exact crossing-pair vertices | Left | Right |
|---|---:|---:|
| Unique tested vertices | 18 | 15 |
| Sign unknown (open opposite contour) | 3 | 3 |
| Classified inside opposite contour | 4 | 3 |
| Most negative signed 3D closest, mm | **−1.656127** | **−1.746031** |
| Largest rated positive closest, mm | +7.854450 | +2.935922 |
| All unsigned min/max, mm | 0.083417 / 7.854450 | 0.079848 / 3.381484 |

These are finite triangle-union nearest distances, with sign
conditional on closed local sections, not an all-surface maximum
penetration depth.

### Independent finite overlap witness and necessary volume budget

For a point inside **both** separately closed contours, the
minimum Euclidean distance to either actual categorized triangle
surface or either Y bounding plane gives a conditional inscribed
ball. Subtract 1 nm from the radius as a conservative numerical
allowance. At the maximum sampled interior width on the full
observed band the radius is 0.870725 mm (nearest unsigned
distances 0.872554/0.870726 mm); ball volume 2.765234 mm³.
The boundary-free partial band permits a stronger geometric
witness: one X midpoint of intersection from each 64-grid
positive slice, 59 interior-ball candidates. Keep a deterministic
largest-radius-first, pairwise disjoint set of 38 balls, ensuring
centre distance exceeds summed radii plus 1 nm. Their radius
range 0.009869–0.861309 mm and total inscribed volume
**29.047958 mm³**. This is a conditional contained-volume lower
witness within the local closed surface/caps, independent of
the Y numerical quadrature, not a proof for the unavailable
upper-band topology or an unconditional certified whole-body
penetration result. We save no ball centres or geometric meshes.

For two volume-preserving local geometric regions L and R,
let their old overlap volume be V. Their old union has volume
|L|+|R|−V. If both volumes are exactly preserved and the final
regions are disjoint, their final union gains V. Thus at least V
of the combined occupied material must take up previously
unoccupied union space (within the local domain if the same caps
and local volumes are imposed, or elsewhere if material can
move through the bounds). The verified partial-band numerical
overlap (~648.649 mm³, or 0.648649 cm³) indicates that scale; the
conditional disjoint interior-ball subset gives a separate
strictly positive lower witness (~29.048 mm³).
This set relation is an **engineering condition if volume
preservation is stipulated**, not a claim of human fascia/muscle
constitutive incompressibility, an actor force calibration, or
a method to delete the overlapped surface skin. Exact true
compression, local volume change, load allocation, pressure,
stress and displacement direction remain unknown.

No legitimate calibrated volume-preserving response basis is
available for this actor from the source or the primary studies.
So do **not** hand-shrink, spread, inflate or smooth the surface
to fit these measurements. Nothing outside this failed stance or
inside it was deformed in this study. A future legitimate contact
model would need separate geometry/constraints, physical
observations, unchanged bone/foot anchors/root, positive local
volume/Jacobian and strain/contact/surface-quality verification,
finite foot support and no new whole-skin intersections; these are
requirements rather than an implemented candidate.

**HOLD**: worst remaining faults (1) confirmed finite intersection
and no calibrated soft contact law, (2) unknown upper categorical
volume and true loaded area, (3) no actor-specific tissue material,
fascia, or measured mass/force support; previous finite plantar
contact/natural standing and walking remain unproved. No new
candidate deformations or dynamic trials, no main changes,
no new packages/costs.

## Reproduce from licensed local data

```sh
PYTHONPATH=/path/to/pinned/gnm/source python -B tests/diagnose_thigh_finite_overlap.py \
  /path/to/verified/Walk_Random_Take_004.bvh /path/to/verified/gnm-pack \
  /path/to/pinned/gnm_body.npz
pytest -q tests/test_thigh_finite_overlap.py
```

Pinned official GNM revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, weight SHA256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Already-authorized HOLD004 is used for rest morphology only.
Current pack body.bin
18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228,
body.json
03b6fcee6592ab796d7af1a799b44a0a92828e7a682d05a638fd0006eba9fb13.
One BLAS/OMP thread, final source pack export 5.1805 s, model
load 2.1405 s, actual finite overlap diagnostic 40.3145 s.
Initial 21.36 s full-band scan documented the open category
boundary; the successful final scan preserves those conditions
and separately applies the original edge-incidence-derived cap
condition. Seven synthetic data-free tests passed: rectangular/
diamond analytic area, box closed topology and exact midpoint
volume, open boundary refusal, triangle interior/edge/vertex
nearest, topology-based prefix refusal, disjoint ball bound
against known box intersection. No raw source or derived surface
attached; repository code emits scalar diagnostics only.
