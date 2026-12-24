# One second-link source-face emergence exception — physical local PASS, project HOLD

Separate research branch parent `18e5947359aa4bca6a6835b23df9109abd8a836e`
(root-only 30/31 measured proximal physical-contact rows corrected).
The later middle-shaft candidate is not included. The earlier
`native_source_emergence.py` rule remains unchanged; its explicit
first-stored-segment applicability condition rejected one immutable
row, 6528. It is that single row, not the other 70, that is studied here.

Fixture: identical locally verified authentic Body4.0 restored/calibrated
head pack SHA256
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
athletic morph in idle t=0, Blender 4.3.2 CPU. Actual 71 selected native
dense POLY rows with 85 measured centres and radii per row and actual
24,820 head/skin triangles. Root's original source barycentric coordinate
within the mandatory external 0.5µm gate and actual source unit normal
verified. Hardening `55feaab...` retained. No raw asset arrays distributed.

## Why the existing first-link rule is invalid here

Real row 6528 first-link length 84.430031µm, second-link length
97.803553µm, end of second link at 182.233584µm arc. The existing exposure
boundary at 2r₀=91.751070µm lies **7.485453% into the second link**,
rather than within the first link. The physical radius interpolated
at that position is 45.875586µm. At the original boundary, the
independently measured Euclidean clearance was −3.717905µm.
The source triangle's signed projection at that position independently
gave −3.717907µm clearance. The near-root position offset from its
source plane is +0.077867µm; exact hardened source status is outward.
The original first-link elevation 27.296505°, second-link elevation
27.324683°, and root-to-boundary displacement elevation 27.298753°.
Thus the first-link-only method cannot keep the arc/radius interpolation
at this boundary while assuming its single rotated link is the exposure
point. Its earlier rejection was correct.

## One conditional analytic two-link geometry

For s=2r₀, let l₁,l₂ be the existing first two link lengths, d₁,d₂
their displacement vectors, u=(s−l₁)/l₂ and R=d₁+u d₂. At the boundary
the actual root-to-shaft chord is R, and the interpolated radius is
r(s). Keep both link lengths and mutual angle exactly in the ideal
geometry: rotate both displacements by one common rotation Q in the
plane of actual source normal n and the original lateral boundary
azimuth. Let g₀ be the root height on its real source plane, and g
the same conservative design margin used in the earlier rule
(continuous uncertainty + numeric margin + 1µm). The single required
elevation in this chosen tangent-normal rotation family is

    theta = asin((r(s)+g−g₀)/||R||),
    delta = theta − asin((R·n)/||R||).

The conditional solution exists only when its sine is feasible, the
required orientation lies in the allowed geometric bounds, and the
finite source triangle projection remains interior. No certificate for
other surface triangles is inferred from that plane assumption. A common
rigid rotation preserves the arc position and radius interpolation
fraction and the original turn between the two links. The required
second-link endpoint displacement is (Q−I)(d₁+d₂); change of its unit
tangent is (Q−I)d₂/l₂. Starting at that endpoint, use the unique cubic
vector Hermite displacement with these initial position and derivative
and final zero displacement/derivative at the incoming original first
interior knot. Thus the displacement in the construction returns
continuously in both position and derivative; actual evaluated native
piecewise turns are independently measured and constrained, not
asserted to be analytically smooth. The first two link lengths and
mutual turn are rechecked after float storage, with stricter bounded
numeric allowances (0.1µm and 0.1° maximum respectively).

The previous shape/arc/turn/curvature/departure limits, canonical root
coordinate, every incoming original knot, every radius and the complete
later dense shaft are immutable. No change to original physical radius
exception or old proxy, no extra root lift/position or candidate tuning.

## Actual results (one trial)

| Geometry | measured |
|---|---:|
| Required boundary elevation | 30.740578° |
| Required common two-link rotation | 3.441825° |
| Actual new first / second elevation | 30.740595° / 30.761999° |
| Minimum predicted projection barycentric coordinate | 0.245124 |
| Predicted source-plane boundary clearance target | +1.101µm |
| Max actual first-two-link length difference | 0.054493µm |
| Actual mutual root-link turn difference | 0.012255° |
| Whole native arc / original native arc | 1.00008293 |
| Max whole-original displacement incl. parent root state | 0.057450mm |
| Max extra local turn | 1.402185° |
| Old / new proximal minimum curvature radius | 13.3002 / 4.7720mm |
| Existing conservative minimum | 1.000mm |

Actual Blender native geometry/radius readback matched every proposed
stored coordinate and radius exactly. One row changed only before its
existing first interior knot. All 71 roots, all incoming eight original
knots and radii, all later shaft vertices, and the other 70 native paths
were byte-identical. Maximum actual canonical root error remained
0.14403µm across the complete sample. Any previous first-knot movements
were already in the parent and are unchanged.

**Target 6528.** All 83 actual exposed finite-radius spans clear
(previously 82 clear, one definite collision). No uncertain span, negative
centerline sample, earlier source-rounding crossing, actual centerline
intersection or other source event. The entire hardened local centre+
radius criterion now passes for this target; its existing old discrete
gate remains entirely clear, unchanged. The independently checked
generalized moving-nearest-plane support condition did not establish
proxy impossibility for this row. This is not a proof that the continuous
old proxy is satisfied; it means that particular upper-bound
impossibility theorem does not apply here. The other 19 recorded
root-proxy incompatibilities are unaffected.

| 71 root-only physical comparison | before | after |
|---|---:|---:|
| Exposed finite-radius-clear curves | 67 | **68** |
| Definite physical radius collision curves | 4 | **3** |
| Clear / uncertain / collided spans | 5947/1/9 | 5948/1/8 |
| Hardened overall HOLD (including root precision and other physical faults) | 42 | 41 |
| Source-root status/crossing HOLD | 40 | 40 |
| After-root intersection / negative signed centre rows | 3/3 | 3/3 |
| Old discrete failing curves | 20 | 20 |

Original gate event totals unchanged 13 negative centre samples,
6 rays, 52 projected radius samples, 53 nearest-normal proxy events,
0 bad departure. All measured **31/31 proximal actual radius-contact
paths** now clear the exposed continuous finite-radius criterion in
this specific root-only sample. That is not a full scalp population
claim; 40 source precision/status HOLDs and the three original
middle physical failures remain recorded in this branch. The separate
middle trial is not combined or counted here.

**Project decision HOLD.** The single exceptional second-link candidate
clears its own measured local actual and old discrete conditions,
without weakening anything. Original overall gate failures and all
unresolved other rows remain. No main/PR18 change, renderer, full-120k
test, paid dependency or artistic/animation acceptance.

Reproduce: `tests/diagnose_second_link_emergence.py` with same verified
private GNM pack. Existing and hardened unresolved conditions continue
to return failure. Two synthetic geometry groups passed (second-span
exposure, rigid two-link change preserving source knots/radii, physical
boundary clearance; outside-second-span/invalid root/nonfinite controls).
