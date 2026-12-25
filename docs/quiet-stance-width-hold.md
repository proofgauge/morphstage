# Quiet standing heel-width proxy: HOLD (one static pose)

Date: 2026-12-25. Source-only independent research over the registered
GNM width study `2b431a8bab936306e3f8593485d30be64a34f52d`. Do not merge.
The preceding 481-sample narrow-walking trial had 132 strict cross-leg
skin pairs at its initial/final stance. A standing width and a
walking step width are different observables; neither is a universal
preferred width for a particular person.

## Predeclared choice and references

- McIlroy & Maki (1997), *Clinical Biomechanics* 12:66–70,
  [DOI 10.1016/S0268-0033(96)00040-X](https://doi.org/10.1016/S0268-0033(96)00040-X),
  [author abstract at NLM](https://pubmed.ncbi.nlm.nih.gov/11415674/),
  [publisher abstract](https://www.sciencedirect.com/science/article/pii/S026800339600040X).
  Read 2026-12-25. Foot tracings from 262 adults aged 19–97 had
  substantial individual variability, with group means of 0.17 m
  between heel centres and 14 degrees between the foot long axes.
  This is a quiet-stance preference study, not a clinical ROM bound,
  a universal width, or a walking trajectory. The present actor's
  subject-specific preferred width and force distribution are unknown.
- Donelan, Kram & Kuo (2001),
  [DOI 10.1098/rspb.2001.1761](https://doi.org/10.1098/rspb.2001.1761),
  [authors' article](https://stripe.colorado.edu/~kram/DKKwidthPRSL2001.pdf);
  Wu et al. (2019),
  [DOI 10.1038/s41598-019-54271-2](https://doi.org/10.1038/s41598-019-54271-2).
  Previously read 2026-12-25; see the normalized walking-width report.
  Their moving widths, measured under defined gait protocols, do not
  prescribe a static heel-centre spacing. Do not equate the preceding
  normalized 113.369 mm neutral *mid-envelope* walking-width candidate
  with the present 170 mm *posterior proxy* target.
- Official GNM Body4.0 pinned revision
  `69a73d4e70c0daacdb2af9e71cc8e52260868781`, weight SHA256
  `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
  The existing licensed, fixed local HOLD004 is read for rest skeletal
  proportions only; no source movement, raw asset, derived mesh, or
  image is included. The shape registration coefficient remains
  -0.025362037122249603. Existing accepted local knee-proxy correction
  and all other shape/deformation conventions are unmodified.

**One candidate fixed before posing:** apply 0.170 m only to the
X midpoint difference of the posterior material bins of the fixed
neutral foot geometry. This is an authored stand-in for the study's
heel-centre measurement, not a heel anatomical landmark or pressure
centre. No new yaw is introduced: retain the actual source foot axes
and world orientation (measured 14.6642455 degrees apart), regardless
of how close this is to the group-average 14 degrees. Keep the original
model hip midpoint XYZ=(0, 0.8823470768407092, 0) m, Y/Z foot
material goal coordinates, native registered identity, actual foot material
indices, fixed-zero IK, bones and all old thresholds. Move the two
fixed support X anchors equally/oppositely by 86.0620821 mm toward
the centre. Do not change time, root, sole, hip or foot size to fit
this candidate. Only the initial stationary pose is tested, not a
new transition or a different walking width. These are authored stance
coordinates (ours), never an observation of a specific person.

## Geometric eligibility versus actual skin

The native hip joint X-width is 188.051790 mm and height above
neutral sole is 872.068514 mm; these are model-joint coordinates,
not clinical measurements of bony external landmarks. Skin height
is 1707.4618 mm neutral. Foot source transverse widths L/R are
92.68345 / 94.14172 mm, longitudinal lengths 252.48409 / 251.95850 mm.
Their fixed neutral world X projected widths are 103.30163 / 103.15773 mm.
Without scaling this person or altering foot orientation, old neutral
geometric mid-envelope width is 373.097666 mm, posterior-bin proxy
342.124164 mm, ankle separation 339.626685 mm and lowest-material
station spacing 320.527911 mm. These four metrics are not interchangeable.

The chosen posterior spacing gives a neutral geometric mid-envelope
width 200.973502 mm (0.230456 of native hip height; 0.117703 of
neutral skin height). The unchanged hinge geometry admits a common
width interval [41.838454, 401.455639] mm at the exact root pose.
This is **necessary reach only**, not a certified collision-free interval.
The prior moving lateral interval, old 481-sample walking failure, and
other possible widths do not enter the trial. No alternative width was
searched or posed.

Actual weighted static mesh (same registered official 37,105 vertices,
same rigid foot joint orientation, same lower-body IK and source foot
shape). These measured surface widths change slightly due to skin weighting,
not resized geometry.

| Quantity | Prior original stance | Single quiet-width candidate |
|---|---:|---:|
| actual posterior-bin X spacing, mm | 342.042841 | 171.985691 |
| actual foot X midpoint spacing, mm | 373.016343 | 202.959193 |
| actual ankle X spacing, mm | 339.626685 | 167.502521 |
| actual foot X-envelope gap, mm | 269.705355 | 101.715203 |
| actual left/right leg-category X gap, mm | +7.257090 | **-1.827153** |
| actual leg category L/R projected widths, mm | 233.8213 / 235.2490 | 186.2229 / 188.2423 |
| actual skin overall X width (A-pose), mm | 1159.6718 | 1159.5771 |
| actual skin height, mm | 1705.5014 | 1705.5014 |
| knee flexion L/R, degrees | 5.55309 / 6.56738 | **11.35087 / 11.94284** |
| shank incline from vertical L/R, degrees | 10.34356 / 10.80110 | 11.84226 / 12.15625 |
| thigh incline from vertical L/R, degrees | 5.75385 / 5.62690 | 1.28609 / 1.52774 |
| fixed-zero leg ROM | both rated | both rated |
| 64-joint all parent-bone max error, m | 1.11e-16 | 1.11e-16 |
| actual model hip midpoint error, m | 0 | 0 |
| actual maximum ankle error, m | 5.00e-17 | 7.60e-17 |
| largest fixed material patch error, nm | 24.6263 | 13.2446 |
| lowest actual foot floor error, nm (each) | +1.96695 | +1.96695 |
| whole mesh minimum floor signed error, nm | +1.86265 | +1.86265 |
| full body strict nonadjacent interior skin crossing pairs | 234 | **279** |
| new strict pairs relative to original | 0 | **45** |
| leg-associated strict crossing pairs | 0 | **45** |
| cross-left/right-leg strict crossing pairs | 0 | **38** |

The neutral target and actual heel proxy differ by 1.986 mm due to
the actual weighted surface geometry. We do not make a second change
to force the measured surface to the group mean. There are no other
neutral ROM rejections; toe ROM and personal preference remain
unknown. The true strict intersection check, not just an overlapping
X projection, documents the regression. The same existing
`strict_skin_pairs` nonadjacent/noncoplanar segment-triangle interior
checker and skin-only face families are used on both exact poses.
This method intentionally excludes tangential/coplanar contact,
adjacent topology, eyes, mouth interior and garments; it is not a
comprehensive clearance proof. Existing 234 strict pairs are not
waived; 45 new ones are demonstrably leg-associated. No skin changes
or threshold loosening were applied.

## Support and decision

Both old foot point, nonpenetration, material-patch anchor, corridor
and static ankle checks pass under the same existing approximately
16 micrometre floor tolerance. The geometric plantar-band projected
area is unchanged: L 0.6554858 mm² and R 0.6265073 mm², all in the
coarse posterior region. There are zero exact nondegenerate floor-
coplanar triangles and zero minimum-plane coplanar triangles in each
foot. Strict exact support area remains zero, and the actual foot meshes
have no vertices exactly at the floor plane. Floating-point-positive
floor offsets are recorded, not reinterpreted as force-bearing contact.
The band-facet sum is an optimistic area upper bound, not pressure.

Neutral-area-weighted exterior skin centroid lies within the optimistic
fixed 4 mm material-patch convex hull in both poses: ML projected
margin 223.277 mm -> 137.167 mm and AP margin 106.817 -> 110.262 mm.
That centroid is a surface proxy, not mass CoM; the hull is not a
verified loaded base of support. Actual force/pressure, segment masses,
anatomical heel centres and deformed compliant plantar tissue are absent.
The candidate cannot pass finite-area contact, despite point accuracy.

**HOLD, no dynamic trial, no main changes.** Worst faults: (1) true new
cross-leg and leg-associated strict skin intersections, (2) absence of
finite planar/loaded plantar contact (pre-existing), (3) deeper quiet-
stance knee flexion and larger shank inclination at the unchanged pelvis
height. The upper body is fixed A-pose and no fresh visual naturalness
assessment is implied. Clinical validity, first-step mechanics, static
balance and natural walking remain unproved. The proposed shift is not
a generic procedure for setting anyone's stance. Do not choose a
permitted width from the scalar interval and pretend that eliminates
the measured mesh collision.

## Reproduce (local authorised licensed assets only)

```sh
PYTHONPATH=/path/to/pinned/gnm/source python -B tests/diagnose_quiet_stance_width.py \
  /path/to/verified/Walk_Random_Take_004.bvh /path/to/verified/gnm-pack \
  /path/to/pinned/gnm_body.npz
pytest -q tests/test_quiet_stance_width.py
```

The code uses the already fixed authorised source/pack and imports
the earlier source-only research helpers from the parent commit.
No new dependency, paid resources, external transfer or generated
asset. Local successful run used an in-memory export with exact current
pack hashes (body.bin 18d968dccb9d186061d28656134c4bd55d01b625a4945593cd22281966ddb228,
body.json 03b6fcee6592ab796d7af1a799b44a0a92828e7a682d05a638fd0006eba9fb13);
CPU BLAS/OMP one thread. Actual pack export 5.279 s, model load 2.339 s,
static full weighted mesh diagnosis and strict triangle comparison
12.605 s. Four data-free test functions passed, including fixed
centroid of the pair, non-X invariance, invalid width, nonfinite
value and nonstatic-input rejection. Initial full evaluation completed
but a NumPy boolean report field failed JSON serialization; explicit
scalar boolean conversion fixed it, without altering pose calculations.
The successful run above is the exact corrected code. No images or raw
assets saved. 
