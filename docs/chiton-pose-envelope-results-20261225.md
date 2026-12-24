# Actual pose-envelope scalar observations

The exact prepared diagnostic `501b2defad0753de20e98fbc3a0ff6dac862a388`
(source branch `quality/morphstage-chiton-pose-envelope-20261225`) was
executed by the authorized root environment with the existing verified
official GNM pack. The independent numeric section tests passed 3/3.
The actual same-state full vs reduced-resolver test at 0.55s passed for
body, collision normals, joint/root/support, wind, original pre-lower
positions/topology and the full-post vs pre-only 80 waist points. The
same-state full sample took 272.93s; its matched pre sample 0.4745s,
and the seven other independently reset actual poses took 0.39–0.94s
each. This measures one diagnostic environment and concrete anchor-pose
equivalence, not general production speed or motion-history equivalence.

The private local cache remained in a restricted directory (0700,
files 0600). A separate read-only review loaded the numeric arrays
with `allow_pickle=False` and verified all 16 array hashes/shapes/dtypes
against the metadata and file SHA-256s. **Only aggregate scalar results
are exported in this document; the section arrays and cache remain local.**
No raw source model or full posed mesh is added here.

## Results: available circumference vs directional distribution

Eight fixed actual poses × 13 row sections = 104 genuine section
observations, no insufficient sections. No observed conditional
clearance-expanded horizontal convex-hull perimeter exceeded the
existing original 3D material row circumference or its 1.08 allowance.
The maximum required/original ratio was 0.974410 at t=0.0s, row 12,
with 0.208976m of remaining 1.08 allowance. This does not prove
that an arbitrary draped 3D cloth shape is feasible; it distinguishes
a conditional necessary perimeter bound from known solver failures.

At the specifically failing real anchor pose (0.55s):
 
| Row | Original material 3D perimeter (m) | Conditional cleared hull perimeter (m) | Required/original | Max pre directional support deficit (m) |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 1.5819 | 1.2573 | 0.7948 | -0.0399 |
| 1 | 1.6504 | 1.2477 | 0.7560 | -0.0430 |
| 2 | 1.6971 | 1.2598 | 0.7423 | -0.0302 |
| 3 | 1.7564 | 1.2251 | 0.6975 | -0.0299 |
| 4 | 1.8036 | 1.2003 | 0.6655 | -0.0316 |
| 5 | 1.8258 | 1.1738 | 0.6429 | -0.0308 |
| 6 | 1.8471 | 1.1585 | 0.6272 | -0.0289 |
| 7 | 1.8686 | 1.2758 | 0.6828 | 0.0052 |
| 8 | 1.8902 | 1.3940 | 0.7375 | 0.0561 |
| 9 | 1.9144 | 1.4580 | 0.7616 | 0.0899 |
| 10 | 1.9364 | 1.5020 | 0.7756 | 0.1261 |
| 11 | 1.9564 | 1.6180 | 0.8270 | 0.1955 |
| 12 | 1.9791 | 1.9253 | 0.9728 | 0.1728 |

Rows 7–12 have adequate total conditional length but increasingly
misallocated support. Across the predeclared pose range, the largest
directional deficit per row was:

| Row | Time (s) | Largest deficit (m) | Cleared perimeter / material ratio at that time |
| ---: | ---: | ---: | ---: |
| 0 | 0.3600 | -0.0388 | 0.7967 |
| 1 | 0.5500 | -0.0430 | 0.7560 |
| 2 | 0.5500 | -0.0302 | 0.7423 |
| 3 | 0.5500 | -0.0299 | 0.6975 |
| 4 | 0.5500 | -0.0316 | 0.6655 |
| 5 | 0.5500 | -0.0308 | 0.6429 |
| 6 | 0.6500 | 0.0005 | 0.6571 |
| 7 | 0.6500 | 0.1213 | 0.7742 |
| 8 | 0.6500 | 0.1916 | 0.8149 |
| 9 | 0.6500 | 0.3218 | 0.9075 |
| 10 | 0.6500 | 0.3101 | 0.8763 |
| 11 | 0.6500 | 0.2959 | 0.8448 |
| 12 | 0.6500 | 0.2757 | 0.8082 |

Rows 0–5 have no positive directional deficit in this pose set.
At 0.65s the large observed lower deficits reach 121–322mm despite
conditional perimeter ratios below 1.0. The observed maximum is row
9, +0.321782m in a pelvis-local direction of -1.309rad (angle measured
from +X toward +Z), with ratio 0.907534. These sections are horizontal
planes at median pre row height; neither an open hem nor a folded
nonhorizontal material ring is required to encircle the entire convex
body hull at the exact plane, and source-contact penetration is not
the same metric as support deficit. Do not interpret the latter as
all-body penetration length or proof of cloth impossibility.

## Next diagnostic direction (not implemented)

The evidence does not justify adding material circumference blindly.
The current local contact solver's difficulty is consistent with
directional redistribution and coupled axial/shear constraints, not a
demonstrated shortage of total horizontal row circumference. An
isolated frozen-pose initialization diagnostic could construct an
actual-section clearance support function and blend it toward the
pre-pattern's convex support, with a fixed circumference budget.
For equally spaced support normals with angle step d, the perimeter
of the regular circumscribed support polygon is
`2*tan(d/2)*sum(h_j)` when its supporting edges are valid.
The max of the actual and pre support functions is the convex hull
of their union; a convex combination of the actual required support
and this union retains required support and redistributes a constrained
perimeter budget without a local 166mm spike. Additional uniform
offset, if needed, consumes only the existing available material
circumference rather than changing original rest lengths. A valid
initial candidate still has to respect original edge-by-edge arc
allocation/correspondence, adjacent-row vertical/shear link lengths,
true supported waist, actual contact and projected hem coverage.
Do not simply accept a larger smooth polygon or redefine rest lengths
to that polygon. This candidate geometry would be an initial position
hypothesis only, not a per-frame replacement for material dynamics.

Use the approved local cache for this inexpensive numerical geometry
exploration, with no external transfer. Run an independently verified
full body/material/waist/other-layer/coverage test on any promising
candidate; the unchanged upper chiton/belt 347 failure remains a
separate real problem. The actual cloth dynamics and commercial motion
are not approved.
